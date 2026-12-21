"""B02 Dice and a rulebook (STORYBOARD_BOTS.md lines 869-906, BP-C2).

Miami lists the legal moves of her hand against the 6 of hearts (three stands), rolls a die (face 2) and plays the move that the die names:
the king of spades covers the 6. Then the same hand goes to New York. A rulebook with two lit rules takes away stand 3 and stand 2,
and New York plays the 7 of hearts. At the end a gold line runs along the floor to the right.

The row B02 of story.py gives the times, the camera keys, the words and the plates. The plates ride on small anchors (kit.actor), which this scene
moves each frame to the thing that the plate names. The doll's own prop (cup, rulebook) is hidden: the scene uses the kit props of kit/dice.py."""
import math

from mathutils import Vector

ID = "B02"

# The camera of story.py is too close for this stage (the dolls fill the frame, the cards and the table are cut). This scene keeps the times of the
# story keys and sets its own places (az, el, dist, target, lens): the dolls, the stands and the game table stay in the frame.
CAM_A = (0, 24, 6.6, (0, 0, .8), 34)
CAM_M = (-12, 27, 6.5, (-1.15, -.45, .6), 34)
CAM_N = (12, 27, 6.5, (1.15, -.55, .6), 34)


def _push(c, k=.94): return (c[0], c[1], c[2] * k, c[3], c[4])


KEYS = [(0.0, *CAM_A), (2.0, *CAM_A), (3.0, *CAM_M), (6.0, *CAM_M), (11.0, *_push(CAM_M)), (12.5, *CAM_N), (15.0, *CAM_N), (20.5, *_push(CAM_N)),
        (22.5, *CAM_A), (24.0, *CAM_A)]

# ------------------------------------------------------------------ the fixed layout
PH, PR, LIFT = .12, 1.25, .003          # plinth height and radius of kit/citydolls.py; a flat thing sits LIFT over its surface
MIAMI, NYORK = (-1.90, .20), (1.90, .20)
YAW_M, YAW_N = 14.0, -14.0              # degrees
TABLE_XY = (0.0, -1.30)
HAND = ["7H", "9C", "KS", "6C", "JD"]   # the hand of the storyboard; the legal moves: 7H covers, KS covers (a trump), take the cards
ATTACK = "6H"
STAND_S = 1.6                           # the stands at 130 %: they must read against the dolls
STAND_R, STAND_ANG = 1.12, (-20.0, 0.0, 20.0)   # the stands stand on the plinth in front of the rack (rack radius .98): radius, angles
DIE_FACE, DIE_S = 2, 2.0                # the die shows face 2; scale of the die (a die of .05 is too small for the film)
BOOK_S, BOOK_YAW = 2.0, -35.0             # the rulebook at 200 %, turned toward the table and the camera
BOOK_XY = (1.05, -1.75)                 # on the floor, right of the game table and in front of the New York stands: no doll or stand hides it
GOLD = "#F2C14E"

# Times. The marks of story.py (kit.s.marks) give the main beats; the rest follows from them.
T_RACK, T_STANDS_M, T_STANDS_N = 2.0, 2.3, 15.0
T_SHIMMY, T_TIP, T_DIE, T_KING, T_REWIND, T_SLIDE = 6.0, 6.4, 7.4, 8.2, 11.0, 11.6
T_CHASE, T_RULE1, T_RULE2, T_SEVEN, T_LINE = 12.7, 15.6, 17.6, 19.4, 21.0


def pol(xy, yaw_deg, r, ang_deg, z=0.0):
    """A point of a plinth: radius r and angle ang (0 is the front of the doll, + goes right), the doll at xy turned by yaw_deg."""
    a = math.radians(ang_deg); y = math.radians(yaw_deg)
    x0, y0 = r * math.sin(a), -r * math.cos(a)
    return Vector((xy[0] + x0 * math.cos(y) - y0 * math.sin(y), xy[1] + x0 * math.sin(y) + y0 * math.cos(y), z))


class Stage:
    """All objects of B02. Made once in build()."""


