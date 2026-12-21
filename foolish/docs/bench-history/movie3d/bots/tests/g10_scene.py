"""Gate G10 (no z-fighting) on the toys of kit/worlds.py, and the layouts that it must reject or pass. BAD=none, plane, near, ring, grow, rest.
    none:  a stand, a toy world table, the ruler and a card laid with kit.cards.lay on a block: G10 is green.
    plane: two blocks of one height that overlap: their tops share a plane.
    near:  a card 0.0005 over the block: a flat object within 0.001 of the surface under it.
    ring:  a gold ring .003 over the block round a post whose top is in the hole of the ring, at the height of the ring: G10 is green
           (it looks under a flat object only where the object is).
    grow:  a second block whose top is in the plane of the first, at a scale of .2 and growing; it moves away at .45: G10 is green (GROW).
    rest:  the same block at rest at a scale of .2 until .5 s: its top and the top of the first block share a plane (red).
    film.py -- TEXDIR OUTDIR .../tests/g10_scene.py 0 0 --gates G10"""
import os
import sys
import types
from types import SimpleNamespace as NS

# The toys need no row of story.py, and story.py changes while WP0 writes it: this test brings an empty module in its place.
sys.modules["story"] = types.ModuleType("story"); sys.modules["story"].SCENES = []
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "long"))

BAD = os.environ.get("BAD", "none")
ID = "G10_" + BAD.upper()
ROW = NS(id=ID, title="", k=None, t0=0, len=1.0, start=("black",), end=("black",), keys=[(0, 0, 20, 8, (0, 0, 1), 35)], texts=[], plates=[], hero=None, studs={}, hops=[], demo=[], marks={}, see=[], sounds=[])


def build(k):
    global kit, table, stand, ruler, world, card
    kit = k
    from kit import cards, mats, worlds
    from kit.mesh import box, empty, obj
    root = empty("g10 root")
    table = box("g10 block", .6, .4, .1, root, mats.WOOD, (0, 0, 0), .006)
    card = obj("g10 card", cards.small("AH"), root)
    if BAD == "near": card.location.z = cards.top(table) + .0005 + .003      # the card mesh is .006 thick: its lowest point is .003 under its origin
    else: cards.lay(card, table)
    if BAD == "plane": box("g10 block 2", .3, .3, .1, root, mats.DARKG, (.25, .1, 0), .006)
    global grower; grower = None
    if BAD == "ring":
        from kit.mesh import ring
        from kit.citydolls import cyl
        ring("g10 ring", .08, .004, root, mats.GOLD, (-.19, 0, .1 + .003 + .004), n=48)
        cyl("g10 post", .03, .057, root, mats.DARKG, (-.19, 0, .05), 16)        # it stands in the block; its top is at the height of the ring
    if BAD in ("grow", "rest"):
        grower = empty("g10 grower", root); box("g10 block 2", .3, .3, .1, grower, mats.DARKG, (0, 0, -.1), .006)     # its origin is its top
    stand = worlds.Stand(1, ["AH", "KS"]); world = worlds.World(4, "g10 world", [["AH", "KS", "QD", None]] * 4); ruler = worlds.Ruler(4, "g10 ruler", "mean place")


def pose(t):
    kit.stage(t, show=False, past=False)
    stand.put((-.6, -.5, 0)); world.put((.7, .2, 0), 0, 1.6); world.deal(1.0); ruler.put((1.5, -.2, 0)); ruler.set(2.1)
    if grower is not None:
        s = (.2 + .8 * t) if BAD == "grow" else (.2 if t < .5 else 1.0)
        grower.scale = (s, s, s); grower.location = (.15 if s < .45 else 1.2, .1, .1)      # away before it passes GROW of its largest scale
    kit.look(0, 26, 3.2, (.2, 0, .2), 35)
