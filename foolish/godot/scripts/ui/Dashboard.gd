extends Control

# Dashboard.gd - Matches foolish.cards/dashboard pixel-for-pixel (safari_dashboard.png).
# Launches directly via Steam auth; opens Option A collision modal only if the
# Steam persona name collides with an existing foolish.cards account.

const FoolishTheme := preload("res://scripts/ui/FoolishTheme.gd")

@onready var _bg: TextureRect = $WoolBg
@onready var _signout_btn: Button = $SignOutButton
@onready var _title: Label = $TopVBox/Title
@onready var _join_edit: LineEdit = $TopVBox/Controls/JoinRow/GameIdEdit
@onready var _join_btn: Button = $TopVBox/Controls/JoinRow/JoinButton
@onready var _create_btn: Button = $TopVBox/Controls/CreateButton
@onready var _lb_btn: Button = $TopVBox/Controls/NavRow/LeaderboardButton
@onready var _hist_btn: Button = $TopVBox/Controls/NavRow/HistoryButton
@onready var _games_box: VBoxContainer = $GamesScroll/GamesList
@onready var _lang_btn: Button = $BottomRight/LangButton
@onready var _collision_dialog: PanelContainer = $CollisionDialog
@onready var _collision_msg: Label = $CollisionDialog/VBox/Message
@onready var _new_name_edit: LineEdit = $CollisionDialog/VBox/NewNameEdit
@onready var _link_name_edit: LineEdit = $CollisionDialog/VBox/LinkNameEdit
@onready var _link_pass_edit: LineEdit = $CollisionDialog/VBox/LinkPassEdit

var _lang_ru: bool = false

func _ready() -> void:
    _collision_dialog.visible = false
    FoolishTheme.apply_wool_bg(_bg)
    FoolishTheme.style_wool_label(_title, 26)
    FoolishTheme.style_icon_button(_signout_btn)
    FoolishTheme.style_wood_input(_join_edit)
    FoolishTheme.style_button(_join_btn, 14)
    FoolishTheme.style_button(_create_btn, 15)
    FoolishTheme.style_button(_lb_btn, 14)
    FoolishTheme.style_button(_hist_btn, 14)
    _style_flag_button(_lang_btn)
    _collision_dialog.add_theme_stylebox_override("panel", FoolishTheme.create_wood_panel_style())
    _collision_msg.add_theme_color_override("font_color", Color(0.1, 0.1, 0.1))
    _collision_msg.add_theme_font_size_override("font_size", 15)
    var white_in := StyleBoxFlat.new()
    white_in.bg_color = Color(1, 1, 1)
    white_in.border_color = Color(0.365, 0.227, 0.102)
    white_in.border_width_left = 2
    white_in.border_width_top = 2
    white_in.border_width_right = 2
    white_in.border_width_bottom = 2
    white_in.content_margin_left = 10
    white_in.content_margin_top = 6
    white_in.content_margin_bottom = 6
    for ed in [_new_name_edit, _link_name_edit, _link_pass_edit]:
        ed.add_theme_stylebox_override("normal", white_in)
        ed.add_theme_stylebox_override("focus", white_in)
        ed.add_theme_color_override("font_color", Color(0, 0, 0))
        ed.add_theme_color_override("font_placeholder_color", Color(0.45, 0.45, 0.45))
    FoolishTheme.style_button($CollisionDialog/VBox/PickNameButton, 14)
    FoolishTheme.style_button($CollisionDialog/VBox/LinkButton, 14)

    SteamManager.auth_ready.connect(_on_auth_ready)
    SteamManager.username_collision.connect(_on_username_collision)
    _title.text = "%s's Dashboard" % SteamManager.steam_persona
    _join_btn.modulate.a = 0.85
    _signout_btn.text = ""
    var ic := Control.new()
    ic.set_anchors_preset(Control.PRESET_FULL_RECT)
    ic.mouse_filter = Control.MOUSE_FILTER_IGNORE
    ic.draw.connect(func():
        # Exit door + arrow icon matching safari_dashboard.png
        ic.draw_polyline(PackedVector2Array([Vector2(24, 12), Vector2(13, 12), Vector2(13, 32), Vector2(24, 32)]), Color(0, 0, 0), 3.0, true)
        ic.draw_line(Vector2(20, 22), Vector2(33, 22), Color(0, 0, 0), 3.0, true)
        ic.draw_polyline(PackedVector2Array([Vector2(28, 17), Vector2(33, 22), Vector2(28, 27)]), Color(0, 0, 0), 3.0, true)
    )
    _signout_btn.add_child(ic)
    _render_game_cards()

    # Auto-authenticate with Steam ticket on launch.
    if GameSession.kernel != null:
        var ticket: String = GameSession.kernel.call("steam_auth_ticket_hex")
        if ticket != "":
            SteamManager.sign_in_with_steam(ticket, SteamManager.steam_persona)

