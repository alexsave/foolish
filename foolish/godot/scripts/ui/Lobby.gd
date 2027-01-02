extends "res://scripts/ui/WebPage.gd"

# Lobby.gd - Lobby.tsx: the title, the code and its QR, the seats, the rules, the bot
# picker and Ready. The table on screen is the kernel's (GameSession.live_game).

const MAX_PLAYERS := 8
const TITLE_MAX := 20
const ROW := 54.0           # a seat's 50 px and the 4 px after it
const ROWS_TOP := 223.0
const EDIT_DY := 4.0        # the border of the title's input moves all below it
const LABEL_X := 5.0        # .btn-ready__text and .btn-add-bot__text have a 10 px left margin
const ORDER_WAIT := 5.0     # how long a dragged order rests before the server hears of it

var _game: Dictionary = {}
var _seats: Array = []          # the seats in the order on screen, a drag ahead of the server
var _bots: Array = []           # the server's bots, weakest first
var _bot_at := 0
var _adding := {}               # bot id -> its seat, until the server has it
var _removing := {}             # player id -> true, until the server has let it go
var _order_dirty := false
var _order_timer: Timer
var _drag := -1
var _ready_sent := false
var _editing := false
var _edit: LineEdit
var _leaving := false

func _start() -> void:
    _order_timer = Timer.new()
    _order_timer.one_shot = true
    _order_timer.wait_time = ORDER_WAIT
    _order_timer.timeout.connect(send_order)
    add_child(_order_timer)
    # A push that flies a card, which a join or the deal is, reports itself here only.
    GameSession.anim_plan_received.connect(_on_plan)
    sync()
    _load_bots()
    _poll()

func _on_plan(_steps: Array) -> void:
    _new_board()

# The server's board says who is ready, so the button comes back, as on the website.
func _new_board() -> void:
    _ready_sent = false
    sync()

func _load_bots() -> void:
    var got: Variant = await GameSession.fetch_bots()
    if got != null and is_inside_tree():
        _bots = got
        refresh()

func _poll() -> void:
    while is_inside_tree() and not _leaving:
        if await GameSession.poll_server_game() and is_inside_tree() and not _leaving:
            _new_board()
        if is_inside_tree():
            await get_tree().process_frame

# Takes the kernel's table, and keeps what the server has not heard of yet.
func sync() -> void:
    _game = GameSession.live_game()
    if _game.is_empty() or _leaving:
        return
    if _game["status"] != GameSession.STATUS_WAITING:
        _leaving = true
        GameSession.open_table()
        return
    var by_id := {}
    for s in _game["seats"]:
        by_id[s["id"]] = s
        _adding.erase(s["id"])
    for id in _removing.keys():
        if not by_id.has(id):
            _removing.erase(id)
    var order: Array = []
    if _order_dirty:
        for s in _seats:
            if by_id.has(s["id"]):
                order.append(by_id[s["id"]])
                by_id.erase(s["id"])
    for s in _game["seats"]:
        if by_id.has(s["id"]):
            order.append(s)
    for id in _adding:
        order.append(_adding[id])
    _seats = order.filter(func(s): return not _removing.has(s["id"]))
    refresh()

func _seated() -> bool:
    return _game.get("my_seat", -1) >= 0

func _my_id() -> String:
    return _game["seats"][_game["my_seat"]]["id"] if _seated() else ""

func _build() -> void:
    back_button()
    sound_button()
    if _game.is_empty():
        put(page, text(I18n.t("loading"), 16, 400, WebStyle.WHITE), Vector2.ZERO)
        return
    var mid := size.x / 2.0
    _title_input()
    put_centered(page, text("%s: %s" % [I18n.t("id"), _game["gid"]], 24, 700, WebStyle.WHITE), mid, 61 + _down())
    _qr(mid)
    var y := ROWS_TOP + _down()
    for i in range(_seats.size()):
        _seat_row(i, Vector2(mid - 125, y))
        y += ROW
    _rules_row(Vector2(mid - 125, y + 2))
    y += 52
    if _seated() and _seats.size() < MAX_PLAYERS:
        _bot_row(mid, y)
        y += 50
    if _game["can_join"]:
        var label := text(I18n.t("join_game"), 16, 700, WebStyle.BLACK, [], WebStyle.ARIAL)
        var w: float = label.text_size.x + 46     # .btn-wood--md
        label_on(wood(page, Rect2(mid - w / 2.0, y + 10, w, 44), 0.2, 3, _on_join), label)
    if _seated() and not _ready_sent:
        label_on(wood(page, Rect2(mid - 125, size.y - 70, 250, 50), 0.2, 2, _on_ready),
            text(I18n.t("ready"), 16, 700, WebStyle.BLACK), LABEL_X)

