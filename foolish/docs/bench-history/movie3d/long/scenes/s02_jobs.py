"""S02, The four jobs: CHECK, PLAY, KEEP, TELL. Each job has one object, and the object does the job while the viewer looks at it.

CHECK  a stamp presses the wax seal on the back of the card, and the label under the seal gets the name of the sender.
PLAY   the ace lands on the table in the doll and the turn goes to B; a six of clubs that is against the rules is thrown out.
KEEP   the move is written in a book, and the book shuts.
TELL   a bell rings, and each phone gets its own board: own cards face up, the other hand face down.

The job sign (the icon) hangs at the upper left while its job runs, then it goes to its hook on the rail.
S03 starts on the last frame of this scene: make_rest(kit) in build() and rest(kit) in pose() give that state."""
import importlib.util
import math
import os

_s = importlib.util.spec_from_file_location("s01_tap_for_s02", os.path.join(os.path.dirname(os.path.abspath(__file__)), "s01_tap.py"))
tap = importlib.util.module_from_spec(_s); _s.loader.exec_module(tap)

ID = "S02"
JOBS = ("check", "play", "keep", "tell")
HOOK = [(-1.125 + .75 * i, 0, 2.55) for i in range(4)]
CHEST = (0, -1.45, 1.38)
LOOK = (0, -1.45, 1.27)                                 # the camera looks under the card, so that the caption has its place
HAND_A = ["9S", "JC", "7D", "QS", "TH"]; HAND_B = ["6C", "TS", "8H", "KD", "JS", "QH"]
MEET, PART = (29.6, 30.9), (35.9, 37.3)                 # the two phones stand side by side for "Each seat sees only its own cards."
SHUT = 38.0                                             # the doll is closed again
TOP = .115                                              # the height of the felt over the rim of the doll
SIGHT = {"check": (-10, 20, 2.95), "play": (6, 34, 3.3)}         # the camera while the job runs: azimuth, elevation, distance


# ---------------------------------------------------------------- shared with S03
def make_rest(kit):
    """Makes what stands at rest key R2: the doll with the plain medal, the phones, the rail with four hooks, the icons on them."""
    from kit import state
    kit.doll(0); tap.cover(kit); kit.phone("A"); kit.phone("B")
    r = kit.actor("rail", (0, 0, 3.1)); kit.box("rail_bar", 3.0, .06, .06, r.e, kit.mats.GOLD, (0, 0, -.03), .015)
    for x in (-1.5, 1.5): kit.ball("rail_end", .055, r.e, kit.mats.RED, (x, 0, 0))
    for p in HOOK: kit.ring("hook", .045, .009, r.e, kit.mats.GOLD, (p[0], 0, -.075), (math.pi / 2, 0, 0), 32)
    g = kit.empty("icons", kit.RIG); kit.name("icons", g); ic = []
    for j in JOBS: a = kit.icon(j); a.e.parent = g; a.parent = g; ic.append(a)
    return r, ic


def phones(kit, t=1e9, told=29.4):
    """Both phones. After told, each screen shows the ace on the table, its own hand face up and the other hand face down."""
    new = t >= told; glow = math.exp(-(t - told) * 2.2) if new else 0
    x = kit.smer(kit.seg(t, *MEET)) - kit.smer(kit.seg(t, *PART)); hop = kit.Vector((0, 0, .10 * math.sin(math.pi * x)))
    for who, side in (("A", -1), ("B", 1)):                                     # they come together, so that one look compares both screens
        h = kit.phone(who); h.put(h.loc.lerp(kit.Vector((side * .64, -3.7, 0)), x) + hop, (h.rot.x, 0, kit.lerp(h.rot.z, -side * math.radians(7), x)))
    kit.phone("A").show(own=HAND_A, other=6, table=["AH"] if new else [], glow=glow)
    kit.phone("B").show(own=HAND_B, other=5 if new else 6 if t < 2 else 5, table=["AH"] if new else [], glow=glow)


def rest(kit):
    """The state at R2. Call it after kit.stage(t, k=0, past=False); the camera is story.REST["R2"]."""
    kit.obj("rail").put(); phones(kit)
    for j, p in zip(JOBS, HOOK): kit.icon(j).put(p)


