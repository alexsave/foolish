"""The proof of the lift: frame 3000 of the short cut, posed through the kit. lift.sh renders both and compares.
The things that the long cut changed on purpose are set back here: the light on the floor, the layout, the plates, the beads, the studs."""
import importlib.util
import math
import os
from types import SimpleNamespace as NS

HERE = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location("short_story", os.path.join(HERE, "../../story.py")); S = importlib.util.module_from_spec(_s); _s.loader.exec_module(S)
ID = "LIFT"
T = 50.0                                # frame 3000
ROW = NS(id=ID, title="", k=3, t0=0, len=1.0, start=("black",), end=("black",), keys=[], texts=[], plates=[], hero=None, studs={}, hops=[], demo=[], marks={}, see=[], sounds=[])
CK = [(3.2, 36, 8, 4.0, 2.8, 1.7, 1.0, 33), (4.9, 30, 9, 4.3, 2.7, 1.6, 1.0, 33), (6.8, -6, 14, 7.4, .2, .4, 1.1, 33), (9.4, 6, 13, 7.8, .1, .4, 1.15, 33)]


def build(k):
    global kit, town, parts, phones, hero, flights
    from kit import props, town, world
    kit = k
    for o in world.DRY: o.light_linking.receiver_collection = None
    mk = lambda f, at, **kw: f(at, tilt=0, **kw)
    parts = dict(kong=mk(town.kong, (-1.95, .35, 0), wide=.9, high=1.2), pgrest=mk(town.pgrest, (1.5, 1.75, 0)), pg=mk(town.pg, (2.95, 2.5, 0)), rt=mk(town.rt, (2.35, .25, 0)),
                 cron=mk(town.cron, (-2.95, 1.75, 0)), logs=mk(town.logs, (4.0, 2.0, 0)))
    parts["kong"].offset.z = .62          # the long cut flies lower under its arch
    phones = [props.Phone("A", (-2.95, -1.35, 0), math.radians(24), "PLAYER A"), props.Phone("B", (2.95, -1.35, 0), math.radians(-24), "PLAYER B")]
    hero = kit.hero(); port = dict({n: a.port for n, a in parts.items()}, A=phones[0].port, B=phones[1].port, doll=kit.port("doll"))
    flights = [kit.trip(port[a], port[b], t0=t0, t1=t1) for a, b, t0, t1 in S.hops(3)]


def pose(_):
    t = T; kit.stage(t, beads=False, dust=False, light=dict(sheen=0))
    for a in parts.values(): a.put()
    parts["cron"].hand.rotation_euler = (0, 0, -t * 2.1)
    g = math.exp(-(t - flights[0].t0) * 3.5)
    phones[0].put().show(own=["6S", "8H", "TD", "QC"], other=0, glow=g); phones[1].put().show(own=["JS", "KH", "6D", "8C"], other=0)
    for f in flights:
        f.draw(t)
        if f.on(t): kit.face(hero, f.path.legs[0](f.u(t)), (0, math.tau * f.u(t), .25 * math.sin(t * 2)))
    for c in hero.e.children: kit.vis(c, False)
    from kit import cam
    v = cam.path([c[0] for c in CK], [c[1:] for c in CK], t - S.R[3]["t0"]); kit.look(*v[:3], v[3:6], v[6])
