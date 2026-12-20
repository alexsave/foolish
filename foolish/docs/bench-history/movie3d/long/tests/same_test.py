"""Proves the picture limits of gate G1 (kit/same.py) without Blender: the noise of the engine passes, and each real difference is red."""
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from kit.rng import nrng  # noqa: E402

H, W = 270, 480
r = nrng("same test"); base = r.integers(20, 200, (H, W, 3)).astype(np.uint8); spread = r.uniform(size=(H, W))


def patch(level, size):
    d = np.zeros((H, W), int); d[100:100 + size, 200:200 + size] = level; return d


CASES = [("equal pictures", np.zeros((H, W), int), True), ("the noise of the engine: 5 pixels, 1 level", (spread < np.sort(spread.ravel())[5]) * 1, True),
         ("one pixel by 3 levels", patch(3, 1), False), ("a faint shadow: 40 x 40 pixels by 1 level", patch(1, 40), False)]
bad = 0
for name, d, good in CASES:
    with tempfile.TemporaryDirectory() as t:
        for k, x in (("a", base), ("b", base + d[..., None].astype(np.uint8))): os.makedirs(f"{t}/{k}/S"); Image.fromarray(x).save(f"{t}/{k}/S/00000.png")
        p = subprocess.run([sys.executable, os.path.join(HERE, "../kit/same.py"), f"{t}/a", f"{t}/b", "1"], capture_output=True, text=True)
    ok = (p.returncode == 0) == good; bad |= not ok
    print(("passes      " if good else "caught      ") + "G1 " + name if ok else f"WRONG       G1 {name}: {p.stdout.strip()}{p.stderr.strip()}")
sys.exit(bad)
