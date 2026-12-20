# Storyboard: scene I01, "The same game in iMessage" (an interlude of the long cut)

This file is the plan of one new scene of the long cut.
It uses the conventions of sections 3 to 6 of `STORYBOARD.md`, and its scene entry has the form of section 7.
The scene is named I01, and its file is `long/scenes/i01_imessage.py`.
The other scenes keep their names.

## 1. Quick reference

| item | value |
|---|---|
| place | between S17 and S18, at 12:20 |
| length | 70 s (4,200 frames) |
| film length with I01 | 17:35 (1,055 s, 63,300 frames) |
| borders | a dip to black on each side |
| build | none; `k` is `None` |
| subject | the iMessage game: the message holds the whole game, and each phone plays it again with the C kernel |
| the one picture | 81 wheels on one axle, one wheel for each move, that shut like a telescope into one number of 92 digits |
| trips to our server | 0 |
| tone | lighter than the acts around it: a music box and plucked strings, no numbers race |

## 2. The place in the film

I01 stands between S17 and S18.

- S17 ends Act V on the build card of M13, which says "TRIPS 0", and then dips to black.
  I01 starts from that count: a game that makes 0 trips because it has no server of ours.
- S18 starts Act VI from black with "The server of today takes a move the same way as M13."
  That line brings the viewer back to the server without a change.
- Both borders of I01 are dips to black, so I01 changes no frame of S17 or S18.
- The kernel doll is known at this point: S09 gave it, and S16 showed it inside phone B (`phone_seed`).
  I01 can use it without a new explanation.
- Act VI is the slowest and most technical act.
  A light scene before it gives the viewer a rest after the fastest music of the film.

Places that were not chosen:

- After S10 ("The whole table in C"): the count of trips is still 2 and 1 there, and Act III must keep its pace to M7.
- After S20 (the journal runs again through the kernel): the idea is the same as a replay, but S20 to S21 is the argument about the wait, and an interlude cuts it in two.

## 3. The scene entry

### I01 The same game in iMessage (12:20, 70 s) - Opus, P-M

**The viewer must know at the end:** the iMessage game has no server of ours; a move is stored as its place in the list of next moves; the whole game is one number in a link; Apple carries the message; the other phone plays the game again with the same kernel; the message holds every hand.

**Stage:** the floor, with the air and light of S01 to S03.
Phone A at (-3.9, -2.6) and phone B at (3.9, -2.6), each with a glass back and the kernel seed inside.
At the rig origin, where each other scene has its doll, a flat gold ring lies on the floor.
An axle runs along X from (-3.2, -0.6, 0.35) to (3.2, -0.6, 0.35) and holds 81 wheels.
A closed black lacquer box stands at (0, 3.2).
Section 4 gives each prop.

