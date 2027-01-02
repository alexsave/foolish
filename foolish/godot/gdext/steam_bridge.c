// steam_bridge.c - Steamworks through its flat C API (steam_bridge.h).
#include "steam_bridge.h"
#include "steam_app.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#if defined(_WIN32)
#include <windows.h>
#define STEAM_LIB "steam_api64.dll"
static void *lib_open(const char *path) { return (void *)LoadLibraryA(path); }
static void *lib_sym(void *lib, const char *name) { return (void *)GetProcAddress((HMODULE)lib, name); }
static void  lib_close(void *lib) { FreeLibrary((HMODULE)lib); }
#else
#include <dlfcn.h>
#if defined(__APPLE__)
#define STEAM_LIB "libsteam_api.dylib"
#else
#define STEAM_LIB "libsteam_api.so"
#endif
static void *lib_open(const char *path) { return dlopen(path, RTLD_NOW); }
static void *lib_sym(void *lib, const char *name) { return dlsym(lib, name); }
static void  lib_close(void *lib) { dlclose(lib); }
#endif

// What the calls below take and give, as steam_api_flat.h and steam_api_common.h declare it.
#define INIT_OK          0              // k_ESteamAPIInitResult_OK
#define RESULT_OK        1              // k_EResultOK
#define CB_WEBAPI_TICKET 168            // GetTicketForWebApiResponse_t
#define TICKET_MAX       2560

typedef struct {
    int32_t  user;
    int32_t  id;
    uint8_t *param;
    int32_t  param_size;
} CallbackMsg;

typedef struct {
    uint32_t ticket;                    // the handle that GetAuthTicketForWebApi returned
    int32_t  result;
    int32_t  len;
    uint8_t  bytes[TICKET_MAX];
} WebApiTicket;

typedef enum { TICKET_NONE, TICKET_ASKED, TICKET_READY } TicketState;

static struct {
    void *lib;
    bool  on;
    int32_t pipe;
    void *user, *friends, *stats, *storage;

    TicketState ticket_state;
    uint32_t    ticket;
    char        ticket_hex[STEAM_TICKET_HEX_MAX];

    void        (*shutdown)(void);
    void        (*run_frame)(int32_t pipe);
    bool        (*next_callback)(int32_t pipe, CallbackMsg *msg);
    void        (*free_callback)(int32_t pipe);
    uint64_t    (*steam_id)(void *user);
    uint32_t    (*ticket_ask)(void *user, const char *identity);
    void        (*ticket_cancel)(void *user, uint32_t ticket);
    const char *(*persona)(void *friends);
    bool        (*set_presence)(void *friends, const char *key, const char *value);
    void        (*clear_presence)(void *friends);
    bool        (*set_achievement)(void *stats, const char *name);
    bool        (*store_stats)(void *stats);
    bool        (*file_write)(void *storage, const char *name, const void *data, int32_t len);
    int32_t     (*file_read)(void *storage, const char *name, void *data, int32_t cap);
} g_st;

// dlsym gives an object pointer, and C has no cast from it to a function pointer.
#define BIND(field, name) sym_to(&g_st.field, sizeof g_st.field, name)
static bool sym_to(void *field, size_t size, const char *name) {
    void *p = lib_sym(g_st.lib, name);
    memcpy(field, &p, size);
    return p != NULL;
}

// The library exports one accessor per interface, and its name holds the version, which
// changes with the SDK: SteamAPI_SteamUser_v023.
static void *interface_of(const char *accessor) {
    for (int v = 60; v > 0; v--) {
        char name[64];
        snprintf(name, sizeof name, "%s_v%03d", accessor, v);
        void *(*get)(void);
        void *p = lib_sym(g_st.lib, name);
        memcpy(&get, &p, sizeof get);
        if (get) return get();
    }
    return NULL;
}

