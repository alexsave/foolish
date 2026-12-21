"""B03 Many worlds (STORYBOARD_BOTS.md lines 907-943, BP-C).

Seoul cannot see the other hands. It deals possible worlds onto toy tables and plays each one out: a marble runs the groove and drops
into the cup of the place, and a small flag with that place ("1st", "2nd") rises from the middle of the table. Each candidate move has its
own set of worlds on its own rack, and the card of the move stands on a post in front of the rack. A small horse race adds up the places.
At six and eight seats each move gets only 4 or 5 worlds, so two runs of the same decision pick different moves, and the mean place falls
under equal play. Madrid used another play-out rule and stalled the same way.

Until BP-A's kit/citydolls.py is in the tree, the dolls and Madrid's fan are blocky stand-ins (marked STAND-IN).
Until WP0's story.py has the row B03, ROW below gives the times, the camera keys and the words from the storyboard and WP0a."""
import importlib
import math
from types import SimpleNamespace as NS

import bpy
from mathutils import Vector

ID = "B03"
LEN = 30.0


def _key(*a): return a
def _text(zone, t0, t1, s, label=None): return NS(zone=zone, t0=t0, t1=t1, text=s, label=label, roll=None, colour=None)


# Camera keys (az, el, dist, target, lens). WP0: copy these into the row B03.
CAM_A = (0, 24, 6.4, (-1.7, -0.2, 0.8), 34)          # Seoul, the game table and the deal cup
CAM_B = (-8, 38, 2.2, (-2.02, 0.26, 0.30), 38)      # one world close: the open hands, the marble, the flag
CAM_C = (0, 42, 4.8, (0, 0.05, 0.30), 32)            # both racks, the posts and the track
CAM_D = (0, 36, 5.6, (0.3, -0.25, 0.60), 30)          # wide: the game table, the racks, the track and the ruler
CAM_E = (14, 24, 5.4, (2.6, 0.2, 0.85), 34)          # Madrid comes in: its fan, the ruler with both beads


KEYS = [(0, *CAM_A), (3.5, *CAM_A), (4.5, *CAM_B), (7.0, *CAM_B), (8.2, *CAM_C), (12.2, *CAM_C), (13.4, *CAM_D), (24.0, *CAM_D),
        (25.0, *CAM_E), (LEN, *CAM_E)]


def _row():
    """The row of the storyboard, used only while story.py has no row B03."""
    import facts
    F = facts.F
    keys = [_key(*k) for k in KEYS]
    texts = [_text("TAG", 0, 24, "Seoul"), _text("DATE", 0, 24, F["BF22"].value), _text("TITLE", 0, 7, "Many worlds"),
             _text("CAP", .6, 3.5, "Seoul cannot see the other hands."),
             _text("CAP", 3.6, 7.0, "It deals one possible world and plays it to the end."),
             _text("CAP", 7.2, 14.0, "For each move it plays many worlds and takes the best mean place."),
             _text("NUM1", 9.5, 14.0, f"{F['BF23'].value:.3f}", f"mean place at 2 seats (equal play: {F['BF23.equal'].value:.3f})"),
             _text("CAP", 14.2, 16.9, f"With six seats, {F['BF27'].value} cards are unseen."),
             _text("CAP", 17.0, 19.8, f"Each move got {F['BF26.lo'].value} or {F['BF26.hi'].value} worlds of its own."),
             _text("CAP", 19.8, 24.0, "With so few worlds, luck picked the move."),
             _text("NUM1", 19.6, 24.0, f"{F['BF24'].value:.3f}", f"at 6 seats (equal play: {F['BF24.equal'].value:.3f})"),
             _text("NUM2", 21.4, 24.0, f"{F['BF25'].value:.3f}", f"at 8 seats (equal play: {F['BF25.equal'].value:.3f})"),
             _text("TAG", 24, LEN, "Madrid"),
             _text("CAP", 24.2, LEN, "Madrid plays the worlds out with another rule. It stalled the same way.")]
    return NS(id=ID, title="Many worlds", k=None, t0=0.0, len=LEN, start=("black",), end=("black",), keys=keys, texts=texts, plates=[], hops=[], demo=[],
              hero=None, studs={}, marks={}, see=[NS(t=5.5, obj="world A0"), NS(t=12.0, obj="world B0"), NS(t=22.0, obj="ruler")], sounds=[])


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


