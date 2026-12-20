"""The round room of S18 to S20: the server of today, and the way from the phone to it. Package P-J owns this file.

    R = kit.room("all")         in build(): makes the whole set and gives its things the names of story.OBJECTS
    R.plates(kit)               in build(), after it: the plates of the set, the same in the three scenes
    R.show(t)                   in pose(), after kit.stage(t, show=False, past=False, ...): everything at rest
    R.show(t, after=True, az=40)    the state at R19, the border from S19 to S20
    R.show(t, skip=("drum",))   the same without some things
    kit.obj("drum"), R.drum     one thing; both are the same Actor

Do not call kit.figure(), kit.seed() or kit.machine() in a scene of the room: the room has its own ones under the same names.

Units are rig units. The room is round, its middle is the origin, its floor is at Z. A place on the ring is an azimuth `a` in degrees:
0 is the front (-y, toward the camera of the map), 90 is the right, -90 is the left, where the door is.
The loop goes clockwise from above: door -90, mirror -150, shelf 150, kernel 90, tape 30, bench -30, and the same door again.
The stations at the back face the middle, those at the front face outward, so the map camera sees the face of each one."""
import math
from types import SimpleNamespace as NS

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import cards, mats, props, state
from .actor import Actor
from .ease import outb, seg
from .mats import BLUE, BRASS, CREAM, DKGREEN, FELT, GLOW, GLOWB, GOLD, INK, LABEL, LEATHER, RED, STEEL, WOOD, glass, hexc, mat, painted
from .mesh import ball, box, empty, lathe, lathe_mesh, link, obj, plate, ring, text
from .rng import rng
from .world import Q, RIG

D = bpy.data
Z = .30                                 # the floor of the room
LOOP, STATION, WALL, TOP = 2.2, 2.95, 3.60, 1.02       # radii of the ring, the stations and the wall; the height of the rim
BED = Z + .40                           # the bed of the carriage
LIFT = .16                              # the two front stations stand on a step, so that the wall does not hide them
A = dict(station1=-90, station2=-150, station3=150, station4=90, station5=30, station6=-30, station7=-90)      # azimuths
RIDE = dict(station1=-90, station2=-150, station3=-210, station4=-270, station5=-330, station6=-390, station7=-450)    # the same, without a jump: the carriage's angle
SOCKETS = {"A": -.43, "B": 0.0, "C": .43}       # local x of the three sockets in the door, at height SOCKZ
SOCKZ = Z + .66
BYTE = .054                             # from one byte block to the next
R18 = (90 - 14, 24, 3.2, (-2.55, -.10, Z + .70), 37)      # the rest key between S18 and S19: inside the room, at the door


def polar(a, r, z=Z):
    """The point at azimuth a, radius r."""
    q = math.radians(a); return Vector((math.sin(q) * r, -math.cos(q) * r, z))


def turn(a, out=False):
    """The z turn of a thing at azimuth a whose front (-y) looks to the middle, or outward."""
    return math.radians(a if out else a + 180)


def spot(a, r, p=(0, 0, 0), out=False):
    """A point p in the frame of a thing that stands on the floor at (a, r)."""
    return polar(a, r) + Matrix.Rotation(turn(a, out), 3, "Z") @ Vector(p)


def merge(root, name=None):
    """Makes one mesh of everything under an empty: few objects pose and draw faster. The parts go away. Returns the new object."""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    todo, parts = list(root.children), []
    while todo: x = todo.pop(); parts.append(x); todo += x.children
    inv = root.matrix_world.inverted(); V, L, S, N, MI, SM, UV, ms = [], [], [], [], [], [], [], []; nv = nl = 0
    for o in sorted((p for p in parts if p.type in ("MESH", "FONT", "CURVE")), key=lambda o: o.name):
        e = o.evaluated_get(dg); me = e.to_mesh(); n, k, f = len(me.vertices), len(me.loops), len(me.polygons)
        if not f: e.to_mesh_clear(); continue
        co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); m = np.array(inv @ o.matrix_world); V.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
        a = np.empty(k, np.int32); me.loops.foreach_get("vertex_index", a); L.append(a + nv)
        for attr, out, add in (("loop_start", S, nl), ("loop_total", N, 0)): a = np.empty(f, np.int32); me.polygons.foreach_get(attr, a); out.append(a + add)
        idx = []
        for s in o.material_slots:
            if s.material not in ms: ms.append(s.material)
            idx.append(ms.index(s.material))
        a = np.empty(f, np.int32); me.polygons.foreach_get("material_index", a); MI.append(np.array(idx or [0])[np.minimum(a, max(0, len(idx) - 1))])
        b = np.empty(f, bool); me.polygons.foreach_get("use_smooth", b); SM.append(b)
        u = np.zeros(k * 2, np.float32)
        if me.uv_layers: me.uv_layers[0].data.foreach_get("uv", u)
        UV.append(u); nv += n; nl += k; e.to_mesh_clear()
    me = D.meshes.new(name or root.name); V, L, S, N = map(np.concatenate, (V, L, S, N))
    me.vertices.add(nv); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.loops.add(nl); me.loops.foreach_set("vertex_index", L.astype(np.int32))
    me.polygons.add(len(S)); me.polygons.foreach_set("loop_start", S.astype(np.int32)); me.polygons.foreach_set("material_index", np.concatenate(MI).astype(np.int32)); me.polygons.foreach_set("use_smooth", np.concatenate(SM))
    me.update(calc_edges=True); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate(UV))
    for m in ms: me.materials.append(m)
    for o in parts:
        for s in (state.HIDDEN, state.GHOSTLY): s.discard(o.name)
        state.LABELS[:] = [x for x in state.LABELS if x[0] is not o]
        D.objects.remove(o)
    return obj(me.name, me, root)


class Thing(Actor):
    """An actor whose plate hangs on an arm of its own: .tag can turn, move, shrink or hide it without the thing."""
    def __init__(self, key, loc=(0, 0, 0), plate_at=(0, -.4, 0), plate_turn=0.0, **kw):
        super().__init__(key, loc, plate_at=(0, 0, 0), **kw); arm(self, plate_at, plate_turn)


