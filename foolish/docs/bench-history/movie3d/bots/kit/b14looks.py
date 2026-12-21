"""The looks of the B14 trial dolls (Alex, 2026-12-21): the small plain pawn of the city dolls with its own base paint and one or two 3D details each.
dress(doll, sid): doll is a transformer.Reader(pawn=True); sid is the scene id ("B14a" to "B14n"), or "B14c2" for the back doll of B14c
(trial_g1.mark_crown dresses it). B14n has no look. dress paints the outside of both halves in BASE[key] first, then makes the look.
dress_city(city, sid): B14m Cordite Max is the Warsaw city doll with its props doubled (the scene owns the paper MAX crown).
All points are in pawn units (the pawn is 2.20 high, citydolls.PAWN_S); the top half of the Reader has its origin at 0, so doll.top takes them as they are.
A look that replaces the head cuts the top half down to the neck (neck()) and removes the face ball.
SHEETS[key] counts the parts (plain names) that look key makes; dress tags the doll root with "b14look", and gate G9 checks that a tagged
doll wears its look once and all of it (no part missing, none twice, none of another look).
palette_faults() lists the base paints that are too near a city lead colour or too near the paint of a lineup neighbour.
Wired by KD5: shelf.TrialStage dresses its doll, trial_g2.Run dresses the city doll; tests/b14_dolls_scene.py renders the lineup."""
import collections
import math
import re

import bpy
from mathutils import Matrix, Vector

from . import citydolls as cd
from .citydolls import cyl, lac, pol, radius, torus
from .mats import GOLD, glass, hexc
from .mesh import ball, box, empty, lathe, lathe_mesh, obj

D = bpy.data
NECK_TOP = 1.34                 # a head that replaces the pawn head stands on the neck cut at this height
TOP_Z = cd._PROF[-1][0]         # the top of the pawn head
CROWN_Z = 2.15                  # B14m: the MAX crown (shelf.Crown r .17 at doll scale 1.2 / 2.2) rests on the Warsaw wreath flowers at this pawn height


def zr(r):
    """The highest height of the head where the pawn is r wide."""
    z = TOP_Z
    while z > cd.HEAD_Z and radius(z) < r: z -= .002
    return z


def taper(name, pts, r0, r1, parent, m, sides=14):
    """A tube along points (a Catmull-Rom curve through them) whose radius goes from r0 to r1, closed at both ends."""
    P = [Vector(p) for p in pts]; C = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for k in range(6):
            t = k / 6
            C.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    C.append(P[-1]); n = len(C); V, F = [], []
    up = Vector((0, 0, 1))
    for i, p in enumerate(C):
        tg = (C[min(n - 1, i + 1)] - C[max(0, i - 1)]).normalized()
        a = tg.cross(up if abs(tg.dot(up)) < .9 else Vector((1, 0, 0))).normalized(); b = tg.cross(a)
        r = r0 + (r1 - r0) * i / (n - 1)
        for k in range(sides):
            w = k / sides * math.tau; V.append(p + (a * math.cos(w) + b * math.sin(w)) * r)
    for i in range(n - 1):
        for k in range(sides):
            F.append((i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k))
    V += [C[0], C[-1]]
    for k in range(sides):
        F.append((len(V) - 2, (k + 1) % sides, k)); F.append((len(V) - 1, (n - 1) * sides + k, (n - 1) * sides + (k + 1) % sides))
    me = D.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); me.polygons.foreach_set("use_smooth", [True] * len(F))
    return obj(name, me, parent, [m])


def neck(doll):
    """Cuts the top half down to a neck with a flat top at NECK_TOP (wood under the seam) and removes the face ball."""
    s0, s1 = cd._cut(cd.PAWN_S, cd.SEAM), cd._cut(cd.PAWN_S, NECK_TOP)
    prof = [(1e-4, cd.SEAM), s0] + [p for p in cd.PAWN_S if cd.SEAM + 1e-4 < p[1] < NECK_TOP - 1e-4] + [s1, (1e-4, NECK_TOP)]
    me = lathe_mesh("reader neck", prof, 96, [1] + [0] * (len(prof) - 2))
    for m in doll.top.data.materials: me.materials.append(m)
    doll.top.data = me
    if doll.face is not None: D.objects.remove(doll.face); doll.face = None


