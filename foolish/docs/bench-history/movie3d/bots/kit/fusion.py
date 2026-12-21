"""The fusion stage of B07 to B11 (STORYBOARD_BOTS.md, "The fusion stage", 1045-1071).
M14 the race track, M16 the noise top and its tray, the coin and the scale. BP-E owns this file.

    stage = fusion.stage(kit)               in build(), once
    stage.pose(t, noisy=.4)                 in pose(), first: every part at its rest place, with the light of the scene
    stage.race(stage.quiet, TABLE, 14.0, .5, t)     the horses, the chutes and the marbles of one race at time t

M17 (the pin, the difference rail, the stick) comes from BP-F. Put its classes in the section "M17" at the end of this file and add
a function f(stage) to PARTS: stage() calls each one after the base parts, and f can keep its parts on the stage (stage.m17 = ...).
The places of M17 are reserved in RAIL17 and STRIP17; nothing of BP-E stands there after B09.

The world tables, the stands and the dolls come from BP-A (kit/worlds.py, kit/citydolls.py). stage() takes them from there,
or from the modules that a test gives it (tests/fusion_stub.py), so that this file never makes a second copy of them."""
import math

import bpy
from mathutils import Matrix, Vector

from . import mats, state
from .ease import cl, inc, lerp, outb, outc, seg, sm, smer
from .mats import BRASS, CREAM, GOLD, INK, LABEL, WOOD, hexc, mat
from .mesh import ball, box, empty, lathe, lathe_mesh, link, obj, text
from .world import RIG

D = bpy.data

# ---------------------------------------------------------------- the layout (storyboard 1045-1071), in rig units
WORLDS, SEATS, HAND = 12, 4, 4
RAIL_X0, RAIL_DX, RAIL_Y, RAIL_Z, RAIL_TILT = -2.75, .50, 1.60, 1.00, 35.0
QUIET_AT, NOISY_AT = (-1.75, .20, .30), (1.75, .20, .30)
LANE_W = .30                            # the depth of one lane
LENGTH = 3.00
# Moscow stands at x -4.10, not -3.60 (storyboard): at -3.60 its body (radius about 0.70) cuts the quiet stands' step and the rail shelf.
MOSCOW_AT, MOSCOW_YAW, MOSCOW_H = (-4.10, 1.20), 24.0, 1.80
SMALL_AT, SMALL_H = (-3.60, -.70), .60
BOARD_AT = (-5.20, -1.20)
COIN_Z = 1.30
SCALE_AT, PALE_AT, PALE_H = (0.0, -1.40), (1.45, -1.75), 1.0       # the pale doll clears the right pan by 0.3
PIE_AT = (-.10, -.60, .50)
RAIL17 = dict(y=-1.30, z=.20, x0=-3.00, x1=3.00)           # the difference rail of BP-F
STRIP17 = dict(y=-1.85, z=.12, zero=-1.50, length=4.00)    # the scale strip and the stick of BP-F

# The camera keys of the stage: (az, el, dist, target, lens). story.py holds the keys of each scene; these are the same values.
FW = (0, 34, 8.6, (0, .1, .5), 30)
FQ = (-10, 32, 6.2, (-1.75, .3, .5), 34)
FN = (10, 32, 6.2, (1.75, .3, .5), 34)
FF = (0, 30, 5.6, (0, -1.5, .3), 36)

LANE_HEX = ("#1F4E9A", "#F08A24", "#2E8B57", "#7A3E9D")
TRACK_HEX = {"quiet": ("#F3E2BD", "#6B4226"), "noisy": ("#C8102E", "#E2B33C")}      # board, groove
RES_R = .02                             # a result marble in a cup of a world
PLAYED = .5                              # the rim glow of a world that has played, 0 to 1
STEP = .22                              # M14: one first place moves a horse this far, with 12 worlds shown

# The words that the props carry (model sheets M14, M16 and B09). story.FUSION_WORDS wins over each of them.
WORDS = {"better": "better", "gain": "the gain", "w4": "4 seats", "w6": "6 seats", "coin1": "1", "coin2": "2"}

TRAY_CARDS = (("6S", "8D", "QC"), ("7H", "9S", "JD"), ("6D", "TC", "KH"), ("8S", "9H", "QD"))     # a fixed pattern: other sensible moves

PARTS = []                              # functions f(stage) that add parts after the base: BP-F adds M17 here


