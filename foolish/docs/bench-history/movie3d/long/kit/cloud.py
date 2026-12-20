"""The services of M8 and M9, layout C (STORYBOARD 6.4). The objects are those of the short cut.
WP1 lifted them; package P-F owns this file from here: the flats, the outline doll, the turnstile arm, the vault wheel.
A scene asks for one object: kit.cloud("dynamodb")."""
import math

from . import state
from .actor import Actor
from .mats import GLOWO, GOLD, ORANGE
from .mesh import D, ball, box, empty, lathe, ring, text

C = {"url": (0, -2.9, 0), "dynamodb": (3.2, 1.8, 0), "gateway": (2.7, -1.2, 0), "iot": (2.7, -1.2, 0), "lam": (1.15, .6, 3.05)}
TILT = .22


def on(k):
    """The objects that stand at the handover of build k."""
    return {8: ["url", "dynamodb", "gateway"], 9: ["url", "dynamodb", "iot"]}.get(k, [])


def furl(at, tilt=TILT):
    """The Function URL ring. A card flies through its middle."""
    z = .95 if tilt else 1.15
    a = Actor("url", at, (0, 0, z), (0, 0, z), "Function URL", .17, tilt=tilt, plate_at=(-1.15, -.2, 0) if tilt else (0, -.62, 0)); e = a.e
    ring("f1", .52, .07, e, ORANGE, (0, 0, z), (math.pi / 2, 0, 0)); ring("f2", .52, .03, e, GOLD, (0, -.07, z), (math.pi / 2, 0, 0)); ring("f3", .42, .012, e, GLOWO, (0, 0, z), (math.pi / 2, 0, 0))
    if tilt: lathe("fp", [(.24, 0), (.22, .05), (.07, .12), (.05, z - .53)], e, [GOLD], n=32)
    return a


def dyn(at, tilt=TILT):
    """The hexagon stack. .spin turns around z."""
    a = Actor("dynamodb", at, (-.2, -1.0, 1.4), (0, 0, 1.5), "DynamoDB", tilt=tilt, plate_at=(0, -.25, 2.50) if tilt else (0, -.62, 0))
    g = a.spin = empty("dg", a.e)
    for i in range(4):
        lathe("dy", [(1e-4, 0), (.62, 0), (.7, .05), (.7, .3), (.62, .35), (1e-4, .35)], g, [ORANGE], (0, 0, .75 + i * .46), 6, smooth=False); lathe("dz", [(.71, .14), (.72, .16), (.72, .19), (.71, .21)], g, [GLOWO], (0, 0, .75 + i * .46), 6, smooth=False)
    return a


def apigw(at, tilt=TILT):
    """API Gateway. .spin is the wheel; it turns around y."""
    a = Actor("gateway", at, (0, 0, 1.15), (0, 0, 1.15), "API Gateway", .17, tilt=tilt); e = a.e
    ring("a1", .5, .06, e, GOLD, (0, 0, 1.15), (math.pi / 2, 0, 0)); g = a.spin = empty("ag", e); g.location = (0, 0, 1.15)
    for i in range(6): box("as", .05, .05, .46, g, ORANGE, (0, 0, 0), .015).rotation_euler = (0, i * math.tau / 6, 0)
    ball("ab", .13, g, GOLD)
    if tilt: lathe("ap", [(.24, 0), (.22, .05), (.07, .12), (.05, .62)], e, [GOLD], n=32)
    return a


def iot(at, tilt=TILT):
    """IoT Core. .spin turns around z."""
    a = Actor("iot", at, (0, 0, 1.2), (0, 0, 1.2), "IoT Core", .17, tilt=tilt); e = a.e
    g = a.spin = empty("ig", e); g.location = (0, 0, 1.2); ball("ib", .2, g, GLOWO)
    for i in range(5): ring("ir", .5, .016, g, GOLD, rot=(i * math.pi / 5, .5, 0))
    if tilt: lathe("ip", [(.24, 0), (.22, .05), (.07, .12), (.05, .62)], e, [GOLD], n=32)
    return a


def lam(at, tilt=TILT):
    a = Actor("lam", at)
    text("\u03bb", 1.0, a.e, GOLD, font=D.fonts.load("/System/Library/Fonts/Supplemental/Georgia Bold.ttf"), depth=.07)
    return a


MADE = {}
MAKERS = dict(url=furl, dynamodb=dyn, gateway=apigw, iot=iot, lam=lam)
def get(name):
    """The object with this name, made once."""
    name = state.canon(name)
    if name not in MADE: MADE[name] = MAKERS[name](C[name])
    return MADE[name]
