"""B09 The coin flip (STORYBOARD_BOTS.md 1324-1345, BP-E).

A close shot of world 7 of the B08 decision. Four turns of play: at each seat's turn its noise top spins and falls. Cream: the seat
plays its usual card to the middle of the table. Turn 3 falls red: the middle card of the seat's tray (other sensible moves) slides
out and is played instead. Then the noisy race runs twice on the same worlds with the twins of B08: in run 1 the gold bar breaks at
world 3 and horse 2 ends ahead; in run 2 horse 1 ends ahead. A coin flips and lands at stand 2. Last, a scale weighs the gain of the
noise against the places lost to broken ties at 4 and at 6 seats, beside the pale first fusion.

The row is story.scene("B09"): marks, the tables run1 and run2, the keys, the captions and the plates."""
import math

from mathutils import Vector

ID = "B09"
HANDS = [["JC", "JS"], ["JC"], ["QS"]]          # the B08 decision
WORLD = 6                                        # world 7, in the close shot
FACES = (1, 2, 0, 4)                             # the face of each turn's top: 0 is red (turn 3), the others cream
LIFT, BIG = Vector((0, -.55, .25)), 1.8           # world 7 in the close shot: out of the rail toward the camera, and larger
TURN = .55                                       # a top spins and falls in 0.55 s; then the card moves (0.4 s)


def build(k):
    global kit, st, F, signs, M, RUN1, RUN2, T08, played, played_z, tray_from, SH
    kit = k
    kit.k0 = None       # WORK-AROUND: see B07
    from kit import cards, fusion as F_
    # WORK-AROUND (story change asked): the keys 1.2, 8.0 and 8.6 move too fast for G2 (a jump at 8.0 to 8.6, a start that moves).
    # Here they are 1.7, 7.8 and 8.9: story.py B09 s.key(1.7, ...), s.key(7.8, ...), s.key(8.9, FN).
    kit.s.keys[:] = [k._replace(t={1.2: 1.7, 8.0: 7.8, 8.6: 8.9}.get(k.t, k.t)) for k in kit.s.keys]
    F = F_; M = kit.s.marks; RUN1, RUN2 = kit.s.tables["run1"], kit.s.tables["run2"]
    T08 = kit.story.scene("B08").tables["quiet"]
    st = F.stage(kit, deals=("B08",))
    st.make_stands("B08", HANDS)
    if hasattr(st.moscow, "rack"): st.moscow.rack.hand(["JC", "JS", "QS", "10D", "10H", "7H"])
    w = st.deals["B08"][WORLD]; slot = st.slots[WORLD]
    aim = kit.empty("world 7 aim", kit.RIG); aim.location = st.world_at(WORLD) + LIFT; kit.name("world 7", aim)    # a still camera aim
    kit.name("tops", st.tops[WORLD][0].e); kit.name("tray", st.trays[WORLD][2].e)
    # The card that each seat plays to the middle of the table (turn 3: the middle card of its tray).
    r = kit.rng(f"B08.world.{WORLD + 1}"); deck = [a + b for a in "6789TJQKA" for b in "SHDC"]; r.shuffle(deck)
    hands = [[deck.pop() for _ in range(F.HAND)] for _ in range(F.SEATS)]
    top = kit.mesh.D.objects[f"{w.key} top"]
    played, played_z = [], []
    for j in range(F.SEATS):
        c = st.trays[WORLD][j].cards[1].data if j == 2 else cards.small(hands[j][0], cards.MICRO_W, cards.MICRO_H, .002)
        o = kit.mesh.obj(f"played {j}", c, slot); o.location = (0, 0, 0)
        played_z.append(cards.lay(o, top, layer=j)); played.append(kit.hidden(o))
    tr = st.trays[WORLD][2]
    tray_from = tr.e.matrix_basis @ (tr.rest[1] + Vector((0, -.08, .01)))
    SH = Vector((0, 0, F.COIN_Z))
    q, n = st.quiet, st.noisy
    wp = st.world_at(WORLD)
    pans = [st.scale.e.location + Vector((s * .5, 0, 0)) for s in (-1, 1)]
    signs = F.plate_signs(kit, {
        "tops": wp + Vector((-.30, -.40, .10)),
        "tray": wp + Vector((.36, -.42, .02)),
        "run_sign": n.at + Vector((0, .15, .95)),
        "coin": n.gate(1) + Vector((-.45, -.20, .55)),
        "pale_moscow": Vector((*F.PALE_AT, 0)) + Vector((0, -.45, 1.15)),
        "weight_gain": pans[0] + Vector((-.15, -.30, .85)),
        "weight_4": pans[1] + Vector((0, -.30, .70)),
        "weight_6": pans[1] + Vector((.15, -.30, .95)),
    }, size=.16, sizes={"tops": .09, "tray": .09, "run_sign": .26})


