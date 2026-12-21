"""B01 The road to Moscow (STORYBOARD_BOTS.md lines 835-868, BP-B).

Eight city dolls hop out of one large doll onto plinths along a road to Moscow. Each plinth has a km post: the distance to Moscow.
The camera rides the road. Then a toy table shows what strength means: the mean place over many games at one table, on a ruler.
Last, the two top dolls play the same deal from the same seat, and a rail of tiles shows which one placed better in each pair.

Two kinds of numbers are on stage, and they stay apart:
  - the line of equal play (BF06) at the strength table, and the paired difference of the top two (BF10) at the pair table.
Rev 2 (decision 15.1): the paired number is the one strength number on the road. The slider plate of the ruler names the city
and shows no number; the height of the bead follows BF07 to BF09. The rung actors stay for the rung plates of story.py (none now).

The times come from the marks of story.py. Changes against the storyboard table, for gate safety:
  - the hops have a top height of 1.6, not 1.2: at 1.2 the flight to Moscow passes through the St. Petersburg doll;
  - the dolls start at 0.45 of their size inside the large doll and grow in the air, so they never cross its shell;
  - the top half of the large doll goes 2.4 up and 1.4 back, so the hops pass under it;
  - the large doll closes 0.3 s after the last doll leaves (mark mother_closes is 5.2, but Moscow leaves at 5.35), then sinks;
  - three hard cuts (6.3, 16.0 and 26.0 s): the keys of story.py move the camera 5 to 10 m in 0.6 to 1 s at those places.
The plinth (with the landmark and the prop) stays in its place and rises; only the doll flies (_road_doll).
The scene shows the plates of the km posts on the post boards, the slider plates on the ruler's own plate, and the city names
in the gold letters of the plinths (kit.own_plates)."""
import math

from mathutils import Matrix, Vector

ID = "B01"

# ------------------------------------------------------------------ the fixed layout (storyboard table)
S_ROAD = 1.40 / 2.20                        # a doll on the road against its model sheet size
def doll_xy(i):
    if i == 7: return (6.30, -0.20)
    x = -6.30 + 1.80 * i; return (x, 1.00 - 0.02 * (x + 6.3) ** 2 / 4)
XY = [doll_xy(i) for i in range(8)]
YAW = [math.radians(12 if x < 0 else -12) for x, _ in XY]       # toward the stage centre
NAMES = ["random", "handwritten", "robusta", "firecracker", "blackpowder", "cordite", "octogen", "fusion"]      # facts.KEYS
MOTHER = (0.0, -0.55); MOTHER_OUT = Vector((0, -0.55, 1.0))   # r 0.85: clear of the Madrid and Vienna plinths (r 0.89 at y 0.98)
MOTHER_UP, MOTHER_BACK = 2.4, 1.4
TABLE = (0.0, -2.05); TABLE_R, TABLE_Z = .60, .55
FELT_Z, FELT_TOP = TABLE_Z + .003, TABLE_Z + .009
CARD_T, CARD_GAP = .006, .003                # a small card is 0.006 thick; each card lies 0.003 over the thing under it
STRENGTH = Vector((-4.50, -1.30, 0)); RULER = Vector((-3.55, -1.30, 0)); RULER_S = 1.5
PAIR = Vector((4.40, -1.30, 0)); RAIL = Vector((5.00, -2.30, 0)); RAIL_L = 2.40
WS = 3.0                                    # the toy world tables of this scene, against sheet M12
SEAT_R = .66                                # small dolls stand on the floor around a toy table
SMALL = .35                                 # the height of a small copy
HOP_H = 1.6
PLATE_S = 2.4                               # the name plate of the slider, so that it reads at the distance of the strength shot
def SEAT0(c): return Vector((c.x, c.y - SEAT_R, 0))


def _key(*a): return a


