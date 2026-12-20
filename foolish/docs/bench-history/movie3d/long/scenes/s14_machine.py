"""S14, M10: one small machine. The three services of M9 fly into one doll. Inside is a watch: a wheel, a kernel, two workers and a press.
One move crosses it. Then the press prints two writes in one stroke, refuses one, and a third thread empties the log tray."""
import math

import numpy as np

from kit import cam, machine, state

ID = "S14"
TAU = math.tau
WAIVE = [("G3", "card_tray2", 33.0, 34.0, "the refused card lies on its tray and goes out with it")]
HOLD = .34                                                                      # the size of a card that a figure carries
H1, H2, K, B0, B1, B2, LV = (.45, .08), (.68, .20), (.26, .07), (-.56, -.02), (-.36, -.04), (-.28, -.20), (-.05, .07)
TOYS = (("url", "door", 1.80, .17, "gold"), ("dynamodb", "drum", 2.55, .16, "red"), ("iot", "hub", 3.40, .18, "amber"))      # name, the part on its landing place, launch, size at the end, rope

# t, az, el, dist, target, focal
KEYS = [(0, -4, 13, 7.8, (.1, .3, 1.2), 33), (1.5, -4, 13, 7.8, (.1, .3, 1.2), 33), (4.7, -5, 19, 7.2, (.1, .1, 1.15), 33), (5.6, -5, 19, 7.2, (.1, .1, 1.15), 33),
        (7.3, *machine.VIEW), (11, *machine.VIEW), (22.2, 6, *machine.VIEW[1:]), (24.0, -20, 30, 3.1, (-.42, .10, 1.22), 50), (36.2, -14, 30, 3.05, (-.42, .10, 1.22), 50),
        (38.0, -36, 35, 2.8, (-.50, .0, 1.05), 50), (42.2, -32, 35, 2.75, (-.50, .0, 1.05), 50), (44.2, *machine.VIEW), (48.6, -6, *machine.VIEW[1:]),
        (50.2, 16, 24, 5.2, (1.2, 0, 1.3), 38), (53, 16, 24, 5.2, (1.2, 0, 1.3), 38), (59, -4, 13, 7.8, (.1, .3, 1.2), 33)]

# The strokes of the press that stand alone: the worker takes the lever, the plate goes down, it is down, it goes up, it is up.
STROKES = ((16.95, 17.12, 17.40, 17.62, 18.00), (25.80, 28.32, 28.60, 28.95, 29.40), (34.02, 34.18, 34.40, 34.70, 35.10))
STEADY = (37.0, .90, 6)                                                         # then strokes without a pause: start, time of one, count
FAST = (43.2, .40, 14)
SWEEPS = (38.6, 39.6, 40.6, 41.6)
CYCLE = ("6S", "8C", "TD", "9H", "JC", "KD")


def wheel_keys():
    """The angle of the loop wheel. It always runs clockwise, so the angle goes down."""
    S = machine.STOP; d, w, h = S["door"], S["worker1"], S["hub"]
    return [(5.5, d + 1.5 * TAU), (10.9, d), (11.9, d), (13.05, w), (13.3, w), (18.15, w - TAU), (18.4, w - TAU), (18.75, h - TAU), (19.15, d - 2 * TAU), (21.1, d - 2 * TAU), (36.5, d - 5 * TAU), (43.0, d - 7 * TAU), (48.8, d - 14 * TAU), (54.0, d - 15 * TAU)]


