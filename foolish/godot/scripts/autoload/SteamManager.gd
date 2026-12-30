extends Node

# SteamManager.gd - Manages Steam identity, Option A username collision flow,
# account linking (Steam <-> Plain <-> Apple), Rich Presence, and Achievements.

signal auth_ready(username: String)
signal username_collision(suggested_name: String, reason: String)
signal achievement_unlocked(api_name: String, title: String, description: String)

var steam_available: bool = false
var steam_persona: String = "Player"
var _pending_ticket_hex: String = ""

func sanitize_persona(raw: String) -> String:
    var cleaned := raw.replace("%", "").strip_edges()
    if cleaned.length() > 32:
        cleaned = cleaned.substr(0, 32)
    return cleaned if cleaned != "" else "Player"

# Option A Steam Auth flow:
# 1. Send Steam ticket with no username. Existing Steam accounts sign in at once.
# 2. If server answers CBW_ACCOUNT_E_NEEDS_NAME, retry automatically with Steam persona name.
# 3. If server answers CBW_ACCOUNT_E_EXISTS (collision), emit username_collision so the UI
#    offers "Sign in & Link existing account" or "Pick another username".
func sign_in_with_steam(ticket_hex: String, persona: String) -> void:
    _pending_ticket_hex = ticket_hex
    steam_persona = sanitize_persona(persona)
    var a := await BackendClient.steam_sign_in(ticket_hex, "", false)
    if a["ok"]:
        auth_ready.emit(BackendClient.username)
    elif a["why"] == BackendClient.WHY_ACCOUNT and a["code"] == BackendClient.ACCOUNT_E_NEEDS_NAME:
        await submit_steam_username(steam_persona)

func submit_steam_username(chosen_name: String) -> void:
    var clean := sanitize_persona(chosen_name)
    var a := await BackendClient.steam_sign_in(_pending_ticket_hex, clean, false)
    if a["ok"]:
        auth_ready.emit(BackendClient.username)
    elif a["why"] == BackendClient.WHY_ACCOUNT and a["code"] == BackendClient.ACCOUNT_E_EXISTS:
        username_collision.emit(clean, "taken")

# Option A escape hatch: sign into existing plain foolish.cards account, then link Steam via CBW_OIDC_LINK
# (or sign in directly when launched without an active Steam ticket).
func sign_in_and_link_existing(existing_name: String, password: String) -> bool:
    if not (await BackendClient.sign_in(existing_name, password))["ok"]:
        return false
    if _pending_ticket_hex != "" and not (await BackendClient.steam_sign_in(_pending_ticket_hex, "", true))["ok"]:
        return false
    auth_ready.emit(BackendClient.username)
    return true
