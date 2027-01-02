extends Control

# TableScene.gd - The table, drawn as the website draws it (GameDisplay.tsx and its parts).
# The kernel says what lies where, what a gesture means, what flies and when, and what
# sounds. The numbers here are the website's CSS px.

const FoolishTheme := preload("res://scripts/ui/FoolishTheme.gd")
const WebStyle := preload("res://scripts/ui/WebStyle.gd")
const WebText := preload("res://scripts/ui/WebText.gd")
const WebWood := preload("res://scripts/ui/WebWood.gd")
const WebPage := preload("res://scripts/ui/WebPage.gd")
const CardNode := preload("res://scripts/game/CardNode.gd")
const CARD_SCENE := preload("res://scenes/CardNode.tscn")

const COVER_TURN := PI / 16.0     # TableBattles.tsx COVER_ROTATION
const ROW_CELLS := 3              # cells of 60 px, margins of 5 and gaps of 10 in 300 px
const CELL_STEP := Vector2(80, 100)
const LOC_HAND := 1               # evwire.h EVW_LOC_*
const LOC_TABLE := 2
const LOC_FLIPPED := 4
const HAND_SLIDE_S := 0.10
const ORDER_WAIT := 5.0           # how long a new order of my hand rests before it is saved
const NOTICE_S := 4.0
const PLAN_END := 1 << 30         # ms: every step of a plan is down
const DRAG_LABEL_H := 30.0        # a line of 14 px with an emoji is 22 px high
const SUIT_ICONS := ["♠️", "♥️", "♣️", "♦️"]
const AIM := Color("#d29002")     # a place where the dragged card would go

const SWORD := '<g transform="rotate(45 12 12)"><path d="M12 1.2 L13.6 5.5 L13.6 14.3 L18 14.3 L18 16.6 L13.1 16.6 L13.1 19.6 L10.9 19.6 L10.9 16.6 L6 16.6 L6 14.3 L10.4 14.3 L10.4 5.5 Z" fill="FILL" stroke="#101014" stroke-width="1.6" stroke-linejoin="round"/><circle cx="12" cy="20.6" r="2" fill="FILL" stroke="#101014" stroke-width="1.6"/></g>'
const SHIELD := '<path d="M12 1.5 Q15.5 5 21 5.5 Q21 15.5 12 22.5 Q3 15.5 3 5.5 Q8.5 5 12 1.5 Z" fill="#FFFFFF" stroke="#101014" stroke-width="1.6" stroke-linejoin="round"/>'

# ActionButtons.tsx COLUMN: the order, the seed and the label of each button.
const PILLS := [[GameSession.PILL_ATTACK, 0.25, "attack"], [GameSession.PILL_COVER, 0.45, "cover"],
    [GameSession.PILL_PASS, 0.35, "pass"], [GameSession.PILL_PICKUP, 0.15, "pickup"], [GameSession.PILL_GOOD, 0.85, "good"]]
const PILL_OF_MOVE := [GameSession.PILL_ATTACK, GameSession.PILL_COVER, GameSession.PILL_PASS]    # by MOVE_*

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


var _selected_cards: Array = []
var _snap: Dictionary = {}

# What lies under the vignette, from below, and then what lies over it.
var _under: Control
var _zones: Control                            # where a dragged card would go
var _ring: Control
var _piles: Control                            # the stock and the discards
var _cells_root: Control                       # its origin is the middle of the table
var _pill_box: Control
var _hand_box: Control
var _watching: Control
var _corners: Control                          # the buttons in the corners
var _drag_layer: Control
var _keys_layer: Control
var _flight_layer: Control
var _toast: Control

var _deck := {"pile": 0, "badge": 0, "lifted": false, "discard": 0}
var _flipped: Control
var _trump_icon: Control
var _seats: Array[Dictionary] = []             # {at, name, label, fan, cards} of each seat
var _coins: Dictionary = {}                    # seat -> the mark over it
var _role_flights: Array[TextureRect] = []     # the shield and the lead sword in the air
var _pill_buttons: Dictionary = {}
var _pressed: Dictionary = {}                  # the buttons of moves that the server has not answered
var _armed := 0                                # the buttons that the last board allowed

var _hand_nodes: Dictionary = {}
var _hand_slides: Dictionary = {}
var _hand_lift: float = 0.0
var _hand_was: Dictionary = {}                 # where each card of my hand lay when the plan came
var _cells: Dictionary = {}                    # attack card -> its cell on the table
var _row_now: Array = []

var _active_flights: Array[Dictionary] = []    # the steps of the plan that fly cards and have not landed
var _plan_active: bool = false
var _plan_elapsed_ms: float = 0.0
var _plan_state: Dictionary = {}
var _sig_deck: String = ""
var _sig_disc: String = ""
var _sig_hand: String = ""
var _sig_ring: String = ""
var _sig_row: String = ""

var _drag: Dictionary = {}                     # {card, from, at, moved, out, swapped}, {} for none
var _aim: Dictionary = {}                      # what the dragged cards would do here (play_info)
var _keys: Dictionary = {}
var _order_timer: Timer
var _left := false

func _layer(parent: Control, draws: Callable = Callable()) -> Control:
    var c := Control.new()
    c.set_anchors_preset(Control.PRESET_FULL_RECT)
    c.mouse_filter = Control.MOUSE_FILTER_IGNORE
    if draws.is_valid():
        c.draw.connect(draws)
    parent.add_child(c)
    return c

