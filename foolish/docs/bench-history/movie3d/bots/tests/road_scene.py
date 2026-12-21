"""The road of kit/road.py (STORYBOARD_BOTS M9) on the B01 layout: eight plinths, the tiles, the plaza, the km posts. Rough stills, one camera a frame:
    film.py -- TEXDIR OUTDIR .../tests/road_scene.py 0 0 --frames 0,1,2,3
The dolls are citydolls.make(i) when that file loads, else black plinth discs of the same size (STAND-IN; STANDIN=1 forces them, for G10 on the road alone)."""
import math
import os
import sys
import types
from types import SimpleNamespace as NS

# The road needs no row of story.py, and story.py changes while WP0 writes it: this test brings an empty module in its place.
sys.modules["story"] = types.ModuleType("story"); sys.modules["story"].SCENES = []
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "long"))     # facts.py needs game_i01.py of the long cut

ID = "M9"
ROW = NS(id=ID, title="Road", k=None, t0=0, len=1.0, start=("black",), end=("black",), keys=[(0, 0, 20, 8, (0, 0, 1), 35)], texts=[], plates=[], hero=None, studs={}, hops=[], demo=[], marks={}, see=[], sounds=[])
FR = 1 / 60
S = 1.40 / 2.20


def xy(i):
    """The plinth centres of B01."""
    if i == 7: return (6.30, -0.20)
    x = -6.30 + 1.80 * i; return (x, 1.00 - 0.02 * (x + 6.3) ** 2 / 4)


XY = [xy(i) for i in range(8)]
YAW = [math.radians(12 if x < 0 else -12) for x, _ in XY]


def build(k):
    global kit, road, posts, dolls
    kit = k
    from kit import road as R
    road = R.make(XY, YAW, S); posts = [R.post(i) for i in range(8)]
    dolls = []
    try:
        if os.environ.get("STANDIN"): raise ImportError("STANDIN=1")
        from kit import citydolls
        dolls = [citydolls.make(i, S) for i in range(8)]
    except Exception as e:
        print("road_scene: citydolls does not load, plinth stand-ins:", repr(e)[:200])
        from kit.mesh import lathe
        ph, pr = R.plinth()
        for i in range(8):
            a = kit.actor(f"plinth {i}", (XY[i][0], XY[i][1], road.top(i)))
            lathe(f"plinth {i} body", [(pr * S, 0), (pr * S, ph * S - .01), (pr * S - .01, ph * S), (1e-4, ph * S)], a.e, [kit.mats.INK], n=64, smooth=False)
            dolls.append(a)


def pose(t):
    i = round(t / FR)
    kit.stage(t, show=False, past=False)
    road.put()
    for j, d in enumerate(dolls):
        if hasattr(d, "set"): d.set((XY[j][0], XY[j][1], road.top(j)), YAW[j], 1.0)        # make(i, S) holds the road scale
        else: d.put()
    if i == 0: kit.look(0, 22, 13.5, (0, 0.0, 0.5), 30, blur=.2)
    elif i == 1: kit.look(-28, 18, 6.0, (XY[1][0], XY[1][1], .6), 34, blur=.3)
    elif i == 2: kit.look(20, 24, 5.0, (5.6, -0.6, .4), 36, blur=.3)
    else: kit.look(-10, 12, 2.2, tuple(posts[3].centre), 40, blur=.3)
    for j, p in enumerate(posts):
        p.put(); p.aim(1.0 if i in (1, 3) else 0.0)
