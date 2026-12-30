extends Control

# TableScene.gd - Thin Godot renderer over the C kernel (client_table.c,
# hand_layout.c, legal.c play_pills, anim_plan.c flights + cues).
# Zero game-rule guesses in GDScript: deck badges, role marks, hand slots,
# action pills, multi-card play, and sound cues all come from the C kernel.

const FoolishTheme := preload("res://scripts/ui/FoolishTheme.gd")
const WebStyle := preload("res://scripts/ui/WebStyle.gd")
const WebText := preload("res://scripts/ui/WebText.gd")
const CARD_SCENE := preload("res://scenes/CardNode.tscn")
const SUIT_GLYPHS := ["\u2660", "\u2665", "\u2663", "\u2666"]

# Exact SVGs copied verbatim from RoleMark.tsx and SoundButton.tsx
const SVG_SWORD_WHITE := '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 24 24" fill="none"><g transform="rotate(45 12 12)"><path d="M12 1.2 L13.6 5.5 L13.6 14.3 L18 14.3 L18 16.6 L13.1 16.6 L13.1 19.6 L10.9 19.6 L10.9 16.6 L6 16.6 L6 14.3 L10.4 14.3 L10.4 5.5 Z" fill="#FFFFFF" stroke="#101014" stroke-width="1.6" stroke-linejoin="round"/><circle cx="12" cy="20.6" r="2" fill="#FFFFFF" stroke="#101014" stroke-width="1.6"/></g></svg>'
const SVG_SWORD_LEAD := '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 24 24" fill="none"><g transform="rotate(45 12 12)"><path d="M12 1.2 L13.6 5.5 L13.6 14.3 L18 14.3 L18 16.6 L13.1 16.6 L13.1 19.6 L10.9 19.6 L10.9 16.6 L6 16.6 L6 14.3 L10.4 14.3 L10.4 5.5 Z" fill="#DCBABA" stroke="#101014" stroke-width="1.6" stroke-linejoin="round"/><circle cx="12" cy="20.6" r="2" fill="#DCBABA" stroke="#101014" stroke-width="1.6"/></g></svg>'
const SVG_SHIELD := '<svg xmlns="http://www.w3.org/2000/svg" width="33" height="33" viewBox="0 0 24 24" fill="none"><path d="M12 1.5 Q15.5 5 21 5.5 Q21 15.5 12 22.5 Q3 15.5 3 5.5 Q8.5 5 12 1.5 Z" fill="#FFFFFF" stroke="#101014" stroke-width="1.6" stroke-linejoin="round"/></svg>'
const SVG_CHECK := '<svg xmlns="http://www.w3.org/2000/svg" width="26" height="26" viewBox="0 0 24 24" fill="none"><path d="M4 12.5 L9.5 18.5 L20 5" stroke="#101014" stroke-width="6.6" stroke-linecap="round" stroke-linejoin="round"/><path d="M4 12.5 L9.5 18.5 L20 5" stroke="#2E9E4F" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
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

static func _ensure_svgs() -> void:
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
@onready var _action_col: VBoxContainer = $ActionRow
@onready var _hand_box: Control = $HandContainer
@onready var _toast: PanelContainer = $AchievementToast
@onready var _toast_label: Label = $AchievementToast/Label

var _selected_cards: Array = []
var _snap: Dictionary = {}
var _bot_timer: Timer
var _spk_icon: TextureRect = null
var _cardback_tex: Texture2D = null
var _cardback_rot90_tex: Texture2D = null
var _flight_layer: Control = null
var _seat_centers: Dictionary = {}
var _hand_nodes: Dictionary = {}
var _active_flights: Array[Dictionary] = []
var _plan_active: bool = false
var _plan_elapsed_ms: float = 0.0
var _plan_state: Dictionary = {}
var _sig_deck: String = ""
var _sig_disc: String = ""
var _sig_hand: String = ""
var _sig_ring: String = ""
var _hand_lift: float = 0.0
var _pill_buttons: Dictionary = {}

