extends Control

# MatchHistory.gd - Finished games history adapted 1:1 from MatchHistory.tsx.
# Fetches GET /v1/history and decodes binary NW_HISTORY (netwire.h).
# Shows a 4-tile wood StatsCard and scrollable wood HistoryRow cards.

const FoolishTheme := preload("res://scripts/ui/FoolishTheme.gd")

const NW_V1 := 1
const NW_HISTORY := 27
const SEAT_NONE := 255
const DURATION_NONE := 0xFFFFFFFF

@onready var _bg: TextureRect = $WoolBg
@onready var _back_btn: Button = $BackButton
@onready var _title: Label = $CenterCol/Title
@onready var _stats_header: Label = $CenterCol/StatsHeader
@onready var _stats_card: PanelContainer = $CenterCol/StatsCard
@onready var _rating_val: Label = $CenterCol/StatsCard/TilesRow/RatingTile/Value
@onready var _rating_cap: Label = $CenterCol/StatsCard/TilesRow/RatingTile/Caption
@onready var _games_val: Label = $CenterCol/StatsCard/TilesRow/GamesTile/Value
@onready var _games_cap: Label = $CenterCol/StatsCard/TilesRow/GamesTile/Caption
@onready var _survival_val: Label = $CenterCol/StatsCard/TilesRow/SurvivalTile/Value
@onready var _survival_cap: Label = $CenterCol/StatsCard/TilesRow/SurvivalTile/Caption
@onready var _fool_val: Label = $CenterCol/StatsCard/TilesRow/FoolTile/Value
@onready var _fool_cap: Label = $CenterCol/StatsCard/TilesRow/FoolTile/Caption
@onready var _status_lbl: Label = $CenterCol/StatusLabel
@onready var _history_list: VBoxContainer = $CenterCol/HistoryScroll/HistoryList

var _http: HTTPRequest
var _entries: Array[Dictionary] = []
var _has_rating: bool = false
var _rating: int = 0

func _ready() -> void:
    FoolishTheme.apply_wool_bg(_bg)
    FoolishTheme.style_icon_button(_back_btn)
    FoolishTheme.style_wool_label(_title, 28)
    FoolishTheme.style_wool_label(_stats_header, 13)
    _stats_header.add_theme_color_override("font_color", Color(0.88, 0.86, 0.82))
    FoolishTheme.style_wool_label(_status_lbl, 16)

    _stats_card.add_theme_stylebox_override("panel", FoolishTheme.create_wood_box(false, false))
    for v_lbl in [_rating_val, _games_val, _survival_val, _fool_val]:
        FoolishTheme.style_wool_label(v_lbl, 19)
    for c_lbl in [_rating_cap, _games_cap, _survival_cap, _fool_cap]:
        FoolishTheme.style_wool_label(c_lbl, 11)
        c_lbl.add_theme_color_override("font_color", Color(0.88, 0.86, 0.82))

    _http = HTTPRequest.new()
    add_child(_http)

    _update_stats_card()
    _load_history()

func _load_history() -> void:
    _clear_list()
    if not BackendClient.is_signed_in():
        _status_lbl.text = "Sign in to view your match history."
        _status_lbl.visible = true
        return

    _status_lbl.text = "Loading..."
    _status_lbl.visible = true

    var res: Dictionary = await _get_binary("/v1/history")
    var status: int = res.get("status", 0)
    var body: PackedByteArray = res.get("body", PackedByteArray())

    if status != 200 or body.is_empty():
        _status_lbl.text = "Unable to load match history."
        _status_lbl.visible = true
        return

    var decoded := _decode_history(body)
    if not decoded["ok"]:
        _status_lbl.text = "Unable to load match history."
        _status_lbl.visible = true
        return

    _has_rating = decoded["has_rating"]
    _rating = int(decoded["rating"])
    _entries.clear()
    for row in decoded["rows"]:
        _entries.append(row)

    _update_stats_card()
    _render_entries()

