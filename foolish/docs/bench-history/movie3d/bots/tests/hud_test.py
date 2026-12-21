"""Tests of the plan of the lettering pass (hudplan.py). Plain Python: python3 tests/hud_test.py. Prints one line a rule, exits 1 on a fault."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import hudplan as P  # noqa: E402
import story  # noqa: E402
from kit import zones  # noqa: E402

bad = []


def check(name, faults):
    print(("ok   " if not faults else "FAIL ") + name + ("" if not faults else ": " + "; ".join(faults[:3])))
    bad.extend(faults)


STEPS = [n / 60 for n in range(0, 60 * 1000, 3)]
f = []
for s in story.SCENES:        # a running number ends as the printed text
    for x in s.texts:
        if x.roll and P.number(x, x.t1) != x.text.split("\n")[0]: f.append(f"{s.id} {x.zone} ends as {P.number(x, x.t1)!r}, not {x.text!r}")
check("numbers end as printed", f)

f = []
for s in story.SCENES:        # one caption at a time, and each at rest is where zones.py says
    caps = {i for i, x in enumerate(s.texts) if x.zone == "CAP"}
    for n in range(0, s.frames, 2):
        it = P.items(s, n / 60); on = {k[0][1] for k in it if k[0][0] == "t" and k[0][1] in caps}
        if len(on) > 1: f.append(f"{s.id} {n / 60:.2f} s: {len(on)} captions")
    for i, x in enumerate(s.texts):
        mid = (x.t0 + x.t1) / 2 if not x.roll else x.t1 - .5
        got = {k[0]: k for k in P.items(s, mid)}
        for j, (_, px, py, size, align) in enumerate(zones.lines(x, P.tag_of(s))):
            k = got.get(("t", i, j))
            if k is None or abs(k[2] - px) > .01 or abs(k[3] - py) > .01 or k[4] != 0: f.append(f"{s.id} {x.zone} line {j} is not at rest in its zone at {mid:.1f} s")
check("one caption at a time; text rests in its zone", f)

f = [f"{s.id} {what}: capital {c * 120:.0f} px at 1080, {need * 120:.0f} needed" for s in story.SCENES for what, c, need in P.small(s)]
for z, d in zones.ZONES.items():        # each zone, and the label, card and count sizes, also when no scene uses them yet
    if zones.cap(d["size"]) < zones.GLYPH[d["role"]] - 1e-9: f.append(f"zone {z} size {d['size']}")
for what, size, r in (("LABEL_SIZE", zones.LABEL_SIZE, "body"), ("COUNT", zones.COUNT["size"], "body"), ("CARD_SIZE", P.CARD_SIZE, "body"), ("CARD_NAME_SIZE", P.CARD_NAME_SIZE, "title")):
    if zones.cap(size) < zones.GLYPH[r] - 1e-9: f.append(f"{what} {size}")
check("every HUD line keeps the size rule (zones.GLYPH: a capital of 4% of the frame height, 6% for a title)", f)

f = []
for s in story.SCENES:        # a wrapped line stays inside its width, and the lines of a text stay inside the margin
    for x in s.texts:
        z = zones.ZONES[x.zone]
        for ln, px, py, size, align in zones.lines(x, P.tag_of(s)):
            if z["wide"] and " " in ln and zones.width(ln, size) > z["wide"] + 1e-9: f.append(f"{s.id} {x.zone} \"{ln}\" is wider than {z['wide']}")
            if abs(py) + size * .42 > zones.MARGIN[1] + 1e-9: f.append(f"{s.id} {x.zone} \"{ln}\" leaves the margin at y {py:.2f}")
check("wrapped lines keep their width and the margin", f)

f = []
for s in story.SCENES:        # the rail: seats, order and time
    seats = P.bead_seats(s)
    if s.rail and s.k is not None and any(s.hops):
        if len(seats) != len(zones.rail(sum(len(x) for x in __import__("facts").TRIPS[s.k]))): f.append(f"{s.id} has {len(seats)} beads")
        reds = [b[3] for b in seats]
        if reds != sorted(reds, reverse=True): f.append(f"{s.id} red beads are not first")
        if any(b[4] < s.rail[0] for b in seats): f.append(f"{s.id} a bead drops before the rail is there")
        for i, b in enumerate(seats):
            if not any(k[0] == ("r", i) for k in P.items(s, min(b[4] + .1, s.rail[1] - .01))): f.append(f"{s.id} bead {i} is not on the rail after its trip")
check("the rail holds every trip, red first", f)

f = []
for n in range(22):           # the rule of the rail: large beads that do not touch, on one or two wires, at the right edge
    seats, wires, Z = zones.rail(n), zones.wires(n), zones.RAIL
    if len(seats) != n: f.append(f"{n} trips give {len(seats)} seats")
    if len(wires) != (1 if n <= 10 else 2): f.append(f"{n} trips are on {len(wires)} wires")
    for x, y, r in seats:
        if r < .15: f.append(f"{n} trips: a bead of radius {r:.3f} is too small")
        if not any(y == wy and x0 <= x - r and x + r <= x1 + 1e-9 for x0, x1, wy in wires): f.append(f"{n} trips: a bead is not on a wire")
    for i, (x, y, r) in enumerate(seats):
        if any((x - u) ** 2 + (y - v) ** 2 < (r + q + .04) ** 2 for u, v, q in seats[:i]): f.append(f"{n} trips: two beads touch")
    if seats and abs(max(x + r for x, _, r in seats) - zones.ZONES["NUM1"]["x"]) > 1e-6: f.append(f"{n} trips: the row does not end at the right edge")
half = lambda size: size * .42
top, low = zones.COUNT["y"] + half(zones.COUNT["size"]), zones.COUNT["y"] - half(zones.COUNT["size"])
if top > zones.ZONES["PLATE"]["y"] - half(zones.ZONES["PLATE"]["size"]): f.append("the count touches the plate")
if low < zones.RAIL["y"] + zones.RAIL["r"]: f.append("the count touches the beads")
if zones.rows(21) != [11, 10]: f.append("21 trips are not 11 on the first wire and 10 on the second")
check("beads are large and separate; up to ten trips on one wire, more on two, 11 and 10 for 21 trips", f)

f = []; said = {}
for s in story.SCENES:        # the words count the beads that are in sight
    if not P.has_rail(s): continue
    trips = len(P.bead_seats(s)); said[s.id] = []
    for n in range(0, s.frames):
        t = n / 60; it = {k[0]: k for k in P.items(s, t) if k[0][0] == "r"}
        on = sum(isinstance(k[1], int) for k in it); w = it.get(("r", "count"))
        want = None if not s.rail[0] <= t < s.rail[1] or (trips and not on) else "1 trip" if on == 1 else f"{on} trips"
        if (w and w[1]) != want: f.append(f"{s.id} {t:.2f} s: {w and w[1]!r} with {on} beads, not {want!r}")
        if w and w[1] not in said[s.id]: said[s.id].append(w[1])
    if said[s.id][-1:] != ["1 trip" if trips == 1 else f"{trips} trips"]: f.append(f"{s.id} ends with {said[s.id][-1:]}")
check("the words count the beads", f)

f = []
for s in story.SCENES:        # the card: five rows, its parts in the box
    if s.card:
        it = {k[0]: k for k in P.items(s, s.card.t1 - .6)}
        if len([k for k in it if k[0] == "c" and len(k) > 2 and k[2] == "job"]) != 5: f.append(f"{s.id} card does not show 5 rows")
        last = min(k[3] for k in it.values() if k[0][0] == "c" and k[0][1] != "panel")
        if last < zones.CARD_BOX[1] + .1: f.append(f"{s.id} the card runs to y {last:.2f}")
        if P.items(s, s.card.t0 - .01) and any(k[0][0] == "c" for k in P.items(s, s.card.t0 - .01)): f.append(f"{s.id} card is early")
check("the build card has its rows inside its box", f)

f = []
for s in story.SCENES:        # a soft dark band behind each caption: fades with it, sits on its lines, and the text itself does not move
    for i, x in enumerate(s.texts):
        ls = zones.lines(x, P.tag_of(s)); mid = (x.t0 + x.t1) / 2
        got = {k[0]: k for k in P.items(s, mid)}; b = got.get(("b", i))
        if x.zone != "CAP":
            if b: f.append(f"{s.id} {x.zone} has a band")
            continue
        if b is None: f.append(f"{s.id} caption {i} has no band at {mid:.1f} s"); continue
        if abs(float(b[1]) - 1) > 1e-6: f.append(f"{s.id} caption {i} band is not full at rest")
        if abs(b[2] - ls[0][1]) > .01 or abs(b[3] - (ls[0][2] + ls[-1][2]) / 2) > .01: f.append(f"{s.id} caption {i} band is not on its lines")
        if P.items(s, x.t0 - .01) and ("b", i) in {k[0] for k in P.items(s, x.t0 - .01)}: f.append(f"{s.id} caption {i} band is early")
        e = P.items(s, x.t0 + .08); eb = {k[0]: k for k in e}.get(("b", i))
        if eb is not None and float(eb[1]) >= 1: f.append(f"{s.id} caption {i} band does not fade in")
        o = {k[0]: k for k in P.items(s, x.t1 - .05)}.get(("b", i))
        if o is not None and float(o[1]) >= 1: f.append(f"{s.id} caption {i} band does not fade out")
a = P.BAND_PEAK; seen = 1 - (1 - .85 * a) * (1 - .95 * a) * (1 - a)      # the two blurred copies of grade.sh under the picture
if not .45 <= seen <= .55: f.append(f"the band is {seen:.0%} black on screen, not 45 to 55%")
if not (P.BAND_FEATHER[0] >= .8 and P.BAND_FEATHER[1] >= .3): f.append("the feather is too narrow: the band looks like a box")
check("each caption has a soft band that fades with it, 45 to 55% black at the centre", f)

f = []
tot = dist = 0
for s in story.SCENES:
    tot += s.frames; dist += len({P.key(s, n / 60) for n in range(s.frames)})
    if P.items(s, 1.0) != P.items(s, 1.0): f.append("not pure")
check(f"distinct pictures are {dist}/{tot} = {dist / tot:.0%}", ["too many pictures"] if dist / tot > .35 else [])
sys.exit(1 if bad else 0)
