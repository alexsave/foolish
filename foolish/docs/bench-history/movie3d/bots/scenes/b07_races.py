"""B07 One set of worlds, two races (STORYBOARD_BOTS.md 1072-1091, BP-E).

Moscow is St. Petersburg with a second race. The small St. Petersburg rises inside the open Moscow and hops out to the quiet track.
Three candidate moves rise on stands. The world rail deals 12 possible worlds. The quiet race plays them out one by one: the world
that plays swells and glows, a marble of each candidate drops into the cup of its place in that world and stays there, a second
marble runs down the chute to the lane, and the horse steps by that place. After 12 worlds the plates print the mean places and
horse 1 wins: St. Petersburg's pick. Then a glint runs along the rail and the same worlds show their chutes to the noisy track.

The row is story.scene("B07"): marks, the table "quiet", the keys, the captions and the plates. The scene draws its plates itself
(fusion.plate_signs), so that each stands where nothing else stands."""
from mathutils import Vector

ID = "B07"
HANDS = [["9C"], ["9C", "9H"], ["JS"]]          # the three candidate moves on the stands
RACK = ["9C", "9H", "JS", "7D", "QD", "AS"]      # Moscow's six cards; the candidates are made of the first three
ARRIVE, RISE = (.2, 2.4), .4                     # Moscow's three heavy steps; the small doll rises in the open Moscow 0.4 s after it opens
# The camera key "fusion" aims at a still point (Moscow's chest at its place), so that the steps of Moscow do not shake the camera.
# G3 looks for solids under "fusion" at 4.5 s; the doll itself is "moscow". Story change asked: MUST (4.5, "fusion") to (4.5, "moscow").
WAIVE = [("G3", "fusion is not on the stage", 4.0, 5.0, "fusion is the camera aim, an empty; moscow is the doll, and it is in sight")]


def build(k):
    global kit, st, F, signs, M, TABLE
    kit = k
    kit.k0 = None       # WORK-AROUND: the long film's unpack move of kit.stage() at a handover start; the city handover of B06 is not built yet
    from kit import fusion as F_
    F = F_; M = kit.s.marks; TABLE = kit.s.tables["quiet"]
    st = F.stage(kit, deals=("B07",))
    st.make_stands("B07", HANDS)
    if hasattr(st.moscow, "rack"): st.moscow.rack.hand(RACK)          # makes the card meshes once; pose() calls it again
    aim = kit.empty("fusion aim", kit.RIG); aim.location = (*F.MOSCOW_AT, 1.25 * F.MOSCOW_H / 2.2); kit.name("fusion", aim)
    q = st.quiet; s1 = st.stands["B07"]["quiet"][0]
    kit.name("quiet_flag", s1.pole); kit.name("quiet_stands", s1.e)
    rail_sign = Vector((0, F.RAIL_Y - .16, F.RAIL_Z - .22))
    signs = F.plate_signs(kit, {
        "small octogen": Vector((F.SMALL_AT[0] + .1, F.SMALL_AT[1] - .55, .08)),
        "quiet_stands": q.gate(0) + Vector((.55, .25, .45)),
        "fusion_rail": Vector((-2.2, F.RAIL_Y + .1, F.RAIL_Z + .42)),
        "rail_sign": rail_sign,
        "quiet_track": q.at + Vector((-.3, -.62, .02)),
        "quiet_flag": q.gate(0) + Vector((.5, .12, .5)),
    }, size=.2, sizes={"small octogen": .15, "quiet_track": .15, "quiet_flag": .14})


def _moscow(t):
    """Moscow comes in with three heavy steps and sits; it opens and closes at the marks; its rack turns to the camera after."""
    d = st.moscow; x0 = F.MOSCOW_AT[0] - 1.6
    u = kit.seg(t, *ARRIVE)
    step = min(2, int(u * 3)); su = u * 3 - step if u < 1 else 1.0
    x = kit.lerp(x0, F.MOSCOW_AT[0], (step + kit.sm(su)) / 3)
    d.put((x, F.MOSCOW_AT[1], .12 * kit.bump(su) if u < 1 else 0.0), F.MOSCOW_YAW, t)
    d.sit(t, ARRIVE[1])
    if hasattr(d, "rack"):
        d.rack.hand(RACK); d.rack.face(kit.seg(t, M["moscow_closes"] + .7, M["moscow_closes"] + 1.1))
    return d.open(t, M["moscow_opens"], close=M["moscow_closes"])


