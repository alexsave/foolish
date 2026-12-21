"""S12, M8 on AWS Lambda. The town folds into painted fronts, and the services of AWS come up between them.
The doll is there only while a call runs: it fills when a card arrives and empties to a wire figure after it.
One move makes 9 trips. Then the gateway drops the pushes over its limit, and one of them was for Player B."""
import math

from scenes.s09_bytes_and_c import Shade

ID = "S12"
CLAP = dict(gotrue=2.6, postgrest=3.1, postgres=3.6, realtime=4.1)      # the four sounds "board flat"
SLIDE = dict(postgres=4.45, realtime=5.75)
# The camera. The keys of story.py stay where no better place was found; the two ends are the handover.
KEYS = [(0.0, -4, 13, 7.8, (.1, .3, 1.2), 33), (1.5, -4, 13, 7.8, (.1, .3, 1.2), 33), (3.4, -18, 30, 10.8, (.6, .1, .6), 30), (10.9, -7, 32, 10.7, (.7, -.2, .4), 30),
        (12.8, 0, 25, 9.1, (-.12, -.5, .82), 36), (22.2, 3, 25, 8.8, (-.12, -.5, .66), 36),
        (23.4, 17, 36, 5.3, (-.1, -.2, 1.34), 36), (25.0, 15, 36, 5.2, (-.1, -.2, 1.34), 36), (27.8, -18, 30, 8.3, (.80, .2, 1.05), 34), (29.9, -17, 30, 8.2, (.80, .2, 1.05), 34), (32.6, -5, 38, 12.0, (1.15, -.1, .5), 30), (41.2, -1, 38, 11.9, (1.15, -.1, .5), 30),
        (43.2, -14, 29, 9.3, (2.85, -1.2, 1.08), 34), (45.2, -14, 29, 9.2, (2.85, -1.2, 1.08), 34), (47.4, -13, 29, 9.1, (2.85, -1.2, 1.0), 34), (51.8, -11, 29, 9.05, (2.85, -1.25, .96), 34),
        (53.6, -14, 29, 9.2, (2.85, -1.2, 1.08), 34), (57.2, -14, 29, 9.2, (2.85, -1.2, 1.08), 34),
        (58.9, -3, 31, 11.8, (4.0, 0, .4), 30), (61.0, -3, 31, 11.8, (4.0, 0, .4), 30), (64.0, -4, 13, 7.8, (.1, .3, 1.2), 33)]
WAIVE = [("G4", "phoneB", 63.0, 63.5, "the phone goes out of the frame past the note, while the camera moves to the border")]
FREE = (5, 6, 7)         # the used dolls behind the numbers and the card are off from the close shot of the desk to the end; no frame shows them go
# The calls: (start, end) of each copy of the program.
MAIN = [(-9, 11.35), (13.6, 16.1), (18.0, 21.0), (22.75, 41.2), (42.5, 43.3), (44.4, 45.4), (46.45, 47.2), (53.0, 99)]
TWO = [(18.1, 21.0), (42.9, 44.0), (45.0, 46.4), (53.3, 54.6), (55.7, 56.9)]
THREE = [(42.4, 43.6), (44.7, 45.9), (53.8, 55.2)]
AT2, AT3 = (-1.95, .1, 0), (.95, 2.35, 0)
CHEST = (0, -1.05, 1.28)
GATE = (2.7, -1.2, 1.15)
AFAR = [(6.0, -2.6, .3), (6.3, -2.1, .2), (5.6, -3.0, .3)]               # the phones of the other games
LAND_B = (2.28, -2.12, .06)
TAGS = [("players", "A and B"), ("A's dashboard", "none"), ("B's dashboard", "none"), ("Player A", "phone A"), ("Player B", "phone B"), ("spectators", "none")]      # in the order of the Query trips