| t | stage | camera | text | sound |
|---|---|---|---|---|
| 0.0 to 7.8 | From black. Both phones light. Each screen shows its own five cards face up and five backs. The gold ring on the floor is empty. The seed in each phone glows once. | (0, 16, 9.6, (0, -1.2, 0.8), 32), slow push | TITLE 0.8: "The same game in iMessage"; CAP 0.5: "An interlude: the same card game, inside iMessage."; CAP 3.8: "This version has no server of ours. Each phone holds the C kernel."; plates: 4.0 `ring0` "the place of the server: empty", 4.6 `phone_seedA` "the C kernel", 4.9 `phone_seed` "the C kernel" | score: a music box and plucked strings, at an easy pace |
| 7.8 to 19.3 | At phone A. The table on its screen shows the queen of hearts under the ace of spades. The ace of hearts (the hero card) leaves the fan and flies to a place above the axle. The seed in phone A sends up four signs, one under the other: the list. The top sign glows. Stud PLAY lights. Wheel 10 comes up on the axle under the list: it has four parts, one for each sign, and a thread joins each sign to its part. The wheel turns until the part of the top sign is under the pointer, and clicks. | (-24, 20, 3.4, (-3.3, -1.9, 0.7), 45) to 10.8; then (-10, 14, 2.4, (-2.49, -0.6, 0.75), 50) | CAP 8.0: "Player A plays the ace of hearts. It is move 10 of this game."; CAP 11.9: "The kernel lists what can happen next at the table: 4 moves."; CAP 15.8: "The code keeps only the choice: 1 of 4. A wheel holds it."; signs (stage lettering, 12.2 to 23.2): "Player A: the ace of hearts", "Player A: the ace of clubs", "Player B takes the cards", "the round ends"; plates: 16.4 `wheel10` "move 10: choice 1 of 4", 17.0 `pointer` "the choice" | card "play" sample; four soft ticks for the signs; one metal click for the wheel |
| 19.3 to 23.5 | Close on wheel 10. Its four parts differ in width: 2, 1, 2 and 3 notches of 8. The parts light one at a time in the order of the list, and the first part stays gold. The hero card and the list go away with the caption. | (-6, 10, 1.3, (-2.49, -0.6, 0.38), 70) | CAP 19.5: "A likely move gets a wider part of the wheel and costs less room." | four ticks, the pitch follows the width |
| 23.5 to 28.0 | The camera moves back and up. The other 80 wheels come up on the axle from wheel 1 to wheel 81, one after the other, each with its gold part under the pointer. At the head of the axle, before wheel 1, a short group of thin dark discs stands. | pull to (0, 26, 8.6, (0, -0.8, 0.5), 32) by 25.6 | CAP 23.7: "Each move of the game has a wheel. This game has 81."; plates: 24.2 `wheel9` "move 9: choice 1 of 3", 24.8 `wheel11` "move 11: choice 2 of 3", 26.0 `deal_discs` "the cards of each hand" | 80 quick ticks that rise, as a run on the music box |
| 28.0 to 37.5 | The fold. Wheel 81 slides into wheel 80, both slide into wheel 79, and so on to wheel 1 and the dark discs: the row shuts like a telescope toward phone A in 2.6 s. Where it ends, 38 brass blocks stand in a row, and a brass tape with 92 digits lies in front of them. The camera travels along the tape. | follows the closing end from x 3.2 to x -2.9; then (-14, 18, 3.6, (-2.9, -0.9, 0.4), 42); travel along the tape 31.0 to 34.0 | CAP 28.2: "The wheels fold into one number of 92 digits. It is 38 bytes."; CAP 32.1: "The 81 moves take 136 bits. The cards of each hand take most of the rest."; NUM1 29.0: "38 bytes", label "the whole game: 81 moves"; NUM2 32.6: "1.7 bits", label "a move, on average"; plates: 30.6 `tape` "one number", 31.2 `blocks` "the same number: 38 bytes" | a fast run of ticks that ends in one chime |
| 37.5 to 41.6 | Two more groups of brass blocks slide in from phone A and stand before the 38: the deck seed, and the names with the header. A cream paper ribbon with letters comes out of the row. The row and the ribbon go into a cream speech bubble, a rounded slab with a tail. | (-16, 20, 3.8, (-3.1, -1.3, 0.6), 40) | CAP 37.7: "With the deck seed and the names, the link has 196 letters."; plates: 38.2 `blocks_seed` "the deck seed", 38.8 `blocks_names` "names and header", 39.6 `ribbon` "the link" | metal clinks; paper |
| 41.6 to 46.6 | The bubble rises from phone A, flies to the black box and goes in. The box stays closed. The bubble comes out on the other side and comes down at phone B. No thread, no bead, and the gold ring stays empty. | (0, 24, 10.2, (0, 0.2, 1.0), 30), elevation 24 while the bubble flies | CAP 41.8: "Apple carries the message. Trips to our server: 0."; plates: 42.6 `carrier` "Apple carries the message" | air; one low soft note when the box takes the bubble; card "place" at phone B |
| 46.6 to 55.6 | At phone B. The bubble opens and the 38 blocks stand at the seed. The axle comes out of the blocks, and the wheels come back in the order 1, 2, 3. For each wheel the seed puts one small card on a brass table in front of phone B, and the table glows gold: the 8 of hearts, the 8 of clubs, the jack of spades. Then the other 78 wheels run out fast and the cards go to the table and off it as a stream. | (20, 22, 3.6, (3.3, -1.8, 0.7), 42) | CAP 46.8: "Phone B holds the same kernel. It plays all 81 moves again."; CAP 50.6: "A move against the rules stops the replay."; plates: 47.4 `table` "the game, played again" | three card "deal" samples at an even pace, then a fast roll of them |
| 55.6 to 63.2 | Both phones, at rest. The wheels and the table go away. Phone A's screen shows its own cards face up and backs for Player B; phone B's screen shows the opposite. Inside each phone, behind the glass, both hands stand as small cards, all face up, beside the seed. | (0, 16, 9.6, (0, -1.2, 0.8), 32); push on phone B at 59.4: (16, 14, 3.0, (3.6, -2.4, 0.6), 45) | CAP 55.8: "Each message holds every hand and the order of the deck."; CAP 59.4: "A changed app could read them. This is a game for friends."; plates: 56.4 `hands_in_b` "in the message: both hands" | the music box alone |
| 63.2 to 68.0 | Rest. The build card. | stage left: (10, 32, 10.5, (2.4, 0.2, 0.6), 30) | CARD: "iMessage / CHECK no one: friends in one chat / PLAY the C kernel, in each phone / KEEP the message holds the game / TELL Apple carries the message / TRIPS 0 to our server" | four notes |
| 68.0 to 70.0 | - | hold; dip to black from 69.6 | - | the music box ends its phrase |

