"""The gates of STORYBOARD section 10 that need the stage. check.sh runs them through the driver:
    film.py -- TEXDIR OUTDIR SCENE 0 0 --gates G2,G3,G4,G5,G8
Screen boxes are (x0, y0, x1, y1) in lettering units: 16 x 9, centre origin.

A scene may hold WAIVE = [("G4", "phoneB", 12.0, 14.0, "the reason")]. A waived fault is printed and does not fail."""
import math
import re
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils import kdtree
from mathutils.bvhtree import BVHTree

from . import boot, cam, mesh, paths, props, state, zones
from .rng import nrng

FRAME = (-8, -4.5, 8, 4.5)
SEEN, INSIDE = .60, .80                 # G3: this part of the object is not covered, this part of its box is in the action area
STEP = 6                                # G4 looks at each 6th frame: 0.1 s
JUMP, REST = .004, .0004                # G2: the largest change of speed in one frame, and the largest speed at a border
TOUCH = .02                             # G4: an overlap below this part of the smaller box is a touch, not a crossing


# ---------------------------------------------------------------- boxes
def area(b): return max(0, b[2] - b[0]) * max(0, b[3] - b[1])
def cut(a, b): return (max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3]))
def crosses(a, b): return area(cut(a, b)) > TOUCH * max(1e-9, min(area(a), area(b)))


DIRS = nrng("gate directions").normal(size=(400, 3)).astype(np.float32)


_trees = {}
def tree(o):
    """The object with everything under it. `children` looks through every object of the file, and build() fixes the parents, so one walk is enough."""
    if o.name not in _trees:
        out, todo = [], [o]
        while todo: x = todo.pop(); out.append(x); todo += x.children
        _trees[o.name] = out
    return _trees[o.name]


def solid(o): return [x for x in tree(o) if x.type in ("MESH", "FONT", "CURVE") and not x.hide_render and x.name not in state.GHOSTLY]


_pts = {}
def points(o):
    """Points of an object in its own frame that give its box: all of a small mesh, the outermost ones of a large mesh.
    (A stride through a stack of cards would meet the same corner of each card.)"""
    if o.type != "MESH": return np.array(o.bound_box)
    k = o.data.name
    if k not in _pts:
        a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a); a = a.reshape(-1, 3)
        _pts[k] = a[np.unique((a @ DIRS.T).argmax(0))] if len(a) > 400 else a
    return _pts[k]


def project(p):
    """World points (n, 3) as (n, 3): x, y and depth in lettering units."""
    c = cam.CAM; R = np.array(c.rotation_quaternion.to_matrix()); q = (np.asarray(p) - np.array(c.location)) @ R; d = -q[:, 2]
    k = cam.CAMD.lens / cam.CAMD.sensor_width * 16 / np.maximum(d, 1e-5)
    return np.stack([q[:, 0] * k, q[:, 1] * k, d], 1)


def screen_box(o):
    """The box of everything in sight under o, or None."""
    P = []
    for x in solid(o):
        m = np.array(x.matrix_world); P.append(points(x) @ m[:3, :3].T + m[:3, 3])
    if not P: return None
    q = project(np.concatenate(P)); q = q[q[:, 2] > .01]
    return (*q[:, :2].min(0), *q[:, :2].max(0)) if len(q) else None


_wide = {}
def text_box(s, x, y, size, align):
    """The box of a line of lettering, measured with the font itself."""
    if s not in _wide:
        o = mesh.text(s, 1.0, None, mesh.LABEL, rot=(0, 0, 0), depth=0); _wide[s] = mesh.width(o); c = o.data; bpy.data.objects.remove(o); bpy.data.curves.remove(c)
    w = _wide[s] * size; x0 = x - w * (align + 1) / 2
    return x0, y - size * .42, x0 + w, y + size * .42


def measure(row):
    """Measures every line before the first pose; a pose may not see a new object."""
    tag = next((x.text for x in row.texts if x.zone == "TAG"), "")
    return [(x, [(f"{x.zone} \"{l[0]}\"", text_box(*l)) for l in zones.lines(x, tag)]) for x in row.texts]


