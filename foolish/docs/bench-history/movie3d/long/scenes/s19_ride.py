"""S19, one move through the server of today: one ride with one card, 80 s. The set is kit/room.py.
What each stop does is what the code does:
  socket  rt_local.c pump, sf_parse        9 bytes of head and 10 of path wrap the 15 bytes of the request
  CHECK   rt_local.c job_run_frame, pump   the token was proved at HELLO; a frame checks only that it is still in force
  game    journal.c, table.h TableResident the kept game is copied, 992 bytes, and the move works on the copy
  PLAY    table.c table_act                intent version against the round's first version, then awire_apply
  KEEP    journal.c cb_journal_batch_encode the 18 bytes of the record first, then checksum, length and format, and the magic byte last
  TELL    evwire.h, the delta cast         one cast for each seat: the same bytes but for the viewer and its board check
  send    server.c flush_dirty             at the end of the pass one send for each socket"""
import math

from mathutils import Matrix, Vector
from kit import room as rm

ID = "S19"
S = .75                                 # the scale of a byte block in this scene
CARD = (-.47, .10, .28)                 # places on the deck of the carriage
TABLE = (.43, .09, .03); TABLE_S = .48
BEDY = -.15                              # y of the row of blocks on the deck
AZ = [0.0]                              # the azimuth of the camera in this pose
GAP = .85                               # seconds between two sends in the picture
GATE = {"A": -.43, "B": 0.0, "C": .43}


def frame(a, r, z, out=False, extra=0.0):
    """The matrix of a frame at azimuth a: -y looks to the middle, or outward."""
    return Matrix.Translation(rm.polar(a, r, z)) @ Matrix.Rotation(rm.turn(a, out) + extra, 4, "Z")


def deck(t, i=0):
    """The frame of the deck of carriage i at time t."""
    return frame(angle(t, i), rm.LOOP, rm.BED, False, math.pi * outward(t))


def outward(t): return kit.smer(kit.seg(t, 37.4, 39.8)) - kit.smer(kit.seg(t, 59.0, 60.6))


# The ride: (time, azimuth). Two equal angles are a stop; at the mirror the carriage only slows down.
WAY = [[(0, -90), (12.6, -90), (14.6, -139), (18.8, -163), (21.4, -210), (30.2, -210), (31.8, -270), (37.0, -270), (39.9, -330), (48.5, -330), (50.1, -390), (58.7, -390), (60.5, -450), (67.6, -450), (76.2, -810), (80, -810)],
       [(0, -90), (32.2, -90), (41.0, -130), (49.6, -158), (56.0, -305), (61.0, -412), (67.6, -412), (76.0, -810), (80, -810)],
       [(0, -90), (41.5, -90), (50.0, -125), (57.0, -270), (61.4, -374), (67.6, -374), (75.8, -810), (80, -810)]]
def angle(t, i=0): return float(kit_path([k[0] for k in WAY[i]], [[k[1]] for k in WAY[i]], t)[0])


