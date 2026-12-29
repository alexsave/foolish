extends "res://scripts/ui/WebPage.gd"

# Leaderboard.gd - Leaderboard.tsx: the best players and bots on one ladder. A tab filters
# the list, and a row keeps its rank on every tab.

const TABS := ["tab_all", "tab_humans", "tab_bots"]
const MEDALS := ["🥇", "🥈", "🥉"]

var _rows: Array = []
var _loaded := false
var _failed := false
var _tab := 0

func _start() -> void:
    _load()

func _load() -> void:
    var got: Variant = await GameSession.fetch_leaderboard()
    _failed = got == null
    _loaded = got != null
    if _loaded:
        _rows = got
    refresh()

func shown() -> Array:
    return _rows.filter(func(r): return _tab == 0 or r["is_ai"] == (_tab == 2))

func _build() -> void:
    title(I18n.t("leaderboard"))
    back_button()
    var widths := TABS.map(func(k): return small_button_width(I18n.t(k)))
    var x: float = (size.x - widths[0] - widths[1] - widths[2] - 16) / 2.0
    for i in range(3):
        var b := small_button(page, Rect2(x, 60, widths[i], 36), 0.3 + i * 0.17, I18n.t(TABS[i]), func():
            _tab = i
            refresh())
        if i == _tab:
            b.border_color = WebStyle.SUCCESS
        x += widths[i] + 8

    var rows := shown()
    if rows.is_empty():
        var said := I18n.t("no_ranked_players" if _loaded else "load_failed" if _failed else "loading")
        empty_state(results_list(108, empty_height(said)), 0, said)
    else:
        var tall := rows.map(_height)
        var list := results_list(108, tall.reduce(func(a, b): return a + b, -1.0))
        var y := 0.0
        for i in range(rows.size()):
            _row(list, rows[i], y, tall[i], i == rows.size() - 1)
            y += tall[i]
    language_button()

static func rank_text(rank: int) -> String:
    return MEDALS[rank - 1] if rank <= 3 else "#%d" % rank

# A row with the line that ends it: 6 px above and below its tallest part, which is a
# medal, the name, or my name over "(you)".
static func _height(r: Dictionary) -> float:
    return 13.0 + (41 if r["id"] == BackendClient.user_id else 28 if r["rank"] <= 3 else 26)

func _row(frame: Control, r: Dictionary, y: float, h: float, last: bool) -> void:
    var mine: bool = r["id"] == BackendClient.user_id
    var row := result_row(frame, y, h - 1 if last else h, r["id"], last)
    var tall := h - 13.0
    var shadow := WebStyle.SHADOW_DARK
    var rank := text(rank_text(r["rank"]), 17.6, 700, WebStyle.WHITE, [] if r["rank"] <= 3 else shadow)
    var rank_w := maxf(30, rank.text_size.x)
    put_centered(row, rank, 12 + rank_w / 2.0, 10.0 if r["rank"] <= 3 else 6 + (tall - 21) / 2.0)
    var green := WebStyle.SHADOW_LABEL if mine else []
    var who := text(("🤖 " if r["is_ai"] else "👤 ") + GameSession.display_name(r["name"]), 16, 700, WebStyle.SUCCESS if mine else WebStyle.BLACK, green)
    var x := 24 + rank_w
    put(row, who, Vector2(x, 12 if r["rank"] <= 3 and not mine else 11))
    if mine:
        put(row, text("(%s)" % I18n.t("you"), 12, 600, WebStyle.SUCCESS, green), Vector2(x, 32))
    var y_elo := 6 + (tall - 18) / 2.0
    var games := text("%s: %d" % [I18n.t("games_label"), r["games"]], 11.2, 400, WebStyle.MUTED, shadow)
    put(row, games, Vector2(404 - games.text_size.x, y_elo + 4))
    var elo := text(str(r["elo"]), 16, 700, WebStyle.WHITE, shadow)
    put(row, elo, Vector2(404 - games.text_size.x - 6.4 - elo.text_size.x, y_elo))
