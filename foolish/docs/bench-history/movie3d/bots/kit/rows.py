"""M22 of STORYBOARD_BOTS.md: the drawer (a table of the database), the row card, the bundle of a save, and the accounts rack.
B15 to B18 use them. BP-I owns this file.

Make each object in build(). Each pose method is a pure function of its arguments: the scene gives a share (0 to 1) or a time,
and nothing is kept from one frame to the next. This file holds no words that show on screen: the caller gives them from story.py.
Places are in the units of the parent (the rig by default). A front looks to -y, at the camera.

    d = rows.Drawer("games", "games", loc, slot=True)          a brass drawer in its sleeve; d.out(x) slides it out by 0.30 * x
    d.out(sm(seg(t, t0, t0 + rows.SLIDE)))                      the slide of the sheet: 0.35 s, sm
    d.edge("gold" | "grey" | None); d.glint(x); d.slot_at(); d.inside(i)
    c = rows.RowCard("row", marks=9, version=42)                a cream card 0.26 x 0.12; c.unfold(u) lifts its cover and shows the parts
    c.put(p, rot, s); c.fly(t, t0, a, b); c.tag(43); c.punch(k)
    b = rows.Bundle("save", n=5, version=41)                    five row cards tied with a gold ribbon and a version tag
    a = rows.Accounts("accounts", lines=[...], tags=[...])     the rack with seven drawers and seven small Moscow dolls
    a.pose(t, rise=, dolls=, unroll=, card=)"""
import math

import bpy
from mathutils import Matrix, Vector

from . import cards, state
from .actor import Actor
from .ease import cl, lerp, outb, seg, sm
from .mats import BRASS, CREAM, FELT, GOLD, INK, LABEL, WOOD, dial, hexc, mat
from .mesh import ball, box, empty, lathe, text, width

D = bpy.data
LIFT = .003                     # a flat part sits this far over the surface under it (RULES: no z-fighting; the same as cards.GAP)
SLIDE, OUT = .35, .30           # the drawer slides OUT in SLIDE s (sheet M22)
DW, DH, DD = .50, .16, .30      # a drawer: width, height, depth
CW, CH = .26, .12               # a row card
FLIGHT = .6                     # a write: the card flies from the function doll to the drawer in 0.6 s


_M = {}
def _mat(key):
    """The materials of this file, made at the first use (in build())."""
    if key not in _M:
        _M[key] = {
            "sleeve": lambda: mat("rows_sleeve", hexc("#2B1A10"), 0, .5, .3),
            "tray": lambda: mat("rows_tray", hexc("#8A5A2B"), 0, .55, .2),
            "card": lambda: mat("rows_card", hexc("#F3E7C9"), 0, .6, .2),
            "tape": lambda: mat("rows_tape", hexc("#EFE1BD"), 0, .65),
            "hole": lambda: mat("rows_hole", hexc("#2A1C12"), 0, .8),
            "ribbon": lambda: mat("rows_ribbon", (.95, .62, .16), .8, .25, emit=(1, .5, .1), es=.25),
            "rack": lambda: mat("rows_rack", hexc("#6E4524"), 0, .5, .35),
            "front": lambda: mat("rows_front", hexc("#9A6534"), 0, .45, .4),
            "bar": lambda: mat("rows_bar", hexc("#4A3A2C"), 0, .6),
        }[key]()
    return _M[key]


def _quiet(o):
    """A thin or small part casts no shadow (STORYBOARD 4.6)."""
    o.visible_shadow = False
    return o


def _disc(name, r, h, parent, m, loc, n=32):
    """A flat round disc of radius r and thickness h whose face looks to -y; loc is the middle of its back face."""
    o = lathe(name, [(1e-4, 0), (r, 0), (r, h), (1e-4, h)], parent, [m], loc, n=n, smooth=False)
    o.rotation_euler = (math.pi / 2, 0, 0)
    return o


