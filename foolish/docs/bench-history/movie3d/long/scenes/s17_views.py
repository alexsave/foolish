"""S17, M13: views on demand. A cast is the move, always sent to a seat at the table. A view is the full board, for a dashboard.
First the server builds a view for every screen on every move, and the frames pile up. Then it builds one only when a screen will take it.
The stopwatch on the loop ring leaves: a quick move reads no CPU clock. Places are rig units unless a name says stage units."""
import math

from mathutils import Euler, Quaternion, Vector

ID = "S17"
TABLET_AT, TABLET_TURN = Vector((2.85, .55, 0)), -.42      # rig units; the turn is about z
SPARE_AT = Vector((-1.25, -1.20, 0))                        # the second dark screen, beside phone A
TILT = math.radians(-8)
# P(t) is the number of turns that the loop wheel has made. A hold is two keys with one value. The moves: one lap each.
KEYS = [(0, 0), (4.0, 0), (5.7, 1), (11.0, 1), (12.7, 2), (13.6, 2), (15.3, 3), (16.7, 3), (17.9, 3.8), (19.5, 4.7), (20.9, 5.6), (21.7, 6.0), (21.9, 6.0),
        (22.9, 6.267), (23.1, 6.267), (24.1, 6.494), (24.3, 6.494), (25.6, 6.661), (25.8, 6.661), (26.4, 6.9), (28.8, 7.8), (29.8, 8.0), (60, 8.0)]
SW_AT = (0.0, -.78)                                         # the stopwatch, in stage units: on the orbit of the carriage at the front
CRANK = (26.0, 28.8)                                        # full load: 40 punches, .07 s apart
HUBP = .661                                                 # the turn of the wheel at which the carriage meets the hub, from the door
DOOR_A = (-.64, -.60)


