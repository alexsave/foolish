"""The driver of the main pass: one scene, one range of frames. Run by Blender:
    Blender -b --factory-startup -P film.py -- TEXDIR OUTDIR SCENE FROM TO [--preset prelim|fast|full] [--scale 50] [--samples 12] [--step 2] [--at 1.5,7] [--force]
    Blender -b --factory-startup -P film.py -- TEXDIR OUTDIR SCENE 0 0 --gates G2,G3,G4
    --digest prints a hash of the scene of each frame and renders nothing (gate G1).
    --spread 60 [--pick 12,33,51] takes the frames from the scene length.
    --digest --both does it twice in one run: in the order of --frames, then in reverse; the second list starts with "reverse".
A frame is a pure function of its number. A finished frame is skipped, so a stopped run continues where it was.
Frames are OUTDIR/SCENE/00000.png (.jpg in the presets prelim and fast), numbered from the scene start. TO 0 means the end of the scene."""
import glob
import importlib.util
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit import boot, state        # boot empties the scene, so it comes first


def module(name):
    try: return importlib.import_module(name)
    except ModuleNotFoundError as e:
        if e.name != name: raise
        return None


def scene_file(sid):
    """scenes/s07_number.py for S07; or a path to a file, for the tests."""
    if sid.endswith(".py"): return sid
    f = sorted(glob.glob(os.path.join(os.environ.get("BH_SCENES", os.path.join(HERE, "scenes")), sid.lower() + "_*.py")))
    if len(f) != 1: raise SystemExit(f"{sid}: {len(f)} files fit scenes/{sid.lower()}_*.py")
    return f[0]


class Film:
    """One scene, loaded and ready to pose."""
    def __init__(self, sid):
        from kit.facade import Kit
        spec = importlib.util.spec_from_file_location("scene_" + os.path.basename(sid).split(".")[0], scene_file(sid))
        self.mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(self.mod)
        story, facts = module("story"), module("facts")
        self.row = getattr(self.mod, "ROW", None) or story.scene(self.mod.ID)       # ROW: an example or a test brings its own row
        self.id = self.mod.ID; self.frames = round(self.row.len * boot.FPS)
        self.kit = Kit(self.row, story, facts)
        self.mod.build(self.kit); self.kit._reset(); self.kit.make_plates(); self.kit.sealed = True; state.snap()

    def pose(self, n):
        """Sets frame n. The only input is n."""
        t = n / boot.FPS
        state.rest(); self.kit.t = t; self.mod.pose(t); self.kit.finish(t)


def main():
    if len(boot.ARGS) < 5: raise SystemExit(__doc__)
    t0 = time.time(); sid, a, b = boot.ARGS[2], int(boot.ARGS[3]), int(boot.ARGS[4])
    boot.settings(); f = Film(sid); print(f"{f.id} loaded in {time.time() - t0:.1f} s, {f.frames} frames", flush=True)
    if boot.flag("--gates"):
        from kit import gates
        raise SystemExit(0 if gates.run(f, boot.argv[boot.argv.index("--gates") + 1].split(",")) else 1)
    if boot.flag("--spread"):           # K frames spread over the scene, first to last; --pick 12,33 keeps only those places of the list
        k = boot.opt("--spread", 2); frames = [i * (f.frames - 1) // (k - 1) for i in range(k)]
        if boot.flag("--pick"): frames = [frames[int(i)] for i in boot.opt("--pick", "").split(",")]
    elif boot.flag("--frames"): frames = [int(x) for x in boot.opt("--frames", "").split(",")]       # in this order
    elif boot.flag("--at"): frames = [min(f.frames - 1, round(float(x) * boot.FPS)) for x in boot.opt("--at", "").split(",")]
    else: frames = range(a, min(b or f.frames, f.frames), boot.opt("--step", 1))
    if boot.flag("--digest"):
        frames = list(frames)
        for tag, order in (("digest", frames), ("reverse", frames[::-1])) if boot.flag("--both") else (("digest", frames),):
            for n in order: f.pose(n); print(tag, n, state.digest(), flush=True)
        return
    out = os.path.join(boot.OUT, f.id); os.makedirs(out, exist_ok=True); boot.sweep(out); old, jobs = 0, []; newest = os.path.getmtime(scene_file(sid))
    for n in frames:
        fp = boot.frame_file(out, n)
        if boot.whole(fp) and not boot.flag("--force"): old += os.path.getmtime(fp) < newest
        else: jobs.append((n, fp))
    boot.run(jobs, f.pose, time.time)
    if old: print(f"WARNING {f.id}: {old} finished frames are older than the scene file; use --force or delete them", flush=True)
    print(f"{f.id} done: {len(jobs)} new of {len(frames)} in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    try: main()
    except SystemExit: raise
    except BaseException:               # Blender ends with 0 after a Python error, so a script could not see it
        import traceback
        traceback.print_exc(); sys.stdout.flush(); sys.stderr.flush(); os._exit(1)
