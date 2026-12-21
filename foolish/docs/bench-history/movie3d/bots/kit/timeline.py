"""M24 of STORYBOARD_BOTS.md: the time rail, the size block and the two-arc clock. B19 uses all three; B14 uses a small Clock2 (the distilled toy).

Make each object in build(). Each pose method is a pure function of its arguments: the scene gives a time or a share, and nothing is kept
from one frame to the next. This file holds no words that show on screen: the caller gives them from story.py.

Places are in rig units, on the floor (z 0). A face looks to -y, at the camera.
    rail = timeline.Rail(stops=[("10 June", "439412a3"), ...], months=[("June", 0, 1), ...])
    rail.pose(run, bands, spot=i)                   run, bands: 0 to 1; spot: the stop that the spot light shows, or None
    b = timeline.Block([56, 10], (x, y), sign="56 MB to 10 MB")
    b.pose(b.u(t, [t0]), sign=..., dim=...)         u: 0 before the first step, 1 after it, 2 after the second step
    c = timeline.Clock2(2008, 1410, (x, y), sign="...")
    c.pose(t, t0)                                   the hand sweeps the grey arc from t0, then the gold arc"""
import math

import bpy
from mathutils import Vector

from . import state
from .ease import cl, lerp, outb, seg, sm, smer
from .mats import BRASS, CREAM, GOLD, INK, LABEL, LEATHER, dial, hexc, mat
from .mesh import box, empty, lathe, link, obj, plate, ring, text, width
from .world import RIG

D = bpy.data

# The places of sheet M24 and scene B19.
X0, STEP, STOPS = -5.80, 1.45, 9            # stop i stands at x = X0 + STEP * i
RAIL_X, RAIL_Y, RAIL_Z = 6.50, .40, .05     # the rail goes from -RAIL_X to RAIL_X at y RAIL_Y; RAIL_Z is the middle of the bar
POST_H = .50                                # a stop post
PLATE_W, PLATE_H = .44, .16                 # the smallest commit plate on a post
BAND_Y, BAND_D = -.35, .25                  # the middle and the depth of a month band
BAND_TILT = math.radians(22)                # a month band that has risen stands at this angle, so that its word reads from 24 degrees up
EDGE = .60                                  # the edge of a size block before its change
SHRINK = .8                                 # the time of one step of a size block, s
SWEEP, BACK, ARC = 1.2, .3, 300.0           # the hand: the grey arc in SWEEP s, then back to the top in BACK s; the grey arc is ARC degrees
DIM = .40                                   # the brightness of the words of a stop that the camera left
LIFT = .003                                 # a part that stands on a surface stands this much over it, so that no two faces are in one plane (no z-fighting)


def stop_x(i):
    """The x of stop i."""
    return X0 + STEP * i


_M = {}
def _mat(key):
    """The materials of this file, made at the first use (in build())."""
    if key not in _M:
        _M[key] = {
            "wood": lambda: mat("tl_wood", hexc("#D9B88A"), 0, .5, .3),
            "pages": lambda: mat("tl_pages", hexc("#F1E6CC"), 0, .7),
            "face": lambda: mat("tl_face", hexc("#F7F3EA"), 0, .45, .3),
            "grey": lambda: mat("tl_grey", hexc("#5B6170"), 0, .45, .3),
            "gold": lambda: mat("tl_gold_arc", (1, .50, .06), 1, .25, 0, emit=(1, .42, .04), es=1.4),
            "run": lambda: mat("tl_run", (0, 0, 0), emit=(1, .60, .16), es=7),
            "band": lambda: mat("tl_band", hexc("#F3E2BD"), 0, .6, .15),
            "bandink": lambda: mat("tl_bandink", hexc("#3A2412"), 0, .5),
            "groove": lambda: mat("tl_groove", hexc("#6E5235"), 0, .6),
        }[key]()
    return _M[key]


_N = [0]
def _auto(base):
    """A new object name for a prop without a key."""
    _N[0] += 1; return f"{base}{_N[0]}"


def _quiet(o):
    """A thin or small part casts no shadow (STORYBOARD 4.6)."""
    o.visible_shadow = False
    return o


