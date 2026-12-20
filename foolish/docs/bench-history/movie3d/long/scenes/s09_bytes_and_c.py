"""S09, M5: binary messages and C rules. The move leaves phone A as a strip of JSON text, a knife cuts it, and 11 brass blocks stand there.
Then the C kernel comes into the doll and the paper rule book goes. The end shows why this build was not faster: the bells ring more often.
S10 uses the parts at the top of this file again: the desk, the lid, the bot loop token, the seat boards, the push chip, the hero move."""
import math

import bpy
import numpy as np

from kit import cam, town

ID = "S09"
WAIVE = [("G4", "DATE \"9 July 2026\" crosses phoneA", 5.3, 6.5, "the camera goes to the blocks, and the phone leaves the frame behind the date for a second"),
         ("G4", "CARD M5 crosses phoneB", 38.9, 39.4, "the stage still moves aside while the card swings in")]
TAU = math.tau
DESK = .99                                          # the top of the felt on which the kernel stands
SEED = 1.3                                          # the size of the kernel in an open doll of the town
CHEST = (0, -1.05, 1.22)                            # where the card waits at the doll
BLOCKS_AT = (-1.85, -2.62, .60)
HELD = ["9S", "JC", "7D", "QS", "TH"]               # the hand of player A without the ace


# ---------------------------------------------------------------- parts for S09 and S10
def brass(kit, es=.10, name="byte brass"):
    """Brass that stays bright in the dark town. The same name gives the same material."""
    if name not in MADE: MADE[name] = kit.mats.mat(name, (.95, .64, .24), 1, .34, emit=(1, .46, .10), es=es)
    return MADE[name]


MADE = {}


def kernel_tag(kit, at):
    """The plate of the kernel stands beside it on the desk, so that the C stays in sight and the plate does not turn with the kernel."""
    a = kit.actor("kernel tag", at, lsize=.085, plate_at=(0, 0, 0), tilt=.4)
    for p in kit.s.plates:
        if p.obj == "seed": a.make_plate(p.t, p.text)
    return a


def desk(kit):
    """The felt disc in the open lower half of the doll."""
    a = kit.actor("desk", (0, 0, .965)); M = kit.mats
    kit.lathe("dd", [(1e-4, 0), (.74, 0), (.76, .012), (.74, .025), (1e-4, .025)], a.e, [M.FELT], n=64); kit.ring("dr", .755, .014, a.e, M.GOLD, (0, 0, .012)); kit.ring("dq", .34, .005, a.e, M.GOLD, (0, 0, .026))
    return a


def lid(kit, op, low, t):
    """The top half for kit.stage: op opens it, up and back. low 1 keeps it near the floor behind the doll, so that a wide shot has it clear of the title."""
    V = kit.Vector; a = V((0, .9, 1.6 + .03 * math.sin(t * 1.7))); b = V((-.35, 1.75, -.15 + .02 * math.sin(t * 1.7))); p = a.lerp(b, low)
    up = kit.sm(kit.seg(op, 0, .7)); back = kit.sm(kit.seg(op, .25, 1))
    return dict(top=V((p.x * back, p.y * back, p.z * up + .9 * low * kit.bump(op))), top_rot=kit.Euler((kit.lerp(-.5, -.22, low) * back, 0, kit.lerp(0, .12, low) * back)))


def own_tag(kit, name):
    """Takes the plate of a building into the hands of the scene: the same plate in the same place, and .put(s=x) scales it."""
    a = kit.town(name); n = kit.rest.canon(name); kit.own_plates(n); words = a.label
    for r in kit.story.SCENES:
        if r.t0 <= kit.s.t0: words = next((p.text for p in reversed(r.plates) if kit.rest.canon(p.obj) == n), words)
    tag = kit.actor(name + " tag", (0, 0, 0), lsize=a.lsize, plate_at=a.plate_at, tilt=a.tilt, parent=a.e); tag.make_plate(-1e9, words); a.label = None; return tag


class Token:
    """The bot loop: a grey coin with a face. Awake, its eyes are lit; asleep, they are shut."""
    def __init__(self, kit, key="bot_token"):
        self.kit, M = kit, kit.mats; self.a = a = kit.actor(key); e = self.e = a.e; e.rotation_mode = "QUATERNION"; g = kit.empty("tok", e); self.g = g
        kit.lathe("tk", [(1e-4, -.03), (.150, -.03), (.165, -.018), (.165, .018), (.150, .03), (1e-4, .03)], g, [M.GREY], n=44); kit.ring("tr", .150, .012, g, M.GOLD, (0, 0, .030), n=44)
        kit.lathe("tf", [(.118, .030), (.112, .038), (1e-4, .038)][::-1], g, [M.INK], n=40)
        self.open = [kit.hidden(kit.ball("eye", .020, g, M.GLOWG, (x, .028, .040))) for x in (-.048, .048)]
        self.shut = [kit.hidden(kit.box("lid", .050, .009, .008, g, M.CREAM, (x, .022, .036), .003)) for x in (-.048, .048)]
        kit.box("mo", .050, .009, .008, g, M.CREAM, (0, -.045, .036), .003)
        for x in (-.1, .1): kit.lathe("an", [(.008, 0), (.006, .06)], g, [M.GOLD], (x * .6, .155, 0), 10).rotation_euler = (-math.pi / 2, 0, x * 3); kit.ball("ab", .016, g, M.GOLD, (x * .95, .222, 0))

    def eyes(self, awake):
        for o in self.open: self.kit.vis(o, awake)
        for o in self.shut: self.kit.vis(o, not awake)

    def fly(self, p, s=1.0, spin=0.0): self.kit.face(self.a, p, (0, spin, 0), s); self.eyes(True)


