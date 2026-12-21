"""B15 A table with nobody at it (STORYBOARD_BOTS "B15", BP-H).

A bot had no process. A rented function (the green doll 3) did the bot's turn in eight steps on the step rail: wake, token, kernel, row,
think, write, push, wait. Three things could wake it: a player's move, a browser tab, the clock in the database.

story.py has only a skeleton row for B15 (no doll, no texts). ROW below copies it and adds the doll, the keys and the words of the
storyboard; WP0c copies them into story.py, then ROW goes."""
import math

from mathutils import Matrix, Vector


ID = "B15"
LEN = 38.0

# The step times: (t, stud). Steps 4 to 8 run again fast for Vienna from 27.0.
STEPS = [(10.0, 1), (12.2, 2), (14.4, 3), (16.5, 4), (18.6, 5), (22.0, 6), (25.5, 7), (26.6, 8), (27.0, 4),
         (27.2, 5), (27.55, 6), (27.9, 7), (28.25, 8), (28.6, 4)]
RISE = (5.6, 6.9)           # the cold start, shown at its real length
GONE = (29.6, 30.1)         # the function doll sinks
WAKES = [(32.0, "phone A"), (33.0, "phone B"), (34.0, "cron")]
MOVE, ANSWER, MADRID, VIENNA = "9D", "QS", "7S", "8H"
WS, WR = 1.6, .56          # the four toy worlds: scale, and the ring they stand on


def build(k):
    global kit, T, trips, cards_, stage_disc, hatch, worlds, marbles, kites, row_card, letter
    kit = k
    from kit import fake, turn, worlds as W
    T = fake.stage(kit)
    kit.own_plates("stud")
    for a_ in (*T.phones.values(), T.cron): a_.lsize = a_.lsize * 1.8       # the wake-up labels are read from the town camera
    for a_, ls in ((T.token, .085), (T.crate, .09), (T.meter, .075), (T.seed, .09)): a_.lsize = ls       # the plates were as wide as the doll and hid it
    for n, o in (("lease token", T.token), ("kernel crate", T.crate), ("step rail", T.rail), ("bots table", T.table)): kit.name(n, o)
    cards_ = {c: kit.card(c) for c in (MOVE, ANSWER, MADRID, VIENNA, "6C", "JH")}
    trips = dict(move=[kit.trip("phone A", "doll", "kong", t0=5.0, t1=5.6, back=False)],
                 answer=[kit.trip("doll", "phone A", "kong", t0=9.3, t1=9.9, back=False)],
                 wake_a=[kit.trip("phone A", "doll", "kong", t0=32.0, t1=32.6, back=False)],
                 wake_b=[kit.trip("phone B", "doll", t0=33.0, t1=33.6, back=False, color="amber")])
    a = kit.actor("open stage"); stage_disc = a
    kit.lathe("open stage wood", [(1e-4, .975), (.98, .975), (.98, .985), (1e-4, .985)], a.e, [kit.mats.WOOD], n=64)
    h = kit.actor("floor hatch"); hatch = h
    kit.ring("hatch ring", .90, .02, h.e, kit.mats.BRASS, (0, 0, .004), n=96)
    kit.lathe("hatch hole", [(1e-4, .002), (.88, .002), (.88, .003), (1e-4, .003)], h.e, [kit.mats.INK], n=96)
    worlds = [W.World(4, f"think world {i}", parent=kit.RIG) for i in range(4)]
    marbles = [kit.ball(f"think marble {i}", .012, kit.RIG, kit.mats.GOLD) for i in range(4)]
    kites = [fake.Kite(f"kite {i}", flag="43" if i >= 2 else None) for i in range(4)]
    row_card = fake.RowCard("row card", ("42", "43"))
    letter = turn.Letter("cron letter")


def _snap(t, t0, dur=.9):
    """The function doll snaps in at t0 and goes after dur: its scale."""
    if not t0 <= t < t0 + dur: return 0.0
    return kit.outb(kit.seg(t, t0, t0 + .15)) * (1 - kit.sm(kit.seg(t, t0 + dur - .12, t0 + dur)))


def _token(u):
    """The token turns its face to the camera (yaw 0) and grows to 1.8 while it is held; u 0 at the hook, 1 at the doll."""
    T.token.e.rotation_euler = (0, 0, T.token.yaw * (1 - u))
    T.token.disc.scale = (1 + .8 * u,) * 3