# ---------------------------------------------------------------- the parts
def tag(kit, hero):
    """The label on the back of the card: a wax seal, and under it who sent the card."""
    from kit import mats
    b = kit.empty("label", hero.e); b.location = (0, 0, -.007); b.rotation_euler = (0, math.pi, 0); kit.hidden(b)
    kit.box("label_g", .385, .525, .006, b, mats.GOLD, (0, 0, -.001), .003); kit.box("label_p", .365, .505, .008, b, mats.CREAM, (0, 0, 0), .003)
    seal = kit.empty("seal", b); seal.location = (0, .10, .008); kit.name("seal", seal)
    kit.lathe("wax", [(1e-4, .022), (.082, .022), (.090, .032), (.112, .034), (.126, .022), (.128, 0)], seal, [mats.RED], n=48)
    print_ = kit.hidden(kit.props.tick(seal, .13, mats.GOLD, (0, 0, .018)))
    kit.text("sent by", .072, b, mats.INK, (0, -.075, .009), (0, 0, 0), depth=.001)
    q = kit.hidden(kit.text("?", .12, b, mats.INK, (0, -.172, .009), (0, 0, 0), depth=.001))
    n = kit.hidden(kit.text("Player A", .098, b, mats.RED, (0, -.172, .009), (0, 0, 0), depth=.002))
    return b, seal, print_, q, n


def game_table(kit):
    """The table in the doll: the place of the attack, the deck with its trump card, the seats A and B, and the turn marker."""
    from kit import mats
    a = kit.actor("table", (0, 0, 1.0)); e = a.e; a.mid = kit.Vector((0, 0, TOP))
    kit.lathe("gt", [(.50, -.08), (.70, -.06), (.74, .004), (.845, .006), (.865, .03), (.865, .075), (.84, .108), (.79, .120), (.70, .118)], e, [mats.WOOD], n=72)
    kit.lathe("gf", [(1e-4, TOP), (.705, TOP)], e, [mats.FELT], n=72)
    a.lit = mats.mat("table ring", (.9, .55, .15), 1, .2, emit=(1, .55, .12), es=0); kit.ring("gr", .715, .016, e, a.lit, (0, 0, TOP + .004), n=96)
    a.spot = mats.mat("attack place", (.9, .55, .15), 1, .3, emit=(1, .55, .12), es=0)
    w, h, b = .36, .48, .012
    for x, y, sx, sy in ((0, h / 2, w + b, b), (0, -h / 2, w + b, b), (-w / 2, 0, b, h), (w / 2, 0, b, h)): kit.box("gp", sx, sy, .006, e, a.spot, (x, y + .02, TOP), .002)
    from kit import cards
    tr = kit.mesh.obj("trump", cards.small("9D"), e, loc=(-.02, .50, TOP + .004)); tr.rotation_euler = (0, 0, math.pi / 2)
    for i in range(9): kit.mesh.obj("deck", cards.small(None), e, loc=(-.10 + .001 * (i % 3), .50, TOP + .011 + .0062 * i))
    for s, x in (("A", -.52), ("B", .52)):
        kit.lathe("gs", [(.085, .003), (.098, .010), (.111, .003)], e, [mats.GOLD], (x, -.02, TOP), 40); kit.text(s, .13, e, mats.LABEL, (x, -.02, TOP + .003), (0, 0, 0), depth=.003)
    a.turn = kit.empty("turn", e); a.turn.location = (-.52, -.21, TOP)
    kit.lathe("gm", [(1e-4, .10), (.018, .095), (.026, .075), (.018, .055), (.016, .045), (.030, .020), (.042, .010), (.042, 0)], a.turn, [mats.GOLD], n=32)
    return a


