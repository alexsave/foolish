"""The B14 trial dolls with their looks (kit/b14looks.py) for the model-sheet stills.
Frame 0: all of them in two rows (for_alex/b14_dolls_v2.png). Frame 1 + i: doll i alone in three quarters (stills/B14x_doll/00000.png).
    film.py -- TEXDIR OUTDIR .../tests/b14_dolls_scene.py 0 0 --frames 0,1,...,14
B14_CHECK=1 prints one line for each look that cuts a neighbour or the MAX crown that cuts the Warsaw doll, and "B14_CHECK ok" when none do."""
import math
import os
import sys
from types import SimpleNamespace as NS

ID = "M0"
ROW = NS(id=ID, title="B14 dolls", k=None, t0=0, len=1.0, start=("black",), end=("black",), keys=[(0, 0, 20, 8, (0, 0, 1), 35)], texts=[], plates=[], hero=None, studs={}, hops=[], demo=[], marks={}, see=[], sounds=[])
FR = 1 / 60
# the scene id of each look (c2 is the second, crowned doll of B14c); "m" is the Warsaw city doll of Cordite Max
LOOKS = ["a", "b", "c", "c2", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m"]
GAP, BACK = 1.05, 1.5
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "long")
sys.path.append(L)
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from citydolls_scene import _story, _tree  # noqa: E402

_story()
CITY_S = 1.2 / 2.2


def spot(i):
    """The floor place of doll i: seven in the front row, seven in the back row."""
    r, k = divmod(i, 7)
    return ((k - 3) * GAP + (GAP / 2 if r else 0), r * BACK, 0)


def build(k):
    global kit, dolls, city, crown
    from kit import b14looks, citydolls, shelf
    from kit import trial_g1 as G
    from kit.transformer import Reader
    kit = k; dolls = []
    for i, s in enumerate(LOOKS[:-1]):
        d = Reader(f"b14{s} doll", spot(i), 0.0, glasses=False, pawn=True)
        b14looks.dress(d, "B14" + s[0])
        if s == "c": G.mark_medal(d)
        if s == "c2": G.mark_crown(d)
        dolls.append(d)
    city = citydolls.make(5, scale=CITY_S, plinth=False); b14looks.dress_city(city, "B14m")
    crown = shelf.Crown("MAX", key="crown", r=.17)
    if os.environ.get("B14_CHECK"): check()


def _place(i):
    for d in dolls: d.put()
    x, y, z = spot(13)
    city.set((x, y, z), 0.0)
    crown.put((x, y, b14looks_crown_z()))


def b14looks_crown_z():
    from kit import b14looks
    return b14looks.CROWN_Z * CITY_S


def check():
    """The looks must not reach a neighbour, and the MAX crown must not cut the Warsaw doll and its doubled props."""
    import bpy
    _place(0)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); bad = 0
    groups = {d.key if hasattr(d, "key") else d.e.name: [d.e] + list(d.e.children_recursive) for d in dolls}
    groups["warsaw"] = [city.e] + list(city.e.children_recursive)
    groups["crown"] = [crown.e] + list(crown.e.children_recursive)
    trees = {k: _tree(v, dg) for k, v in groups.items()}; ks = list(trees)
    for x in range(len(ks)):
        for y in range(x + 1, len(ks)):
            (ta, wa), (tb, wb) = trees[ks[x]], trees[ks[y]]
            if ta is None or tb is None: continue
            hit = ta.overlap(tb)
            if hit:
                bad += 1; pairs = sorted({(wa[i], wb[j]) for i, j in hit})
                print(f"B14_CHECK {ks[x]} x {ks[y]}: {len(hit)} faces, " + "; ".join(f"{a} / {b}" for a, b in pairs[:4]), flush=True)
    print("B14_CHECK ok" if not bad else f"B14_CHECK {bad} overlaps", flush=True)


def pose(t):
    from kit import state
    n = round(t / FR)
    kit.stage(t, show=False, past=False, dust=False)
    _place(0)
    if n == 0:
        kit.look(0, 24, 11.5, (0, BACK / 2 - .1, .45), 50, blur=.2)
        return
    i = n - 1
    for j, d in enumerate(dolls): state.vis(d.e, j == i)
    state.vis(city.unit, i == 13); state.vis(crown.e, i == 13)
    x, y, z = spot(i)
    kit.look(-38, 12, 4.2, (x, y, .78), 50, blur=.2)
