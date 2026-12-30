extends SceneTree

# e2e_screens.gd - Plays the Dashboard and the Lobby with real mouse and key events on a
# local cbase, and checks each step against a new read from the server. Exits 1 at the
# first check that fails.
#
#   FOOLISH_BACKEND_URL=http://127.0.0.1:8095 godot --headless --path . -s tests/e2e_screens.gd

const PASS := "ScreenPass123!"

var gs: Node
var me: Node                # BackendClient, the player on screen
var friend: Node            # a second player's own client
var _over := false

func _until(ok: Callable, seconds: float = 6.0) -> bool:
    var t0 := Time.get_ticks_msec()
    while Time.get_ticks_msec() - t0 < seconds * 1000.0:
        if ok.call():
            return true
        await process_frame
    return ok.call()

func check(ok: bool, what: String) -> void:
    if _over:
        return
    print("%s %s" % ["ok  " if ok else "FAIL", what])
    if not ok:
        _over = true
        quit(1)

func _on(scene: String) -> bool:
    return current_scene != null and current_scene.scene_file_path.ends_with(scene + ".tscn")

func _all(n: Node, script: String, out: Array) -> Array:
    if n.is_queued_for_deletion() or (n is CanvasItem and not n.visible):
        return out
    if n.get_script() != null and n.get_script().resource_path.ends_with(script):
        out.append(n)
    for c in n.get_children():
        _all(c, script, out)
    return out

func _said(line: Node) -> String:
    var s := ""
    for r in line._runs:
        s += r["t"]
    return s

func _lines() -> Array:
    return _all(current_scene.page, "WebText.gd", []).map(_said)

# The plank that carries `label`, or null.
func plank(label: String) -> Control:
    for t in _all(current_scene.page, "WebText.gd", []):
        if _said(t) == label and t.get_parent() is Button:
            return t.get_parent()
    return null

func mouse(at: Vector2, down: Variant) -> void:
    var ev: InputEventMouse
    if down == null:
        ev = InputEventMouseMotion.new()
    else:
        ev = InputEventMouseButton.new()
        ev.button_index = MOUSE_BUTTON_LEFT
        ev.pressed = down
    ev.position = at
    ev.global_position = at
    root.push_input(ev, true)
    await process_frame

func click(at: Vector2) -> void:
    await mouse(at, null)
    await mouse(at, true)
    await mouse(at, false)

func press(label: String) -> void:
    var b := plank(label)
    if b == null:
        check(false, "there is a button \"%s\" in %s" % [label, _lines()])
        return
    await click(b.get_global_rect().get_center())

func type_text(s: String) -> void:
    for c in s:
        var ev := InputEventKey.new()
        ev.unicode = c.unicode_at(0)
        ev.pressed = true
        root.push_input(ev, true)
    await process_frame

func key(code: Key) -> void:
    var ev := InputEventKey.new()
    ev.keycode = code
    ev.pressed = true
    root.push_input(ev, true)
    await process_frame

# What the server holds, read again now.
func served() -> Dictionary:
    await gs.read_server_game()
    gs._board_changed = true    # the screen draws this read too
    return gs.live_game()

func names(g: Dictionary) -> Array:
    return g["seats"].map(func(s): return gs.display_name(s["name"]))

func sign_up(client: Node, user: String) -> bool:
    var res: Dictionary = await client.post_binary("/v1/auth/signup", client.encode_plain_signup(user, PASS))
    return client.apply_session_body(res["body"])

func _initialize() -> void:
    root.size = Vector2i(1280, 720)
    await process_frame
    await process_frame
    gs = root.get_node("GameSession")
    me = root.get_node("BackendClient")
    friend = load("res://scripts/autoload/BackendClient.gd").new()
    root.add_child(friend)
    var tag := Time.get_ticks_usec() % 1000000
    var my_name := "SCREEN%d" % tag
    check(await sign_up(me, my_name) and await sign_up(friend, "FRIEND%d" % tag), "two players sign up")
    if not _over:
        await _lobby(my_name)
    if not _over:
        await _dashboard("FRIEND%d" % tag)
    if not _over:
        print("E2E_SCREENS_OK")
        quit(0)

