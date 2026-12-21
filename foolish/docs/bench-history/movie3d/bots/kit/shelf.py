"""M20: the crate, the paper sheets, the shelf with its cloths, the side shelf and the six retired toys of B13 and B14.

Make all of these in build(). Every motion is a pure function of its arguments.
Units are metres; each object's origin is the centre of its base on the floor (or on the shelf), x right, y away from the camera, z up.
All words on these props come from the caller (story.py): the crate stencils, the crown word, the matchbox label, the side shelf stencil.
Random values come only from the generator that the caller gives (kit.rng("B13.paper"), kit.rng("B14")).

The toy world tables, the place rulers and the city dolls are BP-A's (worlds.py, citydolls.py): a scene puts them beside these toys."""
import math

import bpy
from mathutils import Vector

from . import state
from .actor import Actor
from .ease import bump, cl, lerp, outb, seg, sm, smer
from .mats import BRASS, CREAM, GOLD, INK, ORANGE, STEEL, WOOD, glass, hexc, mat
from .mesh import ball, box, empty, lathe, obj, ring, text
from .transformer import tube_mesh

D = bpy.data

SLAT = hexc("#8A5A34")
FELT_GREY = hexc("#4A5568")


def _mats(cache={}):
    """The materials of this file, made once."""
    if not cache:
        cache.update(slat=mat("crate slat", SLAT, 0, .6, .15), paper=_paper(), felt=mat("felt grey", FELT_GREY, 0, .9),
                     stencil=mat("stencil cream", hexc("#EFE3C2"), 0, .6), shelf=mat("shelf wood", hexc("#7A4E2C"), 0, .5, .3),
                     mirror=mat("mirror", (.92, .94, .96), 1, .04), grey=mat("plain grey", hexc("#8A8F98"), 0, .55, .3),
                     cloud=mat("cloud", (.9, .9, .95), 0, .8, emit=(.85, .9, 1), es=0), steel=STEEL)
    return cache


def _paper():
    """Cream paper with grey lines, from the UV of the sheet: lines across, with a margin."""
    m = mat("sheet", hexc("#F3E8CF"), 0, .7); nt = m.node_tree; nd, ln = nt.nodes, nt.links
    uv = nd.new("ShaderNodeUVMap"); sp = nd.new("ShaderNodeSeparateXYZ"); ln.new(uv.outputs[0], sp.inputs[0])
    def M(op, a, b=0.0):
        x = nd.new("ShaderNodeMath"); x.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: ln.new(v, x.inputs[i])
        return x.outputs[0]
    line = M("LESS_THAN", M("FRACT", M("MULTIPLY", sp.outputs[1], 14.0)), .16)
    inside = M("MULTIPLY", M("MULTIPLY", M("GREATER_THAN", sp.outputs[0], .12), M("LESS_THAN", sp.outputs[0], .88)), M("MULTIPLY", M("GREATER_THAN", sp.outputs[1], .1), M("LESS_THAN", sp.outputs[1], .86)))
    mix = nd.new("ShaderNodeMix"); mix.data_type = "RGBA"; ln.new(M("MULTIPLY", line, inside), mix.inputs["Factor"])
    mix.inputs["A"].default_value = (*hexc("#F3E8CF"), 1); mix.inputs["B"].default_value = (*hexc("#8C8C8C"), 1)
    ln.new(mix.outputs["Result"], nd["Principled BSDF"].inputs["Base Color"])
    return m


def quad(name, w, h, parent, m):
    """A flat sheet w x h in the XY plane, face up, with UV."""
    me = D.meshes.new(name); x, y = w / 2, h / 2
    me.from_pydata([(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap").data
    for li, c in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))): uv[li].uv = c
    o = obj(name, me, parent, [m]); o.modifiers.new("th", "SOLIDIFY").thickness = .002
    return o


