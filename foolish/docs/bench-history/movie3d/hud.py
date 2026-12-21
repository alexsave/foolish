"""The overlay pass: 3D gold lettering on a transparent film. Run by Blender:
    Blender -b --factory-startup -P hud.py -- TEXDIR OUTDIR FROM TO [--at t,t] [--scale 50]"""
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import story as S

argv = sys.argv[sys.argv.index("--") + 1:]
TEX, OUT = argv[0], argv[1]
D = bpy.data
for o in list(D.objects): D.objects.remove(o)
scene = bpy.context.scene
cl = lambda x: min(1.0, max(0.0, x))
seg = lambda t, a, b: cl((t - a) / (b - a))
def outb(x): x = cl(x) - 1; return 1 + 2.4 * x ** 3 + 1.4 * x * x
inc = lambda x: cl(x) ** 3
FONT = D.fonts.load(os.path.join(TEX, "Oswald.ttf"))

def mat(name, c, metal, rough, es):
    m = D.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = es
    return m
GOLD, CREAM = mat("g", (.98, .56, .12), .75, .25, .42), mat("c", (.95, .87, .70), 0, .5, .5)
ERAM = [mat("e0", (1, .50, .08), .3, .3, .6), mat("e1", (.06, .75, .38), .3, .3, .6), mat("e2", (1, .22, .03), .3, .3, .6), mat("e3", (.12, .42, 1), .3, .3, .6)]
era = lambda k: 0 if k == 0 else 1 if k < 8 else 2 if k < 10 else 3

ITEMS = []
def put(s, size, x, y, t0, t1, m, right=False, depth=.06, fn=None, center=False):
    """One line of text. It swings in at t0 and out at t1. fn(t) gives a changing body."""
    c = D.curves.new("t", "FONT"); c.body = s; c.font = FONT; c.size = size; c.extrude = depth * size; c.bevel_depth = .018 * size; c.offset = -.012 * size; c.resolution_u = 5
    c.align_x = "CENTER" if center else "RIGHT" if right else "LEFT"; c.align_y = "CENTER"; c.materials.append(m)
    o = D.objects.new("t", c); scene.collection.objects.link(o); o.hide_render = True
    ITEMS.append(dict(o=o, x=x, y=y, t0=t0, t1=t1, d=0 if center else 1 if right else -1, fn=fn, size=size)); return o

def num(v, ref):
    return f"{v:,.0f}" if ref >= 60 else f"{v:.1f}" if ref >= 10 else f"{v:.2f}"
def counter(v, a, b, unit, ease=lambda u: u):
    return lambda t: num(v * ease(seg(t, a, b)), v) + unit

L, RX = -7.45, 7.45
DATE = ["26 June 2025", "7 August 2025", "11 January 2026", "22 June 2026", "22 June 2026", "9 July 2026", "18 September 2026", "14 October 2026", "14 October 2026", "18 October 2026", "19 October 2026", "20 October 2026", "11 November 2026", "14 November 2026"]
put("One move.", 1.5, .55, .95, 1.6, 8.1, GOLD); put("Fourteen servers.", 1.05, .55, -.45, 2.5, 8.2, CREAM); put("The foolish backend, 2025 to 2026", .42, .6, -1.4, 3.4, 8.3, CREAM)
for k, r in enumerate(S.R):
    a, b = r["t0"] + 1.55, r["t0"] + r["dur"] - .25; h = S.hops(k); h0, h1 = h[0][2], h[-1][3]
    put(r["n"], 1.15, L, 3.52, a, b, ERAM[era(k)]); w = .80 if len(r["n"]) == 2 else 1.18
    put(r["t"], .72, L + w + .6, 3.74, a + .1, b + .05, GOLD); put(r["s"], .39, L + w + .62, 3.10, a + .2, b + .1, CREAM); put(DATE[k], .28, L + .03, 2.60, a + .3, b + .12, CREAM)
    if r.get("fix"): put("Shown with one small patch. As shipped, it stalled under load.", .32, L, -4.1, a + .4, b + .14, CREAM)
    e1 = h[0][3] if k == 0 else h1
    put("", .98, RX, 3.66, h0 - .25, b, GOLD, True, fn=counter(r["ms"], h0, e1, " ms")); put("median move, same region", .30, RX, 2.94, h0 - .15, b + .05, CREAM, True)
    n0 = h1 + .15
    if k == 0:
        put("", .98, RX, 2.02, e1 + .2, b, GOLD, True, fn=counter(502, e1 + .3, h[1][2], " ms")); put("median push, behind the 1 s timer", .30, RX, 1.30, e1 + .3, b + .05, CREAM, True)
    y = .38 if k == 0 else 2.02
    put("", .98, RX, y, n0, b, ERAM[era(k)], True, fn=counter(r["sat"], n0 + .1, n0 + .9, " moves/s", lambda u: 1 - (1 - u) ** 3)); put("at full load", .30, RX, y - .72, n0 + .1, b + .05, CREAM, True)

