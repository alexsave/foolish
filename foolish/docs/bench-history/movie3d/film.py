"""The main pass: the dolls, the town, the cards and the camera. Run by Blender:
    Blender -b --factory-startup -P film.py -- TEXDIR OUTDIR FROM TO [STEP] [--scale 50] [--samples 16]
Each frame is a pure function of its number, so any range renders alone. A frame that exists is skipped."""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import story as S
from story import Q, DELTA, R, TR, INTRO, FIN, COUNT0, COUNT1, HOLD, TOTAL, N, hops

argv = sys.argv[sys.argv.index("--") + 1:]
opt = lambda name, d: type(d)(argv[argv.index(name) + 1]) if name in argv else d
TEX, OUT = argv[0], argv[1]
RNG = random.Random(0x5eed)       # the one source of random draws

H = 2.4
SEAM = 1.0
P = Vector((-2.75, 4.4, 0))       # where a used doll stands, in the frame of the next row
D = bpy.data
for o in list(D.objects):
    D.objects.remove(o)
scene = bpy.context.scene

# ---------------------------------------------------------------- easing
def cl(x): return 0.0 if x < 0 else 1.0 if x > 1 else x
def seg(t, a, b): return cl((t - a) / (b - a))
def sm(x): x = cl(x); return x * x * (3 - 2 * x)
def smer(x): x = cl(x); return x ** 3 * (x * (6 * x - 15) + 10)
def outb(x): x = cl(x) - 1; return 1 + 2.4 * x ** 3 + 1.4 * x * x      # overshoots, then settles
def inc(x): x = cl(x); return x * x * x
def lerp(a, b, x): return a + (b - a) * x

# ---------------------------------------------------------------- materials
def mat(name, color, metal=0.0, rough=0.35, coat=0.0, emit=None, es=0.0):
    m = D.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = .06
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = es
    return m

def hexc(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)

GOLD = mat("gold", (.95, .56, .14), 1, .2)
INK = mat("ink", (.006, .005, .005), 0, .25, 1)
RED = mat("red", hexc("#b5160a"), 0, .3, 1)
WOOD = mat("wood", hexc("#b87a3c"), 0, .55)
CREAM = mat("cream", hexc("#f3e2bd"), 0, .5, .3)
GREEN = mat("green", hexc("#0c7a4d"), 0, .3, 1)
DKGREEN = mat("dkgreen", hexc("#04331f"), 0, .3, 1)
ORANGE = mat("orange", hexc("#d2500c"), 0, .3, 1)
BLUE = mat("blue", hexc("#1550b8"), 0, .3, 1)
STEEL = mat("steel", (.5, .55, .62), 1, .3)
LABEL = mat("label", (.95, .60, .18), .35, .35, emit=(1, .52, .10), es=.55)
GLOW = mat("glow", (0, 0, 0), emit=(1, .55, .14), es=9)
GLOWB = mat("glowb", (0, 0, 0), emit=(.15, .5, 1), es=9)
GLOWO = mat("glowo", (0, 0, 0), emit=(1, .25, .03), es=6)
GLOWR = mat("glowr", (0, 0, 0), emit=(1, .04, .02), es=7)

def img(name, data=False):
    i = D.images.load(os.path.join(TEX, name))
    if data:
        i.colorspace_settings.name = "Non-Color"
    return i

def painted(name, ci, mi, rough=.28):
    """Lacquer with gold leaf: the mask turns paint to metal and lifts it a little."""
    m = mat(name, (1, 1, 1), 0, rough, 1)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    c = nt.nodes.new("ShaderNodeTexImage"); c.image = img(ci); c.extension = "REPEAT"
    k = nt.nodes.new("ShaderNodeTexImage"); k.image = img(mi, True)
    nt.links.new(c.outputs[0], b.inputs["Base Color"])
    mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = .55; nt.links.new(k.outputs[0], mu.inputs[0]); nt.links.new(mu.outputs[0], b.inputs["Metallic"])
    bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = .25; bu.inputs["Distance"].default_value = .02
    nt.links.new(k.outputs[0], bu.inputs["Height"]); nt.links.new(bu.outputs[0], b.inputs["Normal"])
    return m, c, k

def striped(name, c1, c2, n, twist):
    """The spiral stripes of a St. Basil's dome, from the UV of a lathe."""
    m = mat(name, c1, 0, .28, 1); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    uv = nt.nodes.new("ShaderNodeUVMap"); sp = nt.nodes.new("ShaderNodeSeparateXYZ")
    a = nt.nodes.new("ShaderNodeMath"); a.operation = "MULTIPLY_ADD"; a.inputs[1].default_value = n
    v = nt.nodes.new("ShaderNodeMath"); v.operation = "MULTIPLY"; v.inputs[1].default_value = twist
    f = nt.nodes.new("ShaderNodeMath"); f.operation = "FRACT"
    r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "CONSTANT"
    e = r.color_ramp.elements; e[0].color = (*c1, 1); e[1].position = .42; e[1].color = (*c2, 1)
    g1 = e.new(.5); g1.color = (*c2, 1); e.new(.93).color = (*c1, 1)
    nt.links.new(uv.outputs[0], sp.inputs[0]); nt.links.new(sp.outputs[0], a.inputs[0]); nt.links.new(sp.outputs[1], v.inputs[0])
    nt.links.new(v.outputs[0], a.inputs[2]); nt.links.new(a.outputs[0], f.inputs[0]); nt.links.new(f.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], b.inputs["Base Color"])
    return m

# ---------------------------------------------------------------- meshes
def link(o, parent=None):
    scene.collection.objects.link(o)
    o.rotation_mode = "XYZ"
    if parent: o.parent = parent
    return o

def empty(name, parent=None):
    return link(D.objects.new(name, None), parent)

def obj(name, me, parent=None, mats=(), loc=(0, 0, 0)):
    o = link(D.objects.new(name, me), parent)
    if not len(me.materials):
        for m in mats: me.materials.append(m)
    o.location = loc
    return o

def lathe_mesh(name, prof, n=64, mi=None, vmap=None, uoff=0.0, smooth=True):
    """prof = [(r, z)]; mi = material per ring span; vmap(z) = v coordinate."""
    V, F, UV, MI = [], [], [], []
    L = len(prof)
    for r, z in prof:
        for i in range(n):
            a = i / n * math.tau
            V.append((r * math.sin(a), -r * math.cos(a), z))   # a = 0 faces the viewer (-y)
    z0, z1 = min(p[1] for p in prof), max(p[1] for p in prof)
    vm = vmap or (lambda z: (z - z0) / max(1e-6, z1 - z0))
    for j in range(L - 1):
        for i in range(n):
            k = (i + 1) % n
            F.append((j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i))
            u0, u1 = i / n + uoff, (i + 1) / n + uoff
            UV += [(u0, vm(prof[j][1])), (u1, vm(prof[j][1])), (u1, vm(prof[j + 1][1])), (u0, vm(prof[j + 1][1]))]
            MI.append(mi[j] if mi else 0)
    me = D.meshes.new(name); me.from_pydata(V, [], F)
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", np.array(UV, dtype=np.float32).ravel())
    me.polygons.foreach_set("material_index", MI)
    me.polygons.foreach_set("use_smooth", [smooth] * len(F))
    me.update()
    return me

def lathe(name, prof, parent, mats, loc=(0, 0, 0), n=48, mi=None, smooth=True):
    o = obj(name, lathe_mesh(name, prof, n, mi, smooth=smooth), parent, mats, loc)
    if smooth:
        o.modifiers.new("es", "EDGE_SPLIT").split_angle = math.radians(38)
    return o

