"""The eight city dolls (STORYBOARD_BOTS M1 to M8), their plinths with the landmarks and props, and the card rack (M10).

citydolls.make(i, scale=1.0, plinth=True) -> CityDoll, i = 0 (Miami) to 7 (Moscow). Make all of them in build().

The tree of one doll:
    unit    the whole thing; set() puts it in the world. Its origin is the plinth centre on the floor.
      base    the plinth, the landmark (.land), the prop (.prop) and the card rack (.rack); all on the plinth top
      e       the doll root (G9 checks it): .bot, .top and the add-ons only. It stands on the plinth top (z PH), so it can hop off.
All sizes are model-sheet metres at scale 1 (a doll of 2.20). Each part is named f"{CITY} {part}"; SHEETS[i] holds the allowed part names.

Each motion of STORYBOARD_BOTS 4.3 is a method m(t, t0, ...) that adds its share to the pose from the scene time t (pure).
Call set() first in each frame, then the motions. A motion before t0 does nothing; after its end it keeps its end state (a turn stays turned).

Changes against the sheets, because the sheet values collide (RULES: no collisions):
    the doll is the small plain pawn of the long cut's M13 workers (PAWN, 0.54 wide), in the lead colour, with a face, a gold belt
    and one or two small city details (Alex, 2026-12-21). The plinth radius stays 1.40 and the card rack radius 0.98.
    the landmark stands at radius 1.08 behind the left shoulder (1.13 for St. Petersburg), turned along the rim; the prop at the right front.
A flat part on a surface sits LIFT (0.003) above it."""
import math
import re

import bpy
from mathutils import Euler, Matrix, Vector

from . import cards, mats, state
from .actor import chain
from .dolls import BOT, TOP, H, opened, smooth_prof
from .ease import cl, lerp, outb, seg, sm, smer
from .mats import hexc, mat
from .mesh import ball, box, empty, lathe, lathe_mesh, obj, ring, text

D = bpy.data
K = 2.2 / H                     # the scale of the long cut's doll to a city doll
SEAM = K                        # the waist seam, z 0.917
PH, PR = .12, 1.40              # plinth height and radius
LIFT = .003                     # a flat part above the surface under it
AIR = .0022                     # the world gap under a part that sits on a part (G10 needs over .001); CityDoll.air is it in doll units
RACK_R = .98
CITY = ["Miami", "New York", "Seoul", "Madrid", "Vienna", "Warsaw", "St. Petersburg", "Moscow"]
BOTNAME = ["random", "handwritten", "robusta", "firecracker", "blackpowder", "cordite", "octogen", "fusion"]
LEAD = ["#FF5FA2", "#4FA89B", "#3FB6A8", "#D7263D", "#EFE3C2", "#F08A24", "#1F4E9A", "#C8102E"]
SHEETS = {i: set() for i in range(8)}        # the part names under CityDoll.e, filled as the parts are made

# Where the landmark and the prop stand on the plinth: radius, angle (degrees, 0 front, + to the doll's right, screen left is -), yaw (degrees).
# Found by a search over the footprints: each clears the doll and its add-ons, the rack, and the plinth edge (tests/citydolls_scene.py CD_CHECK=1 checks it).
LAND = [(1.14, -112, 25), (1.08, -110, -10), (1.04, -130, 40), (1.10, -114, 40), (.92, -128, 40), (1.06, -112, 0), (1.20, -116, 40), (1.02, -114, 40)]
PROP = [(1.06, 70, 0), (1.10, 70, 0), (1.12, 70, 0), (1.12, 72, 40), (1.26, 70, 0), (1.10, 72, -10), (1.10, 72, -15), (1.10, 70, 0)]

# The card style of each doll (sheet "Card style"): arc height, flight time, turns about the normal, half turns about the long axis, kind.
STYLE = [(.45, .55, 1, 0, "flick"), (.18, .35, 0, 0, "slap"), (.30, .50, 0, 0, "beat"), (.40, .60, 0, 1, "flourish"),
         (.25, .90, 0, 0, "legato"), (.28, .45, 0, 0, "key"), (.10, .40, 0, 0, "slide"), (.60, .85, 0, 0, "heavy")]
# The walk (sheet "Walk and sit"): step, steps a second, roll and yaw in degrees.
WALK = [(.22, 2.2, 6, 8), (.12, 4.0, 3, 4), (.15, 2.0, 6, 4), (.16, 2.5, 6, 10), (.13, 1.5, 6, 4), (.14, 2.6, 6, 4), (.16, 2.0, 6, 0), (.14, 1.4, 6, 4)]


# ---------------------------------------------------------------- shapes and materials
_M = {}


def lac(hx, rough=.35, coat=.6, metal=0.0, es=0.0, alpha=None):
    """A lacquered colour, made once for each set of values."""
    k = (hx, rough, coat, metal, es, alpha)
    if k not in _M:
        m = mat("c " + hx, hexc(hx), metal, rough, coat, emit=hexc(hx) if es else None, es=es)
        if alpha is not None: m.surface_render_method = "BLENDED"; mats.dial(m, "Alpha").default_value = alpha
        _M[k] = m
    return _M[k]


def wood(hx): return lac(hx, .45, .35)
def felt(hx): return lac(hx, .85, 0)
def glow(hx, es=4.0): return lac(hx, .4, 0, 0, es)


def painted_img(name, ci, mi, lead, rough=.28):
    """mats.painted with the images of the bots textures. Without the files: plain lacquer in the lead colour."""
    if ci is None: return lac(lead, rough, 1)
    m = mat(name, (1, 1, 1), 0, rough, 1); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    c = nt.nodes.new("ShaderNodeTexImage"); c.image = ci; c.extension = "REPEAT"; nt.links.new(c.outputs[0], b.inputs["Base Color"])
    if mi is not None:
        k = nt.nodes.new("ShaderNodeTexImage"); k.image = mi
        mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = .55
        nt.links.new(k.outputs[0], mu.inputs[0]); nt.links.new(mu.outputs[0], b.inputs["Metallic"])
        bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = .25; bu.inputs["Distance"].default_value = .02
        nt.links.new(k.outputs[0], bu.inputs["Height"]); nt.links.new(bu.outputs[0], b.inputs["Normal"])
    return m


_MESH = {}


def halves():
    """The two lathe halves of the long cut at 2.20: the bottom from the floor, the top with its origin at the seam."""
    if not _MESH:
        b = BOT.copy(); b.transform(Matrix.Scale(K, 4)); b.name = "city bot"
        t = TOP.copy(); t.transform(Matrix.Scale(K, 4) @ Matrix.Translation((0, 0, -1))); t.name = "city top"
        _MESH["b"], _MESH["t"] = b, t
    return _MESH["b"], _MESH["t"]


# The city doll is the small plain pawn of the long cut's M13 workers (long/kit/props.figure, 0.35 high), at 2.20 (Alex, 2026-12-21).
# Its outline (r, z): a round foot, a wide body, a neck, a round head. The gold belt and the face are add-ons.
PAWN = [(r * 2.2 / .35, z * 2.2 / .35) for r, z in ((.07, 0), (.085, .06), (.08, .13), (.045, .2), (.055, .26), (.045, .32), (1e-4, .35))]
PAWN_S = smooth_prof(PAWN, 6)
_PROF = sorted((z, r) for r, z in PAWN_S)
HEAD_Z, HEAD_R = 1.634, .346                    # the widest ring of the head
BELT_Z = 1.006                                  # the gold belt, as on the worker (z .16 of .35)


def _cut(prof, z):
    """The point of the outline at height z."""
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        if z0 <= z <= z1: return (lerp(r0, r1, (z - z0) / max(1e-9, z1 - z0)), z)
    raise ValueError(z)


def pawn_halves():
    """The two shells of the pawn, cut at SEAM: lacquer outside (slot 0), wood inside (slot 1). The top has its origin at the seam."""
    if "pb" not in _MESH:
        s = _cut(PAWN_S, SEAM)
        lo = [p for p in PAWN_S if p[1] < SEAM - 1e-4] + [s]; hi = [s] + [p for p in PAWN_S if p[1] > SEAM + 1e-4]
        bo = [(1e-4, 0.0)] + lo
        bi = [(r * .93, max(.06, z)) for r, z in reversed(lo[1:])] + [(1e-4, .06)]
        to = hi; ti = [(max(1e-4, r * .93), SEAM + (z - SEAM) * .955) for r, z in reversed(hi)]
        mk = lambda o, i, nm: lathe_mesh(nm, o + i, 96, [0] * (len(o) - 1) + [1] * len(i), vmap=lambda z: z / 2.2, uoff=.5)
        b = mk(bo, bi, "city pawn bot"); t = mk(to, ti, "city pawn top"); t.transform(Matrix.Translation((0, 0, -SEAM)))
        _MESH["pb"], _MESH["pt"] = b, t
    return _MESH["pb"], _MESH["pt"]


def radius(z):
    """The outer radius of the doll at height z (doll units, floor at 0)."""
    if z <= _PROF[0][0]: return _PROF[0][1]
    for (z0, r0), (z1, r1) in zip(_PROF, _PROF[1:]):
        if z0 <= z <= z1: return r0 if z1 == z0 else lerp(r0, r1, (z - z0) / (z1 - z0))
    return 0.0


def cyl(name, r, h, parent, m, loc=(0, 0, 0), n=24, r1=None):
    """A closed cylinder (or a cone when r1 is given) from its foot up."""
    r1 = r if r1 is None else r1
    return obj(name, lathe_mesh(name, [(1e-4, 0), (r, 0), (max(1e-4, r1), h), (1e-4, h)], n, smooth=False), parent, [m], loc)


def rod(name, a, b, r, parent, m, n=10):
    """A thin cylinder from a to b."""
    a, b = Vector(a), Vector(b); d = b - a
    o = cyl(name, r, d.length, parent, m, a, n); o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return o


