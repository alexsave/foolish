"""The services of M8 and M9, layout C (STORYBOARD 6.4), for S12, S13 and the start of S14. The place is a borrowed theatre:
the town is now painted scenery on tracks, and the program is there only while a call runs.

    kit.cloud("url" | "dynamodb" | "gateway" | "iot" | "wheel" | "stamp" | "boards" | "outline" | "outline2" | "lam")
    gateway.gate(turn, lock)    turn in passes (one pass is a third of a turn); lock 0 to 1 drops the bolt and makes the ring red
    wheel.turn(x)               the vault wheel: x turns. It sits on the front of the DynamoDB stack
    stamp.press(x)              the hand stamp: 0 is up, 1 is down on its pad
    boards.flat(name, ...)      one painted front: "gotrue", "postgrest", "postgres", "realtime"
    outline.look(yaw)           turns the wire figure to the camera
    cloud.Program(kit.doll(9))  the doll that fills when a call arrives and empties after it: kit.stage(t, **program.at(t, calls))
    cloud.Copy("doll2", kit.doll(9), at)   a second copy of it
Make a Program or a Copy in build()."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import mats, state, town
from .actor import Actor
from .dolls import PROF, TOPP, smooth_prof
from .ease import cl, inc, lerp, seg, sm
from .mats import CREAM, GLOWO, GOLD, INK, ORANGE, RED, STEEL, WOOD, mat
from .mesh import D, ball, box, empty, lathe, link, obj, ring, text
from .world import RIG

C = {"url": (0, -2.9, 0), "dynamodb": (3.2, 1.8, 0), "gateway": (2.7, -1.2, 0), "iot": (2.7, -1.2, 0), "lam": (1.12, .2, 2.36),
     "wheel": (0, -.63, 1.42), "stamp": (1.02, -.50, 0), "boards": (0, 0, 0), "outline": (0, 0, 0), "outline2": (-1.95, .1, 0)}
TILT = .22


def on(k):
    """The objects that stand at the handover of build k."""
    return {8: ["url", "dynamodb", "gateway", "wheel", "boards"], 9: ["url", "dynamodb", "iot", "wheel", "stamp", "boards"]}.get(k, [])


# ---------------------------------------------------------------- the services
def furl(at, tilt=TILT):
    """The Function URL ring. A card flies through its middle."""
    z = .95 if tilt else 1.15
    a = Actor("url", at, (0, 0, z), (0, 0, z), "Function URL", .17, tilt=tilt, plate_at=(-1.22, -.02, .80) if tilt else (0, -.62, 0)); e = a.e
    ring("f1", .52, .07, e, ORANGE, (0, 0, z), (math.pi / 2, 0, 0)); ring("f2", .52, .03, e, GOLD, (0, -.07, z), (math.pi / 2, 0, 0)); ring("f3", .42, .012, e, GLOWO, (0, 0, z), (math.pi / 2, 0, 0))
    if tilt: lathe("fp", [(.24, 0), (.22, .05), (.07, .12), (.05, z - .53)], e, [GOLD], n=32); box("fa", .34, .025, .025, e, GOLD, (-.72, .03, .92), .006)      # the arm that holds the sign
    return a


def dyn(at, tilt=TILT):
    """The hexagon stack, with one flat side to the front for the wheel. .glow is the light of its bands (6 at rest)."""
    a = Actor("dynamodb", at, (-.2, -1.0, 1.4), (0, 0, 1.5), "DynamoDB", tilt=tilt, plate_at=(0, -.25, 2.50) if tilt else (0, -.62, 0))
    g = a.spin = empty("dg", a.e); body = mat("dynbody", mats.hexc("#d2500c"), 0, .45, .35); band = mat("dynband", (0, 0, 0), emit=(1, .25, .03), es=6); a.glow = mats.dial(band)
    for i in range(4):
        for nm, p, m in (("dy", [(1e-4, 0), (.62, 0), (.7, .05), (.7, .3), (.62, .35), (1e-4, .35)], body), ("dz", [(.71, .14), (.72, .16), (.72, .19), (.71, .21)], band)):
            lathe(nm, p, g, [m], (0, 0, .75 + i * .46), 6, smooth=False).rotation_euler = (0, 0, math.pi / 6)
    return a


def wheel(at):
    """The vault door on the front of the stack. Its .spin turns around y."""
    a = Actor("wheel", at, (0, -.34, 0), (0, -.1, 0), lsize=.15, plate_at=(0, -.16, -1.04), tilt=TILT, parent=get("dynamodb").e); e = a.e
    d = empty("wd", e); d.rotation_euler = (math.pi / 2, 0, 0)
    lathe("wf", [(1e-4, .05), (.40, .05), (.43, .035), (.45, 0), (.45, -.02)], d, [INK], n=48); ring("wg", .45, .028, d, GOLD, (0, 0, .01)); lathe("wa", [(.05, .04), (.045, .14)], d, [STEEL], n=24)
    for i in range(8): q = (i + .5) * math.tau / 8; ball("wb", .02, d, GOLD, (math.sin(q) * .395, math.cos(q) * .395, .05))
    g = a.spin = empty("ws", e); g.location = (0, -.17, 0)
    ring("wr", .30, .036, g, GOLD, rot=(math.pi / 2, 0, 0))
    for i in range(5):
        q = empty("wq", g); q.rotation_euler = (0, i * math.tau / 5, 0)
        box("wk", .045, .045, .37, q, GOLD, (0, 0, 0), .012); ball("wn", .052, q, RED if i == 0 else GOLD, (0, 0, .385))
    ball("wh", .085, g, RED)
    a.turn = lambda x: setattr(g, "rotation_euler", (0, x * math.tau, 0))
    return a


def stamp(at):
    """The hand stamp of M9 on its own desk beside the stack. .head goes down on the pad; the port is on the pad."""
    a = Actor("stamp", at, (0, -.05, 1.12), (0, 0, 1.3), lsize=.15, plate_at=(0, -.42, 0), tilt=TILT, parent=get("dynamodb").e); e = a.e
    lathe("sd", [(.26, 0), (.24, .05), (.08, .12), (.06, .90), (.12, .98)], e, [GOLD], n=32); box("st", .62, .62, .07, e, ORANGE, (0, 0, .98), .025); box("sp", .50, .50, .02, e, INK, (0, 0, 1.05), .008)
    h = a.head = empty("sh", e); h.location = (0, 0, 1.50)
    lathe("sb", [(1e-4, 0), (.17, 0), (.18, .015), (.18, .06), (.14, .09), (.05, .12), (1e-4, .12)], h, [GOLD], n=40); ring("sg", .12, .012, h, RED, (0, 0, .0))
    lathe("sk", smooth_prof([(.045, .11), (.036, .18), (.065, .26), (.09, .34), (.08, .43), (.035, .49), (1e-4, .50)], 3), h, [RED], n=32)
    a.press = lambda x: setattr(h, "location", (0, 0, lerp(1.50, 1.085, x)))
    return a


def apigw(at, tilt=TILT):
    """API Gateway: a ring with three arms, and a counter sign on top. .spin turns around y. .patch is the brass plate of the one patch."""
    a = Actor("gateway", at, (0, 0, 1.15), (0, 0, 1.15), "API Gateway", .17, tilt=tilt, plate_at=(0, -.05, 2.06) if tilt else (0, -.62, 0)); e = a.e
    lamp = mat("gatelamp", (0, 0, 0), emit=(1, .25, .03), es=4); a.lamp, a.lampc = mats.dial(lamp), mats.dial(lamp, "Emission Color")
    ring("a1", .56, .06, e, GOLD, (0, 0, 1.15), (math.pi / 2, 0, 0)); ring("a2", .485, .016, e, lamp, (0, 0, 1.15), (math.pi / 2, 0, 0))
    for x in (-.2, .2): lathe("ar", [(.018, 0), (.018, .44)], e, [GOLD], (x, 0, 1.68), 12)
    g = a.spin = empty("ag", e); g.location = (0, 0, 1.15)
    for i in range(3):
        q = empty("aq", g); q.rotation_euler = (0, (i + .5) * math.tau / 3, 0)
        box("as", .09, .09, .42, q, ORANGE, (0, 0, 0), .025); box("ac", .10, .10, .09, q, CREAM, (0, 0, .20), .02); ball("ae", .06, q, GOLD, (0, 0, .42))
    ball("ab", .13, g, GOLD)
    b = a.bolt = empty("bolt", e); b.location = (0, -.09, 1.66); box("bb", .07, .07, .34, b, STEEL, (0, 0, -.02), .015); box("bk", .16, .10, .07, b, RED, (0, 0, .26), .02)
    if tilt: lathe("ap", [(.30, 0), (.28, .05), (.08, .12), (.055, .58)], e, [GOLD], n=32)
    p = a.patch = empty("patch", e); p.location = (0, -.10, .30); p.rotation_euler = (-.12, 0, .05)
    box("pb", .50, .03, .20, p, mats.BRASS, (0, 0, 0), .012); text("patched", .125, p, INK, (0, -.018, .10), depth=.004)
    for x in (-.215, .215):
        for z in (.035, .165): ball("pr", .013, p, GOLD, (x, -.016, z))
    def gate(turn=0.0, lock=0.0):
        g.rotation_euler = (0, turn * math.tau / 3, 0); b.location = (0, -.09, lerp(1.66, 1.34, lock))
        a.lampc.default_value = (1, lerp(.25, .02, lock), lerp(.03, .01, lock), 1); a.lamp.default_value = lerp(4, 9, lock)
    a.gate = gate
    return a


def iot(at, tilt=TILT):
    """IoT Core. .spin turns around z."""
    a = Actor("iot", at, (0, 0, 1.2), (0, 0, 1.2), "IoT Core", .17, tilt=tilt); e = a.e
    g = a.spin = empty("ig", e); g.location = (0, 0, 1.2); ball("ib", .2, g, GLOWO)
    for i in range(5): ring("ir", .5, .016, g, GOLD, rot=(i * math.pi / 5, .5, 0))
    if tilt: lathe("ip", [(.24, 0), (.22, .05), (.07, .12), (.05, .62)], e, [GOLD], n=32)
    return a


def lam(at, tilt=TILT):
    """The sign of Lambda: it hangs on two wires from above."""
    a = Actor("lam", at)
    text("\u03bb", .8, a.e, mats.LABEL, font=D.fonts.load("/System/Library/Fonts/Supplemental/Georgia Bold.ttf"), depth=.06)
    ring("lr", .43, .025, a.e, ORANGE, (0, .03, 0), (math.pi / 2, 0, 0))
    for x in (-.30, .30): box("lw", .008, .008, 5, a.e, GOLD, (x, .03, .30), 0)
    return a


# ---------------------------------------------------------------- the painted fronts
FLATS = {               # where the building stood, where its front stands at rest, and the old address on it
    "gotrue": ((-3.1, 1.3), (-3.1, 1.3), "/auth/v1"), "postgrest": ((2.0, .6), (2.0, .6), "/rest/v1"),
    "postgres": ((3.5, 2.0), (4.85, 2.5), None), "realtime": ((2.7, -1.2), (4.3, -.15), "/realtime/v1")}
HIGH, THIN = .6, .05
PLY = mat("ply", mats.hexc("#c99a5b"), 0, .8)
_paint = {}


def paint(m):
    """A lacquer or metal material as flat scene paint: no shine, no light of its own."""
    if m.name in _paint: return _paint[m.name]
    c = _paint[m.name] = m.copy(); nt = c.node_tree; b = nt.nodes["Principled BSDF"]; i = b.inputs
    for s in ("Metallic", "Normal"):
        for l in list(i[s].links): nt.links.remove(l)
    # A lamp is a dark material with a colour of light. Its strength is no guide: a scene may have put the lamp out.
    glow, metal = tuple(i["Emission Color"].default_value)[:3] != (1, 1, 1) and sum(tuple(i["Base Color"].default_value)[:3]) < .1, i["Metallic"].default_value
    i["Metallic"].default_value = 0; i["Coat Weight"].default_value = 0; i["Roughness"].default_value = .92; i["Specular IOR Level"].default_value = .15; i["Emission Strength"].default_value = 0
    if glow: i["Base Color"].default_value = (1, .70, .22, 1)
    elif metal > .5: i["Base Color"].default_value = (.72, .40, .07, 1)
    return c


def below(o):
    """The meshes under o, each with its matrix in the frame of o. What rests hidden stays out."""
    out, todo = [], [(c, c.matrix_basis.copy()) for c in o.children]
    while todo:
        c, m = todo.pop()
        if c.name in state.HIDDEN: continue
        if c.type == "MESH": out.append((c, m))
        todo += [(x, m @ x.matrix_basis) for x in c.children]
    return out


def press_flat(name, parts, scale, shift, material=None):
    """One mesh from many: the parts pressed to the thickness of a board. With a material: one colour, for the raw wood behind the paint."""
    V, F, UV, MI, ms, n = [], [], [], [], [], 0; S = Matrix.Diagonal((*scale, 1))
    # The order does not depend on the numbers that Blender adds to names, so every scene makes the same mesh.
    for o, m in sorted(parts, key=lambda p: (p[0].name.split(".")[0], [round(x, 4) for c in p[1] for x in c])):
        me = o.data; a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", a); t = np.array(S @ m)
        V.append(a.reshape(-1, 3) @ t[:3, :3].T + t[:3, 3] + np.array(shift)); F += [[n + v for v in p.vertices] for p in me.polygons]; n += len(me.vertices)
        uv = me.uv_layers.active; u = np.zeros(len(me.loops) * 2, np.float32)
        if uv: uv.data.foreach_get("uv", u)
        UV.append(u); slot = []
        for s in o.material_slots:
            x = material or paint(s.material)
            if x not in ms: ms.append(x)
            slot.append(ms.index(x))
        MI += [slot[p.material_index] if slot else 0 for p in me.polygons]
    me = D.meshes.new(name); me.from_pydata(np.concatenate(V).tolist(), [], F); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate(UV))
    for x in ms: me.materials.append(x)
    me.polygons.foreach_set("material_index", MI); me.update(); return me


def boards(at):
    """The fronts of the four town services as painted boards, 60% high, with a brace behind. flat(name, ...) sets one of them."""
    a = Actor("boards", at, (-3.1, 1.2, .6), (-3.1, 1.2, .6), lsize=.15, plate_at=(-3.1, .42, 0), tilt=TILT); a.flats, a.tracks = {}, {}
    for name, (home, rest, address) in FLATS.items():
        had = name in town.MADE; b = town.get(name); parts = below(b.e); f = a.flats[name] = empty("flat_" + name, a.e); f.location = (*rest, 0)
        w = 2 * max(abs((m @ Vector(c)).x) for o, m in parts for c in o.bound_box)
        obj(f.name + "_p", press_flat(f.name, parts, (1, THIN, HIGH), (0, 0, .05)), f); obj(f.name + "_w", press_flat(f.name, parts, (1.07, THIN * .6, HIGH * 1.02), (0, .045, .05), PLY), f)
        box("foot", w * 1.05, .16, .05, f, PLY, (0, .04, 0), .008)
        for x in (-w * .28, w * .28):
            s = box("strut", .05, .03, .95, f, PLY, (x, .50, .04), .006); s.rotation_euler = (.50, 0, 0); box("heel", .07, .50, .04, f, PLY, (x, .28, 0), .006)
        if address: box("ad", .105 * len(address) + .10, .03, .27, f, CREAM, (0, -.10, .03), .01); text(address, .205, f, INK, (0, -.117, .165), depth=.003)
        d = Vector(rest) - Vector(home)
        if d.length > .01:
            k = a.tracks[name] = empty("track", a.e); k.location = (*home, 0); k.rotation_euler = (0, 0, math.atan2(d.y, d.x))
            for y in (-.05, .05): box("tr", d.length + .3, .016, .012, k, GOLD, (d.length / 2, y, 0), .003)
        if not had:         # S13 and S14 do not need the town itself
            for o in [c for c in _tree(b.e)]: state.HIDDEN.discard(o.name); D.objects.remove(o)
            for x in (town.MADE, state.ACTORS, state.NAMED): x.pop(name, None)
    def flat(name, slide=1.0, up=1.0, sway=0.0, show=True, track=1.0):
        """slide 0 is the old place of the building, 1 the place at rest. up 1 stands, 0 lies on its back. sway leans it, in radians."""
        home, rest, _ = FLATS[name]; f = a.flats[name]; p = Vector(home).lerp(Vector(rest), slide)
        f.location = (p.x, p.y, 0); f.rotation_euler = (-(1 - up) * math.pi / 2 + sway, 0, 0); state.vis(f, show)
        if name in a.tracks: a.tracks[name].scale = (max(track, 1e-3), 1, 1); state.vis(a.tracks[name], track > .01)
    a.flat = flat
    return a


def _tree(o):
    for c in list(o.children): yield from _tree(c)
    yield o


# ---------------------------------------------------------------- the program that is not there
WIRE = mat("wirefig", (.9, .5, .12), .6, .3, emit=(1, .45, .09), es=1.3)


def outline(key):
    def make(at):
        """The doll as a drawing in gold wire: three hoops, the face, and one line around it that turns to the camera. .lit is its light. Its plate hangs under the sign."""
        a = Actor(key, at, (0, -.2, 1.25), (0, 0, 1.2), lsize=.17, plate_at=(1.12, .15, 1.58)); e = a.e; a.lit = mats.dial(WIRE)
        for r, z in ((.62, .02), (.83, 1.0), (.59, 1.52)): ring("oh", r, .009, e, WIRE, (0, 0, z), n=72)
        ring("of", .40, .009, e, WIRE, (0, -.53, 1.86), (math.pi / 2 - .12, 0, 0), 48)
        p = smooth_prof(PROF[1:]) + smooth_prof(TOPP)[1:]; p = p + [(-r, z) for r, z in reversed(p)]
        c = D.curves.new("ow", "CURVE"); c.dimensions = "3D"; c.bevel_depth = .013; c.bevel_resolution = 2; s = c.splines.new("POLY"); s.points.add(len(p) - 1)
        for q, (r, z) in zip(s.points, p): q.co = (r, 0, z, 1)
        c.materials.append(WIRE); w = link(D.objects.new("ow", c), e); a.look = lambda yaw: setattr(w, "rotation_euler", (0, 0, yaw))
        return a
    return make


def fillable(ms):
    """Cuts these materials at a height of the doll (0 to 2.4, in its own frame), with a bright line at the cut. Returns the dials."""
    out = []
    for m in ms:
        nt = m.node_tree; nd, ln = nt.nodes, nt.links; b = nd["Principled BSDF"]
        v = nd.new("ShaderNodeValue"); v.name = "FILL"; v.outputs[0].default_value = 3; tc = nd.new("ShaderNodeTexCoord"); sp = nd.new("ShaderNodeSeparateXYZ"); ln.new(tc.outputs["Object"], sp.inputs[0])
        d = nd.new("ShaderNodeMath"); d.operation = "SUBTRACT"; ln.new(v.outputs[0], d.inputs[0]); ln.new(sp.outputs[2], d.inputs[1])
        k = nd.new("ShaderNodeMath"); k.operation = "GREATER_THAN"; k.inputs[1].default_value = 0; ln.new(d.outputs[0], k.inputs[0]); ln.new(k.outputs[0], b.inputs["Alpha"])
        e = nd.new("ShaderNodeMapRange"); e.inputs[1].default_value = 0; e.inputs[2].default_value = .10; e.inputs[3].default_value = 7; e.inputs[4].default_value = 0; ln.new(d.outputs[0], e.inputs[0])
        b.inputs["Emission Color"].default_value = (1, .42, .06, 1); ln.new(e.outputs[0], b.inputs["Emission Strength"]); out.append(v.outputs[0])
    return out


FILL, EMPTY = .45, .55          # seconds that the doll takes to fill before a call starts, and to empty after it ends


def state_at(t, calls):
    """(how full 0 to 1, lift of the top half, squash) for a list of calls (start, end). The doll is whole from start to end."""
    for a, b in calls:
        if a - FILL <= t < b + EMPTY:
            x = min(seg(t, a - FILL, a - .08), 1 - sm(seg(t, b, b + EMPTY))); up = .42 * (1 - inc(seg(t, a - .2, a))) if t < a else 0.0
            return x, up, 1 - .10 * math.exp(-(t - a) * 8) * math.cos((t - a) * 19) if t > a else 1.0
    return 0.0, 0.0, 1.0


class Program:
    """The doll of the scene as a thing that exists only during a call."""
    def __init__(self, doll):
        wood = WOOD.copy(); self.doll = doll
        for o in doll.parts: o.data.materials[1] = wood
        self.level = fillable([doll.parts[0].data.materials[0], wood])

    def fill(self, x):
        for v in self.level: v.default_value = lerp(.17, 2.5, x) if x < 1 else 3

    def at(self, t, calls):
        """The options of kit.stage() at time t: kit.stage(t, **program.at(t, calls))."""
        x, up, sq = state_at(t, calls); self.fill(x); out = dict(show=x > 0, sq=sq)
        if up: out["top"] = Vector((0, 0, up))
        return out


class Copy(Actor):
    """One more copy of the program, at its own place in the rig. at(t, calls) sets it."""
    def __init__(self, key, doll, loc):
        super().__init__(key, loc, (0, -.2, 1.25), (0, 0, 1.2), lsize=.115, plate_at=(0, -1.18, 0), tilt=.3)
        ms = [doll.parts[0].data.materials[0].copy(), WOOD.copy()]; self.parts = []
        for o in doll.parts:
            me = o.data.copy(); me.materials.clear(); [me.materials.append(m) for m in ms]; self.parts.append(obj(key, me, self.e))
        # A doll that is fillable already gives its nodes to the copy of its material.
        have = [m.node_tree.nodes.get("FILL") for m in ms]
        self.level = [(n.outputs[0] if n else fillable([m])[0]) for n, m in zip(have, ms)]

    fill = Program.fill

    def at(self, t, calls):
        x, up, sq = state_at(t, calls); self.fill(x); self.put(s=(1 / math.sqrt(sq), 1 / math.sqrt(sq), sq), show=x > 0); self.parts[1].location = (0, 0, up)
        return x


MADE = {}
MAKERS = dict(url=furl, dynamodb=dyn, gateway=apigw, iot=iot, lam=lam, wheel=wheel, stamp=stamp, boards=boards, outline=outline("outline"), outline2=outline("outline2"))
def get(name):
    """The object with this name, made once."""
    name = state.canon(name)
    if name not in MADE: MADE[name] = MAKERS[name](C[name])
    return MADE[name]
