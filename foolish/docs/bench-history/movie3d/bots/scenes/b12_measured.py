"""B12 Measured, and live (STORYBOARD_BOTS.md 1401-1431, BP-F). Times, words and camera: story.scene("B12"); numbers: facts.py.

The result board: seven wires for the table sizes 2 to 8, a gold zero line, one gold bead on each wire. Each bead slides down to its
mean place difference (BF65, Moscow minus St. Petersburg; 1 place = PER m) and a brass bracket opens to its 95% interval (BF66, the
half width). Under each wire a small black plaque prints the row plate ("2: -0.164"). Then two plain clocks in front of the two dolls
sweep the time of one move (BF70; DEG_MS degrees a millisecond), the five dropped variants get crosses of red tape on their shelf,
and Moscow's km post turns to the camera ("0 km") while its two stars glow up.

All parts are made in build(); pose(t) is a pure function of t. Flat parts sit GAP over the surface under them (no coplanar faces)."""
import math

from mathutils import Vector

ID = "B12"
PER = 4.0                       # board metres for one place (the sheet: -0.164 is 0.66 m below the line)
DEG_MS = 30.0                   # the clock arc: degrees for one millisecond
SWEEP = 1.2                     # both clock hands sweep in this time
GAP = .006                      # a flat part on the board sits this far in front of its face (the camera is far: cards.FAR_GAP)
# the result board, in the frame of the tilted panel: x across, z up its face, the face looks to -y
BOARD_AT, BOARD_Z, TILT = (1.50, .40), .30, math.radians(12)
BW, BH, BD = 3.20, 1.90, .05    # width, height, depth of the panel
Z0 = 1.20                       # the zero line over the panel foot
WIRE_DX, WIRE_Y = .40, -.10     # the wires stand 0.40 apart, 0.10 in front of the panel middle
WIRE_LO, WIRE_HI = .40, 1.62    # the wire ends over the panel foot
BEAD_R = .07
ROW_Z = (.27, .09)              # the plaque rows: even wires (2, 4, 6, 8) on the upper row, odd wires on the lower row
# the dolls (scale 1: a doll of 2.20 on a plinth of radius 1.40; St. Petersburg at 0.7, further back, so that the two plinths stay apart)
MOSCOW, MOSCOW_YAW, MOSCOW_S = (-2.40, .90), 14.0, .78      # drawn smaller than the sheet (1.0): the 17.0 s camera (distance 5.0) cuts a full-size doll
PETER, PETER_YAW, PETER_S = (-4.75, 1.50), 20.0, .70
CLOCKS = ((-4.15, -.85), (-2.75, -.85))    # St. Petersburg's clock, Moscow's clock
# the shelf of the dropped variants
SHELF_AT, SHELF_TOP, SHELF_W, SHELF_D = (1.90, -1.20), .25, 3.00, .64
TOY_DX, TOY_S = .60, 1.7        # the toys are drawn 0.20 and shown at TOY_S
SIGN = .20


class Stage:
    pass


def _board(kit, cd, mats, S):
    """The result board: legs, the tilted panel, the zero line, the wires with their mounts, labels, beads, brackets and plaques."""
    from kit import state
    from kit.mesh import box, empty, text
    S.board_a = kit.actor("result_board", (*BOARD_AT, 0)); root = S.board_a.e
    lacq = cd.lac("#1E1012", .3, .8); brass = mats.BRASS
    for sx in (-1, 1):
        cd.cyl(f"board foot {sx}", .10, .03, root, brass, (sx * 1.30, 0, 0))
        cd.rod(f"board leg {sx}", (sx * 1.30, 0, .02), (sx * 1.30, 0, BOARD_Z + .03), .025, root, brass)
    P = S.panel = empty("result panel", root); P.location = (0, 0, BOARD_Z); P.rotation_euler = (-TILT, 0, 0)
    box("result panel body", BW, BD, BH, P, lacq, (0, 0, 0), .01)          # box(): centred in x and y, its foot at z
    box("result panel rim", BW + .06, .036, BH + .06, P, mats.GOLD, (0, .012, -.03), .008)        # its back is .005 behind the panel back
    front = -BD / 2
    box("zero line", BW - .30, .006, .018, P, mats.GOLD, (0, front - GAP - .003, Z0 - .009), 0)
    S.beads, S.brackets, S.plaques, S.val = [], [], [], []
    import facts
    for i, n in enumerate(range(2, 9)):
        x = (i - 3) * WIRE_DX
        for z in (WIRE_LO, WIRE_HI):    # the mounts go into the panel by 0.005, the wire ends go into the mounts
            box(f"wire {n} mount {z}", .035, (-front - WIRE_Y) + .005, .035, P, brass, (x, (front + WIRE_Y) / 2 - .0025, z - .0175), .004)
        cd.rod(f"wire {n} rod", (x, WIRE_Y, WIRE_LO), (x, WIRE_Y, WIRE_HI), .006, P, mats.BRASS)
        t = text(str(n), .20, P, mats.LABEL, (x, front - GAP - .02, BH - .14), depth=.01); state.LABELS.append((t, str(n), P))
        kit.name(f"wire {n}", t)
        S.beads.append(kit.ball(f"wire {n} bead", BEAD_R, P, cd.glow("#E2B33C", 1.2), (x, WIRE_Y, Z0)))
        # the bracket: a flat brass bar right of the wire, flat on the face, with a tick at each end that points to the wire
        br = empty(f"wire {n} bracket", P); br.location = (x + .11, front - GAP - .003, Z0)
        bar = box(f"wire {n} bracket bar", .014, .006, 1.0, br, brass, (0, 0, 0), 0)
        lo = box(f"wire {n} tick lo", .06, .006, .014, br, brass, (-.03, -.007, 0), 0)        # in front of the bar, not overlapping it in depth: no shared face
        hi = box(f"wire {n} tick hi", .06, .006, .014, br, brass, (-.03, -.007, 0), 0)
        S.brackets.append((state.hidden(br), bar, lo, hi))
        S.val.append((facts.F[f"BF65.{n}"].value, facts.F[f"BF66.{n}"].value))
        # the plaque of the row plate "n: value": an ink plaque flat on the face, its words on it
        words = next(p.text for p in kit.s.plates if p.obj == f"wire {n}")
        pq = state.hidden(empty(f"wire {n} plaque", P)); pq.location = (x, front - GAP - .004, ROW_Z[i % 2])
        box(f"wire {n} plaque ink", .74, .008, .17, pq, mats.INK, (0, 0, -.085), .004)
        w = text(words, .135, pq, mats.LABEL, (0, -.004 - .008, -.01), depth=.004); state.LABELS.append((w, words, pq))
        S.plaques.append(pq)
    return root


