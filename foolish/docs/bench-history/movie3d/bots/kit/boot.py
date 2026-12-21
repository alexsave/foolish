"""Starts Blender clean: arguments, render settings, safe frame files. Import of this module empties the scene.
The arguments after `--` are TEXDIR OUTDIR SCENE FROM TO, then options. film.py and hud.py share them."""
import glob
import os
import struct
import sys
import traceback

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
VALUED = ("--scale", "--samples", "--at", "--step", "--frames", "--gates", "--preset", "--spread", "--pick")
def opt(name, d): return type(d)(argv[argv.index(name) + 1]) if name in argv else d
def flag(name): return name in argv
ARGS = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] not in VALUED)]
TEX = ARGS[0] if ARGS else ""
OUT = ARGS[1] if len(ARGS) > 1 else ""

for _o in list(bpy.data.objects): bpy.data.objects.remove(_o)
scene = bpy.context.scene

FPS = 60
# --preset: size in percent, samples, shadow detail, edge filter, quality of a JPEG (0 is PNG). An option of its own (--scale, --samples) wins.
# prelim judges story, pace, text and sound. At 1 sample the floor has no mirror image: EEVEE traces it from the sample before.
# rough2 is rough with cheap shadows (the key light only, coarse) and bloom on the CPU (PERF.md "Rough").
# rough judges story and layout only: lite=True removes shadows, traced light, fast GI, dither, bloom and the edge filter (PERF.md "Rough").
PRESETS = {
    "rough": dict(scale=50, samples=1, shadow=.25, smooth=False, jpeg=80, lite=True),
    "rough2": dict(scale=50, samples=1, shadow=.25, smooth=False, jpeg=80, cheap=True),
    "prelim": dict(scale=50, samples=1, shadow=.25, smooth=True, jpeg=92),
    "fast": dict(scale=100, samples=4, shadow=.5, smooth=False, jpeg=98),
    "full": dict(scale=100, samples=12, shadow=1.0, smooth=False, jpeg=0),
}
PRESET = PRESETS[opt("--preset", "full")]
EXT = "png"         # settings() makes it jpg for a main pass with a JPEG preset; the lettering needs alpha, so it stays PNG


def settings(samples=None, alpha=False):
    """The look of the short cut, at the cost of the preset. samples: for a pass that needs its own count."""
    global EXT
    r = scene.render; r.engine = "BLENDER_EEVEE"; r.resolution_x, r.resolution_y = 1920, 1080; r.resolution_percentage = opt("--scale", PRESET["scale"]); r.fps = FPS
    f = r.image_settings; f.file_format = "PNG"; f.color_mode = "RGBA" if alpha else "RGB"; f.compression = 15
    r.film_transparent = alpha; r.use_file_extension = True; r.metadata_input = "SCENE"
    for a in dir(r):                    # a stamp holds the date, and two equal frames must be equal files
        if a.startswith("use_stamp"): setattr(r, a, False)
    e = scene.eevee; e.taa_render_samples = opt("--samples", samples or PRESET["samples"])
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    if alpha: return
    if PRESET["jpeg"]: EXT = "jpg"; f.file_format = "JPEG"; f.quality = PRESET["jpeg"]      # 30 ms at full size, PNG is 150 ms
    e.shadow_resolution_scale = PRESET["shadow"]
    e.use_raytracing = True; e.ray_tracing_method = "SCREEN"
    e.ray_tracing_options.resolution_scale = "2"; e.ray_tracing_options.trace_max_roughness = .35; e.use_fast_gi = True; e.fast_gi_resolution = "4"; e.fast_gi_ray_count = 1; e.fast_gi_step_count = 6
    e.shadow_ray_count = 1; e.shadow_step_count = 4; e.bokeh_max_size = 60; e.shadow_pool_size = "512"
    scene.view_settings.exposure = .15
    if PRESET.get("lite"):              # the compositor compiles its shaders again for each frame, and the shadow answer waits for the GPU
        e.use_shadows = False; e.use_raytracing = False; e.use_fast_gi = False; r.dither_intensity = 0; r.use_compositing = False
        return
    if PRESET.get("cheap"):             # shadows from the key light only, coarse; lights that a scene adds later keep their own setting
        e.use_raytracing = False; e.use_fast_gi = False; r.dither_intensity = 0; e.shadow_step_count = 1      # a 128 MB pool made the shadow answer wait 35% of the frame: the 512 of settings() stays
        for l in bpy.data.lights:
            if l.name != "key": l.use_shadow = False
            else: l.use_shadow_jitter = False         # shadow scale .125 and a 2 cm shadow texel gave speckles on the doll faces
        e.light_threshold = .1; e.use_volumetric_shadows = False; e.volumetric_tile_size = "16"; e.volumetric_samples = 16
    g = bpy.data.node_groups.new("comp", "CompositorNodeTree"); g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); scene.compositing_node_group = g
    rl, gl, out = g.nodes.new("CompositorNodeRLayers"), g.nodes.new("CompositorNodeGlare"), g.nodes.new("NodeGroupOutput")
    for nm, val in (("Type", "Bloom"), ("Quality", "Low" if PRESET.get("cheap") else "Medium"), ("Threshold", 1.6), ("Strength", .28), ("Size", .5)):
        if nm in gl.inputs: gl.inputs[nm].default_value = val
    src = rl.outputs["Image"]
    if PRESET["smooth"]: aa = g.nodes.new("CompositorNodeAntiAliasing"); g.links.new(src, aa.inputs[0]); src = aa.outputs[0]
    g.links.new(src, gl.inputs["Image"]); g.links.new(gl.outputs["Image"], out.inputs[0]); r.compositor_device = "GPU"
    # RE_RenderAnim frees the compositor before each frame (RE_FreeGPUTextureCaches), so the GPU compositor compiles its shaders for each frame
    if PRESET.get("cheap"): r.compositor_device = "CPU"


