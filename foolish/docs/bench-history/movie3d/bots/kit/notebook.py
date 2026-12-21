"""M15, the notebook: card memory. An open book on a music stand with one page for each seat.

The open spread shows 36 printed card places: one row for each suit (S, H, D, C from the top), one column for each rank (6 to A from the left).
Ranks 6 to 10 are on the left page, J to A on the right page. A strip at the bottom of a page holds cards out of the grid.

Use (seats count from 1, as the captions do):

    nb = notebook.Notebook(4, loc=(-1.6, -.3, .75), rot=(0, 0, math.radians(-10)), page=3)     # in build()
    nb.pin(3, "KS", 4.0, frm=(0.2, -1.5, .8))       # the card flies from frm in 0.5 s, then the pin drops in 0.15 s
    nb.stamp(2, "9H", 11.0)                         # the void stamp: the card with a red frame, a red bar over the higher cards of its suit
    nb.turn(2, 10.2)                                # a page turn of 0.4 s to the page of seat 2
    nb.strip(3, ["6S", "8D"], 3.6, grey=False)      # cards in the bottom strip, 0.15 s apart; grey=True for discards
    nb.pose(t, close=0.0)                           # in pose(), in every frame where the notebook is on stage

All events are made in build() (they make objects). pose() is a pure function of t and the events.
nb.spot(seat, card) and nb.strip_spot(seat, i) give rig points for flights to and from the page.
The Actor key is "notebook" by default; story.py plates and MUST_SEE use it."""
import math

import bpy
from mathutils import Quaternion, Vector

from . import cards, mats, state
from .actor import Actor, in_rig
from .ease import bump, outb, seg, sm
from .mats import BRASS, INK, LEATHER, hexc, mat
from .mesh import box, empty, lathe, lathe_mesh, obj, text

D = bpy.data

W, H = .60, .42                     # the open book
PW = .29                            # one page block
P = .012                            # height of the page surface over the cover
TILT = math.radians(55)             # the book leans back by this angle from the floor
CW, CH = .045, .062                 # a micro card
PITCH_X, PITCH_Y = .052, .072
ROW_Y = (.150, .078, .006, -.066)   # suits S, H, D, C
STRIP_Y = -.152                     # the bottom strip
LEFT_COLS = 5                       # ranks 6 to 10 on the left page
FLY = .5                            # a pin: the flight, then the drop
DROP = .15
TURN = .4
# Heights over the page surface (Alex: flat things sit 0.002 to 0.004 above a surface, never coplanar).
Z_PRINT = .002                      # the printed outlines
Z_UNDER = .004                      # the bottom of the stamp frame and bar
Z_CARD = .009                       # the centre of a micro card (0.002 thick): 0.002 over the frame top
Z_GREY = .012                       # the bottom of the grey film over a discard
Z_TURN = .002                       # the leaf and the turning halves over the page

# Seat colours when the scene gives none: grey-blue, cream, wine, gold (our seat). A scene passes the colours of the seat marks of its table.
SEATS = ("#6F84A0", "#E9DCC0", "#7A2338", "#D9A53A", "#2E8B57", "#7A3E9D", "#F08A24", "#1F4E9A")


def col_x(c):
    """The x of rank column c (0 is the 6) on the open spread."""
    return -.255 + c * PITCH_X if c < LEFT_COLS else .047 + (c - LEFT_COLS) * PITCH_X


def place(card):
    """(column, row) of a card on the page."""
    r, s = cards.index(card)
    return r, s


def pin_mesh(cache={}):
    if "pin" not in cache: cache["pin"] = lathe_mesh("pinhead", [(max(1e-4, .008 * math.sin(a / 6 * math.pi)), -.008 * math.cos(a / 6 * math.pi)) for a in range(7)], 12)
    return cache["pin"]


class Half:
    """The marks of one seat on one page (left or right). Its root pivots at the spine, on the page surface."""
    def __init__(self, name, parent):
        self.e = empty(name, parent)
        self.marks = []