func _ready() -> void:
    for blur in [4.0, 8.0, 12.0, 16.0, 20.0]:
        WebStyle.box_shadow(blur, 0.4)    # made now, so that the first flight does not wait
    var wool := TextureRect.new()
    wool.set_anchors_preset(Control.PRESET_FULL_RECT)
    wool.mouse_filter = Control.MOUSE_FILTER_IGNORE
    add_child(wool)
    FoolishTheme.apply_wool_bg(wool)
    wool.texture = load("res://assets/wool_weave.png")
    var vignette := ColorRect.new()
    vignette.material = wool.material
    vignette.material.set_shader_parameter("over", true)
    wool.material = null
    vignette.set_anchors_preset(Control.PRESET_FULL_RECT)
    vignette.mouse_filter = Control.MOUSE_FILTER_IGNORE

    _under = _layer(self)
    _flipped = CARD_SCENE.instantiate()
    _flipped.mouse_filter = Control.MOUSE_FILTER_IGNORE
    _flipped.visible = false
    _under.add_child(_flipped)
    _trump_icon = WebText.new()
    _trump_icon.visible = false
    _under.add_child(_trump_icon)
    _ring = _layer(_under)
    _zones = _layer(_under, _draw_zones)
    add_child(vignette)
    _piles = _layer(self, _draw_piles)
    _piles.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
    _cells_root = Control.new()
    _cells_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
    add_child(_cells_root)
    _pill_box = _layer(self)
    _hand_box = Control.new()
    _hand_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
    add_child(_hand_box)
    _watching = WebText.new()
    add_child(_watching)
    _corners = _layer(self)
    _keys_layer = _layer(self, _draw_keys)
    _drag_layer = _layer(self)
    _toast = _layer(self)
    _flight_layer = _layer(self)
    for _i in range(2):
        var mark := _mark()
        mark.visible = false
        _flight_layer.add_child(mark)
        _role_flights.append(mark)

    _order_timer = Timer.new()
    _order_timer.one_shot = true
    _order_timer.wait_time = ORDER_WAIT
    _order_timer.timeout.connect(GameSession.save_hand_order)
    add_child(_order_timer)
    var poll := Timer.new()
    poll.wait_time = 0.5
    poll.timeout.connect(_on_poll)
    add_child(poll)
    poll.start()

    SteamManager.achievement_unlocked.connect(_on_achievement_unlocked)
    GameSession.anim_plan_received.connect(_on_anim_plan_received)
    GameSession.anim_cues_received.connect(_on_anim_cues_received)
    GameSession.round_was_over.connect(func(): _notice(I18n.t("staleRoundReject")))
    I18n.language_changed.connect(func(_code: String): _build_labels())
    resized.connect(_on_resized)
    _build_labels()

func _on_resized() -> void:
    _build_corners()
    _seats.clear()
    _sig_ring = ""
    _refresh_from_kernel()

func _build_labels() -> void:
    _build_corners()
    for c in _pill_box.get_children():
        c.queue_free()
    for p in PILLS:
        var b := WebWood.new()
        _pill_box.add_child(b)
        b.setup(Rect2(0, 0, 60, 40), p[1], 2, _on_pill.bind(p[0]))
        b.steady = true
        b.clip_contents = false
        b.visible = false
        var words := Control.new()
        words.position = Vector2(2, 2)
        words.size = Vector2(56, 36)
        words.clip_contents = true
        words.mouse_filter = Control.MOUSE_FILTER_IGNORE
        b.add_child(words)
        var lines := WebText.wrap(I18n.t(p[2]), 12, 700, 44, WebStyle.ARIAL)
        for i in range(lines.size()):
            var line := WebText.new().add(lines[i], 12, 700, WebStyle.BLACK, [], WebStyle.ARIAL)
            words.add_child(line)
            line.place(Vector2(28 - line.text_size.x / 2.0, 18 + (i - lines.size() / 2.0) * line.text_size.y))
        _pill_buttons[p[0]] = b
    _watching.clear()
    _watching.add(I18n.t("spectating"), 18, 400, WebStyle.WHITE)
    _seats.clear()
    _sig_ring = ""
    _refresh_from_kernel()

func _build_corners() -> void:
    for c in _corners.get_children():
        _corners.remove_child(c)
        c.queue_free()
    var back := WebWood.new()
    back.name = "BackButton"
    _corners.add_child(back)
    back.setup(Rect2(10, 10, 44, 44), 0.2, 2, _on_back_pressed)
    back.add_child(WebText.new().add("<", 28, 700, WebStyle.BLACK, [], WebStyle.ARIAL).place(Vector2(13.81, 6)))
    var sound := WebWood.new()
    sound.name = "SoundButton"
    _corners.add_child(sound)
    sound.setup(Rect2(size.x - 54, 10, 44, 44), 0.7, 2, _on_sound_pressed)
    var speaker := TextureRect.new()
    speaker.name = "Speaker"
    speaker.position = Vector2(9, 9)
    speaker.mouse_filter = Control.MOUSE_FILTER_IGNORE
    sound.add_child(speaker)
    _show_speaker()

func _show_speaker() -> void:
    _corners.get_node("SoundButton/Speaker").texture = WebStyle.svg(
        WebPage.SPEAKER_OFF if AudioManager.muted else WebPage.SPEAKER_ON, Vector2(24, 24), Vector2(26, 26))

func _on_sound_pressed() -> void:
    AudioManager.toggle_muted()
    _show_speaker()

func _on_back_pressed() -> void:
    get_tree().change_scene_to_file("res://scenes/Dashboard.tscn")

func _my_seat() -> int:
    return int(_snap.get("viewer_seat", 0))

func _on_poll() -> void:
    if _active_flights.is_empty() and await GameSession.poll_server_game() and _active_flights.is_empty():
        _refresh_from_kernel()

func _forget_drawn() -> void:
    _sig_deck = ""; _sig_disc = ""; _sig_hand = ""; _sig_ring = ""; _sig_row = ""

func _refresh_from_kernel() -> void:
    _snap = GameSession.get_snapshot()
    if _snap.is_empty():
        return
    # While cards fly, the plan says what lies where.
    if _plan_active:
        _forget_drawn()
        _apply_plan_at(int(_plan_elapsed_ms))
    else:
        GameSession.plan_at(PLAN_END)    # the buttons are those of the last board from now on
        _render_hand()    # first: the ring and the buttons stand on its height
        _render_deck()
        _render_discard()
        _render_player_ring()
        _render_battles()
    _render_actions()

# ---- the piles -----------------------------------------------------------------------

