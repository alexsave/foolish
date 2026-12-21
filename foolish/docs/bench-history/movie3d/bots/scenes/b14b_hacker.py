"""B14b Hacker (STORYBOARD_BOTS.md "B14b", BP-G1b).
The trial doll (dark glasses) read each player's hand and searched each way to cover: a test opponent with an unfair view (BF211).
A brass periscope rises at the table centre and turns its three arms to the two grey dolls' hands and to the deck; the backs of the grey dolls'
cards turn to glass. An attack of two cards lands, a small wire tree grows from the trial doll's side of the table, three leaves go dark and one
stays gold, and the doll covers with that pair. A red referee card drops on the table, and the doll and the periscope slide to the research shelf.
The times come from story.py (s.marks of B14b); the stand-in row below is used only while the story row has no captions."""
import math

from mathutils import Euler, Vector

from kit import mats, shelf, state
from kit import trial_g1 as G
from kit.actor import Actor
from kit.ease import lerp, outb, seg, sm
from kit.mesh import box

ID = "B14b"
LEN = 10.0
BOARD = ("hacker", "July 2025")
HAND = ["6H", "KC", "7S", "9D", "JC"]
GREY_A, GREY_B = ["7D", "JS", "8H", "QC"], ["6S", "TD", "9H", "AC"]
KHB = (66, 34, 3.6, (0.05, -0.30, 0.75), 40)      # the doll, the table, the tree and the attack together (shelf.KH hides the table behind the doll)
M = dict(rise=.4, arms=.8, glass=1.6, attack=4.2, tree=4.6, dark=6.0, play=6.6, unfair=7.6, slide=8.2)
ATK = Vector((-.03, .20, 0))            # where the attack of two cards lies (x, y on the table)
TREE_AT = (.20, -.22)
DECK_AT = (-.20, -.10)
HAND_R = .40


def _row():
    keys = [G.key(0, shelf.KW), G.key(1.0, shelf.KT(Vector((0, 0, .85)))), G.key(4.0, shelf.KT(Vector((0, 0, .85)))), G.key(4.4, KHB), G.key(7.5, KHB),
            G.key(8.0, shelf.KV), G.key(9.0, shelf.KV), G.key(9.8, shelf.KW), G.key(LEN, shelf.KW)]
    return G.standin(ID, "Hacker", LEN, keys,
                     [("TITLE", .4, LEN, "Hacker"), ("CAP", .4, 3.9, "It looked at each player's cards."),
                      ("CAP", 4.2, 8.3, "With no hidden cards it tried each way to cover and took the best.")],
                     [(4.6, "wire_tree", "each leaf: one way to cover"), (8.2, "side_shelf", "a test opponent only: it has no city")],
                     [(3.0, "periscope"), (6.5, "wire_tree"), (9.0, "side_shelf")], tables=dict(toy="periscope", end="shelf", board=BOARD))


ROW = G.row_for(ID, _row)


def build(k):
    global kit, S, toy, hands, tree, wt, ref, deck, glass_mid, glass_full
    kit = k
    word, date = (getattr(kit.s, "tables", {}).get("board") or BOARD)
    S = shelf.stage(kit, ID, seats=3, word=word, date=date, mark=None)
    state.name("side_shelf", S.shelf); state.ACTORS["side_shelf"] = S.shelf
    G.mark_glasses(S.doll)
    G.set_hand(S, HAND)
    top = S.table.top_z
    toy = G.Periscope(top)
    glass_mid = mats.glass("g1 hand glass mid", (.80, .88, 1.0), .55); glass_full = mats.glass("g1 hand glass full", (.80, .88, 1.0), .16)
    hands = []
    for j, (o, names) in enumerate(zip(S.opponents, (GREY_A, GREY_B))):
        a = math.atan2(o.loc.x, -o.loc.y)
        c = Vector((math.sin(a), -math.cos(a), 0)) * HAND_R
        hands.append(G.Hand(f"grey hand {j}", names, c, a, mats.BACK))
    deck = box("deck", .07, .10, .03, G.RIG, mats.BACK, (DECK_AT[0], DECK_AT[1], top + G.GAP), .004)
    wt = Actor("wire_tree", (TREE_AT[0], TREE_AT[1], top + G.GAP), centre=(0, 0, .17), lsize=.08, plate_at=(0, -.30, .55))
    tree = G.WireTree("wire tree", wt.e, 1.3)
    ref = Actor("referee_card", (0, -.40, 0), centre=(0, 0, top + .01), lsize=.05, plate_at=(0, -.18, top + .12))
    box("referee card", .10, .14, .004, ref.e, G._m()["ref"], (0, 0, top + G.GAP), .001)


