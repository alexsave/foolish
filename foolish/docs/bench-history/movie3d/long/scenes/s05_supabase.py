"""S05, M1: the game moves to Supabase. The town lands, then one move makes 11 trips before its answer and 10 after it.
Then 96 games share the gateway, and the one list that the start message needs is shown as shipped and with the patch."""
from mathutils import Vector as V

ID = "S05"
CHEST = V((0, -1.02, 1.30))             # where a card waits at the doll
FAR = V((4.14, .80, 1.12))              # beside the padlocks, in front of the drum
GATE = V((0, 0, .24))                  # under the beam of Kong, over the caption
BACK = V((-.38, .70, .02))              # phone B stands here for most of the scene, so that the note has its corner
LOCK = V((2.64, .62, 1.28))             # the far end of the trips of a move: beside the padlock of the game
BELL = V((-.60, -.10, .05))             # the card stops left of the tower, so that the bell and the board stay in sight
SQL = V((2.85, .75, 1.35))              # the same for the crowd, left of the numbers
WAIVE = [("G4", "phoneB", 73.0, 79.0, "the build card touches the corner of phone B in the stage-left frame; the layout is the kit's"),
         ("G4", "phoneB", 27.4, 32.0, "in the close shot of the open doll the small note passes over the dark foot of phone B, and it reads")]
HOLD = .30                              # the part of a trip that the card waits at the far end
LAND = ("kong", "gotrue", "postgrest", "postgres", "realtime")


# ---------------------------------------------------------------- things of this scene
def hourglass(kit):
    """.sand(x): 0 the sand is above, 1 it is below."""
    a = kit.actor("hourglass", (-1.75, -1.35, .34), rot=(-.62, 0, 0)); e = a.e; c = kit.mats; g = kit.glass("hour glass"); a.turn = kit.empty("turn", e); a.turn.location = (0, 0, .46); p = a.turn
    gold = c.mat("sand", (.95, .55, .12), 0, .6, emit=(1, .45, .06), es=.7)
    for s in (-1, 1): kit.lathe("cap", [(1e-4, 0), (.23, 0), (.245, .015), (.245, .04), (.23, .055), (1e-4, .055)], p, [c.RED], (0, 0, s * .40 - .0275), 40); kit.ring("cr", .245, .010, p, c.GOLD, (0, 0, s * .40), n=48)
    for i in range(3): q = i / 3 * kit.math.tau + .5; kit.lathe("post", [(.016, -.38), (.022, -.2), (.012, 0), (.022, .2), (.016, .38)], p, [c.GOLD], (.205 * kit.math.sin(q), -.205 * kit.math.cos(q), 0), 14)
    kit.lathe("gl", [(.165, -.37), (.165, -.24), (.10, -.09), (.022, 0), (.10, .09), (.165, .24), (.165, .37)], p, [g], n=40)
    cone = [(1e-4, 0), (.018, .0), (.092, .085), (.152, .23), (.152, .25), (1e-4, .25)]
    a.top = kit.empty("st", p); a.top.location = (0, 0, .005); kit.lathe("s1", cone, a.top, [gold], n=32)
    a.low = kit.empty("sl", p); a.low.location = (0, 0, -.365); kit.lathe("s2", [(1e-4, 0), (.152, 0), (.152, .10), (.06, .20), (1e-4, .235)], a.low, [gold], n=32)
    a.jet = kit.lathe("jet", [(1e-4, -.34), (.008, -.34), (.008, .02), (1e-4, .02)], p, [gold], n=8)
    def sand(x): u = max(.02, 1 - x) ** .5; a.top.scale = (u, u, u); v = max(.02, x) ** .5; a.low.scale = (v, v, v); kit.vis(a.jet, 0 < x < .98)
    a.sand = sand; return a


