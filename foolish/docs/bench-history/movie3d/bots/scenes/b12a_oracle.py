"""B12a The Oracle (STORYBOARD_BOTS.md lines 1432-1481, BP-O). Times, words and plates: story.scene("B12a").

A finished game plays on the replay table and stops; the card that seat 2 played stays lifted. On a balcony over the table the Oracle
doll comes to the rail and swings its lantern over the table. In the lantern's light four candidate cards rise on their stands, a bar
grows behind each with a whisker (its error), the whiskers shrink as the worlds add up, and at 65,536 worlds the numbers settle and a
chip names the class of each move. The lantern's door opens: inside is a tiny Moscow with two tracks and the stick (its brain).
In the player's browser three helpers run worlds at the same time and send their threads to the bars; the server does no work.
Last, two clocks: Moscow at a seat answers in milliseconds; the Oracle thinks for seconds. The memory lever goes off and on.

The row is story.scene("B12a"): the marks, the table "rows" (the fact and the class of each candidate, best first) and "played" (the
stand of the played card), the keys, the captions and the plates. The scene draws its plates itself (fusion.plate_signs)."""
import math

from mathutils import Vector

ID = "B12a"

# ------------------------------------------------------------------ the fixed layout (metres; the storyboard's stage table)
TABLE = Vector((0, -.60, 0)); TABLE_R, TABLE_Z = .60, .55
BAL = Vector((0, 1.30, 0))
DOLL_AT = Vector((0, 1.38, 1.90)); DOLL_FROM = (-.30, 0)        # it comes 3 steps of 0.10 along the rail (kit/oracle.py: why 1.38)
STAND_X = (-.42, -.14, .14, .42); STAND_Y, STAND_S = -.76, .9
BAR_Y = -.40                                                     # the bars stand far enough behind the cards to show over them
SEATS = (-100, 100, 165, -165)                                    # the four grey dolls: degrees from the front, + to the right
GREY_R, GREY_H = .86, .60
REEL_AT = Vector((-.95, -1.25, 0))
FRAME_AT, FRAME_W, FRAME_D = Vector((-2.0, -.9, 0)), 1.80, 2.00
HELPERS = [Vector((-2.70, -1.05, 0)), Vector((-2.15, -.35, 0)), Vector((-1.60, -1.05, 0))]
STACK_D, STACK_S = Vector((.32, -.10, 0)), .85                    # the stack of three toy worlds stands at the right of its helper
CRATE_AT = Vector((-2.0, -1.55, 0))
SERVER_AT = Vector((-4.2, 1.6, 0))
MOSCOW_AT, MTABLE_AT, MTABLE_R, MTABLE_Z = Vector((3.10, .10, 0)), Vector((3.10, -.80, 0)), .30, .45
MCLOCK_AT, OCLOCK_AT = (3.72, -.70), (-1.05, 1.56)               # the clock of the Oracle stands on the balcony floor
LEVER_AT = Vector((1.05, BAL.y - .48 + .04, 1.90 + .30 + .003))         # on the rail top, right

# The replay: six cards, (seat, card); seat 2 plays the 9 of clubs last.
PLAYS = [(0, "8H"), (1, "TH"), (2, "8D"), (3, "QD"), (0, "6C"), (1, "9C")]
CANDS = ["6C", "TC", "9C", "QC"]            # seat 2's four candidate moves, best first; stand 3 holds the played card
MOSCOW_HAND = ["7S", "9H", "JD", "QS", "AD"]
STEPS_ERR = (.30, .15, .07, .03, .005)      # the error of each row before and after each of the 4 whisker steps (the last: BF232)
WOBBLE = ((.6, -.5, .8, -.7), (-.4, .7, -.3, .5), (.5, -.2, -.6, .3), (-.3, .4, .2, -.5), (.2, -.3, .1, .2))   # fixed, no draw
MEM_OFF = (3.26, 3.24, 3.36, 3.44)          # the bar heights with memory off (no plate prints them)
# The camera keys of this scene (t, az, el, dist, target, lens): the row's keys with two changes, sent to WP0c as a patch.
# The first key sees the whole doll on the balcony (the row's key cuts its head); the lantern key looks at the lantern where it hangs.
KEYS = [(0.0, -8, 18, 7.4, (0, .25, 1.40), 32), (5.0, -8, 18, 7.4, (0, .25, 1.40), 32), (5.6, 0, 30, 4.4, (0, -.5, .9), 38),
        (12.0, 0, 30, 4.4, (0, -.5, .9), 38), (13.0, 0, 20, 1.1, (0, -.06, 2.45), 40), (13.6, 0, 20, 1.1, (0, -.06, 2.45), 40),
        (15.2, -18, 30, 5.6, (-1.9, -.9, .5), 34), (18.0, -18, 30, 5.6, (-1.9, -.9, .5), 34), (19.2, 8, 14, 3.0, (3.4, -.4, .9), 34),
        (20.2, 8, 14, 3.0, (3.4, -.4, .9), 34), (21.0, 0, 20, 6.6, (1.5, .3, 1.6), 30), (24.0, 0, 20, 6.6, (1.5, .3, 1.6), 30)]
