"""B11 One real decision (STORYBOARD_BOTS.md 1170-1191, BP-F). Times, tables and words: story.scene("B11"); the data: game_b11.py.

The picture of B10 is the real program: seed 9000002, move 49, Moscow (seat 0) has to cover the 9 of spades. Three candidates race on
the same worlds (the fourth, "take the cards", is not on the stage: the tracks have three lanes). St. Petersburg's pick (the 7 of hearts)
gets the pin; the noisy race prefers the queen of spades. Then all 840 worlds rain onto the difference rail: one thin plate a world,
stacked in the slot of world (w mod 12), gold when the noisy pick placed better, black when worse, cream when the same. The stacks
fall into the gold bar (the real mean, 0.365 places); the stick has the real length (2 standard errors, 0.061 places). The bar clears
the stick, the pins lift, and the queen of spades flies to the game table onto the 9 of spades.

The first 4.5 s keep B10's last state (the border is continuous): this scene runs B10's pose at its end with B10's row."""
import importlib.util
import math
import os

from mathutils import Vector

ID = "B11"
CREAM_HEX, RED_HEX, GOLD_HEX, BLACK_HEX = "#F3E2BD", "#C8102E", "#E2B33C", "#141012"
PER = 3.0                       # strip metres for one place (M17)
SIGN = .24
LANES = 3                       # candidates 0 to 2 of game_b11.CANDIDATES race; "take the cards" has no lane
PLATE_W, PLATE_H, PITCH = .22, .008, .011     # one world's plate in a stack; PITCH - PLATE_H is the gap between two plates
TABLE_R = 1.00                  # F5: was .70, cramped at 3.0; every card on it scales with TABLE_K
TABLE_K = TABLE_R / .70
T_B10 = 4.5                     # until here the stage keeps B10's last state
T_SWAP = 1.0                    # B10's small board and card go in the 0.3 s before this; the real table (story: "game_table", "hand" at 3.0) is there from it


class Stage:
    pass


def _card(c): return c.replace("10", "T")


