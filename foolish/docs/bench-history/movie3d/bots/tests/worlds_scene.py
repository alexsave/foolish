"""The toys of kit/worlds.py on one stage: five candidate stands, six toy world tables with marbles and micro cards, the place ruler.
A rough look at the Monte Carlo play-out, one camera a frame:
    film.py -- TEXDIR OUTDIR .../tests/worlds_scene.py 0 0 --frames 0,1,2,3"""
import math
import os
import sys
from types import SimpleNamespace as NS

ID = "B03"
ROW = NS(id=ID, title="Worlds", k=None, t0=0, len=1.0, start=("black",), end=("black",), keys=[(0, 0, 20, 8, (0, 0, 1), 35)], texts=[], plates=[], hero=None, studs={}, hops=[], demo=[], marks={}, see=[], sounds=[])
FR = 1 / 60
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "long"))     # facts.py of the long cut needs game_i01.py until WP0 rewrites it


def build(k):
    global kit, W, stands, tables, ruler, marbles, arm, places
    from kit import worlds
    kit = k; W = worlds
    r = kit.rng("B03.setA"); deck = [a + b for a in "6789TJQKA" for b in "SHDC"]
    stands = [W.Stand(i + 1, r.sample(deck, 1 + i % 3)) for i in range(5)]
    tables = []
    for j in range(6):
        hands = [r.sample(deck, 4) for _ in range(4)]
        tables.append(W.World(4, f"world {j}", hands))
    places = [[r.randint(1, 4) for _ in range(5)] for _ in range(6)]
    ruler = W.Ruler(4, name="mean place")
    marbles = W.Marbles(n=40)
    arm = W.Arm()


def pose(t):
    i = round(t / FR)
    kit.stage(t, show=False, past=False)
    pts, lanes = [], []
    for j, w in enumerate(tables):
        a = math.radians(-60 + j * 24); p = kit.Vector((math.sin(a) * 1.6, math.cos(a) * 1.6 - .5, 0))
        w.put(p, 0, 1.6); w.deal(1.0)
        for c in range(3):
            q = w.marble(.25 + .25 * c + .1 * j % .3, places[j][c]); pts.append(w.e.matrix_basis @ q); lanes.append(c)
    marbles.set(pts, lanes)
    for n, s in enumerate(stands):
        s.put((-.6 + .3 * n, -.75, 0))
        if n == 1: s.flag("#F3E2BD", 1.0); s.disc("#F3E2BD")
        if n == 3: s.flag("#C8102E", 1.0); s.disc("#C8102E")
    stands[4].fall(.5 if i == 3 else 0.0); arm.put((.6, -.5, 0)); arm.push(.5 if i == 3 else 0.0)
    ruler.put((1.55, -.35, 0), math.radians(-12)); ruler.set(2.1, .6, 2.5)
    tables[2].grey(i == 2)
    if i == 0: kit.look(0, 26, 4.2, (.2, .2, .35), 35, blur=.3)
    elif i == 1: kit.look(-15, 38, 1.4, kit.Vector(tuple(tables[2].e.location)) + kit.Vector((0, 0, .18)), 40, blur=.3)
    elif i == 2: kit.look(10, 12, 2.0, (1.55, -.35, .6), 40, blur=.3)
    else: kit.look(-8, 22, 2.2, (.3, -.75, .12), 40, blur=.3)
