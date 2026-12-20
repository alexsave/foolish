// Game state, players, logs. Mirrors the TS structures in types.ts and the
// behaviors in common_utils.ts / actions/*.ts. We don't model the production
// fields (animations, ELO, message broadcasting) - only what the bots need.
#ifndef CNITRO_GAME_H
#define CNITRO_GAME_H

#include "card.h"
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

#define MAX_PLAYERS    8          // 2..8 players; deck size boundary is
                                  // configurable (see card.h).
#define MAX_HAND_SIZE  64         // generous; pickup can stack many cards.
#ifndef MAX_BATTLES
#define MAX_BATTLES    32         // build parameter; the shipped builds use 64
#endif
// THE MOST BATTLES A LEGAL TABLE HOLDS. Every battle's attack is its own card, a
// covered one's cover too, and every uncovered attack is matched by a card in
// the defender's hand: an attack is refused past the defender's hand
// (ENGINE_REJECT_DEFENDER_CAPACITY), a transfer past the next defender's
// (ENGINE_REJECT_PASS_CAPACITY), and a cover takes one of each. So a table of b
// battles holds 2b of the deck's cards, and b is at most half the full deck: 26.
// handle_attack and handle_pass write table_battles[] by this rule, so no
// build may be narrower than it; the cap check they also make is for a board
// no legal game reaches (a corrupt row, a hostile marshal, a bot's sampled
// world), which it refuses instead of writing past the array.
#define GAME_DECK_CARDS_MAX   (NUM_SUITS * (ACE_VALUE - MIN_VALUE_LARGE + 1))
#define GAME_LEGAL_BATTLES_MAX (GAME_DECK_CARDS_MAX / 2)
_Static_assert(MAX_BATTLES >= GAME_LEGAL_BATTLES_MAX, "MAX_BATTLES is narrower than a legal table");
#define MAX_DECK       64         // 36 for 2p, with slack.
#ifndef MAX_LOGS
#define MAX_LOGS       1024       // build parameter, sized on p99 - NOT on max.
                                  // Game length is unbounded (pickups can cycle,
                                  // even at 3p), so a max is only ever whatever
                                  // the sample happened to reach: the same config
                                  // gave max 641 over 400 games/pc and 853 over
                                  // 1500. p99 is stable; a max is not.
                                  //
                                  // MEASURED under the SHIPPED caps
                                  // (MAX_LOG_PAIRS=64 etc.), robusta, 400 full
                                  // games per player count, uncapped:
                                  //
                                  //   np   p50   p90   p99  p99.9
                                  //   2    116   144   169   181
                                  //   4    177   237   285   342
                                  //   6    368   459   531   550
                                  //   7    378   491   576   623   <- worst
                                  //   8    375   479   567   600
                                  //
                                  // 6+ players deal the 52-card deck, which is
                                  // why they run long - 7p is the worst case, not
                                  // 8p. The old 512 sat BELOW p99 for 6-8p and so
                                  // overflowed 2-5% of those games. 1024 is 1.8x
                                  // the worst p99 and 1.6x its p99.9.
                                  //
                                  // NO cap is safe, because the tail is unbounded
                                  // - this only makes overflow rare, it does not
                                  // retire it. Overflow is still ungraceful:
                                  // log_alloc DROPS records, so belief bots
                                  // silently forget discards AND
                                  // replay_encode_v6_from_game refuses the
                                  // truncated stream, leaving the game
                                  // unshareable and, over iMessage, UNSENDABLE.
                                  // The real fix is for the encoder not to need
                                  // the whole log (docs/IMESSAGE_BODY_CODEC.md
                                  // §4); raising this buys time, not correctness.
                                  //
                                  // MEASURE before changing it: the caps are not
                                  // independent. MAX_LOG_PAIRS truncates the CARDS
                                  // in a record, and belief bots read discard logs
                                  // back - so the native default (16) makes bots
                                  // play differently, and longer, than production
                                  // (64). A measurement at the wrong caps is not
                                  // about this game.
                                  //
                                  // Costs +66KB per FULL-SIZE Game (68,680 ->
                                  // 136,264) plus the 64 KiB g_io growth, which
                                  // the solve_ws overlay absorbs for free.
                                  // It does NOT touch the Monte-Carlo hot loop:
                                  // sampled-world slots are sized by WORLD_LOG_CAP
                                  // (cordite_sim.h WORLD_SLOT_BYTES), so a rollout
                                  // clone is 6,376 B at ANY MAX_LOGS, and beliefs
                                  // are built from the session log once and never
                                  // carried down the recursion. Nothing holds an
                                  // array of full Games.
                                  //
                                  // The session-log importers (bots.wasm, TS
                                  // MAX_KERNEL_LOGS) mirror this - move both.
                                  // rules.wasm overrides to 128 and is unaffected.
#endif

#define LOG_GAME_START      0
#define LOG_ATTACK          1
#define LOG_COVER           2
// A cover move logs one record per card. Every record after the move's first
// carries this in defender_index: it is the same move as the cover before it.
#define COVER_JOINS_MARK     1
#define LOG_PASS            3
#define LOG_PICKUP          4
#define LOG_GOOD            5
#define LOG_DISCARD         6
#define LOG_DEFENDER_CHANGE 7
#define LOG_PLAYER_OUT      8
#define LOG_DRAW            9

#define PLAYER_STATUS_IDLE  0
#define PLAYER_STATUS_READY 1
#define PLAYER_STATUS_IN    2
#define PLAYER_STATUS_OUT   3

#define GAME_STATUS_WAITING   0
#define GAME_STATUS_PLAYING   1
#define GAME_STATUS_GAME_OVER 2