def _turns(t):
    """Four turns of play in world 7: the top of the seat spins and falls, then its card moves to the middle of the table."""
    seg, sm = kit.seg, kit.sm
    st.noise(WORLD, True)
    for j in range(F.SEATS):
        t0 = M["turns"] + j * M["turn_gap"]
        st.tops[WORLD][j].spin(t, t0, FACES[j])
        tray = st.trays[WORLD][j]
        if j == 2: tray.slide(seg(t, t0 + TURN, t0 + TURN + .4))
        u = sm(seg(t, t0 + TURN + (.4 if j == 2 else 0), t0 + TURN + (.8 if j == 2 else .4)))
        if u <= 0: continue
        w = st.deals["B08"][WORLD]
        frm = tray_from if j == 2 else w.seat_point(j, w.FAN_R) + Vector((0, 0, .01))
        to = Vector((0, 0, played_z[j]))
        o = played[j]; o.location = frm.lerp(to, u) + Vector((0, 0, .06 * kit.bump(u)))
        o.rotation_euler = (0, 0, w.seat_angle(j) * (1 - u)); kit.vis(o, True)
        if j == 2: kit.vis(tray.cards[1], False)


def _lift(t):
    """World 7 comes out of the rail toward the camera and grows for the close shot of the turns, and goes back before run 1."""
    u = kit.sm(kit.seg(t, .5, 1.3)) * (1 - kit.sm(kit.seg(t, 7.0, 7.8)))
    sl = st.slots[WORLD]; sl.location = st.world_at(WORLD) + LIFT * u; s = 1 + (BIG - 1) * u; sl.scale = (s, s, s)


def _coin(t):
    """The coin hangs over the noisy stands from run 1; at the mark it flips and lands in front of stand 2, face "2" up."""
    if t < M["run1"]: return
    n = st.noisy; frm = n.gate(1) + Vector((0, 0, F.COIN_Z - n.gate(1).z))
    to = n.gate(1) + Vector((0, -.12, .006))
    st.coin.toss(t, M["coin"], frm, to, dur=.55)        # it lies at stand 2 by 14.0 (the still of the beat)


def _scale(t):
    seg, sm = kit.seg, kit.sm
    sc = st.scale
    u = sm(seg(t, 15.0, 15.6))
    if u <= 0: return
    kit.vis(sc.e, True); sc.sink(1 - u + sm(seg(t, M["sink"], M["sink"] + .5)))
    g, w4, w6 = M["weight_gain"], M["weight_4"], M["weight_6"]
    deg = 8 * sm(seg(t, g, g + .4)) - 4 * sm(seg(t, w4, w4 + .4)) - 12 * sm(seg(t, w6, w6 + .5))
    sc.tip(deg)
    sc.put_weight("gain", 0, t, g)
    if t < w6 - .3: sc.put_weight("w4", 1, t, w4)
    elif t < w6:                    # the small weight lifts off before the large one lands
        o, h = sc.weights["w4"]; o.location = sc.pan_top(1) + Vector((0, 0, .6 * sm(seg(t, w6 - .3, w6)))); kit.vis(o, True)
    sc.put_weight("w6", 1, t, w6)
    p = st.pale; pu = kit.outb(seg(t, 15.6, 16.0))
    if pu > 0:
        p.put((*F.PALE_AT, 0), -10, t)
        if hasattr(p, "tilt"): p.tilt(t, 21.8, 16, hold=3.0, i=.6, o=.4)
        kit.grow(getattr(p, "unit", p.e), pu * F.PALE_H / 2.2)