# ---------------------------------------------------------------- the crate
class Crate(Actor):
    """A crate of slats, 0.90 x 0.60 x 0.50, with a lid on a hinge at the back and stencil plates on the front.
    stencils: a list of texts; each one is a plate 0.50 x 0.14, black on cream, with one or two lines ("11 June 2026\\nff0ff3b8").
    The first plate is in the upper half of the front, the second one under it."""
    W, Dp, H = .90, .60, .50

    def __init__(self, key="crate", loc=(0, 0, 0), stencils=(), yaw=0.0):
        super().__init__(key, loc, rot=(0, 0, yaw), port=(0, 0, self.H), centre=(0, 0, self.H / 2), lsize=.12, plate_at=(0, -.40, .70))
        M = _mats(); e = self.e; W, Dp, H = self.W, self.Dp, self.H
        box("crate floor", W, Dp, .03, e, M["slat"], (0, 0, 0), .006)
        for k in range(4):                          # four slats on each side, with gaps
            z = .03 + k * .12
            for sy in (-1, 1): box("crate slat", W, .025, .09, e, M["slat"], (0, sy * (Dp / 2 - .0125), z), .008)
            for sx in (-1, 1): box("crate slat", .025, Dp - .05, .09, e, M["slat"], (sx * (W / 2 - .0125), 0, z), .008)
        for sx in (-1, 1):
            for sy in (-1, 1): box("crate post", .058, .058, H, e, M["slat"], (sx * (W / 2 - .025), sy * (Dp / 2 - .025), 0), .008)
        self.hinge = empty("crate hinge", e); self.hinge.location = (0, Dp / 2, H + .003)
        for k in range(5): box("crate lid", W + .02, Dp / 5 - .01, .025, self.hinge, M["slat"], (0, -Dp + (k + .5) * Dp / 5, 0), .006)
        self.stencils = []
        for k, s in enumerate(stencils):
            p = empty(f"crate stencil {k}", e); p.location = (0, -Dp / 2 - .02, H - .10 - k * .17); p.rotation_euler = (math.pi / 2, 0, 0)
            box("stencil plate", .50, .14, .008, p, M["stencil"], (0, 0, -.008), .003)
            lines = s.split("\n")
            for i, ln in enumerate(lines):
                text(ln, .042 if len(lines) > 1 else .05, p, INK, (0, (.03 - i * .055) if len(lines) > 1 else 0, .004), rot=(0, 0, 0), depth=.002)
            self.stencils.append(state.hidden(p))

    def lid(self, u):
        """0 closed, 1 open: the lid turns back on its hinge by 115 degrees."""
        self.hinge.rotation_euler = (-math.radians(115) * u, 0, 0)

    def stencil(self, k, x):
        """Stencil plate k comes up as a stamp: x is 0 to 1 (give it 0.25 s and outb). Under 0 it is not there."""
        p = self.stencils[k]; s = max(0.0, x)
        state.vis(p, s > 1e-3)
        if s > 1e-3: p.scale = (s, s, s)

    def mouth(self, i=0, n=1):
        """A point inside the crate where sheet i of n comes to rest, in the frame of the crate's parent: a low pile."""
        a = i * 2.39996; r = .10 * math.sqrt((i + .5) / max(n, 1))       # a sheet (half diagonal 0.18) stays inside the slats (0.425 x 0.275)
        p = Vector((r * math.cos(a) * 1.3, r * math.sin(a) * .8, .05 + .004 * i))
        p.rotate(self.rot)
        return self.loc + p


class Papers:
    """n paper sheets, 0.21 x 0.30, that fall along fixed paths. g is the named draw (kit.rng("B13.paper")): each sheet gets
    a side drift, a height of its arc, a flutter rate and a spin, all in metres and turns; the draws do not depend on the frame."""
    W, H = .21, .30

    def __init__(self, g, n=40, parent=None, key="paper"):
        from .world import RIG
        M = _mats(); self.e = state.hidden(empty(key, parent or RIG)); self.n = n
        self.sheets = [quad(f"{key} {i}", self.W, self.H, self.e, M["paper"]) for i in range(n)]
        for s in self.sheets: s.visible_shadow = False; s.rotation_mode = "XYZ"
        self.par = [dict(side=g.uniform(-.35, .35), up=g.uniform(.15, .55), flut=g.uniform(1.6, 2.8), amp=g.uniform(.05, .14),
                         spin=g.uniform(-1.2, 1.2), phase=g.uniform(0, math.tau), tilt=g.uniform(.35, .8), lag=g.uniform(0, .5)) for _ in range(n)]
        state.name(key, self.e)

    def show(self, on=True): state.vis(self.e, on)

    DROP = .9           # the height over its end where a sheet stops its arc and falls straight down, flat
    ARC = .8            # the share of u for the arc; the rest is the straight drop

    def sheet(self, i, start, end, pop, u, face=(math.pi / 2, 0, 0)):
        """Sheet i: pop (0 to 1) is its growth at the start place, where it stands as the paper twin of a part, facing the camera;
        u (0 to 1) is its fall: an arc with a side drift and a flutter from start to a point DROP over end (rig points),
        then a straight drop, flat, into the end place (so it never cuts a wall of the crate). At u = 1 it lies flat at end."""
        s = self.sheets[i]; q = self.par[i]
        if pop <= 1e-3: state.vis(s, False); return
        state.vis(s, True); a, b = Vector(start), Vector(end); over = b + Vector((0, 0, self.DROP))
        r1 = Vector((0, 0, q["spin"] * 2))
        if u < self.ARC:
            v = u / self.ARC; k = sm(v); p = a.lerp(over, k)
            side = Vector((-(over - a).y, (over - a).x, 0)); side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
            w = math.sin(q["phase"] + v * q["flut"] * math.tau) * (1 - v)
            p += side * (q["side"] * bump(v) + q["amp"] * w) + Vector((0, 0, q["up"] * bump(v)))
            r = Vector(face).lerp(r1, smer(v)) + Vector((q["tilt"] * w, .5 * q["tilt"] * w, q["spin"] * k * math.tau * .25 * (1 - k)))
        else:
            v = (u - self.ARC) / (1 - self.ARC); p = over.lerp(b, v * v); r = r1
        s.location = p; s.rotation_euler = tuple(r)
        g = sm(pop); s.scale = (g, g, g)