def arm(a, at, turn_=0.0):
    """Gives any actor the arm of Thing. `at` is in the frame of the actor; the plate keeps its turn against the rig."""
    a.tag = empty(a.key + "_tag", a.e); a.tag.location = at; a.tag.rotation_euler = (0, 0, math.radians(turn_) - a.rot.z)
    def make_plate(t, s): a.plates.append((t, state.hidden(plate(a.tag, s, a.lsize, (0, 0, 0), a.tilt, f"{a.key}_{len(a.plates)}"))))
    a.make_plate = make_plate; a.tag_size = lambda x: state.grow(a.tag, x)
    return a


# ------------------------------------------------------------ the room itself
def arc_mesh(name, prof, a0, a1, n, mats_, mi, uof=None, parent=None):
    """A lathe from azimuth a0 to a1 in degrees. uof(a) gives the u of the texture; v is the height from 0 to the rim."""
    V, F, UV, MI = [], [], [], []; L = len(prof)
    for i in range(n + 1):
        q = math.radians(a0 + (a1 - a0) * i / n); V += [(r * math.sin(q), -r * math.cos(q), z) for r, z in prof]
    for i in range(n):
        u0, u1 = [(uof(a0 + (a1 - a0) * (i + e) / n) if uof else 0) for e in (.001, .999)]
        for j in range(L - 1):
            F.append((i * L + j, (i + 1) * L + j, (i + 1) * L + j + 1, i * L + j + 1)); v = [prof[j][1] / TOP * .425, prof[j + 1][1] / TOP * .425]
            UV += [(u0, v[0]), (u1, v[0]), (u1, v[1]), (u0, v[1])]; MI.append(mi[j])
    for i in (0, n): F.append(tuple(range(i * L, (i + 1) * L))[::1 if i else -1]); UV += [(0, 0)] * L; MI.append(1)
    me = D.meshes.new(name); me.from_pydata(V, [], F); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).ravel())
    me.polygons.foreach_set("material_index", MI); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.update()
    o = obj(name, me, parent, mats_); o.modifiers.new("es", "EDGE_SPLIT").split_angle = math.radians(38); return o


def dry(o):
    """The rim and the cool light make bright pools in a dark floor, so they do not light this object (world.py does the same for the big floor)."""
    c = D.collections["dry floor"]; c.objects.link(o)
    for x in c.collection_objects: x.light_linking.link_state = "EXCLUDE"
    return o


GAP = 12.6                              # half the width of the door in the wall, in degrees
def shell():
    """The lower half of the M13 doll, 7 units wide: painted outside, wood inside, with a lacquer floor."""
    a = Thing("room"); g = a.e; body = empty("body", g)
    skin, _, _ = painted("doll13 wall", "doll13.png", "doll13_m.png")
    # Around the wall the painting runs five times. The medal M13 is in the front part only; a gold rib covers each joint of the vine.
    plank = mat("plank", hexc("#8f5526"), 0, .55); W = 360 / 5.0; cuts = [W / 2 + i * .8 * W for i in range(6)]
    def u(x):
        x = (x + 180) % 360 - 180
        if abs(x) < W / 2: return .5 + x / W
        x = x % 360 - W / 2; return .60 + (x / W) % .8
    out = [(3.34, 0), (3.42, .04), (3.56, .16), (3.70, .34), (3.78, .55), (3.80, .75), (3.79, .90), (3.77, TOP)]; ins = [(WALL, TOP), (WALL, Z + .02)]
    arc_mesh("wall", out + ins, -90 + GAP, 270 - GAP, 180, [skin, plank, GOLD], [0] * (len(out) - 1) + [2, 1], u, body)
    rim = [(WALL - .03, TOP - .02), (WALL - .03, TOP + .035), (3.80, TOP + .035), (3.80, TOP - .02)]; arc_mesh("rim", rim, -90 + GAP, 270 - GAP, 180, [GOLD, WOOD], [0] * 3, None, body)
    rail = [(WALL - .001, Z + .50), (WALL - .035, Z + .505), (WALL - .035, Z + .545), (WALL - .001, Z + .55)]; arc_mesh("rail", rail, -90 + GAP, 270 - GAP, 180, [GOLD, WOOD], [0] * 3, None, body)
    foot = [(WALL - .001, Z), (WALL - .05, Z), (WALL - .05, Z + .09), (WALL - .001, Z + .10)]; arc_mesh("foot", foot, -90 + GAP, 270 - GAP, 180, [INK, WOOD], [0] * 3, None, body)
    seam = mat("seam", hexc("#4a2710"), 0, .6)
    for i in range(48):                 # the joints between the planks
        q = i * 7.5 + 3.75
        if abs((q + 90 + 180) % 360 - 180) > GAP + 1: b = box("pl", .014, .012, TOP - Z - .10, body, seam, polar(q, WALL - .004, Z + .09), 0); b.rotation_euler = (0, 0, turn(q))
    for q in cuts:
        for k, (r, z) in enumerate(out[1:-1]):
            z1 = out[k + 2][1]; b = box("rb", .07, .05, z1 - z + .02, body, GOLD, polar(q, (r + out[k + 2][0]) / 2, z), .01); b.rotation_euler = (0, 0, math.radians(q))
    dry(lathe("rf", [(1e-4, Z), (WALL + .01, Z), (WALL + .01, 0)], g, [mat("room floor", (.010, .022, .068), 0, .5)], n=128))
    for k in ("station5", "station6"):  # the step under the two front stations
        for nm, w, d, h, z, m in (("stp", 2.1, .86, LIFT, Z, mat("step", (.012, .010, .014), 0, .6)), ("stq", 2.12, .88, .02, Z + LIFT - .03, GOLD)): b = box(nm, w, d, h, body, m, polar(A[k], STATION + .10, z), .01); b.rotation_euler = (0, 0, turn(A[k], True))
    for r, w in ((WALL - .16, .012), (STATION + .42, .006), (1.36, .012), (1.42, .005)): ring("fr", r, w, body, GOLD, (0, 0, Z + .002), n=128)
    for k in "station1 station2 station3 station4 station5 station6".split():       # an inlay from each station to the ring
        b = box("in", .03, STATION - LOOP - .12, .006, body, GOLD, polar(A[k], (STATION + LOOP) / 2), 0); b.rotation_euler = (0, 0, turn(A[k]))
        ring("is", .085, .010, body, GOLD, polar(A[k], LOOP, Z + .002))
    merge(body, "room_body")
    # The lamp: warm, over the middle, without a shadow.
    l = D.lights.new("room lamp", "POINT"); l.color = (1, .66, .34); l.energy = 190 * Q ** 26; l.shadow_soft_size = .5 * Q ** 13; l.use_shadow = False
    a.lamp = link(D.objects.new("room lamp", l), g); a.lamp.location = (0, 0, 2.5); a.lamp_rest = l.energy
    return a