def build(k):
    global kit, S
    kit = k; S = Stage(); m = kit.mats
    from kit import citydolls, dice, gametable, worlds
    S.mi, S.ny = citydolls.make(0), citydolls.make(1)
    for d in (S.mi, S.ny): d.rack.hand(HAND)                      # every card that a pose shows
    S.table = gametable.Table("game table", TABLE_XY, r=.70, seats=2)
    S.attack = kit.mesh.obj("attack card", kit.cards.small(ATTACK), kit.RIG)
    # The draw of the die. The story fixes the face to 2 (the king of trumps), so the draw is made and then not used: one named place to change.
    S.die_draw = kit.rng("B02.die").randint(1, 3)

    # ---- the dice cup, the die and the rulebook (kit/dice.py)
    S.cup = dice.Cup("dice cup", tuple(pol(MIAMI, YAW_M, 1.0, 80, PH + LIFT)), math.radians(-90), 1.5)
    S.die = dice.Die("die body", kit.RIG)
    S.book = dice.Book("rulebook", (*BOOK_XY, LIFT), math.radians(BOOK_YAW))
    S.book.lsize, S.book.plate_at, S.book.tilt = .09, (0, -.14, .02), .3

    # ---- the stands: three for each doll. Stand 1 holds the 7 of hearts, stand 2 the king of spades, stand 3 no card (a plate names it).
    S.stands = {}
    for who in ("m", "n"):
        S.stands[who] = [worlds.Stand(i + 1, c, key=f"{who} stand {i + 1}") for i, c in enumerate((["7H"], ["KS"], []))]
    kit.name("stand1", S.stands["n"][0]); kit.name("rack", S.mi.rack.e); kit.name("game_table", S.table.a.e)

    # ---- the anchors of the plates of story.py: each is a small actor that this scene moves to the thing that the plate names
    S.anc = {}
    for key, kw in (("song random", dict(plate_at=(0, 0, 0), lsize=.075)), ("song handwritten", dict(plate_at=(0, 0, 0), lsize=.075)),
                    ("stands", dict(plate_at=(0, 0, 0), lsize=.11, tilt=.2)), ("stand3", dict(plate_at=(0, 0, 0), lsize=.08, tilt=.2)),
                    ("die", dict(plate_at=(0, 0, 0), lsize=.10, tilt=.2)), ("pencil", dict(plate_at=(.50, -.05, .08), lsize=.10, tilt=.3))):
        S.anc[key] = kit.actor(key, (0, 0, 0), **kw)

    # ---- the hand that slides to New York: five cards in a fan, each in its own layer (a card is 0.006 thick)
    S.ghost = kit.hidden(kit.empty("ghost hand", kit.RIG))
    S.ghost_cards = [kit.mesh.obj(f"ghost card {j}", kit.cards.small(c), S.ghost) for j, c in enumerate(HAND)]

    # ---- the gold line: two boxes, a step down from the plinth and then right (the second lies over the corner of the first, in its own layer)
    gold = m.mat("b02 gold line", m.hexc(GOLD), 0, .35, 1, emit=m.hexc(GOLD), es=.5)
    S.line1 = kit.hidden(kit.box("gold line 1", .02, 1.0, .004, kit.RIG, gold, (0, 0, 0), 0))
    S.line2 = kit.hidden(kit.box("gold line 2", 1.0, .02, .004, kit.RIG, gold, (0, 0, 0), 0))


# ------------------------------------------------------------------ the pose
def _landing(dx, dy):
    """The point that doll.play() needs. It adds .006 and the card centre lands at card_z(0) + .009: the played card
    lies .003 over the top face of the 6 (its top is at card_z(0) + .003, the played card is .006 thick)."""
    return Vector((TABLE_XY[0] + dx, TABLE_XY[1] + dy, S.table.card_z(0, 1.0) + .003))


