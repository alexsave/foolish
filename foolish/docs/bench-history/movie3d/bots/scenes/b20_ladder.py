"""B20 The ladder again (STORYBOARD_BOTS.md lines 1970-1990, BP-B; rev 2: starts at 11:32, music cue ROAD).

The ride of B01 again, faster, in violet air. As the camera passes a doll, its prop makes one motion and a plate names the idea.
Then Moscow opens: St. Petersburg is inside, Warsaw inside that, Vienna inside that; each top doll holds the one before it.
Last, the whole road in one frame: the eight dolls turn to the card table, where one stool is free.

The road, the dolls, the plinths and the km posts come from scenes/b01_road.py (road_stage), on a copy of that module, so the two
scenes share one layout. The rung plates stay hidden here: B01 shows the one rung number.
The props are the props of kit/citydolls.py (d.swing["cup"], d.rules, d.bulbs, d.worlds, d.fan_set, d.page_seat, d.keys,
d.clock, d.stick_seat). This scene adds only what the sheets do not have: the third die of Miami, the toy worlds on five of
Madrid's ribs, the card and the pin of Vienna, the brass arm of Warsaw's piano and the two small tracks on the Moscow plaza.
They hang under the plinth (d.base), never under the doll root, so gate G9 holds.
The times come from the marks of story.py (_times); until a story.py without the row B20, _row() gives those of the storyboard. The camera keys are the scene's own in
both cases: the storyboard keys go from Moscow (4.6 m) to the wide shot (11.5 m) in 1 s; these take 1.8 s."""
import importlib
import importlib.util
import math
import os
from types import SimpleNamespace as NS

from mathutils import Matrix, Vector

ID = "B20"
LEN = 18.0

