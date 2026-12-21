"""S07, M3: a lock row makes the second move wait; a version number lets both moves run and refuses the late one.
The two ways play one after the other with the same two cards at the same drum, so that the eye can compare them."""
from mathutils import Vector as V

ID = "S07"
CHEST = V((0, -1.02, 1.30))
FAR = V((4.08, .80, 1.12))              # beside the dial, in front of the drum
HOLD = .30
OFF = V((.9, -2.6, 2.3))                # where the two cards come from and go to: the side of the doll, out of the picture
TRY = V((2.86, .62, 1.02))              # a card in front of the padlock game_locks
WAIT = V((2.28, .10, 1.12))             # the seven, when it must wait
WORK = V((4.32, .90, 1.06))             # the ace, when it works on the game
PA, PS = V((4.62, .30, 1.02)), V((2.36, .16, 1.06))         # demo B: where the two cards stand before they commit
CA, CS = V((4.50, .62, .98)), V((2.50, .62, .98))           # and beside the dial
WAIVE = [("G3", "check", 34.0, 37.8, "the seal lies on the floor inside the open doll"),
         ("G4", "phoneB", 47.5, 52.0, "the build card touches the corner of phone B in the stage-left frame; the layout is the kit's"),
         ("G4", "ace", 35.3, 35.5, "the card passes the edge of the caption for a tenth of a second on its way through the gateway")]
STOP = (.30, .48, .30)                  # the card stays at the drum until the dial has turned
TAG = .40                               # from the middle of a card to its number


# ---------------------------------------------------------------- things of this scene
def number(kit, key, n):
    """The version that a card expects."""
    a = kit.actor(key); e = a.e; e.rotation_mode = "QUATERNION"; c = kit.mats; from kit import town
    kit.box("n1", .33, .36, .022, e, c.INK, (0, 0, -.012), .010); kit.box("n2", .36, .39, .018, e, c.GOLD, (0, 0, -.020), .010); kit.box("n3", .285, .225, .010, e, c.CREAM, (0, -.045, .008), .004)
    kit.text("expected", .066, e, c.LABEL, (0, .120, .014), (0, 0, 0), depth=.002); kit.text(str(n), .235, e, c.INK, (0, -.045, .022), (0, 0, 0), depth=.004); town.fuse(e); return a


def loose(kit, key, n):
    """The number alone: a load brings it from the dial to a card."""
    a = kit.actor(key); a.e.rotation_mode = "QUATERNION"; kit.text(str(n), .235, a.e, kit.mats.GLOWG, (0, 0, 0), (0, 0, 0), depth=.006); return a


def sign(kit, key, same):
    """Equal in green, or not equal in red."""
    a = kit.actor(key); e = a.e; e.rotation_mode = "QUATERNION"; m = kit.mats.mat(key, (0, 0, 0), emit=(.04, 1, .22) if same else (1, .03, .015), es=3 if same else 2); from kit import town
    for y in (-.045, .045): kit.box("sb", .20, .042, .02, e, m, (0, y, 0), .006)
    if not same: kit.box("ss", .040, .27, .022, e, m, (0, 0, 0), .006).rotation_euler = (0, 0, -.5)
    town.fuse(e); return a


def waiting(kit):
    """The wait between two tries: one block for each 100 ms. The code sleeps 100 ms times the number of the try."""
    a = kit.actor("wait"); e = a.e; e.rotation_mode = "QUATERNION"; a.blocks, a.slots = [], []; lit = kit.mats.mat("wait block", (0, 0, 0), emit=(1, .46, .06), es=1.5)
    for i in range(3):
        x = (i - 1) * .17; s = kit.hidden(kit.box("ws", .15, .075, .016, e, kit.mats.INK, (x, 0, -.012), .006)); g = kit.hidden(kit.empty("wg", e)); g.location = (x - .065, 0, 0); kit.box("wb", .13, .055, .020, g, lit, (.065, 0, 0), .004); a.slots.append(s); a.blocks.append(g)
    return a


