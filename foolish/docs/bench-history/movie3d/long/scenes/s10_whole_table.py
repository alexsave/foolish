"""S10, M6: the whole table in C. The paper table of M5 goes, a brass table unfolds in front of the kernel, and one pass makes four things.
The state goes into Postgres as one brass block. The bot loop sleeps, so four of its five trips go. At human pace the boards still wait at the bell tower.
The desk, the lid, the bot loop token, the boards and the hero move are the parts of S09."""
import math

import bpy

from kit import town
from scenes import s09_bytes_and_c as five
from scenes.s09_bytes_and_c import DESK, SEED, TAU

ID = "S10"
WAIVE = [("G4", "CARD M6 crosses phoneB", 39.4, 39.9, "the stage still moves aside while the card swings in")]
STAND = (0, .30, DESK + .10)                            # the kernel stands behind its table
TABLE = (0, -.36, DESK - .005)
ROW_Z = 1.42                                        # the height of the four things that the kernel makes
PLACES = dict(output_state=-1.16, output_a=-.64, output_b=.64, output_push=1.16)
ASIDE = (-.74, -.22, 0)                             # phone B goes here for the shot of the tower, clear of the rail of beads
DRAWER = 0                                          # the table "games"


# ---------------------------------------------------------------- the game table
class Table:
    """A game table that folds: two half tops, two seats, two hands, a deck. The paper one and the brass one have the same form."""
    R = .27

    def __init__(self, kit, key, top, rim, felt, paper):
        self.kit = kit; a = self.a = kit.actor(key); e = a.e; M = kit.mats; self.half, self.seat, self.hand = [], [], []
        kit.lathe("tf", kit.props.smooth_prof([(.12, 0), (.12, .012), (.035, .03), (.030, .09), (.07, .125), (1e-4, .126)], 3), e, [top], n=32)
        for s in (-1, 1):
            h = kit.empty("half", e); h.location = (0, 0, .135); self.half.append(h); n = 24; arc = lambda r: [(s * r * math.cos(q), r * math.sin(q)) for q in (math.pi * (i / n - .5) for i in range(n + 1))]
            for nm, r, z0, z1, m in (("ht", self.R, -.012, .010, top), ("hf", self.R - .03, .010, .013, felt)): self.plate(nm, arc(r), z0, z1, h, m)
            town.wire("hr", [(x, y, .010) for x, y in arc(self.R - .012)], .009, h, rim)
            c = kit.empty("seat", e); c.location = (s * .41, 0, 0); self.seat.append(c); kit.lathe("ch", [(.055, 0), (.050, .012), (.018, .02), (.018, .07), (.065, .08), (.065, .10), (1e-4, .10)], c, [top], n=24); kit.lathe("cc", [(.050, .100), (.048, .112), (1e-4, .112)], c, [M.CREAM if paper else (M.RED if s < 0 else M.BLUE)], n=24)
            g = kit.empty("hand", e); g.location = (s * .205, 0, .15); g.rotation_euler = (0, 0, 0); self.hand.append(g)
            for i, name in enumerate(("9S", "JC", "7D", "QS") if s < 0 else ("6C", "TS", "8H", "KD")):
                q = i - 1.5; o = kit.obj_("hc", kit.cards.small(name), g); o.location = (q * .036, 0, .052 - abs(q) ** 1.6 * .004); o.rotation_euler = (math.pi / 2 - .25, q * .13, 0); o.scale = (.44,) * 3; o.location.y = -i * .002
        d = self.deck = kit.empty("deck", e); d.location = (0, .06, .148); kit.box("dk", .080, .108, .045, d, M.CREAM, (0, 0, 0), .003); o = kit.obj_("db", kit.cards.small(None), d); o.location = (0, 0, .048); o.scale = (.47,) * 3

    def plate(self, nm, P, z0, z1, parent, m):
        k = len(P); me = bpy.data.meshes.new(nm); me.from_pydata([(x, y, z0) for x, y in P] + [(x, y, z1) for x, y in P], [], [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)]); me.validate()
        o = self.kit.obj_(nm, me, parent, [m]); o.rotation_euler = (0, 0, 0); return o

    def fold(self, x):
        """x 0: folded. 0 to .5: the half tops go down. .4 to 1: the seats, the hands and the deck come up."""
        k = self.kit; sg = k.seg; y = k.outb(sg(x, 0, .5))
        for s, h in zip((-1, 1), self.half): h.rotation_euler = (0, -s * 1.5 * (1 - y), 0)
        for i, (c, g) in enumerate(zip(self.seat, self.hand)): k.grow(c, max(0, k.outb(sg(x, .40 + .08 * i, .66 + .08 * i)))); k.grow(g, max(0, k.outb(sg(x, .58 + .08 * i, .84 + .08 * i))))
        k.grow(self.deck, max(0, k.outb(sg(x, .72, 1))))


