extends Control

# TableScene.gd - Matches foolish.cards GameBoard.tsx layout:
# - Top-left: '<' Back button + DeckAndFlipped (vertical flipped trump peeking below deck)
# - Top-right: Sound button + DiscardPile (stacked back with count when > 0)
# - Top-center: Game title + floating PlayerRing seats on wool (role pill, shadowed name,
#   fanned overlapping mini Khokhloma card backs - no wood boxes around seats)
# - Center: TableBattles with drag-and-drop and 500ms card flights
# - Bottom: Compact wood ActionButtons (shown only when valid) + crisp horizontal hand

const FoolishTheme := preload("res://scripts/ui/FoolishTheme.gd")
const CARD_SCENE := preload("res://scenes/CardNode.tscn")
const SUIT_GLYPHS := ["\u2660", "\u2665", "\u2663", "\u2666"]

# Exact SVGs copied verbatim from foolish/src/components/RoleMark.tsx
const SVG_SWORD_WHITE := '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 24 24" fill="none"><g transform="rotate(45 12 12)"><path d="M12 1.2 L13.6 5.5 L13.6 14.3 L18 14.3 L18 16.6 L13.1 16.6 L13.1 19.6 L10.9 19.6 L10.9 16.6 L6 16.6 L6 14.3 L10.4 14.3 L10.4 5.5 Z" fill="#FFFFFF" stroke="#101014" stroke-width="1.6" stroke-linejoin="round"/><circle cx="12" cy="20.6" r="2" fill="#FFFFFF" stroke="#101014" stroke-width="1.6"/></g></svg>'
const SVG_SWORD_LEAD := '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 24 24" fill="none"><g transform="rotate(45 12 12)"><path d="M12 1.2 L13.6 5.5 L13.6 14.3 L18 14.3 L18 16.6 L13.1 16.6 L13.1 19.6 L10.9 19.6 L10.9 16.6 L6 16.6 L6 14.3 L10.4 14.3 L10.4 5.5 Z" fill="#DCBABA" stroke="#101014" stroke-width="1.6" stroke-linejoin="round"/><circle cx="12" cy="20.6" r="2" fill="#DCBABA" stroke="#101014" stroke-width="1.6"/></g></svg>'
const SVG_SHIELD := '<svg xmlns="http://www.w3.org/2000/svg" width="33" height="33" viewBox="0 0 24 24" fill="none"><path d="M12 1.5 Q15.5 5 21 5.5 Q21 15.5 12 22.5 Q3 15.5 3 5.5 Q8.5 5 12 1.5 Z" fill="#FFFFFF" stroke="#101014" stroke-width="1.6" stroke-linejoin="round"/></svg>'
const SVG_CHECK := '<svg xmlns="http://www.w3.org/2000/svg" width="26" height="26" viewBox="0 0 24 24" fill="none"><path d="M4 12.5 L9.5 18.5 L20 5" stroke="#101014" stroke-width="6.6" stroke-linecap="round" stroke-linejoin="round"/><path d="M4 12.5 L9.5 18.5 L20 5" stroke="#2E9E4F" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
# Exact SVGs copied verbatim from foolish/src/components/SoundButton.tsx
const SVG_SPEAKER_ON := '<svg xmlns="http://www.w3.org/2000/svg" width="26" height="26" viewBox="0 0 24 24"><path d="M3 9h4l5-4v14l-5-4H3z" fill="#000000"/><path d="M15 9.5a3.5 3.5 0 0 1 0 5" stroke="#000000" stroke-width="2.2" fill="none"/><path d="M17.5 6.5a7.5 7.5 0 0 1 0 11" stroke="#000000" stroke-width="2.2" fill="none"/></svg>'
const SVG_SPEAKER_OFF := '<svg xmlns="http://www.w3.org/2000/svg" width="26" height="26" viewBox="0 0 24 24"><path d="M3 9h4l5-4v14l-5-4H3z" fill="#000000"/><path d="M15.5 9.5l5 5m0-5l-5 5" stroke="#000000" stroke-width="2.2" stroke-linecap="square" fill="none"/></svg>'