// NOBODY LEADS OR DEFENDS YET: Game.first_attacker and Game.defender before the
// opening seats are known. Who leads is the lowest trump's holder, and the trump
// is not known until the flip, so a lobby (game_reset_to_lobby, table_create)
// and every board of the opening deal before ENGINE_HOOK_START_DEFENDER carry
// this in BOTH fields, and nothing else ever does (game_validate). A host needs
// no rule of its own for it: it matches no seat, so no seat is marked.
#define GAME_SEAT_NONE (-1)

// ---------- Rules variants (Game.rules) ---------------------------------
//
// PODKIDNOY, the throw-in game with no transfer: the defender may not hand the
// attack on by playing a card of the same rank (handle_pass / MOVE_PASS), and
// must cover or pick up. Perevodnoy - the transfer variant, which this engine
// has always played and still plays by default - is the bit CLEAR.
//
// The bit says NO-pass rather than pass-allowed so that a zeroed Game is the
// game every existing caller, fixture and stored replay already describes. It
// also matches the wire (msg_wire.h MSG_VARIANT_NO_PASS), which reserved a
// variant byte whose 0 has always meant "the classic 36-card game".
#define GAME_RULE_NO_PASS 0x01
// Every rule this kernel knows. A Game that names any other bit came from a
// kernel newer than this one, and is refused (game_validate GAME_INVALID_RULES)
// rather than played as a game it is not.
#define GAME_RULES_KNOWN GAME_RULE_NO_PASS

typedef struct {
    Card attack;
    Card defense;     // CARD_NONE when uncovered
} Battle;

// Each pair has a primary card and an optional target card. For COVER, target
// is the attack card the cover defends; otherwise unused.
//
// Capacity is a build parameter: the native arena keeps the compact 16 (its
// Game struct is memcpy-cloned in Monte-Carlo hot loops), while the WASM
// production build uses 64 (-DMAX_LOG_PAIRS=64) because the TS engine logs
// every card of a big pickup/discard and the replay codec needs them all.
#ifndef MAX_LOG_PAIRS
#define MAX_LOG_PAIRS 16
#endif
typedef struct {
    Card  primary;
    Card  target;
} LogPair;

typedef struct {
    int8_t  log_type;
    int8_t  player_idx;     // -1 = system event
    int8_t  defender_index; // -1 if not a defender_change (a LOG_COVER: see COVER_JOINS_MARK)
    int8_t  num_pairs;
    LogPair pairs[MAX_LOG_PAIRS];
} GameLog;

typedef struct {
    int8_t  status;            // PLAYER_STATUS_*
    int8_t  hand_count;
    bool    awaiting_attack;
    int8_t  strategy_key;      // application-defined; STRATEGY_KEY_HUMAN = a human seat
    Card    hand[MAX_HAND_SIZE];
    // No identity here: a seat's id and name live in the Roster beside the
    // Game (roster.h). Every Monte-Carlo node copies the players array, and
    // identity must not ride those copies.
} Player;

// THE REPETITION DRAW (c/REPETITION.md), the chess rule. A game is over, a draw,
// when the same position occurs for the third time, by any route. Every seat
// still in is then a fool; seats already out keep their places (game_fools).
//
// Positions are compared where a repeat can happen: right after a pickup that
// drew nobody a card. A pickup that refills a hand changes the stock, and a
// bout that ends on the discard changes the discard, so no position can come
// back across either. The history starts over whenever the stock count, the
// discard length or the set of seats still in changes.
//
// The ring holds the fingerprints (game_rep_position, 64 bits) of the last
// GAME_REP_RING checkpoints of this history. The third occurrence is the
// current fingerprint found twice in it, so a position that recurs every p
// checkpoints is caught when 2p <= GAME_REP_RING: periods up to 8. Two honest
// limits: a repeat spread wider than that is not caught, and two positions
// may share a fingerprint once in 2^64.
//
// 136 bytes, after the logs (Game.rep, Game.rep_live), so no clone of a head
// carries it; the durable row does (view.h STATE_BLOB_FORMAT_V7), with only
// the entries in use.
#define GAME_REP_RING 16
typedef struct {
    uint64_t fp[GAME_REP_RING];         // the checkpoints' position fingerprints
    int16_t  discard;                   // the history's discard_pile_length
    int16_t  stock;                     // and its stock: deck_count, plus 1 while the trump is under it
    uint8_t  in_mask;                   // and the seats still in
    uint8_t  fill;                      // checkpoints held, 0..GAME_REP_RING
    uint8_t  head;                      // the slot the next checkpoint takes
} GameRepetition;

// A POSITION, as the rule compares it: everything that matters for play, read
// from whichever model of the game is asking (the engine's Game, the replay
// codec's own model). Cards are bit card id. Hand order and the deck's order
// are not play: a hand is a set, and the stock cannot reorder without a draw,
// which starts a new history, so the stock's set stands for its order.
typedef struct {
    int8_t   rules;            // Game.rules
    int8_t   num_players;
    int8_t   power_suit;
    int8_t   first_attacker, defender;
    int8_t   has_flipped;      // the trump still under the stock
    int8_t   flipped;          // its card id, -1 without one
    int16_t  discard;
    int16_t  deck_count;
    uint64_t stock;            // the stock's cards
    uint32_t good_mask;
    int8_t   has_good_timestamp;
    int8_t   num_battles;
    int8_t   attack[MAX_BATTLES], defense[MAX_BATTLES];   // card ids, defense -1 uncovered
    int8_t   status[MAX_PLAYERS];
    uint8_t  awaiting;         // seats with awaiting_attack set
    uint64_t hand[MAX_PLAYERS];
    int8_t   num_eliminated;
    int8_t   elimination[MAX_PLAYERS];
} GameRepPosition;