def _words(s, size, parent, m, loc, depth=.002, align="CENTER"):
    """Lettering that faces -y, registered for gate G4."""
    t = text(s, size, parent, m, loc, depth=depth, align=align); state.LABELS.append((t, s, parent))
    return t


def arc(t, t0, a, b, dur=FLIGHT, h=.40):
    """The place of a thing that flies from a to b on a parabola of top height h over the higher end, from t0 for dur s (sm on x and y).
    Returns (place, share 0 to 1)."""
    u = seg(t, t0, t0 + dur); s = sm(u); a, b = Vector(a), Vector(b)
    p = a.lerp(b, s); p.z += 4 * h * s * (1 - s)
    return p, u


# ---------------------------------------------------------------- the drawer
class Drawer(Actor):
    """A brass drawer DW x DH x DD in a dark sleeve. The root is the middle of the sleeve's front opening, on its floor; the drawer goes in to +y.
    slot=True: the round slot of radius 0.055 on the right of the front, for the lease token. sections=("the board", "bot memory"): a divider
    and two small brass tabs inside (their words come from the caller)."""
    def __init__(self, key, label, loc=(0, 0, 0), rot=(0, 0, 0), slot=False, sections=None, sleeve=True, parent=None):
        super().__init__(key, loc, (0, -.05, DH / 2), rot=rot, parent=parent)
        e = self.e
        if sleeve:
            s = empty(key + " sleeve", e); m = _mat("sleeve")
            for nm, sx, sy, sz, at in (("floor", DW + .06, DD + .04, .02, (0, DD / 2 + .02, -.02)), ("roof", DW + .06, DD + .04, .02, (0, DD / 2 + .02, DH + .02)),
                                       ("back", DW + .052, .02, DH + .036, (0, DD + .04, -.018)), ("left", .016, DD + .036, DH + .036, (-(DW / 2 + .02), DD / 2 + .022, -.018)),
                                       ("right", .016, DD + .036, DH + .036, (DW / 2 + .02, DD / 2 + .022, -.018))):          # walls inset 0.002: no face in the plane of another
                box(f"{key} sleeve {nm}", sx, sy, sz, s, m, at, .004)
            # the gold rim of the opening stands LIFT in front of the sleeve's front faces
            for nm, sx, sz, at in (("rim top", DW + .07, .016, (0, -LIFT, DH + .024)), ("rim foot", DW + .07, .016, (0, -LIFT, -.02))):
                _quiet(box(f"{key} {nm}", sx, .01, sz, s, GOLD, at, .003))
        self.tray = t = empty(key + " tray", e)
        m = _mat("tray")
        box(key + " bottom", DW - .03, DD - .04, .01, t, m, (0, DD / 2 - .005, LIFT + .002), .002)
        for sx in (-1, 1): box(key + " side", .01, DD - .02, DH - .02, t, m, (sx * (DW / 2 - .015), DD / 2, LIFT), .002)
        box(key + " back", DW - .042, .01, DH - .025, t, m, (0, DD - .015, LIFT + .001), .002)
        box(key + " front", DW, .02, DH, t, BRASS, (0, -.009, 0), .006)                       # y -0.019 to 0.001
        # the edge behind the front: gold for a new write, grey for an old one (B16); its own material, so that each drawer has its own colour
        self.em = mat(key + " edge", (.10, .08, .06), .6, .35, emit=(0, 0, 0), es=0)
        _quiet(box(key + " edge", DW + .016, .006, DH + .01, t, self.em, (0, .006, .001), .003))
        lx = -.07 if slot else 0.0
        box(key + " label frame", .30, .006, .07, t, GOLD, (lx, -.024, .074), .002)           # y -0.027 to -0.021
        box(key + " label", .285, .004, .06, t, INK, (lx, -.031, .079), .001)                 # y -0.033 to -0.029
        self.lm = LABEL.copy(); self.lm.name = key + " label words"
        self.word = _words(label, .044, t, self.lm, (lx, -.037, .109))
        bpy.context.view_layer.update()
        if width(self.word) > .27: self.word.scale = (.27 / width(self.word),) * 3
        lathe(key + " knob stem", [(.008, 0), (.008, .02)], t, [BRASS], (lx, -.019, .030), n=12, smooth=False).rotation_euler = (math.pi / 2, 0, 0)
        ball(key + " knob", .016, t, GOLD, (lx, -.05, .030))
        self.slot = None
        if slot:
            self.slot = (.17, -.035, .08)                                                     # in front of the slot's face (y -0.027)
            _disc(key + " slot", .055, .004, t, INK, (.17, -.023, .08), n=32)
            lathe(key + " slot rim", [(.055, 0), (.065, 0), (.065, .006), (.055, .006)], t, [GOLD], (.17, -.0215, .08), n=32, smooth=False).rotation_euler = (math.pi / 2, 0, 0)
        self.tabs = []
        if sections:
            box(key + " divider", .01, DD - .04, DH - .03, t, m, (0, DD / 2, .01 + LIFT), .002)
            for i, w in enumerate(sections):
                x = (i - .5) * DW / 2
                tb = empty(f"{key} tab {i}", t); tb.location = (x, DD - .04, .10); self.tabs.append(tb)
                box(f"{key} tab plate {i}", .20, .006, .07, tb, _mat("card"), (0, 0, 0), .002)
                tw = _words(w, .034, tb, INK, (0, -.0045, .035), depth=.001)
                bpy.context.view_layer.update()
                if width(tw) > .18: tw.scale = (.18 / width(tw),) * 3
        self.x = 0.0

    def out(self, x):
        """x 0: shut; x 1: OUT out of the sleeve. The scene eases it: x = sm(seg(t, t0, t0 + SLIDE))."""
        self.x = x; self.tray.location = (0, -OUT * x, 0)
        return self

    def edge(self, c=None, x=1.0):
        """The edge colour: "gold" (a new write), "grey" (an old one) or None (dark). x fades it in."""
        b = dial(self.em, "Base Color"); es = dial(self.em)
        col = {"gold": (1, .62, .16), "grey": (.42, .42, .45)}.get(c, (.10, .08, .06))
        b.default_value = (*[lerp(.10 if i == 0 else .08 if i == 1 else .06, col[i], x) for i in range(3)], 1)
        dial(self.em, "Emission Color").default_value = (*col, 1); es.default_value = (2.0 if c == "gold" else .25 if c == "grey" else 0) * x
        return self

    def glint(self, x):
        """A short shine of the label words (a compare, a shut): x 0 to 1."""
        dial(self.lm).default_value = .55 + 4 * cl(x)
        return self

    def slot_at(self):
        """The middle of the token slot, in the units of the parent of the drawer (the rig by default). None without a slot."""
        if self.slot is None: return None
        return self._here(Vector(self.slot) + Vector((0, -OUT * self.x, 0)))

    def inside(self, i=0):
        """Where row card i stands in the open drawer (upright, its face to -y, bottom middle), in the units of the parent of the drawer."""
        return self._here(Vector((0, .05 + .03 * i - OUT * self.x, .01 + 2 * LIFT)))

    def mouth(self):
        """A point 0.25 in front of the opening, at its middle height: where a card comes from or goes to."""
        return self._here(Vector((0, -.25 - OUT * self.x, DH / 2)))

    def _here(self, p):
        """A point of the drawer in the units of its parent."""
        return self.e.matrix_basis @ p


