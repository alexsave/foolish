extends SceneTree
# One game from the dashboard to the lobby after it, with mouse events only, then one with
# the keys at the table. The test reads the rules to choose a card; each step itself goes
# through the viewport, as a player's does. OUT names a folder for pictures.

const WebText := preload("res://scripts/ui/WebText.gd")

var _gs: Node
var _i18n: Node
var _sent := 0
var _lost := 0          # input that did not change the game
var _ways := {}
var _last := ""
var _out_shot := false

func _mouse(at: Vector2, pressed = null, held := false) -> void:
    var ev: InputEventMouse
    if pressed == null:
        ev = InputEventMouseMotion.new()
    else:
        ev = InputEventMouseButton.new()
        ev.button_index = MOUSE_BUTTON_LEFT
        ev.pressed = pressed
    ev.button_mask = MOUSE_BUTTON_MASK_LEFT if held else 0
    ev.position = at
    ev.global_position = at
    root.push_input(ev, true)
    await process_frame

func _click(at: Vector2) -> void:
    await _mouse(at)
    await _mouse(at, true, true)
    await _mouse(at, false)

func _press(k: Key) -> void:
    for down in [true, false]:
        var ev := InputEventKey.new()
        ev.keycode = k
        ev.pressed = down
        root.push_input(ev, true)
    await process_frame

# The middle of the button that says `label`.
func _button(label: String) -> Vector2:
    for b in root.find_children("*", "BaseButton", true, false):
        if not b.is_visible_in_tree():
            continue
        for t in b.find_children("*", "Control", true, false):
            if t.get_script() == WebText and "".join(t._runs.map(func(r): return r["t"])).strip_edges().ends_with(label):
                return b.global_position + b.size / 2.0
    return Vector2(-1, -1)

func _push_button(label: String, secs := 5.0) -> bool:
    var t0 := Time.get_ticks_msec()
    while Time.get_ticks_msec() - t0 < secs * 1000:
        var at := _button(label)
        if at.x >= 0:
            await _click(at)
            return true
        await process_frame
    print("E2E_FAIL no button '%s' in %s" % [label, current_scene.name if current_scene else "?"])
    return false

func _until(f: Callable, secs: float) -> bool:
    var t0 := Time.get_ticks_msec()
    while Time.get_ticks_msec() - t0 < secs * 1000:
        if f.call():
            return true
        await process_frame
    return false

func _in(scene: String) -> bool:
    return current_scene != null and current_scene.name == scene

func _picture(name: String) -> void:
    if OS.get_environment("OUT") == "":
        return
    await RenderingServer.frame_post_draw
    root.get_texture().get_image().save_png("%s/%s.png" % [OS.get_environment("OUT"), name])

func _card_at(c: Dictionary) -> Vector2:
    var n: Control = current_scene._hand_nodes["%d-%d" % [c["suit"], c["value"]]]
    return n.global_position + n.size / 2.0

func _place(c: Dictionary) -> int:
    var hand: Array = current_scene._snap["viewer_hand"]
    for i in hand.size():
        if hand[i]["suit"] == c["suit"] and hand[i]["value"] == c["value"]:
            return i
    return -1

func _play(c: Dictionary, bit: int, keys: bool) -> void:
    var names := {_gs.PILL_ATTACK: ["attack", KEY_A], _gs.PILL_COVER: ["cover", KEY_C], _gs.PILL_PASS: ["pass", KEY_P]}
    var i := _place(c)
    var way := _sent % 3
    if keys and way != 0 and i >= 0 and i < 10:
        _ways["letter"] = _ways.get("letter", 0) + 1
        await _press(KEY_0 if i == 9 else KEY_1 + i)
        await _press(names[bit][1])
    elif keys:
        _ways["arrow"] = _ways.get("arrow", 0) + 1
        for _n in 60:
            if int(_gs.key(-1, 0, []).get("cursor", -1)) == i: break
            await _press(KEY_RIGHT)
        await _press(KEY_UP)
        if _gs.key(-1, 0, []).get("aims", false):
            await _press(KEY_UP)
    elif way == 0 and bit != _gs.PILL_PASS:
        _ways["drag"] = _ways.get("drag", 0) + 1
        var from := _card_at(c)
        var to := Vector2(640, 330)
        if bit == _gs.PILL_COVER:
            var at := int(_gs.play_info([c])["best_cover"])
            for cell in current_scene._cells.values():
                if cell["idx"] == at:
                    to = cell["atk"].get_global_transform() * (cell["atk"].size / 2.0)
        await _mouse(from)
        await _mouse(from, true, true)
        for k in range(1, 7):
            await _mouse(from.lerp(to, k / 6.0), null, true)
        _last = str([c, to, current_scene._drag, current_scene._drop_target(to), current_scene._hand_nodes.keys()])
        await _mouse(to, false)
    else:
        _ways["click"] = _ways.get("click", 0) + 1
        await _click(_card_at(c))
        var b: Control = current_scene._pill_buttons[bit]
        if b.visible:
            await _click(b.global_position + b.size / 2.0)