typedef struct {
    int8_t  status;
    int8_t  num_players;
    int8_t  power_suit;
    int8_t  first_attacker;
    int8_t  defender;
    int8_t  num_battles;
    int16_t deck_count;
    int16_t discard_pile_length;
    bool    has_flipped;
    // Seed-dealt game: the deck was ChaCha-shuffled once at the deal and every
    // draw pops the top, so the whole game is reproducible from the seed. Set at
    // the deal, carried in the durable state blob (state format v2), and read by
    // every mid-game refill. Legacy (32-bit seed) games leave it false and draw at
    // random exactly as before. Not part of the ephemeral IO marshal.
    bool    deterministic_deck;
    // THE RULES THIS GAME IS PLAYED UNDER - a bitmask of GAME_RULE_*, 0 for the
    // classic defaults. A table's variant is a property of the GAME, not of the
    // process or of whichever host asked, because every device holding the same
    // chain must enumerate the same legal moves: the v6-family replay codec
    // codes each action as an INDEX into that state's legal-move menu, so two
    // devices that disagree about the rules do not merely play differently -
    // they decode each other's bytes as different moves.
    //
    // ZERO IS THE CLASSIC GAME, deliberately: every Game in this tree is born
    // from a memset, so a rules word whose empty value is the game we have
    // always played needs no edit at any of the hundreds of construction sites,
    // and a host that has never heard of a variant cannot accidentally start
    // one. The sense of each bit is chosen to keep that true (see
    // GAME_RULE_NO_PASS).
    int8_t  rules;
    Card    flipped;
    Card    deck[MAX_DECK];
    Battle  table_battles[MAX_BATTLES];
    Player  players[MAX_PLAYERS];

    // Elimination order: indices into players[]; length = num_eliminated.
    int8_t  elimination_order[MAX_PLAYERS];
    int8_t  num_eliminated;

    // good_players: bitmask of player indices that have said good.
    uint32_t good_players_mask;
    bool     has_good_timestamp;
    // THIS GAME CARRIES THE REPETITION RULE'S RING (`rep`, after the logs): a
    // full Game its owner attached (game_rep_attach). The ring lies past the
    // logs, where a slot holding only the head (a solver child, a client slot)
    // or a short log (a sampled world) has no storage, so nothing touches it
    // unless this is set, and every copy of a head into other storage clears it
    // (game_copy_head). It sits in what was padding, so no field moved.
    bool     rep_live;

    // Log storage control for SHORT-log instances (sampled-world slots whose
    // logs[] array is allocated smaller than MAX_LOGS - see WORLD_LOG_CAP in
    // cordite_sim.h). 0 (the default everywhere else) = full MAX_LOGS
    // capacity, byte-identical behavior to before these fields existed.
    // When log_cap > 0, log_alloc keeps ONLY LOG_DISCARD entries (the one
    // log type any rollout policy reads back) up to log_cap, and log_virt
    // counts every append - kept or filtered - so the MAX_LOGS capacity
    // cliff lands on exactly the same append as a full-size instance.
    int16_t  log_cap;
    int16_t  log_virt;
    // THE LOG ARRAY'S ROOM for a slot that holds fewer than MAX_LOGS records but
    // must keep EVERY type (the client's delta slot, client_table.c, which
    // rebuilds one commit's event walk and needs all of its records): log_alloc
    // drops an append once num_logs reaches it. 0 (the default everywhere else,
    // and what every import and state_canonical pin) is the full MAX_LOGS. It
    // sits in what was padding before num_logs, so no field after it moved.
    int16_t  log_room;

    // Logs (append-only).
    int      num_logs;
    GameLog  logs[MAX_LOGS];
    // The repetition draw's memory (GameRepetition above), LAST and outside the
    // head on purpose: no Monte-Carlo clone, solver child, sampled world or
    // snapshot copies it, so their sizes are what they were. Only a full Game
    // with rep_live set reads or writes it; the durable row (view.h v6) and the
    // server's resident (table.h TableResident) carry it between operations.
    GameRepetition rep;
} Game;

// May the defender transfer in this game? THE question every menu, every
// validator and the replay codec ask, in one place, so none of them can spell
// the test differently.
static inline bool game_pass_allowed(const Game *g) {
    return (g->rules & GAME_RULE_NO_PASS) == 0;
}

// TEST-ONLY: every transfer this thread has APPLIED, wherever it was applied -
// a real move (handle_pass) or a Monte-Carlo world's (cordite_sim.c
// sim_apply_pass, which every bitboard rollout and solve of every brain goes
// through). A transfer inside a rollout leaves no other trace: the move a bot
// returns is still off the real menu, and only the values it was chosen by are
// wrong. So a test that plays podkidnoy positions reads this to prove no
// search anywhere assumed the transfer. Compiled into the native builds only
// (c/Makefile CFLAGS); no shipped module carries it.
#ifdef CD_PASS_PROBE
extern _Thread_local long game_pass_probe;
#define GAME_PASS_PROBE_HIT() ((void)game_pass_probe++)
#else
#define GAME_PASS_PROBE_HIT() ((void)0)
#endif

// ---------- RNG ---------------------------------------------------------

// Two independent rng.h splitmix64 streams: the draw stream (game_random) and
// the strategy stream (random_strategy_random). game_set_seed also selects the
// legacy 32-bit deal, whose cards come from the draw stream.
void   game_set_seed(uint32_t s);
double game_random(void);            // 0..1
uint32_t game_random_u32(void);

// The wide deal seed's length: two 128-bit ChaCha lanes. A SHORT seed does not
// half-seed the deal - it silently leaves wide mode off and degrades the game
// to the legacy 32-bit seed, which is catastrophic for any host that must
// reproduce a deal from it (iMessage deals the same game on both devices; the
// v6 replay encoder re-derives a finished game's true hands from it). So the
// length is a named constant every producer and consumer rejects against,
// rather than a 32 repeated at each call site.
#define FOOLISH_SEED_LEN 32

