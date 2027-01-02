extends SceneTree

# e2e_table_buttons.gd - Clicks the table's two corner buttons with the mouse. Exits 1 when
# a layer above takes the click: the sound does not go off and on, or "<" does not leave.
#
#   HOME=<temp> godot --headless --path . -s tests/e2e_table_buttons.gd

func _click(at: Vector2) -> void:
    var move := InputEventMouseMotion.new()
    move.position = at
    move.global_position = at
    root.push_input(move, true)
    await process_frame
    for down in [true, false]:
        var ev := InputEventMouseButton.new()
        ev.button_index = MOUSE_BUTTON_LEFT
        ev.pressed = down
        ev.position = at
        ev.global_position = at
        root.push_input(ev, true)
        await process_frame

func _initialize() -> void:
    for _i in 3:
        await process_frame
    var audio := root.get_node("AudioManager")
    change_scene_to_file("res://scenes/TableScene.tscn")
    for _i in 5:
        await process_frame
    var table: Node = current_scene
    var sound: Vector2 = table._corners.get_node("SoundButton").get_global_rect().get_center()
    var back: Vector2 = table._corners.get_node("BackButton").get_global_rect().get_center()
    await _click(sound)
    var off: bool = audio.muted
    await _click(sound)
    var on: bool = not audio.muted
    await _click(back)
    for _i in 5:
        await process_frame
    var left := current_scene != null and current_scene.name == "Dashboard"
    var ok := off and on and left
    print("E2E_TABLE_BUTTONS ok=%s sound_off=%s sound_on=%s left=%s" % [ok, off, on, left])
    quit(0 if ok else 1)
