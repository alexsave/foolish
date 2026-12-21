"""B17 Each break closed, then one server (STORYBOARD_BOTS "B17", BP-K17b). ROUGH CUT.

The town stage of B16 (the dead table, the torn padlock, the baton) is cleared. Five fixes, one after the other: a bundle of rows with a version
(breaks 2 and 3), a clock and a version on each push (1 and 4), a log that travels with the row and a seeded move (5). At 20 s the town folds
flat, the air turns blue and one small server with the kernel doll takes its place. A bot's turn runs in four steps inside it, five times,
each run faster. The row, the keys, the captions and the plates come from story.py (k is set here: the row has no doll number)."""
import copy
import math

ID = "B17"
LEN = 34.0

FOLD = (20.4, 22.4)             # the town folds flat
AIR = (20.0, 22.0)
RISE = 23.4                     # the server doll rises
RUNS = (.9, .8, .7, .55, .46)   # the five runs of a bot's turn, in seconds
RUN0, RUN_GAP = 27.5, .25
G13 = 1 / (.88 ** 13)           # the stage scale of doll 13 (as in B18)


def _row():
    import story
    r = copy.copy(story.scene(ID)); r.k = 3
    return r


ROW = _row()


def _lerp(a, b, x):
    if isinstance(a, (tuple, list)): return type(a)(_lerp(p, q, x) for p, q in zip(a, b))
    if isinstance(a, dict): return {k: _lerp(a[k], b[k], x) for k in a}
    return a + (b - a) * x


def _small(key, h):
    """A small function doll: own copies of the doll halves with doll 3's paint (as in B16)."""
    from kit import dolls
    import bpy
    a = kit.actor(key)
    m = bpy.data.materials["doll3"]
    for me in (dolls.BOT, dolls.TOP):
        c = me.copy(); c.materials.clear(); c.materials.append(m); c.materials.append(kit.mats.WOOD); kit.mesh.obj(key + " half", c, a.e)
    a.h = h / 2.4; return a


def _root(x):
    """The root object of a stage part, whatever kind it is."""
    if hasattr(x, "doll"): return x.doll.base
    for n in ("e", "a"):
        if hasattr(x, n):
            v = getattr(x, n)
            return v if hasattr(v, "scale") else v.e
    return x


def build(k):
    global kit, T, R, small, bundles, kites, rowcards, cards_, lamps, eq, world6, counter, paper_face, srv, punch, ped, tape, table, mshells, clock, letter, ruler
    kit = k
    from kit import fake, rows, timeline, turn, dolls, machine, worlds as W
    from kit.mesh import box, text, ball
    R = rows
    T = fake.stage(kit, old=True)
    kit.own_plates("stud")
    for i in range(4): kit.name(f"stud {i + 1}", T.rail.studs[i])
    for i, w in ((5, "TIMER"), (6, "KERNEL"), (7, "JOURNAL"), (8, "PUSH")): kit.name(f"stud {i}", T.rail.studs[i - 1])
    small = [_small("small doll a", 1.0), _small("small doll b", 1.0), _small("warm small", 1.0), _small("fresh small", 1.0)]
    bundles = [rows.Bundle("b17 bundle a", 5, 41), rows.Bundle("b17 bundle b", 5, 42)]
    kites = [fake.Kite(f"b17 kite {n}", flag=n) for n in ("42", "44", "43")] + [fake.Kite(f"b17 run kite {i}") for i in range(5)]
    rowcards = [rows.RowCard(f"b17 rowcard {i}", 9, 43).unfold(1.0) for i in range(2)]
    cards_ = {"c7": kit.card("7C", "b17 7c a"), "c7b": kit.card("7C", "b17 7c b")}
    from kit import mats
    lamps = []
    for i in range(10):
        m = mats.mat(f"b17 lamp {i}", mats.hexc("#1f6a35"), 0, .25, 1, emit=mats.hexc("#40ff70"), es=0.0)
        lamps.append((kit.ball(f"b17 lamp {i}", .08, kit.RIG, m), mats.dial(m)))
    eq = text("=", .30, kit.RIG, mats.GOLD, (0, 0, 0), (0, 0, 0), depth=.02)
    world6 = W.World(4, "dead table", parent=kit.RIG)
    counter = turn.Counter("day counter", (-3.7, 4.3, 0))
    paper_face = kit.actor("paper clock face", (T.cron.loc.x, T.cron.loc.y - .13, 1.42))
    kit.lathe("paper face", [(1e-4, 0), (.20, 0), (.20, .004), (1e-4, .004)], paper_face.e, [fake.PAPER], n=40).rotation_euler = (math.pi / 2, 0, 0)
    letter = turn.Letter("b17 clock letter")
    kit.name("warm doll", small[2]); kit.name("fresh doll", small[3]); kit.name("lease token", T.token); kit.name("baton", T.baton)
    # the machine stage: the server doll, the kernel doll (T.seed), the punch with its tape, the game table with three lit shells
    srv = dolls.Doll(13, 0, 0)
    kit.name("server doll", srv.e); kit.name("seed", T.seed)
    machine.get("stage"); punch = machine.get("punch"); punch.e.parent = punch.parent = machine.RIG; punch.loc = rows.PUNCH
    ped = kit.actor("punch pedestal", (rows.PUNCH.x, rows.PUNCH.y, 0))
    box("pped", .56, .44, rows.PUNCH.z - .003, ped.e, rows._mat("sleeve"), (0, 0, 0), .01)
    tape = rows.Journal()
    table = rows.Table("game table", rows.TABLE, ("9S", "JC", "7D", "QS", "TH", "KD"))
    mshells = [rows.shell(i) for i in (2, 3, 4)]
    clock = timeline.Clock2(450, .21, (2.7, -1.5), key="two-arc clock")
    kit.name("two-arc clock", clock.e)


