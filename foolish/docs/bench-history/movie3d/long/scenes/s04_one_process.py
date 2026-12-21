"""S04 M0: one process and a clock. Inside the open doll stand a green game table, a wall clock and an out-tray.
The hero move plays slowed (5,700 times). From 17.5 s the clock runs in real time: its hand turns once in 1 s.
A board for seat B drops into the tray and waits there until the hand passes 12; then the tray tips and the boards leave together.
Everything on the stage is a function of t: the boards, their slots and their flights come from a table made in build()."""
import math

import numpy as np
from mathutils import Euler, Vector

ID = "S04"
POOL = 16
TILT = .5                       # the tip of the tray, radians
FALL, FLIGHT = .45, 1.2         # a board drops in 0.45 s and flies to phone B in 1.2 s
FIRST_TICK = 19.8               # row marks["first_tick"]
SLOTS = [(0, -.05), (.13, -.05), (-.13, -.05), (.0, .06), (.13, .06), (-.13, .06), (.24, .0), (-.24, .0)]
NEW, MEMORY = "8S", "every game, in memory"      # the card on the table after the restart; the sign of the table
FRESH, FIRST_CARD = 15.8, 17.2                  # the sign "A new game starts." on the empty table, then its first card
NEAR = Vector((2.75, -.45, 0))     # phone B in the wide shot
SHOTS = [(6.3, -8, 26, 7.4, (-1.7, -1.1, .8), 34),               # the card leaves phone A in the frame
         (19.0, -12, 22, 3.7, (.2, .2, 1.27), 42), (27.0, -12, 22, 3.7, (.2, .2, 1.27), 42), (29.0, 5, 25, 5.3, (1.2, -.2, 1.2), 38), (39.0, 5, 25, 5.1, (1.2, -.2, 1.2), 38)]     # in place of the keys of the row
BH = .66 * .24                   # the height of a board in the tray, rig units


