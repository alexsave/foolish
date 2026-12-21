"""The text zones of STORYBOARD 4.4, as data. hud.py draws with this table and gate G4 measures with it, so the two agree.
Units are those of the lettering camera: 16 x 9, centre origin, 1 unit is 120 pixels. This file does not need Blender."""

# The size rule (STORYBOARD_BOTS 4.4; one owner: this block). The height of a capital letter on the screen, as a part of the frame height,
# is at least GLYPH[role]: hudplan.py lays the HUD out with it, and gate G4 fails below it, for each HUD line and for each stage plate
# (state.LABELS) at each frame that G4 looks at. The numbers come from 1080p film subtitles: the EBU-TT-D default is 15 lines to the frame
# height (a line of 6.7%) and the BBC subtitle guidelines ask for a line of about 8%. A capital is about half of a line, so a body line gets
# a capital of 4% (43 px at 1080, 0.36 units) and a title gets 6% (65 px, 0.54 units).
FRAME_H = 9.0                           # the frame height in lettering units
CAP_RATIO = .81                         # the capital height of Oswald.ttf per em (OS/2 sCapHeight 810 of 1000); size is the em
GLYPH = dict(body=.04 * FRAME_H, title=.06 * FRAME_H)
LEAD = 1.28                             # from one line to the next, per em


def cap(size): return size * CAP_RATIO


def least(role): return GLYPH[role] / CAP_RATIO


#       align: -1 left edge at x, 0 centre, 1 right edge; y is the centre of the first line, or of the last line when grow is "up".
#       role: the size rule above. wide: lines longer than this (units) wrap at a space; None does not wrap.
ZONES = {
    "TAG": dict(x=-7.45, y=3.52, size=1.15, align=-1, role="title", wide=None, grow="down"),
    "TITLE": dict(x=-6.2, y=3.74, size=.72, align=-1, role="title", wide=None, grow="down"),
    "DATE": dict(x=-7.42, y=2.60, size=.45, align=-1, role="body", wide=7.0, grow="down"),
    "NUM1": dict(x=7.45, y=3.66, size=.98, align=1, role="title", wide=None, grow="down"),
    "NUM2": dict(x=7.45, y=2.02, size=.98, align=1, role="title", wide=None, grow="down"),
    "PLATE": dict(x=7.45, y=.95, size=.45, align=1, role="body", wide=6.0, grow="down"),
    "CAP": dict(x=0, y=-3.74, size=.45, align=0, role="body", wide=12.6, grow="up"),
    "NOTE": dict(x=7.45, y=-4.15, size=.45, align=1, role="body", wide=6.0, grow="up"),
    "CENTRE": dict(x=0, y=2.3, size=.98, align=0, role="title", wide=14.0, grow="down"),
    "CENTRE2": dict(x=0, y=1.3, size=.60, align=0, role="body", wide=14.0, grow="down"),
}
# The kinds of stage lettering of the city bots film (STORYBOARD_BOTS 9.2): lettering on a prop, not in a zone. mesh.letter() makes each one
# and puts it in state.LABELS, so that G4 measures it and G5 reads its digits. ink: a name of kit/mats.py; depth: of the letters, metres.
PLATE_KINDS = {
    "board plate": dict(ink="LABEL", depth=.004),       # gold letters on a black board plate (a slate, a name board)
    "drawer text": dict(ink="INK", depth=.002),         # black letters on the brass front of a drawer
    "km post": dict(ink="INK", depth=.002),             # black digits on the cream board of a km post
    "stencil": dict(ink="INK", depth=.0005),            # sprayed letters on a crate or a shelf: nearly flat
}
TITLE_X3 = -5.62                        # the title starts here when the tag has three characters, as "M10"
TAG_EM, TITLE_GAP = .66, .35            # a city tag ("Warsaw", 6 letters at size 1.15) is wider: the title starts after it
LABEL_SIZE, LABEL_DROP = .45, .74       # the label under a number (body)
CARD_BOX = (2.4, -2.4, 7.45, 2.6)
# The rail of beads: one bead is one trip. The words that count the trips are over the first wire.
RAIL = dict(x1=7.45, y=.08, r=.155, pitch=.37, row=10, drop=.38, empty=3.0)        # row: the most beads on one wire; drop: from the first wire to the second
COUNT = dict(x=7.45, y=.47, size=.45, align=1)
MARGIN = (7.6, 4.4)                     # text stays inside |x| and |y| of this: 5% of the width, and the NOTE line of section 4.4