def build(k):
    global kit, V, cloud, shade, prog, two, three, wires, lam, hero, guests, desk, key, tags, look, txn, posts, answer, arrive, slot, dots, pulse, said, names
    from kit import cloud
    kit = k; V = kit.Vector; M = kit.mats; row = kit.s
    kit.own_plates("phoneB")                                                    # it leaves with a move, so that the scene poses it
    prog = cloud.Program(kit.doll(8)); two = cloud.Copy("doll2", kit.doll(8), AT2); three = cloud.Copy("doll3", kit.doll(8), AT3)
    wires = [(kit.cloud("outline"), V((0, 0, 0)), MAIN), (kit.cloud("outline2"), V(AT2), TWO), (cloud.outline("outline3")(AT3), V(AT3), THREE)]
    lam = kit.cloud("lam"); hero = kit.hero(); kit.seed().lsize = .12; kit.icon("check")
    for n, size in dict(url=.28, dynamodb=.30, gateway=.26).items(): kit.cloud(n).lsize = size
    kit.cloud("url").plate_at = (-1.55, -.02, .72); kit.cloud("outline").lsize = .26; kit.cloud("outline").plate_at = (1.75, .15, 1.30)
    names = [o for f in kit.cloud("boards").flats.values() for o in f.children if o.name.startswith("ad") or o.type == "FONT"]          # the old addresses on the fronts
    kit.actor("other_games", (-1.95, -2.2, 0), lsize=.24, tilt=.3); kit.actor("dropped", (1.35, -.45, 0), lsize=.22, tilt=.3); kit.actor("c_base", (-2.3, 0, 0), lsize=.26, tilt=.3)

    # three cards that show how a copy takes a call
    P = kit.paths.Trip; a, b, u, d = kit.port("phoneA"), kit.port("phoneB"), kit.port("url"), V(CHEST); d2 = V((AT2[0], AT2[1] - 1.05, 1.22))
    # The first is the ace of Player A. The two at the same time are from other games, so they come from other places, and a sign says so.
    far1, far2 = V((-6.2, -3.4, .9)), V((6.2, -3.4, .9))
    guests = [(hero, P(a, d, [u], t0=12.5, t1=13.5), P(d, a, [u], t0=16.0, t1=17.0)),
              (kit.card("9D", edge=M.GOLD), P(far2, d, [u], t0=16.9, t1=17.9), P(d, far2, [u], t0=20.9, t1=21.8)), (kit.card("TC", edge=M.GOLD), P(far1, d2, [u], t0=17.0, t1=18.0), P(d2, far1, [u], t0=20.9, t1=21.8))]

    # the desk inside the open doll: the key, the seal, the kernel
    desk = kit.actor("desk", (0, 0, .97)); kit.lathe("dd", [(1e-4, 0), (.74, 0), (.76, .012), (.74, .025), (1e-4, .025)], desk.e, [M.FELT], n=64); kit.ring("dr", .755, .014, desk.e, M.GOLD, (0, 0, .012))
    key = kit.actor("key", (0, 0, 0)); e = key.e
    kit.lathe("kf", [(1e-4, 0), (.085, 0), (.095, .012), (.095, .045), (.03, .06), (1e-4, .06)], e, [M.GOLD], n=32); kit.lathe("ks", [(.024, .05), (.024, .42)], e, [M.GOLD], n=20)
    kit.ring("kb", .10, .026, e, M.GOLD, (0, 0, .53), (math.pi / 2, 0, 0)); kit.ball("kc", .035, e, M.RED, (0, 0, .42))
    for z, w in ((.12, .12), (.20, .09)): kit.box("kt", w, .03, .04, e, M.GOLD, (.02 + w / 2, 0, z), .006)

    # the trips: a tag for each lookup, the card for the transaction, a board for each push
    H = [h for h in row.hops if h.colour == "red"]; by = {h.n: h for h in H}; h2 = by[2]
    look = kit.trips([by[n] for n in (1, 3, 4, 5, 7, 9)])
    txn = P(d, V((2.38, .72, 1.55)), color="red", t0=h2.t0, t1=h2.t1, hop=h2)
    posts = [(P(kit.port("doll"), kit.phone(h.to[-1]).loc + V((0, -.02, 1.36)), [V(GATE)], color="red", t0=h.t0, t1=h.t1, hop=h), kit.board("post " + h.to[-1], table=("AH",)), h.to) for h in H if h.to.startswith("phone")]
    ans = next(h for h in list(row.hops) + list(getattr(row, "demo", ())) if h.colour == "plain"); answer = P(d, a, [u], t0=ans.t0, t1=ans.t1, hop=ans)
    arrive = P(a, V((-.01, .12, 1.52)), [u], t0=row.hero[0], t1=22.8)
    tags = []
    for i, (ask, got) in enumerate(TAGS):
        r = kit.actor(f"tag{i}"); r.e.rotation_mode = "QUATERNION"; w = 2.3
        kit.box("tb", w, .48, .02, r.e, M.CREAM, (0, 0, 0), .008); kit.box("tg", w + .05, .53, .014, r.e, M.GOLD, (0, 0, -.004), .008)
        tags.append((r, [kit.hidden(kit.text(s, .34, r.e, M.INK, (0, -.005, .022), (0, 0, 0), depth=.003)) for s in (ask, f"{ask}: {got}")]))
    # the place on phone B where the card has to be, and the way that the push did not go
    f = kit.phone("B"); slot = kit.hidden(kit.empty("slot", f.e)); slot.location = (0, -.066, .66); pulse = M.mat("slotm", (0, 0, 0), emit=(1, .12, .04), es=3)
    for x, z, w, h in ((0, .135, .22, .014), (0, -.135, .22, .014), (-.103, 0, .014, .27), (.103, 0, .014, .27)): kit.box("sl", w, .006, h, slot, pulse, (x, 0, z - h / 2), 0)
    way = kit.paths.Path(V(GATE), kit.port("phoneB")); dots = [kit.hidden(kit.ball("dot", .024, kit.RIG, pulse, way.at(i / 8))) for i in range(1, 8)]
    P0 = [p for p in row.plates if p.obj == "phoneB"]; said = (P0[0].t, P0[1].t, kit.hidden(kit.plate(f.e, P0[0].text, .28, (0, -.24, 0), .35, "phoneB_wait")))
    shade = [Shade(kit), Shade(kit, .7, "NUM1")]; plan(row)


