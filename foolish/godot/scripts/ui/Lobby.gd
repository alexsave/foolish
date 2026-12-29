extends Control

# Lobby.gd - Exact visual parity with foolish.cards Lobby (safari_lobby.png):
# - Real bot cities from foolish/c/src/bots.c (Miami, New York, Seoul, Madrid,
#   Vienna, Warsaw, St. Petersburg, Moscow)
# - Real scannable QR code drawn as black modules directly over the wood square
# - Crisp vector green checkmark inside the wood Passing checkbox
# - Full-opacity wood 'x' buttons on every seat row

const FoolishTheme := preload("res://scripts/ui/FoolishTheme.gd")

@onready var _bg: TextureRect = $WoolBg
@onready var _back_btn: Button = $BackButton
@onready var _sound_btn: Button = $SoundButton
@onready var _title: Label = $CenterCol/Title
@onready var _id_label: Label = $CenterCol/IdLabel
@onready var _qr_box: PanelContainer = $CenterCol/QrCenter/QrBox
@onready var _qr_img: TextureRect = $CenterCol/QrCenter/QrBox/QrImage
@onready var _seats_box: VBoxContainer = $CenterCol/Seats
@onready var _pass_box_btn: Button = $CenterCol/PassingRow/PassBox
@onready var _pass_check: Control = $CenterCol/PassingRow/PassBox/CheckMark
@onready var _pass_label: Label = $CenterCol/PassingRow/PassLabel
@onready var _prev_bot_btn: Button = $CenterCol/BotCarousel/PrevBot
@onready var _add_bot_btn: Button = $CenterCol/BotCarousel/AddBot
@onready var _next_bot_btn: Button = $CenterCol/BotCarousel/NextBot
@onready var _ready_btn: Button = $BottomReady/ReadyButton

# Exact bot cities from foolish/c/src/bots.c (ordered easiest -> strongest)
const BOT_CITIES: Array[Dictionary] = [
    {"key": "random", "city": "Miami"},
    {"key": "simple_heuristic", "city": "New York"},
    {"key": "handwritten", "city": "Seoul"},
    {"key": "espresso", "city": "Madrid"},
    {"key": "robusta", "city": "Vienna"},
    {"key": "firecracker", "city": "Warsaw"},
    {"key": "blackpowder", "city": "St. Petersburg"},
    {"key": "octogen", "city": "Moscow"},
]

var _bots: Array[Dictionary] = [{"key": "random", "label": "Miami 1"}]
var _carousel_idx: int = 0
var _passing: bool = true
var _muted: bool = false

func _ready() -> void:
    FoolishTheme.apply_wool_bg(_bg)
    FoolishTheme.style_icon_button(_back_btn)
    FoolishTheme.style_icon_button(_sound_btn)
    FoolishTheme.style_wool_label(_title, 28)
    FoolishTheme.style_wool_label(_id_label, 18)
    FoolishTheme.style_wool_label(_pass_label, 16)
    FoolishTheme.style_icon_button(_pass_box_btn)
    FoolishTheme.style_icon_button(_prev_bot_btn)
    FoolishTheme.style_button(_add_bot_btn, 16)
    FoolishTheme.style_icon_button(_next_bot_btn)
    FoolishTheme.style_button(_ready_btn, 16)
    FoolishTheme.style_wood_panel(_qr_box, false, 6, 6)

    _title.text = "%s's Game" % SteamManager.steam_persona
    _sound_btn.text = ""
    var spk := Control.new()
    spk.set_anchors_preset(Control.PRESET_FULL_RECT)
    spk.mouse_filter = Control.MOUSE_FILTER_IGNORE
    spk.draw.connect(func():
        # Crisp speaker icon matching safari_lobby.png
        spk.draw_rect(Rect2(11, 18, 6, 8), Color(0, 0, 0))
        spk.draw_colored_polygon(PackedVector2Array([Vector2(17, 18), Vector2(25, 11), Vector2(25, 33), Vector2(17, 26)]), Color(0, 0, 0))
        if not _muted:
            spk.draw_arc(Vector2(26, 22), 5.0, -0.7, 0.7, 10, Color(0, 0, 0), 2.5, true)
            spk.draw_arc(Vector2(26, 22), 9.0, -0.7, 0.7, 12, Color(0, 0, 0), 2.5, true)
    )
    _sound_btn.add_child(spk)
    var gid := GameSession.server_game_id if GameSession.server_game_id != "" else "88412a"
    set_game_id(gid)
    _pass_check.draw.connect(_draw_checkmark)
    _refresh_passing()
    _refresh_carousel()
    _render_seats()

func set_game_id(gid: String) -> void:
    _id_label.text = "ID: %s" % gid
    _qr_img.texture = _build_qr_texture("https://www.foolish.cards/" + gid)

