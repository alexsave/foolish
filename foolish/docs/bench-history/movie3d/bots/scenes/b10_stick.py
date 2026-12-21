"""B10 The pin and the measuring stick (STORYBOARD_BOTS.md 1141-1168, BP-F).

Fusion runs the quiet race and pins St. Petersburg's pick; the noisy race runs on the same worlds; for each world a tile gives the
difference between the noisy pick and the pinned pick; the tiles merge into a gold bar (the mean difference) and the brass stick
(two standard errors) lies beside it. The pick changes only when the bar is longer than the stick. Three examples: BF76 (kept),
BF77 (changed), BF78 (twins, kept).

Until story.py has the row B10, ROW below gives the times, keys and words of the storyboard (with the caption fix of WP0a).
Until kit/citydolls.py lands, the dolls are the stand-ins of tests/fusion_stub.py (one line in _citydolls())."""
import importlib
import math
import os
import sys
from types import SimpleNamespace as NS

from mathutils import Vector

ID = "B10"
LEN = 42.0


def _key(*a): return a
def _text(zone, t0, t1, s, label=None): return NS(zone=zone, t0=t0, t1=t1, text=s, label=label, roll=None, colour=None)
def _plate(t, obj, text): return NS(t=t, obj=obj, text=text, src=None)


def _num(fid):
    import facts
    return facts.F[fid].num


def _row():
    """The storyboard row, used only while story.py has no row B10."""
    from kit import fusion
    PIN = (-4, 30, 5.0, (-1.6, .2, .5), 36); PUSH = (0, 30, 5.26, (0, -1.7, .2), 36); TILES = (0, 38, 7.6, (0, .0, .4), 34)
    keys = [_key(0, *fusion.FW), _key(.8, *fusion.FQ), _key(4.0, *fusion.FQ), _key(4.6, *PIN), _key(7.0, *PIN), _key(7.6, *fusion.FN), _key(15.0, *fusion.FN),
            _key(16.0, *TILES), _key(24.6, *TILES), _key(25.4, *fusion.FF), _key(28.4, *PUSH), _key(32.4, *PUSH), _key(33.2, *fusion.FF), _key(LEN, *fusion.FF)]
    texts = [_text("TITLE", 0, 4.0, "The pin and the measuring stick"),
             _text("CAP", .6, 4.0, "Step 1. The quiet race gives St. Petersburg's pick."),
             _text("CAP", 4.2, 7.0, "Step 2. That pick gets a pin."),
             _text("CAP", 7.2, 10.0, "Step 3. The noisy race, on the same worlds."),
             _text("CAP", 10.2, 15.0, "A race drops weak moves early. The pinned move stays to the end."),
             _text("CAP", 15.2, 25.0, "Step 4. In each world: how much better the noisy pick placed."),
             _text("CAP", 25.2, 27.9, "Step 5. The gold bar is the mean difference."),
             _text("CAP", 28.0, 33.0, "The stick is two standard errors: how far luck alone can reach."),
             _text("NUM1", 28.4, 33.0, _num("BF76.mean"), "the lead, in places"),
             _text("NUM2", 29.4, 33.0, _num("BF76.bar"), "the stick"),
             _text("NOTE", 28.0, 33.0, "The stick is long when the worlds disagree."),
             _text("CAP", 33.2, 38.0, "Another decision. The lead is longer than the stick."),
             _text("NUM1", 33.6, 38.0, _num("BF77.mean"), "the lead, in places"),
             _text("NUM2", 34.4, 38.0, _num("BF77.bar"), "the stick"),
             _text("CAP", 38.2, LEN, "Twins: the difference is zero. St. Petersburg's rank order stays.")]
    plates = [_plate(4.2, "pin", "the pin"), _plate(10.2, "pin_sign", "stays in each world"), _plate(13.7, "noisy_flag", "the noisy pick"),
              _plate(15.0, "diff_rail", "the difference, world by world")]
    return NS(id=ID, title="The pin and the measuring stick", k=None, t0=0.0, len=LEN, start=("rest", "FW"), end=("rest", "FF"), keys=keys, texts=texts,
              plates=plates, hops=[], demo=[], hero=None, studs={}, marks={}, sounds=[],
              see=[NS(t=5.5, obj="pin"), NS(t=21.0, obj="diff_rail"), NS(t=29.5, obj="stick"), NS(t=35.5, obj="mean bar")])


