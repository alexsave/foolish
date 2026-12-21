"""B19 Smaller and faster (STORYBOARD_BOTS.md lines 1423-1460, BP-J2).

A time rail from June to December 2026 with nine stops. At each stop a toy shows one commit: a wooden block shrinks
(a size, with a ghost of the old size) or a clock with two arcs shows the time before and after. The camera glides along the rail.
Warsaw walks beside the camera from stop 0 to stop 5, St. Petersburg from stop 4 to stop 8.

The city dolls are kit/citydolls.py without plinths, the humans gametable.Plain, the C kernel props.Seed.
Until WP0's story.py has the row B19, _row() gives the times, the camera keys and the words of the storyboard and WP0a.
All numbers on screen come from facts.py by id; the words come from the row."""
import importlib
import math
import re
import sys
import types
from types import SimpleNamespace as NS

from mathutils import Vector

ID = "B19"


def _story_or_stub():
    """story.py, or an empty stand-in while WP0 rewrites it and it does not import."""
    try: return importlib.import_module("story")
    except Exception:
        m = types.ModuleType("story"); m.SCENES = []; sys.modules["story"] = m; return m


_story = _story_or_stub()
import facts  # noqa: E402

F = facts.F
_REF = re.compile(r"\{(BF[\w.]+?)(:n)?\}")
def say(s): return _REF.sub(lambda m: F[m.group(1)].num if m.group(2) else F[m.group(1)].text, s)


# ------------------------------------------------------------------ the stand-in row (STORYBOARD 1423-1460, WP0a)
LEN = 44.0
S = [4.0, 8.5, 13.0, 18.0, 23.0, 28.0, 32.0, 36.0, 40.5]      # the start of the row of each stop
TRAVEL = (.4, .6)                                             # the camera leaves the stop before this much before the row, and arrives this much after it
WIDE = (0, 30, 12.0, (0, .4, .4), 30)


CLOSE = {2: (0, 46, 3.1, (-2.95, 1.05, .30), 36), 8: (0, 30, 3.9, (-5.80 + 1.45 * 8 + .25, .55, .45), 36)}   # the race of stop 2 is the Monte Carlo stop: the camera goes nearer


def stop_key(i):
    return CLOSE.get(i, (0, 30, 3.9, (-5.80 + 1.45 * i, .55, .45), 36))      # closer than the storyboard (5.4): the signs must read


def _keys():
    k = [(0.0, *WIDE), (2.4, *WIDE), (S[0], *stop_key(0))]
    for i in range(1, 9): k += [(S[i] - TRAVEL[0], *stop_key(i - 1)), (S[i] + TRAVEL[1], *stop_key(i))]
    return k + [(LEN, *stop_key(8))]


def _text(zone, t0, t1, s, label=None): return NS(zone=zone, t0=t0, t1=t1, text=say(s), label=label, roll=None, colour=None)


# The words of the signs on the toys (story.py will hold them; the same sources).
SIGN_OBJ = {"book": "sign 0", "clock1": "sign 1", "clock2": "sign 2", "mem": "sign 3", "dl": "sign 3b", "pages": "sign 3c", "cabinet": "sign 4",
            "clock4": "sign 4b", "leaf": "sign 5", "clock5": "sign 5b", "crate": "sign 6", "anim": "sign 8"}
SIGN_T = {}
KEYS = []
SIGN = {
    "book": "{BF160}",
    "clock1": "{BF161.times}",
    "clock2": "{BF163.before:n} to {BF163.after} for a decision",
    "mem": "{BF164.before} to {BF164.after}",
    "dl": "{BF165.a} to {BF165.b} to {BF165.c}",
    "pages": "{BF166.before:n} to {BF166.after}",
    "cabinet": "{BF167.a} to {BF167.b} to {BF167.b2} to {BF167.c}",
    "clock4": "{BF167.faster} faster; the same results in {BF167.games}",
    "leaf": "{BF168.size}",
    "clock5": "{BF168.before} to {BF168.after}",
    "crate": "{BF169}",
    "ts": "TypeScript",
    "kernel": "the C kernel",
    "anim": "animations at {BF172.share} of their time",
}


