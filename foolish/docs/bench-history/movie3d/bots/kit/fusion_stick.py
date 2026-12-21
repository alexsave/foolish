"""M17 (STORYBOARD_BOTS.md 544-558): the pin, the difference rail with its tiles, the scale strip with the gold bar, and the stick.
BP-F owns this file. It adds its parts to the fusion stage of kit/fusion.py through fusion.PARTS:

    from kit import fusion, fusion_stick     # the import adds M17 to fusion.PARTS
    st = fusion.stage(kit, deals=...)        # st.m17 is the M17 of this stage
    m = st.m17
    m.rest(t)                                # in pose(): every M17 part at rest (the stick on its cushion, the rail and the strip down)

The rail, the strip and the signs are hidden until a scene raises them (m.rise(u)).
The stick lies on its cushion on Moscow's plinth from B07, so the scenes before B10 show it with no call.

Flat parts sit FLAT over their surfaces (rule "No collisions, no z-fighting"): never coplanar.
Units are rig units. 1 place is 3.00 on the strip (M17)."""
import math

import bpy
from mathutils import Matrix, Vector

from . import fusion, mats, state
from .ease import cl, lerp, outb, outc, seg, sm, smer
from .mats import BRASS, CREAM, GOLD, INK, LABEL, WOOD, hexc, mat
from .fusion import rod
from .mesh import ball, box, empty, lathe, lathe_mesh, link, obj, text
from .world import RIG

D = bpy.data

FLAT = .003                             # the gap between a flat part and the surface under it
PIN_K = 2.8                             # the pin at 1.6 times the sheet size (0.29 high): at 0.18 it is lost at 5 m
PER_PLACE = 3.00                        # metres on the strip for 1 place
R = fusion.RAIL17                       # y -1.30, z .20 (the top of the rail), x -3.00 to 3.00
S = fusion.STRIP17                      # y -1.85, z .12 (the top of the strip), zero at x -1.50, 4.00 long
SLOTS = fusion.WORLDS
RING_SY = .85                           # the pin ring is an ellipse: its inner wall (.13 * RING_SY) clears the stand block (.10 deep)
GLYPH_D = .002                          # the half depth of a "+" or "-" glyph (_text_data extrudes both ways)
TILE, TILE_H = .26, .09                 # a tile is 0.26 x 0.26, 0.09 high for each place of difference (sheet: 0.12; too small in FW and FF)
RAIL_D, STRIP_D = .34, .62
SLEN = 2.40                             # the strip: 0.8 places (STRIP17 says 4.00; the longest bar is 0.67 places, and FF sees x -2.6 to 2.6)              # the depth of the difference rail and of the scale strip
ROW_DY, ROW_DZ = .14, .02               # B11: row k of tiles sits 0.14 behind and 0.02 over row k - 1
ROWS = 6                                # B11 shows six rows of 12 worlds; the sign gives the real count
BAR_Y, STICK_Y = S["y"] + .135, S["y"] - .135
BAR_W, BAR_H, STICK_W, STICK_H = .22, .12, .22, .08          # F5: thick enough to read at 5.6 m
ON_STRIP = FLAT + .002 + FLAT           # the foot of the bar and the stick: FLAT over the top of the strip ticks (.002 high, their foot FLAT over the strip)
CUSHION_LEN = .50                       # the stick on the cushion is this long
CUSHION_R, CUSHION_ANG = 1.12, -68.0    # on Moscow's plinth (citydolls: radius 1.25 at scale 1), left of the card rack (which ends at 50 degrees)


def cushion_at():
    """The top centre of the cushion and its turn (radians), in rig units: on the plinth top of Moscow, along the rim."""
    k = fusion.MOSCOW_H / 2.2; a = math.radians(CUSHION_ANG); yaw = math.radians(fusion.MOSCOW_YAW)
    p = Vector((CUSHION_R * math.sin(a), -CUSHION_R * math.cos(a), 0)) * k
    p.rotate(Matrix.Rotation(yaw, 3, "Z"))
    return Vector((fusion.MOSCOW_AT[0] + p.x, fusion.MOSCOW_AT[1] + p.y, .12 * k + FLAT)), a + yaw + math.pi / 2

