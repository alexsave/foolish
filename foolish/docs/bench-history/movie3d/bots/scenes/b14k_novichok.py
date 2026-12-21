"""B14k Novichok (STORYBOARD_BOTS.md 1724-1737, BP-G2).
St. Petersburg with the honesty removed: a mirror shows each grey doll's cards, the top three cards of the deck turn to glass, three equal toy tables show the
same true hands. Beside them an honest St. Petersburg has three different tables. Red crosses show the repeated wrong guess: on all three equal tables, on one
different table. The honest slider stands above the cheat slider. The mask fades; the doll and the mirror hop into the crate.
Changes: the table rows stand at y -1.85 (cheat) and y -2.75 (honest), clear of the rack; the slider values are example places with no printed number (the
repository has no numbers for it); the honest doll stands with its own three tables in front."""
import math
from mathutils import Vector
from kit import citydolls, shelf, worlds
from kit.ease import bump, lerp, outb, seg, sm
from kit.trial_g2 import KV, KW, Cross, Fan, GlassDeck, Mirror, Run, fx, has_row, make_row

ID = "B14k"; LEN = 10.0
KT2 = (8, 26, 5.6, (.8, -2.0, .4), 36)
CX = [Vector((.9 + .8 * i, -1.85, 0)) for i in range(3)]; HX = [Vector((.9 + .8 * i, -2.75, 0)) for i in range(3)]
HANDS = [[["AH", "7S", "KD"], ["9C", "QH", "6D"], ["JS", "10H", "8C"]]] * 3


def _row():
    keys = [(0, KW), (.4, KW), (.8, shelf.KT((1.6, -.4, .3))), (3.5, shelf.KT((1.6, -.4, .3))), (3.9, KT2), (7.5, KT2), (8.0, KV), (9.0, KV), (9.7, KW), (LEN, KW)]
    return make_row(ID, "Novichok", LEN, keys,
                    caps=[(.4, "A test: St. Petersburg, but it sees each hand and the next cards.", 3.4), (3.7, "With three or more players the honest bot still placed better.", 5.5)],
                    notes=[(5.6, 7.4, "Each true world repeats the same wrong guess of the others' moves.")],
                    plates=[(4.0, "cheat_row", "sees all"), (4.2, "honest_row", "honest"), (8.0, "crate", "research only. Deleted " + fx("BF97.date", "11 October 2026"))],
                    sounds=[(1.0, "glint"), (4.4, "click"), (8.6, "lid close")])


if not has_row(ID): ROW = _row()


def build(k):
    global kit, R, S, mirror, deck, fans, cheat, honest, hsp, crosses, hcross, bead, anchors
    kit = k
    R = Run(kit, ID, seats=3, word="novichok", date=fx("BF220.date", "6 July 2026"), mark="mask", ruler_label="places"); S = R.S
    mirror = Mirror("novichok_mirror", shelf.TOY_AT); deck = GlassDeck(loc=(0, .15, S.table.top_z + .003))
    from kit.trial_g2 import Fan
    fans = [Fan(f"hand {i}", ["AH", "7S", "KD"]) for i in range(2)]
    EQ = [["AH", "7S", "KD"], ["9C", "QH", "6D"], ["JS", "TH", "8C"]]
    DIFF = [[["AH", "7S", "KD"], ["9C", "QH", "6D"], ["JS", "TH", "8C"]], [["6H", "7C", "KS"], ["9D", "QS", "6H"], ["JC", "TD", "8S"]], [["7H", "8S", "KH"], ["9C", "QC", "6S"], ["JD", "9S", "8D"]]]
    cheat = [worlds.World(3, f"equal table {i}", hands=EQ) for i in range(3)]
    honest = [worlds.World(3, f"other table {i}", hands=DIFF[i]) for i in range(3)]
    hsp = citydolls.make(6, scale=.6 / 2.2, plinth=False)
    crosses = [Cross(f"cheat cross {i}", (CX[i].x, CX[i].y, .75)) for i in range(3)]; hcross = Cross("honest cross", (HX[1].x, HX[1].y, .75))
    anchors = [kit.actor("cheat_row", (CX[1].x, CX[1].y + .3, 0), plate_at=(0, -.2, .9), lsize=.06), kit.actor("honest_row", (HX[1].x, HX[1].y + .3, 0), plate_at=(0, -.2, .9), lsize=.06)]
    from kit.mesh import ball
    from kit.mats import GOLD
    bead = ball("honest bead", .035, S.ruler.e, GOLD, (.075, 0, S.ruler.z(1)))


def pose(t):
    R.begin(t, ruler=True)
    S.aim(shelf.TOY_AT, seg(t, 1.0, 1.5) * (1 - seg(t, 3.5, 4.0)))
    mirror.put()
    # the mirror turns to each grey doll (0.4 s each); the cards show in the mirror
    from kit.transformer import seat_angles
    for j in range(2):
        a = seat_angles(3)[j + 1]; c = Vector((shelf.SEAT_R * math.sin(a), -shelf.SEAT_R * math.cos(a), 0)); d = Vector((-math.sin(a), math.cos(a), 0))
        fans[j].put(c + d * .45 + Vector((0, 0, 0)), rot=(0, 0, -a), show=True)
        on = seg(t, .8 + 1.0 * j, 1.2 + 1.0 * j) * (1 - seg(t, 1.2 + 1.0 * j, 1.6 + 1.0 * j) * 0)
        fans[j].faces(1.0 if .9 + j < t < 1.7 + j else 0.0)
    yaw = -sm(seg(t, .8, 1.2)) * 1.0 + sm(seg(t, 1.9, 2.3)) * 2.0 - sm(seg(t, 2.9, 3.3)) * 1.0
    mirror.turn(yaw)
    deck.put(); deck.glass(sm(seg(t, 2.0, 2.5)))
    # the cheat tables: equal; the honest doll with different tables
    hs = sm(seg(t, 3.6, 4.2)) * (1 - sm(seg(t, 8.4, 8.9)))
    cs = sm(seg(t, .8, 1.4)) * (1 - sm(seg(t, 8.4, 8.9)))
    for i, w in enumerate(cheat): w.put(CX[i], 0.0, s=1.5 * max(cs, 1e-3), show=cs > 1e-3); w.deal(1.0)
    for i, w in enumerate(honest): w.put(HX[i], 0.0, s=1.5 * max(hs, 1e-3), show=hs > 1e-3); w.deal(1.0)
    hsp.set(Vector((.1, -2.75, 0)), 0.0, s=max(hs, 1e-3), show=hs > 1e-3)
    for i, c in enumerate(crosses): c.put(show=False) if False else c.grow(seg(t, 4.4 + .3 * i, 4.7 + .3 * i) * (1 - sm(seg(t, 8.4, 8.9))))
    hcross.grow(seg(t, 5.4, 5.7) * (1 - sm(seg(t, 8.4, 8.9))))
    for a in anchors: a.put(show=hs > .5 and t < 8.4)
    # the sliders: the honest one above the cheat one (example places)
    S.ruler.value.data.body = " "
    cheat_v = lerp(1.0, 2.4, sm(seg(t, 5.8, 6.6))); S.ruler.bead.location = (.075, 0, S.ruler.z(cheat_v))
    bead.location = (.075, 0, S.ruler.z(lerp(1.0, 1.7, sm(seg(t, 6.2, 7.0))))); 
    mirror.put(show=t < 8.0) if False else None
    R.finish(t, 8.2, "crate", mirror)