static void *open_steam_lib(void) {
#if !defined(FOOLISH_SHIP)
    const char *test = getenv("FOOLISH_STEAM_LIB");    // the tests' fake_steam.c
    if (test) return lib_open(test);
#endif
#if !defined(_WIN32)
    // Windows searches the folder of the game by itself.
    Dl_info me;
    static const char here = 0;
    if (dladdr(&here, &me) && me.dli_fname) {
        const char *slash = strrchr(me.dli_fname, '/');
        char path[1024];
        const int dir = slash ? (int)(slash - me.dli_fname) + 1 : 0;
        if (snprintf(path, sizeof path, "%.*s" STEAM_LIB, dir, me.dli_fname) < (int)sizeof path) {
            void *lib = lib_open(path);
            if (lib) return lib;
        }
    }
#endif
    return lib_open(STEAM_LIB);
}

int steam_bridge_init(uint32_t app_id) {
    if (g_st.on) return STEAM_ON;
    memset(&g_st, 0, sizeof g_st);
    g_st.lib = open_steam_lib();
    if (!g_st.lib) return STEAM_NONE;

    bool    (*restart)(uint32_t) = NULL;
    int32_t (*init)(char *err) = NULL;       // SteamErrMsg: char[1024]
    void    (*manual)(void) = NULL;
    int32_t (*get_pipe)(void) = NULL;
    char err[1024] = "";
    sym_to(&restart, sizeof restart, "SteamAPI_RestartAppIfNecessary");
    const bool have = sym_to(&init, sizeof init, "SteamAPI_InitFlat") &&
                      sym_to(&manual, sizeof manual, "SteamAPI_ManualDispatch_Init") &&
                      sym_to(&get_pipe, sizeof get_pipe, "SteamAPI_GetHSteamPipe") &&
                      BIND(run_frame, "SteamAPI_ManualDispatch_RunFrame") &&
                      BIND(next_callback, "SteamAPI_ManualDispatch_GetNextCallback") &&
                      BIND(free_callback, "SteamAPI_ManualDispatch_FreeLastCallback") &&
                      BIND(shutdown, "SteamAPI_Shutdown");
    int got = STEAM_NONE;
    if (have && restart && app_id != FOOLISH_STEAM_TEST_APP_ID && restart(app_id)) got = STEAM_RELAUNCH;
    else if (have && init(err) == INIT_OK) got = STEAM_ON;
    if (got != STEAM_ON) {
        if (got == STEAM_NONE) fprintf(stderr, "steam: %s\n", err[0] ? err : "the library has not the calls of this SDK");
        lib_close(g_st.lib);
        memset(&g_st, 0, sizeof g_st);
        return got;
    }

    manual();
    g_st.pipe    = get_pipe();
    g_st.user    = interface_of("SteamAPI_SteamUser");
    g_st.friends = interface_of("SteamAPI_SteamFriends");
    g_st.stats   = interface_of("SteamAPI_SteamUserStats");
    g_st.storage = interface_of("SteamAPI_SteamRemoteStorage");
    BIND(steam_id, "SteamAPI_ISteamUser_GetSteamID");
    BIND(ticket_ask, "SteamAPI_ISteamUser_GetAuthTicketForWebApi");
    BIND(ticket_cancel, "SteamAPI_ISteamUser_CancelAuthTicket");
    BIND(persona, "SteamAPI_ISteamFriends_GetPersonaName");
    BIND(set_presence, "SteamAPI_ISteamFriends_SetRichPresence");
    BIND(clear_presence, "SteamAPI_ISteamFriends_ClearRichPresence");
    BIND(set_achievement, "SteamAPI_ISteamUserStats_SetAchievement");
    BIND(store_stats, "SteamAPI_ISteamUserStats_StoreStats");
    BIND(file_write, "SteamAPI_ISteamRemoteStorage_FileWrite");
    BIND(file_read, "SteamAPI_ISteamRemoteStorage_FileRead");
    g_st.on = true;
    return STEAM_ON;
}

static void drop_ticket(void) {
    if (g_st.ticket && g_st.ticket_cancel) g_st.ticket_cancel(g_st.user, g_st.ticket);
    g_st.ticket = 0;
    g_st.ticket_hex[0] = 0;
    g_st.ticket_state = TICKET_NONE;
}