func _ready() -> void:
    _ensure_svgs()
    _toast.visible = false
    _cardback_tex = FoolishTheme.load_texture_safe("res://assets/fern_cardback.png")
    if _cardback_tex == null:
        _cardback_tex = FoolishTheme.load_texture_safe("res://assets/khokhloma-pattern.png")
    _cardback_rot90_tex = FoolishTheme.load_texture_safe("res://assets/fern_cardback_rot90.png")
    if _cardback_rot90_tex == null:
        _cardback_rot90_tex = _cardback_tex
    # Pre-warm the 5 quantized flight shadow textures once so first flight never stalls
    for b in [4.0, 8.0, 12.0, 16.0, 20.0]:
        WebStyle.box_shadow(b, 0.4)

    FoolishTheme.apply_wool_bg(_bg)
    _back_btn.z_index = 50
    _sound_btn.z_index = 50
    FoolishTheme.style_icon_button(_back_btn)
    _back_btn.text = ""
    var back_lbl := Label.new()
    back_lbl.text = "<"
    back_lbl.set_anchors_preset(Control.PRESET_FULL_RECT)
    back_lbl.offset_top = -5.0
    back_lbl.offset_bottom = -5.0
    back_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    back_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
    back_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
    back_lbl.add_theme_font_override("font", FoolishTheme._get_ui_font_black())
    back_lbl.add_theme_font_size_override("font_size", 28)
    back_lbl.add_theme_color_override("font_color", Color(0.0, 0.0, 0.0))
    _back_btn.add_child(back_lbl)
    FoolishTheme.style_icon_button(_sound_btn)
    FoolishTheme.style_wool_label(_title_lbl, 22)
    _toast.add_theme_stylebox_override("panel", FoolishTheme.create_dark_modal_style())
    _toast_label.add_theme_color_override("font_color", Color(1, 1, 1))

    # Build the 5 kernel action pills (ActionButtons.tsx COLUMN order)
    var pill_defs := [
        {"bit": GameSession.PILL_ATTACK, "label": "Attack", "fn": _on_pill_attack},
        {"bit": GameSession.PILL_COVER,  "label": "Cover",  "fn": _on_pill_cover},
        {"bit": GameSession.PILL_PASS,   "label": "Pass",   "fn": _on_pill_pass},
        {"bit": GameSession.PILL_PICKUP, "label": "Pickup", "fn": _on_pill_pickup},
        {"bit": GameSession.PILL_GOOD,   "label": "Good",   "fn": _on_pill_good},
    ]
    for pd in pill_defs:
        var btn := Button.new()
        btn.text = pd["label"]
        btn.custom_minimum_size = Vector2(60, 40)
        btn.visible = false
        FoolishTheme.style_button(btn, 13)
        btn.pressed.connect(pd["fn"])
        _action_col.add_child(btn)
        _pill_buttons[pd["bit"]] = btn

    _sound_btn.text = ""
    _spk_icon = TextureRect.new()
    _spk_icon.texture = _tex_spk_off if AudioManager.muted else _tex_spk_on
    _spk_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
    _spk_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
    _spk_icon.set_anchors_preset(Control.PRESET_CENTER)
    _spk_icon.offset_left = -13; _spk_icon.offset_top = -13
    _spk_icon.offset_right = 13; _spk_icon.offset_bottom = 13
    _spk_icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
    _sound_btn.add_child(_spk_icon)

    _battle_center.set_drag_forwarding(Callable(), _can_drop_on_table, _drop_on_table)
    SteamManager.achievement_unlocked.connect(_on_achievement_unlocked)
    GameSession.anim_plan_received.connect(_on_anim_plan_received)
    GameSession.anim_cues_received.connect(_on_anim_cues_received)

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
    resized.connect(_refresh_from_kernel)
    _refresh_from_kernel()

func _my_seat() -> int:
    return int(_snap.get("viewer_seat", 0))

func _on_bot_tick() -> void:
    if GameSession.kernel == null:
        return
    if GameSession.is_online:
        if not _active_flights.is_empty():
            return
        if await GameSession.poll_server_game():
            if _active_flights.is_empty():
                _refresh_from_kernel()
        return
    if int(_snap.get("status", 0)) != 1:
        return
    if GameSession.kernel.call("step_bot"):
        _refresh_from_kernel()

