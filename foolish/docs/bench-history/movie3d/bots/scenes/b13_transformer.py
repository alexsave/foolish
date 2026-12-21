"""B13 The transformer (STORYBOARD_BOTS.md lines 1224-1257, BP-G).

One early bot (nitro) was a small transformer. The game lies on the game table as 24 tiles (cards and marker words); the tiles slide
along the floor and up onto the token rail of the cabinet. The threads of attention grow in two layers, the gold thread lifts the answer
to the fan, and the reader doll plays it. The teacher (espresso) comes up: the reader copies it, and the win gauge stops at 40.4%.
Then the model turns into paper, the sheets fall into the crate and the lid closes.

Until WP0's story.py has the row B13, _row() gives the times, the camera keys and the words of the storyboard (with the caption
changes of handoff/WP0a.md). Until BP-A's kit/citydolls.py gives the card rack (M10), _Rack is a stand-in of the same form.
Changes against the storyboard, for no collisions: the reader and the gauge turn into paper too (the reader cannot fit in the crate),
the bench goes with the model, so that only the game table and the crate stay for B14."""
import importlib
import math
import sys
from types import SimpleNamespace as NS

from mathutils import Vector

ID = "B13"
LEN = 28.0


def _say(src):
    """{BFxx} is the text of a fact, {BFxx:n} its number without the unit."""
    import re
    import facts
    return re.sub(r"\{(BF[\w.]+?)(:n)?\}", lambda m: facts.F[m.group(1)].num if m.group(2) else facts.F[m.group(1)].text, src)


def _row():
    """The row of the storyboard, used only while story.py has no row B13."""
    T = lambda zone, t0, t1, s, label=None: NS(zone=zone, t0=t0, t1=t1, text=_say(s), label=label and _say(label), roll=None, colour=None, src=s)
    A = (-12, 22, 4.6, (-0.7, 0.2, 0.8), 36)
    O = (0, 0.6, 1.5)
    TEACH = (12, 24, 6.0, (2.6, -0.2, 0.7), 34)
    CRATE = (-10, 24, 6.4, (-1.6, -0.4, 0.6), 34)
    keys = [(0, *A), (7.0, *A), (8.0, -7, 26, 5.2, O, 36), (15.0, 7, 26, 5.2, O, 36), (16.0, *TEACH), (21.0, *TEACH), (22.0, *CRATE), (LEN, *CRATE)]
    texts = [T("TAG", 0, 21, "nitro"), T("DATE", 0, 21, "{BF80.date}"), T("TITLE", 0, 4, "The transformer"),
             T("CAP", .6, 3.6, "An early bot was a neural network: a small transformer."),
             T("CAP", 4.2, 7.6, "It read the game as a row of tokens: cards and markers."),
             T("CAP", 7.9, 11.6, "Each position looks at each other position. That is attention."),
             T("CAP", 11.9, 14.8, "Two layers, two heads. One card comes out."),
             T("NUM1", 11.6, 15.0, "{BF82:n}", "parameters"),
             T("CAP", 15.2, 20.8, "It learned by copying another bot over {BF86.games:n} games."),
             T("NUM2", 17.0, 21.0, "{BF87.espresso}", "wins against its teacher, heads-up"),
             T("NOTE", 17.0, 21.0, "{BF87.random} against the dice bot"),
             T("DATE", 21, LEN, "{BF88.date}"),
             T("CAP", 21.2, 24.6, "It stayed below the handwritten rules. Search did better."),
             T("CAP", 24.9, LEN, "{BF88.date}: the code is deleted. {BF88.lines}.")]
    P = lambda t, obj, s: NS(t=t, obj=obj, text=_say(s), src=s)
    plates = [P(.6, "token_rail", "tokens"), P(4.2, "token_sign", "up to {BF83.length} of {BF83.kinds}"),
              P(7.9, "threads", "attention"), P(7.9, "layer1", "layer 1"), P(11.9, "layer2", "layer 2"), P(12.2, "answer_slot", "the answer"),
              P(15.2, "teacher", "the teacher: espresso")]
    plates += [P(21.0, o, "") for o in ("token_rail", "token_sign", "threads", "layer1", "layer2", "answer_slot", "teacher")]
    return NS(id=ID, title="The transformer", k=None, t0=0.0, len=LEN, start=("black",), end=("rest", "CRATE"), keys=keys, texts=texts, plates=plates,
              hops=[], demo=[], hero=None, studs={}, marks={}, card=None, rail=None, doll=None, air="grey-blue", leads=[], tables={}, cuts=[],
              see=[NS(t=5.0, obj="transformer"), NS(t=13.5, obj="answer_slot"), NS(t=25.0, obj="crate")], sounds=[])


