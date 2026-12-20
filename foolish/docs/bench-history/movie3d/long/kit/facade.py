"""The one object that a scene gets. README.md shows how a scene uses it."""
import importlib
import math

import bpy
from mathutils import Euler, Matrix, Vector

from . import actor, boot, cam, cards, dolls, ease, mats, mesh, paths, props, rng, state, world, zones
from .world import DELTA, Q, RIG

SETS = ("town", "cloud", "machine", "room", "organ")
PHONES = {"A": ((-3.9, -2.6, 0), 24, "PLAYER A"), "B": ((3.9, -2.6, 0), -24, "PLAYER B"), "C": ((4.9, .2, 0), -44, "SEAT C, AWAY")}


class Kit:
    """Getters make an object at the first call and return the same one later. Call each getter that you need in build()."""
    Vector, Euler, math = Vector, Euler, math
    mats, mesh, world, zones, cards, props, paths, rest = mats, mesh, world, zones, cards, props, paths, state
    RIG = RIG
    for _m, _n in ((ease, "cl seg sm smer outb outc inc lerp span bump ring_down"), (mesh, "empty obj box ring ball lathe text plate"), (state, "vis grow hidden name"), (rng, "rng nrng"), (cam, "screen unscreen"), (cards, "stacks seat_of"), (dolls, "spot opened")):
        for _k in _n.split(): locals()[_k] = staticmethod(getattr(_m, _k))

    def __init__(self, row, story=None, facts=None):
        """row is the scene of story.py."""
        self.s, self.story, self.facts, self.k = row, story, facts, getattr(row, "k", None)
        self._one, self._dolls, self.t = {}, {}, 0.0
        s, e = self._border("start"), self._border("end")
        self.k0 = s[1] if s[0] == "handover" else None      # the build of the scene before, at a handover
        for b in (s, e):
            if b[0] == "handover":
                self._parts(b[1]); self.phone("A"); self.phone("B")
        if self.k is not None:
            for j in range(self.k + 1): self.doll(j)
        self._reset()

    def _border(self, which): return tuple(getattr(self.s, which, None) or ("black",))

    def _once(self, key, make):
        if key not in self._one: self._one[key] = make()
        return self._one[key]

    # ------------------------------------------------------------ shared objects
    def doll(self, k):
        if k not in self._dolls:
            n = self.facts.TRIPS[k] if self.facts else None
            self._dolls[k] = dolls.Doll(k, *(map(len, n) if n else ()))
        return self._dolls[k]
    def necklace(self, k, red=None, amber=None): return self.doll(k).neck
    def phone(self, who): return self._once("phone" + who, lambda: props.Phone(who, PHONES[who][0], math.radians(PHONES[who][1]), PHONES[who][2]))
    def hero(self): return self._once("hero", cards.Hero)
    def card(self, c, key=None, edge=None):
        """A card that flies, as "7S". edge is a material for a coloured border, as kit.mats.BLUE."""
        key = key or "card " + c
        def make():
            r, s = cards.index(c); a = cards.Card(key, cards.card_mesh(.46, .63, .012, r, s, back=2), [mats.ATLAS, mats.EDGE, mats.BACK])
            if edge: mesh.obj(key + " edge", cards.card_mesh(.505, .675, .008), a.e, [edge, edge, edge])
            return a
        return self._once(key, make)
    def board(self, key, **kw): return self._once("board" + key, lambda: props.Board(key, **kw))
    def seed(self, key="seed"): return self._once(key, lambda: props.Seed(key))
    def blocks(self, n, groups=None, key="blocks", **kw): return self._once(key, lambda: props.Blocks(key, n, groups, **kw))
    def icon(self, job): return self._once("icon " + job, lambda: props.icon(job))
    def figure(self, kind, n=0): return self._once(f"figure {kind} {n}", lambda: props.figure(kind, n))
    def swarm(self, key, n): return self._once("swarm" + key, lambda: cards.Swarm(key, n))
    def glass(self, key="glass", **kw): return self._once(key, lambda: mats.glass(key, **kw))
    def actor(self, key, loc=(0, 0, 0), **kw):
        """A new named thing of this scene: an empty root that you fill with kit.box(..., a.e, ...)."""
        return self._once("actor " + key, lambda: actor.Actor(key, loc, **kw))
    def label(self, s, size=.3, m=None, parent=None):
        """Lettering that floats on the stage and turns to the camera. Gate G4 lets no two of them overlap. Place it with kit.face()."""
        o = state.hidden(mesh.text(s, size, parent or RIG, m or mats.LABEL, rot=(0, 0, 0), depth=.02 * size / .3)); o.rotation_mode = "QUATERNION"
        state.LABELS.append((o, s, None)); return o

    def _set(self, which, name):
        try: m = importlib.import_module("kit." + which)
        except ModuleNotFoundError as e:
            if e.name != "kit." + which: raise
            raise LookupError(f"kit/{which}.py is not there yet; its package writes it (STORYBOARD section 9)") from None
        return m.get(name)
    def town(self, name): return self._set("town", name)
    def cloud(self, name): return self._set("cloud", name)
    def machine(self, name): return self._set("machine", name)
    def room(self, name): return self._set("room", name)
    def organ(self, name): return self._set("organ", name)

    # ------------------------------------------------------------ names
    def obj(self, name):
        """The object with a name of story.OBJECTS. A scene gives its own objects a name with kit.name() or kit.actor()."""
        n = state.canon(name); k = self._doll_no(n)
        if k is not None and n not in state.NAMED: return self.doll(k)
        if n in state.ACTORS: return state.ACTORS[n]
        if n in state.NAMED: return state.NAMED[n]
        if n == "ace": return self.hero()
        if n == "seven": return self.card("7S", "seven", mats.BLUE)
        if n == "seed": return self.seed()
        if n.startswith("phone") and n[5:] in PHONES: return self.phone(n[5:])
        if n.startswith("screen") and n[6:] in PHONES: return state.name(n, self.phone(n[6:]).glass)
        if n in ("worker1", "worker2"): return self.figure("request", int(n[6:]) - 1)
        if n in ("flusher", "checkpointer"): return self.figure(n)
        if n == "job_worker": return self.figure("job")
        if n.startswith("icon "): return self.icon(n[5:])
        for which in SETS:
            try: m = importlib.import_module("kit." + which)
            except ModuleNotFoundError: continue
            if n in getattr(m, "MAKERS", {}): return m.get(n)
        raise KeyError(f"no stage object has the name {name!r}; call kit.name({name!r}, object) in build()")

    def _doll_no(self, name):
        n = state.canon(name)
        if n == "doll" and n not in state.NAMED: return self.k
        return int(n[5:]) if n.startswith("doll ") and n[5:].isdigit() else None

    def place(self, name, t=None):
        """The middle of an object as the pose set it, in rig units. A point comes back as it is."""
        if not isinstance(name, str): return Vector(name)
        j = self._doll_no(name)
        if j is not None:
            if j == self.k or j not in self._dolls: return Vector((0, 0, 1.2 + self._st["hover"]))
            return RIG.matrix_basis.inverted() @ (dolls.spot(j) + Vector((0, 0, 1.2 * Q ** j)))
        o = self.obj(name)
        return o.centre if isinstance(o, actor.Actor) else actor.in_rig(getattr(o, "e", o)).translation

    def port(self, name):
        """Where a card arrives at an object, at its rest place, in rig units."""
        if not isinstance(name, str): return Vector(name)
        if self._doll_no(name) is not None: return Vector((0, -.2, 1.25))
        o = self.obj(name); return o.port if isinstance(o, actor.Actor) else self.place(name)

    # ------------------------------------------------------------ flights
    def trip(self, a, b, via=(), **kw):
        """A flight between two names or points, with its glowing thread. via is a name, a point or a list of them."""
        via = [via] if isinstance(via, str) or (len(via) and isinstance(via[0], (int, float))) else list(via or ())
        return paths.Trip(self.port(a), self.port(b), [self.port(v) for v in via], **kw)

    def trips(self, hops=None):
        """One Trip for each hop of story.py (s.hops, or the list that you give). Call in build()."""
        color = {"red": "red", "amber": "amber"}
        return [self.trip(h.frm, h.to, h.via or (), back=getattr(h, "back", True), color=color.get(h.colour, "gold"), t0=h.t0, t1=h.t1, hop=h) for h in (self.s.hops if hops is None else hops)]

    def fly(self, card, trips, t, s=1.0, spin=1.0, fade=None, home=None):
        """Draws the threads of trips and puts the card on the flight of time t. Between flights the card waits at the last end, or at home.
        Returns the trip in the air, or None. fade is the time when the threads go."""
        now = last = None
        for tr in trips:
            tr.draw(t, fade)
            if tr.on(t): now = tr
            elif t >= tr.t1 and (last is None or tr.t1 > last.t1): last = tr
        if now: self.face(card, now.at(t), (0, math.tau * spin * ease.sm(ease.seg(t, now.t0, now.t1)), .12 * math.sin(t * 2)), s)
        elif last or home is not None:
            p = Vector(home) if home is not None else last.at(last.t1)
            self.face(card, p + Vector((0, 0, .02 * math.sin(t * 2.4))), (0, 0, .12 * math.sin(t * 2)), s)
        return now

    def face(self, o, p, spin=(0, 0, 0), s=1.0):
        """Puts a card, a board or a label at p (rig units), with its face to the camera, then turns it by spin."""
        e = getattr(o, "e", o); e.location = p; ok = s > 2e-3; state.vis(e, ok)
        if ok: e.scale = (s, s, s); self._faces.append((e, spin))

    def studs(self, t, ramp=.25):
        """Lights the studs of the hero card at the times of s.studs."""
        st = getattr(self.s, "studs", None) or {}
        self.hero().studs([ease.sm(ease.seg(t, st[j], st[j] + ramp)) if st.get(j) is not None else 0 for j in ("CHECK", "PLAY", "KEEP", "TELL")])

    # ------------------------------------------------------------ the stage
    def _reset(self):
        self._faces, self._cam = [], None
        self._st = dict(k=self.k, rig=0.0 if self.k is None else float(self.k), open=0.0, hover=0.0, s=1.0, sq=1.0, yaw=None, top=None, top_rot=None, neck=0.0, show=True, past=True, air=None, gain=1.0, light={}, heights=None, on=False, floor=True, dust=True)

    def stage(self, t, **kw):
        """The base of a frame: the rig, the dolls of the builds so far on the spiral, this doll at the origin, the air and the lights.
        Call it first in pose(). At a handover it also makes the unpack move in the first 1.5 s.
        open    0 to 1: the top half goes up and back     hover   height of the doll over the floor
        s, sq   scale and squash of the doll              yaw     its turn in the rig, degrees
        top, top_rot   your own place and turn of the top half, for a move that open does not give
        neck    0 to 1: the beads fly from the rail to the necklace of this doll
        show    False hides this doll                     past    False hides the spiral, or a list of the builds to show
        air     an era number 0 to 4, or (era, era, x)    gain    brightness of the air
        light   dict(key=1, rim=1, cool=1, fill=1, lk=None, turn=0, lift=0)
        heights a function j -> z: the stacks under the dolls"""
        self._st.update(kw, on=True); st = self._st; k = st["k"]
        st["rig"] = float(k or 0)
        if self.k0 is not None and t < 2.6: st["rig"] = k + dolls.unpack_rig(t) if k != self.k0 else float(k)
        s = Q ** st["rig"]; RIG.scale = (s, s, s); RIG.rotation_euler = (0, 0, st["rig"] * DELTA)

    def _parts(self, k):
        out = []
        for which in ("town", "cloud", "machine"):
            m = importlib.import_module("kit." + which); out += [m.get(n) for n in m.on(k)]
        return out

    def dress(self, k, skip=()):
        """Puts the things of build k on the stage at rest, with both phones: the border state of kit.handover(k)."""
        skip = set(map(state.canon, skip))
        for a in self._parts(k) + [self.phone("A"), self.phone("B")]:
            if state.canon(a.key) in skip: continue
            a.put()
            if isinstance(a, props.Phone): a.show()

    def handover(self, t, k=None):
        """The fixed state between two build scenes: call it alone in pose() at the end of scene k. The camera is story.HANDOVER."""
        self.stage(t, neck=1.0); self.dress(self.k if k is None else k)

    # ------------------------------------------------------------ the camera
    def look(self, az, el, dist, target, mm, focus=None, blur=1.0, roll=0.0):
        """Your own camera for this frame, in rig units. target and focus are points or names. Without a call, the camera follows s.keys."""
        self._cam = (az, el, dist, target, mm, focus, blur, roll)

    def keyed(self, t, keys=None):
        """The camera of the keys at time t: (az, el, dist, target, mm)."""
        K = keys or self.s.keys
        v = cam.path([x[0] for x in K], [[x[1], x[2], math.log(x[3]), *self.place(x[4], t), math.log(x[5])] for x in K], t)
        return v[0], v[1], math.exp(v[2]), Vector(v[3:6]), math.exp(v[6])

    def finish(self, t):
        """The driver calls this after pose(): camera, then everything that depends on it, then visibility."""
        st = self._st; rs, ra = Q ** st["rig"], st["rig"] * DELTA
        c = self._cam or (*self.keyed(t), None, 1.0, 0.0)
        az, el, dist, target, mm, focus, blur, roll = c
        rot = Matrix.Rotation(ra, 3, "Z"); tg = self.place(target)
        pos = rot @ ((tg + cam.ball(az, el, dist)) * rs)
        pos, tg, foc = cam.place(pos, rot @ (tg * rs), mm, None if focus is None else (rot @ (self.place(focus) * rs) - pos).length, blur, roll)
        self.cam_pos = pos
        face = lambda p: math.atan2(pos.x - p.x, -(pos.y - p.y))
        world.FAR.outputs[0].default_value = 26 * max(rs, foc / 7.2 * .9)
        state.vis(world.FLOOR, st["floor"]); state.vis(world.DUST, st["dust"])

        k = st["k"]; air = st["air"]
        if air is None:
            a, b = world.era_of(k or 0), world.era_of(self.k0 if self.k0 is not None else k or 0)
            air = (b, a, ease.sm(ease.seg(t, .8, 2.6))) if a != b else a
        ac, rc = world.era(*(air if isinstance(air, tuple) else (air,))); world.air(ac, st["gain"])
        li = dict(st["light"]); world.light(rs, ra + math.radians(li.pop("turn", 0)), color=li.pop("color", rc), **li)

        if st["on"] and k is not None: self._pose_dolls(t, st, k, face, rs)
        inv = RIG.rotation_euler.to_quaternion().inverted()
        for e, spin in self._faces:
            p = actor.chain(e).translation; d = pos - p
            up = actor.chain(e.parent).to_quaternion().inverted() if e.parent else inv
            # Z to the camera, with the camera's own up, so that lettering stands straight.
            e.rotation_quaternion = up @ d.to_track_quat("Z", "Y") @ Euler(spin).to_quaternion() if e.type != "FONT" else up @ cam.CAM.rotation_quaternion @ Euler(spin).to_quaternion()
        for a in state.ACTORS.values():
            show = None
            for t0, root in a.plates:
                if t >= t0: show = root
            if show: state.vis(show, True)
        state.finish()
        self._reset()

    def _pose_dolls(self, t, st, k, face, rs):
        un = self.k0 is not None and self.k0 == k - 1
        past = range(k) if st["past"] is True else (st["past"] or ())
        for j in past:
            d = self._dolls.get(j)
            if d is None: continue
            if un and j == k - 1 and t < 2.2: dolls.leave(d, t, face(dolls.spot(j)))
            else:
                p = dolls.spot(j); z = st["heights"](j) if st["heights"] else 0
                d.set(p + Vector((0, 0, z)), face(p))
            d.neck.wear()
        d = self._dolls.get(k)
        if d is None: return
        hop, sq = dolls.jump(t) if un else (0.0, 1.0)
        op = st["open"]; top, tr = dolls.opened(op, t)
        if st["top"] is not None: top = st["top"]
        if st["top_rot"] is not None: tr = st["top_rot"]
        z = (hop + st["hover"]) * d.scale + (st["heights"](k) if st["heights"] else 0)
        yaw = k * DELTA + math.radians(st["yaw"] or 0) if st["heights"] is None else face(Vector((0, 0, 0)))
        # In the first frames the new doll is inside the old one, which is closed, so it stays hidden.
        d.set((0, 0, z), yaw, st["s"], sq * st["sq"], top, tr, st["show"] and not (un and t < .02))
        u = st["neck"]
        if u >= 1: d.neck.wear()
        elif u > 0: d.neck.wear(u, self._rail(d, rs))

    def _rail(self, d, rs):
        """The beads on the rail of the lettering pass, as places in the frame of the top half."""
        inv = actor.chain(d.top).inverted(); g = d.top.matrix_basis.median_scale * d.e.scale.x; out = []
        z = cam.screen(actor.chain(d.e) @ Vector((0, 0, 1.5)))[2] * .8
        for x, y, r in zones.rail(d.neck.n):
            w = cam.unscreen(x, y, z); out.append((inv @ w, r * z * cam.CAMD.sensor_width / cam.CAMD.lens / 16 / g / dolls.BEAD_R))
        return out

    # ------------------------------------------------------------ used by the driver
    def make_plates(self):
        """The plates of story.py, in film order: an object keeps the last plate that it got, in this scene or before."""
        text = {}
        rows = getattr(self.story, "SCENES", None) or [self.s]
        for r in rows:
            mine = r.id == self.s.id
            for p in getattr(r, "plates", ()) or ():
                n = state.canon(p.obj)
                if n == "doll": n = f"doll {r.k}"
                if mine: text.setdefault(n, []).append((p.t, p.text))
                elif n in state.ACTORS: text[n] = [(-1e9, p.text)]
            if mine: break
        for n, a in list(state.ACTORS.items()):
            own = text.pop(n, None)
            for t0, s in own or ([(-1e9, a.label)] if a.label else []): a.make_plate(t0, s)
        for n, l in text.items():       # a doll or a thing that is not an Actor
            o = self.obj(n); e = getattr(o, "e", o); a = actor.Actor(n + " plate", (0, 0, 0), e=mesh.empty(n + " plate", e), plate_at=(0, -1.02, 0) if n.startswith("doll ") else (0, -.62, 0))
            for t0, s in l: a.make_plate(t0, s)