def post(key, at, high, label):
    """A CPU: a gold post with a square cap."""
    a = Thing(key, at, centre=(0, 0, high * .6), lsize=.12, plate_at=(0, -.13, high * .62), tilt=.3); g = empty(key + "_b", a.e)
    lathe("pb", [(1e-4, 0), (.17, 0), (.17, .03), (.12, .06), (.065, .10), (.05, .16), (.05, high - .16), (.10, high - .12), (.12, high - .06), (1e-4, high - .06)], g, [GOLD], n=32)
    box("pc", .24, .24, .055, g, INK, (0, 0, high - .06), .012); box("pd", .15, .15, .03, g, BRASS, (0, 0, high - .005), .006)
    for i in range(5):                  # the pins of a processor, on its four sides
        for d in range(4): q = d * math.pi / 2; p = Matrix.Rotation(q, 3, "Z") @ Vector((-.088 + i * .044, -.13, high - .045)); box("pp", .014, .03 if d % 2 == 0 else .014, .02, g, GOLD, p, 0).rotation_euler = (0, 0, q)
    merge(g); return a


def loop():
    """The event loop. .ring_ holds the steel; the carriages are R.carriage[0..2]."""
    a = Thing("loop", (0, 0, 0), centre=(0, 0, BED), lsize=.12, plate_at=polar(-58, LOOP + .10, BED + .02), tilt=.45); g = empty("loop_b", a.e)
    ring("lo", LOOP, .045, g, STEEL, (0, 0, BED - .10), n=160)
    for r in (LOOP - .11, LOOP + .11): ring("lr", r, .018, g, GOLD, (0, 0, BED - .075), n=160)
    for i in range(36): b = box("ls", .26, .035, .02, g, WOOD, polar(i * 10, LOOP, BED - .10), .004); b.rotation_euler = (0, 0, math.radians(i * 10 + 90))
    for i in range(12):
        if i: lathe("ll", [(.05, Z), (.05, Z + .02), (.018, Z + .05), (.014, BED - .12)], g, [GOLD], polar(i * 30, LOOP, 0), 14)
    merge(g); a.glow = ring("lg", LOOP, .012, a.e, mat("loop glow", (0, 0, 0), emit=(.12, .42, 1), es=3.2), (0, 0, BED - .052), n=160); state.name("ring", empty("ring at", a.e)); state.NAMED["ring"].location = (0, 0, BED)
    return a


class Carriage(Actor):
    """A gold carriage on the ring. at(a) puts it at azimuth a; .e is its frame, with -y to the middle (or outward: at(a, out=1)) and z 0 on the bed."""
    def __init__(self, i):
        super().__init__("carriage" if not i else f"carriage {i + 1}", polar(-90, LOOP, BED), centre=(0, 0, .1)); self.deck = empty("deck", self.e); g = empty("deck_b", self.deck)
        box("cb", 1.36, .50, .035, g, mat("deck", (.010, .009, .012), 0, .5), (0, 0, -.035), .015); box("cg", 1.40, .54, .024, g, GOLD, (0, 0, -.044), .012); box("cf", 1.22, .105, .004, g, FELT, (.02, -.15, 0), 0)
        ring("ct", .16, .02, g, STEEL, (0, 0, -.055)); merge(g)
        self.wheels = []
        for x in (-.42, .42):
            for y in (-.11, .11): w = lathe("cw", [(1e-4, -.015), (.05, -.015), (.05, .015), (1e-4, .015)], self.e, [GOLD], (x, y, -.07), 20); w.rotation_euler = (math.pi / 2, 0, 0); self.wheels.append(w)

    def at(self, a, out=0.0, lift=0.0):
        """out turns the deck from the middle (0) to the outside (1)."""
        self.put(polar(a, LOOP, BED + lift), (0, 0, turn(a))); self.deck.rotation_euler = (0, 0, math.pi * out)
        for w in self.wheels: w.rotation_euler = (math.pi / 2, 0, -math.radians(a) * LOOP / .05)
        return self


# ------------------------------------------------------------ the stations
def sign(key, a, r, p, out=False, size=.105):
    """A station: an empty place with its name plate. Its things are children of .e, in the frame of the station."""
    s = Thing(key, polar(a, r, Z + (LIFT if out else 0)), rot=(0, 0, turn(a, out)), centre=(0, 0, .55), lsize=size, plate_at=p, tilt=.30); s.tag.rotation_euler = (0, 0, 0); return s


def socket_board():
    """The door: one port, and the sockets of three players in it. .tags holds the tag of each player, .sockets the glow of each socket."""
    d = Thing("door", polar(-90, WALL + .10), rot=(0, 0, turn(-90)), centre=(0, 0, .65), lsize=.165, plate_at=(-1.55, .72, -.28), tilt=.5); e = d.e; g = empty("door_b", e)
    for x in (-.80, .80):
        lathe("dt", [(.15, -.30), (.15, -.22), (.115, -.18), (.11, .98), (.15, 1.02), (.15, 1.07), (1e-4, 1.07)], g, [BLUE], (x, 0, 0), 32)
        for z in (-.15, .45, .95): ring("dr", .118, .014, g, GOLD, (x, 0, z))
        ball("db", .10, g, GOLD, (x, 0, 1.15))
    box("dl", 1.62, .16, .16, g, BLUE, (0, 0, .98), .03); box("dg", 1.66, .18, .03, g, GOLD, (0, 0, 1.14), .01); box("dh", 1.66, .18, .02, g, GOLD, (0, 0, .97), .008)
    box("dp", 1.44, .07, 1.28, g, INK, (0, 0, -.30), .01); box("ds", 1.5, .5, .05, g, GOLD, (0, .1, -.03), .015)
    z = SOCKZ - Z
    for x in SOCKETS.values():
        for y, s in ((-.045, 1), (.045, -1)):
            for r, w, m in ((.125, .022, GOLD), (.095, .012, BRASS)): ring("so", r, w, g, m, (x, y, z), (math.pi / 2, 0, 0), 40)
            lathe("sk", [(1e-4, 0), (.095, 0)], g, [mat("hole", (.001, .001, .001), 0, .9)], (x, y - s * .0, z), 32).rotation_euler = (math.pi / 2 * s, 0, 0)
    merge(g); d.sockets, d.tags = {}, {}
    for k, x in SOCKETS.items():
        d.sockets[k] = state.hidden(ring("sg", .108, .010, e, GLOW, (x, -.052, z), (math.pi / 2, 0, 0), 40))
        t = Actor("socket_tag" if k == "A" else "socket_tag " + k, (x, -.075, z + .19), parent=e, lsize=.075, plate_at=(0, 0, 0), tilt=0); d.tags[k] = t
        for dx in (-.10, .10): lathe("ch", [(.004, .09), (.004, .125)], t.e, [GOLD], (dx, 0, 0), 8)
        if k != "A": t.label = "Player " + k
    return d


