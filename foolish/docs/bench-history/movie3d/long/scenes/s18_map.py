"""S18, the server of today: the way from the phone to the one door, then the room behind it. The set is kit/room.py.
The camera shows the whole model, follows the socket to the door, then the five threads, then what the loop owns, and ends at the door (R18)."""
import math

ID = "S18"
MAP = (0, 60, 15.6, (-.9, -.35, 0), 30)


def build(k):
    global kit, R, sockets, wire, sleeve, spark, KEYS, born, lit, named
    kit = k; R = kit.room("all"); R.plates(kit); V = kit.Vector
    at = {p.obj: p.t for p in kit.s.plates}; born = {n: at[n] for n in ("worker1", "job_worker", "flusher", "checkpointer")}; lit = at; named = {n: getattr(R, n) for n in at if hasattr(getattr(R, n, None), "tag_size")}
    way = kit.s.rows["way"][0]
    # One WebSocket. As far as the gate it lies in a sleeve: TLS. From the gate on it is bare.
    a, gate, end = R.phones.port, V((-5.45, 0, .62)), R.spot(-90, R.WALL + .16, (R.SOCKETS["A"], 0, R.SOCKZ - R.Z))
    wire = kit.paths.Trip(a, end, [gate, V((-4.4, -.05, .60))], lift=.10, width=.013, t0=way + .3, t1=at["door"] + .6)
    sleeve = kit.paths.Trip(a, gate, lift=.12, width=.034, t0=way + .3, t1=at["cloudfront"] + .5); sleeve.e.data.materials[0] = kit.glass("sleeve", color=(1, .18, .10), alpha=.35)
    spark = kit.hidden(kit.ball("spark", .045, kit.RIG, kit.mats.GLOW))
    R.tape.tag.location = (.60, -1.50, R.Z + .03); R.drum.tag.location = (.10, -.42, .30); R.post0.tag.location = (0, -.27, .13); R.road.tilt = .15          # each plate stands beside its own thing
    sockets = kit.actor("sockets_name", R.spot(-90, R.WALL - .05, (0, 0, 1.42))); kit.mesh.plate(sockets.e, "sockets", .16, (0, 0, 0), .35, "sockets")
    KEYS = [(0, *MAP), (3.5, 0, 58, 15.2, (-.9, -.35, 0), 30), (5.2, -4, 36, 6.3, (-6.15, -.30, .42), 32), (6.4, -3, 36, 6.2, (-5.55, -.40, .40), 32), (9.7, 4, 37, 5.9, (-4.05, -.45, .40), 32),
            (11.4, -9, 46, 6.9, (-.10, -.45, .35), 32), (17.5, 3, 44, 5.9, (.02, -.80, .35), 32), (19.6, 22, 38, 7.5, (-1.0, .75, .55), 33), (25.4, 16, 36, 7.1, (-1.0, .80, .60), 33), (33.0, *R.R18), (34.0, *R.R18)]


def angle(t):
    """The carriage runs one quiet turn while the threads appear, stops at the door while the sockets light, then at the shelf, and comes home to the door."""
    sm, seg = kit.smer, kit.seg
    return -90 - 360 * sm(seg(t, 10.9, 18.4)) - 120 * sm(seg(t, 19.9, 21.6)) - 240 * sm(seg(t, 23.1, 26.8))


def hop(t, t0, h=.16):
    """A jump at t0 with a crouch before it: (height, squash)."""
    c = kit.bump(kit.seg(t, t0 - .25, t0 + .05)); u = kit.seg(t, t0, t0 + .42); land = -.14 * kit.ring_down(t - t0 - .42, 16, 7)
    return h * 4 * u * (1 - u), 1 - .14 * c + .08 * math.sin(math.pi * u) + land


def pose(t):
    sm, seg = kit.sm, kit.seg; row = kit.s
    kit.stage(t, show=False, past=False); cam = kit.keyed(t, KEYS); kit.look(*cam); R.show(t, az=cam[0])

    # The way: a light runs along the socket, and the road lights under it.
    wire.draw(t); sleeve.draw(t); p = wire.at(t); run = seg(t, wire.t0, wire.t1)
    if 0 < run < 1: spark.location = p; kit.grow(spark, 1 + .25 * math.sin(t * 20))
    R.road.light(0 if run <= 0 else 1 if run >= 1 else (p.x + 5.3) / 1.6)
    # A plate of an earlier scene does not come before its time. In the wide view the plates are large; a thread's plate is large while the thread is new.
    far = 1 - kit.smer(seg(t, 3.5, 5.0)); back = 1 - sm(seg(t, 18.0, 18.8))
    end = 1 - sm(seg(t, 27.2, 28.2)); R.names({}, end)                          # S19 starts without names
    for n, a in named.items(): a.tag_size(end * (t >= lit[n]) * (1 + 1.5 * far) * (1.6 if n in ("shelf", "loop") else 1.15 if n in born else 1) * (1 + .35 * kit.span(t, lit[n], lit[n] + 1.5, .25, .4)) * (back if n in ("post0", "tape", "drum", *born) else 1))
    for i, q in enumerate(R.phones.signs.values()): q.put(q.loc + kit.Vector((.5 * i * far, -(.25 + .75 * i) * far, 0)), s=1 + 1.3 * far)

    # The threads: each one jumps when its name comes, and a blue ring stays at its feet.
    for n, t0 in born.items():
        a = R.crew[n]; h, q = hop(t, t0); s = 1.6; w = 1 / math.sqrt(q); a.put(a.loc + kit.Vector((0, 0, h)), s=(s * w, s * w, s * q)); kit.grow(a.halo, kit.outb(seg(t, t0, t0 + .4)) * (1 - sm(seg(t, 18.0, 18.8))))
    b = t - born["checkpointer"] - .5; R.checkpointer.broom.rotation_euler = (0, .12 + (.5 * math.sin(b * 5) * sm(b) * (1 - sm(seg(t, 24, 26))) if b > 0 else 0), 0)
    R.tape.scroll.default_value = .45 * sm(seg(t, lit["tape"], lit["tape"] + 1.6)); dx = seg(t, lit["tape"], lit["tape"] + 1.6)
    R.punch.set(R.REC[0], .12 - .10 * abs(math.sin(dx * math.pi * 6)) if 0 < dx < 1 else .12)
    kit.grow(R.drum.glow, kit.span(t, lit["drum"], lit["drum"] + 2.2, .3, .6))

    # What the loop thread owns: the sockets in the door, then the tables on the shelf.
    R.carriage[0].at(angle(t))
    for i, k in enumerate(("A", "B", "C")):
        kit.vis(R.door.sockets[k], t > (wire.t1 if k == "A" else 18.9 + i * .35))
    x = kit.span(t, 18.8, 26.6, .4, .6)
    if x > 0: sockets.put(sockets.loc, (0, 0, math.radians(cam[0])), x)
    for i, l in enumerate(R.shelf.lights): kit.vis(l, t > lit["shelf"] + (2 - i) * .25)
    wave = lambda i: 1 + .30 * kit.bump(seg(t, 19.2 + (i % 8) * .12 + i // 8 * .08, 19.9 + (i % 8) * .12 + i // 8 * .08)); R.shelf.fill(wave)
    u = sm(seg(t, 21.4, 21.9)) * (1 - sm(seg(t, 22.6, 23.1))); k = R.shelf.tables[R.KEPT]; k.put(k.loc + kit.Vector((0, -.52 * u, .06 * u)), s=R.shelf.SIZE * (wave(R.KEPT) + .55 * u))