def build(k):
    global kit, st, P, hero, cross, old, ropes, boards, gcards, rcards, ccards, ticks, frames, seedglow, window, bundles, swarm, signs, WK, track, S1, S2
    kit = k; mats, mesh = kit.mats, kit.mesh; P = kit.machine; st = P("stage"); st.make(10); WK = wheel_keys()
    old = kit._parts(9)
    hero = kit.hero(); boards = [kit.board("B14", table=("AH",), own=("6C", "TS", "8H", "KD"), other=5), kit.board("A14", table=("AH",), own=("9S", "JC", "7D", "QS"), other=6)]
    gcards = [kit.card("QS", "g1", mats.GOLD), kit.card("7D", "g2", mats.BLUE)]; rcards = [kit.card("TH", "r1", mats.GOLD), kit.card("8S", "r2", mats.BLUE)]; ccards = [kit.card(c, "c" + c) for c in CYCLE]
    hid = kit.hidden
    ropes = []
    for name, _, _, _, col in TOYS: ropes.append(hid(mesh.lathe("rope", [(.014, 0), (.014, 1)], kit.RIG, [kit.paths.thread_mat(col)], n=10)))
    ticks = []
    for i in range(3):
        o = hid(mesh.empty("tick", kit.RIG)); o.rotation_mode = "QUATERNION"; ticks.append(o)
        for x, y, L, a in ((-.062, -.030, .115, -.80), (.045, .020, .220, .95)): mesh.box("tk", L, .040, .030, o, mats.GLOWG, (x, y, 0), .010).rotation_euler = (0, 0, a)
    red = mats.mat("refused red", (.55, .004, .004), rough=.5, emit=(1, .01, .01), es=.5); cross = hid(mesh.empty("cross", kit.RIG)); cross.rotation_mode = "QUATERNION"          # the mark of the refused write
    for a in (-.785, .785): mesh.box("xk", .215, .036, .022, cross, red, (0, 0, .012 * (a > 0)), .010).rotation_euler = (0, 0, a)
    # The hero card meets the kernel, the file and the hub in turn, and each one shows its sign then.
    signs = machine.Signs(kit, also=[("seed", 14.1, 15.9), ("drum", 16.5, 18.2), ("hub", 18.8, 20.8), ("drum", 23.6)])
    frames = []                                                                 # a light frame on each tray: gold is a savepoint, red is a refusal
    for m in (mats.GLOWG, mats.GLOWR):
        for tr in P("press").trays:
            e = hid(mesh.empty("sp", tr)); frames.append(e)
            for x, y, sx, sy in ((0, .130, .222, .009), (0, -.130, .222, .009), (.107, 0, .009, .26), (-.107, 0, .009, .26)): mesh.box("spb", sx, sy, .010, e, m, (x, y, .014), 0)
    seedglow = hid(mesh.ring("sg2", .20, .008, st.e, mats.GLOW, (.16, .38, .07)))
    def tag(parent, n, loc, size, rot=(0, 0, 0)):
        e = mesh.empty("tag", parent); e.location = loc; e.rotation_euler = rot
        mesh.lathe("tgd", [(1e-4, .010), (size, .010), (size, 0)], e, [mats.INK], n=28); mesh.ring("tgr", size, size * .12, e, mats.GOLD, (0, 0, .006), n=28); mesh.text(n, size * 1.5, e, mats.LABEL, (0, 0, .014), (0, 0, 0), depth=.004); return e
    tag(rcards[0].e, "7", (.20, .28, .010), .105); tag(rcards[1].e, "6", (.20, .28, .010), .105)        # the version that each writer read
    window = hid(tag(P("press").e, "7", (-.16, -.034, .737), .052, (math.pi / 2, 0, 0)))                 # the version of the game
    bundles = []
    for i in range(4):
        e = hid(mesh.empty("bun", st.e)); bundles.append(e)
        for j in range(3): o = mesh.obj("bs", P("wal").sheets[0].children[0].data, e, loc=(.004 * j, .003 * j, j * .0085)); mesh.box("bl", .15, .010, .0015, e, mats.BLUE, (0, .05 - .05 * j, .0235), 0)
    swarm = kit.swarm("s14", 28); track = full_track(); r = kit.rng("s14 jitter")
    track["jit"] = np.array([[r.uniform(-1, 1) for _ in range(4)] for _ in range(28)])
    # Where the two workers stand, by time.
    S1 = [(13.35, *H1), (13.9, *K), (15.45, *K), (16.35, *LV), (17.72, *LV), (18.3, *H1), (23.0, *H1), (24.2, *B0), (24.95, *B0), (25.5, *LV), (29.45, *LV), (31.0, *H1), (31.5, *H1), (32.5, *B0), (32.95, *B0), (33.5, *LV), (49.1, *LV), (50.0, *H1)]
    S2 = [(24.5, *H2), (26.1, *B1), (26.85, *B1), (27.3, *B2), (29.45, *B2), (29.7, *B1), (30.1, *B1), (31.5, *H2), (31.7, *H2), (32.75, *B1), (34.0, *B1), (35.5, .20, -.05), (36.3, .20, -.05), (49.1, .20, -.05), (50.0, *H2)]


# ---------------------------------------------------------------- small helpers
def keyed(K, t): return float(cam.path([a for a, _ in K], [[b] for _, b in K], t)[0])
def arc(a, b, u, h=.16): return a.lerp(b, u) + kit.Vector((0, 0, h * 4 * u * (1 - u)))