static var _tex_sword_white: ImageTexture = null
static var _tex_sword_lead: ImageTexture = null
static var _tex_shield: ImageTexture = null
static var _tex_check: ImageTexture = null
static var _tex_spk_on: ImageTexture = null
static var _tex_spk_off: ImageTexture = null

static func _load_svg_tex(svg: String) -> ImageTexture:
    var im := Image.new()
    im.load_svg_from_string(svg, 2.0)
    return ImageTexture.create_from_image(im)

static func _ensure_role_svgs() -> void:
    if _tex_shield == null:
        _tex_sword_white = _load_svg_tex(SVG_SWORD_WHITE)
        _tex_sword_lead = _load_svg_tex(SVG_SWORD_LEAD)
        _tex_shield = _load_svg_tex(SVG_SHIELD)
        _tex_check = _load_svg_tex(SVG_CHECK)
        _tex_spk_on = _load_svg_tex(SVG_SPEAKER_ON)
        _tex_spk_off = _load_svg_tex(SVG_SPEAKER_OFF)

# Exact FlightCard.tsx EASE = cubic-bezier(0.25, 0.46, 0.45, 0.94)
static func _ease_flight(u: float) -> float:
    var t := clampf(u, 0.0, 1.0)
    var s := t
    for _i in range(5):
        var inv := 1.0 - s
        var x := 3.0 * inv * inv * s * 0.25 + 3.0 * inv * s * s * 0.45 + s * s * s
        var dx := 3.0 * inv * inv * 0.25 + 6.0 * inv * s * (0.45 - 0.25) + 3.0 * s * s * (1.0 - 0.45)
        if absf(dx) < 1e-5:
            break
        s = clampf(s - (x - t) / dx, 0.0, 1.0)
    var inv := 1.0 - s
    return 3.0 * inv * inv * s * 0.46 + 3.0 * inv * s * s * 0.94 + s * s * s

@onready var _bg: TextureRect = $TableFelt
@onready var _back_btn: Button = $BackButton
@onready var _sound_btn: Button = $SoundButton
@onready var _title_lbl: Label = $TitleLabel
@onready var _deck_area: Control = $DeckArea
@onready var _discard_area: Control = $DiscardArea
@onready var _ring: Control = $PlayerRing
@onready var _battle_center: CenterContainer = $BattleCenter
@onready var _battle_box: HBoxContainer = $BattleCenter/BattleSlots
@onready var _play_btn: Button = $ActionRow/PlayButton
@onready var _done_btn: Button = $ActionRow/DoneButton
@onready var _hand_box: HBoxContainer = $HandContainer
@onready var _toast: PanelContainer = $AchievementToast
@onready var _toast_label: Label = $AchievementToast/Label

var _selected_card: Dictionary = {}
var _snap: Dictionary = {}
var _bot_timer: Timer
var _muted: bool = false
var _spk_icon: TextureRect = null
var _khokhloma_tex: Texture2D = null
var _flight_layer: Control = null
var _seat_centers: Dictionary = {}
var _hand_nodes: Dictionary = {}
var _veiled_keys: Dictionary = {}
var _active_flights: Array[Dictionary] = []

