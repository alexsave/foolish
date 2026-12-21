"""S06, M2: ten trips fewer.
The 21 beads of M1 hang on the rail. The 10 amber ones drop off and roll away: a human move no longer starts the bot loop.
Then one move: 9 trips that the answer waits for, the answer, and 3 broadcasts that it does not wait for."""
import math

from mathutils import Matrix

ID = "S06"
CHEST = (0, -1.05, 1.35)
RED_OLD, AMBER_OLD = 11, 10                   # the necklace of M1
GONE = (4.9, 5.5)                             # the red beads and the wires leave, then game_logs comes up on the empty place
LOOK_Z = 1.9                                  # height of a bead on the rail, in rig units, when it starts to fall

WAIVE = [("G4", "phoneB", 15.0, 19.0, "the build card touches the corner of phone B in the stage-left frame; the layout is the kit's")]


def build(k):
    global kit, V, hero, card_trips, push_trips, orbs, answer, beads, bead_obj, wires
    kit = k; V = kit.Vector; M = kit.mats; row = kit.s
    hero = kit.hero()
    hops = list(row.hops) + list(getattr(row, "demo", ()))
    card_trips = kit.trips([h for h in hops if h.colour in ("red", "plain")])
    answer = next(x for x in card_trips if x.hop.colour == "plain")
    push_trips = [kit.trip(h.frm, h.to, h.via or (), back=True, color="amber", lift=l, t0=h.t0, t1=h.t1, hop=h) for h, l in zip([h for h in hops if h.colour == "amber"], (.85, 1.3, 1.0))]
    orbs = [kit.hidden(kit.ball("push", .075, kit.RIG, M.GLOW)) for _ in push_trips]
    for n in ("game_logs", "postgres", "padlock", "gotrue", "realtime"): kit.town(n)
    # the beads of M1: 11 red and 10 amber, as on the rail
    beads = kit.actor("beads", (0, 0, 0))
    bead_obj = [kit.ball("bead", .1, beads.e, M.BEADR if i < RED_OLD else M.BEADA) for i in range(RED_OLD + AMBER_OLD)]
    for o in bead_obj: kit.hidden(o)
    wires = [kit.hidden(kit.lathe("wire", [(1, 0), (1, 1)], beads.e, [M.RAIL], n=12)) for _ in range(2)]        # one unit long, along Z
    for o in wires: o.rotation_mode = "QUATERNION"; o.visible_shadow = False


# ---------------------------------------------------------------- the beads of M1
def screen_to_rig(t, x, y, z=None):
    """The rig point under the screen place (x, y) of the lettering frame at time t, at height z of the rig. It also gives the world size of one lettering unit."""
    from kit import cam
    st = kit._st; rig = st["rig"]; Q, DELTA = kit.world.Q, kit.world.DELTA; rs = Q ** rig
    az, el, dist, target, mm = kit.keyed(t)
    rot = Matrix.Rotation(rig * DELTA, 3, "Z")
    tg = kit.place(target); pos = rot @ ((tg + cam.ball(az, el, dist)) * rs)
    cam.place(pos, rot @ (tg * rs), mm)
    inv = kit.RIG.matrix_basis.inverted()
    p1, p2 = inv @ cam.unscreen(x, y, 1.0), inv @ cam.unscreen(x, y, 2.0)
    d = 1.0 + ((LOOK_Z if z is None else z) - p1.z) / (p2.z - p1.z)
    unit = d * cam.CAMD.sensor_width / cam.CAMD.lens / 16 / rs        # rig units in one lettering unit, at that depth
    right = inv.to_3x3() @ (cam.CAM.rotation_quaternion @ V((1, 0, 0)))
    return inv @ cam.unscreen(x, y, d), unit, V((right.x, right.y, 0)).normalized()


