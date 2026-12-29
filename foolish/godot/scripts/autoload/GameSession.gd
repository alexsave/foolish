extends Node

# GameSession.gd - Owns the native C FoolishKernel instance, polls Steamworks
# callbacks, syncs achievements, and decodes binary snapshots for TableScene.

const BOT_LADDER: Array[Dictionary] = [
    {"key": "random", "label": "Random", "tier": 1},
    {"key": "simple_heuristic", "label": "Simple Heuristic", "tier": 2},
    {"key": "handwritten", "label": "Handwritten", "tier": 3},
    {"key": "espresso", "label": "Espresso", "tier": 4},
    {"key": "robusta", "label": "Robusta", "tier": 5},
    {"key": "firecracker", "label": "Firecracker", "tier": 6},
    {"key": "gunpowder", "label": "Gunpowder", "tier": 7},
    {"key": "blackpowder", "label": "Blackpowder", "tier": 8},
    {"key": "cordite", "label": "Cordite", "tier": 9},
    {"key": "octogen", "label": "Octogen", "tier": 10},
]

signal anim_plan_received(steps: Array)
# The sound cues of the same push: [{at_ms, kind (ANIM_CUE_*), hits, n_cards, undoes}].
signal anim_cues_received(cues: Array)

var kernel: Object = null
var selected_bot_key: String = "handwritten"
var selected_players: int = 2
var rule_no_pass: bool = false
var is_ladder_match: bool = true
var is_online: bool = false
var server_game_id: String = ""

# Where a gesture ends, past a battle index (c/src/legal.h, client_table.h).
const TARGET_TABLE := -1
const TARGET_HAND := -2
const TARGET_COVER_BUTTON := -3

# The action buttons to draw (c/src/legal.h PLAY_PILL_*).
const PILL_ATTACK := 1
const PILL_COVER := 2
const PILL_PASS := 4
const PILL_PICKUP := 8
const PILL_GOOD := 16

const RECONNECT_MS := 3000

# A table whose bot may move and has not for this long gets a nudge, as on the website
# (AnimationContext.tsx).
const BUMP_MS := 5000
var _last_push_ms: int = 0

# A push moved the board and flew no card, so the screen has something to draw.
var _board_changed: bool = false
# The kernel refused a push: the board here is not the one the server is on.
var _needs_read: bool = false
var _last_connect_ms: int = -RECONNECT_MS

const ASK_START := 2
const ASK_ADD_BOT := 3
const ASK_SET_RULES := 9
const ASK_BUMP := 10

func create_server_game() -> String:
    if not BackendClient.is_signed_in() or kernel == null:
        return ""
    var res := await BackendClient.post_binary("/v1/create", PackedByteArray(), BackendClient.access_token)
    if res["status"] == 200:
        var gid: String = kernel.call("apply_server_view", res["body"])
        if gid != "":
            server_game_id = gid
            is_online = true
            BackendClient.connect_game_stream(gid)
            return gid
    return ""

func add_server_bot(bot_id: String = "") -> bool:
    if not is_online or server_game_id == "" or kernel == null:
        return false
    var body: PackedByteArray = kernel.call("encode_ask", ASK_ADD_BOT, server_game_id, bot_id, true)
    var res := await BackendClient.post_binary("/v1/meta", body, BackendClient.access_token)
    if res["status"] == 200:
        await poll_server_game()
        return true
    return false

func start_server_game() -> bool:
    if not is_online or server_game_id == "" or kernel == null:
        return false
    var body: PackedByteArray = kernel.call("encode_ask", ASK_START, server_game_id, "", true)
    var res := await BackendClient.post_binary("/v1/meta", body, BackendClient.access_token)
    if res["status"] == 200:
        await poll_server_game()
        return true
    return false

# Reads the whole game from the server and makes it the board.
func read_server_game() -> bool:
    if not is_online or server_game_id == "" or kernel == null:
        return false
    var res := await BackendClient.get_binary("/v1/games/" + server_game_id, BackendClient.access_token)
    if res["status"] != 200:
        return false
    _needs_read = false
    _board_changed = false
    var gid: String = kernel.call("apply_server_view", res["body"])
    return gid != ""

