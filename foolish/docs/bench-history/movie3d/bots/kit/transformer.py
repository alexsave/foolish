"""M19: the transformer of B13 (the small policy network `nitro`), its workbench, the reader doll and the win gauge.

Make all of these in build(). Every motion is a pure function of its arguments.
Units are metres. The model frame: x goes right, y goes away from the camera, z goes up; the origin is the centre of the front edge of the bench top.
The cabinet stands in the model frame from x -1.30 to 1.30, y 0 to 0.60 and z 0 to 1.80; the answer fan stands on its roof.

All words and numbers on the model come from the caller (story.py and facts.py): the token list, the answer card and the counter plate text.
The thread pattern is PATTERN, a fixed table with no random draw (STORYBOARD_BOTS.md B13)."""
import math

import bpy
import numpy as np
from mathutils import Quaternion, Vector

from . import cards, dolls, state
from .actor import Actor
from .ease import bump, cl, lerp, seg, sm
from .mats import BRASS, CREAM, GOLD, INK, WOOD, glass, hexc, mat
from .mesh import ball, box, empty, lathe, link, obj, ring, text
from .world import RIG

D = bpy.data

N = 24                          # token positions that the model shows
PITCH = .10                     # the distance between two tokens
TILE = (.085, .116)             # a token tile: width, height
TILT = math.radians(75)         # a tile on the rail leans back by 15 degrees
RAIL_Y, RAIL_Z = .06, .06       # the bottom edge of each tile on the rail: 2 mm over the rail top (.055), with room for the tilted back face
LAYER_Z = (.70, 1.25)           # the tops of the two glass shelves
BEAD_R, BEAD_Y = .035, .22
RING_Y = BEAD_Y + .07           # the feed-forward rings stand behind the beads
FAN_C, FAN_R, FAN_A = Vector((0, .40, 1.32)), 1.10, math.radians(60)    # the answer fan: centre, radius, half the angle
SLOTS = 54                      # 52 cards, then "PICK UP" and "STOP"
SLOT = (.040, .055)
THREAD_R = (.004, .012)         # the thinnest and the thickest attention thread
GOLD_R = .014                   # the answer thread

LIGHT_WOOD = hexc("#D9B88A")
HEAD = (hexc("#F3E2BD"), hexc("#C8102E"))         # head 1 cream, head 2 red


def flat(name, c, es=1.5):
    """Flat emissive paint: the threads read the same at 1 sample, and they cast no shadow."""
    return mat(name, (0, 0, 0), 0, 1.0, emit=c, es=es)


def x_of(i): return (i - (N - 1) / 2) * PITCH


def is_card(c):
    """Is c a card of the atlas (6 to ace), as "9H" or "10H"?"""
    try: cards.index(c); return len(c) in (2, 3) and c[-1] in cards.SUITS
    except ValueError: return False


def tube_mesh(name, pts, r=1.0, sides=6, cap=True):
    """A tube with `sides` sides along the points pts (at least two). Each ring is square to the mean direction there."""
    P = [Vector(p) for p in pts]; V, F = [], []
    up = Vector((0, 0, 1))
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        a = d.cross(up if abs(d.dot(up)) < .95 else Vector((1, 0, 0))).normalized(); b = d.cross(a)
        for k in range(sides):
            w = k / sides * math.tau; V.append(p + (a * math.cos(w) + b * math.sin(w)) * r)
    for i in range(len(P) - 1):
        for k in range(sides): F.append((i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k))
    if cap: F += [tuple(range(sides - 1, -1, -1)), tuple(range((len(P) - 1) * sides, len(P) * sides))]
    me = D.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); me.update()
    return me


def prism(name, pts, z0, z1):
    """A flat prism: the polygon pts (x, y) between the heights z0 and z1."""
    n = len(pts); v = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    me = D.meshes.new(name); me.from_pydata(v, [], f); me.update(); return me


UNIT = None
def unit_tube():
    """One tube of radius 1 from the origin to (0, 0, -1). A thread is this mesh with the scale (r, r, length)."""
    global UNIT
    if UNIT is None: UNIT = tube_mesh("thread", [(0, 0, 0), (0, 0, -1)])
    return UNIT


class Thread:
    """A straight thread from a (the top end) to b, in the frame of its parent. grow(s): 0 to 1 from a toward b. slack(s): the top end drops toward b."""
    def __init__(self, name, parent, a, b, r, m):
        self.a, self.b, self.r = Vector(a), Vector(b), r; d = self.b - self.a; self.L = d.length
        me = unit_tube(); self.e = obj(name, me, parent, [m], self.a); self.e.visible_shadow = False
        sl = self.e.material_slots[0]; sl.link = "OBJECT"; sl.material = m          # all threads share one mesh, so the colour sits on the object
        # a roll of 15 degrees about the axis: no side face of a thread in the plane of the beads lies in that plane, so threads that cross
        # in the plane do not share a face plane (G10)
        self.e.rotation_euler = (d.to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), math.radians(15))).to_euler(); self.e.scale = (r, r, self.L)

    def set(self, grow=1.0, slack=0.0):
        """grow: the share that has come out of the top end. slack: the share of the top that has dropped to the bottom end."""
        g, s = cl(grow), cl(slack); n = g * (1 - s)
        state.vis(self.e, n > 1e-3)
        if n <= 1e-3: return
        self.e.location = self.a + (self.b - self.a) * s
        self.e.scale = (self.r, self.r, self.L * n)


