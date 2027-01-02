extends "res://scripts/ui/WebPage.gd"

# WinScreen.gd - WinScreen.tsx: who finished where, what the game did to each rating, and
# the way back to the lobby.

const MEDALS := ["🥇", "🥈", "🥉"]
const WIDTH := 350.0

var _end: Dictionary = {}
var _leaving := false

func _start() -> void:
    # A push that moves the game to its lobby, or deals the next one, reports itself here.
    GameSession.anim_plan_received.connect(func(_steps): _sync())
    if GameSession.finish().get("wants_read", false):
        await GameSession.read_server_game()    # the ratings come with the whole game only
    _end = GameSession.finish()
    refresh()
    while is_inside_tree() and not _leaving:
        if await GameSession.poll_server_game() and is_inside_tree():
            _sync()
        if is_inside_tree():
            await get_tree().process_frame

func _sync() -> void:
    if _leaving or GameSession.finish().get("over", true):
        return
    _leaving = true
    if GameSession.live_game()["status"] == GameSession.STATUS_WAITING:
        get_tree().change_scene_to_file("res://scenes/Lobby.tscn")
    else:
        GameSession.open_table()

func _continue() -> void:
    if await GameSession.continue_server_game() and is_inside_tree():
        _sync()

func _build() -> void:
    if _end.is_empty():
        return
    sound_button()
    put_centered(page, text("done - %s" % GameSession.live_game()["title"], 32, 700, WebStyle.WHITE), size.x / 2.0, 8)
    var y := 50.0
    if _end["drawn"]:
        var sub := put_centered(page, text(I18n.t("result_draw"), 19.2, 400, WebStyle.WHITE), size.x / 2.0, y)
        sub.modulate.a = 0.8
        y = 97.0
    var rows: Array = _end["rows"]
    var tall := rows.map(func(r): return 41.0 if _medal(r["place"]) != "" else 34.0)
    var content: float = tall.reduce(func(a, b): return a + b, -1.0)
    var list := results_list(y, content, WIDTH)
    var plank := wood(list, Rect2(0, 0, WIDTH - 4, content), 0.42, 0)
    plank.drop = []
    plank.inset = WebWood.PLAIN
    var at := 0.0
    for i in range(rows.size()):
        _row(list, rows[i], at, tall[i] - 1.0)
        at += tall[i]
        if i < rows.size() - 1:
            var line := ColorRect.new()
            line.color = Color(0, 0, 0, 0.28)
            line.position = Vector2(0, at - 1)
            line.size = Vector2(WIDTH - 4, 1)
            line.mouse_filter = Control.MOUSE_FILTER_IGNORE
            list.add_child(line)
    var label := I18n.t("continue_to_lobby")
    var w := WebStyle.text_width(label, WebStyle.font(WebStyle.ARIAL, 700, 16), 16) + 70.0
    var b := wood(page, Rect2(size.x / 2.0 - w / 2.0, y + content + 4 + 6.4, w, 48), 0.6, 3, _continue)
    label_on(b, text(label, 16, 700, WebStyle.BLACK, [], WebStyle.ARIAL))

# RankIcon: the fool is last, the first three have a medal, the others a number.
func _medal(place: int) -> String:
    return "🃏" if place == _end["rows"].size() else MEDALS[place - 1] if place <= 3 else ""

func _row(list: Control, r: Dictionary, y: float, h: float) -> void:
    var medal := _medal(r["place"])
    var icon := text(medal, 17.6, 400, WebStyle.WHITE) if medal != "" else text("#%d" % r["place"], 17.6, 700, WebStyle.WHITE, WebStyle.SHADOW_DARK)
    put_centered(list, icon, 27, y + (h - icon.text_size.y) / 2.0)
    var name_y := y + (h - 18.0) / 2.0
    var mine: bool = r["mine"]
    var who := text(GameSession.display_name(GameSession.kernel.call("server_seat_name", r["seat"])), 16, 700,
        WebStyle.SUCCESS if mine else WebStyle.BLACK, WebStyle.SHADOW_LABEL if mine else [])
    put(list, who, Vector2(54, name_y))
    if mine:
        put(list, text("(%s)" % I18n.t("you"), 12, 600, WebStyle.SUCCESS, WebStyle.SHADOW_LABEL), Vector2(54 + who.text_size.x + 8, name_y))
    if not _end["rated"]:
        return
    var d: int = r["change"]
    var change := text("%s%d" % ["+" if d > 0 else "", d], 14.4, 700,
        WebStyle.SUCCESS if d > 0 else WebStyle.ERROR if d < 0 else WebStyle.MUTED, WebStyle.SHADOW_DARK)
    var ratings := text("%d → %d" % [r["before"], r["after"]], 13.6, 400, WebStyle.WHITE)
    var x: float = WIDTH - 4 - 12 - change.text_size.x
    put(list, change, Vector2(x, y + (h - 17.0) / 2.0))
    put(list, ratings, Vector2(x - 6.4 - ratings.text_size.x, y + (h - 17.0) / 2.0 + 1))
