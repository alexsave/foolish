"""The dice cup and the rulebook of B02 (storyboard sheets M1 and M2, the "Prop (method)" lines). B03 uses the cup at 1.5 as the deal cup.

Make every object in build(). Each pose method sets the whole state of its prop from its arguments alone, so a frame stays a pure function of t.
All sizes are metres (rig units). The camera is on the -y side."""
import math

from mathutils import Matrix, Vector

from . import mats
from .actor import Actor
from .ease import bump, cl, lerp, sm
from .mats import BRASS, CREAM, INK, LEATHER, WOOD, hexc, mat
from .mesh import ball, box, empty, lathe, lathe_mesh, obj

# The die names one of the three legal moves of B02, so it carries the faces 1, 2, 3, and each face again on the opposite side.
# A face is (the axis of its normal in the die frame, the pip count).
FACES = {(0, 0, 1): 1, (0, 0, -1): 1, (1, 0, 0): 2, (-1, 0, 0): 2, (0, 1, 0): 3, (0, -1, 0): 3}
# The turn that puts a face up: Euler XYZ in radians.
UP = {1: (0, 0, 0), 2: (0, -math.pi / 2, 0), 3: (math.pi / 2, 0, 0)}
PIPS = {1: [(0, 0)], 2: [(-.27, -.27), (.27, .27)], 3: [(-.27, -.27), (0, 0), (.27, .27)]}


class Cup(Actor):
    """The leather dice cup: radius 0.09, 0.14 high, at scale 1. It pivots at its base edge on the +x side and tips up to 80 degrees toward +x.
    s scales the whole cup (B03: 1.5)."""
    R, H = .09, .14

    def __init__(self, key, loc=(0, 0, 0), yaw=0.0, s=1.0, label=None):
        super().__init__(key, loc, (0, 0, self.H * s), (0, 0, self.H * s / 2), rot=(0, 0, yaw), label=label, lsize=.07, plate_at=(0, -.16 * s, 0), tilt=.4)
        self.s = s; R, H = self.R * s, self.H * s
        self.hinge = empty(key + " hinge", self.e); self.hinge.location = (R, 0, 0)
        body = empty(key + " body", self.hinge); body.location = (-R, 0, 0); self.body = body
        w = .011 * s                                                    # wall
        prof = [(1e-4, .006 * s), (R * .93, 0), (R * .97, .004 * s), (R, H * .5), (R * 1.04, H - .006 * s), (R * 1.04, H), (R * 1.04 - w, H), (R * 1.0 - w, H * .5), (R * .93 - w, w), (1e-4, w)]
        lathe(key + " leather", prof, body, [LEATHER], n=48)
        # Two stitched bands in brass: one at the lip, one near the foot.
        for i, z in enumerate((H - .012 * s, .016 * s)):
            obj(key + f" band{i}", lathe_mesh(key + f" band{i}", [(R * (1.045 if i == 0 else 1.0) + .002 * s + .004 * s * math.sin(a / 8 * math.tau), z + .004 * s * math.cos(a / 8 * math.tau)) for a in range(9)], 48), body, [BRASS])

    def tip(self, u):
        """u 0 to 1: the cup tips from upright to 80 degrees. Call put() first."""
        self.hinge.rotation_euler = (0, math.radians(80) * cl(u), 0)

    def mouth(self, u=1.0):
        """The middle of the cup's mouth in rig units after tip(u), for a die or a card that leaves the cup."""
        a = math.radians(80) * cl(u); R, H = self.R * self.s, self.H * self.s
        local = Vector((R - R * math.cos(a) + H * .8 * math.sin(a), 0, R * math.sin(a) + H * .8 * math.cos(a)))
        return self.e.matrix_basis @ local


