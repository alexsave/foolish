"""S15, M11: the journal. A move is one small record punched on a tape in memory; SQLite gets the moves later, in bundles.
The loop wheel carries the whole move by itself; the workers step back and sit down. 9.8 KB of sheets become 16 byte blocks.
Places are stage units unless a name says rig units: st.at() turns a stage point into rig units."""
import math

from mathutils import Vector

from kit import machine

ID = "S15"
DOLL, FACTS = (-4, 13, 7.8, (.1, .3, 1.2), 33), (0, 15, 3.1, (.05, -1.25, 1.0), 50)      # FACTS is the place in front of the doll where S15 and S16 compare sizes
# t, az, el, dist, target, focal
KEYS = [(0, *DOLL), (1.5, *DOLL), (3.2, *machine.VIEW), (4.0, *machine.VIEW), (6.0, 20, 40, 3.5, (.30, -.10, 1.13), 46), (9.6, 18, 40, 3.5, (.30, -.10, 1.13), 46), (11.4, *machine.VIEW), (13.6, *machine.VIEW),
        (15.2, 0, 38, 3.5, (-.04, -.08, 1.17), 46), (31.2, 5, 38, 3.5, (-.04, -.08, 1.17), 46), (33.0, *FACTS), (37.5, 3, *FACTS[1:]), (39.2, 16, 24, 5.2, (1.2, 0, 1.3), 38), (42.0, 16, 24, 5.2, (1.2, 0, 1.3), 38), (46.0, *DOLL)]
HOLES = (4.4, 5.6, 6.8, 8.0, 9.2)       # the cards of the first part pass the punch (story marks["holes"])
CUT = 11.3                              # the flusher cuts the tape
LAP = (19.4,)                           # more punches: the loop's own move
HERO_HITS = (28.0,)
EDGE, DRUM_FRONT = (.84, -.07), (-.27, .40)
SIT = {"worker1": (.70, .08), "worker2": (.86, .34)}


def build(k):
    global kit, P, st, loop, punch, tape, drum, hub, door, shelf, seed, w1, w2, fl, ck, cards, cut, hero, wal, blocks, signs, STOPS, TOP
    kit = k; P = kit.machine; st = P("stage"); st.make(11)
    TOP = machine.TOP
    loop, punch, tape, drum, hub, door, shelf, seed = (P(n) for n in ("loop", "punch", "tape", "drum", "hub", "door", "shelf", "seed"))
    w1, w2, fl, ck = (P(n) for n in ("worker1", "worker2", "flusher", "checkpointer"))
    cards = [kit.card(c) for c in ("9S", "JC", "7D", "QS", "TH")]
    hero = kit.hero()
    for n in ("A", "B"): kit.phone(n)

    # The cut length of tape: five records, as it lies on the tape.
    r = kit.rng("s15 cut"); M = kit.mats
    cut = kit.actor("cut", (0, 0, 0)); L = 5 * tape.PITCH
    kit.box("cut paper", L, .128, .003, cut.e, M.CREAM, (0, 0, -.0015), .0008)
    for i in range(5):
        for c in range(3):
            for j in range(4):
                if r.random() < .55: kit.box("cut hole", .010, .010, .0036, cut.e, M.INK, (L / 2 - (i + .5) * tape.PITCH + (c - 1) * tape.PITCH / 5 * 1.0, (j - 1.5) * .0215, -.0016), .001)

    # The old log: 36 sheets, .6 high. Its plate says 9.8 KB.
    wal = kit.actor("wal", (0, 0, 0), centre=(0, 0, .30))
    for i in range(36):
        g = kit.empty("sheet", wal.e); g.location = (.012 * math.sin(i * 2.3), .012 * math.cos(i * 3.1), i * .0165); g.rotation_euler = (0, 0, .05 * math.sin(i * 1.7))
        kit.box("sh", .30, .38, .0145, g, M.CREAM, (0, 0, 0), .002)
        for j in range(4): kit.box("sl", .20 - .03 * (j % 2), .012, .0006, g, M.BLUE, (-.01, .12 - j * .07, .0146), 0)
    # The new record: 16 blocks.
    blocks = kit.blocks("m11_journal", plates=False, color=M.LABEL); kit.name("blocks", blocks); kit.rest.ACTORS["blocks"] = blocks
    signs = machine.Signs(kit, at={"wal": (WAL_AT + Vector((.14, 0, .30)), (1.9, .75)), "blocks": (BLOCKS_AT, (0, -1.15)),
                              "flusher": lambda t: (tuple(fl.e.location + Vector((0, 0, .37 * fl.e.scale.z))), (-.2, 1.75)), "other_games": ((-.64, -.60, .20), (-1.6, -1.7))},
                          also=[("other_games", 3.4, 10.1), ("drum", 12.5), ("loop", 14.4), ("worker1", 14.8), ("seed", 25.9, 27.4), ("tape", 27.6, 29.1), ("hub", 29.3, 30.9)], until={"wal": 37.7, "blocks": 37.7, "shelf": 22.9})

    # The wheel: where the carriage stops, and when.
    S = machine.STOP; T = math.tau
    STOPS = [(14.6, S["door"], .8), (16.5, S["shelf"], .5), (17.9, S["seed"], .4), (19.4, S["punch"], .4), (20.9, S["hub"], .6), (22.4, S["door"] - T, 2.6),
             (26.4, S["seed"] - T, .4), (28.0, S["punch"] - T, .4), (29.6, S["hub"] - T, .5), (31.4, S["door"] - 2 * T, 9)]


