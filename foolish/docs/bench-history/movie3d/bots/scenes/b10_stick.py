"""B10 The pin and the measuring stick (STORYBOARD_BOTS.md 1141-1168, BP-F). Times, tables and words: story.scene("B10").

Fusion runs the quiet race and pins St. Petersburg's pick; the noisy race runs on the same worlds; for each world a tile gives the
difference between the noisy pick and the pinned pick; the tiles merge into a gold bar (the mean difference) and the brass stick
(two standard errors) lies beside it. The pick changes only when the bar is longer than the stick. Three examples: tables tiles_a
(BF76, kept), tiles_b (BF77, changed), tiles_c (BF78, twins, kept)."""
import math

from mathutils import Vector

ID = "B10"
CREAM_HEX, RED_HEX = "#F3E2BD", "#C8102E"
HANDS = [["9C"], ["9C", "9H"], ["JS"]]      # the cards of the plates stand1 to stand3 of story.py
PER = 3.0                       # strip metres for one place (M17)
SIGN = .24                      # the height of the floating words


class Stage:
    pass


def _pin_at(tr):
    """The top of stand 1 of track tr, left of its card (the card edge is at -0.068), where the pin goes in. The head is over the card top."""
    return tr.gate(0) + Vector((-.088, 0, .04))


def _signs(fusion, plates, mk, length):
    """The floating words of the row's plates: (key, words, place, t0, t1, size) for fusion.Signs. A plate lasts until the next plate
    of the same object or until the end of its beat (ends). The M17 boards (rail sign, legend, verdict) carry their own words."""
    st = S.st; q, n = st.quiet, st.noisy
    at = {"stand1": q.gate(0) + Vector((.75, 0, .72)), "stand2": q.gate(1) + Vector((.75, 0, .48)), "stand3": q.gate(2) + Vector((.75, 0, .24)),
          "quiet_flag": q.gate(0) + Vector((.30, 0, .62)), "noisy_flag": n.gate(1) + Vector((.55, 0, .42)),
          "diff_rail": Vector((.70, fusion.RAIL17["y"] - .36, fusion.RAIL17["z"] + .10)),
          "example_sign": Vector((-1.25, fusion.RAIL17["y"] - .30, fusion.RAIL17["z"] + .52))}
    ends = {"stand1": mk["flag"] - .1, "stand2": mk["flag"] - .1, "stand3": mk["flag"] - .1, "quiet_flag": mk["pins"] + .4,
            "noisy_flag": mk["rail_rises"] + 1.5, "diff_rail": mk["merge"], "pin": mk["rail_rises"]}
    rows, mine = [], [p for p in plates if p.obj in at or p.obj == "pin"]
    for j, p in enumerate(mine):
        nxt = [x.t for x in mine if x.obj == p.obj and x.t > p.t]
        t1 = min(nxt) if nxt else ends.get(p.obj, length)
        if p.obj == "pin":         # "the pin" over the quiet pin; later words over the noisy pin, where the camera is then
            place = _pin_at(q) + Vector((.55, 0, .80)) if p.t < mk["noisy_race"] else _pin_at(n) + Vector((.55, 0, .80))
        else: place = at[p.obj]
        rows.append((f"{p.obj} {j}", p.text, place, p.t, t1, SIGN))
    return rows