def box(name, sx, sy, sz, parent, m, loc=(0, 0, 0), bev=.02):
    x, y = sx / 2, sy / 2
    me = D.meshes.new(name)
    me.from_pydata([(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, sz), (x, -y, sz), (x, y, sz), (-x, y, sz)], [],
                   [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    o = obj(name, me, parent, [m], loc)
    if bev:
        b = o.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = 3
    return o

def ring(name, r, w, parent, m, loc=(0, 0, 0), rot=(0, 0, 0), n=64):
    prof = [(r + w * math.cos(a / 12 * math.tau), w * math.sin(a / 12 * math.tau)) for a in range(13)]
    o = obj(name, lathe_mesh(name, prof, n), parent, [m], loc); o.rotation_euler = rot
    return o

def ball(name, r, parent, m, loc=(0, 0, 0)):
    return obj(name, lathe_mesh(name, [(max(1e-4, r * math.sin(a / 16 * math.pi)), -r * math.cos(a / 16 * math.pi)) for a in range(17)], 32), parent, [m], loc)

FONTB = D.fonts.load(os.path.join(TEX, "Oswald.ttf"))
FONTS = D.fonts.load("/System/Library/Fonts/Supplemental/Georgia Bold.ttf")
def text(s, size, parent, m, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), font=None, depth=.02, align="CENTER"):
    c = D.curves.new("t_" + s, "FONT"); c.body = s; c.size = size; c.font = font or FONTB
    c.extrude = depth; c.bevel_depth = depth * .3; c.offset = -depth * .3; c.align_x = align; c.align_y = "CENTER"; c.resolution_u = 4
    o = link(D.objects.new("t_" + s, c), parent); c.materials.append(m); o.location = loc; o.rotation_euler = rot
    return o

# ---------------------------------------------------------------- floor, sky, dust
AIR = []
ERA = [((.034, .0075, .0035), (1, .50, .22)), ((.0022, .0150, .0125), (.30, 1, .62)), ((.036, .0040, .0060), (1, .30, .12)), ((.0032, .0085, .034), (.30, .55, 1)), ((.0150, .0050, .026), (1, .55, .30))]
def era(t):
    """The air and the rim light at time t, blended over each change of platform."""
    a = [np.array(ERA[0][0] + ERA[0][1])]; c = a[0]
    for e, x in ((1, R[1]["t0"] + .8), (2, R[8]["t0"] + .8), (3, R[10]["t0"] + 2.2), (4, COUNT0)): c = c + (np.array(ERA[e][0] + ERA[e][1]) - c) * sm(seg(t, x, x + 1.8))
    return c[:3], c[3:]
def floor():
    me = lathe_mesh("floor", [(1e-3, 0)] + [(10 ** (-2 + i / 10), 0) for i in range(42)], 96)
    for p in me.polygons: p.flip()
    m, c, k = painted("floor", "floor.png", "floor_m.png", .21)
    nt = m.node_tree; nd, ln = nt.nodes, nt.links
    b = nd["Principled BSDF"]
    b.inputs["Coat Weight"].default_value = 0
    def M(op, a, b=None, c=None):
        x = nd.new("ShaderNodeMath"); x.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: ln.new(v, x.inputs[i])
        return x.outputs[0]
    geo = nd.new("ShaderNodeNewGeometry"); sp = nd.new("ShaderNodeSeparateXYZ"); ln.new(geo.outputs["Position"], sp.inputs[0])
    th = M("ARCTAN2", sp.outputs[1], sp.outputs[0])
    r2 = M("ADD", M("MULTIPLY", sp.outputs[0], sp.outputs[0]), M("MULTIPLY", sp.outputs[1], sp.outputs[1]))
    lr = M("MULTIPLY", M("LOGARITHM", M("ADD", r2, 1e-9), math.e), .5)
    u = M("DIVIDE", M("MULTIPLY_ADD", th, 11.0, M("MULTIPLY", lr, -2.0)), math.tau)
    v = M("DIVIDE", M("MULTIPLY_ADD", th, -2.0, M("MULTIPLY", lr, -11.0)), math.tau)
    cb = nd.new("ShaderNodeCombineXYZ"); ln.new(u, cb.inputs[0]); ln.new(v, cb.inputs[1])
    ln.new(cb.outputs[0], c.inputs[0]); ln.new(cb.outputs[0], k.inputs[0])
    # The inlay goes dark with distance from the camera, so the far floor is plain lacquer.
    cam = nd.new("ShaderNodeCameraData")
    far = nd.new("ShaderNodeValue"); far.name = "FAR"; far.outputs[0].default_value = 10
    fade = M("SUBTRACT", 1.0, M("SMOOTH_MIN", M("DIVIDE", cam.outputs["View Distance"], far.outputs[0]), 1.0, .3))
    mx = nd.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (.004, .0035, .0035, 1)
    ln.new(M("MULTIPLY", fade, .75), mx.inputs[0]); ln.new(c.outputs[0], mx.inputs[7]); ln.new(mx.outputs[2], b.inputs["Base Color"])
    ln.new(M("MULTIPLY", k.outputs[0], M("MULTIPLY", fade, .9)), b.inputs["Metallic"])
    ln.new(M("MULTIPLY", fade, .5), b.inputs["Specular IOR Level"]); air = nd.new("ShaderNodeRGB"); ln.new(air.outputs[0], b.inputs["Emission Color"]); AIR.append(air.outputs[0]); ln.new(M("SUBTRACT", 1.0, fade), b.inputs["Emission Strength"])
    return obj("floor", me, None, [m]), far

FLOOR, FAR = floor()

def world():
    w = D.worlds.new("w"); scene.world = w; w.use_nodes = True; nt = w.node_tree; nd, ln = nt.nodes, nt.links
    bg = nd["Background"]; lp = nd.new("ShaderNodeLightPath"); tc = nd.new("ShaderNodeTexCoord"); sp = nd.new("ShaderNodeSeparateXYZ")
    ln.new(tc.outputs["Generated"], sp.inputs[0])
    sky = nd.new("ShaderNodeValToRGB"); e = sky.color_ramp.elements   # seen by the camera: a warm horizon in the dark
    e[0].position = .5; e[0].color = (0, 0, 0, 1); e[1].position = .78; e[1].color = (.0025, .0018, .004, 1)
    mr = nd.new("ShaderNodeMapRange"); mr.inputs[1].default_value = -1; ln.new(sp.outputs[2], mr.inputs[0]); ln.new(mr.outputs[0], sky.inputs[0])
    stu = nd.new("ShaderNodeValToRGB"); s = stu.color_ramp.elements    # seen by reflections: soft box bands for the gold
    s[0].position = .5; s[0].color = (.02, .012, .01, 1); s[1].position = 1; s[1].color = (.05, .05, .07, 1)
    for p, c in ((.60, (.04, .03, .03, 1)), (.66, (.75, .52, .34, 1)), (.72, (.75, .52, .34, 1)), (.78, (.06, .05, .06, 1))): s.new(p).color = c
    ln.new(mr.outputs[0], stu.inputs[0])
    mx = nd.new("ShaderNodeMix"); mx.data_type = "RGBA"; ln.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); ln.new(stu.outputs[0], mx.inputs[6]); pass
    air = nd.new("ShaderNodeRGB"); AIR.append(air.outputs[0]); up = nd.new("ShaderNodeMapRange"); up.interpolation_type = "SMOOTHSTEP"; up.inputs[1].default_value = -.02; up.inputs[2].default_value = .55; up.inputs[3].default_value = 1; up.inputs[4].default_value = .12
    sc = nd.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; ln.new(sp.outputs[2], up.inputs[0]); ln.new(air.outputs[0], sc.inputs[0]); ln.new(up.outputs[0], sc.inputs["Scale"]); ln.new(sc.outputs[0], mx.inputs[7])
    ln.new(mx.outputs[2], bg.inputs[0])
world()

RIG = empty("rig")                # the frame of the current row: turns and shrinks by one doll step per row