func _down() -> float:
    return EDIT_DY if _editing else 0.0

func _title_input() -> void:
    var box := Rect2(62, 0, size.x - 124, 57)
    if not _editing:
        lobby_title(_game["title"])
        var hit := Button.new()
        hit.flat = true
        hit.focus_mode = Control.FOCUS_NONE
        for st in ["normal", "hover", "pressed"]:
            hit.add_theme_stylebox_override(st, StyleBoxEmpty.new())
        hit.position = box.position
        hit.size = box.size
        hit.tooltip_text = I18n.t("click_to_edit")
        hit.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
        hit.pressed.connect(func():
            _editing = true
            refresh())
        page.add_child(hit)
        return
    var plank := wood(page, Rect2(62, 0, size.x - 124, 61), 0.2)
    plank.drop = []
    plank.inset = WebWood.INPUT
    var keep := _edit.text if _edit != null else str(_game["title"])
    var caret := _edit.caret_column if _edit != null else keep.length()
    _edit = wood_edit(plank, Rect2(18, 14, plank.size.x - 36, 37), 32)
    _edit.text = keep
    var field := _edit
    field.text_submitted.connect(func(s: String): save_title(s))
    field.focus_exited.connect(func():
        if _editing and field == _edit and not field.is_queued_for_deletion() and field.is_inside_tree():
            save_title(field.text))
    field.gui_input.connect(func(ev: InputEvent):
        if ev.is_action_pressed("ui_cancel"):
            _stop_edit())
    edit_shadow(plank, _edit, 700, 32, 14)
    focus_ring(plank)
    field.grab_focus()
    field.caret_column = caret

func _stop_edit() -> void:
    _editing = false
    _edit = null
    refresh()

func save_title(s: String) -> void:
    s = s.strip_edges()
    _stop_edit()
    if s == "" or s.length() > TITLE_MAX or s == _game["title"]:
        return
    await GameSession.rename_server_game(s)

func _qr(mid: float) -> void:
    var plank := wood(page, Rect2(mid - 60, 93 + _down(), 120, 120), 0.2)
    plank.drop = [3, 6, 0.4]
    var q: PackedInt32Array = GameSession.kernel.call("qr", ("www.foolish.cards/" + str(_game["gid"])).to_upper())
    if q.is_empty():
        return
    var n := q[0]
    var img := Image.create(n, n, false, Image.FORMAT_RGBA8)
    for i in range(n * n):
        img.set_pixel(i % n, i / n, Color(0, 0, 0, 1 if q[i + 1] != 0 else 0))
    var tex := ImageTexture.create_from_image(img)
    var d := Control.new()
    d.mouse_filter = Control.MOUSE_FILTER_IGNORE
    d.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
    d.draw.connect(func(): d.draw_texture_rect(tex, Rect2(7, 7, 106, 106), false))
    plank.add_child(d)

func _seat_row(i: int, at: Vector2) -> void:
    var s: Dictionary = _seats[i]
    var row := Control.new()
    row.mouse_filter = Control.MOUSE_FILTER_IGNORE
    row.position = at
    row.size = Vector2(250, 50)
    page.add_child(row)
    var plank := wood(row, Rect2(0, 0, 250, 50), WebStyle.seed_from(s["id"]))
    plank.flip = WebStyle.flip_from(s["id"])
    plank.drop = [3, 6, 0.4]
    plank.inset = WebWood.PLAIN     # .player-card__texture covers the inset lines
    var name_ := text(("🤖 " if s["is_ai"] else "") + GameSession.display_name(s["name"]), 16, 400, WebStyle.BLACK)
    name_.fit(190)
    put(plank, name_, Vector2(19, 16))
    var is_ready: bool = s["status"] != 0 or (_ready_sent and s["id"] == _my_id())
    put(plank, ready_mark(is_ready, 22, 16), Vector2(215, 16))
    if _seated():
        var x := wood(row, Rect2(255, 0, 50, 50), 0.2, 2, remove.bind(s))
        x.tooltip_text = I18n.t("remove_bot" if s["is_ai"] else "exit_game")
        put_centered(x, text("✕", 24, 900, WebStyle.BLACK, [], WebStyle.SYMBOL), 25, 11)
    if i == _drag:
        row.pivot_offset = Vector2(125, 25)
        row.scale = Vector2(1.05, 1.05)
        row.modulate.a = 0.3