def jpeg_size(f):
    """(width, height) from the frame header of an open JPEG, or None."""
    f.seek(2)
    while True:
        m = f.read(4)
        if len(m) < 4 or m[0] != 0xFF: return None
        if 0xC0 <= m[1] <= 0xCF and m[1] not in (0xC4, 0xC8, 0xCC): h, w = struct.unpack(">xHH", f.read(5)); return w, h
        f.seek(struct.unpack(">H", m[2:])[0] - 2, 1)


def whole(fp):
    """Is this file a complete picture of the size that this run renders? A cut file or another size does not count."""
    r = scene.render; want = tuple(x * r.resolution_percentage // 100 for x in (r.resolution_x, r.resolution_y))
    try:
        with open(fp, "rb") as f:
            head = f.read(24); f.seek(-12, 2); tail = f.read()
            if head[:3] == b"\xff\xd8\xff": return tail[-2:] == b"\xff\xd9" and jpeg_size(f) == want
        return head[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", head[16:24]) == want and tail[4:8] == b"IEND"
    except (OSError, struct.error): return False


def frame_file(d, n): return os.path.join(d, f"{n:05d}.{EXT}")


def run(jobs, pose, clock):
    """Renders jobs = [(what, file)] in one animation call: pose(what) sets the scene, then the picture goes to the file. clock() gives seconds for the log.
    One call a picture tears the engine down and uploads every mesh and texture again: 60 to 120 ms each time, for the same bytes.
    Blender writes to a name of this process and the rename comes after it, so a kill never leaves a part of a frame."""
    if not jobs: return
    r, H = scene.render, bpy.app.handlers; d = os.path.dirname(jobs[0][1]); tag = f".{os.getpid()}.part"; at = [0.0, 0.0]; left = list(range(len(jobs)))
    part = lambda i: os.path.join(d, f"{i:06d}{tag}.{EXT}")
    def safe(fn):           # Blender prints an error of a handler and renders on, so end the process here
        def call(*_):
            try: fn(scene.frame_current)
            except BaseException: traceback.print_exc(); sys.stdout.flush(); sys.stderr.flush(); os._exit(1)
        return call
    def before(i):
        if not left or i != left[0]: return         # Blender goes back to the frame it started from after the last picture
        t = clock(); pose(jobs[i][0]); at[:] = [clock(), clock() - t]
    def after(i):
        if not whole(part(i)): raise RuntimeError(f"bad frame {part(i)}")
        os.replace(part(i), jobs[i][1]); left.pop(0); print(f"frame {jobs[i][0]} pose {at[1]:.3f} render {clock() - at[0]:.3f}", flush=True)
    b, a = safe(before), safe(after); H.frame_change_pre.append(b); H.render_write.append(a)
    old = scene.frame_start, scene.frame_end, scene.frame_step, scene.frame_current
    try:
        scene.frame_start, scene.frame_end, scene.frame_step = 0, len(jobs) - 1, 1; r.filepath = os.path.join(d, "######" + tag)
        bpy.ops.render.render(animation=True)
    finally:
        H.frame_change_pre.remove(b); H.render_write.remove(a); scene.frame_start, scene.frame_end, scene.frame_step, scene.frame_current = old
    if left: raise RuntimeError(f"no picture {jobs[left[0]][1]}")


def write(fp):
    """Renders the scene as it stands. For many pictures use run()."""
    part = f"{fp}.{os.getpid()}.part.{EXT}"
    scene.render.filepath = part
    bpy.ops.render.render(write_still=True)
    if not whole(part): raise RuntimeError(f"bad frame {part}")
    os.replace(part, fp)


def sweep(d):
    """Removes part files of processes that are gone."""
    for p in glob.glob(os.path.join(glob.escape(d), "*.part.*")):
        try: os.kill(int(p.split(".")[-3]), 0)
        except (OSError, ValueError): os.path.exists(p) and os.remove(p)