def gold_key(kit):
    """The public key of the project, as a key that stamps the seal."""
    a = kit.actor("public key"); e = a.e; c = kit.mats; from kit import town
    kit.ring("k1", .105, .028, e, c.GOLD, (0, 0, .56), (kit.math.pi / 2, 0, 0), 40); kit.ring("k2", .045, .016, e, c.GOLD, (0, 0, .42), n=24); kit.lathe("k3", [(1e-4, .06), (.024, .06), (.024, .44), (1e-4, .46)], e, [c.GOLD], n=20)
    for z, w in ((.10, .13), (.17, .09), (.24, .13)): kit.box("k4", w, .030, .045, e, c.GOLD, (w / 2, 0, z), .006)
    kit.lathe("k5", [(1e-4, 0), (.085, 0), (.092, .012), (.085, .05), (.03, .07), (1e-4, .07)], e, [c.GOLD], n=36); town.fuse(e); return a


def keys(row):
    """The keys of story.py. The drum stands more in front, the doll with its key and the dark booth get a nearer view, and the clock has a fixed target."""
    drum = (3.34, .88, .90); cron = (-3.45, 2.55, .95); K = [tuple(k) for k in row.keys if k[0] < 1.6 or k[0] > 47.3]
    return sorted(K + [(4.4, 14, 29, 4.5, drum, 36), (19.0, 10, 29, 4.25, drum, 36), (32.7, 6, 29, 4.2, drum, 36), (34.3, -5, 35, 5.7, (-1.30, .05, 1.15), 30), (34.95, -5, 35, 5.7, (-1.30, .05, 1.15), 30),
                   (35.85, 0, 36, 9.4, (.65, .2, .6), 30), (43.6, 2, 36, 9.3, (.75, .2, .6), 30), (45.2, -38, 31, 5.1, cron, 34), (46.9, -38, 31, 5.1, cron, 34)], key=lambda k: k[0])


# ---------------------------------------------------------------- build
def build(k):
    global kit, K, hero, seven, red, amber, answer, sheets, late, n41a, n41s, n42, f41a, f41s, f42, eq, ne, bars, tries, key, seal, room, token, boards, push, arrive
    kit = k; s = kit.s; from kit import town; K = keys(s); P = kit.paths.Path
    for n in ("padlock", "padlock2", "dial", "cron", "game_logs"): kit.town(n)
    hero = kit.hero(); seven = kit.obj("seven"); kit.own_plates("seven")
    tries = []
    for p in s.plates:
        if p.obj == "seven": r = kit.hidden(kit.empty(p.text, seven.e)); r.rotation_euler = (-kit.math.pi / 2, 0, 0); kit.plate(r, p.text, .15, (0, 0, -.62), name=p.text); tries.append((p.t, r))
    def trip(h, i, n, up):
        o = V(((i - n / 2) * .045, 0, up + (i % 2) * .030)); to = FAR - V((.55 * (h.colour == "amber"), 0, 0)) if h.to == "postgres" else kit.port(h.to) - V((1.1 * (h.colour == "amber" and h.to == "game_logs"), 0, 0))          # the bot loop stops left of the second number
        return kit.trip(CHEST + o, to + o, [kit.port(v) + o + (V((0, 0, .24)) if v == "kong" else V()) for v in h.via], back=True, color=h.colour, t0=h.t0, t1=h.t1, hop=h, width=.022 if h.name == "commit_game" else .011)
    hops = [h for h in s.hops if h.colour == "red"]; red = [trip(h, i, len(hops), 0) for i, h in enumerate(hops)]
    loop = [h for h in s.hops if h.colour == "amber"]; amber = [trip(h, i, len(loop), .16) for i, h in enumerate(loop)]
    answer = next(kit.trip(CHEST, kit.port("phoneA"), t0=h.t0, t1=h.t1, hop=h) for h in s.demo)
    sheets = [town.sheet(f"sheet {n}", n) for n in town.TABLES[:3]]; late = [town.sheet(f"late {n}", n) for n in town.TABLES[:3]]
    a, b, c = s.marks["versions"]; n41a, n41s, n42 = number(kit, "ace expects", a), number(kit, "seven expects", a), number(kit, "seven expects again", b); f41a, f41s, f42 = loose(kit, "load ace", a), loose(kit, "load seven", a), loose(kit, "load again", b)
    eq, ne = sign(kit, "equal", True), sign(kit, "different", False); bars = waiting(kit); key = gold_key(kit); seal = kit.icon("check"); room = town.study(); token = town.coin("bot loop", "bot loop", kit.mats.GREY)
    boards = [kit.board("A", own=("9S", "JC", "7D", "QS", "TH"), other=6), kit.board("B", own=("6C", "TS", "8H", "KD", "JS", "QH"), other=5)]
    push = [kit.paths.arc(kit.port("realtime"), kit.port(p)) for p in ("phoneA", "phoneB")]; arrive = P(kit.port("phoneA"), CHEST, [kit.port("kong")])