# ---------------------------------------------------------------- the shelf
class Cloth:
    """A felt cloth 0.60 square that hangs over a toy of height h. lift(u): it lifts 0.5 and slides back off the shelf, where it falls behind it."""
    def __init__(self, name, parent, loc, h, m):
        n = 10; V, F = [], []
        for j in range(n + 1):
            for i in range(n + 1):
                x, y = (i / n - .5) * .60, (j / n - .5) * .60
                ex = max(0, abs(x) - .14) / .16; ey = max(0, abs(y) - .10) / .20
                z = h * (1 - sm(min(1, math.hypot(ex, ey)))) + .006
                V.append((x * (1 - .25 * sm(min(1, math.hypot(ex, ey)))), y * (1 - .25 * sm(min(1, math.hypot(ex, ey)))), z))
        for j in range(n):
            for i in range(n): a = j * (n + 1) + i; F.append((a, a + 1, a + n + 2, a + n + 1))
        me = D.meshes.new(name); me.from_pydata(V, [], F)
        me.polygons.foreach_set("use_smooth", [True] * len(F)); me.update()
        self.e = obj(name, me, parent, [m], loc); self.e.modifiers.new("th", "SOLIDIFY").thickness = .008
        self.loc = Vector(loc)

    def lift(self, u):
        """u runs 0 to 1 in 0.4 s (sm): up 0.5 in the first half, back 0.75 in the second; after it, the cloth lies behind the shelf."""
        if u <= 0: return
        up, back = sm(seg(u, 0, .5)), sm(seg(u, .5, 1))
        self.e.location = self.loc + Vector((0, .75 * back, .5 * up))
        if u >= 1: state.vis(self.e, False)


class Shelf(Actor):
    """The board 6.40 x 0.40 x 0.04 with its top at z 0.90 on four brackets, and six cloths over the toys at the x places xs (in the shelf frame).
    heights: the height of the toy under each cloth. The origin is the middle of the board's front edge at the floor."""
    L, Dp, Z = 6.40, .40, .90

    def __init__(self, key="shelf", loc=(0, 0, 0), xs=(), heights=()):
        super().__init__(key, loc, centre=(0, self.Dp / 2, self.Z), lsize=.12)
        M = _mats(); e = self.e
        box("shelf board", self.L, self.Dp, .04, e, M["shelf"], (0, self.Dp / 2, self.Z - .04), .01)
        for x in (-2.9, -1.0, 1.0, 2.9):
            box("shelf leg", .06, .06, self.Z - .04, e, M["shelf"], (x, self.Dp - .05, 0), .01)
            box("shelf bracket", .05, self.Dp - .06, .05, e, BRASS, (x, self.Dp / 2, self.Z - .10), .01)
        self.cloths = [Cloth(f"cloth {i}", e, (x, self.Dp / 2, self.Z), h, M["felt"]) for i, (x, h) in enumerate(zip(xs, heights))]

    def top(self, x, y=None):
        """A point on the board in the frame of the shelf's parent."""
        return self.loc + Vector((x, self.Dp / 2 if y is None else y, self.Z))


