extends SceneTree

# capture_same_table.gd - Captures the exact same server game_id as the local
# web client at 1280x720 so we can compute a real pixel diff %.

func _apply_solid_diff_colors(table: Control) -> void:
    # Temporarily replace wool, wood, and fern/cardback textures with solid colors
    # so pixel diff measures pure layout & geometry (zero random texture noise).
    var mk_tex := func(col: Color) -> ImageTexture:
        var im := Image.create(8, 8, false, Image.FORMAT_RGB8)
        im.fill(col)
        return ImageTexture.create_from_image(im)
    var wool_t: ImageTexture = mk_tex.call(Color("#888888"))
    var back_t: ImageTexture = mk_tex.call(Color("#1a0808"))
    var wood_sb := StyleBoxFlat.new()
    wood_sb.bg_color = Color("#8b4513")
    wood_sb.border_color = Color("#5d3a1a")
    wood_sb.border_width_left = 3; wood_sb.border_width_top = 3; wood_sb.border_width_right = 3; wood_sb.border_width_bottom = 3
    table._bg.texture = wool_t
    table._bg.material = null
    table._cardback_tex = back_t
    for btn in [table._back_btn, table._sound_btn]:
        btn.add_theme_stylebox_override("normal", wood_sb)
        btn.add_theme_stylebox_override("hover", wood_sb)
    for btn in table._pill_buttons.values():
        (btn as Button).add_theme_stylebox_override("normal", wood_sb)
        (btn as Button).add_theme_stylebox_override("hover", wood_sb)
    table._refresh_from_kernel()
    # Also flatten any CardNode BackTex children
    for n in table.find_children("BackTex", "TextureRect", true, false):
        (n as TextureRect).texture = back_t

func _wait_frames(n: int) -> void:
    for _i in range(n):
        await process_frame

func _initialize() -> void:
    var backend := root.get_node("BackendClient")
    var steam := root.get_node("SteamManager")
    var gs := root.get_node("GameSession")

    var uname := OS.get_environment("FOOLISH_DIFF_USER")
    var pwd := OS.get_environment("FOOLISH_DIFF_PASS")
    var gid := OS.get_environment("FOOLISH_DIFF_GID")
    var out_path := OS.get_environment("FOOLISH_DIFF_OUT")
    if out_path == "":
        out_path = "/tmp/godot_same_table.png"

    await _wait_frames(3)
    var do_create := OS.get_environment("FOOLISH_DIFF_CREATE") == "1"
    if do_create:
        var sbody: PackedByteArray = backend.encode_plain_signup(uname, pwd)
        var sres: Dictionary = await backend.post_binary("/v1/auth/signup", sbody)
        print("DIFF_SIGNUP status=%d" % int(sres["status"]))
        if int(sres["status"]) == 200 and backend.apply_session_body(sres["body"]):
            steam.steam_persona = backend.username
            gid = await gs.create_server_game()
            await gs.add_server_bot("")
            await gs.add_server_bot("")
            await gs.start_server_game()
            var f := FileAccess.open("/tmp/diff_gid.txt", FileAccess.WRITE)
            if f != null:
                f.store_string(gid)
                f.close()
            print("DIFF_CREATED gid=%s" % gid)
            var table_scene: PackedScene = load("res://scenes/TableScene.tscn")
            var table := table_scene.instantiate()
            root.add_child(table)
            await _wait_frames(18)
            await gs.poll_server_game()
            table._refresh_from_kernel()
            if OS.get_environment("FOOLISH_DIFF_SOLID") == "1":
                _apply_solid_diff_colors(table)
            await _wait_frames(6)
            var img: Image = root.get_viewport().get_texture().get_image()
            img.save_png(out_path)
            print("DIFF_GODOT_SAVED path=%s size=%dx%d" % [out_path, img.get_width(), img.get_height()])
        quit(0)
        return

    var body: PackedByteArray = backend.encode_plain_signin(uname, pwd)
    var res: Dictionary = await backend.post_binary("/v1/auth/signin", body)
    print("DIFF_SIGNIN status=%d" % int(res["status"]))
    if int(res["status"]) == 200 and backend.apply_session_body(res["body"]):
        steam.steam_persona = backend.username
        gs.server_game_id = gid
        gs.is_online = true
        await gs.poll_server_game()
        var table_scene: PackedScene = load("res://scenes/TableScene.tscn")
        var table := table_scene.instantiate()
        root.add_child(table)
        await _wait_frames(18)
        table._refresh_from_kernel()
        if OS.get_environment("FOOLISH_DIFF_SOLID") == "1":
            _apply_solid_diff_colors(table)
        await _wait_frames(6)
        var img: Image = root.get_viewport().get_texture().get_image()
        img.save_png(out_path)
        print("DIFF_GODOT_SAVED path=%s size=%dx%d" % [out_path, img.get_width(), img.get_height()])
    quit(0)
