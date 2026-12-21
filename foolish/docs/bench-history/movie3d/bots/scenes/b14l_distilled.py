"""B14l Distilled (STORYBOARD_BOTS.md 1739-1751, BP-G2). A formula of 55 weights copied Warsaw: the steel ruler lies over three candidate cards, its marks glint
in one sweep, one card rises at once; the two-arc clock shows a thin gold sliver. Then the place ruler: Warsaw 2.04, distilled 3.23, line of equal play 2.5.
Changes: the stack of 8 toy tables is a Tower at (2.0, 1.6) behind the Warsaw doll; the Warsaw place 2.04 is a stand-in (the facts have no number for it)."""
import math
from mathutils import Vector
from kit import citydolls, shelf, timeline, worlds
from kit.ease import bump, lerp, outb, seg, sm
from kit.mats import GOLD
from kit.mesh import ball
from kit.trial_g2 import KH, KV, KW, Ruler55, Run, Tower, fx, fxv, has_row, make_row

ID = "B14l"; LEN = 8.0
WARSAW = Vector((2.6, .4, 0)); TOW = Vector((2.0, 1.7, 0)); REST = Vector((1.6, -.4, 0))
PLACE, LEVEL, WP = fxv("BF95.place", 3.23), fxv("BF95.level", 2.5), 2.04
KA = (-4, 28, 5.0, (1.0, -.6, .5), 38)


def _row():
    keys = [(0, KW), (.4, KW), (.8, KA), (4.0, KA), (4.4, KV), (6.8, KV), (7.4, KW), (LEN, KW)]
    return make_row(ID, "Distilled", LEN, keys,
                    caps=[(.4, "A formula of 55 weights copied Warsaw. It searched nothing.", 3.9), (4.2, "Fast, and much weaker: place " + fx("BF95.place", "3.23") + " where " + fx("BF95.level", "2.5") + " is level.", 7.3)],
                    plates=[(1.0, "tower", "Warsaw: toy worlds"), (2.2, "distilled_clock", fx("BF95.speed", "255 times") + " faster")], sounds=[(1.0, "tick"), (3.0, "tick")])


if not has_row(ID): ROW = _row()


def build(k):
    global kit, R, S, rul, clock, tower, tabs, warsaw, marb, bead
    kit = k
    R = Run(kit, ID, seats=4, word="distilled", date=fx("BF95.date", "4 July 2026"), mark="line", ruler_label="places"); S = R.S
    rul = Ruler55(loc=REST); clock = timeline.Clock2(255, 1, (1.9, -1.0), r=.10, post=0, key="distilled_clock", yaw=0.0)
    tower = Tower("tower", TOW); tabs = [worlds.World(4, f"stack table {i}") for i in range(8)]
    marb = worlds.Marbles("stack marbles", n=8, r=.035)
    warsaw = citydolls.make(5, scale=.6 / 2.2, plinth=False)
    bead = ball("warsaw bead", .035, S.ruler.e, GOLD, (.075, 0, S.ruler.z(1)))


def pose(t):
    R.begin(t, ruler=True)
    S.aim(REST, seg(t, .5, 1.0) * (1 - seg(t, 4.0, 4.6)))
    top = S.table.top_z
    warsaw.set(WARSAW, 0.0, s=1.0); tower.put()
    pts = []
    for i, w in enumerate(tabs):
        w.put(tower.plank(i), 0.0, s=1.2, show=True); w.deal(1.0)
        u = seg(t, .8, 2.0)
        if 0 < u < 1 or t >= 2.0: pts.append(tower.plank(i) + w.marble(u, 1 + i % 4) * 1.2)
    marb.set(pts if t > .8 else [], list(range(len(pts))))
    # the trial doll lifts three candidate cards; the ruler lies over them, glints, and one card plays
    for i in (1, 2, 3):
        if i == 2: R.lift_card(i, t, 1.0, 3.4, (0, -.30, top))
        else: R.lift_card(i, t, 1.0, 1e9, (0, 0, 0))
    on = sm(seg(t, 1.6, 2.3)) * (1 - sm(seg(t, 3.0, 3.6)))
    p = REST.lerp(Vector((0, -1.54, .675)), on) + Vector((0, 0, .25 * bump(seg(t, 1.6, 2.3)) + .0)) if t < 3.0 else Vector((0, -1.54, .675)).lerp(REST + Vector((0, 0, 0)), sm(seg(t, 3.0, 3.8))) + Vector((0, 0, .45 * bump(seg(t, 3.0, 3.8))))
    rul.put(p, rot=(0, 0, 0)); rul.glint(seg(t, 2.5, 2.7))
    clock.pose(t, 2.2, show=sm(seg(t, 1.8, 2.2)) * (1 - sm(seg(t, 7.0, 7.4))))
    # the place ruler
    S.ruler.set(PLACE, sm(seg(t, 4.8, 5.6)), frm=1.0)
    bead.location = (.075, 0, S.ruler.z(lerp(1.0, WP, sm(seg(t, 4.4, 5.0)))))
    S.ruler.value.data.body = f"{PLACE:.2f}"
    gone = R.finish(t, 6.0, "shelf", rul)
    for c in (clock,): pass