def build(k):
    global proved, others, for_c, kit, R, hero, req, wrap, rec, casts, chips, answer, kit_path, glass, ace_fly, signs, group_at, flash, jflash, bundle, straps, other, key_, KEYS, at, slots, pl, seal_x
    from kit import cam
    kit, kit_path = k, cam.path; R = kit.room("all"); R.plates(kit); m = kit.mats; hero = kit.hero(); at = {p.obj: p.t for p in kit.s.plates}; pl = {}

    # The message: 19 bytes of wrapping in steel, 15 bytes of request in brass. They live in the frame of the deck.
    wrap, req = kit.blocks("wrapping", plates=False, color=m.STEEL), kit.blocks("request", plates=False); kit.name("blocks", req.e)
    x, group_at = -.56, {}
    for (name, n), gap in zip(req.groups, (.10, .10, .10, 0)): group_at[name] = [x + (i + .5) * rm.BYTE for i in range(n)]; x += n * rm.BYTE + gap
    req.homes = [Vector((v, BEDY, .0)) for g in group_at.values() for v in g]
    for name in group_at:
        a = pl[name] = kit.actor("block_" + name, plate_at=(0, 0, 0), lsize=.052, tilt=.35); a.mid_x = sum(group_at[name]) / len(group_at[name])

    # The picture in the mirror: the tag of the socket, and the key that proved it.
    st = R.station2; e = st.name_tag; kit.box("nt", .44, .02, .13, e, m.INK, (0, .002, -.065), .006); kit.box("ng", .46, .016, .15, e, m.GOLD, (0, .006, -.075), .006); tag = next(p.text for p in kit.s.plates if p.obj == "socket_tag")
    kit.text(tag, .10, e, m.LABEL, (0, -.012, 0), depth=.004); seal_x = st.wax.location.copy()
    key_ = kit.hidden(kit.empty("key", st.image)); kit.ring("kr", .05, .014, key_, m.GOLD, (0, 0, 0), (math.pi / 2, 0, 0), 28); kit.box("kb", .16, .022, .022, key_, m.GOLD, (.13, 0, -.011), .004); [kit.box("kt", .02, .02, .05, key_, m.GOLD, (v, 0, -.055), .003) for v in (.16, .20)]

    # The copy of the game, in glass, with its own ace; and the two versions that the kernel compares.
    glass = rm.game_table("glass_table", 20, clear=True, own=False); glass.ace = kit.hidden(rm.ace(glass.e))
    ace_fly = kit.hidden(kit.mesh.obj("ace fly", kit.cards.small("AH"), kit.RIG))
    mk = kit.s.marks; signs = []
    for key, s in (("version_now", f"version {mk['version_now']}"), ("round_began", f"round began at {mk['round_began']}")):
        a = kit.actor(key); kit.mesh.plate(a.e, s, .085, (0, 0, 0), .25, key); signs.append(a)
    proved = kit.actor("proved"); kit.mesh.plate(proved.e, "when it connected", .075, (0, 0, 0), .01, "proved"); for_c = kit.actor("for_c"); kit.mesh.plate(for_c.e, "another move, for Player C", .075, (0, 0, 0), .35, "for_c")
    flash = kit.hidden(kit.ring("flash", .20, .010, kit.RIG, m.GLOWG, n=48))

    # The record on the tape. J is a block of its own colour.
    rec = kit.blocks("record", plates=False); rec.homes = [Vector((-.70 + i * rm.BYTE + (.03 if i > 7 else 0), 0, .438)) for i in range(26)]
    for o in rec.cubes[1:8]: paint(o, m.STEEL)
    paint(rec.cubes[0], m.RED); kit.text("J", .060, rec.cubes[0], m.CREAM, (0, -.031, .031), depth=.004); kit.text("J", .056, rec.cubes[0], m.CREAM, (0, 0, .061), (0, 0, 0), depth=.003); kit.name("j_block", rec.cubes[0])
    slots = [kit.hidden(kit.box("slot", .050, .050, .003, R.station5.e, m.INK, (h.x, 0, .4385), .0)) for h in rec.homes[:8]]
    for n, i0, i1, z in (("record_header", 0, 8, .315), ("record_body", 8, 26, .315)): a = pl[n] = kit.actor(n, lsize=.07, plate_at=(0, 0, 0), tilt=.35); a.p = Vector(((rec.homes[i0].x + rec.homes[i1 - 1].x) / 2, -.235, z))
    jflash = kit.hidden(kit.ring("jflash", .05, .007, kit.RIG, m.GLOWG, n=40))

    # Two casts, each on a chip. The bytes that differ between the seats have the colour of the seat.
    casts, chips = [], []; gaps = 0
    for seat, col in (("A", m.RED), ("B", m.BLUE)):
        c = kit.props.Blocks("blocks cast", 19, kit.facts.BLOCKS["cast"], plates=False); x, c.homes, c.mid_x = -.60, [], {}
        for name, n in c.groups:
            g = [x + (i + .5) * rm.BYTE for i in range(n)]; c.homes += [Vector((v, 0, .012)) for v in g]; c.mid_x[name] = sum(g) / n; x += n * rm.BYTE + .05
        for i in (6, 15, 16, 17, 18): paint(c.cubes[i], col)
        paint(c.cubes[14], m.INK)
        a = kit.actor("chip " + seat); kit.box("cs", 1.36, .085, .012, a.e, m.INK, (.005, 0, -.002), .004); kit.box("cg", 1.38, .105, .008, a.e, m.GOLD, (.005, 0, -.004), .003); c.e.parent = a.e; casts.append(c); chips.append(a)
    for n, g, y, z in (("cast_version", "version", .40, .56), ("cast_move", "move", .40, .56), ("cast_check", "board check", .40, .56), ("cast_cards", "your new cards", .42, .74)):
        a = pl[n] = kit.actor(n, lsize=.062, plate_at=(0, 0, 0), tilt=.35); a.p = Vector((casts[0].mid_x[g] + (.06 if g == "board check" else 0), y, z))

    # The answer, the chips of the other moves of this pass, and the three bundles.
    answer = kit.blocks("answer", plates=False, color=m.CREAM); answer.homes = [Vector((-.162 + i * rm.BYTE, 0, .012)) for i in range(7)]; pl["answer_blocks"] = a = kit.actor("answer_blocks", lsize=.07, plate_at=(0, 0, 0), tilt=.35)
    bundle = kit.actor("bundles"); other = []
    for i, c in ((1, "9S"), (2, "KD")):
        a = kit.actor(f"chip other {i}"); g = kit.empty("og", a.e); kit.box("cs", 1.10, .085, .012, g, m.INK, (0, 0, -.002), .004); kit.box("cg", 1.12, .105, .008, g, m.GOLD, (0, 0, -.004), .003)
        for j in range(17): kit.box("ob", .045, .045, .045, g, m.DKGREEN if j in (5, 13, 14, 15, 16) else m.BRASS, (-.46 + j * rm.BYTE + (.04 if j > 4 else 0), 0, .012), .004)
        rm.merge(g); a.e.parent = bundle.e; f = kit.hidden(kit.mesh.obj("other card", kit.cards.small(c), R.carriage[i].deck, loc=(.0, .11, .19))); f.rotation_euler = (1.15, 0, 0); f.scale = (1.5,) * 3; other.append((a, f))
    for a in chips: a.e.parent = bundle.e
    others = [kit.actor(f"other sign {i}") for i in range(3)]; [kit.mesh.plate(a.e, x, .085, (0, 0, 0), .35, "other_sign") for a, x in zip(others, ("another player's move",) * 2 + ("other players' moves",))]
    answer.e.parent = bundle.e
    straps = []
    for c in "ABC":
        s = kit.hidden(kit.empty("strap " + c, bundle.e)); straps.append(s)
        for x in (-.18, .18): kit.ring("st", .085, .010, s, m.GOLD, (x, 0, .02), (0, math.pi / 2, 0), 28)
    own_keys()