func _refresh_from_kernel() -> void:
    _snap = GameSession.get_snapshot()
    if _snap.is_empty():
        return
    var trump_suit: int = int(_snap["trump_suit"])
    var status: int = int(_snap["status"])
    var my_seat := _my_seat()

    if status == 2:
        _title_lbl.visible = true
        if _snap["is_stalemate"]:
            _title_lbl.text = "Stalemate"
        elif int(_snap["fool_seat"]) == my_seat:
            _title_lbl.text = "Game Over - You are the Fool"
        else:
            _title_lbl.text = "Victory!"
    else:
        _title_lbl.visible = false

    # Render hand first so _hand_lift is known for PlayerRing and ActionRow
    _render_hand(trump_suit, status)
    _render_deck(trump_suit)
    _render_discard()
    _render_player_ring(status)
    _render_battles(trump_suit, status)
    _render_actions(status)

func _render_deck(trump_suit: int) -> void:
    for c in _deck_area.get_children():
        c.queue_free()
    var show_spot: bool = bool(_snap.get("show_deck_spot", false))
    var show_pile: bool = bool(_snap.get("show_deck_pile", false))
    var show_flipped: bool = bool(_snap.get("show_flipped_card", false))
    var show_icon: bool = bool(_snap.get("show_trump_icon", false))
    var pile_n: int = int(_snap.get("deck_pile", 0))
    var badge_n: int = int(_snap.get("deck_badge", 0))
    var t_suit: int = int(_snap["trump_card_suit"])
    var t_val: int = int(_snap["trump_card_value"])
    var lifted := false
    if _plan_active and not _plan_state.is_empty():
        pile_n = int(_plan_state.get("deck_pile", pile_n))
        badge_n = int(_plan_state.get("deck_badge", badge_n))
        show_pile = pile_n > 0
        show_icon = bool(_plan_state.get("show_trump_icon", show_icon))
        t_suit = int(_plan_state.get("flipped_suit", t_suit))
        t_val = int(_plan_state.get("flipped_val", t_val))
        show_flipped = (t_suit >= 0 and t_val >= 1)
        lifted = bool(_plan_state.get("deck_lifted", false))

    # Exact DeckAndFlipped.tsx geometry driven by kernel ViewRules / plan_at
    if show_flipped and t_suit >= 0 and t_val >= 1:
        var flipped := CARD_SCENE.instantiate()
        flipped.position = Vector2(25, 125 if show_spot else 85)
        _deck_area.add_child(flipped)
        flipped.setup(t_suit, t_val, false, true)
    elif show_icon and trump_suit >= 0 and trump_suit < 4:
        var icon := Label.new()
        icon.text = SUIT_GLYPHS[trump_suit]
        icon.position = Vector2(26, 90)
        icon.add_theme_font_size_override("font_size", 48)
        var is_red := (trump_suit == 1 or trump_suit == 3)
        icon.add_theme_color_override("font_color", Color(0.7, 0.13, 0.13) if is_red else Color(0.08, 0.08, 0.08))
        _deck_area.add_child(icon)

    if show_pile and pile_n > 0:
        # Exact CardBack.tsx 90-deg rotated 3D stacked deck (top=-i*2, left=-i*1)
        var lift_y := -10.0 if lifted else 0.0
        var layers := mini(pile_n, 36)
        for li in range(layers):
            var layer := PanelContainer.new()
            layer.custom_minimum_size = Vector2(70, 50)
            layer.size = Vector2(70, 50)
            layer.position = Vector2(15.0 - float(li), 95.0 - float(li) * 2.0 + lift_y)
            var st := StyleBoxFlat.new()
            # Every stacked layer has dark cardback fill + 1px #8B0000 border (matching CardBack.tsx)
            st.bg_color = Color("#1a0808")
            st.border_color = Color("#8B0000")
            st.border_width_left = 1; st.border_width_top = 1; st.border_width_right = 1; st.border_width_bottom = 1
            st.corner_radius_top_left = 5; st.corner_radius_top_right = 5; st.corner_radius_bottom_left = 5; st.corner_radius_bottom_right = 5
            layer.add_theme_stylebox_override("panel", st)
            if li == layers - 1:
                var tex := TextureRect.new()
                tex.name = "BackTex"
                tex.texture = _cardback_rot90_tex
                tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
                tex.stretch_mode = TextureRect.STRETCH_SCALE
                layer.add_child(tex)
            _deck_area.add_child(layer)

        var badge := Label.new()
        badge.text = str(badge_n)
        badge.position = Vector2(25, 85)
        badge.size = Vector2(50, 70)
        badge.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
        badge.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
        FoolishTheme.style_wool_label(badge, 16)
        _deck_area.add_child(badge)