def tower_key(k):
    """The shot of the tower looks a little lower, so that the line of boards stands over the caption."""
    return (*k[:3], 6.7, (2.30, -1.15, .66), k[5]) if tuple(k[4]) == (2.2, -1.0, 1.0) else k


def keys(row):
    """Own keys for the close shots; the hero move, the build card and the border keep the keys of story.py."""
    K = {k.t: tuple(k) for k in row.keys}; H = row.keys[0][1:]
    return [(0, *H), (1.5, *H), (3.0, 6, 31, 3.35, (0, -.10, 1.12), 42), (5.4, 4, 31, 3.25, (0, -.10, 1.12), 42), (8.8, 1, 30, 3.7, (0, 0, 1.22), 42), (11.2, 0, 30, 3.7, (0, 0, 1.22), 42),
            (13.4, 4, 33, 3.1, (2.86, 1.20, .62), 38), (17.4, 8, 33, 3.0, (2.86, 1.20, .62), 38), (19.2, 6, 30, 3.9, (0, 0, 1.36), 42), (23.2, 4, 30, 3.9, (0, 0, 1.36), 42)] + [tower_key(five.rest_key(k)) for t, k in sorted(K.items()) if t > 24]


def build(k):
    global kit, K, shade, sign, other, seed, felt, paper, brass, hero, outs, parts, block, sheets, slip, token, wire, beads, zs, move, deliver, queue, hot, hotdial, QN, releases
    kit = k; kit.obj_ = kit.mesh.obj; kit.own_plates("seed", "table"); row = kit.s; M = kit.mats; V = kit.Vector; K = keys(row); hero = kit.hero(); seed = kit.seed(); felt = five.desk(kit)
    kit.lathe("pl", [(1e-4, 0), (.27, 0), (.28, .015), (.27, .03), (.25, .075), (.26, .095), (.25, .105), (1e-4, .105)], felt.e, [M.RED], (0, STAND[1], .022), 56); kit.ring("pr", .255, .008, felt.e, M.GOLD, (0, STAND[1], .118), n=56)
    paper = Table(kit, "paper table", town.PAPER, M.CREAM, town.PAPER, True); brass = Table(kit, "table", five.brass(kit), M.GOLD, town.DEEP, False)
    for o in paper.a.e.children_recursive:
        if o.type != "EMPTY": town.no_rim(o)
    shade = [five.Shade(kit), five.Shade(kit, .7, "NUM1")]; sign = five.own_tag(kit, "postgres"); other = five.own_tag(kit, "postgrest")
    # the four things of one pass
    outs = kit.actor("outputs"); parts = {}
    a = kit.actor("output_state", parent=outs.e, lsize=.075, plate_at=(0, -.10, -.40), tilt=.45); brick(a.e); parts["output_state"] = a
    for n, w in (("output_a", "A"), ("output_b", "B")):
        a = kit.actor(n, parent=outs.e, lsize=.075, plate_at=(0, -.10, -.40), tilt=.45); b = five.seat_board(kit, "made " + w, w, a.e); parts[n] = a; a.board = b
    a = kit.actor("output_push", parent=outs.e, lsize=.075, plate_at=(0, -.10, -.40), tilt=.45); a.chip = five.push_chip(kit, "made push", a.e); parts["output_push"] = a
    # Postgres: the paper goes, one block comes
    block = kit.actor("state_block", lsize=.10, plate_at=(-.16, -.26, -.30), tilt=.45); block.body = kit.empty("body", block.e); brick(block.body); r = kit.rng("s10 sheets"); sheets = []
    for i in range(7):
        o = kit.hidden(kit.box("sheet", .22, .28, .004, kit.RIG, town.PAPER, (0, 0, 0), 0)); sheets.append((o, r.uniform(-.5, .3), r.uniform(-.3, .3), r.uniform(-3, 3), r.uniform(1.0, 1.5)))
        for j in range(5): kit.box("ln", .15 if j % 3 else .10, .010, .002, o, M.INK, (-.01, .09 - j * .04, .004), 0)
        for x in [o, *o.children]: town.no_rim(x)
    # the bot loop asleep, and the five amber beads of M5
    wire = kit.actor("beads"); town.wire("bw", [(-.58, 0, 0), (.58, 0, 0)], .008, wire.e, M.RAIL)
    for x in (-.58, .58): kit.ball("be", .020, wire.e, M.GOLD, (x, 0, 0))
    beads = [kit.hidden(kit.ball("amber bead", .052, kit.RIG, M.BEADA)) for _ in range(5)]; zs = [kit.hidden(kit.text("z", .17, kit.RIG, M.CREAM, rot=(0, 0, 0), depth=.004)) for _ in range(2)]
    for z in zs: z.rotation_mode = "QUATERNION"
    move = five.HeroMove(kit, bot=False); token = five.Token(kit); slip = kit.actor("state rider"); brick(slip.e); tower_line(row)