def paint(o, m):
    """Another material for one cube of a row."""
    o.data = o.data.copy(); o.data.materials.clear(); o.data.materials.append(m)


def own_keys():
    """Inside the ring for the first four stops, outside the front wall for the tape and the trays, inside again for the sends."""
    global KEYS
    p = lambda a, r, z: tuple(rm.polar(a, r, z))
    KEYS = [(0, *R.R18), (1.5, *R.R18), (5.0, 78, 24, 3.25, (-2.52, -.02, .98), 37), (7.0, 80, 25, 2.95, (-2.42, -.02, .86), 38), (10.3, 82, 29, 2.3, (-2.22, -.0, .86), 38), (12.2, 84, 29, 2.22, (-2.20, -.0, .86), 38),
            (14.9, 24, 22, 2.9, p(-148, 2.55, .98), 38), (18.6, 24, 22, 2.8, p(-152, 2.55, .98), 38),
            (21.8, -18, 25, 3.0, p(150, 2.7, .86), 38), (25.2, -22, 28, 2.6, p(149, 2.42, .94), 38), (29.8, -26, 27, 2.5, p(149, 2.36, .93), 38),
            (31.6, -88, 24, 2.7, p(90, 2.5, .88), 38), (34.2, -84, 25, 2.35, p(89, 2.42, .95), 38), (37.2, -80, 25, 2.45, p(89, 2.42, .96), 38),
            (38.8, -36, 42, 3.0, p(58, 2.5, .80), 39), (40.5, 18, 37, 2.85, p(29.5, 2.72, .80), 40), (43.0, 21, 35, 2.45, p(29.2, 2.80, .82), 40), (44.6, 22, 34, 2.1, p(25.5, 2.84, .84), 40),  (46.0, 22, 34, 2.0, p(25.5, 2.84, .84), 40), (47.3, 4, 27, 3.3, (1.30, 2.05, .86), 46), (48.9, 2, 27, 3.1, (1.32, 2.15, .88), 46),
            (50.8, -22, 38, 2.75, p(-30, 2.75, .88), 40), (54.0, -25, 40, 2.5, p(-29, 2.82, .88), 40), (58.0, -27, 39, 2.5, p(-30, 2.75, .88), 40),
            (60.9, 76, 32, 2.9, (-2.35, .10, .86), 38), (62.6, 80, 31, 2.5, (-2.50, .0, .86), 38), (66.2, 82, 31, 2.65, (-2.60, .0, .86), 38), (67.6, 76, 31, 3.3, (-2.6, .06, .84), 38),
            (71.0, 0, 66, 11.2, (0, -.35, .3), 32), (75.4, 0, 66, 11.0, (0, -.35, .3), 32)]
    end = kit.s.keys[-1]; KEYS.append((80.0, end.az - 360, *end[2:]))


