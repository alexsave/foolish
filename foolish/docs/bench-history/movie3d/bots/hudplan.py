"""The plan of the lettering pass: what is on screen at time t of a scene, as plain data. Needs no Blender.
hud.py draws the plan. The plan of a frame is the whole input of the picture, so two frames with the same plan are the same picture:
hud.py renders each distinct plan once (STORYBOARD 4.4 to 4.7; zones.py holds the places).

    items(scene, t)    the things on screen at t: a tuple of (slot, body, x, y, z, rx, ry, rz, scale), rounded to the pixel
    specs(scene)       slot -> Spec: what the slot is, fixed for the scene
    key(scene, t)      a short hash of the plan and the settings of the look: the name of the picture
Units are those of the lettering camera: 16 x 9, 1 unit is 120 pixels."""
import hashlib
import math
import os
import sys
from collections import namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import facts  # noqa: E402
import story  # noqa: E402
from kit import zones  # noqa: E402
from kit.ease import cl, inc, outb, outc, seg  # noqa: E402

PLATE_KINDS = zones.PLATE_KINDS          # stage lettering on props (mesh.letter); the HUD does not draw it, G4 measures it
Spec = namedtuple("Spec", "kind size align mat depth")      # kind: text, wire or bead. mat: gold, cream, era, red or amber

IN, OUT = .6, .35               # the swing in and the swing out, seconds; both are inside the window of the text
CAP_IN, CAP_OUT = .5, .3
LABEL_LATE, LINE_LATE = .10, .08
LONG_ROLL = 5.0                 # a number that runs this long or longer is a clock
ROLL_AT = .25                   # a number starts to run this long after its text starts
BEAD_IN = .30
PX = 1 / 240                    # positions are rounded to half a pixel at full size, turns to a quarter of a degree
RAD = math.radians(.25)

CARD_X, CARD_JOB, CARD_TEXT = 2.55, 2.55, 3.95          # the left edges in the card
CARD_NAME_Y, CARD_TOP, CARD_PITCH, CARD_GAP = 2.28, 1.62, .58, .06
CARD_SIZE, CARD_NAME_SIZE, CARD_ROW_AT, CARD_ROW_STEP = .45, .68, .2, .45      # zones.GLYPH: body and title        # the rows light with the five notes of the sound

DATE_ZONES = ("DATE",)

# The band behind a caption, as the subtitles of a good film: a soft dark patch that is as wide and high as the lines plus a margin.
# BAND_PEAK is the alpha in the lettering picture. grade.sh puts two blurred black copies of the picture under it (alpha .85 and .95),
# so 1 - (1 - .85 a)(1 - .95 a)(1 - a) is the alpha that the viewer sees: .53 for a = .24.
BAND_ZONES = ("CAP",)
BAND_PEAK = .24
BAND_PAD = (.50, .18)           # the flat middle goes this far past the letters, in x and in y
BAND_FEATHER = (1.10, .50)      # then the alpha falls to 0 over this distance
BAND_STEPS = 32                 # the fade has this many levels


def q(v, step=PX): return round(v / step) * step


def swing(u, v, d, size=None):
    """The place and turn of a thing that swings in (u 0 to 1) and out (v 0 to 1). d: -1 from the left, 1 from the right, 0 grows at its place."""
    if d:
        return (d * ((1 - u) * 5 + v * 9), 0.0, (1 - u) * 3 + v * 3), (math.radians(-4), d * math.radians(-9 - 80 * (1 - u) - 60 * v), 0.0), 1.0
    s = max(1e-3, u * (1 - inc(v)))
    return (0.0, 0.0, 0.0), (0.0, (1 - u) * 1.5 + v * 1.5, 0.0), s


def era(k): return None if k is None else 0 if k == 0 else 1 if k < 8 else 2 if k < 10 else 3


def tag_of(s):
    return next((x.text for x in s.texts if x.zone == "TAG"), "")


def number(x, t):
    """The body of a running number at t: it counts up with a slow end, and it is the printed text when it stops."""
    v0, v1, roll, fmt = x.roll
    if roll >= LONG_ROLL: return fmt.format(v0 + (v1 - v0) * seg(t, x.t0, x.t0 + roll))      # a clock: it runs evenly, with the action
    a = x.t0 + ROLL_AT
    return fmt.format(v0 + (v1 - v0) * outc(seg(t, a, a + roll)))


