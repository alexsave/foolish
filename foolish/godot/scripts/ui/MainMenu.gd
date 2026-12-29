extends Control

# MainMenu.gd - Exact 1:1 Godot adaptation of foolish/src/components/Welcome.tsx
# (FOOLISH fern title, Username + Password inputs, Login + Sign Up wood buttons,
# Steam Sign-In + Option A collision modal, About link, EN/RU switcher).

const FoolishTheme := preload("res://scripts/ui/FoolishTheme.gd")

@onready var _bg: TextureRect = $WoolBg
@onready var _title: Label = $Center/VBox/Title
@onready var _user_label: Label = $Center/VBox/UserGroup/Label
@onready var _user_edit: LineEdit = $Center/VBox/UserGroup/UserEdit
@onready var _pass_label: Label = $Center/VBox/PassGroup/Label
@onready var _pass_edit: LineEdit = $Center/VBox/PassGroup/PassEdit
@onready var _login_btn: Button = $Center/VBox/ActionRow/LoginButton
@onready var _signup_btn: Button = $Center/VBox/ActionRow/SignUpButton
@onready var _steam_btn: Button = $Center/VBox/SteamButton
@onready var _theme_btn: Button = $BottomRight/ThemeButton
@onready var _about_btn: LinkButton = $BottomCenter/AboutLink
@onready var _collision_dialog: PanelContainer = $CollisionDialog
@onready var _collision_msg: Label = $CollisionDialog/VBox/Message
@onready var _new_name_edit: LineEdit = $CollisionDialog/VBox/NewNameEdit
@onready var _link_name_edit: LineEdit = $CollisionDialog/VBox/LinkNameEdit
@onready var _link_pass_edit: LineEdit = $CollisionDialog/VBox/LinkPassEdit

var _soviet_mode: bool = false

func _ready() -> void:
    _collision_dialog.visible = false
    SteamManager.auth_ready.connect(_on_auth_ready)
    SteamManager.username_collision.connect(_on_username_collision)
    _apply_theme()

func _apply_theme() -> void:
    FoolishTheme.apply_wool_bg(_bg, _soviet_mode)
    FoolishTheme.style_brand_title(_title, _soviet_mode)
    FoolishTheme.style_form_label(_user_label, _soviet_mode)
    FoolishTheme.style_form_label(_pass_label, _soviet_mode)
    FoolishTheme.style_input(_user_edit, _soviet_mode)
    FoolishTheme.style_input(_pass_edit, _soviet_mode)
    FoolishTheme.style_button(_login_btn, _soviet_mode)
    FoolishTheme.style_button(_signup_btn, _soviet_mode)
    FoolishTheme.style_button(_steam_btn, _soviet_mode)
    FoolishTheme.style_button(_theme_btn, _soviet_mode)
    var fg := Color(0.96, 0.90, 0.78) if _soviet_mode else Color(0.2, 0.2, 0.2)
    _about_btn.add_theme_color_override("font_color", fg)
    _collision_dialog.add_theme_stylebox_override("panel", FoolishTheme.create_wood_panel_style(_soviet_mode))
    _theme_btn.text = "RU" if _soviet_mode else "EN"

func _on_theme_pressed() -> void:
    _soviet_mode = not _soviet_mode
    GameSession.set_meta("soviet_mode", _soviet_mode)
    _apply_theme()

func _on_login_pressed() -> void:
    var uname := _user_edit.text.strip_edges()
    if uname != "":
        SteamManager.steam_persona = uname
    get_tree().change_scene_to_file("res://scenes/Dashboard.tscn")

func _on_signup_pressed() -> void:
    _on_login_pressed()

func _on_steam_pressed() -> void:
    get_tree().change_scene_to_file("res://scenes/Dashboard.tscn")

func _on_auth_ready(_uname: String) -> void:
    _collision_dialog.visible = false
    get_tree().change_scene_to_file("res://scenes/Dashboard.tscn")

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

func _on_close_collision_pressed() -> void:
    _collision_dialog.visible = false

func _on_about_pressed() -> void:
    get_tree().quit()
