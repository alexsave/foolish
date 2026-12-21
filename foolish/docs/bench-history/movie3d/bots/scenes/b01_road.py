"""B01 The road to Moscow (STORYBOARD_BOTS.md lines 835-868, BP-B). DRAFT: this file has not run in Blender yet.

Eight city dolls hop out of one large doll onto plinths along a road to Moscow. Each plinth has a km post: the distance to Moscow.
The camera rides the road. Then a toy table shows what strength means: the mean place over many games at one table, on a ruler.
Last, the two top dolls play the same deal from the same seat, and a rail of tiles shows which one placed better in each pair.

Two kinds of numbers are on stage, and they stay apart:
  - on the road, under each km post: the rough strength of that doll against the doll before it (facts.LADDER, BF13). Each text
    names its own kind (Elo, mean place, places against the rung below). A rung with no number shows no sign.
  - at the two toy tables: the mean place at one fixed table (BF06 to BF09) and the paired difference of the top two (BF10).

Until BP-A's kit/citydolls.py and kit/road.py are in the tree, the scene uses blocky stand-ins (marked STAND-IN).
Until WP0's story.py has the row B01, _row() gives the times, the camera keys and the words of the storyboard.
Changes against the storyboard table, for gate safety:
  - the hops have a top height of 1.6, not 1.2: at 1.2 the flight to Moscow passes through the St. Petersburg doll;
  - the dolls start at 0.45 of their size inside the large doll and grow in the air, so they never cross its shell;
  - the ride starts at 7.2 s (6.6 in the table): 0.6 s from the wide shot to the first doll was a whip;
  - two hard cuts (16.0 and 26.0 s): the camera moved 10 m in 1 s at both places in the table;
  - the dolls leave 0.45 s apart from 1.9 s, and the large doll closes 5.4 to 5.9 and sinks by 6.4: at 0.40 s two dolls in the air
    touched on screen, and Moscow left while the top half came down;
  - the top half of the large doll goes 2.4 up and 1.4 back, so the hops pass under it.
With BP-A's dolls the plinth (with the landmark and the prop) stays in its place and rises; only the doll flies (_road_doll)."""
import importlib
import math
from types import SimpleNamespace as NS

from mathutils import Matrix, Vector

ID = "B01"
LEN = 34.0
CUTS = [16.0, 26.0]

# ------------------------------------------------------------------ the fixed layout (storyboard table)
S_ROAD = 1.40 / 2.20                        # a doll on the road against its model sheet size
def doll_xy(i):
    if i == 7: return (6.30, -0.20)
    x = -6.30 + 1.80 * i; return (x, 1.00 - 0.02 * (x + 6.3) ** 2 / 4)
XY = [doll_xy(i) for i in range(8)]
YAW = [math.radians(12 if x < 0 else -12) for x, _ in XY]       # toward the stage centre
PLAZA = (6.30, -0.20); PLAZA_R, PLAZA_H = 1.20, .012
MOTHER = (0.0, 0.2); MOTHER_OUT = Vector((0, 0.2, 1.0))
TABLE = (0.0, -1.60); TABLE_R, TABLE_Z = .60, .55
STRENGTH = Vector((-4.50, -1.30, 0)); RULER = Vector((-3.55, -1.30, 0)); RULER_S = 1.5
PAIR = Vector((4.40, -1.30, 0)); RAIL = Vector((5.00, -2.30, 0)); RAIL_L = 2.40
WS = 3.0                                    # the toy world tables of this scene, against sheet M12
SEAT_R = .66                                # small dolls stand on the floor around a toy table
POST_AT = (.95, -1.10)                      # the km post on the floor beside the plinth (radius 0.80), at sheet size 2.20
PATTERN = "G.GB.GG.BG.B"                    # the 12 pairs of the rail: G Moscow better, B worse, . the same (5, 3, 4)
def SEAT0(c): return Vector((c.x, c.y - SEAT_R, 0))