# DeckAndFlipped.tsx: the stock lies across the trump, and a stock that is in the air for
# the deal is 1.5 times as large.
func _render_deck() -> void:
    var flying := _plan_active and not _plan_state.is_empty()
    var from: Dictionary = _plan_state if flying else _snap
    _deck["pile"] = int(from["deck_pile"]) if flying or _snap["show_deck_pile"] else 0
    _deck["badge"] = int(from["deck_badge"])
    _deck["lifted"] = flying and bool(_plan_state["deck_lifted"])
    var card := Vector2i(_snap["trump_card_suit"], _snap["trump_card_value"])
    var shows: bool = _snap["show_flipped_card"]
    if flying:
        card = Vector2i(_plan_state["flipped_suit"], _plan_state["flipped_val"])
        shows = true
    _flipped.visible = shows and card.x >= 0 and card.y >= 1
    _flipped.position = _flipped_spot() - Vector2(25, 35)
    if _flipped.visible:
        _flipped.setup(card.x, card.y)
    var suit := int(_snap["trump_suit"])
    _trump_icon.visible = bool(from["show_trump_icon"]) and not _flipped.visible and suit in range(4)
    if _trump_icon.visible:
        _trump_icon.clear()
        _trump_icon.add(SUIT_ICONS[suit], 64, 400, WebStyle.BLACK)
        _trump_icon.place(Vector2(50 - _trump_icon.text_size.x / 2.0, 85 + 32 - _trump_icon.text_size.y / 2.0))
    _piles.queue_redraw()

func _flipped_spot() -> Vector2:
    return Vector2(50, 160 if _snap.get("show_deck_spot", false) else 120)

func _render_discard() -> void:
    _deck["discard"] = int(_plan_state["discard"] if _plan_active and not _plan_state.is_empty() else _snap["discard_count"])
    _piles.queue_redraw()

func _draw_piles() -> void:
    var k := 1.5 if _deck["lifted"] else 1.0
    for i in range(_deck["pile"]):
        CardNode.draw_back(_piles, Vector2(50, 120) + Vector2(-1, -2) * k * i, CardNode.CARD_SIZE * k, PI / 2.0)
    for i in range(_deck["discard"]):
        CardNode.draw_back(_piles, Vector2(size.x - 50, 120), CardNode.CARD_SIZE, PI / 2.0 + deg_to_rad(_discard_turn(i)))
    _piles.draw_set_transform(Vector2.ZERO)
    _count(_piles, 0, _deck["badge"] if _deck["pile"] > 0 else 0, 16, Rect2(25, 85, 50, 70))
    _count(_piles, 1, _deck["discard"], 16, Rect2(size.x - 75, 85, 50, 70))

# The number on a pile or on a seat's cards: child `i` of `on`.
func _count(on: Control, i: int, n: int, px: int, r: Rect2) -> void:
    while on.get_child_count() <= i:
        on.add_child(WebText.new())
    var t := on.get_child(i)
    t.visible = n > 0
    if n > 0 and (t.get_meta("n", 0) != n or t.get_meta("r", Rect2()) != r):
        t.set_meta("n", n)
        t.set_meta("r", r)
        t.clear()
        t.add(str(n), px, 700, WebStyle.WHITE, WebStyle.SHADOW_DARK)
        t.center_in(r)

# CardBack.tsx getRandomRotation: each discard lies at its own angle.
func _discard_turn(i: int) -> float:
    var x := sin(42.0 + i * 1000.0) * 10000.0
    return (x - floorf(x)) * 40.0 - 20.0

# ---- the players ---------------------------------------------------------------------

# PlayerRing.tsx: my seat is at the bottom, and the others follow clockwise.
func _render_player_ring() -> void:
    var n: int = _snap["num_players"]
    if _seats.size() != n:
        _build_ring(n)
    for s in range(n):
        var seat := _seats[s]
        var turn := TAU * ((s - _my_seat() + n) % n) / n
        seat["at"] = Vector2((0.5 - sin(turn) * 0.35) * size.x, (0.5 + cos(turn) * 0.35) * size.y)
        if s == _my_seat():
            seat["at"].y -= _hand_lift
        seat["root"].position = Vector2(roundf(seat["at"].x - 50.0), floorf(seat["at"].y - 45.5))    # a browser draws a box on whole px
        var stored := str(GameSession.kernel.call("server_seat_name", s)) if GameSession.is_online else ""
        if stored != seat["name"]:
            seat["name"] = stored
            seat["label"].clear()
            seat["label"].add(GameSession.display_name(stored), 12, 400, WebStyle.WHITE, WebStyle.SHADOW_LABEL)
            seat["label"].center_in(Rect2(0, 40, 100, 16))
        var cards: int = _snap["hand_counts"][s]
        if _plan_active and s < _plan_state.get("hand", []).size():
            cards = int(_plan_state["hand"][s])
        if cards != seat["cards"]:
            seat["cards"] = cards
            seat["fan"].queue_redraw()

func _build_ring(n: int) -> void:
    for c in _ring.get_children():
        c.queue_free()
    _seats.clear()
    _coins.clear()
    for s in range(n):
        var root := Control.new()
        root.size = Vector2(100, 91)
        root.mouse_filter = Control.MOUSE_FILTER_IGNORE
        _ring.add_child(root)
        _coins[s] = _mark()
        _coins[s].position = Vector2(30, 0)
        root.add_child(_coins[s])
        var label := WebText.new()
        root.add_child(label)
        var fan := Control.new()
        fan.position = Vector2(0, 56)
        fan.size = Vector2(100, 35)
        fan.mouse_filter = Control.MOUSE_FILTER_IGNORE
        fan.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
        root.add_child(fan)
        fan.draw.connect(_draw_fan.bind(s, fan))
        _seats.append({"at": Vector2.ZERO, "root": root, "name": "-", "label": label, "fan": fan, "cards": -1})

# CardsVisual: small backs of 25 x 35 px, 10 px apart.
func _draw_fan(s: int, fan: Control) -> void:
    if s >= _seats.size():
        return
    var n := maxi(0, _seats[s]["cards"])
    for i in range(n):
        var mid := Vector2(roundf(37.5 + (i - (n - 1) / 2.0) * 10.0) + 12.5, 17.5)
        fan.draw_set_transform(Vector2.ZERO)
        fan.draw_style_box(WebStyle.box_shadow(2, 0.3), Rect2(mid - Vector2(12.5, 16.5), Vector2(25, 35)))
        CardNode.draw_back(fan, mid, Vector2(25, 35), 0.0, 3)
    fan.draw_set_transform(Vector2.ZERO)
    _count(fan, 0, n, 10, Rect2(0, 0, 100, 35))

