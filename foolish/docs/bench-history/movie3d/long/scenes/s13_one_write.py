"""S13, M9: a single write, and faster pushes.

1.5 to 12   At the stack. The hero card presses the stamp (one write). Then two slips, "seat change" and "rated game end", still go to
            the vault wheel (the transaction).
12 to 22    The turnstile sinks and IoT Core rises. Three rails of gold run from the doll to IoT Core: lane A, lane B, the spectators.
            The answer leaves first. Then five chips leave together, two on lane A, two on lane B, one on the spectators' lane.
22 to 30    The hero move: one red trip to the stamp, the answer, five amber chips.
30 to 38    A strip of 19 tiles on the floor: 14 amber for the way in to Lambda, 5 gold for the program.
38 to 46    Rest, the build card, and the border to S14 (kit.handover(9) at the end).

The program (the doll) is whole only during a call (CALLS). Between calls the gold wire figure stands in its place."""
import math

from scenes.s09_bytes_and_c import Shade

ID = "S13"
WAIVE = [("G4", "phoneB", 38.0, 43.5, "phone B is part of the rest state of build 9; the card and the caption of the border pass over a corner of it")]
FREE = (6, 7, 8)                                            # the older used dolls would stand behind the numbers; they go while the camera is close to the stack
CALLS = [(-2.0, 12.0), (15.6, 18.0), (21.6, 29.0), (38.0, 300.0)]      # (start, end) of each call; the doll is whole from start to end
H = (-4, 13, 7.8, (.1, .3, 1.2), 33)                        # the handover
# The camera: from above at the stack, so that the front "/realtime/v1" does not cover the stamp and the turnstile is out of the picture; then wide, so that both phones and the numbers have room.
KEYS = [(0, *H), (1.5, *H), (3.4, 14, 52, 5.2, (2.82, 1.3, 1.1), 36), (11.4, 10, 52, 5.2, (2.82, 1.3, 1.1), 36), (13.6, -5, 36, 10.4, (.1, -.6, .6), 30), (21.4, -3, 36, 10.3, (.1, -.6, .6), 30),
        (23.0, -1, 38, 12.0, (1.15, -.1, .35), 30), (29.6, 0, 38, 11.9, (1.15, -.1, .35), 30), (31.4, -30, 40, 8.3, (-1.27, -3.33, .1), 36), (37.4, -30, 40, 8.3, (-1.27, -3.33, .1), 36),
        (39.0, 10, 32, 10.5, (2.4, .2, .6), 30), (42.0, 10, 32, 10.5, (2.4, .2, .6), 30), (46.0, *H)]
LANES = ("A", "B", "S")
# (lane, destination, delay) of the five chips: view A, cast A, view B, cast B, the spectators
CHIPS = [("A", "A", .00), ("A", "A", .14), ("B", "B", .02), ("B", "B", .16), ("S", "S", .04)]
HOP_CHIPS = {1: 0, 2: 1, 3: 2, 4: 3, 5: 4}                  # hop n of story.py -> index in CHIPS
LEG, GAP, DWELL = .8, .05, .8                               # seconds on the rail, wait at IoT Core, on the thread to the phone
GONE = 29.6                                                 # rails, threads and spectators leave
TILE = .215                                                 # pitch of the strip, in rig units
STRIP = ((.35, -3.52), (-3.6, -3.14))                       # the strip runs from here to there; tile 0 stands at the ring
SLOW = 10.0                                                 # IoT Core turns once for each chip that reaches it


