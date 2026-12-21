"""B13 The transformer (STORYBOARD_BOTS.md rev 2, lines 1482-1549; the model sheet M19 at 599-620; BP-G).

One early bot (nitro) was a small transformer. The game lies on the game table as 24 tiles (cards and marker words); the tiles slide
along the floor and up onto the token rail of the cabinet. The threads of attention grow in two layers, the gold thread lifts the answer
to the fan, and the reader doll plays it. The teacher (espresso) comes up: the reader copies it, and the win gauge stops at 40.4%.
Then the model turns into paper, the sheets fall into the crate and the lid closes.

The times come from the row of story.py (marks). The racks are shelf.Rack (the citydolls form M10 at the reader's scale).
The thread pattern is transformer.PATTERN, a fixed drawing; the shape plate on the roof says so for the whole scene.
At the end the reader waddles along a lane in front of the game table and hops into the crate; it packs down to 0.35 on the hop
(a 1.20 doll does not fit a 0.50 crate), as the trial doll of B14a to B14n does. Its rack, the mat and the gauge turn into paper,
and the bench goes with the model, so that only the game table and the crate stay for B14.
The camera is CAM below (wider at the start, close on the rail at 5 s, the fan in frame at 13.5 s, KW from 22.2 s); the patch
handoff/patches/BP-G4_story_b13_keys.patch puts these keys into story.py, then CAM goes.
The border to B14a is the trial stage (shelf.TrialStage, film manager 3): when the bench has gone, the game table rolls to (0, 0),
and after the lid the grey dolls, the name board and the research shelf of B14a grow in, so the last frame is B14a's first frame."""
import importlib
import math
from types import SimpleNamespace as NS

from mathutils import Vector

ID = "B13"

# Camera keys (az, el, dist, target, mm); the last key is shelf.KW, the first key of the trial stage.
KW = (-10, 24, 6.4, (0, -0.2, 0.7), 34)
CRATE_KEY = (-10, 24, 6.4, (-1.6, -0.4, 0.6), 34)       # story.py CRATE: the sheets fly into the crate
CAM = [(0.0, -16, 24, 6.6, (-1.0, -0.1, 1.0), 34), (3.2, -16, 24, 6.6, (-1.0, -0.1, 1.0), 34), (4.6, -6, 10, 4.4, (-0.2, 0.15, 1.5), 36),
       (7.0, -6, 10, 4.4, (-0.2, 0.15, 1.5), 36), (8.2, -7, 22, 6.4, (0, 0.6, 1.85), 36), (15.0, 7, 22, 6.4, (0, 0.6, 1.85), 36),
       (16.0, 12, 24, 6.0, (2.6, -0.2, 0.7), 34), (21.0, 12, 24, 6.0, (2.6, -0.2, 0.7), 34), (22.2, *CRATE_KEY), (26.4, *CRATE_KEY)]
# then build() adds the first key of the next scene at 27.4 and at 28.0, so the last frame rests on it


# ------------------------------------------------------------------ the fixed layout (storyboard table)
MODEL = Vector((0, .15, .70))           # the origin of the model and the bench: the middle of the bench top's front edge
TABLE = Vector((-2.40, -0.90, 0))       # until T_ROLL; then it rolls to the trial table's place (0, 0)
NEXT = "B14a"                           # the next scene: its trial stage is the last frame
NEXT_SEATS = 3                          # its seats (scenes/b14a_one_card.py: shelf.stage(..., seats=3, ...))
READER, READER_YAW = Vector((2.30, -0.40, 0)), -20
TEACHER, TEACHER_YAW = Vector((3.40, 0.50, 0)), -30
GAUGE = Vector((1.45, -1.25, 0.50))     # clear of the rack and the mat
CRATE = Vector((-3.40, -1.10, 0))
MAT = Vector((3.10, -0.45, 0))          # the felt mat where the reader and the teacher play
MAT_W, MAT_D, MAT_H = .56, .40, .012

