// steam_bridge_test.c - the Steam bridge against fake_steam.c (FOOLISH_STEAM_LIB names it).
#include "steam_app.h"
#include "steam_bridge.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int g_bad;
#define CHECK(x) do { if (!(x)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #x); g_bad++; } } while (0)

static int frames_to_ticket(char *hex, size_t cap) {
    for (int i = 1; i <= 10; i++) {
        steam_bridge_run_callbacks();
        if (steam_bridge_ticket_hex(hex, cap) != 0) return i;
    }
    return 0;
}

int main(void) {
    char hex[STEAM_TICKET_HEX_MAX], name[64];

    // No Steam client, and a game that Steam did not start.
    setenv("FAKE_STEAM_OFF", "1", 1);
    CHECK(steam_bridge_init(FOOLISH_STEAM_TEST_APP_ID) == STEAM_NONE);
    CHECK(!steam_bridge_is_available() && !steam_bridge_ticket_ask("foolish"));
    CHECK(steam_bridge_ticket_hex(hex, sizeof hex) == -1);
    CHECK(steam_bridge_persona_name(name, sizeof name) == 0 && steam_bridge_user_id() == 0);
    steam_bridge_run_callbacks();
    unsetenv("FAKE_STEAM_OFF");
    setenv("FAKE_STEAM_RESTART", "1", 1);
    CHECK(steam_bridge_init(12345) == STEAM_RELAUNCH);
    CHECK(!steam_bridge_is_available());

    // The test app is never started again through Steam.
    CHECK(steam_bridge_init(FOOLISH_STEAM_TEST_APP_ID) == STEAM_ON);
    unsetenv("FAKE_STEAM_RESTART");
    CHECK(steam_bridge_is_available() && steam_bridge_user_id() == 76561198000000001ULL);

    // The ticket comes in a callback, for the identity that the server checks.
    CHECK(steam_bridge_ticket_hex(hex, sizeof hex) == -1);
    CHECK(steam_bridge_ticket_ask(FOOLISH_STEAM_IDENTITY));
    CHECK(steam_bridge_ticket_hex(hex, sizeof hex) == 0);
    CHECK(frames_to_ticket(hex, sizeof hex) == 3);
    const char *want = "ticket:foolish:76561198000000001:1";
    CHECK(strlen(hex) == strlen(want) * 2);
    for (size_t i = 0; i < strlen(want) && hex[i * 2]; i++) {
        unsigned byte = 0;
        CHECK(sscanf(hex + i * 2, "%2x", &byte) == 1 && byte == (unsigned char)want[i]);
    }

    // A second ask replaces the first ticket.
    CHECK(steam_bridge_ticket_ask("foolish"));
    CHECK(steam_bridge_ticket_hex(hex, sizeof hex) == 0);
    CHECK(frames_to_ticket(hex, sizeof hex) == 3 && strcmp(hex + strlen(hex) - 2, "32") == 0);

    setenv("FAKE_STEAM_TICKET", "fail", 1);
    CHECK(steam_bridge_ticket_ask("foolish"));
    CHECK(frames_to_ticket(hex, sizeof hex) == 3 && steam_bridge_ticket_hex(hex, sizeof hex) == -1);
    setenv("FAKE_STEAM_TICKET", "never", 1);
    CHECK(steam_bridge_ticket_ask("foolish"));
    CHECK(frames_to_ticket(hex, sizeof hex) == 0);

    // A name is cut at a whole character.
    setenv("FAKE_STEAM_PERSONA", "Жан", 1);
    CHECK(steam_bridge_persona_name(name, 4) == 2 && strcmp(name, "Ж") == 0);
    CHECK(steam_bridge_persona_name(name, sizeof name) == 6);

    CHECK(steam_bridge_unlock_achievement("ACH_FIRST_WIN") && steam_bridge_store_stats());
    uint8_t in[3] = { 1, 2, 3 }, back[8];
    CHECK(steam_bridge_cloud_write("x.bin", in, 3) && steam_bridge_cloud_read("x.bin", back, 8) == 3 && back[2] == 3);
    steam_bridge_shutdown();
    CHECK(!steam_bridge_is_available() && !steam_bridge_unlock_achievement("ACH_FIRST_WIN"));

    if (g_bad) return 1;
    printf("ok steam_bridge_test: init, relaunch, ticket, name, achievements and cloud\n");
    return 0;
}
