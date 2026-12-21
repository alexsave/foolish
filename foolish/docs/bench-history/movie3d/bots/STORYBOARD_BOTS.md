# Storyboard: "Eight dolls on the road to Moscow" (the city bots film)

This file is the plot and the storyboard of a new 3D film about the city bots of foolish.
It uses the conventions of sections 4 and 6 of `../STORYBOARD.md` and the kit of `../long/`.
A builder agent with Blender 5.2 builds each scene from its section, from "Conventions" (section 4) and from "Model sheets" (section 5).
The writer of this file built nothing and rendered nothing.

All facts were read in the repository at commit `9883e25e` (20 December 2026).
Paths start at the repository root.
`C` is `foolish/c`, `L` is `foolish/docs/bench-history/movie3d/long`, `B` is `foolish/docs/bench-history/movie3d/bots`.

## 1. Summary

### 1.1 The story in six sentences

Eight painted dolls stand on a road to Moscow, and each doll is one bot of the card game Durak.
The first dolls play with dice and with a rulebook, and the next dolls deal many possible tables and play each one to the end.
Three repairs made that idea strong: a notebook of what each seat showed, a rule that keeps the cheap card, and an exact solver for the end of a game.
The Moscow doll, fusion, runs the race two times on one set of tables and changes its pick only when a measuring stick says that the second race found something.
For a year the game only looked consistent: paper locks, five separate writes and pushes with no order held it together, and they broke.
Then one version number, one C kernel and one journal made it consistent by construction, and the same work made the bots small and fast.

### 1.2 Quick reference

| item | value |
|---|---|
| length | 9:40 (580 s) |
| frame | 1920 x 1080, 60 frames a second, 34,800 frames |
| scenes | 20: B01 to B20 in 7 acts; each scene renders alone |
| explanation | on-screen text only: captions, plates on objects, numbers |
| sound | `score.py` cues: one city motif for each doll, one sound for each mechanism |
| new code | folder `B` (a copy of `L`, section 9) |
| work packages | 14 (section 10) |
| render estimate | about 23 min for a rough cut with `fast/race.sh` (78 ms a frame, 30 frames a second); about 4.6 h final with `--preset fast` (480 ms a frame) |

The render rates come from `../README.md`, table "Rendering".

### 1.3 Scene list

| id | t0 | len s | act | title | model | package |
|---|---|---|---|---|---|---|
| B01 | 0:00 | 34 | I | The road to Moscow | Opus | BP-B |
| B02 | 0:34 | 24 | II | Dice and a rulebook | Sonnet | BP-C |
| B03 | 0:58 | 30 | II | Many worlds | Opus | BP-C |
| B04 | 1:28 | 30 | II | The notebook | Opus | BP-D |
| B05 | 1:58 | 28 | II | The cheap card | Opus | BP-D |
| B06 | 2:26 | 22 | II | The exact end | Sonnet | BP-D |
| B07 | 2:48 | 30 | III | One set of worlds, two races | Opus | BP-E |
| B08 | 3:18 | 26 | III | Twins | Opus | BP-E |
| B09 | 3:44 | 26 | III | The coin flip | Opus | BP-E |
| B10 | 4:10 | 42 | III | The pin and the measuring stick | Opus | BP-F |
| B11 | 4:52 | 22 | III | One real decision | Opus | BP-F |
| B12 | 5:14 | 20 | III | Measured, and live | Sonnet | BP-F |
| B13 | 5:34 | 28 | IV | The transformer | Opus | BP-G |
| B14 | 6:02 | 28 | IV | Six more that left | Sonnet | BP-G |
| B15 | 6:30 | 34 | V | It looked consistent | Opus | BP-H |
| B16 | 7:04 | 30 | V | What each screen saw | Opus | BP-H |
| B17 | 7:34 | 34 | V | One number, one kernel | Opus | BP-I |
| B18 | 8:08 | 30 | V | The proof | Opus | BP-I |
| B19 | 8:38 | 44 | VI | Smaller and faster | Opus | BP-J |
| B20 | 9:22 | 18 | VII | The ladder again | Sonnet | BP-B |

### 1.4 The cast

| doll | bot key | tier | km to Moscow | role in the film |
|---|---|---|---|---|
| Miami | `random` | 1 | 9,600 | rolls dice |
| New York | `handwritten` | 3 | 7,500 | reads a rulebook |
| Seoul | `robusta` | 5 | 6,600 | the first doll that deals possible worlds |
| Madrid | `firecracker` | 6 | 3,440 | the same idea with another play-out rule |
| Vienna | `blackpowder` | 8 | 1,660 | keeps a notebook; each move plays the same worlds |
| Warsaw | `cordite` | 9 | 1,151 | keeps the cheap card |
| St. Petersburg | `octogen` | 10 | 635 | solves the end exactly |
| Moscow | `fusion` | 11 | 0 | two races and a measuring stick |

Source: `C/src/bots.c` 133-247 (read).
Tiers 2, 4 and 7 are `simple_heuristic`, `espresso` and `gunpowder`; they have no city and stay off the road.
Supporting figures: the reader doll of the transformer (B13), six retired toys (B14), the green function doll and the town of the long cut (B15 to B17), the gold kernel doll (B17, B18), seven small account dolls (B18).

## 2. The plot

The film is one argument in seven acts.
Each act has a theme, a setup, a turn and a payoff.

### Act I - The ladder (B01). Theme: strength is a number that anyone can check.

- Setup: one card table; eight dolls hop out of one large doll and take their plinths on a road.
- Turn: the road has km posts, and the viewer learns that the place on the road is the rank.
- Payoff: "strength" gets a meaning: the mean place over many games, and for the top rung the same deals played two times.

### Act II - Five methods (B02 to B06). Theme: each doll keeps what worked and repairs one fault.

- Setup: Miami rolls dice; New York follows rules that a person wrote.
- Turn 1: Seoul deals possible worlds and plays them out; it wins at two seats and falls below an equal player at six.
- Turn 2: Vienna writes down what each seat showed and lets each move play the same worlds; the bot is strong at each table size.
- Turn 3: Warsaw finds that ties threw away the cheap card, and one changed line repairs it.
- Payoff: St. Petersburg solves the end of the game exactly; the method family is complete.

### Act III - Fusion (B07 to B12). Theme: a second opinion counts only with evidence.

- Setup: Moscow holds St. Petersburg inside it; one set of worlds feeds two race tracks.
- Turn 1: the quiet race is full of twins, and St. Petersburg breaks each tie by its rank order.
- Turn 2: noise in the play-outs helps, but it breaks the ties by luck; the first fusion loses at six seats.
- Payoff: the pin and the measuring stick: the noisy pick wins only when its lead is longer than two standard errors; one real decision is replayed from the kernel; the measured table and the live date close the act.

### Act IV - What left (B13, B14). Theme: a measured failure is a result.

- Setup: a small transformer reads the game as a row of tokens.
- Turn: it copies its teacher and stays below it.
- Payoff: its code falls into a crate with a date; six more toys follow, each with its number.

### Act V - Fake consistency, then real consistency (B15 to B18). Theme: a thing that only looks consistent breaks under load; a thing that is consistent by construction can be proved.

- Setup (the fake): in the Supabase town a paper tag on a table row is the lock, the game is saved in five separate writes, and a browser tab keeps the bots awake.
- Turn 1 (where it broke): a dead function leaves its paper lock for 150 s; a reader between two writes replays a move, and two fours of spades lie on the table; pushes arrive out of order and a screen shows cards of two rounds; the belief bots get an empty log and play blind; one stored row gives two different bot moves.
- Turn 2 (the real): one version number on the game row, all tables in one transaction; each push carries the version and a screen drops an older one; the whole table moves into one C kernel that the server, the browser and the phone share; a bot decision is a function of the stored row.
- Payoff (the proof): the journal and the kill test; 0 of 10,000 replays differ; the bot's notebook lives in the row and 0 of 50,438 moves differ after reloads; the seven seeded accounts of each city are one drawer rack whose ids are data in the code.

### Act VI - Smaller and faster (B19). Theme: each saved byte and millisecond has a commit.

- Setup: a time rail from June to December 2026.
- Turn: nine stops; a wooden block shrinks or a clock hand shortens at each.
- Payoff: a game in RAM holds 992 bytes, and a table of bots plays at bot speed.

### Act VII - The ladder again (B20). Theme: the same eight dolls, now understood.

- Setup: the ride along the road again, with each prop in motion.
- Payoff: Moscow opens and shows the dolls inside it; one chair at the table is empty for the viewer.

### 2.1 The consistency arc in three lines

1. Fake: paper lock rows (`game_locks`, `bot_locks`, July 2025), five separate saves, pushes with no order number and bots that a browser tab woke; it broke as a 150 s leaked lock, two fours of spades on one table, a phantom card on the screen in 80 of 80 reordered runs, blind belief bots, and one row that gave two bot moves.
2. Real: a version number with one transaction (`5ebe11c8`, 16 June 2026), a version gate on each push (`caaa41d5`, 18 June 2026), the whole table in the C kernel (17 September 2026), decisions seeded from the stored row (`cfc48115`, `4fef3fe1`), the journal (`a2412588`, 19 October 2026) and the bot memory in the row (`00704895`, 31 October 2026).
3. Proof: 0 card faults in about 25,000 racing moves; 0% wrong tables after the gate; each acknowledged move survives a kill; 0 of 10,000 replays differ; 0 differences in 50,438 bot-table moves and 41,586 rows; 53 million belief cards, none fake.

## 3. Corrections to the research notes

The dispatcher gave six research items and later messages.
This table gives each point that the repository contradicts or narrows.

| # | the note says | the repository says | source | the film |
|---|---|---|---|---|
| R1 | Strength is "mean place against the doll above, paired same-deal" for each rung. | A paired same-deal number exists for the top rung only (fusion against octogen). The lower rungs have mean place against a table of `handwritten`, 1,000 games a cell. Octogen was measured against semtex, which is deleted. | `C/FUSION.md` 82-95; `C/BLACKPOWDER.md` 86-102; `C/CORDITE.md` 280-293; `C/OCTOGEN.md` 9-23 | B01 shows the field numbers for three rungs and the paired number for Moscow, each with its label. |
| R2 | The bot kernel starts in 2026-09; `cordite_strategy.c` first commit 2026-09-26. | 2026-09-26 (`02c97c60`) is a folder move. The C bots start on 2026-05-10 (`eb903200`, folder `cnitro/`). Cordite is `439412a3`, 2026-06-10. | `git log --diff-filter=A` by file name | Dates in B03 to B06 and B19 use the first commits. |
| R3 | "Fake consistency" is the seeded accounts and the stateless bot memory. | Those two are part of the real side. The fake side is the lock rows, the five separate saves, the unordered pushes, the tab-driven bots and the history-dependent bot draws. | section 6.5 | Act V. The seven accounts are one prop in B18. |
| R4 | The seeded bots are rows in Supabase/Postgres in production. | The hosted store (Supabase) minted the ids and a migration carried them. On 2026-10-29 production was SQLite, and the seed runs at each store open. | `foolish/server/src/store/bot_seed.c` 6-13; `C/FUSION.md` 310-313 | B18 says "the database". |
| R5 | `bots.wasm` static memory is 18 pages, pinned at 37 pages. | 18 pages was true on 2026-07-10. The module went to 36, 37, 38 and 34 pages and was retired on 2026-10-17 (`58b4f0f3`). The test pins `web.wasm` at 27 pages now. | `foolish/docs/BOTS_WASM_MEMORY_PLAN.md` 4, 18; `foolish/e2e/mem/wasm_memory.test.ts` 153-200 | B19 shows 64 to 18 pages with its date and stops there. |
| R6 | "The 2,016-byte resident per game and the 1,024-byte memory proposal." | It is built: `d0680469`, 2026-11-09. A game whose seats read no memory holds 992 bytes. | `foolish/docs/BOT_MEMORY.md` 82-83, 172-176 | B19 ends on 2,016 to 992. |
| R7 | The transformer is "LLM-style". | It was a small policy transformer: 2 layers, 2 heads, width 64, about 50,000 parameters, 79 kinds of token. It learned by imitation of the espresso bot. A separate bot that called a hosted language model (`gpt_strategy.ts`) also existed and was dropped. | `ff0ff3b8~1:cnitro/src/nn.h` 13-17; `ff0ff3b8~1:cnitro/HANDOFF.md` 8-17; `af390a25`; `6df96452` | B13 builds the small transformer. Open question Q2 asks about the hosted-model bot. |
| R8 | The transformer plateaued "below the handwritten ceiling". | The README says so. The only measured numbers of the C transformer in git are 96.2% against random and 40.4% against espresso, heads-up. The numbers against handwritten (15%, 9%, 5.5%, 7.5%) belong to the later GRPO network. | `C/README.md` 131-136; `HANDOFF.md` 16-17; commit `a8354745` | B13 shows 40.4%. B14 shows the GRPO number under the GRPO toy. |
| R9 | "Worlds per second" numbers exist. | The docs give seconds for N games, and ms or µs for a decision. The rigs differ from doc to doc. | section 6.6 | B19 shows each number with its own before and after from one commit. |
| R10 | `cordite_max` is "half as strong" at 6 to 8 players. | Half is the world budget. The repository holds no strength number for it. | `C/src/bots.c` 122-129 | B14 says "half the worlds". |
| R11 | New York flair: yellow-cab colours. | Alex: no cabs and no taxis in the film, as a colour, a prop or a pattern. | the dispatcher's message | The New York doll wears a verdigris crown; its palette has no yellow (sheet M2). Gate G7 refuses the words "cab" and "taxi". |

## 4. Conventions

Sections 4.3 (staging), 4.4 (text zones and the timing rule), 4.9 (borders), 4.10 (randomness) and 4.11 (words) of `../STORYBOARD.md` apply as they stand.
This section adds what this film needs.

### 4.1 Units and axes

- One rig unit is one metre.
- X goes to the right of the screen, Y goes away from the camera, Z goes up; the floor is z 0.
- The camera stands on the -y side.
- A camera key is `(az, el, dist, target, lens)`: azimuth and elevation in degrees, distance in metres, the target point `(x, y, z)` or an object name, the lens in mm.
- The camera moves between keys on the monotone cubic path of `kit/cam.py`; two equal keys are a hold; a hard cut is listed in `CUTS`.
- Each scene table gives start values for the camera; the framing intent, the MUST_SEE list and the gates are binding.

### 4.2 Eases

The names are the functions of `kit/ease.py`.

| name | use |
|---|---|
| `sm` | smooth start and stop; the default for a slide or a turn |
| `smer` | a softer `sm`; for the camera and for heavy objects |
| `outb` | overshoot and settle; for a landing, a flag, a pin |
| `inc` | a constant rate; for a marble in a groove, a clock hand, a tape |
| `seg(t, a, b)` | the share 0 to 1 of the time between a and b; each motion below is `ease(seg(t, a, b))` |

### 4.3 How a doll moves

A doll is a rigid wooden body in two halves.
It has a body, a painted face and painted arms; costume parts of wood and felt sit on it.
Each motion below is a function `citydolls.CityDoll.<name>(t0, ...)` that sets the pose from the scene time (pure).

| motion | geometry | time and ease |
|---|---|---|
| `hop(t0, to, h=0.30)` | squash to 0.92 in z for 0.10 s, an arc to `to` with top height `h`, squash to 0.90 on landing, back to 1.0 | 0.50 s in the air, `sm` on x and y, a parabola on z; landing `outb` 0.18 s |
| `waddle(t0, to, step)` | the walk: roll about Y by ±6 degrees and yaw by ±4 degrees, one step of length `step` for each half roll; the base edge stays on the floor | speed and `step` are in each model sheet |
| `tilt(t0, deg, hold)` | pitch about X toward the camera or a prop | 0.25 s in `sm`, hold, 0.25 s out |
| `bow(t0)` | `tilt` of 14 degrees with a squash of 0.96 | 0.35 s in, 0.2 s hold, 0.35 s out |
| `turn(t0, yaw)` | yaw about Z | 0.4 s for 90 degrees, `sm` |
| `spin(t0, turns)` | a full yaw turn with a lift of 0.04 | 0.6 s a turn, `sm` |
| `sit(t0)` | sink 0.03, squash 0.94, a wobble of ±2 degrees that fades in 0.6 s | `outb` |
| `open(t0, up=1.2, back=0.6)` | the top half lifts and goes back (+y), `dolls.opened()` | 0.7 s, `smer` |
| `idle` | the signature idle of the model sheet, always on when the doll has no other motion | a loop with a period from the sheet |

A doll never grows limbs, wheels, lights or joints.

### 4.4 How a doll plays a card

Each doll has a card rack: a curved wooden rail in front of it (sheet M10).
The doll's hand stands in the rack, faces toward the doll in a game and toward the camera in a "decision" shot.
A card is played in four steps: the doll tilts 8 degrees toward the card (0.2 s, `sm`); the card rises 0.12 out of the rack (0.25 s, `sm`); the card flies to the table on an arc; the card lands with a squash of the table felt (a ring of 0.02) and one card sound.
The flight is the doll's signature (each model sheet gives arc height, time and spin).

### 4.5 Shared toys (the mechanism map)

Each technical idea has one object.
Section 5 gives the model sheet of each.

| idea | object | sheet | scenes |
|---|---|---|---|
| a decision | the hand in the card rack turns to the camera; the candidates rise | M10 | B02 to B11 |
| a candidate move | a card (or cards) on a numbered stand; the number is the rank order | M11 | B05, B07 to B11 |
| a sampled world | a small round toy table with face-up hands | M12 | B03 to B11, B19 |
| a play-out | a brass marble that runs a groove and drops into a numbered cup: the place of our seat | M12 | B03 to B10 |
| a mean place | a place ruler: a vertical ruler from 1 to the seat count with a slider; high is better | M13 | B01, B03 to B06, B12 |
| a race | a toy track with one lane and one wooden horse for each candidate; far is better | M14 | B03, B07 to B11, B19 |
| card memory | a notebook with a page for each seat | M15 | B04, B16, B18 |
| a tie | two horses joined by a gold bar; or a level on two sliders | M14 | B05, B08 |
| rollout noise | a small top beside a seat of a toy table | M16 | B09, B10 |
| the pin | a red drawing pin in a candidate stand | M17 | B10, B11 |
| the paired difference | a rail of tiles, one for each world | M17 | B10, B11 |
| two standard errors | a brass measuring stick | M17 | B10, B11 |
| an exact solve | a double clock and a wire tree | M18 | B06, B19 |
| a neural network | the transformer model | M19 | B13 |
| a fake lock | a paper padlock on a string | M21 | B15 |
| a table of the database | a brass drawer | M22 | B15 to B18 |
| a version number | the dial of the long cut (`town.Dial`) | kit | B17 |
| a push | a paper kite on a thread with a number flag | M23 | B16, B17 |
| the C kernel | the gold doll of the long cut (`props.Seed`) | kit | B17, B18 |
| the journal | the tape and punch of the long cut (`machine.Tape`, `machine.Punch`) | kit | B18 |
| a size | a wooden block that shrinks | M24 | B19 |
| a time | a clock with two arcs | M24 | B19 |
| deleted code | paper sheets that fall into a crate | M20 | B13, B14, B19 |

### 4.6 Light and air

`kit/world.py` gets one new entry for each air below (`world.AIRS["amber"]` and so on); `kit.stage(t, air=...)` selects it.
The key light is one sun; the fill is the world colour; the rim is one area light behind the stage.
Strengths are relative to the long cut's S02 (1.0).

| air | world colour | key (azimuth, elevation, colour, strength) | rim | floor glow | scenes |
|---|---|---|---|---|---|
| amber | `#3A2412` | (-35, 52, `#FFD9A8`, 1.0) | `#FFB060`, 0.5 | none | B01 to B06 |
| red-gold | `#2A0C0A` | (-30, 48, `#FFC890`, 1.0) | `#FF5A30`, 0.6 | a gold pool of radius 3 under the tracks | B07 to B12 |
| grey-blue | `#161C26` | (-40, 55, `#DDE6F2`, 0.85) | `#8FA6C8`, 0.4 | none | B13, B14 |
| town green | `#0E2418` | (-35, 50, `#E8F0D8`, 0.95) | `#58C890`, 0.5 | none | B15, B16 |
| machine blue | `#0C1830` | (-30, 50, `#E6EEFF`, 1.0) | `#4A8CFF`, 0.6 | none | B17 to B19 |
| violet | `#1E1030` | (-35, 46, `#FFE0C8`, 1.0) | `#B070FF`, 0.6 | none | B20 |

In B15 and B16 the key light flickers by 6% at 3 Hz from 14 s of B15 to the end of B16 (a function of t: `0.94 + 0.06 * sin(2 * pi * 3 * t)`), so that the fake side looks unsure; in B17 the light is steady.
Each lamp inside a glowing mesh has shadows off.
Masses of small things (marbles, tiles, cards in toy tables) cast no shadow; each group has one stand-in shadow disc.

### 4.7 Text

The TAG zone holds the city name of the scene's doll in the doll's lead colour (model sheets).
The DATE zone holds a commit date.
A sign or a plate that a scene table gives is a `machine.Signs` entry or a `kit.plate`; it keeps its screen size.
In a scene table, text is written as `ZONE t: "text"`; a number in braces is a fact of section 6.
One caption is on screen at a time; a caption stays for `max(2.5, characters / 17)` seconds; WP0 makes a row longer by whole seconds where a caption fails the rule.

| word | meaning in this film |
|---|---|
| bot | a program that plays the game |
| doll | the picture of one bot |
| place | the finishing place in a game; 1 is first, and the last place is the fool |
| mean place | the average place over many games; lower is better |
| world | one possible deal of the cards that the bot cannot see |
| play-out | one fast game from a world to its end |
| candidate | one move that the bot can make now |
| race | the contest of the candidates over the worlds |
| quiet race, noisy race | the race with noise off, and with noise on |
| pick | the candidate that a race chooses |
| row | one record in the database |
| version | the number on a game row that grows by 1 with each saved move |
| push | a message from the server to a screen |

### 4.8 What "stills" and "gate risks" mean in a scene

- "Stills" are the times that the builder renders at 50% size and gives to the critic agent, with the question that the critic answers with yes or no.
- "Gate risks" name the places where G3 (a key object is hidden) or G4 (text crosses text or a key object) can fail, with the planned answer.

## 5. Model sheets

Each sheet gives a model that a builder makes from lathes, spheres, cylinders, boxes, bevels and curves with `kit/mesh.py` (`lathe_mesh`, `box`, `ball`, `ring`, `obj`, `empty`).
All sizes are metres.
Colours are sRGB hex; `mats.hexc()` converts them.
Bevel each edge by 0.004 to 0.01.

### 5.0 Common rules for the eight city dolls

- **Base:** the two lathe halves of `kit/dolls.py` (`BOT`, `TOP`, profile `PROF` and `TOPP`), scaled by 2.2 / 2.4, so a doll is 2.20 high.
  At that size the belly radius is 0.79 at z 0.60, the waist seam is at z 0.92, the neck radius is 0.53 at z 1.42, the head radius is 0.56 at z 1.68.
- **Size on the road (B01, B20):** scale 0.636, height 1.40.
- **Origin and pivot:** the centre of the base disc on the floor; the top half pivots at the seam centre (0, 0, 0.92).
- **Paint:** one texture pair for each doll, `city_K.png` (colour) and `city_K_m.png` (gold-leaf mask), 2048 x 1024, made by `../make_textures.sh` from `../textures.html`; material `mats.painted(name, colour, mask, rough=.28)`: glossy lacquer, coat 1.0.
  The UV is the lathe UV of the kit: u goes around, the face is at u 0.5 (the -y side), v goes up.
- **Face (all dolls):** on the head between z 1.52 and 1.86, 0.62 wide: skin oval; two almond eyes 0.07 wide with one white dot; thin brows; a small closed smile; two round blush marks of 0.08 in the doll's blush colour.
  The faces differ in hair, brows and blush only, as real nesting dolls do.
  Skin tones vary by small steps of one warm base and name no people: `#F2D2B4`, `#E9C3A0`, `#F4D9BE`, `#E6BE98`, `#F3D6BA`, `#F0D0B0`, `#F5DCC4`, `#EFCFAE` for dolls 1 to 8.
- **Painted arms:** two sleeves and mitten hands painted flat on the body between z 0.75 and 1.30; the hands meet at the belly and hold the painted item that the sheet names.
- **Add-on parts:** wood (material `WOOD` with paint, roughness 0.45) or felt (roughness 0.85, coat 0); each part is a child of the top half or the bottom half and moves with it.
  An add-on has a fixed mount; the sheet lists the few parts that swing.
- **Poly budget:** 14,000 triangles for the two halves (96 segments), 6,000 for add-ons, 10,000 for plinth and landmark, 4,000 for the prop.
- **Function:** `citydolls.make(i) -> CityDoll` with `.e` (root), `.bot`, `.top`, `.hat`, `.parts{}`, `.plinth`, `.prop`, `.rack`; `CityDoll.set(loc, yaw, s, sq, show)` as `dolls.Doll.set`.
- **Respect:** the costume is the city's well-known dress in colour, pattern and one or two garments; the landmark carries the place.

### M1 Miami (`random`) - lead colour flamingo `#FF5FA2`

- **Palette:** flamingo `#FF5FA2`, aqua `#19D3C5`, sun `#FFC94D`, white `#FFF7EC`, palm `#1E9E5A`, neon violet `#8B5CF6`; blush `#FF8FB8`.
- **Paint:** a short-sleeve shirt in aqua with white palm leaves and flamingo hibiscus on the body from z 0.55 to 1.40; white trousers below; the gold mask outlines the leaves.
  Hair: sun-bleached, parted, under the hat.
  The painted hands hold a painted slice of lime pie.