# ------------------------------------------------------------------ the fixed layout
SEOUL, MADRID = (-3.65, 1.50), (3.75, 1.60)          # the plinths (radius 1.25) stay clear of the racks
TABLE = Vector((0, -1.55, 0)); TABLE_R, TABLE_Z = .55, .55
CUP = (-1.75, -0.75, 0)
HEAP = Vector((-2.62, 0.00, 0))           # left, above the caption band of the first keys
RULER = (2.35, -1.45, 0)
RULER_S = .65                               # the ruler at 65 %: at 8 places it stays under Madrid's face
TRACK_S = .55
TRACK = Vector((0, -0.80, .32))           # low and forward, so that it hides no world of the racks
W_S = 1.3                                   # the toy worlds at 140 %: they must read against the dolls
COL, ROWY, STEP = .54, .56, .12             # rack grid: column gap, row gap, the height of the back step
RACK_X, RACK_Y = (-1.20, 1.20), 0.22        # the middle of each rack, the y of its front row
POST_Y, POST_H = -0.32, .42                 # the post in front of each rack that holds the card of the move
RACK_WOOD = "#6B4226"
LANE_HEX = ("#1F4E9A", "#F08A24")           # set A and horse 1 blue, set B and horse 2 orange (fusion.LANE_HEX 0 and 1)
MARBLE_LANE = (3, 4)                        # worlds.LANES 3 (blue) and 4 (orange)
OUR_HAND = ["9H", "QS", "7D", "TC", "KH", "8S"]
CANDS = ["9H", "QS"]                        # the move of set A: the 9 of hearts; of set B: the queen of spades
MOVE_NAME = ("the 9 of hearts", "the queen of spades")
ORD = {1: "1st", 2: "2nd", 3: "3rd", 4: "4th", 5: "5th", 6: "6th"}

# Times of the beats.
T_TURN = 3.6                    # Seoul's two quarter turns
T_DEAL0, T_RUN0 = 3.8, 4.2      # the first world: deal, then one play-out of 1.0 s (row marks first_deal, first_marble)
T_WAVE_A, T_WAVE_B = 7.2, 10.0  # the other seven of set A, then all eight of set B; 0.15 s apart (marks set_a, set_b)
WAVE_GAP, DEAL, RUN = .15, .4, 1.0
T_PICK = 12.6                   # post 1 lifts its card and the card flies to the game table in two beats
T_SIX, T_EIGHT = 14.0, 19.0     # the game table grows
T_SHRINK = 16.0                 # the back row of each rack sinks (mark sets_shrink)
T_RUN1, T_RESET, T_RUN2 = 19.4, 21.2, 21.6     # marks run1, run2; the horses go back 0.4 s before run 2
T_MADRID = 24.0


def _seats(n): return [(i / n) * math.tau for i in range(n)]       # angle 0 is the seat toward the camera (-y)


class Stage:
    """All objects of B03. Made once in build()."""


def _places(r, n_worlds, seats, wins):
    """Places 1..seats for n worlds from the named generator r, with exactly `wins` first places among them."""
    while True:
        p = [r.choice(range(1, seats + 1)) for _ in range(n_worlds)]
        if sum(x == 1 for x in p) == wins: return p


def _share(places, seats): return sum((seats - p) / (seats - 1) for p in places)


def _spot(key, i):
    """The foot of world i of set key on its rack: row 0 in front, row 1 on the back step."""
    row, col = divmod(i, 4); cx = RACK_X["AB".index(key)]
    return Vector((cx + (col - 1.5) * COL, RACK_Y + row * ROWY, .05 + .002 + row * STEP))