def collar(doll, name, r):
    """A gold ring that covers the joint of a new head and the neck."""
    return torus(name, r, .04, doll.top, GOLD, (0, 0, NECK_TOP + .01), n=72, rz=.05)


def sphere_mesh(name, R, mat_of=None, nu=64, nv=32):
    """A UV sphere of radius R; mat_of(direction) gives the material slot of each face (0 by default)."""
    V, F = [], []
    for j in range(1, nv):
        th = math.pi * j / nv
        for i in range(nu):
            ph = math.tau * i / nu; V.append((R * math.sin(th) * math.cos(ph), R * math.sin(th) * math.sin(ph), R * math.cos(th)))
    V += [(0, 0, R), (0, 0, -R)]; N, S = len(V) - 2, len(V) - 1
    for j in range(nv - 2):
        for i in range(nu):
            k = (i + 1) % nu; F.append((j * nu + i, j * nu + k, (j + 1) * nu + k, (j + 1) * nu + i))
    for i in range(nu):
        F.append((N, (i + 1) % nu, i)); F.append((S, (nv - 2) * nu + i, (nv - 2) * nu + (i + 1) % nu))
    me = D.meshes.new(name); me.from_pydata(V, [], F); me.polygons.foreach_set("use_smooth", [True] * len(F))
    if mat_of:
        for p in me.polygons: p.material_index = mat_of(Vector(p.center).normalized())
    return me


# ------------------------------------------------------------------ the looks
def jester(doll):
    """B14a one-card: the durak jester hat, a red cap with a yellow band and three floppy horns with gold bells."""
    t = doll.top; red, yel, grn = lac("#C8102E", .55, .3), lac("#E8B931", .55, .3), lac("#2E8B57", .55, .3)
    zb = 1.93
    lathe("jester cap", [(radius(z) + .03, z) for z in [zb + (TOP_Z - zb) * k / 12 for k in range(12)]] + [(1e-4, TOP_Z + .03)], t, [red], n=72)
    torus("jester band", radius(zb) + .04, .045, t, yel, (0, 0, zb), n=72, rz=.05)
    for pts, m in (([(-.10, .02, 2.10), (-.34, .02, 2.32), (-.55, 0, 2.34), (-.68, -.03, 2.17)], yel),
                   ([(0, .06, 2.14), (0, .20, 2.44), (0, .40, 2.50), (0, .55, 2.34)], grn),
                   ([(.10, .02, 2.10), (.34, .02, 2.32), (.55, 0, 2.34), (.68, -.03, 2.17)], red)):
        taper("jester horn", pts, .12, .03, t, m)
        a, b = Vector(pts[-2]), Vector(pts[-1]); ball("jester bell", .06, t, GOLD, b + (b - a).normalized() * .05)