CHIP_OF = {"Best": "gold", "Good": "green", "Inaccuracy": "amber", "Mistake": "red", "Blunder": "red"}


class Stage:
    """All objects of B12a. Made once in build()."""


def _seat_xy(deg, r):
    a = math.radians(deg); return Vector((TABLE.x + r * math.sin(a), TABLE.y - r * math.cos(a), 0))


def _value(j, k):
    """The number of row j after whisker step k: the true one plus a fixed wobble of the error."""
    return S.vals[j] + WOBBLE[k][j] * STEPS_ERR[k]


def build(k):
    global kit, S, M
    kit = k; S = Stage(); M = kit.s.marks
    from kit import citydolls, fusion, mats, oracle, timeline, transformer, worlds
    from kit.actor import chain
    import facts
    S.O, S.chain = oracle, chain
    rows = kit.s.tables["rows"]
    S.vals = [facts.F[f].value for f, _ in rows]; S.cls = [c for _, c in rows]; S.played = kit.s.tables["played"] - 1
    S.worst, S.best = max(S.vals), min(S.vals)
    # the replay table, its four grey dolls, the tape reel
    S.table = transformer.GameTable("replay_table", TABLE, r=TABLE_R, z=TABLE_Z, seats=0)
    S.felt = S.table.top_z
    grey = mats.mat("grey doll", mats.hexc("#8A8F98"), 0, .55, .3)
    S.greys = [transformer.Reader(f"grey {j + 1}", _seat_xy(a, GREY_R), yaw=math.radians(a) + math.pi, paint=grey, glasses=False) for j, a in enumerate(SEATS)]
    S.reel = oracle.Reel("tape", REEL_AT, to=TABLE + Vector((-.42, -.38, TABLE_Z + .006)))
    S.cards = [kit.card(c, key=f"replay {i} {c}", edge=oracle.lac("#FFD27A", .3, 0, 0, 6.0) if i == len(PLAYS) - 1 else None) for i, (_, c) in enumerate(PLAYS)]
    # the balcony, the Oracle doll, the lantern, the lever, the Oracle's clock
    S.bal = oracle.Balcony("balcony", BAL)
    S.doll = oracle.Doll()
    S.lan = oracle.Lantern()
    kit.name("small_moscow", S.lan.mini.unit); kit.name("converged", S.lan.chip_o)
    S.lever = oracle.Lever("lever", LEVER_AT)
    kit.name("lever_on", S.lever.stops[0]); kit.name("lever_off", S.lever.e)       # "memory off" is the place the whole lever shows
    S.oclock = timeline.Clock2(1.0, 1.0, OCLOCK_AT, r=.24, post=.50, key="oracle_clock")
    S.oclock.e.location.z = 1.90 + oracle.LIFT
    # the candidate stands and the bars
    S.stands = [worlds.Stand(j + 1, [c], key=f"stand {j + 1}") for j, c in enumerate(CANDS)]
    S.bars = [oracle.Bar(f"bar{j + 1}", (TABLE.x + x, BAR_Y, S.felt + oracle.LIFT)) for j, x in enumerate(STAND_X)]
    kit.name("played_flag", S.stands[S.played].pole)
    for j in range(4): kit.name(f"chip{j + 1}", S.bars[j].chip_e)
    # the browser frame, the crate, the helpers with their stacks of toy worlds, the threads, the dark server doll
    S.frame = oracle.Frame("browser_frame", FRAME_AT, FRAME_W, FRAME_D)
    S.crate = oracle.crate("oracle.wasm", key="oracle_crate", loc=CRATE_AT)
    S.helpers = [oracle.Doll(f"helper{j + 1}", oracle.HELPER_H, pole=False) for j in range(3)]
    S.stacks = [[worlds.World(4, f"worker {j + 1} world {k}") for k in range(3)] for j in range(3)]
    S.marbles = worlds.Marbles("oracle marbles", 16, r=.04)
    S.threads = []
    for j, p in enumerate(HELPERS):
        a = p + Vector((0, 0, .44)); b = Vector((TABLE.x + STAND_X[j] * .6, BAR_Y + .02, S.felt + .75))
        pts = [fusion.bez(a, a + Vector((.2, .2, .7)), b + Vector((-.6, -.1, .5)), b, i / 31) for i in range(32)]
        S.threads.append(kit.hidden(fusion.poly_curve(f"oracle thread {j + 1}", [pts], .012, kit.RIG, oracle.lac("#FFD27A", .3, 0, 0, 3.0))))
    srv = mats.mat("server doll", mats.hexc("#3A4250"), 0, .7, .1)       # slate, matte: a doll with no work
    S.server = transformer.Reader("server_doll", SERVER_AT, paint=srv, glasses=False)
    # Moscow at its own small table, with its clock
    S.moscow = citydolls.make(7, .80 / 2.20)
    S.moscow.rack.hand(MOSCOW_HAND)
    S.mtable = transformer.GameTable("moscow table", MTABLE_AT, r=MTABLE_R, z=MTABLE_Z, seats=0)
    S.mclock = timeline.Clock2(1.0, 1.0, MCLOCK_AT, r=.32, post=.50, key="moscow_clock")
    # the words on the stage: the plates of the row
    places = {"replay_table": REEL_AT + Vector((0, 0, .62)), "tape": TABLE + Vector((.42, -.10, TABLE_Z + .34)),
              "played_flag": TABLE + Vector((STAND_X[S.played] + .14, STAND_Y - .02, TABLE_Z + .26)),
              "converged": Vector((.22, -.10, 2.78)),
              "browser_frame": FRAME_AT + Vector((-FRAME_W / 2 + .05, -FRAME_D / 2 + .10, .35)), "oracle_crate": CRATE_AT + Vector((0, -.12, .42)),
              "server_doll": SERVER_AT + Vector((.55, -.2, .55)),
              "moscow_clock": Vector((MCLOCK_AT[0], MCLOCK_AT[1] - .10, 1.32)), "oracle_clock": Vector((OCLOCK_AT[0] - .2, OCLOCK_AT[1] - .80, 2.10)),
              "lever_on": LEVER_AT + Vector((-.10, -.14, .62)), "lever_off": LEVER_AT + Vector((.42, -.14, .50))}
    for j in range(4):
        places[f"bar{j + 1}"] = Vector((TABLE.x + STAND_X[j], BAR_Y - .03, 0))         # moved with the bar top in pose()
        places[f"chip{j + 1}"] = Vector((TABLE.x + STAND_X[j], STAND_Y - .17, S.felt + .03))
    for j, p in enumerate(HELPERS): places[f"helper{j + 1}"] = p + Vector((0, -.05, .66))
    small = {"played_flag": .15, "converged": .10, "lever_on": .22, "lever_off": .22, "oracle_crate": .30}
    small.update({f"chip{j + 1}": .13 for j in range(4)})
    S.signs = fusion.plate_signs(kit, places, size=.16, sizes=dict(small, replay_table=.24, tape=.24, browser_frame=.22, server_doll=.26,
                                                                    moscow_clock=.24, oracle_clock=.24, helper1=.20, helper2=.20, helper3=.20))


