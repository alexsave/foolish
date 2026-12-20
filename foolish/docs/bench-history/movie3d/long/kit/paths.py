"""Flights: the arc of a card from port to port, and the glowing thread that it leaves."""
import math

import bpy
from mathutils import Vector

from . import state
from .ease import cl, inc, seg, sm
from .mats import mat
from .mesh import link
from .world import RIG

D = bpy.data
THREADS = {
    "gold": dict(emit=(1, .36, .03), es=1.9), "red": dict(emit=(1, .03, .01), es=1.5), "amber": dict(emit=(1, .42, .04), es=1.4),
    "blue": dict(emit=(.10, .38, 1), es=1.9), "grey": dict(emit=(.5, .5, .5), es=.5),
}
_mats = {}
TRIPS = []              # every Trip, for gate G8


def thread_mat(c):
    if c not in _mats: _mats[c] = mat("thr_" + c, (0, 0, 0), **THREADS[c])
    return _mats[c]


def arc(a, b, lift=1.0):
    """The short cut's arc between two points, as a function of 0 to 1."""
    h = (.28 + (b - a).length * .2) * lift
    return lambda u: a.lerp(b, u) + Vector((0, 0, h * 4 * u * (1 - u)))


class Path:
    """A smooth flight a, way points, b. It goes level through each way point, so it passes under an arch."""
    def __init__(self, a, b, via=(), lift=1.0):
        p = [Vector(a), *map(Vector, via), Vector(b)]
        if len(p) == 2: self.legs, self.cut = [arc(p[0], p[1], lift)], [0.0, 1.0]
        else:
            self.legs = []
            m = [None] * len(p)
            for i in range(1, len(p) - 1):
                d = p[i + 1] - p[i - 1]; d.z = 0
                m[i] = d.normalized() if d.length > 1e-6 else Vector((0, 0, 0))
            for i in range(len(p) - 1):
                q, r = p[i], p[i + 1]; n = (r - q).length; h = Vector((0, 0, (.28 + n * .2) * 4 * lift))
                t0 = (r - q) + h if m[i] is None else m[i] * n * 1.1
                t1 = (r - q) - h if m[i + 1] is None else m[i + 1] * n * 1.1
                self.legs.append(lambda u, q=q, r=r, t0=t0, t1=t1: (2 * u ** 3 - 3 * u * u + 1) * q + (u ** 3 - 2 * u * u + u) * t0 + (-2 * u ** 3 + 3 * u * u) * r + (u ** 3 - u * u) * t1)
        # Equal steps of u are equal steps along the curve.
        pts = [f(j / 48) for f in self.legs for j in range(49)]
        s, acc = 0.0, [0.0]
        for x, y in zip(pts, pts[1:]): s += (y - x).length; acc.append(s)
        self.pts, self.acc, self.length = pts, [x / max(s, 1e-9) for x in acc], s

    def at(self, u):
        """The place at 0 to 1 of the length."""
        import bisect
        u = cl(u); i = min(len(self.pts) - 2, max(0, bisect.bisect_right(self.acc, u) - 1)); w = self.acc[i + 1] - self.acc[i]
        return self.pts[i].lerp(self.pts[i + 1], cl((u - self.acc[i]) / w) if w > 1e-9 else 0)


class Trip:
    """A flight with its thread. `back` makes it go to the far point and return on the same way; the far point is at half time."""
    def __init__(self, a, b, via=(), back=False, color="gold", lift=1.0, width=.011, t0=0.0, t1=1.0, hop=None):
        self.path, self.back, self.t0, self.t1, self.hop = Path(a, b, via, lift), back, t0, t1, hop
        c = D.curves.new("thr", "CURVE"); c.dimensions = "3D"; c.bevel_depth = width; c.bevel_resolution = 1
        s = c.splines.new("POLY"); n = 32 * len(self.path.legs); s.points.add(n)
        for j, p in enumerate(s.points): p.co = (*self.path.at(j / n), 1)
        c.materials.append(thread_mat(color)); self.e = state.hidden(link(D.objects.new("thr", c), RIG)); TRIPS.append(self); state.GHOSTLY.add(self.e.name)

    def u(self, t):
        """How far along the path, 0 to 1, at time t."""
        x = seg(t, self.t0, self.t1)
        return sm(x) if not self.back else sm(x * 2) if x < .5 else sm(2 - 2 * x)

    def on(self, t): return self.t0 <= t < self.t1
    def at(self, t): return self.path.at(self.u(t))

    def draw(self, t, fade=None, gone=.6):
        """Shows the thread: it grows with the first half of the flight, and goes at time `fade` in `gone` seconds."""
        x = seg(t, self.t0, self.t1); head = sm(x * 2 if self.back else x); tail = inc(seg(t, fade, fade + gone)) if fade is not None else 0.0
        on = t > self.t0 and tail < .999 and head > .002; state.vis(self.e, on)
        if on: self.e.data.bevel_factor_end = head; self.e.data.bevel_factor_start = tail * head
