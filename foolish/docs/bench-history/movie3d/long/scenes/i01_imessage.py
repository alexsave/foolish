"""I01, an interlude: the same card game in iMessage. There is no server of ours. A move is its place in the list of next moves, and a wheel holds it.
The 81 wheels of one real game shut into one number of 92 digits; the link holds it, Apple carries it, and the kernel in phone B plays the game again.
The wheels, the boards, the number and the link are in game_i01.py: the real kernel made them. Places are rig units."""
import math

import game_i01 as game
from mathutils import Euler, Quaternion, Vector

from kit import machine, mesh, props, state
from kit.cards import small

ID = "I01"
V = Vector
TAU = math.tau
W, H, DEEP, SIZE = .92, 1.62, .40, 1.25             # the glass case of a phone (the one of S16), and its scale
SPOT = {"A": V((-4.3, -.5, 0)), "B": V((4.3, -.5, 0))}
MEET = {"A": V((-.78, -.6, 0)), "B": V((.78, -.6, 0))}      # at the end the two phones stand side by side
NEAR = 3.15                                          # the phones stand at this x in the first shot, and then make place for the row of wheels
YAW = {"A": math.radians(13), "B": math.radians(-13)}
N = len(game.WHEELS)
PITCH, THICK, R = .108, .026, .37                   # the row of wheels: the space between two wheels shows the parts of the next one
TURN = math.radians(50)                             # the row stands at this angle, its first wheel toward the viewer; it turns square when the number comes out
SHUT = .0070                                        # the pitch of the wheels when the row is shut: all 81 make one drum
LAID, AXIS = V((0, -1.4, 0)), .60                    # the place of the row, and the height of its axle
LINE = math.radians(62)                             # the line of the choices: this turn from the top toward the viewer, so it looks at the camera
DIAL, DIAL_S = V((-.02, -1.4, 1.22)), 1.84           # the wheel of move 10 alone, with its face to the viewer
MENU = V((-2.10, -1.25, 1.78))                      # the first sign of the list
STEP = .37
MINI, MINI_S = V((2.60, -1.35, 0)), .23             # the row again, in front of phone B
BLOCKS = 2.42                                        # the scale of the byte blocks
BUBBLE, BIG = V((0, -1.2, 1.34)), 1.16


def home(i): return (i - (N - 1) / 2) * PITCH


def on_axle(x, back=0.0, up=0.0):
    """The place in rig units of a point x along the turned row."""
    return LAID + Euler((0, 0, TURN)).to_matrix() @ V((x, back, AXIS + up))


def sectors(i):
    """(the first notch, the notches, all notches) of the choice of wheel i."""
    _, _, w, total, start, _ = game.WHEELS[i]
    return start, w, total


def middle(i):
    """The turn from the top of the wheel to the middle of its choice."""
    a, w, n = sectors(i)
    return (a + w / 2) / n * TAU


def wheel_mesh(name, n, parts, gap=.030, rim=None):
    """A wheel with its axis on x. n notches; parts = [(first notch, notches, slot)]. Each part is one raised piece of the rim and of both faces, over a dark core.
    rim = (first notch, notches, slot): a band that stands out of the edge over one part."""
    P, F, M = [], [], []
    h, c = THICK / 2, .010
    prof = [(-h, R * .30), (-h, R - c), (-h + c, R), (h - c, R), (h, R - c), (h, R * .30)]
    at = lambda x, r, a: (x, -r * math.sin(a), r * math.cos(a))
    k = max(2, math.ceil(72 / n))
    band = [(-h * .6, R - .004), (-h * .6, R + .024), (h * .6, R + .024), (h * .6, R - .004)]        # the gold rim over the played part
    for first, count, slot, prof in [(a, b, c, prof) for a, b, c in parts] + ([(rim[0], rim[1], rim[2], band)] if rim else []):
        for j in (first,):          # one part is one piece: the gap is only between two parts
            a0, a1 = (j + .5 * gap * min(n, 8) / 8) / n * TAU, (j + count - .5 * gap * min(n, 8) / 8) / n * TAU
            k = max(2, math.ceil(72 * count / n)); b = len(P); L = len(prof)
            for q in range(k + 1):
                a = a0 + (a1 - a0) * q / k
                P += [at(x, r, a) for x, r in prof]
            for q in range(k):
                for s in range(L - 1): F.append((b + q * L + s, b + q * L + s + 1, b + (q + 1) * L + s + 1, b + (q + 1) * L + s)); M.append(slot)
            for q in (0, k): F.append(tuple(b + q * L + s for s in range(L))); M.append(slot)
    b = len(P); core = [(-h + .006, .02), (-h + .006, R * .94), (h - .006, R * .94), (h - .006, .02)]; k = 40        # the core shows in the grooves between the notches
    for q in range(k): P += [at(x, r, q / k * TAU) for x, r in core]
    for q in range(k):
        for s in range(3): F.append((b + q * 4 + s, b + q * 4 + s + 1, b + (q + 1) % k * 4 + s + 1, b + (q + 1) % k * 4 + s)); M.append(0)
    me = mesh.D.meshes.new(name); me.from_pydata(P, [], F); me.polygons.foreach_set("material_index", M); me.update()
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    return me


