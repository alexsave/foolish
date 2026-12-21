"""The town stage of B15 to B17 and the fake-consistency props (STORYBOARD_BOTS M21, M23, "The town stage"). Owner: BP-H. API: handoff/BP-H-api.md.

    T = fake.stage(kit, old=False)      # in build(): places every part of the town stage table; old=True adds B16's baton, padlock, notebook spot
    T.rest(t)                           # in pose(), after kit.stage(): every part at rest; then pose the parts you move
    T.shells[3], T.shells[2], T.shells[4]   Madrid, Seoul, Vienna (turn.Shell); T.seat_of(i) is the plinth centre of shell i
    T.table (gametable.Table), T.crate (turn.Crate), T.rail (turn.Rail), T.meter (turn.Meter, on the doll's back), T.key (turn.Key)
    T.token (Token), T.sand (turn.Sand), T.frost (Frost), T.horn (turn.PostHorn), T.seed (the gold kernel doll), T.drum, T.dial, T.bells, T.cron
    T.drawer(i, x)                      # drum drawer i (0 "games", 1 "game_decks", 2 "player_hands", 3 "bot_hands") slides out by x
    T.drawer_at(i, x)                   # the point in front of drawer i, in rig units

    Token(kit)    .take(p, u) flies from its hook to point p (the doll's neck) in u; .home(u) flies back; .timer(v) turns the spring hand (0 to 25)
    Baton(), PaperLock(): .tear(u), Kite(key, flag=None): .fly(u, a, b, h) .grey(u), RowCard(key, tags): .show(tag, unfold), Frost(doll): .set(alpha)
    fly(u, a, b, h): a point on an arc from a to b with height h over the higher end.

The game drawer is the drum's own drawer "games" (kit/town.py Drum), so the drawer and the dial never meet; the five drawers of B16 are the
four drum drawers and the log house "game_logs". rows.Drawer (M22, BP-I) is not needed for B15 and B16."""
import math

import bpy
from mathutils import Euler, Vector

from . import gametable, mats, state, turn
from .actor import Actor, in_rig
from .ease import cl, sm
from .mats import BRASS, CREAM, GOLD, INK, hexc, mat
from .mesh import ball, box, empty, lathe, letter, obj, ring, text
from .town import on_wall
from .transformer import tube_mesh

LIFT = .003
PAPER = mat("fake paper", hexc("#EFE3C2"), 0, .9)
TABLE_XY = (-2.20, 1.40)
SHELL_R = 1.15
SEATS = {3: 1, 2: 2, 4: 3}          # city doll -> seat of the bots' table (seat 0, toward -y, is phone A's player)


def fly(u, a, b, h=.6):
    """A point on an arc from a to b; h is the height of the arc over the higher end."""
    a, b = Vector(a), Vector(b); u = cl(u); p = a.lerp(b, u); p.z += 4 * h * u * (1 - u) + 0 * max(a.z, b.z); return p


# ---------------------------------------------------------------- the lease token
class Token(Actor):
    """A brass disc of radius 0.05 and 0.012 thick with a short chain and a spring timer dial (one hand, the digits 25)."""
    def __init__(self, home, normal_yaw):
        super().__init__("lease token", home, (0, 0, 0))
        self.home_p = Vector(home); self.yaw = normal_yaw
        self.disc = empty("token disc", self.e); self.disc.rotation_euler = (math.pi / 2, 0, 0)
        lathe("token", [(1e-4, -.006), (.05, -.006), (.05, .006), (1e-4, .006)], self.disc, [BRASS], (0, 0, 0), 32)
        lathe("token dial", [(1e-4, 0), (.03, 0), (.03, .001), (1e-4, .001)], self.disc, [CREAM], (0, 0, .006 + LIFT / 2), 24)
        text("25", .014, self.disc, INK, (0, .016, .0075 + LIFT / 2), (0, 0, 0), depth=.0008)
        self.hand = empty("token hand", self.disc); self.hand.location = (0, 0, .0085)
        box("token hand bar", .003, .024, .001, self.hand, mats.RED, (0, .011, 0), 0)
        ring("token chain", .012, .003, self.e, GOLD, (0, 0, .062), (math.pi / 2, 0, 0), 12)

    def at(self, p, spin=0.0):
        self.put(Vector(p), (0, 0, self.yaw + spin))

    def take(self, p, u): self.at(fly(sm(u), self.home_p, p, .25), math.tau * sm(u))
    def home(self, u, frm): self.at(fly(sm(u), frm, self.home_p, .25), -math.tau * sm(u))
    def timer(self, v): self.hand.rotation_euler = (0, 0, -cl(v / 25) * math.tau * .9)