# ---------------------------------------------------------------- pose helpers
def q_cam(p):
    """The turn that shows a card at p to the camera."""
    az, el, d, tg, _ = kit.keyed(kit.t, K); from kit import cam
    return (tg + cam.ball(az, el, d) - p).to_track_quat("Z", "Y")


def show(a, p, q=None, s=1.0):
    e = getattr(a, "e", a); kit.vis(e, s > 2e-3); e.location = p; e.rotation_quaternion = q or q_cam(p); e.scale = (max(s, 1e-3),) * 3


def way(t, steps, hop=.16):
    """A place that goes through steps = [(from time, to time, place)], with a small arc, from OFF."""
    p = OFF
    for a, b, q in steps:
        if t < a: break
        x = kit.smer(kit.seg(t, a, b)); p = p.lerp(q, x) + V((0, 0, hop * 4 * x * (1 - x)))
    return p


def held(tr, t, hold=HOLD):
    if not tr.t0 < t < tr.t1: return t
    x = (t - tr.t0) / (tr.t1 - tr.t0); a = (1 - hold) / 2; y = .5 * x / a if x < a else .5 if x < 1 - a else .5 + .5 * (x - 1 + a) / a
    return tr.t0 + y * (tr.t1 - tr.t0)


def screen(who, **kw):
    """The cards on a phone. dress() has shown a full hand, so all cards go first."""
    p = kit.phone(who)
    for o in p.slots: kit.vis(o, False)
    p.show(**kw)


def mid(h): return (h.t0 + h.t1) / 2
def stay(h, t): w = HOLD / 2 * (h.t1 - h.t0); return kit.span(t, mid(h) - w, mid(h) + w, min(.2, w), min(.2, w))
def idle(t, f=0.0): return V((0, 0, .018 * kit.math.sin(t * 2.3 + f)))


# ---------------------------------------------------------------- pose
def pose(t):
    s = kit.s; m = s.marks
    op = kit.sm(kit.seg(t, 33.6, 34.3)) * (1 - kit.sm(kit.seg(t, 37.3, 37.8))); taps = [h.t0 for h in red] + [h.t1 for h in red]
    sq = 1 + sum(.035 * kit.math.exp(-(t - x) * 7) * kit.math.sin((t - x) * 18) for x in taps if 0 < t - x < 1.2)
    kit.stage(t, open=op, sq=sq); kit.look(*kit.keyed(t, K)); first = t < m["locks_leave"] + 1.2; kit.dress(2 if first else 3, skip=() if first or t > 44.7 else ("cron",))
    p = kit.phone("A"); p.put(p.loc + V((.55 * kit.span(t, 33.6, 45.2, 1.2, 1.2), 0, 0)))          # in the wide shot the screen of A is in the frame
    kit.town("gotrue").light(1 - kit.sm(kit.seg(t, m["booth_dark"] - .05, m["booth_dark"] + .25)))
    if t < m["locks_leave"]: lock_way(t, m)
    elif t < 34: number_way(t, m)
    for i, n in enumerate(("realtime", "postgrest")):              # these two do not take part at the drum, and they stand in the way
        x = kit.smer(kit.seg(t, 2.1 + i * .3, 3.3 + i * .3)) - kit.smer(kit.seg(t, 32.9 + i * .3, 34.1 + i * .3)); a = kit.town(n)
        if x > 0: a.put(a.loc + V((0, 0, -3.1 * x)), show=x < 1)
    locks_go(t, m); dial_at(t, m); move(t, m); after(t, m); clock(t)


