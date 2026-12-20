"""S23, the card lands: on top of the M13 stack the doll opens, the kernel shows the ace, the ace falls down the side of the stack and lands on phone B.
All places are in rig units of M13. The stack is 44 units high, so the fall is a real one."""
import math

from mathutils import Euler, Matrix, Vector

ID = "S23"
PHONE_AZ, PHONE_R = 30, 5.6             # where phone B lies: the direction from the stack and the distance of its middle
SHOW = 2.34                              # the height of the ace over the foot of the doll, while the seed shows it


def build(k):
    """Makes the stage of the finale at rest, the lift with the seed, the ace and phone B."""
    global kit, fin, ace, seed, phone, lift, night, P, QF, QL, SPOT, TOP
    from kit import cam, mats
    kit = k; kit.own_plates("phone", "seed"); r = kit.story.scene("S22").rows
    fin = kit.finale(count=r["count"], orbit=r["orbit"], rise=r["rise"], swarm=0); TOP = fin.topz / kit.world.Q ** 13
    ace = kit.hero(); seed = kit.seed(); phone = kit.phone("B")
    lift = kit.hidden(kit.lathe("lift", [(1e-4, -.05), (.70, -.05), (.735, -.03), (.735, 0), (.70, .015), (1e-4, .015)], kit.RIG, [mats.INK], n=64)); kit.ring("lift rim", .715, .016, lift, mats.GOLD, (0, 0, .008), n=64)
    P = cam.ball
    az = math.radians(PHONE_AZ); rot = Euler((-math.pi / 2, 0, az)); base = P(PHONE_AZ, 0, PHONE_R + .69) + Vector((0, 0, .052))
    phone.loc, phone.rot = base, rot
    m = rot.to_matrix(); SPOT = base + m @ Vector((0, -.066, .66)); QL = (m @ Euler((math.pi / 2, 0, 0)).to_matrix()).to_quaternion()
    night = shade(base + m @ Vector((0, 0, .80)), P(PHONE_AZ, 0, -1))
    QF = look(*kit.story.REST["R22"][:2])


def shade(start, way):
    """Plain black lacquer that comes over the pattern of the floor, from the place start (rig units) and on along way: the calm ground for the last lines.
    Returns the dial of its strength, 0 to 1. It is full 0.5 units after the place; before it the pattern stays, faint."""
    from kit import mats, state
    w = kit.world; o = kit.hidden(kit.lathe("night", [(1e-3, 0), (60, 0)], kit.RIG, [m := mats.mat("night", (.0035, .002, .006), 0, .6)], (0, 0, .02), n=48, smooth=False)); o.visible_shadow = False; state.GHOSTLY.add(o.name)
    for q in o.data.polygons: q.flip()
    m.surface_render_method = "BLENDED"; nt = m.node_tree; nd, ln = nt.nodes, nt.links; turn = Matrix.Rotation(13 * w.DELTA, 3, "Z"); g = w.Q ** 13; a, d = turn @ (start * g), turn @ way
    geo, sub, dot, ramp, mul, val = [nd.new("ShaderNode" + n) for n in ("NewGeometry", "VectorMath", "VectorMath", "MapRange", "Math", "Value")]
    sub.operation, dot.operation, mul.operation, ramp.interpolation_type = "SUBTRACT", "DOT_PRODUCT", "MULTIPLY", "SMOOTHSTEP"; sub.inputs[1].default_value = a; dot.inputs[1].default_value = d
    ramp.inputs["From Min"].default_value = -.5 * g; ramp.inputs["From Max"].default_value = .5 * g; ramp.inputs["To Min"].default_value = .80; val.outputs[0].default_value = 0
    ln.new(geo.outputs["Position"], sub.inputs[0]); ln.new(sub.outputs[0], dot.inputs[0]); ln.new(dot.outputs["Value"], ramp.inputs["Value"]); ln.new(ramp.outputs[0], mul.inputs[0]); ln.new(val.outputs[0], mul.inputs[1])
    b = nd["Principled BSDF"]; b.inputs["Specular IOR Level"].default_value = .1; ln.new(mul.outputs[0], b.inputs["Alpha"]); return o, val.outputs[0]


def look(az, el):
    """The turn of a card that faces the camera at this key."""
    z = P(az, el, 1); x = Vector((0, 0, 1)).cross(z).normalized(); return Matrix((x, z.cross(x), z)).transposed().to_quaternion()


def fall(t, end):
    """0 at the top, 1 on the phone. end is the speed that is left when the ace touches the screen."""
    m = kit.s.marks; u = kit.seg(t, m["tips"] + .35, m["lands"]); return u * u * (3 - 2 * u) + end * (u ** 3 - u * u)


def flight(t):
    """The way of the ace: up a little, over the edge, down beside the stack, onto the screen."""
    m = kit.s.marks; a = m["tips"]; z = kit.lerp(TOP + SHOW, SPOT.z, fall(t, .12)) + .30 * kit.bump(kit.seg(t, a, a + .9))
    out = 2.6 * kit.smer(kit.seg(t, a, a + 1.35)); x = kit.smer(kit.seg(t, a + 1.7, m["lands"])); az = kit.lerp(30, PHONE_AZ, kit.smer(kit.seg(t, a, a + 1.8)))
    h = P(az, 0, out).lerp(Vector((SPOT.x, SPOT.y, 0)), x); beside = 2.7 * kit.smer(kit.seg(t, a + .5, a + 1.8)) * (1 - kit.smer(kit.seg(t, a + 2.3, m["lands"])))        # it falls past the edge of the stack, so that it stands against the dark
    return Vector((h.x, h.y, z)) + P(az + 90, 0, beside)


