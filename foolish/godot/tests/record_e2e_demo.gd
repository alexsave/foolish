extends SceneTree

# record_e2e_demo.gd - Full E2E Steam user journey against live cbase serve at
# natural human-watchable pace (CBASE_BOT_SPEEDUP=2):
#   1. Launch SteamAuth -> 2. Real 409 username collision -> 3. Resolve to AlexSteam ->
#   4. Dashboard -> 5. Create game on server -> 6. Add 2 real bots ->
#   7. Drag-to-rearrange bots -> 8. Start game + watch opening deal flights ->
#   9. Play readable moves using C kernel play_info() + live AnimPlan flights!

var _rt_file: FileAccess = null
var _rt_times: PackedInt64Array = PackedInt64Array()
var _rt_last_ms: int = 0

func _capture_rt_frame() -> void:
    if _rt_file == null:
        return
    var now := Time.get_ticks_msec()
    if now - _rt_last_ms < 25:
        return
    _rt_last_ms = now
    var tex := root.get_viewport().get_texture()
    if tex == null:
        return
    var img := tex.get_image()
    if img == null or img.is_empty():
        return
    if img.get_width() != 1280 or img.get_height() != 720:
        img.resize(1280, 720, Image.INTERPOLATE_BILINEAR)
    if img.get_format() != Image.FORMAT_RGB8:
        img.convert(Image.FORMAT_RGB8)
    _rt_file.store_buffer(img.get_data())
    _rt_times.append(now)

func _wait_frames(n: int) -> void:
    for _i in range(n):
        await process_frame

func _wait_flights(table: Control, max_frames: int = 240) -> void:
    var waited := 0
    while waited < max_frames and table._active_flights.size() > 0:
        await process_frame
        waited += 1

