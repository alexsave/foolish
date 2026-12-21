"""The text zones of STORYBOARD 4.4, as data. hud.py draws with this table and gate G4 measures with it, so the two agree.
Units are those of the lettering camera: 16 x 9, centre origin, 1 unit is 120 pixels. This file does not need Blender."""

#       align: -1 left edge at x, 0 centre, 1 right edge; y is the centre of the line
ZONES = {
    "TAG": dict(x=-7.45, y=3.52, size=1.15, align=-1), "TITLE": dict(x=-6.2, y=3.74, size=.72, align=-1), "DATE": dict(x=-7.42, y=2.60, size=.32, align=-1),
    "NUM1": dict(x=7.45, y=3.66, size=.98, align=1), "NUM2": dict(x=7.45, y=2.02, size=.98, align=1),
    "PLATE": dict(x=7.45, y=.95, size=.34, align=1), "CAP": dict(x=0, y=-3.30, size=.44, align=0), "NOTE": dict(x=7.45, y=-4.26, size=.30, align=1),
    "CENTRE": dict(x=0, y=2.3, size=.98, align=0), "CENTRE2": dict(x=0, y=1.3, size=.60, align=0),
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
LABEL_SIZE, LABEL_DROP = .30, .72       # the label under a number
CAP_STEP = .52                          # from the first caption line to the second
CARD_BOX = (2.4, -2.4, 7.45, 2.6)
# The rail of beads: one bead is one trip. The words that count the trips are over the first wire.
RAIL = dict(x1=7.45, y=.08, r=.155, pitch=.37, row=10, drop=.38, empty=3.0)        # row: the most beads on one wire; drop: from the first wire to the second
COUNT = dict(x=7.45, y=.47, size=.40, align=1)
MARGIN = (7.6, 4.4)                     # text stays inside |x| and |y| of this: 5% of the width, and the NOTE line of section 4.4
CAP_CHARS = 60


def lines(x, tag=""):
    """One Text of story.py as [(string, x, y, size, align)]: what hud.py draws, and what gate G4 measures."""
    z = ZONES[x.zone]; px = z["x"]
    if x.zone == "TITLE" and len(tag) > 3: px = ZONES["TAG"]["x"] + ZONES["TAG"]["size"] * TAG_EM * len(tag) + TITLE_GAP
    elif x.zone == "TITLE" and len(tag) > 2: px = TITLE_X3
    out = [(s, px, z["y"] - i * CAP_STEP, z["size"], z["align"]) for i, s in enumerate(x.text.split("\n"))]
    if x.label: out.append((x.label, px, z["y"] - LABEL_DROP, LABEL_SIZE, z["align"]))
    return out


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