func _mark() -> TextureRect:
    var m := TextureRect.new()
    m.size = Vector2(40, 40)
    m.pivot_offset = Vector2(20, 20)
    m.stretch_mode = TextureRect.STRETCH_KEEP_CENTERED
    m.mouse_filter = Control.MOUSE_FILTER_IGNORE
    return m

# RoleCoin.tsx, RoleFlightsLayer.tsx: the kernel says which mark, how wide, and how far.
func _draw_roles(delta: float) -> void:
    var flying := _plan_active or not _active_flights.is_empty()
    var r := GameSession.roles_at(int(_plan_elapsed_ms) if flying else -1, delta)
    if r.is_empty():
        return
    for s in range(r["coins"].size()):
        if _coins.has(s):
            _show_mark(_coins[s], r["coins"][s]["mark"], Vector2(r["coins"][s]["width"], 1.0))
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
        node.position = from.lerp(to, p) - Vector2(20, 20 + 2.0 * p * (1.0 - p) * arc)
        node.rotation = TAU * p
        _show_mark(node, f["mark"], Vector2.ONE * (1.0 + 0.45 * (1.0 - absf(p - 0.5) * 2.0)))
    if not r["strike"].is_empty():
        _on_anim_cues_received([{"strikes": [r["strike"]]}])

# RoleMark.tsx, by the kernel's mark: none, the shield, the lead sword, a sword, the check.
func _show_mark(node: TextureRect, mark: int, at_scale: Vector2) -> void:
    var px: float = [0.0, 33.0, 40.0, 40.0, 26.0][mark]
    var art: String = ["", SHIELD, SWORD.replace("FILL", "#DCBABA"), SWORD.replace("FILL", "#FFFFFF"), WebPage.CHECK][mark]
    node.texture = WebStyle.svg(art, Vector2(24, 24), Vector2(px, px)) if mark > 0 else null
    node.scale = at_scale

func _coin_center(seat: int) -> Vector2:
    return _seats[seat]["at"] - Vector2(0, 25.5) if seat < _seats.size() else size * 0.5

# ---- the cards in the air ------------------------------------------------------------

# The middle of a card that lies at a place (evwire.h EVW_LOC_*).
func _anchor_for_loc(loc: int, seat: int, card_key: String = "") -> Vector2:
    match loc:
        0:
            return Vector2(50, 120)
        3:
            return Vector2(size.x - 50, 120)
        LOC_FLIPPED:
            return _flipped_spot()
        LOC_HAND:
            if seat != _my_seat():
                return _seats[seat]["at"] + Vector2(0, 28) if seat in range(_seats.size()) else Vector2(size.x * 0.5, 110)
            if _hand_slides.has(card_key):
                return _hand_box.position + (_hand_slides[card_key]["to"] as Vector2) + Vector2(25, 35)
            return _hand_box.position + Vector2(_hand_box.size.x * 0.5, 35)
    return size * 0.5

func _apply_plan_at(elapsed_ms: int) -> void:
    var pa := GameSession.plan_at(elapsed_ms)
    if pa.is_empty():
        return
    var landed: bool = pa["landed"] != _plan_state.get("landed", -1)
    _plan_state = pa
    if landed:
        _render_actions()    # the buttons are those of the board on screen
    var s_deck := "%d:%d:%s:%d:%d" % [int(pa["deck_pile"]), int(pa["deck_badge"]), str(pa["deck_lifted"]), int(pa["flipped_suit"]), int(pa["flipped_val"])]
    var s_disc := str(int(pa["discard"]))
    var s_hand := str(pa["veiled_cards"])
    var s_ring := str(pa["hand"])
    var s_row := str(pa["battles"])
    if s_deck != _sig_deck:
        _sig_deck = s_deck
        _render_deck()
    if s_disc != _sig_disc:
        _sig_disc = s_disc
        _render_discard()
    if s_hand != _sig_hand:
        _sig_hand = s_hand
        _render_hand()
    if s_row != _sig_row:
        _sig_row = s_row
        _sync_row(pa["battles"])
    if s_ring != _sig_ring:
        _sig_ring = s_ring
        _render_player_ring()
    if bool(pa["done"]) and not bool(pa["deck_lifted"]):
        _plan_active = false
        _plan_state = {}
        _forget_drawn()

func _process(delta: float) -> void:
    if _plan_active or not _active_flights.is_empty():
        _plan_elapsed_ms += delta * 1000.0
    if _plan_active:
        _apply_plan_at(int(_plan_elapsed_ms))
    _move_cells(delta)
    _move_hand(delta)
    _draw_roles(delta)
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
        var t := (int(_plan_elapsed_ms) - int(fl["start_ms"])) / 1000.0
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
        _forget_drawn()
        _refresh_from_kernel()

# GameView.tsx: the results take the place of the board when its last card is down.
func _leave_when_over() -> void:
    if _left or not GameSession.finish().get("over", false):
        return
    _left = true
    _on_anim_cues_received([{"strikes": [GameSession.finish(true)["strike"]]}])
    get_tree().change_scene_to_file("res://scenes/WinScreen.tscn")

func _on_anim_plan_received(steps: Array) -> void:
    # A plan that comes before the last one ended: its cards are down.
    for fl in _active_flights:
        for g in fl["ghosts"]:
            g["node"].queue_free()
    _active_flights.clear()
    _hand_was.clear()
    for key in _hand_nodes:
        if is_instance_valid(_hand_nodes[key]):
            _hand_was[key] = _hand_nodes[key].position + _hand_box.position + Vector2(25, 35)
    # The hand and the trump are those of the new board: the plan veils each card until it
    # lands. The roles stay as they were until the flights end.
    var board := GameSession.get_snapshot()
    for key in ["viewer_hand", "trump_suit"]:
        if board.has(key):
            _snap[key] = board[key]
    for st in steps:
        if int(st["duration_ms"]) <= 0 or st["cards"].is_empty():
            continue    # a pause, or the shield moves: nothing flies
        _active_flights.append({"step": st, "start_ms": int(st["start_ms"]), "dur_s": int(st["duration_ms"]) / 1000.0,
            "open": false, "ghosts": []})
    if _active_flights.is_empty():
        _refresh_from_kernel()
        return
    _plan_active = true
    _plan_elapsed_ms = 0.0
    _forget_drawn()
    _apply_plan_at(0)
    _render_actions()