def hacker(doll):
    """B14b hacker: a matte charcoal hoodie (the base paint). The hood is a cloth shell over the head with a thick rolled rim round a dark
    face opening, a seam down its middle, a neck drape with a hem, and two drawstrings with metal tips; the belly has a front pocket.
    Glossy black glasses in the dark face."""
    t, bot = doll.top, doll.bot; cloth, dark = lac("#45484F", .92, 0), lac("#2F3237", .95, 0)
    c = Vector((0, .03, 1.67)); Rx, Ry, Rz = .43, .44, .62
    OX, OZ, OC = .62, .62, .12                  # the face opening: an ellipse on the front of the unit hood, half widths OX, OZ, middle at z OC

    def at(d, out=0.0): return c + Vector((d.x * (Rx + out), d.y * (Ry + out), d.z * (Rz + out)))
    V, F, nu, nv = [], [], 64, 32
    for j in range(nv + 1):
        th = math.pi * j / nv
        for i in range(nu):
            ph = math.tau * i / nu; V.append(Vector((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th))))

    def keep(d): return not (d.z < -.55 or (d.y < 0 and (d.x / OX) ** 2 + ((d.z - OC) / OZ) ** 2 < 1))
    for j in range(nv):
        for i in range(nu):
            q = (j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i)
            if keep(sum((V[k] for k in q), Vector()).normalized()): F.append(q)
    me = D.meshes.new("hoodie hood"); me.from_pydata([tuple(at(d)) for d in V], [], F)
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    h = obj("hoodie hood", me, t, [cloth]); s = h.modifiers.new("cloth", "SOLIDIFY"); s.thickness = .03; s.offset = 0.0

    def rim(w):
        dx, dz = OX * math.cos(w), OC + OZ * math.sin(w)
        return Vector((dx, -math.sqrt(1 - dx * dx - dz * dz), dz))
    ring = [at(rim(k / 40 * math.tau)) for k in range(40)]
    taper("hoodie rim", ring + ring[:1], .05, .05, t, cloth, 16)
    taper("hoodie seam", [at(Vector((0, -math.cos(math.radians(a)), math.sin(math.radians(a)))), .017) for a in range(50, 206, 8)], .011, .011, t, dark, 8)
    out = [(.35, 1.42), (.335, 1.34), (.345, 1.26), (.37, 1.18), (.41, 1.10)]       # the neck drape: .03 thick, clear of the neck and the belt
    lathe("hoodie drape", out + [(r - .03, z) for r, z in reversed(out)] + out[:1], t, [cloth], n=72)
    torus("hoodie hem", .395, .03, t, dark, (0, 0, 1.10), n=72)
    doll.face.data.materials[0] = lac("#1C1B20", .9, 0)
    fc, fr = Vector((0, -.22, cd.HEAD_Z + .032)), .19
    black, silver = lac("#050506", .08, 1), lac("#C9CDD3", .25, .5, .9)
    ends = []
    for sx in (-1, 1):
        x, z = sx * .075, fc.z + .03; p = Vector((x, fc.y - math.sqrt(fr * fr - x * x - .03 ** 2) - .012, z))
        ball("hacker lens", .068, t, black, p).scale = (1, .32, .62); ends.append(p)
    taper("hacker bar", [ends[0] + Vector((-.06, .01, .035)), (0, ends[0].y - .006, ends[0].z + .045), ends[1] + Vector((.06, .01, .035))], .011, .011, t, silver, 8)
    cord = lac("#D9D9D4", .8, 0)
    for sx in (-1, 1):
        x = sx * .10; dz = OC - OZ * math.sqrt(1 - (x / OX) ** 2); p = at(Vector((x, -math.sqrt(1 - x * x - dz * dz), dz)), .06)
        pts = [p, (sx * .08, -.40, 1.28), (sx * .07, -.44, 1.18), (sx * .07, -.49, 1.08), (sx * .07, -.51, 1.00), (sx * .07, -.51, .94)]
        taper("hoodie cord", pts, .014, .014, t, cord, 8)
        taper("hoodie cord tip", [(sx * .07, -.51, .955), (sx * .07, -.51, .885)], .021, .021, t, silver, 12)
    # the front pocket on the belly: a cloth patch .02 thick over the bottom half, its two slanted side openings piped in the dark cloth
    def side(u, z): return -.75 + .20 * (z - .38) / .34 + (1.5 - .40 * (z - .38) / .34) * u
    V, F, nu, nv = [], [], 24, 12
    for j in range(nv + 1):
        z = .38 + .34 * j / nv
        for i in range(nu + 1): V.append(tuple(pol(radius(z) + .016, side(i / nu, z), z)))
    for j in range(nv):
        for i in range(nu): F.append((j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i))
    me = D.meshes.new("hoodie pocket"); me.from_pydata(V, [], F); me.polygons.foreach_set("use_smooth", [True] * len(F))
    pk = obj("hoodie pocket", me, bot, [cloth]); s = pk.modifiers.new("cloth", "SOLIDIFY"); s.thickness = .02; s.offset = 0.0
    for u in (0, 1):
        taper("hoodie pocket edge", [pol(radius(z) + .028, side(u, z), z) for z in (.39, .50, .61, .71)], .012, .012, bot, dark, 8)