func _board() -> String:
    var s: Dictionary = _gs.get_snapshot()
    return str([s["viewer_hand"].size(), s["battles"], s["defender"], s["status"], s["good_mask"]])

func _one_game(keys: bool) -> bool:
    if not await _push_button(_i18n.t("create_new_game")): return false
    if not await _until(_in.bind("Lobby"), 8): return false
    for n in 2:
        await _until(func(): return current_scene._seats.size() == n + 1 and not current_scene._bots.is_empty(), 5)
        var bot: Dictionary = current_scene.open_bots()[0]
        if not await _push_button(_i18n.t("add_bot_named", {"name": _gs.display_name(bot["name"])})): return false
    if not await _until(func(): return current_scene._seats.size() == 3 and current_scene._adding.is_empty(), 5): return false
    if not await _push_button(_i18n.t("ready")): return false
    if not await _until(_in.bind("TableScene"), 10): return false
    var t0 := Time.get_ticks_msec()
    while Time.get_ticks_msec() - t0 < 110000:
        await process_frame
        if _in("WinScreen"):
            break
        if not _in("TableScene") or current_scene._plan_active or not current_scene._active_flights.is_empty():
            continue
        var s: Dictionary = current_scene._snap
        if s.is_empty() or int(s["status"]) != 1:
            continue
        if s["viewer_hand"].is_empty():
            if not _out_shot:
                _out_shot = true
                await _picture("out")
            continue
        var was := _board()
        var acted := false
        var hand: Array = s["viewer_hand"].duplicate()
        hand.sort_custom(func(a, b): return a["value"] + (20 if a["suit"] == s["trump_suit"] else 0) < b["value"] + (20 if b["suit"] == s["trump_suit"] else 0))
        for c in hand:
            var pills := int(_gs.play_info([c]).get("pills", 0))
            for bit in [_gs.PILL_COVER, _gs.PILL_PASS, _gs.PILL_ATTACK]:
                if pills & bit and current_scene._hand_nodes.has("%d-%d" % [c["suit"], c["value"]]):
                    await _play(c, bit, keys)
                    acted = true
                    break
            if acted: break
        if not acted:
            for p in [[_gs.PILL_PICKUP, KEY_U], [_gs.PILL_GOOD, KEY_G]]:
                var b: Control = current_scene._pill_buttons[p[0]]
                if b.visible:
                    acted = true
                    if keys: await _press(p[1])
                    else: await _click(b.global_position + b.size / 2.0)
                    break
        if acted:
            _sent += 1
            if not await _until(func(): return not _in("TableScene") or _board() != was, 2.5):
                _lost += 1
                print("LOST ", was, " ways ", _ways, _last)
    if not _in("WinScreen"):
        print("E2E_FAIL no end, board ", _board()); return false
    await create_timer(1.0).timeout
    await _picture("win")
    if not await _push_button(_i18n.t("continue_to_lobby")): return false
    if not await _until(_in.bind("Lobby"), 8): return false
    await create_timer(0.5).timeout
    await _picture("lobby_after")
    return true

func _initialize() -> void:
    root.size = Vector2i(1280, 720)
    _gs = root.get_node("GameSession")
    _i18n = root.get_node("I18n")
    for _i in 3: await process_frame
    var res: Dictionary = await root.get_node("BackendClient").sign_up("FULL%d" % (Time.get_ticks_usec() % 1000000), "FullPass123!")
    if not res["ok"]:
        print("E2E_FAIL signup"); quit(1); return
    var keys := OS.get_environment("KEYS") == "1"
    change_scene_to_file("res://scenes/Dashboard.tscn")
    await scene_changed
    var t0 := Time.get_ticks_msec()
    var done: bool = await _one_game(keys)
    var ok := done and _lost == 0 and _sent >= 5
    print("E2E_FULL_GAME ok=%s by=%s done=%s sent=%d lost=%d ways=%s seconds=%d" % [ok, "keys" if keys else "mouse",
        done, _sent, _lost, _ways, (Time.get_ticks_msec() - t0) / 1000])
    quit(0 if ok else 1)