def _row():
    T = [_text("TITLE", 0.4, 3.8, "Smaller and faster"),
         _text("CAP", 0.4, 3.8, "June to December 2026. Each stop is one commit."),
         _text("CAP", 4.2, 8.3, "A world keeps only the log lines that a play-out reads."),
         _text("CAP", 8.7, 12.8, "A play-out's state becomes {BF161.bytes} of bits."),
         _text("CAP", 13.2, 17.8, "A race with a clear leader stops early."),
         _text("NUM1", 14.2, 17.8, "{BF162.before:n} to {BF162.after:n}", "worlds, about, on a clear lead"),
         _text("CAP", 18.2, 22.8, "The bot module for the browser loses memory and download size."),
         _text("CAP", 23.2, 27.8, "The solver's table of seen positions shrinks {BF167.ratio}."),
         _text("CAP", 28.2, 31.8, "A small book of solved ends answers at once."),
         _text("CAP", 32.2, 35.8, "The bots now live in C only. The TypeScript copy is deleted."),
         _text("CAP", 36.2, 40.3, "A game whose seats read no notebook holds none."),
         _text("NUM2", 37.2, 40.3, "{BF171.before:n} to {BF171.after:n}", "bytes for a game in RAM"),
         _text("CAP", 40.7, 43.6, "A table of bots alone now plays at bot speed.")]
    see = [NS(t=S[i] + 2.5, obj=f"post {i}") for i in range(9)]
    return NS(id=ID, title="Smaller and faster", k=None, t0=393.0, len=LEN, start=("black",), end=("black",), keys=_keys(), texts=T, plates=[],
              hops=[], demo=[], hero=None, studs={}, marks={}, see=see, sounds=[], air="machine blue", doll=None)


def _has_row():
    return any(getattr(s, "id", None) == ID for s in getattr(_story, "SCENES", []))


if not _has_row(): ROW = _row()


def _kit_module(name):
    try: return importlib.import_module("kit." + name)
    except ModuleNotFoundError as e:
        if e.name != "kit." + name: raise
        return None


# ------------------------------------------------------------------ the layout
TOY_Y = 1.00            # the middle of the toys, behind the rail (y 0.40)
WALK_Y = 1.85           # the walking dolls, behind the toys
WARSAW, PETERSBURG = 5, 6
TABLE8 = [0, 2, 5, 7]   # Miami, Seoul, Warsaw, Moscow at the table of stop 8
HANDS = [["9H", "QS", "7D", "TC"], ["6S", "JH", "8D", "KC"], ["AS", "7C", "9D", "QH"], ["8H", "TS", "6D", "JC"]]


TS = .5                 # the race track of stop 2 at 50% (sheet M14)
CRATE_S = .7            # the crate of stop 6 at 70%
PAPER_S = .6            # its paper sheets at 60%
KERNEL_H = .42          # the gold kernel doll
CT_DX = .60             # the card table of stop 8 stands right of the post, so that the post plate does not cover it


def X(i): return -5.80 + 1.45 * i


def target_x(t):
    """The x of the camera target at time t (the same path as the keys), for the walking dolls and the spot light."""
    return kit.keyed(t, KEYS)[3].x


class Stage:
    pass


# ------------------------------------------------------------------ the dolls (kit/citydolls.py, kit/gametable.py, kit/props.py)
DOLL_H = 2.20           # the height of a city doll at scale 1 (citydolls.make)


class _Doll:
    """A city doll without its plinth, h high, with the put() of this scene."""
    def __init__(self, i, h):
        from kit import citydolls
        # make(i, plinth=False) fails in _drop_base now (self.swing reads removed objects): the doll keeps its plinth, and put() hides the base
        # and sinks the unit by the plinth height. When the kit is fixed: plinth=False, and remove self.sink and the vis(base) line.
        self.d = citydolls.make(i, h / DOLL_H, plinth=True)
        self.e = self.d.unit; self.sink = (citydolls.PH + citydolls.LIFT) * self.d.scale

    def put(self, xy, yaw, bob=0.0, t=None, bow_t0=None, show=True):
        """yaw 0 looks at -y (the camera). With t, the idle of the sheet; with bow_t0, the bow of the sheet from that time."""
        d = self.d; d.set((xy[0], xy[1], -self.sink), yaw, show=show)
        kit.vis(d.base, False)
        if bob: d.add(z=bob / d.scale)
        if t is not None: d.idle(t, .5)
        if bow_t0 is not None and t is not None: d.bow(t, bow_t0)


def _city(i, h): return _Doll(i, h)


def _yaw_to(frm, to):
    """The yaw that turns a doll at frm to look at to (yaw 0 looks at -y)."""
    return math.atan2(to[0] - frm[0], -(to[1] - frm[1]))