def _replay(t):
    """The finished game: six cards fly from their seats to the felt; the last one (seat 2's 9 of clubs) stays lifted 0.05 and glows."""
    t0s = M["tape"] + .3; gap = M["tape_gap"]
    for i, ((seat, c), card) in enumerate(zip(PLAYS, S.cards)):
        t0 = t0s + gap * i; u = kit.seg(t, t0, t0 + .35)
        if u <= 0 or (t >= 12.0 and not i == len(PLAYS) - 1): card.put((0, 0, 0), show=False); continue
        a = _seat_xy(SEATS[seat], .50) + Vector((0, 0, S.felt + .25))
        last = i == len(PLAYS) - 1
        b = TABLE + Vector((-.36 + .145 * i, .32, S.felt + .006 * (i + 1) + .0018))       # the tricks lie in a row at the back of the felt
        if last: b = TABLE + Vector((.16, -.14, S.felt + .05))                              # seat 2's card stays lifted
        p = a.lerp(b, kit.sm(u)) + Vector((0, 0, .18 * math.sin(math.pi * u)))
        rot = (0, 0, math.radians((-12, 8, -4, 14, -9, 0)[i]) * kit.sm(u))
        if last:        # at "rise" it goes into the slot of the played stand and becomes that stand's card
            v = kit.seg(t, M["rise"] + .15 * S.played + .2, M["rise"] + .15 * S.played + .7)
            if v >= 1: card.put(p, show=False); kit.vis(S.stands[S.played].cards[0], True); continue
            kit.vis(S.stands[S.played].cards[0], False)
            if v > 0:
                q = TABLE + Vector((STAND_X[S.played], STAND_Y, S.felt + .04 + .11))
                p = p.lerp(q, kit.sm(v)) + Vector((0, 0, .15 * math.sin(math.pi * v))); rot = (kit.sm(v) * (math.pi / 2 - .12), 0, 0)
                card.put(p, rot, kit.lerp(.30, .8 * STAND_S * .17 / .46, kit.sm(v))); continue
        card.put(p, rot, .30)


