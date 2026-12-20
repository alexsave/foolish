"""A shelf with every shared prop, one close camera each second. Render it after a change in props.py:
    film.py -- TEXDIR OUTDIR .../tests/props_scene.py 0 0 --at 0,1,2,3,4,5,6,7,8,9"""
from types import SimpleNamespace as NS
ID = "PROPS"
ROW = NS(id=ID, title="Props", k=13, t0=0, len=14.0, start=("black",), end=("black",), keys=[(0, 0, 20, 8, (0, 0, 1), 35)], texts=[], plates=[], hero=None, studs={}, hops=[], demo=[], marks={}, see=[], sounds=[])


def build(k):
    global kit, B, icons, figs, hero, seven, board, seed, lab
    kit = k; kit.doll(1); kit.doll(8); kit.phone("A"); kit.phone("B"); hero = kit.hero(); seven = kit.card("7S", edge=kit.mats.BLUE); board = kit.board("b"); seed = kit.seed()
    icons = [kit.icon(j) for j in ("check", "play", "keep", "tell")]; figs = [kit.figure(f) for f in ("request", "job", "flusher", "checkpointer")]
    B = kit.blocks("shelf", [("header", 8), ("record", 18)]); lab = kit.label("M13  52,672", .3)
    kit.machine("stage"); [kit.machine(n) for n in ("loop", "drum")]; kit.cloud("dyn"); kit.cloud("apigw"); kit.cloud("furl"); kit.cloud("iot"); kit.town("lock0"); kit.town("pg")


def pose(t):
    i = int(t + 1e-6); z = .04
    if i == 0: kit.stage(t, show=False, past=False); kit.phone("A").put((-.5, 0, 0)).show(); kit.phone("B").put((.5, 0, 0), (0, 0, 0)).show(own=["6C", "TS", "8H", "KD"], other=5, table=[("AH", "KS"), "7D"], glow=.3); kit.look(0, 16, 2.6, (0, 0, .7), 50, blur=.3)
    if i == 1: kit.stage(t, show=False, past=False); [a.put((-.9 + .6 * n, 0, z)) for n, a in enumerate(icons)]; kit.look(8, 24, 2.7, (0, 0, .22), 50, blur=.3)
    if i == 2: kit.stage(t, show=False, past=False); [a.put((-.55 + .32 * n, 0, z)) for n, a in enumerate(figs)]; seed.put((.85, 0, z)); kit.look(0, 20, 2.3, (.15, 0, .22), 50, blur=.3)
    if i == 3: kit.stage(t, show=False, past=False); B.put((0, 0, z)); kit.look(0, 34, 2.5, (0, 0, .05), 45, blur=.3)
    if i == 4: kit.stage(t, show=False, past=False); kit.face(hero, (-.5, 0, .7)); hero.studs(2.5); kit.face(seven, (.1, 0, .7), (0, .4, 0)); kit.face(board, (.75, 0, .7)); kit.look(0, 10, 2.4, (.1, 0, .7), 45, blur=.3)
    if i == 5: kit.stage(t, k=1, neck=1, past=False); kit.look(0, 10, 4.2, (0, 0, 1.4), 50, blur=.4)
    if i == 6:
        kit.stage(t, open=1, past=False); st = kit.machine("stage"); st.place(1); lo = kit.machine("loop"); lo.put(); lo.turn(1.2); d = kit.machine("drum"); d.put(); kit.vis(d.glow, True)
        seed.put(kit.rest.ACTORS["stage"].e.location + kit.Vector((0, .1, .04)), s=.8); kit.look(-8, 34, 3.4, (0, 0, 1.15), 42)
    if i == 7: kit.stage(t, k=8, neck=1); kit.dress(8); kit.look(0, 34, 9.2, (.4, 0, .6), 30)
    if i == 8: kit.stage(t, k=8, hover=.42); kit.dress(9); kit.look(-10, 26, 9.0, (.4, 0, .8), 30)
    if i == 9: kit.stage(t, show=False, past=False); kit.town("pg").put(); kit.town("lock0").put(); kit.face(lab, (3.5, .8, 2.2)); kit.look(10, 24, 4.6, (3.5, 1.4, 1.2), 36)
    if i >= 10: kit.stage(t, open=kit.seg(t, 10, 12)); kit.look(0, 12, 7.8, (0, 0, 1.4), 33)