# The game as tokens, in the order of the rail (transformer.WORDS, TRUMP_AT, TABLE_AT): CLS; the role; HAND and 5 cards; TRUMP and its card;
# TABLE and 2 cards (an attack of 9C covered by 10C, so the attacker may add the 9H); SIZES and 2 size tiles; HISTORY and 7 events.
TOKENS = ["CLS", "ATTACK", "HAND", "9H", "7S", "QD", "KC", "AS", "TRUMP", "JD", "TABLE", "9C", "10C",
          "SIZES", "6 CARDS", "4 CARDS", "HISTORY", "SEAT 2", "ATTACK", "COVER", "PICK UP", "SEAT 1", "ATTACK", "COVER"]
ANSWER = "9H"
ROWS = [(.33, (0, 1, 2)), (.17, (3, 4, 5, 6, 7)), (.01, (8, 9, 10, 11, 12)), (-.15, (13, 14, 15, 16)), (-.31, (17, 18, 19, 20, 21, 22, 23))]
LANE = [Vector((2.40, 1.20, 0)), Vector((-2.90, 1.20, 0))]        # the reader's way to the crate: behind the place of the bench (gone at 23.05; the reader is there after 23.5)
HAND = ["9H", "7S", "QD", "KC", "AS"]   # the reader's rack
TEACH = ["7H", "QC", "KH"]              # the teacher's rack; each one is copied by the reader with the same rank
COPY = ["7S", "QD", "KC"]

# Times: the marks of the row, read in build()
SPEED = 5.0                             # the tiles leave the table edge `token_gap` s apart, at SPEED m/s
MAT_SPOTS = None


class Stage:
    """All objects of B13. Made once in build()."""


def _model_pt(p):
    """A world point in the model frame."""
    return Vector(p) - MODEL


