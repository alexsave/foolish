"""B14e The console bot (STORYBOARD_BOTS.md "B14e", BP-G1c).

The bot had no strategy: it printed its cards on a terminal and a person typed the number. The doll opens at the waist (it is empty inside),
the five cards appear as lines on the terminal, a human hand (five fingers, no face, no body) rises from the chair arm and presses key 2, a brass ball rolls through the speaking tube to the doll, the doll
closes and plays card 2, the grey dolls turn to the desk, the chair turns away; the doll goes into the crate and the desk sinks.
Until story.py has the captions of B14e (WP0c), ROW has the times and the words of the storyboard."""
import math

import bpy
from mathutils import Matrix, Vector

from kit import shelf, state, trial_g1 as G
from kit.actor import Actor
from kit.ease import bump, lerp, outb, seg, sm
from kit.mats import hexc, mat
from kit.mesh import ball, box, empty, lathe
from kit.trial_g2 import KV, KW, Run, fx, has_row, make_row

ID = "B14e"
LEN = 10.0
HAND = ["9H", "KS", "QD", "7C", "6S"]                  # the order on the terminal is "best first"; the person picks line 2
PICK = 1
T_OPEN, T_LINES, T_GAP, T_KEY, T_BALL, T_CLOSE, T_PLAY, T_TURN, T_CHAIR, T_END = .4, 1.2, .15, 4.0, 4.3, 5.1, 5.3, 5.8, 7.6, 8.4
DESK = (2.30, -0.60)


SKIN = None
CLOTH = None