func _ready() -> void:
    _ensure_role_svgs()
    _toast.visible = false
    _khokhloma_tex = FoolishTheme.load_texture_safe("res://assets/fern_cardback.png")
    if _khokhloma_tex == null:
        _khokhloma_tex = FoolishTheme.load_texture_safe("res://assets/khokhloma-pattern.png")

    FoolishTheme.apply_wool_bg(_bg)
    FoolishTheme.style_icon_button(_back_btn)
    FoolishTheme.style_icon_button(_sound_btn)
    FoolishTheme.style_wool_label(_title_lbl, 22)
    FoolishTheme.style_button(_play_btn, 14)
    FoolishTheme.style_button(_done_btn, 14)
    _toast.add_theme_stylebox_override("panel", FoolishTheme.create_dark_modal_style())
    _toast_label.add_theme_color_override("font_color", Color(1, 1, 1))

    _title_lbl.text = "%s's Game" % SteamManager.steam_persona
    _sound_btn.text = ""
    _spk_icon = TextureRect.new()
    _spk_icon.texture = _tex_spk_on
    _spk_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
    _spk_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
    _spk_icon.set_anchors_preset(Control.PRESET_CENTER)
    _spk_icon.offset_left = -13
    _spk_icon.offset_top = -13
    _spk_icon.offset_right = 13
    _spk_icon.offset_bottom = 13
    _spk_icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
    _sound_btn.add_child(_spk_icon)
    _battle_center.set_drag_forwarding(Callable(), _can_drop_on_table, _drop_on_table)
    SteamManager.achievement_unlocked.connect(_on_achievement_unlocked)
    GameSession.anim_plan_received.connect(_on_anim_plan_received)

    _flight_layer = Control.new()
    _flight_layer.set_anchors_preset(Control.PRESET_FULL_RECT)
    _flight_layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
    _flight_layer.z_index = 100
    add_child(_flight_layer)

    _bot_timer = Timer.new()
    _bot_timer.wait_time = 0.5
    _bot_timer.timeout.connect(_on_bot_tick)
    add_child(_bot_timer)
    _bot_timer.start()
    _refresh_from_kernel()

func _on_bot_tick() -> void:
    if GameSession.kernel == null:
        return
    if GameSession.is_online:
        if await GameSession.poll_server_game():
            _refresh_from_kernel()
        return
    if int(_snap.get("status", 0)) != 1:
        return
    var moved: bool = GameSession.kernel.call("step_bot")
    if moved:
        GameSession.flush_achievements()
        _refresh_from_kernel()

func _refresh_from_kernel() -> void:
    _snap = GameSession.get_snapshot()
    if _snap.is_empty():
        return
    var trump_suit: int = _snap["trump_suit"]
    var status: int = _snap["status"]

    if status == 2:
        _title_lbl.visible = true
        if _snap["is_stalemate"]:
            _title_lbl.text = "Stalemate"
        elif int(_snap["fool_seat"]) == 0:
            _title_lbl.text = "Game Over - You are the Fool"
        else:
            _title_lbl.text = "Victory!"
    else:
        _title_lbl.visible = false

    _render_deck(trump_suit)
    _render_discard()
    _render_player_ring(status)
    _render_battles(trump_suit, status)
    _render_hand(trump_suit, status)
    _render_actions(status)

