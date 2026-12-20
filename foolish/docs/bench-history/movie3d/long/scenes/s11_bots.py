"""S11, M7: the last Supabase build.
Six toy city bots walk in from the left in a line and sit in a half circle in front of the doll. The town and the path of a move stay the same:
two trips that the answer waits for, and one push. The bots pop away after the build card, so that the border to S12 is the kit's handover."""
import math

from mathutils import Vector as V

ID = "S11"
CHEST = (0, -1.05, 1.35)
N = 6
WALK_Y, SPEED, START, GAP, X0 = -1.75, 2.3, 1.6, .7, -7.6
R = 1.3
C = V((-1.5, -.3, 0))      # the middle of the half circle: left of Kong, so that the gateway does not hide the bots
BS = 1.8                    # size of a bot
COLOURS = ["RED", "GOLD", "BLUE", "GREEN", "ORANGE", "CREAM"]
GO = 14.7                  # the first bot pops away here, the next ones .18 s later each


def seat(i):
    a = math.radians(-10 - 32 * i); return C + V((R * math.cos(a), R * math.sin(a), 0))

WAIVE = [("G4", "phoneB", 13.0, 17.0, "the build card touches the corner of phone B in the stage-left frame; the layout is the kit's")]


def build(k):
    global kit, hero, card_trips, answer, push, orb, group, bot, paths
    kit = k; M = kit.mats; row = kit.s
    hero = kit.hero()
    hops = list(row.hops) + list(getattr(row, "demo", ()))
    card_trips = kit.trips([h for h in hops if h.colour in ("red", "plain")])
    answer = next(x for x in card_trips if x.hop.colour == "plain")
    a = next(h for h in hops if h.colour == "amber")
    push = kit.trip(a.frm, a.to, a.via or (), back=True, color="amber", t0=a.t0, t1=a.t1, hop=a)
    orb = kit.hidden(kit.ball("push", .075, kit.RIG, M.GLOW))
    for n in ("realtime", "bells", "postgres", "dial"): kit.town(n)
    group = kit.actor("bots", (0, 0, 0)); group.label = "city bots"; group.lsize = .2; group.plate_at = (-1.5, -1.2, 1.55); group.tilt = 0.0      # above the heads: on the floor the seated bots and their walk covered it
    bot = []; paths = []
    for i in range(N):
        col = getattr(M, COLOURS[i]); root = kit.empty(f"bot{i}", group.e); b = dict(root=root)
        for s, n in ((-1, "legL"), (1, "legR")):
            p = kit.empty(n, root); p.location = (s * .07, 0, .17); kit.box("lg", .08, .08, .17, p, M.STEEL, (0, 0, -.085), .015); kit.box("ft", .09, .13, .04, p, M.INK, (0, -.02, -.17), .012); b[n] = p
        kit.box("bd", .30, .20, .26, root, col, (0, 0, .30), .04); kit.box("pn", .14, .01, .10, root, M.CREAM, (0, -.103, .30), .01); kit.ball("bt", .028, root, M.GLOW, (0, -.108, .32))
        for s, n in ((-1, "armL"), (1, "armR")):
            p = kit.empty(n, root); p.location = (s * .19, 0, .40); kit.box("ar", .06, .06, .20, p, col, (0, 0, -.09), .018); kit.ball("hd", .04, p, M.CREAM, (0, 0, -.20)); b[n] = p
        kit.box("hd", .25, .21, .18, root, M.STEEL, (0, 0, .54), .04)
        for s in (-1, 1): kit.ball("ey", .036, root, M.GLOW, (s * .06, -.105, .56))
        kit.box("an", .018, .018, .10, root, M.STEEL, (0, 0, .68), .006); kit.ball("ab", .032, root, M.RED, (0, 0, .745))
        bot.append(b)
        x0 = X0 - GAP * i; sx = seat(i); pts = [V((x0, WALK_Y, 0)), V((sx.x, WALK_Y, 0)), sx]
        L1 = (pts[1] - pts[0]).length; L2 = (pts[2] - pts[1]).length
        end = math.atan2(-sx.x, sx.y); end += math.tau * round((math.pi - end) / math.tau)
        paths.append((pts, L1, L2, end))


def heading(i, d):
    """The turn about z of bot i, for a walk of distance d: along +x, then to its seat, then to the doll."""
    pts, L1, L2, end = paths[i]; a1 = math.pi / 2
    d2 = pts[2] - pts[1]; a2 = math.atan2(d2.x, -d2.y)
    return kit.lerp(a1, a2, kit.sm((d - L1 + .35) / .7)) if d < L1 + L2 else kit.lerp(a2, end, kit.sm((d - L1 - L2) / .45))


