// fake_steam.c - a stand-in for Steam's web API, for the live tests of Sign in with Steam against
// a real `cbase serve`, with no Steam account.
//
//   build/test/fake_steam <env file>
//
// It answers GET /ISteamUserAuth/AuthenticateUserTicket/v1/ on a TLS server on localhost, and
// writes the settings a server needs to ask it into <env file>: CBASE_STEAM_API_URL,
// CBASE_STEAM_WEB_API_KEY, CBASE_STEAM_APP_ID, CBASE_STEAM_IDENTITY and CBASE_CA_FILE. It serves until it is killed.
// A ticket is the hex of "ticket:<identity>:<steam id>:<n>" (foolish/godot/gdext/fake_steam.c
// makes them). As Steam does, it refuses a ticket whose identity is not the one in the request.
#include "lib_tls.h"

#include "util/str.h"

#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define KEY "FAKEKEY0123456789"
#define APP "480"

static tls_srv g_srv;
static volatile sig_atomic_t g_stop;
static void on_signal(int s) { (void)s; g_stop = 1; }

static bool arg(const char *req, const char *name, char *out, size_t cap) {
    char key[40];
    const int kl = snprintf(key, sizeof key, "%s=", name);
    const char *end = strstr(req, " HTTP/");
    out[0] = 0;
    for (const char *p = strchr(req, '?'); p && end && p < end; p = strchr(p + 1, '&')) {
        if (strncmp(p + 1, key, (size_t)kl) != 0) continue;
        const char *v = p + 1 + kl;
        const size_t n = strcspn(v, "& ");
        if (n >= cap) return false;
        memcpy(out, v, n);
        out[n] = 0;
        return true;
    }
    return false;
}

static tls_action answer(const cb_buf *req, cb_buf *resp, void *ud) {
    (void)ud;
    char *text = calloc(1, req->len + 1);
    if (!text) return TLS_CLOSE;
    memcpy(text, req->p, req->len);
    char key[64], app[32], hex[6000], identity[64], ticket[3000] = "", who[64] = "", id[32] = "";
    const bool asked = strncmp(text, "GET /ISteamUserAuth/AuthenticateUserTicket/v1/?", 47) == 0;
    arg(text, "key", key, sizeof key);
    arg(text, "appid", app, sizeof app);
    arg(text, "ticket", hex, sizeof hex);
    arg(text, "identity", identity, sizeof identity);
    free(text);
    for (size_t i = 0; hex[i * 2] && i + 1 < sizeof ticket; i++) {
        unsigned byte = 0;
        if (sscanf(hex + i * 2, "%2x", &byte) == 1) ticket[i] = (char)byte;
    }
    const bool good = sscanf(ticket, "ticket:%63[^:]:%31[0-9]:", who, id) == 2 && strcmp(who, identity) == 0;
    int status = 200;
    char body[400];
    if (!asked || strcmp(key, KEY) != 0) {
        status = 403;
        snprintf(body, sizeof body, "<html>Forbidden</html>");
    } else if (!good || strcmp(app, APP) != 0) {
        snprintf(body, sizeof body, "{\"response\":{\"error\":{\"errorcode\":101,\"errordesc\":\"Invalid ticket\"}}}");
    } else {
        snprintf(body, sizeof body, "{\"response\":{\"params\":{\"result\":\"OK\",\"steamid\":\"%s\",\"ownersteamid\":\"%s\","
                 "\"vacbanned\":false,\"publisherbanned\":false}}}", id, id);
    }
    cb_buf_printf(resp, "HTTP/1.1 %d X\r\nContent-Type: application/json\r\nContent-Length: %zu\r\n\r\n%s",
                  status, strlen(body), body);
    return TLS_KEEP;
}

int main(int argc, char **argv) {
    if (argc != 2) {
        fprintf(stderr, "usage: fake_steam <env file>\n");
        return 2;
    }
    signal(SIGPIPE, SIG_IGN);
    if (tls_srv_start(&g_srv, answer, NULL) != 0) {
        fprintf(stderr, "fake steam: did not start\n");
        return 1;
    }
    FILE *f = fopen(argv[1], "w");
    if (!f) { perror(argv[1]); return 1; }
    fprintf(f, "CBASE_STEAM_API_URL=https://localhost:%d\nCBASE_STEAM_WEB_API_KEY=" KEY "\nCBASE_STEAM_IDENTITY=foolish\nCBASE_STEAM_APP_ID=" APP "\nCBASE_CA_FILE=%s\n",
            g_srv.port, g_srv.ca_file);
    fclose(f);
    printf("fake steam: https://localhost:%d, settings in %s\n", g_srv.port, argv[1]);
    fflush(stdout);
    signal(SIGINT, on_signal);
    signal(SIGTERM, on_signal);
    while (!g_stop) pause();
    tls_srv_stop(&g_srv);
    return 0;
}