# ---------------------------------------------------------------- the row card
class RowCard(Actor):
    """A cream card CW x CH that stands upright (its face to -y); the root is the middle of its bottom edge.
    A cover hangs over its face from the top edge; unfold(u) turns the cover up over the top and shows the three parts:
    the mini board (a green disc of radius 0.05 with micro cards), the log strip (0.20 x 0.02 with `marks` punched holes), and the
    brass version tag (0.07 x 0.04). The parts are always on the face; only the cover hides them, so nothing grows out of nothing."""
    def __init__(self, key, marks=9, version=42, table=("6C", "9H", "KS"), parent=None):
        super().__init__(key, (0, 0, 0), (0, 0, CH / 2), parent=parent)
        e = self.e; cm = _mat("card")
        box(key + " body", CW, .004, CH, e, cm, (0, 0, 0), .002)
        # the mini board
        _disc(key + " board", .042, .002, e, FELT, (-.06, -.002 - LIFT, .074), n=32)          # y -0.005 to -0.007
        for j, c in enumerate(table):
            o = cards.small(c, w=.020, h=.028, d=.0008)
            mc = _quiet(bpy.data.objects.new(f"{key} micro {j}", o)); bpy.context.scene.collection.objects.link(mc); mc.parent = e
            mc.rotation_mode = "XYZ"; mc.rotation_euler = (math.pi / 2, 0, (j - 1) * .25); mc.location = (-.06 + (j - 1) * .022, -.0108, .074)
        # the log strip with its holes
        box(key + " strip", .20, .0015, .02, e, _mat("tape"), (-.01, -.00575, .010), 0)       # y -0.005 to -0.0065
        self.holes = []
        for j in range(max(marks, 1)):
            h = _quiet(_disc(f"{key} hole {j}", .0045, .0008, e, _mat("hole"), (-.10 + .02 * j, -.0068, .020), n=12))
            self.holes.append(h)
        # the version tag
        box(key + " tag", .07, .003, .04, e, BRASS, (.075, -.0065, .054), .002)              # y -0.005 to -0.008
        self.digits = _words(str(version), .028, e, INK, (.075, -.0102, .074), depth=.001)
        # the cover: it hangs from a hinge at the top edge, in front of the parts
        self.hinge = empty(key + " hinge", e); self.hinge.location = (0, -.016, CH)
        box(key + " cover", CW, .003, CH, self.hinge, cm, (0, 0, -CH), .0015)
        self.n = len(self.holes)

    def unfold(self, u):
        """u 0: the cover is down (a plain card); u 1: the cover stands up over the card and the three parts show."""
        self.hinge.rotation_euler = (-math.pi * sm(u), 0, 0)
        return self

    def tag(self, v):
        """The version on the tag."""
        self.digits.data.body = str(v)
        return self

    def punch(self, k):
        """Shows the first k holes of the log strip."""
        for j, h in enumerate(self.holes): state.vis(h, j < k)
        return self

    def fly(self, t, t0, a, b, dur=FLIGHT, h=.40, s=1.0, rot=(0, 0, 0), turn=0.0):
        """Puts the card on its flight from a to b (rig units) at time t. Before t0 it stands at a, after the end at b.
        turn: half turns about z on the way (a write makes no turn). Returns the share 0 to 1."""
        p, u = arc(t, t0, a, b, dur, h)
        self.put(p, (rot[0], rot[1], rot[2] + math.pi * turn * sm(u)), s)
        return u


