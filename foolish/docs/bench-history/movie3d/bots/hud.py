"""The lettering pass of the long cut: gold and cream 3D lettering on a transparent film. Run by Blender, with the arguments of film.py:
    Blender -b --factory-startup -P hud.py -- TEXDIR OUTDIR SCENE FROM TO [--scale 50] [--samples 8] [--step 2] [--at 1.5,7] [--frames 3,9] [--force]
    --stats prints the number of distinct pictures of the scene and renders nothing.
What is on screen at a time comes from hudplan.py, which needs no Blender. A frame is a pure function of its number, and most frames
repeat the one before, so each distinct plan is rendered once, to OUTDIR/SCENE/pics/KEY.png. A frame OUTDIR/SCENE/00000.png is a link
to its picture. A stopped run continues where it was, and a change in the story or in this file gives other keys, so old pictures never show."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit import boot        # boot empties the scene, so it comes first

import bpy
import bmesh
from mathutils import Matrix, Vector

import hudplan as P
import story
from kit.ease import cl

D = bpy.data
FONT_FILE = "Oswald.ttf"
HUD_SAMPLES = 4         # measured: 2 samples is 0.16 s a picture and 8 is 0.23 s, and the lettering of 4 and 8 looks the same
GOLD, CREAM = (.98, .56, .12), (.95, .87, .70)           # the short cut's lettering colours; the kit's gold and cream are the same hues
ERA = [(1, .50, .08), (.06, .75, .38), (1, .22, .03), (.12, .42, 1)]
BEAD = {"red": (1, .12, .08), "amber": (1, .72, .10)}
TEXT_ROT = ("rotation_euler",)


def material(name, c, metal, rough, es):
    m = D.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = es
    return m


def panel():
    m = D.materials.new("p"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; m.surface_render_method = "BLENDED"
    b.inputs["Base Color"].default_value = (.01, .008, .008, 1); b.inputs["Roughness"].default_value = 1; b.inputs["Alpha"].default_value = .62
    return m


def materials(k):
    e = ERA[P.era(k)] if P.era(k) is not None else GOLD
    return {"gold": material("g", GOLD, .75, .25, .42), "cream": material("c", CREAM, 0, .5, .5), "era": material("e", e, .3, .3, .6),
            "red": material("br", BEAD["red"], .3, .25, .7), "amber": material("ba", BEAD["amber"], .3, .25, .7), "panel": panel()}


def band_material(name):
    """A black patch with soft edges: the alpha is BAND_PEAK times the fade (the Value node "fade") times the flat middle with a feather on each side."""
    m = D.materials.new(name); m.use_nodes = True; m.surface_render_method = "BLENDED"; n = m.node_tree.nodes; l = m.node_tree.links; n.clear()
    uv = n.new("ShaderNodeUVMap"); sep = n.new("ShaderNodeSeparateXYZ"); l.new(uv.outputs[0], sep.inputs[0]); prod = None
    for ax in (0, 1):
        edge = n.new("ShaderNodeMath"); edge.operation = "SUBTRACT"; l.new(sep.outputs[ax], edge.inputs[0]); edge.inputs[1].default_value = .5      # -.5 to .5
        a = n.new("ShaderNodeMath"); a.operation = "ABSOLUTE"; l.new(edge.outputs[0], a.inputs[0])
        r = n.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"; r.clamp = True; l.new(a.outputs[0], r.inputs[0])
        r.inputs[1].default_value = .0; r.inputs[2].default_value = .5; r.inputs[3].default_value = 1.0; r.inputs[4].default_value = 0.0     # the middle value is set by the mesh: see make_band
        r.label = "ax%d" % ax
        if prod is None: prod = r.outputs[0]
        else:
            mu = n.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; l.new(prod, mu.inputs[0]); l.new(r.outputs[0], mu.inputs[1]); prod = mu.outputs[0]
    fade = n.new("ShaderNodeValue"); fade.name = "fade"
    mu = n.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; l.new(prod, mu.inputs[0]); l.new(fade.outputs[0], mu.inputs[1])
    mu2 = n.new("ShaderNodeMath"); mu2.operation = "MULTIPLY"; l.new(mu.outputs[0], mu2.inputs[0]); mu2.inputs[1].default_value = P.BAND_PEAK
    tr, em, mix, out = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeEmission"), n.new("ShaderNodeMixShader"), n.new("ShaderNodeOutputMaterial")
    em.inputs["Color"].default_value = (0, 0, 0, 1); l.new(mu2.outputs[0], mix.inputs[0]); l.new(tr.outputs[0], mix.inputs[1]); l.new(em.outputs[0], mix.inputs[2]); l.new(mix.outputs[0], out.inputs[0])
    return m


def make_band(x0, x1, hy, edge_x, edge_y):
    """A flat patch from x0 to x1 and -hy to hy around its anchor. edge_x, edge_y: the feather as a part of the half size on each side (0 to 1)."""
    me = D.meshes.new("band"); bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    vs = [bm.verts.new(p) for p in ((x0, -hy, -.12), (x1, -hy, -.12), (x1, hy, -.12), (x0, hy, -.12))]
    f = bm.faces.new(vs)
    for lp, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uv].uv = c
    bm.to_mesh(me); bm.free()
    return me


def band_shape(sp, lines, objs, slots, font):
    """(x0, x1, hy, feather x, feather y) of the band of a caption, from the width of its widest line."""
    wide = 0.0
    for slot in slots:
        o = objs[slot]; o.data.body = lines[slot[2]]; bpy.context.view_layer.update(); wide = max(wide, o.dimensions.x)
    px, py = P.BAND_PAD; fx, fy = P.BAND_FEATHER
    hx = wide / 2 + px + fx; hy = (len(lines) - 1) * P.zones.step(sp.size) / 2 + sp.size * .42 + py + fy
    if sp.align == 0: x0, x1 = -hx, hx
    elif sp.align > 0: x0, x1 = -(wide + px + fx), px + fx
    else: x0, x1 = -(px + fx), wide + px + fx
    return x0, x1, hy, fx, fy


def make_mesh(kind, size):
    me = D.meshes.new(kind); bm = bmesh.new()
    if kind == "wire":
        bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=.018, radius2=.018, depth=size, matrix=Matrix.Rotation(1.5707963, 4, "Y"))
    elif kind == "panel":
        b = P.zones.CARD_BOX; w, h = b[2] - b[0] + .5, b[3] - b[1] + .3
        for x, y in ((-w, -h), (w, -h), (w, h), (-w, h)): bm.verts.new((x / 2, y / 2, -.12))
        bm.faces.new(list(bm.verts))
    else:
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=size)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me


def build(s, lens=45):
    """The camera, the lights and one object for each slot of the scene."""
    scene = bpy.context.scene
    font = D.fonts.load(os.path.join(boot.TEX, FONT_FILE)); mats = materials(s.k); objs = {}
    specs = P.all_specs(s)
    for slot, sp in specs.items():
        if sp.kind == "band": continue          # after the text: its size is the size of the lines
        if sp.kind == "text":
            c = D.curves.new("t", "FONT"); c.body = "."; c.font = font; c.size = sp.size; c.extrude = sp.depth * sp.size; c.bevel_depth = .018 * sp.size
            c.offset = -.012 * sp.size; c.resolution_u = 5; c.align_x = {-1: "LEFT", 0: "CENTER", 1: "RIGHT"}[sp.align]; c.align_y = "CENTER"; c.materials.append(mats[sp.mat])
            o = D.objects.new("t", c)
        else:
            me = make_mesh(sp.kind, sp.size); me.materials.append(mats[sp.mat]); o = D.objects.new(sp.kind, me)
        scene.collection.objects.link(o); o.hide_render = True; objs[slot] = o
    tag = P.tag_of(s)
    for slot, sp in specs.items():
        if sp.kind != "band": continue
        lines = [ln[0] for ln in P.zones.lines(s.texts[slot[1]], tag)]
        x0, x1, hy, fx, fy = band_shape(sp, lines, objs, [("t", slot[1], j) for j in range(len(lines))], font)
        m = band_material("band"); me = make_band(x0, x1, hy, fx, fy); me.materials.append(m)
        for ax, (lo, hi, fe) in enumerate(((x0, x1, fx), (-hy, hy, fy))):        # the flat middle ends where the feather starts: .5 is the edge of the patch
            r = next(nd for nd in m.node_tree.nodes if nd.label == "ax%d" % ax); r.inputs[1].default_value = .5 - fe / (hi - lo)
        o = D.objects.new("band", me); scene.collection.objects.link(o); o.hide_render = True; objs[slot] = o
    cam = D.objects.new("cam", D.cameras.new("cam")); scene.collection.objects.link(cam); scene.camera = cam
    cam.location = (0, 0, 20); cam.data.lens = lens; cam.data.clip_end = 100
    for loc, en, c, sz in (((-6, 6, 9), 900, (1, .9, .75), 4), ((8, 3, 7), 600, (1, .75, .5), 3), ((0, -6, 8), 250, (.6, .7, 1), 5)):
        l = D.lights.new("l", "AREA"); l.energy = en; l.color = c; l.size = sz; l.use_shadow = False
        o = D.objects.new("l", l); scene.collection.objects.link(o); o.location = loc
        o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    w = D.worlds.new("w"); scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.12, .09, .07, 1)
    return objs


def draw(objs, plan):
    """Sets every slot: the ones in the plan are shown, the rest are hidden."""
    on = set()
    for slot, body, x, y, z, rx, ry, rz, sc in plan:
        o = objs[slot]; on.add(slot); o.hide_render = False
        if slot[0] == "b": o.data.materials[0].node_tree.nodes["fade"].outputs[0].default_value = float(body)
        if o.type == "FONT" and o.data.body != body: o.data.body = body
        o.location = (x, y, z); o.rotation_euler = (rx, ry, rz); o.scale = (sc, sc, sc)
    for slot, o in objs.items():
        if slot not in on and not o.hide_render: o.hide_render = True


def link(fp, pic):
    """frame -> picture, as a relative link; the old link or file is replaced in one step."""
    tmp = f"{fp}.{os.getpid()}.lnk"
    os.symlink(os.path.relpath(pic, os.path.dirname(fp)), tmp); os.replace(tmp, fp)


def main():
    if len(boot.ARGS) < 5: raise SystemExit(__doc__)
    t0 = time.time(); sid, a, b = boot.ARGS[2], int(boot.ARGS[3]), int(boot.ARGS[4]); s = story.scene(sid)
    boot.settings(samples=HUD_SAMPLES, alpha=True)
    scene = bpy.context.scene; scene.view_settings.view_transform = "Khronos PBR Neutral"; scene.render.image_settings.compression = 3     # a picture is a work file
    if boot.flag("--frames"): frames = [int(x) for x in boot.opt("--frames", "").split(",")]
    elif boot.flag("--at"): frames = [min(s.frames - 1, round(float(x) * boot.FPS)) for x in boot.opt("--at", "").split(",")]
    else: frames = range(a, min(b or s.frames, s.frames), boot.opt("--step", 1))
    salt = P.salt("hud.py", "hudplan.py", "kit/zones.py", "kit/ease.py") + f"/{scene.eevee.taa_render_samples}"
    plans = {n: P.items(s, n / boot.FPS) for n in frames}
    keys = {n: P.key(s, n / boot.FPS, salt) for n in frames}
    if boot.flag("--stats"):
        print(f"{sid} {len(frames)} frames, {len(set(keys.values()))} pictures", flush=True); return
    out = os.path.join(boot.OUT, sid); pics = os.path.join(out, "pics"); os.makedirs(pics, exist_ok=True); boot.sweep(pics)
    objs = build(s); t1 = time.time(); jobs = {}
    for n in frames:
        pic = os.path.join(pics, keys[n] + ".png")
        if pic not in jobs and (boot.flag("--force") or not boot.whole(pic)): jobs[pic] = n
    boot.run([(n, pic) for pic, n in jobs.items()], lambda n: draw(objs, plans[n]), time.time)      # the pictures first, then the links: a link never points to nothing
    for n in frames:
        pic = os.path.join(pics, keys[n] + ".png"); fp = boot.frame_file(out, n)
        if not (os.path.islink(fp) and os.readlink(fp) == os.path.relpath(pic, out) and boot.whole(fp)): link(fp, pic)
    print(f"{sid} done: {len(jobs)} new pictures for {len(frames)} frames in {time.time() - t0:.0f} s (setup {t1 - t0:.1f} s)", flush=True)


if __name__ == "__main__":
    try: main()
    except SystemExit: raise
    except BaseException:           # Blender ends with 0 after a Python error, so a script could not see it
        import traceback
        traceback.print_exc(); sys.stdout.flush(); sys.stderr.flush(); os._exit(1)
