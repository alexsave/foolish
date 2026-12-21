"""A rough picture of any scene from its data alone: SCENE=S07 film.py -- TEXDIR OUTDIR .../tests/previz_scene.py 0 0 --at 1,5,9
It resolves each name of story.py through the kit, so it also proves the interface. A name that the kit does not have yet becomes a
gold ball at the origin, and is listed."""
import os
import sys
import story
from kit import state
ID = os.environ.get("SCENE", "S05")
ROW = story.scene(ID); ID = "PREVIZ_" + ID


def build(k):
    global kit, trips, known
    kit = k; kit.hero(); known = []; missing = []
    if kit.k is None and ROW.id != "I01": kit.k = 0 if ROW.id < "S21" else 13; [kit.doll(j) for j in range(kit.k + 1)]       # I01 has no doll
    for n in dict.fromkeys([h for x in ROW.hops + ROW.demo for h in (x.frm, x.to, *x.via)] + [p.obj for p in ROW.plates] + [s.obj for s in ROW.see] + [c.target for c in ROW.keys if isinstance(c.target, str)]):
        try: kit.obj(n); known.append(n)
        except KeyError:
            missing.append(n); a = kit.actor(n); kit.ball("todo", .06, a.e, kit.mats.GOLD)
    trips = kit.trips() + kit.trips(ROW.demo); print(f"names that a scene package makes: {' '.join(missing) or '-'}")


def pose(t):
    kit.stage(t)
    kb = ROW.start[1] if ROW.start[0] == "handover" else None
    if kb is not None and t < 2 or ROW.end[0] == "handover": kit.dress(kb if kb is not None and t < ROW.len - 2 else kit.k)
    kit.fly(kit.hero(), trips, t) if trips and trips[0].t0 < t < trips[-1].t1 else None
    kit.studs(t)
