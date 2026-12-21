"""S22 from the kit's finale alone, with the row of story.py: the stacks, the swarm and the camera ride.
With LABELS=legacy it sets the labels as the short cut did, with its hand offsets: gate G4 must reject them."""
import os
import story
ROW = story.scene("S22"); ID = "FINALE"


def build(k):
    global kit, fin, labels
    kit = k; kit.own_plates("stack"); r = ROW.rows
    fin = kit.finale(count=r["count"], orbit=r["orbit"], rise=r["rise"])
    labels = []
    if os.environ.get("LABELS"):
        for j in range(14):
            n = f"{story.N[j]:,}"
            labels.append([kit.label(f"M{j}", .34), kit.label(n, .46)] if j > 9 else [kit.label(f"M{j}   {n}", .27)])


def pose(t):
    fin.frame(t)
    if not labels or not ROW.rows["labels"][0] < t < ROW.rows["orbit"][0]: return
    from kit import cam, world
    pos, tg, f, foc = fin.camera(t); cam.place(pos, tg, f, foc); inv = kit.RIG.matrix_basis.inverted(); s = 1.35 / kit.RIG.scale.x
    for j, L in enumerate(labels):
        top = fin.top(j, t) + kit.Vector((0, 0, .20)); side = cam.CAM.rotation_quaternion @ kit.Vector((1, 0, 0)); top += side * {11: 1.02, 10: -1.08, 1: 1.25}.get(j, 0) - kit.Vector((0, 0, .55 if j in (10, 11) else 0)); top += (pos - top).normalized() * 1.8
        for o, dz in zip(L, (.50, .06) if len(L) > 1 else (0,)): kit.face(o, inv @ (top + kit.Vector((0, 0, dz * 1.35))), s=s)
