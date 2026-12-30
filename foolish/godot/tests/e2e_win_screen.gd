extends SceneTree
# A live game played to its end: the results take the board's place after the last card is
# down, with every seat in the kernel's order, the ratings and the sound of the end, and
# Continue goes back to the lobby. SHOT names a file for a picture of the screen.

func _initialize() -> void:
    root.size = Vector2i(1280, 720)
    var backend := root.get_node("BackendClient")
    var gs := root.get_node("GameSession")
    for _i in 3: await process_frame
    var res: Dictionary = await backend.post_binary("/v1/auth/signup", backend.encode_plain_signup("WINS%d" % (Time.get_ticks_usec() % 1000000), "WinsPass123!"))
    if not backend.apply_session_body(res["body"]):
        print("E2E_FAIL signup"); quit(1); return
    await gs.create_server_game()
    await gs.add_server_bot("")
    await gs.add_server_bot("")
    change_scene_to_file("res://scenes/TableScene.tscn")
    await scene_changed
    await gs.start_server_game()
    var t0 := Time.get_ticks_msec()
    while Time.get_ticks_msec() - t0 < 80000:
        await process_frame
        if current_scene == null:
            continue
        if current_scene.name == "WinScreen":
            break
        if current_scene._plan_active or not current_scene._active_flights.is_empty():
            continue
        var s: Dictionary = gs.get_snapshot()
        if int(s["status"]) != 1:
            continue
        var moved := false
        for c in s["viewer_hand"]:
            var p := int(gs.play_info([c]).get("pills", 0))
            if p & gs.PILL_COVER: moved = await gs.send_server_play([c], gs.TARGET_COVER_BUTTON)
            elif p & gs.PILL_ATTACK: moved = await gs.send_server_play([c], gs.TARGET_TABLE)
            if moved: break
        if not moved and bool(s["can_take"]): await gs.send_server_action(3, 0, 0, 0, 0)
        elif not moved and bool(s["can_done"]): await gs.send_server_action(4, 0, 0, 0, 0)
    var played := (Time.get_ticks_msec() - t0) / 1000
    if current_scene == null or current_scene.name != "WinScreen":
        print("E2E_WIN_SCREEN ok=false no end after %d s, status=%s scene=%s plan=%s flights=%s" % [played, gs.get_snapshot()["status"], current_scene, current_scene.get("_plan_active"), current_scene.get("_active_flights")]); quit(1); return
    var sound: bool = not gs.finish(true)["strike"].is_empty()
    await create_timer(1.0).timeout
    var end: Dictionary = gs.finish()
    var places: Array = end["rows"].map(func(r): return r["place"])
    var mine: int = end["rows"].filter(func(r): return r["mine"]).size()
    var sums: bool = end["rows"].all(func(r): return r["before"] + r["change"] == r["after"])
    if OS.get_environment("SHOT") != "":
        RenderingServer.force_draw(false)
        root.get_texture().get_image().save_png(OS.get_environment("SHOT"))
    current_scene._continue()    # the screen goes away in it, so nothing can wait for it
    for _i in 240:
        await process_frame
    var back: bool = current_scene != null and current_scene.name == "Lobby"
    var ok: bool = places == [1, 2, 3] and mine == 1 and sums and sound and end["rated"] and not end["wants_read"] and back
    print("E2E_WIN_SCREEN ok=%s seconds=%d places=%s mine=%d rated=%s sums=%s sound=%s lobby=%s" % [ok, played, places, mine, end["rated"], sums, sound, back])
    quit(0 if ok else 1)
