"""B18 The proof (STORYBOARD_BOTS.md "B18", BP-I).

The machine stage of kit/rows.py: the blue server doll, the gold kernel doll in front of it, the punch and the journal tape to the reel,
the brass game table with three lit bot shells, the game drawer with the sections "the board" and "bot memory", Vienna's notebook.
1. Bot moves are punched on the tape; a mallet kills the server; a new one reads the tape back and the table comes back card for card.
2. The tape of a finished game goes on a reel (a replay code); a second kernel doll sets up a second table; gold threads join the equal cards.
3. The notebook gets three records, goes into the drawer, the table drops from RAM; a bot's turn brings both back; a twin notebook is
   rebuilt from the whole tape; a comb passes over both.
4. The accounts rack: seven small Moscow dolls with tags, the scroll "bots.c", drawer 1's card; a name card "%Moscow 8" bounces back.

Until WP0c's story.py has the rev 2 row B18, ROW below gives the times, the keys and the words from the storyboard (STAND-IN)."""
import importlib
import math
from types import SimpleNamespace as NS

import bpy
from mathutils import Vector

ID = "B18"
LEN = 26.0


def _key(*a): return a
def _text(zone, t0, t1, s, label=None): return NS(zone=zone, t0=t0, t1=t1, text=s, label=label, roll=None, colour=None)


K0 = (6, 28, 8.0, (0.0, -0.2, 0.7), 32)            # the border key with B17: the whole machine stage, from the shells to the reel
K1 = (14, 28, 6.0, (1.6, -0.9, 0.6), 34)           # the two tables of the replay
K2 = (2, 30, 4.2, (1.25, 1.15, 0.85), 36)          # the notebooks and the drawer
KW = (4, 30, 8.6, (-0.4, 0.3, 0.7), 32)            # wide: the game table drops from RAM and comes back
K3 = (8, 22, 3.7, (1.30, -1.60, 0.85), 36)          # the accounts rack, where the replay tables stood        # the accounts rack, turned to this camera; the shells stay right of the frame
KEYS = [(0, *K0), (6.6, *K0), (7.4, *K1), (11.6, *K1), (12.4, *K2), (14.6, *K2), (15.0, *KW), (16.9, *KW), (17.4, *K2), (19.6, *K2), (20.4, *K3), (LEN, *K3)]

# The times of the beats (storyboard B18).
MOVES = (.6, 1.1, 1.6, 2.1)            # a bot move each 0.5 s: a card to the table, a hole in the tape
STRIKE, NEW = 2.6, 3.8                 # the mallet; the new server
BACK = (4.0, 5.5)                      # the tape runs back through the kernel doll
WIND, ROLL, SET2, WAVE = (7.0, 8.0), (8.0, 9.0), (9.0, 9.6), (9.8, 11.0)
PINS = (12.4, 12.7, 13.0)              # three records in the notebook, three holes
CLOSE, INTO, SHUT = 13.4, (13.8, 14.5), 14.6
DROP, TURN, BACKIN = 15.0, 15.8, (16.2, 16.8)
TWIN = (16.0, 17.0)                    # the twin notebook is rebuilt from the whole tape
COMB = (17.6, 18.4)
RISE, DOLLS, SCROLL, CARD1 = 20.0, (20.6, 22.0), (21.0, 22.0), (21.6, 22.6)
NAME = (23.4, 24.4, 25.0)              # the name card flies in, bounces, falls back


