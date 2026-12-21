"""B14f The GPT bot (STORYBOARD_BOTS.md "B14f", BP-G1c).

The bot sent the table, its hand and its legal moves to a hosted language model and played the move that the answer named.
The doll lifts the receiver, a paper strip climbs the wire to the cloud, a coin drops from the meter, the wall clock runs fast (30 s in 2.4 s)
while the grey dolls wait, an answer strip comes back with one card and a bubble of three dots. Then the wire falls, the cloud drifts off and the
doll and the telephone hop into the crate; the clock post sinks. The film quotes no model text: the bubble shows dots only.
Until story.py has the captions of B14f (WP0c), ROW has the times and the words of the storyboard."""
import math

from mathutils import Vector

from kit import props, shelf, state, trial_g1 as G
from kit.actor import Actor
from kit.ease import lerp, outb, seg, sm
from kit.mats import BRASS, INK
from kit.mesh import box, empty
from kit.trial_g2 import KV, KW, Run, fx, fxv, has_row, make_row

ID = "B14f"
LEN = 10.0
CLOUD = (1.90, .60, 2.60)
PH = (.58, -1.05, 0)
POST = (1.20, -1.30)
T_REC, T_UP, T_COIN, T_CLOCK, T_DOWN, T_PLAY, T_BUB, T_SLACK, T_DRIFT, T_END = .4, .8, 1.2, 3.0, 5.4, 5.9, 6.2, 7.0, 7.2, 8.0
CLOCK_S = 2.4


def _row():
    K = (8, 20, 7.4, (.9, -.2, 1.4), 32)
    keys = [(0, KW), (.3, KW), (.8, K), (7.0, K), (7.6, KV), (9.0, KV), (9.8, KW), (LEN, KW)]
    return make_row(ID, "The GPT bot", LEN, keys,
                    caps=[(.4, "It sent the table and its moves to a language model.", 3.6), (3.9, "The answer could take many seconds. The table waited.", 7.2)],
                    plates=[(1.0, "cloud", "a language model"), (3.2, "clock", "time limit: %d s" % fxv("BF215.limit", 30)),
                            (7.8, "crate", "too slow for a live table. Removed after two days.")],
                    texts=[("DATE", 7.0, 10.0, fx("BF215.removed", "10 January 2026"))],
                    sounds=[(.4, "receiver click"), (3.0, "fast tick"), (8.3, "lid close")])


if not has_row(ID): ROW = _row()


def build(k):
    global kit, R, S, toy, cloud, clk, hand, post, bub
    kit = k
    word, date = (getattr(kit.s, "tables", {}).get("board") or ("gpt", fx("BF215.date", "8 January 2026")))
    R = Run(kit, ID, seats=3, word=word, date=date, ruler_n=3); S = R.S
    S.crate.lsize = .08; S.crate.plate_at = (0, -.60, .80); S.crate.tilt = .35
    G.mark_receiver(S.doll); G.set_hand(S, ["9H", "KS", "QD", "7C", "6S"])
    cloud = G.Oracle(CLOUD, key="cloud")
    toy = G.Phone(CLOUD, loc=PH)
    for o in list(toy.bubble_e.children):           # the plate "..." is the bubble's only text
        if o.type == "FONT": o.hide_render = True; o.hide_viewport = True
    bub = Actor("bubble", (0, 0, 0), lsize=.045, plate_at=(0, -.03, 0))
    clk = Actor("clock", (POST[0], POST[1], 0), lsize=.05, plate_at=(0, -.30, .62))
    box("clock post", .05, .05, .90, clk.e, G._m()["walnut"], (0, 0, 0), .004)
    hand = props.clock(clk.e, .22, (0, .06, 1.12), INK)
    post = clk


CAM = [(0, *KW), (.3, *KW), (.8, 8, 20, 7.4, (.9, -.2, 1.4), 32), (7.0, 8, 20, 7.0, (.9, -.2, 1.4), 32), (7.6, *KV), (9.0, *KV), (9.8, *KW), (LEN, *KW)]


def pose(t):
    k = R.begin(t, ruler=t >= 7.0)
    kit.look(*kit.keyed(t, CAM))
    S.aim((1.2, -.5, 1.2), seg(t, .6, 1.2) * (1 - seg(t, 7.2, 7.8)))
    u_end = seg(t, T_END, T_END + .7)
    on = k > 1e-3 and u_end < 1
    gone = R.finish(t, T_END, "crate", None)
    # the telephone rides with the doll into the crate, beside it
    if u_end > 0 and on:
        c = Vector(shelf.CRATE_AT); d0 = Vector((0, -shelf.SEAT_R, 0)); u = u_end
        p = d0.lerp(c, sm(seg(u, 0, .7))) + Vector((0, 0, .9 * sm(seg(u, 0, .35)) - .85 * sm(seg(u, .7, 1))))
        s = lerp(1, .35, sm(seg(u, 0, .6))); w = sm(seg(u, 0, .35))
        toy.put(Vector(PH).lerp(p + Vector((.75 * s, 0, 0)), w), s=max(lerp(1, s, w), 1e-3))
    else:
        toy.put(show=on)
    toy.lift(seg(t, T_REC, T_REC + .4))
    # the strips on the wire and the coin
    toy.strip(0, seg(t, T_UP, T_UP + .8)); toy.strip(1, seg(t, T_DOWN, T_DOWN + .8))
    toy.coin(seg(t, T_COIN, T_COIN + .5))
    # the wire falls at T_SLACK, then goes
    fall = sm(seg(t, T_SLACK, T_SLACK + .7))
    vis_w = k > 1e-3 and fall < 1 and u_end <= 0
    state.vis(toy.wire, vis_w); toy.wire.location.z = -.8 * fall * fall; toy.wire.location.x = 0
    drift = seg(t, T_DRIFT, T_DRIFT + 1.0)
    cloud.drift(drift); cloud.put(cloud.e.location, show=k > 1e-3 and drift < 1)
    # the clock runs fast: a half turn in 2.4 s; it sinks with the end
    cs = sm(seg(t, T_END + .2, T_END + 1.0))
    clk.put(Vector((POST[0], POST[1], -1.6 * cs)), show=k > 1e-3 and cs < 1)
    hand.rotation_euler = (0, 0, -math.pi * sm(seg(t, T_CLOCK, T_CLOCK + CLOCK_S)))
    # the grey dolls wait: they tilt left and right between 3.0 and 7.0
    from kit.transformer import seat_angles
    for i, o in enumerate(S.opponents):
        w = math.sin((t - T_CLOCK) * 4.0 + i * 2.0) * .16 * sm(seg(t, T_CLOCK, T_CLOCK + .3)) * (1 - sm(seg(t, 6.8, 7.1)))
        o.put(rot=(0, w, -seat_angles(3)[i + 1]))
    # the card from the answer: the doll plays card 2 (the answer names it)
    if k > 1e-3 and not gone:
        for i in range(5):
            if i == 1: R.lift_card(i, t, 1e9, T_PLAY, (0, -.30, S.table.top_z))
            else: R.lift_card(i, t, 1e9, 1e9, (0, 0, 0))
    # the bubble over the table
    bu = seg(t, T_BUB, T_BUB + .4) * (1 - seg(t, 7.0, 7.3))
    at = Vector((0, -.05, S.table.top_z + 1.0))
    toy.bubble(at, bu); bub.put(at, show=bu > .2)
