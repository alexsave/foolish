"""Stand-ins for BP-A's worlds.World, worlds.Stand and citydolls.make, only for tests/fusion_scene.py until kit/worlds.py and
kit/citydolls.py land. Delete this file then. Blocky on purpose: the test is about the fusion stage."""
import math

from kit import cards, mats, state
from kit.mats import BRASS, FELT, GOLD, INK, WOOD, hexc, mat
from kit.mesh import ball, box, empty, lathe, obj, text
from kit.rng import rng
from kit.world import RIG

DECK = [r + s for r in "6789TJQKA" for s in "SHDC"]


class World:
    """A round toy table, radius 0.16, on one leg, with four face-up hands from the named draw."""
    def __init__(self, seats, key):
        self.e = empty("world " + key, RIG)
        lathe(key + " leg", [(.05, 0), (.05, .01), (.015, .03), (.02, .07), (.012, .1)], self.e, [WOOD], n=16)
        lathe(key + " top", [(1e-4, .10), (.16, .10), (.16, .12), (1e-4, .12)], self.e, [FELT], n=40)
        lathe(key + " rim", [(.16, .10), (.168, .10), (.168, .125), (.16, .125)], self.e, [BRASS], n=40)
        r = rng(key); deck = DECK[:]; r.shuffle(deck)
        for j in range(seats):
            a = -math.pi / 2 + j * math.tau / seats
            for c in range(4):
                o = obj(f"{key} s{j}c{c}", cards.small(deck.pop(), .045, .062, .002), self.e)
                b = a + (c - 1.5) * .22
                o.location = (.115 * math.cos(b), .115 * math.sin(b), .122 + c * .001); o.rotation_euler = (0, 0, b + math.pi / 2)
        ball(key + " dot", .008, self.e, GOLD, (0, -.145, .122))


class Stand:
    """A wooden block 0.20 x 0.10 x 0.04 with a number disc and one to three small cards."""
    def __init__(self, n, hand):
        self.e = empty(f"stand {n} {'-'.join(hand)}", RIG)
        box(self.e.name + " b", .20, .10, .04, self.e, WOOD, (0, 0, 0), .006)
        d = lathe(self.e.name + " d", [(1e-4, 0), (.035, 0), (.035, .006), (1e-4, .006)], self.e, [mats.CREAM], (0, -.05, .02), n=24); d.rotation_euler = (math.pi / 2, 0, 0)
        text(str(n), .045, self.e, INK, (0, -.058, .02), depth=.002)
        for i, c in enumerate(hand):
            o = obj(f"{self.e.name} c{i}", cards.small(c, .085, .116, .003), self.e, loc=((i - (len(hand) - 1) / 2) * .03, .01, .03))
            o.rotation_euler = (math.radians(80), math.radians((i - (len(hand) - 1) / 2) * 12), 0)


class Doll:
    def __init__(self, i, scale):
        col = {6: "#1F4E9A", 7: "#C8102E"}[i]; self.e = empty(f"stub doll {i}", RIG)
        m = mat(f"stub doll {i}", hexc(col), 0, .3, 1)
        lathe(f"stub body {i}", [(1e-4, 0), (.75, 0), (.85, .5), (.7, 1.0), (.55, 1.25), (.62, 1.6), (.5, 2.0), (1e-4, 2.2)], self.e, [m], (0, 0, .12), n=48)
        lathe(f"stub plinth {i}", [(1e-4, 0), (1.05, 0), (1.05, .12), (1e-4, .12)], self.e, [mats.INK], n=48)
        self.s = scale; self.e.scale = (scale,) * 3; state.name(f"doll stub {i}", self.e)

    def put(self, loc, yaw, t):
        self.e.location = loc; self.e.rotation_euler = (0, 0, math.radians(yaw)); self.e.scale = (self.s,) * 3


def make(i, scale=1.0): return Doll(i, scale)