def tray(kit):
    """The one list of the worker, with a place for three messages."""
    from kit import town
    a = kit.actor("shared list", (2.35, -3.05, 0), rot=(0, 0, .30)); e = a.e; c = kit.mats
    for s in (-1, 1): kit.lathe("lg", [(.07, 0), (.07, .02), (.025, .05), (.02, .42), (.03, .46)], e, [c.GOLD], (s * .38, .05, 0), 20)
    b = kit.empty("bd", e); b.location = (0, 0, .42); b.rotation_euler = (-.42, 0, 0); a.bd = b
    kit.box("b1", 1.02, .05, .92, b, c.WOOD, (0, .03, 0), .015); kit.box("b2", 1.08, .035, .98, b, c.GOLD, (0, .05, -.03), .015); kit.box("b3", .94, .02, .84, b, town.DULL, (0, -.002, .04), .008)
    kit.text("shared list", .115, b, c.LABEL, (0, -.018, .79), depth=.005)
    for i in range(3): kit.box("sl", .80, .05, .022, b, c.GOLD, (0, -.028, .075 + i * .21), .006)
    a.slips = []
    for i, w in enumerate(("game 1: start", "game 2: cover", "game 3: attack")):
        o = kit.hidden(kit.empty("slip", b)); kit.box("sp", .72, .014, .17, o, c.CREAM, (0, 0, 0), .004); kit.box("sq", .03, .018, .17, o, c.RED if i == 0 else c.GREY, (-.345, -.002, 0), .004); kit.text(w, .098, o, c.RED if i == 0 else c.INK, (.015, -.010, .085), depth=.002); a.slips.append(o)
    return a


def lanes(kit):
    """Ropes between the turns of the queue."""
    from kit import town
    a = kit.actor("lanes"); e = a.e; X = (-2.2, -.75, .75, 2.2)
    for y in (-3.53, -4.08):
        for x in X: kit.lathe("po", [(.085, 0), (.085, .02), (.03, .05), (.022, .07), (.022, .40), (.034, .42), (1e-4, .46)], e, [kit.mats.GOLD], (x, y, 0), 20)
        for p, q in zip(X, X[1:]): town.wire("rp", town.hang((p, y, .38), (q, y, .38), .13, 20), .020, e, kit.mats.RED)
    town.fuse(e); return a


def keys(row):
    """The keys of story.py, with a closer view of the drum for the trips that work there."""
    drum = (1.95, -.60, .78); K = [tuple(k) for k in row.keys if not 16.5 < k[0] < 28 and not 31 < k[0] < 73]
    return sorted(K + [(18.6, 2, 36, 9.1, (.3, .2, .6), 30), (20.2, 5, 34, 6.7, drum, 30), (27.2, 11, 34, 6.5, drum, 30), (32.2, 9, 34, 6.7, drum, 30), (37.8, 5, 34, 6.6, drum, 30),
                       (39.6, -2, 36, 10.0, (.15, -.2, .6), 30), (45.0, -2, 36, 10.0, (.15, -.2, .6), 30), (46.6, 0, 38, 8.1, (.75, -.25, .7), 30), (52.4, 2, 38, 8.1, (.75, -.25, .7), 30), (55.5, 0, 50, 11.6, (0, -1.55, .3), 30), (64.4, 0, 50, 11.4, (0, -1.55, .3), 30), (67.0, 14, 27, 5.4, (3.28, -2.75, .50), 36), (72.4, 11, 27, 5.3, (3.28, -2.75, .50), 36)], key=lambda k: k[0])