def build(k):
    global kit, S
    kit = k; S = Stage(); m = kit.mats
    from kit import shelf, transformer as T
    global T0, GAP, T_L1, T_FF1, T_L2, T_FF2, T_GOLD, T_GLOW, T_PLAY, T_TEACH, PAIRS, T_GAUGE, T_SLACK, T_WAVE, T_LID, T_STAMP
    mk = kit.s.marks
    T0, GAP = mk["tokens"], mk["token_gap"]
    T_L1, T_L2 = mk["attend1"], mk["attend2"]; T_FF1, T_FF2 = mk.get("ring1", T_L1 + .5), T_L2 + .4
    T_GOLD = T_L2 + .7; T_GLOW = T_GOLD + .5; T_PLAY = mk.get("play", mk["answer"] + .6) - .75            # the card lands at answer + 0.6
    T_TEACH, PAIRS = mk["teacher"], [mk["copies"] + mk.get("copy_gap", 1.4) * n for n in range(3)]
    T_GAUGE = 17.0                                                                 # with NUM2
    T_SLACK, T_WAVE, T_LID = mk["slack"], mk["paper"], mk["lid"]
    T_STAMP = 24.9                                                                 # with the caption "the code is deleted"
    global T_ROLL, T_GROW
    T_ROLL = T_WAVE + 1.9                   # the bench has gone (T_WAVE + 1.75)
    T_GROW = T_LID - .3                     # the last sheet is down (26.0) and the reader is over the crate
    S.T = T
    S.cd = _kit_module("citydolls")
    F = importlib.import_module("facts").F
    S.model = T.Model(TOKENS, ANSWER, F["BF82"].text, None, loc=MODEL)      # the shape plate is the row's plate "shape_plate"
    S.bench = T.Bench(loc=MODEL)
    S.table = T.GameTable(loc=TABLE, seats=NEXT_SEATS)
    S.trial = shelf.stage(kit, NEXT, seats=NEXT_SEATS, word=_next_board()[0], date=_next_board()[1])      # only its grey dolls, board and shelf show
    S.reader = T.Reader(loc=READER, yaw=math.radians(READER_YAW), paint=T.painted("reader paint", "plain_reader.png"))
    S.teacher = T.Teacher(loc=TEACHER, yaw=math.radians(TEACHER_YAW))
    S.gauge = T.Gauge(key="win_ruler", loc=GAUGE)
    for x in (-.5, .5): kit.box("gauge post", .03, .03, GAUGE.z - .06, S.gauge.e, m.BRASS, (x, .02, -GAUGE.z), .006)
    S.crate = shelf.Crate(loc=CRATE, stencils=[F["BF88.date"].text])
    S.mat = kit.actor("play mat", MAT)
    kit.box("mat felt", MAT_W, MAT_D, MAT_H, S.mat.e, m.FELT, (0, 0, .002), .004)
    S.mat_top = MAT_H + .002

    # the ways of the tiles: from their spots on the table to the rail
    lane_x0 = T.x_of(0) - .30
    toward = (Vector((MODEL.x + lane_x0, MODEL.y + T.LANE_Y, 0)) - TABLE).normalized()
    top = Vector((0, 0, S.table.top_z))
    edge, out = TABLE + toward * (S.table.r - .10) + top, TABLE + toward * (S.table.r + .16) + top
    S.ways, S.leave = [], []
    for y, idx in ROWS:
        for c, i in enumerate(idx):
            spot = TABLE + Vector(((c - (len(idx) - 1) / 2) * .095, y, 0)) + top
            way = T.Way(i, _model_pt(spot), _model_pt(edge), _model_pt(out), lane_x0)
            S.ways.append((i, way))
    S.ways.sort()
    for i, way in S.ways: S.leave.append(T0 + i * GAP - way.edge_d / SPEED)     # the time that tile i leaves its spot

    # plate anchors (story.py plates name them)
    A = lambda key, p, at=(0, 0, 0), size=.07: kit.actor(key, MODEL + Vector(p), plate_at=at, lsize=size)
    S.anchors = [A("token_rail", (-1.62, -.05, .12), size=.15), A("token_sign", (0, -.18, -.26), size=.15),
                 A("layer1", (-1.70, .10, .74), size=.15), A("layer2", (-1.70, .10, 1.29), size=.15),
                 A("head1", (1.95, .10, 1.46), size=.12), A("head2", (1.95, .10, 1.15), size=.12), A("feed_forward", (1.95, .10, .84), size=.12),
                 A("shape_plate", (0, -.03, 1.71), size=.10)]
    for h, key in enumerate(("head1", "head2")):           # a short bar in the colour of the head's threads, at the left of its plate
        e = next(x for x in S.anchors if x.key == key).e
        kit.box(f"{key} colour", .09, .014, .014, e, S.model.heads[h], (-.30, 0, -.007), .004)
    k_ = S.model.answer_k; a = -T.FAN_A + 2 * T.FAN_A * k_ / (T.SLOTS - 1)
    slot = T.FAN_C + Vector((math.sin(a), 0, math.cos(a))) * T.FAN_R
    S.anchors.append(A("answer_slot", (slot.x - .30, slot.y - .1, slot.z + .24), size=.15))
    kit.name("threads", S.model.threads[0][72 + 3 * 23].e)     # the long head 2 thread from the last bead of layer 1 to the trump card (MUST_SEE at 10 s)

    # the racks (STAND-IN for citydolls M10 at the reader's scale) and the played cards
    S.rack = shelf.Rack("reader rack", READER, math.radians(READER_YAW), HAND)
    S.trk = shelf.Rack("teacher rack", TEACHER, math.radians(TEACHER_YAW), TEACH, ghost=True)
    S.plays = []        # (rack, card index, start, mat spot, layer)
    S.plays.append((S.rack, 0, T_PLAY, (-.12, -.06, 0), 0))
    for n, t in enumerate(PAIRS):
        S.plays.append((S.trk, n, t, (-.10 + n * .11, .09, 0), 1 + 2 * n))
        S.plays.append((S.rack, 1 + n, t + .4, (.03 + n * .08, -.07, 0), 2 + 2 * n))

    # the reader's walk: from its spot to the lane, along the lane, then the hop into the crate
    T_WALK = T_WAVE + .45; S.walk = [READER, LANE[0], LANE[1]]
    lens = [(S.walk[k + 1] - S.walk[k]).length for k in range(2)]
    S.walk_t = (T_WALK, T_LID - 1.0)                           # about 2 m/s: it waddles while the sheets fall
    S.walk_len = lens
    S.hop = (S.walk_t[1], S.walk_t[1] + .95)                   # a long hop (2.4 m); the lid starts at the mark "lid"
    if CAM[-1][0] < 27: CAM.extend([(27.4, *_next_key()), (kit.s.len, *_next_key())])

    # the paper: 40 sheets for the model, 4 for the bench, 4 for the rack and the mat, 2 for the gauge
    S.papers = shelf.Papers(kit.rng("B13.paper"), n=50, big=1.35)
    spots = [(part, MODEL + p) for part, p in S.model.paper_spots(40)]
    spots += [(5, MODEL + Vector((x, .3, -.1))) for x in (-1.2, -.4, .4, 1.2)]
    spots += [(6, READER + Vector((dx, -.45, z))) for dx, z in ((-.25, .35), (.25, .35), (.55, .15), (.85, .15))]
    spots += [(7, GAUGE + Vector((x, -.05, .1))) for x in (-.3, .3)]
    S.spots = spots
    S.part_t = [T_WAVE + k * .36 for k in range(5)] + [T_WAVE + 1.75, T_WAVE + .15, T_WAVE + .30]      # the rack and the gauge go first: the reader walks through their places
    falls = []
    for n, (part, p) in enumerate(spots):
        t0 = S.part_t[part] + .05 + (n % 7) * .06
        dur = 2.3                                   # one length for all, so a later sheet stays over an earlier one on the drop; many in the air at 25.0 s; all down (26.26) before the reader drops into the crate (26.27)
        falls.append((t0 + dur, n, t0, dur))
    S.falls = {}
    for rank, (land, n, t0, dur) in enumerate(sorted(falls)): S.falls[n] = (t0, dur, rank)     # the pile goes up in the order of landing