func _render_deck(trump_suit: int) -> void:
    for c in _deck_area.get_children():
        c.queue_free()
    var deck_count: int = _snap["deck_count"]
    var t_suit: int = _snap["trump_card_suit"]
    var t_val: int = _snap["trump_card_value"]

    # Exact DeckAndFlipped.tsx geometry: width=100, paddingTop=85, card=50x70, flipped marginTop=-30 (y=125)
    if t_suit >= 0 and t_val >= 1:
        var flipped := CARD_SCENE.instantiate()
        flipped.position = Vector2(25, 125)
        _deck_area.add_child(flipped)
        flipped.setup(t_suit, t_val, false, true)
    elif deck_count == 0 and trump_suit >= 0 and trump_suit < 4:
        var icon := Label.new()
        icon.text = SUIT_GLYPHS[trump_suit]
        icon.position = Vector2(26, 90)
        icon.add_theme_font_size_override("font_size", 48)
        var is_red := (trump_suit == 1 or trump_suit == 3)
        icon.add_theme_color_override("font_color", Color(0.7, 0.13, 0.13) if is_red else Color(0.08, 0.08, 0.08))
        _deck_area.add_child(icon)

    if deck_count > 0:
        # Exact CardBack.tsx 90-deg rotated 3D stacked deck (top=-i*2, left=-i*1)
        var layers := mini(deck_count, 36)
        for li in range(layers):
            var layer := PanelContainer.new()
            layer.custom_minimum_size = Vector2(70, 50)
            layer.size = Vector2(70, 50)
            layer.position = Vector2(15.0 - float(li), 95.0 - float(li) * 2.0)
            var st := StyleBoxFlat.new()
            st.bg_color = Color("#1a0808")
            st.border_color = Color("#8B1A1A")
            st.border_width_left = 1; st.border_width_top = 1; st.border_width_right = 1; st.border_width_bottom = 1
            st.corner_radius_top_left = 5; st.corner_radius_top_right = 5; st.corner_radius_bottom_left = 5; st.corner_radius_bottom_right = 5
            layer.add_theme_stylebox_override("panel", st)
            if li == layers - 1:
                var tex := TextureRect.new()
                tex.texture = _khokhloma_tex
                tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
                tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
                layer.add_child(tex)
            _deck_area.add_child(layer)

        var badge := Label.new()
        badge.text = str(deck_count + (1 if t_suit >= 0 else 0))
        badge.position = Vector2(25, 85)
        badge.size = Vector2(50, 70)
        badge.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
        badge.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
        FoolishTheme.style_wool_label(badge, 16)
        _deck_area.add_child(badge)

func _render_discard() -> void:
    for c in _discard_area.get_children():
        c.queue_free()
    var disc: int = _snap["discard_count"]
    if disc <= 0:
        return
    # Exact DiscardPile.tsx geometry: width=100, height=240, centered 50x70 at (25, 85)
    var back := CARD_SCENE.instantiate()
    back.position = Vector2(25, 85)
    _discard_area.add_child(back)
    back.setup(0, 5, true, false)

    var badge := Label.new()
    badge.text = str(disc)
    badge.position = Vector2(25, 85)
    badge.size = Vector2(50, 70)
    badge.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    badge.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
    FoolishTheme.style_wool_label(badge, 16)
    _discard_area.add_child(badge)

