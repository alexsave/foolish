"""The test as a barrel organ (S03): the organ, its punched roll, the 96 tables, the two lanterns and the road.
Everything that moves is a part of its own: the crank, the bellows, the roll and the pipes.
get(name) makes a thing at the first call; the names are the keys of MAKERS. Call get() in build()."""
import math

import bpy
import numpy as np
from mathutils import Vector

from . import mats, state
from .actor import Actor
from .ease import outb, sm
from .mats import BLUE, BRASS, GOLD, INK, LABEL, RED, STEEL, WOOD, hexc, mat
from .mesh import ball, box, empty, lathe, link, obj, ring, text
from .rng import nrng

D = bpy.data
TAU = math.tau

ORGAN_LOC = (-2.6, .5, 0)
GRID_C = (1.0, .45)                      # the middle of the 96 tables
PITCH, COLS, ROWS = .42, 12, 8
NEAR = (4.0, .6, 0)
ROAD_Y, ROAD_X0, TILES, TILE_P = -1.6, 3.9, 70, .1
FAR = (ROAD_X0 - TILES * TILE_P - .15, ROAD_Y, 0)
TRACKS, STEPS = 12, 64                  # pipes and notes round the roll
ROLL_R, ROLL_L, ROLL_Z = .2, 1.3, 1.37
READ_BETA = math.radians(40)            # the read line of the roll: this far up from the front
CARD = (.09, .125, .004)                # the card of a table, as the swarm makes it
TABLE_Z = .19                           # where a card lies on a table, over the floor


# ---------------------------------------------------------------- a mesh of many boxes, with UVs and one material slot for each kind
def boxes(name, items, materials):
    """items: (cx, cy, z0, sx, sy, sz, material index). One mesh, flat faces; the faces get the UV of the whole box face."""
    V, F, UV, MI = [], [], [], []
    for cx, cy, z0, sx, sy, sz, mi in items:
        x, y = sx / 2, sy / 2; b = len(V)
        V += [(cx - x, cy - y, z0), (cx + x, cy - y, z0), (cx + x, cy + y, z0), (cx - x, cy + y, z0),
              (cx - x, cy - y, z0 + sz), (cx + x, cy - y, z0 + sz), (cx + x, cy + y, z0 + sz), (cx - x, cy + y, z0 + sz)]
        for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            F.append(tuple(b + i for i in q)); MI.append(mi)
    me = D.meshes.new(name); me.from_pydata(V, [], F)
    me.polygons.foreach_set("material_index", MI)
    for m in materials: me.materials.append(m)
    me.update()
    return me


def panel(name, sx, sy, sz, parent, m, loc, uv, bev=.02):
    """A box whose faces all show the rectangle uv = (u0, v0, u1, v1) of a texture: the painted lacquer of the dolls."""
    x, y = sx / 2, sy / 2
    V = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, sz), (x, -y, sz), (x, y, sz), (-x, y, sz)]
    F = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = D.meshes.new(name); me.from_pydata(V, [], F)
    u0, v0, u1, v1 = uv
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)] * 6, np.float32).ravel())
    me.polygons.foreach_set("use_smooth", [False] * 6); me.materials.append(m); me.update()
    o = obj(name, me, parent, loc=loc)
    if bev: b = o.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = 3
    return o


# ---------------------------------------------------------------- the punched roll
def tune():
    """The notes of the roll: a bool array [track, step]. Seeded, so the same roll plays in every render."""
    r = nrng("organ roll"); B = np.zeros((TRACKS, STEPS), bool); s, tr = 0, 5
    while s < STEPS - 4:
        n = int(r.choice((1, 2, 2, 3))); tr = int(np.clip(tr + r.choice((-2, -1, -1, 0, 1, 1, 2)), 2, 9))
        B[tr, s:s + n] = True
        if r.random() < .55: B[min(tr + int(r.choice((2, 3, 4))), TRACKS - 1), s:s + n] = True
        if s % 8 == 0: B[int(r.choice((0, 1))), s:s + 3] = True          # the bass on each 8th step
        s += n + int(r.choice((0, 1, 1)))
    B[5, STEPS - 4:STEPS - 1] = True; B[0, STEPS - 4:STEPS - 1] = True    # it ends on the tonic
    return B