MUST_SEE: `ring0` at 5; `ace` at 9.5; `list` at 13.5; `wheel10` at 17, 21; `axle` at 26.5; `tape` at 31, 33; `blocks` at 35.5; `bubble` at 40.4; `carrier` at 44; `phone_seed` at 48; `table` at 49.5, 52; `screenA` at 57; `screenB` at 58; `hands_in_b` at 61.
Studs of the hero card: PLAY at 13.4; the other three stay dark, and the card leaves at 23.2.
Sources: F110 to F121 (section 6).

## 4. Stage and props

### 4.1 Things of the kit that I01 uses again

| thing | kit call | use in I01 |
|---|---|---|
| floor, air, light | `kit.stage(t, ...)` with the air of S01 to S03 | the stage; the doll of the scene is not shown |
| phones A and B with live screens | `kit.phone("A")`, `kit.phone("B")`, `.show(own, other, table, glow)` | at the places of S01 |
| the hero card and its studs | `kit.hero()`, `kit.studs(t)` | the ace of hearts of move 10 |
| the kernel seed | `kit.seed()` | one in each phone, behind the glass back |
| the glass back of a phone | `kit.glass()`, the thin glass material; the phone with a glass back of `kit/room.py` 396 is the model | both phones |
| byte blocks, one block a byte | `kit.blocks(key, n)` | `blocks` 38, `blocks_seed` 32, `blocks_names` 52 |
| small cards | `kit.card("8H")`, `kit.swarm(key, n)` | the three slow cards, the stream of 78, the two hands inside the phones |
| the brass game table | `table_parts` of `kit/room.py` 251, the table of S15, S18 and S19 | in front of phone B, with the name `table` |
| stage lettering | `kit.label(s)` | the four signs, the digits on the tape, the letters on the ribbon |
| the build card | `Card` of `story.py` | with the name "iMessage" |

### 4.2 New props (all from simple parts)

| name | parts | notes |
|---|---|---|
| `ring0` | one gold torus, major radius 0.57, minor 0.015, flat on the floor at the origin | 0.57 is the foot radius of the doll |
| `axle` | one gold cylinder, radius 0.012, along X | the parent of the wheels; the MUST_SEE target of the row |
| `wheel1` to `wheel81` | each a cylinder of radius 0.16 and thickness 0.06 on the axle, pitch 0.079, with `total` segments around it | Table 7.1 gives `total`, `start` and `weight` of each wheel. Segments `start` to `start + weight - 1` are gold; the others are brass, in two shades that change at each part only on wheels 9, 10 and 11. |
| `pointer` | one small gold wedge above the axle at wheel 10; in the wide shot a thin gold rail above the whole axle | the gold part of each wheel stands under it |
| `list` | four labels on dark plates, 0.11 high, at x -2.49, z 0.95 to 1.40, and four gold threads (curves) to the parts of wheel 10 | the order from the top is the order of the menu |
| `deal_discs` | 12 thin dark discs on the axle before wheel 1 | they stand for the header and the dealt cards; they fold with the wheels |
| `tape` | a brass strip 6.4 x 0.12 with the 92 digits as one label | the digits are fact F113.number |
| `ribbon` | a cream strip with the first 40 letters of the link as a label; the rest is inside the bubble | fact F116.text |
| `bubble` | a cream box 0.9 x 0.5 x 0.08 with round edges and a small wedge as its tail | plain cream and gold; it copies no interface |
| `carrier` | a black lacquer box 1.6 x 1.0 x 1.2 with a slot on each side, never open | no logo, no parts inside |
| `hands_in_a`, `hands_in_b` | 2 x 5 small cards behind the glass, face up | the hands before move 10 (section 7.3) |

The fold needs no new mesh: each wheel moves along the axle to the place of wheel 1 and scales to zero there, and the blocks grow at that place.

## 5. Borders

