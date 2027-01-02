extends Control

# WebText.gd - One line of text as a browser draws it: a fractional font size, a blurred
# CSS shadow, and emoji at the width the system gives them. A line can hold several runs
# on one baseline.

const WebStyle := preload("res://scripts/ui/WebStyle.gd")

var _runs: Array[Dictionary] = []   # {t, font, px, color, shadow, emoji, w, gap}
var _ascent := 0
var _fraction := 0.0                # of a px, that a Control's position cannot hold
var text_size := Vector2.ZERO

func _init() -> void:
    mouse_filter = Control.MOUSE_FILTER_IGNORE
    texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR

static func _is_emoji(s: String, i: int) -> bool:
    var c := s.unicode_at(i)
    return (c >= 0x1F000 and c <= 0x1FAFF) or (i + 1 < s.length() and s.unicode_at(i + 1) == 0xFE0F)

# Adds a run after the last one, `gap` px on. Returns this node, to chain.
func add(s: String, px: float, weight: int, color: Color, shadow: Array = [], family: int = WebStyle.SANS, gap: float = 0.0) -> Control:
    var f := WebStyle.font(family, weight, px)
    _ascent = maxi(_ascent, WebStyle.ascent(f, px))
    text_size.y = maxf(text_size.y, WebStyle.line_height(f, px))
    var i := 0
    while i < s.length():
        var emoji := _is_emoji(s, i)
        var from := i
        if emoji:
            var flag := s.unicode_at(i) >= 0x1F1E6 and s.unicode_at(i) <= 0x1F1FF
            i += 2 if flag else 1
            while i < s.length() and (s.unicode_at(i) in [0xFE0F, 0x200D] or s.unicode_at(i - 1) == 0x200D
                    or (s.unicode_at(i) >= 0x1F3FB and s.unicode_at(i) <= 0x1F3FF)):
                i += 1
        else:
            while i < s.length() and not _is_emoji(s, i):
                i += 1
        var part := s.substr(from, i - from)
        var w := WebStyle.emoji_width(px) if emoji else WebStyle.text_width(part, f, px)
        _runs.append({"t": part, "font": f, "px": px, "color": color, "shadow": shadow, "emoji": emoji, "w": w, "gap": gap})
        text_size.x += gap + w
        gap = 0.0
    size = text_size.ceil()
    custom_minimum_size = size
    queue_redraw()
    return self

# Adds a picture `w` px square as a run, its middle on the middle of a `px` text line.
func add_picture(tex: Texture2D, w: float, px: float) -> Control:
    var f := WebStyle.font(WebStyle.SANS, 400, px)
    _ascent = maxi(_ascent, WebStyle.ascent(f, px))
    text_size.y = maxf(text_size.y, WebStyle.line_height(f, px))
    _runs.append({"t": "", "tex": tex, "w": w, "gap": 0.0, "emoji": false, "shadow": [], "color": Color.WHITE,
        "y": roundf((WebStyle.line_height(f, px) - w) / 2.0)})
    text_size.x += w
    queue_redraw()
    return self

func clear() -> void:
    _runs.clear()
    _ascent = 0
    text_size = Vector2.ZERO
    queue_redraw()

# Puts the top left of the line box at `at`, in the parent's px.
func place(at: Vector2) -> Control:
    _fraction = at.x - floorf(at.x)
    position = Vector2(floorf(at.x), roundf(at.y))
    queue_redraw()
    return self

func center_in(r: Rect2) -> Control:
    return place(Vector2(r.position.x + (r.size.x - text_size.x) / 2.0, r.position.y + (r.size.y - text_size.y) / 2.0))

# Cuts the line to `width` px and ends it with an ellipsis, as text-overflow does.
func fit(width: float) -> Control:
    var x := 0.0
    for i in range(_runs.size()):
        var r := _runs[i]
        x += r["gap"]
        if x + r["w"] <= width or (r["emoji"] and x + r["w"] <= width):
            x += r["w"]
            continue
        var t: String = r["t"]
        while t != "" and x + WebStyle.text_width(t + "…", r["font"], r["px"]) > width:
            t = t.left(-1)
        if r["emoji"]:
            r["emoji"] = false
        r["t"] = t + "…"
        r["w"] = WebStyle.text_width(r["t"], r["font"], r["px"])
        _runs.resize(i + 1)
        text_size.x = x + r["w"]
        break
    queue_redraw()
    return self

# Words in lines no wider than `width`.
static func wrap(s: String, px: float, weight: int, width: float, family: int = WebStyle.SANS) -> PackedStringArray:
    var f := WebStyle.font(family, weight, px)
    var lines := PackedStringArray()
    var line := ""
    for word in s.split(" "):
        var longer := word if line == "" else line + " " + word
        if line != "" and WebStyle.text_width(longer, f, px) > width:
            lines.append(line)
            line = word
        else:
            line = longer
    lines.append(line)
    return lines

func _draw() -> void:
    var x := _fraction
    # A glyph starts at a fraction of a px. Two texels for a px and a linear filter put it
    # there: each px on screen is the mean of the texels under it.
    var over := get_viewport().get_oversampling() * 2.0
    for r in _runs:
        x += r["gap"]
        if r.has("tex"):
            draw_set_transform(Vector2.ZERO)
            draw_texture(r["tex"], Vector2(roundf(x), r["y"]))
            x += r["w"]
            continue
        for layer in r["shadow"]:
            for t in WebStyle.taps(layer):
                _draw_run(r, Vector2(x, _ascent) + t[0], Color(0, 0, 0, t[1]), over)
        _draw_run(r, Vector2(x, _ascent), r["color"], over)
        x += r["w"]
    draw_set_transform(Vector2.ZERO)

func _draw_run(r: Dictionary, at: Vector2, color: Color, over: float) -> void:
    var px: float = r["px"]
    var u := 1.0 / WebStyle.UNITS
    var n := roundi(px * WebStyle.UNITS)
    if r["emoji"]:
        # An emoji keeps its own colours. Its shadow is its shape in black.
        var natural: float = r["font"].get_string_size(r["t"], HORIZONTAL_ALIGNMENT_LEFT, -1, n).x * u
        var k: float = r["w"] / natural
        # An emoji is a picture, and a browser starts it on a whole px.
        draw_set_transform(Vector2(floorf(at.x + 0.5), at.y), 0.0, Vector2(k * u, k * u))
        if color.r + color.g + color.b == 0.0 and color.a == 1.0:
            color = Color.WHITE
        r["font"].draw_string(get_canvas_item(), Vector2.ZERO, r["t"], HORIZONTAL_ALIGNMENT_LEFT, -1, n,
            Color(1, 1, 1, color.a) if color.a == 1.0 else color, 3, 0, 0, over * u)
        return
    draw_set_transform(at, 0.0, Vector2(u, u))
    r["font"].draw_string(get_canvas_item(), Vector2.ZERO, r["t"], HORIZONTAL_ALIGNMENT_LEFT, -1, n, color, 3, 0, 0, over * u)