def mirror(st):
    """CHECK. .tag_ is the picture of the door's tag in the glass; .shine is the dial of the light on it; .clock the hand of the token's time."""
    g = empty("mi_b", st.e); z = .72
    lathe("mf", [(1e-4, 0), (.24, 0), (.24, .03), (.10, .07), (.035, .13), (.03, .24)], g, [GOLD], n=32)
    o = ring("mr", .42, .045, g, GOLD, (0, 0, z), (math.pi / 2, 0, 0), 72); o.scale = (1.15, 1, 1)
    for i in range(16): q = i / 16 * math.tau; ball("mb", .030, g, RED if i % 2 else GOLD, (math.sin(q) * .42 * 1.15, -.03, z + math.cos(q) * .42))
    merge(g); m = mat("mirror", (.02, .05, .12), 0, .42, emit=(.10, .24, .55), es=.35); s = lathe("mg", [(1e-4, 0), (.41, 0)], st.e, [m], (0, -.005, z), 72); s.rotation_euler = (math.pi / 2, 0, 0); s.scale = (1.15, 1, 1)
    st.shine = mats.dial(m); p = st.image = state.hidden(empty("image", st.e)); p.location = (-.02, -.035, z - .03)
    ring("io", .125, .020, p, GOLD, (0, 0, -.12), (math.pi / 2, 0, 0), 40); lathe("ih", [(1e-4, 0), (.11, 0)], p, [INK], (0, 0, -.12), 32).rotation_euler = (math.pi / 2, 0, 0)
    st.name_tag = empty("image tag", p); st.name_tag.location = (0, -.012, .07)
    w = empty("wax", p); w.location = (.27, -.02, .02); w.rotation_euler = (math.pi / 2, 0, 0); st.wax = w
    lathe("wx", [(1e-4, .03), (.07, .03), (.085, .02), (.09, 0), (1e-4, 0)], w, [RED], n=28); text("\u2713", .13, w, GOLD, (0, 0, .034), (0, 0, 0), font=D.fonts.load("/System/Library/Fonts/Apple Symbols.ttf"), depth=.005)
    c = empty("clock at", st.e); c.location = (0, -.02, z + .50); c.scale = (.5,) * 3; st.clock = props.clock(c, .20, (0, 0, 0), INK)
    return st


FACES = ("AH", "9S", "KD", "7C", "QH", "8D", "TS", "6H", "JC", "AD", "9C", "KS", "7H", "QC", "8S")
def table_parts(g, i, own=True, top=WOOD, felt=FELT, edge=BRASS, hands=True):
    """A brass game table, 1 unit wide, with the cards of game i: the stock, two hands of backs and the cards in play."""
    r = rng(f"table {i}"); box("ta", .96, .80, .07, g, edge, (0, 0, .30), .03); box("tf", .88, .72, .012, g, felt, (0, 0, .366), .02)
    for x in (-.40, .40):
        for y in (-.32, .32): lathe("tl", [(.05, 0), (.035, .05), (.028, .22), (.05, .30)], g, [edge], (x, y, 0), 10)
    def lay(c, x, y, s, rz, z=.382): o = obj("tc", cards.small(c), g, loc=(x, y, z)); o.scale = (s, s, s); o.rotation_euler = (0, 0, rz)
    if hands:
        for k in range(5): lay(None, -.18 + k * .09, .27, .62, (k - 2) * -.05, .382 + k * .003); lay(None, -.18 + k * .09, -.27, .62, (k - 2) * .05, .382 + k * .003)
        box("st", .105, .145, .05, g, mats.BACK, (.35, 0, .38), .004); lay("9D", .25, 0, .62, math.pi / 2)
    if own:
        for k in range(r.choice((1, 1, 2, 3))): lay(FACES[(i * 4 + k * 5) % len(FACES)], -.28 + k * .18, .02, .82, r.uniform(-.08, .08))


def game_table(key, i=0, clear=False, **kw):
    """One table as an actor, 1 unit wide. clear=True makes it of glass: the copy."""
    a = Actor(key, (0, 0, 0), centre=(0, 0, .3)); g = empty(key + "_b", a.e)
    if clear: m = glass("copy glass", (.50, .80, 1), .30); table_parts(g, i, felt=m, edge=m, **kw)
    else: table_parts(g, i, **kw)
    merge(g); return a


def ace(parent):
    """The ace of hearts on the attack spot of a table."""
    o = obj("table ace", cards.small("AH"), parent, loc=(-.10, .0, .392)); o.scale = (1.15,) * 3; return o


