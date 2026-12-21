"""B05 The cheap card (STORYBOARD_BOTS.md lines 978-1013, BP-D).

Warsaw must cover the 6 of clubs. Two candidates tie in the same 8 worlds: the 8 of clubs (cheap) and the queen of spades (a trump).
The old rule dropped the first of the tied moves, so the arm on the toy piano pushes the 8 of clubs off and the bot spends a trump.
A rewind: the arm slides to the last tied stand; the same tie; now the queen goes and the 8 of clubs covers the 6. One changed line.
The result ruler shows the mean place at 4 seats before and after.

Until story.py has the row B05, ROW below gives the times, the camera keys and the words (storyboard plus the WP0a caption changes).
Until kit/citydolls.py is in the tree, gametable.city() gives STAND-IN dolls, and the toy piano (Warsaw's lead accessory, sheet M6,
here at 2.4 times) is made here."""
import importlib
import math
from types import SimpleNamespace as NS

from mathutils import Vector

import facts
from kit.actor import chain

ID = "B05"
LEN = 28.0
F = facts.F


def _key(*a): return a
def _text(zone, t0, t1, s, label=None): return NS(zone=zone, t0=t0, t1=t1, text=s, label=label, roll=None, colour=None)


HANDOVER = (0, 26, 6.0, (0, -0.2, 0.8), 34)


def _row():
    """The row of the storyboard, used only while story.py has no row B05."""
    A = (0, 30, 5.6, (0.3, -0.5, 0.8), 36)                # storyboard el 28: 30 keeps the world rail clear of Warsaw's wreath
    Bk = (-8, 26, 5.6, (-0.6, -0.6, 0.7), 36)
    B2 = (-8, 26, 5.32, (-0.6, -0.6, 0.7), 36)              # push 5%
    E = (12, 26, 6.4, (2.4, -0.8, 0.7), 34)
    keys = [_key(0, *HANDOVER), _key(2.0, *A), _key(8.0, *A), _key(9.0, *Bk), _key(14.0, *Bk), _key(21.0, *B2), _key(22.0, *E), _key(26.4, *E),
            _key(27.6, *HANDOVER), _key(LEN, *HANDOVER)]
    texts = [_text("TAG", 0, 26.4, "Warsaw"), _text("DATE", 0, 26.4, F["BF33.date"].text), _text("TITLE", 0, 2.0, "The cheap card"),
             _text("CAP", 2.2, 8.0, "Places are small whole numbers. Two moves tie often."),
             _text("CAP", 8.2, 12.1, "The old rule dropped the first of the tied moves: the cheap one."),
             _text("CAP", 12.3, 15.7, "So the bot spent a trump where the 8 of clubs was enough."),
             _text("CAP", 16.0, 18.6, "The fix: at a tie, drop the last move."),
             _text("CAP", 18.8, 21.0, "One changed line. The cheap card stays."),
             _text("NUM1", 21.4, 26.4, F["BF35.before"].text + " before", "mean place, 4 seats"),
             _text("NUM2", 23.0, 26.4, F["BF35.after"].text + " after"),
             _text("CAP", 24.0, 26.4, "It helped at each table size. It was the largest gain of this bot.")]
    return NS(id=ID, title="The cheap card", k=None, t0=0.0, len=LEN, start=("black",), end=("black",), keys=keys, texts=texts, plates=[],
              hops=[], demo=[], hero=None, studs={}, marks={}, card=None, rail=None,
              see=[NS(t=6.0, obj="level"), NS(t=10.5, obj="game table"), NS(t=18.5, obj="arm"), NS(t=24.0, obj="result ruler")], sounds=[])


def _has_row():
    try: return any(getattr(s, "id", None) == ID for s in importlib.import_module("story").SCENES)
    except Exception: return False


if not _has_row(): ROW = _row()