# ---------------------------------------------------------------- build
def build(k):
    global kit, K, hero, red, amber, demo, sheets, copies, token, glass, room, lst, rope, queue, roam, acts, boards, arrive, into, out, lobby, passes, booth_way, drum_way
    kit = k; s = kit.s; from kit import town; K = keys(s)
    for n in ("padlock", "padlock2"): kit.town(n)
    hero = kit.hero(); P = kit.paths.Path
    def trip(h, i, n, up, side):
        # Each trip has its own strand, so that the strands can be counted.
        o = V((side * (i - n / 2) * .045, 0, up + (i % 2) * .030)); to = (LOCK if h.colour == "red" else FAR) if h.to == "postgres" else kit.port(h.to) + (BELL if h.to == "realtime" else V())
        return kit.trip(CHEST + o, to + o, [kit.port(v) + o + (GATE if v == "kong" else V()) for v in h.via], back=True, color=h.colour, t0=h.t0, t1=h.t1, hop=h)
    hops = [h for h in s.hops if h.colour == "red"]; red = [trip(h, i, len(hops), 0, 1) for i, h in enumerate(hops)]
    loop = [h for h in s.hops if h.colour == "amber"]; amber = [trip(h, i, len(loop), .14, 1) for i, h in enumerate(loop)]
    demo = {h.name: kit.trip(CHEST if h.frm == "doll" else kit.port(h.frm) + (V((.40, -.10, 0)) if h.frm == "realtime" else V()), kit.port(h.to) + (BACK if h.to == "phoneB" else V()), t0=h.t0, t1=h.t1, hop=h) for h in s.demo}
    boards = [kit.board("A", own=("9S", "JC", "7D", "QS", "TH"), other=6), kit.board("B", own=("6C", "TS", "8H", "KD", "JS", "QH"), other=5)]
    sheets = [town.sheet(f"sheet {n}", n) for n in town.TABLES]; copies = [town.sheet(f"copy {i}", "", True) for i in range(4)]
    token = town.coin("bot loop", "bot loop", kit.mats.GREY); glass = hourglass(kit); room = town.study(); lst = tray(kit); rope = lanes(kit)
    arrive = P(kit.port("phoneA") + V((.1, .4, 1.0)), CHEST, [kit.port("kong") + GATE * 2]); into = kit.paths.arc(CHEST, V((0, -.16, 1.15)), 2.4); out = kit.paths.arc(V((0, -.16, 1.15)), CHEST, 2.0)
    acts = []
    for i, w in enumerate(("attack", "cover", "pass")): a = kit.actor("action " + w, (-2.35, -1.75, 1.60 - i * .48)); a.lsize, a.plate_at, a.tilt = .25, (0, 0, 0), .35; a.make_plate(-1, w); acts.append(a)
    pts = [(0, -2.75, 0), (0, -3.05, 0), (.25, -3.25, 0), (2.45, -3.25, 0), (2.70, -3.38, 0), (2.70, -3.67, 0), (2.45, -3.80, 0), (-2.45, -3.80, 0), (-2.70, -3.93, 0), (-2.70, -4.22, 0), (-2.45, -4.35, 0), (6, -4.35, 0)]
    queue = town.line("queue", 34, pts, gap=.46, h=.30, size=1.75)
    roam = [kit.hidden(kit.mesh.obj(f"roam {i}", kit.cards.small("6S"), kit.RIG)) for i in range(5)]
    for o in roam: o.rotation_mode = "QUATERNION"; o.visible_shadow = False
    t0 = s.rows["queue"][0]; passes = [t0 + 2.2 + i * 1.55 for i in range(7)]
    booth_way = P((0, -2.75, .36), kit.port("gotrue") + V((.30, -.15, .12)), [(0, -2.3, .5)]); drum_way = P(booth_way.at(1), SQL, [(1.2, -.5, 1.2)])
    e = kit.phone("B").e; lobby = kit.hidden(kit.empty("lobby", e)); kit.text("Lobby", .15, lobby, kit.mats.LABEL, (0, -.060, .80), depth=.003); kit.text("waiting for the start", .058, lobby, kit.mats.CREAM, (0, -.060, .66), depth=.002)


# ---------------------------------------------------------------- pose helpers
def q_cam(p):
    """The turn that shows a card at p to the camera."""
    az, el, d, tg, _ = kit.keyed(kit.t, K); from kit import cam
    return (tg + cam.ball(az, el, d) - p).to_track_quat("Z", "Y")


def q_flat(tilt=.3, z=0.0): return kit.Euler((tilt, 0, z)).to_quaternion()


