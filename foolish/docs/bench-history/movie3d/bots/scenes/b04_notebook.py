"""B04 The notebook (STORYBOARD_BOTS.md lines 944-977, BP-D).

Vienna writes down what each seat showed. A seat that picks up cards holds them: the cards get pins on that seat's page. A seat that could
not cover a card gets a red void stamp: it holds nothing higher in that suit. The worlds that Vienna deals agree with the notebook (in 3 of
each 4 worlds; a grey rim marks a world where the rule is off). Each candidate plays the SAME 8 worlds, so the luck of the deal cancels
and the three horses stand at places that the moves alone give. Vienna's mean place at 6 seats is under the line of equal play.

Until story.py has the row B04, ROW below gives the times, the camera keys and the words (storyboard plus the WP0a caption changes).
Until kit/citydolls.py is in the tree, gametable.city() gives a STAND-IN doll; Vienna's baton and Riesenrad come with BP-A's doll."""
import importlib
import math
from types import SimpleNamespace as NS

from mathutils import Vector

from kit.actor import chain

import facts

ID = "B04"
LEN = 30.0
F = facts.F


def _key(*a): return a
def _text(zone, t0, t1, s, label=None): return NS(zone=zone, t0=t0, t1=t1, text=s, label=label, roll=None, colour=None)
def _plate(t, obj, s): return NS(t=t, obj=obj, text=s)


HANDOVER = (0, 26, 6.0, (0, -0.2, 0.8), 34)


def _row():
    """The row of the storyboard, used only while story.py has no row B04."""
    A = (-10, 28, 7.2, (-1.0, -0.6, 0.8), 34)             # storyboard (-12, 26, 6.2, 36 mm) cut Vienna's head
    Bk = (10, 18, 2.4, (-1.6, -0.3, 0.80), 40)            # the notebook close, so that the pins read (storyboard: 4.2 away)
    C = (-4, 30, 3.4, (0.85, 0.55, 0.85), 34)          # worlds 1 to 4, close, so that the grey rim of world 4 reads
    Dk = (0, 40, 4.2, (1.85, 0.35, 0.75), 32)
    E = (14, 24, 5.4, (2.8, -0.7, 0.8), 34)
    keys = [_key(0, *A), _key(4.0, *A), _key(5.0, *Bk), _key(11.5, *Bk), _key(12.4, *C), _key(15.0, *C), _key(16.0, *Dk), _key(24.0, *Dk),
            _key(25.0, *E), _key(28.0, *E), _key(29.4, *HANDOVER), _key(LEN, *HANDOVER)]
    texts = [_text("TAG", 0, 28, "Vienna"), _text("DATE", 0, 28, F["BF28"].text), _text("TITLE", 0, 4, "The notebook"),
             _text("CAP", .6, 4.2, "Vienna writes down what each seat showed."),
             _text("CAP", 4.4, 8.8, "A seat that picks up cards holds them. They are pinned."),
             _text("CAP", 9.0, 12.4, "A seat that could not cover has nothing that beats it."),
             _text("CAP", 12.6, 16.1, f"Vienna trusts it in {F['BF29.n'].text} of each {F['BF29.of'].text} worlds. A player can bluff."),
             _text("CAP", 16.4, 19.4, "Each move now plays the same worlds."),
             _text("CAP", 19.6, 24.0, "The luck of the deal cancels. What is left is the move."),
             _text("NUM1", 24.4, 28.0, F["BF31"].text, "mean place at 6 seats (equal play: 3.500)"),
             _text("NOTE", 24.4, 28.0, f"Seoul had {F['BF24'].text}"),
             _text("CAP", 25.6, 28.0, "Vienna beats New York at each table size.")]
    plates = [_plate(4.4, "notebook", "card memory")]
    return NS(id=ID, title="The notebook", k=None, t0=0.0, len=LEN, start=("black",), end=("black",), keys=keys, texts=texts, plates=plates,
              hops=[], demo=[], hero=None, studs={}, marks={}, card=None, rail=None,
              see=[NS(t=6.5, obj="notebook"), NS(t=13.0, obj="world 4"), NS(t=20.0, obj="world rail"), NS(t=27.0, obj="ruler")], sounds=[])