func _initialize() -> void:
    var backend := root.get_node("BackendClient")
    var steam := root.get_node("SteamManager")
    var gs := root.get_node("GameSession")

    # 1. Launch on SteamAuth (never Dashboard before signed in) - real-time
    var out_path := OS.get_environment("FOOLISH_RT_RAW")
    if out_path != "":
        _rt_file = FileAccess.open(out_path, FileAccess.WRITE)
        if _rt_file != null:
            process_frame.connect(_capture_rt_frame)
    change_scene_to_file("res://scenes/SteamAuth.tscn")
    await scene_changed
    var auth := current_scene
    await _wait_frames(55)

    # 2. Pre-seed ALEX on fresh DB, then trigger real 409 username collision
    var seed_body: PackedByteArray = backend.encode_plain_signup("ALEX", "SeedPass123!")
    await backend.post_binary("/v1/auth/signup", seed_body)
    var existing_body: PackedByteArray = backend.encode_plain_signup("ALEX", "FoolishDemo123!")
    var col_res: Dictionary = await backend.post_binary("/v1/auth/signup", existing_body)
    print("E2E_COLLISION status=%d" % int(col_res["status"]))
    auth.show_collision("Alex")
    await _wait_frames(75)

    # 3. Resolve collision by typing AlexSteam and registering on cbase serve
    var new_edit: LineEdit = auth.get_node("Center/VBox/CollisionCard/VBox/NewNameEdit")
    var target_name := "AlexSteam"
    new_edit.text = ""
    for i in range(target_name.length()):
        new_edit.text += target_name[i]
        await _wait_frames(5)
    await _wait_frames(30)

    var signup_body: PackedByteArray = backend.encode_plain_signup(target_name, "FoolishDemo123!")
    var reg_res: Dictionary = await backend.post_binary("/v1/auth/signup", signup_body)
    print("E2E_RESOLVE status=%d" % int(reg_res["status"]))
    if int(reg_res["status"]) == 200 and backend.apply_session_body(reg_res["body"]):
        steam.steam_persona = backend.username

    # 4. Enter Dashboard
    change_scene_to_file("res://scenes/Dashboard.tscn")
    await scene_changed
    await _wait_frames(70)

    # 5. Create New Game on cbase serve -> enter Lobby
    var gid: String = await gs.create_server_game()
    print("E2E_CREATE gid=%s" % gid)
    change_scene_to_file("res://scenes/Lobby.tscn")
    await scene_changed
    var lobby := current_scene
    await _wait_frames(50)

    # 6. Add 2 distinct real bots from server ladder (so rearrange swap is unmistakable)
    var bot_list: Variant = await gs.fetch_bots()
    var b1_id := ""
    var b2_id := ""
    if bot_list is Array and bot_list.size() >= 2:
        b1_id = str(bot_list[0]["id"])
        b2_id = str(bot_list[1]["id"])
    var ok_b1: bool = await gs.add_server_bot(b1_id)
    print("E2E_ADD_BOT_1 ok=%s id=%s" % [str(ok_b1), b1_id])
    if lobby.has_method("sync"):
        lobby.sync()
    await _wait_frames(45)

    var ok_b2: bool = await gs.add_server_bot(b2_id)
    print("E2E_ADD_BOT_2 ok=%s id=%s" % [str(ok_b2), b2_id])
    if lobby.has_method("sync"):
        lobby.sync()
    await _wait_frames(45)

    # 7. Real server-backed drag-to-rearrange swap in lobby
    if lobby.has_method("move_seat") and lobby.has_method("send_order"):
        lobby.move_seat(1, 2)
        await lobby.send_order()
    await _wait_frames(55)

    # 8. Start game from Lobby -> let Lobby.gd enter TableScene via GameSession.open_table()
    #    (exactly as a real player experiences it, with no empty pre-deal table!)
    var started: bool = await gs.start_server_game()
    print("E2E_START started=%s" % str(started))
    var wait_tbl := 0
    while (current_scene == null or current_scene.name != "TableScene") and wait_tbl < 240:
        await process_frame
        wait_tbl += 1
    if current_scene == null or current_scene.name != "TableScene":
        gs.open_table()
        await scene_changed
    var table: Control = current_scene
    await _wait_frames(15)
    await _wait_flights(table, 360)
    await _wait_frames(20)

    # 9. Play 5 natural real-time moves at CBASE_BOT_SPEEDUP=1
    var moves_played := 0
    for poll_idx in range(180):
        if moves_played >= 5:
            break
        await _wait_flights(table, 240)
        var snap: Dictionary = gs.get_snapshot()
        if snap.is_empty() or int(snap.get("status", 0)) != 1:
            break

        var hand: Array = snap["viewer_hand"]
        var acted := false
        for card in hand:
            var sel := [{"suit": int(card["suit"]), "value": int(card["value"])}]
            var info: Dictionary = gs.play_info(sel)
            var pills: int = int(info.get("pills", 0))
            if (pills & gs.PILL_COVER) != 0:
                table._selected_cards = sel
                table._refresh_from_kernel()
                await _wait_frames(18)
                acted = await gs.send_server_play(sel, gs.TARGET_COVER_BUTTON)
                if acted:
                    print("E2E_MOVE #%d cover %d/%d" % [moves_played, int(card["suit"]), int(card["value"])])
                    break
            elif (pills & (gs.PILL_ATTACK | gs.PILL_PASS)) != 0:
                table._selected_cards = sel
                table._refresh_from_kernel()
                await _wait_frames(18)
                acted = await gs.send_server_play(sel, gs.TARGET_TABLE)
                if acted:
                    print("E2E_MOVE #%d attack/pass %d/%d" % [moves_played, int(card["suit"]), int(card["value"])])
                    break

        if not acted:
            var empty_info: Dictionary = gs.play_info([])
            var epills: int = int(empty_info.get("pills", 0))
            if (epills & gs.PILL_GOOD) != 0:
                table._selected_cards = []
                table._refresh_from_kernel()
                await _wait_frames(20)
                acted = await gs.send_server_action(4, 0, 0, 0, 0)
                if acted:
                    print("E2E_MOVE #%d good" % moves_played)
            elif (epills & gs.PILL_PICKUP) != 0:
                table._selected_cards = []
                table._refresh_from_kernel()
                await _wait_frames(20)
                acted = await gs.send_server_action(3, 0, 0, 0, 0)
                if acted:
                    print("E2E_MOVE #%d pickup" % moves_played)

        if acted:
            moves_played += 1
            table._selected_cards = []
            await _wait_frames(12)
            await _wait_flights(table, 240)
            await _wait_frames(24)
        else:
            await _wait_frames(20)

    await _wait_flights(table, 240)
    await _wait_frames(45)
    if _rt_file != null:
        _rt_file.flush()
        _rt_file.close()
        _rt_file = null
        var tf := FileAccess.open(OS.get_environment("FOOLISH_RT_RAW") + ".times", FileAccess.WRITE)
        if tf != null:
            for t in _rt_times:
                tf.store_line(str(t))
            tf.close()
        print("E2E_RT_FRAMES count=%d" % _rt_times.size())
    print("E2E_DEMO_COMPLETE moves=%d" % moves_played)
    quit(0)
