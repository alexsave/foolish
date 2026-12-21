"""B08 Twins (STORYBOARD_BOTS.md 1092-1115).

A new decision: two jacks, one jack, the queen of spades (the real twins of BF75.twins_move). Old stands sink, new rise, horses go back,
worlds swap (B07 worlds shrink, B08 grow, one by one). In the quiet race the twins place the same in every world (their result marbles
lie side by side in one cup), horses 1 and 2 move in step, a gold bar joins them. A pie disc grows 35% to 53%. The ribbon "rank order"
lights under 1, the cream flag rises on stand 1. B07's end state is the first frame."""
import math

from mathutils import Vector

ID = "B08"
HANDS = [["JC", "JS"], ["JC"], ["QS"]]
RACK = ["JC", "JS", "QS", "10D", "10H", "7H"]
B07_HANDS = [["9C"], ["9C", "9H"], ["JS"]]
B07_RACK = ["9C", "9H", "JS", "7D", "QD", "AS"]
PIE_R, PIE_N = .30, 72
OUT = (24.8, 25.3)                       # the props of this scene leave before the border, so that B09 starts on the bare stage
RIBBON = Vector((-2.95, -.36, 0))       # on the floor in front of the quiet stands, clear of the small doll plinth and the track legs
ICONS = Vector((-2.20, -.40, 0))


def build(k):
    global kit, st, F, signs, M, TABLE, T07, P07, pie, pie_face, wedges, ribbon, glow, icons, LO, HI
    kit = k
    kit.k0 = None
    from kit import cards, fusion as F_
    from kit.mats import BRASS, INK, WOOD, hexc, mat
    F = F_; M = kit.s.marks; TABLE = kit.s.tables["quiet"]
    b07 = kit.story.scene("B07"); T07 = b07.tables["quiet"]
    P07 = sorted([p for p in b07.plates if p.obj.startswith("quiet_plate")], key=lambda p: p.obj)
    LO, HI = kit.facts.F["BF54.lo"].value / 100, kit.facts.F["BF54.hi"].value / 100
    st = F.stage(kit, deals=("B07", "B08"))
    st.make_stands("B07", B07_HANDS); st.make_stands("B08", HANDS)
    if hasattr(st.moscow, "rack"): st.moscow.rack.hand(B07_RACK); st.moscow.rack.hand(RACK)
    s1 = st.stands["B08"]["quiet"]
    kit.name("stand1", s1[0].e); kit.name("stand2", s1[1].e); kit.name("quiet_flag", s1[0].pole); kit.name("bar", st.quiet.tie)
    pie = kit.empty("pie", kit.RIG); kit.name("pie", pie); pie.location = (-.10, -.85, 0)             # clear of the noisy start in the close key
    kit.lathe("pie foot", [(.10, 0), (.10, .02), (.03, .04), (.015, .06), (.015, .19), (1e-4, .19)], pie, [BRASS], n=24)
    face = kit.empty("pie face", pie); face.location = (0, 0, .50); pie_face = face
    kit.lathe("pie disc", [(1e-4, -.012), (PIE_R, -.012), (PIE_R + .012, 0), (PIE_R, .012), (1e-4, .012)], face, [BRASS], n=72).rotation_euler = (math.pi / 2, 0, 0)
    cm = mat("pie cream", hexc("#F3E2BD"), 0, .45, .6); wedges = []
    for j in range(PIE_N):
        a0, a1 = math.tau * j / PIE_N, math.tau * (j + 1) / PIE_N
        me = kit.mesh.D.meshes.new(f"pie wedge {j}")
        P = [(0, 0)] + [(math.sin(a0 + (a1 - a0) * q / 2) * (PIE_R - .03), math.cos(a0 + (a1 - a0) * q / 2) * (PIE_R - .03)) for q in range(3)]
        me.from_pydata([(x, -.014, z) for x, z in P] + [(x, -.018, z) for x, z in P], [], [(0, 3, 2, 1), (4, 5, 6, 7), (1, 2, 6, 5), (2, 3, 7, 6)])
        wedges.append(kit.hidden(kit.mesh.obj(f"pie wedge {j}", me, face, [cm])))
    for f in (LO, HI):
        m = kit.empty(f"pie mark {f}", face); m.rotation_euler = (0, math.tau * f, 0)
        kit.box(f"pie mark bar {f}", .012, .012, .07, m, INK, (0, -.02, PIE_R - .06), .002)
    ribbon = kit.empty("ribbon", kit.RIG); kit.name("ribbon", ribbon); ribbon.location = RIBBON
    kit.box("ribbon strip", 1.0, .08, .006, ribbon, mat("ribbon cream", hexc("#F3E2BD"), 0, .6, .2), (0, 0, .003), .002)
    gm = mat("ribbon glow", hexc("#FFD27A"), 0, .4, 0, emit=hexc("#FFB840"), es=0.0); glow = kit.mats.dial(gm, "Emission Strength")
    kit.box("ribbon light", .26, .072, .002, ribbon, gm, (-.33, 0, .0095), 0)
    for j, x in enumerate((-.33, 0, .33)): kit.text(str(j + 1), .06, ribbon, INK, (x, 0, .0125), rot=(0, 0, 0), depth=.002)
    icons = kit.empty("rank icons", kit.RIG); icons.location = ICONS
    kit.lathe("icons post", [(.05, 0), (.05, .015), (.01, .03), (.01, .26), (1e-4, .26)], icons, [BRASS], n=16)
    plate = kit.empty("icons plate", icons); plate.location = (0, 0, .34)
    kit.box("icons board", .36, .02, .17, plate, WOOD, (0, .01, -.085), .006)
    for j, c in enumerate(("6C", "8D", "TH", "QS", "AD")):
        o = kit.mesh.obj(f"icons fan {j}", cards.small(c, .05, .07, .002), plate, loc=(-.08 + (j - 2) * .016, -.004 - j * .001, -.005)); o.rotation_euler = (math.pi / 2, (j - 2) * .25, 0)
    kit.mesh.obj("icons low", cards.small("6D", .05, .07, .002), plate, loc=(.10, -.004, -.005)).rotation_euler = (math.pi / 2, 0, 0)
    kit.hidden(icons)
    q = st.quiet
    signs = F.plate_signs(kit, {"stand1": q.gate(0) + Vector((.45, .1, .42)), "stand2": q.gate(1) + Vector((.45, .05, .32)),
                                "bar": q.at + Vector((0, .35, .30)), "ribbon": RIBBON + Vector((0, -.22, .07)),
                                "quiet_flag": q.gate(0) + Vector((.5, .12, .5))}, size=.16, sizes={"ribbon": .13, "quiet_flag": .14})