def build(k):
    global kit, shade, prog, outline, gw, iot, stamp, wheel, dyn, hero, slips, tiles, dials, names
    global rails, lane_actor, rail_paths, rail_curves, threads, chips, pawns, pawn_path, flights, hop_trip, strip
    kit = k
    from kit import cloud, paths, mats
    M = mats
    prog = cloud.Program(kit.doll(9))
    gw, iot, stamp, wheel, dyn = (kit.cloud(n) for n in ("gateway", "iot", "stamp", "wheel", "dynamodb"))
    kit.cloud("url"); outline = kit.cloud("outline"); iot.lsize = .28
    names = [o for f in kit.cloud("boards").flats.values() for o in f.children if o.name.startswith("ad") or o.type == "FONT"]          # the old addresses on the fronts: S12 named them
    hero = kit.hero(); shade = [Shade(kit), Shade(kit, .7, "NUM1")]

    # --- the two cases that still need the transaction, each a slip with its words
    slips = []
    for w in ("seat change", "rated game end"):
        a = kit.actor("slip " + w); a.e.rotation_mode = "QUATERNION"; slips.append(a); n = .22 + .085 * len(w)
        kit.box("sb", n, .30, .02, a.e, M.CREAM, (0, 0, 0), .008); kit.box("sg", n + .05, .35, .014, a.e, M.GOLD, (0, 0, -.004), .008)
        kit.text(w, .19, a.e, M.INK, (0, -.005, .022), (0, 0, 0), depth=.003)

    # --- the flights of the first section (threads of their own; no counted trip)
    dp, wp, sp = kit.port("doll"), kit.port("wheel"), kit.port("stamp"); wf = wp + kit.Vector((-.60, -.35, 0))          # a slip stops beside the wheel, clear of its sign
    leg = lambda a, b, t0, t1, c="gold": kit.trip(a, b, back=False, color=c, t0=t0, t1=t1, lift=.3)
    flights = dict(
        hero=[leg(dp, sp, 4.0, 4.8), leg(sp, dp, 5.5, 6.3)],
        slips=[[leg(dp, wf, t0, t0 + .8), leg(wf, dp, t0 + 1.5, t0 + 2.2)] for t0 in (7.2, 9.5)])

    # --- the rails: three arcs from the doll to IoT Core, and the five chips
    ip = kit.port("iot")
    ends = {"A": ((.78, -.62, 1.62), (2.28, -1.12, 1.50), 1.9), "B": ((.84, -.36, 1.22), (2.20, -1.18, 1.22), 1.0), "S": ((.80, -.10, .86), (2.26, -1.02, .92), .25)}
    rails = kit.actor("rails", (0, 0, 0), centre=(1.5, -.65, 1.3))
    rail_paths, rail_curves, lane_actor = {}, {}, {}
    rm = M.mat("rail wire", (1, .66, .26), 1, .12, emit=(1, .5, .1), es=.5)
    for ln, (a, b, lift) in ends.items():
        p = rail_paths[ln] = paths.Path(kit.Vector(a), kit.Vector(b), lift=lift); top = p.at(.5)
        lane_actor[ln] = kit.actor("lane_" + ln.lower(), (0, 0, 0), parent=rails.e, centre=tuple(top), lsize=.30, tilt=.3, plate_at=(top.x + (.0 if ln != "S" else .3), top.y - .12, top.z + (.3 if ln != "S" else -.28)))
        rail_curves[ln] = tube(p, rails.e, rm, .035)
    kit.actor("pawns", (2.6, -2.95, 0), lsize=.28, tilt=.3, plate_at=(0, -.36, .02))
    # the threads of the two phones to IoT Core: the connection that stays open
    threads = {w: kit.trip("phone" + w, "iot", back=False, color="blue", t0=13.4 + .3 * (w == "B"), t1=14.5 + .3 * (w == "B")) for w in "AB"}
    pawns = []
    pm = M.mat("pawn", (.95, .88, .70), 0, .45, .2)
    for i, (x, y) in enumerate(((2.35, -2.95), (2.85, -2.95), (2.6, -2.6))):
        e = kit.hidden(kit.empty("pawn", kit.RIG)); e.location = (x, y, 0)
        kit.lathe("pw", [(1e-4, 0), (.11, 0), (.13, .03), (.08, .13), (.055, .30), (.10, .36), (.10, .46), (.055, .55), (1e-4, .56)], e, [pm], n=32); pawns.append(e)
    pawn_path = paths.Path(ip, kit.Vector((2.6, -2.6, .62)), lift=.3)
    cm = M.mat("chip", (.9, .5, .1), 0, .3, emit=(1, .45, .04), es=3)
    chips = []
    for i in range(10):          # five for the demonstration, five for the hero move
        e = kit.hidden(kit.empty("chip", kit.RIG))
        kit.lathe("chip", [(1e-4, -.022), (.085, -.022), (.10, -.010), (.10, .010), (.085, .022), (1e-4, .022)], e, [cm], n=28); kit.ring("chiprim", .10, .008, e, M.GOLD, n=28)
        e.rotation_mode = "QUATERNION"; chips.append(e)
    # the counted hops: the red trip to the stamp, five amber trips on the rails, and the answers (demo)
    hop_trip = {}
    h = kit.s.hops
    hop_trip[0] = paths.Trip(dp, sp, back=True, color="red", t0=h[0].t0, t1=h[0].t1, hop=h[0])
    for x in h[1:]:
        ln = CHIPS[HOP_CHIPS[x.n]][0]; a, b, lift = ends[ln]
        hop_trip[x.n] = paths.Trip(kit.Vector(a), kit.Vector(b), back=True, color="amber", lift=lift, t0=x.t0, t1=x.t1, hop=x)
    answers = kit.trips(kit.s.demo)
    flights["answer1"], flights["answer2"] = [answers[0]], [answers[1]]

    # --- the strip of 19 tiles
    tiles = kit.actor("tiles", (0, 0, 0), centre=(-1.3, -3.3, .02))
    strip = []; dials = []
    ux, uy = STRIP[1][0] - STRIP[0][0], STRIP[1][1] - STRIP[0][1]; ln_ = math.hypot(ux, uy); ux, uy = ux / ln_, uy / ln_
    for j in range(19):
        s = (j - 2) * TILE
        e = kit.empty("tile", tiles.e); e.location = (STRIP[0][0] + ux * s - .0, STRIP[0][1] + uy * s, 0); e.rotation_euler = (0, 0, math.atan2(uy, ux))
        gold = j < 5
        m = M.mat(f"tile{j}", (.05, .03, .01), 0, .3, emit=(1, .78, .25) if gold else (1, .42, .04), es=0)
        kit.box("tr", .205, .165, .014, e, M.GOLD, (0, 0, 0), .004); kit.box("tt", .17, .13, .03, e, m, (0, 0, .014), .008)
        strip.append(e); dials.append(M.dial(m))
    a_mid = strip[11].location; g_mid = strip[2].location
    kit.actor("way_in", (a_mid.x, a_mid.y, 0), centre=(0, 0, 0), lsize=.21, tilt=.3, plate_at=(0, -.80, .05))
    kit.actor("program", (g_mid.x, g_mid.y, 0), centre=(0, 0, 0), lsize=.21, tilt=.3, plate_at=(0, -.80, .05))


