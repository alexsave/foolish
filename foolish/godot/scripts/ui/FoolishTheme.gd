extends RefCounted
class_name FoolishTheme

# FoolishTheme.gd - Exact visual parity with foolish.cards.
# White text on wool always carries a hard black outline + shadow (--text-shadow-label).

const FERN_SHADER := preload("res://shaders/fern_text.gdshader")
const VIGNETTE_SHADER := preload("res://shaders/wool_vignette.gdshader")

static var _wool_tex: Texture2D = null
static var _wood_sheet: Image = null
static var _fern_tex: Texture2D = null
static var _ui_font_bold: SystemFont = null
static var _ui_font_black: SystemFont = null
static var _crop_seq: int = 1

static func _get_ui_font_bold() -> SystemFont:
    if _ui_font_bold == null:
        _ui_font_bold = SystemFont.new()
        _ui_font_bold.font_names = PackedStringArray(["SF Pro Text", "SF Pro Display", ".AppleSystemUIFont", "Segoe UI", "Roboto", "Helvetica Neue", "Arial", "sans-serif"])
        _ui_font_bold.font_weight = 700
    return _ui_font_bold

static func _get_ui_font_black() -> SystemFont:
    if _ui_font_black == null:
        _ui_font_black = SystemFont.new()
        _ui_font_black.font_names = PackedStringArray(["SF Pro Display", ".AppleSystemUIFont", "Helvetica Neue", "Arial Black", "Impact", "sans-serif"])
        _ui_font_black.font_weight = 900
    return _ui_font_black

static func load_texture_safe(res_path: String) -> Texture2D:
    var res := load(res_path) as Texture2D
    if res != null:
        return res
    var img := Image.load_from_file(ProjectSettings.globalize_path(res_path))
    if img != null and not img.is_empty():
        return ImageTexture.create_from_image(img)
    return null

static func get_wool_tex() -> Texture2D:
    if _wool_tex == null:
        _wool_tex = load_texture_safe("res://assets/wool_weave.png")
        if _wool_tex == null:
            _wool_tex = load_texture_safe("res://assets/wool_bg.png")
    return _wool_tex

static func _get_wood_sheet() -> Image:
    if _wood_sheet == null:
        var tex := load_texture_safe("res://assets/wood_sheet.png")
        if tex != null:
            var raw := tex.get_image()
            if raw != null:
                if raw.is_compressed():
                    raw.decompress()
                raw.convert(Image.FORMAT_RGBA8)
                _wood_sheet = raw
    return _wood_sheet