# The cards of a step leave now: each from where it lies to where it will lie, both read off
# the table as it is drawn at this moment (flightGeometry.ts).
func _open_step(fl: Dictionary) -> void:
    var st: Dictionary = fl["step"]
    var cards: Array = st["cards"]
    var from: int = int(st["from"])
    var to: int = int(st["to"])
    var seat: int = int(st["seat"])
    var mine := seat == _my_seat()
    if to == LOC_HAND and mine:
        _render_hand()    # the cards in the air get their slots
    var hidden := 0
    for i in range(cards.size()):
        var cs: int = int(cards[i]["suit"])
        var cv: int = int(cards[i]["value"])
        var leaves := from
        # The trump is the last card of the draw that takes it, and everybody sees it.
        if i == cards.size() - 1 and int(_plan_state.get("trump_flight_suit", -1)) >= 0:
            cs = int(_plan_state["trump_flight_suit"])
            cv = int(_plan_state["trump_flight_val"])
            leaves = LOC_FLIPPED
        if cs < 0 or cv < 1:
            hidden += 1    # they fly as one pile
            continue
        var key := "%d-%d" % [cs, cv]
        var a := {"at": _anchor_for_loc(leaves, seat), "angle": 0.0}
        if leaves == LOC_TABLE:
            a = _spot_on_table(key, a)
        elif leaves == LOC_HAND and mine:
            if _hand_was.has(key):
                a["at"] = _hand_was[key]
            if _hand_nodes.has(key):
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
                b = {"at": _cells_root.position + _cells[lands]["to"] + _turned_center(tilt), "angle": tilt}
        if not exact:
            b["at"] += Vector2(3.0, 3.0) * float(i)    # faces that share a place lie a little apart
        _fly(fl, cs, cv, 0, a, b)
    if hidden > 0:
        _fly(fl, -1, -1, hidden, {"at": _anchor_for_loc(from, seat), "angle": 0.0}, {"at": _anchor_for_loc(to, seat), "angle": 0.0})

func _fly(fl: Dictionary, suit: int, value: int, backs: int, a: Dictionary, b: Dictionary) -> void:
    var node := CARD_SCENE.instantiate()
    node.mouse_filter = Control.MOUSE_FILTER_IGNORE
    node.layers = backs
    _flight_layer.add_child(node)
    node.setup(suit, value, backs > 0)
    node.pivot_offset = Vector2(25, 35)
    var g := {"node": node, "from": a, "to": b}
    fl["ghosts"].append(g)
    _pose_flight(g, 0.0)

# FlightCard.tsx: the card grows from 1.5 to 1.8 and turns to the angle it lands at.
func _pose_flight(g: Dictionary, p: float) -> void:
    var node: Control = g["node"]
    node.position = (g["from"]["at"] as Vector2).lerp(g["to"]["at"], p) - Vector2(25, 35)
    node.rotation = lerpf(g["from"]["angle"], g["to"]["angle"], p)
    node.scale = Vector2.ONE * (1.5 + p * 0.3)
    node.set_flight_progress(p)

# The middle of a card turned by `angle` about its bottom edge, from the middle of its cell.
func _turned_center(angle: float) -> Vector2:
    return Vector2(sin(angle) * 35.0, 35.0 - cos(angle) * 35.0)

func _spot_on_table(key: String, otherwise: Dictionary) -> Dictionary:
    for atk_key in _cells:
        var cell: Dictionary = _cells[atk_key]
        var middle: Vector2 = _cells_root.position + cell["root"].position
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

# ---- the table -----------------------------------------------------------------------

func _render_battles() -> void:
    var row: Array = []
    for b in _snap["battles"]:
        row.append({"atk_suit": b["atk_suit"], "atk_val": b["atk_val"], "def_suit": b["def_suit"], "def_val": b["def_val"],
            "atk_flies": false, "def_flies": false, "turned": int(b["def_suit"]) >= 0})
    _sync_row(row)

# TableBattles.tsx: the middle of cell `i` of `n`, in centred rows, from the middle of the table.
func _cell_place(i: int, n: int) -> Vector2:
    var rows := ceili(n / float(ROW_CELLS))
    var line := floori(i / float(ROW_CELLS))
    var here := mini(ROW_CELLS, n - line * ROW_CELLS)
    return Vector2(i % ROW_CELLS - (here - 1) * 0.5, line - (rows - 1) * 0.5) * CELL_STEP

# Makes the table show `row`. A cell that was there slides to its new place, and an attack
# turns, on the curve and in the time of the flight that causes it.
func _sync_row(row: Array) -> void:
    _row_now = row
    _cells_root.position = size * 0.5
    var dur := 0.0
    for fl in _active_flights:
        if _plan_active and int(fl["start_ms"]) <= _plan_elapsed_ms:
            dur = maxf(dur, float(fl["dur_s"]))
    var gone := _cells.duplicate()
    for i in range(row.size()):
        var b: Dictionary = row[i]
        var key := "%d-%d" % [int(b["atk_suit"]), int(b["atk_val"])]
        var place := _cell_place(i, row.size() + _places_to_drop())
        var turn := -COVER_TURN if b["turned"] else 0.0
        if not _cells.has(key):
            var root := Control.new()
            root.mouse_filter = Control.MOUSE_FILTER_IGNORE
            root.position = place
            _cells_root.add_child(root)
            var fresh := {"root": root, "atk": _table_card(root, b["atk_suit"], b["atk_val"]), "def": null, "def_key": "",
                "idx": i, "from": place, "to": place, "turn_from": turn, "turn_to": turn, "t": 0.0, "dur": 0.0}
            fresh["atk"].rotation = turn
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
            cell["def"] = _table_card(cell["root"], b["def_suit"], b["def_val"])
            cell["def"].rotation = COVER_TURN
            cell["def_key"] = "%d-%d" % [int(b["def_suit"]), int(b["def_val"])]
        elif not covered and cell["def"] != null:
            cell["def"].queue_free()
            cell["def"] = null
            cell["def_key"] = ""
        if covered:
            cell["def"].visible = not b["def_flies"]
        cell["atk"].visible = not b["atk_flies"]
    for key in gone:
        gone[key]["root"].queue_free()
        _cells.erase(key)
    _move_cells(0.0)
    _zones.queue_redraw()

