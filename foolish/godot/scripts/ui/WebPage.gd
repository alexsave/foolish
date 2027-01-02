extends Control

# WebPage.gd - What the menu screens share: the wool, the icon buttons in the corners, a
# section title, the wood buttons, and a page that is laid out again when the window or
# the language changes. A screen puts everything in `page` from _build().

const WebStyle := preload("res://scripts/ui/WebStyle.gd")
const WebText := preload("res://scripts/ui/WebText.gd")
const WebWood := preload("res://scripts/ui/WebWood.gd")
const FoolishTheme := preload("res://scripts/ui/FoolishTheme.gd")
const LanguageButton := preload("res://scripts/ui/LanguageButton.gd")

const SPEAKER := '<path d="M3 9h4l5-4v14l-5-4H3z" fill="#000"/>'
const SPEAKER_ON := SPEAKER + '<path d="M15 9.5a3.5 3.5 0 0 1 0 5" stroke="#000" stroke-width="2.2"/><path d="M17.5 6.5a7.5 7.5 0 0 1 0 11" stroke="#000" stroke-width="2.2"/>'
const SPEAKER_OFF := SPEAKER + '<path d="M15.5 9.5l5 5m0-5l-5 5" stroke="#000" stroke-width="2.2" stroke-linecap="square"/>'

# RoleMark.tsx's check, and a ring cut into the wood: is this seat ready?
const CHECK := '<path d="M4 12.5 L9.5 18.5 L20 5" stroke="#101014" stroke-width="6.6" stroke-linecap="round" stroke-linejoin="round"/><path d="M4 12.5 L9.5 18.5 L20 5" stroke="#2E9E4F" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>'
const RING := '<path d="M3.2 14.4 A9.2 9.2 0 0 0 20.8 14.4" stroke="#ffffff" stroke-opacity="0.5" stroke-width="1.8"/><circle cx="12" cy="12" r="7.8" fill="#281408" fill-opacity="0.45" stroke="#5D3A1A" stroke-width="2.4"/>'

var page: Control
var _dirty := false
var _held := false          # the mouse button is down

func _ready() -> void:
    var wool := TextureRect.new()
    wool.set_anchors_preset(Control.PRESET_FULL_RECT)
    wool.mouse_filter = Control.MOUSE_FILTER_IGNORE
    add_child(wool)
    FoolishTheme.apply_wool_bg(wool)
    # The part of the website's weave that a window shows, at the website's scale.
    wool.texture = load("res://assets/wool_weave.png")
    resized.connect(refresh)
    I18n.language_changed.connect(func(_code: String): refresh())
    _start()
    _rebuild()

# Builds the page again, once for all the changes of a frame. A click needs the button
# that it began on, so a change from the server waits while the mouse button is down.
func refresh() -> void:
    if _dirty or not is_inside_tree():
        return
    _dirty = true
    _settle.call_deferred()

func _input(ev: InputEvent) -> void:
    if ev is InputEventMouseButton and ev.button_index == MOUSE_BUTTON_LEFT:
        _held = ev.pressed
        _settle.call_deferred()

func _settle() -> void:
    if _dirty and not _held:
        _rebuild()

func _rebuild() -> void:
    _dirty = false
    var old := page
    page = Control.new()
    page.size = size
    page.mouse_filter = Control.MOUSE_FILTER_IGNORE
    add_child(page)
    if old != null:
        move_child(page, old.get_index())
    _build()
    if old != null:
        old.visible = false
        old.queue_free()

# For a screen: what it does once, and what it draws.
func _start() -> void:
    pass

func _build() -> void:
    pass

func text(s: String, px: float, weight: int, color: Color, shadow: Array = [], family: int = WebStyle.SANS) -> Control:
    return WebText.new().add(s, px, weight, color, shadow, family)

# Whether a seat is ready, in `w` px on a line of `px` text. Both signs fill one box. The
# website draws a green and a red dot here; Steam's two signs differ by shape too.
func ready_mark(is_ready: bool, w: float, px: float) -> Control:
    return WebText.new().add_picture(WebStyle.svg(CHECK if is_ready else RING, Vector2(24, 24), Vector2(w, w)), w, px)

