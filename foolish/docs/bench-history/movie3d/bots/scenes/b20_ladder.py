"""B20 The ladder again (STORYBOARD_BOTS.md lines 1461-1481, BP-B).

The ride of B01 again, faster, in violet air. As the camera passes a doll, its prop makes one motion and a plate names the idea.
Then Moscow opens: St. Petersburg is inside, Warsaw inside that, Vienna inside that; each top doll holds the one before it.
Last, the whole road in one frame: the eight dolls turn to the card table, where one stool is free.

The road, the dolls, the plinths and the km posts come from scenes/b01_road.py (road_stage), on a copy of that module, so the two
scenes share one layout. The rung signs of the posts stay hidden here: the rung numbers are shown in B01 only.
Until BP-A's kit/citydolls.py gives the props of the dolls, the props are the kit props of the method scenes (dice, notebook, solver,
fusion) and small STAND-IN props for Seoul's rack, Madrid's fan, Warsaw's piano and Moscow's stick.
Until WP0's story.py has the row B20, _row() gives the times, the keys and the words of the storyboard."""
import importlib
import importlib.util
import math
import os
from types import SimpleNamespace as NS

from mathutils import Vector

ID = "B20"
LEN = 18.0

_spec = importlib.util.spec_from_file_location("b20_road_stage", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b01_road.py"))
R = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(R)
XY, NAMES, YAW, S_ROAD = R.XY, R.NAMES, R.YAW, R.S_ROAD

PASS = [.6 + 1.0 * i for i in range(8)]                  # the camera is at doll i; its prop moves in [PASS, PASS + 1.0]
PLATE_ON = 1.6                                           # each plate shows for 1.6 s; one plate at a time
WORDS = ["dice", "rules", "many worlds", "many worlds", "a notebook", "the cheap card", "the exact end", "two races and a stick"]
PROP_AT = (-.52, -.40)                                   # the prop on the plinth, front left of the doll (the km post is front right)
NEST = [(6, .80), (5, .64), (4, .51)]                    # inside Moscow: St. Petersburg, Warsaw, Vienna, against the road size
T_OPEN = [9.2, 10.0, 10.8]                               # Moscow, St. Petersburg, Warsaw open, 0.5 s each, 0.3 s apart
T_CLOSE = [12.6, 12.2, 11.8]                             # they close in reverse order (Warsaw first), all closed by 13.1
OPEN_DUR = .5
OPEN_UP = [(2.2, 2.2), (2.2, 1.0), (1.6, .4)]            # (up, back) of each top half, in doll units: the tops never meet
S_ROAD_NB, S_ROAD_BOOK, S_ROAD_CLOCK = .35, .62, .55     # the sizes of the kit props on a plinth of the road
TABLE = Vector((0, -1.60, 0)); STOOL_R, STOOL_H = .90, .30
SEATED = [7, 6, 5]                                       # the three small dolls at the card table: Moscow, St. Petersburg, Warsaw
T_TURN, T_STOOL = (14.0, 15.0), (15.6, 16.4)
WIDE = (0, 26, 11.5, (0, .2, .7), 30)
NEST_CAM = (16, 22, 4.6, (6.30, -.20, .80), 36)


def _key(*a): return a
def _lerp(a, b, u): return a + (b - a) * u
def _text(zone, t0, t1, s, label=None): return NS(zone=zone, t0=t0, t1=t1, text=s, label=label, roll=None, colour=None)


def _ride_keys():
    keys = []
    for i in range(8):
        x, y = XY[i]; keys.append(_key(PASS[i], _lerp(-28, 24, i / 7), 18, 6.0, (x, y, .75), 34))
    return [_key(0, *keys[0][1:])] + keys + [_key(9.6, *NEST_CAM), _key(13.4, *NEST_CAM), _key(15.2, *WIDE), _key(LEN, *WIDE)]


def _row():
    """The row of the storyboard, used only while story.py has no row B20."""
    texts = [_text("CAP", 9.2, 13.6, "Each of the top four holds the one before it and adds one idea."),
             _text("CENTRE", 14.4, 17.6, "foolish.cards"),
             _text("CENTRE2", 15.4, 17.6, "One seat is free.")]
    plates = []
    for i in range(8):
        plates += [NS(t=PASS[i], obj="prop " + NAMES[i], text=WORDS[i]), NS(t=PASS[i] + PLATE_ON, obj="prop " + NAMES[i], text="")]
    see = [NS(t=4.0, obj="prop vienna"), NS(t=11.5, obj="doll moscow"), NS(t=16.5, obj="free stool")]
    return NS(id=ID, title="The ladder again", k=None, t0=0.0, len=LEN, start=("black",), end=("black",), keys=_ride_keys(),
              texts=texts, plates=plates, hops=[], demo=[], hero=None, studs={}, marks={}, see=see, sounds=[])


def _has_row():
    try: return any(getattr(s, "id", None) == ID for s in importlib.import_module("story").SCENES)
    except Exception: return False


if not _has_row(): ROW = _row()



# ------------------------------------------------------------------ build
class Stage:
    """All objects of B20 that the road stage of B01 does not make."""


def _spot(i, dx=0.0, dy=0.0, z=.08):
    """A point on the plinth of doll i in the frame of the doll's yaw: (dx, dy) from PROP_AT."""
    x, y = XY[i]; a = YAW[i]; px, py = PROP_AT[0] + dx, PROP_AT[1] + dy
    return Vector((x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a), z + (R.PLAZA_H if i == 7 else 0)))


