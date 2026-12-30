extends Node

# GameSession.gd - Owns the native C FoolishKernel instance, polls Steamworks
# callbacks, syncs achievements, and decodes binary snapshots for TableScene.

signal anim_plan_received(steps: Array)
# The sound cues of the same push: [{at_ms, kind (ANIM_CUE_*), hits, n_cards, undoes}].
signal anim_cues_received(cues: Array)

var kernel: Object = null
var selected_bot_key: String = "handwritten"
var selected_players: int = 2
var rule_no_pass: bool = false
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
# What the last push that flew a card played.
var _last_steps: Array = []
var _last_cues: Array = []

const ASK_JOIN := 1
const ASK_START := 2
const ASK_ADD_BOT := 3
const ASK_EXIT := 4
const ASK_CONTINUE := 5
const ASK_REARRANGE_PLAYERS := 7
const ASK_UPDATE_NAME := 8
const ASK_SET_RULES := 9
const ASK_BUMP := 10

# The server's lists (gdext/server_lists.h). The kernel reads each body and puts its rows
# in the order a screen shows.
const LIST_LIVE := 0
const LIST_GAMES := 23
const LIST_BOTS := 25
const LIST_BOARD := 26
const LIST_HISTORY := 27
const LIST_TOTALS := -1

const STATUS_WAITING := 0
const STATUS_PLAYING := 1
const STATUS_GAME_OVER := 2
const PLAYER_READY := 1

# Reads a list from the server: its row count, or -1 when the read failed.
func _load_list(kind: int, path: String) -> int:
    if kernel == null:
        return -1
    var res := await BackendClient.get_binary(path, BackendClient.access_token)
    if int(res["status"]) != 200:
        return -1
    return int(kernel.call("list_load", kind, res["body"]))

func _text(kind: int, row: int, field: int) -> String:
    return kernel.call("list_text", kind, row, field)

func _game_row(kind: int, row: int) -> Dictionary:
    var a: PackedInt32Array = kernel.call("list_ints", kind, row)
    if a.is_empty():
        return {}
    var seats: Array[Dictionary] = []
    for s in range(a[1]):
        var at := 10 + s * 3
        seats.append({
            "status": a[at], "is_ai": a[at + 1] != 0, "hand_count": a[at + 2],
            "name": _text(kind, row, 10 + s), "id": _text(kind, row, 20 + s),
        })
    return {
        "gid": _text(kind, row, 0), "title": _text(kind, row, 1), "status": a[0], "my_seat": a[2],
        "power_suit": a[3], "deck_left": a[4], "defender": a[5], "first_attacker": a[6],
        "passing": a[7] != 0, "can_set_rules": a[8] != 0, "can_join": a[9] != 0, "seats": seats,
    }

# Every game I sit at, or null when the read failed.
func fetch_games() -> Variant:
    var n := await _load_list(LIST_GAMES, "/v1/games")
    if n < 0:
        return null
    var out: Array[Dictionary] = []
    for i in range(n):
        out.append(_game_row(LIST_GAMES, i))
    return out

# The game on screen, with a game row's fields and my_seat -1 for a watcher.
func live_game() -> Dictionary:
    return _game_row(LIST_LIVE, 0) if kernel != null else {}

# The server's bots, weakest first: [{id, name}], or null when the read failed.
func fetch_bots() -> Variant:
    var n := await _load_list(LIST_BOTS, "/v1/bots")
    if n < 0:
        return null
    var out: Array[Dictionary] = []
    for i in range(n):
        out.append({"id": _text(LIST_BOTS, i, 0), "name": _text(LIST_BOTS, i, 1)})
    return out

# The best players: [{rank, is_ai, elo, games, id, name}], or null when the read failed.
func fetch_leaderboard() -> Variant:
    var n := await _load_list(LIST_BOARD, "/v1/leaderboard")
    if n < 0:
        return null
    var out: Array[Dictionary] = []
    for i in range(n):
        var a: PackedInt32Array = kernel.call("list_ints", LIST_BOARD, i)
        out.append({
            "rank": a[0], "is_ai": a[1] != 0, "elo": a[2], "games": a[3],
            "id": _text(LIST_BOARD, i, 0), "name": _text(LIST_BOARD, i, 1),
        })
    return out

