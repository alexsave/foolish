extends Node

# I18n.gd - Thin autoload over the C kernel's i18n tables (shared/c/i18n/).
# Note: Switching language (including "ru") ONLY changes strings, NEVER colors.

signal language_changed(code: String)

const PREFS_PATH := "user://foolish_prefs.cfg"    # AudioManager keeps the mute choice there too

var language: String = "en"

# LocalizationContext.tsx: English, until the player chooses a language. The choice stays.
func _ready() -> void:
    var cfg := ConfigFile.new()
    if cfg.load(PREFS_PATH) == OK:
        language = str(cfg.get_value("i18n", "language", "en"))
        _check.call_deferred()

# The kernel has the list of languages, and it loads after this node.
func _check() -> void:
    if _find_lang_field(language, 0) == "":
        language = "en"
        language_changed.emit(language)

func languages() -> PackedStringArray:
    var out := PackedStringArray()
    if GameSession.kernel == null:
        out.append("en")
        return out
    var i := 0
    while true:
        var code: String = GameSession.kernel.call("i18n_language", i, 0)
        if code == "":
            break
        out.append(code)
        i += 1
    return out

func _find_lang_field(code: String, field: int) -> String:
    if GameSession.kernel == null:
        return ""
    var i := 0
    while true:
        var c: String = GameSession.kernel.call("i18n_language", i, 0)
        if c == "":
            break
        if c == code:
            return str(GameSession.kernel.call("i18n_language", i, field))
        i += 1
    return ""

func language_display_name(code: String) -> String:
    var d := _find_lang_field(code, 1)
    return d if d != "" else code.to_upper()

func is_rtl(code: String = "") -> bool:
    var target := language if code == "" else code
    return _find_lang_field(target, 4) != ""

func set_language(code: String) -> void:
    var normalized := code.strip_edges().to_lower()
    if _find_lang_field(normalized, 0) == "":
        return
    if normalized == language:
        return
    language = normalized
    var cfg := ConfigFile.new()
    cfg.load(PREFS_PATH)
    cfg.set_value("i18n", "language", language)
    cfg.save(PREFS_PATH)
    language_changed.emit(language)

func t(key: String, params: Dictionary = {}) -> String:
    var text := key
    if GameSession.kernel != null:
        text = str(GameSession.kernel.call("i18n_str", language, key))
    if not params.is_empty():
        for param_key in params.keys():
            text = text.replace("{" + str(param_key) + "}", str(params[param_key]))
    return text
