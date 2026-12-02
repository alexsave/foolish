# Bot ideas (parked 2026-10-27)

Two ideas Alex had while walking, researched by read-only agents and parked for later.
Nothing here is built.

## 1. Tiny Durak Bots (an open bot tournament)

### The original: Sebastian Lague's Tiny Chess Bots (2023)

- Repo: https://github.com/SebLague/Chess-Challenge
- Results: https://github.com/SebLague/Tiny-Chess-Bot-Challenge-Results
- Page: https://sebastian.itch.io/tiny-chess-bots
- Video (about 80 min, Dec 2023): https://www.youtube.com/watch?v=Ne40a5LkK6A

Rules:
- C#, one file (`MyBot.cs`, a fixed `Think` entry point) on top of a supplied framework that did legal move generation, the board and the clock.
- Size limit of 1024 "brain capacity" tokens, shown live in the UI.
  Every name counts as one token however long, and whitespace, comments, commas and semicolons are free.
- Banned: file and network access, threads, `unsafe`, and hiding data in names (`nameof`, type names, stack traces).
- Time: 1 minute per side by default, with the final control unknown in advance, so bots had to manage the clock they were given.
- Memory: lookup tables up to 256MB, built in at most 5 seconds.
- API frozen on a fixed date.

How it ran:
- 636 entries over about two months, submitted by Google form, at most 2 per person.
- A large Swiss stage, then a knockout for the top bots from varied openings.
- Winner: Boychesser (about 2770 Elo), a full Stockfish-style search squeezed into 1024 tokens: PVS, quiescence, a transposition table, pruning and reductions, and tuned piece-square tables.
- Controversies: one entry tried to stun opponents while they thought, and one team found a way to pack about 5x the code under the limit.
- Lessons: count size in a way that cannot be gamed, and let the framework own the rules.

Not verified (only in the video): the exact round counts, hardware, and how the games were run.

### What foolish has today

- The bot interface is `StrategyFn(const Game *g, int bot_idx, const LegalMoves *moves, void *ctx)` in foolish/c/src/strategy.h, returning an index into the legal move menu.
- A bot sees the whole `Game`, every hand included, so it could cheat.
  A contest API must pass a masked view; `state_put(g, viewer, out)` in view.h already builds one per seat.
- `random_strategy.c` (12 lines) is a good starter-bot template.
- Birdseye (local branch foolish-birdseye) already runs a league and a 48-bot knockout with ELO, but it uses the server's own bots, lets the server deal, and plays at bot pace.

### Proposed design

- **Language and size:** C.
  The headline limit is a token count from a small C lexer, with every name one token.
  A cap on compiled wasm bytes, about 4KB at -Oz, is the backstop against packing tricks.
  Big static tables are banned.
- **Sandbox:** each entry compiles to its own wasm module with no imports and no stdlib.
  It runs under a C-driven wasm runtime (wasm3 or wasmtime) with a deterministic instruction budget per move and about 64KB of fixed memory.
  A trap or an illegal index counts as an illegal move.
  Native C from entrants is never run.
- **API:** one export, `int choose(const View *v)`, given a flat binary view:
  - own hand, the table battles, the trump suit, deck count, opponents' hand counts, seat and rule bits;
  - the played-card log (decision 3 below);
  - the legal moves as a flat array.

  It returns an index.
- **Scoring:**
  - Duplicate deals: the same seeded deal is replayed with the entrants rotated through every seat, like duplicate bridge, so luck cancels out.
  - Thousands of deals per pairing, not best of 5: the gap in fool rate between good bots is small.
  - Rate with TrueSkill or Plackett-Luce, because games have several players, and show ELO for familiarity.
  - Play 2-player round robin first; bigger tables are a separate event.
  - Birdseye's knockout is only the live show final, seeded by the round robin.
- **Host:** a new birdseye mode that:
  - loads the modules;
  - deals from a seed list itself, which needs a new deal path;
  - runs the kernel game loop directly with the sandboxed bots as strategies, flat out, with no server and no 300ms pace;
  - feeds the results into the league and bracket UI.
- **Submission:** a GitHub PR adding `entries/<name>.c`.
  CI compiles it, counts tokens and bytes, plays a test game, fuzzes it with bad views and posts the sizes.
  Code is hidden until the deadline, or published after.
- **Anti-cheat:** the masked view, an API freeze date, and disqualifying exploits as Lague did.

### Decisions for Alex

1. 2-player only, or also 3-8 players and Podkidnoy?
2. Size measure: tokens, wasm bytes, or both, and what number (1024 is the chess figure)?
3. Do entrants get the played-card log? Without it bots are weak; with it, small belief-tracking bots win.
4. Code public during the contest, or hidden until close?
5. Do entries also play our own bots (cordite, octogen) as a calibration ladder?
6. Stakes or prize, and how many entries we expect, which sets the compute needed.
7. Is a new kernel entry for seeded duplicate deals acceptable under the no-host-growth rule?
8. A live final in birdseye, or just a leaderboard?

## 2. An eighth bot tier, inspired by Stockfish

### The finding

Octogen (cordite plus a wider exact root solve and LEAFBOOK) is the shipped top tier and the bar to beat.
It already has the parts of Stockfish that carry over:
- an exact alpha-beta endgame solver with a transposition table (cordite_sim.c);
- a tablebase of solved 2-player endgames (LEAFBOOK, the Syzygy analogue);
- early stopping among sampled worlds, which is a form of sequential testing;
- paired same-deal A/B testing.

CORDITE_RESEARCH.md and OCTOGEN.md record what has not helped:
- More worlds saturate at 2 and 4 players.
- A 33x bigger exact-leaf budget gave nothing.
- Truncated rollouts with a static leaf lost 5% of wins at 4 players.
- A distilled linear policy lost to espresso.
- A transposition table over in-world decisions bought only speed.