# The advance of each character of Oswald.ttf from " " to "~", in hundredths of an em (fontTools, hmtx). wrap() uses it to break lines
# before Blender sees them; G4 measures the drawn lines with the font itself.
_ADV = [int(v) for v in """23 21 27 49 49 89 61 13 30 26 40 42 19 30 19 37 52 38 48 48 48 48 50 39 50 50 20 22 37 42 37 48 90 49 52 52 53 41 39 54 56 25
    30 50 40 66 53 54 48 54 52 47 41 54 50 73 48 48 42 34 37 31 44 34 28 41 45 41 44 42 29 44 44 23 23 43 23 68 44 42 45 44 32 37 31 44 38 59 39 39
    35 30 24 32 45""".split()]


def width(s, size):
    """The width of a line in units, from the advance table; a no-break space is a space; another character outside it counts as an "M"."""
    return size * sum(_ADV[ord(c) - 32] if 32 <= ord(c) < 127 else 23 if c == "\u00a0" else 66 for c in s) / 100


def wrap(s, size, wide):
    """s as lines no wider than wide: breaks at a space; a line break of the story stays. A word wider than wide stands alone."""
    if wide is None: return s.split("\n")
    out = []
    for para in s.split("\n"):
        line = ""
        for w in para.replace("St. ", "St.\u00a0").split(" "):         # "St. Petersburg" stays on one line
            t = f"{line} {w}" if line else w
            if line and width(t, size) > wide: out.append(line); line = w
            else: line = t
        out.append(line)
    return [x.replace("\u00a0", " ") for x in out]


def step(size): return size * LEAD


def lines(x, tag=""):
    """One Text of story.py as [(string, x, y, size, align)]: what hud.py draws, and what gate G4 measures. The label of a number is last."""
    z = ZONES[x.zone]; px = z["x"]; size = z["size"]
    if x.zone == "TITLE" and len(tag) > 3: px = ZONES["TAG"]["x"] + ZONES["TAG"]["size"] * TAG_EM * len(tag) + TITLE_GAP
    elif x.zone == "TITLE" and len(tag) > 2: px = TITLE_X3
    ls = wrap(x.text, size, z["wide"]); n = len(ls)
    y0 = z["y"] + (n - 1) * step(size) if z["grow"] == "up" else z["y"]
    out = [(s, px, y0 - i * step(size), size, z["align"]) for i, s in enumerate(ls)]
    if x.label: out.append((x.label, px, z["y"] - LABEL_DROP, LABEL_SIZE, z["align"]))
    return out


def role(zone): return ZONES[zone]["role"]


def rows(n):
    """How many beads each wire holds. More than RAIL["row"] beads go on two wires, in halves: the 21 of M1 are its 11 red and its 10 amber ones."""
    return [n] if n <= RAIL["row"] else [n - n // 2, n // 2]


def rail(n):
    """The seats of n beads on the rail, left to right, the first wire first: [(x, y, radius)]."""
    return [(RAIL["x1"] - RAIL["r"] - (k - 1 - i) * RAIL["pitch"], RAIL["y"] - j * RAIL["drop"], RAIL["r"])
            for j, k in enumerate(rows(n)) for i in range(k)]


def wires(n):
    """The wires for n beads: [(x0, x1, y)]. Two wires are always as long as the first wire of M1, because S06 shows the beads of M1 on the wires of M2."""
    k = rows(n); w = max(RAIL["empty"], (k[0] if len(k) == 1 else RAIL["row"] + 1) * RAIL["pitch"] + .05)
    return [(RAIL["x1"] - w, RAIL["x1"], RAIL["y"] - j * RAIL["drop"]) for j in range(len(k))]


def count(n):
    """The words over the beads."""
    return f"{n} trip" + ("" if n == 1 else "s")