MOTHER_UP, MOTHER_BACK = 2.4, 1.4           # the top half of the large doll goes high and far back: the hops pass under it
T_FAN = (0.0, 0.6); T_OPEN = (1.5, 2.2); T_CLOSE = (5.4, 5.9); T_SINK = (5.9, 6.4)
LAUNCH = [1.9 + .45 * i for i in range(8)]; FLY = .9; HOP_H = 1.6
PASS = [7.2 + 1.2 * i for i in range(8)]   # the camera is at doll i
NAMES = ["miami", "new york", "seoul", "madrid", "vienna", "warsaw", "st petersburg", "moscow"]
SWAP = [(18.0, 2, "Seoul", "BF07"), (20.2, 4, "Vienna", "BF08"), (22.4, 5, "Warsaw", "BF09")]
T_SP, T_REWIND, T_MOSCOW, T_TILES = 27.0, 28.2, 28.7, 29.0

COL = [("#FF5FA2", "#19D3C5"), ("#4FA89B", "#1F2A44"), ("#3FB6A8", "#F7A8B8"), ("#D7263D", "#17141A"),
       ("#1C1A1F", "#EFE3C2"), ("#F08A24", "#1B181C"), ("#1F4E9A", "#AEB6C2"), ("#C8102E", "#E2B33C")]


def _key(*a): return a
def _text(zone, t0, t1, s, label=None): return NS(zone=zone, t0=t0, t1=t1, text=s, label=label, roll=None, colour=None)


def _row():
    """The row of the storyboard, used only while story.py has no row B01."""
    import facts
    F = facts.F
    W0 = (0, 22, 11.5, (0, .2, .7), 30)
    texts = [_text("CENTRE", .6, 5.8, "Durak: a card game for 2 to 8 players."),
             _text("CENTRE2", 2.2, 5.8, "On foolish.cards you can play against eight bots."),
             _text("TITLE", 6.2, 15.8, "The road to Moscow"),
             _text("CAP", 6.4, 15.8, "Each bot has a city. The post gives the distance to Moscow."),
             _text("CAP", 16.2, 25.8, "Strength is the mean place over many games. Lower is better."),
             _text("NUM1", 18.0, 25.8, F["BF06"].num, "an equal player, 4 seats"),
             _text("NOTE", 18.0, 25.8, "1,000 games each, against three New York bots"),
             _text("CAP", 26.2, 33.6, "The top two play the same deals in the same seat."),
             _text("NUM2", 28.0, 33.6, F["BF10"].num, "places, Moscow against St. Petersburg, 4 seats"),
             _text("NOTE", 28.0, 33.6, "2,016 pairs of games")]
    plates = []
    for i, d in enumerate(facts.DOLLS):
        plates += [NS(t=PASS[i], obj="song " + NAMES[i], text=F[f"BF04.{d.key}"].text), NS(t=PASS[i] + 2.0, obj="song " + NAMES[i], text="")]
    see = [NS(t=3.5, obj="doll miami"), NS(t=3.5, obj="doll moscow"), NS(t=9.0, obj="post new york"), NS(t=20.5, obj="ruler"),
           NS(t=20.5, obj="strength table"), NS(t=30.0, obj="pair rail"), NS(t=30.0, obj="pair table")]
    return NS(id=ID, title="The road to Moscow", k=None, t0=0.0, len=LEN, start=("black",), end=("black",), keys=[_key(0, *W0), _key(LEN, *W0)],
              texts=texts, plates=plates, hops=[], demo=[], hero=None, studs={}, marks={}, see=see, sounds=[])


def _has_row():
    try: return any(getattr(s, "id", None) == ID for s in importlib.import_module("story").SCENES)
    except Exception: return False


if not _has_row(): ROW = _row()


def _kit_module(name):
    """BP-A's kit file, or None while it is not there."""
    try: return importlib.import_module("kit." + name)
    except ModuleNotFoundError as e:
        if e.name != "kit." + name: raise
        return None


