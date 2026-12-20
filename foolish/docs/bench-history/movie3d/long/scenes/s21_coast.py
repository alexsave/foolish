"""S21, from the other coast: a move on M13 takes 70.3 ms, and the server's share is at most 0.21 ms.
A road of 70 gold tiles runs from a lantern to a very small doll. A red sliver of 0.21 tile stands at the doll end.
Then a ruler with a log scale shows all fourteen builds with their own waits: the dolls stand in a row in the order of their waits,
and a thin gold line goes from each doll to its true place on the ruler. M1 made no move and stands past the end, on its side."""
import math

import numpy as np
from mathutils import Vector

from kit import organ as org

ID = "S21"
PITCH, TILES = .13, 70                      # one tile is one millisecond
XL = -TILES * PITCH / 2                     # the lantern end of the road
XR = -XL                                    # the doll end
SLIVER_W = .21 * PITCH                      # 0.21 of a tile
RULER_Y = 7.0                               # the middle of the ruler, in rig units: far from the road
BAR_Y, LANE_F, LANE_B = -1.3, .55, 1.85     # the bar and the two rows of dolls, in the frame of the ruler
X0, X1, MS0, MS1 = -5.0, 5.0, 50.0, 20000.0
DOLL_H, GAP = 1.5, .75
ARRIVE = 15.0                               # the first doll starts to slide


KEYS = RULER_KEYS = None
CUTS = [ARRIVE]                         # the road ends, and the ruler starts with a cut


def emphasis(t):
    """After the frame is set: the plate that the caption just named is large, the others are small until the ruler is whole."""
    whole = kit.sm(kit.seg(t, 20.2, 20.8))
    for j in range(14):
        ta = kit.s.plates[0].t + 0.0
        ta = next(p.t for p in kit.s.plates if p.obj == f"ruler{j}")
        age = t - ta; cur = kit.sm(kit.seg(age, 0, .15)) * (1 - kit.sm(kit.seg(age, .7, 1.0)))
        f = (.80 + .35 * cur) * (1 - whole) + whole
        for t0, root in dolls[j].plates:
            if root is not None and not root.hide_render: root.scale = tuple(x * f for x in root.scale)


def tx(ms): return X0 + (X1 - X0) * math.log10(ms / MS0) / math.log10(MS1 / MS0)


