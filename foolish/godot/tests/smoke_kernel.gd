extends SceneTree

# smoke_kernel.gd - Headless Godot 4 E2E smoke test of the pure C FoolishKernel GDExtension.

func _initialize() -> void:
    if not ClassDB.class_exists(&"FoolishKernel"):
        push_error("FAIL: FoolishKernel class not registered by GDExtension")
        quit(1)
        return

    var k: Object = ClassDB.instantiate(&"FoolishKernel")
    assert(k != null)

    var ok: bool = k.call("new_local_game", 8, "random", false)
    assert(ok)

    var snap: PackedInt32Array = k.call("get_snapshot_ints")
    assert(snap.size() >= 24)
    var status := snap[0]
    var num_players := snap[1]
    var deck_count := snap[7]
    var hand_len := snap[14]
    print("GODOT_KERNEL_SMOKE: status=%d players=%d deck=%d hand=%d" % [status, num_players, deck_count, hand_len])
    assert(status == 1)
    assert(num_players == 8)
    assert(deck_count == 3)
    assert(hand_len == 6)

    # Step bots a few times to verify real C bot execution from GDScript.
    for _i in range(4):
        k.call("step_bot")

    var ach_mask: int = k.call("take_unlocked_achievements")
    print("GODOT_KERNEL_SMOKE: unlocked_mask=%d persona=%s" % [ach_mask, k.call("steam_persona_name")])
    assert(k.call("achievement_text", 0, 0) == "ACH_FIRST_WIN" and k.call("achievement_text", 64, 0) == "")

    k.free()
    print("ok smoke_kernel.gd: Godot 4 loaded libfoolish_gdext.dylib and ran real 8P C kernel")
    quit(0)