// Wide, reproducible, full-universe deal seed (see deal_rng.h). Supplying
// FOOLISH_SEED_LEN bytes (two 128-bit lanes) switches the DEAL's random card
// picks from the 32-bit-seeded draw stream to an unbiased ChaCha stream - lifting reachable
// deals from 2^32 to the whole 52!/36! space and making the deal reproducible
// from the seed. len must be >= FOOLISH_SEED_LEN; fewer bytes is ignored (wide
// mode stays off). Any later game_set_seed() call turns wide mode back off, so
// the legacy 32-bit path and its pinned test streams are byte-for-byte
// unchanged when no wide seed is set.
void   game_set_deal_seed_bytes(const uint8_t *seed, int len);
int    game_deal_seed_active(void);  // 1 if a wide deal seed is in effect

// Save/restore the DEAL RNG - the wide flag plus the ChaCha stream position -
// the same idea as game_rng_get/set one level down. A scratch re-deal
// (replay_encode_v6_from_game re-derives a finished game's deal from its seed)
// calls start_game, which consumes the stream and sets wide mode; wide mode is
// read by draw_index for EVERY game in this thread, so a re-deal that did not
// put it back could change how the NEXT game in a warm isolate draws. Opaque
// blob, sized by a static assert in game.c.
#define GAME_DEAL_RNG_STATE_MAX 144
void   game_deal_rng_get(unsigned char out[GAME_DEAL_RNG_STATE_MAX]);
void   game_deal_rng_set(const unsigned char in[GAME_DEAL_RNG_STATE_MAX]);

// A seed-dealt game records deterministic_deck=true in its state (see the Game
// field). Mid-game kernel calls need no seed: deserializing the durable blob
// restores that flag, and draws pop the pre-shuffled deck. game_set_seed()
// clears the wide flag; the persisted per-game flag is untouched by it.

// Save/restore the draw stream's state (all 64 bits of it). Lets a strategy run internal
// simulations (which consume game_random via draws and rollout policies)
// without perturbing the outer game's random stream, and gives all
// simulations of competing moves identical RNG streams (common random
// numbers). Purely additive - no behavior change for existing callers.
uint64_t game_rng_get(void);
void     game_rng_set(uint64_t s);

// Seeds the strategy stream, and restores one: the state is the whole seed.
void     random_strategy_set_seed(uint64_t s);
double   random_strategy_random(void);
uint64_t random_strategy_rng_get(void);

// A 32-bit RNG seed from `base` (the SERVER-ONLY secret derived from
// games.game_seed, 0 when a game has none), a per-use `salt`, and the PUBLIC,
// replay-recoverable board: positions, deck/discard sizes, each seat's hand
// COUNT and the table. Reproducible from a shared replay, different every
// decision, unpredictable without `base`. Never 0.
uint32_t game_state_seed(const Game *g, uint32_t base, uint32_t salt);

// The salt of each stream a host seeds from game_state_seed, distinct so no two
// streams start from the same value on the same board: the draw stream
// (game_random) as a move applies, the strategy stream (random_strategy_random)
// as a bot decision starts, and the draw stream again as that decision's search
// starts, so its rollouts read nothing a module's earlier work left behind.
#define GAME_SEED_SALT_DRAW      0u
#define GAME_SEED_SALT_STRATEGY  0x9E3779B9u
#define GAME_SEED_SALT_SEARCH    0x85EBCA6Bu

// ---------- Engine observation hooks ------------------------------------
//
// Optional callback fired at exactly the points where the production TS
// server captured an intermediate game-state snapshot for an animation
// event (see actions/*.ts). NULL (the default) costs nothing; the WASM
// bridge installs one to reconstruct the TS AnimationEvent stream from C
// transitions. `aux` is the acting/affected player index, or the battle
// index for ENGINE_HOOK_COVER.

#define ENGINE_HOOK_ATTACK           1
#define ENGINE_HOOK_OUT              2
#define ENGINE_HOOK_COVER            3
#define ENGINE_HOOK_DISCARD          4
#define ENGINE_HOOK_DRAW             5
#define ENGINE_HOOK_DEFENDER_MOVE    6
#define ENGINE_HOOK_PASS             7
#define ENGINE_HOOK_PICKUP           8
#define ENGINE_HOOK_MAGIC_TRANSITION 9
#define ENGINE_HOOK_TRASH            10
#define ENGINE_HOOK_START_MAGIC      11
#define ENGINE_HOOK_DEAL             12
#define ENGINE_HOOK_FLIPPED          13
#define ENGINE_HOOK_START_DEFENDER   14

// _Thread_local (Stage 5, SERVER_SCALING.md): bot_drive's choose_move saves,
// clears and restores this hook around every bot decision (see bot_drive.c),
// which is a WRITE - safe under the old single g_kernel_lock (one kernel
// mutation in flight process-wide) but a write/write race the instant two
// DIFFERENT games' bot_drive calls run concurrently. Thread-local makes each
// thread's save/restore act on its own instance; wasm neutralizes this via
// c/Makefile's `-D_Thread_local=` (single-threaded module, so a plain global
// is unchanged), and every other single-threaded caller (tests, iOS, replay
// tooling) is likewise unaffected - same reasoning as g_seed/g_rand_seed above.
extern _Thread_local void (*engine_snap_hook)(const Game *g, int tag, int aux);

// THE VIEWER'S OWN DRAWS, handed to an apply that runs on a MASKED board (the
// client's rebuild of a delta cast, client_table.c). On a masked board every
// stock card is the same placeholder, so a refill draws the right COUNT and
// nobody's identities; the viewer's own new cards are the one thing the board
// cannot know, and the server says them (evwire.h EVW_CAST_DELTA's reveal
// list). While this points at a list, every card draw_up_to_six draws for
// `seat` is replaced by the list's next card, in draw order - the trump drawn
// last off an empty stock included. A draw the list has no card for counts in
// `missing`, and the caller refuses the rebuild. NULL (the default, and every
// server and bot path) costs one test per refill draw. Thread-local for the
// reason engine_snap_hook is.
typedef struct {
    int         seat;
    const Card *cards;
    int         n;
    int         at;        // cards used so far
    int         missing;   // draws for `seat` past the list's end
} EngineReveal;
extern _Thread_local EngineReveal *engine_reveal;

