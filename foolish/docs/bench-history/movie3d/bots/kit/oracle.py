"""M26 the Oracle (STORYBOARD_BOTS.md lines 725-745, BP-O): the Oracle doll, its pole and lantern, the balcony, the result bars,
the helpers, the browser frame and the memory lever. Make all of these in build(); every pose method is a pure function of its arguments.

Units are metres, x right, y away from the camera, z up. Each origin is the centre of the base on the surface under it.
All words come from the caller (story.py). Nothing here draws a random number.

    d = oracle.Doll()                       # 1.40 high; a CityDoll, so waddle(), tilt(), turn() work; d.lean(x) lowers the pole
    lan = oracle.Lantern(); lan.hang(d, t)  # the lantern at the end of the pole, with its swing; lan.door(u); lan.light(x); lan.chip(x)
    b = oracle.Balcony(); b.put((0, 1.30, 0))
    bar = oracle.Bar("bar 1", loc); bar.set(value, error, u, worst=, best=); bar.chip("gold", u)
    oracle.Helper("helper 1"), oracle.Frame(), oracle.Lever(), oracle.Reel(), oracle.crate("oracle.wasm")

Changes against the sheet, because the sheet values collide (RULES: no collisions):
    the balcony is 0.96 deep (sheet 0.70) and its rail stands 0.04 behind the front edge: the doll is 1.00 wide at the height of the
    rail top, so at 0.70 the doll would stand in the rail. The doll stands 0.54 behind the rail line.
    the pole leans 75 degrees from the vertical (sheet 55): at 55 degrees the lantern would hang at z 3.0, not over the table at z 2.5.
    the whisker of a bar has the bar's own scale (0.50 for worst minus best), so the error of 0.005 is a short whisker that is true
    to the bar; the sheet's "40 times the error" makes the error longer than the gaps between the bars."""
import math

import bpy
from mathutils import Matrix, Vector

from . import citydolls, mats, state
from .actor import Actor, chain
from .citydolls import LIFT, halves, lac, painted_img, radius, rod, slab, star_pts, wire
from .ease import cl, outb, seg, sm, smer
from .mats import BRASS, CREAM, GOLD, INK, hexc
from .mesh import ball, box, empty, lathe, link, obj, ring, text
from .world import RIG

D = bpy.data

BLUE, RED, STAR = "#141B4A", "#C8102E", "#E2B33C"
H = 1.40                            # the Oracle doll
S = H / 2.20                        # its scale against a city doll
HELPER_H = .40
POLE_R, POLE_L = .012, 1.10         # metres
LEAN = 75                           # degrees from the vertical, at rest over the table
CAGE_W, CAGE_H = .12, .22
CHAIN = .05
SPOT_DEG = 38
SWING_DEG, SWING_T = 4.0, 3.0
CHIP = {"gold": "#E2B33C", "green": "#1E9E5A", "amber": "#F0A020", "red": "#C8102E"}
BAR_W, BAR_D, BAR_LO, BAR_SPAN = .08, .04, .10, .50

BAL_W, BAL_D, BAL_T, BAL_Z = 2.60, .96, .08, 1.90      # the gallery floor: width, depth, thickness, top
RAIL_H, RAIL_IN = .30, .04
SHEET = set()                       # the part names under the doll root (gate G9), filled as the parts are made


def _quiet(o):
    for x in [o] + list(o.children_recursive): x.visible_shadow = False
    return o


def _glassm(cache={}):
    if "g" not in cache:
        m = mats.glass("lantern glass", hexc("#FFE2A0"), .4); b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Emission Color"].default_value = (*hexc("#FFE2A0"), 1); b.inputs["Emission Strength"].default_value = .6
        cache["g"] = m
    return cache["g"]


def _shell(name, R, front, bottom, parent, m, n=48):
    """A ball shell of radius R about the origin, cut at y = -front and under z = -bottom, 0.02 thick (the hood)."""
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=n, v_segments=n // 2, radius=R)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -front or v.co.z < -bottom], context="VERTS")
    me = D.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = obj(name, me, parent, [m]); s = o.modifiers.new("th", "SOLIDIFY"); s.thickness = .02; s.offset = 1
    return o


# ---------------------------------------------------------------- the Oracle doll
class _NoRack:
    def face(self, u): pass