def shelf():
    """The games in play. .tables is a list of 24 actors, the kept game of S19 is .tables[KEPT]; .home(i) is the place of a table in the frame of the shelf."""
    s = Thing("shelf", polar(A["station3"], STATION + .28), rot=(0, 0, turn(A["station3"])), centre=(0, 0, .48), lsize=.115, plate_at=(0, -.10, 1.10), tilt=.35); g = empty("sh_b", s.e)
    s.tag.rotation_euler = (0, 0, 0)
    for x in (-1.0, 1.0): box("sp", .06, .34, 1.06, g, BLUE, (x, 0, 0), .02); ball("sb", .05, g, GOLD, (x, 0, 1.10))
    for k in range(4): box("sl", 1.98, .36, .035, g, INK, (0, 0, .02 + k * .325), .01); box("se", 1.98, .02, .045, g, GOLD, (0, -.185, .015 + k * .325), .006)
    box("sk", 1.98, .02, 1.02, g, WOOD, (0, .17, .03), 0); merge(g)
    s.home = lambda i: Vector((-.84 + (i % 8) * .24, -.03, .055 + (2 - i // 8) * .325)); s.SIZE = .23
    meshes = [game_table(f"game {i}", i).e for i in range(8)]; s.tables = []; plain = game_table("game plain", 20, own=False).e.children[0].children[0].data
    for i in range(24):
        if i < 8: t = state.ACTORS[state.canon(f"game {i}")]; t.e.parent = s.e; t.parent = s.e
        else: t = Actor(f"game {i}", centre=(0, 0, .3), parent=s.e); obj("game", plain if i == KEPT else meshes[(i * 5 + 3) % 8].children[0].children[0].data, t.e)
        t.loc = s.home(i); s.tables.append(t)
    s.ace = state.hidden(ace(s.tables[KEPT].e))
    low = mat("shelf light", (0, 0, 0), emit=(1, .55, .16), es=2.2); s.lights = [state.hidden(box("sw", 1.90, .012, .012, s.e, low, (0, -.20, .345 + k * .325 - .006), 0)) for k in range(3)]
    def fill(show=lambda i: 1.0):
        for i, t in enumerate(s.tables): x = show(i); t.put(s=max(1e-4, s.SIZE * x), show=x > 1e-3)
    s.fill = fill; return s


KEPT = 11                               # the kept game of the hero move: the middle board of the shelf


# ------------------------------------------------------------ the journal
REC = (-.74, .74)                       # the part of the tape under the punch, local x at station 5
TAPE_W = .20
def tape():
    """The journal. Fresh tape comes from the reel at the right of station 5, goes left under the punch, down, under the ring, to the coil at the post CPU 1.
    .scroll moves the holes along the tape (units; more is toward the coil); .edge is how far the holes reach, from the coil; .length, .at(s) and .s_rec
    give the path from the coil's end (0) to the reel; .s_rec is the s of local x 0 of station 5."""
    st = lambda x, z, y=0.0: spot(A["station5"], STATION, (x, y, z + LIFT), True)
    pts = [Vector((.04, -.50, Z + .02)), Vector((.02, -.80, Z + .02)), Vector((-.06, -1.15, Z + .02)), Vector((.10, -1.55, Z + .02)), Vector((.34, -1.95, Z + .02)), Vector((.30, -2.35, Z + .03)), Vector((.26, -2.72, Z + .16)), st(-1.08, .28), st(-.94, .425), st(-.74, .435), st(-.2, .435), st(.3, .435), st(.74, .435), st(.92, .435)]
    P = []
    for i in range(len(pts) - 1):
        a, b, c, d = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        for j in range(14):
            u = j / 14; m0, m1 = (c - a) / 2, (d - b) / 2; P.append((2 * u ** 3 - 3 * u * u + 1) * b + (u ** 3 - 2 * u * u + u) * m0 + (-2 * u ** 3 + 3 * u * u) * c + (u ** 3 - u * u) * m1)
    P.append(pts[-1]); acc = [0.0]
    for p, q in zip(P, P[1:]): acc.append(acc[-1] + (q - p).length)
    V, F, UV = [], [], []
    for i, p in enumerate(P):
        d = P[min(i + 1, len(P) - 1)] - P[max(0, i - 1)]; d.z = 0; s = Vector((-d.y, d.x, 0)).normalized() * TAPE_W / 2; V += [p + s, p - s]
        if i: F.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i)); UV += [(acc[i - 1], 0), (acc[i - 1], 1), (acc[i], 1), (acc[i], 0)]
    me = D.meshes.new("tape"); me.from_pydata(V, [], F); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).ravel()); me.polygons.foreach_set("use_smooth", [True] * len(F))
    m = mat("paper tape", hexc("#f3e2bd"), 0, .55); nt = m.node_tree; nd, ln = nt.nodes, nt.links
    def M(op, *v):
        x = nd.new("ShaderNodeMath"); x.operation = op
        for k, y in enumerate(v):
            if isinstance(y, (int, float)): x.inputs[k].default_value = y
            else: ln.new(y, x.inputs[k])
        return x.outputs[0]
    uv = nd.new("ShaderNodeUVMap"); sp = nd.new("ShaderNodeSeparateXYZ"); ln.new(uv.outputs[0], sp.inputs[0]); scroll, edge = nd.new("ShaderNodeValue"), nd.new("ShaderNodeValue")
    u = M("DIVIDE", M("ADD", sp.outputs[0], scroll.outputs[0]), BYTE); v = M("MULTIPLY", sp.outputs[1], 7.0); cb = nd.new("ShaderNodeCombineXYZ"); ln.new(M("FLOOR", u), cb.inputs[0]); ln.new(M("FLOOR", v), cb.inputs[1])
    wn = nd.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "2D"; ln.new(cb.outputs[0], wn.inputs[0])
    fx, fy = M("SUBTRACT", M("FRACT", u), .5), M("SUBTRACT", M("FRACT", v), .5); rr = M("ADD", M("MULTIPLY", fx, fx), M("MULTIPLY", M("MULTIPLY", fy, fy), .45))
    hole = M("MULTIPLY", M("MULTIPLY", M("LESS_THAN", rr, .085), M("LESS_THAN", wn.outputs[0], .52)), M("MULTIPLY", M("LESS_THAN", sp.outputs[0], edge.outputs[0]), M("MULTIPLY", M("GREATER_THAN", v, 1.0), M("LESS_THAN", v, 6.0))))
    mx = nd.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (*hexc("#f3e2bd"), 1); mx.inputs[7].default_value = (.015, .03, .10, 1); ln.new(hole, mx.inputs[0]); ln.new(mx.outputs[2], nd["Principled BSDF"].inputs["Base Color"])
    a = Thing("tape", centre=(.02, -.9, Z + .05), lsize=.11, plate_at=(-.02, -1.62, Z + .03), tilt=.6); o = obj("tape", me, a.e, [m]); o.modifiers.new("th", "SOLIDIFY").thickness = .006
    a.length, a.s_rec = acc[-1], None
    def at(s):
        i = max(0, min(len(P) - 2, int(np.searchsorted(acc, s)) - 1)); return P[i].lerp(P[i + 1], (s - acc[i]) / (acc[i + 1] - acc[i]))
    x0 = st(0, .435); a.s_rec = acc[min(range(len(P)), key=lambda i: (P[i] - x0).length)]
    i = min(range(len(P)), key=lambda i: (P[i] - x0).length); a.s_rec = acc[i] + (x0 - P[i]).dot((P[i + 1] - P[i]).normalized())
    a.at, a.scroll, a.edge = at, scroll.outputs[0], edge.outputs[0]; a.edge.default_value = a.edge_rest = a.s_rec + REC[0]
    g = empty("coil", a.e); g.location = (.04, -.36, Z + .02)         # the coil that the flusher cuts from
    lathe("co", [(.055, 0), (.055, TAPE_W), (.17, TAPE_W), (.17, 0)], g, [CREAM], n=40, smooth=False)
    for k in range(1, 5): ring("cl", .055 + k * .023, .002, g, LEATHER, (0, 0, TAPE_W + .001), n=40)
    g.rotation_euler = (math.pi / 2, 0, math.pi / 2 * 0); g.location = (.04, -.36, Z + .175); merge(g); a.coil = g
    return a