def _row():
    """The row of the storyboard, used only while story.py has no rev 2 row B18. Numbers are the storyboard's; WP0c's row reads facts.py."""
    texts = [_text("TITLE", 0, 6.6, "The proof"), _text("DATE", 0, 6.7, "19 October 2026"),
             _text("CAP", .6, 2.9, "The server writes each move on a tape: the journal."),
             _text("CAP", 3.0, 5.3, "The test kills the server. The tape runs again through the kernel."),
             _text("CAP", 5.4, 7.0, "Each move that got an answer is there."),
             _text("NOTE", 5.6, 7.0, "By default the tape is not forced to disk at each move."),
             _text("DATE", 7.0, 11.7, "17 October 2026"),
             _text("CAP", 7.2, 12.0, "A replay code rebuilds the board that the game ended on."),
             _text("NUM1", 8.4, 12.0, "0 of 10,000", "games differ"), _text("NOTE", 8.6, 12.0, "before the fix: 196 of 9,988"),
             _text("DATE", 12.0, 19.7, "31 October 2026"),
             _text("CAP", 12.2, 15.3, "A bot's notebook is 1,024 bytes. It is built from the log, record by record."),
             _text("CAP", 15.4, 20.0, "It is stored in the game's row. After a reload the bot knows the same things."),
             _text("NUM2", 17.2, 20.0, "0", "differences in 50,438 moves and 41,586 rows"), _text("NOTE", 17.4, 20.0, "with a reload at each 7th step"),
             _text("DATE", 20.0, LEN, "29 October 2026"),
             _text("CAP", 20.2, 23.1, "Each city has seven accounts. Their ids are data in the code."),
             _text("CAP", 23.2, LEN, "Consistent by construction: each answer comes from the stored row.")]
    return NS(id=ID, title="The proof", k=None, t0=0.0, len=LEN, start=("rest", "PROOF"), end=("black",), keys=[_key(*k) for k in KEYS], texts=texts,
              plates=[], hops=[], demo=[], hero=None, studs={}, marks={}, see=[NS(t=3.2, obj="tape"), NS(t=9.5, obj="replay table"), NS(t=16.5, obj="notebook"),
              NS(t=22.5, obj="accounts")], sounds=[])


def _has_row():
    try:
        r = importlib.import_module("story").scene(ID); return bool(getattr(r, "texts", None))
    except Exception: return False


if not _has_row(): ROW = _row()

GAME = ("9S", "JC", "7D", "QS", "TH", "KD", "8H", "AC")       # the cards of the game table in the order they were played
SHELLS = (2, 3, 4)                                              # Seoul, Madrid, Vienna