func _render_game_cards() -> void:
    for c in _games_box.get_children():
        c.queue_free()
    var sample_games := [
        {"title": "%s's Game" % SteamManager.steam_persona, "ready": "Ready: 1/2", "players": "%s   •   Miami 1" % SteamManager.steam_persona, "status": "Waiting"},
    ]
    for g in sample_games:
        var panel := PanelContainer.new()
        panel.custom_minimum_size = Vector2(0, 74)
        FoolishTheme.style_wood_panel(panel, false, 14, 10)
        var hbox := HBoxContainer.new()
        var left := VBoxContainer.new()
        left.size_flags_horizontal = Control.SIZE_EXPAND_FILL
        var top_lbl := Label.new()
        top_lbl.text = "%s   %s" % [g["title"], g["ready"]]
        FoolishTheme.style_wool_label(top_lbl, 18)
        var sub_row := HBoxContainer.new()
        sub_row.add_theme_constant_override("separation", 8)
        var me_lbl := Label.new()
        me_lbl.text = SteamManager.steam_persona
        FoolishTheme.style_wool_label(me_lbl, 14)
        me_lbl.add_theme_color_override("font_color", Color(0.29, 0.87, 0.50)) # green self highlight
        sub_row.add_child(me_lbl)
        sub_row.add_child(_make_dot(false))
        var bot_lbl := Label.new()
        bot_lbl.text = "  Miami 1"
        FoolishTheme.style_wool_label(bot_lbl, 14)
        sub_row.add_child(bot_lbl)
        sub_row.add_child(_make_dot(true))
        left.add_child(top_lbl)
        left.add_child(sub_row)
        hbox.add_child(left)

        var pill := Label.new()
        pill.text = "  %s  " % g["status"]
        var ps := StyleBoxFlat.new()
        ps.bg_color = Color(0.722, 0.525, 0.043) # #B8860B Waiting gold
        ps.corner_radius_top_left = 4
        ps.corner_radius_top_right = 4
        ps.corner_radius_bottom_left = 4
        ps.corner_radius_bottom_right = 4
        ps.content_margin_left = 8
        ps.content_margin_right = 8
        ps.content_margin_top = 4
        ps.content_margin_bottom = 4
        pill.add_theme_stylebox_override("normal", ps)
        pill.add_theme_color_override("font_color", Color(1, 1, 1))
        pill.size_flags_vertical = Control.SIZE_SHRINK_CENTER
        hbox.add_child(pill)

        panel.add_child(hbox)
        panel.gui_input.connect(func(ev):
            if ev is InputEventMouseButton and ev.pressed and ev.button_index == MOUSE_BUTTON_LEFT:
                get_tree().change_scene_to_file("res://scenes/Lobby.tscn")
        )
        _games_box.add_child(panel)

func _make_dot(is_ready: bool) -> Panel:
    var dot := Panel.new()
    dot.custom_minimum_size = Vector2(14, 14)
    dot.size_flags_vertical = Control.SIZE_SHRINK_CENTER
    var ds := StyleBoxFlat.new()
    ds.bg_color = Color(0.24, 0.78, 0.30) if is_ready else Color(0.86, 0.18, 0.16)
    ds.border_color = Color(0.05, 0.05, 0.05, 0.85)
    ds.border_width_left = 1
    ds.border_width_top = 1
    ds.border_width_right = 1
    ds.border_width_bottom = 1
    ds.corner_radius_top_left = 7
    ds.corner_radius_top_right = 7
    ds.corner_radius_bottom_left = 7
    ds.corner_radius_bottom_right = 7
    dot.add_theme_stylebox_override("panel", ds)
    return dot