def helix(doll):
    """B14d NEAT: a double helix for a head, a blue and a coral strand with cream rungs."""
    neck(doll); t = doll.top; collar(doll, "helix collar", .27)
    A, B, n, z0, z1, R = [], [], 60, NECK_TOP + .03, 2.14, .23
    for i in range(n + 1):
        u = i / n; w = u * 1.25 * math.tau; z = z0 + (z1 - z0) * u
        A.append(Vector((R * math.cos(w), R * math.sin(w), z))); B.append(Vector((-R * math.cos(w), -R * math.sin(w), z)))
    taper("helix strand", A, .045, .045, t, lac("#2F80ED", .3, .7), 12); taper("helix strand", B, .045, .045, t, lac("#EB5757", .3, .7), 12)
    cream = lac("#F3E9D2", .5, .3)
    for i in range(3, n - 1, 5): taper("helix rung", [A[i], B[i]], .02, .02, t, cream, 8)


def crt(doll):
    """B14e console: an old beige CRT monitor for a head, a green screen with a glowing smile, two knobs."""
    neck(doll); t = doll.top; beige = lac("#D9CFB4", .55, .3)
    z0 = NECK_TOP + .005; zm = z0 + .31; yf = .08 - .33              # box() stands on its foot: the case sits on the neck cut
    box("crt case", .80, .66, .62, t, beige, (0, .08, z0), .05)
    box("crt back", .56, .28, .44, t, beige, (0, .50, z0 + .07), .04)
    box("crt screen", .54, .03, .42, t, lac("#0D2A18", .15, 1, 0, .4), (-.06, yf - .008, zm - .21), .02)
    g = lac("#7CFF9A", .4, 0, 0, 3.0)
    for sx in (-1, 1): box("crt eye", .05, .012, .08, t, g, (-.06 + sx * .10, yf - .032, zm + .04), 0)
    taper("crt smile", [(-.06 + .13 * math.sin(a), yf - .032, zm - .06 - .05 * math.cos(a)) for a in [-1.1 + 2.2 * k / 8 for k in range(9)]], .014, .014, t, g, 8)
    for z in (zm - .14, zm + .02):
        k = cyl("crt knob", .035, .04, t, lac("#3A3530", .4, .4), (.30, yf + .004, z), 16); k.rotation_euler = (math.pi / 2, 0, 0)


def dynamite(doll):
    """B14g dynamite: a bundle of seven red sticks for a hat, a black band, a short fuse with a glowing spark."""
    t = doll.top; red = lac("#C1272D", .7, .1); top = 2.64
    for k in range(7):
        x, y = (0, 0) if k == 0 else (.13 * math.cos(k * math.tau / 6), .13 * math.sin(k * math.tau / 6))
        zb = zr(math.hypot(x, y) + .062) - .03; cyl("dynamite stick", .062, top - zb, t, red, (x, y, zb), 20)
    torus("dynamite band", .204, .03, t, lac("#141214", .5, .2), (0, 0, 2.42), n=72, rz=.05)
    f = [(0, 0, top - .01), (.02, -.02, top + .07), (.07, -.04, top + .13), (.11, -.03, top + .17)]
    taper("dynamite fuse", f, .016, .013, t, lac("#3A3530", .7, 0), 8)
    sp = lac("#FF8A1F", .4, 0, 0, 8.0); p = Vector(f[-1]); ball("dynamite spark", .035, t, sp, p)
    for d in ((1, 0, .4), (-.5, 0, 1), (.3, -.8, .6), (.6, .6, .7)):
        d = Vector(d).normalized(); taper("dynamite ray", [p + d * .04, p + d * .10], .008, .003, t, sp, 6)


