extends Control

# CardNode.gd - A card as the website draws it (CardFace.tsx, CardBack.tsx, FlightCard.tsx).

const WebStyle := preload("res://scripts/ui/WebStyle.gd")
const SUIT_GLYPHS := ["♠", "♥", "♣", "♦"]
const RANK_LABELS := ["?", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
const CARD_SIZE := Vector2(50, 70)
const RED := Color("#dc2626")
const BACK_BORDER := Color("#8B0000")

var suit := 0
var value := 5
var face_down := false
var layers := 1            # of a card that lies face down: the cards of its pile
var selected := false
var lifted := false        # the small shadow of a card that the pointer holds
var _flight := -1.0        # how far its flight is, -1 for a card that lies

static var _back: Texture2D = null
static var _boxes := {}

func setup(p_suit: int, p_value: int, p_face_down: bool = false) -> void:
    suit = p_suit
    value = p_value
    face_down = p_face_down
    queue_redraw()

func set_selected(on: bool) -> void:
    if selected != on:
        selected = on
        queue_redraw()

func set_flight_progress(p: float) -> void:
    _flight = p
    queue_redraw()

func _ready() -> void:
    texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
    resized.connect(queue_redraw)

func _draw() -> void:
    if face_down:
        for i in range(layers):
            draw_back(self, size / 2.0 + Vector2(-1, -2) * i, CARD_SIZE, PI / 2.0)
        draw_set_transform(Vector2.ZERO)
        return
    var box := Rect2(Vector2.ZERO, size)
    if _flight > 0.0:
        # The blur goes in steps of 4 px, so a flight uses five pictures.
        var blur := clampf(roundf(_flight * 5.0) * 4.0, 4.0, 20.0)
        draw_style_box(WebStyle.box_shadow(blur, 0.4), Rect2(Vector2(0, 10.0 * _flight), size))
    if lifted:
        draw_style_box(WebStyle.box_shadow(4, 0.3), Rect2(Vector2(0, 2), size))
    draw_style_box(frame(Color.WHITE, Color.RED if selected else Color.BLACK, 2, 5), box)
    _draw_face()

static func frame(fill: Color, line: Color, width: int, radius: int) -> StyleBoxFlat:
    var key := [fill, line, width, radius]
    if not _boxes.has(key):
        var sb := StyleBoxFlat.new()
        sb.bg_color = fill
        sb.draw_center = fill.a > 0.0
        sb.border_color = line
        sb.set_border_width_all(width)
        sb.set_corner_radius_all(radius)
        _boxes[key] = sb
    return _boxes[key]

# One card back of `s` px about `middle`, turned by `angle`. Leaves the transform set.
static func draw_back(on: CanvasItem, middle: Vector2, s: Vector2, angle: float, radius: int = 5) -> void:
    if _back == null:
        _back = load("res://assets/fern_cardback.png")
    on.draw_set_transform(middle, angle)
    var box := Rect2(-s / 2.0, s)
    var inner := box.grow(-0.5)
    var r := radius - 0.5
    var points := PackedVector2Array()
    var uvs := PackedVector2Array()
    for corner in range(4):
        var c := Vector2(inner.end.x - r if corner in [0, 3] else inner.position.x + r,
            inner.end.y - r if corner < 2 else inner.position.y + r)
        for step in range(5):
            var at := c + Vector2.from_angle((corner + step / 4.0) * PI / 2.0) * r
            points.append(at)
            uvs.append((at - inner.position) / inner.size)
    on.draw_colored_polygon(points, Color.WHITE, uvs, _back)
    on.draw_style_box(frame(Color.TRANSPARENT, BACK_BORDER, 1, radius), box)

func _draw_face() -> void:
    var rank: String = RANK_LABELS[value] if value >= 1 and value <= 13 else "?"
    var pip: String = SUIT_GLYPHS[suit] if suit >= 0 and suit < 4 else "?"
    var mid := size / 2.0
    if size.x - 4.0 < 40.0:
        # A card of a long hand is thin: the rank over the suit, in the middle.
        _put(rank, 20, Vector2(mid.x, mid.y - 1))
        _put(pip, 20, Vector2(mid.x, mid.y + 14))
        return
    for turn in [0.0, PI]:
        # "10" is 0.08 em tighter and starts 3 px on.
        _put(rank, 20, Vector2(13.5 if rank == "10" else 12.0, 20), turn, -1.6 if rank == "10" else 0.0)
        _put(pip, 14, Vector2(12, 35), turn)
    _put(pip, 32, Vector2(mid.x, 46))
    draw_set_transform(Vector2.ZERO)

# `s` in `px`, its middle and its baseline at `at`; with `turn`, from the other end of the card.
func _put(s: String, px: int, at: Vector2, turn: float = 0.0, tighter: float = 0.0) -> void:
    var f := WebStyle.font(WebStyle.GEORGIA, 700, px)
    var n := px * WebStyle.UNITS
    var u := 1.0 / WebStyle.UNITS
    var over := get_viewport().get_oversampling() * 2.0 * u * scale.x
    var w := tighter * s.length()
    for i in range(s.length()):
        w += WebStyle.text_width(s[i], f, px)
    var x := at.x - w / 2.0
    var ink := RED if suit % 2 == 1 else Color.BLACK
    for i in range(s.length()):
        var from := Vector2(x, at.y)
        draw_set_transform(size - from if turn > 0.0 else from, turn, Vector2(u, u))
        f.draw_string(get_canvas_item(), Vector2.ZERO, s[i], HORIZONTAL_ALIGNMENT_LEFT, -1, n, ink, 3, 0, 0, over)
        x += WebStyle.text_width(s[i], f, px) + tighter