def _b10():
    """scenes/b10_stick.py as a module of its own (its build() and pose() use its own globals)."""
    here = os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location("scene_b10_for_b11", os.path.join(here, "b10_stick.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def _with_row(row, f, *a):
    """Runs f with kit.s set to another scene's row (B10), then puts this scene's row back."""
    mine = kit.s; kit.s = row
    try: return f(*a)
    finally: kit.s = mine


def _heart(name, r, parent, m):
    """A flat heart of half-width r, 0.004 thick, its foot on z 0."""
    from kit.mesh import obj
    import bpy
    pts = []
    for k in range(40):
        a = math.tau * k / 40
        pts.append((16 * math.sin(a) ** 3 / 17 * r, (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 17 * r))
    V = [(x, y, 0) for x, y in pts] + [(x, y, .004) for x, y in pts]; n = len(pts)
    F = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    return obj(name, me, parent, [m])


def build(k):
    global kit, S
    kit = k; S = Stage()
    import facts
    import game_b11 as g
    import story
    from kit import cards, fusion, fusion_stick, gametable, mats, state  # noqa: F401
    from kit.mesh import box, empty, obj, text
    row = kit.s; S.mk = row.marks; S.tb = row.tables; S.F = fusion; S.FS = fusion_stick; S.state = state
    S.b10row = story.scene("B10")
    S.b10 = _b10()
    _with_row(S.b10row, S.b10.build, kit)           # makes the fusion stage with the deals B08 and B10, its stands, pins, threads
    S.st = st = S.b10.S.st; S.m = st.m17
    st.deals["B11"] = st._deal(st.worlds_mod, "B11")
    hands = [[_card(c) for c in S.tb["candidates"][l][1]] for l in range(LANES)]
    st.make_stands("B11", hands)
    S.pinned, S.noisy = g.PINNED, g.NOISY
    state.name("quiet_flag", st.stands["B11"]["quiet"][S.pinned].pole); state.name("noisy_flag", st.stands["B11"]["noisy"][S.noisy].pole)
    # The game table of the real position, at the stage's board place (the small board of fusion.py hides in this scene).
    S.table = gametable.Table("b11 game table", fusion.BOARD_AT, r=TABLE_R, seats=4)
    state.name("game_table", S.table.a.e)
    # kit.obj() reads state.ACTORS first, where B10's small board (gone at T_SWAP) has the key "game_table": from here on it is the real table.
    state.ACTORS["game_table"] = S.table.a; kit.own_plates("game_table")
    T = S.table; e = T.a.e
    S.hand = []                                     # Moscow's hand, face up in a fan at seat 0 (toward the camera)
    hand = [_card(c) for c in S.tb["hand"]]
    for i, c in enumerate(hand):
        o = obj(f"b11 hand {c}", cards.small(c), e); a = (i - 1.5) * .22
        p = T.local(0, TABLE_R * .62); o.location = (p.x + (i - 1.5) * .11 * TABLE_K, p.y - .02 * abs(i - 1.5), T.card_z(i, .9 * TABLE_K))
        o.rotation_euler = (0, 0, -a * .5); o.scale = (.9 * TABLE_K,) * 3; S.hand.append(o)
    state.name("hand", S.hand[0])
    S.qs = S.hand[hand.index(_card(g.CANDIDATES[g.NOISY][1][0]))]
    S.attack = obj("b11 table 9S", cards.small(g.TABLE[0].split("/")[0]), e)      # the 9 of spades, not covered
    S.attack.location = (0, .02, T.card_z(0, .9 * TABLE_K)); S.attack.rotation_euler = (0, 0, .08); S.attack.scale = (.9 * TABLE_K,) * 3
    for seat, n in enumerate(g.HAND_COUNTS):        # the other seats: their hand counts as backs
        if seat == 0 or n == 0: continue
        for j in range(n):
            o = obj(f"b11 back {seat}.{j}", cards.small(None), e); p = T.local(seat, TABLE_R * .66)
            ang = T.angle(seat); off = (j - (n - 1) / 2) * .05 * TABLE_K
            o.location = (p.x + math.cos(ang) * off, p.y + math.sin(ang) * off, T.card_z(j, .7 * TABLE_K)); o.rotation_euler = (0, 0, ang + .05 * (j - n / 2))
            o.scale = (.7 * TABLE_K,) * 3
    red = mats.mat("b11 heart", mats.hexc(RED_HEX), 0, .3, 1)
    S.trump = empty("b11 trump", e); S.trump.location = (T.local(1, TABLE_R * .3).x + .1 * TABLE_K, -.30 * TABLE_K, T.felt + .003); S.trump.scale = (TABLE_K,) * 3
    cream = mats.mat("b11 trump disc", mats.hexc(CREAM_HEX), 0, .4, .5)
    from kit.mesh import lathe
    lathe("b11 trump disc", [(1e-4, 0), (.09, 0), (.09, .006), (1e-4, .006)], S.trump, [cream], n=32)
    _heart("b11 trump heart", .06, S.trump, red).location = (0, -.005, .006 + .003)
    state.name("trump_mark", S.trump)
    # The brass strip with the game's name: a plaque on two posts, tilted back to the camera.
    S.brass = state.hidden(empty("brass strip", kit.RIG)); S.brass.location = (-3.6, -2.0, 0); state.name("brass_strip", S.brass)
    pan = empty("brass panel", S.brass); pan.location = (0, 0, .10); pan.rotation_euler = (math.radians(-45), 0, 0)
    box("brass strip body", 2.7, .03, .27, pan, mats.BRASS, (0, 0, -.06), .006)
    words = [p.text for p in row.plates if p.obj == "brass_strip"]
    text(words[0] if words else "", .16, pan, mats.INK, (0, -.015 - .003, .02), depth=.003)
    for sx in (-1, 1): fusion.rod(f"brass post{sx}", .015, .09, S.brass, mats.BRASS, (sx * 1.2, 0, 0))
    # The 840 worlds: one thin plate each, in the stack of slot w mod 12.
    gmat = mats.mat("b11 plate gold", mats.hexc(GOLD_HEX), .6, .38, emit=mats.hexc(GOLD_HEX), es=.25)
    bmat = mats.mat("b11 plate black", mats.hexc(BLACK_HEX), 0, .3, 1); cmat = mats.mat("b11 plate cream", mats.hexc(CREAM_HEX), 0, .45, .3)
    meshes = {}
    for key, m in (("g", gmat), ("b", bmat), ("c", cmat)):
        meshes[key] = fusion_stick._tile_mesh("b11 plate " + key, PLATE_W, PLATE_H); meshes[key].materials.append(m)
    S.tiles = list(S.tb["tiles"]); S.plates = []
    for w, d in enumerate(S.tiles):
        o = state.hidden(obj(f"b11 world {w + 1}", meshes["g" if d > 0 else "b" if d < 0 else "c"], kit.RIG)); S.plates.append(o)
    S.val = (facts.F["BF75.diff"].value, facts.F["BF75.bar"].value)
    # The words of this scene's plates that float on the stage.
    w = {p.obj: (p.t, p.text) for p in row.plates}
    T0 = T.a.loc
    signs = [("hand", w["hand"][1], T0 + Vector((0, -TABLE_R * .62, T.z + .75)), w["hand"][0], 12.0, SIGN),
             ("trump_mark", w["trump_mark"][1], T0 + Vector((S.trump.location.x + .45, -.30 * TABLE_K, T.z + .62)), w["trump_mark"][0], 12.0, SIGN),
             ("rail_sign", w["rail_sign"][1], Vector((0, fusion.RAIL_Y - .40, fusion.RAIL_Z + .45)), w["rail_sign"][0], row.len, .20)]
    kit.own_plates("brass_strip", "hand", "trump_mark", "rail_sign")
    S.signs = fusion.Signs(kit, signs)


def _stand(tr, l, key="B11"): return S.st.stands[key][tr.kind][l]


def _pin_at(tr, l):
    return tr.gate(l) + Vector((-.088, 0, .04))


def _stack_place(w):
    """The rest place of world w's plate: in the stack of slot w mod 12, layer w // 12, on the slot plate of the rail."""
    base = S.m.slot(w % 12)
    return base + Vector((0, 0, PITCH * (w // 12)))


def pose(t):
    st, m, F, mk = S.st, S.m, S.F, S.mk
    g = importlib.import_module("game_b11")
    if t < T_B10:
        _with_row(S.b10row, S.b10.pose, S.b10row.len - 1 / 60)      # B10's last frame
        u = kit.sm(kit.seg(t, .3, .9))                                   # its discs and its verdict go
        for j in range(24, 36):
            o = m.tiles[j].e
            if kit.rest.wanted(o): o.scale = tuple(max(1e-3, x * (1 - u)) for x in o.scale); kit.vis(o, u < 1)
        if kit.rest.wanted(m.verdict): m.verdict.scale = tuple(max(1e-3, x * (1 - u)) for x in m.verdict.scale); kit.vis(m.verdict, u < 1)
        x = kit.sm(kit.seg(t, T_B10 - .6, T_B10 - .1))                  # B10's stands sink into the steps, its pins lift
        for tr in (st.quiet, st.noisy):
            for l in range(3):
                s = _stand(tr, l, "B10"); s.e.location.z -= .12 * x; kit.vis(s.e, kit.rest.wanted(s.e) and x < 1)
        for j, tr in enumerate((st.quiet, st.noisy)): m.pins[j].lift(_pin_at(tr, 0), kit.seg(t, T_B10 - 1.2, T_B10 - .9))
    else:
        kit.stage(t, show=False, past=False, light=dict(color=(1, .35, .19)))
        deal = "B10" if t < 6.25 else "B11"
        st.pose(t, quiet=1.0, noisy=1.0, deal=deal)
        if t < 6.25:
            for w in st.deals["B10"]: kit.grow(getattr(w, "e", w), 1 - kit.sm(kit.seg(t, 6.0, 6.25)))
        elif t < 7.2: st.show_deal("B11", kit.seg(t, 6.25, 7.0))
        st.noise(None, True)
        m.rise(1.0)
        m.stick_on_strip(1e-3, 1.0, None)
    _real(t, st, m, F, mk, g)
    # The small game board of B10 and B10's card on it go in 0.3 s; the real table grows in its place.
    gone = kit.sm(kit.seg(t, T_SWAP - .3, T_SWAP)); bd = st.board.e if hasattr(st.board, "e") else st.board
    if gone < 1:
        for o in (bd, S.b10.S.card.e):
            if kit.rest.wanted(o): o.scale = tuple(max(1e-3, x * (1 - gone)) for x in o.scale)
    else: kit.vis(bd, False); kit.vis(S.b10.S.card.e, False)
    S.table.put(show=t >= T_SWAP)          # whole at once: its rim is not under its root, so a growing table would cut its cards
    S.signs.show(t)


def _real(t, st, m, F, mk, g):
    """Everything of the real decision: the table, the strip of brass, the races, the 840 plates, the bar, the stick, the card."""
    # The brass strip rises (0.5 s, outb).
    x = kit.outb(kit.seg(t, .6, 1.1))
    if x > 0: S.brass.location.z = -.25 * (1 - x); kit.vis(S.brass, True)
    if t < T_B10: return
    q, n = st.quiet, st.noisy
    # The candidates rise; two short races on the first 12 worlds.
    st.show_stands("B11", rise=kit.seg(t, 6.0, 6.5))
    T_Q, T_N, DT = mk["quiet_race"], mk["noisy_race"], mk["race_dt"]
    Q = [tuple(r[:LANES]) for r in S.tb["quiet"][:12]]
    N = [tuple(4 if p is None else p for p in r[:LANES]) for r in S.tb["noisy"][:12]]
    st.race(q, Q, T_Q, DT, t, rest=t > T_Q + 12 * DT + .5)
    if t >= T_N - .1:
        now = st.race(n, N, T_N, DT, t, rest=t > T_N + 12 * DT + .5)
        if now is not None:
            for j, top in enumerate(st.tops[now]): top.spin(t, T_N + now * DT, (now + j) % 6)
    _stand(q, S.pinned).flag(CREAM_HEX, kit.seg(t, T_Q + 12 * DT + .1, T_Q + 12 * DT + .4))
    _stand(n, S.noisy).flag(RED_HEX, kit.seg(t, T_N + 12 * DT + .1, T_N + 12 * DT + .4))
    # The pin goes into the pinned move on both tracks; both lift when the bar clears the stick.
    T_PIN, T_LIFT = mk["pin"], mk["pins_lift"]
    for j, tr in enumerate((q, n)):
        if t < T_LIFT: m.pins[j].drive(_pin_at(tr, S.pinned), kit.seg(t, T_PIN + .2 * j, T_PIN + .2 * j + .25)); ring = kit.seg(t, T_PIN + .2 * j + .2, T_PIN + .2 * j + .5)
        else: m.pins[j].lift(_pin_at(tr, S.pinned), kit.seg(t, T_LIFT, T_LIFT + .3)); ring = 1 - kit.seg(t, T_LIFT, T_LIFT + .3)
        m.pins[j].base(tr.gate(S.pinned), ring)          # the ring lies FLAT over the stand top
    # Both picks stand at the front.
    f = .15 * kit.sm(kit.seg(t, T_N + 12 * DT + .5, T_N + 12 * DT + .9))
    if f > 0:
        _stand(q, S.pinned).put(q.gate(S.pinned) - Vector((0, f, 0))); _stand(n, S.noisy).put(n.gate(S.noisy) - Vector((0, f, 0)))
    # The 840 worlds rain onto the rail: plate w falls 0.30 into its stack in 0.15 s. They all land in 3.0 s (story: tile_gap).
    T_T = mk["tiles"]; gap = min(mk["tile_gap"], 3.0 / len(S.tiles)); T_END = T_T + gap * len(S.tiles) + .15
    T_BAR = T_END + .3; diff, bar2 = S.val
    sink = kit.sm(kit.seg(t, T_BAR, T_BAR + .8))                        # the stacks fall into the bar
    if t >= T_T and sink < 1:
        for w, o in enumerate(S.plates):
            x = kit.seg(t, T_T + gap * w, T_T + gap * w + .15)
            if x <= 0: break
            # outc, not outb: an ease that overshoots would put the plate into the plate under it.
            o.location = _stack_place(w) + Vector((0, 0, .30 * (1 - kit.outc(x))))
            # The stacks drain into the rail: each stack goes down by its own height, and a plate goes out of sight when its foot
            # reaches the slot plate. The plates keep their PITCH, so no two plates touch.
            o.location.z -= sink * PITCH * (len(S.plates) // 12 + 1)
            kit.vis(o, o.location.z >= S.m.slot(w % 12).z - 1e-6)
    # The bar: the real mean difference; the stick: two standard errors. The tip passes the notch and glows red.
    if t >= T_BAR: m.show_bar(diff * kit.sm(kit.seg(t, T_BAR, T_BAR + .8)), glow=kit.seg(t, T_BAR + 1.2, T_BAR + 1.4))
    if t >= T_BAR + .8: m.stick_on_strip(max(1e-3, PER * bar2 * kit.outb(kit.seg(t, T_BAR + .8, T_BAR + 1.2))), 1.0, None)
    # The queen of spades leaves the hand and lands on the 9 of spades, heavy; the noisy pick's card on its stand goes.
    T = S.table; u = kit.seg(t, mk["card_flies"], mk["card_flies"] + .8)
    if u > 0:
        a = Vector(S.qs.location); b = Vector((.06 * TABLE_K, .0, T.card_z(1, .9 * TABLE_K)))
        S.qs.location = a.lerp(b, kit.inc(u)) + Vector((0, 0, .25 * math.sin(math.pi * u))); S.qs.rotation_euler = (0, 0, kit.lerp(S.qs.rotation_euler.z, -.12, kit.sm(u)))
        kit.vis(_stand(n, S.noisy).cards[0], u < .05)