func _table_card(root: Control, card_suit: int, card_value: int) -> Control:
    var node := CARD_SCENE.instantiate()
    node.mouse_filter = Control.MOUSE_FILTER_IGNORE
    root.add_child(node)
    node.setup(card_suit, card_value)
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

# ---- my hand -------------------------------------------------------------------------

# handShape.tsx: the kernel's slots, on a plane that stands 10 px above the bottom. A card
# that stays slides to its new slot.
func _render_hand() -> void:
    var watches := _my_seat() < 0
    _watching.visible = watches and not BackendClient.username.is_empty()
    _watching.place(Vector2((size.x - _watching.text_size.x) / 2.0, size.y - 10 - 18 - _watching.text_size.y))
    var veiled: Dictionary = {}
    if _plan_active and not _plan_state.is_empty():
        for vc in _plan_state.get("veiled_cards", []):
            veiled["%d-%d" % [int(vc["suit"]), int(vc["value"])]] = true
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
    for card in _snap["viewer_hand"]:
        var ckey := "%d-%d" % [int(card["suit"]), int(card["value"])]
        if not watches and (not veiled.has(ckey) or landing.has(ckey)):
            visible_hand.append(card)

    var lay := GameSession.hand_layout(visible_hand.size(), size.x - 20.0)
    var plane_h := maxf(70.0, lay.get("height", 70.0))
    _hand_lift = plane_h - 70.0
    _hand_box.position = Vector2(10, size.y - 10.0 - plane_h)
    _hand_box.size = Vector2(size.x - 20.0, plane_h)

    var gone := _hand_nodes.duplicate()
    var slots: Array = lay.get("slots", [])
    for i in range(visible_hand.size()):
        var card := {"suit": int(visible_hand[i]["suit"]), "value": int(visible_hand[i]["value"])}
        var ckey := "%d-%d" % [card["suit"], card["value"]]
        var slot: Rect2 = slots[i]
        var node: Control
        if _hand_nodes.has(ckey):
            node = _hand_nodes[ckey]
            gone.erase(ckey)
            if not (_hand_slides[ckey]["to"] as Vector2).is_equal_approx(slot.position):
                _hand_slides[ckey] = {"from": node.position, "to": slot.position, "t": 0.0, "dur": HAND_SLIDE_S}
        else:
            node = CARD_SCENE.instantiate()
            node.mouse_default_cursor_shape = Control.CURSOR_MOVE
            _hand_box.add_child(node)
            node.position = slot.position
            node.setup(card["suit"], card["value"])
            node.gui_input.connect(_on_hand_input.bind(card))
            _hand_nodes[ckey] = node
            _hand_slides[ckey] = {"from": slot.position, "to": slot.position, "t": 0.0, "dur": 0.0}
        node.size = slot.size
        _hand_box.move_child(node, i)
        node.visible = not veiled.has(ckey) and not in_air.has(ckey)
        var held: bool = not _drag.is_empty() and _drag["moved"] and _same(_drag["card"], card)
        node.modulate.a = 0.3 if held and not _drag["out"] else 1.0
        node.set_selected(_is_card_selected(card) or (held and _drag["out"]))

    for gkey in gone:
        gone[gkey].queue_free()
        _hand_nodes.erase(gkey)
        _hand_slides.erase(gkey)

func _same(a: Dictionary, b: Dictionary) -> bool:
    return int(a["suit"]) == int(b["suit"]) and int(a["value"]) == int(b["value"])

func _is_card_selected(card: Dictionary) -> bool:
    return _selected_cards.any(_same.bind(card))

func _select(card: Dictionary) -> void:
    if _is_card_selected(card):
        _selected_cards = _selected_cards.filter(func(c): return not _same(c, card))
    else:
        _selected_cards.append({"suit": int(card["suit"]), "value": int(card["value"])})
    _refresh_from_kernel()

func _show_hand_order() -> void:
    _snap["viewer_hand"] = GameSession.get_snapshot()["viewer_hand"]
    _render_hand()

# ---- a drag (DragContext.tsx) --------------------------------------------------------

func _on_hand_input(event: InputEvent, card: Dictionary) -> void:
    if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
        _order_timer.stop()
        var at: Vector2 = event.global_position - global_position
        _drag = {"card": card, "from": at, "at": at, "moved": false, "out": false, "swapped": false}

# Over the hand a drag moves the card in the hand, and above it the card follows the pointer.
func _drag_to(at: Vector2) -> void:
    _drag["at"] = at
    _drag["moved"] = _drag["moved"] or at.distance_to(_drag["from"]) > 10.0
    if not _drag["moved"]:
        return
    _drag["out"] = at.y < _hand_box.position.y - 70.0
    if not _drag["out"]:
        for card in _snap["viewer_hand"]:
            var slide: Dictionary = _hand_slides.get("%d-%d" % [int(card["suit"]), int(card["value"])], {})
            if not slide.is_empty() and Rect2(_hand_box.position + slide["to"], Vector2(50, 70)).has_point(at) \
                    and not _same(card, _drag["card"]) and not _over_dragged(at):
                if GameSession.hand_swap(_drag["card"], card):
                    _drag["swapped"] = true
                    _show_hand_order()
                break
    _show_drag()

func _over_dragged(at: Vector2) -> bool:
    var key := "%d-%d" % [_drag["card"]["suit"], _drag["card"]["value"]]
    return _hand_slides.has(key) and Rect2(_hand_box.position + _hand_slides[key]["to"], _hand_nodes[key].size).has_point(at)

func _dragged_cards() -> Array:
    return _selected_cards.duplicate() if _is_card_selected(_drag["card"]) else [_drag["card"]]