def _stands(t, who, rise0, sinks, slide=None):
    xy, yaw = (MIAMI, YAW_M) if who == "m" else (NYORK, YAW_N)
    for i, st in enumerate(S.stands[who]):
        a = rise0 + .2 * i
        s = kit.outb(kit.seg(t, a, a + .3)) * (1 - kit.sm(kit.seg(t, sinks[i], sinks[i] + .3)))
        p = pol(xy, yaw, STAND_R, STAND_ANG[i], PH + LIFT + .002)
        face = math.radians(yaw + STAND_ANG[i] * .6)
        if slide is not None and i == 1:
            fw = Vector((math.sin(face), -math.cos(face), 0)); p += fw * slide
        st.put(p, face, max(s, 1e-4) * STAND_S, s > 1e-3)


def pose(t):
    sm, seg, outb, lerp, bump = kit.sm, kit.seg, kit.outb, kit.lerp, kit.bump
    kit.stage(t, air=0)
    kit.look(*kit.keyed(t, KEYS))
    mi, ny = S.mi, S.ny
    kit.vis(mi.prop, False); kit.vis(ny.prop, False)              # the kit props take their place

    # ---- the dolls
    mi.set((*MIAMI, 0), math.radians(YAW_M)); mi.idle(t); mi.gesture(t, T_SHIMMY)
    ny.set((*NYORK, 0), math.radians(YAW_N)); ny.idle(t); ny.gesture(t, T_SEVEN - .5)
    mi.rack.hand(HAND); mi.rack.face(sm(seg(t, T_RACK, T_RACK + .4)))
    ny.rack.hand(HAND if t >= T_SLIDE + 1.0 else []); ny.rack.face(1.0)
    for d in (mi, ny):
        for c in d.rack.cards: c.location = (0, 0, .116)           # play() leaves the card where it was before its start

    # ---- the game table and the 6 of hearts
    S.table.put()
    S.attack.location = (TABLE_XY[0] - .02, TABLE_XY[1] + .01, S.table.card_z(0, 1.0)); S.attack.rotation_euler = (0, 0, .12)
    kit.vis(S.attack, True)

    # ---- cards of the two dolls: the king covers the 6 (Miami), the rewind takes it back, the 7 covers the 6 (New York)
    land = T_KING + .2 + .25 + .55
    tt = t
    if t >= T_REWIND: tt = land - (land - T_KING) * seg(t, T_REWIND, T_REWIND + .6) if t < T_REWIND + .6 else T_KING - 1
    mi.play(tt, 2, T_KING, _landing(.05, -.035))
    ny.play(t, 0, T_SEVEN, _landing(-.02, -.02))

    # ---- the dice cup and the die
    S.cup.put(); S.cup.tip(sm(seg(t, T_TIP, T_TIP + .3)))
    a = S.cup.e.matrix_basis @ Vector((.22, 0, .12)); b = S.cup.e.matrix_basis @ Vector((.22 + .33, 0, 0)); b.z = PH + LIFT + .025 * DIE_S + .0045
    S.die.roll(a, b, seg(t, T_DIE - .7, T_DIE), DIE_FACE, hop=.04); S.die.e.scale = (DIE_S, DIE_S, DIE_S)
    kit.vis(S.die.e, t >= T_DIE - .7)
    _anchor("die", b + Vector((.30, -.02, .16)), T_DIE <= t < T_REWIND)

    # ---- the stands. Miami: stand 2 slides, stands 1 and 3 sink after the king lands, stand 2 sinks last. New York: rule 1 takes stand 3, rule 2 stand 2.
    _stands(t, "m", T_STANDS_M, (land + .1, land + 1.1, land + .1), .12 * sm(seg(t, T_DIE, T_DIE + .3)))
    _stands(t, "n", T_STANDS_N, (T_SEVEN + 1.3, T_RULE2 + .2, T_RULE1 + .8))
    on_m, on_n = T_STANDS_M + .5 <= t < land + .1, T_STANDS_N + .5 <= t < T_RULE1 + .8
    who = (MIAMI, YAW_M) if on_m else (NYORK, YAW_N)
    _anchor("stands", pol(*who, STAND_R, -12, PH + .62), on_m or on_n)
    _anchor("stand3", pol(*who, 1.34, STAND_ANG[2] + 2, PH + .03), on_m or on_n)       # under stand 3, at the rim: clear of the die and the cup
    _anchor("song random", (MIAMI[0], -1.25, .10), t < 2.6); _anchor("song handwritten", (NYORK[0], -1.25, .10), t < 2.6)

    # ---- the hand that slides from Miami to New York
    _ghost(t)

    # ---- the rulebook
    S.book.put(s=BOOK_S)
    S.book.chase(seg(t, T_CHASE, T_CHASE + 1.2))
    S.book.light(0, sm(seg(t, 13.8, 14.2))); S.book.light(1, sm(seg(t, T_RULE2 - .3, T_RULE2 + .1)))
    if t < T_RULE2 - .6: S.book.pencil_at(None, 0, seg(t, 13.8, 14.3), bump(seg(t, T_RULE1, T_RULE1 + .4)))
    else: S.book.pencil_at(0, 1, seg(t, T_RULE2 - .6, T_RULE2 - .1), bump(seg(t, T_RULE2, T_RULE2 + .4)))
    tip = S.book.e.matrix_basis @ (S.book.page.matrix_basis @ S.book.pencil.location)
    _anchor("pencil", tip, T_SLIDE <= t < 20.8)

    # ---- the gold line
    _line(t)