class Doll(citydolls.CityDoll):
    """The Oracle doll: the two lathe halves in midnight blue with gold stars and a red hem (the paint oracle.png), a felt hood with a
    gold rim, and a pole fixed to the bottom half. It has the motions of a city doll; its walk is Moscow's with a step of 0.10.
    pole=False: the helper (no pole; a small lantern on its belly)."""
    def __init__(self, key="oracle", h=H, pole=True, parent=None):
        self.i, self.city, self.scale = 7, key, h / 2.20; c = key
        self.unit = state.hidden(empty(c + " unit", parent or RIG))
        self.base = empty(c + " base", self.unit)
        self.e = empty(c + " doll", self.unit)
        bm, tm = halves()
        paint = painted_img("oracle paint", mats.bots_img("oracle.png"), mats.bots_img("oracle_m.png", True), BLUE)
        self.bot = obj(c + " bot", bm, self.e)
        self.top = obj(c + " top", tm, self.e); self.top.location = (0, 0, citydolls.SEAM)
        self._slots(self.bot, paint); self._slots(self.top, paint)
        self.tz = empty(c + " top frame", self.top); self.tz.location = (0, 0, -citydolls.SEAM)
        self.parts, self.hat, self.swing, self.glows = {}, None, {}, []
        self.plinth, self.plinth_on, self.rack = None, False, _NoRack()
        # the hood: felt in the same blue, a ball shell about the head, cut at the face, with a gold rim along the cut
        hz, hr = 1.83 * citydolls.K, .615 * citydolls.K
        hood = empty(c + " hood", self.tz); hood.location = (0, .04, hz)
        R, front = hr + .06, .26
        self.part("hood", _shell(c + " hood felt", R, front + .04, .42, hood, citydolls.felt(BLUE)))
        r = math.sqrt(R * R - (front + .04) ** 2)
        pts = [Vector((r * math.cos(a), -front - .04 - .012, r * math.sin(a))) for a in [math.radians(-50 + k * 5) for k in range(57)]]
        self.part("hood rim", wire(c + " hood rim", [p for p in pts if p.z > -.42], .022, hood, GOLD, 4))
        self.lantern_belly = None
        if pole:
            zb = .88; yb = -radius(zb) - .006
            self.pivot = empty(c + " pole pivot", self.e); self.pivot.location = (0, yb, zb)
            L = POLE_L / self.scale
            self.part("pole", rod(c + " pole", (0, 0, -.10), (0, 0, L), POLE_R / self.scale, self.pivot, citydolls.wood("#8A5A34"), 12))
            self.part("pole cap", ball(c + " pole cap", POLE_R * 1.8 / self.scale, self.pivot, BRASS, (0, 0, L)))
            self.tip = empty(c + " pole tip", self.pivot); self.tip.location = (0, 0, L + POLE_R * 1.8 / self.scale)
        else:       # the helper: a small brass lantern painted on the belly is a real one, 0.05 high, held at the belly
            zb = .80; yb = -radius(zb)
            hl = empty(c + " belly lantern", self.e); hl.location = (0, yb - .02 / self.scale * .5, zb); hl.scale = (1 / self.scale,) * 3
            k = .05 / CAGE_H
            box(c + " belly cage", CAGE_W * k, CAGE_W * k, CAGE_H * k, hl, BRASS, (0, -CAGE_W * k / 2, -CAGE_H * k / 2), .002)
            g = box(c + " belly glow", CAGE_W * k * .7, .002, CAGE_H * k * .6, hl, citydolls.glow("#FFE2A0", 3), (0, -CAGE_W * k - .001, -CAGE_H * k * .3), 0)
            self.part("belly lantern", hl); self.lantern_belly = g
        SHEET.update(o.name for o in self.e.children_recursive)
        state.name(key, self.unit); state.name("doll " + key, self.e)
        self._acc = None
        self.lean_u = 1.0

    def walk(self, t, t0, t1, frm, to, n):
        """The waddle of 4.3 in n steps from frm to to (offsets in x and y), from t0 to t1: before t0 it stands at frm."""
        u = cl((t - t0) / (t1 - t0)); p = Vector((*frm, 0)).lerp(Vector((*to, 0)), sm(u)); ph = u * n * math.pi; k = 1.0 if 0 < u < 1 else 0.0
        self.add(p.x, p.y, 0, roll=math.radians(6) * math.sin(ph) * k, yaw=math.radians(4) * math.sin(ph) * k)

    def lean(self, x):
        """The pole goes from raised (x 0, 50 degrees) to its rest over the table (x 1, LEAN degrees). Call it after the motions."""
        self.pivot.rotation_euler = (math.radians(50 + (LEAN - 50) * x), 0, 0)

    def idle(self, t, w=1.0):
        """A slow tilt of 3 degrees toward the table, period 6 s."""
        self.add(pitch=math.radians(3) * w * .5 * (1 - math.cos(t / 6 * math.tau)))

    def gesture(self, t, t0): self.tilt(t, t0, 6, .3, .3, .3)