def build(k):
    global kit, S
    kit = k; S = Stage(); m = kit.mats
    from kit import dice, fusion, worlds
    S.cd, S.W = _kit_module("citydolls"), worlds
    rA, rB = kit.rng("B03.setA"), kit.rng("B03.setB")

    # ---- the outcomes, drawn once. Phase 1: 2 seats, 8 worlds a move. Phase 2: 6 seats, 4 worlds a move, two runs.
    S.p1 = {"A": [1] + _places(rA, 7, 2, 6), "B": _places(rB, 8, 2, 3)}               # A: 7 of 8 first; B: 3 of 8
    def run(a_better):
        while True:
            a, b = [rA.choice(range(1, 7)) for _ in range(4)], [rB.choice(range(1, 7)) for _ in range(4)]
            d = _share(a, 6) - _share(b, 6)
            if (d > .6 if a_better else d < -.6): return {"A": a, "B": b}
    S.runs = [run(False), run(True)]                                                  # run 1: horse 2 ahead; run 2: horse 1 ahead
    deck = [r + s for r in "6789TJQKA" for s in "SHDC"]
    unseen = [c for c in deck if c not in OUR_HAND]
    def hands(r, seats, per):
        x = unseen[:]; r.shuffle(x)
        return [OUR_HAND[:per]] + [x[i * per:(i + 1) * per] for i in range(seats - 1)]

    # ---- the dolls
    S.seoul = _doll(2, SEOUL, 18, "#3FB6A8", "#F7A8B8")
    S.madrid = _doll(3, MADRID, -22, "#D7263D", "#17141A")
    S.madrid_dim = [kit.mats.dial(x, "Base Color") for x in S.madrid.mats]
    S.madrid_col = [tuple(d.default_value) for d in S.madrid_dim]

    # ---- the game table: felt on a turned leg, with seat marks and fans of cards. Our seat (front) shows faces, the others backs.
    g = S.table = kit.actor("game table", TABLE, port=(0, 0, TABLE_Z + .02))
    kit.lathe("gt leg", [(.16, 0), (.18, .03), (.07, .08), (.05, .30), (.09, .45), (.10, TABLE_Z - .04), (1e-4, TABLE_Z - .04)], g.e, [m.WOOD], n=32)
    kit.lathe("gt top", [(1e-4, TABLE_Z - .04), (TABLE_R + .03, TABLE_Z - .04), (TABLE_R + .03, TABLE_Z), (1e-4, TABLE_Z)], g.e, [m.WOOD], n=64)
    kit.lathe("gt felt", [(1e-4, TABLE_Z + .003), (TABLE_R, TABLE_Z + .003), (TABLE_R, TABLE_Z + .006), (1e-4, TABLE_Z + .006)], g.e, [m.FELT], n=64)
    kit.ring("gt rim", TABLE_R + .02, .012, g.e, m.BRASS, (0, 0, TABLE_Z + .004))
    S.felt_z = TABLE_Z + .006
    S.marks, S.fans = [], []
    for i in range(8):
        S.marks.append(kit.ball(f"gt mark{i}", .022, g.e, m.GOLD if i == 0 else m.CREAM))
        fan = kit.empty(f"gt fan{i}", g.e); cs = []
        for j in range(4):
            o = kit.mesh.obj(f"gt c{i}{j}", kit.cards.small(OUR_HAND[j] if i == 0 else None), fan); o.scale = (.5, .5, .5); cs.append(o)
        S.fans.append((fan, cs))
    S.attack = kit.mesh.obj("gt attack", kit.cards.small("8H"), g.e); S.attack.scale = (.6, .6, .6)
    S.attack.location = (-.06, .05, S.felt_z + .004); S.attack.rotation_euler = (0, 0, .12)
    S.played = kit.mesh.obj("gt played", kit.cards.small(CANDS[0]), g.e)

    # ---- the deal cup (sheet M1 at 1.5) and the unseen heap (card backs up)
    S.cup = dice.Cup("deal cup", CUP, -0.6, 1.5)
    S.heap = kit.swarm("unseen", 40)
    S.heap_spots = []
    for i in range(40):
        a = i * 2.39996; r = .05 + .018 * math.sqrt(i)
        S.heap_spots.append((HEAP.x + r * math.cos(a), HEAP.y + r * math.sin(a) * .7, .004 + .003 * i))

    # ---- two racks, one for each move. Front row: worlds 0-3; back step: worlds 4-7. Phase 2 uses the front row only.
    S.flag_m = (m.mat("flag cream", m.hexc("#F3E2BD"), 0, .5, .3), m.mat("flag gold", m.hexc("#F2C14E"), 0, .35, .5))       # a place, the 1st place
    rack_m = m.mat("rack wood", m.hexc(RACK_WOOD), 0, .55, .3)
    S.w2, S.w6, S.racks, S.flags, S.posts = {}, {}, {}, {}, []
    W = 4 * COL + .12
    for s_, key in enumerate("AB"):
        cx = RACK_X[s_]; r_ = rA if key == "A" else rB
        rk = kit.actor(f"rack {key}", (cx, 0, 0)); S.racks[key] = rk
        kit.box(f"rack {key} base", W, ROWY * 2 + .10, .05, rk.e, rack_m, (0, RACK_Y + ROWY / 2, 0), .012)
        kit.box(f"rack {key} step", W, ROWY + .04, STEP, rk.e, rack_m, (0, RACK_Y + ROWY + .04, .05 + .001), .012)
        kit.box(f"rack {key} edge", W, .03, .045, rk.e, m.mat(f"rack {key} edge", m.hexc(LANE_HEX[s_]), 0, .35, .5), (0, RACK_Y - ROWY / 2 - .05 - .016, .0), .008)       # in front of the base, not under it
        S.w2[key] = [worlds.World(2, f"world {key}{i}", hands(r_, 2, 6), rk.e) for i in range(8)]       # children of the rack: set_a is the rack with its worlds
        S.w6[key] = [[worlds.World(6, f"world {key}{i} run{r}", hands(r_, 6, 4), rk.e) for i in range(4)] for r in range(2)]
        # A flag of the place over each world: phase 1 for the 8 worlds, phase 2 for the 4 worlds of each run.
        S.flags[key] = {"p1": [_flag(f"flag {key}{i}", S.p1[key][i]) for i in range(8)],
                        "r": [[_flag(f"flag {key}{i} run{r}", S.runs[r][key][i]) for i in range(4)] for r in range(2)]}
        # The post in front of the rack: a turned column and a stand that holds the card of the move.
        post = kit.actor(f"post {key}", (cx, POST_Y, 0))
        kit.lathe(f"post {key} col", [(.09, 0), (.09, .02), (.035, .05), (.03, POST_H - .03), (.07, POST_H - .01), (.07, POST_H), (1e-4, POST_H)], post.e, [rack_m], n=24)
        st = kit.name(f"stand {s_ + 1}", worlds.Stand(s_ + 1, [CANDS[s_]]))
        for o in list(st.body.children):                       # the number disc and its digit go: the card of the move names the stand
            if o.name.startswith("t_") or o.name.endswith(" disc"): bpy.data.objects.remove(o, do_unlink=True)
        S.posts.append((post, st))
    S.marbles = worlds.Marbles("b03 marbles", 40, .02)
    kit.name("set_a", S.racks["A"]); kit.name("set_b", S.racks["B"])

    S.w1 = kit.actor("world 1", _spot("A", 0), plate_at=(.10, -.42, .02), lsize=.10)       # the plates "a world", "a play-out" of the row

    # ---- the mini track (fusion.Track at 55 %)
    S.track = fusion.Track("quiet", 2, (0, 0, TRACK.z / TRACK_S), {"better": "better"}); S.track_len = fusion.LENGTH

    # ---- the place rulers: 2, 6 and 8 places; one shows at a time
    S.rulers = {n: worlds.Ruler(n, f"ruler {n}", "Seoul") for n in (2, 6, 8)}
    kit.name("ruler", S.rulers[8]); kit.name("slider", S.rulers[8].bead)                  # MUST_SEE at 22.0: the ruler of 8 places
    S.unseen = kit.actor("unseen", HEAP, plate_at=(0, -.30, 0), lsize=.12)                # the plate "about 40 cards unseen"
    S.run_sign = kit.actor("run_sign", TRACK, plate_at=(0, 0, .40), lsize=.12)            # the plates "run 1", "run 2"
    S.madrid_bead = kit.hidden(kit.ball("madrid bead", .035, S.rulers[8].e, m.mat("madrid bead", m.hexc("#D7263D"), 0, .3, 1), (.075, .07, 0)))

    # ---- Madrid's fan with four toy tables on its ribs, and four firecrackers
    S.fan = _Fan("madrid fan", (MADRID[0] - .95, MADRID[1] - .55, 0)) if S.cd is None else None
    if S.cd is not None:
        S.seoul.city.rack.hand(OUR_HAND)
        for j, k_ in enumerate((2, 4, 6, 8)):                  # four toy tables on the ribs of Madrid's fan (sheet M4): felt discs facing out
            rib = S.madrid.city.ribs[min(k_, len(S.madrid.city.ribs) - 1)]
            d = kit.empty(f"madrid fan world {j}", rib); d.location = (0, -.020 - .012 * j - (k_ - 5) * .0045, .31)      # 0.012 apart in depth after the rib offset: the closed fan stacks the ribs
            kit.lathe(f"madrid fan world {j} felt", [(1e-4, 0), (.05, 0), (.05, .008), (1e-4, .008)], d, [m.FELT], n=24).rotation_euler = (math.pi / 2, 0, 0)
            kit.ring(f"madrid fan world {j} rim", .05, .003, d, m.BRASS, (0, -.004, 0), (math.pi / 2, 0, 0))

    kit.name("firecracker", S.madrid.city.crackers[0].parent if S.cd is not None else S.fan.crackers[0][0])          # the whole string of crackers

    # ---- signs on the stage
    S.signs = {"its place": kit.label("its place", .09)}
    S.signs["for A"] = kit.label("worlds for " + MOVE_NAME[0], .13)
    S.signs["for B"] = kit.label("worlds for " + MOVE_NAME[1], .13)

    # WORKAROUND (gates.triangles should skip them): the templates of the point objects (the marble balls of worlds.Marbles, the cards "ci"
    # of cards.Swarm) live in collections outside the scene. G10 reads every object of the file and sees them as stacked at the origin.
    from kit import state
    inside = set(bpy.context.scene.objects.keys())
    for o in bpy.data.objects:
        if o.name not in inside: state.GHOSTLY.add(o.name)