def dust():
    """Gold dust with a log-radial spread, so its density looks the same at every scale."""
    V, F = [], []
    for i in range(620):
        r, a = math.exp(RNG.uniform(math.log(.25), math.log(16))), RNG.uniform(0, math.tau)
        c = Vector((r * math.cos(a), r * math.sin(a), r * RNG.uniform(.02, .8))); s = r * RNG.uniform(.0008, .0024); b = len(V)
        V += [c + Vector(p) * s for p in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        F += [(b + x, b + y, b + z) for x, y, z in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
    me = D.meshes.new("dust"); me.from_pydata(V, [], F)
    return obj("dust", me, None, [mat("dust", (0, 0, 0), emit=(1, .5, .16), es=10)])
DUST = dust()

# ---------------------------------------------------------------- the dolls
PROF = [(.0, .0), (.58, .0), (.62, .03), (.66, .08), (.74, .2), (.80, .34), (.845, .5), (.86, .66), (.855, .82), (.835, .95), (.82, 1.0)]
TOPP = [(.82, 1.0), (.80, 1.07), (.765, 1.16), (.71, 1.27), (.64, 1.39), (.595, 1.48), (.58, 1.55), (.59, 1.63), (.61, 1.73), (.615, 1.83), (.60, 1.94), (.555, 2.06), (.48, 2.18), (.37, 2.28), (.24, 2.35), (.1, 2.39), (.0, 2.4)]

def smooth_prof(p, n=4):
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(0, i - 1)], p[i], p[i + 1], p[min(len(p) - 1, i + 2)]
        for j in range(n):
            u = j / n
            out.append(tuple(.5 * (2 * b[x] + (c[x] - a[x]) * u + (2 * a[x] - 5 * b[x] + 4 * c[x] - d[x]) * u * u + (3 * b[x] - a[x] - 3 * c[x] + d[x]) * u ** 3) for x in (0, 1)))
    return [(max(1e-4, r), z) for r, z in out] + [(max(1e-4, p[-1][0]), p[-1][1])]

def shells():
    b = [(1e-4, 0.0), (.57, 0.0)] + smooth_prof(PROF[1:])
    bi = [(r * .93, max(.06, z)) for r, z in reversed(smooth_prof(PROF[2:]))] + [(1e-4, .06)]
    tp = smooth_prof(TOPP); ti = [(max(1e-4, r * .93), 1.0 + (z - 1.0) * .955) for r, z in reversed(tp)]
    mk = lambda o, i, nm: lathe_mesh(nm, o + i, 96, [0] * (len(o) - 1) + [1] * len(i), vmap=lambda z: z / H, uoff=.5)
    return mk(b, bi, "bot"), mk(tp, ti, "top")
BOT, TOP = shells()

class Doll:
    def __init__(self, k):
        self.k = k
        m, _, _ = painted(f"doll{k}", f"doll{k}.png", f"doll{k}_m.png")
        self.e = empty(f"doll{k}")
        self.parts = []
        for me in (BOT, TOP):
            c = me.copy(); c.materials.append(m); c.materials.append(WOOD)
            o = obj(f"d{k}", c, self.e); self.parts.append(o)
        self.bot, self.top = self.parts
DOLL = [Doll(k) for k in range(14)]

# ---------------------------------------------------------------- buildings (in the frame of the rig)
PART = {}
def part(name, loc, port, label=None, lsize=.2):
    e = empty(name, RIG); e.location = loc
    PART[name] = dict(e=e, loc=Vector(loc), port=Vector(loc) + Vector(port))
    if label:
        w = .115 * len(label) * lsize / .2 + .25
        pl = box(name + "_pl", max(w, .6), .16, lsize * 1.5, e, INK, (0, -.62, 0), .025)
        box(name + "_pe", max(w, .6) + .05, .13, lsize * 1.5 + .05, e, GOLD, (0, -.60, 0), .02)
        text(label, lsize, e, LABEL, (0, -.71, lsize * .76), depth=.012)
    return e

def onion(parent, z, r, m, cross=True):
    p = [(.55, 0), (.62, .06), (.86, .25), (1.0, .55), (.93, .9), (.66, 1.25), (.34, 1.55), (.14, 1.85), (.05, 2.1), (.0, 2.2)]
    o = lathe("onion", [(a * r, b * r) for a, b in smooth_prof(p, 3)], parent, [m], (0, 0, z), 48)
    ring("ob", r * .6, r * .09, parent, GOLD, (0, 0, z))
    if cross:
        ball("ok", r * .13, parent, GOLD, (0, 0, z + 2.22 * r)); lathe("os", [(r * .035, 0), (r * .02, r * .6)], parent, [GOLD], (0, 0, z + 2.25 * r), 12)
    return o

def tower(parent, r, h, m, loc=(0, 0, 0), bands=(.1, .9), win=6):
    x, y, z = loc
    e = empty("tw", parent); e.location = loc
    lathe("tw", [(r * 1.12, 0), (r * 1.12, .07), (r, .1), (r * .94, h - .08), (r * 1.12, h - .03), (r * 1.12, h)], e, [m], n=40)
    for b in bands: ring("tb", r * 1.02, r * .055, e, GOLD, (0, 0, .07 + b * (h - .12)))
    for i in range(win):
        a = (i + .5) / win * math.tau
        w = box("win", r * .3, .03, h * .2, e, GLOW, (math.sin(a) * r * .97, -math.cos(a) * r * .97, h * .52), .012); w.rotation_euler = (0, 0, a)
    return e

S_GG = striped("gg", hexc("#0c7a4d"), hexc("#e0a128"), 8, 2.2)
S_RC = striped("rc", hexc("#b5160a"), hexc("#f3e2bd"), 10, 3)
S_TG = striped("tg", hexc("#0d8f86"), hexc("#f3e2bd"), 9, -2.6)
S_GD = striped("gd", hexc("#e0a128"), hexc("#b5160a"), 8, 0)
S_DG = striped("dg", hexc("#04331f"), hexc("#54d89b"), 12, -3)

def build_town():
    # Kong, the gateway: an arch between two small towers.
    e = part("kong", (-1.95, .35, 0), (0, 0, .62), "Kong")
    for d in (-1, 1):
        t = tower(e, .17, 1.05, GREEN, (d * .42, 0, 0), win=4); onion(t, 1.05, .2, S_RC)
    box("kb", .9, .2, .2, e, DKGREEN, (0, 0, .98)); box("kb2", .94, .22, .04, e, GOLD, (0, 0, 1.17), .01)
    # GoTrue, the guard booth.
    e = part("gotrue", (-1.45, 2.1, 0), (0, -.62, 1.0), "GoTrue")
    tower(e, .34, .95, RED, win=5)
    lathe("tent", [(.46, 0), (.2, .55), (.03, 1.15), (1e-4, 1.2)], e, [S_DG], (0, 0, .95), 8, smooth=False); ball("tt", .07, e, GOLD, (0, 0, 2.17))
    # PostgREST, the translator.
    e = part("pgrest", (1.5, 1.75, 0), (-.05, -.62, 1.15), "PostgREST")
    tower(e, .33, 1.35, DKGREEN); onion(e, 1.35, .36, S_TG)
    # Postgres, the big drum.
    e = part("pg", (2.95, 2.5, 0), (-.3, -1.0, 1.5), "Postgres")
    for i in range(3):
        lathe("pgd", [(.62, 0), (.68, .04), (.68, .48), (.62, .52)], e, [GREEN], (0, 0, .05 + i * .56), 56); ring("pgr", .66, .035, e, GOLD, (0, 0, .59 + i * .56))
    onion(e, 1.72, .6, S_GD)
    # Realtime, the bell tower.
    e = part("rt", (2.35, .25, 0), (-.1, -.6, 1.05), "Realtime")
    lathe("rb", [(.34, 0), (.34, .5), (.4, .56)], e, [GREEN], n=8, smooth=False)
    for i in range(4):
        a = (i + .5) / 4 * math.tau; lathe("rc", [(.035, 0), (.03, .62)], e, [GOLD], (math.sin(a) * .3, -math.cos(a) * .3, .55), 12)
    lathe("rr", [(.42, 0), (.4, .08)], e, [GREEN], (0, 0, 1.15), 8, smooth=False); onion(e, 1.23, .3, S_RC)
    bell = empty("bell", e); bell.location = (0, 0, 1.12)
    lathe("bl", smooth_prof([(.19, -.36), (.15, -.3), (.11, -.16), (.08, -.06), (.0, -.03)], 3), bell, [GOLD], n=32); ball("bc", .045, bell, GOLD, (0, 0, -.37))
    PART["rt"]["bell"] = bell
    # pg_cron, the clock on a post.
    e = part("cron", (-2.95, 1.75, 0), (0, 0, 1), "pg_cron", .16)
    lathe("cp", [(.12, 0), (.05, .1), (.045, 1.1)], e, [GOLD], n=20); PART["cron"]["hand"] = clock(e, .32, (0, 0, 1.4), GREEN)
    # The two lock tables on Postgres.
    for i, x in enumerate((-.34, .34)):
        e = part(f"lock{i}", (2.95 + x, 1.72, 1.0), (0, 0, 0))
        box("lb", .42, .16, .36, e, GOLD, (0, 0, -.2), .05); r = ring("lr", .13, .035, e, STEEL, (0, 0, .2), (math.pi / 2, 0, 0)); box("lh", .05, .03, .14, e, INK, (0, -.08, -.1), .01)
    # game_logs, a paper stack beside Postgres (M2 on).
    e = part("logs", (4.0, 2.0, 0), (0, 0, .3), "game_logs", .13)
    for i in range(9): box("lg", .5, .36, .05, e, CREAM, (RNG.uniform(-.03, .03), RNG.uniform(-.03, .03), i * .055), .006).rotation_euler = (0, 0, RNG.uniform(-.12, .12))

def clock(parent, r, loc, body):
    e = empty("clock", parent); e.location = loc; e.rotation_euler = (math.pi / 2, 0, 0)
    lathe("cf", [(1e-4, -.04), (r, -.04), (r, .02), (1e-4, .02)], e, [INK], n=64); ring("cr", r, r * .09, e, GOLD)
    for i in range(12):
        a = i / 12 * math.tau; box("ct", r * .05, r * (.2 if i % 3 == 0 else .1), .012, e, GOLD, (math.sin(a) * r * .8, math.cos(a) * r * .8, .02), 0).rotation_euler = (0, 0, -a)
    h = empty("hand", e); h.location = (0, 0, .045); box("ch", r * .08, r * .78, .02, h, RED, (0, r * .33, 0), .006); ball("cc", r * .1, e, GOLD, (0, 0, .05))
    return h

def phone(name, loc, rz, label):
    e = part(name, loc, (0, -.16, .75)); e.rotation_euler = (math.radians(-10), 0, rz)
    b = box(name, .72, .09, 1.35, e, INK, (0, 0, .03), .045); box(name + "g", .76, .07, 1.39, e, GOLD, (0, .005, .01), .04)
    scr = mat(name + "s", (.02, .02, .02), 0, .15, emit=(.006, .16, .08), es=.8); box(name + "sc", .62, .01, 1.2, e, scr, (0, -.047, .1), .004)
    for i in range(4):
        c = obj("hc", card_mesh(.17, .232, .006, (i * 2 + (5 if name == "B" else 0)) % 9, i % 4), e, [ATLAS, EDGE], (-.2 + i * .133, -.062 - i * .003, .3)); c.rotation_euler = (math.pi / 2, (i - 1.5) * .1, 0)
    text(label, .13, e, LABEL, (0, -.056, 1.17), depth=.003)
    PART[name]["scr"] = scr.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    return e

# ---------------------------------------------------------------- cards
def tex_mat(name, i, emit=0.0):
    m = mat(name, (1, 1, 1), 0, .38, .4); nt = m.node_tree; t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(i) if isinstance(i, str) else i
    b = nt.nodes["Principled BSDF"]; nt.links.new(t.outputs[0], b.inputs["Base Color"])
    if emit: nt.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    return m
ATLAS, EDGE, BACK = tex_mat("atlas", "atlas.png", .25), mat("edge", hexc("#efe6cf"), 0, .6), tex_mat("back", "back.png", .35)
FACE = tex_mat("face", "card.png", .35)

def card_mesh(w, h, d, r=0, s=0, full=False, back=1, nc=5):
    """A card in the XY plane with round corners: face to +z, back to -z. Slots: face, edge, back."""
    rad, pts = w * .07, []
    for cx, cy, a0 in ((w / 2 - rad, h / 2 - rad, 0), (-w / 2 + rad, h / 2 - rad, 90), (-w / 2 + rad, -h / 2 + rad, 180), (w / 2 - rad, -h / 2 + rad, 270)):
        for i in range(nc + 1): a = math.radians(a0 + 90 * i / nc); pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    n = len(pts); me = D.meshes.new("card")
    me.from_pydata([(x, y, d / 2) for x, y in pts] + [(x, y, -d / 2) for x, y in pts], [], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)])
    uv = me.uv_layers.new(name="UVMap").data
    for p in me.polygons:
        p.material_index = 0 if p.index == 0 else back if p.index == 1 else 1
        for li in p.loop_indices:
            x, y, _ = me.vertices[me.loops[li].vertex_index].co; u, v = x / w + .5, y / h + .5
            uv[li].uv = (u, v) if full or p.index == 1 else ((r + u) / 9, (3 - s + v) / 4)
    return me

def hero_mesh():
    return card_mesh(.46, .63, .012, full=True, back=2)

build_town()
phone("A", (-2.95, -1.35, 0), math.radians(24), "PLAYER A")
phone("B", (2.95, -1.35, 0), math.radians(-24), "PLAYER B")
e = phone("C", (3.75, .4, 0), math.radians(-40), "SEAT C, AWAY")
PART["doll"] = dict(loc=Vector((0, 0, 0)), port=Vector((0, -.2, 1.25)))

def build_lambda():
    e = part("furl", (-2.0, .5, 0), (0, 0, 1.15), "Function URL", .17)
    ring("f1", .52, .07, e, ORANGE, (0, 0, 1.15), (math.pi / 2, 0, 0)); ring("f2", .52, .03, e, GOLD, (0, -.07, 1.15), (math.pi / 2, 0, 0)); ring("f3", .42, .012, e, GLOWO, (0, 0, 1.15), (math.pi / 2, 0, 0))
    e = part("dyn", (2.3, 2.2, 0), (-.2, -1.0, 1.4), "DynamoDB", .2)
    g = empty("dg", e); PART["dyn"]["spin"] = g
    for i in range(4):
        lathe("dy", [(1e-4, 0), (.62, 0), (.7, .05), (.7, .3), (.62, .35), (1e-4, .35)], g, [ORANGE], (0, 0, .75 + i * .46), 6, smooth=False); lathe("dz", [(.71, .14), (.72, .16), (.72, .19), (.71, .21)], g, [GLOWO], (0, 0, .75 + i * .46), 6, smooth=False)
    e = part("apigw", (2.45, .1, 0), (0, 0, 1.15), "API Gateway", .17)
    ring("a1", .5, .06, e, GOLD, (0, 0, 1.15), (math.pi / 2, 0, 0)); g = empty("ag", e); g.location = (0, 0, 1.15); PART["apigw"]["spin"] = g
    for i in range(6): box("as", .05, .05, .46, g, ORANGE, (0, 0, 0), .015).rotation_euler = (0, i * math.tau / 6, 0)
    ball("ab", .13, g, GOLD)
    e = part("iot", (2.45, .1, 0), (0, 0, 1.2), "IoT Core", .17)
    g = empty("ig", e); g.location = (0, 0, 1.2); PART["iot"]["spin"] = g; ball("ib", .2, g, GLOWO)
    for i in range(5): ring("ir", .5, .016, g, GOLD, rot=(i * math.pi / 5, .5, 0))
    e = part("lam", (1.15, .6, 3.05), (0, 0, 0)); text("\u03bb", 1.0, e, GOLD, font=FONTS, depth=.07)
build_lambda()