class Glass:
    """A phone as a glass case: the board hangs in it and the kernel stands in it, as in S16."""
    def __init__(self, who):
        m = kit.mats; self.who = who
        a = self.a = kit.actor("glass" + who, SPOT[who], centre=(0, 0, H / 2), rot=(0, 0, YAW[who]), guard=True); e = a.e
        kit.box("gb", W + .10, DEEP + .08, .085, e, m.INK, (0, 0, 0), .025); kit.box("gb2", W + .14, DEEP + .12, .030, e, m.GOLD, (0, 0, 0), .012)
        kit.box("gt", W + .04, DEEP + .04, .045, e, m.INK, (0, 0, H + .02), .02); kit.box("gt2", W + .07, DEEP + .07, .016, e, m.GOLD, (0, 0, H + .02), .006)
        for x in (-W / 2, W / 2):
            for y in (-DEEP / 2, DEEP / 2): kit.lathe("gc", [(.020, .08), (.020, H + .02)], e, [m.GOLD], (x, y, 0), 16)
        pane = kit.glass("case glass", color=(.55, .75, 1), alpha=.07)
        for sx, sy, x, y in ((W - .03, .008, 0, -DEEP / 2), (.008, DEEP - .03, -W / 2, 0), (.008, DEEP - .03, W / 2, 0)): kit.box("gp", sx, sy, H - .07, e, pane, (x, y, .085), 0)
        b = self.board = kit.empty("board" + who, e); b.location = (0, .13, 1.02); b.rotation_euler = (math.pi / 2 - .06, 0, 0); kit.name("board" + who, b)
        kit.box("cf", W - .04, 1.07, .03, b, m.GOLD, (0, 0, -.034), .012); kit.box("cg", W - .09, 1.02, .03, b, m.FELT, (0, 0, -.026), .008)
        kit.text("PLAYER " + who, .095, b, m.LABEL, (0, .440, .004), (0, 0, 0), depth=.004)
        for c in [r + q for r in "6789TJQKA" for q in "SHDC"] + [None]: small(c)        # the whole deck now: a pose may show any card
        self.slots = [kit.hidden(mesh.obj("sc", small("AH"), b)) for _ in range(34)]
        s = self.seed = props.Seed("kernel" + who); s.e.parent = e; s.parent = e; s.e.location = s.loc = V((0, -.045, .10)); state.HIDDEN.discard(s.e.name)
        self.ring = kit.hidden(kit.ring("kg", .20, .008, e, m.GLOW, (0, -.045, .16)))

    def put(self, p, yaw, lift=0.0):
        self.p, self.yaw = p + V((0, 0, lift)), yaw
        self.a.put(self.p, (0, 0, yaw), SIZE)

    def at(self, x, y, z=.02):
        """A place on the board in rig units."""
        return self.p + Euler((0, 0, self.yaw)).to_matrix() @ ((V((0, .13, 1.02)) + Euler((math.pi / 2 - .06, 0, 0)).to_matrix() @ V((x, y, z))) * SIZE)

    def face(self): return (Euler((0, 0, self.yaw)).to_matrix() @ Euler((math.pi / 2 - .06, 0, 0)).to_matrix()).to_quaternion()

    def show(self, n, pop=1.0, hide=None):
        """The board after move n of the game, from the seat of this phone. pop is the size of the newest card of the table; hide is a card that is in the air."""
        hands, table = game.BOARDS[n][:2], game.BOARDS[n][2]
        own, other = (hands[0], len(hands[1])) if self.who == "A" else (hands[1], len(hands[0]))
        it = iter(self.slots); i = 0
        def lay(c, x, y, s, turn=0.0):
            nonlocal i
            o = next(it); o.data = small(c); o.location = (x, y, .010 + i * .0035); o.rotation_euler = (0, 0, turn); o.scale = (s, s, s); kit.vis(o, True); i += 1
        k = len(own); dx = min(.125, .66 / max(1, k - 1))
        for j, c in enumerate(own):
            if c != hide: lay(c, (j - (k - 1) / 2) * dx, -.330, .95)
        dx = min(.09, .60 / max(1, other - 1))
        for j in range(other): lay(None, (j - (other - 1) / 2) * dx, .285, .62)
        k = len(table); s = 1.12 if k < 3 else .92 if k == 3 else .70; dx = {1: 0, 2: .36, 3: .26}.get(k, .80 / max(k, 1)); dx = min(dx, .78 / max(1, k))
        for j, c in enumerate(table):
            a, _, b = c.partition("/"); x = (j - (k - 1) / 2) * dx; last = pop if j == k - 1 else 1
            if a != hide: lay(a, x, -.010, s * (last if not b else 1))
            if b: lay(b, x + .035 * s, -.045, s * last, -.16)

    def think(self, t, t0, dur=.9):
        """A ring of light goes up round the kernel: it works."""
        x = (t - t0) / dur
        if 0 < x < 1: kit.vis(self.ring, True); self.ring.location.z = .14 + .46 * x; q = 1 + .2 * math.sin(math.pi * x); self.ring.scale = (q, q, q)