- **S17 to I01:** a dip to black.
  S17 stays as it is: its camera holds `LEFT`, and it dips from 33.6.
  I01 starts in black (`BLACK`) and comes up in 0.4 s on its first key, (0, 16, 9.6, (0, -1.2, 0.8), 32), with zero speed.
  No object of S17 is on the stage of I01: no doll, no layout M, no necklace.
  The things that enter with the first frame are the floor, both phones, the ring and the box.
- **I01 to S18:** a dip to black.
  I01 holds the stage left key from 64.6 to 70.0 and dips from 69.6 (`BLACK`).
  S18 stays as it is and starts from black on (0, 62, 15, (0, 0, 0), 30).
  No object of I01 is on the stage of S18.
- `kit/borders.py` prints no pair for I01, because S17 and I01 both end on black. Gate G2 then checks only the camera inside I01.
- `kit/join.py` and `grade.sh` take the dips from `story.py`: two dips more than before, none removed.

## 6. Facts

All values come from the real kernel at commit `291e9f5f4` of `/Users/alex/Dev/foolish`.
The tool is `/private/tmp/claude-501/s/660857330030/scratchpad/imsg/` (`build.sh`, `run.sh`, `imsg_facts.c`).
It plays one game and prints the numbers: two seats, the bot `robusta` on both, the deal seed number 1 of the generator in `shared/c/rng.h` (seed bytes `515c9d0c...98636658`).
It calls `replay_encode_v6_from_game`, `replay_decode`, `msg_seal`, `msg_encode`, `msg_decode`, `msg_replay` and `b32_encode` of the kernel.
For the menu of each move it compiles a copy of `replay.c` with one added call after `coder_code` in `run_replay_v6`; a second program with the unchanged `replay.c` gives the same code, byte for byte.
The scratchpad can go away: section 8 asks for a place in the repository for the tool.

| fact | value | on screen | source |
|---|---|---|---|
| F110 | no server | "no server of ours" | `foolish/c/src/msg_wire.h` 1-5: the URL of the message holds the whole game, "there is no server and no authority" |
| F111.moves | 81 | "81" | the tool: coded moves (atoms). The kernel applied 104 actions; a "done" that a later action replaces is no atom, and the "done" that ends a round is one atom (`replay.c` 1063-1075). |
| F111.kinds | 34 attacks, 28 covers, 3 passes, 10 pickups, 6 round ends | not shown | the tool |
| F112.move | 10 | "move 10" | the tool: the tenth coded move is seat 0, attack, the ace of hearts |
| F112.choice | 1 of 4 | "1 of 4", "4 moves" | the tool; the menu is in section 7.2. Its order is fixed: `replay.c` 777-781, `build_top_menu` 789. |
| F112.share | 2 of 8 notches | wheel 10 | the tool; weights `replay.c` 282-291, 294-297 |
| F112.m9, F112.m11 | 1 of 3, 2 of 3 | plates | the tool |
| F113.digits | 92 | "92 digits" | the tool |
| F113.bytes | 38 | "38 bytes" | the tool; 304 bits |
| F113.number | 16498595234752118471352967268265981145904526208321293387353103346548221478979313202714631708 | the tape | the tool. The number modulo 16 is 12, the format version: `replay.c` 1567, `replay.h` 145. |
| F113.letters | 61 | not shown | the tool: `QGLMV2K77VFNWRHBJWQE4T5UYHVLKPNMD6HCJ6K4QR4BNCIMBYQ7UJYEP7PBY` |
| F114.bits | 136 | "136 bits" | the tool: 135.9, the sum of log2(total / weight) of the 81 moves |
| F114.each | 1.7 | "1.7 bits" | 135.9 / 81 = 1.68 |
| F115 | one number | "one number" | `replay.h` 1-4: "ONE mixed-radix rANS integer over the legal-move menus"; the coder is `replay.c` 170-172, 222-250; `coder_finish` 270-277 folds from the last choice to the first |
| F116.letters | 196 | "196 letters" | the tool: the last message is 122 bytes. 62 header bytes with the 32 seed bytes in them, 20 for the names "Player A" and "Player B", 2 for the count, 38 for the code. The link has 221 characters. |
| F116.first | 151 letters | not shown | the tool: the message after the first action is 94 bytes |
| F116.text | section 7.4 | the ribbon | the tool. Form of the link: `foolish/sdk/swift/MessageEnvelope.swift` 169-173; it goes into the message at `foolish/ios/FoolishMessages/MessageComposer.swift` 26; the last message of a game has the same form (`MessagesViewController.swift` 1274-1288). Letters: `shared/c/b32.h` 1-9. |
| F117 | 0 trips | "Trips to our server: 0." | F110. The folders `foolish/ios/FoolishMessages` and `foolish/ios/FoolishKit` hold no `URLSession`, `URLRequest`, `NWConnection` or `NetClient`. |
| F118 | replay checks each move | "A move against the rules stops the replay." | `msg_wire.h` 77-92: `msg_replay` deals again from the seed and applies each action through the public kernel handlers; 392 and 587: `MSG_ECHAIN` on the first action that the kernel refuses. The tool: 104 of 104 messages of the game decode and replay. |
| F119 | the message holds every hand | "every hand and the order of the deck" | `replay.h` 24-29: the code holds the identity of each card at the moment it is dealt or drawn; `msg_wire.h` 33 and 62-75: the 32 seed bytes give the true deck. The envelope is plain bytes: `msg_wire.c` `msg_decode`. |
| F120 | no check of the sender | "CHECK no one" | `foolish/docs/IMESSAGE_GAME_DESIGN.md` 315-363: no accounts; a payload with a move for another seat is "accepted for casual play"; 970. The fair deal is not built: `msg_wire.c` 94-98; design 896-898, "OFF in v1 (friends)". |
| F121 | the same kernel in the phone | "Each phone holds the C kernel." | F107 (`foolish/c/Makefile` 451, 596); `msg_wire.h` 9-11 |