func _style_flag_button(btn: Button) -> void:
    var w := 64
    var h := 40
    var img := Image.create(w, h, false, Image.FORMAT_RGB8)
    for y in range(h):
        var stripe := int(y * 13 / h)
        var col := Color(0.76, 0.11, 0.16) if (stripe % 2 == 0) else Color(0.97, 0.97, 0.97)
        for x in range(w):
            if x < 28 and y < 22:
                col = Color(0.10, 0.18, 0.48)
                if (x % 6 == 3) and (y % 5 == 2):
                    col = Color(1.0, 1.0, 1.0)
            img.set_pixel(x, y, col)
    # 2px dark border
    var bdr := Color(0.15, 0.10, 0.06)
    for x in range(w):
        img.set_pixel(x, 0, bdr); img.set_pixel(x, 1, bdr)
        img.set_pixel(x, h - 1, bdr); img.set_pixel(x, h - 2, bdr)
    for y in range(h):
        img.set_pixel(0, y, bdr); img.set_pixel(1, y, bdr)
        img.set_pixel(w - 1, y, bdr); img.set_pixel(w - 2, y, bdr)
    var sb := StyleBoxTexture.new()
    sb.texture = ImageTexture.create_from_image(img)
    btn.add_theme_stylebox_override("normal", sb)
    btn.add_theme_stylebox_override("hover", sb)
    btn.add_theme_stylebox_override("pressed", sb)
    btn.add_theme_stylebox_override("focus", sb)
    btn.add_theme_color_override("font_color", Color(1.0, 1.0, 1.0))
    btn.add_theme_color_override("font_hover_color", Color(1.0, 1.0, 1.0))
    btn.add_theme_color_override("font_outline_color", Color(0.0, 0.0, 0.0, 1.0))
    btn.add_theme_constant_override("outline_size", 4)
    btn.add_theme_font_size_override("font_size", 15)

func _on_join_text_changed(new_text: String) -> void:
    _join_btn.modulate.a = 1.0 if new_text.strip_edges() != "" else 0.65

func _on_lang_pressed() -> void:
    _lang_ru = not _lang_ru
    I18n.set_language("ru" if _lang_ru else "en")
    _lang_btn.text = "RU" if _lang_ru else "EN"
    _create_btn.text = I18n.t("create_new_game")
    _lb_btn.text = I18n.t("leaderboard")
    _hist_btn.text = I18n.t("match_history")
    _join_btn.text = I18n.t("join")

func _on_auth_ready(uname: String) -> void:
    _collision_dialog.visible = false
    _title.text = "%s's Dashboard" % uname

func _on_username_collision(suggested: String, _reason: String) -> void:
    _collision_msg.text = "'%s' is already taken on foolish.cards.\nPick another username, or sign in to link your existing account." % suggested
    _new_name_edit.text = suggested + "_2"
    _link_name_edit.text = suggested
    _link_pass_edit.text = ""
    _collision_dialog.visible = true

func _on_pick_name_pressed() -> void:
    var chosen := _new_name_edit.text.strip_edges()
    if chosen != "":
        await SteamManager.submit_steam_username(chosen)

func _on_link_account_pressed() -> void:
    var ok := await SteamManager.sign_in_and_link_existing(_link_name_edit.text.strip_edges(), _link_pass_edit.text)
    if not ok:
        _collision_msg.text = "Sign-in failed. Check your foolish.cards username and password."

func _on_signout_pressed() -> void:
    get_tree().quit()

func _on_create_pressed() -> void:
    get_tree().change_scene_to_file("res://scenes/Lobby.tscn")

func _on_join_pressed() -> void:
    get_tree().change_scene_to_file("res://scenes/Lobby.tscn")

func _on_leaderboard_pressed() -> void:
    get_tree().change_scene_to_file("res://scenes/Leaderboard.tscn")

func _on_history_pressed() -> void:
    get_tree().change_scene_to_file("res://scenes/MatchHistory.tscn")
