"""B14d NEAT (STORYBOARD_BOTS.md "B14d", BP-G1c).

A small net gave one score to each legal move from eight hand-made features, and evolution bred the nets by their win rates.
Beat 1: three candidate cards lift; a strip of 8 cream beads flies from each card into the net of the doll's jar, the nodes light from left
to right and a number flag rises over the card; the doll plays the best card. Beat 2: the camera goes to the breeding rack: a marble drops in
each of the 12 jars, the 6 worst jars go dark and sink, and a changed copy of each of the other 6 rises in an empty place (three waves).
Beat 3: the best jar's bead on the place ruler rises a little in each wave and stops under the line "search"; the doll and the rack hop
into the crate. Each scene starts and ends on the key KW (film manager 3).
Until story.py has the captions of B14d (WP0c), ROW has the times and the words of the storyboard."""
import math

from mathutils import Vector

from kit import shelf, state, trial_g1 as G
from kit.ease import bump, lerp, outb, seg, sm
from kit.actor import Actor
from kit.mesh import ball, box, empty, text
from kit.trial_g2 import KV, KW, Run, fx, fxv, has_row, make_row

ID = "B14d"
LEN = 10.0
KN1 = (-4, 28, 4.2, (0.7, -0.8, 0.9), 36)              # the doll's cards, its jar and the rack in one frame
KN2 = (14, 22, 3.5, (1.60, -0.40, 1.0), 40)           # the rack
TOY = shelf.TOY_AT
CARDS = (0, 2, 4)                                      # the rack cards that are the three candidates
SCORES = [fxv("BF213e.a", .31), fxv("BF213e.b", .74), fxv("BF213e.c", .52)]
BEST = max(range(3), key=lambda i: SCORES[i])
JAR = 5                                                # the doll's jar: one jar of the rack
T_STRIP, T_PLAY = 1.0, 2.8                              # the first strip leaves at 0.9 s (0.7 s apart); the best card is played at 3.0 s
T_MARB, T_DARK, T_WAVE, WAVE_S, T_END = 3.5, 4.0, 4.0, 1.0, 8.4
RULER_V = (4.0, 3.5, 3.1, 2.8)                         # the best jar's place on the ruler: the start and after each wave
SEARCH = 2.0                                           # the line "search" on the ruler: a place above (better than) every value of RULER_V


def _row():
    keys = [(0, KW), (.3, KW), (.8, KN1), (3.2, KN1), (3.9, KN2), (7.3, KN2), (8.0, KV), (8.9, KV), (9.6, KW), (LEN, KW)]
    return make_row(ID, "NEAT", LEN, keys,
                    caps=[(.4, "A small net gave each legal move one score. The best score played.", 3.4),
                          (3.7, "Evolution bred the nets: the winners had children with small changes.", 7.3)],
                    plates=[(3.7, "breeding_rack", "fitness: wins against New York bots, %d to %d seats" % (fxv("BF213.lo", 2), fxv("BF213.hi", 8))),
                            (8.0, "crate", "it stopped below the search bots. Deleted " + fx("BF213.date", "7 July 2026"))],
                    sounds=[(.4, "bead clicks"), (3.9, "marbles"), (8.5, "lid close")])


if not has_row(ID): ROW = _row()