def sign(words, size, parent=None, chip=None):
    """A dark plate with gold words that a pose places; chip is the material of the small square at its left. Returns (root, half of its width)."""
    m = kit.mats; e = kit.hidden(kit.empty("sign " + words[:24], parent or kit.RIG)); e.rotation_mode = "QUATERNION"
    o = kit.text(words, size, e, m.LABEL, (0, 0, .012), (0, 0, 0), depth=.003); w = mesh.width(o); c = size * 1.35 if chip else 0
    o.location.x = c / 2; h = size * 1.75; x = w + c + size * .9
    kit.box("sg", x + .030, h + .030, .016, e, m.GOLD, (0, 0, -.022), .006); kit.box("si", x, h, .018, e, m.INK, (0, 0, -.018), .006)
    if chip: kit.box("sq", size * .85, size * .85, .020, e, chip, (-x / 2 + size * .85, 0, .0), .005)
    state.LABELS.append((o, words, e)); return e, x / 2


def build(k):
    global kit, mk, phone, ring, carrier, row, wheels, w10, posts, cursor, dial, pieces, colours, pointer, menu, ace, strip, digits, cubes, head, bubble, lines, signs, strip_plate
    kit = k; mk = kit.s.marks; m = kit.mats
    phone = {w: Glass(w) for w in "AB"}
    r = kit.actor("no_server", (0, 0, 0), centre=(0, 0, .02)); ring = r; kit.ring("nsr", .57, .016, r.e, m.GOLD, (0, 0, .016), n=96)
    a = carrier = kit.actor("carrier", (0, 2.1, 0), centre=(0, 0, .6))
    kit.box("cb", 1.6, 1.0, 1.2, a.e, m.INK, (0, 0, .03), .07); kit.box("cb2", 1.68, 1.08, .05, a.e, m.GOLD, (0, 0, 0), .02); kit.box("cb3", 1.66, 1.06, .04, a.e, m.GOLD, (0, 0, 1.20), .015)
    for x in (-.80, .80):
        for y in (-.50, .50): kit.lathe("cp", [(.035, 0), (.035, 1.22)], a.e, [m.GOLD], (x, y, 0), 16)
    for x in (-.80, .80): kit.box("cs", .03, .72, .40, a.e, m.GOLD, (x, 0, .44), .012); kit.box("ch", .035, .64, .32, a.e, m.mat("slot", (.001, .001, .001), 0, .9), (x, 0, .48), 0)

    # ---- the row: 81 wheels on one axle between two posts; the gold part of a wheel is the choice of its move
    row = kit.hidden(kit.empty("row", kit.RIG)); kit.name("wheels", row); wide = home(N - 1) + .16
    choice = m.mat("choice", (1, .58, .13), 1, .22, emit=(1, .46, .07), es=.25)         # a gold rim marks the played part; a part has the colour of its place in the list
    colours = [m.mat("part green", (.03, .30, .10), 0, .3, .6), m.mat("part red", (.52, .012, .006), 0, .3, .6), m.mat("part blue", (.012, .10, .50), 0, .3, .6), m.mat("part cream", (.86, .72, .46), 0, .45, .3)]
    wheels = []
    for i in range(N):
        chosen = game.WHEELS[i][0] - 1; parts = []; at = 0
        for j, w in enumerate(game.PARTS[i]):
            if j == chosen: rim = (at, w, 5)
            parts.append((at, w, 1 + j % 4)); at += w
        wheels.append(mesh.obj(f"wheel {i + 1}", wheel_mesh(f"wheel {i + 1}", at, parts, rim=rim), row, [m.INK, *colours, choice], (home(i), 0, AXIS)))
    w10 = wheels[9]
    o = kit.lathe("axle", [(.014, -wide), (.014, wide)], row, [m.GOLD], n=16); o.rotation_euler = (0, math.pi / 2, 0); o.location = (0, 0, AXIS)
    posts = []
    for x in (-wide, wide):
        p = kit.empty("post", row); p.location = (x, 0, 0); posts.append(p)
        kit.lathe("pf", [(1e-4, 0), (.15, 0), (.15, .03), (.05, .06), (.035, .12), (.035, AXIS - .05), (1e-4, AXIS - .05)], p, [m.GOLD], n=32); kit.ball("pb", .062, p, m.GOLD, (0, 0, AXIS))
    cursor = kit.hidden(kit.ring("cur", R * 1.22, .022, row, m.GLOW, (0, 0, AXIS), (0, math.pi / 2, 0), 64))

    # ---- the wheel of move 10 alone, with a colour for each of its four parts
    dial = kit.hidden(kit.empty("wheel10", kit.RIG)); dial.rotation_mode = "QUATERNION"; kit.name("wheel10", dial); pieces = []; s = 0
    for j, (words, w) in enumerate(game.MENU_10):
        p = mesh.obj("part", wheel_mesh(f"part {j}", 8, [(s, w, 1)], gap=.045, rim=(s, w, 2) if j == 0 else None), dial, [m.INK, colours[j], choice]); pieces.append((p, (s + w / 2) / 8 * TAU)); s += w
    pointer = kit.hidden(kit.empty("pointer", kit.RIG)); o = kit.lathe("pt", [(1e-4, 0), (.085, .19), (.085, .22), (1e-4, .22)], pointer, [m.GLOW], n=4, smooth=False); o.scale = (1, .45, 1); kit.name("pointer", pointer)

    # ---- the list that the kernel sends up
    top = kit.hidden(kit.empty("menu", kit.RIG)); kit.name("menu", top); menu = []
    for j, (words, _) in enumerate(game.MENU_10): menu.append(sign(words, .165, top, colours[j]))
    half = max(x for _, x in menu)
    menu = [(e, x, MENU + V((x - half, 0, -STEP * j))) for j, (e, x) in enumerate(menu)]
    ace = kit.card("AH", "ace10")

    # ---- the number on a strip, in two lines
    n = len(game.NUMBER) // 2; strip = kit.hidden(kit.empty("number", kit.RIG)); kit.name("number", strip); strip.location = LAID + V((0, 0, AXIS)); strip.rotation_euler = (math.pi / 2 - math.radians(24), 0, 0)
    paint = m.mat("digit", (1, .78, .40), .1, .4, emit=(1, .62, .20), es=1.3); wide2 = home(N - 1) * 2
    digits = []; cell = wide2 / n
    plate = kit.empty("strip", strip); plate.location = (-wide2 / 2 - .05, 0, 0); kit.box("sb", wide2 + .10, .97, .03, plate, m.mat("strip", (.010, .008, .008), 0, .75), (wide2 / 2 + .05, 0, -.05), .012); kit.box("sc", wide2 + .16, 1.03, .03, plate, m.GOLD, (wide2 / 2 + .05, 0, -.065), .012); strip_plate = plate
    for j in range(n):
        x = (j + .5 - n / 2) * cell; g = kit.hidden(kit.empty("digit", strip)); g.location = (x, 0, 0)
        for l in (0, 1): kit.text(game.NUMBER[j + l * n], .37, g, paint, (0, .22 - .44 * l, -.012), (0, 0, 0), depth=.006)
        digits.append((g, x))

    # ---- one brass block for each byte: the 38 of the number, and 84 for header and names
    byte = m.mat("i01 byte", (.95, .60, .20), .55, .34, emit=(1, .50, .10), es=.22)
    cubes = kit.blocks("code", plates=False, color=byte); kit.name("code_blocks", cubes.e); head = kit.blocks("head", plates=False, color=byte); kit.name("head_blocks", head.e)

    # ---- the message: a cream slab with a tail, and the whole link on it
    b = bubble = kit.hidden(kit.empty("bubble", kit.RIG)); b.rotation_mode = "QUATERNION"; kit.name("bubble", b); cream = m.mat("bubble", (.90, .78, .55), 0, .5, .3); ink = m.mat("link ink", (.035, .012, .006), 0, .6); red = m.mat("link red", (.42, .02, .01), 0, .6)
    kit.box("bs", 4.9, 1.62, .10, b, cream, (0, 0, -.10), .05).modifiers["b"].segments = 4
    kit.box("bg", 4.98, 1.70, .06, b, m.GOLD, (0, 0, -.12), .04)
    me = mesh.D.meshes.new("tail"); me.from_pydata([(-2.0, -.76, -.10), (-1.35, -.76, -.10), (-2.25, -1.22, -.10), (-2.0, -.76, 0), (-1.35, -.76, 0), (-2.25, -1.22, 0)], [], [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)]); mesh.obj("tail", me, b, [cream])
    url, code = game.LINK; n = math.ceil(len(code) / 4); lines = []
    for j, s in enumerate([url] + [code[i:i + n] for i in range(0, len(code), n)]):
        o = kit.hidden(kit.text(s, .235, b, ink if j else red, (-2.28, .58 - .29 * j, .004), (0, 0, 0), depth=.002, align="LEFT")); x = mesh.width(o); o.scale.x = min(1.0, 4.56 / x); lines.append(o)

    up = lambda w: lambda t: (phone[w].p + V((0, -.25, .33 * SIZE)), (2.3 if w == "A" else -2.3, -.55))
    signs = machine.Signs(kit, at={
        "no_server": (V((0, 0, .03)), (0, 1.15)), "kernelA": up("A"), "kernelB": up("B"), "wheel10": (DIAL + V((.45, -.1, -.45)), (.6, -1.25)),
        "gold_line": (on_axle(home(24), -R * math.sin(LINE), R * math.cos(LINE)), (1.4, 2.3)), "head_blocks": (V((2.6, -1.75, .15)), (1.6, 1.5)), "bubble": (BUBBLE + V((1.8, 0, .85)), (1.6, .75)), "carrier": (V((0, 1.55, .75)), (0, 1.75))},
        until={"kernelA": 7.4, "kernelB": 7.4, "wheel10": 19.2, "head_blocks": 39.6, "bubble": 41.5, "gold_line": 28.4})