def build(k):
    global kit, S, ROAD
    kit = k; ROAD = R.road_stage(k); S = Stage(); m = kit.mats
    from kit import dice, notebook, solver, fusion
    WD = R.WD

    # One named point for each prop, with the plate over it.
    S.tags = [kit.actor("prop " + NAMES[i], _spot(i), plate_at=(0, 0, .46), lsize=.075) for i in range(8)]

    # Miami: the dice cup tips, and a die rolls out onto the plinth.
    S.cup = dice.Cup("miami cup", _spot(0, .06, .02), YAW[0], s=.8)
    S.die = dice.Die("miami die", kit.RIG); kit.hidden(S.die.e)
    # New York: the rulebook; a rule line lights and the bulbs chase.
    S.book = dice.Book("new york book", _spot(1, 0, .04), YAW[1])
    # Seoul: four toy worlds on a tiered rack (STAND-IN for the rack of citydolls); they lift one after the other.
    S.rack = kit.actor("seoul rack", _spot(2), rot=(0, 0, YAW[2]))
    for j in range(2):
        kit.box(f"seoul rack step {j}", .30, .10, .04 + .06 * j, S.rack.e, m.WOOD, (0, .05 + .10 * j, 0), .004)
    S.seoul_worlds = [WD.World(4, f"seoul world {j}", parent=S.rack.e) for j in range(4)]
    # Madrid: a fan of five ribs with a toy world on the end of each (STAND-IN until citydolls gives Madrid's fan).
    S.fan = kit.actor("madrid fan", _spot(3, 0, .02), rot=(0, 0, YAW[3]))
    S.ribs = []
    for j in range(5):
        r = kit.empty(f"madrid rib {j}", S.fan.e); kit.box(f"madrid rib {j} wood", .016, .006, .26, r, m.WOOD, (0, 0, 0), .002)
        w = WD.World(4, f"madrid world {j}", parent=r); w.put((0, -.01, .25), 0, .34); w.e.rotation_euler = (math.pi / 2, 0, 0)
        S.ribs.append(r)
    kit.ball("madrid fan pin", .014, S.fan.e, m.BRASS, (0, -.008, .01))
    # Vienna: the notebook on its music stand; a pin drops on a card.
    p = _spot(4, 0, .04); p.z = .75
    S.nb = notebook.Notebook(4, "vienna notebook", p, rot=(0, 0, YAW[4]), page=1)
    S.nb.pin(1, "9H", PASS[4] + .2)
    # Warsaw: a small piano and its arm (STAND-IN until citydolls gives the piano); the arm slides to the last key, which goes down.
    S.piano = kit.actor("warsaw piano", _spot(5), rot=(0, 0, YAW[5]))
    kit.box("warsaw piano case", .34, .14, .08, S.piano.e, m.INK, (0, .02, 0), .006)
    ivory = m.mat("warsaw ivory", m.hexc("#F6F1E6"), 0, .35, .4)
    S.keys = []
    for j in range(8):
        kk = kit.empty(f"warsaw key {j}", S.piano.e); kk.location = (-.14 + .04 * j, -.05, .082)       # 0.002 over the case top
        kit.box(f"warsaw key {j} top", .034, .07, .012, kk, ivory, (0, 0, 0), .002); S.keys.append(kk)
    S.arm = kit.empty("warsaw arm", S.piano.e)
    kit.box("warsaw arm rod", .010, .14, .010, S.arm, m.BRASS, (0, .02, 0), .002)
    kit.ball("warsaw arm tip", .012, S.arm, m.BRASS, (0, -.05, 0))
    # St. Petersburg: the double clock; a button goes down.
    S.clock = solver.Clock("st petersburg clock", _spot(6, 0, .02), (0, 0, YAW[6]), size=.55, lsize=.06)
    # Moscow: the stick on its velvet cushion; it lies down (STAND-IN for the stick of fusion_stick on the Moscow plinth).
    S.cushion = kit.actor("moscow cushion", _spot(7), rot=(0, 0, YAW[7]))
    kit.box("moscow cushion felt", .30, .08, .03, S.cushion.e, m.mat("moscow velvet", m.hexc("#7A0E1E"), 0, .85, 0), (0, 0, 0), .01)
    S.stick = kit.empty("moscow stick", S.cushion.e); S.stick.location = (-.13, 0, .032)
    kit.box("moscow stick bar", .26, .02, .012, S.stick, m.BRASS, (.13, 0, 0), .002)
    # Moscow: the two small race tracks on the plaza (M14 at 30%).
    S.tracks = []
    for j, y in enumerate((-.92, -1.20)):
        h = .60; tr = fusion.Track(("quiet", "noisy")[j], 2, (0, 0, h), fusion.WORDS); tr.e.scale = (.30,) * 3
        tr.e.location = (R.PLAZA[0], y, R.PLAZA_H + .30 * h); S.tracks.append(tr)

    # The nest: small copies of St. Petersburg, Warsaw and Vienna inside Moscow.
    S.nest = [R._city(i, "nest " + NAMES[i], 1.40 * s) for i, s in NEST]

    # The card table with four stools; three small dolls sit at it, the front stool is free.
    g = S.table = kit.actor("card table", (TABLE.x, TABLE.y, 0), port=(0, 0, R.TABLE_Z + .02))
    R.card_table(g.e)
    S.stools = []
    for j in range(4):
        a = j / 4 * math.tau; st = kit.actor("free stool" if j == 0 else f"stool {j}", (math.sin(a) * STOOL_R, TABLE.y - math.cos(a) * STOOL_R, 0))
        kit.lathe(f"stool {j} body", [(1e-4, 0), (.10, 0), (.10, .015), (.04, .04), (.03, .18), (.05, STOOL_H - .03), (.13, STOOL_H - .02), (.13, STOOL_H), (1e-4, STOOL_H)], st.e, [m.WOOD], n=32)
        S.stools.append(st)
    S.seated = [R._city(i, "seated " + NAMES[i], .55) for i in SEATED]