func _rules_row(at: Vector2) -> void:
    var on: bool = _game["passing"]
    var can: bool = _game["can_set_rules"]
    var box := wood(page, Rect2(at + Vector2(0, 6), Vector2(32, 32)), 0.2)
    if on:
        var tick := picture(box, WebStyle.svg(CHECK, Vector2(24, 24), Vector2(24, 24)), Vector2(4, 4))
        if not can:
            WebWood.dim(tick)
    var label := put(page, text(I18n.t("ios.lobby.passing"), 16, 700, WebStyle.WHITE, WebStyle.SHADOW_OUTLINE), at + Vector2(42, 12.4))
    if not can:
        box.set_dim(true)
        label.modulate.a = 0.7
        return
    var hit := Control.new()
    hit.position = at
    hit.size = Vector2(250, 44)
    hit.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
    hit.gui_input.connect(func(ev: InputEvent):
        if ev is InputEventMouseButton and ev.pressed and ev.button_index == MOUSE_BUTTON_LEFT:
            set_passing(not on))
    page.add_child(hit)

# The bots that hold no seat here, weakest first.
func open_bots() -> Array:
    var taken := {}
    for s in _seats:
        taken[s["id"]] = true
    return _bots.filter(func(b): return not taken.has(b["id"]))

func _bot_row(mid: float, y: float) -> void:
    var free := open_bots()
    if free.is_empty():
        return
    var bot: Dictionary = free[posmod(_bot_at, free.size())]
    if free.size() > 1:
        for side in [-1, 1]:
            var b := wood(page, Rect2(mid + (-179 if side < 0 else 129), y, 50, 50), 0.2, 2, func():
                _bot_at += side
                refresh())
            put_centered(b, text("‹" if side < 0 else "›", 24, 700, WebStyle.BLACK, [], WebStyle.ARIAL), 25, 11)
    label_on(wood(page, Rect2(mid - 125, y, 250, 50), 0.2, 2, add_bot.bind(bot)),
        text(I18n.t("add_bot_named", {"name": GameSession.display_name(bot["name"])}), 16, 700, WebStyle.BLACK), LABEL_X)

# The bot has a seat on screen at once, and loses it if the server says no.
func add_bot(bot: Dictionary) -> void:
    _adding[bot["id"]] = {"id": bot["id"], "name": bot["name"], "is_ai": true, "status": 0, "hand_count": 0}
    sync()
    if not await GameSession.add_server_bot(bot["id"]):
        _adding.erase(bot["id"])
        if is_inside_tree():
            sync()

func remove(s: Dictionary) -> void:
    _removing[s["id"]] = true
    var last: bool = s["id"] == _my_id() and _game["seats"].size() == 1
    sync()
    var ok := await GameSession.remove_server_player(s["id"], s["is_ai"])
    if not is_inside_tree():
        return
    if last and ok:
        _leaving = true
        go_dashboard()
        return
    if not ok:
        _removing.erase(s["id"])
    sync()

func set_passing(on: bool) -> void:
    await GameSession.set_server_passing(on)

func _on_join() -> void:
    await GameSession.join_server_game(_game["gid"])

# The rows under a drag trade places as the pointer crosses them.
func _input(ev: InputEvent) -> void:
    super(ev)
    if ev is InputEventMouseButton and ev.button_index == MOUSE_BUTTON_LEFT:
        if ev.pressed and not _game.is_empty() and not _leaving:
            _drag = _row_at(ev.position)
            if _drag >= 0:
                _order_timer.stop()
                _redraw_drag()
        elif not ev.pressed and _drag >= 0:
            _drag = -1
            if _order_dirty:
                _order_timer.start()
            refresh()
    elif ev is InputEventMouseMotion and _drag >= 0:
        var to := _row_at(ev.position)
        if to >= 0 and to != _drag:
            move_seat(_drag, to)
            _drag = to
            _redraw_drag()

# A drag holds no button, so the page follows it at once.
func _redraw_drag() -> void:
    _rebuild()

func _row_at(at: Vector2) -> int:
    if absf(at.x - size.x / 2.0) > 125 or at.y < ROWS_TOP + _down():
        return -1
    var i := floori((at.y - ROWS_TOP - _down()) / ROW)
    return i if i < _seats.size() and fmod(at.y - ROWS_TOP - _down(), ROW) < 50 else -1

func move_seat(from: int, to: int) -> void:
    var s: Dictionary = _seats[from]
    _seats[from] = _seats[to]
    _seats[to] = s
    _order_dirty = true
    refresh()

# Tells the server the order on screen. The seats it has not confirmed stay out.
func send_order() -> bool:
    _order_timer.stop()
    var ids := PackedStringArray()
    for s in _seats:
        if not _adding.has(s["id"]):
            ids.append(s["id"])
    var ok := await GameSession.reorder_server_players(ids)
    _order_dirty = false
    if is_inside_tree():
        sync()
    return ok

func _on_ready() -> void:
    _ready_sent = true
    refresh()
    if (_order_dirty and not await send_order()) or not await GameSession.start_server_game():
        _ready_sent = false
        if is_inside_tree():
            refresh()