def wheel(t):
    """The angle of the loop wheel: a slow crawl in the first part, then a stop at each station."""
    d = machine.STOP["door"]
    if t < STOPS[0][0]:
        u = kit.smer(kit.seg(t, 1.5, STOPS[0][0])); return d + 2.6 * (1 - u)
    for (t0, a0, h), (t1, a1, _) in zip(STOPS, STOPS[1:]):
        if t < t1: return kit.lerp(a0, a1, kit.smer(kit.seg(t, t0 + h, t1)))
    return STOPS[-1][1]


def pulse(t, t0, up=.12, hold=.05, down=.2):
    return kit.sm(kit.seg(t, t0 - up, t0)) * (1 - kit.sm(kit.seg(t, t0 + hold, t0 + hold + down)))


def hop(a, t, stops, **kw):
    return machine.hop(a, t, stops, **kw)


def cardpath(i, t, h):
    """A move of the first part: in at the door, to the punch, then out with the answer."""
    A = st.at(-.45, -.62, .45); B = st.at(.28, -.50, .66); C = st.at(1.35, -1.00, .85)
    u = kit.seg(t, h - 1.0, h - .2)
    if t < h + .25:
        x = kit.sm(u); p = A.lerp(B, x) + Vector((0, 0, .14 * math.sin(math.pi * x)))
        return p, .34 * kit.outb(kit.seg(t, h - 1.0, h - .75)), (0, 0, 0)
    v = kit.sm(kit.seg(t, h + .25, h + 1.05)); p = B.lerp(C, v) + Vector((0, 0, .45 * math.sin(math.pi * v)))
    return p, .34 * (1 - .8 * v) * (1 if v < 1 else 0), (0, math.tau * v * .5, 0)