class Notebook(Actor):
    def __init__(self, seats=4, key="notebook", loc=(0, 0, .75), rot=(0, 0, 0), page=1, colours=None, stand=True, plate=None, strip_label=None, lsize=.11):
        """seats: 2 to 8 pages. page: the seat whose page is open at t 0. plate: text for the brass plate on the closed cover (B16, B18).
        strip_label: small print over the bottom strip of each page (from story.py), or None."""
        super().__init__(key, loc, (0, -.05, 0), (0, 0, 0), rot=rot, lsize=lsize, plate_at=(0, -.30, -.36))
        e = self.e
        self.n, self.page0 = seats, page
        self.events = []                # (t0, kind, data); kind: "pin", "stamp", "strip", "turn"
        self.body = empty(key + " body", e); self.body.rotation_euler = (TILT, 0, 0)
        cols = [hexc(c) for c in (colours or SEATS[:seats])]
        paper = mat(key + " paper", hexc("#F1E6CC"), 0, .7)
        ink = mat(key + " print", hexc("#B39C74"), 0, .8)
        self.red = mat(key + " stamp", hexc("#C8102E"), 0, .45, .3, emit=hexc("#C8102E"), es=.15)
        self.grey = mat(key + " grey", hexc("#8A8A86"), 0, .6); self.grey.surface_render_method = "BLENDED"
        self.grey.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .55

        # The covers, the pages and the spine. The right half hangs on a hinge at the spine, so close() can fold it.
        b = self.body
        box(key + " coverL", .31, H + .02, .006, b, LEATHER, (-.155, 0, -.006), .003)
        box(key + " pagesL", PW, H, P + .002, b, paper, (-.003 - PW / 2, 0, -.002), .002)       # its foot sinks into the cover: no shared face
        # The hinge axis lies along the spine at the height of the page tops, so the right half folds over onto the left pages.
        # rside undoes the hinge height: parts under it keep the coordinates of the body.
        self.hinge = empty(key + " hinge", b); self.hinge.location = (0, 0, P + .001)
        self.rside = empty(key + " rside", self.hinge); self.rside.location = (0, 0, -P - .001)
        box(key + " coverR", .31, H + .02, .006, self.rside, LEATHER, (.155, 0, -.006), .003)
        box(key + " pagesR", PW, H, P + .002, self.rside, paper, (.003 + PW / 2, 0, -.002), .002)
        sp = lathe(key + " spine", [(.012, -H / 2 - .01), (.012, H / 2 + .01)], b, [LEATHER], (0, 0, -.003), n=12); sp.rotation_euler = (math.pi / 2, 0, 0)
        self._print(key, b, ink, range(LEFT_COLS), -1)
        self._print(key, self.rside, ink, range(LEFT_COLS, 9), 1)
        if strip_label:
            for side, par in ((-1, b), (1, self.rside)):
                t_ = text(strip_label, .018, par, ink, (side * .15, STRIP_Y + .042, P + Z_PRINT), rot=(0, 0, 0), depth=.0006); t_.visible_shadow = False
                state.LABELS.append((t_, strip_label, e))

        # The tabs: one for each seat on the top edge of the left page block, in the colour of the seat.
        self.tabs = []
        pitch = min(.065, .26 / seats)
        for i in range(seats):
            m = mat(f"{key} tab{i + 1}", cols[i], 0, .55, .2, emit=cols[i], es=0)
            o = box(f"{key} tab{i + 1}", .05 if pitch >= .06 else pitch * .8, .05, .004, b, m, (-.27 + i * pitch + .025, H / 2 + .005, P - .006), .004)        # its top 0.002 under the page top
            self.tabs.append((o, mats.dial(m)))

        # The leaf that turns: blank paper on both sides.
        self.leaf = empty(key + " leaf", b); self.leaf.location = (0, 0, P + Z_TURN)
        box(key + " leafpaper", PW, H - .004, .0008, self.leaf, paper, (.003 + PW / 2, 0, 0), 0)
        state.hidden(self.leaf)

        # One left and one right half of marks for each seat.
        self.pages = {}
        for s in range(1, seats + 1):
            L = Half(f"{key} p{s}L", b); L.e.location = (0, 0, P)
            R = Half(f"{key} p{s}R", self.rside); R.e.location = (0, 0, P)
            state.hidden(L.e); state.hidden(R.e)
            self.pages[s] = (L, R)

        if plate:
            pl = empty(key + " plate", self.rside); pl.location = (.15, 0, -.008)          # 0.002 off the outside of the cover
            box(key + " plateb", .30, .08, .004, pl, BRASS, (0, 0, 0), .001).rotation_euler = (0, math.pi, 0)
            t_ = text(plate, .032, pl, INK, (0, 0, -.0065), rot=(0, math.pi, 0), depth=.0015); state.LABELS.append((t_, plate, e))

        if stand: self._stand(key, e)

    # ------------------------------------------------------------ build helpers
    def _print(self, key, parent, m, columns, side):
        """The printed outlines of the card places of one page, and the line over the strip: one mesh."""
        V, F, lw = [], [], .0022
        def quad(x0, y0, x1, y1):
            k = len(V); V.extend([(x0, y0, P + Z_PRINT), (x1, y0, P + Z_PRINT), (x1, y1, P + Z_PRINT), (x0, y1, P + Z_PRINT)]); F.append((k, k + 1, k + 2, k + 3))
        for c in columns:
            x = col_x(c)
            for y in ROW_Y:
                x0, x1, y0, y1 = x - CW / 2 - .003, x + CW / 2 + .003, y - CH / 2 - .003, y + CH / 2 + .003
                quad(x0, y0, x1, y0 + lw); quad(x0, y1 - lw, x1, y1); quad(x0, y0, x0 + lw, y1); quad(x1 - lw, y0, x1, y1)
        x0, x1 = (-.28, -.02) if side < 0 else (.02, .28)
        quad(x0, STRIP_Y + .036, x1, STRIP_Y + .036 + lw)
        me = D.meshes.new(key + " print"); me.from_pydata(V, [], F); me.update()
        o = obj(key + (" printL" if side < 0 else " printR"), me, parent, [m]); o.visible_shadow = False
        return o

    def _stand(self, key, e):
        """A brass music stand: a ledge under the bottom edge of the book, a back plate, a pole and three feet on the floor."""
        z0 = -self.loc.z
        ly = -H / 2 * math.cos(TILT) - .012; lz = -H / 2 * math.sin(TILT) - .012
        box(key + " ledge", W + .04, .05, .012, e, BRASS, (0, ly, lz - .006), .004)
        box(key + " back", .24, .22, .008, self.body, mat(key + " backwood", hexc("#3A2616"), 0, .5), (0, -.02, -.016), .004)       # hidden behind the book
        top = lz - .01
        lathe(key + " pole", [(.012, 0), (.012, top - z0)], e, [BRASS], (0, .06, z0), n=12)
        for i in range(3):
            a = i / 3 * math.tau + math.pi / 2
            leg = box(key + " foot", .018, .30, .012, e, BRASS, (math.cos(a) * .14, .06 + math.sin(a) * .14, z0 + .003), .004)      # 0.003 over the floor plane of the toe (G10)
            leg.rotation_euler = (0, 0, a - math.pi / 2)
            lathe(key + " toe", [(1e-4, 0), (.02, 0), (.02, .015), (1e-4, .02)], e, [INK], (math.cos(a) * .28, .06 + math.sin(a) * .28, z0), n=10)

    def _card(self, half, card, name):
        o = obj(name, cards.small(card, CW, CH, .002), half.e)
        o.rotation_mode = "QUATERNION"; o.visible_shadow = False
        return state.hidden(o)

    def _half(self, seat, col):
        L, R = self.pages[seat]
        return L if col < LEFT_COLS else R

    # ------------------------------------------------------------ events (call in build)
    def pin(self, seat, card, t0, frm=None, s0=1.0):
        """card flies from frm (a rig point; None: it fades in at its place) to its place on the page of seat, 0.5 s; then a brass pin drops, 0.15 s (outb).
        s0 is the size of the card at frm against a micro card (a small card of 0.17 is about 3.8)."""
        c, r = place(card); h = self._half(seat, c)
        o = self._card(h, card, f"{self.key} pin {seat} {card}")
        p = obj(f"{self.key} pinhead {seat} {card}", pin_mesh(), h.e, [BRASS]); state.hidden(p)
        self.events.append((t0, "pin", dict(seat=seat, card=card, o=o, pin=p, at=Vector((col_x(c), ROW_Y[r], Z_CARD)), frm=None if frm is None else Vector(frm), s0=s0, h=h)))

    def stamp(self, seat, card, t0):
        """The void stamp: the seat held no card of this suit above card. The card shows with a red frame, and a red bar lies over the
        places of the higher ranks of the suit. It lands as a stamp in 0.15 s (outb)."""
        c, r = place(card); y = ROW_Y[r]; parts = []
        h = self._half(seat, c)
        o = self._card(h, card, f"{self.key} void {seat} {card}"); parts.append((o, h, Vector((col_x(c), y, Z_CARD))))
        fr = box(f"{self.key} voidframe {seat}", CW + .012, CH + .012, .001, h.e, self.red, (col_x(c), y, Z_UNDER), .0004); state.hidden(fr); parts.append((fr, h, Vector((col_x(c), y, Z_UNDER))))
        for side, cols in ((0, range(c + 1, LEFT_COLS)), (1, range(max(c + 1, LEFT_COLS), 9))):
            cols = list(cols)
            if not cols: continue
            hh = self.pages[seat][side]; x0, x1 = col_x(cols[0]) - CW / 2, col_x(cols[-1]) + CW / 2
            bar = box(f"{self.key} voidbar {seat} {side}", x1 - x0, .03, .002, hh.e, self.red, ((x0 + x1) / 2, y, Z_UNDER), .0006); state.hidden(bar)
            parts.append((bar, hh, Vector(((x0 + x1) / 2, y, Z_UNDER))))
        self.events.append((t0, "stamp", dict(seat=seat, parts=parts)))

    def strip(self, seat, cards_, t0, grey=True, gap=.15):
        """Cards in the bottom strip of a page, one each `gap` seconds (a pop of 0.2 s, outb). grey=True greys them: a discard."""
        out = []
        for i, card in enumerate(cards_):
            side = 0 if i < 5 else 1
            hh = self.pages[seat][side]; x = (-.255 + i * PITCH_X) if side == 0 else (.047 + (i - 5) * PITCH_X)
            o = self._card(hh, card, f"{self.key} strip {seat} {i}")
            g = None
            if grey:
                g = box(f"{self.key} stripgrey {seat} {i}", CW, CH, .001, hh.e, self.grey, (x, STRIP_Y, Z_GREY), 0); g.visible_shadow = False; state.hidden(g)
            out.append((o, g, Vector((x, STRIP_Y, Z_CARD)), t0 + i * gap))
        self.events.append((t0, "strip", dict(seat=seat, items=out)))

    def turn(self, seat, t0):
        """A page turn of 0.4 s from the page open before t0 to the page of seat."""
        self.events.append((t0, "turn", dict(seat=seat)))
        self.events.sort(key=lambda x: x[0])

    # ------------------------------------------------------------ places
    def spot(self, seat, card):
        """The rig point of the place of card on the page of seat, with the book open and at rest."""
        c, r = place(card)
        return in_rig(self.body) @ (Vector((col_x(c), ROW_Y[r], P + Z_CARD)))

    def strip_spot(self, seat, i):
        x = (-.255 + i * PITCH_X) if i < 5 else (.047 + (i - 5) * PITCH_X)
        return in_rig(self.body) @ Vector((x, STRIP_Y, P + Z_CARD))

    def page_at(self, t):
        """The seat whose page is open at t (the new page from the middle of a turn on)."""
        p = self.page0
        for t0, kind, d in self.events:
            if kind == "turn" and t >= t0 + TURN / 2: p = d["seat"]
        return p

    # ------------------------------------------------------------ the frame
    def pose(self, t, close=0.0, show=True):
        """Sets the notebook at time t. close: 0 open, 1 closed (the right half folds onto the left)."""
        self.put(show=show)
        if not show: return
        self.hinge.rotation_euler = (0, -math.pi * sm(close), 0)

        # Which pages are in sight, and the turn that runs now.
        page, turn = self.page0, None
        for t0, kind, d in self.events:
            if kind != "turn" or t < t0: continue
            if t < t0 + TURN: turn = (page, d["seat"], seg(t, t0, t0 + TURN))
            else: page = d["seat"]
        if turn:
            a_, b_, u = turn; a = math.pi * sm(u)
            L_a, R_a = self.pages[a_]; L_b, R_b = self.pages[b_]
            state.vis(L_a.e, True); state.vis(R_b.e, True)
            R_a.e.rotation_euler = (0, -a, 0); R_a.e.location = (0, 0, P + Z_TURN); state.vis(R_a.e, a < math.pi / 2)
            L_b.e.rotation_euler = (0, math.pi - a, 0); L_b.e.location = (0, 0, P + Z_TURN); state.vis(L_b.e, a >= math.pi / 2)
            self.leaf.rotation_euler = (0, -a, 0); state.vis(self.leaf, True)
        else:
            L, R = self.pages[page]; state.vis(L.e, close < .999); state.vis(R.e, close < .999)

        for i, (o, dial) in enumerate(self.tabs):
            on = (i + 1) == self.page_at(t)
            if on: o.location = (o.location.x, o.location.y + .012, o.location.z); dial.default_value = .6

        # The marks: each one is in sight from its time on, on its page.
        for t0, kind, d in self.events:
            if t < t0 or kind == "turn": continue
            if kind == "pin": self._pose_pin(t, t0, d)
            elif kind == "stamp":
                u = seg(t, t0, t0 + DROP); k = outb(u)
                for o, h, at in d["parts"]:
                    o.location = (at.x, at.y, at.z + .04 * (1 - k)); s = 1.25 - .25 * k; o.scale = (s, s, 1); state.vis(o, True)
            elif kind == "strip":
                for o, g, at, ti in d["items"]:
                    if t < ti: continue
                    k = outb(seg(t, ti, ti + .2)); s = max(.02, k)
                    o.location = at; o.scale = (s, s, s); state.vis(o, True)
                    if g is not None:
                        g.scale = (s, s, 1); state.vis(g, k >= 1)

    def _pose_pin(self, t, t0, d):
        o, p, at, h = d["o"], d["pin"], d["at"], d["h"]
        u = seg(t, t0, t0 + FLY)
        if d["frm"] is None or u >= 1:
            k = sm(seg(t, t0, t0 + .25)) if d["frm"] is None else 1
            o.location = at; o.scale = (max(.02, k),) * 3
        else:
            # The flight: a rig path from frm to the place, with an arc, then into the frame of the page half.
            m = in_rig(h.e); end = m @ at; k = sm(u)
            q = d["frm"].lerp(end, k) + Vector((0, 0, .35 * bump(u)))
            o.location = m.inverted() @ q
            lift = Quaternion(Vector((1, 0, 0)), -(1 - k) * TILT)            # flat on the table at the start, on the page at the end
            o.rotation_quaternion = lift
            s = d["s0"] + (1 - d["s0"]) * k; o.scale = (s, s, s)
        state.vis(o, True)
        if t >= t0 + FLY:
            v = outb(seg(t, t0 + FLY, t0 + FLY + DROP))
            p.location = (at.x, at.y + CH * .3, Z_CARD + .001 + .008 + .002 + .05 * (1 - v))      # the head rests 0.002 over the card
            state.vis(p, True)
