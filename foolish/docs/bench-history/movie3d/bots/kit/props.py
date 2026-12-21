"""Props that many scenes share: phones with live screens, the kernel seed, byte blocks, the job icons, the thread figures, boards."""
import math

import bpy
from mathutils import Vector

from . import cards, mats, state
from .actor import Actor
from .dolls import PROF, TOPP, smooth_prof
from .ease import outb
from .mats import BLUE, BRASS, CREAM, DKGREEN, FELT, GOLD, GREY, INK, LABEL, LEATHER, RED, SEEDM, STEEL, WOOD, hexc, mat
from .mesh import ball, box, empty, lathe, lathe_mesh, obj, plate, ring, text
from .world import RIG

D = bpy.data
HAND = {"A": ["AH", "9S", "JC", "7D", "QS", "TH"], "B": ["6C", "TS", "8H", "KD", "JS", "QH"], "C": ["7S", "8D", "9C", "KH", "AC", "6D"]}


def clock(parent, r, loc, body):
    e = empty("clock", parent); e.location = loc; e.rotation_euler = (math.pi / 2, 0, 0)
    lathe("cf", [(1e-4, -.04), (r, -.04), (r, .02), (1e-4, .02)], e, [INK], n=64); ring("cr", r, r * .09, e, GOLD)
    for i in range(12):
        a = i / 12 * math.tau; box("ct", r * .05, r * (.2 if i % 3 == 0 else .1), .012, e, GOLD, (math.sin(a) * r * .8, math.cos(a) * r * .8, .02), 0).rotation_euler = (0, 0, -a)
    h = empty("hand", e); h.location = (0, 0, .045); box("ch", r * .08, r * .78, .02, h, RED, (0, r * .33, 0), .006); ball("cc", r * .1, e, GOLD, (0, 0, .05))
    return h