def _flag(key, place):
    """The flag of a place: a brass pin from the middle of a world table and a plate with "1st" .. "6th". 1st has a gold plate."""
    m = kit.mats; e = kit.hidden(kit.empty(key))
    pin = kit.empty(key + " pin", e)
    S.W.cylinder(key + " rod", .005, .197, pin, m.BRASS, (0, 0, 0), 8)
    plate = kit.empty(key + " plate", e); plate.location = (0, 0, .20)
    kit.box(key + " board", .40, .014, .20, plate, S.flag_m[place == 1], (0, 0, 0), .006)
    kit.text(ORD[place], .15, plate, m.INK, (0, -.012, .10), depth=.002)          # 1.8 times the first size: the place reads in the wide shot
    return NS(e=e, pin=pin, plate=plate)


def _flag_pose(f, foot, t0, t):
    """The flag rises out of the middle of the table at foot in 0.3 s (outb). Its pin stands on the felt, 0.002 over it."""
    u = kit.seg(t, t0, t0 + .3)
    if u <= 0: kit.vis(f.e, False); return
    k = max(.15, kit.outb(u))
    f.e.location = foot + Vector((0, 0, S.W.World.HT * W_S + .002)); f.pin.scale = (1, 1, k); kit.vis(f.e, True)
    f.plate.location = (0, 0, .20 * k); f.plate.scale = (k, k, k)              # the plate grows whole, so its words never cut into it