def seat_board(kit, key, who, parent=None):
    """The ready board of one seat after the move, in a thick gold frame: its own cards face up, the cards of the other seat as backs."""
    own, other = (("9S", "JC", "7D", "QS"), 6) if who == "A" else (("6C", "TS", "8H", "KD"), 5)
    b = kit.board(key, table=("AH",), own=own, other=other); e = b.e; M = kit.mats
    for x, y, w, h in ((0, .345, .58, .045), (0, -.345, .58, .045), (-.268, 0, .045, .72), (.268, 0, .045, .72)): kit.box("fr", w, h, .045, e, town.WGOLD, (x, y, -.018), .012)
    n = kit.empty("who", e); n.location = (0, .40, .0); kit.lathe("wd", [(1e-4, .030), (.070, .030), (.080, .018), (.080, -.016), (1e-4, -.016)][::-1], n, [M.INK], n=32); kit.ring("wr", .076, .010, n, M.GOLD, (0, 0, .026), n=32); kit.text(who, .105, n, M.LABEL, (0, -.004, .032), (0, 0, 0), depth=.004)
    if parent is not None: e.parent = parent
    return b


def push_chip(kit, key, parent=None):
    """The push that goes to the bell tower: a small bell on a dark coin."""
    a = kit.actor(key, parent=parent) if parent is not None else kit.actor(key); a.e.rotation_mode = "QUATERNION"; M = kit.mats
    kit.lathe("pc", [(1e-4, -.02), (.155, -.02), (.17, -.008), (.17, .008), (.155, .02), (1e-4, .02)], a.e, [M.DKGREEN], n=48); kit.ring("pr", .160, .012, a.e, M.GOLD, (0, 0, .018), n=48)
    b = kit.empty("pb", a.e); b.location = (0, .11, .05); b.rotation_euler = (-math.pi / 2, 0, 0); town.make_bell(b, .095); return a


def strike(kit, t, at, i=None):
    """The swing of a bell that was struck at the times `at`."""
    return sum(.55 * kit.ring_down(t - x, 13, 2.4) for x in at if 0 <= t - x < 2.5)


def into_seed(kit, t, t0, t1, a, b, s, seed_at):
    """The card goes from a into the chest of the kernel and comes out at b. Returns (place, size, part of the way through)."""
    V = kit.Vector; m = V(seed_at) + V((0, -.23, .17)); mid = (t0 + t1) / 2; w = (t1 - t0) * .16
    if t < mid: x = kit.sm(kit.seg(t, t0, mid - w)); return V(a).lerp(m, x) + V((0, 0, .18 * kit.bump(x))), s * kit.lerp(1, .10, kit.inc(x)) * (t < mid - w), x
    x = kit.sm(kit.seg(t, mid + w, t1)); return m.lerp(V(b), x) + V((0, 0, .18 * kit.bump(x))), s * kit.lerp(.10, 1, kit.outc(x)) * (t > mid + w), 1 - x


def work(kit, t, t0, t1):
    """The kernel at work: (turn, (sx, sy, sz)). One full turn, and a soft squash at both ends."""
    x = kit.smer(kit.seg(t, t0, t1)); q = 1 - .10 * kit.bump(kit.seg(t, t0 - .12, t0 + .14)) - .13 * sum(math.exp(-(t - y) * 8) * math.cos((t - y) * 18) for y in (t1,) if t > y)
    return TAU * x, (1 / q ** .5, 1 / q ** .5, q)