# ------------------------------------------------------------------ the camera
def own_keys():
    """Four shots: the wide opening, the ride, the strength table, the pair table."""
    W0, W1 = (0, 22, 11.5, (0, -.1, .7), 30), (0, 22, 10.6, (0, -.1, .7), 30)
    wide = [_key(0, *W0), _key(1.5, *W0), _key(6.0, *W1), _key(CUTS[0], *W1)]
    ride = [_key(CUTS[0], -30, 18, 6.0, (XY[0][0] - .3, XY[0][1], .75), 34)]
    for i in range(8):
        x, y = XY[i]; ride.append(_key(PASS[i], kit.lerp(-28, 24, i / 7), 18, 6.0, (x, y, .75), 34))
    ride.append(_key(CUTS[1], 24, 18, 6.0, (XY[7][0], XY[7][1], .75), 34))
    SK = (-3.95, -1.35, .85)                # the toy table and the whole ruler with its sign "better"
    strength = [_key(0, -20, 20, 4.5, SK, 36), _key(CUTS[1], -20, 20, 4.5, SK, 36), _key(CUTS[2], -16, 20, 4.3, SK, 36)]
    PK = (4.75, -1.95, .25)                 # the pair table, the rail and its legend
    pair = [_key(0, 18, 32, 4.5, PK, 36), _key(CUTS[2], 18, 32, 4.5, PK, 36), _key(LEN, 14, 32, 4.3, PK, 36)]
    return wide, ride, strength, pair


def camera(t):
    return kit.keyed(t, KEYS[sum(t >= c for c in CUTS)])


# ------------------------------------------------------------------ the shared road stage (B20 uses it on its own copy of this module)
class Stage:
    """All objects of B01. Made once in build()."""


def _city(i, key, h, plinth=True):
    """City doll i of kit/citydolls.py at height h. A small copy (plinth False) shows no plinth, landmark, prop or rack."""
    d = CD.make(i, plinth=plinth); d.h = h; kit.name(key, d.e)
    if not plinth: kit.hidden(d.base)
    return d


def _set(d, loc, yaw, s=1.0, sq=1.0, show=True):
    """Places a city doll; s is against its size in this scene."""
    d.set(loc, yaw, s * d.h / 2.20, sq, show)


def _road_doll(d, land, p, yaw, grow, sq, rise):
    """A road doll: its plinth stands at land and rises by rise (0 to 1); the doll is at the world point p (its foot), at grow of its
    size. The unit stays on the plinth and the doll moves inside it, so the plinth does not fly with the doll."""
    g = d.scale * d.h / 2.20
    d.set(land, yaw, d.h / 2.20, 1.0, True)
    off = Matrix.Rotation(-yaw, 3, "Z") @ (Vector(p) - Vector(land)) / g
    d.add(off.x, off.y, off.z - CD.PH, sq=sq)
    d.e.scale = d.e.scale * grow
    d.base.scale = (1, 1, max(rise, 2e-3)); kit.vis(d.base, rise > 1e-3)


def land(i):
    """The plinth centre of road doll i on the floor (the plaza for Moscow)."""
    return Vector((XY[i][0], XY[i][1], S.road.top(i)))


def land_top(i):
    """The foot of road doll i on its plinth top."""
    return land(i) + Vector((0, 0, CD.PH * S_ROAD))


def plate_text(name, default=""):
    """The first text that story.py gives the object `name` in this scene."""
    for p in kit.s.plates:
        if p.obj == name and p.text: return p.text
    return default


def road_stage(k):
    """The road, the eight dolls on their plinths, the km posts and the rung plates: the stage that B01 and B20 share."""
    global kit, S, CD, RD, WD, FACTS
    import importlib
    kit = k; S = Stage()
    CD, RD, WD = (importlib.import_module("kit." + n) for n in ("citydolls", "road", "worlds"))
    import facts as FACTS
    S.road = RD.make([(x, y) for x, y in XY], YAW, S_ROAD)
    S.dolls = [_city(i, NAMES[i], 1.40) for i in range(8)]
    S.posts = []
    for i in range(8):
        po = RD.post(i, plate_text("post " + NAMES[i], None)); kit.name("post " + NAMES[i], po.e); S.posts.append(po)
    # The rung plate of each doll hangs in front of the plinth, right of the road, under the km post.
    S.rungs = []
    for i in range(8):
        x, y = XY[i]; a = YAW[i]; px, py = .62 * S_ROAD, -1.36 * S_ROAD
        S.rungs.append(kit.actor("rung " + NAMES[i], (x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a), .02),
                                 plate_at=(0, 0, 0), lsize=.055))
    kit.own_plates("post ", *NAMES)
    return S