def build(k):
    global kit, P, st, loop, hub, door, punch, tape, seed, collar, post0, post1, chips, frames, tablet, spare, pile, tiles, beam, watch, hero, pcs, crank, M, TOP, TH, SLOPE, cards3
    kit = k; P = kit.machine; st = P("stage"); st.make(13); M = kit.mats
    from kit import machine
    TOP = machine.TOP
    loop, hub, door, punch, tape, seed, collar, post0, post1 = (P(n) for n in ("loop", "hub", "door", "punch", "tape", "seed", "collar", "post0", "post1"))
    chips, frames = [P("chip"), P("chip2")], [P("frame"), P("frame2")]
    hero = kit.hero(); pcs = [kit.phone("A"), kit.phone("B")]
    cards3 = [kit.card(c) for c in ("9S", "JC", "7D")]
    crank = [kit.card(c) for c in ("QS", "TH", "KD", "JS", "QH", "9C")]
    SLOPE = slopes()
    TH = [turn_time(n + HUBP) for n in range(3)] + [turn_time(6 + HUBP)]

    # A dashboard: a tablet on a foot, dark until a viewer joins. The second one is smaller and stands beside phone A.
    def screen(a, w, h, name, drop):
        e = a.e; m = M.mat(name, (.02, .02, .02), 0, .15, emit=(.05, .22, .12), es=0)
        kit.box(name + " body", w + .08, .05, h + .08, e, M.INK, (0, 0, -.04), .03); kit.box(name + " rim", w + .12, .035, h + .12, e, M.GOLD, (0, .012, -.06), .03)
        kit.box(name + " glass", w, .01, h, e, m, (0, -.03, -.0), .004)
        kit.lathe(name + " foot", [(.10, 0), (.10, .03), (.03, .09), (.03, drop - .02)], e, [M.GOLD], (0, .03, -drop), 20)
        return M.dial(m)
    tablet = kit.actor("tablet", TABLET_AT + Vector((0, 0, .80)), port=(0, -.2, 0), centre=(0, 0, .35), rot=(TILT, 0, TABLET_TURN), lsize=.11, plate_at=(0, -.2, -.45), tilt=.15)
    tablet.glow = screen(tablet, 1.02, .74, "tablet", .80)
    spare = kit.actor("spare screen", SPARE_AT + Vector((0, 0, .66)), port=(0, -.2, 0), centre=(0, 0, .3), rot=(TILT, 0, .55), lsize=.1)
    spare.glow = screen(spare, .74, .52, "spare screen", .66)

    # The pile: nine frames in a heap in front of the tablet. Each is a flat tile with a felt face.
    r = kit.rng("s17 pile")
    pile = kit.actor("pile", TABLET_AT + Vector((-.30, -.62, 0)), centre=(0, 0, .08), lsize=.1, plate_at=(0, -.55, .05), tilt=.4); tiles = []
    for i in range(12):
        g = kit.empty("pile tile", pile.e); kit.box("pf", .50, .66, .022, g, M.GOLD, (0, 0, 0), .007); kit.box("pg", .43, .59, .022, g, M.FELT, (0, 0, .004), .005)
        a = (r.random() - .5) * 2.6; x, y = r.gauss(0, .34), r.gauss(0, .26)
        tiles.append((g, Vector((x, y, .014 + .02 * (i // 4))), (r.gauss(0, .10), r.gauss(0, .10), a), .06 * i))

    # The thin beam from the hub to the dark tablet: a bar of length 1 along z that a pose stretches.
    beam = kit.hidden(kit.lathe("beam", [(.007, 0), (.007, 1.0)], kit.RIG, [M.GLOWB], n=10)); beam.rotation_mode = "QUATERNION"

    # The stopwatch: a gold case, a cream face, a red hand and a crown that the carriage presses.
    watch = kit.actor("stopwatch", (0, 0, 0), centre=(0, 0, .12), lsize=.06, plate_at=(0, -.18, .02), tilt=.3); e = watch.e
    kit.lathe("swc", [(1e-4, 0), (.10, 0), (.12, .02), (.12, .05), (.10, .07), (1e-4, .07)], e, [M.GOLD], (0, 0, 0), 40)
    kit.lathe("swf", [(1e-4, .0715), (.095, .0715)], e, [M.CREAM], (0, 0, 0), 40)
    kit.ring("swr", .115, .008, e, M.GOLD, (0, 0, .05), n=40)
    watch.crown = kit.empty("swk", e); c = kit.lathe("swk", [(.018, 0), (.018, .06), (.03, .06), (.03, .085), (1e-4, .085)], watch.crown, [M.GOLD], (0, .0, 0), 12); watch.crown.location = (0, .11, .035); watch.crown.rotation_euler = (-math.pi / 2, 0, 0)
    h = watch.hand = kit.empty("swh", e); h.location = (0, 0, .074); kit.box("swhh", .012, .075, .004, h, M.RED, (0, .03, 0), .001)
    for i in range(12): a = i / 12 * math.tau; kit.box("swt", .006, .014 if i % 3 else .024, .003, e, M.INK, (.083 * math.sin(a), .083 * math.cos(a), .0715), 0).rotation_euler = (0, 0, -a)


# ---------------------------------------------------------------- the wheel
def slopes():
    """Slopes of a monotone piecewise cubic (Fritsch and Carlson) through KEYS."""
    xs, ys = [k[0] for k in KEYS], [k[1] for k in KEYS]; n = len(xs); d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]; m = [d[0]] + [0.0] * (n - 2) + [d[-1]]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * (xs[i + 1] - xs[i]) + (xs[i] - xs[i - 1]), (xs[i + 1] - xs[i]) + 2 * (xs[i] - xs[i - 1]); m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    return m


def turns(t):
    """The turns of the wheel at time t."""
    for i in range(len(KEYS) - 1):
        (t0, y0), (t1, y1) = KEYS[i], KEYS[i + 1]
        if t < t1 or i == len(KEYS) - 2:
            h = t1 - t0; u = min(max((t - t0) / h, 0), 1); u2 = u * u; u3 = u2 * u
            return (2 * u3 - 3 * u2 + 1) * y0 + (u3 - 2 * u2 + u) * h * SLOPE[i] + (-2 * u3 + 3 * u2) * y1 + (u3 - u2) * h * SLOPE[i + 1]


def turn_time(p):
    """The first time at which the wheel has made p turns."""
    lo, hi = 0.0, 40.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if turns(mid) < p: lo = mid
        else: hi = mid
    return hi


def pulse(t, t0, up=.12, hold=.05, down=.2):
    return kit.sm(kit.seg(t, t0 - up, t0)) * (1 - kit.sm(kit.seg(t, t0 + hold, t0 + hold + down)))


def put(a, p, q, s):
    """Puts an object at p with the turn q and the size s (hidden when s is 0)."""
    e = a.e; e.location = p; e.rotation_quaternion = q; e.scale = (max(s, 1e-3),) * 3; kit.vis(e, s > 2e-3)


def arc(p, q, x, up): return p.lerp(q, x) + Vector((0, 0, up * 4 * x * (1 - x) + .25 * sm_(x * 3.0) * (1 - sm_(x * 1.4 - .2))))


def sm_(x): return kit.sm(x)


def tablet_screen():
    """The middle of the glass of the tablet in rig units, and the turn of a thing that lies on it."""
    R = Euler((TILT, 0, TABLET_TURN)).to_matrix(); c = tablet.e.location + R @ Vector((0, -.04, .37))
    return c, R.to_quaternion() @ Euler((math.pi / 2, 0, 0)).to_quaternion()


def lying(yaw): return Euler((0, 0, yaw)).to_quaternion()


# ---------------------------------------------------------------- the frame
def pose(t):
    seg, sm, smer, lerp, outb = kit.seg, kit.sm, kit.smer, kit.lerp, kit.outb
    op = smer(seg(t, 1.5, 3.4))
    kit.stage(t, open=op); st.place(op); st.dress(13); kit.dress(13)
    post0.up(1).lock(1); post1.up(1); collar.fit(1)
    p = turns(t); st.turn(machine_a(p))

    tablet.rise(t, 1.9); spare.rise(t, 2.2)
    hubp = st.at(*machine_hub(), .45); sc, sq = tablet_screen()
    A, B = pcs[0].spot("table", 0, 1), pcs[1].spot("table", 0, 1)

    # ---- the three moves of the first scenes: a card rides one lap, the hub rings, casts and views leave
    seatp = loop.seat(z=.40)
    moves = (4.0, 11.0, 13.6)
    for n, t0 in enumerate(moves):
        th = TH[n]
        c = cards3[n]
        # the card flies in to the door, rides to the hub, and is used up there
        if t0 - .5 < t < th + .25:
            x = sm(seg(t, t0 - .5, t0 + .1)); s = .34 * (1 - sm(seg(t, th, th + .25)))
            q = st.at(-1.2, -1.0, .8); kit.face(c, q.lerp(seatp, x) if t < t0 + .1 else seatp, (0, 0, 0), s * (outb(seg(t, t0 - .5, t0 - .2))))
    ring_t = [h for h in TH if t >= h]
    if ring_t: hub.ring(t - ring_t[-1])

    # chips and frames that stand before the first move: a cast and a view, over the hub
    show = outb(seg(t, 2.3, 2.7)) * (t < TH[0] + .02)
    if t < TH[0] + .02:
        bob = .02 * math.sin(t * 2.2)
        kit.face(chips[0], hubp + Vector((-.42, -.02, .05 + bob)), (0, 0, 0), show)
        kit.face(frames[0], hubp + Vector((.42, -.02, .12 - bob)), (0, 0, 0), show)

    # move 1: two casts and two views, the views fall on the floor and make a pile
    th = TH[0]; land = 6.0
    if th - .02 <= t:
        x1 = sm(seg(t, th + .05, th + 1.0))
        # chip 1 to phone B, chip 2 to phone A
        for c, dst in ((chips[0], B), (chips[1], A)):
            if th - .02 <= t < th + 1.05:
                src = hubp + Vector((-.42 if c is chips[0] else -.1, 0, 0))
                kit.face(c, arc(src, dst, x1, .15), (0, 0, 0), outb(seg(t, th - .02, th + .2)) * (1 if x1 < 1 else 0) * (1 - .6 * x1))
        for c, dst in ((frames[0], pile.loc + Vector((.15, .05, .06))), (frames[1], SPARE_AT + Vector((.55, -.40, .05)))):
            u = seg(t, th + .05, land)
            if th - .02 <= t < land:
                src = hubp + Vector((.42 if c is frames[0] else .1, 0, .1)); kit.face(c, arc(src, dst, sm(u), .8), (.25 * math.sin(u * 5), .5 * math.sin(u * 3), .3 * math.sin(u * 9)), outb(seg(t, th - .02, th + .2)))
            elif t >= land and t < 10.8:
                fl = 1 - sm(seg(t, 10.0, 10.8))
                put(c, dst, lying(.3 if c is frames[0] else -.4), fl)
    # the pile of frames: it drops in after the views and goes before the next move
    fade = 1 - sm(seg(t, 10.0, 10.8)); on = 5.7 < t < 10.9
    for g, loc, rot, dl in tiles:
        u = sm(seg(t, 5.7 + dl, 6.35 + dl)); g.location = loc + Vector((0, 0, 1.3 * (1 - u)))
        g.rotation_euler = (rot[0] * u, rot[1] * u, rot[2]); g.scale = (max(fade, 2e-3),) * 3
    kit.vis(pile.e, on)
    pile.e.rotation_euler = (0, 0, 0)

    # move 2: the hub looks at the dark tablet and builds no view
    if 11.3 < t < 12.4:
        bx = pulse(t, 11.45, .15, .6, .3); d = (sc - hubp); L = d.length
        beam.location = hubp; beam.rotation_quaternion = d.to_track_quat("Z", "Y"); kit.vis(beam, bx > .02); beam.scale = (max(bx, 1e-3), max(bx, 1e-3), L)
    th = TH[1]
    if th - .02 <= t < th + 1.1:
        x1 = sm(seg(t, th + .05, th + 1.0))
        for c, dst in ((chips[0], B), (chips[1], A)):
            src = hubp + Vector((-.42 if c is chips[0] else -.1, 0, 0)); kit.face(c, arc(src, dst, x1, .15), (0, 0, 0), outb(seg(t, th - .02, th + .2)) * (1 - .6 * x1) * (x1 < 1))

    # the tablet lights up
    lit = sm(seg(t, 14.0, 14.5)); tablet.glow.default_value = 1.4 * lit
    # move 3: two casts and one view that lands on the screen
    th = TH[2]
    if th - .02 <= t < th + 1.1:
        x1 = sm(seg(t, th + .05, th + 1.0))
        for c, dst in ((chips[0], B), (chips[1], A)):
            src = hubp + Vector((-.42 if c is chips[0] else -.1, 0, 0)); kit.face(c, arc(src, dst, x1, .15), (0, 0, 0), outb(seg(t, th - .02, th + .2)) * (1 - .6 * x1) * (x1 < 1))
    if th - .02 <= t < 17.0:
        u = sm(seg(t, th + .1, 15.6)); src = hubp + Vector((.42, 0, .1))
        if t < 15.6: kit.face(frames[0], arc(src, sc, u, .5), (0, 0, 0), outb(seg(t, th - .02, th + .25)) * lerp(1.0, .9, u))
        else: put(frames[0], sc, sq, .9)
    # the phones take the casts
    for ph in pcs:
        last = max([h + .95 for h in TH[:3] if t >= h + .95] or [-9])
        ph.show(table=["AH"] if last > 0 else [], glow=math.exp(-(t - last) * 3.5) if last > 0 else 0)

    # ---- the stopwatch on the loop ring
    q0 = Euler((math.radians(52), 0, 0)).to_quaternion()
    wp = st.at(SW_AT[0], SW_AT[1], TOP + .05)
    press = max([pulse(t, turn_time(n + .8), .12, .08, .25) for n in range(0, 4)])
    away = sm(seg(t, 18.4, 19.4))
    if t < 19.5:
        watch.hand.rotation_euler = (0, 0, -t * 2.0)
        watch.crown.location = (0, .11 - .02 * press, .035)
        watch.e.rotation_mode = "QUATERNION"; watch.e.location = wp + Vector((.6 * away, -.3 * away, .9 * away)); watch.e.rotation_quaternion = q0
        watch.e.scale = (max(.75 * (1 - .9 * away), 2e-3),) * 3; kit.vis(watch.e, away < .999)

    # ---- the hero move and full load
    seatp = loop.seat(z=.40)
    hero_on = 21.0 < t < 25.9
    if hero_on:
        x = sm(seg(t, 21.0, 21.7)); s = .34 * (1 - sm(seg(t, 25.6, 25.9)))
        kit.face(hero, st.at(-1.2, -1.0, .8).lerp(seatp, x) if t < 21.7 else seatp, (0, 0, 0), s * outb(seg(t, 21.0, 21.3))); kit.studs(t)
    th = TH[3]
    if th - .02 <= t < th + 1.1:                    # the camera is close: the casts come out at the sides of the hub and stay small
        x1 = sm(seg(t, th + .05, th + 1.0))
        for c, dst in ((chips[0], B), (chips[1], A)):
            src = hubp + Vector((.95 if c is chips[0] else -.95, 0, .1)); kit.face(c, arc(src, dst, x1, .15), (0, 0, 0), .55 * outb(seg(t, th - .02, th + .2)) * (1 - .6 * x1) * (x1 < 1))
    # full load: the punch runs 14 times a second, the tape runs out fast, cards stream through the door
    n = 0.0
    if t >= CRANK[0]:
        f = sm(seg(t, CRANK[0], CRANK[0] + .3)) * (1 - sm(seg(t, CRANK[1], CRANK[1] + 1.0)))
        n = 14.3 * (min(t, CRANK[1]) - CRANK[0]) + (14.3 * (1 - (1 - seg(t, CRANK[1], CRANK[1] + 1.0)) ** 2) * .5 if t > CRANK[1] else 0)
        punch.hit(f * (.5 - .5 * math.cos(math.tau * (t - CRANK[0]) / .07)))
        for j in range(12):
            t0 = CRANK[0] + .15 + j * .22; x = seg(t, t0, t0 + .7)
            if 0 < x < 1:
                c = crank[j % 6]; src = st.at(-1.5, -1.15, .6); mid = hubp + Vector((0, -.1, 0)); dst = st.at(1.6, -1.3, .9)
                pp = src.lerp(mid, sm(x * 2)) if x < .5 else mid.lerp(dst, sm(x * 2 - 1))
                kit.face(c, pp, (0, 0, 0), .30 * min(1, x * 6) * min(1, (1 - x) * 4))
    hits = [turn_time(k + .494) for k in (0, 1, 2, 6)]
    n += sum(sm(seg(t, h, h + .3)) for h in hits)
    if t < CRANK[0]: punch.hit(max(pulse(t, h, .15, .06, .2) for h in hits))
    tape.run(n)


def machine_a(p):
    from kit import machine
    return machine.STOP["door"] - math.tau * p


def machine_hub():
    from kit import machine
    return machine.M["hub"][0], machine.M["hub"][1]
