"""The game table of Act II (B04 to B06, STORYBOARD_BOTS "props.Board, 4 seats"), the small plain dolls that sit at it, and a stand-in
for a city doll while kit/citydolls.py is not in the tree.

    t = gametable.Table("game table", (0.2, -1.5), r=.75, seats=4)       # in build()
    t.put()                                                                # in pose()
    t.seat(i, r)            # a point on the felt in front of seat i (0 is the seat toward -y, then counter-clockwise), in rig units
    t.card_z(layer, s)      # the z of a card of scale s that lies on the felt, in layer 0, 1, ... (no two cards share a plane)
    d = gametable.Plain("plain 1", "greyblue", h=.35)                     # a small plain doll; d.put(loc, yaw, hop, show)
    c = gametable.city(i, key, h=2.2)                                     # BP-A's citydolls.make(i), else a STAND-IN; c.put(loc, yaw, s, sq, show)

The felt top is at Z_FELT over the table origin. A flat thing on it sits GAP or more over it (RULES_FOR_BUILDERS: no z-fighting)."""
import importlib
import math

from mathutils import Vector

from . import dolls, mats, notebook, state
from .actor import Actor
from .mesh import empty, lathe, obj, ring

GAP = .003                                  # a card lies this far over the felt, and each layer adds this again
SEATS = notebook.SEATS[:4]                  # seat marks 1 to 4: grey-blue, cream, wine, gold, as the tabs of the notebook
LEAD = ["#FF5FA2", "#4FA89B", "#3FB6A8", "#D7263D", "#1C1A1F", "#F08A24", "#1F4E9A", "#C8102E"]   # the lead colour of city doll i
PLAIN = {"greyblue": SEATS[0], "cream": SEATS[1], "wine": SEATS[2]}


def _paint(name, img, hx):
    """Lacquer from a texture of BOTS_TEX (kit/mats.painted with the images of this film), or a plain lacquer of hx without the file."""
    ci, mi = mats.bots_img(img + ".png"), mats.bots_img(img + "_m.png", True)
    if ci is None: return mats.mat(name, mats.hexc(hx), 0, .28, 1)
    m = mats.mat(name, (1, 1, 1), 0, .28, 1); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    c = nt.nodes.new("ShaderNodeTexImage"); c.image = ci; nt.links.new(c.outputs[0], b.inputs["Base Color"])
    if mi is not None:
        k = nt.nodes.new("ShaderNodeTexImage"); k.image = mi
        mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = .55
        nt.links.new(k.outputs[0], mu.inputs[0]); nt.links.new(mu.outputs[0], b.inputs["Metallic"])
    return m


class Table:
    """A round table on a turned leg: wood top, green felt, brass rim, a coloured seat mark at each seat."""
    def __init__(self, key, xy, r=.75, seats=4, z=.55, colours=SEATS):
        self.key, self.r, self.n, self.z = key, r, seats, z
        self.a = Actor(key, (xy[0], xy[1], 0), port=(0, 0, z + .02)); e = self.a.e; m = mats
        lathe(key + " leg", [(.16, 0), (.18, .03), (.07, .08), (.05, .30), (.09, .45), (.10, z - .04), (1e-4, z - .04)], e, [m.WOOD], n=32)
        lathe(key + " top", [(1e-4, z - .04), (r + .03, z - .04), (r + .03, z), (1e-4, z)], e, [m.WOOD], n=64)
        lathe(key + " felt", [(1e-4, z + GAP), (r, z + GAP), (r, z + GAP + .006), (1e-4, z + GAP + .006)], e, [m.FELT], n=64)   # GAP over the wood (G10)
        ring(key + " rim", r + .02, .012, e, m.BRASS, (0, 0, z + GAP + .004))
        self.felt = z + GAP + .006
        self.marks = []
        for i in range(seats):
            p = self.local(i, r - .06); mk = mats.mat(f"{key} seat {i + 1}", mats.hexc(colours[i % len(colours)]), 0, .3, 1)
            d = lathe(f"{key} mark {i + 1}", [(1e-4, 0), (.05, 0), (.05, .004), (1e-4, .004)], e, [mk], n=24)
            d.location = (p.x, p.y, self.felt + GAP); self.marks.append(d)

    def local(self, i, r):
        a = i / self.n * math.tau; return Vector((math.sin(a) * r, -math.cos(a) * r, self.felt))

    def seat(self, i, r=None):
        """A point on the felt in front of seat i, in rig units (the table does not turn)."""
        return self.a.loc + self.local(i, self.r * .62 if r is None else r)

    def angle(self, i): return i / self.n * math.tau

    def card_z(self, layer=0, s=1.0, d=.006):
        """The rig z of the centre of a small card (cards.small, thickness d) of scale s in this layer."""
        return self.felt + GAP + (GAP + d * s) * layer + d * s / 2       # a layer is a card thick and GAP more: no two cards touch

    def put(self, show=True): self.a.put(show=show)


class Plain:
    """A small plain doll of the kit lathe, painted with plain_<paint>.png, h high."""
    def __init__(self, key, paint, h=.35):
        k = h / 2.4; self.key, self.k = key, k
        self.e = state.hidden(empty(key)); self.e.scale = (k, k, k)
        lac = _paint(key + " paint", "plain_" + paint, PLAIN.get(paint, "#D9B88A"))
        obj(key + " bot", dolls.BOT.copy(), self.e, [lac, mats.WOOD]); obj(key + " top", dolls.TOP.copy(), self.e, [lac, mats.WOOD])

    def put(self, loc, yaw=0.0, hop=0.0, show=True, sq=1.0):
        self.e.location = Vector(loc) + Vector((0, 0, hop)); self.e.rotation_euler = (0, 0, yaw)
        self.e.scale = (self.k, self.k, self.k * sq); state.vis(self.e, show)


class _StandIn:
    """STAND-IN for citydolls.CityDoll: the two kit halves with the city paint, h high. Only set() as CityDoll.set."""
    def __init__(self, i, key, h):
        self.i, self.k = i, h / 2.4
        self.e = state.name(key, state.hidden(empty(key)))
        lac = _paint(key + " paint", f"city_{i}", LEAD[i])
        self.bot = obj(key + " bot", dolls.BOT.copy(), self.e, [lac, mats.WOOD])
        self.top = obj(key + " top", dolls.TOP.copy(), self.e, [lac, mats.WOOD])
        self.mats = [lac]

    def set(self, loc, yaw=0.0, s=1.0, sq=1.0, show=True):
        k = self.k * s; self.e.location = loc; self.e.rotation_euler = (0, 0, yaw); self.e.scale = (k, k, k * sq); state.vis(self.e, show and s > 1e-3)


USE_CITYDOLLS = False        # the one-line switch: True when BP-A's kit/citydolls.py is committed and renders


def city(i, key, h=2.2):
    """City doll i (0 Miami ... 7 Moscow) at height h: BP-A's citydolls.make(i) when USE_CITYDOLLS, else a STAND-IN.
    Both answer .set(loc, yaw, s, sq, show) and have .e."""
    if USE_CITYDOLLS:
        cd = importlib.import_module("kit.citydolls"); return cd.make(i, scale=h / 2.2)
    return _StandIn(i, key, h)
