"""Layouts that a gate must reject, for gates.sh. BAD=town, hud, jump, border, blocks, trip, leak, draw, small; BAD=none must pass every gate.
town and hud are the faults of the short cut: its places, its camera keys, its text."""
import math
import os
from types import SimpleNamespace as NS

BAD = os.environ.get("BAD", "none")
ID = "BAD_" + BAD.upper()
hop = lambda n, c, t0, t1, frm, to, via=(), back=True: NS(n=n, colour=c, t0=t0, t1=t1, frm=frm, to=to, via=via, back=back, name="load")
text = lambda zone, t0, t1, s, label=None: NS(zone=zone, t0=t0, t1=t1, text=s, label=label, roll=None, colour=None)
HO = (-4, 13, 7.8, (.1, .3, 1.2), 33)
WIDE = (0, 34, 9.6, (.3, -.1, .6), 30)
KEYS = {"town": [(1, 12, 12, 8.0, (.2, .8, 1.15), 33), (3, -8, 15, 5.8, (1, 1, 1.25), 33), (5, -24, 17, 5.2, (1.35, 1.2, 1.35), 33)], "hud": [(0, -13, 9, 4.1, (0, 0, 1.55), 38), (2, -13, 9, 4.1, (0, 0, 1.55), 38), (4, 12, 10, 6.2, (1.3, .1, 1.1), 35), (6, 12, 10, 6.2, (1.3, .1, 1.1), 35)]}
ROW = NS(id=ID, title="", k=3, t0=0, len=6.0, start=("rest", "x"), end=("rest", "x"), plates=[], hero=None, studs={}, demo=[], marks={}, sounds=[],
         keys=KEYS.get(BAD, [(0, *HO), (2, *WIDE), (4, *WIDE), (6, *HO)]),
         texts=[text("NUM1", 1, 5, "1.14 ms", "median move, same region"), text("NUM2", 1, 5, "468 ms", "median push"), text("PLATE", 3, 5, "slowed 24 times"), text("CAP", 1, 5, "One trip loads the game and brings it back.")] if BAD == "hud" else [text("TAG", 1, 5, "M3"), text("CAP", 1, 5, "One trip loads the game and brings it back.")],
         hops=[] if BAD in ("town", "hud") else [hop(1, "red", 2, 4, "doll", "postgres", ("kong", "postgrest"))],
         rail=(4, 5) if BAD == "hud" else None,
         see=[] if BAD == "hud" else [NS(t=float(t), obj=o) for t in ((1, 3, 5) if BAD == "town" else (3,)) for o in ("postgrest", "postgres", "gotrue", "kong", "realtime")])
WAIVE = [("G4", f"plate \"{n}\"", 0, 99, "the town of the short cut is the stage of these tests, not a shot of the film") for n in ("Kong", "GoTrue", "PostgREST", "Postgres", "Realtime")]
before = [0]


def build(k):
    global kit, parts, trips, ghost, blocks
    kit = k; from kit import town
    if BAD in ("town", "hud"):
        for n, at in dict(kong=(-1.95, .35, 0), gotrue=(-1.45, 2.1, 0), postgrest=(1.5, 1.75, 0), postgres=(2.95, 2.5, 0), realtime=(2.35, .25, 0)).items(): town.T2[n] = at
    parts = [kit.town(n) for n in ("kong", "gotrue", "postgrest", "postgres", "realtime")]; trips = kit.trips(); kit.hero(); kit.phone("B"); ghost = kit.card("9D")
    if BAD == "hud": kit.phone("C").loc = kit.Vector((3.75, .4, 0)); kit.phone("B").loc = kit.Vector((2.95, -1.35, 0))
    if BAD == "blocks": blocks = kit.blocks("request"); blocks.groups = [("format", 1), ("game", 8), ("version", 4), ("move", 3)]
    if BAD == "small": from kit import mesh; mesh.letter("board plate", "a small sign", .04, None, loc=(0, -1.0, .4))      # under the size rule of zones.GLYPH
    if BAD == "draw": kit.lerp(0, 1, __import__("random").random())


def pose(t):
    kit.stage(t); [a.put() for a in parts]; kit.phone("B").put().show()
    if BAD == "hud": kit.phone("C").put().show()
    if BAD != "trip": kit.fly(kit.hero(), trips, t) if trips and 2 < t < 4 else None
    if BAD == "hud" and t < 2.5: kit.face(ghost, (1.27, -.45, 1.86 + .03 * math.sin(t * 2.6)), s=.55)
    if BAD == "jump" and t >= 3: kit.look(0, 34, 9.3, (.3, -.1, .6), 30)
    if BAD == "border": kit.look(t * 2, 34, 9.6, (.3, -.1, .6), 30)
    if BAD == "leak": before[0] += 1; parts[0].e.location.x += .02 * before[0]      # counts the poses, so a frame knows the frames before it
