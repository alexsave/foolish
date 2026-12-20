"""S16, M12: smaller pushes. A glass phone holds the same kernel as the server, so it plays the move by itself from a small chip.
Two keys compare the boards. Then the loop wheel is pinned on the post CPU 0, the other threads share CPU 1, and the punch gets a collar."""
import math

from kit import cam, machine, props, state
from kit.cards import small

ID = "S16"
TAU = math.tau
SPOT, YAW = (2.35, -.75, 0), math.radians(-15)           # where the glass phone stands
W, H, DEEP = .92, 1.62, .40                             # the glass case
KEYS = [(0, -4, 13, 7.8, (.1, .3, 1.2), 33), (1.5, -4, 13, 7.8, (.1, .3, 1.2), 33), (3.4, 10, 25, 6.2, (1.1, -.35, .60), 36), (9.0, 12, 25, 6.1, (1.1, -.35, .60), 36),
        (10.9, -7, 13, 5.9, (2.61, -.75, .66), 46), (20.5, -3, 14, 5.6, (2.61, -.75, .66), 46),
        (22.2, 0, 15, 3.1, (.05, -1.25, 1.0), 50), (24.7, 3, 15, 3.0, (.05, -1.25, 1.0), 50), (26.4, *machine.VIEW), (33.4, -4, *machine.VIEW[1:]),
        (34.9, 26, 30, 2.6, (.36, -.22, 1.10), 50), (37.0, 22, 30, 2.5, (.36, -.22, 1.10), 50), (38.3, *machine.VIEW), (42.2, -6, *machine.VIEW[1:]),
        (43.5, 16, 24, 5.2, (1.2, 0, 1.3), 38), (46.5, 16, 24, 5.2, (1.2, 0, 1.3), 38), (49, -4, 13, 7.8, (.1, .3, 1.2), 33)]
BITE = (.085, .035, .105, .055)                         # the four notches: one for each byte of the check
WRONG = (.085, .115, .030, .055)


