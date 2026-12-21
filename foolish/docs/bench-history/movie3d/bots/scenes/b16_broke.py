"""B16 Where the turn broke (STORYBOARD_BOTS "B16", BP-H). ROUGH CUT.

Six parts of the bot's turn broke between July 2025 and September 2026. Each beat jumps the rail's bead to the step that broke and turns
that stud red. The row, the keys, the captions and the plates come from story.py."""
import math


ID = "B16"
LEN = 34.0
BEATS = [(0.6, 1), (5.5, 2), (11.0, 4), (14.0, 6), (17.0, 7), (23.0, 5), (29.0, 8)]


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
    global kit, T, notebook, meter, cards_, kites, rows, small, world6, counter, note, paper_face
    kit = k
    kit.k = 3           # the row of story.py has no doll number (change for the story owner: s.k = 3)
    from kit import fake, turn, worlds as W
    T = fake.stage(kit, old=True)
    for a_ in (*T.phones.values(), T.cron): a_.lsize = a_.lsize * 1.8       # as in B15, so that the border to B15 holds
    for a_, ls in ((T.token, .085), (T.crate, .09), (T.meter, .075)): a_.lsize = ls
    # B15 ends with the plain names "Realtime" and "Postgres" on their towers; the row of B16 gives each its first text later (1.0 s and 12.2 s).
    # The plain name stays until then, so that the border to B15 holds. The plates of the row for these two are made here, in the row's order.
    kit.own_plates("realtime", "postgres")
    for n in ("realtime", "postgres"):
        a = kit.obj(n); name, a.label = a.label, None
        a.make_plate(-1e9, name)
        for p in kit.s.plates:
            if p.obj == n: a.make_plate(p.t, p.text)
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
    kit.label("≠", .70)
    # The objects that the plates of story.py name.
    for n, o in (("baton", T.baton), ("paper lock", T.lock), ("warm doll", small[1]), ("fresh doll", small[2]), ("dead table", world6), ("row card", rows[4])):
        kit.name(n, o)
    from kit import mats
    from kit.actor import Actor
    from kit.mesh import box, lathe
    notebook = Actor("notebook", (-1.25, .75, 0), (0, 0, 1.0), plate_at=(0, -.62, 0))
    box("notebook post", .04, .04, .80, notebook.e, mats.WOOD, (0, 0, .004), .006)
    box("notebook cover", .30, .03, .22, notebook.e, mats.INK, (0, 0, .93), .008)
    box("notebook pages", .266, .040, .186, notebook.e, mats.CREAM, (0, 0, .931), .002)
    meter = Actor("coin meter", (-3.2, 1.7, 0), (0, 0, 1.0), plate_at=(0, -.3, 1.5))
    box("coin post", .04, .04, .70, meter.e, mats.WOOD, (0, 0, .004), .006)
    for i in range(10):
        c = lathe("coin", [(1e-4, 0), (.08, 0), (.08, .05), (1e-4, .05)], meter.e, [mats.GOLD if i < 9 else mats.INK], (0, 0, .70 + .055 * i), 20)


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
    if not getattr(T.token, "_gone", 0):       # plates of B15 objects that are not named here go from 0 s (an empty text takes a plate away)
        T.token._gone = 1
        for a_ in (T.token, T.crate, T.meter): a_.plates.append((1.4, None)); a_.plates.sort(key=lambda x: x[0])
    from kit import state
    for n_, f_ in (("bots table", .5), ("notebook", .5), ("coin meter", .7), ("row card", .4), ("paper lock", .55)):     # the generic plate is as wide as a doll: shrink it about its centre
        for a_ in (state.ACTORS.get(n_ + " plates"), state.ACTORS.get(n_)):
            for _, root in (a_.plates if a_ else ()):
                for c_ in (root.children if root else ()): f_ = 1 + (f_ - 1) * (t >= 1.4); c_.scale = (f_,) * 3; c_.location = c_.location * f_
    snap = 4.6 <= t < 6.6 or 10.0 <= t < 17.0 or 23.0 <= t < 26.0
    fade = seg(t, 6.6, 7.0) if t < 10 else 0.0
    kit.stage(t, past=False, beads=False, show=snap, s=max(1 - fade, .01) * kit.outb(seg(t, 10.0, 10.2) if t >= 10 else seg(t, 4.6, 4.8)),
              **world.air_kw("town green", t, unsure=t >= .6))
    T.rest(t, cron=True)
    _from_b15(t)
    T.bells2.ring(0, 0.0)
    T.dial.put(show=t < 1.4)    # B15's dial reads 43 at 0 s; it goes with the two cards, so no digit stays unnamed
    T.rail.pose(t, [(-1.0, 4)] + BEATS, broken=[k for t0, k in BEATS if t >= t0 + .3])

    # 1: a sleeping tab, a bump note at 4.0
    note.put(fake.fly(seg(t, 4.0, 4.6), T.phones["A"].port + kit.Vector((0, 0, .5)), kit.Vector((0, -.9, 1.3)), .6), show=4.0 <= t < 4.6)
    # 2: the baton, the fade, the drop to the peg, the sand timer
    hold = kit.Vector((0, -.95, 1.3)); peg = kit.Vector((2.40, 2.22, .93))
    T.peg.put(s=sm(seg(t, 6.0, 6.4)), show=6.0 <= t < 11.0)
    T.baton.put(fake.fly(sm(seg(t, 7.0, 7.6)), hold, peg, .4), s=sm(seg(t, 5.5, 5.8)), show=5.5 <= t < 11.0)
    home = T.sand.loc; side = kit.Vector((2.05, 2.30, 0))
    T.sand.put(fake.fly(sm(seg(t, 7.0, 7.6)), home, side, 1.6) if t < 10.4 else fake.fly(sm(seg(t, 10.4, 11.0)), side, home, 1.6))
    T.sand.run(seg(t, 7.6, 10.1) if t >= 7.6 else 1.0)
    # 3: five writes, a small doll reads after write 2, two tens of spades, the paper lock tears
    ends = [T.drawer_at(i, 1.0) for i in range(4)] + [T.logs.port]
    for i, r in enumerate(rows):
        t0 = 11.5 + .5 * i
        r.put(fake.fly(sm(seg(t, t0, t0 + .5)), kit.Vector((0, -.6, 1.5)), ends[i], .4), s=1.8, show=t0 <= t < 14.0); r.show(None, 0)    # each row stays at its drawer until 14.0 s
    for i in range(4): T.drawer(i, sm(seg(t, 11.3 + .5 * i, 11.6 + .5 * i)) * (1 - sm(seg(t, 16.5, 16.8))))
    sa = small[0]; sa.put((1.25, .85, 0), s=sa.h * sm(seg(t, 12.4, 12.8)) if 12.4 <= t < 17.0 else 0, show=12.4 <= t < 17.0)
    for j, (n, t0) in enumerate((("twin 1", 14.2), ("twin 2", 14.9))):
        if t >= t0 and t < 23.0: kit.face(cards_[n], fake.fly(sm(seg(t, t0, t0 + .5)), T.seat_of(3) + kit.Vector((0, 0, .75)), T.table.seat(1, .22 + .18 * j) + kit.Vector((.1 * j, 0, .11)), .3), s=.3)
        else: kit.vis(cards_[n].e, False)
    T.lock.put(s=1.8 * sm(seg(t, 13.6, 14.0)), show=13.6 <= t < 17.0); T.lock.tear(seg(t, 15.5, 16.1), math.sin(t * 2.0))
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
    for j, (d, p, c) in enumerate(((small[1], (.5, 2.6, 0), "c7"), (small[2], (1.4, 3.1, 0), "cj"))):
        on = 26.0 <= t < 29.0; d.put(p, s=d.h * sm(seg(t, 26.0, 26.3)) if on else 0, show=on)
        if on and t >= 27.0: kit.face(cards_[c], kit.Vector((p[0], p[1] - .4, 1.3)), s=.3)
        else: kit.vis(cards_[c].e, False)
    if t >= 14.0:    # row 4 of break 3 is done; the same card shows the one row of break 5
        rows[4].put(kit.Vector((1.0, 3.0, 2.0)), s=2.2, show=26.4 <= t < 29.0); rows[4].show(None, 1.0 if 26.4 <= t < 29.0 else 0)
    ne = [o for o in kit.RIG.children if o.type == "FONT" and o.data.body == "≠"]
    for o in ne: kit.vis(o, False)
    if 27.3 <= t < 29.0 and ne: kit.face(ne[0], kit.Vector((1.0, 2.4, 1.0)))
    # 6: the paper clock wakes a dead table for 67 days
    notebook_show = 23.0 <= t < 29.0
    notebook.put(show=notebook_show)
    meter.put(show=t >= 29.0)
    paper_face.put(show=t >= 29.0)
    T.cron.hand.rotation_euler = (0, 0, -math.tau * 4 * seg(t, 29.3, 34.0) - math.tau * (1 / 12 + 38 / 60) * (1 - sm(seg(t, 1.0, 1.4))))      # the hand of B15's last frame, then it turns to rest
    world6.put((-4.6, 3.6, 0), 0, 2.0, t >= 29.0)
    d = small[3]; on = t >= 29.0; d.put((-4.0, 3.0, 0), s=d.h * (.85 + .15 * abs(math.sin(t * 9))) if on else 0, show=on)
    counter.put(s=2.2, show=t >= 29.0); counter.show(1 + 66 * sm(seg(t, 29.5, 32.0)))
    # The generic plate is as wide as a doll: each object gets a size that suits it (kit/actor.py lsize, read when the plate is made).
    for a_, ls in ((T.baton, .06), (T.peg, .06), (T.lock, .06), (notebook, .05), (small[1], .06), (small[2], .06),
                   (rows[4], .03), (meter, .05)): a_.lsize = ls