class Bundle(Actor):
    """The n row cards of one save, tied in one bundle by a gold ribbon, with a brass tag that shows the version (B17).
    The root is the middle of the bottom of the stack; the cards stand upright, faces to -y, 0.008 apart."""
    def __init__(self, key, n=5, version=41, parent=None):
        super().__init__(key, (0, 0, 0), (0, 0, CH / 2), parent=parent)
        e = self.e; cm = _mat("card"); rb = _mat("ribbon"); step = .008
        self.cards = [box(f"{key} card {i}", CW, .004, CH, e, cm, (0, (i - (n - 1) / 2) * step, 0), .0015) for i in range(n)]
        dy = n * step / 2 + .004
        # the ribbon: a loop around the stack, round the middle, 0.004 off the cards
        for nm, sx, sy, sz, at in (("front", .02, .0015, CH + .01, (0, -dy, -.005)), ("back", .02, .0015, CH + .01, (0, dy, -.005)),
                                   ("top", .02, 2 * dy + .0015, .0015, (0, 0, CH + .005)), ("foot", .02, 2 * dy + .0015, .0015, (0, 0, -.0065))):
            _quiet(box(f"{key} ribbon {nm}", sx, sy, sz, e, rb, at, 0))
        ball(key + " knot", .012, e, rb, (0, -dy - .008, CH * .62))
        tg = empty(key + " tag", e); tg.location = (0, -dy - .030, CH * .62 - .012); tg.rotation_euler = (math.radians(-8), 0, 0); self.tg = tg
        self.tm = mat(key + " tag", (.86, .58, .20), 1, .24, emit=(1, .05, .02), es=0)
        box(key + " tag plate", .09, .003, .05, tg, self.tm, (0, 0, -.05), .002)
        self.digits = _words(str(version), .034, tg, INK, (0, -.003 - LIFT, -.025), depth=.001)

    def tag(self, v):
        self.digits.data.body = str(v)
        return self

    def flash(self, x):
        """A red flash of the tag (a refused write): x 0 to 1."""
        dial(self.tm).default_value = 6 * cl(x)
        return self


