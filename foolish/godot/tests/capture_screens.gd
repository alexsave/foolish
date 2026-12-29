extends SceneTree

# capture_screens.gd - Shots of the four menu screens on real server data.
#   FOOLISH_BACKEND_URL=... CAP_USER=... CAP_PASS=... CAP_LOBBY=<game id> CAP_OUT=<dir> \
#     godot --path . --resolution 1280x720 -s tests/capture_screens.gd
# CAP_ONLY picks some of dashboard,lobby,leaderboard,history,menu,humans. Each shot also writes
# its texts to <name>.txt, for the check that a website shot shows the same data.

func _initialize() -> void:
    await process_frame
    var backend := root.get_node("BackendClient")
    var session := root.get_node("GameSession")
    var body: PackedByteArray = backend.encode_plain_signin(OS.get_environment("CAP_USER"), OS.get_environment("CAP_PASS"))
    var res: Dictionary = await backend.post_binary("/v1/auth/signin", body)
    if int(res["status"]) != 200 or not backend.apply_session_body(res["body"]):
        printerr("sign in failed: ", res["status"])
        quit(1)
        return
    var only := OS.get_environment("CAP_ONLY").split(",", false)
    for shot in ["dashboard", "leaderboard", "history", "menu", "humans", "lobby"]:
        if not only.is_empty() and shot not in only:
            continue
        if shot == "lobby" and not await session.open_server_game(OS.get_environment("CAP_LOBBY")):
            printerr("cannot open the lobby")
            quit(1)
            return
        change_scene_to_file("res://scenes/%s.tscn" % {"dashboard": "Dashboard", "leaderboard": "Leaderboard",
            "history": "MatchHistory", "menu": "Leaderboard", "humans": "Leaderboard", "lobby": "Lobby"}[shot])
        await create_timer(1.2).timeout
        if shot == "menu":
            _find(current_scene, "LanguageButton.gd")._open()
            await create_timer(0.3).timeout
        if shot == "humans":
            current_scene._tab = 1
            current_scene.refresh()
            await create_timer(0.3).timeout
        RenderingServer.force_draw()    # a window under another one draws no frame of its own
        var at := OS.get_environment("CAP_OUT").path_join(shot)
        root.get_texture().get_image().save_png(at + ".png")
        var f := FileAccess.open(at + ".txt", FileAccess.WRITE)
        _texts(current_scene, f)
        print("shot ", shot)
    quit()

func _find(n: Node, script: String) -> Node:
    if n.get_script() != null and n.get_script().resource_path.ends_with(script):
        return n
    for c in n.get_children():
        var got := _find(c, script)
        if got != null:
            return got
    return null

func _texts(n: Node, f: FileAccess) -> void:
    if n is Control and not n.is_visible_in_tree():
        return
    if n.get_script() != null and n.get_script().resource_path.ends_with("WebText.gd"):
        var x: float = n.global_position.x + n._fraction
        for r in n._runs:
            x += r["gap"]
            f.store_line("T %.2f %.2f %.2f %d | %s" % [x, n.global_position.y, r["w"], n.text_size.y, r["t"]])
            x += r["w"]
    for c in n.get_children():
        _texts(c, f)
