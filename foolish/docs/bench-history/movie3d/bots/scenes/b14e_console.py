"""B14e The console bot (STORYBOARD_BOTS.md "B14e", BP-G1c).

The bot had no strategy: it printed its cards on a terminal and a person typed the number. The doll opens at the waist (it is empty inside),
the five cards appear as lines on the terminal, a wooden hand presses key 2, a brass ball rolls through the speaking tube to the doll, the doll
closes and plays card 2, the grey dolls turn to the desk, the chair turns away; the doll goes into the crate and the desk sinks.
Until story.py has the captions of B14e (WP0c), ROW has the times and the words of the storyboard."""
import math

from mathutils import Vector

from kit import shelf, state, trial_g1 as G
from kit.actor import Actor
from kit.ease import lerp, outb, seg, sm
from kit.trial_g2 import KV, KW, Run, fx, has_row, make_row

ID = "B14e"
LEN = 10.0
HAND = ["9H", "KS", "QD", "7C", "6S"]                  # the order on the terminal is "best first"; the person picks line 2
PICK = 1
T_OPEN, T_LINES, T_GAP, T_KEY, T_BALL, T_CLOSE, T_PLAY, T_TURN, T_CHAIR, T_END = .4, 1.2, .15, 4.0, 4.3, 5.1, 5.3, 5.8, 7.6, 8.4
DESK = (2.30, -0.60)


def _row():
    K = (12, 24, 5.2, (1.2, -.5, .8), 36)
    keys = [(0, KW), (.3, KW), (1.0, K), (7.5, K), (8.0, KV), (9.0, KV), (9.8, KW), (LEN, KW)]
    return make_row(ID, "The console bot", LEN, keys,
                    caps=[(.4, "This bot was empty. It showed its cards on a terminal.", 3.7), (4.0, "A person typed a number. The doll played that card.", 7.3)],
                    plates=[(1.2, "terminal", "your turn: " + fx("BF214.keys", "1 to 5")), (4.3, "tube", "a person"),
                            (8.2, "crate", "a test tool for the developer. Dropped " + fx("BF214.dropped", "16 July 2026"))],
                    sounds=[(.4, "hollow knock"), (4.0, "key press"), (8.7, "lid close")])


if not has_row(ID): ROW = _row()


def build(k):
    global kit, R, S, toy, tube, sc
    kit = k
    word, date = (getattr(kit.s, "tables", {}).get("board") or ("console", fx("BF214.date", "5 January 2026")))
    R = Run(kit, ID, seats=3, word=word, date=date, ruler_n=3); S = R.S
    S.crate.lsize = .08; S.crate.plate_at = (0, -.60, .80); S.crate.tilt = .35
    G.mark_hole(S.doll); G.set_hand(S, HAND)
    toy = G.Console([f"{i + 1}  {c}" for i, c in enumerate(HAND)], key="terminal")
    toy.plate_at = (toy.d.x, toy.d.y - .35, 1.12); toy.lsize = .05
    tube = Actor("tube", (1.97, -.62, .62), lsize=.05, plate_at=(0, -.12, .12))
    sc = [G.card_at("played card", "KS")]


def _turn(o, k, t):
    """A grey doll turns by k (0 to 1) from facing the table to facing the desk."""
    p = o.loc; c = -p; d = Vector((DESK[0], DESK[1], 0)) - p
    ang = lambda v: math.atan2(v.x, -v.y)
    dy = (ang(d) - ang(c) + math.pi) % (2 * math.pi) - math.pi
    r = o.e.rotation_euler; o.put(rot=(0, 0, r.z + dy * k))


def pose(t):
    k = R.begin(t, ruler=t >= 7.0)
    S.aim((1.6, -.6, .5), seg(t, 1.0, 1.6) * (1 - seg(t, 7.2, 7.8)))
    u_end = seg(t, T_END, T_END + .8)
    sink = sm(u_end)
    toy.put(Vector((0, 0, -1.7 * sink)), show=k > 1e-3 and u_end < 1)
    tube.put(Vector((1.97, -.62, .62 - 1.7 * sink)), show=k > 1e-3 and u_end < 1)
    gone = R.finish(t, T_END, "crate", None)
    # the empty doll: the top opens and tilts back from the waist
    op = sm(seg(t, T_OPEN, T_OPEN + .5)) * (1 - sm(seg(t, T_CLOSE, T_CLOSE + .3)))
    top = S.doll.top; top.location = (0, .0 + .12 * op, .30 * op); top.rotation_euler = (-.45 * op, 0, 0)
    # the terminal lines, one each .15 s
    for i in range(5):
        toy.line(i, t >= T_LINES + T_GAP * i)
    toy.press(seg(t, T_KEY, T_KEY + .45))
    toy.ball(seg(t, T_BALL, T_CLOSE))
    toy.turn_away(seg(t, T_CHAIR, T_CHAIR + .6))
    if k > 1e-3 and not gone:
        for i in range(5):
            if i == PICK: R.lift_card(i, t, 1e9, T_PLAY, (0, -.30, S.table.top_z))
            else: R.lift_card(i, t, 1e9, 1e9, (0, 0, 0))
    for i, o in enumerate(S.opponents):
        _turn(o, sm(seg(t, T_TURN, T_TURN + .5)) * (1 - sm(seg(t, T_END, T_END + .5))), t)