def lock_way(t, m):
    """Demo A. The ace shuts the padlock, writes its three tables and opens it. The seven hits the shut padlock three times; each wait is longer."""
    a, b, c, d, done, op, go = (m[x] for x in ("padlock_shut", "bounce", "bounce2", "bounce3", "ace_done", "padlock_open", "seven_in")); lock, drum = kit.town("padlock"), kit.town("postgres"); ring = kit.ring_down
    if t < 4.2: return
    p = way(t, [(4.3, 5.7, WAIT + V((.35, .1, .15))), (a - .55, a, TRY), (a + .25, a + 1.0, WORK), (done - .45, op - .02, TRY + V((.05, 0, .05))), (op + .25, op + 1.2, OFF + V((0, 0, .6)))])
    if t < op + 1.2: show(hero, p + idle(t), q_cam(p) @ kit.Euler((0, 0, .06 * kit.math.sin(t * 2))).to_quaternion(), .78 * kit.seg(t, 4.2, 4.6) * (1 - kit.sm(kit.seg(t, op + .30, op + .58))))
    # The seven: a short run, the hit at the time of the mark, and a jump back.
    q = way(t, [(4.7, 6.1, WAIT)]); hits = (b, c, d); tilt = 0.0; away = V((-.10, -.14, .06))
    for h in hits:
        if h - .42 <= t < h: x = kit.seg(t, h - .42, h); q = WAIT.lerp(TRY + V((-.08, 0, -.05)), x * x) - V((.10, .10, 0)) * kit.bump(kit.seg(x, 0, .35))
        elif h <= t < h + 1.0: x = kit.outc(kit.seg(t, h, h + .55)); q = (TRY + V((-.08, 0, -.05))).lerp(WAIT + away * (1 - kit.sm(kit.seg(t, h + .5, h + 1))), x) + V((0, 0, .32 * kit.bump(x))); tilt = .55 * kit.math.exp(-(t - h) * 3) * kit.math.sin((t - h) * 13)
    if t >= go - .5: q = way(t, [(0, .1, WAIT), (go - .5, go, TRY), (go + .25, go + .9, WORK), (go + 1.6, go + 2.3, OFF + V((2.6, 0, .6)))])
    if 4.6 < t: show(seven, q + idle(t, 2), q_cam(q) @ kit.Euler((0, 0, tilt)).to_quaternion(), .78 * kit.seg(t, 4.6, 5.0) * (1 - kit.sm(kit.seg(t, go + 1.65, go + 1.98))))
    for i, (t0, r) in enumerate(tries):
        on = t0 <= t < (tries[i + 1][0] if i < 2 else go + .3)
        if on: kit.grow(r, kit.outb(kit.seg(t, t0, t0 + .3)))
    for i, (h, n) in enumerate(zip(hits, (c, d, go))):             # blocks of 100 ms run out while it waits
        if h + .55 < t < n - .35:
            show(bars, q + V((0, -.05, .50)) + idle(t, 2), None, 1.25 * kit.outb(kit.seg(t, h + .55, h + .8))); left = (1 - kit.seg(t, h + .8, n - .42)) * (i + 1)
            for j in range(3):
                x0 = (j - i / 2) * .17; bars.slots[j].location = (x0, 0, -.012); bars.blocks[j].location = (x0 - .065, 0, 0); f = kit.cl(left - (i - j)); kit.vis(bars.slots[j], j <= i); kit.vis(bars.blocks[j], j <= i and f > .01); bars.blocks[j].scale = (max(f, .01), 1, 1)
    shut = kit.outb(kit.seg(t, a - .15, a)) - kit.sm(kit.seg(t, op - .02, op + .35)) + kit.outb(kit.seg(t, go + .28, go + .45)) - kit.sm(kit.seg(t, go + 1.45, go + 1.8)); lock.open(1 - kit.cl(shut))
    beat = sum(kit.bump(kit.seg(t, x - .15, x + .40)) for x in (a, op, go + .36)); lock.e.scale = (1 + .28 * beat,) * 3
    lock.e.rotation_euler = (0, .22 * sum(ring(t - h, 24, 5) for h in (*hits, a, go) if h < t < h + 1.6), 0)
    writes = [(8.3 + i * 2.35, i, sheets) for i in range(3)] + [(go + .75 + i * .16, i, late) for i in range(3)]; glow = 0
    for t0, i, S in writes:
        w = 1.8 if S is sheets else 1.0                    # the saves of the ace are slow, to be seen
        if t0 < t < t0 + w: save(S[i], WORK, t, t0, i, w); glow = max(glow, kit.span(t, t0 + .3, t0 + .9, .2, .3))
    drum.glow(glow)