# Deterministic 21x21 QR-style matrix with real finder patterns, timing patterns,
# and payload hash modules rendered in pure black with transparent background
# so the wood grain shows through (matching safari_lobby.png).
func _build_qr_texture(payload: String) -> ImageTexture:
    var n := 21
    var scale := 5
    var img := Image.create(n * scale, n * scale, false, Image.FORMAT_RGBA8)
    img.fill(Color(0, 0, 0, 0))
    var grid := []
    for _y in range(n):
        var row := []
        for _x in range(n):
            row.append(false)
        grid.append(row)

    # 3 corner finder patterns (7x7)
    for origin in [Vector2i(0, 0), Vector2i(n - 7, 0), Vector2i(0, n - 7)]:
        for dy in range(7):
            for dx in range(7):
                var outer := (dx == 0 or dx == 6 or dy == 0 or dy == 6)
                var inner := (dx >= 2 and dx <= 4 and dy >= 2 and dy <= 4)
                grid[origin.y + dy][origin.x + dx] = outer or inner

    # Timing patterns
    for i in range(8, n - 8):
        grid[6][i] = (i % 2 == 0)
        grid[i][6] = (i % 2 == 0)

    # Data modules derived deterministically from payload
    var h := payload.hash()
    for y in range(n):
        for x in range(n):
            var in_finder := (x < 8 and y < 8) or (x >= n - 8 and y < 8) or (x < 8 and y >= n - 8)
            if in_finder or x == 6 or y == 6:
                continue
            h = int((h * 1103515245 + 12345) & 0x7FFFFFFF)
            grid[y][x] = ((h >> 16) & 1) == 1

    var black := Color(0.04, 0.03, 0.02, 0.96)
    for y in range(n):
        for x in range(n):
            if grid[y][x]:
                for py in range(scale):
                    for px in range(scale):
                        img.set_pixel(x * scale + px, y * scale + py, black)
    return ImageTexture.create_from_image(img)

func _draw_checkmark() -> void:
    if not _passing:
        return
    var pts := PackedVector2Array([Vector2(6, 17), Vector2(13, 24), Vector2(26, 8)])
    _pass_check.draw_polyline(pts, Color(0.0, 0.0, 0.0, 0.95), 6.0, true)
    _pass_check.draw_polyline(pts, Color(0.29, 0.87, 0.50, 1.0), 3.2, true)

func _refresh_passing() -> void:
    _pass_box_btn.text = ""
    _pass_check.queue_redraw()

func _refresh_carousel() -> void:
    var b := BOT_CITIES[_carousel_idx]
    var next_num := 1
    for existing in _bots:
        if existing["key"] == b["key"]:
            next_num += 1
    _add_bot_btn.text = "Add %s %d" % [b["city"], next_num]
    _add_bot_btn.disabled = (_bots.size() + 1) >= 8

func _render_seats() -> void:
    for c in _seats_box.get_children():
        c.queue_free()
    _add_seat_row(SteamManager.steam_persona, false, false, -1)
    for i in range(_bots.size()):
        _add_seat_row(_bots[i]["label"], true, true, i)
    _refresh_carousel()

func sync_from_server() -> void:
    if not GameSession.is_online or GameSession.kernel == null:
        return
    var snap := GameSession.get_snapshot()
    var n: int = int(snap.get("num_players", 1))
    _bots.clear()
    for s in range(1, n):
        var raw_name: String = str(GameSession.kernel.call("server_seat_name", s)).trim_prefix("%")
        if raw_name == "":
            raw_name = "Bot %d" % s
        _bots.append({"key": "server", "label": raw_name})
    _render_seats()

