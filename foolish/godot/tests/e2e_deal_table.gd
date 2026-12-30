extends SceneTree

# e2e_deal_table.gd - Watches the opening deal of a real game in TableScene on a local
# cbase. Exits 1 when the table flies a card for a step that has none, when my hand is
# not the cards that have landed, or when the trump's suit icon shows beside the stock.
#
#   HOME=<temp> FOOLISH_BACKEND_URL=http://127.0.0.1:8090 godot --headless --path . -s tests/e2e_deal_table.gd

const SUITS := ["♠", "♥", "♣", "♦"]

func _initialize() -> void:
    var backend := root.get_node("BackendClient")
    var gs := root.get_node("GameSession")
    for _i in 3:
        await process_frame
    var user := "DEAL%d" % (Time.get_ticks_usec() % 1000000)
    var res: Dictionary = await backend.post_binary("/v1/auth/signup", backend.encode_plain_signup(user, "DealPass123!"))
    if not backend.apply_session_body(res["body"]):
        print("E2E_FAIL signup")
        quit(1)
        return
    await gs.create_server_game()
    await gs.add_server_bot("")
    await gs.add_server_bot("")
    # The table is open before the deal, as in a rematch: its board is the lobby's.
    var table: Node = (load("res://scenes/TableScene.tscn") as PackedScene).instantiate()
    root.add_child(table)
    # The table's poll reads the lobby's last change now. Read in the deal, that change
    # would draw the new board and hide a hand that is late.
    await create_timer(1.2).timeout
    var want := [0]
    gs.anim_plan_received.connect(func(steps: Array) -> void:
        if want[0] == 0:
            for s in steps:
                want[0] += s["cards"].size())
    await gs.start_server_game()
    var t0 := Time.get_ticks_msec()
    while want[0] == 0 and Time.get_ticks_msec() - t0 < 10000:
        await process_frame
    var flights: int = table._active_flights.size()
    var sizes := {}
    var icons := 0
    var late := 0    # frames where the hand on screen is not the cards that have landed
    while not table._active_flights.is_empty() and Time.get_ticks_msec() - t0 < 20000:
        var shown := 0    # a card in the air has a slot, and is not drawn in it
        for n in table._hand_nodes.values():
            shown += 1 if n.visible else 0
        sizes[shown] = true
        var landed: Array = table._plan_state.get("hand", [])
        if not landed.is_empty() and int(landed[table._my_seat()]) != shown:
            late += 1
        for c in table._deck_area.get_children():
            if c is Label and not c.is_queued_for_deletion() and SUITS.has(c.text.left(1)):
                icons += 1
        await process_frame
    var grew := true
    for n in range(0, 7):
        grew = grew and sizes.has(n)
    var ok: bool = want[0] > 0 and flights == want[0] and grew and late == 0 and icons == 0
    print("E2E_DEAL_TABLE ok=%s flights=%d cards=%d hand_sizes=%s late_frames=%d icon_frames=%d" % [ok, flights, want[0], sizes.keys(), late, icons])
    quit(0 if ok else 1)