def show(a, p, q, s=1.0):
    e = getattr(a, "e", a); kit.vis(e, s > 2e-3); e.location = p; e.rotation_quaternion = q; e.scale = (max(s, 1e-3),) * 3


def held(tr, t, hold=HOLD):
    """The time inside a trip, changed so that the card stops at the far end for a part `hold` of it."""
    if not tr.t0 < t < tr.t1: return t
    x = (t - tr.t0) / (tr.t1 - tr.t0); a = (1 - hold) / 2; y = .5 * x / a if x < a else .5 if x < 1 - a else .5 + .5 * (x - 1 + a) / a
    return tr.t0 + y * (tr.t1 - tr.t0)


def screen(who, **kw):
    """The cards on a phone. dress() has shown a full hand, so all cards go first."""
    p = kit.phone(who)
    for o in p.slots: kit.vis(o, False)
    p.show(**kw)


def mid(h): return (h.t0 + h.t1) / 2
def stay(h, t, i=.22, o=.22):
    """1 while the card of this trip is at the far end."""
    w = HOLD / 2 * (h.t1 - h.t0); return kit.span(t, mid(h) - w, mid(h) + w, min(i, w), min(o, w))


def landing(a, t, t0):
    """A building falls in and lands at t0."""
    u = kit.seg(t, t0 - .55, t0); d = t - t0
    if u <= 0: return False
    q = 1 - .13 * kit.math.exp(-d * 8) * kit.math.cos(d * 19) if d > 0 else 1.05; a.put(a.loc + V((0, 0, 4.6 * (1 - u * u))), s=(1 / q ** .5, 1 / q ** .5, q)); return True


# ---------------------------------------------------------------- pose
def pose(t):
    s = kit.s; m, R = s.marks, s.rows; T = {p.obj: p.t for p in s.plates}
    op = kit.sm(kit.seg(t, 27.4, 28.2)) * (1 - kit.sm(kit.seg(t, 31.0, 31.7)))
    taps = [h.t0 for h in red] + [h.t1 for h in red]; sq = 1 + sum(.035 * kit.math.exp(-(t - x) * 7) * kit.math.sin((t - x) * 18) for x in taps if 0 < t - x < 1.2)
    kit.stage(t, open=op, sq=sq, gain=1 - .35 * kit.span(t, *R["queue"], 1.5, 1.5)); kit.look(*kit.keyed(t, K)); kit.dress(0)
    if t >= R["card"][0] - 1: kit.dress(1); arriving = False
    else: arriving = True
    if arriving:
        for n in LAND: landing(kit.town(n), t, T[n])
        for n in ("padlock", "padlock2"):
            x = kit.seg(t, T[n] - .3, T[n]); kit.town(n).put(kit.town(n).loc + V((0, -1.3 * (1 - x) ** 2, .5 * (1 - x))), s=kit.sm(x * 2))
        mechanism(t, T)
    stand(t); three(t); ace(t, m); papers(t, m); phones(t, R); after(t, m, R); crowd(t, R); patch(t, R)


def stand(t):
    """The places of the phones. Both leave the picture while the queue stands there."""
    x = kit.smer(kit.seg(t, 2.2, 3.8)) * (t < 60) + kit.smer(kit.seg(t, 72.8, 74.6)) - kit.smer(kit.seg(t, 81.9, 82.9)); gone = kit.span(t, 53.2, 67.0, .7, .8); p = kit.phone("B")
    far = V((0, .55 - .33 * kit.smer(kit.seg(t, 15.2, 17)) - .22 * kit.smer(kit.seg(t, 32, 36)), 0))    # the cameras before trip 4 look at it from nearer
    p.put(p.loc + (BACK + far) * kit.cl(x), s=1 - gone); p = kit.phone("A"); p.put(s=1 - gone)