class SideShelf(Actor):
    """The small board 0.6 x 0.3 at z 1.3 on a post, with a stencil (story.py gives the word, as "parked")."""
    def __init__(self, word, key="side shelf", loc=(0, 0, 0)):
        super().__init__(key, loc, centre=(0, 0, 1.3), lsize=.10)
        M = _mats(); e = self.e
        box("side board", .60, .30, .03, e, M["shelf"], (0, 0, 1.27), .008)
        box("side post", .05, .05, 1.27, e, M["shelf"], (0, .08, 0), .008)
        p = empty("side stencil", e); p.location = (0, -.155, 1.20); p.rotation_euler = (math.pi / 2, 0, 0)
        box("side plate", .40, .10, .008, p, M["stencil"], (0, 0, -.008), .003)
        text(word, .05, p, INK, (0, 0, .004), rot=(0, 0, 0), depth=.002)

    def top(self): return self.loc + Vector((0, 0, 1.30))


# ---------------------------------------------------------------- the toys
def fly(t0, t, frm, to, h=.8, dur=.7):
    """The arc of a toy that flies to the crate: (place, share 0 to 1). frm and to are points."""
    u = seg(t, t0, t0 + dur); a, b = Vector(frm), Vector(to)
    return a.lerp(b, sm(u)) + Vector((0, 0, h * bump(u))), u


class Grpo(Actor):
    """GRPO ("dynamite"): a wide wooden funnel over three stacked orange discs, a brass whistle on a cord, and four place tokens.
    The tokens carry the places 1 to 4 (labels from the caller); "1" is on the left."""
    def __init__(self, labels, key="toy grpo", loc=(0, 0, 0)):
        super().__init__(key, loc, centre=(0, 0, .30), lsize=.10)
        e = self.e
        for k, (r, z) in enumerate(((.20, 0), (.16, .05), (.12, .10))):
            lathe("grpo disc", [(1e-4, z), (r, z), (r, z + .05), (1e-4, z + .05)], e, [ORANGE], n=32, smooth=False)
        self.funnel = empty("grpo funnel", e); self.funnel.location = (0, 0, .15)
        lathe("grpo funnel", [(.06, 0), (.07, .02), (.16, .16), (.26, .30), (.25, .30), (.15, .16), (.055, .02)], self.funnel, [WOOD], n=40)
        self.whistle = empty("grpo whistle", e); self.whistle.location = (.20, -.02, .45)
        obj("grpo cord", tube_mesh("grpo cord", [(0, 0, 0), (0, 0, -.12)], .003), self.whistle, [INK])
        lathe("grpo whistle", [(.012, -.12), (.018, -.13), (.018, -.20), (.012, -.21)], self.whistle, [BRASS], n=16)
        box("grpo hook", .02, .02, .12, e, BRASS, (.20, -.02, .45), .004)
        self.tokens = []
        for i, s in enumerate(labels):
            t = empty(f"grpo token {i}", e)
            lathe("token disc", [(1e-4, 0), (.04, 0), (.04, .012), (1e-4, .012)], t, [CREAM], n=20, smooth=False)
            text(s, .045, t, INK, (0, 0, .016), rot=(0, 0, 0), depth=.002)
            self.tokens.append(t)
        self.start = [Vector(((i - 1.5) * .10, -.05, .75)) for i in range(len(labels))]

    def pose(self, t, t0):
        """The scene time t of a beat that starts at t0: the tokens drop into the funnel 0.25 s apart, the funnel leans 5 degrees to the "1" side,
        and the whistle swings. Before t0 the toy stands at rest."""
        x = t - t0
        for i, tk in enumerate(self.tokens):
            u = seg(x, .4 + i * .25, .4 + i * .25 + .45)
            state.vis(tk, 0 < u < 1)
            tk.location = self.start[i].lerp(Vector((0, 0, .25)), u * u); tk.rotation_euler = (math.pi / 2 * (1 - u), 0, 0)
        lean = math.radians(5) * sm(seg(x, 1.6, 2.4))
        self.funnel.rotation_euler = (0, -lean, 0)
        self.whistle.rotation_euler = (0, .35 * math.sin(x * 5.5) * math.exp(-max(0, x - 1.4) * .8) * sm(seg(x, .3, .8)), 0)