# ------------------------------------------------------------------ the fixed layout (storyboard table)
WARSAW = (0, 1.00)
PIANO = Vector((0, -0.60, 0)); PS = 2.4                    # the toy piano of sheet M6 at 2.4 times: 1.20 wide
KEY_W, KEY_D, KEY_H = .085 * PS, .14 * PS, .02 * PS        # one white key
KEY_TOP = .72                                               # the top of a white key over the floor
TABLE = (-2.05, -1.00); TABLE_R = .65                       # x -2.60 put the left part out of the 9-14 s camera (G3)
RAIL = Vector((2.45, 1.40, 1.00)); RAIL_TILT = math.radians(40); PITCH = .44   # storyboard x -1.75 to 1.75, z 1.6: there the doll hid the middle
                                                                                # worlds and the story camera cut the top, so the rail stands at the doll's left
SLIDERS = [Vector((2.10, -0.90, 0)), Vector((2.70, -0.90, 0))]                  # storyboard 2.30 and 2.60: the plates need the room
RESULT = Vector((3.60, -1.10, 0))
GHOST = (-3.40, 0.60); GHOST_H = 1.60          # storyboard (-4.20, 1.20) is out of the story camera's frame
CANDS = ["8C", "QS"]                         # key 1: cheap; key 2: a trump (spades)
ATTACK = "6C"
STAND_Y = -.14 * PS * .70                    # a stand foot on the front part of its key (piano frame)
ARM_Y, ARM_Z = STAND_Y + .14, KEY_TOP + .045 # the arm root: its slide lies behind the cards, over the black keys
REACH = .55                                  # the knob starts 0.28 behind the cards and meets them at 0.4 of the push
# The places of the two tied moves in the same 8 worlds: equal sums, so the mean places are equal.
PLACES = [[1, 2, 1, 3, 2, 1, 2, 1], [2, 1, 1, 3, 1, 2, 2, 1]]
assert sum(PLACES[0]) == sum(PLACES[1])
LANE = [4, 3]                                 # worlds.LANES: orange for the 8 of clubs, blue for the queen

# Times of the beats.
T_RISE = 2.4                     # the stands rise on keys 1 and 2
T_RUN0, STEPW, RUN = 3.0, .20, 1.0
T_LEVEL = 5.4                    # the sliders reach the tie, the level lies on them
T_PUSH1 = 8.4                    # the arm pushes the 8 of clubs off (0.25 s), it falls to the floor (0.4 s)
T_FLY1 = 9.3                     # key 2 dips, the queen flies to the table (0.45 s)
T_PILE = 10.0                    # the Vienna ghost's pile gains one spent trump
T_BACK = 14.0                    # the rewind, 0.8 s
T_SLIDE = 15.2                   # the arm slides to key 2 (0.6 s)
T_PUSH2 = 16.6
T_FLY2 = 17.4
T_RUNKEYS = 18.4                 # Warsaw's five-key run
T_RESULT = 21.0
T_OUT = 26.4


def _times(mk):
    """The beat times from the marks of story.py (the row wins over the defaults above)."""
    global T_RISE, T_RUN0, T_LEVEL, T_PUSH1, T_FLY1, T_PILE, T_BACK, T_SLIDE, T_PUSH2, T_FLY2, T_RUNKEYS, T_RESULT, T_OUT
    if not mk: return
    T_RISE, T_RUN0, T_LEVEL, T_PUSH1, T_FLY1, T_PILE = mk["stands_rise"], mk["marbles"], mk["level"], mk["arm_pushes"], mk["queen_flies"], mk["pile_grows"]
    T_BACK, T_SLIDE, T_PUSH2, T_FLY2, T_RUNKEYS = mk["rewind"], mk["arm_slides"], mk["arm_pushes_queen"], mk["eight_flies"], mk["run"]
    T_RESULT, T_OUT = mk["slider"] - .4, mk["handover"]


class Stage:
    """All objects of B05. Made once in build()."""


def _hands(r):
    deck = [a + s for a in ("6", "7", "8", "9", "10", "J", "Q", "K", "A") for s in "SHDC"]
    ours = ["8C", "QS", "7H", "JD"]
    free = [c for c in deck if c not in ours + [ATTACK]]; r.shuffle(free)
    return [ours] + [free[i * 4:(i + 1) * 4] for i in range(3)]