def build_mech():
    """The mechanisms that live inside an open doll. Frame of the doll; z is above the rim."""
    g = {}
    for k in ("m0", "vm"): g[k] = empty("mech_" + k, RIG)
    for k in g:
        lathe("st", [(1e-4, 0), (.7, 0), (.72, .02), (.72, .06), (1e-4, .06)], g[k], [INK], n=64); ring("sr", .72, .02, g[k], GOLD, (0, 0, .06))
    g["hand"] = clock(g["m0"], .56, (0, .12, .68), INK)
    lathe("cs", [(.2, 0), (.08, .1), (.06, .25)], g["m0"], [GOLD], (0, .12, .05), 24)
    v = g["vm"]
    g["drum"] = empty("drum", v); g["drum"].location = (-.3, .2, .06)
    for i in range(3): lathe("dr", [(1e-4, 0), (.2, 0), (.22, .02), (.22, .15), (.2, .17), (1e-4, .17)], g["drum"], [BLUE], (0, 0, i * .19), 40); ring("drr", .215, .012, g["drum"], GOLD, (0, 0, .175 + i * .19))
    text("SQLite", .13, g["drum"], LABEL, (0, -.235, .475), depth=.008)
    g["glowd"] = ring("dg", .235, .016, g["drum"], GLOWB, (0, 0, .09))
    g["loop"] = empty("loop", v); g["loop"].location = (.08, -.18, .34)
    ring("lo", .2, .03, g["loop"], STEEL, rot=(0, 0, 0)); ring("lo2", .2, .014, g["loop"], GLOWB, (0, 0, .035)); g["bead"] = ball("lb", .05, g["loop"], GLOW)
    lathe("lp", [(.05, 0), (.03, .26)], v, [GOLD], (.08, -.18, .06), 16)
    g["w"] = []
    for i in range(4):
        w = empty("w", v); w.location = (.18 + (i % 2) * .22 + (i // 2) * .05, .06 + (i // 2) * .24, .06)
        lathe("wp", smooth_prof([(.07, 0), (.085, .06), (.08, .13), (.045, .2), (.055, .26), (.045, .32), (1e-4, .35)], 2), w, [BLUE if i else RED], n=24); ball("wf", .03, w, CREAM, (0, -.035, .265)); ring("wr", .07, .008, w, GOLD, (0, 0, .16)); g["w"].append(w)
    g["pins"] = []
    for i in range(2): p = lathe("pin", [(1e-4, 0), (.014, .1), (.014, .34), (.06, .36), (.06, .40), (1e-4, .41)], v, [GOLD], n=16); g["pins"].append(p)
    # The journal: a paper tape that runs out over the rim and along the floor.
    c = D.curves.new("tape", "CURVE"); c.dimensions = "3D"; c.resolution_u = 16; c.extrude = .085; c.use_fill_caps = False; c.twist_mode = "Z_UP"
    pts = [(.15, .1, 1.12), (.45, -.35, 1.2), (.66, -.72, 1.08), (.86, -1.0, .62), (1.02, -1.22, .12), (1.3, -1.5, .03), (1.15, -2.0, .03), (.35, -1.85, .03), (-.4, -1.6, .03), (-1.1, -1.75, .03), (-1.55, -2.15, .03), (-1.0, -2.6, .03), (.3, -2.5, .03), (1.6, -2.75, .03), (3.2, -2.4, .03)]
    sp = c.splines.new("NURBS"); sp.points.add(len(pts) - 1); sp.use_endpoint_u = True; sp.order_u = 4
    for p, q in zip(sp.points, pts): p.co = (*q, 1); p.tilt = math.pi / 2
    m = mat("tape", hexc("#f3e2bd"), 0, .5); nt = m.node_tree; tc = nt.nodes.new("ShaderNodeTexCoord"); se = nt.nodes.new("ShaderNodeSeparateXYZ"); wv = nt.nodes.new("ShaderNodeTexWhiteNoise")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (230, 7, 1); nt.links.new(tc.outputs["UV"], mp.inputs[0]); sn = nt.nodes.new("ShaderNodeVectorMath"); sn.operation = "FLOOR"; nt.links.new(mp.outputs[0], sn.inputs[0]); nt.links.new(sn.outputs[0], wv.inputs[0])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = "CONSTANT"; rp.color_ramp.elements[0].color = (*hexc("#1b3f8f"), 1); rp.color_ramp.elements[1].position = .46; rp.color_ramp.elements[1].color = (*hexc("#f3e2bd"), 1)
    nt.links.new(wv.outputs[0], rp.inputs[0]); nt.links.new(rp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    g["tape"] = link(D.objects.new("tape", c), RIG); c.materials.append(m)
    # The big C that drops into M6, and the small bots of M7.
    g["C"] = empty("C", RIG); text("C", 1.5, g["C"], LABEL, font=FONTB, depth=.12)
    g["bots"] = []
    for i in range(6):
        b = empty("bot", RIG); cm = [RED, GREEN, BLUE, ORANGE, CREAM, DKGREEN][i]
        lathe("bo", smooth_prof([(.13, 0), (.19, .12), (.19, .28), (.12, .42), (.13, .52), (.1, .62), (1e-4, .68)], 3), b, [cm], n=32); ball("bf", .075, b, CREAM, (0, -.07, .53)); ring("bg", .165, .014, b, GOLD, (0, 0, .33)); g["bots"].append(b)
    return g
MECH = build_mech()

HERO = obj("hero", hero_mesh(), RIG, [FACE, EDGE, BACK]); HERO.rotation_mode = "QUATERNION"
GHOST = []
for i in range(8):
    o = obj("gh", card_mesh(.46, .63, .012, (i * 4 + 1) % 9, (i + 2) % 4, back=2), RIG, [ATLAS, EDGE, BACK]); o.rotation_mode = "QUATERNION"; GHOST.append(o)

# Threads: each hop leaves one. A row with many round trips leaves a tangle.
def arc(a, b, i, n):
    """The flight of one hop, as a function of 0..1."""
    d = (b - a).length; h = .28 + d * .2
    rr = random.Random(i * 7919 + n); j = Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-.3, 1))) * (.2 if n > 20 else .0) * min(1, d / 2)
    return lambda u: a.lerp(b, u) + (Vector((0, 0, h)) + j) * (4 * u * (1 - u))

HOPS, THREAD = [], []
TMAT = {"g": mat("thr_g", (0, 0, 0), emit=(1, .36, .03), es=1.9), "r": mat("thr_r", (0, 0, 0), emit=(1, .02, .006), es=.85)}
for k in range(14):
    hs = hops(k); L = []
    for i, (a, b, t0, t1) in enumerate(hs):
        fn = arc(PART[a]["port"], PART[b]["port"], i, len(hs)); L.append((fn, t0, t1, a, b))
        c = D.curves.new("thr", "CURVE"); c.dimensions = "3D"; c.bevel_depth = .011 if len(hs) < 20 else .0075; c.bevel_resolution = 1; c.bevel_factor_mapping_end = "SPLINE"
        s = c.splines.new("POLY"); s.points.add(24)
        for j, p in enumerate(s.points): p.co = (*fn(j / 24), 1)
        c.materials.append(TMAT["r" if len(hs) > 20 and 3 <= i < len(hs) - 2 else "g"]); o = link(D.objects.new("thr", c), RIG); o.hide_render = True; THREAD.append((o, k, t0, t1))
    HOPS.append(L)