def mechanism(t, T):
    """What each service does while a card waits there."""
    booth, drum, lock, lock2, bell = (kit.town(n) for n in ("gotrue", "postgres", "padlock", "padlock2", "realtime")); m = kit.s.marks
    booth.gate(stay(red[0], t)); ring = kit.ring_down
    L = {h.hop.name: h for h in amber}
    shut = kit.outb(kit.seg(t, m["padlock_shut"] - .18, m["padlock_shut"])) if t < 30 else 1 - kit.sm(kit.seg(t, m["padlock_open"] - .05, m["padlock_open"] + .35))
    a, b = mid(L["bot loop: insert the game lock"]), mid(L["bot loop: delete the game lock"])
    if t > 45: shut = kit.seg(t, a - .08, a) - kit.seg(t, b, b + .15)
    lock.open(1 - kit.cl(shut)); a, b = mid(L["bot loop: insert the bot lock"]), mid(L["bot loop: delete the bot lock"]); lock2.open(1 - (kit.seg(t, a - .08, a) - kit.seg(t, b, b + .15)))
    beat = sum(kit.bump(kit.seg(t, x - .15, x + .40)) for x in (m["padlock_shut"], m["padlock_open"])); lock.e.scale = (kit.sm(kit.seg(t, T["padlock"] - .3, T["padlock"]) * 2) * (1 + .4 * beat) + 1e-3,) * 3
    read = [mid(red[2]), mid(L["bot loop: read the game lock"])]; lock.e.rotation_euler = (0, .14 * sum(ring(t - x, 22, 5) for x in read if x < t < x + 1.5) + .10 * ring(t - m["padlock_shut"], 26, 6), 0)
    lock2.e.rotation_euler = (0, .14 * ring(t - mid(L["bot loop: read the bot lock"]), 22, 5), 0)
    for i in range(4):
        x = kit.span(t, mid(red[3]) - .45 + i * .10, mid(red[3]) + .30 + i * .10, .22, .22)
        if i < 3: x += stay(red[4 + i], t) + stay(L["bot loop: " + ("save games", "save game_decks", "save player_hands")[i]], t, .1, .1)
        drum.drawer(i, x + stay(L["bot loop: load"], t, .1, .1))
    drum.glow(max(stay(h, t) for h in red[1:8] + amber))
    bell.ring(.55 * sum(ring(t - mid(h), 9, 1.7) for h in red[8:] if t > mid(h))); bell.pull(sum(kit.bump(kit.seg(t, mid(h) - .18, mid(h) + .30)) for h in red[8:]))


def three(t):
    """One function for each action: three names come out of the doll; the move uses the first."""
    for i, a in enumerate(acts):
        x = kit.outb(kit.seg(t, 12.9 + i * .35, 13.4 + i * .35)) * (1 - kit.sm(kit.seg(t, 15.3 + (i == 0) * .5, 15.7 + (i == 0) * .5)))
        a.put(V((0, -.2, 1.6)).lerp(a.loc, min(1, x)) + V((0, 0, .02 * kit.math.sin(t * 2 + i))), s=max(0, x) * (1 + .12 * (i == 0) * kit.sm(kit.seg(t, 14.6, 15.1))))


def carried(t):
    """The trip of the hero card at time t, and the place of the card; or None between trips."""
    for tr in red:
        if tr.t0 <= t < tr.t1: return tr, tr.at(held(tr, t))
    return None, CHEST


