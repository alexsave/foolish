"""Proves that kit/state.py rest() puts back each value bit for bit, so a frame posed alone and a frame posed after others have one digest (gate G1).
Python finds -0.0 equal to 0.0, so a compare with != keeps a -0.0 that an earlier pose set; the digest sees it and G1 fails.
Run by Blender: Blender -b --factory-startup -P tests/rest_test.py. Prints one line a kind and ends with an error if one is not put back."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import bpy  # noqa: E402
from kit import boot, state  # noqa: E402,F401   boot empties the scene

D = bpy.data
sc = bpy.context.scene
mesh = D.meshes.new("m"); mesh.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
obj = D.objects.new("obj", mesh); sc.collection.objects.link(obj)
li = D.lights.new("li", "POINT"); li.energy = 0.0; lio = D.objects.new("lio", li); sc.collection.objects.link(lio)
mat = D.materials.new("mat"); val = mat.node_tree.nodes.new("ShaderNodeValue"); val.outputs[0].default_value = 0.0
rgb = mat.node_tree.nodes.new("ShaderNodeRGB"); rgb.outputs[0].default_value = (0.0, .5, .5, 1.0)
state.snap(); base = state.digest()


def neg(o, a, i=None):
    def f():
        if i is None: setattr(o, a, -0.0)
        else: v = list(getattr(o, a)); v[i] = -0.0; setattr(o, a, v)
    return f


MUT = [
    ("object rotation -0.0", neg(obj, "rotation_euler", 2)), ("object location -0.0", neg(obj, "location", 0)),
    ("light energy -0.0", neg(li, "energy")), ("Value node -0.0", neg(val.outputs[0], "default_value")),
    ("RGB node channel -0.0", neg(rgb.outputs[0], "default_value", 0)),
]
bad = []
for name, f in MUT:
    f(); changed = state.digest() != base
    state.rest(); back = state.digest() == base
    print(("back    " if back else "KEPT    ") + name + ("" if changed else " (the digest did not see the change)"), flush=True)
    if not back or not changed: bad.append(name)
if bad:
    print("rest_test FAIL: " + "; ".join(bad), flush=True); os._exit(1)
print("rest_test PASS", flush=True)