def tube(path, parent, m, width):
    """A static wire along a Path; its bevel_factor_end draws it."""
    import bpy
    from kit import state
    from kit.mesh import link
    c = bpy.data.curves.new("rail", "CURVE"); c.dimensions = "3D"; c.bevel_depth = width; c.bevel_resolution = 2
    s = c.splines.new("POLY"); n = 40; s.points.add(n)
    for j, p in enumerate(s.points): p.co = (*path.at(j / n), 1)
    c.materials.append(m)
    return link(bpy.data.objects.new("rail", c), parent)


# ---------------------------------------------------------------- helpers
def fly(card, legs, t, w0, w1, home=None, s=1.0, spin=1.0, off=(0, 0, 0)):
    """The card on the legs of one list of trips. It is in sight from w0 to w1: before the first leg it waits at home, between legs at the last end."""
    for tr in legs: tr.draw(t, tr.t1 + .4)
    if not (w0 <= t < w1): return None
    now = next((x for x in legs if x.on(t)), None)
    if now: kit.face(card, now.at(t) + kit.Vector(off), (0, math.tau * spin * kit.sm(kit.seg(t, now.t0, now.t1)), .12 * math.sin(t * 2)), s)
    else:
        last = max((x for x in legs if t >= x.t1), key=lambda x: x.t1, default=None)
        p = last.at(last.t1) if last else kit.Vector(home if home is not None else legs[0].at(legs[0].t0))
        kit.face(card, p + kit.Vector(off) + kit.Vector((0, 0, .02 * math.sin(t * 2.4))), (0, 0, .12 * math.sin(t * 2)), s)
    return now