def old_beads(t):
    z = kit.zones; seats = z.rail(RED_OLD + AMBER_OLD); fall0 = kit.s.marks["beads_fall"]; G = 6.0
    beads.put(); long = kit.sm(kit.seg(t, 1.9, 2.6)) * (1 - kit.sm(kit.seg(t, *GONE)))
    for o, (x0, x1, y) in zip(wires, z.wires(RED_OLD + AMBER_OLD)):              # the wires grow from the right edge and go back to it
        kit.vis(o, long > .01)
        if long > .01:
            p, unit, _ = screen_to_rig(t, x1, y); q = screen_to_rig(t, kit.lerp(x1, x0, long), y)[0] - p
            o.location = p; o.rotation_quaternion = q.to_track_quat("Z", "Y"); o.scale = (.018 * unit, .018 * unit, q.length)
    for i, o in enumerate(bead_obj):
        x, y, r = seats[i]; amber = i >= RED_OLD; j = i - RED_OLD
        grow = kit.outb(kit.seg(t, 2.7 + .03 * i, 3.2 + .03 * i))
        T0 = fall0 + .08 * j if amber else 1e9
        if amber and t >= T0:
            p0, unit, right = screen_to_rig(T0, x, y); rr = r * unit; tau = t - T0
            h = p0.z - rr; T1 = math.sqrt(2 * h / G); e1 = .38
            if tau < T1: z = p0.z - .5 * G * tau * tau
            else:
                u = tau - T1; v1 = e1 * G * T1; D1 = 2 * v1 / G
                if u < D1: z = rr + v1 * u - .5 * G * u * u
                else:
                    u -= D1; v2 = e1 * v1; D2 = 2 * v2 / G; z = rr + (v2 * u - .5 * G * u * u if u < D2 else 0)
            roll = max(0.0, tau - T1); v0 = 2.1 + .12 * (j % 4); A = .7; roll = min(roll, v0 / A); dist = v0 * roll - .5 * A * roll * roll
            side = V((-right.y, right.x, 0)) * (.35 * math.sin(j * 1.7))
            big = 1.0 + .25 * kit.sm(tau / .5)
            gone = 1 - kit.sm(kit.seg(t, 5.3, 5.8))
            o.location = V((p0.x, p0.y, z)) + (right * dist + side * dist * .3); s = rr / .1 * big * gone
        else:
            p, unit, right = screen_to_rig(t, x, y); gone = 1 - kit.sm(kit.seg(t, *GONE)) if not amber else 1.0
            o.location = p; s = r * unit / .1 * grow * gone
        o.scale = (max(s, 1e-3),) * 3; kit.vis(o, s > 2e-3 and t >= 2.7)


# ---------------------------------------------------------------- the pose
def pose(t):
    sg, row = kit.seg, kit.s
    kit.stage(t)
    kit.dress(2, skip=("game_logs",))                                    # the town of M1; game_logs comes up below
    logs = kit.town("game_logs"); logs.rise(t, 5.7)
    if t > row.marks["necklace"] - .2: kit.dress(2)
    old_beads(t)
    hero_move(t)
    phones(t)


def hero_move(t):
    sg, sm, row, M = kit.seg, kit.sm, kit.s, kit.mats; H = {h.n: h for h in row.hops if h.colour == "red"}
    mid = lambda n: (H[n].t0 + H[n].t1) / 2
    # the card
    if row.hero[0] <= t < row.hero[1] + .6:
        s = .5 * kit.outb(sg(t, row.hero[0], row.hero[0] + .3)) * (1 - kit.inc(sg(t, row.hero[1] - .3, row.hero[1] + .1)))
        kit.fly(hero, card_trips, t, s=s, fade=14.9, home=CHEST)
        kit.studs(t)
    for tr in push_trips: tr.draw(t, 14.9)
    for o, tr in zip(orbs, push_trips):
        kit.vis(o, tr.on(t))
        if tr.on(t): o.location = tr.at(t)
    # the buildings that the trips visit
    g = kit.town("gotrue"); g.gate(kit.bump(sg(t, H[1].t0 + .12, H[1].t1 - .12)))
    pad = kit.town("padlock"); pad.open(max(0.0, min(1.0, 1 - sm(sg(t, mid(2) - .15, mid(2) + .1)) + sm(sg(t, mid(9) - .1, mid(9) + .15)))))
    pg = kit.town("postgres")
    pg.glow(min(1.0, sum(kit.bump(sg(t, H[n].t0 + .08, H[n].t1 - .08)) for n in range(2, 8) if n in H) + kit.bump(sg(t, H[9].t0 + .08, H[9].t1 - .08))))
    for i, n in enumerate((5, 6, 7)): pg.drawer(i, kit.bump(sg(t, H[n].t0 + .04, H[n].t1 - .04)))
    sheet = sg(t, mid(8) - .05, mid(8) + .5)
    kit.town("game_logs").sheet(sheet if t < 16.2 else 0.0)
    rt = kit.town("realtime"); a = 0.0
    for tr in push_trips:
        m = (tr.t0 + tr.t1) / 2
        if t > m: a += math.exp(-(t - m) * 2.6) * math.sin((t - m) * 24) * .5
    rt.ring(a); rt.pull(0.0)


def phones(t):
    row = kit.s; A, B = kit.phone("A").put(), kit.phone("B").put(); new = ["AH"]
    ta = answer.t1 - .05; tb = (push_trips[0].t0 + push_trips[0].t1) / 2
    glow = lambda x: math.exp(-(t - x) * 3.5) if t >= x else 0.0
    hold = [c for c in kit.props.HAND["A"] if c != "AH"]
    reset = 16.6
    if t < row.hero[0]: A.show(); B.show()
    elif t < reset:
        A.show(own=hold, table=new if t >= ta else [], glow=glow(ta))
        B.show(table=new if t >= tb else [], glow=glow(tb))
    else: A.show(); B.show()