# Crops a unique 1:1 unstretched region out of wood_sheet.png with:
# - Configurable border_px (2px for --border-wood, 3px for --border-wood-thick)
# - Exact 1px top white highlight & 1px bottom dark shade (--shadow-wood-inset)
# - Soft 0 2px 4px rgba(0,0,0,0.42) drop shadow baked into RGBA8 padding
static func _make_cropped_wood_tex(w: int, h: int, seed_val: int, border_px: int = 2) -> ImageTexture:
    var sheet := _get_wood_sheet()
    var sw := sheet.get_width()
    var sh := sheet.get_height()
    var cw := clampi(w, 32, sw)
    var ch := clampi(h, 28, sh)
    var bpx := clampi(border_px, 1, 4)
    var h1 := int(((seed_val * 2654435761) ^ 0x5A17) & 0x7FFFFFFF)
    var h2 := int(((seed_val * 2246822519) ^ 0x9E37) & 0x7FFFFFFF)
    var ox := h1 % maxi(1, sw - cw + 1)
    var oy := h2 % maxi(1, sh - ch + 1)

    const PAD_L := 3
    const PAD_R := 3
    const PAD_T := 1
    const PAD_B := 5
    var tw := cw + PAD_L + PAD_R
    var th := ch + PAD_T + PAD_B
    var out := Image.create(tw, th, false, Image.FORMAT_RGBA8)
    out.fill(Color(0.0, 0.0, 0.0, 0.0))

    # Fast soft drop shadow strips around the plank (0 2px 4px rgba(0,0,0,0.42))
    out.fill_rect(Rect2i(PAD_L, PAD_T + ch, cw, 2), Color(0.0, 0.0, 0.0, 0.36))
    out.fill_rect(Rect2i(PAD_L, PAD_T + ch + 2, cw, 1), Color(0.0, 0.0, 0.0, 0.22))
    out.fill_rect(Rect2i(PAD_L + 1, PAD_T + ch + 3, maxi(1, cw - 2), 1), Color(0.0, 0.0, 0.0, 0.11))
    out.fill_rect(Rect2i(PAD_L - 1, PAD_T + 2, 1, ch), Color(0.0, 0.0, 0.0, 0.16))
    out.fill_rect(Rect2i(PAD_L + cw, PAD_T + 2, 1, ch), Color(0.0, 0.0, 0.0, 0.16))

    # Native C++ 1:1 unstretched blit of wood grain
    out.blit_rect(sheet, Rect2i(ox, oy, cw, ch), Vector2i(PAD_L, PAD_T))

    # Crisp border_px #5D3A1A rim
    var border := Color(0.365, 0.227, 0.102, 1.0)
    out.fill_rect(Rect2i(PAD_L, PAD_T, cw, bpx), border)
    out.fill_rect(Rect2i(PAD_L, PAD_T + ch - bpx, cw, bpx), border)
    out.fill_rect(Rect2i(PAD_L, PAD_T, bpx, ch), border)
    out.fill_rect(Rect2i(PAD_L + cw - bpx, PAD_T, bpx, ch), border)

    # Exact --shadow-wood-inset bevel: 1px white top highlight + 1px dark bottom shade
    var inner_w := maxi(1, cw - bpx * 2)
    for x in range(inner_w):
        var px := PAD_L + bpx + x
        var top_c := out.get_pixel(px, PAD_T + bpx)
        out.set_pixel(px, PAD_T + bpx, top_c.lerp(Color(1.0, 1.0, 1.0, 1.0), 0.22))
        var bot_c := out.get_pixel(px, PAD_T + ch - bpx - 1)
        out.set_pixel(px, PAD_T + ch - bpx - 1, Color(bot_c.r * 0.66, bot_c.g * 0.66, bot_c.b * 0.66, 1.0))

    return ImageTexture.create_from_image(out)

static func get_fern_tex() -> Texture2D:
    if _fern_tex == null:
        _fern_tex = load_texture_safe("res://assets/fern_title.png")
    return _fern_tex

static func apply_wool_bg(tex_rect: TextureRect) -> void:
    tex_rect.texture = get_wool_tex()
    tex_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
    tex_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
    tex_rect.modulate = Color(1.0, 1.0, 1.0, 1.0)
    var mat := ShaderMaterial.new()
    mat.shader = VIGNETTE_SHADER
    tex_rect.material = mat

static func create_wood_box(hover: bool = false, dark: bool = false, w: int = 240, h: int = 44, seed_val: int = 0, border_px: int = 2) -> StyleBoxTexture:
    var s := seed_val
    if s == 0:
        _crop_seq += 1
        s = _crop_seq
    var sb := StyleBoxTexture.new()
    sb.texture = _make_cropped_wood_tex(w, h, s, border_px)
    sb.expand_margin_left = 3
    sb.expand_margin_right = 3
    sb.expand_margin_top = 1
    sb.expand_margin_bottom = 5
    if dark:
        sb.modulate_color = Color(0.74, 0.70, 0.66, 1.0)
    elif hover:
        sb.modulate_color = Color(1.10, 1.10, 1.10, 1.0)
    else:
        sb.modulate_color = Color(1.0, 1.0, 1.0, 1.0)
    sb.content_margin_left = 14
    sb.content_margin_right = 14
    sb.content_margin_top = 8
    sb.content_margin_bottom = 8
    return sb

static func _apply_button_wood(btn: BaseButton, s: int, border_px: int = 2) -> void:
    var bw := maxi(int(btn.size.x), int(btn.custom_minimum_size.x))
    var bh := maxi(int(btn.size.y), int(btn.custom_minimum_size.y))
    if bw < 32:
        bw = 160
    if bh < 28:
        bh = 42
    var cur_sz := Vector2i(bw, bh)
    if btn.get_meta(&"_wood_sz", Vector2i.ZERO) == cur_sz:
        return
    btn.set_meta(&"_wood_sz", cur_sz)
    var normal := create_wood_box(false, false, bw, bh, s, border_px)
    var hover := create_wood_box(true, false, bw, bh, s, border_px)
    btn.add_theme_stylebox_override("normal", normal)
    btn.add_theme_stylebox_override("hover", hover)
    btn.add_theme_stylebox_override("pressed", normal)
    btn.add_theme_stylebox_override("disabled", normal)
    btn.add_theme_stylebox_override("focus", hover)