# ------------------------------------------------------------------ the camera
def own_keys():
    """Three shots: the wide opening and the ride; the strength table; the pair table. A hard cut at 16 and 26 s."""
    W0, W1 = (0, 22, 11.5, (0, .2, .7), 30), (0, 22, 10.6, (0, .2, .7), 30)
    ride = [_key(0, *W0), _key(1.5, *W0), _key(6.0, *W1)]
    for i in range(8):
        x, y = XY[i]; ride.append(_key(PASS[i], kit.lerp(-28, 24, i / 7), 18, 6.0, (x, y, .75), 34))
    ride.append(_key(16.0, 24, 18, 6.0, (XY[7][0], XY[7][1], .75), 34))
    SK = (-4.15, -1.40, .35)
    strength = [_key(0, -22, 34, 4.4, SK, 36), _key(16.0, -22, 34, 4.4, SK, 36), _key(26.0, -18, 34, 4.2, SK, 36)]
    pair = [_key(0, 20, 24, 5.0, (4.7, -1.4, .4), 36), _key(26.0, 20, 24, 5.0, (4.7, -1.4, .4), 36), _key(LEN, 18, 25, 4.8, (4.7, -1.4, .4), 36)]
    return ride, strength, pair


def camera(t):
    return kit.keyed(t, KEYS[0] if t < CUTS[0] else KEYS[1] if t < CUTS[1] else KEYS[2])


# ------------------------------------------------------------------ the dolls
class _Stand:
    """STAND-IN for citydolls.CityDoll: the two lathe halves of the long cut in two lead colours, with a face."""
    def __init__(self, i, key, h):
        m = kit.mats; q = h / 2.4; lead, second = COL[i]
        from kit.dolls import PROF, TOPP, smooth_prof
        self.a = kit.actor(key, (0, 0, 0), port=(0, -.3 * q, 1.2 * q), centre=(0, 0, 1.1 * q)); self.e = self.a.e
        c1, c2 = m.mat(f"{key} a", m.hexc(lead), 0, .25, 1), m.mat(f"{key} b", m.hexc(second), 0, .25, 1)
        skin = m.mat(f"{key} skin", m.hexc("#F0D0B0"), 0, .4, .5)
        kit.lathe(key + " bot", [(1e-4, 0)] + [(r * q, z * q) for r, z in smooth_prof(PROF[1:])], self.e, [c2], n=48)
        self.top = kit.empty(key + " top", self.e)
        kit.lathe(key + " topm", [(r * q, z * q) for r, z in smooth_prof(TOPP)], self.top, [c1], n=48)
        f = kit.ball(key + " face", .30 * q, self.top, skin, (0, -.30 * q, 1.70 * q)); f.scale = (1, .35, 1.1)

    def set(self, loc, yaw, s=1.0, sq=1.0, show=True):
        self.e.location = loc; self.e.rotation_euler = (0, 0, yaw)
        self.e.scale = (s / math.sqrt(sq), s / math.sqrt(sq), s * sq); kit.vis(self.e, show and s > 1e-3)


def _city(i, key, h, plinth=True):
    """Doll i of BP-A at height h, or a STAND-IN. A small copy (plinth False) shows no plinth, landmark, prop or rack."""
    if CD is not None:
        d = CD.make(i, plinth=plinth); d.h = h; kit.name(key, d.e)
        if not plinth: kit.hidden(d.base)
        return d
    return _Stand(i, key, h)


def _road_doll(d, i, land, p, yaw, grow, sq, rise):
    """Doll i of the road: its plinth stands at land and rises by rise (0 to 1); the doll is at the world point p (its foot), at grow
    of its size. With BP-A's dolls the unit stays on the plinth and the doll moves inside it, so the plinth does not fly with the doll."""
    if isinstance(d, _Stand):
        d.set(p, yaw, grow, sq); return
    g = d.scale * d.h / 2.20
    d.set(land, yaw, d.h / 2.20, 1.0, True)
    off = Matrix.Rotation(-yaw, 3, "Z") @ (Vector(p) - Vector(land)) / g
    d.add(off.x, off.y, off.z - CD.PH, sq=sq)
    d.e.scale = d.e.scale * grow
    d.base.scale = (1, 1, max(rise, 2e-3)); kit.vis(d.base, rise > 1e-3)