void steam_bridge_shutdown(void) {
    if (!g_st.on) return;
    drop_ticket();
    g_st.shutdown();
    lib_close(g_st.lib);
    memset(&g_st, 0, sizeof g_st);
}

static void on_ticket(const WebApiTicket *t) {
    if (g_st.ticket_state != TICKET_ASKED || t->ticket != g_st.ticket) return;    // an older ask's
    if (t->result != RESULT_OK || t->len <= 0 || t->len > TICKET_MAX) {
        drop_ticket();
        return;
    }
    static const char HEX[] = "0123456789abcdef";
    for (int i = 0; i < t->len; i++) {
        g_st.ticket_hex[i * 2]     = HEX[t->bytes[i] >> 4];
        g_st.ticket_hex[i * 2 + 1] = HEX[t->bytes[i] & 0x0F];
    }
    g_st.ticket_hex[t->len * 2] = 0;
    g_st.ticket_state = TICKET_READY;
}

void steam_bridge_run_callbacks(void) {
    if (!g_st.on) return;
    g_st.run_frame(g_st.pipe);
    CallbackMsg msg;
    while (g_st.next_callback(g_st.pipe, &msg)) {
        if (msg.id == CB_WEBAPI_TICKET && msg.param && msg.param_size >= (int32_t)sizeof(WebApiTicket))
            on_ticket((const WebApiTicket *)(const void *)msg.param);
        g_st.free_callback(g_st.pipe);
    }
}

bool steam_bridge_is_available(void) { return g_st.on; }

uint64_t steam_bridge_user_id(void) {
    return g_st.user && g_st.steam_id ? g_st.steam_id(g_st.user) : 0;
}

int steam_bridge_persona_name(char *out, size_t cap) {
    if (!out || cap == 0) return 0;
    out[0] = 0;
    const char *name = g_st.friends && g_st.persona ? g_st.persona(g_st.friends) : NULL;
    if (!name) return 0;
    size_t len = strlen(name);
    if (len >= cap) {
        len = cap - 1;
        while (len > 0 && ((unsigned char)name[len] & 0xC0) == 0x80) len--;
    }
    memcpy(out, name, len);
    out[len] = 0;
    return (int)len;
}

bool steam_bridge_ticket_ask(const char *identity) {
    if (!g_st.user || !g_st.ticket_ask || !identity) return false;
    drop_ticket();
    g_st.ticket = g_st.ticket_ask(g_st.user, identity);
    if (g_st.ticket) g_st.ticket_state = TICKET_ASKED;
    return g_st.ticket != 0;
}

int steam_bridge_ticket_hex(char *out, size_t cap) {
    if (!out || cap == 0) return -1;
    out[0] = 0;
    if (g_st.ticket_state == TICKET_ASKED) return 0;
    const size_t len = strlen(g_st.ticket_hex);
    if (g_st.ticket_state != TICKET_READY || len >= cap) return -1;
    memcpy(out, g_st.ticket_hex, len + 1);
    return (int)len;
}

bool steam_bridge_unlock_achievement(const char *api_name) {
    return g_st.stats && g_st.set_achievement && api_name && g_st.set_achievement(g_st.stats, api_name);
}

bool steam_bridge_store_stats(void) {
    return g_st.stats && g_st.store_stats && g_st.store_stats(g_st.stats);
}

bool steam_bridge_set_rich_presence(const char *key, const char *value) {
    return g_st.friends && g_st.set_presence && key && value && g_st.set_presence(g_st.friends, key, value);
}

void steam_bridge_clear_rich_presence(void) {
    if (g_st.friends && g_st.clear_presence) g_st.clear_presence(g_st.friends);
}

bool steam_bridge_cloud_write(const char *filename, const uint8_t *data, int len) {
    return g_st.storage && g_st.file_write && filename && data && len > 0 &&
           g_st.file_write(g_st.storage, filename, data, len);
}

int steam_bridge_cloud_read(const char *filename, uint8_t *out, int cap) {
    if (!g_st.storage || !g_st.file_read || !filename || !out || cap <= 0) return -1;
    return g_st.file_read(g_st.storage, filename, out, cap);
}