static func style_button(btn: BaseButton, font_size: int = 15, border_px: int = 2) -> void:
    _crop_seq += 1
    var s := _crop_seq
    _apply_button_wood(btn, s, border_px)
    btn.resized.connect(func(): _apply_button_wood(btn, s, border_px))
    btn.call_deferred("emit_signal", "resized")
    btn.add_theme_color_override("font_color", Color(0.0, 0.0, 0.0))
    btn.add_theme_color_override("font_hover_color", Color(0.0, 0.0, 0.0))
    btn.add_theme_color_override("font_pressed_color", Color(0.0, 0.0, 0.0))
    btn.add_theme_color_override("font_disabled_color", Color(0.0, 0.0, 0.0, 0.6))
    btn.add_theme_constant_override("outline_size", 0)
    btn.add_theme_font_size_override("font_size", font_size)
    btn.add_theme_font_override("font", _get_ui_font_bold())

static func style_wood_panel(panel: Control, dark: bool = false, margin_h: int = 14, margin_v: int = 8, border_px: int = 2) -> void:
    _crop_seq += 1
    var s := _crop_seq
    var apply := func():
        var pw := maxi(int(panel.size.x), int(panel.custom_minimum_size.x))
        var ph := maxi(int(panel.size.y), int(panel.custom_minimum_size.y))
        if pw < 32:
            pw = 240
        if ph < 28:
            ph = 44
        var cur_sz := Vector2i(pw, ph)
        if panel.get_meta(&"_wood_sz", Vector2i.ZERO) == cur_sz:
            return
        panel.set_meta(&"_wood_sz", cur_sz)
        var sb := create_wood_box(false, dark, pw, ph, s, border_px)
        sb.content_margin_left = margin_h
        sb.content_margin_right = margin_h
        sb.content_margin_top = margin_v
        sb.content_margin_bottom = margin_v
        panel.add_theme_stylebox_override("panel", sb)
    apply.call()
    panel.resized.connect(apply)
    panel.call_deferred("emit_signal", "resized")

static func style_wood_input(edit: LineEdit) -> void:
    var box := create_wood_box(false, true)
    edit.add_theme_stylebox_override("normal", box)
    edit.add_theme_stylebox_override("focus", create_wood_box(false, false))
    edit.add_theme_color_override("font_color", Color(1.0, 1.0, 1.0))
    edit.add_theme_color_override("font_placeholder_color", Color(0.88, 0.85, 0.80, 0.9))
    edit.add_theme_font_size_override("font_size", 15)

static func style_white_input(edit: LineEdit) -> void:
    var st := StyleBoxFlat.new()
    st.bg_color = Color(1.0, 1.0, 1.0)
    st.border_color = Color(0.365, 0.227, 0.102)
    st.border_width_left = 2
    st.border_width_top = 2
    st.border_width_right = 2
    st.border_width_bottom = 2
    st.content_margin_left = 10
    st.content_margin_right = 10
    st.content_margin_top = 6
    st.content_margin_bottom = 6
    edit.add_theme_stylebox_override("normal", st)
    edit.add_theme_stylebox_override("focus", st)
    edit.add_theme_color_override("font_color", Color(0.0, 0.0, 0.0))
    edit.add_theme_color_override("font_placeholder_color", Color(0.45, 0.45, 0.45))
    edit.add_theme_font_size_override("font_size", 15)

