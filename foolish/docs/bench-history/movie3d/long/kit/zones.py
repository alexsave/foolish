"""The text zones of STORYBOARD 4.4, as data. hud.py draws with this table and gate G4 measures with it, so the two agree.
Units are those of the lettering camera: 16 x 9, centre origin, 1 unit is 120 pixels. This file does not need Blender."""

#       align: -1 left edge at x, 0 centre, 1 right edge; y is the centre of the line
ZONES = {
    "TAG": dict(x=-7.45, y=3.52, size=1.15, align=-1), "TITLE": dict(x=-6.2, y=3.74, size=.72, align=-1), "DATE": dict(x=-7.42, y=2.60, size=.28, align=-1),
    "NUM": dict(x=7.45, y=3.66, size=.98, align=1), "NUM1": dict(x=7.45, y=3.66, size=.98, align=1), "NUM2": dict(x=7.45, y=2.02, size=.98, align=1),
    "PLATE": dict(x=7.45, y=.95, size=.34, align=1), "CAP": dict(x=0, y=-3.30, size=.44, align=0), "NOTE": dict(x=7.45, y=-4.28, size=.25, align=1),
    "CARD": dict(x=2.4, y=2.3, size=.40, align=-1), "CENTRE": dict(x=0, y=.1, size=1.5, align=0), "CENTER": dict(x=0, y=.1, size=1.5, align=0),
}
LABEL_SIZE, LABEL_DROP = .30, .72       # the label under a number
CAP_STEP = .52                          # from the first caption line to the second
CARD_BOX = (2.4, -2.4, 7.45, 2.6)
RAIL = dict(x0=4.45, x1=7.45, y=.25, r=.085)
MARGIN = (7.6, 4.4)                     # text stays inside |x| and |y| of this: 5% of the width, and the NOTE line of section 4.4
CAP_CHARS = 60


def caption_lines(s):
    """A caption as one or two lines of at most 60 characters, split near the middle."""
    if len(s) <= CAP_CHARS: return [s]
    words, best = s.split(" "), None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:]); bad = max(len(a), len(b))
        if best is None or bad < best[0]: best = (bad, [a, b])
    return best[1]


def rail(n):
    """The seats of n beads on the rail, left to right: [(x, y, radius)]. Many beads get smaller, so that all fit."""
    if not n: return []
    w = RAIL["x1"] - RAIL["x0"]; r = min(RAIL["r"], w / n / 2.06); p = 2.06 * r
    return [(RAIL["x1"] - r - (n - 1 - i) * p, RAIL["y"], r) for i in range(n)]