def wire(name, pts, r, parent, m, res=3, smooth=True):
    """A bent rod along points (a poly curve with a round section)."""
    c = D.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = res; c.use_fill_caps = True
    s = c.splines.new("POLY"); s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    s.use_smooth = smooth; c.materials.append(m)
    o = D.objects.new(name, c); bpy.context.scene.collection.objects.link(o); o.rotation_mode = "XYZ"; o.parent = parent
    return o


def slab(name, P, y0, y1, parent, m, loc=(0, 0, 0), rot=(0, 0, 0), bev=.004):
    """A board with the outline P (x, z) from y0 to y1."""
    k = len(P); me = D.meshes.new(name)
    me.from_pydata([(x, y0, z) for x, z in P] + [(x, y1, z) for x, z in P], [], [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)])
    o = obj(name, me, parent, [m], loc); o.rotation_euler = rot
    if bev: b = o.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = 2; b.limit_method = "ANGLE"; b.angle_limit = .8
    return o


def star_pts(r, ri=None, n=5):
    ri = ri or r * .42
    return [((r if i % 2 == 0 else ri) * math.sin(i * math.pi / n), (r if i % 2 == 0 else ri) * math.cos(i * math.pi / n)) for i in range(2 * n)]


def torus(name, R, r, parent, m, loc=(0, 0, 0), n=72, waves=0, amp=0.0, rz=None):
    """A ring; with waves > 0 the tube rises and falls (a ruffle). rz: the half height of the tube, when it differs from r."""
    rz = r if rz is None else rz
    V, F = [], []; k = 12
    for i in range(n):
        a = i / n * math.tau; w = amp * math.sin(a * waves) if waves else 0
        for j in range(k):
            b = j / k * math.tau; rr = R + r * math.cos(b)
            V.append((rr * math.sin(a), -rr * math.cos(a), rz * math.sin(b) + w))
    for i in range(n):
        for j in range(k):
            F.append((i * k + j, ((i + 1) % n) * k + j, ((i + 1) % n) * k + (j + 1) % k, i * k + (j + 1) % k))
    me = D.meshes.new(name); me.from_pydata(V, [], F); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.update()
    return obj(name, me, parent, [m], loc)


def arc_box(name, R, w, h, a0, a1, parent, m, z0=0.0, n=24):
    """A curved rail: the arc of radius R (its middle) from angle a0 to a1 (0 is the front, -y), w wide, h high."""
    V, F = [], []
    for i in range(n + 1):
        a = lerp(a0, a1, i / n); s, c = math.sin(a), -math.cos(a)
        for rr, zz in ((R - w / 2, z0), (R + w / 2, z0), (R + w / 2, z0 + h), (R - w / 2, z0 + h)): V.append((rr * s, rr * c, zz))
    for i in range(n):
        for j in range(4): F.append((i * 4 + j, (i + 1) * 4 + j, (i + 1) * 4 + (j + 1) % 4, i * 4 + (j + 1) % 4))
    F += [(3, 2, 1, 0), (n * 4, n * 4 + 1, n * 4 + 2, n * 4 + 3)]
    me = D.meshes.new(name); me.from_pydata(V, [], F); _outward(me)
    o = obj(name, me, parent, [m]); b = o.modifiers.new("b", "BEVEL"); b.width = .004; b.segments = 2; b.limit_method = "ANGLE"
    return o


