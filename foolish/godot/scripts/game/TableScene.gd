extends Control

# TableScene.gd - Thin Godot renderer over the C kernel (client_table.c,
# hand_layout.c, legal.c play_pills, anim_plan.c flights + cues).
# Zero game-rule guesses in GDScript: deck badges, role marks, hand slots,
# action pills, multi-card play, and sound cues all come from the C kernel.

const FoolishTheme := preload("res://scripts/ui/FoolishTheme.gd")
const WebStyle := preload("res://scripts/ui/WebStyle.gd")
const WebText := preload("res://scripts/ui/WebText.gd")
const CARD_SCENE := preload("res://scenes/CardNode.tscn")
const COVER_TURN := PI / 16.0    # TableBattles.tsx COVER_ROTATION
const ROW_CELLS := 4              # cells of 60 px and gaps of 10 px in 300 px
const LOC_HAND := 1               # evwire.h EVW_LOC_*
const LOC_TABLE := 2
const LOC_FLIPPED := 4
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
@onready var _deck_area: Control = $DeckArea
@onready var _discard_area: Control = $DiscardArea
@onready var _ring: Control = $PlayerRing
@onready var _battle_center: CenterContainer = $BattleCenter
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
var _hand_slides: Dictionary = {}
var _drag_last_swap_key: String = ""
const HAND_SLIDE_S := 0.10
var _active_flights: Array[Dictionary] = []    # the steps of the plan that fly cards and have not landed
var _cells_root: Control = null                # its origin is the middle of the table
var _cells: Dictionary = {}                    # attack card -> its cell on the table
var _hand_was: Dictionary = {}                 # where each card of my hand lay when the plan came
var _plan_active: bool = false
var _plan_elapsed_ms: float = 0.0
var _plan_state: Dictionary = {}
var _sig_deck: String = ""
var _sig_disc: String = ""
var _sig_hand: String = ""
var _sig_ring: String = ""
var _sig_row: String = ""
var _hand_lift: float = 0.0
var _coins: Dictionary = {}                    # seat -> the mark over it
var _role_flights: Array[TextureRect] = []     # the shield and the lead sword in the air
var _keys_layer: Control = null
var _left := false
var _keys: Dictionary = {}
var _order_timer: Timer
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

    _cells_root = Control.new()
    _cells_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
    _battle_center.add_child(_cells_root)
    _flight_layer = Control.new()
    _flight_layer.set_anchors_preset(Control.PRESET_FULL_RECT)
    _flight_layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
    _flight_layer.z_index = 100
    add_child(_flight_layer)
    for _i in range(2):
        var mark := TextureRect.new()
        mark.size = Vector2(40, 40)
        mark.pivot_offset = Vector2(20, 20)
        mark.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
        mark.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
        mark.mouse_filter = Control.MOUSE_FILTER_IGNORE
        mark.visible = false
        _flight_layer.add_child(mark)
        _role_flights.append(mark)
    _keys_layer = Control.new()
    _keys_layer.set_anchors_preset(Control.PRESET_FULL_RECT)
    _keys_layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
    _keys_layer.z_index = 90
    _keys_layer.draw.connect(_draw_keys)
    add_child(_keys_layer)
    _order_timer = Timer.new()
    _order_timer.one_shot = true
    _order_timer.wait_time = 5.0
    _order_timer.timeout.connect(GameSession.save_hand_order)
    add_child(_order_timer)
    # Last in the tree: a click goes by tree order, and the table above fills the screen.
    for btn in [_back_btn, _sound_btn]:
        move_child(btn, -1)
        btn.z_index = 50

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

    # While cards fly, the plan says what lies where.
    if _plan_active:
        _sig_deck = ""; _sig_disc = ""; _sig_hand = ""; _sig_ring = ""; _sig_row = ""
        _apply_plan_at(int(_plan_elapsed_ms))
        _render_actions(status)
        return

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
    # CardBack.tsx with enableRandomRotation: every card lies across, each at its own angle.
    for i in range(disc):
        var back := CARD_SCENE.instantiate()
        _discard_area.add_child(back)
        back.setup(0, 5, true, false)
        back.position = Vector2(25, 85)
        back.pivot_offset = Vector2(25, 35)
        back.mouse_filter = Control.MOUSE_FILTER_IGNORE
        back.rotation_degrees = 90.0 + _discard_turn(i)

    var badge := Label.new()
    badge.text = str(disc)
    badge.position = Vector2(25, 85)
    badge.size = Vector2(50, 70)
    badge.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    badge.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
    FoolishTheme.style_wool_label(badge, 16)
    _discard_area.add_child(badge)