def build(k):
    global kit, R, S, toy, beads, flags, lights, jarA
    kit = k
    M = G._m()
    word, date = (getattr(kit.s, "tables", {}).get("board") or ("neat", fx("BF213.added", "December 2025")))
    R = Run(kit, ID, seats=4, word=word, date=date, ruler_n=4, ruler_label="neat"); S = R.S
    S.crate.lsize = .08; S.crate.plate_at = (0, -.60, .80); S.crate.tilt = .35
    G.mark_dna(S.doll)
    G.set_hand(S, ["9H", "6S", "QD", "7C", "KS"])
    toy = G.BreedRack(loc=TOY)
    jarA = Actor("jar", (TOY[0], TOY[1], 1.38), lsize=.05, plate_at=(0, -.15, .08))
    # the beads: 8 cream beads a strip, one strip a candidate card
    beads = [[ball(f"feature bead {i}.{j}", .03, toy.e.parent, M["lit"], (0, 0, 0)) for j in range(8)] for i in range(3)]
    for b in beads:
        for o in b: state.hidden(o)
    # the nodes of the doll's jar light up: 8 lit balls over the 8 nodes (4, 3, 1 in 3 columns), left to right
    lights = []
    for cx, zs in ((-.04, [(.045 - .03 * i) for i in range(4)]), (0.0, [.03 - .03 * i for i in range(3)]), (.04, [0.0])):
        for z in zs:
            lights.append(state.hidden(ball("lit node", .0135, toy.jars[JAR], M["glow"], (cx, 0, .10 + z))))
    # the three score flags: a cream card with the number, on a post
    flags = []
    for i, v in enumerate(SCORES):
        fa = Actor(f"flag{i + 1}", (0, 0, 0), lsize=.045, plate_at=(0, -.03, .16)); f = fa.e
        box("flag post", .006, .006, .20, f, M["wood"], (0, 0, 0), .001)
        box("flag cloth", .17, .004, .08, f, M["cream"], (0, -.006, .16), .004)
        flags.append(f)
    # the line "search" on the ruler: a gold bar over the place SEARCH, with its word
    r = S.ruler; sb = box("search line", .16, .004, .01, r.e, M["gold"], (-.01, -.014, r.z(SEARCH) - .005), 0)
    Actor("ruler", (shelf.RULER_AT[0], shelf.RULER_AT[1], r.z(SEARCH)), lsize=.045, plate_at=(-.30, -.03, 0))
    state.vis(r.value, False)


CAM = [(0, *KW), (.3, *KW), (.8, *KN1), (3.2, *KN1), (3.9, *KN2), (7.3, *KN2), (8.0, *KV), (9.0, *KV), (9.8, *KW), (LEN, *KW)]


def _cam(t):
    az, el, d, tg, mm = kit.keyed(t, CAM)
    return az, el, d, tg, mm


def _curve(a, b, k, up=1.5):
    """A point at share k of a bow from a to b that rises over the doll."""
    c = (Vector(a) + Vector(b)) / 2 + Vector((0, 0, up))
    return Vector(a) * (1 - k) ** 2 + c * 2 * k * (1 - k) + Vector(b) * k * k


