extends SceneTree

func _capture(scene_path: String, out_path: String) -> void:
    var packed: PackedScene = load(scene_path)
    var inst := packed.instantiate()
    root.add_child(inst)
    for _i in range(4):
        await process_frame
    root.get_texture().get_image().save_png(out_path)
    inst.queue_free()
    await process_frame

func _initialize() -> void:
    await _capture("res://scenes/Dashboard.tscn", "/tmp/godot_dashboard.png")
    await _capture("res://scenes/Lobby.tscn", "/tmp/godot_lobby.png")
    await _capture("res://scenes/Leaderboard.tscn", "/tmp/godot_leaderboard.png")
    await _capture("res://scenes/MatchHistory.tscn", "/tmp/godot_history.png")

    # Start a real 4-player game in the C kernel and capture TableScene.
    var gs := root.get_node_or_null("GameSession")
    if gs != null and gs.kernel != null:
        gs.selected_bot_key = "handwritten"
        gs.selected_players = 4
        gs.kernel.call("new_local_game", 4, "handwritten", false, true)
    await _capture("res://scenes/TableScene.tscn", "/tmp/godot_table.png")

    print("ok capture_ui: saved all 5 screens")
    quit(0)