func _discard_turn(i: int) -> float:
    var x := sin(42.0 + i * 1000.0) * 10000.0
    return (x - floorf(x)) * 40.0 - 20.0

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
        var role_wrap := Control.new()
        role_wrap.custom_minimum_size = Vector2(100, 40)
        var coin := TextureRect.new()
        coin.size = Vector2(40, 40)
        coin.position = Vector2(30, 0)
        coin.pivot_offset = Vector2(20, 20)
        coin.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
        coin.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
        coin.mouse_filter = Control.MOUSE_FILTER_IGNORE
        role_wrap.add_child(coin)
        _coins[s] = coin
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
                if card_key != "" and _hand_slides.has(card_key):
                    return _hand_box.global_position + (_hand_slides[card_key]["to"] as Vector2) + Vector2(25, 35)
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
    var s_hand := str(pa["veiled_cards"])
    var s_ring := str(pa["hand"])
    var s_row := str(pa["battles"])
    if s_deck != _sig_deck:
        _sig_deck = s_deck
        _render_deck(ts)
    if s_disc != _sig_disc:
        _sig_disc = s_disc
        _render_discard()
    if s_hand != _sig_hand:
        _sig_hand = s_hand
        _render_hand(ts, st)
    if s_row != _sig_row:
        _sig_row = s_row
        _sync_row(pa["battles"], ts)
    if s_ring != _sig_ring:
        _sig_ring = s_ring
        _render_player_ring(st)
    if bool(pa["done"]) and not bool(pa["deck_lifted"]):
        _plan_active = false
        _plan_state = {}
        _sig_deck = ""; _sig_disc = ""; _sig_hand = ""; _sig_ring = ""; _sig_row = ""

func _process(delta: float) -> void:
    if _plan_active:
        _plan_elapsed_ms += delta * 1000.0
        _apply_plan_at(int(_plan_elapsed_ms))
    _move_cells(delta)
    _move_hand(delta)
    _draw_roles(delta)
    _follow_drag()
    var keys := GameSession.key(-1, 0, [])
    if not keys.is_empty() and (keys["cursor"] >= 0 or _keys.get("cursor", -1) >= 0):
        _keys_layer.queue_redraw()
    _keys = keys
    if _active_flights.is_empty():
        if not _plan_active:
            _leave_when_over()
        return
    var keep: Array[Dictionary] = []
    for fl in _active_flights:
        fl["elapsed"] = float(fl["elapsed"]) + delta
        var t: float = float(fl["elapsed"]) - float(fl["start_s"])
        if t < 0.0:
            keep.append(fl)
            continue
        if not fl["open"]:
            fl["open"] = true
            _open_step(fl)
        var u := clampf(t / float(fl["dur_s"]), 0.0, 1.0)
        for g in fl["ghosts"]:
            if u >= 1.0:
                g["node"].queue_free()
            else:
                _pose_flight(g, _ease_flight(u))
        if u < 1.0:
            keep.append(fl)
    _active_flights = keep
    if _active_flights.is_empty():
        _plan_active = false
        _plan_state = {}
        _sig_deck = ""; _sig_disc = ""; _sig_hand = ""; _sig_ring = ""; _sig_row = ""
        _refresh_from_kernel()

# GameView.tsx: the results take the place of the board when its last card is down.
func _leave_when_over() -> void:
    if _left or not GameSession.is_online or not GameSession.finish().get("over", false):
        return
    _left = true
    _on_anim_cues_received([{"strikes": [GameSession.finish(true)["strike"]]}])
    get_tree().change_scene_to_file("res://scenes/WinScreen.tscn")