# ---------------------------------------------------------------- the lantern
class Lantern:
    """The brass lantern: a box cage 0.12 x 0.12 x 0.22, four glass panes (one is a door on a hinge), a cone roof with a ring, the green
    chip "Converged" on the roof, and a spot light of 38 degrees. Inside: a tiny Moscow (0.12), two tiny tracks and a brass stick.
    The origin is the ring at the top; the cage hangs under it on a short chain."""
    def __init__(self, key="lantern", inside=True):
        self.key = key; self.e = state.hidden(empty(key, RIG)); state.name(key, self.e)
        self.body = empty(key + " body", self.e); self.body.location = (0, 0, -CHAIN)       # it swings about the ring
        w, h = CAGE_W, CAGE_H; zt = -.035; zb = zt - h
        for k in range(3): ring(f"{key} chain {k}", .008, .002, self.e, BRASS, (0, 0, -.012 - k * .014), ((k % 2) * math.pi / 2, 0, 0), 12)
        cage = empty(key + " cage", self.body); cage.location = (0, 0, zb)
        self.cage = cage
        box(key + " floor", w + .016, w + .016, .012, cage, BRASS, (0, 0, -.012), .003)
        box(key + " top", w + .016, w + .016, .012, cage, BRASS, (0, 0, h), .003)
        for sx in (-1, 1):
            for sy in (-1, 1): box(key + " post", .01, .01, h, cage, BRASS, (sx * w / 2, sy * w / 2, 0), .002)
        gm = _glassm()
        for a in (math.pi / 2, math.pi, -math.pi / 2):
            p = empty(key + " pane", cage); p.rotation_euler = (0, 0, a)
            _quiet(box(key + " glass", w - .012, .003, h - .012, p, gm, (0, -w / 2, .006), 0))
        self.hinge = empty(key + " door hinge", cage); self.hinge.location = (-w / 2 + .004, -w / 2 - .004, 0)
        _quiet(box(key + " door", w - .014, .003, h - .012, self.hinge, gm, ((w - .014) / 2 + .004, 0, .006), 0))
        box(key + " door frame", .006, .006, h - .012, self.hinge, BRASS, (w - .008, 0, .006), .001)
        lathe(key + " roof", [(1e-4, 0), ((w + .02) * .72, 0), (.01, .07), (1e-4, .07)], self.body, [BRASS], (0, 0, zt - .002), n=4, smooth=False).rotation_euler = (0, 0, math.pi / 4)
        ring(key + " ring", .016, .004, self.e, BRASS, (0, 0, 0), (math.pi / 2, 0, 0), 16)
        self.chip_m = lac("#1E9E5A", .1, 1, es=2.0)
        self.chip_o = empty(key + " chip", self.body); self.chip_o.location = (.035, -.035, zt + .036)
        c = citydolls.cyl(key + " chip disc", .03, .006, self.chip_o, self.chip_m, (0, 0, 0), 24); c.rotation_euler = (math.radians(-35), 0, 0)
        state.hidden(self.chip_o)
        # the candle light inside, and the spot light that falls on the table
        lamp = D.lights.new(key + " glow", "POINT"); lamp.color = hexc("#FFE2A0"); lamp.energy = 2.0; lamp.shadow_soft_size = .02; lamp.use_shadow = False
        self.glow = link(D.objects.new(key + " glow", lamp), cage); self.glow.location = (0, 0, h * .8)
        sp = D.lights.new(key + " spot", "SPOT"); sp.color = hexc("#FFE2A0"); sp.energy = 0; sp.spot_size = math.radians(SPOT_DEG); sp.spot_blend = .2
        sp.shadow_soft_size = .03
        self.spot = link(D.objects.new(key + " spot", sp), RIG)
        self.mini = None
        if inside:          # tiny Moscow, two tiny tracks and the brass stick
            m = self.mini = citydolls.make(7, .12 / 2.20, plinth=False, parent=cage)
            self.tracks = []
            for j in range(2):
                tr = empty(f"{key} tiny track {j}", cage); tr.location = (-.015 + j * .045, -.030, LIFT); tr.rotation_euler = (0, 0, math.pi / 2)
                box(f"{key} tiny board {j}", .10, .028, .006, tr, citydolls.wood("#6B4226"), (0, 0, 0), .001)
                box(f"{key} tiny groove {j}", .09, .004, .002, tr, INK, (0, 0, .006), 0)
                hb = empty(f"{key} tiny horse {j}", tr); hb.location = (-.02 + .03 * j, 0, .008)
                box(f"{key} tiny horse body {j}", .02, .006, .010, hb, lac("#1F4E9A" if j == 0 else "#F08A24"), (0, 0, .004), .001)
                box(f"{key} tiny horse head {j}", .008, .005, .010, hb, lac("#1F4E9A" if j == 0 else "#F08A24"), (.011, 0, .010), .001)
                self.tracks.append(tr)
            st = box(key + " tiny stick", .05, .006, .003, cage, BRASS, (.0, -.048, LIFT), .0005); st.rotation_euler = (0, 0, .3)

    def hang(self, tip, t, swing=1.0):
        """The ring at the world point tip (the pole tip); the cage swings by +-4 degrees with a period of 3 s."""
        self.e.location = tip; state.vis(self.e, True)
        a = math.radians(SWING_DEG) * swing * math.sin(t / SWING_T * math.tau)
        self.body.rotation_euler = (a, a * .35, 0)

    def door(self, u):
        """0 shut, 1 open by 100 degrees (it turns out toward the camera about its left edge)."""
        self.hinge.rotation_euler = (0, 0, -math.radians(100) * smer(u))

    def chip(self, x):
        """The green chip "Converged" lights: 0 off (hidden), 1 lit with outb."""
        state.grow(self.chip_o, outb(cl(x)))

    def light(self, at, x, energy=450.0):
        """The spot points from the cage at the world point `at` with strength x (0 to 1)."""
        p = chain(self.cage).translation - Vector((0, 0, .025))           # under the cage floor, so that the floor casts no shadow on the table
        self.spot.location = p; self.spot.rotation_euler = (Vector(at) - p).to_track_quat("-Z", "Y").to_euler()
        self.spot.data.energy = energy * cl(x)
        self.glow.data.energy = 2.0 * (.3 + .7 * cl(x))


