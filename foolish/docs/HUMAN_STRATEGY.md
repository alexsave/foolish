# Human strategy against the bots: what 27 gauntlet games say

Alex played the gauntlet on 2026-10-27: best of five against every brain in the roster, from random up to octogen, two players, transfer (perevodnoy) rules, 36 cards.
He won 21 of 27 games and every series.
This document reads all 27 replays with every hand known, counts what he did, and runs each decision of both seats through the kernel's post-game analyser (`c/src/analyse.c`, robusta playouts, exact solves in the endgame, an octogen second opinion on the six losses).
The sample is 27 games and one player, so every frequency below is a description of these games, not a law.
Where the analyser could score a pattern, the verdicts are given; where it could not, the pattern is only a pattern.

The record: Miami 5 (random) 3-0, New York 4 (handwritten) 3-1, Seoul 6 (robusta) 3-1, Madrid 3 (firecracker) 3-1, Vienna 1 (blackpowder) 3-0, St. Petersburg 5 (cordite) 3-2, Moscow 7 (octogen) 3-1.
Game numbers below are 1-27 in that order; move numbers are the event numbers the replay decoder prints (`cnitro_replay --code=...`), so "g13 #71" is event 71 of game 13.

## The one-paragraph answer

Alex plays a hoarding game.
While the deck lives he refuses to spend trumps or high cards on cheap attacks, and he picks the attack up instead: in 104 of the 232 moments where he held a full cover and no transfer, he took the cards (45%), against 13% for the bots and 0% for the three bots without a belief model.
What he picks up is low cards in pairs and triples, which come back out as multi-card attacks the bot cannot cover without trumps, and as transfer cards.
When he does cover, he covers in suit and keeps the trump (4 trump covers in 143 chances where a same-suit cover existed, against 25 of 116 for the bots).
He almost never leads a trump while the deck lives (3 of 162 first attacks, all with 3 or fewer cards left in the deck; the bots 28 of 262, some on the first move of the game).
So when the deck runs out he holds more trumps than the bot in 18 of 27 games and the top trump in 18 of 27, and he closes with proven-won endgames.
The six losses split three ways: three were proven-won endgames thrown by a single lead (g12, g19, g21), two were lost before the deck ran out to a trump deficit he never recovered (g04, g24), and one (g09) went in the last bout of the deck.
The exact solver is the one judge whose verdicts are not engine-relative, and it says the endgame, not the hoarding, is where he loses: 3 errors in 62 solved choices, each one a game.

## Top 10 tips

Each tip is tagged (a) for any opponent, (b) for these bots in particular.
The analyser verdicts cited are robusta's unless marked PROOF, which means an exact solve of the fully known endgame; see Methods for what that does and does not prove.

### 1. (a) While the deck lives, do not pay a trump to cover a cheap attack; pick it up instead