Each seat sees only its own cards in the app: `foolish/sdk/swift/MaskedView.swift` 24-39 (the kernel makes the view of one viewer); F109.

### 6.1 What the picture makes simple

- A wheel shows one coded move. The code also holds a header, the two dealt hands and each drawn card. The dark discs stand for the header and the deal; the drawn cards have no object. Caption 9 says that the cards take most of the rest: of 304 bits, about 136 are moves, about 23 are header, and the dealt and drawn cards are about 119 (40 for the two hands as combinations, `replay.c` 1416; about 79 for 23 draws). The 119 is an estimate (status D).
- A move with two or more cards also codes a short second menu (`replay.c` 926-956). The wheel shows only the first menu.
- The list of move 10 holds moves of both seats: two attacks of Player A, the pickup of Player B, and the end of the round. That is why the caption says "what can happen next at the table" and not "Player A's legal moves".
- The codec's menu is wider than the rules in some states (`replay.c` 780). The kernel handlers, not the menu, refuse a move against the rules (F118). No caption says that the code cannot hold a bad move.
- "A changed app could read them" is a conclusion from F119 and F120, not a line of the code.
- The messages of the film's game use the names "Player A" and "Player B", game id `0x0123456789abcdef` and no send clock. A real message with other names has another length.

## 7. Real data for the builder

### 7.1 The 81 wheels

`choice` of `of` is the place in the menu. `weight`, `total` and `start` are in notches: the wheel has `total` segments, and the gold part starts at segment `start` and is `weight` wide.