# True when the screen has a new board to draw.
#
# THE STREAM OWNS THE BOARD WHILE IT IS UP. A push is a delta on the version before
# it, so a GET that lands first makes the kernel refuse the push, and its cards never
# fly. The GET is for a stream that is down and for a push the kernel refused.
func poll_server_game() -> bool:
    if not is_online or server_game_id == "" or kernel == null:
        return false
    if BackendClient.is_streaming(server_game_id) and not _needs_read:
        var changed := _board_changed
        _board_changed = false
        return changed
    if not BackendClient.is_streaming(server_game_id):
        var now := Time.get_ticks_msec()
        if now - _last_connect_ms >= RECONNECT_MS:
            _last_connect_ms = now
            BackendClient.connect_game_stream(server_game_id)
    return await read_server_game()

static func pack_cards(cards: Array) -> PackedByteArray:
    var out := PackedByteArray()
    for c in cards:
        out.append(int(c["suit"]))
        out.append(int(c["value"]))
    return out

# What `cards` dropped on `target` means, by the kernel: the PILL_* bits of the buttons
# to draw, and the battles the cards can cover. {} when I have no seat on this board.
func play_info(cards: Array, target: int = TARGET_COVER_BUTTON) -> Dictionary:
    if kernel == null:
        return {}
    var a: PackedInt32Array = kernel.call("play", pack_cards(cards), target)
    if a.size() < 4:
        return {}
    return {"pills": a[0], "move_type": a[1], "best_cover": a[2], "coverable": Array(a.slice(4, 4 + a[3]))}

# Plays `cards` (one or more) on `target`. The kernel decides if it is an attack, a
# cover or a pass.
func send_server_play(cards: Array, target: int = TARGET_TABLE) -> bool:
    if not is_online or server_game_id == "" or kernel == null:
        return false
    var body: PackedByteArray = kernel.call("encode_play", server_game_id, pack_cards(cards), target)
    if body.is_empty():
        return false
    var res := await BackendClient.post_binary("/v1/action", body, BackendClient.access_token)
    return res["status"] == 200

# The slot of every card of my hand in `width` px, the website's own layout:
# {rows, height, slots: [Rect2]}, the origin at the top left of the hand.
func hand_layout(count: int, width: float) -> Dictionary:
    if kernel == null:
        return {}
    var a: PackedInt32Array = kernel.call("hand_layout", count, int(width))
    if a.size() < 3:
        return {}
    var slots: Array[Rect2] = []
    for i in range(a[0]):
        var at := 3 + i * 4
        slots.append(Rect2(a[at] / 64.0, a[at + 1] / 64.0, a[at + 2] / 64.0, a[at + 3] / 64.0))
    return {"rows": a[1], "height": a[2] / 64.0, "slots": slots}

func send_server_action(move_type: int, s1: int, v1: int, s2: int, v2: int) -> bool:
    if not is_online or server_game_id == "" or kernel == null:
        return false
    var body: PackedByteArray = kernel.call("encode_action", server_game_id, move_type, s1, v1, s2, v2)
    var res := await BackendClient.post_binary("/v1/action", body, BackendClient.access_token)
    return res["status"] == 200

func _ready() -> void:
    BackendClient.ws_cast_received.connect(_on_ws_cast_received)
    if ClassDB.class_exists(&"FoolishKernel"):
        kernel = ClassDB.instantiate(&"FoolishKernel")
        var profile_path := ProjectSettings.globalize_path("user://foolish_profile.bin")
        kernel.call("load_profile", profile_path)
        var persona: String = kernel.call("steam_persona_name")
        if persona != "":
            SteamManager.steam_persona = persona

func _on_ws_cast_received(frame: PackedByteArray) -> void:
    if kernel == null:
        return
    deliver_cast(kernel.call("apply_server_cast", frame))

func deliver_cast(raw: PackedInt32Array) -> void:
    _last_push_ms = Time.get_ticks_msec()
    if raw.is_empty():
        return
    if raw[0] < 0:
        _needs_read = true
        return
    var n_steps := raw[0]
    var steps: Array = []
    var at := 1
    for _i in range(n_steps):
        if at + 11 > raw.size():
            break
        var st := {
            "type": raw[at],
            "seat": raw[at + 1],
            "from": raw[at + 2],
            "to": raw[at + 3],
            "start_ms": raw[at + 4],
            "duration_ms": raw[at + 5],
            "hold_ms": raw[at + 6],
            "has_target": raw[at + 7] != 0,
            "target_suit": raw[at + 8],
            "target_val": raw[at + 9],
            "cards": [],
        }
        var nc := raw[at + 10]
        at += 11
        for _c in range(nc):
            if at + 2 > raw.size():
                break
            st["cards"].append({"suit": raw[at], "value": raw[at + 1]})
            at += 2
        steps.append(st)
    var cues: Array = []
    if at < raw.size():
        var n_cues := raw[at]
        at += 1
        for _i in range(n_cues):
            cues.append({"at_ms": raw[at], "kind": raw[at + 1], "hits": raw[at + 2], "n_cards": raw[at + 3], "undoes": raw[at + 4]})
            at += 5
    if cues.size() > 0:
        anim_cues_received.emit(cues)
    if steps.size() > 0:
        print("E2E_ANIM_PLAN steps=%d" % steps.size())
        anim_plan_received.emit(steps)
    else:
        _board_changed = true