def build(k):
    global keys, home, fresh, kit, st, table, clock, tray, hero, swarm, flights, boards, answer, sched, tips, pend, hand, tfelt, game, tilt_parts, trips
    kit = k
    mats, mesh = kit.mats, kit.mesh
    from kit.mats import CREAM, GOLD, INK, RED, WOOD, hexc, mat
    from kit.mesh import ball, box, empty, lathe, obj, ring
    st = kit.machine("stage")
    hero = kit.hero(); kit.phone("A"); kit.phone("B")

    # the game table, with the cards of the game on it
    table = kit.actor("table", (-.58, -.05, .05), port=(0, 0, .4), centre=(0, 0, .36), parent=st.e, lsize=.09, plate_at=(0, -.4, .1), tilt=.3)
    e = table.e
    lathe("tt", [(1e-4, .30), (.34, .30), (.35, .315), (.35, .345), (.33, .355), (1e-4, .355)], e, [WOOD], n=48)
    tfelt = mat("tfelt", hexc("#0c5c3a"), 0, .8, emit=(1, .72, .2), es=0)
    lathe("tf", [(1e-4, .357), (.31, .357)], e, [tfelt], n=48); ring("tg", .325, .008, e, GOLD, (0, 0, .357))
    for i in range(3):
        a = i * math.tau / 3 + .5; lathe("tl", [(.02, 0), (.026, .03), (.02, .08), (.03, .30)], e, [WOOD], (math.sin(a) * .2, -math.cos(a) * .2, 0), 16)
    game = empty("game", e)
    for i, c in enumerate(("KS", "7D", "QC", "9H", "JS")):
        o = obj("gc", kit.cards.small(c), game, loc=(-.2 + i * .1, .05 * math.sin(i * 2.1), .362 + i * .001)); o.scale = (.8,) * 3; o.rotation_euler = (0, 0, .35 * math.sin(i * 1.7))

    fresh = empty("fresh", e)                                  # the game after the restart: one card, the same card as on the boards of seat B
    o = obj("gc", kit.cards.small(NEW), fresh, loc=(0, 0, .362)); o.scale = (1.5,) * 3; o.rotation_euler = (0, 0, .12)
    kit.own_plates("table"); s = kit.s; table.make_plate(next(p.t for p in s.plates if p.obj == "table"), MEMORY)
    table.make_plate(s.marks["restart"], ""); table.make_plate(FRESH, "A new game starts."); table.make_plate(27.8, MEMORY)

    # the wall clock: a case, a face with a hand, and a pendulum behind a small window
    clock = kit.actor("clock", (.25, .50, .05), port=(0, -.2, .86), centre=(0, -.3, .55), parent=st.e, lsize=.115, plate_at=(0, -.17, .0), tilt=1e-3)
    c = clock.e
    box("cb", .96, .30, .17, c, WOOD, (0, 0, 0), .02)          # the plate "1 s timer" is on the front of this block
    box("cl", .74, .22, .44, c, WOOD, (0, 0, .07), .02)
    box("cw", .52, .01, .25, c, CREAM, (0, -.112, .205), .004); box("cwf", .57, .008, .30, c, GOLD, (0, -.108, .18), .004)
    box("cu", .86, .22, .88, c, WOOD, (0, 0, .50), .03)
    ring("cr2", .45, .02, c, GOLD, (0, -.12, .94), (math.pi / 2, 0, 0))
    hand = kit.props.clock(c, .40, (0, -.115, .94), INK)
    for o in hand.parent.children:                             # a pale face with dark marks, so that the red hand reads
        if o.name.startswith("cf"): o.data.materials[0] = CREAM
        if o.name.startswith("ct"): o.data.materials[0] = INK; o.scale = (2.0, 1.35, 1)
    pend = empty("pendulum", c); pend.location = (0, -.125, .45)
    box("prod", .018, .010, .17, pend, INK, (0, 0, -.17), 0); lathe("pbob", [(1e-4, -.012), (.045, -.012), (.05, 0), (.045, .012), (1e-4, .012)], pend, [RED], (0, -.004, -.18), 24).rotation_euler = (math.pi / 2, 0, 0)

    # the out-tray under the clock face
    tray = kit.actor("tray", (.30, -.32, .05), port=(0, 0, .14), centre=(0, 0, .1), parent=st.e)
    tilt_parts = empty("trayplate", tray.e)
    box("tp", .76, .40, .025, tilt_parts, WOOD, (0, 0, 0), .008); box("tpg", .78, .42, .012, tilt_parts, GOLD, (0, 0, -.012), .004)
    box("tw", .76, .02, .09, tilt_parts, GOLD, (0, .20, 0), .006); box("tl", .02, .40, .09, tilt_parts, GOLD, (-.38, 0, 0), .006)

    kit.name("trayplate", tray)
    swarm = kit._once("swarm dust", lambda: kit.cards.Swarm("dust", 90, (.03, .042, .004)))
    r = kit.nrng("m0 dust"); ang = r.uniform(0, math.tau, 90); rad = .27 * np.sqrt(r.uniform(0, 1, 90))
    global dust_o, dust_v
    dust_o = np.stack([rad * np.cos(ang), rad * np.sin(ang), r.uniform(.36, .42, 90)], 1).astype(np.float32) * .8
    dust_v = np.stack([r.normal(0, .14, 90), r.normal(0, .14, 90), r.uniform(.12, .4, 90)], 1).astype(np.float32)

    # the boards: a pool; the table of drops, slots and leaves is made here
    boards = [kit.board(f"m0b{i}", table=(NEW,), own=("6C", "TS", "8H", "KD"), other=5) for i in range(POOL)]
    answer = kit.board("m0answer", table=("AH",), own=("9S", "JC", "7D", "QS", "TH"), other=5)
    sign = empty("answer sign", answer.e); sign.rotation_euler = (-math.pi / 2, 0, 0)
    kit.actor("answer_sign", e=sign, lsize=.26, plate_at=(0, 0, -.76), tilt=1e-3).make_plate(kit.s.demo[1].t0, "the answer")
    rr = kit.nrng("m0 boards"); drops = [18.5, 19.9, 20.25]; t = 21.3
    while t < 29.9: drops.append(t); t += float(rr.uniform(.3, .8))
    t = 30.0
    while t < 37.3: drops.append(t); t += .24           # the last boards reach phone B at 39.1 s, before the camera moves on
    sched, taken = [], {}
    for i, d in enumerate(drops):
        land = d + FALL; n = math.ceil((land - FIRST_TICK) / 1.0 - 1e-9); leave = FIRST_TICK + n
        slot = next(s for s in range(len(SLOTS)) if all(taken.get(s, -1) <= land for _ in (0,)))
        taken[slot] = leave + .1
        sched.append(dict(i=i, d=d, land=land, leave=leave, slot=slot, arrive=leave + .1 + FLIGHT, pool=i % POOL))
    for a in sched:
        for b in sched:
            if b["i"] > a["i"] and b["pool"] == a["pool"]: assert b["d"] >= a["arrive"], f"pool board {a['pool']} is not free"
    tips = sorted({a["leave"] for a in sched})
    # In the close shots phone B goes to a place near the doll, out of the frame; so the wide shot can stand closer. It goes home before the card.
    home = kit.phone("B").loc.copy(); port_b = kit.port("phoneB") - home + NEAR
    keys = [x for x in kit.s.keys if x[0] != 6 and not 17.5 < x[0] < 40] + [type(kit.s.keys[0])(*x) for x in SHOTS]; keys.sort(key=lambda x: x[0])
    cen = kit.place("tray")
    for a in sched:
        p0 = tray_pos(cen, a["slot"], TILT); a["path"] = kit.paths.Path(p0, port_b, lift=.3)
    # POST /attack, the answer, the board for seat B: low arcs, so that no flight crosses the text zones
    inside = Vector((0, -.2, 1.6))             # the card stops above the chest of the doll, then drops to the table
    trips = [kit.trip(h.frm, inside if i == 0 else port_b if h.to == "phoneB" else h.to, h.via or (), back=False, color="gold", lift=lf, t0=h.t0, t1=h.t1, hop=h) for i, (h, lf) in enumerate(zip(kit.s.demo, (.52, .5, .3)))]
    for b in boards + [answer]:
        todo = [b.e]
        while todo: x = todo.pop(); kit.rest.GHOSTLY.add(x.name); todo += x.children      # a tile does not hide the tray from gate G3
    flights = trips


