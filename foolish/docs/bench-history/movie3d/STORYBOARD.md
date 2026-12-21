# Storyboard: "One move. Fourteen servers." (the long cut)

This file is the plan of the long cut of the 3D film in this folder.
A builder can build one scene from its section, from "Conventions" and from "Shared kit" alone.
The short cut (2:46, `film.py`, `hud.py`, `story.py`) stays as it is until the long cut replaces it.

## 1. Quick reference

| item | value |
|---|---|
| length | 17:28 (1,048 s) |
| frame | 1920 x 1080, 60 frames a second, 62,880 frames |
| scenes | 24: S01 to S23 in 7 acts, and the interlude I01 (`STORYBOARD_I01.md`); each scene renders alone |
| explanation | on-screen text only: captions, plates on objects, numbers |
| sound | the Korobeiniki score, card samples, one sound for each mechanism |
| render estimate | 29.3 h main pass + 3.5 h lettering pass at the measured rate; plan for 33 to 42 h |
| new code | `movie3d/long/` (section 6) |
| work packages | 19 (section 9): 12 Opus, 7 Sonnet, and one Haiku render runner |

The render rate comes from the short cut: 9,990 frames took 280 min (main) and 33 min (lettering), so 1.68 s and 0.20 s a frame.
New scenes hold more objects than the short cut, so the plan adds up to 30%.
The full render takes four to five nights of 8 h.
A review cut at 30 frames a second and half size comes first (about 5 h), so the long render starts only after Alex saw the whole film.

## 2. What the film says

The viewer follows one card: the ace of hearts that Player A plays against Player B.
Every server in the history must do the same four jobs for that card.
The film names the four jobs once and then shows, for each of the 14 builds, which object does each job and how long the card waits for it.

| job | word on screen | meaning |
|---|---|---|
| 1 | CHECK | Who sent this move? |
| 2 | PLAY | Is the move legal, and what is the new board? |
| 3 | KEEP | Save the game. |
| 4 | TELL | Show the move to the other seats. Each seat sees only its own cards. |

The argument of the film, in one line: each build removed trips, and the build with zero trips runs on the smallest machine.
A "trip" is one network round trip that the server makes while it handles one move.
The film counts trips with beads (section 4.5), and the count falls from 21 to 0.

The film keeps the marketing force of the short cut in three places.
The opening promises the end number.
Each act ends on a number that beats the act before it.
The finale is the one-second stack shot of the short cut, with the labels repaired.

The film also says what did not work.
M5 was not faster.
M8 stalled as shipped.
M12 uses more CPU than M11 at human pace.
The last server does not sync the disk on each move.
These lines stay in: they are the reason a technical viewer believes the large numbers.

### 2.1 Acts

| act | scenes | time | subject | ends on |
|---|---|---|---|---|
| I | S01 to S03 | 0:00 to 1:40 | The card, the four jobs, the test | "The same punched roll every time." |
| II | S04 | 1:40 to 2:30 | M0, one Node process | 55.5 moves/s |
| III | S05 to S11 | 2:30 to 7:21 | M1 to M7, a rented town (Supabase) | 154.6 moves/s, and a wait that the town sets |
| IV | S12 to S13 | 7:21 to 9:11 | M8 to M9, a server that exists only during a call (Lambda) | 19.1 ms, of which 14 ms is the way in |
| V | S14 to S17 | 9:11 to 12:20 | M10 to M13, one small machine | 52,672 moves/s |
| - | I01 | 12:20 to 13:23 | An interlude: the same game in iMessage | 0 trips to our server |
| VI | S18 to S21 | 13:23 to 16:23 | Inside the last server | 0.3% of the wait is the server |
| VII | S22 to S23 | 16:23 to 17:28 | One second, slowed down | foolish.cards |

### 2.2 Scene list

`t0` is the start in the film.
"Model" is the model of the agent that builds the scene.

| id | t0 | len s | build | title | model | package |
|---|---|---|---|---|---|---|
| S01 | 0:00 | 24 | - | One tap | Opus | P-A |
| S02 | 0:24 | 42 | - | The four jobs | Opus | P-A |
| S03 | 1:06 | 34 | - | The test (a barrel organ) | Sonnet | P-B |
| S04 | 1:40 | 50 | M0 | One process and a clock | Sonnet | P-B |
| S05 | 2:30 | 83 | M1 | A rented town | Opus | P-C |
| S06 | 3:53 | 22 | M2 | Ten trips fewer | Sonnet | P-D |
| S07 | 4:15 | 56 | M3 | The lock becomes a number | Opus | P-C |
| S08 | 5:11 | 20 | M4 | One rope, three bells | Sonnet | P-D |
| S09 | 5:31 | 46 | M5 | Bytes, and the rules in C | Opus | P-E |
| S10 | 6:17 | 46 | M6 | The whole table in C | Opus | P-E |
| S11 | 7:03 | 18 | M7 | The last build in town | Sonnet | P-D |
| S12 | 7:21 | 64 | M8 | A server that is not there | Opus | P-F |
| S13 | 8:25 | 46 | M9 | One write. Pushes after the answer. | Sonnet | P-G |
| S14 | 9:11 | 59 | M10 | One small machine | Opus | P-H |
| S15 | 10:10 | 46 | M11 | The tape | Sonnet | P-I |
| S16 | 10:56 | 49 | M12 | Send the move, not the board | Opus | P-H |
| S17 | 11:45 | 35 | M13 | No view without a viewer | Sonnet | P-I |
| I01 | 12:20 | 63 | - | The same game in iMessage | Opus | P-M |
| S18 | 13:23 | 34 | now | The map | Opus | P-J |
| S19 | 13:57 | 80 | now | One move, slowed two million times | Opus | P-J |
| S20 | 15:17 | 38 | now | What happens later | Sonnet | P-K |
| S21 | 15:55 | 28 | all | Where the wait is now | Sonnet | P-K |
| S22 | 16:23 | 43 | all | One second | Opus | P-L |
| S23 | 17:06 | 22 | - | The card lands | Opus | P-L |

## 3. Corrections to the short cut

The sources contradict these lines of the short cut (`story.py`, `hud.py`, `film.py`) and of its notes.
The long cut uses the corrected line.
"V" means that the source line was read for this film; WP0 read every line again on 20 December 2026.

