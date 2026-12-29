extends SceneTree

# e2e_cast_drops.gd - Plays 25 seconds of a real game on a local cbase through
# TableScene. Exits 1 when the hand on screen is not the hand the seat holds (the
# watchers' cast replaced the player's board), when the kernel refuses a push (a move
# that never flies), or when no animation plan arrives.
#
#   FOOLISH_BACKEND_URL=http://127.0.0.1:8090 godot --headless --path . -s tests/e2e_cast_drops.gd

const MAX_SECONDS := 25.0
const STALL_MS := 14000

var _pushes := 0
var _refused := 0
var _repeats := 0
var _bad_hands := 0
var _plans := 0

func _wait_frames(n: int) -> void:
    for _i in range(n):
        await process_frame

func _initialize() -> void:
    var backend := root.get_node("BackendClient")
    var gs := root.get_node("GameSession")
    await _wait_frames(3)
    var user := "DROPS%d" % (Time.get_ticks_usec() % 1000000)
    var res: Dictionary = await backend.post_binary("/v1/auth/signup", backend.encode_plain_signup(user, "DropsPass123!"))
    if int(res["status"]) != 200 or not backend.apply_session_body(res["body"]):
        print("E2E_FAIL signup status=%d" % int(res["status"]))
        quit(1)
        return

    # Count at the one place a push enters, then hand the same answer on.
    backend.ws_cast_received.disconnect(gs._on_ws_cast_received)
    backend.ws_cast_received.connect(func(frame: PackedByteArray) -> void:
        _pushes += 1
        var raw: PackedInt32Array = gs.kernel.call("apply_server_cast", frame)
        if raw.is_empty():
            _repeats += 1
        elif raw[0] < 0:
            _refused += 1
        elif raw[0] > 0:
            _plans += 1
        gs.deliver_cast(raw)
    )

    await gs.create_server_game()
    await gs.add_server_bot("")
    await gs.add_server_bot("")
    await gs.start_server_game()
    var table: Node = (load("res://scenes/TableScene.tscn") as PackedScene).instantiate()
    root.add_child(table)

    var t0 := Time.get_ticks_msec()
    var status := 1
    var seen := -1
    var moved_at := t0
    while (Time.get_ticks_msec() - t0) / 1000.0 < MAX_SECONDS:
        await _wait_frames(6)
        var s: Dictionary = gs.get_snapshot()
        status = int(s["status"])
        if s["viewer_hand"].size() != int(s["hand_counts"][int(s["viewer_seat"])]):
            _bad_hands += 1
        if status == 2:
            break
        if _pushes != seen:
            seen = _pushes
            moved_at = Time.get_ticks_msec()
        elif Time.get_ticks_msec() - moved_at > STALL_MS:
            print("E2E_STALL streaming=%s needs_read=%s board=%s" % [backend.is_streaming(gs.server_game_id), gs._needs_read, s])
            break
        if bool(s["can_take"]):
            await gs.send_server_action(3, 0, 0, 0, 0)
        elif bool(s["can_done"]):
            await gs.send_server_action(4, 0, 0, 0, 0)
        elif s["battles"].is_empty() and int(s["first_attacker"]) == 0 and not s["viewer_hand"].is_empty():
            var c: Dictionary = s["viewer_hand"][0]
            await gs.send_server_action(0, int(c["suit"]), int(c["value"]), 0, 0)
    print("E2E_CASTS pushes=%d repeats=%d refused=%d bad_hands=%d plans=%d final_status=%d seconds=%d" % [_pushes, _repeats, _refused, _bad_hands, _plans, status, (Time.get_ticks_msec() - t0) / 1000])
    quit(0 if _refused == 0 and _bad_hands == 0 and _plans > 0 else 1)
