"""B14c Champion and Ultimate Champion (STORYBOARD_BOTS.md "B14c", BP-G1b).
Each was a fixed set of rules whose switches and chances came from a tournament of rule variants (BF212).
A grid of 1,024 tiles plays a tournament in four waves until one tile stays lit; it flies to the switch board and the ten switches snap to its
pattern. An attack lands, a marker runs down the board (switch 3 lights, dial 7 spins and stops in its red part), the front doll (medal) plays
a low card and waits; the back doll (crown) steps forward and the ten dials turn to new chances. The place ruler shows both dolls under the line
"search". The two dolls and the board slide to the research shelf.
Times come from story.py (s.marks of B14c)."""
import math

from mathutils import Vector

from kit import shelf, state
from kit import trial_g1 as G
from kit.actor import Actor
from kit.ease import lerp, outb, seg, sm
from kit.mesh import ball, box
from kit.transformer import Reader

ID = "B14c"
LEN = 10.0
BOARD = ("champion", "July 2025")
M = dict(waves=.4, wave_gap=.6, fly=2.8, snap=3.2, snap_gap=.05, attack=4.2, marker=4.4, switch=4.6, dial=5.0, play=5.6, crown=6.4, redial=6.6,
         ruler=7.6, slide=8.4)
LABELS = ["lead", "trumps", "save trumps", "low first", "ties", "split", "stop", "dump", "hold", "last"]      # one word under each switch
CHANCE = [.35, .50, .20, .60, .45, .25, .30, .70, .40, .55]                  # the red part of each dial (a share of the circle)
CHANCE2 = [.55, .30, .65, .25, .50, .70, .45, .20, .60, .35]                 # the dials after the back doll steps forward
UP = [1, 0, 1, 1, 0, 0, 1, 0, 1, 0]                                           # the switch pattern of the winning tile
GRID_AT = (.40, 2.50, .01)
CROWN_AT = Vector((-.95, -.85, 0)); STEP = Vector((.15, .15, 0))
ATK = Vector((.12, .12, 0))
KB = (10, 24, 4.6, (1.2, -0.5, 0.8), 38)


def _row():
    keys = [G.key(0, shelf.KW), G.key(1.4, shelf.KW), G.key(2.6, shelf.KT(Vector((1.6, -.4, 1.0)))), G.key(4.0, shelf.KT(Vector((1.6, -.4, 1.0)))), G.key(4.4, KB),
            G.key(7.5, KB), G.key(8.0, shelf.KV), G.key(8.5, shelf.KV), G.key(9.1, shelf.KW), G.key(LEN, shelf.KW)]
    return G.standin(ID, "Champion", LEN, keys,
                     [("TITLE", .4, LEN, "Champion"), ("CAP", .4, 4.6, "1,024 sets of rules played a tournament. The best became a bot."),
                      ("CAP", 4.9, 8.8, "Its play was a list of switches and chances. It never searched.")],
                     [(4.6, "switch", "save trumps"), (7.6, "ruler", "search"), (8.4, "side_shelf", "fixed rules. Search passed them.")],
                     [(2.0, "tile_grid"), (6.0, "switch_board"), (9.0, "side_shelf")], tables=dict(toy="switch_board", end="shelf", board=BOARD))


ROW = G.row_for(ID, _row)


def build(k):
    global kit, S, dl, board, grid, crown, tile, marker, atk, ruler_a, bead2
    kit = k
    word, date = (getattr(kit.s, "tables", {}).get("board") or BOARD)
    S = shelf.stage(kit, ID, seats=4, word=word, date=date, mark=None)
    state.name("side_shelf", S.shelf); state.ACTORS["side_shelf"] = S.shelf
    G.mark_medal(S.doll)
    crown = Reader("crown_doll", tuple(CROWN_AT), 0.0, glasses=False, pawn=True); G.mark_crown(crown)
    board = G.SwitchBoard(LABELS, CHANCE)
    state.name("switch", board.lamps[2]); dl = Actor("dial", board.at(6, -.17), centre=(0, 0, 0), lsize=.05, plate_at=(0, -.10, .10))      # a static mark for the plate (the pointer spins)
    ball("dial mark", .006, dl.e, G._m()["glow"], (0, -.03, 0))
    grid = G.Grid(GRID_AT); state.name("tile_grid", grid.e)
    tile = state.hidden(box("winning tile", .04, .04, .004, G.RIG, G._m()["lit"], (0, 0, 0), 0))
    marker = state.hidden(ball("marker", .02, G.RIG, G._m()["glow"], (0, 0, 0)))
    atk = G.card_at("attack", "9S")
    ruler_a = Actor("ruler", shelf.RULER_AT, centre=(0, 0, .6), lsize=.07, plate_at=(0, -.2, 1.6))
    bead2 = ball("ruler bead 2", .035, S.ruler.e, G.GOLD, (.075, 0, S.ruler.z(3.7)))