def pose(t):
    sm, seg = kit.sm, kit.seg
    kit.stage(t, show=False, past=False, light=dict(color=(1, .42, .2)))
    st.pose(t, quiet=1.0, noisy=.7, deal="B08", small=True)
    st.small.put((*F.SMALL_AT, 0), -10, t)          # as B07 leaves it
    out = 1 - sm(seg(t, *OUT))
    kit.vis(st.board, False)
    d = st.moscow
    if hasattr(d, "rack"):
        turn = seg(t, .1, .5); d.rack.hand(B07_RACK if turn < 1 else RACK); d.rack.face(1 - turn if turn < 1 else seg(t, .5, .9))
    g = .8 / 12
    for i in range(12):
        a = M["deal"] + i * g
        kit.grow(st.deals["B07"][i].e, 1 - sm(seg(t, a, a + .15))); kit.grow(st.deals["B08"][i].e, kit.outb(seg(t, a + .15, a + .35)))
    sink = sm(seg(t, M["stands"] - .3, M["stands"]))
    for kind, tr in (("quiet", st.quiet), ("noisy", st.noisy)):
        for l, s in enumerate(st.stands["B07"][kind]): s.put(tr.gate(l) + Vector((0, 0, -.12 * sink)), show=sink < 1)
        r = sm(seg(t, M["stands"], M["stands"] + .3))
        for l, s in enumerate(st.stands["B08"][kind]): s.put(tr.gate(l) + Vector((0, 0, -.12 * (1 - r))), show=r > 0)
    st.stands["B07"]["quiet"][0].flag("#F3E2BD", 1.0)
    back = sm(seg(t, .2, .6))
    if t < M["race"]:
        st.cur = "B07"          # B07's results stay in the cups until its worlds go
        for i in range(12):
            a = M["deal"] + i * g; st.result(i, T07[i], 1 - sm(seg(t, a, a + .15)))
        st.cur = "B08"
        end = [sum(r[l] for r in F.steps(T07)) for l in range(3)]
        st.quiet.run([e * (1 - back) for e in end], t, moving=range(3) if 0 < back < 1 else ())
        st.quiet.finish([p.text for p in P07], 1 - seg(t, .2, .45))
    else:
        txt = F.plate_texts(kit, "quiet")[0]
        st.race(st.quiet, TABLE, M["race"], M["race_dt"], t, texts=txt)
        if t > OUT[0]: st.quiet.finish(txt, out)
    j = sm(seg(t, M["join"], M["join"] + .3))
    if j > 0: st.quiet.join(0, 1, j)
    st.stands["B08"]["quiet"][0].flag("#F3E2BD", seg(t, M["flag"], M["flag"] + .3))
    u = sm(seg(t, M["pie"] - .4, M["pie"])) * out; kit.vis(pie, u > 0)
    if u > 0:
        pie.scale = (max(1e-3, u),) * 3; pie_face.rotation_euler = (0, 0, math.radians(-25) * (1 - u))
        f = (LO + (HI - LO) * sm(seg(t, M["pie"] + .6, M["pie"] + 2.4))) * (sm(seg(t, M["pie"], M["pie"] + .6)) if t < M["pie"] + .6 else 1.0)
        for jj, w in enumerate(wedges): kit.vis(w, jj < round(f * PIE_N))
    if hasattr(st.small, "tilt"): st.small.tilt(t, M["ribbon"] - .6, 10, 1.4)
    glow.default_value = 3.0 * sm(seg(t, M["ribbon"], M["ribbon"] + .3)) * out
    kit.grow(ribbon, kit.outb(seg(t, .6, 1.0)) * out)         # it comes after the border, with the new stands
    r = kit.outb(seg(t, M["ribbon"] + 3.6, M["ribbon"] + 3.9)) * out; kit.vis(icons, r > 0)
    if r > 0: icons.scale = (1, 1, max(1e-3, r))
    bar = st.quiet.horses[0].e.location.lerp(st.quiet.horses[1].e.location, .5)
    signs.show(t, where={"bar": st.quiet.at + bar + Vector((0, -.05, .26))},
               fade={"stand1": 1 - sm(seg(t, M["flag"] - .3, M["flag"])), "bar": 1 - sm(seg(t, 15.6, 15.9))})