def show(card, p, flat=0.0, s=HOLD, spin=0.0, yaw=0.0):
    """A card at p. flat 0 looks at the camera, flat 1 lies on its back."""
    az, el = AZEL; q = kit.Euler((math.radians(90 - el), 0, math.radians(az))).to_quaternion() @ kit.Euler((0, spin, 0)).to_quaternion()
    q = q.slerp(kit.Euler((0, 0, yaw)).to_quaternion(), kit.sm(flat)); e = card.e; e.location = p; e.rotation_quaternion = q; e.scale = (max(s, 2e-3),) * 3; kit.vis(e, s > 3e-3)


def cycles(t, c):
    """(number, part from 0 to 1) of the stroke at time t, or None."""
    x = (t - c[0]) / c[1]; return (int(x), x % 1) if 0 <= x < c[2] else None


def lever(t):
    """How far the press is down at time t, 0 to 1, and whether the worker holds the lever."""
    for g, a, b, c, d in STROKES:
        if g <= t < d: return kit.inc(kit.seg(t, a, b)) * (1 - kit.sm(kit.seg(t, c, d))), t < c
    for c in (STEADY, FAST):
        n = cycles(t, c)
        if n: return kit.sm(kit.seg(n[1], .05, .30)) * (1 - kit.sm(kit.seg(n[1], .45, .85))), True
    return 0.0, 36.9 < t < 48.9


def hits(t0=0, t1=99):
    """The times when the plate meets the bed."""
    h = [s[2] for s in STROKES] + [c[0] + c[1] * (i + .30) for c in (STEADY, FAST) for i in range(c[2])]; return [x for x in h if t0 <= x < t1]


def log(t):
    """The sheets in the log tray: one stroke drops two, a sweep takes three."""
    n = 0.0
    for x in hits(): n += 2 * kit.sm(kit.seg(t, x + .05, x + .45))
    for x in SWEEPS: n -= 3 * (t >= x + .25)
    return max(0.0, n) if t < 43.0 else 5 + 4 * kit.bump(((t - 43) / 1.6) % 1)


def full_track():
    """The way of the cards at full load, in stage units, as points of equal distance."""
    r = machine.pr(machine.N_LOOP) * .9; on = lambda a: (r * math.sin(a), -.40 - r * math.cos(a), .20); S = machine.STOP
    ring1 = [on(S["door"] + (S["worker1"] - S["door"]) * i / 6) for i in range(7)]; ring2 = [on(S["worker1"] + (S["door"] - TAU - S["worker1"]) * i / 6) for i in range(7)]
    pts = [(-3.2, -.50, 1.2), (-1.7, -.60, .85), (-.92, -.72, .40), (-.64, -.60, .20)] + ring1 + [(.26, .12, .52), (.12, .20, .74), (-.15, .16, .66), (-.40, .28, .50), (-.62, .28, .46), (-.50, .02, .62), (-.10, -.02, .58)] + ring2 + [(-.64, -.60, .20), (-1.0, -.86, .34), (-1.9, -1.00, .60), (-3.4, -1.10, .95)]
    p = np.array(pts); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]; u = np.linspace(0, 1, 24, endpoint=False)[:, None]; out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    w = np.vstack(out); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(w, axis=0), axis=1))]; g = np.linspace(0, s[-1], 900); return dict(w=np.stack([np.interp(g, s, w[:, i]) for i in range(3)], 1))


# ---------------------------------------------------------------- the beats
def doll(t):
    """The doll opens, shuts with a clap on the three services, opens again, and closes at the end. Returns how far it is open."""
    sq = 1.0
    for _, _, a, _, _ in TOYS: x = t - a - 1.0; sq -= (.085 * math.exp(-x * 6) * math.cos(x * 19)) if 0 <= x < 1.2 else 0
    clap = 5.02; x = t - clap; sq -= (.11 * math.exp(-x * 6.5) * math.cos(x * 18)) if 0 <= x < 1.4 else 0
    sq += .05 * kit.bump(kit.seg(t, 5.45, 5.75)) * -1
    kw = {}
    if t < 5.4:         # the lid goes up and to the left, out of the way of the three flights
        a, b = kit.sm(kit.seg(t, 1.55, 2.25)), kit.seg(t, 4.62, clap); o = a * (1 - kit.sm(b)); lift = .55 * kit.bump(a) + .40 * kit.bump(b) * (1 if 0 < b < 1 else 0)
        kw = dict(top=kit.Vector((-1.55 * o, .75 * o, -.05 * o + lift)), top_rot=kit.Euler((0, -.22 * o, 0))); op = min(1.0, o * 1.6)
        kit.stage(t, sq=sq, **kw); st.place(1.0 if op > .02 else 0); return op
    op = kit.smer(kit.seg(t, 5.7, 7.0)) * (1 - kit.smer(kit.seg(t, 53.5, 55.2))); x = t - 55.2; sq -= (.05 * math.exp(-x * 6.5) * math.cos(x * 18)) if 0 <= x < 1.6 else 0
    kit.stage(t, open=op, sq=sq); st.place(min(1, op * 1.5)); return op