def save(sh, p, t, t0, i, w=1.0):
    """One sheet goes from a card into its drawer."""
    t = t0 + (t - t0) / w; drum = kit.town("postgres"); x = kit.smer(kit.seg(t, t0, t0 + .6)); a = p + V((-.1, -.12, -.15)); b = drum.drawer_at(i) - V((0, 0, .10)); q = a.lerp(b, x) + V((0, -.35, .25)) * 4 * x * (1 - x)
    drum.drawer(i, kit.span(t, t0 + .1, t0 + 1.0, .3, .3)); s = (1.05 if w > 1 else .72) * kit.sm(kit.seg(t, t0, t0 + .15)) * (1 - .4 * x) * (1 - kit.seg(t, t0 + .58, t0 + .68)); show(sh, q, q_cam(q).slerp(kit.Euler((.15, 0, 0)).to_quaternion(), x), s)


def locks_go(t, m):
    """The lock of the bots takes no part in demo A, so it leaves first. The lock of the game leaves at the mark."""
    if t < 19.4: x = kit.sm(kit.seg(t, 2.6, 3.4)); a = kit.town("padlock2"); a.put(a.loc, s=1 - x, show=x < 1)
    t0 = m["locks_leave"]
    if not t0 <= t < t0 + 1.2: return
    kit.town("padlock2").put(show=False)
    x = kit.seg(t, t0, t0 + .95); a = kit.town("padlock"); a.put(a.loc + V((-.9 * x, -1.0 * x - .15 * kit.sm(x * 5), .25 * kit.sm(x * 4) + 2.8 * x * x)), (0, -x * x, 0), show=x < 1)


def dial_at(t, m):
    """The dial comes out of the drum, and turns once for each commit that it accepts."""
    if t < m["locks_leave"] + 1.2: return
    t0 = m["dial_up"]; x = kit.outb(kit.seg(t, t0 - .15, t0 + .5)); d = kit.town("dial"); a, b, c = m["versions"]
    if t < t0 + .6: d.put(d.loc + V((0, .55 * (1 - x), 0)), show=x > 0)
    turn = lambda h, w=.22: kit.outb(kit.seg(t, h - w, h + w)); d.show(a + turn(m["dial_42"]) + turn(m["dial_43"]) + turn(m["dial_turn"]))
    no = kit.span(t, m["seven_refused"], m["seven_refused"] + 1.3, .05, .5) * (.7 + .3 * kit.math.cos((t - m["seven_refused"]) * 20))
    d.lamps(sum(kit.span(t, h - .55, h + .7, .12, .4) for h in (m["dial_42"], m["dial_43"], m["dial_turn"])), no)
    r = t - m["seven_refused"]
    if 0 < r < 1.5: d.e.location = d.loc + V((.035 * kit.ring_down(r, 34, 5), 0, 0))


def number_way(t, m):
    """Demo B. Each load brings the number 41. The ace commits first, so the dial shows 42, and the seven with its 41 is refused. It loads 42 and commits."""
    up, c42, no, again, c43 = (m[x] for x in ("dial_up", "dial_42", "seven_refused", "seven_reload", "dial_43")); drum, dial = kit.town("postgres"), kit.town("dial"); win = dial.loc + V((0, -1.0, .02))
    p = way(t, [(up + .2, up + 1.2, PA), (c42 - 1.5, c42 - .75, CA), (c42 + .75, c42 + 1.9, OFF + V((4.6, .4, .8)))]); q = way(t, [(up + .4, up + 1.4, PS), (no - .85, no - .02, CS), (no + .16, no + .75, PS + V((-.10, -.12, .02))), (no + .8, no + 1.4, PS), (c43 - 1.45, c43 - .7, CS), (c43 + .6, c43 + 1.7, OFF)])
    r = t - no; tilt = .5 * kit.math.exp(-r * 3) * kit.math.sin(r * 13) if 0 < r < 2 else 0
    if up + .1 < t < c42 + 2: show(hero, p + idle(t), None, .78 * kit.seg(t, up + .1, up + .4) * (1 - kit.seg(t, c42 + 1.7, c42 + 1.95)))
    if up + .3 < t < c43 + 1.8: show(seven, q + idle(t, 2), q_cam(q) @ kit.Euler((0, 0, tilt)).to_quaternion(), .78 * kit.seg(t, up + .3, up + .6) * (1 - kit.sm(kit.seg(t, c43 + .75, c43 + 1.15))))
    pa, ps = p + V((-TAG, -.06, -.10)) + idle(t), q + V((TAG, -.06, -.10)) + idle(t, 2)
    L0, L1 = up + 1.5, up + 1.8                           # the two loads
    for f, tag, t0, at, end in ((f41a, n41a, L0, pa, c42 + 1.95), (f41s, n41s, L1, ps, no + .95), (f42, n42, again, ps, c43 + 1.1)):
        x = kit.smer(kit.seg(t, t0, t0 + .75)); fly = win.lerp(at + V((0, -.03, -.04)), x) + V((0, -.45, .30)) * 4 * x * (1 - x)
        if t0 <= t < t0 + .78: show(f, fly, None, kit.outb(kit.seg(t, t0, t0 + .2)))
        g = kit.outb(kit.seg(t, t0 + .68, t0 + .95))
        if t0 + .68 < t < end:
            fall = kit.seg(t, no + .30, no + .95) if tag is n41s else 0             # the old number falls off the card that was refused
            show(tag, at + V((.05 * fall, -.25 * fall, -1.1 * fall * fall)), q_cam(at) @ kit.Euler((0, 0, -1.4 * fall)).to_quaternion(), g * (1 - kit.seg(fall, .75, 1)) * (1 - kit.seg(t, end - .25, end) if not fall else 1))
    for sg, t0, t1, at in ((eq, c42 - .62, c42 + .55, pa), (ne, no - .02, no + 1.15, ps if t < no + .1 else CS + V((TAG, -.06, -.10))), (eq, c43 - .62, c43 + .5, ps)):
        if t0 < t < t1: show(sg, at + V((0, -.04, .40)), None, 1.15 * kit.outb(kit.seg(t, t0, t0 + .2)) * (1 - kit.sm(kit.seg(t, t1 - .2, t1))))
    glow = 0
    for h, S, c in ((c42, sheets, CA + V((-TAG, -.10, -.42))), (c43, late, CS + V((TAG, -.10, -.42)))):                     # one transaction: all tables at the same time
        for i in range(3):
            if h - .1 < t < h + .95: save(S[i], c, t, h - .1, i); glow = max(glow, kit.span(t, h + .1, h + .8, .2, .3))
    drum.glow(glow)


