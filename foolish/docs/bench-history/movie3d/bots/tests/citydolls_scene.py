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
    kit = k
    if os.environ.get("CD_BARE"):           # CD_BARE=1: the eight dolls of make(i, plinth=False) only; bare() prints CD_BARE ok or the faults
        dolls = [citydolls.make(i, plinth=False) for i in range(8)]; return bare(citydolls)
    dolls = [citydolls.make(i) for i in range(8)]
    for d in dolls: d.rack.hand(HAND)        # the card meshes are made here, not in pose()
    if os.environ.get("CD_CHECK"): check()


def bare(cd):
    """make(i, plinth=False): nothing under .base, no state name of a removed object, the idles and gestures run, open_u(1) lifts the top."""
    import bpy
    bad = []
    names = {o.name for o in bpy.data.objects}
    for d in dolls:
        if d.base.children: bad.append(f"{d.city}: {len(d.base.children_recursive)} objects under base")
        if d.land or d.prop or d.rack: bad.append(f"{d.city}: land, prop or rack kept")
        try:
            for t in (0.0, 1.3, 2.9, 3.4, 6.2, 7.7):
                d.set((0, 0, 0)); d.idle(t); d.gesture(t, 0.0)
            d.set((0, 0, 0)); u = d.open_u(1.0, 0.0)
            z = d.top.location.z - cd.SEAM
            if u != 1.0 or not 1.1 < z < 1.3: bad.append(f"{d.city}: open_u(1) lifts the top {z:.3f}")
        except Exception as x: bad.append(f"{d.city}: {type(x).__name__} {x}")
        d.set((0, 0, 0), show=False)
    from kit import state
    gone = [n for n in state.HIDDEN if n not in names] + [k for k, v in state.NAMED.items() if v.name not in names]
    gone += [k for k, a in state.ACTORS.items() if a.e.name not in names]
    if gone: bad.append(f"state names of removed objects: {gone[:4]}")
    print("CD_BARE ok" if not bad else "CD_BARE " + " | ".join(bad[:6]), flush=True)


def _tree(objs, dg):
    """One BVH tree of the world-space triangles of some objects, and the object of each triangle."""
    from mathutils.bvhtree import BVHTree
    V, F, who = [], [], []
    for o in objs:
        if o.type not in ("MESH", "CURVE", "FONT"): continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); m = o.matrix_world; b = len(V)
        V += [m @ v.co for v in me.vertices]
        for p in me.polygons: F.append(tuple(b + i for i in p.vertices)); who.append(o.name)
        ev.to_mesh_clear()
    return (BVHTree.FromPolygons(V, F) if F else None), who


def check():
    """No collisions (RULES): the doll, the plinth, the landmark, the prop, the rack and each other group of the base must not cut each other.
    Prints one line for each pair of groups that overlap, and "CD_CHECK ok" when none do."""
    import bpy
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); bad = 0
    for d in dolls:
        groups = {"doll": [d.e] + list(d.e.children_recursive)}
        for g in d.base.children: groups[g.name] = [g] + list(g.children_recursive)
        trees = {k: _tree(v, dg) for k, v in groups.items()}
        ks = list(trees)
        for x in range(len(ks)):
            for y in range(x + 1, len(ks)):
                (ta, wa), (tb, wb) = trees[ks[x]], trees[ks[y]]
                if ta is None or tb is None: continue
                hit = ta.overlap(tb)
                if hit:
                    bad += 1; pairs = sorted({(wa[i], wb[j]) for i, j in hit})
                    print(f"CD_CHECK {d.city}: {ks[x]} x {ks[y]}: {len(hit)} faces, " + "; ".join(f"{a} / {b}" for a, b in pairs[:4]), flush=True)
    print("CD_CHECK ok" if not bad else f"CD_CHECK {bad} overlaps", flush=True)


def pose(t):
    n = round(t / FR)
    kit.stage(t, show=False, past=False, dust=False)
    if os.environ.get("CD_BARE"): return
    if n == 0:
        for i, d in enumerate(dolls):
            d.set(((i - 3.5) * 3.0, 0, 0), 0.0); d.rack.hand(HAND[:4]); d.idle(1.3 + i * .37)
        kit.look(0, 9, 36, (0, 0, 1.05), 50, blur=.2)
        return
    if n > 16: return motion(n)
    i, v = (n - 1) // 2, (n - 1) % 2
    for j, d in enumerate(dolls): d.set((0, 0, 0), 0.0, show=j == i)
    d = dolls[i]; d.rack.hand(HAND); d.idle(1.0, .5 if v else 0.0)
    if v == 0: kit.look(0, 7, 8.6, (0, 0, 1.18), 50, blur=.2)
    else: d.rack.face(1.0); kit.look(-38, 14, 8.2, (0, 0, 1.12), 50, blur=.2)


def motion(n):
    """Frames 17 to 20 try the motions: Moscow opens, Madrid spins and snaps the fan, Miami hops off its plinth, New York plays a card.
    Frames 21 to 23: close views of the props of Seoul (the world tables), Warsaw (the stands on the keys), St. Petersburg (the double clock)."""
    if n >= 21: return prop_view({21: 2, 22: 5, 23: 6}[n])
    i = {17: 7, 18: 3, 19: 0, 20: 1}[n]
    for j, d in enumerate(dolls): d.set((0, 0, 0), 0.0, show=j == i)
    d = dolls[i]; d.rack.hand(HAND)
    if n == 17: d.gesture(1.0, 0.4)
    if n == 18: d.gesture(.65, 0.0)
    if n == 19: d.hop(.45, 0.0, (0, -1.9, -.123))
    if n == 20: d.play(.9, 2, 0.0, (.3, -2.0, 0.0))
    kit.look(-25, 12, 9.5, (0, -.4, 1.1), 50, blur=.2)


def prop_view(i):
    for j, d in enumerate(dolls): d.set((0, 0, 0), 0.0, show=j == i)
    d = dolls[i]; d.rack.hand(HAND); d.idle(1.0, 0.0)
    import bpy
    bpy.context.view_layer.update(); p = d.prop.matrix_world.translation
    az = 25 if p.x > 0 else -25
    kit.look(az, 28, 2.2, (p.x, p.y, p.z + .18), 50, blur=.2)