def ace(t, m):
    for tr in red: tr.draw(held(tr, t), m["threads_fade"])
    ans = demo["the answer"]; t0 = 14.9
    if not t0 < t < ans.t1 + .4: return
    ans.draw(t, 45.6); kit.studs(t); tr, p = carried(t); s = .8; spin = .10 * kit.math.sin(t * 2)
    if t < 16.15: x = kit.smer(kit.seg(t, t0, 16.15)); p, s = arrive.at(x), .8 * kit.outb(kit.seg(t, t0, t0 + .3))
    q = q_cam(p)
    if tr:
        q = q @ kit.Euler((0, kit.math.tau * tr.u(held(tr, t)), 0)).to_quaternion()         # one turn out, one turn back: the face shows at both ends
    elif 27.4 <= t < 31.4:
        a, b = kit.smer(kit.seg(t, 27.6, 28.6)), kit.smer(kit.seg(t, 30.75, 31.35)); p = into(a) if b <= 0 else out(b); q = q_cam(p).slerp(q_flat(.45), a * (1 - b)); s = kit.lerp(.8, .62, a * (1 - b))
        p = p + V((0, 0, .04 * kit.ring_down(t - 28.6, 14, 5)))
    elif t >= ans.t0: p = ans.at(t); q = q_cam(p); s = .8 * (1 - kit.inc(kit.seg(t, ans.t1 - .15, ans.t1 + .3)))
    show(hero, p, q @ kit.Euler((0, 0, spin)).to_quaternion(), s)


def papers(t, m):
    """The four tables come back with trip 4, get a JSON copy, and go out again: one sheet with each save, one copy with each broadcast."""
    if not 24.6 < t < 45: return
    drum = kit.town("postgres"); load = red[3]; c = m["copy_json"]; tr, p = carried(t)
    room.put(show=27.4 < t < 31.75); u = kit.seg(t, 28.8, 29.4) if t < 29.5 else kit.seg(t, 29.7, 30.3); room.page.rotation_euler = (0, -2.95 * kit.sm(u) - .08, 0)
    for i, sh in enumerate(sheets):
        back = V((-.20 + i * .075, .06 + i * .03, -.20 - i * .035)); pile = V((-.555, .34 - i * .13, .995 + i * .012)); s0 = .72
        born = mid(load) - .25 + i * .10
        if t < born: continue
        if t < 27.4:
            x = kit.outc(kit.seg(t, born, born + .4)); a = drum.drawer_at(i); f = 1 - kit.sm(kit.seg(t, 26.7, 27.35)); pp = a.lerp(p + back.lerp(V((-.36 + i * .25, .04, .46)), f), x); show(sh, pp, q_flat(.2).slerp(q_cam(pp), x), s0 * kit.lerp(.3, 1 + .55 * f, x)); continue      # a fan over the card
        if t < 31.75 and not (tr and tr is red[4] and i == 0):
            x = kit.smer(kit.seg(t, 27.4 + i * .07, 28.3 + i * .07)); pp = (CHEST + back).lerp(pile, x) + V((0, -.1, .75)) * 4 * x * (1 - x) * .55; show(sh, pp, q_cam(pp).slerp(q_flat(.10, .06 * (i - 1.5)), x), s0 * kit.lerp(1, .95, x)); 
            if i < 4 and t > c - .02:
                y = kit.smer(kit.seg(t, c + i * .07, c + .36 + i * .07)); cp = pile.lerp(V((.555, .34 - i * .13, .995 + i * .012)), y) + V((0, 0, .9 * y * (1 - y))); show(copies[i], cp, q_flat(.10, -.06 * (i - 1.5)), s0 * .95 * min(1, y * 6))
            continue
        if i < 3 and tr is red[4 + i]:                      # out with the card, into its drawer
            w = HOLD / 2 * (tr.t1 - tr.t0); x = kit.sm(kit.seg(t, mid(tr) - w * .7, mid(tr) + w * .4)); g = kit.sm(kit.seg(t, tr.t0, tr.t0 + .25)); pp = (p + V((-.18, .08, -.20))).lerp(drum.drawer_at(i) - V((0, 0, .12 * x)), x)
            if x < 1: show(sh, pp, q_cam(pp).slerp(q_flat(.15), x), s0 * g * kit.lerp(1, .62, x))
    for i, tr9 in enumerate(red[8:]):
        if tr is tr9 and t < mid(tr9) + .25:
            g = kit.sm(kit.seg(t, tr9.t0, tr9.t0 + .25)) * (1 - kit.sm(kit.seg(t, mid(tr9), mid(tr9) + .25))); pp = p + V((-.20, .08, -.20)); show(copies[i], pp, q_cam(pp), .72 * g)