def build(k):
    global kit, S
    kit = k; S = Stage(); m = kit.mats; _times(getattr(kit.s, "marks", None))
    from kit import gametable, worlds
    S.W = worlds

    S.warsaw = gametable.city(5, "warsaw")
    S.ghost = gametable.city(4, "vienna ghost", GHOST_H)
    for g in getattr(S.ghost, "mats", []): g.surface_render_method = "BLENDED"

    # ---- the toy piano: black lacquer body with a gold line, five white keys, four black keys, the fallboard with the arm
    pn = S.piano = kit.actor("piano", PIANO)
    black = m.mat("piano black", m.hexc("#141216"), 0, .2, 1)
    kit.box("piano body", .50 * PS, .10 * PS, .30 * PS, pn.e, black, (0, .05 * PS, 0), .01)
    kit.box("piano bed", .50 * PS, KEY_D + .04, KEY_TOP - KEY_H - .003, pn.e, black, (0, -KEY_D / 2 + .02, 0), .01)
    kit.box("piano line", .50 * PS + .004, .004, .012, pn.e, m.GOLD, (0, -KEY_D - .001, KEY_TOP - KEY_H - .05), 0)
    S.fall = kit.box("fallboard", .50 * PS, .03 * PS, .025, pn.e, black, (0, .01 * PS, KEY_TOP), .004)
    S.keys = []
    for i in range(5):
        e = kit.empty(f"key {i + 1}", pn.e); e.location = (_key_x(i), 0, KEY_TOP - KEY_H)
        kit.box(f"key {i + 1} top", KEY_W - .012, KEY_D, KEY_H, e, m.mat(f"ivory {i}", m.hexc("#FFFDF8"), 0, .3, .6), (0, -KEY_D / 2, 0), .004)
        S.keys.append(e)
    for i in range(4):
        kit.box(f"black key {i + 1}", .04, KEY_D * .45, .03, pn.e, black, ((_key_x(i) + _key_x(i + 1)) / 2, -KEY_D * .22, KEY_TOP + .001), .004)
    S.stands = [kit.name(f"stand{i + 1}", worlds.Stand(i + 1, [CANDS[i]])) for i in range(2)]
    S.trump = kit.ball("trump corner", .012, S.stands[1].cards[0], m.GOLD, (.06, .09, .004))
    S.arm = kit.name("arm", worlds.Arm("arm"))
    # The arm's slide rides on a brass bar over the keys (it clears the black keys and the stand blocks); two black blocks on the key bed hold it.
    kit.box("arm bar", .50 * PS - .02, .04, .02, pn.e, m.BRASS, (0, ARM_Y + .14, ARM_Z - .02), .004)
    for sx in (-1, 1): kit.box(f"arm bar post {sx}", .07, .06, ARM_Z - .02 - (KEY_TOP - KEY_H - .003), pn.e, black, (sx * (.50 * PS / 2 - .045), ARM_Y + .14, KEY_TOP - KEY_H - .003), .004)

    # ---- the game table with the 6 of clubs, the played card
    S.table = gametable.Table("game_table", TABLE, TABLE_R, 4)
    S.six = kit.mesh.obj("table 6C", kit.cards.small(ATTACK)); S.six.scale = (.6, .6, .6)
    S.flying = {c: kit.mesh.obj(f"fly {c}", kit.cards.small(c)) for c in CANDS}
    for o in S.flying.values(): o.scale = (.6, .6, .6)

    # ---- the Vienna ghost's pile of spent trumps
    S.pile = [kit.mesh.obj(f"spent {i}", kit.cards.small(c)) for i, c in enumerate(["KS", "JS", "AS", "9S", "QS"])]
    for o in S.pile: o.scale = (.5, .5, .5)

    # ---- the world rail behind and above Warsaw
    rl = S.rail = kit.actor("world rail", RAIL)
    for x in (-1.65, 1.65):
        kit.lathe(f"rail post {x}", [(.05, 0), (.05, .02), (.025, .05), (.02, RAIL.z - .06), (.03, RAIL.z - .02), (1e-4, RAIL.z - .02)], rl.e, [m.BRASS], (x, 0, -RAIL.z), n=16)
    S.board = kit.empty("rail tilt", rl.e); S.board.rotation_euler = (RAIL_TILT, 0, 0)
    kit.box("rail board", 3.60, .50, .04, S.board, m.mat("rail board", m.hexc("#4A2E1C"), 0, .5, .3), (0, 0, -.04), .01)
    S.worlds = [worlds.World(4, f"world {w + 1}", _hands(kit.rng(f"B05.world.{w + 1}")), parent=S.board) for w in range(8)]
    S.marbles = worlds.Marbles("b05 marbles", 20, r=.03)

    # ---- two place sliders with the level; the result ruler
    S.sl = [worlds.Ruler(4, f"slider {i + 1}", ["8 of clubs", "queen of spades"][i]) for i in range(2)]
    lv = S.level = kit.name("level", kit.empty("level"))
    kit.box("level bar", .66, .03, .02, lv, m.BRASS, (0, 0, -.01), .004)
    kit.lathe("level vial", [(1e-4, -.022), (.022, -.022), (.022, .022), (1e-4, .022)], lv, [kit.glass("level glass")], (0, -.02, .02), n=16).rotation_euler = (0, math.pi / 2, 0)
    S.bubble = kit.ball("level bubble", .012, lv, m.mat("bubble", (1, .95, .7), 0, .1, emit=(1, .9, .6), es=3), (0, -.02, .02))
    S.result = kit.name("result_ruler", worlds.Ruler(4, "result ruler", "Warsaw"))

    # The plates of the row are small signs of this scene, each on while its beat runs (the kit plates are too large at this scale).
    kit.own_plates("stand1", "stand2", "level", "arm")
    S.signs = [(p.t, p.obj, kit.label(p.text, .17 if p.obj.startswith("stand") else .13)) for p in kit.s.plates if p.obj in ("stand1", "stand2", "level", "arm")]


