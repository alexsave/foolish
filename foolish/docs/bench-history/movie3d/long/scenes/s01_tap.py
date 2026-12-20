"""S01, One tap: a tap flicks the ace off phone A, time slows, and the fourteen servers come into view behind the card.

S02 starts on the last frame of this scene, so it loads this file: border() is the state of rest key R1, and row_of_dolls() and cover()
make the things that stand on both sides of it."""
import math

ID = "S01"
PHONE = (-3.9, -2.6, 0)
# The slow camera stands near SEAT. The dolls M1 to M13 stand on an arc around it (bearing, distance), so that they do not cover each other there.
SEAT, ARC = (-3.3, -4.3), [None] + [(44.5 + 38 * (1 - .88 ** j) / (1 - .88 ** 13) - 2.6, 8.9 - .235 * j) for j in range(1, 14)]
HOLD = (-1.72, -3.02, 1.40)                             # here the flick ends and the slow flight starts
R1_CARD = (.62, -2.45, 1.50)                            # the card at rest key R1
R1_TURN = (-26, 6, .10)                                 # its azimuth, elevation and roll there
R1_LIGHT = dict(key=.80, rim=1.0, cool=.9, fill=.7)
HAND = ["9S", "JC", "AH", "7D", "QS", "TH"]             # the hand of player A; the ace stands in the middle
TAP = 2.74
BLUR = .45                                              # the depth of field at R1: the focus is on the card


# ---------------------------------------------------------------- shared with S02
def way(t, K):
    """A smooth path through keys (t, value, ...)."""
    from kit import cam
    return cam.path([k[0] for k in K], [list(k[1:]) for k in K], t)


def turn(kit, az, el=0.0, roll=0.0):
    """The turn of a card that shows its face to azimuth az, elevation el."""
    from kit import cam
    return cam.ball(az, el, 1).to_track_quat("Z", "Y") @ kit.Euler((0, 0, roll)).to_quaternion()


def lay(card, p, q, s=1.0):
    """Puts a card at p with the turn q."""
    card.put(p, s=s); card.e.rotation_quaternion = q


def cover(kit):
    """A plain gold medal over the name of M0: in S01 and S02 the doll stands for every server."""
    h = kit.empty("cover", kit.doll(0).bot); h.location = (0, -.868, .60); h.rotation_euler = (math.pi / 2 + .04, 0, 0)
    kit.lathe("cover", [(1e-4, .050), (.12, .046), (.23, .034), (.31, .014), (.335, .010), (.35, .022), (.385, .026), (.41, .012), (.415, -.05)], h, [kit.mats.mat("medal", (.93, .55, .15), .75, .38, .3)], n=72)
    return h


def row_of_dolls(kit, gone=0.0):
    """M1 to M13 on their arc. gone moves them back into the dark."""
    for j in range(1, 14):
        b, r = ARC[j]; a = math.radians(b); r += 2.5 * gone
        p = (SEAT[0] + r * math.sin(a), SEAT[1] + r * math.cos(a), 0)
        kit.doll(j).set(p, math.atan2(SEAT[0] + .9 - p[0], -(SEAT[1] - p[1])), show=gone < 1)


def border(kit):
    """The things at rest key R1; call it after kit.stage(light=R1_LIGHT)."""
    row_of_dolls(kit)
    lay(kit.hero(), R1_CARD, turn(kit, *R1_TURN))
    kit.phone("A").put().show(own=[c for c in HAND if c != "AH"], other=6, glow=0)