def phones(t, R):
    """A has played the ace and waits for the answer. Each phone changes when its board comes."""
    A, B = demo["board for seat A"], demo["board for seat B"]; ans = demo["the answer"]; far = 66.0
    for b, tr in zip(boards, (A, B)):
        tr.draw(t, 45.2)
        if tr.t0 - .05 < t < tr.t1 + .3: kit.face(b, tr.at(t), s=.75 * kit.outb(kit.seg(t, tr.t0 - .05, tr.t0 + .25)) * (1 - kit.inc(kit.seg(t, tr.t1 - .2, tr.t1 + .25))))
    if 14.9 < t < far:
        n = t >= A.t1; screen("A", own=["9S", "JC", "7D", "QS", "TH"], table=["AH"] if n else [], glow=.5 * kit.math.exp(-(t - A.t1) * 2.5) * n + .7 * kit.math.exp(-abs(t - ans.t1) * 3.5) * (t >= ans.t1))
    if B.t1 < t < far: screen("B", other=5, table=["AH"], glow=.5 * kit.math.exp(-(t - B.t1) * 2.5))


def after(t, m, R):
    """The bot loop: the token makes ten trips, with a sleep after the second."""
    a, b = R["bot_loop"]
    for tr in amber: tr.draw(held(tr, t, .16), 52.1)
    if a < t < 52.5:
        tr = next((x for x in amber if x.t0 <= t < x.t1), None); p = tr.at(held(tr, t, .16)) if tr else CHEST + V((0, 0, .14)); s = 1.05 * kit.outb(kit.seg(t, a, a + .25)) * (1 - kit.sm(kit.seg(t, 51.9, 52.4)))
        sleep = kit.span(t, m["hourglass"], m["hourglass_end"], .3, .3); p = p + V((-.62, -.15, -.05)) * sleep * (tr is None); show(token, p, q_cam(p) @ kit.Euler((0, 0, .35 * sleep * kit.math.sin(t * 2.2))).to_quaternion(), s)
    h0, h1 = m["hourglass"] - .25, m["hourglass_end"]
    if h0 < t < h1 + .5:
        glass.put(s=1.35 * kit.outb(kit.seg(t, h0, h0 + .3)) * (1 - kit.sm(kit.seg(t, h1 + .1, h1 + .45)))); f = kit.smer(kit.seg(t, h0 + .05, h0 + .45)); glass.turn.rotation_euler = (0, kit.math.pi * (f - 1), 0)
        glass.sand(kit.seg(t, h0 + .45, h1))


def crowd(t, R):
    """96 games: the calls stand in line at the gateway. The one in front goes to the booth, waits there, then the drum needs one flash for it."""
    a, b = R["queue"]
    if not a - .3 < t < b + 1.6: return
    gone = 1 - kit.sm(kit.seg(t, b, b + 1.2)); x = kit.outb(kit.seg(t, a, a + .7)) * gone; rope.put(s=(1, 1, max(.002, x)), show=x > .01)
    shift = sum(kit.smer(kit.seg(t, p, p + .6)) for p in passes); queue.put(); flash = 0.0
    for i, o in enumerate(queue.cards):
        if i < len(passes) and t >= passes[i]: continue
        t1 = a + .1 + i * .13; u = kit.outc(kit.seg(t, t1, t1 + 1.3))
        if u <= 0: continue
        p, _ = queue.at((i - shift) * queue.gap); j, f = queue.off[i]; s = queue.size * gone
        p = p + V((j * .05, 0, queue.h + .015 * kit.math.sin(t * 2.2 + f) + 1.5 * (1 - u))) + V((-7.5, -.2, 0)) * (1 - u) ** 1.4
        o.location = p; o.rotation_euler = (kit.math.pi / 2 - .62, .05 * kit.math.sin(t * 1.3 + f), j * .22 + 1.5 * (1 - u)); o.scale = (max(s, 2e-3),) * 3; kit.vis(o, s > .01)
    for i, t0 in enumerate(passes):
        d = t - t0
        if not 0 <= d < 3.4: continue
        o = roam[i % len(roam)]; o.data = queue.cards[i].data; p = booth_way.at(kit.smer(kit.seg(d, 0, .8))); s = queue.size * gone
        if d > 2.2: p = drum_way.at(kit.smer(kit.seg(d, 2.2, 2.9)))          # it stood at the booth for 1.4 s
        s *= 1 - kit.inc(kit.seg(d, 3.05, 3.25)); kit.face(o, p, (0, 0, .06 * kit.math.sin(t * 3 + i)), s); flash = max(flash, kit.span(d, 2.88, 3.12, .04, .08))
        kit.town("gotrue").gate(max(0, kit.span(d, 2.05, 2.45, .15, .2)))
    kit.town("postgres").glow(1.6 * flash)


