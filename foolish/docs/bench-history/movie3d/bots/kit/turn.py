"""The parts of a bot's turn (STORYBOARD_BOTS M25), for B15 to B18. Owner: BP-H. The API is in handoff/BP-H-api.md; keep it stable.

All places are rig units. Each maker returns an object that a scene makes in build() and poses in pose(t).
shell(i)            a bot shell: city doll i (2 Seoul, 3 Madrid, 4 Vienna, 0 Miami) at 0.80 high, dark; .put(loc, yaw_deg) .light(u) .rack .doll
rail(kit)           the step rail of 8 studs: .pose(t, steps, broken=(), short=0.0); .at(k, u, frm) moves the bead by hand
Crate(stencil)      the kernel crate with a hinged lid: .put(loc, yaw) .open(u); .inside is the point where the kernel doll stands
Meter()             the CPU meter: .fill(v); parent it with .e.parent = ... or .put(loc)
Key()               the wind-up key: .turn(rounds)
PostHorn()          the coiled horn of the clock post: .put(loc)
Letter(key)         a cream envelope that flies: .put(loc, rot, s)
Sand(key)           a sand timer of two glass cones: .run(u) (0 full on top, 1 empty on top)
Counter(key, n=3)   digit wheels on a post: .show(v)
STEPS               the eight stud words"""
import math

import bpy
from mathutils import Vector

from . import citydolls, mats, state
from .actor import Actor
from .ease import cl, seg, sm
from .mats import BRASS, CREAM, GOLD, INK, LABEL, hexc, mat
from .mesh import ball, box, empty, lathe, letter, ring, text
from .world import RIG

STEPS = ("WAKE", "TOKEN", "KERNEL", "ROW", "THINK", "WRITE", "PUSH", "WAIT")
SHORT = ("", "", "", "", "TIMER", "KERNEL", "JOURNAL", "PUSH")
RED_HEX = "#C8102E"
LIFT = .003                     # a flat thing over the surface under it


# ---------------------------------------------------------------- the bot shell
class Shell:
    """A closed city doll at 0.80 high on its plinth, with dark paint. A plate "no process" stands on the plinth front."""
    H = .80
    DARK = .35

    def __init__(self, i, keep=("hairpin", "wig", "wreath", "hat", "peineta", "hood", "crown", "cap", "headset", "montera", "dome", "helm", "sunglasses", "chain", "star", "rose", "queue", "nasal")):
        self.i = i
        self.doll = citydolls.make(i, scale=self.H / 2.2, parent=RIG)
        self.rack = self.doll.rack
        d = self.doll; keepo = {d.plinth.name if d.plinth else "", d.rack.e.name}
        self.off = [o for n, o in d.parts.items() if not any(k in n for k in keep)] + [o for o in d.base.children if o.name not in keepo]
        self.rgb = []
        for o in (self.doll.bot, self.doll.top):
            m = o.material_slots[0].material
            if m.get("shell_dim"): self.rgb.append(m["rgb"]); continue
            c = m.copy(); c["shell_dim"] = 1; nt = c.node_tree; b = nt.nodes["Principled BSDF"]; inp = b.inputs["Base Color"]
            mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 1.0
            if inp.links: nt.links.new(inp.links[0].from_socket, mix.inputs[6])
            else: mix.inputs[6].default_value = tuple(inp.default_value)
            rgb = nt.nodes.new("ShaderNodeRGB"); rgb.outputs[0].default_value = (self.DARK, self.DARK, self.DARK, 1)
            nt.links.new(rgb.outputs[0], mix.inputs[7]); nt.links.new(mix.outputs[2], inp)
            o.material_slots[0].material = c; self.rgb.append(rgb.outputs[0])
        self.light(0.0)

    def put(self, loc, yaw_deg=0.0, show=True):
        """The landmark, the prop and the add-ons other than the hat stay hidden: a shell is the closed doll alone."""
        self.doll.put(loc, yaw_deg, None, show)
        for o in self.off: state.vis(o, False)
        return self

    def light(self, u):
        """u 0: paint at 35% light; u 1: full light."""
        v = self.DARK + (1 - self.DARK) * cl(u)
        for s in self.rgb: s.default_value = (v, v, v, 1)
        self.doll.lamps(.2 + .8 * cl(u))


def shell(i): return Shell(i)


