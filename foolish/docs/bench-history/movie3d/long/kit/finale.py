"""The finale for S22 and S23: 14 stacks grow, one card a move, the cards fly in, the camera rides up with M13, falls back, goes round and rises.
    fin = kit.finale(count=(4, 16), orbit=(28, 37), rise=(37, 43))      in build(); the camera keys come from the row of S22
    fin.frame(t)                                                        in pose() of S22: stage, stacks, swarm, light and camera
    fin.rest(pos, tg, mm, foc)                                          in pose() of S23: the same stage, at rest, for any camera
Use fin.height(j, t) and fin.top(j, t) to place things.

The stacks and the swarm cast no shadow: their 463,504 side faces were the largest cost of the film. In each stack stands a plain box, a little
smaller than the stack, that only the shadow maps see. It grounds the stack, and it throws the stack's shadow on the floor and on its neighbours."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from . import cam, cards, dolls, mats, mesh, state
from .cards import CH, CT, CW, NC
from .ease import cl, lerp, outb, seg, sm, smer
from .rng import nrng
from .world import DELTA, Q

S13, A13 = Q ** 13, 13 * DELTA          # the size and the turn of the rig at M13
LENS = 1 / 36 * 16                      # lettering units for each mm of lens, at depth 1


class Finale:
    def __init__(self, kit, N, count, orbit, rise, swarm=9000, keys=None, start=None):
        """count: one real second runs between these times. orbit, rise: the two last camera moves.
        keys: four camera keys in rig units of M13: the spiral, the ride, the pull back, the end of the orbit. By default, those of S22. start is not used: the first key holds it."""
        self.kit, self.N, (self.c0, self.c1), self.orbit, self.rise = kit, N, count, orbit, rise
        self.keys = [tuple(k)[1:] for k in (keys or kit.story.scene("S22").keys)]; kit.k = 13
        for k in range(14): kit.doll(k)
        self.stack = cards.stacks(N); self.cast = []
        for k, o in enumerate(self.stack): state.name(f"stack{k}", o); o.visible_shadow = False; self.cast.append(self._caster(k))
        self.fly = kit.swarm("fly", swarm) if swarm else None
        if swarm: self.fly.e.visible_shadow = False
        r = nrng("finale"); n = max(N) + 8; self.U1, self.U2, self.U3 = r.random(n), r.random(n), r.random(n)
        self.topz = self.height(13, 1e9)

    def _caster(self, k):
        """The box that casts the shadow of stack k. It is inside the cards, so it puts no shadow on the faces that the camera sees."""
        o = state.hidden(mesh.box(f"stack{k} shade", CW * 3.03, CH * 2.0, 1, None, mats.INK, bev=0))
        o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
        state.GHOSTLY.add(o.name); return o

    def count_at(self, k, t): return int(self.N[k] * seg(t, self.c0, self.c1) + 1e-6)
    def height(self, k, t): n = self.count_at(k, t); return math.ceil(n / NC) * CT if n else 0.0
    def base(self, k): return dolls.spot(k) if k < 13 else Vector((0, 0, 0))
    def top(self, k, t):
        """The world point over the head of doll k."""
        return self.base(k) + Vector((0, 0, self.height(k, t) + 2.4 * Q ** k))

    def camera(self, t):
        """(place, target, mm, focus), in the world. It starts at the first key and ends at the rest key R22."""
        K0, K1, K2, K3 = self.keys[:4]; K4 = self.kit.story.REST["R22"]; rot = Matrix.Rotation(A13, 3, "Z"); W = lambda p: rot @ (Vector(p) * S13)
        ride, pull, orb, x = sm(seg(t, 0, self.c0 + .4)), smer(seg(t, self.c0 + 2.4, self.c1 + .6)), smer(seg(t, *self.orbit)), smer(seg(t, *self.rise))
        u = seg(t, self.c0, self.c1); top = self.topz * (u * u / .12 if u < .06 else min(u - .03, .97 + .03 * sm(seg(t, self.c1, self.c1 + 1.5))))
        def mix(i, f=lambda v: v): return lerp(lerp(lerp(lerp(f(K0[i]), f(K1[i]), ride), f(K2[i]), pull), f(K3[i]), orb), f(K4[i]), x)
        az, el, dist, mm = mix(0), mix(1), math.exp(mix(2, math.log)), mix(4)
        tg = W(K0[3]).lerp(W(K1[3]) + Vector((0, 0, top)), ride).lerp(W(K2[3]), pull).lerp(W(K3[3]), orb)
        if x: tg = Vector((0, 0, self.topz + 1.2 * S13)).lerp(tg, cl((dist - K4[2]) / (K3[2] - K4[2])))       # the doll on top stays where it is in the frame, while it grows
        dist *= S13; aside = sm(seg(t, self.c0, self.c0 + 2.5)) * (1 - sm(seg(t, self.c1 - 1, self.c1 + 1.6)))        # the stage stands a little to the left while the numbers are at the right
        tg += rot @ cam.ball(az + 90, 0, 1) * (1.25 * aside * dist / (mm * LENS)); pos = tg + rot @ cam.ball(az, el, dist)
        return pos, tg, mm, dist

    def stage(self, t, pos, tg, foc, turn=1.0, light=None, **stage):
        """The dolls on their stacks and the light. turn: how far the light follows the camera round. More arguments go to kit.stage()."""
        lk = max(S13, min(1.5, foc / 8)); yaw = math.remainder(math.atan2(pos.x - tg.x, -(pos.y - tg.y)) - A13, math.tau) * turn
        self.kit.stage(t, k=13, heights=lambda j: self.height(j, t), light=dict(lk=lk, turn=math.degrees(yaw), lift=max(0, tg.z - 1.2 * lk), **(light or {})), **{"air": 4, "neck": 1.0, **stage})
        for j, (o, c) in enumerate(zip(self.stack, self.cast)):
            n = self.count_at(j, t); h = self.height(j, t); state.vis(o, n > 0); state.vis(c, n > 0)
            if not n: continue
            b = self.base(j); o.location = (b.x, b.y, h - math.ceil(self.N[j] / NC) * CT); o.rotation_euler = (0, 0, (j + 1) * DELTA)      # the part that has not come yet is under the floor
            c.location = b; c.rotation_euler = o.rotation_euler; c.scale = (1, 1, max(1e-4, h - CT))

    def rest(self, pos, tg, mm, foc, blur=1.0, **stage):
        """The stage after the count, with your own camera in the world."""
        self.stage(1e6, Vector(pos), Vector(tg), foc, **stage); self.kit.look_world(pos, tg, mm, foc, blur=blur)

    def frame(self, t, **stage):
        """The whole base of a frame of S22."""
        pos, tg, mm, foc = self.camera(t); x = seg(t, *self.rise)
        self.stage(t, pos, tg, foc, **stage)
        self.kit.look_world(pos, tg, mm, foc, blur=1 / (1 + 3 * max(1 - sm(seg(t, 1, self.c0)), seg(t, self.c0 + 3, self.c1)) * (1 - x)))
        if self.fly: self._swarm(t, pos, tg, mm)

    def _swarm(self, t, pos, tg, mm):
        """Every card that is in the air now."""
        if not self.c0 - .01 < t < self.c1 + .1: return
        PO, RO, SC = [], [], []; T = seg(t, self.c0, self.c1); span = .6 / (self.c1 - self.c0); U1, U2, U3 = self.U1, self.U2, self.U3
        for j, n in enumerate(self.N):
            i0, i1 = int(T * n), min(n, int((T + span) * n) + 1)
            if i1 <= i0: continue
            i = np.arange(max(i0, 0), i1); u = np.clip((i / n - T) / span, 0, 1); seat, ya = cards.seat_of(i); b = self.base(j); yaw = (j + 1) * DELTA; cy, sy = math.cos(yaw), math.sin(yaw)
            zt = self.height(j, t); big = min(1, n / 9000); rad = (u ** .8) * (.35 + (1.1 + .9 * U1[i]) * (.35 + .65 * big)); th = i * 2.399963 * .13 + u * 5.2 + U2[i] * .9 + t * .6
            x = b.x + (seat[:, 0] * cy - seat[:, 1] * sy) * (1 - u) + np.cos(th) * rad; y = b.y + (seat[:, 0] * sy + seat[:, 1] * cy) * (1 - u) + np.sin(th) * rad
            z = np.maximum(.02, zt + u * (1 - u) * .9 * (.4 + U3[i]) - u * u * zt * (.25 + .6 * U1[i]))
            PO.append(np.stack([x, y, z], 1)); w = np.minimum(1, u * 2.2); RO.append(np.stack([w * 7 * (U1[i] - .5) * (1 + u), w * 7 * (U2[i] - .5) * (1 + u), yaw + u * 9 * (U3[i] - .5)], 1)); SC.append(np.minimum(1, (1 - u) * 6) * .9)
        if not PO: return
        head = np.array((0, 0, self.height(13, t) + .1)); q, c = np.concatenate(PO), np.array(pos); ax = head - c; D0 = np.linalg.norm(ax); ax /= D0; w = q - c; al = w @ ax
        pe = np.linalg.norm(w - al[:, None] * ax, axis=1); near = np.clip((np.linalg.norm(w, axis=1) - .9) / .8, 0, 1)                         # a clear lane from the lens to the doll
        lane = np.where(al < D0 + .15, np.clip((pe - .34 * np.clip(al / D0, .4, 1)) / .25, 0, 1), 1)
        # The numbers of the count are at the top right. The swarm thins out before it reaches them.
        R = np.array((tg - pos).to_track_quat("-Z", "Y").to_matrix()); k = mm * LENS / np.maximum(-(w @ R[:, 2]), .05); sx, sy = (w @ R[:, 0]) * k, (w @ R[:, 1]) * k
        free = np.clip((np.maximum(.55 - sx, .55 - sy) - .12 * k) / .9, 0, 1)
        self.fly.set(q, np.concatenate(RO), np.concatenate(SC) * near * lane * free)


def spread(want, size, lo, hi, order):
    """Places boxes on a line, in this order: each as near to want as it can be, with no overlap, between lo and hi. Neighbours that push each other share the shift."""
    off, run = {}, 0.0
    for i in order: off[i] = run + size[i] / 2; run += size[i]
    if run > hi - lo: raise ValueError(f"{run:.2f} units of labels do not fit in {hi - lo:.2f}")
    pools = []
    for i in order:
        pools.append([want[i] - off[i], 1])
        while len(pools) > 1 and pools[-2][0] > pools[-1][0]: (b, m), (a, n) = pools.pop(), pools.pop(); pools.append([(a * n + b * m) / (n + m), n + m])
    flat = [min(max(v, lo), hi - run) for v, n in pools for _ in range(n)]
    return {i: f + off[i] for i, f in zip(order, flat)}


def gap(a, b, n=25):
    """How near two lines come to each other; 0 when they cross. A line is ((x, y), (x, y))."""
    side = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    if side(*a, b[0]) * side(*a, b[1]) < 0 and side(*b, a[0]) * side(*b, a[1]) < 0: return 0.0
    P, R = [np.linspace(l[0], l[1], n) for l in (a, b)]
    return float(np.linalg.norm(P[:, None] - R[None], axis=2).min())


def untangle(x, points, size, lo, hi):
    """The heights of the labels of one column at x, so that no line from a label to its point crosses another one.
    It starts with the order of the points and swaps two neighbours while that moves the nearest two lines apart."""
    want = [p[1] for p in points]; order = sorted(range(len(want)), key=lambda i: want[i])
    def score(o):
        y = spread(want, size, lo, hi, o); L = [((x, y[i]), points[i]) for i in o]; g = [gap(a, b) for i, a in enumerate(L) for b in L[i + 1:]]
        return (-sum(v == 0 for v in g), min(g)), y
    best, y = score(order)
    while True:
        tries = []
        for i in range(len(order) - 1): o = order[:]; o[i], o[i + 1] = o[i + 1], o[i]; tries.append((*score(o), o))
        got = max(tries, key=lambda v: v[0])
        if got[0] <= best: break
        best, y, order = got
    if best[0] < 0: raise ValueError(f"{-best[0]} pairs of label lines cross")
    return y, best[1]


class Callouts:
    """The 14 labels: a name, a count and the beads of the trips, in a column at each side, with a gold line to the doll.
    The columns stand still on the screen. untangle() orders them, so that no line crosses another one."""
    DEPTH = .62                         # of the focus distance: in front of everything, and still sharp
    LEFT, RIGHT = -3.7, 3.7             # the right edge of the left column and the left edge of the right one, in lettering units
    LOW, HIGH = -2.95, 4.15

    def __init__(self, kit, fin, rows, at, left):
        """rows: [(name, count, (red, amber))] for build 0 to 13. at: the time for which the solver sorts. left: the builds of the left column."""
        self.kit, self.fin, self.left = kit, fin, set(left); self.items, sizes = [], []
        glow = lambda nm, c: mats.mat(nm, (0, 0, 0), 0, 1, emit=c, es=1); line, gold, pale = glow("leader", (.75, .40, .10)), glow("callout count", (.95, .56, .15)), glow("callout name", (.85, .76, .56)); ballm = {}      # no light of the stage falls on them
        for i, m in enumerate((mats.BEADR, mats.BEADA)):
            o = mesh.ball("callout bead", 1.0, None, m); ballm[i] = o.data; bpy.data.objects.remove(o)
        for j, (name, n, (red, amber)) in enumerate(rows):
            big = j > 9; sz = .88 if j == 13 else .76 if big else .64
            a, b = kit.label(name, sz * .8, pale), kit.label(n, sz, gold); wa, wb = mesh.width(a), mesh.width(b)
            rod = state.hidden(mesh.box(f"leader{j}", 1, 1, 1, None, line, (0, 0, 0), 0)); dot = state.hidden(mesh.obj(f"leader dot{j}", ballm[1].copy(), None)); dot.data.materials[0] = line
            for o in (a, b): o.visible_shadow = False
            for o in (rod, dot): o.rotation_mode = "QUATERNION"; o.visible_shadow = False; state.GHOSTLY.add(o.name)
            beads = [state.hidden(mesh.obj("callout bead", ballm[int(i >= red)], None)) for i in range(red + amber)]
            for o in beads: o.visible_shadow = False
            self.items.append(dict(a=a, b=b, wa=wa, wb=wb, sz=sz, rod=rod, dot=dot, beads=beads, w=wa + wb + sz * .35)); sizes.append(sz * .95 + (.22 if red + amber else .10))
            state.name(f"label{j}", b)
        pos, tg, mm, foc = fin.camera(at); P = [self.point(j, at, pos, tg, mm) for j in range(14)]; self.y = {}
        for side in (True, False):
            J = [j for j in range(14) if (j in self.left) == side]; got, near = untangle(self.LEFT if side else self.RIGHT, [P[j] for j in J], [sizes[j] for j in J], self.LOW, self.HIGH); print(f"labels {'left' if side else 'right'}: the nearest lines are {near:.2f} apart")
            for i, j in enumerate(J): self.y[j] = got[i]

    def point(self, j, t, pos, tg, mm):
        """The place on the screen where the line of doll j ends: the side of the scarf that looks to the label."""
        q = (tg - pos).to_track_quat("-Z", "Y"); side = -1 if j in self.left else 1; g = Q ** j
        p = q.inverted() @ (self.fin.base(j) + Vector((0, 0, self.fin.height(j, t) + 1.85 * g)) + q @ Vector((side * .60 * g, 0, 0)) - pos); k = mm * LENS / -p.z
        return p.x * k, p.y * k

    def pose(self, t, t0, t1, beads, each=.12):
        """Label j comes at t0 + j * each, all leave before t1. The beads come from the time beads."""
        if not t0 < t < t1: return
        pos, tg, mm, foc = self.fin.camera(t); cam.place(pos, tg, mm, foc); d = foc * self.DEPTH; unit = d / (mm * LENS); q = cam.CAM.rotation_quaternion; inv = self.kit.RIG.matrix_basis.inverted(); rs = self.kit.RIG.scale.x
        gone = 1 - sm(seg(t, t1 - .6, t1 - .1))
        for j, it in enumerate(self.items):
            s = outb(seg(t, t0 + j * each, t0 + j * each + .5)) * gone
            if s < .01: continue
            left = j in self.left; x0, y = self.LEFT - it["w"] if left else self.RIGHT, self.y[j]; up = .10 if it["beads"] else 0
            for o, x in ((it["a"], x0 + it["wa"] / 2), (it["b"], x0 + it["w"] - it["wb"] / 2)): self.kit.face(o, inv @ cam.unscreen(x, y + up, d), s=unit * s / rs)
            px, py = self.point(j, t, pos, tg, mm); ax = x0 + it["w"] + .15 if left else x0 - .15; g = smer(seg(t, t0 + j * each + .15, t0 + j * each + .75)) * gone
            ex, ey = lerp(ax, px, g), lerp(y + up, py, g); L = math.hypot(ex - ax, ey - y - up)
            if L > .02:
                r = it["rod"]; r.location = cam.unscreen((ax + ex) / 2, (y + up + ey) / 2, d); r.rotation_quaternion = q @ Quaternion((0, 0, 1), math.atan2(ey - y - up, ex - ax)); r.scale = (L * unit, .026 * unit, .004 * unit); state.vis(r, True)
                o = it["dot"]; o.location = cam.unscreen(ex, ey, d); o.scale = (.055 * unit,) * 3; state.vis(o, True)
            for i, o in enumerate(it["beads"]):
                b = outb(seg(t, beads + i * .05, beads + i * .05 + .35)) * gone
                if b > .01: o.location = cam.unscreen(self.LEFT - .08 - (len(it["beads"]) - 1 - i) * .145 if left else x0 + .08 + i * .145, y - it["sz"] * .5 - .04, d); o.scale = (.062 * unit * b,) * 3; state.vis(o, True)