def toys(t):
    """The ring, the stack and the ball fly into the doll and shrink. A taut rope pulls each one: the rope was the trip."""
    if t >= 5.02: return
    mouth = kit.Vector((0, 0, 1.06))
    for (name, part, a, s1, _), rope in zip(TOYS, ropes):
        o = kit.cloud(name); goal = st.at(*machine.M[part]); x = kit.seg(t, a, a + 1.0); u = x * x * (3 - 2 * x); crouch = kit.bump(kit.seg(t, a - .35, a + .05)); p = arc(o.loc, goal, u, .62)
        s = math.exp(kit.lerp(0, math.log(s1), kit.sm(kit.seg(x, .12, 1)))); y = t - a - 1.0; q = 1 - .10 * crouch - (.28 * math.exp(-y * 8) * math.cos(y * 22) if y >= 0 else 0)
        o.put(p, (0, 0, TAU * u * (1 if name != "url" else 0)), (s / math.sqrt(q), s / math.sqrt(q), s * q))
        if name == "dynamodb": o.spin.rotation_euler = (0, 0, .25 * t)
        g = kit.sm(kit.seg(t, 1.6 + .1 * (a - 1.8), 2.0 + .1 * (a - 1.8)))      # the rope goes out, then it pulls the thing in
        if 0 < g and x < .97:
            far = in_mid(o); d = far - mouth; L = d.length * g; rope.location = mouth; rope.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); w = .75 + .5 * kit.sm(x * 3); rope.scale = (w, w, max(L, 1e-3)); kit.vis(rope, True)


def in_mid(o): return o.e.location + kit.Vector((o.mid.x * o.e.scale.x, o.mid.y * o.e.scale.y, o.mid.z * o.e.scale.z))


def leftovers(t):
    """What else M9 had falls flat and goes."""
    for a in old:
        if a.key in ("url", "dynamodb", "iot"): continue
        x = kit.inc(kit.seg(t, 1.7, 2.5)); a.put(rot=(a.rot.x - 1.5 * x, a.rot.y, a.rot.z), s=1 - kit.sm(kit.seg(t, 2.5, 3.1)))