# ------------------------------------------------------------------ build
def build(k):
    global kit, T, St
    kit = k; St = Stage(); m = kit.mats
    from kit import fusion, solver, timeline, worlds
    from kit import shelf as shelfkit
    T = timeline; St.W = worlds
    LIFT = T.LIFT

    # ---- the rail
    global S, SIGN_T
    kit.own_plates("post", "sign")             # the posts and the signs carry their words themselves (timeline.py), from the plates of the row
    PL = {p.obj: p for p in kit.s.plates}
    S = list(kit.s.marks.get("stops", S))
    global KEYS
    # The row's keys at dist 5.4 leave the signs too small to read: the same times, nearer (the change for story.py is in the report).
    KEYS = []
    for k_ in kit.s.keys:
        t_, az, el, dist, tg, mm = tuple(k_)
        if dist < 10: i = min(range(9), key=lambda j: abs(X(j) - tg[0])); KEYS.append((t_, *stop_key(i)))
        else: KEYS.append((t_, az, el, dist, tg, mm))
    stops = []
    hashes = {3: [F["BF165.commit"].value, F["BF166.commit"].value], 4: [F["BF167.commit2"].value]}
    for i, (fid, date, h) in enumerate(facts.STOPS):
        p = PL.get(f"post {i}")
        stops.append(tuple(p.text.split(", ", 1)) if p else (date, ", ".join([h] + hashes.get(i, []))))
    St.rail = T.Rail(stops, [("June", 0, 1), ("July", 2, 5), ("September", 6, 6), ("November", 7, 7), ("December", 8, 8)])
    for i, p in enumerate(St.rail.posts): kit.name(f"post {i}", p)
    sign = {k_: PL[o].text if o in PL else say(SIGN[k_]) for k_, o in SIGN_OBJ.items()}
    sign["ts"] = say(SIGN["ts"])
    SIGN_T = {k_: PL[o].t if o in PL else S[int(o[5])] + 1.0 for k_, o in SIGN_OBJ.items()}

    # ---- stop 0: a toy world on a thick log book; the book shrinks
    x = X(0) + .42
    St.book = T.Block([F["BF160"].value, 1], (x, TOY_Y), dims=(.40, .30, .32), mode="z", look="book", sign=sign["book"], sign_size=.08)
    St.w0 = worlds.World(4, "world 0", HANDS)
    St.m0 = kit.ball("marble 0", .012, St.w0.e, m.STEEL)

    # ---- stop 1: a toy world on a plinth folds into a brass plate of bits; four marbles run where one ran
    x = X(1) - .40
    St.plinth = kit.actor("bit plinth", (x, TOY_Y, LIFT))
    kit.box("bit plinth wood", .50, .36, .10, St.plinth.e, m.WOOD, (0, 0, 0), .01)
    St.w1 = worlds.World(4, "world 1", HANDS, parent=St.plinth.e)
    St.m1 = kit.ball("marble 1", .012, St.w1.e, m.STEEL)
    St.bits = kit.empty("bit plate", St.plinth.e); St.bits.location = (0, 0, .10 + LIFT)
    kit.box("bit plate brass", .30, .195, .012, St.bits, m.BRASS, (0, 0, 0), .003)
    for r_ in range(5):
        for c_ in range(8):
            kit.lathe(f"bit hole {r_} {c_}", [(1e-4, .012 + LIFT), (.011, .012 + LIFT), (.011, .012 + LIFT + .001), (1e-4, .012 + LIFT + .001)], St.bits, [m.INK],
                      (-.1225 + .035 * c_, -.07 + .035 * r_, 0), n=12, smooth=False)
    St.oval = kit.ring("bit groove", .19, .007, St.plinth.e, m.DARKG, (0, 0, .10 + LIFT)); St.oval.scale = (1, .145 / .19, 1)
    St.m4 = [kit.ball(f"bit marble {j}", .010, St.plinth.e, m.STEEL) for j in range(4)]
    St.clk1 = T.Clock2(F["BF161.times"].value, 1, (X(1) + .42, TOY_Y - .05), sign=sign["clock1"], sign_size=.07)

    # ---- stop 2: a race with a clear leader stops early: three lanes, a rail of 18 tiny worlds, a flag
    St.track = fusion.Track("quiet", 3, (X(2) - .15, TOY_Y + .05, .30), fusion.WORDS)
    St.track.e.scale = (TS, TS, TS); St.track.e.location.z = .30 * TS
    St.wrail = kit.actor("world rail", (X(2) - .15, TOY_Y + .38, 0))
    for sx in (-.74, .74): kit.box(f"world rail leg{sx}", .03, .03, .50, St.wrail.e, m.WOOD, (sx, .10, LIFT), .005)
    St.board = kit.empty("world rail tilt", St.wrail.e); St.board.location = (0, 0, .42); St.board.rotation_euler = (math.radians(35), 0, 0)   # it leans to the camera, as the world rail of B07
    kit.box("world rail board", 1.56, .34, .02, St.board, m.WOOD, (0, .0, -.02), .004)
    St.tiny, St.lamps, St.wmats = [], [], []
    St.darkw = m.mat("dark world", m.hexc("#2A2C31"), 0, .7)
    lit = m.mat("tiny lamp on", (0, 0, 0), emit=(1, .66, .2), es=6); dark = m.mat("tiny lamp off", (.03, .03, .035), 0, .4)
    St.lamp_m = (lit, dark)
    for j in range(18):                         # two rows of nine; world 1 is the first of the far row
        c, r_ = j % 9, j // 9
        w = worlds.World(4, f"tiny world {j}", HANDS, parent=St.board)
        St.tiny.append(w)
        for o in [w.e] + list(w.e.children_recursive):         # a world that no play-out reaches stays dark: its materials swap to DARKW
            if o.type != "MESH": continue
            for sl in o.material_slots:
                St.wmats.append((j, sl, sl.material)); sl.link = "OBJECT"
        St.lamps.append(kit.ball(f"tiny lamp {j}", .010, St.board, dark, (-.68 + c * .17 + .075, .07 - r_ * .16 - .05, .010 + LIFT)))
    fx = X(2) - .15 + TS * 1.42
    St.flag = kit.actor("flag", (fx, TOY_Y + .05 - TS * .45 - .05, LIFT))
    kit.lathe("flag pole", [(.008, 0), (.008, .36), (1e-4, .37)], St.flag.e, [m.BRASS], n=10)
    St.flag_h = kit.empty("flag hinge", St.flag.e); St.flag_h.location = (0, 0, .35)
    kit.box("flag cloth", .15, .005, .10, St.flag_h, m.RED, (.075, 0, -.10), .002)
    St.clk2 = T.Clock2(F["BF163.before"].value, F["BF163.after"].value, (X(2) + .88, TOY_Y - .20), r=.22, post=.50, sign=sign["clock2"], sign_size=.06)

    # ---- stop 3: memory, download, pages
    St.mem = T.Block([F["BF164.before"].value, F["BF164.after"].value], (X(3) - .45, TOY_Y), dims=(.40, .40, .40), sign=sign["mem"], sign_size=.07)
    St.dl = T.Block([F["BF165.a"].value, F["BF165.b"].value, F["BF165.c"].value], (X(3) + .12, TOY_Y + .15), dims=(.40, .40, .40), sign=sign["dl"], sign_size=.06)
    St.dl.sign[0].location.y -= .12; St.dl.sign[0].location.z = .0
    St.pages = kit.actor("pages", (X(3) + .60, TOY_Y - .10, LIFT))
    St.tiles = []
    for j in range(F["BF166.before"].value):
        St.tiles.append(kit.box(f"page tile {j}", .16, .12, .005, St.pages.e, m.CREAM if j % 2 else m.mat("tile2", m.hexc("#E7D3A6"), 0, .5), (0, 0, j * (.005 + LIFT)), .001))
    St.pages_sign = T._sign(St.pages.e, sign["pages"], .06, (0, -.20, 0), .45, "pages_sign")

    # ---- stop 4: the solver's table, a cabinet of drawers, shrinks in three steps; the double clock; a clock
    cabinet = [F["BF167.a"].value * 1024, F["BF167.b"].value, F["BF167.b2"].value, F["BF167.c"].value]
    St.cabinet = T.Block(cabinet, (X(4) - .42, TOY_Y), dims=(.50, .40, 1.0), look=("drawers", 4, 8), sign=sign["cabinet"], sign_size=.06)
    St.clk4 = T.Clock2(100, 100 - F["BF167.faster"].value, (X(4) + .30, TOY_Y - .15), sign=sign["clock4"], sign_size=.055)
    St.clk4.sign[0].location.y -= .08
    St.dclock = solver.Clock(loc=(X(4) + .80, TOY_Y + .25, 0), size=1.5)
    for o in St.dclock.e.children_recursive:      # solver.Clock's top sinks 2 mm into the case (G10): lift it 3 mm over it (patch: handoff/patches/solver_clock_top.patch)
        if o.name.endswith(" top") and o.type == "MESH": o.location.z += .005
    # ---- stop 5: a small book of solved ends lands on the double clock
    St.leaf = kit.actor("leaf book", (X(4) + .80, TOY_Y + .25, .27 + LIFT))
    kit.box("leaf cover", .12, .09, .03, St.leaf.e, m.LEATHER, (0, 0, 0), .004)
    kit.box("leaf pages", .115, .08, .022, St.leaf.e, m.mat("leaf paper", m.hexc("#F1E6CC"), 0, .7), (.004, 0, .004), .002)
    St.leaf_sign = T._sign(kit.empty("leaf sign root", kit.RIG), sign["leaf"], .07, (X(4) + .80, TOY_Y - .05, 0), .45, "leaf_sign")
    St.clk5 = T.Clock2(F["BF168.before"].value, F["BF168.after"].value, (X(5) + .42, TOY_Y - .05), sign=sign["clock5"], sign_size=.07)

    # ---- stop 6: the TypeScript shelf tips; 40 sheets fall into the crate; the gold kernel doll
    St.ts = kit.actor("ts shelf", (X(6) - .45, TOY_Y + .05, 0))
    for sx in (-.20, .20): kit.box(f"ts leg{sx}", .03, .03, .50, St.ts.e, m.WOOD, (sx, 0, LIFT), .005)
    St.ts_tip = kit.empty("ts tip", St.ts.e); St.ts_tip.location = (.25, 0, .50 + LIFT)        # it tips on its right edge
    kit.box("ts board", .50, .26, .025, St.ts_tip, m.WOOD, (-.25, 0, 0), .004)
    tsp = kit.empty("ts stencil", St.ts_tip); tsp.location = (-.25, -.135, -.012); tsp.rotation_euler = (math.pi / 2, 0, 0)
    kit.box("ts stencil plate", .36, .07, .006, tsp, m.CREAM, (0, 0, -.006), .002)
    kit.text(sign["ts"], .045, tsp, m.INK, (0, 0, .002), rot=(0, 0, 0), depth=.002)
    St.crate = shelfkit.Crate("b19 crate", (X(6) + .45, TOY_Y + .05, 0), [sign["crate"]])
    St.paper_root = kit.empty("paper root", kit.RIG); St.paper_root.scale = (PAPER_S,) * 3
    St.papers = shelfkit.Papers(kit.rng("B19.paper"), 40, parent=St.paper_root)
    from kit import props
    St.kernel = props.Seed("kernel doll"); St.kernel.e.scale = (KERNEL_H / .5,) * 3       # the C kernel: the gold doll with a raised C
    # props.Seed's waist ring cuts into the medal ring and its neck ring into the face ring (G10): this scene leaves those two rings off
    St.kernel_off = [o for o in St.kernel.e.children_recursive if o.name.split(".")[0] in ("seedr", "seedn")]

    # ---- stop 7: a brass game table; under it the bytes of a game; the notebook slides out of them
    St.gt = kit.actor("game table", (X(7) + .45, TOY_Y + .10, 0))
    kit.lathe("gt leg", [(.10, 0), (.10, .02), (.04, .04), (.03, .24), (1e-4, .24)], St.gt.e, [m.BRASS], n=24)
    kit.lathe("gt top", [(1e-4, .24 + LIFT), (.22, .24 + LIFT), (.22, .27), (1e-4, .27)], St.gt.e, [m.BRASS], n=48)
    kit.lathe("gt felt", [(1e-4, .27 + LIFT), (.20, .27 + LIFT), (.20, .274), (1e-4, .274)], St.gt.e, [m.FELT], n=48)
    from kit import gametable
    St.humans = [gametable.Plain(f"human {j}", p_, h=.30) for j, p_ in enumerate(("cream", "greyblue"))]
    St.game = T.Block([F["BF171.before"].value, F["BF171.after"].value], (X(7) - .20, TOY_Y + .05), dims=(.48, .42, .48))
    nbm = _kit_module("notebook")
    St.nb = nbm.Notebook(4, key="notebook", loc=(X(7) - .40, TOY_Y, .2), stand=False) if nbm else None
    if St.nb: St.nb.e.scale = (.45, .45, .45)

    # ---- stop 8: a card table of four city dolls; cards at a slow pace, then 2.5 times faster
    St.ct = kit.actor("card table", (X(8) + CT_DX, TOY_Y + .30, 0))
    kit.lathe("ct leg", [(.16, 0), (.16, .02), (.06, .05), (.05, .26), (1e-4, .26)], St.ct.e, [m.WOOD], n=24)
    kit.lathe("ct top", [(1e-4, .26 + LIFT), (.50, .26 + LIFT), (.50, .30), (1e-4, .30)], St.ct.e, [m.WOOD], n=64)
    St.ct_felt = kit.lathe("ct felt", [(1e-4, .30 + LIFT), (.46, .30 + LIFT), (.46, .305), (1e-4, .305)], St.ct.e, [m.FELT], n=64)
    St.ct_dolls = [_city(i, .40) for i in TABLE8]
    St.cards = [kit.card(c, f"b19 card {j}") for j, c in enumerate(["7H", "9S", "QD", "6C", "KH", "8D", "JS"])]
    St.anim_sign = T._sign(kit.empty("anim sign root", kit.RIG), sign["anim"], .06, (X(8) - .50, TOY_Y - .42, 0), .45, "anim_sign")


    # ---- the names of the signs (the plates of the row point at them)
    for k_, o in (("book", St.book.sign), ("clock1", St.clk1.sign), ("clock2", St.clk2.sign), ("mem", St.mem.sign), ("dl", St.dl.sign), ("pages", St.pages_sign),
                  ("cabinet", St.cabinet.sign), ("clock4", St.clk4.sign), ("leaf", St.leaf_sign), ("clock5", St.clk5.sign), ("anim", St.anim_sign)):
        kit.name(SIGN_OBJ[k_], o[0])
    kit.name(SIGN_OBJ["crate"], St.crate.stencils[0])

    # ---- the walking dolls
    St.warsaw = _city(WARSAW, .90)
    St.peter = _city(PETERSBURG, .90)