def _outward(me):
    """Turns all faces of a closed mesh outward, so that a bevel does not grow out of it."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.update()


def pol(r, a, z=0.0):
    """A point at radius r and angle a (0 is the front, -y; + goes to the right, +x)."""
    return Vector((r * math.sin(a), -r * math.cos(a), z))


# ---------------------------------------------------------------- the card rack (M10)
class Rack:
    """A curved wooden rail of radius RACK_R in front of the doll, 100 degrees wide, with a slot of 0.008. Up to 8 small cards stand in the slot.
    The pivot is the plinth centre; the rack stands on the plinth top. .hand(cards) .face(u) .card(i) give the cards."""
    N, GAP = 8, .19
    SEC = .05

    def __init__(self, key, parent, color="#B87A3C"):
        self.key = key; self.e = empty(key + " rack", parent); self.e.location = (0, 0, PH + LIFT + .0035)
        m = lac(color, .55, .2); half = math.radians(50); s = self.SEC; g = .008
        arc_box(key + " rack rail in", RACK_R - (g + (s - g) / 2) / 2, (s - g) / 2, s, -half, half, self.e, m)
        arc_box(key + " rack rail out", RACK_R + (g + (s - g) / 2) / 2, (s - g) / 2, s, -half, half, self.e, m)
        arc_box(key + " rack floor", RACK_R, g + .002, .012, -half, half, self.e, m)
        for a in (-half, half): cyl(key + " rack cap", .03, s + .01, self.e, m, pol(RACK_R, a) + Vector((0, 0, .002)), 16)   # .002 up: the foot shares no plane with the rails and the floor
        self.slots, self.cards, self.lift = [], [], []
        for i in range(self.N):
            a = (i - (self.N - 1) / 2) * self.GAP / RACK_R
            h = empty(f"{key} slot {i}", self.e); h.location = pol(RACK_R, a, .012 + LIFT); h.rotation_euler = (0, 0, a)
            c = obj(f"{key} card {i}", cards.small(None), h); c.rotation_euler = (math.pi / 2, 0, math.pi); c.location = (0, 0, .116)
            state.hidden(c); self.slots.append(h); self.cards.append(c)
        self.n = 0

    def hand(self, cs):
        """The cards in the rack: a list of names ("AH") or None for a back. They stand in the middle slots. Call it in each pose,
        and once in build() with every card that a pose will show (a new card makes a mesh)."""
        self.n = len(cs); off = (self.N - self.n) // 2
        for i, c in enumerate(self.cards):
            j = i - off
            if 0 <= j < self.n: c.data = cards.small(cs[j]); state.vis(c, True)
            else: state.vis(c, False)
        self.off = off

    def face(self, u):
        """u 0: each card faces the doll; u 1: each card faces the camera (a half turn about its own axis, 0.4 s in sm: u = seg(t, t0, t0 + .4))."""
        for c in self.cards: c.rotation_euler = (math.pi / 2, 0, math.pi * (1 - sm(u)))

    def card(self, j):
        """Card j of the hand (0 is the left one)."""
        return self.cards[j + getattr(self, "off", 0)]


# ---------------------------------------------------------------- the doll
class CityDoll:
    def __init__(self, i, scale=1.0, plinth=True, parent=None):
        self.i, self.city, self.scale = i, CITY[i], scale; c = self.city
        self.air = max(.0035, AIR / scale)      # the gap under a part that sits on another part, in doll units: AIR in the world at any doll scale
        self.unit = state.hidden(empty(c + " unit", parent))
        self.base = empty(c + " base", self.unit)
        self.e = empty(c + " doll", self.unit); self.e.location = (0, 0, PH + LIFT if plinth else 0)
        bm, tm = pawn_halves()
        paint = lac(LEAD[i], .3, .7)            # the plain lacquer of the lead colour
        self.bot = obj(c + " bot", bm, self.e)
        self.top = obj(c + " top", tm, self.e); self.top.location = (0, 0, SEAM)
        self._slots(self.bot, paint); self._slots(self.top, paint)
        self.tz = empty(c + " top frame", self.top); self.tz.location = (0, 0, -SEAM)       # doll coordinates that move with the top half
        self.parts, self.hat, self.swing = {}, None, {}
        # the face and the belt of the worker: a cream ball on the front of the head, a gold ring round the body
        self.part("face", ball(c + " face", .19, self.tz, lac("#F7DCC4", .55, .2), (0, -.22, HEAD_Z + .032)))
        self.part("belt", ring(c + " belt", radius(BELT_Z) + .012, .045, self.tz, mats.GOLD, (0, 0, BELT_Z), n=96))
        self.land = empty(c + " landmark", self.base); self.prop = empty(c + " prop", self.base)
        self.plinth = None; self.plinth_on = plinth
        if plinth: self.plinth = self._plinth()
        self.rack = Rack(c, self.base)
        self.glows = []                 # (Principled input, base strength) of the lamps that a pose may dim
        BUILD[i](self)
        if not plinth: self._drop_base()
        SHEETS[i] |= {re.sub(r"\.\d{3}$", "", o.name) for o in self.e.children_recursive}      # plain names: gate G9 drops the .NNN suffix too
        state.name(c.lower(), self.unit); state.name(f"doll {BOTNAME[i]}", self.e)
        self._acc = None

    # ------------------------------------------------------------ build helpers
    def _slots(self, o, paint):
        if not o.material_slots:
            o.data.materials.append(paint); o.data.materials.append(mats.WOOD)
        o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = paint
        if len(o.material_slots) > 1: o.material_slots[1].link = "OBJECT"; o.material_slots[1].material = mats.WOOD

    def part(self, name, o):
        """Registers an add-on part of the doll."""
        o.name = f"{self.city} {name}"; self.parts[name] = o
        return o

    def _plinth(self):
        c = self.city; e = empty(c + " plinth", self.base)
        lathe(c + " plinth body", [(1e-4, 0), (PR - .02, 0), (PR, .02), (PR, PH - .02), (PR - .02, PH), (1e-4, PH)], e, [lac("#141012", .25, 1)], n=96, smooth=False)
        ring(c + " plinth rim", PR - .03, .01, e, mats.GOLD, (0, 0, PH + .01 + self.air), n=96)
        ring(c + " plinth foot", PR - .005, .008, e, mats.GOLD, (0, 0, .03), n=96)
        # the city name as raised gold letters along the front rim: one letter at a time, so each sits on the curve
        name = c.upper(); size = .085; ws = []
        for ch in name:
            t = text(ch if ch != " " else "-", size, e, mats.LABEL, (0, 0, 0), depth=.008); ws.append(t)
        bpy.context.view_layer.update()
        wd = [(max(v[0] for v in t.bound_box) - min(v[0] for v in t.bound_box)) if ch != " " else size * .35 for t, ch in zip(ws, name)]
        total = sum(wd) + .012 * (len(wd) - 1); x = -total / 2
        for t, ch, w in zip(ws, name, wd):
            a = (x + w / 2) / PR; x += w + .012
            if ch == " ": D.objects.remove(t); continue
            t.location = pol(PR + .004, a, PH / 2); t.rotation_euler = (math.pi / 2, 0, a)
        return e

    def _drop_base(self):
        """make(i, plinth=False): the doll alone. Removes the landmark, the prop and the rack after BUILD, and their names from state.
        Then .land, .prop and .rack are None, and the parts that sit on them (.baton, .keys, .stands, .ribs, .tiers, .clock, .worlds, .bridge) are empty."""
        def nm(o):                      # the name of o, or None when o was removed before (a stale pointer raises ReferenceError)
            try: return o.name
            except ReferenceError: return None
        gone = list(self.base.children_recursive); names = {o.name for o in gone}
        state.HIDDEN.difference_update(names); state.GHOSTLY.difference_update(names)
        for k in [k for k, v in state.NAMED.items() if nm(v) in names or nm(v) is None]: del state.NAMED[k]
        for k in [k for k, a in state.ACTORS.items() if nm(getattr(a, "e", None)) in names]: del state.ACTORS[k]
        state.LABELS[:] = [x for x in state.LABELS if nm(x[0]) not in names and nm(x[0]) is not None]
        self.swing = {k: v for k, v in self.swing.items() if nm(v) not in names and nm(v) is not None}
        for o in gone: D.objects.remove(o)
        self.land = self.prop = self.rack = None
        self.baton = self.bridge = self.clock = None
        self.keys, self.stands, self.ribs, self.tiers, self.worlds = [], [], [], [], []

    def place(self, root, r, ang, yaw=None):
        """Puts a root on the plinth top at radius r and angle ang (degrees, 0 front, + right). yaw None: turned along the rim."""
        a = math.radians(ang); root.location = pol(r, a, PH + self.air if self.plinth_on else 0)
        root.rotation_euler = (0, 0, a + math.pi if yaw is None else math.radians(yaw))

    def lamp(self, m, es):
        self.glows.append((mats.dial(m, "Emission Strength"), es))

    # ------------------------------------------------------------ the pose
    def set(self, loc=(0, 0, 0), yaw=0.0, s=1.0, sq=1.0, show=True):
        """World place of the plinth centre, turn (radians), scale against its own size, squash of the doll. Call it first in each frame."""
        g = self.scale * s
        self.unit.location = loc; self.unit.rotation_euler = (0, 0, yaw); self.unit.scale = (g, g, g)
        state.vis(self.unit, show and g > 2e-3)
        self._acc = dict(x=0.0, y=0.0, z=0.0, pitch=0.0, roll=0.0, yaw=0.0, sq=sq, top=Vector((0, 0, 0)), top_rot=Euler((0, 0, 0)))
        if self.rack: self.rack.face(0.0)
        self._apply()
        return self

    def put(self, loc, yaw_deg=0.0, t=None, show=True):
        """set() with a yaw in degrees, and the idle of the sheet when t is given."""
        self.set(loc, math.radians(yaw_deg), 1.0, 1.0, show)
        if t is not None: self.idle(t)
        return self

    def _apply(self):
        a = self._acc; rb = radius(.02)
        lift = rb * (abs(math.sin(a["pitch"])) + abs(math.sin(a["roll"])))          # the base rocks on its edge, it never sinks
        sq = a["sq"]; w = 1 / math.sqrt(max(sq, .05))
        self.e.location = (a["x"], a["y"], (PH + LIFT if self.plinth_on else 0) + a["z"] + lift)
        self.e.rotation_euler = (a["pitch"], a["roll"], a["yaw"]); self.e.scale = (w, w, sq)
        self.top.location = Vector((0, 0, SEAM)) + a["top"]; self.top.rotation_euler = a["top_rot"]

    def add(self, x=0.0, y=0.0, z=0.0, pitch=0.0, roll=0.0, yaw=0.0, sq=1.0):
        """Adds a share to the pose: metres, radians, a squash factor."""
        a = self._acc; a["x"] += x; a["y"] += y; a["z"] += z; a["pitch"] += pitch; a["roll"] += roll; a["yaw"] += yaw; a["sq"] *= sq
        self._apply()

    # ------------------------------------------------------------ the motions of 4.3
    def hop(self, t, t0, to, h=.30, frm=(0, 0, 0)):
        """Squash 0.92 for 0.10 s, 0.50 s in the air to `to` (an offset of the doll from its place on the plinth, z down is negative), land with outb in 0.18 s."""
        if t < t0: return
        x = t - t0; frm, to = Vector(frm), Vector(to)
        sq = 1 - .08 * sm(seg(x, 0, .10)) if x < .10 else 1.0
        u = seg(x, .10, .60); p = frm.lerp(to, sm(u)); p.z = lerp(frm.z, to.z, u) + h * 4 * u * (1 - u)
        if x >= .60: d = seg(x, .60, .78); sq = .90 + .10 * outb(d) if d < 1 else 1.0
        self.add(p.x, p.y, p.z, sq=sq)

    def waddle(self, t, t0, to, frm=(0, 0), step=None):
        """The walk from frm to to (offsets on the plinth top or the floor): roll and yaw for each half step; the speed and the step of the sheet."""
        if t < t0: return
        st, rate, roll, yw = WALK[self.i]; st = step or st
        frm, to = Vector((*frm, 0)), Vector((*to, 0)); d = (to - frm).length
        n = max(1, round(d / st)); T = n / rate; u = cl((t - t0) / T)
        p = frm.lerp(to, u); ph = u * n * math.pi; k = 1.0 if u < 1 else 0.0
        accent = 1.5 if self.i == 5 and int(u * n) % 3 == 1 else 1.0
        self.add(p.x, p.y, 0, roll=math.radians(roll) * accent * math.sin(ph) * k, yaw=math.radians(yw) * math.sin(ph) * k)

    def tilt(self, t, t0, deg, hold=0.0, i=.25, o=.25, sq=1.0):
        """Pitch toward the front (positive) and back: i s in sm, hold, o s out."""
        if t < t0: return 0.0
        u = sm(seg(t, t0, t0 + i)) * (1 - sm(seg(t, t0 + i + hold, t0 + i + hold + o)))
        self.add(pitch=math.radians(deg) * u, sq=lerp(1, sq, u))
        return u

    def bow(self, t, t0): return self.tilt(t, t0, 14, .2, .35, .35, .96)

    def turn(self, t, t0, yaw):
        """A turn about Z by yaw degrees: 0.4 s for 90 degrees, sm. It stays turned."""
        if t < t0: return
        T = .4 * max(.25, abs(yaw) / 90); self.add(yaw=math.radians(yaw) * sm(seg(t, t0, t0 + T)))

    def spin(self, t, t0, turns=1):
        """Full turns with a lift of 0.04: 0.6 s a turn, sm."""
        if t < t0: return
        T = .6 * turns; u = seg(t, t0, t0 + T); self.add(z=.04 * math.sin(math.pi * u), yaw=math.tau * turns * sm(u))

    def sit(self, t, t0):
        """Sink 0.03, squash 0.94 with outb, a wobble of 2 degrees that fades in 0.6 s."""
        if t < t0: return
        x = t - t0; u = outb(seg(x, 0, .3)); w = math.radians(2) * math.exp(-x * 5) * math.sin(x * 22) if x < .8 else 0.0
        self.add(z=-.03 * u, roll=w, sq=lerp(1, .94, u))

    def open(self, t, t0, up=1.2, back=.6, close=None):
        """The top half lifts and goes back in 0.7 s (smer); with close, it comes back from that time."""
        if t < t0: return 0.0
        return self.open_u(smer(seg(t, t0, t0 + .7)) * (1 - smer(seg(t, close, close + .7)) if close is not None else 1), t, up, back)

    def open_u(self, u, t=0.0, up=1.2, back=.6):
        """The top half stands open by u (0 shut, 1 open: up and back), for a scene that drives the open itself. t gives the small sway."""
        u = cl(u); v, r = opened(u, t, up, back); self._acc["top"] += v; self._acc["top_rot"] = Euler(tuple(a + b for a, b in zip(self._acc["top_rot"], r))); self._apply()
        return u

    def idle(self, t, w=1.0):
        """The signature idle of the sheet, a loop in t. w scales it (0 stops it)."""
        IDLE[self.i](self, t, w)

    def gesture(self, t, t0):
        """The signature gesture of the sheet, from t0."""
        if t >= t0: GESTURE[self.i](self, t, t0)

    # ------------------------------------------------------------ cards
    def play(self, t, j, t0, to, face_up=True):
        """Card j of the rack goes to the world point `to` (on a surface): the doll tilts 8 degrees (0.2 s), the card rises 0.12 (0.25 s),
        flies in the doll's style and lies flat on `to` at LIFT. Returns the landing time."""
        if self.rack is None: raise ValueError(f"{self.city}: play() needs the rack; make(i, plinth=False) has none")
        h, T, spin, flip, kind = STYLE[self.i]; c = self.rack.card(j); slot = c.parent
        t1 = t0 + .2; t2 = t1 + .25; t3 = t2 + T
        if t >= t0: self.tilt(t, t0, 8, max(0, T + .25), .2, .3)
        if t < t1: return t3
        start = Vector((0, 0, .116)); up = start + Vector((0, 0, .12))
        if t < t2:
            c.location = start.lerp(up, sm(seg(t, t1, t2))); return t3
        # the flight, in the frame of the slot
        m = chain(slot).inverted(); a = m @ (chain(slot) @ up); b = m @ (Vector(to) + Vector((0, 0, .003 + LIFT)))
        u = seg(t, t2, t3)
        if kind == "heavy":
            k = sm(seg(t, t2, t2 + .4 * T / .85)); dn = cl((t - (t2 + .55 * T / .85)) / (.3 * T / .85))
            p = a.lerp(Vector((b.x, b.y, a.z + h)), k); p.z = lerp(a.z + h, b.z, dn) if dn > 0 else a.z + h * k
        elif kind == "slide":
            p = a.lerp(b, sm(u)); p.z = lerp(a.z, b.z + .10, sm(cl(u * 3))) if u < .7 else lerp(b.z + .10, b.z, sm((u - .7) / .3))
        else:
            e = smer(u) if kind == "legato" else sm(u); p = a.lerp(b, e); p.z += h * 4 * e * (1 - e)
        c.location = p
        lay = sm(cl(u * 1.4))
        c.rotation_euler = (lerp(math.pi / 2, 0 if face_up else math.pi, lay) + math.pi * flip * sm(seg(u, .3, .7)), 0, lerp(math.pi * (1 - 0), 0, lay) + math.tau * spin * u)
        return t3

    def lamps(self, x):
        """Dims (x < 1) or brightens the lamps of the plinth: the neon, the light stick, the star."""
        for d, es in self.glows: d.default_value = es * x

    def ghost(self, alpha=.4):
        """Turns this doll and its plinth see-through (build time only): own copies of the materials."""
        for o in [self.unit] + list(self.unit.children_recursive):
            if o.type not in ("MESH", "CURVE", "FONT"): continue
            for s in o.material_slots:
                if s.material is None: continue
                m = s.material.copy(); m.surface_render_method = "BLENDED"
                b = m.node_tree.nodes.get("Principled BSDF")
                if b: b.inputs["Alpha"].default_value = alpha
                s.link = "OBJECT"; s.material = m