func put(parent: Control, node: Control, at: Vector2) -> Control:
    parent.add_child(node)
    return node.place(at)

# A line centred on `mid`, its top at `y`.
func put_centered(parent: Control, node: Control, mid: float, y: float) -> Control:
    return put(parent, node, Vector2(mid - node.text_size.x / 2.0, y))

func wood(parent: Control, r: Rect2, seed_value: float, border: int = 2, on_press: Callable = Callable()) -> Button:
    var w := WebWood.new()
    parent.add_child(w)
    return w.setup(r, seed_value, border, on_press)

# h1.title--section
func title(s: String) -> void:
    put_centered(page, text(s, 20.8, 700, WebStyle.WHITE, WebStyle.SHADOW_DARK), size.x / 2.0, 12)

# .lobby__name-input, not in use
func lobby_title(s: String) -> void:
    var t := text(s, 32, 700, WebStyle.WHITE, [], WebStyle.ARIAL)
    t.fit(size.x - 156)
    put_centered(page, t, size.x / 2.0, 12)

# .btn-wood--sm: 12 px Arial bold in a plank that is 38 px wider than its label.
func small_button_width(label: String) -> float:
    return WebStyle.text_width(label, WebStyle.font(WebStyle.ARIAL, 700, 12), 12) + 38.0

func small_button(parent: Control, r: Rect2, seed_value: float, label: String, on_press: Callable) -> Button:
    var b := wood(parent, r, seed_value, 3, on_press)
    label_on(b, text(label, 12, 700, WebStyle.BLACK, [], WebStyle.ARIAL))
    return b

func label_on(b: Control, t: Control, dx: float = 0.0) -> void:
    b.add_child(t)
    t.center_in(Rect2(Vector2(dx, 0), b.size))

# The text of an input over its plank: the caret and the keys are Godot's own.
func wood_edit(parent: Control, r: Rect2, px: int) -> LineEdit:
    var e := LineEdit.new()
    e.flat = true
    for st in ["normal", "focus", "read_only"]:
        e.add_theme_stylebox_override(st, StyleBoxEmpty.new())
    e.add_theme_font_override("font", WebStyle.font(WebStyle.ARIAL, 700 if px > 20 else 400, px))
    e.add_theme_font_size_override("font_size", px)
    e.add_theme_color_override("font_color", WebStyle.WHITE)
    e.add_theme_color_override("caret_color", WebStyle.WHITE)
    e.alignment = HORIZONTAL_ALIGNMENT_CENTER
    e.position = r.position
    e.size = r.size
    e.context_menu_enabled = false
    parent.add_child(e)
    return e

# The shadow under what a wood_edit holds, in step with its keys. `top` is the line's top.
func edit_shadow(plank: Control, e: LineEdit, weight: int, px: float, top: float) -> void:
    var shade := Control.new()
    shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
    plank.add_child(shade)
    plank.move_child(shade, e.get_index())
    var sync := func(s: String):
        for c in shade.get_children():
            c.queue_free()
        if s != "":
            var t := text(s, px, weight, Color(1, 1, 1, 0), WebStyle.SHADOW_DARKER, WebStyle.ARIAL)
            shade.add_child(t)
            t.center_in(Rect2(Vector2.ZERO, plank.size))
            t.position.y = top
    e.text_changed.connect(sync)
    sync.call(e.text)

# The ring that a browser draws round an input in use, when the page does not take it away.
func focus_ring(plank: Control) -> void:
    var ring := Panel.new()
    ring.mouse_filter = Control.MOUSE_FILTER_IGNORE
    for side in [[1.0, 1, Color.WHITE, 3], [0.0, 2, Color(0, 0.3725, 0.8), 2]]:
        var sb := StyleBoxFlat.new()
        sb.draw_center = false
        sb.border_color = side[2]
        sb.set_border_width_all(side[1])
        sb.set_corner_radius_all(side[3])
        ring.draw.connect(func(): ring.draw_style_box(sb, Rect2(Vector2.ZERO, plank.size).grow(side[0])))
    ring.add_theme_stylebox_override("panel", StyleBoxEmpty.new())
    plank.add_child(ring)

