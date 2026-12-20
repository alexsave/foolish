"""S20, what happens later: the slow work after the answer has left, in the round room at the post CPU 1.
The flusher cuts a length of tape and feeds it to the drum, the job worker rolls a film reel in, the lights go out, and the server comes back
from the tape: the tape runs back, then forward through the seed, and the tables return to the shelf. A half-written record is cut off.
The tape is not synced to the disk: a disc turns under glass, and a thin line from the tape to it stays dark. A copy of the drum goes to the chest."""
import math

import numpy as np
from mathutils import Vector

from kit import state

ID = "S20"
DRUM = (.56, .46)                       # kit/room.py: the drum
COIL = (.25, -.55)                      # where the flusher stands to cut
FEED = (.56, -.02)                       # where the flusher stands to feed the drum
DISC = (-1.0, -1.15)                   # the well with the disc
REC_AT, REC_TURN = (.04, -1.14), -.1      # the record on the tape: its middle and the turn of its length
G = {}


def build(k):
    global KEYS, bg, bg0, kit, R, strip, glasses, icons, reel, wheel, blade, rec, rec_blocks, disc, well, line, copy, flash
    import bpy; bg = bpy.data.worlds["w"].node_tree.nodes["Background"].inputs["Strength"]; bg0 = bg.default_value
    kit = k; KEYS = [(x[0], x[1], x[2], x[3] * 1.28, x[4], x[5]) if x[4] == "drum" else tuple(x) for x in k.s.keys]
    R = kit.room("all"); R.plates(kit); mats, mesh = kit.mats, kit.mesh; Z = R.Z
    R.drum.mid = Vector((0, 0, .75)); R.drum.tag.location = (-.42, -.15, 0)      # the camera looks higher at the drum, and the plate leaves the place of the flusher
    state.NAMED["ring"].location = (.4, .0, R.BED)                              # the top view looks a little toward the shelf
    from kit import organ as org
    # ---- the length of tape that the flusher cuts
    strip = kit.actor("strip", (0, 0, 0), centre=(0, 0, 0)); mesh.box("strip_b", .30, .085, .008, strip.e, mats.CREAM, (0, 0, 0), .002)
    for i in range(7): mesh.box("sh", .02, .02, .004, strip.e, mats.INK, (-.12 + i * .04, 0, .008), 0)
    strip.label, strip.lsize, strip.plate_at = "moves from the tape", .07, (0, -.12, 0)
    # ---- the hourglass, the medal and the scale: the three reasons to write to SQLite
    icons = []
    h = kit.actor("hourglass", (0, 0, 0), centre=(0, 0, .15)); gm = kit.glass("hg glass", color=(.8, .9, 1), alpha=.3)
    mesh.lathe("hg1", [(1e-4, .02), (.09, .02), (.025, .14), (.09, .26), (1e-4, .26)], h.e, [gm], n=28)
    mesh.lathe("hs", [(1e-4, .02), (.05, .02), (.012, .10)], h.e, [mats.GOLD], n=20)
    for z in (.015, .265): mesh.lathe("hp", [(1e-4, 0), (.12, 0), (.12, .018), (1e-4, .018)], h.e, [mats.GOLD], (0, 0, z), 28)
    h.label, h.lsize, h.plate_at = "10 minutes", .075, (0, -.16, -.02)
    icons.append(h)
    m = kit.actor("medal", (0, 0, 0), centre=(0, 0, .15))
    mesh.lathe("md", [(1e-4, .12), (.10, .12), (.11, .13), (.11, .15), (.10, .165), (1e-4, .165)], m.e, [mats.GOLD], (0, 0, 0), 36).rotation_euler = (math.pi / 2, 0, 0)
    mesh.text("1", .12, m.e, mats.INK, (0, -.02, .15), (math.pi / 2, 0, 0), depth=.01)
    mesh.box("rib", .06, .01, .12, m.e, mats.RED, (0, 0, .24), .003); mesh.box("rib2", .06, .01, .12, m.e, mats.RED, (0, 0, .24), .003).rotation_euler = (0, .5, 0)
    m.label, m.lsize, m.plate_at = "rated game end", .075, (0, -.16, -.02)
    icons.append(m)
    s = kit.actor("scale", (0, 0, 0), centre=(0, 0, .15))
    mesh.lathe("sp", [(.07, 0), (.07, .02), (.015, .04), (.015, .25), (1e-4, .27)], s.e, [mats.GOLD], n=20)
    mesh.box("sb", .36, .02, .02, s.e, mats.GOLD, (0, 0, .26), .004)
    for x in (-.17, .17):
        mesh.lathe("pan", [(1e-4, 0), (.07, .025), (.075, .03)], s.e, [mats.GOLD], (x, 0, .12), 20)
        for sx in (-.045, .045): mesh.box("ch", .004, .004, .14, s.e, mats.GOLD, (x + sx, 0, .125), 0).rotation_euler = (0, -sx * 1.5, 0)
    s.label, s.lsize, s.plate_at = "256 KiB for one game", .075, (0, -.2, -.02)
    icons.append(s)
    # ---- the film reel of the job worker: two discs with holes, a core, and a wind of film
    reel = kit.actor("reel", (0, 0, 0), centre=(0, 0, .13)); wheel = mesh.empty("reel_w", reel.e); wheel.location = (0, 0, .13)
    for y in (-.05, .05): mesh.lathe("rd", [(1e-4, 0), (.13, 0), (.13, .008), (1e-4, .008)], wheel, [mats.GOLD], (0, y, 0), 36).rotation_euler = (math.pi / 2, 0, 0)
    mesh.lathe("rc", [(.075, -.05), (.075, .05)], wheel, [mats.INK], (0, 0, 0), 28).rotation_euler = (math.pi / 2, 0, 0)
    for i in range(5):
        a = i / 5 * math.tau; mesh.lathe("rh", [(1e-4, -.052), (.022, -.052), (.022, .052)], wheel, [mats.INK], (math.sin(a) * .1, 0, math.cos(a) * .1), 12).rotation_euler = (math.pi / 2, 0, 0)
    mesh.lathe("rf", [(.02, -.06), (.02, .06)], wheel, [mats.RED], (0, 0, 0), 12).rotation_euler = (math.pi / 2, 0, 0)
    reel.label, reel.lsize, reel.plate_at = "replay of a finished game", .07, (0, -.25, 0)
    # ---- the record that is not whole: a paper strip with brass blocks, and the empty place of the first one
    rec = kit.actor("cut_record", (0, 0, 0), centre=(0, 0, .05)); mesh.box("rec_p", .98, .13, .008, rec.e, mats.CREAM, (0, 0, 0), .002)
    items = [(-.43 + i * .077, 0, .008, .062, .09, .05, 0) for i in range(1, 12)]
    mesh.obj("rec_blocks", org.boxes("rec_blocks", items, [mats.BRASS]), rec.e)
    mesh.box("rec_gap", .062, .09, .004, rec.e, mats.INK, (-.43, 0, .008), 0)
    mesh.text("J", .07, rec.e, mats.LABEL, (-.43, 0, .026), (0, 0, 0), depth=.004)
    rec.label, rec.lsize, rec.plate_at = "half-written record", .07, (0, -.16, 0)
    blade = kit.actor("blade", (0, 0, 0), centre=(0, 0, .2)); mesh.box("bl", .05, .30, .20, blade.e, mats.STEEL, (0, 0, 0), .006); mesh.box("bh", .12, .34, .06, blade.e, mats.GOLD, (0, 0, .20), .01)
    # ---- the disc under glass, and the dark line from the tape
    well = kit.actor("well", (DISC[0], DISC[1], Z), centre=(0, 0, .05)); mesh.lathe("wl", [(1e-4, .004), (.50, .004), (.50, .0)], well.e, [mats.INK], n=48)
    disc = mesh.empty("disc_r", well.e); disc.location = (0, 0, .02)
    mesh.lathe("dsk", [(1e-4, .02), (.38, .02), (.38, 0), (1e-4, 0)], disc, [mats.STEEL], n=48)
    for r in (.12, .20, .28, .35): mesh.ring("dt", r, .004, disc, mats.GOLD, (0, 0, .022), n=48)
    mesh.box("dm", .70, .02, .01, disc, mats.GOLD, (0, 0, .024), .002); mesh.lathe("dh", [(1e-4, .02), (.05, .02), (.05, .035), (1e-4, .035)], disc, [mats.INK], n=16)
    mesh.lathe("wg", [(1e-4, .06), (.50, .06), (.50, .056), (1e-4, .056)], well.e, [kit.glass("floor glass", color=(.7, .85, 1), alpha=.16)], n=48)
    mesh.ring("wr", .51, .02, well.e, mats.GOLD, (0, 0, .03), n=48)
    kit.name("disc", well); well.label, well.lsize, well.plate_at = "disk", .09, (0, -.62, .03)
    line = kit.actor("dark_line", (0, 0, Z), centre=(0, 0, 0))
    a = Vector((-.06, -1.15)); b = Vector((DISC[0] + .52, DISC[1])); d = b - a
    for off, m, w in ((0, mats.INK, .045), (-.03, mats.GOLD, .008), (.03, mats.GOLD, .008)):          # an empty gutter: dark, with dull gold edges
        c = Vector((-d.y, d.x)).normalized() * off; ln = mesh.box("dl", w, d.length, .012, line.e, m, ((a.x + b.x) / 2 + c.x, (a.y + b.y) / 2 + c.y, .01), .002); ln.rotation_euler = (0, 0, math.atan2(-d.x, d.y))
    line.label, line.lsize, line.plate_at = "not synced on every move", .08, (-.55, -1.55, .02)
    # ---- the copy of the drum: clear glass, one half of its size
    copy = kit.actor("drum_copy", (0, 0, 0), centre=(0, 0, .2)); cg = kit.glass("copy glass2", color=(.5, .8, 1), alpha=.35)
    for i in range(3): mesh.lathe("cd", [(1e-4, 0), (.27, 0), (.30, .025), (.30, .20), (.27, .225), (1e-4, .225)], copy.e, [cg], (0, 0, i * .25), 40)
    copy.label, copy.lsize, copy.plate_at = "copy of the data", .09, (0, -.4, 0)
    flash = state.hidden(mesh.ring("copy_ring", .34, .01, copy.e, mats.GLOWB, (0, 0, .1), n=40))


