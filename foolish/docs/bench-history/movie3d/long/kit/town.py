"""The town of the Supabase builds, layout T2 (STORYBOARD 6.3). The buildings are those of the short cut.
WP1 lifted them; package P-C owns this file from here: the padlocks, the version dial, the queue.
A scene asks for one building: kit.town("postgres"). It is made at the first call."""
import math

from mathutils import Vector

from . import mats, state
from .actor import Actor
from .dolls import smooth_prof
from .mats import CREAM, DKGREEN, GLOW, GOLD, GREEN, INK, RED, STEEL
from .mesh import ball, box, empty, lathe, ring
from .props import clock
from .rng import rng

# Places in rig units; build(name, at=...) puts a building in another place.
T2 = {"kong": (0, -2.3, 0), "gotrue": (-3.1, 1.3, 0), "cron": (-3.3, 2.8, 0), "postgrest": (2.0, .6, 0), "postgres": (3.5, 2.0, 0), "game_logs": (4.6, 1.4, 0), "realtime": (2.7, -1.2, 0),
      "padlock": (3.16, 1.20, .80), "padlock2": (3.84, 1.20, .80)}                # the two lock tables hang on the front of the drum
TILT = .22                              # the plates lean back, because the camera looks down 24 degrees or more


def onion(parent, z, r, m, cross=True):
    p = [(.55, 0), (.62, .06), (.86, .25), (1.0, .55), (.93, .9), (.66, 1.25), (.34, 1.55), (.14, 1.85), (.05, 2.1), (.0, 2.2)]
    o = lathe("onion", [(a * r, b * r) for a, b in smooth_prof(p, 3)], parent, [m], (0, 0, z), 48)
    ring("ob", r * .6, r * .09, parent, GOLD, (0, 0, z))
    if cross:
        ball("ok", r * .13, parent, GOLD, (0, 0, z + 2.22 * r)); lathe("os", [(r * .035, 0), (r * .02, r * .6)], parent, [GOLD], (0, 0, z + 2.25 * r), 12)
    return o

def tower(parent, r, h, m, loc=(0, 0, 0), bands=(.1, .9), win=6):
    x, y, z = loc
    e = empty("tw", parent); e.location = loc
    lathe("tw", [(r * 1.12, 0), (r * 1.12, .07), (r, .1), (r * .94, h - .08), (r * 1.12, h - .03), (r * 1.12, h)], e, [m], n=40)
    for b in bands: ring("tb", r * 1.02, r * .055, e, GOLD, (0, 0, .07 + b * (h - .12)))
    for i in range(win):
        a = (i + .5) / win * math.tau
        w = box("win", r * .3, .03, h * .2, e, GLOW, (math.sin(a) * r * .97, -math.cos(a) * r * .97, h * .52), .012); w.rotation_euler = (0, 0, a)
    return e


def on(k):
    """The buildings that stand at the handover of build k."""
    if not 1 <= k <= 7: return []
    return ["kong", "gotrue", "postgrest", "postgres", "realtime"] + (["game_logs"] if k >= 2 else []) + (["cron"] if k >= 3 else [])


def kong(at, wide=1.4, high=1.5, label="Kong", tilt=TILT):
    """The gateway: an arch between two small towers. Every call passes under it. Its height and place leave the name on the belly of
    the doll in sight, under the beam at the handover camera and over it from 30 degrees up."""
    a = Actor("kong", at, (0, 0, .55), (0, 0, .7), label, .15 if tilt else .2, plate_at=(-wide / 2, -.34, 0) if tilt else (0, -.62, 0), tilt=tilt); e = a.e
    for d in (-1, 1):
        t = tower(e, .17, high - .15, GREEN, (d * (wide / 2 - .03), 0, 0), win=4); onion(t, high - .15, .2, mats.S_RC)
    box("kb", wide, .2, .2, e, DKGREEN, (0, 0, high - .22)); box("kb2", wide + .04, .22, .04, e, GOLD, (0, 0, high - .03), .01)
    return a


def gotrue(at, tilt=TILT):
    """The guard booth. .windows is the dial of its light."""
    a = Actor("gotrue", at, (0, -.62, 1.0), (0, 0, .9), "GoTrue", tilt=tilt); e = a.e
    tower(e, .34, .95, RED, win=5)
    lathe("tent", [(.46, 0), (.2, .55), (.03, 1.15), (1e-4, 1.2)], e, [mats.S_DG], (0, 0, .95), 8, smooth=False); ball("tt", .07, e, GOLD, (0, 0, 2.17))
    return a


