extends Button

# WebWood.gd - A plank of the website's wood: the picture from its seed, the border, the
# inset lines and the drop shadow (--shadow-wood-*). With `live` it is a button and lights
# up under the pointer.

const WebStyle := preload("res://scripts/ui/WebStyle.gd")
const HOVER := preload("res://shaders/web_hover.gdshader")
const OUTSIDE := preload("res://shaders/outside_box.gdshader")

const LINES := 0        # an inset light line on top and a dark one below
const PLAIN := 1        # no inset lines: the picture lies over them
const INPUT := 2        # --shadow-input-inset

var seed_ := 0.5
var flip := false
var border := 2
var border_color := WebStyle.WOOD_DARK
var inset := LINES
var drop := [2, 4, 0.4]     # y, blur, alpha; [] for none
var live := false
var picture := true
var steady := false         # the pointer does not change its shadow and its lines
var hollow := false         # a border alone, with what lies under it in view
var _lit := 0.0
var _around: Control = null
var _rest := Vector2.ZERO

static func _shared_material() -> ShaderMaterial:
    var m := ShaderMaterial.new()
    m.shader = HOVER
    return m

func _init() -> void:
    for s in ["normal", "hover", "pressed", "disabled", "focus", "hover_pressed"]:
        add_theme_stylebox_override(s, StyleBoxEmpty.new())
    focus_mode = Control.FOCUS_NONE
    mouse_filter = Control.MOUSE_FILTER_IGNORE

# The plank at `r` in the parent. `on_press` makes it a button.
func setup(r: Rect2, seed_value: float, border_px: int = 2, on_press: Callable = Callable()) -> Button:
    _rest = r.position
    position = r.position
    size = r.size
    seed_ = seed_value
    border = border_px
    if on_press.is_valid():
        live = true
        mouse_filter = Control.MOUSE_FILTER_STOP
        mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
        pressed.connect(on_press)
        mouse_entered.connect(_light.bind(1.0))
        mouse_exited.connect(_light.bind(0.0))
        material = _shared_material()
    return self

func move_to(at: Vector2) -> void:
    _rest = at
    position = at - Vector2(0, _lit)

func set_dim(on: bool) -> void:
    dim(self, on)

# What one cannot use now. A child of a plank needs its own call.
static func dim(item: Control, on := true) -> void:
    if item.material == null:
        item.material = _shared_material()
    item.set_instance_shader_parameter("dim", 1.0 if on else 0.0)

func _light(to: float) -> void:
    if disabled:
        to = 0.0
    create_tween().tween_method(_set_lit, _lit, to, 0.2).set_ease(Tween.EASE_IN_OUT)

func _set_lit(v: float) -> void:
    _lit = v
    position.y = _rest.y - v
    set_instance_shader_parameter("amount", v)
    queue_redraw()

func _draw() -> void:
    var box := Rect2(Vector2.ZERO, size)
    var lit := _lit > 0.5 and not steady
    if not drop.is_empty():
        # Under a pointer the shadow drops to 0 4px 8px rgba(0, 0, 0, 0.5).
        var sh := WebStyle.box_shadow(drop[1], drop[2]) if not lit else WebStyle.box_shadow(8, 0.5)
        var under := Rect2(Vector2(0, 4 if lit else drop[0]), size)
        if hollow:
            _draw_outside(sh, under)
        else:
            draw_style_box(sh, under)
    if hollow:
        for r in [Rect2(0, 0, size.x, border), Rect2(0, size.y - border, size.x, border),
                Rect2(0, border, border, size.y - 2 * border), Rect2(size.x - border, border, border, size.y - 2 * border)]:
            draw_rect(r, border_color)
    elif border > 0:
        draw_rect(box, border_color)
    var in_ := box.grow(-border)
    if picture:
        draw_picture(in_, seed_, flip)
    match inset:
        LINES:
            var h := 2.0 if lit else 1.0
            draw_rect(Rect2(in_.position, Vector2(in_.size.x, h)), Color(1, 1, 1, 0.3 if h > 1.0 else 0.2))
            draw_rect(Rect2(in_.position.x, in_.end.y - h, in_.size.x, h), Color(0, 0, 0, 0.4 if h > 1.0 else 0.3))
        INPUT:
            draw_texture_rect(WebStyle.input_inset(Vector2i(in_.size)), in_, false)

# The shadow of a frame, which one could see inside it.
func _draw_outside(sh: StyleBox, r: Rect2) -> void:
    if _around == null:
        _around = Control.new()
        _around.mouse_filter = Control.MOUSE_FILTER_IGNORE
        _around.show_behind_parent = true
        _around.material = ShaderMaterial.new()
        _around.material.shader = OUTSIDE
        _around.draw.connect(func(): _around.draw_style_box(sh, r))
        add_child(_around)
    _around.material.set_shader_parameter("box", size)

# The wood of `seed_value` in `r`, turned over left to right when `turned`.
func draw_picture(r: Rect2, seed_value: float, turned: bool) -> void:
    if turned:
        draw_set_transform(Vector2(r.position.x * 2.0 + r.size.x, 0), 0.0, Vector2(-1, 1))
    draw_texture_rect_region(WebStyle.wood(), r, WebStyle.wood_part(seed_value, r.size))
    if turned:
        draw_set_transform(Vector2.ZERO)