try: import story  # noqa: F401
except Exception: sys.modules["story"] = NS(SCENES=[])       # WP0a rewrites story.py; a broken one must not stop this scene


def _has_row():
    try: return any(getattr(s, "id", None) == ID for s in importlib.import_module("story").SCENES)
    except Exception: return False


if not _has_row(): ROW = _row()


def _citydolls():
    """BP-A's kit/citydolls.py, or the stand-in of tests/fusion_stub.py while it is not there."""
    try: return importlib.import_module("kit.citydolls")
    except ModuleNotFoundError as e:
        if e.name != "kit.citydolls": raise
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests"))
    return importlib.import_module("fusion_stub")


def _tables():
    """The example tables of story.py, or the WP0a plan while story.py does not have them. Lanes are columns."""
    try:
        import story
        return story.TABLE_B10Q, story.TABLE_B10A
    except Exception: pass
    q = ((1, 2, 1, 1, 2, 1, 2, 1, 1, 2, 1, 2), (2, 1, 2, 2, 1, 3, 1, 2, 2, 1, 2, 1), (3, 3, 3, 2, 4, 2, 3, 3, 4, 3, 3, 3))
    a = ((2, 1, 2, 3, 1, 2, 3, 1, 2, 1, 2, 3), (1, 1, 2, 2, 2, 2, 2, 1, 2, 2, 2, 2), (4, 3, 4, 4) + (None,) * 8)
    return [tuple(c[i] for c in q) for i in range(12)], [tuple(c[i] for c in a) for i in range(12)]


# ------------------------------------------------------------------ times of the beats (storyboard B10)
T_RISE, T_Q, DT_Q, T_QFLAG = (.3, .8), .8, .22, 3.4
T_PIN = (4.4, 5.0)              # the pin into quiet stand 1, then into noisy stand 1 (0.25 s each)
T_N, DT_N, T_CULL, T_NFLAG = 7.6, .5, 9.8, 13.7
T_RAIL, T_TILE0, DT_TILE = 15.0, 16.0, .6
T_MERGE, T_SLIDE, T_BAR = 25.4, 26.4, 27.0
T_STICK, T_FALL = 27.6, 30.5
T_B, T_C = 33.0, 38.0
CREAM_HEX, RED_HEX = "#F3E2BD", "#C8102E"
HANDS = [["9C"], ["9C", "9H"], ["JS"]]
PER = 3.0                       # strip metres for one place (M17)


class Stage:
    pass


