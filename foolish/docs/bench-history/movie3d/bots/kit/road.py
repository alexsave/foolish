"""The road to Moscow (STORYBOARD_BOTS M9): a ribbon of cream tiles through the plinth fronts, the red brick plaza at the Moscow end,
and a km post at each plinth. The plinths themselves are citydolls.py (CityDoll.base); this file reads their size from there.

    r = road.make(points, yaws=None, s=1.40 / 2.20)     points: the plinth centres (x, y), Miami first, Moscow last
    p = road.post(i)                                    the km post of plinth i: an Actor; its board shows facts BF02 ("1,234 km")
    p.aim(u, key)                                       the board turns from its rest to the camera of this frame (key or point), u 0 to 1

All sizes are the sheet values in metres. The post scales with the doll (s); the tiles and the plaza do not.
Nothing here casts a shadow except the tiles, the plaza and the post pole."""
import math

import bpy
import numpy as np
from mathutils import Vector

from . import cam, state
from .actor import Actor, in_rig
from .ease import lerp, sm
from .mats import CREAM, INK, RED, hexc, mat
from .mesh import box, empty, lathe, text, width

D = bpy.data
TILE_L, TILE_W, TILE_H, TILE_GAP = .50, .30, .02, .04      # a tile along the road, across it, its height, and the gap to the next
PLAZA_R, PLAZA_H = 1.60, .012                               # the brick plaza around the Moscow plinth: lower than a tile, so the road runs onto it
POST_AT = (.80, -.70)                                       # the km post on the plinth, sheet units (a doll of 2.20)
POST, BAND = (.035, .70), .08                               # the post: side and height; the red band at its top
BOARD = (.42, .02, .16)                                     # the board: width, depth, height
BOARD_Z = .45                                               # the middle of the board on the pole, under the red band
DIGITS = .09                                                # the height of the digits on the board
EDGE = .06                                                  # the road passes this far in front of a plinth rim (tile edge to rim)

_ROAD = []                                                  # the road of this build: road.post(i) reads it


def plinth():
    """(height, radius) of a plinth at sheet size, from citydolls.py when it is there."""
    try:
        from . import citydolls
        return citydolls.PH, citydolls.PR
    except Exception:                   # citydolls.py is missing or broken while BP-A2 writes it: the sheet values of citydolls
        return .12, 1.25


def spline(P, n=24):
    """A centripetal Catmull-Rom curve through the points P (k, 2): (m, 2) points, n a span."""
    P = np.asarray(P, float); Q = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]]); out = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        t0 = 0.0; t1 = t0 + np.linalg.norm(p1 - p0) ** .5; t2 = t1 + np.linalg.norm(p2 - p1) ** .5; t3 = t2 + np.linalg.norm(p3 - p2) ** .5
        for t in np.linspace(t1, t2, n, endpoint=False):
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1; a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2; b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    out.append(P[-1]); return np.array(out)


def brick(name):
    """Red brick #A32A22 with darker mortar lines, from Blender's brick texture in world units."""
    m = mat(name, hexc("#A32A22"), 0, .7, 0); nt = m.node_tree; nd, ln = nt.nodes, nt.links
    tc = nd.new("ShaderNodeTexCoord"); b = nd.new("ShaderNodeTexBrick"); b.offset = .5; b.squash = 1
    b.inputs["Color1"].default_value = (*hexc("#A32A22"), 1); b.inputs["Color2"].default_value = (*hexc("#8E241D"), 1)
    b.inputs["Mortar"].default_value = (*hexc("#5A1A16"), 1); b.inputs["Scale"].default_value = 3.2; b.inputs["Mortar Size"].default_value = .012
    b.inputs["Brick Width"].default_value = .5; b.inputs["Row Height"].default_value = .25
    ln.new(tc.outputs["Object"], b.inputs["Vector"]); ln.new(b.outputs["Color"], nd["Principled BSDF"].inputs["Base Color"])
    return m


