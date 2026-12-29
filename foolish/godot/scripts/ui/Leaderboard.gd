extends Control

# Leaderboard.gd - Global standings adapted 1:1 from Leaderboard.tsx.
# Fetches GET /v1/leaderboard and decodes binary NW_BOARD (netwire.h).
# Ranks are computed once over the merged list so entries keep their overall
# rank across the All, Humans, and Bots filter tabs.

const FoolishTheme := preload("res://scripts/ui/FoolishTheme.gd")

const NW_V1 := 1
const NW_BOARD := 26
const BOARD_SIZE := 100

@onready var _bg: TextureRect = $WoolBg
@onready var _back_btn: Button = $BackButton
@onready var _title: Label = $CenterCol/Title
@onready var _all_tab: Button = $CenterCol/TabsRow/AllTab
@onready var _humans_tab: Button = $CenterCol/TabsRow/HumansTab
@onready var _bots_tab: Button = $CenterCol/TabsRow/BotsTab
@onready var _status_lbl: Label = $CenterCol/StatusLabel
@onready var _results_list: VBoxContainer = $CenterCol/ResultsScroll/ResultsList

var _http: HTTPRequest
var _entries: Array[Dictionary] = []
var _loaded: bool = false
var _failed: bool = false
var _filter: String = "all"

func _ready() -> void:
    FoolishTheme.apply_wool_bg(_bg)
    FoolishTheme.style_icon_button(_back_btn)
    FoolishTheme.style_wool_label(_title, 28)
    FoolishTheme.style_wool_label(_status_lbl, 16)
    FoolishTheme.style_button(_all_tab, 14)
    FoolishTheme.style_button(_humans_tab, 14)
    FoolishTheme.style_button(_bots_tab, 14)

    _http = HTTPRequest.new()
    add_child(_http)

    _update_tab_styles()
    _load_leaderboard()

func _load_leaderboard() -> void:
    _loaded = false
    _failed = false
    _status_lbl.text = "Loading..."
    _status_lbl.visible = true
    _clear_list()

    var res: Dictionary = await _get_binary("/v1/leaderboard")
    var status: int = res.get("status", 0)
    var body: PackedByteArray = res.get("body", PackedByteArray())

    if status != 200 or body.is_empty():
        _failed = true
        _loaded = true
        _render_entries()
        return

    var decoded := _decode_board(body)
    if not decoded["ok"]:
        _failed = true
        _loaded = true
        _render_entries()
        return

    var rows: Array = decoded["rows"]
    rows.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
        return int(a["elo"]) > int(b["elo"])
    )
    if rows.size() > BOARD_SIZE:
        rows = rows.slice(0, BOARD_SIZE)

    _entries.clear()
    for i in range(rows.size()):
        var row: Dictionary = rows[i]
        row["rank"] = i + 1
        _entries.append(row)

    _loaded = true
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

# Decodes NW_BOARD:
# [NW_V1][NW_BOARD] u16 n, n x { u8 is_bot, str8 id, str8 name, u32 rating, u32 games }
func _decode_board(body: PackedByteArray) -> Dictionary:
    var size := body.size()
    if size < 4 or body[0] != NW_V1 or body[1] != NW_BOARD:
        return {"ok": false, "rows": []}

    var at := 2
    var count := body[at] | (body[at + 1] << 8)
    at += 2

    var rows: Array = []
    for _i in range(count):
        if at + 1 > size:
            return {"ok": false, "rows": []}
        var is_bot := body[at] == 1
        at += 1

        if at + 1 > size:
            return {"ok": false, "rows": []}
        var id_len := body[at]
        at += 1
        if at + id_len > size:
            return {"ok": false, "rows": []}
        var id_str := body.slice(at, at + id_len).get_string_from_utf8()
        at += id_len

        if at + 1 > size:
            return {"ok": false, "rows": []}
        var name_len := body[at]
        at += 1
        if at + name_len > size:
            return {"ok": false, "rows": []}
        var raw_name := body.slice(at, at + name_len).get_string_from_utf8()
        at += name_len

        if at + 8 > size:
            return {"ok": false, "rows": []}
        var rating := _read_u32(body, at)
        at += 4
        var games := _read_u32(body, at)
        at += 4

        var display_name := _format_name(raw_name, id_str)
        rows.append({
            "id": id_str,
            "name": display_name,
            "is_ai": is_bot,
            "elo": rating,
            "games": games,
            "rank": 0,
        })

    if at != size:
        return {"ok": false, "rows": []}
    return {"ok": true, "rows": rows}

func _read_u32(buf: PackedByteArray, at: int) -> int:
    return buf[at] | (buf[at + 1] << 8) | (buf[at + 2] << 16) | (buf[at + 3] << 24)

func _format_name(raw_name: String, id_str: String) -> String:
    if raw_name == "":
        return "#" + id_str.substr(0, 8)
    if raw_name.begins_with("%"):
        return raw_name.substr(1)
    return raw_name