def build(k):
    global KEYS, RULER_KEYS, kit, road, lit, lantern, glass, sliver, sl_dial, ruler, dolls, places, order, leaders, lead_dial, rings, ring_dial, tick_labels, hero, nod, m13, note, ends
    kit = k; mats, mesh, F = kit.mats, kit.mesh, kit.facts.F
    KEYS = [x for x in kit.s.keys if x[0] <= 14.4] + [(15.0, *kit.s.keys[3][1:])]
    RULER_KEYS = [(15.0, 0, 30, 12.6, "ruler", 28), (28.0, 0, 30, 11.8, "ruler", 28)]
    fin = kit.finish; kit.finish = lambda t: (fin(t), emphasis(t))[0]
    # ---- the road: 70 tiles in one mesh; a tile lights when the float of the dial passes its number
    items, idx = [], []
    for i in range(TILES): items.append((XL + (i + .5) * PITCH, 0, 0, PITCH * .88, .17, .03, 0)); idx += [i] * 8
    me = org.boxes("road21", items, [])
    m = mats.mat("road21", (.35, .22, .06), 1, .3, emit=(1, .55, .12), es=0); nt = m.node_tree; nd, ln = nt.nodes, nt.links
    me.attributes.new("tile", "FLOAT", "POINT"); me.attributes["tile"].data.foreach_set("value", np.array(idx, np.float32))
    at = nd.new("ShaderNodeAttribute"); at.attribute_name = "tile"; at.attribute_type = "GEOMETRY"
    lit = nd.new("ShaderNodeValue"); lit.outputs[0].default_value = 0.0
    sub = nd.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; ln.new(lit.outputs[0], sub.inputs[0]); ln.new(at.outputs["Fac"], sub.inputs[1])
    cl = nd.new("ShaderNodeMath"); cl.operation = "MULTIPLY"; cl.use_clamp = True; ln.new(sub.outputs[0], cl.inputs[0]); cl.inputs[1].default_value = 1.0
    st = nd.new("ShaderNodeMath"); st.operation = "MULTIPLY"; ln.new(cl.outputs[0], st.inputs[0]); st.inputs[1].default_value = 6.0
    b = nd["Principled BSDF"]; ln.new(st.outputs[0], b.inputs["Emission Strength"]); b.inputs["Emission Color"].default_value = (1, .55, .12, 1)
    mx = nd.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (.2, .12, .03, 1); mx.inputs[7].default_value = (1, .66, .22, 1)
    ln.new(cl.outputs[0], mx.inputs[0]); ln.new(mx.outputs[2], b.inputs["Base Color"])
    me.materials.append(m)
    road = kit.actor("road", (0, 0, 0), centre=(0, 0, 0)); mesh.obj("road21", me, road.e)
    lantern = org.lantern("lantern_far", (XL - .3, 0, 0), "other coast"); lantern.lsize, lantern.plate_at = .26, (.35, -.55, 0); lantern.put(show=False)
    # ---- the red sliver: 0.21 of a tile
    rm = mats.mat("sliver", (.5, .01, .01), 0, .05, 1, emit=(1, .04, .02), es=1.0); sl_dial = mats.dial(rm)
    sliver = kit.actor("sliver", (XR + .012 + SLIVER_W / 2, 0, 0), centre=(0, 0, .06))
    sliver.label, sliver.lsize, sliver.plate_at = "the server", .03, (0, -.11, .0)
    mesh.box("sliver_g", SLIVER_W, .17, .16, sliver.e, rm, (0, 0, 0), .003)
    # ---- the doll of M13 stands at the end of the road; the others stand in the row of the ruler
    for j in range(14): kit.doll(j)
    hero = kit.hero()
    waits = {j: F[f"F{10 + j}.far"].value for j in range(14)}
    rank = sorted((j for j in range(14) if waits[j]), key=lambda j: (waits[j], -j))
    order = rank + [j for j in range(14) if not waits[j]]
    places = {}
    for i, j in enumerate(rank): places[j] = (-GAP * 6 + i * GAP, tx(waits[j]), LANE_F if i % 2 == 0 else LANE_B)
    places[1] = (GAP * 6 + 1.45, None, LANE_F)
    # ---- the ruler: a bar with ticks, lines to the dolls, a note on the scale
    anchor = kit.actor("ruler", (0, RULER_Y, 0), centre=(.6, .5, .95))                      # the camera aims at this one: it never moves
    ruler = kit.actor("ruler_set", (0, RULER_Y, 0), centre=(.5, .5, .5))                  # the bar, the ticks and the lines: it rises
    gold, ink = mats.GOLD, mats.INK
    mesh.box("bar", X1 - X0 + .8, .16, .05, ruler.e, gold, (0, BAR_Y, 0), .012)
    tick_labels = []
    for ms, big, name in ((50, 0, "50 ms"), (100, 1, "100 ms"), (200, 0, ""), (500, 0, ""), (1000, 1, "1 s"), (2000, 0, ""), (5000, 0, ""), (10000, 1, "10 s"), (20000, 0, "20 s")):
        mesh.box("tick", .035, .16 + (.24 if big else .1), .03, ruler.e, gold, (tx(ms), BAR_Y - (.12 if big else .05), .0), .006)
        if name: tick_labels.append((kit.label(name, .42), tx(ms)))
    note = kit.label("Log scale: each long mark is 10 times the one before", .30)
    lm = mats.mat("lead21", (.25, .15, .04), 1, .3, emit=(1, .55, .12), es=.8); lead_dial = mats.dial(lm)
    lb = mats.mat("lead21b", (.05, .1, .25), 1, .3, emit=(.15, .5, 1), es=.8); lbd = mats.dial(lb)
    leaders = []
    ends = {}
    blue = (10, 11, 12, 13)
    for j in range(14):
        if places[j][1] is None: continue
        xd, xt, ly = places[j]; dx, dy = xt - xd, BAR_Y - ly; L = math.hypot(dx, dy)
        e = mesh.box(f"lead{j}", .022, L, .012, ruler.e, lb if j in blue else lm, ((xd + xt) / 2, (ly + BAR_Y) / 2, .0), .004)
        e.rotation_euler = (0, 0, math.atan2(-dx, dy)); leaders.append(e)
        mesh.ball("tickdot", .05, ruler.e, lb if j in blue else lm, (xt, BAR_Y, .03))
    lead_dial = (lead_dial, lbd)
    # ---- a glow under the four blue dolls
    gm = mats.mat("glow21", (0, 0, 0), emit=(.15, .5, 1), es=0); ring_dial = mats.dial(gm); rings = []
    # ---- the doll actors: a doll hangs under an actor, so that its plate and its place are one thing
    dolls = {}
    for j in range(14):
        a = kit.actor(f"ruler{j}", (0, 0, 0), centre=(0, 0, DOLL_H / 2)); d = kit.doll(j); d.e.parent = a.e
        i = order.index(j); lv = (i // 2) % 2 + (0 if i % 2 == 0 else 2); a.plate_at = (-.9 if j == 1 else 0, -.55, DOLL_H + .16 + .56 * lv); a.lsize, a.tilt = (.34 if j == 1 else .29), .02
        if lv: mesh.box(f"stalk{j}", .014, .014, .56 * lv + .1, a.e, gold, (0, -.55, DOLL_H - .05), 0)
        dolls[j] = a
        if j in blue: rings.append(mesh.ring(f"halo{j}", .5, .03, a.e, gm, (0, 0, .02), n=48))
    for j in blue: kit.vis(rings[blue.index(j)], False)


def lane(j):
    """Where doll j stands in the row of the ruler, in rig units."""
    return Vector((places[j][0], RULER_Y + places[j][2], 0))


def pose(t):
    row, seg, sm, outb, lerp, inc = kit.s, kit.seg, kit.sm, kit.outb, kit.lerp, kit.inc
    kit.stage(t, air=4, past=False, dust=True)
    kit.look(*kit.keyed(t, KEYS if t < ARRIVE else RULER_KEYS))
    road.plates = []                                                            # the plate "plain HTTP" of S18 belongs to the road of the map
    road_on = t < ARRIVE
    # ---- the road, the lantern and the card
    lit_t = 0.0
    kit.vis(road.e, road_on)
    lv = outb(seg(t, 1.0, 1.7)); lantern.glass.default_value = .1 + 7 * lv; lantern.put(show=road_on)
    go, back = seg(t, 2.8, 4.0), seg(t, 4.6, 5.8)
    x = sm(go) * (1 - sm(back)); lit_tiles = TILES * sm(go) * (1.0 if back < .01 else 1.0)
    lit.outputs[0].default_value = lit_tiles + 1.0 * (t > 4.0)
    pc = Vector((lerp(XL - .3, XR - .1, x), 0, .32 + .2 * math.sin(math.pi * go) * (1 if back < .01 else 0) + .2 * math.sin(math.pi * back)))
    kit.face(hero, pc, (0, math.tau * 2 * (go + back), .1 * math.sin(t * 2)), .62 if road_on and t > 1.4 and t < 8.4 else 0.0)
    sl_dial.default_value = 1.0 + 4.5 * sm(seg(t, 4.0, 4.3)) + .8 * math.sin(t * 6) * sm(seg(t, 8.0, 8.6)) * (t < 15)
    kit.vis(sliver.e, road_on)
    # ---- the doll of M13
    a13 = dolls[13]
    slide = [seg(t, ARRIVE + .08 * i, ARRIVE + .08 * i + .9) for i in range(14)]
    for j in range(14):
        a = dolls[j]; i = order.index(j); u = sm(slide[i]); s_r = DOLL_H / 2.4 / (.88 ** j)
        if j == 13:
            hop = .06 * max(0, math.sin((t - 4.0) * 9)) * math.exp(-(t - 4.0) * 5) * (t > 4.0)
            if t < ARRIVE: p, s, show = Vector((XR + .26, 0, hop)), 1.0, True
        if j != 13 or t >= ARRIVE:                                              # after the cut each doll drops into its place in the row
            p = lane(j) + Vector((0, 0, 1.1 * (1 - inc(slide[i])))); s = s_r * outb(seg(slide[i], 0, .4)); show = slide[i] > 0
        spin = 0.0
        if j == 1:
            lay = sm(seg(t, ARRIVE + 1.4, ARRIVE + 2.4)); a.put(p, show=show); d = kit.doll(j)
            d.set((0, 0, .02 + (DOLL_H * .42 * lay)), 0.0, s, 1.0, (0, 0, 0), (0, 0, 0), show); d.e.rotation_euler = (0, math.radians(90) * lay, 0)
            d.e.location = (0, 0, .02 + .36 * lay * (1.0))
        else:
            a.put(p, show=show); kit.doll(j).set((0, 0, 0), 0.0, max(s, 2e-3), 1.0, (0, 0, 0), (0, 0, 0), show)
    # ---- the ruler
    up = seg(t, ARRIVE - .6, ARRIVE + .2); ruler.put(ruler.loc + Vector((0, 0, -.3 * (1 - outb(up)))), s=(max(outb(up), 2e-3), max(outb(up), 2e-3), max(outb(up), 2e-3)), show=up > .01)
    r_on = t > ARRIVE + 2.4                                                     # after the dolls have passed
    for e, xt in tick_labels: kit.face(e, (xt, RULER_Y + BAR_Y - .68, .30), s=1.0 if r_on else 0.0)
    kit.face(note, (.4, RULER_Y + BAR_Y - 1.18, .26), s=1.0 if t > ARRIVE + 2.6 else 0.0)
    glow = sm(seg(t, 23.0, 23.7)) * (.8 + .2 * math.sin(t * 5))
    lead_dial[0].default_value = .8; lead_dial[1].default_value = .8 + 6 * glow
    ring_dial.default_value = 9 * glow
    for r in rings: kit.vis(r, glow > .01)
    if road_on is False: pass

