"""The fusion stage alone, four shots of B07's two races, with the stand-ins of tests/fusion_stub.py. Not in the film.
    gpu.sh Blender -b --factory-startup --python-exit-code 1 -P film.py -- TEX OUT tests/fusion_scene.py 0 0 --preset prelim --frames 0,1,2,3
Frame n is shot n. ID is B07 so that the stills go to OUT/B07 for the live view."""
import os
import sys
from types import SimpleNamespace as NS

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fusion_stub  # noqa: E402
for _m in ("story", "facts"):           # WP0 rewrites both; this test needs neither, so a broken one must not stop it
    try: __import__(_m)
    except Exception: sys.modules[_m] = NS(SCENES=[])
from kit import fusion

ID = "B07"
ROW = NS(id=ID, title="Fusion stage", k=None, t0=0, len=1.0, start=("black",), end=("black",), keys=[(0, *fusion.FW)], texts=[], plates=[], hero=None, studs={},
         hops=[], demo=[], marks={}, see=[], sounds=[])

# Storyboard B07 and an example noisy table (B07 with four worlds changed).
TABLE_Q = [(1, 2, 3), (2, 1, 3), (1, 3, 2), (1, 2, 4), (3, 1, 2), (1, 2, 3), (2, 3, 1), (1, 1, 3), (2, 2, 4), (1, 3, 2), (1, 2, 3), (2, 1, 4)]
TABLE_N = [(1, 2, 3), (2, 1, 3), (2, 1, 3), (1, 2, 4), (3, 1, 2), (2, 1, 3), (2, 3, 1), (1, 1, 3), (2, 1, 4), (1, 3, 2), (2, 1, 3), (2, 1, 4)]
HANDS = [["9C"], ["9C", "9H"], ["JS"]]
# (time in the race timeline, quiet light, noisy light, camera)
SHOTS = [
    (16.6, 1.0, .4, fusion.FW),
    (17.1, 1.0, .4, (-14, 26, 3.6, (-2.0, .5, .6), 38)),
    (27.2, 1.0, 1.0, fusion.FW),
    (27.4, .7, 1.0, fusion.FN),
    (3.0, .5, 1.0, (16, 30, 2.6, (fusion.RAIL_X0 + 6 * fusion.RAIL_DX, fusion.RAIL_Y, fusion.RAIL_Z), 42)),     # B09: world 7 and its tops
    (20.8, .5, 1.0, (0, 30, 4.2, (.3, -1.45, .6), 36)),                                                        # B09: the scale
]


def build(k):
    global kit, st
    kit = k
    st = fusion.stage(kit, worlds=fusion_stub, citydolls=fusion_stub)
    st.make_stands("B07", HANDS)


def pose(t):
    n = min(round(t * 60), len(SHOTS) - 1); tt, q, nz, key = SHOTS[n]
    kit.stage(t, show=False, past=False, light=dict(color=(1, .35, .19)))
    st.pose(tt, quiet=q, noisy=nz)
    st.show_stands("B07")
    st.race(st.quiet, TABLE_Q, 14.0, .5, tt)
    if tt > 21: st.race(st.noisy, TABLE_N, 22.0, .5, tt)
    if n == 4:
        st.noise(6)
        for j, top in enumerate(st.tops[6]): top.spin(tt, .5 + j * .6, 0 if j == 2 else 1)
        st.trays[6][2].slide(1.0)
        st.coin.toss(tt, 12.8, (.10, .20, fusion.COIN_Z), (.10, .20, .52))
    if n == 5:
        st.scale.tip(-8); vis = st.scale.e; kit.vis(vis, True)
        st.scale.put_weight("gain", 0, tt, 16.0); st.scale.put_weight("w6", 1, tt, 20.0)
        st.coin.toss(tt, 12.8, (.10, .20, fusion.COIN_Z), (.10, .20, .52))
        kit.vis(getattr(st.pale, "e", st.pale), True); st.pale.put((*fusion.PALE_AT, 0), 0, tt)
    kit.look(*key)
