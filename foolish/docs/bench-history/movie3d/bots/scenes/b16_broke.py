"""B16 Where the turn broke (STORYBOARD_BOTS "B16", BP-H). ROUGH CUT.

Six parts of the bot's turn broke between July 2025 and September 2026. Each beat jumps the rail's bead to the step that broke and turns
that stud red. story.py has only a skeleton row for B16: ROW below copies it and adds the doll, the keys and the words of the storyboard."""
import copy
import math

import story


ID = "B16"
LEN = 34.0
TW = (0, 36, 9.2, (0.3, 0.2, 0.6), 30)
TD = (10, 30, 7.4, (2.2, 0.9, 0.9), 34)           # the rows from the doll to the drum, and the small doll
TT = (-20, 52, 5.0, (-2.2, 1.3, 0.5), 36)          # high, over Kong, who stands on the line to the table
TP = (22, 26, 8.4, (3.0, -1.9, -0.2), 36)          # phone B stays clear of the CAP (G4)
K2 = (-10, 30, 5.0, (1.6, 1.6, 0.8), 36)          # the baton, the peg and the sand timer
PH = (8, 28, 6.0, (3.3, -2.0, 0.2), 34)            # the sleeping tab of phone B
K5 = (10, 30, 5.2, (1.4, 2.6, 0.7), 36)
K6 = (-18, 32, 5.4, (-3.8, 3.0, 0.7), 34)
KEYS = [(0, TW), (1.4, TW), (2.6, PH), (5.2, PH), (6.2, K2), (10.8, K2), (11.8, TD), (14.4, TD), (15.4, TT), (16.6, TT), (17.6, TP), (22.6, TP), (23.6, TT), (25.8, TT),
        (26.8, K5), (28.6, K5), (29.6, K6), (LEN, K6)]
BEATS = [(0.6, 1), (5.5, 2), (11.0, 4), (14.0, 6), (17.0, 7), (23.0, 5), (29.0, 8)]
TEXTS = [("TITLE", 0.0, 5.2, "Where the turn broke"), ("DATE", 0.0, 5.2, "July 2025 to June 2026"),
         ("CAP", 2.6, 5.4, "Break 1: a lost wake-up. With no move and a sleeping tab, the bots stood still."),
         ("DATE", 5.5, 10.7, "fixed 16 June 2026"), ("CAP", 5.7, 8.3, "Break 2: the service stopped the function after about 15 seconds."),
         ("CAP", 8.4, 10.9, "Its baton was a row. The row stayed for 150 seconds, and no bot played."),
         ("DATE", 11.0, 16.7, "July 2025 to 16 June 2026"), ("CAP", 11.2, 13.7, "Break 3: a game was saved in five separate writes."),
         ("CAP", 13.8, 16.9, "A second function read a half-saved game and played the move again."),
         ("DATE", 17.0, 22.7, "June 2026"), ("CAP", 17.7, 19.9, "Break 4: a push carried no number. One bot move showed two times."),
         ("CAP", 20.0, 22.9, "Pushes that arrived in another order left a card that was gone."),
         ("DATE", 23.0, 25.7, "8 July 2026"), ("CAP", 23.2, 26.1, "Break 5: the bots got an empty log. They played blind."),
         ("DATE", 26.0, 28.7, "17 September 2026"), ("CAP", 26.2, 28.9, "One row, a warm function and a fresh one: two different moves."),
         ("DATE", 29.0, LEN, "18 September 2026"), ("CAP", 29.2, 31.5, "Break 6: the clock woke one dead table of bots for 67 days."),
         ("CAP", 31.6, LEN, "Each wake-up reset the timer that must stop it.")]
LABELS = [("about 7 min", (2.7, -1.2, 2.3), 2.6, 5.5), ("a browser tab", (3.9, -2.2, 2.0), 2.6, 4.0), ("bump", (-2.2, -2.0, 2.0), 4.0, 5.5),
          ("150 s", (2.05, 2.30, .75), 7.6, 11.0), ("write 2 of 5", (2.4, 1.0, 1.6), 12.2, 14.0), ("game_locks", (3.3, .9, 1.9), 14.0, 15.4),
          ("the 10 of spades, two times", (-2.2, 1.4, 1.5), 15.0, 17.0), ("a phantom card", (3.0, -2.0, 1.5), 21.0, 22.6),
          ("the notebook: blank", (-1.3, 1.0, 1.1), 23.4, 26.0), ("warm", (.9, 2.6, 1.6), 26.4, 29.0), ("fresh", (1.9, 3.0, 1.6), 26.4, 29.0),
          ("93% of the month's free calls", (-4.4, 2.3, 1.7), 31.0, LEN)]