func _render_discard() -> void:
    for c in _discard_area.get_children():
        c.queue_free()
    var disc: int = int(_snap["discard_count"])
    if _plan_active and not _plan_state.is_empty():
        disc = int(_plan_state.get("discard", disc))
    if disc <= 0:
        return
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

# Exact PlayerRing.tsx circular layout driven by kernel badges + good_mask
func _render_player_ring(status: int) -> void:
    for c in _ring.get_children():
        c.queue_free()
    _seat_centers.clear()
    var num_players: int = int(_snap["num_players"])
    var self_idx := _my_seat()
    var vw := size.x if size.x > 100.0 else 1280.0
    var vh := size.y if size.y > 100.0 else 720.0
    var counts: Array = _snap["hand_counts"]
    var def_badge: int = int(_snap.get("defender_badge", _snap.get("defender", -1)))
    var lead_badge: int = int(_snap.get("first_attacker_badge", _snap.get("first_attacker", -1)))
    var good_mask: int = int(_snap.get("good_mask", 0))
    var battles: Array = _snap["battles"]

    for s in range(num_players):
        var visual_index := (s - self_idx + num_players) % num_players
        var radians := 2.0 * PI * float(visual_index) / float(num_players)
        var cx := (-sin(radians) * 0.35 + 0.5) * vw
        var cy := (cos(radians) * 0.35 + 0.5) * vh
        if visual_index == 0 and _hand_lift > 0.0:
            cy -= _hand_lift

        var col := VBoxContainer.new()
        col.alignment = BoxContainer.ALIGNMENT_CENTER
        col.custom_minimum_size = Vector2(100, 91)
        col.position = Vector2(cx - 50.0, cy - 45.5)
        col.add_theme_constant_override("separation", 0)

        # Row 1: Exact RoleMark.tsx SVG (shield / leadSword / sword / check)
        var role_wrap := CenterContainer.new()
        role_wrap.custom_minimum_size = Vector2(100, 40)
        if status == 1:
            var rtex: TextureRect = null
            if s == def_badge:
                rtex = TextureRect.new()
                rtex.texture = _tex_shield
                rtex.custom_minimum_size = Vector2(33, 33)
            elif (good_mask & (1 << s)) != 0:
                rtex = TextureRect.new()
                rtex.texture = _tex_check
                rtex.custom_minimum_size = Vector2(26, 26)
            elif s == lead_badge:
                rtex = TextureRect.new()
                rtex.texture = _tex_sword_lead
                rtex.custom_minimum_size = Vector2(40, 40)
            elif battles.size() > 0 and s != def_badge and int(counts[s]) > 0:
                rtex = TextureRect.new()
                rtex.texture = _tex_sword_white
                rtex.custom_minimum_size = Vector2(40, 40)
            if rtex != null:
                rtex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
                rtex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
                role_wrap.add_child(rtex)
        col.add_child(role_wrap)

        # Row 2: Crisp 12px seat name via WebText (--text-shadow-label) + localized bot city
        var raw_name := ""
        if GameSession.is_online and GameSession.kernel != null:
            raw_name = str(GameSession.kernel.call("server_seat_name", s))
        var sname := GameSession.display_name(raw_name) if raw_name != "" else ""
        if sname == "":
            sname = SteamManager.steam_persona if s == self_idx else ("Bot %d" % s)
        var name_wrap := CenterContainer.new()
        name_wrap.custom_minimum_size = Vector2(100, 16)
        name_wrap.mouse_filter = Control.MOUSE_FILTER_IGNORE
        var name_wt := WebText.new().add(sname, 12.0, 400, WebStyle.WHITE, WebStyle.SHADOW_LABEL, WebStyle.SANS)
        name_wrap.add_child(name_wt)
        col.add_child(name_wrap)

        # Row 3: Fanned mini card backs (25x35px, exact StyleContext.tsx) + centered count
        var n_cards: int = int(counts[s]) if s < counts.size() else 0
        if _plan_active and not _plan_state.is_empty():
            var ph: Array = _plan_state.get("hand", [])
            if s < ph.size():
                n_cards = int(ph[s])
        var fan := Control.new()
        fan.custom_minimum_size = Vector2(100, 35)
        var shown := mini(n_cards, 10)
        var mid := float(shown - 1) * 0.5
        for ci in range(shown):
            var mc := PanelContainer.new()
            mc.custom_minimum_size = Vector2(25, 35)
            mc.position = Vector2(50.0 + (float(ci) - mid) * 10.0 - 12.5, 0.0)
            var st := StyleBoxFlat.new()
            # StyleContext.tsx miniCard
            st.bg_color = Color8(180, 14, 9)
            st.border_color = Color("#8B0000")
            st.border_width_left = 1; st.border_width_top = 1; st.border_width_right = 1; st.border_width_bottom = 1
            st.corner_radius_top_left = 3; st.corner_radius_top_right = 3; st.corner_radius_bottom_left = 3; st.corner_radius_bottom_right = 3
            st.shadow_color = Color(0.0, 0.0, 0.0, 0.30)
            st.shadow_size = 2
            st.shadow_offset = Vector2(0, 1)
            mc.add_theme_stylebox_override("panel", st)
            var tex := TextureRect.new()
            tex.name = "BackTex"
            tex.texture = _cardback_tex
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
    var my_seat := _my_seat()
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
            if seat == my_seat:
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

