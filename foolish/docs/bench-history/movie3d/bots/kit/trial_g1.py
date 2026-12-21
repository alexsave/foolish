"""The toys of the trial scenes B14a to B14f (BP-G1): M20a chute, M20b periscope, M20c switch board and tournament grid,
M20d breeding rack, M20e speaking tube and terminal, M20f telephone and cloud oracle. Sheets: STORYBOARD_BOTS.md M20.

Make every toy in build(). Every motion is a pure function of its arguments.
A toy is an Actor whose origin is the middle of its base on the floor at its rest place; its parts are in that frame.
Flat things sit 0.003 over the surface under them. All words on a toy come from the caller (story.py).
Helpers for the cards and the stage are at the top: card_at(), fly(), rack_centre(), over(), arrive()."""
import math

import bpy
from mathutils import Euler, Matrix, Vector

from . import cards, state
from .actor import Actor
from .ease import bump, cl, inc, lerp, outb, seg, sm, smer
from .mats import BRASS, CREAM, GOLD, INK, RED, STEEL, WOOD, glass, hexc, mat
from .mesh import ball, box, empty, lathe, lathe_mesh, obj, ring, text
from .transformer import tube_mesh
from .world import RIG

D = bpy.data
GAP = .003                      # a flat thing over the surface under it
SEAT_R = 1.05


def _m(cache={}):
    """The materials of this file, made once."""
    if not cache:
        cache.update(
            wood=mat("g1 wood", hexc("#B87A3C"), 0, .5, .2), walnut=mat("g1 walnut", hexc("#5A3A22"), 0, .45, .35),
            black=mat("g1 black lacquer", hexc("#17151A"), 0, .22, 1), dark=mat("g1 dark box", hexc("#23262B"), 0, .5, .2),
            light=mat("g1 light wood", hexc("#D9B88A"), 0, .5, .25), cream=mat("g1 cream", hexc("#F3E2BD"), 0, .5, .2),
            ink=mat("g1 ink", hexc("#1C1A1F"), 0, .5), white=mat("g1 white", hexc("#F4F1EA"), 0, .5, .3),
            red=mat("g1 red", hexc("#C8102E"), 0, .35, .5), green=mat("g1 screen green", hexc("#0A1A10"), 0, .4, emit=hexc("#3DFF7A"), es=1.6),
            screen=mat("g1 screen", hexc("#06100A"), 0, .3, emit=hexc("#0E2A18"), es=.8), mirror=mat("g1 mirror", (.92, .94, .96), 1, .05),
            gold=GOLD, brass=BRASS, steel=STEEL,
            glow=mat("g1 lit", (0, 0, 0), emit=hexc("#FFC060"), es=7), glowg=mat("g1 lit gold", (0, 0, 0), emit=hexc("#FFB020"), es=9),
            dim=mat("g1 dim", hexc("#2A2E36"), 0, .5), lit=mat("g1 tile lit", hexc("#F3E2BD"), 0, .5, emit=hexc("#F3E2BD"), es=.35),
            grey=mat("g1 grey", hexc("#C9CED6"), 0, .7), cloud=mat("g1 cloud", (.92, .94, 1.0), 0, 1, emit=(.85, .9, 1), es=.15),
            cloudoll=mat("g1 cloud doll", hexc("#C9CED6"), 0, .6, .2), jar=glass("g1 jar", (.87, .9, .95), .22), tube=glass("g1 tube", (.9, .85, .7), .25),
            leaf=mat("g1 leaf", hexc("#8E96A3"), 0, .4), wire=mat("g1 wire", hexc("#E8C36A"), 1, .25), felt=mat("g1 felt dark", hexc("#2A3A52"), 0, .9),
            ref=mat("g1 referee", hexc("#C8102E"), 0, .45, .3), bubble=mat("g1 bubble", hexc("#F7F0DC"), 0, .6),
            paper=mat("g1 paper", hexc("#F3E8CF"), 0, .7), marble=mat("g1 marble", hexc("#E8B64A"), 1, .15), marbled=mat("g1 marble dark", hexc("#2B2420"), 0, .4))
    return cache


# ------------------------------------------------------------------ the cards
def card_at(key, name):
    """A card on its own root (hidden until a pose shows it). The root is the bottom middle of a standing card, as in shelf.Rack."""
    root = state.hidden(empty(key, RIG)); o = obj(key + " face", cards.small(name), root)
    o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, 0, .116)
    return root


def lay(root, centre, rot):
    """Puts a card root so that its middle is at `centre` with the turn `rot` (the root turns about its bottom middle)."""
    root.rotation_euler = rot; root.location = Vector(centre) - Euler(rot).to_matrix() @ Vector((0, 0, .116))


def flat(yaw=0.0): return (-math.pi / 2, 0, yaw)


def fly(root, t, t0, dur, A, B, rA, rB, h=.25, ctrl=None):
    """A card from A to B (its middle) in dur s: sm, an arc of height h, or the curve through the control point ctrl (an arc over a doll)."""
    k = sm(seg(t, t0, t0 + dur)); A, B = Vector(A), Vector(B)
    p = A.lerp(B, k) + Vector((0, 0, h * 4 * k * (1 - k))) if ctrl is None else A * (1 - k) ** 2 + Vector(ctrl) * 2 * k * (1 - k) + B * k * k
    lay(root, p, tuple(lerp(a, b, k) for a, b in zip(rA, rB)))
    return p


def rack_centre(S, i):
    """The middle of card i standing in the rack of the stage S, and its yaw."""
    a, p = S.rack.rest[i]
    return S.rack.loc + Matrix.Rotation(S.rack.yaw, 3, "Z") @ p + Vector((0, 0, .116)), S.rack.yaw + a


def over(A, B, z=3.1):
    """The control point of a toss that clears the doll: above the middle of A and B."""
    return (Vector(A) + Vector(B)) / 2 + Vector((0, 0, z))


def arrive(S, t, t0=.2, dur=.5):
    """The doll and its rack come to the south seat (outb scale from 0). The scene's first frame has the seat empty. Returns the share 0 to 1."""
    u = outb(seg(t, t0, t0 + dur))
    if u > 1e-3:
        S.doll.put(Vector((0, -SEAT_R, 0)), s=max(u, 1e-3)); S.rack.put(s=max(u, 1e-3))
    else:
        S.rack.put(s=0)
    return u


def W(a, p):
    """A point of an actor's frame in the world (rig) frame, from its rest values."""
    return a.loc + Matrix.Rotation(a.rot.z, 3, "Z") @ Vector(p)