class Road(Actor):
    """The tiles, the plaza and the posts. .e is the root; .tiles, .plaza, .posts; .top(i) is the floor height under plinth i."""
    def __init__(self, points, yaws=None, s=1.40 / 2.20, key="road"):
        super().__init__(key)
        self.points = [Vector((x, y, 0)) for x, y in points]; self.yaws = list(yaws) if yaws is not None else [0.0] * len(points); self.s = s
        ph, pr = plinth(); self.ph, self.pr = ph * s, pr * s
        mo = self.points[-1]
        self.plaza = lathe(key + " plaza", [(PLAZA_R, 0), (PLAZA_R, PLAZA_H - .004), (PLAZA_R - .004, PLAZA_H), (1e-4, PLAZA_H)], self.e, [brick(key + " brick")], (mo.x, mo.y, 0), n=96, smooth=False)
        # the path: in front of each plinth but the last, then over the plaza to the rim of the Moscow plinth
        off = self.pr + EDGE + TILE_W / 2
        P = [(p.x, p.y - off) for p in self.points[:-1]]
        d = Vector(P[-1]) - mo.xy; P.append(tuple(mo.xy + d.normalized() * (self.pr + EDGE + TILE_L / 2)))
        C = spline(P); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
        tm = mat(key + " tile", hexc("#F3E2BD"), 0, .5, .2); self.tiles = []
        s0 = TILE_L / 2
        while s0 < L[-1]:
            j = min(len(C) - 2, int(np.searchsorted(L, s0) - 1)); j = max(j, 0); u = (s0 - L[j]) / max(1e-9, L[j + 1] - L[j])
            c = C[j] + (C[j + 1] - C[j]) * u; t = C[j + 1] - C[j]; a = math.atan2(t[1], t[0])
            k = np.array([math.cos(a), math.sin(a)]); n_ = np.array([-k[1], k[0]])
            corners = [c + k * x + n_ * y for x in (-TILE_L / 2, TILE_L / 2) for y in (-TILE_W / 2, TILE_W / 2)]
            if all((Vector((q[0], q[1])) - mo.xy).length > self.pr + EDGE for q in corners):        # a tile stays off the Moscow plinth
                o = box(f"{key} tile {len(self.tiles)}", TILE_L, TILE_W, TILE_H, self.e, tm, (c[0], c[1], 0), .006); o.rotation_euler = (0, 0, a); self.tiles.append(o)
            s0 += TILE_L + TILE_GAP
        self.posts = [None] * len(self.points)
        _ROAD[:] = [self]

    def top(self, i):
        """The floor height under plinth i: the plaza top for Moscow, else 0."""
        return PLAZA_H if i == len(self.points) - 1 else 0.0

    def plinth_top(self, i):
        """The height of the top of plinth i over the floor of the rig."""
        return self.top(i) + self.ph


class Post(Actor):
    """A km post: a white pole with a red band and a cream board with black digits. Its origin is the foot of the pole.
    .aim(u) turns the board from its rest (the plinth's yaw) to the camera about Z only."""
    def __init__(self, key, loc, yaw, s, words):
        super().__init__(key, loc, centre=(0, 0, BOARD_Z * s), rot=(0, 0, yaw))
        self.s, self.yaw = s, yaw; e = self.e; e.scale = (s, s, s)
        white = mat(key + " white", hexc("#FFF7EC"), 0, .45, .3)
        box(key + " pole", POST[0], POST[0], POST[1] - BAND, e, white, (0, 0, 0), .004)
        box(key + " band", POST[0], POST[0], BAND, e, RED, (0, 0, POST[1] - BAND), .004)
        self.board = empty(key + " board", e); self.board.location = (0, -POST[0] / 2 - BOARD[1] / 2 - .002, BOARD_Z)
        b = box(key + " plank", BOARD[0], BOARD[1], BOARD[2], self.board, CREAM, (0, 0, -BOARD[2] / 2), .006)
        size = DIGITS / .72                                       # Oswald: a digit is 0.72 of the font size
        self.text = text(words, size, self.board, INK, (0, -BOARD[1] / 2 - .004, 0), depth=.002)
        w = width(self.text)
        if w > BOARD[0] - .04: k = (BOARD[0] - .04) / w; self.text.scale = (k, k, k)       # a long number fits the board
        state.LABELS.append((self.text, words, self.e))
        for o in (b, self.text): o.visible_shadow = False

    def put(self, loc=None, rot=None, s=None, show=True):
        """As Actor.put, at the doll scale by default."""
        return super().put(loc, rot, self.s if s is None else s, show)

    def aim(self, u, at):
        """u 0: the rest yaw; u 1: the board faces `at` (sm inside). at is the camera of THIS frame: a point (x, y, z) in rig units, or a
        camera key (az, el, dist, target, mm) as kit.look takes it. Pass it from the scene's own camera function, never from cam.CAM, which
        kit places only after pose(): a frame stays a pure function of t."""
        if u <= 0: self.e.rotation_euler = (0, 0, self.yaw); return
        p = in_rig(self.e).translation; c = eye(at)
        to = math.atan2(c.x - p.x, -(c.y - p.y)); d = (to - self.yaw + math.pi) % math.tau - math.pi
        self.e.rotation_euler = (0, 0, self.yaw + d * sm(min(1.0, u)))


def eye(at):
    """The camera place in rig units: at is a point, or a camera key (az, el, dist, target, mm) with a point as target (a rig at rest)."""
    if len(at) >= 4: return Vector(at[3]) + cam.ball(at[0], at[1], at[2])
    return Vector(at)


def make(points, yaws=None, s=1.40 / 2.20, key="road"):
    """The road through the plinths at points (x, y), Miami first and Moscow last; yaws: the turn of each plinth (radians); s: the doll scale."""
    return Road(points, yaws, s, key)


def post(i, words=None):
    """The km post of plinth i of the last road made. words: the board text; by default the fact BF02 of doll i ("1,234 km")."""
    r = _ROAD[0]
    if r.posts[i] is not None: return r.posts[i]
    if words is None:
        import facts
        words = facts.F[f"BF02.{facts.KEYS[i]}"].text
    c, a = r.points[i], r.yaws[i]; x, y = POST_AT[0] * r.s, POST_AT[1] * r.s
    loc = (c.x + x * math.cos(a) - y * math.sin(a), c.y + x * math.sin(a) + y * math.cos(a), r.plinth_top(i))
    p = r.posts[i] = Post(f"post {i}", loc, a, r.s, words)
    return p
