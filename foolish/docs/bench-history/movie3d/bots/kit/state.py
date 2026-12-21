"""Keeps a frame a pure function of its number.

Blender keeps what a pose sets, so a pose that forgets one object would leak the frame before it.
snap() stores the rest state of everything after build. rest() puts it back before each pose.
Visibility is collected during the pose and written once at the end, only where it changed.

rest() covers: transforms of all objects, curve bevel factors, text bodies, the mesh of each object, lights,
the camera, the main Principled inputs, and the outputs of Value and RGB nodes.
A pose that changes another thing (mesh points, a material slot, a modifier) must set it in every frame."""
import math

import bpy
import numpy as np

D = bpy.data
HIDDEN = set()          # names of objects that rest hidden: the actors, until a scene shows them
ACTORS = {}             # name -> Actor
NAMED = {}              # name -> root object, for MUST_SEE and the gates
LABELS = []             # (text object, string, root): lettering on the stage
KINDS = {}              # text object name -> its kind of zones.PLATE_KINDS, for lettering made by mesh.letter()
FLYERS = []             # roots that fly: gate G4 keeps them out of the text zones
GUARDS = []             # roots that text must not cross while they are in sight
CLOUDS = []             # point clouds of cards
GHOSTLY = set()         # names of objects that do not block sight (dust)

# The names of story.OBJECTS on the left, the kit's own names on the right. Both work everywhere.
ALIAS = {"hero": "ace", "kernel": "seed", "phone A": "phoneA", "phone B": "phoneB", "phone C": "phoneC", "pgrest": "postgrest", "pg": "postgres", "logs": "game_logs", "rt": "realtime",
         "pg_cron": "cron", "lock0": "padlock", "lock1": "padlock2", "furl": "url", "dyn": "dynamodb", "apigw": "gateway", "m0": "doll 0",
         "figure request": "worker1", "figure request 2": "worker2", "figure flusher": "flusher", "figure checkpointer": "checkpointer", "figure job": "job_worker"}
def canon(n): return ALIAS.get(n, n)


_want, _rest = {}, None
PROPS = (("location", 3), ("rotation_euler", 3), ("rotation_quaternion", 4), ("scale", 3))


def vis(o, on):
    """Shows or hides an object with everything under it. A child is in sight only if its parents are."""
    _want[getattr(o, "e", o).name] = bool(on)


def wanted(o):
    """During the pose: is this object set to be in sight? finish() has not run yet."""
    n = getattr(o, "e", o).name; return _want.get(n, n not in HIDDEN)


def shown(o):
    """After finish(): is this object in the render?"""
    return not getattr(o, "e", o).hide_render


def grow(o, s):
    """Scales an object tree; at zero it hides."""
    o = getattr(o, "e", o)
    if s > 1e-3: o.scale = (s, s, s)
    vis(o, s > 1e-3)


def _get(prop, n):
    a = np.empty(len(D.objects) * n, np.float32)
    D.objects.foreach_get(prop, a)
    return a.reshape(-1, n)


def _dials():
    """Every animated value that is not a transform: (owner, attribute or index, value)."""
    out = []
    for c in D.curves:
        if isinstance(c, bpy.types.TextCurve): out.append((c, "body", c.body))
        else: out += [(c, a, getattr(c, a)) for a in ("bevel_factor_start", "bevel_factor_end")]
    for l in D.lights: out += [(l, "energy", l.energy), (l, "color", tuple(l.color))]
    for c in D.cameras:
        out += [(c, "lens", c.lens)] + [(c.dof, a, getattr(c.dof, a)) for a in ("focus_distance", "aperture_fstop")]
    for o in D.objects:
        if o.type in ("MESH", "FONT"): out.append((o, "data", o.data))
    val = lambda s: tuple(s.default_value) if hasattr(s.default_value, "__len__") else s.default_value
    trees = [m.node_tree for m in D.materials if m.node_tree] + [w.node_tree for w in D.worlds if w.node_tree]
    for nt in trees:
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                socks = [n.inputs[i] for i in ("Base Color", "Roughness", "Metallic", "Alpha", "Emission Color", "Emission Strength")]
                out += [(s, "default_value", val(s)) for s in socks if not s.is_linked]
            elif n.type in ("VALUE", "RGB"): out.append((n.outputs[0], "default_value", val(n.outputs[0])))
    return out


def snap():
    """Call once, after build."""
    global _rest
    objs = list(D.objects)
    up = {o.name: o.parent.name if o.parent else None for o in objs}
    depth = lambda n: 0 if up[n] is None else 1 + depth(up[n])
    order = sorted(up, key=depth)
    _rest = dict(n=len(objs), tr={p: _get(p, n).copy() for p, n in PROPS}, dials=_dials(), order=[(D.objects[n], n, up[n]) for n in order],
                 data=(len(D.meshes), len(D.materials), len(D.curves)))
    _want.clear()


def _sign_differs(a, b): return isinstance(b, float) and b == 0 and math.copysign(1, a) != math.copysign(1, b)