def brick(parent):
    """The state of the game: one brass block."""
    M = kit.mats; b = kit.box("brick", .25, .17, .13, parent, five.brass(kit), (0, 0, -.065), .016)
    for x in (-.075, 0, .075): kit.box("bg", .010, .174, .134, parent, M.GOLD, (x, 0, -.067), .003)


def tower_line(row):
    """The boards of human pace. They come at the rate that the players offer, and leave at the rate that the test measured."""
    global deliver, queue, hot, hotdial, QN, gap_in, gap_out, start
    V = kit.Vector; F = kit.facts.F; M = kit.mats; QN = 24; gap_out = .6; gap_in = gap_out * F["F16.pace"].value / F["F01"].value; start = row.rows["town_wait"][0] + 1.0
    queue = kit.town_line = town.line("line", QN, [(1.95, -1.95, 0), (1.35, -2.02, 0), (1.12, -1.50, 0), (1.18, -.55, 0)], gap=.30, h=.46); b = kit.board("pattern", table=("AH",)); f = town.fuse(b.e); kit.hidden(f); kit.vis(b.e, False)
    for o in queue.cards: o.data = f.data; o.rotation_mode = "QUATERNION"
    m = M.mat("hot", (0, 0, 0), emit=(1, .05, .02), es=0); hotdial = M.dial(m); hot = [kit.hidden(kit.ring("hot", r, w, kit.RIG, m, (2.7, -1.2, z), n=64)) for r, w, z in ((.60, .016, .02), (.475, .016, 1.265), (.445, .012, .655))]
    src = kit.port("realtime"); deliver = [kit.paths.Trip(src, kit.port(p) + V(ASIDE if p == "phoneB" else (0, 0, 0)), t0=0, t1=1) for p in ("phoneB", "phoneA")]


def pose(t):
    sg, sm, outb, inc, lerp = kit.seg, kit.sm, kit.outb, kit.inc, kit.lerp; V = kit.Vector; row = kit.s
    op = sm(sg(t, 1.6, 2.9)) * (1 - sm(sg(t, 39.6, 41.0))); low = sm(sg(t, 11.6, 13.0)) * (1 - sm(sg(t, 17.6, 18.8))) + sm(sg(t, 23.2, 24.4)) * (1 - sm(sg(t, 30.8, 32.2))); dim = kit.span(t, 8.0, 11.8, .8, .6)
    kit.stage(t, light=dict(key=1 - .30 * dim, fill=1 - .4 * dim, cool=1 - .25 * dim), **five.lid(kit, op, low, t)); v = kit.keyed(t, K); kit.look(*v); [x.pose(t, v[4]) for x in shade]; kit.dress(5 if t < move.commit else 6)
    other.put(); sign.put(s=1 - sm(sg(t, 26.0, 26.4)) * (1 - sm(sg(t, 31.0, 31.5))))          # the second number stands there
    hero_on = move.t0 - .3 < t < 31.0
    if op > .02: felt.put()
    if op > .02 and not hero_on and not 5.2 < t < 12.6 and not 18 < t < 24 and t < 31: seed.put(STAND, (0, 0, 0), SEED)
    if 1.5 < t < 41.0: tables(t)
    if 5.2 < t < 12.6: one_pass(t)
    if 11.8 < t < 18.8: drum(t)
    if 17.8 < t < 24.6: asleep(t)
    if hero_on:
        move.pose(t, STAND, 30.6, riders)
        for i in range(3): kit.town("bells").ring(i, five.strike(kit, t, [move.ring]))
    if t >= 31.0: waiting(t)


