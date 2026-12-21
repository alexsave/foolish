"""The toys and the helpers of the trial scenes B14g to B14n (M20g to M20n, BP-G2).

Everything is made in build() and every motion is a pure function of its arguments.
Units are metres; the origin of a toy is the centre of its base. The stage, the crate, the board and the shelf are kit/shelf.py (BP-G-wave2).
Toys that kit/shelf.py already has (Torpex, Distilled, Crown, Knobs, Matchbox) are used from there; this file holds the others and the shared helpers.

    S = Run(kit, "B14g", seats=2, word=..., date=..., mark="fuse")      # the stage and the doll with its painted mark
    S.begin(t)                                                          # first call of pose(): stage, doll arrives, board rises
    S.finish(t, t0, "crate", toy)                                       # the doll and the toy go away (a hop, or a slide); the seat is empty after it
"""
import math

import bpy
from mathutils import Vector

from . import shelf, state
from .actor import Actor
from .ease import bump, cl, inc, lerp, outb, seg, sm
from .mats import BRASS, CREAM, GOLD, INK, ORANGE, STEEL, WOOD, glass, hexc, mat
from .mesh import ball, box, empty, lathe, obj, ring, text
from .transformer import tube_mesh

D = bpy.data
KW, KH, KV = shelf.KW, shelf.KH, shelf.KV
RED = hexc("#C8102E")


def fx(key, fallback):
    """The text of fact `key`, or the stand-in text while facts.py has not got it yet."""
    try:
        import facts
        return facts.F[key].text
    except (KeyError, ImportError):
        return fallback


def fxv(key, fallback):
    """The value of fact `key`, or a stand-in value."""
    try:
        import facts
        return facts.F[key].value
    except (KeyError, ImportError):
        return fallback


# ------------------------------------------------------------------ the stand-in row
def make_row(sid, title, length, keys, caps=(), plates=(), nums=(), notes=(), texts=(), sounds=(), end=("rest", "TRIAL")):
    """A row for story.py's Scene class, used only while story.py has no row sid. caps: (t0, text, t1); plates: (t, obj, text);
    nums: (slot, t0, t1, text, label); notes: (t0, t1, text); texts: (zone, t0, t1, text)."""
    import story
    s = story.Scene(sid, title, length, ("rest", "TRIAL"), end, 4, None, "grey-blue")
    for t, k in keys: s.key(t, k)
    s.text("TITLE", .6, length - 1.4, title)
    for t0, t1, tx in notes: s.text("NOTE", t0, t1, tx, colour="cream")
    for z, t0, t1, tx in texts: s.text(z, t0, t1, tx, colour="cream")
    for sl, t0, t1, tx, lab in nums: s.num(sl, t0, t1, tx, lab, roll=None)
    for t0, tx, t1 in caps: s.cap(t0, tx, t1)
    for t, o, tx in plates: s.plate(t, o, tx)
    for t, n in sounds: s.sound(t, n)
    s.done()
    return s


def has_row(sid):
    """True when story.py has the real row of sid: its captions are there (a skeleton row has none, and the stand-in row is used)."""
    try:
        import story
        return any(getattr(x, "id", None) == sid and any(t.zone == "CAP" for t in x.texts) for x in story.SCENES)
    except ImportError:
        return False


# ------------------------------------------------------------------ the common frame of a trial scene
class ProxyDoll:
    """Stands in for the stage doll when the trial doll is a city doll (Cordite Max): it moves the city doll."""
    def __init__(self, city, home): self.city, self.home = city, Vector(home)

    def put(self, loc=None, rot=None, s=1.0, show=True):
        self.city.set(self.home if loc is None else loc, 0.0, s=max(s, 1e-3), show=show and s > 1e-3)
        return self