def _toy(kit, cd, mats, k, parent):
    """The toy k of the shelf, its foot at z 0 of parent: a second top, a wedge, half a toy table, a large top, two thin bands."""
    from kit.mesh import lathe
    wood, red, cream = cd.wood("#8A5A34"), cd.lac("#B8322A"), cd.lac("#F3E2BD")
    if k in (0, 3):
        s = 1.0 if k == 0 else 1.2
        prof = [(1e-4, 0), (.06 * s, .07 * s), (.09 * s, .10 * s), (.07 * s, .13 * s), (.016 * s, .14 * s), (.016 * s, .20 * s), (1e-4, .20 * s)]
        lathe(f"toy {k} top", prof, parent, [red if k == 0 else cream], (0, 0, 0), n=32)
    elif k == 1:
        cd.slab("toy 1 wedge", [(-.10, 0), (.10, 0), (-.10, .14)], -.06, .06, parent, wood, (0, 0, 0), bev=.004)
    elif k == 2:
        semi = [(.10 * math.cos(a), .10 * math.sin(a)) for a in (math.pi * j / 16 for j in range(17))]
        cd.slab("toy 2 half table", semi, -.018, 0, parent, wood, (0, 0, .16), rot=(-math.pi / 2, 0, 0), bev=.002)
        cd.cyl("toy 2 leg", .012, .162, parent, wood, (0, .03, .002))         # into the top and the foot, never flush with them
        cd.cyl("toy 2 foot", .05, .012, parent, wood, (0, .03, 0))
    else:
        for j, dx in enumerate((-.05, .05)):
            cd.torus(f"toy 4 band {j}", .07, .008, parent, mats.BRASS if j else cream, (dx, 0, .07 + .008), rz=None).rotation_euler = (math.pi / 2, 0, math.pi / 2)


def _shelf(kit, cd, mats, S):
    from kit import state
    from kit.mesh import box, empty
    S.shelf_a = kit.actor("dropped_shelf", (*SHELF_AT, 0)); root = S.shelf_a.e
    wood = cd.wood("#5A3A22")
    box("shelf board", SHELF_W, SHELF_D, .04, root, wood, (0, 0, SHELF_TOP - .04), .006)
    for sx in (-1, 1):
        for sy in (-1, 1): cd.cyl(f"shelf leg {sx} {sy}", .018, SHELF_TOP - .04 + .002, root, mats.BRASS, (sx * (SHELF_W / 2 - .08), sy * (SHELF_D / 2 - .05), 0))
    S.tapes = []
    tape = cd.lac("#D01F2E", .5, .2)
    for k in range(5):
        x = (k - 2) * TOY_DX
        e = empty(f"toy {k}", root); e.location = (x, .14, SHELF_TOP + .003); e.scale = (TOY_S,) * 3; _toy(kit, cd, mats, k, e)
        kit.name(f"drop{k + 1}", e)
        # the cross of tape lies FLAT on the shelf in front of its toy (F5: a standing cross hid the toy). Two strips cross at 90 degrees, the
        # upper one .006 over the lower, so that they never share a plane; the whole cross stays .006 over the board.
        t = state.hidden(empty(f"toy {k} tape", root)); t.location = (x, -.15, SHELF_TOP + .006)
        L = .32
        for j, sgn in enumerate((-1, 1)):
            s = box(f"toy {k} tape {j}", L, .045, .004, t, tape, (0, 0, .006 * j), 0); s.rotation_euler = (0, 0, sgn * math.radians(45))
        S.tapes.append(t)
    return root


