"""B14a The one-card bot (STORYBOARD_BOTS.md "B14a", BP-G1). The trial doll attacked with exactly one card and said "done" at once; it chose
that card by a random draw (BF210). Its rack of 5 cards holds three sixes: a draw picks one. The card goes through a wooden chute with one slot
and slides to the table, a desk bell rings, the two other sixes tilt forward and fall back. The defender covers the six with one card, the round
ends and the hand stays full. Then the doll and the chute hop into the crate.
Until story.py has the captions of B14a (WP0c), ROW below has the times and the words of the storyboard."""
import math

from mathutils import Vector

from kit import trial_g1 as G

ID = "B14a"
LEN = 8.0
BOARD = ("one_card", "July 2025")
HAND = ["6H", "KC", "6S", "9D", "6C"]
T_DRAW, T_SLIDE, T_COVER, T_ROUND, T_END = 0.5, 1.6, 3.2, 4.2, 6.0
KH2 = (74, 34, 3.3, (0.40, -0.60, 0.80), 38)      # the doll, the chute and the table together (shelf.KH hides the table behind the doll)


def _row():
    from kit import shelf
    keys = [G.key(0, shelf.KW), G.key(.5, shelf.KW), G.key(2.2, KH2), G.key(5.5, KH2), G.key(6.5, shelf.KV), G.key(7.2, shelf.KW), G.key(LEN, shelf.KW)]
    return G.standin(ID, "The one-card bot", LEN, keys,
                     [("TITLE", .4, LEN, "One card"), ("CAP", .4, 3.0, "It played one card for each attack. Then it stopped."),
                      ("CAP", 3.2, 6.0, "One card is easy to cover. Its hand stayed full.")],
                     [(1.0, "name_board", "one_card"), (6.4, "crate", "removed, 5 January 2026")], [(2.0, "chute"), (2.0, "trial_doll"), (7.0, "crate")],
                     tables=dict(toy="chute", end="crate", board=BOARD))


ROW = G.row_for(ID, _row)


def build(k):
    global kit, S, toy, picks, T, cards_
    from kit import shelf
    kit = k
    word, date = (getattr(kit.s, "tables", {}).get("board") or BOARD)
    S = shelf.stage(kit, ID, seats=3, word=word, date=date, mark="1")
    G.set_hand(S, HAND)
    toy = G.Chute(S.table)
    sixes = [i for i, c in enumerate(HAND) if c[0] == "6"]
    r = kit.rng("B14a.card"); pick = sixes[r.randrange(len(sixes))]
    picks = (pick, [i for i in sixes if i != pick])
    S.cover = G.card_at("defender cover", "QD")
    S.refill = G.card_at("refill", "8C")


def pose(t):
    from kit import shelf
    seg, sm, bump, lerp = kit.seg, kit.sm, kit.bump, kit.lerp
    kit.stage(t, show=False, past=False, **kit.world.air_kw("grey-blue", t))
    S.put(t, ruler=False, doll=False)
    u = G.arrive(S, t)
    toy.put(s=max(1e-3, kit.outb(seg(t, .3, .8))), show=u > 1e-3)
    S.aim(toy.centre, kit.sm(seg(t, .6, 1.2)) * (1 - kit.sm(seg(t, T_END, T_END + .5))))
    pick, others = picks
    ci, yaw = G.rack_centre(S, pick)
    # the draw: the card rises, the chute takes it, it slides down the ramp onto the table
    top_w, top_rot = toy.card_pose(2, 0, 1)                                        # t = 2 is after the slide: the lower end; the top end is below
    top_w = G.W(toy, toy.card_top + Vector((0, 0, .0))); top_rot = (-math.pi / 2 - toy.TILT, 0, toy.rot.z)
    top_w = toy.card_pose(-1, 0, 1)[0]
    end_w = toy.card_pose(2, 0, 1)[0]; inward = Vector((-math.sin(toy.rot.z), math.cos(toy.rot.z), 0))
    table_c = end_w + inward * .21; table_c.z = S.table.top_z + G.GAP + .004
    for i in range(5):
        root = S.rack.cards[i]
        if u < 1: S.rack.pose_card(i, t, 1e9, (0, 0, 0)); continue
        if i == pick:
            if t < T_DRAW: S.rack.pose_card(i, t, 1e9, (0, 0, 0))
            elif t < T_SLIDE:       # toss over the doll's head to the top of the chute
                G.fly(root, t, T_DRAW, T_SLIDE - T_DRAW - .1, ci, top_w, (0, 0, yaw), top_rot, ctrl=G.over(ci, top_w, 2.6))
            elif t < T_SLIDE + .4:
                c, r = toy.card_pose(t, T_SLIDE, .4); G.lay(root, c, r)
            else:
                G.lay(root, table_c, G.flat(toy.rot.z))
        elif i in others:       # the two other sixes tilt forward and fall back
            S.rack.pose_card(i, t, 1e9, (0, 0, 0)); tl = kit.span(t, T_SLIDE + .2, T_SLIDE + 1.6, .35, .45)
            a, p = S.rack.rest[i]; root.rotation_euler = (-math.radians(30) * tl, 0, S.rack.yaw + a)
        else: S.rack.pose_card(i, t, 1e9, (0, 0, 0))
    toy.bell(t, T_SLIDE + .45)
    # the defender (a grey doll) covers the six with one card; the grey dolls drop a card each and hop; the rack refills
    d = S.opponents[0]
    ad = d.loc
    cov = S.cover; sc = table_c + Vector((.02, .03, .009))
    show = t >= T_COVER
    kit.vis(cov, show)
    if show: G.fly(cov, t, T_COVER, .4, ad + Vector((0, 0, .75)), sc, (0, 0, 0), G.flat(toy.rot.z), h=.3)
    if t > T_ROUND + .6 and S.rack.cards[pick] is not None and u >= 1 and t < T_END:
        k_ = kit.outb(seg(t, T_ROUND + .6, T_ROUND + 1.0)); kit.vis(S.refill, True); G.lay(S.refill, ci, (0, 0, yaw)); S.refill.scale = (k_, k_, k_)
    else: kit.vis(S.refill, False)
    for j, o in enumerate(S.opponents):
        hop = kit.span(t, T_ROUND + .1 * j, T_ROUND + .6 + .1 * j, .2, .2)
        o.put(o.loc + Vector((0, 0, .12 * hop)))
    # the end
    if S.leave(t, T_END, "crate", toy):         # in the crate: the seat stays empty (the KW border)
        S.doll.put(Vector((0, -shelf.SEAT_R, 0)), s=1e-3); S.rack.put(s=1e-3); toy.put(s=1e-3)
        kit.vis(S.rack.cards[pick], False); kit.vis(cov, False)
