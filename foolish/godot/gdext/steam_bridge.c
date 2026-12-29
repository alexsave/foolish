// steam_bridge.c - Runtime dlopen wrapper over Valve's flat C Steamworks API.
#include "steam_bridge.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#if defined(_WIN32)
#include <windows.h>
typedef HMODULE lib_handle;
static lib_handle lib_open(const char *name) { return LoadLibraryA(name); }
static void *lib_sym(lib_handle h, const char *sym) { return (void *)GetProcAddress(h, sym); }
static void lib_close(lib_handle h) { if (h) FreeLibrary(h); }
static const char *STEAM_LIB_NAME = "steam_api64.dll";
#else
#include <dlfcn.h>
typedef void *lib_handle;
static lib_handle lib_open(const char *name) { return dlopen(name, RTLD_LAZY); }
static void *lib_sym(lib_handle h, const char *sym) { return dlsym(h, sym); }
static void lib_close(lib_handle h) { if (h) dlclose(h); }
#if defined(__APPLE__)
static const char *STEAM_LIB_NAME = "libsteam_api.dylib";
#else
static const char *STEAM_LIB_NAME = "libsteam_api.so";
#endif
#endif

typedef bool        (*fn_init)(void);
typedef void        (*fn_void)(void);
typedef void *      (*fn_iface)(void);
typedef uint64_t    (*fn_get_steam_id)(void *);
typedef const char *(*fn_get_persona)(void *);
typedef bool        (*fn_set_rp)(void *, const char *, const char *);
typedef void        (*fn_clear_rp)(void *);
typedef bool        (*fn_set_ach)(void *, const char *);
typedef bool        (*fn_store_stats)(void *);
typedef bool        (*fn_file_write)(void *, const char *, const void *, int32_t);
typedef int32_t     (*fn_file_read)(void *, const char *, void *, int32_t);
typedef uint32_t    (*fn_get_ticket)(void *, void *, int, uint32_t *, const void *);

static struct {
    lib_handle      lib;
    bool            ok;
    uint32_t        app_id;
    fn_void         run_callbacks;
    fn_void         shutdown;
    void           *user;
    void           *friends;
    void           *stats;
    void           *storage;
    fn_get_steam_id get_steam_id;
    fn_get_persona  get_persona;
    fn_set_rp       set_rp;
    fn_clear_rp     clear_rp;
    fn_set_ach      set_ach;
    fn_store_stats  store_stats;
    fn_file_write   file_write;
    fn_file_read    file_read;
    fn_get_ticket   get_ticket;
} g_st;

static void *resolve_iface(lib_handle lib, const char *const *names, int n) {
    for (int i = 0; i < n; i++) {
        fn_iface f = (fn_iface)lib_sym(lib, names[i]);
        if (f) {
            void *p = f();
            if (p) return p;
        }
    }
    return NULL;
}

bool steam_bridge_init(uint32_t app_id) {
    memset(&g_st, 0, sizeof g_st);
    g_st.app_id = app_id;

    g_st.lib = lib_open(STEAM_LIB_NAME);
    if (!g_st.lib) return false;

    fn_init init_fn = (fn_init)lib_sym(g_st.lib, "SteamAPI_Init");
    if (!init_fn) init_fn = (fn_init)lib_sym(g_st.lib, "SteamAPI_InitFlat");
    if (!init_fn || !init_fn()) {
        lib_close(g_st.lib);
        g_st.lib = NULL;
        return false;
    }

    g_st.run_callbacks = (fn_void)lib_sym(g_st.lib, "SteamAPI_RunCallbacks");
    g_st.shutdown      = (fn_void)lib_sym(g_st.lib, "SteamAPI_Shutdown");

    static const char *USER_FNS[]    = { "SteamAPI_SteamUser_v023", "SteamAPI_SteamUser_v021" };
    static const char *FRIENDS_FNS[] = { "SteamAPI_SteamFriends_v017" };
    static const char *STATS_FNS[]   = { "SteamAPI_SteamUserStats_v013", "SteamAPI_SteamUserStats_v012" };
    static const char *STORE_FNS[]   = { "SteamAPI_SteamRemoteStorage_v016" };

    g_st.user    = resolve_iface(g_st.lib, USER_FNS, 2);
    g_st.friends = resolve_iface(g_st.lib, FRIENDS_FNS, 1);
    g_st.stats   = resolve_iface(g_st.lib, STATS_FNS, 2);
    g_st.storage = resolve_iface(g_st.lib, STORE_FNS, 1);

    g_st.get_steam_id = (fn_get_steam_id)lib_sym(g_st.lib, "SteamAPI_ISteamUser_GetSteamID");
    g_st.get_ticket   = (fn_get_ticket)lib_sym(g_st.lib, "SteamAPI_ISteamUser_GetAuthSessionTicket");
    g_st.get_persona  = (fn_get_persona)lib_sym(g_st.lib, "SteamAPI_ISteamFriends_GetPersonaName");
    g_st.set_rp       = (fn_set_rp)lib_sym(g_st.lib, "SteamAPI_ISteamFriends_SetRichPresence");
    g_st.clear_rp     = (fn_clear_rp)lib_sym(g_st.lib, "SteamAPI_ISteamFriends_ClearRichPresence");
    g_st.set_ach      = (fn_set_ach)lib_sym(g_st.lib, "SteamAPI_ISteamUserStats_SetAchievement");
    g_st.store_stats  = (fn_store_stats)lib_sym(g_st.lib, "SteamAPI_ISteamUserStats_StoreStats");
    g_st.file_write   = (fn_file_write)lib_sym(g_st.lib, "SteamAPI_ISteamRemoteStorage_FileWrite");
    g_st.file_read    = (fn_file_read)lib_sym(g_st.lib, "SteamAPI_ISteamRemoteStorage_FileRead");

    g_st.ok = true;
    return true;
}