# ---------------------------------------------------------------- the row
def front(t):
    """How far the row is shut: the number of wheels that are still at home, 81 to 0."""
    return N * (1 - kit.smer(kit.seg(t, mk["shut"], mk["print"] - .15)))


def square(t):
    """The angle of the row: it turns square to the viewer while the number comes out."""
    return TURN * (1 - kit.smer(kit.seg(t, mk["print"], mk["printed"])))


def put_row(t):
    """The wheels come up, turn to their choices, and shut like a telescope. Returns nothing; sets every wheel of this frame."""
    sm, seg, outb = kit.sm, kit.seg, kit.outb
    f = front(t); slide = kit.smer(seg(t, mk["print"], mk["printed"])) * (home(N - 1) - home(0)); slide_out = 1 - sm(seg(t, mk["printed"], mk["printed"] + .35))
    kit.vis(row, True); row.rotation_euler = (0, 0, square(t)); row.location = LAID + V((0, 0, AXIS * (1 - slide_out))); row.scale = (1, max(1e-3, slide_out), max(1e-3, slide_out))
    for i, o in enumerate(wheels):
        c = middle(i); u = outb(seg(t, mk["up"] + .0175 * i, mk["up"] + .0175 * i + .38)); a = kit.smer(seg(t, mk["align"] + .0125 * i, mk["align"] + .0125 * i + .75))
        o.rotation_euler = (LINE - c - (1 - a) * (1.3 + 2.6 * ((i * 37) % N) / N), 0, 0)
        if i == 9: kit.vis(o, t >= mk["up"] + .75); u = 1; o.rotation_euler = (LINE - c, 0, 0)
        x, q = lie(i, f); o.location = (x + slide, 0, AXIS); o.scale = (q, max(u, 1e-3), max(u, 1e-3))
        if i != 9 and u < 2e-3: kit.vis(o, False)
    for p in posts: s = outb(seg(t, mk["up"] - .3, mk["up"] + .1)); kit.grow(p, s)


