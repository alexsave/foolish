"""Puts the frames of all scenes in one sequence for grade.sh: join.py WORKDIR STEP [SCENE ...]. Runs without Blender.
Makes WORKDIR/seq/f/000000.png or .jpg (and seq/h for the lettering pass) as links, and prints the fades at the black borders as an ffmpeg filter.
It stops with a list when a frame is missing or not whole."""
import os
import shutil
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import story

W, step, ids = os.path.abspath(sys.argv[1]), int(sys.argv[2]), sys.argv[3:]
scenes = [s for s in story.SCENES if not ids or s.id in ids]; fps = 60 / step
passes = [p for p in "fh" if os.path.isdir(os.path.join(W, p))]; seq = os.path.join(W, "seq"); shutil.rmtree(seq, ignore_errors=True)


def whole(p):
    try:
        with open(p, "rb") as f: f.seek(-12, 2); t = f.read(); return t[4:8] == b"IEND" or (p.endswith(".jpg") and t[-2:] == b"\xff\xd9")
    except OSError: return False


n, fades, missing = 0, [], []; ext = {"f": "png", "h": "png"}
if any(os.path.exists(os.path.join(W, "f", s.id, "00000.jpg")) for s in scenes): ext["f"] = "jpg"       # the presets prelim and fast
for p in passes: os.makedirs(os.path.join(seq, p))
for s in scenes:
    t0 = n / fps
    for i in range(0, s.frames, step):
        for p in passes:
            src = os.path.join(W, p, s.id, f"{i:05d}.{ext[p]}")
            if whole(src): os.symlink(src, os.path.join(seq, p, f"{n:06d}.{ext[p]}"))
            else: missing.append(f"{p}/{s.id}/{i:05d}")
        n += 1
    t1, d = n / fps, story.DIP
    if s.start[0] == "black": fades.append(f"fade=t=in:st={t0:.4f}:d={d}:enable='between(t,{t0:.4f},{t0 + d:.4f})'")
    if s.end[0] == "black": fades.append(f"fade=t=out:st={t1 - d:.4f}:d={d - 1 / fps:.4f}:enable='between(t,{t1 - d:.4f},{t1:.4f})'")
if missing: raise SystemExit(f"{len(missing)} frames are missing, the first are {' '.join(missing[:6])}")
print(",".join(fades) or "null")