def build(k):
    global kit, st, P, V, case, seed, gears, slots, glow, flag, frame, frame2, spark, twin, chip, chip2, chip3, chip4, hero, keys, kA, kB, kC, glint_ok, glint_no, walls, hid, WK, phones, ridecard, signs
    kit = k; m, g = kit.mats, kit.mesh; V = kit.Vector; hid = kit.hidden; P = kit.machine; st = P("stage");
    frame = machine.Frame("frame", table=("AS", "6C"), own=("TS", "8H", "KD", "JS", "QH"), other=5); machine.MADE["frame"] = frame; frame2 = machine.Frame("frame2", table=("AS", "6C", "AH", "AD"), own=("TS", "8H", "KD", "JS", "QH"), other=3)
    st.make(12); P("worker2"); chip, chip2, chip3, chip4 = P("chip"), machine.Chip("chip2", "AD"), P("chip3"), P("chip4")
    hero = kit.hero(); ridecard = kit.card("6C", "ride"); phones = (kit.phone("A"), kit.phone("B")); WK = wheel_keys()
    green = m.mat("glowgreen", (0, 0, 0), emit=(.04, 1, .22), es=7)

    # ---- the glass phone
    case = kit.actor("glass phone", SPOT, centre=(0, 0, H / 2), rot=(0, 0, YAW), guard=True); e = case.e
    g.box("gb", W + .10, DEEP + .08, .085, e, m.INK, (0, 0, 0), .025); g.box("gb2", W + .14, DEEP + .12, .030, e, m.GOLD, (0, 0, .0), .012); g.box("gt", W + .04, DEEP + .04, .045, e, m.INK, (0, 0, H + .02), .02); g.box("gt2", W + .07, DEEP + .07, .016, e, m.GOLD, (0, 0, H + .02), .006)
    for x in (-W / 2, W / 2):
        for y in (-DEEP / 2, DEEP / 2): g.lathe("gc", [(.020, .08), (.020, H + .02)], e, [m.GOLD], (x, y, 0), 16)
    pane = kit.glass("case glass", color=(.55, .75, 1), alpha=.07)
    for sx, sy, x, y in ((W - .03, .008, 0, -DEEP / 2), (.008, DEEP - .03, -W / 2, 0), (.008, DEEP - .03, W / 2, 0)): g.box("gp", sx, sy, H - .07, e, pane, (x, y, .085), 0)
    for x in (-.14, .14): g.box("slot", .26, .03, .006, e, m.GOLD, (x, 0, H + .064), .002)
    g.text("PLAYER B", .055, e, m.LABEL, (0, -DEEP / 2 - .045, .057), depth=.005)
    b = case.board = g.empty("case board", e); b.location = (0, .13, 1.02); b.rotation_euler = (math.pi / 2 - .06, 0, 0)      # the board it kept, as big as a push
    g.box("cf", W - .04, 1.07, .03, b, m.GOLD, (0, 0, -.034), .012); g.box("cg", W - .09, 1.02, .03, b, m.FELT, (0, 0, -.026), .008)
    slots = [hid(g.obj("sc", small("AH"), b)) for _ in range(16)]; [small(c) for c in ("AS", "6C", "AD", "TS", "8H", "KD", "JS", "QH", None)]
    seed = props.Seed("phone_seed"); seed.e.parent = e; seed.parent = e; seed.e.location = seed.loc = V((0, -.045, .125)); state.HIDDEN.discard(seed.e.name)
    gears = [machine.gear("cw", 30, e, machine.BRASS, (0, -.045, .090), spokes=0, bore=.03, jewel=False), machine.gear("cp", 14, e, m.STEEL, (-.264, -.045, .090), spokes=4, bore=.016), machine.gear("cq", 14, e, m.STEEL, (.264, -.045, .090), spokes=4, bore=.016)]
    glow = hid(g.ring("cgl", .20, .008, e, m.GLOW, (0, -.045, .16)))
    twin = hid(g.ring("twin", .20, .010, st.e, m.GLOW, (.16, .38, .07)))
    spark = hid(g.ball("spark", .032, kit.RIG, m.GLOW))
    flag = hid(g.empty("flag", e)); flag.location = (W / 2 + .07, 0, H - .42); g.lathe("fl", [(.012, 0), (.012, .34), (1e-4, .345)], flag, [m.GOLD], n=12); g.box("fc", .22, .010, .13, flag, m.RED, (.115, 0, .20), .004)

    # ---- the keys: each blade has four bytes, and two blades that fit leave no gap
    keys = hid(g.empty("keys", kit.RIG)); keys.rotation_mode = "QUATERNION"; kit.name("keys", keys)
    def key(bite, mt, up, word, ink):
        o = g.empty("key", keys); s = 1 if up else -1; L = .115
        g.box("kb", 4 * L, .115, .035, o, mt, (0, -s * (.0575 + .07), 0), .008); g.text(word, .085, o, ink, (0, -s * .130, .037), (0, 0, 0), depth=.002)      # whose board the key is cut from
        for i, q in enumerate(bite): g.box("kt", L - .004, q + .075, .035, o, mt, ((i - 1.5) * L, s * (q + .075) / 2 - s * .075, 0), .005)
        x = (-1 if up else 1) * (2 * L + .10); r = g.ring("kr", .085, .022, o, mt, (x, -s * .127, .017)); g.box("kn", .10, .05, .035, o, mt, (x * .78, -s * .1275, 0), .006); return o
    other = [.14 - q for q in BITE]
    kA, kB, kC = key(BITE, m.GOLD, True, "SERVER", m.INK), key(other, machine.BLUED, False, "PHONE", m.LABEL), key(WRONG, m.GOLD, True, "SERVER", m.INK)
    glint_ok, glint_no = [hid(g.ring("gl", .30, .012, keys, mt, (0, 0, .02))) for mt in (green, m.GLOWR)]

    # ---- 244 cubes against 58: one cube is one byte
    walls = []; ratio = [int(kit.facts.F[f].value) for f in ("F89.before", "F89.after")]
    for n in ratio:
        root = hid(g.empty("wall", kit.RIG)); verts, faces = [], []; a = .019
        for i in range(n):
            c = V(((i % 14 - 6.5) * .0235, 0, (i // 14 + .5) * .0235)); b0 = len(verts)
            verts += [c + V((x, y, z)) * a / 2 for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]; faces += [tuple(b0 + q for q in f) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
        me = g.D.meshes.new("bytes"); me.from_pydata(verts, [], faces); g.obj("bytes", me, root, [m.LABEL]); walls.append(root)
    under = lambda a, half, dx=0.0: lambda t: (V(a.e.location) - V((0, 0, half * a.e.scale.z)), (dx, -.50)) if state.wanted(a.e) and a.e.scale.z > .2 else None      # the sign hangs under a push
    beside = lambda t: (V(frame.e.location) + V((.30 * frame.e.scale.x, 0, .2)), (1.7, .3)) if state.wanted(frame.e) else None
    signs = machine.Signs(kit, at={"frame": lambda t: beside(t) if t < 10 else under(frame, .39)(t), "chip": under(chip, .14)},
                          also=[("frame", 21.8, 24.9), ("chip", 22.1, 24.9), ("post0", 28.4), ("post1", 28.4), ("seed", 39.0, 40.2), ("tape", 40.3, 41.2), ("hub", 41.25, 42.4)])


def M_hub(): p = machine.M["hub"]; return st.at(p[0], p[1], .42)


def wheel_keys():
    S = machine.STOP; d, sh, se, pu, hu = (S[n] for n in ("door", "shelf", "seed", "punch", "hub"))
    return [(1.6, d + TAU), (2.5, d), (2.7, d), (3.0, se), (3.1, se), (3.35, pu), (3.45, pu), (3.65, hu), (3.8, hu), (10.9, hu - 2 * TAU), (11.4, hu - 2 * TAU), (16.4, hu - 4 * TAU), (17.0, hu - 4 * TAU), (19.2, hu - 5 * TAU), (19.5, hu - 5 * TAU), (25.1, hu - 7 * TAU),
            (28.75, hu - 7 * TAU), (34.4, hu - 9 * TAU), (37.4, d - 11 * TAU), (38.05, d - 11 * TAU), (38.6, sh - 11 * TAU), (38.75, sh - 11 * TAU), (39.2, se - 11 * TAU), (39.75, se - 11 * TAU), (40.4, pu - 11 * TAU), (40.75, pu - 11 * TAU), (41.2, hu - 11 * TAU), (41.45, hu - 11 * TAU), (41.95, d - 12 * TAU), (42.3, d - 12 * TAU), (47.5, d - 14 * TAU)]


def arc(a, b, u, h=.16): return a.lerp(b, u) + V((0, 0, h * 4 * u * (1 - u)))
def keyed(K, t): return float(cam.path([a for a, _ in K], [[b] for _, b in K], t)[0])
def bent(t, f=14, d=5): return math.exp(-t * d) * math.cos(t * f) if t >= 0 else 0.0


# ---------------------------------------------------------------- the glass phone
def in_case(p):
    """A point of the glass case in rig units."""
    return V(SPOT) + kit.Euler((0, 0, YAW)).to_matrix() @ V(p)


def board(t):
    """The cards on the board that the phone keeps. It changes when a push lands, or when the kernel inside plays."""
    n = iter(slots); K = 1.36
    def lay(c, x, y, s, i, turn=0.0, lift=0.0, flip=0.0):
        o = next(n); o.data = small(c); o.location = (x * K, y * K, .012 + i * .004 + lift); o.rotation_euler = (0, flip, turn); o.scale = (s * K,) * 3; kit.vis(o, True)
    first = kit.seg(t, 7.1, 7.15); played = kit.seg(t, 12.75, 13.45); second = kit.seg(t, 20.55, 20.6)
    table = (["AS", "6C"] if first else []) + (["AH"] if played > 0 else []) + (["AD"] if second else [])
    was = 2; now = kit.sm(played) if second == 0 else 1.0; cnt = 2 + now + second
    for i, c in enumerate(table):
        x, y = (i - (cnt - 1) / 2) * .15, .02
        if c == "AH" and played < 1:            # a back leaves the row of the other player, turns over and lands on the table
            u = kit.sm(played); x, y = kit.lerp(.16, x, u), kit.lerp(.23, y, u); lay("AH" if u > .5 else None, x, y, kit.lerp(.45, .78, u), 4, 0, .16 * math.sin(math.pi * u), math.pi * (1 - u) if u > .5 else math.pi * u * 0 + (-math.pi * u)); continue
        lay(c, x, y, .78, i)
    own = ["TS", "8H", "KD", "JS", "QH"] if first else ["6C", "TS", "8H", "KD", "JS", "QH"]
    for i, c in enumerate(own): lay(c, (i - (len(own) - 1) / 2) * .082, -.20, .62, i)
    back = 5 - (played > 0) - int(second)
    for i in range(back): lay(None, (i - (back - 1) / 2) * .07, .23, .45, i)


def glass(t):
    """The phone of player B walks in, turns once, and its body is glass now. Later it goes back in the same way, out of sight."""
    on = 2.45 < t < 26.6
    phones[0].put().show()
    if t < 1.6 or t >= 26.6: phones[1].put().show(); return False
    u = kit.smer(kit.seg(t, 1.6, 3.3)); p = phones[1].loc.lerp(V(SPOT), u) + V((0, 0, .22 * kit.bump(u))) + V((2.4, .5, 0)) * kit.inc(kit.seg(t, 20.75, 21.5)); turn = kit.lerp(phones[1].rot.z, YAW, u) + TAU * u
    if t < 2.45: s = kit.lerp(1, 1.22, u); phones[1].put(p, (phones[1].rot.x * (1 - u), 0, turn), s).show(); return False
    hit = bent(t - 4.98, 20, 6) * .05 + bent(t - 20.22, 20, 6) * .05; d = kit.lerp(.24, 1, kit.outb(kit.seg(t, 2.45, 3.4)))
    case.put(p, (-.10 * bent(t - 4.98, 13, 4.5) * (t > 4.98) - .10 * bent(t - 20.22, 13, 4.5) * (t > 20.22), 0, turn), (1 + hit, d * (1 + hit), 1 - hit))
    board(t); a = .25 * t; gl = 0.0
    for x in (11.0, 12.75):         # the kernel in the phone works in the same way as the one in the server
        a += 1.9 * kit.smer(kit.seg(t, x, x + .9)); y = t - x
        if 0 <= y < .9: gl = y / .9; kit.vis(glow, True); q = 1 + .18 * math.sin(math.pi * gl); glow.scale = (q, q, q); glow.location = (0, -.045, .15 + .42 * gl)
    seed.e.location.z += .03 * kit.bump(kit.seg(t, 12.7, 13.1)); gears[0].rotation_euler = (0, 0, a); gears[1].rotation_euler = (0, 0, machine.meshed(math.pi, a, 30, 14)); gears[2].rotation_euler = (0, 0, machine.meshed(0, a, 30, 14))
    f = kit.outb(kit.seg(t, 19.0, 19.25)) * (1 - kit.sm(kit.seg(t, 20.5, 20.8))); kit.grow(flag, f); flag.rotation_euler = (0, .12 * math.sin(t * 16) * f, 0)
    return True


def same(t):
    """The gold doll of the server and the one in the phone hop, turn and ring at the same time: they are the same kernel."""
    for x in (8.15, 8.95):
        y = (t - x) / .75
        if not 0 <= y < 1: continue
        up, q = .09 * math.sin(math.pi * min(1, y * 1.5)), 1 + .9 * kit.outc(y); sd = P("seed")
        seed.e.location.z += up; sd.e.location.z += up
        for o, z in ((glow, .15), (twin, .07)): kit.vis(o, True); o.scale = (q, q, max(.1, 1 - y)); o.location.z = z


def pushes(t):
    """What flies from the hub to the phone: the whole board, then a chip, then a chip that does not fit and a whole board again."""
    hub = M_hub(); front = in_case((0, -DEEP / 2 - .05, 1.02)); inside = in_case((0, .10, 1.02)); park = V((1.34, -1.10, .66))
    # The old way. It is large, it hangs low, and the phone shakes when it lands.
    for a, b, c in ((3.7, 5.0, 6.7), (19.35, 20.2, 20.3)):
        if not a <= t < c + .45: continue
        u = kit.seg(t, a, b); v = u * u * (3 - 2 * u) if c < 10 else kit.sm(u); p = arc(hub, front, v, .42 if c < 10 else -.40) if t < b else front.lerp(inside, kit.sm(kit.seg(t, c, c + .4)))
        s = kit.lerp(.25, 1.0, kit.outc(kit.seg(t, a, a + .5))) * kit.lerp(1, 1.36, kit.sm(kit.seg(t, b - .5, b))); sway = .22 * math.sin(t * 5) * kit.bump(u)
        (frame if c < 10 else frame2).put(p, (math.pi / 2 - .06 - .25 * kit.bump(u), sway, YAW * v), s)
    if 2.4 < t < 3.85: ride(ridecard, t, 2.45, 3.7)
    if 11.35 <= t < 17.4:           # the chip stops beside the glass, and the move in it runs to the kernel
        u = kit.sm(kit.seg(t, 11.4, 12.4)); s = kit.lerp(.3, 1.0, kit.sm(kit.seg(t, 11.4, 11.8))) * (1 + .12 * kit.bump(kit.seg(t, 12.3, 12.7))); out = 1 - kit.sm(kit.seg(t, 16.9, 17.3)); kit.face(chip, arc(hub, park, u, -.16), (0, 0, .25 * kit.bump(u)), s * out)
        x = kit.seg(t, 12.4, 12.8)
        if 0 < x < 1: kit.vis(spark, True); spark.location = arc(park + V((.1, 0, 0)), in_case((0, -.20, .42)), kit.sm(x), .05); q = .6 + .5 * kit.bump(x); spark.scale = (q, q, q)
    if 17.5 <= t < 20.4:
        u = kit.sm(kit.seg(t, 17.5, 18.35)); kit.face(chip2, arc(hub, park, u, -.16), (0, 0, .25 * kit.bump(u)), kit.lerp(.3, 1.0, kit.sm(kit.seg(t, 17.5, 17.9))) * (1 - kit.sm(kit.seg(t, 20.0, 20.35))))


def ride(card, t, a, b, s=.34):
    """A card stands on the carriage."""
    q = kit.outb(kit.seg(t, a, a + .2)) * (1 - kit.sm(kit.seg(t, b - .1, b + .1))); kit.face(card, P("loop").seat(z=.25), s=s * q)


def check(t):
    """The key of the chip and the key that the phone cuts from its own board."""
    for t0, meet, end, mine, ok in ((13.0, 14.6, 17.1, kA, True), (17.9, 18.8, 19.35, kC, False)):
        if not t0 <= t < end + .4: continue
        near = t0 < 15; away = 1 - kit.sm(kit.seg(t, end, end + .35)); root = V((3.72, -1.10, .98)); size = 1.75
        kit.face(keys, root, (0, 0, 0), size * max(away, 2.1e-3)); a, b = kit.smer(kit.seg(t, t0 + .1, t0 + .75 if near else t0 + .5)), kit.smer(kit.seg(t, t0 + .5, t0 + 1.15) if near else kit.seg(t, t0 + .2, t0 + .6))
        u = kit.seg(t, meet - (.35 if near else .22), meet); v = u ** 3; gap = kit.lerp(.26, 0, v) if ok else kit.lerp(.26, .082, v)
        if not ok and t > meet: gap += .05 * bent(t - meet, 30, 7) * -1 + .03 * kit.sm(kit.seg(t, meet, meet + .3))
        shake = .018 * math.sin(t * 70) * bent(t - meet, 0, 4) if not ok and t > meet else 0
        mine.location = (kit.lerp(-2.0 if near else 1.6, 0, a) + shake, -gap / 2 - .0715 - (1 - a) * .2, .0); kB.location = (kit.lerp(-.9 if near else 1.4, 0, b) - shake, gap / 2 + .0715 + (1 - b) * .25, 0)
        for o, x in ((mine, a), (kB, b)): kit.grow(o, kit.outb(min(1, x * 2.5)) if x > 0 else 0)
        for o in (kA, kC):
            if o is not mine: kit.vis(o, False)
        y = t - meet; g = glint_ok if ok else glint_no
        for y in (t - meet, t - 16.45 if near else -1):
            if 0 <= y < .9: kit.vis(g, True); q = .5 + 1.1 * kit.outc(y / .9); q *= .62; g.scale = (q * 1.35, q * .95, max(.05, 1 - y / .9))
        return
    for o in (kA, kB, kC): kit.vis(o, False)


def compare(t):
    """The two pushes side by side, each with one cube a byte."""
    if not 20.95 < t < 25.9: return
    i, o = kit.smer(kit.seg(t, 21.0, 21.9)), kit.sm(kit.seg(t, 24.5, 25.05)); s = kit.outb(kit.seg(t, 21.0, 21.6)) * (1 - o); dz = V((0, 0, -.1 * o))
    a, b = V((-.14, -1.25, 1.10)), V((.47, -1.25, .905)); kit.face(frame, in_case((0, -.4, 1.0)).lerp(a, i) + dz, s=.80 * s); kit.face(chip, in_case((-.4, -.4, .6)).lerp(b, i) + dz, s=.80 * s)
    for w, x, d in ((walls[0], -.60, 21.7), (walls[1], .87, 22.1)):
        g = kit.outc(kit.seg(t, d, d + .9)) * (1 - o); w.location = V((x, -1.25, .80)) + dz; w.rotation_euler = (0, 0, .25 if x < 0 else -.25); w.scale = (1.0, 1.0, max(g, 1e-3)); kit.vis(w, g > .01)


# ---------------------------------------------------------------- the stage
def threads(t):
    """Two posts rise. The loop wheel settles on CPU 0 and a pin locks it. One worker leaves, the other threads go to CPU 1."""
    w1, w2, fl, ch = P("worker1"), P("worker2"), P("flusher"), P("checkpointer"); slot = [tuple(P("post1").slot(i))[:2] for i in range(3)]; high = .046
    def up(a, t0, i): a.e.location.z += high * kit.sm(kit.seg(t, t0 - .35, t0 - .1))
    machine.hop(w1, t, [(25.15, *H1), (25.65, .22, .06), (27.0, .22, .06), (27.7, *slot[0])]); up(w1, 27.7, 0)
    machine.hop(fl, t, [(25.1, *HF), (25.65, .22, .80), (27.2, .22, .80), (28.0, .44, .70), (28.4, *slot[2])]); up(fl, 28.4, 2)
    machine.hop(ch, t, [(27.1, *HC), (27.9, .12, .80), (28.6, .42, .74), (28.9, .60, .58)]); up(ch, 28.9, 1)
    if t < 28.9:        # worker 2 bows to the others, then jumps off the plate
        machine.hop(w2, t, [(25.1, *H2), (25.6, .42, -.04), (27.15, .42, -.04), (28.3, 1.04, -.02)]); bow = kit.span(t, 26.5, 27.1, .22, .2); w2.e.rotation_euler.x = .75 * bow; w2.e.rotation_euler.z = kit.lerp(0, -.5, bow)
        y = kit.seg(t, 28.3, 28.85)
        if y > 0: w2.e.location += V((.30 * y, -.02, .35 * y - 1.7 * y * y)); kit.grow(w2, 1 - .5 * y)
        if y >= 1: kit.vis(w2, False)
    else: kit.vis(w2, False)
    x0, x1 = kit.outb(kit.seg(t, 25.38, 25.68)), kit.outb(kit.seg(t, 25.78, 26.08)); p0, p1 = P("post0").up(min(x0, 1.04)), P("post1").up(min(x1, 1.04))
    loop = P("loop"); lift = kit.smer(kit.seg(t, 25.05, 25.4)) - kit.smer(kit.seg(t, 28.05, 28.55)); bob = .012 * math.sin(t * 4) * lift; loop.wheel.parent.location.z += .62 * lift + bob; loop.wheel.parent.rotation_euler = (.06 * math.sin(t * 3.1) * lift, .06 * math.cos(t * 2.6) * lift, 0)
    kit.vis(loop.arbor, t < 25.3); p0.lock(kit.inc(kit.seg(t, 28.35, 28.6)) if t > 28.3 else 0)


H1, H2, HF, HC = (.45, .08), (.68, .20), (.62, .52), (-.12, .70)
RECORDS = ((35.3, 35.6), (36.0, 36.3), (36.7, 37.0))


def journal(t):
    """The punch and the paper. Each stroke moves the tape by one record."""
    hits = [3.4] + [b - .1 for _, b in RECORDS] + [40.6]; n = 240 + sum(kit.sm(kit.seg(t, h + .12, h + .38)) for h in hits); x = max([kit.inc(kit.seg(t, h - .16, h)) * (1 - kit.sm(kit.seg(t, h + .05, h + .22))) for h in hits])
    P("punch").hit(x); P("tape").run(n, kit.lerp(P("tape").SHORT, .62, kit.span(t, 20.8, 25.8, 1.1, 1.1))); c = P("collar")         # the tape goes in for the two pushes
    if t > 34.3:
        c.fit(kit.inc(kit.seg(t, 34.5, 35.0)) + .05 * bent(t - 35.0, 22, 9) * -(t > 35)); kit.vis(c, True)
        for h in [35.0] + hits[1:]:
            y = t - h
            if 0 <= y < .5: kit.vis(c.glow, True); q = 1 + .5 * y / .5; c.glow.scale = (q, q, max(.1, 1 - 2 * y))
    else: kit.vis(c, False)


def one_move(t):
    """The hero move: one turn of the wheel."""
    if not 37.4 < t < 43.0: return
    seat = P("loop").seat(z=.25); out, door = st.at(-.80, -.83, .34), st.at(-.64, -.60, .22); far = kit.port("phoneA"); p, s, spin = seat, .34, 0.0
    if t < 37.9: u = kit.outc(kit.seg(t, 37.45, 37.9)); p = arc(far, out, u, .4)
    elif t < 38.1: p = out.lerp(door, kit.seg(t, 37.9, 38.1)).lerp(seat, kit.sm(kit.seg(t, 37.9, 38.1)))
    elif t > 41.95: u = kit.seg(t, 41.95, 42.55); p = seat.lerp(far, kit.inc(u)) + V((0, 0, .35 * kit.bump(u)))
    sp = kit.seg(t, 39.2, 39.75); p = p + V((0, .06, .14)) * kit.bump(sp); spin = TAU * kit.smer(sp); dip = kit.bump(kit.seg(t, 40.45, 40.75)); s *= 1 - .08 * dip
    if t < 42.6: kit.face(hero, p, (0, spin, 0), s)
    kit.studs(t)
    if 38.5 < t < 39.1: sh = P("shelf"); kit.vis(sh.glow, True); q = 1 + .12 * kit.bump(kit.seg(t, 38.5, 39.1)); sh.glow.scale = (q, q, 1)
    P("shelf").cards(3 if t > 39.5 else 2)
    hub = M_hub()
    for i, (c, ph) in enumerate(((chip3, "phoneB"), (chip4, "phoneA"))):
        if 41.2 < t < 42.3: u = kit.seg(t, 41.4, 42.3); kit.face(c, arc(hub, kit.port(ph), kit.inc(u) * .9 + .1 * u, .5), (0, 0, 0), .42 * kit.outb(kit.seg(t, 41.2, 41.45)))


def pose(t):
    op = kit.smer(kit.seg(t, 1.6, 2.9)) * (1 - kit.smer(kit.seg(t, 46.6, 48.1))); sq = 1 - (.05 * bent(t - 48.1, 18, 6.5) if t > 48.1 else 0)
    kit.stage(t, open=op, sq=sq); close = kit.sm(kit.seg(t, 2.5, 3.4)) * (1 - kit.sm(kit.seg(t, 46, 48))); kit.look(*kit.keyed(t, KEYS), None, kit.lerp(1, .5, close) + 1.1 * kit.span(t, 21.2, 25.8, .9, .9)); glass(t)
    if op > .02:
        st.place(min(1, op * 1.5)); st.dress(12, skip=("post0", "post1", "collar") if t < 25.3 else ()); kit.machine("loop").turn(keyed(WK, t)); P("tape").run(240, P("tape").SHORT); threads(t) if t < 30 else settled(t); journal(t)
        P("drum").spin(.2 * t)
        for x in (3.72, 11.3, 17.2, 19.35, 41.3):
            if 0 <= t - x < 1.6: P("hub").ring(t - x)
        P("door").open(kit.span(t, 37.6, 38.2, .2, .2) + kit.span(t, 41.8, 42.6, .15, .3))
    same(t); pushes(t) if t < 20.9 else compare(t); check(t); one_move(t); signs.pose(t) if op > .02 else None


def settled(t):
    P("post0").up(1).lock(1); P("post1").up(1); kit.vis(P("loop").arbor, False); s = [P("post1").slot(i) for i in (0, 2)]
    P("worker1").put(s[0]); P("flusher").put(s[1]); P("checkpointer").put((.60, .58, machine.TOP + .046))
