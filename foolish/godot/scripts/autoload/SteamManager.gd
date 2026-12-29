extends Node

# SteamManager.gd - Manages Steam identity, Option A username collision flow,
# account linking (Steam <-> Plain <-> Apple), Rich Presence, and Achievements.

signal auth_ready(username: String)
signal username_collision(suggested_name: String, reason: String)
signal achievement_unlocked(api_name: String, title: String, description: String)

var steam_available: bool = false
var steam_persona: String = "Player"
var _pending_ticket_hex: String = ""

const ACHIEVEMENTS: Array[Dictionary] = [
    {"id": "ACH_FIRST_WIN", "title": "First Victory", "desc": "Win your first game of Foolish."},
    {"id": "ACH_WINS_10", "title": "Seasoned Player", "desc": "Win 10 games of Foolish."},
    {"id": "ACH_WINS_100", "title": "Durak Veteran", "desc": "Win 100 games of Foolish."},
    {"id": "ACH_BEAT_RANDOM", "title": "Beginner's Luck", "desc": "Beat the Random bot for the first time."},
    {"id": "ACH_BEAT_SIMPLE_HEURISTIC", "title": "Rule of Thumb", "desc": "Beat the Simple Heuristic bot."},
    {"id": "ACH_BEAT_HANDWRITTEN", "title": "By the Book", "desc": "Beat the Handwritten bot."},
    {"id": "ACH_BEAT_ESPRESSO", "title": "Short Shot", "desc": "Beat the Espresso bot."},
    {"id": "ACH_BEAT_ROBUSTA", "title": "Dark Roast", "desc": "Beat the Robusta bot."},
    {"id": "ACH_BEAT_FIRECRACKER", "title": "Spark", "desc": "Beat the Firecracker bot."},
    {"id": "ACH_BEAT_GUNPOWDER", "title": "Black Match", "desc": "Beat the Gunpowder bot."},
    {"id": "ACH_BEAT_BLACKPOWDER", "title": "Heavy Charge", "desc": "Beat the Blackpowder bot."},
    {"id": "ACH_BEAT_CORDITE", "title": "Smokeless", "desc": "Beat the Cordite bot."},
    {"id": "ACH_BEAT_OCTOGEN", "title": "Grandmaster of Durak", "desc": "Beat the Octogen bot."},
    {"id": "ACH_FIRST_ATTACK", "title": "First Blood", "desc": "Play your first attack or throw-in."},
    {"id": "ACH_FIRST_COVER", "title": "Shield Up", "desc": "Cover an attacking card for the first time."},
    {"id": "ACH_FIRST_PASS", "title": "Pass the Buck", "desc": "Transfer an attack for the first time."},
    {"id": "ACH_COVER_6_WITH_7", "title": "67", "desc": "Cover a 6 with a 7."},
    {"id": "ACH_COVER_6_WITH_9", "title": "Nice", "desc": "Cover a 6 with a 9."},
    {"id": "ACH_QUADRUPLE_ATTACK", "title": "Quadruple Attack", "desc": "Attack with all four cards of one rank."},
    {"id": "ACH_WIN_LAST_NONTRUMP_678", "title": "Humble Finisher", "desc": "Win with a non-trump 6, 7, or 8."},
    {"id": "ACH_WIN_NO_TRUMP_EVER", "title": "No Trumps Needed", "desc": "Win without ever holding a trump card."},
    {"id": "ACH_COVER_ALL_6_PLUS", "title": "Full Wall", "desc": "Cover using 6 or more cards in one bout."},
    {"id": "ACH_STALEMATE", "title": "Stalemate", "desc": "Finish a game in a stalemate."},
    {"id": "ACH_COVER_4OAK_WITH_4OAK", "title": "Four for Four", "desc": "Cover 4 of a kind with 4 of a kind."},
    {"id": "ACH_PASS_CHAIN_3", "title": "Hot Potato", "desc": "Pass the attack 3 times in one bout."},
    {"id": "ACH_PASS_CHAIN_4", "title": "Relay Race", "desc": "Pass the attack 4 times in one bout."},
    {"id": "ACH_ROYAL_FLUSH", "title": "Royal Flush", "desc": "Hold 10, J, Q, K, A of one suit at once."},
    {"id": "ACH_WIN_NO_ATTACK", "title": "Pacifist", "desc": "Win without ever attacking."},
    {"id": "ACH_WIN_NO_COVER", "title": "Untouchable", "desc": "Win without ever covering."},
    {"id": "ACH_HOLD_12_AND_WIN", "title": "Heavy Burden", "desc": "Hold 12+ cards at once and still win."},
    {"id": "ACH_COMEBACK_VS_1_CARD", "title": "Against the Wall", "desc": "Beat the last opponent after they held 1 card."},
    {"id": "ACH_USE_LADDER", "title": "Ladder Climber", "desc": "Play a match on the bot ladder."},
    {"id": "ACH_THREE_SIXES", "title": "Triple Sixes", "desc": "Hold or attack with three 6s."},
]

var unlocked_ids: Dictionary = {}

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

func notify_achievement(api_name: String) -> void:
    if unlocked_ids.has(api_name):
        return
    unlocked_ids[api_name] = true
    for def in ACHIEVEMENTS:
        if def["id"] == api_name:
            achievement_unlocked.emit(api_name, def["title"], def["desc"])
            return
