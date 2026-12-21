"""B14h Fulminate (STORYBOARD_BOTS.md 1680-1692, BP-G2).

Warsaw's search plus a guess, from the game's log, of what kind of player sits at each seat. A grey doll plays a trump on a low card, a log strip
flies to the trial doll, two paper masks ("dice", "strong") fly to two grey dolls; on the toy world table the same masks stand at the same seats
and the marble curves wide at the "dice" seat (a die rolls there) and keeps the groove at the "strong" seat. Two result plates, then the doll and the masks
slide to the research shelf.
The row is story.py's B14h (marks trump .4, log 1.0, mask1 1.6, mask2 2.3, marble 4.0, die 4.6, results 7.0, slide 8.2)."""
import math

from mathutils import Vector

from kit import cards, shelf, state, worlds
from kit.ease import bump, lerp, outb, seg, sm
from kit.mesh import obj
from kit.trial_g2 import Die, FreeMask, Masks, Run, Slab, Strip, fx

ID = "B14h"
LEN = 10.0
TOY = (1.60, -0.40, 0)
WORLD = Vector((1.10, -1.30, 0))


def build(k):
    global kit, R, S, masks, strip, free, wmasks, world, die, marble, cardA, cardB, win, lose
    kit = k
    from kit.mats import hexc
    R = Run(kit, ID, seats=4, word="fulminate", date=fx("BF217.date", "12 June 2026"), mark="glass"); S = R.S
    state.name("side_shelf", S.shelf); state.ACTORS["side_shelf"] = S.shelf
    masks = Masks(loc=TOY)
    free = [FreeMask("mask_dice", "dice"), FreeMask("mask_strong", "strong")]
    wmasks = [FreeMask("table_dice", "dice"), FreeMask("table_strong", "strong")]
    strip = Strip()
    world = worlds.World(4, "toy table"); marble = worlds.Marbles("fulminate marble", n=1, r=.04)
    die = Die()
    cardA, cardB = [kit.actor(f"played {n}", (0, 0, 0)) for n in "AB"]
    for a, c in ((cardA, "6H"), (cardB, "QS")):
        o = obj("card " + c, cards.small(c), a.e); o.scale = (.7, .7, .7)
    win = Slab("result_weak", (-1.35, -.30, .0), "+17 points against weak players", "#2E8B57", .70)
    lose = Slab("result_strong", (-1.35, -.30, .0), "-3 to -5 against strong players", "#8C939C", .70)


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
    pa = seg(t, .4, .9); pb = seg(t, .8, 1.3)
    ea = Vector((.55, 0, 0)); 
    for a, p, base, lay in ((cardA, pa, Vector((.12, -.05, top + .006)), 0), (cardB, pb, Vector((.14, -.03, top + .012)), 1)):
        state.vis(a.e, p > 0)
        a.put(Vector((1.05, 0, .55 + .3)).lerp(base, sm(p)) + Vector((0, 0, .1 * bump(p))), rot=(0, 0, 0), show=p > 0)
    # ---- the log strip flies from the table to the trial doll
    u = seg(t, 1.0, 1.6)
    p = Vector((.14, -.03, top + .02)).lerp(Vector((0, -1.05, .95)), sm(u)) + Vector((0, 0, .25 * bump(u)))
    strip.put(p, rot=(0, 0, 0), s=max(1 - sm(seg(t, 1.6, 1.8)), 1e-3), show=u > 0 and t < 1.8)
    # ---- the masks fly to the grey dolls
    for j, (i, t0, k) in enumerate(((0, 1.6, 0), (3, 2.3, 1))):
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
    mu = seg(t, 4.0, 6.2)
    p = world.marble(mu, 2); ang = math.atan2(p.x, -p.y)
    da = (ang - world.seat_angle(1) + math.pi) % math.tau - math.pi
    wide = .06 * math.exp(-(da / .45) ** 2) * (mu < .85)
    r = math.hypot(p.x, p.y) + wide
    q = Vector((math.sin(ang) * r, -math.cos(ang) * r, p.z))
    marble.set([WORLD + q * 2.5] if 0 < mu and ws > .5 else [], [0])
    dd = seg(t, 4.6, 5.4); seat1 = WORLD + Vector((math.sin(world.seat_angle(1)) * .20 * 2.5, -math.cos(world.seat_angle(1)) * .20 * 2.5, .30))
    die.put(seat1 + Vector((0, 0, .08 * bump(dd))), rot=(dd * 9, dd * 7, dd * 5), show=0 < dd and ws > .5)
    # ---- the plates and the end
    gs = sm(seg(t, 7.3, 7.8)) * (1 - sm(seg(t, 9.0, 9.4)))
    win.loc = Vector((-1.35, -.55, .45)); lose.loc = Vector((-1.35, -.55, .22))
    win.grow(seg(t, 7.3, 7.8) * (1 - sm(seg(t, 9.0, 9.4)))); lose.grow(seg(t, 7.8, 8.3) * (1 - sm(seg(t, 9.0, 9.4))))
    R.finish(t, 8.2, "shelf", masks)
