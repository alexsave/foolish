"""The mechanism inside an open doll, layout M (STORYBOARD 6.5). Package P-H owns this file.

Coordinates are stage units: the disc has radius 1 and sits on the rim of the open lower half; its top is at z .05.
One stage unit is UNIT rig units. stage.at(x, y, z) gives a stage point in rig units, for cards and flights.

A scene makes the parts in build():      st = kit.machine("stage"); st.make(11)
and shows them in pose():                kit.stage(t, open=op); st.place(op); st.dress(11); st.turn(a)

The loop wheel has real teeth. The punch, the hub and the door wheel mesh with it, so turn() moves them all.
The wheel runs clockwise (a goes down). In that order the carriage meets: door, shelf, seed, worker 1, punch, hub, door.
STOP gives the angle of the wheel for each of them."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import cam, cards, mats, mesh, props, state
from .actor import Actor
from .ease import cl, lerp, outb, ring_down, seg, sm
from .mats import BLUE, BRASS, CREAM, FELT, GLOW, GLOWB, GOLD, INK, LABEL, RED, STEEL, WOOD, hexc, mat
from .mesh import ball, box, empty, lathe, obj, ring, text
from .world import RIG

D = bpy.data
UNIT = .80                              # one stage unit in rig units
TOP = .05                               # the top of the disc
VIEW = (-8, 34, 3.8, (-.10, -.04, 1.19), 42)                # the camera that shows the whole stage over the caption
RUBY = mat("ruby", hexc("#c4062a"), 0, .08, 1, emit=(1, .01, .04), es=.25)
BLUED = mat("blued", (.03, .09, .46), 1, .22)
MATT = mat("sign black", (.012, .010, .010), 0, 1, 0)
PLATE = mat("mainplate", hexc("#0a1a38"), .10, .62, 0)
M = {                                   # where each part stands
    "loop": (0, -.40, TOP), "seed": (.16, .38, TOP), "drum": (-.50, .30, TOP), "press": (-.50, .30, TOP), "wal": (-.80, -.06, TOP), "door": (-.64, -.60, TOP),
    "hub": (.3125, -.6622, TOP), "punch": (.56, -.2687, TOP), "collar": (.56, -.2687, TOP), "shelf": (-.54, -.12, TOP), "post0": (0, -.40, TOP), "post1": (.62, .42, TOP),
    "worker1": (.45, .08, TOP), "worker2": (.68, .20, TOP), "flusher": (.62, .52, TOP), "checkpointer": (-.81, -.30, TOP), "clock": (0, .18, TOP),
}
REST = {11: {"checkpointer": (-.12, .70, TOP)}, 12: {"worker1": (.40, .26, TOP), "flusher": (.62, .18, TOP), "checkpointer": (.84, .30, TOP)}}
REST[13] = REST[12]
ON = {10: "door loop seed worker1 worker2 drum press wal checkpointer hub", 11: "door loop seed worker1 worker2 drum punch tape shelf flusher checkpointer hub",
      12: "door loop seed worker1 drum punch tape shelf flusher checkpointer hub post0 post1 collar"}
ON[13] = ON[12]


def on(k): return []                    # the doll is closed at a handover, so nothing stands around it


# ---------------------------------------------------------------- gears
MOD = .012                              # tooth size of every gear: pitch radius = teeth * MOD / 2
def pr(n): return n * MOD / 2


def gear_mesh(name, n, h=.036, inner=None):
    """A toothed ring that lies flat: n teeth, the first one at +x. inner is the radius of the hole."""
    r = pr(n); inner = r * .74 if inner is None else inner
    prof = ((-.30, r - 1.15 * MOD), (-.235, r), (-.13, r + .9 * MOD), (.13, r + .9 * MOD), (.235, r), (.30, r - 1.15 * MOD), (.5, r - 1.15 * MOD))
    out = [(math.tau * (i + f) / n, q) for i in range(n) for f, q in prof]; c = MOD * .22; L = len(out)
    V = [(q * math.cos(a), q * math.sin(a), 0) for a, q in out] + [(q * math.cos(a), q * math.sin(a), h - c) for a, q in out] + [((q - c) * math.cos(a), (q - c) * math.sin(a), h) for a, q in out]
    V += [((inner + c) * math.cos(a), (inner + c) * math.sin(a), h) for a, _ in out] + [(inner * math.cos(a), inner * math.sin(a), h - c) for a, _ in out] + [(inner * math.cos(a), inner * math.sin(a), 0) for a, _ in out]
    F = [(j * L + i, j * L + (i + 1) % L, (j + 1) % 6 * L + (i + 1) % L, (j + 1) % 6 * L + i) for j in range(6) for i in range(L)]
    me = D.meshes.new(name); me.from_pydata(V, [], F); me.update(); return me


def gear(name, n, parent, m, loc=(0, 0, 0), h=.036, spokes=4, bore=.02, rot=(0, 0, 0), jewel=True):
    """A watch wheel: teeth, spokes, a collet and a ruby. Turn the object that comes back around its own z: spin(g, a)."""
    e = empty(name, parent); e.location = loc; e.rotation_euler = rot; g = empty(name + "_g", e); r = pr(n)
    inner = r * .78 if spokes else bore
    obj(name + "_t", gear_mesh(name, n, h, inner), g, [m])
    for i in range(spokes):
        b = box(name + "_s", inner * 1.02 - bore * .6, r * .10 + .006, h * .7, g, m, bev=.003); a = i / spokes * math.tau; q = (inner * 1.02 + bore * .6) / 2; b.location = (q * math.cos(a), q * math.sin(a), h * .12); b.rotation_euler = (0, 0, a)
    if spokes: lathe(name + "_c", [(bore, 0), (bore * 1.9, 0), (bore * 1.9, h * 1.05), (bore * 1.6, h * 1.25), (bore, h * 1.25), (bore, 0)], g, [m], n=32)
    if jewel: lathe(name + "_j", [(bore, 0), (bore, h * 1.3), (bore * .75, h * 1.5), (bore * .3, h * 1.42), (1e-4, h * 1.36)], e, [RUBY], n=24)
    e["n"] = n; return g


def meshed(phi, a1, n1, n2):
    """The turn of gear 2 that fits gear 1 at turn a1. phi is the direction from gear 1 to gear 2."""
    return phi + math.pi - math.pi / n2 + n1 * (phi - a1) / n2


def rack(name, n, parent, m, w=.05, d=.036):
    """A vertical toothed bar: n teeth to +x, the pitch line at x 0, the first tooth at z 0."""
    p = math.pi * MOD; pts = []
    for i in range(n): pts += [(-1.15 * MOD, (i - .30) * p), (0, (i - .235) * p), (.9 * MOD, (i - .13) * p), (.9 * MOD, (i + .13) * p), (0, (i + .235) * p), (-1.15 * MOD, (i + .30) * p)]
    L = len(pts); V = [(x, y, z) for y in (-d / 2, d / 2) for x, z in pts] + [(-w, y, z) for y in (-d / 2, d / 2) for _, z in pts]
    F = []
    for i in range(L - 1): F += [(i, i + L, i + L + 1, i + 1), (i, i + 1, i + 2 * L + 1, i + 2 * L), (i + L, i + 3 * L, i + 3 * L + 1, i + L + 1), (i + 2 * L, i + 2 * L + 1, i + 3 * L + 1, i + 3 * L)]
    F += [(0, 2 * L, 3 * L, L), (L - 1, 2 * L - 1, 4 * L - 1, 3 * L - 1)]
    me = D.meshes.new(name); me.from_pydata(V, [], F); me.update(); return obj(name, me, parent, [m])


def screw(parent, loc, r=.018):
    lathe("screw", [(r, 0), (r, .008), (r * .8, .013), (1e-4, .013)], parent, [BLUED], loc, 20); box("slot", r * 1.5, r * .22, .002, parent, INK, (loc[0], loc[1], loc[2] + .0125), 0).rotation_euler = (0, 0, loc[0] * 9)


# ---------------------------------------------------------------- the stage
N_LOOP, N_HUB, N_PUNCH, N_DOOR = 48, 20, 16, 16
DIR = lambda a: (math.sin(a), -math.cos(a))             # the angle a of the wheel: 0 is the front, up is toward +x
HUB_A, PUNCH_A, DOOR_A = math.radians(50), math.radians(110), math.radians(-72)
STOP = dict(door=DOOR_A, shelf=math.radians(-117), seed=math.radians(-168), worker1=math.radians(-223), punch=PUNCH_A - math.tau, hub=HUB_A - math.tau)


class Stage(Actor):
    """The disc with the main plate of a watch. place(op) lifts it out of the lower half as the doll opens by op."""
    def __init__(self, key="stage"):
        super().__init__(key, (0, 0, .97)); e = self.e; e.scale = (UNIT,) * 3
        lathe("st", [(1e-4, 0), (.97, 0), (1.0, .025), (1.0, TOP), (.955, TOP), (.945, .044), (1e-4, .044)], e, [INK], n=96); ring("sr", 1.0, .022, e, GOLD, (0, 0, .05), n=96)
        lathe("mp", [(.925, .043), (.925, .049), (.92, TOP), (1e-4, TOP)], e, [PLATE], n=96)
        for r, w in ((.905, .004), (.885, .0025)): ring("sg", r, w, e, GOLD, (0, 0, TOP), n=96)
        for i in range(12): a = (i + .5) / 12 * math.tau; screw(e, (.955 * math.sin(a), -.955 * math.cos(a), .046), .016)
        self.train = []                 # (gear, teeth, direction from the loop wheel)

    def place(self, op=1.0):
        """Below op 0.02 the stage is inside the closed doll and is hidden."""
        self.e.location = (0, 0, .1 + .87 * op); s = UNIT * (.5 + .5 * op); self.e.scale = (s, s, s); state.vis(self.e, op > .02)

    def at(self, x, y=None, z=None):
        """A stage point in rig units, with the open doll."""
        p = Vector(x) if y is None else Vector((x, y, TOP if z is None else z)); return Vector((0, 0, .97)) + p * UNIT

    def make(self, k):
        """Makes every part that build k has. Call it in build()."""
        return [get(n) for n in ON[k].split()]

    def dress(self, k, skip=()):
        """Puts the parts of build k at rest. A part of skip stays hidden; move a part after this call."""
        for n in ON[k].split():
            if n in skip: continue
            a = get(n); a.put(loc=REST.get(k, {}).get(n))
            if n == "press": a.press(0)
            if n == "tape": a.run(0)
        return self

    def turn(self, a):
        """The loop wheel at angle a, with every gear that meshes with it."""
        get("loop").turn(a)

    def mesh(self, name, n, a, m, parent=None, loc=None, **kw):
        """A gear of n teeth that meshes with the loop wheel at wheel angle a. Returns it; its centre is gear.seat."""
        d = pr(N_LOOP) + pr(n); x, y = DIR(a); c = (M["loop"][0] + x * d, M["loop"][1] + y * d, TOP + .030)
        g = gear(name, n, parent or self.e, m, c if loc is None else loc, **kw); self.train.append((g, n, math.atan2(y, x))); return g


# ---------------------------------------------------------------- the parts
class Loop(Actor):
    """The event loop: a wheel with a carriage on its rim. turn(a) sets the wheel and its train. One turn is one pass."""
    def __init__(self, st):
        super().__init__("loop", M["loop"], (0, -pr(N_LOOP), .10), (0, 0, .03), parent=st.e, lsize=.062, plate_at=(-.10, -.40, 0), tilt=.6); self.st = st; e = self.e
        self.wheel = gear("lw", N_LOOP, e, BRASS, (0, 0, .030), h=.040, spokes=5, bore=.070, jewel=False)
        w = self.wheel; ring("lg", pr(N_LOOP) * .86, .006, w, GLOWB, (0, 0, .042), n=72)
        lathe("la", [(.068, -.03), (.068, .060), (.046, .078), (1e-4, .078)], e, [STEEL], n=32); self.arbor = D.objects["la"]
        c = self.carriage = empty("carriage", w); c.location = (0, -pr(N_LOOP) * .90, .040); state.name("carriage", c)
        box("cb", .135, .070, .022, c, GOLD, (0, 0, 0), .006); box("cs", .120, .012, .050, c, GOLD, (0, .014, .018), .004); box("cs", .120, .012, .030, c, GOLD, (0, -.014, .018), .004)
        for x in (-.058, .058): ball("cl", .012, c, GLOW, (x, -.024, .024))
        self.a = 0.0

    def turn(self, a):
        self.a = a; self.wheel.rotation_euler = (0, 0, a)
        for g, n, phi in self.st.train: g.rotation_euler = (0, 0, meshed(phi, a, N_LOOP, n))

    def seat(self, a=None, z=.165):
        """Where the middle of a card on the carriage is, in rig units. The card stands in the slot."""
        x, y = DIR(self.a if a is None else a); q = pr(N_LOOP) * .90; m = Vector(M["loop"]) + (self.e.location - self.loc); return self.st.at(m.x + x * q, m.y + y * q, m.z + .030 + z)


class Drum(Actor):
    """SQLite: three platters. spin(a) turns them; .glow is a bright ring that a pose may show."""
    H = .36
    def __init__(self, st):
        super().__init__("drum", M["drum"], (0, -.22, .3), (0, 0, .2), parent=st.e, lsize=.062, plate_at=(.03, -.27, .03), tilt=.35); e = self.e; self.disks = []
        for i in range(3):
            g = empty("dd", e); g.location = (0, 0, i * .12); self.disks.append(g)
            lathe("dr", [(1e-4, 0), (.205, 0), (.22, .012), (.22, .088), (.205, .10), (1e-4, .10)], g, [BLUE], n=56); ring("drr", .213, .007, g, GOLD, (0, 0, .10), n=56)
            for j in range(16): a = j / 16 * math.tau; box("dt", .007, .006, .03 if j % 4 else .055, g, GOLD, (.2205 * math.sin(a), -.2205 * math.cos(a), .05 - (.015 if j % 4 else .0275)), 0).rotation_euler = (0, 0, a)
        lathe("dx", [(.16, .098), (.16, .122)], e, [STEEL], n=40); lathe("dx", [(.16, .218), (.16, .242)], e, [STEEL], n=40)
        self.glow = state.hidden(ring("dg", .232, .010, e, GLOWB, (0, 0, .170)))
    def spin(self, a):
        for i, g in enumerate(self.disks): g.rotation_euler = (0, 0, a * (1, -1, 1)[i])


class Press(Actor):
    """The group commit press over the drum. press(x) pulls the lever: 0 is up, 1 is down. Lever wheel, pinion and rack really mesh.
    tray(i, out) slides tray 0 or 1 out of the press; bed(i, out) is where a card on it lies, in rig units."""
    A0, A1, TRAVEL_N = math.radians(38), math.radians(-57), 20
    BED, GY, GZ = .385, -.075, .70
    def __init__(self, st):
        super().__init__("press", M["press"], (0, -.10, .42), (0, 0, .55), parent=st.e, lsize=.06, plate_at=(0, -.34, 0), tilt=.6); self.st = st; e = self.e
        box("pb", .50, .31, .024, e, STEEL, (0, 0, self.BED - .024), .006); box("pbe", .52, .33, .010, e, GOLD, (0, 0, self.BED - .024), .004)
        for x in (-.285, .285):
            lathe("pc", [(.034, 0), (.034, .012), (.020, .024), (.016, .05), (.016, self.GZ + .05)], e, [GOLD], (x, .02, 0), 24); lathe("pn", [(.026, 0), (.026, .02), (.012, .035), (1e-4, .038)], e, [BLUED], (x, .02, self.GZ + .075), 6, smooth=False)
        box("ph", .64, .085, .075, e, BLUE, (0, .02, self.GZ), .014); box("phg", .645, .078, .010, e, GOLD, (0, .02, self.GZ + .032), .003)
        self.ram = empty("ram", e); g = self.ram
        rk = rack("rk", 11, g, STEEL); rk.location = (.025, self.GY, .055); box("rb", .052, .03, .05, g, STEEL, (0, self.GY + .0, .035), .004)
        box("pp", .44, .27, .042, g, GOLD, (0, 0, 0), .010); box("pp2", .41, .24, .012, g, RED, (0, 0, -.008), .003)
        for x in (-.17, .17): lathe("pr", [(.011, .04), (.011, .42)], g, [STEEL], (x, .02, 0), 16)
        up = (math.pi / 2, 0, 0)        # a gear that stands: its own z points to the camera
        self.n2, self.n1 = 14, self.TRAVEL_N; x2 = .025 + pr(self.n2); x1 = x2 + pr(self.n1) + pr(self.n2); z = self.GZ + .037
        self.pinion = gear("pg", self.n2, e, BRASS, (x2, self.GY + .018, z), h=.036, spokes=0, bore=.016, rot=up); self.lever = gear("lg", self.n1, e, BRASS, (x1, self.GY + .018, z), h=.036, spokes=5, bore=.018, rot=up)
        box("pa", .10, .05, .045, e, BLUE, (x1 + .0, .0, z - .0225), .01); self.x1, self.z1 = x1, z
        L = self.LEN = .27; h = empty("lh", self.lever); h.rotation_euler = (0, 0, 0)
        self.fit = 0.0; self.press(0); self.fit = (meshed(0, self.pinion.rotation_euler.z, self.n2, self.n1) - self.A0) % (math.tau / self.n1); h.rotation_euler = (0, 0, -self.fit)      # the teeth fit, the arm keeps its angle
        b = box("lb", L, .020, .016, h, STEEL, (L / 2 + .02, 0, .040), .005); ball("lk", .030, h, RED, (L + .03, 0, .048)); ring("lkr", .022, .006, h, GOLD, (L + .004, 0, .048), (0, math.pi / 2, 0), 20)
        self.trays = []
        for i in (0, 1):
            t = empty(f"tray{i}", e); self.trays.append(t); state.name(f"card_tray{i + 1}", t)
            box("tb", .205, .255, .008, t, GOLD, (0, 0, 0), .003)
            for x, y, sx, sy in ((0, .125, .205, .008), (0, -.125, .205, .008), (.1, 0, .008, .255), (-.1, 0, .008, .255)): box("tl", sx, sy, .018, t, GOLD, (x, y, .004), .003)
        self.x = 0.0; self.tray(0); self.tray(1)

    def press(self, x):
        """x from 0 to 1. The plate is .012 over the cards at 1."""
        self.x = x; a = self.angle(x); low = self.BED + .036; down = pr(self.n1) * (self.A0 - a); zr = low + pr(self.n1) * (self.A0 - self.A1) - down
        self.ram.location = (0, 0, zr); self.lever.rotation_euler = (0, 0, a + self.fit)
        # The pinion follows the rack: the tooth of the rack at height z fits a gap of the pinion at its -x side.
        p = math.pi * MOD; phase = (self.z1 - (zr + .055)) / p; self.pinion.rotation_euler = (0, 0, math.pi + math.tau / self.n2 * (phase - .5))
        return self

    def angle(self, x): return lerp(self.A0, self.A1, x)
    def tray(self, i, out=0.0):
        self.trays[i].location = self.tray_at(i, out)
    def tray_at(self, i, out=0.0): return Vector(((-.112, .112)[i], -.0 - .34 * out, self.BED + .05 * math.sin(math.pi * cl(out)) * .4))
    def bed(self, i, out=0.0):
        p = Vector(M["press"]) + self.tray_at(i, out); return self.st.at(p.x, p.y, p.z + .016)
    def handle(self, x=None):
        """The red ball of the lever, in stage units."""
        a = self.angle(self.x if x is None else x); q = self.LEN + .03; p = Vector(M["press"]) + Vector((self.x1 + q * math.cos(a), self.GY - .03, self.z1 + q * math.sin(a))); return p


class Wal(Actor):
    """The write-ahead log: a tray of thin sheets. fill(n) shows n sheets; the last one may be a part, and then it falls."""
    N = 16
    def __init__(self, st):
        super().__init__("wal", M["wal"], (0, 0, .1), (0, 0, .06), rot=(0, 0, .30), parent=st.e, lsize=.058, plate_at=(-.02, -.20, 0), tilt=.6); e = self.e
        box("wb", .25, .29, .014, e, WOOD, (0, 0, .0), .005)
        for x, y, sx, sy in ((0, .14, .25, .014), (.12, 0, .014, .29), (-.12, 0, .014, .29)): box("wl", sx, sy, .07, e, WOOD, (x, y, 0), .004); box("wg", sx + .002, sy + .002, .006, e, GOLD, (x, y, .068), .002)
        self.sheets = [state.hidden(self._sheet(e, i)) for i in range(self.N)]; self.home = [Vector((.004 * math.sin(i * 2.4), .004 * math.cos(i * 3.7), .018 + i * .0085)) for i in range(self.N)]
    def _sheet(self, e, i):
        g = empty("sheet", e); box("sh", .20, .245, .006, g, CREAM, (0, 0, 0), .001)
        for j in range(5): box("sl", (.15, .11, .14, .09, .15)[j], .010, .0015, g, BLUE, (-.02 if j % 2 else 0, .085 - j * .042, .0055), 0)
        return g
    def fill(self, n):
        for i, (s, h) in enumerate(zip(self.sheets, self.home)):
            x = cl(n - i); state.vis(s, x > 0); s.location = h + Vector((.10, .12, .42)) * (1 - x) ** 2; s.rotation_euler = (.5 * (1 - x), .3 * (1 - x), .05 * math.sin(i * 1.7) + .6 * (1 - x))


class Door(Actor):
    """Port 8080: an arch on the edge with two leaves. open(x) swings them in."""
    TURN = math.radians(-34)
    def __init__(self, st):
        super().__init__("door", M["door"], (0, -.02, .17), (0, 0, .18), rot=(0, 0, self.TURN), parent=st.e, lsize=.062, plate_at=(0, -.10, 0), tilt=.6); e = self.e; w, h = .125, .20
        pts = [(w, 0), (w, h)] + [(w * math.cos(a / 12 * math.pi), h + w * math.sin(a / 12 * math.pi)) for a in range(13)] + [(-w, h), (-w, 0)]
        for nm, r, m, y in (("da", .026, GOLD, 0), ("db", .012, mats.ORANGE, -.028)):
            c = D.curves.new(nm, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 4; s = c.splines.new("POLY"); s.points.add(len(pts) - 1)
            for p, q in zip(s.points, pts): p.co = (q[0], y, q[1], 1)
            o = D.objects.new(nm, c); bpy.context.scene.collection.objects.link(o); o.parent = e; c.materials.append(m)
        for x in (-w, w): lathe("df", [(.044, 0), (.044, .016), (.030, .030), (1e-4, .030)], e, [GOLD], (x, 0, 0), 24)
        ball("dk", .026, e, RUBY, (0, -.005, h + w + .036)); self.leaf = []
        for s in (-1, 1):
            g = empty("leaf", e); g.location = (s * (w - .026), 0, 0); self.leaf.append((g, s)); box("lf", w - .030, .014, h + .045, g, BLUE, (-s * (w - .030) / 2, 0, .012), .004); box("lf2", w - .062, .016, h - .02, g, GOLD, (-s * (w - .030) / 2, 0, .045), .003); box("lf3", w - .072, .018, h - .03, g, BLUE, (-s * (w - .030) / 2, 0, .050), .003)
        st.mesh("dw", N_DOOR, DOOR_A, STEEL, spokes=4, bore=.016)
    def open(self, x):
        for g, s in self.leaf: g.rotation_euler = (0, 0, -s * 1.75 * x)


class Hub(Actor):
    """The push hub: a bell on a wheel that meshes with the loop. ring(s) rings it, s seconds after the stroke."""
    def __init__(self, st):
        super().__init__("hub", M["hub"], (0, -.08, .22), (0, 0, .20), parent=st.e, lsize=.062, plate_at=(.12, -.18, 0), tilt=.6); e = self.e
        st.mesh("hw", N_HUB, HUB_A, GOLD, spokes=0, bore=.03, jewel=False)
        lathe("hp", [(.07, .072), (.07, .084), (.018, .10), (.016, .34), (1e-4, .34)], e, [STEEL], (0, .0, 0), 28); g = self.bell = empty("hb", e); g.location = (0, 0, .335)
        lathe("hbl", props.smooth_prof([(.112, -.205), (.094, -.18), (.072, -.11), (.055, -.04), (.018, -.004), (1e-4, 0)], 3), g, [GOLD], n=48); ring("hbr", .107, .006, g, RED, (0, 0, -.196), n=48); ball("hbt", .020, g, RUBY, (0, 0, .012))
        self.glow = state.hidden(ring("hg", .145, .006, e, GLOW, (0, 0, .13), n=48))
    def ring(self, s):
        """Returns the size of the swing."""
        x = ring_down(s, 22, 2.6); self.bell.rotation_euler = (.30 * x, .12 * x, 0)
        if 0 <= s < .7: state.vis(self.glow, True); q = 1 + 1.4 * sm(s / .7); self.glow.scale = (q, q, 1 - s / .75); self.glow.location = (0, 0, .13)
        return x


class Punch(Actor):
    """The punch head of the journal. hit(x): 0 is up, 1 is through the paper. Its wheel meshes with the loop and feeds the tape."""
    def __init__(self, st):
        super().__init__("punch", M["punch"], (0, -.02, .22), (0, 0, .16), parent=st.e, lsize=.062, plate_at=(0, -.24, 0), tilt=.6); e = self.e
        st.mesh("pw", N_PUNCH, PUNCH_A, STEEL, spokes=4, bore=.016)
        box("ub", .15, .27, .030, e, STEEL, (0, 0, 0), .006); box("ud", .05, .16, .004, e, INK, (0, 0, .030), 0)
        for y in (-.115, .115): lathe("uc", [(.022, .03), (.022, .04), (.013, .05), (.013, .30)], e, [GOLD], (0, y, 0), 20)
        box("ut", .060, .28, .036, e, BLUE, (0, 0, .290), .010); box("utg", .064, .285, .007, e, GOLD, (0, 0, .304), .002)
        g = self.head = empty("uh", e); lathe("us", [(1e-4, 0), (.020, 0), (.020, .30), (1e-4, .30)], g, [STEEL], (0, 0, .085), 28); box("uf", .080, .170, .040, g, GOLD, (0, 0, .060), .007)
        for i in range(4): lathe("un", [(1e-4, .030), (.0085, .030), (.0085, .062)], g, [STEEL], (0, -.051 + i * .034, 0), 12)
        ball("uk", .030, g, RED, (0, 0, .400)); lathe("ukr", [(.020, .365), (.032, .367), (.032, .378), (.020, .380)], g, [GOLD], n=24); self.hit(0)
    def hit(self, x): self.head.location = (0, 0, .085 * (1 - x) - .004 * x)


class Tape(Actor):
    """The journal: paper tape from the punch over the edge and along the floor, in rig units. One record is one group of real holes.
    run(n, out): n records are on the tape (a part of one moves the paper under the punch); out is the length that has run out, up to .length."""
    PITCH, HALF, U0 = .085, .064, .05       # rig units; U0 is the place of the punch along the tape
    SHORT = 1.80                            # the tape ends on the floor beside the doll, so it stays clear of the caption
    PTS = [(.40, -.215, 1.052), (.50, -.215, 1.052), (.62, -.215, 1.052), (.76, -.222, 1.050), (.875, -.245, .99), (.945, -.30, .82), (.985, -.40, .52), (1.04, -.56, .20), (1.16, -.84, .03), (1.30, -1.20, .012), (1.22, -1.62, .010), (.78, -1.88, .010), (.2, -1.80, .010),
           (-.45, -1.62, .010), (-1.05, -1.75, .010), (-1.5, -2.15, .010), (-1.0, -2.62, .010), (.3, -2.52, .010), (1.6, -2.80, .010), (3.2, -2.45, .010), (5.2, -3.0, .010)]
    def __init__(self):
        P = [Vector(p) for p in self.PTS]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; pts = []
        for i in range(1, len(P) - 2):
            a, b, c, d = P[i - 1:i + 3]
            for j in range(16): u = j / 16; pts.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
        V, F, U, acc, side = [], [], [], 0.0, Vector((0, 1, 0))
        for i, p in enumerate(pts):
            t = pts[min(i + 1, len(pts) - 1)] - pts[max(0, i - 1)]; s = Vector((-t.y, t.x, 0))
            if s.length > 1e-5: side = s.normalized()
            if i: acc += (p - pts[i - 1]).length
            for q in (-1, 1): V.append(p + side * self.HALF * q); U.append((acc, (q + 1) / 2))
        for i in range(len(pts) - 1): F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
        self.length = acc; me = D.meshes.new("tape"); me.from_pydata(V, [], F); uv = me.uv_layers.new(name="UVMap").data
        for f in me.polygons:
            f.use_smooth = True
            for li in f.loop_indices: uv[li].uv = U[me.loops[li].vertex_index]
        self.path = pts; o = obj("tape", me, RIG, [self._paper()]); super().__init__("tape", e=state.hidden(o), centre=self.PTS[3], port=self.PTS[1], lsize=.10, plate_at=(1.75, -1.35, .02), tilt=.6)
        o.modifiers.new("th", "SOLIDIFY").thickness = .003

    def _paper(self):
        m = mat("tape", hexc("#f6e8c8"), 0, .55); nt = m.node_tree; nd, ln = nt.nodes, nt.links
        def N(op, a, b=0.0, c=0.0):
            x = nd.new("ShaderNodeMath"); x.operation = op
            for i, v in enumerate((a, b, c)):
                if isinstance(v, (int, float)): x.inputs[i].default_value = v
                else: ln.new(v, x.inputs[i])
            return x.outputs[0]
        def val(nm, v): x = nd.new("ShaderNodeValue"); x.name = nm; x.outputs[0].default_value = v; return x.outputs[0]
        uv = nd.new("ShaderNodeUVMap"); sp = nd.new("ShaderNodeSeparateXYZ"); ln.new(uv.outputs[0], sp.inputs[0]); u, v = sp.outputs[0], sp.outputs[1]
        self._n, self._out = val("n", 0), val("out", 99.0)
        q = N("ADD", self._n, N("DIVIDE", N("SUBTRACT", self.U0, u), self.PITCH)); rec = N("FLOOR", q); c = N("MULTIPLY", N("FRACT", q), 5.0); r = N("MULTIPLY", v, 6.0); ci, ri = N("FLOOR", c), N("FLOOR", r)
        cb = nd.new("ShaderNodeCombineXYZ"); ln.new(rec, cb.inputs[0]); ln.new(ci, cb.inputs[1]); ln.new(ri, cb.inputs[2]); wn = nd.new("ShaderNodeTexWhiteNoise"); ln.new(cb.outputs[0], wn.inputs[0])
        dx, dy = N("SUBTRACT", N("FRACT", c), .5), N("SUBTRACT", N("FRACT", r), .5); dot = N("LESS_THAN", N("ADD", N("MULTIPLY", dx, dx), N("MULTIPLY", dy, dy)), .13)
        field = N("MULTIPLY", N("LESS_THAN", ci, 3.5), N("MULTIPLY", N("GREATER_THAN", ri, .5), N("LESS_THAN", ri, 4.5))); bit = N("GREATER_THAN", N("ADD", N("LESS_THAN", wn.outputs[0], .55), N("LESS_THAN", ci, .5)), .5)
        there = N("MULTIPLY", N("GREATER_THAN", rec, -.5), N("GREATER_THAN", self._n, .001)); hole = N("MULTIPLY", N("MULTIPLY", dot, field), N("MULTIPLY", bit, there))
        ln.new(N("MULTIPLY", N("SUBTRACT", 1.0, hole), N("LESS_THAN", u, self._out)), nd["Principled BSDF"].inputs["Alpha"]); return m

    def run(self, n, out=None):
        """The tape goes out as the stage comes up, and back in as it sinks, so a closed doll has no tape."""
        up = sm(seg((get("stage").e.location.z - .1) / .87, .80, 1.0)); self._n.default_value = n; self._out.default_value = self.length * up if out is None else min(out, self.length * up); state.vis(self.e, up > .001); return self
    def spot(self, i, n):
        """Where record i is when n records are on the tape, in rig units."""
        u = cl((self.U0 + (n - i - .5) * self.PITCH) / self.length) * self.length; acc = 0.0
        for a, b in zip(self.path, self.path[1:]):
            d = (b - a).length
            if acc + d >= u: return a.lerp(b, (u - acc) / max(d, 1e-9))
            acc += d
        return self.path[-1].copy()


class Shelf(Actor):
    """A game that stays in memory: a small brass table on a shelf. cards(n) shows n cards on it: the second one is the move of the film."""
    def __init__(self, st):
        super().__init__("shelf", M["shelf"], (0, -.02, .26), (0, 0, .20), parent=st.e, lsize=.058, plate_at=(0, -.22, 0), tilt=.6); e = self.e
        lathe("sf", [(.075, 0), (.075, .014), (.030, .030), (.018, .07), (.018, .15), (.05, .175), (.150, .185), (.162, .195), (.162, .212), (.150, .218), (1e-4, .218)], e, [BRASS], n=56); lathe("sff", [(1e-4, .2195), (.140, .2195)], e, [FELT], n=48); ring("sfr", .150, .009, e, GOLD, (0, 0, .219), n=56)
        self.glow = state.hidden(ring("sfg", .172, .007, e, GLOW, (0, 0, .205), n=56)); self.c = []
        for i, c in enumerate(("AS", "AH")): o = state.hidden(obj("sfc", cards.small(c), e, loc=((-.045, .050)[i], (.02, .01)[i], .224 + .003 * i))); o.scale = (.42,) * 3; o.rotation_euler = (0, 0, (.1, -.1)[i]); self.c.append(o)
        self.cards(1)
    def cards(self, n):
        for i, o in enumerate(self.c): state.vis(o, i < n)
    def put(self, *a, **kw): super().put(*a, **kw); self.cards(1); return self


class Post(Actor):
    """CPU 0 goes through the bearing of the loop wheel. CPU 1 is a round bench; slot(i) is a place on it. up(x) raises a post out of the plate."""
    def __init__(self, st, n):
        self.n = n; super().__init__(f"post{n}", M[f"post{n}"], (0, 0, .3), (0, 0, .2), parent=st.e, lsize=.075, plate_at=((0, -.075, .25), (0, -.05, .50))[n], tilt=.35); e = self.e; g = self.g = empty("pog", e); h = (.30, .55)[n]
        lathe("po", ([(.049, -.06), (.049, h * .55)] if n else [(.068, -.06), (.068, .085), (.046, .105), (.046, h * .55)]) + [(.046, h * .56), (.040, h * .6), (.040, h - .05), (.062, h - .035), (.066, h - .02), (.066, h), (.055, h + .012), (1e-4, h + .016)], g, [GOLD], n=40); ball("poj", .022, g, RUBY, (0, 0, h + .020))
        if n: lathe("pob", [(1e-4, .046), (.285, .046), (.298, .040), (.302, .030), (.302, -.06)], g, [INK], n=64); ring("pobr", .297, .010, g, GOLD, (0, 0, .040), n=64)
        else: p = self.pin = state.hidden(empty("pin", e)); lathe("pin", [(1e-4, 0), (.011, 0), (.011, .135), (.024, .14), (.024, .165), (1e-4, .17)], p, [RED], n=20)
    def up(self, x): self.g.location = (0, 0, -(.36, .62)[self.n] * (1 - x)); state.vis(self.e, x > .01); return self
    def lock(self, x):
        """The pin of post 0 goes through the bearing: 0 is out, 1 is in."""
        self.pin.location = (lerp(.24, -.078, x), 0, .125); self.pin.rotation_euler = (0, math.pi / 2, 0); state.vis(self.pin, x > 0)
    def slot(self, i): a = (-1.25, 0.10, 1.30)[i]; return Vector(M["post1"]) + Vector((.185 * math.sin(a), -.185 * math.cos(a), .046))


class Collar(Actor):
    """CRC-32C: a gold collar on the punch head. fit(x): 0 is high over the head, 1 is on it."""
    def __init__(self, st):
        super().__init__("collar", M["collar"], (0, 0, .3), (0, 0, .33), parent=st.e, lsize=.062, plate_at=(0, -.10, .43), tilt=.35); g = self.g = empty("cog", self.e)
        lathe("co", [(.036, .326), (.062, .326), (.066, .331), (.066, .362), (.062, .367), (.036, .367), (.036, .326)], g, [GOLD], n=48)
        for i in range(8): a = i / 8 * math.tau; ball("cor", .0085, g, RUBY, (.066 * math.sin(a), -.066 * math.cos(a), .346))
        self.glow = state.hidden(ring("cog2", .074, .006, g, GLOW, (0, 0, .346), n=48))
    def fit(self, x): self.g.location = (0, 0, .34 * (1 - x)); self.g.rotation_euler = (0, 0, 2.6 * (1 - x)); return self


class Frame(props.Board):
    """A full board, the old push and the view: a painting in a gold frame, .5 wide. put(place, turn, scale); it faces +z."""
    def __init__(self, key, **kw):
        super().__init__(key, **kw); e = self.e; self.plate_at, self.lsize, self.tilt = (0, -.47, 0), .105, math.pi / 2
        for x, y, sx, sy in ((0, .345, .60, .05), (0, -.345, .60, .05), (.270, 0, .05, .74), (-.270, 0, .05, .74)): box("fr", sx, sy, .046, e, GOLD, (x, y, -.016), .014)
        for x in (-.27, .27):
            for y in (-.345, .345): lathe("fq", [(.040, .02), (.040, .032), (.022, .044), (1e-4, .046)], e, [GOLD], (x, y, 0), 24); ball("fq2", .013, e, RUBY, (x, y, .044))


class Chip(Actor):
    """A cast: a small tile that carries the move alone. Its face has 58/244 of the face of a Frame. put(place, turn, scale); it faces +z."""
    W, H = .40, .245
    def __init__(self, key, card="AH"):
        super().__init__(key, plate_at=(0, -.235, 0), lsize=.105, tilt=math.pi / 2); e = self.e; e.rotation_mode = "QUATERNION"; state.FLYERS.append(e)
        box("cg", self.W, self.H, .024, e, GOLD, (0, 0, -.014), .011); box("ci", self.W - .030, self.H - .030, .024, e, INK, (0, 0, -.010), .008)
        o = obj("cm", cards.small(card), e, loc=(-.105, 0, .020)); o.scale = (.80, .80, .6)
        box("ca", .075, .020, .010, e, LABEL, (.040, 0, .014), .003); c = lathe("cah", [(.034, 0), (.034, .010), (1e-4, .010)], e, [LABEL], (.083, 0, .014), 3, smooth=False); c.rotation_euler = (0, 0, math.pi / 2)
        lathe("ct", [(1e-4, .010), (.036, .010), (.036, .016)], e, [FELT], (.148, 0, .006), 32); ring("ctr", .036, .006, e, GOLD, (.148, 0, .020), n=32)
    def put(self, p, rot=(0, 0, 0), s=1.0, show=True): return cards.Card.put(self, p, rot, s, show)


class Clock(Actor):
    """The 1 s timer of M0. .hand turns around z."""
    def __init__(self, st):
        super().__init__("clock", M["clock"], (0, -.1, .7), (0, 0, .78), parent=st.e, lsize=.10, plate_at=(0, -.36, 0), tilt=.4); self.hand = props.clock(self.e, .66, (0, 0, .78), INK)
        lathe("cs", [(.25, 0), (.10, .12), (.07, .30)], self.e, [GOLD], n=32)


def on_stage(st, key, a):
    """A shared prop that stands on the stage: it moves with it, in stage units."""
    a.e.parent = a.parent = st.e; a.loc = Vector(M[key]); a.e.location = a.loc; a.plate_at, a.tilt, a.lsize = (0, -.155, 0), .6, .058; return a


def seed(st):
    a = on_stage(st, "seed", props.Seed()); a.plate_at = (0, -.25, 0); return a


def hop(a, t, stops, z=.085, stride=.16, look=None):
    """Walks a figure: stops = [(time, x, y)], in stage units. It stands before the first and after the last time, and between two equal places.
    It makes small jumps with a squash at each landing and turns to its way. look is the yaw at rest. Returns where its hands are, in rig units."""
    i = 0
    while i < len(stops) - 1 and t >= stops[i + 1][0]: i += 1
    p = Vector((stops[i][1], stops[i][2], TOP)); yaw = look or 0.0; s = 1.0
    if t > stops[i][0] and i < len(stops) - 1:
        q = Vector((stops[i + 1][1], stops[i + 1][2], TOP)); d = (q - p); L = d.length
        if L > 1e-4:
            T0, T1 = stops[i][0], stops[i + 1][0]; n = max(1, round(L / stride)); u = cl((t - T0) / (T1 - T0)) * n; j = min(n - 1, int(u)); f = u - j
            p = p + d * ((j + sm(f)) / n); p.z += z * 4 * f * (1 - f); s = 1 + .10 * math.sin(f * math.tau - 1.2) * (1 if 0 < u < n else 0)
            w = sm(cl((t - T0) / .25)) * sm(cl((T1 - t) / .25)); yaw = yaw + math.remainder(math.atan2(d.x, -d.y) - yaw, math.tau) * w
    a.put(p, (0, 0, yaw), 1.0); a.e.scale = (1 / math.sqrt(s), 1 / math.sqrt(s), s); a.yaw = yaw
    return hands(a)


def hands(a, up=.43):
    """Where a figure holds a card: over its head, in rig units."""
    p = a.e.location; return Vector((0, 0, .97)) + Vector((p.x, p.y, p.z + up * a.e.scale.z)) * UNIT


MADE = {}
FIG = {"worker1": ("request", 0), "worker2": ("request", 1), "flusher": ("flusher", 0), "checkpointer": ("checkpointer", 0)}
MAKERS = dict(loop=Loop, drum=Drum, press=Press, wal=Wal, door=Door, hub=Hub, punch=Punch, shelf=Shelf, collar=Collar, clock=Clock,
              post0=lambda st: Post(st, 0), post1=lambda st: Post(st, 1), seed=lambda st: seed(st), stage=None, tape=None, **{k: None for k in FIG})


def get(name):
    """"stage" is the disc; the rest stand on it. "tape", "frame", "frame2", "chip", "chip2" are in rig units."""
    name = state.canon(name)
    if name not in MADE:
        if name == "stage": a = Stage()
        elif name == "tape": a = Tape()
        elif name in FIG: a = on_stage(get("stage"), name, props.figure(*FIG[name]))
        elif name.startswith("frame"): a = Frame(name)
        elif name.startswith("chip"): a = Chip(name)
        else: a = MAKERS[name](get("stage"))
        MADE[name] = a
    return MADE[name]


# ---------------------------------------------------------------- the signs
class Signs:
    """The signs of act V. One rule: a sign is on only while its part is the subject of the caption, and TAIL seconds more; at most MOST show at
    a time, and then the oldest one goes. A sign looks at the camera and keeps its size on the screen, and a thin rod goes from it to its part.

    In build():  signs = machine.Signs(kit, at={...}, also=[...])      In pose(), after kit.look():  signs.pose(t)
    story.py gives the words and the first time. A sign that comes up to LEAD seconds before a caption belongs to that caption.
    also    (name, t): the part is also the subject of the caption at t. (name, t0, t1): on from t0 to t1, as the hero card meets the part.
    until   name -> the time when the part itself leaves the stage.
    at      name -> (point, offset), or a function of t that gives it; it goes before AT. A tuple is a stage point, a Vector is in rig units.
            offset goes from the point to the middle of the sign, in lettering units (16 x 9). None: no sign in this frame."""
    LEAD, TAIL, MOST = .8, .5, 3
    SIZE = .50                              # the height of the letters in lettering units; a caption has .44
    BOX = (-7.4, -2.75, 7.4, 3.1)           # the signs stay inside, over the caption
    NEAR = .86                              # a sign stands this much nearer to the camera than its part
    AT = {"door": ((-.64, -.60, .42), (-1.9, .7)), "loop": ((0, -.62, .09), (-.2, -1.1)), "drum": ((-.68, .30, .22), (-2.2, .3)), "seed": ((.16, .38, .56), (1.5, 1.0)), "shelf": ((-.62, -.12, .22), (-2.3, .5)), "hub": ((.3125, -.6622, .38), (2.3, -.5)),
          "wal": ((-.86, -.06, .12), (-2.2, .2)), "tape": ((.98, -.28, .06), (2.2, .7)), "post0": ((0, -.40, .30), (-1.2, .95)), "post1": ((.62, .42, .55), (1.6, .5)), "collar": ((.60, -.2687, .42), (3.9, .2))}
    FOLLOW = {"worker1": (1.8, .7), "flusher": (1.6, .7), "checkpointer": (-3.0, 1.2)}     # figures walk, so the point is over the head

    def __init__(self, kit, at=None, also=(), until=None):
        self.kit, self.at = kit, dict(at or {}); names = set(MAKERS) | {"tape", "blocks", "tablet", "frame", "chip", "phone"} | set(self.at); kit.own_plates(*names)
        words, spans = [], []               # (film time, name, words) of every sign so far
        for s in kit.story.SCENES:
            if s.t0 <= kit.s.t0: words += [(s.t0 + p.t, state.canon(p.obj), p.text, s is kit.s, p.t) for p in s.plates if state.canon(p.obj) in names]
        caps = [(x.t0, x.t1) for x in kit.s.texts if x.zone == "CAP"]
        end = lambda t: next((b for _, b in caps if b > t + self.LEAD), t) + self.TAIL
        for _, n, w, mine, t in words:
            if mine and w: spans.append([t, end(t), n, w])
        for n, a, *b in also:
            w = next((w for g, m, w, _, _ in reversed(words) if m == n and g <= kit.s.t0 + a + 1), "")
            if not w: raise KeyError(f"story.py has no sign for {n!r} before {a} s of {kit.s.id}")
            spans.append([a, b[0] if b else end(a), n, w])
        for x in spans: x[1] = min(x[1], (until or {}).get(x[2], x[1]))
        spans.sort(); self.spans = []
        for x in spans:
            same = next((y for y in self.spans if y[2] == x[2] and y[3] == x[3] and x[0] <= y[1] + .6), None)
            if same: same[1] = max(same[1], x[1]); continue
            on = [y for y in self.spans if y[1] > x[0] + .1]
            if len(on) >= self.MOST: on[0][1] = x[0] + .1
            self.spans.append(x)
        self.made = {}
        for _, _, n, w in self.spans:
            if (n, w) in self.made: continue
            p = state.hidden(mesh.plate(RIG, w.replace(", ", ": ", 1) if ": " not in w else w, .2, (0, 0, 0), 1e-3, f"sign {n}")); p.rotation_mode = "QUATERNION"
            D.objects[p.name + "_i"].data.materials[0] = MATT       # the black lacquer of a plate would mirror a lamp here
            b = D.objects[p.name + "_g"]; q = [v.co for v in b.data.vertices]
            rod = state.hidden(lathe("rod", [(1, 0), (1, 1)], RIG, [LABEL], n=10)); rod.rotation_mode = "QUATERNION"
            wide = max(v.x for v in q) - min(v.x for v in q); words = sorted((c for c in p.children if c.type == "FONT"), key=lambda c: -c.data.size)
            if len(words) > 1:          # a larger second line, and a plate that is wide enough for it
                words[1].scale = (1.45,) * 3; words[1].location.z += .016; words[0].location.z += .030; x = max(1.0, (mesh.width(words[1]) * 1.45 + .24) / wide); wide *= x
                for g in ("_i", "_g"): D.objects[p.name + g].scale.x = x
            self.made[n, w] = p, rod, wide, max(v.z for v in q) - min(v.z for v in q)

    def place(self, n, t):
        """(point in rig units, offset), or None."""
        v = self.at.get(n) or self.AT.get(n)
        if callable(v): v = v(t)
        elif v is None and n in self.FOLLOW: p = get(n).e; v = (tuple(p.location + Vector((0, 0, .37 * p.scale.z))), self.FOLLOW[n])
        return v and (get("stage").at(*v[0]) if isinstance(v[0], tuple) else v[0], v[1])

    def pose(self, t):
        on = [x for x in self.spans if x[0] <= t < x[1]]
        if not on: return
        c = self.kit._cam or self.kit.keyed(t); az, el, dist, target, mm = c[:5]; f = -cam.ball(az, el, 1.0); eye = self.kit.place(target) - f * dist
        r = Vector((math.cos(math.radians(az)), math.sin(math.radians(az)), 0)); u = r.cross(f); lens = mm / cam.CAMD.sensor_width * 16; k = lens / self.SIZE * .2
        for a, b, n, w in on:
            v = self.place(n, t); g = outb(seg(t, a, a + .4)) * (1 - sm(seg(t, b - .25, b)))
            if not v or g < .01: continue
            p, rod, wide, high = self.made[n, w]; d = v[0] - eye; far = d.dot(f); near = far * self.NEAR; s = near / k * g; hw, hh = wide * self.SIZE / .4, high * self.SIZE / .4
            x, y = d.dot(r) * lens / far, d.dot(u) * lens / far; X = max(self.BOX[0] + hw, min(self.BOX[2] - hw, x + v[1][0])); Y = max(self.BOX[1] + hh, min(self.BOX[3] - hh, y + v[1][1]))
            q = lambda x, y, z: eye + (f + r * (x / lens) + u * (y / lens)) * z
            e = q(X, Y - hh * g, near); p.location = e; p.rotation_quaternion = Matrix((r, u, -f)).transposed().to_quaternion() @ Matrix.Rotation(-math.pi / 2, 3, "X").to_quaternion(); p.scale = (s, s, s); state.vis(p, True)
            if abs(X - x) > hw + .15 or abs(Y - y) > hh + .15:
                z = q(lerp(x, X, g), lerp(y, Y, g), near * 1.02); d = z - v[0]; rod.location = v[0]; rod.rotation_quaternion = d.to_track_quat("Z", "Y"); rod.scale = (.032 * far / lens, .032 * far / lens, max(d.length, 1e-3)); state.vis(rod, True)