def measure_rail(row, facts):
    """The boxes of the rail: the widest words of the count, and each wire at its full length."""
    k = getattr(row, "k", None); n = 0 if k is None else sum(len(x) for x in facts.TRIPS[k]); c, r = zones.COUNT, zones.RAIL["r"]
    words = max((text_box(zones.count(i), c["x"], c["y"], c["size"], c["align"]) for i in range(n + 1)), key=area)
    return [("COUNT", words)] + [(f"BEADS {j + 1}", (x0, y - r, x1, y + r)) for j, (x0, x1, y) in enumerate(zones.wires(n))]


def texts_at(f, t):
    """The lettering on screen at time t: [(what, box, owner)]."""
    r = getattr(f.row, "rail", None)
    if not hasattr(f, "boxes"): f.boxes = measure(f.row); f.beads = measure_rail(f.row, f.kit.facts) if r else []
    out = [(a, b, x) for x, L in f.boxes if x.t0 <= t < x.t1 for a, b in L]
    c = getattr(f.row, "card", None)
    if c and c.t0 <= t < c.t1: out.append((f"CARD {c.name}", zones.CARD_BOX, c))
    if r and r[0] <= t < r[1]: out += [(a, b, r) for a, b in f.beads]
    return out


class Report:
    """Collects faults; the same fault at following times is one line."""
    def __init__(self, gate, film): self.gate, self.film, self.faults, self.waived, self.notes = gate, film, {}, {}, []

    def fault(self, t, key, detail=""):
        for g, what, a, b, why in getattr(self.film.mod, "WAIVE", ()):
            if g == self.gate and what in key and a <= t <= b: self.waived.setdefault((what, why), []).append(t); return
        self.faults.setdefault(key, []).append((t, detail))

    def close(self, ok):
        print(f"{self.gate} {'PASS' if not self.faults else 'FAIL'} {self.film.id}: {ok if not self.faults else str(len(self.faults)) + ' faults'}")
        for k, v in list(self.faults.items())[:20]:
            a, b = v[0][0], v[-1][0]; worst = v[len(v) // 2][1]
            print(f"    {a:.2f}" + (f" to {b:.2f}" if b > a else "") + f" s: {k} {worst}")
        for (w, why), ts in self.waived.items(): print(f"    waived {ts[0]:.2f} to {ts[-1]:.2f} s: {w}: {why}")
        for n in self.notes: print("    note:", n)
        return not self.faults


def see_all(f, n):
    """Poses frame n and makes the viewport show what the render shows, so that rays hit the right things."""
    f.pose(n)
    for o in bpy.data.objects:
        if o.hide_viewport != o.hide_render: o.hide_viewport = o.hide_render
    bpy.context.view_layer.update()


# ---------------------------------------------------------------- the gates
def clear(o):
    """Glass does not block sight."""
    ms = [s.material for s in o.material_slots if s.material]
    return bool(ms) and all(m.surface_render_method == "BLENDED" and m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value < .5 for m in ms)


def sight(root, box, n=26):
    """Rays from the camera through a grid over the box: (the part of the object that nothing covers, what covers it)."""
    dg = bpy.context.evaluated_depsgraph_get(); V, F = [], []
    for x in solid(root):
        e = x.evaluated_get(dg); me = e.to_mesh()
        if me is None: continue
        b = len(V); V += [x.matrix_world @ v.co for v in me.vertices]; F += [[b + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
    if not F: return 0.0, {}
    bvh = BVHTree.FromPolygons(V, F); mine = {x.name for x in tree(root)}; c = cam.CAM.location.copy(); b = cut(box, FRAME); own = ok = 0; over = {}
    for i in range(n):
        for j in range(n):
            w = cam.unscreen(b[0] + (i + .5) / n * (b[2] - b[0]), b[1] + (j + .5) / n * (b[3] - b[1]), 1.0); d = (w - c).normalized()
            hit = bvh.ray_cast(c, d)
            if hit[0] is None: continue
            own += 1; p, far = c, hit[3]; block = None
            for _ in range(12):
                got, loc, _n, _i, o, _m = boot.scene.ray_cast(dg, p, d)
                if not got or (loc - c).length > far * .999 or o.name in mine: break
                if o.name in state.GHOSTLY or clear(o): p = loc + d * 1e-4; continue
                block = o; break
            if block is None: ok += 1; continue
            while block.parent and block.parent.name != "rig": block = block.parent
            over[block.name] = over.get(block.name, 0) + 1
    return (ok / own if own else 0.0), over


def g3(f):
    """Each MUST_SEE object is in sight and in the action area; staging rules 1 and 2."""
    r = Report("G3", f); row, kit = f.row, f.kit; town = bool(row.k and 1 <= row.k <= 9)
    for s in row.see:
        t = s.t; T = [x for _, x, _ in texts_at(f, t)]; see_all(f, min(f.frames - 1, round(t * boot.FPS)))
        try: o = kit.obj(s.obj)
        except KeyError as e: r.fault(t, e.args[0]); continue
        o = getattr(o, "e", o); b = screen_box(o)
        if b is None: r.fault(t, f"{s.obj} is not on the stage"); continue
        if area(cut(b, FRAME)) <= 0: r.fault(t, f"{s.obj} is outside the frame"); continue
        if min(b[2] - b[0], b[3] - b[1]) < .12: r.fault(t, f"{s.obj} is too small or edge-on", f"({b[2] - b[0]:.2f} x {b[3] - b[1]:.2f} units)"); continue
        part, over = sight(o, b)
        if part < SEEN: r.fault(t, f"{s.obj} is hidden behind {max(over, key=over.get) if over else 'nothing'}", f"(only {part:.0%} in sight)")
        n, inside = 30, 0
        for i in range(n):
            for j in range(n):
                x, y = b[0] + (i + .5) / n * (b[2] - b[0]), b[1] + (j + .5) / n * (b[3] - b[1])
                inside += FRAME[0] <= x <= FRAME[2] and FRAME[1] <= y <= FRAME[3] and not any(q[0] <= x <= q[2] and q[1] <= y <= q[3] for q in T)
        if inside < INSIDE * n * n: r.fault(t, f"{s.obj} is not in the action area", f"(only {inside / n / n:.0%} inside)")
        for a in state.ACTORS.values() if town else ():
            if a.plates and a.e.parent and a.e.parent.name == "rig" and not a.e.hide_render and abs(a.e.location.x) < 1.3 and .3 < a.e.location.y < 3.5:
                r.fault(t, f"{a.key} stands behind the doll (staging rule 1)", f"(x {a.e.location.x:.1f}, y {a.e.location.y:.1f})")
    for h in row.hops if town else ():
        t = (h.t0 + h.t1) / 2; f.pose(round(t * boot.FPS)); d = cam.CAM.rotation_quaternion @ Vector((0, 0, -1)); el = -math.degrees(math.asin(d.z))
        if el < 23.9: r.fault(t, "the camera is too low while a card flies (staging rule 2)", f"(elevation {el:.0f}, not 24)")
    return r.close(f"{len(row.see)} sights")


def g4(f):
    """Lettering is inside the margin, text does not cross text, no flying card, phone, label or doll face crosses it, and every
    HUD line and stage plate keeps the size rule of zones.GLYPH."""
    import hudplan
    r = Report("G4", f); n_t = 0; texts_at(f, 0); f.small_plates = {}; last = {}
    for what, c, need in hudplan.small(f.row): r.fault(0.0, f"{what} is small", f"(capital {c * PX:.0f} px at 1080, {need * PX:.0f} needed)")
    for n in range(0, f.frames, STEP):
        t = n / boot.FPS; f.pose(n); bpy.context.view_layer.update(); T = texts_at(f, t); n_t += 1
        for i, (a, p, x) in enumerate(T):
            if p[0] < -zones.MARGIN[0] or p[2] > zones.MARGIN[0] or p[1] < -zones.MARGIN[1] or p[3] > zones.MARGIN[1]: r.fault(t, f"{a} leaves the margin", f"(x {p[0]:.2f} to {p[2]:.2f}, y {p[1]:.2f} to {p[3]:.2f})")
            for b, q, y in T[i + 1:]:
                if y is not x and crosses(p, q): r.fault(t, f"{a} crosses {b}")
        for o in dict.fromkeys(state.FLYERS + state.GUARDS):
            if o.hide_render: continue
            b = screen_box(o)
            if b is None or area(cut(b, FRAME)) <= 0: continue
            for a, p, _ in T:
                if crosses(p, b): r.fault(t, f"{a} crosses {state.canon(o.name)}", f"({area(cut(p, b)) / area(p):.0%} of the text)")
        for c in state.CLOUDS:
            if c.e.hide_render or not T: continue
            q = project(c.pos[c.sc > .15]); q = q[q[:, 2] > .01]
            for a, p, _ in T:
                k = int(((q[:, 0] > p[0]) & (q[:, 0] < p[2]) & (q[:, 1] > p[1]) & (q[:, 1] < p[3])).sum())
                if k: r.fault(t, f"{a} crosses the swarm {c.e.name}", f"({k} cards)")
        L = []; seen = []
        for o, s, root in state.LABELS:
            if o.hide_render: continue
            m = np.array(o.matrix_world); q = project(np.array(o.bound_box) @ m[:3, :3].T + m[:3, 3])
            if q[:, 2].min() < .01: continue
            b = (*q[:, :2].min(0), *q[:, :2].max(0))
            if area(cut(b, FRAME)) > .5 * area(b): L.append((s, b, root)); seen.append((o, s, root))
        size_rule(f, r, t, seen, last)
        faces = [(d.k, q) for d in f.kit._dolls.values() for q in [None if d.e.hide_render else face_box(d)] if q]
        for a, p, _ in T:
            for k, q in faces:
                if crosses(p, q): r.fault(t, f"{a} crosses the face of doll {k}")
        for i, (a, p, ra) in enumerate(L):
            for b, q, rb in L[i + 1:]:
                if ra is not None and rb is not None: continue        # two plates on two objects may pass in depth
                if crosses(p, q): r.fault(t, f"label \"{a}\" crosses label \"{b}\"")
            if ra is None:
                for b, q, _ in T:
                    if crosses(p, q): r.fault(t, f"{b} crosses label \"{a}\"")
                for k, q in faces:
                    if crosses(p, q): r.fault(t, f"label \"{a}\" crosses the face of doll {k}")
    k = list(r.faults); n_s = sum(x.startswith("plate ") for x in k)
    r.notes.append(f"sum: {sum(x.endswith(' is small') for x in k) - n_s} small HUD lines, {n_s} small plates, {sum('the face of doll' in x for x in k)} crossings of a doll face, {len(k)} faults")
    for s, c in sorted(f.small_plates.items(), key=lambda x: x[1])[:6]: r.notes.append(f"plate \"{s}\": capital {c * PX:.0f} px at 1080 at its smallest")
    return r.close(f"{n_t} times, {len(f.row.texts)} texts")


PX = 1080 / 9                           # pixels at 1080 in one lettering unit
EDGE_ON = .34                           # G4 does not size a plate seen at more than 70 degrees from its front: it is a side, not a plate
GROWS = .02                             # G4 does not size a plate whose world scale changed by more than this part since its last look: it grows in


def plate_cap(o):
    """(capital height on the screen in units, the cosine of the angle from its front) of a text object; None behind the camera."""
    m = o.matrix_world; h = zones.cap(o.data.size)
    p = np.array([m @ Vector((0, 0, 0)), m @ Vector((0, h, 0))]); q = project(p)
    if q[:, 2].min() < .01: return None
    n = (m.to_3x3() @ Vector((0, 0, 1))).normalized(); v = (cam.CAM.location - m.translation).normalized()
    return float(np.hypot(*(q[1, :2] - q[0, :2]))), abs(n.dot(v))


def size_rule(f, r, t, L, last):
    """The size rule of zones.GLYPH for the stage plates in sight at t (L of g4). last: name -> world scale at the last look."""
    for o, s, root in L:
        if o.type != "FONT": continue
        sc = o.matrix_world.to_scale().length; was = last.get(o.name); last[o.name] = sc
        if was is None or abs(sc - was) > GROWS * max(sc, was): continue
        c = plate_cap(o)
        if c is None or c[1] < EDGE_ON: continue
        lo = f.small_plates.get(s); f.small_plates[s] = c[0] if lo is None else min(lo, c[0])
        if c[0] < zones.GLYPH["body"]: r.fault(t, f"plate \"{s}\" is small", f"(capital {c[0] * PX:.0f} px at 1080, {zones.GLYPH['body'] * PX:.0f} needed)")


def face_box(d):
    """The painted face of a doll on the screen, or None when it looks away."""
    w = d.top.matrix_world
    if (w.to_3x3() @ Vector((0, -1, 0))).dot(cam.CAM.location - w.translation) <= 0: return None
    m = np.array(w); q = project(np.array([(x, -.52, z) for x in (-.36, .36) for z in (1.50, 2.12)]) @ m[:3, :3].T + m[:3, 3])
    return None if q[:, 2].min() < .01 else (*q[:, :2].min(0), *q[:, :2].max(0))


def g2(f):
    """No jump of the camera inside the scene, and no speed at a border that must join. check.sh compares the border frames."""
    r = Report("G2", f); V = []
    for n in range(f.frames):
        f.pose(n); c = cam.CAM; d = c.rotation_quaternion @ Vector((0, 0, -1)); V.append((*c.location, *d, math.log(cam.CAMD.lens), cam.CAMD.dof.focus_distance / .96))
    V = np.array(V); place = np.diff(V[:, :3], axis=0) / V[1:, 7:8]; aim, zoom = np.diff(V[:, 3:6], axis=0), np.diff(V[:, 6:7], axis=0); cuts = {round(x * boot.FPS) for x in getattr(f.mod, "CUTS", ())}
    worst = []
    for nm, s in (("place", place), ("aim", aim), ("zoom", zoom)):
        j = np.linalg.norm(np.diff(s, axis=0), axis=1); worst.append(f"{nm} {j.max():.4f}")
        for i in np.nonzero(j > JUMP)[0]:
            if not cuts & {i, i + 1, i + 2}: r.fault((i + 1) / boot.FPS, f"the camera jumps in {nm}", f"(change of speed {j[i]:.4f} in one frame)")
        for which, i in (("start", 0), ("end", -1)):
            b = (getattr(f.row, which, None) or ("black",))[0]; v = float(np.linalg.norm(s[i]))
            if b != "black" and v > REST: r.fault(0 if i == 0 else f.row.len, f"the camera moves at the {which} border ({nm})", f"(speed {v:.4f})")
    return r.close("largest change of speed " + ", ".join(worst))


def g5(f):
    """Byte blocks hold the counts of facts.BLOCKS. Digits in stage lettering that no fact or plate holds are listed."""
    r = Report("G5", f); fa, st = f.kit.facts, f.kit.story; B = getattr(fa, "BLOCKS", {}); n = 0
    known = " ".join([x.num for x in getattr(fa, "F", {}).values()] + [p.text for s in getattr(st, "SCENES", ()) for p in s.plates] + list(getattr(fa, "NAMES", [])))
    for a in state.ACTORS.values():
        if isinstance(a, props.Blocks):
            n += 1; k = a.key[7:]
            if k not in B: r.fault(0, f"the blocks \"{k}\" have no fact in facts.BLOCKS")
            elif [tuple(x) for x in a.groups] != [tuple(x) for x in B[k]] or len(a.cubes) != sum(c for _, c in B[k]): r.fault(0, f"the blocks \"{k}\" are {a.groups}, the fact is {B[k]}")
    for s in sorted({s for _, s, _ in state.LABELS}):
        if any(any(c.isdigit() for c in w) and w not in known for w in s.split()): r.notes.append(f"stage lettering with a number of its own: \"{s}\"")
    return r.close(f"{n} rows of blocks")


def g8(f):
    """The stage flies every counted trip: at the middle of each hop of story.py its own thread is in sight."""
    r = Report("G8", f)
    for h in f.row.hops:
        t = (h.t0 + h.t1) / 2; f.pose(round(t * boot.FPS))
        if not any(x.hop is h and not x.e.hide_render for x in paths.TRIPS): r.fault(t, f"{h.colour} trip {h.n} ({h.name}) does not fly", f"({h.frm} to {h.to})")
    return r.close(f"{len(f.row.hops)} trips")


# ---------------------------------------------------------------- G10: no z-fighting (RULES_FOR_BUILDERS)
PLANE = 2e-4            # two faces nearer than this, in the same direction, share a plane
NEAR = .001             # a flat object at most this far over a surface under its footprint fights with it
REACH = NEAR * 1.05     # the rays look this far down, so that a gap of exactly NEAR in float32 is still seen
FLAT = .012             # a flat object: thinner than this in z, and 4 times wider than thick
G10_FRAMES = 30         # G10 looks at this many frames, spread over the scene
GROW = .5               # an object under this part of its largest world scale (of the G10 frames) whose scale changes at a frame grows in or out:
                        # G10 skips it at that frame (a short moment, a small thing on screen); at rest at any scale it is checked


class Geo:
    """The triangles of one object in world units, with what G10 needs of them. Made once for each new shape or place (key)."""
    def __init__(self, T):
        self.T = T; self.lo, self.hi = T.min((0, 1)), T.max((0, 1)); self.key = hash(T.tobytes())
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(n, axis=1); self.ok = a > 1e-10
        self.N = n / np.maximum(a, 1e-12)[:, None]; self.P = self.N * (self.N * T[:, 0]).sum(1)[:, None]      # the plane as its point nearest the origin
        self._kd = None

    def kd(self):
        """A KD tree of the plane points: two faces in one plane have the same plane point."""
        if self._kd is None:
            self._kd = kdtree.KDTree(len(self.P))
            for i in np.nonzero(self.ok)[0]: self._kd.insert(self.P[i], int(i))
            self._kd.balance()
        return self._kd

    def near(self, lo, hi):
        """The indices of the triangles whose box meets the box lo..hi."""
        return np.nonzero(np.all(self.T.max(1) >= lo, 1) & np.all(self.T.min(1) <= hi, 1) & self.ok)[0]


_geo = {}
def geos(dg):
    """{object: Geo} of each solid object that the camera sees."""
    out = {}
    for o in bpy.context.scene.objects:          # the scene only: the lane templates of worlds.Marbles are in no scene (geometry nodes instance them)
        if o.type not in ("MESH", "FONT", "CURVE") or o.hide_render or not o.visible_camera or o.name in state.GHOSTLY: continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        if me is None: continue
        me.calc_loop_triangles(); n = len(me.loop_triangles)
        if n:
            v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
            i = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("vertices", i)
            m = np.array(o.matrix_world, np.float32); T = (v @ m[:3, :3].T + m[:3, 3])[i.reshape(-1, 3)]; k = hash(T.tobytes())
            out[o] = _geo[k] if k in _geo else _geo.setdefault(k, Geo(T))
        e.to_mesh_clear()
    return out


def _bvh(T):
    return BVHTree.FromPolygons([tuple(p) for p in T.reshape(-1, 3)], [(3 * k, 3 * k + 1, 3 * k + 2) for k in range(len(T))], epsilon=0.0)


_pair = {}
def coplanar(A, B):
    """A point where a face of A and a face of B lie in one plane, in the same direction, and overlap; or None. A and B are Geo."""
    k = (A.key, B.key)
    if k in _pair: return _pair[k]
    lo = np.maximum(A.lo, B.lo) - PLANE; hi = np.minimum(A.hi, B.hi) + PLANE; out = None
    if not np.any(lo > hi):
        ia, ib = A.near(lo, hi), B.near(lo, hi)
        if len(ib) < len(ia): A, B, ia, ib = B, A, ib, ia          # ask the tree of the larger side
        inb = np.zeros(len(B.T), bool); inb[ib] = True; kd = B.kd(); hits = {}
        for i in ia:
            for _p, j, _d in kd.find_range(A.P[i], PLANE):
                if inb[j] and float(np.dot(A.N[i], B.N[j])) > .999: hits.setdefault(int(i), []).append(j)
        back = {}
        for i, js in hits.items():
            for j in js: back.setdefault(j, []).append(i)
        # the same plane: do the two faces overlap? Points of each face against the other side, both ways: a small face inside a large one
        # has no point of the large face over it (a top at a scale of .2 on a block, tests/g10_scene.py BAD=rest)
        for X, Y, pairs in ((A, B, hits), (B, A, back)):
            for i, js in pairs.items():
                t = X.T[i]; c = t.mean(0); bvh = _bvh(Y.T[js])
                for p in [c] + [c + .7 * (q - c) for q in t]:
                    if bvh.find_nearest_range(Vector(p), PLANE): out = p; break
                if out is not None: break
            if out is not None: break
    _pair[k] = out
    return out


_flat = {}
def flat_gap(o, A, gs):
    """For a flat object (thin in z): (the other object, the gap) when a surface that faces up lies at most NEAR under its footprint,
    or inside its thickness (a negative gap: it cuts into that surface); else None."""
    ext = A.hi - A.lo
    if ext[2] >= FLAT or ext[2] * 4 > min(ext[0], ext[1]) or min(ext[0], ext[1]) < .005: return None
    blo = np.array([A.lo[0], A.lo[1], A.lo[2] - REACH - PLANE]); bhi = np.array([A.hi[0], A.hi[1], A.hi[2] + PLANE])
    under = [(x, B) for x, B in gs.items() if x is not o and np.all(B.hi >= blo) and np.all(B.lo <= bhi)]
    k = (A.key, tuple(B.key for _, B in under))
    if k in _flat: return _flat[k]
    P = np.unique(np.round(A.T.reshape(-1, 3)[:, :2], 5), axis=0)
    if len(P) > 200: P = P[np.linspace(0, len(P) - 1, 200).astype(int)]
    best = None; z0 = float(A.hi[2]) + PLANE; reach = float(ext[2]) + REACH + 2 * PLANE
    # the corners, then a little inside and the middle where the flat object is (the middle of a ring and the inner points of an arc are in its hole)
    own = _bvh(A.T); I = np.concatenate([P * .9 + P.mean(0) * .1, P.mean(0)[None]])
    P = list(P) + [xy for xy in I if own.ray_cast(Vector((float(xy[0]), float(xy[1]), z0)), Vector((0, 0, -1)), reach)[0] is not None]
    for x, B in under:
        ib = B.near(blo, bhi)
        if not len(ib): continue
        bvh = _bvh(B.T[ib])
        for xy in P:
            hit = bvh.ray_cast(Vector((float(xy[0]), float(xy[1]), z0)), Vector((0, 0, -1)), reach)
            if hit[0] is not None and hit[1].z > .1:            # a surface that faces up; the foot of a block on the floor faces down
                g = float(A.lo[2]) - hit[0].z
                if best is None or g < best[1]: best = (x, g)
    _flat[k] = best
    return best


def g10(f):
    """No two objects share a plane where their faces overlap, and no flat object lies at most NEAR over a surface under it (or cuts into it)."""
    r = Report("G10", f); n = f.frames; frames = sorted({min(n - 1, round(i * (n - 1) / max(1, G10_FRAMES - 1))) for i in range(min(n, G10_FRAMES))}); pairs = 0; tiny = {}; top = {}; nxt = {}
    sc = lambda o: max(o.matrix_world.to_scale())
    for k in frames:                                                        # the largest world scale of each object, and its scale one frame later
        f.pose(min(n - 1, k + 1)); bpy.context.view_layer.update()
        for o in bpy.context.scene.objects: nxt[o, k] = sc(o)
        f.pose(k); bpy.context.view_layer.update()
        for o in bpy.context.scene.objects: top[o] = max(top.get(o, 0.0), sc(o))
    for k in frames:
        t = k / boot.FPS; f.pose(k); bpy.context.view_layer.update(); gs = geos(bpy.context.evaluated_depsgraph_get())
        for o in [o for o in gs if sc(o) < GROW * top.get(o, 0.0) and abs(nxt.get((o, k), 0.0) - sc(o)) > 1e-6]: del gs[o]; tiny.setdefault(state.canon(o.name), []).append(t)
        objs = list(gs); box = np.array([np.concatenate([gs[o].lo, gs[o].hi]) for o in objs]).reshape(-1, 6)
        for i, o in enumerate(objs):
            g = flat_gap(o, gs[o], gs)
            if g and g[1] < -PLANE: r.fault(t, f"{state.canon(o.name)} cuts into {state.canon(g[0].name)}", f"(by {-g[1]:.4f}; use kit.cards.lay)")
            elif g: r.fault(t, f"{state.canon(o.name)} lies on {state.canon(g[0].name)}", f"(gap {g[1]:.4f}, {NEAR} or less; use kit.cards.lay)")
            m = np.all(box[i + 1:, :3] <= box[i, 3:] + PLANE, 1) & np.all(box[i + 1:, 3:] >= box[i, :3] - PLANE, 1)
            for j in np.nonzero(m)[0] + i + 1:
                pairs += 1; p = coplanar(gs[o], gs[objs[j]])
                if p is not None: r.fault(t, f"{state.canon(o.name)} and {state.canon(objs[j].name)} share a plane", f"(at {p[0]:.3f}, {p[1]:.3f}, {p[2]:.3f})")
    if tiny: r.notes.append(f"{len(tiny)} objects not checked in a grow (under {GROW} of their largest scale and changing), as " + ", ".join(f"{n} {ts[0]:.2f} s" for n, ts in list(tiny.items())[:8]))
    return r.close(f"{len(frames)} frames, {pairs} pairs of boxes")


def g7(f):
    """No robot, cab or taxi on the stage: in the object names and in the bodies of the text objects (kit/words.py), at frame 0 and at the end."""
    from . import words
    r = Report("G7", f); n = 0
    for k in sorted({0, max(0, f.frames - 1)}):
        f.pose(k); t = k / boot.FPS
        for o in bpy.data.objects:
            n += 1
            for w in words.bad(o.name): r.fault(t, f"{o.name!r} has {w!r}", "(object name)")
            if o.type == "FONT":
                for w in words.bad(o.data.body): r.fault(t, f"{o.name!r} says {w!r}", f"({o.data.body[:40]!r})")
    return r.close(f"{n} objects, no banned word")


SUFFIX = re.compile(r"\.\d{3}$")


def plain(n):
    """A Blender name without its .NNN suffix: "Miami tier.002" is "Miami tier"."""
    return SUFFIX.sub("", n)


def g9(f):
    """A city doll root (f"{CITY[i]} doll") holds its two lathe halves and the add-ons of its model sheet (citydolls.SHEETS[i]) and nothing else:
    any other mesh, text or curve under it, and each light and armature, is a fault.
    A B14 trial doll (a root with the "b14look" tag of b14looks.dress) wears its look once and all of it: under it, the parts of every look
    that the scene dressed count exactly as b14looks.SHEETS[look] says (a missing part, a part twice, a part of another look are faults).
    A scene with neither module passes."""
    r = Report("G9", f); cd = sys.modules.get("kit.citydolls"); lk = sys.modules.get("kit.b14looks")
    if cd is None and lk is None: return r.close("no city dolls in this scene")
    f.pose(0); n = 0; roots = []
    if cd is not None:
        city = {f"{c} doll": i for i, c in enumerate(cd.CITY)}; roots = [o for o in bpy.data.objects if plain(o.name) in city]
        for o in roots:
            i = city[plain(o.name)]; c = cd.CITY[i]; ok = set(cd.SHEETS[i]) | {f"{c} bot", f"{c} top"}
            for x in o.children_recursive:
                n += 1
                if x.type in ("LIGHT", "ARMATURE"): r.fault(0.0, f"{x.name!r} is a {x.type.lower()} under {o.name!r}")
                elif x.type in ("MESH", "FONT", "CURVE") and plain(x.name) not in ok: r.fault(0.0, f"{x.name!r} is not on the sheet of {c}")
    trial = [o for o in bpy.data.objects if "b14look" in o.keys()] if lk is not None else []
    for o in trial:
        k = o["b14look"]; want = lk.SHEETS.get(k, {}); known = set().union(*lk.SHEETS.values()) if lk.SHEETS else set(); have = {}
        for x in o.children_recursive:
            n += 1
            if x.type in ("LIGHT", "ARMATURE"): r.fault(0.0, f"{x.name!r} is a {x.type.lower()} under {o.name!r}")
            elif x.type in ("MESH", "FONT", "CURVE") and plain(x.name) in known: have[plain(x.name)] = have.get(plain(x.name), 0) + 1
        for p in sorted(set(want) | set(have)):
            if have.get(p, 0) != want.get(p, 0): r.fault(0.0, f"{o.name!r} ({k}) wears {have.get(p, 0)} of {p!r}, its look has {want.get(p, 0)}")
    return r.close(f"{len(roots)} dolls, {len(trial)} trial dolls, {n} objects under them")


def run(f, names):
    """True when every gate passes."""
    every = dict(G2=g2, G3=g3, G4=g4, G5=g5, G7=g7, G8=g8, G9=g9, G10=g10)
    ok = True
    for n in names:
        ok &= every[n](f)
        for o in bpy.data.objects:          # see_all() hides things in the viewport, and Blender does not move what is hidden there
            if o.hide_viewport: o.hide_viewport = False
    return ok