def one_move(t):
    """The hero move, 11.0 to 21.0."""
    if not 10.9 < t < 21.3: return
    h1 = machine.hands(P("worker1")); press = P("press"); loop = P("loop"); seat = loop.seat(z=.25)
    door = st.at(-.64, -.60, .22); out = st.at(-.80, -.83, .34); far = kit.port("phoneA"); seed = st.at(.16, .30, .46); p, flat, spin, s = seat, 0.0, 0.0, HOLD
    if t < 11.55: u = kit.outc(kit.seg(t, 10.95, 11.55)); p = arc(far, out, u, .5)
    elif t < 11.9: u = kit.sm(kit.seg(t, 11.55, 11.9)); p = out.lerp(door, u).lerp(door.lerp(seat, u), u)
    elif t < 13.05: pass
    elif t < 14.0: p = arc(loop.seat(machine.STOP["worker1"], .25), h1, kit.sm(kit.seg(t, 13.05, 13.35)), .10)
    elif t < 15.4:      # the kernel reads the card and plays it
        u = kit.sm(kit.seg(t, 14.0, 14.4)) * (1 - kit.sm(kit.seg(t, 15.05, 15.4))); p = h1.lerp(seed, u); spin = TAU * kit.smer(kit.seg(t, 14.4, 15.05)); s = HOLD * (1 + .25 * kit.bump(kit.seg(t, 14.4, 15.1)))
    elif t < 16.4: p = h1
    elif t < 17.95: u = kit.sm(kit.seg(t, 16.4, 16.85)); p = arc(machine.hands(P("worker1")) if t < 16.6 else st.at(LV[0], LV[1], .5), press.bed(1), u, .14); flat = kit.seg(t, 16.45, 16.85); s = kit.lerp(HOLD, .30, u)
    elif t < 18.3: u = kit.sm(kit.seg(t, 17.95, 18.2)); p = arc(press.bed(1), h1, u, .05); flat = 1 - u; s = kit.lerp(.30, HOLD, u)
    elif t < 18.5: p = arc(h1, seat, kit.sm(kit.seg(t, 18.3, 18.5)), .08)
    elif t < 20.2: pass
    else: p, s = leave(t, 20.2, 21.0, HOLD)
    show(hero, p, flat, s, spin); kit.studs(t)
    if t < 14.8 < t + .1 or 14.4 < t < 15.6: kit.vis(seedglow, True); q = 1 + .25 * kit.bump(kit.seg(t, 14.4, 15.6)); seedglow.scale = (q, q, q); seedglow.location = (.16, .38, .07 + .34 * kit.seg(t, 14.4, 15.5))
    # The kernel makes one board for each seat. They wait over it until the write is safe, then they ride out.
    for i, b in enumerate(boards):
        home = st.at(.20 + .27 * i, .44, .86 + .012 * math.sin(t * 2 + i)); born = kit.seg(t, 15.0 + .12 * i, 15.45 + .12 * i)
        if t < 15.0 or t > 20.25: continue
        s = .30 * kit.outb(born); p = st.at(.16, .38, .55).lerp(home, kit.sm(born))
        if t > 18.2: u = kit.sm(kit.seg(t, 18.2, 18.5)); p = arc(home, seat + kit.Vector((.03 * (2 * i - 1), .03 + .02 * i, .02 + .02 * i)), u, .05)
        if t >= 19.2 + .22 * i: p, s = leave(t, 19.2 + .22 * i, 20.0 + .22 * i, .30)
        kit.face(b, p, (0, 0, .08 - .16 * i), s)


def leave(t, a, b, s):
    """The way out of the machine: from the carriage through the door, then to the lower left and out of the picture. (place, size)"""
    u = kit.seg(t, a, b); door, out, end = P("loop").seat(z=.25).lerp(st.at(-.64, -.60, .24), kit.sm(u * 3)), st.at(-.90, -.95, .34), kit.Vector((-2.9, -2.5, .75)); v = kit.seg(u, .25, 1)
    v = v * v * (1.6 - .6 * v); return door.lerp(out, v).lerp(out.lerp(end, v), v), s * (1 - .35 * u) * (u < 1)


def pair(t, cards, a0, a1, pick, refused=False):
    """Two workers bring a card each. a0 and a1 are the times when the cards go on the press; pick is when they come off."""
    start = min(a0, a1) - 2.2
    if not start < t < pick + 2.2: return
    press = P("press")
    for i, (c, a) in enumerate(zip(cards, (a0, a1))):
        h = machine.hands(P(f"worker{i + 1}")); came = kit.sm(kit.seg(t, a - 1.5 - .3 * i, a - 1.1 - .3 * i)); go = 33.95 if refused and i else pick + .1 * i; gone = 1 - kit.sm(kit.seg(t, go + 1.5, go + 1.9))
        if came <= 0 or gone <= 0: continue
        o = kit.sm(kit.seg(t, 33.4, 33.75)) * (1 - kit.sm(kit.seg(t, 34.6, 35.1))) if refused and i else 0.0
        if t < a: show(c, h, 0, HOLD * came)
        elif t < go: u = kit.sm(kit.seg(t, a, a + .4)); b = press.bed(i, o); show(c, arc(h, b, u, .10) + kit.Vector((.008 * math.sin(t * 60) * kit.bump(kit.seg(t, 33.1, 33.45)) * (refused and i), 0, 0)), kit.seg(t, a + .05, a + .4), kit.lerp(HOLD, .30, u))
        else: u = kit.sm(kit.seg(t, go, go + .4)); show(c, arc(press.bed(i, o), h, u, .08), 1 - u, kit.lerp(.30, HOLD, u) * gone)
        if refused and i:
            x = kit.outb(kit.seg(t, 33.3, 33.6)) * gone; y = kit.sm(kit.seg(t, 33.95, 34.35))
            if x > 0: kit.face(cross, kit.Vector(c.e.location) + kit.Vector((.02, -.09, .10)).lerp(kit.Vector((.02, -.12, .03)), y), s=x)
        else:
            x = kit.outb(kit.seg(t, go - .25 + .05 * i, go + .1 + .05 * i)) * gone; e = c.e.location
            if x > 0: kit.face(ticks[i], kit.Vector(e) + kit.Vector((.07, -.10, .06 + .05 * x)), s=x * .62)