def _row():
    s = copy.copy(story.scene(ID))
    s.k, s.keys, s.texts, s.plates, s.sounds, s.hops, s.demo, s.see, s.marks = 3, [], [], [], [], [], [], [], {}
    s.rows, s.tables = {"all": (0.0, LEN)}, {}      # the stand-in keeps the old row; story.py's break rows and tables are for the switch to the real row
    for t, k in KEYS: s.key(t, k)
    for z, t0, t1, c in TEXTS: s.text(z, t0, t1, c)
    s.text("NUM1", 20.6, 23.0, "80 of 80", "test runs with a phantom card"); s.text("NUM2", 31.0, LEN, "about 8,600", "wake-ups a day")
    return s


ROW = _row()


def _small(key, h):
    """A small function doll: own copies of the doll halves with doll 3's paint."""
    from kit import dolls
    import bpy
    a = kit.actor(key)
    m = bpy.data.materials["doll3"]
    for me in (dolls.BOT, dolls.TOP):
        c = me.copy(); c.materials.clear(); c.materials.append(m); c.materials.append(kit.mats.WOOD); kit.mesh.obj(key + " half", c, a.e)
    a.h = h / 2.4; return a


def build(k):
    global kit, T, labs, cards_, kites, rows, small, world6, counter, note, paper_face
    kit = k
    from kit import fake, turn, worlds as W
    T = fake.stage(kit, old=True)
    labs = {s: kit.label(s, .18) for s, *_ in LABELS}
    cards_ = {n: kit.card(c, n, kit.mats.RED if n.startswith("twin") else None) for n, c in
              (("twin 1", "TS"), ("twin 2", "TS"), ("madrid", "7S"), ("phantom", "8H"), ("trump", "KS"), ("six", "6H"), ("c7", "7C"), ("cj", "JC"))}
    kites = [fake.Kite(f"b16 kite {i}") for i in range(5)]
    rows = [fake.RowCard(f"b16 row {i}") for i in range(5)]
    small = [_small("small doll a", 1.4), _small("small doll b", 1.0), _small("small doll c", 1.0), _small("small doll d", 1.0)]
    world6 = W.World(4, "dead table", parent=kit.RIG)
    counter = turn.Counter("day counter", (-3.7, 4.3, 0))
    note = turn.Letter("bump note")
    paper_face = kit.actor("paper clock face", (T.cron.loc.x, T.cron.loc.y - .13, 1.42))
    kit.lathe("paper face", [(1e-4, 0), (.20, 0), (.20, .004), (1e-4, .004)], paper_face.e, [fake.PAPER], n=40).rotation_euler = (math.pi / 2, 0, 0)
    kit.label("≠", .30)


def _from_b15(t):
    """B15's end state at 0 s: dial 43, 7S and 8H on the bots' table and on both screens, a full sand timer. Then the
    two cards shrink off the table by 1.4 s, the tab of phone B dims (break 1) and the screens clear at 5.5 s."""
    from kit import fake
    seg, sm = kit.seg, kit.sm
    T.dial.show(43); T.dial.lamps(ok=0.0)
    old = ["9D", "7S", "8H"] if t < 5.5 else []
    T.phones["A"].show(table=old); T.phones["B"].show(table=old, glow=-.9 * sm(seg(t, .6, 1.2)) * (1 - sm(seg(t, 5.2, 5.5))))
    for n, i, sl in (("madrid", 3, 1), ("phantom", 4, 3)):
        u = 1 - sm(seg(t, 1.0, 1.4))
        if t < 1.4: kit.face(cards_[n], T.table.seat(sl, .25) + kit.Vector((0, 0, .11)), s=.3 * u)
        else: kit.vis(cards_[n].e, False)


