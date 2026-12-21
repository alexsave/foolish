# Storyboard: scene I01, "The same game in iMessage" (an interlude of the long cut)

This file is the plan of one new scene of the long cut.
It uses the conventions of sections 3 to 6 of `STORYBOARD.md`, and its scene entry has the form of section 7.
The scene is named I01, and its file is `long/scenes/i01_imessage.py`.
The other scenes keep their names.

## 1. Quick reference

| item | value |
|---|---|
| place | between S17 and S18, at 12:20 |
| length | 63 s (3,780 frames) |
| film length with I01 | 17:28 (1,048 s, 62,880 frames) |
| borders | a dip to black on each side |
| build | none; `k` is `None` |
| subject | the iMessage game: the message holds the whole game, and each phone plays it again with the C kernel |
| the one picture | 81 wheels on one axle, one wheel for each move; all choices stand in one gold line; the row shuts like a telescope into one drum, and the drum prints one number of 92 digits |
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

`long/story.py` owns the times and the words; this table gives the pictures.

### I01 The same game in iMessage (12:20, 63 s) - Opus, P-M

**The viewer must know at the end:** the iMessage game has no server of ours; a move is stored as its place in the list of next moves; the whole game is one number in a link; Apple carries the message; the kernel in the other phone plays the game again and reaches the same board.

Alex cut two captions and their row (20 December): the film says nothing on what else a message holds.
The fold caption gives only the share of the moves, and the dark discs before wheel 1 and the plates "the deck seed" and "the cards of each hand" are gone with it.

| t | stage | text |
|---|---|---|
| 0.0 to 7.8 | Two glass phones, as the one of S16: a board hangs in each, and the kernel stands in it. A gold ring lies on the floor where the server stands in the other scenes. | "An interlude: the same card game, inside iMessage."; "This version has no server of ours. Each phone holds the C kernel."; signs "no server here", "the C kernel" at each phone |
| 7.8 to 19.3 | The ace of hearts leaves the hand of Player A and waits. The kernel sends up a list of four signs, each with a colour. The first sign glows and the ace lands. A wheel comes up beside the list with its face to the viewer: four parts in the colours of the signs, and a thread from each sign to its part. It turns until the gold part is under the pointer. | "Player A picks the ace of hearts. It is move 10 of this game."; "The kernel lists what can happen next at the table: 4 moves."; "The code keeps only the choice: 1 of 4. A wheel holds it."; sign "move 10: choice 1 of 4" |
| 19.3 to 23.5 | Each part moves out in the order of the list, with its sign: 2, 1, 2 and 3 notches of 8. | "The kernel gives a likely move a wider part of the wheel." |
| 23.5 to 28.0 | The wheel goes to its place on an axle. The other 80 come up from 1 to 81, and then each turns to its choice, so that the gold parts make one line. The camera rests. | "Each move of the game has a wheel. This game has 81."; sign "gold rim: the move that was played" |
| 28.0 to 37.5 | The same shot. The row shuts from wheel 81 to wheel 1 into one drum. The drum goes back along the axle, and the number stands behind it on a brass strip, in two lines of 46 digits. 38 brass blocks fall in a row in front. | "The wheels fold into one number of 92 digits. It is 38 bytes."; "The 81 moves take 136 of its 304 bits."; NUM1 "38 bytes", "the whole game: 81 moves"; NUM2 "1.7 bits", "a move, on average" |
| 37.5 to 41.6 | 84 more blocks for the header and the names. All blocks go into a cream speech bubble with the whole link on it. | "With a header and the names, the link has 196 letters."; signs "header and names", "the link" |
| 41.6 to 47.0 | The bubble goes over phone A, through a closed black box and to phone B. The ring on the floor stays empty. | "Apple carries the message. Trips to our server: 0."; signs "Apple", "no server here" |
| 47.0 to 57.0 | The row opens again in front of phone B. A ring of light goes from wheel to wheel, and the board in phone B shows the real board after each move, fast at first and then slower to the last one. The two phones then come together, and their boards hold the same cards. | "Phone B holds the same kernel. It plays all 81 moves again."; NUM1 counts to "81 moves"; "The kernel checks each move against the rules."; "Now both phones show the same board." |
| 57.0 to 63.0 | Both phones at rest on the left half. | CARD "iMessage": CHECK no accounts: friends in one chat; PLAY the C kernel, in each phone; KEEP the message holds the game; TELL Apple carries the message; TRIPS 0 to our server |

## 4. Stage and props

All props are in `long/scenes/i01_imessage.py`.

- The glass phones use the measures of S16 at 1.25 times the size.
- A wheel has radius 0.30, thickness 0.052 and one raised notch for each unit of `total` in table 7.1. The gold part starts at notch `start` and is `weight` wide.
- The wheel of move 10 is first 2.2 times as large, with its face to the viewer, and then takes its place as wheel 10.
- In the shut row each wheel is a thin slice, so the drum holds all 81.
- The boards of the replay are real: `long/game_i01.py` holds the board after each coded move.
- The signs are `machine.Signs`: they keep their size on the screen and go with their caption.