def _rod(name, a, b, r, parent, m, n=8):
    """A round rod from point a to point b, in the units of the parent."""
    a, b = Vector(a), Vector(b); d = b - a
    o = lathe(name, [(r, 0), (r, d.length)], parent, [m], tuple(a), n=n, smooth=False)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return _quiet(o)


def _arc(name, R, deg, w, parent, m, z):
    """A flat arc on a clock face: from 12 o'clock, clockwise as the viewer sees it, deg degrees, at radius R. Its bevel_factor_end draws it."""
    c = D.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = w; c.bevel_resolution = 2; c.use_fill_caps = True
    c.bevel_factor_mapping_end = "SPLINE"
    n = max(8, round(deg / 6)); s = c.splines.new("POLY"); s.points.add(n)
    for i in range(n + 1):
        a = math.radians(deg) * i / n; s.points[i].co = (R * math.sin(a), R * math.cos(a), z, 1)
    c.materials.append(m)
    o = D.objects.new(name, c); bpy.context.scene.collection.objects.link(o); o.parent = parent; o.rotation_mode = "XYZ"
    return _quiet(o)


class _Words:
    """The lettering of one prop, with its own copy of the materials, so that one stop can dim while the next one is bright."""
    def __init__(self, root):
        self.socks = []
        for o in root.children_recursive:
            if o.type != "FONT": continue
            m = o.data.materials[0].copy(); o.data.materials[0] = m
            self.socks.append((dial(m, "Base Color"), tuple(dial(m, "Base Color").default_value), dial(m), dial(m).default_value))

    def dim(self, x):
        """x 1 is the normal brightness; DIM is the brightness of a stop that the camera left."""
        if x >= 1: return
        for bc, c, es, e in self.socks: bc.default_value = (c[0] * x, c[1] * x, c[2] * x, c[3]); es.default_value = e * x


def _sign(root, words, size, at, tilt, name):
    """A black plate with a gold edge (mesh.plate) that does not scale with the toy, and its own dimmer."""
    p = state.hidden(plate(root, words, size, at, tilt, name)); return p, _Words(p)


# ---------------------------------------------------------------- the rail
def post(i, date, hashes, parent=None):
    """The stop post i: a brass post POST_H high on a foot, and a black plate with the date and the short commit hash (or hashes, joined by ", ").
    The plate leans back 20 degrees for a camera 24 degrees up. Returns the root, at the stop on the rail."""
    e = empty(f"tl_post{i}", parent or RIG); e.location = (stop_x(i), RAIL_Y, LIFT)
    lathe(f"tl_post{i}_foot", [(.07, 0), (.07, .02), (.05, .035), (1e-4, .035)], e, [BRASS], n=24, smooth=False)
    _quiet(lathe(f"tl_post{i}_rod", [(.018, .03), (.018, POST_H - .02)], e, [BRASS], n=12, smooth=False))
    head = empty(f"tl_post{i}_head", e); head.location = (0, -.02, POST_H); head.rotation_euler = (-math.radians(20), 0, 0)
    d = text(date, .078, head, LABEL, (0, -.016, .112), depth=.008)
    h = text(hashes, .056 if ", " not in hashes else .048, head, CREAM, (0, -.016, .046), depth=.006)
    w = max(PLATE_W, width(d) + .08, width(h) + .08)
    box(f"tl_post{i}_ink", w, .024, PLATE_H, head, INK, (0, 0, 0), .006)
    box(f"tl_post{i}_gold", w + .022, .018, PLATE_H + .022, head, GOLD, (0, .008, -.011), .005)
    state.LABELS.extend([(d, date, e), (h, hashes, e)])
    return e