def cross(b):
    """Two red bars over the face of a board, hidden until the gateway drops it."""
    e = kit.hidden(kit.empty("cut", b.e)); e.location = (0, 0, .03); m = kit.mats.mat("cutm", (.6, .008, .004), emit=(1, .015, .005), es=.7)
    for a in (.92, -.92): q = kit.empty("cutb", e); q.rotation_euler = (0, 0, a); kit.box("cb", .74, .05, .012, q, m, (0, 0, 0), 0)
    return e


def plan(row):
    """The pushes of the full load, before and after the limit goes up: (board, launch, at the gate, the way, what happens, data)."""
    global pushes, crosses
    r = kit.rng("s12 pushes"); jam, gap = row.marks["jam"], .9; src = [V((0, -.7, .95)), V((AT2[0], AT2[1] - .7, .95)), V((AT3[0], AT3[1] - .7, .8))]
    ev = [(x, "far", r.randrange(3)) for x in (42.75, 42.98, 43.2, 45.65)]
    for i, x in enumerate([jam + i * gap for i in range(6)] + [43.85, 44.75, 45.4, 46.5]):
        ev.append((x, "B" if i == 3 else "drop", (r.uniform(-1.15, -.05), r.uniform(-.25, .55), r.uniform(-2.6, 2.6), r.uniform(0, 1))))
    up = row.marks["limit_up"]
    ev += [(up + .16 + i * .12, ("B2", "far", "far", "A2")[i] if i < 4 else "far", i % 3) for i in range(8)] + [(53.75 + i * .33, "far", i % 3) for i in range(11)]
    ev.sort(key=lambda e: e[0]); pushes, pool, free = [], [], []
    for x, what, data in ev:
        t0 = x - .62; end = {"drop": 51.2, "B": 1e9}.get(what, x + .75)
        i = next((j for j, e in enumerate(free) if e < t0 and what != "B"), None)
        if i is None: i = len(pool); pool.append(kit.board(f"push{i}", table=("AH",) if what == "B" else (("8D",), ("KC",), ("7H", "7S"), ("TD",))[i % 4])); free.append(0)
        free[i] = end; s = src[(0, 2, 1)[len(pushes) % 3]] if x < 47 or x > 53.6 else src[0]
        if what == "B":
            e = pool[i].e; kit.box("sb", .50, .13, .02, e, kit.mats.CREAM, (0, .40, -.005), .006); kit.text("Player B", .115, e, kit.mats.INK, (0, .398, .018), (0, 0, 0), depth=.003)
        pushes.append((pool[i], t0, x, kit.paths.Path(s, V(GATE), lift=.35), what, data))
    crosses = {b.key: cross(b) for b in pool}