# ---------------------------------------------------------------- the accounts rack
NACC = 7                        # BF149: seven accounts for each seeded city
RW, RD, RB = 1.30, .36, .20     # the rack: width, depth, body height (deep enough for the two rows of dolls)
AW, AH, AD = .16, .14, .20      # a small drawer
DOLL_S = .16                    # the small Moscow doll: the M8 doll at scale 0.16 (0.35 high)
TAG_W, TAG_H = .07, .035


class Accounts(Actor):
    """The rack of the seven accounts of one city (B18). The root is on the floor under the middle of the rack; the body stands on four legs
    `leg` high. Seven small drawers in a row; on the top over each drawer a brass seat with one small Moscow doll that wears a brass luggage tag on a
    ribbon. The dolls stand in two rows (front, back, front, ...), because the hats of two dolls side by side would touch.
    lines: the four lines of drawer 1, on a card that comes out of it. tags: the words of the seven tags. scroll: the words on the scroll.
    The scroll hangs from a rail on two posts at the rack's ends, behind and over the dolls, and unrolls 0.80 to +x."""
    S = 1.0                              # the size of the whole rack (B18 sets 1.6: its drawer card and tags must read)
    CARD_W = .95                         # the width of the card of drawer 1
    CARD_S = 1.0                         # the size of the card of drawer 1 (B18 sets 2.0)
    def __init__(self, key="accounts", loc=(0, 0, 0), leg=.50, lines=(), tags=(), scroll="", code=6, rot=(0, 0, 0), parent=None):
        super().__init__(key, loc, (0, -RD / 2, leg + RB), rot=rot, parent=parent)
        from . import citydolls
        e = self.e; wd = _mat("rack"); fr = _mat("front"); self.leg = leg
        self.body = b = empty(key + " body", e); b.location = (0, 0, leg)
        for sx in (-1, 1):
            for sy in (-1, 1): box(f"{key} leg", .04, .04, leg, e, wd, (sx * (RW / 2 - .05), sy * (RD / 2 - .05), 0), .006)
        box(key + " case", RW, RD, RB, b, wd, (0, 0, 0), .008)
        gap = (RW - NACC * AW) / (NACC + 1); self.xs = [-RW / 2 + gap + AW / 2 + i * (AW + gap) for i in range(NACC)]
        self.fronts, self.seats, self.dolls, self.wear = [], [], [], []
        for i, x in enumerate(self.xs):
            f = empty(f"{key} drawer {i + 1}", b); f.location = (x, -RD / 2, (RB - AH) / 2); self.fronts.append(f)
            box(f"{key} front {i + 1}", AW, .012, AH, f, fr, (0, -.006 - LIFT, 0), .004)
            box(f"{key} drawer box {i + 1}", AW - .02, AD - .01, AH - .02, f, wd, (0, AD / 2 - .01, .01), .002)
            ball(f"{key} pull {i + 1}", .012, f, BRASS, (0, -.016 - LIFT - .008, AH / 2))
            y = -.08 if i % 2 == 0 else .08                                              # two rows: the waists of two neighbours stay 0.02 apart
            st = empty(f"{key} seat {i + 1}", b); st.location = (x, y, RB); self.seats.append(st)
            _quiet(lathe(f"{key} seat ring {i + 1}", [(1e-4, 0), (.075, 0), (.075, .006), (1e-4, .006)], st, [BRASS], (0, 0, LIFT), n=32, smooth=False))
            d = citydolls.make(7, DOLL_S, plinth=False, parent=st); state.hidden(d.base); self.dolls.append(d)
            # the tag of each doll hangs on a ribbon over the front edge of the case, in front of the doll and over its drawer
            # (a ring round the doll would cut into it when it moves; gate G10)
            w = empty(f"{key} wear {i + 1}", b); w.location = (x, -RD / 2, RB); self.wear.append(w)
            _quiet(box(f"{key} ribbon top {i + 1}", .008, .018, .0015, w, _mat("ribbon"), (0, .009, LIFT), 0))
            _quiet(box(f"{key} ribbon {i + 1}", .008, .0015, .02, w, _mat("ribbon"), (0, -.012 - LIFT - .003, -.02 + .0015), 0))
            tg = empty(f"{key} tag {i + 1}", w); tg.location = (0, -.012 - LIFT - .008, -.016)
            box(f"{key} tag plate {i + 1}", TAG_W, .003, TAG_H, tg, BRASS, (0, 0, -TAG_H), .002)
            if i < len(tags) and tags[i]: _words(tags[i], .022, tg, INK, (0, -.003 - LIFT, -TAG_H / 2), depth=.001)
        # the card of drawer 1: four lines; it rises out of drawer 1 and stands left of the rack
        self.card = c = state.hidden(empty(key + " card", b))
        cw, ch = self.CARD_W, .40; self.cw = cw
        box(key + " card body", cw, .004, ch, c, _mat("card"), (0, 0, 0), .002)
        box(key + " card edge", cw + .02, .002, ch + .02, c, GOLD, (0, .003 + LIFT, -.01), .001)
        for j, s in enumerate(lines):
            _words(s, .074, c, INK, (-cw / 2 + .03, -.002 - LIFT, ch - .09 - j * .085), depth=.001, align="LEFT")
        # the scroll: two posts, a rail, a fixed end and a roll that moves to +x; the paper and the code lines show behind the roll
        sc = self.scroll_e = state.hidden(empty(key + " scroll", b)); sz0, sz1, sy = .66, .96, RD / 2 + .015
        for sx in (-1, 1): box(f"{key} post", .025, .025, sz1 + .04, sc, BRASS, (sx * (RW / 2 - .03), sy, 0), .004)
        lathe(key + " rail", [(.008, 0), (.008, RW - .06)], sc, [BRASS], (-(RW / 2 - .03), sy, sz1 + .03), n=12, smooth=False).rotation_euler = (0, math.pi / 2, 0)
        self.paper = box(key + " paper", 1.0, .002, sz1 - sz0, sc, _mat("tape"), (-.40, sy, sz0), 0)
        self.paper.data.transform(Matrix.Translation((.5, 0, 0)))                            # the left edge is the origin, so a scale in x unrolls it
        for x in (-.40,):
            lathe(key + " end", [(.018, 0), (.018, sz1 - sz0 + .02)], sc, [WOOD], (x - .016, sy, sz0 - .01), n=16, smooth=False)
        self.roll = lathe(key + " roll", [(.03, 0), (.03, sz1 - sz0 + .02)], sc, [_mat("tape")], (0, sy, sz0 - .01), n=24, smooth=False)
        self.head = _words(scroll, .12, sc, INK, (-.36, sy - .001 - LIFT, sz1 - .09), depth=.001, align="LEFT") if scroll else None
        self.head_end = -.36 + (width(self.head) if self.head else 0)
        self.code = []
        for j in range(code):
            wl = (.22, .34, .28, .40, .18, .30, .36, .24)[j % 8]; x0 = -.36 + (.04 if j % 3 else 0)
            o = _quiet(box(f"{key} code {j}", wl, .001, .016, sc, _mat("bar"), (x0 + wl / 2, sy - .001 - LIFT, sz0 + .03 + (code - 1 - j) * .028), 0))
            self.code.append((o, x0 + wl))
        self.sz = (sz0, sz1, sy)

    def pose(self, t=None, rise=1.0, dolls=1.0, unroll=0.0, card=0.0, idle=False):
        """rise: the rack rises from the floor (0 to 1). dolls: how many dolls stand (0 to 7, a share lands with a small hop).
        unroll: the scroll (0 to 1). card: drawer 1 opens and its card rises (0 to 1). t, idle: the idle of the dolls (off by default: a doll
        that rocks would cut its ribbon)."""
        self.put(self.loc + Vector((0, 0, -(self.leg + RB + .02) * (1 - sm(rise)) * self.S)), s=self.S, show=rise > 0)
        for i, (d, w) in enumerate(zip(self.dolls, self.wear)):
            u = cl(dolls - i)
            h = .12 * (1 - outb(u)) if u < 1 else 0.0
            d.set((0, 0, .006 + 2 * LIFT + max(h, 0)), 0.0, 1.0, show=u > 0)
            if t is not None and idle and u >= 1: d.idle(t)
            state.vis(w, u >= 1)
        f = self.fronts[0]; o = sm(seg(card, 0, .35)); f.location = (self.xs[0], -RD / 2 - .12 * o, (RB - AH) / 2)
        r = sm(seg(card, .25, 1))
        a = Vector((self.xs[0], -RD / 2 - .10, RB / 2)); b = Vector((-RW / 2 - .12 - .5 * self.cw * self.CARD_S, -RD / 2 - .02, RB + .10))
        self.card.location = a.lerp(b, r) + Vector((0, 0, .25 * 4 * r * (1 - r)))
        self.card.scale = (max(.05, r) * self.CARD_S,) * 3; state.vis(self.card, r > 0)
        self._scroll(unroll)
        return self

    def _scroll(self, u):
        state.vis(self.scroll_e, u > 0)
        if u <= 0: return
        sz0, sz1, sy = self.sz; L = .80 * sm(u); x = -.40 + L
        self.paper.scale = (max(L, 1e-3), 1, 1)
        self.roll.location = (x + .03, sy, sz0 - .01); self.roll.rotation_euler = (0, 0, -L / .03)
        if self.head: state.vis(self.head, x > self.head_end)
        for o, x1 in self.code: state.vis(o, x1 < x)

    def doll_at(self, i):
        """The top of the head of small doll i, in rig units (for a card that flies to it)."""
        from .actor import in_rig
        return in_rig(self.seats[i]) @ Vector((0, 0, .36))



