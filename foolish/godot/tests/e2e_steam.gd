extends SceneTree
# Sign in with Steam, on the real screens, against a fake Steam on both sides (STEAM=1 of
# e2e.sh): a new player, a sign-out, a taken name, a linked account, a refusal, and the
# session that a start without Steam opens again. SHOT names a folder for pictures.

var backend: Node
var gs: Node
var bad := 0

func check(ok: bool, what: String) -> void:
    if not ok:
        bad += 1
        print("E2E_FAIL ", what)

# Waits for a scene, and for a node in it.
func until(scene: String, node: String = "") -> bool:
    var end := Time.get_ticks_msec() + 15000
    while Time.get_ticks_msec() < end:
        await process_frame
        if current_scene != null and current_scene.name == scene and (node == "" or current_scene.find_child(node, true, false) != null):
            return true
    check(false, "waited for %s %s, on %s" % [scene, node, current_scene])
    return false

# Waits for the form that has a name and no password.
func until_asked_name() -> void:
    var end := Time.get_ticks_msec() + 15000
    while part("Username") == null or part("Password") != null:
        if Time.get_ticks_msec() > end:
            check(false, "waited for the name form, on %s" % current_scene)
            print("E2E_STEAM ok=false")
            quit(1)
            await create_timer(60.0).timeout
        await process_frame

func part(name: String) -> Node:
    return current_scene.find_child(name, true, false)

func press(name: String) -> void:
    part(name).pressed.emit()

func open_first_screen() -> void:
    change_scene_to_file("res://scenes/SteamAuth.tscn")
    await scene_changed

func sign_out() -> void:
    await backend.sign_out()
    root.get_node("SteamManager").signed_out = true
    await open_first_screen()

func shot(name: String) -> void:
    if OS.get_environment("SHOT") in ["", "1"]:
        return
    for _i in 4: await process_frame
    RenderingServer.force_draw(false)
    root.get_texture().get_image().save_png(OS.get_environment("SHOT") + "/" + name + ".png")

func _initialize() -> void:
    root.size = Vector2i(1280, 720)
    backend = root.get_node("BackendClient")
    gs = root.get_node("GameSession")
    for _i in 3: await process_frame

    # An account of the website, for the link below.
    check((await backend.sign_up("WEBSITE", "WebPass123!"))["ok"], "plain sign up")
    var website: String = backend.user_id
    await backend.sign_out()

    # A new player: no question at all.
    await open_first_screen()
    await until("Dashboard")
    var first: String = backend.user_id
    check(backend.username == "FAKE PLAYER" and first != "" and first != website, "new player: %s" % backend.username)

    # A start without Steam opens the kept session again.
    gs.kernel.call("net_reset")
    check(await backend.resume() and backend.user_id == first, "resume")
    check(FileAccess.get_unix_permissions(backend.SESSION_PATH) == 0x180, "the session is the player's only")

    # A sign-out stays signed out until the player asks for Steam.
    await sign_out()
    await until("SteamAuth", "Steam")
    check(part("Username") != null and part("sign_up") != null, "the sign-in form")
    check(not FileAccess.file_exists(backend.SESSION_PATH) and not await backend.resume(), "no session is kept")
    await shot("login")
    press("Steam")
    await until("Dashboard")
    check(backend.user_id == first, "the same Steam account is the same player")

    # Another Steam account with the same name.
    await sign_out()
    OS.set_environment("FAKE_STEAM_ID", "76561198000000002")
    press("Steam")
    await until("SteamAuth", "Message")
    await until_asked_name()
    check("FAKE PLAYER" in part("Message").get_meta("text").to_upper(), "the name is taken: " + part("Message").get_meta("text"))
    await shot("name_taken")
    part("Username").text = "Bad%Name"
    press("sign_up")
    for _i in 60: await process_frame
    check(part("Username") != null and not backend.is_signed_in(), "a bad name asks again")
    part("Username").text = "Second"
    press("sign_up")
    await until("Dashboard")
    check(backend.username == "SECOND" and backend.user_id != first, "a name of their own")

    # A third, who has an account on the website.
    await sign_out()
    OS.set_environment("FAKE_STEAM_ID", "76561198000000003")
    press("Steam")
    await until_asked_name()
    press("Link")
    await until("SteamAuth", "Password")
    await shot("link")
    part("Username").text = "website"
    part("Password").text = "wrong"
    press("login")
    for _i in 90: await process_frame
    check(part("Password") != null and part("Password").text == "" and not backend.is_signed_in(), "a wrong password")
    part("Password").text = "WebPass123!"
    press("login")
    await until("Dashboard")
    check(backend.user_id == website, "the website's account")
    await sign_out()
    press("Steam")
    await until("Dashboard")
    check(backend.user_id == website and backend.username == "WEBSITE", "Steam is linked to it")

    # Steam gives no ticket: the form, with the reason.
    await sign_out()
    OS.set_environment("FAKE_STEAM_TICKET", "fail")
    press("Steam")
    await until("SteamAuth", "Message")
    await until("SteamAuth", "Password")
    check(part("sign_up") != null, "the form after a refusal")
    await shot("steam_failed")

    print("E2E_STEAM ok=%s" % (bad == 0))
    quit(0 if bad == 0 else 1)