# The places of the row (STORYBOARD_BOTS.md B13, "The real shape"): CLS; the role; HAND and 5 cards; TRUMP and its card;
# TABLE and 2 cards; SIZES and 2 size tiles; HISTORY and 7 events. The model checks that the scene's tokens follow it.
CLS_AT = 0
WORDS = (1, 2, 8, 10, 13, 16)           # the six word tiles: ATTACK (the role), HAND, TRUMP, TABLE, SIZES, HISTORY
TRUMP_AT = 9                            # the trump card: it has a gold corner
TABLE_AT = 11                           # the first card on the table


def section_of(i):
    """The word tile that opens the section of place i."""
    return max([w for w in WORDS if w <= i] or [CLS_AT])


H2 = .6                         # the share of the head 2 thread radii (see _pattern)


def _pattern():
    """The fixed thread pattern: PATTERN[layer][head][i] = [(j, radius)], 3 threads for each bead and head. It has no random draw.
    It is a drawing of the mechanism ("each position can read each other position, and two heads read in two ways"), not a trained net.
    Layer 1: head 1 reads tile i (0.012), tile i - 1 (0.007) and the section word of i (0.005); head 2 reads the trump card (0.010),
    the first TABLE card (0.008) and CLS (0.004); the CLS bead reads the six word tiles (0.008), three with each head.
    Layer 2: head 1 reads beads i, i - 1 and i + 1 of layer 1; head 2 reads the CLS, trump and first TABLE beads.
    Head 2 threads are H2 times as thick as these radii: 72 of them meet at 3 tiles, and at full radius they read as one red mass."""
    l1 = [[], []]; l2 = [[], []]
    for i in range(N):
        if i == CLS_AT:
            l1[0].append([(w, .008) for w in WORDS[:3]]); l1[1].append([(w, .008 * H2) for w in WORDS[3:]])
        else:
            third = section_of(i)
            if third in (i, i - 1): third = min(i + 1, N - 1)       # a word tile reads its next tile in place of itself
            l1[0].append([(i, .012), (i - 1, .007), (third, .005)])
            l1[1].append([(TRUMP_AT, .010 * H2), (TABLE_AT, .008 * H2), (CLS_AT, .004 * H2)])
        a, b = (i - 1, i + 1) if 0 < i < N - 1 else ((1, 2) if i == 0 else (N - 2, N - 3))
        l2[0].append([(i, .010), (a, .006), (b, .006)])
        l2[1].append([(CLS_AT, .010 * H2), (TRUMP_AT, .008 * H2), (TABLE_AT, .004 * H2)])
    return (l1, l2)


PATTERN = _pattern()


class Group:
    """One part of the model that turns into paper as a whole: an empty at the centre of the part, so that it shrinks to its own middle."""
    def __init__(self, name, parent, centre):
        self.c = Vector(centre); self.e = empty(name, parent); self.e.location = self.c

    def at(self, p): return Vector(p) - self.c


FLOOR_Z = -.70                  # the floor in the model frame (the bench top is at 0)
FLAT = .009                     # a flat tile's root over the surface under it: the tile is 6 mm thick, so 3 mm stay free
LIFT = .05                      # a tile goes up this much before it glides over the other tiles on the table
LANE_Y = -.12                   # the lane on the floor in front of the bench, in the model frame


class Way:
    """The way of one tile from its spot on the game table to its slot on the rail, as a list of points and tilts in the model frame.
    spot: the felt under the tile's root. edge, out: a point inside the table rim and one outside it, at the glide height.
    The way: up LIFT, glide to the edge (over the tiles that still lie there), out past the rim, straight down to the floor,
    to the start of the lane, along the lane to the slot's x, stand up and go up the bench front, then lean onto the rail.
    All tiles share the part from the edge to the lane, so tiles that leave the edge GAP s apart at one speed never meet."""
    def __init__(self, i, spot, edge, out, lane_x0):
        spot, edge, out = Vector(spot), Vector(edge), Vector(out)
        p0 = spot + Vector((0, 0, FLAT)); h = p0.z + LIFT; fl = FLOOR_Z + FLAT; x = x_of(i)
        dst = Vector((x, RAIL_Y, RAIL_Z))
        self.pts = [p0, Vector((p0.x, p0.y, h)), Vector((edge.x, edge.y, h)), Vector((out.x, out.y, h)), Vector((out.x, out.y, fl)),
                    Vector((lane_x0, LANE_Y, fl)), Vector((x, LANE_Y, fl)), Vector((x, LANE_Y, RAIL_Z + .02)), dst]
        self.len = [(b - a).length for a, b in zip(self.pts, self.pts[1:])]
        self.cum = [0.0]
        for n in self.len: self.cum.append(self.cum[-1] + n)
        self.L = self.cum[-1]; self.edge_d = self.cum[2]

    def at(self, d):
        """(point, tilt about x) at the distance d. The tile lies flat to the lane's end, stands up in the first 0.12 of the climb, and leans to TILT at the rail."""
        k = 0
        while k < len(self.len) - 1 and d > self.cum[k + 1]: k += 1
        f = cl((d - self.cum[k]) / max(self.len[k], 1e-9)); p = self.pts[k].lerp(self.pts[k + 1], f)
        if k < 6: rx = 0.0
        elif k == 6: rx = math.pi / 2 * sm(cl((d - self.cum[6]) / .12))
        else: rx = lerp(math.pi / 2, TILT, sm(f))
        return p, rx


