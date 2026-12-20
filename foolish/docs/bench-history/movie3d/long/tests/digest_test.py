"""Proves that the scene digest of gate G1 (kit/state.py digest) changes for each kind of value that the renderer reads.
Run by Blender: Blender -b --factory-startup -P tests/digest_test.py. Prints one line a kind and ends with an error if one is not seen."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import bpy  # noqa: E402
from kit import boot, state  # noqa: E402,F401   boot empties the scene

D = bpy.data
sc = bpy.context.scene
col = sc.collection


def link(o): col.objects.link(o); return o


mesh = D.meshes.new("m"); mesh.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 1)], [], [(0, 1, 2), (1, 2, 3)])
mat = D.materials.new("mat"); mat.use_nodes = True; nt = mat.node_tree
mix = nt.nodes.new("ShaderNodeMix"); rgb = nt.nodes.new("ShaderNodeRGB"); val = nt.nodes.new("ShaderNodeValue")
grp = D.node_groups.new("grp", "ShaderNodeTree"); gv = grp.nodes.new("ShaderNodeValue")
mesh.materials.append(mat); mat2 = D.materials.new("mat2"); mat2.use_nodes = True
obj = link(D.objects.new("obj", mesh))
obj.shape_key_add(name="basis"); sk = obj.shape_key_add(name="up"); sk.data[0].co.z = 1
mod = obj.modifiers.new("bev", "BEVEL")
hider = link(D.objects.new("hider", mesh))
child = link(D.objects.new("child", mesh)); child.parent = obj
txt = D.curves.new("t", "FONT"); txt.body = "ab"; tobj = link(D.objects.new("tobj", txt))
cu = D.curves.new("c", "CURVE"); sp = cu.splines.new("POLY"); sp.points.add(2); cuo = link(D.objects.new("cuo", cu))
li = D.lights.new("li", "POINT"); lio = link(D.objects.new("lio", li))
cam = D.cameras.new("cam"); camo = link(D.objects.new("camo", cam)); sc.camera = camo
world = D.worlds.new("w"); world.use_nodes = True; sc.world = world
sc.render.engine = "BLENDER_EEVEE"
bg = [n for n in world.node_tree.nodes if n.type == "BACKGROUND"][0]
pr = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"][0]


def attr(o, a, v):
    def f(): setattr(o, a, v)
    return f


def item(o, i, v):
    def f(): o[i] = v
    return f


def vtx():
    mesh.vertices[2].co.x += .001


def vtx_attr():
    mesh.attributes.new("zz", "FLOAT", "POINT"); mesh.attributes["zz"].data[1].value = 1


def pt():
    sp.points[1].co.x += .01


def loc():
    obj.location.x += .01


def rot():
    obj.rotation_euler.z += .01


def parent_move():
    child.location.y += .01


def scl():
    obj.scale.x *= 1.01


MUT = [
    ("object location by .01", loc), ("object rotation by .01 rad", rot), ("object scale by 1%", scl), ("child of a moved parent", lambda: setattr(obj, "location", (0, .01, 0))),
    ("hide_render", attr(hider, "hide_render", True)),
    ("vertex position by .001", vtx), ("mesh attribute", vtx_attr), ("curve point by .01", pt),
    ("light energy by 1%", attr(li, "energy", li.energy * 1.01)), ("light colour", attr(li, "color", (1, .99, 1))), ("light radius", attr(li, "shadow_soft_size", li.shadow_soft_size + .01)),
    ("camera lens by 1%", attr(cam, "lens", cam.lens * 1.01)), ("camera focus", attr(cam.dof, "focus_distance", 3.3)), ("camera shift", attr(cam, "shift_x", .01)),
    ("world colour", lambda: setattr(bg.inputs[0], "default_value", (.5, .5, .5, 1))), ("world strength", lambda: setattr(bg.inputs[1], "default_value", 1.01)),
    ("Principled roughness by .01", lambda: setattr(pr.inputs["Roughness"], "default_value", pr.inputs["Roughness"].default_value + .01)),
    ("Principled emission strength", lambda: setattr(pr.inputs["Emission Strength"], "default_value", .01)),
    ("Mix node factor", lambda: setattr(mix.inputs[0], "default_value", .3)), ("RGB node colour", lambda: setattr(rgb.outputs[0], "default_value", (.1, .2, .3, 1))),
    ("Value node", lambda: setattr(val.outputs[0], "default_value", .5)), ("node inside a node group", lambda: setattr(gv.outputs[0], "default_value", .5)),
    ("material slot swapped", lambda: obj.material_slots[0].__setattr__("material", mat2)),
    ("text body", attr(txt, "body", "abc")), ("text size", attr(txt, "size", 1.01)),
    ("shape key weight", attr(sk, "value", .5)), ("shape key point", lambda: setattr(sk.data[1], "co", (1, .01, 0))),
    ("modifier width", attr(mod, "width", mod.width + .01)),
    ("object shadow flag", attr(obj, "visible_shadow", False)), ("object camera ray flag", attr(obj, "visible_camera", False)),
    ("eevee setting", attr(sc.eevee, "taa_render_samples", 7)), ("exposure", attr(sc.view_settings, "exposure", .3)),
]
bad = []
for name, f in MUT:
    state_before = state.digest(); again = state.digest()
    if state_before != again: bad.append(f"{name}: the digest is not stable"); continue
    f(); state_after = state.digest()
    print(("seen    " if state_after != state_before else "MISSING ") + name, flush=True)
    if state_after == state_before: bad.append(name)
if bad:
    print("digest_test FAIL, not in the digest: " + "; ".join(bad), flush=True); os._exit(1)
print("digest_test PASS", flush=True)