def _doll(t):
    """kit.stage keywords for the function doll at t."""
    up = kit.seg(t, *RISE); down = kit.seg(t, *GONE)
    hover = -2.5 * (1 - kit.sm(up)) - 2.5 * kit.inc(down)
    show = RISE[0] <= t < GONE[1]
    s = 1.0
    for t0, _ in WAKES:
        x = _snap(t, t0 + .1)
        if x: show, hover, s = True, 0.0, max(x, .01)
    op = kit.sm(kit.seg(t, 14.4, 14.9)) * (1 - kit.sm(kit.seg(t, 29.2, 29.6)))
    yaw = 25 * kit.sm(kit.seg(t, 18.6, 19.2)) * (1 - kit.sm(kit.seg(t, 29.2, 29.6)))
    return dict(show=show, hover=hover, s=s, open=op, yaw=yaw), hover


def pose(t):
    from kit import fake, world
    kw, hover = _doll(t)
    if not getattr(T.meter, "_gone", 0):       # the budget plate goes at 29.5 s: an empty text takes a plate away (kit/actor.py make_plate)
        T.meter._gone = 1
        for a_, t_ in ((T.meter, 29.5), (T.token, 18.6)): a_.plates.append((t_, None)); a_.plates.sort(key=lambda x: x[0])
    kit.stage(t, past=False, beads=False, **kw, **world.air_kw("town green", t))
    T.rest(t)
    T.meter.e.location = (-.05, -.95, -.2); T.meter.e.scale = (1.4, 1.4, 1.4)         # beside the doll, in front of the camera (it was on the back)

    # 0 to 5: the town at rest, the shells dark
    hatch.put(show=-2.45 < hover < -.01)
    T.frost.set(.8 * (1 - kit.sm(kit.seg(t, 6.9, 7.6))) if RISE[0] < t < 7.6 else 0.0)

    # 5 to 10: a player's move, the row out and back, the push
    if 5.0 <= t < 5.6: kit.fly(cards_[MOVE], trips["move"], t, s=.35)
    elif 5.6 <= t < 9.3: kit.vis(cards_[MOVE].e, False)
    T.drawer(0, kit.sm(kit.seg(t, 6.8, 7.1)) * (1 - kit.sm(kit.seg(t, 8.7, 9.0))) + kit.sm(kit.seg(t, 16.2, 16.5)) * (1 - kit.sm(kit.seg(t, 22.6, 22.9))))
    front = kit.Vector((0, -.95, 1.25)); drawer = T.drawer_at(0, 1.0)
    row_card.put(show=False)
    if 7.1 <= t < 8.7:
        u = kit.seg(t, 7.1, 7.6) if t < 8.2 else 1 - kit.seg(t, 8.2, 8.7)
        row_card.put(fake.fly(kit.sm(u), drawer, front, .3)); row_card.show("42", kit.seg(t, 7.6, 7.8) * (1 - kit.seg(t, 8.0, 8.2)))
    if 16.5 <= t < 22.6:
        u = kit.seg(t, 16.5, 17.0) if t < 22.0 else 1 - kit.seg(t, 22.0, 22.6)
        p = fake.fly(kit.sm(u), drawer, kit.Vector((0, -.55, 1.30)), .3)
        row_card.put(p); row_card.show("42" if t < 22.0 else "43", kit.seg(t, 17.0, 17.4) * (1 - kit.seg(t, 21.8, 22.0)))
    v = 41 + kit.sm(kit.seg(t, 8.7, 9.0)) + kit.sm(kit.seg(t, 22.6, 22.9))
    T.dial.show(v); T.dial.lamps(ok=kit.bump(kit.seg(t, 22.5, 22.9)))
    ring = max(kit.bump(kit.seg(t, 9.0, 9.4)), kit.bump(kit.seg(t, 25.5, 25.9)), kit.bump(kit.seg(t, 28.25, 28.45)))
    T.bells2.ring(0, .5 * ring * math.sin(t * 30))
    top = T.bells.port + kit.Vector((0, 0, 1.0))
    for i, (t0, ph) in enumerate(((9.0, "A"), (9.0, "B"), (25.5, "A"), (25.5, "B"))):
        k_ = kites[i]; on = t0 <= t < t0 + .9
        if on: k_.fly(kit.seg(t, t0, t0 + .8), top, T.phones[ph].port + kit.Vector((0, 0, .5)), .8); k_.e.scale = (2.4, 2.4, 2.4)       # the packet of the push: big enough to follow
        else: k_.put(show=False)
    if 9.3 <= t < 9.9: kit.fly(cards_[ANSWER], trips["answer"], t, s=.35)
    else: kit.vis(cards_[ANSWER].e, False)

    # 10 to 14.4: WAKE and TOKEN
    T.rail.pose(t, STEPS)
    T.key.turn(max(0, min(t, 29.2) - 10.0))
    neck = kit.Vector((-.95, -.75, 1.55))       # beside the doll, clear of its body, face to the camera
    if 12.2 <= t < 29.2: T.token.take(neck, kit.seg(t, 12.2, 12.7)); T.token.timer(25 * kit.seg(t, 12.7, 29.2)); _token(kit.sm(kit.seg(t, 12.2, 12.7)))
    elif 29.2 <= t < 29.6: u = kit.seg(t, 29.2, 29.6); T.token.home(u, neck); _token(1 - kit.sm(u))

    # 14.4 to 18.6: KERNEL and ROW
    T.crate.open(kit.seg(t, 14.4, 14.7) * (1 - kit.seg(t, 29.2, 29.6)))
    stage_disc.put(show=kw["open"] > .5)
    rest = T.crate.loc + kit.Vector((-.25, 0, .196)); onstage = kit.Vector((0, 0, .988))
    if 14.9 <= t < 29.7:
        u = kit.seg(t, 14.9, 15.4) if t < 29.2 else 1 - kit.seg(t, 29.2, 29.7)
        p = fake.fly(kit.sm(u), rest, onstage, .7); T.seed.put(p, (0, math.pi / 2 * (1 - kit.sm(u)), 0))

    # 18.6 to 22: THINK, four toy worlds and their marbles
    rise = kit.sm(kit.seg(t, 18.8, 19.3)) * (1 - kit.sm(kit.seg(t, 22.0, 22.5)))
    for i, w in enumerate(worlds):
        a = math.radians(45 + 90 * i); p = kit.Vector((math.sin(a) * WR, -math.cos(a) * WR, .988))
        w.put(p, a, WS * rise, rise > .01)
        if rise > .01:
            q = w.marble(kit.seg(t, 19.3 + .1 * i, 20.3 + .1 * i), 1 + (i * 3) % 4)
            marbles[i].location = p + Matrix.Rotation(a, 3, "Z") @ q * (WS * rise); marbles[i].scale = (WS * rise,) * 3; kit.vis(marbles[i], True)
        else: kit.vis(marbles[i], False)
    T.meter.fill(.25 * kit.sm(kit.seg(t, 18.8, 21.5)) + .75 * kit.sm(kit.seg(t, 27.0, 29.2)))

    # 22 to 29: WRITE, PUSH, WAIT, the fast loop for Vienna
    for i, (t0, c) in ((3, (25.5, MADRID)), (4, (27.9, VIENNA))):
        T.shells[i].light(kit.bump(kit.seg(t, t0, t0 + 1.2)) ** .3 if t0 <= t < t0 + 1.2 else 0.0)
    table = []
    for i, t0, c, sl in ((3, 25.7, MADRID, 1), (4, 28.0, VIENNA, 3)):
        a = T.seat_of(i) + kit.Vector((0, 0, .75)); b = T.table.seat(sl, .25) + kit.Vector((0, 0, .11))
        if t >= t0: kit.face(cards_[c], fake.fly(kit.sm(kit.seg(t, t0, t0 + .6)), a, b, .3), s=.3 + .35 * kit.bump(kit.seg(t, t0, t0 + 1.2)))
        if t >= t0 + .2: table.append(c)
    if t >= 26.6: T.sand.put(); T.sand.run(kit.seg(t, 26.6, 27.1) if t < 27.5 else kit.seg(t, 28.25, 28.6))
    for p in T.phones.values(): p.show(table=[MOVE] + table if t >= 26.2 else [MOVE] if t >= 9.8 else [])

    # 29 to 34: three wake-ups
    if 32.0 <= t < 32.6: kit.fly(cards_["6C"], trips["wake_a"], t, s=.3)
    else: kit.vis(cards_["6C"].e, False)
    if 33.0 <= t < 33.6: kit.fly(cards_["JH"], trips["wake_b"], t, s=.01)
    else: kit.vis(cards_["JH"].e, False)
    if 34.0 <= t < 34.6: letter.put(fake.fly(kit.sm(kit.seg(t, 34.0, 34.6)), T.horn.port, kit.Vector((0, -.4, 1.4)), .6))
    else: letter.put(show=False)
    T.cron.hand.rotation_euler = (0, 0, -math.tau * (kit.seg(t, 33.8, 34.0) / 12 + (t // 1) / 60))
