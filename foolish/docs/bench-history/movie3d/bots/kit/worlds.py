"""The toys of the search: the candidate stand and the arm (M11), the toy world table with its marbles and micro cards (M12), the place ruler (M13).
Make all of them in build(). Each motion is a pure function of its arguments: a pose gives u from the scene time.
Masses of small things cast no shadow: the cards and the marbles of a table have one stand-in shadow, the table top (STORYBOARD_BOTS 4.6, 13)."""
import math

import bpy
import numpy as np
from mathutils import Vector

from . import cards, mats, state
from .ease import cl, lerp, outb, seg, sm
from .mats import hexc, mat
from .mesh import ball, box, empty, lathe, lathe_mesh, obj, ring, text

D = bpy.data
LANES = ["#E2B33C", "#C8102E", "#3FB6A8", "#4A8CFF", "#F08A24", "#8B5CF6", "#FFF7EC", "#1E9E5A"]      # the marble of candidate lane i


def _lac(name, hx, rough=.35, coat=.6, metal=0.0, es=0.0):
    return mat(name, hexc(hx), metal, rough, coat, emit=hexc(hx) if es else None, es=es)


def _noshadow(o):
    for x in [o] + list(o.children_recursive): x.visible_shadow = False
    return o


def cylinder(name, r, h, parent, m, loc=(0, 0, 0), n=24):
    return obj(name, lathe_mesh(name, [(1e-4, 0), (r, 0), (r, h), (1e-4, h)], n, smooth=False), parent, [m], loc)


# ---------------------------------------------------------------- M11 the candidate stand and the arm
class Stand:
    """A wooden block with a slot, a number disc on its front and one to three small cards in a fan of 12 degrees.
    The origin is the middle of its foot. .flag(colour, u) raises the pennant; .fall(u) tips it over; .disc(colour) paints the disc."""
    W, DEP, HT = .20, .10, .04

    def __init__(self, n, cards_=(), key=None, parent=None):
        self.key = key or f"stand {n}"; self.n = n
        self.e = state.hidden(empty(self.key, parent))
        self.body = empty(self.key + " body", self.e)          # the part that tips: its pivot is the front lower edge
        self.body.location = (0, -self.DEP / 2, 0)
        box(self.key + " block", self.W, self.DEP, self.HT, self.body, mats.WOOD, (0, self.DEP / 2, 0), .006)
        self.disc_m = _lac(self.key + " disc", "#F3E2BD", .45, .3)
        d = cylinder(self.key + " disc", .035, .006, self.body, self.disc_m, (0, -.004, self.HT / 2), 28); d.rotation_euler = (math.pi / 2, 0, 0)      # y -0.004 to -0.010: 0.004 off the block (G10)
        text(str(n), .045, self.body, mats.INK, (0, -.013, self.HT / 2), depth=.002)      # 0.002 off the disc face
        self.cards = []
        for i, c in enumerate(cards_):
            a = math.radians(12) * (i - (len(cards_) - 1) / 2)
            o = obj(f"{self.key} card {i}", cards.small(c), self.body); o.location = (math.sin(a) * .03, self.DEP / 2, self.HT - .01)
            o.rotation_euler = (math.pi / 2 - .12, a, 0); o.scale = (.8, .8, .8); self.cards.append(o)
        self.pole = empty(self.key + " flag", self.body); self.pole.location = (self.W / 2 - .02, self.DEP / 2 + .03, self.HT)
        cylinder(self.key + " pole", .004, .22, self.pole, mats.BRASS, n=8)
        self.flag_m = _lac(self.key + " pennant", "#F3E2BD", .7, 0)
        p = D.meshes.new(self.key + " pennant"); p.from_pydata([(0, 0, .22), (.09, 0, .195), (0, 0, .17)], [], [(0, 1, 2)])
        obj(self.key + " pennant", p, self.pole, [self.flag_m])
        state.hidden(self.pole)
        _noshadow(self.pole)

    def put(self, loc, yaw=0.0, s=1.0, show=True):
        self.e.location = loc; self.e.rotation_euler = (0, 0, yaw); self.e.scale = (s, s, s); state.vis(self.e, show)
        return self

    def disc(self, hx):
        """The colour of the number disc: "#F3E2BD" with a gold rim for octogen's pick, "#C8102E" for the noisy pick."""
        mats.dial(self.disc_m, "Base Color").default_value = (*hexc(hx), 1)

    def flag(self, hx, u):
        """The pennant rises in 0.3 s with outb: u = seg(t, t0, t0 + 0.3). Cream for the quiet pick, red for the noisy pick."""
        if u <= 0: return
        mats.dial(self.flag_m, "Base Color").default_value = (*hexc(hx), 1)
        k = max(1e-3, outb(u)); self.pole.scale = (1, 1, k); state.vis(self.pole, True)

    def fall(self, u, push=.30):
        """The arm pushes the stand `push` off its place and it tips flat: u 0 to 1 over 0.25 s."""
        x = sm(cl(u * 1.6)); f = sm(seg(u, .45, 1))
        self.body.location = (0, -self.DEP / 2 - push * x, 0); self.body.rotation_euler = (-math.pi / 2 * f, 0, 0)


