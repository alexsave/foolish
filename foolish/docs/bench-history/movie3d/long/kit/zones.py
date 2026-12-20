"""The text zones of STORYBOARD 4.4, as data. hud.py draws with this table and gate G4 measures with it, so the two agree.
Units are those of the lettering camera: 16 x 9, centre origin, 1 unit is 120 pixels. This file does not need Blender."""

#       align: -1 left edge at x, 0 centre, 1 right edge; y is the centre of the line
ZONES = {
    "TAG": dict(x=-7.45, y=3.52, size=1.15, align=-1), "TITLE": dict(x=-6.2, y=3.74, size=.72, align=-1), "DATE": dict(x=-7.42, y=2.60, size=.32, align=-1),
    "NUM1": dict(x=7.45, y=3.66, size=.98, align=1), "NUM2": dict(x=7.45, y=2.02, size=.98, align=1),
    "PLATE": dict(x=7.45, y=.95, size=.34, align=1), "CAP": dict(x=0, y=-3.30, size=.44, align=0), "NOTE": dict(x=7.45, y=-4.26, size=.30, align=1),
    "CENTRE": dict(x=0, y=2.3, size=.98, align=0), "CENTRE2": dict(x=0, y=1.3, size=.60, align=0),
}
TITLE_X3 = -5.62                        # the title starts here when the tag has three characters, as "M10"
LABEL_SIZE, LABEL_DROP = .30, .72       # the label under a number
CAP_STEP = .52                          # from the first caption line to the second
CARD_BOX = (2.4, -2.4, 7.45, 2.6)
RAIL = dict(x0=4.45, x1=7.45, y=.25, r=.085)
MARGIN = (7.6, 4.4)                     # text stays inside |x| and |y| of this: 5% of the width, and the NOTE line of section 4.4
CAP_CHARS = 60


def lines(x, tag=""):
    """One Text of story.py as [(string, x, y, size, align)]: what hud.py draws, and what gate G4 measures."""
    z = ZONES[x.zone]; px = TITLE_X3 if x.zone == "TITLE" and len(tag) > 2 else z["x"]
    out = [(s, px, z["y"] - i * CAP_STEP, z["size"], z["align"]) for i, s in enumerate(x.text.split("\n"))]
    if x.label: out.append((x.label, px, z["y"] - LABEL_DROP, LABEL_SIZE, z["align"]))
    return out


def rail(n):
    """The seats of n beads on the rail, left to right: [(x, y, radius)]. Many beads get smaller, so that all fit."""
    if not n: return []
    w = RAIL["x1"] - RAIL["x0"]; r = min(RAIL["r"], w / n / 2.06); p = 2.06 * r
    return [(RAIL["x1"] - r - (n - 1 - i) * p, RAIL["y"], r) for i in range(n)]