# ---------------------------------------------------------------- the parts of the pose
def pose(t):
    sg = kit.seg
    opts = prog.at(t, MAIN); op = kit.span(t, 22.9, 26.1, .45, .55)
    if op > 0: opts["open"] = op
    dark = .45 * kit.span(t, 11.2, 22.6, 1.2, 1.2) + .55 * kit.span(t, 46.2, 53.0, 1.2, .6)
    kit.stage(t, gain=1 - dark * .6, light=dict(key=1 - dark * .55, fill=1 - dark * .7, cool=1 - dark * .4, sheen=1 - dark * .7), past=FREE if t > 24.5 else True, **opts)
    v = kit.keyed(t, KEYS); kit.look(*v); [x.pose(t, v[4]) for x in shade]; cam = v[3] + camball(*v[:3])
    scenery(t); phones(t)
    two.at(t, TWO); three.at(t, THREE)
    show = kit.span(t, 11.3, 22.6, .3, .5) + kit.span(t, 41.1, 57.8, .4, .8)
    for i, (w, at, calls) in enumerate(wires):
        on = show if i == 0 else kit.span(t, 16.9, 22.4, .5, .5) * (i == 1) + kit.span(t, 41.5, 57.6, .5, .8)
        if on > .01: d = cam - at; w.put(s=on); w.look(math.atan2(d.x, -d.y))
    if 12 < t < 22.6: x = kit.outb(sg(t, 12.1, 12.9)) * (1 - kit.inc(sg(t, 21.9, 22.5))); lam.put(lam.loc + V((0, 0, 2.6 * (1 - x))))
    if 2 < t < 6: kit.obj("c_base").put()
    if 12 < t < 22: callers(t); x = kit.inc(sg(t, 21.0, 21.4)); kit.obj("other_games").put(s=1 - x, show=t > 16.9 and x < .99)
    if 43 < t < 47: x = kit.inc(sg(t, 46.0, 46.4)); kit.obj("dropped").put(s=1 - x, show=x < .99)
    if 21.9 < t < 42.3: hero_move(t)
    if 41.9 < t < 58: full_load(t)


def camball(az, el, dist):
    a, e = math.radians(az), math.radians(el); return V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist


def scenery(t):
    """The town folds into painted fronts; two of them roll aside, and the services of AWS come up."""
    sg = kit.seg; town = kit.town
    if t < 4.2:
        kit.dress(7, ("phone A", "phone B"))                                    # phones() does the two phones
        for n, a0 in dict(cron=1.7, game_logs=1.7, dial=3.0, bells=3.5, kong=2.3).items():
            x = 1 - kit.inc(sg(t, a0, a0 + .6)); town(n).put(s=x, show=x > .01)
        for n, c in CLAP.items():
            x = kit.inc(sg(t, c - .4, c)); town(n).put(s=(1 + .06 * x, kit.lerp(1, .05, x), kit.lerp(1, .6, x)), show=t < c)
    if t >= CLAP["gotrue"]:
        b = kit.cloud("boards").put()
        for n, c in CLAP.items():
            s = SLIDE.get(n); x = kit.smer(sg(t, s, s + .8)) if s else 1.0
            b.flat(n, slide=x, sway=.16 * kit.ring_down(t - c, 11, 4) * (t < c + 2.5), show=t >= c, track=kit.sm(sg(t, s - .4, s)) if s else 1)
    x = kit.outb(sg(t, 8.9, 9.3)) * (1 - kit.inc(sg(t, 12.0, 12.4)))               # the addresses show with the caption that names them
    for o in names:
        o.scale = (max(1.5 * x, 1e-3),) * 3
        if o.type == "FONT": o.location = (0, -.13, .235)
        kit.vis(o, t >= CLAP["realtime"] and x > .01)
    url, dyn, gate = kit.cloud("url"), kit.cloud("dynamodb"), kit.cloud("gateway")
    url.rise(t, 2.9) if t < 5 else url.put()
    dyn.rise(t, 5.0) if t < 7 else dyn.put()
    if t > 5: kit.cloud("wheel").put()
    gate.rise(t, 6.35) if t < 8 else gate.put()
    up = kit.s.marks["limit_up"]; x = sg(t, up, up + .28)
    kit.vis(gate.patch, x > 0)
    if 0 < x < 1: s = kit.lerp(2.2, 1, kit.inc(x)); gate.patch.scale = (s, s, s); gate.patch.location = V((0, -.10 - .5 * (1 - kit.inc(x)), .30))