def build(k):
    global kit, R, srv, ghost, kern, kern2, punch, tape, reel, table, table2, shells, drawer, nb, nb2, comb, teeth, acc, mallet, lamp, plates, flyers, spool, threads, namecard, plain, lect, peds, table1
    kit = k
    from kit import citydolls, dolls, machine, mats, notebook, rows, state
    from kit.mesh import ball, box, empty, lathe, plate, text
    R = rows
    srv = dolls.Doll(13, 0, 0); ghost = dolls.Doll(13, 0, 0)
    for o in ghost.e.children_recursive:
        for s in o.material_slots:
            m = s.material.copy(); m.surface_render_method = "BLENDED"; m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .14
            s.link = "OBJECT"; s.material = m
    state.name("server", srv.e)
    # the belly of the long cut's doll 13 has its milestone mark painted on: a brass plate with the doll's name covers it
    bp = empty("server belly", srv.e); bp.location = (0, -.90, .60); bp.rotation_euler = (math.pi / 2, 0, 0)
    lathe("belly medal", [(1e-4, 0), (.34, 0), (.34, .02), (1e-4, .02)], bp, [mats.INK], n=48, smooth=False)
    lathe("belly rim", [(.33, -.004), (.36, -.004), (.36, .028), (.33, .028)], bp, [mats.GOLD], n=48, smooth=False)
    text("server", .16, bp, mats.LABEL, (0, 0, .032), (0, 0, 0), depth=.006)
    kern = kit.seed("kernel"); kern2 = kit.seed("kernel2")
    st = machine.get("stage"); punch = machine.get("punch"); punch.e.parent = punch.parent = machine.RIG; punch.loc = R.PUNCH
    ped = kit.actor("punch pedestal", (R.PUNCH.x, R.PUNCH.y, 0)); box("pped", .56, .44, R.PUNCH.z - .003, ped.e, rows._mat("sleeve"), (0, 0, 0), .01)
    tape = rows.Journal()
    reel = kit.actor("reel", R.REEL)
    for y in (-.13, .13): lathe("reel side", [(1e-4, 0), (.22, 0), (.22, .012), (1e-4, .012)], reel.e, [mats.BRASS], (0, y, 0), n=40, smooth=False).rotation_euler = (math.pi / 2, 0, 0)
    lathe("reel hub", [(.06, -.13), (.06, .13)], reel.e, [mats.WOOD], n=24, smooth=False).rotation_euler = (math.pi / 2, 0, 0)
    box("reel stand", .06, .32, R.REEL.z, reel.e, mats.BRASS, (.0, 0, -R.REEL.z), .01)
    table = rows.Table("game table", R.TABLE, GAME[:6])
    table1 = rows.Table("end table", (0.75, -1.80, 0), GAME[:6])          # the board that the game ended on
    table2 = rows.Table("replay table", (1.75, -1.80, 0), GAME[:6])       # the board that the replay builds
    shells = [rows.shell(i) for i in SHELLS]
    # the game drawer on a dark pedestal, with its two sections
    drawer = rows.Drawer("games", "games", (3.00, 1.60, .90), slot=False, sections=("the board", "bot memory"))
    dp = kit.actor("drawer pedestal", (3.00, 1.75, 0)); box("dped", .66, .46, .88 - .003, dp.e, rows._mat("sleeve"), (0, 0, 0), .01)
    peds = [ped, dp]
    # Vienna's notebook and its twin, each on a slanted lectern
    nb = notebook.Notebook(4, "notebook", (0.40, 1.20, .75), plate="1,024 bytes", page=4)
    nb2 = notebook.Notebook(4, "notebook2", (1.30, 1.20, .75), plate="1,024 bytes", page=4)
    lect = []
    for j, c in enumerate(("KS", "9H", "6D")): nb.pin(4, c, PINS[j], frm=tuple(R.KERNEL + Vector((0, 0, .9))), s0=2.0)
    for j, c in enumerate(("KS", "9H", "6D", "AH", "TC", "QD", "7S", "8C", "JH")): nb2.pin(4 - j % 4 if j > 2 else 4, c, TWIN[0] + .1 * j)
    # the comb: a brass bar along y with 20 teeth that point down
    comb = kit.actor("comb", (0, 0, 0)); cm = mats.mat("comb teeth", (.86, .58, .20), 1, .24, emit=(1, .7, .3), es=0); teeth = cm
    box("comb bar", .05, .70, .04, comb.e, mats.BRASS, (0, 0, .08), .006)
    for i in range(20): box("tooth", .012, .012, .08, comb.e, cm, (0, -.33 + i * .66 / 19, 0), .002)
    acc = rows.Accounts("accounts", (1.30, -1.60, 0), leg=.50, lines=_lines(), tags=[str(i + 1) for i in range(7)], scroll="bots.c")
    # the mallet: its pivot is right of the server doll's head; the head comes down onto the doll's top
    mallet = kit.actor("mallet", (-.55, .80, 2.50))
    box("mallet handle", .50, .035, .035, mallet.e, mats.WOOD, (-.25, 0, -.0175), .008)
    box("mallet head", .12, .16, .14, mallet.e, rows._mat("rack"), (-.50, 0, -.07), .02)
    lamp = kit.actor("ack lamp", (-.40, .20, .66)); lathe("ack post", [(.025, -.66), (.025, -.04)], lamp.e, [mats.BRASS], n=12, smooth=False)
    lathe("ack foot", [(1e-4, -.66), (.10, -.66), (.10, -.64), (1e-4, -.63)], lamp.e, [mats.BRASS], n=24, smooth=False); lm = mats.mat("ack", (.05, .3, .1), 0, .2, emit=(.2, 1, .4), es=0); lamp.m = lm
    ball("ack bulb", .05, lamp.e, lm); ring_ = lathe("ack rim", [(.05, -.01), (.065, -.01), (.065, .01), (.05, .01)], lamp.e, [mats.GOLD], n=24, smooth=False); ring_.rotation_euler = (math.pi / 2, 0, 0)
    # the reel of a replay code, the threads of the wave, the plain doll and its name card
    spool = kit.actor("replay code", (0, 0, 0))
    for y in (-.05, .05): lathe("sp side", [(1e-4, 0), (.08, 0), (.08, .008), (1e-4, .008)], spool.e, [mats.BRASS], (0, y, 0), n=24, smooth=False).rotation_euler = (math.pi / 2, 0, 0)
    lathe("sp core", [(.045, -.05), (.045, .05)], spool.e, [R._mat("tape")], n=24, smooth=False).rotation_euler = (math.pi / 2, 0, 0)
    threads = []
    for i in range(6):
        e = kit.actor(f"thread {i}", (0, 0, 0)); lathe("thr", [(.006, 0), (.006, 1.0)], e.e, [R._mat("ribbon")], n=8, smooth=False); threads.append(e)
    plain = kit.figure("request", 0)
    namecard = kit.actor("name card", (0, 0, 0)); box("nc", .30, .004, .14, namecard.e, R._mat("card"), (0, 0, 0), .002)
    text("%Moscow 8", .045, namecard.e, mats.INK, (0, -.004, .07), depth=.001)
    plates = []
    for words, at, size, t0, t1 in (("one small server", (-1.20, -.25, .03), .11, 0, LEN), ("acknowledged", (-.40, -.05, .03), .07, .5, 2.6),
                                     ("kill", (-.55, .80, 2.75), .09, 2.2, 3.2), ("the journal", (2.60, -.95, .03), .10, 0, 7.0), ("the game's end", (.75, -2.30, .03), .08, SET2[0], 12.0),
                                     ("the replay", (1.75, -2.30, .03), .08, SET2[0], 12.0),
                                     ("a game in RAM", (-3.20, -1.30, .03), .10, 0, DROP), ("a game in RAM", (-3.20, -1.30, .03), .10, BACKIN[0] + .3, LEN), ("the C kernel", (.30, -.70, .03), .09, 0, 7.0),
                                     ("dropped from RAM", (-3.20, -1.30, 1.05), .09, DROP, TURN + .3), ("byte for byte", (.85, .90, 1.30), .09, COMB[0], 20.0)):
        a = kit.actor(f"plate {len(plates)} {words}", at); plate(a.e, words, size * 1.6, (0, 0, 0), .4); plates.append((a, t0, t1))
    flyers = [kit.card(c, key=f"b18 fly {c}") for c in GAME[2:6]]