class HeroMove:
    """The hero move of S09 and S10 in the wide shot. It reads every time from the row of story.py."""
    def __init__(self, kit, bot=True, check=True):
        self.kit, self.row = kit, kit.s; V = kit.Vector; T = kit.paths.Trip; r = kit.s; P = kit.port; self.hero = kit.hero()
        end = lambda n: P(n) + V((-.30, -.50, .0)) * (n == "postgres")       # in front of the name of the drum
        fly = lambda h, a, b, via, c, back=True: T(V(a), end(b), [P(v) for v in via], back=back, color=c, t0=h.t0, t1=h.t1, hop=h)
        self.red = [fly(h, CHEST, h.to, h.via, "red") for h in r.hops if h.colour == "red"]; am = [h for h in r.hops if h.colour == "amber"]
        self.post = fly(am[0], (.30, -1.0, 1.30), am[0].to, am[0].via, "amber"); self.bot = [fly(h, (.62, -.62, 1.30), h.to, h.via, "amber") for h in am[1:]]
        ans = next(h for h in list(r.demo) + list(r.hops) if h.name == "the answer"); self.answer = fly(ans, CHEST, "phoneA", (), "gold", False)
        t0 = r.hero[0]; self.arrive = T(P("phoneA"), V(CHEST), [P("kong")], t0=t0, t1=r.studs["CHECK"] - .12)
        self.ring = (self.post.t0 + self.post.t1) / 2; self.seen = r.studs["TELL"]; src = P("realtime")
        self.casts = [T(src, P("phoneB"), t0=self.ring + .08, t1=self.seen), T(src, P("phoneA"), t0=self.ring + .12, t1=self.seen + .1), T(src, V((7.0, -.6, 1.5)), t0=self.ring + .16, t1=self.seen + .1)]
        self.chip = push_chip(kit, "hero push"); self.cast = kit.board("to phone B"); self.token = Token(kit) if bot else None; self.stamp = kit.icon("check")
        self.pair = [seat_board(kit, "with the commit " + w, w) for w in "AB"]; self.boards = [kit.board("cast A", own=HELD[:4], other=6)]
        self.t0, self.commit = t0, (self.red[1].t0 + self.red[1].t1) / 2

    def pose(self, t, seed_at, fade, riders=None):
        """riders(t, trip) shows what goes to Postgres with the card; by default the boards of the two seats."""
        kit, r, V = self.kit, self.row, self.kit.Vector; sg, sm = kit.seg, kit.sm; st = r.studs; s = .8; sway = .10 * math.sin(t * 1.9); load, save = self.red
        kit.studs(t); home = V(CHEST)
        # CHECK: the stamp comes down inside the doll
        c = st["CHECK"]; i = self.stamp; i.put((-.46, -.16, DESK), s=.9 * kit.span(t, self.t0 - .3, st["PLAY"], .4, .4)); i.stamp.location = (0, 0, .05 + .30 * (1 - kit.inc(sg(t, c - .3, c)) if t < c else sm(sg(t, c + .2, c + .6))))
        # PLAY: the kernel
        a, b = load.t1 + .05, st["PLAY"] + .15; turn, sq = work(kit, t, a + .25, st["PLAY"]); kit.seed().put(seed_at, (0, 0, turn), tuple(SEED * x for x in sq))
        # the card
        ans = self.answer
        if self.t0 < t < fade + .5:
            if t < self.arrive.t1: p = self.arrive.at(t); s *= kit.outb(sg(t, self.t0, self.t0 + .3)); sway = TAU * sm(sg(t, self.arrive.t0, self.arrive.t1))
            elif load.on(t): p = load.at(t); sway = TAU * (sm(sg(t, load.t0, load.t0 + .6)) + sm(sg(t, load.t1 - .6, load.t1)))
            elif a <= t < b: p, s, _ = into_seed(kit, t, a, b, home, home, s, seed_at)
            elif save.on(t): p = save.at(t); sway = TAU * (sm(sg(t, save.t0, save.t0 + .6)) + sm(sg(t, save.t1 - .6, save.t1)))
            elif t >= ans.t0: x = sg(t, ans.t0, ans.t1); p = ans.at(t).lerp(ans.at(t) + V((.42, .0, .95)), sm(x)); s = kit.lerp(.8, .62, x) * (1 - kit.inc(sg(t, fade, fade + .5))); sway = TAU * sm(x)
            else: p = home
            kit.face(self.hero, p + V((0, 0, .02 * math.sin(t * 2.4))), (0, sway, 0), s)
        for tr in [self.arrive, ans, *self.red, self.post, *self.bot, *self.casts]: tr.draw(t, self.arrive.t1 + .2 if tr is self.arrive else fade)
        # what the commit carries, the version, the light of the drum
        x = (t - save.t0) / (save.t1 - save.t0)
        if riders: riders(t, save)
        elif .02 < x < .52:
            for j, bd in enumerate(self.pair): y = max(0, x - .035 * (j + 1)); kit.face(bd, save.path.at(sm(y * 2)), (0, 0, 0), .5 * kit.outb(sg(x, .25, .33)) * (1 - kit.inc(sg(x, .43, .51))))
        glow = sum(kit.span(t, m - .15, m + .45, .15, .4) for m in [(q.t0 + q.t1) / 2 for q in [load, save, *self.bot]]); kit.town("postgres").glow(min(1, glow))
        v = town.VERSION[kit.k]; kit.town("dial").show(v - 1 + kit.smer(sg(t, self.commit - .05, self.commit + .5))); kit.town("dial").lamps(kit.span(t, self.commit + .3, self.commit + 1.3, .12, .5))
        # TELL: one POST, the three bells, a board for phone B
        ps = self.post
        if ps.t0 < t < ps.t1: kit.face(self.chip, ps.at(t), (0, 0, 0), .95 * kit.outb(sg(t, ps.t0, ps.t0 + .2)) * (1 - kit.inc(sg(t, self.ring - .08, self.ring))))
        c = self.casts[0]
        if c.t0 < t < c.t1: kit.face(self.cast, c.at(t), (0, 0, 0), .72 * kit.outb(sg(t, c.t0, c.t0 + .2)) * (1 - kit.inc(sg(t, c.t1 - .2, c.t1))))
        B = kit.town("bells"); B.pull(kit.span(t, self.ring - .12, self.ring + .4, .12, .4))
        # the phones
        A, Bp = kit.phone("A"), kit.phone("B"); back = r.card.t0 + .5; glow = lambda x: math.exp(-(t - x) * 3.5) * (t >= x)
        if self.t0 < t < back: A.show(own=HELD, table=["AH"] if t >= ans.t1 else [], glow=glow(ans.t1))
        if self.seen <= t < back: Bp.show(table=["AH"], glow=glow(self.seen))