def specs(s):
    """Every slot that the scene can show."""
    out = {}
    tag = tag_of(s)
    for i, x in enumerate(s.texts):
        z = zones.ZONES[x.zone]
        if x.zone in BAND_ZONES: out[("b", i)] = Spec("band", z["size"], z["align"], "band", 0)
        for j, (_, _, _, size, align) in enumerate(zones.lines(x, tag)):
            out[("t", i, j)] = Spec("text", size, align, "era" if x.colour == "era" else "gold" if x.colour == "gold" else "cream", .06)
    if getattr(s, "card", None):
        out[("c", "panel")] = Spec("panel", 0, 0, "panel", 0)
        out[("c", "name")] = Spec("text", CARD_NAME_SIZE, -1, "era", .06)
        for r, (job, lines) in enumerate(s.card.lines):
            out[("c", r, "job")] = Spec("text", CARD_SIZE, -1, "gold", .06)
            out[("c", r, "text")] = Spec("text", CARD_SIZE, -1, "cream", .06)
    if has_rail(s):
        seats = bead_seats(s); c = zones.COUNT
        out[("r", "count")] = Spec("text", c["size"], c["align"], "cream", .06)
        for j, (x0, x1, _) in enumerate(zones.wires(len(seats))): out[("r", "wire", j)] = Spec("wire", x1 - x0, 0, "gold", 0)
        for i, (x, y, r, red, _) in enumerate(seats):
            out[("r", i)] = Spec("bead", r, 0, "red" if red else "amber", 0)
    return out


def has_rail(s): return bool(getattr(s, "rail", None)) and getattr(s, "k", None) is not None


def bead_seats(s):
    """[(x, y, radius, is_red, time)] for the rail of the scene: red beads first, as on the necklace; a bead drops in at the end of its trip."""
    if not has_rail(s): return []
    red, amber = (len(x) for x in facts.TRIPS[s.k])
    seats = zones.rail(red + amber)
    hops = sorted((h for h in s.hops if h.colour in ("red", "amber")), key=lambda h: (h.colour != "red", h.n))
    return [(x, y, r, h.colour == "red", h.t1) for (x, y, r), h in zip(seats, hops)]


def window(a, b, t, i, o):
    """(u, v) of a swing: in during [a, a + i], out during [b - o, b]."""
    return outb(seg(t, a, a + i)), inc(seg(t, b - o, b))


def put(out, slot, body, off, rot, sc, x, y):
    out.append((slot, body, q(x + off[0]), q(y + off[1]), q(off[2]), q(rot[0], RAD), q(rot[1], RAD), q(rot[2], RAD), round(sc * 256) / 256))