def post_pose(i, cam, rise, turn, rung=True):
    """The km post and the rung plate of doll i: they rise with the plinth; the post board turns to the camera of this frame (cam, the
    key that the scene gives kit.look) by turn (0 to 1). rung False hides the rung plate."""
    po = S.posts[i]
    po.put(s=(po.s, po.s, po.s * max(rise, 2e-3)), show=rise > 1e-3); po.aim(turn, cam)
    S.rungs[i].put(rot=(0, 0, math.radians(cam[0])), show=rise > 1e-3 and rung)


def card_table(e):
    """The card table under e: a turned leg, a wooden top, green felt and a brass rim. The felt lies 0.003 over the wood (FELT_Z, its top FELT_TOP)."""
    m = kit.mats
    kit.lathe("ct leg", [(.18, 0), (.20, .03), (.08, .08), (.05, .30), (.09, .45), (.10, TABLE_Z - .04), (1e-4, TABLE_Z - .04)], e, [m.WOOD], n=32)
    kit.lathe("ct top", [(1e-4, TABLE_Z - .04), (TABLE_R + .03, TABLE_Z - .04), (TABLE_R + .03, TABLE_Z), (1e-4, TABLE_Z)], e, [m.WOOD], n=64)
    kit.lathe("ct felt", [(1e-4, FELT_Z), (TABLE_R, FELT_Z), (TABLE_R, FELT_TOP), (1e-4, FELT_TOP)], e, [m.FELT], n=64)
    kit.ring("ct rim", TABLE_R + .02, .012, e, m.BRASS, (0, 0, TABLE_Z + .002))


# ------------------------------------------------------------------ build
def _times(s):
    """The times of the beats, from the marks of story.py."""
    global LEN, LAUNCH, FLY, T_FAN, T_OPEN, T_CLOSE, T_SINK, PASS, CUTS, SWAP, T_SP, T_REWIND, T_MOSCOW, T_TILES, TILE_GAP, PATTERN
    M = s.marks; LEN = s.len
    LAUNCH = [M["first_hop"] + M["hop_gap"] * i for i in range(8)]; FLY = M["hop_air"]
    T_FAN = (M["fan_opens"], M["fan_opens"] + .6); T_OPEN = (M["mother_opens"], M["mother_opens"] + .7)
    c = max(M["mother_closes"], LAUNCH[7] + .3); T_CLOSE = (c, c + .4); T_SINK = (c + .3, c + .6)
    PASS = [M["ride_first"] + M["ride_gap"] * i for i in range(8)]
    CUTS = [round(T_SINK[1] + .05, 2), s.rows["ride"][1], s.rows["strength"][1]]
    SWAP = [(M["seoul_seat"], 2, "BF07"), (M["vienna_seat"], 4, "BF08"), (M["warsaw_seat"], 5, "BF09")]
    T_REWIND = M["rewind"]; T_SP = T_REWIND - 1.2; T_MOSCOW = T_REWIND + .5
    T_TILES, TILE_GAP = M["tiles"], M["tile_gap"]
    PATTERN = s.tables["tiles"]             # 1 Moscow placed better, 0 the same, -1 worse