class Arm:
    """A brass rod of 0.22 on a slide. .push(u) moves the rod 0.30 forward: give it the same u as Stand.fall."""
    def __init__(self, key="arm", parent=None):
        self.key = key; self.e = state.hidden(empty(key, parent))
        box(key + " slide", .06, .40, .03, self.e, mats.DARKG, (0, .14, 0), .006)
        self.rod = empty(key + " rod", self.e)
        r = cylinder(key + " rod mesh", .008, .22, self.rod, mats.BRASS, n=12); r.rotation_euler = (-math.pi / 2, 0, 0); r.location = (0, .22, .045)
        ball(key + " knob", .02, self.rod, mats.BRASS, (0, .22, .045))

    def put(self, loc, yaw=0.0, s=1.0, show=True):
        self.e.location = loc; self.e.rotation_euler = (0, 0, yaw); self.e.scale = (s, s, s); state.vis(self.e, show)
        return self

    def push(self, u, reach=.30):
        x = sm(cl(u * 1.6)) * (1 - sm(seg(u, .7, 1)) * .4); self.rod.location = (0, -reach * x, 0)


# ---------------------------------------------------------------- M12 the toy world table
def _micro_mesh(name, hand, w=cards.MICRO_W, h=cards.MICRO_H):
    """One fan of micro cards as one mesh of quads, face up, flat: [rank suit] from the atlas. The fan opens over 50 degrees.
    Card i lies cards.FAN_STEP * i over card 0, so that two cards never share a plane."""
    V, F, UV = [], [], []
    n = len(hand)
    for i, c in enumerate(hand):
        r, s = cards.index(c) if c else (0, 0)
        a = math.radians(50) * ((i - (n - 1) / 2) / max(1, n - 1)) if n > 1 else 0
        ca, sa = math.cos(a), math.sin(a); b = len(V); z = cards.FAN_STEP * i
        for x, y in ((-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)):
            V.append((x * ca - y * sa, x * sa + y * ca, z))
        F.append((b, b + 1, b + 2, b + 3))
        u0, v0 = r / 9, 1 - (s + 1) / 4
        UV += [(u0, v0), (u0 + 1 / 9, v0), (u0 + 1 / 9, v0 + 1 / 4), (u0, v0 + 1 / 4)]
    me = D.meshes.new(name); me.from_pydata(V, [], F)
    uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", np.array(UV, np.float32).ravel())
    me.materials.append(cards.micro_mat()); return me