| # | short cut says | the source says | source | long cut |
|---|---|---|---|---|
| C1 | M6: "The C kernel arrives. The rules run as WASM in the function" | The C rules already run as WASM in the function at M5 (row M-1). Commit 4fb1c1339 of 2026-07-03 made the switch. M6 moves the whole table into C: seats, masking, the commit, the bot drive. | V: `git show 9270d6361:supabase/functions/_shared/actions/attack.ts` lines 5-10; `git show 53955c78e:` the same file still holds the TypeScript rules | The C rules arrive in S09 (M5). S10 (M6) is "the whole table in C". |
| C2 | M12: "Four workers become one", and M10 shows four worker figures | The measured nano ran 2 request workers at M10 and M11, and 1 from M12. The compiled cap was 4; the count follows the CPUs. | V: `scripts/milestones.txt` rows M4 to M7 (`CBASE_REQ_WORKERS=2`, then `1`) | Two worker figures in S14 and S15. S16 says "two workers become one". |
| C3 | M1: "About 10 REST calls in sequence" | One attack makes 11 round trips before the answer: 1 to GoTrue, 7 to PostgREST, 3 to Realtime. The bot loop then makes 10 more, also in a game with no bots. | V: `956918be2:supabase/functions/_shared/utils.ts` 37-39, 80-84, 98, 243-301, 371-373, 416-425, 526-549; `auth.ts` 23; `bot_actions.ts` 128. lines 366-373 | 11 red beads and 10 amber beads in S05. |
| C4 | M2: "A faster copy of the game. The lock tables stay" | True, but the larger change is left out: a human move no longer starts the bot loop, and the broadcasts no longer hold the answer. | V: `30a38591b:supabase/functions/attack/index.ts` line 18 (`false`). `utils.ts` 153, 269-330 | S06 shows the ten amber beads fall off. |
| C5 | M0: "A 1 s timer sends every push" | The timer sends every push that carries a board. The deal and the refill messages go at once. | V: `e4245f12e:textVersion/network/server.ts` 1176, 1247-1251, 1254-1297 | "Each new board waits for the next tick." |
| C6 | M1 shows "1178 ms, median move" with no condition | At human pace with 96 games, 2 of the 3 runs made no move in the window. 1,178 ms is the median of the one run that moved. | V: RESULTS.md, hum96 r1 row M-5fix, and "Notes on single rows" | The number carries the line "in the one run of three that moved". |
| C7 | M5 shows "532 ms" as one number | 532 ms is the mean of three runs that gave 95 to 1,392 ms. | V: RESULTS.md, hum96 r1 row M-1 | "95 to 1,392 ms over three runs". |
| C8 | M13: "An absent seat costs nothing" | The seat's cast still goes out. What is cut is the view: the full masked board for a dashboard, which is built only when one of the user's connections would take it. | V: `foolish/server/src/app/table_ops.c` 933-973. V: `fanout.c` 105-112 | "A view is built only when a screen will take it." |
| C9 | M9 title: "One write, MQTT pushes" (as one step) | The move to IoT Core MQTT happened in commits before #372. #372 made the single write and sent the publishes in parallel. Both are in M9, so the title is not wrong, but the cause of the speed is the write and the order. | V: commits fa2cd53d8, fb94c747e, e08fd6e39; RESULTS.md "M2 to M3" | S13 names the three changes apart. |
| C10 | (CBASE_SPEEDUPS.md) group commit pays "one WAL sync" | The store runs `synchronous=NORMAL`: a commit writes the WAL and does not sync. | V: `cef6bcb3b:c_base/providers/local/src/store/store_sqlite.c` 7, 404, 756 | S14 says "one transaction", never "one sync". |
| C11 | (CBASE_SPEEDUPS.md) "16 B of journal" per move | 16 bytes was the first, range-coded format (M11). The fixed record of M12 and later is 26 bytes (measured with the server's own writer) for a one-card move. | V: `foolish/server/src/store/journal.c` 129-196 | 16 bytes in S15, 26 bytes in S19. |
| C12 | (CBASE_SPEEDUPS.md) "three threads by default" | The process has five long-lived threads: loop, request worker, job worker, journal flusher, SQLite checkpointer. | V: `journal.c` 1876, 2912; `store_sqlite.c` 512; `foolish_app.c` 145 | Five figures in S18. |
| C13 | (2D film v3) from us-west-2: "M1fix 1,354 ms, M2 1,095 ms" | RESULTS.md gives no move in the window for M-5fix at r2, and 11,107 ms (1,243 to 22,381) for M-4. | V: RESULTS.md, hum96 r2 | S21 uses RESULTS.md. |
| C14 | M1: the JSON copy comes first | The rules run first. `JSON.parse(JSON.stringify(game))` then makes the copy that the push needs. | V: `956918be2:supabase/functions/_shared/actions/attack.ts` `executeAttack` | S05 plays the move and then copies. |
| C15 | (first storyboard) M4 writes the log after the answer | The answer waits for the log write. The push leaves before it. The bot loop writes no log, because the loaded logs are lazy: 1 POST and 4 trips. | V: `53955c78e:supabase/functions/_shared/utils.ts` 221-296 | 3 red and 5 amber beads, as before, with the right names. |
| C16 | (first storyboard) M8 makes five lookups and then two POSTs | The program takes one listener list at a time: view A, view B, cast A, POST A, cast B, POST B, spectators. The bench listens to the cast topics only. | V: `bea9d1976:c_base/src/app/fanout.c` 31-62 | S12 shows this order. |
| C17 | (first storyboard) M10: a move does not wait for the checkpointer | A writer waits when the log holds 8,192 frames. | V: `cef6bcb3b:` `store_sqlite.c` 391-404 | "A move rarely waits for it." |
| C18 | (first storyboard) "the slowest pushes" | The number is the push p99. | V: RESULTS.md | "one push in a hundred". |
| C19 | (first storyboard) M3 is the largest step in town | It is not, at full crank: M6 gains 5.6 times, M3 gains 3.7 times. | V: RESULTS.md, sat40 r1 | The line is off the screen. |
| C20 | (first storyboard) S19: the move's version must equal the table's version | The kernel refuses a move from an earlier round: it compares the version that the player saw with the version at which the round began. | V: `foolish/c/src/table.h` `table_act` | S19 compares with the start of the round. |

## 4. Conventions

### 4.1 Names and units

- The screen names the builds M0 to M13.
  They are the rows M-6 to M7 of `../RESULTS.md`, in order.
- Screen M1 shows the patched row M-5fix, and screen M8 shows the patched row M2fix.
  Each of those scenes says so in a caption and keeps the footnote on screen for the whole scene.
- Write "ms" for milliseconds and "µs" for microseconds on screen.
- Write "moves/s" for throughput.
- "Human pace" is the shape hum96: 96 games, each seat thinks 2 to 4 s, so the players offer 48 moves/s.
- "Full crank" is saturation: zero think time.
  It is sat96, and sat40 on the Supabase rows.
- "Same region" is arm r1. "Other coast" is arm r2 (us-west-2 to us-east-1, about 70 ms).
- A number on screen is the mean of 3 runs unless the caption says another thing.
- Use digits with a thousands comma: 52,672.

### 4.2 The world

The world of the short cut stays: a black lacquer khokhloma floor, 14 matryoshka dolls on a logarithmic spiral, each doll 0.88 of the one before.
A doll is the server process of its build.
When a build needs services outside the process, they stand on the floor around the doll.
When a build has all four jobs in one process, the doll opens and the mechanism is inside it.

Era colours are those of the short cut.

| builds | era | doll colour | air |
|---|---|---|---|
| M0 | one process | gold | warm amber |
| M1 to M7 | the town | green | green |
| M8 to M9 | the call | orange | red |
| M10 to M13 | the machine | blue | blue |
| S18 to S20 | inside | blue, wood walls | warm amber and blue |
| S22 to S23 | finale | all | violet |

### 4.3 Staging rules

The short cut let the doll stand in front of the thing it explains.
These rules stop that.

1. In a scene where services stand on the floor, the doll stands at the rig origin and no labelled object stands in the box `|x| < 1.3, 0.3 < y < 3.5` behind it.
2. While a card flies between services, the camera elevation is 24 degrees or more.
3. Each scene lists MUST_SEE pairs: a time and an object.
   At that time a ray from the camera to the object's centre must hit the object first, and the object's screen box must be 80% inside the action area.
   Gate G3 checks it.
4. The action area is the frame without the text zones that are active at that time (section 4.4).
   No MUST_SEE object and no flying card may cross an active text zone.
   Gate G4 checks it.
5. A doll that opens to show a mechanism moves its top half up and back (`+y`, away from the camera), never toward the camera.

### 4.4 Text

All text is 3D gold or cream lettering in the lettering pass (the pass of `hud.py`), in the font Oswald.
The lettering camera sees 16 x 9 units; 1 unit is 120 pixels.

| zone | place (units, centre origin) | holds | size | colour |
|---|---|---|---|---|
| TAG | x -7.45, y 3.52 | build name, "M7" | 1.15 | era colour |
| TITLE | x from -6.2, y 3.74 | scene title | 0.72 | gold |
| DATE | x -7.42, y 2.60 | commit date | 0.28 | cream |
| NUM | right edge 7.45, y 3.66 and 2.02 | two large numbers with a 0.30 label under each | 0.98 | gold, era colour |
| PLATE | right edge 7.45, y 0.95 | the time plate, "slowed 15 times" | 0.34 | cream |
| BEADS | right edge 7.45, y 0.25 | the bead rail (section 4.5) | - | red, amber |
| CENTRE | centred, y 2.3 | a large line (S01, S23) | 0.98 | gold |
| CENTRE2 | centred, y 1.3 | the line under it | 0.60 | cream |
| CAP | centred, y -3.30 and -3.82 | caption, 1 or 2 lines, 60 characters a line at most | 0.44 | cream |
| NOTE | right edge 7.45, y -4.28 | footnote | 0.25 | cream |
| CARD | x 2.4 to 7.45, y -2.4 to 2.6 | the build card (section 4.6) | 0.40 | gold, cream |

Rules:
- `TITLE` and `NUM1` fit beside each other: the widest title is 5.9 units and the widest number 3.6 (measured in Oswald with Blender).
- `NUM`, `PLATE` and `BEADS` leave when the build card enters, because the card needs their place.
- One caption is on screen at a time.
- A caption stays for `max(2.5, characters / 17)` seconds at least, and there is a gap of 0.3 s between two captions.
- A caption starts at the time its scene table gives and ends 0.3 s before the next caption or at the end of its row.
- If a caption cannot meet the rule, WP0 makes its row longer by whole seconds and moves every later start; the film may grow by up to 30 s this way.
- A caption states one fact in the active voice.
- The same word names the same thing in the whole film: "trip", "move", "push", "view", "cast", "seat", "build".
- Text enters and leaves with the swing of the short cut (`hud.py` `pose`).
- Plates on objects (the `part()` plates of `film.py`) name each object the first time it is on stage, and stay.
- Every digit on screen comes from `long/facts.py` (gate G5).

In the scene tables below, text is written as `ZONE time: "text"`, as it is printed.
`story.py` holds each number as a reference to a fact of section 5: `{F13.move}` is the number with its unit, `{F13.move:n}` is the number alone.
The text cells are made from `story.py`, and `story.py` wins where a cell differs.

### 4.5 The beads

A trip is one network round trip that the server makes for the hero move.
Each trip moves one bead on the bead rail in the lettering pass, and one wooden click sounds.
A red bead is a trip that the answer waits for.
An amber bead is a trip that the answer does not wait for; a push may leave before the answer, but the mover does not wait for it.
The rail leaves when the build card enters.
At `marks["necklace"]` the beads fly in from the place of the rail and become a necklace on that build's doll.
The doll keeps the necklace for the rest of the film, so the finale shows the trip count of every build.
The rail is a gold wire 3.0 units long; a bead is a sphere of radius 0.085.

| build | red | amber | counted for |
|---|---|---|---|
| M0 | 0 | 0 | - |
| M1 | 11 | 10 | 2 humans, no bots, warm worker; the amber beads are the bot loop |
| M2 | 9 | 3 | the 3 broadcasts |
| M3 | 3 | 8 | 3 broadcasts and a bot loop of 5: lease, load, commit, log, release |
| M4 | 3 | 5 | 1 POST with three broadcasts and a bot loop of 4: lease, load, commit, release |
| M5 | 2 | 5 | cold cache; 1 POST and the same bot loop of 4 |
| M6 | 2 | 1 | cold cache; 1 POST |
| M7 | 2 | 1 | the same |
| M8 | 9 | 0 | warm container; the bench's two listeners |
| M9 | 1 | 5 | warm container; 5 publishes |
| M10 to M13 | 0 | 0 | - |

The counts are exact for a one-card attack with two humans, no bots and no conflict.
`facts.TRIPS` names each trip.

Sources: facts F60 to F69.

### 4.6 The build card

Each build scene ends with the build card: four lines that say which object does each job, then the trips.
The card holds for 4 s while the stage rests, and the camera frames the stage on the left half.
The exact lines are in each scene.
Form:

```
M3
CHECK   the function, with a public key
PLAY    TypeScript rules
KEEP    Postgres, one fenced transaction
TELL    Realtime, three POSTs
TRIPS   3 the answer waits for, 8 it does not
```

### 4.7 The time plate

When the hero move plays, the PLATE zone says how much the film slows it: "slowed 15 times".
The value is the screen time of the move divided by the real median, rounded to two digits.
`story.py` computes it from `s.hero`.
A scene that speeds a wait up (S04, the 1 s timer) says "real time".

### 4.8 The hero card and the four studs

The hero card is the ace of hearts of the short cut (`hero_mesh`).
It has four gold studs on its long edge, dark at the start of each move.
A stud lights when its job is done, in the order the build does the jobs: CHECK, PLAY, KEEP, TELL.
The stud is an emissive disc of radius 0.022 on the card edge; a lit stud has emission strength 9.
A stud that a build never lights stays dark and the caption says why (M0 has no CHECK).

### 4.9 Scene borders

Every scene renders alone, so each border is a fixed state that both scenes compute from the kit.

- Between two build scenes the border is `kit.handover(k)`: doll k is closed at the rig origin, the era objects of build k are in their rest state, the hero card is hidden, the camera is at the handover key `(az -4, el 13, dist 7.8, target (0.1, 0.3, 1.2), 33 mm)` with zero speed.
  The first 1.5 s of the next scene is the unpack move of the short cut (`kit.unpack`): doll k+1 jumps out of doll k, and the rig turns and shrinks by one step.
- The other borders are a dip to black of 0.4 s out and 0.4 s in, made in `grade.sh`: S03 to S04, S17 to I01, I01 to S18, S20 to S21, S21 to S22.
- S01 to S02, S02 to S03, S18 to S19, S19 to S20 and S22 to S23 are continuous: the earlier scene ends on a rest key that the scene table gives, and the later scene starts on it.

Gate G2 compares the last frame of a scene with the first frame of the next one at each handover and continuous border.

### 4.10 Randomness and purity

- A frame is a function of its number and nothing else.
- Every random draw comes from `kit.rng(name)`, which seeds a generator from the one constant `SEED = 0x5eed` and the name.
- Draws are in rig units, never in pixels, and the number of draws does not depend on the frame size.
- Gate G1 renders 20 frames twice, once in order and once alone, and compares the files.
- Gate G6 greps for `random.`, `np.random`, `time.` and `os.urandom` outside `kit/rng.py`.

### 4.11 Words for the screen

- Use short active sentences.
- Do not write "not X but Y", lists of three for rhythm, or a closing moral.
- Do not use the em dash in any file.
- Say what a thing is: "one process", "three POSTs".

### 4.12 The mechanism map

Each technical idea has one object, and the object does what the mechanism does.
A scene does not explain an idea with a caption beside a decoration.

| idea | object and its behaviour | scenes |
|---|---|---|
| a move | the hero card; its four studs light as the four jobs finish | all |
| a network round trip | a flight out and back on a glowing thread, and one bead | S05 to S13 |
| a token check by a service | the card flies to the guard booth and back | S05, S06 |
| a token check in the process | a gold key stamps the seal inside the doll; the booth goes dark | S07 on |
| a lock row | a padlock on the drum; a second card bounces and tries again | S05, S07 |
| optimistic concurrency | a number dial on the drum; a card with an old number is refused and comes again | S07, S12, S14 |
| a broadcast | a bell rings once for each message | S05 to S11 |
| a move in a replay code | a wheel with one part for each next move; the gold part is the choice | I01 |
| the replay code | 81 wheels on one axle shut into one drum, and the drum prints one number | I01 |
| JSON against packed bytes | a paper scroll against a row of brass blocks, one block a byte | S09, S19 |
| the C kernel | a solid gold doll that never opens; the same one in every later server and in the phone | S09 on |
| a process that exists only during a call | a doll that snaps together when a card arrives and fades to an outline after it | S12, S13 |
| a rate limit | a turnstile with a counter; what it refuses falls on the floor | S12 |
| a transaction against one conditional write | a vault wheel against a hand stamp | S12, S13 |
| sequential against parallel pushes | flights one after another against chips that leave together on rails | S12, S13 |
| group commit | a press that prints the cards of two workers in one stroke, each card on its own tray | S14 |
| a checkpoint off the commit path | a figure that sweeps the log tray while the press works | S14 |
| the event loop | a ring with a carriage; one turn is one pass | S14 to S19 |
| a thread | a small figure | S14 to S20 |
| CPU pinning | a post for each CPU; the ring locks on one, the figures stand at the other | S16, S18 |
| the journal | a paper tape and a punch; one hole is one record | S15 to S20 |
| resident game state | a brass game table that stays set up on a shelf | S15, S18, S19 |
| a full board against a delta | a framed painting against a small chip | S16, S17 |
| the board check | two keys that must fit | S16 |
| a view only on demand | a dark tablet gets no painting; a lit tablet gets one | S17 |
| crash recovery | the tape runs again through the kernel and the tables come back | S20 |
| the load test | a barrel organ with a punched roll and 96 small tables | S03 |
| network distance | a road of tiles, one tile a millisecond | S03, S13, S21 |
| throughput | a stack of cards, one card a move in one second | S22 |

## 5. Facts

Each number and each claim on screen has an id here.
`long/facts.py` holds the same list, one entry a fact: `id`, `value`, `unit`, `source`.
`facts.py` has the sub-ids, as `F13.move`, and it wins where this table differs.
"V" means that the source line was read.
"M" means measured: the server's own writers ran on a one-card attack (20 December 2026).
"I" means inferred: no direct record exists, and the note in `facts.py` gives the evidence.
RESULTS.md is `foolish/docs/bench-history/RESULTS.md`; "r1" is its table "hum96, arm r1" unless the row says "sat".

### 5.1 Measured numbers (all V, RESULTS.md)

| id | fact | value | where in RESULTS.md |
|---|---|---|---|
| F01 | moves offered at human pace, 96 games | 48 moves/s | Summary |
| F02 | think time at human pace | 2 to 4 s | Method, shapes |
| F03 | games and seats in the test | 96 games, 192 seats | Method |
| F04 | window | 60 s after a 10 s warmup, 3 runs | Method |
| F05 | other coast round trip | about 70 ms | Method, vantage points |
| F06 | Supabase Free limits | 200 Realtime connections, 100 messages a second | Method, caps |
| F07 | ceiling of the client on Lambda and Supabase | 500 moves/s | Method, caps |

Move p50 (ms, r1), push p99 (ms, r1), human pace moves/s (r1), full crank moves/s (r1; sat40 for M1 to M7, sat96 for the others), server CPU µs/move at full crank, move p50 from the other coast (ms, r2):

| id | screen | row | move p50 | push p99 | human pace | full crank | CPU µs/move | r2 p50 |
|---|---|---|---|---|---|---|---|---|
| F10 | M0 | M-6 | 1.14 | 993.3 | 25.2 | 55.5 | 1,148.2 | 72.9 |
| F11 | M1 | M-5fix | 1,178 (1 run of 3) | 9,262 | 1.3 | 13.1 | - | over 60 s |
| F12 | M2 | M-4 | 474.0 | 15,270 | 8.9 | 7.2 | - | 11,107 |
| F13 | M3 | M-3 | 148.5 | 11,612 | 28.5 | 26.5 | - | 423.3 |
| F14 | M4 | M-2 | 137.9 | 8,293 | 31.2 | 39.0 | - | 389.6 |
| F15 | M5 | M-1 | 532 (95 to 1,392) | 6,388 | 21.0 | 27.7 | - | 264.7 |
| F16 | M6 | M0 | 80.4 | 4,450 | 38.2 | 154.6 | - | 158.2 |
| F17 | M7 | M1 | 60.4 | 3,134 | 36.8 | 151.5 | - | 180.4 |
| F18 | M8 | M2fix | 68.0 | 2,412 | 46.8 | 333.5 | - | 146.2 |
| F19 | M9 | M3 | 19.1 | 115.8 | 47.3 | 393.6 | - | 97.8 |
| F20 | M10 | M4 | 0.37 | 1.28 | 48.2 | 9,753 | 141.5 | 71.7 |
| F21 | M11 | M5 | 0.21 | 0.32 | 48.6 | 18,637 | 66.2 | 70.3 |
| F22 | M12 | M6 | 0.23 | 0.34 | 48.3 | 33,609 | 41.0 | 70.4 |
| F23 | M13 | M7 | 0.21 | 0.32 | 48.5 | 52,672 | 29.3 | 70.3 |

Other measured numbers (V, RESULTS.md):

| id | fact | value | where |
|---|---|---|---|
| F30 | M0 push p50 | 502.1 ms | hum96 r1 |
| F31 | M1 as shipped (row M-5) at human pace | no move in the window in 6 of 6 runs | Notes, M-5 |
| F32 | M1 REST calls at the gateway | p50 300 to 750 ms, p99 7 to 8 s | Notes, M-5 |
| F33 | M1 token check `auth/v1/user` | p50 1.4 s, p99 23.5 s | Notes, M-5 |
| F34 | M1 SQL time | 6 to 9 ms on average | Notes, M-5 |
| F35 | function wall time p50, M1 to M7 | 846, 260, 90, 90, 91, 84, 49 ms | Platform numbers, Supabase |
| F36 | Realtime messages per move, M4 and M5 | 5.1 to 5.9, and 5.9 to 9.0 | Platform numbers, Supabase |
| F37 | M8 as shipped (row M2) at full crank | under 1 move a minute; 576 errors | sat96 r1 |
| F38 | M8 stage throttle as shipped, and in the fix row | burst 200, rate 100; burst 5000, rate 10000 | Deviations; V also `bea9d1976:c_base/ops/cbase.yaml` 318-319 |
| F39 | M9 move time split | 4.9 ms in the function + about 14 ms to enter Lambda = 18.9 ms; another run of 18 October 2026, not this test (19.1) | `c_base/docs/BENCH_VM_VS_DYNAMO.md` 227, 277 |
| F40 | M10 to M13 from the other coast at full crank | about 1,750 moves/s each | sat96 r2 |
| F41 | M12 against M11, CPU at human pace | 70.0 against 62.8 µs/move | hum96 r1 |
| F42 | first request after a deploy, M8 | p50 158 ms; init 26.4 ms | Cold starts |
| F43 | the nano | t4g.nano: 2 vCPU, 0.5 GiB | Method, the server box |
| F44 | M6 and M7 at human pace | 37 to 38 of the 48 moves/s; push p99 3.1 to 4.5 s | Notes, M0 and M1 |
| F45 | server share of the other-coast wait, M13 | at most 0.21 of 70.3 ms = 0.3% (derived; the 0.21 ms holds a short network trip too) | F23 |
| F46 | full crank growth, M0 to M13 on the same machine | 55.5 to 52,672 moves/s = 949 times (derived) | F10, F23 |

### 5.2 Architecture claims

| id | claim | status | source |
|---|---|---|---|
| F50 | M0: a move is `POST /attack` with JSON `{player_id, game_id, cards}` on port 3009; no token; the game is an object in memory; no disk | V | `e4245f12e:textVersion/network/server.ts` 17, 58, 276-287, 340, 480-484 |
| F51 | M0: `setInterval` of 1000 ms drains `public_game_channel`; each player gets the full board as JSON, with its own hand open and the other hands as counts | V | same file 99-117, 1254-1297 |
| F52 | M1: one edge function per action; the function reaches GoTrue, PostgREST and Realtime over HTTP through the one project URL; it has no direct Postgres connection | V | `956918be2:supabase/functions/_shared/utils.ts`, `auth.ts` 23 |
| F53 | M1: the game is in 4 tables with JSON columns: `games`, `game_decks`, `player_hands`, `bot_hands` | V | same `utils.ts` 416-425 |
| F54 | M1: the lock is a row in `game_locks`; a taken lock is retried up to 9 times with a sleep of 100 ms times the try number | V | same `utils.ts` 108-124 |
| F55 | M1: the rules are TypeScript; after the move, `JSON.parse(JSON.stringify(game))` makes the copy for the push | V | `30a38591b^:supabase/functions/_shared/actions/attack.ts` 103 |
| F56 | M1: the bot loop starts after every call with a game id, sleeps 3.5 s, takes the lock and saves the game again | V | `utils.ts` 371-373; `bot_actions.ts` 128 |
| F57 | M1 stall: one module-level `animationEvents` list for all requests of a worker; the bot loop of another game clears it, so the start push is lost; the patch reads it before the first await | V | `utils.ts` 229, 704-717; `scripts/patches/M-5fix-start.patch` |
| F58 | M2: `cloneGame` replaces the JSON copy; `game_logs` adds one write; `attack` passes `run_bots=false`; the broadcasts are not awaited and the two player POSTs go in parallel | V | `30a38591b:supabase/functions/_shared/utils.ts` 153, 269-330, 657 |
| F59 | M3: `commit_game` RPC writes all tables in one transaction `WHERE id = p_game_id AND version = p_expected_version`; on conflict the function reloads and retries, 5 tries | V | `8ca788b16:supabase/migrations/20260616030000_cas_concurrency.sql` 56-62; `utils.ts` 45-77 |
| F60 | M1 trips: GoTrue, lock insert, lock read, load, 3 saves, lock delete, 3 broadcasts; then 10 in the bot loop | V | see C3 |
| F61 | M2 trips: 12; the answer waits for 9 | V | F58 sources |
| F62 | M3 trips: the answer waits for load, commit, log write; it does not wait for 3 broadcasts and 5 trips of an empty bot loop, which also makes a no-op commit and writes the log again | V | `8ca788b16:supabase/functions/_shared/utils.ts` 83, 243-289, 443, 601; `bot_actions.ts` 93-111, 197-200 |
| F63 | M3: the token check is `getClaims`, which verifies with the project's public key when the project has asymmetric keys, and falls back to GoTrue | I | `8ca788b16:supabase/functions/_shared/auth.ts` 44-56 |
| F64 | M4: one POST to the Realtime broadcast URL carries 3 messages: one to each seat's private topic and one to the spectator topic; the answer waits for load, commit and log write, and not for the POST and the 4 trips of the bot loop | V | `53955c78e:supabase/functions/_shared/utils.ts` 100-107, 221-296 |
| F65 | M5: a one-card attack is 3 bytes (kind, count, card), 11 bytes with the envelope and the game id; the answer is 7 bytes | V | `9270d6361:wire/awire.ts` 43-128 |
| F66 | M5: the rules are the C kernel compiled to WASM (commit 4fb1c1339, 2026-07-03); `verifyJwtLocal` checks ES256 with Web Crypto; `player_views` rows hold each seat's masked view and reach the client as row changes | V | `9270d6361:supabase/functions/_shared/auth.ts` 85-94; `migrations/20260708160000_player_views.sql` 52 |
| F67 | M5 trips: load (or cache hit), commit, one broadcast POST; the empty bot loop of 4 stays (lease, load, commit, release) | V | `9270d6361:supabase/functions/_shared/packed_action.ts` 49-63, 99, 159; `action/index.ts` 30-31 |
| F68 | M6: one synchronous section of kernel calls loads the table, applies the move, masks each seat and builds the commit; `state`, `roster` and `logs_packed` are BYTEA; state is under 300 bytes; the bot loop starts only when the kernel says a bot must act | V | `2a2ec5974:server/impls/supabase/functions/_shared/adapter/table_io.ts` 157-184, 343-386, 413; `docs/C_GAME_SHAPE_MIGRATION.md` 1397 |
| F69 | M6 and M7 trips: load (or cache hit) and `commit_table` before the answer, one broadcast POST after | V | same |
| F70 | M7: the public keys are pinned, so a cold worker fetches nothing; the city bots are data and bot code, off a human move | V | `6dca797e6:foolish/server/impls/supabase/functions/_shared/adapter/auth.ts` 215 |
| F71 | M8: one static C binary named `bootstrap` on `provided.al2023`, arm64, 256 MB; it loops: get the next call, handle it, post the answer; one call at a time in a container | V | `bea9d1976:c_base/ops/cbase.yaml` 217-220; `src/main_lambda.c` 101-119 |
| F72 | M8: the token check is local (HMAC and expiry) | V | `bea9d1976:c_base/src/auth/auth.c` 74-90 |
| F73 | M8 move: game from the warm row cache or 1 GetItem; 1 Query of the seats; 1 TransactWriteItems with the condition `version = expected`; then, for each of 5 topics in turn, 1 Query of the connection ids and one POST to `@connections` for each connection; the answer waits for all of it | V | `store_dynamo.c` 655-671; `json_surface.c` 1289-1309; `app/fanout.c` 31-62; `realtime/rt_apigw.c` 218-239 |
| F74 | M8: a push answer that is not 200 is logged and dropped, with no retry | V | `bea9d1976:c_base/src/realtime/rt_apigw.c` 232-236 |
| F75 | M8: the same URLs as Supabase (`/auth/v1`, `/functions/v1`, `/rest/v1`, the Phoenix socket), so the apps moved by a change of URL and key | V | `c_base/DESIGN.md` 6; `auth_http.c` 214-218 |
| F76 | M9: a commit that changes the game row alone is one UpdateItem with the same condition (`dw_commit_is_lone`); a seat change, a rated end and bot work still use a transaction | V | `63d24ea39:c_base/src/json_surface.c` 1781-1787; `store_dynamo.c` 819-827 |
| F77 | M9: the answer leaves before the pushes; 5 publishes to IoT Core go on 3 lanes; a lane is one thread that sends one user's messages in order | V | `63d24ea39:c_base/src/main_lambda.c` 166, 173; `realtime/rt_iot.c` 29-76 |
| F78 | M9: the client holds MQTT 3.1.1 over a WebSocket | V | `foolish/docs/bench-history/README.md` |
| F79 | PR notes, not this bench: TransactWriteItems p50 15 to 17 ms; the single UpdateItem 2.4 ms | V | `CBASE_SPEEDUPS.md` table "The orders of magnitude" |
| F80 | M10: one process `cbase serve` under systemd on port 8080; CloudFront ends TLS and is the only caller the security group admits | V | `c_base/providers/local/ops/cbase.service` 18-21; `vm.yaml` 132-139, 377-420 |
| F81 | M10: SQLite on the local disk, WAL, `synchronous=NORMAL` | V | `cef6bcb3b:c_base/providers/local/src/store/store_sqlite.c` 7, 756 |
| F82 | M10 group commit: writers queue; the first one with no group running becomes the leader and runs the whole queue as one transaction, with a savepoint for each request; all return after the one COMMIT | V | same file 316-388 |
| F83 | M10: a checkpointer thread empties the WAL every 1000 frames; a writer waits only at 8192 frames | V | same file 312-313, 391-404 |
| F84 | M10: a socket move goes from the loop thread to a request worker; 2 workers on the nano; a full board goes to every seat | V | `cef6bcb3b:c_base/providers/local/src/realtime/rt_local.c` 483; `milestones.txt` |
| F85 | M11: the loop thread runs the move itself and appends it to a memory-mapped journal file; SQLite gets the moves later | V | `439020093:c_base/providers/local/src/realtime/rt_local.c` 534-591; `foolish/server/src/store/journal.c` 956 |
| F86 | M11: the journal's table in memory is the one owner of game state; the row cache is gone | V | `439020093:foolish/server/src/app/table_ops.c` 122-131 |
| F87 | PR notes, rig: 9.8 KB of WAL per move became 16 bytes of journal; system calls per move at human pace 21.9 to 10.3 (#395) and 8.6 to 3.9 (#399) | V | `CBASE_SPEEDUPS.md` #395, #399 |
| F88 | M12: a cast carries the move, and the client's kernel rebuilds the board and compares a 4-byte board check; on a mismatch it fetches the game | V | `foolish/c/src/evwire.h` 300-318; `client_table.h` 340-362 |
| F89 | PR notes: cast bytes per move 244 to 58 at 2 seats | V | `CBASE_SPEEDUPS.md` #407 and #408 |
| F90 | M12: journal checksum CRC-32C, which Graviton computes with CRC32 instructions; fixed record | V | `CBASE_SPEEDUPS.md` #412; `journal.c` 184-194 |
| F91 | M12: the loop thread is pinned to the lowest allowed CPU and every other thread to the next one | V | `c_base/core/src/util/affinity.c` 50-60; `CBASE_SPEEDUPS.md` #425 |
| F92 | M13: on a plain move a seat's view is built and published only when one of the user's connections would take it; a quick run reads no thread-CPU clock (0.85 µs per move before) | V | `table_ops.c` 933-973; `c_base/core/src/net/server.c` 497-502 |
| F93 | now: the move path of the worktree head is the M13 path: no diff in the server's files, 8 changed lines in the kernel's `table.c`, comments in `evwire` | V | `git diff b347e977e HEAD` over `c_base/core/src/net`, `table_ops.c`, `fanout.c`, `journal.c` |
| F94 | now: the request body is `fmt, gid_len, gid, u32 intent version, action`; a one-card attack is 15 bytes, 34 in its socket frame; the answer is 7 bytes: format, status, reject code, version | V | `foolish/c/src/table.h` 96-107; `awire.h` 7-10 |
| F95 | now: the token is a fixed binary layout with HMAC-SHA256; a socket checks it once, at HELLO | V | `c_base/core/src/auth/jwt.c` 1-13; `auth.c` |
| F96 | now: a resident game is held decoded in memory, 992 bytes; at most 4096 games; an idle game leaves after 60 s; the move works on a copy | V | `foolish/c/src/table.h` 466-503; `journal.c` 48-49 |
| F97 | now: `table_act` applies the move; the rules alone take 250 to 300 ns (rig, PR notes) | V | `foolish/c/src/table.c` 250; `CBASE_SPEEDUPS.md` table |
| F98 | now: a journal batch is an 8-byte header (`J`, format 3, length, CRC-32C) and the records; the magic byte is stored last and marks the commit; a one-card move alone is 26 bytes (35 for the first move of a game in a segment); the append is a memory write | V | `journal.c` 129-196, 955, 1247 |
| F99 | now: no sync on each move by default (`CBASE_JOURNAL_SYNC=1` adds one); a process crash keeps the move, an OS crash can lose the last moves | V | `foolish/server/src/app/foolish_app.c` 104; `journal.h` 7-10 |
| F100 | now: a delta cast for a one-card attack is 19 bytes, 36 in its frame; it holds the format, the version, the kernel id, the viewer, the flags, the move, this viewer's own drawn cards, the board check | V | `foolish/c/src/evwire.h` 300-318 |
| F101 | now: one send for each socket at the end of a loop pass | V | `CBASE_SPEEDUPS.md` "One send per connection per loop pass"; `server.c` 745 |
| F102 | now: five threads: loop; request worker; job worker; journal flusher; SQLite checkpointer | V | see C12 |
| F103 | now: the flusher writes a game's moves to SQLite at a rated end, after 10 minutes, at 256 KiB for a game, at 16 MiB for all games, and at close | V | `journal.c` 921, 1608, 2853-2859 |
| F104 | now: at start the server replays the journal through `table_act`; a torn batch ends its segment | V | `journal.c` 2651-2750 |
| F105 | now: every 60 s, if the data changed, the server copies SQLite to S3; the journal files go too | V | `c_base/providers/local/ops/VM_RUNBOOK.md` "Backups"; `c_base/DESIGN.md` 206-211 |
| F106 | the nano costs about $3.07 a month on demand, plus $0.16 for its disk (written 19 October 2026; $0.0042 an hour x 730) | V | `c_base/providers/local/ops/VM_RUNBOOK.md` 251 |
| F107 | the same kernel source builds the server (native), the web (`build/web.wasm`) and iOS (`Foolish.xcframework`) | V | `foolish/c/Makefile` 1594, 451-453; `c_base/Makefile` 38-45 |
| F108 | Supabase is on the Free plan, at $0 (Lambda's price is not on screen) | V | `c_base/REPORT.md` 17, 57 |
| F109 | a hand that the viewer may not see leaves the server as hidden cards and a count | V | `foolish/c/src/view.c` 46-73 |

## 6. Shared kit and code layout

New code goes in `movie3d/long/`.
The short cut's files stay where they are and stay runnable.

```
movie3d/long/
    facts.py          the facts of section 5: id, value, unit, source
    story.py          the timeline: scenes, captions, numbers, hops, beads, camera keys, MUST_SEE
    kit/
        boot.py       scene reset, arguments, render settings        (from film.py setup, lines 1-30, 865-end)
        ease.py       cl, seg, sm, smer, outb, inc, lerp             (film.py 31-38)
        rng.py        the one random source (section 4.10)
        mats.py       materials and textures                         (film.py 40-106)
        mesh.py       lathe, box, ring, ball, text, part, plate      (film.py 108-180, 289-298)
        world.py      floor, sky, dust, lights, era colours          (film.py 182-253, 559-566)
        dolls.py      the 14 dolls, unpack, handover, spiral, necklace (film.py 255-286, 599-608, 661-727)
        cards.py      card meshes, the hero card with studs, the swarm, the stacks (film.py 380-411, 495-557)
        cam.py        camera keys, monotone cubic path, depth of field (film.py 569-628)
        props.py      phones with live screens, the kernel seed, byte blocks, the four job icons, thread figures
        town.py       the town, layout T2                            (film.py 300-378, changed)
        cloud.py      Function URL, DynamoDB, turnstile, IoT Core, the flats (film.py 413-428, changed)
        machine.py    the mechanism inside a blue doll               (film.py 430-469, changed)
        room.py       the round room of S18 to S20
        organ.py      the barrel organ and its 96 tables
        gates.py      G1 to G8 (section 10)
    scenes/s01_tap.py ... s23_lands.py
    film.py           the driver: one scene, one frame range
    hud.py            the lettering pass for one scene
    score.py          the sound
    render.sh         all scenes, two workers, resume
    grade.sh          joins passes and sound, makes the dips to black
    check.sh          runs the gates
```

Reuse without change: `make_textures.sh`, `textures.html`, the doll and floor and card textures, the fonts.
Reuse with a lift into the kit: everything listed above with `film.py` line ranges.
The lift is a move of code, so the short cut's look stays: render frame 3000 of the short cut and the same pose through the kit, and compare.

### 6.1 The scene contract

A scene is a module with this surface.
`film.py -- TEXDIR OUTDIR SCENE FROM TO [--scale 50] [--samples 16] [--at t,t]` loads the kit, calls `build`, then `pose` for each frame.

```python
ID = "S07"                      # the row of story.SCENES gives t0, length, build number k
def build(kit): ...             # make this scene's own objects, parented to kit.RIG
def pose(t): ...                # t is seconds from the scene start; sets every object and the camera
```

- `pose` must set the state of every object it owns for any `t`, in any order.
- A scene asks the kit for shared objects by name (`kit.town("pg")`, `kit.phone("B")`, `kit.seed()`); it does not copy their code.
- A scene's camera keys, captions, numbers, hops and MUST_SEE list are data in `story.py`, so the lettering pass and the score read the same times.
- Frame files are `OUTDIR/S07/00000.png`, numbered from the scene start.

**The interface between `story.py` and the kit.**
`facts.py` and `story.py` are in `movie3d/long/`, use the standard library only, and draw nothing at random.
All times in a scene are seconds from the scene start.
The film time is `scene.t0 + t`.

```python
import facts, story
F = facts.F["F13.move"]         # .value (a number), .unit, .text (as printed, with the unit), .num (without), .source, .status
facts.TRIPS[3]                  # (("load", ...), ("broadcast seat A", ...)): the red trips and the amber trips of M3, by name
facts.BLOCKS["request"]         # (("format", 1), ("game", 7), ("version", 4), ("move", 3))
facts.NAMES                     # the 14 build names, M0 to M13

s = story.scene("S07")          # or story.SCENES, in film order
s.id, s.title, s.k              # k is the build number 0 to 13, or None
s.t0, s.len, s.frames           # film time, length in seconds, length in frames (story.FPS is 60)
s.start, s.end                  # the border: ("black",), ("handover", k) or ("rest", "R2")
s.rows["demo_lock"]             # (t0, t1) of one row of the scene table; pose() reads row times from here
s.keys                          # Key(t, az, el, dist, target, focal); the camera is at the key at time t; two equal keys are a hold
s.texts                         # Text(zone, t0, t1, text, label, roll, colour, src): the lettering pass; `text` is printed as it stands, "\n" is a new line
s.zone("CAP", t)                # the texts of one zone, at t or at any time
s.card                          # Card(t0, t1, name, ((job, (line, line)), ...)): the build card, or None
s.rail                          # (t0, t1): when the bead rail is on screen, or None
s.plates                        # Plate(t, obj, text, src): a plate on an object in the main pass; it stays until the object gets another one
s.hero                          # (t0, t1): the hero move; None when the scene has none
s.studs                         # {"CHECK": t, "PLAY": t, ...}: when each stud lights; a job that is not there stays dark
s.hops                          # Hop(n, colour, t0, t1, frm, to, via, name, back): the counted trips; the bead moves at t1
s.demo                          # Hop: flights that are not counted
s.marks["padlock_shut"]         # the time of one event of the stage
s.see                           # See(t, obj): the MUST_SEE list
s.sounds                        # Sound(t, name, n, gap): n sounds, gap seconds apart; bead clicks are in it
story.HANDOVER                  # the camera key of kit.handover(k)
story.REST["R2"]                # the rest keys of section 4.9
story.N[k]                      # cards in the stack of build k (S22)
story.srt("OUT.srt")            # writes the captions with film times
```

- `target` of a key is a point `(x, y, z)` or an object name; the kit resolves a name with `kit.place(name, t)`.
- The object names in `frm`, `to`, `via`, `obj` and `target` are the keys of `story.OBJECTS`, which gives one line of text for each.
  `kit.place(name)` and `kit.obj(name)` take the same names.
- A hop flies `frm`, then `via` in order, then `to`, and back the same way between `t0` and `t1`; the far point is at the middle time.
  A hop with `back=False` ends at `to` at `t1`.
- `roll` is `(v0, v1, seconds, format)` for a number that runs; `None` for a number that stands.
- A scene module reads every time from these lists and writes no number for the screen and no time of its own for an event that has a name here.
- `python3 long/story.py` runs the check (times, borders, the reading rule, gates G5, G7 and G8 as far as data can show them) and prints one line a rule.
  `python3 long/story.py --srt OUT.srt` writes the captions; `--scene S07` prints one scene; `--list` prints the scene list.

### 6.2 Shared objects

| object | kit call | description | first used |
|---|---|---|---|
| dolls | `kit.doll(k)` | The 14 dolls of the short cut. | all |
| necklace | `kit.necklace(k, red, amber)` | Beads on a gold wire at the doll's neck (z 1.52 of 2.4), radius of the neck plus 0.03; bead radius 0.035. Red beads first, from the front centre to both sides. | S05 |
| phones | `kit.phone("A")`, `"B"` | The phones of the short cut, with a screen that shows a hand: `show(own=[cards], other=n_backs, table=[cards])`. Mini cards are 0.17 x 0.232. | S01 |
| hero card | `kit.hero()` | The ace of hearts with four studs: `studs(n_lit)`. | S01 |
| kernel seed | `kit.seed()` | A solid doll, 0.5 high, polished gold, with a raised "C" on its belly. It never opens. | S09 |
| byte blocks | `kit.blocks(n, groups)` | Brass cubes of side 0.06 with a gap of 0.012, in a row; `groups` gives the count and plate of each group. One cube is one byte. | S09 |
| job icons | `kit.icon("check")` and `play`, `keep`, `tell` | A wax seal stamp, a small green card table, a ledger book, a bell. Each fits in a 0.5 cube. | S02 |
| thread figures | `kit.figure(colour)` | The pawn of `film.py` `build_mech` (line 458). Blue: request worker. Red: job worker. Grey with satchel: flusher. Grey with broom: checkpointer. | S14 |
| plates | `kit.plate(obj, "text")` | The gold-edged black plate of `part()`. | all |
| trip path | `kit.trip(a, b, via=None)` | The arc and the glowing thread of the short cut (`arc`, `THREAD`), with an optional way point. | S04 |

### 6.3 Layout T2: the town (rig units, doll height 2.4, camera on the -y side)

| object | place (x, y) | note |
|---|---|---|
| the function (the doll) | 0, 0 | plate "edge function" |
| Kong, the gateway arch | 0, -1.7 | 1.4 wide, 1.2 high; every call into and out of the function passes under it (`via`) |
| GoTrue, the guard booth | -3.1, 1.3 | |
| pg_cron, the clock post | -3.3, 2.8 | from M3 |
| PostgREST | 2.0, 0.6 | |
| Postgres, the drum | 3.5, 2.0 | lock plates on its front rim to M2; the version dial on its front from M3 |
| game_logs, the paper stack | 4.6, 1.4 | from M2 |
| Realtime, the bell tower | 2.7, -1.2 | |
| phone A, phone B | -3.9, -2.6 and 3.9, -2.6 | turned 24 degrees toward the centre |

A call from the function to Postgres flies function, Kong, PostgREST, Postgres and back the same way; it is one trip and one bead.

### 6.4 Layout C: the call (M8, M9)

| object | place (x, y, z) | note |
|---|---|---|
| the program (the doll) | 0, 0, hovers 0.42 | plate "c_base: one C program" |
| Function URL, the ring | 0, -1.7, 1.15 | stands where Kong stood |
| DynamoDB, the hexagon stack | 3.2, 1.8 | the vault wheel on its front at M8; the stamp at M9 |
| API Gateway, the turnstile | 2.7, -1.2 | M8 only; a counter plate above it |
| IoT Core, the ringed ball | 2.7, -1.2 | M9 only |
| the flats | on the T2 places of GoTrue, PostgREST, Postgres, Realtime | the town's fronts as boards 0.04 thick, at 60% height |

### 6.5 Layout M: inside a blue doll (stage units: the stage disc has radius 1 and sits on the rim of the open lower half)

| object | place (x, y) | note |
|---|---|---|
| the door, port 8080 | -0.78, -0.42 | a small arch on the stage edge |
| the loop ring | 0, -0.25, radius 0.30 | with its carriage (the bead); on post "CPU 0" from M12 |
| the kernel seed | 0, 0.12 | |
| request workers | 0.45, 0.10 and 0.64, 0.30 | two to M11, one from M12 |
| SQLite, the drum | -0.38, 0.40 | |
| the press | above the drum | M10 only |
| the WAL tray and the checkpointer | -0.05, 0.62 | |
| the tape and its punch head | 0.30, -0.52, the tape runs off the stage to +x | from M11 |
| the flusher | 0.70, 0.55 | from M11 |
| the push hub, a small bell | 0.62, -0.38 | |
| post "CPU 0", post "CPU 1" | under the loop ring; 0.62, 0.42 | from M12 |

The camera for layout M is near `(az -8, el 34, dist 3.4, target (0, 0, 1.35), 42 mm)`; the top half of the doll is up 1.6 and back 0.9, outside the frame.

## 7. Scenes

In each scene table, `t` is seconds from the scene start.
Camera keys are `(az, el, dist, target x y z, focal mm)` in the rig frame, as in `film.py` `CK`.
They are start values: the builder tunes them, and the framing intent and the gates are binding.
The numbers in text come from the facts in braces.
"Hero move" means the flight of the hero card through the build; its screen time sets the time plate.

---

### S01 One tap (0:00, 24 s) - Opus, P-A

**The viewer must know at the end:** the film follows one card, and the last server is far faster than the first.

**Stage:** the floor in the dark.
Phone A at (-3.9, -2.6), phone B at (3.9, -2.6).
A fan of six cards stands above phone A's screen.
The 14 dolls stand on the spiral as rim-lit shapes, unlit from the front.

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 3.0 | Black. Phone A's screen lights. The six cards fan up, the ace of hearts in the middle. | Macro on the ace: (-30, 3, 1.2, target the ace, 85). | - | one music box note; card "fan" sample |
| 3.0 to 5.0 | A flick: the ace leaves the fan toward phone B. | follows the card | - | card "play" sample |
| 5.0 to 9.0 | Time slows 40 times. The card turns slowly in the air. The camera travels 120 degrees around it and the row of dolls comes into view behind it. | orbit to (60, 8, 2.6, the card, 50) | CENTRE 5.6: "One move."; CENTRE2 7: "Fourteen servers." | the music box plays the first phrase at half speed |
| 9.0 to 14.5 | The card keeps its slow flight. | slow push | CAP 9.2: "Between your tap and your friend's screen, a server does its work." | - |
| 14.5 to 19.5 | - | - | NUM1 14.5: "55.5 moves/s", label "the first server"; CAP 14.7: "The first server played 55.5 moves a second. The last one plays 52,672."; NUM1 16.5: "52,672 moves/s", label "the last one" | a roll of wood clicks under the number, then one bell |
| 19.5 to 24.0 | The card flies on toward the big gold doll, M0, which now takes light from the front. | settles on rest key R1: (-12, 6, 7.2, target (1.35, 0, 1.25), 42) | CAP 19.7: "The last one runs on a computer that costs about $3.07 a month." | - |

MUST_SEE: `ace` at 4, 8, 12; `m0` at 23.
Sources: F10, F23, F106.

---

### S02 The four jobs (0:24, 42 s) - Opus, P-A

**The viewer must know at the end:** the names CHECK, PLAY, KEEP, TELL, what each one means, and that a seat never gets another seat's cards.

**Stage:** phone A, phone B, the closed M0 doll at the origin with a plain gold belly (the "M0" medallion is covered by a blank plate in this scene only).
Above the doll, a gold rail 3 units long at z 3.1, where the four job icons come to hang.

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 4.0 | The card comes back to normal speed, reaches the doll and stops at its chest. | R1, then (0, 10, 6.4, (0, 0, 1.5), 40) | CAP 0.3: "Every server must do four jobs for this card." | score: music box, full speed |
| 4.0 to 11.0 | The seal icon drops onto the rail. The card turns: its back holds a red wax seal. The icon stamps it. Stud 1 lights. | push to (-10, 8, 3.2, the card, 50) | CAP 4.2: "CHECK: find who sent this move."; plates: 4.6 `icon check` "CHECK" | stamp thud |
| 11.0 to 19.0 | The table icon drops. The doll's top lifts up and back. Inside is a small green table. The ace lands on the attack spot and the table glows gold. A second card, a ghost six of clubs, tries to land on the same spot and is thrown out. Stud 2 lights. | (6, 30, 3.4, (0, 0, 1.4), 42) | CAP 11.2: "PLAY: apply the rules and make the new board."; plates: 11.6 `icon play` "PLAY" | card "place" sample; a low buzz for the ghost |
| 19.0 to 26.0 | The ledger icon drops. A ledger opens beside the table, one gold line writes itself, and the ledger shuts. Stud 3 lights. | hold | CAP 19.2: "KEEP: save the game, so that it survives."; plates: 19.6 `icon keep` "KEEP" | pen scratch; book thump |
| 26.0 to 36.0 | The bell icon drops and rings. Two boards leave the doll, one to each phone. Phone B shows the ace face up on the table, its own six cards face up, and five backs for Player A. Phone A shows its own five cards face up and six backs for Player B. Stud 4 lights when phone B shows the ace. | pull to (0, 14, 7.6, (0, -0.6, 1.0), 36), then push on phone B at 29, on phone A at 32.5 | CAP 26.3: "TELL: show the move to the other seats."; CAP 30.8: "Each seat sees only its own cards."; plates: 26.2 `icon tell` "TELL" | bell; two card "deal" samples |
| 36.0 to 42.0 | The top of the doll comes down. The four icons hang in a row on the rail and turn once. | rest key R2: (0, 12, 7.8, (0, 0, 1.6), 36) | CAP 36.2: "Fourteen builds did these four jobs in fourteen ways." | the phrase ends |

MUST_SEE: `seal` at 7; `table` at 14; `ledger` at 22; `screenB` at 30; `screenA` at 33.5; `icons` at 39.
Sources: the masking rule is `foolish/c/src/view.c` 46-73 (F109).

---

### S03 The barrel organ (1:06, 34 s) - Sonnet, P-B

**The viewer must know at the end:** one test plays every build; "human pace" is 48 moves/s over 96 games; "full crank" is no think time; the test listens from two places.

**Stage:** a wooden barrel organ (a box 1.6 wide, 1.1 deep, 1.4 high, painted as the dolls are, with a crank on its right side and a punched paper roll on top) at (-2.6, 0.4).
In front of it, 96 small card tables in a 12 x 8 grid, pitch 0.42, each with two phones 0.1 high.
A lantern "same region" at (3.6, 0.6).
A second lantern "other coast" at the far end of a straight road of 70 gold tiles that runs from (3.6, -1.6) toward -x and out of frame.

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 6.0 | The four icons fly off. The organ and the tables rise out of the floor. | R2, then (-14, 32, 9.5, (0.4, -0.4, 0.3), 32) | TITLE 0.6: "The test"; CAP 0.8: "One test plays every build: 96 games, 192 seats." | organ bellows fill |
| 6.0 to 14.0 | The crank turns slowly, 1 turn in 2 s. Cards hop on the tables: 48 hops in each second, each table once in 2 s, in the order of a seeded draw. | slow drift right | CAP 6.2: "Human pace: each seat thinks 2 to 4 seconds. That is 48 moves a second."; NUM1 6.6: "48 moves/s", label "offered at human pace" | the organ plays the tune, slow; one soft click for each 4th hop |
| 14.0 to 21.0 | The crank spins, 4 turns a second. Every table shows a card in the air at all times. | (-6, 40, 8.6, the grid, 32) | CAP 14.2: "Full crank: no think time. The server gets moves as fast as it can take them." | the organ at double speed |
| 21.0 to 28.0 | The two lanterns light in turn. The road lights tile by tile to the far lantern. | pull to (10, 26, 12, (1.5, -1.2, 0.3), 30) | CAP 21.2: "The test listens from the server's region, and from the other coast, about 70 ms away."; plates: 21.6 `lantern_near` "same region", 24 `lantern_far` "other coast: about +70 ms" | two bell notes |
| 28.0 to 34.0 | The roll turns; its holes glow. | push on the roll: (-20, 28, 2.4, the roll, 50) | CAP 28.2: "The same punched roll every time: 3 runs of 60 seconds for each build."; plates: 28.6 `roll` "seed 0x5eed00000000b1e1" | organ ends on the tonic; dip to black at 33.6 |

MUST_SEE: `organ` at 3; `grid` at 10, 17; `lantern_near` at 25; `lantern_far` at 25; `roll` at 31.
Sources: F01 to F05; the seed is RESULTS.md "Method" (V).
Note for the builder: the 96 tables are one instanced mesh; the hop order comes from `kit.rng("organ")`.

---

### S04 M0: One process and a clock (1:40, 50 s) - Sonnet, P-B

**The viewer must know at the end:** M0 is one process with the game in memory; the move is fast; the push waits for a 1 s timer, and that timer sets the pace.

**Stage:** M0 at the origin, phones A and B. Inside M0, on its stage: the clock of the short cut (`build_mech` "m0"), a small green table with the game on it, and an out-tray under the clock face.

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 5.0 | From black. The doll opens: its top goes up and back. | (0, 12, 7.8, (0, 0, 1.3), 36) to (4, 30, 3.6, (0, 0, 1.4), 42) | TAG 0.6: "M0"; CAP 0.8: "M0. One Node process holds every game in memory."; TITLE 0.8: "One process and a clock"; DATE 1: "26 June 2025"; plates: 1.2 `doll` "Node, Express", 2.6 `table` "every game, in memory", 3.6 `clock` "1 s timer" | score: music box and bass |
| 5.0 to 9.0 | Hero move, part 1. The card flies from phone A into the doll. A plate rides under it: "POST /attack, JSON". Stud 1 stays dark. | follows | CAP 5.2: "The door has no guard. The request names its own player."; PLATE 5.4: "slowed 5,700 times"; plates: 5.2 `ace` "POST /attack, JSON" | card "play" |
| 9.0 to 12.5 | The card lands on the table; the table glows. Stud 2 lights. A copy of the board flies back to phone A. | hold | CAP 9.2: "PLAY: TypeScript rules change the game in place."; NUM1 9.6: "1.14 ms", label "median move, same region" | card "place" |
| 12.5 to 17.5 | The doll shakes once (a restart). The table and its cards turn to dust; an empty table comes back. Then the scene restores the game. Stud 3 lights at half strength. | hold | CAP 12.7: "KEEP: memory only. A restart loses every game." | a dull knock; dust hiss |
| 17.5 to 30.0 | The board for Player B drops into the out-tray. The clock hand turns in real time, one turn in 1 s. When it passes 12, the tray tips and the board flies to phone B. Stud 4 lights. Two more boards drop in during the next turn and leave together on the next tick. | (-12, 22, 3.2, the clock, 42) | CAP 18: "TELL: each new board waits for the next tick of a 1 second timer."; PLATE 18: "real time"; NUM2 20: "502 ms", label "median push"; CAP 24.5: "Player B waits half a second at the median, and up to one second." | a clock tick on each second; card "deal" on each tick |
| 30.0 to 40.0 | Full crank: boards drop into the tray one after another, and still leave only on the tick. | pull to (6, 26, 5.4, (0, 0, 1.3), 38) | CAP 30.2: "At full crank the server plays 55.5 moves a second: the other seat cannot answer before the tick."; NUM2 30.4: "55.5 moves/s", label "at full crank" | organ, fast, far away; ticks |
| 40.0 to 46.0 | The stage rests. | stage on the left half: (16, 24, 5.2, (1.2, 0, 1.3), 38) | CARD: "M0 / CHECK none / PLAY TypeScript, in the process / KEEP memory / TELL a 1 s timer, full boards as JSON / TRIPS 0" | four soft notes, one a line |
| 46.0 to 50.0 | The doll closes. | handover(0) | - | - |

MUST_SEE: `table` at 10; `clock` at 20.6; `tray` at 26; `phoneB` at 29.
Sources: F10, F30, F50, F51.
Reuse: the M0 row of `film.py` (the clock, `pose_parts` for k 0).

---

### S05 M1: A rented town (2:30, 83 s) - Opus, P-C

**The viewer must know at the end:** on Supabase each job is a separate program; the answer waits for 11 trips and 10 more follow; under load the trips queue, and that queue is the wait.

**Stage:** layout T2.
Padlocks "game_locks" and "bot_locks" on the Postgres drum.
The doll is M1.

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 1.5 | Unpack: M1 jumps out of M0. The air turns green. | handover(0) | - | accordion enters; pop |
| 1.5 to 16.0 | The town rises, one building at a time, in this order: Kong, GoTrue, PostgREST, Postgres with its two padlocks, Realtime. Each plate lights as its building lands. | a glide at elevation 30: (-24, 30, 9.5, (0.3, 0.4, 0.8), 30) to (18, 30, 9.0, (0.6, 0.4, 0.8), 30) | TAG 1.6: "M1"; NOTE 1.8: "Shown with one patch. As shipped, no game started under this load."; TITLE 1.8: "A rented town"; DATE 2: "7 August 2025"; CAP 3.4: "M1. The game moves to Supabase: hosted services, on the free plan."; CAP 7.9: "Each service is its own program. The function talks to each one over HTTP."; CAP 12.8: "One function for each action: attack, cover, pass."; plates: 2 `doll` "edge function (Deno)", 3 `kong` "Kong: the gateway", 5.2 `gotrue` "GoTrue: checks tokens", 7.4 `postgrest` "PostgREST: HTTP to SQL", 9.6 `postgres` "Postgres: the game, in 4 tables", 10.4 `padlock` "game_locks", 10.8 `padlock2` "bot_locks", 12.2 `realtime` "Realtime: the push" | one wooden thud for each building |
| 16.0 to 27.4 | Hero move. The card enters under Kong into the doll. Trip 1 to GoTrue and back: stud 1 lights. Trip 2 to Postgres: the "game_locks" padlock shuts. Trip 3 to Postgres. Trip 4 to Postgres: four paper sheets come back with the card. Each trip is 2.8 s and moves one red bead. | (0, 36, 9.2, (0.3, 0.2, 0.6), 30), slow turn of 10 degrees | PLATE 16: "slowed 24 times"; CAP 16.2: "Trip 1. GoTrue checks the token."; CAP 19: "Trip 2. Insert the lock row."; CAP 21.8: "Trip 3. Read the lock back."; CAP 24.6: "Trip 4. Load the game from 4 tables." | a click for each bead; padlock clack |
| 27.4 to 31.4 | The doll's top lifts. Inside, a paper rule book lies open. The card lands on the paper table. Stud 2 lights. Then the four sheets are copied by hand onto fresh sheets, for the push. | (4, 34, 4.2, (0, 0, 1.4), 40) | CAP 27.4: "PLAY: TypeScript rules. Then the game is copied as JSON text." | paper rustle |
| 31.4 to 36.2 | Trips 5, 6, 7 to Postgres, 1.6 s each. Stud 3 lights on trip 7. | back to the wide key | CAP 31.4: "Trips 5, 6 and 7. Save the game: three writes." | clicks; stamp thud on 7 |
| 36.2 to 38.2 | Trip 8: the padlock opens. | hold | CAP 36.2: "Trip 8. Delete the lock." | padlock clack |
| 38.2 to 43.6 | Trips 9, 10, 11 to Realtime, 1.8 s each. The bell rings once for each. On trip 10 a board flies from the tower to phone B: stud 4 lights. | drift toward the tower | CAP 39: "Trips 9, 10 and 11. One broadcast for each listener, in turn." | three bells |
| 43.6 to 45.0 | The answer flies back to phone A. | hold | NUM1 44: "1,178 ms", label "median move, in the one run of three that moved" | card "deal" |
| 45.0 to 53.0 | A grey token, "bot loop", leaves the doll: a lock, an hourglass that turns for 3.5 s of real time (here 1.2 s), a lock, a load, three saves, an unlock. Ten amber beads, 0.5 s each. | hold, elevation 40 | CAP 45.2: "Then the bot loop runs: 10 more trips, in a game that has no bots." | ten quick clicks |
| 53.0 to 65.0 | Under load. Twenty cards come from off stage (the organ) and all turn toward Kong. A queue forms in front of the arch and winds back across the floor. The Postgres drum glows only now and then. | rise to (0, 52, 11, (0, -1.6, 0.3), 30) | CAP 53.2: "With 96 games, the calls queue at the gateway: 300 to 750 ms for each call."; NUM2 54: "1.3 moves/s", label "of the 48 offered"; CAP 58.1: "The token check alone takes 1.4 seconds."; CAP 61.4: "The SQL itself takes 6 to 9 ms." | the organ, slow and far; a crowd of clicks |
| 65.0 to 73.0 | The queue stands. Phone B stays on the lobby screen for 3 s, then shows the game. | (20, 30, 6.0, phone B, 36) | CAP 65.2: "As shipped, no game started here: one shared list lost the start message."; CAP 69.8: "This row adds one patch. The rest is as shipped." | - |
| 73.0 to 79.0 | The stage rests. | stage on the left half | CARD: "M1 / CHECK GoTrue, one trip / PLAY TypeScript rules / KEEP Postgres, behind a lock row / TELL Realtime, three POSTs in a row / TRIPS 11 the answer waits for, 10 it does not" | four notes |
| 79.0 to 83.0 | The 21 beads fly to the doll and become its necklace. | handover(1) | - | a run of clicks |

MUST_SEE: `kong` at 4; `gotrue` at 6.2; `postgrest` at 8.4; `postgres` at 10.6; `realtime` at 13.2, 39.1; `padlock` at 20.6, 37.6; `phoneB` at 42.4; `queue` at 59.
Sources: F11, F31 to F35, F52 to F57, F60, F108.
Notes for the builder: the trips to Postgres pass Kong and PostgREST (section 6.3).
Keep the 11 threads on stage until 45, then fade them, or the bot loop cannot be read.

---

### S06 M2: Ten trips fewer (3:53, 22 s) - Sonnet, P-D

**The viewer must know at the end:** the bot loop left the human move, and the answer no longer waits for the broadcasts.

**Stage:** T2 as S05, plus the paper stack "game_logs".

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 1.5 | Unpack M2. | handover(1) | - | pop |
| 1.5 to 8.0 | The bead rail shows M1's 21 beads. The 10 amber beads drop off the rail and roll away on the floor. The grey bot loop token sits down inside the doll. "game_logs" rises. | (0, 34, 9.2, (0.3, 0.2, 0.6), 30) | TAG 1.6: "M2"; TITLE 1.8: "Ten trips fewer"; CAP 2: "M2. A human move no longer starts the bot loop."; DATE 2: "11 January 2026"; plates: 5 `game_logs` "game_logs" | beads roll |
| 8.0 to 15.0 | Hero move: 9 red trips in 5 s (GoTrue; lock; lock read; load; three saves; one sheet onto "game_logs"; unlock), the answer, and 3 amber broadcasts: two side by side, then one. | hold | PLATE 8: "slowed 12 times"; CAP 8.2: "The answer no longer waits for the broadcasts."; NUM1 8.6: "474 ms", label "median move"; NUM2 10: "260 ms", label "in the function. It was 846." | clicks; three bells, two of them together |
| 15.0 to 19.0 | Rest. | stage left | CARD: "M2 / CHECK GoTrue, one trip / PLAY TypeScript rules, a faster copy / KEEP Postgres, behind a lock row / TELL Realtime, three POSTs / TRIPS 9 the answer waits for, 3 it does not" | four notes |
| 19.0 to 22.0 | Necklace. | handover(2) | - | - |

MUST_SEE: `beads` at 4; `game_logs` at 6; `realtime` at 14.
Sources: F12, F35, F58, F61.

---

### S07 M3: The lock becomes a number (4:15, 56 s) - Opus, P-C

**The viewer must know at the end:** how a lock row and a version number each stop two moves from spoiling one game, and why the number is cheaper.

**Stage:** T2.
A second card for the demo: the seven of spades, with a blue edge.
On the front of the Postgres drum, from 19 s, a dial with two number wheels (0.3 high) and the plate "WHERE version = expected".

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 1.5 | Unpack M3. | handover(2) | - | pop |
| 1.5 to 5.0 | The camera goes to the drum. | (34, 28, 4.6, (3.3, 1.7, 1.0), 36) | TAG 1.6: "M3"; CAP 1.8: "M3. Two moves can reach one game at the same time."; TITLE 1.8: "The lock becomes a number"; DATE 2: "22 June 2026" | tambourine enters |
| 5.0 to 19.0 | Demo A, the lock. The ace and the seven arrive at the drum for the same game. The ace takes the padlock: it shuts. The seven hits the shut padlock and bounces back. It waits and tries again three times, each wait longer; a small tag over it counts "try 2", "try 3", "try 4". The ace finishes its three saves and opens the padlock. The seven goes in. | hold; small drift | CAP 5.3: "Before: a lock row guards the game. A second move must wait and try again."; CAP 12: "Up to 9 tries, each wait longer than the one before."; plates: 8.6 `seven` "try 2", 11 `seven` "try 3", 14 `seven` "try 4" | padlock clack; a dull knock for each bounce |
| 19.0 to 34.0 | Demo B, the number. The two padlocks lift off and fly away. The dial rises and shows 41. Both cards come again; each wears a tag "41". The ace commits: the dial compares, turns to 42. The seven arrives with "41": the dial shows 42, a red flash, the card goes back to the doll, takes a tag "42", comes again, and the dial turns to 43. | hold | CAP 19.3: "Now the game row has a version number."; CAP 23.4: "A commit says: write only if the version is still 41."; CAP 28.6: "The second move loads the game again and tries again. A human move holds no lock."; plates: 20.6 `dial` "WHERE version = expected" | ratchet for each turn of the dial; low buzz for the refusal |
| 34.0 to 44.0 | Hero move, 8 s. In the doll a gold key stamps the seal: stud 1 lights, and the GoTrue booth's windows go dark. Trip 1 load. PLAY on paper rules. Trip 2: one commit for all tables (one thick thread, the dial turns). Trip 3: the log sheet. The answer. Then 3 amber broadcasts, and 5 amber beads for a bot loop token that goes out and back. | (0, 36, 9.2, (0.3, 0.2, 0.6), 30) | CAP 34.2: "CHECK: the function verifies the token itself, with the project's public key."; PLATE 34.4: "slowed 54 times"; NUM1 35: "148.5 ms", label "median move"; NUM2 36.5: "28.5 moves/s", label "at human pace, of 48"; CAP 39.5: "After each move a bot loop runs: 5 more trips, with no bots in the game." | clicks; three bells |
| 44.0 to 47.5 | The clock post "pg_cron" rises at (-3.3, 2.8); its hand moves one step. | (-20, 30, 6.5, the post, 34) | CAP 44.2: "pg_cron wakes the bots every 10 seconds."; plates: 44.6 `cron` "pg_cron" | a tick |
| 47.5 to 52.0 | Rest. | stage left | CARD: "M3 / CHECK the function, with a public key / PLAY TypeScript rules / KEEP Postgres, one fenced transaction / TELL Realtime, three POSTs / TRIPS 3 the answer waits for, 8 it does not" | four notes |
| 52.0 to 56.0 | Necklace. | handover(3) | - | - |

MUST_SEE: `padlock` at 8; `seven` at 14; `dial` at 22, 26, 31, 38.6; `gotrue` at 35.
Sources: F13, F54, F59, F62, F63; pg_cron: `8ca788b16:supabase/migrations/20260616040000_bot_heartbeat_cron.sql` 29-31 (F59).
Note: F63 holds only if the bench project used asymmetric keys.
`results/sb/conf-M-3.txt` does not say, and the project is deleted, so the fact is inferred.
The evidence is strong: the same script made the M7 project 8 hours later with ES256 keys (`conf-M1.txt` 19), the function's p50 stays at 90 ms from M3 to M5 while one GoTrue trip took 1.4 s under this load, and the first cold request fell from about 780 ms to about 420 ms.
M3 keeps 3 red beads.

---

### S08 M4: One rope, three bells (5:11, 20 s) - Sonnet, P-D

**The viewer must know at the end:** three broadcast calls became one call.

**Stage:** T2 as S07.
The bell tower gets three bells on one bar, with plates "seat A", "seat B", "spectators", and one rope.

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 1.5 | Unpack M4. | handover(3) | - | pop |
| 1.5 to 7.0 | At the tower: first the old way as a pale replay, three pulls and three threads from the doll; then the bar with three bells drops in, and one pull rings all three. | (-22, 26, 4.4, (2.7, -1.2, 1.2), 36) | TAG 1.6: "M4"; CAP 1.8: "M4. One POST carries the three broadcasts of a commit."; TITLE 1.8: "One rope, three bells"; DATE 2: "22 June 2026"; plates: 4.4 `bell_a` "seat A", 4.5 `bell_b` "seat B", 4.6 `bell_s` "spectators" | three bells apart, then three together |
| 7.0 to 13.0 | Hero move, 5 s: load, commit, the log sheet, the answer; the push thread starts before the log sheet lands. A bot loop token, 4 amber beads. | (0, 36, 9.2, (0.3, 0.2, 0.6), 30) | CAP 7.2: "The push now leaves before the log is written."; PLATE 7.4: "slowed 36 times"; NUM1 8: "137.9 ms", label "median move"; NUM2 9.2: "39.0 moves/s", label "at full crank, forty games" | clicks; one chord of bells |
| 13.0 to 17.0 | Rest. | stage left | CARD: "M4 / CHECK the function, with a public key / PLAY TypeScript rules / KEEP Postgres, one fenced transaction / TELL Realtime, one POST / TRIPS 3 the answer waits for, 5 it does not" | four notes |
| 17.0 to 20.0 | Necklace. | handover(4) | - | - |

MUST_SEE: `bells` at 5; `realtime` at 10.6.
Sources: F14, F64.

---

### S09 M5: Bytes, and the rules in C (5:31, 46 s) - Opus, P-E

**The viewer must know at the end:** a move is now a few bytes; the rules are now one C kernel that runs as WASM; this build was not faster, and why.

**Stage:** T2.
A paper scroll 2.4 long with rows of printed text (a texture of JSON-like text, plate "JSON text").
Eleven byte blocks.
The kernel seed.
Two small picture frames, "player_views".

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 1.5 | Unpack M5. | handover(4) | - | pop |
| 1.5 to 12.0 | At phone A. The hero card leaves the phone and pulls the paper scroll behind it. The card stops. A blade cuts the scroll; the paper falls, and 11 brass blocks stand in its place under the card. Three of them glow and get plates: "attack", "1 card", "ace of hearts". | (-28, 22, 3.6, (-3.2, -2.0, 0.8), 45), macro on the blocks at 8 | TAG 1.6: "M5"; TITLE 1.8: "Bytes, and the rules in C"; CAP 2: "M5. A move was JSON text. Now it is 11 bytes."; DATE 2: "9 July 2026"; CAP 7.2: "Three of them are the move: attack, one card, the ace of hearts."; plates: 2.6 `scroll` "JSON text", 7.6 `block_attack` "attack", 8 `block_count` "one card", 8.4 `block_card` "ace of hearts" | paper tear; 11 small metal ticks |
| 12.0 to 24.0 | The doll opens. The paper rule book lies on its stage. The kernel seed comes down from above, turning, and lands; the rule book slides off and falls behind the doll. The seed gets the plate "the kernel: the rules in C, as WASM". The hero card goes into the seed's chest and comes out; stud 2 lights. | (6, 30, 3.6, (0, 0.1, 1.45), 42) | CAP 12.3: "The rules leave TypeScript. One C kernel, compiled to WASM, now plays the move."; CAP 18.4: "This small doll never opens. Every later server holds the same one."; plates: 16.2 `seed` "the kernel: the rules in C, as WASM" | a clear chime as the seed lands |
| 24.0 to 31.0 | At the drum. With the commit, two small framed boards go into the drum: "player_views". A thread runs from the drum to the bell tower, and the bells ring again for each frame: one chord for the POST, two rings for the move's frames, two more when the bot loop stores them again. | (30, 28, 6.2, (3.0, 0.4, 1.0), 34) | CAP 24.2: "Each commit also stores a ready board for each seat. Postgres announces each one through Realtime."; plates: 25.2 `frames` "player_views" | bells, more than before |
| 31.0 to 39.0 | Hero move, 6 s: stud 1 in the doll (a small gear "Web Crypto"); load; the seed; commit; the answer; one broadcast; a bot loop token, 4 amber beads. | (0, 36, 9.2, (0.3, 0.2, 0.6), 30) | CAP 31.2: "M5 is not faster on this test. It rings Realtime more often for each move."; PLATE 31.4: "slowed 11 times"; NUM1 32: "532 ms", label "mean of three runs: 95 to 1,392"; NUM2 33.4: "27.7 moves/s", label "at full crank. M4 had 39.0." | clicks; bells |
| 39.0 to 43.0 | Rest. | stage left | CARD: "M5 / CHECK the function, with Web Crypto / PLAY the C kernel, as WASM / KEEP Postgres: packed bytes, as hex text / TELL Realtime: one POST, and row changes / TRIPS 2 the answer waits for, 5 it does not" | four notes |
| 43.0 to 46.0 | Necklace. | handover(5) | - | - |

MUST_SEE: `blocks` at 9; `seed` at 16, 21; `frames` at 26; `realtime` at 29.
Sources: F15, F36, F65 to F67.
Correction C1.

---

### S10 M6: The whole table in C (6:17, 46 s) - Opus, P-E

**The viewer must know at the end:** the kernel now does the whole move in one pass; the bot loop no longer runs for nothing; full crank is 5.6 times M5; at human pace the town itself is the wait.

**Stage:** T2.
Inside the open doll: the seed, and beside it a paper model of the game table (paper cards) that M5 rebuilt on each move.

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 1.5 | Unpack M6. | handover(5) | - | pop; the full band |
| 1.5 to 12.0 | In the doll. The paper table folds flat and leaves. A small brass table unfolds in front of the seed: two seats, two hands, a deck. The hero card goes into the seed; four things come out together and line up: one brass block "state", two framed boards "for seat A" and "for seat B", and a chip "push". | (6, 30, 3.4, (0, 0.1, 1.45), 42) | TAG 1.6: "M6"; TITLE 1.8: "The whole table in C"; CAP 2: "M6. The kernel now owns the whole table: seats, hands, deck."; DATE 2: "18 September 2026"; CAP 6.8: "One pass through C applies the move, masks a board for each seat and builds the commit."; plates: 9.4 `output_state` "state", 9.7 `output_a` "for seat A", 10 `output_b` "for seat B", 10.3 `output_push` "push" | four chimes, close together |
| 12.0 to 18.0 | At the drum. Paper sheets leave the drum. One brass block goes in, with the plate "state: under 300 bytes". | (30, 28, 5.0, (3.3, 1.6, 1.0), 36) | CAP 12.3: "The game row is raw bytes. The state is under 300 bytes."; plates: 14 `state_block` "state: under 300 bytes" | a metal clink |
| 18.0 to 24.0 | The grey bot loop token stays asleep on the stage. On the rail, M5's five amber beads show; four fall off. | back to the doll | CAP 18.2: "The bot loop wakes only when the kernel says that a bot must move." | beads roll |
| 24.0 to 31.0 | Hero move, 5 s: load; the seed; commit; the answer; one broadcast. | (0, 36, 9.2, (0.3, 0.2, 0.6), 30) | PLATE 24.4: "slowed 62 times"; NUM1 25: "80.4 ms", label "median move"; NUM2 26.4: "154.6 moves/s", label "at full crank. M5 had 27.7." | clicks; one chord of bells |
| 31.0 to 39.5 | Human pace: the organ's cards arrive at an even rate. The function is quick, but the bell tower glows red, and boards wait in a line at the tower before they fly to the phones. The tower gets the plate "free plan: 100 messages a second". | (-18, 30, 6.0, (2.2, -1.0, 1.0), 34) | CAP 31.2: "At human pace the town still falls behind: 38.2 of 48 moves a second."; CAP 35.6: "Realtime sets the wait: one push in a hundred takes over 4.4 s."; plates: 32.6 `realtime` "free plan: 100 messages a second" | bells out of step |
| 39.5 to 43.5 | Rest. | stage left | CARD: "M6 / CHECK the function, with Web Crypto / PLAY the C kernel: the whole table / KEEP Postgres: raw bytes, one transaction / TELL Realtime, one POST / TRIPS 2 the answer waits for, 1 it does not" | four notes |
| 43.5 to 46.0 | Necklace. | handover(6) | - | - |

MUST_SEE: `table` at 5; `outputs` at 10.6; `state_block` at 15; `line` at 34.
Sources: F06, F16, F44, F68, F69.
Do not say that the fall in Realtime messages from M5 to M6 is a server gain: the M6 test client does not listen to the row changes (research note; `harness/ad_sbm0.c`).

---

### S11 M7: The last build in town (7:03, 18 s) - Sonnet, P-D

**The viewer must know at the end:** the function with its two trips is now 49 of the 60 ms.

**Stage:** T2, the six toy bots of the short cut (`build_mech` "bots").

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 1.5 | Unpack M7. | handover(6) | - | pop |
| 1.5 to 8.0 | Six small bots walk in from the left in a line and sit in a half circle in front of the doll. Plate: "city bots". | (-8, 28, 7.6, (0, -0.6, 0.6), 34) | TAG 1.6: "M7"; TITLE 1.8: "The last build in town"; CAP 2: "M7. The city bots move in. The path of a move stays the same."; DATE 2: "14 October 2026"; plates: 5 `bots` "city bots" | six small steps |
| 8.0 to 13.0 | Hero move, 4 s: as S10. | (0, 36, 9.2, (0.3, 0.2, 0.6), 30) | CAP 8.2: "The function and its 2 database trips take 49 ms."; PLATE 8.4: "slowed 66 times"; NUM1 8.6: "60.4 ms", label "median move"; NUM2 9.8: "49 ms", label "of it in the function" | clicks; bells |
| 13.0 to 17.0 | Rest. Necklace at 15.5. | stage left | CARD: "M7 / CHECK the function, keys pinned / PLAY the C kernel / KEEP Postgres / TELL Realtime / TRIPS 2 the answer waits for, 1 it does not" | four notes |
| 17.0 to 18.0 | - | handover(7) | - | - |

MUST_SEE: `bots` at 6; `ace` at 9.35, 10.85.
Sources: F17, F35, F70.

---

### S12 M8: A server that is not there (7:21, 64 s) - Opus, P-F

**The viewer must know at the end:** one C program now does all four jobs, but it runs only during a call and keeps its data far away; one move makes 9 trips; as shipped, a limit of 100 calls a second dropped pushes and the games stopped.

**Stage:** layout C. The doll is M8.
The turnstile has a counter plate that reads "100 a second".

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 1.5 | Unpack M8. The air turns red. | handover(7) | - | pop; key change up |
| 1.5 to 12.0 | Each town building folds flat into a painted board that stays on its place, at 60% height. Kong becomes the Function URL ring. Behind the boards the new objects rise: the DynamoDB stack, the turnstile. The kernel seed moves from the M7 doll into the M8 doll. | (-20, 30, 9.5, (0.4, 0.3, 0.8), 30) to (14, 30, 9.0, (0.6, 0.2, 0.8), 30) | TAG 1.6: "M8"; NOTE 1.8: "Shown with one patch. As shipped, it stalled at full crank."; TITLE 1.8: "A server that is not there"; CAP 2: "M8. Supabase leaves. One C program takes all four jobs."; DATE 2: "14 October 2026"; CAP 6.8: "It keeps the old addresses, so the apps change one URL and one key."; plates: 2.4 `doll` "c_base: one C program", 4 `url` "Function URL", 5.6 `dynamodb` "DynamoDB: the game, one item", 7 `gateway` "API Gateway: the push", 8 `boards` "the same addresses" | boards clap flat |
| 12.0 to 22.0 | The doll fades to a thin gold outline with the sign λ above it. A card arrives at the ring: the two halves of the doll snap together from nothing, the card goes in and out, and the doll fades to the outline again. Then two cards arrive together: a second doll snaps together beside the first, and each takes one card. | (0, 20, 6.6, (0, -0.4, 1.4), 36) | CAP 12.2: "Lambda starts the program when a call arrives. Each copy takes one call at a time."; CAP 17.5: "More calls at once: more copies."; plates: 12.6 `outline` "AWS Lambda" | a soft whoosh for each doll |
| 22.0 to 42.0 | Hero move, 19 s. In the doll: a gold key stamps the seal, stud 1; the seed plays the move, stud 2. Trip 1 to DynamoDB: the list of seats. Trip 2: a heavy vault wheel on the stack turns and a block goes in, stud 3. Then 7 trips of 1.3 s in the program's order: two lookups for the views, a lookup and a POST through the turnstile to phone A, a lookup and a POST to phone B (stud 4), a lookup for the spectators. Each lookup brings one small address card back. Then the answer. All 9 beads are red. | (0, 36, 9.2, (0.5, 0.1, 0.8), 30) | CAP 22.2: "CHECK needs no trip: the program holds the key."; PLATE 22.4: "slowed 280 times"; NUM1 23.4: "68.0 ms", label "median move"; CAP 26: "KEEP: one DynamoDB transaction, with the same version rule."; CAP 30.6: "Each listener's address is in DynamoDB: five lookups."; CAP 34.3: "TELL: one HTTPS call for each listener. The mover waits for all of it." | clicks; the wheel grinds; turnstile clunk twice |
| 42.0 to 52.0 | Full crank. Pushes come to the turnstile faster than it turns. The arm locks; the pushes that hit it fall on the floor and fade. Phone B's screen stays on the old board, and a plate rises over it: "waits for a push that was dropped". All the doll copies stand still. | (-24, 28, 5.4, (2.4, -1.4, 0.8), 34) | CAP 42.2: "As shipped, the gateway passes 100 calls a second and drops the rest."; CAP 46.8: "In the test, a seat that misses its push waits for it. At full crank the games stop."; plates: 42.4 `gateway` "100 a second", 47 `phoneB` "waits for a push that was dropped" | turnstile jams; cards drop; the music thins to bass |
| 52.0 to 58.0 | The counter plate flips to "10,000 a second". The arm spins; the pushes fly through; phone B updates. | hold | CAP 52.2: "This row raises that one limit. Human pace holds now: 46.8 of 48 moves a second."; NUM2 53: "333.5 moves/s", label "at full crank, with the limit raised"; plates: 52.4 `gateway` "10,000 a second" | the band returns |
| 58.0 to 62.0 | Rest. Necklace at 60.5. | stage left | CARD: "M8 / CHECK the program itself / PLAY the C kernel, native / KEEP DynamoDB, one transaction / TELL API Gateway, one call for each listener / TRIPS 9: the answer waits for them all" | four notes |
| 62.0 to 64.0 | - | handover(8) | - | - |

MUST_SEE: `boards` at 5; `outline` at 13.2; `doll` at 14.4; `doll2` at 18.6; `wheel` at 28.7; `gateway` at 34.95, 45, 54; `phoneB` at 49.
Sources: F18, F37, F38, F71 to F75.
Notes for the builder: the short cut already hides the M8 doll between calls (`film.py` `pose`, the `j in (8, 9)` branch); keep that idea and add the outline.
The trip count is for a warm copy; a cold copy adds one GetItem, which the film does not show.

---

### S13 M9: One write. Pushes after the answer. (8:25, 46 s) - Sonnet, P-G

**The viewer must know at the end:** the transaction became one conditional write; the answer now leaves before the pushes; of the 19 ms that remain, about 14 ms is the entry into Lambda.

**Stage:** layout C with IoT Core in place of the turnstile.
On the DynamoDB stack: the vault wheel, and beside it a hand stamp.

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 1.5 | Unpack M9. | handover(8) | - | pop |
| 1.5 to 12.0 | At the stack. A ghost card uses the vault wheel: a slow turn, tag "15 to 17 ms". Then the hero card uses the stamp: one press, tag "2.4 ms". A third card with a small rating medal still goes to the wheel. | (30, 26, 4.8, (3.0, 1.5, 1.2), 36) | TAG 1.6: "M9"; TITLE 1.8: "One write. Pushes after the answer."; CAP 2: "M9. A plain move changes one row. One conditional write is enough."; DATE 2: "18 October 2026"; NOTE 2: "15 to 17 ms and 2.4 ms: pull request notes, another test."; CAP 7.2: "The transaction stays for a seat change and for a rated game end."; plates: 3.4 `wheel` "transaction: 15 to 17 ms", 5.8 `stamp` "one write: 2.4 ms" | wheel grind; stamp thud |
| 12.0 to 22.0 | The turnstile sinks. IoT Core rises on its place; a thread goes from each phone to it. From the doll, three rails point to it: "lane A", "lane B", "spectators". The answer flies to phone A first. Then five chips leave together on the three rails. | (-10, 30, 7.4, (1.4, -0.8, 0.9), 32) | CAP 12.2: "The answer leaves first."; CAP 15.4: "Then 5 publishes go out together, on one lane for each user."; plates: 13 `iot` "IoT Core, MQTT", 14 `lane_a` "lane A", 14.2 `lane_b` "lane B", 14.4 `lane_s` "spectators", 15 `phoneA` "MQTT over a WebSocket", 15 `phoneB` "MQTT over a WebSocket" | five clicks at once |
| 22.0 to 30.0 | Hero move, 6 s: stud 1, stud 2, one red trip (the stamp, stud 3), the answer, five amber beads, stud 4. | (0, 36, 9.2, (0.5, 0.1, 0.8), 30) | CAP 22.2: "One trip, then the answer. The mover does not wait for the pushes."; PLATE 22.4: "slowed 260 times"; NUM1 23: "19.1 ms", label "median move. M8: 68.0 ms."; NUM2 24.6: "115.8 ms", label "one push in a hundred is slower. M8: 2.4 s." | clicks |
| 30.0 to 38.0 | The floor in front of the Function URL ring shows a strip of 19 tiles from the ring toward phone A. Fourteen tiles light amber, with the plate "the way in: about 14 ms". Five tiles inside the ring light gold, with the plate "the program: 4.9 ms". | (-30, 40, 5.4, (-1.0, -2.2, 0.2), 36) | CAP 30.2: "The program works for 4.9 ms. About 14 ms is the way in to Lambda."; NOTE 30.2: "4.9 and 14 ms: another run, 18 October 2026."; NOTE 34.4: "At full crank: 393.6 moves/s. The test's own ceiling is 500."; plates: 31.4 `way_in` "the way in: about 14 ms", 33 `program` "the program: 4.9 ms" | 19 soft ticks |
| 38.0 to 42.0 | Rest. Necklace at 40.5. | stage left | CARD: "M9 / CHECK the program itself / PLAY the C kernel, native / KEEP DynamoDB, one conditional write / TELL IoT Core, MQTT / TRIPS 1 the answer waits for, 5 it does not" | four notes |
| 42.0 to 46.0 | - | handover(9) | CAP 42.2: "The next build removes the way in." | - |

MUST_SEE: `wheel` at 4; `stamp` at 6.5; `iot` at 14; `rails` at 18; `tiles` at 34.
Sources: F19, F39, F76 to F79, F07.

---

### S14 M10: One small machine (9:11, 59 s) - Opus, P-H

**The viewer must know at the end:** every job is now inside one process on one small computer, so a move makes no trip; writes that arrive together share one database transaction.

**Stage:** layout M with two workers, the press, the WAL tray and the checkpointer.
The doll is M10.

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 1.5 | Unpack M10. The air turns blue. | handover(9) | - | pop; the full band, faster |
| 1.5 to 11.0 | The doll opens. The Function URL ring, the DynamoDB stack and IoT Core shrink, fly in an arc and drop into the doll like toys into a box. The painted boards fall flat and fade. The camera goes close: the stage with its objects. | the handover key to (-8, 34, 3.4, (0, 0, 1.35), 42) | TAG 1.6: "M10"; TITLE 1.8: "One small machine"; CAP 2: "M10. One process on one small computer: 2 CPUs, half a gigabyte."; DATE 2: "19 October 2026"; NOTE 2: "t4g.nano, on demand, October 2026: about $3.07 a month. The disk adds $0.16."; CAP 6.2: "The database is a file on its own disk. The pushes leave from the same process."; plates: 7.2 `door` "port 8080", 7.8 `loop` "the loop: owns every socket", 8.4 `worker1` "2 workers", 9 `drum` "SQLite, on the local disk", 9.6 `hub` "the push hub" | three objects drop in: three wooden knocks |
| 11.0 to 23.0 | Hero move, 10 s. Door; the carriage on the loop ring takes the card (stud 1); it hands the card to worker 1; the worker shows it to the seed (stud 2), carries it to the drum, the press comes down (stud 3); the worker hands two boards back to the loop; the hub bell rings and the boards leave through the door to both phones (stud 4); the answer leaves. The bead rail stays empty. | slow turn of 14 degrees | CAP 11.3: "The same four jobs, all inside one process."; PLATE 11.4: "slowed 27,000 times"; NUM1 12.4: "0.37 ms", label "median move. M9: 19.1 ms."; CAP 17.5: "Trips: none." | carriage tick; press thud; bell |
| 23.0 to 32.0 | Group commit. Two cards come to the drum, one with each worker. Worker 1 arrives first and takes the lever. Worker 2 arrives while the lever is up. Worker 1 lays both cards on the press bed, each on its own small gold tray. One press. Both workers leave with a gold tick. | (-22, 30, 2.2, the drum, 50) | CAP 23.2: "KEEP: writes that arrive together share one transaction."; CAP 27.6: "Each write has its own savepoint." | one press thud for two cards |
| 32.0 to 37.0 | Again, but the second card carries an old version tag. Its tray slides out before the press; the first card is pressed alone; the second goes back to its worker. | hold | CAP 32.2: "A refused write leaves alone. The other write still commits." | low buzz; press thud |
| 37.0 to 43.0 | The WAL tray beside the drum fills with thin sheets. The grey checkpointer sweeps them into the drum while cards keep going under the press. | (10, 32, 2.4, (-0.2, 0.5, 1.3), 50) | CAP 37.2: "A separate thread empties the write-ahead log. A move rarely waits for it."; plates: 37.6 `wal` "write-ahead log", 38.2 `checkpointer` "checkpointer" | broom sweep |
| 43.0 to 49.0 | Full crank: cards stream through the door. | back to the stage key | CAP 43.2: "Each move costs 141.5 µs of CPU."; NUM2 43.6: "9,753 moves/s", label "at full crank. M9: 393.6." | organ, fast |
| 49.0 to 53.0 | Rest. | stage left | CARD: "M10 / CHECK in memory / PLAY the C kernel, native / KEEP SQLite, group commit / TELL its own WebSocket hub, full boards / TRIPS 0" | four notes |
| 53.0 to 59.0 | The doll closes. | handover(10) | CAP 53.2: "From here on, the film counts microseconds." | - |

MUST_SEE: `url` at 2.9; `dynamodb` at 3.7; `iot` at 4.5; `carriage` at 12; `worker1` at 15; `press` at 17.4, 28.6, 34.4; `card_tray2` at 33.6; `checkpointer` at 40.
Sources: F20, F43, F80 to F84, F106.
Notes for the builder: show two cards in a group, not more: the nano has two workers (correction C2).
Do not write "sync" (correction C10).

---

### S15 M11: The tape (10:10, 46 s) - Sonnet, P-I

**The viewer must know at the end:** a move is now one record appended to a file in memory, by the loop thread alone; the database gets the moves later.

**Stage:** layout M with the tape, its punch head and the flusher.
The press is gone.
A small brass game table stands on a shelf beside the loop ring.

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 1.5 | Unpack M11. | handover(10) | - | pop |
| 1.5 to 14.0 | The doll opens. A punch head rises beside the loop ring, and paper tape runs from it off the stage and along the floor (the tape of the short cut). A card passes the punch: one hole, one tick, and the answer leaves at once. The drum stays dark. After five cards, the flusher takes a cut length of tape in its satchel and walks to the drum; the drum glows once. | (-8, 34, 3.4, (0, 0, 1.35), 42), then (24, 26, 3.0, (0.4, -0.5, 1.25), 46) on the punch | TAG 1.6: "M11"; TITLE 1.8: "The tape"; CAP 2: "M11. A move is one short record on a tape: a file mapped into memory."; DATE 2: "20 October 2026"; CAP 6.6: "The answer leaves as soon as the record is on the tape."; CAP 10.4: "SQLite gets the moves later, in bundles."; plates: 3 `tape` "the journal: a file mapped into memory", 10.6 `flusher` "flusher" | one tick for each hole |
| 14.0 to 24.0 | The two workers step back and sit down. The carriage on the loop ring carries the next card the whole way: seed, punch, hub, door. The brass game table stays set up on its shelf; the carriage only touches it. | (0, 38, 3.0, (0, -0.1, 1.35), 46) | CAP 14.2: "The loop thread now runs the whole move itself. A worker no longer takes it."; CAP 19: "The game stays in memory, decoded, with one owner." | carriage ticks, even |
| 24.0 to 32.0 | Hero move, 6 s: studs 1 to 4 on one turn of the ring. | hold | PLATE 24.4: "slowed 29,000 times"; NUM1 25: "0.21 ms", label "median move. M10: 0.37 ms."; NUM2 27: "18,637 moves/s", label "at full crank. M10: 9,753." | - |
| 32.0 to 38.0 | Beside the punch, a stack of sheets 0.6 high ("9.8 KB") shrinks to a strip of 16 byte blocks. | (24, 26, 2.6, the punch, 50) | CAP 32.2: "Log for one move: 9.8 KB in SQLite became 16 bytes on the tape. CPU for one move: 66.2 µs."; NOTE 32.2: "9.8 KB and 16 bytes: pull request notes, dev rig."; plates: 32.6 `wal` "9.8 KB", 34.4 `blocks` "16 bytes" | paper slides; 16 ticks |
| 38.0 to 42.0 | Rest. | stage left | CARD: "M11 / CHECK in memory / PLAY the C kernel, on the loop thread / KEEP a journal in memory, SQLite later / TELL its own hub, full boards / TRIPS 0" | four notes |
| 42.0 to 46.0 | The doll closes. | handover(11) | - | - |

MUST_SEE: `punch` at 4, 7; `flusher` at 12; `worker1` at 16; `shelf` at 21; `blocks` at 36.
Sources: F21, F85 to F87.
Reuse: the tape curve and its material in `film.py` `build_mech` (the block that starts with the comment "The journal: a paper tape").

---

### S16 M12: Send the move, not the board (10:56, 49 s) - Opus, P-H

**The viewer must know at the end:** the phone runs the same kernel, so the server pushes the move and the phone rebuilds the board; the server's threads now sit on fixed CPUs.

**Stage:** layout M. Phone B stands at (2.6, -1.6), 1.6 times its size, with a glass back; a kernel seed stands inside it.
A picture frame 0.5 wide holds a painted board (plate "244 bytes").
A small chip (plate "58 bytes").
Two keys with four notches each.

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 1.5 | Unpack M12. | handover(11) | - | pop |
| 1.5 to 8.0 | The doll opens. A move plays the old way: the hub sends a framed painting of the whole board to phone B; the phone hangs it over its old board. | (16, 28, 5.6, (1.2, -0.7, 1.1), 36): the stage on the left, phone B on the right | TAG 1.6: "M12"; CAP 1.8: "M12. Until now, each push carried the whole board."; TITLE 1.8: "Send the move, not the board"; DATE 2: "11 November 2026"; plates: 4 `frame` "244 bytes" | a soft thump for the frame |
| 8.0 to 21.0 | The camera goes through the glass back of phone B: the seed stands inside. The next move: the hub sends only the chip. In the phone, the seed plays the chip on the kept board; the ace appears on it. The chip also carries a key; the phone cuts a key from its own board; the two keys fit, with a green glint. Then a second chip arrives whose key does not fit: a red glint, the phone raises a flag, and one framed painting comes from the hub. | (30, 18, 2.4, phone B, 46), then back to the wide key at 18.4 | CAP 8.2: "The phone runs the same C kernel as the server."; NOTE 8.2: "244 and 58 bytes: pull request notes, two seats."; CAP 11.6: "So the server sends the move, and the phone replays it on the board it kept."; CAP 16.4: "A 4-byte check compares the boards. On a mismatch the phone gets a new one."; plates: 12 `chip` "58 bytes" | chime in the phone; key click |
| 21.0 to 25.0 | The frame and the chip stand side by side on the stage edge with their plates. | (4, 30, 2.6, the two, 50) | CAP 21.2: "Bytes pushed for one move: 244 became 58." | - |
| 25.0 to 34.0 | Two gold posts rise through the stage with the plates "CPU 0" and "CPU 1". The loop ring settles on post 0 and locks with a pin. One of the two workers bows and walks off the stage. The other worker, the flusher and the checkpointer gather at post 1. | (-8, 34, 3.4, (0, 0, 1.35), 42) | CAP 25.2: "Two workers become one."; CAP 28.6: "The loop thread is pinned to CPU 0. Every other thread shares CPU 1."; plates: 26 `post0` "CPU 0", 26.4 `post1` "CPU 1" | two posts thud; a pin clicks |
| 34.0 to 37.5 | The punch head gets a gold collar with the plate "CRC-32C". | (24, 26, 2.6, the punch, 50) | CAP 34.1: "The record now has a fixed layout and a CRC-32C checksum."; plates: 34.4 `collar` "CRC-32C" | a metal ring |
| 37.5 to 42.5 | Hero move, 5 s. | stage key | CAP 37.8: "CPU for one move: 41.0 µs at full crank. 70.0 µs at human pace, above M11."; NUM1 37.8: "0.23 ms", label "median move. M11: 0.21 ms."; PLATE 37.8: "slowed 22,000 times"; NUM2 38.8: "33,609 moves/s", label "at full crank. M11: 18,637." | - |
| 42.5 to 46.5 | Rest. | stage left | CARD: "M12 / CHECK in memory / PLAY the C kernel, on a pinned thread / KEEP the journal, CRC-32C / TELL its own hub: the move, 58 bytes / TRIPS 0" | four notes |
| 46.5 to 49.0 | The doll closes. | handover(12) | - | - |

MUST_SEE: `frame` at 5; `phone_seed` at 10; `keys` at 14, 18.9; `post0` at 28; `post1` at 28; `worker2` at 27; `collar` at 36.
Sources: F22, F41, F88 to F91, F107.
Correction C2.

---

### S17 M13: No view without a viewer (11:45, 35 s) - Sonnet, P-I

**The viewer must know at the end:** a cast and a view are two things; the server now builds a view only when a screen will take it.

**Stage:** layout M. Phones A and B at the table.
A tablet, "Player B's dashboard", at (3.75, 0.4), dark.
Framed paintings (views) and chips (casts) as in S16.

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 1.5 | Unpack M13. | handover(12) | - | pop |
| 1.5 to 10.0 | The doll opens. One move, the M12 way: two chips go to phones A and B. Two framed paintings are also made on the stage; they fly toward the dark tablet and to a second dark place beside phone A, and fall on the floor in front of them. A small pile of frames lies there. | (12, 30, 6.4, (1.2, -0.2, 1.0), 34) | TAG 1.6: "M13"; CAP 1.7: "M13. A cast is the move. A view is the full board, for a dashboard."; TITLE 1.8: "No view without a viewer"; DATE 2: "14 November 2026"; CAP 6.2: "Before, the server built a view for each seat on every move."; plates: 2.6 `chip` "cast: the move, for a seat at the table", 3.4 `frame` "view: the full board, for a dashboard", 4 `tablet` "Player B's dashboard" | frames clatter |
| 10.0 to 17.0 | The pile fades. The next move: the hub looks at the dark tablet (a thin beam) and makes no painting. Only two chips leave. Then the tablet lights up; on the next move one painting is made and lands on its screen. | hold | CAP 10.2: "Now it builds a view only when a screen will take it." | chime when the tablet lights |
| 17.0 to 21.0 | On the loop ring, a small stopwatch that the carriage touched on every turn lifts off and leaves. | (0, 38, 2.6, the ring, 50) | CAP 17.1: "A quick move also reads no CPU clock: 0.85 µs less for each move." | one tick, then none |
| 21.0 to 29.0 | Hero move, 5 s, then full crank: the tape runs fast across the floor. | stage key, then pull to (4, 22, 6.8, (0.4, -0.6, 0.9), 34) | CAP 21.4: "CPU for one move: 29.3 µs."; PLATE 21.4: "slowed 24,000 times"; NUM1 21.8: "0.21 ms", label "median move. M12: 0.23 ms."; NUM2 24: "52,672 moves/s", label "at full crank. M12: 33,609." | the band at its fastest |
| 29.0 to 33.0 | Rest. | stage left | CARD: "M13 / CHECK in memory / PLAY the C kernel / KEEP the journal / TELL casts, and a view on demand / TRIPS 0" | four notes |
| 33.0 to 35.0 | - | hold; dip to black from 33.6 | - | the band stops on one chord |

MUST_SEE: `pile` at 7; `tablet` at 11.6, 15; `stopwatch` at 18.
Sources: F23, F92.
Correction C8.

---

### S18 The map (13:23, 34 s) - Opus, P-J

**The viewer must know at the end:** the whole system of today: a phone with the kernel, CloudFront, one door, one process with five threads on two CPUs, the game in memory, a tape and a database on the disk, a copy in S3.

**Stage:** a long model on the floor, left to right, 16 units wide, seen from above.
A phone with a glass back and a seed in it, plates "web: WASM" and "iPhone: a static library".
A lacquer gate with the plate "CloudFront: TLS ends here".
A thin gold road with the plate "plain HTTP".
A round wall 6 units across, which is the M13 doll's lower half made large (the room), with one door, plate "port 8080: only CloudFront may enter".
Inside the room: the loop ring (radius 3.0 in room units, drawn at room scale 0.8) on the post "CPU 0"; at the post "CPU 1" four figures with plates "request worker", "job worker", "journal flusher", "checkpointer"; a shelf of small brass game tables with the plate "games in play: up to 4,096, 992 bytes each"; the tape reels, plate "journal"; the drum, plate "SQLite".
Outside the wall, far right, a chest with the plate "S3: a copy every 60 s".

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 4.0 | From black. The whole model, lit warm from inside the room. | (0, 62, 15, (0, 0, 0), 30) | CAP 0.4: "The server of today takes a move the same way as M13."; TAG 0.6: "NOW"; TITLE 0.8: "Inside the last server"; plates: 0.8 `phone_glass` "web: WASM. iPhone: a static library.", 1.4 `chest` "S3: a copy every 60 s" | score: half time, music box and bass only; a clockwork tick starts |
| 4.0 to 10.0 | A gold light runs from the phone through the gate, along the road, to the door. | pan from x -6 to x 0 at elevation 40, distance 8 | CAP 4.2: "A phone holds one WebSocket, through CloudFront, to one door: port 8080."; plates: 5.6 `cloudfront` "CloudFront: TLS ends here", 7 `road` "plain HTTP", 8.4 `door` "port 8080: only CloudFront may enter" | a rising run of notes |
| 10.0 to 18.0 | In the room. The five figures and the loop light one at a time, with their plates. | (-14, 44, 7.0, (1.0, 0, 0.6), 32) | CAP 10.2: "One process runs five threads on two CPUs."; plates: 10.8 `loop` "the loop", 10.9 `post0` "CPU 0", 12 `worker1` "request worker", 12.1 `post1` "CPU 1", 13.2 `job_worker` "job worker", 14.4 `flusher` "journal flusher", 15.6 `checkpointer` "checkpointer", 16.6 `tape` "journal", 17 `drum` "SQLite" | five notes |
| 18.0 to 26.0 | The shelf of game tables glows; the loop ring turns once; the carriage touches a table. | (10, 36, 5.0, (0.6, 0.6, 0.6), 36) | CAP 18.2: "The loop thread owns every socket and every game in play."; plates: 18.6 `shelf` "games in play: up to 4,096, 992 bytes each" | - |
| 26.0 to 34.0 | The camera comes down beside the loop ring, at the door. | rest key R18: (-30, 20, 2.6, the door station, 40) | CAP 26.2: "Follow one move around the loop." | the tick alone |

MUST_SEE: `phone_glass` at 6; `cloudfront` at 6.6; `door` at 9.4; `loop` at 11.8; `worker1` at 12.8; `job_worker` at 14; `flusher` at 15.2; `checkpointer` at 16.4; `shelf` at 21.
Sources: F80, F91, F93, F96, F102, F105, F107.

---

### S19 One move, slowed two million times (13:57, 80 s) - Opus, P-J

**The viewer must know at the end:** each step of a move in the server of today, with its real bytes, and that the whole move is memory work on one thread.

**Stage:** the room.
The loop ring, radius 3.0, with a gold carriage that holds the hero card and has a flat bed for byte blocks.
Seven stations stand outside the ring at 51-degree steps, counter-clockwise from the door.
Each station has a plate with its number and name.

| station | name | object |
|---|---|---|
| 1 | socket | the door, with a small tag "Player A" that hangs on it |
| 2 | CHECK | a mirror in a gold frame |
| 3 | the game | the shelf of brass game tables |
| 4 | PLAY | the kernel seed, 1.0 high here |
| 5 | KEEP | the punch head and the tape |
| 6 | TELL | a small bench with two trays, "seat A" and "seat B" |
| 7 | send | the door again, from inside |

The carriage moves from station to station in 1.2 s and stands at each one for the rest of its time.
The camera rides beside the carriage: about `(carriage angle - 25, 24, 2.8, the station, 40)`.

| t | stage | text | sound |
|---|---|---|---|
| 0.0 to 4.0 | The carriage waits at the door. | CAP 0.3: "One move takes 29.3 µs of CPU. Here it takes one minute."; TAG 0.4: "NOW"; TITLE 0.6: "One move, slowed two million times"; NUM1 2.6: "29.3 µs", label "CPU for one move, full crank"; PLATE 2.6: "slowed 2,000,000 times"; plates: 0.2 `station1` "socket", 0.2 `station2` "CHECK", 0.2 `station3` "the game", 0.2 `station4` "PLAY", 0.2 `station5` "KEEP", 0.2 `station6` "TELL", 0.2 `station7` "send" | tick |
| 4.0 to 13.0 | Station 1. Through the door come 34 byte blocks in a row. 19 of them, the wrapping, lift off and fade. 15 settle on the carriage bed in four groups with plates: "format: 1", "game: 7", "version: 4", "move: 3". | CAP 4.2: "The message on the open socket is 34 bytes."; CAP 8: "15 are the request: the game, the version the player saw, and the move."; plates: 8.4 `block_format` "format: 1", 8.7 `block_game` "game: 7", 9 `block_version` "version: 4", 9.3 `block_move` "move: 3", 4.2 `socket_tag` "Player A" | 34 quick ticks |
| 13.0 to 21.0 | Station 2. The mirror shows the tag "Player A" from the door. No stamp falls. Stud 1 lights. | CAP 13.2: "CHECK: the socket proved its token once, with HMAC-SHA256, when it connected." | one clear note |
| 21.0 to 30.0 | Station 3. One brass table slides from the shelf to the ring. A second table, made of glass, lifts out of it: the copy. | CAP 21.2: "The game waits in memory, decoded: 992 bytes."; CAP 25.6: "The move works on a copy." | glass ring |
| 30.0 to 39.0 | Station 4. The seed. The "version" blocks (41) touch a plate on the table, "round began at 38": the move is from this round, a gold glint. The three "move" blocks go into the seed. On the glass table the ace appears on the attack spot. Stud 2 lights. | CAP 30.2: "PLAY: the kernel checks the round and the rules, then applies the move."; NOTE 30.2: "0.25 to 0.3 µs: measured on the dev rig."; CAP 35: "The rules take about 0.3 µs." | the seed's chime |
| 39.0 to 49.0 | Station 5. On the tape, 25 blocks land in a row with a gap at the front. Then one last block, marked "J", drops into the gap with a gold flash. Plates over the row: "header: 8", "record: 18". Stud 3 lights. Now the glass table sinks into the brass one on the shelf, which shows the ace: the copy replaces the kept game only after the record is whole. | CAP 39.2: "KEEP: 26 bytes onto the tape. It is a write to memory."; CAP 44: "The first byte goes in last. It marks the record as whole."; plates: 41 `record_header` "header: 8", 42 `record_body` "record: 18" | 25 ticks, a pause, one bell |
| 49.0 to 59.0 | Station 6. Two chips of 19 blocks each form on the two trays. Their plates: "version", "move", "your new cards", "board check". The "your new cards" group is one dark block on both: the count is zero. | CAP 49.2: "TELL: one cast for each seat, 19 bytes."; CAP 53.4: "It holds the move, that seat's own new cards, and a board check."; plates: 50.4 `cast_version` "version", 51 `cast_move` "move", 51.6 `cast_cards` "your new cards", 52.2 `cast_check` "board check" | two short runs of ticks |
| 59.0 to 68.0 | Station 7. Two more carriages come up behind on the ring, each with its own chips (other moves of the same pass). At the door, the blocks for each socket join into one bundle. Seven blocks, "applied, version 42", join the bundle for Player A. At 63.6 the bundles leave, and stud 4 lights. | CAP 59.2: "The mover's answer is 7 bytes. It joins that seat's cast."; CAP 63.2: "At the end of the pass, each socket gets one send."; plates: 60.4 `answer_blocks` "applied, version 42" | three whooshes |
| 68.0 to 76.0 | The ring from above. All seven stations in view, the three carriages going round. | camera: (0, 70, 8.5, the ring centre, 30); CAP 68.2: "The whole move ran on one thread, in memory." | the tick, then the bass enters |
| 76.0 to 80.0 | - | rest key R19: (40, 34, 6.0, the post "CPU 1", 34) | - |

MUST_SEE: `blocks` at 10; `station2` at 16; `glass_table` at 26.4; `station4` at 33; `j_block` at 45.5; `station6` at 54; `bundles` at 63.6.
Sources: F23, F94 to F101.
Notes for the builder: the block counts are exact and gate G5 counts them: 34, 19, 15 (1 + 7 + 4 + 3), 26 (8 + 18), 19, 7.
The header groups are "J" 1, format 1, length 2, checksum 4.
All of them are measured: WP0 linked the server's own writers and ran them on a one-card attack.
The groups of a cast are: format and version 5, kernel, viewer and flags 3, move 6, new cards 1 (a zero count), board check 4.
The ride from 5.0 to 63.6 is 58.6 s, and 58.6 s / 29.3 µs is 2,000,000; keep both ends if you move anything.
The 29.3 µs is the CPU of the whole server for a move at full crank, with the kernel's network work, so no caption says that a station takes a share of it.
The program writes the two casts a moment before the record and sends them after it; the scene shows the order in which they take effect.
The plate "round began at 38" is `marks["round_began"]`.

---

### S20 What happens later (15:17, 38 s) - Sonnet, P-K

**The viewer must know at the end:** what the other threads do after the answer, what a crash does, and what the server does not promise.

**Stage:** the room, at the post "CPU 1".
The flusher, the job worker, the drum, the tape, the chest "S3" seen through the door.

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 9.0 | The flusher cuts a length of tape, puts it in its satchel, walks to the drum and feeds it in. Over the drum a small hourglass, a medal and a scale appear in turn. | R19, then (30, 28, 3.6, the drum, 40) | CAP 0.2: "Later, the flusher writes the moves to SQLite: at a rated game end, after 10 minutes, or at 256 KiB for one game."; TAG 0.4: "NOW"; TITLE 0.6: "What happens later" | tape cut; drum hum |
| 9.0 to 15.0 | The job worker rolls a small film reel into the drum. | hold | CAP 9.2: "A job thread stores the replay of each finished game." | reel click |
| 15.0 to 24.0 | The lights go out; every figure and every game table on the shelf is gone. The lights come back. The tape runs backward to its start, then forward through the seed; one table after another comes back on the shelf. The last record on the tape has a gap where the "J" block belongs; a blade cuts it off. | (0, 46, 6.5, the ring centre, 32) | CAP 15.2: "After a crash, the server replays the tape through the same kernel."; CAP 19.8: "A record without its first byte was never answered. It is dropped." | silence for 0.6 s; then fast ticks |
| 24.0 to 31.0 | The tape lies still. Under the glass floor a disc turns slowly; a thin line from the tape to the disc stays dark. | (-20, 30, 5.0, the tape, 36) | CAP 24.2: "The tape is not synced to the disk on every move. A crash of the whole machine can lose the last moves." | one low note |
| 31.0 to 34.5 | Through the door, a small copy of the drum flies to the chest. | turn to the door | CAP 31.1: "Every 60 seconds, a copy goes to S3 if the data changed." | - |
| 34.5 to 38.0 | - | pull up; dip to black from 37.6 | - | - |

MUST_SEE: `flusher` at 5; `reel` at 12; `shelf` at 21; `cut_record` at 22.5; `tape` at 29; `chest` at 33.
Sources: F99, F103 to F105.

---

### S21 Where the wait is now (15:55, 28 s) - Sonnet, P-K

**The viewer must know at the end:** for a player far away the server is at most 0.3% of the wait, and every build since M10 gives that player almost the same time.

**Stage:** the floor of the finale era.
A straight road of 70 gold tiles, each 0.2 long, from the lantern "other coast" at the left to the M13 doll at the right.
At the doll end, one sliver of red glass, 0.21 of a tile wide.
Later, the 14 dolls along a ruler with a logarithmic scale from 50 ms to 20 s; plates with the name and the time.

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 8.0 | From black. The hero card runs along the road from the lantern to the doll and back; the tiles light under it. | (0, 28, 9.5, the road centre, 30) | TITLE 0.4: "Where the wait is now"; CAP 0.6: "From the other coast, a move on M13 takes 70.3 ms."; NUM1 2.8: "70.3 ms", label "median move, from the other coast" | one long accordion note |
| 8.0 to 15.0 | The camera goes to the doll end. The red sliver glows. | macro: (20, 20, 0.9, the sliver, 60) | CAP 8.2: "The server's share is at most 0.21 ms: 0.3% of the wait." | a single tick |
| 15.0 to 23.0 | The ruler rises; the 14 dolls slide to their places on it. M1 stands past the end of the ruler, on its side. | (0, 34, 12, the ruler centre, 28) | CAP 15.2: "Every build since M10 gives the far player about 70 ms. Almost all of it is distance."; plates: 16 `ruler0` "M0 72.9", 16.3 `ruler1` "M1 no move in 60 s", 16.6 `ruler2` "M2 11,107", 16.9 `ruler3` "M3 423", 17.2 `ruler4` "M4 390", 17.5 `ruler5` "M5 265", 17.8 `ruler6` "M6 158", 18.1 `ruler7` "M7 180", 18.4 `ruler8` "M8 146", 18.7 `ruler9` "M9 98", 19 `ruler10` "M10 71.7", 19.3 `ruler11` "M11 70.3", 19.6 `ruler12` "M12 70.4", 19.9 `ruler13` "M13 70.3" | fourteen notes, falling |
| 23.0 to 28.0 | The four blue dolls glow. | hold; dip to black from 27.6 | CAP 23.2: "Full crank from that coast: about 1,750 moves a second for each." | - |

MUST_SEE: `sliver` at 11; `ruler0` at 21; `ruler1` at 21; `ruler2` at 21; `ruler3` at 21; `ruler4` at 21; `ruler5` at 21; `ruler6` at 21; `ruler7` at 21; `ruler8` at 21; `ruler9` at 21; `ruler10` at 21; `ruler11` at 21; `ruler12` at 21; `ruler13` at 21.
Sources: F10 to F23 (r2 column), F40, F45.
Note: the four blue dolls stand within 2% of each other on the ruler; the builder puts their plates on four heights with leader lines.

---

### S22 One second at full load (16:23, 43 s) - Opus, P-L

**The viewer must know at the end:** how much one real second of each build holds, and that the builds with no trips are the tall ones.

**Stage:** the 14 dolls on the spiral, each on its own stack, one card a move (`kit/finale.py`).
Each doll wears its necklace.
The stacks and the swarm cast no shadow.
A plain box inside each stack, which only the shadow maps see, casts the shadow of the stack.

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 4.0 | From black. The spiral, all dolls, no stacks. | from the whole spiral (58, 32, 75, (0, 0, -5), 35) to the M13 doll | CAP 0.4: "One real second at full load. One card is one move."; TITLE 0.4: "One second at full load" | a held breath: one soft chord |
| 4.0 to 16.0 | The count: one real second in 12 s. The stacks grow; the camera rides up with M13. The swarm thins out before it reaches the numbers. | the ride (71, 17, 13, 2.3 over the stack, 35), then the pull back from 6.4; M13 stands 1.25 units left of the middle | NUM1 4: "1.000 s"; NUM2 4: "M13: 52,672 moves"; PLATE 4: "slowed 12 times"; all three hold to 17.4 | the score's accelerando of the short cut (`score.py` line 142) |
| 16.0 to 28.0 | The whole spiral. A label comes for each stack, in a column at each side: the name and the count, with a gold line to the doll. At 22.7 the beads of its trips come under each label. | hold (124, 24, 137, (0, 0, 13.2), 37) from 16.6 | CAP 16.5: "The same type of small computer ran M0 and M13: 55.5 moves a second, then 52,672."; CAP 22.4: "The beads are the trips for one move. M0 and the tall stacks have none."; plates: 17.6 `stack0` "M0 55.5", 17.72 `stack1` "M1 13.1", 17.84 `stack2` "M2 7.2", 17.96 `stack3` "M3 26.5", 18.08 `stack4` "M4 39.0", 18.2 `stack5` "M5 27.7", 18.32 `stack6` "M6 154.6", 18.44 `stack7` "M7 151.5", 18.56 `stack8` "M8 333.5", 18.68 `stack9` "M9 393.6", 18.8 `stack10` "M10 9,753", 18.92 `stack11` "M11 18,637", 19.04 `stack12` "M12 33,609", 19.16 `stack13` "M13 52,672" | the final chord rings |
| 28.0 to 37.0 | The camera moves slowly around the M13 stack. | slow orbit of 56 degrees, to (68, 19, 134, (0, 0, 13), 37) | CAP 28.2: "CPU for one move: 1,148 µs on M0, 29.3 µs on M13."; NOTE 28.2: "Full load is 96 games, or forty on Supabase. The test's own ceiling is near M9." | - |
| 37.0 to 43.0 | The camera rises to the top of the M13 stack, where the smallest doll stands. | a zoom that keeps the doll in the frame; rest key R22 (30, 12, 6.6, the doll, 37) | - | a music box phrase, slow |

Camera keys are in rig units of M13 (1 unit is 0.19 of a world unit).
MUST_SEE: `label0` to `label13` at 20 and 25; `doll 0` to `doll 13` at 25, and `doll 5` at 36, because the M11 stack covers it before the orbit.
Sources: F10 to F23, F46.
A stack holds the rounded count of cards (`story.py` `N`); its label shows the fact.
`kit/finale.py` `untangle()` sets the order and the heights of the labels: no two labels touch and no two lines cross.

---

### S23 The card lands (17:06, 22 s) - Opus, P-L

**The viewer must know at the end:** the number, the size of the machine, and the name of the game.

**Stage:** the top of the M13 stack.
The M13 doll.
Far below, at the foot of the stack, phone B lies on the floor.

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 3.0 | The M13 doll opens. The kernel seed comes up on a small lift, and above it the ace of hearts with its four studs lit. | R22: (30, 12, 6.6, the doll, 37) | - | music box |
| 3.0 to 8.0 | The ace tips over the edge and falls down beside the stack, turning; the camera falls with it. It lands face up on phone B's screen. The screen lights. The pattern of the floor goes dark. | follows the card; ends at (19, 43, 4.35, over phone B, 42) | - | air rush; card "place"; one bell |
| 8.0 to 15.0 | Phone B shows the board: the ace on the table. The place above the phone is plain black lacquer. | slow push to (16, 43, 4.25, over phone B, 42) | CENTRE 8.3: "52,672 moves a second."; CENTRE2 10.8: "On a computer with 2 CPUs, for about $3.07 a month." | the tune's last phrase |
| 15.0 to 22.0 | The scene holds; the depth of field closes on the ace. | hold | CENTRE 15.2: "foolish.cards"; CENTRE2 16.2: "Play Durak with your friends." | the last chord rings out |

MUST_SEE: `seed` at 2; `ace` at 5, 7.6; `phoneB` at 9.
Sources: F23, F43, F106.

## 8. Sound

The film has no voice.
A viewer with the sound off gets every fact from the text.
The reasons: no agent can hear a take, so a spoken track cannot be checked; and the synthetic voices of macOS `say` would lower the level of the film.
`long/story.py` also writes the captions as `OUT.srt`, so a person can record a voice later against fixed times.

The score is the Korobeiniki arrangement of `score.py`, made longer.
Reuse its instruments (`box`, `pluck`, `reed`, `bass`, `kick`, `clap`, `tamb`), its phrase engine (`phrase`), its tempo map and its room and master chain.
`long/score.py` reads the scene times from `long/story.py`.

| scenes | arrangement | tempo |
|---|---|---|
| S01 to S03 | music box alone; in S03 the barrel organ (the `reed` voice, with a 6 Hz tremolo) plays the tune | 72, then free |
| S04 | music box and bass | 84 |
| S05 | accordion and bass, heavy, with long rests during the trips | 76 |
| S06 to S08 | balalaika joins; tambourine from S07 | 88, 96, 100 |
| S09 to S11 | strings of balalaikas, a third voice, light drums | 104, 112, 112 |
| S12 to S13 | key up 2 semitones, airy: no bass in the first 12 s of S12 | 116, 124 |
| S14 to S17 | key up 3 semitones, the full band | 132, 144, 152, 160 |
| I01 | a music box and plucked strings, easy | 96 |
| S18 to S20 | half time: music box, bass, and a clockwork tick on each beat | 80 |
| S21 | one held accordion note, then 14 falling notes | free |
| S22 to S23 | the short cut's finale: a held breath, the accelerando, the last chord, a music box phrase | as `score.py` line 142 |

Each mechanism has one sound, and the same sound each time.

| event | sound | source |
|---|---|---|
| a trip (one bead) | wood click, `wood(880)` | `score.py` line 162 |
| a Realtime message | bell, `bell(1320)` | line 163 |
| KEEP done | stamp thud, `boom(.5)` cut to 0.25 s | line 165 |
| padlock | two wood clicks 40 ms apart, 440 and 330 | line 162 |
| version dial | ratchet: 5 clicks in 120 ms | line 162 |
| a refused write, a dropped push | low buzz: 110 Hz square, 0.2 s, through a 600 Hz low pass (`lp`) | new |
| a byte block | metal tick: `bell(4200, .08)` | line 163 |
| a hole in the tape | `wood(1760, .05)` | line 162 |
| the kernel seed | chime: `bell(1760)` and `bell(2640)` together | line 163 |
| a doll that appears (unpack, Lambda copy) | the pop of the short cut | `score.py`, sounds block |
| cards | the game's own samples (`sample`, line 155) | `public/audio/gen` |

Checks without ears: `check.sh` prints the integrated loudness (target -16 LUFS, by `ffmpeg -af loudnorm=print_format=summary`), the true peak (under -1 dBTP), and makes one spectrogram image for each scene.
The builder reads each spectrogram and confirms that every row of the scene's sound column is visible at its time.
Alex's ear is the last check (section 12).

## 9. Work packages

Rules for every package:
- Work only in the worktree `/Users/alex/Dev/foolish-movie3d`, on the branch `bench-movie-3d`.
  Commit often.
  Do not push unless the dispatcher says so.
- Read sections 4, 5 and 6 of this file and the section of your scenes.
- Write code at once.
  A test render is local work on this Mac: ask the dispatcher for the run slot, and only one package renders at a time.
- A scene package is done when `check.sh SCENE` passes and the package has made a contact sheet of the scene: one still each 2 s at 50% size, with the lettering pass on top.
  Look at every still.
  Fix what looks wrong, also when a gate passes.
- Every random draw goes through `kit.rng`.
  No JSON files: data is Python in `story.py` and `facts.py`.
- Mutation check every gate and every test that you add: break the code, see the red, restore.
- No em dash in any file.
  Technical text in Simplified Technical English.
  Commit messages carry no co-author line, no session link and no agent name.
- If a fact in section 5 is wrong, stop the scene, tell the dispatcher, and correct `facts.py` and this file in the same commit.

| package | model | work | needs | can run beside |
|---|---|---|---|---|
| WP0 facts and story | Opus | Read every "R" source of section 5 again and mark it V or correct it. Run the server's own encoders for the byte counts of S19. Check the note of S07. Write `long/facts.py` and `long/story.py`: scene times under the caption rule, captions, numbers, plates, hops, beads, MUST_SEE lists, the `.srt` writer. Update this file where a fact changes. | - | WP1 |
| WP1 kit | Opus | Lift `film.py` into `long/kit/` (section 6). Write `film.py` (driver), `kit.handover`, `kit.unpack`, the necklace, the hero card with studs, phones with live screens, the seed, byte blocks, job icons, figures. Write `gates.py`, `check.sh`, `render.sh`, `grade.sh` with the dips to black. Prove the lift: the short cut's frame 3000 through the kit matches the short cut. | - | WP0 |
| WP2 lettering | Sonnet | `long/hud.py` from `story.py`: the zones of section 4.4, captions, the bead rail, the time plate, the build card, running counters, the label solver's text side. | WP0 (the data shape), WP1 (`boot`, `ease`) | scene packages |
| P-A | Opus | S01, S02. | WP1 | all scene packages |
| P-B | Sonnet | S03, S04, and `kit/organ.py`. | WP1 | all |
| P-C | Opus | S05, S07, and `kit/town.py` (layout T2, the padlocks, the version dial, the queue). | WP1 | all but P-D, P-E |
| P-D | Sonnet | S06, S08, S11. | P-C | all |
| P-E | Opus | S09, S10 (the scroll, the brass table, the frames). | P-C (the town) | all |
| P-F | Opus | S12, and `kit/cloud.py` (the flats, the outline doll, the turnstile, the vault wheel). | WP1 | all but P-G |
| P-G | Sonnet | S13 (the stamp, IoT Core, the lanes, the tiles). | P-F | all |
| P-H | Opus | S14, S16, and `kit/machine.py` (layout M, the press, the posts, the glass phone). | WP1 | all but P-I |
| P-I | Sonnet | S15, S17. | P-H | all |
| P-J | Opus | S18, S19, and `kit/room.py`. | WP1 | all but S20 |
| P-K | Sonnet | S20 (needs P-J), S21 (needs only WP1). | P-J for S20 | all |
| P-L | Opus | S22, S23: the short cut's finale on the kit, the label solver, the necklaces, the fall of the ace. | WP1 | all |
| P-M | Opus | I01: the glass phones, the wheels, the list, the number, the message (`STORYBOARD_I01.md`). | WP1 | all |
| P-S sound | Sonnet | `long/score.py` (section 8), the loudness and spectrogram checks. | WP0 | all |
| I-1 | Opus | Integrate acts I to III: borders (gate G2), one look for the town across S05 to S11, bead counts against section 4.5, a contact sheet of the acts. | P-A to P-E, WP2 | I-2 |
| I-2 | Opus | Integrate acts IV to VII in the same way. | P-F to P-L, WP2 | I-1 |
| I-3 | Opus | The whole film: all gates on all scenes, the review cut (30 frames a second, half size), a sheet with one still each 5 s, a list of defects. After Alex's go: start the final render through the render runner, then `grade.sh`, then look at the final file at 24 points. | I-1, I-2, P-S | - |
| render runner | Haiku | Run `render.sh` in one background chain, scene after scene, and report one line a scene. | I-3 | - |

Order:
1. WP0 and WP1 start together.
2. WP2, P-A, P-B, P-C, P-F, P-H, P-J, P-L and P-S start when WP1 has the kit surface of section 6 in place (the surface first, the lift after).
3. P-D and P-E start when `kit/town.py` exists; P-G when `kit/cloud.py` exists; P-I when `kit/machine.py` exists; S20 when `kit/room.py` exists.
4. I-1 and I-2, then I-3.

Writing runs in parallel; renders take turns.
An agent that passes about 150k tokens of context writes a handoff file in `long/HANDOFF_<package>.md` and stops.

## 10. Gates

`check.sh [SCENE]` runs these and prints one line a gate.
Each gate has a mutation check in its own test.

| gate | checks | how |
|---|---|---|
| G1 pure frames | A frame depends only on its number. | Render 20 frames of the scene in order and the same 20 alone, at 25% size; the files must be equal. |
| G2 camera | No jump inside a scene; zero speed at each border; equal frames at each handover and continuous border. | `camcheck.py`, made per scene; PSNR of the two border frames at 25% size is 40 dB or more. |
| G3 sight | Each MUST_SEE object is in sight. | A ray from the camera to the object's centre hits it first; its screen box is 80% inside the action area. |
| G4 text | Text is readable and clear of the action. | No two text boxes overlap; all text is inside a 5% margin; no MUST_SEE box crosses an active text zone; each caption meets the time rule of section 4.4. |
| G5 facts | Screen numbers are facts. | No digit in a text string of `story.py` outside a `{F..}` reference, a date, a build name or a list in `story.ALLOW`; byte block counts equal their facts. |
| G6 randomness | One random source. | A grep for random and clock calls outside `kit/rng.py`. |
| G7 text rules | House style. | A grep for the em dash in `long/`; a grep of the captions for "not ... but", for a line with three sentences of under four words, and for a caption that ends in a question mark. |
| G8 beads | The bead counts are right. | The number of trips in each scene's hop list equals section 4.5. |

## 11. Render plan

| step | what | cost |
|---|---|---|
| stills | A contact sheet of each scene as it is built: one frame each 2 s at 50% size. | about 490 frames in all, under 15 min |
| review cut | The whole film at 30 frames a second and 50% size, both passes, with sound. | 29,550 frames, about 5 h, one night |
| final | 62,880 frames at full size: 29.3 h main and 3.5 h lettering at the measured 1.68 s and 0.20 s a frame. | 33 to 42 h, four to five nights of 8 h |

- `render.sh` takes the scenes in order, two workers, and skips a frame that exists, as the short cut's script does.
- A change in one scene costs only that scene: the longest scene (S05, 4,980 frames) is about 2.5 h.
- The chain runs as one background script, so the session that started it wakes once at the end.
- The final file is `/Users/alex/Dev/foolish-bench-history-raw/movie/bench-history-3d-long.mp4`; the frames stay outside git.

## 12. Decisions for Alex

| # | decision | recommendation |
|---|---|---|
| 1 | Frame rate: 60 frames a second costs 31 to 40 h of render on this Mac. 30 frames a second costs half. | 60, for the fast card flights and to match the short cut. The review cut comes first, so the long render runs once. |
| 2 | Voice: the film is text only. A recorded voice by Alex can be added later against the `.srt` times. | No voice now. |
| 3 | The film states weak points: M5 was not faster, M8 stalled as shipped, M12 uses a little more CPU than M11 at human pace, the journal is not synced on each move. | Keep them. They make the large numbers credible. |
| 4 | The film names Supabase, AWS Lambda, DynamoDB, API Gateway, IoT Core and CloudFront, and shows the price $3.07 a month. | Keep the names and the price; both are in the repo's own documents. |
| 5 | The end line under "foolish.cards": "Durak, with your friends." | Alex's wording wins. |
| 6 | The score and the sounds: no agent can hear them. | Alex listens to the review cut. |
| 7 | The short cut (2:46) has the wrong lines C1, C2, C3, C5, C6 and C8. | Keep it as a trailer after its text is corrected in `story.py` and `hud.py`; that needs a new lettering pass (33 min) and, for C2, a new main pass of the M10 to M12 rows. |