def chip_at(i, ln, dest, t0, t):
    """One chip from time t0: along its rail to IoT Core, a short wait, then along the thread to its phone. Returns (place, scale) or None."""
    seg, sm = kit.seg, kit.sm
    if not (t0 <= t < t0 + LEG + GAP + DWELL + .12): return None
    if t < t0 + LEG + GAP:
        p = rail_paths[ln].at(sm(seg(t, t0, t0 + LEG))); s = kit.outb(seg(t, t0, t0 + .12))
    else:
        u = sm(seg(t, t0 + LEG + GAP, t0 + LEG + GAP + DWELL))
        p = pawn_path.at(u) if dest == "S" else threads[dest].path.at(1 - u)
        s = 1 - kit.inc(seg(t, t0 + LEG + GAP + DWELL - .08, t0 + LEG + GAP + DWELL + .12))
    return p, s


def arrives(t0): return t0 + LEG + GAP + DWELL          # when a chip with this start reaches its phone
def at_iot(t0): return t0 + LEG                        # when it reaches IoT Core


def sched():
    """(first chip index, start time) of each chip of the demonstration and of the hero move."""
    demo = [(i, 17.0 + c[2]) for i, c in enumerate(CHIPS)]
    real = [(5 + HOP_CHIPS[h.n], h.t0) for h in kit.s.hops[1:]]
    return demo, real


def bump(t, t0, k=3.0): return math.exp(-(t - t0) * k) if t >= t0 else 0.0