class Die:
    """One die: a white cube of 0.05 with inset black pips, faces 1, 2, 3 (each twice, on opposite sides).
    The die is a child of `parent` (a cup or the rig); its origin is its centre."""
    SIZE = .05

    def __init__(self, key, parent, white=None):
        self.key = key; a = self.SIZE; self.e = empty(key, parent)
        self.white = white or mat("die white", hexc("#FFF7EC"), 0, .22, 1)
        box(key + " cube", a, a, a, self.e, self.white, (0, 0, -a / 2), .007)
        pip = lathe_mesh(key + " pip", [(1e-4, .0016), (.0058, .0016), (.0062, .0008), (.0062, 0)], 16)
        for (nx, ny, nz), k in FACES.items():
            n = Vector((nx, ny, nz)); q = n.to_track_quat("Z", "Y")
            for j, (u, v) in enumerate(PIPS[k]):
                p = obj(f"{key} pip{nx}{ny}{nz}{j}", pip, self.e, [INK])
                p.rotation_mode = "QUATERNION"; p.rotation_quaternion = q
                p.location = q @ Vector((u * a, v * a, 0)) + n * (a / 2 + .0012)

    def put(self, p, rot=(0, 0, 0)):
        self.e.location = p; self.e.rotation_euler = rot

    def roll(self, a, b, u, face, turns=2.5, hop=.03):
        """The die rolls from point a to point b (centre heights included) and stops with `face` up.
        u 0 to 1 is the share of the roll; the die slows down to the end. turns is the count of turns about the rolling axis."""
        a, b = Vector(a), Vector(b); x = 1 - (1 - cl(u)) ** 2.2             # a fast start that slows
        d = b - a; d.z = 0
        axis = Vector((0, 0, 1)).cross(d.normalized()) if d.length > 1e-6 else Vector((1, 0, 0))
        left = (1 - x) * turns * math.tau
        # Small hops while it rolls fast: the die tips over its edges.
        z = hop * abs(math.sin(left * 2)) * (1 - x)
        p = a.lerp(b, x) + Vector((0, 0, z))
        m = Matrix.Rotation(-left, 3, axis) @ _euler_m(UP[face])
        self.e.location = p; self.e.rotation_euler = m.to_euler("XYZ")


def _euler_m(e):
    from mathutils import Euler
    return Euler(e, "XYZ").to_matrix()


