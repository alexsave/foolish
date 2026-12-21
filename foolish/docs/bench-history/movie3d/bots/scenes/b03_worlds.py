"""B03 Many worlds (STORYBOARD_BOTS.md lines 907-943, BP-C).

Seoul cannot see the other hands. It deals possible worlds onto toy tables and plays each one out: a marble runs the groove and drops
into the cup of the place. Each candidate move has its own set of worlds; a small horse race adds up the places. At six and eight seats
each move gets only 4 or 5 worlds, so two runs of the same decision pick different moves, and the mean place falls under equal play.
Madrid used another play-out rule and stalled the same way.

Until BP-A's kit/citydolls.py and kit/worlds.py are in the tree, the scene uses blocky stand-ins (marked STAND-IN) so that Alex sees
the layout early. When the kit lands, the stand-ins go away and the same poses drive the kit objects.
Until WP0's story.py has the row B03, ROW below gives the times, the camera keys and the words from the storyboard."""
import importlib
import math
from types import SimpleNamespace as NS

from mathutils import Matrix, Vector

ID = "B03"
LEN = 30.0


def _key(*a): return a
def _text(zone, t0, t1, s, label=None): return NS(zone=zone, t0=t0, t1=t1, text=s, label=label, roll=None, colour=None)


def _row():
    """The row of the storyboard, used only while story.py has no row B03."""
    A = (0, 26, 5.0, (-0.4, -0.6, 0.6), 34); B = (-6, 32, 2.4, (-1.35, 0.1, 0.35), 38); C = (0, 34, 3.8, (0, -0.1, 0.45), 32)
    Dk = (0, 36, 5.2, (0.3, -0.3, 0.5), 30); E = (16, 26, 7.4, (1.2, 0.4, 0.8), 34)
    keys = [_key(0, *A), _key(3.5, *A), _key(4.5, *B), _key(7.0, *B), _key(8.0, *C), _key(14.0, *C), _key(15.5, *Dk), _key(24.0, *Dk), _key(25.0, *E), _key(LEN, *E)]
    texts = [_text("TAG", 0, 24, "Seoul"), _text("DATE", 0, 24, "12 May 2026"), _text("TITLE", 0, 7, "Many worlds"),
             _text("CAP", .6, 3.5, "Seoul cannot see the other hands."),
             _text("CAP", 3.6, 7.0, "It deals one possible world and plays it to the end."),
             _text("CAP", 7.2, 14.0, "For each move it plays many worlds and takes the best mean place."),
             _text("NUM1", 9.5, 14.0, "1.244", "mean place at 2 seats (equal play: 1.500)"),
             _text("CAP", 14.2, 16.9, "With six seats, about 40 cards are unseen."),
             _text("CAP", 17.0, 19.0, "Each move got 4 or 5 worlds of its own."),
             _text("CAP", 19.2, 24.0, "With so few worlds, luck picked the move."),
             _text("NUM1", 19.6, 24.0, "3.653", "at 6 seats (equal play: 3.500)"),
             _text("NUM2", 21.4, 24.0, "4.844", "at 8 seats (equal play: 4.500)"),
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


# ------------------------------------------------------------------ the fixed layout (storyboard table)
SEOUL, MADRID = (-2.60, 0.90), (3.40, 1.10)
TABLE = Vector((0, -1.50, 0)); TABLE_R, TABLE_Z = .75, .55
CUP = (-1.20, -0.20, 0)
HEAP = Vector((-1.20, -0.55, 0))
RULER = (2.10, -0.90, 0)
TRACK = Vector((0, -0.25, .60))
STANDS = [Vector((-0.45, -0.70, .60)), Vector((0.45, -0.70, .60))]
LANE = ["#1F4E9A", "#F08A24"]               # lane 1 blue, lane 2 orange (sheet M14)
OUR_HAND = ["9H", "QS", "7D", "10C", "KH", "8S"]
CANDS = ["9H", "QS"]                        # stand 1 holds the 9 of hearts, stand 2 the queen of spades
WORLD_R = .16
BACKS = {"A": "#B5160A", "B": "#1550B8"}    # set A red card backs, set B blue (the stills ask for two card-back colours)

# Times of the beats.
T_TURN = 3.6                    # Seoul's two quarter turns
T_DEAL0, T_RUN0 = 4.5, 5.0      # the first world: deal, then one play-out of 1.0 s
T_WAVE_A, T_WAVE_B = 7.4, 10.2  # the other seven of set A, then all eight of set B; 0.15 s apart
WAVE_GAP, DEAL, RUN = .15, .4, 1.0
T_PICK = 12.6                   # stand 1 slides forward and its card flies in two beats
T_SIX, T_EIGHT = 14.0, 19.0     # the game table grows
T_SHRINK = 17.0                 # four tables of each set sink
T_RUN1, T_RESET, T_RUN2 = 19.4, 21.5, 21.9
T_MADRID = 24.0


def _seats(n): return [(i / n) * math.tau for i in range(n)]       # angle 0 is the seat toward the camera (-y)


class Stage:
    """All objects of B03. Made once in build()."""


def _places(r, n_worlds, seats, wins):
    """Places 1..seats for n worlds from the named generator r, with exactly `wins` first places among them.
    The draws come from r alone, so the same name gives the same worlds."""
    while True:
        p = [r.choice(range(1, seats + 1)) for _ in range(n_worlds)]
        if sum(x == 1 for x in p) == wins: return p


def _sum_place(places, seats): return sum((seats - p) / (seats - 1) for p in places)


def build(k):
    global kit, S
    kit = k; S = Stage(); m = kit.mats
    from kit import dice, fusion, worlds
    S.cd, S.W = _kit_module("citydolls"), worlds
    rA, rB = kit.rng("B03.setA"), kit.rng("B03.setB")

    # ---- the outcomes, drawn once. Phase 1: 2 seats, 8 worlds each. Phase 2: 6 seats, 4 worlds each, two runs.
    S.p1 = {"A": [1] + _places(rA, 7, 2, 6), "B": _places(rB, 8, 2, 3)}                # A: 7 of 8 first; B: 3 of 8
    def run(a_better):
        while True:
            a, b = [rA.choice(range(1, 7)) for _ in range(4)], [rB.choice(range(1, 7)) for _ in range(4)]
            d = _sum_place(a, 6) - _sum_place(b, 6)
            if (d > .6 if a_better else d < -.6): return {"A": a, "B": b}
    S.runs = [run(False), run(True)]                                                   # run 1: horse 2 ahead; run 2: horse 1 ahead
    deck = [r + s for r in ("6", "7", "8", "9", "10", "J", "Q", "K", "A") for s in "SHDC"]
    unseen = [c for c in deck if c not in OUR_HAND]
    def hands(r, seats, per):
        x = unseen[:]; r.shuffle(x)
        return [OUR_HAND[:per]] + [x[i * per:(i + 1) * per] for i in range(seats - 1)]

    # ---- the dolls
    S.seoul = _doll(2, SEOUL, 18, "#3FB6A8", "#F7A8B8")
    S.madrid = _doll(3, MADRID, -22, "#D7263D", "#17141A")
    S.madrid_dim = [kit.mats.dial(x, "Base Color") for x in S.madrid.mats]
    S.madrid_col = [tuple(d.default_value) for d in S.madrid_dim]

    # ---- the game table: felt on a turned leg, with seat marks and fans of cards
    g = S.table = kit.actor("game table", TABLE, port=(0, 0, TABLE_Z + .02))
    kit.lathe("gt leg", [(.16, 0), (.18, .03), (.07, .08), (.05, .30), (.09, .45), (.10, TABLE_Z - .04), (1e-4, TABLE_Z - .04)], g.e, [m.WOOD], n=32)
    kit.lathe("gt top", [(1e-4, TABLE_Z - .04), (TABLE_R + .03, TABLE_Z - .04), (TABLE_R + .03, TABLE_Z), (1e-4, TABLE_Z)], g.e, [m.WOOD], n=64)
    kit.lathe("gt felt", [(1e-4, TABLE_Z + .001), (TABLE_R, TABLE_Z + .001), (TABLE_R, TABLE_Z + .006), (1e-4, TABLE_Z + .006)], g.e, [m.FELT], n=64)
    kit.ring("gt rim", TABLE_R + .02, .012, g.e, m.BRASS, (0, 0, TABLE_Z + .004))
    S.marks, S.fans = [], []
    for i in range(8):
        S.marks.append(kit.ball(f"gt mark{i}", .025, g.e, m.GOLD if i == 0 else m.CREAM))
        fan = kit.empty(f"gt fan{i}", g.e); cs = []
        for j in range(6 if i == 0 else 5):
            o = kit.mesh.obj(f"gt c{i}{j}", kit.cards.small(OUR_HAND[j] if i == 0 else None), fan); o.scale = (.75, .75, .75); cs.append(o)
        S.fans.append((fan, cs))
    S.played = kit.mesh.obj("gt played", kit.cards.small(CANDS[0]), g.e)
    S.attack = kit.mesh.obj("gt attack", kit.cards.small("8H"), g.e); S.attack.location = (-.06, .05, TABLE_Z + .009); S.attack.rotation_euler = (0, 0, .12)
    S.attack.scale = (.8, .8, .8)

    # ---- the deal cup (sheet M1 at 1.5) and the unseen heap
    S.cup = dice.Cup("deal cup", CUP, 0.0, 1.5)
    S.heap = kit.swarm("unseen", 40)
    S.heap_spots = []
    for i in range(40):
        a = i * 2.39996; r = .05 + .016 * math.sqrt(i)
        S.heap_spots.append((HEAP.x + r * math.cos(a), HEAP.y + r * math.sin(a) * .7, .004 + .003 * i))

    # ---- the world sets: two racks, set A for stand 1 and set B for stand 2. Phase 1 has 8 tables of 2 seats a set;
    # phase 2 has 4 tables of 6 seats a set, for each of the two runs.
    S.w2, S.w6, S.spots = {}, {}, {}
    for key, cx in (("A", -0.9), ("B", 0.9)):
        rk = kit.actor(f"rack {key}", (cx, 0.4, 0)); S.spots[key] = []
        kit.box(f"rack {key} base", 1.72, .95, .05, rk.e, m.WOOD, (0, .2, 0), .015)
        kit.box(f"rack {key} step", 1.72, .45, .18, rk.e, m.WOOD, (0, .43, .052), .015)
        tab = kit.box(f"rack {key} tab", .16, .02, .12, rk.e, m.CREAM, (-.94, -.26, .052), .01)
        kit.text("1" if key == "A" else "2", .09, tab, m.INK, (0, -.014, .06))
        back = m.mat(f"rack {key} back", m.hexc(BACKS[key]), 0, .4, .6)
        for i in range(8):
            row, col = divmod(i, 4)
            loc = Vector((cx + (col - 1.5) * .42, 0.3 + row * .45, .052 + row * .182))
            S.spots[key].append(loc)
            kit.box(f"{key}{i} deck", .045, .062, .02, rk.e, back, loc - Vector((cx, 0.4, 0)) + Vector((.20, -.12, .002)), .004)       # the rest of the deck, in the set's back colour
        S.w2[key] = [worlds.World(2, f"world {key}{i}", hands(rA if key == "A" else rB, 2, 6)) for i in range(8)]
        S.w6[key] = [[worlds.World(6, f"world {key}{i} run{r}", hands(rA if key == "A" else rB, 6, 4)) for i in range(4)] for r in range(2)]
        S.__dict__["rack" + key] = rk
    S.marbles = worlds.Marbles("b03 marbles", 40)

    # ---- the stands on a shelf, and the mini track (fusion.Track at 40%)
    sh = S.shelf = kit.actor("shelf", (0, -0.70, 0))
    kit.box("shelf top", 1.30, .20, .03, sh.e, m.WOOD, (0, 0, .57), .01)
    for x in (-.55, .55): kit.box(f"shelf leg{x}", .04, .14, .568, sh.e, m.WOOD, (x, 0, 0), .008)
    S.stands = [kit.name(f"stand {i + 1}", worlds.Stand(i + 1, [CANDS[i]])) for i in range(2)]
    S.track = fusion.Track("quiet", 2, (0, 0, TRACK.z / TRACK_S), {"better": "better"}); S.track_len = fusion.LENGTH

    # ---- the place rulers: 2, 6 and 8 places; one shows at a time, the next grows in its place
    S.rulers = {n: worlds.Ruler(n, f"ruler {n}", "Seoul") for n in (2, 6, 8)}
    S.madrid_bead = kit.hidden(kit.ball("madrid bead", .035, S.rulers[8].e, m.mat("madrid bead", m.hexc("#D7263D"), 0, .3, 1), (.075, .07, 0)))

    # ---- Madrid's fan with four toy tables on its ribs, and four firecrackers
    S.fan = _Fan("madrid fan", (MADRID[0] - .95, MADRID[1] - .55, 0))

    # ---- signs on the stage
    S.signs = {w: kit.label(w, .09) for w in ("a world", "a play-out", "about 40 unseen cards", "run 1", "run 2")}


# ================================================================== STAND-IN props (until BP-A's citydolls lands)
TRACK_S = .4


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
            kit.box(f"{key} leaf{i}", .055, .002, .30, r, red, (0, .003, .28), .001)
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
    """Phase 1: (rise, deal, run start) of table i of set key."""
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

    # Dolls. Seoul: two quarter turns at T_TURN (turn +45, hold 0.15 s, turn -45), a bounce idle. Madrid: dim until 24 s, then a spin and a stamp.
    q = math.radians(45) * (sm(seg(t, T_TURN, T_TURN + .2)) - sm(seg(t, T_TURN + .35, T_TURN + .55)))
    head = -4 * sm(seg(t, 28.6, 28.9))
    _doll_pose(S.seoul, t, spin=q, tilt=head, hop=.015 * abs(math.sin(t * math.pi * 2)))
    spin = math.tau * sm(seg(t, 25.0, 25.6)); stamp = 1 - .1 * kit.bump(seg(t, 25.6, 25.8))
    _doll_pose(S.madrid, t, spin=spin, tilt=head - 3, sq=stamp, hop=.04 * kit.bump(seg(t, 25.0, 25.6)))
    light = sm(seg(t, T_MADRID, T_MADRID + .8))
    for d, c in zip(S.madrid_dim, S.madrid_col):
        f = lerp(.35, 1.0, light); d.default_value = (c[0] * f, c[1] * f, c[2] * f, c[3])

    # The game table: 2 seats, then 6 from T_SIX, then 8 from T_EIGHT. Our seat is at the front; a new seat slides in from outside the rim.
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
        r = TABLE_R * .70 + out
        mk.location = (math.sin(a) * (TABLE_R + out), -math.cos(a) * (TABLE_R + out), TABLE_Z + .01)
        fan.location = (math.sin(a) * r, -math.cos(a) * r, TABLE_Z + .009); fan.rotation_euler = (0, 0, a)
        for j, o in enumerate(cs):
            qq = j - (len(cs) - 1) / 2; o.location = (qq * .09, 0, j * .0025); o.rotation_euler = (0, 0, -qq * .08)
    # The 8 of hearts lies on the table; the picked card (stand 1) covers it in two beats.
    fly = seg(t, T_PICK + .3, T_PICK + 1.0)
    st1 = STANDS[0] + Vector((0, -.12, .17)) - TABLE
    tgt = Vector((.04, .02, TABLE_Z + .016))
    if fly > 0:
        beat1 = sm(seg(fly, 0, .45)); beat2 = sm(seg(fly, .55, 1))
        p = (st1 + Vector((0, 0, .25 * beat1))).lerp(tgt, beat2) + Vector((0, 0, .15 * kit.bump(beat2)))
        S.played.location = p; S.played.rotation_euler = (math.radians(80) * (1 - beat2), 0, -.15 * beat2)
        S.played.scale = (.8, .8, .8); kit.vis(S.played, True)
    else: kit.vis(S.played, False)

    # The deal cup tips toward each deal; the heap grows at T_SIX.
    S.cup.put()
    deals = [T_DEAL0] + [_world_times("A", i)[1] for i in range(1, 8)] + [_world_times("B", i)[1] for i in range(8)] + [T_RUN1, T_RUN2]
    S.cup.tip(.35 * max(kit.span(t, d - .2, d + .5, .15, .25) for d in deals))
    n_heap = int(round(lerp(12, 40, sm(seg(t, T_SIX + .2, T_SIX + 1.8)))))
    S.heap.set(np.array(S.heap_spots[:n_heap], np.float32), np.array([(0, 0, i * 1.7) for i in range(n_heap)], np.float32), np.full(n_heap, .55, np.float32))

    # The worlds and their marbles. Marble lane colours: worlds.LANES 3 (blue) for set A, 4 (orange) for set B, as the horses.
    pts, lanes = [], []
    phase = 0 if t < T_RUN1 - .5 else 1 if t < T_RUN2 - .5 else 2
    for key in "AB":
        S.__dict__["rack" + key].put()
        for i, w in enumerate(S.w2[key]):
            rise, deal, run_t = _world_times(key, i)
            x = outb(seg(t, rise, rise + .4)) * (1 - sm(seg(t, T_SHRINK, T_SHRINK + .5))) if i >= 4 else outb(seg(t, rise, rise + .4))
            on = phase == 0 and x > 1e-3
            w.put(S.spots[key][i], 0.0, max(x, 1e-3), on)
            if not on: continue
            w.deal(seg(t, deal, deal + DEAL))
            if t >= run_t:
                pts.append(w.e.matrix_basis @ w.marble(seg(t, run_t, run_t + RUN), S.p1[key][i])); lanes.append(3 if key == "A" else 4)
        for r in range(2):
            for i, w in enumerate(S.w6[key][r]):
                on = phase == r + 1
                w.put(S.spots[key][i], 0.0, 1.0, on)
                if not on: continue
                deal, run_t = _run_times(r, i)
                w.deal(seg(t, deal, deal + DEAL))
                if t >= run_t:
                    pts.append(w.e.matrix_basis @ w.marble(seg(t, run_t, run_t + RUN), S.runs[r][key][i])); lanes.append(3 if key == "A" else 4)
    S.marbles.set(pts, lanes)

    # The horses add up the places: each world moves its horse by (N - place) / (N - 1) of one share of the run length.
    full = (S.track_len - .5) * .8                                               # in the units of the track (it stands at 40%)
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

    # The shelf and the stands: stand 1 slides forward at T_PICK; its card leaves for the game table.
    S.shelf.put()
    for i, s in enumerate(S.stands):
        fwd = .12 * sm(seg(t, T_PICK, T_PICK + .3)) if i == 0 and T_PICK <= t < T_SIX else 0
        s.put(STANDS[i] + Vector((0, -fwd, .002)))
        kit.vis(s.cards[0], not (i == 0 and T_PICK + .3 <= t < T_SIX))

    # The rulers: 2 places, the bead to 1.244 at the pick; at 19.6 6 places and 3.653; at 21.4 8 places and 4.844.
    g6, g8 = seg(t, 19.6, 20.0), seg(t, 21.4, 21.8)
    n = 2 if g6 < .5 else 6 if g8 < .5 else 8
    swap = 1 - kit.bump(g6) * .9 if n != 8 else 1 - kit.bump(g8) * .9           # a short squash while one ruler replaces the other
    for k_, R in S.rulers.items():
        R.put(Vector(RULER), 0.0, 1.0, k_ == n)
        if k_ == n:
            R.e.scale = (1, 1, max(1e-3, swap))
            if n == 2: R.set(1.244, seg(t, T_PICK, T_PICK + .6), frm=1.5, digits=3)
            elif n == 6: R.set(3.653, seg(t, 20.0, 20.6), frm=3.5, digits=3)
            else: R.set(4.844, seg(t, 21.8, 22.4), frm=4.5, digits=3)
    if t >= 28.0:
        S.madrid_bead.location = (.075, -.07, S.rulers[8].z(lerp(1.0, 4.70, outb(seg(t, 28.0, 28.6))))); kit.vis(S.madrid_bead, True)

    # Madrid's fan: it opens after the stamp; four firecrackers pop with four marbles.
    if t >= T_MADRID - .2: S.fan.pose(t, 25.8, [26.4, 26.8, 27.2, 27.6])
    else: kit.vis(S.fan.a.e, False)

    # Signs: one at a time, on while its caption is on.
    w0 = S.spots["A"][0]
    _sign("a world", w0 + Vector((-.15, -.25, .45)), 3.8 <= t < 7.0)
    _sign("a play-out", w0 + Vector((.30, -.25, .62)), 5.0 <= t < 7.0)
    _sign("about 40 unseen cards", HEAP + Vector((0, -.15, .35)), 15.0 <= t < 19.0)
    _sign("run 1", TRACK + Vector((0, 0, .30)), T_RUN1 <= t < T_RUN2 - .2)
    _sign("run 2", TRACK + Vector((0, 0, .30)), T_RUN2 - .2 <= t < T_MADRID)
