"""M18, the exact solver: the double clock and the wire tree. B06 and B19 use them.

    clock = solver.Clock(loc=(2.0, -.9, .55), size=2.0)        # in build()
    clock.put()                                                  # in pose(): on stage at rest
    clock.press(0, u)       # button 0 (left) or 1 (right) goes down 0.012 with u from 0 to 1
    clock.hand(0, turns)    # the hand of face 0 or 1, in turns from 12 o'clock
    clock.count(v)          # the counter wheels show v; a value between two numbers turns the wheels as an odometer does

    tree = solver.Tree(loc=(0, -1.2, .6), ours=[...], theirs=[...], win=(1, 0, 1, 0))
    tree.grow(levels)       # levels from 0 to 4: level k draws while levels goes from k - 1 to k; its cards pop at the end
    tree.prune(level, u)    # the losing branches of a level (the siblings of the gold path) turn dark and fold down; u 0 to 1 (give it 0.3 s)
    tree.glow(x)            # the gold path glows: emission 3 * x
    tree.sink(u)            # the whole tree folds into the table
    tree.first              # the card of the first move of the gold path; tree.spot(path) is the rig point of a joint card

Each call sets its part from the rest state, so a pose calls each one that it needs in every frame (rest: the tree is not grown, hidden).
The tree is a fixed shape (no random draws): branch counts `fan`, rise 0.28 for each level, spread 2.2 at the top.
Cards alternate by level: our move at odd levels, their reply at even levels, never the same card twice on one path."""
import math

import bpy
from mathutils import Quaternion, Vector

from . import cards, mats, state
from .actor import Actor, in_rig
from .ease import cl, outb, seg, sm
from .mats import BRASS, INK, hexc, mat
from .mesh import ball, box, empty, lathe, link, obj, ring, text

D = bpy.data
WALNUT = "#5A3A22"
DARK = "#3A2A22"


class Clock(Actor):
    """A chess clock of walnut: two faces, two brass buttons on top, a counter window between the faces. Origin: the bottom centre."""
    W, DP, HT, R = .36, .12, .18, .065

    def __init__(self, key="double clock", loc=(0, 0, 0), rot=(0, 0, 0), size=1.0, digits=6, lsize=.10, air=.003):
        super().__init__(key, loc, (0, -.07 * size, .10 * size), (0, 0, .09 * size), rot=rot, lsize=lsize, plate_at=(0, -.16 * size, -.02))
        self.size = size; e = self.e; W, DP, HT, R = self.W, self.DP, self.HT, self.R
        walnut = mat(key + " walnut", hexc(WALNUT), 0, .42, .6)
        white = mat(key + " face", hexc("#F6F1E6"), 0, .35, .4)
        body = empty(key + " body", e); body.scale = (size, size, size); self.body = body
        box(key + " case", W, DP, HT, body, walnut, (0, 0, 0), .012)
        box(key + " top", W - .03, DP - .03, .008, body, walnut, (0, 0, HT + air), .004)       # air (clock units) over the case (G10)
        self.hands, self.buttons = [], []
        for i, x in enumerate((-.11, .11)):
            f = empty(f"{key} face{i}", body); f.location = (x, -DP / 2 - .002, .095); f.rotation_euler = (math.pi / 2, 0, 0)
            lathe(f"{key} dial{i}", [(1e-4, 0), (R, 0), (R, .004), (1e-4, .004)], f, [white], n=40, smooth=False)
            ring(f"{key} rim{i}", R + .004, .005, f, BRASS, (0, 0, .004), n=40)
            for k in range(12):
                a = k / 12 * math.tau
                box(f"{key} tick{i}", .004, .012 if k % 3 == 0 else .007, .002, f, INK, (math.sin(a) * R * .8, math.cos(a) * R * .8, .006), 0)      # 0.002 over the dial.rotation_euler = (0, 0, -a)
            h = empty(f"{key} hand{i}", f); h.location = (0, 0, .010)          # over the ticks, which it sweeps
            box(f"{key} handbar{i}", .005, R * .78, .002, h, INK, (0, R * .33, 0), .001)
            ball(f"{key} hub{i}", .006, f, BRASS, (0, 0, .012))
            self.hands.append(h)
            b = empty(f"{key} button{i}", body); b.location = (x, 0, HT)
            lathe(f"{key} btn{i}", [(1e-4, .03), (.02, .03), (.02, 0)], b, [BRASS], n=20)
            self.buttons.append(b)
        # The counter: digit wheels behind a brass window between the faces.
        self.wheels = []; wr, ww = .02, .0135
        x0 = -(digits - 1) / 2 * ww
        for k in range(digits):
            w = empty(f"{key} wheel{k}", body); w.location = (x0 + (digits - 1 - k) * ww, -DP / 2 + wr - .006, .095)
            cyl = lathe(f"{key} wcyl{k}", [(1e-4, -ww / 2 + .0007), (wr, -ww / 2 + .0007), (wr, ww / 2 - .0007), (1e-4, ww / 2 - .0007)], w, [white], n=20, smooth=False)
            cyl.rotation_euler = (0, math.pi / 2, 0)
            for i in range(10):
                q = -i / 10 * math.tau
                o = text(str(i), .016, w, INK, (0, -math.cos(q) * (wr + .0004), -math.sin(q) * (wr + .0004)), (math.pi / 2 + q, 0, 0), depth=.0005); o.visible_shadow = False
            self.wheels.append(w)
        fw = digits * ww + .01
        # The window shows one band of digits: the bars cover the wheels above and below it.
        for z in (.095 + .011, .095 - .011 - .014):
            box(key + " frameh", fw, .006, .014, body, BRASS, (0, -DP / 2 - .009, z), .002)        # in front of the wheels, clear of them
        for s in (-1, 1):
            box(key + " framev", .005, .006, .036, body, BRASS, (s * fw / 2, -DP / 2 - .009, .095 - .018), .002)
        self.count(0)

    def press(self, i, u):
        """Button i goes down by 0.012 (u 0 to 1)."""
        self.buttons[i].location = (self.buttons[i].location.x, 0, self.HT - .012 * cl(u))

    def hand(self, i, turns):
        self.hands[i].rotation_euler = (0, 0, -turns * math.tau)

    def count(self, v):
        """The wheels show v. A wheel turns on during the last unit of the wheel to its right, as an odometer."""
        v = max(0.0, v)
        for k, w in enumerate(self.wheels):
            p = 10 ** k; d = math.floor(v / p) % 10
            low = v - math.floor(v / p) * p if k else v - math.floor(v)
            f = (low - (p - 1)) if k else low
            w.rotation_euler = ((d + max(0.0, f)) / 10 * math.tau, 0, 0)