## 5. Borders

Both borders are a dip to black.
No object of S17 or S18 is on the stage of I01, and S17 and S18 do not change.
`kit/borders.py` prints no pair for I01.

## 6. Facts

All values come from the real kernel at commit `291e9f5f4` of `/Users/alex/Dev/foolish`.
The tool is `long/tools/imsg_facts/` (`run.sh`, `imsg_facts.c`).
It plays one game and prints the numbers: two seats, the bot `robusta` on both, the deal seed number 1 of the generator in `shared/c/rng.h` (seed bytes `515c9d0c...98636658`).
It calls `replay_encode_v6_from_game`, `replay_decode`, `msg_seal`, `msg_encode`, `msg_decode`, `msg_replay` and `b32_encode` of the kernel.
For the menu of each move it compiles a copy of `replay.c` with one added call after `coder_code` in `run_replay_v6`; a second program with the unchanged `replay.c` gives the same code, byte for byte.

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
| F114.bits | 136 | "136 of its 304 bits" | the tool: 135.9, the sum of log2(total / weight) of the 81 moves |
| F114.each | 1.7 | "1.7 bits" | 135.9 / 81 = 1.68 |
| F115 | one number | "one number" | `replay.h` 1-4: "ONE mixed-radix rANS integer over the legal-move menus"; the coder is `replay.c` 170-172, 222-250; `coder_finish` 270-277 folds from the last choice to the first |
| F116.letters | 196 | "196 letters" | the tool: the last message is 122 bytes. 62 header bytes with the 32 seed bytes in them, 20 for the names "Player A" and "Player B", 2 for the count, 38 for the code. The link has 221 characters. |
| F116.first | 151 letters | not shown | the tool: the message after the first action is 94 bytes |
| F116.text | section 7.4 | the ribbon | the tool. Form of the link: `foolish/sdk/swift/MessageEnvelope.swift` 169-173; it goes into the message at `foolish/ios/FoolishMessages/MessageComposer.swift` 26; the last message of a game has the same form (`MessagesViewController.swift` 1274-1288). Letters: `shared/c/b32.h` 1-9. |
| F117 | 0 trips | "Trips to our server: 0." | F110. The folders `foolish/ios/FoolishMessages` and `foolish/ios/FoolishKit` hold no `URLSession`, `URLRequest`, `NWConnection` or `NetClient`. |
| F118 | replay checks each move | "The kernel checks each move against the rules." | `msg_wire.h` 77-92: `msg_replay` deals again from the seed and applies each action through the public kernel handlers; 392 and 587: `MSG_ECHAIN` on the first action that the kernel refuses. The tool: 104 of 104 messages of the game decode and replay. |
| F120 | no check of the sender | "CHECK no accounts" | `foolish/docs/IMESSAGE_GAME_DESIGN.md` 315-363: no accounts; a payload with a move for another seat is "accepted for casual play"; 970. The fair deal is not built: `msg_wire.c` 94-98; design 896-898, "OFF in v1 (friends)". |
| F121 | the same kernel in the phone | "Each phone holds the C kernel." | F107 (`foolish/c/Makefile` 451, 596); `msg_wire.h` 9-11 |

Each seat sees only its own cards in the app: `foolish/sdk/swift/MaskedView.swift` 24-39 (the kernel makes the view of one viewer); F109.

### 6.1 What the picture makes simple

- A wheel shows one coded move. The number also holds a header and other data; caption 9 gives only the share of the moves.
- A move with two or more cards also codes a short second menu (`replay.c` 926-956). The wheel shows only the first menu.
- The list of move 10 holds moves of both seats, so the caption says "what can happen next at the table".
- The codec's menu is wider than the rules in some states (`replay.c` 780). The kernel handlers refuse a move against the rules (F118).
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

The bubble shows all of it.

## 8. What the other files hold

- `long/story.py`: the row of I01, `IDS` (the film order), `build_card()` with its own trips and name.
- `long/facts.py`: F110 to F121; `long/game_i01.py`: the rows of tables 7.1 and 7.2, the boards, the number and the link.
- `long/tools/imsg_facts/run.sh` prints all of them again from the kernel.
- `long/score.py` needs `LEV["I01"]`, `REL["I01"]`, a stretch in `BEDS` and a group in `sections()`.

## 9. Decisions

1. Alex cut the captions on what a message holds and on a changed app, with their row.
2. The film says "81 moves": the kernel applied 104 actions, and most "done" declarations need no place in the code.
3. The game is a bot game from deal seed number 1. Its tenth move is Player A's ace of hearts, the hero card of the film.
4. The film shows Apple as a closed black box with the sign "Apple".
