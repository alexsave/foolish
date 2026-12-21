"""The town of the Supabase builds, layout T2 (STORYBOARD 6.3).
A scene asks for one building: kit.town("postgres"). It is made at the first call.

| name | moving parts |
|---|---|
| kong | - |
| gotrue | .light(x): the windows, 1 lit, 0 dark; .gate(x): the barrier, 0 shut, 1 up |
| postgrest | - |
| postgres | .drawer(i, x): table i of games, game_decks, player_hands, bot_hands; 1 is out. .glow(x): the slits between the tiers while SQL runs |
| padlock, padlock2 | .open(x): 0 shut, 1 open. At rest they are open. They stand in M1 and M2 |
| dial | .show(v): the version; 41.5 is half a turn from 41 to 42. .lamps(ok, no): the green and the red lamp. It stands from M3 |
| realtime | .ring(x): turns the bell by x radians; .pull(x): the rope, 1 is down |
| bells | .ring(i, x): bell 0 seat A, 1 seat B, 2 spectators. One bar, one rope: .pull(x). They stand from M4; the single bell is gone then |
| game_logs | .sheet(x): one new sheet falls on the stack; 0 is out of sight, 1 lies there |
| cron | .hand turns around z |

kit.dress(k) puts all that stands at the handover of build k at rest, with the version of VERSION[k] on the dial.
Functions for build(), after `from kit import town`:
coin(key, words, material)     a token with words, as "bot loop" in GREY
sheet(key, table, json=False)  a sheet of paper: a table of the game, or its copy as JSON text
study()                        what an open doll shows at its rim: a wood floor and the book "TypeScript rules"; .page is the leaf that turns
line(key, n, points)           a queue of cards along a path: .set(t, shift) in the pose"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import mats, state, world
from .actor import Actor, chain
from .cards import small
from .dolls import smooth_prof
from .ease import cl, sm
from .mats import CREAM, DKGREEN, GOLD, GREEN, INK, LABEL, RED, WOOD, hexc, mat
from .mesh import ball, box, empty, lathe, link, obj, ring, text
from .props import clock
from .rng import rng

D = bpy.data
# Places in rig units; build(name, at=...) puts a building in another place. The locks and the dial hang on the front of the drum.
T2 = {"kong": (0, -2.3, 0), "gotrue": (-3.1, 1.3, 0), "cron": (-3.3, 2.8, 0), "postgrest": (2.0, .6, 0), "postgres": (3.5, 2.0, 0), "game_logs": (4.6, 1.4, 0), "realtime": (2.7, -1.2, 0),
      "bells": (2.7, -1.2, 0), "padlock": (3.14, 1.20, .77), "padlock2": (3.86, 1.20, .77), "dial": (3.5, 2.0, .81)}
TILT = .22                              # the plates lean back, because the camera looks down 24 degrees or more
VERSION = {3: 44, 4: 45, 5: 46, 6: 47, 7: 48}       # what the dial shows at the handover of each build


# ---------------------------------------------------------------- materials
def worn(name, a, b, r0, r1):
    """Metal that hands have rubbed: wide soft patches of clean and dull, which 1 or 2 samples show without noise."""
    m = mat(name, a, 1, r0); nt = m.node_tree; nd, ln = nt.nodes, nt.links; p = nd["Principled BSDF"]
    tc = nd.new("ShaderNodeTexCoord"); n = nd.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 5; n.inputs["Detail"].default_value = 2; ln.new(tc.outputs["Object"], n.inputs["Vector"])
    f = nd.new("ShaderNodeMapRange"); f.inputs[1].default_value = .42; f.inputs[2].default_value = .64; ln.new(n.outputs[0], f.inputs[0])
    x = nd.new("ShaderNodeMix"); x.data_type = "RGBA"; x.inputs[6].default_value = (*a, 1); x.inputs[7].default_value = (*b, 1); ln.new(f.outputs[0], x.inputs[0]); ln.new(x.outputs[2], p.inputs["Base Color"])
    r = nd.new("ShaderNodeMapRange"); r.inputs[3].default_value = r0; r.inputs[4].default_value = r1; ln.new(f.outputs[0], r.inputs[0]); ln.new(r.outputs[0], p.inputs["Roughness"])
    return m


def vine(name, base):
    """The vine of the floor on lacquer of any colour: gold leaf and red berries. v runs 0 to 1 over the height of a band."""
    m, c, _ = mats.painted(name, "floor.png", "floor_m.png", .26); nt = m.node_tree; nd, ln = nt.nodes, nt.links; p = nd["Principled BSDF"]
    sp = nd.new("ShaderNodeSeparateColor"); ln.new(c.outputs[0], sp.inputs[0]); f = nd.new("ShaderNodeMapRange"); f.inputs[1].default_value = .10; f.inputs[2].default_value = .35; ln.new(sp.outputs[0], f.inputs[0])
    x = nd.new("ShaderNodeMix"); x.data_type = "RGBA"; x.inputs[6].default_value = (*base, 1); ln.new(f.outputs[0], x.inputs[0]); ln.new(c.outputs[0], x.inputs[7]); ln.new(x.outputs[2], p.inputs["Base Color"])
    return m


WGOLD = worn("worn gold", (.95, .56, .14), (.42, .21, .05), .2, .42)
BOW = mat("padlock ring", (.80, .84, .90), .55, .34, emit=(.80, .84, .90), es=.10)     # light, so that open and shut read from far
WSTEEL = worn("worn steel", (.62, .66, .72), (.26, .27, .30), .22, .45)
V_INK, V_GREEN, V_RED = vine("vine ink", (.006, .005, .005)), vine("vine green", hexc("#0b6b45")), vine("vine red", hexc("#8f1208"))
PAPER = mat("paper", hexc("#d9c69c"), 0, .7)
DEEP = mat("deep red", hexc("#7c0f07"), 0, .3, 1)
TEAL = mat("teal", hexc("#0a6f69"), 0, .3, 1)
DULL = mat("dull green", hexc("#03241a"), 0, .85); DULL.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .15      # flat tops: they do not mirror the rim light
SLAB = mat("slab", (.004, .005, .004), 0, .6); SLAB.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .2
LIT = mat("lit window", (0, 0, 0), emit=(1, .48, .10), es=3.4)


# ---------------------------------------------------------------- parts
def fuse(root, keep=()):
    """Makes one mesh of everything under root, without the parts of `keep`. A frame then has few objects, whatever the carving."""
    keep = {k.name for k in keep}; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    V, F, T, S, M, U, slots, gone, b = [], [], [], [], [], [], [], [], 0; inv = chain(root).inverted(); todo = list(root.children)
    while todo:
        o = todo.pop(0)
        if o.name in keep: continue
        todo += o.children; gone.append(o)
        if o.type not in ("MESH", "FONT", "CURVE"): continue
        e = o.evaluated_get(dg); me = e.to_mesh(); m = np.array(inv @ chain(o)); n, l, k = len(me.vertices), len(me.loops), len(me.polygons)
        v = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", v); V.append(v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
        i = np.empty(l, np.int32); me.loops.foreach_get("vertex_index", i); F.append(i + b); b += n
        t = np.empty(k, np.int32); me.polygons.foreach_get("loop_total", t); T.append(t)
        s = np.empty(k, bool); me.polygons.foreach_get("use_smooth", s); S.append(s)
        u = np.zeros(l * 2, np.float32)
        if len(me.uv_layers): me.uv_layers[0].data.foreach_get("uv", u)
        U.append(u); at = []
        for q in o.data.materials:
            if q not in slots: slots.append(q)
            at.append(slots.index(q))
        mi = np.empty(k, np.int32); me.polygons.foreach_get("material_index", mi); M.append(np.array(at)[np.minimum(mi, len(at) - 1)]); e.to_mesh_clear()
    V, F, T, S, M, U = map(np.concatenate, (V, F, T, S, M, U)); me = D.meshes.new(root.name + " body")
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.loops.add(len(F)); me.loops.foreach_set("vertex_index", F.astype(np.int32))
    me.polygons.add(len(T)); me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(T)[:-1]]).astype(np.int32))
    for q in slots: me.materials.append(q)
    me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", S); me.polygons.foreach_set("material_index", M.astype(np.int32)); me.uv_layers.new(name="UVMap").data.foreach_set("uv", U); me.update()
    for o in reversed(gone):
        if o.type == "EMPTY" and o.children: continue               # it carries a part of `keep`
        d = o.data; D.objects.remove(o)
        if d is not None and d.users == 0: (D.meshes if isinstance(d, bpy.types.Mesh) else D.curves).remove(d)
    return obj(root.name + " body", me, root)


def no_rim(o):
    """The low rim light does not reach this object: paper would turn to mint in it."""
    world._c.objects.link(o); world._c.collection_objects[-1].light_linking.link_state = "EXCLUDE"
    return o


def band(parent, r, z0, z1, m, r1=None, n=56, rows=1):
    """A painted band between two heights. The vine repeats so that it keeps its shape; a high band gets more rows."""
    r1 = r if r1 is None else r1; h = z1 - z0; o = lathe("band", [(r, 0), ((r + r1) / 2, h / 2), (r1, h)], parent, [m], (0, 0, z0), n)
    d = o.data.uv_layers[0].data; a = np.empty(len(d) * 2, np.float32); d.foreach_get("uv", a); a[::2] *= max(1, round(math.tau * r / h * rows)); a[1::2] *= rows; d.foreach_set("uv", a)
    return o


def strip(parent, w, h, m, loc, reps, side=-1):
    """A flat painted board that looks to -y (side -1) or +y."""
    me = D.meshes.new("strip"); x = w / 2 * -side; me.from_pydata([(-x, 0, 0), (x, 0, 0), (x, 0, h), (-x, 0, h)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name="UVMap").data
    for i, q in enumerate(((0, 0), (reps, 0), (reps, 1), (0, 1))): uv[i].uv = q
    return obj("strip", me, parent, [m], loc)


def steps(parent, r, n=2, h=.05, m=None, sides=56):
    """Round steps at the foot, each with a worn gold nose."""
    for i in range(n):
        q = r + (n - 1 - i) * .07; lathe("step", [(1e-4, 0), (q, 0), (q, h * .72), (q - .012, h), (1e-4, h)], parent, [m or INK], (0, 0, i * h), sides); ring("nose", q - .004, .009, parent, WGOLD, (0, 0, (i + .86) * h))
    return n * h


def prism(name, P, y0, y1, parent, m, loc=(0, 0, 0), a=0.0, bev=.006):
    """A board with the outline P (x, z), from y0 in front to y1 behind, turned by a around z."""
    k = len(P); me = D.meshes.new(name)
    me.from_pydata([(x, y0, z) for x, z in P] + [(x, y1, z) for x, z in P], [], [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)])
    o = obj(name, me, parent, [m], loc); o.rotation_euler = (0, 0, a)
    if bev: b = o.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = 2; b.limit_method = "ANGLE"; b.angle_limit = .8
    return o


def arch(name, w, h, d, parent, m, loc=(0, 0, 0), a=0.0, point=.0, bev=.006, n=12):
    """A door, a window or a gable: a board with a round top, or a pointed top when point is over 0. Its back is at loc, its face looks away from the axis at angle a."""
    r = w / 2; P = [(-r, 0), (r, 0)]
    for i in range(n + 1): q = i / n * math.pi; P.append((r * math.cos(q), h - r + r * math.sin(q) + point * max(0, math.sin(q)) ** 8))
    return prism(name, P, -d, 0, parent, m, loc, a, bev)


def on_wall(r, a, z): return (math.sin(a) * r, -math.cos(a) * r, z)


def window(parent, r, a, z, w, h, lit):
    """A lit window in a gold frame, with a cross bar."""
    arch("wf", w * 1.42, h * 1.2, .030, parent, WGOLD, on_wall(r - .012, a, z - h * .10), a); arch("wl", w, h, .012, parent, lit, on_wall(r + .016, a, z), a, bev=0)
    for x, q, dz in ((w * .12, h * .97, 0), (w, w * .12, h * .50)): box("wb", x, .012, q, parent, WGOLD, on_wall(r + .030, a, z + dz), 0).rotation_euler = (0, 0, a)


def door(parent, r, a, z, w, h, m=RED):
    """An arched door: frame, two leaves, straps, rings to pull."""
    arch("df", w * 1.34, h * 1.13, .045, parent, WGOLD, on_wall(r - .015, a, z), a); arch("dl", w, h * .97, .012, parent, m, on_wall(r + .030, a, z), a, bev=.004)
    e = empty("de", parent); e.location = on_wall(r + .044, a, z); e.rotation_euler = (0, 0, a)
    box("ds", .010, .008, h * .93, e, INK, (0, 0, 0), 0)
    for q in (.20, .62): box("dh", w * .9, .010, h * .055, e, WGOLD, (0, 0, h * q), .003)
    for s in (-1, 1): ring("dr", w * .085, w * .022, e, GOLD, (s * w * .17, -.010, h * .42), (math.pi / 2, 0, 0), 20)


def crown(parent, r, z, n, w, h, m, tilt=.12):
    """A ring of small pointed gables, as at the foot of a church dome."""
    for i in range(n):
        a = (i + .5) / n * math.tau; e = empty("ko", parent); e.location = on_wall(r, a, z); e.rotation_euler = (0, 0, a); t = empty("kt", e); t.rotation_euler = (tilt, 0, 0)
        arch("kg", w, h, .035, t, WGOLD, point=h * .28); arch("ki", w * .72, h * .76, .012, t, m, (0, -.033, h * .07), point=h * .22, bev=0)


def onion(parent, z, r, m, cross=True, air=.0035):
    """An onion dome of radius r with its foot at z. air: the gap (in parent units) under each gold band, so that a band never lies on or cuts
    into the drum or the dome under it (G10). The base band (radius .6 r, tube .09 r) stands air over z; the top band (radius .17 r, tube
    .035 r) stands air over the dome where its hole is (the dome is .135 r wide at 1.86 r)."""
    p = [(.55, 0), (.62, .06), (.86, .25), (1.0, .55), (.93, .9), (.66, 1.25), (.34, 1.55), (.14, 1.85), (.05, 2.1), (.0, 2.2)]
    o = lathe("onion", [(a * r, b * r) for a, b in smooth_prof(p, 3)], parent, [m], (0, 0, z), 48)
    ring("ob", r * .6, r * .09, parent, WGOLD, (0, 0, z + r * .09 + air)); ring("ot", r * .17, r * .035, parent, GOLD, (0, 0, z + 1.895 * r + air), n=24)
    if cross: ball("ok", r * .13, parent, GOLD, (0, 0, z + 2.22 * r)); lathe("os", [(r * .035, 0), (r * .02, r * .6)], parent, [GOLD], (0, 0, z + 2.25 * r), 12); ball("ot", r * .05, parent, GOLD, (0, 0, z + 2.87 * r))
    return o


def wire(name, pts, r, parent, m, res=3):
    """A bent rod along points."""
    c = D.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = res; c.use_fill_caps = True; s = c.splines.new("POLY"); s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    s.use_smooth = True; c.materials.append(m); return link(D.objects.new(name, c), parent)


def hang(a, b, sag, n=20):
    """Points of a rope that hangs between a and b."""
    a, b = Vector(a), Vector(b); return [a.lerp(b, i / n) - Vector((0, 0, sag * 4 * i / n * (1 - i / n))) for i in range(n + 1)]


def rope(pts, r, parent, turns=12):
    """Two strands, cream and red, that turn around each other along points."""
    P = [Vector(p) for p in pts]; k = len(P)
    for s, m in ((0, CREAM), (1, RED)):
        out = []
        for i, p in enumerate(P):
            d = (P[min(k - 1, i + 1)] - P[max(0, i - 1)]).normalized(); x = d.cross(Vector((0, 1, .01))).normalized(); y = d.cross(x); q = i / (k - 1) * turns * math.tau + s * math.pi
            out.append(p + (x * math.cos(q) + y * math.sin(q)) * r * .55)
        wire("rope", out, r * .62, parent, m, 2)


def pull_rope(parent, loc, n):
    """A rope with a red handle that hangs from loc. Returns its root, which a pose moves down."""
    o = empty("rope", parent); o.location = loc; z = -n * .0125; rope([(0, 0, z + i * .0125) for i in range(n + 1)], .016, o, n * .23)
    lathe("rt", [(1e-4, -.10), (.030, -.095), (.034, -.03), (.014, .0), (1e-4, .005)], o, [RED], (0, 0, z), 14); ring("rg", .022, .007, o, GOLD, (0, 0, z), n=16); fuse(o); return o


def tower(parent, r, h, m, lit=LIT, win=4, wz=.55, ww=.42, wh=.26, skip=(), turn=.5):
    """A round tower: steps, a dark painted belt at the foot, a painted shaft, windows and a cornice."""
    z = steps(parent, r * 1.16); b = min(.17, h * .16)
    band(parent, r * 1.03, z, z + b, V_INK); band(parent, r, z + b, h - .10, m, r1=r * .95, rows=max(1, round((h - b - .2) / .40))); ring("tb", r * 1.035, .014, parent, WGOLD, (0, 0, z + b))
    lathe("tc", [(r * .95, -.10), (r * 1.02, -.085), (r * 1.02, -.07), (r * 1.10, -.04), (r * 1.16, -.03), (r * 1.16, 0), (1e-4, .0)], parent, [DKGREEN], (0, 0, h), 48); ring("tr", r * 1.16, .013, parent, WGOLD, (0, 0, h - .012)); ring("tq", r * .985, .010, parent, WGOLD, (0, 0, h - .105))
    for i in range(win):
        if i not in skip: window(parent, r * .975, (i + turn) / win * math.tau, h * wz - r * .2, r * ww, h * wh, lit)


# ---------------------------------------------------------------- the buildings
def kong(at, wide=1.4, high=1.5, label="Kong", tilt=TILT):
    """The gateway: an arch between two small towers. Every call passes under it. Its height and place leave the name on the belly of
    the doll in sight, under the beam at the handover camera and over it from 30 degrees up."""
    a = Actor("kong", at, (0, 0, .55), (0, 0, .7), label, .15 if tilt else .2, plate_at=(-wide / 2, -.34, 0) if tilt else (0, -.62, 0), tilt=tilt); e = a.e; w = wide / 2 - .03; n, c = 10, .26
    for d in (-1, 1):
        t = empty("kt", e); t.location = (d * w, 0, 0); tower(t, .17, high - .15, V_GREEN, wz=.60, ww=.5, wh=.2); crown(t, .165, high - .155, 8, .13, .13, RED); onion(t, high - .15, .2, mats.S_RC)
        # A bracket in the corner makes an arch of the opening.
        P = [(0, 0)] + [(-d * (c - c * math.cos(i / n * math.pi / 2)), -c + c * math.sin(i / n * math.pi / 2)) for i in range(n + 1)]
        P = P[:1] + [(-d * c * (1 - math.sin(i / n * math.pi / 2)), -c * (1 - math.cos(i / n * math.pi / 2))) for i in range(n + 1)]
        prism("kc", P if d < 0 else P[::-1], -.05, .05, e, WGOLD, (d * (w - .15), 0, high - .17), bev=.004)
        x = d * .40; lathe("kl", [(1e-4, -.115), (.026, -.11), (.036, -.06), (.026, -.015), (1e-4, 0)], e, [LIT], (x, 0, high - .23), 12); wire("kh", [(x, 0, high - .23), (x, 0, high - .15)], .006, e, GOLD)
        for r, z in ((.030, .34), (.028, .245)): ring("kr", r, .007, e, GOLD, (x, 0, high - z), n=16)
    L = wide - .30; box("kb", L, .20, .15, e, DKGREEN, (0, 0, high - .17)); box("kb2", L + .06, .25, .035, e, WGOLD, (0, 0, high - .025), .01); box("kb3", L + .04, .23, .022, e, WGOLD, (0, 0, high - .182), .008)
    for s in (-1, 1): strip(e, L, .120, V_INK, (0, s * .102, high - .155), 8, s)
    for i, (x, hh) in enumerate(((-.38, .12), (-.19, .15), (0, .20), (.19, .15), (.38, .12))): arch("kg", .18, hh, .05, e, WGOLD, (x, .025, high + .008), point=.035); arch("ki", .125, hh * .74, .012, e, RED if i % 2 == 0 else DKGREEN, (x, -.023, high + .014), point=.025, bev=0)
    box("kf", wide - .34, .5, .03, e, SLAB, (0, 0, 0), .008); [box("kn", wide - .34, .016, .012, e, WGOLD, (0, s * .25, .022), 0) for s in (-1, 1)]
    fuse(e); return a


class Booth(Actor):
    LIT = 3.4
    def light(self, x): self.windows.default_value = self.LIT * x
    def gate(self, x): self.arm.rotation_euler = (0, 1.25 * x, 0)


def gotrue(at, tilt=TILT):
    """The guard booth: a key over the door and a barrier in front of it."""
    a = Booth("gotrue", at, (0, -.62, 1.0), (0, 0, .9), "GoTrue", tilt=tilt); e = a.e; lit = mat("booth window", (.015, .010, .008), 0, .15, emit=(1, .48, .10), es=Booth.LIT); a.windows = mats.dial(lit)
    tower(e, .36, 1.02, V_RED, lit, win=6, wz=.60, ww=.40, wh=.30, skip=(0,), turn=0); door(e, .36, 0, .10, .25, .58, DKGREEN)
    k = empty("key", e); k.location = (0, -.40, .83); ring("kr", .040, .012, k, GOLD, (-.055, 0, 0), (math.pi / 2, 0, 0), 24); box("kb", .13, .018, .020, k, GOLD, (.045, 0, -.010), .004); [box("kt", .016, .018, .036, k, GOLD, (x, 0, -.042), .003) for x in (.070, .100)]
    crown(e, .37, 1.00, 8, .25, .19, V_RED); P = [(.47, 0), (.43, .07), (.30, .36), (.17, .78), (.06, 1.10), (.03, 1.18)]
    lathe("tent", P, e, [DKGREEN], (0, 0, 1.03), 8, smooth=False)
    for i in range(8): q = i / 8 * math.tau; wire("rib", [(math.sin(q) * r, -math.cos(q) * r, 1.03 + z) for r, z in P], .011, e, WGOLD, 2)
    for r, z in P[1:4]: ring("tr", r * .97, .010, e, WGOLD, (0, 0, 1.03 + z), n=8)
    ball("tt", .065, e, GOLD, (0, 0, 2.24)); lathe("ts", [(.014, 0), (.006, .22)], e, [GOLD], (0, 0, 2.28), 10); box("fl", .17, .012, .085, e, RED, (.088, 0, 2.40), .004)
    x, y = .50, -.34; lathe("bp", [(.045, 0), (.045, .03), (.026, .05), (.026, .46), (1e-4, .48)], e, [WGOLD], (x, y, 0), 16)
    a.arm = empty("arm", e); a.arm.location = (x, y, .40)
    for i in range(6): lathe("ba", [(1e-4, 0), (.020, 0), (.020, .145), (1e-4, .145)], a.arm, [RED if i % 2 == 0 else CREAM], (-.145 * i, -.04, 0), 12).rotation_euler = (0, -math.pi / 2, 0)
    ball("bw", .050, a.arm, WGOLD, (.06, -.04, 0)); fuse(a.arm); fuse(e, [a.arm]); return a


def pgrest(at, tilt=TILT):
    """The translator from HTTP to SQL: two signs, one for each language."""
    a = Actor("postgrest", at, (-.05, -.62, 1.15), (0, 0, 1.1), "PostgREST", tilt=tilt); e = a.e
    tower(e, .33, 1.40, V_INK, win=6, wz=.72, ww=.40, wh=.21, skip=(0,), turn=0); door(e, .33, 0, .10, .22, .50, TEAL)
    lathe("bal", [(.33, 0), (.43, .05), (.45, .06), (.45, .08), (.33, .08)], e, [DKGREEN], (0, 0, .72), 48); ring("br", .45, .012, e, WGOLD, (0, 0, .79)); ring("bt", .435, .014, e, WGOLD, (0, 0, .915))
    for i in range(20): lathe("bb", [(.010, 0), (.015, .035), (.008, .11)], e, [WGOLD], on_wall(.435, i / 20 * math.tau, .80), 8)
    for s, w in ((-1, "HTTP"), (1, "SQL")):
        q = empty("sg", e); q.location = on_wall(.46, s * .62, .79); q.rotation_euler = (0, 0, s * .62); box("si", .25, .03, .13, q, INK, (0, 0, 0), .012); box("sg", .275, .024, .155, q, WGOLD, (0, .008, -.0125), .012); text(w, .10, q, LABEL, (0, -.019, .062), depth=.004)
    crown(e, .335, 1.385, 8, .24, .19, TEAL); onion(e, 1.40, .36, mats.S_TG); fuse(e); return a


TABLES = ("games", "game_decks", "player_hands", "bot_hands")


class Drum(Actor):
    OUT = .26
    def drawer(self, i, x): a, e = self.slots[i]; e.location = on_wall(.60 + self.OUT * x, a, .14)
    def drawer_at(self, i, x=1.0): return self.loc + Vector(on_wall(.76 + self.OUT * x, self.slots[i][0], .40))
    def glow(self, x): self.slit.default_value = .25 + 6 * x


def pg(at, tilt=TILT):
    """Postgres, the big drum. Its four drawers are the four tables of the game."""
    a = Drum("postgres", at, (-.3, -1.0, 1.5), (0, 0, 1.1), "Postgres", .17 if tilt else .2, plate_at=(0, -.80, 1.24) if tilt else (0, -.62, 0), tilt=tilt); e = a.e
    steps(e, .76, 2, .045, sides=72); slit = mat("drum slit", (0, 0, 0), emit=(1, .42, .08), es=.25); a.slit = mats.dial(slit)
    for i, m in enumerate((V_INK, V_GREEN, V_INK)):
        z = .09 + i * .545; lathe("pgd", [(.60, 0), (.665, .02), (.68, .05)], e, [DKGREEN], (0, 0, z), 72); band(e, .68, z + .05, z + .46, m, n=72); lathe("pge", [(.68, 0), (.665, .03), (.60, .05)], e, [DKGREEN], (0, 0, z + .46), 72)
        for q in (.05, .46): ring("pgr", .682, .017, e, WGOLD, (0, 0, z + q), n=96)
        if i < 2: lathe("pgs", [(.61, 0), (.61, .04)], e, [slit], (0, 0, z + .507), 72)
    lathe("top", [(.68, -.005), (.50, .03), (.36, .06), (1e-4, .06)], e, [DULL], (0, 0, 1.69), 56); crown(e, .50, 1.69, 12, .25, .22, RED); onion(e, 1.74, .58, mats.S_GD)
    a.slots = []
    for i, nm in enumerate(TABLES):
        q = math.radians(-51 + 34 * i); d = empty("drawer", e); d.rotation_euler = (0, 0, q); a.slots.append((q, d))
        box("db", .29, .30, .22 + .0015 * i, d, WOOD, (0, .155, .01 + .0025 * i), .006); box("dp", .25, .26, .012, d, PAPER, (0, .155, .224 + .004 * i), .002)    # each drawer a little different in height: two bodies share no plane; box("dg", .335, .026, .285, d, WGOLD, (0, .006, -.015), .010); box("df", .30, .030, .25, d, DEEP, (0, -.008, 0), .012)
        box("dt", .24, .010, .070, d, INK, (0, -.027, .155), .004); text(nm, .048, d, LABEL, (0, -.034, .189), depth=.002); ring("dr", .032, .008, d, GOLD, (0, -.036, .075), (math.pi / 2, 0, 0), 24); ball("dk", .014, d, GOLD, (0, -.030, .106)); no_rim(fuse(d)); a.drawer(i, 0)
    fuse(e, [d for _, d in a.slots]); return a


def make_bell(parent, r):
    """A bell that hangs from the origin of parent: a shoulder, a lip, two belts and a clapper."""
    k = r / .19; lathe("bl", smooth_prof([(.19 * k, -.36 * k), (.178 * k, -.335 * k), (.15 * k, -.29 * k), (.118 * k, -.17 * k), (.10 * k, -.08 * k), (.06 * k, -.035 * k), (1e-4, -.03 * k)], 3), parent, [GOLD], n=40)
    ring("br", .163 * k, .007 * k, parent, WGOLD, (0, 0, -.31 * k), n=40); ring("br", .125 * k, .006 * k, parent, WGOLD, (0, 0, -.19 * k), n=40); lathe("bi", [(.17 * k, -.352 * k), (1e-4, -.30 * k)], parent, [INK], n=32)
    ball("bc", .042 * k, parent, RED, (0, 0, -.375 * k)); ring("bh", .026 * k, .009 * k, parent, WGOLD, (0, 0, -.010 * k), (math.pi / 2, 0, 0), 20); fuse(parent)


class Tower(Actor):
    def ring(self, x): self.bell.rotation_euler = (0, x, 0)
    def pull(self, x): self.rope.location = (.20, -.36, 1.10 - .14 * x)


def rt(at, tilt=TILT):
    """The bell tower of Realtime."""
    a = Tower("realtime", at, (-.1, -.6, 1.05), (0, 0, 1.0), "Realtime", tilt=tilt); e = a.e
    z = steps(e, .45); band(e, .385, z, z + .14, V_INK); ring("r0", .392, .012, e, WGOLD, (0, 0, z + .14)); band(e, .375, z + .14, .56, V_GREEN); lathe("rc", [(.375, 0), (.43, .035), (.43, .060), (.42, .065), (1e-4, .065)], e, [DKGREEN, DULL], (0, 0, .56), 48, mi=[0, 0, 0, 1]); ring("r1", .43, .013, e, WGOLD, (0, 0, .61)); door(e, .375, 0, .10, .20, .36)
    for i in range(4):
        q = (i + .5) / 4 * math.tau; lathe("rp", smooth_prof([(.045, 0), (.045, .03), (.026, .05), (.034, .22), (.040, .28), (.034, .34), (.024, .50), (.045, .53), (.045, .56)], 2), e, [WGOLD], on_wall(.345, q, .625), 16); wire("ra", [on_wall(.345, q, .80), on_wall(.345, q + math.tau / 4, .80)], .010, e, WGOLD)
    lathe("rr", [(1e-4, -.01), (.40, -.01), (.46, .03), (.46, .07), (.36, .10), (1e-4, .10)], e, [DKGREEN], (0, 0, 1.185), 48); ring("r2", .46, .013, e, WGOLD, (0, 0, 1.235)); crown(e, .375, 1.28, 8, .27, .19, RED); onion(e, 1.31, .30, mats.S_RC)
    a.bell = empty("bell", e); a.bell.location = (0, 0, 1.175); make_bell(a.bell, .20)
    a.rope = pull_rope(e, (0, 0, 0), 50); a.pull(0); fuse(e, [a.bell, a.rope]); return a


class Bells(Actor):
    def ring(self, i, x): self.each[i].e.rotation_euler = (x, 0, 0)
    def pull(self, x): self.rope.location = (.60, -.60, 1.18 - .14 * x); self.beam.rotation_euler = (.5 * x, 0, 0)


def bells(at, tilt=TILT):
    """Three bells on one bar in front of the tower, and one rope that pulls them all. Its place is that of the tower."""
    a = Bells("bells", at, (0, -.6, 1.05), (0, -.52, 1.02)); e = a.e; y, z = -.52, 1.20; a.beam = empty("beam", e); a.beam.location = (0, y, z); a.each = []
    for s in (-1, 1): wire("bk", [(s * .26, -.30, z + .04), (s * .26, y, z + .04)], .020, e, WGOLD); ball("bn", .034, e, GOLD, (s * .26, y - .01, z + .04))
    lathe("bar", smooth_prof([(1e-4, -.57), (.030, -.56), (.034, -.50), (.024, -.44), (.030, 0), (.024, .44), (.034, .50), (.030, .56), (1e-4, .57)], 3), a.beam, [RED], n=20).rotation_euler = (0, math.pi / 2, 0); [ring("bz", .032, .008, a.beam, GOLD, (x, 0, 0), (0, math.pi / 2, 0), 20) for x in (-.52, -.17, .17, .52)]
    box("lv", .07, .16, .03, a.beam, WGOLD, (.60, -.04, -.015), .008); fuse(a.beam)
    for k, x in (("bell_a", -.35), ("bell_b", 0), ("bell_s", .35)):
        b = Actor(k, (x, y, z - .03), (0, -.1, -.15), (0, 0, -.14), lsize=.060, plate_at=(0, -.16, -.46), tilt=tilt, parent=e); make_bell(b.e, .125); state.HIDDEN.discard(b.e.name); a.each.append(b)      # the bar shows them
    a.rope = pull_rope(e, (0, 0, 0), 55); a.pull(0); fuse(e, [a.beam, a.rope] + [b.e for b in a.each]); return a


def cron(at, tilt=TILT):
    """The clock on a post. .hand turns around z."""
    a = Actor("cron", at, (0, 0, 1), (0, 0, 1.3), "pg_cron", .16, tilt=tilt); e = a.e
    steps(e, .22); band(e, .13, .10, .30, V_RED); lathe("cp", smooth_prof([(.15, .30), (.15, .33), (.06, .37), (.045, .55), (.065, .75), (.045, .95), (.075, 1.04), (.10, 1.06)], 3), e, [WGOLD], n=24)
    lathe("cb", [(1e-4, -.05), (.33, -.05), (.385, -.02), (.385, .03), (.33, .06), (1e-4, .06)], e, [RED], (0, 0, 1.42), 56).rotation_euler = (math.pi / 2, 0, 0); a.hand = clock(e, .32, (0, -.058, 1.42), GREEN); onion(e, 1.79, .12, mats.S_RC)
    fuse(a.hand); fuse(e, [a.hand]); return a


class Lock(Actor):
    def open(self, x): self.bow.location = (-.12, 0, .115 + .06 * sm(x * 2)); self.bow.rotation_euler = (0, -.80 * sm(x * 1.6 - .6), 0)


def lock(key, at):
    """A padlock on the drum, for one lock table. Its ring goes up, then swings open."""
    a = Lock(key, at, (0, -.1, 0), (0, 0, 0), lsize=.10, plate_at=(0, -.11, -.40), tilt=TILT); e = a.e
    box("lb", .42, .17, .34, e, WGOLD, (0, 0, -.21), .045).modifiers["b"].segments = 5
    for z in (-.215, .095): box("lt", .435, .185, .035, e, GOLD, (0, 0, z), .014)
    for x in (-.165, .165):
        for z in (-.15, .06): ball("lr", .016, e, GOLD, (x, -.086, z))
    for nm, p, m, q, n in (("le", [(1e-4, .022), (.088, .020), (.098, .008), (.098, 0)], GOLD, (0, -.084, -.045), 36), ("lk", [(1e-4, .003), (.030, .003), (.030, 0)], INK, (0, -.106, -.025), 24)): lathe(nm, p[::-1], e, [m], q, n).rotation_euler = (math.pi / 2, 0, 0)
    arch("lh", .026, .085, .004, e, INK, (0, -.105, -.11), bev=0)
    a.bow = empty("bow", e); R = .12; wire("u", [(0, 0, -.12), (0, 0, .07)] + [(R - R * math.cos(i / 16 * math.pi), 0, .07 + R * math.sin(i / 16 * math.pi)) for i in range(1, 16)] + [(2 * R, 0, .07), (2 * R, 0, 0)], .038, a.bow, BOW, 5); fuse(a.bow)
    box("ha", .10, .30, .05, e, WSTEEL, (0, .20, -.05), .012); box("hb", .30, .03, .24, e, WGOLD, (0, .30, -.14), .010); no_rim(fuse(e, [a.bow])); a.open(1); return a


class Dial(Actor):
    R = .47
    def show(self, v):
        """A value between two numbers turns the wheels. The tens wheel turns with the last step of the units wheel."""
        n = math.floor(v); f = v - n; u = n % 10 + f; t = n // 10 % 10 + (f if n % 10 == 9 else 0)
        for w, x in ((self.tens, t), (self.units, u)): w.rotation_euler = (x / 10 * math.tau, 0, 0)
    def lamps(self, ok=0.0, no=0.0): self.ok.default_value = .04 + 9 * ok; self.no.default_value = .04 + 9 * no


def dial(at, tilt=TILT):
    """The version of the game row: two number wheels in a gold frame on the front of the drum."""
    a = Dial("dial", at, (0, -1.05, 0), (0, -.80, 0), lsize=.115, plate_at=(0, -.93, -.52), tilt=tilt); e = a.e; R = a.R; c = R / math.cos(math.pi / 10); f, H, W = -.79, .17, .30
    cream = mat("wheel", hexc("#e9d8ae"), 0, .42, .3)
    for nm, x in (("tens", -.135), ("units", .135)):
        w = empty(nm, e); w.location = (x, -.28, 0); setattr(a, nm, w)
        o = lathe("wh", [(1e-4, -.122), (c - .012, -.122), (c, -.110), (c, .110), (c - .012, .122), (1e-4, .122)], w, [cream], n=10, smooth=False); o.data.transform(Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Rotation(math.pi / 10, 4, "Z"))
        for i in range(10): q = -i / 10 * math.tau; text(str(i), .34, w, INK, (0, -math.cos(q) * (R + .004), -math.sin(q) * (R + .004)), (math.pi / 2 + q, 0, 0), depth=.004)       # digit i faces -y when the wheel has turned by i tenths
        fuse(w)
    # The frame: bars around a window that shows one number of each wheel.
    for z in (H, -H - .09): box("fh", 2 * W + .18, .20, .09, e, WGOLD, (0, f + .07, z), .018)
    for s in (-1, 1):
        box("fv", .09, .20, 2 * H + .04, e, WGOLD, (s * (W + .045), f + .07, -H - .02), .018); box("fs", .05, .45, 2 * H + .18, e, DEEP, (s * (W + .07), -.56, -H - .09), .012); box("ft", 2 * W + .18, .45, .04, e, DEEP, (0, -.56, s * (H + .08) - .02), .012)
        for z in (-.215, .215): ball("fr", .018, e, GOLD, (s * (W + .045), f - .03, z))
    for nm, x, col in (("ok", -.17, (.05, 1, .25)), ("no", .17, (1, .03, .02))): m = mat("lamp " + nm, (.02, .02, .02), 0, .12, 1, emit=col, es=.04); ball("lp", .048, e, m, (x, f + .02, H + .125)); ring("lr", .050, .012, e, WGOLD, (x, f + .02, H + .100), n=24); setattr(a, nm, mats.dial(m))
    arch("fg", .20, .13, .05, e, WGOLD, (0, f + .05, H + .085), point=.03); arch("fi", .13, .09, .012, e, RED, (0, f - .001, H + .09), point=.02, bev=0)
    fuse(e, [a.tens, a.units]); a.show(41); return a


class Logs(Actor):
    def sheet(self, x): self.top.location = (.01, -.01, .62 + .9 * (1 - sm(x))); state.vis(self.top, x > 0)


def logs(at, tilt=TILT):
    """game_logs, a paper stack on a tray."""
    a = Logs("game_logs", at, (0, 0, .75), (0, 0, .35), "game_logs", .13, tilt=tilt, plate_at=(0, -.45, 0) if tilt else (0, -.62, 0)); r = rng("game_logs"); e = a.e
    for x in (-.25, .25):
        for y in (-.17, .17): lathe("lf", smooth_prof([(.030, 0), (.036, .03), (.020, .06), (.030, .12), (.024, .16)], 2), e, [WGOLD], (x, y, 0), 14)
    box("lt", .64, .48, .045, e, INK, (0, 0, .155), .014); box("lg", .665, .505, .020, e, WGOLD, (0, 0, .165), .008)
    def lines(p, z): [box("ln", .30 if i % 3 else .20, .012, .002, p, INK if i else RED, (-.03 - (0 if i % 3 else .05), .10 - i * .040, z), 0) for i in range(6)]
    for i in range(13): o = box("lg", .48, .35, .026, e, PAPER if i % 4 else CREAM, (r.uniform(-.022, .022), r.uniform(-.022, .022), .20 + i * .029), .004); o.rotation_euler = (0, 0, r.uniform(-.09, .09) if i < 12 else 0)
    lines(e, .5745); a.top = state.hidden(empty("sheet", e)); box("sh", .48, .35, .012, a.top, PAPER, (0, 0, -.034), .003); lines(a.top, -.022); no_rim(fuse(a.top)); no_rim(fuse(e, [a.top])); return a


MADE = {}
MAKERS = dict(kong=kong, gotrue=gotrue, postgrest=pgrest, postgres=pg, realtime=rt, bells=bells, cron=cron, padlock=lambda at: lock("padlock", at), padlock2=lambda at: lock("padlock2", at), dial=dial, game_logs=logs)
def get(name):
    """The building with this name, made once."""
    name = state.canon(name)
    if name not in MADE: MADE[name] = MAKERS[name](T2[name])
    return MADE[name]


def on(k):
    """The things that stand at the handover of build k. It also sets what build k changed: the dark booth, the version, the three bells."""
    if not 1 <= k <= 7: return []
    n = ["kong", "gotrue", "postgrest", "postgres", "realtime"] + (["padlock", "padlock2"] if k <= 2 else ["dial", "cron"]) + (["game_logs"] if k >= 2 else []) + (["bells"] if k >= 4 else [])
    for x in n: get(x)
    MADE["gotrue"].light(k <= 2); state.vis(MADE["realtime"].bell, k < 4); state.vis(MADE["realtime"].rope, k < 4)
    if k >= 3: MADE["dial"].show(VERSION[k])
    return n


# ---------------------------------------------------------------- small things that fly or lie in the doll
def own(key):
    """A thing of the set that a scene puts: hidden at the floor centre until then."""
    return Actor(key, (0, 0, 0))


def coin(key, label, m):
    """A token with a word on it, for work that no player asked for."""
    a = own(key); e = a.e; e.rotation_mode = "QUATERNION"
    lathe("co", [(1e-4, -.03), (.25, -.03), (.265, -.015), (.265, .015), (.25, .03), (1e-4, .03)], e, [m], n=48); ring("cr", .262, .016, e, GOLD)
    for i, w in enumerate(label.split()): text(w, .17, e, CREAM, (0, .075 - i * .165, .034), (0, 0, 0), depth=.004)
    fuse(e); return a


def sheet(key, head, json=False):
    """One sheet of paper: a table of the game, or its copy as JSON text."""
    a = own(key); e = a.e; e.rotation_mode = "QUATERNION"
    box("sh", .34, .44, .008, e, CREAM, (0, 0, 0), .003)
    if json: text("{ }", .20, e, INK, (0, .0, .010), (0, 0, 0), depth=.001); text("JSON", .07, e, RED, (0, .165, .010), (0, 0, 0), depth=.001)
    else:
        text(head, .062, e, RED, (0, .165, .010), (0, 0, 0), depth=.001)
        for i in range(6): box("ln", .27 if i % 3 else .17, .014, .002, e, INK, (0 if i % 3 else -.05, .09 - i * .048, .008), 0)
    no_rim(fuse(e)); return a


def study(key="study"):
    """What the doll holds: a wood floor at the rim and an open book with the rules. .page turns a leaf."""
    a = own(key); e = a.e
    lathe("fl", [(1e-4, .93), (.70, .93), (.755, .95), (.755, .985), (1e-4, .985)], e, [WOOD], n=64); ring("fr", .750, .014, e, GOLD, (0, 0, .985))
    b = empty("book", e); b.location = (0, -.16, 1.0); b.rotation_euler = (.20, 0, 0); b.scale = (1.1, 1.1, 1.1)
    box("cv", .70, .48, .018, b, RED, (0, 0, 0), .006)
    for s in (-1, 1):
        box("pg", .31, .44, .030, b, CREAM, (s * .162, 0, .016), .010)
        for i in range(7): box("ln", .24 if (i + s) % 3 else .15, .012, .002, b, INK, (s * .162 - (0 if (i + s) % 3 else .045), .12 - i * .045, .046), 0)
    text("TypeScript", .058, b, RED, (-.162, .175, .047), (0, 0, 0), depth=.001); text("rules", .058, b, RED, (.162, .175, .047), (0, 0, 0), depth=.001)
    a.page = empty("leaf", b); a.page.location = (0, 0, .050); box("lf", .30, .43, .004, a.page, CREAM, (.155, 0, 0), .001)
    no_rim(fuse(a.page)); no_rim(fuse(e, [a.page])); return a


# ---------------------------------------------------------------- a queue
class Line(Actor):
    """n cards that stand one behind the other along a path on the floor. They throw no shadow."""
    def __init__(self, key, n, pts, gap=.36, h=.40, size=1.5):
        super().__init__(key, (0, 0, 0)); self.n, self.gap, self.h, self.size = n, gap, h, size
        P = [Vector(p) for p in pts]; self.P, self.acc = P, [0.0]
        for a, b in zip(P, P[1:]): self.acc.append(self.acc[-1] + (b - a).length)
        r = rng("line " + key); self.off = [(r.uniform(-.5, .5), r.uniform(0, math.tau)) for _ in range(n)]; self.cards = []
        for i in range(n):
            c = "6789TJQKA"[r.randrange(9)] + "SHDC"[r.randrange(4)]; o = state.hidden(obj(f"{key} {i}", small(c), self.e)); o.visible_shadow = False; self.cards.append(o)

    def at(self, s):
        """The place and the heading at distance s from the head of the line. Past both ends the path goes straight on."""
        i = next((j for j, a in enumerate(self.acc[1:]) if s < a), len(self.P) - 2); a, b = self.P[i], self.P[i + 1]; w = self.acc[i + 1] - self.acc[i]
        return a.lerp(b, (s - self.acc[i]) / w), math.atan2(a.x - b.x, -(a.y - b.y))

    def set(self, t, shift=0.0, show=None):
        """shift is how many places the line has moved on. Card i stands at place i - shift; under place 0 it fades in one step. show(i) gives 0 to 1."""
        self.put()
        for i, o in enumerate(self.cards):
            q = i - shift; s = self.size * cl(q + 1) * (1 if show is None else show(i))
            if s <= 2e-3: state.vis(o, False); continue
            p, a = self.at(q * self.gap); j, f = self.off[i]
            o.location = p + Vector((j * .05, 0, self.h + .015 * math.sin(t * 2.2 + f))); o.rotation_euler = (math.pi / 2 - .30, .05 * math.sin(t * 1.3 + f), j * .25); o.scale = (s, s, s); state.vis(o, True)


def line(key, n, pts, **kw): return Line(key, n, pts, **kw)