def trays(t):
    press = P("press"); sp = kit.span(t, 27.55, 28.45, .25, .2); bad = kit.span(t, 33.05, 34.5, .15, .4)
    for i in (0, 1):
        kit.vis(frames[i], sp > .05 and (t > 27.6 + .25 * i)); kit.vis(frames[2 + i], bad > .05 and i == 1)
    press.tray(1, kit.sm(kit.seg(t, 33.4, 33.75)) * (1 - kit.sm(kit.seg(t, 34.6, 35.1))))
    kit.grow(window, kit.outb(kit.seg(t, 31.9, 32.3)) * (1 - kit.sm(kit.seg(t, 36.4, 36.8))))


def steady(t):
    """Cards go under the press in pairs while the checkpointer works."""
    press = P("press")
    for i in range(STEADY[2]):
        c = STEADY[0] + STEADY[1] * i
        for j in (0, 1):
            a, b = kit.sm(kit.seg(t, c - .42 + .05 * j, c - .02 + .03 * j)), kit.sm(kit.seg(t, c + .46 + .04 * j, c + .88 + .03 * j))
            if not (0 < a and b < 1): continue
            away = st.at(.62, .02 + .1 * j, .62); bed = press.bed(j); p = arc(away, bed, a, .16) if b <= 0 else arc(bed, st.at(.55, -.12 - .1 * j, .40), b, .18)
            card = ccards[(2 * i + j) % 6]; show(card, p, a if b <= 0 else 1 - b, .30 * min(1, a * 5) * min(1, (1 - b) * 5))


def sweep(t):
    """The checkpointer empties the log tray into the drum. The press does not wait."""
    f = P("checkpointer"); at = machine.hop(f, t, [(0, -.81, -.30)], look=2.5 * kit.sm(kit.seg(t, 38.1, 38.5)) * (1 - kit.sm(kit.seg(t, 49.2, 49.7))))
    times = list(SWEEPS) + [43.4 + 1.6 * i for i in range(4)]; hit = 0.0
    for x in times:
        y = t - x
        if -.3 < y < .6: hit = -.55 * kit.sm((y + .3) / .3) if y < 0 else kit.lerp(-.55, .85, kit.outc(y / .22)) if y < .22 else .85 * (1 - kit.sm((y - .22) / .38))
    f.broom.rotation_euler = (-hit, .12, 0); f.broom.location = (.10, -.05 - .05 * hit, .02 * abs(hit)); f.e.rotation_euler.x = -.14 * hit
    for i, x in enumerate(SWEEPS):
        u = kit.seg(t, x + .25, x + .85); b = bundles[i]; kit.vis(b, 0 < u < 1)
        if 0 < u < 1:
            a, d = kit.Vector(machine.M["wal"]) + kit.Vector((0, 0, .09)), kit.Vector((-.56, .22, .20)); v = kit.sm(u); b.location = arc(a, d, v, .14); b.rotation_euler = (.9 * v, 0, .3 + 1.2 * v); s = 1 - .72 * kit.inc(u); b.scale = (s, s, s)


