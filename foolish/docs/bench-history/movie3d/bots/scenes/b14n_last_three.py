"""B14n The last three (STORYBOARD_BOTS.md 1766-1783, BP-G2). The trial stage has no trial doll; three small toys lie on the table: the knob board (seven knobs turn, the needle
stays at zero), the scroll "astrolite" (it unrolls 0.30 with three wax seals) and the matchbox, which slides to the research shelf (stencil "parked").
Changes: the stage stencil says "parked" from the start; the three toys sink at 6.8 s so that the scene ends on the matched frame."""
import math
from mathutils import Vector
from kit import shelf
from kit.ease import bump, lerp, outb, seg, sm
from kit.trial_g2 import KH, KV, KW, Run, Scroll, fx, has_row, make_row

ID = "B14n"; LEN = 8.0


def _row():
    keys = [(0, KW), (.4, KW), (.6, KH), (5.0, KH), (5.9, KV), (6.8, KV), (7.4, KW), (LEN, KW)]
    return make_row(ID, "The last three", LEN, keys,
                    caps=[(.3, "Seven changes to Moscow's notebook. The needle stayed at zero.", 3.0), (3.1, "Astrolite: Warsaw with three rules for the defender.", 5.5), (5.6, "A contest for very small bots waits on a shelf.", 7.3)],
                    plates=[(.4, "belief_knobs", "belief knobs, November 2026: " + fx("BF99.gains", "0 proven gains")), (3.2, "astrolite", "a research brain. No result in the repository."), (5.6, "matchbox", "parked")],
                    end=("black",), sounds=[(.6, "click"), (3.2, "paper roll"), (6.0, "slide")])


if not has_row(ID): ROW = _row()


def build(k):
    global kit, R, S, knobs, scroll, box_
    kit = k
    R = Run(kit, ID, seats=4, word="", date="", doll=False, research="parked", ruler_label=""); S = R.S
    top = S.table.top_z + .003
    knobs = shelf.Knobs(key="belief_knobs", loc=(0, -.30, top)); scroll = Scroll("astrolite", (-.40, .12, top + .008), lines=("rule 1", "rule 2", "rule 3")); box_ = shelf.Matchbox("tiny durak bots", key="matchbox", loc=(0, .05, top))
    S.board.e.scale = (1, 1, 1)
    knobs.lsize, knobs.plate_at = .05, (0, -.05, .34)       # the plates scale with the toys, so they get smaller labels set low and in front
    scroll.lsize, scroll.plate_at = .04, (0, -.05, .30)
    box_.lsize, box_.plate_at = .035, (0, -.1, .08)


K = 2.5     # the toys are 2.5 times their model size; one toy lies on the table at a time


def pose(t):
    R.begin(t, board=(1e9, None))
    top = S.table.top_z + .003
    c = Vector((0, .05, top))
    def grow(t0, t1, t2, t3):        # 0 before t0, rises to 1 by t1, stays to t2, sinks to 0 by t3
        return max(sm(seg(t, t0, t1)) * (1 - sm(seg(t, t2, t3))), 1e-3)
    gk = grow(.05, .45, 2.8, 3.2); gs = grow(3.0, 3.4, 5.1, 5.5)
    knobs.put(c, s=2.0 * gk, show=gk > 1e-3); scroll.put(c + Vector((0, 0, .008)), s=K * gs, show=gs > 1e-3)
    for i in range(7): knobs.turn(i, seg(t, .5 + .15 * i, .8 + .15 * i))
    knobs.needle_at(0.0)
    scroll.unroll(seg(t, 3.5, 4.3))
    u = seg(t, 5.7, 6.4); a = c; b = S.shelf.top() + Vector((0, 0, .02))
    gm = max(sm(seg(t, 5.3, 5.6)), 1e-3)
    box_.put(a.lerp(b, sm(u)) + Vector((0, 0, .9 * bump(u))), s=K * gm * (1 + .3 * sm(u)), show=gm > 1e-3 and t < 7.2)