| move | choice | of | weight | total | start | kind | card |
|---|---|---|---|---|---|---|---|
| 1 | 1 | 6 | 2 | 7 | 0 | attack | 8 of hearts |
| 2 | 2 | 4 | 16 | 25 | 6 | pass | 8 of clubs |
| 3 | 5 | 8 | 6 | 23 | 11 | cover | jack of spades |
| 4 | 1 | 5 | 6 | 13 | 0 | cover | king of hearts |
| 5 | 2 | 3 | 2 | 7 | 2 | attack | king of diamonds |
| 6 | 1 | 3 | 6 | 9 | 0 | cover | queen of spades |
| 7 | 2 | 2 | 3 | 5 | 2 | round end | - |
| 8 | 4 | 6 | 1 | 7 | 4 | attack | queen of hearts |
| 9 | 1 | 3 | 6 | 9 | 0 | cover | ace of spades |
| 10 | 1 | 4 | 2 | 8 | 0 | attack | ace of hearts |
| 11 | 2 | 3 | 2 | 5 | 2 | pickup | - |
| 12 | 1 | 6 | 2 | 7 | 0 | attack | 6 of diamonds |
| 13 | 2 | 6 | 3 | 29 | 6 | cover | 10 of diamonds |
| 14 | 1 | 3 | 2 | 7 | 0 | attack | 10 of hearts |
| 15 | 1 | 5 | 6 | 13 | 0 | cover | queen of hearts |
| 16 | 1 | 3 | 2 | 7 | 0 | attack | queen of clubs |
| 17 | 2 | 4 | 3 | 12 | 6 | cover | ace of spades |
| 18 | 3 | 3 | 3 | 7 | 4 | round end | - |
| 19 | 3 | 6 | 1 | 7 | 3 | attack | 9 of hearts |
| 20 | 2 | 5 | 16 | 27 | 6 | pass | 9 of spades |
| 21 | 1 | 4 | 6 | 25 | 0 | cover | ace of hearts |
| 22 | 2 | 3 | 2 | 5 | 2 | pickup | - |
| 23 | 3 | 6 | 1 | 7 | 3 | attack | 10 of clubs |
| 24 | 1 | 4 | 6 | 12 | 0 | cover | king of clubs |
| 25 | 2 | 2 | 3 | 5 | 2 | round end | - |
| 26 | 5 | 6 | 1 | 7 | 5 | attack | ace of hearts |
| 27 | 2 | 4 | 16 | 25 | 6 | pass | ace of clubs |
| 28 | 1 | 4 | 6 | 15 | 0 | cover | 9 of spades |
| 29 | 1 | 2 | 2 | 3 | 0 | pickup | - |
| 30 | 5 | 6 | 1 | 7 | 5 | attack | jack of diamonds |
| 31 | 2 | 4 | 6 | 11 | 2 | cover | 9 of spades |
| 32 | 2 | 4 | 1 | 8 | 2 | attack | jack of hearts |
| 33 | 1 | 4 | 2 | 11 | 0 | attack | 9 of diamonds |
| 34 | 1 | 3 | 6 | 9 | 0 | cover | ace of hearts |
| 35 | 1 | 2 | 2 | 3 | 0 | pickup | - |
| 36 | 2 | 6 | 1 | 7 | 2 | attack | 7 of diamonds |
| 37 | 2 | 7 | 6 | 16 | 2 | cover | 8 of diamonds |
| 38 | 2 | 4 | 1 | 8 | 2 | attack | 8 of spades |
| 39 | 2 | 4 | 6 | 11 | 2 | cover | 9 of spades |
| 40 | 1 | 3 | 2 | 7 | 0 | attack | 7 of clubs |
| 41 | 2 | 4 | 3 | 12 | 6 | cover | ace of clubs |
| 42 | 2 | 2 | 3 | 5 | 2 | round end | - |
| 43 | 3 | 7 | 1 | 8 | 3 | attack | 9 of clubs |
| 44 | 1 | 7 | 6 | 16 | 0 | cover | jack of clubs |
| 45 | 5 | 6 | 1 | 10 | 6 | attack | jack of diamonds |
| 46 | 1 | 13 | 6 | 36 | 0 | cover | queen of diamonds |
| 47 | 2 | 8 | 3 | 24 | 6 | cover | king of spades |
| 48 | 2 | 5 | 3 | 14 | 6 | cover | 7 of spades |
| 49 | 2 | 3 | 2 | 7 | 2 | attack | 9 of hearts |
| 50 | 1 | 2 | 2 | 3 | 0 | pickup | - |
| 51 | 2 | 5 | 1 | 6 | 2 | attack | 6 of clubs |
| 52 | 2 | 8 | 3 | 17 | 6 | cover | jack of clubs |
| 53 | 2 | 4 | 2 | 8 | 2 | attack | 6 of hearts |
| 54 | 1 | 8 | 6 | 17 | 0 | cover | 7 of hearts |
| 55 | 2 | 3 | 2 | 7 | 2 | attack | 6 of spades |
| 56 | 2 | 4 | 3 | 12 | 6 | cover | king of spades |
| 57 | 2 | 2 | 3 | 5 | 2 | round end | - |
| 58 | 2 | 8 | 1 | 9 | 2 | attack | 9 of clubs |
| 59 | 2 | 5 | 1 | 12 | 2 | attack | 9 of diamonds |
| 60 | 1 | 4 | 6 | 15 | 0 | cover | 10 of spades |
| 61 | 1 | 2 | 2 | 3 | 0 | pickup | - |
| 62 | 3 | 6 | 1 | 7 | 3 | attack | jack of diamonds |
| 63 | 1 | 4 | 2 | 11 | 0 | attack | jack of hearts |
| 64 | 1 | 5 | 6 | 18 | 0 | cover | 10 of spades |
| 65 | 1 | 3 | 6 | 9 | 0 | cover | ace of hearts |
| 66 | 1 | 3 | 2 | 7 | 0 | attack | ace of diamonds |
| 67 | 1 | 2 | 2 | 3 | 0 | pickup | - |
| 68 | 3 | 3 | 1 | 4 | 3 | attack | 7 of spades |
| 69 | 1 | 3 | 6 | 9 | 0 | cover | 10 of spades |
| 70 | 2 | 2 | 3 | 5 | 2 | round end | - |
| 71 | 2 | 6 | 1 | 7 | 2 | attack | 9 of diamonds |
| 72 | 1 | 5 | 6 | 27 | 0 | cover | queen of diamonds |
| 73 | 2 | 3 | 2 | 7 | 2 | attack | 9 of clubs |
| 74 | 1 | 2 | 2 | 3 | 0 | pickup | - |
| 75 | 2 | 4 | 1 | 5 | 2 | attack | jack of diamonds |
| 76 | 1 | 4 | 6 | 11 | 0 | cover | queen of diamonds |
| 77 | 2 | 3 | 2 | 7 | 2 | attack | jack of hearts |
| 78 | 1 | 2 | 2 | 3 | 0 | pickup | - |
| 79 | 1 | 2 | 2 | 3 | 0 | attack | ace of hearts |
| 80 | 1 | 3 | 2 | 5 | 0 | pickup | - |
| 81 | 1 | 1 | 2 | 2 | 0 | attack | ace of diamonds |