# ---------------------------------------------------------------- the balcony
class Balcony(Actor):
    """A gallery floor of dark wood at z 1.90 on two turned posts at x +-1.30, a rail 0.30 high on 12 turned balusters, and a red runner
    cloth over the middle of the rail. Its origin is the floor centre (x, y) on the stage floor."""
    def __init__(self, key="balcony", loc=(0, 1.30, 0)):
        super().__init__(key, loc, centre=(0, 0, BAL_Z), port=(0, 0, BAL_Z), lsize=.12, plate_at=(0, -.8, 1.6))
        e = self.e; wd = citydolls.wood("#3B2414"); W, Dp = BAL_W, BAL_D
        box(key + " floor", W, Dp, BAL_T, e, wd, (0, 0, BAL_Z - BAL_T), .01)
        for sx in (-1, 1):
            lathe(key + " post", [(.10, 0), (.10, .04), (.07, .06), (.05, .30), (.08, .60), (.05, .95), (.07, 1.30), (.05, 1.60), (.09, BAL_Z - BAL_T - .03),
                                  (.09, BAL_Z - BAL_T), (1e-4, BAL_Z - BAL_T)], e, [wd], (sx * 1.30, 0, 0), n=20)
        ry = -Dp / 2 + RAIL_IN; z0 = BAL_Z
        box(key + " rail", W - .04, .05, .04, e, wd, (0, ry, z0 + RAIL_H - .04), .008)
        box(key + " rail foot", W - .04, .05, .03, e, wd, (0, ry, z0 + LIFT), .006)
        for k in range(12):
            x = -W / 2 + .10 + k * (W - .20) / 11
            lathe(key + " baluster", [(.02, 0), (.022, .03), (.014, .08), (.026, .15), (.014, .22), (.02, RAIL_H - .07), (1e-4, RAIL_H - .07)],
                  e, [wd], (x, ry, z0 + .03 + LIFT), n=12)
        # the runner: red felt over the middle of the rail, hanging 0.20 down the front
        run = citydolls.felt("#7A0E1E"); rw = .70
        box(key + " runner top", rw, .07, .006, e, run, (0, ry, z0 + RAIL_H + LIFT), .002)
        box(key + " runner front", rw, .006, .22, e, run, (0, ry - .035 - .003 - LIFT, z0 + RAIL_H - .21), .002)
        for k in range(9): ball(key + " runner tassel", .008, e, GOLD, (-rw / 2 + .04 + k * (rw - .08) / 8, ry - .042, z0 + RAIL_H - .222))
        self.rail_y = ry

    def front(self):
        """The world point on the rail top, middle."""
        return Vector(self.loc) + Vector((0, self.rail_y, BAL_Z + RAIL_H))