# ------------------------------------------------------------------ M20a the card chute
class Chute(Actor):
    """A wooden ramp 0.30 long and 0.10 wide, tilted 20 degrees, with one slot 0.09 x 0.006 at its top and a desk bell at its side.
    Its lower end rests on the table rim at the angle `ang` (degrees from the south seat); the ramp lies along local +y."""
    L, TILT = .30, math.radians(20)

    def __init__(self, table, key="chute", ang=36.0):
        r, top = table.r, table.top_z
        a = math.radians(ang); out = Vector((math.sin(a), -math.cos(a), 0))
        run = self.L * math.cos(self.TILT); drop = self.L * math.sin(self.TILT)
        loc = out * (r - .015) + out * run
        super().__init__(key, (loc.x, loc.y, 0), rot=(0, 0, a), centre=(0, .12, top + .1), lsize=.07, plate_at=(0, -.20, top + .45))
        M = _m(); e = self.e; th = .014
        self.zs = top + GAP + th + drop                       # the surface of the ramp at its top end
        rp = empty("chute ramp", e); rp.location = (0, 0, self.zs); rp.rotation_euler = (-self.TILT, 0, 0)
        box("chute slab", .10, self.L, th, rp, M["wood"], (0, self.L / 2, -th), .003)
        for sx in (-1, 1): box("chute rail", .012, self.L, .02, rp, M["walnut"], (sx * .056, self.L / 2, -th), .002)
        box("chute slot top", .13, .02, .03, rp, M["walnut"], (0, -.01, -th), .003)
        box("chute slot lip", .11, .008, .02, rp, M["walnut"], (0, .016, 0), .001)
        for y in (0.04, run + .0):                              # two trestles under the ramp, from the floor
            pass
        self.card_top = Vector((0, .03, self.zs + GAP)); self.card_end = Vector((0, run - .05, top + GAP * 2 + .004))
        for dy, h in ((.02, self.zs - th - .02), (run - .06, top - .006 - .01 + .0)):
            for sx in (-1, 1):
                if h > .08: box("chute leg", .025, .025, h, e, M["walnut"], (sx * .05, dy, 0), .004)
        # the bell: a brass dome on a small bracket at the side of the ramp top
        bx = Vector((.20, .0, 0))
        box("bell post", .03, .03, self.zs - .02, e, M["walnut"], (bx.x, bx.y, 0), .004)
        lathe("bell dome", [(1e-4, 0), (.03, 0), (.028, .012), (.02, .026), (.008, .034), (1e-4, .036)], e, [BRASS], (bx.x, bx.y, self.zs - .02 + GAP), n=32)
        self.pin = obj("bell pin", lathe_mesh("bell pin", [(1e-4, 0), (.004, 0), (.004, .02), (1e-4, .02)], 12), e, [M["red"]], (bx.x, bx.y, self.zs - .02 + GAP + .036))
        self.pin0 = self.pin.location.copy()
        self.ring = state.hidden(ring("bell ring", .045, .003, e, M["glowg"], (bx.x, bx.y, self.zs - .01), n=32))
        self.bell_at = Vector((bx.x, bx.y, self.zs + .02))

    def bell(self, t, t0):
        """The push pin goes down 0.012 and up (0.2 s); a ring of light grows round the dome (0.4 s)."""
        u = seg(t, t0, t0 + .2); self.pin.location = self.pin0 + Vector((0, 0, -.012 * bump(u)))
        v = seg(t, t0 + .05, t0 + .5); state.vis(self.ring, 0 < v < 1)
        if 0 < v < 1: self.ring.scale = (1 + v, 1 + v, 1)

    def card_pose(self, t, t0, dur):
        """Where a card on the ramp is from t0 to t0 + dur: middle and turn, in the world. It slides down the slab."""
        u = sm(seg(t, t0, t0 + dur)); p = self.card_top.lerp(self.card_end, u)
        # on the slab: the middle of the card sits on the surface line, which falls by tan(20) for each metre along y
        p = Vector((0, p.y, self.zs + GAP + .005 - math.tan(self.TILT) * p.y))
        return W(self, p), (-math.pi / 2 - self.TILT, 0, self.rot.z)


# ------------------------------------------------------------------ M20b the periscope
class Periscope(Actor):
    """A brass tube (0.025 x 0.45) on a round base of radius 0.07 with three arms on a swivel collar. Each arm is 0.18 long and ends in a mirror disc
    of radius 0.035. The tube sits at the table centre; .rise(u) lifts it 0.30; .aim(i, target, u) turns arm i toward a point in 0.3 s."""
    def __init__(self, top_z, key="periscope", loc=(0, 0, 0)):
        super().__init__(key, loc, centre=(0, 0, top_z + .3), lsize=.07, plate_at=(0, -.25, top_z + .75))
        M = _m(); e = self.e; self.z0 = top_z + GAP
        lathe("periscope base", [(1e-4, 0), (.07, 0), (.07, .012), (.03, .024), (1e-4, .024)], e, [BRASS], (0, 0, self.z0), n=40)
        self.mast = empty("periscope mast", e); self.mast.location = (0, 0, self.z0 + .02)
        lathe("periscope tube", [(1e-4, 0), (.025, 0), (.025, .45), (1e-4, .45)], self.mast, [BRASS], (0, 0, 0), n=24)
        self.collar = empty("periscope collar", self.mast); self.collar.location = (0, 0, .36)
        ring("periscope collar ring", .045, .006, self.collar, M["gold"], (0, 0, -.05), n=24)
        self.arms = []
        for i in range(3):
            pv = empty(f"periscope arm {i}", self.collar); pv.location = (0, 0, (i - 1) * .02); box("arm bar", .014, .13, .014, pv, BRASS, (0, .105, -.007), .002)   # the bars lie 0.02 apart, outside the mast
            mi = empty("mirror pivot", pv); mi.location = (0, .19, 0)
            d = lathe(f"mirror {i}", [(1e-4, 0), (.035, 0), (.035, .004), (1e-4, .004)], mi, [M["mirror"]], (0, 0, 0), n=24, smooth=False)
            d.rotation_euler = (math.radians(-55), 0, 0); self.arms.append(pv); pv.rotation_euler = (0, 0, math.tau * i / 3 + .5)
        self.rest = [a.rotation_euler.z for a in self.arms]

    def rise(self, u):
        self.mast.location = (0, 0, self.z0 + .02 - .30 * (1 - sm(u)) + .0)
        self.collar.rotation_euler = (0, 0, 0)

    def aim(self, i, target, u, t_from=None):
        """Arm i turns from its rest to point at `target` (a point in the world). u 0 to 1 (0.3 s)."""
        d = Vector(target) - W(self, (0, 0, 0)); a = math.atan2(-d.x, d.y)       # a local +y arm turned by a about z points at d
        r0 = self.rest[i]; da = (a - r0 + math.pi) % math.tau - math.pi
        self.arms[i].rotation_euler = (0, 0, r0 + da * sm(u))

    def mirror_point(self, i):
        return W(self, (0, 0, 0)) + Vector((0, 0, .02 + .36 - .30 + .10))


