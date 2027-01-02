extends "res://scripts/ui/WebPage.gd"

# Dashboard.gd - Dashboard.tsx, GameCard.tsx, JoinGameForm.tsx, CreateGameButton.tsx: join
# or create a game, and the games I sit at.

const SUITS := ["♠️", "♥️", "♣️", "♦️"]

var _games: Array = []
var _loaded := false
var _failed := false
var _reading := false
var _read_again := false
var _join_id := ""
var _join_edit: LineEdit
var _busy := false
var _error := ""
var _opening: Variant = null    # GameLoading.tsx: the name of the game that opens, "" for a new one

func _start() -> void:
    GameSession.leave_server_game()
    BackendClient.games_changed.connect(load_games)
    BackendClient.session_changed.connect(func(_id: String, _name: String): load_games())
    # The stream of my games can fall. The timer opens it again and reads what it missed.
    var timer := Timer.new()
    timer.wait_time = 5.0
    timer.timeout.connect(load_games)
    add_child(timer)
    timer.start()
    load_games()

func load_games() -> void:
    if _reading:
        _read_again = true
        return
    _reading = true
    BackendClient.hear_games()
    var got: Variant = await GameSession.fetch_games()
    _reading = false
    if not is_inside_tree():
        return
    if got != null and (not _loaded or got != _games):
        _games = got
        _loaded = true
        refresh()
    elif got == null and not _loaded and not _failed:
        _failed = true
        refresh()
    if _read_again:
        _read_again = false
        load_games()

func _build() -> void:
    if _opening != null:
        if _opening != "":
            lobby_title(_opening)
            sound_button()
        return
    var left := size.x / 2.0 - 150
    title(I18n.t("dashboard_title", {"username": BackendClient.username}))
    _sign_out_button()
    _join_row(left)
    small_button(page, Rect2(left, 106, 300, 36), 0.7, I18n.t("create_new_game"), _on_create)
    small_button(page, Rect2(left, 150, 146, 36), 0.35, I18n.t("leaderboard"),
        func(): get_tree().change_scene_to_file("res://scenes/Leaderboard.tscn"))
    small_button(page, Rect2(left + 154, 150, 146, 36), 0.85, I18n.t("match_history"),
        func(): get_tree().change_scene_to_file("res://scenes/MatchHistory.tscn"))

    # The website says why a join or a create failed in the browser's own English alert.
    var list_top := 190.0
    if _error != "":
        put_centered(page, text(_error, 13.6, 700, WebStyle.ERROR, WebStyle.SHADOW_OUTLINE), size.x / 2.0, 192)
        list_top = 216.0

    # 8 px above the first card, for its shadow.
    var body := scroller(list_top)
    var y := 8.0
    var w := size.x * 0.95
    for g in _games:
        y += _game_card(body, g, Vector2((size.x - w) / 2.0, y), w) + 6
    if _games.is_empty() and (_loaded or _failed):
        body.size.x = size.x
        empty_state(body, y, I18n.t("no_games_available" if _loaded else "load_failed"), w - 64)
        y += 85
    body.custom_minimum_size.y = y + 6
    language_button()

func _sign_out_button() -> void:
    var b := icon_button(true, 0.2, func():
        await BackendClient.sign_out()
        SteamManager.signed_out = true
        get_tree().change_scene_to_file("res://scenes/SteamAuth.tscn"))
    var ic := Control.new()
    ic.mouse_filter = Control.MOUSE_FILTER_IGNORE
    b.add_child(ic)
    ic.draw.connect(func():
        ic.draw_rect(Rect2(10, 13, 3, 18), Color.BLACK)
        ic.draw_rect(Rect2(10, 13, 14, 3), Color.BLACK)
        ic.draw_rect(Rect2(10, 28, 14, 3), Color.BLACK)
        ic.draw_rect(Rect2(20, 21, 14, 3), Color.BLACK)
        ic.draw_colored_polygon(PackedVector2Array([Vector2(30, 18), Vector2(36, 22), Vector2(30, 26)]), Color.BLACK))