def _story():
    """story.py, or None while it does not import (WP0 writes it now)."""
    try: return importlib.import_module("story")
    except Exception: return None


_S = _story()
if _S is None or not any(getattr(s, "id", None) == ID for s in _S.SCENES):
    ROW = _row()
    if _S is None:      # STAND-IN: the driver imports story; until it imports, give it a module with no scenes
        sys.modules["story"] = NS(SCENES=[], OBJECTS={}, DIP=.4, HANDOVER=(0, 26, 6.0, (0, -0.2, 0.8), 34), REST={}, FUSION_WORDS={})


# ------------------------------------------------------------------ the fixed layout (storyboard table)
MODEL = Vector((0, .15, .70))           # the origin of the model and the bench: the middle of the bench top's front edge
TABLE = Vector((-2.40, -0.90, 0))
READER, READER_YAW = Vector((2.30, -0.40, 0)), -20
TEACHER, TEACHER_YAW = Vector((3.40, 0.50, 0)), -30
GAUGE = Vector((2.60, -1.30, 0.50))
CRATE = Vector((-3.40, -1.10, 0))
MAT = Vector((2.98, -0.80, 0))          # the felt mat where the reader and the teacher play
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

# Times
T0, GAP, SPEED = .50, .23, 4.5          # the tiles leave the table edge GAP s apart, at SPEED m/s
T_L1, T_FF1 = 7.2, 7.7                  # layer 1 threads grow (0.5 s); its beads pass their rings
T_L2, T_FF2 = 11.0, 11.4
T_GOLD, T_GLOW = 11.5, 12.0             # the gold thread rises (0.5 s), the slot glows
T_PLAY = 12.3                           # the reader plays the answer
T_TEACH = 15.0                          # the teacher's light comes up
PAIRS = [16.0, 17.4, 18.8]              # the teacher plays; the reader copies 0.4 s later
T_GAUGE = 17.0
T_SLACK, T_WAVE = 21.0, 21.6            # the threads go slack; the paper wave over the model parts (1.2 s)
T_LID, T_STAMP = 26.2, 24.9


class Stage:
    """All objects of B13. Made once in build()."""


def _model_pt(p):
    """A world point in the model frame."""
    return Vector(p) - MODEL


def build(k):
    global kit, S
    kit = k; S = Stage(); m = kit.mats
    from kit import shelf, transformer as T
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
    S.crate = shelf.Crate(loc=CRATE, stencils=[_say("{BF88.date}\n{BF88.commit}")])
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
    S.anchors = [A("token_rail", (-1.55, -.05, .10)), A("token_sign", (0, -.16, -.24), size=.08), A("threads", (-1.62, .10, 1.00)),
                 A("layer1", (-1.62, .10, .74)), A("layer2", (-1.62, .10, 1.29))]
    k_ = S.model.answer_k; a = -T.FAN_A + 2 * T.FAN_A * k_ / (T.SLOTS - 1)
    slot = T.FAN_C + Vector((math.sin(a), 0, math.cos(a))) * T.FAN_R
    S.anchors.append(A("answer_slot", (slot.x - .42, slot.y - .1, slot.z + .12)))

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

    # ---- plate anchors
    for a in S.anchors: a.put()

    # ---- the sheets fall into the crate; the stencil stamps; the lid closes
    S.papers.show(t >= T_WAVE)
    for n, (part, p) in enumerate(S.spots):
        t0, dur, rank = S.falls[n]
        S.papers.sheet(n, p, S.crate.mouth(rank, len(S.spots)), gone_all[part], seg(t, t0, t0 + dur))
    S.crate.lid(1 - outb(seg(t, T_LID, T_LID + .5)))
    S.crate.stencil(0, outb(seg(t, T_STAMP, T_STAMP + .25)) if t >= T_STAMP else -1)
