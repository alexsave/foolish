"""The mechanism inside an open doll, layout M (STORYBOARD 6.5). The objects are those of the short cut.
WP1 lifted them; package P-H owns this file from here: the door, the press, the trays, the punch, the posts, the hub.
Coordinates are stage units: the disc has radius 1 and sits on the rim of the open lower half."""
import math

import bpy
from mathutils import Vector

from . import props, state
from .actor import Actor
from .mats import BLUE, GLOW, GLOWB, GOLD, INK, LABEL, STEEL, hexc, mat
from .mesh import ball, empty, lathe, link, ring, text
from .world import RIG

D = bpy.data
UNIT = .80                              # one stage unit in rig units
M = {"loop": (0, -.25, .30), "seed": (0, .12, .05), "drum": (-.38, .40, .05), "clock": (0, .18, .05)}


def on(k): return []                    # the doll is closed at a handover, so nothing stands around it


class Stage(Actor):
    """The disc. place(op) lifts it out of the lower half as the doll opens by op."""
    def __init__(self, key="stage"):
        super().__init__(key, (0, 0, .97)); e = self.e; e.scale = (UNIT,) * 3
        lathe("st", [(1e-4, 0), (.97, 0), (1.0, .025), (1.0, .05), (1e-4, .05)], e, [INK], n=96); ring("sr", 1.0, .022, e, GOLD, (0, 0, .05), n=96)

    def place(self, op=1.0):
        """Below op 0.02 the stage is inside the closed doll and is hidden."""
        self.e.location = (0, 0, .1 + .87 * op); s = UNIT * (.5 + .5 * op); self.e.scale = (s, s, s); state.vis(self.e, op > .02)


def drum(st):
    """SQLite. .glow is a bright ring around the disks."""
    a = Actor("drum", M["drum"], (0, -.22, .5), (0, 0, .3), parent=st.e, lsize=.07, plate_at=(0, -.34, 0), tilt=.4); g = a.e
    for i in range(3): lathe("dr", [(1e-4, 0), (.2, 0), (.22, .02), (.22, .15), (.2, .17), (1e-4, .17)], g, [BLUE], (0, 0, i * .19), 40); ring("drr", .215, .012, g, GOLD, (0, 0, .175 + i * .19))
    text("SQLite", .13, g, LABEL, (0, -.235, .475), depth=.008)
    a.glow = state.hidden(ring("dg", .235, .016, g, GLOWB, (0, 0, .09)))
    return a


def loop(st):
    """The event loop: a ring with a carriage. turn(a) puts the carriage at angle a."""
    r = .30; a = Actor("loop", M["loop"], (0, -r, .06), (0, 0, 0), parent=st.e, lsize=.07, plate_at=(0, -r - .12, -.25), tilt=.4); g = a.e
    ring("lo", r, .035, g, STEEL); ring("lo2", r, .016, g, GLOWB, (0, 0, .04)); a.bead = ball("lb", .06, g, GLOW, (r, 0, .07))
    for i in range(3): q = i / 3 * math.tau; lathe("lp", [(.045, -.25), (.02, -.20), (.015, -.02)], g, [GOLD], (r * math.sin(q), -r * math.cos(q), 0), 16)
    a.turn = lambda x: setattr(a.bead, "location", (r * math.sin(x), -r * math.cos(x), .07))
    return a


def clock(st):
    """The 1 s timer of M0. .hand turns around z."""
    a = Actor("clock", M["clock"], (0, -.1, .7), (0, 0, .78), parent=st.e, lsize=.10, plate_at=(0, -.36, 0), tilt=.4); a.hand = props.clock(a.e, .66, (0, 0, .78), INK)
    lathe("cs", [(.25, 0), (.10, .12), (.07, .30)], a.e, [GOLD], n=32)
    return a


TAPE = [(.15, .1, 1.12), (.45, -.35, 1.2), (.66, -.72, 1.08), (.86, -1.0, .62), (1.02, -1.22, .12), (1.3, -1.5, .03), (1.15, -2.0, .03), (.35, -1.85, .03), (-.4, -1.6, .03), (-1.1, -1.75, .03), (-1.55, -2.15, .03), (-1.0, -2.6, .03), (.3, -2.5, .03), (1.6, -2.75, .03), (3.2, -2.4, .03)]
def tape(key="tape", pts=TAPE, width=.085):
    """The journal: a paper tape with punched holes along a path in rig units. Set .e.data.bevel_factor_end from 0 to 1 to run it out."""
    c = D.curves.new(key, "CURVE"); c.dimensions = "3D"; c.resolution_u = 16; c.extrude = width; c.use_fill_caps = False; c.twist_mode = "Z_UP"
    sp = c.splines.new("NURBS"); sp.points.add(len(pts) - 1); sp.use_endpoint_u = True; sp.order_u = 4
    for p, q in zip(sp.points, pts): p.co = (*q, 1); p.tilt = math.pi / 2
    m = mat(key, hexc("#f3e2bd"), 0, .5); nt = m.node_tree; tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexWhiteNoise")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (230, 7, 1); nt.links.new(tc.outputs["UV"], mp.inputs[0]); sn = nt.nodes.new("ShaderNodeVectorMath"); sn.operation = "FLOOR"; nt.links.new(mp.outputs[0], sn.inputs[0]); nt.links.new(sn.outputs[0], wv.inputs[0])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = "CONSTANT"; rp.color_ramp.elements[0].color = (*hexc("#1b3f8f"), 1); rp.color_ramp.elements[1].position = .46; rp.color_ramp.elements[1].color = (*hexc("#f3e2bd"), 1)
    nt.links.new(wv.outputs[0], rp.inputs[0]); nt.links.new(rp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"]); c.materials.append(m)
    a = Actor(key, e=state.hidden(link(D.objects.new(key, c), RIG)), centre=pts[0], port=pts[0])
    return a


MADE = {}
MAKERS = dict(drum=drum, loop=loop, clock=clock)
def get(name):
    """"stage" is the disc; the rest stand on it. "tape" is in rig units."""
    if name not in MADE: MADE[name] = Stage() if name == "stage" else tape() if name == "tape" else MAKERS[name](get("stage"))
    return MADE[name]