GOLD_HEX, BLACK_HEX, CREAM_HEX, RED_HEX = "#E2B33C", "#141012", "#F3E2BD", "#C8102E"

# The words that M17 carries. story.FUSION_WORDS wins over each of them.
WORDS = {"stick": "2 standard errors", "example": "an example with 12 worlds", "better": "better", "same": "the same", "worse": "worse",
         "pin": "the pin", "diff": "the difference, world by world", "kept": "kept", "changed": "changed: the noisy pick is played"}


def _tile_mesh(name, w, h):
    """A box w x w x h with its foot at z 0 and soft edges made in the mesh (no modifier: 108 tiles stay cheap)."""
    b = w / 2; c = .008
    V = [(-b + c, -b, 0), (b - c, -b, 0), (b, -b + c, 0), (b, b - c, 0), (b - c, b, 0), (-b + c, b, 0), (-b, b - c, 0), (-b, -b + c, 0)]
    V += [(x, y, h) for x, y, _ in V]
    F = [tuple(range(7, -1, -1)), tuple(range(8, 16))] + [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)]
    me = D.meshes.new(name); me.from_pydata(V, [], F)
    return me


def _text_data(s, size, m, depth=.002):
    from .mesh import FONTB
    c = D.curves.new("t_" + s, "FONT"); c.body = s; c.size = size; c.font = FONTB; c.extrude = depth; c.align_x = "CENTER"; c.align_y = "CENTER"; c.resolution_u = 3; c.materials.append(m)
    return c


class Pin:
    """A drawing pin: a gold head (a ball flattened to radius 0.035 x 0.02) on a red shaft (radius 0.008, 0.16 long); 0.18 high.
    Its origin is the tip of the shaft. drive(at, u): it comes down 0.5 from above (u 0 to 1 over 0.25 s, outb); lift(at, u) takes it out."""
    def __init__(self, key, red):
        self.e = state.hidden(empty(key, RIG)); self.e.scale = (PIN_K,) * 3
        obj(key + " shaft", lathe_mesh(key + " shaft", [(1e-4, 0), (.004, .01), (.008, .02), (.008, .16), (1e-4, .16)], 12), self.e, [red])
        h = ball(key + " head", .06, self.e, GOLD, (0, 0, .16 + .03)); h.scale = (1, 1, .03 / .06)
        self.ring = state.hidden(lathe(key + " ring", [(.13, 0), (.19, 0), (.19, .008), (.13, .008)], RIG, [GOLD], n=40))

    def drive(self, at, u, depth=.02):
        """u 0: 0.5 over its place; u 1: the tip is `depth` inside the stand. The gold base ring grows round the stand with it."""
        if u <= 0: return
        at = Vector(at); self.e.location = at + Vector((0, 0, -depth + .5 * (1 - outb(u)))); self.e.scale = (PIN_K,) * 3; state.vis(self.e, True)

    def base(self, foot, u):
        """The gold ring round the foot of the stand, FLAT over the step."""
        if u <= 0: return
        self.ring.location = Vector(foot) + Vector((0, 0, FLAT)); self.ring.scale = (1, RING_SY, 1); state.grow(self.ring, outb(u))
        self.ring.scale = (outb(u), RING_SY * outb(u), 1)

    def lift(self, at, u, depth=.02):
        """It comes out and goes up 0.6 (u 0 to 1 over 0.3 s), then hides."""
        if u >= 1: state.vis(self.e, False); return
        self.e.location = Vector(at) + Vector((0, 0, -depth + .6 * sm(u))); self.e.scale = (PIN_K,) * 3; state.vis(self.e, True)