def _key_x(i): return (i - 2) * KEY_W


def _stand_spot(i):
    """The foot of the stand on key i, in rig units: on the front half of the key, 0.003 over it."""
    return PIANO + Vector((_key_x(i), STAND_Y, KEY_TOP + .003))


def _world_at(w): return Vector((PITCH * (w - 3.5), 0, 0))


def _fly(o, frm, to, u, layer):
    """Warsaw's card style, a key press: the card dips 0.03, then rises and flies on an arc of 0.28 and lands flat."""
    dip = .03 * kit.bump(kit.seg(u, 0, .25)); x = kit.smer(kit.seg(u, .25, 1))
    p = frm.lerp(to, x) + Vector((0, 0, .28 * kit.bump(x) - dip))
    if x >= 1: p.z = S.table.card_z(layer, .6)
    o.location = p; o.rotation_euler = (math.radians(80) * (1 - x), 0, .2 * x)


def pose(t):
    sm, seg, outb, lerp = kit.sm, kit.seg, kit.outb, kit.lerp
    kit.stage(t, air=0)
    out = sm(seg(t, T_OUT, T_OUT + .6)); sink = Vector((0, 0, -1.4 * out)); on = out < 1

    # Warsaw: a mazurka in at the start (stand-in: it slides in with three accents), its five-key run turns it 12 degrees.
    walk = sm(seg(t, 0, 1.8)); roll = math.radians(9) * kit.bump((t * 2.6 / 3) % 1) * (t < 1.8)
    run = math.radians(12) * kit.bump(seg(t, T_RUNKEYS, T_RUNKEYS + .6))
    S.warsaw.set((lerp(2.4, WARSAW[0], walk), WARSAW[1], 0), run, 1.0, 1.0, True); S.warsaw.e.rotation_euler.y = roll
    S.ghost.set((GHOST[0], GHOST[1], 0), math.radians(20), lerp(2.2 / GHOST_H, 1.0, sm(seg(t, .2, 1.4))), 1.0, on)
    for g in getattr(S.ghost, "mats", []): kit.mats.dial(g, "Alpha").default_value = lerp(1.0, .35, sm(seg(t, .2, 1.4)))
    # The stage comes up out of the floor after the handover (the reverse of the sink at the end of B04).
    up = 1 - outb(seg(t, .1, 1.1)); sink = sink - Vector((0, 0, 1.4 * up)); on = on and up < 1

    # The piano and its keys: a key dips 0.012 at a play and in the run.
    S.piano.put(PIANO + sink, show=on)
    for i, e in enumerate(S.keys):
        d = 0.0
        if i == 1: d = kit.bump(seg(t, T_FLY1, T_FLY1 + .3))
        if i == 0: d = kit.bump(seg(t, T_FLY2, T_FLY2 + .3))
        d = max(d, kit.bump(seg(t, T_RUNKEYS + i * .08, T_RUNKEYS + i * .08 + .16)))
        e.location.z = KEY_TOP - KEY_H - .012 * d

    # The stands: rise at T_RISE; stand 1 falls at T_PUSH1 and comes back at the rewind; stand 2 falls at T_PUSH2.
    for i, s in enumerate(S.stands):
        rise = outb(seg(t, T_RISE + i * .15, T_RISE + .4 + i * .15))
        tp = T_PUSH1 if i == 0 else T_PUSH2
        back = sm(seg(t, T_BACK, T_BACK + .8)) if i == 0 else 0.0
        u = seg(t, tp, tp + .25) * (1 - back)            # the knob meets the cards at tp
        drop = kit.inc(seg(t, tp + .25, tp + .65)) * (1 - back)                 # off the key front, flat, to the floor
        p = _stand_spot(i) + sink - Vector((0, .12 * drop, (KEY_TOP + .003 - .003) * drop))
        s.put(p, 0.0, max(rise, 1e-3), on and rise > 1e-3)
        s.fall(u)
        gone = (i == 0 and T_FLY2 <= t) or (i == 1 and T_FLY1 <= t < T_BACK + .4)
        kit.vis(s.cards[0], not gone)

    # The arm: over key 1, pushes at T_PUSH1; after the rewind it slides to key 2 (ratchet) and pushes at T_PUSH2.
    slide = seg(t, T_SLIDE, T_SLIDE + .6); slide = (math.floor(slide * 4) + sm((slide * 4) % 1)) / 4 if slide < 1 else 1.0
    ax = lerp(_key_x(0), _key_x(1), slide)
    S.arm.put(Vector((ax, ARM_Y, ARM_Z)) + PIANO + sink, 0.0, 1.0, on and t >= T_RISE)
    if t < T_SLIDE: S.arm.push(seg(t, T_PUSH1 - .2, T_PUSH1 + .35) * (1 - sm(seg(t, T_BACK, T_BACK + .8))), REACH)
    else: S.arm.push(seg(t, T_PUSH2 - .2, T_PUSH2 + .35), REACH)

    # The game table, the 6 of clubs, and the cards that cover it.
    S.table.put(on)
    mid = Vector((TABLE[0], TABLE[1], 0)); six = mid.copy(); six.z = S.table.card_z(0, .6)
    S.six.location = six + sink; S.six.rotation_euler = (0, 0, -.2); kit.vis(S.six, on)
    to = mid + Vector((.03, .02, S.table.card_z(1, .6)))
    q = S.flying["QS"]; u = seg(t, T_FLY1, T_FLY1 + .45); back = sm(seg(t, T_BACK, T_BACK + .8))
    kit.vis(q, T_FLY1 <= t < T_BACK + .8 and on)
    if T_FLY1 <= t < T_BACK + .8:
        _fly(q, _stand_spot(1) + Vector((0, .05, .12)), to, u, 1)
        if back > 0: q.location = to.lerp(_stand_spot(1) + Vector((0, .05, .12)), back) + Vector((0, 0, .2 * kit.bump(back))); q.rotation_euler = (math.radians(80) * back, 0, .2)
        q.location += sink
    e8 = S.flying["8C"]; kit.vis(e8, t >= T_FLY2 and on)
    if t >= T_FLY2: _fly(e8, _stand_spot(0) + Vector((0, .05, .12)), to, seg(t, T_FLY2, T_FLY2 + .45), 1); e8.location += sink

    # The ghost's pile of spent trumps: four cards, the fifth falls on it at T_PILE (it goes at the rewind).
    base = Vector((GHOST[0] + .75, GHOST[1] - .55, 0))
    for i, o in enumerate(S.pile):
        z = .003 * (i + 1) + .0015 + .002 * i
        if i < 4: o.location = base + Vector((.02 * (i % 2), .015 * i, z)); kit.vis(o, on)
        else:
            u = sm(seg(t, T_PILE, T_PILE + .4)); kit.vis(o, T_PILE <= t < T_BACK and on)
            o.location = base + Vector((.02, .06, z + .5 * (1 - u)))
        o.rotation_euler = (0, 0, .4 * i)

    # The world rail: 8 worlds; both candidates play each world at once (two marbles), 0.2 s apart.
    S.rail.put(RAIL + sink, show=on)
    pts, lanes = [], []
    for w, wd in enumerate(S.worlds):
        rise = outb(seg(t, T_RUN0 - .6 + w * .05, T_RUN0 - .2 + w * .05))
        r0 = T_RUN0 + w * STEPW; lit = kit.bump(seg(t, r0 - .1, r0 + RUN + .2))
        wd.put(_world_at(w) + Vector((0, 0, .04 * lit)), 0.0, max(rise, 1e-3), on and rise > 1e-3)
        if rise > 1e-3: wd.deal(seg(t, T_RUN0 - .4 + w * .05, T_RUN0 + w * .05))
        kit.mats.dial(wd.rim_m, "Emission Color").default_value = (1, .7, .3, 1); kit.mats.dial(wd.rim_m).default_value = 5 * lit
        if r0 <= t < r0 + RUN + .4 and on:
            for c in range(2):
                mp = wd.marble(seg(t, r0 + c * .12, r0 + c * .12 + RUN), PLACES[c][w]) + Vector((0, 0, .04 * lit + .035 * c))
                pts.append(chain(S.board) @ (_world_at(w) + mp)); lanes.append(LANE[c])
    S.marbles.set(pts, lanes)

    # The two sliders climb with the worlds and stop at the same height; the level lies on the two beads, its bubble in the middle.
    vals = []
    for c, R in enumerate(S.sl):
        done = sum(1 for w in range(8) if t >= T_RUN0 + w * STEPW + RUN)
        v = sum(PLACES[c][:done]) / done if done else 2.5
        R.put(SLIDERS[c] + sink, 0.0, 1.0, on and t >= T_RISE)
        R.set(v, 1.0); R.value.data.body = " "; vals.append(v)          # the plate shows the move only: the level says "a tie"
    lv = sm(seg(t, T_LEVEL, T_LEVEL + .4))
    z = S.sl[0].z(vals[0]); kit.vis(S.level, lv > 0 and on)
    S.level.location = (SLIDERS[0] + SLIDERS[1]) / 2 + Vector((0, -.06, z + .05 + .3 * (1 - lv))) + sink
    S.level.rotation_euler = (0, math.atan2(S.sl[1].z(vals[1]) - z, .6), 0)

    # The result ruler: the bead from the place before to the place after.
    r = outb(seg(t, T_RESULT, T_RESULT + .6))
    S.result.put(RESULT + sink, 0.0, max(r, 1e-3), on and r > 1e-3)
    S.result.set(F["BF35.after"].value, seg(t, 23.0, 23.8), frm=F["BF35.before"].value, digits=3)

    # The signs: each one from its plate time until the next plate of the same thing, or the end of its beat.
    # in front of the piano and low, so that the gold text sits on the dark front of it and not on the doll's skirt
    st1, st2 = _stand_spot(0) + Vector((-.55, -.50, .15)), _stand_spot(1) + Vector((.80, -.50, .15))
    where = {"stand1": st1, "stand2": st2, "level": S.level.location + Vector((0, 0, .20)), "arm": PIANO + Vector((ax, .1, KEY_TOP + .40))}
    stop = {"stand1": T_PUSH1 - .2, "stand2": T_PUSH1 - .2, "level": T_PUSH1 - .2, "arm": T_RESULT}
    for t0, name, o in S.signs:
        t1 = min([x for x, n, _ in S.signs if n == name and x > t0] + [stop[name]])
        if t0 <= t < t1 and on: kit.face(o, where[name] + sink)
        else: kit.vis(o, False)