def move(t, m):
    """The move of M3: the key in the doll, a load, the rules, one commit, the log, the answer."""
    for tr in red: tr.draw(held(tr, t, STOP[red.index(tr)]), 43.9)
    answer.draw(t, 43.9); kit.studs(t); desk = V((.34, .30, 1.14)); on = V((0, -.12, 1.16)); cen = V((-.30, .34, .985)); stamp = m["booth_dark"]
    inside = 33.65 < t < 37.78; room.put(show=inside)
    if inside:
        seal.put(cen, s=.95); seal.stamp.location = (0, 0, 2); kit.vis(seal.stamp, False); x = kit.smer(kit.seg(t, stamp - .62, stamp - .32)) ; y = kit.inc(kit.seg(t, stamp - .16, stamp)) - .55 * kit.sm(kit.seg(t, stamp + .18, stamp + .6))
        g = kit.sm(kit.seg(t, 34.0, 34.25)) * (1 - kit.sm(kit.seg(t, 36.3, 36.7))); key.put(cen + V((0, 0, .62 - .58 * y)), (0, 0, 1.2 * (1 - x) - .5 * kit.sm(kit.seg(t, stamp + .02, stamp + .25))), s=g * 1.45); room.page.rotation_euler = (0, -2.95 * kit.sm(kit.seg(t, 36.95, 37.4)) - .08, 0)
    tr = next((x for x in red if x.t0 <= t < x.t1), None); p, s, lie = CHEST, .8, 0.0
    if not 33.5 < t < answer.t1 + .3: pass
    else:
        if t < red[0].t0:
            x = kit.smer(kit.seg(t, 33.5, 34.3)); p = arrive.at(x); y = kit.smer(kit.seg(t, 34.2, 34.55)) * (1 - kit.smer(kit.seg(t, 34.92, 35.2))); p = p.lerp(desk, y) + V((0, 0, .55 * kit.bump(y))); lie = y; s = kit.lerp(.8, .6, y) * kit.outb(kit.seg(t, 33.5, 33.7))
        elif not tr and t < red[1].t0: y = kit.smer(kit.seg(t, 36.8, 37.15)) * (1 - kit.smer(kit.seg(t, 37.45, 37.8))); p = CHEST.lerp(on, y) + V((0, 0, .6 * kit.bump(y))); lie = y; s = kit.lerp(.8, .62, y)
        elif tr: h = held(tr, t, STOP[red.index(tr)]); p = tr.at(h)
        elif t >= answer.t0: p = answer.at(t); s = .8 * (1 - kit.inc(kit.seg(t, answer.t1 - .15, answer.t1 + .25)))
        q = q_cam(p).slerp(kit.Euler((.45, 0, 0)).to_quaternion(), lie)
        if tr: q = q @ kit.Euler((0, kit.math.tau * tr.u(h), 0)).to_quaternion()
        show(hero, p, q @ kit.Euler((0, 0, .08 * kit.math.sin(t * 2))).to_quaternion(), s)
    if not 34 <= t < 44.6: return
    drum, logs = kit.town("postgres"), kit.town("game_logs"); L = {h.hop.name: h for h in amber}
    busy = [stay(h, t) for h in red[:2]] + [stay(h, t) for h in amber if h.hop.to == "postgres"]; drum.glow(max(busy))
    for i in range(4): drum.drawer(i, min(1, busy[0] + busy[1] + stay(L["bot loop: load"], t)))
    logs.sheet(kit.seg(t, mid(red[2]) - .25, mid(red[2]) + .25) if t < 43.2 else kit.seg(t, mid(L["bot loop: write game_logs"]) - .08, mid(L["bot loop: write game_logs"]) + .2))
    n = t >= answer.t1; screen("A", own=["9S", "JC", "7D", "QS", "TH"], table=["AH"] if n else [], glow=.6 * kit.math.exp(-(t - answer.t1) * 2.5) * n)


