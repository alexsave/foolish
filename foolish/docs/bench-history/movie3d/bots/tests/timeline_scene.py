"""The props of kit/timeline.py (sheet M24) on one stage. Render it after a change in timeline.py:
    film.py -- TEXDIR OUTDIR .../tests/timeline_scene.py 0 0 --at 1,2.9,4.2,5.6,7.2,8.6
0 to 3 s: the rail lights and the bands rise (wide view). 3 to 6 s: stops 0 to 2 (the book, two clocks). 6 to 9 s: stops 3 and 4 (the blocks, the cabinet),
with the same motion as 3 to 6 s."""
import os
import sys
from types import SimpleNamespace as NS

import types
# The props need no row of story.py, and story.py changes while WP0 writes it: this test brings two empty modules in their place.
for _m in ("story", "facts"): sys.modules[_m] = types.ModuleType(_m)
sys.modules["story"].SCENES = []

ID = "TIMELINE"
ROW = NS(id=ID, title="Timeline", k=None, t0=0, len=9.0, start=("black",), end=("black",), keys=[(0, 0, 30, 12, (0, .4, .4), 30)], texts=[], plates=[],
         hero=None, studs={}, hops=[], demo=[], marks={}, see=[], sounds=[])
STOPS = [("10 June", "439412a3"), ("12 June", "98cfbbc9"), ("4 July", "eb8e0b32"), ("6 to 9 July", "dbf0cfe3, 58089d10, cbf60174"), ("9 to 10 July", "39fd171e, eed82782"),
         ("11 July", "665a1c46"), ("17 September", "bc7f31cf"), ("9 November", "d0680469"), ("19 December", "422d8265")]
MONTHS = [("June", 0, 1), ("July", 2, 5), ("September", 6, 6), ("November", 7, 7), ("December", 8, 8)]


def build(k):
    global kit, T, rail, book, clk1, clk2, mem, dl, cab
    kit = k
    from kit import timeline as T
    rail = T.Rail(STOPS, MONTHS)
    x = T.stop_x
    book = T.Block([8, 1], (x(0) - .15, -.05), dims=(.40, .30, .32), mode="z", look="book", sign="8 times smaller")
    clk1 = T.Clock2(4, 1, (x(1) + .25, .05), sign="about 4 times the play-outs")
    clk2 = T.Clock2(2008, 1410, (x(2) + .30, .05), sign="2,008 to 1,410 µs for a decision")
    mem = T.Block([56, 10], (x(3) - .38, -.05), sign="56 MB to 10 MB", key="mem")
    dl = T.Block([299, 155, 47], (x(3) + .38, -.05), sign="299 KB to 155 KB to 47 KB")
    cab = T.Block([1024, 128, 32], (x(4), .05), dims=(.50, .40, 1.0), look=("drawers", 4, 8), sign="1 MiB to 128 KiB to 32 KiB")


def pose(t):
    kit.stage(t, show=False, past=False)
    tt = t - 3 if t >= 6 else t
    rail.pose(T.seg(t, 0, 2), T.seg(t, 1.5, 3), spot=None if t < 3 else (1 if t < 6 else 3.5))
    book.pose(T.Block.u(tt, [3.2]), show=T.seg(tt, 2.6, 3.0), sign=T.seg(tt, 3.2, 3.6))
    clk1.pose(tt, 3.2, show=T.seg(tt, 2.6, 3.0), sign=T.seg(tt, 3.6, 4.0))
    clk2.pose(tt, 3.4, show=T.seg(tt, 2.6, 3.0), sign=T.seg(tt, 3.6, 4.0), dim=T.DIM)
    mem.pose(T.Block.u(tt, [3.2]), show=T.seg(tt, 2.6, 3.0), sign=T.seg(tt, 3.2, 3.6))
    dl.pose(T.Block.u(tt, [3.4, 4.4]), show=T.seg(tt, 2.6, 3.0), sign=T.seg(tt, 3.4, 3.8))
    cab.pose(T.Block.u(tt, [3.2, 4.2]), show=T.seg(tt, 2.6, 3.0), sign=T.seg(tt, 3.2, 3.6))
    if t < 3: kit.look(0, 30, 12.0, (0, .4, .4), 30)
    elif t < 6: kit.look(0, 24, 5.4, (T.stop_x(1), .4, .6), 36)
    else: kit.look(0, 24, 5.4, (T.stop_x(3.5), .4, .6), 36)