def tables(t):
    """The paper table folds and leaves; the brass one unfolds and stays."""
    sg, sm, inc = kit.seg, kit.sm, kit.inc; V = kit.Vector; a = kit.s.marks["brass_unfolds"]; at = V(TABLE)
    if t < a + .1:
        x = sm(sg(t, 2.9, 3.6)); y = inc(sg(t, 3.5, 4.0)); paper.a.put(at + V((1.5 * y, .5 * y, .9 * y)), (0, .9 * y, 0), (1 - .5 * y,) * 3); paper.fold(1 - x)
    if t > a - .35: brass.a.put(at + V((0, -.03, .5 * (1 - sm(sg(t, a - .35, a + .05))))), (0, 0, TAU * .5 * (1 - sm(sg(t, a - .35, a + .15)))), kit.outb(sg(t, a - .35, a)) * (1 - sm(sg(t, 40.2, 40.9))) * 1.2); brass.fold(sg(t, a, a + 1.0))


def one_pass(t):
    """The card goes into the kernel; the table in front of it changes; four things come out together."""
    sg, sm, outb, inc, lerp, V = kit.seg, kit.sm, kit.outb, kit.inc, kit.lerp, kit.Vector; row = kit.s; first = row.marks["outputs"]; gone = row.rows["state"][0] - .7
    turn, sq = five.work(kit, t, 8.1, first - .15); seed.put(STAND, (0, 0, turn), tuple(SEED * x for x in sq))
    hold = V((-.92, -.20, 1.22))
    if t < 7.4: x = sm(sg(t, 5.3, 6.4)); kit.face(hero, V((-1.75, -.95, 1.15)).lerp(hold, x) + V((0, 0, .05 * kit.bump(x) + .015 * math.sin(t * 2.4))), (0, TAU * x, .05 * math.sin(t * 1.7)), .62)
    elif t < 8.2: x = sm(sg(t, 7.4, 8.15)); kit.face(hero, hold.lerp(V(STAND) + V((0, -.23, .17)), x) + V((0, 0, .18 * kit.bump(x))), (0, 0, 0), .62 * lerp(1, .10, inc(x)))
    if t > first - .1:
        outs.put(); mouth = V(STAND) + V((0, -.24, .22))
        for i, (n, a) in enumerate(parts.items()):
            x = sg(t, first - .12 + .3 * i, first + .26 + .3 * i); y = sg(t, gone + .08 * i, gone + .85 + .08 * i); p = mouth.lerp(V((PLACES[n], -.12, ROW_Z)), sm(x)) + V((0, 0, .22 * kit.bump(x) + .010 * math.sin(t * 2 + i)))
            s = max(0, outb(x)) * (1 - (inc(sg(y, .6, 1)) if n == "output_state" else sm(sg(y, 0, .5))))
            if y > 0: p = p.lerp(V((2.1, -.5, 1.40)), inc(y)) + V((0, -.30, .0)) * kit.bump(y)
            a.put(p, (0, 0, 0), s, x > 0 and s > 0)
            if n in ("output_a", "output_b"): tilt(a.board.e, .62)
            elif n == "output_push": tilt(a.chip.e, 1.0); kit.vis(a.chip.e, True)
            else: a.e.rotation_euler = (.15, .08 * math.sin(t * 1.3), .35)


def tilt(e, s):
    """A part of an output turns its face up to the camera; its plate stays level."""
    e.location = (0, 0, 0); e.rotation_quaternion = kit.Euler((math.radians(62), 0, 0)).to_quaternion(); e.scale = (s, s, s); kit.vis(e, True)


