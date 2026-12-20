"""An actor: a thing on the stage with a name, a rest place, a port where cards arrive, and a plate."""
import math

from mathutils import Euler, Matrix, Vector

from . import state
from .ease import inc, lerp, outb, seg
from .mesh import empty, plate
from .world import RIG


class Actor:
    def __init__(self, key, loc=(0, 0, 0), port=(0, 0, 0), centre=None, label=None, lsize=.2, rot=(0, 0, 0), e=None, guard=False, plate_at=(0, -.62, 0), tilt=0.0, parent=None):
        """loc, port and centre are in the units of the parent (the rig); port and centre are offsets from loc."""
        self.parent = parent or RIG
        self.key, self.loc, self.rot = key, Vector(loc), Euler(rot)
        self.e = e or state.hidden(empty(key, self.parent))
        if e is None: self.e.location = loc; self.e.rotation_euler = rot
        self.offset = Vector(port); self.mid = Vector(centre if centre is not None else port)
        self.label, self.lsize, self.plate_at, self.tilt = label, lsize, plate_at, tilt     # build() may change these four
        self.plates = []                # (from time, root); the facade makes them after build()
        state.name(key, self.e); state.ACTORS[state.canon(key)] = self
        if guard: state.GUARDS.append(self.e)

    @property
    def port(self):
        """Where cards arrive, at the rest place, in rig units."""
        p = self.loc + self.offset
        return p if self.parent is RIG else in_rig(self.parent) @ p

    @property
    def centre(self):
        """The middle of the thing where it stands now, in rig units."""
        return in_rig(self.e) @ self.mid

    def make_plate(self, t, text):
        if not text: self.plates.append((t, None)); return        # an empty text takes the plate away from this time on
        self.plates.append((t, state.hidden(plate(self.e, text, self.lsize, self.plate_at, self.tilt, f"{self.key}_{len(self.plates)}"))))

    def put(self, loc=None, rot=None, s=1.0, show=True):
        """Puts the actor on the stage. Without arguments: at its rest place."""
        self.e.location = self.loc if loc is None else loc
        self.e.rotation_euler = self.rot if rot is None else rot
        if isinstance(s, (int, float)): s = (s, s, s)
        ok = min(s) > 1e-3
        if ok: self.e.scale = s
        state.vis(self.e, show and ok)
        return self

    def rise(self, t, a, b=1e9, drop=0.0):
        """The actor rises from the floor at time a and sinks at b. Returns True while it is on stage."""
        i, o = seg(t, a, a + .7), seg(t, b, b + .5); s = outb(i) * (1 - inc(o)) if i > 0 else 0
        on = s > 1e-3 and o < 1
        self.put(self.loc + Vector((0, 0, -.6 * inc(o) + drop * (1 - outb(i)))), s=(max(s, 2e-3), max(s, 2e-3), max(s * lerp(.4, 1, i), 2e-3)), show=on)
        return on


def chain(o):
    """The world matrix from what the pose set so far. Blender's own matrix_world is one update behind."""
    m = Matrix.Identity(4)
    while o: m = o.matrix_basis @ m; o = o.parent
    return m


def in_rig(o):
    """The matrix of an object in rig units."""
    return RIG.matrix_basis.inverted() @ chain(o)
