extends RefCounted

# WebStyle.gd - What the website's CSS says (foolish/src/styles), for the menu screens:
# its fonts, its shadows, its colours and its wood. Sizes are CSS px. Each number here is
# the stylesheet's own.

const WOOD_DARK := Color("#5D3A1A")
const WHITE := Color("#ffffff")
const BLACK := Color("#000000")
const MUTED := Color("#cccccc")
const SUCCESS := Color("#4ADE80")
const ERROR := Color("#F87171")

# A CSS shadow, one entry for each layer: [x, y, blur, alpha], black.
const SHADOW_NONE := []
const SHADOW_DARK := [[1, 1, 2, 0.8]]                                  # --text-shadow-dark
const SHADOW_DARKER := [[2, 2, 4, 0.9]]                                # --text-shadow-darker
const SHADOW_BADGE := [[1, 1, 1, 0.5]]                                 # .badge
const SHADOW_OUTLINE := [[0, 0, 3, 1.0], [0, 0, 3, 1.0], [0, 0, 3, 1.0]]   # --text-shadow-outline
const SHADOW_LABEL := [[0, 1, 2, 0.9], [0, 0, 3, 0.75], [0, 0, 1, 0.9]]    # --text-shadow-label

const SANS := 0    # the body's font stack (base.css), the system's own font
const ARIAL := 1   # what a browser draws in a button and an input
const SYMBOL := 2  # a sign that Arial lacks: the system's symbol font, made bold as a browser does
const GEORGIA := 3 # the faces of the cards

const SF_PATH := "/System/Library/Fonts/SFNS.ttf"
# The letter spacing of the macOS system font by size, in 1/1000 em. A browser applies it.
const SF_TRACKING := [[10, 12], [11, 6], [12, 0], [13, -6], [14, -11], [15, -16], [16, -20], [17, -25],
    [18, -25], [19, -24], [20, -20], [21, -18], [22, -12], [23, -4], [24, 3], [28, 13]]
# The width of an emoji by font size. Below 24 px the system draws it wider than its em.
const EMOJI_WIDTH := [[10, 12.5], [11, 14], [12, 15], [13.6, 17], [16, 20], [17.6, 21], [20, 22], [24, 24]]

# Text is laid out at this many units for a px, because a Godot font size is a whole number
# and the website's are not (13.6 px). Godot rasterises it at a multiple of 1/64 of this
# layout size (TextServer's oversampling), so UNITS divides 64.
const UNITS := 16

static var _fonts := {}
static var _taps := {}
static var _boxes := {}
static var _svgs := {}
static var _insets := {}
static var _wood: Texture2D = null
static var _sf: FontFile = null

static func wood() -> Texture2D:
    if _wood == null:
        _wood = load("res://assets/wood_sheet.png")
    return _wood

static func _lookup(table: Array, x: float) -> float:
    if x <= table[0][0]:
        return table[0][1]
    for i in range(1, table.size()):
        if x <= table[i][0]:
            return remap(x, table[i - 1][0], table[i][0], table[i - 1][1], table[i][1])
    return table[-1][1]

static func emoji_width(px: float) -> float:
    return _lookup(EMOJI_WIDTH, px) if px <= 24 else px

static func font(family: int, weight: int, px: float) -> Font:
    var key := [family, weight, px]
    if _fonts.has(key):
        return _fonts[key]
    var out: Font
    if family == SANS and _sf == null and FileAccess.file_exists(SF_PATH):
        _sf = FontFile.new()
        _sf.load_dynamic_font(SF_PATH)
        _sf.hinting = TextServer.HINTING_NONE
        _sf.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_ONE_QUARTER
    if family == SANS and _sf != null:
        var v := FontVariation.new()
        var ts := TextServerManager.get_primary_interface()
        v.base_font = _sf
        v.variation_opentype = {ts.name_to_tag("wght"): weight, ts.name_to_tag("opsz"): px}
        v.spacing_glyph = roundi(_lookup(SF_TRACKING, px) * px * UNITS / 1000.0)
        out = v
    elif family == SYMBOL:
        var bold := FontVariation.new()
        bold.base_font = font(ARIAL, 400, px)
        bold.variation_embolden = 0.45
        out = bold
    else:
        var s := SystemFont.new()
        s.font_names = PackedStringArray(["Segoe UI", "Roboto", "Oxygen", "Ubuntu", "Cantarell", "Fira Sans", "Droid Sans", "Helvetica Neue", "sans-serif"]
            if family == SANS else ["Georgia", "Gelasio", "DejaVu Serif", "serif"] if family == GEORGIA else ["Arial", "Liberation Sans", "sans-serif"])
        s.font_weight = weight
        s.hinting = TextServer.HINTING_NONE
        s.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_ONE_QUARTER
        out = s
    _fonts[key] = out
    return out

# A browser's line box: the ascent and the descent, each to a whole px. Godot gives them
# to a whole unit of the size asked for, so they are read at a large size.
static func ascent(f: Font, px: float) -> int:
    return roundi(f.get_ascent(2000) * px / 2000.0)

