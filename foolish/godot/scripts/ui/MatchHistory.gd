extends "res://scripts/ui/WebPage.gd"

# MatchHistory.gd - MatchHistory.tsx: my totals, and my finished games. A row says how a
# game went; Steam has no replays at launch.

const Leaderboard := preload("res://scripts/ui/Leaderboard.gd")
const ROW := 67.0

var _stats: Dictionary = {}
var _rows: Array = []
var _loaded := false
var _failed := false

func _start() -> void:
    _load()

func _load() -> void:
    var got: Variant = await GameSession.fetch_history()
    _failed = got == null
    _loaded = got != null
    if _loaded:
        _stats = got["stats"]
        _rows = got["rows"]
    refresh()

func _build() -> void:
    title(I18n.t("match_history"))
    back_button()
    var top := 60.0
    if not _rows.is_empty():
        _stats_card()
        top = 137.0
    if _rows.is_empty():
        var said := I18n.t("no_match_history" if _loaded else "load_failed" if _failed else "loading")
        empty_state(results_list(top, empty_height(said)), 0, said)
    else:
        var list := results_list(top, _rows.size() * ROW - 1)
        for i in range(_rows.size()):
            _row(list, _rows[i], i * ROW, i == _rows.size() - 1)
    language_button()

func _stats_card() -> void:
    var shadow := WebStyle.SHADOW_DARK
    put_centered(page, text(I18n.t("your_stats"), 12, 400, WebStyle.MUTED, shadow), size.x / 2.0, 60)
    var card := wood(page, Rect2(size.x / 2.0 - 210, 79, 420, 45), WebStyle.seed_from(BackendClient.user_id), 0)
    card.drop = []
    card.inset = WebWood.PLAIN
    var tiles := []
    var total := 0.0
    for t in [["rating", str(_stats["rating"]) if _stats["rated"] else "-"], ["games_label", str(_stats["games"])],
            ["survival_rate", "%d%%" % _stats["survival"]], ["times_fool", str(_stats["fools"])]]:
        var value := text(t[1], 17.6, 700, WebStyle.WHITE, shadow)
        var label := text(I18n.t(t[0]), 10.4, 400, WebStyle.MUTED, shadow)
        var w := maxf(value.text_size.x, label.text_size.x)
        tiles.append([value, label, w])
        total += w
    # space-around, with a gap of 8 between the tiles
    var room := (396.0 - 24.0 - total) / 8.0
    var x := 12.0
    for t in tiles:
        x += room
        put_centered(card, t[0], x + t[2] / 2.0, 6)
        put_centered(card, t[1], x + t[2] / 2.0, 27)
        x += t[2] + room + 8

func _row(frame: Control, r: Dictionary, y: float, last: bool) -> void:
    var row := result_row(frame, y, ROW - 1 if last else ROW, r["id"], last)
    var shadow := WebStyle.SHADOW_DARK
    var fool: bool = r["rank"] == r["names"].size() if r["rank"] > 0 else r["seat"] == r["fool"]
    if r["rank"] > 0:
        var rank := "🃏" if r["rank"] == r["names"].size() else Leaderboard.rank_text(r["rank"])
        put_centered(row, text(rank, 17.6, 700, WebStyle.WHITE, shadow if rank.begins_with("#") else []), 27, 23)
    put(row, text(I18n.t("result_fool" if fool else "result_survived"), 16, 700, WebStyle.ERROR if fool else WebStyle.SUCCESS,
        [] if fool else WebStyle.SHADOW_LABEL), Vector2(54, 6))
    var names := text("", 12, 400, WebStyle.WHITE)
    var gap := 0.0
    for s in range(r["names"].size()):
        var icons := ("🤖" if GameSession.is_bot_name(r["names"][s]) else "") + ("🃏" if s == r["fool"] else "")
        names.add(icons + GameSession.display_name(r["names"][s]), 12, 700 if s == r["seat"] else 400, WebStyle.WHITE, shadow, WebStyle.SANS, gap)
        gap = 6
    names.fit(350)
    put(row, names, Vector2(54, 29))
    var facts := PackedStringArray([_date(r["created"])])
    if r["seconds"] >= 0:
        facts.append(_duration(r["seconds"]))
    facts.append("%dp" % r["names"].size())
    put(row, text(" · ".join(facts), 10.4, 400, WebStyle.MUTED, shadow), Vector2(54, 48))

# The date in the player's own time zone, as the website's toLocaleDateString in English.
static func _date(unix: int) -> String:
    var d := Time.get_datetime_dict_from_unix_time(unix + int(Time.get_time_zone_from_system()["bias"]) * 60)
    return "%d/%d/%d" % [d["month"], d["day"], d["year"]]

static func _duration(seconds: int) -> String:
    return "%dm %ds" % [seconds / 60, seconds % 60] if seconds >= 60 else "%ds" % seconds
