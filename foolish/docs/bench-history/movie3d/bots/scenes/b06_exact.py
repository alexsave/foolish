"""B06 The exact end (STORYBOARD_BOTS.md lines 1014-1044, BP-D2).

Two players are left and the deck is empty. The other hand is known: five cards in the notebook fly to the five card backs of the opponent
and each back turns face up. St. Petersburg's exact solver then tries each move and each reply to the end: the double clock counts and the
wire tree grows level by level. The branches that lose turn dark and fold from the leaves back to the root; one gold path stays and glows.
The first card of the gold path slides to the table in a straight line, the clock stops and the tree folds into the table.

Until story.py has the row B06, ROW below gives the times, the camera keys and the words (storyboard plus the WP0a caption changes).
Until kit/citydolls.py is in the tree, gametable.city() gives a STAND-IN doll."""
import importlib
import math
from types import SimpleNamespace as NS

from mathutils import Vector

import facts

ID = "B06"
LEN = 22.0
F = facts.F


def _key(*a): return a
def _text(zone, t0, t1, s, label=None): return NS(zone=zone, t0=t0, t1=t1, text=s, label=label, roll=None, colour=None)
def _plate(t, obj, s): return NS(t=t, obj=obj, text=s)


HANDOVER = (0, 26, 6.0, (0, -0.2, 0.8), 34)


def _row():
    """The row of the storyboard, used only while story.py has no row B06."""
    A = (0, 28, 6.0, (0, -1.0, 0.7), 34)
    A2 = (0, 28, 5.64, (0, -1.0, 0.7), 34)               # the 6% push of the hold
    Bk = (10, 30, 6.6, (0.3, -1.0, 1.2), 32)
    Bk2 = (20, 30, 6.6, (0.3, -1.0, 1.2), 32)            # the slow orbit of 10 degrees
    C = (0, 26, 6.4, (-0.4, -0.6, 0.8), 34)
    keys = [_key(0, *HANDOVER), _key(3.5, *A), _key(7.0, *A2), _key(8.0, *Bk), _key(15.0, *Bk2), _key(16.0, *C), _key(21.4, *HANDOVER),
            _key(LEN, *HANDOVER)]
    texts = [_text("TAG", 0, LEN, "St. Petersburg"), _text("DATE", 0, LEN, F["BF41"].text), _text("TITLE", 0, 3.5, "The exact end"),
             _text("CAP", .6, 3.4, "Two players left, and the deck is empty."),
             _text("CAP", 3.6, 7.0, "Now each unseen card is in the other hand."),
             _text("CAP", 7.2, 14.8, "It tries each move and each reply, to the end."),
             _text("NUM1", 9.0, 14.8, f"{F['BF37'].value}", "cards or fewer"),
             _text("NUM2", 10.6, 14.8, f"{F['BF38.a'].value:,}", "positions it may search"),
             _text("CAP", 15.2, 18.2, "A proven win is taken. A proven loss is avoided."),
             _text("CAP", 18.4, 21.4, "It changes few games, and it never plays worse than before."),
             _text("NOTE", 18.4, 21.4, f"better in {F['BF39.lo'].text} to {F['BF39.hi'].text} of deals; about {F['BF40'].text} the time at 2 seats")]
    plates = [_plate(7.0, "double clock", "the exact solver")]
    return NS(id=ID, title="The exact end", k=None, t0=0.0, len=LEN, start=("black",), end=("black",), keys=keys, texts=texts, plates=plates,
              hops=[], demo=[], hero=None, studs={}, marks={}, card=None, rail=None,
              see=[NS(t=5.5, obj="notebook"), NS(t=12.5, obj="wire tree"), NS(t=17.0, obj="double clock")], sounds=[])


def _has_row():
    try: return any(getattr(s, "id", None) == ID for s in importlib.import_module("story").SCENES)
    except Exception: return False


if not _has_row(): ROW = _row()


# ------------------------------------------------------------------ the fixed layout (storyboard table)
PETER, PETER_YAW = (-2.40, 0.90), 16
TABLE = (0.0, -1.20); TABLE_R = .75
NOTEBOOK = (-1.10, -0.40, 0.75)
CLOCK = (2.00, -0.90, 0.55)
TREE = (0.0, -1.20, 0.60)
NBSEATS = 4
POST_TOP = CLOCK[2]