func _get_binary(path: String) -> Dictionary:
    if BackendClient.has_method("get_binary"):
        return await BackendClient.call("get_binary", path, BackendClient.access_token)
    var headers := PackedStringArray(["Accept: application/octet-stream"])
    if BackendClient.access_token != "":
        headers.append("Authorization: Bearer " + BackendClient.access_token)
    var err := _http.request(BackendClient.api_url + path, headers, HTTPClient.METHOD_GET)
    if err != OK:
        return {"status": 0, "body": PackedByteArray()}
    var res: Array = await _http.request_completed
    return {"status": int(res[1]), "body": res[3] as PackedByteArray}

# Decodes NW_HISTORY:
# [NW_V1][NW_HISTORY] u8 has_rating, u32 rating, u16 n,
# n x { str8 id, u48 created, u8 n_players, u8 seat, u8 rank, u8 fool,
#       u32 duration, u8 n_names, n_names x str8 name }
func _decode_history(body: PackedByteArray) -> Dictionary:
    var size := body.size()
    if size < 9 or body[0] != NW_V1 or body[1] != NW_HISTORY:
        return {"ok": false, "has_rating": false, "rating": 0, "rows": []}

    var at := 2
    var has_rating := body[at] != 0
    at += 1
    var rating := _read_u32(body, at)
    at += 4
    var count := body[at] | (body[at + 1] << 8)
    at += 2

    var rows: Array = []
    for _i in range(count):
        if at + 1 > size:
            return {"ok": false, "has_rating": false, "rating": 0, "rows": []}
        var id_len := body[at]
        at += 1
        if at + id_len > size:
            return {"ok": false, "has_rating": false, "rating": 0, "rows": []}
        var id_str := body.slice(at, at + id_len).get_string_from_utf8()
        at += id_len

        if at + 15 > size:
            return {"ok": false, "has_rating": false, "rating": 0, "rows": []}
        var created_ms := _read_u48(body, at)
        at += 6
        var n_players := body[at]
        at += 1
        var seat := body[at]
        at += 1
        var rank := body[at]
        at += 1
        var fool := body[at]
        at += 1
        var duration_raw := _read_u32(body, at)
        at += 4
        var n_names := body[at]
        at += 1

        var names: Array[String] = []
        for _j in range(n_names):
            if at + 1 > size:
                return {"ok": false, "has_rating": false, "rating": 0, "rows": []}
            var name_len := body[at]
            at += 1
            if at + name_len > size:
                return {"ok": false, "has_rating": false, "rating": 0, "rows": []}
            names.append(body.slice(at, at + name_len).get_string_from_utf8())
            at += name_len

        if rank == 0 or seat == SEAT_NONE:
            continue

        if names.size() != n_players:
            names.clear()
            for s in range(n_players):
                names.append("#%d" % (s + 1))

        rows.append({
            "id": id_str,
            "created_ms": created_ms,
            "player_count": n_players,
            "names": names,
            "my_seat": seat,
            "my_rank": rank,
            "fool_seat": -1 if fool == SEAT_NONE else fool,
            "duration_sec": -1 if duration_raw == DURATION_NONE else duration_raw,
        })

    if at != size:
        return {"ok": false, "has_rating": false, "rating": 0, "rows": []}
    return {"ok": true, "has_rating": has_rating, "rating": rating, "rows": rows}

func _read_u32(buf: PackedByteArray, at: int) -> int:
    return buf[at] | (buf[at + 1] << 8) | (buf[at + 2] << 16) | (buf[at + 3] << 24)

func _read_u48(buf: PackedByteArray, at: int) -> int:
    return (
        buf[at]
        | (buf[at + 1] << 8)
        | (buf[at + 2] << 16)
        | (buf[at + 3] << 24)
        | (buf[at + 4] << 32)
        | (buf[at + 5] << 40)
    )

func _was_fool(entry: Dictionary) -> bool:
    var my_rank := int(entry["my_rank"])
    if my_rank > 0:
        return my_rank == int(entry["player_count"])
    return int(entry["my_seat"]) == int(entry["fool_seat"])

func _update_stats_card() -> void:
    _rating_val.text = str(_rating) if _has_rating else "-"
    var games := _entries.size()
    _games_val.text = str(games)
    if games == 0:
        _survival_val.text = "-"
        _fool_val.text = "0"
        return
    var fools := 0
    for entry in _entries:
        if _was_fool(entry):
            fools += 1
    var survival := int(round((float(games - fools) / float(games)) * 100.0))
    _survival_val.text = "%d%%" % survival
    _fool_val.text = str(fools)