class Node:
    def __init__(self, path, parent):
        self.path, self.parent, self.kids = path, parent, []
        self.level = len(path)


class Tree(Actor):
    """Gold wires that grow from the table, level by level, with a micro card at each joint. Origin: the root on the table top."""
    def __init__(self, key="wire tree", loc=(0, 0, 0), rot=(0, 0, 0), fan=(3, 3, 2, 2), rise=.28, spread=2.2, back=.10,
                 ours=("7H", "QS", "9D", "KC", "TS"), theirs=("8S", "JH", "AD", "6C", "QD"), win=(1, 0, 1, 0), lsize=.12):
        super().__init__(key, loc, (0, 0, 0), (0, len(fan) * back / 2, len(fan) * rise / 2), rot=rot, lsize=lsize, plate_at=(0, -.40, 0))
        e = self.e; self.fan, self.win = fan, tuple(win)
        self.levels = len(fan)
        root = Node((), None); self.nodes = []
        todo = [root]
        while todo:
            n = todo.pop(0)
            if n.level == self.levels: continue
            for i in range(fan[n.level]):
                c = Node(n.path + (i,), n); n.kids.append(c); self.nodes.append(c); todo.append(c)
        leaves = [n for n in self.nodes if n.level == self.levels]
        for i, n in enumerate(leaves): n.x = (i - (len(leaves) - 1) / 2) / max(1, len(leaves) - 1) * spread
        for n in sorted(self.nodes, key=lambda n: -n.level):
            if n.kids: n.x = sum(k.x for k in n.kids) / len(n.kids)
        for n in self.nodes: n.j = Vector((n.x, back * n.level, rise * n.level))      # the joint, in tree units

        # Materials: one for each prune root (a sibling of the gold path), one for the gold path.
        self.gold = mat(key + " gold", (1, .66, .26), 1, .12, emit=(1, .62, .18), es=0); self.glow_d = mats.dial(self.gold, "Emission Strength")
        self.prunes = {}                 # level -> [(node, base colour dial, metallic dial)]
        for n in self.nodes:
            on = n.path == self.win[:n.level]
            par_on = n.path[:-1] == self.win[:n.level - 1]
            if not on and par_on:
                m = mat(f"{key} branch {n.path}", (1, .66, .26), 1, .12)
                n.mat = m; self.prunes.setdefault(n.level, []).append((n, mats.dial(m, "Base Color"), mats.dial(m, "Metallic"), mats.dial(m, "Roughness")))
            n.on = on

        # The objects: each node has a pivot at its parent's joint; its wire, its card and the pivots of its kids hang under it.
        hands = {1: list(ours), 0: list(theirs)}
        for n in self.nodes:
            m = self.gold if n.on else self._mat_of(n)
            up = n.parent.pivot if n.parent and n.parent.path else e
            n.pivot = empty(f"{key} pivot {n.path}", up); n.pivot.rotation_mode = "QUATERNION"
            base = n.parent.j if n.parent and n.parent.path else Vector((0, 0, 0))
            n.pivot.location = self._rel(n)
            d = n.j - base
            pts = [Vector((0, 0, 0)) * (1 - s) ** 2 + Vector((0, 0, d.z * .9)) * 2 * (1 - s) * s + d * s * s for s in (i / 8 for i in range(9))]
            n.wire = self._wire(f"{key} wire {n.path}", pts, n.pivot, m)
            used = set(x.card for x in self._chain(n.parent))
            hand = [c for c in hands[n.level % 2] if c not in used]
            shift = sum(n.path[:-1])
            n.card = hand[(n.path[-1] + shift) % len(hand)]
            o = obj(f"{key} card {n.path}", cards.small(n.card, .045, .062, .002), n.pivot); o.location = d + Vector((0, -.012, .031 + .006)); o.rotation_euler = (math.pi / 2, 0, 0)
            o.visible_shadow = False; n.co = state.hidden(o)
        self.first = next(n.card for n in self.nodes if n.level == 1 and n.on)
        lathe(key + " socket", [(1e-4, 0), (.05, 0), (.04, .025), (.012, .04), (1e-4, .04)], e, [BRASS], n=24)
        state.hidden(e)

    def _rel(self, n):
        """The place of a node's pivot in the frame of its parent's pivot (or the root)."""
        base = n.parent.j if n.parent and n.parent.path else Vector((0, 0, 0))
        pb = n.parent.parent.j if n.parent and n.parent.path and n.parent.parent and n.parent.parent.path else Vector((0, 0, 0))
        return base - pb if n.parent and n.parent.path else base

    def _chain(self, n):
        out = []
        while n is not None and n.path: out.append(n); n = n.parent
        return out

    def _mat_of(self, n):
        while n.parent is not None and n.parent.path and not hasattr(n, "mat"): n = n.parent
        return n.mat if hasattr(n, "mat") else self.gold

    def _wire(self, name, pts, parent, m):
        c = D.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = .006; c.bevel_resolution = 1; c.use_fill_caps = True
        s = c.splines.new("POLY"); s.points.add(len(pts) - 1)
        for p, q in zip(s.points, pts): p.co = (*q, 1)
        c.bevel_factor_end = 0.0; c.materials.append(m)
        o = link(D.objects.new(name, c), parent); o.visible_shadow = True
        return o

    # ------------------------------------------------------------ the frame
    def grow(self, levels):
        """levels from 0 to len(fan). Level k draws while levels goes from k - 1 to k; its cards pop in the last 0.2 of that."""
        self.put(show=levels > 0)
        for n in self.nodes:
            u = cl(levels - (n.level - 1))
            n.wire.data.bevel_factor_end = sm(u)
            k = outb(seg(levels, n.level - .2, n.level))
            if k > 0: n.co.scale = (k, k, k); state.vis(n.co, True)

    def prune(self, level, u):
        """The siblings of the gold path at this level, with all under them, turn dark and fold down (u 0 to 1)."""
        k = sm(u); dark = hexc(DARK)
        for n, col, met, rough in self.prunes.get(level, ()):
            g = (1, .66, .26); col.default_value = (*[a + (b - a) * min(1, 2 * u) for a, b in zip(g, dark)], 1)
            met.default_value = 1 - .8 * min(1, 2 * u); rough.default_value = .12 + .4 * min(1, 2 * u)
            d = Vector((n.j.x - (n.parent.j.x if n.parent.path else 0), n.j.y - (n.parent.j.y if n.parent.path else 0), 0))
            if d.length < 1e-6: d = Vector((1 if n.path[-1] else -1, 0, 0))
            axis = Vector((0, 0, 1)).cross(d.normalized())
            n.pivot.rotation_quaternion = Quaternion(axis, math.radians(80) * k)

    def glow(self, x):
        self.glow_d.default_value = 3 * x

    def sink(self, u):
        """The tree folds into the table: it flattens and shrinks to the root (u 0 to 1)."""
        k = sm(u)
        if k > 0: s = 1 - .6 * k; self.e.scale = (s, s, max(1e-3, 1 - k)); state.vis(self.e, k < .999 and state.wanted(self.e))

    def spot(self, path):
        """The rig point of the card at the joint of the node at path, at rest (grown, not folded)."""
        n = next(n for n in self.nodes if n.path == tuple(path))
        return in_rig(self.e) @ (n.j + Vector((0, -.012, .037)))