class HumanConsole(G.Console):
    """The speaking-tube console of kit/trial_g1.py with a modelled human hand in place of the wooden mitten (Alex, B14e).
    The desk is deeper so the hand fits between the keyboard and the terminal; the keyboard is in front of the terminal and the chair stands at the
    keyboard side, back to the camera. The hand (0.18 long: palm 0.09, finger 0.09) rests on the chair arm, rises over key 2, presses it with the
    index finger and returns. A cloth sleeve runs from behind the chair back to the wrist; there is no other body. .touch(t) is a pure function of t."""
    CH = Vector((G.Console.DESK.x, -1.12, 0))              # the chair centre; the chair faces +y (rotation pi)
    HS = 1.3                                                # the hand is 0.23 long on screen so the fingers read
    ARM_Z = .62                                             # the top of the chair arm
    ROOT = Vector((-.24, .22, .80))                         # the sleeve root, behind the chair back, in the chair frame
    REST = Vector((-.24, .05, .652))                        # the wrist at rest, in the chair frame
    IDX = Vector((.03, -.18, -.008))                        # the bottom of the index finger tip, from the wrist, in the hand frame

    def __init__(self, lines, key="terminal"):
        super().__init__(lines, key=key)
        global SKIN, CLOTH
        SKIN = mat("b14e skin", hexc("#D9A07E"), 0, .55, .1); CLOTH = mat("b14e sleeve", hexc("#3A4A66"), 0, .8)
        D = bpy.data; e = self.e; d = self.d
        # the wooden mitten and its rod go away
        for o in list(self.arm.children_recursive) + [self.arm]: D.objects.remove(o)
        # a deeper desk (front edge -0.92, back edge -0.30); terminal back by 0.10; keyboard and keys forward by 0.07
        for o in list(e.children):
            n = o.name.split(".")[0]
            if n == "desk top": o.location.y = -.61; o.scale.y = .62 / .40
            elif n == "desk leg": o.location.y = -.88 if o.location.y < d.y else -.34
            elif n in ("terminal base", "terminal screen"): o.location.y += .10
            elif n == "keyboard" or n.startswith("key cap"): o.location.y -= .07
        self.key_p = Vector((self.key2.location.x, self.key2.location.y, 0))
        self.key_top = self.key2z + .01                      # the key cap is 0.01 high from its base
        # the chair
        self.cp.location = self.CH; self.cp.rotation_euler = (0, 0, math.pi); self.chair0 = self.cp.location.copy()
        cp = self.cp
        box("chair arm", .055, .29, .03, cp, G._m()["wood"], (-.24, -.12, self.ARM_Z - .03), .005)
        box("chair arm post", .03, .03, .13, cp, G._m()["walnut"], (-.24, .14, .46), .004)
        box("chair arm front post", .03, .03, .13, cp, G._m()["walnut"], (-.24, -.09, .46), .004)
        # the hand: palm, wrist, four fingers (two bones each), thumb (two bones); the frame is the wrist, fingers along -y, palm down
        self.hand = empty("human hand", cp)
        h = self.hand
        ball("wrist", .02, h, SKIN, (0, 0, 0))
        box("palm", .08, .09, .024, h, SKIN, (0, -.09, -.012), .008).rotation_euler = (0, 0, 0)
        self.fing = []
        for x in (.03, .01, -.01, -.03):
            k = empty("knuckle", h); k.location = (x, -.09, 0)
            ball("knuckle ball", .0085, k, SKIN, (0, 0, 0))
            box("finger bone a", .016, .05, .015, k, SKIN, (0, -.05, -.0075), .004)
            j = empty("finger joint", k); j.location = (0, -.05, 0)
            ball("joint ball", .0078, j, SKIN, (0, 0, 0))
            box("finger bone b", .015, .04, .014, j, SKIN, (0, -.04, -.007), .004)
            ball("finger tip", .008, j, SKIN, (0, -.04, 0))
            self.fing.append((k, j))
        t0 = empty("thumb root", h); t0.location = (.04, -.03, -.004); t0.rotation_euler = (0, 0, math.radians(42))
        ball("thumb base", .0095, t0, SKIN, (0, 0, 0))
        box("thumb bone a", .018, .035, .016, t0, SKIN, (0, -.0175, -.008), .004)
        t1 = empty("thumb joint", t0); t1.location = (0, -.035, 0)
        ball("thumb joint ball", .0085, t1, SKIN, (0, 0, 0))
        box("thumb bone b", .016, .03, .014, t1, SKIN, (0, -.03, -.007), .004)
        ball("thumb tip", .0085, t1, SKIN, (0, -.03, 0))
        # the forearm (skin, short) and the sleeve: unit lathes along z, scaled to length by .touch()
        self.fore = empty("forearm", cp); self.sleeve = empty("sleeve", cp)
        lathe("forearm skin", [(1e-4, 0), (.02, 0), (.02, 1), (1e-4, 1)], self.fore, [SKIN], (0, 0, 0), n=16)
        lathe("sleeve cloth", [(1e-4, 0), (.03, 0), (.03, 1), (.0001, 1)], self.sleeve, [CLOTH], (0, 0, 0), n=24)
        ball("sleeve end", .03, self.sleeve, CLOTH, (0, 0, 0))
        self.touch(0.0)

    @staticmethod
    def _rz(a, v):
        c, s = math.cos(a), math.sin(a); return Vector((c * v.x - s * v.y, s * v.x + c * v.y, v.z))

    def _local(self, p):
        """A world point in the chair frame at its rest pose (the chair faces +y)."""
        v = p - self.CH; return Vector((-v.x, -v.y, v.z))

    def touch(self, t):
        """The hand at time t: rest on the chair arm; rise and glide over key 2 (3.5 to 3.95); press (4.0 to 4.3); lift (4.3 to 4.55); back to rest (4.55 to 5.1)."""
        a = sm(seg(t, 3.5, 3.95)); b = seg(t, 4.0, 4.3); c = sm(seg(t, 4.55, 5.1))
        near = a * (1 - c)                                   # 0 at rest, 1 over the key
        press = bump(b) if 0 < b < 1 else 0.0
        kp = self._local(Vector((self.key_p.x, self.key_p.y, 0)))
        yaw = math.atan2(kp.x - self.REST.x, -(kp.y - self.REST.y)) * near
        hov = (1 - sm(seg(t, 3.9, 4.0))) if t < 4.15 else sm(seg(t, 4.3, 4.45))
        tip_z = self.key_top - .008 * press + .004 + .055 * hov * near
        tip = Vector((kp.x, kp.y, tip_z))
        # the wrist for the yaw that points the index at the key
        w_key = tip - self._rz(yaw, self.IDX * self.HS)
        w_key.z = tip_z + .008 * self.HS
        w = self.REST.lerp(w_key, near); w.z += .07 * bump(a) * (1 - c) + .06 * bump(c)
        self.hand.location = w; self.hand.rotation_euler = (0, 0, yaw); self.hand.scale = (self.HS,) * 3
        for i, (k, j) in enumerate(self.fing):
            curl = -.30 - .06 * i if i else .0 + .10 * press        # the index points; the other fingers lift a little
            k.rotation_euler = (curl * near + .12 * (1 - near) * (i > 0), 0, 0); j.rotation_euler = (curl * .8 * near + .1 * (1 - near), 0, 0)
        # the keys: key 2 goes down with the finger
        self.key2.location.z = self.key2z - .008 * press
        # the skin forearm and the sleeve run from the wrist to the root
        e1 = w + (self.ROOT - w).normalized() * .07
        for o, p0, p1 in ((self.fore, w, e1), (self.sleeve, e1, self.ROOT)):
            v = p1 - p0; o.location = p0; o.rotation_euler = v.to_track_quat("Z", "Y").to_euler(); o.scale = (1, 1, v.length)

    def press(self, u): pass                                  # the base class pressed with the wooden hand: .touch(t) does it now

    def turn_away(self, u):
        """The chair turns by 120 degrees about its own axis and slides away from the desk (sm)."""
        k = sm(u); self.cp.rotation_euler = (0, 0, math.pi + math.radians(120) * k); self.cp.location = self.chair0 + Vector((.25 * k, -.30 * k, 0))