def _differ(x, v):
    """Is x not bit for bit the stored value v? Python finds -0.0 equal to 0.0, but the digest does not: a pose that sets -0.0 must not leak."""
    if x != v: return True
    return any(_sign_differs(a, b) for a, b in zip(x, v)) if isinstance(v, tuple) else _sign_differs(x, v)


def rest():
    """Puts everything back, bit for bit, to the state that snap() stored. The compare is bitwise, so a -0.0 from a pose goes back to 0.0."""
    _want.clear()
    for p, n in PROPS:
        now, was = _get(p, n), _rest["tr"][p]
        for i in np.nonzero((now.view(np.uint32) != was.view(np.uint32)).any(1))[0]: setattr(D.objects[int(i)], p, was[i])
    for o, a, v in _rest["dials"]:
        x = getattr(o, a)
        if _differ(tuple(x) if isinstance(v, tuple) else x, v): setattr(o, a, v)


def finish():
    """Writes the visibility of this frame. Also checks that the pose made no new object."""
    if len(D.objects) != _rest["n"] or (len(D.meshes), len(D.materials), len(D.curves)) != _rest["data"]:
        raise RuntimeError("a pose made a new object, mesh, curve or material; make everything in build()")
    seen = {None: True}
    for o, n, up in _rest["order"]:
        v = seen[n] = seen[up] and _want.get(n, n not in HIDDEN)
        if o.hide_render == v: o.hide_render = not v


def hidden(o):
    """Marks an object that is out of sight until a pose shows it."""
    HIDDEN.add(o.name)
    return o


def name(key, o):
    """Gives a stage object the name that MUST_SEE and the gates use."""
    NAMED[canon(key)] = getattr(o, "e", o)
    return o


def _props(x, h):
    """Every simple setting of a Blender block, so that a setting nobody thought of is in the digest too."""
    for p in x.bl_rna.properties:
        if p.identifier in ("rna_type", "session_uid", "users", "tag", "is_evaluated", "execution_time", "name_full", "select") or p.type not in ("BOOLEAN", "INT", "FLOAT", "ENUM", "STRING"): continue
        v = getattr(x, p.identifier); h.update(f"{p.identifier}={[repr(c) for r in v for c in (r if hasattr(r, '__len__') else (r,))] if getattr(p, 'is_array', False) else v!r};".encode())


def digest():
    """A hash of all that the renderer reads in this frame: what is in sight, where, its shape, its material values, the lights and the camera.
    Gate G1 compares it bit for bit. EEVEE on Metal does not give the same bytes twice for one state, so the pictures alone cannot show this."""
    import hashlib
    h = hashlib.md5(); bpy.context.view_layer.update(); shapes = set(); sc = bpy.context.scene
    for o in sorted((o for o in D.objects if not o.hide_render), key=lambda o: o.name):
        h.update(o.name.encode()); h.update(np.array(o.matrix_world, dtype=np.float32).tobytes())
        _props(o, h)
        for sl in o.material_slots: h.update(f"{sl.link}:{sl.material.name if sl.material else '-'};".encode())
        for m in o.modifiers: _props(m, h)
        if o.data: shapes.add(o.data)
    for c in sorted(shapes, key=lambda c: (c.bl_rna.identifier, c.name)):
        h.update(c.name.encode()); _props(c, h)
        if isinstance(c, bpy.types.Mesh):
            v = np.empty(len(c.vertices) * 3, np.float32); c.vertices.foreach_get("co", v); h.update(v.tobytes())
            if c.shape_keys:
                for kb in c.shape_keys.key_blocks:
                    v = np.empty(len(kb.data) * 3, np.float32); kb.data.foreach_get("co", v); h.update(kb.name.encode()); _props(kb, h); h.update(v.tobytes())
            for a in c.attributes:
                f, n, ty = {"FLOAT": ("value", 1, np.float32), "INT": ("value", 1, np.int32), "FLOAT_VECTOR": ("vector", 3, np.float32)}.get(a.data_type, (None, 0, None))
                if f and a.name != "position": v = np.empty(len(a.data) * n, ty); a.data.foreach_get(f, v); h.update(v.tobytes())
        elif isinstance(c, bpy.types.Curve):
            for s in c.splines:
                for p in s.points: h.update(np.array((*p.co, p.tilt, p.radius), np.float32).tobytes())
        elif isinstance(c, bpy.types.Camera): _props(c.dof, h)
    for nt in [m.node_tree for m in D.materials if m.node_tree] + [w.node_tree for w in D.worlds if w.node_tree] + [g for g in D.node_groups]:
        for n in nt.nodes:
            _props(n, h)
            for s in [*n.inputs, *n.outputs]:
                if hasattr(s, "default_value") and s.type in ("VALUE", "RGBA", "VECTOR", "INT", "BOOLEAN"): v = s.default_value; h.update(repr(tuple(v) if hasattr(v, "__len__") else v).encode())
    _props(sc.eevee, h); _props(sc.view_settings, h)
    return h.hexdigest()
