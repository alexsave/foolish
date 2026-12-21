"""B14h Fulminate (STORYBOARD_BOTS.md 1680-1692, BP-G2).

Warsaw's search plus a guess, from the game's log, of what kind of player sits at each seat. A grey doll plays a trump on a low card, a log strip
flies to the trial doll, two paper masks ("dice", "strong") fly to two grey dolls; on the toy world table the same masks stand at the same seats
and the marble curves wide at the "dice" seat (a die rolls there) and keeps the groove at the "strong" seat. Two result plates, then the doll and the masks
slide to the research shelf.
Until story.py has the captions of B14h, ROW gives the times and the words of the storyboard."""
import math

from mathutils import Vector

from kit import cards, shelf, state, worlds
from kit.ease import bump, lerp, outb, seg, sm
from kit.mesh import obj
from kit.trial_g2 import KH, KV, KW, Die, FreeMask, Masks, Run, Slab, Strip, fx, has_row, make_row

ID = "B14h"
LEN = 10.0
TOY = (1.60, -0.40, 0)
WORLD = Vector((1.10, -1.30, 0))
K2 = (12, 24, 4.2, (1.1, -1.2, .5), 38)


def _row():
    keys = [(0, KW), (.4, KW), (3.5, KW), (3.9, K2), (7.0, K2), (7.6, KV), (8.9, KV), (9.7, KW), (LEN, KW)]
    return make_row(ID, "Fulminate", LEN, keys,
                    caps=[(.4, "It watched how each player played and gave each one a label.", 3.4), (3.7, "In its play-outs each seat then played in that style.", 6.9)],
                    plates=[(8.0, "fulminate_result", "it gained against weak tables only")],
                    nums=[], notes=[(7.4, 9.0, "win rate against Warsaw, 4 seats")], sounds=[(1.0, "page"), (4.0, "die")])


if not has_row(ID): ROW = _row()


def build(k):
    global kit, R, S, masks, strip, free, wmasks, world, die, marble, cardA, cardB, win, lose
    kit = k
    from kit.mats import hexc
    R = Run(kit, ID, seats=4, word="fulminate", date=fx("BF217.date", "12 June 2026"), mark="glass"); S = R.S
    masks = Masks(loc=TOY)
    free = [FreeMask("mask_dice", "dice"), FreeMask("mask_strong", "strong")]
    wmasks = [FreeMask("table_dice", "dice"), FreeMask("table_strong", "strong")]
    strip = Strip()
    world = worlds.World(4, "toy table"); marble = worlds.Marbles("fulminate marble", n=1, r=.04)
    die = Die()
    cardA, cardB = [kit.actor(f"played {n}", (0, 0, 0)) for n in "AB"]
    for a, c in ((cardA, "6H"), (cardB, "QS")):
        o = obj("card " + c, cards.small(c), a.e); o.scale = (.7, .7, .7)
    win = Slab("fulminate_result", (-1.35, -.30, .0), "+17 points against weak players", "#2E8B57", .70)
    lose = Slab("fulminate_strong", (-1.35, -.30, .0), "-3 to -5 against strong players", "#8C939C", .70)


def _face(k):
    """The face of the grey doll k (0 east, 1 north, 2 west) in the world, and its yaw."""
    from kit.transformer import seat_angles
    a = seat_angles(4)[k + 1]; c = Vector((shelf.SEAT_R * math.sin(a), -shelf.SEAT_R * math.cos(a), .47))
    d = Vector((-math.sin(a), math.cos(a), 0))              # toward the table centre
    return c + d * .165, -a


def pose(t):
    R.begin(t, ruler=True)
    S.aim(TOY, seg(t, 1.5, 2.2) * (1 - seg(t, 7.2, 7.8)))
    top = S.table.top_z
    masks.put()
    # ---- the cards of seat 2: a trump on a low card
    pa = seg(t, .6, 1.1); pb = seg(t, 1.0, 1.5)
    ea = Vector((.55, 0, 0)); 
    for a, p, base, lay in ((cardA, pa, Vector((.12, -.05, top + .006)), 0), (cardB, pb, Vector((.14, -.03, top + .012)), 1)):
        state.vis(a.e, p > 0)
        a.put(Vector((1.05, 0, .55 + .3)).lerp(base, sm(p)) + Vector((0, 0, .1 * bump(p))), rot=(0, 0, 0), show=p > 0)
    # ---- the log strip flies from the table to the trial doll
    u = seg(t, 1.5, 2.1)
    p = Vector((.14, -.03, top + .02)).lerp(Vector((0, -1.05, .95)), sm(u)) + Vector((0, 0, .25 * bump(u)))
    strip.put(p, rot=(0, 0, 0), s=max(1 - sm(seg(t, 2.1, 2.3)), 1e-3), show=u > 0 and t < 2.3)
    # ---- the masks fly to the grey dolls
    for j, (i, t0, k) in enumerate(((0, 2.2, 0), (3, 2.7, 1))):
        u = seg(t, t0, t0 + .5)
        masks.mask(i, show=u <= 0)
        a = Vector(TOY) + masks.rest[i] + Vector((0, 0, .27)); b, yaw = _face(k)
        pos = a.lerp(b, sm(u)) + Vector((0, 0, .2 * bump(u)))
        gone = t > 7.6
        free[j].put(pos, yaw=yaw * sm(u), show=u > 0 and not gone)
    # ---- the toy table: masks at the seats, the marble, the die
    ws = sm(seg(t, 3.3, 3.8)) * (1 - sm(seg(t, 7.5, 7.9)))
    world.put(WORLD, 0.0, s=2.5 * max(ws, 1e-3), show=ws > 1e-3); world.deal(1.0)
    for j, (seat, w) in enumerate(((1, 0), (3, 1))):
        a = world.seat_angle(seat); q = WORLD + Vector((math.sin(a) * .13 * 2.5, -math.cos(a) * .13 * 2.5, world.fan_z * 2.5 + .02))
        wmasks[j].put(q + Vector((0, 0, .09 * ws)), yaw=-a * 0 + (math.pi if False else 0), s=1.0 * max(ws, 1e-3) * .9, show=ws > 1e-3 and t < 7.9)
    mu = seg(t, 4.3, 6.2)
    p = world.marble(mu, 2); ang = math.atan2(p.x, -p.y)
    da = (ang - world.seat_angle(1) + math.pi) % math.tau - math.pi
    wide = .06 * math.exp(-(da / .45) ** 2) * (mu < .85)
    r = math.hypot(p.x, p.y) + wide
    q = Vector((math.sin(ang) * r, -math.cos(ang) * r, p.z))
    marble.set([WORLD + q * 2.5] if 0 < mu and ws > .5 else [], [0])
    dd = seg(t, 4.9, 5.7); seat1 = WORLD + Vector((math.sin(world.seat_angle(1)) * .20 * 2.5, -math.cos(world.seat_angle(1)) * .20 * 2.5, .30))
    die.put(seat1 + Vector((0, 0, .08 * bump(dd))), rot=(dd * 9, dd * 7, dd * 5), show=0 < dd and ws > .5)
    # ---- the plates and the end
    gs = sm(seg(t, 7.3, 7.8)) * (1 - sm(seg(t, 9.0, 9.4)))
    win.loc = Vector((-1.35, -.55, .45)); lose.loc = Vector((-1.35, -.55, .22))
    win.grow(seg(t, 7.3, 7.8) * (1 - sm(seg(t, 9.0, 9.4)))); lose.grow(seg(t, 7.8, 8.3) * (1 - sm(seg(t, 9.0, 9.4))))
    R.finish(t, 8.0, "shelf", masks)