### 7.2 The menus of the close shot

| move | part 1 | part 2 | part 3 | part 4 |
|---|---|---|---|---|
| 9 | Player B covers with the ace of spades, 6 notches (chosen) | Player B takes the cards, 2 | Player A says "done", 1 | - |
| 10 | Player A: the ace of hearts, 2 notches (chosen) | Player A: the ace of clubs, 1 | Player B takes the cards, 2 | the round ends, 3 |
| 11 | Player A: the ace of clubs, 2 notches | Player B takes the cards, 2 (chosen) | Player A says "done", 1 | - |

### 7.3 The table before move 10

- Trump: the 6 of spades.
- On the table: the queen of hearts, covered by the ace of spades.
- Player A (seat 0): ace of hearts, jack of diamonds, 10 of hearts, ace of clubs, 6 of diamonds.
- Player B (seat 1): 6 of clubs, 9 of clubs, 10 of diamonds, 8 of diamonds, king of clubs.
- Stock: 17 cards.
- Moves 1 to 3, for the replay at phone B: Player A plays the 8 of hearts; Player B passes it on with the 8 of clubs; Player A covers with the jack of spades.
- Player A is the fool of this game.

### 7.4 The link of the last message

`https://foolish.cards/m/164CQAA7PZWVYSZ2FEMAVCAABAIARAAAAAAAAAAAAABIVZHIM3JUM6PNYDKXONNU23MLKLVRBDALLZDZATANMRTMYMNTFQAAAAABAACCQNRQXSZLSEBAQCCCQNRQXSZLSEBBFCAEBS3FOSX75JLNUJYKNUBHE7NGB5K2T3LA7RYSPSXEEPALISDAOEH5COBD73YOA`

The ribbon shows `foolish.cards/m/1` and the first 40 letters.

## 8. Gates, waivers, and what the other files need

### 8.1 Gates

| gate | I01 |
|---|---|
| G1 | The fold and the stream of 78 cards are functions of `t` alone. The swarm calls `set()` in each frame that shows it. |
| G2 | No pair at the borders (both are black). Inside the scene there is no hard cut: `CUTS = []`. |
| G3 | The MUST_SEE list of section 3. The target of the row of wheels is `axle`. |
| G4 | Watch three places: the four signs against the plate of `wheel10` (16.4 to 23.2), the tape against the plate of `blocks` (31.2 on), and NUM1 and NUM2 against the plates at the right edge. Move the plate first. No waiver is planned. |
| G5 | Each digit is a fact of section 6. The digits of the tape and the letters of the ribbon are stage labels: they come from F113.number and F116.text. |
| G6 | No random draw is necessary. The order of the stream of 78 cards is the order of Table 7.1. |
| G7 | House style: the captions were checked against section 4.4 and 4.11 (60 characters a line, the reading rule, no em dash). |
| G8 | The scene has no trip: `hops` is empty and no bead moves. |

Rule "nothing unexplained on screen": each thing that enters has a plate, a sign or a caption at that moment (the table of section 3).
The hero card has one lit stud and three dark ones for 9.8 s; if a reviewer asks about the dark studs, use a small ace of hearts without studs.

### 8.2 `long/story.py`