func _join_row(left: float) -> void:
    var bw := small_button_width(I18n.t("join"))
    var field := wood(page, Rect2(left, 60, 300 - bw - 8, 38), 0.3)
    field.drop = []
    field.inset = WebWood.INPUT
    var hint := text(I18n.t("enter_game_id"), 16, 400, Color(1, 1, 1, 0.6), WebStyle.SHADOW_DARKER, WebStyle.ARIAL)
    label_on(field, hint)
    hint.position.y = 10
    # The button is one layer at 60% while there is nothing to join.
    var fade := CanvasGroup.new()
    page.add_child(fade)
    var join_btn := Control.new()
    join_btn.mouse_filter = Control.MOUSE_FILTER_IGNORE
    fade.add_child(join_btn)
    var plank := small_button(join_btn, Rect2(size.x / 2.0 + 150 - bw, 61, bw, 36), 0.1, I18n.t("join"), func(): _on_join(_join_id))

    # A change of the list builds the page again; the field keeps its focus and caret.
    var caret := _join_edit.caret_column if _join_edit != null and _join_edit.has_focus() else -1
    _join_edit = wood_edit(field, Rect2(14, 2, field.size.x - 28, 34), 16)
    _join_edit.text = _join_id
    if caret >= 0:
        _join_edit.grab_focus()
        _join_edit.caret_column = caret
    var sync := func(s: String):
        _join_id = s
        hint.visible = s == ""
        plank.disabled = s.strip_edges() == ""
        plank.mouse_default_cursor_shape = Control.CURSOR_ARROW if plank.disabled else Control.CURSOR_POINTING_HAND
        fade.self_modulate.a = 0.6 if plank.disabled else 1.0
    edit_shadow(field, _join_edit, 400, 16, 10)
    _join_edit.text_changed.connect(sync)
    _join_edit.text_submitted.connect(func(s: String): _on_join(s))
    sync.call(_join_id)

func _game_card(parent: Control, g: Dictionary, at: Vector2, w: float) -> float:
    var waiting: bool = g["status"] == GameSession.STATUS_WAITING
    var playing: bool = g["status"] == GameSession.STATUS_PLAYING
    var card := wood(parent, Rect2(at, Vector2(w, 79)), WebStyle.seed_from(g["gid"]), 2, open_game.bind(g["gid"], g["title"] if waiting else ""))
    card.flip = WebStyle.flip_from(g["gid"])
    card.drop = [3, 6, 0.4]
    card.mouse_filter = Control.MOUSE_FILTER_PASS   # the wheel goes on to the list

    var shadow := WebStyle.SHADOW_DARK
    var name_ := put(card, text(g["title"], 17.6, 700, WebStyle.WHITE, shadow), Vector2(18, 12))
    var x: float = 18 + name_.text_size.x + 12
    if waiting:
        var ready := 0
        for s in g["seats"]:
            ready += int(s["status"] == GameSession.PLAYER_READY)
        put(card, text("%s: %d/%d" % [I18n.t("ready"), ready, g["seats"].size()], 12.8, 400, WebStyle.WHITE, shadow), Vector2(x, 15))
    elif playing:
        var info := text(I18n.t("deck_cards"), 12.8, 400, WebStyle.WHITE, shadow)
        info.add(": %d" % g["deck_left"], 12.8, 400, WebStyle.WHITE, shadow, WebStyle.SANS, 4)
        put(card, info, Vector2(x, 15))
        put(card, text(SUITS[g["power_suit"]], 16, 400, WebStyle.WHITE, shadow), Vector2(x + info.text_size.x + 4, 14))

    var badge := text(I18n.t("waiting" if waiting else "playing" if playing else "game_over"), 12.8, 700,
        WebStyle.WHITE if waiting or playing else WebStyle.MUTED, WebStyle.SHADOW_BADGE)
    var pill := Rect2(w - 18 - 22 - badge.text_size.x, 10, badge.text_size.x + 22, 25)
    var back := Control.new()
    back.mouse_filter = Control.MOUSE_FILTER_IGNORE
    card.add_child(back)
    back.draw.connect(func():
        var sb := StyleBoxFlat.new()
        sb.bg_color = Color("#B8860B") if waiting else Color("#2E5A1C") if playing else WebStyle.WOOD_DARK
        sb.set_corner_radius_all(4)
        back.draw_style_box(sb, pill)
        sb.draw_center = false
        sb.border_color = Color(0, 0, 0, 0.3)
        sb.set_border_width_all(1)
        back.draw_style_box(sb, pill))
    put(card, badge, Vector2(pill.position.x + 11, 15))

    # The seats, wrapped to the card.
    x = 18
    var y := 43.0
    for i in range(g["seats"].size()):
        var item := _seat(g, i, waiting, playing)
        var item_w: float = item.get_meta("w")
        if x > 18 and x + item_w > w - 18:
            x = 18
            y += 30
        item.position = Vector2(floorf(x), y)
        for c in item.get_children():
            c.place(Vector2(c.position.x + c._fraction + x - floorf(x), c.position.y))
        card.add_child(item)
        x += item_w + 8
    card.size.y = y + 36
    return card.size.y