def punch(st):
    """KEEP: the bench under the tape, the reel of fresh tape, and the punch. .head slides on a rail: set(x, z) in the frame of station 5; z 0 is down."""
    p = Actor("punch", polar(A["station5"], STATION, Z + LIFT), rot=(0, 0, turn(A["station5"], True)), centre=(0, 0, .6)); g = empty("pu_b", p.e)
    box("bt", 1.86, .40, .05, g, INK, (0, .02, .375), .015); box("bg", 1.90, .43, .02, g, GOLD, (0, .02, .365), .008)
    for x in (-.82, .82): lathe("bl", [(.10, 0), (.10, .02), (.035, .06), (.03, .37)], g, [GOLD], (x, .02, 0), 20)
    for x in (-.88, .88): lathe("br", [(.035, .42), (.022, .46), (.022, .88), (.045, .90), (1e-4, .93)], g, [GOLD], (x, .17, 0), 16)
    b = lathe("bm", [(.016, -.88), (.016, .88)], g, [mats.RAIL], (0, .17, .84), 12); b.rotation_euler = (0, math.pi / 2, 0)
    r = empty("reel", p.e); r.location = (1.06, 0, .50); p.reel_ = r
    for y in (-.12, .12): q = lathe("rl", [(1e-4, -.008), (.20, -.008), (.20, .008), (1e-4, .008)], r, [GOLD], (0, y, 0), 36); q.rotation_euler = (math.pi / 2, 0, 0)
    q = lathe("rp", [(.13, -.10), (.13, .10)], r, [CREAM], n=36); q.rotation_euler = (math.pi / 2, 0, 0)
    for k in range(5): q = k / 5 * math.tau; h = lathe("rh", [(1e-4, 0), (.035, 0)], r, [INK], (math.sin(q) * .12, -.129, math.cos(q) * .12), 16); h.rotation_euler = (math.pi / 2, 0, 0)
    lathe("ra", [(.05, 0), (.02, .05), (.02, .50)], g, [GOLD], (1.06, .17, 0), 14); merge(g); merge(r)
    h = p.head = empty("head", p.e); hb = empty("head_b", h)
    box("hs", .16, .09, .12, hb, RED, (0, .17, .78), .02); box("ha", .06, .20, .05, hb, GOLD, (0, .09, .80), .012); lathe("hd", [(.032, .57), (.036, .60), (.030, .62), (.030, .80), (.045, .82), (1e-4, .84)], hb, [GOLD], (0, 0, 0), 20); box("he", .052, .052, .03, hb, STEEL, (0, 0, .545), .006); merge(hb)
    def set_(x, z=0.0): h.location = (x, 0, z - .045)
    p.set = set_; set_(REC[0], .12); return p


def bench(st):
    """TELL: two trays, one behind the other, so that the same bytes of the two chips stand in one column. .tray("A") is the place of a chip."""
    g = empty("be_b", st.e)
    box("b0", 1.70, .72, .05, g, INK, (0, 0, .34), .02); box("b1", 1.74, .76, .02, g, GOLD, (0, 0, .33), .01); box("b2", 1.60, .34, .13, g, BLUE, (0, .18, .39), .015)
    for x in (-.74, .74):
        for y in (-.26, .26): lathe("bl", [(.07, 0), (.03, .05), (.026, .34)], g, [GOLD], (x, y, 0), 16)
    for s, y, z in (("seat A", -.18, .39), ("seat B", .18, .52)):
        box("tr", 1.50, .24, .012, g, GOLD, (0, y, z), .004); box("tt", 1.46, .20, .014, g, FELT, (0, y, z), .003)
        plate(g, s, .075, (-.62, y - .16, z + .0), .7)
    merge(g); st.tray = lambda s: Vector((.0, -.18 if s == "A" else .18, .405 if s == "A" else .535)); return st


# ------------------------------------------------------------ the crew of CPU 1
CREW = {"worker1": ("request", (-1.00, -.22)), "job_worker": ("job", (-.46, -.84)), "flusher": ("flusher", (.50, -.84)), "checkpointer": ("checkpointer", (1.04, -.22))}
CREW_S = 1.6
def crew(key):
    """A thread that stands at the post CPU 1. .halo is a blue ring at its feet."""
    kind, (x, y) = CREW[key]; a = props.figure(kind); a.loc = Vector((x, y, Z + .02)); a.e.location = a.loc; a.lsize = .062; arm(a, (0, -.15, 0)); a.halo = state.hidden(ring("halo", .105, .007, a.e, GLOWB, (0, 0, .004), n=40)); return a