def drum(t):
    """The drawer "games": the paper leaves, and one brass block goes in."""
    sg, sm, outb, inc, lerp, V = kit.seg, kit.sm, kit.outb, kit.inc, kit.lerp, kit.Vector; pg = kit.town("postgres"); land = 14.0; pull = sm(sg(t, 12.5, 13.1)) * (1 - sm(sg(t, 15.9, 16.5))); pg.drawer(DRAWER, pull * 1.15)
    a = pg.slots[DRAWER][0]; at = pg.drawer_at(DRAWER, 1.15) + V((-math.sin(a) * .13, math.cos(a) * .13, .065))
    for i, (o, dx, dy, spin, w) in enumerate(sheets):
        x = sg(t, 12.75 + .11 * i, 12.75 + .11 * i + w); on = 0 < x < 1; kit.vis(o, on)
        if on: o.location = at + V(((dx - .7) * x, (dy - .6) * x, 1.5 * x ** .8 - .2 * x * x)); o.rotation_euler = (.5 * x + .5 * math.sin(x * 6 + i), .5 * math.sin(x * 5 + dx * 9), a + spin * x); s = outb(sg(x, 0, .15)) * (1 - inc(sg(x, .7, 1))); o.scale = (max(s, 1e-3),) * 3
    x = sg(t, 12.6, land); q = 1 - .10 * math.exp(-(t - land) * 10) * math.cos((t - land) * 22) if t > land else 1; down = sm(sg(t, 15.3, 15.8)); p = V((2.1, -.4, 1.5)).lerp(at, sm(x)) + V((0, 0, .45 * (1 - x) * kit.bump(x))); slide = V((-math.sin(a), math.cos(a), 0)) * .30 * sm(sg(t, 15.9, 16.5))
    if 12.6 < t < 16.45: block.put(p + slide + V((0, 0, -.09 * down)), (0, 0, 0)); block.body.rotation_euler = (0, 0, a + TAU * (1 - sm(x))); block.body.scale = (1 / q ** .5, 1 / q ** .5, q * (1 - .5 * down))
    pg.glow(kit.span(t, land, 17.6, .2, .6) * .6)


def asleep(t):
    """The bot loop lies asleep by the table. The kernel says no, and four of the five amber trips fall off the wire."""
    sg, sm, outb, inc, lerp, V = kit.seg, kit.sm, kit.outb, kit.inc, kit.lerp, kit.Vector; fall = kit.s.marks["beads_fall"]; home = V((.49, .16, DESK + .035)); s = outb(sg(t, 17.9, 18.4)) * (1 - sm(sg(t, 24.0, 24.5)))
    look = .55 * kit.span(t, 19.0, 20.5, .35, .4); no = .30 * kit.span(t, 19.3, 20.2, .15, .2) * math.sin((t - 19.3) * 14); seed.put(STAND, (0, 0, look + no), SEED)
    b = 1 + .035 * math.sin(t * 2.2); token.a.put(home, s=(1.15 * s, 1.15 * s, 1.15 * s * b)); token.a.e.rotation_quaternion = kit.Euler((.42, 0, .25)).to_quaternion(); token.eyes(False)
    for i, z in enumerate(zs):
        x = (t * .45 + i * .5) % 1; kit.face(z, home + V((.10 + .10 * x, 0, .20 + .42 * x)), (0, 0, .2), s * (.55 + .7 * x) * kit.bump(x) ** .5)
    W = V((0, -.35, 2.06)); on = outb(sg(t, 18.4, 18.9)) * (1 - sm(sg(t, 23.4, 23.9))); wire.put(W, (0, 0, 0), on)
    for i, o in enumerate(beads):
        x0 = (-.44, -.22, 0, .22, .44)[i]; p = W + V((x0, 0, 0)); y = t - fall - .10 * (4 - i); g = outb(sg(t, 18.6 + .08 * i, 19.0 + .08 * i)) * (1 - sm(sg(t, 23.4, 23.9)))
        if i > 0 and y > 0:
            # A bead drops to the felt, jumps twice, and rolls over the rim to the floor.
            z0, floor, T = W.z, DESK + .078, 0; T = math.sqrt((z0 - floor) / 2.8); roll = max(0, y - T)
            if y < T: p.z = z0 - 2.8 * y * y
            else:
                u = roll; h = .26 * kit.bump(u / .42) if u < .42 else .09 * kit.bump((u - .42) / .26) if u < .68 else 0; p.x += (.50 + .22 * i) * u * (1 if i > 1 else -1.2); p.y -= .42 * u; p.z = floor + h; r = math.hypot(p.x, p.y)
                if r > .84: q = (r - .84) / .75; p.z -= 3.4 * q * q
            g *= 1 - inc(sg(y, 1.5, 1.9))
        kit.vis(o, g > .01); o.location = p; o.scale = (max(g, 1e-3),) * 3


