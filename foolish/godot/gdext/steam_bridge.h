// steam_bridge.h - Flat C Steamworks bridge (runtime dlopen of libsteam_api).
#ifndef FOOLISH_STEAM_BRIDGE_H
#define FOOLISH_STEAM_BRIDGE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

// Initializes Steamworks if libsteam_api is present and Steam is running.
// Returns true when connected to a live Steam client, false in local fallback mode.
bool steam_bridge_init(uint32_t app_id);
void steam_bridge_shutdown(void);
void steam_bridge_run_callbacks(void);

bool     steam_bridge_is_available(void);
uint64_t steam_bridge_user_id(void);
// Copies Steam persona name into out (NUL-terminated). Returns length.
int      steam_bridge_persona_name(char *out, size_t cap);

// Requests a Web API auth ticket (identity = "foolish") and writes lowercase hex into out.
// Returns hex length (>0) on success, 0 if unavailable or pending.
int      steam_bridge_auth_ticket_hex(const char *identity, char *out, size_t cap);

// Achievements.
bool     steam_bridge_unlock_achievement(const char *api_name);
bool     steam_bridge_store_stats(void);

// Rich Presence (e.g. key="status", value="Playing vs Cordite").
bool     steam_bridge_set_rich_presence(const char *key, const char *value);
void     steam_bridge_clear_rich_presence(void);

// Steam Cloud (ISteamRemoteStorage) binary file read/write.
bool     steam_bridge_cloud_write(const char *filename, const uint8_t *data, int len);
int      steam_bridge_cloud_read(const char *filename, uint8_t *out, int cap);

#endif