# ---------------------------------------------------------------- the step rail
class Rail(Actor):
    """A brass strip 4.20 long on the floor with 8 studs 0.60 apart and a word plate over each stud. A red glass bead slides on the strip."""
    N, GAP = 8, .60

    def __init__(self, a=(-2.10, -2.35), b=(2.10, -2.35), words=STEPS):
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0)
        super().__init__("step rail", mid, (0, 0, .1))
        e = self.e; L = math.dist(a, b)
        box("rail strip", L + .12, .06, .02, e, BRASS, (0, 0, LIFT), .006)
        dark = mat("stud dark", hexc("#2a2418"), 1, .4); self.lit_m = []; self.studs, self.boards, self.words, self.posts = [], [], [], []
        self.red = mat("stud red", hexc(RED_HEX), 0, .3, 1, emit=hexc(RED_HEX), es=0.0)
        for j in range(self.N):
            x = (j - (self.N - 1) / 2) * self.GAP
            m = mat(f"stud {j}", hexc("#8a6a2a"), 1, .3, emit=(1, .55, .14), es=0.0); self.lit_m.append(mats.dial(m))
            s = lathe(f"stud {j}", [(1e-4, 0), (.05, 0), (.045, .025), (.025, .045), (1e-4, .05)], e, [m], (x, 0, .02 + LIFT), 24); self.studs.append(s)
            p = empty(f"stud {j} post", e); p.location = (x, .16, 0); self.posts.append(p)
            box("post", .022, .022, .25, p, BRASS, (0, 0, LIFT), .004)
            pl = empty(f"stud {j} plate", p); pl.location = (0, 0, .25); pl.rotation_euler = (math.radians(60), 0, 0); self.boards.append(pl)
            box("plate back", .42, .012, .12, pl, INK, (0, 0, 0), .004); box("plate edge", .44, .008, .14, pl, GOLD, (0, .006, -.01), .003)
            w = letter("board plate", words[j], .062, pl, (0, -.008, .06)); self.words.append(w)
        self.bead = ball("rail bead", .04, e, mat("bead glass", hexc(RED_HEX), 0, .08, 1, emit=hexc(RED_HEX), es=1.5), (0, -.0, .02 + .04 + LIFT))
        self.x0 = -(self.N - 1) / 2 * self.GAP; self._dark = dark
        self.short_words = []
        for j in range(4, 8):
            w = state.hidden(letter("board plate", SHORT[j], .062, self.boards[j], (0, -.008, .06))); self.short_words.append(w)
        self.stud_m = [s.material_slots[0].material for s in self.studs]

    def at(self, k, u=1.0, frm=None):
        """The bead goes from stud frm to stud k (1 to 8) at u (0 to 1, eased); stud k lights with u. Without frm it stands at k."""
        f = k if frm is None else frm; x = self.x0 + ((f - 1) + ((k - 1) - (f - 1)) * sm(u)) * self.GAP
        self.bead.location = (x, 0, .06 + LIFT)
        for j, d in enumerate(self.lit_m): d.default_value = 3.0 * sm(u) if j == k - 1 else (3.0 * (1 - sm(u)) if j == f - 1 and f != k else 0.0)

    def pose(self, t, steps, broken=(), short=0.0, dark=0.0):
        """steps: a list of (t0, k) in time order; the bead moves to k in 0.25 s from t0. Before the first step the bead hides.
        broken: the studs (1 to 8) that are red. short 0 to 1: studs 1 to 4 fold into the floor, studs 5 to 8 show the short words."""
        self.put()
        cur = None; prev = None
        for t0, k in steps:
            if t >= t0: prev, cur = (cur[1] if cur else k), (t0, k)
        state.vis(self.bead, cur is not None)
        if cur: self.at(cur[1], seg(t, cur[0], cur[0] + .25), prev)
        else:
            for d in self.lit_m: d.default_value = 0.0
        for j in range(self.N):
            red = (j + 1) in broken
            self.studs[j].material_slots[0].link = "OBJECT"; self.studs[j].material_slots[0].material = self.red if red else self.stud_m[j]
            if red: self.red.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2.0
            fold = sm(short) if j < 4 else 0.0
            self.posts[j].scale = (1, 1, max(1 - fold, 2e-3)); state.vis(self.posts[j], fold < .999); state.vis(self.studs[j], fold < .999)
            if j >= 4: state.vis(self.words[j], short < .5); state.vis(self.short_words[j - 4], short >= .5)