# ---------------------------------------------------------------- the swarm and the stacks
CW, CH, CT = .20, .28, .20 * .3 / 63          # a real card is 63 x 88 x 0.3 mm
NC = 6                                          # cards per layer, 3 x 2
def points_object(name, n, size):
    """n cards, placed each frame from numpy: a point cloud with rotations, and cards as instances."""
    me = D.meshes.new(name); me.vertices.add(n); me.attributes.new("rot", "FLOAT_VECTOR", "POINT"); me.attributes.new("sc", "FLOAT", "POINT"); me.attributes.new("idx", "INT", "POINT")
    me.attributes["idx"].data.foreach_set("value", np.random.default_rng(5).integers(0, 12, n).astype(np.int32))
    o = obj(name, me); col = D.collections.new(name + "_c")
    for i in range(12):
        c = D.objects.new("ci", card_mesh(size[0], size[1], size[2], (i * 5) % 9, i % 4, back=2, nc=1)); [c.data.materials.append(m) for m in (ATLAS, EDGE, BACK)]; col.objects.link(c)
    g = D.node_groups.new(name, "GeometryNodeTree"); g.interface.new_socket("G", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("G", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nd, ln = g.nodes, g.links; gi, go = nd.new("NodeGroupInput"), nd.new("NodeGroupOutput")
    ci = nd.new("GeometryNodeCollectionInfo"); ci.inputs[0].default_value = col; ci.inputs[1].default_value = True; ci.inputs[2].default_value = True
    ip = nd.new("GeometryNodeInstanceOnPoints"); ip.inputs["Pick Instance"].default_value = True
    def attr(nm, ty): a = nd.new("GeometryNodeInputNamedAttribute"); a.data_type = ty; a.inputs[0].default_value = nm; return a.outputs[0]
    er = nd.new("FunctionNodeEulerToRotation"); ln.new(attr("rot", "FLOAT_VECTOR"), er.inputs[0])
    ln.new(gi.outputs[0], ip.inputs["Points"]); ln.new(ci.outputs[0], ip.inputs["Instance"]); ln.new(attr("idx", "INT"), ip.inputs["Instance Index"]); ln.new(er.outputs[0], ip.inputs["Rotation"]); ln.new(attr("sc", "FLOAT"), ip.inputs["Scale"]); ln.new(ip.outputs[0], go.inputs[0])
    o.modifiers.new("gn", "NODES").node_group = g
    o.hide_render = True
    return o

def set_points(o, pos, rot, sc):
    me = o.data; n = len(me.vertices); m = min(n, len(pos))
    P3, R3, S1 = np.zeros((n, 3), np.float32), np.zeros((n, 3), np.float32), np.zeros(n, np.float32)
    P3[:m], R3[:m], S1[:m] = pos[:m], rot[:m], sc[:m]
    me.vertices.foreach_set("co", P3.ravel()); me.attributes["rot"].data.foreach_set("vector", R3.ravel()); me.attributes["sc"].data.foreach_set("value", S1); me.update()
FLY = points_object("fly", 9000, (CW, CH, CT * 2.5))

def seat_of(i):
    """Where card i of a stack lies: column, row, layer, with a small hand-made error."""
    l = i // NC; c = i % NC; h1 = np.modf(np.sin(i * 12.9898) * 43758.5453)[0]; h2 = np.modf(np.sin(i * 78.233) * 12543.123)[0]
    return np.stack([(c % 3 - 1) * CW * 1.035 + h1 * .006, (c // 3 - .5) * CH * 1.03 + h2 * .006, (l + .5) * CT], 1), h1 * .045

def stacks():
    """Each stack is one mesh of real cards; the shader-free way to grow it is a mask by card index."""
    out = []
    for k, n in enumerate(N):
        i = np.arange(n); p, a = seat_of(i); c, s = np.cos(a), np.sin(a); hx, hy, hz = CW / 2, CH / 2, CT * .5
        cor = np.array([(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)])
        xy = np.stack([cor[None, :, 0] * c[:, None] - cor[None, :, 1] * s[:, None] + p[:, None, 0], cor[None, :, 0] * s[:, None] + cor[None, :, 1] * c[:, None] + p[:, None, 1]], 2)
        V = np.zeros((n, 8, 3), np.float32); V[:, :4, :2] = xy; V[:, 4:, :2] = xy; V[:, :4, 2] = (p[:, 2] - hz)[:, None]; V[:, 4:, 2] = (p[:, 2] + hz)[:, None]
        q = np.array([(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); F = (q[None] + (i * 8)[:, None, None]).reshape(-1, 4)
        me = D.meshes.new(f"stack{k}"); me.vertices.add(n * 8); me.vertices.foreach_set("co", V.ravel()); me.loops.add(len(F) * 4); me.loops.foreach_set("vertex_index", F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, len(F) * 4, 4, dtype=np.int32))
        me.update(calc_edges=True); uv = me.uv_layers.new(name="UVMap"); U = np.zeros((n, 5, 4, 2), np.float32); r = (i * 7 % 9); su = (i * 5 % 4)
        for j, (a0, b0) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): U[:, 0, j, 0] = (r + a0) / 9; U[:, 0, j, 1] = (su + b0) / 4
        uv.data.foreach_set("uv", U.ravel()); me.materials.append(ATLAS); me.materials.append(STACKM); me.polygons.foreach_set("material_index", np.tile([0, 1, 1, 1, 1], n).astype(np.int32))
        out.append(obj(f"stack{k}", me)); out[-1].hide_render = True
    return out

def stack_mat():
    """Card edges: mostly cream, some with the red of the back. A clip hides the cards that have not come yet."""
    m = mat("stack", hexc("#efe2c2"), 0, .55); nt = m.node_tree; nd, ln = nt.nodes, nt.links
    tc = nd.new("ShaderNodeNewGeometry"); sp = nd.new("ShaderNodeSeparateXYZ"); ln.new(tc.outputs["Position"], sp.inputs[0])
    no = nd.new("ShaderNodeTexNoise"); no.noise_dimensions = "1D"; no.inputs["Scale"].default_value = 14; no.inputs["Detail"].default_value = 6; no.inputs["Roughness"].default_value = .9; ln.new(sp.outputs[2], no.inputs["W"])
    rp = nd.new("ShaderNodeValToRGB"); e = rp.color_ramp.elements; e[0].position = .34; e[0].color = (*hexc("#7d0c06"), 1); e[1].position = .5; e[1].color = (*hexc("#c98a2a"), 1); e.new(.56).color = (*hexc("#f4e8cc"), 1)
    ln.new(no.outputs[0], rp.inputs[0]); ln.new(rp.outputs[0], nd["Principled BSDF"].inputs["Base Color"]); return m
STACKM = stack_mat()
STACK = stacks()
TAG = []
for k in range(14):
    g = empty("tag", None); TAG.append(g)
    if k > 9: text(f"M{k}", .34, g, LABEL, (0, 0, .50), depth=.02); text(f"{N[k]:,}", .46, g, CREAM, (0, 0, .06), depth=.012)
    else: text(f"M{k}   {N[k]:,}", .27, g, LABEL, (0, 0, 0), depth=.012)

# ---------------------------------------------------------------- lights and camera
LR = empty("lightrig")
def area(name, loc, size, energy, color, target=(0, 0, 1.1)):
    l = D.lights.new(name, "AREA"); l.shape = "DISK"; l.size = size; l.color = color; l.energy = energy
    l.specular_factor = {"rim": .55, "cool": .35}.get(name, 1); o = link(D.objects.new(name, l), LR); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return (l, energy)
LIGHTS = [area("key", (-4.2, -5.5, 6.2), 2.6, 620, (1, .83, .62)), area("rim", (4.8, 5.2, 4.6), 2.2, 760, (1, .50, .22)), area("cool", (-6.5, 3.0, 4.0), 2.5, 420, (.36, .52, 1)), area("fill", (4.5, -6, 2.0), 4.5, 110, (1, .72, .55))]

CAMD = D.cameras.new("cam"); CAM = link(D.objects.new("cam", CAMD)); scene.camera = CAM; CAM.rotation_mode = "QUATERNION"
CAMD.dof.use_dof = True; CAMD.clip_start = .01; CAMD.clip_end = 400

# Camera keys in row time: (t, azimuth, elevation, distance, tx, ty, tz, focal length). Azimuth 0 looks along +y.
CK = {
    0: [(0, -6, 6, 6.6, 0, 0, 1.25, 42), (2.2, 8, 11, 8.6, 0, 0, 1.3, 36), (5.0, 4, 10, 4.5, 0, 0, 1.5, 38), (8.6, -13, 9, 4.1, 0, 0, 1.55, 38), (10.4, -4, 12, 8.6, .1, 0, 1.2, 36)],
    1: [(1.5, 0, 14, 7.6, 0, .2, 1.15, 33), (4.6, 12, 12, 8.0, .2, .8, 1.15, 33), (7.2, -8, 15, 5.8, 1.0, 1.0, 1.25, 33), (10.0, -24, 17, 5.2, 1.35, 1.2, 1.35, 33), (13.4, 4, 13, 8.0, .2, .4, 1.1, 33)],
    2: [(1.5, 8, 12, 7.8, .1, .4, 1.15, 33), (3.6, 22, 14, 6.6, 1.1, .9, 1.2, 33), (6.2, 4, 12, 7.7, .1, .4, 1.15, 33)],
    3: [(1.6, -2, 11, 7.2, .4, .5, 1.15, 33), (3.2, 36, 8, 4.0, 2.8, 1.7, 1.0, 33), (4.9, 30, 9, 4.3, 2.7, 1.6, 1.0, 33), (6.8, -6, 14, 7.4, .2, .4, 1.1, 33), (9.4, 6, 13, 7.8, .1, .4, 1.15, 33)],
    4: [(1.5, 4, 12, 7.5, .1, .3, 1.15, 33), (4.2, -14, 9, 5.0, 1.5, 0, 1.1, 33), (6.2, 0, 12, 7.7, .1, .4, 1.15, 33)],
    5: [(1.5, -4, 12, 7.6, .1, .3, 1.15, 33), (3.6, 16, 10, 5.4, .8, .2, 1.2, 33), (6.2, 4, 12, 7.7, .1, .4, 1.15, 33)],
    6: [(1.5, 0, 9, 7.2, 0, .2, 1.4, 33), (3.4, -12, -1, 5.2, 0, 0, 2.1, 33), (5.2, -4, 8, 5.4, 0, 0, 1.5, 33), (8.8, 8, 13, 7.8, .1, .4, 1.15, 33)],
    7: [(1.5, 2, 12, 7.4, .1, .2, 1.1, 33), (5.0, -8, 10, 7.0, .1, .2, 1.0, 33)],
    8: [(1.5, 0, 12, 8.2, 0, .4, 1.3, 33), (4.4, 10, 5, 7.4, 0, .4, 1.5, 33), (8.0, -12, 10, 6.6, .3, .4, 1.4, 33), (11.4, 2, 12, 8.0, .1, .4, 1.35, 33)],
    9: [(1.5, 4, 11, 7.8, .1, .4, 1.35, 33), (5.0, -16, 8, 6.0, .9, .4, 1.3, 33), (7.6, 0, 12, 7.8, .1, .4, 1.3, 33)],
    10: [(1.6, 2, 14, 8.0, 0, .2, 1.2, 35), (4.4, -4, 16, 6.6, 0, 0, 1.3, 35), (6.6, -16, 17, 3.1, 0, 0, 1.35, 42), (8.6, 4, 15, 3.6, 0, 0, 1.35, 42), (10.6, 4, 14, 8.2, 0, 0, 1.35, 35), (12.6, 0, 12, 8.2, 0, 0, 1.3, 35)],
    11: [(1.5, 0, 13, 6.2, 0, 0, 1.25, 35), (4.0, 22, 20, 3.4, .2, -.3, 1.15, 42), (6.2, 10, 22, 7.6, .1, -.6, .9, 35), (8.6, 0, 13, 8.2, 0, -.1, 1.15, 35)],
    12: [(1.5, 0, 14, 5.6, 0, 0, 1.3, 35), (3.6, -18, 20, 2.9, .05, .05, 1.35, 42), (5.6, -6, 14, 7.6, 0, 0, 1.25, 35), (7.2, 0, 13, 8.0, 0, 0, 1.2, 35)],
    13: [(1.5, 0, 12, 6.4, .2, 0, 1.2, 35), (3.4, 12, 10, 6.2, 1.3, .1, 1.1, 35), (5.6, 5, 11, 7.8, .2, 0, 1.2, 35), (7.6, 0, 10, 7.4, 0, 0, 1.2, 35)],
}
CAMK = [(0.0, -30, 3, 4.2, .9, -1.2, 1.5, 48), (4.2, -20, 5, 6.6, 1.45, -.5, 1.2, 44), (INTRO - 1.6, -12, 6, 7.2, 1.35, 0, 1.25, 42)]
for k in range(14): CAMK += [(R[k]["t0"] + a[0], *a[1:]) for a in CK[k] if not (k == 0 and a[0] == 0)]
TT = np.array([c[0] for c in CAMK]); CV = np.array([c[1:] for c in CAMK])

def catmull(x):
    """Smooth through every key, with slopes that never overshoot (monotone cubic)."""
    i = int(np.clip(np.searchsorted(TT, x) - 1, 0, len(TT) - 2)); h = TT[i + 1] - TT[i]; u = cl((x - TT[i]) / h)
    def slope(j):
        if j <= 0 or j >= len(TT) - 1: return np.zeros(7)
        a, b = (CV[j] - CV[j - 1]) / (TT[j] - TT[j - 1]), (CV[j + 1] - CV[j]) / (TT[j + 1] - TT[j]); w = np.where(a * b > 0, 2 * a * b / np.where(a + b == 0, 1, a + b), 0); return w
    m0, m1 = slope(i) * h, slope(i + 1) * h
    return (2 * u ** 3 - 3 * u * u + 1) * CV[i] + (u ** 3 - 2 * u * u + u) * m0 + (-2 * u ** 3 + 3 * u * u) * CV[i + 1] + (u ** 3 - u * u) * m1

def rig_k(t):
    """The row number as a real: it moves during each unpack."""
    k = 0.0
    for i in range(1, 14): k = k + smer(seg(t, R[i]["t0"] + .25, R[i]["t0"] + 1.5))
    return k

def spot(j):
    """The place of used doll j in the world."""
    a, s = (j + 1) * DELTA, Q ** (j + 1)
    return Vector((P.x * math.cos(a) - P.y * math.sin(a), P.x * math.sin(a) + P.y * math.cos(a), 0)) * s

def count_at(k, t): return int(N[k] * cl((t - COUNT0) / (COUNT1 - COUNT0)) + 1e-6)
def height(k, t): n = count_at(k, t); return math.ceil(n / NC) * CT if n else 0.0
TOPZ = height(13, 1e9)

def camera(t):
    kk = rig_k(t); a, s = kk * DELTA, Q ** kk
    az, el, di, tx, ty, tz, f = catmull(min(t, FIN))
    ez = math.radians(az) ; tgt = Vector((tx, ty, tz)); d = Vector((math.sin(ez) * math.cos(math.radians(el)), -math.cos(ez) * math.cos(math.radians(el)), math.sin(math.radians(el)))) * di
    rot = Matrix.Rotation(a, 3, "Z"); tg, pos, foc = rot @ (tgt * s), rot @ ((tgt + d) * s), di * s
    if t > FIN - .01:
        # The ride: the camera keeps the smallest doll in view, then falls back to show the whole spiral.
        u = cl((t - COUNT0) / (COUNT1 - COUNT0)); z = TOPZ * (u * u / .12 if u < .06 else min(u - .03, .97 + .03 * sm(seg(t, COUNT1, COUNT1 + 1.5)))) + .25; x1 = t - FIN + .01; turn = x1 * x1 / 3 if x1 < 1.5 else x1 - .75
        ride = sm(seg(t, FIN, COUNT0 + .4)); pull = smer(seg(t, COUNT0 + 2.4, COUNT1 + .6)); az2 = a + math.radians(lerp(az, -10, ride)) + turn * .012 * pull + pull * 2.09
        dist = math.exp(lerp(math.log(di * s), math.log(22.5), pull)) * (1 + .75 * ride * (1 - pull)); el2 = math.radians(lerp(el, 17, ride) + 11 * pull * (1 - .25 * smer(seg(t, COUNT1, HOLD)))); tz2 = lerp(tz * s, lerp(z, 4.35, pull), ride)
        fin = smer(seg(t, HOLD - .2, HOLD + 2.6)); dist = math.exp(lerp(math.log(dist), math.log(1.25), fin)); tz2 = lerp(tz2, TOPZ + .30, fin); el2 = lerp(el2, math.radians(12), fin)
        tg = Vector((tg.x * (1 - ride), tg.y * (1 - ride), tz2)); pos = tg + Vector((math.sin(az2) * math.cos(el2), -math.cos(az2) * math.cos(el2), math.sin(el2))) * dist; foc = dist
        f = lerp(f, 37, pull)
        if t > HOLD + 2.8: foc = lerp(dist, .13, sm(seg(t, HOLD + 2.9, HOLD + 4.6)))
    return pos, tg, f, foc

# ---------------------------------------------------------------- pose: everything at time t
def show(o, s):
    """Scale an object tree, and hide it at zero."""
    v = s > 1e-3
    o.scale = (s, s, s) if v else (1e-4,) * 3

def flag(o, vis):
    if o.hide_render == vis: o.hide_render = not vis
    for c in o.children: flag(c, vis)
_vis = {}
def vis(o, v):
    if _vis.get(o.name) != v: _vis[o.name] = v; flag(o, v)

def appear(name, t, a, b, drop=0.0):
    """A part rises from the floor at a and sinks at b."""
    q = PART[name]; i, o = seg(t, a, a + .7), seg(t, b, b + .5); s = outb(i) * (1 - inc(o)) if i > 0 else 0
    v = s > 1e-3 and o < 1; vis(q["e"], v)
    if v: q["e"].scale = (s, s, s * lerp(.4, 1, i)); q["e"].location = q["loc"] + Vector((0, 0, -.6 * inc(o) + drop * (1 - outb(i))))
    return v

def open_state(k, t):
    """How far the active doll stands open, 0..1: the one-box rows show their mechanism."""
    t0 = R[k]["t0"]; end = t0 + R[k]["dur"]
    if k == 0: return sm(seg(t, t0 + 1.0, t0 + 2.2)) * (1 - sm(seg(t, end - 1.5, end - .5)))
    if k == 6: return sm(seg(t, t0 + 2.0, t0 + 2.8)) * (1 - sm(seg(t, t0 + 4.15, t0 + 4.6)))
    if k == 10: return sm(seg(t, t0 + 4.6, t0 + 5.6)) * (1 - sm(seg(t, end - 1.1, end - .3)))
    if k in (11, 12): return sm(seg(t, t0 + 1.7, t0 + 2.6)) * (1 - sm(seg(t, end - 1.1, end - .3)))
    if k == 13: return sm(seg(t, t0 + 1.7, t0 + 2.6)) * (1 - sm(seg(t, FIN + .4, FIN + 1.4)))
    return 0.0

T0 = [r["t0"] for r in R]
def pose(t):
    kk = rig_k(t); s = Q ** kk; a = kk * DELTA
    RIG.scale = (s, s, s); RIG.rotation_euler = (0, 0, a)
    k = max([0] + [i for i in range(14) if t >= T0[i]]); tr = t - T0[k]
    pos, tg, f, foc = camera(t)
    CAM.location = pos; CAM.rotation_quaternion = (tg - pos).to_track_quat("-Z", "Y"); CAMD.lens = f
    CAMD.dof.focus_distance = foc * .96; ls = foc / 7.2; CAMD.dof.aperture_fstop = .42 / max(.05, min(ls, 1.4)) * (1 + 3 * seg(t, COUNT0 + 3, COUNT1) * (1 - seg(t, HOLD, HOLD + 2)))
    FAR.outputs[0].default_value = 26 * max(s, ls * .9)
    lk = max(s, min(1.5, ls * (.9 if t > COUNT0 else 0))); LR.scale = (lk,) * 3; LR.rotation_euler = (0, 0, math.atan2(pos.x - tg.x, -(pos.y - tg.y)) * .6 + a * .4 if t <= FIN else math.atan2(pos.x, -pos.y))
    if t <= FIN: LR.rotation_euler = (0, 0, a)
    else: LR.rotation_euler = (0, 0, a + (math.remainder(math.atan2(pos.x, -pos.y) - a, math.tau)) * sm(seg(t, FIN, FIN + 3)))
    LR.location = (0, 0, max(0, tg.z - 1.2 * lk) if t > FIN else 0)
    ac, rc = era(t)
    for x in AIR: x.default_value = (*ac, 1)
    LIGHTS[1][0].color = rc
    for l, e in LIGHTS: l.energy = e * lk * lk * 1.18
    facing = lambda p: math.atan2(pos.x - p.x, -(pos.y - p.y))

    # Dolls.
    for j, d in enumerate(DOLL):
        nx = T0[j + 1] if j < 13 else 1e9; v = (j == 0) or t >= T0[j] + .02; vis(d.e, v)
        if not v: continue
        sj = Q ** j; x = t - T0[j]; hop = 0.0; sq = 1.0; yaw = j * DELTA
        if j and x < 2.2:                                         # jumps out of the doll before it
            u = seg(x, .38, 1.1); hop = 1.55 * 4 * u * (1 - u); sq = 1 - .16 * math.exp(-(x - 1.1) * 7) * math.cos((x - 1.1) * 17) if x > 1.1 else 1 + .08 * math.sin(u * math.pi)
        loc = Vector((0, 0, hop * sj)); ty = Vector((0, 0, 0)); tr_top = Euler((0, 0, 0))
        op = open_state(j, t) if t < nx + .1 else 0
        if j < 13 and t >= nx:                                    # used: the two halves go to the spiral
            y = t - nx; sp = spot(j); e1 = smer(seg(y, .42, 1.15)); e2 = smer(seg(y, .22, 1.2))
            loc = sp * e1; up = sm(seg(y, 0, .38)) * (1 - inc(seg(y, 1.05, 1.32)))
            lift = Vector((0, 0, 1.75 * up * H / 2.4 + .9 * math.sin(math.pi * e2)))
            yaw += math.remainder(facing(sp) - j * DELTA, math.tau) * e1
            w = (sp * e2 - sp * e1) / sj; w.rotate(Euler((0, 0, -yaw))); ty = w + lift; tr_top = Euler((-.35 * math.sin(math.pi * e2), .25 * math.sin(math.pi * e2), 0))
            if y > 1.32: sq = 1 - .07 * math.exp(-(y - 1.32) * 8) * math.cos((y - 1.32) * 20)
        elif op > 0:
            ty = Vector((0, .25 * op, (1.28 + .03 * math.sin(t * 1.7)) * op)); tr_top = Euler((-.22 * op, .05 * math.sin(t * 1.1) * op, 0))
            if j == 6: ty = Vector((0, .75 * op, 1.15 * op)); tr_top = Euler((-.75 * op, 0, 0))
        if j in (8, 9) and t < nx:                                # Lambda: the doll hovers, and exists only during a call
            h0, h1 = S.hops(j)[0][2], S.hops(j)[-1][3]; hv = sm(seg(x, 1.7, 2.6)) * (1 - sm(seg(t, nx - .6, nx))); loc.z += (.42 + .05 * math.sin(t * 2.2)) * hv * sj
            if j == 8: gone = sm(seg(x, 3.6, 4.0)); back = outb(seg(t, S.hops(8)[1][3] - .25, S.hops(8)[1][3] + .2)); sq_all = max(1e-3, 1 - gone + gone * back)
            else: sq_all = 1
            if gone_hide(sq_all): vis(d.e, False)
        else: sq_all = 1
        if t >= FIN:
            if j == 13: yaw += math.remainder(facing(Vector((0, 0, 0))) - yaw, math.tau) * sm(seg(t, FIN, FIN + 2))
            loc.z = height(j, t)
            q = t - HOLD - 2.4
            if j == 13 and q > 0: o2 = sm(seg(q, 0, .8)); ty = Vector((0, .5 * o2, 1.5 * o2)); tr_top = Euler((-.6 * o2, 0, 0))
        d.e.location = loc; d.e.rotation_euler = (0, 0, yaw); g = sj * sq_all; d.e.scale = (g / math.sqrt(sq), g / math.sqrt(sq), g * sq)
        d.top.location = ty + Vector((0, 0, SEAM * 0)); d.top.rotation_euler = tr_top

    pose_parts(t, k, tr)
    pose_hero(t, k, tr, pos, s, a)
    pose_swarm(t, k, tr, s, a)
    for o, j, h0, h1 in THREAD:
        e = T0[j] + R[j]["dur"]; v = h0 < t < e + .3
        if o.hide_render == v: o.hide_render = not v
        if v: o.data.bevel_factor_end = max(.001, sm(seg(t, h0, h1))); o.data.bevel_factor_start = inc(seg(t, e - .5, e + .3)) * .999
    for j, o in enumerate(STACK):
        n = count_at(j, t) if t > COUNT0 else 0; vis(o, n > 0)
        if n:   # sink the part of the stack that has not come yet: one offset, no mesh edit
            g = facing(spot(j)) if j < 13 else facing(Vector((0, 0, 0))); b = spot(j) if j < 13 else Vector((0, 0, 0))
            o.location = (b.x, b.y, height(j, t) - math.ceil(N[j] / NC) * CT); o.rotation_euler = (0, 0, STACKYAW[j])
        tg2 = TAG[j]; q = outb(seg(t, COUNT1 + .2 + j * .09, COUNT1 + .9 + j * .09)) * (1 - inc(seg(t, HOLD - .1 , HOLD + .5))); vis(tg2, q > .001)
        if q > .001:
            b = spot(j) if j < 13 else Vector((0, 0, 0)); top = Vector((b.x, b.y, height(j, t) + H * Q ** j + .20)); side = CAM.rotation_quaternion @ Vector((1, 0, 0)); top += side * {11: 1.02, 10: -1.08, 1: 1.25}.get(j, 0) - Vector((0, 0, .55 if j in (10, 11) else 0)); tg2.location = top + (pos - top).normalized() * 1.8; tg2.scale = (q * 1.35,) * 3; tg2.rotation_euler = (0, 0, facing(b))

def gone_hide(x): return x < 2e-3
STACKYAW = [(j + 1) * DELTA for j in range(14)]

def pose_parts(t, k, tr):
    E = lambda j: T0[j] + R[j]["dur"]
    for n, (a, b, st) in {"kong": (1, 7, 2.0), "gotrue": (1, 2, 2.2), "pgrest": (1, 7, 2.4), "pg": (1, 7, 2.6), "rt": (1, 7, 2.8), "cron": (3, 7, 1.7), "logs": (2, 7, 1.6),
                          "furl": (8, 9, 2.0), "dyn": (8, 9, 2.3), "apigw": (8, 8, 2.6), "iot": (9, 9, 1.7), "lam": (8, 9, 2.6)}.items():
        end = E(b) + .1 + {"kong": 0, "pgrest": .1, "pg": .25, "rt": .15}.get(n, 0)
        if n == "gotrue": end = T0[3] + 2.3
        if n == "apigw": end = E(8) + .3
        if b == 9: end = T0[10] + 2.0 + {"furl": 0, "dyn": .35, "iot": .7, "lam": 1.1}[n]
        on = appear(n, t, T0[a] + st, end, 1.2 if a >= 8 else 0)
        if on and b == 9 and t > end - .01:      # M10: everything falls into the one doll
            u = inc(seg(t, end, end + .5)); PART[n]["e"].location = PART[n]["loc"].lerp(Vector((0, 0, 1.3)), u) + Vector((0, 0, 2.6 * u * (1 - u))); PART[n]["e"].scale = (max(.001, 1 - u),) * 3
        elif on and a >= 8: PART[n]["e"].location.z += .06 * math.sin(t * 1.6 + len(n)) if n == "lam" else 0
        if on and "spin" in PART[n]: PART[n]["spin"].rotation_euler = (0, t * .9 if n == "apigw" else 0, t * (.7 if n != "apigw" else 0))
    PART["lam"]["e"].rotation_euler = (0, 0, math.sin(t * .8) * .5)
    for i in range(2):                            # the locks: they shake on each hit, and break in M3
        q = PART[f"lock{i}"]; b = T0[3] + 3.0 + i * .45; on = appear(f"lock{i}", t, T0[1] + 3.3 + i * .15, b + 1.4)
        if on:
            x = t - b; sh = .12 * math.sin(t * 26 + i) * (1 if any(h[3] == "pgrest" and h[4] == "pg" and h[1] < t < h[2] + .08 for h in HOPS[k]) and k < 3 else 0)
            q["e"].rotation_euler = (0, sh, 0)
            if x > 0: q["e"].location = q["loc"] + Vector(((-.5 + i) * 1.4 * x, -1.6 * x, 2.6 * x - 5.2 * x * x if 1.0 + 2.6 * x - 5.2 * x * x > .12 else .12 - 1.0)); q["e"].rotation_euler = (min(x, .8) * 7, min(x, .8) * 5, 0)
    b = PART["rt"]["bell"]; hit = max([h[2] for j in range(1, 8) for h in HOPS[j] if h[4] == "rt" and h[2] <= t] + [-99]); b.rotation_euler = (0, .6 * math.exp(-(t - hit) * 1.6) * math.sin((t - hit) * 9), 0)
    PART["cron"]["hand"].rotation_euler = (0, 0, -t * 2.1)
    for n, st in (("A", 1.2), ("B", 1.4)):
        appear(n, t, T0[0] + st, FIN + .3); land = max([h[2] for j in range(14) for h in HOPS[j] if h[4] == n and h[2] <= t] + [h[1] for j in range(14) for h in HOPS[j] if h[3] == n and h[1] <= t] + [-99]); PART[n]["scr"].default_value = .8 + 7 * math.exp(-(t - land) * 3.5)
    if appear("C", t, T0[12] + 1.6, FIN + .2): PART["C"]["scr"].default_value = .12
    # Mechanisms.
    m0 = open_state(0, t) if t < T0[1] else 0; g = MECH["m0"]; vis(g, m0 > .02)
    if m0 > .02: g.location = (0, 0, lerp(.1, .94, m0)); g.scale = (lerp(.5, 1, m0),) * 3; h = HOPS[0]; MECH["hand"].rotation_euler = (0, 0, -math.tau * sm_lin(seg(t, h[0][2] - .4, h[1][1])))
    if 10 <= k: kop = open_state(k, t)
    else: kop = 0
    vis(MECH["vm"], kop > .02)
    if kop > .02:
        MECH["vm"].location = (0, 0, lerp(.1, .94, kop)); MECH["vm"].scale = (lerp(.5, 1, kop),) * 3
        sp = 5 if k < 12 else 8; an = t * sp; MECH["bead"].location = (.2 * math.cos(an), .2 * math.sin(an), .06); MECH["drum"].rotation_euler = (0, 0, 0)
        use = k == 10; pulse = .5 + .5 * math.sin(t * 9); MECH["glowd"].location = (0, 0, .09 + .19 * (int(t * 5) % 2)); vis(MECH["glowd"], use)
        for i, w in enumerate(MECH["w"]):
            x = t - (T0[12] + 3.2 + i * .22); w.location.z = .06 + (.07 * abs(math.sin(t * 8 + i * 1.6)) if k < 12 or i == 0 else 0)
            if i and k >= 12: u = cl(x / .7); w.location.z = .06 + 3.0 * u - .8 * u * u; show(w, max(0, 1 - inc(u))); vis(w, u < .999)
        for i, p in enumerate(MECH["pins"]):
            u = seg(t, T0[12] + 4.0 + i * .25, T0[12] + 4.25 + i * .25); vis(p, u > 0); p.location = ((.08, -.18, .3 + 1.4 * (1 - inc(u))) if i == 0 else (.18, .06, .36 + 1.4 * (1 - inc(u))))
    v = t > T0[11] + 2.5 and t < FIN + 1.2 ; tp = MECH["tape"]
    if tp.hide_render == v: tp.hide_render = not v
    if v:
        ln = max(.03, .34 * sm(seg(t, T0[11] + 2.6, T0[11] + 4.4)) + .66 * seg(t, T0[11] + 4.6, T0[13] + 6)); out = inc(seg(t, FIN, FIN + 1.2))
        if k >= 11 and tr < 1.6 and k > 11: ln = ln * lerp(0, 1, sm(seg(tr, 1.7, 2.4)))
        elif k > 11: ln = ln * sm(seg(tr, 1.7, 2.7))
        tp.data.bevel_factor_end = max(.002, ln); tp.data.bevel_factor_start = out * ln * .99
        if ln < .004: tp.hide_render = True
    # The C kernel falls into M6.
    x = t - T0[6]; c = MECH["C"]; v = 1.9 < x < 4.2; vis(c, v)
    if v: u = seg(x, 1.9, 3.0); w = inc(seg(x, 3.4, 3.95)); c.location = (0, 0, lerp(6.5, 2.55, outb(u)) - 2.0 * w); c.rotation_euler = (0, 0, 3 * (1 - sm(u * 1.4)) + .15 * math.sin(x * 5)); q = 1 - .55 * w; c.scale = (q, q, q)
    for i, b in enumerate(MECH["bots"]):         # six bots hop in along the front
        x = t - T0[7] - 1.6 - i * .16; v = x > 0 and t < T0[8] + .7 + i * .05; vis(b, v)
        if v: u = cl(x / .8); hp = abs(math.sin(u * math.pi * 2)) * .5 * (1 - u * .5); a2 = -1.25 + i * .5; o = inc(seg(t, T0[8] + .1 + i * .05, T0[8] + .7 + i * .05)); b.location = (math.sin(a2) * 2.0 + (1 - u) * 5, -math.cos(a2) * 1.5 + .1, hp + .12 * abs(math.sin(t * 5 + i)) * (1 if u >= 1 else 0)); show(b, 1 - o)

def sm_lin(x): return x

def flight_rot(t, pos, o, rig_a):
    """Face the camera, and tumble with the flight."""
    return None

def pose_card(o, p, cam, a, spin, sc):
    """o is a child of the rig. Turn its face to the camera, then roll it."""
    d = (cam - p); d.normalize(); q = d.to_track_quat("Z", "Y"); o.rotation_quaternion = q @ Euler((spin[0], spin[1], spin[2])).to_quaternion(); o.location = p; o.scale = (sc,) * 3

def pose_hero(t, k, tr, pos, s, a):
    cam = Matrix.Rotation(-a, 3, "Z") @ (pos / s); v = False; gv = [False] * 8
    if t < INTRO + .5:                          # the opening: one card falls through the light
        u = t / 5.6
        if t < 6.4: v = True; z = lerp(3.3, .03, u ** 1.5) if u < 1 else .03; p = Vector((.55 * math.sin(t * 1.3) * (1 - cl(u)), -2.3 + .2 * math.cos(t), z)); f = 1 - sm(seg(t, 4.6, 5.6))
        if v:
            q1 = Euler((t * 1.9 + .6, t * 1.2, t * .7)).to_quaternion(); q2 = Euler((0, 0, .35)).to_quaternion(); HERO.rotation_quaternion = q2.slerp(q1, f); HERO.location = p; HERO.scale = (1.25 * (1 - inc(seg(t, 5.9, 6.4))) + .001,) * 3
    else:
        L = HOPS[k]
        for i, (fn, h0, h1, x, y) in enumerate(L):
            nxt = L[i + 1][1] if i + 1 < len(L) else h1 + .35
            if h0 <= t < nxt:
                v = True; u = sm(seg(t, h0, h1)); p = fn(u); sc = 1.0 if len(L) < 20 else .8
                if k >= 10 or k == 0: sc = .62
                if k in (5, 6, 7) and (i > len(L) - 3): sc = lerp(1, .42, sm(seg(t, h0 - .1, h0 + .25))) if i == len(L) - 2 else .42
                if y in ("A", "B") and i == len(L) - 1: sc *= 1 - .9 * inc(seg(t, h1, h1 + .3))
                if x == "A": sc *= lerp(.3, 1, outb(seg(t, h0, h0 + .3)))
                if k == 0 and i == 0 and t > h1: p = Vector((.0, -.62, 1.22 + .03 * math.sin(t * 3))) * 1.0; w = sm(seg(t, h1, h1 + .4)); p = fn(1).lerp(p, w)
                if k == 0 and i == 1: w = sm(seg(t, h0, h0 + .3)); p = Vector((.0, -.62, 1.22)).lerp(fn(u), max(w, u))
                turn = i if len(L) > 20 else 1; pose_card(HERO, p, cam, a, (0, math.tau * u * (0 if h1 - h0 < .12 else 1), .25 * math.sin(t * 2)), sc)
                # M1 to M3 send three broadcasts, M4 on sends one.
                if 1 <= k <= 3 and y in ("rt", "B"):
                    for j in (0, 1):
                        tt = t - .14 * (j + 1); u2 = sm(seg(tt, h0, h1))
                        if tt > h0: gv[j] = True; pose_card(GHOST[j], fn(u2) + Vector((0, 0, .12 * (j + 1))), cam, a, (0, math.tau * u2, 0), sc * .9)
        # M0: the other moves wait for the same tick.
        if k == 0:
            for j in range(6):
                h0 = HOPS[0][0][1] + .6 + j * .62; tick = HOPS[0][1][1]
                if h0 < t < tick + 1.3:
                    gv[j] = True; aa = -.9 + j * .62; hold = Vector(((-1, 1)[j % 2] * (.95 + .16 * (j // 2)), -.25 - .1 * (j // 2), 1.02 + .42 * (j // 2) + .03 * math.sin(t * 2.6 + j)))
                    if t < tick: w = sm(seg(t, h0, h0 + .6)); src = PART["A" if j % 2 == 0 else "B"]["port"]; q = src.lerp(hold, w) + Vector((0, 0, 1.2 * w * (1 - w)))
                    else: w = sm(seg(t, tick + j * .07, tick + .75 + j * .07)); q = hold.lerp(PART["B" if j % 2 == 0 else "A"]["port"], w) + Vector((0, 0, 1.2 * w * (1 - w)))
                    pose_card(GHOST[j], q, cam, a, (0, math.tau * w, .2 * math.sin(t + j)), .55 * (1 - .9 * seg(t, tick + .9 + j * .06, tick + 1.25)))
        if t > HOLD + 2.8:                      # the last card comes out of the smallest doll, to the lens
            x = t - HOLD - 2.8; u = sm(x / 2.3); v = True; w0 = Vector((0, 0, TOPZ + .16)); fwd = (pos - w0); w1 = pos - fwd.normalized() * .115
            m = w0.lerp(w1, u) + Vector((0, 0, .34 * 4 * u * (1 - u) * .7)); q = (pos - m).normalized().to_track_quat("Z", "Y") @ Euler((0, math.pi + (1 - u) * 4 * math.pi, 0)).to_quaternion()
            im = RIG.rotation_euler.to_quaternion().inverted(); HERO.location = Matrix.Rotation(-a, 3, "Z") @ (m / s); HERO.rotation_quaternion = im @ q; HERO.scale = (lerp(.12, .42, u) / s,) * 3
    vis(HERO, v)
    for g, x in zip(GHOST, gv): vis(g, x)

rs = np.random.default_rng(0x5eed); U1, U2, U3 = rs.random(60000), rs.random(60000), rs.random(60000)
def pose_swarm(t, k, tr, s, a):
    pts = None
    if COUNT0 - .01 < t < COUNT1 + .1:           # one real second: every card that is in the air now
        PO, RO, SC = [], [], []; T = (t - COUNT0) / (COUNT1 - COUNT0); span = .6 / (COUNT1 - COUNT0)
        for j in range(14):
            n = N[j]; i0, i1 = int(T * n), min(n, int((T + span) * n) + 1)
            if i1 <= i0: continue
            i = np.arange(max(i0, 0), i1); u = np.clip((i / n - T) / span, 0, 1); seat, ya = seat_of(i); b = spot(j) if j < 13 else Vector((0, 0, 0)); cy, sy = math.cos(STACKYAW[j]), math.sin(STACKYAW[j])
            zt = height(j, t); big = min(1, n / 9000); rad = (u ** .8) * (.35 + (1.1 + .9 * U1[i]) * (.35 + .65 * big)); th = i * 2.399963 * .13 + u * 5.2 + U2[i] * .9 + t * .6
            x = b.x + (seat[:, 0] * cy - seat[:, 1] * sy) * (1 - u) + np.cos(th) * rad; y = b.y + (seat[:, 0] * sy + seat[:, 1] * cy) * (1 - u) + np.sin(th) * rad; z = np.maximum(.02, zt + u * (1 - u) * 1.5 * (.4 + U3[i]) - u * u * zt * (.25 + .6 * U1[i]))
            PO.append(np.stack([x, y, z], 1)); w = np.minimum(1, u * 2.2); RO.append(np.stack([w * 7 * (U1[i] - .5) * (1 + u), w * 7 * (U2[i] - .5) * (1 + u), STACKYAW[j] + u * 9 * (U3[i] - .5)], 1)); SC.append(np.minimum(1, (1 - u) * 6) * .9)
        if PO:
            q, c, d = np.concatenate(PO), np.array(camera(t)[0]), np.array(camera(t)[1]); ax = d - c; D0 = np.linalg.norm(ax); ax /= D0; w = q - c; al = w @ ax
            pe = np.linalg.norm(w - al[:, None] * ax, axis=1); near = np.clip((np.linalg.norm(w, axis=1) - .9) / .8, 0, 1)   # a clear lane from the lens to the doll
            lane = np.where(al < D0 + .15, np.clip((pe - .34 * np.clip(al / D0, .4, 1)) / .25, 0, 1), 1)
            pts = (q, np.concatenate(RO), np.concatenate(SC) * near * lane)
    elif 10 <= k and t < FIN - .4:               # one-box rows: a stream of moves through the open doll
        t0 = HOPS[k][-1][2] + .2; t1 = T0[k] + R[k]["dur"] - 1.2; n = {10: 260, 11: 500, 12: 900, 13: 1500}[k]; env = sm(seg(t, t0, t0 + .7)) * (1 - sm(seg(t, t1, t1 + .6)))
        if env > 0:
            i = np.arange(n); sp = {10: .34, 11: .46, 12: .62, 13: .8}[k]; u = np.mod(U1[i] + t * sp, 1); side = np.where(U2[i] < .5, 1, -1); A, M, B = np.array([-2.95, -1.4, .8]), np.array([0, -.1, 1.35]), np.array([2.95, -1.4, .8])
            X = np.where((side > 0)[:, None], A, B); Y = np.where((side > 0)[:, None], B, A); v = u[:, None]; p = np.where(v < .5, X + (M - X) * (v * 2), M + (Y - M) * (v * 2 - 1)); w = 4 * np.abs(np.mod(u * 2, 1) * (1 - np.mod(u * 2, 1))); wid = .16 + .34 * w
            ph = U3[i] * math.tau + u * 14 + t; p[:, 2] += .95 * w + np.sin(ph) * wid; p[:, 1] += np.cos(ph) * wid; ca, sa = math.cos(a), math.sin(a); p *= s; q = np.stack([p[:, 0] * ca - p[:, 1] * sa, p[:, 0] * sa + p[:, 1] * ca, p[:, 2]], 1)
            pts = (q, np.stack([ph, ph * .7 + U1[i] * 6, ph * .4], 1), s * 1.0 * env * np.minimum(1, np.minimum(u, 1 - u) * 12) * (1.5 if k == 10 else 1.3 if k < 13 else 1.1))
    v = pts is not None
    if FLY.hide_render == v: FLY.hide_render = not v
    if v: set_points(FLY, *pts)

# ---------------------------------------------------------------- render settings
def setup():
    r = scene.render; r.engine = "BLENDER_EEVEE"; r.resolution_x, r.resolution_y = 1920, 1080; r.resolution_percentage = opt("--scale", 100); r.fps = S.FPS
    r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.compression = 25
    e = scene.eevee; e.taa_render_samples = opt("--samples", 16); e.use_raytracing = opt("--rt", 1) == 1; e.ray_tracing_method = "SCREEN"
    e.ray_tracing_options.resolution_scale = "2"; e.ray_tracing_options.trace_max_roughness = .35; e.use_fast_gi = True; e.fast_gi_resolution = "4"; e.fast_gi_ray_count = 1; e.fast_gi_step_count = 6
    e.shadow_ray_count = 1; e.shadow_step_count = 4; e.bokeh_max_size = 60; e.shadow_pool_size = "512"
    scene.view_settings.view_transform = "Khronos PBR Neutral"; scene.view_settings.exposure = opt("--ev", .15)
    g = D.node_groups.new("comp", "CompositorNodeTree"); g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); scene.compositing_node_group = g
    rl, gl, out = g.nodes.new("CompositorNodeRLayers"), g.nodes.new("CompositorNodeGlare"), g.nodes.new("NodeGroupOutput")
    for nm, val in (("Type", "Bloom"), ("Quality", "Medium"), ("Threshold", 1.6), ("Strength", .28), ("Size", .5)):
        if nm in gl.inputs: gl.inputs[nm].default_value = val
    g.links.new(rl.outputs["Image"], gl.inputs["Image"]); g.links.new(gl.outputs["Image"], out.inputs[0]); r.compositor_device = "GPU"
setup()

if __name__ == "__main__":
    import time
    if "--at" in argv: frames = [int(float(x) * S.FPS) for x in argv[argv.index("--at") + 1].split(",")]
    else: frames = range(int(argv[2]), min(int(argv[3]), S.FRAMES), int(argv[4]) if len(argv) > 4 and argv[4].isdigit() else 1)
    os.makedirs(OUT, exist_ok=True)
    for n in frames:
        fp = os.path.join(OUT, f"{n:05d}.png")
        if os.path.exists(fp) and "--force" not in argv: continue
        t0 = time.time(); pose(n / S.FPS); t1 = time.time(); scene.render.filepath = fp + ".part.png"; bpy.ops.render.render(write_still=True); os.replace(fp + ".part.png", fp)
        print(f"frame {n} pose {t1 - t0:.2f} render {time.time() - t1:.2f}", flush=True)
