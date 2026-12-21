"""B13 The transformer (STORYBOARD_BOTS.md lines 1224-1257, BP-G).

One early bot (nitro) was a small transformer. The game lies on the game table as 24 tiles (cards and marker words); the tiles slide
along the floor and up onto the token rail of the cabinet. The threads of attention grow in two layers, the gold thread lifts the answer
to the fan, and the reader doll plays it. The teacher (espresso) comes up: the reader copies it, and the win gauge stops at 40.4%.
Then the model turns into paper, the sheets fall into the crate and the lid closes.

The times come from the row of story.py (marks). The reader has no plinth, so its card rack is a rack of the citydolls form (M10)
at the reader's scale on two posts (_Rack).
Changes against the storyboard, for no collisions: the reader and the gauge turn into paper too (the reader cannot fit in the crate),
and the bench goes with the model, so that only the game table and the crate stay for B14.
The camera of 0 to 15 s is CAM below (wider at the start, close on the rail at 5 s, the fan in frame at 13.5 s); story.py keys take over at 15 s."""
import importlib
import math
from types import SimpleNamespace as NS

from mathutils import Vector

ID = "B13"

# Camera keys of 0 to 15 s (az, el, dist, target, mm). The change for story.py is in BP-G2's report.
CAM = [(0.0, -16, 24, 6.6, (-1.0, -0.1, 1.0), 34), (3.2, -16, 24, 6.6, (-1.0, -0.1, 1.0), 34), (4.6, -4, 14, 3.4, (-0.2, 0.15, 0.95), 36),
       (7.0, -4, 14, 3.4, (-0.2, 0.15, 0.95), 36), (8.2, -7, 24, 5.8, (0, 0.6, 1.75), 36), (15.0, 7, 24, 5.8, (0, 0.6, 1.75), 36)]


# ------------------------------------------------------------------ the fixed layout (storyboard table)
MODEL = Vector((0, .15, .70))           # the origin of the model and the bench: the middle of the bench top's front edge
TABLE = Vector((-2.40, -0.90, 0))
READER, READER_YAW = Vector((2.30, -0.40, 0)), -20
TEACHER, TEACHER_YAW = Vector((3.40, 0.50, 0)), -30
GAUGE = Vector((2.60, -1.30, 0.50))
CRATE = Vector((-3.40, -1.10, 0))
MAT = Vector((3.10, -0.45, 0))          # the felt mat where the reader and the teacher play
MAT_W, MAT_D, MAT_H = .56, .40, .012

# The game as tokens, in the order of the rail: CLS, the role and seat, HAND and its cards, TABLE and its card, HISTORY and its events.
TOKENS = ["CLS", "DEFENDER", "SEAT 2", "HAND", "9H", "7S", "QD", "KC", "AS", "TABLE", "8H", "HISTORY",
          "ATTACK", "6C", "COVER", "10C", "ATTACK", "7D", "COVER", "9D", "ATTACK", "JC", "COVER", "KD"]