func _lobby(my_name: String) -> void:
    change_scene_to_file("res://scenes/Dashboard.tscn")
    await _until(func(): return _on("Dashboard") and current_scene._loaded)
    check("No games available. Create one or join an existing game." in _lines() or _lines().any(func(l): return l.begins_with("No games")), "a new player's dashboard says that there are no games")
    await press("Create New Game")
    check(await _until(func(): return _on("Lobby") and not current_scene._bots.is_empty()), "Create opens the lobby")
    if _over:
        return
    var lobby := current_scene
    check(lobby._bots[0]["name"] == "%random 1%" or gs.display_name(lobby._bots[0]["name"]) == "Miami 1", "the picker opens on the weakest bot")

    # Rename
    await click(Vector2(640, 28))
    lobby._edit.select_all()
    await type_text("Steam Table")
    await key(KEY_ENTER)
    await _until(func(): return lobby._game["title"] == "Steam Table")
    check((await served())["title"] == "Steam Table", "a new title is on the server")

    # Two chosen bots: the first one, and the one two steps on from the next
    await press("Add Miami 1")
    await _until(func(): return gs.live_game()["seats"].size() == 2)
    await press("›")
    await press("›")
    await press("Add Miami 4")
    await _until(func(): return gs.live_game()["seats"].size() == 3)
    check(names(await served()) == [my_name, "Miami 1", "Miami 4"], "the two chosen bots have seats")

    # Drag my row (the first) to the third place
    await mouse(Vector2(640, 248), true)
    await mouse(Vector2(640, 302), null)
    await mouse(Vector2(640, 356), null)
    await mouse(Vector2(640, 356), false)
    check(names({"seats": lobby._seats}) == ["Miami 1", "Miami 4", my_name], "a drag moves my row on screen")
    lobby._order_timer.start(0.1)
    await _until(func(): return not lobby._order_dirty)
    check(names(await served()) == ["Miami 1", "Miami 4", my_name], "the dragged order is on the server")

    # Remove the bot in the first row
    await click(Vector2(795, 248))
    await _until(func(): return gs.live_game()["seats"].size() == 2)
    check(names(await served()) == ["Miami 4", my_name], "X takes the bot out")

    # The rules
    check((await served())["passing"], "a new game has the passing rule")
    await click(Vector2(531, 223 + 2 * 54 + 24))
    await _until(func(): return not gs.live_game()["passing"])
    check(not (await served())["passing"], "a click on the box turns the passing rule off")

    var gid: String = gs.server_game_id
    var heard: Array = []
    gs.anim_cues_received.connect(func(c: Array): heard.assign(c), CONNECT_ONE_SHOT)
    await press("Ready")
    check(await _until(func(): return _on("TableScene"), 8.0), "Ready starts the game and opens the table")
    if _over:
        return
    _deal(heard)
    var g := await served()
    check(g["gid"] == gid and g["status"] == gs.STATUS_PLAYING and g["seats"][g["my_seat"]]["hand_count"] > 0, "the server dealt the game")

# The plan of the opening deal (gdext fb_plan_at) and the takes of its cues.
func _deal(cues: Array) -> void:
    var a: Dictionary = gs.plan_at(0)
    check(a["deck_pile"] == 36 and a["flipped_suit"] == -1 and a["hand"] == [0, 0] and a["veiled_cards"].size() == 6 and a["deck_lifted"] and not a["done"] and not a["show_trump_icon"],
        "before the deal the stock is full and lifted, and my cards are veiled")
    var z: Dictionary = gs.plan_at(600000)
    check(z["done"] and z["deck_pile"] == 23 and z["deck_badge"] == 24 and z["flipped_suit"] == gs.live_game()["power_suit"] and z["hand"] == [6, 6] and z["veiled_cards"].is_empty() and not z["deck_lifted"],
        "after the deal the stock is down on the trump, the hands are full and no card is veiled")
    var gains := {}
    var plays := 0
    var files := true
    var hits := 0
    for c in cues:
        hits += c["hits"] if not c["strikes"].is_empty() else 0
        for s in c["strikes"]:
            plays += 1
            files = files and ResourceLoader.exists("res://assets/audio/%s.wav" % s["take"])
            if c["kind"] == 15:
                gains[snappedf(s["gain_db"], 0.1)] = true
    check(files and plays >= hits and hits >= 24, "each card of the deal has a take that is in assets/audio")
    check(gains.size() >= 2, "a card that lands at a far seat is softer")