def callers(t):
    """A card waits with the copy that took it, one card a copy."""
    for c, inn, out in guests:
        inn.draw(t, inn.t1 + .1); out.draw(t, out.t1 - .2)
        if inn.t0 < t < out.t1:
            tr = inn if t < inn.t1 else out; s = kit.outb(kit.seg(t, inn.t0, inn.t0 + .3)) * (1 - kit.inc(kit.seg(t, out.t1 - .35, out.t1)))
            kit.face(c, tr.at(t) + V((0, 0, .02 * math.sin(t * 2.6))), (0, math.tau * kit.sm(kit.seg(t, inn.t0, inn.t1)) + math.tau * kit.sm(kit.seg(t, out.t0, out.t1)), 0), .80 * s)


def hero_move(t):
    """One move, 9 trips. Lookups are tags, the transaction is the card itself, a push is a board."""
    sg, sm, lerp, row = kit.seg, kit.sm, kit.lerp, kit.s; st = row.studs; fade = 41.0; w = row.marks["wheel_turns"]
    kit.studs(t)
    # the desk: the key stamps the seal, then the kernel plays the move
    if 23.0 < t < 25.95:
        desk.put(); i = kit.icon("check"); i.put((-.38, -.18, .99), (0, 0, 0)); kit.vis(i.stamp, False)
        c = st["CHECK"]; h = lerp(.55, .036, kit.inc(sg(t, c - .35, c))) if t < c else lerp(.036, .5, sm(sg(t, c + .35, c + .8)))
        key.put((-.38, -.18, .99 + h), (0, 0, 1.2 * (1 - sm(sg(t, 23.0, c - .1)))), kit.outb(sg(t, 23.0, 23.3)))
        p = st["PLAY"]; j = kit.bump(sg(t, 24.55, 24.95)) * .12 + kit.bump(sg(t, p - .35, p)) * .22; q = 1 - .12 * math.exp(-(t - p) * 9) * math.cos((t - p) * 20) if t > p else 1
        kit.seed().put((.42, -.16, .99 + j), (0, 0, math.tau * kit.smer(sg(t, 24.5, p))), (1 / q ** .5, 1 / q ** .5, q))
    # the card
    if row.hero[0] < t < 42:
        home = V(CHEST); sway = .10 * math.sin(t * 1.9); s = .8
        if t < arrive.t1: p = arrive.at(t); s *= kit.outb(sg(t, row.hero[0], row.hero[0] + .3)); sway = math.tau * sm(sg(t, arrive.t0, arrive.t1))
        elif t < txn.t0: p = V((-.01, .12, 1.52)).lerp(home, sm(sg(t, 25.4, 25.95)))
        elif t < txn.t1: p = txn.path.at(sm(sg(t, txn.t0, w)) * (1 - sm(sg(t, 29.4, txn.t1))))
        elif t < answer.t0: p = home
        else: p = answer.at(t); s *= 1 - kit.inc(sg(t, answer.t1 - .25, answer.t1)); sway = math.tau * sm(sg(t, answer.t0, answer.t1))
        kit.face(hero, p + V((0, 0, .02 * math.sin(t * 2.4))), (0, sway, 0), s)
        arrive.draw(t, 22.8); answer.draw(t, fade + .2); line(txn, t, sm(sg(t, txn.t0, w)), fade)
    kit.cloud("wheel").turn(kit.smer(sg(t, w, w + 1.4)))
    if t > 29.4: kit.cloud("dynamodb").glow.default_value = 6 + 12 * math.exp(-(t - 29.4) * 2.5) * (1 - math.exp(-(t - 29.4) * 30))
    # the lookups: a question goes out, the answer comes back and stays on the floor
    for i, (tr, (r, q)) in enumerate(zip(look, tags)):
        tr.draw(t, fade)
        if t <= tr.t0: continue
        back = t >= (tr.t0 + tr.t1) / 2; kit.vis(q[0], not back); kit.vis(q[1], back); p = tr.at(t)
        # All slips lie on one pile, so that only the last answer shows.
        end = V((-2.05, -.2, .10 + .03 * i)); x = sm(sg(t, tr.t1, tr.t1 + .45)); out = 1 - kit.inc(sg(t, 41.3, 41.8))
        p = p + V((.9, -.8, -.2)) * abs(1 - 2 * sg(t, tr.t0, tr.t1))                     # a slip passes beside the doll
        if t < tr.t1: kit.face(r, p + V((0, 0, .16)), (0, 0, 0), .70 * kit.outb(sg(t, tr.t0, tr.t0 + .2)))
        else:
            r.put(p.lerp(end, x) + V((0, -.7, .5)) * (4 * x * (1 - x)), s=lerp(.70, 1, x) * out, show=out > .01); r.e.rotation_quaternion = kit.Euler((lerp(.9, .5, x), 0, lerp(0, .06, x))).to_quaternion()
    # the pushes: through the gateway to a phone
    turn = 0
    for tr, b, to in posts:
        mid = (tr.t0 + tr.t1) / 2; cut = cutoff(tr.path); u = cut * sm(sg(t, tr.t0, mid)) if t < mid else lerp(cut, 1, sm(sg(t, mid, tr.t1 - .12)))
        line(tr, t, u, fade); turn += kit.outb(sg(t, mid - .12, mid + .38))
        if tr.t0 < t < tr.t1: kit.face(b, tr.path.at(u), (0, 0, 0), .8 * kit.outb(sg(t, tr.t0, tr.t0 + .25)) * (1 - kit.inc(sg(t, tr.t1 - .34, tr.t1 - .1))))
    kit.cloud("gateway").gate(turn)