STOPS = [("station1", -1, 12.6), ("station2", 12.6, 20.2), ("station3", 20.0, 31.0), ("station4", 30.2, 38.6), ("station5", 38.2, 46.5), ("station6", 49.2, 59.4), ("station7", 59.6, 68.6)]
def names(t):
    """One name at a time: that of the stop. From above, the loop keeps its name, and each stop shows its own while the first carriage goes by."""
    if t > 79: return
    sm, seg = kit.sm, kit.seg; rest = sm(seg(t, 77.4, 79.0)); z = {k: max(rest, kit.span(t, a, b, .4, .4)) for k, a, b in STOPS}
    z["shelf"] = max(rest, kit.span(t, 20.0, 31.0, .4, .4)); z["loop"] = 0 if t < 5 else max(rest, 2.6 * kit.span(t, 69.6, 76.6, .6, .8))
    if 68 < t < 76.4:
        z["loop"] = max(rest, z["loop"] * sm(seg(abs(math.remainder((angle(t, 1) + angle(t, 2)) / 2 + 58, 360)), 45, 65)))      # it makes room for the sign of the other moves
        for n, (k, _, _) in enumerate(STOPS[:-1]): d = abs(math.remainder(angle(t) - rm.A[k], 360)); z[k] = max(rest, 3.0 * (1 - sm(seg(d, 20, 32))) * sm(seg(t, 69.4, 70.2)))
    if 69 < t < 76.4:                                                             # from above, the wall and the benches must not cover a name
        for k, p in (("station1", (-.50, -.85, .10)), ("station4", (.0, -1.30, .10)), ("station6", (.0, .80, .10))): R.station[k].tag.location = p
    R.names(z, rest)


def put(a, M, p, s=1.0, rz=0.0, rx=0.0):
    """An actor at point p of the frame M."""
    a.put(M @ Vector(p), (rx, 0, M.to_euler().z + rz), s=s)


def mix(a, b, x, up=0.0):
    """From place a to place b, over an arc."""
    return Vector(a).lerp(Vector(b), x) + Vector((0, 0, up * 4 * x * (1 - x)))


def turns(a, b, x):
    """From angle a to b, the short way."""
    return a + math.remainder(b - a, math.tau) * x


def pose(t):
    sm, seg = kit.smer, kit.seg
    kit.stage(t, show=False, past=False); cam = kit.keyed(t, KEYS); AZ[0] = cam[0]; kit.look(*cam); R.show(t, after=t > 47.65, az=cam[0])
    names(t)

    D = deck(t); R.carriage[0].at(angle(t), outward(t))
    for i in (1, 2):
        s = sm(seg(t, 33 + 8.6 * (i - 1), 34 + 8.6 * (i - 1))) * (1 - sm(seg(t, 75.2, 76.4)))
        if s > 0: R.carriage[i].at(angle(t, i)); R.carriage[i].e.scale = (max(s, 1e-3),) * 3
    card(t, D); message(t, D); check(t); game(t, D); play(t, D); keep(t, D); tell(t, D); send(t, D)


def card(t, D):
    """The hero card comes in after its bytes, rides at the back of the deck, and leaves through the socket of Player B."""
    sm, seg = kit.smer, kit.seg; W = frame(-90, 0, 0); w = lambda x, y, z: rm.polar(-90, rm.WALL) + Matrix.Rotation(rm.turn(-90), 3, "Z") @ Vector((x, y, z))
    o = outward(t); x = .04 - .18 * kit.smer(seg(t, 48.2, 49.8)) - .30 * kit.span(t, 48.6, 51.0, .9, 1.0); home = D @ Vector((kit.lerp(CARD[0], x, o), CARD[1], kit.lerp(CARD[2], .15, o))); home.z += .010 * math.sin(t * 2.2); s = kit.lerp(.62, .35, o)            # outside, it stays under the title
    if t < 7.7: return
    if t < 9.1: u = sm(seg(t, 7.7, 9.1)); home = mix(w(GATE["A"], 0, rm.SOCKZ - rm.Z), home, u, .02); s *= .15 + .85 * kit.sm(seg(t, 7.7, 8.5))
    if t > 66.1:
        u = kit.inc(seg(t, 66.1, 67.2)); home = mix(home, w(GATE["B"], .02, rm.SOCKZ - rm.Z), u, .25); s *= 1 - .86 * kit.sm(seg(t, 66.5, 67.2))
        if t >= 67.22: return
    pulse = sum(math.exp(-(t - x) * 4) for x in kit.s.studs.values() if t >= x); kit.face(hero, home, (0, .10 * math.sin(t * 1.3), .03 * math.sin(t * 1.9)), s * (1 + .10 * min(1, pulse))); kit.studs(t)