def where(i, d):
    pts, L1, L2, end = paths[i]
    if d <= L1: return pts[0].lerp(pts[1], d / L1)
    return pts[1].lerp(pts[2], min(1.0, (d - L1) / L2))


def bots_at(t):
    sg, sm = kit.seg, kit.sm
    x = 1 - sm(sg(t, GO + .18 * (N - 1), GO + .18 * (N - 1) + .55))       # the group and its plate leave with the last bot
    group.put(s=max(x, 1e-3), show=x > 1e-3)
    for i, b in enumerate(bot):
        pts, L1, L2, end = paths[i]; t0 = START + .0 * i; d = max(0.0, (t - t0) * SPEED); total = L1 + L2
        gone = kit.inc(sg(t, GO + .18 * i, GO + .18 * i + .55)); on = t > t0 and gone < .999
        r = b["root"]; kit.vis(r, on)
        if not on: continue
        p = where(i, min(d, total)); walking = d < total; sit = sm(sg(d, total, total + .8 * SPEED * .5)) if not walking else 0.0
        ph = d / .42; sw = .65 * math.sin(ph * math.pi) * (1 - sit) if walking else 0.0
        bob = .025 * abs(math.sin(ph * math.pi)) * (1 - sit) if walking else 0.0
        hop = .35 * kit.bump(sg(t, GO + .18 * i, GO + .18 * i + .45)) if t > GO else 0.0
        r.location = (p.x, p.y, (bob - .13 * sit + hop) * BS); r.rotation_euler = (0, 0, heading(i, d))
        s = (1 - gone) * BS; r.scale = (s, s, s * (1 - .2 * gone))
        b["legL"].rotation_euler = (sw * (1 - sit) - 1.5 * sit, 0, 0); b["legR"].rotation_euler = (-sw * (1 - sit) - 1.5 * sit, 0, 0)
        wave = math.sin((t - i * .4) * 5.5) * .35; cheer = kit.bump(sg(t, 11.9, 12.7))
        mine = kit.span(t, 6.6 + .3 * i, 7.0 + .3 * i + 1.2, .25, .25) if i % 2 == 0 else 0.0
        up = max(cheer, mine) * sit
        b["armL"].rotation_euler = (-sw * (1 - sit) * .8, up * (2.4 + wave), 0)
        b["armR"].rotation_euler = (sw * (1 - sit) * .8, -up * (2.4 - wave), 0)


def pose(t):
    sg, sm, row = kit.seg, kit.sm, kit.s; H = {h.n: h for h in row.hops if h.colour == "red"}
    kit.stage(t)
    kit.dress(7)
    bots_at(t)
    if row.hero[0] <= t < row.hero[1] + .6:
        s = .8 * kit.outb(sg(t, row.hero[0], row.hero[0] + .3)) * (1 - kit.inc(sg(t, row.hero[1] - .3, row.hero[1] + .1)))
        kit.fly(hero, card_trips, t, s=s, fade=12.9, home=CHEST)
        kit.studs(t)
    push.draw(t, 12.9); kit.vis(orb, push.on(t))
    if push.on(t): orb.location = push.at(t)
    pg = kit.town("postgres"); dial = kit.town("dial"); mid = lambda h: (h.t0 + h.t1) / 2
    pg.glow(min(1.0, sum(kit.bump(sg(t, h.t0 + .08, h.t1 - .08)) for h in H.values())))
    c = H[2]; dial.show(47 + sm(sg(t, mid(c) - .2, mid(c) + .25))); dial.lamps(ok=kit.bump(sg(t, mid(c), mid(c) + .8)))
    br = kit.town("bells"); m = mid(push)
    if t > m: br.pull(kit.bump(sg(t, m - .35, m + .25))); [br.ring(i, math.exp(-(t - m) * 2.4) * math.sin((t - m) * 21 + .35 * i) * .55) for i in range(3)]
    elif t > m - .35: br.pull(kit.bump(sg(t, m - .35, m + .25)))
    phones(t, m)


def phones(t, m):
    row = kit.s; A, B = kit.phone("A").put(), kit.phone("B").put(); new = ["AH"]
    ta = answer.t1 - .05
    glow = lambda x: math.exp(-(t - x) * 3.5) if t >= x else 0.0
    hold = [c for c in kit.props.HAND["A"] if c != "AH"]
    if t < row.hero[0]: A.show(); B.show()
    elif t < 14.6:
        A.show(own=hold, table=new if t >= ta else [], glow=glow(ta))
        B.show(table=new if t >= m else [], glow=glow(m))
    else: A.show(); B.show()
