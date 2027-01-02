extends Node

# SteamManager.gd - Who the player is on Steam, and the window keys of a desktop game. The
# calls to Steam are in C (gdext/steam_bridge.h); SteamAuth.gd is the screen.

signal achievement_unlocked(api_name: String, title: String, description: String)

# Steam answers a ticket in well under a second. A client that is offline may never answer.
const TICKET_WAIT_MS := 10000

# The player asked to sign out, so the sign-in screen waits for a click.
var signed_out: bool = false

# The window opens at 1280x720 points. On a screen of 2 px a point that is twice the px, or
# as much as fits the screen. A test or a tool (godot -s) sets its own size.
func _ready() -> void:
    if get_tree().get_script() != null:
        return
    var w := get_window()
    var scale := DisplayServer.screen_get_scale(w.current_screen)
    if scale > 1.0 and w.mode == Window.MODE_WINDOWED:
        var room := Vector2(DisplayServer.screen_get_usable_rect(w.current_screen).size) * 0.94
        var want := Vector2(w.size) * scale
        w.size = Vector2i(want * minf(1.0, minf(room.x / want.x, room.y / want.y)))
        w.move_to_center()

func available() -> bool:
    return GameSession.kernel != null and GameSession.kernel.call("steam_user") != ""

func persona() -> String:
    return GameSession.kernel.call("steam_persona_name") if GameSession.kernel != null else ""

# A new sign-in ticket in hex, or "" when Steam gives none.
func ticket() -> String:
    if not available() or not GameSession.kernel.call("steam_ticket_ask"):
        return ""
    var until := Time.get_ticks_msec() + TICKET_WAIT_MS
    while Time.get_ticks_msec() < until:
        await get_tree().process_frame
        var t: String = GameSession.kernel.call("steam_ticket")
        if t != "":
            return "" if t == "-" else t
    return ""

# A new account's first name: the Steam name without what the server refuses (c_base
# auth/names.h). The player can change it when it is taken or still refused.
static func username_from(steam_name: String) -> String:
    var words := steam_name.replace("%", "").split(" ", false)
    return " ".join(words).left(32).strip_edges()

# F11 or Alt+Enter: full screen and back.
func _unhandled_key_input(e: InputEvent) -> void:
    if e.is_pressed() and not e.is_echo() and (e.keycode == KEY_F11 or (e.keycode == KEY_ENTER and e.alt_pressed)):
        var w := get_window()
        w.mode = Window.MODE_WINDOWED if w.mode == Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN
        get_viewport().set_input_as_handled()