def pose(t):
    from kit import fake, world
    seg, sm = kit.seg, kit.sm
    snap = 4.6 <= t < 6.6 or 10.0 <= t < 17.0 or 23.0 <= t < 26.0
    fade = seg(t, 6.6, 7.0) if t < 10 else 0.0
    kit.stage(t, past=False, beads=False, show=snap, s=max(1 - fade, .01) * kit.outb(seg(t, 10.0, 10.2) if t >= 10 else seg(t, 4.6, 4.8)),
              **world.air_kw("town green", t, unsure=t >= .6))
    T.rest(t, cron=True)
    _from_b15(t)
    for s in labs.values(): kit.vis(s, False)
    for s, p, t0, t1 in LABELS:
        if t0 <= t < t1: kit.face(labs[s], kit.Vector(p))
    T.rail.pose(t, [(-1.0, 4)] + BEATS, broken=[k for t0, k in BEATS if t >= t0 + .3])

    # 1: a sleeping tab, a bump note at 4.0
    note.put(fake.fly(seg(t, 4.0, 4.6), T.phones["A"].port + kit.Vector((0, 0, .5)), kit.Vector((0, -.9, 1.3)), .6), show=4.0 <= t < 4.6)
    # 2: the baton, the fade, the drop to the peg, the sand timer
    hold = kit.Vector((0, -.95, 1.3)); peg = kit.Vector((2.40, 2.22, .93))
    T.peg.put(s=sm(seg(t, 6.0, 6.4)), show=t >= 6.0)
    if t < 7.6: T.baton.put(fake.fly(sm(seg(t, 7.0, 7.6)), hold, peg, .4), s=sm(seg(t, 5.5, 5.8)), show=t >= 5.5)
    home = T.sand.loc; side = kit.Vector((2.05, 2.30, 0))
    T.sand.put(fake.fly(sm(seg(t, 7.0, 7.6)), home, side, 1.6) if t < 10.4 else fake.fly(sm(seg(t, 10.4, 11.0)), side, home, 1.6))
    T.sand.run(seg(t, 7.6, 10.1) if t >= 7.6 else 1.0)
    # 3: five writes, a small doll reads after write 2, two tens of spades, the paper lock tears
    ends = [T.drawer_at(i, 1.0) for i in range(4)] + [T.logs.port]
    for i, r in enumerate(rows):
        t0 = 11.5 + .5 * i
        r.put(fake.fly(sm(seg(t, t0, t0 + .5)), kit.Vector((0, -.6, 1.5)), ends[i], .4), show=t0 <= t < t0 + .5); r.show(None, 0)
    for i in range(4): T.drawer(i, sm(seg(t, 11.3 + .5 * i, 11.6 + .5 * i)) * (1 - sm(seg(t, 16.5, 16.8))))
    sa = small[0]; sa.put((1.25, .85, 0), s=sa.h * sm(seg(t, 12.4, 12.8)) if 12.4 <= t < 17.0 else 0, show=12.4 <= t < 17.0)
    for j, (n, t0) in enumerate((("twin 1", 14.2), ("twin 2", 14.9))):
        if t >= t0 and t < 23.0: kit.face(cards_[n], fake.fly(sm(seg(t, t0, t0 + .5)), T.seat_of(3) + kit.Vector((0, 0, .75)), T.table.seat(1, .22 + .18 * j) + kit.Vector((.1 * j, 0, .11)), .3), s=.3)
        else: kit.vis(cards_[n].e, False)
    T.lock.put(s=sm(seg(t, 13.6, 14.0)), show=t >= 13.6); T.lock.tear(seg(t, 15.5, 16.1), math.sin(t * 2.0))
    # 4: a push two times, then three pushes out of order and a phantom card
    top = T.bells.port + kit.Vector((0, 0, 1.0)); scr = T.phones["B"].port + kit.Vector((0, 0, .5))
    for i, (t0, d) in enumerate(((17.3, .8), (17.8, .8), (19.6, .7), (19.8, 1.5), (20.0, .7))):
        kites[i].fly(seg(t, t0, t0 + d), top, scr, .7 + .25 * i) if t0 <= t < t0 + d else kites[i].put(show=False)
    tb = (["7S"] if t >= 18.1 else []) + (["8H"] if t >= 21.3 else [])
    if t >= 5.5: T.phones["B"].show(table=tb, glow=.6 * kit.bump(seg(t, 21.3, 22.3)))
    # 5: a blank log for Vienna (a trump on a six), then two small dolls with two different cards
    for n, p, t0 in (("six", T.table.seat(3, .22), 23.6), ("trump", T.table.seat(3, .30), 24.4)):
        if t0 <= t < 29.0: kit.face(cards_[n], fake.fly(sm(seg(t, t0, t0 + .5)), T.seat_of(4) + kit.Vector((0, 0, .75)), p + kit.Vector((0, 0, .11)), .3), s=.3)
        else: kit.vis(cards_[n].e, False)
    T.shells[4].light(kit.bump(seg(t, 24.0, 25.0)))
    for j, (d, p, c) in enumerate(((small[1], (.9, 2.6, 0), "c7"), (small[2], (1.9, 3.0, 0), "cj"))):
        on = 26.0 <= t < 29.0; d.put(p, s=d.h * sm(seg(t, 26.0, 26.3)) if on else 0, show=on)
        if on and t >= 27.0: kit.face(cards_[c], kit.Vector((p[0], p[1] - .4, 1.3)), s=.3)
        else: kit.vis(cards_[c].e, False)
    ne = [o for o in kit.RIG.children if o.type == "FONT" and o.data.body == "≠"]
    for o in ne: kit.vis(o, False)
    if 27.3 <= t < 29.0 and ne: kit.face(ne[0], kit.Vector((1.4, 2.4, 1.3)))
    # 6: the paper clock wakes a dead table for 67 days
    paper_face.put(show=t >= 29.0)
    T.cron.hand.rotation_euler = (0, 0, -math.tau * 4 * seg(t, 29.3, 34.0))
    world6.put((-4.6, 3.6, 0), 0, 2.0, t >= 29.0)
    d = small[3]; on = t >= 29.0; d.put((-4.0, 3.0, 0), s=d.h * (.85 + .15 * abs(math.sin(t * 9))) if on else 0, show=on)
    counter.put(show=t >= 29.0); counter.show(1 + 66 * sm(seg(t, 29.5, 32.0)))