def lie(i, f):
    """Where wheel i is on the axle, and its thickness, when f wheels are still at home. The others are thin slices behind the front one, so all 81 make a drum."""
    k = max(f - 1, 0.0); d = i - k
    return (home(i), 1.0) if d <= 0 else (home(k) + SHUT * d, kit.lerp(1.0, SHUT / THICK, kit.sm(d)))


def again(t, v):
    """The row in front of phone B: it opens from the drum, and a ring of light goes to the wheel of the move that the kernel plays."""
    s = MINI_S * kit.outb(kit.seg(t, mk["opens"], mk["opens"] + .4)) * (1 - kit.sm(kit.seg(t, mk["meet"], mk["meet"] + .4)))
    if s < 1e-3: return
    kit.vis(row, True); row.location = MINI; row.rotation_euler = (0, 0, TURN); row.scale = (s, s, s); f = N * kit.smer(kit.seg(t, mk["opens"] + .2, mk["opens"] + 1.4))
    for i, o in enumerate(wheels): x, q = lie(i, f); o.location = (x, 0, AXIS); o.scale = (q, 1, 1); o.rotation_euler = (LINE - middle(i), 0, 0); kit.vis(o, True)
    if v >= .5: cursor.location = (home(min(N, round(v)) - 1), 0, AXIS); kit.vis(cursor, True)