class Phone(Actor):
    """A phone. show() sets the cards on its screen; by default it shows the hand of its player at the start of the game."""
    W = .17

    def __init__(self, who, loc, rz, label):
        super().__init__(f"phone {who}", loc, (0, -.16, .75), (0, 0, .72), rot=(math.radians(-10), 0, rz), guard=True, lsize=.13, plate_at=(0, -.22, 0))
        e, key, self.who = self.e, "ph" + who, who
        box(key, .72, .09, 1.35, e, INK, (0, 0, .03), .045); box(key + "g", .76, .07, 1.39, e, GOLD, (0, .005, .01), .04)
        scr = mat(key + "s", (.02, .02, .02), 0, .15, emit=(.006, .16, .08), es=.8); self.glass = box(key + "sc", .62, .01, 1.2, e, scr, (0, -.047, .1), .004)
        self.name = text(label, .13, e, LABEL, (0, -.056, 1.17), depth=.003)
        self.glow = mats.dial(scr)
        self.slots = []; [cards.small(r + s) for r in cards.RANKS for s in cards.SUITS]     # the whole deck now: a pose may show any card
        for i in range(28):
            o = state.hidden(obj("mini", cards.small(None), e)); o.rotation_euler = (math.pi / 2, 0, 0); self.slots.append(o)
        self.deal(HAND[who], 6, [])

    def deal(self, own, other, table):
        """Places cards as objects; used for the rest state and by show()."""
        n = iter(self.slots); out = []
        def lay(c, x, z, turn, s, i):
            o = next(n); o.data = cards.small(c); o.location = (x, -.058 - i * .004, z); o.rotation_euler = (math.pi / 2, turn, 0); o.scale = (s, s, s); out.append(o)
        k = len(own); dx = min(.133, .43 / max(1, k - 1))
        for i, c in enumerate(own): q = i - (k - 1) / 2; lay(c, q * dx, .31 - abs(q) ** 1.6 * .006, q * .06, 1, i)
        dx = min(.10, .36 / max(1, other - 1))
        for i in range(other): q = i - (other - 1) / 2; lay(None, q * dx, 1.0 + abs(q) ** 1.6 * .004, -q * .05, .62, i)
        for i, c in enumerate(table):
            a, b = c if isinstance(c, tuple) else (c, None); w = len(table); r = (w + 2) // 3
            x, z = (i % 3 - (min(3, w - i // 3 * 3) - 1) / 2) * .2, .66 - (i // 3) * .25 + (r - 1) * .125
            lay(a, x, z, 0, 1.0 if r < 2 else .85, 0)
            if b: lay(b, x + .035, z - .05, .18, 1.0 if r < 2 else .85, 2)
        self.rest_cards = out
        return out

    def show(self, own=None, other=6, table=(), glow=None):
        """own: cards face up, as "AH"; other: a count of backs; table: cards, or (attack, cover) pairs. Call it in each frame where the phone is on stage.
        glow adds light to the screen: 0 is rest, 1 is a new push."""
        for o in self.deal(HAND[self.who] if own is None else own, other, table): state.vis(o, True)
        if glow is not None: self.glow.default_value = .8 + 7 * glow

    def spot(self, what, i=0, n=1):
        """The place of a card on the screen, in rig units: what is "own", "other" or "table"."""
        dx = min(.133, .43 / max(1, n - 1)) if what == "own" else min(.10, .36 / max(1, n - 1)) if what == "other" else .2
        z = {"own": .31, "other": 1.0, "table": .66}[what]
        m = self.rot.to_matrix() @ Vector(((i - (n - 1) / 2) * dx, -.075, z))
        return self.loc + m


class Seed(Actor):
    """The C kernel: one solid gold doll, 0.5 high, with a raised C. It never opens."""
    def __init__(self, key="seed"):
        super().__init__(key, (0, 0, 0), (0, -.19, .22), (0, 0, .25), lsize=.07, plate_at=(0, -.30, 0), tilt=.4)
        k = .5 / 2.4
        p = [(1e-4, 0)] + [(r * k, z * k) for r, z in smooth_prof(PROF[1:]) + smooth_prof(TOPP)[1:]]
        lathe("seed", p, self.e, [SEEDM], n=64)
        ring("seedr", .8536 * k, .0045, self.e, SEEDM, (0, 0, 1.0 * k)); ring("seedn", .62 * k, .0035, self.e, SEEDM, (0, 0, 1.5 * k))      # both clear the body (G10)
        ring("seedf", .38 * k, .004, self.e, SEEDM, (0, -.50 * k, 1.94 * k), (math.pi / 2 - .12, 0, 0), 40)      # .005 over the neck ring (G10)
        m = empty("medal", self.e); m.location = (0, -.842 * k, .54 * k); m.rotation_euler = (math.pi / 2 + .04, 0, 0)
        m.scale = (.88, .88, .88)                                                                      # the medal top stays .005 under the waist ring (G10)
        lathe("seedd", [(1e-4, .004), (.082, .004), (.090, 0), (.090, -.03)], m, [INK], n=48); ring("seedo", .090, .0075, m, SEEDM, n=48)
        text("C", .15, m, LABEL, (0, 0, .010), (0, 0, 0), depth=.008)


class Blocks(Actor):
    """Brass cubes in a row along x; one cube is one byte. groups = [("header", 8), ("record", 18)] gives each group a small plate."""
    SIDE, GAP, GROUP = .06, .012, .05

    def __init__(self, key, n, groups=None, color=None, plates=True, flag=None):
        super().__init__(key, (0, 0, 0), lsize=.08, plate_at=(0, .10, .10), tilt=.3)
        groups = groups or [("", n)]
        if sum(c for _, c in groups) != n: raise ValueError(f"{key}: {groups} is not {n} bytes")
        me = None; self.cubes, self.homes, self.tags, x = [], [], [], 0.0; self.n, self.groups = n, groups
        for label, c in groups:
            x0 = x
            for i in range(c):
                if me is None:
                    o = box("byte", self.SIDE, self.SIDE, self.SIDE, self.e, color or BRASS, (0, 0, 0), .006); me = o.data
                else:
                    o = obj("byte", me, self.e); b = o.modifiers.new("b", "BEVEL"); b.width = .006; b.segments = 2
                self.cubes.append(o); self.homes.append(x + self.SIDE / 2); x += self.SIDE + self.GAP
            if label and plates: self.tags.append((label, c, (x0 + x - self.GAP) / 2))
            x += self.GROUP
        w = x - self.GROUP - self.GAP; self.width = w
        self.homes = [Vector((h - w / 2, 0, 0)) for h in self.homes]
        for o, h in zip(self.cubes, self.homes): o.location = h
        self.tags = [plate(self.e, f"{l}: {c}" if c > 1 else l, .07, (x - w / 2, -.13, 0), .5, f"{key}_{l}") for l, c, x in self.tags]
        self.mid = Vector((0, 0, self.SIDE / 2)); self.offset = self.mid

    def put_byte(self, i, p, s=1.0, rot=(0, 0, 0)):
        """Moves one cube inside the row's own frame."""
        o = self.cubes[i]; o.location = p; o.rotation_euler = rot; state.grow(o, s)

    def land(self, t, t0, gap=.04, drop=1.2, each=.35):
        """The cubes fall into the row one after another from time t0. Returns how many lie still."""
        done = 0
        for i, h in enumerate(self.homes):
            x = (t - t0 - i * gap) / each; done += x >= 1
            self.put_byte(i, h + Vector((0, 0, drop * max(0, 1 - x) ** 2 if x > 0 else drop)), 1 if x > 0 else 0)
        return done


def tick(parent, size, m, loc=(0, 0, 0)):
    """A check mark as one solid in the XY plane, raised along +z. (Blender draws an empty box for the letter of the system font.)"""
    P = [(-.50, .02), (-.36, .16), (-.16, -.06), (.34, .50), (.50, .36), (-.16, -.36)]; n = len(P); h = size * .08
    me = D.meshes.new("tick"); me.from_pydata([(x * size, y * size, 0) for x, y in P] + [(x * size, y * size, h) for x, y in P], [], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)])
    o = obj("tick", me, parent, [m], loc); b = o.modifiers.new("b", "BEVEL"); b.width = size * .02; b.segments = 2
    return o


def icon(job):
    """One of the four job icons. Each fits in a cube of 0.5; the origin is at its foot."""
    a = Actor("icon " + job, (0, 0, 0), (0, 0, .25), (0, 0, .25), lsize=.09, plate_at=(0, -.06, -.20)); e = a.e
    if job == "check":          # a seal stamp over a red wax seal
        lathe("wax", [(1e-4, 0), (.16, 0), (.185, .012), (.18, .03), (.13, .036), (.125, .028), (1e-4, .028)], e, [RED], n=40)
        tick(e, .15, GOLD, (0, 0, .027))
        h = empty("stamp", e); h.location = (0, 0, .07); a.stamp = h
        lathe("st", [(1e-4, 0), (.12, 0), (.13, .01), (.13, .05), (.10, .07), (.05, .09), (1e-4, .09)], h, [GOLD], n=40)
        lathe("sh", smooth_prof([(.035, .08), (.028, .14), (.05, .20), (.072, .27), (.065, .34), (.03, .39), (1e-4, .40)], 3), h, [RED], n=32); ring("sr", .036, .009, h, GOLD, (0, 0, .13))
    elif job == "play":         # a small green card table
        lathe("tt", [(1e-4, .30), (.24, .30), (.25, .315), (.25, .345), (.235, .355), (1e-4, .355)], e, [WOOD], n=48); lathe("tf", [(1e-4, .357), (.215, .357)], e, [FELT], n=48); ring("tg", .225, .010, e, GOLD, (0, 0, .357))
        for i in range(3): b = lathe("tl", [(.016, 0), (.022, .02), (.016, .06), (.024, .20), (.018, .31)], e, [WOOD], (math.sin(i * math.tau / 3 + .5) * .15, -math.cos(i * math.tau / 3 + .5) * .15, 0), 12)
        for i, c in enumerate(("AH", "KS")): o = obj("ic", cards.small(c), e, loc=(-.06 + i * .12, -.03 + i * .05, .366 + i * .002)); o.scale = (.68,) * 3; o.rotation_euler = (0, 0, .25 - i * .4)
    elif job == "keep":         # a ledger that stands a little open
        for d in (-1, 1):
            c = empty("cov", e); c.rotation_euler = (0, 0, d * .22)
            box("lc", .30, .024, .44, c, LEATHER, (d * .155, 0, .02), .008); box("lp", .27, .05, .40, c, CREAM, (d * .145, -.036, .04), .004)
            for i in range(6): box("ll", .20 if i % 3 else .13, .004, .010, c, GOLD if i == 2 and d > 0 else INK, (d * .145, -.0625, .10 + i * .05), 0)
            for z in (.05, .40): box("lk", .05, .03, .05, c, GOLD, (d * .285, 0, z), .008)
        lathe("sp", [(1e-4, 0), (.03, 0), (.03, .48), (1e-4, .48)], e, [GOLD], (0, .012, 0), 20)
    elif job == "tell":         # a bell on a small frame
        for x in (-.21, .21): lathe("bp", [(.028, 0), (.028, .02), (.014, .035), (.014, .44)], e, [GOLD], (x, 0, 0), 16)
        box("bb", .46, .035, .03, e, GOLD, (0, 0, .43), .01)
        b = empty("bell", e); b.location = (0, 0, .43); a.bell = b
        lathe("bl", smooth_prof([(.165, -.31), (.135, -.27), (.10, -.16), (.075, -.07), (.0, -.03)], 3), b, [GOLD], n=40); ball("bc", .035, b, RED, (0, 0, -.32))
    else: raise KeyError(job)
    return a


FIGURES = {"request": (BLUE, None), "job": (RED, None), "flusher": (GREY, "satchel"), "checkpointer": (GREY, "broom")}
def figure(kind, n=0):
    """A thread: a small pawn, 0.35 high. request, job, flusher (a satchel) or checkpointer (a broom)."""
    col, tool = FIGURES[kind]
    a = Actor(f"figure {kind}" + (f" {n + 1}" if n else ""), (0, 0, 0), (0, 0, .2), (0, 0, .18), lsize=.055, plate_at=(0, -.17, 0), tilt=.4); w = a.e
    lathe("wp", smooth_prof([(.07, 0), (.085, .06), (.08, .13), (.045, .2), (.055, .26), (.045, .32), (1e-4, .35)], 3), w, [col], n=32)
    ball("wf", .03, w, CREAM, (0, -.035, .265)); ring("wr", .07, .008, w, GOLD, (0, 0, .16))
    if tool == "satchel":
        box("sa", .07, .035, .06, w, LEATHER, (.085, -.02, .07), .008); box("sf", .074, .038, .02, w, GOLD, (.085, -.021, .112), .005)
        ring("ss", .078, .005, w, LEATHER, (.012, -.003, .155), (0, .55, 0), 32)
    if tool == "broom":
        b = empty("broom", w); b.location = (.10, -.05, 0); b.rotation_euler = (0, .12, 0); a.broom = b
        lathe("bh", [(.007, .07), (.007, .36)], b, [WOOD], n=10); lathe("bs", [(.038, 0), (.03, .03), (.013, .085), (1e-4, .09)], b, [BRASS], n=16)
    return a


class Board(Actor):
    """A full board as a flying tile: green felt in a gold frame, with the table and a hand on it. For the pushes before the casts."""
    def __init__(self, key, table=("AH",), own=("6C", "TS", "8H", "KD"), other=4):
        super().__init__(key, (0, 0, 0), (0, 0, 0), (0, 0, 0)); e = self.e
        state.FLYERS.append(e); e.rotation_mode = "QUATERNION"
        f = box("bf", .50, .66, .02, e, GOLD, (0, 0, -.012), .008); box("bg", .46, .62, .02, e, FELT, (0, 0, -.006), .006); f.name = key + "_f"
        def lay(c, x, y, s, i): o = obj("bm", cards.small(c), e, loc=(x, y, .018 + i * .0045)); o.scale = (s, s, s * .5)      # a card is .003 thick here: .0015 of air between two
        for i, c in enumerate(table): lay(c, (i - (len(table) - 1) / 2) * .15, .02, .78, i)
        for i, c in enumerate(own): lay(c, (i - (len(own) - 1) / 2) * .095, -.20, .62, i)
        for i in range(other): lay(None, (i - (other - 1) / 2) * .07, .23, .45, i)

    def put(self, p, rot=(0, 0, 0), s=1.0, show=True): return cards.Card.put(self, p, rot, s, show)
