extends Control

# SteamAuth.gd - The first screen. With Steam it signs the player in by itself, and it asks
# only when a new player's name is taken. Without Steam it is the website's sign-in form
# (Welcome.tsx).

const FoolishTheme := preload("res://scripts/ui/FoolishTheme.gd")
const WebStyle := preload("res://scripts/ui/WebStyle.gd")
const WebText := preload("res://scripts/ui/WebText.gd")
const LanguageButton := preload("res://scripts/ui/LanguageButton.gd")

enum { WAITING, NAME, LINK, LOGIN }

var _state := WAITING
var _ticket := ""
var _message := ""          # above the form
var _busy := false
var _form: VBoxContainer
var _name: LineEdit
var _password: LineEdit
var _typed_name := ""
var _typed_password := ""

func _ready() -> void:
    var wool := TextureRect.new()
    wool.set_anchors_preset(Control.PRESET_FULL_RECT)
    wool.mouse_filter = Control.MOUSE_FILTER_IGNORE
    add_child(wool)
    FoolishTheme.apply_wool_bg(wool)
    I18n.language_changed.connect(func(_c: String): _build())
    if SteamManager.available() and not SteamManager.signed_out:
        _with_steam()
    elif not SteamManager.signed_out and await BackendClient.resume():
        _enter()
    else:
        _show(LOGIN)

# ---- what happens ---------------------------------------------------------------------

func _with_steam() -> void:
    _show(WAITING)
    _ticket = await SteamManager.ticket()
    if _ticket == "":
        _show(LOGIN, I18n.t("steam_failed"))
        return
    var a := await BackendClient.steam_sign_in(_ticket, "", false)
    if not a["ok"] and _is(a, BackendClient.ACCOUNT_E_NEEDS_NAME):
        _typed_name = SteamManager.username_from(SteamManager.persona())
        await _sign_up_with_steam()
    elif a["ok"]:
        _enter()
    else:
        _show(LOGIN, I18n.t("steam_failed"))

# The ticket is good for another ask until an account has used it.
func _sign_up_with_steam() -> void:
    if _typed_name == "":
        _show(NAME, I18n.t("steam_pick_name"))
        return
    var a := await BackendClient.steam_sign_in(_ticket, _typed_name, false)
    if a["ok"]:
        _enter()
    elif _is(a, BackendClient.ACCOUNT_E_EXISTS):
        _show(NAME, I18n.t("steam_name_taken", {"username": _typed_name}))
    elif _is(a, BackendClient.ACCOUNT_E_BAD_NAME):
        _show(NAME, I18n.t("steam_pick_name"))
    else:
        _show(LOGIN, I18n.t("steam_failed"))

func _sign_in() -> void:
    if (await BackendClient.sign_in(_typed_name, _typed_password))["ok"]:
        # The account is open. If Steam does not link, the player links it on a later start.
        if _state == LINK and not (await BackendClient.steam_sign_in(_ticket, "", true))["ok"]:
            push_warning("Steam did not link to this account")
        _enter()
    else:
        _show(_state, I18n.t("login_failed"))

func _sign_up() -> void:
    var a := await BackendClient.sign_up(_typed_name, _typed_password)
    if a["ok"]:
        _enter()
    elif _is(a, BackendClient.ACCOUNT_E_EXISTS):
        _show(LOGIN, I18n.t("steam_name_taken", {"username": _typed_name}))
    elif _is(a, BackendClient.ACCOUNT_E_BAD_NAME):
        _show(LOGIN, I18n.t("username_reserved"))
    elif _is(a, BackendClient.ACCOUNT_E_WEAK_PASSWORD):
        _show(LOGIN, I18n.t("weak_password"))
    else:
        _show(LOGIN, I18n.t("signup_failed"))

static func _is(a: Dictionary, code: int) -> bool:
    return a["why"] == BackendClient.WHY_ACCOUNT and a["code"] == code

func _enter() -> void:
    SteamManager.signed_out = false
    get_tree().change_scene_to_file("res://scenes/Dashboard.tscn")

# Runs a button's work once, with what the player typed.
func _press(work: Callable, needs_password: bool) -> void:
    _typed_name = _name.text.strip_edges()
    _typed_password = _password.text if _password != null else ""
    if _busy or _typed_name == "" or (needs_password and _typed_password == ""):
        return
    _busy = true
    _form.modulate.a = 0.6
    await work.call()
    _busy = false

# ---- what shows -----------------------------------------------------------------------

func _show(state: int, message: String = "") -> void:
    _state = state
    _message = message
    _typed_password = ""
    _build()