# My finished games, the newest first: {stats, rows}, or null when the read failed.
func fetch_history() -> Variant:
    var n := await _load_list(LIST_HISTORY, "/v1/history")
    if n < 0:
        return null
    var t: PackedInt32Array = kernel.call("list_ints", LIST_HISTORY, LIST_TOTALS)
    var rows: Array[Dictionary] = []
    for i in range(n):
        var a: PackedInt32Array = kernel.call("list_ints", LIST_HISTORY, i)
        var names := PackedStringArray()
        for s in range(a[0]):
            names.append(_text(LIST_HISTORY, i, 10 + s))
        rows.append({
            "id": _text(LIST_HISTORY, i, 0), "names": names, "seat": a[1], "rank": a[2], "fool": a[3],
            "seconds": a[4], "survived": a[5] != 0, "created": a[6],
        })
    return {
        "stats": {"rated": t[0] != 0, "rating": t[1], "games": t[2], "fools": t[3], "survival": t[4]},
        "rows": rows,
    }

# A stored name as a player reads it: a bot is its city in the player's language.
func display_name(stored: String) -> String:
    if kernel == null:
        return stored
    var n: String = kernel.call("bot_nickname", stored)
    if n.begins_with("="):
        return n.substr(1)
    var parts := n.split(" ")
    return "%s %s" % [I18n.t("bot." + parts[0]), parts[1]]

func is_bot_name(stored: String) -> bool:
    return stored.begins_with("%")

# Makes `gid` the game on screen: reads it and opens its stream.
func open_server_game(gid: String) -> bool:
    server_game_id = gid
    is_online = true
    if not await read_server_game():
        leave_server_game()
        return false
    BackendClient.connect_game_stream(gid)
    return true

# The screens hold no game any more. My seat stays mine.
func leave_server_game() -> void:
    BackendClient.disconnect_game_stream()
    server_game_id = ""
    is_online = false

# Sits down at `gid` and makes it the game on screen.
func join_server_game(gid: String) -> bool:
    if not await _lobby_ask(ASK_JOIN, gid):
        return false
    server_game_id = gid
    is_online = true
    BackendClient.connect_game_stream(gid)
    return true

# One edit of a lobby. The answer is my view of the table after it, so the board is new
# when this returns.
func _lobby_ask(kind: int, gid: String, text: String = "", is_bot: bool = false) -> bool:
    if kernel == null or gid == "" or not BackendClient.is_signed_in():
        return false
    return await _post_ask(kernel.call("encode_lobby_ask", kind, gid, text, is_bot))

func _post_ask(body: PackedByteArray) -> bool:
    if body.is_empty():
        return false
    var res := await BackendClient.post_binary("/v1/meta", body, BackendClient.access_token)
    if int(res["status"]) != 200:
        return false
    kernel.call("apply_server_view", res["body"])
    _board_changed = true
    return true

func rename_server_game(title: String) -> bool:
    return await _lobby_ask(ASK_UPDATE_NAME, server_game_id, title)

func reorder_server_players(ids: PackedStringArray) -> bool:
    return await _lobby_ask(ASK_REARRANGE_PLAYERS, server_game_id, ",".join(ids))

# Takes the seat of `id`, a bot's or a player's (mine too).
func remove_server_player(id: String, is_bot: bool) -> bool:
    return await _lobby_ask(ASK_EXIT, server_game_id, id, is_bot)

func set_server_passing(passing: bool) -> bool:
    if kernel == null:
        return false
    return await _post_ask(kernel.call("encode_ask", ASK_SET_RULES, server_game_id, "", passing))