def venetian(doll):
    """B14h fulminate: a gold Venetian mask on a stick held in front of the face, purple feathers at one corner."""
    t = doll.top; gold = lac("#D4A63A", .3, .4, .7); RM, zc, W = .47, 1.68, .27
    V, F, nu, nv, z0, z1 = [], [], 72, 36, 1.55, 1.88
    for j in range(nv + 1):
        for i in range(nu + 1):
            x = -W - .02 + (2 * W + .04) * i / nu; V.append((x, -math.sqrt(RM * RM - x * x), z0 + (z1 - z0) * j / nv))

    def inside(x, z):
        e = x / W
        if abs(e) >= 1: return False
        lo, hi = zc - .085 * math.sqrt(1 - e * e), zc + .10 * math.sqrt(1 - e * e) + .08 * e ** 4
        if not lo < z < hi: return False
        return all(((x - sx * .095) / .058) ** 2 + ((z - (zc + .02)) / .03) ** 2 > 1 for sx in (-1, 1))
    for j in range(nv):
        for i in range(nu):
            q = (j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i)
            if inside(sum(V[k][0] for k in q) / 4, sum(V[k][2] for k in q) / 4): F.append(q)
    me = D.meshes.new("venetian mask"); me.from_pydata(V, [], F); me.polygons.foreach_set("use_smooth", [True] * len(F))
    o = obj("venetian mask", me, t, [gold]); s = o.modifiers.new("body", "SOLIDIFY"); s.thickness = .016; s.offset = 0.0
    o.rotation_euler = (0, 0, math.radians(-8)); R = o.rotation_euler.to_matrix()
    pur = lac("#6B2C91", .6, .2)
    for k, (dx, a) in enumerate(((0, 20), (.03, 40), (-.02, 0))):
        x = W - .03 + dx; f = ball("venetian feather", .055, t, pur, R @ Vector((x, -math.sqrt(RM * RM - x * x) + .02, zc + .19 + .02 * k)))
        f.scale = (.45, .45, 2.4); f.rotation_euler = (0, math.radians(a), 0)
    zt = 1.12; e = pol(radius(zt) + .07, math.radians(42), zt)
    st = R @ Vector((W * .8, -math.sqrt(RM * RM - (W * .8) ** 2) - .01, zc - .07))
    taper("venetian stick", [st, e], .016, .016, t, gold, 10); ball("venetian knob", .032, t, gold, e)


def globe(doll):
    """B14i semtex: a small globe for a head, blue sea and green land, tilted, with a brass pin at the top."""
    neck(doll); t = doll.top; R = .36

    def land(d): return 1 if math.sin(3 * d.x + 1) * math.sin(2 * d.y + .5) + .6 * math.sin(4 * d.z + 2 * d.x) > .35 else 0
    me = sphere_mesh("globe", R, land)
    for m in (lac("#2F6FB5", .45, .5), lac("#4CAF50", .6, .3)): me.materials.append(m)
    g = obj("globe", me, t); g.location = (0, 0, NECK_TOP + .33); g.rotation_euler = (0, math.radians(23), 0)
    ball("globe pin", .035, g, GOLD, (0, 0, R + .02))
    collar(doll, "globe collar", .27)


def glassball(doll):
    """B14j torpex: a clear glass ball for a head on a gold collar, a few bubbles inside."""
    neck(doll); t = doll.top; R = .36; c = Vector((0, 0, NECK_TOP + .33))
    obj("glass head", sphere_mesh("glass head", R), t, [glass("glass head", hexc("#D6ECF7"), .24)]).location = c
    collar(doll, "glass collar", .27)
    for p, r in (((.10, -.08, .08), .035), ((-.12, .05, .14), .025), ((.02, .12, -.02), .03), ((-.06, -.10, -.08), .02)):
        ball("glass bubble", r, t, glass("glass bubble", hexc("#FFFFFF"), .35), c + Vector(p))


def horns(doll):
    """B14k novichok: two red devil horns on the top of the head."""
    t = doll.top; red = lac("#B3121F", .25, 1); z = zr(.20)
    for sx in (-1, 1):
        taper("devil horn", [(sx * .17, -.02, z - .03), (sx * .26, -.04, z + .10), (sx * .30, -.05, z + .22), (sx * .25, -.05, z + .33)], .085, .01, t, red)