def message(t, D):
    """Station 1: 34 bytes come out of the socket in one line. The wrapping lifts off; the request settles on the deck in four groups."""
    sm, seg = kit.smer, kit.seg; t0, off = kit.s.marks["blocks_enter"], kit.s.marks["wrapping_off"]
    put(wrap, D, (0, 0, 0), S); put(req, D, (0, 0, 0), S)
    src = Vector((GATE["A"], rm.WALL - rm.LOOP + .02, rm.SOCKZ - rm.BED)); line = lambda i: Vector((-.93 + i * rm.BYTE + (.035 if i > 8 else 0) + (.035 if i > 18 else 0), -.02, .44))
    for i in range(34):
        b, j = (wrap, i) if i < 19 else (req, i - 19); u = seg(t, t0 + i * .04, t0 + i * .04 + .75); p = mix(src, line(i), kit.sm(u), .10); s = kit.sm(u * 4)
        if i < 19:
            v = seg(t, off + i * .025, off + i * .025 + .9); p = p + Vector((0, .10 * v, .55 * kit.inc(v))); s *= 1 - kit.sm(seg(v, .45, 1))
        else:
            g, n = next((k, l.index(x)) for k, l in group_at.items() for x in l if abs(x - req.homes[j].x) < 1e-6); t1 = at["block_" + g] - .45
            v = sm(seg(t, t1, t1 + .5)); p = mix(p, req.homes[j], v, .06)
            if g == "game": p.z += .07 * kit.bump(seg(t, 21.9 + n * .05, 22.4 + n * .05)); s *= 1 - kit.sm(seg(t, 36.0 + n * .05, 36.5 + n * .05))       # the game's name finds the table
            if g == "format": s *= 1 - kit.sm(seg(t, 36.0, 36.5))
            if g == "version":
                v = sm(seg(t, 30.5, 31.3)) ; p = mix(p, (.33 + n * rm.BYTE, .16, .505), v, .05); s *= 1 - kit.sm(seg(t, 32.6, 33.0))
            if g == "move": v = seg(t, 32.7 + n * .16, 33.4 + n * .16); p = mix(p, (0, .58, .33), kit.sm(v), .22); s *= 1 - kit.sm(seg(v, .85, 1))
        b.put_byte(j, p / S, s)
    for g in group_at:
        a = pl[g]; s = 1 - kit.sm(seg(t, {"version": 30.2, "move": 32.4}.get(g, 35.6), {"version": 30.5, "move": 32.7}.get(g, 36.0)))
        if t >= at["block_" + g] and s > 0: put(a, D, (a.mid_x, -.272, -.115), s)


def check(t):
    """Station 2: the glass shows what happened when the socket opened: the key turned and the wax went on the tag. Now only the clock is read."""
    sm, seg = kit.sm, kit.seg; st = R.station2; on = sm(seg(t, 13.2, 13.8))
    if t > 24 or on <= 0: return
    kit.grow(st.image, on); c = kit.s.studs["CHECK"]; st.shine.default_value = .35 + .9 * math.exp(-abs(t - c) * 2.2)
    k = seg(t, 13.7, 14.7); kit.grow(key_, kit.outb(seg(t, 13.5, 13.9)) * (1 - sm(seg(t, 15.1, 15.5)))); key_.location = (-.62 + .36 * sm(k), -.03, .07); key_.rotation_euler = (math.tau * .5 * sm(seg(t, 14.2, 14.9)), 0, 0)
    w = seg(t, 14.6, 15.1); st.wax.location = seal_x + Vector((0, -.30 * (1 - kit.inc(w)), .10 * (1 - w))); kit.grow(st.wax, (1.35 - .35 * kit.inc(w)) * sm(w * 4) * (1 + .25 * math.exp(-max(0, t - c) * 4) * (t > c)))
    if t < 19.6: proved.put(st.loc + Matrix.Rotation(st.rot.z, 3, "Z") @ Vector((0, -.10, .90)), st.rot, kit.outb(seg(t, 15.2, 15.6)) * (1 - sm(seg(t, 19.2, 19.6))) + 1e-4, show=t > 15.2)