def tray_pos(cen, slot, th):
    x, y = SLOTS[slot]; z = BH / 2 + .02
    return cen + Vector((x * math.cos(th) + z * math.sin(th), y, -x * math.sin(th) + z * math.cos(th)))


def tip(t):
    """The tray tips at each tick where boards leave."""
    out = 0.0
    for L in tips:
        d = t - L
        if -.01 < d < .7: out = max(out, TILT * kit.sm(kit.seg(d, 0, .1)) * (1 - kit.sm(kit.seg(d, .35, .65))))
    return out


def hand_phase(t):
    """Turns of the clock hand: still before 17.5 s, a smooth start in 0.6 s, then one turn a second, at 12 o'clock when a tick sounds."""
    D = .6
    if t <= 17.5: return -2.0
    if t < 17.5 + D: x = (t - 17.5) / D; return -2.0 + D * (x ** 3 - x ** 4 / 2)
    return t - FIRST_TICK


def pose(t):
    row, seg, sm, outb, lerp = kit.s, kit.seg, kit.sm, kit.outb, kit.lerp
    op = sm(seg(t, 1.0, 3.6)) if t < 46 else 1 - sm(seg(t, 46.0, 48.5))
    ring_ = kit.ring_down(t - row.marks["restart"], 34.0, 4.5) if row.marks["restart"] <= t < row.marks["restart"] + 2 else 0.0
    kit.stage(t, open=op, yaw=7 * ring_, sq=1 - .04 * abs(ring_))
    kit.dress(0)
    kit.look(*kit.keyed(t, keys))
    near = sm(seg(t, 13.0, 16.0)) * (1 - sm(seg(t, 39.1, 40.2))); kit.phone("B").put(home.lerp(NEAR, near))
    st.place(op)
    table.put(); tray.put(); clock.put(s=.82)
    amp = sm(seg(t, 17.5, 18.3))
    hand.rotation_euler = (0, 0, -math.tau * hand_phase(t))
    pend.rotation_euler = (0, .38 * amp * math.sin(math.pi * (t - FIRST_TICK)), 0)
    tilt_parts.rotation_euler = (0, tip(t), 0)
    cen = kit.place("tray")

    # the game: dust at the restart, then an empty table and a new game. The old cards and the ace do not come back.
    rs = row.marks["restart"]
    tb = 1 - sm(seg(t, rs, rs + .5)) + sm(seg(t, rs + 1.0, rs + 1.6))
    tb = min(tb, 1.0)
    table.put(s=max(tb, 2e-3), show=tb > 2e-3)
    kit.grow(game, 1 - sm(seg(t, rs, rs + .35))); kit.grow(fresh, outb(seg(t, FIRST_CARD, FIRST_CARD + .5)))
    g = math.exp(-max(t - 9.3, 0) * 2.0) * (t >= 9.3) * (t < rs)
    tfelt_dial = kit.mats.dial(tfelt); tfelt_dial.default_value = 3.5 * g
    if rs <= t < rs + 1.8:
        u = t - rs; c = kit.place("table"); sc = 1 - sm(seg(u, .5, 1.2))
        pos = (dust_o + dust_v * u + np.array([0, 0, -.04 * u * u], np.float32)) + np.array([c.x, c.y, c.z - .36 * .8], np.float32)
        swarm.set(pos.astype(np.float32), np.stack([dust_v[:, 0] * u * 3, dust_v[:, 1] * u * 3, dust_v[:, 2] * u * 4], 1).astype(np.float32), np.ones(90, np.float32) * sc)
    else: swarm.set(np.zeros((0, 3), np.float32), np.zeros((0, 3), np.float32), 1.0)

    # the hero move: A into the doll, onto the table; the studs
    tin, tans, tboard = trips
    ph = kit.phone("A"); pb = kit.phone("B")
    hand_a = ["AH", "9S", "JC", "7D", "QS", "TH"]
    done_a = 11.5 <= t < rs
    ph.show(own=hand_a if t < 5.2 or t >= rs else hand_a[1:], other=6, table=["AH"] if done_a else [], glow=math.exp(-(t - 11.5) * 3.5) if done_a else None) if t < 40 else ph.show()
    hs = None
    kit.tag_size("ace", 1 - sm(seg(t, 7.3, 7.7)))            # the plate goes before the card is in front of the table
    if row.hero[0] <= t:
        hide = t >= rs
        if t < 9.0: kit.fly(hero, [tin], t, s=.7, fade=9.4)
        else:
            top = Vector(kit.place("table")) + Vector((0, 0, .63 * .42 / 2 + .01))
            p = Vector((0, -.2, 1.6)).lerp(top, sm(seg(t, 9.0, 9.9)))
            tin.draw(t, 9.4); kit.face(hero, p, (0, .55 * sm(seg(t, 9.0, 9.7)), 0), lerp(.8, .42, sm(seg(t, 9.0, 9.7))))
        if hide: kit.vis(hero, False)
        hero.studs([0, sm(seg(t, 9.8, 10.05)), .5 * sm(seg(t, 13.0, 13.25)), 0])
    # the answer: a copy of the board flies back to phone A
    tans.draw(t, 11.8)
    if tans.t0 <= t < tans.t1 + .01: kit.face(answer, tans.at(t), (0, 0, 0), lerp(.38, .30, sm(seg(t, 10.9, 11.5))))
    else: kit.face(answer, (0, 0, 0), s=0)

    # the boards of seat B
    live = set()
    for a in sched:
        b = boards[a["pool"]]; tt = t - a["d"]
        if t < a["d"] or t >= a["arrive"]: continue
        live.add(a["pool"])
        if t < a["land"]:
            u = tt / FALL; p = tray_pos(cen, a["slot"], 0) + Vector((0, 0, .38 * (1 - u * u))); kit.face(b, p, (0, 0, .5 * (1 - u)), .24)
        elif t < a["leave"] + .1:
            kit.face(b, tray_pos(cen, a["slot"], tip(t)), (0, 0, 0), .24)
        else:
            u = (t - a["leave"] - .1) / FLIGHT; e = sm(u)
            if a["i"] == 0: tboard.draw(t, a["arrive"] + .3)
            kit.face(b, a["path"].at(e), (0, 0, 0), lerp(.24, .42, 4 * e * (1 - e)) * lerp(1, .5, e ** 3) * (1 - sm(seg(u, .8, .97))))        # it is gone before it covers the card on the screen
    for i, b in enumerate(boards):
        if i not in live: kit.face(b, (0, 0, 0), s=0)
    arrived = [x for x in (a["arrive"] for a in sched) if x <= t]
    if t < 40:
        if arrived: pb.show(own=None, other=6, table=[NEW], glow=math.exp(-(t - max(arrived)) * 3.5))