def _small(t):
    """The small St. Petersburg: inside Moscow on the floor of its lower half; it rises to the seam, then hops out (h 0.5) to its place."""
    d = st.small; t0 = M["moscow_opens"] + RISE; hop = max(M["small_hops"], t0 + .55)
    if t < t0:
        d.put((*F.SMALL_AT, 0), 0, t, show=False); return
    from kit import citydolls as cd
    seam = (cd.PH + cd.SEAM) * F.MOSCOW_H / 2.2
    low = Vector((F.MOSCOW_AT[0], F.MOSCOW_AT[1], .08))
    top = Vector((F.MOSCOW_AT[0], F.MOSCOW_AT[1], seam + .004))
    end = Vector((*F.SMALL_AT, 0))
    r = kit.sm(kit.seg(t, t0, t0 + .5)); u = kit.seg(t, hop, hop + .8)
    p = low.lerp(top, r).lerp(end, kit.sm(u)) + Vector((0, 0, .5 * kit.bump(u)))
    d.put(tuple(p), -10 * kit.sm(u), t)
    if hasattr(d, "hop"): d.hop(t, M["flag"] + .3, (0, 0, 0), h=.10)          # the salute: a small hop on its plinth


def pose(t):
    sm, seg = kit.sm, kit.seg
    kit.stage(t, show=False, past=False, light=dict(color=(1, .42, .2)))
    noisy = kit.lerp(.4, .7, sm(seg(t, M["noisy_light"], M["noisy_light"] + 1.0)))
    st.pose(t, quiet=1.0, noisy=noisy, deal="B07", small=False)
    kit.vis(st.board, False)                # the game table of B11 stays out of this scene
    _moscow(t); _small(t)
    # The handover from B06 (an empty floor): the stage rises out of the floor in the first 1.2 s.
    from kit.world import RIG
    up = sm(seg(t, 0.0, 1.2)); RIG.location.z = -3.0 * (1 - up)
    st.pool.data.energy = 260 * up                 # the gold pool comes up with the stage

    # The candidates rise on their stands, 0.3 s apart; the copies at the noisy gate rise with them.
    for tr in (st.quiet, st.noisy):
        for l, s in enumerate(st.stands["B07"][tr.kind]):
            r = sm(seg(t, M["stands_rise"] + .3 * l, M["stands_rise"] + .3 * l + .4))
            s.put(tr.gate(l) + Vector((0, 0, -.12 * (1 - r))), show=r > 0)
    # The worlds: a wave from left to right.
    st.show_deal("B07", seg(t, M["deal"], M["deal"] + 12 * M["deal_gap"] + .3))

    # The quiet race.
    st.race(st.quiet, TABLE, M["race"], M["race_dt"], t, texts=(F.plate_texts(kit, "quiet") or (None,))[0])
    st.stands["B07"]["quiet"][0].flag("#F3E2BD", seg(t, M["flag"], M["flag"] + .3))

    # One set of worlds: a glint runs along the rail, and each world shows its chutes to the noisy track for 0.3 s.
    if t >= M["glint"]:
        for i in range(12):
            ti = M["glint"] + i * .125; st.blink(i, 0.0)
            if ti <= t < ti + .3:
                st.blink(i, kit.bump(seg(t, ti, ti + .3))); st.chutes(st.noisy, i, True)
    close = M["glint"] + 2.4                  # the close shot of world 5 (keys 25.5 to 27.5): the rail sign leaves the frame
    signs.show(t, fade={"rail_sign": 1 - sm(seg(t, close, close + .4)) * (1 - sm(seg(t, 27.6, 28.0))),
                        "quiet_stands": 1 - sm(seg(t, M["flag"] - .3, M["flag"])),             # the pick's sign takes its place
                        "fusion_rail": 1 - sm(seg(t, M["glint"] - .7, M["glint"] - .4))})      # out before the rail sign changes