def build(k):
    global kit, S
    kit = k; S = Stage()
    from kit import fusion, fusion_stick, mats, state  # noqa: F401   (fusion_stick adds M17 to fusion.PARTS)
    from kit.mesh import empty
    S.F, S.state = fusion, state
    S.st = fusion.stage(kit, citydolls=_citydolls(), deals=("B08", "B10"))
    S.m = S.st.m17
    S.st.make_stands("B10", HANDS)
    S.TQ, S.TA = _tables()
    import facts
    S.ex = {c: facts.EXAMPLES[f] for c, f in (("A", "BF76"), ("B", "BF77"), ("C", "BF78"))}
    S.val = {c: (facts.F[f + ".mean"].value, facts.F[f + ".bar"].value) for c, f in (("A", "BF76"), ("B", "BF77"), ("C", "BF78"))}
    # The words of the signs: the row's plates of these objects (story.py), made here at the scale of the stage.
    kit.own_plates("pin", "pin_sign", "noisy_flag", "quiet_flag", "diff_rail")
    w = {p.obj: (p.t, p.text) for p in kit.s.plates}
    q, n = S.st.quiet, S.st.noisy
    S.signs = fusion.Signs(kit, [
        ("pin", w["pin"][1], _pin_at(q) + Vector((0, 0, .50)), w["pin"][0], 7.2, .16),
        ("pin_sign", w["pin_sign"][1], _pin_at(n) + Vector((.3, 0, .50)), w["pin_sign"][0], 15.0, .16),
        ("noisy_flag", w["noisy_flag"][1], n.gate(1) + Vector((.45, 0, .40)), w["noisy_flag"][0], 17.0, .16),
        ("diff_rail", w["diff_rail"][1], Vector((-1.25, fusion.RAIL17["y"] - .30, fusion.RAIL17["z"] + .02)), w["diff_rail"][0] + .2, T_MERGE, .16)])
    # One gold thread for each world: from the world down to its slot of the difference rail.
    S.threads = []
    for i in range(fusion.WORLDS):
        a = S.st.world_at(i) + Vector((0, -.16, -.06)); b = S.m.slot(i) + Vector((0, 0, .36))
        pts = [fusion.bez(a, a + Vector((0, -.6, .5)), b + Vector((0, .9, .7)), b, j / 23) for j in range(24)]
        c = state.hidden(fusion.poly_curve(f"thread {i + 1}", [pts], .004, kit.RIG, mats.GOLD))
        S.threads.append(c)
    S.card = kit.card("9C", key="b10 card")


def _stand(tr, l): return S.st.stands["B10"][tr.kind][l]


def _pin_at(tr):
    """The top of stand 1 of track tr, left of its card, where the pin goes in."""
    return tr.gate(0) + Vector((-.088, 0, .04))      # left of the card (its edge at -0.068); the head is over the card top


def _thread(i, t, t0):
    x = kit.seg(t, t0 - .5, t0 + .25)
    if 0 < x < 1:
        c = S.threads[i]; c.data.bevel_factor_start = kit.sm(kit.seg(x, .6, 1)); c.data.bevel_factor_end = kit.sm(kit.seg(x, 0, .6)); kit.vis(c, True)


def _drop_case(case, base, t, t0, dt, dur=.2, gone=None):
    """The 12 tiles of a case from t0, dt apart; they shrink away from `gone` (0.2 s)."""
    f = 1.0 if gone is None else 1 - kit.sm(kit.seg(t, gone, gone + .2))
    if f <= 0: return
    for i, d in enumerate(S.ex[case]):
        x = kit.seg(t, t0 + i * dt, t0 + i * dt + dur)
        if x <= 0: continue
        S.m.tiles[base + i].set(d, S.m.slot(i) + Vector((0, 0, .30 * (1 - kit.outb(x)))), s=min(1.0, 4 * x), fade=f)


def _merge_A(t):
    from kit import fusion_stick
    """Case A merges: each black tile slides onto a gold one and both vanish; the two gold tiles left slide to the strip."""
    ex = S.ex["A"]; m = S.m
    gold = [i for i, d in enumerate(ex) if d > 0]; black = [i for i, d in enumerate(ex) if d < 0]
    pairs = [(b, min(gold, key=lambda g: abs(g - b))) for b in black]
    pairs = []; free = gold[:]
    for b in black:
        g = min(free, key=lambda g: abs(g - b)); free.remove(g); pairs.append((b, g))
    for i, d in enumerate(ex):
        if d == 0:
            m.tiles[i].set(0, m.slot(i), fade=1 - kit.sm(kit.seg(t, T_MERGE, T_MERGE + .3))); continue
        if i in black:
            g = dict(pairs)[i]; x = kit.sm(kit.seg(t, T_MERGE, T_MERGE + .6))
            p = m.slot(i).lerp(m.slot(g), x) + Vector((0, 0, .14 * math.sin(math.pi * x) + .065 * kit.seg(t, T_MERGE + .45, T_MERGE + .6)))
            m.tiles[i].set(d, p, fade=1 - kit.sm(kit.seg(t, T_MERGE + .6, T_MERGE + .9))); continue
        if i in dict((g, b) for b, g in pairs):
            m.tiles[i].set(d, m.slot(i), fade=1 - kit.sm(kit.seg(t, T_MERGE + .6, T_MERGE + .9))); continue
        # A gold tile that stays: it slides down to the strip, onto the start of the bar, and goes into it.
        x = kit.sm(kit.seg(t, T_SLIDE, T_SLIDE + .8)); k = free.index(i) if i in free else 0
        dst = Vector((m.strip_x(0) + .15 + .28 * k, fusion_stick.BAR_Y, S.F.STRIP17["z"] + fusion_stick.FLAT))
        p = m.slot(i).lerp(dst, x) + Vector((0, 0, .25 * math.sin(math.pi * x)))
        m.tiles[i].set(d, p, fade=1 - kit.sm(kit.seg(t, T_BAR + .2, T_BAR + .5)))