# RoleCoin.tsx, RoleFlightsLayer.tsx: the kernel says which mark, how wide, and how far.
func _draw_roles(delta: float) -> void:
    var flying := _plan_active or not _active_flights.is_empty()
    var r := GameSession.roles_at(int(_plan_elapsed_ms) if flying else -1, delta)
    if r.is_empty():
        return
    var faces: Array = [null, _tex_shield, _tex_sword_lead, _tex_sword_white, _tex_check]
    for s in range(r["coins"].size()):
        if _coins.has(s) and is_instance_valid(_coins[s]):
            _show_mark(_coins[s], faces, r["coins"][s]["mark"], Vector2(r["coins"][s]["width"], 1.0))
    for i in range(_role_flights.size()):
        var node := _role_flights[i]
        node.visible = i < r["flights"].size()
        if not node.visible:
            continue
        var f: Dictionary = r["flights"][i]
        var p: float = r["way"]
        var from: Vector2 = _coin_center(f["from"])
        var to: Vector2 = _coin_center(f["to"])
        var arc := minf(56.0, from.distance_to(to) * 0.28)
        node.position = from.lerp(to, p) - Vector2(20, 20 + 2.0 * p * (1.0 - p) * arc) - _flight_layer.global_position
        node.rotation = TAU * p
        _show_mark(node, faces, f["mark"], Vector2.ONE * (1.0 + 0.45 * (1.0 - absf(p - 0.5) * 2.0)))
    if not r["strike"].is_empty():
        _on_anim_cues_received([{"strikes": [r["strike"]]}])

# RoleMark.tsx: the shield is 33 px, the swords 40 px, the check 26 px, in a box of 40 px.
func _show_mark(node: TextureRect, faces: Array, mark: int, at_scale: Vector2) -> void:
    node.texture = faces[mark]
    node.scale = at_scale * [1.0, 33.0, 40.0, 40.0, 26.0][mark] / 40.0

func _coin_center(seat: int) -> Vector2:
    return _coins[seat].get_parent().global_position + Vector2(50, 20) if _coins.has(seat) else size * 0.5

# DragContext.tsx: over the hand a drag moves the card in the hand, and above it the card
# follows the pointer.
func _in_hand_area(y: float) -> bool:
    return y >= _hand_box.global_position.y - 70.0

func _follow_drag() -> void:
    if not get_viewport().gui_is_dragging():
        _drag_last_swap_key = ""
        return
    var data: Variant = get_viewport().gui_get_drag_data()
    if data is Dictionary and is_instance_valid(data.get("ghost")):
        data["ghost"].visible = not _in_hand_area(get_global_mouse_position().y)

func _on_dragged_over_hand(data: Dictionary, card: Dictionary) -> void:
    if int(data["suit"]) == card["suit"] and int(data["value"]) == card["value"]:
        return
    var ckey := "%d-%d" % [int(card["suit"]), int(card["value"])]
    if ckey == _drag_last_swap_key and float(_hand_slides.get(ckey, {}).get("dur", 0.0)) > 0.0:
        return
    if GameSession.hand_swap(data, card):
        _drag_last_swap_key = ckey
        _order_timer.start()
        _show_hand_order()

func _show_hand_order() -> void:
    _snap["viewer_hand"] = GameSession.get_snapshot()["viewer_hand"]
    _render_hand(int(_snap["trump_suit"]), int(_snap["status"]))

const KEYS := {KEY_LEFT: 0, KEY_RIGHT: 1, KEY_UP: 2, KEY_DOWN: 3, KEY_SHIFT: 4}    # key_play.h

func _input(event: InputEvent) -> void:
    if not (event is InputEventKey and event.pressed and KEYS.has(event.keycode)):
        return
    if get_viewport().gui_get_focus_owner() is LineEdit:
        return
    var mods := (1 if event.shift_pressed else 0) | (2 if event.meta_pressed else 0) | (4 if event.ctrl_pressed or event.alt_pressed else 0)
    var r := GameSession.key(KEYS[event.keycode], mods, _selected_cards)
    if r.is_empty() or r["act"] == 0:
        return
    get_viewport().set_input_as_handled()
    _keys_layer.queue_redraw()
    match int(r["act"]):
        2: _on_hand_clicked(r["cards"][0])
        3: _show_hand_order()
        4: _play_cards(r["cards"], r["target"])
        5: _on_pill_pickup()
        6: _on_pill_good()