The docs' own conclusion is that only exact truth and variance reduction ever paid.
What is left is bias: about 20 hand-set constants that were never tuned together.

### What does not transfer from Stockfish

- Null-move pruning and late move reductions assume a 2-player zero-sum tree with a monotone evaluation.
  Durak has 2-8 players, finish ranks and forced moves.
- CFR, ReBeL, Student of Games and Pluribus-style blueprints are 2-player or far too big for the roughly 6MB wasm budget.
- Alpha-mu and ISMCTS target strategy fusion, which our own measurements say is not the leak.

### Three designs, ranked

1. **SPSA plus SPRT tuning, fishtest style (recommended first).**
   - **What:** wrap the existing paired same-deal runner in a C loop.
     SPSA nudges about 20 constants at once:
     - the belief mix;
     - the rank-floor and trust thresholds;
     - the trump-keep tax;
     - candidate survival;
     - the world split per phase;
     - the race thresholds.

     A sequential test (SPRT) accepts a change only when it is proven better.
   - **Gain:** small but proven, about +0.02 to 0.05 mean finish at 4-6 players.
   - **Cost:** about a week, pure C, no change to shipped size or speed.
   - **Risks:**
     - Overfitting to the opponent mix: tune against handwritten, robusta, cordite and octogen together.
     - Noise: detecting a 0.03 gain needs about 2000 paired deals per accept.
     - Podkidnoy needs its own pass.
   - **Measure:** SPRT with H0 = 0 against H1 = +0.03 finish, then a 3000-game ELO arena against the old build.
2. **A small NNUE-style value net as a rollout cut-off.**
   - **What:** a sparse input of hand, seen cards, trump, hand counts, deck and table, with int16 weights of about 20-100KB.
     It is trained in C on cordite playout averages, which is the NNUE trick of labelling with search, not single results.
   - **Use:** stop rollouts at about 24-32 plies and spend the time on more worlds at 6-8 players, the only regime still starved for samples.
   - **Gain:** speculative, +0.03 to 0.08 finish at 6-8 players only.
   - **Risk:** the simpler static cut-off already lost 5%, so this must clearly beat it.
     Do an offline go/no-go first: compare held-out rank correlation against the static leaf before touching the engine.
3. **A learned policy for the bot's own future moves inside rollouts.**
   - **What:** the bot's simulations currently model its own later moves as handwritten.
     A small distilled policy for our seat only, with handwritten kept for opponents.
   - **Gain:** +0.03 to 0.07 against search-like opponents, about zero against handwritten.
   - The already-built mc_tell-gated self-search (parked, never worse, 70x slower when it fires) is the alternative.

Dropped: alpha-mu, ISMCTS, CFR and ReBeL, deeper exact search, and a bigger transposition table.

### Recommended first experiment

Build the SPSA/SPRT harness around the existing paired runner and tune 6-8 bias constants at 4 and 6 players against a mixed field.
It is cheap, it attacks the measured weakness, and it gives every later idea a fair gate.
Expect a modestly stronger octogen, not a jump.
Foolish is a people-to-people game and the bots are secondary.

### Sources

- https://www.chessprogramming.org/Stockfish_NNUE
- https://github.com/glinscott/nnue-pytorch/blob/master/docs/nnue.md
- https://github.com/official-stockfish/Stockfish
- https://tests.stockfishchess.org (fishtest)
- https://www.chessprogramming.org/SPSA
- https://www.chessprogramming.org/Sequential_Probability_Ratio_Test
- https://dspace.cuni.cz/handle/20.500.11956/179615 (Durak AI thesis)
- https://mlanthology.org/ijcai/2016/bonnet2016ijcai-complexity (complexity of Durak)
- Long et al., "Understanding the Success of Perfect Information Monte Carlo Sampling", AAAI 2010
- Cowling, Powley and Whitehouse, ISMCTS, IEEE TCIAIG 2012
- Brown et al., ReBeL, arXiv:2007.13544
- Ginsberg, GIB, JAIR 2001
- Buro et al., skat inference, IJCAI 2009
- In repo: foolish/c/CORDITE_RESEARCH.md, OCTOGEN.md, LEAFBOOK.md, CORDITE.md

## 3. A* search (investigated 2026-10-27)

Plain A* with a hand-made heuristic: no.
Durak is adversarial (no single path to minimise), hidden until the deck empties, multi-player, and its endgame graph has cycles; the repo has already measured optimistic or relaxed opponent models losing strength.

A*-family ideas for two-player trees could apply only to the exact deck-empty 2-player solver (cordite_sim.c sim_solve_rec, at most 28 cards, 400k/250k node budgets):
- MTD(f), which equals SSS* given a transposition table (Plaat et al. 1996), needs a bound-storing TT first; today only exact values are stored.
- df-pn proof-number search (Allis 1994, Nagai 2002, Kishimoto and Müller) suits the binary "forced win or not" passes, but has to handle cycles and mate distance.

Found along the way: the solver searches moves in generator order (the comment above sim_solve_rec promises ordering the loop does not do) and has no iterative deepening, killers or history.

The ceiling is small: widening the solver changed only 0.25-0.5% of deals, and the hardest cases are cycles that need retrograde analysis, not forward search.

If ever tried, the order is:
1. move ordering plus iterative deepening;
2. a bound-storing TT;
3. MTD(f);
4. df-pn.

Measure on harvested positions (solved count and nodes per solve, with 100% value agreement), then a paired SPRT with the TT reset per game.
A learning exercise, not a strength lever.
