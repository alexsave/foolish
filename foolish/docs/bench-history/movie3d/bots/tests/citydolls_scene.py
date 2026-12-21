"""The eight city dolls of kit/citydolls.py (STORYBOARD_BOTS M1 to M8, M10) for the model-sheet stills.
Frame 0: all eight in a row. Frame 1 + 2 i: doll i from the front; frame 2 + 2 i: doll i in three quarters.
    film.py -- TEXDIR OUTDIR .../tests/citydolls_scene.py 0 0 --frames 0,1,2,...,16
OUTDIR/M0/000NN.png; tests/citydolls_stills.sh copies them to stills/M1..M8 and for_alex."""
import math
import os
import sys
from types import SimpleNamespace as NS

ID = "M0"
ROW = NS(id=ID, title="City dolls", k=None, t0=0, len=1.0, start=("black",), end=("black",), keys=[(0, 0, 20, 8, (0, 0, 1), 35)], texts=[], plates=[], hero=None, studs={}, hops=[], demo=[], marks={}, see=[], sounds=[])
FR = 1 / 60
HAND = ["AS", "KH", "9D", "7C", "QS", "TH"]
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "long")
sys.path.append(L)     # facts.py of the long cut needs game_i01.py until WP0 rewrites it


def _story():
    """This test needs no row of story.py. While story.py of bots/ does not load (WP0a rewrites it), film.py gets the long cut's story and facts."""
    import importlib.util
    try:
        import story  # noqa: F401
        return
    except Exception:
        for n in ("story", "facts"): sys.modules.pop(n, None)
    for n in ("facts", "story"):
        spec = importlib.util.spec_from_file_location(n, os.path.join(L, n + ".py")); m = importlib.util.module_from_spec(spec)
        sys.modules[n] = m; spec.loader.exec_module(m)


_story()


def build(k):
    global kit, dolls
    from kit import citydolls
    kit = k; dolls = [citydolls.make(i) for i in range(8)]
    for d in dolls: d.rack.hand(HAND)        # the card meshes are made here, not in pose()


def pose(t):
    n = round(t / FR)
    kit.stage(t, show=False, past=False)
    if n == 0:
        for i, d in enumerate(dolls):
            d.set(((i - 3.5) * 2.75, 0, 0), 0.0); d.rack.hand(HAND[:4]); d.idle(1.3 + i * .37)
        kit.look(0, 9, 22.5, (0, 0, 1.05), 50, blur=.2)
        return
    i, v = (n - 1) // 2, (n - 1) % 2
    for j, d in enumerate(dolls): d.set((0, 0, 0), 0.0, show=j == i)
    d = dolls[i]; d.rack.hand(HAND); d.idle(1.0, .5 if v else 0.0)
    if v == 0: kit.look(0, 7, 8.6, (0, 0, 1.18), 50, blur=.2)
    else: kit.look(-38, 14, 8.2, (0, 0, 1.12), 50, blur=.2)