def pose(t):
    """Sets the whole frame from t alone."""
    s = kit.s; m = s.marks; a, b = m["tips"], m["lands"]; K = s.keys; seg, sm, smer, lerp = kit.seg, kit.sm, kit.smer, kit.lerp

    # The camera: at the doll, then down with the ace, then over the phone.
    (az0, el0, d0, _, f0), (az1, el1, d1, tg1, f1), (az2, el2, d2, tg2, f2) = [tuple(K[i])[1:] for i in (1, 2, 3)]
    go, down, push = smer(seg(t, a - .1, a + 1.5)), smer(seg(t, a + 1.4, K[2].t + .3)), smer(seg(t, K[2].t + .4, s.rows["lands"][1]))
    az = lerp(lerp(lerp(az0, 34, go), az1, down), az2, push); el = lerp(lerp(lerp(el0, 27, go), el1, down), el2, push)
    dist = math.exp(lerp(lerp(lerp(math.log(d0), math.log(5.6), go), math.log(d1), down), math.log(d2), push)); mm = lerp(lerp(f0, f1, down), f2, push)
    tg = Vector((0, 0, TOP + 1.2)).lerp(flight(t), go).lerp(Vector(tg1), down).lerp(Vector(tg2), push)
    if down < 1: tg.z = lerp(lerp(TOP + 1.2, flight(t).z, go), tg1[2], smer(seg(t, b - .9, K[2].t + .3)))
    q, g = Matrix.Rotation(13 * kit.world.DELTA, 3, "Z"), kit.world.Q ** 13
    pos = tg + P(az, el, dist); close = sm(seg(t, s.rows["end"][0], s.rows["end"][0] + 2.5))
    focus = dist if t < b - .6 else lerp(dist, (pos - SPOT).length, sm(seg(t, b - .6, b + .2)))

    # The doll opens: a small crouch, then the top half goes up and back.
    o = smer(seg(t, m["doll_opens"], m["doll_opens"] + 1.1)); dip = kit.bump(seg(t, .08, m["doll_opens"] + .12))
    fin.rest(q @ (pos * g), q @ (tg * g), mm, focus * g, blur=lerp(lerp(1, 1.4, down), 2.0, close), dust=t < 6.0, light=dict(key=1 - .65 * go * (1 - down), fill=1 - .5 * go * (1 - down)), sq=1 - .05 * dip + .03 * kit.bump(seg(t, .5, 1.1)),
             top=Vector((0, 1.15 * o, (2.75 + .03 * math.sin(t * 1.7)) * o)), top_rot=Euler((-.45 * o, .04 * math.sin(t * 1.1) * o, 0)))

    # The seed comes up on a small lift and shows the ace.
    up = kit.outb(seg(t, .75, 1.75)); z = TOP + lerp(.30, .955, up); on = o > .02
    lift.location = (0, 0, z); kit.vis(lift, on); seed.put((0, 0, z + .015), (0, 0, math.radians(az0)), s=1.45, show=on)

    # The ace: it rises out of the doll, waits, leans back, tips over the edge and turns as it falls.
    rise = kit.outb(seg(t, 1.0, 2.0)); ace.studs(4)
    if t < a: p = Vector((0, 0, TOP + lerp(.75, SHOW, rise) + .02 * math.sin((t - a) * 2.2) * sm(seg(t, 2, 2.5)))); size = lerp(.25, 1.3, rise); turn = QF @ Euler((0, math.tau * (1 - smer(seg(t, 1.0, 2.1))), 0)).to_quaternion()
    else:
        p = flight(t); size = lerp(1.3, .42, sm(seg(t, a + 2.2, b))); lean = -.30 * kit.bump(seg(t, a, a + .6)); spin = math.tau * 2 * sm(seg(t, a + .3, b - .05))
        turn = QF.slerp(QL, sm(seg(t, a + .8, b - .05))) @ Euler((lean - spin, 0, .5 * math.sin(math.tau * seg(t, a + .5, b)) * (1 - seg(t, a + .5, b)))).to_quaternion()
        if t > b: p = SPOT + Vector((0, 0, .05 * math.exp(-(t - b) * 9) * abs(math.sin((t - b) * 15))))
    ace.e.location = p; ace.e.rotation_quaternion = turn; ace.e.scale = (size,) * 3; kit.vis(ace.e, rise > .02)

    # The gold pattern behind the last lines goes dark while the ace comes down.
    dark = sm(seg(t, a + 2.0, s.zone("CENTRE")[0].t0 - .2)); night[1].default_value = dark; kit.vis(night[0], dark > 0)

    # Phone B lies at the foot of the stack, dark until the ace is there.
    lit = seg(t, m["screen_on"] - .08, m["screen_on"] + .05); phone.put()
    phone.show(other=5, table=[], glow=lerp(-.10, math.exp(-max(0, t - m["screen_on"]) * 2.2) * .40 + .03, lit))