_spec = importlib.util.spec_from_file_location("b20_road_stage", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b01_road.py"))
R = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(R)
XY, NAMES, YAW, S_ROAD = R.XY, R.NAMES, R.YAW, R.S_ROAD

PASS = [.6 + 1.0 * i for i in range(8)]                  # the camera is at doll i; its prop moves in [PASS, PASS + 1.0]
PLATE_ON = .95                                           # one plate at a time: each shows until the next pass (storyboard: 1.6 s)
WORDS = ["dice", "rules", "many worlds", "many worlds", "a notebook", "the cheap card", "the exact end", "two races and a stick"]
NEST = [(6, .80), (5, .64), (4, .51)]                    # inside Moscow: St. Petersburg, Warsaw, Vienna, against the road size
OPEN_DUR = .5
T_OPEN = [9.0, 9.8, 10.6]                                # Moscow, St. Petersburg, Warsaw open, 0.5 s each, 0.3 s apart
T_POP = 11.4                                             # Vienna, inside Warsaw, hops 0.1 (the fourth wooden pop)
T_CLOSE = [13.1, 12.7, 12.3]                             # they close in reverse order (Warsaw first), all closed by 13.6
OPEN_UP = [(1.4, 2.2), (1.2, 1.9), (1.0, 1.9)]           # (up, back) of each top half, in doll units: each clears the dolls that rise
SINK = .45                                               # a doll that rises out of the one around it keeps this share of its bottom half inside
TABLE = Vector((0, -1.60, 0)); STOOL_R, STOOL_H = .90, .30
SEATED = [7, 6, 5]                                       # the three small dolls at the card table: Moscow, St. Petersburg, Warsaw
T_TURN, T_STOOL = (14.0, 15.0), (15.0, 15.8)
WIDE = (0, 26, 13.5, (0, 0, .7), 30)                     # the storyboard has 11.5 m, which cuts Moscow at the right edge
NEST_CAM = (16, 20, 5.8, (6.30, -.20, 1.15), 36)         # the top halves stay in the frame
W_SEOUL, W_RIB = .60, .25                                # the toy worlds on Seoul's tiers (citydolls size) and Madrid's ribs, against sheet M12
RIBS = (1, 3, 5, 7, 9)                                   # the five of Madrid's eleven ribs that hold a world
CUP_TIP = math.radians(80)


def _key(*a): return a
def _on_doll(i, p):
    """The rig point of the point p in the frame of road doll i (doll units, as citydolls.pol gives them), at rest on its plinth.
    The plinth centre on the floor is (XY[i], road top), as R.land gives it after build."""
    return Vector((XY[i][0], XY[i][1], 0)) + Matrix.Rotation(YAW[i], 3, "Z") @ (Vector(p) * S_ROAD)
def _lerp(a, b, u): return a + (b - a) * u
def _text(zone, t0, t1, s, label=None): return NS(zone=zone, t0=t0, t1=t1, text=s, label=label, roll=None, colour=None)


def prop_at(i):
    """The rig point of the prop of road doll i on its plinth top."""
    r, a, _ = R.CD.PROP[i]
    return _on_doll(i, R.CD.pol(r, math.radians(a), R.CD.PH))


def own_keys():
    """The ride looks at each prop from the front right, close enough to read its motion and its plate; Moscow's shot also holds
    the two small tracks on the plaza."""
    keys = []
    for i in range(8):
        p = prop_at(i) + Vector((0, 0, .15))
        if i == 7: p = p.lerp(Vector((XY[7][0], -1.05, .20)), .5)
        az, el = (4, 34) if i == 6 else (_lerp(8, 24, i / 7), 28)          # St. Petersburg: from above, clear of the Moscow doll
        keys.append(_key(PASS[i] + .35, az, el, 2.3 if i < 7 else 3.0, tuple(p), 34))
    return [_key(0, *keys[0][1:])] + keys + [_key(9.4, *NEST_CAM), _key(13.4, *NEST_CAM), _key(15.2, *WIDE), _key(LEN, *WIDE)]


def _row():
    """The row of the storyboard, used only while story.py has no row B20."""
    texts = [_text("CAP", 9.2, 13.6, "Each of the top four holds the one before it and adds one idea."),
             _text("CENTRE", 14.4, 17.6, "foolish.cards"),
             _text("CENTRE2", 15.4, 17.6, "One seat is free.")]
    plates = []
    for i in range(8):
        plates += [NS(t=PASS[i], obj="prop " + NAMES[i], text=WORDS[i]), NS(t=PASS[i] + PLATE_ON, obj="prop " + NAMES[i], text="")]
    see = [NS(t=4.0, obj="prop " + NAMES[4]), NS(t=11.5, obj="fusion"), NS(t=16.5, obj="free_stool")]
    # The keys need the dolls of kit/citydolls.py: build() puts own_keys() here.
    return NS(id=ID, title="The ladder again", k=None, t0=692.0, len=LEN, start=("black",), end=("black",), keys=[_key(0, *WIDE), _key(LEN, *WIDE)],
              texts=texts, plates=plates, hops=[], demo=[], hero=None, studs={}, marks={}, see=see, sounds=[])


def _has_row():
    try: return any(getattr(s, "id", None) == ID for s in importlib.import_module("story").SCENES)
    except Exception: return False


if not _has_row(): ROW = _row()


# ------------------------------------------------------------------ build
class Stage:
    """All objects of B20 that the road stage of B01 does not make."""


def _times(s):
    """The times of the beats, from the marks of story.py (the row of _row() has none: then the module values stay)."""
    global PASS, T_OPEN, T_CLOSE, T_TURN, T_STOOL, T_POP
    M = s.marks
    if not M: return
    PASS = [M["ride_first"] + M["ride_gap"] * i for i in range(8)]
    T_OPEN = [M["opens"] + M["open_gap"] * j for j in range(3)]; T_POP = M["opens"] + 3 * M["open_gap"]
    T_CLOSE = [M["closed"] - OPEN_DUR - .4 * j for j in range(3)]          # Moscow closes last, done at the mark closed
    T_TURN = (M["turn"], M["turn"] + 1.0); T_STOOL = (M["stool"], M["stool"] + .8)


def build(k):
    global kit, S, ROAD, CD, KEYS
    kit = k; _times(k.s); ROAD = R.road_stage(k); S = Stage(); m = kit.mats; CD = R.CD; WD = R.WD
    KEYS = own_keys()
    if "ROW" in globals(): ROW.keys = KEYS
    from kit import dice, fusion
    D = ROAD.dolls

    # One named point for each prop, with the plate over it.
    S.tags = []
    for i in range(8):
        S.tags.append(kit.actor("prop " + NAMES[i], prop_at(i), plate_at=(0, 0, .42), lsize=.07))

    # Miami: a third die in the cup; it rolls out when the cup tips.
    S.die = dice.Die("miami die", D[0].prop); kit.hidden(S.die.e)
    # Madrid: a toy world on five of the eleven ribs, its top to the front.
    S.rib_worlds = [WD.World(4, f"madrid world {j}", parent=D[3].ribs[j]) for j in RIBS]
    # Vienna: a small card on the music desk, and a brass pin that drops onto it.
    S.vcard = kit.mesh.obj("vienna card", kit.cards.small("9H"), D[4].page_seat, loc=(0, -.004, 0))
    S.vcard.rotation_euler = (math.pi / 2, 0, 0); S.vcard.scale = (.8, .8, .8)
    S.pin = kit.empty("vienna pin", D[4].page_seat)
    kit.ball("vienna pin head", .016, S.pin, m.BRASS, (0, -.022, 0))
    CD.rod("vienna pin needle", (0, -.022, 0), (0, .001, 0), .003, S.pin, m.BRASS, 8)
    kit.hidden(S.pin)
    # Warsaw: a brass rail in front of the keys on two posts, and an arm that slides on it to the last key.
    P = D[5].prop; rz, ry = .31, -.19
    for x in (-.27, .27): CD.cyl("warsaw rail post", .008, rz, P, m.BRASS, (x, ry, 0), 10)
    CD.rod("warsaw rail", (-.27, ry, rz), (.27, ry, rz), .007, P, m.BRASS, 10)
    S.arm = kit.empty("warsaw arm", P)
    kit.box("warsaw arm carriage", .03, .03, .03, S.arm, m.BRASS, (0, ry, rz - .015), .004)
    CD.rod("warsaw arm finger", (0, ry, rz), (0, -.09, .255), .005, S.arm, m.BRASS, 8)
    # Moscow: the two small race tracks on the plaza (M14 at 30%).
    S.tracks = []
    for j, y in enumerate((-.92, -1.20)):
        h = .60; tr = fusion.Track(("quiet", "noisy")[j], 2, (0, 0, h), fusion.WORDS); tr.e.scale = (.30,) * 3
        tr.e.location = (XY[7][0], y, R.S.road.top(7) + .30 * h); S.tracks.append(tr)

    # The nest: small copies of St. Petersburg, Warsaw and Vienna inside Moscow.
    S.nest = [R._city(i, "small " + NAMES[i], 1.40 * s, False) for i, s in NEST]

    # The card table with four stools; three small dolls sit at it, the front stool is free.
    g = S.table = kit.actor("card_table", (TABLE.x, TABLE.y, 0), port=(0, 0, R.TABLE_Z + .02))
    R.card_table(g.e)
    S.stools = []
    for j in range(4):
        a = j / 4 * math.tau; st = kit.actor("free_stool" if j == 0 else f"stool {j}", (math.sin(a) * STOOL_R, TABLE.y - math.cos(a) * STOOL_R, 0))
        kit.lathe(f"stool {j} body", [(1e-4, 0), (.10, 0), (.10, .015), (.04, .04), (.03, .18), (.05, STOOL_H - .03), (.13, STOOL_H - .02), (.13, STOOL_H), (1e-4, STOOL_H)], st.e, [m.WOOD], n=32)
        S.stools.append(st)
    S.seated = [R._city(i, "seated " + NAMES[i], .55, False) for i in SEATED]


# ------------------------------------------------------------------ pose
def camera(t):
    return kit.keyed(t, KEYS)


def pose(t):
    sm, seg = kit.sm, kit.seg
    kit.stage(t, air=4, show=False, past=False)
    cam = camera(t); kit.look(*cam)

    # The road: every doll on its plinth; a doll turns to the card table at the end.
    turn = sm(seg(t, *T_TURN))
    for i, d in enumerate(ROAD.dolls):
        p = R.land(i)
        R._set(d, p, _lerp(YAW[i], R.face_yaw(p, TABLE), turn))
        d.idle(t, 1.0 if i < 7 else 1 - kit.sm(seg(t, 8.4, 8.9)) + kit.sm(seg(t, 13.9, 14.4)))     # Moscow stands still while it is open
        R.post_pose(i, cam, 1.0, 1.0, rung=False)
    for i, a in enumerate(S.tags): a.put()

    props(t)
    nest(t)

    # The card table: the free stool slides back 0.15 from the table.
    S.table.put()
    for j, st in enumerate(S.stools):
        a = j / 4 * math.tau; r = STOOL_R + (.15 * sm(seg(t, *T_STOOL)) if j == 0 else 0)
        st.put((math.sin(a) * r, TABLE.y - math.cos(a) * r, 0))
        if j: d = S.seated[j - 1]; p = Vector((math.sin(a) * STOOL_R, TABLE.y - math.cos(a) * STOOL_R, STOOL_H + .002)); R._set(d, p, R.face_yaw(p, TABLE))


def props(t):
    """Each prop makes one motion as the camera passes its doll; after it, the prop keeps its new state."""
    sm, seg, outb = kit.sm, kit.seg, kit.outb
    D = ROAD.dolls
    u = [seg(t, PASS[i] - .1, PASS[i] + .9) for i in range(8)]

    # Miami: the cup tips over its front edge (0.3 s), the die rolls out (0.6 s), the cup stands up again.
    tip = CUP_TIP * sm(seg(u[0], 0, .3)) * (1 - sm(seg(u[0], .8, 1)))
    cup = D[0].swing["cup"]; piv = Vector((.075, 0, .005)); rot = Matrix.Rotation(tip, 3, "Y")
    cup.rotation_euler = (0, tip, 0); cup.location = piv - rot @ piv
    if u[0] > .25:
        full = Matrix.Rotation(CUP_TIP, 3, "Y"); a = piv + full @ (Vector((0, 0, .07)) - piv)
        b = Vector((.30, -.04, .025 + CD.LIFT)); kit.vis(S.die.e, True)
        S.die.roll(a, b, seg(u[0], .25, .85), 2)
    else: kit.vis(S.die.e, False)
    # New York: rule line 2 lights; the bulbs of the frame chase once.
    D[1].rules[1].default_value = 4.0 * sm(seg(u[1], 0, .25))
    n = len(D[1].bulbs); c = seg(u[1], .1, .9) * n
    for j, b in enumerate(D[1].bulbs): b.default_value = .6 + (3.0 * max(0.0, 1 - abs(c - j) / 2) if 0 < c < n else 0)
    # Seoul: the four worlds lift 0.05 one after the other and deal.
    for j, w in enumerate(D[2].worlds):
        x = seg(u[2], .12 * j, .12 * j + .4); w.put(Vector((0, 0, .05 * math.sin(math.pi * x))), 0, W_SEOUL)
        w.deal(1.0 if u[2] <= 0 else seg(u[2], .12 * j + .1, .12 * j + .5))
    # Madrid: the fan snaps open (0.3 s, outb); the worlds on its ribs grow as the ribs part.
    f = outb(seg(u[3], 0, .3)); D[3].fan_set(f); g = sm(seg(f, .4, 1))
    for w in S.rib_worlds:
        w.put(Vector((0, -.003, .33)), 0, max(W_RIB * g, 1e-3), g > 1e-3); w.e.rotation_euler = (math.pi / 2, 0, 0)
    # Vienna: the pin drops 0.15 onto the card (0.3 s, outb) and stays.
    x = seg(u[4], .1, .4); S.pin.location = (.02, 0, .03 + .15 * (1 - outb(x))); kit.vis(S.pin, x > 0)
    # Warsaw: the arm slides from the first key to the last; the last key goes down and comes back.
    x = sm(seg(u[5], 0, .6)); dn = .010 * math.sin(math.pi * seg(u[5], .6, .9))
    S.arm.location = (-.18 + .36 * x, 0, -dn)
    for j, kk in enumerate(D[5].keys): kk.location.z = .22 - (dn if j == 4 else 0)
    # St. Petersburg: the left button goes down; the hand of the right face starts.
    ck = D[6].clock; ck.press(0, sm(seg(u[6], .1, .3))); ck.hand(1, .25 * seg(u[6], .3, 1))
    # Moscow: the two tracks run, then the stick lies down on the cushion (it stands at 80 degrees on its left end before).
    for j, tr in enumerate(S.tracks):
        x = seg(u[7], 0, .7); tr.run([2.3 * sm(x) * (1 - .06 * k) for k in range(2)], t, moving=(0, 1) if 0 < x < 1 else ())
    a = math.radians(80) * (1 - sm(seg(u[7], .6, 1))); seat = D[7].stick_seat; p = Vector((-.23, 0, 0))
    seat.rotation_euler = (0, -a, 0); seat.location = Vector((0, 0, .03 + CD.LIFT)) + p - Matrix.Rotation(-a, 3, "Y") @ p


def nest(t):
    """9 to 14 s: Moscow opens and St. Petersburg rises out of it; St. Petersburg opens and Warsaw rises; Warsaw opens and Vienna
    rises. Each inner doll keeps the lower SINK of its bottom half inside the one around it, so the four read as one nest.
    They close in reverse order: a doll sinks back (while the share of the doll around it goes from 1 to 0.4) before that top comes down."""
    sm, seg = kit.sm, kit.seg
    mo = ROAD.dolls[7]; foot = R.land_top(7); yaw = YAW[7]
    ops = [sm(seg(t, T_OPEN[j], T_OPEN[j] + OPEN_DUR)) * (1 - sm(seg(t, T_CLOSE[j], T_CLOSE[j] + OPEN_DUR))) for j in range(3)]
    mo.open_u(ops[0], t, *OPEN_UP[0])
    seam = R.CD.SEAM / 2.20; h = 1.40
    for j, d in enumerate(S.nest):
        hi = 1.40 * NEST[j][1]; rise = sm(seg(ops[j], .4, 1))
        foot = foot + Vector((0, 0, rise * (seam * h - SINK * seam * hi)))
        hop = .10 * math.sin(math.pi * seg(t, T_POP, T_POP + .3)) if j == 2 else 0.0      # Vienna's hop: the fourth wooden pop
        R._set(d, foot + Vector((0, 0, hop)), yaw, show=ops[j] > .02)      # a doll is in sight only while the doll around it is open
        if j < 2: d.open_u(ops[j + 1], t, *OPEN_UP[j + 1])
        h = hi
