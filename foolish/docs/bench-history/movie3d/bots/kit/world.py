"""The floor, the sky, the dust, the lights and the air of each era, lifted from the short cut."""
import math

import bpy
import numpy as np
from mathutils import Vector

from . import boot, state
from .ease import seg, sm
from .mats import hexc, mat, painted
from .mesh import empty, lathe_mesh, link, obj
from .rng import rng

D = bpy.data
scene = boot.scene
Q = 0.88                                # the scale of doll k+1 against doll k
DELTA = math.log(1 / Q) * 11 / 2        # the turn of one build; this slope follows a vine of the log-polar floor

AIR = []
ERA = [((.034, .0075, .0035), (1, .50, .22)), ((.0022, .0150, .0125), (.30, 1, .62)), ((.036, .0040, .0060), (1, .30, .12)), ((.0032, .0085, .034), (.30, .55, 1)), ((.0150, .0050, .026), (1, .55, .30))]
def era_of(k): return 0 if k == 0 else 1 if k < 8 else 2 if k < 10 else 3


# The airs of the city bots film (STORYBOARD_BOTS 4.6): world colour, key (azimuth, elevation, colour, strength), rim (colour, strength),
# and the radius of a gold floor pool (0: none). Strengths are against the long cut's S02 (1.0).
AIRS = {
    "amber":        dict(world="#3A2412", key=(-35, 52, "#FFD9A8", 1.0), rim=("#FFB060", .5), pool=0.0),
    "red-gold":     dict(world="#2A0C0A", key=(-30, 48, "#FFC890", 1.0), rim=("#FF5A30", .6), pool=3.0),
    "grey-blue":    dict(world="#161C26", key=(-40, 55, "#DDE6F2", .85), rim=("#8FA6C8", .4), pool=0.0),
    "town green":   dict(world="#0E2418", key=(-35, 50, "#E8F0D8", .95), rim=("#58C890", .5), pool=0.0),
    "machine blue": dict(world="#0C1830", key=(-30, 50, "#E6EEFF", 1.0), rim=("#4A8CFF", .6), pool=0.0),
    "violet":       dict(world="#1E1030", key=(-35, 46, "#FFE0C8", 1.0), rim=("#B070FF", .6), pool=0.0),
}


def _era(a):
    """(air colour, rim colour) of an era number of the long cut or an air name of AIRS."""
    if isinstance(a, str):
        x = AIRS[a]; c = np.array(hexc(x["rim"][0])); return np.array(hexc(x["world"])), c / max(c.max(), 1e-6)
    return np.array(ERA[a][0]), np.array(ERA[a][1])


def era(a, b=None, x=0.0):
    """The air and the rim light of era a, blended to era b by x. a and b are era numbers or names of AIRS."""
    p, q = np.concatenate(_era(a)), np.concatenate(_era(a if b is None else b))
    c = p + (q - p) * x
    return c[:3], c[3:]


def flicker(t):
    """The key light of a scene that looks unsure (B16): 6% at 3 Hz, a pure function of t."""
    return .94 + .06 * math.sin(math.tau * 3 * t)


def air_kw(name, t=0.0, level=1.0, unsure=False):
    """The keywords of kit.stage for an air of AIRS: kit.stage(t, **world.air_kw("amber", t)).
    level dims the key and the rim (B12a: red-gold at 0.6); unsure adds the flicker of the key."""
    x = AIRS[name]; az, el, kc, ks = x["key"]; rc, rs = x["rim"]
    k = ks * level * (flicker(t) if unsure else 1.0)
    return dict(air=name, light=dict(key=k, rim=rs * level, keyc=hexc(kc), keyae=(az, el), color=hexc(rc)))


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
    mx = nd.new("ShaderNodeMix"); mx.data_type = "RGBA"; ln.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); ln.new(stu.outputs[0], mx.inputs[6])
    air = nd.new("ShaderNodeRGB"); AIR.append(air.outputs[0]); up = nd.new("ShaderNodeMapRange"); up.interpolation_type = "SMOOTHSTEP"; up.inputs[1].default_value = -.02; up.inputs[2].default_value = .55; up.inputs[3].default_value = 1; up.inputs[4].default_value = .12
    sc = nd.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; ln.new(sp.outputs[2], up.inputs[0]); ln.new(air.outputs[0], sc.inputs[0]); ln.new(up.outputs[0], sc.inputs["Scale"]); ln.new(sc.outputs[0], mx.inputs[7])
    ln.new(mx.outputs[2], bg.inputs[0])


