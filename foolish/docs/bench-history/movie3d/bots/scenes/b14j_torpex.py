"""B14j Torpex (STORYBOARD_BOTS.md 1708-1722, BP-G2).
It kept the search and replaced each play-out by one look of a small net. A marble stops after 0.10 of its run, the glass ball clouds and shows an example
number, the marble jumps to cup 2; three more tables do the same. Two target boards with darts (net 2 tighter) and two place sliders (net 2 lower = worse).
Then the ball goes clear and the doll and the ball hop into the crate.
Changes: the toy table (scale 3.0) stands at (1.90, -0.90); the three more tables stand in a row behind at y 1.5 (a stack would cut the table)."""
import math
from mathutils import Vector
from kit import shelf, worlds
from kit.ease import bump, lerp, outb, seg, sm
from kit.trial_g2 import LOOSE, TIGHT, KV, KW, Delta, Run, Target, fx, fxv, has_row, make_row

ID = "B14j"; LEN = 10.0
W = Vector((1.90, -0.90, 0)); K2 = (14, 22, 4.4, (1.9, -.8, .35), 40); K3 = (16, 22, 4.6, (2.8, .2, .9), 38)
EXTRA = [Vector((1.3, 1.5, 0)), Vector((2.1, 1.5, 0)), Vector((2.9, 1.5, 0))]
V1, V2 = fxv("BF93.worse", .473), fxv("BF219.v2", .635)


def _row():
    keys = [(0, KW), (.4, KW), (.8, K2), (3.5, K2), (3.9, K3), (7.0, K3), (7.6, KV), (9.0, KV), (9.7, KW), (LEN, KW)]
    return make_row(ID, "Torpex", LEN, keys,
                    caps=[(.4, "It did not play a world out. A net looked once and guessed the place.", 3.4), (3.7, "The net that guessed better played worse.", 6.9)],
                    plates=[(3.9, "target_1", "net 1"), (4.2, "target_2", "net 2: better guesses"), (5.8, "delta_1", fx("BF93.worse", "+0.473 places") + " worse"), (6.0, "delta_2", fx("BF219.v2", "+0.635 places") + " worse"),
                            (7.6, "crate", "learning lost to simulation here. Deleted " + fx("BF97.date", "11 October 2026"))], sounds=[(1.5, "glass hum"), (3.9, "darts"), (8.6, "lid close")])


if not has_row(ID): ROW = _row()


def build(k):
    global kit, R, S, world, extra, marble, ball, t1, t2, d1, d2
    kit = k
    R = Run(kit, ID, seats=4, word="torpex", date=fx("BF93.date", "3 July 2026"), mark="eye"); S = R.S
    world = worlds.World(4, "toy table"); extra = [worlds.World(4, f"copy table {i}") for i in range(3)]
    marble = worlds.Marbles("torpex marbles", n=4, r=.05)
    ball = shelf.Torpex("2.3", key="torpex")
    t1 = Target("target_1", (2.60, .30, 0), LOOSE); t2 = Target("target_2", (3.10, .30, 0), TIGHT)
    d1 = Delta("delta_1", (2.60, -.25, 0)); d2 = Delta("delta_2", (3.10, -.25, 0))


def _run(w, loc, s, u0, place=2):
    """The marble of a table: stops at 0.10 of the run, then jumps to the cup: returns a world point."""
    return None


def pose(t):
    R.begin(t)
    S.aim(W + Vector((0, 0, .5)), seg(t, .8, 1.5) * (1 - seg(t, 7.0, 7.6)))
    ts = sm(seg(t, 6.9, 7.3))
    gs = 1 - sm(seg(t, 8.6, 9.0))
    world.put(W, 0.0, s=3.0 * max(gs, 1e-3), show=gs > 1e-3); world.deal(1.0)
    pts = []
    def mpos(w, loc, s, t0):
        u = seg(t, t0, t0 + .4) * .1 / .85 * .85
        a = w.marble(.1 * seg(t, t0, t0 + .4), 2)
        j = seg(t, t0 + 1.2, t0 + 1.5); b = w.marble(1.0, 2)
        p = a.lerp(b, sm(j)) + Vector((0, 0, .08 * bump(j)))
        return loc + p * s
    if t > .9 and gs > .5: pts.append(mpos(world, W, 3.0, .9))
    sh = [seg(t, 2.4 + .3 * i, 2.6 + .3 * i) for i in range(3)]
    for i, w in enumerate(extra):
        w.put(EXTRA[i], 0.0, s=1.5 * max(gs, 1e-3), show=gs > 1e-3 and t > 2.2); w.deal(1.0)
        if t > 2.3 and gs > .5:
            a = w.marble(.1, 2); j = seg(t, 2.5 + .3 * i, 2.8 + .3 * i); b = w.marble(1.0, 2)
            pts.append(EXTRA[i] + (a.lerp(b, sm(j)) + Vector((0, 0, .06 * bump(j)))) * 1.5)
    marble.set(pts, list(range(len(pts))))
    ball.put(W + Vector((0, 0, .36 + .003)), s=max(gs, 1e-3) if t < 7.0 else 1.0)
    ball.show(sm(seg(t, 1.5, 2.1)) * (1 - sm(seg(t, 7.0, 7.6))))
    for tg, off in ((t1, 3.9), (t2, 4.6)):
        tg.put(show=t > 3.4)
        for i in range(5): tg.dart(i, t, off + .1 * i)
    for d, v, t0 in ((d1, V1, 5.4), (d2, V2, 5.7)):
        d.put(show=t > 3.4); d.set(v * sm(seg(t, t0, t0 + .6)))
    gone = R.finish(t, 8.0, "crate", ball)
    for g in (t1, t2, d1, d2):
        if t > 8.5: g.put(s=max(1 - sm(seg(t, 8.5, 8.9)), 1e-3), show=t < 8.9)