def make(i, scale=1.0, plinth=True, parent=None):
    """City doll i (0 Miami to 7 Moscow) on its plinth, scale 1 for a doll of 2.20 (0.636 on the road)."""
    return CityDoll(i, scale, plinth, parent)


# ================================================================ the eight dolls
# Doll coordinates: the floor centre of the doll is (0, 0, 0), the front is -y, the doll's right side is +x (screen left is -x).

def _miami(d):
    c = d.city; tz = d.tz
    straw = lac("#E8C98A", .8, .1); aqua = lac("#19D3C5", .5, .3); pink = lac("#FF5FA2", .35, .6); dark = lac("#1B1B26", .1, 1)
    # a small straw sun hat with an aqua band; the crown covers the top of the head
    zb = 1.96; rb = radius(zb)
    hat = lathe(c + " hat", [(rb - .03, zb - .006), (.50, zb - .012), (.56, zb - .004), (.565, zb + .008), (.55, zb + .016), (.50, zb + .02), (rb + .03, zb + .024),
                             (rb + .03, 2.24), (rb + .005, 2.285), (.12, 2.30), (1e-4, 2.302)], tz, [straw], n=72)
    d.hat = hat; d.part("hat", hat)
    d.part("hat band", lathe(c + " hat band", [(rb + .05, zb + .06), (rb + .05, zb + .115)], tz, [aqua], n=72, smooth=False))
    # the sunglasses on the face
    g = empty(c + " sunglasses", tz); g.location = (0, -.425, HEAD_Z + .075)        # .02 of air in front of the face ball
    for s_ in (-1, 1):
        cyl(c + " lens", .11, .014, g, dark, (s_ * .12, 0, 0), 32).rotation_euler = (math.pi / 2, 0, 0)
    rod(c + " glasses bar", (-.02, -.007, .015), (.02, -.007, .015), .008, g, pink)
    d.part("sunglasses", g)
    # landmark: an Art Deco hotel front in three stepped bays, a neon wave, one palm
    L = d.land; d.place(L, *LAND[d.i])
    white = lac("#FFF7EC", .5, .3)
    for x, w, h in ((-.17, .16, .60), (0, .18, .80), (.17, .16, .60)):
        box(c + " hotel bay", w, .12, h, L, white, (x, 0, 0), .006)
        for z in (h * .45, h * .62):
            box(c + " hotel stripe", w * .96, .004, .03, L, aqua if z < h * .5 else pink, (x, -.06 - LIFT - .002 - .001, z), 0)
    for k in range(3): box(c + " hotel window", .10, .004, .05, L, lac("#19D3C5", .2, .6), (0, -.06 - LIFT - .002 - .002, .18 + k * .10), 0)
    neon = glow("#FF5FA2", 8); d.lamp(neon, 8)
    wire(c + " neon", [(-.07 + .14 * k / 16, -.072, .70 + .025 * math.sin(k / 16 * math.tau * 1.5)) for k in range(17)], .013, L, neon)
    palm = empty(c + " palm", L); palm.location = (-.36, .04, 0)
    trunk = [(.03 * math.sin(u * 2), 0, .70 * u) for u in [i / 8 for i in range(9)]]
    wire(c + " palm trunk", trunk, .03, palm, lac("#9A6B3F", .8, 0))
    leaf = lac("#1E9E5A", .6, .2)
    for k in range(6):
        a = k / 6 * math.tau; lf = slab(c + " palm leaf", [(0, -.035), (.30, -.01), (.30, .0), (0, .035)], -.004, .004, palm, leaf, trunk[-1], bev=0)
        lf.rotation_euler = (math.pi / 2, math.radians(25), a)
    # prop: the dice cup and two dice
    P = d.prop; d.place(P, *PROP[d.i])
    cup = empty(c + " dice cup", P); d.swing["cup"] = cup
    lathe(c + " cup", [(1e-4, .005), (.075, .005), (.09, .14), (.082, .14), (.068, .015), (1e-4, .015)], cup, [mats.LEATHER], n=32)
    for k, (x, y) in enumerate(((-.17, -.02), (-.10, .06))):
        dd = box(f"{c} die {k}", .05, .05, .05, P, white, (x, y, 0), .006); dd.rotation_euler = (0, 0, .4 + k)
        for px, pz in ((0, .025),) if k == 0 else ((-.012, .012), (.012, .038)):
            cyl(c + " pip", .006, .002, dd, dark, (px, -.025 - .001, pz), 10).rotation_euler = (math.pi / 2, 0, 0)


def _newyork(d):
    c = d.city; tz = d.tz
    verd = lac("#4FA89B", .6, .1); dark = lac("#1B1B26", .4, .3); brown = lac("#7A4B3A", .6, .2); cream = lac("#F3E2BD", .5, .3)
    # a cap worn backwards: the dome over the head, the visor at the back
    navy = lac("#F5C518", .45, .4); gold = mats.GOLD          # taxi yellow
    zc = 1.88; cap = lathe(c + " cap", [(radius(zc) + .025, zc), (.35, 1.98), (.33, 2.08), (.27, 2.17), (.16, 2.24), (1e-4, 2.265)], tz, [navy], n=72)
    d.hat = cap; d.part("cap", cap)
    vis = slab(c + " cap visor", [(.27 * math.cos(a / 12 * math.pi), .22 + .36 * math.sin(a / 12 * math.pi)) for a in range(13)], -.011, .011, tz, navy, (0, 0, zc + .02), (-math.pi / 2 + .12, 0, 0), .004)
    d.part("cap visor", vis)
    ball(c + " cap button", .035, cap, lac("#1C2541", .5, .3), (0, 0, 2.27))
    # the gold chain round the neck, lower at the front, with a gold disc
    ch = empty(c + " chain", tz); d.part("chain", ch)
    for k in range(30):
        a = k / 30 * math.tau; z = 1.30 - .07 * (.5 + .5 * math.cos(a)); ball(c + " chain link", .042, ch, gold, pol(radius(z) + .036, a, z))
    md = empty(c + " medallion", ch); md.location = (0, -.35, 1.22); d.swing["medallion"] = md        # .006 in front of the front link and the body
    cyl(c + " medallion disc", .07, .018, md, gold, (0, 0, 0), 32).rotation_euler = (math.pi / 2, 0, 0)
    # landmark: a brownstone with a fire escape, two water towers, the Empire State spire behind
    L = d.land; d.place(L, *LAND[d.i])
    box(c + " brownstone", .46, .13, .85, L, brown, (0, 0, 0), .006)
    for row in range(3):
        for x in (-.12, .12): box(c + " window", .09, .004, .13, L, lac("#F3D79A", .3, .2, es=.6), (x, -.065 - LIFT - .002, .18 + row * .22), 0)
    for zz in (.30, .52):
        box(c + " fire landing", .30, .10, .012, L, dark, (0, -.065 - .05 - .004 - .012, zz), 0)
    for x in (-.08, .08): rod(c + " ladder rail", (x, -.14, .30), (x, -.14, .52), .008, L, dark)
    for k in range(7): rod(c + " ladder rung", (-.08, -.14, .31 + k * .03), (.08, -.14, .31 + k * .03), .006, L, dark)
    tw = lac("#8A5A34", .7, .1)
    for x in (-.12, .10):
        for lx, ly in ((-.05, -.05), (.05, -.05), (.05, .05), (-.05, .05)): rod(c + " tower leg", (x + lx * .9, ly * .9, .85), (x + lx * .9, ly * .9, .95), .007, L, dark)
        cyl(c + " water tower", .09, .14, L, tw, (x, 0, .95), 20); cyl(c + " tower roof", .095, .06, L, tw, (x, 0, 1.09), 20, .005)
    sp = empty(c + " spire", L); sp.location = (.06, .20, 0)
    zz = 0
    for w, h in ((.18, .55), (.13, .35), (.09, .25), (.05, .15)): box(c + " spire step", w, w, h, sp, cream, (0, 0, zz), .004); zz += h
    rod(c + " needle", (0, 0, zz), (0, 0, zz + .12), .006, sp, mats.STEEL)
    # prop: the open rulebook on a stand with a marquee of 14 bulbs, a pencil; the pretzel beside it
    P = d.prop; d.place(P, *PROP[d.i])
    st = empty(c + " rulebook", P); st.location = (0, .02, .075); st.rotation_euler = (math.radians(20), 0, 0)
    for y, h in ((-.08, .03), (.08, .09)): box(c + " book stand", .30, .03, h, P, mats.WOOD, (0, y, 0), .004)
    box(c + " book cover", .36, .26, .012, st, lac("#1F2A44", .5, .3), (0, 0, 0), .003)
    pages = lac("#F3E2BD", .7, 0)
    for s in (-1, 1): box(c + " book page", .165, .24, .008, st, pages, (s * .088, 0, .012 + LIFT), .002)
    d.rules = []
    for k in range(3):
        m = glow("#FFC890", .0)
        d.rules.append(mats.dial(m, "Emission Strength"))
        box(c + " rule line", .13, .018, .002, st, m, (.088, .06 - k * .05, .02 + .002 + LIFT), 0)
        box(c + " ink line", .12, .006, .002, st, dark, (-.088, .06 - k * .05, .02 + .002 + LIFT), 0)
    rod(c + " pencil", (-.12, -.14, .006), (.04, -.15, .006), .008, P, lac("#1F2A44", .5, .3), n=6)
    d.bulbs = []
    for k in range(14):
        u = k / 14; per = 2 * (.44 + .34)
        s = u * per; x, zb = (-.22 + s, .36) if s < .44 else (.22, .36 - (s - .44)) if s < .78 else (.22 - (s - .78), .02) if s < 1.22 else (-.22, .02 + (s - 1.22))
        m = lac("#FFF1D0", .3, .3, es=.6); d.bulbs.append(mats.dial(m, "Emission Strength"))
        ball(c + " bulb", .012, P, m, (x, .12, zb + .02))
    for x in (-.22, .22): rod(c + " marquee post", (x, .12, 0), (x, .12, .39), .006, P, mats.BRASS)
    rod(c + " marquee bar", (-.22, .12, .39), (.22, .12, .39), .006, P, mats.BRASS)
    # the pretzel: a three-loop curve
    pz = empty(c + " pretzel", d.base); d.place(pz, 1.24, 102, 30); pz.location.z += .022 + .010
    pts = []
    for k in range(61):
        u = k / 60 * math.tau; x = .09 * math.sin(u) * (1 + .35 * math.cos(u)); y = .07 * (math.cos(u) - .5 * math.cos(2 * u)) - .03
        pts.append((x, y, .008 * math.sin(2 * u)))
    wire(c + " pretzel knot", pts, .022, pz, lac("#B9742E", .5, .4))
    for k in range(12):
        q = pts[k * 5]; box(c + " salt", .008, .008, .008, pz, lac("#FFFFFF", .6, 0), (q[0], q[1], q[2] + .02), 0)


