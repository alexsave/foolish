"""Compares the pictures of two folders for gate G1: same.py A B COUNT. COUNT pictures must be in both. Runs without Blender."""
import glob
import os
import sys

import numpy as np
from PIL import Image

LEVELS, SHARE = 2, .001         # after film.py --warm the noise of EEVEE on Metal is 1 level in a few of 129,600 pixels
a, b, want = sys.argv[1], sys.argv[2], int(sys.argv[3]); n, worst, most, bad = 0, 0, 0, []
for f in sorted(glob.glob(os.path.join(b, "*", "*.png"))):
    g = os.path.join(a, os.path.relpath(f, b))
    if not os.path.exists(g): continue
    x, y = [np.asarray(Image.open(p).convert("RGB")).astype(int) for p in (f, g)]; d = np.abs(x - y).max(2); n += 1
    worst, most = max(worst, int(d.max())), max(most, int((d > 0).sum()))
    if d.max() > LEVELS or (d > 0).mean() > SHARE: bad.append(os.path.basename(f)[:-4])
print(f"{n} pictures, at most {most} pixels differ, by {worst} levels" + (f"; too much in {' '.join(bad)}" if bad else "") + ("" if n == want else f"; {want} are needed"))
sys.exit(bool(bad) or n != want)
