// steam_bridge.h - Steamworks through its flat C API. The library is loaded at run time, so
// the client also runs where Steam is not.
#ifndef FOOLISH_STEAM_BRIDGE_H
#define FOOLISH_STEAM_BRIDGE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define STEAM_NONE     0    // no Steam library, no running Steam client, or not the owner
#define STEAM_ON       1
#define STEAM_RELAUNCH 2    // Steam starts the game again: this process must quit now

// Loads libsteam_api from the folder of this library and connects to the Steam client.
int  steam_bridge_init(uint32_t app_id);
void steam_bridge_shutdown(void);
// Call it on each frame: it brings the ticket below.
void steam_bridge_run_callbacks(void);

bool     steam_bridge_is_available(void);
uint64_t steam_bridge_user_id(void);
// Copies the Steam persona name into out, NUL-terminated and cut at a whole character. Returns
// its length; 0 without Steam.
int      steam_bridge_persona_name(char *out, size_t cap);

// The sign-in ticket (GetAuthTicketForWebApi). Steam answers in a callback, so ask once and
// read it on later frames. `identity` names the server that will check it.
#define STEAM_TICKET_HEX_MAX (2560 * 2 + 1)
bool steam_bridge_ticket_ask(const char *identity);
// The ticket in lower-case hex: its length, 0 while Steam has not answered, -1 when there is none.
int  steam_bridge_ticket_hex(char *out, size_t cap);

bool steam_bridge_unlock_achievement(const char *api_name);
bool steam_bridge_store_stats(void);

bool steam_bridge_set_rich_presence(const char *key, const char *value);
void steam_bridge_clear_rich_presence(void);

// Steam Cloud (ISteamRemoteStorage): one small binary file, whole.
bool steam_bridge_cloud_write(const char *filename, const uint8_t *data, int len);
int  steam_bridge_cloud_read(const char *filename, uint8_t *out, int cap);

#endif