The pattern: 104 pickups with a full cover in hand and no transfer available (45% of such moments; the bots 13%).
Of the 104, in 75 the only covers in hand were trumps, in 12 more only kings, aces or trumps, and in 17 a cheap cover existed but the table held several cards.
By phase: deck above 12 cards, 58% pickup; deck 1-12, 42%; deck empty, 4% (1 of 28).
Examples: g13 #5 took the 10♠ (trump) attack on move one while holding K♠ A♠, then #9 the 6♠ (trump), #17 three 7s, #21 A♥, #25 Q♦; he had 14 cards by #59 and the entire top of the trump suit, and won with five trumps against two when the deck ran out.
g06 #5 to #17: four pickups in a row (7♥7♦, 8♥8♣, 10♥10♣, J♦J♥) while holding J♠ K♠ J♣ K♣ A♣ Q♦; by #25 he had 16 cards and every pair, and the pairs went back out as triples (#56 8♥8♣8♦, #60 Q♦10♥10♣, #63 J♥J♦J♣, #94 8♥8♣8♦).
Analyser: robusta scored the 104 pickups as 32 best, 52 declined (a better move scored higher but inside the noise), 19 mistakes and 1 already lost, mean loss 0.11 finish positions per pickup and 0.24 on the 19 mistakes; the handwritten scan says 58 best, 28 declined, 15 mistakes, mean loss 0.06.
In every one of the 19 the move robusta preferred was the trump cover Alex had refused (the largest, g15 #50, +0.75, is covering a 9♣ with the A♥ at deck 16), so these verdicts are a rollout policy that spends trumps and never hoards disagreeing with the style, not a demonstration that the pickups lost games: none of the 104 is a decisive node for robusta (octogen and the handwritten scan name one, g24 #73, at deck 4), and the position when the deck ran out was rated 50% or better for Alex in 20 of the 27 games.
The failure mode is tip 10.

### 2. (a) Arrive at the end of the deck with the trump majority and the top trump

When the deck ran out Alex had more trumps than the bot in 18 games, equal in 4, fewer in 5; he held the higher top trump in 18 of 27.
With the top trump he won 14 of 18; without it he won 7 of 9.
Of the six losses, in g04 he held the top trump but two trumps against five, in g09 and g24 the bot held the top trump, and in g12, g19 and g21 he had both the top trump and the better count and lost in the endgame anyway.
He acquired the trump ace or king early and did not play it until the end in most wins: g01 A♦ taken at #88 and played at #117 (the last card), g03 A♥ dealt at #2 and played at #98 (the last card), g16 A♣ and K♣ dealt and played at #115 and #116 (the last two cards), g17 A♣ drawn at #22 and played at #133 (the last card), g22 A♣ dealt and played at #144 (the final bout).
Trumps that entered each hand over the whole game, per the analyser's deal report: 98 trumps reached Alex's hand through the deal and the draws over the 27 games and 145 reached the bots' (pickups are not counted, and he picks up more, so he draws less); he still held the majority when the deck ran out in 18 games because the bots spent theirs (25 trump covers with a same-suit cover in hand, 28 trump leads with the deck alive) and he spent four.

### 3. (a) Cover in suit, keep the trump

4 of 143 covers used a trump when a same-suit cover existed and the deck was alive; the bots did it 25 times in 116.
The bots' cheapest-cover and candidate-pruning rules make them spend the trump 6♠ on a 6♣ (g04 #15, a transfer with a trump at deck 22, which robusta rates a mistake, +0.29) and A♣ (trump) on a J♠ when Q♠ was in hand (g02 #74, +0.29).
Alex's four exceptions all came with 3 or 4 cards left in the deck and each kept a king or ace of the attacked suit for the endgame (g06 #89 10♠ on 10♣ keeping K♣, g09 #80 9♠ on J♥ keeping K♥, g13 #111 6♠ on Q♣ keeping A♣, g25 #65 6♠ on K♥ keeping A♥); robusta rates three of the four as mistakes anyway (+0.82, +0.42, +0.18), so this is the one place his instinct and the engine part ways in the engine's favour.

### 4. (a) Never lead a trump while the deck lives

3 trump leads in 162 first attacks with the deck alive, all with the deck at 1-3 cards (g13 #105 6♠ with deck 3, g16 #103 6♣6♠6♦ at deck 1, g23 #114 8♥8♣ at deck 1).
The bots led a trump 28 times in 262, including the first move of the game: robusta g08 #4 (7♥ trump), firecracker g13 #4 and #8 (10♠ and 6♠ trumps), handwritten g03 #4 (J♥).
Every one of those opening trumps was picked up by Alex (tip 1) and became part of his trump majority.

### 5. (a) Transfer to multiply the problem, not just to move it

65 transfers.
In 36 of them the bot was handed a bout of 3 or more cards: 12 times Alex passed two cards of the rank onto a single attack, 21 times he passed onto a two-card table, 3 times onto a three-card table.
The bots' transfers were a one-for-one handoff 34 times out of 42.
Trump transfers: 10 of 65, all with the deck at 10 or fewer cards, 9 of the 10 creating a 3 or 4 card table (g06 #72 8♠ onto 8♥8♣8♦, g10 #63 10♦ onto 10♥10♣10♠, g21 #92 8♦ onto 8♥8♣8♠, g25 #80 9♠ onto 9♥9♣).
When both a transfer and a full cover were available (145 moments) he transferred 64 times (44%), covered 42 (29%) and picked up 39 (27%); the bots' split in the same spot was 43% / 39% / 18%.
Analyser: robusta on the 64 transfers made with a cover also in hand: 22 best, 30 declined, 11 mistakes, 1 decisive, mean loss 0.12.
The decisive one is g24 #77, the 10♠ onto 10♦10♥ at deck 4 (+0.70, pickup better): octogen covered all three with K♦ K♥ K♣ and then drew three of the last four cards.
The ten trump transfers: 4 best, 2 declined, 4 mistakes (g06 #72, g10 #63 and g22 #120 at +0.27 to +0.29, and g19 #80 at +1.00).
So the transfer is the habit the engines question most after the pickup, and the trump transfer in particular: they would rather cover with the trump than hand it over, and in g19 the handed-over K♥ did come back to beat him.

### 6. (a) Throw in against the cover card, especially ace on ace

93 throw-ins; 58 of them matched the rank of a card the bot had covered with, not the rank Alex had attacked with.
The bots' throw-ins matched a cover card 35 times in 81.
18 of Alex's throw-ins were an ace or king thrown onto the bot's own ace or king cover (g03 #47 A♠ onto J♦/A♦, g06 #36 A♣ onto 7♥/A♥, g08 #83 A♣ onto 8♦/A♦, g13 #118 A♣ onto 6♦/A♦, g18 #70 A♥ onto 7♠/A♠, g25 #85 A♥ onto 9♠/A♠, g27 #90 A♣ onto Q♠/A♠).
The logic: the bot just showed it will spend a top card on this bout; a second top card of the same rank can only be beaten by a trump, so the bot either spends a trump or takes everything.
His throw-ins ended in a pickup 54 times out of 92 (59%); the bots' 36 of 81 (44%).
Analyser: robusta on the 93 throw-ins: 53 best, 27 declined, 9 mistakes, 4 already lost, mean loss 0.08, the lowest of his attacking categories.
On the 62 times he said Good with a throw-in in hand: 42 best, 17 declined, 3 mistakes, mean loss 0.03, so he declines a throw-in rarely and almost always rightly.
The clearest single case is the bots' side of it: g07 #88, the handwritten bot covered Alex's 6♥ with the 7♥, Alex threw the 7♠ (#89) and went out, and the exact solve proves the 7♥ cover was the losing move (A♣, the trump, wins).

### 7. (a) Split your pairs on attack: lead one, keep the twin

With the deck alive Alex led one card of a pair 62 times and one of a triple 15 times, and led the whole pair only once; the bots led the whole pair 49 times.
The kept twin was used: 34 times as a cover, 32 times as a throw-in, 9 times as a transfer, 14 times as a later lead, and only twice was it stranded.
Examples of the twin as a transfer: g13 #71 led 7♣ and kept 7♦, which went back as a transfer at #74; g22 #90 led 7♥ and kept 7♣, transferred at #120.
Analyser: robusta does not endorse the split as such.
Of 85 split leads: 24 best, 44 declined, 13 mistakes, 2 decisive (the two decisive ones are the deck-empty leads of g09 #105 and g21 #130, wrong for reasons of their own), mean loss 0.15; of his 20 set leads: 11 best, 5 declined, 3 mistakes, 1 decisive.
The handwritten scan agrees in direction (split leads 32 best, 30 declined, 19 mistakes, mean loss 0.10).
In the mistakes the engine mostly wants a different single card, not the pair (g23 #50 9♣ instead of Q♥, g11 #35 9♣ instead of K♦), so the lesson that survives is "choose the single carefully", and the twin's later uses (above) are the reason to keep it; the bots' own set leads were rated worse than their singles (86 set leads: 21 best, 38 declined, 17 mistakes, mean loss 0.13).

### 8. (b) Against the search bots, the deliberate pickup also poisons their beliefs

Blackpowder, cordite and octogen build the opponent's hand from the public log and apply a void constraint: a defender who picked up with one attack card uncovered is assumed to hold no cover for it (c/BLACKPOWDER.md section 1).
Alex violates that assumption in 45% of the moments where it would fire, so the bots' sampled worlds systematically undercount his trumps and high cards.
The 75% belief mixture softens this but does not remove it; against a player who hoards, the bots are reasoning about a weaker hand than the one across the table.
This is not something a human needs to do on purpose; it is a side effect of tip 1 that makes tip 1 stronger against these particular bots.

### 9. (a) When the deck is empty, the opponent's hand is known; count it before leading

Three of the six losses were decided by a lead into a known hand (g12 #84, g19 #99 and g21 #130, all proofs); two are told here and the third in the losses section.
g21 #130: Alex held A♦ 10♠ 10♦ 7♣ Q♠ K♣ K♠ against the bot's single remaining card, which by elimination was the 10♣; he led 10♠, the bot transferred the 10♣ and went out.
Leading Q♠, K♣ or K♠ leaves the bot unable to transfer or cover, and the exact solve proves each of them a win; it also proves the A♦ lead a loss, because the picked-up ace comes back as the bot's cover.
The exact solve: Q♠, K♣ and K♠ are proven wins, A♦ 10♠ 10♦ 7♣ proven losses, and #130 is the decisive moment.
g04 #88: deck empty, Alex held A♠ 6♠ J♦ K♥ 9♣ A♥ against 9♠ 8♠ 7♠ J♠ J♥ Q♠ (five trumps); after 47.8 s he led 9♣, the bot transferred 9♠, and he was the fool.
The 9♣ is a proven loss; the winning lead (K♥ by the handwritten playouts, A♠ by robusta's) did not resolve within a 4 million node solve budget, so it is not a proof.
Over the gauntlet the exact solver reached 76 of Alex's decisions: he played a proven-best move 59 times, had no non-losing move 14 times, and erred 3 times (g12 #84, g19 #99, g21 #130), each error costing the game.
The bots erred 4 times in 70 solved positions (random g02 #154, handwritten g05 #82 and g07 #88, firecracker g12 #93, which it repaired with the next throw-in), and blackpowder, cordite and octogen never: against the three belief bots the endgame is the one phase where Alex is the weaker side.
Every decision in the deck-empty region of these games is in the analyser's exact-solve window; the PROOF verdicts are the one place where "right" and "wrong" are not engine-relative.

### 10. (a) Know when to stop absorbing

The hoarding game has a ceiling: cards you pick up must come back out before the deck ends, or they are the fool's pile.
g21 is the warning even though the analyser says the pile was not what lost (see the losses): 9 pickups, 22 cards taken, 15 in hand at the peak, 12 cards against 6 when the deck ran out, which meant seven more bouts to get through with no margin for a slip, and the slip came in the seventh.
g24: he ended holding the trump ace A♣ and the A♠, taken from the bot's final attack at #100, because a 6-against-4 card deficit at the end leaves no bout to use them in.
In the 21 wins his hand at deck exhaustion was never larger than 9 cards; in the losses it was 12 (g21), 8 (g09) and 6, 6, 5, 4.
The bots' version of this failure: they lose with aces in hand too, 8 of their 21 losses ended with the trump ace unplayed and 7 with the trump king unplayed (g14 the bot held K♠ A♣ K♥ A♠ A♥ K♦ A♦ at the end).

## Where the long thinks went

Think times are the gaps the replay stores, quantised on a one-byte log curve (7% steps), so 166.2 s means 160-172 s.
The two 166 s gaps are the first move of g05 and the last move of g27 (a forced two-card cover with K♠ 7♠); the 89 s gap is the first move of g18.
Those three are the time between games, not decisions.
The genuine long thinks and what the analyser says:

| time | game, move | decision | robusta verdict |
|---|---|---|---|
| 117.4 s | g08 #46 | pickup of 8♥8♠ at deck 15 with a trump cover and the 8♣ transfer available | declined, pass 8♣ +0.12 |
| 109.5 s | g17 #33 | pickup of Q♦ at deck 19, covers only through trumps | mistake, cover 9♣ +0.08 |
| 72.3 s | g23 #107 | lead Q♦ with the deck empty | best, proven win from here |
| 58.7 s | g11 #76 | transfer K♦K♥ onto K♣ at deck 2 | declined, cover J♠ +0.40 |
| 58.7 s | g14 #70 | lead 6♦ (trump) with the deck empty | best by robusta, +1.00 mistake by the handwritten scan (A♦ instead), unproven |
| 58.7 s | g18 #107 | lead J♦ with the deck empty | best, 100% |
| 51.1 s | g13 #74 | transfer 7♦ onto 7♣7♥ at deck 7 | mistake, cover 9♠ and 9♥ +0.10 |
| 51.1 s | g21 #130 | lead 10♠ into the known 10♣ | DECISIVE, proven loss, Q♠ K♣ K♠ proven wins |
| 47.8 s | g04 #88 | lead 9♣ into five trumps | DECISIVE, proven loss |
| 47.7 s | g11 #81 | lead 9♦ (trump) at deck 2 | declined, 9♣ +0.50 |
| 47.7 s | g18 #93 | lead 6♦ at deck 2 | declined, 10♣ +0.33 |
| 44.3 s | g24 #32 | Good with J♣ in hand against J♦/A♦ J♠/10♣ | best |
| 41.6 s | g09 #5 | transfer 8♥ on move one | best |
| 41.6 s | g10 #5 | pickup of K♥ on move one | best |
| 36.1 s | g13 #116 | lead 6♦ at deck 2 | declined, A♠A♣ +0.33 |
| 33.7 s | g25 #85 | throw A♥ onto the bot's A♠ cover at deck 2 | declined, K♠A♥ +0.33 |
| 29.4 s | g09 #90, #94 | lead 10♣ then throw K♥ at deck 1 | best, then lost (the handwritten scan calls both +1.00) |
| 23.8 s | g19 #99 | lead 9♠9♦ with the deck empty | DECISIVE, proven loss, 10♣ proven win |
| 20.7 s | g09 #105 | lead 7♠ (trump) with the deck empty | DECISIVE, 7♦ +1.00 (one world, unproven) |

Of the 53 genuine thinks of 20 s or more, robusta rates 23 best, 15 declined, 6 mistakes, 4 decisive and 5 already lost, against 41% best and 15% mistake-or-worse over all his decisions; so the long thinks are slightly better than his average decision, except that four of his six decisive errors came after a think of 20 s or more (the other two, g12 #84 and g24 #77, took 9.7 s and 7.3 s), and three of those four were deck-empty leads into a hand he could have counted.

## Per opponent

### Miami 5 (random), 3-0

Games 1-3.
Random play loses by itself; Alex's only task was not to lose the endgame, and he closed every game from a proven-won position (g01 #52-#61 all PROOF, g03 similarly).
The one lesson from these games is about the analyser, not the play: robusta's win% for Alex is pessimistic against a random opponent, because the playouts give the random seat robusta's brain.

### New York 4 (handwritten), 3-1

Games 4-7, loss in g04.
Handwritten leads its lowest cards, covers with the cheapest card, and treats Good mechanically.
g05 #82 is the canonical handwritten blunder: deck empty, the bot threw in a 9♣ instead of saying Good and lost a won endgame (PROOF, +1.00, decisive).
Analyser: this was Alex's worst series by robusta's count (21.6% of his decisions a mistake, the bot 17.5%), and two of the three wins were handed to him: g05 #82 and g07 #88 are proven-won positions the bot threw, so by the exact solve he was lost in both before the bot's error.
The handwritten family's weakness is the deck-empty endgame it does not solve.

### Seoul 6 (robusta), 3-1

Games 8-11, loss in g09.
Robusta opened g08 with a trump lead (7♥, deck 24) which Alex took, and later led 8♥8♠ (trumps) at deck 15.
In g11 Alex transferred K♦K♥ onto K♣ after 58.7 s (#76) and robusta covered one king with the A♥ and then had to pick up all four cards; the bot held 14 cards when the deck ran out.
Analyser: 16.5% against 16.0%, the closest series by mistake rate.
Robusta's own g08 endgame (#90 the 10♦ lead, #105 and #106 trump covers instead of a pickup, each +1.00 on the one admitted world) is where the win came from; its g09 win came from Alex's #80 and the two 29 s decisions at deck 1.

### Madrid 3 (firecracker), 3-1

Games 12-15, loss in g12.
Firecracker's rollout policy is espresso, which reads the sampled hands; it opened g13 with two trump leads (#4 10♠, #8 6♠) and lost both to pickups.
g13 is the purest hoarding win: Alex picked up five of the first six attacks, held K♠ Q♠ J♠ 10♠ 9♠ (five trumps in five cards) when the deck ran out against the bot's 8♠ A♠ in nine cards, and closed with four straight covers.
Analyser: Alex 22.5% (29 scored mistakes, the most of any series, almost all pickups and covers robusta would have made with a trump), the bot 11.2%, yet the bot spent 15 decisions in positions already lost against his 3.
g14 #62 (the 8♣ lead at deck 1) was firecracker's decisive error; g12 was his.

### Vienna 1 (blackpowder), 3-0

Games 16-18.
Blackpowder's void inference is exactly what tip 8 exploits: g16 #5 Alex picked up J♣ (trump) while holding K♣ A♣, and the bot's belief then undercounted his clubs for the rest of the game; he finished with K♣ A♣ 7♣ 8♣ against the bot's lone Q♣.
g17 #33 is the 109.5 s pickup of Q♦ at deck 19, holding 9 cards with no diamond above the queen except through trumps.
Analyser: Alex 12.8% and never once in a lost position across the three games; the bot 15.7% with 11 lost-position decisions.
g16 #96 to #98 is a three-move trump-spending collapse by blackpowder (+0.37, +0.45, +0.45 decisive); g17 #33 (the 109.5 s pickup) robusta calls a mistake by 0.08, so the long think was over a decision that barely mattered.

### St. Petersburg 5 (cordite), 3-2

Games 19-23, losses in g19 and g21.
Cordite was the hardest opponent by result and the one whose play looks most like Alex's own: it picked up with a full cover in hand 7 times in 36 chances (19%), where handwritten, robusta and firecracker did it 0 times in 86, and Alex answered it with his highest pickup rate of the gauntlet (30 of 53, 57%).
g19 was lost at even trumps (2 vs 2, A♥ Q♥ against 9♥ K♥) and even cards (5 vs 5) when the deck ran out.
g21 is the over-absorption warning of tip 10, a proven-won endgame thrown at #130.
g22 and g23 were won from 6-vs-12 and 5-vs-7 card positions at deck exhaustion with four and five trumps in hand.
Analyser: Alex 14.9% and, remarkably, zero decisions in a lost position across all five games including the two losses, both of which were thrown from proven-won endgames; the bot 17.6% with 14 lost-position decisions.
Cordite made 12 scored mistakes in g21, the most of any bot game, and won it on #130; in g22 its #137 cover of K♦ with A♦ instead of a pickup was decisive (+1.00).

### Moscow 7 (octogen), 3-1

Games 24-27, loss in g24.
Octogen is cordite with a wider exact endgame window; it does not blunder the endgame, so the games were decided before the deck ran out.
g25: Alex transferred 9♠ (trump) onto 9♥9♣ at deck 2 (#80), octogen covered all three with 10♥ K♣ A♠, Alex threw A♥ (33.7 s) and then 10♠ (25.5 s) onto the pile, and octogen took nine cards; Alex closed from 5 cards against 11.
g27: Alex held K♠ 7♠ 6♠ (three trumps in three cards) against 13 when the deck ran out.
g24 was lost with 6 cards against 4 at deck exhaustion, 4 trumps against 3 but the bot holding A♣ and 7♣8♣ against his Q♣ J♣ 9♣ 6♣.
Analyser: octogen was the cleanest opponent by robusta's count, 10 mistakes in 118 decisions (10.2%) against Alex's 16.0%, and its one scored mistake in g24 was small (#55, +0.21).
Its two +1.00 errors in g27 (#85 covering Q♦ with K♦ and #87 covering Q♣ with the trump 9♠ instead of picking up) are single-world playout verdicts, not proofs; Alex's 3-against-13 position after the #91 pickup of seven cards was already 100% in every engine.

## The six losses

Each loss is told from the replay first, then the analyser's verdicts.
"Trumps seen" is the analyser's deal report: how many trumps entered each hand over the whole game through the deal and the draws.

### g04, New York 4 (handwritten), trump ♠

Alex was dealt A♠ and no other trump; one trump entered his hand all game, eight entered the bot's (9♠ 8♠ 7♠ J♠ Q♠ by the end).
He picked up six times (#5 8♣, #17 6♣6♠ with a 6♥ transfer available, #35 A♣A♦ with the A♠ transfer available, #59 K♦K♥, #65 three cards, #91 9♣9♠) and reached the empty deck with A♠ 6♠ against five trumps.
#88, after 47.8 s, he led 9♣ into a hand that by then was fully known; the bot transferred the 9♠ and he never attacked again.
Analyser: robusta names #74 (the 6♦ lead at deck 3, +0.41, K♦ or 9♣ better), #81 (covering Q♦ with K♦ instead of a trump or picking up, +0.67 to +0.83 across engines, with A♠ or 6♠ winning all six admitted worlds) and #88 as the mistakes; at #88 the 9♣ lead is a proven loss, and the winning lead is K♥ by the handwritten playouts and A♠ by robusta's, neither proven within a 4 million node budget.
Octogen's second opinion (the deep pass) agrees that #74 was the mistake but names K♦K♥ as the lead (+0.63) where robusta says 9♣ and the handwritten scan says K♦, and it rates every candidate at #81 and #88 as lost, so by the strongest engine the game ended at #74 and the 47.8 s think at #88 was over a position with no way out.
One trump in 36 cards is bad luck (P = 15% for the opening hand, and the draws added none); the game was still alive until #74.

### g09, Seoul 6 (robusta), trump ♠

Dealt no trump (P = 15%).
He built the trump count back to four (6♠ 7♠ 8♠ 9♠) but all low, against the bot's K♠, and reached the empty deck with 8 cards against 4.
The last bout with the deck alive, #90 to #96, is where it went: he led 10♣ (29.4 s), the bot covered with K♣, he threw 10♦ and then, after another 29.4 s, K♥ onto the bot's K♣ cover; the bot answered A♠ and A♥, all covered, and then drew the last card of the deck, the K♠.
He then had to cover Q♥ with 6♠ and lead 7♠ into K♠.
Analyser: the turning point is #80 (11.9 s), covering J♥ with the trump 9♠ while K♥ was in hand, rated +0.61 (handwritten, pickup better) and +0.83 (robusta, 7♠ better) and one of only four times in the gauntlet Alex spent a trump with a same-suit cover available; the two 29.4 s decisions at #90 and #94 are both rated +1.00 on the single admitted world (a low trump lead instead of 10♣, and Good instead of the K♥ throw-in), unproven because the twelve-card endgame exceeded the solve budget.
The robusta scan also marks the pickups at #72 and #76 as mistakes (+0.34, +0.14; cover with low trumps), which is the engine's preference for spending trumps showing through rather than a clear error.
Octogen's deep pass adds one thing and changes two: it finds #85 (covering the 8♣ with the 9♣ rather than the 10♣, 7.3 s) a +1.00 mistake in all five admitted worlds with the 10♣ cover or a pickup winning every one, it prefers covering both jacks at #80 (K♥ on J♥ and 6♠ on J♣) to robusta's 7♠, and at #105 it names J♥ as the winning lead where robusta named 7♦; the engines agree the played moves lost and disagree on what would have won.

### g12, Madrid 3 (firecracker), trump ♥

Four trumps entered his hand and five the bot's, but his went early: 6♥ and 9♥ were spent as covers on #74 and #78 (K♠ and 8♥) in a four-card defence at deck 6, after the 25.5 s pickup of a 10♠ at #68 that kept them for exactly that defence.
He drew the face-up J♥ himself at #82 and reached the empty deck with K♣ 6♠ J♥ 10♠ against A♣ A♦ Q♠ Q♦ 8♠ 8♣: one trump against none, but four cards against six in pairs.
#84 he led 6♠, covered by 8♠; the bot led Q♦ Q♠ and with K♦ already gone there was no full cover, so #91 and #95 were forced pickups and the bot went out with the 8♣.
The position at #84 was a proven win: leading K♣ instead forces the bot's A♣, and after that the bot's pairs cannot both be covered and cannot both be led without one of them falling to J♥ or 10♠ (exact solve, DECISIVE, +1.00 PROOF).
The earlier transfer of the trump 10♥ onto 10♦10♠ at #47 (deck 10) gave the bot the 10♥ back as a pickup and the bot led it against him later.
Analyser: the exact solve at #84 is unambiguous (K♣ proven win, 6♠ 10♠ J♥ proven losses); before that the engines disagree about the pickup at #68 (robusta a small mistake, handwritten best) and robusta marks the cheap covers at #76 (8♦ on 6♦) as a mistake because it would rather have spent the 9♥ there.
Octogen's deep pass re-scored robusta's three largest mid-game losses (#21, #29, #43, all pickups or covers in the first half) and rated the played move best or within noise at each, so nothing before #84 survives as a mistake under the strongest engine.
The one certain lesson is #84.

### g19, St. Petersburg 5 (cordite), trump ♥

Dealt K♥ A♥.
Six pickups (#5, #9 with an A♥ transfer available, #30 five cards, #51 with an A♥ transfer available, #57, #61) and the deck ran out at 5 cards each, A♥ Q♥ against 9♥ K♥.
#80 at deck 1 he transferred the K♥ onto K♠K♦ (18.0 s); the bot covered one king with the 9♥ and picked up, so his K♥ was now in the bot's hand, and at #93 the bot led K♦ K♥ back at him and he had to spend Q♥ and A♥ to cover them.
#99 (23.8 s): with 9♠ 9♦ 10♣ against the bot's 9♥ J♦ 9♣, he led 9♠ 9♦; the bot covered with 9♥ and J♦ and then led its last card, the 9♣, and was out.
Leading the 10♣ instead forces the win: the bot's only cover is the 9♥, Alex throws 9♠ 9♦ onto that cover (tip 6), the J♦ covers one nine and nothing covers the other, the bot takes five cards and Alex is out.
The analyser agrees exactly: #94 and #95 (covering K♦ and K♥) are at 100% with PROOF, and #99 is the DECISIVE mistake, 10♣ a proven win and 9♠9♦ a proven loss.
The transfer of K♥ at #80 is also rated +1.00 against covering K♠ with it, on the one world the belief admitted.
Analyser: besides #80 and #99, robusta marks a run of defensive choices at #34, #55, #61, #65, #66 and #68 as mistakes (mostly covering with a king or jack where it would pick up or spend the A♥), with the win probability sliding from 54% to 21% over that stretch before the endgame was recovered to 100% at #94 and thrown at #99.
Octogen's deep pass disagrees about #80: on the same single world it rates the K♥ transfer best, so that move is contested between engines and only #99 is certain.

### g21, St. Petersburg 5 (cordite), trump ♦

Dealt A♦ and drew no other trump until #60 (9♦ by pickup) and #92; one trump entered his hand all game by the draw, eight the bot's.
Nine pickups for 22 cards, five of them in the first 21 events, 15 cards in hand at the peak, and 12 cards against 6 when the deck ran out, holding A♦ 10♦ 9♦ against 8♦ J♦.
He unloaded well (#78 8♥8♣8♠ then Q♠K♠K♥, nine cards to the bot), and the analyser says the pile was not what lost: from #107 on (the pickups of three queens and then three kings, both rated best) every one of his decisions sits at 100%, and #126 is a PROOF.
#130 (51.1 s) he led 10♠ into the bot's last card, the 10♣, which was known by elimination; the transfer ended the game with A♦ still in his hand, and the exact solve marks it DECISIVE: Q♠, K♣ and K♠ are proven wins (the bot must pick up, and then every later lead either forces another pickup or lets the twin tens go in as throw-ins against the 10♣ cover), while A♦, 10♠, 10♦ and 7♣ are proven losses, the ace because it comes straight back as the bot's trump cover.
So the over-absorption cost him tempo and comfort, but the game was won with seven cards against one and thrown with the last lead.
Analyser: robusta's mistakes before the endgame are #13 (covering 10♠ with J♠ rather than picking up, +0.25), #78 and #81 (the three-card unloads, which it would have made smaller, +0.17 and +0.13) and #100 (the 7♠ lead at deck 2, +0.67 on three worlds); none of them changed the fact that the endgame was proven won from #107.
Octogen's deep pass rates #13 best and #100 within noise (preferring the 10♦ lead), so under the strongest engine g21 has exactly one mistake, the last one.

### g24, Moscow 7 (octogen), trump ♣

Dealt 9♣ as his only trump; three trumps entered his hand, six the bot's.
#13 he transferred Q♠ onto Q♥Q♦ (octogen picked up), #28 J♠ onto J♦ (octogen covered with A♦ and 10♣ (trump)), #77 10♠ onto 10♦10♥ at deck 4 (octogen covered all three with K♦ K♥ K♣).
After that bout octogen drew 7♣ A♠ 8♣, three of the last four cards including the face-up 8♣, and the deck ran out at 6 cards against 4, his 9♣ J♣ Q♣ 6♣ against A♣ 7♣ 8♣ A♠: four trumps against three, but the ace on the wrong side.
#87 he covered the 8♣ lead with J♣ after 41.6 s; #91 led 9♣ (29.4 s), picked up; #99 octogen led A♣ A♠ and he took them, ending with the bot's A♣ and A♠ in his own hand.
Analyser: robusta marks #60 (covering 6♥ with Q♥ rather than 8♥, +0.16), #73 (picking up the 9♦ at deck 4 instead of covering with 6♣, +0.21) and #77 (the 10♠ transfer, +0.70, DECISIVE, pickup better); after #77 every position is a proven loss.
The handwritten scan puts the decisive weight on #73 instead (+0.45, transfer the 9♣), and so does octogen's deep pass: it calls #73 the decisive moment (+0.12, the 9♣ transfer better) and rates #77 as already lost in every world.
So two of three engines say this loss was decided by a pickup at deck 4, the one time in the gauntlet a pickup is named as decisive; the pickup kept 6♣ 9♣ J♣ Q♣ intact and gave the bot the tempo to draw the last trumps.
Octogen made one scored mistake all game.

## What the bots should learn

These are observations for the bot developers; nothing here changes bot code.

1. The strategic pickup while the deck lives.
The bots take a full cover when they have one 87% of the time against 55% for Alex, and the rate splits by family: handwritten, robusta and firecracker picked up with a cover in hand 0 times in 86 chances, blackpowder 5 in 26, cordite 7 in 36, octogen 5 in 33, random 9 in 23.
The MC bots roll the future out with a handwritten policy that never picks up strategically either, so the value of keeping a trump for the endgame is systematically understated in the rollout.
`docs/COVERAGE_PRESSURE.md` found a pickup gate helps heuristic bots and hurts cordite; the finding here suggests the fix for the MC bots is in the rollout policy (let the simulated future self hoard), not a gate on the root decision.

2. The void inference is wrong against a hoarder.
Alex picked up with a cover in hand 104 times; each one is a void constraint that is false.
The 3-of-4 mixture (BLACKPOWDER.md) was tuned on handwritten and espresso, which never do this, and a player who does it 45% of the time breaks the belief badly: the bot's worlds give Alex fewer trumps than he holds.
A per-opponent pickup-with-cover rate learned inside the game (the `fulminate` idea in CORDITE_RESEARCH.md) would fix the weight; a cheaper fix is to drop the void constraint entirely after the first time the opponent is seen holding a cover he declined to play (a pickup followed later by the same card covering).

3. Throw-ins against the cover rank with top cards.
The bots throw in against the attack rank more than against the cover rank (44 vs 35); Alex does the reverse (31 vs 58), and his throw-ins end in a pickup 59% of the time to the bots' 44%.
This is a candidate-generation question: the ace-on-ace throw-in is legal and in the menu, so the MC is undervaluing it, most likely because the handwritten rollout defender covers it with a trump without hesitation and the handwritten rollout attacker would not have been pressing.

4. Trump leads while the deck lives are gifts.
28 trump leads by the bots with the deck alive, 4 on the first move of a game, every one answered by a pickup.
Against a hoarder a trump lead at deck 24 is a free trump for the opponent.

5. Transfers that stack.
The bots transfer one card onto one card; Alex transfers two onto one, or one onto two, and 9 of his 10 trump transfers made a 3 or 4 card table.
The pass menu already contains these moves (`calc_pass_moves` enumerates every subset); their value is undersold by the rollout for the same reason as item 1.

6. Do not model the human as handwritten.
OCTOGEN.md hunt 5 found that a searching rollout policy helps against a searching opponent and hurts against handwritten, and parked the `mc_tell` gate: engage the stronger model only once a seat has behaviourally proven it thinks, with "a strategic pickup while holding a full cover" as the tell.
Alex trips that tell in 25 of the 27 games, on average four times a game, and in 9 games on his very first defence (event #5).
That gate was measured never-worse and strictly better against cordite; a human who plays like this is exactly the opponent it was designed for.

7. What not to copy.
The analyser rates Alex's hoarding as roughly neutral in expectation per decision; what wins is the compounding into an endgame trump majority, and g21 shows the cost of the same policy without a stopping rule: twelve cards against six when the deck ran out, seven bouts to survive and one slip.
A bot that copies the pickups needs the stopping rule too: stop absorbing when the hand will not empty before the deck does.

## Trump bait: does Alex say "good" more after a trump cover?

Added after the main analysis, from Alex's own account of his play: he says he sometimes ended a bout on purpose after a trump cover, to make the bot discard the trump rather than risk it being picked back up.
This section tests that claim against the replays.

Hypothesis: when the bot covers with a trump, Alex ends the bout ("good") more often, so the trump is discarded instead of risking a pickup that returns it.
Method: every point where the attacker held a throw-in (rank matching any table card), the defender had cards, the table had fewer than 6 attack cards and every attack was covered (trump_bait.py, reusing stats.py hand tracking).
Choice is "good" versus throwing in. The trigger is the last cover before the choice.

- Alex, after a trump cover: good 24/49 (49%). After a non-trump cover: good 38/87 (44%). Difference +5 points, 95% CI [-12, +23], Fisher p=0.59. Not distinguishable from noise.
- Deck live: 22/43 (51%) vs 38/81 (47%). Deck empty: 2/6 vs 0/6 (too small to read).
- By trumps the bot still held: 0 trumps 54% vs 46%, 1 trump 39% vs 38%, 2 trumps 57% vs 45%. No dose response.
- Control, bots as attackers: after a trump cover 5/21 (24%), after non-trump 22/64 (34%), p=0.43. Per brain the counts are 1 to 15 per cell, so nothing is readable. Bots do not show the pattern either.
- Per opponent, Alex's difference ranges from -29 to +45 points with n of 2 to 16 per cell, all p>0.2. No consistent direction.
- Outcomes. Alex's throw-ins after a trump cover ended in a pickup 16/25 (64%), versus 21/49 (43%) after a non-trump cover (p=0.14, CI [-2, +45] points). So throwing in did return the trump to the bot more often, but the sample is small.
- After a "good" following a trump cover, trump balance at deck exhaustion (Alex minus bot) averaged +1.58 over 19 games, with 14 wins (74%). The other 8 games: +0.25 and 7 wins (88%). The win-rate gap goes the wrong way for the hypothesis and is noise. The trump balance gap is not causal evidence, since Alex draws trumps independently of this choice.

Verdict: Alex's "good" rate is about the same after trump and non-trump covers. The bait is not detectable in these 27 games, and with n=49 vs 87 only a gap of roughly 20 points or more could be seen. The 64% vs 43% pickup rate is the only mildly supportive sign, and it is not significant.

Examples (game number in alex_games.tsv order, event number of Alex's choice):
- g3 #49: trump Q hearts. Bot covers A spades with K hearts (trump). Alex holds A hearts and J hearts as throw-ins and says good. Bot held no trumps.
- g7 #54: trump 10 clubs. Table is 9H/7C, 9S/KS, 9D/JC and the bot covers J diamonds with Q clubs (trump). Alex holds Q diamonds and 9 clubs and says good.
- g22 #140: deck empty. Bot covers A spades with 7 clubs (trump is K clubs). Alex holds A and K clubs and says good.
- g8 #101 (throw-in): deck empty, bot covers 6 diamonds with Q hearts (trump). Alex throws 7 hearts and the bot picks up the table, trump included.
- g23 #109 (throw-in): bot covers Q diamonds with 6 hearts (trump). Alex throws Q hearts and the bot picks up.

## Skill or luck

The per-decision view.
Robusta scored 880 of Alex's decisions and 943 of the bots': his mistake rate is 16.3% of non-forced decisions, the bots' 15.1%; his summed loss over mistakes is 46.6 finish positions, the bots' 44.0.
The handwritten scan at 200 worlds says 15.0% against 14.4%.
By either engine, decision for decision, Alex is not better than the bots.

The decisive view.
The bots made 11 decisive mistakes to his 6, and spent 79 decisions in positions already lost to his 19.
In the 76 exactly solved endgame positions he played the proven-best move 59 times, had no choice 14 times and erred 3 times; the bots erred 4 times in 70, all four of them random, handwritten or firecracker, and the belief bots never.
His three endgame errors cost three games; the bots' four cost them three (g02, g05, g07) and one was repaired.

The position view.
Robusta's win probability for Alex at the moment the deck ran out was 50% or better in 20 of 27 games (mean 74%), and he won 18 of those 20 plus 3 of the other 7.
He reached those positions having drawn 98 of the 243 trumps that entered hands through the deck.
So the hoarding that the engines score as a run of small mistakes is the same thing that produces the trump majority they score as a favourable position; the engines are not built to see one causing the other, because their rollouts never hoard.

The luck view.
Opening trumps: Alex had none in 5 games, one in 13, two in 9; the bots none in 4, one in 9, two in 8, three in 6.
He drew fewer trumps than the bots in 19 of 27 games, which is mostly structural (he picks up more, so he draws less) and partly luck.
Six losses in 27 is a 78% win rate with a standard error of about 8 points, so the honest range for his edge over this field is wide; what is not luck is that 3 of the 6 losses were proven-won endgames thrown by a single lead, and that only one of the six losses is laid at a pickup's door by any engine (g24 #73, by handwritten and octogen, not by robusta).

The tournament check.
Earlier the same day Alex went 8-5 in the bots-only league's human slot (6-2 against New York 6, New York 4 and St. Petersburg 2, then 2-3 against Madrid 2); robusta scores those 13 games at 14.9% mistakes for him and 10.4% for the bots.
Madrid 2 made no scored mistake in two of its three wins; against a firecracker that does not blunder, the margin was the endgame again: the two decisive moments the exact solve reached in those 13 games are Alex's (t08 #118 against St. Petersburg 2, a trump ace lead where the A♠ wins, and t13 #100 against Madrid 2, a J♦ cover where the K♦ wins, both proven).

## Methods and caveats

Data: `gauntlet_game.sqlite`, 27 replays with the v6 hidden-state-lossless code, decoded with `cnitro_replay` so every draw and every hand is known.
A Python hand tracker (`stats.py` in the session scratchpad) replays each game and, at every decision, records what was legal: whether a transfer was available (no card covered, one rank on the table, a matching card in hand, the attacker holding at least table+k cards), whether a full cover existed (backtracking match), and what was chosen.
Decision counts use only the first response after the opponent's attack or transfer; the follow-on covers inside one batch are not separate decisions.
The think-time attributed to a Good is the gap recorded on the bot's following move minus 3.5 s (the bots' own pace), since the replay stores gaps, not durations.

The analyser (`docs/POST_GAME_ANALYSER.md`): every decision of both seats, robusta at every seat in the playouts, 24 sampled worlds (enumerated when the belief admits at most 512 hand assignments), every legal move a candidate, and an exact solve wherever two seats are in and the deck holds at most one card.
A MISTAKE is a paired difference whose 95% interval excludes zero; DECLINED means a better move scored higher but the interval spans zero; PROOF means every candidate was solved exactly in every admitted world.
A second scan with the handwritten engine at 200 worlds was run over every game as a cheap cross-check (it is the Oracle's own policy, blind spots included), and the two engines are compared where they disagree.
The deep pass re-scored Alex's three largest robusta losses in each of the six lost games with octogen at 24 worlds; the wins were not deep-passed, to free the machine for other work.
At 17 of those 18 nodes octogen named a different best move than robusta, which is the engine-relativity of "what should have been played" made visible; the verdicts quoted as certain in this document are the PROOF nodes and the places where every engine agrees the played move lost.
A high-budget exact-solve pass (20x the default node budget) was run over the endgames so the losses' decisive moments rest on proofs where the solver could reach them.

Caveats, in the order they matter.
Twenty-seven games is a small sample; the between-game results are 21-6 and nothing in this document distinguishes a 75% player from a 65% player at that size.
The analyser's frequencies are win rates against robusta's replies, and robusta plays both seats in the playouts; against random and handwritten the real bot is weaker than its model, so the win% strips understate Alex's position in games 1-7, and the bots' "mistakes" in those games are the bots' nature rather than slips.
Robusta and octogen share a rollout policy that models the future as handwritten play, including Alex's own future, so a move whose value depends on Alex continuing to hoard is undervalued by both engines; this is the known blind spot in "what it cannot see" item 1 of the analyser document, and it bears directly on tips 1, 5 and 7.
Only PROOF nodes are proofs.
The hand tracker's categories are mechanical: "a cover was in hand" counts trump covers and says nothing about whether covering was wise, which is why every category is also given the analyser's verdict distribution.
Who drew the face-up trump is reported (Alex 11 games, the bot 16) and no manipulation is claimed: in 21 games the last bout before the draw ended with everything covered, so the draw order followed from hand sizes; in the other six the card went to whoever had just forced a pickup (five times Alex, once the bot in g21), which is the normal mechanics of a pickup and not a trick.
The optional tournament database (Alex's 2-3 loss to Madrid 2 and an earlier 6-2 series) was read and given the robusta scan only; it is used only where it is named.