def game(t, D):
    """Station 3: the kept table slides off the shelf. A glass copy rises out of it, and the kept one goes back."""
    sm, seg = kit.smer, kit.seg; sh = R.shelf; k = sh.tables[R.KEPT]; I = (Matrix.Translation(sh.loc) @ Matrix.Rotation(sh.rot.z, 4, "Z")).inverted()
    for i, l in enumerate(sh.lights): kit.vis(l, 21.0 + i * .2 < t < 31 or 47.2 < t < 49.6)
    u = sm(seg(t, 22.4, 24.0)) - sm(seg(t, 27.6, 29.2)); s = kit.lerp(sh.SIZE, TABLE_S, u)
    if t > 47: s *= 1 + 1.3 * kit.span(t, 47.2, 49.8, .5, .6)
    p = mix(k.loc, I @ (deck(25) @ Vector(TABLE)), u, .10) + Vector((0, -.34, .05)) * kit.span(t, 47.2, 49.8, .5, .6); k.put(p, s=s)
    if t < 25.6 or t > 47.65: return
    c = kit.s.marks["copy_lifts"]; v = sm(seg(t, c, c + 1.0)); h = v * .36 - (sm(seg(t, 28.0, 29.0)) * .36)          # up out of the kept one, then down on the deck
    M = D @ Matrix.Translation(Vector(TABLE) + Vector((.05 * outward(t), 0, h + .02 * math.sin((t - c) * 2.4) * v * (1 - sm(seg(t, 28, 29))))))
    loc, rz, s = M.translation, M.to_euler().z, TABLE_S
    if t > 46.2:                        # the copy becomes the kept game, after the record is whole
        x = sm(seg(t, 46.2, 47.65)); a = sh.rot.z; loc = mix(loc, sh.loc + Matrix.Rotation(a, 3, "Z") @ (k.loc + Vector((0, 0, .03))), x, .45); rz = turns(rz, a, x); s = kit.lerp(TABLE_S, sh.SIZE * 1.7, x)
    glass.put(loc, (0, 0, rz), s); kit.vis(glass.ace, t >= kit.s.marks["ace_on_glass"])


def play(t, D):
    """Station 4: the version that the player saw meets the version that began the round; the three move bytes go into the kernel; the ace comes out on the copy."""
    sm, seg = kit.smer, kit.seg; ok, ace = kit.s.marks["round_ok"], kit.s.marks["ace_on_glass"]
    if 29.8 < t < 34.6:
        g = 1 - kit.sm(seg(t, 34.0, 34.5)); u = sm(seg(t, ok - .45, ok)); n = math.exp(-max(0, t - ok) * 5) * (t > ok)
        put(signs[1], D, (.42, .20, .38), kit.outb(seg(t, 30.2, 30.6)) * g * (1 + .12 * n)); put(signs[0], D, (.42, .18, .65 + .16 * (1 - u)), kit.outb(seg(t, 30.5, 30.9)) * g * (1 + .12 * n))
        x = seg(t, ok, ok + .6)
        if 0 < x < 1: flash.location = D @ Vector((.42, .05, .58)); flash.rotation_euler = (math.pi / 2, 0, D.to_euler().z); q = .4 + 2.6 * kit.outc(x); kit.grow(flash, q); flash.scale = (q, q, 1 - x * .9)
    hit = t - 33.55; q = 1 + .07 * kit.ring_down(hit, 18, 5); R.seed.put(s=(2 / math.sqrt(q), 2 / math.sqrt(q), 2 * q)); kit.vis(R.seed_glow, 33.4 < t < 36.5)
    u = seg(t, 33.75, ace)
    if 0 < u < 1:
        a = D @ Vector((0, .55, .34)); M = D @ Matrix.Translation(Vector(TABLE)); b = M @ (Vector((-.10, 0, .392)) * TABLE_S); ace_fly.location = mix(a, b, kit.sm(u), .20); ace_fly.rotation_euler = ((1 - u) * 1.3, 0, D.to_euler().z); kit.grow(ace_fly, kit.lerp(.5, 1.15 * TABLE_S, u) * kit.sm(u * 5))