func icon_button(right: bool, seed_value: float, on_press: Callable) -> Button:
    return wood(page, Rect2(size.x - 54 if right else 10.0, 10, 44, 44), seed_value, 2, on_press)

func back_button() -> void:
    var b := icon_button(false, 0.2, go_dashboard)
    b.add_child(text("<", 28, 700, WebStyle.BLACK, [], WebStyle.ARIAL).place(Vector2(13.81, 6)))

func sound_button() -> void:
    var b := icon_button(true, 0.7, func():
        AudioManager.toggle_muted()
        refresh())
    picture(b, WebStyle.svg(SPEAKER_OFF if AudioManager.muted else SPEAKER_ON, Vector2(24, 24), Vector2(26, 26)), Vector2(9, 9))

func picture(parent: Control, tex: Texture2D, at: Vector2) -> TextureRect:
    var t := TextureRect.new()
    t.texture = tex
    t.position = at
    t.mouse_filter = Control.MOUSE_FILTER_IGNORE
    parent.add_child(t)
    return t

func language_button() -> void:
    var b := LanguageButton.new()
    page.add_child(b)
    b.position = size - Vector2(50, 50)

func go_dashboard() -> void:
    get_tree().change_scene_to_file("res://scenes/Dashboard.tscn")

# A list that runs past the window scrolls. The website cuts it off there.
func scroller(top: float) -> Control:
    var s := ScrollContainer.new()
    s.position = Vector2(0, top)
    s.size = size - s.position
    s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
    s.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_NEVER
    page.add_child(s)
    var body := Control.new()
    body.custom_minimum_size = Vector2(size.x, 0)
    body.mouse_filter = Control.MOUSE_FILTER_PASS
    s.add_child(body)
    return body

# .win-screen__results: a frame round `content` px of rows, that ends 6.4 px above the
# bottom of the window at the latest. Returns the inside of the frame, which scrolls.
func results_list(y: float, content: float, width: float = 420) -> Control:
    var f := wood(page, Rect2(size.x / 2.0 - width / 2.0, y, width, minf(content + 4, roundf(size.y - 6.4 - y))), 0.5, 2)
    f.picture = false
    f.hollow = true
    f.drop = [3, 6, 0.4]
    f.inset = WebWood.PLAIN
    var s := ScrollContainer.new()
    s.position = Vector2(2, 2)
    s.size = f.size - Vector2(4, 4)
    s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
    s.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_NEVER
    f.add_child(s)
    var body := Control.new()
    body.custom_minimum_size = Vector2(width - 4, content)
    body.size = body.custom_minimum_size
    body.mouse_filter = Control.MOUSE_FILTER_PASS
    s.add_child(body)
    return body

# .result-card: a row of a frame. Its wood stops above the line that ends it.
func result_row(frame: Control, y: float, height: float, id: String, last: bool) -> Control:
    var r := wood(frame, Rect2(0, y, 416, height - (0 if last else 1)), WebStyle.seed_from(id), 0)
    r.flip = WebStyle.flip_from(id)
    r.drop = []
    r.inset = WebWood.PLAIN
    if not last:
        var line := ColorRect.new()
        line.color = Color(0, 0, 0, 0.28)
        line.position = Vector2(0, y + height - 1)
        line.size = Vector2(416, 1)
        line.mouse_filter = Control.MOUSE_FILTER_IGNORE
        frame.add_child(line)
    return r

# .empty-state: centred lines with 32 px round them. Its height.
static func empty_height(s: String) -> float:
    return 64.0 + 21.0 * WebText.wrap(s, 17.6, 400, 352).size()

func empty_state(parent: Control, y: float, s: String, width: float = 352) -> void:
    var at := y + 32
    for line in WebText.wrap(s, 17.6, 400, width):
        put_centered(parent, text(line, 17.6, 400, WebStyle.WHITE, WebStyle.SHADOW_DARK), parent.size.x / 2.0 if parent != page else size.x / 2.0, at)
        at += 21