# The attack under the pointer, or the table.
func _drop_target(at: Vector2) -> int:
    for key in _cells:
        var card: Control = _cells[key]["atk"]
        if card.visible and Rect2(Vector2.ZERO, card.size).has_point(card.get_global_transform().affine_inverse() * at):
            return _cells[key]["idx"]
    return GameSession.TARGET_TABLE

func _end_drag() -> void:
    var was := _drag
    var does := _aim
    var cards := _dragged_cards()
    _drag = {}
    if was["swapped"]:
        _order_timer.start()
    elif not was["moved"]:
        _select(was["card"])
    _show_drag()
    if was["out"] and int(does.get("move_type", -1)) >= 0:
        var target := _drop_target(was["at"])
        _selected_cards = []
        _refresh_from_kernel()
        await GameSession.send_server_play(cards, target)
        _refresh_from_kernel()

# DragShadow.tsx: the cards at the pointer and what they would do there; and the places on
# the table where they would go.
func _show_drag() -> void:
    for c in _drag_layer.get_children():
        c.queue_free()
    _aim = {}
    if not _drag.is_empty() and _drag["out"]:
        var cards := _dragged_cards()
        _aim = GameSession.play_info(cards, _drop_target(_drag["at"]))
        var move := int(_aim.get("move_type", -1))
        var tall := 70.0 + (DRAG_LABEL_H if move >= 0 else 0.0)
        var top: float = _drag["at"].y - 40.0 - tall / 2.0
        if move >= 0:
            _label_drag(move, Vector2(_drag["at"].x, top))
        for i in range(cards.size()):
            var node := CARD_SCENE.instantiate()
            node.mouse_filter = Control.MOUSE_FILTER_IGNORE
            _drag_layer.add_child(node)
            node.setup(int(cards[i]["suit"]), int(cards[i]["value"]))
            node.position = Vector2(_drag["at"].x + (i - cards.size() / 2.0) * 52.0, top + tall - 70.0)
            node.scale = Vector2.ONE * 0.8
            node.modulate.a = 0.9
            node.lifted = true
    _render_hand()
    if _plan_active:
        _sync_row(_plan_state.get("battles", _row_now))
    else:
        _sync_row(_row_now)

func _label_drag(move: int, top: Vector2) -> void:
    var t := WebText.new()
    if move == GameSession.MOVE_PASS:
        t.add("🔄 " + I18n.t("pass"), 14, 400, WebStyle.WHITE)
    else:
        t.add(["⚔️", "🛡️"][move], 14, 400, WebStyle.WHITE)
        t.add(I18n.t(["attack", "cover"][move]), 14, 400, WebStyle.WHITE, [], WebStyle.SANS, 6)
    var box := Panel.new()
    box.mouse_filter = Control.MOUSE_FILTER_IGNORE
    box.add_theme_stylebox_override("panel", CardNode.frame(Color(0, 0, 0, 0.8), Color.TRANSPARENT, 0, 4))
    box.size = Vector2(maxf(100.0, t.text_size.x + 16.0), DRAG_LABEL_H)
    box.position = top - Vector2(box.size.x / 2.0, 0)
    _drag_layer.add_child(box)
    box.add_child(t)
    t.center_in(Rect2(Vector2.ZERO, box.size))

# An attack or a pass puts each of its cards in a new cell.
func _places_to_drop() -> int:
    return _aim["lays"].size() if int(_aim.get("move_type", -1)) in [GameSession.MOVE_ATTACK, GameSession.MOVE_PASS] else 0

func _draw_zones() -> void:
    var covers := {}
    if int(_aim.get("move_type", -1)) == GameSession.MOVE_COVER:
        for l in _aim["lays"]:
            covers["%d-%d" % [l["atk_suit"], l["atk_val"]]] = true
    for key in _cells:
        var aimed := covers.has(key)
        _cells[key]["atk"].position.y = -38.0 if aimed else -35.0    # the border is inside the cell
        if aimed:
            var box := Rect2(_cells_root.position + _cells[key]["root"].position - Vector2(30, 40), Vector2(60, 80))
            _zones.draw_style_box(CardNode.frame(Color(AIM, 0.1), AIM, 3, 0), box)
    var n := _row_now.size()
    for i in range(_places_to_drop()):
        var mid := _cells_root.position + _cell_place(n + i, n + _places_to_drop())
        _zones.draw_style_box(CardNode.frame(Color(AIM, 0.1), Color.TRANSPARENT, 0, 8), Rect2(mid - Vector2(30, 40), Vector2(60, 80)))
        _dashed(_zones, Rect2(mid - Vector2(30, 40), Vector2(60, 80)), 3, 8, AIM)
        _dashed(_zones, Rect2(mid - Vector2(20, 30), Vector2(40, 60)), 2, 4, Color(AIM, 0.7))
        _zones.draw_line(mid + Vector2(-6, 2), mid + Vector2(6, 2), Color(AIM, 0.7), 2)
        _zones.draw_line(mid + Vector2(0, -4), mid + Vector2(0, 8), Color(AIM, 0.7), 2)

# A CSS dashed border: on each side, dashes of twice its width with gaps of about one width.
func _dashed(on: Control, box: Rect2, width: float, radius: float, color: Color) -> void:
    var r := box.grow(-width / 2.0)
    var c := radius - width / 2.0
    for side in range(4):
        var turn := Transform2D(side * PI / 2.0, r.get_center())
        var half := r.size / 2.0 if side % 2 == 0 else Vector2(r.size.y, r.size.x) / 2.0
        on.draw_set_transform_matrix(turn)
        on.draw_arc(Vector2(half.x - c, c - half.y), c, -PI / 2.0, 0.0, 8, color, width, true)
        var length := half.x * 2.0 - c * 2.0
        var n := maxi(1, roundi((length / width - 1.0) / 3.0))
        var step := length / (n + (n + 1) * 0.5)
        for i in range(n):
            var x := -half.x + c + step * 0.5 + i * step * 1.5
            on.draw_line(Vector2(x, -half.y), Vector2(x + step, -half.y), color, width)
    on.draw_set_transform(Vector2.ZERO)

# ---- the moves -----------------------------------------------------------------------