# Exact PlayerRing.tsx circular layout: ALL seats (including self) on a 35%-radius circle
func _render_player_ring(status: int) -> void:
    for c in _ring.get_children():
        c.queue_free()
    _seat_centers.clear()
    var num_players: int = int(_snap["num_players"])
    var self_idx: int = int(_snap.get("viewer_seat", 0))
    var vw := size.x if size.x > 100.0 else 1280.0
    var vh := size.y if size.y > 100.0 else 720.0
    var counts: Array = _snap["hand_counts"]
    for s in range(num_players):
        var visual_index := (s - self_idx + num_players) % num_players
        var radians := 2.0 * PI * float(visual_index) / float(num_players)
        var cx := (-sin(radians) * 0.35 + 0.5) * vw
        var cy := (cos(radians) * 0.35 + 0.5) * vh

        var col := VBoxContainer.new()
        col.alignment = BoxContainer.ALIGNMENT_CENTER
        col.custom_minimum_size = Vector2(100, 91)
        col.position = Vector2(cx - 50.0, cy - 45.5)
        col.add_theme_constant_override("separation", 0)

        # Row 1: Exact RoleMark.tsx SVG (rowHeight=40, Sword=40, Shield=33, Check=26)
        var role_wrap := CenterContainer.new()
        role_wrap.custom_minimum_size = Vector2(100, 40)
        var is_def_seat := (status == 1 and int(_snap["defender"]) == s)
        var is_atk_seat := (status == 1 and not is_def_seat and int(_snap["first_attacker"]) == s)
        if is_def_seat or is_atk_seat:
            var rtex := TextureRect.new()
            rtex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
            rtex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
            if is_def_seat:
                rtex.texture = _tex_shield
                rtex.custom_minimum_size = Vector2(33, 33)
            else:
                rtex.texture = _tex_sword_lead
                rtex.custom_minimum_size = Vector2(40, 40)
            role_wrap.add_child(rtex)
        col.add_child(role_wrap)

        # Row 2: Crisp 12px seat name directly on wool
        var sname := ""
        if GameSession.is_online and GameSession.kernel != null:
            sname = str(GameSession.kernel.call("server_seat_name", s)).trim_prefix("%")
        if sname == "":
            sname = SteamManager.steam_persona if s == self_idx else ("Bot %d" % s)
        var name_lbl := Label.new()
        name_lbl.text = sname
        name_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
        FoolishTheme.style_wool_label(name_lbl, 12)
        col.add_child(name_lbl)

        # Row 3: Fanned overlapping mini card backs (25x35px, matching PlayerRing.tsx) + centered count
        var n_cards: int = counts[s] if s < counts.size() else 0
        var fan := Control.new()
        fan.custom_minimum_size = Vector2(100, 36)
        var shown := mini(n_cards, 10)
        var mid := float(shown - 1) * 0.5
        for ci in range(shown):
            var mc := PanelContainer.new()
            mc.custom_minimum_size = Vector2(25, 35)
            mc.position = Vector2(50.0 + (float(ci) - mid) * 10.0 - 12.5, 0.0)
            var st := StyleBoxFlat.new()
            st.bg_color = Color(0.06, 0.04, 0.03)
            st.border_color = Color(0.0, 0.0, 0.0)
            st.border_width_left = 1
            st.border_width_top = 1
            st.border_width_right = 1
            st.border_width_bottom = 1
            st.corner_radius_top_left = 3
            st.corner_radius_top_right = 3
            st.corner_radius_bottom_left = 3
            st.corner_radius_bottom_right = 3
            mc.add_theme_stylebox_override("panel", st)
            var tex := TextureRect.new()
            tex.texture = _khokhloma_tex
            tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
            tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
            mc.add_child(tex)
            fan.add_child(mc)
        if n_cards > 0:
            var cnt_lbl := Label.new()
            cnt_lbl.text = str(n_cards)
            cnt_lbl.position = Vector2(0, 0)
            cnt_lbl.size = Vector2(100, 35)
            cnt_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
            cnt_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
            FoolishTheme.style_wool_label(cnt_lbl, 10)
            fan.add_child(cnt_lbl)
        col.add_child(fan)
        _ring.add_child(col)
        _seat_centers[s] = col

func _anchor_for_loc(loc: int, seat: int, card_key: String = "") -> Vector2:
    # Returns the CENTER point (matching FlightCard.tsx centreOf)
    # EVW_LOC: 0=DECK, 1=HAND, 2=TABLE, 3=DISCARD, 4=FLIPPED
    match loc:
        0:
            return _deck_area.global_position + Vector2(50, 120)
        4:
            return _deck_area.global_position + Vector2(50, 160)
        3:
            return _discard_area.global_position + Vector2(50, 120)
        2:
            return _battle_center.global_position + _battle_center.size * 0.5
        1:
            if seat == 0:
                if card_key != "" and _hand_nodes.has(card_key) and is_instance_valid(_hand_nodes[card_key]):
                    var cn: Control = _hand_nodes[card_key]
                    return cn.global_position + Vector2(25, 35)
                return _hand_box.global_position + Vector2(_hand_box.size.x * 0.5, 35.0)
            if _seat_centers.has(seat) and is_instance_valid(_seat_centers[seat]):
                var ctrl: Control = _seat_centers[seat]
                return ctrl.global_position + Vector2(50.0, 73.0)
            return Vector2(size.x * 0.5, 110.0)
        _:
            return _battle_center.global_position + _battle_center.size * 0.5