def strip(name, a, b, w, th, parent, m):
    """A flat band from a to b, w wide and th thick, its broad face to the front (-y)."""
    a, b = Vector(a), Vector(b); z = (b - a).normalized(); x = z.cross(Vector((0, -1, 0))).normalized(); y = z.cross(x)
    o = box(name, w, th, (b - a).length, parent, m, (0, 0, 0), 0)
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Matrix((x, y, z)).transposed().to_quaternion(); o.location = a
    return o


def medal(doll):
    """B14c champion: a 3D gold medal with a raised star, on a red ribbon round the neck; it hangs clear in front of the gold belt."""
    t = doll.top; red = lac("#B3202A", .6, .2); gold = lac("#E0B23C", .25, .6, .85); bright = lac("#F4CE5C", .2, .7, .9)
    zn = 1.29; torus("champion ribbon ring", radius(zn) + .03, .022, t, red, (0, 0, zn), n=72, rz=.03)
    for sx in (-1, 1): strip("champion ribbon", pol(radius(zn) + .045, sx * .25, zn - .01), (sx * .02, -.495, 1.19), .06, .012, t, red)
    torus("champion medal loop", .024, .008, t, gold, (0, -.495, 1.185)).rotation_euler = (math.pi / 2, 0, 0)
    zc = 1.05
    cyl("champion medal", .125, .03, t, gold, (0, -.48, zc), 48).rotation_euler = (math.pi / 2, 0, 0)
    torus("champion medal rim", .117, .013, t, gold, (0, -.51, zc), n=48).rotation_euler = (math.pi / 2, 0, 0)
    cd.slab("champion medal star", cd.star_pts(.07), 0, -.012, t, bright, (0, -.509, zc))


def crown(doll):
    """B14c2 ultimate champion: a small gold crown on the top of the head, a band with five points, pearls on the tips, red stones on the band."""
    t = doll.top; gold = lac("#E0B23C", .25, .6, .85); ruby = lac("#B3121F", .15, 1); pearl = lac("#F6F1E4", .3, .8)
    r = .24; z0 = zr(r) + .004; z1 = z0 + .13
    lathe("ultimate crown band", [(r, z0), (r + .035, z0), (r + .035, z1), (r, z1), (r, z0)], t, [gold], n=72)
    for k in range(5):
        a = k / 5 * math.tau
        cyl("ultimate crown point", .035, .12, t, gold, pol(r + .0175, a, z1 - .005), 16, r1=.006)
        ball("ultimate crown pearl", .022, t, pearl, pol(r + .0175, a, z1 + .125))
        ball("ultimate crown stone", .028, t, ruby, pol(r + .035, a + math.tau / 10, (z0 + z1) / 2))


def receiver(doll):
    """B14f GPT bot: an old black telephone receiver held at the left side of the head (-x, the side that the three-quarter cameras see) (the earpiece at the ear, the mouthpiece at
    the mouth), with a coiled cord that hangs down the left side and goes into the body at the hip."""
    t = doll.top; black = lac("#18181A", .3, .7)
    cyl("gpt earpiece", .095, .06, t, black, (-.352, 0, 1.70), 32).rotation_euler = (0, -math.pi / 2, 0)
    a = math.radians(-55)
    cyl("gpt mouthpiece", .08, .05, t, black, pol(.33, a, 1.44), 32).rotation_euler = (math.pi / 2, 0, a)
    taper("gpt handle", [(-.40, 0, 1.70), (-.47, -.10, 1.60), (-.42, -.20, 1.50), pol(.37, a, 1.44)], .042, .042, t, black, 16)
    ctl = [(-.31, -.24, 1.40), (-.40, -.15, 1.30), pol(radius(1.15) + .12, math.radians(-75), 1.15), pol(radius(1.0) + .13, math.radians(-80), 1.0),
           pol(radius(.85) + .12, math.radians(-85), .85), pol(radius(.70) + .035, math.radians(-90), .70)]
    path = cr(ctl, 24); L = [0.0]
    for p, q in zip(path, path[1:]): L.append(L[-1] + (q - p).length)
    pts = []
    for i in range(len(path)):
        tg = (path[min(len(path) - 1, i + 1)] - path[max(0, i - 1)]).normalized()
        u = tg.cross(Vector((0, 1, 0))).normalized(); v = tg.cross(u)
        w = L[i] / L[-1] * 22 * math.tau; rc = .03 * min(1, L[i] / .06, (L[-1] - L[i]) / .06)
        pts.append(path[i] + (u * math.cos(w) + v * math.sin(w)) * rc)
    taper("gpt cord", pts, .009, .009, t, black, 6)
    cyl("gpt cord socket", .035, .03, t, black, pol(radius(.70) + .008, math.radians(-90), .70), 20).rotation_euler = (math.pi / 2, 0, math.radians(-90))