# ---------------------------------------------------------------- the machine stage of B17 (from 20 s) and B18
# The places of the storyboard tables of B17 and B18 (rig units, floor z 0). B17 ends and B18 starts on this stage.
SERVER = Vector((-1.20, .80, 0))        # the blue server doll, 2.40 high
KERNEL = Vector((.30, -.20, 0))         # the gold kernel doll, 0.80 high
PUNCH = Vector((1.20, -.60, .50))       # the punch on a pedestal 0.50 high
REEL = Vector((4.20, -.60, .22))        # the reel of the tape (its axle)
TABLE = Vector((-3.20, -.80, 0))        # the brass game table with three bot shells
TABLE_R, TABLE_H = .36, .46
PUNCH_S = 2.2 * .80                     # the punch at stage scale 2.2 (machine.UNIT is 0.80)
SHELL_H = .80


class Journal:
    """The journal tape of machine.Tape on its own path: from under the punch along +x, over the pedestal edge, on the floor to the reel.
    A subclass of machine.Tape at stage scale 2.2: its holes, its records and spot() are those of the kit."""
    def __new__(cls, key="journal"):
        from . import machine

        class _J(machine.Tape):
            PITCH, HALF = .17, .115
            PTS = [(PUNCH.x - .34, PUNCH.y, .566), (PUNCH.x - .10, PUNCH.y, .566), (PUNCH.x + .12, PUNCH.y, .566), (PUNCH.x + .24, PUNCH.y, .556),
                   (PUNCH.x + .275, PUNCH.y, .48), (PUNCH.x + .285, PUNCH.y, .30), (PUNCH.x + .30, PUNCH.y, .10), (PUNCH.x + .40, PUNCH.y, .012),
                   (PUNCH.x + .80, PUNCH.y - .04, .006), (2.60, -.66, .006), (3.30, -.62, .006), (3.80, -.60, .006), (4.05, -.60, .03)]
            U0 = .24 + .10                  # the punch head stands 0.34 from the start of the tape

            def run(self, n, out=None):
                self._n.default_value = n; self._out.default_value = self.length if out is None else out; state.vis(self.e, True); return self
        j = _J()
        for m in j.e.data.materials:                      # the paper is a warm grey so that it does not burn out on the dark floor and the holes read
            b = m.node_tree.nodes["Principled BSDF"].inputs["Base Color"]
            if not b.links: b.default_value = (.50, .40, .26, 1.0)
        return j