func _process(delta: float) -> void:
    if _active_flights.is_empty():
        return
    var keep: Array[Dictionary] = []
    var any_finished := false
    for fl in _active_flights:
        fl["elapsed"] = float(fl["elapsed"]) + delta
        var ghost: Control = fl["ghost"]
        if not is_instance_valid(ghost):
            continue
        var t_local: float = float(fl["elapsed"]) - float(fl["start_s"])
        if t_local < 0.0:
            keep.append(fl)
            continue
        ghost.visible = true
        var dur: float = float(fl["dur_s"])
        var u := clampf(t_local / dur, 0.0, 1.0)
        # Exact FlightCard.tsx curve & scale: cubic-bezier(0.25, 0.46, 0.45, 0.94), scale = 1.5 + p * 0.3
        var p := _ease_flight(u)
        var center: Vector2 = (fl["from_pos"] as Vector2).lerp(fl["to_pos"] as Vector2, p)
        var sc := 1.5 + p * 0.3
        ghost.scale = Vector2(sc, sc)
        ghost.global_position = center - Vector2(25.0, 35.0)
        if u >= 1.0:
            var vk: String = str(fl["veil_key"])
            if vk != "":
                _veiled_keys.erase(vk)
            ghost.queue_free()
            any_finished = true
        else:
            keep.append(fl)
    _active_flights = keep
    if any_finished and _active_flights.is_empty():
        _refresh_from_kernel()

func _on_anim_plan_received(steps: Array) -> void:
    if _flight_layer == null:
        return
    var trump_suit: int = int(_snap.get("trump_suit", -1))
    var spawned := false
    for st in steps:
        var dur_ms: int = int(st.get("duration_ms", 0))
        if dur_ms <= 0:
            continue
        var start_s := float(int(st.get("start_ms", 0))) / 1000.0
        var dur_s := maxf(0.10, float(dur_ms) / 1000.0)
        var from_loc: int = int(st.get("from", 2))
        var to_loc: int = int(st.get("to", 2))
        var seat: int = int(st.get("seat", -1))
        var cards: Array = st.get("cards", [])
        var count := maxi(1, cards.size())
        for ci in range(mini(count, 6)):
            var cdict: Dictionary = cards[ci] if ci < cards.size() else {"suit": -1, "value": -1}
            var cs: int = int(cdict["suit"])
            var cv: int = int(cdict["value"])
            var face_down := (cs < 0 or cv < 1)
            var ckey := "%d-%d" % [cs, cv]
            var from_pos := _anchor_for_loc(from_loc, seat, ckey)
            var to_pos := _anchor_for_loc(to_loc, seat, ckey)
            var veil_key := ""
            if from_loc == 1 and seat == 0 and not face_down:
                veil_key = ckey
                _veiled_keys[ckey] = true
                if _hand_nodes.has(ckey) and is_instance_valid(_hand_nodes[ckey]):
                    (_hand_nodes[ckey] as Control).visible = false
            var ghost := CARD_SCENE.instantiate()
            ghost.mouse_filter = Control.MOUSE_FILTER_IGNORE
            ghost.draggable = false
            ghost.hover_lift_enabled = false
            ghost.accept_cover_drop = false
            ghost.visible = (start_s <= 0.0)
            ghost.pivot_offset = Vector2(25.0, 35.0)
            ghost.scale = Vector2(1.5, 1.5)
            _flight_layer.add_child(ghost)
            ghost.setup(maxi(0, cs), maxi(1, cv), face_down, (not face_down and cs == trump_suit))
            var jitter := Vector2(float(ci) * 10.0, float(ci) * 4.0)
            ghost.global_position = from_pos + jitter - Vector2(25.0, 35.0)
            _active_flights.append({
                "ghost": ghost,
                "from_pos": from_pos + jitter,
                "to_pos": to_pos + jitter,
                "start_s": start_s,
                "dur_s": dur_s,
                "elapsed": 0.0,
                "veil_key": veil_key,
            })
            spawned = true
    if not spawned:
        _refresh_from_kernel()