def items(s, t):
    out = []; tag = tag_of(s)
    for i, x in enumerate(s.texts):
        if not x.t0 <= t < x.t1 + 1e-9: continue
        cap = x.zone == "CAP"; zi, zo = (CAP_IN, CAP_OUT) if cap else (IN, OUT)
        d = zones.ZONES[x.zone]["align"]
        if x.zone in BAND_ZONES:
            u, v = window(x.t0, x.t1, t, zi, zo); fade = round(min(1.0, u) * (1 - v) * BAND_STEPS) / BAND_STEPS
            ls = zones.lines(x, tag)
            if fade > 0: put(out, ("b", i), f"{fade:.4f}", (0.0, 0.0, 0.0), (0, 0, 0), 1.0, ls[0][1], (ls[0][2] + ls[-1][2]) / 2)
        ls = zones.lines(x, tag)
        for j, (str_, px, py, size, align) in enumerate(ls):
            late = (LABEL_LATE if x.label and j == len(ls) - 1 else LINE_LATE * j)
            a = x.t0 + late
            if t < a: continue
            u, v = window(a, x.t1, t, zi, zo)
            body = number(x, t) if x.roll and j == 0 else str_
            off, rot, sc = swing(u, v, align)
            put(out, ("t", i, j), body, off, rot, sc, px, py)
    c = s.card
    if c and c.t0 <= t < c.t1:
        v = inc(seg(t, c.t1 - OUT, c.t1))
        off, rot, sc = swing(outb(seg(t, c.t0, c.t0 + IN)), v, 1)
        b = zones.CARD_BOX
        put(out, ("c", "panel"), "", off, rot, sc, (b[0] + b[2]) / 2 + .1, (b[1] + b[3]) / 2)     # a dark plate: the card reads on any picture
        put(out, ("c", "name"), c.name, off, rot, sc, CARD_X, CARD_NAME_Y)
        y = CARD_TOP
        for r, (job, lines) in enumerate(c.lines):
            a = c.t0 + CARD_ROW_AT + CARD_ROW_STEP * r
            if t >= a:
                off, rot, sc = swing(outb(seg(t, a, a + IN)), v, 1)
                put(out, ("c", r, "job"), job, off, rot, sc, CARD_JOB, y - CARD_SIZE * .5)
                for k, ln in enumerate(lines):
                    put(out, ("c", r, "text") if k == 0 else ("c", r, "text", k), ln, off, rot, sc, CARD_TEXT, y - CARD_SIZE * .5 - k * CARD_PITCH)
            y -= CARD_PITCH * len(lines) + CARD_GAP
    if has_rail(s) and s.rail[0] <= t < s.rail[1]:
        seats = bead_seats(s)
        u, v = window(s.rail[0], s.rail[1], t, IN, OUT)
        off, rot, sc = swing(u, v, 1)
        off = (off[0], 0.0, 0.0)
        for j, (x0, x1, y) in enumerate(zones.wires(len(seats))): put(out, ("r", "wire", j), "", off, (0, 0, 0), 1.0, (x0 + x1) / 2, y)
        grown = []
        for i, (x, y, r, red, bt) in enumerate(seats):
            b = outb(seg(t, max(bt, s.rail[0] + IN * .6), max(bt, s.rail[0] + IN * .6) + BEAD_IN))
            if b > 0: put(out, ("r", i), "", off, (0, 0, 0), max(b, 1e-3), x, y); grown.append(b)
        # The words change when a bead starts to grow, so they add no picture. They come with the first bead; a build with no trips says so at once.
        if grown or not seats:
            put(out, ("r", "count"), zones.count(len(grown)), off, (0, 0, 0), max(1e-3, max(grown)) if len(grown) == 1 else 1.0, zones.COUNT["x"], zones.COUNT["y"])
    return tuple(out)


def extra_slots(s):
    """The second lines of a card row are slots of their own: ("c", row, "text", k)."""
    out = {}
    if getattr(s, "card", None):
        for r, (job, lines) in enumerate(s.card.lines):
            for k in range(1, len(lines)): out[("c", r, "text", k)] = Spec("text", CARD_SIZE, -1, "cream", .06)
    return out


def all_specs(s):
    d = specs(s); d.update(extra_slots(s)); return d


def roles(s):
    """slot -> (what, role) for each line of lettering of the scene: the role of its zone (zones.GLYPH); the label of a number is body."""
    out = {}; tag = tag_of(s)
    for i, x in enumerate(s.texts):
        ls = zones.lines(x, tag)
        for j, ln in enumerate(ls): out[("t", i, j)] = (f"{x.zone} \"{ln[0]}\"", "body" if x.label and j == len(ls) - 1 else zones.role(x.zone))
    for slot, sp in all_specs(s).items():
        if slot[0] == "c" and sp.kind == "text": out[slot] = ("CARD " + "/".join(map(str, slot[1:])), "title" if slot == ("c", "name") else "body")
        if slot == ("r", "count"): out[slot] = ("COUNT", "body")
    return out


def small(s):
    """The lines of the HUD whose capitals are under the size rule: [(what, capital height, least)] in units (1 unit is 120 px at 1080)."""
    sp = all_specs(s)
    return [(what, zones.cap(sp[slot].size), zones.GLYPH[r]) for slot, (what, r) in roles(s).items() if zones.cap(sp[slot].size) < zones.GLYPH[r] - 1e-9]


def salt(*files):
    h = hashlib.sha1()
    for f in files:
        with open(os.path.join(HERE, f), "rb") as fh: h.update(fh.read())
    return h.hexdigest()[:10]


def key(s, t, salt_=""):
    return hashlib.sha1(repr((salt_, s.id, items(s, t))).encode()).hexdigest()[:16]