# ------------------------------------------------------------------ pose helpers
def _show(i): return kit.seg(kit.t, S[i] + .2, S[i] + .6)
def _signu(i): return kit.seg(kit.t, S[i] + 1.0, S[i] + 1.4)
def _su(k): return kit.seg(kit.t, SIGN_T[k], SIGN_T[k] + .4)
def _dim(i):
    t = kit.t
    if i == 8: return 1.0
    return kit.lerp(1.0, T.DIM, kit.seg(t, S[i + 1] - TRAVEL[0], S[i + 1] - TRAVEL[0] + .4))


def _sign_pose(sg, u, dim):
    p, w = sg; kit.grow(p, kit.outb(kit.cl(u))); w.dim(dim)


def _marble(w, s, u, place=1):
    return w.marble(u % 1.0, place)


def _walker(d, t, t_from, t_to, dx, look, bow_t0=None):
    """A doll that follows the camera target from t_from to t_to, dx to its side; outside that time it stands. It looks at `look`."""
    tc = min(max(t, t_from), t_to); x = target_x(tc) + dx
    v = (target_x(min(tc + .05, t_to)) - target_x(max(tc - .05, t_from))) / .1 if t_from < t < t_to else 0.0
    walk = min(1.0, abs(v) / .8)
    yaw = kit.lerp(_yaw_to((x, WALK_Y), look), -math.pi / 2 if v > 0 else math.pi / 2, walk)
    d.put((x, WALK_Y), yaw, bob=.02 * walk * abs(math.sin(t * 9)), t=t, bow_t0=bow_t0)
    return x