# KeyboardPlayMode.tsx: a black line under the card at the cursor; a red arrow to the target.
func _draw_keys() -> void:
    var hand: Array = _snap.get("viewer_hand", [])
    var at := int(_keys.get("cursor", -1))
    if at < 0 or at >= hand.size():
        return
    var node: Control = _hand_nodes.get("%d-%d" % [hand[at]["suit"], hand[at]["value"]])
    if node == null or not node.visible:
        return
    var o := _keys_layer.global_position
    var card := Rect2(node.global_position - o, node.size)
    var line := StyleBoxFlat.new()
    line.bg_color = Color("#111111")
    line.set_corner_radius_all(2)
    line.shadow_color = Color(1, 1, 1, 0.7)
    line.shadow_size = 4
    _keys_layer.draw_style_box(line, Rect2(card.position.x + card.size.x * 0.15, card.end.y + 4.0, card.size.x * 0.7, 3.0))
    if not _keys["aims"]:
        return
    var red := Color("#ff2d2d")
    var from := Vector2(card.get_center().x, card.position.y)
    var to := Vector2.ZERO
    if int(_keys["aim"]) >= 0:
        for key in _cells:
            if _cells[key]["idx"] == int(_keys["aim"]):
                to = _cells_root.global_position + _cells[key]["root"].position - o
        var frame := StyleBoxFlat.new()
        frame.draw_center = false
        frame.border_color = red
        frame.set_border_width_all(3)
        frame.set_corner_radius_all(8)
        _keys_layer.draw_style_box(frame, Rect2(to - Vector2(29.5, 39.5), Vector2(59, 79)))
        _keys_layer.draw_line(from, to, red, 3.0, true)
    else:
        var box := Rect2(_cells_root.global_position - o, Vector2.ZERO)
        for key in _cells:
            box = box.merge(Rect2(_cells_root.global_position - o + _cells[key]["root"].position - Vector2(30, 40), Vector2(60, 80)))
        to = Vector2(box.end.x + 46.0, box.get_center().y)
        _keys_layer.draw_dashed_line(from, to, red, 3.0, 7.0)
        var r := Rect2(to - Vector2(26, 36), Vector2(52, 72))
        var corners := [r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]
        for i in range(4):
            _keys_layer.draw_dashed_line(corners[i], corners[(i + 1) % 4], red, 3.0, 6.0)
        _keys_layer.draw_string(FoolishTheme._get_ui_font_black(), to + Vector2(-26, 54), "PASS", HORIZONTAL_ALIGNMENT_CENTER, 52, 13, red)
    var way := (to - from).normalized()
    var side := way.orthogonal() * 12.0
    _keys_layer.draw_colored_polygon(PackedVector2Array([to + way * 6.0, to - way * 27.0 + side, to - way * 27.0 - side]), red)

func _on_anim_plan_received(steps: Array) -> void:
    if _flight_layer == null:
        return
    # A plan that comes before the last one ended: its cards are down.
    for fl in _active_flights:
        for g in fl["ghosts"]:
            g["node"].queue_free()
    _active_flights.clear()
    _hand_was.clear()
    for key in _hand_nodes:
        if is_instance_valid(_hand_nodes[key]):
            _hand_was[key] = _hand_nodes[key].global_position + Vector2(25, 35)
    # The hand and the trump are those of the new board: the plan veils each card until it
    # lands. The roles stay as they were until the flights end.
    var board := GameSession.get_snapshot()
    for key in ["viewer_hand", "trump_suit"]:
        if board.has(key):
            _snap[key] = board[key]
    for st in steps:
        if int(st["duration_ms"]) <= 0 or st["cards"].is_empty():
            continue    # a pause, or the shield moves: nothing flies
        _active_flights.append({"step": st, "start_s": int(st["start_ms"]) / 1000.0, "dur_s": int(st["duration_ms"]) / 1000.0,
            "elapsed": 0.0, "open": false, "ghosts": []})
    if _active_flights.is_empty():
        _refresh_from_kernel()
        return
    _plan_active = true
    _plan_elapsed_ms = 0.0
    _sig_deck = ""; _sig_disc = ""; _sig_hand = ""; _sig_ring = ""; _sig_row = ""
    _apply_plan_at(0)
    _render_actions(int(board.get("status", 1)))

