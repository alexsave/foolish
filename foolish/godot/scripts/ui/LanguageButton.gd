extends Control

# LanguageButton.gd - LanguageSwitcher.tsx: a flag with the language's short name over it,
# and a menu of all the languages. The list is the kernel's (shared/c/i18n/languages.h).

const WebStyle := preload("res://scripts/ui/WebStyle.gd")
const WebText := preload("res://scripts/ui/WebText.gd")

const CODE := 0
const DISPLAY := 1
const FLAG := 2
const LABEL := 3
const RTL := 4

static var SMALL_FLAGS := {}   # the three that the website draws itself, in the menu only

var _menu: Control = null

func _init() -> void:
    size = Vector2(40, 40)
    mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND

static func languages() -> Array[PackedStringArray]:
    var out: Array[PackedStringArray] = []
    while true:
        var row := PackedStringArray()
        for f in range(5):
            row.append(GameSession.kernel.call("i18n_language", out.size(), f) if GameSession.kernel != null else "")
        if row[CODE] == "":
            break
        out.append(row)
    return out

func _ready() -> void:
    for l in languages():
        if l[CODE] != I18n.language:
            continue
        var box := Control.new()
        box.clip_contents = true
        box.size = size
        box.mouse_filter = Control.MOUSE_FILTER_IGNORE
        add_child(box)
        box.add_child(WebText.new().add(l[FLAG], 50, 700, WebStyle.BLACK, [], WebStyle.ARIAL).place(Vector2(-5, -8)))
        var t: Control = WebText.new().add(l[LABEL], 18, 700, WebStyle.WHITE, WebStyle.SHADOW_OUTLINE, WebStyle.ARIAL)
        box.add_child(t)
        t.place(Vector2(20 - t.text_size.x / 2.0, 9.5))
        tooltip_text = l[DISPLAY]

func _gui_input(ev: InputEvent) -> void:
    if ev is InputEventMouseButton and ev.pressed and ev.button_index == MOUSE_BUTTON_LEFT:
        accept_event()
        if _menu == null:
            _open()
        else:
            _close()

# A press outside the menu, or Escape, closes it.
func _input(ev: InputEvent) -> void:
    if _menu == null:
        return
    if ev is InputEventMouseButton and ev.pressed and not _menu.get_global_rect().has_point(ev.position) and not get_global_rect().has_point(ev.position):
        _close()
    elif ev.is_action_pressed("ui_cancel"):
        _close()
        get_viewport().set_input_as_handled()

func _close() -> void:
    _menu.queue_free()
    _menu = null

func _open() -> void:
    var langs := languages()
    var h := minf(420, get_viewport_rect().size.y * 0.6)
    _menu = Control.new()
    _menu.position = Vector2(40 - 280, -8 - h)
    _menu.size = Vector2(280, h)
    add_child(_menu)
    _menu.draw.connect(func():
        _menu.draw_style_box(WebStyle.box_shadow(24, 0.45), Rect2(0, 8, 280, h))
        var sb := StyleBoxFlat.new()
        sb.bg_color = Color(0, 0, 0, 0.9)
        sb.border_color = Color("#cccccc")
        sb.set_border_width_all(1)
        sb.set_corner_radius_all(4)
        _menu.draw_style_box(sb, Rect2(0, 0, 280, h)))
    var scroll := ScrollContainer.new()
    scroll.position = Vector2(5, 1)
    scroll.size = Vector2(270, h - 2)
    scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
    scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_NEVER
    _menu.add_child(scroll)
    var list := Control.new()
    scroll.add_child(list)
    var y := 4.0
    for l in langs:
        var own: Texture2D = _own_flag(l[CODE])
        var row := _row(l, own, 32.0 if own != null else 36.0)
        row.position.y = y
        list.add_child(row)
        y += row.size.y + 2
    list.custom_minimum_size = Vector2(270, y + 2)

