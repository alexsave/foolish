"""A STAND-IN for BP-A's citydolls.make, for the fusion scenes (B07 to B09) and tests/fusion_scene.py until kit/citydolls.py lands.
kit.fusion.dolls_module() takes it while kit/citydolls.py is not in the tree. Delete this file then.
The doll is 2.2 high at scale 1: a lower half and a top half that opens (open(u)), on a black plinth."""
import math

from kit import mats, state
from kit.mats import hexc, mat
from kit.mesh import empty, lathe
from kit.world import RIG

CUT = 1.0           # the height of the cut between the two halves, at scale 1
PLINTH = .122
_N = [0]


class Doll:
    def __init__(self, i, scale):
        _N[0] += 1; k = f"{i}.{_N[0]}"
        col = {6: "#1F4E9A", 7: "#C8102E"}.get(i, "#888888"); self.e = empty(f"stub doll {k}", RIG)
        self.m = mat(f"stub doll {k}", hexc(col), 0, .3, 1)
        skin = mat(f"stub skin {k}", hexc("#F0D0B0"), 0, .4, .5)
        lathe(f"stub body {k}", [(1e-4, 0), (.75, 0), (.85, .5), (.72, CUT - .005), (1e-4, CUT - .005)], self.e, [self.m], (0, 0, PLINTH), n=48)
        self.top = empty(f"stub top {k}", self.e); self.top.location = (0, 0, PLINTH + CUT)
        lathe(f"stub head {k}", [(1e-4, 0), (.70, 0), (.55, .25), (.62, .6), (.5, 1.0), (1e-4, 1.2)], self.top, [self.m], n=48)
        face = lathe(f"stub face {k}", [(1e-4, -.2), (.3, -.2), (.3, .2), (1e-4, .2)], self.top, [skin], (0, -.50, .65), n=24)
        face.rotation_euler = (math.pi / 2, 0, 0); face.scale = (1, 1, .25)
        lathe(f"stub plinth {k}", [(1e-4, 0), (1.05, 0), (1.05, PLINTH), (1e-4, PLINTH)], self.e, [mats.INK], n=48)
        self.unit = self.e; self.s = scale; self.e.scale = (scale,) * 3; state.name(f"doll stub {k}", self.e)

    def put(self, loc, yaw_deg=0.0, t=None, show=True):
        self.e.location = loc; self.e.rotation_euler = (0, 0, math.radians(yaw_deg)); self.e.scale = (self.s,) * 3; state.vis(self.e, show)
        return self

    def open(self, t, t0, up=1.2, back=.6, close=None):
        """The CityDoll.open of BP-A: the top half lifts and tips back in 0.7 s; with close, it comes back from that time."""
        from kit.ease import seg, smer
        if t < t0: return 0.0
        u = smer(seg(t, t0, t0 + .7)) * (1 - smer(seg(t, close, close + .7)) if close is not None else 1)
        self.top.location = (0, .25 * u, PLINTH + CUT + .9 * u); self.top.rotation_euler = (math.radians(-35) * u, 0, 0)
        return u

    def sit(self, t, t0): return None
    def add(self, **kw): return None

    def cut_z(self):
        """The height of the cut over the floor, in rig units: where a doll inside stands."""
        return (PLINTH + CUT) * self.s

    def ghost(self, alpha):
        b = self.m.node_tree.nodes["Principled BSDF"]; b.inputs["Alpha"].default_value = alpha


def make(i, scale=1.0): return Doll(i, scale)