def ledger(kit):
    """A book of moves. open turns its cover; the last line is written by the pen."""
    from kit import cards, mats
    a = kit.actor("ledger", (1.02, -.30, 1.22), rot=(math.radians(34), 0, math.radians(6))); e = a.e; a.mid = kit.Vector((.05, 0, .05))
    W, H = .44, .60
    kit.box("lb", W, H, .022, e, mats.LEATHER, (W / 2, 0, -.026), .008); kit.box("lp", W - .03, H - .04, .05, e, mats.CREAM, (W / 2 - .005, 0, 0), .006)
    lathe_ = kit.lathe("ls", [(1e-4, 0), (.035, 0), (.035, H), (1e-4, H)], e, [mats.LEATHER], (0, 0, .005), 24); lathe_.rotation_euler = (math.pi / 2, 0, 0); lathe_.location = (0, H / 2, .005)
    a.cov = kit.empty("cov", e); a.cov.location = (0, 0, .030)
    kit.box("lc", W, H, .022, a.cov, mats.LEATHER, (W / 2, 0, .024), .008); kit.box("lq", W - .03, H - .04, .020, a.cov, mats.CREAM, (W / 2 - .005, 0, .003), .004)
    for y in (-1, 1): kit.box("lk", .07, .07, .030, a.cov, mats.GOLD, (W - .03, y * (H / 2 - .03), .021), .006)
    kit.lathe("le", [(1e-4, .012), (.085, .010), (.10, .016), (.115, .010), (.12, 0)], a.cov, [mats.GOLD], (W / 2, 0, .046), 40)
    a.lines = []
    for i, c in enumerate(("7C", "KS", "8D", "AH")):
        y = .205 - i * .135; m = kit.mesh.obj("lm", cards.small(c), e, loc=(.085, y, .054)); m.scale = (.50, .50, .5)
        l = kit.box("ll", .215, .022 if i == 3 else .012, .005, e, a_gold(kit) if i == 3 else mats.INK, (.270, y, .050), 0); a.lines.append((m, l))
    a.pen = kit.hidden(kit.empty("pen", e))
    p = kit.empty("pen_", a.pen); p.rotation_euler = (math.radians(-28), math.radians(34), 0)
    kit.lathe("pn", [(1e-4, 0), (.012, .035), (.016, .05), (.016, .30), (.011, .34), (1e-4, .35)], p, [mats.RED], n=20); kit.lathe("pt", [(1e-4, -.001), (.0135, .038), (.0135, .05)], p, [mats.GOLD], n=20)
    return a


def a_gold(kit): return kit.mats.mat("gold line", (.72, .27, .01), .3, .35, emit=(1, .35, .02), es=.35)


def board(kit, who, own, other):
    """The board of one seat, as a tile that flies. The other hand is face down."""
    from kit import cards, mats, state
    a = kit.actor("board for seat " + who); e = a.e; state.FLYERS.append(e); e.rotation_mode = "QUATERNION"
    kit.box("bf", .66, .86, .024, e, mats.GOLD, (0, 0, -.018), .010); kit.box("bg", .61, .81, .020, e, mats.FELT, (0, 0, -.008), .008)
    def lay(c, x, y, s, i): o = kit.mesh.obj("bm", cards.small(c), e, loc=(x, y, .017 + i * .0035)); o.scale = (s, s, s * .5)
    n = len(own); dx = min(.10, .42 / (n - 1)); [lay(c, (i - (n - 1) / 2) * dx, -.27, .84, i) for i, c in enumerate(own)]
    [lay(None, (i - (other - 1) / 2) * .075, .29, .55, i) for i in range(other)]; lay("AH", 0, .02, .95, 0)
    return a


# ---------------------------------------------------------------- the scene
def build(k):
    global kit, hero, rail, icons, label, table, book, boards, six, at, hints, stamp0
    from kit import cam
    kit = k; rail, icons = make_rest(kit)
    for j in range(1, 14): kit.doll(j)
    hero = kit.hero(); label = tag(kit, hero); table = game_table(kit); book = ledger(kit)
    boards = {"A": board(kit, "A", HAND_A, 6), "B": board(kit, "B", HAND_B, 5)}
    six = kit.card("6C", "six of clubs", kit.mats.RED)
    # Where the job sign hangs while its job runs: the upper left of the frame of that camera.
    at = {}
    for job, (az, el, d) in SIGHT.items():
        tg = kit.Vector(LOOK if job == "check" else (.10, 0, 1.07)); cam.place(tg + cam.ball(az, el, d), tg, 50 if job == "check" else 42)
        p = cam.unscreen(-4.9, .55, d * .93) if job == "check" else cam.unscreen(-5.35, .95, d * .95)
        at[job] = (p, (0, 0, math.radians(az + (6 if job == "check" else 0))))
    # The camera goes to the right for KEEP, and the signs of KEEP and TELL go with it. The book leans back, because it stands upright.
    p = at["play"][0] + kit.Vector((.24, 0, 0)); r = at["play"][1]; at["keep"] = at["tell"] = (p, (-math.radians(22), 0, r[2]))
    hints = []
    for who, side in (("A", -1), ("B", 1)):
        o = "B" if who == "A" else "A"; ph = kit.phone(who).e
        hints += [(who, i, kit.hidden(kit.plate(ph, s, .105, (side * x, -.03, z), .02, f"hint_{who}{i}"))) for i, (s, x, z) in enumerate(((f"Player {o}'s hand", .83, .98), ("own hand", .69, .32)))]


def mix(a, b, x): return tuple(kit.lerp(p, q, x) for p, q in zip(a, b))


