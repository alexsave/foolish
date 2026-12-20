"""S03 The test, as a barrel organ. One punched roll plays 96 games: slow at human pace, fast at full crank, heard from two places.
The crank sets everything: one turn of the crank is one hop of each table, the roll turns once for 8 turns of the crank,
and the pipes sound the holes that pass the read line. kit/organ.py makes the organ, the tables, the lanterns and the road."""
import math

import numpy as np

import importlib.util
import os

from kit import organ as org

_s = importlib.util.spec_from_file_location("s02_jobs_for_s03", os.path.join(os.path.dirname(os.path.abspath(__file__)), "s02_jobs.py"))
jobs = importlib.util.module_from_spec(_s); _s.loader.exec_module(jobs)

ID = "S03"
TURN_DT = 1 / 120


def build(k):
    global kit, organ, roll, grid, road, near, far, swarm, delay, xy, icons, rail, phones, turns_tab
    kit = k
    rail, icons = jobs.make_rest(kit)                                           # the state at the end of S02
    phones = [kit.phone("A"), kit.phone("B")]
    organ, roll, grid, road = (kit.organ(n) for n in ("organ", "roll", "grid", "road"))
    near, far = kit.organ("lantern_near"), kit.organ("lantern_far")
    swarm = kit._once("swarm tables", lambda: kit.cards.Swarm("tables", 96, org.CARD))
    delay = kit.nrng("organ").permutation(96).astype(np.float32) / 96.0       # the turn of the crank at which each table starts to hop
    xy = grid.table_xy()
    n = int(kit.s.len / TURN_DT) + 2; tt = np.arange(n) * TURN_DT
    sp = np.array([speed(x) for x in tt]); turns_tab = np.concatenate([[0], np.cumsum((sp[1:] + sp[:-1]) / 2 * TURN_DT)])


def speed(t):
    """Crank turns a second: still, one turn in 2 s, 4 turns a second, one turn in 2 s again, then it stops."""
    seg, f = kit.seg, kit.smer
    return .5 * f(seg(t, 5.8, 7.2)) + 3.5 * f(seg(t, 14.0, 15.6)) - 3.5 * f(seg(t, 21.0, 22.6)) - .5 * f(seg(t, 32.0, 33.4))


def turns(t): return float(np.interp(t, np.arange(len(turns_tab)) * TURN_DT, turns_tab))


def pose(t):
    row, seg, sm, outb = kit.s, kit.seg, kit.sm, kit.outb
    gone = sm(seg(t, .3, 1.7))
    kit.stage(t, k=0, past=False, s=1 - gone, show=gone < .995)
    if gone < .995: jobs.phones(kit)
    for p in phones: p.put(s=max(1 - gone, 0))
    # the four icons leave the rail, one after the other
    for i, ic in enumerate(icons):
        u = seg(t, .25 + .3 * i, 1.4 + .3 * i); x = -1.125 + .75 * i
        ic.put((x + .6 * (i - 1.5) * kit.inc(u), -.3 * kit.inc(u), 2.55 + 5.0 * kit.inc(u)), (0, 0, 6.0 * u), max(1 - .85 * kit.inc(u), 0), u < 1)
    rail.put(s=(max(1 - sm(seg(t, 1.5, 2.1)), 2e-3),) * 3 if t < 2.1 else 1.0, show=t < 2.1)

    # the organ and the tables rise out of the floor
    up = outb(seg(t, 1.0, 2.6)); organ.put((organ.loc[0], organ.loc[1], -1.8 * (1 - up)), show=up > .01)
    for j, r in enumerate(grid.rows):
        v = outb(seg(t, 2.3 + .28 * j, 3.3 + .28 * j)); r.location = (r.location.x, r.location.y, -.5 * (1 - v)); kit.vis(r, v > .01)
    grid.put(show=True); roll.put()
    tc = turns(t); sp = speed(t)
    breath = sm(seg(t, 2.4, 5.6)); glow = .12 + 2.4 * sm(seg(t, 27.8, 30.0))
    organ.set(tc, breath, glow)
    fast = sm(seg(sp, 1.5, 3.0)) > .5
    kit.vis(organ.signs[0], up > .5 and not fast and t > 6); kit.vis(organ.signs[1], up > .5 and fast)

    # the tables: one hop for each turn of the crank, in the order of the seeded draw
    r = .7 * (1 - sm(seg(sp, .6, 3.0)))
    phi = tc - delay
    n = np.floor(phi); u = phi - n
    p = np.clip((u - r) / max(1 - r, 1e-3), 0, 1); p[phi < 0] = 0; n[phi < 0] = 0
    q = p * p * (3 - 2 * p)
    a = (n % 2 == 0)
    xa, xb = xy[:, 0] - .095, xy[:, 0] + .095
    x0 = np.where(a, xa, xb); x1 = np.where(a, xb, xa)
    h = .12 - .03 * sm(seg(sp, .6, 3.0))
    pos = np.stack([x0 + (x1 - x0) * q, xy[:, 1], org.TABLE_Z + h * 4 * p * (1 - p)], 1).astype(np.float32)
    rise = np.array([outb(seg(t, 2.3 + .28 * (i // 12), 3.3 + .28 * (i // 12))) for i in range(96)])
    pos[:, 2] += -.5 * (1 - rise)
    rot = np.stack([np.where(a, 1, -1) * math.tau * q, np.zeros(96), .25 * np.sin(p * math.pi) * np.where(a, 1, -1)], 1).astype(np.float32)
    swarm.set(pos, rot, np.ones(96, np.float32) * (rise > .02) * (1 - sm(seg(t, 28.0, 28.6))))

    # the lanterns and the road
    for lan, t0 in ((near, 21.6), (far, 24.0)):
        lit = outb(seg(t, t0, t0 + .5)); lan.glass.default_value = .1 + 7 * lit
        v = outb(seg(t, t0 - 1.4, t0 - .6)); lan.put(lan.loc + kit.Vector((0, 0, -.7 * (1 - v))), show=v > .01); x = ((t - t0) % 1.7) / 1.7
        on = t >= t0 + .2
        if on: lan.ripple.scale = (.3 + 1.6 * x,) * 2 + (1,); lan.ripple_dial.default_value = 5 * (1 - x) ** 2
        kit.vis(lan.ripple, on)
    sx = sm(seg(t, 21.0, 21.9)); road.put(s=(max(sx, 2e-3), 1, 1), show=sx > .01); road.lit(org.TILES * sm(seg(t, 22.0, 24.0)) * 1.02)