# ---------------------------------------------------------------- the result bar
class Bar:
    """A cream bar 0.08 wide and 0.04 deep behind a candidate stand; its height is 0.10 + 0.50 (worst - value) / (worst - best).
    On its top a brass whisker with two end caps (half length: the error on the bar's scale); a chip lands on its top."""
    def __init__(self, key, loc):
        self.key = key; self.e = state.hidden(empty(key, RIG)); self.e.location = loc; state.name(key, self.e)
        self.col = empty(key + " column", self.e)
        box(key + " body", BAR_W, BAR_D, 1.0, self.col, lac("#F3E2BD", .45, .3), (0, 0, 0), 0)
        self.wh = empty(key + " whisker", self.e)
        r = citydolls.cyl(key + " whisker rod", .006, 2.0, self.wh, BRASS, (0, -BAR_D / 2 - .012, -1.0), 10)       # scaled to 2 L in pose
        self.caps = []
        for s in (-1, 1):
            c = empty(f"{key} cap {s}", self.wh); box(key + " cap", .05, .012, .008, c, BRASS, (0, -BAR_D / 2 - .012, -.004), .002); self.caps.append(c)
        self.rodo = r
        self.chip_e = empty(key + " chip", self.e)
        self.chip_m = lac("#E2B33C", .2, 1, es=.4)
        citydolls.cyl(key + " chip disc", .045, .01, self.chip_e, self.chip_m, (0, 0, 0), 32)
        state.hidden(self.chip_e)
        self.top = BAR_LO

    @staticmethod
    def height(value, worst, best): return BAR_LO + BAR_SPAN * (worst - value) / (worst - best)

    def set(self, value, error, u, worst, best, err_scale=None):
        """u 0 to 1: the bar grows from the felt to its height; error in value units."""
        h = max(1e-3, self.height(value, worst, best) * smer(u)); self.top = h
        self.col.scale = (1, 1, h); state.vis(self.e, u > 1e-3)
        L = BAR_SPAN * error / (worst - best) if err_scale is None else err_scale * error
        on = u > .6 and L > 1e-3
        self.wh.location = (0, 0, h); self.rodo.location.z = -max(L, 1e-3); self.rodo.scale = (1, 1, max(L, 1e-3)); state.vis(self.wh, on)
        for c, s in zip(self.caps, (-1, 1)): c.location = (0, 0, s * L)

    def chip(self, hx, x):
        """A chip of colour hx drops 0.15 onto the bar top with outb; x 0 to 1."""
        if x <= 0: state.vis(self.chip_e, False); return
        mats.dial(self.chip_m, "Base Color").default_value = (*hexc(hx), 1); mats.dial(self.chip_m, "Emission Color").default_value = (*hexc(hx), 1)
        self.chip_e.location = (0, 0, self.top + LIFT + .15 * (1 - outb(x))); state.vis(self.chip_e, True)


# ---------------------------------------------------------------- the browser frame
class Frame(Actor):
    """A flat brass frame on the floor, 1.80 x 2.00, with a bar 0.12 deep at its top that carries three small discs (a window's buttons).
    loc is the centre of the frame on the floor."""
    def __init__(self, key="browser", loc=(-2.0, -.9, 0), w=1.80, d=2.00):
        super().__init__(key, loc, centre=(0, 0, .1), port=(0, 0, .02), lsize=.12, plate_at=(0, d / 2 - .06, .03))
        e = self.e; b = .035
        for sy in (-1, 1): box(key + " edge", w, b, .012, e, BRASS, (0, sy * (d / 2 - b / 2), LIFT), .003)
        for sx in (-1, 1): box(key + " edge", b, d - 2 * b, .012, e, BRASS, (sx * (w / 2 - b / 2), 0, LIFT), .003)
        box(key + " title bar", w - 2 * b, .12, .010, e, lac("#3B2414", .5, .3), (0, d / 2 - b - .06, LIFT), .003)
        for k, hx in enumerate(("#E0504A", "#E8B030", "#4CB050")):
            citydolls.cyl(f"{key} button {k}", .025, .006, e, lac(hx, .3, .8), (-w / 2 + .10 + k * .07, d / 2 - b - .06, .010 + 2 * LIFT), 20)
        self.w, self.d = w, d