static func style_icon_button(btn: BaseButton) -> void:
    _crop_seq += 1
    var s := _crop_seq
    var apply := func():
        var bw := maxi(int(btn.size.x), int(btn.custom_minimum_size.x))
        var bh := maxi(int(btn.size.y), int(btn.custom_minimum_size.y))
        if bw < 28:
            bw = 44
        if bh < 28:
            bh = 44
        var cur_sz := Vector2i(bw, bh)
        if btn.get_meta(&"_wood_sz", Vector2i.ZERO) == cur_sz:
            return
        btn.set_meta(&"_wood_sz", cur_sz)
        var normal := create_wood_box(false, false, bw, bh, s)
        normal.content_margin_left = 0
        normal.content_margin_right = 0
        normal.content_margin_top = 0
        normal.content_margin_bottom = 0
        var hover := create_wood_box(true, false, bw, bh, s)
        hover.content_margin_left = 0
        hover.content_margin_right = 0
        hover.content_margin_top = 0
        hover.content_margin_bottom = 0
        btn.add_theme_stylebox_override("normal", normal)
        btn.add_theme_stylebox_override("hover", hover)
        btn.add_theme_stylebox_override("pressed", normal)
        btn.add_theme_stylebox_override("disabled", normal)
        btn.add_theme_stylebox_override("focus", hover)
    apply.call()
    btn.resized.connect(apply)
    btn.call_deferred("emit_signal", "resized")
    btn.add_theme_color_override("font_color", Color(0.0, 0.0, 0.0))
    btn.add_theme_color_override("font_hover_color", Color(0.0, 0.0, 0.0))
    btn.add_theme_color_override("font_pressed_color", Color(0.0, 0.0, 0.0))
    btn.add_theme_color_override("font_disabled_color", Color(0.0, 0.0, 0.0, 0.6))
    btn.add_theme_constant_override("outline_size", 0)
    btn.add_theme_font_size_override("font_size", 22)
    btn.add_theme_font_override("font", _get_ui_font_bold())

static func style_brand_title(lbl: Label) -> void:
    lbl.add_theme_font_size_override("font_size", 76)
    lbl.add_theme_color_override("font_color", Color(1.0, 1.0, 1.0))
    lbl.add_theme_color_override("font_outline_color", Color(0.431, 0.063, 0.063)) # #6e1010
    lbl.add_theme_constant_override("outline_size", 4)
    lbl.add_theme_font_override("font", _get_ui_font_black())
    var mat := ShaderMaterial.new()
    mat.shader = FERN_SHADER
    mat.set_shader_parameter("fern_tex", get_fern_tex())
    lbl.material = mat
    var sync_size := func():
        if lbl.size.x > 1.0 and lbl.size.y > 1.0:
            mat.set_shader_parameter("label_size", lbl.size)
    lbl.resized.connect(sync_size)
    lbl.call_deferred("emit_signal", "resized")
    lbl.add_theme_color_override("font_color", Color(1.0, 1.0, 1.0))
    lbl.add_theme_color_override("font_outline_color", Color(0.431, 0.063, 0.063))
    lbl.add_theme_constant_override("outline_size", 4)

static func style_wool_label(lbl: Label, font_size: int = 24) -> void:
    lbl.add_theme_font_size_override("font_size", font_size)
    lbl.add_theme_color_override("font_color", Color(1.0, 1.0, 1.0))
    # Soft shadow matching --text-shadow-label (variables.css:66)
    lbl.add_theme_color_override("font_outline_color", Color(0.0, 0.0, 0.0, 0.72))
    lbl.add_theme_constant_override("outline_size", 2)
    lbl.add_theme_color_override("font_shadow_color", Color(0.0, 0.0, 0.0, 0.85))
    lbl.add_theme_constant_override("shadow_offset_x", 0)
    lbl.add_theme_constant_override("shadow_offset_y", 1)
    lbl.add_theme_constant_override("shadow_outline_size", 3)
    lbl.add_theme_font_override("font", _get_ui_font_bold())

static func create_dark_modal_style() -> StyleBoxFlat:
    var s := StyleBoxFlat.new()
    s.bg_color = Color(0.11, 0.07, 0.04, 0.90)
    s.border_color = Color(0.365, 0.227, 0.102)
    s.border_width_left = 3
    s.border_width_top = 3
    s.border_width_right = 3
    s.border_width_bottom = 3
    s.corner_radius_top_left = 8
    s.corner_radius_top_right = 8
    s.corner_radius_bottom_left = 8
    s.corner_radius_bottom_right = 8
    s.content_margin_left = 24
    s.content_margin_right = 24
    s.content_margin_top = 20
    s.content_margin_bottom = 20
    s.shadow_color = Color(0.0, 0.0, 0.0, 0.65)
    s.shadow_size = 16
    return s

static func create_wood_panel_style() -> StyleBoxFlat:
    return create_dark_modal_style()
