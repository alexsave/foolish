"""The looks of the B14 trial dolls (Alex, 2026-12-21): the small plain pawn of the city dolls with one or two 3D details each.
dress(doll, sid): doll is a transformer.Reader(pawn=True); sid is the scene id ("B14a" to "B14n"). B14c, B14f, B14l and B14n keep the doll as it is.
dress_city(city, sid): B14m Cordite Max is the Warsaw city doll with its props doubled (the scene owns the paper MAX crown).
All points are in pawn units (the pawn is 2.20 high, citydolls.PAWN_S); the top half of the Reader has its origin at 0, so doll.top takes them as they are.
A look that replaces the head cuts the top half down to the neck (neck()) and removes the face ball.
Wired by KD5: shelf.TrialStage dresses its doll, trial_g2.Run dresses the city doll; tests/b14_dolls_scene.py renders the lineup."""
import math

import bpy
from mathutils import Vector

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


def paint(doll, m):
    for h in doll.halves: h.data.materials[0] = m; h.data.materials[1] = m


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
    """B14b hacker: a charcoal hoodie (body and hood), the face in shadow, glossy black glasses with a silver bar, two white cords."""
    t = doll.top; cloth = lac("#2B2D33", .85, 0); paint(doll, cloth)
    c = Vector((0, .03, 1.67)); Rx, Ry, Rz = .43, .44, .62
    V, F, nu, nv = [], [], 64, 32
    for j in range(nv + 1):
        th = math.pi * j / nv
        for i in range(nu):
            ph = math.tau * i / nu; V.append(Vector((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th))))

    def keep(d): return not (d.z < -.55 or (d.y < -.62 and -.6 < d.z < .62))
    for j in range(nv):
        for i in range(nu):
            q = (j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i)
            if keep(sum((V[k] for k in q), Vector()).normalized()): F.append(q)
    me = D.meshes.new("hood"); me.from_pydata([tuple(c + Vector((d.x * Rx, d.y * Ry, d.z * Rz))) for d in V], [], F)
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    h = obj("hood", me, t, [cloth]); s = h.modifiers.new("cloth", "SOLIDIFY"); s.thickness = .03; s.offset = 0.0
    doll.face.data.materials[0] = lac("#2A2830", .9, 0)
    fc, fr = Vector((0, -.22, cd.HEAD_Z + .032)), .19
    black, silver = lac("#050506", .08, 1), lac("#C9CDD3", .25, .5, .9)
    ends = []
    for sx in (-1, 1):
        x, z = sx * .075, fc.z + .03; p = Vector((x, fc.y - math.sqrt(fr * fr - x * x - .03 ** 2) - .012, z))
        ball("hacker lens", .068, t, black, p).scale = (1, .32, .62); ends.append(p)
    taper("hacker bar", [ends[0] + Vector((-.06, .01, .035)), (0, ends[0].y - .006, ends[0].z + .045), ends[1] + Vector((.06, .01, .035))], .011, .011, t, silver, 8)
    for sx in (-1, 1):
        d = Vector((sx * .30, -.80, -.52)).normalized(); p = c + Vector((d.x * Rx, d.y * Ry, d.z * Rz))
        pts = [p] + [pol(radius(z) + .025, math.atan2(p.x, -p.y), z) for z in (p.z - .12, p.z - .24, p.z - .34)]
        taper("hoodie cord", pts, .014, .014, t, lac("#F2F2EE", .6, 0), 8); ball("hoodie cord tip", .024, t, silver, pts[-1])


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


LOOKS = dict(B14a=jester, B14b=hacker, B14d=helix, B14e=crt, B14g=dynamite, B14h=venetian, B14i=globe, B14j=glassball, B14k=horns)


def dress(doll, sid):
    """Gives the trial doll of scene sid its look (nothing for c, f, l, n and for a doll that is not a pawn)."""
    f = LOOKS.get(sid[:4])
    if f and getattr(doll, "pawn", False): f(doll)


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
