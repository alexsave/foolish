"""B14m Cordite Max (STORYBOARD_BOTS.md 1753-1764, BP-G2). A seat dial turns from 2 to 6; Warsaw's tower of toy tables grows from 4 to 8, the crowned doll's stays at 4.
The paper crown slips and falls, the doll hops into the crate and the crown flutters after it.
Changes: the towers stand at (2.0, -0.5) and (2.95, -0.5) so that they clear the east grey doll; the tables are scale 1.2; the trial doll is the Warsaw doll at 1.20."""
import math
from mathutils import Vector
from kit import b14looks, citydolls, shelf, worlds
from kit.mesh import empty
from kit.ease import bump, lerp, outb, seg, sm
from kit.trial_g2 import KV, KW, Dial, Run, Tower, fx, has_row, make_row

class Tall(Tower):
    """A tower with more room between the planks, so that each toy table shows from the camera above."""
    PITCH = .30


ID = "B14m"; LEN = 8.0
KT2 = (-4, 20, 6.6, (1.1, -.6, 1.1), 34)


def _row():
    keys = [(0, KW), (.4, KW), (.8, KT2), (4.0, KT2), (4.4, KV), (6.8, KV), (7.4, KW), (LEN, KW)]
    return make_row(ID, "Cordite Max", LEN, keys,
                    caps=[(.4, "Max had one fixed number of worlds. At a large table Warsaw had twice as many.", 3.9), (4.2, "It left the roster. The repository holds no strength number for it.", 7.3)],
                    plates=[(1.2, "tower_max", "Max"), (1.4, "tower_warsaw", "Warsaw"), (1.0, "seat_dial", "seats at the table")], sounds=[(.8, "click"), (5.0, "paper rustle"), (6.0, "lid close")])


if not has_row(ID): ROW = _row()


def build(k):
    global kit, R, S, dial, tmax, twar, wmax, wwar, plain, crown
    kit = k
    city = citydolls.make(5, scale=1.2 / 2.2, plinth=False)
    R = Run(kit, ID, seats=4, word="cordite_max", date="July 2026", city=city); S = R.S
    dial = Dial("seat_dial", (1.15, -1.25, .004)); dial.plate_at = (0, .14, .07); dial.lsize = .022
    tmax = Tall("tower_max", (2.0, -.5, 0), n=8); twar = Tall("tower_warsaw", (2.95, -.5, 0), n=8)
    wmax = [worlds.World(4, f"max table {i}") for i in range(4)]; wwar = [worlds.World(4, f"warsaw table {i}") for i in range(8)]
    stacks = empty("stacks"); stacks.location = (1.45, -.4, 1.0); kit.name("stacks", stacks)
    plain = citydolls.make(5, scale=.8 / 2.2, plinth=False)
    crown = shelf.Crown("MAX", key="crown", r=.30)


def pose(t):
    R.begin(t)
    # The toys grow in from 0.2 s (after the empty border) and sink at 7.0 s, so that both borders show the plain stage (G2).
    g = max(sm(seg(t, .2, .7)) * (1 - sm(seg(t, 7.0, 7.4))), 1e-3); on_ = g > 1e-3
    dial.put(Vector((1.15, -1.25, .004)), s=5.0 * g if t < 5.0 else 1e-3, show=on_ and t < 5.0); dial.seats(seg(t, .8, 1.6))
    for tw in (tmax, twar):
        tw.put(s=g, show=on_)
    def at(tw, k):
        p = tw.plank(k); return Vector((p.x, p.y, tw.loc.z + (p.z - tw.loc.z) * g))
    n = 4 + round(4 * sm(seg(t, .8, 1.6)))
    for i, w in enumerate(wmax): w.put(at(tmax, i), 0.0, s=.85 * g, show=on_); w.deal(1.0)
    for i, w in enumerate(wwar):
        grow = max(outb(seg(t, .9 + .15 * (i - 4), 1.3 + .15 * (i - 4))) if i >= 4 else 1, 1e-3)
        w.put(at(twar, i), 0.0, s=.85 * g * grow, show=on_ and i < n); w.deal(1.0)
    plain.set(Vector((2.5, .7, 0)), 0.0, s=g, show=on_)
    head = Vector((0, -1.05, b14looks.CROWN_Z * 1.2 / 2.2))
    fall = seg(t, 4.4, 5.2); fly = seg(t, 5.9, 6.6)
    if t < .8: crown.put(show=False)
    elif fall <= 0: crown.put(head, rot=(0, 0, 0))
    elif fall < 1: crown.fall(head, Vector((.35, -1.5, .02)), fall)
    elif fly < 1: crown.fall(Vector((.35, -1.5, .02)), Vector((-3.4, -1.1, .55)), fly)
    else: crown.put(show=False)
    R.finish(t, 5.4, "crate", None)