def keep(t, D):
    """Station 5: the punch lays the 18 bytes of the record behind a gap of 8, then fills the gap from the back, and at last the first byte."""
    sm, seg = kit.smer, kit.seg; j = kit.s.marks["j_block"]; st = R.station5
    if not 39.0 < t < 61.2: return
    order = list(range(8, 26)) + [4, 5, 6, 7, 2, 3, 1]; when = {i: 40.6 + n * .1 for n, i in enumerate(order)}; when[0] = j
    rec.put(st.loc, st.rot); sink = -.030 * sm(seg(t, 46.1, 46.6))
    for n, o in enumerate(slots): kit.vis(o, 39.9 + n * .04 < t < 46.2)
    for i, h in enumerate(rec.homes):
        if i: u = seg(t, when[i] - .10, when[i]); rec.put_byte(i, h + Vector((0, 0, .10 * (1 - u * u) + sink)), S * (u > 0)); continue
        hang = h + Vector((0, 0, .34)); u = kit.inc(seg(t, j - .16, j)); rise = kit.sm(seg(t, 43.6, 44.4)); rec.put_byte(0, hang.lerp(h, u) + Vector((0, 0, sink)), S * 1.25 * kit.outb(seg(t, 43.6, 44.1)) * (1 - .2 * u) if rise > 0 else 0)
    # The head goes where the next byte goes, and dips at each one.
    T = [39.6, 40.5] + [when[i] for i in order] + [43.5, j, 46.4, 48]; X = [rec.homes[8].x] * 2 + [rec.homes[i].x for i in order] + [rec.homes[0].x] * 2 + [rec.homes[0].x, R.REC[0]]
    x = float(kit_path(T, [[v] for v in X], t)[0]); near = min(abs(t - w) for w in when.values()); up = .34 * kit.sm(seg(t, 43.1, 43.9)) * (1 - kit.inc(seg(t, j - .16, j))); z = up + (.055 * kit.sm(near / .05) if t < 43.1 else 0) + .045 + .12 * kit.sm(seg(t, 46, 46.6))
    R.punch.set(x, z); u = seg(t, j, j + .7)
    if 0 < u < 1: jflash.location = st.loc + Matrix.Rotation(st.rot.z, 3, "Z") @ (rec.homes[0] + Vector((0, 0, .01))); q = .6 + 4.5 * kit.outc(u); kit.grow(jflash, q); jflash.scale = (q, q, 1 - .95 * u)
    R.punch.e.location.z -= .012 * kit.ring_down(t - j, 30, 8)
    for n in ("record_header", "record_body"):
        s = 1 - kit.sm(seg(t, 49.6, 50.0))
        if t >= at[n] and s > 0: pl[n].put(st.loc + Matrix.Rotation(st.rot.z, 3, "Z") @ pl[n].p, st.rot, s)


def tell(t, D):
    """Station 6: two casts form on the two trays, byte over byte, so that a viewer can compare them."""
    sm, seg = kit.smer, kit.seg; st = R.station6; F = Matrix.Translation(st.loc) @ Matrix.Rotation(st.rot.z, 4, "Z"); bundle.put((0, 0, 0))
    if t < 49.6 or t > 66: return
    inv = F.inverted(); src = inv @ (D @ Vector(CARD))
    for n, (c, a, t0) in enumerate(zip(casts, chips, (50.4, 52.0))):
        tray = st.tray("AB"[n]); u = sm(seg(t, 57.2 + n * .25, 58.3 + n * .25)); P = (inv @ D) @ Vector((0, -.17 + n * .24, .012)); rz = turns(F.to_euler().z, D.to_euler().z, u); p = F @ mix(tray, P, u, .16); s = kit.outb(seg(t, t0 - .5, t0 - .1)); rx = 0.0
        if t > 60.9: p, rz, rx, s = gather(t, n, p, rz, "AB"[n], 0)
        a.put(p, (rx, 0, rz), s=max(s, 1e-3), show=s > 1e-3); c.put((0, 0, 0)); lift = {}
        for g, x in (("move", 53.8), ("your new cards", 55.4), ("board check", 57.0)): lift[g] = .05 * kit.bump(seg(t, x, x + .7))
        i = 0
        for g, m in c.groups:
            for _ in range(m):
                h = c.homes[i]; u = seg(t, t0 + i * .06 - .55, t0 + i * .06); q = mix(src - tray, h, kit.sm(u), .22) if u < 1 else h; c.put_byte(i, q + Vector((0, 0, lift.get(g, 0))), S * kit.sm(u * 4)); i += 1
    for n in ("cast_version", "cast_move", "cast_cards", "cast_check"):
        s = 1 - kit.sm(seg(t, 56.9, 57.3)) if n != "cast_check" else 1 - kit.sm(seg(t, 57.7, 58.1))
        if t >= at[n] and s > 0: pl[n].put(F @ pl[n].p, st.rot, s)


def gather(t, n, p, rz, sock, layer):
    """A chip leaves its carriage, waits before its socket, turns its end to it and goes through. Returns place, turn, pitch, scale."""
    sm, seg = kit.smer, kit.seg; out = kit.s.marks["bundles_leave"] + "ABC".index(sock) * GAP; t0 = 61.0 + n * .3
    u = sm(seg(t, t0, t0 + 1.0)); W = Matrix.Translation(rm.polar(-90, rm.WALL)) @ Matrix.Rotation(rm.turn(-90), 4, "Z"); z = rm.SOCKZ - rm.Z
    go = kit.inc(seg(t, out, out + .45)); tip = .55 * u * (1 - go); up = Vector((0, -math.sin(tip), math.cos(tip))) * layer * .026
    floor = frame(-90, rm.LOOP, rm.BED) @ Vector((.22, -.17 + .155 * "ABC".index(sock), .035 + .03 * "ABC".index(sock))); s = kit.lerp(1, .62, u) * (1 - .8 * go) * (go < 1)
    q = mix(floor + W.to_3x3() @ up, W @ Vector((GATE[sock], .12, z)), go, .12)
    return mix(p, q, u, .18), turns(rz, rm.turn(-90), u) + math.pi / 2 * kit.sm(go * 2.5), tip, s


