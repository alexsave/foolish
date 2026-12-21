"""Cards: the meshes, the hero card with its four studs, the swarm and the stacks. Lifted from the short cut."""
import math

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

from . import mats, state
from .ease import lerp
from .mesh import box, empty, lathe_mesh, obj
from .mats import hexc, mat
from .rng import nrng
from .world import RIG

D = bpy.data
RANKS = "6789TJQKA"
SUITS = "SHDC"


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


def index(c):
    """"AH" or "10S" as (rank, suit) of the atlas."""
    return RANKS.index(c[:-1].replace("10", "T")), SUITS.index(c[-1])


class Card:
    """A card that flies. Set its place with kit.face() or put()."""
    def __init__(self, key, mesh, materials, flyer=True):
        self.key = key
        self.e = state.hidden(obj(key, mesh, RIG, materials)); self.e.rotation_mode = "QUATERNION"
        self.mid = Vector((0, 0, 0)); state.name(key, self.e)
        if flyer: state.FLYERS.append(self.e)

    def put(self, p, rot=(0, 0, 0), s=1.0, show=True):
        self.e.location = p; self.e.rotation_quaternion = Euler(rot).to_quaternion(); self.e.scale = (max(s, 1e-3),) * 3
        state.vis(self.e, show and s > 2e-3)


class Hero(Card):
    """The ace of hearts with four gold studs on its long edge. A lit stud is a job that is done."""
    W, H = .46, .63

    def __init__(self):
        super().__init__("hero", card_mesh(self.W, self.H, .012, full=True, back=2), [mats.FACE, mats.EDGE, mats.BACK])
        self.stud = []
        for i in range(4):
            m = mat(f"stud{i}", (.12, .07, .02), 1, .3, emit=(1, .62, .12), es=0)
            prof = [(1e-4, -.014), (.017, -.014), (.022, -.009), (.022, .009), (.017, .014), (1e-4, .014)]
            rim = obj("studrim", lathe_mesh("studrim", [(.021, -.011), (.028, -.011), (.030, 0), (.028, .011), (.021, .011)], 20), self.e, [mats.GOLD], (self.W / 2, .195 - i * .13, 0))
            obj("stud", lathe_mesh("stud", prof, 20), self.e, [m], rim.location)
            self.stud.append(mats.dial(m)); 

    def studs(self, lit):
        """lit is a count (2.5 lights two and a half), or four values from 0 to 1."""
        if isinstance(lit, (int, float)): lit = [min(1, max(0, lit - i)) for i in range(4)]
        for d, x in zip(self.stud, lit): d.default_value = 9 * x


def small(c, w=.17, h=.232, d=.006, cache={}):
    """The mesh of a small card: "AH", or None for a back."""
    if (c, w) not in cache:
        r, s = index(c) if c else (0, 0)
        me = card_mesh(w, h, d, r, s, full=c is None, back=2, nc=4)
        for m in (mats.ATLAS if c else mats.BACK, mats.EDGE, mats.BACK): me.materials.append(m)
        cache[c, w] = me
    return cache[c, w]


# ---------------------------------------------------------------- flat things on a surface (RULES_FOR_BUILDERS: no z-fighting, gate G10)
GAP = .003          # a flat object sits this far over the surface under it, and each layer of a stack adds this again
FAR_GAP = .006      # the same for an object that the camera sees from far away (depth precision falls with distance)
FAN_STEP = .002     # between two cards of one fan mesh (the cards of one object do not fight in G10, but they do on screen)


def world_of(o):
    """The world matrix of o from its own values, so that it is correct in build() before Blender updates matrix_world."""
    m = Matrix.Identity(4) if o.parent is None else world_of(o.parent) @ o.matrix_parent_inverse
    return m @ o.matrix_basis


def _corners(o):
    """Points of o in its own frame: the vertices of a mesh, else the corners of its box."""
    if o.type == "MESH" and len(o.data.vertices):
        a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a); return a.reshape(-1, 3)
    return np.array(o.bound_box, np.float32)


def top(surface, frame=None):
    """The highest z of surface (with the meshes under it) in the frame `frame`, a world matrix (None: the world). A flat top is assumed."""
    inv = np.array(frame.inverted()) if frame is not None else np.eye(4)
    best = -math.inf
    for x in [surface] + list(surface.children_recursive):
        if x.type not in ("MESH", "FONT", "CURVE"): continue
        m = inv @ np.array(world_of(x)); p = _corners(x) @ m[:3, :3].T + m[:3, 3]; best = max(best, float(p[:, 2].max()))
    if best == -math.inf: raise ValueError(f"lay: {surface.name} has no mesh")
    return best