def patch(t, R):
    """The start message goes into the list of the worker. As shipped, the bot loop of another game clears the list first. The patch takes the message out at once."""
    a, b = R["patch"]; x = kit.outb(kit.seg(t, a + .2, a + .8)) * (1 - kit.sm(kit.seg(t, b - .6, b)))
    if not a - .4 < t < b + .6: return
    again = 69.7; got = 71.3; on = t >= got
    wait = a + .1 < t and not on
    if wait: screen("B", own=[], other=0); kit.vis(lobby, True)
    elif on: screen("B", glow=.5 * kit.math.exp(-(t - got) * 2.0))
    if x <= .01: return
    lst.put(s=x)
    for i, o in enumerate(lst.slips):
        home = V((0, -.035, .10 + i * .21)); t0 = (66.2 if i == 0 else 65.9 + i * .0) if t < again else again
        if t < again:
            k = kit.outc(kit.seg(t, t0 - .1 * i, t0 - .1 * i + .5)); f = kit.seg(t, 67.75 + .06 * i, 68.5 + .06 * i)                       # the sweep throws all of them down
            o.location = home + V((0, -.8 * (1 - k) - .5 * f, .5 * (1 - k) - 1.1 * f * f)); o.rotation_euler = (1.6 * f, .5 * f * (i - 1), 0); kit.grow(o, min(1, k * 3) * (1 - kit.seg(t, 68.7, 68.95)) * (k > 0))
        else:
            k = kit.outc(kit.seg(t, again + .1 * i, again + .5 + .1 * i)); f = kit.smer(kit.seg(t, 70.45, got)) if i == 0 else 0; w = V((1.62, .10, .28)); o.location = (home + V((0, -.8 * (1 - k), .5 * (1 - k)))).lerp(w, f) + V((0, -.7, .5)) * 4 * f * (1 - f) * .5
            sweep = kit.seg(t, 71.9 + .06 * i, 72.5 + .06 * i) if i else 0; o.location += V((0, -.5 * sweep, -1.1 * sweep ** 2)); kit.grow(o, min(1, k * 3) * (1 - kit.inc(kit.seg(t, got - .12, got + .1)) * (i == 0)) * (1 - kit.seg(sweep, .8, 1)) * (k > 0))
    for t0 in (67.1, 71.3):                                # the token of another game sweeps over the list
        d = t - t0
        if 0 < d < 1.9:
            y = kit.smer(kit.seg(d, .45, 1.0)); p = V((.55, -2.5, 1.6)).lerp(V((1.95, -3.5, 1.35)), kit.smer(kit.seg(d, 0, .5))).lerp(V((2.95, -3.3, .66)), y); p = p.lerp(V((1.2, -2.4, 1.9)), kit.smer(kit.seg(d, 1.15, 1.8)))
            show(token, p, q_cam(p) @ kit.Euler((0, 0, -2.2 * y)).to_quaternion(), .72 * kit.outb(kit.seg(d, 0, .3)) * (1 - kit.sm(kit.seg(d, 1.5, 1.85))))