def index(seat): return seat % NBSEATS            # seat 4 is the bot's own seat: index 0, the front (camera side)
OPP = 2                                            # the opponent: seat 2, the back
LEAVE = {1: (.60, 1.10), 3: (1.00, 1.50)}          # the two other plain dolls: seat -> (hop start, hop end)
PAINT = {1: "greyblue", 2: "cream", 3: "wine"}

OURS = ["8H", "10D", "KC", "6S", "JH"]            # the bot's hand
THEIRS = ["7S", "JD", "QH", "9C", "AS"]           # the cards of the other hand: the five of the notebook strip
WIN = (1, 0, 1, 0)

# Times of the beats.
T_OPEN = (2.0, 2.8)                 # the notebook opens
T_STRIP = 3.5                       # the five unseen cards appear in the strip, 0.15 s apart
T_FLY, T_FLY_STEP, FLY = 4.0, .2, .8   # a card flies for FLY seconds; the next one starts T_FLY_STEP later
FLIP = .4                           # a back turns face up
T_CLOCK = (7.0, 15.0)               # the left button is down and the counter runs
T_GROW = (7.5, 11.5)                # levels 1 to 4 grow
T_PRUNE = (11.7, 12.1, 12.5, 12.9)  # prune of level 1, 2, 3, 4 (0.3 s each): two of three of the tree go dark at once, then each level dims; the dark branches shrink at 13.0 to 14.5
T_GLOW = 11.8                      # the gold path glows from the first prune, so that it stands out of the dark branches at 12.5 s
T_SLIDE = 15.0                      # the first card of the gold path slides to the table (0.4 s)
T_RIGHT = 15.4                      # the right button goes down
T_SINK = 16.0                       # the tree folds into the table (0.6 s)
T_SIGN = 16.6
DARK = (.10, .08, .12)             # a folded branch: near black, so that the gold path is the only bright wire
OPP_R, OPP_SC, OPP_STEP = .38, .85, .16   # the opponent's row: radius on the table, card scale, step. In front of the pawn, clear of the deck stand
COUNT_END = 438217                  # a picture of work (decor); the caption gives the real budget BF38.a
T_OUT = 20.6                        # story.py marks handover: the stage sinks and St. Petersburg waddles left (Moscow comes in B07)
SLIDE_Z = .10                       # the slide runs this far over the felt


class Stage:
    """All objects of B06. Made once in build()."""