def land_top(i):
    """The foot of road doll i on its plinth top."""
    x, y = XY[i]; z = PLAZA_H if i == 7 else 0
    return Vector((x, y, z + (CD.PH * S_ROAD if CD is not None else .08)))


def _set(d, loc, yaw, s=1.0, sq=1.0, show=True):
    """Places a city doll; s is against its size in this scene."""
    if not isinstance(d, _Stand): d.set(loc, yaw, s * d.h / 2.20, sq, show)
    else: d.set(loc, yaw, s, sq, show)


def _plinth(i):
    """STAND-IN for the plinth of sheet M9 at doll size 1.40: black lacquer, a gold rim, the city name on the front, a landmark block."""
    m = kit.mats; key = "plinth " + NAMES[i]; a = kit.actor(key, (XY[i][0], XY[i][1], PLAZA_H if i == 7 else 0)); r, h = .66, .08
    kit.lathe(key + " body", [(1e-4, 0), (r, 0), (r, h - .01), (r - .01, h), (1e-4, h)], a.e, [m.INK], n=48)
    kit.ring(key + " rim", r - .012, .006, a.e, m.GOLD, (0, 0, h - .004))
    t = kit.text(FACTS.F[f"BF01.{FACTS.KEYS[i]}"].text, .05, a.e, m.GOLD, (0, -r - .004, h / 2), depth=.004); t.rotation_euler = (math.pi / 2, 0, 0)
    lead, second = COL[i]; hh = [.50, .54, .58, .44, .40, .70, .48, .62][i]
    lm = kit.empty(key + " landmark", a.e); lm.location = (-.55 * S_ROAD, .60 * S_ROAD, h)
    kit.box(key + " lm a", .18, .10, hh, lm, m.mat(key + " lm", m.hexc(second), 0, .4, .3), (0, 0, 0), .01)
    kit.box(key + " lm b", .10, .06, .16, lm, m.mat(key + " lm2", m.hexc(lead), 0, .4, .3), (0, 0, hh), .008)
    return a


def _post(i):
    """STAND-IN for road.post(i): a white post with a red top band and a cream board with the km to Moscow. Under the board, when the
    rung has a number, a dark sign with the rough strength against the doll before (facts.LADDER, BF13); the text names its kind."""
    m = kit.mats; key = "post " + NAMES[i]; px, py = POST_AT
    a = kit.actor(key, (XY[i][0] + px * S_ROAD, XY[i][1] + py * S_ROAD, PLAZA_H if i == 7 else 0))
    white = m.mat(key + " white", m.hexc("#FFF7EC"), 0, .45, .3)
    kit.box(key + " pole", .035, .035, .70, a.e, white, (0, 0, 0), .004)
    kit.box(key + " band", .039, .039, .08, a.e, m.RED, (0, 0, .62), .004)
    b = kit.empty(key + " board", a.e); b.location = (0, 0, .78)
    kit.box(key + " plank", .44, .025, .17, b, m.CREAM, (0, 0, -.085), .006)
    t = kit.text(FACTS.F[f"BF02.{FACTS.KEYS[i]}"].text, .10, b, m.INK, (0, -.016, 0), depth=.003); t.rotation_euler = (math.pi / 2, 0, 0)
    a.rung = None; f = FACTS.F.get(f"BF13.{FACTS.KEYS[i]}")
    if f is not None and f.value is not None:
        g = a.rung = kit.hidden(kit.empty(key + " rung", a.e)); g.location = (0, -.03, .49); w = max(.44, .040 * .62 * len(f.text) + .08)
        kit.box(key + " rung plank", w, .02, .15, g, m.INK, (0, 0, -.075), .006)
        kit.box(key + " rung edge", w + .02, .016, .17, g, m.GOLD, (0, .006, -.085), .004)
        h1 = kit.text("strength against the doll before", .028, g, m.CREAM, (0, -.013, .035), depth=.002); h1.rotation_euler = (math.pi / 2, 0, 0)
        h2 = kit.text(f.text, .040, g, m.LABEL, (0, -.013, -.02), depth=.002); h2.rotation_euler = (math.pi / 2, 0, 0)
    return a