def seat_angles(n):
    """The angles of n seats about z; 0 is the south seat (toward the camera, -y)."""
    return [k * math.tau / n for k in range(n)]


class GameTable(Actor):
    """The round game table of two seats: a turned leg, a wooden top, green felt and a brass rim, with two seat marks.
    top_z is the felt top; a thing that lies on the felt sits FLAT over it (the tiles) or 3 mm over it."""
    def __init__(self, key="card_table", loc=(0, 0, 0), r=.60, z=.55, seats=2):
        from .mats import FELT
        super().__init__(key, loc, centre=(0, 0, z), port=(0, 0, z + .01), lsize=.12, plate_at=(0, -r - .15, z + .25))
        e = self.e; self.r, self.z = r, z; self.top_z = z + .008
        lathe("gt leg", [(.16, 0), (.18, .03), (.07, .08), (.05, .30), (.09, .45), (.10, z - .04), (1e-4, z - .04)], e, [WOOD], n=32)
        lathe("gt top", [(1e-4, z - .04), (r + .03, z - .04), (r + .03, z), (1e-4, z)], e, [WOOD], n=64)
        lathe("gt felt", [(1e-4, z + .003), (r, z + .003), (r, z + .008), (1e-4, z + .008)], e, [FELT], n=64)      # 3 mm over the top (G10)
        ring("gt rim", r + .02, .012, e, BRASS, (0, 0, z + .004))
        for k, a in enumerate(seat_angles(seats)):     # seat 1 at the front (south), the others clockwise seen from above
            ball(f"gt seat{k}", .025, e, GOLD if k == 0 else CREAM, (math.sin(a) * (r - .03), -math.cos(a) * (r - .03), self.top_z + .022))


def painted(name, image, alpha=1.0):
    """The paint of a plain doll from BP-A's textures (mats.bots_img), or None when the file is not there. alpha under 1 makes a ghost."""
    from .mats import bots_img
    i = bots_img(image)
    if i is None: return None
    m = mat(name, (1, 1, 1), 0, .45, .3); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    c = nt.nodes.new("ShaderNodeTexImage"); c.image = i; c.extension = "REPEAT"; nt.links.new(c.outputs[0], b.inputs["Base Color"])
    if alpha < 1:
        m.surface_render_method = "BLENDED"; b.inputs["Alpha"].default_value = alpha
    return m