def alembic(doll):
    """B14l distilled: a small glass alembic on a brass seat on the top of the head: a round flask with pale liquid, a neck, a still head,
    and a spout that goes down to the right with one drop at its end."""
    t = doll.top; brass = lac("#B8863B", .35, .4, .8); clear = glass("alembic glass", hexc("#E4F3F8"), .26)
    z0 = zr(.17); dome = [(radius(z) + .004, z) for z in [2.195 - (2.195 - z0) * k / 10 for k in range(11)]]
    lathe("alembic seat", [(1e-4, 2.204)] + dome + [(.19, z0), (.19, 2.25), (1e-4, 2.25)], t, [brass], n=48)
    fz = 2.25 + .17 - .012
    obj("alembic flask", sphere_mesh("alembic flask", .17), t, [clear]).location = (0, 0, fz)
    ball("alembic liquid", .125, t, lac("#8FD6E8", .1, 1), (0, 0, fz - .04)).scale = (1, 1, .55)
    cyl("alembic neck", .05, .13, t, clear, (0, 0, fz + .15), 24)
    torus("alembic collar", .057, .012, t, brass, (0, 0, fz + .17), n=32)
    lathe("alembic head", [(1e-4, fz + .25), (.06, fz + .26), (.10, fz + .31), (.09, fz + .37), (.04, fz + .42), (1e-4, fz + .44)], t, [clear], n=48)
    taper("alembic spout", [(.08, 0, fz + .34), (.22, 0, fz + .33), (.36, 0, fz + .25), (.44, 0, fz + .13)], .022, .014, t, clear, 12)
    ball("alembic drop", .028, t, lac("#6EC6E8", .1, 1), (.45, 0, fz + .065)).scale = (1, 1, 1.3)


def cr(ctl, k):
    """The points of a Catmull-Rom curve through ctl, k points between two control points."""
    P = [Vector(p) for p in ctl]; C = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for j in range(k):
            u = j / k; C.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return C + [P[-1]]


LOOKS = dict(B14a=jester, B14b=hacker, B14c=medal, B14c2=crown, B14d=helix, B14e=crt, B14f=receiver, B14g=dynamite, B14h=venetian,
             B14i=globe, B14j=glassball, B14k=horns, B14l=alembic)
# The base paint of each look (Alex, 2026-12-21): muted toy paint (hex, roughness, clear coat), each its own, none near a city lead colour.
BASE = dict(B14a=("#9C8FC2", .45, .35), B14b=("#45484F", .92, 0), B14c=("#4E7A5A", .45, .35), B14c2=("#6B4A73", .45, .35),
            B14d=("#A7BE98", .45, .35), B14e=("#5D7591", .45, .35), B14f=("#C89B3C", .45, .35), B14g=("#8FB3CF", .45, .35),
            B14h=("#B5654A", .45, .35), B14i=("#E0CC7A", .45, .35), B14j=("#6E2F3A", .45, .35), B14k=("#C98F96", .45, .35),
            B14l=("#7D7F45", .45, .35))
LINEUP = [["B14a", "B14b", "B14c", "B14c2", "B14d", "B14e", "B14f"], ["B14g", "B14h", "B14i", "B14j", "B14k", "B14l"]]
LEAD_DE, PAIR_DE, NEXT_DE = 20, 15, 30      # the least colour distances (CIE76 delta E) to a lead colour, to any other base, to a lineup neighbour
KINDS = ("MESH", "CURVE", "FONT")
SUFFIX = re.compile(r"\.\d{3}$")
SHEETS = {}                                 # look key: collections.Counter of the plain part names that the look makes


