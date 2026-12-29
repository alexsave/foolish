extends RefCounted
class_name FoolishTheme

# FoolishTheme.gd - Exact visual parity with foolish.cards.
# White text on wool always carries a hard black outline + shadow (--text-shadow-label).

const FERN_SHADER := preload("res://shaders/fern_text.gdshader")
const VIGNETTE_SHADER := preload("res://shaders/wool_vignette.gdshader")

static var _wool_tex: Texture2D = null
static var _wood_sheet: Image = null
static var _fern_tex: Texture2D = null
static var _crop_seq: int = 1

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
        _wool_tex = load_texture_safe("res://assets/wool_bg.png")
    return _wool_tex

static func _get_wood_sheet() -> Image:
    if _wood_sheet == null:
        var tex := load_texture_safe("res://assets/wood_sheet.png")
        if tex != null:
            _wood_sheet = tex.get_image()
            if _wood_sheet != null and _wood_sheet.is_compressed():
                _wood_sheet.decompress()
    return _wood_sheet

# Crops a unique 1:1 unstretched region out of wood_sheet.png and draws a crisp
# 3px #5D3A1A wood border around it (matching TexturedSurface.tsx).
static func _make_cropped_wood_tex(w: int, h: int, seed_val: int) -> ImageTexture:
    var sheet := _get_wood_sheet()
    var sw := sheet.get_width()
    var sh := sheet.get_height()
    var cw := clampi(w, 32, sw)
    var ch := clampi(h, 28, sh)
    var h1 := int(((seed_val * 2654435761) ^ 0x5A17) & 0x7FFFFFFF)
    var h2 := int(((seed_val * 2246822519) ^ 0x9E37) & 0x7FFFFFFF)
    var ox := h1 % maxi(1, sw - cw + 1)
    var oy := h2 % maxi(1, sh - ch + 1)
    var crop := Image.create(cw, ch, false, Image.FORMAT_RGB8)
    crop.blit_rect(sheet, Rect2i(ox, oy, cw, ch), Vector2i(0, 0))
    var border := Color(0.365, 0.227, 0.102) # #5D3A1A
    for x in range(cw):
        for t in range(3):
            crop.set_pixel(x, t, border)
            crop.set_pixel(x, ch - 1 - t, border)
    for y in range(ch):
        for t in range(3):
            crop.set_pixel(t, y, border)
            crop.set_pixel(cw - 1 - t, y, border)
    return ImageTexture.create_from_image(crop)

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

static func create_wood_box(hover: bool = false, dark: bool = false, w: int = 240, h: int = 44, seed_val: int = 0) -> StyleBoxTexture:
    var s := seed_val
    if s == 0:
        _crop_seq += 1
        s = _crop_seq
    var sb := StyleBoxTexture.new()
    sb.texture = _make_cropped_wood_tex(w, h, s)
    if dark:
        sb.modulate_color = Color(0.68, 0.62, 0.58, 1.0)
    elif hover:
        sb.modulate_color = Color(0.96, 0.90, 0.86, 1.0)
    else:
        sb.modulate_color = Color(0.84, 0.78, 0.74, 1.0)
    sb.content_margin_left = 14
    sb.content_margin_right = 14
    sb.content_margin_top = 8
    sb.content_margin_bottom = 8
    return sb

static func _apply_button_wood(btn: BaseButton, s: int) -> void:
    var bw := maxi(int(btn.size.x), int(btn.custom_minimum_size.x))
    var bh := maxi(int(btn.size.y), int(btn.custom_minimum_size.y))
    if bw < 32:
        bw = 160
    if bh < 28:
        bh = 42
    var normal := create_wood_box(false, false, bw, bh, s)
    var hover := create_wood_box(true, false, bw, bh, s)
    btn.add_theme_stylebox_override("normal", normal)
    btn.add_theme_stylebox_override("hover", hover)
    btn.add_theme_stylebox_override("pressed", normal)
    btn.add_theme_stylebox_override("disabled", normal)
    btn.add_theme_stylebox_override("focus", hover)

static func style_button(btn: BaseButton, font_size: int = 15) -> void:
    _crop_seq += 1
    var s := _crop_seq
    _apply_button_wood(btn, s)
    btn.resized.connect(func(): _apply_button_wood(btn, s))
    btn.call_deferred("emit_signal", "resized")
    btn.add_theme_color_override("font_color", Color(0.0, 0.0, 0.0))
    btn.add_theme_color_override("font_hover_color", Color(0.0, 0.0, 0.0))
    btn.add_theme_color_override("font_pressed_color", Color(0.0, 0.0, 0.0))
    btn.add_theme_color_override("font_disabled_color", Color(0.0, 0.0, 0.0, 0.6))
    btn.add_theme_constant_override("outline_size", 0)
    btn.add_theme_font_size_override("font_size", font_size)
    var sys := SystemFont.new()
    sys.font_names = PackedStringArray(["Helvetica Neue", "Arial", "sans-serif"])
    sys.font_weight = 700
    btn.add_theme_font_override("font", sys)

static func style_wood_panel(panel: Control, dark: bool = false, margin_h: int = 14, margin_v: int = 8) -> void:
    _crop_seq += 1
    var s := _crop_seq
    var apply := func():
        var pw := maxi(int(panel.size.x), int(panel.custom_minimum_size.x))
        var ph := maxi(int(panel.size.y), int(panel.custom_minimum_size.y))
        if pw < 32:
            pw = 240
        if ph < 28:
            ph = 44
        var sb := create_wood_box(false, dark, pw, ph, s)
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
    var sys := SystemFont.new()
    sys.font_names = PackedStringArray(["Helvetica Neue", "Arial", "sans-serif"])
    sys.font_weight = 700
    btn.add_theme_font_override("font", sys)

static func style_brand_title(lbl: Label) -> void:
    lbl.add_theme_font_size_override("font_size", 76)
    lbl.add_theme_color_override("font_color", Color(1.0, 1.0, 1.0))
    lbl.add_theme_color_override("font_outline_color", Color(0.431, 0.063, 0.063)) # #6e1010
    lbl.add_theme_constant_override("outline_size", 4)
    var sys := SystemFont.new()
    sys.font_names = PackedStringArray(["Helvetica Neue", "Arial Black", "Impact", "Arial"])
    sys.font_weight = 900
    lbl.add_theme_font_override("font", sys)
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
    var sys := SystemFont.new()
    sys.font_names = PackedStringArray(["Helvetica Neue", "Arial", "sans-serif"])
    sys.font_weight = 700
    lbl.add_theme_font_override("font", sys)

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