def _row():
    K = (12, 24, 5.2, (1.2, -.5, .8), 36)
    keys = [(0, KW), (.3, KW), (1.0, K), (7.5, K), (8.0, KV), (9.0, KV), (9.8, KW), (LEN, KW)]
    return make_row(ID, "The console bot", LEN, keys,
                    caps=[(.4, "This bot was empty. It showed its cards on a terminal.", 3.7), (4.0, "A person typed a number. The doll played that card.", 7.3)],
                    plates=[(1.2, "terminal", "your turn: " + fx("BF214.keys", "1 to 5")), (4.3, "tube", "a person"),
                            (8.2, "crate", "a test tool for the developer. Dropped " + fx("BF214.dropped", "16 July 2026"))],
                    sounds=[(.4, "hollow knock"), (4.0, "key press"), (8.7, "lid close")])


if not has_row(ID): ROW = _row()


def build(k):
    global kit, R, S, toy, tube, sc
    kit = k
    word, date = (getattr(kit.s, "tables", {}).get("board") or ("console", fx("BF214.date", "5 January 2026")))
    R = Run(kit, ID, seats=3, word=word, date=date, ruler_n=3); S = R.S
    S.crate.lsize = .08; S.crate.plate_at = (0, -.60, .80); S.crate.tilt = .35
    G.mark_hole(S.doll); G.set_hand(S, HAND)
    toy = HumanConsole([f"{i + 1}  {c}" for i, c in enumerate(HAND)], key="terminal")
    toy.plate_at = (toy.d.x, toy.d.y - .35, 1.12); toy.lsize = .05
    tube = Actor("tube", (1.97, -.62, .62), lsize=.05, plate_at=(0, -.12, .12))
    sc = [G.card_at("played card", "KS")]


def _turn(o, k, t):
    """A grey doll turns by k (0 to 1) from facing the table to facing the desk."""
    p = o.loc; c = -p; d = Vector((DESK[0], DESK[1], 0)) - p
    ang = lambda v: math.atan2(v.x, -v.y)
    dy = (ang(d) - ang(c) + math.pi) % (2 * math.pi) - math.pi
    r = o.e.rotation_euler; o.put(rot=(0, 0, r.z + dy * k))


def pose(t):
    k = R.begin(t, ruler=t >= 7.0)
    S.aim((1.6, -.6, .5), seg(t, 1.0, 1.6) * (1 - seg(t, 7.2, 7.8)))
    u_end = seg(t, T_END, T_END + .8)
    sink = sm(u_end)
    toy.put(Vector((0, 0, -1.7 * sink)), show=k > 1e-3 and u_end < 1)
    tube.put(Vector((1.97, -.62, .62 - 1.7 * sink)), show=k > 1e-3 and u_end < 1)
    gone = R.finish(t, T_END, "crate", None)
    # the empty doll: the top opens and tilts back from the waist
    op = sm(seg(t, T_OPEN, T_OPEN + .5)) * (1 - sm(seg(t, T_CLOSE, T_CLOSE + .3)))
    top = S.doll.top; top.location = (0, .0 + .12 * op, .30 * op); top.rotation_euler = (-.45 * op, 0, 0)
    # the terminal lines, one each .15 s
    for i in range(5):
        toy.line(i, t >= T_LINES + T_GAP * i)
    toy.touch(t)
    toy.bl.scale = (1.8, 1.8, 1.8)
    toy.ball(seg(t, T_BALL, T_CLOSE))
    toy.turn_away(seg(t, T_CHAIR, T_CHAIR + .6))
    if k > 1e-3 and not gone:
        for i in range(5):
            if i == PICK: R.lift_card(i, t, 1e9, T_PLAY, (0, -.30, S.table.top_z))
            else: R.lift_card(i, t, 1e9, 1e9, (0, 0, 0))
    for i, o in enumerate(S.opponents):
        _turn(o, sm(seg(t, T_TURN, T_TURN + .5)) * (1 - sm(seg(t, T_END, T_END + .5))), t)