class Tile:
    """One tile: a gold box with "+", a black box with "-", or a flat cream disc. Its origin is the middle of its foot."""
    def __init__(self, key, parts):
        self.e = state.hidden(empty(key, RIG)); gm, bm, dm, plus, minus = parts
        self.gold = obj(key + " g", gm, self.e); self.black = obj(key + " b", bm, self.e); self.disc = obj(key + " d", dm, self.e)
        self.plus = link(D.objects.new(key + " +", plus), self.e); self.minus = link(D.objects.new(key + " -", minus), self.e)
        for o in (self.gold, self.black, self.disc, self.plus, self.minus): state.hidden(o)

    def set(self, d, loc, s=1.0, fade=1.0):
        """Shows the tile of difference d at loc. d > 0: gold, d places high; d < 0: black; 0: the cream disc."""
        self.e.location = loc; k = max(1e-3, s * fade)
        if d > 0: o = self.gold
        elif d < 0: o = self.black
        else: o = self.disc
        o.scale = (1, 1, abs(d) if d else 1); state.vis(o, True)
        g = self.plus if d > 0 else self.minus if d < 0 else None
        if g is not None: g.location = (0, 0, TILE_H * abs(d) + FLAT + GLYPH_D); state.vis(g, True)      # the glyph foot is FLAT over the box top
        self.e.scale = (k, k, k); state.vis(self.e, fade > 1e-3)