class Book(Actor):
    """The rulebook of New York: an open book 0.34 x 0.24 on a small stand, leaned back 20 degrees from upright, toward the camera (-y).
    Three rule lines can light one at a time (an emissive strip 0.26 x 0.018). A navy pencil hops along the lines.
    A Broadway marquee frame of 14 bulbs stands around the book; the bulbs chase one time around.
    Origin: the foot of the stand. In the page frame x goes right, y goes up the page, and +z goes out of the page toward the camera."""
    W, HB, LEAN = .34, .24, 20.0

    def __init__(self, key, loc=(0, 0, 0), yaw=0.0, label=None):
        super().__init__(key, loc, (0, -.05, .20), (0, 0, .17), rot=(0, 0, yaw), label=label, lsize=.07, plate_at=(0, -.16, 0), tilt=.4)
        e = self.e; W, H = self.W, self.HB
        self.fw, self.fh = W + .10, H + .10
        # The stand: a foot and a back rest in wood. The page frame starts over the foot.
        box(key + " foot", self.fw + .04, .14, .02, e, WOOD, (0, .03, 0), .006)
        r = box(key + " rest", .05, .03, .16, e, WOOD, (0, .07, .01), .008); r.rotation_euler = (math.radians(-self.LEAN), 0, 0)
        pg = self.page = empty(key + " page", e); pg.location = (0, 0, .07)
        pg.rotation_euler = (math.radians(90 - self.LEAN), 0, 0)
        # Cover and pages: two halves that make a slight valley at the spine.
        cover = mat(key + " cover", hexc("#1F2A44"), 0, .45, .4)
        paper = mat(key + " paper", hexc("#F7EEDC"), 0, .7)
        box(key + " cover", W + .02, H + .02, .008, pg, cover, (0, H / 2, -.008), .003)
        for side in (-1, 1):
            half = empty(f"{key} half{side}", pg); half.rotation_euler = (0, math.radians(4) * side, 0)
            box(f"{key} pages{side}", W / 2 - .004, H, .012, half, paper, (side * W / 4, H / 2, 0), .004)
        box(key + " spine", .006, H, .004, pg, mat(key + " gutter", hexc("#C9B89A"), 0, .7), (0, H / 2, .010), 0)
        # Ink: short grey lines of handwriting under each rule line.
        ink = mat(key + " ink", hexc("#6A5E52"), 0, .6)
        self.line_y = [H * .80, H * .53, H * .26]
        for i, y in enumerate(self.line_y):
            for side in (-1, 1):
                for j, w in enumerate((.11, .07) if side < 0 else (.12, .05)):
                    box(f"{key} ink{i}{side}{j}", w, .004, .001, pg, ink, (side * (.014 + w / 2), y - .028 - j * .016, .0160), 0)
        # The rule lines: a dark ink line, and over it an emissive strip with its own material, so that each line has one dial.
        self.glow = []
        for i, y in enumerate(self.line_y):
            box(f"{key} rule{i}", .26, .006, .001, pg, INK, (0, y, .0160), 0)
            m = mat(f"{key} lit{i}", hexc("#F7EEDC"), 0, .5, emit=hexc("#FFC890"), es=0.0)
            box(f"{key} strip{i}", .26, .018, .001, pg, m, (0, y, .0180), 0)
            self.glow.append(mats.dial(m))
        # The pencil: a hexagon 0.15 long, radius 0.008, navy, with a cream cone and a dark point. Its origin is the point.
        self.pencil = empty(key + " pencil", pg)
        navy = mat(key + " navy", hexc("#1F2A44"), 0, .35, .6)
        lathe(key + " shaft", [(1e-4, .02), (.008, .02), (.008, .15), (1e-4, .15)], self.pencil, [navy], n=6, smooth=False)
        lathe(key + " cone", [(1e-4, .005), (.0025, .006), (.008, .02), (1e-4, .02)], self.pencil, [CREAM], n=6, smooth=False)
        lathe(key + " lead", [(1e-4, 0), (.0026, .006), (1e-4, .006)], self.pencil, [INK], n=6, smooth=False)
        lathe(key + " eraser", [(1e-4, .15), (.0078, .15), (.0078, .162), (1e-4, .162)], self.pencil, [mat(key + " pink", hexc("#E58E7A"), 0, .6)], n=12)
        self.lean = Vector((.35, .45, .82)).normalized().to_track_quat("Z", "Y").to_euler()
        # The marquee: a brick-red frame with 14 bulbs, each with its own material, so that the chase lights them one at a time.
        frame = mat(key + " frame", hexc("#B4533C"), 0, .4, .6)
        fx, top, bot = self.fw / 2, H + .045, -.045
        for nm, sx, sy, x, y in (("top", self.fw + .026, .03, 0, top), ("bot", self.fw + .026, .03, 0, bot), ("l", .03, top - bot + .004, -fx, (top + bot) / 2), ("r", .03, top - bot + .004, fx, (top + bot) / 2)):
            box(f"{key} frame {nm}", sx, sy, .02, pg, frame, (x, y, -.012 if nm in ("top", "bot") else -.017), .006)   # the sides stand .005 lower: the corners share no plane
        self.bglow = []
        for j, (x, y) in enumerate(self._bulb_spots(fx, top, bot)):
            m = mat(f"{key} bulb{j}", hexc("#FFF1D0"), 0, .3, emit=hexc("#FFF1D0"), es=.6)
            ball(f"{key} bulb{j}", .012, pg, m, (x, y, .012))
            self.bglow.append(mats.dial(m))

    @staticmethod
    def _bulb_spots(fx, top, bot):
        """14 bulbs on the frame, clockwise from the top left: 5 on top, 2 down the right side, 5 on the bottom, 2 up the left side."""
        out = [(lerp(-fx, fx, i / 4), top) for i in range(5)]
        out += [(fx, lerp(top, bot, i / 3)) for i in (1, 2)]
        out += [(lerp(fx, -fx, i / 4), bot) for i in range(5)]
        out += [(-fx, lerp(bot, top, i / 3)) for i in (1, 2)]
        return out

    # ---------------------------------------------------------------- pose
    def light(self, i, v):
        """Rule line i (0 to 2) glows by v (0 to 1)."""
        self.glow[i].default_value = 2.0 * cl(v)

    def chase(self, u, base=.6):
        """The bulbs chase one time around for u 0 to 1: one bright bulb runs around with a short tail. Outside of it they rest at `base`."""
        n = len(self.bglow)
        for j, g in enumerate(self.bglow):
            d = u * (n + 2) - j
            g.default_value = base + (3.0 * math.exp(-((d - .5) ** 2) * 1.2) if 0 < u < 1 else 0)

    def spot(self, i):
        """Where the pencil point rests: at the left end of rule line i, or right of the book for None. Page-frame units."""
        if i is None: return Vector((self.fw / 2 + .07, self.HB * .25, .02))
        return Vector((-.11, self.line_y[i] - .003, .014))

    def pencil_at(self, frm, to, u, tick=0.0):
        """The pencil hops from rule line `frm` to line `to` (None is the rest place right of the book) in u 0 to 1, then ticks by `tick` 0 to 1.
        A tick is one short stroke to the right along the line, then back up."""
        a, b = self.spot(frm), self.spot(to)
        p = a.lerp(b, sm(u)) + Vector((0, 0, .05 * bump(cl(u))))
        p += Vector((.06 * sm(tick), 0, .012 * bump(cl(tick))))
        self.pencil.location = p; self.pencil.rotation_euler = self.lean

    def world_spot(self, i):
        """The left end of rule line i in rig units at the rest place: for a sign or a hop."""
        return self.e.matrix_basis @ (self.page.matrix_basis @ self.spot(i))