func _update_tab_styles() -> void:
    _style_tab(_all_tab, _filter == "all")
    _style_tab(_humans_tab, _filter == "humans")
    _style_tab(_bots_tab, _filter == "bots")

func _style_tab(btn: Button, active: bool) -> void:
    var box := FoolishTheme.create_wood_box(active, not active)
    btn.add_theme_stylebox_override("normal", box)
    btn.modulate = Color(1.0, 1.0, 1.0, 1.0) if active else Color(0.85, 0.85, 0.85, 0.9)

func _clear_list() -> void:
    for c in _results_list.get_children():
        c.queue_free()

func _render_entries() -> void:
    _clear_list()
    if not _loaded:
        _status_lbl.text = "Loading..."
        _status_lbl.visible = true
        return

    if _failed:
        _status_lbl.text = "Unable to load leaderboard."
        _status_lbl.visible = true
        return

    var visible_rows: Array[Dictionary] = []
    for entry in _entries:
        if _filter == "humans" and entry["is_ai"]:
            continue
        if _filter == "bots" and not entry["is_ai"]:
            continue
        visible_rows.append(entry)

    if visible_rows.is_empty():
        _status_lbl.text = "No ranked players yet."
        _status_lbl.visible = true
        return

    _status_lbl.visible = false
    for entry in visible_rows:
        _results_list.add_child(_build_entry_card(entry))

func _build_entry_card(entry: Dictionary) -> PanelContainer:
    var is_current_user: bool = (not entry["is_ai"]) and BackendClient.user_id != "" and entry["id"] == BackendClient.user_id

    var card := PanelContainer.new()
    card.custom_minimum_size = Vector2(0, 58)
    card.add_theme_stylebox_override("panel", FoolishTheme.create_wood_box(is_current_user, false))

    var hbox := HBoxContainer.new()
    hbox.add_theme_constant_override("separation", 12)

    var rank_lbl := Label.new()
    rank_lbl.text = "#%d" % int(entry["rank"])
    rank_lbl.custom_minimum_size = Vector2(44, 0)
    rank_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    rank_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
    FoolishTheme.style_wool_label(rank_lbl, 18)
    if int(entry["rank"]) == 1:
        rank_lbl.add_theme_color_override("font_color", Color(1.0, 0.85, 0.25))
    elif int(entry["rank"]) == 2:
        rank_lbl.add_theme_color_override("font_color", Color(0.88, 0.90, 0.95))
    elif int(entry["rank"]) == 3:
        rank_lbl.add_theme_color_override("font_color", Color(0.90, 0.62, 0.35))
    hbox.add_child(rank_lbl)

    var name_col := VBoxContainer.new()
    name_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    name_col.size_flags_vertical = Control.SIZE_SHRINK_CENTER
    name_col.add_theme_constant_override("separation", 2)

    var icon_prefix := "[BOT]" if entry["is_ai"] else "[P]"
    var name_lbl := Label.new()
    name_lbl.text = "%s %s" % [icon_prefix, str(entry["name"])]
    name_lbl.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
    FoolishTheme.style_wool_label(name_lbl, 16)
    if is_current_user:
        name_lbl.add_theme_color_override("font_color", Color(1.0, 0.92, 0.45))
    name_col.add_child(name_lbl)

    if is_current_user:
        var you_lbl := Label.new()
        you_lbl.text = "(You)"
        FoolishTheme.style_wool_label(you_lbl, 12)
        you_lbl.add_theme_color_override("font_color", Color(0.95, 0.88, 0.55))
        name_col.add_child(you_lbl)

    hbox.add_child(name_col)

    var elo_col := VBoxContainer.new()
    elo_col.size_flags_vertical = Control.SIZE_SHRINK_CENTER
    elo_col.add_theme_constant_override("separation", 2)

    var elo_lbl := Label.new()
    elo_lbl.text = str(int(entry["elo"]))
    elo_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
    FoolishTheme.style_wool_label(elo_lbl, 18)
    elo_col.add_child(elo_lbl)

    var games_lbl := Label.new()
    games_lbl.text = "Games: %d" % int(entry["games"])
    games_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
    FoolishTheme.style_wool_label(games_lbl, 12)
    games_lbl.add_theme_color_override("font_color", Color(0.88, 0.86, 0.82))
    elo_col.add_child(games_lbl)

    hbox.add_child(elo_col)
    card.add_child(hbox)
    return card

func _on_tab_all_pressed() -> void:
    _filter = "all"
    _update_tab_styles()
    _render_entries()

func _on_tab_humans_pressed() -> void:
    _filter = "humans"
    _update_tab_styles()
    _render_entries()

func _on_tab_bots_pressed() -> void:
    _filter = "bots"
    _update_tab_styles()
    _render_entries()

func _on_back_pressed() -> void:
    get_tree().change_scene_to_file("res://scenes/Dashboard.tscn")