def full_load(t):
    if not 43.0 < t < 50.2: return
    w, j = track["w"], track["jit"]; n = len(j); per = 2.6; u = ((t - 43.1) / per + np.arange(n) / n) ; born = u - np.arange(n) / n
    f = u % 1.0; on = np.clip((t - 43.1) / per * 1.15 - f + .02, 0, 1) > 0         # the stream comes in from the door
    stop = np.clip(1 - (t - 48.5) / 1.3 * 1.2 + 0 * f, 0, 1) if t > 48.5 else 1.0
    live = on & (f > (np.clip((t - 48.4) / 1.5, 0, 1.01) if t > 48.4 else -1))
    i = np.clip(f * 899, 0, 898).astype(int); fr = (f * 899 - i)[:, None]; p = w[i] * (1 - fr) + w[i + 1] * fr; d = w[np.minimum(i + 6, 899)] - w[np.maximum(i - 6, 0)]
    p = p + j[:, :3] * np.array([.025, .025, .030]); q = np.array([0, 0, .97]) + p * machine.UNIT; M = kit.RIG.matrix_basis; R = np.array(M.to_3x3()); T = np.array(M.translation)
    yaw = np.arctan2(d[:, 1], d[:, 0]) + kit.RIG.rotation_euler.z; rot = np.stack([np.full(n, .95) + .2 * j[:, 3], .15 * j[:, 0], np.radians(AZEL[0]) + kit.RIG.rotation_euler.z + .35 * np.sin(yaw) + .2 * j[:, 1]], 1)
    edge = np.clip(np.minimum(f, 1 - f) * 12, 0, 1); size = .088 / .20 * kit.RIG.scale.x
    swarm.set(q @ R.T + T, rot, np.where(live, size * edge, 0.0))


def pose(t):
    global AZEL
    c = kit.keyed(t, KEYS); AZEL = c[0], c[1]; op = doll(t); kit.look(*c, None, kit.lerp(1.0, .55, kit.sm(kit.seg(t, 6, 7.4)) * (1 - kit.sm(kit.seg(t, 53, 56)))))
    for w in ("A", "B"): kit.phone(w).put().show()
    if t < 5.02: leftovers(t); toys(t); return
    if op <= .02: return
    st.dress(10); kit.machine("loop").turn(keyed(WK, t))
    if t < 7.4:         # the parts come to life with the first turn of the wheel
        for i, n in enumerate(machine.ON[10].split()):
            x = kit.outb(kit.seg(t, 5.9 + .05 * i, 6.6 + .05 * i)); P(n).e.scale = (max(.02, x),) * 3
    press, drum, w1, w2 = P("press"), P("drum"), P("worker1"), P("worker2"); x, held = lever(t); press.press(x)
    look = lambda a, b, y: y * kit.sm(kit.seg(t, a, a + .3)) * (1 - kit.sm(kit.seg(t, b, b + .3)))
    machine.hop(w1, t, S1, look=look(13.9, 15.3, 2.8)); machine.hop(w2, t, S2, look=0)
    grab = next((s[0] for s in STROKES if s[0] - .26 <= t < s[3]), 36.9 if t > 36.6 else None)
    if grab is not None and t < 49.1:         # he jumps to the red ball, hangs on it, and his weight pulls the plate down
        h = press.handle(); f = kit.Vector((*LV, machine.TOP)); u = kit.sm(kit.seg(t, grab - .26, grab)); p = kit.Vector((h.x, h.y - .03, h.z - .385 + .0)); p.z = max(p.z, machine.TOP)
        back = kit.sm(kit.seg(t, 48.8, 49.1)); end = next((s for s in STROKES if s[0] == grab), None)
        if end: back = kit.sm(kit.seg(t, end[2] + .05, end[3]))
        q = f.lerp(p, u * (1 - back)); q.z += .05 * kit.bump(u); sway = .10 * math.sin(t * 5.2) * (held and x < .3) * u; w1.put(q, (0, sway, look(99, 99, 0) + .3 * u * (1 - back)), 1.0)
    for y in hits():    # the stroke shakes the press and lights the drum
        z = t - y
        if 0 <= z < .5: kit.vis(drum.glow, True); g = 1 + .10 * kit.sm(z / .5); drum.glow.scale = (g, g, 1 - z * 1.6); drum.glow.location = (0, 0, -.16 * z / .5); press.e.location.z += .006 * math.exp(-z * 14) * math.cos(z * 60); break
    drum.spin(.35 * t + sum(.5 * kit.sm(kit.seg(t, y, y + .35)) for y in hits(0, t + .01)))
    P("wal").fill(log(t)); trays(t); sweep(t)
    P("door").open(kit.span(t, 11.25, 12.1, .25, .3) + kit.span(t, 18.95, 21.3, .2, .3) + kit.span(t, 43.0, 49.4, .3, .4))
    if 19.1 < t < 22.5: P("hub").ring(t - 19.15)
    if 43.4 < t < 50.0: P("hub").ring((t - 43.4) % .8)
    one_move(t); pair(t, gcards, 24.4, 26.3, 29.45); pair(t, rcards, 32.55, 32.8, 34.95, True); steady(t); full_load(t); signs.pose(t)