# ================================================================== STAND-IN props (until BP-A's citydolls lands)
class _Doll:
    pass


def _doll(i, xy, yaw, lead, second):
    """The city doll i from BP-A's kit, or a STAND-IN: the two lathe halves of the long cut at height 2.2 in two lead colours."""
    d = _Doll(); m = kit.mats; d.xy, d.yaw = xy, yaw
    if S.cd is not None:
        d.city = S.cd.make(i); d.mats = []
        return d
    d.city = None
    from kit.dolls import PROF, TOPP, smooth_prof
    q = 2.2 / 2.4
    a = kit.actor(f"doll {['miami', 'new york', 'seoul', 'madrid'][i]}", (xy[0], xy[1], 0), port=(0, -.6, 1.2), centre=(0, 0, 1.1))
    c1, c2 = m.mat(f"stand-in {i} a", m.hexc(lead), 0, .25, 1), m.mat(f"stand-in {i} b", m.hexc(second), 0, .25, 1)
    skin = m.mat(f"stand-in {i} skin", m.hexc("#F0D0B0"), 0, .4, .5)
    kit.lathe(f"sd{i} bot", [(1e-4, 0)] + [(r * q, z * q) for r, z in smooth_prof(PROF[1:])], a.e, [c2], n=64)
    top = kit.empty(f"sd{i} top", a.e); top.location = (0, 0, .92)
    kit.lathe(f"sd{i} top", [(r * q, z * q - .92) for r, z in smooth_prof(TOPP)], top, [c1], n=64)
    face = kit.ball(f"sd{i} face", .30, top, skin, (0, -.30, .80)); face.scale = (1, .35, 1.1)
    d.a, d.top, d.mats = a, top, [c1, c2]
    return d


def _doll_pose(d, t, spin=0.0, tilt=0.0, sq=1.0, hop=0.0):
    yaw = math.radians(d.yaw) + spin
    if d.city is not None:
        d.city.set((d.xy[0], d.xy[1], hop), yaw, 1.0, sq, True); return
    d.a.put((d.xy[0], d.xy[1], hop), (math.radians(tilt), 0, yaw), (1, 1, sq))