// EVERY HOOK OF ONE DEAL: one ENGINE_HOOK_DEAL per dealt card (deal_initial
// goes round the table a card at a time), then START_MAGIC, FLIPPED and
// START_DEFENDER. It is the largest burst the engine fires in one operation -
// a mid-game action's worst is about a dozen - so every snapshot store that can
// capture a deal is sized to hold this many, and a store sized for
// the old per-seat deal fails to COMPILE rather than silently losing the flip.
// MAX_SNAPS below is that size, and it carries the assert.
#define ENGINE_DEAL_HOOKS (MAX_PLAYERS * CARDS_PER_PLAYER + 3)

// THE size of every snapshot store that captures a deal and reads it back: the
// Table's (table.c, the server's deal) and the replay walker's (replay_steps.c,
// a replay's opening step). One number for both, so neither can be sized for a
// deal the other cannot hold. The deal is the largest operation (51 hooks at
// eight seats); a mid-game window's measured worst is 12 over 63K games
// (tests/l1_measure.c: a round transition, MAGIC + TRASH + the per-seat refill
// draws; a bot cycle bundles silent actions, which fire next to nothing, ahead
// of its one visible action). 64 holds the deal with 13 to spare. A store that
// overflows drops the hook (see snap_room.h), it never corrupts. A resident
// table's action ring is not one of these: it holds one action window, never
// reads a deal back, and is sized by SNAP_RING_CAP (its owner says why).
#ifndef MAX_SNAPS
#define MAX_SNAPS 64
#endif
_Static_assert(MAX_SNAPS >= ENGINE_DEAL_HOOKS, "MAX_SNAPS cannot hold one deal's hooks");

// ---------- Rejection reasons --------------------------------------------
//
// Why the last handle_* / validation returned false. The TS bridge maps
// these to the exact production error messages; native callers may ignore
// them. Reset to ENGINE_REJECT_NONE at the top of every handler.

#define ENGINE_REJECT_NONE                0
#define ENGINE_REJECT_NOT_PLAYING         1
#define ENGINE_REJECT_EMPTY               2
#define ENGINE_REJECT_IS_DEFENDER         3
#define ENGINE_REJECT_NOT_DEFENDER        4
#define ENGINE_REJECT_NOT_IN_HAND         5
#define ENGINE_REJECT_DUPLICATES          6
#define ENGINE_REJECT_NOT_SAME_VALUE      7
#define ENGINE_REJECT_NOT_FIRST_ATTACKER  8
#define ENGINE_REJECT_VALUE_NOT_ON_TABLE  9
#define ENGINE_REJECT_DEFENDER_CAPACITY   10
#define ENGINE_REJECT_NO_UNCOVERED        11
#define ENGINE_REJECT_ATTACK_NOT_ON_TABLE 12
#define ENGINE_REJECT_CANNOT_COVER        13
#define ENGINE_REJECT_NO_TABLE_CARDS      14
#define ENGINE_REJECT_COVER_PRESENT       15
#define ENGINE_REJECT_PASS_VALUES         16
#define ENGINE_REJECT_PASS_CAPACITY       17
#define ENGINE_REJECT_NOT_IN_STATUS       18
#define ENGINE_REJECT_ALREADY_GOOD        19
#define ENGINE_REJECT_FIRST_MUST_ATTACK   20
#define ENGINE_REJECT_PASS_OVERFLOW       21
// The transfer is not part of THIS game's rules (GAME_RULE_NO_PASS). Its own
// reason rather than one of the pass-validity codes above, because it answers a
// different question: those say "that transfer is illegal", this says "there
// are no transfers here".
#define ENGINE_REJECT_PASS_DISABLED       22

// _Thread_local (Stage 5): every handle_* writes this at entry and the caller
// reads it right after - with two games' handle_* calls running on different
// threads (per-game locks, no shared kernel lock) a process-wide instance is a
// write/write and read/write race between unrelated games. Thread-local keeps
// each thread reading only what its own handle_* just wrote. See the
// engine_snap_hook comment above for the wasm/single-thread transparency note.
extern _Thread_local int engine_last_reject;

// ---------- Imported-state validation -----------------------------------
//
// A Game that crosses a trust boundary - the transient IO marshal from a host,
// a durable blob out of a database row, a server view decoded on a client - is
// checked HERE, once, before the kernel adopts it. The decoder (view.c
// state_get) clamps COUNTS so it can never corrupt memory; this checks VALUES:
// that every status, seat index, card and mask is one the kernel could itself
// have produced. Hosts do not repeat these checks; they surface the code.
//
// Returns GAME_VALID (0) or one negative GAME_INVALID_* reason. The numbers are
// the wire to every host's message table (they reach these through the
// generated constants, sdk/ts/gen/game_layout.bots.ts) - append, never
// renumber. c/tests/tests.c test_table_load_refuses_a_board_it_could_not_have_made
// pins one case per family at both doors.
#define GAME_VALID                     0
#define GAME_INVALID_COUNT            (-1)  // a count on the wire exceeded its capacity, or a masked board hides more cards than its deck has left
#define GAME_INVALID_STATUS           (-2)  // Game.status is not a GAME_STATUS_*
#define GAME_INVALID_NUM_PLAYERS      (-3)  // too few seats for a dealt game
#define GAME_INVALID_PLAYER_STATUS    (-4)  // a Player.status is not a PLAYER_STATUS_*
#define GAME_INVALID_POWER_SUIT       (-5)  // power_suit is not a suit
#define GAME_INVALID_SEAT             (-6)  // first_attacker/defender is not a seat (or GAME_SEAT_NONE outside a lobby or the opening deal)
#define GAME_INVALID_ELIMINATION      (-7)  // elimination order: bad seat, repeat, or too long
#define GAME_INVALID_GOOD_MASK        (-8)  // a good bit for a seat that does not exist
#define GAME_INVALID_CARD             (-9)  // a card that is not a card of this game's deck
#define GAME_INVALID_DUPLICATE_CARD   (-10) // one card in two places
#define GAME_INVALID_FLIPPED          (-11) // the face-up trump is not of the power suit
#define GAME_INVALID_LOBBY_CARDS      (-12) // a WAITING game holds a card, a battle, a flip, an out or a good
#define GAME_INVALID_RULES            (-13) // Game.rules names a rule this kernel does not know (GAME_RULES_KNOWN)