def _road():
    """STAND-IN for road.make(points): cream tiles 0.50 x 0.30 x 0.02 with gaps of 0.04 through the plinth fronts, the brick plaza at Moscow."""
    m = kit.mats; a = kit.actor("road"); cream = m.mat("road tile", m.hexc("#F3E2BD"), 0, .5, .2)
    pts = [Vector((x, y - 1.02, 0)) for x, y in XY[:7]] + [Vector((XY[7][0] - PLAZA_R + .05, XY[7][1] - .10, 0))]
    L = [0.0]
    for p, q in zip(pts, pts[1:]): L.append(L[-1] + (q - p).length)
    s = .27
    while s < L[-1] - .25:
        j = max(k for k in range(len(L) - 1) if L[k] <= s); u = (s - L[j]) / (L[j + 1] - L[j]); p = pts[j].lerp(pts[j + 1], u); d = pts[j + 1] - pts[j]
        o = kit.box("road tile", .50, .30, .02, a.e, cream, (p.x, p.y, 0), .006); o.rotation_euler = (0, 0, math.atan2(d.y, d.x)); s += .54
    brick = m.mat("plaza", m.hexc("#A32A22"), 0, .55, .2)
    kit.lathe("plaza", [(1e-4, 0), (PLAZA_R, 0), (PLAZA_R, PLAZA_H - .002), (PLAZA_R - .004, PLAZA_H), (1e-4, PLAZA_H)], a.e, [brick], (PLAZA[0], PLAZA[1], 0), n=64)
    return a


# ------------------------------------------------------------------ build
def card_table(e):
    """The card table under e: a turned leg, a wooden top, green felt and a brass rim. The felt starts 0.002 inside the wood, so no two faces share a plane."""
    m = kit.mats
    kit.lathe("ct leg", [(.18, 0), (.20, .03), (.08, .08), (.05, .30), (.09, .45), (.10, TABLE_Z - .04), (1e-4, TABLE_Z - .04)], e, [m.WOOD], n=32)
    kit.lathe("ct top", [(1e-4, TABLE_Z - .04), (TABLE_R + .03, TABLE_Z - .04), (TABLE_R + .03, TABLE_Z), (1e-4, TABLE_Z)], e, [m.WOOD], n=64)
    kit.lathe("ct felt", [(1e-4, TABLE_Z - .002), (TABLE_R, TABLE_Z - .002), (TABLE_R, TABLE_Z + .006), (1e-4, TABLE_Z + .006)], e, [m.FELT], n=64)
    kit.ring("ct rim", TABLE_R + .02, .012, e, m.BRASS, (0, 0, TABLE_Z + .002))


class Stage:
    """All objects of B01. Made once in build()."""


def road_stage(k):
    """The road, the eight dolls, their plinths and km posts: the stage that B01 and B20 share. B20 calls it on its own copy of this module."""
    global kit, S, CD, RD, WD, FACTS
    kit = k; S = Stage()
    CD, RD, WD = _kit_module("citydolls"), _kit_module("road"), _kit_module("worlds")
    import facts as FACTS
    S.road = RD.make([(x, y) for x, y in XY]) if RD is not None else _road()
    S.dolls = [_city(i, "doll " + NAMES[i], 1.40) for i in range(8)]
    S.plinths = [_plinth(i) for i in range(8)] if CD is None else [None] * 8
    S.posts = [RD.post(i) if RD is not None else _post(i) for i in range(8)]
    return S