# ---------------------------------------------------------------- small helpers
def dmat(name, hexcol, metal=0.0, rough=.35, coat=.6, es=0.0):
    """A material with a dial "dim" (a Value node, 1 is full light) between its colour and the shader. rest() puts the dial back."""
    m = mat(name, hexc(hexcol), metal, rough, coat); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    rgb = nt.nodes.new("ShaderNodeRGB"); rgb.outputs[0].default_value = (*hexc(hexcol), 1)
    v = nt.nodes.new("ShaderNodeValue"); v.name = "dim"; v.outputs[0].default_value = 1.0
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (0, 0, 0, 1)
    nt.links.new(v.outputs[0], mx.inputs[0]); nt.links.new(rgb.outputs[0], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    if es:
        nt.links.new(mx.outputs[2], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = es
    return m, v.outputs[0]


def frustum(name, sx0, sy0, sx1, sy1, h, parent, m, loc=(0, 0, 0), bev=.006):
    """A box that tapers from sx0 x sy0 at the bottom to sx1 x sy1 at the top, height h along z."""
    a, b = (sx0 / 2, sy0 / 2), (sx1 / 2, sy1 / 2)
    me = D.meshes.new(name)
    me.from_pydata([(-a[0], -a[1], 0), (a[0], -a[1], 0), (a[0], a[1], 0), (-a[0], a[1], 0), (-b[0], -b[1], h), (b[0], -b[1], h), (b[0], b[1], h), (-b[0], b[1], h)], [],
                   [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    o = obj(name, me, parent, [m], loc)
    if bev: x = o.modifiers.new("b", "BEVEL"); x.width = bev; x.segments = 2
    return o


def rod(name, r, length, parent, m, loc=(0, 0, 0), rot=(0, 0, 0), n=10):
    """A cylinder of radius r along local z from 0 to length."""
    o = obj(name, lathe_mesh(name, [(1e-4, 0), (r, 0), (r, length), (1e-4, length)], n), parent, [m], loc); o.rotation_euler = rot
    return o


def bez(p0, p1, p2, p3, u):
    v = 1 - u
    return p0 * v ** 3 + p1 * 3 * v * v * u + p2 * 3 * v * u * u + p3 * u ** 3


def poly_curve(name, splines, r, parent, m):
    """One curve object with a tube of radius r along each list of points."""
    c = D.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 2; c.use_fill_caps = True
    for pts in splines:
        s = c.splines.new("POLY"); s.points.add(len(pts) - 1)
        for p, q in zip(s.points, pts): p.co = (*q, 1)
    c.materials.append(m)
    return link(D.objects.new(name, c), parent)


# ---------------------------------------------------------------- M14 the race track
class Horse:
    """A wooden hobby horse on a peg (M14): four legs, a body, a long neck with a mane, a long head with ears, a tail.
    Its origin is on the groove top, under the peg; it looks along +x. The legs end 0.006 over the groove, so they never touch the board."""
    def __init__(self, key, parent, m, mane):
        self.e = empty(key, parent)
        rod(key + " peg", .006, .075, self.e, BRASS, (0, 0, .002))
        box(key + " body", .12, .04, .06, self.e, m, (0, 0, .07), .016)
        for sx in (-1, 1):
            for sy in (-1, 1):
                frustum(f"{key} leg{sx}{sy}", .016, .014, .011, .01, .07, self.e, m, (sx * .042, sy * .014, .006), .003).rotation_euler = (0, math.radians(-8 * sx), 0)
        n = frustum(key + " neck", .05, .034, .032, .026, .10, self.e, m, (.045, 0, .11), .008); n.rotation_euler = (0, math.radians(30), 0)
        box(key + " mane", .012, .012, .10, n, mane, (-.022, 0, .004), .004)
        h = box(key + " head", .10, .03, .036, self.e, m, (.12, 0, .172), .012); h.rotation_euler = (0, math.radians(35), 0)
        for s in (-1, 1):
            frustum(f"{key} ear{s}", .012, .01, .003, .003, .026, h, m, (-.035, s * .008, .034), .001).rotation_euler = (s * .15, math.radians(-10), 0)
            ball(f"{key} eye{s}", .0045, h, INK, (-.012, s * .0155, .022))
        box(key + " tail", .014, .01, .06, self.e, mane, (-.062, 0, .07), .004).rotation_euler = (0, math.radians(-35), 0)


class Track:
    """M14: a flat toy track, 3.00 long, one lane of 0.30 for each candidate, on four turned legs.
    at is the centre of the base board, in rig units. Lane 0 is the far lane (lane 1 on screen)."""
    def __init__(self, kind, lanes, at, words):
        self.kind, self.n, self.at = kind, lanes, Vector(at)
        self.e = state.name(kind, empty(kind + " track", RIG)); self.e.location = at; state.name(kind + "_track", self.e)
        self.dims = []
        def dm(nm, hx, **kw):
            m, v = dmat(f"{kind} {nm}", hx, **kw); self.dims.append(v); return m
        bh, gh = TRACK_HEX[kind]
        board, groove = dm("board", bh, rough=.45, coat=.8), dm("groove", gh, metal=1 if kind == "noisy" else 0, rough=.3)
        wood, felt, brass = dm("wood", "#B87A3C", rough=.55, coat=.2), dm("mane", "#2A1A12", rough=.9, coat=0), dm("brass", "#D99A40", metal=1, rough=.24, coat=0)
        self.brass = brass
        deep = LANE_W * lanes
        box(kind + " base", LENGTH, deep, .04, self.e, board, (0, 0, -.02), .01)
        for i in range(lanes):
            y = self.lane_y(i)
            box(f"{kind} groove{i}", LENGTH - .16, .04, .006, self.e, groove, (.02, y, .023), .002)        # .003 over the board top (.02)
            if i:           # the ridge starts after the gate posts, so that no post stands in it
                r0, r1 = -LENGTH / 2 + .09, LENGTH / 2 - .02
                box(f"{kind} ridge{i}", r1 - r0, .012, .02, self.e, wood, ((r0 + r1) / 2, y + LANE_W / 2, .018), .004)
        for sx in (-1, 1):                                                      # the side rails
            box(f"{kind} side{sx}", LENGTH, .02, .03, self.e, wood, (0, sx * (deep / 2 - .01), .018), .006)
        prof = [(.035, 0), (.035, .02), (.022, .04), (.03, .10), (.018, .2), (.026, .25), (.04, at[2] - .02)]
        for sx in (-1, 1):
            for sy in (-1, 1):
                lathe(f"{kind} leg{sx}{sy}", prof, self.e, [wood], (sx * (LENGTH / 2 - .12), sy * (deep / 2 - .08), -at[2]), n=16)
        # The start gate: a post at each lane border and a bar over them; the step for the stands is in front of it.
        gx = -LENGTH / 2 + .06
        for i in range(lanes + 1):
            rod(f"{kind} gate{i}", .009, .17, self.e, wood, (gx, deep / 2 - i * LANE_W, .018))
        box(kind + " gatebar", .03, deep + .02, .025, self.e, wood, (gx, 0, .18), .006)
        box(kind + " step", .26, deep, .10, self.e, wood, (-LENGTH / 2 - .14, 0, -.02), .01)
        # The finish: a ruler strip along the far edge with "better" and an arrow, and a place plate at each lane end.
        box(kind + " ruler", LENGTH - .3, .05, .012, self.e, dm("ruler", "#F3E2BD", rough=.5), (.05, deep / 2 + .035, .0), .004)
        for j in range(13):
            box(f"{kind} tick{j}", .006, .03, .016, self.e, INK, (-1.25 + .22 * j, deep / 2 + .035, .003), 0)
        w = text(words["better"], .075, self.e, LABEL, (1.05, deep / 2 + .06, .10))
        box(kind + " arrow", .14, .012, .014, self.e, LABEL, (1.30, deep / 2 + .06, .095), .002)
        hd = obj(kind + " arrowhead", D.meshes.new(kind + " ah"), self.e, [LABEL], (1.37, deep / 2 + .06, .102))
        hd.data.from_pydata([(0, -.006, -.025), (0, -.006, .025), (.045, -.006, 0), (0, .006, -.025), (0, .006, .025), (.045, .006, 0)], [], [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
        # The place plates hang from a finish gantry over the lane ends: the horses pass under them (horse top 0.26, plate bottom 0.30).
        self.plates, self.nums = [], []
        fx = LENGTH / 2 - .08
        for sy in (-1, 1): rod(f"{kind} gantry post{sy}", .01, .56, self.e, brass, (fx, sy * (deep / 2 - .01), .033))
        rod(kind + " gantry bar", .012, deep, self.e, brass, (fx, deep / 2, .58), (math.pi / 2, 0, 0))
        for i in range(lanes):
            p = empty(f"{kind} plate{i}", self.e); p.location = (fx, self.lane_y(i), .46)
            rod(f"{kind} platehanger{i}", .004, .11, p, brass, (0, .012, .006))
            box(f"{kind} plateg{i}", .27, .03, .16, p, GOLD, (0, .012, -.08), .008)
            box(f"{kind} platei{i}", .25, .03, .14, p, INK, (0, 0, -.07), .008)
            self.nums.append(text("0.00", .10, p, LABEL, (0, -.024, 0), depth=.006)); self.plates.append(state.hidden(p))
        # The runners, the inlets of the chutes, and the tie bar.
        self.horses = []
        for i in range(lanes):
            hm = dm(f"horse{i}", LANE_HEX[i], rough=.3, coat=1)
            self.horses.append(Horse(f"{kind} horse{i}", self.e, hm, felt))
            lathe(f"{kind} inlet{i}", [(.012, 0), (.016, .02), (.03, .05)], self.e, [brass], self.inlet(i, local=True) - Vector((0, 0, .05)), n=16)
        self.tie = empty(kind + " tie", self.e)          # the parent of the two halves of the tie bar: the scenes name it "bar"
        self.bar = [rod(f"{kind} bar{s}", .014, LANE_W / 2, self.tie, GOLD) for s in (0, 1)]
        for b in self.bar: state.hidden(b)
        self.dim(1.0)

    def lane_y(self, i): return LANE_W * ((self.n - 1) / 2 - i)
    def start_x(self): return -LENGTH / 2 + .22

    def inlet(self, i, local=False):
        """The mouth of the chutes of lane i: over the groove, just after the gate."""
        p = Vector((-LENGTH / 2 + .14, self.lane_y(i) + .10, .09))
        return p if local else self.at + p

    def gate(self, i):
        """Where the stand of lane i stands, in rig units: on the step in front of the gate."""
        return self.at + Vector((-LENGTH / 2 - .14, self.lane_y(i), .083))      # .003 over the step top

    def dim(self, x):
        """The light of the track, 0 to 1 (the noisy track is at 0.4 until B09)."""
        for v in self.dims: v.default_value = x

    def run(self, dist, t, moving=()):
        """Puts horse i at dist[i] from the start. A horse in moving rocks ±6 degrees."""
        for i, h in enumerate(self.horses):
            h.e.location = (self.start_x() + dist[i], self.lane_y(i), .029)          # on the groove top
            rock = math.radians(6) * math.sin(t * 22 + i * 1.7) if i in moving else 0.0
            h.e.rotation_euler = (0, rock, 0)

    def join(self, a, b, u=1.0, broke=0.0):
        """The gold tie bar between horses a and b. u grows it, broke 0 to 1: it breaks in the middle and the two halves fall."""
        if u <= 0: return
        pa, pb = self.horses[a].e.location, self.horses[b].e.location
        x, z = (pa.x + pb.x) / 2, .10
        for s, half in enumerate(self.bar):
            y0, d = (pa.y, 1) if s == 0 else (pb.y, -1)                    # each half goes from its horse to the middle
            fall = outc(broke)
            half.location = (x + (s - .5) * .04 * fall, y0, z - .06 * fall * fall)
            half.rotation_euler = (d * math.radians(90 + 60 * fall), 0, 0)
            half.scale = (1, 1, max(1e-3, u))
            state.vis(half, True)

    def finish(self, means, u):
        """The place plates at the lane ends: the mean place of each lane, as text from the scene."""
        for p, n, m in zip(self.plates, self.nums, means):
            n.data.body = m; state.grow(p, outb(u))


def steps(table, seats=SEATS, shown=WORLDS):
    """The step of each lane in each world: 0.22 * (N - place) / (N - 1) * 12 / shown (M14)."""
    return [[STEP * (seats - p) / (seats - 1) * WORLDS / shown for p in row] for row in table]


def means(table):
    """The mean place of each lane, as the plates print it."""
    n = len(table); return [f"{sum(r[i] for r in table) / n:.2f}" for i in range(len(table[0]))]


# ---------------------------------------------------------------- M16 the noise top and its tray
class Top:
    """A teetotum: a hexagonal skirt (four cream faces, two red; red faces are opposite, so the face up has the colour of the face down)
    between two cones, on a pin. spin(t, t0, face) spins it 6 turns in 0.5 s and lays it on face 0 to 5."""
    RED = (0, 3)
    def __init__(self, key, parent, loc, meshes):
        self.e = empty(key, parent); self.e.location = loc; self.loc = Vector(loc)
        for j, me in enumerate(meshes): obj(f"{key} t{j}", me, self.e)

    @staticmethod
    def mesh():
        r, h = .03, .018                 # 1.5 times the model sheet: at 0.02 the close shot of B09 shows only a dot
        V = [(r * math.cos(a * math.pi / 3), r * math.sin(a * math.pi / 3), z) for z in (.018, .018 + h) for a in range(6)]
        V += [(0, 0, 0), (0, 0, .052)]
        F = [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)] + [(12, (i + 1) % 6, i) for i in range(6)] + [(13, 6 + i, 6 + (i + 1) % 6) for i in range(6)]
        me = D.meshes.new("top"); me.from_pydata(V, [], F)
        red, cream, wood = mat("top red", hexc("#C8102E"), 0, .3, 1), mat("top cream", hexc("#F3E2BD"), 0, .35, .6), WOOD
        for m in (cream, red, wood): me.materials.append(m)
        me.polygons.foreach_set("material_index", [1 if i in Top.RED else 0 for i in range(6)] + [2] * 12)
        pin = lathe_mesh("top pin", [(1e-4, .052), (.0045, .052), (.0045, .075), (1e-4, .078)], 8)
        return me, pin

    def spin(self, t, t0, face):
        """Upright and still before t0; 6 turns that slow down in 0.45 s; then it falls on its side in 0.15 s with face `face` up."""
        x = seg(t, t0, t0 + .45); f = sm(seg(t, t0 + .4, t0 + .55))
        yaw = math.radians(60 * face + 90) - math.tau * 6 * (1 - outc(x))
        self.e.rotation_euler = (0, 0, 0)
        self.e.matrix_basis = Matrix.Translation(self.loc + Vector((0, 0, .033 * f))) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(math.radians(62) * f, 4, "X")
        return t >= t0 + .55


class Tray:
    """M16: a short wooden tray 0.12 x 0.04 with three micro cards (other sensible moves). slide(u): the middle card slides out."""
    def __init__(self, key, parent, loc, rz, cards_):
        from . import cards
        self.e = empty(key, parent); self.e.location = loc; self.e.rotation_euler = (0, 0, rz)
        box(key + " wood", .12, .04, .012, self.e, WOOD, (0, 0, 0), .004)
        self.cards = []
        for j, c in enumerate(cards_):
            o = obj(f"{key} c{j}", cards.small(c, .045, .062, .002), self.e, loc=((j - 1) * .036, 0, .014 + j * .001))
            o.rotation_euler = (math.radians(-90 + 70), 0, 0); self.cards.append(o)
        self.rest = [Vector(o.location) for o in self.cards]

    def slide(self, u):
        o = self.cards[1]; o.location = self.rest[1] + Vector((0, -.08 * sm(u), .01 * math.sin(math.pi * cl(u))))


# ---------------------------------------------------------------- the coin and the scale (B09)
class Coin:
    """A brass coin of radius 0.06 with the faces "1" and "2". toss(t, t0, frm, to): 5 turns in 1.0 s from frm to to, face "2" up."""
    def __init__(self, parent, words):
        self.e = state.name("coin", state.hidden(empty("coin", parent)))
        self.disc = lathe("coin disc", [(1e-4, -.006), (.06, -.006), (.062, 0), (.06, .006), (1e-4, .006)], self.e, [BRASS], n=40)
        self.disc.rotation_euler = (math.pi / 2, 0, 0)
        text(words["coin1"], .07, self.e, INK, (0, -.007, -.035), depth=.002)
        b = text(words["coin2"], .07, self.e, INK, (0, .007, -.035), depth=.002); b.rotation_euler = (math.pi / 2, 0, math.pi)

    def toss(self, t, t0, frm, to, hang=None, dur=1.0):
        """Before t0 it hangs at frm and turns slowly; from t0 it flips 5 times in dur s on an arc to `to` and lies with face "2" up."""
        frm, to = Vector(frm), Vector(to); x = seg(t, t0, t0 + dur)
        if x <= 0:
            self.e.location = frm; self.e.rotation_euler = (0, 0, .4 * math.sin(t * 1.3)); state.vis(self.e, True); return
        p = frm.lerp(to, sm(x)) + Vector((0, 0, .35 * math.sin(math.pi * x)))
        self.e.location = p
        # 5 full flips about x, then the face "2" (the back) lies up: a quarter turn more lays the disc flat.
        self.e.rotation_euler = (math.tau * 5 * outc(x) + math.radians(-90) * sm(seg(t, t0 + .85 * dur, t0 + dur)), 0, 0)
        state.vis(self.e, True)


class Scale:
    """A brass beam 1.0 long on a post 0.9 high with two pans of radius 0.16 on strings. The beam tips `deg` degrees; positive is left down."""
    def __init__(self, at, words):
        self.e = state.name("scale", state.hidden(empty("scale", RIG))); self.e.location = (*at, 0)
        lathe("scale foot", [(.18, 0), (.18, .03), (.06, .05), (.03, .08), (.03, .9)], self.e, [BRASS], n=32)
        ball("scale knob", .035, self.e, BRASS, (0, 0, .92))
        self.beam = empty("scale beam", self.e); self.beam.location = (0, 0, .92)
        rod("scale bar", .012, 1.0, self.beam, BRASS, (-.5, 0, 0), (0, math.pi / 2, 0))
        self.pans = []
        for s, nm in ((-1, "left"), (1, "right")):
            p = empty("scale pan " + nm, self.e)
            lathe(f"scale dish {nm}", [(1e-4, 0), (.12, 0), (.16, .03), (.165, .035)], p, [BRASS], (0, 0, -.42), n=32)
            for k in range(3):
                a = k * math.tau / 3; foot = Vector((.14 * math.cos(a), .14 * math.sin(a), -.39))
                e = rod(f"scale string {nm}{k}", .002, foot.length, p, INK, foot); e.rotation_euler = (-foot).to_track_quat("Z", "Y").to_euler()
            self.pans.append(p)
        self.side = (-1, 1)
        cr, rr = mat("weight cream", hexc("#F3E2BD"), 0, .4, .5), mat("weight red", hexc("#C8102E"), 0, .3, 1)
        # Heights in proportion to BF59 and BF58: 0.68 m for each place.
        self.weights = {}
        for key, h, m, w in (("gain", .15 * .68, cr, words["gain"]), ("w4", .08 * .68, rr, words["w4"]), ("w6", .28 * .68, rr, words["w6"])):
            o = state.hidden(empty("weight " + key, RIG))
            lathe(f"weight {key} body", [(1e-4, 0), (.07, 0), (.07, h), (1e-4, h)], o, [m], n=32)
            text(w, .04, o, INK if m is cr else CREAM, (0, -.072, h / 2), depth=.003)
            self.weights[key] = (o, h)

    def tip(self, deg):
        a = math.radians(deg); self.beam.rotation_euler = (0, -a, 0)
        for s, p in zip(self.side, self.pans): p.location = (s * .5 * math.cos(a), 0, .92 + s * .5 * math.sin(a))

    def pan_top(self, i):
        """The top of pan i (0 left, 1 right) in rig units, where a weight lands."""
        p = self.pans[i]; return self.e.location + p.location + Vector((0, 0, -.42 + .003))

    def put_weight(self, key, i, t, t0, fall=.6):
        """The weight falls on pan i at t0 (0.35 s) and stays."""
        o, h = self.weights[key]; x = seg(t, t0 - .35, t0)
        if x <= 0: return
        o.location = self.pan_top(i) + Vector((0, 0, fall * (1 - x * x))); state.vis(o, True)

    def sink(self, u):
        """The whole scale goes into the floor (B09's border out)."""
        self.e.location.z = -1.0 * sm(u)


# ---------------------------------------------------------------- the stage
class FusionStage:
    """Every part of the fusion stage. pose(t) puts them at rest; the scene changes what its beats move."""
    def __init__(self, kit, worlds, citydolls, deals):
        self.kit = kit; fw = dict(WORDS); fw.update(getattr(kit.story, "FUSION_WORDS", {}) or {}); self.words = fw
        # The dolls: Moscow, and the small St. Petersburg that stands inside it until B07 3.0 s.
        self.moscow = citydolls.make(7, scale=MOSCOW_H / 2.2)
        self.small = citydolls.make(6, scale=SMALL_H / 2.2)
        # The world rail: a brass shelf on two posts, and one slot for each world, tilted 35 degrees to the camera.
        self.shelf = state.name("fusion_rail", state.name("rail", empty("world rail", RIG)))
        box("rail shelf", 6.2, .25, .03, self.shelf, BRASS, (0, RAIL_Y, RAIL_Z - .05), .008)
        for sx in (-1, 1): rod(f"rail post{sx}", .02, RAIL_Z - .05, self.shelf, BRASS, (sx * 3.0, RAIL_Y + .05, 0))
        self.slots, self.blinks, self.blinkv, self.deals = [], [], [], {}
        for i in range(WORLDS):
            # A slot is a child of RIG, not of the rail: G3 names the top kit parent of a hidden thing, and a tray on a world must not read as "behind the rail".
            s = empty(f"world slot {i + 1}", RIG); s.location = self.world_at(i)
            frustum(f"world wedge {i + 1}", .12, .12, .12, .02, .07, s, WOOD, (0, 0, -.072), .004)       # its top stays .002 under the foot of the world
            m = mat(f"blink {i + 1}", (1, .66, .26), 1, .2, emit=(1, .62, .18), es=0.0); self.blinkv.append(mats.dial(m))
            # the blink band rings the rim of the world (rim tube .154 to .166, top of the felt .12): its foot is .0035 over the felt (G10)
            self.blinks.append(lathe(f"world blink {i + 1}", [(.168, .1235), (.178, .1235), (.178, .1335), (.168, .1335)], s, [m], n=48))
            self.slots.append(state.name(f"world {i + 1}", s))
        for d in deals: self.deals[d] = self._deal(worlds, d)
        self.deal = deals[0]
        # The two tracks, their stands, chutes and marbles.
        self.quiet, self.noisy = Track("quiet", 3, QUIET_AT, fw), Track("noisy", 3, NOISY_AT, fw)
        self.worlds_mod, self.stands = worlds, {}
        for tr in (self.quiet, self.noisy):
            tr.chutes, tr.paths, tr.marbles = [], [], []
            for i in range(WORLDS):
                paths = [self._path(i, tr, l) for l in range(tr.n)]
                c = state.hidden(poly_curve(f"{tr.kind} chute {i + 1}", [[bez(*p, k / 15) for k in range(16)] for p in paths], .008, RIG, tr.brass))
                tr.chutes.append(c); tr.paths.append(paths)
            for j in range(2 * tr.n):
                tr.marbles.append(state.hidden(ball(f"{tr.kind} marble{j}", .02, RIG, mat(f"{tr.kind} marble{j}", hexc(LANE_HEX[j % tr.n]), .2, .2, 1, emit=hexc(LANE_HEX[j % tr.n]), es=.6))))
        # The result of each world: one small marble a lane, left in the cup of its place (the cups of worlds.World, numbered 1 to 4).
        # They stay while the race runs, so the rail keeps a record of every play-out. Made for one track: one race shows at a time.
        rm = [mat(f"result lane{l}", hexc(LANE_HEX[l]), .2, .25, 1, emit=hexc(LANE_HEX[l]), es=.4) for l in range(3)]
        self.res = [[state.hidden(ball(f"result {i + 1}.{l}", RES_R, self.slots[i], rm[l])) for l in range(3)] for i in range(WORLDS)]
        # The game table of the stage, at the left; only close shots and B11 see it.
        # M16: a noise top and a tray beside each seat of each world, on a wooden collar around the table. Hidden until B09.
        tm = Top.mesh(); self.collars, self.tops, self.trays = [], [], []
        for i, sl in enumerate(self.slots):
            self.collars.append(state.hidden(lathe(f"noise collar {i + 1}", [(.21, .07), (.30, .07), (.30, .08), (.21, .08)], sl, [WOOD], n=48)))
            tops, trays = [], []
            for j in range(SEATS):
                a = -math.pi / 2 + j * math.tau / SEATS
                tops.append(Top(f"top {i + 1}.{j}", sl, (.235 * math.cos(a - .32), .235 * math.sin(a - .32), .082), tm))
                trays.append(Tray(f"tray {i + 1}.{j}", sl, (.25 * math.cos(a + .30), .25 * math.sin(a + .30), .082), a + .30 + math.pi / 2, TRAY_CARDS[(i + j) % len(TRAY_CARDS)]))
            for x in tops + trays: state.hidden(x.e)
            self.tops.append(tops); self.trays.append(trays)
        # B09: the coin over the noisy stands, the scale, and the pale first-version Moscow.
        self.coin, self.scale = Coin(RIG, fw), Scale(SCALE_AT, fw)
        self.pale = citydolls.make(7, scale=PALE_H / 2.2)
        if hasattr(self.pale, "ghost"): self.pale.ghost(.4)
        root = lambda d: getattr(d, "unit", d.e)
        state.name("pale_moscow", root(self.pale)); state.name("moscow", root(self.moscow))         # the second make(7) took the name "moscow"
        state.name("small octogen", root(self.small))
        self.chest = empty("fusion chest", root(self.moscow)); self.chest.location = (0, 0, 1.25); state.name("fusion", self.chest)    # the camera target "fusion"
        self.board = kit.board("game_table", table=("9C",), own=("7C", "7D", "7H", "TC"), other=4)
        # The gold pool under the tracks: a wide warm light from above.
        l = D.lights.new("pool", "AREA"); l.shape = "DISK"; l.size = 6.0; l.color = (1, .62, .25); l.energy = 260; l.use_shadow = False
        self.pool = link(D.objects.new("pool", l), RIG); self.pool.location = (0, .2, 3.2)
        self.m17 = None
        for f in PARTS: f(self)

    # -------------------------------------------------- stands
    def make_stands(self, key, hands):
        """One set of candidate stands (M11) for one decision, on both tracks: hands[l] is the list of cards of lane l.
        Call in build(); stands(key) puts them at the gates."""
        self.stands[key] = {tr.kind: [self.worlds_mod.Stand(l + 1, h, key=f"{key} {tr.kind} stand {l + 1}") for l, h in enumerate(hands)]
                            for tr in (self.quiet, self.noisy)}
        return self.stands[key]

    def show_stands(self, key, quiet=1.0, noisy=1.0, rise=1.0):
        """Puts the stands of a decision at the gates; rise 0 to 1 lifts them out of the step."""
        for tr, u in ((self.quiet, quiet), (self.noisy, noisy)):
            for l, st in enumerate(self.stands[key][tr.kind]):
                st.put(tr.gate(l) + Vector((0, 0, -.12 * (1 - sm(rise)))), show=u > 0 and rise > 0)

    # -------------------------------------------------- worlds
    def world_at(self, i): return Vector((RAIL_X0 + RAIL_DX * i, RAIL_Y, RAIL_Z))

    def _deal(self, worlds, key):
        """One set of 12 worlds, each in its slot. The face-up hands of world N come from the named draw `key.world.N`."""
        out = []
        for i in range(WORLDS):
            r = self.kit.rng(f"{key}.world.{i + 1}"); deck = [a + b for a in "6789TJQKA" for b in "SHDC"]; r.shuffle(deck)
            hands = [[deck.pop() for _ in range(HAND)] for _ in range(SEATS)]
            out.append(worlds.World(SEATS, f"{key} world {i + 1}", hands=hands, parent=self.slots[i]))
        return out

    def show_deal(self, key, u=1.0):
        """Shows the worlds of one deal; u grows them in a wave from left to right in 0.12 s steps (B07 9.8)."""
        for i, w in enumerate(self.deals[key]):
            x = outb(cl(u * (WORLDS * .12 + .3) / .3 - i * .12 / .3)) if u < 1 else 1.0
            state.grow(getattr(w, "e", w), x)

    def result(self, i, places, x=1.0, swell=1.0):
        """The marbles of world i in the cups of their places (1 to 4); x grows them (0 hides). Two marbles in one cup sit side by side."""
        w = self.deals[self.cur][i]
        for l, p in enumerate(places):
            m = self.res[i][l]
            if x <= 1e-3 or p is None: state.vis(m, False); continue
            same = [k for k, q in enumerate(places) if q == p]; j = same.index(l); off = (j - (len(same) - 1) / 2) * 2.2 * RES_R
            c = w.cups[p - 1].location; a = math.atan2(c.y, c.x)
            loc = Vector((c.x - math.sin(a) * off, c.y + math.cos(a) * off, w.HT - .012 + .007 + RES_R + .001))     # over the groove ring and the cup
            m.location = loc * swell; m.scale = (x * swell,) * 3; state.vis(m, True)

    def blink(self, i, x):
        """The gold glow of the rim ring of world i, 0 to 1."""
        self.blinkv[i].default_value = 4.0 * x

    def noise(self, i, on=True):
        """Shows the collar, the tops and the trays of world i (all worlds with i None), at rest and upright."""
        for k in range(WORLDS) if i is None else (i,):
            state.vis(self.collars[k], on)
            for x in self.tops[k] + self.trays[k]: state.vis(x.e, on)

    # -------------------------------------------------- chutes
    def _path(self, i, tr, lane):
        a = self.world_at(i) + Vector((0, -.12, -.06)); b = tr.inlet(lane) + Vector((0, 0, .05))
        return (a, a + Vector((0, -.35, -.05)), b + Vector((0, .25, .35)), b)

    def chutes(self, tr, i, on=True):
        state.vis(tr.chutes[i], on)

    # -------------------------------------------------- the base pose
    def pose(self, t, quiet=1.0, noisy=.4, deal=None, small=True):
        """Every part at rest: the dolls in their places, the worlds of `deal`, the horses at the start, and the track lights."""
        self.quiet.dim(quiet); self.noisy.dim(noisy)
        self.cur = deal or self.deal
        self.show_deal(self.cur)
        for tr in (self.quiet, self.noisy): tr.run([0.0] * tr.n, t)
        self.board.put((*BOARD_AT, .02), (0, 0, 0))
        self.moscow.put((*MOSCOW_AT, 0), MOSCOW_YAW, t)
        if small: self.small.put((*SMALL_AT, 0), 0, t)
        state.vis(getattr(self.pale, "unit", self.pale.e), False)    # B09 shows it

    def race(self, tr, table, t0, dt, t, seats=SEATS, shown=WORLDS, plates=True, rest=False, results=True, texts=None):
        """One race at time t (storyboard 1067-1070). For world i at t0 + i dt: its chutes show, three marbles run down in 0.25 s,
        its rim blinks gold, and each horse moves by its step in 0.2 s. With rest=True the race is over and the horses stand at the end.
        texts: the words of the place plates (the story row); by default the means of the table.
        Each world that has played keeps the marbles of its result in the cups of their places (results=False hides them).
        Returns the index of the world that plays now, or None."""
        st = steps(table, seats, shown); n = len(table); now = None; dist = [0.0] * tr.n; moving = set()
        for i in range(n):
            ti = t0 + i * dt
            u = 1.0 if rest else sm(seg(t, ti + .12, ti + .32))
            for l in range(tr.n):
                dist[l] += st[i][l] * u
                if 0 < u < 1 and st[i][l] > 0: moving.add(l)
            if not rest and t > ti + .4: self.blink(i, PLAYED)            # a world that has played keeps a low glow on its rim
            if results and (rest or t >= ti):
                live = not rest and t <= ti + .4; pop = math.sin(math.pi * seg(t, ti, ti + .4)) if live else 0.0
                self.result(i, table[i], 1.0 if rest else outb(seg(t, ti, ti + .15)), 1 + .22 * pop)
            if rest or t < ti or t > ti + .4: continue
            now = i; w = self.deals[self.cur][i]; pop = math.sin(math.pi * seg(t, ti, ti + .4))
            self.chutes(tr, i, True); self.blink(i, pop)
            state.grow(getattr(w, "e", w), 1 + .22 * pop)                 # the world that plays now swells for a moment
            x = seg(t, ti, ti + .25)
            for l in range(tr.n):
                m = tr.marbles[(i % 2) * tr.n + l]
                if x < 1:           # it rolls on top of the tube: .008 + .02 + .002 over the tube axis
                    m.location = bez(*tr.paths[i][l], inc(x) * .3 + x * .7) + Vector((0, 0, .03)); state.vis(m, True)
        tr.run(dist, t, moving)
        if plates: tr.finish(texts or means(table), 1.0 if rest else seg(t, t0 + n * dt, t0 + n * dt + .35))      # texts: the plates of the story row
        return now


# ---------------------------------------------------------------- scene helpers (B07 to B09 and BP-F's scenes)
_REF = None


def say(facts, src):
    """Fills {BFnn} (the number and its unit) and {BFnn:n} (the number alone) from facts.F, as story.py does."""
    import re
    global _REF
    _REF = _REF or re.compile(r"\{(BF[\w.]+?)(:n)?\}")
    return _REF.sub(lambda m: facts.F[m.group(1)].num if m.group(2) else facts.F[m.group(1)].text, src)


class Signs:
    """Words on the stage of one scene: each is a kit.label that faces the camera. make() in build(), show() in pose().
    A sign is (key, words, place in rig units, t0, t1, size); it grows in 0.3 s at t0 and goes in 0.25 s at t1."""
    def __init__(self, kit, rows):
        self.kit, self.rows, self.o = kit, rows, {}
        for key, words, *_ in rows: self.o[key] = kit.label(words, .3)

    def show(self, t, where=None, off=(), fade=None):
        """where: {key or object name: place} for signs that move with a prop; off: object names whose signs are hidden now;
        fade: {object name: 0 to 1}, a factor on the size."""
        for key, words, at, t0, t1, size in self.rows:
            name = key.split("@")[0]
            if name in off: continue
            at = (where or {}).get(name, at)
            x = outb(seg(t, t0, t0 + .3)) * (1 - sm(seg(t, t1 - .25, t1))) * (fade or {}).get(name, 1.0)
            if x > 1e-3: self.kit.face(self.o[key], Vector((where or {}).get(key, at)), s=size / .3 * x)


def plate_signs(kit, places, size=.16, sizes=None, tracks=()):
    """The plates of the scene's story row as Signs at the places that the scene gives ({object name: rig point}).
    The plates "quiet_plateN" and "noisy_plateN" print on the place plates of the tracks instead (track.finish).
    The scene draws all its plates itself (kit.own_plates), so each stands where nothing else stands."""
    P = list(kit.s.plates); kit.own_plates(*{p.obj for p in P}); rows, sizes = [], sizes or {}
    for p in P:
        if p.obj[:-1] in ("quiet_plate", "noisy_plate"): continue
        nxt = [q.t for q in P if q.obj == p.obj and q.t > p.t]
        end = kit.s.len - .6                                        # a plate goes before the scene end, so the border shows the bare stage
        rows.append((f"{p.obj}@{p.t}", p.text, places[p.obj], p.t, min(nxt + [end]), sizes.get(p.obj, size)))
    return Signs(kit, rows)


def plate_texts(kit, kind):
    """The texts and the time of the place plates of one track in the story row: ([text of lane 1, 2, 3], t) or None."""
    P = [p for p in kit.s.plates if p.obj.startswith(kind + "_plate")]
    if not P: return None
    P.sort(key=lambda p: p.obj); return [p.text for p in P], P[0].t


def dolls_module():
    """BP-A's kit/citydolls.py, or the STAND-IN of tests/fusion_stub.py while it is not in the tree. Delete the stand-in branch when it lands."""
    import importlib
    import os
    import sys
    try: return importlib.import_module("kit.citydolls")
    except ModuleNotFoundError as e:
        if e.name != "kit.citydolls": raise
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests"))
    return importlib.import_module("fusion_stub")


def stage(kit, worlds=None, citydolls=None, deals=("B07",)):
    """Makes the fusion stage, once, in build(). worlds and citydolls default to BP-A's kit files.
    deals: the keys of the sets of worlds that the scene needs ("B07", "B08", ...); the first one shows by default."""
    if worlds is None: from . import worlds
    if citydolls is None: citydolls = dolls_module()
    return FusionStage(kit, worlds, citydolls, deals)


# ---------------------------------------------------------------- M17 (BP-F): the pin, the difference rail, the stick
# BP-F: add Pin, Rail and Stick here and one function f(stage) to PARTS. RAIL17 and STRIP17 hold the places.