def _mem(t):
    """(off, u): off is True while the bars show the memory-off numbers; u the growth of the bars (0 to 1)."""
    a, b, g = M["lever_off"], M["lever_on"], M["regrow"] - M["lever_off"]
    if t < a: return False, 1.0
    if t < a + g: return False, 1 - kit.sm(kit.seg(t, a, a + g))
    if t < b: return True, kit.smer(kit.seg(t, a + g, a + g + .8))
    if t < b + g: return True, 1 - kit.sm(kit.seg(t, b, b + g))
    return False, kit.smer(kit.seg(t, b + g, b + g + .8))


def _bars(t):
    """The bars of the four candidates: they grow, the whiskers shrink in four steps, the numbers settle; memory off and back on."""
    w0, gap = M["whisker1"], M["whisker_gap"]
    k = min(4, sum(t >= w0 + gap * i for i in range(4)))
    settle = kit.sm(kit.seg(t, M["settle"], M["settle"] + .3))
    off, mu = _mem(t)
    grow = kit.seg(t, M["bars"], M["bars"] + .5) * mu
    tops = []
    for j, b in enumerate(S.bars):
        if k == 0: v, e = _value(j, 0), STEPS_ERR[0]
        else:
            ts = w0 + gap * (k - 1); x = kit.sm(kit.seg(t, ts, ts + .3))
            v = kit.lerp(_value(j, k - 1), _value(j, k), x); e = kit.lerp(STEPS_ERR[k - 1], STEPS_ERR[k], x)
        v = kit.lerp(v, S.vals[j], settle)
        if off: v = MEM_OFF[j]
        b.set(v, e, grow, worst=S.worst + .06, best=S.best)
        tops.append(b.top)
        tc = M["settle"] + .15 * j
        b.chip(S.O.CHIP[CHIP_OF[S.cls[j]]], kit.seg(t, tc, tc + .35) * (0 if off else mu))
    return tops


def _clock(c, t, t0, secs, lap=1.0):
    """A clock where one turn of the hand (the 300 degrees of the gold arc) is `lap` seconds: the gold arc fills as the time runs and the
    hand goes around once a second. Moscow's milliseconds are a sliver; the Oracle's seconds fill the arc and the hand keeps turning."""
    show = kit.seg(t, t0 - .5, t0)
    c.e.scale = (max(1e-3, kit.outb(show)),) * 3; kit.vis(c.e, show > 1e-3)
    run = max(0.0, min(t - t0, secs))
    c.grey.data.bevel_factor_end = 0.0; kit.vis(c.grey, False)
    c.gold.data.bevel_factor_end = max(min(1.0, run / lap), .012); kit.vis(c.gold, run > 0)
    c.hand.rotation_euler = (0, 0, -math.radians(300 * run / lap))


