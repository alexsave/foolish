"""The props of kit/rows.py (STORYBOARD_BOTS M22): the drawer, the row card, the bundle and the accounts rack. Rough stills, one camera a frame:
    film.py -- TEXDIR OUTDIR .../tests/rows_scene.py 0 0 --frames 0,1,2,3,4"""
import os
import sys
import types
from types import SimpleNamespace as NS

sys.modules["story"] = types.ModuleType("story"); sys.modules["story"].SCENES = []
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "long"))

ID = "M22"
ROW = NS(id=ID, title="Rows", k=None, t0=0, len=1.0, start=("black",), end=("black",), keys=[(0, 0, 20, 8, (0, 0, 1), 35)], texts=[], plates=[], hero=None, studs={}, hops=[], demo=[], marks={}, see=[], sounds=[])
FR = 1 / 60
LINES = ["id 2c58c4a2-a254-...", "name %Moscow 1", "bot fusion", "rating 1,000"]


def build(k):
    global kit, drawer, mem, card, card2, bundle, acc
    kit = k
    from kit import rows
    drawer = rows.Drawer("games", "games", (-1.2, 0, .9), slot=True)
    mem = rows.Drawer("games2", "games", (-1.2, 0, .4), sections=("the board", "bot memory"))
    card = rows.RowCard("row", marks=9, version=42)
    card2 = rows.RowCard("row2", marks=9, version=42)
    bundle = rows.Bundle("save", 5, 41)
    acc = rows.Accounts("accounts", (1.4, .3, 0), lines=LINES, tags=[str(i + 1) for i in range(7)], scroll="bots.c")


def pose(t):
    from kit import world
    i = round(t / FR)
    kit.stage(t, show=False, past=False, **world.air_kw("machine blue"))
    drawer.put(); drawer.out([0, 1, 1, 0, 1][min(i, 4)]); drawer.edge("gold"); mem.put(); mem.out(1); mem.edge("grey")
    card.put((-.4, -.2, .9), s=1.0); card.unfold(0); card.punch(9)
    card2.put((.0, -.2, .9), s=1.0); card2.unfold(1); card2.punch(9)
    bundle.put((-.4, .3, .6)); bundle.flash(1 if i == 1 else 0)
    acc.pose(t, rise=1, dolls=7, unroll=1 if i else .5, card=1)
    key = [(0, 18, 5.2, (0, 0, .7), 35), (-10, 14, 1.6, (-.3, -.1, .9), 50), (8, 22, 3.6, (1.4, .3, .7), 35),
           (0, 10, .9, (.0, -.2, .97), 60), (20, 26, 1.8, (-1.2, -.2, .5), 45)][min(i, 4)]
    kit.look(*key, blur=.2)