def build(k):
    global kit, S
    kit = k; S = Stage()
    import importlib
    from kit import fusion, mats, road, state, timeline  # noqa: F401
    cd = importlib.import_module("kit.citydolls")
    S.mk = kit.s.marks
    S.fusion = kit.actor("fusion", (*MOSCOW, 0), centre=(0, 0, 1.0))       # the camera target "fusion": Moscow's chest
    S.moscow = cd.make(7, scale=MOSCOW_S, parent=S.fusion.e); S.peter = cd.make(6, scale=PETER_S)
    S.board = _board(kit, cd, mats, S)
    S.shelf = _shelf(kit, cd, mats, S)
    S.clocks = [timeline.Clock2(10.0, ms, at, key=f"b12 clock {j}") for j, (ms, at) in enumerate(zip((facts_v("BF70.octogen"), facts_v("BF70.fusion")), CLOCKS))]
    a = math.radians(MOSCOW_YAW); px, py = road.POST_AT
    loc = (MOSCOW[0] + px * math.cos(a) - py * math.sin(a), MOSCOW[1] + px * math.sin(a) + py * math.cos(a), cd.PH + cd.LIFT)
    words = next(p.text for p in kit.s.plates if p.obj == "post fusion")
    S.post = road.Post("post fusion", loc, a, 1.0, words); kit.name("post fusion", S.post.e)
    kit.own_plates("wire ", "drop", "result_board", "dropped_shelf", "post fusion", "fusion")      # "fusion": no plate of B07 on the plinth
    P = {p.obj: p for p in kit.s.plates}
    bx, by = BOARD_AT; sx, sy = SHELF_AT
    rows = [("result_board", P["result_board"].text, Vector((bx, by - .35, .14)), P["result_board"].t, 9.0, SIGN),
            ("dropped_shelf", P["dropped_shelf"].text, Vector((sx - SHELF_W / 2 - .30, sy - .30, .45)), P["dropped_shelf"].t, 13.9, SIGN)]
    for j in range(5):
        p = P[f"drop{j + 1}"]
        rows.append((f"drop{j + 1}", p.text, Vector((sx + (j - 2) * TOY_DX, sy - .05, 1.14 if j % 2 else .84)), p.t, 13.9, .20))
    S.signs = fusion.Signs(kit, rows)


def facts_v(key):
    import facts
    return facts.F[key].value


def pose(t):
    mk = S.mk
    sm, seg, outb = kit.sm, kit.seg, kit.outb
    kit.stage(t, show=False, past=False, light=dict(color=(1, .35, .19)))
    for a in (S.fusion, S.board_a, S.shelf_a): a.put()
    S.moscow.put((0, 0, 0), MOSCOW_YAW, t)
    S.peter.put((*PETER, 0), PETER_YAW, t)
    # 0.8 to 6.6: each bead slides from the zero line to its mean place (outb), then its bracket opens to the interval.
    for i, (b, (br, bar, lo, hi), pq, (v, hw)) in enumerate(zip(S.beads, S.brackets, S.plaques, S.val)):
        t0 = mk["beads"] + i * mk["bead_gap"]
        u = outb(seg(t, t0, t0 + mk["bead_fall"]))
        z = Z0 + v * PER * u
        b.location.z = z
        o = sm(seg(t, t0 + mk["bead_fall"], t0 + mk["bead_fall"] + .3)) * hw * PER
        kit.vis(br, o > 1e-3)
        if o > 1e-3:
            br.location.z = z
            bar.scale = (1, 1, 2 * o + .014); bar.location.z = -o - .007; lo.location.z = -o - .007; hi.location.z = o - .007
        kit.grow(pq, outb(seg(t, t0 + mk["bead_fall"], t0 + mk["bead_fall"] + .3)) * (1 - sm(seg(t, 9.0, 9.3))))      # they go with the board beat
    # 9.4: both clock hands sweep their arcs in the same SWEEP s; the grey arc of Clock2 is not used.
    for c in S.clocks:
        u = sm(seg(t, mk["clocks"], mk["clocks"] + SWEEP))
        c.hand.rotation_euler = (0, 0, -math.radians(300 * c.f * u))
        c.gold.data.bevel_factor_end = max(u, 1e-3); kit.vis(c.gold, u > 1e-3); kit.vis(c.grey, False)
        kit.grow(c.e, 1.0)
    # 11.6: the crosses of tape, 0.3 s apart.
    for j, tp in enumerate(S.tapes):
        t0 = mk["tape"] + j * mk["tape_gap"]
        kit.grow(tp, outb(seg(t, t0, t0 + .25)))
    # 14.4: the km post turns to the camera; 14.6: the stars glow up.
    S.post.put()
    S.post.aim(seg(t, mk["post"], mk["post"] + .8), kit.keyed(t))
    g = sm(seg(t, mk["stars"], mk["stars"] + 1.4))
    S.moscow.lamps(1 + 5.0 * g)          # the stars glow up to six times their rest strength
    S.signs.show(t)