void steam_bridge_shutdown(void) {
    if (g_st.ok && g_st.shutdown) g_st.shutdown();
    if (g_st.lib) lib_close(g_st.lib);
    memset(&g_st, 0, sizeof g_st);
}

void steam_bridge_run_callbacks(void) {
    if (g_st.ok && g_st.run_callbacks) g_st.run_callbacks();
}

bool steam_bridge_is_available(void) { return g_st.ok; }

uint64_t steam_bridge_user_id(void) {
    if (!g_st.ok || !g_st.user || !g_st.get_steam_id) return 0;
    return g_st.get_steam_id(g_st.user);
}

int steam_bridge_persona_name(char *out, size_t cap) {
    if (!out || cap == 0) return 0;
    out[0] = 0;
    if (!g_st.ok || !g_st.friends || !g_st.get_persona) {
        int n = snprintf(out, cap, "Player");
        return n > 0 ? n : 0;
    }
    const char *name = g_st.get_persona(g_st.friends);
    if (!name || !name[0]) name = "Player";
    size_t len = strlen(name);
    if (len >= cap) len = cap - 1;
    memcpy(out, name, len);
    out[len] = 0;
    return (int)len;
}

int steam_bridge_auth_ticket_hex(const char *identity, char *out, size_t cap) {
    (void)identity;
    if (!out || cap == 0) return 0;
    out[0] = 0;
    if (!g_st.ok || !g_st.user || !g_st.get_ticket) return 0;
    uint8_t raw[1024];
    uint32_t raw_len = 0;
    uint32_t handle = g_st.get_ticket(g_st.user, raw, (int)sizeof raw, &raw_len, NULL);
    if (handle == 0 || raw_len == 0 || (size_t)(raw_len * 2 + 1) > cap) return 0;
    static const char HEX[] = "0123456789abcdef";
    for (uint32_t i = 0; i < raw_len; i++) {
        out[i * 2]     = HEX[raw[i] >> 4];
        out[i * 2 + 1] = HEX[raw[i] & 0x0F];
    }
    out[raw_len * 2] = 0;
    return (int)(raw_len * 2);
}

bool steam_bridge_unlock_achievement(const char *api_name) {
    if (!g_st.ok || !g_st.stats || !g_st.set_ach || !api_name) return false;
    return g_st.set_ach(g_st.stats, api_name);
}

bool steam_bridge_store_stats(void) {
    if (!g_st.ok || !g_st.stats || !g_st.store_stats) return false;
    return g_st.store_stats(g_st.stats);
}

bool steam_bridge_set_rich_presence(const char *key, const char *value) {
    if (!g_st.ok || !g_st.friends || !g_st.set_rp || !key || !value) return false;
    return g_st.set_rp(g_st.friends, key, value);
}

void steam_bridge_clear_rich_presence(void) {
    if (g_st.ok && g_st.friends && g_st.clear_rp) g_st.clear_rp(g_st.friends);
}

bool steam_bridge_cloud_write(const char *filename, const uint8_t *data, int len) {
    if (!g_st.ok || !g_st.storage || !g_st.file_write || !filename || !data || len <= 0) return false;
    return g_st.file_write(g_st.storage, filename, data, len);
}

int steam_bridge_cloud_read(const char *filename, uint8_t *out, int cap) {
    if (!g_st.ok || !g_st.storage || !g_st.file_read || !filename || !out || cap <= 0) return -1;
    return g_st.file_read(g_st.storage, filename, out, cap);
}