def _next(cache={}):
    """The module of the next scene (its file in this folder), loaded once."""
    if not cache:
        import glob, importlib.util, os
        f = glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), NEXT.lower() + "_*.py"))[0]
        sp = importlib.util.spec_from_file_location("next_scene", f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
        cache["m"] = m
    return cache["m"]


def _next_row():
    """The row of the next scene as it renders: its stand-in ROW while story.py has no captions for it, else the story row."""
    return getattr(_next(), "ROW", None) or importlib.import_module("story").scene(NEXT)


def _next_board():
    """(word, date) of the name board of the next scene: its row's table "board", else its BOARD."""
    return (getattr(_next_row(), "tables", None) or {}).get("board") or _next().BOARD


def _next_key():
    """The first camera key of the next scene (az, el, dist, target, mm): B13 ends on it."""
    return tuple(_next_row().keys[0])[1:6]


def _kit_module(name):
    try: return importlib.import_module("kit." + name)
    except ModuleNotFoundError as e:
        if e.name != "kit." + name: raise
        return None


# ================================================================== the pose
def _reader(t):
    """The reader: on its spot; then it waddles along S.walk (a sway of 6 degrees, a bob of 3 cm, 2.4 steps a metre) and faces its way;
    then it hops into the crate: up to 0.9, over the crate at that height, straight down through the open top, packing to 0.35."""
    sm = kit.sm; seg = kit.seg
    if t < S.walk_t[0]: S.reader.put(); return
    if t >= S.hop[1]: kit.vis(S.reader.e, False); return
    if t < S.hop[0]:
        L = sum(S.walk_len); d = L * sm(seg(t, *S.walk_t)); k = 0 if d < S.walk_len[0] else 1
        a, b = S.walk[k], S.walk[k + 1]; f = (d - (S.walk_len[0] if k else 0)) / S.walk_len[k]
        p = a.lerp(b, min(1.0, f)); ph = 2.4 * d * math.pi
        p.z = .03 * abs(math.sin(ph)); yaw = math.atan2(-(b - a).x, (b - a).y) + math.pi
        S.reader.put(p, rot=(0, math.radians(6) * math.sin(ph), yaw)); return
    u = seg(t, *S.hop); a = S.walk[-1]; c = CRATE + Vector((0, 0, .06))
    p = a.lerp(c, sm(seg(u, 0, .7))) + Vector((0, 0, .9 * sm(seg(u, 0, .35)) - .9 * sm(seg(u, .7, 1))))
    S.reader.put(p, s=kit.lerp(1, .35, sm(seg(u, 0, .6))), rot=(0, 0, -math.pi / 2))


def pose(t):
    seg, sm, outb, bump, lerp = kit.seg, kit.sm, kit.outb, kit.bump, kit.lerp
    T = S.T; M = S.model
    kit.stage(t, show=False, past=False, **kit.world.air_kw(kit.s.air, t))      # the air of the row, as the trial scenes set it

    # ---- the paper wave: shares gone of the model parts (top first), then the bench, the reader, the gauge
    gone = M.vanish(seg(t, T_WAVE, T_WAVE + 1.8))
    extra = [sm(seg(t, S.part_t[p] - .3, S.part_t[p])) for p in (5, 6, 7)]
    gone_all = list(gone) + extra
    M.put(); M.lamps_on(1.0 - gone[0])
    if extra[0] < 1: S.bench.put(s=max(1e-3, 1 - extra[0]))
    S.table.put(TABLE.lerp(Vector((0, 0, 0)), sm(seg(t, T_ROLL, T_ROLL + 1.5))))
    S.crate.put()
    g = outb(seg(t, T_GROW, T_GROW + .6))                   # the trial stage of the next scene grows in
    if g > 1e-3:
        for o in S.trial.opponents: o.put(s=g)
        S.trial.board.put(s=g); S.trial.shelf.put(s=g)

    # ---- the tiles: on their spots, on their ways, then on the rail
    for i, way in S.ways:
        d = SPEED * (t - S.leave[i]) if t > S.leave[i] else 0.0
        M.put_token(i, way, d)
        M.place_light(i, seg(t, S.leave[i] + way.L / SPEED, S.leave[i] + way.L / SPEED + .2))      # its place number lights as it lands

    # ---- attention: layer 1, then layer 2; the threads go slack at T_SLACK
    slack = seg(t, T_SLACK, T_SLACK + .6)
    M.attend(1, seg(t, T_L1, T_L1 + .5), slack)
    M.attend(2, seg(t, T_L2, T_L2 + .5), slack)
    M.ff_wave(1, t, T_FF1)
    M.ff_wave(2, t, T_FF2)
    M.answer_glow(seg(t, T_GOLD, T_GOLD + .5) * (1 - slack), seg(t, T_GLOW, T_GLOW + .3) * (1 - slack))

    # ---- the reader, its rack and the mat; the teacher with its rack. A card that lies on the mat goes with the mat.
    s_r = 1 - extra[1]
    light = sm(seg(t, T_TEACH, T_TEACH + .8)) * (1 - sm(seg(t, T_SLACK, T_SLACK + .6)))
    _reader(t)
    if s_r > 1e-3:
        if t < S.walk_t[0]:
            S.reader.lean(max([kit.span(t, t0 - .2, t0 + .3, .2, .2) for r, i, t0, *_ in S.plays if r is S.rack] + [0]))
        S.rack.put(s=s_r); S.mat.put(s=s_r)
    if light > 1e-3:
        S.teacher.put(); S.teacher.light(light); S.trk.put(alpha=.45 * light)
    for rack, on in ((S.rack, s_r > 1e-3), (S.trk, light > .3)):
        for i, root in enumerate(rack.cards):
            play = next(((t0, dst, layer) for r, j, t0, dst, layer in S.plays if r is rack and j == i), None)
            landed = play is not None and t >= play[0] + .75
            show = s_r > 1e-3 and (landed or on)
            kit.vis(root, show)
            if not show: continue
            t0, dst, layer = play or (1e9, (0, 0, 0), 0)
            rack.pose_card(i, t, t0, MAT + Vector(dst) + Vector((0, 0, S.mat_top)), layer)
            if landed: root.scale = (s_r, s_r, s_r)
    s_g = 1 - extra[2]
    if s_g > 1e-3:
        S.gauge.put(s=s_g); S.gauge.set(lerp(0, .404, sm(seg(t, T_GAUGE, T_GAUGE + .8))) if t >= T_GAUGE else 0)

    # ---- plate anchors: they go with the model
    for a in S.anchors:
        if gone[1] < .5: a.put()

    # ---- the camera of 0 to 15 s (story.py keys after it)
    kit.look(*kit.keyed(t, CAM))

    # ---- the sheets fall into the crate; the stencil stamps; the lid closes
    S.papers.show(t >= T_WAVE)
    for n, (part, p) in enumerate(S.spots):
        t0, dur, rank = S.falls[n]
        S.papers.sheet(n, p, S.crate.mouth(rank, len(S.spots)), gone_all[part], seg(t, t0, t0 + dur), lift=.012 * rank)
    S.crate.lid(1 - outb(seg(t, T_LID, T_LID + .5)))
    S.crate.stencil(0, outb(seg(t, T_STAMP, T_STAMP + .25)) if t >= T_STAMP else -1)
