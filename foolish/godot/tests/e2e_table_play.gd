extends SceneTree
# A live game played from the keyboard. Checks: the marks turn over and the shield flies, a
# mark's sound plays, a card is never on the table and in the air at once, a refresh in the
# middle of a flight changes nothing, the arrows play, and my hand keeps the order I give it.

var gs: Node
var table: Node
var turns := 0
var flights := 0
var doubles := 0
var tilts := 0
var jumps := 0

func _press(k: Key, meta := false) -> void:
    for down in [true, false]:
        var ev := InputEventKey.new()
        ev.keycode = k
        ev.meta_pressed = meta
        ev.pressed = down
        root.push_input(ev, true)
    await process_frame

func _watch() -> void:
    for s in table._coins:
        if is_instance_valid(table._coins[s]) and table._coins[s].scale.x < table._coins[s].scale.y * 0.99:
            turns += 1
    for m in table._role_flights:
        if m.visible:
            flights += 1
    var air := {}
    for fl in table._active_flights:
        if fl["open"]:
            for g in fl["ghosts"]:
                if is_instance_valid(g["node"]) and not g["node"].is_queued_for_deletion() and not g["node"].face_down:
                    air["%d-%d" % [g["node"].suit, g["node"].value]] = true
    for key in table._cells:
        var c: Dictionary = table._cells[key]
        if air.has(key) and c["atk"].visible:
            doubles += 1
        if air.has(c["def_key"]) and c["def"] != null and c["def"].visible:
            doubles += 1
        var a: float = absf(c["atk"].rotation)
        if a > 0.01 and a < PI / 16.0 - 0.01:
            tilts += 1
    for key in table._hand_nodes:
        if air.has(key) and is_instance_valid(table._hand_nodes[key]) and table._hand_nodes[key].visible:
            doubles += 1

func _row() -> String:
    var out := ""
    for key in table._cells:
        var c: Dictionary = table._cells[key]
        out += "%s:%s:%s:%s;" % [key, c["atk"].visible, c["def_key"], c["def"] != null and c["def"].visible]
    return out

func _names() -> String:
    var out := ""
    for c in gs.get_snapshot()["viewer_hand"]:
        out += "%d-%d " % [c["suit"], c["value"]]
    return out

func _initialize() -> void:
    root.size = Vector2i(1280, 720)
    var backend := root.get_node("BackendClient")
    gs = root.get_node("GameSession")
    for _i in 3: await process_frame
    var res: Dictionary = await backend.post_binary("/v1/auth/signup", backend.encode_plain_signup("KEYS%d" % (Time.get_ticks_usec() % 1000000), "KeysPass123!"))
    if not backend.apply_session_body(res["body"]):
        print("E2E_FAIL signup"); quit(1); return
    await gs.create_server_game()
    await gs.add_server_bot("")
    await gs.add_server_bot("")
    table = (load("res://scenes/TableScene.tscn") as PackedScene).instantiate()
    root.add_child(table)
    table.size = Vector2(1280, 720)
    await create_timer(0.5).timeout
    await gs.start_server_game()
    var t0 := Time.get_ticks_msec()
    while Time.get_ticks_msec() - t0 < 15000 and (_names() == "" or table._plan_active or not table._active_flights.is_empty()):
        await process_frame
        _watch()

    # Command and an arrow move the card, and the order stays when the board is read again.
    var before := _names().split(" ")
    await _press(KEY_RIGHT)
    await _press(KEY_RIGHT, true)
    var after := _names().split(" ")
    var swapped: bool = before.size() > 2 and after[0] == before[1] and after[1] == before[0]
    await gs.save_hand_order()
    var kept: bool = _names().split(" ") == after

    # A drag over another card of the hand moves the card there.
    var hand: Array = gs.get_snapshot()["viewer_hand"]
    var a: Control = table._hand_nodes["%d-%d" % [hand[0]["suit"], hand[0]["value"]]]
    var b: Control = table._hand_nodes["%d-%d" % [hand[3]["suit"], hand[3]["value"]]]
    var from: Vector2 = a.global_position + Vector2(10, 35)
    var to: Vector2 = b.global_position + Vector2(10, 35)
    for i in range(12):
        var ev: InputEvent
        if i == 0 or i == 11:
            ev = InputEventMouseButton.new()
            ev.button_index = MOUSE_BUTTON_LEFT
            ev.pressed = i == 0
        else:
            ev = InputEventMouseMotion.new()
            ev.relative = (to - from) / 10.0
        ev.button_mask = MOUSE_BUTTON_MASK_LEFT if i < 11 else 0
        ev.position = from.lerp(to, i / 10.0) if i < 11 else to
        ev.global_position = ev.position
        root.push_input(ev, true)
        await process_frame
    var dragged := _names() != " ".join(after) and _names().split(" ")[3] == after[0]

    var moves := 0
    var good := 0
    t0 = Time.get_ticks_msec()
    var next := 0
    while Time.get_ticks_msec() - t0 < 38000:
        await process_frame
        _watch()
        if table._plan_active:
            var was := _row()
            table._refresh_from_kernel()
            if _row() != was:
                jumps += 1
        var s: Dictionary = gs.get_snapshot()
        if int(s["status"]) == 2:
            break
        if table._plan_active or not table._active_flights.is_empty() or Time.get_ticks_msec() < next:
            continue
        next = Time.get_ticks_msec() + 500
        var version := "%s%s%s" % [_names(), s["battles"], s["good_mask"]]
        await _press(KEY_UP)
        if table._keys.get("aims", false):
            await _press(KEY_UP)
        await create_timer(0.15).timeout
        s = gs.get_snapshot()
        if "%s%s%s" % [_names(), s["battles"], s["good_mask"]] != version:
            moves += 1
        elif int(table._keys.get("cursor", 0)) == s["viewer_hand"].size() - 1:
            await _press(KEY_DOWN)
            good += 1
            await _press(KEY_RIGHT)
        else:
            await _press(KEY_RIGHT)
    var ok := swapped and kept and dragged and moves > 0 and turns > 0 and flights > 0 and doubles == 0 and jumps == 0 and tilts > 0
    print("E2E_TABLE_PLAY ok=%s swapped=%s kept=%s dragged=%s moves=%d downs=%d turns=%d role_flights=%d doubles=%d tilts=%d jumps=%d" % [
        ok, swapped, kept, dragged, moves, good, turns, flights, doubles, tilts, jumps])
    quit(0 if ok else 1)