class Run:
    """The stage of one trial scene with its doll. begin(t) first in pose(); finish(...) last."""
    def __init__(self, kit, sid, seats=4, word="", date="", mark=None, ruler_n=None, doll=True, research="research only", ruler_label="", city=None):
        self.kit, self.sid, self.has_doll = kit, sid, doll
        self.S = shelf.stage(kit, sid, seats=seats, word=word, date=date, research=research, ruler_n=ruler_n)
        self.len = kit.s.len; self.seats = seats
        self.S.ruler.label.data.body = ruler_label or " "
        self.city = city
        if city is not None:
            from . import b14looks
            b14looks.dress_city(city, sid)                  # B14m: the Warsaw doll with its props doubled
            self.real = self.S.doll; self.S.doll = ProxyDoll(city, (0, -shelf.SEAT_R, 0))
        if mark: MARKS[mark](self.S)

    def begin(self, t, ruler=False, enter=.15, board=(.3, None), keep_doll=True):
        from .transformer import seat_angles
        S, kit = self.S, self.kit
        kit.stage(t, show=False, past=False)
        S.put(t, ruler=False, doll=False)
        for k, o in enumerate(S.opponents):                 # a grey doll faces the table centre
            o.put(rot=(0, 0, -seat_angles(self.seats)[k + 1]))
        if self.city is not None:
            state.vis(self.real.e, False)
        if ruler: S.ruler.put(Vector(shelf.RULER_AT))
        k = outb(seg(t, enter, enter + .5)) if self.has_doll else 0.0
        if k > 1e-3 and keep_doll:
            S.doll.put(s=max(k, 1e-3)); S.rack.put(s=max(k, 1e-3))
        else:
            S.doll.put(show=False); S.rack.put(s=1e-4)
            for r in S.rack.cards: state.vis(r, False)
        a, b = board
        S.board.rise(t, a, b if b is not None else self.len - 1.5)
        return k

    def finish(self, t, t0, kind, toy=None, hold=1.2):
        """The leaving of the doll and its toy; after it the seat is empty. Returns True when it has gone."""
        S = self.S
        gone = S.leave(t, t0, kind, toy)
        if gone and kind == "shelf" and t < t0 + .7 + hold + .3:
            u = 1 - sm(seg(t, t0 + .7 + hold, t0 + 1.0 + hold)); p = S.shelf.top()
            S.doll.put(p, s=.5 * max(u, 1e-3), show=u > 1e-3)
            if toy is not None: toy.put(p + Vector((.3, 0, 0)), s=.5 * max(u, 1e-3), show=u > 1e-3)
            gone = u <= 1e-3
        if gone:
            S.doll.put(show=False); S.rack.a.put(show=False)
            for r in S.rack.cards: state.vis(r, False)
            if toy is not None: toy.put(show=False)
        return gone

    def lift_card(self, i, t, t_lift, t_go, dst, layer=0):
        """Rack card i rises 0.12 at t_lift, waits, and from t_go flies to dst (a point on a surface) and lies on it."""
        R = self.S.rack
        if t < t_go:
            R.pose_card(i, t, 1e9, dst, layer)
            R.cards[i].location.z += .12 * sm(seg(t, t_lift, t_lift + .25))
        else:
            R.pose_card(i, t, t_go - .25, dst, layer)


# ------------------------------------------------------------------ painted marks on the chest of the trial doll (M20: one mark of 0.22)
def _path(S, name, pts, r=.012, m=None, closed=False):
    pts = [Vector(p) for p in pts] + ([Vector(pts[0])] if closed else [])
    return obj(name, tube_mesh(name, pts, r, 6, cap=True), S.doll.chest, [m or mat("trial mark", shelf.INK_MARK, 0, .5)])


def _circle(cx, cz, rx, rz, y=-.70, n=24):
    return [(cx + rx * math.cos(i / n * math.tau), y, cz + rz * math.sin(i / n * math.tau)) for i in range(n)]


def mark_fuse(S):
    """A painted fuse: a zigzag line that ends in a spark."""
    pts = [(-.20, -.70, .86), (-.10, -.70, .99), (0.0, -.70, .90), (.10, -.70, 1.02), (.18, -.70, .96)]
    _path(S, "mark fuse", pts, .014)
    sp = mat("mark spark", hexc("#D2500C"), 0, .4, emit=(1, .45, .08), es=2)
    for a in (0, math.pi / 2, math.pi / 4, -math.pi / 4):
        _path(S, "mark spark ray", [(.18 - .07 * math.cos(a), -.70, .96 - .07 * math.sin(a)), (.18 + .07 * math.cos(a), -.70, .96 + .07 * math.sin(a))], .008, sp)