class Table(Actor):
    """A brass game table on a pedestal with a felt top and up to `n` small cards on it (face up, one layer each, LIFT over the felt)."""
    def __init__(self, key, loc, cs, r=TABLE_R, h=TABLE_H):
        super().__init__(key, loc, (0, 0, h + .05), (0, 0, h * .7), lsize=.10, plate_at=(0, -r - .10, .06), tilt=.5)
        e = self.e; self.h = h
        lathe(key + " foot", [(.20, 0), (.20, .03), (.08, .07), (.05, .15), (.05, h - .10), (.12, h - .05), (r, h - .03), (r, h), (1e-4, h)], e, [BRASS], n=56)
        _quiet(lathe(key + " felt", [(1e-4, h + LIFT), (r - .03, h + LIFT), (r - .03, h + LIFT + .002), (1e-4, h + LIFT + .002)], e, [FELT], n=56, smooth=False))
        self.cards = []
        for i, c in enumerate(cs):
            a = i / max(len(cs), 1) * math.tau + .3; rr = .17 if len(cs) > 3 else .10
            o = bpy.data.objects.new(f"{key} card {c}", cards.small(c)); bpy.context.scene.collection.objects.link(o); o.parent = e; o.rotation_mode = "XYZ"
            o.location = (rr * math.sin(a), -rr * math.cos(a), h + LIFT + .002 + LIFT * (1 + i)); o.rotation_euler = (0, 0, a * .3); o.scale = (.55,) * 3
            _quiet(state.hidden(o)); self.cards.append(o)

    def show(self, k, pop=None):
        """Shows the first k cards (k may be a share: card i grows while k goes from i to i + 1). pop: None, or a scale for all."""
        for i, o in enumerate(self.cards):
            u = cl(k - i); state.vis(o, u > 0); s = .55 * (outb(u) if u < 1 else 1.0) * (1.0 if pop is None else pop); o.scale = (max(s, 1e-3),) * 3

    def spot(self, i):
        """Card i on the table, in rig units."""
        return self.e.matrix_basis @ self.cards[i].location


def shell(i, parent=None):
    """STAND-IN for turn.shell(i) of BP-H (kit/turn.py): the city doll i at 0.80 high with no plinth, lit. Switch to turn.shell when it lands."""
    from . import citydolls
    try:
        from . import turn
        return turn.shell(i)
    except ImportError:
        d = citydolls.make(i, SHELL_H / 2.2, plinth=False, parent=parent); state.hidden(d.base); return d
