extends Control

# CardNode.gd - Authentic foolish.cards playing card: crisp white face (#FFFFFF),
# 2px black border, crimson #B22222 red suits / black suits, top-left and rotated
# bottom-right corner indices, large centered suit, Khokhloma card back, smooth
# hover lift, click selection, and Godot drag-and-drop.

signal card_clicked(card_node: Control)
signal card_dropped_on_me(drag_data: Dictionary, target_card_node: Control)

const SUIT_GLYPHS := ["\u2660", "\u2665", "\u2663", "\u2666"]
const RANK_LABELS := ["?", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
const CARD_SIZE := Vector2(50.0, 70.0)

static var _khokhloma_tex: Texture2D = null
static var _card_font: SystemFont = null
static var _card_font_ten: FontVariation = null
static var _soft_shadow_tex: ImageTexture = null

# Precomputed Gaussian-blurred card shadow (sigma = 6px card-local -> ~10.8px screen at 1.8x, PAD = 32 > 5*sigma)
static func _get_soft_shadow_tex() -> ImageTexture:
    if _soft_shadow_tex == null:
        const PAD := 32
        const W := 50 + PAD * 2
        const H := 70 + PAD * 2
        var im := Image.create(W, H, false, Image.FORMAT_RGBA8)
        for y in range(H):
            var dy := 0.0
            if y < PAD:
                dy = float(PAD - y)
            elif y >= PAD + 70:
                dy = float(y - (PAD + 69))
            for x in range(W):
                var dx := 0.0
                if x < PAD:
                    dx = float(PAD - x)
                elif x >= PAD + 50:
                    dx = float(x - (PAD + 49))
                var d2 := dx * dx + dy * dy
                var a := exp(-d2 / (2.0 * 6.0 * 6.0))
                im.set_pixel(x, y, Color(0.0, 0.0, 0.0, a))
        _soft_shadow_tex = ImageTexture.create_from_image(im)
    return _soft_shadow_tex

static func get_khokhloma() -> Texture2D:
    if _khokhloma_tex == null:
        _khokhloma_tex = load("res://assets/fern_cardback.png") as Texture2D
        if _khokhloma_tex == null:
            _khokhloma_tex = load("res://assets/khokhloma-pattern.png") as Texture2D
        if _khokhloma_tex == null:
            var img := Image.load_from_file(ProjectSettings.globalize_path("res://assets/khokhloma-pattern.png"))
            if img != null and not img.is_empty():
                _khokhloma_tex = ImageTexture.create_from_image(img)
    return _khokhloma_tex

static func _get_card_font() -> SystemFont:
    if _card_font == null:
        _card_font = SystemFont.new()
        _card_font.font_names = PackedStringArray(["Georgia", "Times New Roman", "serif"])
        _card_font.font_weight = 700
    return _card_font

static func _get_card_font_ten() -> FontVariation:
    if _card_font_ten == null:
        _card_font_ten = FontVariation.new()
        _card_font_ten.base_font = _get_card_font()
        _card_font_ten.spacing_glyph = -2 # ~ -0.08em at 20px, matching CardFace.tsx tenStyle
    return _card_font_ten

var suit: int = 0
var value: int = 5
var face_down: bool = false
var is_trump: bool = false
var selected: bool = false
var draggable: bool = false
var accept_cover_drop: bool = false
var hover_lift_enabled: bool = false

var _hovered: bool = false
var _drop_highlighted: bool = false
var _flight_progress: float = -1.0
var _flight_shadow: TextureRect = null
var _lift_tween: Tween = null
var _base_z_index: int = 0

@onready var _bg: Panel = $Panel
@onready var _back_tex: TextureRect = $Panel/BackTex
@onready var _top_corner: Control = $Panel/TopCorner
@onready var _top_rank: Label = $Panel/TopCorner/TopRank
@onready var _top_suit: Label = $Panel/TopCorner/TopSuit
@onready var _bottom_corner: Control = $Panel/BottomCorner
@onready var _bottom_rank: Label = $Panel/BottomCorner/BottomRank
@onready var _bottom_suit: Label = $Panel/BottomCorner/BottomSuit
@onready var _center_label: Label = $Panel/CenterLabel

func setup(p_suit: int, p_value: int, p_face_down: bool = false, p_trump: bool = false) -> void:
    suit = p_suit
    value = p_value
    face_down = p_face_down
    is_trump = p_trump
    _refresh()

func set_base_z_index(z: int) -> void:
    _base_z_index = z
    if not _hovered and not selected:
        z_index = _base_z_index

func set_selected(val: bool) -> void:
    selected = val
    _update_lift(true)
    _refresh()

func set_drop_highlight(val: bool) -> void:
    if _drop_highlighted == val:
        return
    _drop_highlighted = val
    _refresh()

func set_flight_progress(p: float) -> void:
    _flight_progress = p
    if _flight_shadow == null and is_node_ready():
        _bg.clip_contents = false
        _flight_shadow = TextureRect.new()
        _flight_shadow.texture = _get_soft_shadow_tex()
        _flight_shadow.mouse_filter = Control.MOUSE_FILTER_IGNORE
        _flight_shadow.show_behind_parent = true
        _flight_shadow.position = Vector2(-32.0, -32.0)
        _flight_shadow.size = Vector2(114.0, 134.0)
        _bg.add_child(_flight_shadow)
    if _flight_shadow != null:
        _flight_shadow.visible = (p > 0.01)
        _flight_shadow.position = Vector2(-32.0, -32.0 + 9.0 * p)
        _flight_shadow.modulate = Color(1.0, 1.0, 1.0, 0.38 * p)

func _ready() -> void:
    custom_minimum_size = CARD_SIZE
    size = CARD_SIZE
    pivot_offset = CARD_SIZE * 0.5
    mouse_filter = Control.MOUSE_FILTER_STOP
    gui_input.connect(_on_gui_input)
    mouse_entered.connect(_on_mouse_entered)
    mouse_exited.connect(_on_mouse_exited)

    var font := _get_card_font()
    _top_rank.add_theme_font_override("font", font)
    _top_suit.add_theme_font_override("font", font)
    _bottom_rank.add_theme_font_override("font", font)
    _bottom_suit.add_theme_font_override("font", font)
    _center_label.add_theme_font_override("font", font)

    _refresh()
    _update_lift(false)

func _notification(what: int) -> void:
    if what == NOTIFICATION_DRAG_END:
        set_drop_highlight(false)

func _refresh() -> void:
    if not is_node_ready():
        return
    var style := StyleBoxFlat.new()
    style.corner_radius_top_left = 5
    style.corner_radius_top_right = 5
    style.corner_radius_bottom_left = 5
    style.corner_radius_bottom_right = 5
    style.border_width_left = 1 if face_down else 2
    style.border_width_top = 1 if face_down else 2
    style.border_width_right = 1 if face_down else 2
    style.border_width_bottom = 1 if face_down else 2
    style.shadow_size = 0

    if face_down:
        style.bg_color = Color(180.0 / 255.0, 14.0 / 255.0, 9.0 / 255.0)
        style.border_color = Color("#8B0000")
        _back_tex.texture = get_khokhloma()
        _back_tex.visible = true
        _top_corner.visible = false
        _bottom_corner.visible = false
        _center_label.visible = false
    else:
        style.bg_color = Color(1.0, 1.0, 1.0)
        if _drop_highlighted:
            style.border_color = Color(0.824, 0.565, 0.008)
            style.border_width_left = 3
            style.border_width_top = 3
            style.border_width_right = 3
            style.border_width_bottom = 3
        elif selected:
            style.border_color = Color(1.0, 0.0, 0.0) # Exact StyleContext.tsx selectedBorderColor: 'red'
        else:
            style.border_color = Color(0.0, 0.0, 0.0)

        _back_tex.visible = false
        _top_corner.visible = true
        _bottom_corner.visible = true
        _center_label.visible = true

        var is_red := (suit == 1 or suit == 3)
        var ink := Color("#dc2626") if is_red else Color(0.0, 0.0, 0.0) # Exact CardFace.tsx
        var rank_str: String = RANK_LABELS[value] if (value >= 1 and value <= 13) else "?"
        var suit_str: String = SUIT_GLYPHS[suit] if (suit >= 0 and suit < 4) else "?"

        # Keep 20px for all ranks including "10" (matching CardFace.tsx tenStyle: -0.08em, marginLeft 3px)
        var is_ten := (rank_str == "10")
        var rfont: Font = _get_card_font_ten() if is_ten else _get_card_font()
        _top_rank.add_theme_font_override("font", rfont)
        _bottom_rank.add_theme_font_override("font", rfont)
        _top_rank.add_theme_font_size_override("font_size", 20)
        _bottom_rank.add_theme_font_size_override("font_size", 20)
        var rx_shift := 2.5 if is_ten else 0.0
        _top_rank.offset_left = -10.0 + rx_shift
        _top_rank.offset_right = 22.0 + rx_shift
        _bottom_rank.offset_left = -10.0 + rx_shift
        _bottom_rank.offset_right = 22.0 + rx_shift

        _top_rank.text = rank_str
        _top_suit.text = suit_str
        _bottom_rank.text = rank_str
        _bottom_suit.text = suit_str
        _center_label.text = suit_str

        _top_rank.add_theme_color_override("font_color", ink)
        _top_suit.add_theme_color_override("font_color", ink)
        _bottom_rank.add_theme_color_override("font_color", ink)
        _bottom_suit.add_theme_color_override("font_color", ink)
        _center_label.add_theme_color_override("font_color", ink)

    _bg.add_theme_stylebox_override("panel", style)

func _update_lift(animate: bool) -> void:
    if not is_node_ready():
        return
    var target_y := 0.0
    if selected:
        target_y = -22.0
    elif _hovered and hover_lift_enabled:
        target_y = -12.0

    if hover_lift_enabled:
        if _hovered:
            z_index = _base_z_index + 40
        elif selected:
            z_index = _base_z_index + 20
        else:
            z_index = _base_z_index

    if _lift_tween != null and _lift_tween.is_valid():
        _lift_tween.kill()
    if animate:
        _lift_tween = create_tween()
        _lift_tween.set_trans(Tween.TRANS_CUBIC)
        _lift_tween.set_ease(Tween.EASE_OUT)
        _lift_tween.tween_property(_bg, "position:y", target_y, 0.14)
    else:
        _bg.position.y = target_y

func _on_mouse_entered() -> void:
    _hovered = true
    if hover_lift_enabled:
        _update_lift(true)

func _on_mouse_exited() -> void:
    _hovered = false
    set_drop_highlight(false)
    if hover_lift_enabled:
        _update_lift(true)

func _on_gui_input(event: InputEvent) -> void:
    if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
        card_clicked.emit(self)

func _get_drag_data(_at_position: Vector2) -> Variant:
    if not draggable or face_down:
        return null
    var preview_wrap := Control.new()
    preview_wrap.mouse_filter = Control.MOUSE_FILTER_IGNORE
    var card_scene := load("res://scenes/CardNode.tscn") as PackedScene
    if card_scene != null:
        var ghost := card_scene.instantiate()
        ghost.mouse_filter = Control.MOUSE_FILTER_IGNORE
        ghost.draggable = false
        ghost.hover_lift_enabled = false
        ghost.accept_cover_drop = false
        preview_wrap.add_child(ghost)
        ghost.setup(suit, value, false, is_trump)
        ghost.position = -CARD_SIZE * 0.5
        ghost.rotation = 0.06
        ghost.scale = Vector2(1.06, 1.06)
        ghost.modulate = Color(1.0, 1.0, 1.0, 0.94)
    set_drag_preview(preview_wrap)
    return {
        "type": "foolish_card",
        "suit": suit,
        "value": value,
        "source_global_pos": global_position,
    }

func _can_drop_data(_at_position: Vector2, data: Variant) -> bool:
    if not accept_cover_drop:
        return false
    if data is Dictionary and data.get("type", "") == "foolish_card":
        set_drop_highlight(true)
        return true
    return false

func _drop_data(_at_position: Vector2, data: Variant) -> void:
    set_drop_highlight(false)
    if data is Dictionary and data.get("type", "") == "foolish_card":
        card_dropped_on_me.emit(data, self)