# ------------------------------------------------------------------ pose
def pose(t):
    kit.stage(t, show=False, past=False, air=getattr(kit.s, "air", None) or "machine blue")
    kit.look(*kit.keyed(t, KEYS))
    LIFT = T.LIFT
    tx = target_x(t)
    St.rail.pose(kit.seg(t, .4, 2.4), kit.seg(t, 1.6, 3.6), spot=None if t < 3.0 else (tx - X(0)) / 1.45, gain=kit.seg(t, 3.0, 3.8))

    # stop 0
    u0 = T.Block.u(t, [SIGN_T["book"]]); St.book.pose(u0, show=_show(0), sign=_su("book"), dim=_dim(0))
    f0 = kit.lerp(1.0, 1 / F["BF160"].value, kit.smer(kit.cl(u0)))
    z0 = LIFT + .32 * f0 + LIFT
    s0 = 1.5 * kit.outb(_show(0))        # 1.5, not the 2.5 of the storyboard: the book under it must show
    St.w0.put((X(0) + .42, TOY_Y, z0), s=s0, show=s0 > 1e-3); St.w0.deal(1.0)
    St.m0.location = St.w0.marble(((t - S[0]) / 1.2) % 1.0, 1); kit.vis(St.m0, s0 > 1e-3)

    # stop 1
    sh1 = _show(1); St.plinth.e.scale = (max(1e-3, kit.outb(sh1)),) * 3; kit.vis(St.plinth.e, sh1 > 1e-3)
    fold = kit.smer(kit.seg(t, S[1] + 1.0, S[1] + 1.6))
    sw = 2.0 * (1 - fold)
    St.w1.put((0, 0, .10 + LIFT), s=max(sw, 1e-3), show=sh1 > 1e-3 and sw > 1e-3); St.w1.deal(1.0)
    St.m1.location = St.w1.marble(((t - S[1]) / 1.2) % 1.0, 2); kit.vis(St.m1, sh1 > 1e-3 and fold < .5)
    kit.grow(St.bits, kit.outb(kit.seg(t, S[1] + 1.3, S[1] + 1.7)))
    kit.grow(St.oval, kit.outb(kit.seg(t, S[1] + 1.3, S[1] + 1.7)))
    St.oval.scale = (St.oval.scale[0], St.oval.scale[0] * .145 / .19, St.oval.scale[2])
    run = t >= S[1] + 1.8
    for j, mb in enumerate(St.m4):
        a = (t - S[1] - 1.8) / 1.2 * math.tau + j * math.tau / 4
        mb.location = (math.sin(a) * .19, -math.cos(a) * .145, .10 + LIFT + .010)
        kit.vis(mb, run)
    St.clk1.pose(t, SIGN_T["clock1"], show=sh1, sign=_su("clock1"), dim=_dim(1))

    # stop 2
    sh2 = _show(2); kit.vis(St.track.e, sh2 > 1e-3); St.track.e.scale = (TS * max(1e-3, kit.outb(sh2)),) * 3
    kit.vis(St.wrail.e, sh2 > 1e-3); St.wrail.e.scale = (max(1e-3, kit.outb(sh2)),) * 3
    tw = [S[2] + .7 + .5 * j for j in range(3)]
    gain = [0.0, 0.0, 0.0]
    for j, w in enumerate(St.tiny):
        c, r_ = j % 9, j // 9; w.put((-.68 + c * .17, .07 - r_ * .16, T.LIFT), s=.36, show=sh2 > 1e-3)
        on = j < 3 and t >= tw[j]
        w.deal(kit.seg(t, tw[j], tw[j] + .4) if j < 3 else 0.0)
        St.lamps[j].data.materials[0] = St.lamp_m[0] if on else St.lamp_m[1]
    for j, sl, mt in St.wmats: sl.material = mt if j < 3 and t >= tw[j] else St.darkw      # the 15 worlds that the early stop saves stay dark
    for j in range(3):
        u = kit.smer(kit.seg(t, tw[j] + .2, tw[j] + .5))
        gain = [g + d * u for g, d in zip(gain, (.62, .14, .08))]
    St.track.run(gain, t, moving=(0, 1, 2) if S[2] + .7 < t < tw[2] + .5 else ())
    fall = kit.outb(kit.seg(t, tw[2] + .6, tw[2] + 1.0))
    kit.vis(St.flag.e, sh2 > 1e-3); St.flag.e.scale = (1.8 * max(1e-3, kit.outb(sh2)),) * 3
    St.flag_h.rotation_euler = (0, math.radians(90) * fall, 0)      # the cloth drops to hang down the pole, over the track and clear of the clock
    St.clk2.pose(t, SIGN_T["clock2"], show=sh2, sign=_su("clock2"), dim=_dim(2))

    # stop 3
    St.mem.pose(T.Block.u(t, [SIGN_T["mem"]]), show=_show(3), sign=_su("mem"), dim=_dim(3))
    St.dl.pose(T.Block.u(t, [SIGN_T["dl"], SIGN_T["dl"] + 1.4]), show=_show(3), sign=_su("dl"), dim=_dim(3))
    sh3 = _show(3); kit.grow(St.pages.e, kit.outb(sh3))
    keep = F["BF166.after"].value
    for j, tile in enumerate(St.tiles):
        if j < keep: continue
        k_ = (j - keep) / (len(St.tiles) - keep)
        u = kit.seg(t, SIGN_T["pages"] + .9 * (1 - k_), SIGN_T["pages"] + .1 + .9 * (1 - k_))       # the top tile goes first; each one shrinks away in place
        tile.scale = (max(1e-3, 1 - u),) * 3; kit.vis(tile, u < 1)
    _sign_pose(St.pages_sign, _su("pages"), _dim(3))

    # stop 4
    St.cabinet.pose(T.Block.u(t, [SIGN_T["cabinet"] + .85 * j for j in range(3)]), show=_show(4), sign=_su("cabinet"), dim=_dim(4))
    St.clk4.pose(t, SIGN_T["clock4"], show=_show(4), sign=_su("clock4"), dim=_dim(4))
    kit.grow(St.dclock.e, kit.outb(_show(4)))
    St.dclock.press(1 if t > S[4] + 2.0 else 0, kit.bump(kit.seg(t, S[4] + 1.6, S[4] + 2.0)))

    # stop 5: the book falls 0.5 s onto the top of the double clock, then a small bounce
    land = SIGN_T["leaf"] - .2
    drop = kit.seg(t, land - .5, land)
    zb = .27 + LIFT + .9 * (1 - drop * drop) + .02 * kit.bump(kit.seg(t, land, land + .2))
    St.leaf.e.location.z = zb; kit.vis(St.leaf.e, t > land - .5)
    _sign_pose(St.leaf_sign, _su("leaf"), _dim(5))
    St.clk5.pose(t, SIGN_T["clock5"], show=_show(5), sign=_su("clock5"), dim=_dim(5))

    # stop 6
    sh6 = _show(6); kit.grow(St.ts.e, kit.outb(sh6)); kit.grow(St.crate.e, CRATE_S * kit.outb(sh6))
    tip = kit.smer(kit.seg(t, S[6] + .3, S[6] + .7))
    St.ts_tip.rotation_euler = (0, math.radians(28) * tip, 0)
    St.crate.lid(kit.smer(kit.seg(t, S[6] + .1, S[6] + .5)))
    St.crate.stencil(0, kit.outb(_su("crate")))
    St.papers.show(sh6 > 1e-3)
    top = Vector((X(6) - .45, TOY_Y + .05, .50 + LIFT + .03))
    for j in range(40):
        t0 = S[6] + .6 + j * .035
        u = kit.seg(t, t0, t0 + .9)
        St.papers.sheet(j, (top + Vector((-.02 * (j % 5), 0, .004 * j))) / PAPER_S, St.crate.mouth(j, 40) / PAPER_S, 1.0 if sh6 > .99 else 0.0, u)
    kx = (X(6) - .40, .10)
    St.kernel.e.location = (*kx, 0); St.kernel.e.rotation_euler = (0, 0, _yaw_to(kx, (X(6), -3))); kit.vis(St.kernel.e, _show(6) > 1e-3)
    for o in St.kernel_off: kit.vis(o, False)

    # stop 7
    sh7 = _show(7); kit.grow(St.gt.e, kit.outb(sh7))
    gx, gy = X(7) + .45, TOY_Y + .10
    for j, h in enumerate(St.humans):
        p = (gx + (-.30 if j == 0 else .30), gy)
        h.put((*p, 0), _yaw_to(p, (gx, gy)), show=sh7 > 1e-3)
    St.game.pose(T.Block.u(t, [S[7] + 1.4]), show=sh7)
    if St.nb:
        u = kit.smer(kit.seg(t, S[7] + .7, S[7] + 1.3))
        St.nb.pose(t, show=u > 0)                       # pose() puts it at its rest place: the slide comes after it
        St.nb.e.location = (X(7) - .20, TOY_Y + .05 - .40 * u, .06); St.nb.e.scale = (.45, .45, .45)

    # stop 8
    sh8 = _show(8); kit.grow(St.ct.e, kit.outb(sh8))
    cx, cy = X(8) + CT_DX, TOY_Y + .30
    seats = []
    for j, d in enumerate(St.ct_dolls):
        a = math.radians(45 + 90 * j)
        p = (cx + math.sin(a) * .62, cy - math.cos(a) * .62); seats.append(p)
        d.put(p, _yaw_to(p, (cx, cy)), t=t, show=sh8 > 1e-3)
    flights = [(S[8] + .5, .5), (S[8] + 1.0, .5)] + [(S[8] + 1.5 + .2 * j, .2) for j in range(5)]      # 1.0 s at the slow pace, then 2.5 times faster
    for j, (c, (t0, dur)) in enumerate(zip(St.cards, flights)):
        u = kit.seg(t, t0, t0 + dur)
        frm = Vector((*seats[j % 4], .30)); to = Vector((cx + .03 * math.sin(j * 2.1), cy + .03 * math.cos(j * 1.7), .305 + .003 * (j + 1) + .002 * j))
        frm = frm.lerp(Vector((cx, cy, .3)), .25)
        p = frm.lerp(to, kit.sm(u)) + Vector((0, 0, .12 * kit.bump(u)))
        c.e.location = p; c.e.rotation_euler = (0, 0, j * .7); c.e.scale = (.15, .15, .15)
        kit.vis(c.e, u > 0)
    _sign_pose(St.anim_sign, _su("anim"), 1.0)

    # the walking dolls
    _walker(St.warsaw, t, S[0] - .5, S[5] + TRAVEL[1], -.65, (tx, TOY_Y))
    if t < S[4] - .5: St.peter.put((X(4) + .55, WALK_Y), _yaw_to((X(4) + .55, WALK_Y), (X(4), TOY_Y)), t=t)
    else: _walker(St.peter, t, S[4] - .5, S[7] + TRAVEL[1], .55, (tx, TOY_Y), bow_t0=S[4] + 3.0)       # St. Petersburg bows to the solver's table