class Rail:
    """The time rail of sheet M24: a brass bar 13.0 long, a gold run of light in its top groove, nine stop posts and the month bands.
    stops = [(date, hashes)] in date order; months = [(name, first stop, last stop)]. The distance between two stops shows no length of time."""
    def __init__(self, stops, months, key="rail", spot=True):
        self.e = state.name(key, empty("tl_rail", RIG))
        box("tl_bar", 2 * RAIL_X, .07, RAIL_Z + .025 - LIFT, self.e, BRASS, (0, RAIL_Y, LIFT), .012)
        box("tl_groove", 2 * RAIL_X - .04, .026, .006, self.e, INK, (0, RAIL_Y, RAIL_Z + .025 + LIFT), 0)          # on the bar top, never in it
        for s in (-1, 1): lathe(f"tl_end{s}", [(.045, 0), (.045, .09), (.03, .11), (1e-4, .11)], self.e, [BRASS], (s * RAIL_X, RAIL_Y, LIFT), n=24, smooth=False)
        c = D.curves.new("tl_run", "CURVE"); c.dimensions = "3D"; c.bevel_depth = .011; c.use_fill_caps = True; c.bevel_factor_mapping_end = "SPLINE"
        sp = c.splines.new("POLY"); sp.points.add(26)
        for j in range(27): sp.points[j].co = (lerp(-RAIL_X + .02, RAIL_X - .02, j / 26), RAIL_Y, RAIL_Z + .025 + LIFT + .006 + LIFT + .011, 1)    # the run lies on the groove
        c.materials.append(_mat("run")); self.run = _quiet(obj("tl_run", c, self.e))
        self.posts = [post(i, d, h, self.e) for i, (d, h) in enumerate(stops)]
        self.at = [(stop_x(i) + RAIL_X) / (2 * RAIL_X) for i in range(len(stops))]     # the share of the run where each post stands
        self.bands = []
        for j, (name, a, b) in enumerate(months):
            x0, x1 = stop_x(a) - STEP * .44, stop_x(b) + STEP * .44
            hinge = empty(f"tl_band{j}", self.e); hinge.location = ((x0 + x1) / 2, BAND_Y - BAND_D / 2, 0)      # the hinge is the front edge
            box(f"tl_band{j}_s", x1 - x0, BAND_D, .018, hinge, _mat("band"), (0, BAND_D / 2, LIFT), .006)
            t = text(name, .16, hinge, _mat("bandink"), (0, BAND_D / 2, .018 + 2 * LIFT + .004), rot=(0, 0, 0), depth=.004)
            state.LABELS.append((t, name, hinge)); self.bands.append(hinge)
        self.spot = None
        if spot:
            L = D.lights.new("tl_spot", "SPOT"); L.color = hexc("#FFE2B0"); L.energy = 0.0; L.spot_size = math.radians(44); L.spot_blend = .6; L.shadow_soft_size = .25
            self.spot = link(D.objects.new("tl_spot", L), RIG)
            self.spot.location = (stop_x(0), RAIL_Y - .9, 3.4); self.spot.rotation_euler = (Vector((0, .9, -3.1))).to_track_quat("-Z", "Y").to_euler()

    def pose(self, run=1.0, bands=1.0, spot=None, gain=1.0):
        """run 0 to 1: the gold light goes from left to right, and each post rises as the light reaches it.
        bands 0 to 1: the month bands rise one after the other. spot: the stop under the spot light (a float moves it), or None for no spot."""
        self.run.data.bevel_factor_end = cl(run); state.vis(self.run, run > 1e-3)
        for p, a in zip(self.posts, self.at):
            s = outb(cl((run - a) * 2 * RAIL_X / .7))                  # it rises in the 0.7 m of light after its place
            state.grow(p, max(s, 0.0))                                  # it grows from its foot, so it never goes through the floor
        n = len(self.bands)
        for j, h in enumerate(self.bands):
            u = cl(bands * (n + 1) - j) if n else 0.0
            h.rotation_euler = (BAND_TILT * outb(u), 0, 0)              # the back edge lifts, so the word faces the camera; state.grow(h, sm(cl(u * 2.5)))
        if self.spot is not None:
            if spot is None: return
            self.spot.location.x = stop_x(spot); self.spot.data.energy = 150.0 * gain