def dust():
    """Gold dust with a log-radial spread, so its density looks the same at every scale."""
    r_ = rng("dust")
    V, F = [], []
    for i in range(620):
        r, a = math.exp(r_.uniform(math.log(.25), math.log(16))), r_.uniform(0, math.tau)
        c = Vector((r * math.cos(a), r * math.sin(a), r * r_.uniform(.02, .8))); s = r * r_.uniform(.0008, .0024); b = len(V)
        V += [c + Vector(p) * s for p in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        F += [(b + x, b + y, b + z) for x, y, z in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
    me = D.meshes.new("dust"); me.from_pydata(V, [], F)
    return obj("dust", me, None, [mat("dust", (0, 0, 0), emit=(1, .5, .16), es=10)])

world()
RIG = empty("rig")                      # the frame of the current build: it turns and shrinks by one step a build
FLOOR, FAR = floor()
DUST = dust()
state.GHOSTLY.add(DUST.name)
DUST_V0 = np.empty(len(DUST.data.vertices) * 3, np.float32); DUST.data.vertices.foreach_get("co", DUST_V0); DUST_V0 = DUST_V0.reshape(-1, 6, 3)
NEAR = 1.5                              # no mote is nearer to the camera than this, in rig units


def dust_clear(pos, foc):
    """Shrinks each mote that is near the camera: to a point nearer than lim (NEAR or half the focus distance), partly up to 1.5 lim. A near mote shows as a large blurred orb.
    It sets all vertices from the state after build, so a frame depends only on its own camera. The draws of dust() stay the same."""
    mw = np.array(DUST.matrix_world, np.float32); c = DUST_V0.mean(axis=1); w = c @ mw[:3, :3].T + mw[:3, 3]
    lim = max(NEAR, .5 * foc); k = np.clip((np.linalg.norm(w - np.array(pos, np.float32), axis=1) - lim) / (.5 * lim), 0, 1)      # it shrinks over half of lim, so it does not pop
    v = c[:, None, :] + (DUST_V0 - c[:, None, :]) * k[:, None, None]; DUST.data.vertices.foreach_set("co", v.astype(np.float32).ravel()); DUST.data.update()

# ---------------------------------------------------------------- lights
LR = empty("lightrig")
def area(name, loc, size, energy, color, target=(0, 0, 1.1)):
    l = D.lights.new(name, "AREA"); l.shape = "DISK"; l.size = size; l.color = color; l.energy = energy
    l.specular_factor = {"rim": .55, "cool": .35}.get(name, 1); o = link(D.objects.new(name, l), LR); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return (l, energy)
LIGHTS = [area("key", (-4.2, -5.5, 6.2), 2.6, 620, (1, .83, .62)), area("rim", (4.8, 5.2, 4.6), 2.2, 760, (1, .50, .22)), area("cool", (-6.5, 3.0, 4.0), 2.5, 420, (.36, .52, 1)), area("fill", (4.5, -6, 2.0), 4.5, 110, (1, .72, .55))]

# The rim and the cool light stand low behind the stage. From 24 degrees up the lacquer floor would mirror them as two
# bright pools, so the floor does not receive them.
_c = D.collections.new("dry floor"); _c.objects.link(FLOOR); _c.collection_objects[0].light_linking.link_state = "EXCLUDE"
DRY = [D.objects["rim"], D.objects["cool"]]
for _o in DRY: _o.light_linking.receiver_collection = _c
# The floor gets one very wide light in the rim colour instead: a soft sheen without an edge.
LIGHTS.append(area("sheen", (3.0, 9.0, 7.0), 13.0, 150, (1, .5, .22), (0, 0, 0)))
_f = D.collections.new("floor only"); _f.objects.link(FLOOR); D.objects["sheen"].light_linking.receiver_collection = _f


KEY0 = (Vector(D.objects["key"].location), Vector((0, 0, 1.1)), tuple(LIGHTS[0][0].color))      # the key of the long cut: place, target, colour


def light(s, a, lk=None, lift=0.0, key=1.0, rim=1.0, cool=1.0, fill=1.0, sheen=1.0, color=None, keyc=None, keyae=None):
    """Sets the light rig: s and a are the scale and the turn of the stage. The last numbers dim one light each.
    color is the rim colour, keyc the key colour, keyae (azimuth, elevation) in degrees puts the key on its sphere around the stage."""
    lk = lk or s
    LR.scale = (lk,) * 3; LR.rotation_euler = (0, 0, a); LR.location = (0, 0, lift)
    for (l, e), g in zip(LIGHTS, (key, rim, cool, fill, sheen)): l.energy = e * lk * lk * 1.18 * g
    if color is not None: LIGHTS[1][0].color = color; LIGHTS[4][0].color = color
    LIGHTS[0][0].color = KEY0[2] if keyc is None else keyc
    k = D.objects["key"]; p0, tg = KEY0[0], KEY0[1]
    if keyae is None: k.location = p0
    else:
        r = (p0 - tg).length; az, el = map(math.radians, keyae)
        k.location = tg + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * r
    k.rotation_euler = (tg - k.location).to_track_quat("-Z", "Y").to_euler()


def air(c, gain=1.0):
    for x in AIR: x.default_value = (*(np.array(c) * gain), 1)