def build(k):
    global KEYS
    road_stage(k); m = kit.mats
    KEYS = own_keys()
    S.songs = [kit.actor("song " + NAMES[i], (XY[i][0], XY[i][1], 1.80), plate_at=(0, 0, 0), lsize=.075) for i in range(8)]

    # The large doll: the two halves of the long cut at 2.40, painted as Moscow without the hat (STAND-IN until BP-A paints it).
    from kit import dolls
    S.mother = kit.actor("mother doll", (MOTHER[0], MOTHER[1], 0), centre=(0, 0, 1.2))
    red, gold = m.mat("mother red", m.hexc("#C8102E"), 0, .25, 1), m.mat("mother gold", m.hexc("#E2B33C"), .6, .3, .5)
    for me, nm in ((dolls.BOT, "mother bot"), (dolls.TOP, "mother top")):
        c = me.copy(); c.materials.append(red); c.materials.append(m.WOOD); o = kit.mesh.obj(nm, c, S.mother.e)
        if nm == "mother top": S.mother_top = o
    kit.ring("mother band", .85, .012, S.mother.e, gold, (0, 0, .5))

    # The card table: a turned leg, green felt, a fan of six cards that opens. Each card is 0.003 above the one under it.
    g = S.table = kit.actor("card table", (TABLE[0], TABLE[1], 0), port=(0, 0, TABLE_Z + .02))
    card_table(g.e)
    S.fan = [kit.mesh.obj(f"ct card {j}", kit.cards.small(c), g.e, loc=(0, -.05, TABLE_Z + .009 + .003 * j)) for j, c in enumerate(["6H", "9S", "JD", "QC", "KH", "AS"])]

    # The strength table: a toy world of 4 seats at 3 times its size, three small New York dolls, the candidates, the ruler.
    S.world = WD.World(4, "strength table"); kit.name("strength table", S.world.e)
    S.marble = kit.hidden(kit.ball("strength marble", .012, S.world.e, m.BRASS))
    S.ny = [_city(1, f"small new york {j}", .35, False) for j in range(3)]
    S.cand = {i: _city(i, f"small {NAMES[i]}", .35, False) for _, i, _, _ in SWAP}
    S.ruler = WD.Ruler(4, "ruler", "equal play"); kit.name("ruler", S.ruler.e)

    # The pair table: St. Petersburg and Moscow at one toy world, and the rail of 12 tiles.
    S.pworld = WD.World(4, "pair table"); kit.name("pair table", S.pworld.e)
    S.pmarble = kit.hidden(kit.ball("pair marble", .012, S.pworld.e, m.BRASS))
    S.sp, S.mo = _city(6, "small st petersburg", .35, False), _city(7, "small moscow", .35, False)
    _rail()


def _rail():
    """STAND-IN for fusion.Rail at 40%: a wooden strip with 12 slots and a zero line; a tile for each pair; the legend in front of it."""
    m = kit.mats; a = S.rail = kit.actor("pair rail", RAIL, centre=(0, 0, .05)); e = a.e
    kit.box("rail strip", RAIL_L, .16, .03, e, m.WOOD, (0, 0, 0), .006)
    kit.box("rail zero", RAIL_L - .06, .006, .002, e, m.INK, (0, -.075, .033), 0)
    gold, black = m.mat("tile gold", m.hexc("#E2B33C"), .7, .3, .4), m.mat("tile black", m.hexc("#141012"), 0, .3, 1)
    S.tiles = []
    for j, c in enumerate(PATTERN):
        x = -RAIL_L / 2 + .10 + j * .20
        kit.box(f"rail slot {j}", .13, .13, .003, e, m.INK, (x, 0, .033), 0)
        t = kit.empty(f"tile {j}", e); t.location = (x, 0, .039)
        if c == ".": kit.lathe(f"tile {j} disc", [(1e-4, 0), (.05, 0), (.05, .012), (1e-4, .012)], t, [m.CREAM], n=24)
        else:
            kit.box(f"tile {j} block", .11, .11, .06, t, gold if c == "G" else black, (0, 0, 0), .008)
            g = kit.text("+" if c == "G" else "-", .08, t, m.INK if c == "G" else m.CREAM, (0, -.058, .03), depth=.003); g.rotation_euler = (math.pi / 2, 0, 0)
        S.tiles.append(kit.hidden(t))
    S.legend = []
    for j, (c, word) in enumerate((("G", "better"), (".", "the same"), ("B", "worse"))):
        lg = kit.hidden(kit.empty(f"legend {word}", e)); lg.location = (-.70 + j * .70, -.32, .004); lg.rotation_euler = (math.radians(-60), 0, 0)
        kit.box(f"legend {word} board", .50, .14, .006, lg, m.INK, (0, 0, 0), .004)
        kit.box(f"legend {word} swatch", .07, .07, .012, lg, {"G": gold, "B": black, ".": m.CREAM}[c], (-.17, 0, .009), .004)
        kit.text(word, .055, lg, m.LABEL, (.04, 0, .010), rot=(0, 0, 0), depth=.002)
        S.legend.append(lg)
    S.legend_head = kit.hidden(kit.text("Moscow against St. Petersburg, each pair:", .05, e, m.LABEL, (0, -.12, .25), depth=.003))


