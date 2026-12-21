# The long cut: how to build a scene

## Quick start

1. Copy `scenes/s00_example.py` to `scenes/s07_number.py`, set `ID = "S07"` and delete `ROW`.
2. Read `story.scene("S07")`: run `python3 story.py --scene S07`.
3. Render stills, and look at each one:

```
B=/Applications/Blender.app/Contents/MacOS/Blender
TEX=/Users/alex/Dev/foolish-bench-history-raw/movie3d/tex
OUT=/Users/alex/Dev/foolish-bench-history-raw/movie3d-long/try
$B -b --factory-startup -P film.py -- $TEX $OUT S07 0 0 --scale 50 --at 2,4,6 --force
```

4. Run `./check.sh S07`.
   `GATES="G3 G4" ./check.sh S07` runs only those gates.

To see the camera and the trips of a scene before you write it: `SCENE=S07 $B ... film.py -- $TEX $OUT $PWD/tests/previz_scene.py 0 0 --scale 40 --at 2,4,6`.
It also prints the object names that your scene must make.

A scene id can be a name outside S01 to S23: I01 is the interlude between S17 and S18.
`film.py` finds its file `scenes/i01_*.py` from the id in lower case, `SCENES="I01" ./render.sh WORKDIR` renders it, and `IDS` in `story.py` holds the film order.
`game_i01.py` holds the real game of I01, and `tools/imsg_facts/run.sh` makes its rows again from the kernel.

## The contract

- `build(kit)` runs once and makes everything.
  A pose that makes a new object, mesh, curve or material stops with an error.
- `pose(t)` sets the whole frame from `t`, the seconds from the scene start.
  Do not keep a value from one call to the next: two workers and a resumed render call the frames in any order.
- Before each pose, everything that `build()` made goes back to its state after `build()`: place, turn, scale, material dials, light, curve ends.
  Things from `hidden()`, `kit.actor()`, the cards and the sets are out of sight until the pose shows them.
- Vertices do not go back.
  A pose that shows a `swarm` must call its `set()` in the same frame.
- Times, text, plates, trips and camera keys come from `kit.s` (the row of `story.py`).
  Numbers come from `kit.facts`.
- Random values come from `kit.rng("a name")` or `kit.nrng("a name")`, in `build()`.
- Units are rig units: the doll of this scene is 2.2 high and stands at the origin, X is right, Y goes away from the camera.

## What the kit gives

| call | use |
|---|---|
| `kit.stage(t, ...)` | Call it first: rig, spiral, doll, air, light, and the unpack move at a handover. The docstring lists its options. |
| `kit.dress(k, skip)` | Puts the things of build `k` and both phones at rest. |
| `kit.handover(t)` | The fixed state at the end of a build scene. |
| `kit.trips()`, `kit.fly(card, trips, t)` | The hops of the row as flights, and the card that flies them. |
| `kit.hero()`, `kit.studs(t)`, `kit.card("7S")`, `kit.swarm(key, n)` | Cards. |
| `kit.phone("A")`: `.put()`, `.show(own, other, table, glow)` | Phones with live screens. |
| `kit.seed()`, `kit.blocks("request")`, `kit.icon("CHECK")`, `kit.figure("request")`, `kit.board(key)`, `kit.glass()` | Props. The block counts are in `facts.BLOCKS`. |
| `kit.town("postgres")`, `kit.cloud("dynamodb")`, `kit.machine("press")`, `kit.room(n)`, `kit.organ(n)` | Sets. Each set file has `MAKERS`. |
| `kit.actor(key, loc)`, `kit.name(key, obj)` | Give your own object a name of `story.OBJECTS`, so that plates, hops, camera targets and gates find it. |
| `kit.keyed(t)`, `kit.look(...)`, `kit.look_world(...)` | The camera. Without a call, the keys of the row run. |
| `kit.label(s)`, `kit.face(obj, p)` | Lettering on the stage, and a thing that turns to the camera. |
| `kit.finale(count=, orbit=, rise=)` | The stacks, the swarm and the camera ride of S22. See `tests/finale_scene.py`. |

Plates of `story.py` appear by themselves.
Call `kit.own_plates("stack")` when your scene makes them itself.

## Gates

| gate | what makes it red |
|---|---|
| G1 | The scene of a frame depends on the frames before it. |
| G2 | The camera jumps, or moves at a border; the last frame and the next first frame differ. |
| G3 | A MUST_SEE object is covered for more than 40%, or is out of the action area. |
| G4 | Text crosses text, a phone, a flying card, a label or a face. |
| G5, G7, G8 | A number without a fact, the house style, a trip that does not fly. |
| G6 | A random or clock call outside `kit/rng.py`. |

- Move the object or the camera first.
  For a fault that is right on purpose, put `WAIVE = [("G4", "phoneB", 12.0, 14.0, "the reason")]` in the scene; the gate prints it.
- `CUTS = [12.0]` permits a hard camera cut at 12.0 s.
- G1 compares the scene state bit for bit: 60 frames in order, in reverse and alone (`--digest`).
  It compares no pictures: EEVEE on Metal gives the same state a few pixels of noise, and the noise depends on the render history.
  `tests/digest_test.py` proves that each kind of value that changes a picture is in the digest.
- `tests/gates.sh` proves each gate with a bad layout.
  Run it after a change in `kit/gates.py` or `check.sh`.

## Who owns what

- Your package owns its scene files and the set files that section 9 of `../STORYBOARD.md` gives it.
- The other kit files are shared.
  Ask the dispatcher for a change in them, and make a one-off thing in your scene.
- A change in `kit/town.py`, `cloud.py` or `machine.py` changes the handovers of each scene that uses it: run `GATES=G2 ./check.sh` on the neighbours.

## Render and join

```
./render.sh WORKDIR --preset prelim         # review cut: 960x540, 30 frames a second, about an hour
./grade.sh WORKDIR OUT.mp4 2
./render.sh WORKDIR2 --preset fast          # final (--preset full: 12 samples, about 3 times the hours)
./grade.sh WORKDIR2 OUT.mp4
```

- `SCENES="S05 S07"` before either command limits it to those scenes.
- A stopped render continues: run the same command again.
- Delete the frames of a scene after you change it, or give `--force`.
  The driver warns when a finished frame is older than the scene file; it cannot see a change in the kit.
- Use one WORKDIR for one size and step.