func _render_battles(trump_suit: int, status: int) -> void:
    for c in _battle_box.get_children():
        c.queue_free()
    var battles: Array = _snap["battles"]
    var is_def: bool = (status == 1 and int(_snap["defender"]) == 0)
    for b in battles:
        var slot := Control.new()
        slot.custom_minimum_size = Vector2(64, 86)
        var atk_node := CARD_SCENE.instantiate()
        slot.add_child(atk_node)
        atk_node.setup(b["atk_suit"], b["atk_val"], false, b["atk_suit"] == trump_suit)
        var atk_s: int = b["atk_suit"]
        var atk_v: int = b["atk_val"]
        var is_cov: bool = int(b["def_suit"]) >= 0
        if is_def and not is_cov:
            atk_node.accept_cover_drop = true
            atk_node.card_dropped_on_me.connect(func(data, _target): _do_cover(atk_s, atk_v, int(data["suit"]), int(data["value"])))
            atk_node.card_clicked.connect(func(_n): _try_cover_selected(atk_s, atk_v))
        if is_cov:
            var def_node := CARD_SCENE.instantiate()
            def_node.position = Vector2(10, 14)
            slot.add_child(def_node)
            def_node.setup(b["def_suit"], b["def_val"], false, b["def_suit"] == trump_suit)
        _battle_box.add_child(slot)

func _render_hand(trump_suit: int, status: int) -> void:
    for c in _hand_box.get_children():
        c.queue_free()
    _hand_nodes.clear()
    # Keep exact kernel hand order (matching ServerContext.tsx myHand!)
    var hand: Array = _snap["viewer_hand"].duplicate(true)
    var n := hand.size()
    var card_w := 50.0
    var max_w := maxf(480.0, size.x - 20.0)
    var sep := 2
    if n > 1:
        var needed_step := (max_w - card_w) / float(n - 1)
        sep = mini(2, int(floor(needed_step - card_w)))
    _hand_box.add_theme_constant_override("separation", sep)

    for card in hand:
        var node := CARD_SCENE.instantiate()
        node.draggable = (status == 1)
        node.hover_lift_enabled = true
        _hand_box.add_child(node)
        node.setup(card["suit"], card["value"], false, card["suit"] == trump_suit)
        var ckey := "%d-%d" % [int(card["suit"]), int(card["value"])]
        _hand_nodes[ckey] = node
        if _veiled_keys.has(ckey):
            node.visible = false
        var is_sel: bool = (not _selected_card.is_empty() and _selected_card["suit"] == card["suit"] and _selected_card["value"] == card["value"])
        node.set_selected(is_sel)
        var c_copy := {"suit": card["suit"], "value": card["value"]}
        node.card_clicked.connect(func(_n): _on_hand_clicked(c_copy))

func _render_actions(status: int) -> void:
    # Strictly show context-only legal action buttons (matching ActionButtons.tsx)
    var is_def: bool = (status == 1 and int(_snap.get("defender", -1)) == 0)
    var battles: Array = _snap.get("battles", [])
    var show_play := false
    if status == 1 and not _selected_card.is_empty():
        var sel_val: int = int(_selected_card["value"])
        if is_def:
            var any_covered := false
            var matches_atk := (battles.size() > 0)
            for b in battles:
                if int(b["def_suit"]) >= 0:
                    any_covered = true
                if int(b["atk_val"]) != sel_val:
                    matches_atk = false
            if bool(_snap.get("can_pass", false)) and not any_covered and matches_atk:
                show_play = true
                _play_btn.text = "Pass"
        else:
            if battles.size() == 0:
                if int(_snap.get("first_attacker", -1)) == 0:
                    show_play = true
                    _play_btn.text = "Attack"
            elif battles.size() < 6:
                for b in battles:
                    if int(b["atk_val"]) == sel_val or int(b["def_val"]) == sel_val:
                        show_play = true
                        _play_btn.text = "Attack"
                        break
    _play_btn.visible = show_play
    if status == 1 and is_def and bool(_snap.get("can_take", false)):
        _done_btn.visible = true
        _done_btn.text = "Pickup"
    elif status == 1 and not is_def and bool(_snap.get("can_done", false)):
        _done_btn.visible = true
        _done_btn.text = "Good"
    else:
        _done_btn.visible = false