def drum():
    """SQLite. .glow is a ring of light."""
    a = Thing("drum", (.56, .46, Z + .02), centre=(0, 0, .36), port=(0, -.3, .5), lsize=.12, plate_at=(-.42, -.15, .0), tilt=.3); g = empty("dr_b", a.e)
    for i in range(3): lathe("dr", [(1e-4, 0), (.27, 0), (.30, .025), (.30, .20), (.27, .225), (1e-4, .225)], g, [BLUE], (0, 0, i * .25), 48); ring("drr", .29, .016, g, GOLD, (0, 0, .236 + i * .25))
    lathe("dc", [(.10, .73), (.06, .78), (1e-4, .79)], g, [GOLD], n=24); merge(g); a.glow = state.hidden(ring("dg", .315, .016, a.e, GLOWB, (0, 0, .115))); return a


# ------------------------------------------------------------ the way to the door
def phones():
    """The two clients, each with a glass back and the same kernel in it. .seeds holds the two kernels; .port is where the socket starts."""
    a = Thing("phone_glass", (-7.05, -.10, 0), port=(.30, -.05, .75), centre=(-.2, 0, .6), lsize=.135); a.devices, a.signs = [], {}; pane = glass("back glass", (.55, .75, 1), .16)
    for kind, x, w, h, rz in (("web", -1.02, 1.30, .96, 10), ("iPhone", .28, .74, 1.32, -8)):
        d = empty(kind, a.e); d.location = (x, 0, .05); d.rotation_euler = (-.24, 0, math.radians(rz)); g = empty(kind + "_b", d); b = .045
        for px, sz in ((-w / 2 + b / 2, (b, .12, h)), (w / 2 - b / 2, (b, .12, h))): box("ph", *sz, g, GOLD, (px, 0, 0), .015)
        box("ph", w, .12, b, g, GOLD, (0, 0, 0), .015); box("ph", w, .12, b if kind == "iPhone" else .15, g, GOLD, (0, 0, h - (b if kind == "iPhone" else .15)), .015); box("pb", w - .05, .012, h - .05, g, INK, (0, .05, .025), 0)
        if kind == "web":
            for k, m in enumerate((RED, BRASS, DKGREEN)): ball("dot", .026, g, m, (-w / 2 + .10 + k * .085, -.062, h - .075))
            box("pk", w + .16, .42, .035, g, GOLD, (0, -.10, -.03), .012); box("pq", w - .10, .24, .012, g, INK, (0, -.14, .005), .004)
        else: lathe("cm", [(1e-4, 0), (.035, 0), (.045, -.02)], g, [STEEL], (-.22, -.065, h - .15), 20).rotation_euler = (math.pi / 2, 0, 0)
        q = a.signs[kind] = Actor(kind, (x, -.80, 0), parent=a.e, lsize=.15, plate_at=(0, 0, 0), tilt=.5)
        merge(g); box("pg", w - .07, .01, h - .07, d, pane, (0, -.055, .035), 0)
        s = props.Seed("seed in " + kind); s.e.parent = d; s.parent = d; s.loc = Vector((0, -.005, .10)); s.e.location = s.loc; a.devices.append(s)
    a.seeds = a.devices; return a


def cloudfront():
    """The lacquer gate where TLS ends."""
    a = Thing("cloudfront", (-5.45, 0, 0), centre=(0, 0, .62), port=(0, 0, .75), lsize=.16, plate_at=(0, -.95, 0), tilt=.5); g = empty("cf_b", a.e)
    for y in (-.48, .48):
        lathe("ct", [(.20, 0), (.20, .06), (.15, .10), (.14, 1.05), (.19, 1.10), (.19, 1.16), (1e-4, 1.16)], g, [RED], (0, y, 0), 32)
        for z in (.18, .60, 1.0): ring("cr", .15, .016, g, GOLD, (0, y, z))
        lathe("co", [(.12, 1.16), (.17, 1.24), (.16, 1.34), (.07, 1.46), (.02, 1.58), (1e-4, 1.60)], g, [mats.S_GD], (0, y, 0), 32)
    box("cb", .20, 1.0, .18, g, RED, (0, 0, 1.0), .03); box("cg", .24, 1.04, .03, g, GOLD, (0, 0, 1.18), .01)
    for i in range(5): lathe("cp", [(.008, -.22), (.008, 0)], g, [GOLD], (0, -.26 + i * .13, 1.0), 8); ball("ck", .022, g, GOLD, (0, -.26 + i * .13, .77))
    merge(g); return a


def road():
    """The gold road from the gate to the door. .tiles light one after another: light(u) with u from 0 to 1."""
    a = Thing("road", (-4.62, 0, 0), centre=(0, 0, .05), lsize=.15, plate_at=(.05, 1.30, .06), tilt=.6); a.tiles = []
    for i in range(8):
        x = -.65 + i * .185; o = box("rt", .165, .42, .035, a.e, GOLD, (x, 0, i * .008), .008); w = state.hidden(box("rw", .12, .30, .006, a.e, GLOW, (x, 0, .036 + i * .008), .002)); a.tiles.append(w)
    def light(u, tail=1e9):
        for i, w in enumerate(a.tiles): state.vis(w, i / 8 < u < i / 8 + tail)
    a.light = light; return a


def chest():
    """S3. .lid turns around x: 0 is shut, -1 is open."""
    a = Thing("chest", (5.75, .10, 0), centre=(0, 0, .35), port=(0, -.05, .62), lsize=.15, plate_at=(0, -.62, 0), tilt=.5); g = empty("ch_b", a.e)
    box("c0", 1.05, .66, .46, g, DKGREEN, (0, 0, .04), .04); box("c1", 1.09, .70, .05, g, GOLD, (0, 0, .02), .015); box("c2", 1.09, .70, .04, g, GOLD, (0, 0, .46), .012)
    for x in (-.36, .36): box("c3", .08, .70, .44, g, GOLD, (x, 0, .05), .012)
    merge(g); l = a.lid = empty("lid", a.e); l.location = (0, .33, .50); h = empty("lid_b", l)
    P = [(math.cos(i / 10 * math.pi) * .33, math.sin(i / 10 * math.pi) * .24) for i in range(11)]; n = len(P); me = D.meshes.new("cl")
    me.from_pydata([(x, y - .33, z) for x in (-.52, .52) for y, z in P], [], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n)), (0, n, 2 * n - 1, n - 1)]); obj("cl", me, h, [DKGREEN])
    for x in (-.36, .36, -.52, .52):
        for (y, z), (y2, z2) in zip(P, P[1:]): b = box("cs", .075, math.hypot(y2 - y, z2 - z) + .012, .02, h, GOLD, (x, (y + y2) / 2 - .33, (z + z2) / 2 - .003), .004); b.rotation_euler = (math.atan2(z2 - z, y2 - y) + math.pi, 0, 0)
    box("ck", .15, .05, .17, h, GOLD, (0, -.69, -.12), .02); merge(h); return a