def _has_row():
    try: return any(getattr(s, "id", None) == ID for s in importlib.import_module("story").SCENES)
    except Exception: return False


if not _has_row(): ROW = _row()
else:
    # WORKAROUND until handoff/patches/BP-D3_story_b04_keys.patch is in story.py: the row's keys 5 to 28 s show the notebook
    # 4.2 away (the pins do not read) and world 4 too far away. While the row has the old notebook key, the keys of the patch replace them.
    _st = importlib.import_module("story"); _r = next(s for s in _st.SCENES if s.id == ID)
    if any(k.target == "notebook" for k in _r.keys):
        A, Bk = (-10, 28, 7.2, (-1.0, -0.6, 0.8), 34), (10, 18, 2.4, (-1.6, -0.3, 0.8), 40)
        C, Dk, E = (-4, 30, 3.4, (0.85, 0.55, 0.85), 34), (0, 40, 4.2, (1.85, 0.35, 0.75), 32), (14, 24, 5.4, (2.8, -0.7, 0.8), 34)
        _new = [(0.0, A), (4.0, A), (5.0, Bk), (9.0, Bk), (10.5, C), (15.0, C), (16.0, Dk), (24.0, Dk), (25.0, E), (28.0, E)]
        _r.keys[:] = [_st.Key(t, *p) for t, p in _new] + [k for k in _r.keys if k.t > 28.0]
    else:
        # WORKAROUND (G3): at 5 to 9 s the stand and its sign fall below the action area. The target drops 0.12 so that the stand rises into it.
        # The exact change for story.py: B04 keys at 5.0 and 9.0 get target (-1.6, -0.3, 0.68).
        _r.keys[:] = [_k._replace(target=(-1.6, -0.3, 0.68)) if 5.0 <= _k.t <= 9.0 else _k for _k in _r.keys]


# ------------------------------------------------------------------ the fixed layout (storyboard table)
VIENNA, VIENNA_YAW = (-3.00, 0.80), 20
NOTEBOOK = (-1.60, -0.30, 0.75)
GHOST, WARSAW_IN = (-3.40, 0.60), (2.40, 1.00)        # the handover ends where B05 starts: Vienna's ghost place, Warsaw on its way in
TABLE = (0.20, -1.50); TABLE_R = .75
RAIL = Vector((1.85, 0.90, 0.90)); RAIL_TILT = math.radians(30); PITCH = .50
WS = 1.2                                         # the toy worlds at 120%, so that a marble reads at the camera of 16 s
STANDS = [Vector((x, -0.55, 0)) for x in (0.90, 1.50, 2.10)]
SHELF_Z = .60
TRACK = Vector((1.85, -0.05, 0.60)); TRACK_S = .60
RULER = Vector((3.90, -1.10, 0))
NBSEATS = 4

# Seats count from 1, as the notebook does. Seat 4 is Vienna's own seat (gold mark), at the front of the table (the camera side);
# seat 1 is on the right, seat 2 at the back, seat 3 on the left. index(seat) is the place round the table and in each toy world.
def index(seat): return seat % NBSEATS
PAINT = {1: "greyblue", 2: "cream", 3: "wine"}

OURS = ["6D", "10S", "JC", "AD", "8C"]          # Vienna's hand
PICKED = ["KS", "7D", "QC"]                     # seat 3 could not cover and picked these up
VOID = "9H"                                     # seat 2 could not cover the 9 of hearts and took it
CANDS = ["10S", "JC", "AD"]                     # the three candidate moves on the stands
HIGHER = ["10H", "JH", "QH", "KH", "AH"]         # what seat 2 cannot hold while the rule holds
GREY = (3, 7)                                    # world 4 and world 8: the rule is off (3 of each 4 worlds keep it)