def riders(t, save):
    """With the commit of M6 goes the one brass block."""
    x = (t - save.t0) / (save.t1 - save.t0); sm = kit.sm
    if .02 < x < .52: slip.put(save.path.at(sm(max(0, x - .045) * 2)) + kit.Vector((0, 0, -.02)), (.3, 0, .4 + x * 6), .95 * kit.outb(kit.seg(x, .02, .10)) * (1 - kit.inc(kit.seg(x, .43, .51))))


def waiting(t):
    """The function is quick, and the boards stand in a line at the tower. A board comes each gap_in seconds and leaves each gap_out seconds."""
    sg, sm, outb, inc, lerp, V = kit.seg, kit.sm, kit.outb, kit.inc, kit.lerp, kit.Vector; row = kit.s; end = row.rows["town_wait"][1]; fade = sm(sg(t, end - .1, end + .6)); bob = 0.0; first = 6; on = (1 - fade) * sm(sg(t, 31.0, 31.6))
    if t < 41.0:
        for i in range(60): y = t - (31.2 + i * gap_in) + .62; bob += .05 * kit.bump(y / .3) if 0 < y < .3 and t < end else 0
        seed.put(V(STAND) + V((0, 0, bob)), (0, 0, 0), SEED)
    if on <= .01 and t > 40.4: return
    queue.put(); out = sum(sm(sg(t, start - .6 + gap_out * i, start - .6 + gap_out * i + .3)) for i in range(30)); bells = kit.town("bells"); hit = [[], [], []]
    for i, o in enumerate(queue.cards):
        come = 31.2 + (i - first) * gap_in - .55; go = start - .6 + gap_out * i + .05; s = .52 * on
        if i < first: s *= outb(sg(t, 31.0 + .08 * i, 31.4 + .08 * i))
        if t < come and i >= first or t > go + .75 or come > end: kit.vis(o, False); continue
        p, a = queue.at(max(0, i - out) * queue.gap); p = p + V((0, 0, queue.h + .012 * math.sin(t * 2.2 + i)))
        if t > go: x = sg(t, go, go + .75); p = deliver[i % 2].path.at(sm(x)).lerp(p, 1 - sm(sg(x, 0, .3))); s *= 1 - inc(sg(x, .8, 1))
        elif i >= first and t < come + .6: x = sg(t, come, come + .6); p = V((.25, -.55, 1.5)).lerp(p, sm(x)) + V((0, 0, .5 * kit.bump(x))); s *= outb(sg(x, 0, .3))
        kit.face(o, p, (0, 0, 0), s)
    B = kit.phone("B"); y = sm(sg(t, 31.0, 32.3)) * (1 - sm(sg(t, 38.3, 39.3))); B.put(B.loc + V(ASIDE) * y, s=1 - .15 * y)
    for who in "AB":
        T = [start + .2 + gap_out * i for i in range("BA".index(who), QN, 2)]; kit.phone(who).show(glow=on * .5 * max([math.exp(-(t - x) * 4) for x in T if t >= x] or [0]))
    for i in range(30):
        x = start - .6 + gap_out * i
        if x < end: hit[(1, 0, 2)[i % 3]].append(x)
    for i in range(3): bells.ring(i, five.strike(kit, t, hit[i]))
    hotdial.default_value = on * (2.2 + 1.3 * math.sin(t * 5)); [kit.vis(o, True) for o in hot]
