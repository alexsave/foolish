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
    var body := BackendClient.encode_steam_oidc(ticket_hex, "foolish", "", false)
    var res := await BackendClient.post_binary("/v1/auth/oidc", body)
    if res["status"] == 200 and BackendClient.apply_session_body(res["body"]):
        auth_ready.emit(BackendClient.username)
        return
    var ref := BackendClient.parse_refusal(res["body"])
    if ref["why"] == BackendClient.CBW_WHY_ACCOUNT and ref["code"] == BackendClient.CBW_ACCOUNT_E_NEEDS_NAME:
        await submit_steam_username(steam_persona)

func submit_steam_username(chosen_name: String) -> void:
    var clean := sanitize_persona(chosen_name)
    var body := BackendClient.encode_steam_oidc(_pending_ticket_hex, "foolish", clean, false)
    var res := await BackendClient.post_binary("/v1/auth/oidc", body)
    if res["status"] == 200 and BackendClient.apply_session_body(res["body"]):
        auth_ready.emit(BackendClient.username)
        return
    var ref := BackendClient.parse_refusal(res["body"])
    if ref["why"] == BackendClient.CBW_WHY_ACCOUNT and ref["code"] == BackendClient.CBW_ACCOUNT_E_EXISTS:
        username_collision.emit(clean, "taken")

# Option A escape hatch: sign into existing plain foolish.cards account, then link Steam via CBW_OIDC_LINK.
func sign_in_and_link_existing(existing_name: String, password: String) -> bool:
    var signin_body := BackendClient.encode_plain_signin(existing_name, password)
    var sres := await BackendClient.post_binary("/v1/auth/signin", signin_body)
    if sres["status"] != 200 or not BackendClient.apply_session_body(sres["body"]):
        return false
    var link_body := BackendClient.encode_steam_oidc(_pending_ticket_hex, "foolish", "", true)
    var lres := await BackendClient.post_binary("/v1/auth/oidc", link_body, BackendClient.access_token)
    if lres["status"] == 204:
        auth_ready.emit(BackendClient.username)
        return true
    return false