# Goes to the table, and plays there the push that dealt it: the lobby was on screen when
# that push came.
func open_table() -> void:
    var steps := _last_steps
    var cues := _last_cues
    get_tree().change_scene_to_file("res://scenes/TableScene.tscn")
    if steps.is_empty():
        return
    await get_tree().scene_changed
    if not cues.is_empty():
        anim_cues_received.emit(cues)
    anim_plan_received.emit(steps)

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
    return await _post_ask(kernel.call("encode_ask", ASK_ADD_BOT, server_game_id, bot_id, true))

func start_server_game() -> bool:
    if not is_online or server_game_id == "" or kernel == null:
        return false
    var body: PackedByteArray = kernel.call("encode_ask", ASK_START, server_game_id, "", true)
    var res := await BackendClient.post_binary("/v1/meta", body, BackendClient.access_token)
    if res["status"] != 200:
        return false
    # The push brings the board and the flights of the deal. The answer has no flights, so
    # it is not applied; with no stream, the next poll reads the board.
    if not BackendClient.is_streaming(server_game_id):
        _needs_read = true
    return true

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
    flush_achievements()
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
# The role marks at this frame (foolish_bridge.h fb_roles_at).
func roles_at(plan_ms: int, delta: float) -> Dictionary:
    if kernel == null:
        return {}
    var a: PackedInt32Array = kernel.call("roles_at", plan_ms, int(delta * 1e6))
    if a.is_empty():
        return {}
    var coins: Array[Dictionary] = []
    for s in range(a[0]):
        coins.append({"mark": a[1 + s * 2], "width": a[2 + s * 2] / 1e6})
    var at := 1 + a[0] * 2
    var flights: Array[Dictionary] = []
    for i in range(a[at]):
        flights.append({"mark": a[at + 2 + i * 3], "from": a[at + 3 + i * 3], "to": a[at + 4 + i * 3]})
    var way := a[at + 1] / 1e6
    at += 2 + a[at] * 3
    return {"coins": coins, "flights": flights, "way": way, "strike": _strike_at(a, at)}

func _strike_at(a: PackedInt32Array, at: int) -> Dictionary:
    if a[at] == 0:
        return {}
    return {"take": kernel.call("cue_take", a[at + 1]), "start_ms": a[at + 2],
        "gain_db": linear_to_db(a[at + 3] / 1000.0), "pitch": a[at + 4] / 1000.0, "backwards": a[at + 5] != 0}

# The end of the game on screen (foolish_bridge.h fb_finish), or {} with no board.
func finish(sound := false) -> Dictionary:
    if kernel == null:
        return {}
    var a: PackedInt32Array = kernel.call("finish", int(sound))
    if a.is_empty():
        return {}
    var rows: Array[Dictionary] = []
    for i in range(a[4]):
        var r := 5 + i * 6
        rows.append({"place": a[r], "seat": a[r + 1], "mine": a[r + 2] != 0,
            "before": a[r + 3], "after": a[r + 4], "change": a[r + 5]})
    return {"over": a[0] != 0, "rated": a[1] != 0, "drawn": a[2] != 0, "wants_read": a[3] != 0,
        "rows": rows, "strike": _strike_at(a, 5 + a[4] * 6)}

# The finished game goes back to its lobby.
func continue_server_game() -> bool:
    return kernel != null and await _post_ask(kernel.call("encode_ask", ASK_CONTINUE, server_game_id, "", false))

# One key press (key_play.h), or key -1 for the state of the cursor.
func key(k: int, mods: int, selected: Array) -> Dictionary:
    if kernel == null:
        return {}
    var a: PackedInt32Array = kernel.call("key", k, mods, pack_cards(selected))
    if a.is_empty():
        return {}
    var cards: Array[Dictionary] = []
    for i in range(a[5]):
        cards.append({"suit": a[6 + i * 2], "value": a[7 + i * 2]})
    return {"act": a[0], "cursor": a[1], "aims": a[2] != 0, "aim": a[3], "target": a[4], "cards": cards}

func hand_swap(a: Dictionary, b: Dictionary) -> bool:
    return kernel != null and bool(kernel.call("hand_swap", pack_cards([a, b])))