def pose(t):
    seg_, sm_ = seg, sm
    k = R.begin(t, ruler=t >= 7.0)
    kit.look(*_cam(t))
    S.aim(TOY, seg_(t, 3.4, 4.0) * (1 - seg_(t, 7.2, 7.8)))
    # the toy rides with the doll at the end (the stage's own ride puts the toy against the doll; the rack is large, so it goes beside it)
    u_end = seg_(t, T_END, T_END + .7)
    toy.put(show=k > 1e-3 and u_end <= 0); jarA.put(show=k > 1e-3 and u_end <= 0)
    if k > 1e-3 and u_end > 0:
        c = Vector(shelf.CRATE_AT); d0 = Vector((0, -shelf.SEAT_R, 0)); u = u_end
        p = d0.lerp(c, sm_(seg_(u, 0, .7))) + Vector((0, 0, .9 * sm_(seg_(u, 0, .35)) - .85 * sm_(seg_(u, .7, 1))))
        s = lerp(1, .35, sm_(seg_(u, 0, .6)))
        w = sm_(seg_(u, 0, .35))
        loc = Vector(TOY).lerp(p + Vector((.80 * s, 0, 0)), w); sc = lerp(1, .8 * s, w)
        toy.put(loc, s=max(sc, 1e-3), show=u < 1)
    gone = R.finish(t, T_END, "crate", None)
    # ---- the cards: three lift; the best one flies to the table at T_PLAY
    if k > 1e-3 and not gone:
        for i in range(5):
            if i in CARDS and CARDS.index(i) == BEST:
                R.lift_card(i, t, .3, T_PLAY, (0, -.30, S.table.top_z))
            elif i in CARDS:
                R.lift_card(i, t, .3 + .1 * CARDS.index(i), 1e9, (0, 0, 0))
            else:
                S.rack.pose_card(i, t, 1e9, (0, 0, 0))
    # ---- beat 1: strips of 8 beads fly from each candidate card to the jar; the nodes light; the flags rise
    jar_p = toy.jar_at(JAR, .06)
    nlit = 0
    for n, ci in enumerate(CARDS):
        c0, _ = G.rack_centre(S, ci); a = c0 + Vector((0, 0, .26)); t0 = T_STRIP + .5 * n
        for j, o in enumerate(beads[n]):
            u = seg_(t, t0 + .04 * j, t0 + .04 * j + .45)
            on = 0 < u < 1 and k > 1e-3
            state.vis(o, on)
            if on: o.location = _curve(a, jar_p, sm_(u), 1.7)
        u_last = seg_(t, t0 + .3, t0 + .75)
        if 0 < u_last < 1: nlit = max(nlit, 1)
        # the flag over the card
        uf = outb(seg_(t, t0 + .55, t0 + .9)) * (1 - sm_(seg_(t, T_PLAY + .6, T_PLAY + 1.0)))
        f = flags[n]; vis = uf > .08 and k > 1e-3 and not gone
        state.vis(f, vis)
        if vis:
            lift = .12 * sm_(seg_(t, .3, .55)) if (n != BEST or t < T_PLAY) else 0
            f.location = Vector((c0.x, c0.y, c0.z + .04 + lift))
            f.scale = (uf, uf, uf)
    # the nodes: a left-to-right sweep (0.4 s) at each strip's landing
    sweeps = [T_STRIP + .5 * n + .35 for n in range(3)]
    for i, o in enumerate(lights):
        on = any(s0 + .05 * i <= t < s0 + .05 * i + .30 for s0 in sweeps)
        state.vis(o, on and k > 1e-3 and u_end <= 0)
    # ---- beat 2: marbles, the dark jars, the waves
    for p in range(12):
        dark = t >= T_DARK and p >= 6
        drop = seg_(t, T_MARB + .05 * p, T_MARB + .05 * p + .2)
        hide = k <= 1e-3 or u_end > 0 or t < .5
        sink = 0.0
        child = False
        scale_z = 1.0
        if p >= 6:                  # the six worst places: dark, then they sink into the shelf; each wave a changed copy rises there
            q = (t - T_WAVE) / WAVE_S
            if t < T_DARK: scale_z = 1.0
            elif q < 0: scale_z = 1 - sm_(seg_(t, T_DARK, T_DARK + .2))
            else:
                ph = q - math.floor(q)
                if q >= 3: ph, w_i = 1.0, 2
                else: w_i = int(q)
                scale_z = sm_(seg_(ph, .45, 1.0)) if w_i >= 0 else 0
                if w_i > 0: scale_z = (1 - sm_(seg_(ph, 0, .35))) if ph < .4 else sm_(seg_(ph, .45, 1.0))
                child = True; dark = False
        marble_on = (drop > 0 and (p < 6 or t < T_DARK + .2)) and not child
        toy.pose_jar(p, 1.0 if dark else 0.0, 0.0, child, (drop if marble_on else 0.0), hide=hide)
        toy.jars[p].scale = (1, 1, max(scale_z, 1e-3))
        if hide: state.vis(toy.jars[p], False)
        else: state.vis(toy.jars[p], scale_z > .12)
    # ---- beat 3: the best jar's bead on the place ruler
    q = max(0.0, (t - T_WAVE) / WAVE_S); wv = min(3.0, q)
    place = lerp(RULER_V[0], RULER_V[1], sm_(seg_(wv, 0, 1))) if wv < 1 else lerp(RULER_V[1], RULER_V[2], sm_(seg_(wv, 1, 2))) if wv < 2 else lerp(RULER_V[2], RULER_V[3], sm_(seg_(wv, 2, 3)))
    S.ruler.set(place)