func _apply_plan_at(elapsed_ms: int) -> void:
    var pa := GameSession.plan_at(elapsed_ms)
    if pa.is_empty():
        return
    _plan_state = pa
    var ts: int = int(_snap.get("trump_suit", -1))
    var st: int = int(_snap.get("status", 1))
    var s_deck := "%d:%d:%s:%d:%d" % [int(pa["deck_pile"]), int(pa["deck_badge"]), str(pa["deck_lifted"]), int(pa["flipped_suit"]), int(pa["flipped_val"])]
    var s_disc := str(int(pa["discard"]))
    var s_hand := str((pa["veiled_cards"] as Array).size())
    var s_ring := str(pa["hand"])
    if s_deck != _sig_deck:
        _sig_deck = s_deck
        _render_deck(ts)
    if s_disc != _sig_disc:
        _sig_disc = s_disc
        _render_discard()
    if s_hand != _sig_hand:
        _sig_hand = s_hand
        _render_hand(ts, st)
    if s_ring != _sig_ring:
        _sig_ring = s_ring
        _render_player_ring(st)
    if bool(pa["done"]) and not bool(pa["deck_lifted"]):
        _plan_active = false
        _plan_state = {}
        _sig_deck = ""; _sig_disc = ""; _sig_hand = ""; _sig_ring = ""

func _process(delta: float) -> void:
    if _plan_active:
        _plan_elapsed_ms += delta * 1000.0
        _apply_plan_at(int(_plan_elapsed_ms))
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
        ghost.pivot_offset = Vector2.ZERO
        ghost.scale = Vector2(sc, sc)
        ghost.global_position = center - Vector2(25.0, 35.0) * sc
        if ghost.has_method("set_flight_progress"):
            ghost.call("set_flight_progress", p)
        if u >= 1.0:
            ghost.queue_free()
            any_finished = true
        else:
            keep.append(fl)
    _active_flights = keep
    if any_finished and _active_flights.is_empty():
        _plan_active = false
        _plan_state = {}
        _sig_deck = ""; _sig_disc = ""; _sig_hand = ""; _sig_ring = ""
        _refresh_from_kernel()

