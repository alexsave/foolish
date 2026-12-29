extends SceneTree

# e2e_reconnect.gd - Drops the game stream on a local cbase and checks that it comes
# back. Exits 1 when the stream is not up again in 10 seconds.
#
#   FOOLISH_BACKEND_URL=http://127.0.0.1:8090 godot --headless --path . -s tests/e2e_reconnect.gd

func _until(ok: Callable, seconds: float) -> bool:
    var t0 := Time.get_ticks_msec()
    while Time.get_ticks_msec() - t0 < seconds * 1000.0:
        if ok.call():
            return true
        await process_frame
    return ok.call()

func _initialize() -> void:
    var backend := root.get_node("BackendClient")
    var gs := root.get_node("GameSession")
    await process_frame
    await process_frame
    var user := "RECON%d" % (Time.get_ticks_usec() % 1000000)
    var res: Dictionary = await backend.post_binary("/v1/auth/signup", backend.encode_plain_signup(user, "ReconPass123!"))
    if not backend.apply_session_body(res["body"]):
        print("E2E_FAIL signup")
        quit(1)
        return
    await gs.create_server_game()
    var gid: String = gs.server_game_id
    var up: bool = await _until(func(): return backend.is_streaming(gid), 5.0)
    backend._ws.close()
    var down: bool = await _until(func(): return not backend.is_streaming(gid), 5.0)
    var timer := Timer.new()
    timer.wait_time = 0.5
    timer.timeout.connect(func(): gs.poll_server_game())
    root.add_child(timer)
    timer.start()
    var again: bool = await _until(func(): return backend.is_streaming(gid), 10.0)
    print("E2E_RECONNECT up=%s down=%s again=%s" % [up, down, again])
    quit(0 if up and down and again else 1)
