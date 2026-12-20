"""The fourteen dolls, the spiral, the unpack move, the necklaces. Lifted from the short cut."""
import math

import bpy
from mathutils import Euler, Vector

from . import mats, state
from .ease import cl, inc, lerp, outb, seg, sm, smer
from .mats import GOLD, RAIL, WOOD, painted
from .mesh import ball, empty, lathe_mesh, obj, ring
from .world import DELTA, Q, RIG

D = bpy.data
H = 2.4
P = Vector((-2.75, 4.4, 0))             # where a used doll stands, in the frame of the next build
PROF = [(.0, .0), (.58, .0), (.62, .03), (.66, .08), (.74, .2), (.80, .34), (.845, .5), (.86, .66), (.855, .82), (.835, .95), (.82, 1.0)]
TOPP = [(.82, 1.0), (.80, 1.07), (.765, 1.16), (.71, 1.27), (.64, 1.39), (.595, 1.48), (.58, 1.55), (.59, 1.63), (.61, 1.73), (.615, 1.83), (.60, 1.94), (.555, 2.06), (.48, 2.18), (.37, 2.28), (.24, 2.35), (.1, 2.39), (.0, 2.4)]



def smooth_prof(p, n=4):
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(0, i - 1)], p[i], p[i + 1], p[min(len(p) - 1, i + 2)]
        for j in range(n):
            u = j / n
            out.append(tuple(.5 * (2 * b[x] + (c[x] - a[x]) * u + (2 * a[x] - 5 * b[x] + 4 * c[x] - d[x]) * u * u + (3 * b[x] - a[x] - 3 * c[x] + d[x]) * u ** 3) for x in (0, 1)))
    return [(max(1e-4, r), z) for r, z in out] + [(max(1e-4, p[-1][0]), p[-1][1])]



def shells():
    b = [(1e-4, 0.0), (.57, 0.0)] + smooth_prof(PROF[1:])
    bi = [(r * .93, max(.06, z)) for r, z in reversed(smooth_prof(PROF[2:]))] + [(1e-4, .06)]
    tp = smooth_prof(TOPP); ti = [(max(1e-4, r * .93), 1.0 + (z - 1.0) * .955) for r, z in reversed(tp)]
    mk = lambda o, i, nm: lathe_mesh(nm, o + i, 96, [0] * (len(o) - 1) + [1] * len(i), vmap=lambda z: z / H, uoff=.5)
    return mk(b, bi, "bot"), mk(tp, ti, "top")


BOT, TOP = shells()

# Trips before and after the answer, for the necklaces. story.py owns the numbers; this is the fallback of STORYBOARD 4.5.
BEADS = [(0, 0), (11, 10), (9, 3), (3, 8), (3, 5), (2, 5), (2, 1), (2, 1), (9, 0), (1, 5), (0, 0), (0, 0), (0, 0), (0, 0)]
BEAD_R = .035


class Necklace:
    """Beads on a gold wire at the neck. It hangs on the top half, so it goes with it. Red beads come first, from the front centre to both sides."""
    Z, R = 1.50, .64

    def __init__(self, top, red, amber):
        self.n, self.seats, self.beads = red + amber, [], []
        if not self.n: return
        self.wire = state.hidden(ring("wire", self.R, .009, top, RAIL, (0, 0, self.Z), n=72))
        step = 2.12 * BEAD_R / self.R
        for i in range(self.n):
            a = (i + 1) // 2 * step * (1 if i % 2 else -1) if self.n % 2 else (i // 2 + .5) * step * (1 if i % 2 else -1)
            self.seats.append(Vector((math.sin(a) * self.R, -math.cos(a) * self.R, self.Z)))
            self.beads.append(state.hidden(ball("bead", BEAD_R, top, mats.BEADR if i < red else mats.BEADA, self.seats[-1])))

    def wear(self, u=1.0, start=None):
        """u runs 0 to 1. Each bead leaves start[i] = (place, scale) in the frame of the top half, and flies to its seat."""
        if not self.n or u <= 0: return
        state.vis(self.wire, True); self.wire.scale = (1, 1, 1)
        if u < 1: s = max(1e-3, sm(u * 3)); self.wire.scale = (s, s, s); self.wire.location = (0, 0, self.Z * 1.0)
        for i, (b, p) in enumerate(zip(self.beads, self.seats)):
            w = .5 * i / max(1, self.n - 1); x = smer(seg(u, w, w + .5)) if u < 1 else 1.0
            if start is None: grow_bead(b, p, x); continue
            a, sa = start[i]
            b.location = Vector(a).lerp(p, x) + Vector((0, -1.0, .25)) * (4 * x * (1 - x) * .35); b.scale = (lerp(sa, 1, x),) * 3; state.vis(b, True)