func _clear_list() -> void:
    for c in _history_list.get_children():
        c.queue_free()

func _render_entries() -> void:
    _clear_list()
    if _entries.is_empty():
        _status_lbl.text = "No match history yet."
        _status_lbl.visible = true
        return

    _status_lbl.visible = false
    for entry in _entries:
        _history_list.add_child(_build_history_row(entry))

func _build_history_row(entry: Dictionary) -> PanelContainer:
    var survived := not _was_fool(entry)

    var card := PanelContainer.new()
    card.custom_minimum_size = Vector2(0, 74)
    card.add_theme_stylebox_override("panel", FoolishTheme.create_wood_box(false, false))

    var hbox := HBoxContainer.new()
    hbox.add_theme_constant_override("separation", 10)

    var rank_lbl := Label.new()
    rank_lbl.custom_minimum_size = Vector2(40, 0)
    rank_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    rank_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
    rank_lbl.text = "#%d" % int(entry["my_rank"])
    FoolishTheme.style_wool_label(rank_lbl, 18)
    if not survived:
        rank_lbl.add_theme_color_override("font_color", Color(0.95, 0.35, 0.30))
    elif int(entry["my_rank"]) == 1:
        rank_lbl.add_theme_color_override("font_color", Color(1.0, 0.85, 0.25))
    hbox.add_child(rank_lbl)

    var info_col := VBoxContainer.new()
    info_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    info_col.size_flags_vertical = Control.SIZE_SHRINK_CENTER
    info_col.add_theme_constant_override("separation", 2)

    var result_lbl := Label.new()
    result_lbl.text = "Survived" if survived else "Fool"
    FoolishTheme.style_wool_label(result_lbl, 16)
    if survived:
        result_lbl.add_theme_color_override("font_color", Color(1.0, 0.92, 0.45))
    else:
        result_lbl.add_theme_color_override("font_color", Color(0.95, 0.35, 0.30))
    info_col.add_child(result_lbl)

    var seats_lbl := Label.new()
    seats_lbl.text = _format_seats(entry["names"], int(entry["my_seat"]), int(entry["fool_seat"]))
    seats_lbl.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
    FoolishTheme.style_wool_label(seats_lbl, 13)
    info_col.add_child(seats_lbl)

    var meta_lbl := Label.new()
    meta_lbl.text = _format_meta(int(entry["created_ms"]), int(entry["duration_sec"]), int(entry["player_count"]))
    FoolishTheme.style_wool_label(meta_lbl, 11)
    meta_lbl.add_theme_color_override("font_color", Color(0.88, 0.86, 0.82))
    info_col.add_child(meta_lbl)

    hbox.add_child(info_col)
    card.add_child(hbox)
    return card

func _format_seats(names: Array, my_seat: int, fool_seat: int) -> String:
    var parts: PackedStringArray = []
    for seat in range(names.size()):
        var raw: String = str(names[seat])
        var is_bot := raw.begins_with("%")
        var display := raw.substr(1) if is_bot else raw
        var prefix := ""
        if is_bot:
            prefix += "[BOT] "
        if seat == fool_seat:
            prefix += "[FOOL] "
        var suffix := " (You)" if seat == my_seat else ""
        parts.append("%s%s%s" % [prefix, display, suffix])
    return ", ".join(parts)

func _format_meta(created_ms: int, duration_sec: int, player_count: int) -> String:
    var d := Time.get_date_dict_from_unix_time(int(created_ms / 1000))
    var date_str := "%04d-%02d-%02d" % [int(d["year"]), int(d["month"]), int(d["day"])]
    var parts: PackedStringArray = [date_str]
    if duration_sec >= 0:
        parts.append(_format_duration(duration_sec))
    parts.append("%dp" % player_count)
    return " - ".join(parts)

func _format_duration(sec: int) -> String:
    var m := int(sec / 60)
    var s := sec % 60
    if m > 0:
        return "%dm %ds" % [m, s]
    return "%ds" % s

func _on_back_pressed() -> void:
    get_tree().change_scene_to_file("res://scenes/Dashboard.tscn")