# ------------------------------------------------------------------ pose
def _open(d, u, t, up, back):
    """Opens a city doll by u (0 to 1): the top half goes up and back."""
    from kit import dolls
    tp, tr = dolls.opened(u, t, up, back); d.top.location = tp; d.top.rotation_euler = tr


def pose(t):
    sm, seg, outb = kit.sm, kit.seg, kit.outb
    kit.stage(t, air=4, show=False, past=False)
    cam = kit.keyed(t); az = cam[0]

    # The road: every doll on its plinth; a doll turns to the card table at the end.
    turn = sm(seg(t, *T_TURN))
    for i, d in enumerate(ROAD.dolls):
        x, y = XY[i]; p = Vector((x, y, (R.PLAZA_H if i == 7 else 0) + .08))
        R._set(d, p, _lerp(YAW[i], R.face_yaw(p, TABLE), turn))
        if ROAD.plinths[i] is not None: ROAD.plinths[i].put()
        ROAD.posts[i].put(rot=(0, 0, math.radians(az)))
    for i, a in enumerate(S.tags): a.put()

    props(t)
    nest(t)

    # The card table: the free stool slides back 0.15 from the table.
    S.table.put()
    for j, st in enumerate(S.stools):
        a = j / 4 * math.tau; r = STOOL_R + (.15 * sm(seg(t, *T_STOOL)) if j == 0 else 0)
        st.put((math.sin(a) * r, TABLE.y - math.cos(a) * r, 0))
        if j: d = S.seated[j - 1]; p = Vector((math.sin(a) * STOOL_R, TABLE.y - math.cos(a) * STOOL_R, STOOL_H)); R._set(d, p, R.face_yaw(p, TABLE))