def grow_bead(b, p, x):
    b.location = p; state.grow(b, x)


class Doll:
    """Doll k. It stands in the world, not in the rig, so that the used dolls stay where they are."""
    def __init__(self, k, red=None, amber=None):
        self.k = k
        m, _, _ = painted(f"doll{k}", f"doll{k}.png", f"doll{k}_m.png")
        self.e = state.hidden(empty(f"doll{k}"))
        self.parts = []
        for me in (BOT, TOP):
            c = me.copy(); c.materials.append(m); c.materials.append(WOOD)
            self.parts.append(obj(f"d{k}", c, self.e))
        self.bot, self.top = self.parts
        r, a = BEADS[k]
        self.neck = Necklace(self.top, r if red is None else red, a if amber is None else amber)
        self.scale = Q ** k
        state.name(f"doll {k}", self.e)

    def set(self, loc=(0, 0, 0), yaw=None, s=1.0, sq=1.0, top=(0, 0, 0), top_rot=(0, 0, 0), show=True):
        """World place, turn, scale against its own size, squash, and the place of the top half."""
        g = self.scale * s
        self.e.location = loc; self.e.rotation_euler = (0, 0, self.k * DELTA if yaw is None else yaw)
        self.e.scale = (g / math.sqrt(sq), g / math.sqrt(sq), g * sq)
        self.top.location = top; self.top.rotation_euler = top_rot
        state.vis(self.e, show and s > 2e-3)


def spot(j):
    """The place of used doll j in the world."""
    a, s = (j + 1) * DELTA, Q ** (j + 1)
    return Vector((P.x * math.cos(a) - P.y * math.sin(a), P.x * math.sin(a) + P.y * math.cos(a), 0)) * s


def opened(op, t=0.0, up=1.6, back=.9, tilt=-.5):
    """The top half of a doll that stands open by op (0 to 1): up and back, away from the camera."""
    return Vector((0, back * op, (up + .03 * math.sin(t * 1.7)) * op)), Euler((tilt * op, .04 * math.sin(t * 1.1) * op, 0))


def unpack_rig(t):
    """The real build number offset during the unpack move: -1 at the start of a scene, 0 from 1.5 s."""
    return smer(seg(t, .25, 1.5)) - 1


def jump(x):
    """Doll k jumps out of doll k-1: (hop height, squash) at x seconds."""
    if x >= 2.2: return 0.0, 1.0
    u = seg(x, .38, 1.1)
    sq = 1 - .16 * math.exp(-(x - 1.1) * 7) * math.cos((x - 1.1) * 17) if x > 1.1 else 1 + .08 * math.sin(u * math.pi)
    if x > 1.9: sq = lerp(sq, 1, sm(seg(x, 1.9, 2.2)))
    return 1.55 * 4 * u * (1 - u), sq


def leave(d, y, face):
    """Doll d was used y seconds ago: its two halves go to the spiral and close. face is the yaw toward the camera."""
    j, sj = d.k, d.scale
    sp = spot(j); e1 = smer(seg(y, .42, 1.15)); e2 = smer(seg(y, .22, 1.2)); yaw = j * DELTA; sq = 1.0
    up = sm(seg(y, 0, .38)) * (1 - inc(seg(y, 1.05, 1.32)))
    lift = Vector((0, 0, 1.75 * up * H / 2.4 + .9 * math.sin(math.pi * e2)))
    yaw += math.remainder(face - j * DELTA, math.tau) * e1
    w = (sp * e2 - sp * e1) / sj; w.rotate(Euler((0, 0, -yaw)))
    if 1.32 < y < 2.2: sq = 1 - .07 * math.exp(-(y - 1.32) * 8) * math.cos((y - 1.32) * 20) * (1 - sm(seg(y, 1.9, 2.2)))
    d.set(sp * e1, yaw, 1, sq, w + lift, (-.35 * math.sin(math.pi * e2), .25 * math.sin(math.pi * e2), 0))
