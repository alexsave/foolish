extends SceneTree

# capture_anim_frames.gd - Triggers a real human attack on a live cbase server
# game (where seat 0 is first_attacker) and captures exact frames at
# t = 0, 100, 200, 300, 400, 500ms of the server AnimPlan flight at --fixed-fps 60.

func _wait_frames(n: int) -> void:
    for _i in range(n):
        await process_frame

func _apply_solid_diff_colors(table: Control) -> void:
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
    for n in table.find_children("BackTex", "TextureRect", true, false):
        (n as TextureRect).texture = back_t

func _initialize() -> void:
    var backend := root.get_node("BackendClient")
    var steam := root.get_node("SteamManager")
    var gs := root.get_node("GameSession")

    var uname := OS.get_environment("FOOLISH_DIFF_USER")
    var pwd := OS.get_environment("FOOLISH_DIFF_PASS")
    var gid := OS.get_environment("FOOLISH_DIFF_GID")
    var prefix := OS.get_environment("FOOLISH_ANIM_PREFIX")
    if prefix == "":
        prefix = "/tmp/anim_godot"

    await _wait_frames(3)
    var body: PackedByteArray = backend.encode_plain_signin(uname, pwd)
    var res: Dictionary = await backend.post_binary("/v1/auth/signin", body)
    if int(res["status"]) != 200 or not backend.apply_session_body(res["body"]):
        print("ANIM_SIGNIN_FAIL")
        quit(1)
        return

    steam.steam_persona = backend.username
    gs.server_game_id = gid
    gs.is_online = true
    await gs.poll_server_game()

    var table_scene: PackedScene = load("res://scenes/TableScene.tscn")
    var table := table_scene.instantiate()
    root.add_child(table)
    await _wait_frames(12)
    _apply_solid_diff_colors(table)
    await _wait_frames(4)

    var snap: Dictionary = gs.get_snapshot()
    var hand: Array = snap["viewer_hand"]
    if hand.size() == 0:
        print("ANIM_NO_HAND")
        quit(1)
        return

    # Pick card 0 in exact kernel hand order (matching ServerContext.tsx myHand!)
    var c0: Dictionary = hand[0]
    var f := FileAccess.open("/tmp/anim_card.txt", FileAccess.WRITE)
    if f != null:
        f.store_string("%d,%d" % [int(c0["suit"]), int(c0["value"])])
        f.close()

    # Send the real attack on the live server so GameSession.plan_at() owns the veil + step!
    var got_plan := [false]
    gs.anim_plan_received.connect(func(_steps: Array) -> void:
        got_plan[0] = true)
    var played: bool = await gs.send_server_play([{"suit": int(c0["suit"]), "value": int(c0["value"])}], gs.TARGET_TABLE)
    if not played:
        print("ANIM_PLAY_FAIL")
        quit(1)
        return
    var t0 := Time.get_ticks_msec()
    while not got_plan[0] and Time.get_ticks_msec() - t0 < 5000:
        await process_frame
    # Step exact timestamps t = 0, 100, 200, 300, 400, 495ms (matching capture_web_anim.mjs)
    # Pause automatic _process on TableScene so exact elapsed times are deterministic.
    table.set_process(false)
    var deck_badge: int = int(snap["deck_count"]) + (1 if int(snap["trump_card_suit"]) >= 0 else 0)
    var times_ms := [0, 100, 200, 300, 400, 495]
    var state_lines: PackedStringArray = []
    for fi in range(times_ms.size()):
        var target_ms: int = times_ms[fi]
        var target_s := float(target_ms) / 1000.0
        table._plan_elapsed_ms = float(target_ms)
        for fl in table._active_flights:
            fl["elapsed"] = target_s
        table._process(0.0)
        await _wait_frames(2)
        var vis_hand := 0
        for c in table._hand_box.get_children():
            if c.visible and not c.is_queued_for_deletion():
                vis_hand += 1
        var in_fl: int = 0
        for fl in table._active_flights:
            in_fl += (fl["ghosts"] as Array).size()
        state_lines.append("frame=%d t=%d deck=%d hand=%d in_flight=%d" % [fi, target_ms, deck_badge, vis_hand, in_fl])
        var img: Image = root.get_viewport().get_texture().get_image()
        img.save_png("%s_%d.png" % [prefix, fi])
    var sf := FileAccess.open("/tmp/anim_godot_state.txt", FileAccess.WRITE)
    if sf != null:
        sf.store_string("\n".join(state_lines) + "\n")
        sf.close()
    print("ANIM_GODOT_CAPTURED_6 card=%d/%d" % [int(c0["suit"]), int(c0["value"])])
    quit(0)