static func line_height(f: Font, px: float) -> int:
    return ascent(f, px) + roundi(f.get_descent(2000) * px / 2000.0)

static func text_width(s: String, f: Font, px: float) -> float:
    if s == "":
        return 0.0
    return f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, roundi(px * UNITS)).x / UNITS

# The draws that make one blurred layer: [offset, alpha] each. A CSS blur of b px is a
# Gaussian of sigma b / 2. The layers of alpha multiply, so each tap's alpha is chosen to
# make half coverage come out right, which is what thin strokes have.
static func taps(layer: Array) -> Array:
    if _taps.has(layer):
        return _taps[layer]
    var sigma: float = layer[2] / 2.0
    var r := ceili(sigma * 2.5)
    var list := []
    var sum := 0.0
    for y in range(-r, r + 1):
        for x in range(-r, r + 1):
            var w := exp(-(x * x + y * y) / (2.0 * sigma * sigma))
            if w > 0.02:
                list.append([Vector2(x + layer[0], y + layer[1]), w])
                sum += w
    var solid := 1.0 - pow(1.0 - layer[3] * 0.5, 2.0)
    for t in list:
        t[1] = 1.0 - pow(1.0 - solid, t[1] / sum)
    _taps[layer] = list
    return list

static func _erf(x: float) -> float:
    var t := 1.0 / (1.0 + 0.3275911 * absf(x))
    var y := 1.0 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * exp(-x * x)
    return signf(x) * y

# How much of a blurred edge has come in, `d` px inside it.
static func _edge(d: float, sigma: float) -> float:
    return 0.5 * (1.0 + _erf(d / (sigma * sqrt(2.0))))

# A black box shadow of `blur` px as a nine-patch, drawn `margin` px past the box.
static func box_shadow(blur: float, alpha: float) -> StyleBoxTexture:
    var key := [blur, alpha]
    if _boxes.has(key):
        return _boxes[key]
    var sigma := blur / 2.0
    var m := ceili(sigma * 3.0)
    var n := m * 4 + 1
    var img := Image.create(n, n, false, Image.FORMAT_RGBA8)
    for y in range(n):
        for x in range(n):
            var ax := _edge(minf(x, n - 1 - x) + 0.5 - m, sigma)
            var ay := _edge(minf(y, n - 1 - y) + 0.5 - m, sigma)
            img.set_pixel(x, y, Color(0, 0, 0, alpha * ax * ay))
    var sb := StyleBoxTexture.new()
    sb.texture = ImageTexture.create_from_image(img)
    sb.set_texture_margin_all(m * 2)
    sb.set_expand_margin_all(m)
    _boxes[key] = sb
    return sb

# --shadow-input-inset over a box of `size`: black from the top left, white from the bottom right.
static func input_inset(size: Vector2i) -> ImageTexture:
    if _insets.has(size):
        return _insets[size]
    var img := Image.create(size.x, size.y, false, Image.FORMAT_RGBA8)
    for y in range(size.y):
        for x in range(size.x):
            var b := _hole(x, y, size, 2, 2, 2.0) * 0.4
            var w := _hole(x, y, size, -1, -1, 1.0) * 0.2
            var a := b + w * (1.0 - b)
            var v := 0.0 if a <= 0.0 else w * (1.0 - b) / a
            img.set_pixel(x, y, Color(v, v, v, a))
    var t := ImageTexture.create_from_image(img)
    _insets[size] = t
    return t

static func _hole(x: int, y: int, size: Vector2i, dx: int, dy: int, sigma: float) -> float:
    var px := x + 0.5 - dx
    var py := y + 0.5 - dy
    var inx := _edge(px, sigma) + _edge(size.x - px, sigma) - 1.0
    var iny := _edge(py, sigma) + _edge(size.y - py, sigma) - 1.0
    return 1.0 - inx * iny

# A picture that is sharp at each size of the window.
static func svg(body: String, view: Vector2, size: Vector2) -> Texture2D:
    var key := [body, size]
    if not _svgs.has(key):
        _svgs[key] = DPITexture.create_from_string('<svg xmlns="http://www.w3.org/2000/svg" width="%f" height="%f" viewBox="0 0 %f %f" fill="none">%s</svg>'
            % [size.x, size.y, view.x, view.y, body])
    return _svgs[key]

# The part of the wood sheet that a plank of `size` shows, from its seed. The website
# tiles its sheet, and a wide plank there shows the join; this part stays inside the
# sheet. A plank larger than the sheet stretches a part of its own shape.
static func wood_part(seed_: float, size: Vector2) -> Rect2:
    var sheet := wood().get_size()
    var part := size / maxf(1.0, maxf(size.x / sheet.x, size.y / sheet.y))
    var at := Vector2(fposmod(seed_, 1.0), fposmod(seed_ * 1000.0 / 1080.0, 1.0)) * (sheet - part)
    return Rect2(at.floor(), part)

static func seed_from(s: String) -> float:
    return 0.5 if s.length() < 2 else (s.unicode_at(0) + s.unicode_at(1)) / 200.0

static func flip_from(s: String) -> bool:
    return s.length() >= 4 and s.unicode_at(3) % 2 != 0