# The places of the three candidates in the same 8 worlds (6 seats in the caption, 4 at this toy table). The luck of a world moves all three
# together, so the order of the moves shows through it.
PLACES = [[1, 1, 2, 1, 3, 1, 1, 2], [2, 1, 3, 2, 4, 1, 2, 3], [3, 2, 4, 3, 4, 2, 3, 4]]
LANE = [3, 4, 2]                                 # worlds.LANES index of the marble of each lane: blue, orange, green as the horses
assert all(len(p) == 8 for p in PLACES)

# Times of the beats.
T_LOSE = (1.4, 2.2)                  # seat 3's doll fails to cover; three cards slide to its place
T_BOW = 2.6
T_PIN = (4.6, 5.1, 5.6)
T_ATTACK, T_TAKE = 9.0, 9.8          # the 9 of hearts goes to the middle, then to seat 2
T_TURN, T_STAMP = 10.4, 11.0
T_DEAL = [12.0, 12.3, 12.6, 12.9, 15.0, 15.25, 15.5, 15.75]
T_PASS = (16.2, 18.9, 21.6)          # the start of the pass of each stand
STEPW = .24                          # one world after the other in a pass
RUN = .9                             # one play-out
T_PLAY, T_RULER = 24.0, 24.4
T_OUT = 28.0                         # the stage clears for the handover


def _times(mk):
    """The beat times from the marks of story.py (the row wins over the defaults above)."""
    global T_LOSE, T_BOW, T_PIN, T_ATTACK, T_TAKE, T_TURN, T_STAMP, T_DEAL, T_PASS, T_PLAY, T_RULER, T_OUT
    if not mk: return
    a = mk["seat3_takes"]; T_LOSE = (a, a + .8); T_BOW = a + 1.4
    T_PIN = tuple(mk["pins"] + i * mk["pin_gap"] for i in range(3))
    T_TAKE = mk["seat2_takes"]; T_ATTACK = T_TAKE - .8; T_TURN = T_TAKE; T_STAMP = mk["stamp"]
    T_DEAL = [mk["four_deals"] + .3 * i for i in range(4)] + [mk["all_deal"] + .25 * i for i in range(4)]
    T_PASS = (mk["pass1"], mk["pass2"], mk["pass3"]); T_PLAY = mk["card_glides"]; T_RULER = mk["sliders"]; T_OUT = mk["handover"]


class Stage:
    """All objects of B04. Made once in build()."""


def _hands(r, w):
    """The hands of world w (index 0 our seat, then seats 1 to 3), 4 cards each, from the named draw r. They agree with the notebook:
    seat 3 holds the picked-up cards; seat 2 holds the 9 of hearts and nothing higher in hearts, except in a grey world."""
    deck = [a + s for a in ("6", "7", "8", "9", "10", "J", "Q", "K", "A") for s in "SHDC"]
    known = set(OURS) | set(PICKED) | {VOID}
    free = [c for c in deck if c not in known]; r.shuffle(free)
    if w in GREY:
        s2 = [VOID, "QH"]; free.remove("QH")
    else:
        s2 = [VOID]; free = [c for c in free if c not in HIGHER] + [c for c in free if c in HIGHER]
    s2 += [free.pop(0) for _ in range(4 - len(s2))]
    s3 = PICKED + [free.pop(0)]
    rest = free[:]; r.shuffle(rest)
    s1 = rest[:4]
    return [OURS[:4], s1, s2, s3]