# The cards of a step leave now: each from where it lies to where it will lie, both read off
# the table as it is drawn at this moment (flightGeometry.ts).
func _open_step(fl: Dictionary) -> void:
    var st: Dictionary = fl["step"]
    var cards: Array = st["cards"]
    var from: int = int(st["from"])
    var to: int = int(st["to"])
    var seat: int = int(st["seat"])
    var trump_suit: int = int(_snap.get("trump_suit", -1))
    var mine := seat == _my_seat()
    if to == LOC_HAND and mine:
        _render_hand(trump_suit, int(_snap.get("status", 1)))    # the cards in the air get their slots
    for i in range(cards.size()):
        var cs: int = int(cards[i]["suit"])
        var cv: int = int(cards[i]["value"])
        var leaves := from
        # The trump is the last card of the draw that takes it, and everybody sees it.
        if i == cards.size() - 1 and int(_plan_state.get("trump_flight_suit", -1)) >= 0:
            cs = int(_plan_state["trump_flight_suit"])
            cv = int(_plan_state["trump_flight_val"])
            leaves = LOC_FLIPPED
        var back := cs < 0 or cv < 1
        var key := "%d-%d" % [cs, cv]
        var a := {"at": _anchor_for_loc(leaves, seat), "angle": 0.0}
        if leaves == LOC_TABLE:
            a = _spot_on_table(key, a)
        elif leaves == LOC_HAND and mine:
            if _hand_was.has(key):
                a["at"] = _hand_was[key]
            if _hand_nodes.has(key) and is_instance_valid(_hand_nodes[key]):
                _hand_nodes[key].visible = false
        var b := {"at": _anchor_for_loc(to, seat, key), "angle": 0.0}
        var exact := to == LOC_HAND and mine and _hand_nodes.has(key)
        if to == LOC_TABLE:
            var lands := key
            if st["has_target"]:
                lands = "%d-%d" % [int(st["target_suit"]), int(st["target_val"])]
            exact = _cells.has(lands)
            if exact:
                var tilt := COVER_TURN if st["has_target"] else 0.0
                b = {"at": _cells_root.global_position + _cells[lands]["to"] + _turned_center(tilt), "angle": tilt}
        # Backs fly as one pile; the faces that share a place lie a little apart.
        if back:
            a["at"] += Vector2(-1.0, -2.0) * float(i)
            b["at"] += Vector2(-1.0, -2.0) * float(i)
        elif not exact:
            b["at"] += Vector2(3.0, 3.0) * float(i)
        var node := CARD_SCENE.instantiate()
        node.draggable = false
        node.hover_lift_enabled = false
        node.accept_cover_drop = false
        _flight_layer.add_child(node)
        node.mouse_filter = Control.MOUSE_FILTER_IGNORE
        node.setup(maxi(0, cs), maxi(1, cv), back, not back and cs == trump_suit)
        node.pivot_offset = Vector2(25, 35)
        var g := {"node": node, "from": a, "to": b}
        fl["ghosts"].append(g)
        _pose_flight(g, 0.0)

# FlightCard.tsx: the card grows from 1.5 to 1.8 and turns to the angle it lands at.
func _pose_flight(g: Dictionary, p: float) -> void:
    var node: Control = g["node"]
    node.position = (g["from"]["at"] as Vector2).lerp(g["to"]["at"], p) - Vector2(25, 35) - _flight_layer.global_position
    node.rotation = lerpf(g["from"]["angle"], g["to"]["angle"], p)
    node.scale = Vector2.ONE * (1.5 + p * 0.3)
    node.set_flight_progress(p)

# The middle of a card turned by `angle` about its bottom edge, from the middle of its cell.
func _turned_center(angle: float) -> Vector2:
    return Vector2(sin(angle) * 35.0, 35.0 - cos(angle) * 35.0)

func _spot_on_table(key: String, otherwise: Dictionary) -> Dictionary:
    for atk_key in _cells:
        var cell: Dictionary = _cells[atk_key]
        var middle: Vector2 = _cells_root.global_position + cell["root"].position
        if atk_key == key:
            return {"at": middle + _turned_center(cell["atk"].rotation), "angle": cell["atk"].rotation}
        if cell["def_key"] == key:
            return {"at": middle + _turned_center(COVER_TURN), "angle": COVER_TURN}
    return otherwise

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

# TableBattles.tsx: cells of 60x80, 10 px apart, in centred rows of up to 300 px.
func _render_battles(trump_suit: int, _status: int) -> void:
    var row: Array = []
    for b in _snap["battles"]:
        row.append({"atk_suit": b["atk_suit"], "atk_val": b["atk_val"], "def_suit": b["def_suit"], "def_val": b["def_val"],
            "atk_flies": false, "def_flies": false, "turned": int(b["def_suit"]) >= 0})
    _sync_row(row, trump_suit)