f0, f1, e = S.COUNT0, S.COUNT1, S.HOLD
put("One second, slowed down.", .80, L, 3.72, S.FIN + .6, f1 + .3, GOLD); put("Each card is one move.", .48, L, 2.96, S.FIN + .9, f1 + .35, CREAM)
put("", .50, RX, 2.86, f0 - .2, f1 + .55, CREAM, True, fn=lambda t: f"M13: {int(52672 * seg(t, f0, f1)):,} moves"); put("", 1.1, RX, 3.66, f0 - .6, f1 + .5, GOLD, True, fn=lambda t: f"{seg(t, f0, f1):.3f} s")
put("M13, 14 November 2026", .30, L, .62, f1 + .7, e + .3, ERAM[3]); put("52,672 moves/s", 1.0, L, -.12, f1 + .8, e + .35, GOLD); put("on a t4g.nano: 2 vCPU, 0.5 GiB of memory", .38, L, -.90, f1 + 1.0, e + .4, CREAM)
put("M0, on the same machine: 55.5", .38, L, -1.48, f1 + 1.5, e + .45, CREAM)
put("The load test itself capped M9.", .25, L, -4.2, f1 + 1.3, e + .3, CREAM); put("Full load is 96 games, or 40 on Supabase (Free plan limit).", .25, L, -3.8, f1 + 1.2, e + .3, CREAM)
put("foolish.cards", 1.5, 0, .1, e + 5.0, 1e9, CREAM, center=True)

cam = D.objects.new("cam", D.cameras.new("cam")); scene.collection.objects.link(cam); scene.camera = cam; cam.location = (0, 0, 20); cam.data.lens = 45; cam.data.clip_end = 100
for loc, en, c, sz in (((-6, 6, 9), 900, (1, .9, .75), 4), ((8, 3, 7), 600, (1, .75, .5), 3), ((0, -6, 8), 250, (.6, .7, 1), 5)):
    l = D.lights.new("l", "AREA"); l.energy = en; l.color = c; l.size = sz; o = D.objects.new("l", l); scene.collection.objects.link(o); o.location = loc
    from mathutils import Vector
    o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
w = D.worlds.new("w"); scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.12, .09, .07, 1)

def pose(t):
    any_on = False
    for i in ITEMS:
        o = i["o"]; on = i["t0"] < t < i["t1"] + .5; o.hide_render = not on
        if not on: continue
        any_on = True; u, v = outb(seg(t, i["t0"], i["t0"] + .65)), inc(seg(t, i["t1"], i["t1"] + .45)); d = i["d"]
        if i["fn"]:
            b = i["fn"](t)
            if o.data.body != b: o.data.body = b
        if d: o.location = (i["x"] + d * ((1 - u) * 5 + v * 9), i["y"], (1 - u) * 3 + v * 3); o.rotation_euler = (math.radians(-4), d * math.radians(-9 - 80 * (1 - u) - 60 * v) + .012 * math.sin(t * .9), 0)
        else: o.location = (0, i["y"], 0); o.scale = (max(1e-3, u),) * 3; o.rotation_euler = (0, (1 - u) * 1.5, 0)
    return any_on

r = scene.render; r.engine = "BLENDER_EEVEE"; r.film_transparent = True; r.resolution_x, r.resolution_y = 1920, 1080; r.resolution_percentage = int(argv[argv.index("--scale") + 1]) if "--scale" in argv else 100
r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"; r.image_settings.compression = 15; scene.eevee.taa_render_samples = 12; scene.view_settings.view_transform = "Khronos PBR Neutral"
if "--at" in argv: frames = [int(float(x) * S.FPS) for x in argv[argv.index("--at") + 1].split(",")]
else: frames = range(int(argv[2]), min(int(argv[3]), S.FRAMES))
os.makedirs(OUT, exist_ok=True)
for n in frames:
    fp = os.path.join(OUT, f"{n:05d}.png")
    if os.path.exists(fp): continue
    pose(n / S.FPS); r.filepath = fp + ".part.png"; bpy.ops.render.render(write_still=True); os.replace(fp + ".part.png", fp); print("frame", n, flush=True)