def build(k):
    global kit, S
    kit = k; S = Stage(); m = kit.mats; _times(getattr(kit.s, "marks", None))
    import bpy
    from kit import fusion, gametable, notebook, worlds
    S.G, S.W = gametable, worlds

    # ---- Vienna and the game table with three small plain dolls
    S.vienna = gametable.city(4, "vienna")
    S.warsaw = gametable.city(5, "warsaw")
    S.table = gametable.Table("game_table", TABLE, TABLE_R, NBSEATS)
    S.plain = {s: gametable.Plain(f"plain {s}", PAINT[s]) for s in (1, 2, 3)}
    S.fans = {}
    for s in (1, 2, 3):                                     # a fan of card backs in front of each plain doll
        f = kit.empty(f"fan {s}"); cs = []
        for j in range(4):
            o = kit.mesh.obj(f"fan {s} {j}", kit.cards.small(None), f); o.scale = (.5, .5, .5); cs.append(o)
        S.fans[s] = (f, cs)
    S.middle = {c: kit.mesh.obj(f"table {c}", kit.cards.small(c)) for c in PICKED + [VOID, CANDS[0]]}
    for o in S.middle.values(): o.scale = (.5, .5, .5)

    # ---- the notebook on its music stand; all of its events
    S.nb = notebook.Notebook(NBSEATS, loc=NOTEBOOK, rot=(0, 0, math.radians(-10)), page=3, strip_label="unseen")
    for c, t0 in zip(PICKED, T_PIN):
        S.nb.pin(3, c, t0, frm=_pile(3, PICKED.index(c)), s0=1.9)
    S.nb.turn(2, T_TURN)
    S.nb.stamp(2, VOID, T_STAMP)
    spot = bpy.data.lights.new("notebook spot", "SPOT"); spot.color = m.hexc("#FFE2B0"); spot.energy = 60; spot.spot_size = math.radians(30); spot.spot_blend = .6
    S.spot = kit.mesh.link(bpy.data.objects.new("notebook spot", spot))
    S.spot.location = Vector(NOTEBOOK) + Vector((0.4, -1.2, 1.6))
    S.spot.rotation_euler = (Vector(NOTEBOOK) - S.spot.location).to_track_quat("-Z", "Y").to_euler()

    # ---- the world rail: a tilted brass-edged board on two posts, 8 toy worlds on it
    rl = S.rail = kit.actor("world_rail", RAIL)
    for x in (-1.85, 1.85):
        kit.lathe(f"rail post {x}", [(.05, 0), (.05, .02), (.025, .05), (.02, RAIL.z - .06), (.03, RAIL.z - .02), (1e-4, RAIL.z - .02)], rl.e, [m.BRASS], (x, 0, -RAIL.z), n=16)
    S.board = kit.empty("rail tilt", rl.e); S.board.rotation_euler = (RAIL_TILT, 0, 0)
    kit.box("rail board", 4.00, .56, .04, S.board, m.mat("rail board", m.hexc("#4A2E1C"), 0, .5, .3), (0, 0, -.04), .01)
    for y in (-.29, .29): kit.box(f"rail edge {y}", 4.02, .02, .03, S.board, m.BRASS, (0, y, -.035), .004)
    S.worlds = []
    for w in range(8):
        wd = worlds.World(NBSEATS, f"world {w + 1}", _hands(kit.rng(f"B04.world.{w + 1}"), w), parent=S.board)
        if w in GREY:
            wd.grey(True)
            kit.ring(f"world {w + 1} grey halo", .20, .010, wd.e, m.GREY, (0, 0, .012))      # a grey ring on the board round its foot
        S.worlds.append(kit.name(f"world {w + 1}", wd))
    S.frame = kit.empty("rail frame", S.board)               # the brass frame of a pass: it slides from world 1 to world 8
    for sx in (-1, 1):
        kit.box(f"frame side {sx}", .02, .50, .02, S.frame, m.GOLD, (sx * .25, 0, 0), .004)
        kit.box(f"frame bar {sx}", .50, .02, .016, S.frame, m.GOLD, (0, sx * .25, .002), .004)     # ends inside the sides, thinner: no shared face (G10)
    S.glint = kit.ball("rail glint", .03, S.frame, m.mat("glint", (1, .8, .4), 0, .2, emit=(1, .75, .3), es=12), (0, 0, .2))
    S.marbles = worlds.Marbles("b04 marbles", 24, r=.03)
    # The plates of "world 4" and "world_rail" are signs of this scene: small, under the rail, and only while they are needed.
    kit.own_plates("world 4", "world_rail")
    S.signs = [(p.t, p.obj, kit.label(p.text, .14)) for p in kit.s.plates if p.obj in ("world 4", "world_rail")]

    # ---- the three stands on a shelf, the mini track
    sh = S.shelf = kit.actor("stand shelf", (1.50, -0.55, 0))
    kit.box("shelf top", 1.60, .22, .03, sh.e, m.WOOD, (0, 0, SHELF_Z - .03), .01)
    for x in (-.70, .70): kit.box(f"shelf leg {x}", .04, .14, SHELF_Z - .032, sh.e, m.WOOD, (x, 0, 0), .008)
    S.stands = [kit.name(f"stand {i + 1}", worlds.Stand(i + 1, [CANDS[i]])) for i in range(3)]
    S.track = kit.name("track", fusion.Track("quiet", 3, (0, 0, TRACK.z / TRACK_S), {"better": "better"}))

    # ---- the place ruler with Vienna's bead, and Seoul's grey bead
    S.ruler = kit.name("ruler", worlds.Ruler(6, "ruler", "Vienna"))
    S.seoul = kit.ball("seoul bead", .035, S.ruler.e, m.mat("seoul bead", m.hexc("#8A8F99"), .3, .3, .5), (-.075, 0, S.ruler.z(F["BF24"].value)))
    S.seoul_tag = kit.text("Seoul", .05, S.ruler.e, m.LABEL, (-.20, -.02, S.ruler.z(F["BF24"].value)), depth=.003)