# ---------------------------------------------------------------- the size block
class Block:
    """A block of light wood whose size is a number of bytes (sheet M24). values = [before, after] or [before, step, ..., after].
    mode "cube": the edge goes as (value / before) ^ (1/3), so the volume shows the ratio; mode "z": only the height goes as value / before.
    dims: the size before (x, y, z), EDGE^3 by default. A ghost of 12 brass edge rods keeps the size before.
    look: None (plain wood), "book" (pages between two covers), or ("drawers", columns, rows) for a cabinet of small drawers.
    sign: the words of the plate in front of the block (from story.py), sign_size its letter height."""
    def __init__(self, values, at, dims=None, mode="cube", look=None, sign=None, sign_size=.10, key=None, yaw=0.0, z=LIFT):
        self.values, self.mode = list(values), mode
        sx, sy, sz = dims or (EDGE, EDGE, EDGE)
        self.e = empty(key or _auto("tl_block"), RIG); self.e.location = (at[0], at[1], z); self.e.rotation_euler = (0, 0, yaw)
        if key: state.name(key, self.e)
        self.body = empty(self.e.name + "_body", self.e)
        if look == "book":
            box(self.e.name + "_pages", sx - .02, sy - .03, sz - .074, self.body, _mat("pages"), (.01, 0, .037), .008)       # 12 mm clear of each cover: mode "z" scales the gap by 1/8 to 1.5 mm
            for k, zz in enumerate((0, sz - .025)): box(f"{self.e.name}_cover{k}", sx, sy, .025, self.body, LEATHER, (0, 0, zz), .006)
            box(self.e.name + "_spine", .03, sy - .004, sz - .074, self.body, LEATHER, (-sx / 2 + .015, 0, .037), .008)
        else:
            box(self.e.name + "_wood", sx, sy, sz, self.body, _mat("wood"), (0, 0, 0), min(.025, sz * .08))
        if isinstance(look, tuple) and look[0] == "drawers":
            _, nc, nr = look; fy = -sy / 2 - .004
            for i in range(1, nc): _quiet(box(f"{self.e.name}_gv{i}", .008, .004, sz - .03, self.body, _mat("groove"), (-sx / 2 + sx * i / nc, fy, .015), 0))
            for j in range(1, nr): _quiet(box(f"{self.e.name}_gh{j}", sx - .03, .004, .008, self.body, _mat("groove"), (0, fy - .002, sz * j / nr), 0))      # 2 mm out of the uprights
            for i in range(nc):
                for j in range(nr):
                    k = lathe(f"{self.e.name}_k{i}_{j}", [(.011, 0), (.011, .012), (1e-4, .014)], self.body, [BRASS], (-sx / 2 + sx * (i + .5) / nc, fy, sz * (j + .5) / nr), n=8, smooth=False)
                    k.rotation_euler = (math.pi / 2, 0, 0); _quiet(k)
        g = empty(self.e.name + "_ghost", self.e); q, r = .004, .004             # the ghost stands 4 mm out of the block, so that the two do not fight
        X, Y, Z = sx / 2 + q, sy / 2 + q, sz + q; B = r                  # the lowest rods lie on the floor
        for n, (a, b) in enumerate([((-X, s * Y, h), (X, s * Y, h)) for s in (-1, 1) for h in (B, Z)] + [((s * X, -Y, h), (s * X, Y, h)) for s in (-1, 1) for h in (B, Z)]
                                   + [((sx_, sy_, B), (sx_, sy_, Z)) for sx_ in (-X, X) for sy_ in (-Y, Y)]):
            _rod(f"{self.e.name}_g{n}", a, b, r, g, BRASS, n=6)
        self.ghost = g
        self.sign = _sign(self.e, sign, sign_size, (0, -sy / 2 - .16, 0), .45, self.e.name + "_sign") if sign else None
        state.hidden(self.e)

    def scale_of(self, i):
        """The scale of the block after step i (0 is the size before)."""
        f = self.values[i] / self.values[0]
        return (f ** (1 / 3),) * 3 if self.mode == "cube" else (1.0, 1.0, f)

    @staticmethod
    def u(t, starts, dur=SHRINK):
        """The share for pose(): the number of steps done at time t, when step k starts at starts[k]."""
        return sum(cl((t - a) / dur) for a in starts)

    def pose(self, u, show=1.0, sign=1.0, dim=1.0, ghost=True):
        """u: 0 to the number of steps (Block.u gives it); each step goes in `smer` with the base on the floor.
        show 0 to 1: the toy rises in; sign 0 to 1: the plate rises in; dim: DIM after the camera left the stop."""
        n = len(self.values) - 1; k = min(int(u), n - 1) if n else 0; f = smer(cl(u - k)) if n else 0.0
        a, b = self.scale_of(k), self.scale_of(min(k + 1, n))
        self.body.scale = tuple(lerp(x, y, f) for x, y in zip(a, b))
        state.grow(self.e, outb(cl(show))); state.vis(self.ghost, ghost)
        if self.sign:
            p, w = self.sign; state.grow(p, outb(cl(sign))); w.dim(dim)