class World:
    """A round toy table: radius 0.16, top 0.02, one turned leg, height 0.12. N seats on the rim with fans of micro cards; our seat 0 has a gold dot.
    A groove ring of radius 0.19 with N numbered cups. The origin is the foot centre. hands: one list of cards a seat ("AH" or None for a back).
    .deal(u) flies the fans from the deal cup to the seats; .marble(u, place, lane) gives the place of a marble in the frame of the table;
    .grey(on) gives the rim of a world where a belief rule is off."""
    R, TOP, HT, GR = .16, .02, .12, .19
    CR = .225               # the cups stand just outside the groove ring: a marble rolls off the ring into its cup and never passes through the ring (G10)
    MR = .012               # the world radius of a marble (kit.ball .012, Marbles r): it rolls .002 over the top of the groove ring
    FAN_R = .06             # the fans start here and point out: the tip of a card (0.126) stays inside the seat marks (0.136) and the rim (0.154)

    def __init__(self, seats, key, hands=None, parent=None):
        self.n, self.key = seats, key
        self.e = state.hidden(empty(key, parent))
        top = cylinder(key + " top", self.R, self.TOP, self.e, mats.FELT, (0, 0, self.HT - self.TOP), 48)      # the stand-in shadow of the table
        self.rim_m = mat(key + " rim", (.86, .58, .20), 1, .24)
        rim = ring(key + " rim", self.R, .006, self.e, self.rim_m, (0, 0, self.HT + .0095), n=48)
        leg = lathe(key + " leg", [(1e-4, 0), (.06, 0), (.06, .012), (.025, .02), (.018, .05), (.028, .07), (.016, .09), (.03, self.HT - self.TOP - .003), (1e-4, self.HT - self.TOP - .003)], self.e, [mats.WOOD], n=20, smooth=True)
        groove = ring(key + " groove", self.GR, .007, self.e, mats.DARKG, (0, 0, self.HT - .012), n=48)
        self.cups, self.fans = [], []
        self.fan_z = 0.0                # the height of the fans over the foot: cards.lay sets it from the top with the first fan
        hands = hands or [[None] * 4 for _ in range(seats)]
        for i in range(seats):
            a = self.seat_angle(i)
            c = cylinder(f"{key} cup {i + 1}", .018, .018, self.e, mats.BRASS, (math.sin(a + math.pi / seats) * self.CR, -math.cos(a + math.pi / seats) * self.CR, self.HT - .042), 16)
            text(str(i + 1), .022, c, mats.CREAM, (0, -.02, .03), depth=.002).rotation_euler = (math.pi / 2, 0, 0)
            self.cups.append(c)
            f = obj(f"{key} fan {i}", _micro_mesh(f"{key} fan {i}", hands[i]), self.e)
            f.location = self.seat_point(i, self.FAN_R); f.rotation_euler = (0, 0, a + math.pi); self.fans.append(f)
            self.fan_z = cards.lay(f, top)
            mark = ball(f"{key} seat {i}", .0065, self.e, mats.GOLD if i == 0 else mats.CREAM, self.seat_point(i, .130))
            mark.location.z = self.HT + .002
        for o in [rim, leg, groove] + self.cups + self.fans: _noshadow(o)
        for o in self.e.children_recursive:
            if o.name.startswith(key + " seat") or o.name.startswith("t_"): o.visible_shadow = False
        top.visible_shadow = True

    def seat_angle(self, i):
        """Seat 0 (our seat) faces the camera side (-y)."""
        return i / self.n * math.tau

    def seat_point(self, i, r=.10):
        a = self.seat_angle(i); return Vector((math.sin(a) * r, -math.cos(a) * r, self.fan_z))

    def put(self, loc, yaw=0.0, s=1.0, show=True):
        self.e.location = loc; self.e.rotation_euler = (0, 0, yaw); self.e.scale = (s, s, s); state.vis(self.e, show and s > 1e-3)
        return self

    def deal(self, u):
        """u 0 to 1 over 0.4 s: each fan arcs from the deal cup at the centre to its seat, seat 0 first."""
        for i, f in enumerate(self.fans):
            w = .5 * i / max(1, self.n - 1); x = sm(seg(u, w, w + .5)); p = self.seat_point(i, self.FAN_R)
            f.location = Vector((0, 0, self.fan_z)).lerp(p, x) + Vector((0, 0, .08 * 4 * x * (1 - x)))
            f.scale = (max(1e-3, x),) * 3; state.vis(f, x > 1e-3)

    def grey(self, on):
        """The grey rim of a world where a belief rule is off (B04)."""
        if on: mats.dial(self.rim_m, "Base Color").default_value = (*hexc("#7D7F86"), 1); mats.dial(self.rim_m, "Metallic").default_value = 0.0

    def marble(self, u, place):
        """A play-out: the marble makes 1.5 turns in the groove at a constant rate and drops into the cup of `place` (1 to N). u 0 to 1. In the frame of the table."""
        cup = place - 1; end = (cup + .5) / self.n * math.tau
        s = max(abs(self.e.scale.z), 1e-3); top = self.HT - .012 + .007; ride = top + (self.MR + .002) / s      # on the ring, at any table scale
        if u < .85:
            a = end - 1.5 * math.tau * (1 - u / .85); r = self.GR; z = ride
        else:                                                                   # off the ring to the outside, then down into the cup
            a = end; r = self.GR + (self.CR - self.GR) * sm(seg(u, .85, .92))
            z = ride + (self.HT - .024 + .002 / s + self.MR / s - ride) * sm(seg(u, .9, 1))
        return Vector((math.sin(a) * r, -math.cos(a) * r, z))


