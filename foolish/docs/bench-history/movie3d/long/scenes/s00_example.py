"""S00, the example scene: not in the film. It shows the whole contract in 12 seconds.
M3 jumps out of M2, the town stands, and the ace makes one trip to Postgres and back. Copy this file to start a scene.

A real scene has no ROW: the driver reads story.scene(ID). The row is here because S00 is not in story.py."""
from types import SimpleNamespace as NS

ID = "S00"


def hop(n, colour, t0, t1, frm, to, via=(), back=True, name=""): return NS(n=n, colour=colour, t0=t0, t1=t1, frm=frm, to=to, via=via, back=back, name=name)
def key(*a): return a                                                           # t, az, el, dist, target, focal
def text(zone, t0, t1, s, label=None): return NS(zone=zone, t0=t0, t1=t1, text=s, label=label, roll=None, colour=None)


HANDOVER = (-4, 13, 7.8, (.1, .3, 1.2), 33)
ROW = NS(
    id=ID, title="Example", k=3, t0=0.0, len=12.0, start=("handover", 2), end=("handover", 3),
    keys=[key(0, *HANDOVER), key(3, 0, 34, 9.6, (.3, -.1, .6), 30), key(8.0, 8, 32, 9.0, (.5, -.1, .6), 30), key(12, *HANDOVER)],
    texts=[text("TAG", 1.5, 8.6, "M3"), text("TITLE", 1.6, 8.6, "One trip"), text("DATE", 1.7, 8.6, "22 June 2026"),
           text("CAP", 3.2, 8.4, "One trip loads the game and brings it back.")],
    plates=[], hero=(2.6, 8.0), studs={"CHECK": 3.6, "PLAY": 6.9},
    hops=[hop(1, "red", 4.0, 6.8, "doll", "pg", ("kong", "pgrest"), name="load")],
    demo=[hop(0, "gold", 2.6, 3.6, "phone A", "doll", ("kong",), back=False), hop(0, "gold", 7.0, 8.0, "doll", "phone B", ("rt",), back=False)],
    marks={"clock_rises": 1.7}, see=[NS(t=3.4, obj="pg"), NS(t=3.4, obj="pgrest"), NS(t=3.4, obj="kong"), NS(t=3.4, obj="rt"), NS(t=5.4, obj="hero")], sounds=[])


def build(k):
    """Makes everything that the scene uses, once. Nothing may be made later."""
    global kit, hero, flights, loads
    kit = k
    hero = kit.hero()
    loads = kit.trips(kit.s.hops)                                               # one flight for each counted trip
    flights = sorted(loads + kit.trips(kit.s.demo), key=lambda f: f.t0)


def pose(t):
    """Sets the whole frame from t alone."""
    row = kit.s
    kit.stage(t, neck=kit.seg(t, 8.8, 10.8))                                    # rig, dolls, air, lights, and the unpack move
    kit.dress(2)                                                                # what stands after the scene before
    if kit.town("cron").rise(t, row.marks["clock_rises"]): kit.town("cron").hand.rotation_euler = (0, 0, -kit.math.tau * .1 * t)

    if row.hero[0] < t < row.hero[1] + .6:
        gone = kit.inc(kit.seg(t, row.hero[1], row.hero[1] + .5))               # it goes into the screen of phone B
        now = kit.fly(hero, flights, t, s=kit.lerp(.8, .1, gone) * kit.outb(kit.seg(t, 2.6, 2.9)), fade=8.2)
        kit.studs(t)
        if now is None and t < row.hero[1]: kit.face(hero, (0, -1.05, 1.35), s=.8)     # it waits at the chest of the doll
    new = t >= row.hero[1]
    kit.phone("B").show(table=["AH"] if new else [], glow=kit.math.exp(-(t - row.hero[1]) * 3.5) * new)