class Shade:
    """A soft dark corner behind the tag, the title and the date, so that no painted face shines through them.
    It hangs in front of the camera. It comes and goes with the title, so the border frames do not have it."""
    X0, X1, Y0, Y1, D = -8.4, 2.4, 1.3, 4.8, .10           # in lettering units; D is the distance from the camera

    def __init__(self, kit, deep=.80, zone="TITLE"):
        self.kit, self.deep = kit, deep; T = [x for x in kit.s.texts if x.zone == zone]; self.t0, self.t1 = T[0].t0, T[0].t1
        if zone == "NUM1": self.X0, self.X1 = 8.4, 2.6             # the same shade in the other corner, behind the first number
        m = kit.mats.mat("title shade", (0, 0, 0), 0, 1); m.surface_render_method = "BLENDED"; nt = m.node_tree; nd, ln = nt.nodes, nt.links; p = nd["Principled BSDF"]; p.inputs["Specular IOR Level"].default_value = 0; p.inputs["Alpha"].default_value = .1
        uv = nd.new("ShaderNodeUVMap"); sp = nd.new("ShaderNodeSeparateXYZ"); ln.new(uv.outputs[0], sp.inputs[0]); self.dial = nd.new("ShaderNodeValue"); self.dial.outputs[0].default_value = 0; out = self.dial.outputs[0]
        for i, (a, b) in enumerate(((1, .42), (0, .42))):           # full in the corner, nothing at the right and the lower edge
            r = nd.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"; r.inputs[1].default_value, r.inputs[2].default_value = a, b; ln.new(sp.outputs[i], r.inputs[0]); x = nd.new("ShaderNodeMath"); x.operation = "MULTIPLY"; ln.new(out, x.inputs[0]); ln.new(r.outputs[0], x.inputs[1]); out = x.outputs[0]
        ln.new(out, p.inputs["Alpha"]); me = bpy.data.meshes.new("title shade"); me.from_pydata([(self.X0, self.Y0, 0), (self.X1, self.Y0, 0), (self.X1, self.Y1, 0), (self.X0, self.Y1, 0)], [], [(0, 1, 2, 3) if self.X0 < self.X1 else (3, 2, 1, 0)]); u = me.uv_layers.new(name="UVMap").data
        corner = ((0, 0), (1, 0), (1, 1), (0, 1))
        for x in me.loops: u[x.index].uv = corner[x.vertex_index]
        self.e = kit.hidden(kit.mesh.obj("title shade", me, cam.CAM, [m])); self.e.visible_shadow = False; kit.rest.GHOSTLY.add(self.e.name)

    def pose(self, t, mm):
        x = self.kit.sm(self.kit.seg(t, self.t0 - .1, self.t0 + .5)) * (1 - self.kit.sm(self.kit.seg(t, self.t1 - .35, self.t1 + .1))); self.kit.vis(self.e, x > .004); self.dial.outputs[0].default_value = self.deep * x
        k = self.D * cam.CAMD.sensor_width / mm / 16; self.e.location = (0, 0, -self.D); self.e.scale = (k, k, 1)


# ---------------------------------------------------------------- S09
JSON = ('{"type":"attack","game_id":"k7wq2m",', '"cards":[{"suit":1,"value":13}]}')           # the body of one attack at commit 53955c78e: hearts is 1, the ace is 13
SLOT = (-3.80, -2.80, .86)


class Scroll:
    """A strip of paper with the JSON text on it. Each pose sets all its points: first it hangs between the card and the phone, then it falls."""
    L, W, N = 1.80, .40, 110

    def __init__(self, kit):
        self.kit = kit; a = self.a = kit.actor("scroll", lsize=.095, plate_at=(0, 0, 0), tilt=.25); self.paper = kit.hidden(self.strip()); no = town.no_rim
        V, F = [], []
        for row, s in enumerate(JSON):
            o = kit.text(s, .135, None, kit.mats.INK, rot=(0, 0, 0), depth=0, align="LEFT"); bpy.context.view_layer.update()
            me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); b = len(V)
            V += [(v.co.x + .12 + .10 * row, v.co.y + (.085 if row == 0 else -.085)) for v in me.vertices]; F += [[b + i for i in p.vertices] for p in me.polygons]
            c = o.data; bpy.data.objects.remove(o); bpy.data.curves.remove(c); bpy.data.meshes.remove(me)
        self.tx = np.array(V, np.float32); me = bpy.data.meshes.new("json"); me.from_pydata([(x, y, 0) for x, y in V], [], F); self.ink = kit.hidden(kit.mesh.obj("json", me, kit.RIG, [kit.mats.INK])); self.ink.visible_shadow = False
        self.wide = float(self.tx[:, 0].max()) + .12; no(self.paper); no(self.ink); kit.name("scroll", a)

    def strip(self):
        n = self.N; me = bpy.data.meshes.new("paper strip"); me.from_pydata([(0, 0, 0)] * (2 * n), [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)])
        for p in me.polygons: p.use_smooth = True
        return self.kit.mesh.obj("paper strip", me, self.kit.RIG, [town.CREAM])

    def curve(self, s, w, t, A, cut):
        """Points of the strip: s is the way from the card, w across. A is the edge of the card."""
        A, S = np.array(A), np.array(SLOT); D = np.linalg.norm(S - A); u = np.clip(s / max(D, 1e-3), 0, 1); live = 4 * u * (1 - u)
        P = A + (S - A) * u[:, None]; pull = 1 - np.clip((t - 3.9) / .5, 0, 1); P[:, 2] -= live * (.10 + .02 * math.sin(t * 3)); P[:, 2] += live * .025 * pull * np.sin(u * 11 - t * 8); P[:, 1] += live * .05 * np.sin(u * 7 + t * 3)
        y = np.maximum(0, t - cut - .16 * s); e = np.clip(y / .62, 0, 1); e = e * e * (3 - 2 * e); z0 = P[:, 2].copy()
        floor = .035 + .055 * np.abs(np.sin(s * 8.5)); P[:, 2] = np.maximum(floor, z0 - 2.6 * y * y) * 1.0
        P[:, 0] = S[0] + (P[:, 0] - S[0]) * (1 - .24 * e) + .05 * e * np.sin(s * 17); P[:, 1] += -.10 * e + .10 * e * np.sin(s * 2.6 + .5)
        ang = e * 1.25 - .12; P[:, 1] += w * np.sin(ang); P[:, 2] += np.maximum(w, -1) * np.cos(ang); P[:, 2] = np.maximum(P[:, 2], .012)
        return P

    def pose(self, t, A, cut):
        s = np.repeat(np.linspace(0, self.L, self.N), 2); w = np.tile([-self.W / 2, self.W / 2], self.N); D = float(np.linalg.norm(np.array(A) - np.array(SLOT)))
        gone = self.kit.sm(self.kit.seg(t, 11.5, 12.0)); ok = gone < 1 and D > .05
        for o in (self.paper, self.ink): self.kit.vis(o, ok)
        if not ok: return
        k = 1 - gone; P = self.curve(s, w * k, t, A, cut); me = self.paper.data; me.vertices.foreach_set("co", P.astype(np.float32).ravel()); me.update()
        x = (self.L - self.wide) * .5 + self.tx[:, 0]; Q = self.curve(self.L - x, self.tx[:, 1] * k, t, A, cut); f = self.kit.sm(self.kit.seg(t, cut, cut + .6)); Q += np.array((0, -.006 * (1 - f) - .002, .006 * f)); me = self.ink.data; me.vertices.foreach_set("co", Q.astype(np.float32).ravel()); me.update()