def _fold(t):
    """The scale of the town parts: 1 to 0 in z from FOLD[0] to FOLD[1]."""
    return 1 - kit.sm(kit.seg(t, *FOLD))


def pose(t):
    from kit import fake, world, state
    seg, sm, outb, bump, V = kit.seg, kit.sm, kit.outb, kit.bump, kit.Vector
    Rr = R
    f = _fold(t)
    # ---- the doll 3 of the town: in at 0.3, out at 6.6, back at 19.6 until it folds
    d1 = .3 <= t < 6.6; d2 = 19.6 <= t < 22.6
    ds = outb(seg(t, .3, .55)) * (1 - sm(seg(t, 6.3, 6.6))) if t < 10 else outb(seg(t, 19.6, 19.9)) * (1 - sm(seg(t, 22.0, 22.6)))
    op = sm(seg(t, 20.5, 20.8)) * (1 - sm(seg(t, 22.0, 22.4)))
    a, b = world.air_kw("town green", t), world.air_kw("machine blue", t)
    x = sm(seg(t, *AIR))
    air = ("town green", "machine blue", x)
    kit.stage(t, past=False, beads=False, show=d1 or d2, s=max(ds, .01), open=op, light=_lerp(a["light"], b["light"], x), air=air)
    T.rest(t, cron=True)

    # ---- the clear-out of B16's end state (0 to 0.9 s)
    c = 1 - sm(seg(t, .3, .9))
    T.lock.put(s=max(c, 1e-3), show=c > .01); T.lock.tear(1.0)
    paper_face.put(s=max(c, 1e-3), show=c > .01)
    world6.put((-4.6, 3.6, 0), 0, 2.0 * max(c, 1e-3), c > .01)
    counter.put(show=c > .01); counter.show(67)
    sd = small[0]; sd.put((-4.0, 3.0, 0), s=sd.h * max(c, 1e-3), show=c > .01)
    kit.vis(T.baton.e, False)
    peg_shrink = sm(seg(t, 5.0, 5.4))
    T.peg.put(show=t < 5.4); T.baton.put(V((2.40, 2.22, .93)), (0, 0, 0), s=max(1 - peg_shrink, 1e-3) if t < 5.4 else 1e-3, show=t < 5.4)

    # ---- fix 2 and 3 (0 to 7): a bundle of rows with a version; the refused write; the token that returns
    for i in range(4):
        o = sm(seg(t, .9 + .1 * i, 1.2 + .1 * i)) * (1 - sm(seg(t, 1.7 + .05 * i, 2.0 + .05 * i)))
        o += sm(seg(t, 2.2 + .1 * i, 2.5 + .1 * i)) * (1 - sm(seg(t, 3.1 + .05 * i, 3.4 + .05 * i)))
        o += sm(seg(t, 3.6 + .1 * i, 3.9 + .1 * i)) * (1 - sm(seg(t, 4.3 + .05 * i, 4.6 + .05 * i)))
        T.drawer(i, min(o, 1.0))
    dr = T.drawer_at(0, 1.0); front = V((0, -.95, 1.35)); sdp = V((1.25, .85, .85))
    ba, bb = bundles
    if .6 <= t < 2.0:
        ba.put(fake.fly(sm(seg(t, .6, 1.2)), front, dr, .5), (0, 0, math.radians(20)), max(1 - sm(seg(t, 1.7, 2.0)), 1e-3))
    else: ba.put(show=False)
    sb = small[1]; on_b = 1.6 <= t < 5.0
    sb.put((1.25, .85, 0), s=sb.h * max(outb(seg(t, 1.6, 1.9)) * (1 - sm(seg(t, 4.5, 4.8))), 1e-3), show=on_b)
    if 2.0 <= t < 4.6:
        if t < 3.0: p = fake.fly(sm(seg(t, 2.0, 2.6)), sdp, dr, .5)
        elif t < 3.7: p = fake.fly(sm(seg(t, 3.0, 3.5)), dr, sdp, .5)
        else: p = fake.fly(sm(seg(t, 3.7, 4.2)), sdp, dr, .5)
        bb.put(p, (0, 0, math.radians(20)), max(1 - sm(seg(t, 4.3, 4.6)), 1e-3))
        bb.tag(42 if t < 3.5 else 43); bb.flash(bump(seg(t, 2.6, 3.2)))
    else: bb.put(show=False)
    v = 41 + sm(seg(t, 2.0, 2.3)) + sm(seg(t, 4.2, 4.5))
    T.dial.show(v); T.dial.lamps(ok=max(bump(seg(t, 4.2, 4.6)), bump(seg(t, 2.0, 2.4))))
    neck = V((0, -.66, 1.50))
    if 5.2 <= t < 7.0:
        if t < 6.4: T.token.take(neck, seg(t, 5.2, 5.7)); T.token.timer(25 * seg(t, 5.7, 6.4))
        else: T.token.home(seg(t, 6.4, 7.0), neck)
    T.frost.set(.8 * (1 - sm(seg(t, 5.0, 6.0))) if 5.0 <= t < 6.0 else 0.0)

    # ---- fix 1 and 4 (7 to 13): the clock ticks, each push carries the version, the old one stops at the edge
    for j, t0 in enumerate((7.6, 8.6)):
        if t0 <= t < t0 + .8:
            letter.put(fake.fly(sm(seg(t, t0, t0 + .7)), T.horn.port, T.seat_of(3) + V((0, 0, .9)), .6))
    if not (7.6 <= t < 8.3 or 8.6 <= t < 9.3): letter.put(show=False)
    T.shells[3].light(max(bump(seg(t, 8.2, 9.0)), bump(seg(t, 9.2, 10.0))) if 8.2 <= t < 10.0 else 0.0)
    T.cron.hand.rotation_euler = (0, 0, -math.tau * (seg(t, 7.0, 9.0) / 6))
    top = T.bells.port + V((0, 0, 1.0)); scr = T.phones["B"].port + V((0, 0, .5))
    T.bells2.ring(0, .5 * max(bump(seg(t, 10.2, 10.6)), bump(seg(t, 10.6, 11.0))) * math.sin(t * 30))
    for i, t0 in enumerate((10.2, 10.6, 11.0)):
        kt = kites[i]
        if i < 2:
            if t0 <= t < t0 + .9: kt.fly(seg(t, t0, t0 + .8), top, scr, .7 + .2 * i)
            else: kt.put(show=False)
        else:
            if t0 <= t < 12.6:
                u = seg(t, t0, t0 + .6); edge = scr.lerp(top, .25)
                p = fake.fly(sm(u), top, edge, .5)
                if t >= 11.6: p = p + V((0, 0, -.9 * sm(seg(t, 11.6, 12.3))))
                kt.put(p, (0, 0, math.radians(-15)), max(1 - sm(seg(t, 12.2, 12.6)), 1e-3)); kt.grey(sm(seg(t, 11.4, 11.8)))
            else: kt.put(show=False)
    tb = (["7S"] if t >= 10.9 else []) + (["8H"] if t >= 11.5 else [])
    T.phones["B"].show(table=tb if t >= 10.9 else [])
    T.phones["A"].show(table=tb if t >= 10.9 else [])

    # ---- fix 5 (13 to 20): the log travels with the row; a warm and a fresh doll make the same move; ten lamps
    log_end = T.logs.port
    for j in range(2):
        t0 = (13.4, 17.0)[j]
        rc = rowcards[j]
        if t0 <= t < t0 + .8:
            tgt = (dr if j == 0 else T.drawer_at(0, 1.0))
            rc.put(fake.fly(sm(seg(t, t0, t0 + .7)), log_end if j == 0 else dr, (dr if j == 0 else V((.9, 2.2, 1.0))), .4), (0, 0, 0), 1.0)
        else: rc.put(show=False)
    pw, pf = V((.9, 2.6, 0)), V((1.9, 3.0, 0))
    for dl, p, t0 in ((small[2], pw, 16.4), (small[3], pf, 16.6)):
        on = t0 <= t < 20.0
        dl.put(tuple(p), s=dl.h * max(outb(seg(t, t0, t0 + .3)) * (1 - sm(seg(t, 19.7, 20.0))), 1e-3), show=on)
    for cn, p, t0 in (("c7", pw, 17.6), ("c7b", pf, 17.8)):
        if t0 <= t < 19.8: kit.face(cards_[cn], fake.fly(sm(seg(t, t0, t0 + .5)), p + V((0, 0, 1.2)), p + V((0, -.4, 1.3)), .2), s=.3)
        else: kit.vis(cards_[cn].e, False)
    if 18.0 <= t < 19.8: kit.face(eq, (pw + pf) / 2 + V((0, -.4, 1.35)), s=1.8 * sm(seg(t, 18.0, 18.3)))
    else: kit.vis(eq, False)
    for i, (lo, dial) in enumerate(lamps):
        u = sm(seg(t, 18.4 + .1 * i, 18.5 + .1 * i)); on = 18.4 <= t < 19.9
        lo.location = V((.3 + .22 * i, 3.6, .08 + .003)); lo.scale = (1, 1, 1); kit.vis(lo, on); dial.default_value = 5.0 * u

    # ---- the fold (20.4 to 22.4): the town goes flat; the kernel doll hops out of its crate
    parts = [T.kong, T.drum, T.dial, T.bells, T.bells2, T.logs, T.cron, T.horn, T.table, T.crate, T.sand, T.token, T.peg] + list(T.shells.values())
    for p in parts:
        e = _root(p); e.scale = (e.scale.x, e.scale.y, max(f, 1e-3)); kit.vis(e, f > .02)
    T.crate.open(sm(seg(t, 20.4, 20.7)) * (1 - sm(seg(t, 21.8, 22.1))))
    rest = T.crate.loc + V((-.25, 0, .196)); kpos = Rr.KERNEL
    ku = seg(t, 21.4, 22.1)
    if t < 21.4: T.seed.put(rest, (0, math.pi / 2, 0))
    else: T.seed.put(fake.fly(sm(ku), rest, kpos, .8), (0, math.pi / 2 * (1 - sm(ku)), 0), 1 + .6 * sm(ku))
    on_m = t >= 22.0

    # ---- the server (23.4): the machine stage stands where the town was
    sr = outb(seg(t, RISE, RISE + .5))
    srv.set(tuple(Rr.SERVER), 0.0, G13 * max(sr, 1e-3), show=sr > .01)
    ms = sm(seg(t, 22.4, 23.0))
    punch.put(Rr.PUNCH, (0, 0, 0), Rr.PUNCH_S * max(ms, 1e-3), show=on_m)
    ped.put(s=max(ms, 1e-3), show=on_m)
    table.put(s=max(ms, 1e-3), show=on_m); table.show(2 if t >= 24.0 else 0)
    import math as _m
    for j, d in enumerate(mshells):
        a_ = _m.radians((-68, 0, 68)[j]); p = Rr.TABLE + V((_m.sin(a_), _m.cos(a_), 0))
        d.put(tuple(p), _m.degrees(a_ + _m.pi), show=on_m and ms > .5); d.light(1.0)
    tu = sm(seg(t, 24.0, 25.0))
    tape.run(2 * tu, None) if tu > .01 else kit.vis(tape.e, False)
    punch.hit(0.0)

    # ---- the studs fold to four (25 s); five runs of a bot's turn (27.5 s), each faster
    steps = []
    s0 = RUN0; marks = []
    for n, dur in enumerate(RUNS):
        marks.append((s0, dur))
        for j in range(4): steps.append((s0 + dur * j / 4.0, 5 + j))
        s0 += dur + RUN_GAP
    short = sm(seg(t, 25.0, 26.0))
    T.rail.pose(t, steps, short=short)
    if t < 26.2: kit.vis(T.rail.bead, False)
    if 27.4 <= t < 33.4: kit.look(8, 34, 7.6, (0.2, -1.1, 0.5), 32)
    # one kite per run goes from the server doll to a phone
    for n, (s0_, dur) in enumerate(marks):
        kt = kites[3 + n]; ph = T.phones["AB"[n % 2]]
        t0 = s0_ + dur * .75
        if t0 <= t < t0 + .6: kt.fly(seg(t, t0, t0 + .6), Rr.SERVER + V((0, 0, 2.7)), ph.port + V((0, 0, .5)), .7)
        else: kt.put(show=False)
    # the two-arc clock: 450 ms, then 0.21 ms
    cs = sm(seg(t, 27.8, 28.2)) * (1 - sm(seg(t, 33.2, 33.8)))
    clock.pose(t, 28.0, show=cs)
    # the phones go at the end, so that B18 starts from the machine stage alone
    ph_s = (1 - sm(seg(t, 33.0, 33.8)))
    ph_s = min(ph_s, 1.0)
    for p in T.phones.values(): p.put(s=max(ph_s, 1e-3), show=ph_s > .02)
    for p in T.phones.values(): p.show(table=[])