class _Fan:
    """Madrid's fan (sheet M4): 11 black ribs on one pivot with a red leaf; four ribs carry a toy table at 40%. And four paper firecrackers.
    STAND-IN until citydolls gives Madrid's fan."""
    def __init__(self, key, loc):
        m = kit.mats; self.a = kit.actor(key, loc, port=(0, 0, .5), centre=(0, 0, .4)); e = self.a.e
        kit.box(key + " foot", .16, .10, .05, e, m.WOOD, (0, 0, 0), .01)
        self.piv = kit.empty(key + " pivot", e); self.piv.location = (0, 0, .07)
        blk = m.mat(key + " rib", m.hexc("#17141A"), 0, .3, 1); red = m.mat(key + " leaf", m.hexc("#D7263D"), 0, .4, .5)
        self.ribs = []
        for i in range(11):
            r = kit.empty(f"{key} r{i}", self.piv)
            kit.box(f"{key} rib{i}", .02, .004, .60, r, blk, (0, 0, 0), .002)
            kit.box(f"{key} leaf{i}", .055, .002, .30, r, red, (0, .003 + .0025 * (i % 2), .28), .001)      # neighbour leaves on two planes
            self.ribs.append(r)
        self.tables = []
        for j in range(4):
            r = self.ribs[2 + j * 2]; t = kit.empty(f"{key} t{j}", r); t.location = (0, -.02, .62)
            kit.lathe(f"{key} tt{j}", [(1e-4, 0), (.064, 0), (.064, .01), (1e-4, .01)], t, [m.FELT], n=24).rotation_euler = (math.pi / 2, 0, 0)
            kit.ring(f"{key} tr{j}", .064, .004, t, m.BRASS, (0, -.006, 0), (math.pi / 2, 0, 0))
            self.tables.append(t)
        self.crackers = []
        for j in range(4):
            c = kit.empty(f"{key} k{j}", e); c.location = (.30 + j * .08, -.05, .0)
            kit.lathe(f"{key} kt{j}", [(.012, 0), (.012, .05), (1e-4, .05)], c, [m.RED], n=10)
            kit.ball(f"{key} kc{j}", .013, c, m.GOLD, (0, 0, .05))
            puff = kit.hidden(kit.ball(f"{key} puff{j}", .05, c, m.mat(f"{key} puff{j}", (1, 1, 1), 0, .6, emit=(1, .95, .85), es=1.0), (0, 0, .09)))
            self.crackers.append((c, puff))

    def pose(self, t, open_t, pops):
        self.a.put()
        u = kit.outb(kit.seg(t, open_t, open_t + .2))
        for i, r in enumerate(self.ribs):
            r.rotation_euler = (0, math.radians(kit.lerp(0, -75 + i * 15, u)), 0)
        for tt in self.tables: kit.vis(tt, u > .3)
        for (c, puff), p in zip(self.crackers, pops):
            x = kit.seg(t, p, p + .12)
            s = 1 + .6 * kit.bump(x)
            c.scale = (s, s, s)
            f = kit.seg(t, p, p + .3)
            kit.vis(puff, 0 < f < 1)
            if 0 < f < 1: puff.scale = (kit.lerp(.4, 1.4, f),) * 3


# ================================================================== the pose
def _sign(name, p, on):
    if on: kit.face(S.signs[name], kit.Vector(p))
    else: kit.vis(S.signs[name], False)


def _world_times(key, i):
    """Phase 1: (rise, deal, run start) of world i of set key."""
    if key == "A":
        if i == 0: return T_DEAL0 - .5, T_DEAL0, T_RUN0
        d = T_WAVE_A + (i - 1) * WAVE_GAP
    else: d = T_WAVE_B + i * WAVE_GAP
    return d - .4, d, d + DEAL + .1


def _run_times(r, i):
    d = (T_RUN1, T_RUN2)[r] + i * WAVE_GAP * .5
    return d, d + DEAL + .05