def pgrest(at, tilt=TILT):
    """The translator from HTTP to SQL."""
    a = Actor("postgrest", at, (-.05, -.62, 1.15), (0, 0, 1.1), "PostgREST", tilt=tilt)
    tower(a.e, .33, 1.35, DKGREEN); onion(a.e, 1.35, .36, mats.S_TG)
    return a


def pg(at, tilt=TILT):
    """The big drum."""
    a = Actor("postgres", at, (-.3, -1.0, 1.5), (0, 0, 1.1), "Postgres", .17 if tilt else .2, plate_at=(0, -.78, 1.22) if tilt else (0, -.62, 0), tilt=tilt); e = a.e
    for i in range(3):
        lathe("pgd", [(.62, 0), (.68, .04), (.68, .48), (.62, .52)], e, [GREEN], (0, 0, .05 + i * .56), 56); ring("pgr", .66, .035, e, GOLD, (0, 0, .59 + i * .56))
    onion(e, 1.72, .6, mats.S_GD)
    return a


def rt(at, tilt=TILT):
    """The bell tower. .bell turns around y."""
    a = Actor("realtime", at, (-.1, -.6, 1.05), (0, 0, 1.0), "Realtime", tilt=tilt); e = a.e
    lathe("rb", [(.34, 0), (.34, .5), (.4, .56)], e, [GREEN], n=8, smooth=False)
    for i in range(4):
        q = (i + .5) / 4 * math.tau; lathe("rc", [(.035, 0), (.03, .62)], e, [GOLD], (math.sin(q) * .3, -math.cos(q) * .3, .55), 12)
    lathe("rr", [(.42, 0), (.4, .08)], e, [GREEN], (0, 0, 1.15), 8, smooth=False); onion(e, 1.23, .3, mats.S_RC)
    a.bell = empty("bell", e); a.bell.location = (0, 0, 1.12)
    lathe("bl", smooth_prof([(.19, -.36), (.15, -.3), (.11, -.16), (.08, -.06), (.0, -.03)], 3), a.bell, [GOLD], n=32); ball("bc", .045, a.bell, GOLD, (0, 0, -.37))
    return a


def cron(at, tilt=TILT):
    """The clock on a post. .hand turns around z."""
    a = Actor("cron", at, (0, 0, 1), (0, 0, 1.3), "pg_cron", .16, tilt=tilt)
    lathe("cp", [(.12, 0), (.05, .1), (.045, 1.1)], a.e, [GOLD], n=20); a.hand = clock(a.e, .32, (0, 0, 1.4), GREEN)
    return a


def lock(key, at):
    """A padlock. .bow is its ring: lift and turn it to open."""
    a = Actor(key, at, (0, 0, 0), (0, 0, 0)); e = a.e
    box("lb", .42, .16, .36, e, GOLD, (0, 0, -.2), .05); a.bow = ring("lr", .13, .035, e, STEEL, (0, 0, .2), (math.pi / 2, 0, 0)); box("lh", .05, .03, .14, e, INK, (0, -.08, -.1), .01)
    return a


def logs(at, tilt=TILT):
    """game_logs, a paper stack beside Postgres."""
    a = Actor("game_logs", at, (0, 0, .5), (0, 0, .25), "game_logs", .13, tilt=tilt, plate_at=(0, -.45, 0) if tilt else (0, -.62, 0)); r = rng("game_logs")
    for i in range(9): box("lg", .5, .36, .05, a.e, CREAM, (r.uniform(-.03, .03), r.uniform(-.03, .03), i * .055), .006).rotation_euler = (0, 0, r.uniform(-.12, .12))
    return a


MADE = {}
MAKERS = dict(kong=kong, gotrue=gotrue, postgrest=pgrest, postgres=pg, realtime=rt, cron=cron, padlock=lambda at: lock("padlock", at), padlock2=lambda at: lock("padlock2", at), game_logs=logs)
def get(name):
    """The building with this name, made once."""
    name = state.canon(name)
    if name not in MADE: MADE[name] = MAKERS[name](T2[name])
    return MADE[name]