- Add the row between S17 and S18: `new("I01", "The same game in iMessage", 70, None, BLACK, BLACK, 5)` with the rows `open` 0.0, `list` 7.8, `share` 19.3, `row` 23.5, `fold` 28.0, `link` 37.5, `carry` 41.6, `replay` 46.6, `hands` 55.6, `card` 63.2, `hold` 68.0 to 70.0.
- `check()` line 1413 wants the ids S01 to S23 in order. Compare with an explicit list of ids instead.
- `build_card()` reads `facts.TRIPS[self.k]` and `facts.NAMES[self.k]`. I01 has no build: make the `Card` with the name "iMessage" and the five lines of section 3. The longest wrapped line must fit `CARD_LINE` (22).
- No `head()`: I01 has no TAG and no DATE. The TITLE is a plain `s.text("TITLE", 0.8, 69.6, s.title)`.
- `OBJECTS`: add `ring0`, `phone_seedA`, `axle`, `wheel9`, `wheel10`, `wheel11`, `pointer`, `list`, `deal_discs`, `tape`, `blocks_seed`, `blocks_names`, `ribbon`, `bubble`, `carrier`, `hands_in_b`.
- `s.studs = {"PLAY": 13.4}`; no `hero` window, no `slowed()` plate, no rail.
- Sounds: use the names that `score.py` knows for a tick, a chime, air, card "place" and card "deal".

### 8.3 `long/facts.py`

- Add F110 to F121 with the sources of section 6. F114.each has one decimal place. F113.number and F116.text are strings.
- `BLOCKS`: `code` 38, `seed` 32, `names` 52, with their facts in `BLOCK_FACTS`.
- Add Table 7.1 as a constant (`I01_WHEELS`), and the menus of section 7.2.
- The film total in each place that states it: 17:35, 1,055 s, 63,300 frames.

### 8.4 `long/score.py`

- `LEV["I01"]`: a music box and plucked strings, for example `dict(box=.75, strum=.22, bass=.35, tamb=.2)`.
- `BEDS`: one stretch `("I01", "I01", 0, .035)` between `("S14", "S17", ...)` and `("S18", "S20", ...)`.
- `sections()`: one `group` for I01 at about 96 beats a minute, key 0, phrases A and B, after the group of Act V. The group of Act V ends at `E("S17")` and that of Act VI starts at `T("S18", .6)`; both follow the new times without a change.
- `REL`: `I01=-4`.

### 8.5 Other files

- `long/README.md`: say that a scene id can be a name outside S01 to S23, that `film.py` finds the file `scenes/i01_*.py` from the id in lower case, and that `SCENES="I01"` renders it.
- `STORYBOARD.md`: section 1 (length, frames, scenes 24, render estimate: 4,200 frames more, about 2.0 h main and 0.25 h lettering at the measured rate), 2.1 and 2.2 (I01 at 12:20; S18 to S23 start 70 s later), 4.9 (the dips S17 to I01 and I01 to S18 replace S17 to S18), 4.12 (two rows: "a move in a replay code: a wheel with one part for each next move" and "the replay code: the wheels shut into one number"), 8 (sound), 9 (a package P-M for I01, Opus), 11.
- `long/tests/previz_scene.py` line 15 compares the id with `"S21"` as text to choose a doll. I01 has no doll: give it its own case.
- `long/hudplan.py`: `has_rail` is false for `k is None`, so I01 has no rail. Check that the build card works with `k is None`.
- `kit.stage`: I01 needs the stage without the doll of the scene and without the spiral in front. If `stage` has no option for that, the scene hides them.
- The tool of section 6: move it to `long/tools/imsg_facts/` (C and one shell script), so that the facts can be made again after the scratchpad is gone.
- S17 and S18: no change.

## 9. Decisions for Alex

1. **The line on trust.** Captions 14 and 15 say that each message holds every hand and that a changed app could read them. This is true by the code. The scene can also say only caption 14, or none of the two; then the build card line "CHECK no one: friends in one chat" must go too, or the film is silent where it is exact for each server.
2. **"81 moves" against 104 actions.** The kernel applied 104 actions; the code holds 81 choices, because most "done" declarations need no place. The film says "81 moves".
3. **The game.** The game is a bot game from deal seed number 1. Its tenth move is, by the real data, Player A's ace of hearts, the hero card of the film. A game that two people played in iMessage can replace it: the tool needs only its link.
4. **The word "iMessage" and the black box.** The scene uses the word as text and shows Apple only as a closed black box with the plate "Apple carries the message".
5. **Length.** 70 s. A cut to 58 s is possible: remove the row `share` (the width of the parts) and caption 13.
6. **The place.** After S17 the film goes from 16:25 to 17:35.