FOCUS = (4, 10)                         # the thick threads: the 9 of hearts in the hand and the 8 of hearts that it must cover
ANSWER = "9H"
ROWS = [(.33, (0, 1, 2)), (.17, (3, 4, 5, 6, 7, 8)), (.01, (9, 10)), (-.15, (11, 12, 13, 14, 15, 16, 17)), (-.31, (18, 19, 20, 21, 22, 23))]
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
    T_L1, T_L2 = mk["attend1"], mk["attend2"]; T_FF1, T_FF2 = T_L1 + .5, T_L2 + .4
    T_GOLD = T_L2 + .7; T_GLOW = T_GOLD + .5; T_PLAY = mk["answer"] - .15            # the card lands at answer + 0.6
    T_TEACH, PAIRS = mk["teacher"], [mk["copies"] + 1.4 * n for n in range(3)]
    T_GAUGE = 17.0                                                                 # with NUM2
    T_SLACK, T_WAVE, T_LID = mk["slack"], mk["paper"], mk["lid"]
    T_STAMP = 24.9                                                                 # with the caption "the code is deleted"
    S.T = T
    S.cd = _kit_module("citydolls")
    w = T.pattern(kit.nrng("B13.attention"), focus=FOCUS)
    F = importlib.import_module("facts").F
    S.model = T.Model(TOKENS, ANSWER, F["BF82"].text, w, loc=MODEL)
    S.bench = T.Bench(loc=MODEL)
    S.table = T.GameTable(loc=TABLE)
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
    S.anchors = [A("token_rail", (-1.62, -.05, .12), size=.10), A("token_sign", (0, -.18, -.26), size=.10), A("threads", (-1.70, .10, 1.00), size=.10),
                 A("layer1", (-1.70, .10, .74), size=.10), A("layer2", (-1.70, .10, 1.29), size=.10)]
    k_ = S.model.answer_k; a = -T.FAN_A + 2 * T.FAN_A * k_ / (T.SLOTS - 1)
    slot = T.FAN_C + Vector((math.sin(a), 0, math.cos(a))) * T.FAN_R
    S.anchors.append(A("answer_slot", (slot.x - .45, slot.y - .1, slot.z + .14), size=.10))

    # the racks (STAND-IN for citydolls M10 at the reader's scale) and the played cards
    S.rack = _Rack("reader rack", READER, READER_YAW, HAND)
    S.trk = _Rack("teacher rack", TEACHER, TEACHER_YAW, TEACH, ghost=True)
    S.plays = []        # (rack, card index, start, mat spot, layer)
    S.plays.append((S.rack, 0, T_PLAY, (-.12, -.06, 0), 0))
    for n, t in enumerate(PAIRS):
        S.plays.append((S.trk, n, t, (-.10 + n * .11, .09, 0), 1 + 2 * n))
        S.plays.append((S.rack, 1 + n, t + .4, (.03 + n * .08, -.07, 0), 2 + 2 * n))

    # the paper: 40 sheets for the model, 4 for the bench, 4 for the reader and its rack, 2 for the gauge
    S.papers = shelf.Papers(kit.rng("B13.paper"), n=50)
    spots = [(part, MODEL + p) for part, p in S.model.paper_spots(40)]
    spots += [(5, MODEL + Vector((x, .3, -.1))) for x in (-1.2, -.4, .4, 1.2)]
    spots += [(6, READER + Vector((dx, -.2, z))) for dx, z in ((-.15, .9), (.15, .9), (-.15, .4), (.15, .4))]
    spots += [(7, GAUGE + Vector((x, -.05, .1))) for x in (-.3, .3)]
    S.spots = spots
    S.part_t = [T_WAVE + k * .24 for k in range(5)] + [T_WAVE + 1.25, T_WAVE + 1.4, T_WAVE + 1.55]      # when each part has gone
    falls = []
    for n, (part, p) in enumerate(spots):
        t0 = S.part_t[part] + .05 + (n % 5) * .06
        dur = 1.25 + .1 * (n % 3) + (.5 if part >= 6 else 0)
        falls.append((t0 + dur, n, t0, dur))
    S.falls = {}
    for rank, (land, n, t0, dur) in enumerate(sorted(falls)): S.falls[n] = (t0, dur, rank)     # the pile goes up in the order of landing


def _kit_module(name):
    try: return importlib.import_module("kit." + name)
    except ModuleNotFoundError as e:
        if e.name != "kit." + name: raise
        return None