def after(t, m):
    """After the answer: two broadcasts side by side, then one; and the bot loop, which finds no bot."""
    for tr in amber: tr.draw(held(tr, t, .16), 43.95)
    if not 41.9 < t < 44.6: return
    bell = kit.town("realtime"); rings = [mid(h) for h in amber if h.hop.to == "realtime"]; bell.ring(.5 * sum(kit.ring_down(t - x, 9, 1.7) for x in rings if t > x)); bell.pull(sum(kit.bump(kit.seg(t, x - .15, x + .25)) for x in rings[1:]))
    for b, f in zip(boards, push):
        x = kit.smer(kit.seg(t, 42.3, 43.2))
        if 42.25 < t < 43.4: kit.face(b, f(x), s=.75 * kit.outb(kit.seg(t, 42.25, 42.5)) * (1 - kit.inc(kit.seg(t, 43.0, 43.35))))
    if t > 43.2: screen("B", other=5, table=["AH"], glow=.5 * kit.math.exp(-(t - 43.2) * 2.5))
    loop = [h for h in amber if h.hop.name.startswith("bot")]; tr = next((x for x in loop if x.t0 <= t < x.t1), None); p = tr.at(held(tr, t, .16)) if tr else CHEST + V((-.95, -.15, .05)); show(token, p, None, 1.3 * kit.outb(kit.seg(t, 42.1, 42.4)) * (1 - kit.sm(kit.seg(t, 43.95, 44.3))))


def clock(t):
    """pg_cron: the post lands, its hand makes one step, and the bot loop wakes and goes to the doll."""
    T = next(p.t for p in kit.s.plates if p.obj == "cron"); a = kit.town("cron"); u = kit.seg(t, T - .55, T); d = t - T; tick = 45.8
    if t < T - .55 or t > 47.6: return
    if t < T + 1: q = 1 - .13 * kit.math.exp(-d * 8) * kit.math.cos(d * 19) if d > 0 else 1.05; a.put(a.loc + V((0, 0, 4.6 * (1 - u * u))), s=(1 / q ** .5, 1 / q ** .5, q))
    a.hand.rotation_euler = (0, 0, kit.math.tau / 6 * (1 - kit.outb(kit.seg(t, tick, tick + .28))))             # 10 seconds of 60
    if t > 44.75:
        bed = V((-4.30, 2.75, .30)); x = kit.smer(kit.seg(t, tick + .35, tick + 1.5)); j = kit.bump(kit.seg(t, tick, tick + .35)); p = bed.lerp(V((-.5, -.2, 1.7)), x) + V((0, -.9 * kit.bump(x), .9 * kit.bump(x) + .22 * j)); w = kit.sm(kit.seg(t, tick - .02, tick + .2))
        show(token, p, q_cam(p) @ kit.Euler((0, 0, (1 - w) * (.75 + .03 * kit.math.sin(t * 2)))).to_quaternion(), 1.0 * kit.outb(kit.seg(t, 44.75, 45.05)) * (1 - kit.sm(kit.seg(x, .85, 1))))