// game_validate flag: `g` came from a MASKED view (view.c state_get masked=1),
// so the deck and the hands may hold card.h's CARD_HIDDEN placeholder where the
// viewer cannot see. A placeholder passes and is counted; every real card is
// still checked, wherever it sits.
#define GAME_VALIDATE_MASKED 1

int game_validate(const Game *g, int flags);

// ---------- Helpers -----------------------------------------------------

bool can_cover(Card attack, Card defense, int power_suit);
int  get_next_player_index(const Game *g, int current);
// The fool of a game that is over on its seats' statuses, or -1 while it runs.
// A game lost on cards has one: the lone seat still IN. A REPETITION DRAW
// (GameRepetition above) has every seat still IN as a fool, and this returns
// the LOWEST of them, so `>= 0` still means "over" to every caller; ask
// game_fools for all of them. A finished board whose seats the table parked
// (READY/IDLE) reads -1 here, as it always has: game_fools reads the
// elimination order instead.
int  game_done(const Game *g);
// EVERY FOOL of a finished game, as a seat mask: every seat the elimination
// order does not name. One seat for a game lost on cards, every seat still in
// for a repetition draw. 0 while the game runs (or in a lobby). Read from the
// status and the elimination order only, so it answers the same on a live
// board, a parked one and any board a host was sent.
uint32_t game_fools(const Game *g);
// Did the game end as a repetition draw? More than one fool.
bool game_drawn(const Game *g);

// May a log record name this seat (its player_idx or defender_index)? A seat of
// the table, or -1 for none. The log doors (table.c table_set_session_log,
// wasm_bots_api.c wasm_import_logs) refuse a record that names any other: every
// brain reading the logs indexes its per-seat arrays by them.
static inline bool game_log_seat_ok(const Game *g, int seat) {
    return seat == -1 || (seat >= 0 && seat < g->num_players && seat < MAX_PLAYERS);
}

// THE RULE ITSELF, for every model of a game that must call the draw where the
// engine does: the engine (game.c, at the end of handle_pickup) and the replay
// codec's own model (replay.c RModel). One owner of the position's fingerprint
// and of the ring, so the two cannot disagree.
//
// game_rep_position: the fingerprint of a position. Exact-state defined: it
// folds, each through splitmix64, rules, num_players, power_suit,
// first_attacker, defender, has_flipped, flipped, discard, deck_count, stock,
// good_mask, has_good_timestamp, num_battles and each battle's attack and
// defense, then per seat status, awaiting and hand, then num_eliminated and
// the elimination order - in that order.
uint64_t game_rep_position(const GameRepPosition *p);
// game_rep_checkpoint: a checkpoint, right after a pickup that drew nobody a
// card. Starts a new history when `stock`, `discard` or `in_mask` differ from
// the ring's, records `fp`, and returns true when `fp` was already held twice:
// the position's third occurrence.
bool game_rep_checkpoint(GameRepetition *r, uint64_t fp, int stock, int discard, uint32_t in_mask);

// MARKS `g` A FULL GAME THAT CARRIES THE RULE (Game.rep_live) and starts its
// ring empty. EVERY DEAL attaches its own Game (start_game, start_game_with_deck),
// unless the Game marks itself a short slot (log_cap or log_room); a Game that is
// loaded rather than dealt is attached by its owner (table_init, the wasm bridge's
// state load). A Game nobody attached plays without the rule: a solver child, a
// sampled world, a client's masked board.
void game_rep_attach(Game *g);

// THE ONE WAY TO COPY A HEAD (the first `n` bytes of a Game, at most
// offsetof(Game, logs)) into other storage: the bytes, with rep_live cleared,
// because the copy's storage is not known to hold a ring. tests/
// rep_head_copies.sh fails the build on any other memcpy of a Game prefix.
void game_copy_head(Game *dst, const Game *src, size_t n);

// A seat whose strategy_key is this is a HUMAN: the auto-driver (bot_drive) must
// not act for it. strategy_key is otherwise a bot's roster index (>= 0), so this
// sentinel never collides. It is application-defined data the host writes and is
// NOT serialized (identity stays with the caller, see the Player comment) - but
// it is the one value the kernel reserves, so a host that marks its human seats
// can ask the kernel for the drive mask (game_human_mask) instead of tracking an
// is_ai array of its own.
#define STRATEGY_KEY_HUMAN (-1)

// The seats the auto-driver must NOT act for: those a host marked human. A host
// passes this to bot_drive instead of hand-rolling the mask from its own roster.
// bot_drive still takes an EXPLICIT mask, so replay/spectate can drive every
// seat by passing 0 regardless of who is marked human.
uint32_t game_human_mask(const Game *g);

// ---- the lobby (docs/SERVER_LIFECYCLE_CONSOLIDATION.md L1) ----------------
//
// Both servers hand-rolled these three, with a byte-identical start predicate
// and no kernel call between them. They are decisions about a game of Durak -
// who may sit down, when a lobby is allowed to deal - so they are the kernel's.
// What stays with the host is identity (names, ids, tokens) and its own
// bookkeeping, exactly as elsewhere.