# ---------------------------------------------------------------- B16 paper things
class Baton(Actor):
    """A relay baton of card: a paper tube 0.22 x radius 0.02 with the label "bot_locks"."""
    def __init__(self, key="paper baton"):
        super().__init__(key, (0, 0, 0))
        self.tube = empty("baton tube", self.e); self.tube.rotation_euler = (0, math.pi / 2, 0)
        lathe("baton", [(1e-4, -.11), (.02, -.11), (.02, .11), (1e-4, .11)], self.tube, [PAPER], (0, 0, 0), 20)
        text("bot_locks", .022, self.e, INK, (0, -.0205, 0), (math.pi / 2, 0, 0), depth=.0005)


class PaperLock(Actor):
    """A padlock cut from card, 0.30 x 0.26, a shackle arc of radius 0.10 and "game_locks" in pencil, on a string. .tear(u) splits it on a zigzag."""
    def __init__(self, key="paper padlock", loc=(3.05, 1.45, 1.35)):
        super().__init__(key, loc, (0, 0, -.3))
        e = self.e; self.halves = []
        box("lock string", .003, .003, .30, e, INK, (0, 0, -.30), 0)
        for s in (-1, 1):
            h = empty(f"lock half {s}", e); h.location = (0, 0, -.30); self.halves.append(h)
            box("lock body", .15, .004, .26, h, PAPER, (s * .075, 0, -.42), .0)
            # each half has its own half of the shackle (a closed lock is one arc): two full rings in one place share every face (G10, 14 s)
            q = [(s * (.10 * math.sin(a) + .003), 0, -.16 + .10 * math.cos(a)) for a in [k * math.pi / 12 for k in range(13)]]
            obj("lock shackle", tube_mesh("lock shackle", q, .008, 8), h, [PAPER])
        text("game_locks", .035, e, INK, (0, -.004, -.60), (math.pi / 2, 0, 0), depth=.0005)
        self.word = e.children[-1]

    def tear(self, u, swing=0.0):
        self.e.rotation_euler = (0, math.radians(10) * swing, 0)
        for s, h in zip((-1, 1), self.halves):
            f = sm(u); h.location = (s * .08 * f, 0, -.30 - .9 * f * f); h.rotation_euler = (0, s * .8 * f, s * .5 * f)
        state.vis(self.word, u < .05)