# Saves the order of my hand on the server. A refused order goes back.
func save_hand_order() -> void:
    var body: PackedByteArray = kernel.call("encode_hand_order", server_game_id)
    if body.is_empty():
        return
    var res := await BackendClient.post_binary("/v1/meta", body, BackendClient.access_token)
    if res["status"] != 200:
        kernel.call("hand_swap", PackedByteArray())
        _board_changed = true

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
    flush_achievements()    # any seat's move can unlock one of mine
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
            cues.append({"at_ms": raw[at], "kind": raw[at + 1], "hits": raw[at + 2], "n_cards": raw[at + 3], "undoes": raw[at + 4], "strikes": []})
            at += 5
    # What each cue plays, by the kernel's voice: `take` is a file in assets/audio, and
    # start_ms counts from the start of the plan. A cue of several cards has a strike each.
    if at < raw.size():
        var n_strikes := raw[at]
        at += 1
        for _i in range(n_strikes):
            cues[raw[at]]["strikes"].append({
                "take": kernel.call("cue_take", raw[at + 1]), "start_ms": raw[at + 2],
                "gain_db": linear_to_db(raw[at + 3] / 1000.0), "pitch": raw[at + 4] / 1000.0, "backwards": raw[at + 5] != 0})
            at += 6
    _last_steps = steps
    _last_cues = cues
    if cues.size() > 0:
        anim_cues_received.emit(cues)
    if steps.size() > 0:
        print("E2E_ANIM_PLAN steps=%d" % steps.size())
        anim_plan_received.emit(steps)
    else:
        _board_changed = true

# Where the last push's plan stands `elapsed_ms` after its start, or {} when no push has
# moved a card. Ask until `done` and not `deck_lifted`.
func plan_at(elapsed_ms: int) -> Dictionary:
    if kernel == null:
        return {}
    var a: PackedInt32Array = kernel.call("plan_at", elapsed_ms)
    if a.is_empty():
        return {}
    var veiled: Array[Dictionary] = []
    var at := 14 + a[13]
    for i in range(a[at]):
        veiled.append({"suit": a[at + 1 + i * 2], "value": a[at + 2 + i * 2]})
    var row: Array[Dictionary] = []
    var r := at + 2 + a[at] * 2
    for i in range(a[r]):
        var c := r + 1 + i * 5
        row.append({"atk_suit": a[c], "atk_val": a[c + 1], "def_suit": a[c + 2], "def_val": a[c + 3],
            "atk_flies": a[c + 4] & 1 != 0, "def_flies": a[c + 4] & 2 != 0, "turned": a[c + 4] & 4 != 0})
    return {
        "step": a[0], "elapsed_ms": a[1], "landed": a[2], "next_ms": a[3], "done": a[4] != 0,
        "deck_pile": a[5], "deck_badge": a[6], "discard": a[7], "deck_lifted": a[8] != 0,
        "flipped_suit": a[9], "flipped_val": a[10], "trump_flight_suit": a[11], "trump_flight_val": a[12],
        "hand": Array(a.slice(14, at)), "veiled_cards": veiled,
        "show_trump_icon": a[at + 1 + a[at] * 2] != 0, "battles": row,
    }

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

func start_local_match(bot_key: String, num_players: int, no_pass: bool) -> void:
    selected_bot_key = bot_key
    selected_players = clampi(num_players, 2, 8)
    rule_no_pass = no_pass
    is_online = false
    if kernel != null:
        kernel.call("new_local_game", selected_players, selected_bot_key, rule_no_pass)
        flush_achievements()
    get_tree().change_scene_to_file("res://scenes/TableScene.tscn")

func flush_achievements() -> void:
    if kernel == null:
        return
    var mask: int = kernel.call("take_unlocked_achievements")
    if mask == 0:
        return
    for i in range(64):
        if (mask & (1 << i)) != 0:
            SteamManager.achievement_unlocked.emit(kernel.call("achievement_text", i, 0),
                kernel.call("achievement_text", i, 1), kernel.call("achievement_text", i, 2))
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