# ---------------------------------------------------------------- this scene
def build(k):
    global kit, fan, ring, sparks, spot0, spot13, lamp
    import bpy
    from kit import mats
    from kit.mesh import link
    kit = k
    for j in range(14): kit.doll(j)
    cover(kit); kit.phone("A")
    fan = [kit.hero() if c == "AH" else kit.card(c) for c in HAND]

    m = mats.mat("tap", (0, 0, 0), emit=(1, .60, .20), es=5)
    ring = [kit.hidden(kit.ring("tap", .10, .006, kit.hero().e, m, (0, 0, .012))) for _ in range(2)]

    r = kit.rng("tap sparks"); ball = kit.hidden(kit.ball("spark", .0075, None, mats.GLOW)); sparks = []
    for i in range(70):
        o = kit.hidden(kit.mesh.obj("spark", ball.data, kit.RIG)); u = r.random()
        sparks.append((o, u, kit.Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1) + .3)), r.uniform(.35, 1.0)))

    def spot(name, size, color):
        l = bpy.data.lights.new(name, "SPOT"); l.energy = 0; l.color = color; l.spot_size = size; l.spot_blend = .7; l.shadow_soft_size = .3; l.use_shadow = False
        return link(bpy.data.objects.new(name, l), kit.RIG)
    spot0, spot13, lamp = spot("lit M0", .62, (1, .80, .55)), spot("lit M13", .30, (1, .86, .70)), spot("on the card", .75, (1, .90, .78))


def aim(o, p, at):
    o.location = p; o.rotation_euler = (kit.Vector(at) - kit.Vector(p)).to_track_quat("-Z", "Y").to_euler()


def from_phone(x, out, z):
    """A point in front of the screen of phone A: x to the right, out toward the viewer, z up the screen."""
    return kit.Vector(PHONE) + kit.Euler((math.radians(-10), 0, math.radians(24))).to_matrix() @ kit.Vector((x, -out, z))


def fan_place(i, t):
    """Card i of the fan: it leaves the screen, grows, and opens around a point under the hand."""
    u = kit.outb(kit.seg(t, .95 + .07 * i, 1.75 + .07 * i)); q = i - 2.5; a = math.radians(9.5 * q) * u
    up = .075 * kit.sm(kit.seg(t, 2.0, 2.6)) * (i == 2)
    p = from_phone((1.05 + up) * math.sin(a) + (1 - u) * q * .085, .07 + u * (.26 + .016 * i + .07 * (i == 2)) + .5 * up, (.31 + .60 * u) + (1.05 + up) * (math.cos(a) - 1) + up)
    return p, turn(kit, 24, 10, -a), .37 + .29 * u


def card_at(t):
    """The ace after the flick: fast to HOLD, then 19 seconds of slow flight."""
    p0, _, s0 = fan_place(2, 3.1)
    if t < 4.75:
        x = kit.seg(t, 3.12, 4.75); x = 1 - (1 - x) ** 2.2; p = p0.lerp(kit.Vector(HOLD), x) + kit.Vector((0, -.22, .16)) * 4 * x * (1 - x)
    else: p = kit.Vector(way(t, [(4.75, *HOLD), (9, -1.50, -2.98, 1.45), (14.5, -1.16, -2.92, 1.47), (19.5, -.35, -2.72, 1.52), (24, *R1_CARD)]))
    W = math.tau
    az, el, roll = way(t, [(3.1, 16, 6, 0), (4.9, -2, 14, -W - .14), (9, -33, -6, -W + .10), (14.5, -70, 9, -W - .06), (19.5, -44, 3, -W + .06), (24, R1_TURN[0], R1_TURN[1], R1_TURN[2] - W)])
    return p, turn(kit, az, el, roll), kit.lerp(s0, 1, kit.sm(kit.seg(t, 3.12, 4.6)))