def knife(kit):
    a = kit.actor("knife"); e = a.e; M = kit.mats
    town.prism("kb", [(-.10, .30), (-.10, .10), (.10, -.20), (.10, .30)], -.010, .010, e, M.mat("blade", (.82, .86, .92), .35, .4, emit=(.6, .75, 1), es=.10), bev=.004); kit.box("kf", .20, .05, .045, e, M.GOLD, (0, 0, .29), .012)
    kit.lathe("kh", kit.props.smooth_prof([(.040, .33), (.034, .40), (.046, .50), (.040, .60), (1e-4, .63)], 3), e, [M.RED], n=24); return a


def rule_book(kit):
    a = kit.actor("rulebook"); e = a.e; M = kit.mats; w, d = .50, .36
    kit.box("bb", w, d, .018, e, M.LEATHER, (0, 0, 0), .006); kit.box("bp", w - .03, d - .03, .070, e, town.PAPER, (.008, 0, .018), .004); kit.box("bc", w, d, .018, e, M.RED, (0, 0, .088), .006); kit.box("bs", .022, d, .106, e, M.RED, (-w / 2, 0, 0), .008)
    for i in range(4): kit.box("bl", w - .028, .003, .003, e, M.WOOD, (.008, -(d - .03) / 2 - .001, .030 + i * .014), 0)
    for x in (-1, 1):
        for y in (-1, 1): kit.box("bk", .05, .05, .022, e, M.GOLD, (x * (w / 2 - .024), y * (d / 2 - .024), .087), .006)
    kit.text("rules in", .075, e, M.LABEL, (0, .050, .108), (0, 0, 0), depth=.004); kit.text("TypeScript", .095, e, M.LABEL, (0, -.050, .108), (0, 0, 0), depth=.004); return a


class Rack:
    """How often the bells ring for one move: a row for M4 and a row for M5. A ring lights one lamp."""
    def __init__(self, kit, at):
        self.kit, self.at = kit, kit.Vector(at); M = kit.mats; self.a = a = kit.actor("rack"); e = a.e; e.rotation_mode = "QUATERNION"; kit.box("rb", 1.36, .62, .04, e, M.INK, (0, 0, -.045), .03); kit.box("rg", 1.41, .67, .03, e, M.GOLD, (0, 0, -.052), .03)
        kit.text("rings for one move", .105, e, M.CREAM, (0, .20, .0), (0, 0, 0), depth=.004); self.lamps = []
        for j, (n, k) in enumerate((("M4", 3), ("M5", 7))):
            y = .02 - j * .185; kit.text(n, .135, e, M.LABEL, (-.53, y, 0), (0, 0, 0), depth=.005); row = []
            for i in range(k):
                x = -.32 + i * .122 + .03 * (i >= 3) + .03 * (i >= 5); kit.ring("rl", .040, .007, e, M.GOLD, (x, y, .0), n=24); m = M.mat(f"lamp{j}{i}", (.05, .03, .01), 0, .3, 1, emit=(1, .50, .08), es=0); kit.ball("ro", .034, e, m, (x, y, 0)); row.append(M.dial(m))
            self.lamps.append(row)

    def pose(self, t, s, times):
        self.kit.face(self.a, self.at, (0, 0, 0), s)
        for d in self.lamps[0]: d.default_value = 2.4
        for d, x in zip(self.lamps[1], times): d.default_value = 0 if t < x else 3.0 + 7 * math.exp(-(t - x) * 4)


def rest_key(k):
    """The key of story.py. Beside the build card the stage goes a little more to the left, so that phone B is clear of the card, and lower,
    so that the faces on the spiral are under the title."""
    if tuple(k[4]) == (.3, .2, .6): k = (*k[:3], 9.5, (.3, .2, .30), k[5])           # the town from above, with the faces over the title
    left = tuple(k[4]) == (2.4, .2, .6); t = k[0] - .6 * (left and k[0] < 42); return (t, *k[1:4], (2.62, .2, 1.30), k[5]) if left else (k[0] - .6 * (k[0] > 38), *k[1:]) if k[0] < 40 else tuple(k)