def crossed(b, on):
    """The red cross on a push that the gateway dropped."""
    kit.vis(crosses[b.key], on)


def cutoff(path):
    """The part of the way at which a push is in the middle of the gateway."""
    return min(range(101), key=lambda i: (path.at(i / 100) - V(GATE)).length) / 100


def line(tr, t, u, fade):
    """The thread of a flight that has its own timing."""
    tail = kit.inc(kit.seg(t, fade, fade + .6)); on = t > tr.t0 and u > .002 and tail < .999; kit.vis(tr.e, on)
    if on: tr.e.data.bevel_factor_end = u; tr.e.data.bevel_factor_start = tail * u


def full_load(t):
    """The gateway passes a few pushes, locks, and drops what comes after. Later the limit goes up and everything passes."""
    sg, row = kit.seg, kit.s; jam, up = row.marks["jam"], row.marks["limit_up"]; g = kit.cloud("gateway"); turn, hit = 2.0, 0
    lock = kit.inc(sg(t, jam - .12, jam)) * (1 - kit.sm(sg(t, 45.50, 45.58)) * (1 - kit.inc(sg(t, 45.78, 45.88)))) * (1 - kit.sm(sg(t, up, up + .15)))
    for b, t0, x, path, what, data in pushes:
        ok = what not in ("drop", "B")
        if ok and x < 53.5: turn += kit.outb(sg(t, x - .06, x + (.10 if x > 50 else .16)))
        if not ok and x <= t < x + .5: hit += math.exp(-(t - x) * 9) * math.sin((t - x) * 45)
    turn += 5 * kit.sm(sg(t, 53.45, 57.6)) if t < 57.6 else 5
    g.gate(turn + .05 * hit, lock); g.put(rot=(0, .03 * hit, 0))
    for b, t0, x, path, what, data in pushes:
        if t < t0: continue
        crossed(b, t >= x and what in ("drop", "B"))
        if t < x: kit.face(b, path.at((t - t0) / (x - t0) * (.93 if what in ("drop", "B") else 1)), (0, 0, 0), .78 * kit.outb(sg(t, t0, t0 + .15)))
        elif what in ("far", "B2", "A2"):
            to = V(AFAR[data]) if what == "far" else kit.port("phoneB" if what == "B2" else "phoneA"); u = sg(t, x, x + .6)
            if u < 1: kit.face(b, V(GATE).lerp(to, u) + V((0, 0, .1 * 4 * u * (1 - u))), (0, 0, 0), .72 * (1 - kit.inc(sg(u, .75, 1))))
        else: fall(b, t - x, path.at(.93), what, data, t)
    on = kit.span(t, 46.9, up + .5, .5, .3)
    for i, o in enumerate(dots):
        s = on * kit.sm(sg(t, 46.9 + i * .06, 47.1 + i * .06)); o.scale = (max(s, 1e-3),) * 3; kit.vis(o, s > .01)
    kit.vis(slot, on > .5); kit.mats.dial(pulse).default_value = 2.2 + 1.2 * math.sin(t * 4)