def mark_glass(S):
    """A painted magnifying glass."""
    _path(S, "mark lens", _circle(-.04, 1.0, .13, .13), .014, closed=True)
    _path(S, "mark handle", [(.06, -.70, .90), (.20, -.70, .76)], .02)


def mark_wreath(S):
    """A painted Warsaw wreath in grey: a ring of leaves."""
    g = mat("mark grey", hexc("#8C939C"), 0, .6)
    _path(S, "mark wreath", _circle(0, .95, .17, .17), .016, g, closed=True)
    for i in range(10):
        a = i / 10 * math.tau
        b = ball("mark leaf", .03, S.doll.chest, g, (.17 * math.cos(a), -.70, .95 + .17 * math.sin(a))); b.scale = (1, .35, 1)


def mark_eye(S):
    """A painted eye: an almond and a pupil."""
    top = [(-.20 + .40 * i / 12, -.70, 1.0 + .10 * math.sin(i / 12 * math.pi)) for i in range(13)]
    bot = [(.20 - .40 * i / 12, -.70, 1.0 - .10 * math.sin(i / 12 * math.pi)) for i in range(13)]
    _path(S, "mark eye", top + bot, .012, closed=True)
    ball("mark pupil", .045, S.doll.chest, mat("trial mark", shelf.INK_MARK, 0, .5), (0, -.71, 1.0)).scale = (1, .3, 1)


def mark_line(S):
    """A painted straight line."""
    _path(S, "mark line", [(-.22, -.70, .95), (.22, -.70, .95)], .016)


def mark_mask(S):
    """St. Petersburg blue with a black band over the eyes."""
    blue = mat("st petersburg blue", hexc("#1F4E9A"), 0, .35, .6)
    for h in S.doll.halves: h.data.materials[0] = blue; h.data.materials[1] = blue
    pts = [S.doll.on_head(-.40 + .80 * i / 14, 1.86, -.03) for i in range(15)]
    obj("mark mask", tube_mesh("mark mask", pts, .05, 8, cap=True), S.doll.top, [mat("mask black", hexc("#0B0A0D"), 0, .4)])


MARKS = dict(fuse=mark_fuse, glass=mark_glass, wreath=mark_wreath, eye=mark_eye, line=mark_line, mask=mark_mask)


# ------------------------------------------------------------------ M20g: the GRPO toy
class GrpoToy(Actor):
    """A wide wooden funnel over three stacked orange discs, and four place tokens. lean(x): the funnel leans 5 degrees to the left.
    token(i, t, t0, start): token i flies from start (a point in the frame of the toy) into the funnel; it is gone when it is in."""
    def __init__(self, key="grpo", loc=(0, 0, 0), labels=("1", "2", "2", "4")):
        super().__init__(key, loc, centre=(0, 0, .30), lsize=.055, plate_at=(0, -.35, .75))
        e = self.e
        for r, z in ((.20, 0), (.16, .05), (.12, .10)):
            lathe("grpo disc", [(1e-4, z), (r, z), (r, z + .05), (1e-4, z + .05)], e, [ORANGE], n=32, smooth=False)
        self.funnel = empty("grpo funnel", e); self.funnel.location = (0, 0, .15)
        lathe("grpo funnel", [(.06, 0), (.07, .02), (.16, .16), (.26, .30), (.25, .30), (.15, .16), (.055, .02)], self.funnel, [WOOD], n=40)
        self.tokens = []
        for i, s in enumerate(labels):
            t = empty(f"grpo token {i}", e)
            lathe("token disc", [(1e-4, 0), (.035, 0), (.035, .012), (1e-4, .012)], t, [CREAM], n=20, smooth=False)
            text(s, .04, t, INK, (0, 0, .0135), rot=(0, 0, 0), depth=.002)
            state.hidden(t); self.tokens.append(t)
        self.mouth = Vector((0, 0, .40))

    def lean(self, x): self.funnel.rotation_euler = (0, -math.radians(5) * sm(x), 0)

    def token(self, i, t, t0, start, dur=.6):
        u = seg(t, t0, t0 + dur); tk = self.tokens[i]
        state.vis(tk, 0 < u < 1)
        p = Vector(start).lerp(self.mouth + Vector((0, 0, .05 * i)), sm(u)); p.z += .35 * bump(u)
        tk.location = p; tk.rotation_euler = (math.pi / 2 * (1 - sm(u)) * 0 + .4 * math.sin(u * 5), 0, 0)