func _dashboard(friend_name: String) -> void:
    # A table of the friend's
    var res: Dictionary = await friend.post_binary("/v1/create", PackedByteArray(), friend.access_token)
    var list: Dictionary = await friend.get_binary("/v1/games", friend.access_token)
    gs.kernel.call("list_load", gs.LIST_GAMES, list["body"])
    var gid: String = gs.kernel.call("list_text", gs.LIST_GAMES, 0, 0)
    check(int(res["status"]) == 200 and gid.length() == 6, "a friend creates a game")

    change_scene_to_file("res://scenes/Dashboard.tscn")
    await _until(func(): return _on("Dashboard") and current_scene._loaded)
    check(current_scene._games.size() == 1 and current_scene._games[0]["status"] == gs.STATUS_PLAYING, "my dashboard has the game that I play")
    await click(Vector2(600, 79))
    await type_text(" " + gid.to_upper())
    await press("Join")
    check(await _until(func(): return _on("Lobby") and not current_scene._game.is_empty()), "Join opens the lobby of the ID")
    if _over:
        return
    var g := await served()
    check(g["gid"] == gid and g["seats"].size() == 2 and g["my_seat"] == 1, "I sit at the friend's table")

    # Back to the dashboard: the friend's rename shows there by the stream alone
    await click(Vector2(32, 32))
    await _until(func(): return _on("Dashboard") and current_scene._loaded and me.is_streaming(""))
    check(current_scene._games.size() == 2 and "Ready: 0/2" in _lines(), "the dashboard lists both games")
    for t in current_scene.find_children("*", "Timer", true, false):
        t.stop()
    var body: PackedByteArray = gs.kernel.call("encode_lobby_ask", gs.ASK_UPDATE_NAME, gid, "Renamed Far Away", false)
    await friend.post_binary("/v1/meta", body, friend.access_token)
    check(await _until(func(): return "Renamed Far Away" in _lines(), 4.0), "the dashboard shows a friend's change")
    if _over:
        return

    # A click on the card opens that game, and my X gives my seat back
    var card: Control = null
    for t in _all(current_scene.page, "WebText.gd", []):
        if _said(t) == "Renamed Far Away":
            card = t.get_parent()
    await click(card.get_global_rect().get_center())
    check(await _until(func(): return _on("Lobby") and gs.live_game().get("gid", "") == gid), "a card opens its game")
    if _over:
        return
    await click(Vector2(795, 302))
    await _until(func(): return gs.live_game()["seats"].size() == 1)
    g = await served()
    check(g["my_seat"] == -1 and names(g) == [friend_name], "my X gives my seat back")
    check(await _until(func(): return plank("Join game") != null and plank("Ready") == null, 3.0), "the lobby offers me a seat")
    await press("Join game")
    await _until(func(): return plank("Ready") != null, 3.0)
    check((await served())["my_seat"] == 1, "Join game seats me again")

    # The door in the corner ends the session on the server too
    var bearer: String = me.access_token
    await click(Vector2(32, 32))
    await _until(func(): return _on("Dashboard") and current_scene._loaded)
    await click(Vector2(1248, 32))
    check(await _until(func(): return _on("SteamAuth"), 4.0) and not me.is_signed_in(), "sign out goes to the sign-in screen")
    check(int((await friend.get_binary("/v1/games", bearer))["status"]) == 401, "the server refuses the old session")