def keys(row):
    """The close shots have keys of their own. From the bells on, the keys of story.py run."""
    b = BLOCKS_AT; H = row.keys[0][1:]
    return [(0, *H), (1.5, *H), (3.0, -7, 17, 4.9, (-2.88, -2.62, .76), 45), (5.5, -5, 18, 4.75, (-2.86, -2.62, .76), 45), (6.25, -4, 21, 3.5, (-2.30, -2.62, 1.02), 49), (7.6, -3, 24, 2.45, (b[0] + .07, b[1], b[2] + .075), 55), (11.4, 2, 25, 2.35, (b[0] + .07, b[1], b[2] + .095), 55),
            (12.45, 4, 40, 3.4, (-.75, -1.0, 1.25), 46), (13.6, 6, 31, 3.75, (0, .0, 1.24), 42), (14.6, 5, 30, 3.65, (0, .0, 1.24), 42), (16.2, 3, 27, 2.90, (0, .0, 1.19), 45), (18.4, 1, 27, 2.80, (0, .0, 1.19), 45), (19.8, 0, 29, 3.4, (0, 0, 1.24), 42), (23.2, -2, 29, 3.4, (0, 0, 1.24), 42)] + [(25.2, 1, 30, 7.3, (1.95, -.6, .55), 34), (30.4, 4, 30, 7.1, (1.95, -.6, .55), 34)] + [rest_key(k) for k in row.keys if k[0] > 31]


def build(k):
    global kit, K, M, shade, sign, tag, scroll, blade, tray, blocks, three, book, seed, felt, halo, hero, frames, vtag, pair, rings, again, rack, wires, move, post, postchip, token, bot, views, cut
    kit = k; row = kit.s; M = kit.mats; V = kit.Vector; T = kit.paths.Trip; K = keys(row); cut = row.marks["cut"]; hero = kit.hero()
    scroll = Scroll(kit); blade = knife(kit); book = rule_book(kit); seed = kit.seed(); felt = desk(kit)
    for o in book.e.children: town.no_rim(o)
    sign = [own_tag(kit, n) for n in ("kong", "gotrue", "postgres", "postgrest")]       # own_plates() takes the beginning of a name, so "postgres" takes the plate of PostgREST too
    shade = [Shade(kit), Shade(kit, .7, "NUM1")]; halo = kit.hidden(kit.ring("halo", .30, .010, kit.RIG, M.GLOW, n=64))
    # the 11 bytes on their tray; the last three are the move
    blocks = kit.blocks("m5_request", plates=False, color=brass(kit)); kit.own_plates("seed", "table"); tag = kernel_tag(kit, (.44, -.22, DESK)); kit.name("blocks", blocks); e = blocks.e; w = blocks.width
    kit.box("ty", w + .12, .16, .030, e, M.INK, (0, 0, -.034), .010); kit.box("tg", w + .15, .19, .018, e, M.GOLD, (0, 0, -.040), .008)
    lit = M.mat("lit brass", (1, .70, .26), 1, .34, emit=(1, .46, .08), es=.10); three = M.dial(lit)
    for c in blocks.cubes[8:]: c.data = c.data.copy(); c.data.materials[0] = lit
    for i, (key, dx) in enumerate((("block_attack", -.165), ("block_count", .0), ("block_card", .20))):
        h = blocks.homes[8 + i]; part = kit.actor(key, parent=e, lsize=.042, plate_at=(h.x + dx, -.135, -.155), tilt=.35)
        town.wire("lead", [(h.x, -.034, .004), (h.x, -.102, -.018), (h.x + dx * .8, -.132, -.088)], .004, part.e, M.GOLD)
    # the boards that each commit stores, and the bells that they ring
    kit.own_plates("frames"); vtag = kit.actor("views tag", lsize=.17, plate_at=(0, 0, 0), tilt=.45); vtag.make_plate(-1e9, next(p.text for p in kit.s.plates if p.obj == "frames"))
    frames = kit.actor("frames", lsize=.085, plate_at=(0, -.06, -.52), tilt=.45); frames.e.rotation_mode = "QUATERNION"; pair = [seat_board(kit, "view " + w, w, frames.e) for w in "AB"]
    for b, x in zip(pair, (-.33, .33)): b.mine = V((x, 0, 0))
    rings = [26.4, 26.4, 26.4, 27.2, 27.7, 28.8, 29.3]; again = [36.4, 36.4, 36.4, 37.2, 37.6, 38.2, 38.5]
    src, far = V((3.30, 1.02, 1.95)), kit.port("realtime") + V((.1, .1, .25))
    wires = [T(src, far, color="gold", t0=x - .45, t1=x) for x in rings[3:] + again[3:]]; views = T(V((.1, -.1, 1.24)), src, color="red", lift=.02, t0=24.5, t1=26.3)
    post = T(V((.3, -.4, 1.7)), far, color="amber", t0=25.7, t1=26.4); bot = T(V((.5, -.4, 1.35)), src, color="amber", lift=.25, t0=27.75, t1=28.35)
    postchip = push_chip(kit, "push now"); rack = Rack(kit, (4.22, -.60, 1.62)); move = HeroMove(kit); token = move.token
    for n in ("postgres", "realtime", "bells", "dial", "kong", "postgrest"): kit.town(n)


