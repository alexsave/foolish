extends Control

# SteamAuth.gd - Simplified Steam sign-in / collision screen in foolish.cards style.
# Screen 1: FOOLISH fern title + choose a new nickname + wood Sign Up button
#           + subtle "Link existing foolish.cards account?" link.
# Screen 2: Username + Password + Sign In & Link + "< Choose a new nickname".

const FoolishTheme := preload("res://scripts/ui/FoolishTheme.gd")

@onready var _bg: TextureRect = $WoolBg
@onready var _title: Label = $Center/VBox/Title
@onready var _status: Label = $Center/VBox/StatusLabel
@onready var _card: PanelContainer = $Center/VBox/CollisionCard
@onready var _msg: Label = $Center/VBox/CollisionCard/VBox/Message
@onready var _new_edit: LineEdit = $Center/VBox/CollisionCard/VBox/NewNameEdit
@onready var _pick_btn: Button = $Center/VBox/CollisionCard/VBox/PickNameButton
@onready var _show_link_btn: Button = $Center/VBox/CollisionCard/VBox/ShowLinkButton
@onready var _link_card: PanelContainer = $Center/VBox/LinkCard
@onready var _link_msg: Label = $Center/VBox/LinkCard/VBox/LinkMsg
@onready var _link_name: LineEdit = $Center/VBox/LinkCard/VBox/LinkNameEdit
@onready var _link_pass: LineEdit = $Center/VBox/LinkCard/VBox/LinkPassEdit
@onready var _link_btn: Button = $Center/VBox/LinkCard/VBox/LinkButton
@onready var _back_nick_btn: Button = $Center/VBox/LinkCard/VBox/BackToNickButton

func _ready() -> void:
    _card.visible = false
    _link_card.visible = false
    FoolishTheme.apply_wool_bg(_bg)
    FoolishTheme.style_brand_title(_title)
    FoolishTheme.style_wool_label(_status, 18)

    var empty := StyleBoxEmpty.new()
    _card.add_theme_stylebox_override("panel", empty)
    _link_card.add_theme_stylebox_override("panel", empty)
    FoolishTheme.style_wool_label(_msg, 16)
    FoolishTheme.style_wool_label(_link_msg, 16)
    for ed in [_new_edit, _link_name, _link_pass]:
        FoolishTheme.style_white_input(ed)
    FoolishTheme.style_button(_pick_btn, 15)
    FoolishTheme.style_button(_link_btn, 15)

    for lnk in [_show_link_btn, _back_nick_btn]:
        lnk.add_theme_color_override("font_color", Color(1.0, 1.0, 1.0))
        lnk.add_theme_color_override("font_hover_color", Color(1.0, 0.92, 0.68))
        lnk.add_theme_color_override("font_outline_color", Color(0.0, 0.0, 0.0, 0.95))
        lnk.add_theme_constant_override("outline_size", 3)
        lnk.add_theme_font_size_override("font_size", 14)

    # Bottom-right US flag EN button (matching web_foolish.png)
    var lang_btn := Button.new()
    lang_btn.text = "EN"
    lang_btn.custom_minimum_size = Vector2(56, 36)
    lang_btn.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
    lang_btn.offset_left = -74
    lang_btn.offset_top = -54
    lang_btn.offset_right = -18
    lang_btn.offset_bottom = -18
    var img := Image.create(56, 36, false, Image.FORMAT_RGB8)
    for y in range(36):
        var stripe := int(y * 13 / 36)
        var col := Color(0.76, 0.11, 0.16) if (stripe % 2 == 0) else Color(0.97, 0.97, 0.97)
        for x in range(56):
            if x < 24 and y < 20:
                col = Color(0.10, 0.18, 0.48)
                if (x % 5 == 2) and (y % 5 == 2):
                    col = Color(1.0, 1.0, 1.0)
            img.set_pixel(x, y, col)
    var sb := StyleBoxTexture.new()
    sb.texture = ImageTexture.create_from_image(img)
    lang_btn.add_theme_stylebox_override("normal", sb)
    lang_btn.add_theme_stylebox_override("hover", sb)
    lang_btn.add_theme_color_override("font_color", Color(1, 1, 1))
    lang_btn.add_theme_color_override("font_outline_color", Color(0, 0, 0, 1))
    lang_btn.add_theme_constant_override("outline_size", 4)
    lang_btn.add_theme_font_size_override("font_size", 14)
    add_child(lang_btn)

    SteamManager.auth_ready.connect(_on_auth_ready)
    SteamManager.username_collision.connect(_on_username_collision)
    _status.text = "Signing in with Steam..."

    if GameSession.kernel != null:
        var ticket: String = GameSession.kernel.call("steam_auth_ticket_hex")
        if ticket != "":
            SteamManager.sign_in_with_steam(ticket, SteamManager.steam_persona)

func show_collision(suggested: String) -> void:
    _status.visible = false
    _link_card.visible = false
    _msg.text = "'%s' is already taken. Choose a new nickname:" % suggested
    _new_edit.text = suggested + "_2"
    _link_name.text = suggested
    _link_pass.text = ""
    _card.visible = true

func _on_username_collision(suggested: String, _reason: String) -> void:
    show_collision(suggested)

func _on_auth_ready(_uname: String) -> void:
    get_tree().change_scene_to_file("res://scenes/Dashboard.tscn")

func _on_show_link_pressed() -> void:
    _card.visible = false
    _link_card.visible = true

func _on_back_to_nick_pressed() -> void:
    _link_card.visible = false
    _card.visible = true

func _on_pick_name_pressed() -> void:
    var chosen := _new_edit.text.strip_edges()
    if chosen != "":
        await SteamManager.submit_steam_username(chosen)

func _on_link_pressed() -> void:
    var ok := await SteamManager.sign_in_and_link_existing(_link_name.text.strip_edges(), _link_pass.text)
    if not ok:
        _link_msg.text = "Sign-in failed. Check your username and password."