def _lines():
    """The four lines on drawer 1 of the accounts rack, from facts BF150 and BF151."""
    import facts
    F = facts.F; i, rating = [x.strip() for x in F["BF151"].value.split(";")]
    name = F["BF150"].value.split(" to ")[0]
    return [f"id {i[:18]}...", f"name {name}", "bot fusion", f"rating {rating}"]


def pose(t):
    from kit import state, world
    from kit.ease import cl, inc, lerp, outb, seg, sm, smer
    kit.stage(t, show=False, past=False, beads=False, **world.air_kw("machine blue", t))
    G = 1 / (.88 ** 13)
    # ---- the server doll: the mallet kills it at STRIKE, a new one snaps in at NEW
    dead = STRIKE <= t < NEW
    fade = seg(t, STRIKE, STRIKE + .3)
    srv.set(tuple(R.SERVER), 0.0, G * (outb(seg(t, NEW, NEW + .35)) if t >= NEW else 1.0), show=not dead)
    ghost.set(tuple(R.SERVER), 0.0, G, show=dead and fade > 0)
    for o in ghost.e.children_recursive:
        for s in o.material_slots: s.material.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = lerp(1.0, .14, sm(fade))
    sw = sm(seg(t, 1.9, 2.5)) * (1 - sm(seg(t, 2.75, 3.4)))      # the mallet comes in, rises, swings
    up = math.radians(55) * (1 - inc(seg(t, 2.35, STRIKE))) if t < 2.9 else math.radians(55) * sm(seg(t, 2.9, 3.3))
    mallet.put(rot=(0, -up, 0), s=max(sw, 1e-3), show=sw > .01)
    blink = max([math.exp(-(t - (m + .4)) * 9) if t >= m + .4 else 0 for m in MOVES] + [0])
    lamp.put(show=not dead); lamp.m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = .2 + 8 * blink
    # ---- the kernel doll and its punch, the tape
    kern.put(tuple(R.KERNEL), s=1.6)
    punch.put(R.PUNCH, (0, 0, 0), R.PUNCH_S)
    hits = [m + .4 for m in MOVES] + list(PINS)
    n = 2 + sum(sm(seg(t, h, h + .3)) for h in hits)
    if t >= WIND[0]: n = 2 + len(MOVES) - (2 + len(MOVES)) * sm(seg(t, *WIND)) + sum(sm(seg(t, h, h + .3)) for h in PINS)
    punch.hit(max([cl(1 - abs(t - h) / .15) for h in hits] + [0]))
    tape.run(n)
    reel.put(); reel.e.rotation_euler = (0, -n * .8, 0)
    # ---- the game table: its cards and its shells
    played = 2 + sum(seg(t, m + .35, m + .5) for m in MOVES)
    if t >= STRIKE: played = 0 if t < BACK[0] else 6 * seg(t, BACK[0] + .1, BACK[1])
    gone = DROP <= t < BACKIN[0] + .3
    table.put(s=1.0 if not (STRIKE + .3 <= t < BACK[0]) and not gone else 1e-3, show=not ((STRIKE + .3 <= t < BACK[0]) or gone))
    table.show(min(played, 6))
    for j, d in enumerate(shells):
        a = math.radians((-68, 0, 68)[j]); p = R.TABLE + Vector((1.0 * math.sin(a), 1.0 * math.cos(a), 0))
        on = not ((STRIKE + .3 <= t < BACK[0]) or gone)
        d.put(tuple(p), math.degrees(a + math.pi), show=on); d.light(1.0)
    for j, m in enumerate(MOVES):                                    # each move: a card from the kernel doll's hands to the table
        f = flyers[j]
        if m - .05 <= t < m + .5:
            u = seg(t, m, m + .45); a = R.KERNEL + Vector((0, 0, .9)); b = table.spot(2 + j) + Vector((0, 0, .01))
            p = a.lerp(b, sm(u)) + Vector((0, 0, 1.2 * 4 * sm(u) * (1 - sm(u))))
            kit.face(f, p, (0, 0, 0), .5)
    # the tape runs back: a light runs along the records to the punch and a card comes back for each one
    if BACK[0] <= t < BACK[1] + .2:
        u = seg(t, *BACK); i = int(6 * u)
        tape.run(6, None)
    # ---- the replay: the tape winds on a reel, a small reel rolls to the second kernel doll, the second table, the threads
    spool_on = WIND[0] + .6 <= t < SET2[1]
    if spool_on:
        x = sm(seg(t, *ROLL)); a = R.REEL + Vector((0, -.35, -.14)); b = Vector((2.55, -1.30, .08))
        spool.put(a.lerp(b, x), (0, -x * 9, 0), outb(seg(t, WIND[0] + .6, WIND[1])) * (1 - sm(seg(t, SET2[0] + .3, SET2[1]))), True)
    else: spool.put(show=False)
    k2 = outb(seg(t, WIND[0] + .3, WIND[0] + 1.0)) * (1 - sm(seg(t, 11.8, 12.3)))
    kern2.put((2.75, -1.05, 0), s=max(1.6 * k2, 1e-3), show=k2 > .01)
    t2 = outb(seg(t, *SET2)) * (1 - sm(seg(t, 11.8, 12.3)))
    table2.put(s=max(t2, 1e-3), show=t2 > .01); table2.show(6 * seg(t, SET2[1], SET2[1] + .5) if t2 > .999 else 0)
    t1 = outb(seg(t, WIND[0], WIND[0] + .6)) * (1 - sm(seg(t, 11.8, 12.3)))
    table1.put(s=max(t1, 1e-3), show=t1 > .01); table1.show(6 if t1 > .999 else 0)            # the cards show when the table stands
    ex = .6 * outb(seg(t, WIND[0], WIND[0] + .6)) * (1 - sm(seg(t, 11.8, 12.3)))      # the first table's end board slides in as table A
    for i, th in enumerate(threads):
        u = seg(t, WAVE[0] + .15 * i, WAVE[0] + .15 * i + .4)
        if u <= 0 or t > 12.0: th.put(show=False); continue
        a = table1.spot(i); b = table2.spot(i)
        d = b - a; L = d.length
        th.put(a, d.to_track_quat("Z", "Y").to_euler(), (1, 1, max(L * sm(u), 1e-3)), True)
    # ---- the notebook, the drawer, the twin, the comb
    nb.pose(t, close=sm(seg(t, CLOSE, CLOSE + .35)) * (1 - sm(seg(t, BACKIN[1], BACKIN[1] + .35))))
    din = sm(seg(t, *INTO)); dout = sm(seg(t, *BACKIN))
    open_ = sm(seg(t, INTO[0] - .4, INTO[0] - .05)) * (1 - sm(seg(t, SHUT, SHUT + R.SLIDE))) + sm(seg(t, TURN, TURN + R.SLIDE)) * (1 - sm(seg(t, BACKIN[1] + .1, BACKIN[1] + .45)))
    drawer.put(); drawer.out(open_)
    inside = din * (1 - dout)
    if inside > 0:
        home = Vector((.40, 1.20, .75)); slot = drawer.e.matrix_basis @ Vector((.12, .14 - R.OUT * open_, .06))
        p = home.lerp(slot, inside) + Vector((0, 0, .5 * 4 * inside * (1 - inside)))
        nb.body.location = p - home; s = lerp(1, .32, inside); nb.body.scale = (s, s, s)          # the book flies; its music stand stays
        state.vis(nb.body, not (din >= 1 and dout <= 0 and open_ < .05))
    nb2.pose(t, show=t >= TWIN[0] - .3)
    if t >= TWIN[0] - .3: nb2.e.scale = (max(outb(seg(t, TWIN[0] - .3, TWIN[0])), 1e-3),) * 3
    cu = seg(t, *COMB)
    if 0 < cu < 1 or (t >= COMB[0] and t < COMB[1] + .2):
        comb.put(Vector((lerp(-.15, 1.85, sm(cu)), 1.20, 1.02)), show=True)
    else: comb.put(show=False)
    teeth.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 6 * math.sin(math.pi * cu) if 0 < cu < 1 else 0
    # ---- the accounts rack
    acc.pose(t, rise=sm(seg(t, RISE, RISE + .7)), dolls=7 * seg(t, *DOLLS), unroll=seg(t, *SCROLL), card=seg(t, *CARD1))
    if NAME[0] <= t < NAME[2] + .4:
        plain.put(Vector((2.55, -1.75, 0)), (0, 0, math.radians(90)), 2.0)
        a = Vector((2.45, -1.80, .75)); b = acc.doll_at(6) + Vector((.05, -.20, .05))
        u = seg(t, NAME[0], NAME[1]); v = seg(t, NAME[1], NAME[2])
        p = a.lerp(b, sm(u)) + Vector((0, 0, .3 * 4 * u * (1 - u)))
        if t >= NAME[1]: p = b.lerp(a, outb(v) * .8) + Vector((0, 0, .25 * math.sin(math.pi * v)))
        namecard.put(p, (0, 0, math.radians(-20) + .4 * math.sin(math.pi * v)), 1.0, True)
    else:
        plain.put(show=False); namecard.put(show=False)
    for a, t0, t1 in plates: a.put(show=t0 <= t < t1)
    for a in lect + peds: a.put()
