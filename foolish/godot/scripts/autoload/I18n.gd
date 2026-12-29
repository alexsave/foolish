extends Node

# I18n.gd - Autoload providing 25-language string lookup from generated C tables.
# Note: Switching language (including "ru") ONLY changes strings, NEVER colors.

const I18nData := preload("res://scripts/gen/i18n_data.gd")

signal language_changed(code: String)

var language: String = "en"

func languages() -> PackedStringArray:
    return PackedStringArray(I18nData.LANGUAGE_ORDER)

func language_display_name(code: String) -> String:
    var meta: Dictionary = I18nData.LANGUAGE_META.get(code, {})
    return str(meta.get("display", code.to_upper()))

func is_rtl(code: String = "") -> bool:
    var target := language if code == "" else code
    var meta: Dictionary = I18nData.LANGUAGE_META.get(target, {})
    return bool(meta.get("rtl", false))

func set_language(code: String) -> void:
    var normalized := code.strip_edges().to_lower()
    if not I18nData.STRINGS.has(normalized):
        return
    if normalized == language:
        return
    language = normalized
    language_changed.emit(language)

func t(key: String, params: Dictionary = {}) -> String:
    var table: Dictionary = I18nData.STRINGS.get(language, {})
    var text: String = ""
    if table.has(key):
        text = str(table[key])
    else:
        var fallback: Dictionary = I18nData.STRINGS.get("en", {})
        text = str(fallback.get(key, key))
    if not params.is_empty():
        for param_key in params.keys():
            text = text.replace("{" + str(param_key) + "}", str(params[param_key]))
    return text