class Torpex(Actor):
    """torpex: a glass ball of radius 0.12 in a brass three-leg holder. The ball holds a cloudy digit (the caller gives it, as "2")."""
    def __init__(self, digit, key="toy torpex", loc=(0, 0, 0)):
        super().__init__(key, loc, centre=(0, 0, .25), lsize=.10)
        M = _mats(); e = self.e
        for k in range(3):
            a = k * math.tau / 3
            leg = box("torpex leg", .012, .012, .16, e, BRASS, (.08 * math.cos(a), .08 * math.sin(a), 0), .003); leg.rotation_euler = (.25 * math.sin(a), -.25 * math.cos(a), 0)
        ring("torpex cup", .09, .008, e, BRASS, (0, 0, .15), n=32)
        self.ball = ball("torpex ball", .12, e, glass("torpex glass", (.85, .92, 1), .3), (0, 0, .26))
        self.cloud = ball("torpex cloud", .07, e, M["cloud"], (0, 0, .26)); self.cloud.visible_shadow = False
        self.digit = text(digit, .10, e, M["cloud"], (0, -.085, .26), depth=.006)        # in front of the cloud, inside the glass
        self.cloud_dial = M["cloud"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]

    def show(self, x):
        """The cloud and the digit come up in the ball: x 0 to 1."""
        state.vis(self.cloud, x > 1e-3); state.vis(self.digit, x > 1e-3)
        s = .3 + .7 * sm(x); self.cloud.scale = (s, s, s)
        self.cloud_dial.default_value = .8 * x


class Distilled(Actor):
    """distilled: a flat steel ruler 0.60 x 0.05 with 55 marks, beside the small two-arc clock of M24.
    clock: a timeline.Clock2 with post 0 and r 0.10 (BP-J's clock; the caller makes it with the two times). It moves to the toy's frame here."""
    def __init__(self, clock, key="toy distilled", loc=(0, 0, 0)):
        super().__init__(key, loc, centre=(0, 0, .12), lsize=.10)
        M = _mats(); e = self.e
        box("distilled ruler", .60, .05, .006, e, M["steel"], (0, -.05, 0), .002)
        V, F = [], []
        for i in range(55):
            x = -.29 + i * .58 / 54; L = .02 if i % 5 == 0 else .012; b = len(V)
            V += [(x - .001, -.074, .0085), (x + .001, -.074, .0085), (x + .001, -.074 + L, .0085), (x - .001, -.074 + L, .0085)]; F.append((b, b + 1, b + 2, b + 3))
        me = D.meshes.new("ruler marks"); me.from_pydata(V, [], F); obj("ruler marks", me, e, [INK])
        self.clock = clock; clock.e.parent = e; clock.e.location = (.0, .10, .0)


class Novichok(Actor):
    """novichok: a plain grey doll 0.60 high (the kit lathe at scale 0.25) and a hand mirror on a stand (a disc of radius 0.08) that turns."""
    def __init__(self, key="toy novichok", loc=(0, 0, 0)):
        super().__init__(key, loc, centre=(0, 0, .3), lsize=.10)
        from . import dolls
        M = _mats(); e = self.e
        b = empty("novichok doll", e); b.scale = (.25, .25, .25); b.location = (-.12, 0, 0)
        for nm, me in (("novichok bot", dolls.BOT), ("novichok top", dolls.TOP)):
            c = me.copy(); c.materials.clear(); c.materials.append(M["grey"]); c.materials.append(M["grey"]); obj(nm, c, b)
        self.stand = empty("novichok stand", e); self.stand.location = (.16, -.02, 0)
        box("mirror post", .015, .015, .26, self.stand, BRASS, (0, 0, 0), .004)
        self.mirror = empty("novichok mirror", self.stand); self.mirror.location = (0, 0, .32)
        m = lathe("mirror back", [(1e-4, -.008), (.08, -.008), (.085, 0), (.08, .006), (1e-4, .006)], self.mirror, [BRASS], n=32); m.rotation_euler = (math.pi / 2, 0, 0)
        g = lathe("mirror glass", [(1e-4, 0), (.072, 0)], self.mirror, [M["mirror"]], n=32, smooth=False); g.rotation_euler = (math.pi / 2, 0, 0); g.location = (0, -.007, 0)

    def turn(self, yaw):
        """The mirror turns to a seat: yaw in radians about z, 0 faces the camera."""
        self.mirror.rotation_euler = (0, 0, yaw)