class Model(Actor):
    """The transformer cabinet. tokens: N entries, each a card ("9H"), a word for a cream marker tile ("HAND"), or "CLS" for the gold tile.
    answer: the card whose fan slot lights. counter: the words of the brass plate on the right wall.
    shape: the words of a modelled shape plate on the top rail, or None when the scene shows the row's plate there.
    The tokens must follow the places of the row: CLS at CLS_AT and a word tile at each place of WORDS."""
    def __init__(self, tokens, answer, counter, shape, key="transformer", loc=(0, 0, 0), plate_at=(-1.62, -.05, 1.0)):
        super().__init__(key, loc, port=(0, RAIL_Y, .10), centre=(0, .30, .95), lsize=.12, plate_at=plate_at)
        if len(tokens) != N: raise ValueError(f"the model shows {N} tokens, not {len(tokens)}")
        if tokens[CLS_AT] != "CLS" or any(is_card(tokens[w]) for w in WORDS) or not is_card(tokens[TRUMP_AT]) or not is_card(tokens[TABLE_AT]):
            raise ValueError("the tokens do not follow the places of the row (CLS_AT, WORDS, TRUMP_AT, TABLE_AT)")
        e = self.e; self.tokens = list(tokens)
        self.wood, self.dark = mat("tf wood", LIGHT_WOOD, 0, .5, .3), mat("tf back", hexc("#1C1A22"), 0, .45, .6)
        self.glass = glass("tf glass", (.80, .90, 1), .25)
        self.heads = [flat("head1", HEAD[0], 1.2), flat("head2", HEAD[1], 1.6)]        # the red needs more strength to read as red next to the cream
        self.goldm = flat("answer thread", (1, .62, .14), 2.4)

        # the parts, top to bottom: the order of the paper wave
        self.groups = [Group("tf top", e, (0, .30, 1.80)), Group("tf layer 2", e, (0, .30, LAYER_Z[1])), Group("tf layer 1", e, (0, .30, LAYER_Z[0])),
                       Group("tf frame", e, (0, .30, .90)), Group("tf tokens", e, (0, RAIL_Y, .08))]
        top, l2, l1, fr, tk = self.groups
        self._frame(fr, top)
        self.beads, self.rings, self.ff_rest = [], [], []
        for li, g in enumerate((l1, l2)):
            z = LAYER_Z[li]
            box(f"shelf{li}", 2.50, .50, .012, g.e, self.glass, g.at((0, .30, z - .012)), .004)
            box(f"shelf{li} edge", 2.52, .014, .022, g.e, BRASS, g.at((0, .05, z - .018)), .004)
            bs, rs = [], []
            for i in range(N):
                p = Vector((x_of(i), BEAD_Y, z + BEAD_R))
                bs.append(ball(f"bead{li}.{i}", BEAD_R, g.e, GOLD if i == 0 else WOOD, g.at(p)))
                rs.append(ring(f"ring{li}.{i}", .05, .006, g.e, BRASS, g.at((p.x, RING_Y, p.z)), (math.pi / 2, 0, 0), n=24))
            self.beads.append(bs); self.rings.append(rs)
        self.ff_rest = [[Vector(b.location) for b in bs] for bs in self.beads]
        self._tokens(tk)
        self._threads(l1, l2)
        self._fan(top, answer)
        self._counter(fr, counter)
        if shape: self._shape(top, shape)
        self._roof_holes(top)

    # ------------------------------------------------------------ parts
    def _frame(self, g, top):
        """The base, four posts, the dark back, two glass side walls; the roof and its two warm lamps belong to the top part."""
        box("tf base", 2.54, .60, .03, g.e, self.wood, g.at((0, .30, .003)), .008)      # 3 mm over the bench top, inside the posts
        for sx in (-1, 1):
            for y in (.025, .575): box("tf post", .05, .05, 1.80, g.e, self.wood, g.at((sx * 1.275, y, 0)), .008)
            box("tf side", .012, .55, 1.74, g.e, self.glass, g.at((sx * 1.28, .30, .03)), .003)
        box("tf back", 2.50, .02, 1.74, g.e, self.dark, g.at((0, .59, .03)), .004)
        box("tf rail", 2.50, .04, .02, g.e, BRASS, g.at((0, RAIL_Y, .035)), .006)       # on the base (top .033), 2 mm over it
        box("tf roof", 2.64, .64, .05, top.e, self.wood, top.at((0, .30, 1.75)), .012)
        box("tf roof edge", 2.66, .02, .03, top.e, BRASS, top.at((0, -.032, 1.76)), .005)      # 2 mm in front of the roof front (y -0.02)
        self.lamps = []
        for x in (-.65, .65):
            l = D.lights.new("tf lamp", "POINT"); l.color = (1, .85, .66); l.energy = 6; l.shadow_soft_size = .12; l.use_shadow = False
            o = link(D.objects.new("tf lamp", l), top.e); o.location = top.at((x, .30, 1.70)); self.lamps.append(o)

    def _tokens(self, g):
        """The tiles. Each tile root has its middle at the bottom edge, so that it stands on the rail; a tile is built flat with its face up (+z)."""
        self.tiles, self.slot_of = [], []
        ink_word = mat("tf word", (.01, .01, .01), 0, .5)
        for i, tok in enumerate(self.tokens):
            r = empty(f"token{i}", g.e)
            if tok == "CLS":
                box("tile", TILE[0], TILE[1], .006, r, GOLD, (0, TILE[1] / 2, -.006), .002)
                text("CLS", .026, r, INK, (0, TILE[1] / 2, .0035), rot=(0, 0, 0), depth=.001)
            elif is_card(tok):
                obj("tile", cards.small(tok, *TILE, d=.004), r, loc=(0, TILE[1] / 2, -.002))
            else:
                box("tile", TILE[0], TILE[1], .006, r, CREAM, (0, TILE[1] / 2, -.006), .002)
                text(tok, min(.034, .078 / (.48 * len(tok))), r, ink_word, (0, TILE[1] / 2, .0035), rot=(0, 0, 0), depth=.001)
            if i == TRUMP_AT:           # the gold corner of the trump card, 2 mm over its face
                x0, y1 = -TILE[0] / 2 + .004, TILE[1] - .004
                obj("trump corner", prism("trump corner", [(x0, y1), (x0 + .032, y1), (x0, y1 - .032)], .002, .003), r, [GOLD])
            self.tiles.append(r); self.slot_of.append(self.slot(i))
            self.put_token(i)
        # the place numbers: a brass plate 0.056 x 0.026 on the front face of the base under each tile, 2 mm off that face; it lights as its tile lands.
        # The base front (y 0, z 0.003 to 0.033) is lower than the tiles' climb (their bottom edge stays over z 0.06), so a tile never meets a plate.
        self.num_es = []
        for i in range(N):
            m = mat(f"tf place {i + 1}", hexc("#B08D57"), 1, .3, emit=(1, .78, .40), es=0.0); self.num_es.append(m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"])
            p = empty(f"place {i + 1}", g.e); p.location = g.at((x_of(i), -.002, .031)); p.rotation_euler = (math.pi / 2, 0, 0)
            box("place plate", .056, .026, .003, p, m, (0, -.013, 0), .0008)
            text(str(i + 1), .021, p, INK, (0, -.0135, .0035), rot=(0, 0, 0), depth=.0005)

    def slot(self, i):
        """The place of tile i on the rail, in the model frame."""
        return Vector((x_of(i), RAIL_Y, RAIL_Z))

    def tile_top(self, i):
        """The top edge of tile i on the rail, in the model frame: where the layer 1 threads end."""
        return self.slot(i) + Vector((0, math.cos(TILT), math.sin(TILT))) * TILE[1] * .92

    def put_token(self, i, way=None, d=None):
        """Tile i on its way (a Way) at the distance d along it. Without a way, or past its end, the tile leans on its slot of the rail."""
        g = self.groups[4]; r = self.tiles[i]
        if way is None or d is None or d >= way.L:
            r.location = g.at(self.slot(i)); r.rotation_euler = (TILT, 0, 0); state.vis(r, True); return
        p, rx = way.at(max(d, 0.0))
        r.location = g.at(p); r.rotation_euler = (rx, 0, 0); state.vis(r, True)

    def _threads(self, l1, l2):
        """Layer 1 threads go from the layer 1 beads down to the tile tops; layer 2 threads go from the layer 2 beads down to the layer 1 beads.
        Head 1 leaves a bead on its left side and head 2 on its right side, so that two threads to one target do not merge."""
        self.threads = [[], []]
        for li, g in enumerate((l1, l2)):
            for h in range(2):
                dx = (-.014, .014)[h]
                for i in range(N):
                    for j, r in PATTERN[li][h][i]:
                        a = Vector((x_of(i) + dx, BEAD_Y, LAYER_Z[li] + BEAD_R)); a.z += BEAD_R * .2
                        b = self.tile_top(j) if li == 0 else Vector((x_of(j), BEAD_Y, LAYER_Z[0] + 2 * BEAD_R))
                        b.x += dx * .5
                        self.threads[li].append(Thread(f"thread{li}.{h}.{i}.{j}", g.e, g.at(a), g.at(b), r, self.heads[h]))

    def _fan(self, g, answer):
        """54 tiny slots on an arc over the roof: 52 cards by suit and rank, then "PICK UP" and "STOP". The atlas holds 6 to ace; 2 to 5 are cream tiles with the rank."""
        self.fan = []
        names = [r + s for s in "SHDC" for r in ("2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A")] + ["PICK UP", "STOP"]
        if answer not in names: raise ValueError(f"no fan slot for {answer!r}")
        red = mat("tf red rank", hexc("#B5160A"), 0, .4); black = mat("tf black rank", (.01, .01, .01), 0, .4)
        arc = [FAN_C + Vector((math.sin(a), .03, math.cos(a))) * FAN_R for a in np.linspace(-FAN_A - .03, FAN_A + .03, 40)]
        obj("fan rail", tube_mesh("fan rail", [g.at(p) for p in arc], .008), g.e, [BRASS])
        for k, nm in enumerate(names):
            a = -FAN_A + 2 * FAN_A * k / (SLOTS - 1); p = FAN_C + Vector((math.sin(a), 0, math.cos(a))) * FAN_R
            r = empty(f"slot{k}", g.e); r.location = g.at(p); r.rotation_euler = (math.pi / 2, a, 0)
            if is_card(nm):
                obj("slot card", cards.small(nm, *SLOT, d=.003), r)
            else:
                box("slot tile", SLOT[0], SLOT[1], .003, r, CREAM, (0, 0, -.0015), .001)
                word = nm if nm in ("PICK UP", "STOP") else nm[:-1]
                text(word, .006 if len(word) > 2 else .018, r, red if nm[-1] in "HD" else black, (0, 0, .003), rot=(0, 0, 0), depth=.0005)
            self.fan.append(r)
        k = names.index(answer); self.answer_k = k
        self.glowm = mat("fan glow", (0, 0, 0), emit=(1, .62, .14), es=0.0)
        self.glow = box("fan glow", SLOT[0] + .03, SLOT[1] + .03, .002, self.fan[k], self.glowm, (0, 0, -.006), 0); self.glow.visible_shadow = False
        self.fan_rest = Vector(self.fan[k].location)
        tip = FAN_C + Vector((math.sin(-FAN_A + 2 * FAN_A * k / (SLOTS - 1)), 0, math.cos(-FAN_A + 2 * FAN_A * k / (SLOTS - 1)))) * (FAN_R - SLOT[1] / 2 - .01)
        cls = Vector((x_of(0), BEAD_Y, LAYER_Z[1] + 2 * BEAD_R))
        # the answer thread starts at the CLS bead of layer 2, which belongs to the layer 2 part; it is in the top part so that it goes with the fan
        self.answer = Thread("answer thread", g.e, g.at(tip), g.at(cls), GOLD_R, self.goldm)
        self.answer_from, self.answer_to = cls, tip

    def _shape(self, g, words):
        """The shape plate: brass 0.90 x 0.16 that hangs on the front of the roof, 2 mm off it, centre; one line in Oswald 0.045 (smaller if long)."""
        p = empty("tf shape", g.e); p.location = g.at((0, -.027, 1.71)); p.rotation_euler = (math.pi / 2, 0, 0)
        box("shape plate", .90, .16, .008, p, BRASS, (0, -.08, 0), .004)
        text(words, min(.045, .84 / (.42 * max(1, len(words)))), p, INK, (0, -.016, .0085), rot=(0, 0, 0), depth=.001)
        self.shape = p

    def _roof_holes(self, g):
        # the answer thread goes through the roof: a brass ring 5 mm over the roof top and under the roof bottom marks the hole
        #
        d = self.answer_to - self.answer_from
        for z in (1.80 + .010, 1.75 - .010):       # the ring centres: 5 mm plus the tube radius off the roof
            q = self.answer_from + d * ((z - self.answer_from.z) / d.z)
            ring("roof hole", .040, .005, g.e, BRASS, g.at((q.x, q.y, z)), (0, 0, 0), n=24)        # inner radius 0.035: clear of the oblique thread

    def _counter(self, g, words):
        p = empty("tf counter", g.e); p.location = g.at((1.53, -.01, 1.05)); p.rotation_euler = (math.pi / 2, 0, 0)
        box("counter plate", .40, .12, .012, p, BRASS, (0, 0, -.012), .004)
        text(words, .036, p, INK, (0, 0, .004), rot=(0, 0, 0), depth=.002)
        box("counter arm", .22, .03, .03, self.groups[3].e, self.wood, self.groups[3].at((1.40, .02, 1.035)), .005)
        self.counter = p

    # ------------------------------------------------------------ motions
    def attend(self, layer, u, slack=0.0):
        """The threads of one layer (1 or 2) grow from the beads down in u (0 to 1; the scene gives 0.5 s). slack drops their top ends."""
        for th in self.threads[layer - 1]: th.set(sm(u), sm(slack))

    def ring_pass(self, layer, i, u):
        """Bead i of a layer goes 0.08 back through its ring and returns 10% larger; u runs 0 to 1 in 0.3 s."""
        b = self.beads[layer - 1][i]
        b.location = self.ff_rest[layer - 1][i] + Vector((0, .08 * bump(u), 0))
        s = 1 + .10 * sm(u); b.scale = (s, s, s)

    def ff_wave(self, layer, t, t0, gap=.08, dur=.3):
        """A wave of ring passes from left to right: bead i starts at t0 + i * gap."""
        for i in range(N): self.ring_pass(layer, i, seg(t, t0 + i * gap, t0 + i * gap + dur))

    def answer_glow(self, u, glow):
        """The gold thread rises from the CLS bead to the fan (u, 0 to 1), then the slot of the answer glows (glow, 0 to 1)."""
        self.answer.set(1.0, 1 - sm(u)) if u < 1 else self.answer.set(1.0, 0.0)
        state.vis(self.answer.e, u > 1e-3)
        self.glowm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 14 * cl(glow)
        state.vis(self.glow, glow > 1e-3)
        x = sm(cl(glow)); f = self.fan[self.answer_k]; f.location = self.fan_rest + Vector((0, -.04 * x, 0)); f.scale = (1 + .8 * x,) * 3

    def place_light(self, i, x):
        """The place number under tile i lights (x 0 to 1)."""
        self.num_es[i].default_value = 3.0 * cl(x)

    def lamps_on(self, x):
        for o in self.lamps: o.data.energy = 6 * x

    GONE_S = .5          # a part goes from half its size to nothing in one frame: its 2 mm gaps never fall under 1 mm

    def vanish(self, u, each=.3):
        """The paper wave: the parts shrink one after the other from the top to the bottom. u runs 0 to 1 over the whole wave.
        Returns the share 0 to 1 that each part has gone, top first, so that the paper twins of a part come up as it goes."""
        n = len(self.groups); out = []
        for k, g in enumerate(self.groups):
            a = k / n * (1 - each); x = sm(seg(u, a, a + each)); out.append(x)
            state.grow(g.e, 1 - x if 1 - x >= self.GONE_S else 0)      # under GONE_S the 2 mm gaps of a part would be under G10's 1 mm
        return out

    def paper_spots(self, n=40):
        """n points where the paper sheets start, as (part, point) in the model frame, top part first: the paper twins of the parts.
        Each part gets a share of n by its size; inside a part the points go from left to right at two heights."""
        span = [((-1.2, 1.2), (1.95, 2.25)), ((-1.2, 1.2), (1.27, 1.40)), ((-1.2, 1.2), (.72, .85)), ((-1.25, 1.25), (.30, 1.60)), ((-1.2, 1.2), (.03, .15))]
        share = [8, 9, 9, 8, 6]
        out = []
        for k, ((x0, x1), (z0, z1)) in enumerate(span):
            m = share[k]
            for i in range(m): out.append((k, Vector((lerp(x0, x1, (i + .5) / m), .05, (z0, z1)[i % 2]))))
        return out[:n]


class Bench(Actor):
    """The workbench: a top of light wood 3.2 x 0.9 x 0.06 on four legs. Its origin is the same as the model's: the centre of the top's front edge."""
    def __init__(self, key="bench", loc=(0, 0, 0), size=(3.2, .9, .70)):
        super().__init__(key, loc, centre=(0, size[1] / 2, -size[2] / 2))
        w, d, h = size; m = mat("bench wood", LIGHT_WOOD, 0, .5, .2); e = self.e
        box("bench top", w, d, .06, e, m, (0, d / 2, -.06), .012)
        box("bench apron", w - .2, .03, .098, e, m, (0, .08, -.16), .006)        # on the leg middle line: no face shares a plane with a leg
        for sx in (-1, 1):
            for y in (.08, d - .08): box("bench leg", .07, .07, h - .06, e, m, (sx * (w / 2 - .10), y, -h), .01)


class Reader(Actor):
    """The reader doll: the kit lathe at scale 0.5 (1.20 high), unpainted light wood, round brass glasses, a calm face.
    paint = (material) gives the face texture of BP-A; without it the face is a few flat painted shapes on the head.
    It has no card rack of its own: the scene puts the rack of citydolls (M10) in front of it."""
    S = .5

    def __init__(self, key="reader", loc=(0, 0, 0), yaw=0.0, paint=None, glasses=True, pawn=False):
        """pawn=True: the small plain pawn of the city dolls (citydolls.pawn_halves) at 1.20 high, with the cream face ball and the gold belt.
        Then .chest is a frame on the belly that takes the lathe units of the chest marks (y -.70 to -.744, z .76 to 1.30),
        and .on_head maps lathe head points onto the pawn head and face. .face is the face ball (b14looks may remove it)."""
        super().__init__(key, loc, rot=(0, 0, yaw), centre=(0, 0, .6), port=(0, -.45, .55), lsize=.12, plate_at=(0, -.5, 1.4))
        self.pawn, self.face = pawn, None
        if pawn: return self._pawn(paint)
        self.body = empty("reader body", self.e); self.body.scale = (self.S, self.S, self.S)
        m = paint or mat("reader wood", LIGHT_WOOD, 0, .6, .25)
        self.halves = []
        for nm, me in (("reader bot", dolls.BOT), ("reader top", dolls.TOP)):
            c = me.copy(); c.materials.clear(); c.materials.append(m); c.materials.append(m)
            self.halves.append(obj(nm, c, self.body))
        self.bot, self.top = self.halves
        self.chest = self.bot
        hz, hr = 1.83, .615                         # the head, in lathe units (the lathe is 2.4 high)
        def on_head(x, z, out=0.0):
            y = -math.sqrt(max(hr * hr - x * x - (z - hz) ** 2 * .3, .01)) - out
            return Vector((x, y, z))
        if paint is None:
            ink = mat("reader ink", hexc("#3A2618"), 0, .5); blush = mat("reader blush", hexc("#E8A08C"), 0, .6)
            for sx in (-1, 1):
                e = ball("reader eye", .045, self.top, ink, on_head(sx * .17, 1.86, -.01)); e.scale = (1.0, .35, .45)
                b = ball("reader blush", .07, self.top, blush, on_head(sx * .30, 1.70, -.01)); b.scale = (1.0, .25, .7)
                br = ball("reader brow", .06, self.top, ink, on_head(sx * .17, 1.99, -.005)); br.scale = (1.0, .25, .16)
            sm_ = [on_head(.10 * math.sin(a), 1.68 - .035 * math.cos(a), .004) for a in np.linspace(-1.2, 1.2, 9)]
            obj("reader smile", tube_mesh("reader smile", sm_, .012), self.top, [ink])
        self.on_head = on_head
        if glasses:
            for sx in (-1, 1):
                p = on_head(sx * .17, 1.86, .05); ring("reader glass", .12, .012, self.top, BRASS, p, (math.pi / 2, 0, 0), n=32)
            a, b = on_head(-.05, 1.88, .07), on_head(.05, 1.88, .07)
            obj("reader bridge", tube_mesh("reader bridge", [a, b + Vector((0, 0, 0))], .01), self.top, [BRASS])


    def _pawn(self, paint):
        from . import citydolls as cd
        from mathutils import Matrix
        self.S = .5 * 2.4 / 2.2                        # the pawn is 2.20 high in its own units; the doll is 1.20 high
        self.body = empty("reader body", self.e); self.body.scale = (self.S, self.S, self.S)
        m = paint or mat("reader wood", LIGHT_WOOD, 0, .6, .25)
        bm, tm = cd.pawn_halves(); self.halves = []
        for nm, me, dz in (("reader bot", bm, 0.0), ("reader top", tm, cd.SEAM)):
            c = me.copy(); c.materials.clear(); c.materials.append(m); c.materials.append(m)
            if dz: c.transform(Matrix.Translation((0, 0, dz)))      # the top keeps its origin at 0: a scene opens it from location 0
            self.halves.append(obj(nm, c, self.body))
        self.bot, self.top = self.halves
        self.face = ball("reader face", .19, self.top, mat("reader face", hexc("#F7DCC4"), 0, .55, .2), (0, -.22, cd.HEAD_Z + .032))
        cd.torus("reader belt", cd.radius(cd.BELT_Z) + .012, .045, self.top, GOLD, (0, 0, cd.BELT_Z), n=96, rz=.05)
        # the chest frame: lathe point (0, -.72, 1.03) goes to the belly front, .006 out of the surface, at scale .6
        zc, k = .62, .6
        self.chest = empty("reader chest", self.bot); self.chest.scale = (k, k, k)
        self.chest.location = (0, -(cd.radius(zc) + .006) + k * .72, zc - k * 1.03)
        hz, hr, K = cd.HEAD_Z, cd.HEAD_R, cd.HEAD_R / .615
        fc, fr = Vector((0, -.22, cd.HEAD_Z + .032)), .19

        def on_head(x, z, out=0.0):
            X, Z = x * K, hz + (z - 1.83) * K
            y = -math.sqrt(max(hr * hr - X * X - (Z - hz) ** 2 * .3, .0001))
            if self.face is not None:
                d2 = fr * fr - X * X - (Z - fc.z) ** 2
                if d2 > 0: y = min(y, fc.y - math.sqrt(d2))
            return Vector((X, y - out * K, Z))
        self.on_head = on_head

    def lean(self, x):
        """A tilt toward the card rack, 8 degrees at x = 1."""
        self.body.rotation_euler = (math.radians(8) * x, 0, 0)


class Teacher(Reader):
    """The teacher (espresso): a plain doll 1.20 high with a coffee cup painted on it, cream and brown, a ghost at alpha 0.45.
    It has no glasses. light(x) brings its own warm spot light up (0 to 1)."""
    def __init__(self, key="teacher", loc=(0, 0, 0), yaw=0.0, alpha=.45):
        m = painted("teacher paint", "plain_teacher.png", alpha) or mat("teacher paint", hexc("#F3E2BD"), 0, .45)
        if m.surface_render_method != "BLENDED":
            m.surface_render_method = "BLENDED"; m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = alpha
        Actor.__init__(self, key, loc, rot=(0, 0, yaw), centre=(0, 0, .6), port=(0, -.45, .55), lsize=.12, plate_at=(0, -.5, 1.4))
        self.body = empty("teacher body", self.e); self.body.scale = (self.S, self.S, self.S)
        self.halves = []
        for nm, me in (("teacher bot", dolls.BOT), ("teacher top", dolls.TOP)):
            c = me.copy(); c.materials.clear(); c.materials.append(m); c.materials.append(m)
            o = obj(nm, c, self.body); o.visible_shadow = False; self.halves.append(o)
        self.bot, self.top = self.halves
        self.alpha = m.node_tree.nodes["Principled BSDF"].inputs["Alpha"]; self.a0 = alpha
        l = D.lights.new("teacher light", "SPOT"); l.color = (1, .85, .66); l.energy = 0; l.spot_size = math.radians(40); l.shadow_soft_size = .3
        self.lamp = link(D.objects.new("teacher light", l), self.e); self.lamp.location = (0, -.9, 2.4); self.lamp.rotation_euler = (math.radians(-22), 0, 0)

    def light(self, x):
        """The teacher's light and its paint come up together: x 0 to 1."""
        self.lamp.data.energy = 120 * cl(x); self.alpha.default_value = self.a0 * cl(x)


class Gauge(Actor):
    """The win gauge: a horizontal brass bar from 0 to 100% with a line at 50% and a slider. set(p) moves the slider to p (0 to 1)."""
    def __init__(self, key="gauge", loc=(0, 0, 0), length=1.2):
        super().__init__(key, loc, centre=(0, 0, 0), lsize=.10, plate_at=(0, -.05, .14))
        self.L = length; e = self.e
        box("gauge bar", length, .05, .04, e, self.dark(), (0, 0, -.02), .008)
        box("gauge rim", length + .04, .06, .012, e, BRASS, (0, .005, -.032), .004)
        for p in (0, .5, 1):
            box("gauge mark", .008 if p != .5 else .014, .02, .07 if p == .5 else .05, e, GOLD if p == .5 else CREAM, (lerp(-length / 2, length / 2, p), -.03, -.025), .002)
        self.fill_m = mat("gauge fill", hexc("#C8102E"), 0, .35, 1, emit=(1, .1, .06), es=.6)
        self.fill = box("gauge fill", 1.0, .052, .02, e, self.fill_m, (-length / 2, -.002, -.008), 0)
        self.slider = box("gauge slider", .035, .08, .10, e, BRASS, (-length / 2, 0, -.04), .008)
        self.set(0)

    @staticmethod
    def dark(cache={}):
        if "m" not in cache: cache["m"] = mat("gauge dark", hexc("#1C1A22"), 0, .4, .8)
        return cache["m"]

    def set(self, p):
        p = cl(p); x = lerp(-self.L / 2, self.L / 2, p)
        self.slider.location = (x, 0, -.04)
        # the red fill runs from 0 to the slider; a mesh of width 1 with its left edge at the origin of its box
        # it starts 3 mm inside the left end of the bar, so that its end face does not share the plane of the bar's end (G10)
        w = max(p * self.L - .003, 1e-4); self.fill.location = (-self.L / 2 + .003 + w / 2, -.002, -.008); self.fill.scale = (w, 1, 1)
        state.vis(self.fill, p > 1e-3)