def pose(t):
    kit.stage(t, show=False, past=False, **kit.world.air_kw("grey-blue", t))
    S.put(t, ruler=False, doll=False)
    top = S.table.top_z
    u = G.arrive(S, t)
    cu = u
    # the back doll steps forward (0.4 s) at the crown beat
    st = sm(seg(t, M["crown"] - .4, M["crown"]))
    cp = CROWN_AT + STEP * st
    if cu > 1e-3 and t < M["slide"]: crown.put(cp, s=max(cu, 1e-3))
    board.put(s=max(1e-3, outb(seg(t, .2, .7))), show=t < M["slide"] and u > 1e-3)
    dl.put(show=M["dial"] <= t < M["redial"])
    S.aim(board.centre, sm(seg(t, .3, 1.0)) * (1 - sm(seg(t, M["slide"] + .4, M["slide"] + 1.0))))
    # the tournament: the grid, four waves, the winner flies to the board
    on = .3 < t < M["fly"] + .4
    state.vis(grid.e, on)
    grid.show(t, M["waves"])
    fu = seg(t, M["fly"], M["fly"] + .4); win = grid.win_point(); dst = board.at(4, .12)
    state.vis(tile, 0 < fu < 1 or (t >= M["fly"] and t < M["snap"] and fu > 0))
    p = win.lerp(dst, sm(fu)) + Vector((0, 0, .6 * 4 * sm(fu) * (1 - sm(fu))))
    tile.location = p; tile.rotation_euler = (math.radians(-15) * sm(fu), 0, 0)
    state.vis(tile, M["fly"] <= t < M["snap"])
    # the ten switches snap, 0.05 s apart; the dials turn at the redial beat
    for k_ in range(10):
        board.flip(k_, seg(t, M["snap"] + M["snap_gap"] * k_, M["snap"] + M["snap_gap"] * k_ + .15) if UP[k_] else 0.0)
    for k_ in range(10):
        x = CHANCE[k_] * .5
        if k_ == 6 and t >= M["dial"]: x += (1 - sm(seg(t, M["dial"], M["dial"] + .8))) * 2.5          # the pointer spins and stops in the red part
        board.dial(k_, lerp(x, CHANCE2[k_] * .5, sm(seg(t, M["redial"], M["redial"] + .6))))
        board.lamp(k_, k_ == 2 and M["switch"] <= t < M["redial"])
    # the marker runs down the board (0.8 s)
    mu = seg(t, M["marker"], M["marker"] + .8)
    a_, b_, c_ = board.at(0, .12), board.at(2, .12), board.at(6, -.17)
    mp = a_.lerp(b_, sm(seg(mu, 0, .5))).lerp(c_, sm(seg(mu, .5, 1)))
    marker.location = mp; state.vis(marker, M["marker"] < t < M["dial"] + .9)
    # the attack: a grey doll's card lands; the front doll plays a low card on it
    op = S.opponents[0]; ap = Vector((ATK.x, ATK.y, top + G.GAP + .003))
    ac = op.loc + Vector((0, 0, .75))
    state.vis(atk, t >= M["attack"])
    if t >= M["attack"]: G.fly(atk, t, M["attack"], .4, ac, ap, (0, 0, 0), G.flat(0), h=.3)
    for i in range(5): S.rack.pose_card(i, t, 1e9, (0, 0, 0)) if (u < 1 or i != 1 or t >= M["slide"]) else S.rack.pose_card(i, t, M["play"], Vector((ATK.x, ATK.y, top)), 1)
    # the ruler: the two dolls under the line "search"
    ru = M["ruler"] <= t < M["slide"] + .5
    S.ruler.put(Vector(shelf.RULER_AT), show=ru)
    if ru: S.ruler.set(3.2, 1.0); S.ruler.value.data.body = ""
    state.vis(bead2, ru); ruler_a.put(show=ru)
    # the end: the doll, the back doll and the board slide to the research shelf (0.7 s)
    uu = sm(seg(t, M["slide"], M["slide"] + .7)); sh = S.shelf.top()
    s_ = lerp(1, .5, uu)
    if t >= M["slide"]:
        for r in S.rack.cards: kit.vis(r, False)
        kit.vis(atk, False)
        S.rack.put(s=1e-3)
        S.doll.put(Vector((0, -shelf.SEAT_R, 0)).lerp(sh + Vector((.10, 0, 0)), uu), s=s_)
        crown.put((CROWN_AT + STEP).lerp(sh + Vector((-.35, 0, 0)), uu), s=s_)
        board.put(board.loc.lerp(sh + Vector((.46, 0, .004)), uu), s=lerp(1, .4, uu))
        S.rack.put(s=1e-3)
