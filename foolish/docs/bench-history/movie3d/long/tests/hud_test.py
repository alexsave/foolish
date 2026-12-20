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
for s in story.SCENES:        # the card: five rows, its parts in the box
    if s.card:
        it = {k[0]: k for k in P.items(s, s.card.t1 - .6)}
        if len([k for k in it if k[0] == "c" and len(k) > 2 and k[2] == "job"]) != 5: f.append(f"{s.id} card does not show 5 rows")
        last = min(k[3] for k in it.values() if k[0][0] == "c" and k[0][1] != "panel")
        if last < zones.CARD_BOX[1] + .1: f.append(f"{s.id} the card runs to y {last:.2f}")
        if P.items(s, s.card.t0 - .01) and any(k[0][0] == "c" for k in P.items(s, s.card.t0 - .01)): f.append(f"{s.id} card is early")
check("the build card has its rows inside its box", f)

f = []
tot = dist = 0
for s in story.SCENES:
    tot += s.frames; dist += len({P.key(s, n / 60) for n in range(s.frames)})
    if P.items(s, 1.0) != P.items(s, 1.0): f.append("not pure")
check(f"distinct pictures are {dist}/{tot} = {dist / tot:.0%}", ["too many pictures"] if dist / tot > .35 else [])
sys.exit(1 if bad else 0)