class Bars:
    """Four cream bars (0.03 x 0.03) that stand beside the rack cards; set(i, h) gives the height."""
    def __init__(self, key, points):
        self.a = Actor(key, (0, 0, 0), centre=(0, 0, .4), lsize=.08)
        self.bars = []
        for i, p in enumerate(points):
            b = box(f"bar {i}", .03, .03, 1.0, self.a.e, CREAM, tuple(p), 0); b.rotation_mode = "XYZ"; self.bars.append(b)
        self.z0 = [p[2] for p in points]

    def set(self, i, h):
        b = self.bars[i]; b.scale = (1, 1, max(h, 1e-3)); state.vis(b, h > 1e-3)


# ------------------------------------------------------------------ M20h: the four masks
FACES = ("dice", "rules", "greedy", "strong")


class Masks(Actor):
    """Four paper masks 0.12 x 0.14 on sticks of 0.20 in a wooden stand with four holes. mask(i, p, s, yaw) puts mask i anywhere (a point in the frame of the toy)."""
    def __init__(self, key="masks", loc=(0, 0, 0), words=FACES):
        super().__init__(key, loc, centre=(0, 0, .25), lsize=.08, plate_at=(0, -.2, .5))
        e = self.e; paper = mat("mask paper", hexc("#F3E8CF"), 0, .7)
        box("mask stand", .50, .10, .06, e, WOOD, (0, 0, 0), .008)
        self.rest = [Vector(((i - 1.5) * .12, 0, .06)) for i in range(4)]
        self.m = []
        for i, w in enumerate(words):
            r = empty(f"mask {w}", e); r.location = self.rest[i]           # each mask starts in its hole: four masks at one point share planes (G10)
            st = box("mask stick", .008, .008, .20, r, WOOD, (0, 0, 0), .001)
            f = empty(f"mask {w} face", r); f.location = (0, 0, .20)
            box("mask paper", .12, .004, .14, f, paper, (0, -.003, -.02), .003)
            ink = mat("mask ink", hexc("#2A241F"), 0, .6)
            if w == "dice":
                for sx in (-1, 1): box("mask die", .028, .01, .028, f, CREAM, (sx * .028, -.009, .045), .003); ball("mask pip", .004, f, ink, (sx * .028, -.016, .059))
            elif w == "rules":
                box("mask book", .06, .01, .035, f, ink, (0, -.009, .05), .002)
                for dx in (-.02, 0, .02): box("mask page", .006, .004, .03, f, CREAM, (dx, -.014, .053), 0)
            elif w == "greedy":
                for sx in (-1, 1): ball("mask eye", .008, f, ink, (sx * .03, -.009, .075))
                box("mask mouth", .09, .008, .022, f, ink, (0, -.009, .02), .004)
            else:
                for sx in (-1, 1):
                    b = box("mask brow", .045, .008, .012, f, ink, (sx * .03, -.009, .08), .002); b.rotation_euler = (0, sx * .35, 0)
                    ball("mask eye", .007, f, ink, (sx * .03, -.009, .062))
            text(w, .02, f, ink, (0, -.0075, -.058), depth=.001)
            self.m.append(r)

    def mask(self, i, p=None, s=1.0, yaw=0.0, show=True):
        r = self.m[i]; r.location = self.rest[i] if p is None else p; r.rotation_euler = (0, 0, yaw)
        r.scale = (s, s, s); state.vis(r, show and s > 1e-3)