def build(k):
    global KEYS
    _times(k.s)
    road_stage(k); m = kit.mats
    KEYS = own_keys()
    S.songs = [kit.actor("song " + NAMES[i], (XY[i][0], XY[i][1], 1.80), plate_at=(0, 0, 0), lsize=.075) for i in range(8)]

    # The large doll: the two halves of the long cut at 2.40, red and gold as Moscow, without the hat.
    from kit import dolls
    S.mother = kit.actor("mother", (MOTHER[0], MOTHER[1], 0), centre=(0, 0, 1.2))
    red, gold = m.mat("mother red", m.hexc("#C8102E"), 0, .25, 1), m.mat("mother gold", m.hexc("#E2B33C"), .6, .3, .5)
    for me, nm in ((dolls.BOT, "mother bot"), (dolls.TOP, "mother top")):
        c = me.copy(); c.materials.append(red); c.materials.append(m.WOOD); o = kit.mesh.obj(nm, c, S.mother.e)
        if nm == "mother top": S.mother_top = o
    kit.ring("mother band", .85, .012, S.mother.e, gold, (0, 0, .5))

    # The card table: a fan of six cards that opens. Each card is CARD_GAP above the one under it.
    g = S.table = kit.actor("card_table", (TABLE[0], TABLE[1], 0), port=(0, 0, TABLE_Z + .02))
    card_table(g.e)
    S.fan = [kit.mesh.obj(f"ct card {j}", kit.cards.small(c), g.e, loc=(0, -.05, FELT_TOP + CARD_T / 2 + CARD_GAP + (CARD_T + CARD_GAP) * j))
             for j, c in enumerate(["6H", "9S", "JD", "QC", "KH", "AS"])]

    # The strength table: a toy world of 4 seats at 3 times its size, three small New York dolls, the candidates, the ruler.
    S.world = WD.World(4, "strength_table"); kit.name("strength_table", S.world.e)
    S.marble = kit.hidden(kit.ball("strength marble", .012, S.world.e, m.BRASS))
    S.ny = [_city(1, f"small handwritten {j + 1}", SMALL, False) for j in range(3)]
    S.cand = {i: _city(i, "small " + NAMES[i], SMALL, False) for _, i, _ in SWAP}
    S.ruler = WD.Ruler(4, "ruler", ""); kit.name("ruler", S.ruler.e); kit.name("slider", S.ruler.bead)

    kit.own_plates("slider")

    # The pair table: St. Petersburg and Moscow at one toy world, and the rail of 12 tiles.
    S.pworld = WD.World(4, "pair_table"); kit.name("pair_table", S.pworld.e)
    S.pmarble = kit.hidden(kit.ball("pair marble", .012, S.pworld.e, m.BRASS))
    S.sp, S.mo = _city(6, "small octogen", SMALL, False), _city(7, "small fusion", SMALL, False)
    _rail()


def _rail():
    """STAND-IN for fusion.Rail at 40%: a wooden strip with 12 slots; a tile for each pair; the three legend swatches in front.
    The words of the legend are the plates of story.py (legend_gold, legend_cream, legend_black)."""
    m = kit.mats; a = S.rail = kit.actor("pair_rail", RAIL, centre=(0, 0, .05)); e = a.e
    kit.box("rail strip", RAIL_L, .16, .03, e, m.WOOD, (0, 0, 0), .006)
    gold, black = m.mat("tile gold", m.hexc("#E2B33C"), .7, .3, .4), m.mat("tile black", m.hexc("#141012"), 0, .3, 1)
    S.tiles = []
    for j, c in enumerate(PATTERN):
        x = -RAIL_L / 2 + .10 + j * .20
        kit.box(f"rail slot {j}", .13, .13, .003, e, m.INK, (x, 0, .033), 0)                  # 0.003 over the strip top
        t = kit.empty(f"tile {j}", e); t.location = (x, 0, .039)                                  # 0.003 over the slot
        if c == 0: kit.lathe(f"tile {j} disc", [(1e-4, 0), (.05, 0), (.05, .012), (1e-4, .012)], t, [m.CREAM], n=24)
        else: kit.box(f"tile {j} block", .11, .11, .06, t, gold if c > 0 else black, (0, 0, 0), .008)
        S.tiles.append(kit.hidden(t))
    S.legend = []
    for j, (name, mt) in enumerate((("legend_gold", gold), ("legend_cream", m.CREAM), ("legend_black", black))):
        lg = kit.actor(name, RAIL + Vector((-.70 + j * .70, -.34, 0)), plate_at=(.14, 0, .02), lsize=.05)
        kit.box(name + " swatch", .08, .08, .03, lg.e, mt, (0, 0, 0), .004)
        S.legend.append(lg)


# ------------------------------------------------------------------ pose
def hop(t, t0, frm, to, h, dur=None, grow=(1.0, 1.0)):
    """A hop: (place, squash, scale). Squash 0.92 before, an arc, squash 0.90 on landing (outb 0.18 s)."""
    dur = FLY if dur is None else dur
    u = kit.seg(t, t0, t0 + dur); p = Vector(frm).lerp(Vector(to), kit.sm(u))
    p.z = kit.lerp(frm[2], to[2], u) + 4 * h * u * (1 - u); sq = 1.0
    if t < t0: sq = 1 - .08 * kit.sm(kit.seg(t, t0 - .10, t0))
    elif t >= t0 + dur: sq = .90 + .10 * kit.outb(kit.seg(t, t0 + dur, t0 + dur + .18))
    return p, sq, kit.lerp(grow[0], grow[1], kit.sm(kit.seg(u, 0, .7)))