def pose(t):
    kit.stage(t, show=False, past=False, **kit.world.air_kw("red-gold", t, level=.6))
    kit.look(*kit.keyed(t, KEYS))
    for a in (S.table, S.reel, S.bal, S.frame, S.mtable): a.put()
    S.lever.put(s=2.0)
    for g in S.greys: g.put(s=GREY_H / 1.20)
    S.server.put(s=.5 / 1.20)
    S.reel.turn(-math.tau * 1.2 * kit.seg(t, M["tape"], M["stop"]))
    _replay(t)
    # the Oracle doll comes to the rail (3 steps), then lowers the pole over the table; it turns to the lever while it pulls it
    d = S.doll
    d.set(DOLL_AT)
    d.walk(t, M["waddle"], M["swing"] - .1, DOLL_FROM, (0, 0), 3)
    turned = kit.seg(t, M["lever_off"] - .5, M["lever_off"]) * (1 - kit.seg(t, M["lever_on"] + .4, M["lever_on"] + .8))
    d.add(yaw=math.radians(24) * kit.sm(turned))
    d.idle(t)
    d.lean(kit.smer(kit.seg(t, M["swing"], M["swing"] + .6)))
    S.lan.hang(S.chain(d.tip).translation, t, swing=kit.seg(t, M["swing"] + .4, M["swing"] + 1.4))
    S.lan.mini.set((0, .025, 0)); S.lan.mini.idle(t)
    S.lan.door(kit.seg(t, M["door"], M["door"] + .6) * (1 - kit.seg(t, 17.4, 17.9)))
    S.lan.chip(kit.seg(t, M["settle"] + .2, M["settle"] + .5))
    aim = (TABLE + Vector((0, -.05, TABLE_Z))).lerp(Vector((TABLE.x + STAND_X[0], BAR_Y, TABLE_Z)), kit.smer(kit.seg(t, M["light_best"], M["light_best"] + .6)))
    S.lan.light(aim, kit.seg(t, M["swing"] + .2, M["swing"] + .8))
    # the stands rise in the lantern's light; the played stand has a flag
    for j, s in enumerate(S.stands):
        r = kit.outb(kit.seg(t, M["rise"] + .15 * j, M["rise"] + .15 * j + .35))
        s.put((TABLE.x + STAND_X[j], STAND_Y, S.felt + S.O.LIFT), s=STAND_S * max(r, 1e-3), show=r > 1e-3)
    S.stands[S.played].flag("#F3E2BD", kit.seg(t, M["settle"] + .2, M["settle"] + .5))
    tops = _bars(t)
    # the browser: the crate opens, the helpers run worlds at the same time, the threads rise to the bars
    S.crate.put(); S.crate.lid(kit.sm(kit.seg(t, M["crate_open"], M["crate_open"] + .5)))
    T0, T1 = M["helpers"], 18.0
    pts, lanes = [], []
    for j, (h, p) in enumerate(zip(S.helpers, HELPERS)):
        h.set(p); h.idle(t)
        if t >= T0: h.tilt(t, T0 + .1 * j, 6, 2.0, .2, .3)
        base = p + STACK_D
        for k, w in enumerate(S.stacks[j]):
            z = k * (w.HT + .003) * STACK_S; a = .4 * k
            w.put(base + Vector((0, 0, z)), yaw=a, s=STACK_S)
            if T0 <= t < T1:
                x = (t - T0) + .33 * j + .21 * k; ph = x % 1.1
                q = w.marble(min(1.0, ph), 1 + (j + 2 * k + int(x / 1.1)) % 4)
                c, s = math.cos(a), math.sin(a)
                pts.append(base + Vector((q.x * c - q.y * s, q.x * s + q.y * c, q.z)) * STACK_S + Vector((0, 0, z))); lanes.append(j + 2)
    S.marbles.set(pts, lanes)
    for j, c in enumerate(S.threads):
        x = kit.seg(t, M["threads"] + .2 * j, M["threads"] + .2 * j + .8) * (1 - kit.seg(t, 17.4, 17.9))
        c.data.bevel_factor_start = 0; c.data.bevel_factor_end = kit.sm(x); kit.vis(c, x > 1e-3)
    # Moscow at a seat plays one card fast; its clock shows a sliver; the Oracle's clock turns for seconds
    m = S.moscow; m.set(MOSCOW_AT); m.idle(t); m.rack.hand(MOSCOW_HAND)
    if t >= M["moscow_plays"]: m.play(t, 2, M["moscow_plays"], MTABLE_AT + Vector((0, 0, MTABLE_Z + .006)))
    _clock(S.mclock, t, M["moscow_plays"] + .1, .0089)
    _clock(S.oclock, t, M["moscow_plays"] + .6, 6.0)
    S.lever.pull(kit.sm(kit.seg(t, M["lever_off"], M["lever_off"] + .3)) * (1 - kit.sm(kit.seg(t, M["lever_on"], M["lever_on"] + .3))))
    where = {f"bar{j + 1}": Vector((TABLE.x + STAND_X[j], BAR_Y - .03, S.felt + tops[j] + .12)) for j in range(4)}
    hide = [f"{n}{j + 1}" for n in ("bar", "chip") for j in range(4)] if M["lever_off"] <= t < M["lever_on"] + 1.0 else []      # memory off
    if t >= M["rise"]: hide += ["replay_table", "tape"]
    if t >= 12.0: hide += ["played_flag"]
    if 12.0 <= t < M["lever_off"]: hide += [f"{n}{j + 1}" for n in ("bar", "chip") for j in range(4)] + ["played_flag"]      # the lantern and the browser shots
    if t >= 17.9: hide += ["converged", "browser_frame", "oracle_crate", "server_doll", "helper1", "helper2", "helper3"]
    where["converged"] = S.chain(S.lan.chip_o).translation + Vector((.16, -.05, .06))
    S.signs.show(t, where=where, off=hide)