# ---------------------------------------------------------------- the scene
def pose(t):
    row, seg, sm, outb, inc, lerp = kit.s, kit.seg, kit.sm, kit.outb, kit.inc, kit.lerp
    V = kit.Vector; tau = math.tau
    from kit import cam, cloud
    kit.stage(t, past=FREE if t > 5 else True, **prog.at(t, CALLS))
    kit.dress(9, skip=["iot", "stamp"])
    v = kit.keyed(t, KEYS); kit.look(*v); [x.pose(t, v[4]) for x in shade]
    x = outb(seg(t, 42.6, 43.2))                                             # S14 starts with the addresses on the fronts
    for o in names: o.scale = (max(x, 1e-3),) * 3; kit.vis(o, x > .01)
    gw.rise(t, -9.0, 12.0)
    stamp.rise(t, 2.2)
    on_iot = iot.rise(t, 12.3)
    demo, real = sched()

    # --- the wheel and the stamp
    wheel.turn(sum(sm(seg(t, out.t1, back.t0)) for out, back in flights["slips"]))
    press = lambda a, hold: sm(seg(t, a - .22, a)) * (1 - sm(seg(t, a + hold, a + hold + .4)))
    stamp.press(max(press(row.marks["stamp_down"], .55), press(25.8, .45)))
    dyn.glow.default_value = 6 + 7 * max(bump(t, row.marks["stamp_down"]), bump(t, 25.8), *(bump(t, back.t0) * .5 for _, back in flights["slips"]))

    # --- the program, or its wire figure
    x = cloud.state_at(t, CALLS)[0]
    outline.put(show=x < .995)
    d = cam.ball(v[0], 0, 1); outline.look(math.atan2(d.x, -d.y))
    outline.lit.default_value = 1.3 + 3.2 * sm(seg(t, 33.0, 33.5)) * (1 - sm(seg(t, 35.0, 36.0)))

    # --- the first section: the card and the two slips at the stack
    fly(hero, flights["hero"], t, 4.0, 6.6, s=.55 * outb(seg(t, 4.0, 4.3)) * (1 - inc(seg(t, 6.3, 6.6))))
    for a, legs in zip(slips, flights["slips"]):
        t0, t1 = legs[0].t0, legs[1].t1; fly(a, legs, t, t0, t1 + .2, s=.85 * outb(seg(t, t0, t0 + .3)) * (1 - inc(seg(t, t1 - .1, t1 + .2))), spin=0, off=(0, -.15, .12))          # the slip is in front of its thread

    # --- the lanes
    lanes_on = 13.2 <= t < GONE + .6
    shrink = 1 - inc(seg(t, GONE, GONE + .6))
    rails.put(s=max(shrink, 3e-3), show=lanes_on)
    for a_ in lane_actor.values(): kit.vis(a_, lanes_on)
    for i, ln in enumerate(LANES): rail_curves[ln].data.bevel_factor_end = sm(seg(t, 13.6 + .3 * i, 14.5 + .3 * i))
    for i, e in enumerate(pawns):
        up = outb(seg(t, 13.8 + .15 * i, 14.5 + .15 * i)) * shrink
        kit.vis(e, lanes_on and up > .01)
        if up > .01: e.scale = (up,) * 3
    kit.obj("pawns").put(s=shrink, show=lanes_on)
    for tr in threads.values(): tr.draw(t, GONE)

    # --- the chips
    arrive = {"A": [], "B": [], "S": []}
    for slot, t0 in demo + real:
        ln, dest, _ = CHIPS[slot % 5]
        r = chip_at(slot, ln, dest, t0, t)
        if r: kit.face(chips[slot], r[0], s=max(r[1], 0) * 1.4)
        arrive[dest].append(arrives(t0))
    iot.spin.rotation_euler = (0, 0, sum(sm(seg(t, at_iot(t0), at_iot(t0) + .9)) for _, t0 in demo + real) * tau * .5)

    # --- the answer of the first demonstration, and the phones
    glow = lambda who, t_in: max([bump(t, a_) for a_ in arrive[who]] + [bump(t, t_in)])
    fly(hero, flights["answer1"], t, 15.6, 17.3, home=kit.port("doll"), s=.6 * (1 - .9 * inc(seg(t, 16.8, 17.2))))
    if 16.8 <= t < 38.0:                 # the hero move shows the same move again, slowed, so the ace stays on both screens
        kit.phone("A").show(own=[c for c in kit.props.HAND["A"] if c != "AH"], table=["AH"], glow=glow("A", 27.0 if t >= 27.0 else 16.8))
        kit.phone("B").show(table=["AH"] * (t >= arrives(17.02)), glow=glow("B", 0))

    # --- the hero move
    a, b = row.hero
    for n, tr in hop_trip.items():
        if n: tr.draw(t, GONE)
    fly(hero, [hop_trip[0]] + flights["answer2"], t, a, 27.45, home=(0, -1.05, 1.35), s=.48 * outb(seg(t, a, a + .5)) * (1 - .9 * inc(seg(t, 27.0, 27.4))))
    kit.studs(t)


    # --- phone B is not in the picture of the strip: it shrinks away and comes back
    away = sm(seg(t, 29.7, 30.3)) * (1 - sm(seg(t, 38.0, 38.7)))
    if away > 0: kit.phone("B").put(s=max(1 - away, 2e-3), show=away < .995)

    # --- the strip
    show = 30.2 <= t < 37.6
    kit.vis(tiles, show)
    if show:
        out = 1 - sm(seg(t, 36.9, 37.5))
        for j, e in enumerate(strip):
            k = 18 - j                               # the order of lighting: from the phone to the ring
            up = outb(seg(t, 30.3 + .02 * j, 30.9 + .02 * j)) * out
            kit.vis(e, up > 2e-3)
            if up > 2e-3: e.scale = (1, 1, max(up, 2e-3))
            dials[j].default_value = 5.5 * sm(seg(t, 31.2 + .12 * k, 31.4 + .12 * k))
    # the way in and the program are "named" by the actors of the same names; their plates come with the story
    for nm in ("way_in", "program"): kit.vis(kit.obj(nm).e, show)