# One seat: who it is, and what it does in the game now.
func _seat(g: Dictionary, i: int, waiting: bool, playing: bool) -> Control:
    var s: Dictionary = g["seats"][i]
    var mine: bool = i == g["my_seat"]
    var shadow := WebStyle.SHADOW_DARK
    var box := Control.new()
    box.mouse_filter = Control.MOUSE_FILTER_IGNORE
    var parts := [[text("🤖" if s["is_ai"] else "👤", 13.6, 400, WebStyle.WHITE, shadow), 4]]
    parts.append([text(GameSession.display_name(s["name"]), 13.6, 700 if mine else 400, WebStyle.SUCCESS if mine else WebStyle.WHITE, shadow), 3])
    if waiting:
        parts.append([ready_mark(s["status"] == GameSession.PLAYER_READY, 17, 13.6), 4])
    if playing and g["defender"] == i:
        parts.append([text("🛡️", 13.6, 400, WebStyle.WHITE, shadow), 4])
    if playing and g["first_attacker"] == i:
        parts.append([text("⚔️", 13.6, 400, WebStyle.WHITE, shadow), 4])
    if playing and s["hand_count"] > 0:
        parts.append([text("(%d)" % s["hand_count"], 12, 400, WebStyle.WHITE, shadow), 3.5])
    if not waiting and not playing and s["hand_count"] == 0:
        parts.append([text("👑", 13.6, 400, WebStyle.WHITE, shadow), 4])
    var x := 0.0
    for p in parts:
        put(box, p[0], Vector2(x, p[1]))
        x += p[0].text_size.x + 4
    box.set_meta("w", x - 4)
    return box

# Opens the screen of a game I sit at, by its status. Only a lobby says its name first.
func open_game(gid: String, lobby: String = "") -> void:
    if _busy:
        return
    _busy = true
    _show_opening(lobby)
    if await GameSession.open_server_game(gid):
        _show_game()
    else:
        _show_opening(null)
        load_games()
    _busy = false

func _show_opening(name_: Variant) -> void:
    _opening = name_
    refresh()

func _show_game() -> void:
    var status: int = GameSession.live_game().get("status", 0)
    get_tree().change_scene_to_file("res://scenes/Lobby.tscn" if status == GameSession.STATUS_WAITING
        else "res://scenes/WinScreen.tscn" if status == GameSession.STATUS_GAME_OVER else "res://scenes/TableScene.tscn")

func _on_create() -> void:
    if _busy:
        return
    _busy = true
    _error = ""
    _show_opening("")
    if await GameSession.create_server_game() != "":
        _show_game()
    else:
        _opening = null
        _error = I18n.t("load_failed")
        refresh()
    _busy = false

func _on_join(id: String) -> void:
    var gid := id.strip_edges().to_lower()
    if gid == "" or _busy:
        return
    _busy = true
    _error = ""
    # A game I sit at already refuses a join, and one that is full or dealt can be watched.
    if await GameSession.join_server_game(gid) or await GameSession.open_server_game(gid):
        _show_game()
    else:
        _error = I18n.t("load_failed")
        refresh()
    _busy = false