def pose(t):
    sm, seg, outb, lerp = kit.sm, kit.seg, kit.outb, kit.lerp
    import numpy as np
    kit.stage(t, air=0)
    kit.look(*kit.keyed(t, KEYS))          # the keys of this layout; WP0 copies them into the row B03

    # Dolls. Seoul: its rack faces the camera with our hand, two quarter turns at T_TURN. Madrid: lamps low until 24 s, then its gesture.
    if S.seoul.city is not None:
        sc, md = S.seoul.city, S.madrid.city
        sc.set((*SEOUL, 0), math.radians(S.seoul.yaw)); sc.idle(t)
        sc.gesture(t, T_TURN)                                 # Seoul's two quarter turns
        sc.rack.hand(OUR_HAND); sc.rack.face(1.0)
        sc.tilt(t, 28.6, -4, 1.4)
        md.set((*MADRID, 0), math.radians(S.madrid.yaw)); md.idle(t, sm(seg(t, T_MADRID, T_MADRID + .8)))
        md.lamps(lerp(.3, 1.0, sm(seg(t, T_MADRID, T_MADRID + .8))))
        if t < 25.0: md.fan_set(0.0)
        md.gesture(t, 25.0)                                   # a spin, a stamp, the fan snaps open
        for j, p in enumerate((26.4, 26.8, 27.2, 27.6)):     # four firecrackers pop in the rhythm of four marbles
            if j < len(md.crackers): md.crackers[j].scale = (1, 1, 1 + .8 * kit.bump(seg(t, p, p + .15)))
        md.tilt(t, 28.6, -4, 1.4)
    else:
        q = math.radians(45) * (sm(seg(t, T_TURN, T_TURN + .2)) - sm(seg(t, T_TURN + .35, T_TURN + .55)))
        head = -4 * sm(seg(t, 28.6, 28.9))
        _doll_pose(S.seoul, t, spin=q, tilt=head, hop=.015 * abs(math.sin(t * math.pi * 2)))
        spin = math.tau * sm(seg(t, 25.0, 25.6)); stamp = 1 - .1 * kit.bump(seg(t, 25.6, 25.8))
        _doll_pose(S.madrid, t, spin=spin, tilt=head - 3, sq=stamp, hop=.04 * kit.bump(seg(t, 25.0, 25.6)))
        light = sm(seg(t, T_MADRID, T_MADRID + .8))
        for d, c in zip(S.madrid_dim, S.madrid_col):
            f = lerp(.35, 1.0, light); d.default_value = (c[0] * f, c[1] * f, c[2] * f, c[3])

    # The game table: 2 seats, then 6 from T_SIX, then 8 from T_EIGHT. A new seat slides in from outside the rim.
    S.table.put()
    if t < T_SIX: prev, now, mix = 2, 2, 1.0
    elif t < T_EIGHT: prev, now, mix = 2, 6, sm(seg(t, T_SIX, T_SIX + .8))
    else: prev, now, mix = 6, 8, sm(seg(t, T_EIGHT, T_EIGHT + .8))
    for i, mk in enumerate(S.marks):
        fan, cs = S.fans[i]; on = i < now
        kit.vis(mk, on); kit.vis(fan, on)
        if not on: continue
        new = i >= prev
        a = _seats(now)[i] if new else lerp(_seats(prev)[i], _seats(now)[i], mix)
        out = (1 - mix) * .5 if new else 0.0
        r = TABLE_R * .66 + out
        mk.location = (math.sin(a) * (TABLE_R + .03 + out), -math.cos(a) * (TABLE_R + .03 + out), TABLE_Z + .012)      # on the wooden rim, outside the felt
        fan.location = (math.sin(a) * r, -math.cos(a) * r, S.felt_z + .003); fan.rotation_euler = (0, 0, a)
        for j, o in enumerate(cs):
            qq = j - (len(cs) - 1) / 2; o.location = (qq * .055, 0, j * .006); o.rotation_euler = (0, 0, -qq * .10)       # a card at 50 % is .003 thick: each lies .003 over the one under it
    # The 8 of hearts lies on the table; the picked card (post 1) covers it in two beats: up off the stand, then over to the table.
    fly = seg(t, T_PICK + .3, T_PICK + 1.0)
    st1 = Vector((RACK_X[0], POST_Y, POST_H + .14)) - TABLE
    tgt = Vector((.04, .02, S.felt_z + .004 + .012))
    if fly > 0 and t < T_SIX + .8:
        beat1 = sm(seg(fly, 0, .45)); beat2 = sm(seg(fly, .55, 1))
        p = (st1 + Vector((0, 0, .25 * beat1))).lerp(tgt, beat2) + Vector((0, 0, .30 * kit.bump(beat2)))
        S.played.location = p; S.played.rotation_euler = (math.radians(80) * (1 - beat2), 0, -.15 * beat2)
        S.played.scale = (.6, .6, .6); kit.vis(S.played, True)
    else: kit.vis(S.played, False)

    # The deal cup tips toward each deal; the heap grows at T_SIX. The heap cards lie backs up.
    S.cup.put()
    deals = [T_DEAL0] + [_world_times("A", i)[1] for i in range(1, 8)] + [_world_times("B", i)[1] for i in range(8)] + [T_RUN1, T_RUN2]
    S.cup.tip(.35 * max(kit.span(t, d - .2, d + .5, .15, .25) for d in deals))
    n_heap = int(round(lerp(12, 40, sm(seg(t, T_SIX + .2, T_SIX + 1.8)))))
    S.heap.set(np.array(S.heap_spots[:n_heap], np.float32), np.array([(math.pi, 0, i * 1.7) for i in range(n_heap)], np.float32), np.full(n_heap, .55, np.float32))

    # The worlds, their marbles and their flags. Phase 0: 8 worlds of 2 seats a move. Phase 1, 2: run 1, run 2 with 4 worlds of 6 seats.
    pts, lanes = [], []
    phase = 0 if t < T_RUN1 - .5 else 1 if t < T_RUN2 - .5 else 2
    for s_, key in enumerate("AB"):
        S.racks[key].put()
        for i, w in enumerate(S.w2[key]):
            rise, deal, run_t = _world_times(key, i)
            sink = 1 - sm(seg(t, T_SHRINK, T_SHRINK + .5)) if i >= 4 else 1.0
            x = outb(seg(t, rise, rise + .4)) * sink
            on = phase == 0 and x > 1e-3
            w.put(_spot(key, i) - Vector((RACK_X[s_], 0, 0)), 0.0, max(x, 1e-3) * W_S, on)
            f = S.flags[key]["p1"][i]
            if not on: kit.vis(f.e, False); continue
            w.deal(seg(t, deal, deal + DEAL))
            if t >= run_t:
                pts.append(S.racks[key].e.matrix_basis @ w.e.matrix_basis @ w.marble(seg(t, run_t, run_t + RUN), S.p1[key][i])); lanes.append(MARBLE_LANE[s_])
            if x > .999: _flag_pose(f, _spot(key, i), run_t + RUN, t)
            else: kit.vis(f.e, False)
        for r in range(2):
            for i, w in enumerate(S.w6[key][r]):
                on = phase == r + 1
                w.put(_spot(key, i) - Vector((RACK_X[s_], 0, 0)), 0.0, W_S, on)
                f = S.flags[key]["r"][r][i]
                if not on: kit.vis(f.e, False); continue
                deal, run_t = _run_times(r, i)
                w.deal(seg(t, deal, deal + DEAL))
                if t >= run_t:
                    pts.append(S.racks[key].e.matrix_basis @ w.e.matrix_basis @ w.marble(seg(t, run_t, run_t + RUN), S.runs[r][key][i])); lanes.append(MARBLE_LANE[s_])
                _flag_pose(f, _spot(key, i), run_t + RUN, t)
    S.marbles.set(pts, lanes)

    # The horses add up the places: each world moves its horse by (N - place) / (N - 1) of one share of the run length.
    full = (S.track_len - .5) * .8
    def progress(places, seats, ends, share):
        return sum(sm(seg(t, e, e + .3)) * (seats - p) / (seats - 1) * share for p, e in zip(places, ends))
    if phase == 0:
        endA = [_world_times("A", i)[2] + RUN for i in range(8)]; endB = [_world_times("B", i)[2] + RUN for i in range(8)]
        d = [progress(S.p1["A"], 2, endA, full / 8), progress(S.p1["B"], 2, endB, full / 8)]
        moving = [j for j, ends in enumerate((endA, endB)) if any(e <= t < e + .3 for e in ends)]
    else:
        r = phase - 1; ends = [_run_times(r, i)[1] + RUN for i in range(4)]
        back = 1 - sm(seg(t, T_RESET, T_RESET + .3)) if r == 0 else 1.0
        d = [progress(S.runs[r]["A"], 6, ends, full / 4) * back, progress(S.runs[r]["B"], 6, ends, full / 4) * back]
        moving = [0, 1] if any(e <= t < e + .3 for e in ends) else []
    S.track.e.location = TRACK; S.track.e.scale = (TRACK_S,) * 3; kit.vis(S.track.e, True)
    S.track.run(d, t, moving)

    # The posts: each holds the card of its move. Post 1's card leaves for the game table at T_PICK.
    for i, (post, st) in enumerate(S.posts):
        post.put()
        st.put(Vector((RACK_X[i], POST_Y, POST_H + .002)), 0.0, 1.4)
        kit.vis(st.cards[0], not (i == 0 and T_PICK + .3 <= t < T_SIX + .8))

    # The rulers: 2 places, the bead to 1.244 at the pick; at 19.6 6 places and 3.653; at 21.4 8 places and 4.844.
    g6, g8 = seg(t, 19.6, 20.0), seg(t, 21.4, 21.8)
    n = 2 if g6 < .5 else 6 if g8 < .5 else 8
    swap = 1 - kit.bump(g6) * .9 if n != 8 else 1 - kit.bump(g8) * .9
    for k_, R in S.rulers.items():
        R.put(Vector(RULER), 0.0, RULER_S, k_ == n)
        if k_ == n:
            R.e.scale = (RULER_S, RULER_S, RULER_S * max(1e-3, swap))
            if n == 2: R.set(1.244, seg(t, T_PICK, T_PICK + .6), frm=1.5, digits=3)
            elif n == 6: R.set(3.653, seg(t, 20.0, 20.6), frm=3.5, digits=3)
            else: R.set(4.844, seg(t, 21.8, 22.4), frm=4.5, digits=3)
    if t >= 28.0:
        S.madrid_bead.location = (.075, -.07, S.rulers[8].z(lerp(1.0, 4.70, outb(seg(t, 28.0, 28.6))))); kit.vis(S.madrid_bead, True)

    # Madrid's fan: it opens after the stamp; four firecrackers pop with four marbles.
    if S.fan is not None:
        if t >= T_MADRID - .2: S.fan.pose(t, 25.8, [26.4, 26.8, 27.2, 27.6])
        else: kit.vis(S.fan.a.e, False)

    # Signs: each one while its caption is on.
    w0 = _spot("A", 0)
    S.w1.put(); S.unseen.put(); S.run_sign.put(show=T_RUN1 <= t < T_MADRID)
    _sign("its place", w0 + Vector((.40, .05, .52)), T_RUN0 + RUN + .2 <= t < 7.0)
    _sign("for A", Vector((RACK_X[0], RACK_Y + ROWY + .25, .75)), 7.2 <= t < T_SIX)
    _sign("for B", Vector((RACK_X[1], RACK_Y + ROWY + .25, .75)), T_WAVE_B - .3 <= t < T_SIX)