def _middle(r):
    return Vector(r.location) + Euler(r.rotation_euler).to_matrix() @ Vector((0, 0, .116))


def pose(t):
    kit.stage(t, show=False, past=False, **kit.world.air_kw("grey-blue", t))
    S.put(t, ruler=False, doll=False)
    top = S.table.top_z
    u = G.arrive(S, t)
    ru = sm(seg(t, M["rise"], M["rise"] + .4))
    toy.put(s=max(1e-3, kit.outb(seg(t, .15, .5))), show=u > 1e-3)
    toy.rise(ru)
    S.aim(toy.centre, kit.sm(seg(t, .3, 1.0)) * (1 - kit.sm(seg(t, M["slide"] + .4, M["slide"] + 1.0))))
    for i, tg in enumerate((hands[0].centre + Vector((0, 0, top + .15)), hands[1].centre + Vector((0, 0, top + .15)), Vector((*DECK_AT, top + .03)))):
        toy.aim(i, tg, seg(t, M["arms"] + .2 * i, M["arms"] + .2 * i + .3))
    # the grey hands: the backs turn to glass in a wave (0.5 s)
    for j, h in enumerate(hands):
        h.put(top, show=u >= 1)
        for i, r in enumerate(h.roots):
            w = seg(t, M["glass"] + .12 * (i + 4 * j) / 2 - .0, M["glass"] + .12 * (i + 4 * j) / 2 + .15)
            r.children[0].data.materials[2] = glass_full if w >= 1 else (glass_mid if w > 0 else mats.BACK)
    # the attack: two cards of grey hand 0 fly to the table middle
    atk = []
    for n, ci in enumerate((1, 2)):
        r = hands[0].roots[ci]; dst = Vector((ATK.x + (n - .5) * .20, ATK.y, top + .006)); atk.append(dst)
        if t >= M["attack"]:
            A = _middle(r); G.fly(r, t, M["attack"] + .05 * n, .4, A, dst, tuple(r.rotation_euler), G.flat(0), h=.18)
    # the tree grows from the trial doll's side; leaves: three dark, one gold
    tg = outb(seg(t, M["tree"], M["tree"] + .6)) * (1 - sm(seg(t, M["unfair"] - .8, M["unfair"] - .5)))
    wt.put(s=max(1e-3, tg), show=tg > 1e-3); state.vis(tree.e, tg > 1e-3)
    for i in range(4):
        d = seg(t, M["dark"] + .1 * i, M["dark"] + .1 * i + .1)
        tree.leaf(i, 2 if i == 2 and d > 0 else (1 if d > 0 else 0))
    # the doll covers with two cards from its rack
    for i in range(5):
        if u < 1 or t >= M["slide"]: S.rack.pose_card(i, t, 1e9, (0, 0, 0)); continue
        if i in (2, 3):
            n = i - 2; S.rack.pose_card(i, t, M["play"] + .1 * n, Vector((ATK.x + (n - .5) * .20, ATK.y, top)), 1)
        else: S.rack.pose_card(i, t, 1e9, (0, 0, 0))
    # the referee card drops (0.4 s) in front of the doll
    dz = 1.2 * (1 - kit.outb(seg(t, M["unfair"], M["unfair"] + .4)))
    ref.put(loc=Vector((0, -.40, dz)), show=t >= M["unfair"])
    # the end: the doll and the periscope slide to the research shelf (0.7 s)
    gone = S.leave(t, M["slide"], "shelf", None)
    uu = seg(t, M["slide"], M["slide"] + .7)
    if t >= M["slide"] and not gone:
        for r in S.rack.cards: kit.vis(r, False)
        d0 = Vector((0, -shelf.SEAT_R, 0)); p = d0.lerp(S.shelf.top(), sm(uu)); s = lerp(1, .5, sm(uu))
        toy.put(p + Vector((.45, 0, -S.table.top_z * s)), s=s)
    if gone:
        S.doll.put(Vector((0, -shelf.SEAT_R, 0)), s=1e-3); S.rack.put(s=1e-3); toy.put(s=1e-3)
        for r in S.rack.cards: kit.vis(r, False)
        for h in hands: h.put(top, show=False)
        kit.vis(deck, False); ref.put(show=False)
    else: kit.vis(deck, u >= 1)