func _process(_delta: float) -> void:
    if kernel != null:
        kernel.call("poll")
        _bump_stalled_bots()

func _bump_stalled_bots() -> void:
    if not is_online or server_game_id == "" or not BackendClient.is_signed_in():
        return
    var now := Time.get_ticks_msec()
    if now - _last_push_ms < BUMP_MS:
        return
    _last_push_ms = now
    if not bool(get_snapshot().get("bot_to_move", false)):
        return
    var body: PackedByteArray = kernel.call("encode_ask", ASK_BUMP, server_game_id, "", false)
    await BackendClient.post_binary("/v1/meta", body, BackendClient.access_token)

func _exit_tree() -> void:
    if kernel != null:
        var profile_path := ProjectSettings.globalize_path("user://foolish_profile.bin")
        kernel.call("save_profile", profile_path)
        kernel.free()
        kernel = null

func start_local_match(bot_key: String, num_players: int, no_pass: bool, ladder: bool) -> void:
    selected_bot_key = bot_key
    selected_players = clampi(num_players, 2, 8)
    rule_no_pass = no_pass
    is_ladder_match = ladder
    is_online = false
    if kernel != null:
        kernel.call("new_local_game", selected_players, selected_bot_key, rule_no_pass, is_ladder_match)
        flush_achievements()
    get_tree().change_scene_to_file("res://scenes/TableScene.tscn")

func flush_achievements() -> void:
    if kernel == null:
        return
    var mask: int = kernel.call("take_unlocked_achievements")
    if mask == 0:
        return
    for i in range(SteamManager.ACHIEVEMENTS.size()):
        if (mask & (1 << i)) != 0:
            SteamManager.notify_achievement(SteamManager.ACHIEVEMENTS[i]["id"])
    var profile_path := ProjectSettings.globalize_path("user://foolish_profile.bin")
    kernel.call("save_profile", profile_path)

func get_snapshot() -> Dictionary:
    if kernel == null:
        return {}
    var a: PackedInt32Array = kernel.call("get_snapshot_ints")
    if a.size() < 24:
        return {}
    var hand_len := a[14]
    var battle_count := a[15]
    var hand_counts: Array[int] = []
    for s in range(8):
        hand_counts.append(a[16 + s])
    var at := 24
    var hand: Array[Dictionary] = []
    for _i in range(hand_len):
        hand.append({"suit": a[at], "value": a[at + 1]})
        at += 2
    var battles: Array[Dictionary] = []
    for _i in range(battle_count):
        battles.append({
            "atk_suit": a[at],
            "atk_val": a[at + 1],
            "def_suit": a[at + 2],
            "def_val": a[at + 3],
        })
        at += 4
    var r := at
    return {
        "viewer_seat": a[r],
        "good_mask": a[r + 1],
        "first_attacker_badge": a[r + 2],
        "defender_badge": a[r + 3],
        "deck_pile": a[r + 4],
        "deck_badge": a[r + 5],
        "show_deck_pile": a[r + 6] != 0,
        "show_deck_spot": a[r + 7] != 0,
        "show_flipped_card": a[r + 8] != 0,
        "show_trump_icon": a[r + 9] != 0,
        "can_set_rules": a[r + 10] != 0,
        "can_join": a[r + 11] != 0,
        "bot_to_move": a[r + 12] != 0,
        "player_status": Array(a.slice(r + 13, r + 21)),
        "is_ai": Array(a.slice(r + 21, r + 29)),
        "status": a[0],
        "num_players": a[1],
        "first_attacker": a[2],
        "defender": a[3],
        "trump_suit": a[4],
        "trump_card_suit": a[5],
        "trump_card_value": a[6],
        "deck_count": a[7],
        "discard_count": a[8],
        "can_pass": a[9] != 0,
        "can_take": a[10] != 0,
        "can_done": a[11] != 0,
        "fool_seat": a[12],
        "is_stalemate": a[13] != 0,
        "hand_counts": hand_counts,
        "viewer_hand": hand,
        "battles": battles,
    }