# ---------------------------------------------------------------- the push kite
class Kite(Actor):
    """A paper diamond 0.16 x 0.22 with a tail of three bows and a mini board; flag: the version digits on a brass tag at its tip."""
    def __init__(self, key, flag=None):
        super().__init__(key, (0, 0, 0))
        e = self.e; me = bpy.data.meshes.new(key)
        me.from_pydata([(0, 0, .11), (.08, 0, 0), (0, 0, -.11), (-.08, 0, 0), (0, .004, .11), (.08, .004, 0), (0, .004, -.11), (-.08, .004, 0)], [],
                       [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
        self.paper = mat(key + " paper", hexc("#EFE3C2"), 0, .85); obj(key + " sail", me, e, [self.paper])
        lathe(key + " board", [(1e-4, 0), (.05, 0), (.05, .002), (1e-4, .002)], e, [mats.FELT], (0, -.002, 0), 24).rotation_euler = (math.pi / 2, 0, 0)
        for i in range(3): box(key + " bow", .03, .004, .012, e, mats.RED, (0, 0, -.15 - i * .05), 0)
        box(key + " tail", .003, .003, .16, e, INK, (0, .001, -.27), 0)
        if flag:
            f = empty(key + " flag", e); f.location = (0, 0, .13)
            box(key + " tag", .07, .006, .04, f, BRASS, (0, 0, 0), .002); text(flag, .03, f, INK, (0, -.004, .02), depth=.0008)

    def fly(self, u, a, b, h=.8):
        p = fly(sm(u), a, b, h); q = fly(sm(min(1, u + .02)), a, b, h); d = q - p
        self.put(p, (0, 0, math.atan2(d.x, -d.y) if d.length > 1e-6 else 0))

    def grey(self, u):
        c = Vector(hexc("#EFE3C2")[:3]).lerp(Vector((.45, .45, .45)), cl(u))
        self.paper.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*c, 1)


# ---------------------------------------------------------------- the row card
class RowCard(Actor):
    """A cream card 0.26 x 0.12 that unfolds into a mini board, a log strip with 9 punched marks and a brass version tag."""
    def __init__(self, key, tags=("42",)):
        super().__init__(key, (0, 0, 0))
        e = self.e; e.rotation_mode = "XYZ"
        self.card = empty(key + " card", e); box(key + " paper", .26, .004, .12, self.card, PAPER, (0, 0, -.06), .001)
        self.board = empty(key + " board", e)
        lathe(key + " felt", [(1e-4, 0), (.05, 0), (.05, .003), (1e-4, .003)], self.board, [mats.FELT], (0, 0, 0), 24).rotation_euler = (math.pi / 2, 0, 0)
        for i in range(3): box(key + " micro", .018, .002, .026, self.board, CREAM, ((i - 1) * .022, -.004, -.013), 0)
        self.log = empty(key + " log", e); box(key + " strip", .20, .002, .02, self.log, CREAM, (0, 0, -.01), 0)
        for i in range(9): box(key + " hole", .008, .002, .008, self.log, INK, (-.088 + i * .022, -.0015, -.004), 0)
        self.tag = empty(key + " tag", e); box(key + " tagb", .07, .006, .04, self.tag, BRASS, (0, 0, -.02), .002)
        self.tags = {s: text(s, .03, self.tag, INK, (0, -.004, 0), depth=.0008) for s in tags}

    def show(self, tag=None, unfold=0.0):
        u = sm(unfold)
        state.vis(self.card, u < .5)
        for o, p in ((self.board, (0, 0, .09)), (self.log, (0, 0, -.02)), (self.tag, (.16, 0, .09))):
            o.location = Vector(p) * u; o.scale = (max(u, 2e-3),) * 3; state.vis(o, u >= .5)
        for s, o in self.tags.items(): state.vis(o, s == tag and u >= .5)


# ---------------------------------------------------------------- frost
class Frost:
    """A white rough skin of the function doll at 1.01 of its size; .set(alpha) from 0.8 to 0 as the cold start ends."""
    def __init__(self, doll):
        self.m = mat("frost", (.92, .95, 1), 0, .9); self.m.surface_render_method = "BLENDED"
        self.a = mats.dial(self.m, "Alpha"); self.parts = []
        S = Vector((1.012, 1.012, 1.006))
        for part in (doll.bot, doll.top):
            me = part.data; c = me.copy()                                         # the mesh of the doll itself: the skin follows the pawn shape; c.materials.clear(); c.materials.append(self.m)
            o = obj("frost " + part.name, c, part); o.scale = S; self.parts.append(o)
            # The skin grows about the height p0 in the middle of the widest gap between two vertex heights of the part: no vertex lies at p0, so
            # each flat face of the skin moves off the face of the doll under it (the middle of the part can be a seam face: d3 at 6.55 s, G10).
            z = sorted({round(v.co.z, 6) for v in me.vertices}); lo = z[0]
            p0 = max(((b - a, (a + b) / 2) for a, b in zip(z, z[1:])), default=(0, lo))[1]
            o.location = (0, 0, p0 * (1 - S.z))
            if part is doll.bot: o.location.z += (S.z - 1) * (p0 - lo) + .004     # the foot of the skin stands .004 inside the foot of the doll (G10)
        self.set(0.0)

    def set(self, alpha):
        self.a.default_value = cl(alpha)
        for o in self.parts: state.vis(o, alpha > .01)


# ---------------------------------------------------------------- the stage
class TownStage:
    def __init__(self, kit, old=False):
        self.kit = kit; self.old = old
        T = kit.town
        self.kong = T("kong"); self.kong.loc = Vector((-1.90, -1.27, 0)); self.kong.rot = Euler((0, 0, math.radians(-56)))     # on the line from phone A to the doll, clear of camera TF
        self.drum = T("postgres"); self.dial = T("dial"); self.bells = T("realtime"); self.bells2 = T("bells"); self.cron = T("cron")
        self.logs = T("game_logs")
        self.phones = {w: kit.phone(w) for w in "AB"}
        self.table = gametable.Table("bots table", TABLE_XY, r=.60, seats=4)
        self.shells = {i: turn.shell(i) for i in SEATS}
        self.crate = turn.Crate("bots.wasm", (-.95, -.55, 0))
        self.rail = turn.rail(kit)
        d = kit.doll(3)
        self.meter = turn.Meter("cpu meter", (0, .675, 1.75), parent=d.top)     # the clips clear the head and its frost (G10)
        self.key = turn.Key("wind key", (0, .80, 1.20), parent=d.top)
        self.frost = Frost(d)
        self.horn = turn.PostHorn("post horn", (self.cron.loc.x + .20, self.cron.loc.y - .05, 1.05))
        self.sand = turn.Sand("sand timer", (.95, -.75, 0))
        self.seed = kit.seed()
        a0 = self.drum.slots[0][0]
        self.token = Token(self.drum.loc + Vector(on_wall(.70, a0 - .30, .55)), a0 - .30)
        if old:
            self.baton = Baton(); self.lock = PaperLock()
            self.peg = Actor("baton peg", (2.40, 2.30, 0), (0, 0, .9)); box("peg post", .04, .04, .90, self.peg.e, mats.WOOD, (0, 0, LIFT), .006)
            box("peg arm", .04, .16, .03, self.peg.e, mats.WOOD, (0, -.08, .86), .006)

    def seat_of(self, i):
        p = self.table.a.loc + self.table.local(SEATS[i], SHELL_R); return Vector((p.x, p.y, 0))

    def drawer(self, i, x): self.drum.drawer(i, x)
    def drawer_at(self, i, x=1.0): return self.drum.drawer_at(i, x)

    def rest(self, t, cron=True):
        for a in (self.kong, self.drum, self.dial, self.bells, self.bells2, self.logs): a.put()
        state.vis(self.bells.bell, False); state.vis(self.bells.rope, False)
        self.cron.put(show=cron); self.horn.put(show=cron)
        for p in self.phones.values(): p.put(); p.show()
        self.table.put()
        for i, s in self.shells.items():
            p = self.seat_of(i); c = self.table.a.loc; yaw = math.degrees(math.atan2(-(c.x - p.x), (c.y - p.y)))
            s.put(p, yaw); s.light(0.0)
        self.crate.put(); self.crate.open(0.0); self.rail.pose(t, []); self.meter.put(); self.meter.fill(0.0)
        self.key.put(); self.key.turn(0); self.frost.set(0.0); self.sand.put(show=False)
        self.token.at(self.token.home_p); self.token.timer(0)
        self.seed.put(self.crate.loc + Vector((-.25, 0, .196)), (0, math.pi / 2, 0))
        for i in range(4): self.drawer(i, 0.0)
        if self.old: self.peg.put(); self.baton.put(Vector((2.40, 2.22, .93)), (0, 0, 0)); self.lock.put(); self.lock.tear(0.0)


def stage(kit, old=False): return TownStage(kit, old)
