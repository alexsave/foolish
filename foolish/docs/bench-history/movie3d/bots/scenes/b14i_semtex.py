"""B14i Semtex (STORYBOARD_BOTS.md 1694-1706, BP-G2).
A copy of Warsaw that solved the end of each play-out exactly. A marble runs two thirds of the groove, a small double clock gets its button pressed, a
2-level wire tree flashes and the marble drops straight into cup 2. Then the St. Petersburg doll opens, the trial doll hops in, and the toy table and clock go to it.
Change: the toy table (scale 3.0) stands at (1.90, -0.90), not (1.40, -0.50), so that it clears the east grey doll and the rack."""
import math
from mathutils import Vector
from kit import citydolls, solver, worlds
from kit.ease import bump, lerp, outb, seg, sm
from kit.trial_g2 import KV, KW, Run, fx, has_row, make_row

ID = "B14i"; LEN = 8.0
W = Vector((1.90, -0.90, 0)); SP = Vector((3.0, 0.2, 0))
K2 = (14, 22, 4.4, (1.9, -.8, .35), 40); K3 = (6, 24, 5.6, (2.2, -.1, .7), 34)


def _row():
    keys = [(0, KW), (.4, KW), (.8, K2), (4.0, K2), (4.4, K3), (6.8, K3), (7.4, KW), (LEN, KW)]
    return make_row(ID, "Semtex", LEN, keys,
                    caps=[(.4, "Warsaw's copy. It solved the last part of each play-out exactly.", 3.9), (4.2, "Its ideas went into St. Petersburg.", 7.4)],
                    plates=[(4.6, "st_petersburg_plate", "research only, then deleted " + fx("BF97.date", "11 October 2026"))], sounds=[(1.5, "marble"), (3.0, "clock button"), (5.5, "wooden pop")])


if not has_row(ID): ROW = _row()


def build(k):
    global kit, R, S, world, marble, clock, tree, sp, anchor
    kit = k
    R = Run(kit, ID, seats=4, word="semtex", date=fx("BF218.date", "1 July 2026"), mark="wreath"); S = R.S
    world = worlds.World(4, "toy table"); marble = worlds.Marbles("semtex marble", n=1, r=.05)
    clock = solver.Clock(key="double_clock", loc=(W.x - .95, W.y + .1, 0), size=1.4)
    tree = solver.Tree(key="tree", loc=(W.x - 1.6, W.y + .1, 0), fan=(2, 2), rise=.12, spread=.5, back=.04)
    sp = citydolls.make(6, scale=.8 / 2.2, plinth=False)
    anchor = kit.actor("st_petersburg_plate", (SP.x, SP.y, 0), plate_at=(0, -.4, 1.0), lsize=.06)


def pose(t):
    R.begin(t)
    S.aim(W + Vector((0, 0, .3)), seg(t, .8, 1.5) * (1 - seg(t, 7.0, 7.6)))
    fly = seg(t, 4.4, 5.8)
    ws = 1 - sm(seg(t, 6.0, 6.6))
    lerpw = W.lerp(SP + Vector((.6, -.6, 0)), sm(fly)); sc = lerp(3.0, 1.0, sm(fly)) * max(ws, 1e-3)
    world.put(lerpw, 0.0, s=sc, show=ws > 1e-3); world.deal(1.0)
    cx = Vector((W.x - .95, W.y + .1, 0)).lerp(SP + Vector((.9, .2, 0)), sm(fly))
    clock.put(cx, s=max(ws, 1e-3), show=ws > 1e-3); clock.body.scale = (1.4 * lerp(1, .6, sm(fly)),) * 3
    mu = seg(t, 1.0, 2.6) * .67
    if t < 3.4: p = world.marble(mu / .85 * .85, 2) * 3.0
    else: p = None
    drop = seg(t, 3.2, 3.8); cup = world.marble(1.0, 2)
    if t < 3.2: pos = world.marble(mu, 2)
    else: pos = world.marble(.67, 2).lerp(cup, sm(drop)) + Vector((0, 0, .06 * bump(drop)))
    marble.set([lerpw + pos * sc] if t > 1.0 and ws > .5 else [], [0])
    clock.press(0, bump(seg(t, 2.6, 3.0)))
    levels = 2 * sm(seg(t, 2.8, 3.4)) if t < 3.9 else 2.0
    tree.put(); tree.grow(levels); tree.glow(bump(seg(t, 2.9, 3.9)))
    tg = ws
    if ws < 1e-3 or t > 5.8: tree.put(show=False)
    # St. Petersburg: lights, opens, the trial doll hops in, closes
    ss = sm(seg(t, 3.9, 4.3)) * (1 - sm(seg(t, 6.4, 6.9)))
    sp.set(SP, 0.0, s=max(ss, 1e-3), show=ss > 1e-3); sp.lamps(.2 + .8 * sm(seg(t, 4.2, 4.6)))
    sp.open(t, 4.5, up=1.0, back=.5, close=6.0)
    hop = seg(t, 5.0, 5.7)
    if hop > 0:
        a = Vector((0, -1.05, 0)); b = SP + Vector((0, 0, .55)); p = a.lerp(b, sm(hop)) + Vector((0, 0, .8 * bump(hop)))
        S.doll.put(p, s=lerp(1, .3, sm(hop)) * (1 - sm(seg(t, 5.8, 6.0))), show=t < 6.0); S.rack.a.put(s=max(1 - sm(seg(t, 5.0, 5.3)), 1e-3), show=t < 5.3)
        for r in S.rack.cards: r.hide_render = True
    anchor.put(show=False) if False else anchor.put()