def glass_back(mat_name="g1 glass back", alpha=1.0):
    """A copy of the card back with an alpha input, for the glass cards. Returns the material."""
    from . import mats
    m = mats.BACK.copy(); m.name = mat_name; m.surface_render_method = "BLENDED"
    return m


class Hand:
    """Four cards of a grey doll standing on the table in a small fan, backs to the table centre. .glass(x) turns the backs to glass (x 0 to 1)."""
    N = 4

    def __init__(self, key, names, centre, yaw, back):
        self.roots = []; self.names = names
        for i, n in enumerate(names):
            r = card_at(f"{key} card {i}", n); o = r.children[0]
            o.data = o.data.copy(); o.data.materials[2] = back                    # the slot of the back
            self.roots.append(r)
        self.centre, self.yaw = Vector(centre), yaw

    def put(self, z, show=True):
        c = self.centre
        for i, r in enumerate(self.roots):
            d = (i - (self.N - 1) / 2); a = d * .30
            p = c + Matrix.Rotation(self.yaw, 3, "Z") @ Vector((d * .115, -abs(d) * .02, 0))
            r.rotation_euler = (math.radians(-12), 0, self.yaw + a * .5); r.location = Vector((p.x, p.y, z + GAP)); state.vis(r, show)


class WireTree:
    """A small wire tree (M18 at 30 percent): one root, two branches and four leaves, with a thread to each. leaf(i, state): 0 grey, 1 dark, 2 gold."""
    def __init__(self, key="wire tree", parent=None, scale=1.0):
        M = _m(); self.e = state.hidden(empty(key, parent)); s = scale
        nodes = [(0, 0, 0), (-.14 * s, 0, .13 * s), (.14 * s, 0, .13 * s)] + [(x * s, 0, .26 * s) for x in (-.21, -.07, .07, .21)]
        for a, b in ((0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (2, 6)):
            obj(f"{key} wire", tube_mesh(f"{key} wire", [nodes[a], nodes[b]], .004 * s, 6), self.e, [M["wire"]])
        ball(f"{key} root", .014 * s, self.e, M["gold"], nodes[0])
        for p in nodes[1:3]: ball(f"{key} branch", .011 * s, self.e, M["wire"], p)
        self.leaves, self.mats = [], []
        for i, p in enumerate(nodes[3:]):
            mats = [mat(f"{key} leaf {i} {k}", hexc(h), 0, .4, emit=hexc(h) if k == 2 else None, es=3 if k == 2 else 0) for k, h in enumerate(("#8E96A3", "#2A2E36", "#FFB020"))]
            b = ball(f"{key} leaf {i}", .02 * s, self.e, mats[0], p); self.leaves.append(b); self.mats.append(mats)
        self.s = s

    def leaf(self, i, k):
        b = self.leaves[i]; b.data.materials[0] = self.mats[i][k]


# ------------------------------------------------------------------ M20c the switch board and the tournament grid
class SwitchBoard(Actor):
    """A walnut panel 0.80 x 0.45 x 0.03 on a stand 0.80 high, tilted back 15 degrees: 10 toggle switches in a row at the top, 10 dials under them
    (white discs of radius 0.028, a black pointer, a red sector of the chance) and a cream label under each switch. .flip(k, u) .dial(k, x)."""
    N = 10

    def __init__(self, labels, chances, key="switch_board", loc=(1.60, -.40, 0)):
        super().__init__(key, loc, centre=(0, 0, 1.0), lsize=.07, plate_at=(0, -.35, 1.55))
        M = _m(); e = self.e
        for sx in (-1, 1): box("board stand leg", .04, .04, .80, e, M["walnut"], (sx * .30, .06, 0), .006)
        box("board stand foot", .70, .12, .03, e, M["walnut"], (0, .06, 0), .006)
        p = empty("board panel", e); p.location = (0, 0, .80); p.rotation_euler = (math.radians(-15), 0, 0); self.panel = p
        box("board panel body", .80, .03, .45, p, M["walnut"], (0, 0, 0), .006).rotation_euler = (0, 0, 0)
        self.levers, self.pointers, self.lamps, self.labels = [], [], [], []
        for k in range(self.N):
            x = (k - (self.N - 1) / 2) * .075; fy = -.016
            box(f"switch base {k}", .03, .008, .05, p, M["dark"], (x, fy - .002, .35 - 0), .002).location.z = .34
            hz = empty(f"switch hinge {k}", p); hz.location = (x, fy - .008, .365)
            lv = empty(f"switch lever {k}", hz); box(f"switch lever bar {k}", .012, .012, .04, lv, BRASS, (0, 0, 0), .002)
            ball(f"switch knob {k}", .012, lv, BRASS, (0, 0, .045)); self.levers.append(lv); lv.rotation_euler = (math.radians(-25), 0, 0)
            lamp = state.hidden(ball(f"switch lamp {k}", .011, p, M["glow"], (x, fy - .006, .43))); self.lamps.append(lamp)
            lb = empty(f"switch label {k}", p); lb.location = (x, fy - .001, .30); lb.rotation_euler = (math.pi / 2, 0, 0)
            box(f"label paper {k}", .062, .002, .02, p, M["cream"], (x, fy - .001, .285), .0005)
            c = (x, 0.0)
            d = empty(f"dial {k}", p); d.location = (x, fy - .002, .17); d.rotation_euler = (math.pi / 2, 0, 0)
            lathe(f"dial face {k}", [(1e-4, 0), (.028, 0), (.028, .003), (1e-4, .003)], d, [M["white"]], (0, 0, 0), n=32, smooth=False).location = (0, 0, 0)
            ch = chances[k]; self._sector(d, k, ch)
            ph = empty(f"dial pointer {k}", d); ph.location = (0, 0, .009); box(f"dial hand {k}", .004, .024, .002, ph, M["ink"], (0, .012, 0), 0)
            self.pointers.append(ph); self.dial(k, .0)

    def _sector(self, parent, k, ch):
        """The red sector of the dial: a fan from the 12 o'clock mark, clockwise, ch of the circle."""
        n = max(2, round(ch * 24)); r = .026; V = [(0, 0, 0)] + [(r * math.sin(ch * math.tau * i / n), r * math.cos(ch * math.tau * i / n), 0) for i in range(n + 1)]
        F = [(0, i + 1, i + 2) for i in range(n)]
        me = D.meshes.new(f"dial sector {k}"); me.from_pydata(V, [], F); me.update()
        o = obj(f"dial sector {k}", me, parent, [_m()["red"]]); o.location = (0, 0, .0045)

    def flip(self, k, u):
        """Switch k flips from down (-25 degrees) to up (+25 degrees)."""
        self.levers[k].rotation_euler = (math.radians(lerp(-25, 25, outb(u))), 0, 0)

    def dial(self, k, x):
        """Pointer k at x (0 to 1 of the circle, clockwise from 12 o'clock)."""
        self.pointers[k].rotation_euler = (0, 0, -x * math.tau)

    def lamp(self, k, on): state.vis(self.lamps[k], on)

    def at(self, k, dz=0.0):
        """A point in the world on the face of switch k (for a marker)."""
        x = (k - (self.N - 1) / 2) * .075; return W(self, (x, -.05, .80 + (.34 + dz) * math.cos(math.radians(15))))


class Grid:
    """The tournament grid: 32 x 32 tiles of 0.04 with a gap of 0.01, one mesh, on the floor (1.6 x 1.6). Each tile has a death time (a face
    attribute) from a fixed hash: wave w (0 to 3) kills the tiles that the hash gives; one tile, the winner, is never killed.
    .show(now): a tile is lit while now is under its death time. The colour change is in the material (a Value node), so one object makes 1,024 tiles."""
    N, Q, STEP = 32, .04, .05
    WAVE = 0.6

    def __init__(self, loc, key="grid"):
        M = _m(); self.e = state.hidden(empty(key, RIG)); self.e.location = loc
        V, F, dt = [], [], []
        for iy in range(self.N):
            for ix in range(self.N):
                x, y = (ix - (self.N - 1) / 2) * self.STEP, (iy - (self.N - 1) / 2) * self.STEP; h = self.Q / 2
                b = len(V); V += [(x - h, y - h, 0), (x + h, y - h, 0), (x + h, y + h, 0), (x - h, y + h, 0)]; F.append((b, b + 1, b + 2, b + 3))
                dt.append(self.death(ix, iy))
        me = D.meshes.new(key); me.from_pydata(V, [], F); me.update()
        at = me.attributes.new("death", "FLOAT", "FACE")
        for i, v in enumerate(dt): at.data[i].value = v
        m = mat(key + " tile", hexc("#3A3F47"), 0, .55); nt = m.node_tree; nd, ln = nt.nodes, nt.links; b = nd["Principled BSDF"]
        a = nd.new("ShaderNodeAttribute"); a.attribute_name = "death"; self.now = nd.new("ShaderNodeValue"); self.now.outputs[0].default_value = 0.0
        cmp = nd.new("ShaderNodeMath"); cmp.operation = "LESS_THAN"; ln.new(self.now.outputs[0], cmp.inputs[0]); ln.new(a.outputs["Fac"], cmp.inputs[1])
        mix = nd.new("ShaderNodeMix"); mix.data_type = "RGBA"; ln.new(cmp.outputs[0], mix.inputs["Factor"])
        mix.inputs["A"].default_value = (*hexc("#3A3F47"), 1); mix.inputs["B"].default_value = (*hexc("#F3E2BD"), 1)
        ln.new(mix.outputs["Result"], b.inputs["Base Color"]); ln.new(mix.outputs["Result"], b.inputs["Emission Color"])
        em = nd.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.inputs[1].default_value = .45; ln.new(cmp.outputs[0], em.inputs[0]); ln.new(em.outputs[0], b.inputs["Emission Strength"])
        o = obj(key + " tiles", me, self.e, [m]); o.visible_shadow = False
        self.win = (13, 21)

    def death(self, ix, iy):
        """The time (in waves, 0 to 4) when tile (ix, iy) goes dark: 4 for the winner. A fixed hash; each wave leaves about half of the rest."""
        if (ix, iy) == (13, 21): return 99.0
        h = (ix * 73856093 ^ iy * 19349663 ^ 0x5bd1e995) & 0xFFFF; x = h / 65536.0
        return 0.0 if x < .5 else 1.0 if x < .78 else 2.0 if x < .92 else 3.0 if x < .985 else 4.0

    def show(self, t, t0):
        """At time t the tiles are lit while the wave count (from t0, WAVE s each) is under their death time."""
        self.now.outputs[0].default_value = max(0.0, (t - t0) / self.WAVE) + .001

    def win_point(self):
        ix, iy = self.win; return self.e.location + Vector(((ix - (self.N - 1) / 2) * self.STEP, (iy - (self.N - 1) / 2) * self.STEP, .02))


# ------------------------------------------------------------------ M20d the breeding rack
NEAT_STEPS = [(1, 7), (3, 8), (4, 9), (0, 10), (2, 11), (5, 6)] * 3     # parent, child place: one change each; a fixed table, no draw


class BreedRack(Actor):
    """A light wood shelf 1.00 x 0.20 with three levels (z 0.50, 0.85, 1.20) and four jars on each. A jar is a glass cylinder (radius 0.07, height 0.20,
    alpha 0.25) with a wire net inside: 3 columns of nodes (4, 3, 1 balls of radius 0.01) joined by wires of radius 0.002. Each jar has a gold extra
    wire that shows when the jar is a child, and a marble. Places are numbered 0 to 11, left to right, bottom level first."""
    LV = (.50, .85, 1.20)

    def __init__(self, key="breeding_rack", loc=(1.60, -.40, 0)):
        super().__init__(key, loc, centre=(0, 0, .85), lsize=.07, plate_at=(0, -.30, 1.62))
        M = _m(); e = self.e
        for sx in (-1, 1): box("rack side", .04, .20, 1.34, e, M["light"], (sx * .52, 0, 0), .006)
        for z in self.LV: box("rack level", 1.04, .20, .03, e, M["light"], (0, 0, z - .03), .004)
        box("rack back", 1.0, .01, 1.30, e, M["dark"], (0, .108, .05), .002)
        self.jars, self.nets, self.extra, self.marble, self.dark = [], [], [], [], []
        for p in range(12):
            lv, c = divmod(p, 4); x = (c - 1.5) * .24; z = self.LV[lv]
            j = empty(f"jar {p}", e); j.location = (x, 0, z); self.jars.append(j)
            lathe(f"jar glass {p}", [(1e-4, .004), (.07, .004), (.07, .20), (1e-4, .20)], j, [M["jar"]], (0, 0, 0), n=24, smooth=False).visible_shadow = False
            cols = [(-.04, [(.045 - .03 * i) for i in range(4)]), (0.0, [.03 - .03 * i for i in range(3)]), (.04, [0.0])]
            pts = []
            for cx, zs in cols:
                col = [(cx, 0, .10 + zz) for zz in (self._zs(len(zs)))]
                pts.append(col)
                for q in col: ball(f"node {p}", .01, j, BRASS, q)
            ws = [(a, b) for a, b in ((pa, pb) for pa in pts[0] for pb in pts[1])] + [(a, pts[2][0]) for a in pts[1]]
            for wi, (a, b) in enumerate(ws):     # each wire in its own plane (0.0007 apart in y), so no two wires share one
                obj(f"net wire {p}", tube_mesh(f"net wire {p}", self._short(a, b, wi), .002, 5), j, [M["wire"]])
            ex = state.hidden(obj(f"extra wire {p}", tube_mesh(f"extra wire {p}", [(-.04, .03, .16), (.0, .03, .04)], .0035, 6), j, [M["glowg"]])); self.extra.append(ex)
            mb = state.hidden(ball(f"jar marble {p}", .018, j, M["marble"], (0, .0, .02))); self.marble.append(mb)
            self.dark.append(state.hidden(lathe(f"jar shade {p}", [(1e-4, .0), (.073, .0), (.073, .205), (1e-4, .205)], j, [M["dim"]], (0, 0, 0), n=24, smooth=False)))

    @staticmethod
    def _short(a, b, wi):
        """A net wire from node a to node b, shortened by 0.013 at both ends (the node radius 0.01 and a gap of 0.003), in its own plane."""
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); y = Vector((0, .0007 * (wi - 5), 0))
        return [a + d * .013 + y, b - d * .013 + y]

    @staticmethod
    def _zs(n): return [(n - 1) / 2 * .03 - i * .03 for i in range(n)] if n > 1 else [0.0]

    def jar_at(self, p, dz=0.0):
        return W(self, (self.jars[p].location.x, 0, self.jars[p].location.z + .1 + dz))

    def pose_jar(self, p, dark, sink, child, drop, hide=False):
        """dark 0 to 1 (the jar turns dark grey: it goes dark by scale of a dim shell), sink in metres down, child: show the extra wire,
        drop 0 to 1: the marble falls from 0.32 to the jar's floor."""
        j = self.jars[p]; lv, c = divmod(p, 4); j.location = (self.jars[p].location.x, 0, self.LV[lv] - sink)
        state.vis(self.extra[p], child and not hide); mb = self.marble[p]
        state.vis(mb, 0 < drop and not hide); mb.location = (0, 0, lerp(.34, .028, cl(drop) ** 2))
        mb.data.materials[0] = _m()["marbled"] if dark > .5 else _m()["marble"]
        state.vis(self.dark[p], dark > .5 and not hide)