class FreeMask:
    """A mask that leaves the stand and sits on a grey doll's face: its own copy of the paper face, parented to the rig (a world point)."""
    def __init__(self, key, word):
        from .world import RIG
        a = Actor(key, (0, 0, 0), lsize=.06); self.a = a
        paper = mat("mask paper", hexc("#F3E8CF"), 0, .7); ink = mat("mask ink", hexc("#2A241F"), 0, .6); e = a.e
        box("mask paper", .12, .004, .14, e, paper, (0, 0, -.07), .003)
        if word == "dice":
            for sx in (-1, 1): box("mask die", .028, .01, .028, e, CREAM, (sx * .028, -.009, -.02), .003); ball("mask pip", .004, e, ink, (sx * .028, -.016, -.006))
        elif word == "strong":
            for sx in (-1, 1):
                b = box("mask brow", .045, .008, .012, e, ink, (sx * .03, -.009, .01), .002); b.rotation_euler = (0, sx * .35, 0)
                ball("mask eye", .007, e, ink, (sx * .03, -.009, -.008))
        text(word, .02, e, ink, (0, -.0075, -.12), depth=.001)

    def put(self, p, yaw=0.0, s=1.0, show=True):
        self.a.put(p, rot=(0, 0, yaw), s=s, show=show)


class Strip(Actor):
    """A log strip: a cream tape 0.20 x 0.08 with punched marks (M15's page, small)."""
    def __init__(self, key="log_strip"):
        super().__init__(key, (0, 0, 0), lsize=.05)
        box("strip", .20, .08, .003, self.e, mat("strip paper", hexc("#F3E8CF"), 0, .7), (0, 0, 0), .0005)
        for i in range(6): ball("strip hole", .008, self.e, INK, (-.075 + i * .03, 0, .0066)).scale = (1, 1, .2)      # .002 of air over the tape top (.003; G10)


class Die(Actor):
    """A small ivory die of 0.03 that rolls: put(p, spin)."""
    def __init__(self, key="die"):
        super().__init__(key, (0, 0, 0), lsize=.04)
        box("die body", .03, .03, .03, self.e, mat("die ivory", hexc("#F2EBDA"), 0, .4, .3), (-.015 + .015, 0, -.015) if False else (0, 0, -.015), .004)
        for dx, dy in ((-.008, -.008), (0, 0), (.008, .008)): ball("die pip", .0035, self.e, INK, (dx, dy, .0155)).scale = (1, 1, .3)


# ------------------------------------------------------------------ M20j: target boards and darts
LOOSE = ((.09, .06), (-.07, .10), (.11, -.05), (-.10, -.08), (.02, .12))      # the darts of net 1: a loose group (spread 0.10)
TIGHT = ((.03, .05), (.05, .03), (.02, .02), (.045, .045), (.06, .06))          # the darts of net 2: a tight group (spread 0.04), nearer the middle


class Target(Actor):
    """A board of radius 0.18 with rings (cream, red, cream) on a post. dart(i, t, t0, group): dart i flies in 0.4 s and sticks. Board centre at z 1.0."""
    def __init__(self, key, loc, group, plate_at=(0, -.30, .50)):
        super().__init__(key, loc, centre=(0, 0, 1.0), lsize=.07, plate_at=(0, -.35, .35))
        e = self.e; self.group = group
        box("target post", .05, .05, .86, e, WOOD, (0, .02, 0), .008)
        b = empty("target board", e); b.location = (0, 0, 1.0); b.rotation_euler = (math.pi / 2, 0, 0)       # local +z looks at -y
        red = mat("target red", RED, 0, .4, .5)
        lathe("target disc", [(1e-4, -.02), (.18, -.02), (.18, 0), (1e-4, 0)], b, [CREAM], n=48, smooth=False)
        lathe("target ring", [(.07, 0), (.12, 0), (.12, .003), (.07, .003)], b, [red], n=48, smooth=False)
        lathe("target bull", [(1e-4, 0), (.03, 0), (.03, .006), (1e-4, .006)], b, [red], n=24, smooth=False)
        self.darts = []
        for i in range(len(group)):
            d = empty(f"dart {i}", e); d.rotation_mode = "XYZ"
            c = lathe("dart needle", [(1e-4, 0), (.004, .01), (.003, .06)], d, [BRASS], n=8, smooth=False); c.rotation_euler = (math.pi / 2, 0, 0)
            f = box("dart flight", .03, .004, .03, d, red, (0, -.06, -.015), .001)
            state.hidden(d); self.darts.append(d)

    def dart(self, i, t, t0, dur=.4):
        u = seg(t, t0, t0 + dur); d = self.darts[i]; state.vis(d, u > 0)
        x, z = self.group[i]; end = Vector((x, -.004, 1.0 + z)); start = end + Vector((-.15, -.9, .25))
        d.location = start.lerp(end, sm(u)) + Vector((0, 0, .15 * bump(u)))
        d.rotation_euler = (0, 0, 0) if u >= 1 else (-.5 * (1 - u) * (1 - u), 0, .1 * (1 - u))


