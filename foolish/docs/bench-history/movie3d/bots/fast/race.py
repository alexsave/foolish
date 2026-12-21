"""A fast rough renderer: the viewport draw of EEVEE into an offscreen buffer, raw frames into one ffmpeg pipe.
Run by Blender with a window (the viewport draw needs one):
    Blender --factory-startup -P fast/race.py -- TEXDIR OUTFILE SCENE FROM TO --step 2 [--shadows] [--png DIR --pick 0,30]
OUTFILE gets an H.264 stream of the frames FROM, FROM+step, ... before TO (TO 0 is the scene end).
The pose comes from film.Film, so a frame is a pure function of its number."""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from kit import boot             # boot empties the scene, so it comes first
import bpy
import gpu
import numpy as np

W, H = 960, 540          # the size of the film; --draw 640 draws smaller and ffmpeg scales up
# The bloom of the compositor, done by ffmpeg on the CPU: the bright parts, blurred, added back.
GLOW = "split[a][b];[b]lutrgb=r='clip((val-170)*3,0,255)':g='clip((val-170)*3,0,255)':b='clip((val-170)*3,0,255)',gblur=sigma=9[g];[a][g]blend=all_mode=addition:all_opacity=.3"


def log(*a): print("race:", *a, flush=True)


def view3d():
    """The 3D view of the first window: area, space, region."""
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                region = next(r for r in area.regions if r.type == "WINDOW")
                return win, area, area.spaces.active, region
    raise RuntimeError("no 3D view")


def main():
    sid, a, b = boot.ARGS[2], int(boot.ARGS[3]), int(boot.ARGS[4]); out = boot.ARGS[1]; step = boot.opt("--step", 2)
    boot.settings()
    import film
    t0 = time.time(); f = film.Film(sid); log(f"{sid} loaded in {time.time() - t0:.1f} s, {f.frames} frames")
    scene = bpy.context.scene; e = scene.eevee
    e.taa_samples = 1
    win, area, space, region = view3d()
    space.overlay.show_overlays = False; space.shading.type = "RENDERED"; space.show_gizmo = False
    space.region_3d.view_perspective = "CAMERA"
    frames = list(range(a, min(b or f.frames, f.frames), step))
    pick = set(int(x) for x in boot.opt("--pick", "").split(",") if x) if boot.flag("--png") else set()
    pngdir = boot.opt("--png", "")
    dw = boot.opt("--draw", W); dh = dw * H // W
    offs = [gpu.types.GPUOffScreen(dw, dh, format="RGBA8") for _ in range(2)]
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{dw}x{dh}", "-r", str(60 // step), "-i", "-",
                           "-vf", f"vflip,scale={W}:{H}:flags=bicubic,{GLOW}", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", "-pix_fmt", "yuv444p", out], stdin=subprocess.PIPE)
    obs = bpy.data.objects; nob = len(obs); hr = np.zeros(nob, bool); hv = np.zeros(nob, bool)
    tm = dict(pose=0.0, sync=0.0, draw=0.0, read=0.0, pipe=0.0); t1 = time.time(); last = None

    def drain(n, off):
        c = time.time()
        with off.bind(): buf = off.texture_color.read()
        try: px = np.frombuffer(memoryview(buf), dtype=np.uint8)
        except TypeError: px = np.asarray(buf, dtype=np.uint8)
        d = time.time(); tm["read"] += d - c
        ff.stdin.write(px)
        if n in pick: np.save(os.path.join(pngdir, f"{sid}_{n:05d}.npy"), np.array(px).reshape(dh, dw, 4))
        tm["pipe"] += time.time() - d

    for i, n in enumerate(frames):
        c = time.time(); f.pose(n)
        d = time.time(); tm["pose"] += d - c
        obs.foreach_get("hide_render", hr); obs.foreach_get("hide_viewport", hv)
        for k in np.nonzero(hr != hv)[0]: obs[int(k)].hide_viewport = bool(hr[k])
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        cam = scene.camera; vm = cam.matrix_world.inverted(); pm = cam.calc_matrix_camera(dg, x=dw, y=dh)
        c = time.time(); tm["sync"] += c - d
        off = offs[i % 2]
        off.draw_view3d(scene, bpy.context.view_layer, space, region, vm, pm, do_color_management=True)
        d = time.time(); tm["draw"] += d - c
        if last: drain(*last)
        last = (n, off)
        if i % 100 == 0: log(f"frame {n} {i + 1}/{len(frames)}")
    if last: drain(*last)
    ff.stdin.close(); ff.wait(); k = max(1, len(frames))
    log(f"{sid} done {len(frames)} frames in {time.time() - t1:.1f} s: " + " ".join(f"{a} {1000 * v / k:.1f}" for a, v in tm.items()) + " ms a frame")


def go():
    try: main()
    except BaseException:
        import traceback
        traceback.print_exc(); sys.stdout.flush(); os._exit(1)
    os._exit(0)


bpy.app.timers.register(go, first_interval=0.5)