def send(t, D):
    """Station 7: the answer joins the cast of Player A, two chips of other moves join for Player C, and each socket gets one send."""
    sm, seg = kit.smer, kit.seg; j = kit.s.marks["answer_joins"]
    for i, (a, f) in enumerate(other):
        s = sm(seg(t, 33.4 + 8.6 * i, 34.2 + 8.6 * i)) * (1 - sm(seg(t, 75.0, 76.0)))
        if s > 0: kit.grow(f, 1.5 * s)
        w = s * (1 - sm(seg(t, 68.2, 69.0))) * (1 - kit.span(t, 58.2, 61.0, .3, .3))      # off in the swing to the sends: there it passes near the lens, cut by the edge
        others[i].put(frame(angle(t, i + 1), rm.LOOP, rm.BED) @ Vector((-.30 * kit.span(t, 56.5, 61.5, 1, .8) * (i == 0), .11, .50)), (0, 0, math.radians(AZ[0])), max(w, 1e-3), show=w > 1e-3)
        if 0 < s and t < 66:
            M = frame(angle(t, i + 1), rm.LOOP, rm.BED); p, rz, rx = M @ Vector((0, -.13, .012)), M.to_euler().z, 0.0
            if t > 60.9: p, rz, rx, s = gather(t, 2 + i, p, rz, "C", i)
            a.put(p, (rx, 0, rz), s=max(s, 1e-3), show=s > 1e-3)
    w = kit.span(t, 69.0, 75.6, .8, .6)         # from above, one large sign serves both
    if w > 0: others[2].put(rm.polar((angle(t, 1) + angle(t, 2)) / 2, rm.LOOP - .75, 1.2), (0, 0, math.radians(AZ[0])), 2.6 * w)
    if 60.8 < t < 63.5:
        x = kit.outb(seg(t, 60.9, 61.3)) * (1 - kit.sm(seg(t, 63.0, 63.4))); M = frame(angle(t, 1), rm.LOOP, rm.BED); p, *_ = gather(t, 2, M @ Vector((0, -.13, .012)), 0, "C", 0); for_c.put(p + Vector((0, 0, .17)), (0, 0, math.radians(79)), max(x, 1e-3), show=x > 1e-3)
    if j - .6 < t < 66:
        p, rz, rx, s = D @ Vector((.22, -.19, .062)), D.to_euler().z, 0.0, 1.0; src = D @ Vector(CARD)
        if t > 60.9: p, rz, rx, s = gather(t, 0, p, rz, "A", 1)
        answer.put(p, (rx, 0, rz), s=max(s, 1e-3), show=s > 1e-3); L = (Matrix.Translation(p) @ Matrix.Rotation(rz, 4, "Z")).inverted() @ src
        for i, h in enumerate(answer.homes): u = seg(t, j - .5 + i * .06, j + i * .06); answer.put_byte(i, mix(L, h, kit.sm(u), .10), S * kit.sm(u * 4))
        x = (1 - kit.sm(seg(t, 62.9, 63.3))) * (t >= j)
        if x > 0: pl["answer_blocks"].put(D @ Vector((.22, -.325, -.10)), (0, 0, math.radians(78)), x)
    for c, s in zip("ABC", straps):
        g = kit.outb(seg(t, 62.95 + "ABC".index(c) * .12, 63.3 + "ABC".index(c) * .12))
        if g > 0 and t < 66: p, rz, rx, q = gather(t, 0, Vector((0, 0, 0)), 0, c, .5 if c != "B" else 0); s.location = p; s.rotation_euler = (rx, 0, rz); kit.grow(s, g * q * 1.15)
        x = seg(t, kit.s.marks["bundles_leave"] + "ABC".index(c) * GAP + .33, kit.s.marks["bundles_leave"] + "ABC".index(c) * GAP + .85)
        if 0 < x < 1: flash.location = rm.polar(-90, rm.WALL) + Matrix.Rotation(rm.turn(-90), 3, "Z") @ Vector((GATE[c], -.03, rm.SOCKZ - rm.Z)); flash.rotation_euler = (math.pi / 2, 0, rm.turn(-90)); kit.grow(flash, .6 + .9 * kit.outc(x))
