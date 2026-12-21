"""The camera: keys, a path through them that never overshoots, depth of field. Lifted from the short cut."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import boot
from .ease import cl
from .mesh import link
from .world import RIG

CAMD = bpy.data.cameras.new("cam"); CAM = link(bpy.data.objects.new("cam", CAMD)); boot.scene.camera = CAM; CAM.rotation_mode = "QUATERNION"
CAMD.dof.use_dof = True; CAMD.clip_start = .01; CAMD.clip_end = 400
ASPECT = 16 / 9


def path(T, V, x):
    """Smooth through every key, with slopes that never overshoot (monotone cubic). The speed is zero at both ends and at a hold."""
    T, V = np.asarray(T, float), np.asarray(V, float)
    if len(T) == 1: return V[0]
    i = int(np.clip(np.searchsorted(T, x) - 1, 0, len(T) - 2)); h = T[i + 1] - T[i]; u = cl((x - T[i]) / h)
    def slope(j):
        if j <= 0 or j >= len(T) - 1: return np.zeros(V.shape[1])
        a, b = (V[j] - V[j - 1]) / (T[j] - T[j - 1]), (V[j + 1] - V[j]) / (T[j + 1] - T[j]); return np.where(a * b > 0, 2 * a * b / np.where(a + b == 0, 1, a + b), 0)
    m0, m1 = slope(i) * h, slope(i + 1) * h
    return (2 * u ** 3 - 3 * u * u + 1) * V[i] + (u ** 3 - 2 * u * u + u) * m0 + (-2 * u ** 3 + 3 * u * u) * V[i + 1] + (u ** 3 - u * u) * m1


def ball(az, el, dist):
    """The vector from the target to the camera. Azimuth 0 looks along +y; a positive azimuth moves the camera to +x."""
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist


def place(pos, target, mm, focus=None, blur=1.0, roll=0.0):
    """World place and aim. focus is a world distance. blur 1 is the short cut's depth of field; 0.3 is nearly sharp."""
    pos, target = Vector(pos), Vector(target)
    q = (target - pos).to_track_quat("-Z", "Y")
    if roll: q = q @ Matrix.Rotation(math.radians(roll), 3, "Z").to_quaternion()
    CAM.location = pos; CAM.rotation_quaternion = q; CAMD.lens = mm
    foc = focus if focus is not None else (target - pos).length
    CAMD.dof.focus_distance = foc * .96; ls = foc / 7.2
    CAMD.dof.aperture_fstop = .42 / max(.05, min(ls, 1.4)) / max(.02, blur)
    return pos, target, foc


def screen(p):
    """A world point as (x, y, depth) in lettering units: 16 x 9, centre origin. Depth under 0 is behind the camera."""
    q = CAM.rotation_quaternion.inverted() @ (Vector(p) - CAM.location); d = -q.z
    if d < 1e-5: return 0.0, 0.0, d
    k = CAMD.lens / CAMD.sensor_width * 16 / d
    return q.x * k, q.y * k, d


def unscreen(x, y, d):
    """The world point that is at (x, y) of the lettering frame at depth d."""
    k = d * CAMD.sensor_width / CAMD.lens / 16
    return CAM.location + CAM.rotation_quaternion @ Vector((x * k, y * k, -d))
