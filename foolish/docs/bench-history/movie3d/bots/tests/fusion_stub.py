"""A stand-in for BP-A's citydolls.make, only for tests/fusion_scene.py until kit/citydolls.py lands. Delete this file then."""
import math

from kit import mats, state
from kit.mats import hexc, mat
from kit.mesh import empty, lathe
from kit.world import RIG


class Doll:
    def __init__(self, i, scale):
        col = {6: "#1F4E9A", 7: "#C8102E"}[i]; self.e = empty(f"stub doll {i}", RIG)
        m = mat(f"stub doll {i}", hexc(col), 0, .3, 1)
        lathe(f"stub body {i}", [(1e-4, 0), (.75, 0), (.85, .5), (.7, 1.0), (.55, 1.25), (.62, 1.6), (.5, 2.0), (1e-4, 2.2)], self.e, [m], (0, 0, .122), n=48)
        lathe(f"stub plinth {i}", [(1e-4, 0), (1.05, 0), (1.05, .12), (1e-4, .12)], self.e, [mats.INK], n=48)
        self.s = scale; self.e.scale = (scale,) * 3; state.name(f"doll stub {i}", self.e)

    def put(self, loc, yaw, t):
        self.e.location = loc; self.e.rotation_euler = (0, 0, math.radians(yaw)); self.e.scale = (self.s,) * 3


def make(i, scale=1.0): return Doll(i, scale)
