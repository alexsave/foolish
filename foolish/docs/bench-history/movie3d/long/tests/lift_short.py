"""Frame 3000 of the short cut without the dust: the reference of the lift test. Arguments: TEXDIR OUTDIR FROM TO."""
import os, sys
import bpy
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
import film as F
F.pose(50.0); F.DUST.hide_render = True; F.scene.render.filepath = os.path.join(F.OUT, "lift_short.png"); bpy.ops.render.render(write_still=True)