# ---------------------------------------------------------------- the frame
def pose(t):
    sm, seg, smer, outb, lerp, bump = kit.sm, kit.seg, kit.smer, kit.outb, kit.lerp, kit.bump
    spot = kit.span(t, 23.6, 37.6, 1.6, 1.2)          # the light goes down around the row of wheels and the number
    kit.stage(t, dust=False, gain=lerp(.8, .4, spot), light=dict(key=lerp(.95, 1.05, spot), rim=lerp(.9, .6, spot), cool=lerp(.8, .5, spot), fill=lerp(1.15, .8, spot), sheen=lerp(1, .25, spot)))
    az, el, dist, target, mm = kit.keyed(t); near = kit.span(t, 8.0, 41.0, 1.2, 1.2); kit.look(az, el, dist, target, mm, None, lerp(.55, .30, near))
    A, B = phone["A"], phone["B"]

    # ---- the phones: at the end they come together, so that a viewer can compare the two boards
    u = smer(seg(t, mk["meet"], mk["meet"] + 1.5))
    apart = smer(seg(t, 7.6, 9.2))
    for w, p in phone.items():
        q = SPOT[w].copy(); q.x *= lerp(NEAR / abs(q.x), 1, apart); q.x *= 1 + 1.2 * kit.span(t, 23.4, 38.1, 1.8, 1.2) - .16 * kit.span(t, 38.1, 42.6, 1.0, 1.2)       # out of the picture of the row; then near the link, inside the frame
        p.put(q.lerp(MEET[w], u), YAW[w] * (1 - .55 * u), .10 * bump(u))
    if t < mk["ace_down"] + .1: A.show(9, hide="AH" if t >= mk["ace_up"] else None)
    elif t < 28.0: A.show(10)
    else: A.show(N)
    for p in (A, B): p.think(t, 4.6 + .3 * (p is B), 1.1)
    A.think(t, mk["menu"] - .7); A.think(t, mk["chosen"] - .5, .7)

    # ---- the ring on the floor: the place of the server
    if t < 8.6: ring.put(s=1 - sm(seg(t, 8.0, 8.6)))

    # ---- move 10: the ace leaves the hand and waits until the kernel has its place in the list
    if mk["ace_up"] <= t < mk["ace_down"] + .1:
        hand, hover = A.at(-.25, -.330), A.p + V((.10, -.62, 1.92)); s0, s1 = .95 * .17 * SIZE / .46, .86
        up, down = smer(seg(t, mk["ace_up"], mk["ace_up"] + .9)), smer(seg(t, mk["ace_down"] - .65, mk["ace_down"]))
        table = A.at(.18, -.010, .03); p = hand.lerp(hover, up) + V((0, -.25 * bump(up), .012 * math.sin(t * 2.2) * up)); p = p.lerp(table, down)
        s = lerp(lerp(s0, s1, up), 1.12 * .17 * SIZE / .46, down); ace.put(p, s=s); ace.e.rotation_quaternion = A.face().slerp(Euler((math.radians(82), 0, math.radians(-4))).to_quaternion(), up * (1 - down))

    # ---- the list and the wheel of move 10
    gone = 1 - sm(seg(t, 23.1, 23.6)); lit = lambda j: kit.span(t, mk["parts"] + .8 * j, mk["parts"] + .8 * j + .75, .15, .2)
    if mk["menu"] <= t < 23.7:
        src = A.p + V((.1, -.35, .75))
        for j, (e, x, p) in enumerate(menu):
            x = outb(seg(t, mk["menu"] + .35 * j, mk["menu"] + .35 * j + .55)); big = 1 + .10 * lit(j) + (.10 * kit.span(t, mk["chosen"], mk["click"], .2, .5) if j == 0 else 0)
            e.location = src.lerp(p, min(1, x)); e.rotation_quaternion = Euler((math.radians(86), 0, 0)).to_quaternion(); s = max(0, x) * gone * big
            e.scale = (max(s, 1e-3),) * 3; kit.vis(e, s > 2e-3)
        kit.vis(state.NAMED["menu"], True)
    if mk["dial"] <= t < mk["up"] + .75:
        c = pieces[0][1]; turn = -TAU / 16 + (-c + TAU / 16) * 1.0 * outb(seg(t, mk["turn"], mk["click"])); turn += -TAU * smer(seg(t, mk["turn"], mk["click"]))
        dock = smer(seg(t, mk["dock"], mk["up"] + .70)); s = lerp(DIAL_S, 1.0, dock) * outb(seg(t, mk["dial"], mk["dial"] + .5))
        dial.location = DIAL.lerp(on_axle(home(9)), dock) + V((0, 0, .25 * bump(dock))); dial.scale = (max(s, 1e-3),) * 3; kit.vis(dial, s > 2e-3)
        dial.rotation_quaternion = Quaternion((0, 0, 1), lerp(math.pi / 2, TURN, dock)) @ Quaternion((1, 0, 0), lerp(turn, LINE - c, dock) if dock else turn)
        for j, (p, mid) in enumerate(pieces): k = .055 * lit(j); p.location = (0, -math.sin(mid) * k, math.cos(mid) * k)
        g = outb(seg(t, mk["dial"] + .5, mk["dial"] + .9)) * (1 - sm(seg(t, 23.2, 23.5))); pointer.location = DIAL + V((0, 0, R * DIAL_S + .035 + .03 * bump(seg(t, mk["click"] - .1, mk["click"] + .2)))); kit.grow(pointer, g)

    # ---- the row, the number, the bytes
    if mk["up"] - .3 <= t < mk["printed"] + .35: put_row(t)
    if mk["print"] <= t < 38.4:
        x = home(0) + smer(seg(t, mk["print"], mk["printed"])) * (home(N - 1) - home(0)); end = 1 - sm(seg(t, 37.5, 38.1)); kit.vis(strip, end > 2e-3); strip.scale = (max(end, 1e-3),) * 3
        strip.rotation_euler = (math.pi / 2 - math.radians(24), 0, square(t)); strip.location = LAID + V((0, -.5 * (1 - end), lerp(.1, AXIS, end)))
        full = home(N - 1) - home(0); strip_plate.scale = (max(1e-3, (x - home(0)) / full), 1, 1)
        for g, gx in digits: kit.vis(g, x > gx + .04)
    if mk["blocks"] <= t < 40.6:
        into = lambda j, n: sm(seg(t, mk["bubble"] + .2 + .55 * j / n, mk["bubble"] + .65 + .55 * j / n))
        for a, y, t0, cols in ((cubes, -2.02, mk["blocks"], 38), (head, -1.84, mk["head"], 42)):
            if t < t0: continue
            a.put(V((0, y, 0)), s=BLOCKS); n = len(a.homes); step = a.SIDE + a.GAP
            for j in range(n):
                q = V(((j % cols - (cols - 1) / 2) * step, (j // cols) * step, 0)); d = .04 if n == 38 else .012; x = seg(t, t0 + d * j, t0 + d * j + .35)
                v = into(j, n); to = (BUBBLE - V((0, y, 0))) / BLOCKS + V((q.x * .7, .06, (j % 5 - 2) * .06)); q = q + V((0, 0, .6 * (1 - x) ** 2)); a.put_byte(j, q.lerp(to, v), 0 if x <= 0 or v > .98 else 1 - .6 * v)

    # ---- the message: to phone A, through the closed box, to phone B
    if mk["bubble"] <= t < mk["opens"] + .35: message(t)
    if 41.6 <= t < 47.7: carrier.put(s=outb(seg(t, 41.7, 42.2)) * (1 - sm(seg(t, 47.2, 47.7))))

    # ---- phone B plays the game again. v is the number at the right (hudplan.number), so the two show the same move
    if t < mk["opens"]: B.show(9)
    else:
        v = N * kit.outc(seg(t, mk["replay"], mk["replay"] + 4.9)); n = math.floor(v + .5); B.show(n, outb(min(1, .55 + (v + .5 - n)) if n < N else 1)); again(t, v)
        w = kit.span(t, mk["replay"], mk["replay"] + 4.9, .3, .5); B.seed.e.rotation_euler = (0, 0, .10 * math.sin(v * 1.2) * w); B.seed.e.location = B.seed.loc + V((0, 0, .03 * abs(math.sin(v * 1.2)) * w))
        kit.vis(B.ring, w > .01); B.ring.location.z = .15 + .40 * (.5 - .5 * math.cos(v * .8)); B.ring.scale = (1 + .1 * w,) * 3
        if t >= mk["meet"] + .5: B.ring.scale = (1, 1, 1); kit.vis(B.ring, False)
    signs.pose(t)


def message(t):
    sm, seg, smer, outb, lerp, bump = kit.sm, kit.seg, kit.smer, kit.outb, kit.lerp, kit.bump
    small_, a, b = .30, SPOT["A"] + V((.55, -.2, 2.55)), MINI + V((0, 0, .55))
    s = BIG * outb(seg(t, mk["bubble"], mk["bubble"] + .6)); p = BUBBLE.copy(); slot = V((-.95, 2.1, .66)); out = V((.95, 2.1, .66))
    if t >= mk["to_a"]:
        x = smer(seg(t, mk["to_a"], mk["to_box"] - .2)); p = BUBBLE.lerp(a, x) + V((0, 0, .3 * bump(x))); s = lerp(BIG, small_, x)
    if t >= mk["to_box"]:
        x = smer(seg(t, mk["to_box"], mk["to_box"] + 1.1)); p = a.lerp(slot, x) + V((0, 0, .5 * bump(x))); y = seg(t, mk["to_box"] + 1.0, mk["to_box"] + 1.35); p = p + V((.7 * y, 0, 0)); s = small_ * lerp(1, .8, x) * (1 - sm(seg(y, .4, 1)))
    if t >= mk["out"]:
        y = seg(t, mk["out"], mk["out"] + .35); x = smer(seg(t, mk["out"] + .25, mk["at_b"])); p = (out + V((-.7 * (1 - y), 0, 0))).lerp(b, x) + V((0, 0, .7 * bump(x))); s = small_ * .9 * sm(seg(y, 0, .6)) * (1 - sm(seg(t, mk["opens"], mk["opens"] + .3)))
    bubble.location = p; bubble.scale = (max(s, 1e-3),) * 3; bubble.rotation_quaternion = Euler((math.radians(74), 0, 0)).to_quaternion(); kit.vis(bubble, s > 2e-3)
    for j, o in enumerate(lines): kit.vis(o, t > mk["bubble"] + .45 + .16 * j)