def pose(t):
    sg, sm, outb, inc, lerp = kit.seg, kit.sm, kit.outb, kit.inc, kit.lerp; V = kit.Vector; row = kit.s; m = row.marks
    op = sm(sg(t, 12.2, 13.5)) * (1 - sm(sg(t, 39.2, 40.6))); low = sm(sg(t, 30.6, 31.9)); dim = kit.span(t, 14.0, 18.6, .9, 1.0)
    kit.stage(t, light=dict(key=1 - .35 * dim, fill=1 - .5 * dim, cool=1 - .3 * dim), **lid(kit, op, low, t)); v = kit.keyed(t, K); kit.look(*v); [x.pose(t, v[4]) for x in shade]
    kit.dress(4 if t < move.commit else 5)
    sign[3].put()
    for o, a, b in zip(sign, (30.9, 6.3, 32.9), (38.9, 12.3, 38.9)): o.put(s=1 - sm(sg(t, a, a + .4)) * (1 - sm(sg(t, b, b + .5))))         # lettering stands there
    if op > .02: felt.put(); tag.put(show=t < 24.6)
    if 1.5 < t < 13.6: bytes_(t)
    if 12.2 < t < 24.6: kernel(t)
    elif t <= 40.6 and t > 13 and not move.t0 - .3 < t < row.card.t0 + .4: seed.put((0, .05, DESK), (0, 0, 0), SEED)
    if 23.4 < t < 31.2: stored(t)
    if move.t0 - .3 < t < row.card.t0 + .4: hero_row(t)
    strikes = rings if t < 31 else again
    if t > 26:
        for i, which in enumerate(((0, 3, 5), (1, 4, 6), (2,))): kit.town("bells").ring(i, strike(kit, t, [strikes[j] for j in which]))


def bytes_(t):
    """The JSON strip, the knife, the 11 blocks."""
    sg, sm, outb, inc, lerp, V = kit.seg, kit.sm, kit.outb, kit.inc, kit.lerp, kit.Vector; row = kit.s; m = row.marks; B = V(BLOCKS_AT)
    if 2.0 < t < 13.6: kit.phone("A").show(own=HELD, glow=math.exp(-(t - 2.0) * 3.5))
    # the card pulls in three tugs, then it stops
    a = V(SLOT) + V((.12, -.02, 0)); b = V((B.x - .02, B.y, .98)); s = .74 * outb(sg(t, 1.95, 2.3)); x = .30 * sm(sg(t, 2.25, 2.85)) + .33 * sm(sg(t, 2.85, 3.5)) + .37 * sm(sg(t, 3.5, 4.2)); p = a.lerp(b, x); lean = -.10 * kit.bump(sg(t, 2.3, 4.3)); wait = V((-.80, -.20, 1.28))
    if t > 6.2: s = lerp(.74, .47, sm(sg(t, 6.2, 7.2))); p = b.lerp(V((B.x + .13, B.y + .10, B.z + .275)), sm(sg(t, 6.2, 7.2)))
    edge = p + V((-.17, 0, 0)) * (s / .74); f = sg(t, 12.0, 13.4)
    if f > 0: q = sm(f); p = p.lerp(wait, q) + V((.10, -.2, .10)) * kit.bump(q); s = lerp(s, .56, q)
    if t > 1.95: kit.face(hero, p + V((0, 0, .012 * math.sin(t * 2.4))), (0, TAU * sm(f), lean), s)
    if 2.1 < t < 12.05: scroll.pose(t, b + V((-.17, 0, 0)) if t > cut else edge, cut)
    scroll.a.put((-2.85, -2.95, .28), show=2.2 < t < 5.0)
    if 3.9 < t < 5.4:
        x = inc(sg(t, 4.25, cut)) if t < cut + .12 else 1 - sm(sg(t, cut + .12, 5.3)); blade.put((b.x - .255, b.y - .08, lerp(2.0, .84, x)), (0, 0, 0), outb(sg(t, 3.9, 4.2)) * (1 - sm(sg(t, 5.1, 5.35))))
    if 4.9 < t < 12.1:
        blocks.put(B, (0, 0, 0), outb(sg(t, 4.95, 5.35)) * (1 - inc(sg(t, 11.7, 12.05)))); t0 = m["blocks_stand"]
        for i, h in enumerate(blocks.homes):
            y = (t - t0 - i * .09 + .22) / .22; up = 0.0
            if i >= 8: q = 7.6 + .4 * (i - 8); up = .020 * outb(sg(t, q, q + .35))
            blocks.put_byte(i, h + V((0, 0, up + .34 * (1 - min(1, max(0, y))) ** 2)), 1 if y > 0 else 0)
            if i >= 8: kit.obj(("block_attack", "block_count", "block_card")[i - 8]).put(show=t > 7.6 + .4 * (i - 8))
        three.default_value = .10 + .42 * sm(sg(t, 7.2, 7.8))