# ------------------------------------------------------------ everything
class Room:
    Z, LOOP, STATION, WALL, TOP, BED, A, RIDE, R18, KEPT, REC, BYTE, SOCKETS, SOCKZ = Z, LOOP, STATION, WALL, TOP, BED, A, RIDE, R18, KEPT, REC, BYTE, SOCKETS, SOCKZ
    polar, turn, spot, merge, game_table, arm = map(staticmethod, (polar, turn, spot, merge, game_table, arm))

    def __init__(self):
        self.room, self.loop, self.door = shell(), loop(), socket_board()
        self.post0 = post("post0", polar(0, LOOP), BED + .20 - Z, "CPU 0"); self.post1 = post("post1", (-.04, .12, Z + .02), 1.02, "CPU 1")
        g = empty("clamp", self.post0.e)            # the ring is locked on this post
        for y in (-.17, .17): box("cl", .16, .05, .22, g, GOLD, (0, y, BED - Z - .17), .012)
        merge(g); a = empty("dais", self.post1.e); dry(lathe("da", [(1e-4, 0), (1.30, 0), (1.32, -.01), (1.32, -.02)], self.post1.e, [mat("dais", (.012, .006, .004), 0, .5)], (.04, -.12, .0), 96)); ring("dg", 1.31, .008, a, GOLD, (.04, -.12, 0), n=96); merge(a)
        self.carriage = [Carriage(i) for i in range(3)]
        s = self.station = {k: sign(k, A[k], r, p, out) for k, r, p, out in (("station1", WALL - .10, (-.80, -.16, .36), False), ("station2", STATION + .18, (.98, .34, .36), False), ("station3", STATION + .02, (1.02, -.02, .48), False),
            ("station4", STATION, (1.0, .46, .34), False), ("station5", STATION, (-.07, -.235, .30), True), ("station6", STATION, (.96, .12, .44), True), ("station7", WALL - .10, (.80, -.16, .36), False))}
        mirror(s["station2"]); self.shelf, self.tape, self.punch = shelf(), tape(), punch(s["station5"]); bench(s["station6"])
        self.seed = props.Seed("seed"); self.seed.e.parent = s["station4"].e; self.seed.parent = s["station4"].e; self.seed.loc = Vector((0, 0, .20)); self.seed.e.location = self.seed.loc
        b = empty("plinth", s["station4"].e); lathe("pl", [(1e-4, 0), (.50, 0), (.50, .04), (.44, .07), (.44, .20), (1e-4, .20)], b, [INK], n=64); ring("pr", .445, .010, b, GOLD, (0, 0, .165), n=64); merge(b)
        self.seed_glow = state.hidden(ring("sg", .435, .012, s["station4"].e, GLOW, (0, 0, .202), n=64))
        self.crew = {k: crew(k) for k in CREW}; self.drum = drum()
        self.phones, self.cloudfront, self.road, self.chest = phones(), cloudfront(), road(), chest()
        for k, v in {**self.crew, **s}.items(): setattr(self, k, v)
        self.inside = [self.room, self.loop, self.door, self.post0, self.post1, self.shelf, self.tape, self.punch, self.drum, *s.values(), *self.crew.values()]
        self.outside = [self.phones, self.cloudfront, self.road, self.chest]
        self.tagged = {x.key: x for x in self.inside + self.outside if hasattr(x, "tag")}

    def names(self, sizes, rest=0.0):
        """Call it after show(): the plates of the things in `sizes`, {"station5": 1.0}, get that size and all others get `rest`. A wide view shows few names, and large."""
        for k, a in self.tagged.items(): a.tag_size(sizes.get(k, rest))
    def plates(self, kit):
        """The two clients get the two halves of their plate. The kernel stands without one, because its station has a name."""
        kit.own_plates("seed", "phone_glass"); p = next(p for s in kit.story.SCENES for p in s.plates if p.obj == "phone_glass")
        for part in p.text.rstrip(".").split(". "): self.phones.signs[part.split(":")[0]].make_plate(p.t if kit.s.id == "S18" else -1e9, part)

    def show(self, t=0.0, skip=(), outside=True, carriages=1, after=False, az=0.0):
        """Everything at rest, as R18 and R19 see it: the first carriage at the door, the tables on the shelf. A pose then changes what it needs.
        az turns the plates of the set to a camera at that azimuth: 0 in the map, 40 at R19."""
        skip = {state.canon(getattr(x, "key", x)) for x in skip}; on = lambda x: state.canon(x.key) not in skip
        for x in self.inside + (self.outside if outside else []):
            if on(x): x.put(s=CREW_S if x in self.crew.values() else 1.0)
        if on(self.shelf): self.shelf.fill()
        for x in self.inside + self.outside:
            if hasattr(x, "tag"): x.tag.rotation_euler = (0, 0, math.radians(az) - x.rot.z)
        for x in self.door.tags.values(): x.put()
        for x in self.door.sockets.values(): state.vis(x, True)         # a ring of light: the socket is open
        for x in self.phones.signs.values(): x.put()
        state.vis(self.shelf.ace, after)
        for x in self.phones.devices: x.put(s=1.15 if "iPhone" in x.key else .98)
        self.seed.put(s=2.0)
        if "carriage" not in skip:
            for i in range(carriages): self.carriage[i].at(-90 + 34 * i)
        return self


MADE = {}
NAMES = "room loop door post0 post1 shelf tape punch drum cloudfront road chest seed worker1 job_worker flusher checkpointer station1 station2 station3 station4 station5 station6 station7".split()
def get(name="all"):
    if "all" not in MADE: MADE["all"] = Room()
    return MADE["all"] if name == "all" else state.ACTORS[state.canon(name)]


MAKERS = {n: None for n in NAMES + ["phone_glass", "carriage"]}