def _anchor(name, p, on):
    """Puts the anchor of a plate at p, or hides it. Its plate comes from story.py."""
    a = S.anc[name]
    if on: a.put(loc=Vector(p))
    else: a.put(show=False)
def _ghost(t):
    """The copy of the hand goes from Miami's plinth to New York's along the rim of the plinths (above the racks, clear of the dolls), crosses the
    floor behind the game table, and comes up on the other rim. On a plinth it hovers at z .21 (over the racks); on the floor it lies at .008."""
    u = kit.seg(t, T_SLIDE, T_SLIDE + 1.0)
    on = T_SLIDE <= t < T_SLIDE + 1.15
    kit.vis(S.ghost, on)
    if not on: return
    r = 1.14
    way = [pol(MIAMI, YAW_M, r, a) for a in (0, 50, 95)] + [pol(NYORK, YAW_N, r, a) for a in (-95, -50, 0)]
    L = [0.0]
    for p, q in zip(way, way[1:]): L.append(L[-1] + (q - p).length)
    d = kit.sm(u) * L[-1]
    k = max(i for i in range(len(L) - 1) if L[i] <= d or i == 0)
    p = way[k].lerp(way[k + 1], (d - L[k]) / (L[k + 1] - L[k]))
    near = min((p.xy - Vector(MIAMI)).length, (p.xy - Vector(NYORK)).length)
    z = kit.lerp(.008, .21, kit.sm(kit.seg(1.75 - near, 0, .30)))
    S.ghost.location = (p.x, p.y, z)
    S.ghost.scale = (1, 1, 1) if t < T_SLIDE + 1.0 else (max(1e-3, 1 - (t - T_SLIDE - 1.0) / .15),) * 3
    for j, c in enumerate(S.ghost_cards):
        c.location = (0, (j - 2) * .045, j * .0085); c.rotation_euler = (0, 0, math.pi / 2 + (j - 2) * .10)


def _line(t):
    """A gold line: it leaves the front of New York's plinth, goes down to y -1.45 and runs right off the stage. 0.003 over the floor."""
    g = kit.sm(kit.seg(t, T_LINE, T_LINE + 1.5)); y0 = NYORK[1] - PR - .04; y1 = -1.45; x0 = NYORK[0]
    L1, L2 = y0 - y1, 6.8; grow = g * (L1 + L2)
    a = min(grow, L1); b = max(0.0, grow - L1)
    kit.vis(S.line1, a > 1e-3); kit.vis(S.line2, b > 1e-3)
    if a > 1e-3: S.line1.scale = (1, a, 1); S.line1.location = (x0, y0 - a / 2, .003)
    if b > 1e-3: S.line2.scale = (b + .01, 1, 1); S.line2.location = (x0 - .01 + (b + .01) / 2, y1, .009)      # the second box lies .002 over the first, in its own layer
