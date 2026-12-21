"""B15 A table with nobody at it (STORYBOARD_BOTS "B15", BP-H).

A bot had no process. A rented function (the green doll 3) did the bot's turn in eight steps on the step rail: wake, token, kernel, row,
think, write, push, wait. Three things could wake it: a player's move, a browser tab, the clock in the database.

story.py has only a skeleton row for B15 (no doll, no texts). ROW below copies it and adds the doll, the keys and the words of the
storyboard; WP0c copies them into story.py, then ROW goes."""
import copy
import math

from mathutils import Vector

import facts
import story

# kit.doll(k) reads the necklace counts from facts.TRIPS, which the bots film does not have. The town dolls wear no beads here.
# Film manager: put TRIPS = {j: ((), ()) for j in range(8)} in facts.py (or let kit.doll() take 0 and 0), then remove these two lines.
if not hasattr(facts, "TRIPS"): facts.TRIPS = {j: ((), ()) for j in range(8)}

ID = "B15"
LEN = 38.0

TW = (0, 36, 9.2, (0.3, 0.2, 0.6), 30)
TF = (-6, 30, 5.0, (-0.2, -0.3, 1.0), 36)
TFP = (-6, 30, 4.7, (-0.4, -0.4, 0.9), 36)          # TF pushed 6% to the crate
CLOSE = (-2, 34, 3.8, (-0.1, -0.4, 1.3), 40)
PHONES = (0, 30, 7.0, (0, -2.2, 0.7), 30)
KEYS = [(0, TW), (4.4, TW), (5.8, TF), (14.2, TF), (15.6, TFP), (18.0, TFP), (19.4, CLOSE), (21.6, CLOSE), (23.0, TW), (33.6, TW), (35.0, PHONES), (36.4, PHONES), (LEN, TW)]

CAPS = [(0.6, 3.3, "The game ran on rented services. No program stayed awake for a game."), (3.4, 5.1, "A bot had no process. It was a name in a row."),
        (5.2, 10.1, "A player's move woke a function. It loaded the row, played and wrote the row back."),
        (10.2, 12.3, "Then the same function played for the bots. Step 1: it stays awake."), (12.4, 14.5, "Step 2: it takes the game's one token."),
        (14.6, 16.6, "Step 3: it loads the kernel, with each bot's brain inside."), (16.7, 18.7, "Step 4: it loads the game's row: the board, the log, the version."),
        (18.8, 22.1, "Step 5: the kernel thinks for Madrid. Its seed comes from the row."), (22.2, 23.7, "Step 6: it writes the row back, if the version is still 42."),
        (23.8, 25.5, "Step 7: a push. Now each screen sees Madrid play."), (25.6, 27.1, "Step 8: it waits, then plays the next bot."),
        (27.2, 29.3, "At 2 seconds of CPU the function must stop."), (29.4, 34.1, "Three things could wake it again: a player's move, a browser tab, a clock in the database."),
        (34.2, 36.1, "On each screen it looked like one live table."), (36.2, LEN, "Each step of that turn could break.")]

# The step times: (t, stud). Steps 4 to 8 run again fast for Vienna from 27.0.
STEPS = [(10.0, 1), (12.2, 2), (14.4, 3), (16.5, 4), (18.6, 5), (22.0, 6), (23.6, 7), (25.4, 8), (26.9, 4),
         (27.0, 5), (27.35, 6), (27.7, 7), (28.05, 8), (28.4, 4)]
RISE = (5.6, 6.9)           # the cold start, shown at its real length
GONE = (29.3, 29.8)         # the function doll sinks
WAKES = [(30.0, "phone A"), (31.4, "phone B"), (32.8, "cron")]
MOVE, ANSWER, MADRID, VIENNA = "9D", "QS", "7S", "8H"