def pose(t):
    from kit import cam
    seg, sm, lerp, V = kit.seg, kit.sm, kit.lerp, kit.Vector
    on = sm(seg(t, .30, .75))                                                   # the screen wakes
    wake = sm(seg(t, 3.4, 6.6)); front = sm(seg(t, 19.2, 23.6))                  # the row takes its rim light; then the key light comes
    dark = dict(key=.05 + .03 * wake, rim=.12 + 1.25 * wake, cool=.10 + 1.2 * wake, fill=.03 + .04 * wake)
    kit.stage(t, k=0, past=[], gain=lerp(.04 + .86 * wake, 1, front), light=dict({k: lerp(dark[k], R1_LIGHT[k], front) for k in dark}, sheen=lerp(.05 + .75 * wake, 1, front)))
    row_of_dolls(kit)
    u = seg(t, 18.05, 18.65); d13 = kit.doll(13); hop = .34 * kit.bump(u)            # the last server jumps when its number stands
    d13.e.location.z = hop; d13.e.scale = kit.Vector(d13.e.scale) * (1 + .12 * math.sin(math.pi * seg(t, 16.4, 17.2)))

    ph = kit.phone("A"); ph.put(); tap = math.exp(-max(0, t - TAP) * 4) * (t > TAP)
    rest = [c for c in HAND if c != "AH"]
    own = [c for i, c in enumerate(HAND) if .5 < t < .95 + .07 * i] if t < 4 else [c for i, c in enumerate(rest) if t >= 5.3 + .08 * i]
    ph.show(own=own, other=6 if t > .5 else 0)
    ph.glow.default_value = .8 * on + 1.5 * on * (1 - seg(t, .5, 2)) + 4 * tap
    kit.vis(ph.name, t > .42)

    n = 0
    for i, c in enumerate(fan):
        ace = i == 2; back = 0 if ace else sm(seg(t, 4.5 + .08 * n, 5.3 + .08 * n)); n += not ace   # the other five go back into the phone
        if t < .95 + .07 * i or back >= 1 or (ace and t >= 3.12): continue
        p, q, z = fan_place(i, t)
        if ace: push = math.sin(math.pi * seg(t, TAP - .10, 3.12)); p = p + (from_phone(0, -.04, 0) - V(PHONE)) * push; z *= 1 - .07 * push
        p = p.lerp(from_phone((i - 2.5) * .085, .07, .31), back); z = lerp(z, .37, back)
        lay(c, p, q, z)
    if t >= 3.12: lay(kit.hero(), *card_at(t))

    for j, o in enumerate(ring):                                                # the tap: two rings that run over the card
        x = seg(t, TAP + .08 * j, TAP + .40 + .08 * j)
        if 0 < x < 1: s = .4 + 1.5 * kit.outc(x); o.scale = (s, s, 1 - .9 * x); kit.vis(o, True)

    # Sparks leave the card during the flick and hang in the air when time slows.
    for o, u, d, g in sparks:
        t0 = 3.2 + .95 * u; age = t - t0
        if not 0 < age < 13: continue
        o.location = card_at(t0)[0] + d * (.10 + .16 * kit.outc(seg(age, 0, 1.2)) + .012 * age) + V((0, 0, -.010 * age))
        kit.grow(o, g * seg(age, 0, .1) * (1 - sm(seg(age, 5 + 6 * g, 7 + 6 * g))))

    c = kit.keyed(t, keys(t)); kit.look(*c, "ace" if t >= 3.12 else None, lerp(.6, BLUR, seg(t, 4, 6))); p = card_at(max(t, 3.12))[0]; eye = c[3] + cam.ball(*c[:3])
    aim(lamp, eye + V((-.5, -.1, 1.1)), p); lamp.data.energy = (7 + 11 * sm(seg(t, 3, 6))) * on * (1 - front)
    # The first server takes light with its number, and the last server with its own.
    m13 = kit.doll(13).e.location.copy()
    aim(spot0, (-2.2, -4.6, 3.6), (0, 0, 1.3)); spot0.data.energy = 620 * sm(seg(t, 14.5, 15.2)) * (1 - front)
    aim(spot13, m13 + V((-1.2, -1.0, 1.5)), m13 + V((0, 0, .22))); spot13.data.energy = 200 * sm(seg(t, 16.4, 17.0)) * (1 - front)


def keys(t):
    """The camera. Until 19 s it goes with the card; the target is moved so that the text has its place."""
    V = kit.Vector
    p = from_phone(0, .36, .93).lerp(V(HOLD), kit.smer(kit.seg(t, 2.8, 4.75))) if t < 4.75 else card_at(t)[0]
    return [(0, 18, 3, 1.75, p + V((0, 0, .03)), 62), (2.7, 14, 4, 2.05, p + V((0, 0, .02)), 60), (5.0, -8, 5, 2.35, p + V((0, 0, .10)), 46),
            (7.2, -34, 6, 2.75, p + V((.01, 0, .20)), 39), (9.2, -52, 7, 2.85, p + V((.02, 0, .18)), 35), (14.2, -56, 7, 2.45, p + V((.03, .02, .16)), 33), (19.0, -50, 8, 3.2, p + V((.06, .22, .10)), 31), (24.0, *tuple(kit.s.keys[-1])[1:])]
