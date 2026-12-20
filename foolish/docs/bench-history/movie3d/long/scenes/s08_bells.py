"""S08, M4: one call for three broadcasts.
At the tower the old way plays again as a pale replay: three pulls, three threads from the doll. Then a bar with three bells drops in front
of the tower, and one rope rings all three. Then one move: load, commit, the log sheet, the answer; the push leaves before the log sheet lands."""
import math

ID = "S08"
CHEST = (0, -1.05, 1.35)
BAR_FROM = 2.2            # how high the bar hangs before it drops, in rig units
OLD = 2.1                 # the first thread of the old way starts here; its far point is 0.3 s later

WAIVE = [("G4", "phoneB", 13.0, 17.0, "the build card touches the corner of phone B in the stage-left frame; the layout is the kit's")]


def build(k):
    global kit, hero, card_trips, answer, old_trips, new_trip, push, bots, orbs, token
    kit = k; M = kit.mats; row = kit.s
    hero = kit.hero()
    hops = list(row.hops) + list(getattr(row, "demo", ()))
    card_trips = kit.trips([h for h in hops if h.colour in ("red", "plain")])
    answer = next(x for x in card_trips if x.hop.colour == "plain")
    amber = [h for h in hops if h.colour == "amber"]
    push = kit.trip(amber[0].frm, amber[0].to, amber[0].via or (), back=True, color="amber", t0=amber[0].t0, t1=amber[0].t1, hop=amber[0])
    bots = [kit.trip(h.frm, h.to, h.via or (), back=True, color="amber", t0=h.t0, t1=h.t1, hop=h) for h in amber[1:]]
    old_trips = [kit.trip("doll", "realtime", ("kong",), back=True, color="grey", width=.008, t0=OLD + .5 * i, t1=OLD + .5 * i + .6) for i in range(3)]
    new_trip = kit.trip("doll", "realtime", ("kong",), back=True, color="amber", t0=4.9, t1=5.9)
    orbs = [kit.hidden(kit.ball("push", .075, kit.RIG, M.GLOW)) for _ in range(1 + len(bots))]
    for n in ("realtime", "bells", "postgres", "dial", "game_logs"): kit.town(n)
    # the grey token of the bot loop stands by the doll
    token = kit.actor("bot_token", (-.95, -.75, 1.0)); e = token.e
    kit.lathe("tk", [(1e-4, 0), (.17, 0), (.185, .015), (.185, .05), (.17, .065), (1e-4, .065)], e, [M.GREY], n=40)
    kit.ring("tl", .105, .022, e, M.STEEL, (0, 0, .09), (0, 0, 0), 32)
    kit.box("ta", .07, .07, .03, e, M.INK, (.105, 0, .09), .01)


def pose(t):
    sg, sm, row = kit.seg, kit.sm, kit.s; land = row.marks["bar_lands"]
    kit.stage(t)
    rt = kit.town("realtime"); br = kit.town("bells")
    if t < land:
        kit.dress(3)
        d = kit.inc(sg(t, land - .8, land)); x = 1 - d                       # the bar drops from above and lands at 4.4
        if t > land - .8: br.put(br.loc + kit.Vector((0, 0, BAR_FROM * x * x)))
    else:
        kit.dress(4)
        br.put(br.loc + kit.Vector((0, 0, .06 * kit.ring_down(t - land, 24, 7))))
    old_way(t, rt)
    one_pull(t, br)
    hero_move(t)
    phones(t)
    # the bot loop token wakes with each of its trips
    tk = sg(t, 11.0, 11.3) * (1 - sm(sg(t, 12.7, 13.0)))
    token.put(s=max(tk, 1e-3), show=tk > .01)
    token.e.rotation_euler = (0, 0, 3 * t)


def old_way(t, rt):
    """Three pulls of the single bell, with a pale thread from the doll for each."""
    for tr in old_trips: tr.draw(t, land_fade())
    if t < kit.s.marks["bar_lands"]:
        pull = sum(kit.bump(kit.seg(t, (tr.t0 + tr.t1) / 2 - .22, (tr.t0 + tr.t1) / 2 + .1)) for tr in old_trips)
        ring = sum(math.exp(-(t - m) * 3.0) * math.sin((t - m) * 20) * .55 for m in [(tr.t0 + tr.t1) / 2 for tr in old_trips] if t > m)
        rt.pull(min(1.0, pull)); rt.ring(ring)


def land_fade(): return kit.s.marks["bar_lands"] - .5


def one_pull(t, br):
    new_trip.draw(t, 6.6)
    if t < kit.s.marks["bar_lands"] - .8: return
    m = (new_trip.t0 + new_trip.t1) / 2; sg = kit.seg
    br.pull(kit.bump(sg(t, m - .35, m + .25)) if t < m + .25 else 0.0)
    for i in range(3):
        a = math.exp(-(t - m) * 2.4) * math.sin((t - m) * 21 + .35 * i) * .55 if t > m else 0.0
        br.ring(i, a)


def hero_move(t):
    sg, sm, row = kit.seg, kit.sm, kit.s; H = {h.n: h for h in row.hops if h.colour == "red"}
    mid = lambda tr: (tr.t0 + tr.t1) / 2
    if row.hero[0] <= t < row.hero[1] + .6:
        s = .5 * kit.outb(sg(t, row.hero[0], row.hero[0] + .3)) * (1 - kit.inc(sg(t, row.hero[1] - .3, row.hero[1] + .1)))
        kit.fly(hero, card_trips, t, s=s, fade=12.9, home=CHEST)
        kit.studs(t)
    allp = [push] + bots
    for tr in allp: tr.draw(t, 12.9)
    for o, tr in zip(orbs, allp):
        kit.vis(o, tr.on(t))
        if tr.on(t): o.location = tr.at(t)
    pg = kit.town("postgres"); logs = kit.town("game_logs"); dial = kit.town("dial")
    pg.glow(min(1.0, sum(kit.bump(sg(t, h.t0 + .08, h.t1 - .08)) for h in (H[1], H[2])) + sum(kit.bump(sg(t, b.t0 + .05, b.t1 - .05)) for b in bots)))
    c = H[2]; turn = sm(sg(t, mid(c) - .2, mid(c) + .25))                      # the version turns by one at the commit
    dial.show(44 + turn); dial.lamps(ok=kit.bump(sg(t, mid(c), mid(c) + .8)))
    logs.sheet(sg(t, mid(H[3]) - .05, mid(H[3]) + .5) if t < 14.0 else 0.0)
    rt = kit.town("realtime"); br = kit.town("bells")
    if t > land_fade() + .5 and t >= mid(push):
        m = mid(push); br.pull(kit.bump(sg(t, m - .35, m + .25)))
        for i in range(3): br.ring(i, math.exp(-(t - m) * 2.4) * math.sin((t - m) * 21 + .35 * i) * .55)


def phones(t):
    row = kit.s; A, B = kit.phone("A").put(), kit.phone("B").put(); new = ["AH"]
    ta = answer.t1 - .05; tb = (push.t0 + push.t1) / 2
    glow = lambda x: math.exp(-(t - x) * 3.5) if t >= x else 0.0
    hold = [c for c in kit.props.HAND["A"] if c != "AH"]
    if t < row.hero[0]: A.show(); B.show()
    elif t < 14.6:
        A.show(own=hold, table=new if t >= ta else [], glow=glow(ta))
        B.show(table=new if t >= tb else [], glow=glow(tb))
    else: A.show(); B.show()