def kernel(t):
    """The kernel comes down, the rule book goes, the card passes through C."""
    sg, sm, outb, inc, lerp, V = kit.seg, kit.sm, kit.outb, kit.inc, kit.lerp, kit.Vector; m = kit.s.marks; land, falls = m["seed_lands"], m["book_falls"]
    # the book lies on the desk; the landing shakes it, then it slides over the rim and tips
    x = sm(sg(t, land + .12, falls + .12)); y = max(0, t - falls - .05); hop = .05 * kit.bump(sg(t, land, land + .22)); p0, p1 = V((.30, -.16, DESK + .05)), V((.86, .34, DESK + .10)); tip = min(1, y / .5)
    if y < .95: book.put(p0.lerp(p1, x) + V((.45 * y, .25 * y, hop - 3.0 * y * y)), (.42 * (1 - x), 1.5 * sm(tip) + .9 * y, -.14 - .25 * x), outb(sg(t, 12.4, 12.9)))
    # the kernel
    stand = V((0, .05, DESK)); first = V((-.22, .0, DESK)); x = sg(t, 14.0, land); out = m["stud_in_seed"]; q = 1.0
    if t > land: q = 1 - .16 * math.exp(-(t - land) * 7) * math.cos((t - land) * 17)
    h = 2.3 * (1 - sm(x)) ** 1.35; p = first.lerp(stand, sm(sg(t, 17.2, 17.9))) + V((0, 0, h + .10 * kit.bump(sg(t, 17.2, 17.9)))); p.x += .52 * (1 - sm(x)); turn = -TAU * 1.5 * (1 - kit.smer(sg(t, 14.0, land + .15)))
    if t > 19: r, sq = work(kit, t, out - .75, out - .12); turn += r
    else: sq = (1 / q ** .5, 1 / q ** .5, q)
    if t > 14.0: seed.put(p, (0, 0, turn), tuple(SEED * v for v in sq))
    u = sg(t, land, land + .9); on = 0 < u < 1; kit.vis(halo, on)
    if on: r = lerp(.6, 2.3, kit.outc(u)); halo.location = (first.x, first.y, DESK + .015); halo.scale = (r, r, 1.6 * (1 - u) + .02)
    # the card
    if t > 13.6:
        a, b = V((-.80, -.20, 1.28)), V((.80, -.20, 1.42)); kit.studs(0); hero.studs([0, sm(sg(t, out, out + .25)), 0, 0]); s = .56
        if t < out - 1.4: p = a
        elif t < out + .45: p, s, _ = into_seed(kit, t, out - 1.4, out + .45, a, b, s, stand)
        else: p = b
        if t > 23.2: x = sm(sg(t, 23.2, 24.5)); p = b.lerp(V((2.3, .5, 2.2)), x); s *= 1 - inc(sg(t, 24.1, 24.6))
        kit.face(hero, p + V((0, 0, .015 * math.sin(t * 2.4))), (0, 0, .06 * math.sin(t * 1.6)), s)


def stored(t):
    """The two ready boards go into Postgres. Postgres announces each of them, so the bells ring again; the bot loop stores both once more."""
    sg, sm, outb, inc, lerp, V = kit.seg, kit.sm, kit.outb, kit.inc, kit.lerp, kit.Vector; seed.put((0, .05, DESK), (0, 0, 0), SEED)
    for tr in (views, post, bot): tr.draw(t, 30.3)
    for tr in wires[:4]: tr.draw(t, 30.3)
    go = lambda p, s: (kit.face(frames, p, (0, 0, 0), s), [(setattr(b.e, "location", b.mine), kit.vis(b.e, True), setattr(b.e, "rotation_quaternion", (1, 0, 0, 0)), setattr(b.e, "scale", (.9, .9, .9))) for b in pair])
    if views.t0 < t < 26.75: x = sg(t, views.t0, 25.7); y = sg(t, 26.15, 26.7); go(views.path.at(.90 * sm(x) + .10 * inc(y)) + V((0, -.38, .06)) * kit.sm(sg(t, 24.5, 25.1)) * (1 - y), .95 * outb(sg(t, 24.5, 24.9)) * (1 - inc(y)))
    if 24.9 < t < 27.6: vtag.put(views.path.at(.90) + V((0, -.55, -.50)), (0, 0, 0), outb(sg(t, 25.0, 25.35)) * (1 - inc(sg(t, 27.2, 27.5))))
    if bot.t0 < t < bot.t1: go(bot.at(t), .5 * outb(sg(t, bot.t0, bot.t0 + .15)) * (1 - inc(sg(t, bot.t1 - .15, bot.t1))))
    if post.t0 < t < post.t1: kit.face(postchip, post.at(t), (0, 0, 0), outb(sg(t, post.t0, post.t0 + .2)) * (1 - inc(sg(t, post.t1 - .12, post.t1))))
    if 27.3 < t < 30.6: x = sg(t, bot.t0, bot.t1); token.fly((bot.at(t) if bot.on(t) else bot.path.at(1) if t >= bot.t1 else bot.path.at(0)) + V((0, -.15, .36)), .95 * outb(sg(t, 27.3, 27.6)) * (1 - sm(sg(t, 28.6, 29.0))))
    kit.town("postgres").glow(kit.span(t, 26.5, 27.4, .2, .4) + kit.span(t, 28.3, 29.2, .2, .4)); kit.town("bells").pull(kit.span(t, 26.28, 26.8, .12, .4)); rack.pose(t, outb(sg(t, 25.5, 25.9)) * (1 - sm(sg(t, 30.6, 31.1))) * 1.18, rings)


def hero_row(t):
    move.pose(t, (0, .05, DESK), 38.9)
    for tr in wires[4:]: tr.draw(t, 38.9)
    for tr in move.bot:
        if tr.on(t): token.fly(tr.at(t), .95)
    if not any(tr.on(t) for tr in move.bot) and 36.6 < t < 39.4: token.fly(move.bot[0].path.at(0), .95 * kit.outb(kit.seg(t, 36.6, 36.9)) * (1 - kit.sm(kit.seg(t, 39.0, 39.3))))