func _on_anim_plan_received(steps: Array) -> void:
    if _flight_layer == null:
        return
    # The hand and the trump are those of the new board: the plan veils each card until it
    # lands. The battles and the roles stay as they were until the flights end.
    var board := GameSession.get_snapshot()
    for key in ["viewer_hand", "trump_suit"]:
        if board.has(key):
            _snap[key] = board[key]
    var trump_suit: int = int(_snap.get("trump_suit", -1))
    var my_seat := _my_seat()
    var pa0 := GameSession.plan_at(0)
    if not pa0.is_empty():
        _plan_active = true
        _plan_elapsed_ms = 0.0
        _sig_deck = ""; _sig_disc = ""; _sig_hand = ""; _sig_ring = ""
        _apply_plan_at(0)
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
        if cards.is_empty():
            continue    # a pause, or the shield moves: nothing flies
        var count := cards.size()
        for ci in range(mini(count, 6)):
            var cdict: Dictionary = cards[ci] if ci < cards.size() else {"suit": -1, "value": -1}
            var cs: int = int(cdict["suit"])
            var cv: int = int(cdict["value"])
            var face_down := (cs < 0 or cv < 1)
            var ckey := "%d-%d" % [cs, cv]
            var from_pos := _anchor_for_loc(from_loc, seat, ckey)
            var to_pos := _anchor_for_loc(to_loc, seat, ckey)
            var ghost := CARD_SCENE.instantiate()
            ghost.mouse_filter = Control.MOUSE_FILTER_IGNORE
            ghost.draggable = false
            ghost.hover_lift_enabled = false
            ghost.accept_cover_drop = false
            ghost.visible = (start_s <= 0.0)
            ghost.pivot_offset = Vector2.ZERO
            ghost.scale = Vector2(1.5, 1.5)
            _flight_layer.add_child(ghost)
            ghost.setup(maxi(0, cs), maxi(1, cv), face_down, (not face_down and cs == trump_suit))
            var jitter := Vector2(float(ci) * 10.0, float(ci) * 4.0)
            ghost.global_position = from_pos + jitter - Vector2(25.0, 35.0) * 1.5
            _active_flights.append({
                "ghost": ghost,
                "from_pos": from_pos + jitter,
                "to_pos": to_pos + jitter,
                "start_s": start_s,
                "dur_s": dur_s,
                "elapsed": 0.0,
            })
            spawned = true
    if _plan_active:
        var st_now: int = int(_snap.get("status", 1))
        _render_hand(trump_suit, st_now)
        _render_deck(trump_suit)
        _render_discard()
        _render_player_ring(st_now)
    if not spawned:
        _refresh_from_kernel()

func _on_anim_cues_received(cues: Array) -> void:
    for cue in cues:
        var strikes: Array = cue.get("strikes", [])
        for s in strikes:
            var take: String = str(s.get("take", ""))
            var delay_s := float(int(s.get("start_ms", 0))) / 1000.0
            var gain_db := float(s.get("gain_db", 0.0))
            var pitch := float(s.get("pitch", 1.0))
            var backwards := bool(s.get("backwards", false))
            if delay_s <= 0.0:
                AudioManager.play_strike(take, gain_db, pitch, backwards)
            else:
                var tw := create_tween()
                tw.tween_interval(delay_s)
                tw.tween_callback(func(): AudioManager.play_strike(take, gain_db, pitch, backwards))

