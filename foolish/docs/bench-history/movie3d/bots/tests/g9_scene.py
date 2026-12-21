"""Gate G9 (a city doll holds only the parts of its model sheet) on a stand-in doll, and the layouts that it must reject. BAD=none, part, light, word.
A stub module stands in for kit.citydolls: CITY and SHEETS only, so the test needs no textures and runs in a few seconds.
    none:  "Miami doll" with "Miami bot", "Miami top", "Miami swim ring" and a second "Miami swim ring" (a .001 suffix): G9 is green.
    part:  a mesh "Miami spare arm" under the doll, which is not on the sheet.
    light: a point light under the doll.
    word:  a text "Miami sign" under the doll, which is not on the sheet.
    film.py -- TEXDIR OUTDIR .../tests/g9_scene.py 0 0 --gates G9"""
import os
import sys
import types
from types import SimpleNamespace as NS

# The test needs no row of story.py: an empty module stands in for it.
sys.modules["story"] = types.ModuleType("story"); sys.modules["story"].SCENES = []
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "long"))
STUB = types.ModuleType("kit.citydolls"); STUB.CITY = ["Miami", "New York"]; STUB.SHEETS = {0: {"Miami swim ring"}, 1: set()}

BAD = os.environ.get("BAD", "none")
ID = "G9_" + BAD.upper()
ROW = NS(id=ID, title="", k=None, t0=0, len=1.0, start=("black",), end=("black",), keys=[(0, 0, 20, 8, (0, 0, 1), 35)], texts=[], plates=[], hero=None, studs={}, hops=[], demo=[], marks={}, see=[], sounds=[])


def build(k):
    global kit
    kit = k
    sys.modules["kit.citydolls"] = STUB
    import bpy
    from kit import mats
    from kit.mesh import ball, box, empty, text
    root = empty("Miami doll")
    box("Miami bot", .4, .4, .5, root, mats.WOOD, (0, 0, 0), .006); box("Miami top", .4, .4, .4, root, mats.WOOD, (0, 0, .5), .006)
    for z in (.3, .6): ball("Miami swim ring", .08, root, mats.GOLD, (.3, 0, z))
    if BAD == "part": ball("Miami spare arm", .05, root, mats.GOLD, (-.3, 0, .4))
    if BAD == "light":
        lt = bpy.data.objects.new("Miami lamp", bpy.data.lights.new("Miami lamp", "POINT")); bpy.context.scene.collection.objects.link(lt); lt.parent = root
    if BAD == "word": text("x", .08, root, mats.INK, (0, -.21, .3)).name = "Miami sign"


def pose(t):
    kit.stage(t, show=False, past=False)
    kit.look(0, 20, 3.0, (0, 0, .4), 35)