- **Add-ons:** a straw sun hat (lathe: brim radius 0.78, 0.02 thick, crown radius 0.50, 0.22 high, `#E8C98A`, roughness 0.8, with an aqua band 0.05); sunglasses pushed up on the hat brim (two discs radius 0.11, 0.015 thick, `#1B1B26`, coat 1, joined by a bar of 0.012); a flamingo swim ring around the waist at z 0.92 (a torus, major radius 0.86, minor 0.09, `#FF5FA2`, roughness 0.35, with a small flamingo neck: a curve of radius 0.03 that rises 0.30 at the doll's right side).
- **Plinth landmark (sheet M9 base):** an Art Deco hotel front 0.50 wide, 0.80 high, 0.12 deep, in three stepped bays, white with aqua and flamingo stripes of 0.03 and a neon tube sign (an emissive tube of radius 0.008, `#FF5FA2`, strength 4) that reads as a wave line; one palm: a trunk curve 0.70 high of radius 0.03 (`#9A6B3F`) with six leaf blades (flat boxes 0.30 x 0.07, bent, `#1E9E5A`).
- **Prop (method):** the dice cup: a leather cup (lathe, radius 0.09, 0.14 high, `mats.LEATHER`) and two dice (cubes of 0.05, white `#FFF7EC`, pips `#1B1B26` as inset discs); the cup pivots at its base and tips 80 degrees.
- **Signature gesture:** a quick shimmy: yaw ±10 degrees three times in 0.5 s, and the swim ring bobs 0.02.
- **Idle:** a slow sway of ±3 degrees roll, period 2.4 s, as on a beach.
- **Walk and sit:** `waddle` with long loose steps: step 0.22, 2.2 steps a second, extra yaw ±8; it sits with a bounce (two wobbles).
- **Card style:** a flick: arc height 0.45, 0.55 s, the card spins one full turn about its normal.
- **Song cue:** Kygo, "Stole the Show"; motif mood: tropical house, marimba and a soft off-beat.
- **Front view:** a round aqua shirt under a wide straw hat; a pink ring at the middle; the hotel and the palm stand behind the left shoulder.
  **Three quarters:** the flamingo neck of the ring rises at the side, and the sunglasses catch one highlight.

### M2 New York (`handwritten`) - lead colour verdigris `#4FA89B`

- **Palette:** verdigris `#4FA89B`, brownstone `#7A4B3A`, navy `#1F2A44`, brick `#B4533C`, cream `#F3E2BD`, pretzel `#B9742E`, pigeon grey `#8E949E`; blush `#E58E7A`.
  The palette holds no yellow.
- **Paint:** a navy wool coat with a wide collar and two rows of buttons (gold mask) from z 0.35 to 1.40; a brick-red scarf; a sash from the right shoulder to the left hip, 0.12 wide, cream, with a subway map: five thin lines in verdigris, brick, navy, pigeon grey and brownstone, with small white station dots.
  Hair: dark, in a low bun.
  The painted hands hold a painted paper coffee cup in cream with a navy band.
- **Lead idea: the crown.** A Statue of Liberty crown on the head at z 1.95: a band (ring, radius 0.50, 0.10 high, 0.03 thick) with seven rays (flat tapered prisms 0.34 long, 0.07 wide at the base, 0.02 thick, fanned over 150 degrees toward the front and the top), all verdigris, matte painted wood, roughness 0.6, with a darker wash `#3B8377` in the mask.
- **Small idea 1: the pigeon.** A pigeon on the right shoulder at (0.42, -0.10, 1.50): a body (ball stretched to 0.11 x 0.07 x 0.07, `#8E949E`), a head (ball 0.035), a beak (cone 0.02), a tail (flat wedge 0.06); the head pivots ±25 degrees (it looks at the cards).
- **Small idea 2: the pretzel.** A soft pretzel on the plinth beside the rulebook: a curve in the classic three-loop form, tube radius 0.022, 0.20 wide, `#B9742E`, with white salt specks (12 small cubes of 0.008).
- **Plinth landmark:** a brownstone front 0.46 wide and 0.85 high (`#7A4B3A`) with a black iron fire escape (two landings of 0.30 x 0.10 and a ladder of two rails and seven rungs, rods of radius 0.008, `#1B1B26`); on its roof two water towers (cylinder radius 0.09, 0.14 high, on four legs of 0.10, with a cone roof, wood `#8A5A34`); behind it the spire of the Empire State Building as a stepped column to 1.30 (four boxes that narrow, cream, with a needle of radius 0.006).
- **Prop (method):** the rulebook: an open book 0.34 x 0.24 on a small stand at 20 degrees; cream pages with ink lines (texture) and three rule lines that can light one at a time (an emissive overlay strip 0.26 x 0.018, `#FFC890`, strength 2); a pencil (hexagonal cylinder 0.16 long, radius 0.008, navy) that hops along the lines.
  Around the book stands a Broadway marquee frame of 14 small bulbs (balls of 0.012, `#FFF1D0`, emissive strength 3 when a rule is ticked; they chase one time around).
- **Signature gesture:** a short firm nod: `tilt` 6 degrees in 0.12 s; the pigeon bobs with it.
- **Idle:** it stands still and turns its yaw by ±5 degrees each 3 s, as a person who watches the street; the pigeon preens (head pivot) each 4 s.
- **Walk and sit:** `waddle` with fast short steps: step 0.12, 4 steps a second, almost no roll (±3); it sits at once, with one small wobble.
- **Card style:** a slap: arc height 0.18, 0.35 s, no spin, a loud landing.
- **Song cue:** Robin S, "Show Me Love"; motif mood: a house organ bass stab.
- **Front view:** a navy coat with a map sash under a green crown of seven rays; a pigeon at one shoulder.
  **Three quarters:** the rays fan out against the brownstone and the fire escape; the spire stands highest in the group.

### M3 Seoul (`robusta`) - lead colour jade `#3FB6A8`

- **Palette:** jade `#3FB6A8`, peach pink `#F7A8B8`, deep navy `#22305A`, white `#FFFDF7`, gold `#D9A441`, red `#D93A3A`; blush `#F5A3A3`.
- **Paint:** a hanbok: a short jacket (jeogori) in white with jade cuffs and a peach-pink ribbon tie (goreum) whose two long ends hang to z 0.80; a full skirt (chima) in peach pink from z 0.00 to 1.05 with a band of gold leaf flowers near the hem (mask).
  Hair: dark, parted, in a low braid with a red ribbon (daenggi) painted down the back.
  The painted hands rest under the ribbon.
- **Add-ons:** a small flower hairpin at the left of the head (five balls of 0.02 around one of 0.015, jade and gold); a norigae tassel at the waist, right side: a jade knot (ball 0.035) and a red silk tassel (a cone 0.16 long, felt), which swings ±20 degrees on a pivot at the knot.
- **Stage styling (the K-pop side, as props):** a light stick on the plinth (a handle cylinder 0.12 x radius 0.012 with a ball of 0.045, emissive jade, strength 3) that pulses on each beat of the motif; three thin stage lamps on the landmark.
- **Plinth landmark:** the N Seoul Tower: a hill cone (radius 0.30, 0.25 high, `#2E7D5B`), a mast (cylinder radius 0.02, 0.85 high, white), a pod (lathe, radius 0.07, 0.10 high) and a needle to 1.35; beside it a palace gate roof: two stacked curved roofs (boxes 0.40 x 0.20 x 0.03 with the long edges bent up 0.03, navy with jade and red eaves).
- **Prop (method):** a coffee cup (lathe, radius 0.045, 0.07 high, white with one robusta bean painted, on a saucer) and a fan of four toy world tables (sheet M12 at 60% size) that stand on a small tiered rack and lift when Seoul deals worlds.
- **Signature gesture:** two precise quarter turns: `turn` +45, hold 0.15 s, `turn` -45, on the beat.
- **Idle:** a small bounce of 0.015 on each second beat of a 120 bpm count; the tassel swings.
- **Walk and sit:** `waddle` in exact time: step 0.15, 2 steps a second, each step ends in a full stop; it sits with a bow first.
- **Card style:** two beats: the card rises on beat 1 and lands on beat 2; arc height 0.30, 0.50 s, no spin.
- **Song cue:** LE SSERAFIM, "Eve, Psyche & The Bluebeard's wife"; motif mood: a tight synth bass and claps.
- **Front view:** a white jacket with a long pink ribbon over a wide pink skirt; calm and exact.
  **Three quarters:** the braid ribbon runs down the back, the tassel swings at the hip, and the tower stands thin behind.

### M4 Madrid (`firecracker`) - lead colour carnation red `#D7263D`

- **Palette:** carnation red `#D7263D`, black `#17141A`, white `#FFF8F0`, gold `#E0A93B`, olive `#6B7A3A`, tile blue `#2F6DB5`; blush `#E9838A`.
- **Paint:** a flamenco dress (traje de flamenca): a fitted red top with white dots of 0.05 (lunares) from z 0.60 to 1.40; a fringed black shawl (manton) with gold-leaf roses over the shoulders.
  Hair: dark, in a centre parting with a low bun; a red carnation painted at the left ear.
- **Add-ons:** three flounce rings (volantes) on the lower body: wavy rings (a torus cut to a 12-wave ruffle, minor radius 0.05) at z 0.08, 0.26 and 0.44, with outer radii 0.84, 0.86 and 0.84, red with white dots and a black edge; a tall comb (peineta) at the back of the head (a flat arch 0.26 wide, 0.22 high, 0.015 thick, `#3A2A22`, coat 1) with a black lace veil (a thin felt half disc of radius 0.40 that hangs behind); a real carnation at the ear (a ball of 0.05 with a rough normal, red).
- **Lead accessory: the fan (abanico).** It stands on the plinth on a small foot: 11 wooden ribs (boxes 0.30 x 0.02 x 0.004, black) on one pivot with a painted leaf (red with gold); the fan opens from 0 to 150 degrees in 0.2 s (`outb`) with a snap sound and closes in 0.3 s.
  When Madrid deals worlds, each open rib carries one toy table (sheet M12 at 40%) at its tip.
- **Plinth landmark:** the Puerta de Alcala: a block 0.70 wide, 0.42 high, 0.14 deep in pale stone `#D8CDBB` with three round arches (radius 0.07) and two flat side gates, a cornice of 0.03 and a small crest; a border of four blue and white tiles on the plinth edge.
- **Prop (method):** a string of eight paper firecrackers: red paper tubes (cylinder 0.05 x radius 0.012, gold caps) on a braided fuse curve 0.50 long; each pops one time (scale to 1.6 and back in 0.12 s with a puff: a ball of 0.05, white, that fades in 0.3 s); one firecracker is one play-out.
- **Signature gesture:** a `spin` of one turn with a stamp on landing (squash 0.9, a heel sound), then the fan snaps open.
- **Idle:** a proud still pose with the chin up (a constant `tilt` of -3 degrees); each 2.5 s the flounces ripple (the three rings yaw ±6 degrees in sequence).
- **Walk and sit:** `waddle` with a strong yaw of ±10 and a stamp on each step: step 0.16, 2.5 steps a second in a 3-3-2 rhythm; it sits with the fan closed and the flounces spread 5% wider.
- **Card style:** a flourish: the card makes a half turn about its long axis at the top of an arc of 0.40, 0.60 s; the fan snaps on the landing.
- **Song cue:** Celia Cruz, "La Vida Es un Carnaval"; motif mood: brass and a clave pattern.
- **Front view:** a red dotted top over three flounces, a black shawl with gold roses, a high comb.
  **Three quarters:** the veil falls behind the comb, and the open fan stands as tall as the waist.

### M5 Vienna (`blackpowder`) - lead colour imperial cream `#EFE3C2` on black `#1C1A1F`

- **Palette:** black `#1C1A1F`, cream `#EFE3C2`, wine `#7B1E3B`, gold `#C9A03F`, powder white `#F4F1EA`, ink blue `#27314F`; blush `#E7A7A0`.
- **Paint:** a court tailcoat of the 1780s in black with wine facings and gold-leaf embroidery along the front edges; a white lace jabot at the neck and lace cuffs; a cream waistcoat with small gold buttons.
  The painted hands hold a painted sheet of music.
- **Add-ons:** a powdered wig: a cap over the head (a ball shell, radius 0.585, powder white, roughness 0.9) with two side rolls each side (cylinders of radius 0.07, 0.12 long, lying flat) and a queue at the back tied with a black ribbon bow (two flat loops of 0.10 and two tails).
- **Lead accessory: the baton.** A conductor's baton on a small stand at the doll's right: a tapered rod 0.30 long (radius 0.006 to 0.003, white) with a cork grip (a ball stretched to 0.03, `#B88A55`); it pivots at the grip, ±40 degrees in two axes, and beats time by itself (down-left-right-up, one bar in 2 s).
  The baton points at the notebook page that Vienna writes.
- **Plinth landmark:** the Riesenrad: a wheel of radius 0.40 on an A-frame (two legs of rods of radius 0.012, wine red), a rim of two rings (radius 0.40, tube 0.008), 12 spokes (rods of 0.004) and 12 cabins (boxes 0.07 x 0.05 x 0.05, wine with cream roofs); the wheel turns one cabin step for each record that Vienna writes; behind it a patterned roof of St. Stephen's as a wedge with a zigzag tile texture in cream, green `#2E6B4F` and black.
- **Prop (method):** the notebook (sheet M15) on a music stand, and a small powder horn (a curved cone 0.14 long, `#3A2A22`, with brass caps) that hangs on the stand: it names the bot.
- **Signature gesture:** a `bow`, then the baton taps the stand two times.
- **Idle:** a slow swell: scale z 1.00 to 1.015 over 4 s (a breath), with the baton in soft time.
- **Walk and sit:** `waddle` as a minuet: step 0.13, 1.5 steps a second, each third step is a small `bow`; it sits slowly (0.8 s) with one wobble.
- **Card style:** legato: the baton taps, then the card glides on an arc of 0.25 in 0.90 s with `smer`, no spin, a soft landing.
- **Song cue:** Mozart, Requiem, "Lacrimosa"; `score.py` plays the first bars (public domain).
- **Front view:** black and gold with a white lace fall at the neck under a white wig.
  **Three quarters:** the queue and its bow show, the baton stands at the hand side, and the wheel turns behind.

### M6 Warsaw (`cordite`) - lead colour Lowicz orange `#F08A24`

- **Palette:** orange `#F08A24`, green `#2E8B57`, violet `#7A3E9D`, red `#D9292F`, white `#FFFDF8`, black `#1B181C`, gold `#D4A53A`; blush `#F0958C`.
- **Paint:** the Lowicz folk costume: a skirt of vertical wool stripes from z 0.00 to 0.95 (stripe width 0.04 to 0.09, in the order orange, green, violet, red, orange, black, white hairline); a black velvet bodice with gold-leaf flowers and red roses; a white blouse with embroidered sleeves; three strings of red beads at the neck (mask raised).
  Hair: light brown, in two braids painted over the shoulders.
  The painted hands hold a painted folded sheet of piano music.
- **Add-ons:** a flower wreath on the head at z 1.98 (a ring of radius 0.50 with 14 flowers: balls of 0.045 in red, orange, white and violet, and 10 leaves) with six ribbons (flat strips 0.03 x 0.50, in the palette) that hang at the back and sway ±8 degrees.
- **Lead accessory: the toy piano.** An upright toy piano at the front of the plinth, 0.50 wide, 0.30 high, 0.18 deep, black lacquer with a gold line; an open keyboard of five wide white keys (each 0.085 x 0.14 x 0.02) and four black keys.
  The five white keys are the five candidate slots of B05, in rank order from left (cheap) to right (dear): a candidate stand (sheet M11) sits on each key.
  The fallboard (a strip 0.50 x 0.03) carries a brass arm (sheet M11) that pushes one stand off.
  A key dips 0.012 when its candidate is played, with one piano note.
- **Plinth landmark:** the Palace of Culture and Science as a stepped tower: boxes 0.30, 0.22, 0.15 and 0.09 wide, to 1.10 high, sand stone `#CDBB9A`, with a spire (cone radius 0.02, 0.25 high) and four corner turrets; in front three narrow Old Town houses (boxes 0.10 x 0.26 with pointed roofs, in ochre `#D7A64A`, salmon `#E08C6C` and mint `#9CC8A8`); a small shield with the mermaid (Syrenka) as a gold-leaf relief on the plinth rim.
- **Prop (method):** the piano and its arm (above).
- **Signature gesture:** a fast run: five keys dip from left to right in 0.4 s while the doll yaws 12 degrees with the run.
- **Idle:** the wreath ribbons sway; each 3 s one key dips softly.
- **Walk and sit:** `waddle` as a mazurka: step 0.14 with the accent on the second of three steps (a higher roll of 9 degrees), 2.6 steps a second; it sits with a half `spin`.
- **Card style:** a key press: the card dips 0.03 first, then rises and flies on an arc of 0.28 in 0.45 s; one piano note at the landing.
- **Song cue:** Chopin, Fantaisie-Impromptu (Op. 66); `score.py` plays the opening run (public domain).
- **Front view:** bright stripes under a black bodice with flowers, a wreath with ribbons.
  **Three quarters:** the ribbons fall down the back, and the toy piano stands at the knees with five stands on its keys.

### M7 St. Petersburg (`octogen`) - lead colour imperial blue `#1F4E9A`

- **Palette:** imperial blue `#1F4E9A`, steel `#AEB6C2`, gold `#D8A93A`, white `#F7F7FA`, teal `#1E8C8C`, brick `#9C3B2E`, night `#141B33`; blush `#E3A1A8`.
- **Paint:** a knight's surcoat in imperial blue with a gold-leaf griffin at the chest and a white hem with a blue wave band (the canals); painted mail at the sleeves and the collar as small steel rings (mask); a white cloak edge at the shoulders.
  The painted hands rest on the pommel of a painted sword that points down.
- **Lead idea: the knight's helm** (from "Dance of the Knights", and a knight is a chess piece).
  A conical helm on the head: a lathe from radius 0.57 at z 1.80 to a point at z 2.42, steel, metal 1, roughness 0.3, with four gold seams (ribs of radius 0.008), a nasal bar (a strip 0.05 x 0.20 over the brow, which stops above the eyes so the face stays clear) and a mail curtain at the back (a quarter shell with a ring texture).
- **Small idea 1: the tutu ring.** A stiff ballet tutu as a thin disc at the waist seam: a ring of inner radius 0.74 and outer radius 1.02, 0.02 thick, in three layers of white tulle (felt, alpha 0.7) with a silver edge; it tilts ±4 degrees when the doll moves.
- **Small idea 2: the drawbridge.** On the plinth a bridge leaf that lifts when the solver starts (below).
- **Plinth landmark:** the Church of the Savior on Spilled Blood: a brick body 0.34 wide, 0.50 high (`#9C3B2E` with white and teal trim) and five onion domes with `kit.town.onion` and `mats.striped`: the centre dome radius 0.07 in blue and white spiral stripes with gold, two domes in teal and gold scales, one in green and gold, one in plain gold, each on a drum of radius 0.045, tops from 0.75 to 1.15; a gold cross as a thin needle on each.
  In front, one leaf of a drawbridge: a box 0.30 x 0.10 x 0.02 on a hinge at one end, which lifts from 0 to 55 degrees (0.8 s, `smer`) with two lamp posts on it.
- **Prop (method):** the double clock (sheet M18) on the plinth at the doll's right.
- **Signature gesture:** a salute: `tilt` 10 degrees forward and back in 0.5 s; the helm catches the key light.
- **Idle:** it stands very still; each 4 s it makes one slow quarter `turn` and back (a guard at a post); the tutu ring settles after it.
- **Walk and sit:** `waddle` as a march: step 0.16, 2 steps a second, no yaw, a firm stop; it sits without a wobble.
- **Card style:** a chess move: the card slides in a straight line 0.10 above the felt in 0.40 s (`sm`), lands with a click, and the double clock's button goes down.
- **Song cue:** Prokofiev, "Dance of the Knights"; motif mood: low strings in a heavy two-step.
- **Front view:** a steel cone helm over a calm face, a blue surcoat with a gold griffin, a white disc at the waist.
  **Three quarters:** the mail curtain and the tutu ring show their edges, and five striped domes rise behind the shoulder.

### M8 Moscow (`fusion`) - lead colour Kremlin red `#C8102E`

- **Palette:** Kremlin red `#C8102E`, gold `#E2B33C`, black lacquer `#141012`, fur grey `#6E6A68`, emerald `#1F7A4D`, white `#FFF9F0`, star ruby `#E0182D`; blush `#E88A8A`.
- **Paint:** a red sarafan with khokhloma: gold-leaf leaves, black stems and red berries over the whole lower half; a white blouse with red embroidery at the sleeves; a wide shawl with a flower border in gold and emerald.
  This is the paint of the classic matryoshka, so Moscow reads as the first doll of all.
  Hair: a fair braid over the left shoulder.
  The painted hands hold a painted small doll: St. Petersburg in its blue (the doll inside).
- **Lead idea: the ushanka.** A fur hat on the head: a cap (a ball shell of radius 0.60 cut at z 1.78, fur grey, felt with a hair-like normal, roughness 0.95) with two ear flaps tied up on top (flat rounded boxes 0.22 x 0.26 x 0.04, with a string bow) and a front flap (0.30 x 0.14).
  On the front flap sits a red star: a five-point prism of radius 0.07, 0.02 thick, ruby glass (`#E0182D`, coat 1, emission strength 0.6) with a gold edge.
- **Small ideas:** a second red star on top of the plinth tower; a string of small gold bells on the plinth rim.
- **Plinth landmark:** the Spasskaya Tower of the Kremlin: a square brick shaft 0.20 wide and 0.55 high (`#A32A22`) with white stone trim and merlons with the swallow-tail notch; a clock stage (a box 0.18 with a clock face of radius 0.07 on each side, black with gold hands that show the scene time: one turn of the minute hand in 10 s); an octagon stage; a green tent spire (cone, `#1F7A4D`, 0.35 high); the red star on top (radius 0.05, emissive strength 2).
  Left and right of it, a piece of the red wall with three merlons each; behind, two small striped onion domes (`town.onion`).
- **Prop (method):** the fusion machine (sheets M14, M16, M17) stands on the stage floor; on the plinth lies only the brass measuring stick on a red velvet cushion (a box 0.50 x 0.10 x 0.03, felt `#7A0E1E`).
- **Signature gesture:** it opens at the waist (`open`) and shows the St. Petersburg doll inside, then closes; used in B07 and B20.
- **Idle:** a slow, heavy sway of ±2 degrees, period 4 s; the star glows from 0.6 to 1.0 with each sway.
- **Walk and sit:** `waddle` with slow heavy steps: step 0.14, 1.4 steps a second, a floor thud on each; it sits with one deep squash (0.90).
- **Card style:** heavy: the card rises 0.60 straight up (0.4 s), holds 0.15 s, and comes straight down (0.3 s, `inc`) with a low thud.
- **Song cue:** the National Anthem of the Soviet Union; motif mood: slow low brass, four notes.
- **Front view:** the classic red and gold doll with a grey fur hat and a red star at the brow.
  **Three quarters:** the tied ear flaps and the braid show, and the clock tower with its star stands behind.

### M9 The plinth, the km post and the road (`kit/road.py`)

- **Plinth:** a lathe disc of radius 1.05 and height 0.12 for a doll of 2.20 (radius 0.66, height 0.08 for a doll of 1.40); black lacquer `#141012` with a gold rim line of 0.02 and the city name as raised gold letters on the front rim (Oswald, 0.09 high).
  The doll stands at the centre; the landmark stands at (-0.55, 0.60) of the plinth, the prop at (0.62, -0.35), the card rack at (0, -0.80); these are sheet values at doll size 2.20 and scale with the doll.
- **Km post:** a post 0.035 x 0.035 x 0.70 (white with a red top band of 0.08) with a board 0.42 x 0.16 x 0.02 (cream, black Oswald digits 0.09 high); it stands at (0.80, -0.70) of the plinth and turns about Z to face the camera (`kit.face`).
- **Road:** a ribbon of cream tiles (`#F3E2BD`, roughness 0.5): each tile 0.50 x 0.30 x 0.02 with a gap of 0.04, on a curve through the eight plinth fronts; the Moscow end widens into a round plaza of radius 1.6 in red brick `#A32A22`.
- **Function:** `road.make(points) -> Road`; `road.post(i) -> Actor`.
- **Poly budget:** 3,000 for a plinth; 20,000 for the road.

### M10 The card rack (`citydolls.rack`)

- **Form:** an arc of wood of radius 0.80 around the doll's front, 100 degrees wide, 0.05 x 0.05 in section, with a slot of 0.008; wood `#B87A3C`, roughness 0.55.
- **Cards:** `cards.small` cards of 0.17 x 0.232 stand in the slot, 0.19 apart on the arc, up to 8.
- **Motion:** `rack.face(u)`: u 0 turns each card to the doll, u 1 turns each card to the camera (a yaw of 180 degrees about the card's own axis, 0.4 s, `sm`).
  `rack.play(i, t0, to, style)`: section 4.4.
- **Pivot:** the plinth centre. **Poly budget:** 600 without cards.

### M11 The candidate stand and the arm (`worlds.Stand`)

- **Stand:** a wooden block 0.20 x 0.10 x 0.04 with a slot; a number disc of radius 0.035 on its front (cream, a black digit, Oswald); it holds one to three small cards in a fan of 12 degrees.
  Colours: wood `#B87A3C`; the disc of octogen's pick turns cream `#F3E2BD` with a gold rim; the disc of the noisy pick turns red `#C8102E`.
- **Flag:** a pole (radius 0.004, 0.22 high) with a pennant 0.09 x 0.05: cream for the quiet pick, red for the noisy pick; it rises in 0.3 s (`outb`).
- **Arm:** a brass rod 0.22 long on a slide; it pushes a stand 0.30 off its place in 0.25 s (`sm`); the stand tips and falls flat.
- **Function:** `worlds.Stand(n, cards)`, `.flag(colour, u)`, `.fall(u)`. **Poly budget:** 400 each.

### M12 The toy world table (`worlds.World`)

- **Silhouette:** a round toy table, radius 0.16, top 0.02 thick, on one turned leg 0.10 high; total height 0.12.
- **Top:** green felt `mats.FELT` with a brass rim ring (tube 0.006).
- **Seats:** N marks on the rim (N from 2 to 8); at each seat a fan of up to 6 micro cards (0.045 x 0.062, a texture atlas from `cards.small`), face up; our seat has a gold dot.
- **Groove and marble:** a groove ring of radius 0.19 around the top with N cups (cylinders of radius 0.018) numbered 1 to N on a small tab; a brass marble of radius 0.012 (one for each candidate lane, in the lane colour).
  A play-out: the marble makes 1.5 turns in the groove (`inc`) and drops into the cup of the place.
- **Deal:** `World.deal(u)`: the unseen cards arc from the deal cup to the seats in 0.4 s.
- **Rim state:** a grey rim ring (`#7D7F86`) marks a world where a belief rule is off (B04).
- **Function:** `worlds.World(seats, key)`; the hands of a world come from `kit.rng("Bxx.world.N")` or from `game_b11.py`.
- **Origin:** the foot centre. **Poly budget:** 900 each with cards as textured quads; the marbles of a stage are one point object.
- **Three quarters:** a small green table with tiny open hands and a brass ball that runs around it.

### M13 The place ruler (`worlds.Ruler`)

- **Form:** a vertical cream board 0.12 wide, 0.02 thick; its height is 0.25 for each place (1.00 for 4 seats); place 1 is at the top.
  Black tick marks and digits (Oswald 0.07) for each whole place.
- **Line of equal play:** a thin red line across the board at (N + 1) / 2.
- **Slider:** a gold bead of radius 0.035 on a wire at the board's right edge, with a small plate (0.30 x 0.10) that shows the name and the number; `Ruler.set(value, u)` slides it in 0.6 s (`sm`).
- **Sign on top:** "better" with an arrow up.
- **Poly budget:** 500.

### M14 The race track (`fusion.Track`)

- **Silhouette:** a flat toy track 3.00 long (x) and 0.30 deep for each lane; 3 or 4 lanes; a base board 0.04 thick.
- **Lanes:** each lane is a groove 0.04 wide in a board; the quiet track is cream `#F3E2BD` with a brown groove; the noisy track is red `#C8102E` with a gold groove.
- **Start end (left):** a gate with the candidate stand of the lane (sheet M11).
- **Runner:** a wooden hobby horse on a peg: a body (a rounded box 0.12 x 0.04 x 0.07), a neck and head (two tapered boxes), a mane of felt, on a peg in the groove; painted in the lane's colour: lane 1 blue `#1F4E9A`, lane 2 orange `#F08A24`, lane 3 green `#2E8B57`, lane 4 violet `#7A3E9D`.
  It rocks ±6 degrees as it moves.
- **Scale of a step:** after each world a runner moves `0.22 * (N - place) / (N - 1)` divided by the count of shown worlds times 12; so with 12 worlds a runner that is first each time ends at 2.64.
- **Finish end (right):** a ruler strip along the track's far edge with the sign "better" and an arrow to the right; a place plate at each lane end shows the mean place when the race ends.
- **Chutes:** thin brass tubes (radius 0.008) from each world of the rail to the lanes; a marble of the lane colour runs down a chute in 0.25 s.
- **Tie bar:** a gold rod of radius 0.006 that joins two runners while they are twins; it breaks in the middle (two halves fall) when the noise parts them.
- **Function:** `fusion.Track(kind, lanes, at)`, `.run(world_i, places, u)`, `.join(a, b)`, `.finish()`.
- **Origin:** the centre of the base board. **Poly budget:** 6,000 for a track with four runners.
- **Front view:** a long board with coloured horses on pegs; **three quarters:** the chutes come down from the row of small tables behind it.

### M15 The notebook (`notebook.Notebook`)

- **Form:** an open book 0.60 x 0.42 on a stand tilted 55 degrees to the camera; leather cover `mats.LEATHER`, cream pages.
- **Pages:** one tab for each seat at the top edge (coloured as the seat marks of the table); the open page shows a grid of 4 x 9 micro card places (0.045 x 0.062).
- **Marks:** a pinned card is a micro card with a brass pin head (a ball of 0.008); a void is a red stamp bar (0.20 x 0.03) with a card symbol; a discard is a card in the bottom strip, greyed.
- **Motion:** `Notebook.pin(seat, card, t0)`: the card flies from the table to its place in 0.5 s and the pin drops in 0.15 s (`outb`); `.stamp(seat, t0)`; `.turn(seat, t0)`: a page turn of 0.4 s; `.close(u)`.
- **Cover plate (B16, B18):** a brass plate 0.30 x 0.08 on the closed cover.
- **Poly budget:** 2,500.

### M16 The noise top and its tray (`fusion.Top`)

- **Top:** a small spinning top: a double cone of radius 0.02 and height 0.035 on a pin; its skirt has six faces: four cream, two red (2 of 6 is the stage sign for "about 30%").
- **Motion:** it spins for 0.5 s (`inc`, 6 turns) and falls on one face; the face colour comes from the fixed table of the scene.
- **Tray:** a short wooden tray 0.12 x 0.04 with three micro cards beside the seat; on red, one of the three slides out (0.2 s).
- **Poly budget:** 200.

### M17 The pin, the difference rail and the measuring stick (`fusion.Pin`, `fusion.Rail`, `fusion.Stick`)

- **Pin:** a drawing pin: a gold head (a ball flattened to radius 0.035 x 0.02) on a red shaft (radius 0.008, 0.16 long); it comes down 0.5 from above in 0.25 s (`outb`) through the flag into the stand; total height 0.18.
- **Difference rail:** a wooden strip 6.00 long, 0.16 deep, 0.03 thick at y -1.30, with 12 slots 0.50 apart, each under its world of the world rail; a zero line runs along its middle.
  A tile is a box 0.12 x 0.12 with a height of 0.06 for each place of difference: gold `#E2B33C` with "+" when the noisy pick placed better, black `#141012` with "-" when it placed worse, a flat cream disc when both placed the same.
  A tile drops 0.30 into its slot in 0.2 s (`outb`).
- **The mean pointer:** a scale strip 4.00 long at y -1.75 with a zero mark at x -1.50 and ticks at each 0.1 place; 1 place is 3.00 m on this strip.
  The tiles slide down to the strip and merge into one gold bar from zero to the mean (0.8 s, `sm`); a small gold arrow marks its end.
- **The stick:** a brass ruler 0.06 x 0.02 in section; its length is 2 standard errors times 3.00 m; it has an end cap with one notch and the engraved words "2 standard errors"; brass `mats.BRASS`, roughness 0.24.
  It comes down from 0.6 above and lies along the scale strip from zero (0.5 s, `outb`).
  When the bar ends before the notch, the notch glows cream; when the bar passes the notch, the bar's tip glows red.
- **Functions:** `fusion.Rail.drop(i, d, t0)`, `fusion.Rail.merge(u)`, `fusion.Stick.lay(length, u)`.
- **Poly budget:** 1,500 for all three.
- **Three quarters:** a row of small gold and black blocks under the row of tables, and in front one bright bar beside one brass ruler.

### M18 The double clock and the wire tree (`solver.Clock`, `solver.Tree`)

- **Double clock:** a wooden case 0.36 x 0.12 x 0.18 (walnut `#5A3A22`, coat 0.6) with two round faces of radius 0.065 (white, black hands), two brass buttons on top (cylinders of radius 0.02 that go down 0.012), and between the faces a counter window with five digit wheels (cylinders of radius 0.02 with digits) that show the searched positions.
- **Wire tree:** gold wires of radius 0.006 (`mats.RAIL`) that grow from the table: 3 root branches, each with 3, then 2 forks, 4 levels, 0.28 rise for each level, a spread of 2.2 at the top; each fork has a micro card at its joint.
  `Tree.grow(u)` draws the wires level by level (curve bevel end); `Tree.prune(branch, u)` turns a losing branch dark (`#3A2A22`) and folds it down in 0.3 s; one path stays gold and glows (emission 3).
- **Poly budget:** 1,200 for the clock; 8,000 for the tree.

### M19 The transformer (`transformer.Model`)

- **Silhouette:** a glass and wood cabinet 2.60 wide, 1.80 high, 0.60 deep on a workbench of height 0.70; an open front.
- **Token row (bottom, z 0.00 to 0.14 of the model):** a brass rail with 24 tiles, 0.10 apart; a card token is a small card 0.085 x 0.116; a marker token is a cream tile of the same size with one black word in Oswald 0.022 ("HAND", "TABLE", "HISTORY", "ATTACK", "COVER", "SEAT 2"); tile 1 is gold with "CLS".
- **Layers:** two glass shelves (boxes 2.50 x 0.50 x 0.012, alpha 0.25, a brass edge) at z 0.70 and z 1.25; on each shelf 24 wooden beads (balls of radius 0.035, `#B87A3C`), one above each token.
- **Attention threads:** from each of the 24 beads of a shelf, threads go down to the row below: tubes of radius 0.004 to 0.012; the radius is the weight.
  Head 1 is cream `#F3E2BD` and head 2 is red `#C8102E`, flat emissive paint of strength 1.5.
  The model draws only the 3 strongest threads of each bead and each head: 24 x 3 x 2 = 144 tubes a layer.
  `Model.attend(layer, u)`: the threads grow from the bead down in 0.5 s.
- **Feed-forward rings:** a brass ring (radius 0.05, tube 0.006) behind each bead; the bead moves 0.08 back through its ring and returns 10% larger (0.3 s).
- **The answer fan:** from the gold CLS bead of layer 2 one thick gold thread (radius 0.014) rises to a fan of 54 slots at the top (an arc of radius 1.1, each slot a tile 0.04 x 0.055: 52 card faces, "PICK UP", "STOP"); one slot glows.
- **Counter plate:** a brass plate 0.40 x 0.12 on the right side wall: "50,000 parameters".
- **The reader doll:** a plain doll of unpainted light wood (`#D9B88A`, roughness 0.6), 1.20 high (the kit lathe at scale 0.5), with round glasses as two brass rings of radius 0.06 on the face and a painted calm face; it has a card rack.
- **Rig:** the token tiles slide on the rail; the threads have a bevel-end factor; the whole model can fall apart: each part has a paper twin (a flat cream quad of the part's screen size) for the delete.
- **Origin:** the centre of the bench top front edge. **Poly budget:** 40,000 (the threads are the main cost; use 6-sided tubes).
- **Front view:** a row of cards and word tiles at the bottom, two glass floors with wooden beads, and a web of cream and red threads between them that gathers on a few tiles; one gold thread rises to a fan of tiny cards.
  **Three quarters:** the depth of the two shelves shows, the rings stand behind the beads, and the small plain doll with glasses waits at the right.

### M20 The crate, the shelf and the six retired toys (`shelf.py`)

- **Crate:** a wooden crate 0.90 x 0.60 x 0.50 of slats (`#8A5A34`) with a lid on a hinge and a stencil plate 0.50 x 0.14 on the front (black on cream).
- **Paper sheets:** cream quads 0.21 x 0.30 with grey lines; a fall is a fixed set of 40 paths from `kit.rng("B13.paper")`.
- **Shelf:** a board 6.40 x 0.40 x 0.04 at z 0.90 on four brackets; six cloths (felt squares 0.60, grey-blue `#4A5568`) that lift 0.5 and slide back.
- **GRPO toy:** a wide wooden funnel (lathe: radius 0.26 to 0.06, 0.30 high) over three stacked discs (radii 0.20, 0.16, 0.12, each 0.05) in orange `#D2500C`; a brass whistle on a cord.
- **Torpex toy:** a glass ball of radius 0.12 (alpha 0.3, coat 1) in a brass three-leg holder, beside one toy world table.
- **Distilled toy:** a flat steel ruler 0.60 x 0.05 with 55 marks, and a two-arc clock (sheet M24) of radius 0.10.
- **Novichok toy:** a plain grey doll 0.60 high with a hand mirror on a stand (a disc of radius 0.08 with a mirror material) that turns to each seat.
- **Cordite Max toy:** a Warsaw doll at 0.60 high with a paper crown (a cream band with five points and the word "MAX").
- **Belief knobs toy:** a board 0.60 x 0.20 with seven brass knobs (cylinders of radius 0.03) and a needle gauge (a half disc of radius 0.12 with a zero mark).
- **Tiny bots toy:** a matchbox 0.12 x 0.08 x 0.04 with a slot and a paper label.
- **Poly budget:** 1,500 for each toy.

### M21 The paper padlock and the baton (`fake.py`)

- **Paper padlock:** a padlock shape cut from card: a body 0.30 x 0.26 x 0.004 and a shackle arc of radius 0.10, cream paper `#EFE3C2` with pencil lines and the row name in handwriting ("game_locks"); it hangs on a string (a curve of radius 0.003) from the drum rim.
  It tears in two along a zigzag (two halves that fall and flutter, 0.6 s).
  A paper lock casts a thin shadow and swings ±10 degrees: it must read as paper beside the brass of the drum.
- **Baton:** a relay baton of card: a paper tube 0.22 x radius 0.02 with the label "bot_locks"; a sand timer (two glass cones of 0.05 and sand `#D9A441`) stands beside it and runs for the stale time.
- **Poly budget:** 300 each.

### M22 The drawer and the accounts rack (`rows.py`)

- **Drawer (a table of the database):** a brass drawer 0.50 x 0.16 x 0.30 with a label frame on the front (0.30 x 0.07) and a pull knob; it slides 0.30 out of the drum wall in 0.35 s (`sm`).
  Five drawers stand in one column on the Postgres drum for the game: "games", "game_decks", "player_hands", "bot_hands", "game_logs".
- **Row card:** a cream card 0.26 x 0.12 that goes into a drawer; a write is a card that flies from the function doll to the drawer in 0.6 s.
- **Accounts rack (one prop, B18):** a wooden rack 1.30 x 0.30 with seven small drawers in a row (each 0.16 x 0.14 x 0.20) and on each a seat for one small Moscow doll (the M8 doll at scale 0.16, height 0.35) that wears a brass luggage tag (0.07 x 0.035) on a ribbon; the front of drawer 1 shows four lines of text.
  A scroll "bots.c" (a cream strip 0.30 wide that unrolls 0.80) lies over the rack.
- **Poly budget:** 500 for a drawer; 9,000 for the rack with seven dolls (the small dolls use 32 segments).

### M23 The push kite (`fake.Kite`)

- **Form:** a paper diamond 0.16 x 0.22 on a thread (`kit.trip` thread) with a tail of three bows; it carries a mini board of 0.10 (the table cards as micro cards).
- **Fake state:** plain cream paper.
- **Real state:** a number flag on its tip: a brass tag 0.07 x 0.04 with the version digits.
- **Motion:** it flies from the bell tower to a phone on an arc in the time the scene gives; a refused kite stops at the phone's edge, turns grey and drops.
- **Poly budget:** 200.

### M24 The time rail, the size block and the two-arc clock (`timeline.py`)

- **Time rail:** a brass rail 13.0 long on the floor from x -6.5 to 6.5 at y 0.4, with nine stop posts at equal steps of 1.45 (a post 0.50 high with a plate 0.44 x 0.16: the date and the short commit hash) and month bands on the floor in front of the stops of each month (scene B19 gives the places).
  The rail is a list of stops in date order; the distance between two stops shows no length of time.
- **Size block:** a cube of light wood (`#D9B88A`) on a stop; its edge is `0.60 * (bytes_after / bytes_before) ^ (1/3)` after the change and 0.60 before; a ghost of the old size stays as 12 thin brass edge rods (radius 0.004).
  `Block.shrink(u)`: the scale goes in 0.8 s (`smer`) with the base on the floor; a sign plate under it gives the two numbers.
- **Two-arc clock:** a wall clock face of radius 0.26 on a post 0.60 high (white face, a black rim of 0.02); the grey arc is the time before (always 300 degrees), the gold arc is the time after (300 degrees times after / before); one black hand sweeps the grey arc (1.2 s, `inc`) and then the gold arc (in proportion).
- **Functions:** `timeline.Rail()`, `timeline.Block(before, after, at)`, `timeline.Clock2(before, after, at)`.
- **Poly budget:** 4,000 for the rail; 300 for a block; 800 for a clock.

## 6. Facts

Each number and each claim on screen has an id here.
`B/facts.py` holds the same list in the form of `L/facts.py`: `id`, `value`, `unit`, `source`, `status`.

| status | meaning |
|---|---|
| V | the storyboard writer read the source line, or the commit subject and shortstat |
| A | a research agent read the commit body or the file and copied the number; WP0 reads each "A" line again and sets it to "V" |
| D | derived from other facts; the arithmetic is in `facts.py` |
| T | printed by a tool that WP0 writes (section 8); the number stays off the screen until the tool prints it |

### 6.1 The ladder

| id | fact | value | source | status |
|---|---|---|---|---|
| BF01 | cities and bot keys, in tier order | section 1.4 | `C/src/bots.c` 133-247 | V |
| BF02 | km to Moscow | 9,600; 7,500; 6,600; 3,440; 1,660; 1,151; 635; 0 | `C/src/bots.c` 135, 212, 149, 159, 174, 184, 224, 247 | V |
| BF03 | tiers | 1, 3, 5, 6, 8, 9, 10, 11 | same rows | V |
| BF04 | the songs | section 5, sheets M1 to M8 | `C/src/bots.c` 134, 211, 148, 158, 173, 183, 223, 246; the rule "name the piece, never quote its lyrics": line 31 | V |
| BF05 | players at a table | 2 to 8 | `C/FUSION.md` 7 | V |
| BF06 | mean place of an equal player at 4 seats | 2.500 | `C/BLACKPOWDER.md` 86-91 (baseline = (N+1)/2) | V |
| BF07 | Seoul (robusta) at a table of New York bots, 4 seats | 2.469 | `C/BLACKPOWDER.md` 91; 1,000 games, seeds 910001+ | V |
| BF08 | Vienna (blackpowder), same table | 2.199 | `C/BLACKPOWDER.md` 91 | V |
| BF09 | Warsaw (cordite), same table | 2.039 | `C/CORDITE.md` 287-289 (row pc 4) | V |
| BF10 | Moscow against St. Petersburg, same deal, 4 seats | -0.109 places | `C/FUSION.md` 91; 2,016 pairs | V |
| BF11 | St. Petersburg wins heads-up against New York | 92% | `C/FUSION.md` 111 | V |
| BF12 | Madrid (firecracker) at the same table | UNVERIFIED: the repository holds no matrix row for firecracker | - | off screen |

### 6.2 The methods

| id | fact | value | source | status |
|---|---|---|---|---|
| BF20 | `random` and `handwritten` read no game log | `uses_logs = 0` | `C/src/bots.c` 133, 210 | V |
| BF21 | `random_strategy.c` length | 12 lines | `foolish/docs/BOT_IDEAS.md` 38 | A |
| BF22 | first Monte Carlo bot | robusta, 12 May 2026 | commit `ec214164` | A |
| BF23 | robusta against New York bots: 2 seats | 1.244 (equal play 1.500) | `C/BLACKPOWDER.md` 89 | V |
| BF24 | robusta: 6 seats | 3.653 (equal play 3.500) | `C/BLACKPOWDER.md` 93 | V |
| BF25 | robusta: 8 seats | 4.844 (equal play 4.500) | `C/BLACKPOWDER.md` 95 | V |
| BF26 | cause 1: each candidate had its own worlds, 4 to 5 for each at large tables | 4 to 5 | `C/BLACKPOWDER.md` 20-24 | V |
| BF27 | cause 2: about 40 unseen cards with 5 or more opponents | about 40 | `C/BLACKPOWDER.md` 25-26 | V |
| BF28 | blackpowder first commit | 10 June 2026 | commit `fe5ed0d3` | A |
| BF29 | a void holds in 3 of each 4 worlds | 3 of 4 | `C/BLACKPOWDER.md` 46-49; `C/FUSION.md` 10 | V |
| BF30 | each candidate plays the same worlds with the same play-out numbers | common random numbers | `C/BLACKPOWDER.md` 58-63 | V |
| BF31 | blackpowder: 6 seats against New York bots | 3.196 | `C/BLACKPOWDER.md` 93 | V |
| BF32 | the memory check: wrong beliefs in 1,600 games | 0 | `C/BLACKPOWDER.md` 51-53 | V |
| BF33 | the tie-break fix | ties dropped the first candidate; now the last | `C/CORDITE.md` 20-36; commit `f1c5d9c6`, 10 June 2026 | V |
| BF34 | the trace that found it | a 6 of clubs covered with the queen of spades (trump) in place of the 8 of clubs | `C/CORDITE.md` 28-30 | V |
| BF35 | mean place, 4 seats against New York bots, before and after | 2.080 to 1.900 | `C/CORDITE.md` 34-35 | V |
| BF36 | size of the fix | one line | `C/CORDITE.md` 34 | V |
| BF37 | octogen solves exactly: two players left, deck empty, 28 cards or fewer | 28 | `C/OCTOGEN.md` 16-18 | V |
| BF38 | node budgets | 400,000 and 250,000 | `C/OCTOGEN.md` 17 | V |
| BF39 | result against its parent | better in 0.25% to 0.5% of deals, worse in 0 | `C/OCTOGEN.md` 21-23 | V |
| BF40 | cost at 2 seats | about 1.8 times the decision time | `C/OCTOGEN.md` 23 | V |
| BF41 | octogen first commit | 2 July 2026 | commit `5b85ad69` | A |

### 6.3 Fusion

| id | fact | value | source | status |
|---|---|---|---|---|
| BF50 | fusion is octogen with a second race | "octogen whose pick a second, noisy race may overrule" | `C/FUSION.md` 3-6, 12 | V |
| BF51 | the second race uses the same worlds | the world seed depends on the strategy stream and the seat only | `C/FUSION.md` 57 | V |
| BF52 | noise level | 30% of play-out decisions (`FUSION_NOISE` 300 per mille) | `C/FUSION.md` 5, 30 | V |
| BF53 | what the noise plays | a uniform pick from a small set of sensible moves | `C/FUSION.md` 5, 166-185 | V |
| BF54 | twins: the top two candidates score the same in each world | 35% to 53% of decisions | `C/FUSION.md` 45 | V |
| BF55 | octogen's rule at a tie | the earlier candidate in rank order wins; the order is "dump widest, spend cheapest" | `C/FUSION.md` 46 | V |
| BF56 | value of the rank order | about 0.15 places | `C/FUSION.md` 47 | V |
| BF57 | tied share at 6 seats with noise at 1 per mille | 50% to 22% | `C/FUSION.md` 48 | V |
| BF58 | fixed cost of the first fusion | +0.08 places at 4 seats, +0.28 at 6 | `C/FUSION.md` 43, 49 | V |
| BF59 | gain of the noise itself | about -0.15 places at each size | `C/FUSION.md` 49 | V |
| BF60 | the pin | octogen's pick is never culled in the noisy race | `C/FUSION.md` 6, 57 | V |
| BF61 | the bar | more than 2 standard errors of the paired difference (`FUSION_SHADOW` 20) | `C/FUSION.md` 31, 59 | V |
| BF62 | an exact tie never overrules | true at each bar | `C/FUSION.md` 60, 227 | V |
| BF63 | the bar at 1, 2 and 3 standard errors, 4 seats | -0.072, -0.128, -0.077 | `C/FUSION.md` 62 | V |
| BF64 | the same, 6 seats | -0.041, -0.057, -0.031 | `C/FUSION.md` 62 | V |
| BF65 | fusion against octogen, same deal, 2,016 pairs a cell | 2: -0.164; 3: -0.144; 4: -0.109; 5: -0.099; 6: -0.073; 7: -0.100; 8: -0.009 | `C/FUSION.md` 87-95 | V |
| BF66 | 95% intervals of BF65 | 0.025, 0.039, 0.043, 0.043, 0.064, 0.062, 0.062 | same | V |
| BF67 | the first fusion at 4 seats, same seeds | +0.006 | `C/FUSION.md` 91 | V |
| BF68 | pairs with the same result as octogen | 56% to 67% (first fusion: 33% to 50%) | `C/FUSION.md` 99 | V |
| BF69 | cost | 2.3 to 2.8 times octogen's time for a move | `C/FUSION.md` 118-123 | V |
| BF70 | ms for a move at 4 seats, octogen and fusion | 3.6 and 8.9 | `C/FUSION.md` 121 | V |
| BF71 | live as Moscow | 29 October 2026 | `C/FUSION.md` 11, 305-307 | V |
| BF72 | the shadow measured | 31 October 2026 | `C/FUSION.md` 80 | V |
| BF73 | dropped variants | separate noise stream; unfinished play-out scored middle; half the worlds; noise 500 per mille; tie bands 0.02 and 0.05 | `C/FUSION.md` 67-76 | V |
| BF74 | the idea came from an outside bot, kestrel | 1.71 against 1.43 points a game | `C/FUSION.md` 130-131 | V (off screen) |
| BF75 | the replayed decision of B11: `.seed`, `.move`, `.worlds`, `.pinned`, `.noisy`, `.diff`, `.bar`, `.twins_move` | section 8.1 | tool `B/tools/fusion_facts/` | T |
| BF76 | example case A of B10 (12 worlds): differences +1, 0, 0, +1, -1, 0, +1, 0, 0, -1, 0, +1 | mean 0.17; 2 standard errors 0.41; kept | `facts.py`: mean = 2/12; sd = sqrt((6 - 12 * 0.0278) / 11) = 0.718; se = sd / sqrt(12) = 0.207 | D |
| BF77 | example case B of B10: differences +1, +1, 0, +1, +1, 0, +1, +1, 0, +1, 0, +1 | mean 0.67; 2 standard errors 0.28; changed | `facts.py`: mean = 8/12; sd = sqrt((8 - 12 * 0.4444) / 11) = 0.492; se = 0.142 | D |
| BF78 | example case C of B10: twelve times 0 | mean 0; kept | BF62 | D |

A positive difference in BF76 to BF78 means that the noisy pick placed better in that world.

### 6.4 Bots that left

| id | fact | value | source | status |
|---|---|---|---|---|
| BF80 | first C transformer | 10 May 2026, 23 files, 3,714 lines | commit `eb903200` | V |
| BF81 | shape at its end | 2 layers, 2 heads, width 64, feed-forward 128 | `ff0ff3b8~1:cnitro/src/nn.h` 13-17 | V |
| BF82 | parameters | about 50,000 | `ff0ff3b8~1:cnitro/HANDOFF.md` 8 | V |
| BF83 | tokens | 79 kinds; a sequence of up to 192 | `ff0ff3b8~1:cnitro/src/tokenize.h` | A |
| BF84 | what a token is | one card (suits turned so that trump is fixed), or a marker: role, hand, table, history, seat | same file; commit `09df7cee` | A |
| BF85 | the answer comes from the first position (CLS), one card at a time | 54 actions: 52 cards, pickup, stop | `nn.h` 112; `tokenize.h` | A |
| BF86 | training | 80,000 espresso self-play games, 5 epochs, about 2.3 h | `HANDOFF.md` 8-10 | V |
| BF87 | result heads-up | 96.2% against random; 40.4% against espresso | `HANDOFF.md` 16-17 | V |
| BF88 | the C code is deleted | 11 June 2026; 44 files; 12,574 lines removed | commit `ff0ff3b8` | V |
| BF89 | the TypeScript side is deleted | 7 July 2026; 3,701 lines removed | commit `3eb63b3c` | V |
| BF90 | the reason in the repository | "Both ML tracks plateaued below the handwritten ceiling" | `C/README.md` 131-136 | A |
| BF91 | GRPO network ("dynamite") | about 2.4 million parameters; 82% of handwritten's moves copied | commit `a8354745`, 11 May 2026 | A |
| BF92 | GRPO wins against handwritten, 200 games | 15%, 9%, 5.5%, 7.5% at 2, 4, 6, 8 seats | same commit | A |
| BF93 | torpex: a value network inside the Monte Carlo search | 123,000 parameters; +0.473 places worse at 4 seats | `eb46abc9~1:foolish/c/TORPEX.md` 32-38 | A |
| BF94 | torpex's verdict | "learning loses to simulation in this game" at this compute scale | same file, line 60 | A |
| BF95 | distilled: a linear copy of cordite | 255 times faster; mean place 3.23 where 2.5 is level | `C/CORDITE_RESEARCH.md` 179-193; commit `b38db9db`, 4 July 2026 | A |
| BF96 | novichok: a bot that sees each hand (research) | at 3 or more seats it stays below octogen | `eb46abc9~1:foolish/c/NOVICHOK.md` 1-27; `C/OCTOGEN.md` 167-169 | A |
| BF97 | semtex, torpex and novichok are deleted | 11 October 2026; 4,573 lines removed | commit `eb46abc9` | V |
| BF98 | `cordite_max` | a flat world budget; about half the worlds at 6 to 8 seats | `C/src/bots.c` 122-129 | V |
| BF99 | belief knobs tried on fusion | 7 knobs; 0 proven gains; PR #456 closed | `C/RETRO_BELIEF.md` 3-5, 194-198 | A |
| BF100 | Tiny Durak Bots | "parked for later. Nothing here is built." | `foolish/docs/BOT_IDEAS.md` 3-6 | A |
| BF101 | the bot that asked a hosted language model | removed from play 10 January 2026 ("slow issue"); file deleted 16 July 2026 | commits `af390a25`, `6df96452` | V |

### 6.5 Fake consistency and real consistency

Old Supabase paths are at the repository root (`supabase/...`).

**The fake side.**

| id | fact | value | source | status |
|---|---|---|---|---|
| BF110 | the bot loop's lock: a row in `bot_locks` | 17 July 2025 | commit `952bee40` "better locking for the bot loop" | V (subject) |
| BF111 | the game's lock: a row in `game_locks`; insert to take, delete to release | 19 July 2025; 9 tries, sleep 100 ms times the try | commit `a61b4207`; `956918be2:supabase/functions/_shared/utils.ts` 108-124 | V (subject); A (lines) |
| BF112 | a game lock older than 10 s is deleted and taken by the next caller | 10 s | same file, about 47-60 | A |
| BF113 | "The table-row locks were advisory and unfenced: a stale lock could be stolen while its holder was still writing" | quote | commit `5ebe11c8` body, lines 1-2 | V |
| BF114 | the bot lock leaked when the runtime killed the function | stale for 150 s; the runtime killed at about 15 s | commit `093cb0bd`, 16 June 2026, "fix the ~5-min deadlock" | V (subject); A (body) |
| BF115 | the game was saved as 5 tables in 5 separate transactions | 5 | commit `5ebe11c8` body, lines 2-3 | V |
| BF116 | a reader saw a half-applied state and replayed a move | "two 4 of spades on the table" | commit `5ebe11c8` body, lines 3-4 | V |
| BF117 | a browser tab's poll each 5 s drove the bots; a quiet tab stalled a bots-only game | about 7 min | commit `73b659b6` body, 16 June 2026 | A |
| BF118 | stuck games before that | "fix for deadlock bot situation" (14 July 2025); "quick bot bump method to get stuck games out of a rut" (20 July 2025) | commits `3691f40d`, `1d05bb4c` | A |
| BF119 | pushes had no order number; with reordered pushes a screen showed a phantom card | 80 of 80 runs; the table stayed wrong in 68 of 80 | `caaa41d5:tests/stress/FINDINGS_CLIENT.md` | A |
| BF120 | pushes that arrived older than the screen's state, at 120 ms and 250 ms of network delay | 949 and 1,620 in 6 games | `caaa41d5:tests/stress/FINDINGS.md` 55-56 | V |
| BF121 | the belief bots ran blind on the server: the loop gave them an empty log | 8 July 2026 | commit `3b6b6fd1` body, line 3 | V |
| BF122 | a bot move depended on what the server instance did before | self-test red for 6 brains: random, robusta, firecracker, gunpowder, cordite, octogen | commit `31e7e59b`, 17 September 2026; `docs/ARCHITECTURE_AS_A_PATTERN.md` 355 | V (doc); A (names) |
| BF123 | a table of random bots repeated one board for good | found at 4, 5, 6 and 7 seats in 40 seeds for each seat count | commit `4fef3fe1`; `ARCHITECTURE_AS_A_PATTERN.md` 356 | V |
| BF124 | two rule sets (TypeScript and C) disagreed: the screen offered an attack that the kernel refused | - | `foolish/docs/RULES_DUPLICATION_FINDINGS.md` 28-44 | A (off screen) |
| BF125 | the ids of the bot accounts, if derived from names | 49 duplicate rows | `foolish/server/src/store/bot_seed.c` 10-12 | V |

**The real side.**

| id | fact | value | source | status |
|---|---|---|---|---|
| BF130 | a version number on the game row; one transaction for all tables; `WHERE version = expected` | 16 June 2026 | commit `5ebe11c8` "replace game_locks/bot_locks with optimistic version CAS + bot lease"; migration `20260616030000_cas_concurrency.sql` | V |
| BF131 | the stress test on real Postgres | 0 card faults in about 25,000 committed moves; about 6,000 conflicts, each one done again | `caaa41d5:tests/stress/FINDINGS.md` 12 | V (25k); A (6k) |
| BF132 | each push carries the version; a screen drops a push that is no newer than its state | 18 June 2026 | commit `caaa41d5` subject | V |
| BF133 | wrong tables after that fix | 0% in each test cell (before: up to 98%) | `caaa41d5:tests/stress/FINDINGS_FIX.md` 47, 50 | V (0%); A (98%) |
| BF134 | the logs go into the same transaction | 2 July 2026 | commit `9a341551` subject | V |
| BF135 | a clock in the database wakes the bots; a lease with a token and a time limit replaces the bot lock | each 10 s; lease 25 s | commit `73b659b6`; `8ca788b16:supabase/functions/_shared/bot_actions.ts` 39; migration `20260616040000_bot_heartbeat_cron.sql` 26-31 | V |
| BF136 | the whole table in the C kernel: load, act, commit, bot drive | 17 September 2026 | commits `b42c6df7`, `5b665ade`; TypeScript game deleted in `bc7f31cf` | A; V (`bc7f31cf`) |
| BF137 | the kernel refuses a move that was made for an earlier round | `TABLE_STALE_ROUND` | commit `58d27b2e`, 13 July 2026; `C/src/table.h` 44, 60-64 | A |
| BF138 | a bot decision is a function of the stored row and the deal seed | 17 September 2026 | commit `cfc48115` subject | V |
| BF139 | the seed also takes the length of the game's log, so a board cannot repeat | 3,520 test positions | commit `4fef3fe1` subject; `ARCHITECTURE_AS_A_PATTERN.md` 357-358 | V |
| BF140 | a game's pushes go out in its commit order | 15 October 2026 | commit `0c73c837` subject | V |
| BF141 | the journal: a move is a few coded bytes appended to a segment | 19 October 2026; 26 bytes for a one-card move | commit `a2412588` subject; `L/facts.py` F98 | V |
| BF142 | each acknowledged move survives a kill of the server | 6 rounds of kill -9; the recovered game equals the acknowledged game | test `every_acknowledged_move_survives_a_sigkill`, `foolish/server/test/unit_journal.c` 465 | A |
| BF143 | a replay rebuilds the board that the engine finished on | 0 of 10,000 games differ; before the fix 196 of 9,988 | commit `cca6c8b1`, 17 October 2026, subject and body | V |
| BF144 | the bot memory is one block, built from the log one record at a time | 31 October 2026; 1,024 bytes | commit `00704895`; `foolish/docs/BOT_MEMORY.md` 1, 17-20, 29 | V |
| BF145 | the block is stored in the game row (section 1 of the state blob) | - | `BOT_MEMORY.md` 25, 44 | V |
| BF146 | the bot behaviour gate, with a reload at each 7th step | 0 differences in 50,438 moves and 41,586 rows, on 2 builds | `BOT_MEMORY.md` 96-109 | V |
| BF147 | a belief never holds a card that is outside the deck | 2,105 games, 53 million cards, 0 fake | commit `1309b7ca`, 1 November 2026 | A |
| BF148 | one bot registry owns names, ids and cities | 29 October 2026 | commit `17b09a7a` | V |
| BF149 | accounts for each seeded city; cities; accounts | 7; 8; 56 | `C/src/bots.h` 13; `C/src/bots.c` 76-78 | V |
| BF150 | name form; "%" is reserved for bots | "%Moscow 1" to "%Moscow 7" | `foolish/server/src/store/bot_seed.c` 3-4, 15-16 | V |
| BF151 | the id of "%Moscow 1"; the start rating | `2c58c4a2-a254-4a75-a465-db25fce8de79`; 1,000 | `C/src/bots.c` 248; `C/src/table.h` 682 | V |
| BF152 | the seed adds only the ids that the database lacks, at each start | 29 October 2026: 14 accounts renamed, 7 added, 49 rows kept | `C/FUSION.md` 308-313 | V |
| BF153 | honest limit: the journal makes no disk sync for each move by default | "a process crash keeps the page cache, an OS crash may not" | `foolish/server/src/store/journal.h` 7-10; `L/facts.py` F99 | A |

### 6.6 Size and speed

Each row shows one commit's own before and after.
The machines and builds differ between rows; the film shows each stop alone.

| id | date | commit | fact | value | source | status |
|---|---|---|---|---|---|---|
| BF160 | 10 June 2026 | `439412a3` | compact worlds: the copy of a world in the hot loop | about 8 times smaller | `C/CORDITE.md` 38-44 | V |
| BF161 | 12 June 2026 | `98cfbbc9` | bitboard play-outs: a state of about 200 bytes | about 4 times the play-outs | commit body; `C/CORDITE.md` 81-128 | A |
| BF162 | 4 July 2026 | `eb8e0b32` | the race stops early on a clear lead | about 900 to about 50 worlds | `C/src/bots.c` 100-103 | V |
| BF163 | 4 July 2026 | `eb8e0b32` | cordite in wasm, one decision | 2,008 to 1,410 µs | commit body | A |
| BF164 | 6 July 2026 | `dbf0cfe3` | wasm memory of the bot modules | 56 MB to 10 MB | commit subject | A |
| BF165 | 7 July 2026 | `b3bdd5f6`, `58089d10` | `bots.wasm` as shipped | 299 KB to 155 KB to 47 KB | commit subjects and bodies | A |
| BF166 | 9 July 2026 | `cbf60174` | `bots.wasm` linear memory | 64 to 18 pages (4 MiB to 1.13 MiB) | commit body; `foolish/docs/WASM_L1_BUDGET.md` 44-51 | A |
| BF167 | 9 to 10 July 2026 | `39fd171e`, `eed82782` | the solver's table | 1 MiB to 128 KiB to 32 KiB; decisions about 6% faster; 0 changed results in 3,000 games | commit bodies; `WASM_L1_BUDGET.md` 281 | A; V (`eed82782` subject) |
| BF168 | 11 July 2026 | `665a1c46` | LEAFBOOK: a book of solved ends | 2.6 KiB; p50 about 64 to about 56 ms | commit subject and body; `C/LEAFBOOK.md` 10, 34-35 | A |
| BF169 | 17 September 2026 | `bc7f31cf` | the TypeScript game shape and its bots are deleted | 15,488 lines removed | shortstat | V |
| BF170 | 29 October 2026 | `17b09a7a` | the browser links only the brains that a named bot can run | two more brains cost +5.1 KB gzip; the research brains cost the phone +62 KB of code and +335 KB of data | `C/src/bots.c` 57-67, 255-262 | V |
| BF171 | 9 November 2026 | `d0680469` | the resident of a game whose seats read no memory | 2,016 to 992 bytes; RSS at 4,096 games down 3.0 MiB | `BOT_MEMORY.md` 82-83, 127, 172-176 | V |
| BF172 | 19 December 2026 | `422d8265` | a game with only bots plays at bot speed | animations at 2/5 of their time; the server had waited 300 ms for each bot move | commit subject; body | V (subject); A (numbers) |
| BF173 | 31 October 2026 | `852aef9f` | `web.wasm` | 102,188 bytes raw, the same with and without fusion | `C/FUSION.md` 246 | V (off screen) |

## 7. Scenes

Times in a scene table are seconds from the scene start.
`B/story.py` owns the times and the words, and it wins where a table differs.
Positions are `(x, y, z)` in metres in the rig frame of section 4.1; a position with two values is on the floor.
Each scene lists: what the viewer must know, the stage, the light, the beats, the stills and the gate risks.

### B01 The road to Moscow (0:00, 34 s) - Opus, BP-B

**The viewer must know at the end:** eight bots, each one a city; the post gives the km to Moscow; a lower mean place is a stronger bot.

**Stage.**

| object | make | place | size | note |
|---|---|---|---|---|
| the road | `road.make(points)` (M9) | through the eight plinth fronts | tiles 0.50 x 0.30 | cream tiles; the plaza at Moscow |
| the eight dolls on plinths | `citydolls.make(i)`, i 0 to 7 (M1 to M8) | x = -6.30 + 1.80 * i; y = 1.00 - 0.02 * (x + 6.3)^2 / 4 for i 0 to 6 (a shallow arc); Moscow at (6.30, -0.20) | height 1.40 | each yawed 12 degrees toward the stage centre |
| the km posts | `road.post(i)` | at each plinth (M9) | 0.45 high at this scale | they turn to the camera |
| the mother doll | `dolls.Doll(0)` painted as M8, without hat | (0, 0.2) | height 2.40 | it holds the eight dolls at the start |
| the card table | `props.Board` on a turned leg | (0, -1.60) | radius 0.60, top at z 0.55 | green felt; a fan of 6 cards face up |
| the strength table | `worlds.World(4, "B01")` scaled 3.0 | (-4.50, -1.30) | radius 0.48 | four seats, three small New York dolls (0.35 high) at three of them |
| the place ruler | `worlds.Ruler(4)` (M13) | (-3.55, -1.30, 0) | 1.00 high | line of equal play at 2.5 |
| the pair rail | `fusion.Rail` at 40% (M17) | (5.00, -1.60) | 2.4 long | 12 slots; used from 26 s |

**Light:** amber (section 4.6).

**Beats.**

| t | motion | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 1.5 | From black. The mother doll stands closed; the card fan on the table opens (0.6 s, `sm`). | hold (0, 22, 11.5, (0, 0.2, 0.7), 30) | CENTRE 0.6: "Durak: a card game for 2 to 8 players." | folk tune of the long cut, bar 1 |
| 1.5 to 6.0 | The mother doll opens (`open`, 0.7 s). The eight dolls `hop` out one after the other, 0.45 s apart, each from (0, 0.2, 1.0) to its plinth in one arc (h 1.2, 0.9 s in the air), in road order from Miami to Moscow. Each plinth and landmark rises from the floor 0.3 s before its doll lands (scale z 0 to 1, `outb`). The mother doll closes at 5.2 and sinks into the floor (scale to 0 by 6.0, `sm`). | push in 8%: to (0, 22, 10.6, (0, 0.2, 0.7), 30) by 6.0, `smer` | CENTRE2 2.2: "On foolish.cards you can play against eight bots." | one wooden knock for each landing, pitches rising |
| 6.0 to 16.0 | The camera rides the road. As the camera passes doll i (at 6.6 + 1.2 * i), its km post turns to the camera (0.3 s), its song plate shows for 2 s, and the doll does its signature gesture (model sheets). | a glide: (-28, 18, 6.0, doll 0, 34) at 6.6 to (24, 18, 6.0, doll 7, 34) at 15.4, `inc` in the middle, `smer` at both ends; rest to 16.0 | TITLE 6.2: "The road to Moscow"; CAP 6.4: "Each bot has a city. The post gives the distance to Moscow."; posts: "{BF02} km" for each; plates: the city names; song plates as in BF04 | each city motif for 1.2 s, cross-faded |
| 16.0 to 26.0 | The camera goes to the strength table. At 17.0 the ruler's slider rests at 2.500. Seoul's small copy (0.35) hops to the fourth seat at 18.0; the slider goes to 2.469 (0.6 s). At 20.2 Vienna's copy replaces it (the first hops off to the left); slider to 2.199. At 22.4 Warsaw's copy; slider to 2.039. Each time the toy table deals and one marble runs (1.0 s). | (-22, 26, 5.2, (-4.2, -1.3, 0.5), 36) by 17.0; hold | CAP 16.2: "Strength is the mean place over many games. Lower is better."; NUM1 18: "{BF06}", label "an equal player, 4 seats"; slider plate: "Seoul {BF07}", then "Vienna {BF08}", then "Warsaw {BF09}"; NOTE 18: "1,000 games each, against three New York bots" | a bead click for each number |
| 26.0 to 34.0 | The camera goes to the Moscow plaza. Small copies of St. Petersburg and Moscow (0.35) stand at one toy table (M12, scale 3.0, at (4.40, -1.30)). St. Petersburg plays a deal (1.2 s); the cards slide back into the deck (rewind, 0.5 s); Moscow plays the same deal from the same seat (1.2 s). On the pair rail 12 tiles drop, one each 0.2 s from 29.0: 5 gold, 3 black, 4 blank (a fixed pattern in `story.py`). | (20, 24, 5.0, (4.7, -1.4, 0.4), 36) by 27.0, `smer`; hold to 34.0 | CAP 26.2: "The top two play the same deals in the same seat."; NUM2 28: "{BF10}", label "places, Moscow against St. Petersburg, 4 seats"; NOTE 28: "2,016 pairs of games"; tile legend on the rail: "better", "the same", "worse" | two soft chords; tile clicks |

**Stills:** 3.5 (do all eight plinths read as different cities?), 9.0 (is the km post readable beside the doll?), 20.5 (does the ruler read "higher is better"?), 30.0 (are the two dolls and the tile rail in one frame?).
**Gate risks:** G4: the km posts can cross the TITLE zone during the ride; keep the ride's elevation at 18 and the posts under y 2.6 of the lettering frame. G3: the slider plate behind a doll's landmark; the ruler stands in front of the plinth row.
**Sources:** BF01 to BF10.
**Border out:** dip to black (the camera move to B02 is a new shot).

### B02 Dice and a rulebook (0:34, 24 s) - Sonnet, BP-C

**The viewer must know at the end:** Miami picks any legal move; New York follows fixed rules that a person wrote; both look only at the table now.

**Stage.**

| object | make | place | size | note |
|---|---|---|---|---|
| Miami | `citydolls.make(0)` | (-1.90, 0.20) | 2.20 | yaw +14 |
| New York | `citydolls.make(1)` | (1.90, 0.20) | 2.20 | yaw -14 |
| the game table | `props.Board` on a leg | (0, -1.30) | radius 0.70, top z 0.55 | one attack card lies on it: the 6 of hearts; trump mark: spades |
| Miami's rack and hand | M10 | at Miami's plinth front | 5 cards | 7 of hearts, 9 of clubs, king of spades, 6 of clubs, jack of diamonds |
| three stands | `worlds.Stand` (M11) | (-1.90 ± 0.30, -1.05, 0.60) | - | "1" the 7 of hearts, "2" the king of spades, "3" a plate "take the cards"; hidden until 2 s |
| the dice cup | M1 prop | (-1.25, -0.55, 0.12) | - | on Miami's plinth |
| the rulebook with the marquee | M2 prop | (1.25, -0.55, 0.12) | 0.34 wide | tilted 20 degrees to the camera |

The stage holds no other doll.
The legal moves of Miami's hand against the 6 of hearts are fixed in `story.py`: cover with the 7 of hearts, cover with the king of spades (a trump), or take the cards.

**Light:** amber.

**Beats.**

| t | motion | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 2.0 | From black. Both dolls idle. Song plates under both for 2 s. | hold (0, 24, 6.6, (0, 0, 0.8), 34) | TAG: "Miami"; TITLE: "Dice and a rulebook" | Miami motif |
| 2.0 to 6.0 | Miami's rack turns to the camera (`rack.face`, 0.4 s). Three stands rise 0.15 in front of the rack (0.3 s each, 0.2 s apart): "1" the 7 of hearts, "2" the king of spades, "3" a small plate "take the cards". | to (-14, 24, 5.2, (-1.7, -0.5, 0.7), 36) by 3.0 | CAP 2.2: "Miami lists the legal moves and rolls a die."; plate at the stands: "legal moves" | three wooden ticks |
| 6.0 to 11.0 | Miami shimmies (signature). The cup tips 80 degrees (0.3 s, `sm`); one die rolls 0.35 along the plinth (0.7 s, 2.5 turns) and stops with the face "2" up (`kit.rng("B02.die")` fixed to 2). Stand 2 slides forward 0.12. The king of spades flies to the table with Miami's flick (section 4.4) and covers the 6. Stands 1 and 3 sink. | hold; push 6% | CAP 6.6: "It plays the move that the die names. Here: a king of trumps on a six."; sign at the die: "2 of 3" | dice in a cup; a card slap |
| 11.0 to 15.0 | Rewind 0.6 s: the king goes back to the rack along its path, the 6 is uncovered. The same hand slides along the floor to New York's rack (1.0 s, `sm`). The marquee bulbs chase one time. The rulebook's first rule line lights; the pencil hops to it. | to (14, 24, 5.2, (1.7, -0.5, 0.7), 36) by 12.5, `smer` | TAG 11: "New York"; CAP 11.2: "New York gets the same hand. It follows rules that a person wrote."; plate: "handwritten rules" | New York motif; a pencil tick |
| 15.0 to 21.0 | Rule 1 lights and the three stands rise as before. The pencil ticks rule 1: stand 3 ("take the cards") sinks. The pencil ticks rule 2: stand 2 (the trump) sinks. Stand 1 stays. New York nods; the pigeon bobs. The 7 of hearts flies with New York's slap and covers the 6. | hold; push 6% | CAP 15.2: "Rule 1: cover when you can. Rule 2: use the lowest card and keep the trumps."; sign at the book: "rule 1", "rule 2" | two pencil ticks; a loud card slap |
| 21.0 to 24.0 | Both dolls idle. A thin gold line runs along the floor from New York's plinth off the stage to the right (toward the later dolls), 1.5 s. | pull back to (0, 24, 6.6, (0, 0, 0.8), 34) by 22.5 | CAP 21.2: "Each stronger bot is measured against New York." | one bar of the folk tune |

WP0 checks the two rule lines against the comment and the code of `C/src/handwritten_prod_strategy.c` and corrects the caption words; the picture (lowest card that is no trump) follows `C/CORDITE.md` 249-252.
**Stills:** 4.5 (three stands and the hand readable), 8.5 (die face and the played king), 18.0 (the lit rule line and one stand left).
**Gate risks:** G4: the stands' number discs against the CAP zone; the stands stay above y -2.6 of the lettering frame. G3: New York's crown rays in front of the rulebook at azimuth 14; the book stands 0.65 to the doll's right.
**Sources:** BF20 (BF21 stays off the screen).
**Border out:** dip to black.

### B03 Many worlds (0:58, 30 s) - Opus, BP-C

**The viewer must know at the end:** Seoul cannot see the other hands, so it deals possible worlds and plays each one out; with many players each move got few worlds of its own, and the bot fell below an equal player.

**Stage.**

| object | make | place | size | note |
|---|---|---|---|---|
| Seoul | `citydolls.make(2)` | (-2.60, 0.90) | 2.20 | yaw +18 |
| Madrid | `citydolls.make(3)` | (3.40, 1.10) | 2.20 | yaw -22; dim (60% light) until 24 s |
| the game table | `props.Board` with seat marks | (0, -1.50) | radius 0.75, top z 0.55 | 2 seats at 0 s; 6 seats from 14 s; 8 from 19 s (seat marks and card backs appear) |
| the deal cup | a leather cup (M1 cup at 1.5) | (-1.20, -0.20, 0) | 0.21 high | holds the unseen cards |
| world sets | `worlds.World(n, key)` (M12) | set A: 8 tables on an arc of radius 1.6 around (-0.9, 0.4), z 0.9, tilted 30 degrees to the camera; set B: the same around (0.9, 0.4) | radius 0.16 | set A belongs to stand 1, set B to stand 2 |
| two stands | `worlds.Stand` | (-0.45, -0.70, 0.60), (0.45, -0.70, 0.60) | - | the two candidates |
| a mini track | `fusion.Track("plain", 2)` at 40% (M14) | (0, -0.25, 0.60) | 1.2 long | two horses |
| the place ruler | `worlds.Ruler(n)` (M13) | (2.10, -0.90, 0) | 0.50 high at 2 seats; it grows to 1.50 at 6 and 2.00 at 8 | line of equal play |
| the unseen heap | `cards.Swarm` | (-1.20, -0.20, 0.25) | up to 40 cards | grows at 14 s |

**Light:** amber.

**Beats.**

| t | motion | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 3.5 | From black. Seoul's rack faces the camera. At the game table the other seat's cards are face down. | hold (0, 26, 6.4, (0, -0.4, 0.7), 34) | TAG: "Seoul"; DATE: "12 May 2026"; TITLE: "Many worlds"; CAP 0.6: "Seoul cannot see the other hands." | Seoul motif |
| 3.5 to 7.0 | Seoul makes its two quarter turns. The cup tips; cards arc to one toy table (the first of set A) and land face up (`World.deal`, 0.4 s). One marble makes 1.5 turns and drops into cup "1" (1.0 s). | to (-8, 28, 4.6, (-0.9, 0.3, 0.8), 38) by 4.5 | CAP 3.6: "It deals one possible world and plays it to the end."; plates: "a world", "a play-out" | a marble roll; a cup knock |
| 7.0 to 14.0 | The other seven tables of set A deal in a wave (0.15 s apart). Stand 1's marbles run in all eight; horse 1 moves after each. Then set B (eight other tables, with other cards: a blue card back) deals and runs for stand 2; horse 2 moves. Horse 1 ends 0.5 ahead. Stand 1 slides forward; its card flies to the game table in two beats. The ruler slider goes to 1.244. | to (0, 30, 6.6, (0, -0.2, 0.6), 32) by 8.0; hold | CAP 7.2: "For each move it plays many worlds and takes the best mean place."; NUM1 9.5: "{BF23}", label "mean place at 2 seats (equal play: 1.500)" | marbles; a soft bell |
| 14.0 to 19.0 | The game table grows to six seats: four more seat marks and four more fans of card backs slide in (0.8 s). The unseen heap beside the cup grows to 40 cards. Sets A and B shrink to four tables each (four tables of each set sink, 0.5 s). | pull back to (0, 34, 8.4, (0, 0, 0.5), 30) by 15.5 | CAP 14.2: "With six seats, about 40 cards are unseen."; CAP 17.0: "Each move got 4 or 5 worlds of its own."; sign at the heap: "about 40 unseen cards" | a low hum |
| 19.0 to 24.0 | The same decision runs two times with two fixed deals (`kit.rng("B03.setA")`, `kit.rng("B03.setB")`): in run 1 horse 2 ends ahead; the horses reset (0.3 s); in run 2 horse 1 ends ahead. A small sign over the track flips: "run 1", "run 2". The ruler grows to 6 places and its slider sits at 3.653, under the red line at 3.5; then to 8 places and 4.844 under 4.5. | hold | CAP 19.2: "With so few worlds, luck picked the move."; NUM1 19.6: "{BF24}", label "at 6 seats (equal play: 3.500)"; NUM2 21.4: "{BF25}", label "at 8 seats (equal play: 4.500)" | thin marbles; two low notes |
| 24.0 to 30.0 | The light on Madrid comes up. Madrid spins and stamps; its fan snaps open with one toy table on each of four ribs; four firecrackers pop in the rhythm of four marbles. Its own slider on the same ruler lands beside Seoul's. Both dolls `tilt` -4 degrees (heads down). | to (16, 26, 7.4, (1.2, 0.4, 0.8), 34) by 25.0 | TAG 24: "Madrid"; CAP 24.2: "Madrid plays the worlds out with another rule. It stalled the same way." | Madrid motif; a fan snap; four paper pops |

The Madrid slider shows no number (BF12 is unverified); the caption carries the claim, which rests on `C/BLACKPOWDER.md` 16-19 (read).
**Stills:** 5.5 (one world with open hands and a marble), 12.0 (two sets of tables in two card-back colours), 22.0 (the slider under the red line).
**Gate risks:** G3: set B hides Madrid before 24 s; set B's arc ends at x 2.4. G4: the ruler plate against NUM2; the ruler stands at x 2.10, left of the NUM zone in the frame of the wide key.
**Sources:** BF22 to BF27.
**Border out:** dip to black.

### B04 The notebook (1:28, 30 s) - Opus, BP-D

**The viewer must know at the end:** Vienna writes down what each seat showed, deals only worlds that agree with the notebook, and lets each move play the same worlds.

**Stage.**

| object | make | place | size | note |
|---|---|---|---|---|
| Vienna | `citydolls.make(4)` | (-3.00, 0.80) | 2.20 | yaw +20; the baton on its stand at the doll's right |
| the notebook | `notebook.Notebook(4)` (M15) | (-1.60, -0.30, 0.75) on a music stand | 0.60 x 0.42 | open at seat 3 |
| the game table | `props.Board`, 4 seats | (0.20, -1.50) | radius 0.75 | seat marks in four colours; three small plain dolls (0.35, grey-blue, cream, wine) at seats 1 to 3 |
| the world rail | 8 `worlds.World(4, key)` on a brass rail | x from 0.10 to 3.60, pitch 0.50, y 0.90, z 0.90, tilted 30 degrees | - | `kit.rng("B04.world.N")` |
| three stands | `worlds.Stand` | x 0.90, 1.50, 2.10; y -0.55; z 0.60 | - | three candidates |
| a mini track | `fusion.Track("plain", 3)` at 60% | (1.85, -0.05, 0.60) | 1.8 long | three horses |
| the place ruler | `worlds.Ruler(6)` | (3.90, -1.10, 0) | 1.50 high | used at 25 s |

**Light:** amber, with a warm spot (`#FFE2B0`, 0.4) on the notebook.

**Beats.**

| t | motion | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 4.0 | From black. A round at the game table: seat 3's doll fails to cover and three cards slide to its place (0.8 s). Vienna bows; the baton taps two times. | (-12, 26, 6.2, (-0.9, -0.6, 0.7), 36) | TAG: "Vienna"; DATE: "10 June 2026"; TITLE: "The notebook"; CAP 0.6: "Vienna writes down what each seat showed." | Vienna motif (Lacrimosa, 2 bars); a baton tap |
| 4.0 to 9.0 | `Notebook.pin` three times, 0.5 s apart: the three picked-up cards fly to the page of seat 3 and get pins. The Riesenrad turns one cabin step for each. | to (-14, 26, 4.2, the notebook, 40) by 5.0 | CAP 4.4: "A seat that picks up cards holds them. They are pinned."; plate: "card memory" | a pen scratch; three pin clicks |
| 9.0 to 15.0 | Seat 2's doll cannot cover a 9 of hearts and takes it. The notebook turns to seat 2 (`turn`); a red stamp lands: a 9 of hearts with a bar. Four worlds of the rail deal (0.3 s apart): in worlds 1 to 3 the hand of seat 2 has only cards below the 9 of hearts or of other suits; world 4 has a grey rim and its seat 2 holds the queen of hearts. | to (-2, 28, 5.6, (1.0, 0.3, 0.8), 34) by 10.5 | CAP 9.2: "A seat that could not cover held no card that beats it."; CAP 12.4: "Vienna trusts that in 3 of each 4 worlds. A player can bluff."; sign on world 4: "world 4: the rule is off" | a stamp; four deals |
| 15.0 to 24.0 | All 8 worlds deal. Stand 1's lane: marbles run in worlds 1 to 8 in order (0.25 s apart); horse 1 moves. Then a brass frame slides along the SAME rail from world 1 to world 8 for stand 2 (the tables keep their cards; a gold glint passes over each); horse 2. Then stand 3. The three horses stand at fixed, different places, and stay still. | to (4, 32, 6.4, (1.8, 0.2, 0.7), 32) by 16.0; hold | CAP 15.2: "Each move now plays the same worlds."; CAP 19.6: "The luck of the deal cancels. What is left is the move."; sign on the rail: "the same 8 worlds" | a rail click for each pass |
| 24.0 to 30.0 | The best stand's card glides to the table (legato). The ruler rises: Seoul's grey slider at 3.653, Vienna's gold slider slides to 3.196, above the red line at 3.5. | to (14, 26, 6.6, (2.6, -0.6, 0.8), 34) by 25.0 | NUM1 24.4: "{BF31}", label "mean place at 6 seats (equal play: 3.500)"; NOTE 24.4: "Seoul had {BF24}"; CAP 25.6: "Vienna beats New York at each table size." | a clear bell |

**Stills:** 6.5 (pins on the page), 13.0 (the grey-rim world reads as the exception), 20.0 (one rail, three horses), 27.0 (two sliders on each side of the red line).
**Gate risks:** G3: the notebook behind Vienna's wig at azimuth -14; the stand is 1.4 to the doll's right. G4: the sign "the same 8 worlds" against the TITLE; put it under the rail.
**Sources:** BF24, BF28 to BF32.
The last caption rests on `C/BLACKPOWDER.md` 88-95, column "blackpowder" against the baseline (read).
**Border out:** `citydolls.handover(4)`: Vienna waddles 1.6 to the left and Warsaw waddles in from the right to the scene origin of B05; the camera rests at (0, 26, 6.0, (0, -0.2, 0.8), 34).

### B05 The cheap card (1:58, 28 s) - Opus, BP-D

**The viewer must know at the end:** candidates often tie; the old rule dropped the first of the tied candidates, which was the cheap card, so the bot burned trumps; one changed line fixed it.

**Stage.**

| object | make | place | size | note |
|---|---|---|---|---|
| Warsaw | `citydolls.make(5)` | (0, 1.00) | 2.20 | yaw 0 |
| the toy piano | M6 | (0, -0.60, 0) | 0.50 wide at doll scale; here scaled 2.4: 1.20 wide | five white keys = five slots |
| two stands on keys 1 and 2 | `worlds.Stand` | on the keys, z 0.74 | - | key 1: the 8 of clubs; key 2: the queen of spades (a gold corner marks a trump) |
| the arm | M11 arm on the fallboard | starts over key 1 | - | plate "drops the first" |
| the game table | `props.Board`, 4 seats | (-2.60, -1.20) | radius 0.65 | the 6 of clubs lies uncovered |
| the world rail | 8 `worlds.World(4, key)` | x -1.75 to 1.75, pitch 0.50, y 2.20, z 1.60 | - | behind and above Warsaw's head, tilted 40 degrees to the camera |
| two place sliders with a level | 2 `worlds.Ruler(4)` side by side + a brass level bar | (2.30, -0.90) and (2.60, -0.90) | 1.00 high | one for each candidate |
| the Vienna ghost | `citydolls.make(4)` with alpha 0.35 | (-4.20, 1.20) | 1.60 | a pile of spent trump cards beside it |
| the result ruler | `worlds.Ruler(4)` | (3.60, -1.10) | 1.00 | used at 22 s |

**Light:** amber.

**Beats.**

| t | motion | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 2.0 | Handover: Warsaw waddles to its place (mazurka). The wreath ribbons sway. | from the rest key to (0, 28, 5.6, (0.3, -0.5, 0.7), 36) | TAG: "Warsaw"; DATE: "10 June 2026"; TITLE: "The cheap card" | Warsaw motif (the opening run) |
| 2.0 to 8.0 | Warsaw must cover the 6 of clubs. Stands rise on keys 1 and 2. Both candidates play the 8 worlds (marbles, 0.2 s apart, both lanes at once). Both sliders move to the same height; the level bar lies flat on them and its bubble sits in the middle. | hold | CAP 2.2: "Places are small whole numbers. Two moves tie often."; plates: "8 of clubs: cheap", "queen of spades: a trump"; sign on the level: "a tie" | marbles; one held note |
| 8.0 to 14.0 | The arm, over key 1, pushes stand 1 (the 8 of clubs) off: it tips and falls to the floor (0.4 s). Key 2 dips; the queen of spades flies to the game table and covers the 6. At the Vienna ghost, the pile of spent trumps gains one card. | to (-8, 26, 5.6, (-0.4, -0.6, 0.7), 36) | CAP 8.2: "The old rule dropped the first of the tied moves: the cheap one."; CAP 11.4: "So the bot spent a trump where an 8 was enough."; sign at the arm: "drops the first" | a dry knock; a sour piano note |
| 14.0 to 21.0 | Rewind (0.8 s): the queen returns, the 8 stands up on key 1. The arm slides along the fallboard to the last tied stand, key 2 (0.6 s, ratchet). The same tie. The arm pushes the queen off. Key 1 dips; the 8 of clubs flies (a key press) and covers the 6. Warsaw plays its five-key run. | hold; push 5% | CAP 14.2: "The fix: at a tie, drop the last move."; CAP 17.6: "One changed line. The cheap card stays."; sign at the arm: "drops the last" | a ratchet; a clean piano note; the run |
| 21.0 to 28.0 | The result ruler rises. Its slider moves from 2.080 up to 1.900 (0.8 s). | to (12, 26, 6.4, (2.4, -0.8, 0.7), 34) | NUM1 21.4: "{BF35} before", label "mean place, 4 seats"; NUM2 23.0: "after"; CAP 24.0: "It helped at each table size. It was the largest gain of this bot." | beads slide; a bell |

NUM1 prints "2.080" and NUM2 prints "1.900"; both are BF35.
**Stills:** 6.0 (the level on two sliders), 10.5 (the 8 of clubs on the floor and the trump on the table), 18.5 (the arm at the last stand), 24.0 (the slider's two places).
**Gate risks:** G3: the world rail above Warsaw's wreath; the rail sits at z 1.60 behind the head and the camera elevation is 26 or more. G4: the plates of the two stands against the piano's gold line; the plates stand 0.2 above the cards.
**Sources:** BF33 to BF36.
**Border out:** `citydolls.handover(5)` to B06.

### B06 The exact end (2:26, 22 s) - Sonnet, BP-D

**The viewer must know at the end:** when two players are left and the deck is empty, the other hand is known, and St. Petersburg searches each line to the end.

**Stage.**

| object | make | place | size | note |
|---|---|---|---|---|
| St. Petersburg | `citydolls.make(6)` | (-2.40, 0.90) | 2.20 | yaw +16; the drawbridge leaf on its plinth |
| the game table | `props.Board`, 4 seats | (0, -1.20) | radius 0.75 | an empty deck stand (a small brass frame) at its centre; two small plain dolls at seats 2 and 4; the opponent (seat 3) with 5 card backs |
| the double clock | `solver.Clock` (M18) scaled 2.0 | (2.00, -0.90, 0.55) on a post | 0.72 wide | - |
| the wire tree | `solver.Tree` (M18) | root at (0, -1.20, 0.60), it grows up and back to z 1.75 | spread 2.2 | - |
| the notebook | `notebook.Notebook(4)` | (-1.10, -0.40, 0.75) | - | closed until 2 s; it is Vienna's notebook, now St. Petersburg's |

**Light:** amber; the key light cools to `#F2E6D8` from 7 s (the solver).

**Beats.**

| t | motion | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 3.5 | Handover. The dolls at seats 2 and 4 hop off the table and out (0.5 s each). The deck stand shows empty (a small flag "0"). | to (0, 28, 6.0, (0, -1.0, 0.7), 34) | TAG: "St. Petersburg"; DATE: "2 July 2026"; TITLE: "The exact end"; CAP 0.6: "Two players left, and the deck is empty." | St. Petersburg motif |
| 3.5 to 7.0 | The notebook opens; its "unseen" strip shows five cards. The five cards fly to the opponent's five card backs, and each back turns face up (0.2 s apart). | hold; push 6% | CAP 3.6: "Now each unseen card is in the other hand. The bot knows it."; plate: "the other hand" | five soft clicks |
| 7.0 to 15.0 | St. Petersburg salutes. The drawbridge leaf lifts. The clock's left button goes down; the counter runs (`inc`) from 0 to a 6-digit value. `Tree.grow`: level 1 at 7.5, level 2 at 9.0, level 3 at 10.5, level 4 at 12.0. `Tree.prune`: after each level, the losing branches turn dark and fold (two of three at level 1). At 14.0 one path stays gold from root to leaf and glows. | to (10, 30, 6.6, (0.3, -1.0, 1.2), 32) by 8.0; a slow orbit of 10 degrees to 15.0 | CAP 7.2: "It tries each move and each reply, to the end."; NUM1 9: "{BF37}", label "cards or fewer"; NUM2 10.6: "400,000", label "positions it may search"; plate: "the exact solver" | clock ticks; wire plucks, rising |
| 15.0 to 22.0 | The first card of the gold path slides to the table in a straight line (a chess move); the right clock button goes down. The tree folds into the table (0.6 s). A sign rises beside the clock. | to (0, 26, 6.4, (-0.4, -0.6, 0.8), 34) by 16.0 | CAP 15.2: "A proven win is taken. A proven loss is avoided."; CAP 18.4: "It changes few games, and it never plays worse than before."; NOTE 18.4: "better in 0.25% to 0.5% of deals; about 1.8 times the time at 2 seats" | a click; one clear chime |

The counter's last value is free (it is a picture of work); G5 treats the digit wheels as a mechanism, so `story.py` marks them `decor=True` and the caption gives the real budget BF38.
**Stills:** 5.5 (five cards face up at the opponent's seat), 12.5 (dark branches against gold ones), 17.0 (one card and the stopped clock).
**Gate risks:** G3: the tree in front of the doll's face at azimuth 10; the tree grows over the table at x 0, and the doll stands at x -2.4. G4: NUM2 against the tree top; the tree stops at z 1.75.
**Sources:** BF37 to BF41.
**Border out:** `citydolls.handover(6)`: St. Petersburg waddles left; Moscow waddles in to (-3.60, 1.20), the fusion stage place.

### The fusion stage (B07 to B11)

The five scenes share one stage, made by `fusion.stage(kit) -> FusionStage` in `kit/fusion.py`.
A scene shows or dims its parts; no part moves between scenes, so the continuous borders hold.

| object | make | place | size | note |
|---|---|---|---|---|
| Moscow | `citydolls.make(7)` | (-3.60, 1.20) | 1.80 (scale 0.818) | yaw +24; the stick on its cushion on the plinth until B10 |
| the small St. Petersburg | `citydolls.make(6)` at scale 0.27 | (-3.45, -0.55) | 0.60 | the owner of the quiet track; inside Moscow until B07 3.0 s |
| the world rail | 12 `worlds.World(4, "B07.world.N")` on a brass shelf (a box 6.2 x 0.25 x 0.03) | x = -2.75 + 0.50 * i, y 1.60, z 1.00 | radius 0.16 | tilted 35 degrees to the camera; a sign plate under the shelf centre |
| the quiet track | `fusion.Track("quiet", 3, (-1.75, 0.20, 0.30))` (M14) | x from -3.25 to -0.25 | 3.00 x 0.90 | cream; on four short turned legs |
| the noisy track | `fusion.Track("noisy", 3, (1.75, 0.20, 0.30))` | x from 0.25 to 3.25 | 3.00 x 0.90 | red; dim (40% light) until B09 |
| the candidate stands | 3 `worlds.Stand` at each track's start gate | quiet: (-3.40, 0.20 + 0.30 * (1 - lane), 0.40); noisy: (0.10, same y, 0.40) | - | the same cards on both tracks |
| the chutes | brass tubes from each world to each lane of each track | - | radius 0.008 | hidden until a race runs; only the chutes of the world that plays show |
| the difference rail | `fusion.Rail` (M17) | y -1.30, z 0.20, x from -3.00 to 3.00 | 6.00 long | hidden until B10 |
| the scale strip and the stick | `fusion.Stick` (M17) | y -1.85, z 0.12, zero at x -1.50 | strip 4.00 long | hidden until B10 |
| the game table | `props.Board`, 4 seats | (-5.20, -1.20) | radius 0.60 | stage left, in the frame only in close shots and in B11 |

The wide key of the stage is FW = (0, 34, 8.6, (0, 0.1, 0.5), 30).
The quiet key is FQ = (-10, 32, 6.2, (-1.75, 0.3, 0.5), 34); the noisy key is FN = (10, 32, 6.2, (1.75, 0.3, 0.5), 34).
The front key is FF = (0, 30, 5.6, (0, -1.5, 0.3), 36).
**Light:** red-gold; the gold pool lies under both tracks.

How a race plays on this stage (`FusionStage.race(track, table, t0, dt)`):
for world i at `t0 + i * dt`, the three chutes of that world show, three marbles in the lane colours run down in 0.25 s, the world's rim blinks gold, and each horse moves by its step for that world (M14) in 0.2 s (`sm`).
`table` is a 12 x 3 list of places in `story.py`; the same list drives the horses, the place plates and the difference tiles.

### B07 One set of worlds, two races (2:48, 30 s) - Opus, BP-E

**The viewer must know at the end:** Moscow is St. Petersburg plus a second race; the first race is quiet and gives St. Petersburg's pick; both races use one set of worlds.

**Beats.**

| t | motion | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 3.0 | Handover: Moscow arrives with heavy steps and sits. | to (-16, 24, 5.0, Moscow, 36) | TAG: "Moscow"; TITLE: "Fusion"; CAP 0.6: "Moscow is the bot named fusion." | Moscow motif, low brass, 4 notes |
| 3.0 to 6.5 | Moscow opens (`open`, 0.7 s): the small St. Petersburg stands inside on the lower half. It hops out (h 0.5) and lands at the quiet track's start. Moscow closes (0.7 s). | hold | CAP 3.2: "Inside it is St. Petersburg, with a second opinion to come."; plate at the small doll: "St. Petersburg" | a wooden pop; a knock |
| 6.5 to 13.0 | Moscow's rack faces the camera: six cards. Three candidates rise on stands "1", "2", "3" (0.3 s apart) and slide to the quiet track's gate (0.6 s); copies of the three slide to the noisy gate and stay dim. The world rail deals: 12 worlds in a wave from left to right, 0.12 s apart. | to FW by 8.0, `smer` | CAP 6.6: "A decision: three candidate moves."; CAP 9.8: "The bot deals possible worlds, as Vienna does."; sign under the rail: "shown: 12 of {BF75.worlds} worlds"; plates: "candidates", "the worlds" | three ticks; a ripple of deals |
| 13.0 to 22.0 | The quiet race: `race(quiet, TABLE_B07, 14.0, 0.5)`, so it ends at 20.0. Horse 1 leads at the end by 0.4. The place plates at the lane ends print the mean places of the table. A cream flag rises on stand 1 (`outb`). The small St. Petersburg salutes. | to FQ by 14.0; hold | CAP 13.2: "The quiet race: in a play-out, each seat follows one fixed rule."; CAP 18.0: "Its winner is St. Petersburg's pick."; plates: "quiet race", "better" with an arrow; flag: "St. Petersburg's pick" | marbles; a wooden gallop; one knock for the flag |
| 22.0 to 30.0 | The camera pulls back. The light on the noisy track comes up to 70%. A gold glint runs along the world rail from world 1 to world 12 (1.5 s), and from each world a second set of chutes shows for 0.3 s toward the noisy track. The camera pushes in on world 5 for 2 s so the viewer reads its four hands; the hands stay as they are. | to FW by 23.5; to (4, 30, 3.2, world 5, 40) at 25.5; back to FW by 29.0 | CAP 22.2: "The second race will use the same worlds, card for card."; sign under the rail: "one set of worlds" | a long glass tone |

`TABLE_B07` (places of candidates 1, 2, 3 in worlds 1 to 12): (1,2,3) (2,1,3) (1,3,2) (1,2,4) (3,1,2) (1,2,3) (2,3,1) (1,1,3) (2,2,4) (1,3,2) (1,2,3) (2,1,4); the means are 1.50, 1.92 and 2.83 (D facts; the plates print them with the note "example").
**Stills:** 4.5 (the small doll inside the open Moscow), 11.0 (twelve worlds and both tracks in one frame), 20.5 (the flag and the lead of horse 1), 26.0 (the four hands of world 5).
**Gate risks:** G3: Moscow's plinth tower in front of world 1; the rail starts at x -2.75 and the tower stands at x -4.1. G4: the sign under the rail against the horses' place plates; the sign hangs at z 0.80, the plates at z 0.45.
**Sources:** BF50, BF51, BF75.worlds (T).
**Border out:** continuous; rest key FW.

### B08 Twins (3:18, 26 s) - Opus, BP-E

**The viewer must know at the end:** in the quiet race the top two candidates often score the same in each world; St. Petersburg then takes the one that it ranked first.

**Stage changes:** a new decision: stands 1 and 2 hold "three sevens" (7 of clubs, 7 of diamonds, 7 of hearts) and "two sevens" (7 of clubs, 7 of diamonds); stand 3 holds the 10 of clubs.
A pie disc (a brass disc of radius 0.30 with a cream sector) stands at (-0.10, -0.60, 0.50).
A ribbon "rank order" (a cream strip 1.0 x 0.08 with "1, 2, 3") lies under the quiet stands.

**Beats.**

| t | motion | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 3.0 | The old stands sink and the new ones rise (0.3 s). The horses return to the start (0.4 s). The worlds deal again (a wave of 0.8 s; new hands, `B08.world.N`). | FW to FQ by 2.0 | TITLE: "Twins"; CAP 0.6: "A new decision. Two of its moves are close relatives."; plates on stands 1 and 2: "three sevens", "two sevens" | a card riffle |
| 3.0 to 10.0 | `race(quiet, TABLE_B08, 3.5, 0.5)`. In each world the marbles of lanes 1 and 2 run side by side and drop together. Horses 1 and 2 move in step; from 4.5 a gold bar joins them (`Track.join`). Horse 3 falls back. | hold FQ; push 5% | CAP 3.2: "They play out the same way in each world."; plate on the bar: "twins" | two marbles in unison, twelve times |
| 10.0 to 16.0 | The race ends. The place plates of lanes 1 and 2 show the same number. The pie disc turns to the camera and its cream sector grows from 35% to 53% and rests there with two marks. | to (-6, 30, 4.8, (-0.9, -0.2, 0.5), 36) by 11.0 | CAP 10.2: "With quiet play-outs, this happens in a third to a half of all decisions."; NUM1 11.4: "35% to 53%", label "of decisions: the top two tie in each world" | a held note |
| 16.0 to 26.0 | The small St. Petersburg tilts toward the ribbon. The ribbon lights under "1". The cream flag rises on stand 1. A small plate rises beside the ribbon with two icons: a fan of many cards, and a low card. | to (-12, 28, 4.6, (-3.0, 0.1, 0.5), 36) by 17.0 | CAP 16.2: "At a tie, St. Petersburg takes the move that it ranked first."; CAP 20.2: "Its order: get rid of the most cards, and spend the cheapest."; NUM2 22: "{BF56}", label "places: what that order is worth"; plate: "rank order" | a knock for the flag |

`TABLE_B08`: lanes 1 and 2 have the same place in each of the 12 worlds: 1, 2, 1, 3, 2, 1, 1, 2, 4, 1, 2, 1; lane 3: 3, 3, 2, 4, 3, 2, 3, 4, 3, 2, 3, 3.
When WP0 has the tool value `BF75.twins_move`, the cards of the stands change to that real twins decision.
**Stills:** 7.0 (the gold bar between two horses), 13.0 (the pie disc with two marks), 19.0 (the ribbon and the flag).
**Gate risks:** G3: the pie disc in front of the noisy stands; it stands at y -0.60, in front of the gap between the tracks. G4: NUM1 against the world rail's sign in the close key; the key's target is low (z 0.5).
**Sources:** BF54, BF55, BF56.
**Border out:** continuous; rest key FW by 26.0.

### B09 The coin flip (3:44, 26 s) - Opus, BP-E

**The viewer must know at the end:** noise in the play-outs helps, but it also breaks the ties, and then luck picks between twins; the first fusion paid a fixed price for that.

**Stage changes:** the noisy track at full light; the quiet track at 50%.
Noise tops (M16) stand at each seat of each world; only the tops of the world in close shot spin.
A coin (a brass disc of radius 0.06, faces "1" and "2") hangs over the noisy stands at z 1.3.
A scale (a brass beam 1.0 long on a post 0.9 high with two pans of radius 0.16) stands at (0, -1.40); a pale first-version Moscow doll (alpha 0.4, 1.0 high) stands at (1.10, -1.60).

**Beats.**

| t | motion | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 8.0 | A close shot of world 7. Four turns of play: at each seat's turn its top spins (0.5 s) and falls. Turns 1 and 2: cream; the seat plays its card. Turn 3: red; one of the three tray cards slides out and is played in place of the usual card (the usual card shows a thin outline for 0.5 s). Turn 4: cream. | FW to (16, 30, 2.6, world 7, 42) by 1.2 | TITLE: "The coin flip"; CAP 0.6: "Noise: in 30% of its turns, a seat plays another sensible move."; CAP 4.6: "So the search stops trusting one fixed opponent."; plates: "the noise", "other sensible moves" | a top spins and falls, four times |
| 8.0 to 15.0 | `race(noisy, TABLE_B09a, 8.6, 0.22)` with the twins of B08: at world 3 the gold bar breaks (two halves fall). Horse 2 ends 0.15 ahead of horse 1. The horses reset (0.3 s); `race(noisy, TABLE_B09b, 11.8, 0.22)`: horse 1 ends ahead. A sign over the track flips "run 1", "run 2". The coin spins (1.0 s, 5 turns) and lands on stand 2 with the face "2". | to FN by 8.6; hold | CAP 8.2: "The noise also breaks the ties. Then luck picks between twins."; NUM1 10: "50% to 22%", label "tied decisions at 6 seats, with a trace of noise"; sign at the coin: "a coin flip" | a snap; a coin rings |
| 15.0 to 26.0 | The scale. At 16.0 a cream weight "the gain" (a cylinder of radius 0.07, 0.10 high) lands on the left pan; the beam tips left 8 degrees. At 18.0 a small red weight (0.05 high, "4 seats") lands on the right pan; the beam stays left by 4 degrees. At 20.0 a large red weight (0.19 high, "6 seats") replaces it; the beam tips right 8 degrees. The pale Moscow tilts its head down. | to FF with the target (0.3, -1.45, 0.6), distance 4.2, by 16.0 | CAP 15.2: "The first fusion ran one race, with noise."; NUM1 16.4: "-0.15", label "places: the gain of the noise"; NUM2 18.2: "+0.08", label "places lost to broken ties, at 4 seats"; NUM2 20.2: "+0.28", label "at 6 seats"; CAP 21.6: "At six seats it played worse than St. Petersburg." | two weights; a low tone |

`TABLE_B09a` and `TABLE_B09b` are the table of B08 with three fixed worlds changed for lane 1 or lane 2 (`kit.rng("B09.runA")`, `kit.rng("B09.runB")`, frozen into `story.py`).
The heights of the weights are in proportion to BF59 and BF58 (0.15, 0.08, 0.28 at 0.68 m for each place).
**Stills:** 3.0 (a top on its red face and the tray card), 10.5 (the broken bar), 14.0 (the coin on stand 2), 20.8 (the scale tipped to the red side).
**Gate risks:** G3: the scale in front of the tracks is wanted; the tracks are no MUST_SEE objects after 15 s. G4: NUM2 changes its text at 20.2; give 0.3 s of gap.
**Sources:** BF52, BF53, BF57, BF58, BF59.
"Worse at 6" is `C/FUSION.md` 43 (read).
**Border out:** continuous; the scale, the coin and the pale doll sink into the floor by 26.0 (0.6 s); rest key FW.

### B10 The pin and the measuring stick (4:10, 42 s) - Opus, BP-F

**The viewer must know at the end:** fusion runs the quiet race and pins its pick; then the noisy race runs on the same worlds; for each world it takes the difference between the noisy pick and the pinned pick; the pick changes only when the mean difference is longer than two standard errors.

**Stage changes:** both tracks at full light; the difference rail and the scale strip rise at 15.0 (0.5 s); the stick lies on its cushion on Moscow's plinth until 25.0.
A third decision: stands "1" the 9 of clubs, "2" the 9 of clubs with the 9 of hearts, "3" the jack of spades (a trump).
A sign "an example with 12 worlds" stands at the left end of the difference rail for the whole scene.

**Beats.**

| t | motion | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 4.0 | New stands rise; the worlds deal again (`B10.world.N`). `race(quiet, TABLE_B10Q, 0.8, 0.22)` ends at 3.4; the cream flag rises on stand 1. | FW to FQ by 0.8 | TITLE: "The pin and the measuring stick"; CAP 0.6: "Step 1. The quiet race gives St. Petersburg's pick." | a fast gallop |
| 4.0 to 7.0 | The pin comes down through the flag into stand 1 on the quiet track, and a second pin into stand 1 on the noisy track (0.25 s each, `outb`). Both stands get a gold base ring. | to (-4, 30, 5.0, (-1.6, 0.2, 0.5), 36) | CAP 4.2: "Step 2. That pick gets a pin."; plate: "the pin" | two firm taps |
| 7.0 to 15.0 | `race(noisy, TABLE_B10A, 7.6, 0.5)` ends at 13.6; the tops spin at the world that plays. After world 4 (at 9.8) the track's arm sweeps the gate: it pushes stand 3 off (the weakest so far), then moves to stand 1, touches the pin, stops with a knock and goes back. Horse 3 stays where it is, grey. At the end horse 2 is 0.18 ahead of horse 1; a red flag rises on stand 2. | to FN by 7.6; hold | CAP 7.2: "Step 3. The noisy race, on the same worlds."; CAP 10.2: "A race drops weak moves early. The pinned move stays to the end."; sign at the pin: "stays in each world"; flag: "the noisy pick" | tops, marbles; a knock on the pin |
| 15.0 to 25.0 | The rail and the strip rise. For world i (i 1 to 12, at 16.0 + 0.6 * i): a thin thread joins that world's two cups for lanes 2 and 1 for 0.5 s, and a tile drops into slot i of the difference rail: case A of BF76 (gold, blank, blank, gold, black, blank, gold, blank, blank, black, blank, gold). | to FF by 16.0, `smer`; hold | CAP 15.2: "Step 4. In each world: how much better did the noisy pick place?"; plates: "the difference, world by world"; legend at the rail's right end: gold "better", cream "the same", black "worse" | a tile click for each world |
| 25.0 to 33.0 | `Rail.merge`: at 25.4 the black tiles slide onto gold ones and both vanish in pairs (two pairs); the two gold tiles that stay slide down to the scale strip and stretch into one gold bar from zero to 0.17 (0.50 m long). At 27.6 Moscow tilts; the stick lifts from its cushion, flies over (0.8 s) and lies on the strip from zero: 1.24 m long. The bar ends far before the notch; the notch glows cream. At 30.5 the red flag falls and stand 1 slides forward 0.15; its card flies heavy to the game table. | hold FF; push 6% toward the strip | CAP 25.2: "Step 5. The gold bar is the mean difference."; CAP 28.0: "The stick is two standard errors: how far luck alone can reach."; NUM1 28.4: "{BF76.mean}", label "the lead, in places"; NUM2 29.4: "{BF76.bar}", label "the stick"; sign: "kept"; NOTE 28: "The stick is long when the worlds disagree." | a sliding rule; a wooden knock |
| 33.0 to 38.0 | A new set of tiles drops fast (0.1 s apart): case B of BF77 (eight gold, four blank). The bar grows to 0.67 (2.00 m). The stick shortens to 0.85 m as it lies down again. The bar's tip passes the notch and glows red. Both pins lift out (0.3 s). The red flag's stand slides forward. | hold | CAP 33.2: "Another decision. The lead is longer than the stick."; NUM1 33.6: "{BF77.mean}"; NUM2 34.4: "{BF77.bar}"; sign: "changed: the noisy pick is played" | fast tile clicks; a bright chord |
| 38.0 to 42.0 | Tiles of case C drop: twelve blank discs. The bar has no length. The stick has no length (the end cap sits at zero). The pins stay. Stand 1 slides forward. | hold | CAP 38.2: "Twins: the difference is zero. St. Petersburg's rank order stays."; sign: "kept" | the wooden knock |

`TABLE_B10Q` gives lane 1 the lead; `TABLE_B10A` must give the differences of BF76 between lanes 2 and 1; `facts.py` checks that at import.
The strip shows the stick and the bar at 3.00 m for each place (M17), so 0.17, 0.41, 0.67 and 0.28 are 0.50, 1.24, 2.00 and 0.85 m.
**Stills:** 5.5 (the pin in the flagged stand), 10.5 (the arm at the pin), 21.0 (tiles under their worlds), 29.5 (the short bar beside the long stick), 35.5 (the bar past the notch), 40.0 (twelve blank discs).
**Gate risks:** G4: NUM1 and NUM2 over the right end of the strip in key FF; the strip ends at x 2.50 and the NUM zone starts right of it at this framing; check at 29.5 and 35.5. G3: the horses hide the far lane's place plate; the plates stand 0.15 above the lane end.
The critic judges B10 with the sound off: "Can you say when the pick changes?"
**Sources:** BF60, BF61, BF62, BF76, BF77, BF78.
The early drop is `og_cull` (`C/FUSION.md` 57).
**Border out:** continuous; rest key FF.

### B11 One real decision (4:52, 22 s) - Opus, BP-F

**The viewer must know at the end:** the picture of B10 is the real program; here is one decision of a real seeded game where the noisy pick cleared the stick.

**Stage changes:** the game table at (-5.20, -1.20) moves into the frame: the stage root slides +1.40 in x in the first 1.0 s (`smer`).
The hands, the candidates, the places for each world and the tiles come from `game_b11.py` (section 8.1).
A brass strip (a box 2.2 x 0.12 x 0.02) rises at (-3.6, -2.0, 0.1) with the game's name.
The difference rail stacks rows of 12 tiles: row k sits 0.14 behind and 0.02 above row k - 1.

**Beats.**

| t | motion | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 6.0 | The brass strip rises. The game table shows the real position: Moscow's hand face up in the rack, the table cards, the trump card under the deck, the hand counts of the other seats as card backs. | to (-14, 30, 6.0, (-3.4, -0.9, 0.5), 34) | TITLE: "One real decision"; CAP 0.6: "A real game: 4 seats, seed {BF75.seed}, move {BF75.move}."; strip: "game seed {BF75.seed}"; plates: "Moscow's hand", "trump" | a card riffle |
| 6.0 to 12.0 | The real candidates rise and go to both gates. `race(quiet, game_b11.quiet, 6.6, 0.12)` and then `race(noisy, game_b11.noisy, 8.6, 0.12)` with the first 12 worlds; the pin goes in at 8.3. Both picks stand at the front with their flags. | to FW by 7.0 | CAP 6.2: "St. Petersburg's pick: {BF75.pinned}."; CAP 9.2: "The noisy race prefers {BF75.noisy}."; sign under the rail: "{BF75.worlds} worlds" | two short races |
| 12.0 to 22.0 | The difference rail fills with the real tiles, all worlds, 0.03 s apart, in stacked rows. The bar and the stick take the real lengths. The bar's tip passes the notch and glows red. The pins lift. The card flies heavy to the game table; the next two real moves of the game follow (0.6 s each). | to FF by 13.0 | NUM1 13.4: "{BF75.diff}", label "places: the mean difference"; NUM2 15.0: "{BF75.bar}", label "2 standard errors"; CAP 16.4: "The lead clears the stick. Moscow plays {BF75.noisy}."; CAP 19.6: "Each number here comes from the kernel, at this seed." | a rain of tile clicks; the bright chord; card slaps |

Each braced value is a T fact; G5 keeps B11 out of a render until the tool has run.
**Stills:** 3.0 (the real position), 10.5 (two flagged picks), 17.0 (the stacked tiles, the bar and the stick).
**Gate risks:** G4: long card names in CAP ("the 9 of clubs and the 9 of hearts"); the caption has two lines of 60 characters. G3: stacked tile rows hide the scale strip; the strip is 0.55 in front of row 1.
**Sources:** BF75.
**Border out:** dip to black.

### B12 Measured, and live (5:14, 20 s) - Sonnet, BP-F

**The viewer must know at the end:** fusion is better than octogen at 2 to 7 seats and level at 8; it costs more than twice the time; it has been Moscow on the site since 29 October 2026.

**Stage.**

| object | make | place | size | note |
|---|---|---|---|---|
| Moscow | `citydolls.make(7)` | (-2.60, 0.60) | 2.20 | yaw +14; the km post at its plinth |
| St. Petersburg | `citydolls.make(6)` | (-4.60, 0.90) | 2.20 | yaw +20 |
| the result board | a lacquer board with seven sliders | (1.90, 0.40, 0) | 3.2 wide, 1.9 high, tilted 12 degrees back | a zero line at 2/3 of the height; seven vertical wires 0.40 apart, labelled "2" to "8"; one gold bead on each; a brass bracket (two small ticks) for the interval; 1 place = 4.0 m, so -0.164 is 0.66 m below the line |
| two clocks | 2 `timeline.Clock2` used as plain clocks (M24) | (-4.60, -0.60, 0.9) and (-2.60, -0.60, 0.9) | radius 0.26 | arcs: 108 degrees for 3.6 ms and 267 degrees for 8.9 ms (30 degrees a ms) |
| the shelf of dropped variants | a board 3.0 x 0.25 at z 0.25 with five small toys under crosses of red tape | (1.90, -1.20) | each toy 0.20 | a second top; a wedge (a place in the middle); half a toy table; a large top; two thin bands |

**Light:** red-gold, with the pool under the board.

**Beats.**

| t | motion | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 9.0 | From black. The seven beads start on the zero line and slide down in order from "2" to "8", 0.8 s apart (0.6 s each, `outb`); each bracket opens as its bead lands. The bead of "8" stays almost on the line. | (8, 24, 6.2, (1.6, 0.3, 0.9), 34); push 5% | TITLE: "Measured"; CAP 0.6: "Moscow against St. Petersburg, same deals, 2,016 pairs for each table size."; board plates: "2: -0.164", "3: -0.144", "4: -0.109", "5: -0.099", "6: -0.073", "7: -0.100", "8: -0.009"; board sign: "below the line: Moscow is better"; NOTE 1: "mean place; the bracket is the 95% interval" | seven bead clicks, falling pitches |
| 9.0 to 14.0 | The two clock hands sweep their arcs in the same 1.2 s. The crosses of tape appear on the five shelf toys, one after the other (0.3 s apart), as the camera passes. | to (-10, 24, 6.2, (-2.4, -0.3, 0.9), 34) by 10.0, then to (6, 22, 5.0, (1.9, -1.1, 0.4), 36) by 12.5 | CAP 9.2: "Two races cost 2.3 to 2.8 times the time. A move still takes milliseconds."; NUM1 9.8: "{BF70.fusion}", label "a move at 4 seats (St. Petersburg: 3.6 ms)"; shelf sign: "tried and dropped"; plates: "own noise stream", "middle place for an unfinished game", "half the worlds", "more noise", "a tie band" | two clock sweeps; five tape sounds |
| 14.0 to 20.0 | Moscow's km post turns to the camera: "0 km". The star on the ushanka and the star on the tower glow up (0.6 to 2.0). | to (-12, 22, 5.0, Moscow, 36) by 15.0 | DATE 14: "29 October 2026"; CAP 14.2: "Fusion went live as Moscow on 29 October 2026."; CAP 17.0: "The stick came two days later. With it, the gain reached the large tables." | Moscow motif, full |

"Two days later" is BF72 minus BF71 (D).
"The gain reached the large tables" rests on `C/FUSION.md` 97-98 (read).
**Stills:** 6.0 (seven beads and their brackets), 12.8 (five crossed toys with plates), 17.0 (the doll, the post and the date).
**Gate risks:** G4: seven board plates against NUM1; the board's right edge is at x 3.5, inside the action area of the first key; NUM1 appears only after the camera leaves the board. G5: each board plate is its own fact reference (`{BF65.2}` to `{BF65.8}`).
**Sources:** BF65, BF66, BF69, BF70, BF71, BF72, BF73.
**Border out:** dip to black.

### B13 The transformer (5:34, 28 s) - Opus, BP-G

**The viewer must know at the end:** one early bot was a small neural network of the transformer kind; it read the game as a row of tokens and copied a teacher; it stayed below the teacher; its code was deleted.

**Stage.**

| object | make | place | size | note |
|---|---|---|---|---|
| the workbench | a box 3.2 x 0.9 x 0.70 of light wood on four legs | (0, 0.60, 0) | top at z 0.70 | - |
| the transformer | `transformer.Model()` (M19) | (0, 0.60, 0.70) | 2.60 x 1.80 x 0.60 | open front to the camera |
| the reader doll | `transformer.reader()` | (2.30, -0.40) | 1.20 | yaw -20; with a card rack of 5 cards |
| the game table | `props.Board`, 2 seats | (-2.40, -0.90) | radius 0.60 | 8 cards and a short row of event chips (attack, cover) around it |
| the teacher | a doll at 1.20 with a coffee cup painted on it (cream and brown `#6B3A17`), alpha 0.45 | (3.40, 0.50) | 1.20 | "espresso" |
| the win ruler | a horizontal bar gauge 1.2 long, 0 to 100%, with a line at 50% | (2.60, -1.30, 0.50) | - | a slider |
| the crate | `shelf.crate()` (M20) | (-3.40, -1.10) | 0.90 x 0.60 x 0.50 | lid open; stencil "11 June 2026" and "ff0ff3b8" |

**Light:** grey-blue; two small warm lamps (`#FFD9A8`, 0.5) inside the cabinet's roof.

**Beats.**

| t | motion | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 7.0 | From black. From the game table, each card and each event chip slides along the floor and up into the token rail (0.25 s apart, 24 tiles, in the order: CLS, role, HAND and its cards, TABLE and its cards, HISTORY and its events). The gold CLS tile arrives first. | (-12, 22, 5.6, (-0.4, 0.4, 0.9), 36) | TAG: "nitro"; DATE: "10 May 2026"; TITLE: "The transformer"; CAP 0.6: "An early bot was a neural network: a small transformer."; CAP 3.8: "It read the game as a row of tokens: cards and markers."; plate: "tokens"; sign: "up to 192 tokens of 79 kinds" | a soft row of ticks |
| 7.0 to 11.0 | `Model.attend(1, u)`: the threads of both heads grow from the layer 1 beads down to the tokens (0.5 s): thick to the trump tile and to the card to cover, thin to the rest. Each bead passes its ring (0.3 s, a wave from left to right). | to (0, 26, 5.2, (0, 0.6, 1.5), 36) by 8.0; a slow orbit from azimuth -7 to +7 until 15.0 | CAP 7.2: "Each position looks at each other position. That is attention."; plates: "attention", "layer 1" | a glass tone |
| 11.0 to 15.0 | `Model.attend(2, u)` from the layer 2 beads to the layer 1 beads. The thick gold thread rises from the CLS bead to the fan; one slot glows: the 9 of hearts. The reader doll's rack lifts the 9 of hearts and plays it (a plain arc of 0.3, 0.5 s). | the orbit goes on | CAP 11.0: "Two layers, two heads. One card comes out."; NUM1 11.6: "50,000", label "parameters"; plates: "layer 2", "the answer" | a second glass tone; a card |
| 15.0 to 21.0 | The teacher's light comes up. The teacher plays a card; 0.4 s later the reader plays the same kind of card; three times. The win ruler's slider goes to 40.4%, left of the 50% line. | to (12, 24, 6.0, (2.6, -0.2, 0.7), 34) by 16.0 | CAP 15.2: "It learned by copying another bot over 80,000 games."; NUM2 17: "{BF87.espresso}", label "wins against its teacher, heads-up"; NOTE 17: "96.2% against the dice bot"; plate at the teacher: "the teacher: espresso" | a low held note |
| 21.0 to 28.0 | The threads go slack (their top ends drop, 0.6 s). Each part of the model turns into its paper twin (0.3 s, a wave from top to bottom) and the sheets fall along 40 fixed paths into the crate (2.5 s). The bench is empty. The reader doll waddles to the crate, hops in; the lid closes (0.5 s, `outb`). | to (-10, 24, 6.4, (-1.6, -0.4, 0.6), 34) by 22.0 | DATE 21: "11 June 2026"; CAP 21.2: "It stayed below the handwritten rules. Search did better."; CAP 24.4: "11 June 2026: the code is deleted. 12,574 lines."; crate stencil: "ff0ff3b8" | paper falls; a lid closes |

The thread pattern is a fixed pattern from `kit.nrng("B13.attention")`, shaped so that the two named tiles get the thick threads; the plate "attention" names the mechanism (open question Q3).
The caption "It stayed below the handwritten rules" quotes BF90; the measured numbers on screen are BF87.
**Stills:** 5.0 (the token row with word tiles and cards), 10.0 (thick and thin threads in two colours), 13.5 (the gold thread and the lit slot), 25.0 (paper sheets in the air over the crate).
**Gate risks:** G4: the token words are small; the first key frames the rail at 36 mm from 5.6 m, so a tile is about 24 px wide: the critic must be able to read "HAND" at full size, or the camera goes to 4.6 m. G3: the threads hide the layer plates; the plates stand at the cabinet's left wall.
**Sources:** BF80 to BF90.
**Border out:** continuous to B14: the crate stays; rest key (-10, 24, 6.4, (-1.6, -0.4, 0.6), 34).

### B14 Six more that left (6:02, 28 s) - Sonnet, BP-G

**The viewer must know at the end:** more ideas were measured and dropped, each for a stated reason.

**Stage.**

| object | make | place | size | note |
|---|---|---|---|---|
| the shelf | `shelf.Shelf()` (M20) | x from -2.6 to 3.8, y 0.60, z 0.90 | 6.40 long | six toys under cloths at x -2.2, -1.0, 0.2, 1.4, 2.6 and the matchbox at 3.5 |
| the crate | from B13 | (-3.40, -1.10) | - | the lid opens for each toy |
| the side shelf | a small board 0.6 x 0.3 at z 1.3 with the stencil "parked" | (4.30, 0.60) | - | - |
| a four-seat toy table | `worlds.World(4, "B14")` scaled 2.0 | on the shelf where a beat names it | - | - |

For each beat: the cloth lifts 0.5 and slides back (0.4 s, `sm`); the toy does its motion; the plate rises; then the toy flies to the crate on an arc (h 0.8, 0.7 s) and the lid claps; or it slides to the side shelf.
**Light:** grey-blue; a spot follows the active toy.
**Camera:** one track along the shelf: (-14, 20, 5.2, toy 1, 36) at 0.0 to (16, 20, 5.2, the matchbox, 36) at 26.0, `inc`, with the target on the active toy; hold to 28.0.

| t | toy | motion | text | sound |
|---|---|---|---|---|
| 0.0 to 5.0 | GRPO ("dynamite") | Tokens marked 1 to 4 (the places) drop into the funnel; it leans 5 degrees toward the "1" side. The whistle swings. | TITLE: "More that left"; CAP 0.4: "A larger network that learned from its own results."; plate: "GRPO, May 2026: {BF92.2} wins against New York, heads-up" | a whistle; tokens |
| 5.0 to 10.0 | Torpex | A marble stops halfway in the groove of the toy table; the glass ball shows a cloudy "2". | CAP 5.2: "A network that guessed how a play-out would end."; plate: "torpex, July 2026: {BF93.worse} places worse at 4 seats" | a glass hum |
| 10.0 to 15.0 | Distilled | The clock's gold arc is a thin sliver; a place ruler (2.5 at the line) shows 3.23 below the line. | CAP 10.2: "A straight-line copy of Warsaw: 255 times faster, and much weaker."; plate: "distilled, July 2026: mean place 3.23 where 2.5 is level" | a fast tick |
| 15.0 to 20.0 | Novichok | The mirror turns to each of three seats and shows their cards; a ruler beside it keeps the grey doll's slider under St. Petersburg's. At 18.0 the crate gets a second stencil. | CAP 15.2: "A test bot that sees each hand. At 3 or more seats it still lost to St. Petersburg."; plate: "novichok: research only"; crate: "11 October 2026: 4,573 lines" | a mirror glint |
| 20.0 to 23.5 | Cordite Max | Two piles of toy tables at a six-seat mark: the crowned doll's pile has 4, the plain Warsaw's has 8. The crown falls off. | CAP 20.2: "A bot named Max had half the worlds at 6 to 8 seats."; plate: "cordite_max: removed from the roster" | a paper rustle |
| 23.5 to 26.0 | Belief knobs | Seven knobs turn one after the other (0.15 s apart); the needle stays on zero. | CAP 23.6: "Seven changes to the notebook. The needle stayed at zero."; plate: "belief knobs, November 2026: 0 proven gains" | seven clicks |
| 26.0 to 28.0 | Tiny Durak Bots | The matchbox slides to the side shelf. | CAP 26.1: "A contest for very small bots waits on a shelf."; plate: "parked" | a slide |

The semtex bot left in the same commit as torpex and novichok (BF97); the crate stencil covers it.
**Stills:** one at the middle of each beat (2.5, 7.5, 12.5, 17.5, 22.0, 25.0, 27.2): "Does the plate name the toy and give its number?"
**Gate risks:** G4: the plates are long; a plate is 2 lines of 34 characters and stands over its toy, above the CAP zone. The last two captions are short on purpose (2.5 s each).
**Sources:** BF91 to BF100.
**Border out:** dip to black.

### The town stage (B15 to B17)

The three scenes use layout T2 of the long cut (`../STORYBOARD.md` 6.3), with the green function doll.
`fake.stage(kit) -> TownStage` in `kit/fake.py` places the parts.

| object | make | place | size | note |
|---|---|---|---|---|
| the function doll | `kit.doll(3)` (green, the edge function) | (0, 0) | 2.40 | plate "the server function" |
| Kong | `kit.town("kong")` | (0, -1.70) | as the kit | each flight passes under it |
| Postgres | `kit.town("postgres")` | (3.50, 2.00) | as the kit | plate "the database" |
| the five drawers | 5 `rows.Drawer` (M22) | on the drum's front, a column from z 0.35 to 1.15 | 0.50 x 0.16 | labels: "games", "game_decks", "player_hands", "bot_hands", "game_logs" |
| the bell tower | `kit.town("realtime")`, `kit.town("bells")` | (2.70, -1.20) | as the kit | plate "pushes" |
| the clock post | `kit.town("cron")` | (-3.30, 2.80) | as the kit | hidden until B17 |
| phone A, phone B | `kit.phone("A")`, `kit.phone("B")` | (-3.90, -2.60), (3.90, -2.60) | as the kit | live screens |
| the bots' table | `props.Board`, 4 seats | (-2.20, 1.40) | radius 0.60 | Seoul, Madrid and Vienna at 0.80 high sit at three seats; the fourth seat belongs to phone A's player |
| the paper padlock | `fake.PaperLock("game_locks")` (M21) | on a string from the drum rim at (3.05, 1.45, 1.35) | 0.30 x 0.36 | B15 only |
| the baton and the sand timer | `fake.Baton()` (M21) | (2.40, 2.30, 0.9) on a small peg; timer beside it | - | B15 only |
| the dial | `kit.town("dial")` | on the drum front, as in S07 | as the kit | hidden until B17 |

The town key is TW = (0, 36, 9.2, (0.3, 0.2, 0.6), 30) (`story.WIDE`).
The drum key is TD = (26, 28, 5.6, (3.3, 1.6, 0.9), 36).
The table key is TT = (-20, 28, 5.4, (-2.2, 1.2, 0.6), 36).

### B15 It looked consistent (6:30, 34 s) - Opus, BP-H

**The viewer must know at the end:** in 2025 a row in a table was the lock, the game was saved in five separate writes, and a browser tab woke the bots; each of the three broke.

**Light:** town green; from 14.0 the key light flickers (section 4.6).

**Beats.**

| t | motion | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 3.0 | From black. The town at rest; the three bots idle at their table. | TW | TITLE: "It looked consistent"; DATE: "July 2025"; CAP 0.6: "2025. The game runs on rented services. A bot has no process of its own." | the folk tune, in a minor key, 2 bars |
| 3.0 to 9.0 | A move card leaves the function doll (`kit.trip`, under Kong, to the drum, 1.2 s). At the drum it pins the paper padlock to the string (the lock swings in, 0.3 s). The card writes (a drawer blinks), tears the lock off (0.2 s) and flies back. A second move card arrives while the lock hangs: it bounces at the drum (0.3 s) and tries again after 0.5 s. | to TD by 4.0 | CAP 3.2: "The lock on a game was a row in a table. Insert the row: the game is yours."; plate on the paper lock: "game_locks"; sign: "a row, with no guard" | paper on wood; a soft bounce |
| 9.0 to 16.0 | The function doll takes the baton (it flies to the doll, 0.6 s) and starts a bot move: Madrid's card rises at the bots' table. At 11.0 the function doll fades to an outline (0.5 s): the service killed it. The baton hangs in the air where the doll's hand was, then drops onto its peg; the sand timer turns and runs (shown fast: 150 s in 3 s; its plate counts 0 to 150). Madrid's card hangs half out of the rack. Nothing at the table moves. | to TW by 10.0, `smer`; push 6% to the doll | CAP 9.2: "The bots had a second lock: a baton, also a row."; CAP 11.6: "The service killed the function after about 15 seconds. The baton stayed locked for 150."; plate: "bot_locks"; timer plate: "150 s" | a held breath of strings; sand |
| 16.0 to 25.0 | A new function doll snaps in (`outb`, 0.4 s). It saves a game: five row cards leave one after the other (0.7 s apart) to the five drawers; each drawer shuts after its card. After card 2, a pale second function doll (alpha 0.5) at (-0.9, 0.5) reads all five drawers at once (five thin threads, 0.4 s): drawers 1 and 2 are new (gold edge), 3 to 5 are old (grey edge). It plays a move on that mixed game. At the bots' table a second 4 of spades lands beside the first; both glow red. | to TD at 17.0; to TT at 22.0 | CAP 16.2: "A game was saved in five separate writes."; CAP 19.6: "A reader came between two writes and played on a half-saved game."; CAP 22.6: "Two fours of spades lay on one table."; plates: "write 1 of 5" to "write 5 of 5"; sign at the cards: "the same card, two times" | five drawer clicks; a wrong chord |
| 25.0 to 34.0 | Phone A's screen shows a browser tab with a ring that pulses each 5 s (shown each 0.8 s); at each pulse a thin thread goes to the function doll and one bot at the table plays a card. At 28.0 the phone's screen dims (the tab sleeps); the pulses stop; the bots freeze with a card half out. A wall clock on the bell tower runs 7 minutes in 3 s. | to (-16, 30, 7.6, (-2.6, -0.4, 0.6), 32) by 26.0 | CAP 25.2: "A browser tab woke the bots each 5 seconds."; CAP 28.4: "With the tab asleep, a table of bots stood still for about 7 minutes."; plates: "a browser tab", "7 min" | a soft ping, four times; then silence and a clock |

The paper lock, the baton and the outline doll are the picture of "fake": paper and string in a town of brass and stone.
**Stills:** 5.0 (does the lock read as paper?), 12.5 (the outline doll, the baton, the frozen card), 20.5 (two gold drawers, three grey, and the pale reader), 23.5 (two fours of spades), 30.0 (the dark phone and the frozen bots).
**Gate risks:** G3: the drawers behind the paper lock in key TD; the lock hangs left of the drawer column. G4: five "write n of 5" plates; they show one at a time, at the active drawer. G1: the flicker is a function of t.
**Sources:** BF110 to BF118.
**Border out:** continuous to B16; rest key TW.

### B16 What each screen saw (7:04, 30 s) - Opus, BP-H

**The viewer must know at the end:** pushes had no order, so a screen showed a wrong table; the belief bots got an empty log; and one stored row could give two different bot moves.

**Stage changes:** the paper lock and the baton are gone.
Three kites (M23, fake state) wait at the bell tower.
Vienna's notebook (M15, at 0.5 scale) stands beside Vienna at the bots' table.
Two small function dolls (green, 1.0 high) stand at (0.9, 2.6) and (1.9, 3.0) from 19 s: the left one has a trail of six used dice on the floor behind it ("warm"), the right one is clean ("fresh"); each holds a small Seoul (0.5).
**Light:** town green with the flicker.

**Beats.**

| t | motion | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 10.0 | Three moves happen at the bots' table (three cards, 0.6 s apart). For each, a bell rings and a kite leaves the tower for phone B: kite 1, kite 2, kite 3. Kite 2's thread sags and it flies slow; the kites reach the phone in the order 1, 3, 2. The phone's screen applies each as it lands: after kite 2, a card that left the table (the 8 of hearts) lies on the screen's table again, with a pale glow. | to (22, 28, 6.0, (3.3, -1.9, 0.9), 36) by 1.0 | TITLE: "What each screen saw"; DATE: "June 2026"; CAP 0.6: "A push told each screen the new table. A push carried no number."; CAP 5.4: "Pushes can arrive in another order. The screen then shows a card that is gone."; NUM1 6.6: "80 of 80", label "test runs with a phantom card"; sign at the card: "a phantom card" | three bells; a wrong chord |
| 10.0 to 19.0 | At the bots' table it is Vienna's turn. The function doll takes a sheet from the "game_logs" drawer: the sheet is blank. It gives the blank sheet to Vienna's notebook; the notebook's pages turn: each is empty. Vienna plays the king of spades (a trump) on a six of hearts. Madrid picks the cards up and its trump pile grows. | to TT by 11.0 | DATE 10: "8 July 2026"; CAP 10.2: "The belief bots need the game's log. The server gave them an empty one."; CAP 14.2: "They played blind, and gave their trumps away."; plates: "an empty log", "the notebook: blank" | a page flutter; a dry card |
| 19.0 to 30.0 | The two small function dolls rise. One row card leaves the "games" drawer and splits into two equal copies (a gold thread to each doll, 0.6 s). Each doll's small Seoul shows its rack: the same five cards. The warm doll's Seoul plays the 7 of clubs; the fresh doll's Seoul plays the jack of clubs. The two played cards rise side by side and a red "≠" sign stands between them. At 26.0 a board with ten small lamps rises at (1.4, 2.0, 1.9): six red, four green. | to (10, 30, 5.2, (1.4, 2.6, 0.7), 36) by 20.0 | DATE 19: "17 September 2026"; CAP 19.2: "One stored row, two server instances."; CAP 22.6: "The same bot, the same cards, two different moves."; CAP 26.2: "A self-test was red for six of ten bots."; plates: "warm", "fresh", "the same row" | two notes a tritone apart |

"Six of ten" is BF122 with the count of brains in that self-test (10; `ded8090b`, status A): WP0 confirms the 10 or the caption says "for six bots".
The cards of the two Seouls are fixed in `story.py`.
**Stills:** 7.5 (the phone's screen with the phantom card and its sign), 16.0 (the blank notebook and the trump on a six), 24.5 (two different cards with the sign between them).
**Gate risks:** G3: phone B's screen is small; the key at 1.0 s frames the phone at 30% of the frame width. G4: the "≠" sign against the DATE zone; it stands at z 1.2, low in the frame.
**Sources:** BF119 to BF123.
**Border out:** continuous to B17; rest key TW; the flicker stops at 30.0.

### B17 One number, one kernel (7:34, 34 s) - Opus, BP-I

**The viewer must know at the end:** a version number with one write made the game row safe; each push carries the version; the whole table moved into one C kernel that each device runs; a bot move is a function of the stored row.

**Stage changes:** the dial shows on the drum; the clock post rises at 9 s; the kites are in the real state (number flags).
The gold kernel doll (`kit.seed()`, 0.5 high) is inside the function doll; two more stand inside the phones (as in I01).
**Light:** town green, steady; from 17.0 to 19.0 the air goes to machine blue (the world colour and the rim light go from one entry to the other with `smer`).

**Beats.**

| t | motion | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 9.0 | The dial rises on the drum and shows 41 (0.5 s, `outb`). The five row cards of a save come out of the function doll tied in one bundle by a gold ribbon with a tag "41"; the bundle flies to the drum in one trip; the dial compares (a glint), all five drawers shut at once, the dial turns to 42. A second bundle with the tag "41" arrives: the dial shows 42, a red flash, the bundle goes back, takes the tag "42", comes again; the dial turns to 43. | TW to TD by 1.0 | TITLE: "One number, one kernel"; DATE: "16 June 2026"; CAP 0.6: "The game row gets a version number."; CAP 3.6: "All tables go in one write, and only if the version is still 41."; NUM1 6.2: "0", label "card faults in about 25,000 racing moves"; plates: "version", "one write" | a ratchet for each turn; a low buzz for the refusal |
| 9.0 to 17.0 | The clock post rises and ticks; at each tick a bot at the table plays (two ticks). Three kites leave with flags 42, 43, 44 and reach phone B in the order 42, 44, 43. The phone takes 42 and 44; kite 43 stops at the phone's edge, turns grey and drops. The screen's table is right. | to (22, 28, 6.0, (3.3, -1.9, 0.9), 36) by 10.0 | DATE 9: "18 June 2026"; CAP 9.2: "A clock in the database now wakes the bots."; CAP 11.8: "Each push carries the version. A screen drops a push that is older than its state."; NUM2 13.4: "0%", label "wrong tables in the same test" | ticks; three bells; a paper drop |
| 17.0 to 26.0 | The air turns blue. The function doll opens: the gold kernel doll stands on its stage. The town's paper rule sheets (a stack beside the function doll, "rules in TypeScript") fall into a crate. Both phones open their backs for 1.5 s: the same gold doll in each. A late move card arrives from phone A with a tag "round 6" while the table's sign says "round 7": the kernel doll does not take it; the card bounces back to the phone and the phone's own table puts the card back in the hand. | to TW by 18.0; push 8% to the function doll | DATE 17: "17 September 2026"; CAP 17.2: "The whole table moves into one C kernel."; CAP 20.4: "The server, the browser and the phone run the same kernel."; CAP 23.4: "A move that was made for an earlier round is refused."; plates: "the C kernel" at each gold doll | a deep bell; a soft bounce |
| 26.0 to 34.0 | The two small function dolls of B16 rise again, each now with a gold kernel doll. One row card splits to both. Both small Seouls play the same card, the 7 of clubs; the two cards rise side by side with a gold "=" sign. The lamp board shows ten green lamps. | to (10, 30, 5.2, (1.4, 2.6, 0.7), 36) by 27.0 | CAP 26.2: "A bot move is now a function of the stored row. Same row, same move."; NUM1 29: "3,520", label "test positions for each build"; plates: "warm", "fresh" | a clean unison |

**Stills:** 4.5 (the bundle, the tag and the dial), 14.0 (the grey kite at the phone's edge), 21.0 (three gold dolls: server, phone A, phone B), 30.0 (two equal cards and the "=" sign).
**Gate risks:** G3: the gold doll inside the open function doll is hidden by the doll's lower rim at elevation 36; the top half goes up 1.6 and back 0.9 (rule 5 of section 4.3 of `../STORYBOARD.md`) and the push-in key uses elevation 38. G4: NUM1 changes its text at 29; NUM2 leaves at 17.
**Sources:** BF130 to BF140.
The kernel refuses the late move with `TABLE_STALE_ROUND` (BF137); "puts the card back" is the optimistic revert of `docs/ARCHITECTURE_AS_A_PATTERN.md` 283-289.
**Border out:** dip to black.

### B18 The proof (8:08, 30 s) - Opus, BP-I

**The viewer must know at the end:** the server writes each move on a tape and survives a kill; a replay gives the same board; the bot's notebook lives in the game's row; the seven accounts of each city have fixed ids; each claim has a test with a number.

**Stage.**

| object | make | place | size | note |
|---|---|---|---|---|
| the server doll | `kit.doll(13)` (blue), closed | (-1.20, 0.80) | 2.40 | plate "one small server" |
| the kernel doll | `kit.seed()` scaled 1.6 | (0.30, -0.20) | 0.80 | in front, in the open |
| the tape and the punch | `kit.machine("tape")`, `kit.machine("punch")` | the punch at (1.20, -0.60, 0.5); the tape runs to +x and winds on a reel at (4.2, -0.6) | as the kit, at stage scale 2.2 | plate "the journal" |
| the game table | `kit.machine("shelf")` with one brass table | (-3.20, -0.80) | at stage scale 2.2 | plate "a game in RAM" |
| the game drawer | `rows.Drawer("games")` with two sections | (3.00, 1.60, 0.9) in a small drum (`town.Drum` at 60%) | - | section plates "the board", "bot memory" |
| the notebook | `notebook.Notebook(4)` with the cover plate "1,024 bytes" | (0.40, 1.20, 0.75) | - | Vienna's, at full size |
| the twin notebook | a second `Notebook` | (1.30, 1.20, 0.75) | - | hidden until 16 s |
| the comb | a brass comb 0.70 wide with 20 teeth | above the two notebooks | - | - |
| the accounts rack | `rows.Accounts()` (M22) | (-3.60, 1.60, 0.5) | 1.30 wide | hidden until 22 s; with the scroll "bots.c" |
| a second small drum | `town.Drum` at 40% | (-2.20, 2.40) | - | "a new database"; hidden until 25 s |
| the hammer | a wooden mallet 0.5 long | above the server doll | - | "kill" |

**Light:** machine blue, steady.

**Beats.**

| t | motion | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 8.0 | From black. Moves arrive (cards from stage left, one each 0.5 s); for each, the punch makes one hole and the server doll's stud blinks ("acknowledged"). At 3.0 the mallet strikes the server doll: it fades to an outline (0.3 s) and the brass game table fades with it. At 4.2 a new server doll snaps in. The tape runs back through the kernel doll's hands at speed (1.5 s); the game table comes back, card for card. | (6, 28, 7.4, (0.4, -0.2, 0.7), 32) | TITLE: "The proof"; DATE: "19 October 2026"; CAP 0.6: "The server writes each move on a tape: the journal."; CAP 3.4: "The test kills the server. The tape runs again through the kernel."; CAP 6.0: "Each move that got an answer is there."; NOTE 6.2: "By default the tape is not forced to disk at each move." | punch clicks; a mallet; a fast tape run |
| 8.0 to 14.0 | A finished game's tape winds into a small reel (a replay code); the reel rolls to a second kernel doll (a copy at (2.2, -1.4)), which sets up a second brass table. The two tables stand side by side; a gold thread joins each pair of equal cards (8 threads, a wave). | to (14, 28, 6.0, (1.6, -0.9, 0.6), 34) | DATE 8: "17 October 2026"; CAP 8.2: "A replay code rebuilds the board that the game ended on."; NUM1 9.6: "0 of 10,000", label "games differ"; NOTE 9.8: "before the fix: 196 of 9,988" | a reel; a chime |
| 14.0 to 22.0 | The notebook: three records are added (three pins, 0.3 s apart) while three holes are punched. It closes and slides into the drawer's section "bot memory"; the drawer shuts. The game table fades to an outline ("dropped from RAM"). A move arrives: the drawer opens, the table and the notebook come back. At the same time the twin notebook is rebuilt from the whole tape (pages fill in a blur, 1.0 s). The comb passes over both notebooks (0.8 s); each tooth glints. | to (2, 30, 5.4, (0.9, 1.0, 0.8), 36) | DATE 14: "31 October 2026"; CAP 14.2: "A bot's notebook is 1,024 bytes. It is built from the log, record by record."; CAP 17.4: "It is stored in the game's row. After a reload the bot knows the same things."; NUM2 19.2: "0", label "differences in 50,438 moves and 41,586 rows"; NOTE 19.4: "with a reload at each 7th step"; sign at the comb: "byte for byte" | pins; a drawer; a comb glide |
| 22.0 to 30.0 | The accounts rack rises. Seven small Moscow dolls stand on its drawers, each with a brass tag. The scroll "bots.c" unrolls over the rack. The second small drum rises; seven copies of the tagged dolls hop from the scroll into it (0.15 s apart). A plain doll with a phone brings a name card "%Moscow 8" to the rack; the card bounces back. | to (-14, 28, 5.6, (-3.2, 1.7, 0.7), 36) | DATE 22: "29 October 2026"; CAP 22.2: "Each city has seven accounts. Their ids are data in the code."; CAP 25.2: "So each database holds the same seven. A name with % belongs to a bot."; drawer 1 front: "id 2c58c4a2-a254-...", "name %Moscow 1", "bot fusion", "rating 1,000"; CAP 27.8: "Consistent by construction: each answer is a function of the stored row." | seven small knocks; a soft bounce; a final chord |

The accounts are one prop in this act, as the dispatcher asked.
The claim in plain words: the bots and the game agree across servers, reloads and databases because the ids are fixed data and each result is computed from the row and the log; a test proves each part.
**Stills:** 3.6 (the outline server and the tape), 11.0 (two equal tables with threads), 18.5 (two notebooks under the comb), 24.5 (seven tagged dolls and the scroll), 28.5 (the last caption with the whole stage calm).
**Gate risks:** G4: three DATE changes and two NOTE lines; each DATE swap has a 0.3 s gap. The drawer 1 text is small: the key at 22 s frames the rack at 35% of the frame width. G3: the kernel doll hides the punch at azimuth 6; the punch stands 0.9 to its right.
**Sources:** BF141 to BF153.
**Border out:** dip to black.

### B19 Smaller and faster (8:38, 44 s) - Opus, BP-J

**The viewer must know at the end:** from June to December 2026 the bots lost memory, bytes and time, and each step has a commit and a number.

**Stage.**

| object | make | place | size | note |
|---|---|---|---|---|
| the time rail | `timeline.Rail()` (M24) | x from -6.50 to 6.50, y 0.40, z 0.05 | 13.0 long | nine stops at x = -5.80 + 1.45 * i, i 0 to 8 |
| the month bands | cream strips on the floor in front of the rail with a month name | June: stops 0 to 1; July: stops 2 to 5; September: stop 6; November: stop 7; December: stop 8 | 0.25 deep, at y -0.35 | Oswald 0.16 |
| the stop posts | `timeline.post(i, date, hash)` | at each stop, y 0.40 | 0.50 high | plate: the date and the short hash |
| the toys | one or two for each stop: `timeline.Block`, `timeline.Clock2`, and the props below | at each stop, y from -0.20 to 1.20 | - | hidden until the camera arrives; they stay after it |
| Warsaw and St. Petersburg | `citydolls.make(5)`, `make(6)` at 0.9 high | Warsaw walks beside the camera along y 1.60 from stop 0 to stop 5; St. Petersburg from stop 4 to stop 8 | 0.90 | they look at each toy (`turn` to it) |

**Light:** machine blue; a spot (`#FFE2B0`, 0.6) on the active stop.
**Camera:** one glide along the rail: key i = (0, 24, 5.4, (x_i, 0.4, 0.6), 36) at the start of stop i's row, `smer` between stops (1.0 s of travel) and a hold for the rest of the row.

| t | stop (date, commit) | toy and motion | text |
|---|---|---|---|
| 0.0 to 4.0 | - | The rail lights from left to right (a gold run, 2.0 s). The month bands rise. Camera: (0, 30, 12.0, (0, 0.4, 0.4), 30), then to key 0. | TITLE: "Smaller and faster"; CAP 0.4: "June to December 2026. Each stop is one commit." |
| 4.0 to 8.5 | 0: 10 June, `439412a3` | A toy world table (scale 2.5) with a thick log book under it (a box 0.40 x 0.30 x 0.32); the book shrinks to a strip 0.04 thick (`Block.shrink`, ratio 8) with its ghost. | CAP 4.2: "A world keeps only the log lines that a play-out reads."; block sign: "8 times smaller" |
| 8.5 to 13.0 | 1: 12 June, `98cfbbc9` | The toy table folds flat into a brass plate 0.20 x 0.13 with rows of holes (0.6 s). Four marbles run a small groove where one ran (a `Clock2` with before 4, after 1). | CAP 8.7: "A play-out's state becomes about 200 bytes of bits."; clock sign: "about 4 times the play-outs" |
| 13.0 to 18.0 | 2: 4 July, `eb8e0b32` | A mini track (M14 at 50%) with a rail of 18 tiny worlds: horse 1 is far ahead after 3 worlds; a flag falls; the 15 other worlds stay dark. A `Clock2(2008, 1410)`. | CAP 13.2: "A race with a clear leader stops early."; NUM1 14.2: "900 to 50", label "worlds, about, on a clear lead"; clock sign: "2,008 to 1,410 µs for a decision" |
| 18.0 to 23.0 | 3: 6 to 9 July, `dbf0cfe3`, `58089d10`, `cbf60174` | Two blocks: `Block(56, 10)` "memory" and `Block(299, 47)` "download"; the second shrinks in two steps (to 155, then 47). A stack of 64 thin page tiles beside them drops to 18. | CAP 18.2: "The bot module for the browser loses memory and download size."; block signs: "56 MB to 10 MB", "299 KB to 155 KB to 47 KB", "64 to 18 pages" |
| 23.0 to 28.0 | 4: 9 to 10 July, `39fd171e`, `eed82782` | A tall cabinet of small drawers (1.0 high: `Block(1024, 32)` drawn as a cabinet) shrinks in three steps to a box of 0.19. The double clock (M18) beside it; a `Clock2(100, 94)`. St. Petersburg salutes. | CAP 23.2: "The solver's table of seen positions shrinks 32 times."; block sign: "1 MiB to 128 KiB to 32 KiB"; clock sign: "about 6% faster; the same results in 3,000 games" |
| 28.0 to 32.0 | 5: 11 July, `665a1c46` | A tiny book (0.08 x 0.06) lands on the double clock; a `Clock2(64, 56)`. | CAP 28.2: "A small book of solved ends answers at once."; block sign: "2.6 KiB"; clock sign: "about 64 to 56 ms" |
| 32.0 to 36.0 | 6: 17 September, `bc7f31cf` | A shelf of paper sheets with the stencil "TypeScript" tips; 40 sheets fall into the crate (M20). The gold kernel doll stands alone on the stop. | CAP 32.2: "The bots now live in C only. The TypeScript copy is deleted."; crate stencil: "15,488 lines" |
| 36.0 to 40.5 | 7: 9 November, `d0680469` | A brass game table with two plain human dolls (0.3) at it; under it a `Block(2016, 992)`: the notebook (M15 at 30%) slides out of the block and the block shrinks. | CAP 36.2: "A game whose seats read no notebook holds none."; NUM2 37.2: "2,016 to 992", label "bytes for a game in RAM" |
| 40.5 to 44.0 | 8: 19 December, `422d8265` | A table (radius 0.5) with four city dolls at 0.4 high (Miami, Seoul, Warsaw, Moscow): cards fly at a slow pace for 1.0 s, then at 2.5 times that pace. | CAP 40.7: "A table of bots alone now plays at bot speed."; sign: "animations at 2/5 of their time" |

Sound: a ratchet tick at each stop; a falling tone for each block; a rising tone for each clock; paper for stop 6.
"32 times" is 1 MiB / 32 KiB (D).
Warning: the µs and ms numbers come from different machines and builds; each one shows only at its own stop.
**Stills:** one at each stop, 2.5 s after its start: "Do the ghost and the block show the ratio? Is the commit plate readable?"
**Gate risks:** G4: block signs and clock signs of neighbour stops in one frame; a stop's signs dim to 40% when the camera leaves. G2: the camera speed at each stop is zero. G3: the walking dolls stay behind the rail (y 1.60), out of the toys' way.
**Sources:** BF160 to BF172.
**Border out:** dip to black.

### B20 The ladder again (9:22, 18 s) - Sonnet, BP-B

**The viewer must know at the end:** the eight dolls are the ladder of the start, and now each prop has a meaning.

**Stage:** the stage of B01 without the strength table; each doll's prop is active; a card table (radius 0.60) with four chairs (small turned stools) stands at (0, -1.60), and one stool is empty.
**Light:** violet.

**Beats.**

| t | motion | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 9.0 | From black. The ride of B01, faster. As the camera passes doll i (at 0.6 + 1.0 * i), its prop does one motion: the die rolls; a rule line lights; four tables lift on Seoul's rack; Madrid's fan snaps open with tables on its ribs; a pin drops in Vienna's notebook; Warsaw's arm slides to the last key; the double clock's button goes down; Moscow's two small tracks (M14 at 30% on its plaza) run and the stick lies down. | (-28, 18, 6.0, doll 0, 34) at 0.6 to (24, 18, 6.0, doll 7, 34) at 8.4 | plates, one as the camera passes each doll: "dice", "rules", "many worlds", "many worlds", "a notebook", "the cheap card", "the exact end", "two races and a stick" | the eight motifs, 1 s each, over the folk tune |
| 9.0 to 14.0 | Moscow opens: the small St. Petersburg is inside; it opens: a small Warsaw; it opens: a small Vienna (each `open` 0.5 s, 0.3 s apart). They close in reverse order by 13.6. | to (16, 22, 4.6, Moscow, 36) | CAP 9.2: "Each of the top four holds the one before it and adds one idea." | four wooden pops |
| 14.0 to 18.0 | The whole road in one frame. All eight dolls turn (`turn`) toward the card table. The empty stool slides back 0.15. | to (0, 26, 11.5, (0, 0.2, 0.7), 30) by 15.0 | CENTRE 14.4: "foolish.cards"; CENTRE2 15.4: "One seat is free." | the last chord |

The nesting claim rests on these lines: fusion is octogen with one parameter block (`C/FUSION.md` 12); octogen is "semtex's successor" (`C/OCTOGEN.md` 1) and semtex was "a cordite clone" (commit `bc427406`); cordite is "the successor to blackpowder" (`C/CORDITE.md` 12).
Seoul and Madrid stay closed: blackpowder is a new design and no copy of robusta.
**Stills:** 4.0 (a prop in motion with its plate), 11.5 (three dolls inside each other, open), 16.5 (the road and the free stool).
**Gate risks:** G4: eight plates in 8 s; each plate shows for 1.6 s over its doll and never two at once in the CAP zone (they are plates on objects). G3: the small dolls inside Moscow at 4.6 m; the top halves go up and back.
**Sources:** BF01, BF50.

## 8. Tools that WP0 writes

### 8.1 `B/tools/fusion_facts/` (the replayed decision of B11)

The model is `L/tools/imsg_facts/` (`run.sh`, one C file, the kernel linked at a named commit).

1. Build the native kernel of `foolish/c` at commit `9883e25e` with the flags of `make build/cnitro_eval`.
2. Play one game: 4 seats, `fusion` at seat 0, `octogen` at the other seats, the seed `9000001` (the first seed of the measured cells, `C/FUSION.md` 83).
   `cnitro_eval --strategy=fusion --opp=octogen --players=4 --inspect=9000001` prints each move of that game (`C/src/main_eval.c` 15, 271-277).
3. Compile a copy of `C/src/octogen_strategy.c` with one added call in `og_fusion_shadow`, after the fold of each world (`og_shadow_fold`): print the world index and the place of each alive candidate.
   Print at the end of the race: both picks, the mean difference, the standard error, the bar and the verdict of `og_fusion_overrules`.
4. Prove that the copy plays the same game: the `--inspect` transcript of the copy and of the unchanged file must be the same, byte for byte.
5. Take the first decision of seat 0 where the verdict is "overrule" and the candidates number three or four.
   If seed 9000001 has no such decision, take the next seed, and write the seed in the fact.
6. Print the rows for `B/game_b11.py`: the hand, the table, the trump, the hand counts, the candidates in rank order, the places for each world in both races (`quiet`, `noisy`), the tile for each world, and the facts `BF75.seed`, `.move`, `.worlds`, `.pinned`, `.noisy`, `.diff`, `.bar`.
7. Print from the same game one twins decision (each tile blank) as `BF75.twins_move`, with its cards, for B08.

The existing test hook `FU_TRACE=1` prints counts only (68 races, 23 overrules at bar 0; `C/FUSION.md` 228), so the tool needs step 3.
The tool writes its output in `B/` only.

### 8.2 `B/tools/ladder_facts/` (optional, open question Q1)

Run `cnitro_eval` for each rung against the rung below it, same deal, 4 seats, 2,016 pairs, seeds from 9000001.
This gives B01 one paired number for each step of the road.
It is a local job of about one hour on one core for the top rungs.

## 9. Kit plan

### 9.1 Code layout

```
movie3d/bots/                  a copy of movie3d/long/ (step 1 of the quick start in ../README.md)
    story.py                   times, text, plates, camera keys, MUST_SEE, the fixed tables (TABLE_B07 ...)
    facts.py                   BF01 to BF173
    game_b11.py                the real decision (from tools/fusion_facts)
    kit/                       the long cut's kit, plus:
        citydolls.py           M1 to M8, M10; CityDoll, make(i), handover(i), the motions of section 4.3
        road.py                M9
        worlds.py              M11, M12, M13
        notebook.py            M15
        solver.py              M18
        fusion.py              M14, M16, M17; stage(kit), FusionStage.race
        transformer.py         M19
        shelf.py               M20
        fake.py                M21, M23; stage(kit) for the town stage
        rows.py                M22
        timeline.py            M24
    scenes/
        b01_road.py  b02_dice.py  b03_worlds.py  b04_notebook.py  b05_cheap.py  b06_exact.py
        b07_races.py  b08_twins.py  b09_coin.py  b10_stick.py  b11_real.py  b12_measured.py
        b13_transformer.py  b14_left.py
        b15_looked.py  b16_screens.py  b17_number.py  b18_proof.py
        b19_smaller.py  b20_ladder.py
    tools/fusion_facts/        section 8.1
```

`film.py` finds a scene file from its id in lower case (`scenes/b07_*.py`), as it does for `i01_*.py`; `IDS` in `story.py` holds the film order.

### 9.2 Existing kit files

| file | use in this film | change |
|---|---|---|
| `kit/dolls.py` | `BOT`, `TOP`, `Doll`, `opened()`, `jump()` | none; `citydolls.CityDoll` uses the two meshes with its own material and scale |
| `kit/cards.py` | `Card`, `small`, `Swarm` | add a micro card atlas (0.045 x 0.062) for the toy tables |
| `kit/props.py` | `Board`, `Phone`, `Seed`, `Blocks`, `clock` | none |
| `kit/machine.py` | `Tape`, `Punch`, `Shelf`, `Signs` | none |
| `kit/town.py` | `kong`, `pg`, `Drum`, `rt`, `bells`, `cron`, `Dial`, `onion` | none |
| `kit/world.py` | floor, sky, lights | add `AIRS` (section 4.6) and the flicker term |
| `kit/mats.py` | materials | add the city colours and `paper`, `felt_grey`, `glass` |
| `kit/borders.py` | scene borders | add the `citydolls.handover(i)` border |
| `kit/gates.py`, `check.sh` | gates | section 11 |
| `kit/cam.py`, `ease.py`, `state.py`, `actor.py`, `mesh.py`, `zones.py`, `rng.py`, `boot.py`, `paths.py`, `join.py` | as they are | none |
| `kit/cloud.py`, `organ.py`, `facade.py`, `finale.py`, `room.py` | unused | none |
| `hud.py`, `hudplan.py` | lettering | add the plate kinds "board plate", "drawer text", "km post", "stencil" |
| `score.py`, `check_sound.py` | music | section 12 |
| `fast/`, `render.sh`, `grade.sh` | as they are | the dips to black of this film's borders |
| `../make_textures.sh`, `../textures.html` | doll paint | 8 city pairs, the reader doll, the teacher, the small plain dolls |

### 9.3 New props by size

| size | props |
|---|---|
| large | the eight city dolls with plinths and landmarks (`citydolls.py`); the fusion stage (`fusion.py`); the transformer (`transformer.py`) |
| medium | the toy world table with marbles (`worlds.py`); the notebook; the wire tree; the difference rail and the stick; the town stage's fake parts; the accounts rack; the time rail; the six retired toys |
| small | the road and posts; the card rack; the stands; the place ruler; the dice cup; the rulebook; the noise top; the pin; the coin and the scale; the double clock; the crate; the paper lock; the kite; the size block; the two-arc clock; the result board |

## 10. Work packages

WP0 comes first and BP-A second.
The other packages run after BP-A, two Blender jobs at a time through `L/tools/gpu.sh`.
Each builder follows `../BUILDER_NOTES.md`: stills first, then a motion draft, then a fresh critic agent that judges the stills against the beats.
Each package commits only its own files.

| order | package | model | files to create | work | needs |
|---|---|---|---|---|---|
| 1 | WP0 | Opus | `B/story.py` (the rows of B01 to B20, the fixed tables), `B/facts.py` (BF01 to BF173), `B/tools/fusion_facts/`, `B/game_b11.py` | Copy `L` to `B`. Read each "A" fact again at its source and set it to "V" or correct it. Check each caption against the timing rule. Run the tool of 8.1. | the Mac, the kernel build |
| 2 | BP-A | Opus | `kit/citydolls.py`, `kit/road.py`, `kit/worlds.py`, the textures, gate G9, the `AIRS` of `kit/world.py` | Build M1 to M13. Give Alex one still of each doll from the front and from three quarters before any scene starts. | WP0's rows |
| 3 | BP-B | Opus | `scenes/b01_road.py`, `scenes/b20_ladder.py` | The road, the two rides, the strength table. | BP-A |
| 3 | BP-C | Sonnet, Opus | `scenes/b02_dice.py`, `scenes/b03_worlds.py` | Dice, rulebook, many worlds, the stall. | BP-A |
| 3 | BP-D | Opus | `kit/notebook.py`, `kit/solver.py`, `scenes/b04_notebook.py`, `scenes/b05_cheap.py`, `scenes/b06_exact.py` | M15, M18 and three scenes. | BP-A |
| 3 | BP-E | Opus | `kit/fusion.py` (stage, tracks, tops, coin, scale), `scenes/b07_races.py`, `scenes/b08_twins.py`, `scenes/b09_coin.py` | M14, M16 and the first half of the fusion act. | BP-A |
| 4 | BP-F | Opus | `kit/fusion.py` (pin, rail, stick: sent to BP-E as a patch), `scenes/b10_stick.py`, `scenes/b11_real.py`, `scenes/b12_measured.py` | M17 and the second half of the fusion act. | BP-E's stage; WP0's tool for B11 |
| 3 | BP-G | Opus, Sonnet | `kit/transformer.py`, `kit/shelf.py`, `scenes/b13_transformer.py`, `scenes/b14_left.py` | M19, M20 and two scenes. | BP-A (the plain doll textures) |
| 3 | BP-H | Opus | `kit/fake.py`, `scenes/b15_looked.py`, `scenes/b16_screens.py` | M21, M23, the town stage and the two "fake" scenes. | BP-A; `kit/notebook.py` from BP-D |
| 4 | BP-I | Opus | `kit/rows.py`, `scenes/b17_number.py`, `scenes/b18_proof.py` | M22 and the two "real" scenes. | BP-H's stage |
| 3 | BP-J | Opus | `kit/timeline.py`, `scenes/b19_smaller.py` | M24 and the time rail. | BP-A; `kit/solver.py` from BP-D |
| 3 | BP-S | Sonnet | `score.py` rows for B01 to B20 | Motifs and mechanism sounds; `check_sound.py` green. | `story.py` |
| 5 | BP-X | Opus | no new files | Integrator: each gate on each scene, each border, the audit "nothing unexplained on screen", the rough cut with `fast/race.sh`. | all |
| 6 | BP-R | Haiku | no new files | Render runner: `./render.sh WORKDIR --preset fast`, then `./grade.sh`. | Alex's yes after the rough cut |

BP-E owns `kit/fusion.py`, and BP-H owns `kit/fake.py`; a later package sends a patch to the owner.

## 11. Gates

| gate | extension |
|---|---|
| G1 | as it is; each marble, top, tile, kite and paper sheet has a closed-form path of t |
| G2 | add the `citydolls.handover` border (B04 to B07) and the continuous borders B07 to B11, B13 to B14, B15 to B17 |
| G3 | the stills and risks of each scene give the MUST_SEE list of `story.py` |
| G4 | add the new plate kinds to the text boxes |
| G5 | read `B/facts.py`; refuse a T fact without a tool value; refuse a fact with status "A" in the final render; a table printed with "example" needs a D fact |
| G6 | as it is; the named draws are `B02.die`, `B03.setA`, `B03.setB`, `B04.world.N`, `B07.world.N`, `B08.world.N`, `B09.runA`, `B09.runB`, `B10.world.N`, `B13.attention`, `B13.paper`, `B14` |
| G7 | house style: add the word list of section 4.7; refuse "robot", "cab" and "taxi" in each text and each object name |
| G9 (new) | a `CityDoll` root has the two lathe halves, add-ons from its model sheet and nothing else: the gate reads the allowed child names from `citydolls.SHEETS` and refuses any other mesh, each light and each armature under a doll |

## 12. Sound

- The base is the folk tune of the long cut in B01 and B20; B15 plays it in a minor key.
- Each doll has a motif of 3 to 4 s that `score.py` makes; the model sheets give the mood.
- Mozart (died 1791) and Chopin (died 1849) are in the public domain: `score.py` plays the named bars.
- For the other six cities the film shows the song's name on a plate and plays an original motif in the mood of the model sheet.
  Warning: a recording or a melody of Kygo, Robin S, LE SSERAFIM or Celia Cruz needs a licence; Prokofiev (died 1953) and the Soviet anthem (Alexandrov, died 1946) are still protected in some countries. See open question Q4.
- One sound for each mechanism: dice, pencil tick, marble roll, horse gallop, bead click, stamp, rail click, top spin, coin, pin tap, tile click, sliding rule, paper tear, drawer, kite flutter, ratchet (the dial), punch, mallet, comb, paper fall.
- The fake scenes (B15, B16) use paper and wind sounds; the real scenes (B17, B18) use brass and wood.

## 13. Risks

| risk | effect | action |
|---|---|---|
| The toy world tables are many small objects. | Slow frames; shadows of hundreds of parts. | Marbles are one point object; micro cards are textured quads; one stand-in shadow for each table (`../BUILDER_NOTES.md`, "Speed"). |
| B10 has five steps in 42 s. | The viewer loses the thread. | The five "Step" captions; a rest of 1 s after each; the critic judges B10 with the sound off. |
| B11 needs the tool. | The scene has no numbers until WP0 finishes. | G5 keeps B11 out of a render; BP-F builds it on B10's stage with the rows of case B. |
| A standard error is a hard idea. | "What is that stick?" | The caption "how far luck alone can reach", the NOTE, and three cases side by side in time. |
| A doll with add-ons and a moving prop can read as a robot. | It breaks Alex's rule. | G9; no joints on the body; BP-A's stills go to Alex first. |
| City costumes can read as caricature. | Offence. | The sheets use dress, pattern and landmarks; the faces differ only in hair and blush; Alex sees the eight stills first. |
| The transformer threads are thin bright lines. | Noise at 1 or 2 samples. | Tubes of radius 0.004 or more with flat emissive paint; 6 sides. |
| "A" facts come from commit bodies. | A wrong number on screen. | WP0 reads each one again; G5 refuses status "A" in the final render. |
| The ladder numbers of B01 are of two kinds. | A viewer compares them as one scale. | Two places on stage with two labels, or the tool of 8.2 (Q1). |
| Act V names bugs of 2025 and 2026 with dates. | A viewer thinks that the site is broken now. | Each fake beat has a DATE; B17 and B18 give the fix date and the test. |
| The paper lock can read as a real padlock. | The "fake" does not show. | It swings, flutters and tears; the still at B15 5.0 asks the critic this question. |
| The film is 9:40, above the 9 minutes of the brief. | Length. | Act V is new (34 + 30 + 34 + 30 s). To cut 40 s: remove B14's last two beats (5 s), shorten B19 to seven stops (9 s), shorten B03 and B04 by 5 s each, and B01's ride by 6 s, B12 by 4 s, B20 by 6 s. |

## 14. What the picture makes simple

- A candidate's score is the mean place plus a trump-keep tax (`OG_TRUMP_KEEP=40`); the film shows the mean place only.
- A race has stages and world budgets by table size; the film shows one drop of one candidate.
- The stage shows 12 worlds; the sign gives the real count.
- The noise draws from the play-out's own random stream, so the deals of later cards can move between candidates (`C/FUSION.md` 51-52, 149-151); "the same worlds" is true of the dealt hands at the start of each play-out.
- Fusion also uses the exact solver and the book of solved ends as octogen does; B10 leaves them out.
- "St. Petersburg inside Moscow" is true of the code: fusion is octogen with one parameter block.
- The noise top has two red faces of six; the real share is 30% (BF52), and the caption gives it.
- In B15 the three faults are shown one after the other in one town; they belong to July 2025 to June 2026.
- In B16 the phantom card comes from a test model with reordered pushes; the film shows one clear case.
- In B17 the version is shown as 41 to 43; a real game counts from 0.
- In B17 the screen still keeps its own newest-version mark in host code (`docs/ARCHITECTURE_AS_A_PATTERN.md` 760); the film says "a screen drops", which is true.
- In B18 the journal belongs to the C server of October 2026; the account rows live in SQLite there.
- In B18 "dropped from RAM" is the eviction of a game from the journal's overlay.

## 15. Open questions for Alex

1. **The strength numbers of B01.** The repository has a paired number for the top rung only.
   Recommended: run the tool of 8.2 (each rung against the rung below, 4 seats, 2,016 pairs) and show one number for each step of the road.
2. **Which "transformer"?** The repository has the small policy transformer `nitro` (May to June 2026) and a bot that asked a hosted language model (`gpt_strategy.ts`, removed from play in January 2026 for speed).
   Recommended: the 3D model is `nitro`; add the hosted-model bot as one more toy in B14 (a plain doll that holds a telephone and waits) if you want it named.
3. **Real attention weights.** The weights were in `/tmp` and are gone.
   Recommended: draw a fixed pattern and name the mechanism; a retrain from `ff0ff3b8~1` costs about 2.3 h and changes nothing for the viewer.
4. **The songs.** Recommended: name each song on a plate, play Mozart and Chopin as written, and play original motifs for the other six.
5. **The length.** The film is 9:40 with the consistency act.
   Recommended: keep it; the cut list in section 13 brings it to 9:00 if you want that.
6. **St. Petersburg's headwear.** The sheet uses the knight's helm as the lead idea and a tutu ring as a small one.
   Recommended: keep the helm (it ties "Dance of the Knights" to the chess clock of the exact solver); say so if you want the ballet as the lead.

## 16. Claims that are open

These claims stay off the screen until someone reads the source.

- UNVERIFIED: a mean place for Madrid (firecracker) against any field (BF12).
- UNVERIFIED: a measured strength number for `cordite_max`; the code comment gives the world budget only.
- UNVERIFIED: a win rate of the transformer against `handwritten`; the README sentence is the only source.
- UNVERIFIED: the text of `c_base` `auth/names.c` for the "%" rule (the claim comes from the comment in `bot_seed.c`).
- UNVERIFIED: a commit that ties one live incident to a stolen 10 s game lock; the sentence in `5ebe11c8` about two fours of spades is the evidence for the torn save.
- UNVERIFIED: the count "ten bots" in the self-test of B16 and B17 (BF122 gives six red; the total comes from `ded8090b`, read by an agent).
- UNVERIFIED: the words "fake consistency" in the repository; no file and no commit uses them, so Act V is this storyboard's reading of Alex's phrase.
- Read by a research agent and not by the writer (status "A"): BF21, BF22, BF28, BF41, BF83 to BF85, BF90 to BF96, BF99, BF100, BF111 (lines), BF112, BF114 (body), BF117 to BF119, BF122 (names), BF124, BF131 (6,000), BF133 (98%), BF136, BF137, BF142, BF147, BF153, BF161, BF163 to BF168, BF172 (numbers).
- NOT FOUND: a "worlds per second" number in any file.
- NOT FOUND: the commit that added the bitboard exact solver (`C/CORDITE.md` 142-195 gives its numbers with no date).
- NOT FOUND: the test file `e2e/race_conditions.test.ts` that two docs name; the kernel tests of BF137 hold the guard now.
