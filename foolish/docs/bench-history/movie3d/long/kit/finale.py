"""The finale of the short cut for S22: 14 stacks grow, one card a move, the cards fly in, and the camera rides up, falls back and rises again.
    fin = kit.finale(count=(4, 16), orbit=(28, 37), rise=(37, 43))      in build()
    fin.frame(t)                                                        in pose(): stage, stacks, swarm, light and camera
Use fin.height(j, t) and fin.top(j, t) to place labels."""
import math

import numpy as np
from mathutils import Matrix, Vector

from . import cam, cards, dolls, state
from .cards import CT, NC
from .ease import cl, lerp, seg, sm, smer
from .rng import nrng
from .world import DELTA, Q


class Finale:
    def __init__(self, kit, N, count, orbit, rise, start, degrees=40, swarm=9000):
        """count: one real second runs between these times. orbit, rise: the two last camera moves. start: the camera key at time 0, in rig units of M13."""
        self.kit, self.N, (self.c0, self.c1), self.orbit, self.rise, self.deg = kit, N, count, orbit, rise, degrees
        self.start = start; kit.k = 13
        for k in range(14): kit.doll(k)
        self.stack = cards.stacks(N); self.fly = kit.swarm("fly", swarm)
        for k, o in enumerate(self.stack): state.name(f"stack{k}", o)
        r = nrng("finale"); n = max(N) + 8; self.U1, self.U2, self.U3 = r.random(n), r.random(n), r.random(n)
        self.topz = self.height(13, 1e9)

    def count_at(self, k, t): return int(self.N[k] * seg(t, self.c0, self.c1) + 1e-6)
    def height(self, k, t): n = self.count_at(k, t); return math.ceil(n / NC) * CT if n else 0.0
    def base(self, k): return dolls.spot(k) if k < 13 else Vector((0, 0, 0))
    def top(self, k, t):
        """The world point over the head of doll k."""
        return self.base(k) + Vector((0, 0, self.height(k, t) + 2.4 * Q ** k))

    def camera(self, t):
        """(place, target, mm, focus), in the world. It starts at the key `start` and ends at the rest key R22."""
        a, s = 13 * DELTA, Q ** 13; az, el, di, tg0, f = self.start
        rot = Matrix.Rotation(a, 3, "Z"); tg0 = rot @ (Vector(tg0) * s)
        u = seg(t, self.c0, self.c1); z = self.topz * (u * u / .12 if u < .06 else min(u - .03, .97 + .03 * sm(seg(t, self.c1, self.c1 + 1.5)))) + .25
        ride, pull = sm(seg(t, 0, self.c0 + .4)), smer(seg(t, self.c0 + 2.4, self.c1 + .6)); turn = t * t / 3 if t < 1.5 else t - .75
        drift = min(turn, self.orbit[0]) * .012 * pull
        dist = math.exp(lerp(math.log(di * s), math.log(22.5), pull)) * (1 + .75 * ride * (1 - pull))
        az2 = a + math.radians(lerp(az, -10, ride)) + drift + pull * 2.09 + math.radians(self.deg) * smer(seg(t, *self.orbit))
        el2 = math.radians(lerp(el, 17, ride) + 11 * pull * (1 - .25 * smer(seg(t, self.c1, self.orbit[0])))); tz = lerp(tg0.z, lerp(z, 4.35, pull), ride)
        x = smer(seg(t, *self.rise)); ez, ee, ed, _, ef = self.kit.story.REST["R22"]
        dist = math.exp(lerp(math.log(dist), math.log(ed * s), x)); tz = lerp(tz, self.topz + 1.2 * s, x); el2 = lerp(el2, math.radians(ee), x)
        az2 += math.remainder(a + math.radians(ez) - az2, math.tau) * x
        tg = Vector((tg0.x * (1 - ride), tg0.y * (1 - ride), tz)); pos = tg + Vector((math.sin(az2) * math.cos(el2), -math.cos(az2) * math.cos(el2), math.sin(el2))) * dist
        return pos, tg, lerp(lerp(f, 37, pull), ef, x), dist

    def frame(self, t, **stage):
        """The whole base of a frame. More arguments go to kit.stage()."""
        pos, tg, f, foc = self.camera(t); s, a = Q ** 13, 13 * DELTA; ls = foc / 7.2; x = seg(t, *self.rise)
        lk = max(s, min(1.5, ls * .9)); turn = math.remainder(math.atan2(pos.x - tg.x, -(pos.y - tg.y)) - a, math.tau) * sm(seg(t, 0, 3))
        self.kit.stage(t, k=13, heights=lambda j: self.height(j, t), light=dict(lk=lk, turn=math.degrees(turn), lift=max(0, tg.z - 1.2 * lk)), **{"air": 4, "neck": 1.0, **stage})
        self.kit.look_world(pos, tg, f, foc, blur=1 / (1 + 3 * seg(t, self.c0 + 3, self.c1) * (1 - x)))
        for j, o in enumerate(self.stack):
            n = self.count_at(j, t); state.vis(o, n > 0)
            if n: b = self.base(j); o.location = (b.x, b.y, self.height(j, t) - math.ceil(self.N[j] / NC) * CT); o.rotation_euler = (0, 0, (j + 1) * DELTA)      # the part that has not come yet is under the floor
        self._swarm(t, pos, tg)

    def _swarm(self, t, pos, tg):
        """Every card that is in the air now."""
        if not self.c0 - .01 < t < self.c1 + .1: return
        PO, RO, SC = [], [], []; T = seg(t, self.c0, self.c1); span = .6 / (self.c1 - self.c0); U1, U2, U3 = self.U1, self.U2, self.U3
        for j, n in enumerate(self.N):
            i0, i1 = int(T * n), min(n, int((T + span) * n) + 1)
            if i1 <= i0: continue
            i = np.arange(max(i0, 0), i1); u = np.clip((i / n - T) / span, 0, 1); seat, ya = cards.seat_of(i); b = self.base(j); yaw = (j + 1) * DELTA; cy, sy = math.cos(yaw), math.sin(yaw)
            zt = self.height(j, t); big = min(1, n / 9000); rad = (u ** .8) * (.35 + (1.1 + .9 * U1[i]) * (.35 + .65 * big)); th = i * 2.399963 * .13 + u * 5.2 + U2[i] * .9 + t * .6
            x = b.x + (seat[:, 0] * cy - seat[:, 1] * sy) * (1 - u) + np.cos(th) * rad; y = b.y + (seat[:, 0] * sy + seat[:, 1] * cy) * (1 - u) + np.sin(th) * rad; z = np.maximum(.02, zt + u * (1 - u) * 1.5 * (.4 + U3[i]) - u * u * zt * (.25 + .6 * U1[i]))
            PO.append(np.stack([x, y, z], 1)); w = np.minimum(1, u * 2.2); RO.append(np.stack([w * 7 * (U1[i] - .5) * (1 + u), w * 7 * (U2[i] - .5) * (1 + u), yaw + u * 9 * (U3[i] - .5)], 1)); SC.append(np.minimum(1, (1 - u) * 6) * .9)
        if not PO: return
        q, c, d = np.concatenate(PO), np.array(pos), np.array(tg); ax = d - c; D0 = np.linalg.norm(ax); ax /= D0; w = q - c; al = w @ ax
        pe = np.linalg.norm(w - al[:, None] * ax, axis=1); near = np.clip((np.linalg.norm(w, axis=1) - .9) / .8, 0, 1)                         # a clear lane from the lens to the doll
        lane = np.where(al < D0 + .15, np.clip((pe - .34 * np.clip(al / D0, .4, 1)) / .25, 0, 1), 1)
        self.fly.set(q, np.concatenate(RO), np.concatenate(SC) * near * lane)