# ------------------------------------------------------------------ M20e the speaking tube and the terminal
class Console(Actor):
    """A brass speaking tube from a funnel beside the doll (at mouth height) down to the floor, along the floor and up to a desk; a brass ball rolls
    inside (the tube is clear glass, so the ball shows). The desk 0.60 x 0.40 x 0.70 holds a terminal (a dark box with a green screen, 12 key caps)
    and a chair with a wooden hand on a rod. .line(k, x) shows screen line k; .ball(u); .hand(u) presses key 2; .chair(u) turns the chair away."""
    DESK = Vector((2.30, -.60, 0))
    MOUTH = Vector((.46, -SEAT_R, 1.02))

    def __init__(self, lines, key="speaking_tube"):
        super().__init__(key, (0, 0, 0), centre=(1.2, -.8, .4), lsize=.07, plate_at=(1.2, -1.15, .65))
        M = _m(); e = self.e; d = self.DESK; self.d = d
        # the desk
        box("desk top", .60, .40, .03, e, M["walnut"], (d.x, d.y, .67), .005)
        for sx in (-1, 1):
            for sy in (-1, 1): box("desk leg", .04, .04, .67, e, M["walnut"], (d.x + sx * .27, d.y + sy * .17, 0), .004)
        tz = .70 + GAP
        box("terminal base", .30, .24, .22, e, M["dark"], (d.x, d.y + .04, tz), .008)
        sc = empty("terminal screen", e); sc.location = (d.x, d.y + .04 - .122, tz + .12)
        box("screen glass", .26, .004, .17, sc, M["screen"], (0, 0, -.085), 0)
        self.lines = []
        for k, s in enumerate(lines):
            tt = text(s, .017, sc, M["green"], (-.115, -.004, .055 - k * .026), rot=(math.pi / 2, 0, 0), depth=.0008, align="LEFT"); state.hidden(tt); self.lines.append(tt)
        box("keyboard", .28, .10, .02, e, M["dark"], (d.x, d.y - .13, tz), .004)
        self.keys = []
        for k in range(12):
            kx = d.x + (k % 6 - 2.5) * .042; ky = d.y - .13 + (k // 6 - .5) * .04
            kk = box(f"key cap {k}", .034, .03, .01, e, M["cream"], (kx, ky, tz + .02 + GAP), .003); self.keys.append(kk)
        self.key2 = self.keys[1]; self.key2z = self.key2.location.z
        # the tube
        pts = [Vector(self.MOUTH), Vector((self.MOUTH.x + .06, self.MOUTH.y, .60)), Vector((self.MOUTH.x + .10, self.MOUTH.y, .06)), Vector((.80, self.MOUTH.y, .03)),
               Vector((1.7, self.MOUTH.y, .03)), Vector((1.95, -.95, .03)), Vector((1.97, -.60, .05)), Vector((1.97, d.y, .45)), Vector((d.x - .30 + .02, d.y, .5))]
        self.path = self._smooth(pts)
        obj("speaking tube", tube_mesh("speaking tube", self.path, .02, 12, cap=True), e, [M["tube"]]).visible_shadow = False
        obj("speaking tube ribs", tube_mesh("speaking tube core", self.path, .004, 6, cap=False), e, [BRASS])
        lathe("funnel", [(1e-4, 0), (.02, 0), (.07, .09), (.075, .095), (.065, .095), (.016, .01)], e, [BRASS], self.MOUTH + Vector((0, 0, .0)), n=32).rotation_euler = (0, math.radians(-90), 0)
        self.bl = ball("tube ball", .015, e, M["marble"], self.path[0]); state.hidden(self.bl)
        # the chair: a turned stool with a back, behind the desk; one wooden hand on a jointed rod from the back
        self.cp = empty("chair", e); self.cp.location = (d.x, d.y + .55, 0)
        lathe("chair seat", [(1e-4, .42), (.20, .42), (.20, .46), (1e-4, .46)], self.cp, [M["wood"]], (0, 0, 0), n=32)
        for a in range(4): box("chair leg", .035, .035, .42, self.cp, M["walnut"], (.14 * math.cos(a * 1.5708 + .78), .14 * math.sin(a * 1.5708 + .78), 0), .004)
        box("chair back", .36, .03, .34, self.cp, M["wood"], (0, .19, .46), .006)
        for sx in (-1, 1): box("chair post", .03, .03, .36, self.cp, M["walnut"], (sx * .16, .19, .46), .004)
        self.arm = empty("chair arm", self.cp); self.arm.location = (0, .17, .66)
        box("hand rod a", .02, .02, .46, self.arm, M["light"], (0, 0, 0), .004)
        self.hand_e = empty("wooden hand", self.arm)
        box("hand palm", .06, .10, .02, self.hand_e, M["light"], (0, 0, 0), .006)
        for fx in (-.021, -.007, .007, .021): box("hand finger", .011, .045, .012, self.hand_e, M["light"], (fx, -.10, 0), .003)
        self.chair0 = self.cp.location.copy()

    @staticmethod
    def _smooth(pts, n=6):
        """A path through the points: Catmull-Rom, n steps a segment."""
        P = [pts[0]] + pts + [pts[-1]]; out = []
        for i in range(1, len(P) - 2):
            a, b, c, d = P[i - 1], P[i], P[i + 1], P[i + 2]
            for k in range(n):
                u = k / n; out.append(.5 * ((2 * b) + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (-a + 3 * b - 3 * c + d) * u ** 3))
        out.append(P[-2]); return [Vector(p) for p in out]

    def line(self, k, on): state.vis(self.lines[k], on)

    def ball(self, u):
        """The ball from the desk end (u 0) to the doll's funnel (u 1) along the path."""
        n = len(self.path) - 1; f = (1 - cl(u)) * n; i = min(int(f), n - 1); p = self.path[i].lerp(self.path[i + 1], f - i)
        state.vis(self.bl, 0 < u < 1); self.bl.location = p + Vector((0, 0, .0))

    def press(self, u):
        """The hand goes down onto key 2 and up (u 0 to 1): it presses 0.008."""
        z = self.key2z - .008 * bump(u) if 0 < u < 1 else self.key2z; self.key2.location.z = z
        top = Vector((self.key2.location.x, self.key2.location.y, self.key2z + .012 + GAP + .02 - .008 * bump(u)))
        self.reach(top, sm(seg(u, 0, .35)) * (1 - sm(seg(u, .6, 1.0))) if u > 0 else 0.0)

    def reach(self, top, k):
        """The wooden hand and its rod: the rod runs from the chair back to the hand, which lies over the keyboard (k 0) or over key 2 (k 1)."""
        rest = Vector((self.d.x - .10, self.d.y - .02, .70 + .16)); p = rest.lerp(top, k)
        root = self.cp.location + Vector((0, .17, .66)); q = Matrix.Rotation(-self.cp.rotation_euler.z, 3, "Z") @ (p - root)
        L = q.length; self.arm.rotation_euler = q.to_track_quat("Z", "Y").to_euler(); self.arm.scale = (1, 1, L / .46)
        self.hand_e.location = (0, 0, .46); self.hand_e.rotation_euler = (-math.pi / 2, 0, 0)
        self.hand_e.scale = (1, 1, .46 / L if L > 1e-3 else 1)

    def turn_away(self, u):
        """The chair turns about its own axis by 120 degrees and slides back 0.3 (sm)."""
        k = sm(u); self.cp.rotation_euler = (0, 0, math.radians(120) * k); self.cp.location = self.chair0 + Vector((.25 * k, .30 * k, 0))


# ------------------------------------------------------------------ M20f the telephone and the cloud oracle
class Phone(Actor):
    """A candlestick telephone (base disc 0.05, stem 0.22, mouth cone, a receiver of rod 0.12 with two cups on a hook), black lacquer with brass; a wire
    (radius 0.004) from the stem up to the cloud; a paper strip (0.16 x 0.05) that travels on it; a coin meter (a glass tube 0.18 high with 6 brass
    coins) beside it. .lift(u) .strip(k, u, ...) .coin(u)."""
    def __init__(self, cloud_at, key="telephone", loc=(.58, -1.05, 0)):
        super().__init__(key, loc, centre=(0, 0, .2), lsize=.07, plate_at=(0, -.25, .55))
        M = _m(); e = self.e
        lathe("phone base", [(1e-4, 0), (.05, 0), (.05, .014), (.02, .03), (1e-4, .03)], e, [M["black"]], (0, 0, .55 * 0 + GAP), n=32)
        # on the table? no: a small stand 0.55 high so the doll's hand reaches it
        self.z = .55
        box("phone stand", .12, .12, .02, e, M["walnut"], (0, 0, .53), .004)
        for sx in (-1, 1):
            for sy in (-1, 1): box("phone stand leg", .02, .02, .527, e, M["walnut"], (sx * .045, sy * .045, 0), .003)      # .003 under the stand: the two faces share no plane (G10)
        self.base = empty("phone head", e); self.base.location = (0, 0, .55 + GAP)
        b = self.base
        lathe("phone foot", [(1e-4, 0), (.05, 0), (.05, .014), (.02, .03), (1e-4, .03)], b, [M["black"]], (0, 0, 0), n=32)
        lathe("phone stem", [(1e-4, .03), (.012, .03), (.012, .22), (1e-4, .22)], b, [M["black"]], (0, 0, 0), n=16)
        lathe("phone mouth", [(1e-4, .22), (.012, .22), (.03, .27), (.028, .275), (.01, .228), (1e-4, .228)], b, [BRASS], (0, 0, 0), n=24)
        self.rec = empty("phone receiver", b); self.rec.location = (.055, 0, .20)
        box("receiver rod", .012, .012, .12, self.rec, M["black"], (0, 0, -.06), .002)
        for z in (.0, -.12): lathe("receiver cup", [(1e-4, 0), (.024, 0), (.024, .01), (1e-4, .01)], self.rec, [M["black"]], (0, 0, z + (0 if z == 0 else -.01)), n=20)
        self.rec0 = self.rec.location.copy()
        # the wire: a curve from the stem top to the cloud
        top = W(self, (0, 0, .55 + .25)); c = Vector(cloud_at) + Vector((0, 0, -.35))
        self.pts = [top.lerp(c, u) + Vector((0, 0, 1.2 * math.sin(math.pi * u) ** .8 * (1 - u * .2))) for u in [i / 24 for i in range(25)]]
        self.pts = [p + Vector((0, 0, .0)) for p in self.pts]
        self.wire = state.hidden(empty("phone wire", RIG)); loc_w = Vector(self.pts[0])
        obj("telephone wire", tube_mesh("telephone wire", self.pts, .004, 6), self.wire, [M["black"]])
        self.slack = None
        # the strips
        self.strips = []
        for k in range(2):
            s = state.hidden(empty(f"paper strip {k}", RIG)); box("strip paper", .16, .05, .004, s, M["paper"], (0, 0, 0), .0008)
            self.strips.append(s)
        s0 = self.strips[0]
        for i in range(3):
            c_ = obj("strip card", cards.small(None), s0); c_.scale = (.14, .14, .14); c_.location = (-.06 + i * .04, 0, .0075); c_.rotation_euler = (0, 0, 0)
        text("legal moves", .009, s0, M["ink"], (.058, 0, .0062), rot=(0, 0, 0), depth=.0005)
        s1 = self.strips[1]; self.back_card = obj("strip card", cards.small("9H"), s1); self.back_card.scale = (.32, .32, .32)
        self.back_card.location = (-.04, 0, .0075); self.back_card.rotation_euler = (0, 0, 0)
        self.bubble_e = state.hidden(empty("speech bubble", RIG))
        box("bubble body", .20, .12, .004, self.bubble_e, M["bubble"], (0, 0, 0), .02).rotation_euler = (math.pi / 2, 0, 0)
        tail = box("bubble tail", .04, .004, .04, self.bubble_e, M["bubble"], (-.04, 0, -.07), .003); tail.rotation_euler = (math.pi / 2, math.radians(45), 0) if False else (0, 0, math.radians(45))
        text("...", .08, self.bubble_e, M["ink"], (0, -.004, .02), depth=.004)
        # the coin meter beside the telephone
        self.meter = empty("coin meter", e); self.meter.location = (.14, -.10, .55 + GAP)
        lathe("meter tube", [(1e-4, 0), (.02, 0), (.02, .18), (1e-4, .18)], self.meter, [M["tube"]], (0, 0, 0), n=20, smooth=False).visible_shadow = False
        box("meter foot", .07, .07, .012, self.meter, BRASS, (0, 0, -.012 + 0.0), .003)
        self.coins = []
        for i in range(6):
            cn = lathe(f"coin {i}", [(1e-4, 0), (.016, 0), (.016, .005), (1e-4, .005)], self.meter, [BRASS], (0, 0, .004 + i * .009), n=20); self.coins.append(cn)
        self.c0 = [c.location.copy() for c in self.coins]

    def lift(self, u):
        """The receiver rises 0.06 off its hook and turns 20 degrees to the doll (u 0 to 1)."""
        k = sm(u); self.rec.location = self.rec0 + Vector((-.05 * k, 0, .06 * k)); self.rec.rotation_euler = (0, math.radians(-20 * k), 0)

    def strip(self, k, u, back=False):
        """Strip k on the wire at u (0 base, 1 cloud); k 1 goes from the cloud to the base."""
        s = self.strips[k]; v = cl(u) if k == 0 else 1 - cl(u); f = v * (len(self.pts) - 1); i = min(int(f), len(self.pts) - 2)
        p = self.pts[i].lerp(self.pts[i + 1], f - i); dv = (self.pts[i + 1] - self.pts[i]); s.location = p + Vector((0, 0, .03))
        s.rotation_euler = (0, 0, 0); state.vis(s, 0 < u < 1)

    def coin(self, u):
        """The top coin drops out of the bottom of the meter (u 0 to 1) and falls to the floor; the others stay in the tube."""
        c = self.coins[-1]; z0 = self.c0[-1].z
        c.location = (0, 0, z0 - (z0 + .55 - GAP - .004) * inc(u) * 0 - .55 * cl(u) ** 2 * 0)
        c.location = (0, 0, lerp(z0, -.55 + .003, cl(u) ** 2)) if u > 0 else self.c0[-1]
        c.rotation_euler = (0, 0, 0)
        state.vis(c, u < .999)

    def bubble(self, at, u):
        """The speech bubble pops over `at`: it grows to 1 (outb) and faces the camera (the facade turns it)."""
        k = outb(u); self.bubble_e.location = at; state.vis(self.bubble_e, k > 1e-3)
        if k > 1e-3: self.bubble_e.scale = (k, k, k)


class Oracle(Actor):
    """The cloud: 7 white balls (radius 0.18 to 0.30, roughness 1, emission 0.15) in a flat group 0.9 wide, with a plain doll inside (the kit lathe at
    1.00 high, pale grey, alpha 0.8, closed eyes) and a scroll (a cream strip 0.12 wide that hangs 0.25). .drift(u) moves it off stage (+x, 1 s)."""
    def __init__(self, at, key="cloud_oracle"):
        from . import dolls
        super().__init__(key, at, centre=(0, 0, 0), lsize=.09, plate_at=(0, -.5, -.6))
        M = _m(); e = self.e
        for i, (x, z, r) in enumerate(((-.36, -.04, .22), (-.20, .08, .28), (.0, .12, .30), (.20, .06, .27), (.38, -.02, .21), (-.10, -.10, .2), (.14, -.12, .22))):
            ball(f"cloud puff {i}", r, e, M["cloud"], (x, .22, z))
        mt = mat("g1 cloud doll glass", hexc("#C9CED6"), 0, .6, .2); mt.surface_render_method = "BLENDED"; mt.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .8
        b = empty("cloud doll body", e); b.scale = (.2083, .2083, .2083); b.location = (0, -.05, -.45)
        for nm, me in (("cloud doll bot", dolls.BOT), ("cloud doll top", dolls.TOP)):
            c = me.copy(); c.materials.clear(); c.materials.append(mt); c.materials.append(mt); o = obj(nm, c, b); o.visible_shadow = False
        for sx in (-1, 1):
            ey = ball("cloud doll eye", .05, b, M["ink"], (sx * .17, -.60, 1.86)); ey.scale = (1, .25, .22)
        self.scroll = empty("oracle scroll", e); self.scroll.location = (0, -.30, -.12)
        box("scroll paper", .12, .004, .25, self.scroll, M["paper"], (0, 0, -.25), .0008)
        lathe("scroll roll", [(1e-4, 0), (.014, 0), (.014, .12), (1e-4, .12)], self.scroll, [M["paper"]], (0, 0, 0), n=12).rotation_euler = (0, math.pi / 2, 0)
        self.at = Vector(at)

    def drift(self, u):
        self.e.location = self.at + Vector((6.0 * sm(u), 0, 0))


# ------------------------------------------------------------------ stand-in rows and the shared scene helpers
def _t(zone, t0, t1, s, label=None):
    from types import SimpleNamespace as NS
    return NS(zone=zone, t0=t0, t1=t1, text=s, label=label, roll=None, colour=None, src=s)


def row_for(sid, build):
    """The stand-in row built by build() while story.py has no captions for the scene (the skeleton row has a TITLE only); else None."""
    import importlib
    try:
        s = importlib.import_module("story").scene(sid)
        if any(x.zone == "CAP" for x in s.texts): return None
    except Exception: pass
    return build()


def standin(sid, title, length, keys, texts, plates, see, tables=None, marks=None):
    from types import SimpleNamespace as NS
    P = [NS(t=t, obj=o, text=s, src=s) for t, o, s in plates]
    S = [NS(t=t, obj=o) for t, o in see]
    return NS(id=sid, title=title, k=None, t0=0.0, len=length, start=("rest", "KV"), end=("rest", "KV"), keys=keys, texts=[_t(*x) for x in texts], plates=P,
              hops=[], demo=[], hero=None, studs={}, marks=marks or {}, see=S, sounds=[], tables=tables or {}, air="grey-blue", rows={"all": (0, length)}, leads=[])


def key(t, k): return (t, *k)


def set_hand(S, names):
    """The cards of the trial doll's rack (the stage makes the default hand; this changes the faces, in build() only)."""
    for r, n in zip(S.rack.cards, names): r.children[0].data = cards.small(n)
    S.rack.hand = list(names)


# ------------------------------------------------------------------ painted marks of the trial dolls (flat shapes in ink, 2 mm over the body)
def _ink(): return _m()["ink"]


def mark_glasses(doll):
    """A painted pair of dark glasses across the eyes (B14b): two ovals and a bridge on the head, in the lathe units of the doll body.
    A pawn doll gets its glasses from b14looks.hacker, so it gets nothing here."""
    if getattr(doll, "pawn", False): return
    M = _m()
    for sx in (-1, 1):
        o = ball("glasses lens", .11, doll.top, M["ink"], doll.on_head(sx * .17, 1.86, -.012)); o.scale = (1, .16, .62)
    box("glasses bridge", .08, .01, .018, doll.top, M["ink"], doll.on_head(0, 1.875, -.012) - Vector((0, 0, .009)), 0)


def mark_medal(doll, key="medal"):
    """A painted medal on the chest: a gold disc with a red ribbon (B14c front doll).
    A pawn doll wears the 3D medal of b14looks.medal (TrialStage dresses it), so it gets nothing here."""
    if getattr(doll, "pawn", False): return
    M = _m()
    d = ball(key + " disc", .13, doll.chest, M["gold"], (0, -.742, 1.22)); d.scale = (1, .14, 1)
    for sx in (-1, 1):
        r = box(key + " ribbon", .05, .01, .24, doll.chest, M["red"], (sx * .045, -.745, 1.30), 0); r.rotation_euler = (0, sx * math.radians(18), 0)


def mark_crown(doll, key="crown"):
    """A painted crown on the chest: a gold band with three points (B14c back doll).
    A pawn doll gets the look "B14c2" instead: its base paint and the 3D gold crown of b14looks.crown."""
    if getattr(doll, "pawn", False):
        from . import b14looks
        return b14looks.dress(doll, "B14c2")
    M = _m(); box(key + " band", .24, .01, .05, doll.chest, M["gold"], (0, -.742, 1.18), 0)
    for sx in (-1, 0, 1): c = box(key + " point", .06, .01, .08, doll.chest, M["gold"], (sx * .09, -.745, 1.23), 0); c.rotation_euler = (0, math.radians(45) * 0 + 0, 0)


def mark_dna(doll):
    """A painted DNA twist on the chest: two ink waves with rungs (B14d)."""
    M = _m(); n = 14; z0 = 1.12
    for ph in (0, math.pi):
        pts = [(.07 * math.sin(i / n * 2.4 * math.pi + ph), -.744, z0 + .26 * i / n) for i in range(n + 1)]
        obj("dna strand", tube_mesh("dna strand", pts, .009, 5), doll.chest, [M["ink"]])
    for i in range(1, n, 2): box("dna rung", .09 * abs(math.cos(i / n * 2.4 * math.pi)) + .01, .008, .008, doll.chest, M["ink"], (0, -.744, z0 + .26 * i / n), 0)


def mark_hole(doll):
    """A painted round hole at the mouth (B14e): a black disc. A pawn doll has the CRT head of b14looks.crt, so it gets nothing here."""
    if getattr(doll, "pawn", False): return
    d = ball("mouth hole", .07, doll.top, _m()["ink"], doll.on_head(0, 1.675, -.012)); d.scale = (1, .14, .8)


def mark_receiver(doll):
    """A painted telephone receiver on the chest (B14f): a rod with two cups, tilted.
    A pawn doll holds the 3D receiver of b14looks.receiver (TrialStage dresses it), so it gets nothing here."""
    if getattr(doll, "pawn", False): return
    M = _m(); e = empty("receiver mark", doll.chest); e.location = (0, -.744, 1.28); e.rotation_euler = (0, math.radians(35), 0)
    box("mark rod", .04, .008, .26, e, M["ink"], (0, 0, -.13), 0)
    for z in (-.0, -.26): box("mark cup", .11, .008, .07, e, M["ink"], (0, 0, z - .035), 0)