func _row(l: PackedStringArray, own: Texture2D, h: float) -> Control:
    var active := l[CODE] == I18n.language
    var row := Control.new()
    row.size = Vector2(270, h)
    row.mouse_filter = Control.MOUSE_FILTER_PASS
    row.mouse_default_cursor_shape = Control.CURSOR_ARROW if active else Control.CURSOR_POINTING_HAND
    var state := {"over": false}
    row.mouse_entered.connect(func(): state["over"] = true; row.queue_redraw())
    row.mouse_exited.connect(func(): state["over"] = false; row.queue_redraw())
    row.draw.connect(func():
        if active or state["over"]:
            var sb := StyleBoxFlat.new()
            sb.bg_color = Color(1, 1, 1, 0.14 if active else 0.08)
            sb.set_corner_radius_all(4)
            row.draw_style_box(sb, Rect2(Vector2.ZERO, row.size)))
    row.gui_input.connect(func(ev: InputEvent):
        if ev is InputEventMouseButton and not ev.pressed and ev.button_index == MOUSE_BUTTON_LEFT:
            _close()
            I18n.set_language(l[CODE]))
    if own != null:
        var pic := TextureRect.new()
        pic.texture = own
        pic.position = Vector2(12, 8)
        pic.mouse_filter = Control.MOUSE_FILTER_IGNORE
        row.add_child(pic)
    else:
        row.add_child(WebText.new().add(l[FLAG], 20, 700, WebStyle.BLACK, [], WebStyle.ARIAL).place(Vector2(13, h / 2.0 - 10)))
    var name_: Control = WebText.new().add(l[DISPLAY], 14, 700, WebStyle.WHITE, [], WebStyle.ARIAL)
    var code: Control = WebText.new().add(l[LABEL], 12, 700, Color(1, 1, 1, 0.55), [], WebStyle.ARIAL)
    var y := (h - 16) / 2.0 + (1 if own == null else 0)     # an emoji's line box pushes the row down
    # A right to left language is a row turned round.
    var turned := l[RTL] != ""
    row.add_child(name_.place(Vector2(270 - 48 - name_.text_size.x if turned else 48.0, y)))
    row.add_child(code.place(Vector2(10.0 if turned else 260 - code.text_size.x, y + 1)))
    if turned:
        row.get_child(0).position.x = 270 - 10 - 28 + 3
    return row

static func _own_flag(code: String) -> Texture2D:
    if SMALL_FLAGS.is_empty():
        var us := ""
        for i in range(13):
            us += '<rect x="0" y="%f" width="150" height="7.69" fill="%s"/>' % [i * 7.69, "#B32929" if i % 2 == 0 else "#F5E6C8"]
        us += '<rect width="60" height="53.85" fill="#0A0A0A"/>'
        for r in range(9):
            for c in range(6 if r % 2 == 0 else 5):
                us += '<polygon points="0,-2.5 0.75,-0.75 2.5,-0.75 1.25,0.5 1.75,2.5 0,1.25 -1.75,2.5 -1.25,0.5 -2.5,-0.75 -0.75,-0.75" fill="#F5E6C8" transform="translate(%f,%f)"/>' % [(5 if r % 2 == 0 else 10) + c * 10, 5 + r * 5.4]
        var bars := func(at: String, turn: float, broken: Array) -> String:
            var out := '<g transform="translate(%s) rotate(%f)" stroke="#0A0A0A" stroke-width="3.5">' % [at, turn]
            for i in range(3):
                var y := (i - 1) * 6
                if broken[i]:
                    out += '<line x1="-10" y1="%d" x2="-2" y2="%d"/><line x1="2" y1="%d" x2="10" y2="%d"/>' % [y, y, y, y]
                else:
                    out += '<line x1="-10" y1="%d" x2="10" y2="%d"/>' % [y, y]
            return out + "</g>"
        SMALL_FLAGS = {
            "en": us,
            "ru": '<rect width="150" height="33.33" fill="#F5E6C8"/><rect y="33.33" width="150" height="33.33" fill="#0A0A0A"/><rect y="66.66" width="150" height="33.34" fill="#B32929"/>',
            "ko": '<rect width="150" height="100" fill="#F5E6C8"/><g transform="translate(75,50)"><path d="M 0,-22 A 22,22 0 0,1 0,22 A 11,11 0 0,1 0,0 A 11,11 0 0,0 0,-22" fill="#B32929"/><path d="M 0,22 A 22,22 0 0,1 0,-22 A 11,11 0 0,1 0,0 A 11,11 0 0,0 0,22" fill="#0A0A0A"/></g>'
                + bars.call("38,28", -56.31, [false, false, false]) + bars.call("112,72", -56.31, [true, true, true])
                + bars.call("112,28", 56.31, [true, false, true]) + bars.call("38,72", 56.31, [false, true, false]),
        }
    if not SMALL_FLAGS.has(code):
        return null
    return WebStyle.svg(SMALL_FLAGS[code], Vector2(150, 100), Vector2(24, 16))
