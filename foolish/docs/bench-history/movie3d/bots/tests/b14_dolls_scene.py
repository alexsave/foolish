"""The B14 trial dolls with their looks (kit/b14looks.py) for the model-sheet stills.
Frame 0: all of them in two rows (for_alex/b14_dolls_v3.png). Frame 1 + i: doll i alone in three quarters (stills/B14x_doll/00000.png).
    film.py -- TEXDIR OUTDIR .../tests/b14_dolls_scene.py 0 0 --frames 0,1,...,14
B14_CHECK=1 prints one line for each look that cuts a neighbour, the MAX crown that cuts the Warsaw doll, a base paint that breaks the colour
rule (b14looks.palette_faults), a doll whose look parts are not its sheet, and a part of the new looks (BODY_FREE) that cuts its own doll
body; "B14_CHECK ok" when none do. B14_CHECK=info also lists each look part that cuts its own body (some, as the dynamite sticks, sit in the head on purpose).
BAD=paint (with B14_CHECK) gives the hacker the lead colour of Miami; BAD=cut moves the champion medal into the belly: each must be red."""
import collections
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
BODY_FREE = {"hoodie", "champion", "ultimate", "gpt", "alembic"}     # the first word of the parts of the looks that must stand clear of their own body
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
        if s == "c2": G.mark_crown(d)                 # the scene path of the back doll of B14c
        else: b14looks.dress(d, "B14" + s)
        if s == "c": G.mark_medal(d)                  # a pawn doll gets no painted medal: the 3D one stays alone
        dolls.append(d)
    if os.environ.get("BAD") == "paint": b14looks.BASE["B14b"] = ("#FF5FA2", .9, 0)
    if os.environ.get("BAD") == "cut":
        for o in dolls[2].e.children_recursive:
            if o.name.startswith("champion medal"): o.location.y += .12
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
    """The looks must not reach a neighbour, and the MAX crown must not cut the Warsaw doll and its doubled props (see the module text for the rest)."""
    import bpy
    from kit import b14looks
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
    for x in b14looks.palette_faults():
        bad += 1; print(f"B14_CHECK paint: {x}", flush=True)
    for d in dolls:
        k = d.e["b14look"]; have = collections.Counter(b14looks.plain(o.name) for o in d.e.children_recursive if b14looks.plain(o.name) in b14looks.SHEETS[k])
        if have != b14looks.SHEETS[k]: bad += 1; print(f"B14_CHECK {k} wears {dict(have)}, its sheet is {dict(b14looks.SHEETS[k])}", flush=True)
        body, _ = _tree([h for h in d.halves] + ([d.face] if d.face else []), dg)
        for o in d.e.children_recursive:
            if o in d.halves or o is d.face or o.type not in ("MESH", "CURVE", "FONT") or b14looks.plain(o.name) not in b14looks.SHEETS[k]: continue
            t, _ = _tree([o], dg); hit = t.overlap(body) if t else []
            if not hit: continue
            new = b14looks.plain(o.name).split(" ")[0] in BODY_FREE
            if new: bad += 1
            if new or os.environ.get("B14_CHECK") == "info": print(f"B14_CHECK {k}: {o.name} cuts its own body in {len(hit)} faces", flush=True)
    print("B14_CHECK ok" if not bad else f"B14_CHECK {bad} faults", flush=True)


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