def lay(o, surface, layer=0, gap=GAP):
    """Puts the flat object o so that its lowest point is gap * (layer + 1) over the top of surface: layer 0 is the first card on the table,
    layer 1 the card on it, and so on. Use gap=FAR_GAP for a thing seen from far. Only o.location.z changes, in the frame of o's parent, which must
    have z up. Returns the new o.location.z, so that a pose can move o in x and y and keep this height."""
    pf = (world_of(o.parent) @ o.matrix_parent_inverse) if o.parent else Matrix.Identity(4)
    b = np.array(o.matrix_basis); low = float((_corners(o) @ b[:3, :3].T)[:, 2].min()) if o.type in ("MESH", "FONT", "CURVE") else 0.0
    o.location.z = top(surface, pf) + gap * (layer + 1) - low
    return o.location.z


# ---------------------------------------------------------------- the micro cards of the toy world tables (STORYBOARD_BOTS M12)
MICRO_W, MICRO_H = .045, .062


def micro_mat(cache={}):
    """The micro card atlas: 9 ranks x 4 suits as cards.index() counts them, a plain face that reads at a small size.
    It is micro.png of the bots textures (mats.BOTS_TEX); without that file it falls back to the atlas of the long cut, which has the same layout."""
    if "m" not in cache:
        cache["m"] = mats.tex_mat("micro", mats.bots_img("micro.png") or "atlas.png", .3)
    return cache["m"]


# ---------------------------------------------------------------- the swarm and the stacks
CW, CH, CT = .20, .28, .20 * .3 / 63          # a real card is 63 x 88 x 0.3 mm
NC = 6                                          # cards per layer, 3 x 2