def build(k):
    global kit, S
    kit = k; S = Stage()
    from kit import fusion, fusion_stick, mats, state  # noqa: F401   (fusion_stick adds M17 to fusion.PARTS)
    row = kit.s; S.mk = row.marks; S.tb = row.tables; S.F = fusion; S.FS = fusion_stick
    S.st = st = fusion.stage(kit, deals=("B08", "B10"))
    S.m = st.m17
    st.make_stands("B10", HANDS)
    state.name("quiet_flag", st.stands["B10"]["quiet"][0].pole); state.name("noisy_flag", st.stands["B10"]["noisy"][1].pole)
    state.name("pin", S.m.pins[1].e); state.name("gold_bar", S.m.bar); state.name("diff_rail", S.m.rail)
    kit.own_plates("stand1", "stand2", "stand3", "quiet_flag", "noisy_flag", "pin", "example_sign", "diff_rail", "legend_gold", "legend_cream",
                   "legend_black", "verdict")
    S.m.words_from(row.plates)
    S.verdicts = sorted((p.t, p.text) for p in row.plates if p.obj == "verdict")
    S.signs = fusion.Signs(kit, _signs(fusion, row.plates, S.mk, row.len))
    import facts
    S.val = {c: (facts.F[f + ".mean"].value, facts.F[f + ".bar"].value) for c, f in (("a", "BF76"), ("b", "BF77"), ("c", "BF78"))}
    # One gold thread for each world: from the world down to its slot of the difference rail, over the tracks.
    S.threads = []
    for i in range(fusion.WORLDS):
        a = st.world_at(i) + Vector((0, -.16, -.06)); b = S.m.slot(i) + Vector((0, 0, .36))
        pts = [fusion.bez(a, a + Vector((0, -.6, .5)), b + Vector((0, .9, .7)), b, j / 23) for j in range(24)]
        S.threads.append(state.hidden(fusion.poly_curve(f"thread {i + 1}", [pts], .005, kit.RIG, mats.GOLD)))
    S.card = kit.card("9C", key="b10 card")


def _stand(tr, l): return S.st.stands["B10"][tr.kind][l]


def _thread(i, t, t0):
    """The thread of world i grows from the world to its slot in the 0.5 s before the tile lands, then runs out after it."""
    x = kit.seg(t, t0 - .5, t0 + .25)
    if 0 < x < 1:
        c = S.threads[i]; c.data.bevel_factor_start = kit.sm(kit.seg(x, .6, 1)); c.data.bevel_factor_end = kit.sm(kit.seg(x, 0, .6)); kit.vis(c, True)


def _drop_case(case, base, t, t0, dt, dur=.2, gone=None):
    """The 12 tiles of a case from t0, dt apart (0.30 drop, outb); they shrink away from `gone` (0.2 s)."""
    f = 1.0 if gone is None else 1 - kit.sm(kit.seg(t, gone, gone + .2))
    if f <= 0: return
    for i, d in enumerate(S.tb["tiles_" + case]):
        x = kit.seg(t, t0 + i * dt, t0 + i * dt + dur)
        if x <= 0: continue
        S.m.tiles[base + i].set(d, S.m.slot(i) + Vector((0, 0, .30 * (1 - kit.outb(x)))), s=min(1.0, 4 * x), fade=f)


def _merge_a(t, t0):
    """Case A merges from t0: each black tile hops onto the nearest gold one and both vanish; the gold tiles left fly to the strip."""
    ex = S.tb["tiles_a"]; m = S.m
    gold = [i for i, d in enumerate(ex) if d > 0]; black = [i for i, d in enumerate(ex) if d < 0]
    pairs, free = {}, gold[:]
    for b in black:
        g = min(free, key=lambda g: abs(g - b)); free.remove(g); pairs[b] = g
    eaten = set(pairs.values())
    for i, d in enumerate(ex):
        if d == 0:
            m.tiles[i].set(0, m.slot(i), fade=1 - kit.sm(kit.seg(t, t0, t0 + .3)))
        elif i in pairs:            # it hops over the row and lands on top of its gold tile, then both go
            x = kit.sm(kit.seg(t, t0, t0 + .6)); g = pairs[i]
            p = m.slot(i).lerp(m.slot(g), x) + Vector((0, 0, .30 * math.sin(math.pi * x) + (S.FS.TILE_H + S.FS.FLAT) * x))
            m.tiles[i].set(d, p, fade=1 - kit.sm(kit.seg(t, t0 + .6, t0 + .9)))
        elif i in eaten:
            m.tiles[i].set(d, m.slot(i), fade=1 - kit.sm(kit.seg(t, t0 + .6, t0 + .9)))
        else:                       # a gold tile that stays: it flies to the strip, onto the start of the bar, and goes into it
            x = kit.sm(kit.seg(t, t0 + 1.0, t0 + 1.8)); k = free.index(i)
            dst = Vector((m.strip_x(0) + .15 + .28 * k, S.FS.BAR_Y, S.F.STRIP17["z"] + S.FS.FLAT))
            p = m.slot(i).lerp(dst, x) + Vector((0, 0, .35 * math.sin(math.pi * x)))
            m.tiles[i].set(d, p, fade=1 - kit.sm(kit.seg(t, t0 + 1.8, t0 + 2.1)))