// Seat one player in a WAITING game. `strategy_key` is the seat's KIND:
// STRATEGY_KEY_HUMAN, or a bot's STRAT_* brain id.
//
// A human lands IDLE and has to ready up; a bot lands READY, because a bot
// always is. That asymmetry is the lobby's one rule about kinds and it was
// written out at four call sites across two servers.
//
// Returns the new seat index, or -1 if the game is not WAITING or is full. The
// host records the seat's id and name in its Roster (roster.h).
int game_lobby_seat(Game *g, int strategy_key);

// HAS THIS LOBBY A SEAT LEFT? `seats` taken, in a game that has not dealt
// (`waiting`). The one predicate behind game_lobby_seat and the lobby view's
// offer to sit down (client_table.h ViewRules.can_join), so a screen never
// offers a seat the kernel then refuses.
int game_lobby_has_room(int seats, int waiting);

// Mark a seated player READY. Returns 1 if that changed anything, else 0
// (an out-of-range seat, or a game that is no longer WAITING).
int game_lobby_ready(Game *g, int seat);

// May this lobby deal? Two or more seats, all of them READY.
//
// The predicate both servers spelled out for themselves. The web said
// "every player READY and >= 2"; the native server said ">= 2 and every
// non-bot seat's seat_ready flag", which is the same thing only because
// bots are seated READY - a coincidence of two implementations that a
// single one does not have to rely on.
int game_lobby_can_deal(const Game *g);

// Unseat one player from a WAITING game: the seats above move down one, as the
// table's roster does (roster_seat_remove). Returns 1, or 0 for a game that is
// not WAITING or a seat out of range (nothing changed).
int game_lobby_unseat(Game *g, int seat);

// Reseat a WAITING game: new seat i is old seat perm[i]. n must be the seat
// count and perm a permutation of it. Returns 1, or 0 with nothing changed.
int game_lobby_reorder(Game *g, const int8_t *perm, int n);

// MAY THIS SEAT CHOOSE THE RULES (Game.rules)? From a seat (`seat` >= 0, -1 for
// somebody who is not at the table), and only while the lobby has not dealt
// (`waiting`). THE one predicate, for every host: the online table
// (table_set_rules, and the lobby view's ViewRules.can_set_rules) and the
// iMessage lobby (msg_wire.h msg_lobby_can_set_rules, whose lobby is a WAITING
// envelope by construction) ask it, so neither spells the rule its own way.
//
// A spectator SEES the rules - they are as much "what game is this" as the
// player list - but cannot move them: the change is a fact about the table, so
// it has to be made by somebody at it. Once the game is dealt the rules are the
// game being played, and nobody may change them. Who changed them last is NOT a
// question here: the iMessage lobby withholds Start from its changer
// (msg_lobby_offered), the online table has no such gate, and a change clears
// nobody's Ready.
int game_lobby_can_set_rules(int seat, int waiting);

// Set a WAITING game's rules: `passing` 1 the classic passing game, 0 podkidnoy
// (GAME_RULE_NO_PASS; the boundary sense, docs/PODKIDNOY.md). Returns 1 when the
// rules changed, 0 for a game that is not WAITING, a `passing` that is neither 0
// nor 1, or the rules it already has (nothing changed).
int game_lobby_set_rules(Game *g, int passing);

// Reorder a seat's own hand: new card i is old card idx[i]. The permutation
// check is load-bearing - n must equal the hand count and each index be used
// exactly once, or a hostile request mints duplicate cards. Returns 1, or 0
// with nothing changed.
int game_rearrange_hand(Game *g, int seat, const unsigned char *idx, int n);

// Seat `n` players and DEAL, in one kernel call - the whole "go from a lobby to a
// dealt board" the hosts used to hand-roll. Sets the seat count; if
// `strategy_keys` is non-NULL, writes each seat's kind (STRATEGY_KEY_HUMAN, or a
// bot roster index); then deals via start_game, which assigns each seated
// player's status. Pass NULL to keep the strategy_key the seats already hold (a
// host that wired kinds incrementally as players joined). The host owns identity
// (ids, names, tokens) in its Roster; the deal never touches it. A bad seat count (n < 2 or > MAX_PLAYERS) is a no-op.
void game_seat_and_deal(Game *g, const int8_t *strategy_keys, int n);
// Records the end of a game on its OWN status: once game_done fires, the kernel
// (not each host) flips g->status to GAME_OVER, so g->status is the single
// lifecycle truth every view carries and no server recomputes game_done to keep
// a parallel status of its own. Idempotent; a no-op mid-game or in a lobby. The
// apply paths (awire_apply, bot_drive) call it after a move settles.
void game_settle_status(Game *g);
void start_game(Game *g);

// start_game with the deck supplied instead of shuffled: `deck` is the
// PRE-deal pile in pop order (deal_initial takes CARDS_PER_PLAYER per seat,
// player-major, then the flip). Everything after the deck exists - the deal,
// the flip, first_attacker/defender, and every snapshot hook - is the SAME
// code start_game runs, so a game rebuilt this way is a real played game and
// not a projection of one.
//
// This is how a v6 replay comes back to life (replay_steps.c): its decode
// yields the exact hands and the exact draw order, which is exactly a deck.
// The caller owns feasibility - a deck that cannot produce the recorded game
// simply produces a different one; replay_steps_v6 is the checked entry.
void start_game_with_deck(Game *g, const Card *deck, int n_deck);

// Pin the opening seat for the ONE deal that cannot derive it: when no player
// holds a trump, the engine rolls for the first attacker, and a replay has no
// way to reproduce that roll. A replay passes the seat its code recorded; -1
// (the default) restores the roll. Consulted only on that branch - see
// determine_lowest_power_index. Set it before start_game*, clear it after.
void game_force_first_attacker(int seat);