def points_object(name, n, size):
    """n cards, placed each frame from numpy: a point cloud with rotations, and cards as instances."""
    me = D.meshes.new(name); me.vertices.add(n); me.attributes.new("rot", "FLOAT_VECTOR", "POINT"); me.attributes.new("sc", "FLOAT", "POINT"); me.attributes.new("idx", "INT", "POINT")
    me.attributes["idx"].data.foreach_set("value", nrng("swarm " + name).integers(0, 12, n).astype(np.int32))
    o = obj(name, me); col = D.collections.new(name + "_c")
    for i in range(12):
        c = D.objects.new("ci", card_mesh(size[0], size[1], size[2], (i * 5) % 9, i % 4, back=2, nc=1)); [c.data.materials.append(m) for m in (mats.ATLAS, mats.EDGE, mats.BACK)]; col.objects.link(c)
    g = D.node_groups.new(name, "GeometryNodeTree"); g.interface.new_socket("G", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("G", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nd, ln = g.nodes, g.links; gi, go = nd.new("NodeGroupInput"), nd.new("NodeGroupOutput")
    ci = nd.new("GeometryNodeCollectionInfo"); ci.inputs[0].default_value = col; ci.inputs[1].default_value = True; ci.inputs[2].default_value = True
    ip = nd.new("GeometryNodeInstanceOnPoints"); ip.inputs["Pick Instance"].default_value = True
    def attr(nm, ty): a = nd.new("GeometryNodeInputNamedAttribute"); a.data_type = ty; a.inputs[0].default_value = nm; return a.outputs[0]
    er = nd.new("FunctionNodeEulerToRotation"); ln.new(attr("rot", "FLOAT_VECTOR"), er.inputs[0])
    ln.new(gi.outputs[0], ip.inputs["Points"]); ln.new(ci.outputs[0], ip.inputs["Instance"]); ln.new(attr("idx", "INT"), ip.inputs["Instance Index"]); ln.new(er.outputs[0], ip.inputs["Rotation"]); ln.new(attr("sc", "FLOAT"), ip.inputs["Scale"]); ln.new(ip.outputs[0], go.inputs[0])
    o.modifiers.new("gn", "NODES").node_group = g
    return o


class Swarm:
    """Many cards from numpy arrays: places (world units), turns, scales. Cards past the arrays are hidden."""
    def __init__(self, key, n, size=None):
        self.n, self.e = n, points_object(key, n, size or (CW, CH, CT * 2.5))
        state.hidden(self.e); state.CLOUDS.append(self)

    def set(self, pos, rot, sc):
        me, n = self.e.data, self.n; m = min(n, len(pos))
        self.pos = pos[:m]; self.sc = np.broadcast_to(sc, (len(pos),))[:m]
        P3, R3, S1 = np.zeros((n, 3), np.float32), np.zeros((n, 3), np.float32), np.zeros(n, np.float32)
        P3[:m], R3[:m], S1[:m] = pos[:m], rot[:m], self.sc
        me.vertices.foreach_set("co", P3.ravel()); me.attributes["rot"].data.foreach_set("vector", R3.ravel()); me.attributes["sc"].data.foreach_set("value", S1); me.update()
        state.vis(self.e, m > 0)


def seat_of(i):
    """Where card i of a stack lies: column, row, layer, with a small hand-made error."""
    l = i // NC; c = i % NC; h1 = np.modf(np.sin(i * 12.9898) * 43758.5453)[0]; h2 = np.modf(np.sin(i * 78.233) * 12543.123)[0]
    return np.stack([(c % 3 - 1) * CW * 1.035 + h1 * .006, (c // 3 - .5) * CH * 1.03 + h2 * .006, (l + .5) * CT], 1), h1 * .045

def stacks(N, only=None):
    """Each stack is one mesh of real cards. To grow it, let it rise out of the floor.
    The cards cast no shadow: that took 187 to 345 ms a frame. A plain box inside each stack, 0.008 smaller on each side and one card lower, casts it.
    The box is a child of the stack, so it follows the stack, and only the shadow maps see it."""
    out, sm_ = [], stack_mat()
    for k, n in enumerate(N):
        if only is not None and k not in only: out.append(None); continue
        i = np.arange(n); p, a = seat_of(i); c, s = np.cos(a), np.sin(a); hx, hy, hz = CW / 2, CH / 2, CT * .5
        cor = np.array([(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)])
        xy = np.stack([cor[None, :, 0] * c[:, None] - cor[None, :, 1] * s[:, None] + p[:, None, 0], cor[None, :, 0] * s[:, None] + cor[None, :, 1] * c[:, None] + p[:, None, 1]], 2)
        V = np.zeros((n, 8, 3), np.float32); V[:, :4, :2] = xy; V[:, 4:, :2] = xy; V[:, :4, 2] = (p[:, 2] - hz)[:, None]; V[:, 4:, 2] = (p[:, 2] + hz)[:, None]
        q = np.array([(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); F = (q[None] + (i * 8)[:, None, None]).reshape(-1, 4)
        me = D.meshes.new(f"stack{k}"); me.vertices.add(n * 8); me.vertices.foreach_set("co", V.ravel()); me.loops.add(len(F) * 4); me.loops.foreach_set("vertex_index", F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, len(F) * 4, 4, dtype=np.int32))
        me.update(calc_edges=True); uv = me.uv_layers.new(name="UVMap"); U = np.zeros((n, 5, 4, 2), np.float32); r = (i * 7 % 9); su = (i * 5 % 4)
        for j, (a0, b0) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): U[:, 0, j, 0] = (r + a0) / 9; U[:, 0, j, 1] = (su + b0) / 4
        uv.data.foreach_set("uv", U.ravel()); me.materials.append(mats.ATLAS); me.materials.append(sm_); me.polygons.foreach_set("material_index", np.tile([0, 1, 1, 1, 1], n).astype(np.int32))
        o = state.hidden(obj(f"stack{k}", me)); o.visible_shadow = False; out.append(o)
        c = box(f"stack{k} shade", CW * 3.07 - .016, CH * 2.03 - .016, max(1e-4, (math.ceil(n / NC) - 1) * CT), o, mats.INK, bev=0)
        c.visible_camera = c.visible_diffuse = c.visible_glossy = c.visible_transmission = False; state.GHOSTLY.add(c.name)
    return out

def stack_mat():
    """Card edges: mostly cream, some with the red of the back. A clip hides the cards that have not come yet."""
    m = mat("stack", hexc("#efe2c2"), 0, .55); nt = m.node_tree; nd, ln = nt.nodes, nt.links
    tc = nd.new("ShaderNodeNewGeometry"); sp = nd.new("ShaderNodeSeparateXYZ"); ln.new(tc.outputs["Position"], sp.inputs[0])
    no = nd.new("ShaderNodeTexNoise"); no.noise_dimensions = "1D"; no.inputs["Scale"].default_value = 14; no.inputs["Detail"].default_value = 6; no.inputs["Roughness"].default_value = .9; ln.new(sp.outputs[2], no.inputs["W"])
    rp = nd.new("ShaderNodeValToRGB"); e = rp.color_ramp.elements; e[0].position = .34; e[0].color = (*hexc("#7d0c06"), 1); e[1].position = .5; e[1].color = (*hexc("#c98a2a"), 1); e.new(.56).color = (*hexc("#f4e8cc"), 1)
    ln.new(no.outputs[0], rp.inputs[0]); ln.new(rp.outputs[0], nd["Principled BSDF"].inputs["Base Color"]); return m
