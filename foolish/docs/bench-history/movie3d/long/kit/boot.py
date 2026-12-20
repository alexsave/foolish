"""Starts Blender clean: arguments, render settings, safe frame files. Import of this module empties the scene.
The arguments after `--` are TEXDIR OUTDIR SCENE FROM TO, then options. film.py and hud.py share them."""
import glob
import os
import struct
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
VALUED = ("--scale", "--samples", "--at", "--step", "--frames", "--gates")
def opt(name, d): return type(d)(argv[argv.index(name) + 1]) if name in argv else d
def flag(name): return name in argv
ARGS = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] not in VALUED)]
TEX = ARGS[0] if ARGS else ""
OUT = ARGS[1] if len(ARGS) > 1 else ""

for _o in list(bpy.data.objects): bpy.data.objects.remove(_o)
scene = bpy.context.scene

SAMPLES = 12        # measured: 12 is 1.5 s a frame and 41 dB against 64 samples; 16 is 1.9 s and 43 dB
FPS = 60


def settings(samples=SAMPLES, alpha=False):
    """The look of the short cut. GPU samples are 80% of a frame, so keep the count low here and use --samples to raise it."""
    r = scene.render; r.engine = "BLENDER_EEVEE"; r.resolution_x, r.resolution_y = 1920, 1080; r.resolution_percentage = opt("--scale", 100); r.fps = FPS
    f = r.image_settings; f.file_format = "PNG"; f.color_mode = "RGBA" if alpha else "RGB"; f.compression = 15
    r.film_transparent = alpha; r.use_file_extension = True; r.metadata_input = "SCENE"
    for a in dir(r):                    # a stamp holds the date, and two equal frames must be equal files
        if a.startswith("use_stamp"): setattr(r, a, False)
    e = scene.eevee; e.taa_render_samples = opt("--samples", samples)
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    if alpha: return
    e.use_raytracing = True; e.ray_tracing_method = "SCREEN"
    e.ray_tracing_options.resolution_scale = "2"; e.ray_tracing_options.trace_max_roughness = .35; e.use_fast_gi = True; e.fast_gi_resolution = "4"; e.fast_gi_ray_count = 1; e.fast_gi_step_count = 6
    e.shadow_ray_count = 1; e.shadow_step_count = 4; e.bokeh_max_size = 60; e.shadow_pool_size = "512"
    scene.view_settings.exposure = .15
    g = bpy.data.node_groups.new("comp", "CompositorNodeTree"); g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); scene.compositing_node_group = g
    rl, gl, out = g.nodes.new("CompositorNodeRLayers"), g.nodes.new("CompositorNodeGlare"), g.nodes.new("NodeGroupOutput")
    for nm, val in (("Type", "Bloom"), ("Quality", "Medium"), ("Threshold", 1.6), ("Strength", .28), ("Size", .5)):
        if nm in gl.inputs: gl.inputs[nm].default_value = val
    g.links.new(rl.outputs["Image"], gl.inputs["Image"]); g.links.new(gl.outputs["Image"], out.inputs[0]); r.compositor_device = "GPU"


def whole(fp):
    """Is this file a complete PNG of the size that this run renders? A cut file or another size does not count."""
    r = scene.render; want = tuple(x * r.resolution_percentage // 100 for x in (r.resolution_x, r.resolution_y))
    try:
        with open(fp, "rb") as f:
            head = f.read(24); f.seek(-12, 2); tail = f.read()
        return head[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", head[16:24]) == want and tail[4:8] == b"IEND"
    except (OSError, struct.error): return False


def frame_file(d, n): return os.path.join(d, f"{n:05d}.png")


def write(fp):
    """Renders to a name of this process, then renames. A kill leaves the old frame or no frame, never a part of one."""
    part = f"{fp}.{os.getpid()}.part.png"
    scene.render.filepath = part
    bpy.ops.render.render(write_still=True)
    if not whole(part): raise RuntimeError(f"bad frame {part}")
    os.replace(part, fp)


def sweep(d):
    """Removes part files of processes that are gone."""
    for p in glob.glob(os.path.join(glob.escape(d), "*.part.png")):
        try: os.kill(int(p.split(".")[-3]), 0)
        except (OSError, ValueError): os.path.exists(p) and os.remove(p)