def face_yaw(p, c):
    """The yaw that turns the front (-y) of a thing at p toward the point c."""
    d = Vector(c) - Vector(p); return math.atan2(d.x, -d.y)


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
        rise = outb(seg(t, LAUNCH[i] + FLY - .3, LAUNCH[i] + FLY))
        if t < LAUNCH[i]: _set(d, land(i), YAW[i], show=False)
        else:
            p, sq, g = hop(t, LAUNCH[i], MOTHER_OUT, land_top(i), HOP_H, grow=(.45, 1.0))
            _road_doll(d, land(i), p, YAW[i], g, sq, rise)
            d.idle(t); d.gesture(t, PASS[i] + .2)
        post_pose(i, cam, rise, sm(seg(t, PASS[i], PASS[i] + .3)), t < CUTS[1])   # the rung plate: the ride only
        S.songs[i].put(rot=(0, 0, math.radians(az)))

    strength(t); pair(t)


def strength(t):
    """16 to 26 s: the toy table of four seats; three New York dolls; Seoul, Vienna and Warsaw take the fourth seat in turn."""
    seg = kit.seg
    on = CUTS[1] - 1.0 < t < CUTS[2] + .6
    S.world.put(STRENGTH, 0, WS, on); S.ruler.put(RULER, 0, RULER_S, on)
    for j, d in enumerate(S.ny):
        a = S.world.seat_angle(j + 1); p = STRENGTH + Vector((math.sin(a), -math.cos(a), 0)) * SEAT_R
        _set(d, p, face_yaw(p, STRENGTH), show=on)
    seat = SEAT0(STRENGTH); off = seat + Vector((-.95, -.10, 0)); cur = None
    for n, (t0, i, fid) in enumerate(SWAP):
        d = S.cand[i]; t1 = SWAP[n + 1][0] if n + 1 < len(SWAP) else 1e9
        if not on or t < t0 - .1 or t > t1 + .5: _set(d, off, 0, show=False); continue
        if t < t1: p, sq, _ = hop(t, t0, off, seat, .30, .5); cur = (t0, fid)
        else: p, sq, _ = hop(t, t1, seat, off + Vector((-.4, 0, 0)), .30, .5)
        _set(d, p, face_yaw(p, STRENGTH), 1.0, sq)
    if cur and on:
        t0 = cur[0]; S.world.deal(seg(t, t0 + .5, t0 + .9)); u = seg(t, t0 + .9, t0 + 1.9)
        if u > 0: S.marble.location = S.world.marble(u, 2 if cur[1] == "BF07" else 1); kit.vis(S.marble, True)
    # The slider: equal play first, then each candidate. Its plate shows the last slider plate of story.py (a city name, no number).
    names = [p.text for p in kit.s.plates if p.obj == "slider" and p.t <= t + 1e-6]
    v, frm, u = FACTS.F["BF06"].value, None, 1.0
    for n, (t0, _, fid) in enumerate(SWAP):
        if t >= t0 + 1.3: frm, v, u = v, FACTS.F[fid].value, seg(t, t0 + 1.3, t0 + 1.9)
    S.ruler.set(v, u, frm, digits=3); S.ruler.value.data.body = " "          # rev 2: the slider plate gives a name and no number
    S.ruler.label.data.body = names[-1] if names else " "
    S.ruler.plate.scale = (PLATE_S,) * 3 if names else (1e-3,) * 3          # no empty plate before the first name


def pair(t):
    """26 to 34 s: St. Petersburg plays a deal, the cards go back, Moscow plays the same deal from the same seat; 12 tiles drop."""
    seg, outb = kit.seg, kit.outb
    on = t > CUTS[2] - 1.0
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
        x = seg(t, T_TILES + TILE_GAP * j, T_TILES + TILE_GAP * (j + 1))
        if on and x > 0: o.location.z = .039 + .30 * (1 - outb(x)); kit.vis(o, True)
    for lg in S.legend: lg.put(show=on)
