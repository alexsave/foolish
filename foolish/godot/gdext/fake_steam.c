// fake_steam.c - a libsteam_api for the tests: the calls that steam_bridge.c makes, with the
// answers that Steam gives. It is never part of a release. The environment sets its answers:
//   FAKE_STEAM_ID       the player's Steam ID (default 76561198000000001)
//   FAKE_STEAM_PERSONA  the persona name (default "Fake Player")
//   FAKE_STEAM_OFF      set: the Steam client does not run, so init fails
//   FAKE_STEAM_RESTART  set: the game was not started by Steam
//   FAKE_STEAM_TICKET   "fail": Steam refuses the ticket; "never": it does not answer
// A ticket is the bytes "ticket:<identity>:<steam id>:<handle>", and it comes on the third frame.
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define API __attribute__((visibility("default")))

typedef struct { int32_t user, id; uint8_t *param; int32_t param_size; } CallbackMsg;
typedef struct { uint32_t ticket; int32_t result, len; uint8_t bytes[2560]; } WebApiTicket;

static WebApiTicket g_answer;
static char g_identity[64];
static uint32_t g_handles, g_asked;
static int g_frames, g_loose, g_unlocked, g_cancelled;
static bool g_manual, g_ready;
static uint8_t g_file[4096];
static int32_t g_file_len;

static const char *env(const char *k, const char *d) { const char *v = getenv(k); return v ? v : d; }

API bool SteamAPI_RestartAppIfNecessary(uint32_t app) { return app && getenv("FAKE_STEAM_RESTART") != NULL; }
API int32_t SteamAPI_InitFlat(char *err) {
    if (!getenv("FAKE_STEAM_OFF")) return 0;
    snprintf(err, 1024, "no Steam client");
    return 2;
}
API void SteamAPI_Shutdown(void) {}
API int32_t SteamAPI_GetHSteamPipe(void) { return 7; }
API void SteamAPI_ManualDispatch_Init(void) { g_manual = true; }
API void SteamAPI_ManualDispatch_RunFrame(int32_t pipe) {
    if (!g_manual || pipe != 7 || !g_asked || strcmp(env("FAKE_STEAM_TICKET", ""), "never") == 0) return;
    if (++g_frames < 3) return;
    memset(&g_answer, 0, sizeof g_answer);
    g_answer.ticket = g_asked;
    g_answer.result = strcmp(env("FAKE_STEAM_TICKET", ""), "fail") == 0 ? 2 : 1;
    g_answer.len = snprintf((char *)g_answer.bytes, sizeof g_answer.bytes, "ticket:%s:%s:%u", g_identity,
                            env("FAKE_STEAM_ID", "76561198000000001"), g_asked);
    g_asked = 0;
    g_ready = true;
}
API bool SteamAPI_ManualDispatch_GetNextCallback(int32_t pipe, CallbackMsg *m) {
    if (!g_ready || g_loose || pipe != 7) return false;
    g_ready = false;
    g_loose = 1;
    *m = (CallbackMsg){ 1, 168, (uint8_t *)&g_answer, (int32_t)sizeof g_answer };
    return true;
}
API void SteamAPI_ManualDispatch_FreeLastCallback(int32_t pipe) { (void)pipe; g_loose = 0; }

static int g_user, g_friends, g_stats, g_storage;
API void *SteamAPI_SteamUser_v023(void) { return &g_user; }
API void *SteamAPI_SteamFriends_v018(void) { return &g_friends; }
API void *SteamAPI_SteamUserStats_v013(void) { return &g_stats; }
API void *SteamAPI_SteamRemoteStorage_v016(void) { return &g_storage; }

API uint64_t SteamAPI_ISteamUser_GetSteamID(void *u) {
    return u == &g_user ? strtoull(env("FAKE_STEAM_ID", "76561198000000001"), NULL, 10) : 0;
}
API uint32_t SteamAPI_ISteamUser_GetAuthTicketForWebApi(void *u, const char *identity) {
    if (u != &g_user) return 0;
    snprintf(g_identity, sizeof g_identity, "%s", identity);
    g_frames = 0;
    return g_asked = ++g_handles;
}
API void SteamAPI_ISteamUser_CancelAuthTicket(void *u, uint32_t t) { if (u == &g_user && t) g_cancelled++; }
API const char *SteamAPI_ISteamFriends_GetPersonaName(void *f) {
    return f == &g_friends ? env("FAKE_STEAM_PERSONA", "Fake Player") : NULL;
}
API bool SteamAPI_ISteamFriends_SetRichPresence(void *f, const char *k, const char *v) { return f == &g_friends && k && v; }
API void SteamAPI_ISteamFriends_ClearRichPresence(void *f) { (void)f; }
API bool SteamAPI_ISteamUserStats_SetAchievement(void *s, const char *n) {
    if (s != &g_stats || strncmp(n, "ACH_", 4) != 0) return false;
    g_unlocked++;
    return true;
}
API bool SteamAPI_ISteamUserStats_StoreStats(void *s) { return s == &g_stats; }
API bool SteamAPI_ISteamRemoteStorage_FileWrite(void *s, const char *n, const void *d, int32_t len) {
    if (s != &g_storage || !n || len > (int32_t)sizeof g_file) return false;
    memcpy(g_file, d, (size_t)len);
    g_file_len = len;
    return true;
}
API int32_t SteamAPI_ISteamRemoteStorage_FileRead(void *s, const char *n, void *d, int32_t cap) {
    if (s != &g_storage || !n) return 0;
    const int32_t n_out = g_file_len < cap ? g_file_len : cap;
    memcpy(d, g_file, (size_t)n_out);
    return n_out;
}

// What the test reads back.
API int fake_steam_unlocked(void) { return g_unlocked; }
API int fake_steam_cancelled(void) { return g_cancelled; }