def rail(kit=None): return Rail()


# ---------------------------------------------------------------- the kernel crate
class Crate(Actor):
    """A crate of pale slats, 0.58 x 0.40 x 0.42 (the 0.5 kernel doll, 0.34 wide, lies inside along x), with a hinged lid, straw and a stencil."""
    W, D, H = .58, .40, .42

    def __init__(self, stencil="bots.wasm", loc=(-.95, -.55, 0), key="kernel crate"):
        super().__init__(key, loc, (0, 0, .3), (0, 0, .15))
        e = self.e; W, D, H = self.W, self.D, self.H; slat = mat("crate slat", hexc("#d8c08a"), 0, .7)
        box("crate floor", W, D, .02, e, slat, (0, 0, LIFT), .004)
        for s in (-1, 1):
            for z in (.03, .14, .25, .33): box("crate side", W, .016, .07, e, slat, (0, s * (D / 2 - .008), z + LIFT), .003)
            for z in (.03, .14, .25, .33): box("crate end", .016, D - .032, .07, e, slat, (s * (W / 2 - .008), 0, z + LIFT), .003)
        for x in (-.16, -.05, .07, .18): box("straw", .012, D - .04, .03, e, CREAM, (x, 0, H - .028 + LIFT), .002)
        self.hinge = empty("crate hinge", e); self.hinge.location = (0, D / 2, H + LIFT)
        box("crate lid", W, D, .02, self.hinge, slat, (0, -D / 2, 0), .004)
        letter("stencil", stencil, .06, e, (0, -(D / 2) - .0005 - LIFT, .14))
        self.inside = Vector((0, 0, .05))

    def open(self, u):
        """u 0 shut, 1 open (the lid turns 110 degrees back on its hinge)."""
        self.hinge.rotation_euler = (math.radians(110) * sm(u), 0, 0)


# ---------------------------------------------------------------- the CPU meter
class Meter(Actor):
    """A glass tube of radius 0.035 and 0.30 high in two brass clips, with red liquid and four marks; a plate "CPU" under it."""
    def __init__(self, key="cpu meter", loc=(0, 0, 0), parent=None):
        super().__init__(key, loc, (0, 0, .15), parent=parent)
        e = self.e
        lathe("meter glass", [(1e-4, 0), (.035, 0), (.035, .30), (1e-4, .30)], e, [mats.glass("meter glass", alpha=.18)], (0, 0, 0), 24)
        self.liq = empty("meter level", e); self.liq.location = (0, 0, .004)       # the liquid stands .004 over the glass bottom and ends .006 under its top (G10)
        lathe("meter liquid", [(1e-4, 0), (.029, 0), (.029, 1.0), (1e-4, 1.0)], self.liq, [mat("meter red", hexc("#E0182D"), 0, .2, 1, emit=hexc("#E0182D"), es=.8)], (0, 0, 0), 20)
        for z in (.04, .26): ring("meter clip", .040, .008, e, BRASS, (0, 0, z))
        for i in range(1, 4): box("meter mark", .02, .004, .004, e, INK, (0, -.037, .30 * i / 4))
        letter("board plate", "CPU", .05, e, (0, -.05, -.05))
        self.fill(0.0)

    def fill(self, v):
        v = cl(v); self.liq.scale = (1, 1, max(.29 * v, 2e-3)); state.vis(self.liq, v > .005)


# ---------------------------------------------------------------- small parts
class Key(Actor):
    """A brass butterfly key 0.16 wide."""
    def __init__(self, key="wind key", loc=(0, 0, 0), parent=None):
        super().__init__(key, loc, parent=parent)
        self.spin = empty("key spin", self.e); self.spin.rotation_euler = (math.pi / 2, 0, 0)
        lathe("key shaft", [(1e-4, 0), (.012, 0), (.012, .08), (1e-4, .08)], self.spin, [BRASS], (0, 0, 0), 12)
        for s in (-1, 1): lathe("key wing", [(1e-4, -.006), (.04, -.006), (.04, .006), (1e-4, .006)], self.spin, [BRASS], (s * .045, 0, .09), 20)

    def turn(self, rounds): self.spin.rotation_euler = (math.pi / 2, 0, 0); self.spin.rotation_euler.rotate_axis("Z", rounds * math.tau)