# Exact TableBattles.tsx geometry: 60x80 cell, 5px margin, cover rotated PI/16 (11.25 deg) about bottom center
func _render_battles(trump_suit: int, status: int) -> void:
    for c in _battle_box.get_children():
        c.queue_free()
    var battles: Array = _snap["battles"]
    var my_seat := _my_seat()
    var is_def: bool = (status == 1 and int(_snap["defender"]) == my_seat)
    for bi in range(battles.size()):
        var b: Dictionary = battles[bi]
        var slot := Control.new()
        slot.custom_minimum_size = Vector2(60, 80)
        var atk_node := CARD_SCENE.instantiate()
        atk_node.position = Vector2(5, 5)
        slot.add_child(atk_node)
        atk_node.setup(b["atk_suit"], b["atk_val"], false, b["atk_suit"] == trump_suit)
        var atk_s: int = int(b["atk_suit"])
        var atk_v: int = int(b["atk_val"])
        var is_cov: bool = int(b["def_suit"]) >= 0
        var b_idx := bi
        if is_def and not is_cov:
            atk_node.accept_cover_drop = true
            atk_node.card_dropped_on_me.connect(func(data, _target): _do_cover_target(b_idx, atk_s, atk_v, int(data["suit"]), int(data["value"])))
            atk_node.card_clicked.connect(func(_n): _try_cover_selected(b_idx, atk_s, atk_v))
        if is_cov:
            var def_node := CARD_SCENE.instantiate()
            def_node.position = Vector2(5, 5)
            def_node.pivot_offset = Vector2(25, 70)
            def_node.rotation = PI / 16.0
            slot.add_child(def_node)
            def_node.setup(b["def_suit"], b["def_val"], false, b["def_suit"] == trump_suit)
        _battle_box.add_child(slot)

# Exact kernel hand_layout.h slots (matching handShape.tsx 1:1, bottom-anchored)
func _render_hand(trump_suit: int, status: int) -> void:
    for c in _hand_box.get_children():
        c.queue_free()
    _hand_nodes.clear()
    var raw_hand: Array = _snap["viewer_hand"]
    var kernel_veiled: Dictionary = {}
    if _plan_active and not _plan_state.is_empty():
        for vc in _plan_state.get("veiled_cards", []):
            kernel_veiled["%d-%d" % [int(vc["suit"]), int(vc["value"])]] = true
    var visible_hand: Array[Dictionary] = []
    for card in raw_hand:
        var ckey := "%d-%d" % [int(card["suit"]), int(card["value"])]
        if not kernel_veiled.has(ckey):
            visible_hand.append(card)

    var vw := size.x if size.x > 100.0 else 1280.0
    var plane_w := maxf(200.0, vw - 20.0)
    var lay := GameSession.hand_layout(visible_hand.size(), plane_w)
    var plane_h: float = float(lay.get("height", 70.0))
    if plane_h < 70.0:
        plane_h = 70.0
    _hand_lift = maxf(0.0, plane_h - 70.0)
    _hand_box.offset_top = -10.0 - plane_h
    _hand_box.offset_bottom = -10.0
    _action_col.offset_bottom = -90.0 - _hand_lift
    _action_col.offset_top = -220.0 - _hand_lift

    var slots: Array = lay.get("slots", [])
    for i in range(visible_hand.size()):
        var card: Dictionary = visible_hand[i]
        var node := CARD_SCENE.instantiate()
        node.draggable = (status == 1)
        node.hover_lift_enabled = true
        _hand_box.add_child(node)
        if i < slots.size():
            var sl: Rect2 = slots[i]
            node.position = sl.position
            node.custom_minimum_size = sl.size
            node.size = sl.size
        node.setup(card["suit"], card["value"], false, card["suit"] == trump_suit)
        var ckey := "%d-%d" % [int(card["suit"]), int(card["value"])]
        _hand_nodes[ckey] = node
        node.set_selected(_is_card_selected(int(card["suit"]), int(card["value"])))
        var c_copy := {"suit": int(card["suit"]), "value": int(card["value"])}
        node.card_clicked.connect(func(_n): _on_hand_clicked(c_copy))

# Driven 100% by kernel GameSession.play_info(selected_cards) -> PLAY_PILL_* bits
func _render_actions(status: int) -> void:
    var pills := 0
    if status == 1:
        var info := GameSession.play_info(_selected_cards)
        pills = int(info.get("pills", 0))
    for bit in _pill_buttons.keys():
        (_pill_buttons[bit] as Button).visible = ((pills & int(bit)) != 0)

func _is_card_selected(s: int, v: int) -> bool:
    for c in _selected_cards:
        if int(c["suit"]) == s and int(c["value"]) == v:
            return true
    return false

