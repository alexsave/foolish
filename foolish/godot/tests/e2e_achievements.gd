extends SceneTree

# e2e_achievements.gd - Plays a real game on a local cbase, by pushes only, until my own
# first attack and first cover unlock their achievements. Exits 1 when they do not in
# 50 seconds, or when an unlock comes before I made that move.
# The profile is saved in user://, so run it with a HOME of its own.
#
#   HOME=<temp> FOOLISH_BACKEND_URL=http://127.0.0.1:8090 godot --headless --path . -s tests/e2e_achievements.gd

const MAX_MS := 50000

var _seen: Dictionary = {}
var _early := ""

func _initialize() -> void:
    var backend := root.get_node("BackendClient")
    var gs := root.get_node("GameSession")
    var steam := root.get_node("SteamManager")
    for _i in 3:
        await process_frame
    var user := "ACHV%d" % (Time.get_ticks_usec() % 1000000)
    var res: Dictionary = await backend.post_binary("/v1/auth/signup", backend.encode_plain_signup(user, "AchvPass123!"))
    if not backend.apply_session_body(res["body"]):
        print("E2E_FAIL signup")
        quit(1)
        return
    var did := {"ACH_FIRST_ATTACK": false, "ACH_FIRST_COVER": false}
    steam.achievement_unlocked.connect(func(id: String, title: String, desc: String) -> void:
        _seen[id] = title != "" and desc != ""
        if did.has(id) and not did[id]:
            _early = id)
    await gs.create_server_game()
    await gs.add_server_bot("")
    await gs.start_server_game()
    var t0 := Time.get_ticks_msec()
    while Time.get_ticks_msec() - t0 < MAX_MS and not (_seen.has("ACH_FIRST_ATTACK") and _seen.has("ACH_FIRST_COVER")):
        for _i in 12:
            await process_frame
        await gs.poll_server_game()
        var s: Dictionary = gs.get_snapshot()
        if int(s["status"]) == 2:
            break
        var moved := false
        for c in s["viewer_hand"]:
            var pills := int(gs.play_info([c]).get("pills", 0))
            if pills & gs.PILL_COVER:
                did["ACH_FIRST_COVER"] = true
                moved = await gs.send_server_play([c], gs.TARGET_COVER_BUTTON)
            elif pills & gs.PILL_ATTACK:
                did["ACH_FIRST_ATTACK"] = true
                moved = await gs.send_server_play([c], gs.TARGET_TABLE)
            if moved:
                break
        if not moved and bool(s["can_done"]):
            await gs.send_server_action(4, 0, 0, 0, 0)
        elif not moved and bool(s["can_take"]):
            await gs.send_server_action(3, 0, 0, 0, 0)
    var ok: bool = _seen.get("ACH_FIRST_ATTACK", false) and _seen.get("ACH_FIRST_COVER", false) and _early == ""
    print("E2E_ACHIEVEMENTS ok=%s early=%s seconds=%d unlocked=%s" % [ok, _early, (Time.get_ticks_msec() - t0) / 1000, _seen.keys()])
    quit(0 if ok else 1)
