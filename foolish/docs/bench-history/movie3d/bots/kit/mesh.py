"""Meshes, lettering and plates, lifted from the short cut. Make all of these in build()."""
import math
import os

import bpy
import numpy as np

from . import boot, state
from .mats import CREAM, GOLD, INK, LABEL

D = bpy.data


def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    o.rotation_mode = "XYZ"
    if parent: o.parent = parent
    return o

def empty(name, parent=None):
    return link(D.objects.new(name, None), parent)

def obj(name, me, parent=None, mats=(), loc=(0, 0, 0)):
    o = link(D.objects.new(name, me), parent)
    if not len(me.materials):
        for m in mats: me.materials.append(m)
    o.location = loc
    return o

def lathe_mesh(name, prof, n=64, mi=None, vmap=None, uoff=0.0, smooth=True):
    """prof = [(r, z)]; mi = material per ring span; vmap(z) = v coordinate."""
    V, F, UV, MI = [], [], [], []
    L = len(prof)
    for r, z in prof:
        for i in range(n):
            a = i / n * math.tau
            V.append((r * math.sin(a), -r * math.cos(a), z))   # a = 0 faces the viewer (-y)
    z0, z1 = min(p[1] for p in prof), max(p[1] for p in prof)
    vm = vmap or (lambda z: (z - z0) / max(1e-6, z1 - z0))
    for j in range(L - 1):
        for i in range(n):
            k = (i + 1) % n
            F.append((j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i))
            u0, u1 = i / n + uoff, (i + 1) / n + uoff
            UV += [(u0, vm(prof[j][1])), (u1, vm(prof[j][1])), (u1, vm(prof[j + 1][1])), (u0, vm(prof[j + 1][1]))]
            MI.append(mi[j] if mi else 0)
    me = D.meshes.new(name); me.from_pydata(V, [], F)
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", np.array(UV, dtype=np.float32).ravel())
    me.polygons.foreach_set("material_index", MI)
    me.polygons.foreach_set("use_smooth", [smooth] * len(F))
    me.update()
    return me

def lathe(name, prof, parent, mats, loc=(0, 0, 0), n=48, mi=None, smooth=True):
    o = obj(name, lathe_mesh(name, prof, n, mi, smooth=smooth), parent, mats, loc)
    if smooth:
        o.modifiers.new("es", "EDGE_SPLIT").split_angle = math.radians(38)
    return o

def box(name, sx, sy, sz, parent, m, loc=(0, 0, 0), bev=.02):
    x, y = sx / 2, sy / 2
    me = D.meshes.new(name)
    me.from_pydata([(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, sz), (x, -y, sz), (x, y, sz), (-x, y, sz)], [],
                   [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    o = obj(name, me, parent, [m], loc)
    if bev:
        b = o.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = 3
    return o

def ring(name, r, w, parent, m, loc=(0, 0, 0), rot=(0, 0, 0), n=64):
    prof = [(r + w * math.cos(a / 12 * math.tau), w * math.sin(a / 12 * math.tau)) for a in range(13)]
    o = obj(name, lathe_mesh(name, prof, n), parent, [m], loc); o.rotation_euler = rot
    return o

def ball(name, r, parent, m, loc=(0, 0, 0)):
    return obj(name, lathe_mesh(name, [(max(1e-4, r * math.sin(a / 16 * math.pi)), -r * math.cos(a / 16 * math.pi)) for a in range(17)], 32), parent, [m], loc)

FONTB = D.fonts.load(os.path.join(boot.TEX, "Oswald.ttf"))
FONTS = D.fonts.load("/System/Library/Fonts/Supplemental/Georgia Bold.ttf")
def text(s, size, parent, m, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), font=None, depth=.02, align="CENTER"):
    c = D.curves.new("t_" + s, "FONT"); c.body = s; c.size = size; c.font = font or FONTB
    c.extrude = depth; c.bevel_depth = depth * .3; c.offset = -depth * .3; c.align_x = align; c.align_y = "CENTER"; c.resolution_u = 4
    o = link(D.objects.new("t_" + s, c), parent); c.materials.append(m); o.location = loc; o.rotation_euler = rot
    return o

def letter(kind, s, size, parent, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), align="CENTER"):
    """Stage lettering of a kind of zones.PLATE_KINDS ("km post", "stencil", ...): the text object, listed in state.LABELS under its root, so G4 sees it."""
    from . import mats, zones
    k = zones.PLATE_KINDS[kind]; t = text(s, size, parent, getattr(mats, k["ink"]), loc, rot, depth=k["depth"], align=align)
    state.LABELS.append((t, s, parent)); state.KINDS[t.name] = kind
    return t


def plate(e, label, size=.2, loc=(0, -.62, 0), tilt=0.0, name=None):
    """The black plate with a gold edge in front of a thing. "Kong: the gateway" gets a second, smaller line. Returns its root."""
    p = empty((name or e.name) + "_plate", e); p.location = loc; p.rotation_euler = (-tilt, 0, 0)
    k = size / .2; head, _, sub = label.partition(": ") if len(label) > 14 else (label, "", "")
    h = size * (1.5 if not sub else 2.15); d = .012 * min(k, 1)
    t = text(head, size, p, LABEL, (0, -.09 * k, size * .76 + (h - size * 1.5)), depth=d); state.LABELS.append((t, label, p))
    w = max(.115 * len(head) * k + .25 * k, .6 * k) if not tilt else max(width(t) + size * 1.0, size * 3)
    if sub:
        u = text(sub, size * .62, p, CREAM, (0, -.09 * k, size * .50), depth=d * .7); w = max(w, width(u) + size); state.LABELS.append((u, label, p))
    box(p.name + "_i", w, .16 * k, h, p, INK, (0, 0, 0), .025 * k)
    box(p.name + "_g", w + .05 * k, .13 * k, h + .05 * k, p, GOLD, (0, .02 * k, -.025 * k), .02 * k)    # the gold edge reaches .025 k below the black: the two bottoms share no plane
    return p


def width(t):
    """The width of a text object in its own units. (t.dimensions also holds the scale of the parents.)"""
    bpy.context.view_layer.update()
    return max(c[0] for c in t.bound_box) - min(c[0] for c in t.bound_box)
