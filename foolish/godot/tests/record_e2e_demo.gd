extends SceneTree

# record_e2e_demo.gd - Full E2E Steam user journey against live cbase serve:
#   1. Launch SteamAuth (NOT Dashboard!) -> 2. Real 409 username collision ->
#   3. Resolve collision -> 4. Dashboard -> 5. Create game on server ->
#   6. Add real bots (Miami, New York, Seoul) -> 7. Rearrange bots ->
#   8. Start game on server -> 9. Play real moves against server bots!

func _wait_frames(n: int) -> void:
    for _i in range(n):
        await process_frame

func _initialize() -> void:
    var backend := root.get_node("BackendClient")
    var steam := root.get_node("SteamManager")
    var gs := root.get_node("GameSession")

    # 1. Launch on SteamAuth (never Dashboard before signed in!)
    var auth_scene: PackedScene = load("res://scenes/SteamAuth.tscn")
    var auth := auth_scene.instantiate()
    root.add_child(auth)
    await _wait_frames(30)

    # 2. Pre-seed ALEX on fresh DB, then trigger real 409 username collision
    var seed_body: PackedByteArray = backend.encode_plain_signup("ALEX", "SeedPass123!")
    await backend.post_binary("/v1/auth/signup", seed_body)
    var existing_body: PackedByteArray = backend.encode_plain_signup("ALEX", "FoolishDemo123!")
    var col_res: Dictionary = await backend.post_binary("/v1/auth/signup", existing_body)
    print("E2E_COLLISION status=%d" % int(col_res["status"]))
    auth.show_collision("Alex")
    await _wait_frames(50)

    # 3. Resolve collision by typing AlexSteam and registering on cbase serve
    var new_edit: LineEdit = auth.get_node("Center/VBox/CollisionCard/VBox/NewNameEdit")
    var target_name := "AlexSteam"
    new_edit.text = ""
    for i in range(target_name.length()):
        new_edit.text += target_name[i]
        await _wait_frames(3)
    await _wait_frames(18)

    var signup_body: PackedByteArray = backend.encode_plain_signup(target_name, "FoolishDemo123!")
    var reg_res: Dictionary = await backend.post_binary("/v1/auth/signup", signup_body)
    print("E2E_RESOLVE status=%d" % int(reg_res["status"]))
    if int(reg_res["status"]) == 200 and backend.apply_session_body(reg_res["body"]):
        steam.steam_persona = backend.username

    # 4. Enter Dashboard
    var dash_scene: PackedScene = load("res://scenes/Dashboard.tscn")
    var dash := dash_scene.instantiate()
    root.add_child(dash)
    auth.queue_free()
    await _wait_frames(45)

    # 5. Create New Game on cbase serve (POST /v1/create) -> enter Lobby
    var gid: String = await gs.create_server_game()
    print("E2E_CREATE gid=%s" % gid)
    var lobby_scene: PackedScene = load("res://scenes/Lobby.tscn")
    var lobby := lobby_scene.instantiate()
    root.add_child(lobby)
    dash.queue_free()
    if gid != "":
        lobby.set_game_id(gid)
    await _wait_frames(40)

    # 6. Add real bots on cbase serve (POST /v1/meta ASK_ADD_BOT) and sync real server seats
    var ok_b1: bool = await gs.add_server_bot("")
    print("E2E_ADD_BOT_1 ok=%s" % str(ok_b1))
    lobby.sync_from_server()
    await _wait_frames(30)

    var ok_b2: bool = await gs.add_server_bot("")
    print("E2E_ADD_BOT_2 ok=%s" % str(ok_b2))
    lobby.sync_from_server()
    await _wait_frames(30)

    # 7. Drag-to-rearrange bots in the lobby (visible drag lift + swap)
    await lobby.demo_drag_swap_bots()
    await _wait_frames(40)

    # 8. Start game on cbase serve (POST /v1/meta ASK_START) -> enter TableScene
    var started: bool = await gs.start_server_game()
    print("E2E_START started=%s" % str(started))
    var table_scene: PackedScene = load("res://scenes/TableScene.tscn")
    var table := table_scene.instantiate()
    root.add_child(table)
    lobby.queue_free()
    await _wait_frames(45)

    # 9. Play real legal Durak moves against live server bots:
    #    attacks (matching table ranks), covers (beating attack card), and Good/Take
    #    so multiple full bouts play out and cards enter the top-right discard pile!
    for step in range(28):
        OS.delay_msec(150)
        await gs.poll_server_game()
        table._refresh_from_kernel()
        var snap: Dictionary = gs.get_snapshot()
        if snap.is_empty() or int(snap.get("status", 0)) != 1:
            break
        var hand: Array = snap["viewer_hand"]
        var battles: Array = snap["battles"]
        var trump: int = int(snap.get("trump_suit", -1))
        var acted := false
        if int(snap["defender"]) == 0 and battles.size() > 0:
            for b in battles:
                if int(b["def_suit"]) < 0:
                    var asuit: int = int(b["atk_suit"])
                    var aval: int = int(b["atk_val"])
                    for card in hand:
                        var cs: int = int(card["suit"])
                        var cv: int = int(card["value"])
                        var beats := (cs == asuit and cv > aval) or (cs == trump and asuit != trump)
                        if not beats:
                            continue
                        table._selected_card = {"suit": cs, "value": cv}
                        table._refresh_from_kernel()
                        await _wait_frames(8)
                        acted = await gs.send_server_action(1, asuit, aval, cs, cv)
                        if acted:
                            print("E2E_MOVE step=%d cover %d/%d -> %d/%d" % [step, asuit, aval, cs, cv])
                            break
                    break
            if not acted and bool(snap.get("can_take", false)):
                await _wait_frames(10)
                acted = await gs.send_server_action(3, 0, 0, 0, 0)
                if acted:
                    print("E2E_MOVE step=%d take" % step)
        elif hand.size() > 0:
            var table_vals := {}
            for b in battles:
                table_vals[int(b["atk_val"])] = true
                if int(b["def_val"]) >= 0:
                    table_vals[int(b["def_val"])] = true
            var can_open := (battles.size() == 0 and int(snap.get("first_attacker", -1)) == 0)
            var can_throw := (battles.size() > 0 and battles.size() < 6 and int(snap["defender"]) != 0)
            if can_open or can_throw:
                for card in hand:
                    var cs: int = int(card["suit"])
                    var cv: int = int(card["value"])
                    if can_throw and not table_vals.has(cv):
                        continue
                    table._selected_card = {"suit": cs, "value": cv}
                    table._refresh_from_kernel()
                    await _wait_frames(8)
                    acted = await gs.send_server_action(0, cs, cv, 0, 0)
                    if acted:
                        print("E2E_MOVE step=%d attack %d/%d" % [step, cs, cv])
                        break
            if not acted and bool(snap.get("can_done", false)):
                table._selected_card = {}
                table._refresh_from_kernel()
                await _wait_frames(12)
                acted = await gs.send_server_action(4, 0, 0, 0, 0)
                if acted:
                    print("E2E_MOVE step=%d good" % step)
        if acted:
            table._selected_card = {}
            OS.delay_msec(180)
            await gs.poll_server_game()
            table._refresh_from_kernel()
            await _wait_frames(12)
        else:
            await _wait_frames(6)

    await _wait_frames(20)
    print("E2E_DEMO_COMPLETE")
    quit(0)