# ================================================================== STAND-IN: the card rack (until citydolls gives M10)
class _Rack:
    """An arc of wood in front of a doll at the reader's scale (radius 0.50, 100 degrees), on two posts, with cards that stand in its slot
    and face the camera. play(i, t, t0, dst, layer) lifts card i 0.12, flies it on an arc of 0.3 in 0.5 s and lays it on the mat."""
    R, Z, PITCH = .50, .30, .19

    def __init__(self, key, loc, yaw, hand, ghost=None):
        m = kit.mats; self.a = kit.actor(key, loc, rot=(0, 0, math.radians(yaw))); e = self.a.e; self.hand = hand
        wood = m.mat(key + " wood", m.hexc("#B87A3C"), 0, .55, .2)
        self.alpha = None
        if ghost:
            wood.surface_render_method = "BLENDED"; self.alpha = wood.node_tree.nodes["Principled BSDF"].inputs["Alpha"]
        pts = [(self.R * math.sin(a), -self.R * math.cos(a), self.Z) for a in [math.radians(-50 + 100 * i / 20) for i in range(21)]]
        kit.mesh.obj(key + " rail", _tube(key + " rail", pts, .022), e, [wood])
        for a in (-45, 45):
            r = math.radians(a); kit.box(key + " post", .03, .03, self.Z - .02, e, wood, (self.R * math.sin(r), -self.R * math.cos(r), 0), .006)
        self.cards, self.rest = [], []
        n = len(hand)
        for i, c in enumerate(hand):
            a = (i - (n - 1) / 2) * self.PITCH / self.R
            root = kit.hidden(kit.empty(f"{key} c{i}", kit.RIG)); o = kit.mesh.obj(f"{key} card {c}", kit.cards.small(c), root)
            self.cards.append(root); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, 0, .232 / 2)      # stands up, face to -y
            self.rest.append((a, Vector((self.R * math.sin(a), -self.R * math.cos(a), self.Z + .012))))
        self.loc, self.yaw = Vector(loc), math.radians(yaw)

    def world(self, p):
        from mathutils import Matrix
        return self.loc + Matrix.Rotation(self.yaw, 3, "Z") @ Vector(p)

    def put(self, s=1.0, alpha=1.0):
        self.a.put(s=s)
        if self.alpha is not None: self.alpha.default_value = alpha

    def pose_card(self, i, t, t0, dst, layer, mat_top):
        """Card i: in the rack before t0; then up 0.12 (0.25 s), an arc of 0.3 (0.5 s) to dst on the mat, where it lies flat on its layer."""
        r = self.cards[i]; a, p = self.rest[i]; base = self.world(p)
        up = kit.sm(kit.seg(t, t0, t0 + .25)); u = kit.seg(t, t0 + .25, t0 + .75)
        flat_z = mat_top + .003 + .003 * (layer + 1)
        end = Vector(dst) + Vector((0, 0, flat_z))
        if u <= 0:
            r.location = base + Vector((0, 0, .12 * up)); r.rotation_euler = (0, 0, self.yaw + a); return
        k = kit.sm(u); top = base + Vector((0, 0, .12))
        # the card's root is its bottom edge while it stands; it ends flat with its middle at end
        r.location = top.lerp(end - Vector((0, .116, 0)), k) + Vector((0, 0, .30 * kit.bump(u)))
        r.rotation_euler = (-math.pi / 2 * k, 0, (self.yaw + a) * (1 - k))


def _tube(name, pts, r):
    from kit.transformer import tube_mesh
    return tube_mesh(name, pts, r)


# ================================================================== the pose
def pose(t):
    seg, sm, outb, bump, lerp = kit.seg, kit.sm, kit.outb, kit.bump, kit.lerp
    T = S.T; M = S.model
    kit.stage(t, show=False, past=False)

    # ---- the paper wave: shares gone of the model parts (top first), then the bench, the reader, the gauge
    gone = M.vanish(seg(t, T_WAVE, T_WAVE + 1.2))
    extra = [sm(seg(t, S.part_t[p] - .3, S.part_t[p])) for p in (5, 6, 7)]
    gone_all = list(gone) + extra
    M.put(); M.lamps_on(1.0 - gone[0])
    if extra[0] < 1: S.bench.put(s=max(1e-3, 1 - extra[0]))
    S.table.put()
    S.crate.put()

    # ---- the tiles: on their spots, on their ways, then on the rail
    for i, way in S.ways:
        d = SPEED * (t - S.leave[i]) if t > S.leave[i] else 0.0
        M.put_token(i, way, d)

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
    if s_r > 1e-3:
        tilt = max([kit.span(t, t0 - .2, t0 + .3, .2, .2) for r, i, t0, *_ in S.plays if r is S.rack] + [0])
        S.reader.put(s=s_r); S.reader.lean(tilt); S.rack.put(s=s_r); S.mat.put(s=s_r)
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
            rack.pose_card(i, t, t0, MAT + Vector(dst), layer, S.mat_top)
            if landed: root.scale = (s_r, s_r, s_r)
    s_g = 1 - extra[2]
    if s_g > 1e-3:
        S.gauge.put(s=s_g); S.gauge.set(lerp(0, .404, sm(seg(t, T_GAUGE, T_GAUGE + .8))) if t >= T_GAUGE else 0)

    # ---- plate anchors: they go with the model
    for a in S.anchors:
        if gone[1] < .5: a.put()

    # ---- the camera of 0 to 15 s (story.py keys after it)
    if t < CAM[-1][0]: kit.look(*kit.keyed(t, CAM))

    # ---- the sheets fall into the crate; the stencil stamps; the lid closes
    S.papers.show(t >= T_WAVE)
    for n, (part, p) in enumerate(S.spots):
        t0, dur, rank = S.falls[n]
        S.papers.sheet(n, p, S.crate.mouth(rank, len(S.spots)), gone_all[part], seg(t, t0, t0 + dur))
    S.crate.lid(1 - outb(seg(t, T_LID, T_LID + .5)))
    S.crate.stencil(0, outb(seg(t, T_STAMP, T_STAMP + .25)) if t >= T_STAMP else -1)