def pose(t):
    seg, sm, smer, lerp = kit.seg, kit.sm, kit.smer, kit.lerp
    op = smer(seg(t, 1.5, 3.4)) * (1 - smer(seg(t, 42.4, 44.6)))
    kit.stage(t, open=op); st.place(op); st.dress(11); kit.dress(11)
    kit.look(*kit.keyed(t, KEYS), None, lerp(1, .5, sm(seg(t, 2.5, 3.4)) * (1 - sm(seg(t, 42, 44)))) + .9 * kit.span(t, 31.6, 38.8, 1.2, 1.2))
    a = wheel(t); st.turn(a)

    # ---- the workers step back and sit
    for w, n in ((w1, "worker1"), (w2, "worker2")):
        rest = machine_rest(n); sx, sy = SIT[n]
        hop(w, t, [(14.2 + (n == "worker2") * .2, *rest), (15.0 + (n == "worker2") * .2, sx, sy)])
        if t > 15.0: w.e.scale = (1 + .1 * smer(seg(t, 15.0, 15.4)), 1 + .1 * smer(seg(t, 15.0, 15.4)), 1 - .38 * smer(seg(t, 15.0, 15.4)))
    # ---- the flusher
    hop(fl, t, [(10.2, .62, .52), (10.7, .90, .28), (11.2, *EDGE), (CUT + .5, *EDGE), (12.1, .90, .30), (12.45, .45, .62), (12.75, .05, .58), (13.0, *DRUM_FRONT)], stride=.2)

    # ---- the tape and its punch
    hits = list(HOLES) + list(LAP) + list(HERO_HITS)
    n = sum(sm(seg(t, h, h + .3)) for h in hits if (h < CUT) == (t < CUT))
    punch.hit(max(pulse(t, h, .15, .06, .2) for h in hits)); tape.run(n, lerp(tape.SHORT, .62, kit.span(t, 31.7, 39.0, 1.1, 1.1)))      # out of the way of the stack and the blocks

    # ---- the first part: five cards
    for i, h in enumerate(HOLES):
        if h - 1.0 < t < h + 1.1:
            p, s, spin = cardpath(i, t, h); kit.face(cards[i], p, spin, s)
    door.open(min(1.0, max([pulse(t, h - .9, .3, .5, .4) for h in HOLES] + [pulse(t, 22.7, .5, .8, .6), pulse(t, 31.6, .5, .8, .8), pulse(t, 24.2, .5, .5, .4), pulse(t, 15.2, .4, .4, .4)])))

    # ---- the cut length goes to the drum
    on = CUT - .05 < t < 13.7
    if on:
        L = 5 * tape.PITCH; lift = smer(seg(t, CUT, CUT + .5)); carry = smer(seg(t, CUT + .9, 13.0)); sink = smer(seg(t, 13.0, 13.6))
        home = Vector((tape.spot(2, 5).x, tape.spot(2, 5).y, 1.055)); hands = machine_hands()
        p = home.lerp(hands, lift)
        if t > CUT + .9: p = hands
        cut.put(p + Vector((0, 0, .02 * lift)), (0, 0, 0), max(1 - .5 * sink, 2e-3) * (1 - .25 * lift), on and sink < 1)
    drum.spin(.25 * t)
    if 13.0 <= t < 14.0:
        g = drum.glow; kit.vis(g, True); q = 1 + .12 * (t - 13.0); g.scale = (q, q, 1)

    # ---- the loop carries the whole move
    if t > 14.6:
        seatp = loop.seat(z=.40)
        # a move in the loop's first lap
        if 15.0 < t < 23.6:
            x = seg(t, 15.0, 15.6); y = seg(t, 22.4 + .8, 23.6)
            if t < 15.7: p = lerp_v(st.at(-1.25, -.95, .75), seatp, sm(x)); s = .34 * kit.outb(seg(t, 15.0, 15.3))
            elif t < 22.8: p, s = seatp, .34
            else: p = lerp_v(seatp, st.at(-1.30, -1.15, .90), sm(seg(t, 22.8, 23.6))); s = .34 * (1 - .7 * sm(seg(t, 22.8, 23.6)))
            kit.face(hero, p, (0, .12 * math.sin(t * 3), 0), s)
        # the hero: on the carriage for one turn
        if 24.0 < t < 32.0:
            x = sm(seg(t, 24.0, 24.9)); u = sm(seg(t, 31.5, 32.0))
            if t < 25.0: p = lerp_v(st.at(-1.25, -.95, .75), seatp, x); s = lerp(.2, .34, x)
            elif t < 31.6: p, s = seatp, .34
            else: p = lerp_v(seatp, st.at(-1.30, -1.15, .45), u); s = .34 * (1 - .7 * u)
            kit.face(hero, p, (0, 0, 0), s); kit.studs(t)
    # stations that answer the carriage
    shelf_on = sm(seg(t, 19.0, 19.6)) * (1 - sm(seg(t, 23.4, 24.0)))
    if shelf_on > .01: kit.vis(shelf.glow, True); shelf.glow.scale = (1 + .08 * shelf_on,) * 2 + (1,)
    shelf.cards(1 + (t > 26.6))
    for ts in (20.9, 29.6):
        if t >= ts: hub.ring(t - ts)
    for ts in (17.9, 26.4):
        s = 1 + .14 * pulse(t, ts + .1, .1, .2, .3); seed.e.scale = (s, s, s)

    # ---- the log of one move before and after, side by side in front of the doll: 36 sheets, 16 blocks
    if t >= 32.0:
        rise = kit.outb(seg(t, 32.2, 33.0)); gone = 1 - sm(seg(t, 37.55, 38.0))
        wal.put(WAL_AT, (0, 0, .22), (.95 * gone, .95 * gone, max(.95 * rise * gone, 2e-3)), rise > .01 and gone > .01)
        blocks.put(BLOCKS_AT, (0, 0, 0), .66 * max(gone, 2e-3), gone > .01)
        blocks.land(t, 34.0, .07, .6, .35)
    else: kit.vis(blocks.e, False)
    signs.pose(t)


def lerp_v(a, b, x): return a.lerp(b, x)
def machine_rest(n):
    p = machine.M[n]; return (p[0], p[1])
def machine_hands(): return fl_hands()
def fl_hands():
    return machine.hands(fl)


WAL_AT = Vector((-.58, -1.25, .72)); BLOCKS_AT = Vector((.46, -1.25, .92))