def _row():
    s = copy.copy(story.scene(ID))
    s.k, s.keys, s.texts, s.plates, s.sounds, s.hops, s.demo, s.see, s.marks = 3, [], [], [], [], [], [], [], {}
    for t, k in KEYS: s.key(t, k)
    s.text("TITLE", 0.0, 5.0, "A table with nobody at it"); s.text("DATE", 0.0, 5.0, "2025 to 2026")
    for t0, t1, c in CAPS: s.text("CAP", t0, t1, c)
    return s


ROW = _row()


def build(k):
    global kit, T, trips, cards_, labels, stage_disc, hatch, worlds, marbles, kites, row_card, letter
    kit = k
    from kit import fake, turn, worlds as W
    T = fake.stage(kit)
    cards_ = {c: kit.card(c) for c in (MOVE, ANSWER, MADRID, VIENNA, "6C", "JH")}
    trips = dict(move=[kit.trip("phone A", "doll", "kong", t0=5.0, t1=5.6, back=False)],
                 answer=[kit.trip("doll", "phone A", "kong", t0=9.3, t1=9.9, back=False)],
                 wake_a=[kit.trip("phone A", "doll", "kong", t0=30.0, t1=30.6, back=False)],
                 wake_b=[kit.trip("phone B", "doll", t0=31.4, t1=32.0, back=False, color="amber")])
    labels = {lab: kit.label(lab, size) for lab, size in (("a bot: no process", .16), ("cold start: about 1.3 s", .14), ("a warm call: about 0.45 s", .14),
              ("still running after the answer", .12), ("one loop for each game, 25 s", .12), ("about 0.5 s of thought", .12),
              ("CPU budget: 2 s for each call", .12), ("a move", .14), ("a browser tab", .14), ("each 10 s", .14))}
    a = kit.actor("open stage"); stage_disc = a
    kit.lathe("open stage wood", [(1e-4, .975), (.70, .975), (.70, .985), (1e-4, .985)], a.e, [kit.mats.WOOD], n=64)
    h = kit.actor("floor hatch"); hatch = h
    kit.ring("hatch ring", .90, .02, h.e, kit.mats.BRASS, (0, 0, .004), n=96)
    kit.lathe("hatch hole", [(1e-4, .002), (.88, .002), (.88, .003), (1e-4, .003)], h.e, [kit.mats.INK], n=96)
    worlds = [W.World(4, f"think world {i}", parent=kit.RIG) for i in range(4)]
    marbles = [kit.ball(f"think marble {i}", .012, kit.RIG, kit.mats.GOLD) for i in range(4)]
    kites = [fake.Kite(f"kite {i}", flag="43" if i >= 2 else None) for i in range(4)]
    row_card = fake.RowCard("row card", ("42", "43"))
    letter = turn.Letter("cron letter")


def _snap(t, t0, dur=.6):
    """The function doll snaps in at t0 and goes after dur: its scale."""
    if not t0 <= t < t0 + dur: return 0.0
    return kit.outb(kit.seg(t, t0, t0 + .15)) * (1 - kit.sm(kit.seg(t, t0 + dur - .12, t0 + dur)))


def _doll(t):
    """kit.stage keywords for the function doll at t."""
    up = kit.seg(t, *RISE); down = kit.seg(t, *GONE)
    hover = -2.5 * (1 - kit.sm(up)) - 2.5 * kit.inc(down)
    show = RISE[0] <= t < GONE[1]
    s = 1.0
    for t0, _ in WAKES:
        x = _snap(t, t0 + .2)
        if x: show, hover, s = True, 0.0, max(x, .01)
    op = kit.sm(kit.seg(t, 14.4, 14.9)) * (1 - kit.sm(kit.seg(t, 28.9, 29.3)))
    yaw = 25 * kit.sm(kit.seg(t, 18.6, 19.2)) * (1 - kit.sm(kit.seg(t, 28.9, 29.3)))
    return dict(show=show, hover=hover, s=s, open=op, yaw=yaw), hover