def fall(b, y, a, what, data, t):
    """A push that the gateway refused: it bounces off the arm, turns over once, and lies on the floor with its face up."""
    mine = what == "B"; T = 1.0 if mine else .78                                # seconds in the air
    if mine: end, rz, gone, flip = V(LAND_B), .22, kit.inc(kit.seg(t, 52.3, 52.8)), math.tau
    else: end, rz, gone, flip = V((1.85 + data[0], -2.05 + data[1], .025 + .012 * data[3])), data[2] * .35, kit.inc(kit.seg(t, 49.4 + data[3], 50.1 + data[3])), math.tau * (1 if data[0] > -.5 else -1)
    if gone >= 1: return
    u = min(1, y / T); p = a.lerp(end, u); p.z = (1 - u * u) * a.z + u * u * end.z + .55 * 4 * u * (1 - u)
    if y > T: q = min(1, (y - T) / .22); p.z += .07 * 4 * q * (1 - q)
    b.put(p, (0, 0, 0), (kit.lerp(.78, 1.2, u) if mine else .78) * (1 - gone)); b.e.rotation_quaternion = kit.Euler((kit.lerp(.9, 0, u) + flip * kit.sm(u), .5 * math.sin(u * math.pi), rz * u)).to_quaternion()


def phones(t):
    """Both screens. The push puts the ace on the table; in the full load phone B does not get it and stays as it was."""
    A, B = kit.phone("A").put(), kit.phone("B").put(); row = kit.s; up = row.marks["limit_up"]; new = ["AH"]
    hold = [c for c in kit.props.HAND["A"] if c != "AH"]; glow = lambda *T: sum(math.exp(-(t - x) * 3.5) for x in T if 0 <= t - x < 3)
    a1, b1 = posts[0][0].t1 - .2, posts[1][0].t1 - .2; b2 = up + .76; a2 = b2 + .36; end = 57.9
    if t < row.hero[0]: A.show()
    elif t < a1: A.show(own=hold)
    elif t < end: A.show(own=hold, table=new, glow=glow(a1, answer.t1, a2))
    else: A.show(glow=glow(end))
    if t < b1: B.show()
    elif t < 42.3: B.show(table=new, glow=glow(b1))
    elif t < b2: B.show(glow=glow(42.3)); B.glow.default_value -= .5 * kit.sm(kit.seg(t, 46, 47.2))
    elif t < end: B.show(table=new, glow=glow(b2))
    else: B.show(glow=glow(end))
    on, off, p = said; x = kit.outb(kit.seg(t, on, on + .35)) * (1 - kit.inc(kit.seg(t, off - .4, off)))
    p.rotation_euler = (-1.1 * kit.inc(kit.seg(t, off - .4, off)), 0, 0); kit.grow(p, x)