# ------------------------------------------------------------------ pose
def hop(t, t0, frm, to, h, dur=FLY, grow=(1.0, 1.0)):
    """A hop: (place, squash, scale). Squash 0.92 before, an arc, squash 0.90 on landing (outb 0.18 s)."""
    u = kit.seg(t, t0, t0 + dur); p = Vector(frm).lerp(Vector(to), kit.sm(u))
    p.z = kit.lerp(frm[2], to[2], u) + 4 * h * u * (1 - u); sq = 1.0
    if t < t0: sq = 1 - .08 * kit.sm(kit.seg(t, t0 - .10, t0))
    elif t >= t0 + dur: sq = .90 + .10 * kit.outb(kit.seg(t, t0 + dur, t0 + dur + .18))
    return p, sq, kit.lerp(grow[0], grow[1], kit.sm(kit.seg(u, 0, .7)))


def face_yaw(p, c):
    """The yaw that turns the front (-y) of a thing at p toward the point c."""
    d = Vector(c) - Vector(p); return math.atan2(d.x, -d.y)


def gesture(i, t):
    """A short signature move as the camera passes (STAND-IN for the sheet gestures): a yaw wiggle of 10 degrees."""
    u = kit.seg(t, PASS[i] + .2, PASS[i] + .8)
    return math.radians(10) * math.sin(u * math.tau * 1.5) * (1 - u) if 0 < u < 1 else 0.0


def pose(t):
    sm, seg, outb = kit.sm, kit.seg, kit.outb
    kit.stage(t, air=0, show=False, past=False)
    cam = camera(t); kit.look(*cam); az = cam[0]

    for j, o in enumerate(S.fan):
        u = sm(seg(t, *T_FAN)); o.rotation_euler = (0, 0, math.radians(-50 + 20 * j) * u); o.location.x = .02 * (j - 2.5) * u
    S.table.put()

    from kit import dolls
    op = sm(seg(t, *T_OPEN)) * (1 - sm(seg(t, *T_CLOSE)))
    tp, tr = dolls.opened(op, t, MOTHER_UP, MOTHER_BACK); S.mother_top.location = tp; S.mother_top.rotation_euler = tr
    s = 1 - kit.smer(seg(t, *T_SINK))
    S.mother.put(s=s, show=s > 1e-3)

    for i, d in enumerate(S.dolls):
        x, y = XY[i]; land = Vector((x, y, PLAZA_H if i == 7 else 0)); top = land_top(i)
        rise = outb(seg(t, LAUNCH[i] + FLY - .3, LAUNCH[i] + FLY))
        if t < LAUNCH[i]: _set(d, top, YAW[i], show=False); continue
        p, sq, g = hop(t, LAUNCH[i], MOTHER_OUT, top, HOP_H, grow=(.45, 1.0))
        _road_doll(d, i, land, p, YAW[i] + gesture(i, t), g, sq * (1 + .006 * math.sin(t * (1.6 + .13 * i) + i)), rise)
    for i in range(8):
        rise = outb(seg(t, LAUNCH[i] + FLY - .3, LAUNCH[i] + FLY))
        if S.plinths[i] is not None: S.plinths[i].put(s=(1, 1, max(rise, 2e-3)), show=rise > 1e-3)
        po = S.posts[i]; u = sm(seg(t, PASS[i], PASS[i] + .3))
        po.put(rot=(0, 0, math.radians(az) * u), s=(1, 1, max(rise, 2e-3)), show=rise > 1e-3)
        if getattr(po, "rung", None) is not None: kit.grow(po.rung, sm(seg(t, PASS[i] + .3, PASS[i] + .7)) * (rise > 1e-3))
        S.songs[i].put(rot=(0, 0, math.radians(az)))

    strength(t); pair(t)