def pose(t):
    from kit import fake, world
    kw, hover = _doll(t)
    kit.stage(t, past=False, beads=False, **kw, **world.air_kw("town green", t))
    T.rest(t)
    for o in labels.values(): kit.vis(o, False)
    def lab(s, p, t0, t1):
        if t0 <= t < t1: kit.face(labels[s], kit.Vector(p))

    # 0 to 5: the town at rest, the shells dark
    lab("a bot: no process", (-2.2, 1.4, 1.35), 0.6, 5.0)
    hatch.put(show=-2.45 < hover < -.01)
    T.frost.set(.8 * (1 - kit.sm(kit.seg(t, 6.9, 7.6))) if RISE[0] < t < 7.6 else 0.0)
    lab("cold start: about 1.3 s", (1.3, -.6, 2.0), 5.8, 8.0); lab("a warm call: about 0.45 s", (1.3, -.6, 2.0), 8.0, 10.0)

    # 5 to 10: a player's move, the row out and back, the push
    if 5.0 <= t < 5.6: kit.fly(cards_[MOVE], trips["move"], t, s=.35)
    elif 5.6 <= t < 9.3: kit.vis(cards_[MOVE].e, False)
    T.drawer(0, kit.sm(kit.seg(t, 6.8, 7.1)) * (1 - kit.sm(kit.seg(t, 8.7, 9.0))) + kit.sm(kit.seg(t, 16.2, 16.5)) * (1 - kit.sm(kit.seg(t, 22.6, 22.9))))
    front = kit.Vector((0, -.95, 1.25)); drawer = T.drawer_at(0, 1.0)
    row_card.put(show=False)
    if 7.1 <= t < 8.7:
        u = kit.seg(t, 7.1, 7.6) if t < 8.2 else 1 - kit.seg(t, 8.2, 8.7)
        row_card.put(fake.fly(kit.sm(u), drawer, front, .3)); row_card.show("42", 0)
    if 16.5 <= t < 22.6:
        u = kit.seg(t, 16.5, 17.0) if t < 22.0 else 1 - kit.seg(t, 22.0, 22.6)
        p = fake.fly(kit.sm(u), drawer, kit.Vector((0, -.55, 1.30)), .3)
        row_card.put(p); row_card.show("42" if t < 22.0 else "43", kit.seg(t, 17.0, 17.4) * (1 - kit.seg(t, 21.8, 22.0)))
    v = 41 + kit.sm(kit.seg(t, 8.7, 9.0)) + kit.sm(kit.seg(t, 22.6, 22.9))
    T.dial.show(v); T.dial.lamps(ok=kit.bump(kit.seg(t, 22.5, 22.9)))
    ring = max(kit.bump(kit.seg(t, 9.0, 9.4)), kit.bump(kit.seg(t, 23.6, 24.0)), kit.bump(kit.seg(t, 27.7, 27.9)))
    T.bells2.ring(0, .5 * ring * math.sin(t * 30))
    top = T.bells.port + kit.Vector((0, 0, 1.0))
    for i, (t0, ph) in enumerate(((9.0, "A"), (9.0, "B"), (23.6, "A"), (23.6, "B"))):
        k_ = kites[i]; on = t0 <= t < t0 + .9
        if on: k_.fly(kit.seg(t, t0, t0 + .8), top, T.phones[ph].port + kit.Vector((0, 0, .5)), .8)
        else: k_.put(show=False)
    if 9.3 <= t < 9.9: kit.fly(cards_[ANSWER], trips["answer"], t, s=.35)
    else: kit.vis(cards_[ANSWER].e, False)

    # 10 to 14.4: WAKE and TOKEN
    T.rail.pose(t, STEPS)
    T.key.turn(max(0, min(t, 28.8) - 10.0))
    lab("still running after the answer", (.9, .2, 2.4), 10.2, 12.2)
    neck = kit.Vector((0, -.66, 1.50))
    if 12.2 <= t < 28.8: T.token.take(neck, kit.seg(t, 12.2, 12.7)); T.token.timer(25 * kit.seg(t, 12.7, 28.8))
    elif 28.8 <= t < 29.3: T.token.home(kit.seg(t, 28.8, 29.3), neck)
    lab("one loop for each game, 25 s", (.9, -.7, 1.9), 12.6, 14.4)

    # 14.4 to 18.6: KERNEL and ROW
    T.crate.open(kit.seg(t, 14.4, 14.7) * (1 - kit.seg(t, 29.2, 29.5)))
    stage_disc.put(show=kw["open"] > .5)
    rest = T.crate.loc + kit.Vector((-.25, 0, .196)); onstage = kit.Vector((0, 0, .988))
    if 14.9 <= t < 29.4:
        u = kit.seg(t, 14.9, 15.4) if t < 28.9 else 1 - kit.seg(t, 28.9, 29.4)
        p = fake.fly(kit.sm(u), rest, onstage, .7); T.seed.put(p, (0, math.pi / 2 * (1 - kit.sm(u)), 0))

    # 18.6 to 22: THINK, four toy worlds and their marbles
    rise = kit.sm(kit.seg(t, 18.8, 19.3)) * (1 - kit.sm(kit.seg(t, 21.6, 22.0)))
    for i, w in enumerate(worlds):
        a = math.radians(45 + 90 * i); p = kit.Vector((math.sin(a) * .47, -math.cos(a) * .47, .988))
        w.put(p, a, rise, rise > .01)
        if rise > .01:
            q = w.marble(kit.seg(t, 19.3 + .1 * i, 20.3 + .1 * i), 1 + (i * 3) % 4)
            marbles[i].location = p + q * rise; kit.vis(marbles[i], True)
        else: kit.vis(marbles[i], False)
    T.meter.fill(.25 * kit.sm(kit.seg(t, 18.8, 21.5)) + .75 * kit.sm(kit.seg(t, 27.0, 28.8)))
    lab("about 0.5 s of thought", (-1.2, .4, 2.3), 19.2, 20.6); lab("CPU budget: 2 s for each call", (1.0, .6, 2.4), 20.6, 22.0)

    # 22 to 29: WRITE, PUSH, WAIT, the fast loop for Vienna
    for i, (t0, c) in ((3, (24.0, MADRID)), (4, (27.9, VIENNA))):
        T.shells[i].light(kit.bump(kit.seg(t, t0, t0 + 1.2)) ** .3 if t0 <= t < t0 + 1.2 else 0.0)
    table = []
    for i, t0, c, sl in ((3, 24.2, MADRID, 1), (4, 28.0, VIENNA, 3)):
        a = T.seat_of(i) + kit.Vector((0, 0, .75)); b = T.table.seat(sl, .25) + kit.Vector((0, 0, .11))
        if t >= t0: kit.face(cards_[c], fake.fly(kit.sm(kit.seg(t, t0, t0 + .6)), a, b, .3), s=.3)
        if t >= t0 + .2: table.append(c)
    if t >= 25.4: T.sand.put(); T.sand.run(kit.seg(t, 25.4, 26.9) if t < 27.0 else kit.seg(t, 28.05, 28.4))
    for p in T.phones.values(): p.show(table=[MOVE] + table if t >= 24.4 else [MOVE] if t >= 9.8 else [])

    # 29 to 34: three wake-ups
    if 30.0 <= t < 30.6: kit.fly(cards_["6C"], trips["wake_a"], t, s=.3)
    else: kit.vis(cards_["6C"].e, False)
    if 31.4 <= t < 32.0: kit.fly(cards_["JH"], trips["wake_b"], t, s=.01)
    else: kit.vis(cards_["JH"].e, False)
    if 32.8 <= t < 33.4: letter.put(fake.fly(kit.sm(kit.seg(t, 32.8, 33.4)), T.horn.port, kit.Vector((0, -.4, 1.4)), .6))
    else: letter.put(show=False)
    T.cron.hand.rotation_euler = (0, 0, -math.tau * (kit.seg(t, 32.6, 32.8) / 12 + (t // 1) / 60))
    lab("a move", (-2.6, -1.8, 1.9), 30.0, 31.4); lab("a browser tab", (2.6, -1.8, 1.9), 31.4, 32.8); lab("each 10 s", (-3.0, 2.2, 2.0), 32.8, 34.0)