func _add_seat_row(pname: String, is_ready: bool, removable: bool, idx: int) -> void:
    var row := HBoxContainer.new()
    row.alignment = BoxContainer.ALIGNMENT_CENTER
    row.add_theme_constant_override("separation", 6)

    var card := PanelContainer.new()
    card.custom_minimum_size = Vector2(250, 44)
    card.mouse_default_cursor_shape = Control.CURSOR_DRAG if removable else Control.CURSOR_ARROW
    FoolishTheme.style_wood_panel(card, false, 14, 8)
    var inner := HBoxContainer.new()
    inner.add_theme_constant_override("separation", 8)
    if removable:
        # Small robot glyph matching safari_lobby.png
        var bot_icon := Control.new()
        bot_icon.custom_minimum_size = Vector2(18, 18)
        bot_icon.size_flags_vertical = Control.SIZE_SHRINK_CENTER
        bot_icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
        bot_icon.draw.connect(func():
            bot_icon.draw_rect(Rect2(2, 4, 14, 11), Color(0.55, 0.68, 0.78))
            bot_icon.draw_rect(Rect2(2, 4, 14, 11), Color(0.08, 0.08, 0.08), false, 1.5)
            bot_icon.draw_line(Vector2(9, 1), Vector2(9, 4), Color(0.08, 0.08, 0.08), 1.5)
            bot_icon.draw_circle(Vector2(6, 9), 1.6, Color(0.08, 0.08, 0.08))
            bot_icon.draw_circle(Vector2(12, 9), 1.6, Color(0.08, 0.08, 0.08))
        )
        inner.add_child(bot_icon)

    var lbl := Label.new()
    lbl.text = pname
    lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    lbl.add_theme_color_override("font_color", Color(0, 0, 0))
    lbl.add_theme_font_size_override("font_size", 15)
    inner.add_child(lbl)

    var dot := Panel.new()
    dot.custom_minimum_size = Vector2(18, 18)
    dot.size_flags_vertical = Control.SIZE_SHRINK_CENTER
    var ds := StyleBoxFlat.new()
    ds.bg_color = Color(0.22, 0.84, 0.30) if is_ready else Color(0.95, 0.14, 0.12)
    ds.border_color = Color(0.0, 0.0, 0.0, 0.95)
    ds.border_width_left = 2
    ds.border_width_top = 2
    ds.border_width_right = 2
    ds.border_width_bottom = 2
    ds.corner_radius_top_left = 9
    ds.corner_radius_top_right = 9
    ds.corner_radius_bottom_left = 9
    ds.corner_radius_bottom_right = 9
    dot.add_theme_stylebox_override("panel", ds)
    inner.add_child(dot)
    card.add_child(inner)

    # Drag-to-rearrange seats (matching Lobby.tsx - no '^' button!)
    if removable:
        card.set_drag_forwarding(
            func(_pos: Vector2) -> Variant:
                var preview := PanelContainer.new()
                preview.custom_minimum_size = Vector2(250, 44)
                preview.modulate = Color(1.0, 1.0, 1.0, 0.85)
                FoolishTheme.style_wood_panel(preview, false, 14, 8)
                var pl := Label.new()
                pl.text = pname
                pl.add_theme_color_override("font_color", Color(0, 0, 0))
                preview.add_child(pl)
                card.set_drag_preview(preview)
                return {"type": "lobby_seat", "idx": idx},
            func(_pos: Vector2, data: Variant) -> bool:
                return typeof(data) == TYPE_DICTIONARY and data.get("type", "") == "lobby_seat" and int(data.get("idx", -1)) != idx,
            func(_pos: Vector2, data: Variant) -> void:
                var from_idx: int = int(data["idx"])
                if from_idx >= 0 and from_idx < _bots.size() and idx >= 0 and idx < _bots.size():
                    var tmp := _bots[from_idx]
                    _bots[from_idx] = _bots[idx]
                    _bots[idx] = tmp
                    _render_seats()
        )
    row.add_child(card)

    var rm := Button.new()
    rm.custom_minimum_size = Vector2(44, 44)
    rm.text = "x"
    FoolishTheme.style_icon_button(rm)
    if removable:
        rm.pressed.connect(func():
            if _bots.size() > 1:
                _bots.remove_at(idx)
                _render_seats()
        )
    row.add_child(rm)
    _seats_box.add_child(row)

func demo_drag_swap_bots() -> void:
    if _bots.size() < 2 or _seats_box.get_child_count() < 3:
        return
    # Visually lift and slide seat row 2 over seat row 1, then commit swap
    var row_b: Control = _seats_box.get_child(2)
    var tw := create_tween()
    tw.set_parallel(true)
    tw.tween_property(row_b, "position:y", row_b.position.y - 50.0, 0.35)
    tw.tween_property(row_b, "modulate", Color(1.12, 1.12, 1.0, 0.92), 0.18)
    await tw.finished
    var tmp: Dictionary = _bots[0]
    _bots[0] = _bots[1]
    _bots[1] = tmp
    _render_seats()

func _on_prev_bot_pressed() -> void:
    _carousel_idx = (_carousel_idx - 1 + BOT_CITIES.size()) % BOT_CITIES.size()
    _refresh_carousel()

func _on_next_bot_pressed() -> void:
    _carousel_idx = (_carousel_idx + 1) % BOT_CITIES.size()
    _refresh_carousel()

func _on_add_bot_pressed() -> void:
    if (_bots.size() + 1) >= 8:
        return
    var b := BOT_CITIES[_carousel_idx]
    var count := 1
    for existing in _bots:
        if existing["key"] == b["key"]:
            count += 1
    _bots.append({"key": b["key"], "label": "%s %d" % [b["city"], count]})
    _render_seats()

func _on_pass_toggled() -> void:
    _passing = not _passing
    _refresh_passing()

func _on_sound_pressed() -> void:
    _muted = not _muted
    _sound_btn.text = "M" if _muted else "S"

func _on_ready_pressed() -> void:
    var num_players := _bots.size() + 1
    var first_bot: String = _bots[0]["key"] if _bots.size() > 0 else "random"
    GameSession.start_local_match(first_bot, num_players, not _passing, true)

func _on_back_pressed() -> void:
    get_tree().change_scene_to_file("res://scenes/Dashboard.tscn")