# ---------------------------------------------------------------- the two-arc clock
class Clock2:
    """A wall clock with two arcs (sheet M24): the grey arc is the time before (always ARC degrees), the gold arc is the time after
    (ARC * after / before). One black hand sweeps the grey arc in SWEEP s at a constant rate, goes back to the top, and sweeps the gold arc
    at the same rate. Each arc draws behind the hand, and both stay. r is the face radius; post the height of the post (0: the face stands on
    its edge, as the small clock of the distilled toy in B14)."""
    def __init__(self, before, after, at, r=.26, post=.60, sign=None, sign_size=.10, key=None, yaw=0.0):
        self.f = after / before
        self.e = empty(key or _auto("tl_clock"), RIG); self.e.location = (at[0], at[1], LIFT); self.e.rotation_euler = (0, 0, yaw)
        if key: state.name(key, self.e)
        if post > 0:
            lathe(self.e.name + "_foot", [(.10, 0), (.10, .025), (.07, .045), (1e-4, .045)], self.e, [BRASS], n=24, smooth=False)
            lathe(self.e.name + "_rod", [(.022, .04), (.022, post)], self.e, [BRASS], n=12, smooth=False)
        face = empty(self.e.name + "_face", self.e); face.location = (0, 0, post + r); face.rotation_euler = (math.pi / 2, 0, 0)    # local z looks at -y
        lathe(self.e.name + "_disc", [(1e-4, -.03 * r / .26), (r, -.03 * r / .26), (r, .0), (1e-4, .0)], face, [_mat("face")], n=64, smooth=False)
        ring(self.e.name + "_rim", r, .02 * r / .26, face, INK, n=64)
        for i in range(12):
            a = i / 12 * math.tau; L = r * (.13 if i % 3 == 0 else .07)
            _quiet(box(f"{self.e.name}_tick{i}", r * .025, L, .004, face, INK, (math.sin(a) * (r * .9 - L / 2), math.cos(a) * (r * .9 - L / 2), LIFT), 0)).rotation_euler = (0, 0, -a)
        w = .028 * r / .26
        self.grey = _arc(self.e.name + "_grey", r * .72, ARC, w, face, _mat("grey"), w * .5)        # half sunk in the face
        self.gold = _arc(self.e.name + "_gold", r * .50, ARC * self.f, w, face, _mat("gold"), w * .5)
        self.hand = empty(self.e.name + "_hand", face); self.hand.location = (0, 0, w * 1.5 + LIFT)        # the hand goes over the arcs, never through them
        box(self.e.name + "_needle", r * .045, r * .84, .006, self.hand, INK, (0, r * .36, 0), .002)
        lathe(self.e.name + "_cap", [(r * .07, 0), (r * .07, .01), (1e-4, .016)], self.hand, [GOLD], n=24, smooth=False)
        self.sign = _sign(self.e, sign, sign_size, (0, -.20, 0), .45, self.e.name + "_sign") if sign else None
        state.hidden(self.e)

    def end(self, t0):
        """The time when the gold sweep that starts at t0 is over."""
        return t0 + SWEEP + BACK + SWEEP * self.f

    def pose(self, t, t0, show=1.0, sign=1.0, dim=1.0):
        """t: the scene time; t0: the start of the grey sweep. Before t0 the arcs are not drawn and the hand points up."""
        g = cl((t - t0) / SWEEP); back = sm(seg(t, t0 + SWEEP, t0 + SWEEP + BACK)); u = cl((t - t0 - SWEEP - BACK) / (SWEEP * self.f))
        deg = ARC * g * (1 - back) if u <= 0 else ARC * self.f * u
        self.hand.rotation_euler = (0, 0, -math.radians(deg))
        self.grey.data.bevel_factor_end = g; state.vis(self.grey, g > 1e-3)
        self.gold.data.bevel_factor_end = u; state.vis(self.gold, u > 1e-3)
        state.grow(self.e, outb(cl(show)))
        if self.sign:
            p, w = self.sign; state.grow(p, outb(cl(sign))); w.dim(dim)