def sign(i, t, t_in, t_out):
    """Job sign i: it drops in at t_in, hangs at the upper left, and goes to its hook at t_out."""
    job = JOBS[i]; a = icons[i]
    if t < t_in: return None
    p, r = at[job]; x = kit.smer(kit.seg(t, t_out, t_out + 1.2)); fall = kit.seg(t, t_in, t_in + .45)
    drop = (1 - kit.inc(fall)) * 1.1 if fall < 1 else .05 * kit.ring_down(t - t_in - .45, 14, 5)
    q = kit.Vector(p).lerp(kit.Vector(HOOK[i]), x) + kit.Vector((0, 0, drop + .25 * math.sin(math.pi * x)))
    a.put(q, mix(r, (0, 0, 0), x), s=kit.lerp(.80, 1, x))
    return a


def card_path(t):
    """The card before the table: from R1 to the chest of the doll, then its back to the viewer for CHECK, then its face."""
    V, seg, smer, W = kit.Vector, kit.seg, kit.smer, math.tau
    x = kit.sm(seg(t, 0, 2.5)); p = V(tap.R1_CARD).lerp(V(CHEST), x) + V((.16, 0, .22)) * math.sin(math.pi * x)
    p += V((0, 0, .018 * math.sin(2.2 * (t - 2.5)))) * kit.sm(seg(t, 2.5, 3.2)) * (1 - kit.sm(seg(t, 5.2, 5.8)))
    az, el, roll = tap.R1_TURN; hit = seg(t, 7.2, 7.45)
    az = kit.lerp(az, 360 - 6, smer(seg(t, 0, 2.6)))                             # one turn on the way
    back = smer(seg(t, 4.5, 5.7)) - smer(seg(t, 10.1, 11.1)); tilt = back
    q = tap.turn(kit, az, kit.lerp(el, 4, x), kit.lerp(roll, 0, x))
    q = tap.turn(kit, az + 180 * back, kit.lerp(4, 4, x), 0) if t > 2.6 else q
    if tilt > 0:                                                                # the label lies back, so that the stamp can press it from above
        q = kit.Euler((-math.radians(34) * tilt, 0, 0)).to_quaternion() @ q
    p += V((0, .035, -.05)) * math.sin(math.pi * hit) * (0 < hit < 1)
    return p, q