# ---------------------------------------------------------------- the memory lever
class Lever(Actor):
    """A brass lever 0.20 long on a base with two engraved places. pull(u): 0 is "memory on" (left), 1 is "memory off" (right)."""
    def __init__(self, key="lever", loc=(0, 0, 0)):
        super().__init__(key, loc, centre=(0, 0, .1), port=(0, 0, .1), lsize=.08, plate_at=(0, -.12, .25))
        e = self.e
        box(key + " base", .16, .06, .025, e, citydolls.wood("#3B2414"), (0, 0, 0), .004)
        box(key + " slot", .10, .012, .004, e, INK, (0, 0, .025 + LIFT), 0)
        self.stops = []
        for s in (-1, 1):
            p = empty(f"{key} stop {s}", e); p.location = (s * .055, -.022, .025); self.stops.append(p)
            ball(key + " stop", .008, p, GOLD, (0, 0, .004))
        self.arm = empty(key + " arm", e); self.arm.location = (0, 0, .03)
        rod(key + " arm rod", (0, 0, 0), (0, 0, .20), .007, self.arm, BRASS, 10)
        ball(key + " knob", .02, self.arm, lac("#C8102E", .25, 1), (0, 0, .20))

    def pull(self, u):
        self.arm.rotation_euler = (0, math.radians(30 - 60 * sm(u)), 0)

    def knob(self):
        return chain(self.arm) @ Vector((0, 0, .20))


# ---------------------------------------------------------------- the tape reel
class Reel(Actor):
    """A small reel of paper tape on a stand that feeds the moves of the replay to the table (the tape of the replay).
    turn(a): the reel angle in radians. The tape runs from the reel to the table rim."""
    def __init__(self, key="reel", loc=(0, 0, 0), to=(0, 0, 0)):
        super().__init__(key, loc, centre=(0, 0, .3), port=(0, 0, .3), lsize=.10, plate_at=(0, -.2, .6))
        e = self.e; wd = citydolls.wood("#6B4226")
        box(key + " foot", .22, .14, .03, e, wd, (0, 0, 0), .006)
        for s in (-1, 1): box(key + " cheek", .02, .05, .30, e, wd, (s * .06, 0, .03), .004)
        self.hub = empty(key + " hub", e); self.hub.location = (0, 0, .28)
        for s in (-1, 1):
            d = citydolls.cyl(key + " flange", .11, .006, self.hub, BRASS, (s * .035, 0, 0), 32); d.rotation_euler = (0, math.pi / 2, 0)
        p = citydolls.cyl(key + " paper", .085, .06, self.hub, mats.PAPER, (-.03, 0, 0), 32); p.rotation_euler = (0, math.pi / 2, 0)
        for k in range(4): box(key + " spoke", .004, .16, .012, self.hub, BRASS, (.039, 0, -.006), 0).rotation_euler = (k * math.pi / 4, 0, 0)
        a = Vector((0, -.085, .28)); b = Vector(to) - Vector(loc)
        pts = [a.lerp(b, k / 12) + Vector((0, 0, .05 * math.sin(math.pi * k / 12))) for k in range(13)]
        me = D.meshes.new(key + " tape"); V, F = [], []
        for k, q in enumerate(pts):
            V += [q + Vector((-.025, 0, 0)), q + Vector((.025, 0, 0))]
            if k: F.append((2 * k - 2, 2 * k - 1, 2 * k + 1, 2 * k))
        me.from_pydata(V, [], F); obj(key + " tape", me, e, [mats.PAPER]).modifiers.new("th", "SOLIDIFY").thickness = .002

    def turn(self, a): self.hub.rotation_euler = (a, 0, 0)


def crate(stencil, key="oracle crate", loc=(0, 0, 0)):
    """The module crate with a stencil: BP-H's turn.Crate (M25). Its lid(u) opens it: 0 shut, 1 open."""
    from . import turn
    c = turn.Crate(stencil, loc, key); c.lid = c.open
    return c
