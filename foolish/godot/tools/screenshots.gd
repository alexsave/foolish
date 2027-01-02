extends SceneTree
# Plays a game against the bots and keeps pictures of it at 1920x1080 for the store page:
#   PLAYERS=5 SECONDS=45 OUT=<folder> SHOT=1 tests/e2e.sh tools/screenshots.gd
# A picture's name starts with the number of cards on the table, so the full tables sort last.

var gs: Node
var table: Control
var left := 0
var next_shot := 0
var out := OS.get_environment("OUT")

func keep(name: String) -> void:
    RenderingServer.force_draw(false)
    var image := root.get_texture().get_image()
    image.convert(Image.FORMAT_RGB8)
    image.save_png("%s/%s.png" % [out, name])

func _initialize() -> void:
    DirAccess.make_dir_recursive_absolute(out)
    var players := maxi(2, OS.get_environment("PLAYERS").to_int())
    var backend := root.get_node("BackendClient")
    gs = root.get_node("GameSession")
    for _i in 3: await process_frame
    root.size = Vector2i(1920, 1080)    # e2e.sh opened the window at 1280x720
    for _i in 3: await process_frame
    if not (await backend.sign_up("ROBIN", "ShotPass123!"))["ok"]:
        print("no account"); quit(1); return
    await gs.create_server_game()
    var bots: Array = await gs.fetch_bots()
    var cities := {}    # the strongest bots, one of each city
    for i in range(bots.size() - 1, -1, -1):
        var city := str(gs.display_name(bots[i]["name"])).rstrip("0123456789 ")
        if not cities.has(city) and cities.size() < players - 1:
            cities[city] = bots[i]["id"]
    for city in cities:
        await gs.add_server_bot(str(cities[city]))
    change_scene_to_file("res://scenes/Lobby.tscn")
    await create_timer(1.5).timeout
    keep("lobby_%d" % players)
    await gs.start_server_game()
    while current_scene == null or current_scene.name != "TableScene": await process_frame
    table = current_scene
    var end := Time.get_ticks_msec() + maxi(20, OS.get_environment("SECONDS").to_int()) * 1000
    var next_move := 0
    while Time.get_ticks_msec() < end:
        await process_frame
        var s: Dictionary = gs.get_snapshot()
        if s.is_empty() or int(s["status"]) == 2:
            break
        var laid := 0
        for b in s["battles"]:
            laid += 1
            if b.get("covered", b.get("def_value", 0)): laid += 1
        if laid >= 2 and Time.get_ticks_msec() > next_shot:
            next_shot = Time.get_ticks_msec() + 1200
            keep("table_%d_%02d_%05d%s" % [players, laid, Time.get_ticks_msec() / 10, "_flight" if not table._active_flights.is_empty() else ""])
        if table._plan_active or not table._active_flights.is_empty() or Time.get_ticks_msec() < next_move:
            continue
        next_move = Time.get_ticks_msec() + 900
        await _move(s)
    await create_timer(2.5).timeout
    keep("end_%d" % players)
    print("E2E_SHOTS done")
    quit()

func _move(s: Dictionary) -> void:
    for card in s["viewer_hand"]:
        var one := [{"suit": int(card["suit"]), "value": int(card["value"])}]
        var pills := int(gs.play_info(one).get("pills", 0))
        if pills & gs.PILL_COVER:
            if await gs.send_server_play(one, gs.TARGET_COVER_BUTTON): return
        elif pills & (gs.PILL_ATTACK | gs.PILL_PASS):
            if await gs.send_server_play(one, gs.TARGET_TABLE): return
    var pills := int(gs.play_info([]).get("pills", 0))
    if pills & gs.PILL_GOOD:
        await gs.send_server_action(4, 0, 0, 0, 0)
    elif pills & gs.PILL_PICKUP:
        await gs.send_server_action(3, 0, 0, 0, 0)