def sm(x, a, b): return kit.sm(kit.seg(x, a, b))
def lerp3(p, q, u): return Vector(p).lerp(Vector(q), u)


def walk(t, pts):
    """A figure on a path: pts is [(time, x, y)]. Returns (x, y, heading_x, heading_y, moving)."""
    if t <= pts[0][0]: return pts[0][1], pts[0][2], 0, 0, False
    for (t0, x0, y0), (t1, x1, y1) in zip(pts, pts[1:]):
        if t < t1:
            u = kit.smer(kit.seg(t, t0, t1)); return x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, x1 - x0, y1 - y0, (x1, y1) != (x0, y0)
    return pts[-1][1], pts[-1][2], 0, 0, False


def put_fig(fig, x, y, h, moving, t, rest_rot, s=1.6, lift=0.0, show=True):
    """A thread of the crew at (x, y). It turns to its heading while it moves, and bobs."""
    z = R.Z + .02 + (.025 * abs(math.sin(t * 9)) if moving else 0) + lift
    yaw = rest_rot.z if not moving else math.atan2(h[0], -h[1])
    fig.put((x, y, z), (0, 0, yaw), s=s, show=show)


def dark_gain(t, row):
    """The lights go out at marks lights_out and come back at lights_on."""
    mk = row.marks; return 1.0 - sm(t, mk["lights_out"] - .05, mk["lights_out"] + .12) + sm(t, mk["lights_on"], mk["lights_on"] + .25) * 0
    # (the second term is below)