def pose(t):
    st, m, F = S.st, S.m, S.F
    from kit import fusion_stick
    kit.stage(t, show=False, past=False, light=dict(color=(1, .35, .19)))
    st.pose(t, quiet=1.0, noisy=1.0, deal="B10")
    st.noise(None, True)
    # 0.0 to 0.8: the worlds of B08 go, the worlds of B10 deal in a wave; the new stands rise.
    if t < .3:
        for w in st.deals["B08"]: kit.grow(getattr(w, "e", w), 1 - kit.sm(kit.seg(t, 0, .25)))
    if t < 1.1: st.show_deal("B10", kit.seg(t, .25, 1.0))
    st.show_stands("B10", rise=kit.seg(t, *T_RISE))
    q, n = st.quiet, st.noisy
    # Step 1: the quiet race; the cream flag on stand 1.
    st.race(q, S.TQ, T_Q, DT_Q, t, rest=t > T_Q + 12 * DT_Q + .5)
    _stand(q, 0).flag(CREAM_HEX, kit.seg(t, T_QFLAG, T_QFLAG + .3))
    # Step 2: the pins, with their gold rings.
    for j, tr in enumerate((q, n)):
        t0 = T_PIN[j]; pin = m.pins[j]
        if t < T_B + 2.4 or t >= T_C + .1:
            t1 = t0 if t < T_C else T_C + .1 + .3 * j
            pin.drive(_pin_at(tr), kit.seg(t, t1, t1 + .25))
        else:
            pin.lift(_pin_at(tr), kit.seg(t, T_B + 2.4, T_B + 2.7))
        pin.base(tr.gate(0) - Vector((0, 0, .003)), kit.seg(t, t0 + .2, t0 + .5) if t < T_B + 2.4 or t >= T_C + .1 else 1 - kit.seg(t, T_B + 2.4, T_B + 2.7))
    # Step 3: the noisy race on the same worlds; the tops spin at the world that plays; lane 3 is dropped after world 4.
    if t >= T_N - .2:
        now = st.race(n, [tuple(4 if p is None else p for p in r) for r in S.TA], T_N, DT_N, t, rest=t > T_N + 12 * DT_N + .5)
        if now is not None:
            for j, top in enumerate(st.tops[now]): top.spin(t, T_N + now * DT_N, (now + j) % 6)
    s3 = _stand(n, 2); x = kit.sm(kit.seg(t, T_CULL, T_CULL + .4))
    if x > 0: s3.put(n.gate(2) - Vector((0, 0, .12 * x)), show=x < 1)
    fl = max(kit.seg(t, T_NFLAG, T_NFLAG + .3) * (1 - kit.seg(t, T_FALL, T_FALL + .3)), kit.seg(t, T_B + .2, T_B + .5) * (1 - kit.seg(t, T_C, T_C + .3)))
    _stand(n, 1).flag(RED_HEX, fl)
    # Step 4: the rail and the strip rise; a tile for each world, with its thread.
    m.rise(kit.seg(t, T_RAIL, T_RAIL + .5))
    if t >= T_RAIL:
        m.sign.location.z = F.RAIL17["z"]; kit.vis(m.sign, True)
    if T_TILE0 <= t < T_MERGE:
        for i in range(12): _thread(i, t, T_TILE0 + DT_TILE * (i + 1))
        _drop_case("A", 0, t, T_TILE0 + DT_TILE + .25 - .2, DT_TILE)
    # Step 5: the merge, the bar, the stick.
    if T_MERGE <= t < T_B + .2: _merge_A(t)
    A_mean, A_bar = S.val["A"]; B_mean, B_bar = S.val["B"]
    bar, glow, stick, notch = 0.0, 0.0, None, 0.0
    if t >= T_BAR: bar = A_mean * kit.sm(kit.seg(t, T_BAR, T_BAR + .6))
    if t >= T_STICK:
        u = kit.seg(t, T_STICK, T_STICK + .8)
        frm = m.rest_start()[0]
        L = kit.lerp(.5, PER * A_bar, kit.sm(u))
        notch = kit.sm(kit.seg(t, T_STICK + 1.0, T_STICK + 1.4))
        stick = (L, u, frm)
    if t >= T_B:
        _drop_case("B", 12, t, T_B + .2, .1, gone=T_C)
        bar = kit.lerp(A_mean, B_mean, kit.sm(kit.seg(t, T_B + 1.3, T_B + 2.0)))
        glow = kit.seg(t, T_B + 1.9, T_B + 2.1)
        L = kit.lerp(PER * A_bar, PER * B_bar, kit.sm(kit.seg(t, T_B + 1.0, T_B + 1.5)))
        notch = 1 - kit.seg(t, T_B + 1.0, T_B + 1.3); stick = (L, 1.0, None)
    if t >= T_C:
        _drop_case("C", 24, t, T_C + .2, .1)
        x = kit.sm(kit.seg(t, T_C + .4, T_C + .9))
        bar = B_mean * (1 - x); glow = (1 - x); stick = (PER * B_bar * (1 - x) + 1e-3, 1.0, None); notch = kit.seg(t, T_C + .9, T_C + 1.2)
    if bar > 0: m.show_bar(bar, glow)
    if stick:
        L, u, frm = stick
        m.stick_on_strip(L, u, frm, glow=notch)
    S.signs.show(t)
    # The verdicts.
    if t >= T_FALL - .5: m.say("kept", kit.seg(t, T_FALL - .5, T_FALL - .2) * (1 - kit.seg(t, T_B + 2.2, T_B + 2.4)))
    if T_B + 2.4 <= t < T_C + .9: m.say("changed", kit.seg(t, T_B + 2.5, T_B + 2.8) * (1 - kit.seg(t, T_C + .5, T_C + .7)))
    if t >= T_C + .9: m.say("kept", kit.seg(t, T_C + 1.0, T_C + 1.3))
    # 30.5: the noisy flag falls; quiet stand 1 slides forward and its card flies heavy to the game table.
    s1 = _stand(q, 0); fw = .15 * kit.sm(kit.seg(t, T_FALL, T_FALL + .4))
    if fw > 0: s1.put(q.gate(0) - Vector((0, fw, 0)))
    u = kit.seg(t, T_FALL + .4, T_FALL + 1.3)
    if u > 0:
        kit.vis(s1.cards[0], False)
        a = q.gate(0) - Vector((0, .15, -.13)); b = Vector((*F.BOARD_AT, .02 + .03 + .006 + .003))
        p = a.lerp(b, kit.inc(u)) + Vector((0, 0, .9 * math.sin(math.pi * u)))
        S.card.put(p, (kit.lerp(math.pi / 2 - .12, 0, kit.sm(u)), 0, 0), .3)
    if t >= T_B + 2.6:
        s2 = _stand(n, 1); s2.put(n.gate(1) - Vector((0, .15 * kit.sm(kit.seg(t, T_B + 2.6, T_B + 3.0)), 0)))
    if t >= T_C + 1.5:
        s1.put(q.gate(0) - Vector((0, .15 * kit.sm(kit.seg(t, T_C + 1.5, T_C + 1.9)), 0)))
