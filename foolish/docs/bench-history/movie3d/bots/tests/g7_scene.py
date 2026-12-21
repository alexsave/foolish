"""Gate G7 (the words: no robot, cab or taxi on the stage) and the layouts that it must reject. BAD=none, name, font.
    none:  an object "g7 cabinet" and a sign "a cabinet of taxing worlds": whole words only, so G7 is green.
    name:  an object named "g7 taxi rank".
    font:  a sign that says "two Robots".
    film.py -- TEXDIR OUTDIR .../tests/g7_scene.py 0 0 --gates G7
tests/gates.sh also copies this file with a banned word in a string literal, for the code part of G7 in check.sh."""
import os
import sys
import types
from types import SimpleNamespace as NS

# The test needs no row of story.py: an empty module stands in for it.
sys.modules["story"] = types.ModuleType("story"); sys.modules["story"].SCENES = []
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "long"))

BAD = os.environ.get("BAD", "none")
ID = "G7_" + BAD.upper()
ROW = NS(id=ID, title="", k=None, t0=0, len=1.0, start=("black",), end=("black",), keys=[(0, 0, 20, 8, (0, 0, 1), 35)], texts=[], plates=[], hero=None, studs={}, hops=[], demo=[], marks={}, see=[], sounds=[])
NAME = {"name": "g7 " + "ta" + "xi rank"}.get(BAD, "g7 cabinet")
SIGN = {"font": "two Ro" + "bots"}.get(BAD, "a cabinet of taxing worlds")


def build(k):
    global kit
    kit = k
    from kit import mats
    from kit.mesh import box, empty, text
    root = empty("g7 root")
    box(NAME, .6, .4, .1, root, mats.WOOD, (0, 0, 0), .006)
    text(SIGN, .08, root, mats.INK, (0, -.21, .05))


def pose(t):
    kit.stage(t, show=False, past=False)
    kit.look(0, 20, 3.0, (0, 0, .1), 35)