def _seoul(d):
    c = d.city; tz = d.tz
    jade = lac("#3FB6A8", .35, .6); gold = mats.GOLD; red = felt("#D93A3A")
    # a small headset: a band over the head, a pad at each ear, a boom with a microphone at the mouth
    ink = lac("#F7F7F4", .35, .6); jade = lac("#1B1B26", .3, .6)
    band = [(.40 * math.sin(a / 16 * math.pi - math.pi / 2), 0, 1.66 + .60 * math.cos(a / 16 * math.pi - math.pi / 2)) for a in range(17)]
    hs = empty(c + " headset", tz); d.part("headset", hs)
    wire(c + " headset band", band, .05, hs, ink)
    for s_ in (-1, 1):
        cyl(c + " ear pad", .12, .07, hs, ink, (s_ * (HEAD_R + .005), 0, 1.66), 24).rotation_euler = (0, s_ * math.pi / 2, 0)
    boom = empty(c + " mic boom", hs); boom.location = (-(HEAD_R + .03), 0, 1.66); d.swing["mic"] = boom
    wire(c + " mic arm", [(0, 0, 0), (.02, -.14, -.03), (.10, -.30, -.08), (.24, -.39, -.11)], .016, boom, ink)
    ball(c + " mic", .05, boom, jade, (.26, -.40, -.11))
    # the light stick on the plinth
    P = d.prop; d.place(P, *PROP[d.i])
    ls = empty(c + " light stick", P); ls.location = (.12, -.03, .006); ls.rotation_euler = (0, math.radians(18), 0)
    cyl(c + " stick handle", .012, .12, ls, lac("#FFFDF7", .4, .4), (0, 0, 0), 12)
    m = glow("#3FB6A8", 3); d.lamp(m, 3); d.stick = mats.dial(m, "Emission Strength")
    ball(c + " stick ball", .045, ls, m, (0, 0, .16))
    # the coffee cup on its saucer
    cp = empty(c + " coffee", P); cp.location = (-.12, -.06, 0)
    lathe(c + " saucer", [(1e-4, 0), (.07, 0), (.075, .012), (1e-4, .008)], cp, [lac("#FFFDF7", .3, .8)], n=32)
    lathe(c + " cup", [(1e-4, .010 + LIFT), (.035, .010 + LIFT), (.045, .078), (.040, .078), (.031, .02), (1e-4, .02)], cp, [lac("#FFFDF7", .3, .8)], n=32)
    ball(c + " bean", .01, cp, lac("#5A3A22", .4, .5), (0, -.041, .05)).scale = (1, .35, 1.4)
    # a small tiered rack for four toy world tables (the tables come from worlds.py; d.tiers gives the four seats)
    # a table at scale .6 reaches .114 (its groove ring), so the seats stand .25 apart and the back tier is higher than a front table (.072)
    tr = empty(c + " tiers", P); tr.location = (0, .20, 0); d.tiers = []
    for k in range(2):
        box(c + " tier", .52, .25, .04 + k * .09, tr, mats.WOOD, (0, k * .25, 0), .004)
    for k in range(4):
        h = empty(f"{c} tier seat {k}", tr); h.location = ((k % 2 - .5) * .25, (k // 2) * .25, .04 + (k // 2) * .09 + LIFT); d.tiers.append(h)
    from . import worlds
    d.worlds = []
    for k, h in enumerate(d.tiers):
        w = worlds.World(4, f"{c} world {k + 1}", None, parent=h); w.e.scale = (.6, .6, .6); state.HIDDEN.discard(w.e.name); d.worlds.append(w)
    # landmark: the N Seoul Tower on its hill, and a palace gate roof
    L = d.land; d.place(L, *LAND[d.i])
    lathe(c + " hill", [(1e-4, 0), (.20, 0), (.15, .10), (.06, .22), (1e-4, .25)], L, [lac("#2E7D5B", .8, 0)], n=40).location = (.12, .02, .003)
    white = lac("#FFFDF7", .4, .4)
    cyl(c + " mast", .02, .85, L, white, (.12, .02, .25), 16)
    lathe(c + " pod", [(.02, 0), (.07, .02), (.07, .08), (.02, .10)], L, [white], n=32).location = (.12, .02, .90)
    cyl(c + " needle", .008, .20, L, mats.STEEL, (.12, .02, 1.10), 8, .002)
    navy = lac("#22305A", .5, .4)
    for k in range(2):
        z0 = .26 + k * .14; w = .40 - k * .10
        slab(c + " gate roof", [(-w / 2 - .03, .03), (-w / 2 + .03, 0), (w / 2 - .03, 0), (w / 2 + .03, .03), (w / 2 - .04, .05), (-w / 2 + .04, .05)], -.10, .10, L, navy, (-.18, 0, z0))
        box(c + " gate eave", w, .004, .015, L, lac("#D93A3A", .4, .4), (-.18, -.10 - LIFT - .002, z0), 0)
    for x in (-.31, -.05): box(c + " gate post", .04, .04, .26, L, lac("#D93A3A", .4, .4), (x, 0, 0), .004)
    box(c + " gate beam", .34, .06, .04, L, lac("#3FB6A8", .4, .4), (-.18, 0, .225), .004)


def _madrid(d):
    c = d.city; tz = d.tz
    red = lac("#D7263D", .45, .4); black = lac("#17141A", .4, .5); dotm = lac("#FFF8F0", .5, .3)
    d.flounces = []
    d.fan_open = 1.0
    # the montera of the matador: a black cap with a lobe at each side, and a red rose at the ear
    zc = 1.88; mon = lathe(c + " montera", [(radius(zc) + .025, zc), (.36, 1.97), (.34, 2.08), (.25, 2.20), (1e-4, 2.26)], tz, [black], n=72)
    d.hat = mon; d.part("montera", mon)
    for s_ in (-1, 1):
        lb = ball(c + " montera lobe", .19, mon, black, (s_ * .40, .02, 2.03)); lb.scale = (1.45, .55, .42)     # long flat side lobes, low: a montera, not two round ears
        ball(c + " montera pom", .06, mon, black, (s_ * .64, .02, 1.98))
    d.part("rose", ball(c + " rose", .11, mon, lac("#E8203A", .9, 0), (.26, -.30, 2.06)))
    # the fan on a small foot
    P_ = d.prop; d.place(P_, *PROP[d.i])
    fan = empty(c + " fan", P_); box(c + " fan foot", .12, .08, .04, fan, black, (0, 0, 0), .006)
    piv = empty(c + " fan pivot", fan); piv.location = (0, -.045, .06); d.fan, d.ribs = piv, []
    leaf = lac("#D7263D", .5, .3)
    for k in range(11):
        # the ribs lie one behind the other (0.0045 apart), so that no two faces share a plane at the pivot
        r = empty(f"{c} fan rib {k}", piv); r.location = (0, (k - 5) * .0045, 0); box(c + " rib", .02, .004, .30, r, black, (0, 0, 0), .001)
        box(c + " fan leaf", .05, .002, .16, r, leaf, (0, -.002 - LIFT - .001, .13), 0); d.ribs.append(r)
    _fan_set(d, 1.0)
    # the string of eight paper firecrackers on a fuse
    fs = empty(c + " firecrackers", d.base); d.place(fs, 1.22, -76); d.crackers = []
    fuse = [(-.25 + .5 * k / 20, .04 * math.sin(k / 20 * math.tau), .012) for k in range(21)]
    wire(c + " fuse", fuse, .006, fs, lac("#8A6A3A", .8, 0))
    for k in range(8):
        q = fuse[1 + k * 2 + (k // 2)]; e = empty(f"{c} cracker {k}", fs); e.location = (q[0], q[1], .0)
        cyl(c + " cracker paper", .012, .05, e, lac("#D7263D", .5, .2), (0, 0, .0), 12)
        cyl(c + " cracker cap", .013, .006, e, mats.GOLD, (0, 0, .0515), 12)   # .0015 over the paper: no shared plane
        d.crackers.append(e)
    # landmark: the Puerta de Alcala, with a border of four tiles on the plinth rim
    L = d.land; d.place(L, *LAND[d.i])
    stone = lac("#D8CDBB", .7, .1)
    box(c + " gate block", .70, .14, .42, L, stone, (0, 0, 0), .006)
    box(c + " cornice", .74, .17, .03, L, stone, (0, 0, .42), .006)
    slab(c + " crest", [(-.12, 0), (.12, 0), (.06, .08), (-.06, .08)], -.03, .03, L, stone, (0, 0, .45))
    dark = lac("#3A3228", .7, 0)
    for x in (-.14, 0, .14):
        P2 = [(-.07, 0)] + [(.07 * math.cos(a / 12 * math.pi), .18 + .07 * math.sin(a / 12 * math.pi)) for a in range(13)][::-1] + [(.07, 0)]
        P2 = [(-.07, 0), (.07, 0)] + [(.07 * math.cos(a / 12 * math.pi), .18 + .07 * math.sin(a / 12 * math.pi)) for a in range(13)]
        slab(c + " arch", P2, -.071 - LIFT, -.065, L, dark, (x, 0, .0), bev=0)
    for x in (-.29, .29): box(c + " side gate", .07, .004, .16, L, dark, (x, -.07 - LIFT - .002, 0), 0)
    for k in range(4):
        a = math.radians((-40, -31, 31, 40)[k]); t = box(c + " tile", .14, .006, .07, d.base, lac("#2F6DB5" if k % 2 else "#FFF8F0", .3, .8), pol(PR + .003 + LIFT, a, PH / 2 - .035), 0)
        t.rotation_euler = (0, 0, a)



def _normal(z):
    """The outward normal (nr, nz) of the doll outline at height z."""
    dr = (radius(z + .01) - radius(z - .01)) / .02; n = math.hypot(1.0, dr)
    return 1.0 / n, -dr / n


def _hairline(a):
    """The lower edge of the periwig at angle a (degrees from the front, d): a round arc over the face (z 1.90 at the middle, the face
    ball ends at 1.86), down past the temples to 1.50 from 64 degrees (the hair goes under the two rolls) and to 1.36 at the nape."""
    d = math.degrees(abs(math.atan2(math.sin(a), math.cos(a))))
    if d < 64: return 1.90 - .04 * sm(d / 30) - .36 * sm((d - 22) / 42)
    if d < 130: return 1.50
    return 1.50 - .14 * sm((d - 130) / 50)


def _head_t(c, d):
    """The distance from the point c along the unit ray d to the doll outline (bisection; c is inside the head)."""
    lo, hi = 0.0, 1.0
    for _ in range(30):
        t = (lo + hi) / 2; p = c + d * t
        if math.hypot(p.x, p.y) < radius(p.z) and p.z < _PROF[-1][0]: lo = t
        else: hi = t
    return lo


WIG_ZC, WIG_R, WIG_UP, WIG_LO = 1.90, .47, .47, .30       # the bell of the periwig: widest (.47) at z 1.90, top at 2.37, into the head at 1.62
# the soft lumps of the periwig: (angle from the top, azimuth, height, width), all in radians
WIG_PUFF = [(.62, 0, .042, .34), (.16, .4, .040, .30), (.42, 1.0, .046, .30), (.42, -1.0, .046, .30), (.50, 2.1, .042, .32), (.50, -2.1, .042, .32),
            (.42, math.pi, .042, .34), (.92, 1.3, .040, .30), (.92, -1.3, .040, .30), (1.02, 2.2, .038, .32), (1.02, -2.2, .038, .32), (1.10, math.pi, .034, .36)]


def _bell(p, front):
    """True when p is inside the bell; the front of the bell is closer to the head (front 1 at the middle of the face)."""
    dz = p.z - WIG_ZC; rz = WIG_UP if dz > 0 else WIG_LO
    if abs(dz) >= rz: return False
    return math.hypot(p.x, p.y + .03) < WIG_R * (1 - .16 * front) * math.sqrt(1 - (dz / rz) ** 2)


def _wig(name, parent, m, NP=128, NV=44):
    """The periwig shell, made along rays from a centre C in the head. Its outer face is the bell (.47 wide at z 1.90, wider than the
    head, with a round top at 2.37) or a thin layer of hair on the head, whichever is further out. Near the hairline it thins to .004,
    so that the hair comes down onto the head and has no ledge. Twelve soft lumps and low waves are on it. A solidify of .03 inward gives
    it a body that stays inside the head at the edge."""
    C = Vector((0, .03, 1.70))
    V, F = [], []
    puffs = [(Vector((math.sin(t) * math.sin(f), -math.sin(t) * math.cos(f), math.cos(t))), h, w) for t, f, h, w in WIG_PUFF]
    for i in range(NP):
        a = i / NP * math.tau; zl = _hairline(a)
        e = pol(radius(zl), a, zl) - C; th_e = math.atan2(math.hypot(e.x, e.y), e.z)
        aa = a if a < math.pi else a - math.tau; front = math.exp(-aa * aa / .5)
        band = .10 + .22 * front + .06 * sm((abs(aa) - 2.2) / .6)        # the thin band at the hairline: long over the face, short at the rolls
        phi = math.atan2(e.x, -e.y)
        for j in range(NV):
            v = j / (NV - 1); th = th_e * (1 - v) + .03 * v
            d = Vector((math.sin(th) * math.sin(phi), -math.sin(th) * math.cos(phi), math.cos(th)))
            th_ = _head_t(C, d)
            lo, hi = th_, 1.2                                  # the bell along the ray (C is inside it)
            for _ in range(24):
                t = (lo + hi) / 2
                if _bell(C + d * t, front): lo = t
                else: hi = t
            full = max(.016, lo - th_)
            lump = sum(h * math.exp(-(1 - max(-1.0, min(1.0, d.dot(u)))) * 2 / (w * w)) for u, h, w in puffs)
            wave = (.010 * math.sin(16 * th + 1.3 * math.sin(3 * phi)) * (1 - front) + .0025 * math.sin(22 * phi + 9 * th)) * sm(th / .6)    # none at the pole
            k = sm(min(1.0, v / band))
            V.append(C + d * (th_ + lerp(.004, full + lump + wave, k)))
    top = len(V); V.append(sum((V[i * NV + NV - 1] for i in range(NP)), Vector()) / NP + Vector((0, 0, .004)))
    for i in range(NP):
        k = (i + 1) % NP
        for j in range(NV - 1): F.append((i * NV + j, k * NV + j, k * NV + j + 1, i * NV + j + 1))
        F.append((i * NV + NV - 1, k * NV + NV - 1, top))
    me = D.meshes.new(name); me.from_pydata([tuple(p) for p in V], [], F); me.polygons.foreach_set("use_smooth", [True] * len(F))
    _outward(me)
    o = obj(name, me, parent, [m]); sd = o.modifiers.new("body", "SOLIDIFY"); sd.thickness = .03; sd.offset = -1.0
    return o


def _vienna(d):
    c = d.city; tz = d.tz
    # the powdered periwig of a Mozart portrait (Alex, 2026-12-21): a soft lumpy white top clearly wider than the head, down to just
    # above the face; two large rolls at each side at ear height that follow the head and touch it; a short queue with a black bow at the back
    from .transformer import tube_mesh
    pw = lac("#D6D3CD", .95, 0); groove = lac("#A9A39A", .95, 0); black = lac("#141216", .22, .4)    # matte warm grey-white, not the cream lacquer
    wig = _wig(c + " wig", tz, pw); d.hat = wig; d.part("wig", wig)
    for s_ in (-1, 1):
        for z, rr in ((1.700, .090), (1.535, .086)):     # two large rolls at each side at ear height, sunk into the hair, round ends
            nr, nz = _normal(z); pts = []
            for k in range(19):
                a = s_ * math.radians(56 + 72 * k / 18)
                pts.append(pol(radius(z) + .012 + .62 * rr * nr, a, z + .62 * rr * nz))
            me = tube_mesh(c + " wig roll", pts, rr, 24, cap=True); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); obj(c + " wig roll", me, tz, [pw])
            for q_ in (pts[0], pts[-1]): ball(c + " wig roll end", rr, tz, pw, q_)
            # the curl on the front end: a grey spiral groove in the round end, so that the roll reads as rolled hair
            tg = (pts[1] - pts[0]).normalized(); cu = empty(c + " wig curl", tz); cu.location = pts[0] - tg * rr * .86
            cu.rotation_euler = tg.to_track_quat("Z", "Y").to_euler()
            torus(c + " wig curl", rr * .55, rr * .12, cu, groove, n=24)
            torus(c + " wig curl", rr * .22, rr * .10, cu, groove, (0, 0, -.02 * rr), n=16)
    # the short queue: a tail of hair down the nape from under the bow, with a round tip
    q = empty(c + " queue", tz); d.part("queue", q)
    qp = [pol(radius(z) + .05, math.pi, z) for z in (1.42, 1.34, 1.26, 1.19, 1.13)]
    me = tube_mesh(c + " queue hair", qp, .056, 18, cap=True); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); obj(c + " queue hair", me, q, [pw])
    ball(c + " queue tip", .056, q, pw, qp[-1])
    # the black ribbon bow at the top of the queue: a knot, two open loops out to the sides and two tails that hang down; local -y is out
    bw = empty(c + " bow", q); bw.location = pol(radius(1.42) + .11, math.pi, 1.42); bw.rotation_euler = (0, 0, math.pi)
    ball(c + " bow knot", .052, bw, black).scale = (1, .75, 1.1)
    for s_ in (-1, 1):
        lp = empty(c + " bow loop", bw); lp.location = (s_ * .165, .01, .035); lp.rotation_euler = (math.pi / 2, s_ * math.radians(-24), 0); lp.scale = (1.0, .62, 1.0)
        torus(c + " bow loop", .10, .042, lp, black, n=40, rz=.018)
        tl = ball(c + " bow tail", .085, bw, black, (s_ * .06, .005, -.11)); tl.scale = (.45, .16, 1.25); tl.rotation_euler = (0, s_ * math.radians(-20), 0)
    # the baton on its small stand at the doll's right
    P = d.prop; d.place(P, *PROP[d.i])
    stand = lac("#3A2A22", .4, .6)
    cyl(c + " baton stand", .012, .50, P, stand, (0, 0, 0), 12); cyl(c + " stand foot", .07, .02, P, stand, (0, 0, 0), 24)
    bt = empty(c + " baton", P); bt.location = (0, 0, .52); d.baton = bt
    ball(c + " baton grip", .03, bt, lac("#B88A55", .6, .2)).scale = (1, 1, 1.4)
    cyl(c + " baton rod", .010, .30, bt, lac("#FFFFFF", .3, .6), (0, 0, .03), 10, .005)
    # the music stand with the notebook seat and the powder horn
    ms = empty(c + " music stand", P); ms.location = (-.25, .05, 0)
    cyl(c + " music pole", .01, .55, ms, black, (0, 0, 0), 10)
    desk = box(c + " music desk", .30, .015, .20, ms, black, (0, 0, .50), .004); desk.rotation_euler = (math.radians(-20), 0, 0)
    d.page_seat = empty(c + " page seat", desk); d.page_seat.location = (0, -.0075 - LIFT, .10)
    hn = [(.10 * math.sin(u * 1.4), 0, -.14 * u) for u in [k / 8 for k in range(9)]]
    horn = empty(c + " powder horn", ms); horn.location = (.12, -.03, .48)
    wire(c + " horn", hn, .018, horn, lac("#3A2A22", .5, .4))
    # landmark: the Riesenrad and the patterned roof of St. Stephen's behind it
    L = d.land; d.place(L, *LAND[d.i])
    wine = lac("#7B1E3B", .5, .4); cream = lac("#EFE3C2", .5, .3)
    hub = Vector((0, 0, .50))
    for s in (-1, 1):
        for y in (-.06, .06): rod(c + " wheel leg", (s * .25, y, .014), (0, y, .50), .012, L, wine)
    wh = empty(c + " wheel", L); wh.location = hub; d.wheel = wh
    for y in (-.035, .035): ring(c + " wheel rim", .40, .008, wh, wine, (0, y, 0), (math.pi / 2, 0, 0), n=64)
    for k in range(12):
        a = k / 12 * math.tau; p = Vector((.40 * math.sin(a), 0, .40 * math.cos(a)))
        rod(c + " spoke", (0, 0, 0), tuple(p), .004, wh, cream, 6)
        cab = empty(c + " cabin", wh); cab.location = p; d.cabins = getattr(d, "cabins", []) + [cab]
        box(c + " cabin box", .07, .05, .05, cab, wine, (0, 0, -.075), .004); box(c + " cabin roof", .075, .055, .012, cab, cream, (0, 0, -.025), .003)
    slab(c + " cathedral roof", [(-.22, 0), (.22, 0), (0, .48)], .14, .34, L, lac("#2E6B4F", .5, .4), (0, 0, 0))


def _warsaw(d):
    c = d.city; tz = d.tz
    # the flower wreath on the head, with ribbons down the back
    wr = empty(c + " wreath", tz); wr.location = (0, 0, 2.02); d.hat = wr; d.part("wreath", wr)
    torus(c + " wreath ring", radius(1.99) + .05, .05, wr, lac("#2E8B57", .7, .1), n=72, rz=.05)     # .10 high: G10 does not take it for a flat thing at a small scale
    cols = ["#D9292F", "#FFD23F", "#FFFDF8", "#7A3E9D"]
    for k in range(14):
        a = k / 14 * math.tau; ball(c + " flower", .09, wr, lac(cols[k % 4], .6, .3), pol(radius(2.02) + .06, a, .035))
    d.ribbons = []
    rc = ["#D9292F", "#FFD23F", "#2E8B57", "#7A3E9D", "#FFFDF8"]
    for k in range(5):
        a = math.pi + math.radians(-60 + k * 30); z = 1.98
        h = empty(c + " ribbon", tz); h.location = pol(HEAD_R + .06, a, z); h.rotation_euler = (0, 0, a); d.ribbons.append(h)
        box(c + " ribbon strip", .07, .004, .56, h, felt(rc[k]), (0, 0, -.56), 0)
    # the toy piano at the right front, with five white keys and four black keys, and the brass arm on its fallboard
    P = d.prop; d.place(P, *PROP[d.i])
    blk = lac("#141012", .2, 1)
    box(c + " piano case", .50, .18, .22, P, blk, (0, .02, 0), .006)
    box(c + " piano top", .50, .10, .08, P, blk, (0, .06, .22), .006)
    box(c + " gold line", .50, .004, .01, P, mats.GOLD, (0, -.07 - LIFT - .002, .15), 0)
    d.keys, d.stands = [], []
    from . import worlds
    for k in range(5):
        h = empty(f"{c} key {k}", P); h.location = ((k - 2) * .09, -.06, .22); d.keys.append(h)
        box(c + " white key", .085, .14, .02, h, lac("#FFFDF8", .3, .6), (0, -.02, 0), .003)
        d.key_seat = getattr(d, "key_seat", []) + [h]
        # a stand of worlds.py at scale .40 on each white key (.08 wide on a key of .085): it rides the key down
        st = worlds.Stand(k + 1, (None,), f"{c} stand {k + 1}", h); st.e.location = (0, -.03, .02 + LIFT); st.e.scale = (.4, .4, .4)
        state.HIDDEN.discard(st.e.name); d.stands.append(st)
    for k in range(4): box(c + " black key", .04, .08, .02, P, blk, ((k - 1.5) * .09, .0, .24 + LIFT), .003)
    box(c + " fallboard", .50, .03, .03, P, blk, (0, .055, .30), .004)
    # landmark: the Palace of Culture as a stepped tower, the spire, three Old Town houses in front
    L = d.land; d.place(L, *LAND[d.i])
    sand = lac("#CDBB9A", .7, .1); z = 0
    for w, h in ((.30, .42), (.22, .26), (.15, .18), (.09, .12)):
        box(c + " palace step", w, w * .7, h, L, sand, (0, .05, z), .004); z += h
        if w == .30:
            for sx in (-1, 1):
                for sy in (-1, 1): cyl(c + " turret", .025, .08, L, sand, (sx * .13, .05 + sy * .09, h), 12, .004)
    cyl(c + " spire", .02, .25, L, sand, (0, .05, z), 12, .002)
    for k, col in enumerate(("#D7A64A", "#E08C6C", "#9CC8A8")):
        x = -.22 + k * .11
        box(c + " house", .10, .08, .26, L, lac(col, .6, .2), (x, -.17, 0), .004)
        slab(c + " house roof", [(-.05, 0), (.05, 0), (0, .07)], -.04, .04, L, lac("#8A3B2E", .6, .2), (x, -.17, .26))


def _petersburg(d):
    c = d.city; tz = d.tz
    steel = mat(c + " steel", hexc("#AEB6C2"), 1, .3)
    # the knight's helm: a pointed steel cap over the head and a nasal bar
    hz = 1.76; prof = [(.41 * (1 - u) ** .4 + 1e-4, hz + .52 * u) for u in [k / 16 for k in range(17)]]      # .03 clear of the head everywhere
    helm = lathe(c + " helm", [(.395, hz - .02)] + prof, tz, [steel], n=72); d.hat = helm; d.part("helm", helm)
    nb = box(c + " nasal bar", .085, .03, .24, tz, mats.GOLD, (0, -.432, 1.60), .008); d.part("nasal bar", nb)      # in front of the face ball (it reaches y -.41)
    # landmark: the Church of the Savior on Spilled Blood, five onion domes, and a drawbridge leaf in front
    L = d.land; d.place(L, *LAND[d.i])
    brick = lac("#9C3B2E", .7, .1); white = lac("#F7F7FA", .5, .3); teal = lac("#1E8C8C", .4, .5)
    box(c + " church", .34, .16, .50, L, brick, (0, 0, 0), .006)
    for z in (.16, .34): box(c + " church trim", .345, .165, .02, L, white, (0, 0, z), .003)
    box(c + " church trim teal", .345, .165, .02, L, teal, (0, 0, .46), .003)      # its top stays .02 under the roof of the church (G10)
    from .town import onion
    dm = [(0, 0, .07, mats.striped(c + " blue dome", hexc("#1F4E9A"), hexc("#F7F7FA"), 10, 3), .75),
          (-.12, -.03, .045, mats.S_TG, .62), (.12, -.03, .045, mats.S_GG, .62), (-.10, .05, .04, mats.S_GD, .58), (.10, .05, .04, mats.GOLD, .58)]
    for x, y, r, m, top in dm:
        e = empty(c + " dome", L); e.location = (x, y, 0)
        h = top - .50 - 2.9 * r
        cyl(c + " drum", r * .65, max(.02, h), e, white, (0, 0, .50), 16)
        onion(e, .50 + max(.02, h), r, m, air=d.air)
    br = empty(c + " drawbridge", d.base); d.place(br, 1.14, -80, 0)
    hinge = empty(c + " bridge leaf", br); hinge.location = (-.15, 0, 0); d.bridge = hinge
    box(c + " bridge deck", .30, .10, .02, hinge, lac("#5A4A3A", .7, .1), (.15, 0, 0), .003)
    for x in (.05, .25): cyl(c + " lamp post", .005, .10, hinge, lac("#1B1B26", .4, .3), (x, .045, .02), 8); ball(c + " lamp", .012, hinge, glow("#FFE6A8", 3), (x, .045, .125))
    # the prop: octogen's double chess clock of solver.py at the right front, its faces to the front; d.clock is the Clock (hands, buttons, wheels)
    from .solver import Clock
    P = d.prop; d.place(P, *PROP[d.i])
    ck = Clock(key=f"{c} double clock", size=.8, air=d.air / .8); ck.e.parent = P; ck.e.location = (0, 0, 0); ck.e.rotation_euler = (0, 0, 0)
    state.HIDDEN.discard(ck.e.name); d.clock = ck


def _moscow(d):
    c = d.city; tz = d.tz
    # the onion dome of a church on the head, gold, and a red star with a glow on the chest
    gold = mats.GOLD; zd = 1.95
    dome = lathe(c + " dome", smooth_prof([(radius(zd) + .02, zd), (.31, 2.05), (.33, 2.16), (.27, 2.30), (.14, 2.42), (.04, 2.52), (.02, 2.60), (1e-4, 2.64)], 4), tz, [gold], n=72)
    d.hat = dome; d.part("dome", dome)
    ball(c + " dome tip", .04, dome, gold, (0, 0, 2.66))
    ruby = lac("#E0182D", .1, 1, es=.25); d.lamp(ruby, .25); d.star = mats.dial(ruby, "Emission Strength")
    zs = 1.30; st = empty(c + " star", tz); st.location = (0, -.312, zs)       # the body is .305 at the star's foot (z 1.19): it stands in front; d.part("star", st)
    slab(c + " star face", star_pts(.105), -.012, .0, st, ruby, (0, -.010, 0), bev=.002)
    slab(c + " star edge", star_pts(.115), -.006, .004, st, gold, (0, 0, 0), bev=.001)
    # landmark: the Spasskaya Tower with its clock, the green tent spire, the red star; two wall pieces and two striped domes
    L = d.land; d.place(L, *LAND[d.i])
    brick = lac("#A32A22", .7, .1); white = lac("#FFF9F0", .5, .2)
    box(c + " tower shaft", .20, .20, .55, L, brick, (0, 0, 0), .004)
    for z in (.20, .54): box(c + " tower trim", .205, .205, .02, L, white, (0, 0, z), .002)
    box(c + " clock stage", .18, .18, .18, L, brick, (0, 0, .56), .004)
    cf = cyl(c + " clock face", .07, .006, L, lac("#141012", .3, .6), (0, -.09 - .006 - LIFT, .65), 32); cf.rotation_euler = (-math.pi / 2, 0, 0)
    d.hands = []
    for k, (ln, w) in enumerate(((.06, .008), (.04, .01))):
        h = empty(f"{c} clock hand {k}", L); h.location = (0, -.099 - LIFT - .001 - k * .003, .65); d.hands.append(h)
        box(c + " hand", w, .002, ln, h, mats.GOLD, (0, 0, 0), 0)
    lathe(c + " octagon", [(.08, 0), (.08, .12), (1e-4, .12)], L, [white], n=8, smooth=False).location = (0, 0, .74)
    cyl(c + " tent spire", .08, .35, L, lac("#1F7A4D", .4, .4), (0, 0, .86), 8, .006)
    sm_ = glow("#E0182D", 2); d.lamp(sm_, 2)
    slab(c + " tower star", star_pts(.05), -.008, .008, L, sm_, (0, 0, 1.25), bev=.001)
    for s in (-1, 1):
        for k in range(1):
            box(c + " red wall", .16, .07, .20, L, brick, (s * .20, .02, 0), .004)
            for m in range(3): slab(c + " merlon", [(-.018, 0), (.018, 0), (.018, .05), (.006, .035), (-.006, .035), (-.018, .05)], -.03, .03, L, brick, (s * .20 + (m - 1) * .05, .02, .20))
    from .town import onion
    for x, m in ((-.13, mats.S_RC), (.13, mats.S_GG)):
        e = empty(c + " dome", L); e.location = (x, .18, 0); cyl(c + " drum", .035, .55, e, white, (0, 0, 0), 16); onion(e, .55, .05, m, air=d.air)
    # the measuring stick on a red velvet cushion
    P = d.prop; d.place(P, *PROP[d.i])
    box(c + " cushion", .50, .10, .03, P, felt("#7A0E1E"), (0, 0, 0), .012)
    d.stick_seat = empty(c + " stick seat", P); d.stick_seat.location = (0, 0, .03 + LIFT)
    box(c + " stick", .46, .05, .02, d.stick_seat, mats.BRASS, (0, 0, 0), .003)
    # the string of small gold bells along the plinth rim
    for k in range(9):
        a = math.radians((-62, -50, -38, -26, 26, 38, 50, 62, 180)[k]); ball(c + " bell", .018, d.base, mats.GOLD, pol(PR + .022, a, PH * .45))


BUILD = [_miami, _newyork, _seoul, _madrid, _vienna, _warsaw, _petersburg, _moscow]


# ================================================================ the idles and the gestures (pure in t)
def _i_miami(d, t, w):
    d.add(roll=math.radians(3) * w * math.sin(t / 2.4 * math.tau))


def _i_newyork(d, t, w):
    k = math.floor(t / 3); ph = t - 3 * k; yaws = [0, 5, -5, 3, -4]
    y0, y1 = yaws[k % 5], yaws[(k + 1) % 5]; d.add(yaw=math.radians(lerp(y0, y1, sm(seg(ph, 2.4, 3.0)))) * w)
    d.swing["medallion"].rotation_euler = (0, math.radians(12) * w * math.sin(t * 1.3), 0)        # it turns in its own plane: nothing comes near


def _i_seoul(d, t, w):
    b = t * 2; x = b % 2; d.add(z=.015 * w * math.sin(math.pi * cl(x)) if x < 1 else 0)


def _i_madrid(d, t, w):
    d.add(pitch=math.radians(-3) * w)


def _i_vienna(d, t, w):
    d.add(sq=1 + .015 * w * (.5 - .5 * math.cos(t / 4 * math.tau)))
    x = (t % 2) / 2; b = [(0, -40), (-35, 0), (35, 0), (0, 40)][int(x * 4) % 4]
    if d.baton: d.baton.rotation_euler = (math.radians(b[1] * .4 * w), math.radians(b[0] * .4 * w), 0)


def _i_warsaw(d, t, w):
    for k, r in enumerate(d.ribbons): r.rotation_euler = (math.radians(8) * w * math.sin(t * 1.6 + k * .7), 0, r.rotation_euler[2])
    x = t % 3; k = int(t // 3) % 5
    if d.keys: d.keys[k].location.z = .22 - .006 * w * math.sin(math.pi * seg(x, 0, .3))


def _i_petersburg(d, t, w):
    x = t % 4; u = math.sin(math.pi * seg(x, 1.0, 3.0)); d.add(yaw=math.radians(90) * w * sm(u))


def _i_moscow(d, t, w):
    s = math.sin(t / 4 * math.tau); d.add(roll=math.radians(2) * w * s)
    d.star.default_value = .25 * (.6 + .4 * abs(s))


IDLE = [_i_miami, _i_newyork, _i_seoul, _i_madrid, _i_vienna, _i_warsaw, _i_petersburg, _i_moscow]


def _g_miami(d, t, t0):
    u = seg(t, t0, t0 + .5); d.add(yaw=math.radians(10) * math.sin(u * 3 * math.tau), z=0)


def _g_newyork(d, t, t0): d.tilt(t, t0, 6, 0, .12, .12)


def _g_seoul(d, t, t0):
    d.add(yaw=math.radians(45) * sm(seg(t, t0, t0 + .2)) * (1 - sm(seg(t, t0 + .35, t0 + .55))))


def _g_madrid(d, t, t0):
    d.spin(t, t0, 1); x = t - t0 - .6
    if x > 0: d.add(sq=1 - .1 * math.exp(-x * 9) * math.cos(x * 20))
    d.fan_set(outb(seg(t, t0 + .7, t0 + .9)))


def _g_vienna(d, t, t0):
    d.bow(t, t0); x = t - t0 - .9
    if x > 0 and d.baton: d.baton.rotation_euler = (math.radians(35) * abs(math.sin(math.pi * cl(x / .5) * 2)), 0, 0)


def _g_warsaw(d, t, t0):
    u = seg(t, t0, t0 + .4); d.add(yaw=math.radians(12) * math.sin(math.pi * u))
    for k, h in enumerate(d.keys): h.location.z = .22 - .012 * math.sin(math.pi * seg(u, k * .16, k * .16 + .36))


def _g_petersburg(d, t, t0): d.tilt(t, t0, 10, 0, .25, .25)


def _g_moscow(d, t, t0): d.open(t, t0, close=t0 + 1.6)


GESTURE = [_g_miami, _g_newyork, _g_seoul, _g_madrid, _g_vienna, _g_warsaw, _g_petersburg, _g_moscow]


def _fan_set(d, u):
    """Madrid's fan: u 0 closed, 1 open over 150 degrees."""
    for k, r in enumerate(d.ribs): r.rotation_euler = (0, math.radians((k - 5) * 15) * u, 0)


CityDoll.fan_set = _fan_set
