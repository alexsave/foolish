"""A test bench for kit/notebook.py (M15) and kit/solver.py (M18): not in the film. Render it after a change in either file:
    film.py -- TEXDIR OUTDIR $PWD/tests/notebook_solver_scene.py 0 0 --scale 50 --preset prelim --at 0.3,1.0,1.7,3.0,3.6,4.2,5.0,6.0,7.0,8.0
0 to 4.5 s: the notebook (pins, a flight, a turn, a stamp, a strip, the close). 4.5 to 6 s: the clock. 6 to 9 s: the tree."""
import math
from types import SimpleNamespace as NS

from kit import notebook, solver

ID = "NBSOLVER"
ROW = NS(id=ID, title="Notebook and solver", k=0, t0=0, len=9.0, start=("black",), end=("black",), keys=[(0, 0, 20, 8, (0, 0, 1), 35)],
         texts=[], plates=[], hero=None, studs={}, hops=[], demo=[], marks={}, see=[], sounds=[])


def build(k):
    global kit, nb, clock, tree
    kit = k
    nb = notebook.Notebook(4, loc=(0, 0, .75), page=3, plate="card memory", strip_label="unseen")
    nb.pin(3, "KS", 0.0, frm=(.9, -.8, .05), s0=3.0)
    nb.pin(3, "7D", 0.3, frm=(.9, -.8, .05), s0=3.0)
    nb.pin(3, "QC", 0.6, frm=(.9, -.8, .05), s0=3.0)
    nb.turn(2, 1.5)
    nb.stamp(2, "9H", 2.0)
    nb.strip(2, ["6S", "8D", "TC", "JH", "AS", "7C"], 2.2, grey=True)
    clock = solver.Clock(loc=(0, 0, 0), size=2.0)
    tree = solver.Tree(loc=(0, 0, .02))


def pose(t):
    kit.stage(t, show=False, past=False)
    if t < 4.5:
        nb.pose(t, close=kit.seg(t, 3.4, 4.0))
        kit.look(0, 28 if t < 3.3 else 40, 1.5, (0, 0, .72), 45, blur=.3)
    elif t < 6:
        clock.put(); u = kit.seg(t, 4.6, 5.8)
        clock.press(0, kit.seg(t, 4.6, 4.7)); clock.hand(0, .25 * u); clock.hand(1, .6); clock.count(123456 * u + 7.5 * (t > 5.5))
        kit.look(0, 12, 1.4, (0, 0, .2), 45, blur=.3)
    else:
        lv = 4 * kit.seg(t, 6.0, 7.2)
        tree.grow(lv)
        for L in range(4, 0, -1): tree.prune(L, kit.seg(t, 7.3 + (4 - L) * .25, 7.6 + (4 - L) * .25))
        tree.glow(kit.seg(t, 8.4, 8.8))
        kit.look(0, 18, 4.0, (0, .2, .7), 40, blur=.3)