# key_play.h
const KEYS := {KEY_LEFT: 0, KEY_RIGHT: 1, KEY_UP: 2, KEY_DOWN: 3, KEY_SHIFT: 4, KEY_SPACE: 5, KEY_A: 6, KEY_C: 7,
    KEY_P: 8, KEY_U: 9, KEY_G: 10, KEY_1: 16, KEY_2: 17, KEY_3: 18, KEY_4: 19, KEY_5: 20, KEY_6: 21, KEY_7: 22,
    KEY_8: 23, KEY_9: 24, KEY_0: 25, KEY_MINUS: 26, KEY_EQUAL: 27}
const KEY_SPACE_BAR := 5

func _input(event: InputEvent) -> void:
    if not _drag.is_empty() and event is InputEventMouseMotion:
        _drag_to(make_input_local(event).position)
        return
    if not _drag.is_empty() and event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and not event.pressed:
        _end_drag()
        return
    if not (event is InputEventKey and event.pressed and KEYS.has(event.keycode)):
        return
    var key: int = KEYS[event.keycode]
    if event.echo and key >= KEY_SPACE_BAR:
        return
    var mods := (1 if event.shift_pressed else 0) | (2 if event.meta_pressed else 0) | (4 if event.ctrl_pressed or event.alt_pressed else 0)
    var r := GameSession.key(key, mods, _selected_cards)
    if r.is_empty() or r["act"] == 0:
        return
    get_viewport().set_input_as_handled()
    _keys_layer.queue_redraw()
    match int(r["act"]):
        2: _select(r["cards"][0])
        3:
            _order_timer.start()
            _show_hand_order()
        4: _play_cards(r["cards"], r["target"])
        5: _on_pill(GameSession.PILL_PICKUP)
        6: _on_pill(GameSession.PILL_GOOD)

func _on_pill(bit: int) -> void:
    match bit:
        GameSession.PILL_PICKUP:
            _move(bit, GameSession.send_server_action.bind(3, 0, 0, 0, 0))
        GameSession.PILL_GOOD:
            _move(bit, GameSession.send_server_action.bind(4, 0, 0, 0, 0))
        _:
            _play_cards(_selected_cards, GameSession.TARGET_COVER_BUTTON if bit == GameSession.PILL_COVER else GameSession.TARGET_TABLE)

func _play_cards(cards: Array, target: int) -> void:
    var does := GameSession.play_info(cards, target)
    if int(does.get("move_type", -1)) < 0:
        return
    var sent := cards.duplicate()
    _selected_cards = []
    _move(PILL_OF_MOVE[does["move_type"]], GameSession.send_server_play.bind(sent, target))

# Sends a move. Its button goes at once, and comes back when the server refuses the move.
func _move(bit: int, send: Callable) -> void:
    _pressed[bit] = true
    _refresh_from_kernel()
    if not await send.call():
        _pressed.erase(bit)
    if is_inside_tree():
        _refresh_from_kernel()

# The buttons that the kernel shows, from the bottom up in the order of PILLS.
func _render_actions() -> void:
    var pills := 0
    if int(_snap["status"]) == GameSession.STATUS_PLAYING and _my_seat() >= 0:
        pills = int(GameSession.play_info(_selected_cards).get("pills", 0))
        var armed := pills | int(GameSession.play_info([]).get("pills", 0))
        for bit in _pressed.keys():
            if armed & bit and not _armed & bit:
                _pressed.erase(bit)    # a new turn of this button
        _armed = armed
    var y := size.y - 100.0 - _hand_lift
    for i in range(PILLS.size() - 1, -1, -1):
        var b: Button = _pill_buttons[PILLS[i][0]]
        b.visible = pills & PILLS[i][0] and not _pressed.has(PILLS[i][0])
        if b.visible:
            b.move_to(Vector2(size.x - 80.0, y - 40.0))
            y -= 45.0

# ---- what the keyboard aims at -------------------------------------------------------

# KeyboardPlayMode.tsx: a black line under the card at the cursor; a red arrow to the target.
func _draw_keys() -> void:
    var hand: Array = _snap.get("viewer_hand", [])
    var at := int(_keys.get("cursor", -1))
    if at < 0 or at >= hand.size():
        return
    var node: Control = _hand_nodes.get("%d-%d" % [hand[at]["suit"], hand[at]["value"]])
    if node == null or not node.visible:
        return
    var card := Rect2(_hand_box.position + node.position, node.size)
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
                to = _cells_root.position + _cells[key]["root"].position
        var frame := StyleBoxFlat.new()
        frame.draw_center = false
        frame.border_color = red
        frame.set_border_width_all(3)
        frame.set_corner_radius_all(8)
        _keys_layer.draw_style_box(frame, Rect2(to - Vector2(29.5, 39.5), Vector2(59, 79)))
        _keys_layer.draw_line(from, to, red, 3.0, true)
    else:
        var box := Rect2(_cells_root.position, Vector2.ZERO)
        for key in _cells:
            box = box.merge(Rect2(_cells_root.position + _cells[key]["root"].position - Vector2(30, 40), Vector2(60, 80)))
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

# ---- notices -------------------------------------------------------------------------

# GameDisplay.tsx: a line at the top that goes after a while.
func _notice(s: String) -> void:
    for c in _toast.get_children():
        c.queue_free()
    var t := WebText.new().add(s, 14, 400, WebStyle.WHITE)
    var box := Control.new()
    box.mouse_filter = Control.MOUSE_FILTER_IGNORE
    box.size = Vector2(t.text_size.x + 28.0, t.text_size.y + 16.0)
    box.position = Vector2((size.x - box.size.x) / 2.0, 12)
    box.draw.connect(func():
        box.draw_style_box(WebStyle.box_shadow(10, 0.35), Rect2(Vector2(0, 2), box.size))
        box.draw_style_box(CardNode.frame(Color8(20, 20, 20, 235), Color.TRANSPARENT, 0, 8), Rect2(Vector2.ZERO, box.size)))
    _toast.add_child(box)
    box.add_child(t)
    t.center_in(Rect2(Vector2.ZERO, box.size))
    await get_tree().create_timer(NOTICE_S).timeout
    if is_instance_valid(box):
        box.queue_free()

func _on_achievement_unlocked(_api_name: String, title: String, desc: String) -> void:
    _notice("🏆 %s - %s" % [title, desc])