def _pile(seat, j):
    """Where the cards that seat picked up lie: in a small row before its doll, in rig units."""
    i = index(seat); a = S.table.angle(i); p = S.table.seat(i, TABLE_R * .40)        # inside the fan of the seat (G10)
    side = Vector((math.cos(a), math.sin(a), 0))
    return p + side * (j - 1) * .07 + Vector((0, 0, S.table.card_z(j, .5) - p.z))


def _world_at(w): return Vector((-1.75 + PITCH * w, 0, 0))     # in the frame of the tilted board


def _middle(c, p, rz, on, layer=0):
    o = S.middle[c]; kit.vis(o, on)
    if on: o.location = (p.x, p.y, S.table.card_z(layer, .5) if p.z < S.table.felt + .05 else p.z); o.rotation_euler = (0, 0, rz)


def pose(t):
    sm, seg, outb, lerp, smer = kit.sm, kit.seg, kit.outb, kit.lerp, kit.smer
    kit.stage(t, air=0)
    out = sm(seg(t, T_OUT, T_OUT + .6))              # the stage sinks for the handover
    sink = Vector((0, 0, -1.2 * out))
    on = out < 1

    # Vienna: a slow breath; a bow at T_BOW; at the end it waddles 1.6 to the left.
    breath = 1 + .015 * (.5 - .5 * math.cos(t / 4 * math.tau))
    bow = math.radians(12) * kit.bump(seg(t, T_BOW, T_BOW + .8))
    # STAND-IN handover (citydolls.handover(4) replaces it): Vienna goes to the ghost place of B05; Warsaw comes in from the right.
    w = sm(seg(t, T_OUT + .2, LEN - .4)); waddle = .02 * abs(math.sin(t * math.pi * 3)) * (0 < w < 1)
    S.vienna.set((lerp(VIENNA[0], GHOST[0], w), lerp(VIENNA[1], GHOST[1], w), waddle), math.radians(VIENNA_YAW), 1.0, 1 + (breath - 1) * (1 - w), True)      # the breath ends with the walk: B05 starts the ghost at squash 1 (G2)
    S.warsaw.set((lerp(4.2, WARSAW_IN[0], w), WARSAW_IN[1], waddle), 0.0, 1.0, 1.0, w > 0)
    S.vienna.e.rotation_euler.x = bow

    # The game table and its dolls.
    S.table.a.put(S.table.a.loc + sink, show=on)
    for s in (1, 2, 3):
        i = index(s); a = S.table.angle(i)
        p = S.table.seat(i, TABLE_R - .10) + sink
        hop = .04 * kit.bump(seg(t, T_LOSE[0] - .3, T_LOSE[0])) if s == 3 else .04 * kit.bump(seg(t, T_TAKE - .3, T_TAKE)) if s == 2 else 0
        S.plain[s].put((p.x, p.y, S.table.felt + .002 + sink.z), a, hop, on)
        f, cs = S.fans[s]; q = S.table.seat(i, TABLE_R * .60) + sink                      # clear of the doll's foot and of the pile
        f.location = (q.x, q.y, S.table.card_z(0, .5) + sink.z); f.rotation_euler = (0, 0, a + math.pi); kit.vis(f, on)
        for j, o in enumerate(cs):
            u = j - 1.5; o.location = (u * .045, 0, j * .006); o.rotation_euler = (0, 0, -u * .12)      # a card is .003 thick: .003 between two

    # 0 to 4 s: three cards lie in the middle; seat 3 fails to cover; they slide to its place. Then the pins take them to the notebook.
    mid = Vector(TABLE).to_3d()
    for j, c in enumerate(PICKED):
        a0 = mid + Vector(((j - 1) * .05, (j - 1) * .03, 0))
        u = sm(seg(t, T_LOSE[0] + j * .1, T_LOSE[1]))
        p = a0.lerp(_pile(3, j), u); p.z = S.table.card_z(j, .5)
        _middle(c, p + sink, .3 * (j - 1) * (1 - u), on and t < T_PIN[j], j)
    # 9 s: the 9 of hearts comes from Vienna's seat to the middle, then seat 2 cannot cover and takes it.
    u1 = sm(seg(t, T_ATTACK, T_ATTACK + .5)); u2 = sm(seg(t, T_TAKE, T_TAKE + .5))
    p = S.table.seat(index(4), TABLE_R * .5).lerp(mid, u1).lerp(S.table.seat(index(2), TABLE_R * .45), u2)
    _middle(VOID, p + sink, 0.0, on and t >= T_ATTACK)
    # 24 s: the best stand's card glides to the middle, legato: an arc of 0.25 in 0.9 s.
    g = smer(seg(t, T_PLAY, T_PLAY + .9))
    st = STANDS[0] + Vector((0, 0, SHELF_Z + .12))
    p = st.lerp(mid, g); p.z = lerp(st.z, S.table.card_z(0, .5), g) + .25 * kit.bump(g)
    _middle(CANDS[0], p + sink, 0.0, on and t >= T_PLAY)

    # The notebook: pins, the turn to seat 2, the stamp.
    S.nb.pose(t, show=on)
    S.nb.e.location = Vector(NOTEBOOK) + sink

    # The world rail: worlds 1 to 4 deal at 12 s, 5 to 8 at 15 s.
    S.rail.put(RAIL + sink, show=on)
    pts, lanes = [], []
    for w, wd in enumerate(S.worlds):
        rise = outb(seg(t, T_DEAL[w] - .4, T_DEAL[w]))
        # The world that plays now lifts 0.04 and its rim glows in the colour of the lane, so each pass reads as a wave along the rail.
        lit, col = 0.0, None
        for c in range(3):
            r0 = T_PASS[c] + w * STEPW; x = kit.bump(seg(t, r0 - .1, r0 + RUN + .2))
            if x > lit: lit, col = x, S.W.LANES[LANE[c]]
        wd.put(_world_at(w) + Vector((0, 0, .04 * lit)), 0.0, max(WS * rise, 1e-3), on and rise > 1e-3)
        if col: kit.mats.dial(wd.rim_m, "Emission Color").default_value = (*kit.mats.hexc(col), 1)
        kit.mats.dial(wd.rim_m).default_value = 6 * lit
        if rise > 1e-3: wd.deal(seg(t, T_DEAL[w], T_DEAL[w] + .4))
    # The passes: marbles run in worlds 1 to 8 for stand 1; then the frame slides along the same rail for stands 2 and 3.
    for c in range(3):
        for w in range(8):
            r0 = T_PASS[c] + w * STEPW
            if r0 <= t < r0 + RUN + .4 and on:
                mp = S.worlds[w].marble(seg(t, r0, r0 + RUN), PLACES[c][w]) * WS
                lift = .04 * kit.bump(seg(t, r0 - .1, r0 + RUN + .2))
                pts.append(chain(S.board) @ (_world_at(w) + mp + Vector((0, 0, lift)))); lanes.append(LANE[c])
    S.marbles.set(pts, lanes)
    fr = [seg(t, T_PASS[c] - .3, T_PASS[c] + 7 * STEPW + .3) for c in (1, 2)]
    act = next((c for c, f in zip((1, 2), fr) if 0 < f < 1), None)
    kit.vis(S.frame, act is not None and on)
    if act is not None:
        u = seg(t, T_PASS[act], T_PASS[act] + 7 * STEPW)
        S.frame.location = _world_at(0) + Vector((PITCH * 7 * u, 0, .137))
        S.glint.scale = (1 + .5 * math.sin(t * 25),) * 3

    # The stands and the horses: each world adds (N - place) / (N - 1) of one share; the horses then stand still.
    S.shelf.put(S.shelf.loc + sink, show=on)
    for i, s in enumerate(S.stands):
        rise = outb(seg(t, 15.0 + i * .15, 15.4 + i * .15))
        fwd = .10 * sm(seg(t, T_PLAY - .4, T_PLAY)) if i == 0 else 0
        s.put(STANDS[i] + Vector((0, -fwd, SHELF_Z + .002)) + sink, 0.0, max(rise, 1e-3), on and rise > 1e-3)
        kit.vis(s.cards[0], not (i == 0 and t >= T_PLAY))
    full = (fusion_len() - .5) * .9
    d, moving = [], []
    for c in range(3):
        ends = [T_PASS[c] + w * STEPW + RUN for w in range(8)]
        d.append(sum(sm(seg(t, e, e + .25)) * (NBSEATS - p) / (NBSEATS - 1) * full / 8 for p, e in zip(PLACES[c], ends)))
        if ends[0] <= t < ends[-1] + .25: moving.append(c)
    S.track.e.location = TRACK + sink; S.track.e.scale = (TRACK_S,) * 3; kit.vis(S.track.e, on and t >= 14.8)
    S.track.run(d, t, moving)

    # The ruler rises at 24.4; Seoul's bead stands at 3.653; Vienna's bead slides from 3.5 to 3.196.
    r = outb(seg(t, T_RULER, T_RULER + .6))
    S.ruler.put(RULER + sink, 0.0, max(r, 1e-3), on and r > 1e-3)
    S.ruler.set(F["BF31"].value, seg(t, T_RULER + .8, T_RULER + 1.6), frm=F["BF24.equal"].value, digits=3)

    # The signs: "world 4: ..." over world 4 until the rail sign comes; "the same 8 worlds" under the rail until the card glides.
    ends = sorted(t0 for t0, _, _ in S.signs) + [T_PLAY]
    for t0, name, o in S.signs:
        t1 = min(x for x in ends if x > t0)
        at = chain(S.board) @ (_world_at(3) + Vector((0, .05, .42))) if name == "world 4" else RAIL + Vector((0, -.40, -.12))
        if t0 <= t < t1 and on: kit.face(o, at)
        else: kit.vis(o, False)

    # The notebook spot is warm from the start; it goes with the stage.
    S.spot.data.energy = 60 * (1 - out)



def fusion_len():
    from kit import fusion
    return fusion.LENGTH
