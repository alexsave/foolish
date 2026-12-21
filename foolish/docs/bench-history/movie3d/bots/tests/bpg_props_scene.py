"""The props of BP-G on one stage: the transformer (M19) with its bench, reader doll and gauge; the crate, the paper and the shelf with the toys (M20).
One camera a frame:
    film.py -- TEXDIR OUTDIR .../tests/bpg_props_scene.py 0 0 --frames 0,1,2,3,4,5,6
The tokens and the words here are stand-ins for the rows of story.py."""
import math
import os
import sys
from types import SimpleNamespace as NS

ID = "BPG"
ROW = NS(id=ID, title="BP-G props", k=None, t0=0, len=1.0, start=("black",), end=("black",), keys=[(0, 0, 20, 8, (0, 0, 1), 35)], texts=[], plates=[], hero=None, studs={}, hops=[], demo=[], marks={}, see=[], sounds=[])
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "long"))     # the story.py and facts.py of the long cut, until WP0 lands the rows of this film

TOKENS = ["CLS", "SEAT 2", "HAND", "9H", "7S", "QD", "KC", "AS", "10C", "TABLE", "8H", "JH", "HISTORY", "ATTACK", "6S", "COVER", "7S",
          "ATTACK", "8D", "COVER", "9D", "ATTACK", "KH", "COVER"]
MODEL = (0, .15, .70)


def build(k):
    global kit, model, bench, reader, gauge, crate, papers, spots, shelf, toys, side, clock, world, ruler
    from kit import shelf as S, timeline, transformer as T, worlds
    kit = k
    w = T.pattern(kit.nrng("B13.attention"), focus=(3, 10))
    model = T.Model(TOKENS, "9H", "50,000 parameters", w, loc=MODEL)
    bench = T.Bench(loc=MODEL)
    reader = T.Reader(loc=(2.30, -.40, 0), yaw=math.radians(-20))
    gauge = T.Gauge(loc=(2.60, -1.30, .50))
    crate = S.Crate(loc=(-3.40, -1.10, 0), stencils=["11 June 2026\nff0ff3b8", "11 October 2026: 4,573 lines"])
    papers = S.Papers(kit.rng("B13.paper"))
    spots = model.paper_spots(40)
    shelf = S.Shelf(loc=(.6, .60, 0), xs=(-2.2, -1.0, .2, 1.4, 2.6, 3.5), heights=(.45, .38, .30, .62, .62, .18))
    clock = timeline.Clock2(255, 1, (0, 0), r=.10, post=0)
    toys = [S.Grpo(["1", "2", "3", "4"]), S.Torpex("2"), S.Distilled(clock), S.Novichok(), S.Knobs(), S.Matchbox("Tiny Durak Bots")]
    side = S.SideShelf("parked", loc=(4.30, .60, 0))
    world = worlds.World(4, "bpg world"); ruler = worlds.Ruler(4, name="distilled")


def pose(t):
    i = round(t * 60)
    kit.stage(t, show=False, past=False)
    model.put(); bench.put(); reader.put()
    if i == 0:
        model.attend(1, 1); model.attend(2, 1); model.answer_glow(1, 1); model.lamps_on(1)
        kit.look(0, 22, 5.6, (0, .5, 1.5), 36)
    if i == 1:
        model.attend(1, 1); model.attend(2, 1); model.answer_glow(1, 1); model.lamps_on(1); gauge.put(); gauge.set(.404)
        kit.look(12, 24, 6.0, (1.4, -.1, 1.0), 34)
    if i == 2:
        model.attend(1, .6); model.ff_wave(1, .3, 0)
        kit.look(0, 14, 2.2, (-.6, .2, .95), 36)
    if i == 3:
        for j in range(24): model.put_token(j, (j + 4) / 30, frm=(-2.4, -1.25, -.65))
        kit.look(-12, 22, 5.6, (-.8, -.2, .6), 36)
    if i == 4:
        gone = model.vanish(.55); crate.put(); crate.lid(1); papers.show()
        for n, (part, p) in enumerate(spots):
            start = kit.Vector(MODEL) + p
            fall = kit.seg(.55, part / 5 * .7 + .1, part / 5 * .7 + .6)
            papers.sheet(n, start, crate.mouth(n, 40), gone[part], fall)
        kit.look(-10, 24, 6.4, (-1.6, -.4, .9), 34)
    if i in (5, 6):
        model.put(show=False); bench.put(show=False); reader.put(show=False)
        shelf.put(); side.put(); crate.put(); crate.stencil(0, 1); crate.stencil(1, 1)
        for n, toy in enumerate(toys): toy.put(shelf.top((-2.2, -1.0, .2, 1.4, 2.6, 3.5)[n]))
        world.put(shelf.top(-.75, .30)); ruler.put(shelf.top(.6, .30)); ruler.set(3.23)
        clock.pose(3.0, 0)
        toys[0].pose(1.2, 0); toys[1].show(1); toys[3].turn(.6); toys[4].turn(2, 1); toys[4].needle_at(0)
        for c, u in zip(shelf.cloths, (1, 1, 1, 1, .5, 0) if i == 5 else (1,) * 6): c.lift(u)
        if i == 5: kit.look(0, 20, 9.0, (.8, .6, 1.0), 36)
        else: kit.look(0, 14, 3.6, (-1.0, .6, 1.1), 36)