func _cell_place(i: int, n: int) -> Vector2:
    var rows := ceili(n / float(ROW_CELLS))
    var line := floori(i / float(ROW_CELLS))
    var here := mini(ROW_CELLS, n - line * ROW_CELLS)
    return Vector2((i % ROW_CELLS - (here - 1) * 0.5) * 70.0, (line - (rows - 1) * 0.5) * 90.0)

# Makes the table show `row`. A cell that was there slides to its new place, and an attack
# turns, on the curve and in the time of the flight that causes it.
func _sync_row(row: Array, trump_suit: int) -> void:
    var dur := 0.0
    for fl in _active_flights:
        if _plan_active and float(fl["start_s"]) * 1000.0 <= _plan_elapsed_ms:
            dur = maxf(dur, float(fl["dur_s"]))
    var gone := _cells.duplicate()
    for i in range(row.size()):
        var b: Dictionary = row[i]
        var key := "%d-%d" % [int(b["atk_suit"]), int(b["atk_val"])]
        var place := _cell_place(i, row.size())
        var turn := -COVER_TURN if b["turned"] else 0.0
        if not _cells.has(key):
            var root := Control.new()
            root.mouse_filter = Control.MOUSE_FILTER_IGNORE
            root.position = place
            _cells_root.add_child(root)
            var fresh := {"root": root, "atk": _table_card(root, b["atk_suit"], b["atk_val"], trump_suit), "def": null, "def_key": "",
                "idx": i, "from": place, "to": place, "turn_from": turn, "turn_to": turn, "t": 0.0, "dur": 0.0}
            fresh["atk"].rotation = turn
            fresh["atk"].card_dropped_on_me.connect(func(data, _target): _do_cover_target(fresh["idx"], int(b["atk_suit"]), int(b["atk_val"]), int(data["suit"]), int(data["value"])))
            fresh["atk"].card_clicked.connect(func(_n): _try_cover_selected(fresh["idx"], int(b["atk_suit"]), int(b["atk_val"])))
            _cells[key] = fresh
        gone.erase(key)
        var cell: Dictionary = _cells[key]
        cell["idx"] = i
        if cell["to"] != place or cell["turn_to"] != turn:
            cell["from"] = cell["root"].position
            cell["turn_from"] = cell["atk"].rotation
            cell["to"] = place
            cell["turn_to"] = turn
            cell["t"] = 0.0
            cell["dur"] = dur
        var covered := int(b["def_suit"]) >= 0
        if covered and cell["def"] == null:
            cell["def"] = _table_card(cell["root"], b["def_suit"], b["def_val"], trump_suit)
            cell["def"].rotation = COVER_TURN
            cell["def_key"] = "%d-%d" % [int(b["def_suit"]), int(b["def_val"])]
        elif not covered and cell["def"] != null:
            cell["def"].queue_free()
            cell["def"] = null
            cell["def_key"] = ""
        if covered:
            cell["def"].visible = not b["def_flies"]
        cell["atk"].visible = not b["atk_flies"]
        cell["atk"].accept_cover_drop = not covered and int(_snap.get("status", 0)) == 1 and int(_snap["defender"]) == _my_seat()
    for key in gone:
        gone[key]["root"].queue_free()
        _cells.erase(key)
    _move_cells(0.0)

func _table_card(root: Control, card_suit: int, card_value: int, trump_suit: int) -> Control:
    var node := CARD_SCENE.instantiate()
    root.add_child(node)
    node.setup(card_suit, card_value, false, card_suit == trump_suit)
    node.position = Vector2(-25, -35)
    node.pivot_offset = Vector2(25, 70)
    return node

func _move_cells(delta: float) -> void:
    for key in _cells:
        var cell: Dictionary = _cells[key]
        cell["t"] += delta
        var p := 1.0 if cell["t"] >= cell["dur"] else _ease_flight(cell["t"] / cell["dur"])
        cell["root"].position = (cell["from"] as Vector2).lerp(cell["to"], p)
        cell["atk"].rotation = lerpf(cell["turn_from"], cell["turn_to"], p)

