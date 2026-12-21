"""The trial stage of B14a to B14n with no toy: frame 0 KW, 1 KH, 2 KV, 3 the hop into the crate, 4 the slide to the research shelf.
    film.py -- TEXDIR OUTDIR .../tests/trial_stage_scene.py 0 0 --frames 0,1,2,3,4,5"""
from types import SimpleNamespace as NS

ID = "TRIAL"
ROW = NS(id=ID, title="trial stage", k=None, t0=0, len=1.0, start=("black",), end=("black",), keys=[(0, -10, 24, 6.4, (0, -0.2, 0.7), 34)], texts=[], plates=[],
         hero=None, studs={}, hops=[], demo=[], marks={}, see=[], sounds=[])


def build(k):
    global kit, S
    from kit import shelf
    kit = k
    S = shelf.stage(kit, "B14a", seats=4, word="one-card", date="May 2026", mark="1")


def pose(t):
    from kit import shelf
    i = round(t * 60)
    kit.stage(t, show=False, past=False)
    S.put(t, ruler=True)
    S.aim(shelf.TOY_AT, 1)
    for j in range(5): S.rack.pose_card(j, t, 1e9, (0, 0, 0))
    S.rack.pose_card(0, 1.0, 0.0, (0, -.3, S.table.top_z))
    S.ruler.set(2.8, 1.0, frm=2.5)
    if i == 3: S.leave(10.35, 10.0, "crate")
    if i == 4: S.leave(10.35, 10.0, "shelf")
    if i == 5: S.leave(10.60, 10.0, "crate")
    key = [shelf.KW, shelf.KH, shelf.KV, shelf.KV, shelf.KW, shelf.KV][i]
    kit.look(*key)