class M17:
    """Every M17 part of one fusion stage."""
    def __init__(self, st):
        self.st = st; w = dict(WORDS); w.update(getattr(st.kit.story, "FUSION_WORDS", {}) or {}); self.words = w
        red = mat("pin red", hexc(RED_HEX), 0, .3, 1)
        self.pins = [Pin("pin quiet", red), Pin("pin noisy", red)]
        # The difference rail: a wooden strip 6.00 x 0.16 x 0.03 on four short posts; its top is at R["z"].
        self.rail = state.hidden(empty("difference rail", RIG)); state.name("difference rail", self.rail)
        z = R["z"]
        box("diff strip", 6.0, RAIL_D, .03, self.rail, WOOD, (0, R["y"], z - .03), .006)
        for sx in (-1, 1):
            for sy in (-1, 1):
                lathe(f"diff post{sx}{sy}", [(.02, 0), (.02, z - .03)], self.rail, [WOOD], (sx * 2.9, R["y"] + sy * .12, 0), n=12)
        sm_ = mats.mat("slot", hexc("#6B4226"), 0, .6)
        for i in range(SLOTS):          # a dark slot plate under each world; the tiles stand FLAT over it
            box(f"diff slot {i + 1}", TILE + .03, TILE + .03, .002, self.rail, sm_, (self.slot_x(i), R["y"], z + FLAT), 0)
        self.shelves = []                                                     # B11: one thin shelf for each row of tiles behind the rail
        for k in range(1, ROWS):
            self.shelves.append(state.hidden(box(f"diff shelf {k}", 6.0, ROW_DY, .02, RIG, WOOD, (0, R["y"] + RAIL_D / 2 + ROW_DY * (k - .5), z + ROW_DZ * k - .02), .004)))
        # The legend: a small ink lectern left of the scale strip (the rail's ends are out of the frame of FF), its top as high as the strip.
        LEG = .95
        INKM = mat("ink matte", hexc("#17100F"), 0, .95, 0)          # F5: INK is glossy and the lamp whites it out; a rough board keeps its words dark
        self.legend = state.hidden(empty("diff legend", RIG)); self.legend.location = (S["zero"] + SLEN + .25 + LEG / 2, S["y"], 0); state.name("legend", self.legend)
        gm = mat("tile gold", hexc(GOLD_HEX), .6, .38, emit=hexc(GOLD_HEX), es=.25); bm = mat("tile black", hexc(BLACK_HEX), 0, .3, 1)
        cm = mat("tile cream", hexc(CREAM_HEX), 0, .45, .3)
        box("legend board", LEG, .56, .03, self.legend, INKM, (0, 0, S["z"] - .03), .01)
        for sx in (-1, 1):
            for sy in (-1, 1): rod(f"legend leg{sx}{sy}", .015, S["z"] - .03, self.legend, BRASS, (sx * (LEG / 2 - .05), sy * .22, 0))
        self.legend_text = {}
        for j, (m, key) in enumerate(((gm, "better"), (cm, "same"), (bm, "worse"))):
            box(f"legend chip {key}", .13, .13, .03, self.legend, m, (-LEG / 2 + .12, -.17 * (j - 1), S["z"] + FLAT), .006)
            self.legend_text[key] = text(w[key], .15, self.legend, LABEL, (-LEG / 2 + .24, -.17 * (j - 1), S["z"] + FLAT + .005), rot=(0, 0, 0), depth=.003, align="LEFT")
        # The sign "an example with 12 worlds": upright, at the left end of the rail, inside the frame of FF.
        self.sign = state.hidden(empty("diff sign", RIG)); self.sign.location = (fusion.RAIL_X0 - .02, R["y"] - RAIL_D / 2 - .05, 0)
        rod("diff sign post", .02, z + .12, self.sign, BRASS, (0, .03, 0))
        box("diff sign rim", 1.84, .02, .30, self.sign, GOLD, (0, .02, z + .12), .006)
        box("diff sign board", 1.80, .03, .26, self.sign, INKM, (0, 0, z + .14), .008)
        self.sign_text = text(w["example"], .13, self.sign, LABEL, (0, -.015 - FLAT, z + .23), depth=.003)
        # The verdict sign at the right end of the strip: "kept" or "changed: ...". say(key) picks its words.
        self.verdict = state.hidden(empty("verdict sign", RIG)); self.verdict.location = (S["zero"] + 1.6, S["y"] - STRIP_D / 2 - .62, 0)
        state.name("verdict", self.verdict)
        # It stands low in front of the strip, its board tilted back 40 degrees, so that it hides nothing of the strip or the rail.
        pan = empty("verdict panel", self.verdict); pan.location = (0, 0, .05); pan.rotation_euler = (math.radians(-40), 0, 0)
        self.verdict_text = text(w["kept"], .21, pan, LABEL, (0, -.015 - FLAT, .15), depth=.004)
        box("verdict board", 2.60, .03, .30, pan, INKM, (0, 0, .0), .008)
        box("verdict rim", 2.64, .02, .34, pan, GOLD, (0, .02, -.02), .006)
        for sx in (-1, 1): rod(f"verdict post{sx}", .015, .05, self.verdict, BRASS, (sx * 1.2, .0, 0))
        self.count = state.hidden(text("", .06, RIG, LABEL, (0, R["y"] - .30, z + .02), depth=.004))    # B11: the real number of worlds
        # The tiles: 12 x 3 for B10, 12 x ROWS for B11, one pool.
        gmesh, bmesh = _tile_mesh("tile g", TILE, TILE_H), _tile_mesh("tile b", TILE, TILE_H)
        plus, minus = _text_data("+", .24, INK), _text_data("-", .28, CREAM)
        gmesh.materials.append(gm); bmesh.materials.append(bm)
        r = TILE / 2; dmesh = lathe_mesh("tile d", [(1e-4, 0), (r - .006, 0), (r, .005), (r, .014), (r - .006, .02), (1e-4, .02)], 32); dmesh.materials.append(cm)
        self.tiles = [Tile(f"tile {j}", (gmesh, bmesh, dmesh, plus, minus)) for j in range(SLOTS * ROWS)]
        # The scale strip: cream lacquer 4.00 x 0.20 x 0.02, ticks each 0.1 place, the zero mark taller.
        self.strip = state.hidden(empty("scale strip", RIG)); state.name("scale strip", self.strip)
        x0, x1 = S["zero"], S["zero"] + SLEN
        box("strip board", SLEN + .1, STRIP_D, .025, self.strip, mats.mat("strip cream", hexc(CREAM_HEX), 0, .45, .5), ((x0 + x1) / 2, S["y"], S["z"] - .025), .006)
        for sx in (-1, 0, 1):
            for sy in (-1, 1): rod(f"strip leg{sx}{sy}", .015, S["z"] - .025, self.strip, BRASS, ((x0 + x1) / 2 + sx * (SLEN / 2 - .05), S["y"] + sy * (STRIP_D / 2 - .05), 0))
        for j in range(int(SLEN / (PER_PLACE * .1)) + 1):
            x = x0 + j * PER_PLACE * .1
            box(f"strip tick {j}", .02 if j else .035, .09 if j else STRIP_D - .02, .002, self.strip, INK, (x, S["y"] + (STRIP_D / 2 - .055 if j else 0), S["z"] + FLAT), 0)
        # The gold bar: unit length along +x, a red-glow tip and a gold arrow over its end.
        self.bar = state.hidden(empty("mean bar", RIG)); state.name("mean bar", self.bar)
        bgm = mat("bar gold", hexc(GOLD_HEX), .6, .38, emit=hexc(GOLD_HEX), es=.7)          # F5: a brighter gold than the tiles, so it reads on the cream strip
        self.bar_body = box("bar body", 1.0, BAR_W, BAR_H, self.bar, bgm, (.5, 0, 0), .0)
        tm = mat("bar tip", hexc(GOLD_HEX), 1, .22, emit=(1, .1, .05), es=0.0); self.tip_glow = mats.dial(tm)
        self.tip = box("bar tip", .03, BAR_W + .008, BAR_H + .006, self.bar, tm, (0, 0, 0), .004)
        self.arrow = obj("bar arrow", D.meshes.new("bar arrow"), self.bar, [bgm])
        self.arrow.scale = (2, 2, 2)
        self.arrow.data.from_pydata([(-.05, -.01, .17), (.05, -.01, .17), (0, -.01, .09), (-.05, .01, .17), (.05, .01, .17), (0, .01, .09)], [],
                                    [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
        # The stick: a brass ruler 0.06 x 0.02, unit length along +x; an end cap with one notch; the words on its top.
        self.stick = empty("stick", RIG); state.name("stick", self.stick)
        brass = mat("stick brass", (.86, .58, .20), 1, .24, emit=(.86, .58, .20), es=.25)
        self.stick_body = box("stick body", 1.0, STICK_W, STICK_H, self.stick, brass, (.5, 0, 0), .0)
        self.cap = empty("stick cap", self.stick)
        box("stick cap body", .07, STICK_W + .05, STICK_H + .04, self.cap, brass, (.02, 0, 0), .004)
        nm = mat("notch", hexc(CREAM_HEX), 0, .4, emit=(1, .92, .75), es=0.0); self.notch_glow = mats.dial(nm)
        box("stick notch", .035, STICK_W * .8, .006, self.cap, nm, (.02, 0, STICK_H + .04 + FLAT), 0)
        self.stick_words = text(w["stick"], .15, self.stick, INK, (0, 0, STICK_H + FLAT), rot=(0, 0, 0), depth=.002)
        at, rz = cushion_at(); self.cushion_rz = rz
        self.cushion = lathe("stick cushion", [(1e-4, 0), (.07, 0), (.08, .015), (.075, .03), (1e-4, .034)], RIG,
                             [mat("cushion", hexc("#8E1B2A"), 0, .8, 0)], at, n=24)
        self.cushion.scale = (CUSHION_LEN / .16 * 1.1, 1, 1); self.cushion.rotation_euler = (0, 0, rz)
        self.at_rest()

    # -------------------------------------------------- places
    def slot_x(self, i): return fusion.RAIL_X0 + fusion.RAIL_DX * i
    def slot(self, i, row=0, top=0.0):
        """Where the foot of a tile in slot i of row `row` stands."""
        if row == 0: return Vector((self.slot_x(i), R["y"], R["z"] + 2 * FLAT + .002 + top))        # on the slot plate
        return Vector((self.slot_x(i), R["y"] + RAIL_D / 2 + ROW_DY * (row - .5), R["z"] + ROW_DZ * row + FLAT + top))   # on shelf `row`
    def strip_x(self, places): return S["zero"] + PER_PLACE * places

    # -------------------------------------------------- the pose
    def rest_start(self):
        """The left end of the stick on its cushion, and its turn."""
        at, rz = cushion_at(); d = Vector((math.cos(rz), math.sin(rz), 0))
        return at - d * (CUSHION_LEN / 2) + Vector((0, 0, .034 + FLAT)), rz

    def at_rest(self):
        """The stick on its cushion: CUSHION_LEN long, centred on the cushion top."""
        p, rz = self.rest_start(); self.lay_stick(CUSHION_LEN, p, top=True); self.stick.rotation_euler = (0, 0, rz)

    def rise(self, u):
        """The rail, the strip and the signs come up out of the floor (0.5 s, outb)."""
        if u <= 0: return
        dz = -.4 * (1 - outb(u))
        for o in (self.rail, self.strip, self.legend):
            state.vis(o, True); o.location.z = dz

    def drop(self, j, i, d, t, t0, row=0, dur=.2):
        """Tile j falls 0.30 into slot i of `row` from t0 (dur s, outb). Returns True when it is in sight."""
        x = seg(t, t0, t0 + dur)
        if x <= 0: return False
        self.tiles[j].set(d, self.slot(i, row) + Vector((0, 0, .30 * (1 - outb(x)))), s=min(1.0, 4 * x)); return True

    def lay_stick(self, length, at, u=1.0, glow=0.0, top=False):
        """The stick from `at` along +x, `length` long. glow lights the notch cream (0 to 1). top: the words lie on the stick even when it is short
        (on the cushion, where the strip after the cap is Moscow's body)."""
        L = max(1e-3, length); self.stick.location = at
        self.stick_body.scale = (L, 1, 1); self.stick_body.location.x = L / 2; self.cap.location = (L, 0, 0)      # box() is centred on its origin
        # The words lie on the stick when they fit; on a short stick they lie on the strip after the cap.
        k = .8 if (L < .8 and top) else 1.0 if L >= .8 else 1.4; self.stick_words.scale = (k, k, k)          # on the short stick of the cushion the words stay inside its ends
        if L >= .8 or top: self.stick_words.location = (L / 2, 0, STICK_H + FLAT + .003); self.stick_words.data.align_x = "CENTER"
        else: self.stick_words.location = (L + .06, 0, FLAT + .003); self.stick_words.data.align_x = "LEFT"
        self.notch_glow.default_value = 3.0 * glow
        state.vis(self.stick, True)

    def stick_on_strip(self, length, u=1.0, frm=None, glow=0.0):
        """The stick flies from `frm` (or 0.6 over its place) and lies on the strip from zero (outb). frm is the start of its left end."""
        dst = Vector((S["zero"], STICK_Y, S["z"] + ON_STRIP)); turn = frm is not None
        if frm is None: frm = dst + Vector((0, 0, .6))
        frm = Vector(frm); x = cl(u)
        p = frm.lerp(dst, sm(x)) + Vector((0, 0, .45 * math.sin(math.pi * x) * (frm - dst).length / 6))
        if u >= 1: p = dst
        self.lay_stick(length, p, glow=glow)
        rz = self.rest_start()[1] if turn else 0.0
        self.stick.rotation_euler = (0, 0, rz * (1 - sm(x)))

    def show_bar(self, length, glow=0.0, u=1.0):
        """The gold bar from zero, `length` places long (length * 3.00 m); glow lights its tip red. u grows it from zero."""
        L = max(1e-3, PER_PLACE * length * u)
        self.bar.location = (S["zero"], BAR_Y, S["z"] + ON_STRIP); self.bar_body.scale = (L, 1, 1); self.bar_body.location.x = L / 2
        self.tip.location = (L - .013, 0, .0015); self.arrow.location = (L, 0, -.03); self.tip_glow.default_value = 4.0 * glow
        state.vis(self.bar, L > 2e-3)


    def say(self, key, u):
        """The verdict sign with the words of `key` ("kept" or "changed"), or with the words themselves; u grows it."""
        if u <= 0: return
        self.verdict_text.data.body = self.words.get(key, key); state.grow(self.verdict, outb(u))

    def words_from(self, plates):
        """The words of the rail sign and the legend from the scene's plates (story.py): example_sign, legend_gold, legend_cream, legend_black."""
        for p in plates:
            if p.obj == "example_sign": self.sign_text.data.body = p.text
            for k, key in (("legend_gold", "better"), ("legend_cream", "same"), ("legend_black", "worse")):
                if p.obj == k: self.legend_text[key].data.body = p.text


def _add(st):
    st.m17 = M17(st)


if _add.__name__ not in [f.__name__ for f in fusion.PARTS]:
    fusion.PARTS.append(_add)