func _build() -> void:
    for old in ["Center", "LangBtn"]:
        if has_node(old):
            var n := get_node(old)
            if _name != null and n.is_ancestor_of(_name):
                _typed_name = _name.text
            remove_child(n)
            n.queue_free()
    _name = null
    _password = null
    var center := CenterContainer.new()
    center.name = "Center"
    center.set_anchors_preset(Control.PRESET_FULL_RECT)
    add_child(center)
    var column := VBoxContainer.new()
    column.add_theme_constant_override("separation", 30)
    center.add_child(column)
    var brand := Label.new()
    brand.name = "Title"
    brand.text = I18n.t("foolish")
    brand.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    column.add_child(brand)
    FoolishTheme.style_brand_title(brand)
    _form = VBoxContainer.new()
    _form.name = "Form"
    _form.add_theme_constant_override("separation", 15)
    _form.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
    column.add_child(_form)
    match _state:
        WAITING:
            _line(I18n.t("steam_signing_in"))
        NAME:
            _line(_message)
            _name = _field("username", _typed_name)
            _buttons([["sign_up", _press.bind(_sign_up_with_steam, false)]])
            _link("steam_link_existing", _show.bind(LINK))
        LINK:
            _line(_message if _message != "" else I18n.t("steam_link_hint"))
            _name = _field("username", _typed_name)
            _password = _field("password", "")
            _buttons([["login", _press.bind(_sign_in, true)]])
            _link("cancel", _show.bind(NAME, I18n.t("steam_pick_name")))
        LOGIN:
            if _message != "":
                _line(_message)
            _name = _field("username", _typed_name)
            _password = _field("password", "")
            var list := [["login", _press.bind(_sign_in, true)], ["sign_up", _press.bind(_sign_up, true)]]
            if SteamManager.available():
                list.append(["Steam", _with_steam])
            _buttons(list)
    for f in [_name, _password]:
        if f != null and f.text == "":
            f.grab_focus.call_deferred()
            break
    var lb := LanguageButton.new()
    lb.name = "LangBtn"
    lb.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
    lb.offset_left = -50.0
    lb.offset_top = -50.0
    lb.offset_right = -10.0
    lb.offset_bottom = -10.0
    add_child(lb)

# A message, centred and wrapped.
func _line(s: String) -> void:
    var box := VBoxContainer.new()
    box.name = "Message"
    box.set_meta("text", s)
    box.add_theme_constant_override("separation", 2)
    for part in WebText.wrap(s, 16, 700, 420):
        var t := WebText.new().add(part, 16, 700, Color.WHITE, WebStyle.SHADOW_LABEL)
        t.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
        box.add_child(t)
    _form.add_child(box)

# .form-group: a label with its white input 5 px below.
func _field(id: String, value: String) -> LineEdit:
    var group := VBoxContainer.new()
    group.add_theme_constant_override("separation", 5)
    group.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
    _form.add_child(group)
    group.add_child(WebText.new().add(I18n.t(id) + ":", 16, 700, Color.WHITE, WebStyle.SHADOW_LABEL))
    var e := LineEdit.new()
    e.name = id.capitalize()
    e.custom_minimum_size = Vector2(250, 38)
    e.secret = id == "password"
    e.secret_character = "#"    # Welcome.tsx masks with it
    e.max_length = 32 if id == "username" else 0
    e.text = value
    e.caret_column = value.length()
    FoolishTheme.style_white_input(e)
    e.add_theme_color_override("caret_color", Color.BLACK)
    e.add_theme_color_override("selection_color", Color("#b5d5ff"))
    group.add_child(e)
    return e

# .form-row--actions: [text, work] for each plank. Enter presses the first.
func _buttons(list: Array) -> void:
    var gap := MarginContainer.new()
    gap.add_theme_constant_override("margin_top", 10)
    gap.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
    _form.add_child(gap)
    var row := HBoxContainer.new()
    row.add_theme_constant_override("separation", 10)
    gap.add_child(row)
    for b in list:
        var button := Button.new()
        button.name = b[0]
        button.text = I18n.t(b[0])
        var w := WebStyle.text_width(button.text, WebStyle.font(WebStyle.ARIAL, 700, 16), 16)
        button.custom_minimum_size = Vector2(ceilf(w) + 46, 44)
        button.pressed.connect(b[1])
        row.add_child(button)
        FoolishTheme.style_button(button, 16, 3)
    for f in [_name, _password]:
        if f != null:
            f.text_submitted.connect(func(_t: String): list[0][1].call())

func _link(text: String, work: Callable) -> void:
    var b := Button.new()
    b.name = "Link"
    for st in ["normal", "hover", "pressed", "focus"]:
        b.add_theme_stylebox_override(st, StyleBoxEmpty.new())
    var t := WebText.new().add(I18n.t(text), 16, 700, Color.WHITE, WebStyle.SHADOW_LABEL)
    b.custom_minimum_size = t.custom_minimum_size + Vector2(0, 8)
    b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
    t.position.y = 4
    b.add_child(t)
    b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
    b.mouse_entered.connect(func(): b.modulate = Color(1.0, 0.92, 0.68))
    b.mouse_exited.connect(func(): b.modulate = Color.WHITE)
    b.pressed.connect(func():
        if not _busy:
            work.call())
    _form.add_child(b)