class Marbles:
    """All brass marbles of a stage as one point object. .set(points, lanes): points in world units, lanes the lane number of each (its colour, LANES)."""
    def __init__(self, key="marbles", n=64, r=.012):
        me = D.meshes.new(key); me.vertices.add(n); me.attributes.new("idx", "INT", "POINT"); me.attributes.new("sc", "FLOAT", "POINT")
        self.n, self.e = n, state.hidden(obj(key, me)); self.e.visible_shadow = False
        col = D.collections.new(key + "_c")
        for i, hx in enumerate(LANES):
            b = D.objects.new(f"{key} lane {i}", lathe_mesh(f"{key} lane {i}", [(max(1e-4, r * math.sin(a / 8 * math.pi)), -r * math.cos(a / 8 * math.pi)) for a in range(9)], 12))
            b.data.materials.append(mat(f"{key} lane {i}", hexc(hx), 1 if i == 0 else .6, .2, .5)); col.objects.link(b)
        g = D.node_groups.new(key, "GeometryNodeTree"); g.interface.new_socket("G", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("G", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        nd, ln = g.nodes, g.links; gi, go = nd.new("NodeGroupInput"), nd.new("NodeGroupOutput")
        ci = nd.new("GeometryNodeCollectionInfo"); ci.inputs[0].default_value = col; ci.inputs[1].default_value = True; ci.inputs[2].default_value = True
        ip = nd.new("GeometryNodeInstanceOnPoints"); ip.inputs["Pick Instance"].default_value = True
        def attr(nm, ty): a = nd.new("GeometryNodeInputNamedAttribute"); a.data_type = ty; a.inputs[0].default_value = nm; return a.outputs[0]
        ln.new(gi.outputs[0], ip.inputs["Points"]); ln.new(ci.outputs[0], ip.inputs["Instance"]); ln.new(attr("idx", "INT"), ip.inputs["Instance Index"]); ln.new(attr("sc", "FLOAT"), ip.inputs["Scale"]); ln.new(ip.outputs[0], go.inputs[0])
        self.e.modifiers.new("gn", "NODES").node_group = g

    def set(self, points, lanes):
        m = min(self.n, len(points)); P = np.zeros((self.n, 3), np.float32); I = np.zeros(self.n, np.int32); S = np.zeros(self.n, np.float32)
        if m: P[:m] = np.array([tuple(p) for p in points[:m]], np.float32); I[:m] = lanes[:m]; S[:m] = 1
        me = self.e.data; me.vertices.foreach_set("co", P.ravel()); me.attributes["idx"].data.foreach_set("value", I); me.attributes["sc"].data.foreach_set("value", S); me.update()
        state.vis(self.e, m > 0)


# ---------------------------------------------------------------- M13 the place ruler
class Ruler:
    """A vertical cream board, 0.25 high for each place; place 1 at the top, high is better. A thin red line at (N + 1) / 2, the line of equal play.
    A gold bead on a wire at the right edge with a small plate for a name and a number. The sign "better" with an arrow stands on top.
    .set(value, u, frm) slides the bead from frm to value: u = seg(t, t0, t0 + 0.6). The plate shows `name` and the value with two decimals."""
    def __init__(self, seats, key="ruler", name="", parent=None):
        self.n, self.key, self.name = seats, key, name; self.h = .25 * seats; self.e = state.hidden(empty(key, parent))
        cream = _lac(key + " board", "#F3E2BD", .5, .3)
        box(key + " board", .12, .02, self.h + .10, self.e, cream, (0, 0, 0), .006)
        for p in range(1, seats + 1):
            z = self.z(p); box(f"{key} tick {p}", .04, .004, .006, self.e, mats.INK, (-.035, -.011, z - .003), 0)
            text(str(p), .07, self.e, mats.INK, (.012, -.013, z), depth=.003)
        box(key + " even", .12, .004, .008, self.e, _lac(key + " even", "#C8102E", .4, .3, es=1.5), (0, -.013, self.z((seats + 1) / 2) - .004), 0)
        cylinder(key + " wire", .003, self.h, self.e, mats.BRASS, (.075, 0, self.z(seats)), 8)
        self.bead = ball(key + " bead", .035, self.e, mats.GOLD, (.075, 0, self.z(1)))
        self.plate = empty(key + " plate", self.bead); self.plate.location = (.21, -.02, 0)
        box(key + " plate g", .30, .012, .10, self.plate, mats.GOLD, (0, .004, -.05), .004)
        box(key + " plate i", .29, .012, .09, self.plate, mats.INK, (0, -.002, -.045), .004)
        self.label = text(name or " ", .032, self.plate, mats.LABEL, (0, -.01, .018), depth=.002)
        self.value = text("0.00", .038, self.plate, mats.LABEL, (0, -.01, -.022), depth=.002)
        state.LABELS.append((self.label, name, self.e)); state.LABELS.append((self.value, "ruler value", self.e))
        sign = empty(key + " sign", self.e); sign.location = (0, 0, self.h + .16)
        text("better", .07, sign, mats.LABEL, (0, -.01, 0), depth=.004)
        arrow = D.meshes.new(key + " arrow"); arrow.from_pydata([(-.03, 0, .05), (.03, 0, .05), (0, 0, .10)], [], [(0, 1, 2)])
        obj(key + " arrow", arrow, sign, [mats.LABEL]); box(key + " arrow shaft", .014, .004, .05, sign, mats.LABEL, (0, 0, .0), 0)
        for o in self.e.children_recursive: o.visible_shadow = o.name in (key + " board",)

    def z(self, place):
        """The height of a place on the board: place 1 at the top."""
        return .05 + self.h * (1 - (place - 1) / max(1, self.n - 1)) if self.n > 1 else .05

    def put(self, loc, yaw=0.0, s=1.0, show=True):
        self.e.location = loc; self.e.rotation_euler = (0, 0, yaw); self.e.scale = (s, s, s); state.vis(self.e, show)
        return self

    def set(self, value, u=1.0, frm=None, digits=2):
        v = value if frm is None else lerp(frm, value, sm(u))
        self.bead.location = (.075, 0, self.z(v)); self.value.data.body = f"{v:.{digits}f}"