def pose(t):
    sm, seg = kit.sm, kit.seg
    kit.stage(t, show=False, past=False, light=dict(color=(1, .42, .2)))
    st.pose(t, quiet=.5, noisy=lerp(.7, 1.0, sm(seg(t, 0.0, 1.0))), deal="B08", small=True)
    kit.vis(st.board, False)
    st.show_stands("B08")
    st.stands["B08"]["quiet"][0].flag("#F3E2BD", 1.0)
    # The quiet race of B08 stays at its end, with its twins bar; its results stay in the cups until the noisy race begins.
    st.small.put((*F.SMALL_AT, 0), -10, t)
    d = st.moscow
    if hasattr(d, "rack"): d.rack.hand(["JC", "JS", "QS", "10D", "10H", "7H"]); d.rack.face(1.0)
    st.race(st.quiet, T08, 0.0, .5, t, rest=True, plates=False, results=t < M["run1"])
    if t < M["run1"]:
        for i in range(F.WORLDS): st.blink(i, F.PLAYED)         # as the quiet race of B08 leaves the rims
    st.quiet.join(0, 1, 1.0 - kit.sm(kit.seg(t, M["sink"], 26.0)))
    _lift(t)
    _turns(t)

    # The noisy race, twice. Run 1: the bar breaks at world 3. The horses go back to the start; run 2.
    n = st.noisy
    if t >= M["run1"]:
        if t < M["reset"]:
            st.race(n, RUN1, M["run1"], M["run_dt"], t, plates=False)
            b = M["bar_breaks"]
            if t < b + .6: n.join(0, 1, sm(seg(t, M["run1"], M["run1"] + .2)), sm(seg(t, b, b + .4)))
        elif t < M["run2"]:
            end = [sum(r[l] for r in F.steps(RUN1)) for l in range(3)]
            back = sm(seg(t, M["reset"], M["reset"] + .3))
            n.run([e * (1 - back) for e in end], t, moving=range(3) if 0 < back < 1 else ())
        else:
            st.race(n, RUN2, M["run2"], M["run_dt"], t, plates=False)
    _coin(t)
    _scale(t)
    _handover(t)
    where = {"coin": st.coin.e.location + Vector((-.35, -.15, .20))} if t >= M["run1"] else None
    lo = 1 - sm(seg(t, 6.8, 7.1))
    signs.show(t, where=where, fade={"tops": lo, "tray": lo, "weight_4": 1 - sm(seg(t, M["weight_6"] - .4, M["weight_6"] - .1))})


def _handover(t):
    """The last 0.6 s: the stage goes back to the rest state that B10 starts from (horses at the gates, rims dark, the pale doll and the rack hand gone)."""
    u = kit.sm(kit.seg(t, M["sink"], 26.0))
    if u <= 0: return
    st.quiet.run([0, 0, 0], t, moving=range(3) if u < 1 else ())
    st.noisy.run([0, 0, 0], t, moving=range(3) if u < 1 else ())
    for i in range(F.WORLDS): st.blink(i, 0.0)
    if hasattr(st.moscow, "rack"): st.moscow.rack.face(1 - u)
    p = st.pale
    kit.grow(getattr(p, "unit", p.e), max(1e-3, (1 - u)) * F.PALE_H / 2.2)
    if u >= 1: kit.vis(getattr(p, "unit", p.e), False)


def lerp(a, b, u): return a + (b - a) * u