def plain(n): return SUFFIX.sub("", n)


def key_of(sid):
    """The look key of a scene id: "B14c2" as it is, else the first four characters."""
    return sid if sid in LOOKS else sid[:4]


def dress(doll, sid):
    """Gives the trial doll of scene sid its base paint and its look (nothing for B14n and for a doll that is not a pawn)."""
    k = key_of(sid); f = LOOKS.get(k)
    if f is None or not getattr(doll, "pawn", False): return
    m = lac(*BASE[k])
    for h in doll.halves: h.data.materials[0] = m          # the outside (slot 0); the inside stays wood
    before = {o.name for o in doll.e.children_recursive}
    f(doll)
    SHEETS.setdefault(k, collections.Counter(plain(o.name) for o in doll.e.children_recursive if o.name not in before and o.type in KINDS))
    doll.e["b14look"] = k


def lab(hx):
    """The CIE Lab colour of a hex sRGB colour (D65)."""
    c = [int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]
    X = (.4124 * c[0] + .3576 * c[1] + .1805 * c[2]) / .95047; Y = .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
    Z = (.0193 * c[0] + .1192 * c[1] + .9505 * c[2]) / 1.08883
    f = lambda v: v ** (1 / 3) if v > .008856 else 7.787 * v + 16 / 116
    return (116 * f(Y) - 16, 500 * (f(X) - f(Y)), 200 * (f(Y) - f(Z)))


def palette_faults(base=None, lead=None):
    """The base paints that break the colour rule: each look has a base, none is within LEAD_DE of a city lead colour or within PAIR_DE
    of another base, and two lineup neighbours are NEXT_DE apart at least. An empty list means the palette is good."""
    base = BASE if base is None else base; lead = cd.LEAD if lead is None else lead
    de = lambda a, b: math.dist(lab(a), lab(b)); bad = [f"{k} has no base paint" for k in LOOKS if k not in base]
    ks = sorted(base)
    for i, a in enumerate(ks):
        for c in lead:
            if de(base[a][0], c) < LEAD_DE: bad.append(f"{a} {base[a][0]} is {de(base[a][0], c):.0f} from the lead colour {c}")
        for b in ks[i + 1:]:
            if de(base[a][0], base[b][0]) < PAIR_DE: bad.append(f"{a} and {b} are {de(base[a][0], base[b][0]):.0f} apart")
    for row in LINEUP:
        for a, b in zip(row, row[1:]):
            if a in base and b in base and de(base[a][0], base[b][0]) < NEXT_DE: bad.append(f"the neighbours {a} and {b} are {de(base[a][0], base[b][0]):.0f} apart")
    return bad


def dress_city(city, sid):
    if sid[:4] == "B14m" and city.i == 5: max_warsaw(city)


def max_warsaw(d):
    """Cordite Max: the Warsaw doll with its wreath doubled (a second flower garland at the neck) and six more ribbons."""
    c = d.city; tz = d.tz; z = 1.31; R = radius(z) + .06
    torus(c + " garland ring", R, .05, tz, lac("#2E8B57", .7, .1), (0, 0, z), n=72, rz=.05)
    cols = ["#D9292F", "#FFD23F", "#FFFDF8", "#7A3E9D"]
    for k in range(16):
        ball(c + " garland flower", .085, tz, lac(cols[k % 4], .6, .3), pol(R + .01, k / 16 * math.tau, z + .035))
    rc = ["#7A3E9D", "#FFFDF8", "#D9292F", "#FFD23F", "#2E8B57", "#D9292F"]
    for k, deg in enumerate((-75, -45, -15, 15, 45, 75)):
        a = math.pi + math.radians(deg)
        h = empty(c + " ribbon", tz); h.location = pol(cd.HEAD_R + .075, a, 1.98); h.rotation_euler = (0, 0, a); d.ribbons.append(h)
        box(c + " ribbon strip", .07, .004, .50, h, cd.felt(rc[k]), (0, 0, -.50), 0)
    cd.SHEETS[d.i] |= {c + n for n in (" garland ring", " garland flower", " ribbon strip")}
