"""B14g Dynamite (STORYBOARD_BOTS.md 1663-1678, BP-G2).

A larger network scored each legal move and played the top one. It learned from the places of its own games: four small copies of the
doll play four toy games, their places (1, 2, 2, 4) fly into the funnel as tokens, and the bars of the moves change by 0.04.
The bot lost at once: the win gauge stands far left of 50% against New York, and the doll and the funnel hop into the crate.

Changes against the storyboard (no collisions, nothing unexplained): the four score bars stand on the floor in front of the rack under the
four candidate cards (a bar behind a lifted card would be hidden by it); the toy games stand on the floor at y -2.4.
Until story.py has the row B14g, ROW gives the times and the words of the storyboard."""
import math

from mathutils import Vector

from kit.ease import bump, lerp, outb, seg, sm
from kit.trial_g2 import KH, KV, KW, GrpoToy, Bars, Run, fx, fxv, has_row, make_row

ID = "B14g"
LEN = 10.0
KT = lambda p: (14, 22, 4.0, p, 40)
KH2 = (0, 30, 5.2, (0, -1.2, .45), 38)           # the hand, the bars and the four games
TOY = (1.60, -0.40, 0)
BARS_H = (.10, .20, .14, .07)           # the scores of the four candidate moves; the second one is the top and plays
PLACES = (1, 2, 2, 4)                   # the places of the four toy games
WIN = fxv("BF92.2", 15) / 100 if fxv("BF92.2", 15) > 1 else fxv("BF92.2", .15)       # the share of wins, 0 to 1
GAME_X, GAME_Y = (-1.5, -.5, .5, 1.5), -2.30


def _row():
    keys = [(0, KW), (.3, KW), (.8, KH2), (3.5, KH2), (3.9, KT((1.6, -.4, .25))), (7.0, KT((1.6, -.4, .25))), (7.6, KV), (8.9, KV), (9.7, KW), (LEN, KW)]
    return make_row(ID, "Dynamite", LEN, keys,
                    caps=[(.4, "A net scored each legal move. It played a group of games with itself.", 3.4), (3.7, "Moves from the better games got more weight.", 6.9)],
                    plates=[(3.7, "grpo", "learn from your own places"), (7.6, "crate", "deleted " + fx("BF88.date", "11 June 2026")), (1.6, "move_scores", "move scores")],
                    nums=[(1, 7.4, 9.0, fx("BF92.2", "15%"), "wins against New York, heads-up")],
                    sounds=[(.4, "rising tone"), (3.7, "ratchet"), (8.5, "lid close")])


if not has_row(ID): ROW = _row()


def build(k):
    global kit, R, S, toy, bars, games, marbles, copies, ny, gauge, pts
    kit = k
    import importlib
    from kit import citydolls, shelf, worlds, transformer as T
    R = Run(kit, ID, seats=2, word="dynamite (GRPO)", date=fx("BF91.date", "11 May 2026"), mark="fuse"); S = R.S
    toy = GrpoToy(loc=TOY)
    # the four bars on the floor in front of the rack, under the candidate cards 0 to 3
    rack_loc = Vector((0, -shelf.SEAT_R, 0))
    pts = []
    for i in range(4):
        a = (i - 2) * S.rack.PITCH / S.rack.R
        pts.append((S.rack.R * 1.18 * math.sin(a), rack_loc.y - S.rack.R * 1.18 * math.cos(a), 0.0))
    bars = Bars("move_scores", pts); bars.a.plate_at = (0, -.25, .5)
    # the four toy games with their copies of the doll
    games, copies = [], []
    for i in range(4):
        w = worlds.World(4, f"toy game {i}"); games.append(w)
        copies.append(shelf.plain(f"copy {i}"))
    marbles = worlds.Marbles("game marbles", n=4, r=.03)
    ny = citydolls.make(1, scale=.6 / 2.2, plinth=False)
    gauge = T.Gauge(key="win_ruler", loc=(-1.70, -.30, .55))
    from kit.mesh import box
    from kit.mats import BRASS
    gp = kit.actor("gauge_posts", (-1.70, -.30, 0))
    for x in (-.5, .5): box("gauge post", .03, .03, .49, gp.e, BRASS, (x, .02, 0), .006)
    globals()["gp"] = gp


def pose(t):
    k = R.begin(t)
    S.aim(TOY, seg(t, 3.4, 4.0) * (1 - seg(t, 7.2, 7.8)))
    toy.put()
    gone = R.finish(t, 8.7, "crate", toy)
    # ---- the candidate cards, the bars and the top card
    top = max(range(4), key=lambda i: BARS_H[i])
    if k > 1e-3 and not gone:
        for i in range(4):
            if i == top: R.lift_card(i, t, 1.0 + .1 * i, 2.9, (0, -.30, S.table.top_z))
            else: R.lift_card(i, t, 1.0 + .1 * i, 1e9, (0, 0, 0))
        if t >= 8.6: pass
    h = [BARS_H[i] * outb(seg(t, 1.5 + .12 * i, 2.1 + .12 * i)) for i in range(4)]
    h[0] += .04 * sm(seg(t, 5.0, 5.6)); h[3] -= .04 * sm(seg(t, 5.0, 5.6))
    shown = 1 - sm(seg(t, 8.9, 9.2))
    bars.a.put()
    for i in range(4): bars.set(i, h[i] * shown if t > 1.5 else 0)
    # ---- the four games
    pu = seg(t, 1.4, 3.2)
    gs = sm(seg(t, 1.0, 1.4)) * (1 - sm(seg(t, 6.2, 6.7)))
    pts_m, lanes = [], []
    for i, (w, c) in enumerate(zip(games, copies)):
        p = Vector((GAME_X[i], GAME_Y, 0))
        w.put(p, 0.0, s=1.5 * max(gs, 1e-3), show=gs > 1e-3); w.deal(1.0)
        c.put(Vector((GAME_X[i], GAME_Y + .42, 0)), s=.5 * max(gs, 1e-3), show=gs > 1e-3)
        gone_i = t >= 3.6 + .25 * i
        if gs > .5 and not gone_i and pu > 0: pts_m.append(p + w.marble(pu, PLACES[i]) * 1.5); lanes.append(i)
    marbles.set(pts_m, lanes)
    # ---- the tokens fly from the cups to the funnel
    for i in range(4):
        cup = Vector((GAME_X[i], GAME_Y, 0)) + games[i].marble(1.0, PLACES[i]) * 1.5
        toy.token(i, t, 3.6 + .25 * i, cup - Vector(TOY))
    toy.lean(seg(t, 4.9, 5.5))
    # ---- New York and the win gauge
    ny_s = outb(seg(t, 7.0, 7.5)) * (1 - sm(seg(t, 9.0, 9.4)))
    S.opponents[0].put(show=ny_s < 1e-3 and t < 7.0)
    ny.set((0, 1.05, 0), 0.0, s=max(ny_s, 1e-3), show=ny_s > 1e-3)
    gsz = sm(seg(t, 7.0, 7.4)) * (1 - sm(seg(t, 9.0, 9.4)))
    gauge.put(s=max(gsz, 1e-3), show=gsz > 1e-3); gp.put(s=max(gsz, 1e-3), show=gsz > 1e-3)
    gauge.set(WIN * sm(seg(t, 7.8, 8.6)))