def pose(t):
    from kit import cam
    s = kit.s; cl, seg, sm, smer, inc, lerp, V, M = kit.cl, kit.seg, kit.sm, kit.smer, kit.inc, kit.lerp, kit.Vector, s.marks
    e = sm(seg(t, 0, 3.5)); base = dict(key=1, rim=1, cool=1, fill=1)
    op = smer(seg(t, 11.1, 12.7)) - smer(seg(t, 36.5, SHUT)); lid = tap.way(op, [(0, 0), (.06, .16), (.35, .26), (.62, .62), (.82, .30), (1, -.98)])[0]
    kit.stage(t, k=0, past=False, gain=lerp(tap.R1_GAIN, 1, sm(seg(t, 37, 41.5))), light={k: lerp(tap.R1_LIGHT[k], base[k], e) for k in base}, top=V((0, 1.78 * op, lid)), top_rot=kit.Euler((-.10 * op - .12 * math.sin(math.pi * cl(op)), 0, 0)),
              sq=1 - .05 * math.exp(-(t - SHUT) * 7) * math.cos((t - SHUT) * 18) * (SHUT < t) * (1 - sm(seg(t, 38.4, 39.2))))
    low = 1 - smer(seg(t, 11.5, 12.5)) + smer(seg(t, 36.2, 36.9))                # the table is in the doll when the lid passes
    lift = V((0, 0, .55 * (kit.span(t, 10.9, 13.2, .4, .5) + kit.span(t, 36.2, 38.0, .5, .5))))    # the rail goes up to let the lid pass
    gone = inc(seg(t, .6, 4.6))
    if gone < 1: tap.row_of_dolls(kit, gone)
    phones(kit, t)

    # ------------------------------------------------------------ the rail with its four hooks, and the job signs
    rail.put(rail.loc + lift + V((0, 0, 2.2 * (1 - kit.outb(seg(t, .9, 2.2))))), show=t > .9)
    ck = sign(0, t, 4.0, 9.9); pl = sign(1, t, 11.2, 18.3); kp = sign(2, t, 19.1, 25.0); tl = sign(3, t, 25.95, 27.5)
    if tl: tl.bell.rotation_euler = (0, .6 * kit.ring_down(t - 26.6, 11, 1.1) * (1 - sm(seg(t, 29.5, 31))), 0)
    for i, a in enumerate(icons):
        if i == 0 or t > 30: a.e.location += lift                               # only what hangs on the rail goes with it
    for i, a in enumerate(icons):                                               # the four signs turn once, together
        x = smer(seg(t, M["icons_turn"] + .12 * i, M["icons_turn"] + 2.0 + .12 * i))
        if t >= M["icons_turn"]: a.put(HOOK[i], (0, 0, math.tau * x if x < 1 else 0))

    # ------------------------------------------------------------ the card
    b, seal, ok, ask, who = label
    if t < 11.1:
        p, q = card_path(t); tap.lay(hero, p, q)
        kit.vis(b, 4.6 < t < 11.2); kit.vis(ok, t >= 7.22)
        f = seg(t, 7.8, 8.15); kit.vis(ask, f < .5); kit.vis(who, f >= .5)
        (ask if f < .5 else who).scale = (1, max(.02, abs(1 - 2 * f)), 1)
    else:                                                                       # it jumps to the table and lies down on the place of the attack
        p0, q0 = card_path(11.1); x = smer(seg(t, 11.1, 13.4)); end = V((0, .02, 1.0 + TOP + .010)); hit = t - 13.4
        p = p0.lerp(end, x) + V((0, .10, .68)) * math.sin(math.pi * x ** .7); flat = kit.Euler((0, 0, 0)).to_quaternion()
        knock = math.exp(-(t - M["ghost_lands"]) * 9) * math.sin((t - M["ghost_lands"]) * 30) * .03 if t > M["ghost_lands"] else 0
        if t < SHUT - .1: tap.lay(hero, p + V((0, 0, max(0, knock) - .24 * low * (t > 36))), q0.slerp(flat, sm(seg(t, 12.0, 13.35))), lerp(1, .72, x))
    kit.studs(t)

    # ------------------------------------------------------------ CHECK: the stamp leaves the sign and presses the seal
    if ck and t < 12:
        x = smer(seg(t, 6.0, 6.8)) - smer(seg(t, 7.75, 8.7)); st = ck.stamp
        if x > 0:
            from kit import actor
            home = st.location.copy(); ic = actor.in_rig(ck.e); cd = actor.in_rig(b)
            over = .045 + .50 * (1 - inc(seg(t, 7.04, 7.2))) if t < 7.2 else .045 + .50 * kit.outc(seg(t, 7.42, 7.8))
            a0 = ic @ home; p1 = cd @ V((0, .10, over)); turn1 = cd.to_quaternion()
            pw = a0.lerp(p1, x) + V((0, -.25, .12)) * math.sin(math.pi * x); qw = ic.to_quaternion().slerp(turn1, x)
            inv = ic.inverted(); st.location = inv @ pw; st.rotation_euler = (ic.to_quaternion().inverted() @ qw).to_euler()

    # ------------------------------------------------------------ PLAY
    if 11.1 < t < SHUT:
        table.put(table.loc + V((0, 0, -.24 * low)), s=1 - .16 * low)
        good = math.exp(-(t - 13.4) * 1.1) * (t > 13.4) * (t < 15) + 1.0 * kit.span(t, 16.4, 25.5, .5, .8) * (.35 + .65 * math.exp(-max(0, t - 17.6) * .9)); bad = math.exp(-(t - 15.0) * 2.6) * (t >= 15.0)
        table.lit.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, .02, .01, 1) if 15.0 <= t < 16.3 else (1, .50, .10, 1)
        kit.mats.dial(table.lit).default_value = 1.5 * max(good, bad); kit.mats.dial(table.spot).default_value = .25 + 2.2 * (.5 + .5 * math.sin(t * 5)) * kit.span(t, 12.3, 13.4, .3, .1)
        x = smer(seg(t, 16.5, 17.5)); table.turn.location = (lerp(-.52, .52, x), -.21 - .10 * math.sin(math.pi * x), TOP + .06 * math.sin(math.pi * x))
    if 14.1 < t < 16.6:                                                         # the six of clubs comes from the side of B and is thrown out
        spot = V((.03, .03, 1.0 + TOP + .030)); side = V((1.75, -.35, 1.75)); flat = kit.Euler((0, 0, -.12)).to_quaternion(); up = tap.turn(kit, 10, 30, .5)
        if t < M["ghost_out"]: x = inc(seg(t, 14.1, M["ghost_lands"])) ; p = side.lerp(spot, sm(seg(t, 14.1, M["ghost_lands"]))) + V((0, 0, .30)) * math.sin(math.pi * x); q = up.slerp(flat, sm(seg(t, 14.2, M["ghost_lands"]))); p += V((.018 * math.sin(t * 70), 0, 0)) * (t > M["ghost_lands"])
        else: x = seg(t, M["ghost_out"], 16.5); p = spot + V((2.6 * x, -.5 * x, 1.9 * x - 1.9 * x * x)); q = flat.slerp(up, sm(x)) @ kit.Euler((2.5 * x, 4 * x, 3 * x)).to_quaternion()
        tap.lay(six, p, q, .72)

    # ------------------------------------------------------------ KEEP
    if 19.6 < t < 27.4:
        i, o = kit.outb(seg(t, 19.7, 20.4)), smer(seg(t, 26.3, 27.3)); home = V((0, .30, 1.05))
        book.put(book.loc.lerp(home, o) + V((0, 0, .5 * (1 - i))), s=max(.002, i * (1 - .85 * o)))
        x = smer(seg(t, 20.5, 21.3)) - inc(seg(t, 23.85, M["ledger_line"] + 2.4)); book.cov.rotation_euler = (0, -math.pi * .985 * x, 0)
        m, l = book.lines[3]; L = M["ledger_line"]; w = sm(seg(t, L, L + 1.3)); kit.grow(m, .50 * kit.outb(seg(t, L - .4, L - .05)))
        l.scale = (max(w, 1e-3), 1, 1); l.location.x = .270 - .1075 * (1 - w); kit.vis(l, w > 0)
        on = kit.span(t, L - .9, L + 1.75, .5, .4); wig = math.sin(t * 34) * .006 * (0 < w < 1)
        book.pen.location = (.1625 + .215 * w, l.location.y + wig, .056 + .35 * (1 - on)); kit.grow(book.pen, on)

    # ------------------------------------------------------------ TELL: one board for each seat
    for who, side in (("A", -1), ("B", 1)):
        a, b1 = M["boards_leave"], 29.4
        if not 26.9 < t < b1 + .25: continue
        ph = kit.phone(who); up = kit.outb(seg(t, 26.9, 27.5)); x = smer(seg(t, a, b1)); R = ph.rot.to_quaternion()
        scr = ph.loc + R @ V((0, -.10, .70)); p0 = V((side * .42, -.45, 1.2 + .45 * up)); p = p0.lerp(scr, x) + V((0, -.25, .75)) * math.sin(math.pi * x)
        q = tap.turn(kit, 0, 14).slerp(R @ kit.Euler((math.pi / 2, 0, 0)).to_quaternion(), sm(x)); sink = seg(t, b1, b1 + .25)
        boards[who].put(p + (R @ V((0, .06, 0))) * sink, s=lerp(.9 * max(up, .01), .92, x)); boards[who].e.rotation_quaternion = q
    for who, i, root in hints:
        t0 = 32.4 if i == 0 else 31.0                                           # first the own hands, then the hands that stay face down
        kit.grow(root, kit.outb(seg(t, t0, t0 + .4)) * (1 - inc(seg(t, 35.7, 36.1))))

    kit.look(*kit.keyed(t, keys()), *(("ace", tap.BLUR) if t < 11.5 else (None, lerp(tap.BLUR, 1, sm(seg(t, 36, 41))))))


def keys():
    """The keys of story.py at both ends; between them the camera goes to what moves."""
    K = kit.s.keys; V = kit.Vector; c, p = SIGHT["check"], SIGHT["play"]
    return [tuple(K[0]), (3.4, -2, 9, 7.2, (0, 0, 1.62), 40), (6.0, *c, LOOK, 50), (10.2, *c, LOOK, 50), (12.8, *p, (.10, 0, 1.07), 42), (18.6, *p, (.10, 0, 1.07), 42),
            (20.6, *p, (.34, 0, 1.07), 42), (26.1, *p, (.34, 0, 1.07), 42), (28.2, 0, 17, 9.7, (0, -.8, 1.45), 32), (29.6, 0, 16, 9.5, (0, -1.0, 1.36), 32), (30.9, -3, 11, 4.65, (0, -3.7, .715), 42),
            (35.7, 3, 10, 4.45, (0, -3.7, .715), 42), (38.3, 3, 12, 7.9, (0, 0, 1.36), 36), (39.6, 2, 12, 7.8, (0, 0, 1.38), 36), tuple(K[-1])]