def strength(t):
    """16 to 26 s: the toy table of four seats; three New York dolls; Seoul, Vienna and Warsaw take the fourth seat in turn."""
    seg = kit.seg
    on = 15.0 < t < 26.6
    S.world.put(STRENGTH, 0, WS, on); S.ruler.put(RULER, 0, RULER_S, on)
    for j, d in enumerate(S.ny):
        a = S.world.seat_angle(j + 1); p = STRENGTH + Vector((math.sin(a), -math.cos(a), 0)) * SEAT_R
        _set(d, p, face_yaw(p, STRENGTH), show=on)
    seat = SEAT0(STRENGTH); off = seat + Vector((-.95, -.10, 0)); cur = None
    for n, (t0, i, name, fid) in enumerate(SWAP):
        d = S.cand[i]; t1 = SWAP[n + 1][0] if n + 1 < len(SWAP) else 1e9
        if not on or t < t0 - .1 or t > t1 + .5: _set(d, off, 0, show=False); continue
        if t < t1: p, sq, _ = hop(t, t0, off, seat, .30, .5); cur = (t0, fid)
        else: p, sq, _ = hop(t, t1, seat, off + Vector((-.4, 0, 0)), .30, .5)
        _set(d, p, face_yaw(p, STRENGTH), 1.0, sq)
    if cur and on:
        t0 = cur[0]; S.world.deal(seg(t, t0 + .5, t0 + .9)); u = seg(t, t0 + .9, t0 + 1.9)
        if u > 0: S.marble.location = S.world.marble(u, 2 if cur[1] == "BF07" else 1); kit.vis(S.marble, True)
    v, frm, name, u = FACTS.F["BF06"].value, None, "equal play", 1.0
    for t0, _, nm, fid in SWAP:
        if t >= t0 + 1.3: frm, v, name, u = v, FACTS.F[fid].value, nm, seg(t, t0 + 1.3, t0 + 1.9)
    S.ruler.set(v, u, frm, digits=3); S.ruler.label.data.body = name


def pair(t):
    """26 to 34 s: St. Petersburg plays a deal, the cards go back, Moscow plays the same deal from the same seat; 12 tiles drop."""
    seg, outb = kit.seg, kit.outb
    on = t > 25.0
    S.pworld.put(PAIR, 0, WS, on); S.rail.put(show=on)
    seat = SEAT0(PAIR); left, right = seat + Vector((-.75, -.05, 0)), seat + Vector((.72, -.05, 0))
    sp = seat if t < T_REWIND + .1 else hop(t, T_REWIND + .1, seat, left, .30, .45)[0]
    mo = right if t < T_REWIND + .2 else hop(t, T_REWIND + .2, right, seat, .30, .45)[0]
    _set(S.sp, sp, face_yaw(sp, PAIR), show=on); _set(S.mo, mo, face_yaw(mo, PAIR), show=on)
    if on: S.pworld.deal(seg(t, T_SP, T_SP + .4) - seg(t, T_REWIND, T_REWIND + .5) + seg(t, T_MOSCOW + .1, T_MOSCOW + .5))
    for t0, place in ((T_SP + .4, 2), (T_MOSCOW + .5, 1)):
        v = seg(t, t0, t0 + .8)
        if on and 0 < v and t < t0 + 1.2: S.pmarble.location = S.pworld.marble(v, place); kit.vis(S.pmarble, True)
    for j, o in enumerate(S.tiles):
        x = seg(t, T_TILES + .2 * j, T_TILES + .2 * j + .2)
        if on and x > 0: o.location.z = .039 + .30 * (1 - outb(x)); kit.vis(o, True)
    for lg in S.legend + [S.legend_head]: kit.vis(lg, on)