def build(k):
    global kit, S
    kit = k; S = Stage(); m = kit.mats
    from kit import gametable, notebook, solver

    # ---- St. Petersburg
    S.peter = gametable.city(6, "st petersburg")
    S.warsaw = gametable.city(5, "warsaw")          # STAND-IN of the handover: Warsaw of B05 slides off

    # ---- the game table, the bot's seat at the front, the opponent at the back, two plain dolls that leave
    S.table = gametable.Table("game_table", TABLE, TABLE_R, NBSEATS)
    S.plain = {s: gametable.Plain(f"plain {s}", PAINT[s]) for s in (1, 2, 3)}

    # the opponent's five card backs: each is the face card lying face down; it turns face up at its time
    S.back, S.fly = [], []
    f = kit.empty("opp row"); S.opp_row = f; kit.name("opponent_hand", f)
    for j, c in enumerate(THEIRS):
        o = kit.mesh.obj(f"opp card {j}", kit.cards.small(c), f); o.scale = (OPP_SC,) * 3; S.back.append(o)
        g = kit.mesh.obj(f"flier {j}", kit.cards.small(c)); S.fly.append(g)
    # the bot's hand, face up, on its own seat
    f2 = kit.empty("our row"); S.our_row = f2
    S.ours = [kit.mesh.obj(f"our card {j}", kit.cards.small(c), f2) for j, c in enumerate(OURS)]
    for o in S.ours: o.scale = (.5, .5, .5)

    # ---- the empty deck stand: a small brass frame, open in the middle, and its sign
    st = S.stand = kit.actor("deck_stand", (TABLE[0], TABLE[1], S.table.felt + .003))
    w, d, b, h = .12, .17, .012, .03
    for i, (sx, sy, x, y) in enumerate(((w, b, 0, (d - b) / 2), (w, b, 0, -(d - b) / 2), (b, d - 2 * b, (w - b) / 2, 0), (b, d - 2 * b, -(w - b) / 2, 0))):
        kit.box(f"deck frame {i}", sx, sy, h, st.e, m.BRASS, (x, y, 0), .002)
    kit.own_plates("deck_stand", "opponent_hand", "double_clock", "notebook")
    S.signs = {"deck": kit.label("empty deck", .2), "other": kit.label("the other hand", .2), "solver": kit.label("the exact solver", .2),
               "done": kit.label("searched to the end", .2)}

    # ---- the notebook: closed until 2 s; the strip of the opponent's page holds five cards
    S.nb = notebook.Notebook(NBSEATS, loc=NOTEBOOK, rot=(0, 0, math.radians(-10)), page=OPP, strip_label="unseen")
    S.nb.strip(OPP, THEIRS, T_STRIP, grey=False)

    # ---- the post and the double clock
    r = .26
    S.post = kit.actor("clock post", (CLOCK[0], CLOCK[1], 0))
    kit.lathe("clock post col", [(.30, 0), (.30, .03), (.12, .08), (.09, .20), (.13, POST_TOP - .08), (r, POST_TOP - .03), (r, POST_TOP - .003), (1e-4, POST_TOP - .003)],
              S.post.e, [m.BRASS], n=48)
    S.clock = solver.Clock("double_clock", loc=(CLOCK[0], CLOCK[1], CLOCK[2] + .003), size=2.0)

    # ---- the wire tree: the cards of both hands, the gold path starts with a card of the bot's hand
    S.tree = solver.Tree("tree", loc=TREE, ours=OURS, theirs=THEIRS, win=WIN)
    S.first = OURS.index(S.tree.first)
    S.slide = kit.mesh.obj("first move", kit.cards.small(S.tree.first)); S.slide.scale = (.5, .5, .5)


def _slot(j):
    """The place of card j of a row of five in the frame of its row: along the row, 0.09 apart, no card touches another."""
    return (j - 2) * .09


def _oslot(j):
    """The same for the opponent's row: bigger cards, wider step, so that the five read from the camera."""
    return (j - 2) * OPP_STEP


def _slot_world(row_i, j, r=.495, slot=_slot):
    p = S.table.seat(row_i, r); a = S.table.angle(row_i); u = slot(j)
    # the local x axis of the row after yaw a + pi
    ax = Vector((math.cos(a + math.pi), math.sin(a + math.pi), 0))
    return Vector((p.x, p.y, S.table.card_z(0, .5))) + ax * u


