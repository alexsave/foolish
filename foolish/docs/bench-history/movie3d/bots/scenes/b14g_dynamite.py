"""B14g Dynamite (STORYBOARD_BOTS.md 1663-1678, BP-G2).

A larger network scored each legal move and played the top one. It learned from the places of its own games: four small copies of the
doll play four toy games, their places (1, 2, 2, 4) fly into the funnel as tokens, and the bars of the moves change by 0.04.
The bot lost at once: the win gauge stands far left of 50% against New York, and the doll and the funnel hop into the crate.

Changes against the storyboard (no collisions, nothing unexplained): the four score bars stand on the floor in front of the rack under the
four candidate cards (a bar behind a lifted card would be hidden by it); the toy games stand on the floor at y -2.4.
The row is story.py's B14g: marks lift .4, bars .8, play 1.6, games 2.0, tokens 3.8, lean 4.8, grow 5.4, new_york 7.0, hop 8.2."""
import math

from mathutils import Vector

from kit.ease import bump, lerp, outb, seg, sm
from kit.trial_g2 import GrpoToy, Bars, Run, fx, fxv

ID = "B14g"
TOY = (1.60, -0.40, 0)
BARS_H = (.05, .20, .12, .08)           # the scores of the four candidate moves (row tables "bars"); the second one is the top and plays
PLACES = (1, 2, 2, 4)                   # the places of the four toy games (row tables "places")
WIN = fxv("BF92.2", 15) / 100 if fxv("BF92.2", 15) > 1 else fxv("BF92.2", .15)       # the share of wins, 0 to 1
GAME_X, GAME_Y = (-1.5, -.5, .5, 1.5), -2.30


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
        pts.append((S.rack.R * 1.18 * math.sin(a), rack_loc.y - S.rack.R * 1.18 * math.cos(a), S.rack.Z + .32))
    # the camera of the row stands close, so the bars stand on four thin posts just above the lifted cards: the bars are in the frame
    bars = Bars("move_scores", pts); bars.a.plate_at = (0, -.25, .5)
    bars.a.mid = Vector((sum(p[0] for p in pts) / 4, sum(p[1] for p in pts) / 4, .40))      # the middle of the four bars, not the origin
    from kit.mesh import box as _box
    from kit.mats import BRASS as _BR
    for p in pts: _box("bar post", .014, .014, S.rack.Z + .31, bars.a.e, _BR, (p[0] - .007, p[1] - .007, 0), .003)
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
    gone = R.finish(t, 8.2, "crate", toy)
    # ---- the candidate cards, the bars and the top card
    top = max(range(4), key=lambda i: BARS_H[i])
    if k > 1e-3 and not gone:
        for i in range(4):
            if i == top: R.lift_card(i, t, 1.0 + .1 * i, 2.9, (0, -.30, S.table.top_z))
            else: R.lift_card(i, t, 1.0 + .1 * i, 1e9, (0, 0, 0))
    h = [BARS_H[i] * outb(seg(t, 1.5 + .12 * i, 2.1 + .12 * i)) for i in range(4)]
    h[0] += .04 * sm(seg(t, 5.4, 6.0)); h[3] -= .04 * sm(seg(t, 5.4, 6.0))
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
        gone_i = t >= 3.8 + .15 * i
        if gs > .5 and not gone_i and pu > 0: pts_m.append(p + w.marble(pu, PLACES[i]) * 1.5); lanes.append(i)
    marbles.set(pts_m, lanes)
    # ---- the tokens fly from the cups to the funnel
    for i in range(4):
        cup = Vector((GAME_X[i], GAME_Y, 0)) + games[i].marble(1.0, PLACES[i]) * 1.5
        toy.token(i, t, 3.8 + .15 * i, cup - Vector(TOY))
    toy.lean(seg(t, 4.8, 5.4))
    # ---- New York and the win gauge
    ny_s = outb(seg(t, 7.0, 7.5)) * (1 - sm(seg(t, 9.0, 9.4)))
    S.opponents[0].put(show=ny_s < 1e-3 and t < 7.0)
    ny.set((0, 1.05, 0), 0.0, s=max(ny_s, 1e-3), show=ny_s > 1e-3)
    gsz = sm(seg(t, 7.0, 7.4)) * (1 - sm(seg(t, 9.0, 9.4)))
    gauge.put(s=max(gsz, 1e-3), show=gsz > 1e-3); gp.put(s=max(gsz, 1e-3), show=gsz > 1e-3)
    gauge.set(WIN * sm(seg(t, 7.8, 8.6)))