def pose(t):
    st, m, F, mk = S.st, S.m, S.F, S.mk
    kit.stage(t, show=False, past=False, light=dict(color=(1, .35, .19)))
    st.pose(t, quiet=1.0, noisy=1.0, deal="B10")
    st.noise(None, True)
    q, n = st.quiet, st.noisy
    # 0.0 to 0.8: the worlds of B08 go, the worlds of B10 deal in a wave; the new stands rise.
    if t < .3:
        for w in st.deals["B08"]: kit.grow(getattr(w, "e", w), 1 - kit.sm(kit.seg(t, 0, .25)))
    if t < 1.1: st.show_deal("B10", kit.seg(t, .25, 1.0))
    st.show_stands("B10", rise=kit.seg(t, .3, .8))
    # Step 1: the quiet race; the cream flag on stand 1.
    T_Q, DT_Q = mk["quiet_race"], mk["quiet_dt"]
    st.race(q, S.tb["quiet"], T_Q, DT_Q, t, rest=t > T_Q + 12 * DT_Q + .5)
    _stand(q, 0).flag(CREAM_HEX, kit.seg(t, mk["flag"], mk["flag"] + .3))
    # Step 2: the pins and their gold rings (0.25 s each, outb). They lift in case B and come back for case C.
    T_LIFT, T_B, T_C = mk["pins_lift"], mk["tiles_b"] - .2, mk["tiles_c"] - .2
    for j, tr in enumerate((q, n)):
        t0 = mk["pins"] + .6 * j; pin = m.pins[j]
        if T_LIFT <= t < T_C:
            pin.lift(_pin_at(tr), kit.seg(t, T_LIFT, T_LIFT + .3)); ring = 1 - kit.seg(t, T_LIFT, T_LIFT + .3)
        else:
            t1 = t0 if t < T_C else T_C + .1 + .3 * j
            pin.drive(_pin_at(tr), kit.seg(t, t1, t1 + .25)); ring = kit.seg(t, t1 + .2, t1 + .5)
        pin.base(tr.gate(0), ring)          # the ring lies FLAT over the stand top
    # Step 3: the noisy race on the same worlds; the tops spin at the world that plays; lane 3 is dropped after world 4.
    T_N, DT_N = mk["noisy_race"], mk["noisy_dt"]
    if t >= T_N - .2:
        now = st.race(n, [tuple(4 if p is None else p for p in r) for r in S.tb["noisy"]], T_N, DT_N, t, rest=t > T_N + 12 * DT_N + .5)
        if now is not None:
            for j, top in enumerate(st.tops[now]): top.spin(t, T_N + now * DT_N, (now + j) % 6)
    x = kit.sm(kit.seg(t, mk["cull"], mk["cull"] + .4))
    if x > 0: _stand(n, 2).put(n.gate(2) - Vector((0, 0, .12 * x)), show=x < 1)       # it sinks into the step
    fl = max(kit.seg(t, mk["red_flag"], mk["red_flag"] + .3) * (1 - kit.seg(t, mk["kept_a"], mk["kept_a"] + .3)),
             kit.seg(t, T_B + .2, T_B + .5) * (1 - kit.seg(t, T_C, T_C + .3)))
    _stand(n, 1).flag(RED_HEX, fl)
    # Step 4: the rail and the strip rise; a tile for each world, with its thread.
    m.rise(kit.seg(t, mk["rail_rises"], mk["rail_rises"] + .5))
    T_T, GAP = mk["tiles"], mk["tile_gap"]
    if T_T - .6 <= t < mk["merge"]:
        for i in range(12): _thread(i, t, T_T + GAP * i)
        _drop_case("a", 0, t, T_T - .2, GAP)
    # Step 5: the merge, the bar, the stick.
    T_M, T_S, T_K = mk["merge"], mk["stick_flies"], mk["kept_a"]
    if T_M <= t < T_B + .2: _merge_a(t, T_M)
    a_mean, a_bar = S.val["a"]; b_mean, b_bar = S.val["b"]
    bar, glow, stick, notch = 0.0, 0.0, None, 0.0
    if t >= T_M + 1.6: bar = a_mean * kit.sm(kit.seg(t, T_M + 1.6, T_M + 2.2))
    if t >= T_S:
        u = kit.seg(t, T_S, T_S + .8)
        stick = (kit.lerp(S.FS.CUSHION_LEN, PER * a_bar, kit.sm(u)), u, m.rest_start()[0])
        notch = kit.sm(kit.seg(t, T_S + 1.0, T_S + 1.4))
    if t >= T_B:
        _drop_case("b", 12, t, mk["tiles_b"], mk["tile_gap_b"], gone=T_C)
        bar = kit.lerp(a_mean, b_mean, kit.sm(kit.seg(t, T_B + 1.3, T_B + 2.0)))
        glow = kit.seg(t, T_B + 1.9, T_B + 2.1)
        stick = (kit.lerp(PER * a_bar, PER * b_bar, kit.sm(kit.seg(t, T_B + 1.0, T_B + 1.5))), 1.0, None)
        notch = 1 - kit.seg(t, T_B + 1.0, T_B + 1.3)
    if t >= T_C:
        _drop_case("c", 24, t, mk["tiles_c"], mk["tile_gap_b"])
        x = kit.sm(kit.seg(t, T_C + .4, T_C + .9))
        bar = b_mean * (1 - x); glow = 1 - x; stick = (PER * b_bar * (1 - x), 1.0, None); notch = kit.seg(t, T_C + .9, T_C + 1.2)
    if bar > 0: m.show_bar(bar, glow)
    if stick: m.stick_on_strip(stick[0], stick[1], stick[2], glow=notch)
    # The verdicts: the words of each plate "verdict", until the next decision starts.
    for tv, words in S.verdicts:
        end = T_B if tv < T_B else T_C if tv < T_C else 1e9
        if tv <= t < end + .3: m.say(words, kit.seg(t, tv, tv + .3) * (1 - kit.seg(t, end, end + .3)))
    S.signs.show(t)
    # kept_a: the noisy flag falls; quiet stand 1 slides forward and its card flies heavy to the game table.
    s1 = _stand(q, 0); fw = .15 * kit.sm(kit.seg(t, T_K, T_K + .4))
    if fw > 0: s1.put(q.gate(0) - Vector((0, fw, 0)))
    u = kit.seg(t, T_K + .4, T_K + 1.3)
    if u > 0:
        kit.vis(s1.cards[0], False)
        a = q.gate(0) - Vector((0, .15, -.13)); b = Vector((*F.BOARD_AT, .02 + .03 + .006 + .003))
        p = a.lerp(b, kit.inc(u)) + Vector((0, 0, .9 * math.sin(math.pi * u)))
        S.card.put(p, (kit.lerp(math.pi / 2 - .12, 0, kit.sm(u)), 0, 0), .3)
    # Case B: the noisy pick's stand slides forward; case C puts it back.
    if t >= T_LIFT + .6:
        _stand(n, 1).put(n.gate(1) - Vector((0, .15 * kit.sm(kit.seg(t, T_LIFT + .6, T_LIFT + 1.0)) * (1 - kit.sm(kit.seg(t, T_C, T_C + .3))), 0)))