def pose(t):
    sm, seg, outb, lerp, inc, bump = kit.sm, kit.seg, kit.outb, kit.lerp, kit.inc, kit.bump
    cool = sm(seg(t, 7.0, 8.0))
    kit.stage(t, air=0, light=dict(color=tuple(a + (b - a) * cool for a, b in zip(kit.mats.hexc("#FFB060"), kit.mats.hexc("#F2E6D8")))))
    felt = S.table.felt

    # ---- St. Petersburg: a slow breath; a salute at 7.0 (a bow back and a lift of the leaf)
    breath = 1 + .012 * (.5 - .5 * math.cos(t / 4 * math.tau))
    salute = bump(seg(t, 7.0, 8.2))
    S.peter.set((lerp(-5.4, PETER[0], sm(seg(t, 0, 1.8))) - 3.6 * sm(seg(t, T_OUT, T_OUT + 1.4)), PETER[1], 0), math.radians(PETER_YAW), 1.0, breath, True)
    wx = sm(seg(t, 0, 1.8)); S.warsaw.set((4.8 * wx, 1.0, 0), 0.0, 1.0, 1.0, wx < .999)
    up = 1 - outb(seg(t, .1, 1.1)); out = sm(seg(t, T_OUT, T_OUT + .6))
    sink = Vector((0, 0, -1.4 * max(up, out))); on = max(up, out) < 1
    S.peter.e.rotation_euler.x = -math.radians(10) * salute

    # ---- the table and the dolls
    S.table.a.put(S.table.a.loc + sink, show=on)
    top = felt + .010 + sink.z                                   # a doll stands 0.003 over the seat mark
    for s in (1, 2, 3):
        i = index(s); a = S.table.angle(i); p = S.table.seat(i, TABLE_R - .10)
        if s in LEAVE:
            t0, t1 = LEAVE[s]; u = seg(t, t0, t1)
            side = 1 if s == 1 else -1
            d = Vector((side * .82, -.57, 0))            # out and a little toward the camera, clear of the clock
            run = seg(t, t1, t1 + 1.6) * 3.0
            q = Vector((p.x, p.y, 0)) + d * (.9 * u + run)
            # up over the rim, then down to the floor outside the table (the rim is at 0.77 from the middle)
            z = lerp(top - sink.z, 0.0, sm(seg(u, .45, 1.0))) + .30 * math.sin(math.pi * min(1.0, u / .55)) * (1 - sm(seg(u, .55, 1.0)))
            if u <= 0: z = top
            here = t < t1 + 1.6
            S.plain[s].put((q.x, q.y, z), a + side * math.radians(40) * sm(u), 0.0, here)
        else:
            S.plain[s].put((p.x, p.y, top), a, 0.0, on)

    # ---- the opponent's five cards: backs up at first, each turns face up after its card has landed
    row = S.opp_row; i = index(OPP)
    p = S.table.seat(i, OPP_R); a = S.table.angle(i)
    row.location = (p.x, p.y, S.table.card_z(0, .5) + sink.z); row.rotation_euler = (0, 0, a + math.pi)
    for j, o in enumerate(S.back):
        land = T_FLY + j * T_FLY_STEP + FLY
        u = sm(seg(t, land, land + FLIP))
        o.location = (_oslot(j), 0, .09 * bump(u))
        o.rotation_euler = (math.pi * (1 - u), 0, 0)
    kit.vis(row, True)
    # the five fliers: a card of the notebook strip flies to its place over the table, face down at the end, then it is gone
    for j, g in enumerate(S.fly):
        t0 = T_FLY + j * T_FLY_STEP; u = seg(t, t0, t0 + FLY)
        flying = 0 < u < 1
        kit.vis(g, flying)
        if flying:
            q = S.nb.strip_spot(OPP, j); e = _slot_world(i, j, OPP_R, _oslot) + Vector((0, 0, .006))
            pos = q.lerp(e, sm(u)); pos.z += .30 * bump(u)
            g.location = pos
            sc = lerp(.26, OPP_SC, sm(u)); g.scale = (sc, sc, sc)
            g.rotation_euler = (math.pi * sm(u), 0, a + math.pi + (1 - sm(u)) * math.radians(40))

    # ---- the bot's hand on its own seat; the first card of the gold path slides to the table
    row2 = S.our_row; i0 = index(4)
    p0 = S.table.seat(i0, .495); a0 = S.table.angle(i0)
    row2.location = (p0.x, p0.y, S.table.card_z(0, .5) + sink.z); row2.rotation_euler = (0, 0, a0 + math.pi)
    kit.vis(row2, True)
    for j, o in enumerate(S.ours):
        o.location = (_slot(j), 0, 0); o.rotation_euler = (0, 0, 0)
        kit.vis(o, not (j == S.first and t >= T_SLIDE))
    g = sm(seg(t, T_SLIDE, T_SLIDE + .4))
    kit.vis(S.slide, t >= T_SLIDE)
    if t >= T_SLIDE:
        s0 = _slot_world(i0, S.first); s0.z = S.table.card_z(0, .5)
        e = S.table.seat(i0, .30); e = Vector((e.x, e.y, S.table.card_z(1, .5)))
        pos = s0.lerp(e, g)
        # a straight line, 0.10 over the felt: lift in the first 0.1 s, glide, settle in the last 0.1 s
        lift = sm(seg(t, T_SLIDE, T_SLIDE + .1)) * (1 - sm(seg(t, T_SLIDE + .3, T_SLIDE + .4)))
        pos.z = lerp(s0.z, e.z, g) + SLIDE_Z * lift
        S.slide.location = pos; S.slide.rotation_euler = (0, 0, a0 + math.pi)

    # ---- the deck stand and its sign
    S.stand.put(S.stand.loc + sink, show=on)
    # ---- the notebook
    S.nb.pose(t, close=1 - sm(seg(t, *T_OPEN)), show=on); S.nb.e.location = Vector(NOTEBOOK) + sink

    # ---- the clock and the post
    S.post.put(S.post.loc + sink, show=on)
    S.clock.put(S.clock.loc + sink, show=on)
    v = COUNT_END * inc(seg(t, *T_CLOCK))
    S.clock.count(v)
    S.clock.press(0, sm(seg(t, 7.0, 7.1)) * (1 - sm(seg(t, T_RIGHT - .1, T_RIGHT))))
    S.clock.press(1, sm(seg(t, T_RIGHT, T_RIGHT + .1)))
    S.clock.hand(0, .9 * seg(t, *T_CLOCK))
    S.clock.hand(1, .35)

    # ---- the wire tree: grow, then the leaves back to the root fold, then glow; the card moves, the right button goes, the tree folds
    S.tree.grow(4 * seg(t, *T_GROW))
    for L, t0, ts in zip((1, 2, 3, 4), T_PRUNE, (13.9, 13.6, 13.3, 13.0)):
        S.tree.prune(L, seg(t, t0, t0 + .3))
        # WORKAROUND: the kit fold of 80 degrees swings a branch through the table and the floor at this size. The losing branch turns
        # dark (a light grey-violet, so that it reads on the dark floor), stays about 1.5 s, then shrinks into its joint.
        shrink = sm(seg(t, ts, ts + .6))
        for n, col, met, rough in S.tree.prunes.get(L, ()):
            n.pivot.rotation_quaternion = (1, 0, 0, 0)
            k = max(1e-3, 1 - shrink); n.pivot.scale = (k, k, k)
            kit.vis(n.pivot, shrink < .97)             # G10: a pivot at scale 1e-3 shares planes, so it is hidden
            d = sm(seg(t, t0, t0 + .3)); g = (1, .66, .26)
            col.default_value = (*[x + (y - x) * d for x, y in zip(g, DARK)], 1); met.default_value = 1 - .85 * d; rough.default_value = .12 + .5 * d
    S.tree.glow(1.6 * sm(seg(t, T_GLOW, T_GLOW + .6)))
    for n in S.tree.nodes:                           # the gold path is thicker than the other wires
        if n.on: n.wire.data.bevel_depth = .006 + .005 * sm(seg(t, T_GLOW, T_GLOW + .6))
    S.tree.sink(seg(t, T_SINK, T_SINK + .6))
    S.tree.e.location = (TREE[0], TREE[1], TREE[2] - .04 * sm(seg(t, T_SINK, T_SINK + .6)))

    # ---- signs
    sg = Vector((CLOCK[0], CLOCK[1], CLOCK[2] + .62))
    op = S.table.seat(index(OPP), .30); op = Vector((op.x, op.y, felt + .62))
    ds = Vector((TABLE[0], TABLE[1] - .30, felt + .12))
    for key, p, on_ in (("deck", ds, 1.0 <= t < 3.9), ("other", op, 4.0 <= t < 7.4), ("solver", sg, 7.6 <= t < T_SIGN), ("done", sg, t >= T_SIGN)):
        if on_: kit.face(S.signs[key], p)
        else: kit.vis(S.signs[key], False)

    # ---- camera: the row's keys, but closer in two beats so that small things read: 3.4 to 7.4 s toward the notebook and the other hand,
    # 8 to 15.5 s toward the tree and the clock counter (28% closer).
    z1 = .30 * sm(seg(t, 3.2, 4.2)) * (1 - sm(seg(t, 7.0, 8.0)))
    z2 = .28 * sm(seg(t, 7.6, 8.8)) * (1 - sm(seg(t, 15.0, 16.0)))
    # 16 to 19 s: toward the clock, so that the stopped counter and the sign read.
    z3 = .34 * sm(seg(t, 15.9, 16.7)) * (1 - sm(seg(t, 18.6, 19.4)))
    if z1 > 0 or z2 > 0 or z3 > 0:
        az, el, dist, tg, mm = kit.keyed(t)
        tg = tg + Vector((-.5, .25, 0)) * (z1 / .30) + Vector((.35, 0, -.1)) * z2
        tg = tg + (Vector((CLOCK[0], CLOCK[1], CLOCK[2] + .1)) - tg) * (z3 / .34) * .6
        kit.look(az, el, dist * (1 - z1 - z2 - z3), tg, mm)