func _move_hand(delta: float) -> void:
    for key in _hand_slides:
        if not _hand_nodes.has(key) or not is_instance_valid(_hand_nodes[key]):
            continue
        var sl: Dictionary = _hand_slides[key]
        if sl["dur"] <= 0.0:
            continue
        sl["t"] = float(sl["t"]) + delta
        var p := 1.0 if sl["t"] >= sl["dur"] else _ease_flight(sl["t"] / sl["dur"])
        (_hand_nodes[key] as Control).position = (sl["from"] as Vector2).lerp(sl["to"], p)
        if p >= 1.0:
            sl["dur"] = 0.0

# Exact kernel hand_layout.h slots (matching handShape.tsx 1:1, bottom-anchored).
# Existing cards slide smoothly to their new slots instead of snapping when cards leave or arrive.
func _render_hand(trump_suit: int, status: int) -> void:
    var raw_hand: Array = _snap["viewer_hand"]
    var kernel_veiled: Dictionary = {}
    if _plan_active and not _plan_state.is_empty():
        for vc in _plan_state.get("veiled_cards", []):
            kernel_veiled["%d-%d" % [int(vc["suit"]), int(vc["value"])]] = true
    var landing: Dictionary = {}
    var in_air: Dictionary = {}
    for fl in _active_flights:
        if not fl["open"]:
            continue
        if int(fl["step"]["to"]) == LOC_HAND and int(fl["step"]["seat"]) == _my_seat():
            # The kernel's veil says when each of these cards is in my hand.
            for c in fl["step"]["cards"]:
                landing["%d-%d" % [int(c["suit"]), int(c["value"])]] = true
            continue
        for g in fl["ghosts"]:
            if is_instance_valid(g["node"]) and not g["node"].is_queued_for_deletion() and not g["node"].face_down:
                in_air["%d-%d" % [g["node"].suit, g["node"].value]] = true
    var visible_hand: Array[Dictionary] = []
    for card in raw_hand:
        var ckey := "%d-%d" % [int(card["suit"]), int(card["value"])]
        if not kernel_veiled.has(ckey) or landing.has(ckey):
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

    var gone := _hand_nodes.duplicate()
    var slots: Array = lay.get("slots", [])
    for i in range(visible_hand.size()):
        var card: Dictionary = visible_hand[i]
        var ckey := "%d-%d" % [int(card["suit"]), int(card["value"])]
        var sl_rect: Rect2 = slots[i] if i < slots.size() else Rect2(Vector2.ZERO, Vector2(50, 70))
        var node: Control
        if _hand_nodes.has(ckey) and is_instance_valid(_hand_nodes[ckey]):
            node = _hand_nodes[ckey]
            gone.erase(ckey)
            node.draggable = (status == 1)
            node.custom_minimum_size = sl_rect.size
            node.size = sl_rect.size
            var prev_to: Vector2 = _hand_slides[ckey]["to"] if _hand_slides.has(ckey) else node.position
            if not prev_to.is_equal_approx(sl_rect.position):
                _hand_slides[ckey] = {"from": node.position, "to": sl_rect.position, "t": 0.0, "dur": HAND_SLIDE_S}
        else:
            node = CARD_SCENE.instantiate()
            node.draggable = (status == 1)
            node.in_hand = true
            node.hover_lift_enabled = true
            _hand_box.add_child(node)
            node.position = sl_rect.position
            node.custom_minimum_size = sl_rect.size
            node.size = sl_rect.size
            node.setup(card["suit"], card["value"], false, card["suit"] == trump_suit)
            var c_copy := {"suit": int(card["suit"]), "value": int(card["value"])}
            node.card_clicked.connect(func(_n): _on_hand_clicked(c_copy))
            node.card_dragged_over_me.connect(func(data, _n): _on_dragged_over_hand(data, c_copy))
            _hand_nodes[ckey] = node
            _hand_slides[ckey] = {"from": sl_rect.position, "to": sl_rect.position, "t": 0.0, "dur": 0.0}
        _hand_box.move_child(node, i)
        # visibility switches at once (ActionButtons.tsx: visibility 0s)
        node.visible = not kernel_veiled.has(ckey) and not in_air.has(ckey)
        node.set_selected(_is_card_selected(int(card["suit"]), int(card["value"])))

    for gkey in gone:
        if is_instance_valid(gone[gkey]):
            gone[gkey].queue_free()
        _hand_nodes.erase(gkey)
        _hand_slides.erase(gkey)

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
    if _in_hand_area(get_global_mouse_position().y):
        return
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
