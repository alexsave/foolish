extends SceneTree
# The language stays after a restart, beside the mute choice, and an unknown code in the
# file is English. Needs no server.
#   HOME=<temp> godot --headless --path . -s tests/language_pref.gd

# What a new start of the game has for its language.
func _restarted() -> String:
    var again: Node = load("res://scripts/autoload/I18n.gd").new()
    root.add_child(again)
    await process_frame
    var got: String = again.language
    again.queue_free()
    return got

func _initialize() -> void:
    await process_frame
    var i18n := root.get_node("I18n")
    var audio := root.get_node("AudioManager")
    var first: String = await _restarted()
    i18n.set_language("de")
    audio.set_muted(true)
    i18n.set_language("he")
    var kept: String = await _restarted()
    var cfg := ConfigFile.new()
    cfg.load(i18n.PREFS_PATH)
    var muted: bool = cfg.get_value("audio", "muted", false)
    cfg.set_value("i18n", "language", "xx")
    cfg.save(i18n.PREFS_PATH)
    var unknown: String = await _restarted()
    var ok := first == "en" and kept == "he" and muted and unknown == "en"
    print("LANGUAGE_PREF ok=%s first=%s kept=%s muted=%s unknown=%s" % [ok, first, kept, muted, unknown])
    quit(0 if ok else 1)