func _on_hand_clicked(card: Dictionary) -> void:
    if not _selected_card.is_empty() and _selected_card["suit"] == card["suit"] and _selected_card["value"] == card["value"]:
        _selected_card = {}
    else:
        _selected_card = card
    _refresh_from_kernel()

func _can_drop_on_table(_pos: Vector2, data: Variant) -> bool:
    return typeof(data) == TYPE_DICTIONARY and data.get("type", "") == "foolish_card"

func _drop_on_table(_pos: Vector2, data: Variant) -> void:
    var s: int = int(data["suit"])
    var v: int = int(data["value"])
    _do_attack_or_pass(s, v)

func _try_cover_selected(atk_s: int, atk_v: int) -> void:
    if _selected_card.is_empty():
        return
    _do_cover(atk_s, atk_v, int(_selected_card["suit"]), int(_selected_card["value"]))

func _do_cover(atk_s: int, atk_v: int, cov_s: int, cov_v: int) -> void:
    var ok := false
    if GameSession.is_online:
        ok = await GameSession.send_server_action(1, atk_s, atk_v, cov_s, cov_v)
    elif GameSession.kernel != null:
        ok = GameSession.kernel.call("play_cover_card", atk_s, atk_v, cov_s, cov_v)
    if ok:
        _selected_card = {}
        GameSession.flush_achievements()
        _refresh_from_kernel()

func _do_attack_or_pass(s: int, v: int) -> void:
    var ok := false
    if GameSession.is_online:
        if bool(_snap.get("can_pass", false)):
            ok = await GameSession.send_server_action(2, s, v, 0, 0)
        if not ok:
            ok = await GameSession.send_server_action(0, s, v, 0, 0)
    elif GameSession.kernel != null:
        if bool(_snap.get("can_pass", false)):
            ok = GameSession.kernel.call("play_pass_card", s, v)
        if not ok:
            ok = GameSession.kernel.call("play_attack_card", s, v)
    if ok:
        _selected_card = {}
        GameSession.flush_achievements()
        _refresh_from_kernel()

func _on_play_pressed() -> void:
    if _selected_card.is_empty():
        return
    _do_attack_or_pass(int(_selected_card["suit"]), int(_selected_card["value"]))

func _on_done_pressed() -> void:
    var ok := false
    if bool(_snap.get("can_take", false)):
        if GameSession.is_online:
            ok = await GameSession.send_server_action(3, 0, 0, 0, 0)
        elif GameSession.kernel != null:
            ok = GameSession.kernel.call("play_take")
    elif bool(_snap.get("can_done", false)):
        if GameSession.is_online:
            ok = await GameSession.send_server_action(4, 0, 0, 0, 0)
        elif GameSession.kernel != null:
            ok = GameSession.kernel.call("play_done")
    if ok:
        _selected_card = {}
        GameSession.flush_achievements()
        _refresh_from_kernel()

func _on_sound_pressed() -> void:
    _muted = not _muted
    if _spk_icon != null:
        _spk_icon.texture = _tex_spk_off if _muted else _tex_spk_on

func _on_back_pressed() -> void:
    get_tree().change_scene_to_file("res://scenes/Dashboard.tscn")

func _on_achievement_unlocked(_api_name: String, title: String, desc: String) -> void:
    _toast_label.text = "Achievement Unlocked: %s - %s" % [title, desc]
    _toast.visible = true
    await get_tree().create_timer(3.5).timeout
    _toast.visible = false