def roll_image(B):
    """The holes as an image: R is 1 in a hole. 16 px for a step and for a track."""
    px = 16; H, W = TRACKS * px, STEPS * px; a = np.zeros((H, W), np.float32)
    for t in range(TRACKS):
        for s in range(STEPS):
            if B[t, s]:
                x0, x1 = s * px + (0 if s == 0 or not B[t, s - 1] else -px // 2 + 2) + 3, (s + 1) * px - (3 if s == STEPS - 1 or not B[t, s + 1] else 0) - 3
                a[t * px + 3:(t + 1) * px - 3, x0:x1 + (px // 2 - 2 if s < STEPS - 1 and B[t, s + 1] else 0)] = 1
    im = D.images.new("roll_holes", W, H, alpha=False, float_buffer=False); im.colorspace_settings.name = "Non-Color"
    rgba = np.zeros((H, W, 4), np.float32); rgba[..., 0] = rgba[..., 1] = rgba[..., 2] = a; rgba[..., 3] = 1
    im.pixels.foreach_set(rgba.ravel()); im.pack(); return im


def roll_material(im):
    """Paper with holes. Dials: .glow is the light of every hole, .read is where the read line stands round the roll."""
    m = mat("roll", hexc("#8a5a2c"), 0, .6); nt = m.node_tree; nd, ln = nt.nodes, nt.links; b = nd["Principled BSDF"]
    uv = nd.new("ShaderNodeTexCoord"); tx = nd.new("ShaderNodeTexImage"); tx.image = im; tx.interpolation = "Closest"; tx.extension = "EXTEND"
    sp = nd.new("ShaderNodeSeparateXYZ"); ln.new(uv.outputs["UV"], tx.inputs[0]); ln.new(uv.outputs["UV"], sp.inputs[0])
    def M(op, a, c=None):
        x = nd.new("ShaderNodeMath"); x.operation = op
        for i, v in enumerate((a, c)):
            if v is None: continue
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: ln.new(v, x.inputs[i])
        return x.outputs[0]
    read, glow = nd.new("ShaderNodeValue"), nd.new("ShaderNodeValue"); read.outputs[0].default_value = 0; glow.outputs[0].default_value = .0
    d = M("SUBTRACT", M("FRACT", M("ADD", M("SUBTRACT", sp.outputs[0], read.outputs[0]), .5)), .5)
    head = M("EXPONENT", M("MULTIPLY", M("POWER", M("DIVIDE", d, .03), 2.0), -1.0))
    hole = tx.outputs[0]; mk = nd.new("ShaderNodeSeparateColor"); ln.new(hole, mk.inputs[0]); hole = mk.outputs[0]
    mx = nd.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[7].default_value = (.01, .008, .008, 1); mx.inputs[6].default_value = (*hexc("#8a5a2c"), 1)
    ln.new(hole, mx.inputs[0]); ln.new(mx.outputs[2], b.inputs["Base Color"])
    ln.new(M("MULTIPLY", hole, M("ADD", glow.outputs[0], M("MULTIPLY", head, 7.0))), b.inputs["Emission Strength"]); b.inputs["Emission Color"].default_value = (1, .55, .12, 1)
    ro = read.outputs[0]; go = glow.outputs[0]
    return m, ro, go


# ---------------------------------------------------------------- the organ
class Organ(Actor):
    """.set(turns, breath, glow) puts every moving part: crank, bellows, roll and pipes."""
    def __init__(self):
        super().__init__("organ", ORGAN_LOC, (0, -.7, .6), (0, 0, .75), lsize=.13, guard=False)
        e = self.e; self.B = tune()
        lac, c, k = mats.painted("organ", "doll0.png", "doll0_m.png", .3)
        uv = (.02, .05, .40, .40)
        panel("body", 1.6, 1.1, 1.15, e, lac, (0, 0, 0), uv, .03)
        panel("plinth", 1.7, 1.2, .08, e, lac, (0, 0, 0), (.02, .02, .4, .05), .02)
        for z in (.08, 1.15 - .02): box("trim", 1.64, 1.14, .035, e, GOLD, (0, 0, z - .005), .012)
        panel("cap", 1.64, 1.14, .05, e, lac, (0, 0, 1.15), (.02, .05, .40, .15), .02)
        box("frontpanel", 1.5, .02, .95, e, mats.INK, (0, -.555, .15), .008); box("frontframe", 1.54, .02, .99, e, GOLD, (0, -.552, .13), .008)
        # the pipes
        self.pipes, self.pipe_dial = [], []
        for i in range(TRACKS):
            x = (i - (TRACKS - 1) / 2) * .122; h = .50 + .30 * abs(math.sin((i + .5) / TRACKS * math.pi * 1.0)) + (.05 if i % 2 else 0)
            m = mat(f"pipe{i}", (.95, .56, .14), 1, .2, emit=(1, .5, .1), es=0)
            p = empty(f"pipe{i}", e); p.location = (x, -.62, .16)
            lathe("pp", [(1e-4, 0), (.052, 0), (.055, .02), (.055, h), (.05, h + .015), (1e-4, h + .015)], p, [m], n=24)
            ring("pr", .056, .008, p, GOLD, (0, 0, h * .55)); self.pipes.append((p, h)); self.pipe_dial.append(mats.dial(m))
        # the crank, on the right side
        self.crank = empty("crank", e); self.crank.location = (.82, 0, .60)
        lathe("sh", [(.03, 0), (.03, .16)], self.crank, [STEEL], n=16).rotation_euler = (0, math.pi / 2, 0)
        w = empty("wheel", self.crank); w.location = (.16, 0, 0); self.wheel = w
        lathe("fw", [(1e-4, 0), (.27, 0), (.285, .02), (.285, .05), (.27, .06), (1e-4, .06)], w, [mats.INK], n=48).rotation_euler = (0, math.pi / 2, 0)
        ring("fr", .282, .012, w, GOLD, (.055, 0, 0), (0, math.pi / 2, 0))
        for i in range(4):
            a = i * math.pi / 2; q = box("sp", .03, .035, .26, w, GOLD, (.06, 0, 0), .006); q.rotation_euler = (a, 0, 0); q.location = (.06, 0, 0)
        ball("hub", .05, w, GOLD, (.06, 0, 0))
        arm = box("arm", .03, .035, .27, w, BRASS, (.085, 0, 0), .008)
        self.knob = lathe("kn", [(1e-4, 0), (.032, 0), (.04, .04), (.04, .12), (.02, .15), (1e-4, .15)], w, [RED], (.12, 0, .27), 20); self.knob.rotation_euler = (0, math.pi / 2, 0)
        # the bellows, on the left side: a top board that lifts, with ribs between
        self.ribs = []; bw, bd = .5, .66
        box("bbot", bw + .04, bd + .04, .04, e, WOOD, (-1.18, 0, .20), .012)
        self.btop = box("btop", bw + .04, bd + .04, .04, e, WOOD, (-1.18, 0, .30), .012)
        for j in range(6): self.ribs.append(box("rib", bw, bd, .018, e, mats.LEATHER if j % 2 else BRASS, (-1.18, 0, .24), .006))
        box("btube", .3, .2, .04, e, WOOD, (-.95, 0, .78), .01)
        # the roll on top
        im = roll_image(self.B); self.roll_mat, self.read, self.glow = roll_material(im)
        self.roll_root = empty("rollspin", e); self.roll_root.location = (0, 0, ROLL_Z)
        cyl = lathe("roll", [(ROLL_R, -ROLL_L / 2), (ROLL_R, ROLL_L / 2)], self.roll_root, [self.roll_mat], n=96, smooth=False)
        cyl.rotation_euler = (0, math.pi / 2, 0)
        for s in (-1, 1):
            lathe("cap", [(1e-4, 0), (ROLL_R + .02, 0), (ROLL_R + .02, .03), (1e-4, .03)], self.roll_root, [GOLD], (s * (ROLL_L / 2 + .0), 0, 0), 48).rotation_euler = (0, math.pi / 2 * s, 0)
            box("brk", .04, .06, ROLL_Z - 1.2, e, WOOD, (s * (ROLL_L / 2 + .06), 0, 1.2), .01)
        box("rail", ROLL_L + .1, .03, .03, e, GOLD, (0, -ROLL_R - .06, ROLL_Z - .02), .008)       # the read rail
        self.signs = [state.hidden(text(w, .085, e, LABEL, (0, -.575, 1.045), depth=.01)) for w in ("human pace", "full load")]

    def read_u(self, roll_turns):
        """The place round the roll that the read line touches, 0 to 1."""
        return ((-READ_BETA - (-roll_turns * TAU)) / TAU) % 1.0

    def set(self, turns, breath=0.0, glow=.0):
        """turns: crank turns so far. breath 0 to 1 lifts the bellows without the crank. glow is the light of the holes."""
        ct = turns; rt = turns / 8.0
        self.wheel.rotation_euler = (-ct * TAU, 0, 0)
        op = min(1.0, .3 * breath + .7 * (.5 - .5 * math.cos(ct * TAU)))
        z0, z1 = .22, .22 + .05 + .30 * op
        self.btop.location = (-1.18, 0, z1)
        for j, r in enumerate(self.ribs):
            f = (j + .5) / len(self.ribs); r.location = (-1.18, 0, z0 + (z1 - z0) * f); r.scale = (1.0 + (.06 if j % 2 else -.02), 1.0 + (.06 if j % 2 else -.02), 1)
        self.roll_root.rotation_euler = (-rt * TAU, 0, 0)
        u = self.read_u(rt); self.read.default_value = u; self.glow.default_value = glow
        k = int(math.floor(u * STEPS)) % STEPS; f = u * STEPS - math.floor(u * STEPS)
        for i, ((p, h), dial) in enumerate(zip(self.pipes, self.pipe_dial)):
            now = float(self.B[i, k]); prev = float(self.B[i, (k - 1) % STEPS]); g = now * sm(f * 3) + prev * (1 - sm(f * 3)) if now != prev else now
            p.location = (p.location.x, -.62, .16 + .03 * g); dial.default_value = 1.1 * g
        return u


# ---------------------------------------------------------------- the 96 tables
def table_items(cx, cy):
    L = .30
    it = [(cx, cy, 0, .07, .07, .15, 2), (cx, cy, .15, L + .01, L + .01, .022, 1), (cx, cy, .165, L - .035, L - .035, .02, 0)]
    for s in (-1, 1):
        it.append((cx + s * .127, cy, .185, .014, .075, .105, 2))
        it.append((cx + s * .119, cy, .19, .004, .062, .09, 3))
    return it


class Grid(Actor):
    """96 tables in 8 row meshes. .row(j) is the object of row j. .spot(i, j, end) is where a card lies, in rig units."""
    def __init__(self):
        super().__init__("grid", (GRID_C[0], GRID_C[1], 0), (0, -1.9, .3), (0, 0, .2), lsize=.12)
        screen = mat("tscreen", (.02, .02, .02), 0, .2, emit=(.02, .4, .2), es=1.2)
        ms = [mats.FELT, GOLD, INK, screen]
        self.rows = []
        for j in range(ROWS):
            items = []
            for i in range(COLS): items += table_items((i - (COLS - 1) / 2) * PITCH, 0)
            me = boxes(f"row{j}", items, ms); o = obj(f"row{j}", me, self.e, loc=(0, (j - (ROWS - 1) / 2) * PITCH, 0))
            bv = o.modifiers.new("b", "BEVEL"); bv.width = .004; bv.segments = 1; bv.limit_method = "ANGLE"
            self.rows.append(o)

    def table_xy(self):
        """The middle of each table in rig units, shape (96, 2): index = j * 12 + i."""
        return np.array([(GRID_C[0] + (i - (COLS - 1) / 2) * PITCH, GRID_C[1] + (j - (ROWS - 1) / 2) * PITCH) for j in range(ROWS) for i in range(COLS)], np.float32)


# ---------------------------------------------------------------- the lanterns and the road
def lantern(key, loc, label=None):
    a = Actor(key, loc, (0, -.3, .45), (0, 0, .45), lsize=.12, label=label, plate_at=(0, -.4, .0), tilt=.25); e = a.e
    g = mat(key + "_glass", (.95, .75, .4), 0, .15, 1, emit=(1, .55, .12), es=0.0); a.glass = mats.dial(g)
    lathe("lb", [(1e-4, 0), (.17, 0), (.18, .03), (.14, .06), (.10, .10), (1e-4, .10)], e, [GOLD], n=32)
    lathe("lg", [(.10, .10), (.15, .24), (.14, .42), (.10, .56)], e, [g], n=32)
    for i in range(4):
        q = i * math.pi / 2 + math.pi / 4; box("lr", .016, .016, .46, e, GOLD, (math.sin(q) * .13, -math.cos(q) * .13, .10), .004)
    lathe("lc", [(.12, .56), (.15, .58), (.06, .70), (.02, .76), (1e-4, .78)], e, [GOLD], n=32); ring("lh", .05, .008, e, GOLD, (0, 0, .82), (math.pi / 2, 0, 0))
    ripple = mat(key + "_ripple", (0, 0, 0), emit=(1, .5, .1), es=0.0); a.ripple_dial = mats.dial(ripple)
    a.ripple = state.hidden(ring(key + "_rp", 1.0, .012, e, ripple, (0, 0, .03), n=64))
    return a


class Road(Actor):
    """70 gold tiles on one mesh, one tile for each millisecond. .lit(x) lights x tiles of the 70, from the near end (a float lights a tile partly)."""
    def __init__(self):
        super().__init__("road", (ROAD_X0, ROAD_Y, 0), (0, 0, 0))
        items, idx = [], []
        for i in range(TILES): items.append((- (i + .5) * TILE_P, 0, 0, TILE_P * .84, .13, .018, 0)); idx += [i] * 8
        me = boxes("road", items, [])
        m = mat("road", (.35, .22, .06), 1, .3, emit=(1, .55, .12), es=0); nt = m.node_tree; nd, ln = nt.nodes, nt.links
        me.attributes.new("tile", "FLOAT", "POINT"); me.attributes["tile"].data.foreach_set("value", np.array(idx, np.float32))
        at = nd.new("ShaderNodeAttribute"); at.attribute_name = "tile"; at.attribute_type = "GEOMETRY"
        self.lit_dial = nd.new("ShaderNodeValue"); self.lit_dial.outputs[0].default_value = 0.0
        sub = nd.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; ln.new(self.lit_dial.outputs[0], sub.inputs[0]); ln.new(at.outputs["Fac"], sub.inputs[1])
        cl = nd.new("ShaderNodeMath"); cl.operation = "MULTIPLY"; cl.use_clamp = True; ln.new(sub.outputs[0], cl.inputs[0]); cl.inputs[1].default_value = 1.0
        st = nd.new("ShaderNodeMath"); st.operation = "MULTIPLY"; ln.new(cl.outputs[0], st.inputs[0]); st.inputs[1].default_value = 6.0
        b = nd["Principled BSDF"]; ln.new(st.outputs[0], b.inputs["Emission Strength"]); b.inputs["Emission Color"].default_value = (1, .55, .12, 1)
        mx = nd.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (.2, .12, .03, 1); mx.inputs[7].default_value = (1, .66, .22, 1)
        ln.new(cl.outputs[0], mx.inputs[0]); ln.new(mx.outputs[2], b.inputs["Base Color"])
        me.materials.append(m); self.mesh_obj = obj("road", me, self.e, loc=(0, 0, 0))

    def lit(self, x): self.lit_dial.outputs[0].default_value = x


MADE = {}
def make_all():
    if MADE: return
    o = Organ(); MADE["organ"] = o
    MADE["roll"] = Actor("roll", (0, 0, ROLL_Z), (0, -.4, 0), (0, 0, 0), parent=o.e, lsize=.075, plate_at=(0, -.30, .32), tilt=.35)
    MADE["grid"] = Grid(); MADE["road"] = Road()
    MADE["lantern_near"] = lantern("lantern_near", NEAR); MADE["lantern_far"] = lantern("lantern_far", FAR)


MAKERS = {k: (lambda k=k: MADE[k]) for k in ("organ", "roll", "grid", "road", "lantern_near", "lantern_far")}
def get(name):
    make_all(); return MADE[name]
def on(k): return []