class Delta(Actor):
    """A place slider: a cream board 0.6 high with a line at the top (equal to the plain search); the bead goes down by v places (0 to 1)."""
    def __init__(self, key, loc):
        super().__init__(key, loc, centre=(0, 0, .3), lsize=.06, plate_at=(0, -.2, .7))
        e = self.e
        box("delta board", .10, .016, .66, e, mat("delta cream", hexc("#F3E2BD"), 0, .5, .3), (0, 0, 0), .004)
        box("delta zero", .12, .004, .008, e, mat("delta red", RED, 0, .4, .5, emit=(1, .1, .06), es=1.2), (0, -.01, .60), 0)
        self.bead = ball("delta bead", .03, e, GOLD, (0, -.02, .60))

    def set(self, v): self.bead.location = (0, -.02, .60 - .50 * cl(v))


# ------------------------------------------------------------------ M20k: the hand mirror and the glass deck
class Mirror(Actor):
    """A disc of radius 0.08 with a mirror face in a brass rim on a stand 0.30 high. turn(yaw): the mirror turns about z (0 looks at the camera)."""
    def __init__(self, key="mirror", loc=(0, 0, 0)):
        super().__init__(key, loc, centre=(0, 0, .3), lsize=.08, plate_at=(0, -.2, .55))
        e = self.e; mm = shelf._mats()["mirror"]
        lathe("mirror foot", [(1e-4, 0), (.07, 0), (.07, .012), (.012, .03), (1e-4, .03)], e, [BRASS], n=24, smooth=False)
        box("mirror post", .009, .009, .26, e, BRASS, (0, 0, .03), .004)
        self.m = empty("mirror head", e); self.m.location = (0, 0, .32)
        r = lathe("mirror back", [(1e-4, -.008), (.08, -.008), (.085, 0), (.08, .006), (1e-4, .006)], self.m, [BRASS], n=32); r.rotation_euler = (math.pi / 2, 0, 0)
        g = lathe("mirror glass", [(1e-4, 0), (.072, 0)], self.m, [mm], n=32, smooth=False); g.rotation_euler = (math.pi / 2, 0, 0); g.location = (0, -.007, 0)

    def turn(self, yaw): self.m.rotation_euler = (0, 0, yaw)


class GlassDeck(Actor):
    """A deck: 8 cards high with the top three in glass (alpha 0.25). glass(x): the top three turn to glass, x 0 to 1."""
    def __init__(self, key="deck", loc=(0, 0, 0)):
        super().__init__(key, loc, centre=(0, 0, .02), lsize=.06, plate_at=(0, -.18, .08))
        e = self.e; back = mat("deck back", hexc("#8A1C2B"), 0, .5, .3)
        self.gm = glass("deck glass", (.80, .90, 1), .25)
        self.top = []
        for i in range(8):
            o = box(f"deck card {i}", .09, .126, .004, e, back, (0, 0, i * .0065), .0005)
            if i >= 5: self.top.append(o)
        self.solid = back

    def glass(self, x):
        for o in self.top:
            o.data.materials.clear(); o.data.materials.append(self.gm if x > .5 else self.solid)


