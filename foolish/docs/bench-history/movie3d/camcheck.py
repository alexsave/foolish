"""Checks the camera path at every frame: no jump in place, aim or zoom. Run: Blender -b --factory-startup -P camcheck.py -- TEXDIR /tmp 0 0"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film as F, story as S
a = np.array([[*(p), *((g - p).normalized()), np.log(f), np.log(d)] for p, g, f, d in (F.camera(n / S.FPS) for n in range(S.FRAMES))]); d = np.exp(a[:, 7:8])
step = np.hstack([np.diff(a[:, :3], axis=0) / d[1:], np.diff(a[:, 3:8], axis=0)]); jerk = np.abs(np.diff(step, axis=0))
for nm, c in (("place", slice(0, 3)), ("aim", slice(3, 6)), ("zoom", slice(6, 8))):
    v, j = np.linalg.norm(step[:, c], axis=1), np.linalg.norm(jerk[:, c], axis=1); k = np.argsort(-j)[:6]
    print(nm, "max step", round(float(v.max()), 4), "at", round(int(v.argmax()) / S.FPS, 2), "| largest change of step", [(round(int(i) / S.FPS, 2), round(float(j[i]), 4)) for i in k])