def props(t):
    """Each prop makes one motion as the camera passes its doll."""
    sm, seg, outb, cl = kit.sm, kit.seg, kit.outb, kit.cl
    u = [seg(t, PASS[i] - .1, PASS[i] + .9) for i in range(8)]

    # Miami: tip in 0.3 s, the die rolls out in 0.6 s.
    S.cup.put(); S.cup.tip(sm(seg(u[0], 0, .3)) * (1 - sm(seg(u[0], .8, 1))))
    if u[0] > .25:
        a = S.cup.mouth(1.0); b = _spot(0, .26, -.06, .08 + .025); kit.vis(S.die.e, True)
        S.die.roll(a, b, seg(u[0], .25, .85), 2)
    # New York: rule line 2 lights, the bulbs chase.
    S.book.put(s=S_ROAD_BOOK); S.book.light(1, sm(seg(u[1], 0, .25))); S.book.chase(seg(u[1], .1, .9))
    # Seoul: the four worlds lift 0.05 one after the other and deal.
    S.rack.put()
    for j, w in enumerate(S.seoul_worlds):
        x = seg(u[2], .12 * j, .12 * j + .4); lift = .05 * math.sin(math.pi * x)
        w.put(Vector((-.075 + .15 * (j % 2), .05 + .10 * (j // 2), .04 + .06 * (j // 2) + lift)), 0, .6)
        w.deal(1.0 if u[2] <= 0 else seg(u[2], .12 * j + .1, .12 * j + .5))
    # Madrid: the fan snaps open (0.25 s, outb) and stays open.
    S.fan.put(); f = outb(seg(u[3], 0, .3))
    for j, r in enumerate(S.ribs): r.rotation_euler = (0, math.radians(-60 + 30 * j) * f, 0)
    # Vienna: the notebook pins one card.
    S.nb.pose(t); p = _spot(4, 0, .04); p.z += .75 * S_ROAD_NB; S.nb.put(p, s=S_ROAD_NB)
    # Warsaw: the arm slides from the first key to the last; the last key goes down.
    S.piano.put(); x = sm(seg(u[5], 0, .6))
    S.arm.location = (-.14 + .28 * x, -.04, .17)
    for j, kk in enumerate(S.keys): kk.location.z = .082 - (.008 * outb(seg(u[5], .6, .75)) if j == 7 else 0)
    # St. Petersburg: the left button goes down; the hand of that face starts.
    S.clock.put(s=1.0); S.clock.press(0, sm(seg(u[6], .1, .3))); S.clock.hand(1, .25 * seg(u[6], .3, 1)); S.clock.count(0)
    # Moscow: the two tracks run, then the stick lies down on the cushion.
    for j, tr in enumerate(S.tracks):
        x = seg(u[7], 0, .7); tr.run([2.3 * sm(x) * (1 - .06 * k) for k in range(2)], t, moving=(0, 1) if 0 < x < 1 else ())
    S.cushion.put(); S.stick.rotation_euler = (0, -math.radians(80) * (1 - sm(seg(u[7], .6, 1))), 0)


def nest(t):
    """9 to 14 s: Moscow opens; inside, St. Petersburg opens; inside, Warsaw opens; inside stands Vienna. They close in reverse order."""
    sm, seg = kit.sm, kit.seg
    mo = ROAD.dolls[7]; base = Vector((XY[7][0], XY[7][1], R.PLAZA_H + .08))
    ops = [sm(seg(t, T_OPEN[j], T_OPEN[j] + OPEN_DUR)) * (1 - sm(seg(t, T_CLOSE[j], T_CLOSE[j] + OPEN_DUR))) for j in range(3)] + [0.0]
    _open(mo, ops[0], t, *OPEN_UP[0])
    for j, d in enumerate(S.nest):
        R._set(d, base, YAW[7], show=ops[j] > .02)      # a doll is in sight only while the doll around it is open
        if j < 2: _open(d, ops[j + 1], t, *OPEN_UP[j + 1])