func _on_hand_clicked(card: Dictionary) -> void:
    var s := int(card["suit"])
    var v := int(card["value"])
    for i in range(_selected_cards.size()):
        if int(_selected_cards[i]["suit"]) == s and int(_selected_cards[i]["value"]) == v:
            _selected_cards.remove_at(i)
            _refresh_from_kernel()
            return
    _selected_cards.append({"suit": s, "value": v})
    _refresh_from_kernel()

func _can_drop_on_table(_pos: Vector2, data: Variant) -> bool:
    return typeof(data) == TYPE_DICTIONARY and data.get("type", "") == "foolish_card"

func _drop_on_table(_pos: Vector2, data: Variant) -> void:
    var cards := [{"suit": int(data["suit"]), "value": int(data["value"])}]
    _play_cards(cards, GameSession.TARGET_TABLE)

func _try_cover_selected(battle_idx: int, atk_s: int, atk_v: int) -> void:
    if _selected_cards.is_empty():
        return
    var c0: Dictionary = _selected_cards[0]
    _do_cover_target(battle_idx, atk_s, atk_v, int(c0["suit"]), int(c0["value"]))

func _do_cover_target(battle_idx: int, atk_s: int, atk_v: int, cov_s: int, cov_v: int) -> void:
    var ok := false
    if GameSession.is_online:
        ok = await GameSession.send_server_play([{"suit": cov_s, "value": cov_v}], battle_idx)
    elif GameSession.kernel != null:
        ok = GameSession.kernel.call("play_cover_card", atk_s, atk_v, cov_s, cov_v)
    if ok:
        _selected_cards.clear()
        _refresh_from_kernel()

func _play_cards(cards: Array, target: int) -> void:
    var ok := false
    if GameSession.is_online:
        ok = await GameSession.send_server_play(cards, target)
    elif GameSession.kernel != null and cards.size() > 0:
        var s := int(cards[0]["suit"])
        var v := int(cards[0]["value"])
        if bool(_snap.get("can_pass", false)):
            ok = GameSession.kernel.call("play_pass_card", s, v)
        if not ok:
            ok = GameSession.kernel.call("play_attack_card", s, v)
    if ok:
        _selected_cards.clear()
        _refresh_from_kernel()

func _on_pill_attack() -> void:
    if not _selected_cards.is_empty():
        await _play_cards(_selected_cards.duplicate(), GameSession.TARGET_TABLE)

func _on_pill_cover() -> void:
    if not _selected_cards.is_empty():
        await _play_cards(_selected_cards.duplicate(), GameSession.TARGET_COVER_BUTTON)

func _on_pill_pass() -> void:
    if not _selected_cards.is_empty():
        await _play_cards(_selected_cards.duplicate(), GameSession.TARGET_TABLE)

func _on_pill_pickup() -> void:
    var ok := false
    if GameSession.is_online:
        ok = await GameSession.send_server_action(3, 0, 0, 0, 0)
    elif GameSession.kernel != null:
        ok = GameSession.kernel.call("play_take")
    if ok:
        _selected_cards.clear()
        _refresh_from_kernel()

func _on_pill_good() -> void:
    var ok := false
    if GameSession.is_online:
        ok = await GameSession.send_server_action(4, 0, 0, 0, 0)
    elif GameSession.kernel != null:
        ok = GameSession.kernel.call("play_done")
    if ok:
        _selected_cards.clear()
        _refresh_from_kernel()

func _on_sound_pressed() -> void:
    var muted := AudioManager.toggle_muted()
    if _spk_icon != null:
        _spk_icon.texture = _tex_spk_off if muted else _tex_spk_on

func _on_back_pressed() -> void:
    get_tree().change_scene_to_file("res://scenes/Dashboard.tscn")

func _on_achievement_unlocked(_api_name: String, title: String, desc: String) -> void:
    _toast_label.text = "Achievement Unlocked: %s - %s" % [title, desc]
    _toast.visible = true
    await get_tree().create_timer(3.5).timeout
    _toast.visible = false