def lights(t, row):
    mk = row.marks
    down = kit.sm(kit.seg(t, mk["lights_out"] - .05, mk["lights_out"] + .12)); up = kit.sm(kit.seg(t, mk["lights_on"], mk["lights_on"] + .3))
    return 1.0 - down * (1 - up)


def pose(t):
    row = kit.s; seg, outb, lerp = kit.seg, kit.outb, kit.lerp; mk = row.marks; sm_ = sm
    if "plates" not in G: G["plates"] = {a: list(a.plates) for a in state.ACTORS.values()}
    g = lights(t, row); dark = g < .5
    for a, p in G["plates"].items(): a.plates = p if g > .9 else []
    lt = dict(key=g, rim=g, cool=g, fill=g, sheen=g)
    kit.stage(t, show=False, past=False, gain=g, light=lt)
    R.room.lamp.data.energy = R.room.lamp_rest * g
    bg.default_value = bg0 * g                                                  # the sky lights the room too: it goes out with the lamp
    cam = kit.keyed(t, KEYS); az = cam[0]; kit.look(*cam)
    gone = t >= mk["lights_out"] + .1 and t < mk["lights_on"] + 7.0        # the threads and the tables are gone from the dark on
    back = {n: mk["lights_on"] + 5.9 + .25 * i for i, n in enumerate(("job_worker", "worker1", "checkpointer", "flusher"))}
    tab = lambda i: mk["tape_forward"] + .35 + i * .18          # the time when table i comes back
    kept_back = t >= tab(R.KEPT) + .2
    R.show(t, az=az, after=kept_back, skip=("flusher", "job_worker", "worker1", "checkpointer"))
    R.shelf.fill(lambda i: 1.0 if t < mk["lights_out"] + .1 else outb(seg(t, tab(i), tab(i) + .4)) if t > mk["tape_forward"] else 0.0)
    state.vis(R.shelf.ace, kept_back or t < mk["lights_out"] + .1)
    if dark:
        for x in (R.loop.glow,): state.vis(x, False)

    # ---- the crew
    fl, jw, w1, ck = R.flusher, R.job_worker, R.worker1, R.checkpointer
    def crew(fig, rest, t_back):
        here = t < mk["lights_out"] + .1 or t >= t_back
        return here
    for fig, key in ((w1, "worker1"), (ck, "checkpointer")):
        x, y = fig.loc.x, fig.loc.y; on = t < mk["lights_out"] + .1 or t >= back[key]
        grow = 1.0 if t < mk["lights_out"] + .1 else outb(seg(t, back[key], back[key] + .4))
        fig.put((x, y, R.Z + .02), s=1.6 * max(grow, 1e-3), show=on and grow > .01)
        if hasattr(fig, "halo"): state.vis(fig.halo, False)
    # the flusher: home, the coil, the drum, home
    home = (fl.loc.x, fl.loc.y)
    pts = [(0.2, *home), (1.0, *COIL), (1.9, *COIL), (4.2, *FEED), (7.2, *FEED), (8.8, *home)]
    x, y, hx, hy, mv = walk(t, pts)
    on_f = t < mk["lights_out"] + .1 or t >= back["flusher"]
    grow_f = 1.0 if t < mk["lights_out"] + .1 else outb(seg(t, back["flusher"], back["flusher"] + .4))
    if t < mk["lights_out"] + .1 or t >= back["flusher"]: put_fig(fl, x if t < 15 else home[0], y if t < 15 else home[1], (hx, hy), mv and t < 15, t, fl.rot, 1.6 * max(grow_f, 1e-3), show=on_f and grow_f > .01)
    else: fl.put(show=False)
    if t >= back["flusher"]: fl.put((home[0], home[1], R.Z + .02), fl.rot, 1.6 * max(grow_f, 1e-3), show=grow_f > .01)
    # the length of tape: grows out of the coil, is cut, is carried, and goes into the drum
    sx = lerp(0.0, 1.0, sm_(t, 1.0, 1.8)); fp = Vector((x, y, 0))
    hand = Vector((fp.x - .08, fp.y - .02, R.Z + .52))
    p0 = Vector((.04, -.36, R.Z + .20)); top = Vector((DRUM[0], DRUM[1], R.Z + 1.06))
    feed = seg(t, mk["tape_in"] - 1.6, mk["tape_in"] - .1)
    if t < 1.8: pos = p0.lerp(hand, sm_(t, 1.0, 1.8))
    else: pos = hand.lerp(top + Vector((0, 0, .45)), min(1.0, 2 * feed)) if feed < .5 else top + Vector((0, 0, .45 - .45 * 2 * (feed - .5)))
    ss = max(sx, 1e-3) * (1 - (sm_(feed, .8, 1.0)))
    strip.put(pos, (0, 0, math.radians(20) + (math.pi / 2) * min(1.0, 2 * feed)), s=(max(ss, 2e-3),) * 3, show=0 < ss and t > 1.0 and t < mk["tape_in"] + .5)
    # the drum hums while it takes the tape, the reel, and the copy
    glow = sm_(t, mk["tape_in"], mk["tape_in"] + .4) * (1 - sm_(t, 8.0, 9.0)) + .8 * sm_(t, 13.2, 13.8) * (1 - sm_(t, 14.2, 14.9)) + .9 * sm_(t, 31.2, 31.7) * (1 - sm_(t, 31.9, 32.4))
    if not dark: state.vis(R.drum.glow, glow > .02); R.drum.glow.scale = (1 + .12 * glow * math.sin(t * 14),) * 2 + (1,)
    # the hourglass, the medal and the scale
    for ic, t0 in zip(icons, (mk["hourglass"], mk["medal"], mk["scale"])):
        i = icons.index(ic); u = outb(seg(t, t0, t0 + .5)) * (1 - sm_(t, 8.2 + .2 * i, 8.8 + .2 * i))
        base = Vector((DRUM[0] - .95 + .95 * i, DRUM[1] + .05, R.Z + 1.45 + .03 * math.sin(t * 2 + i)))
        ic.put(base, (0, 0, 0), s=max(u * 1.1, 1e-3), show=u > .01)
    # ---- the job worker and the reel
    pj = [(8.8, jw.loc.x, jw.loc.y)]
    jx, jy = jw.loc.x, jw.loc.y; on_j = t < mk["lights_out"] + .1 or t >= back["job_worker"]
    grow_j = 1.0 if t < mk["lights_out"] + .1 else outb(seg(t, back["job_worker"], back["job_worker"] + .4))
    push = sm_(t, 9.2, 9.6) * (1 - sm_(t, 10.0, 10.6))
    jw.put((jx, jy + .0, R.Z + .02 + .02 * abs(math.sin(t * 9)) * push), (0, 0, jw.rot.z + (.3 * push)), 1.6 * max(grow_j, 1e-3), show=on_j and grow_j > .01)
    way = [(9.6, jx + .18, jy + .05), (11.0, .35, -.25), (12.8, .27, .38)]
    rx, ry, dx, dy, mv = walk(t, way)
    enter = seg(t, 13.0, 13.9)
    ex, ey = lerp(rx, DRUM[0] - .26, enter), lerp(ry, DRUM[1] - .02, enter)
    reel.put((ex, ey, R.Z), (0, 0, math.atan2(dx, -dy) if mv else math.atan2(.27 - .35, -(.38 + .25))), s=(max(1 - enter, 1e-3),) * 3, show=9.6 <= t < 14.0)
    travel = 0.0
    for (t0, x0, y0), (t1, x1, y1) in zip(way, way[1:]): travel += math.hypot(x1 - x0, y1 - y0) * kit.smer(kit.seg(t, t0, t1))
    wheel.rotation_euler = (0, -travel / .13, 0)

    # ---- the crash and the replay
    tp = R.tape
    t_bk, t_fw = mk["lights_on"], mk["tape_forward"]
    back_run = sm_(t, t_bk, t_fw); fwd = seg(t, t_fw, mk["cut"] - .3)
    tp.scroll.default_value = -3.5 * back_run + 9.0 * fwd * fwd * (3 - 2 * fwd) * (1 if t < mk["cut"] else 1) + (0.0)
    ph = (t * 10) % 1.0
    if t_fw < t < mk["cut"]: R.punch.set(R.REC[0] + .12 * math.sin(t * 20), .12 * min(1.0, ph * 4 if ph < .25 else 0))
    seedf = max(0.0, 1 - ((t - mk["tape_forward"]) % .18) / .18) if t_fw < t < mk["cut"] and not dark else 0.0
    state.vis(R.seed_glow, seedf > .1)
    # ---- the record that is cut off
    blade_t = mk["cut"]
    rec_show = (t_fw + 2.2) < t < blade_t + 1.2
    appear = outb(seg(t, t_fw + 2.2, t_fw + 2.8))
    drop = sm_(t, blade_t + .1, blade_t + .9)
    rp = Vector((REC_AT[0], REC_AT[1], R.Z + .04)) + Vector((.35, -.45, -.25)) * drop
    rec.put(rp, (0, 0, REC_TURN + .6 * drop), s=(max(appear * (1 - sm_(t, blade_t + .6, blade_t + 1.2)), 1e-3),) * 3, show=rec_show)
    fall = seg(t, blade_t - .6, blade_t) ; hit = seg(t, blade_t - .1, blade_t)
    bp = Vector((REC_AT[0] - .43 * math.cos(REC_TURN) * -1 - .0, REC_AT[1] - .43 * math.sin(REC_TURN) * -1, R.Z + .04 + .55 * (1 - kit.inc(hit)) * (1 if t < blade_t else 0)))
    gap_pos = Vector((REC_AT[0] - .43 * math.cos(REC_TURN) + .08 * math.cos(REC_TURN), REC_AT[1] - .43 * math.sin(REC_TURN) + .08 * math.sin(REC_TURN), 0))
    bz = R.Z + .21 + .55 * (1 - kit.inc(hit)) + .55 * sm_(t, blade_t + .5, blade_t + 1.3)
    blade.put((gap_pos.x, gap_pos.y, bz), (0, 0, REC_TURN), s=max(sm_(t, blade_t - 1.0, blade_t - .6), 1e-3), show=blade_t - 1.0 < t < blade_t + 1.4)
    # ---- the disc under glass, and the line that stays dark
    ws = sm_(t, 24.0, 24.6) * (1 - sm_(t, 31.0, 31.6))
    well.put((DISC[0], DISC[1], R.Z + .0), s=max(ws, 1e-3), show=ws > .01); disc.rotation_euler = (0, 0, -t * .45)
    line.put((0, 0, 0), s=max(ws, 1e-3), show=ws > .01)
    # ---- the copy of the drum flies to the chest
    t0, t1 = mk["drum_copy"], mk["drum_copy"] + 1.7
    u = seg(t, t0, t1); top_ = max(DRUM[0], 0)
    a = Vector((DRUM[0], DRUM[1], R.Z + .75)); b = Vector((5.75, .10, R.Z + .55)); p = a.lerp(b, kit.sm(u)); p.z += .8 * 4 * u * (1 - u)
    shrink = 1 - sm_(t, t1 - .1, t1 + .5)
    copy.put(p, (0, 0, 6.0 * u), s=(max(.5 * shrink * (1 if t > t0 else 0), 1e-3),) * 3, show=t0 < t < t1 + .55)
    lid = -1.7 * sm_(t, t0 + .2, t0 + .9) * (1 - sm_(t, t1 + .5, t1 + 1.1)); R.chest.lid.rotation_euler = (lid, 0, 0)
    chest_glow = 0.0