class PostHorn(Actor):
    """A coiled brass horn of 0.20 on the clock post's side."""
    def __init__(self, key="post horn", loc=(-3.08, 2.80, 1.05)):
        super().__init__(key, loc, (.12, 0, 0))
        e = self.e; e.rotation_euler = (math.pi / 2, 0, 0)
        ring("horn coil", .07, .012, e, BRASS); ring("horn coil 2", .05, .010, e, BRASS)
        lathe("horn bell", [(.012, 0), (.02, .06), (.045, .10), (.05, .11)], e, [BRASS], (.07, 0, 0), 20).rotation_euler = (0, math.pi / 2, 0)


class Letter(Actor):
    """A cream envelope 0.08 x 0.05 that flies."""
    def __init__(self, key="letter"):
        super().__init__(key, (0, 0, 0))
        box("env", .08, .004, .05, self.e, CREAM, (0, 0, -.025), .001); box("env flap", .05, .002, .02, self.e, mats.RED, (0, -.003, .0), .0)


class Sand(Actor):
    """A sand timer: two glass cones of 0.05 in a wood frame, with sand #D9A441."""
    def __init__(self, key="sand timer", loc=(0, 0, 0)):
        super().__init__(key, loc, (0, 0, .1))
        e = self.e; g = mats.glass(key + " glass", alpha=.2); sand = mat("sand", hexc("#D9A441"), 0, .9)
        for z in (0, .22): lathe("sand cap", [(1e-4, 0), (.07, 0), (.07, .012), (1e-4, .012)], e, [mats.WOOD], (0, 0, z + LIFT), 20)
        lathe("sand glass", [(1e-4, .012), (.05, .02), (.008, .11), (.05, .20), (1e-4, .21)], e, [g], (0, 0, LIFT), 20)
        # Each pile of sand grows and shrinks with one scale on all axes about a point of the glass (the neck, the floor): it keeps its shape
        # and stays .003 inside the cones of the glass at any amount (a scale in z alone puts the rim of the top pile out of the glass, and
        # makes a flat disc that G10 reads under the wall of the glass, 8.2 s).
        self.top = empty("sand top", e); self.top.location = (0, 0, .11 + LIFT)
        lathe("sand t", [(1e-4, .002), (.005, .002), (.040, .075), (1e-4, .075)], self.top, [sand], (0, 0, 0), 16)
        self.bot = empty("sand bottom", e); self.bot.location = (0, 0, .022 + LIFT)
        lathe("sand b", [(1e-4, 0), (.042, 0), (1e-4, .07)], self.bot, [sand], (0, 0, 0), 16)
        self.run(0.0)

    def run(self, u):
        u = cl(u); a, b = max(1 - u, 2e-3), max(u, 2e-3); self.top.scale = (a, a, a); self.bot.scale = (b, b, b)
        state.vis(self.top, u < .995); state.vis(self.bot, u > .005)


class Counter(Actor):
    """Digit wheels on a post 0.8 high (as M18's counter): .show(v) turns them like the dial of the drum."""
    def __init__(self, key="day counter", loc=(0, 0, 0), n=3):
        super().__init__(key, loc, (0, 0, .9))
        e = self.e; box("counter post", .04, .04, .8, e, BRASS, (0, 0, LIFT), .006); box("counter box", .12 * n + .06, .10, .16, e, INK, (0, 0, .8), .01)
        cream = mat("counter wheel", hexc("#e9d8ae"), 0, .42); self.wheels = []
        for j in range(n):
            w = empty(f"counter wheel {j}", e); w.location = ((j - (n - 1) / 2) * .12, -.06, .88); self.wheels.append(w)
            lathe("cw", [(1e-4, -.045), (.07, -.045), (.07, .045), (1e-4, .045)], w, [cream], (0, 0, 0), 10).rotation_euler = (0, math.pi / 2, 0)
            for i in range(10): q = -i / 10 * math.tau; text(str(i), .07, w, INK, (0, -math.cos(q) * .072, -math.sin(q) * .072), (math.pi / 2 + q, 0, 0), depth=.002)
        self.n = n

    def show(self, v):
        n = math.floor(v); f = v - n
        for j, w in enumerate(reversed(self.wheels)):
            d = n // 10 ** j % 10; carry = all((n // 10 ** q) % 10 == 9 for q in range(j))
            w.rotation_euler = ((d + (f if carry else 0)) / 10 * math.tau, 0, 0)