class Crown(Actor):
    """The paper crown of Cordite Max: a cream band with five points and a word (the caller gives "MAX"). It sits on a doll's head;
    fall(u) tips it off to the floor beside the doll."""
    def __init__(self, word, key="toy crown", loc=(0, 0, 0), r=.09):
        super().__init__(key, loc, centre=(0, 0, .04), lsize=.08)
        M = _mats(); e = self.e; n = 60; V, F = [], []
        for i in range(n + 1):
            a = i / n * math.tau; h = .05 + .04 * max(0, math.cos(a * 5)) ** 3
            V += [(r * math.sin(a), -r * math.cos(a), 0), (r * math.sin(a), -r * math.cos(a), h)]
        for i in range(n): F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
        me = D.meshes.new("crown"); me.from_pydata(V, [], F); o = obj("crown band", me, e, [M["stencil"]]); o.modifiers.new("th", "SOLIDIFY").thickness = .003
        text(word, .03, e, INK, (0, -r - .004, .028), depth=.001)
        self.r = r

    def fall(self, head, floor, u):
        """From head (a point) the crown tips and drops to floor (a point) in u (0 to 1)."""
        a, b = Vector(head), Vector(floor); k = u * u
        self.put(a.lerp(b, k) + Vector((0, 0, .08 * bump(u))), rot=(0, math.radians(100) * sm(u), .4 * u))


class Knobs(Actor):
    """Belief knobs: a board 0.60 x 0.20 with seven brass knobs and a needle gauge (a half disc of radius 0.12 with a zero mark)."""
    def __init__(self, key="toy knobs", loc=(0, 0, 0), n=7):
        super().__init__(key, loc, centre=(0, 0, .10), lsize=.10)
        M = _mats(); e = self.e
        box("knob board", .60, .20, .03, e, M["shelf"], (0, 0, 0), .006)
        self.knobs = []
        for i in range(n):
            k = empty(f"knob {i}", e); k.location = (-.27 + i * .06 if n == 7 else lerp(-.27, .27, i / max(1, n - 1)), -.04, .03)
            lathe("knob", [(1e-4, 0), (.025, 0), (.03, .01), (.028, .04), (1e-4, .042)], k, [BRASS], n=20)
            box("knob mark", .006, .02, .004, k, INK, (0, -.012, .044), 0)
            self.knobs.append(k)
        g = empty("knob gauge", e); g.location = (.18, .05, .03); g.rotation_euler = (math.pi / 2 - .3, 0, 0)
        half = [(.12 * math.cos(a), .12 * math.sin(a), 0) for a in [i / 20 * math.pi for i in range(21)]]
        me = D.meshes.new("gauge face"); me.from_pydata([(0, 0, 0)] + half, [], [(0, i + 1, i + 2) for i in range(20)]); obj("gauge face", me, g, [CREAM])
        box("gauge zero", .004, .03, .002, g, INK, (0, .105, .001), 0)
        self.needle = empty("gauge needle", g); self.needle.location = (0, 0, .004)
        box("needle", .004, .10, .002, self.needle, mat("needle red", hexc("#C8102E"), 0, .4), (0, .05, 0), 0)

    def turn(self, i, u):
        """Knob i turns by a quarter turn in u (0 to 1)."""
        self.knobs[i].rotation_euler = (0, 0, -math.pi / 2 * sm(u))

    def needle_at(self, x):
        """The needle angle from the zero mark, in radians (0 is zero)."""
        self.needle.rotation_euler = (0, 0, x)


class Matchbox(Actor):
    """Tiny Durak Bots: a matchbox 0.12 x 0.08 x 0.04 with a slot and a paper label (the caller gives the words)."""
    def __init__(self, label, key="toy matchbox", loc=(0, 0, 0)):
        super().__init__(key, loc, centre=(0, 0, .02), lsize=.08)
        M = _mats(); e = self.e
        box("matchbox", .12, .08, .04, e, M["slat"], (0, 0, 0), .003)
        box("matchbox slot", .07, .006, .002, e, INK, (0, 0, .04), 0)
        p = empty("matchbox label", e); p.location = (0, -.044, .02); p.rotation_euler = (math.pi / 2, 0, 0)
        box("label paper", .11, .032, .002, p, M["stencil"], (0, 0, -.002), 0)
        text(label, .011, p, INK, (0, 0, .0025), rot=(0, 0, 0), depth=.0005)