// THE FOOL'S PENALTY. A rematch played by the SAME people in the SAME cycle
// does not open on the lowest trump: it opens on the seat to the RIGHT of the
// previous game's fool, so the fool is the first player attacked. (Right, not
// left: attacks travel to the attacker's left - see the rulebook's Attacking
// section - so the seat to the fool's right is the one whose attack lands on
// the fool.) This pins that seat for the next deal; -1 (the default) restores
// the ordinary lowest-trump derivation.
//
// UNCONDITIONAL, unlike game_force_first_attacker: it overrides a seat the
// deal could perfectly well derive. Set it before start_game*, clear it after.
// Who is entitled to it is NOT decided here - msg_wire.c owns that rule
// (msg_rematch_opening) and the answer travels on the wire, so every device
// deals the same board.
void game_open_at_seat(int seat);

// What the last deal DERIVED for its opening seat, before any override: the
// lowest-trump seat, or -1 when no player was dealt a trump. A v8 replay code
// records this so a rebuilt deal can still be checked against it even when the
// override decided the actual opener.
int game_derived_opening(void);

// The lobby a finished game resets to on "continue"/rematch - the one
// definition of that transition (docs/C_CORE_CONSOLIDATION.md F6). Three hosts
// hand-zeroed this list independently: the server (handleContinue), the web
// client (clientReconcile.resetToLobby, which had to "match byte-for-byte or
// the UI snaps"; the web now asks the kernel, client_table.h CLIENT_EDIT_LOBBY),
// and iOS was specced to port it a third time.
//
// `bot_mask` bit s = seat s is a bot, which resets to READY; humans reset to
// IDLE. It is a PARAMETER because it cannot be a guess: seat identity
// (strategy_key, and the id and name the Roster holds) is deliberately not in the state blob -
// it lives with the caller - so the kernel is told, not left to infer.
//
// Logs are left alone: this is a board reset, not a new game. start_game
// clears them.
void game_reset_to_lobby(Game *g, unsigned int bot_mask);

// In-place game clone (used by collect's `before` snapshot).
void game_clone(Game *dst, const Game *src);

// ---------- Action handlers (return false on validation failure) --------

bool handle_attack(Game *g, int player_idx, const Card *cards, int n_cards);
bool handle_cover(Game *g, int player_idx,
                  const Card *cover_cards, const Card *attack_cards, int n);
bool handle_pass(Game *g, int player_idx, const Card *cards, int n_cards);
bool handle_pickup(Game *g, int player_idx);
bool handle_good(Game *g, int player_idx);
// Marks the last cover logged as part of the move before it, for a caller that
// applies one move's covers one at a time (a replay).
void game_log_join_cover(Game *g);

// THE GOODS A VIEWER IS SHOWN: good_players_mask while every attack on the
// table is covered, and 0 otherwise.
//
// A good is only a real "good" (Russian "bito") over a fully covered table -
// that is the one a human can say (play_can_say_good), and the one a badge
// turns for. The kernel also lets a BOT say good over an uncovered table
// (legal.c: "GOOD IS ALWAYS HERE WHILE THE SEAT HAS NOT SAID IT"), because that
// is how a bot declines to throw in and leaves the eligible set. That one is a
// SILENT good: in the real game you skip attacking by not attacking. It is
// never animated, never pushed on its own and never paced as a move - the next
// card clears it anyway (every attack, cover, transfer and pickup zeroes the
// mask), so no board a viewer is told about ever wears it.
//
// bot_drive.c classify() and table.c goods_changed both ask THIS mask, not the
// raw one, so the two can never disagree about which goods are silent.
uint32_t game_shown_good_mask(const Game *g);

// The goods `viewer` (a seat, or negative for a spectator) may read off a board
// sent to them: while an attack is uncovered only their own, otherwise all. An
// empty table keeps them: the sweep that closes a bout still wears its checks.
uint32_t game_viewer_good_mask(const Game *g, int viewer);

// Is `seat` expected to attack or throw in: the bout asked it to
// (Player.awaiting_attack), it is still in, it is not the defender, and it has
// not said good. The one reading of the flag: state_put (view.c) writes this,
// never the raw field, and every board a host or a client slot holds came
// through those bytes, so a good that the next move withdraws leaves nothing
// behind on any of them.
bool game_seat_awaiting(const Game *g, int seat);

// ---------- Loop helpers ------------------------------------------------

bool should_bot_act(const Game *g, int bot_idx);

// IS THIS SEAT BOT WORK? A bot's seat, still in, in a game that is playing. The
// one rule behind "does this table have bots playing", over only the facts it
// reads, so the server's table (table.h table_needs_bots) and a client's board
// (client_table.h ViewRules.needs_bots) are asked the same question. It asks
// whether there is bot work AT ALL, not whether a bot may act this instant
// (turn_may_act below). The row's needs_bots column, which a server's heartbeat
// scans, is the second question (table.h table_bots_due): asking this one there
// kicked every game against a bot once a minute while its human sat on a move.
static inline bool seat_needs_bot(int game_status, int seat_status, bool is_bot) {
    return is_bot && game_status == GAME_STATUS_PLAYING && seat_status == PLAYER_STATUS_IN;
}

// The turn rule should_bot_act applies, over only the facts it reads, so a board
// that is not a Game (client_table.h TableView) is asked the same question: a
// playing seat that is in may act on an empty table only as the first attacker,
// as the defender only while an attack is uncovered, and as an attacker until it
// has said good.
static inline bool turn_may_act(int game_status, int seat_status, int seat, int num_battles, bool all_covered,
                                int first_attacker, int defender, uint32_t good_mask) {
    if (game_status != GAME_STATUS_PLAYING || seat_status != PLAYER_STATUS_IN) return false;
    if (num_battles == 0) return seat == first_attacker;
    if (seat == defender) return !all_covered;
    return !(good_mask & (1u << seat));
}

// Public entries for the two round-lifecycle phases the TS server also
// exposed standalone (executeRoundTransition / refillPlayerHandsWithEvents).
void engine_run_round_transition(Game *g);
void engine_run_refill(Game *g);

#endif