# ------------------------------------------------------------------ M20n: the scroll
class Scroll(Actor):
    """A small cream scroll 0.20 wide that unrolls by 0.30 with three lines and three red wax seals. unroll(u): 0 rolled, 1 open."""
    def __init__(self, key="astrolite", loc=(0, 0, 0), lines=("rule 1", "rule 2", "rule 3")):
        super().__init__(key, loc, centre=(0, 0, .03), lsize=.06, plate_at=(0, -.30, .30))
        e = self.e; paper = mat("scroll paper", hexc("#F3E8CF"), 0, .7); red = mat("wax red", RED, 0, .4, .6)
        self.roll = lathe("scroll roll", [(1e-4, -.10), (.028, -.10), (.028, .10), (1e-4, .10)], e, [paper], n=20, smooth=True)
        self.roll.rotation_euler = (0, math.pi / 2, 0); self.roll.location = (0, 0, .03)
        self.sheet = box("scroll sheet", .20, 1.0, .002, e, paper, (0, 0, .0), 0)
        self.items = []
        for i, w in enumerate(lines):
            y = -.07 - .09 * i
            t = text(w, .02, e, INK, (-.03, y, .004), rot=(0, 0, 0), depth=.0008); self.items.append(t)
            s = ball("seal", .015, e, red, (.07, y, .006)); s.scale = (1, 1, .35); self.items.append(s)

    def unroll(self, u):
        L = .30 * sm(u); self.roll.location = (0, -L, .03)
        self.sheet.scale = (1, max(L, 1e-3), 1); state.vis(self.sheet, L > 1e-3)
        for i, it in enumerate(self.items):
            y = -.07 - .09 * (i // 2); state.vis(it, -y < L - .02)


# ------------------------------------------------------------------ a little tower of toy tables (B14m)
class Tower(Actor):
    """Two posts and up to 8 planks that carry toy world tables, 0.22 apart. The tables are worlds.World and the scene places them with plank(k)."""
    PITCH = .22

    def __init__(self, key, loc, n=8, plate_at=(0, -.5, 1.0)):
        super().__init__(key, loc, centre=(0, 0, .8), lsize=.09, plate_at=plate_at)
        e = self.e; self.n = n
        for sx in (-.37, .37):
            for sy in (-.37, .37): box("tower post", .03, .03, self.PITCH * n + .02, e, WOOD, (sx, sy, 0), .006)
        self.planks = [box(f"tower plank {k}", .68, .68, .02, e, WOOD, (0, 0, k * self.PITCH), .004) for k in range(n)]

    def plank(self, k):
        """The point on top of plank k, in the frame of the world."""
        return Vector((self.loc.x, self.loc.y, self.loc.z + k * self.PITCH + .02 + .003))


# ------------------------------------------------------------------ small parts shared by the scenes
class Slab(Actor):
    """A result plate that rises: a board 0.40 x 0.10 in a colour with ink words. grow(x) 0 to 1."""
    def __init__(self, key, loc, words, colour, w=.62):
        super().__init__(key, loc, centre=(0, 0, .07), lsize=.05, plate_at=(0, -.1, .2))
        box("slab", w, .03, .13, self.e, mat("slab " + key, hexc(colour), 0, .5), (0, 0, 0), .006)
        text(words, .028, self.e, INK, (0, -.0165, .065), depth=.002)
        self.x = 0.0

    def grow(self, x):
        self.put(self.loc + Vector((0, 0, .12 * (outb(x) - 1))), s=max(outb(x), 1e-3), show=x > 1e-3)


class Cross(Actor):
    """A red cross 0.14 wide that stamps down (grow(x), outb)."""
    def __init__(self, key, loc):
        super().__init__(key, loc, centre=(0, 0, 0), lsize=.05)
        red = mat("cross red", RED, 0, .4, .5, emit=(1, .1, .05), es=.8)
        for sgn in (-1, 1):
            w = .03 if sgn < 0 else .024         # the two bars differ in depth, so their faces never share a plane
            b = box("cross bar", .16, w, w, self.e, red, (0, 0, 0), .004); b.rotation_euler = (0, sgn * math.radians(45), 0)

    def grow(self, x): self.put(self.loc, s=max(outb(x), 1e-3), show=x > 1e-3)


class Ruler55(Actor):
    """The steel ruler of Distilled: a bar 0.60 x 0.05 x 0.004 with 55 marks, and a glint that sweeps it in one go (glint(u))."""
    def __init__(self, key="distilled", loc=(0, 0, 0)):
        super().__init__(key, loc, centre=(0, 0, .0), lsize=.06, plate_at=(0, -.12, .1))
        box("ruler bar", .60, .05, .004, self.e, STEEL, (0, 0, 0), .0008)
        V, F = [], []
        for i in range(55):
            x = -.29 + i * .58 / 54; L = .02 if i % 5 == 0 else .012; b = len(V)
            V += [(x - .001, -.024, .0075), (x + .001, -.024, .0075), (x + .001, -.024 + L, .0075), (x - .001, -.024 + L, .0075)]; F.append((b, b + 1, b + 2, b + 3))
        me = D.meshes.new("ruler marks"); me.from_pydata(V, [], F); obj("ruler marks", me, self.e, [INK])
        self.g = box("ruler glint", .02, .052, .006, self.e, mat("glint", (1, 1, 1), 0, .2, emit=(1, 1, .9), es=6), (0, 0, 0), 0); state.vis(self.g, False)

    LIFT = .003         # the bar stands this far over the floor or the shelf under it (G10)

    def put(self, loc=None, rot=None, s=1.0, show=True):
        p = Vector(self.loc if loc is None else loc) + Vector((0, 0, self.LIFT))
        return super().put(p, rot, s, show)

    def glint(self, u):
        state.vis(self.g, 0 < u < 1); self.g.location = (-.29 + .58 * u, 0, -.0005)


class Dial(Actor):
    """A seat dial: a brass disc of radius 0.09 on the table with a pointer; seats(u) turns it from 2 to 6 seats (u 0 to 1)."""
    def __init__(self, key, loc):
        super().__init__(key, loc, centre=(0, 0, .02), lsize=.05, plate_at=(0, -.14, .08))
        lathe("dial disc", [(1e-4, 0), (.09, 0), (.09, .012), (1e-4, .012)], self.e, [BRASS], n=32, smooth=False)
        for i, n in enumerate((2, 3, 4, 5, 6)):
            a = math.radians(-120 + 60 * i)
            box("dial tick", .006, .02, .002, self.e, INK, (.07 * math.sin(a), .07 * math.cos(a) - .01, .0125), 0).rotation_euler = (0, 0, -a)
        text("2", .028, self.e, INK, (-.06, .036, .0135), rot=(0, 0, 0), depth=.001)
        text("6", .028, self.e, INK, (.06, .036, .0135), rot=(0, 0, 0), depth=.001)
        self.p = empty("dial pointer", self.e); self.p.location = (0, 0, .0135)
        box("dial needle", .008, .06, .003, self.p, RED if False else mat("dial red", RED, 0, .4), (0, 0, 0), 0).location = (0, 0, 0)

    def seats(self, u): self.p.rotation_euler = (0, 0, -math.radians(-120 + 240 * sm(u)))


class Fan(Actor):
    """Three small cards that stand in front of a grey doll; faces(x): they show their faces (1) or their backs (0)."""
    def __init__(self, key, hand):
        super().__init__(key, (0, 0, 0), lsize=.04)
        from . import cards
        self.os = []; self.hand = hand
        for c in hand: cards.small(c)           # the meshes are made here, in build()
        for i, c in enumerate(hand):
            o = obj(f"{key} card {i}", cards.small(None), self.e); o.rotation_euler = (math.pi / 2, 0, 0); o.scale = (.5, .5, .5)
            o.location = ((i - 1) * .09, 0, .06); self.os.append(o)

    def faces(self, x):
        from . import cards
        for o, c in zip(self.os, self.hand): o.data = cards.small(c if x > .5 else None)
