// Game engine - direct port of the TypeScript server's common_utils and
// actions/* (deleted since). We keep the same semantics around defender rotation, draw
// order, elimination order, good_players reset, etc.
//
// Where TS does `Math.random()` we call game_random(); where the random
// strategy uses its own seed we call random_strategy_random(). The split
// matches what nitro_collect.ts does (`Math.random = seededRandom` and
// `setRandomSeed(seed)`).

#include "game.h"
#include "awire.h"
#include <string.h>

#include "../../../shared/c/deal_rng.h"
#include "../../../shared/c/rng.h"
#include "../../../shared/c/fnv.h"

// ---------- RNG (two independent splitmix64 streams) ----------
//
// Both streams are rng.h's one generator. Neither is re-derived from anything
// a player holds: every production deal is the ChaCha stream below (a 32-byte
// seed), and the draw and strategy streams are reseeded from game_state_seed
// before every bot decision and every applied move, so changing them changes
// which move a bot picks, never a game anyone already has. Only the legacy
// 32-bit deal (game_set_seed, used by native tools and the golden fixtures)
// draws its cards from g_seed.
//
// Both are _Thread_local so multiple worker threads can each run their own
// game(s) without racing. Default seeds are fixed so a thread that never calls
// game_set_seed/random_strategy_set_seed still produces a well-defined
// sequence.

static _Thread_local uint64_t g_seed = 1237;
static _Thread_local uint64_t g_rand_seed = 1;

static _Thread_local int g_deal_wide = 0;
static _Thread_local DealRng g_deal_rng;

// Fisher-Yates over the whole deck, driven by the ChaCha stream. Called once at
// the deal; afterwards draws just pop, so this is the only shuffle in a game.
//
// NOTE for future optimizers: yes, we materialize the full shuffle up front and
// persist the deck in the state blob, rather than storing just the seed + a draw
// index and re-deriving cards on demand. That is deliberate and measured - do
// not "optimize" it away:
//   - Space: the deck is smaller than the seed. A 2p deck is 36 cards → ~23
//     bytes after the deal, shrinking to 0; the seed+index alt is a flat 34 B.
//     Measured over a full game the deck averaged 9.5 B and never exceeded the
//     alt's 34 B (docs/GAME_DETERMINISM_FIX.md).
//   - Latency: draws become an O(1) pop. Seed-on-demand would re-run this
//     shuffle (~522 ns) on every drawing move - 20-40× per game - for that
//     negative space "saving".
//   - Size: ChaCha (deal_rng, ~1.4 KB) is in the binary either way; the alt
//     only ADDS code (seed-in-blob + re-derive on load).
//   - Security: the deck in the blob is masked per-viewer (WIRE_CARD_HIDDEN);
//     the seed stays in a server-only column. Putting the seed in the blob would
//     drag the crown-jewel seed toward the client boundary.
static void deal_shuffle(Game *g) {
    for (int i = g->deck_count - 1; i > 0; i--) {
        int j = (int)deal_rng_bounded(&g_deal_rng, (uint32_t)(i + 1));
        Card t = g->deck[i]; g->deck[i] = g->deck[j]; g->deck[j] = t;
    }
}

// Random index in [0, n) for a DECK DRAW. Deterministic mode pops the top of the
// pre-shuffled deck (0); legacy consumes one game_random() and clamps, byte-for-
// byte as the original inline draw code did (including on a 1-card deck, so the
// draw stream never desyncs). Deterministic mode is signalled two ways,
// both meaning "the deck is pre-shuffled, pop it": g_deal_wide during the deal
// itself, and the per-game deterministic_deck flag mid-game (restored from the
// durable blob, since the thread-local does not survive between kernel calls).
static int draw_index(const Game *g, int n) {
    if (g_deal_wide || g->deterministic_deck) return 0;
    int idx = (int)(game_random() * n);
    if (idx < 0) idx = 0;
    if (idx >= n) idx = n - 1;
    return idx;
}

// Random index in [0, n) for the first-attacker fallback (pick among players
// when nobody holds a trump). Deterministic mode draws it, unbiased, from the
// same ChaCha stream (so it too is reproducible); legacy uses the draw stream.
static int deal_index(int n) {
    if (g_deal_wide) return (n <= 1) ? 0 : (int)deal_rng_bounded(&g_deal_rng, (uint32_t)n);
    int idx = (int)(game_random() * n);
    if (idx < 0) idx = 0;
    if (idx >= n) idx = n - 1;
    return idx;
}

// Observation hook + rejection reason (see game.h). Both are no-cost when
// unused: the hook is NULL by default and the reason is a plain store. Both
// are _Thread_local (Stage 5, SERVER_SCALING.md - see the extern declarations
// in game.h for why): definition and declaration must agree on thread storage
// duration, so both sides carry the qualifier.
_Thread_local void (*engine_snap_hook)(const Game *g, int tag, int aux) = 0;
_Thread_local int engine_last_reject = ENGINE_REJECT_NONE;
_Thread_local EngineReveal *engine_reveal = 0;
#ifdef CD_PASS_PROBE
_Thread_local long game_pass_probe = 0;   // test-only; see game.h
#endif

#define SNAP(g, tag, aux) do { if (engine_snap_hook) engine_snap_hook((g), (tag), (aux)); } while (0)
#define REJECT(code) do { engine_last_reject = (code); return false; } while (0)

void game_set_seed(uint32_t s) {
    g_seed = s;
    g_deal_wide = 0;   // revert the deal to the legacy 32-bit seed path
}

void game_set_deal_seed_bytes(const uint8_t *seed, int len) {
    if (!seed || len < FOOLISH_SEED_LEN) return;  // too little entropy: leave wide mode off
    deal_rng_seed(&g_deal_rng, seed);
    g_deal_wide = 1;                 // start_game will shuffle; draws then pop
}

int game_deal_seed_active(void) { return g_deal_wide; }

// Deal-RNG save/restore (see game.h). Layout is private to this file: byte 0 is
// the wide flag, the rest is the ChaCha state. Nothing persists or ships it, so
// it needs no wire discipline - only enough room, which the assert pins.
// The array declarators match game.h's: a pointer parameter against an array
// declaration is -Warray-parameter, and the declaration is the one that says
// how much room the caller owes.
void game_deal_rng_get(unsigned char out[GAME_DEAL_RNG_STATE_MAX]) {
    memset(out, 0, GAME_DEAL_RNG_STATE_MAX);
    out[0] = (unsigned char)g_deal_wide;
    _Static_assert(1 + sizeof(DealRng) <= GAME_DEAL_RNG_STATE_MAX,
                   "GAME_DEAL_RNG_STATE_MAX too small for the wide flag + DealRng");
    memcpy(out + 1, &g_deal_rng, sizeof g_deal_rng);
}

void game_deal_rng_set(const unsigned char in[GAME_DEAL_RNG_STATE_MAX]) {
    g_deal_wide = in[0];
    memcpy(&g_deal_rng, in + 1, sizeof g_deal_rng);
}
uint32_t game_random_u32(void) {
    return rng_u32(&g_seed);
}
double game_random(void) {
    return rng_unit(rng_splitmix64(&g_seed));
}

uint64_t game_rng_get(void) { return g_seed; }
void     game_rng_set(uint64_t s) { g_seed = s; }

void random_strategy_set_seed(uint64_t s) { g_rand_seed = s; }

// See game.h. Moved here from wasm_api.c (state_fnv) so the table layer and the
// wasm bridge seed from one definition; the byte order of the mix is unchanged.
uint32_t game_state_seed(const Game *g, uint32_t base, uint32_t salt) {
    uint32_t h = FNV32_OFFSET ^ (salt * 2654435761u) ^ base;
#define MIX(b) do { h = fnv1a32_step(h, (unsigned char)(b)); } while (0)
    MIX(g->defender); MIX(g->first_attacker); MIX(g->power_suit);
    MIX(g->deck_count); MIX((unsigned)g->deck_count >> 8);
    MIX(g->discard_pile_length); MIX((unsigned)g->discard_pile_length >> 8);
    for (int p = 0; p < g->num_players; p++) MIX(g->players[p].hand_count);
    MIX(g->num_battles);
    for (int i = 0; i < g->num_battles; i++) {
        MIX(g->table_battles[i].attack.suit);  MIX(g->table_battles[i].attack.value);
        MIX(g->table_battles[i].defense.suit); MIX(g->table_battles[i].defense.value);
    }
#undef MIX
    h ^= h >> 16; h *= 0x85EBCA6Bu; h ^= h >> 13; h *= 0xC2B2AE35u; h ^= h >> 16;
    return h ? h : 1;
}
// Current strategy-stream state, WITHOUT advancing it. Live (wasm) this is reseeded
// per bot decision from state_fnv (which folds in the SERVER-ONLY g_rng_base),
// so it carries the secret; the Monte-Carlo bots mix it into their world seed so
// their move can't be recomputed from the public board. Reproducible to the
// server (same game_seed -> same value), deterministic in native tests.
uint64_t random_strategy_rng_get(void) { return g_rand_seed; }
double random_strategy_random(void) {
    return rng_unit(rng_splitmix64(&g_rand_seed));
}

// ---------- Helpers ----------------------------------------------------

bool can_cover(Card attack, Card defense, int power_suit) {
    if (defense.suit != attack.suit) {
        return defense.suit == power_suit && attack.suit != power_suit;
    }
    return defense.value > attack.value;
}

int get_next_player_index(const Game *g, int current) {
    int n = g->num_players;
    // TS guard: with one (or zero) players still IN the rotation is
    // meaningless - return the caller's seat unchanged. This only fires in
    // the endgame (game_done is imminent) but it decides the final stored
    // first_attacker/defender, so it must match.
    int in_count = 0;
    for (int i = 0; i < n; i++) if (g->players[i].status == PLAYER_STATUS_IN) in_count++;
    if (in_count <= 1) return current;
    int next = (current + 1) % n;
    while (g->players[next].status == PLAYER_STATUS_OUT) {
        next = (next + 1) % n;
    }
    return next;
}

int game_done(const Game *g) {
    int in_count = 0, out_count = 0, last_in = -1;
    for (int i = 0; i < g->num_players; i++) {
        if (g->players[i].status == PLAYER_STATUS_IN) { in_count++; last_in = i; }
        else if (g->players[i].status == PLAYER_STATUS_OUT) { out_count++; }
    }
    if (in_count == 1 && out_count == g->num_players - 1) return last_in;
    // A repetition draw (rep_checkpoint): over with every seat still IN a fool.
    // The lowest of them stands for all (game.h).
    if (g->status == GAME_STATUS_GAME_OVER && in_count >= 2 && in_count + out_count == g->num_players)
        for (int i = 0; i < g->num_players; i++)
            if (g->players[i].status == PLAYER_STATUS_IN) return i;
    return -1;
}

uint32_t game_fools(const Game *g) {
    const int n = g->num_players < 0 ? 0 : g->num_players > MAX_PLAYERS ? MAX_PLAYERS : g->num_players;
    if (g->status != GAME_STATUS_GAME_OVER && game_done(g) < 0) return 0;
    uint32_t fools = (1u << n) - 1u;
    for (int i = 0; i < g->num_eliminated && i < MAX_PLAYERS; i++)
        if (g->elimination_order[i] >= 0 && g->elimination_order[i] < n)
            fools &= ~(1u << g->elimination_order[i]);
    return fools;
}

bool game_drawn(const Game *g) {
    const uint32_t f = game_fools(g);
    return (f & (f - 1u)) != 0;
}

// The kernel records its own end. handle_* leave the loser on player statuses
// (game_done reads it), but never touched g->status - so "is it over" was a fact
// every host recomputed and cached in a status of its own. Now the apply paths
// call this after a move, and g->status carries the answer for everyone.
void game_settle_status(Game *g) {
    if (g && g->status == GAME_STATUS_PLAYING && game_done(g) >= 0)
        g->status = GAME_STATUS_GAME_OVER;
}

// Is `c` a card of a deck whose lowest value is `min_value`? The comparisons
// are card.h's now: a 3-bit signed suit cannot reach NUM_SUITS, so gcc was
// answering one of them itself (-Wtype-limits) and the assert beside
// card_in_range holds it instead.
static bool card_in_deck(Card c, int min_value) {
    return card_in_range(c, min_value, ACE_VALUE);
}

// Mark card `c` seen; false if it already was. Only called on in-deck cards,
// so the id is 0..51.
static bool card_first_sighting(uint64_t *seen, Card c) {
    const uint64_t bit = 1ull << card_to_id(c);
    if (*seen & bit) return false;
    *seen |= bit;
    return true;
}

int game_validate(const Game *g, int flags) {
    const bool masked = (flags & GAME_VALIDATE_MASKED) != 0;
    const int np = g->num_players;

    if (g->status < GAME_STATUS_WAITING || g->status > GAME_STATUS_GAME_OVER)
        return GAME_INVALID_STATUS;
    if (g->rules & ~GAME_RULES_KNOWN)
        return GAME_INVALID_RULES;
    if (g->deck_count < 0 || g->deck_count > MAX_DECK
        || g->num_battles < 0 || g->num_battles > MAX_BATTLES)
        return GAME_INVALID_COUNT;
    for (int i = 0; i < np && i < MAX_PLAYERS; i++)
        if (g->players[i].hand_count < 0 || g->players[i].hand_count > MAX_HAND_SIZE)
            return GAME_INVALID_COUNT;
    // A lobby may hold any number of seats while it fills; a dealt game needs two.
    if (np < 0 || np > MAX_PLAYERS || (g->status != GAME_STATUS_WAITING && np < 2))
        return GAME_INVALID_NUM_PLAYERS;
    // A lobby is seats and nothing else: no card in any place a card can sit,
    // and none of the facts a round leaves behind. A row that carries a
    // finished session's board under a WAITING status is refused here, once,
    // rather than guarded against by every host that loads one.
    if (g->status == GAME_STATUS_WAITING) {
        bool held = g->deck_count != 0 || g->num_battles != 0 || g->has_flipped
                 || g->discard_pile_length != 0 || g->num_eliminated != 0
                 || g->good_players_mask != 0 || g->has_good_timestamp;
        for (int i = 0; i < np; i++) held = held || g->players[i].hand_count != 0;
        if (held) return GAME_INVALID_LOBBY_CARDS;
    }
    for (int i = 0; i < np; i++)
        if (g->players[i].status < PLAYER_STATUS_IDLE || g->players[i].status > PLAYER_STATUS_OUT)
            return GAME_INVALID_PLAYER_STATUS;
    if (g->power_suit < 0 || g->power_suit >= NUM_SUITS)
        return GAME_INVALID_POWER_SUIT;
    // GAME_SEAT_NONE (game.h) is legitimate in exactly two places, and only in
    // both fields at once: a lobby, and the opening deal before START_DEFENDER
    // (start_game_dealt) - a PLAYING board on which nothing has been played yet:
    // no battle, no discard, nobody out or good, every seat in and no hand past
    // a full deal. Anywhere else a game without a defender is a bug - a deal
    // that never named one, or a bout that lost it - and is refused here rather
    // than read as "nobody is marked" by every host.
    const bool no_lead = g->first_attacker == GAME_SEAT_NONE, no_defender = g->defender == GAME_SEAT_NONE;
    if (no_lead || no_defender) {
        bool before_opening = g->status == GAME_STATUS_WAITING;
        if (g->status == GAME_STATUS_PLAYING) {
            before_opening = g->num_battles == 0 && g->discard_pile_length == 0 && g->num_eliminated == 0
                          && g->good_players_mask == 0 && !g->has_good_timestamp;
            for (int i = 0; i < np; i++)
                before_opening = before_opening && g->players[i].status == PLAYER_STATUS_IN
                              && g->players[i].hand_count <= CARDS_PER_PLAYER;
        }
        if (!(no_lead && no_defender) || !before_opening) return GAME_INVALID_SEAT;
    } else {
        // An empty lobby has no seat to point at. A lobby row sealed before the
        // lobby rested at GAME_SEAT_NONE holds 0 there, which is still a seat.
        const int seats = np > 0 ? np : 1;
        if (g->first_attacker < 0 || g->first_attacker >= seats
            || g->defender < 0 || g->defender >= seats)
            return GAME_INVALID_SEAT;
    }

    if (g->num_eliminated < 0 || g->num_eliminated > np) return GAME_INVALID_ELIMINATION;
    {
        unsigned out = 0;
        for (int i = 0; i < g->num_eliminated; i++) {
            const int s = g->elimination_order[i];
            if (s < 0 || s >= np || (out & (1u << s))) return GAME_INVALID_ELIMINATION;
            out |= 1u << s;
        }
    }
    if ((g->good_players_mask >> np) != 0) return GAME_INVALID_GOOD_MASK;

    // Cards. Every real card - face up (the table, the trump) or not (the
    // stock, the hands) - is checked against this game's deck and against every
    // other in every view. A masked view (one seat's knowledge) also holds
    // card.h's CARD_HIDDEN placeholder where a card sits that the seat cannot
    // see: it passes, and is counted, and the view may not hide more cards than
    // its deck has left once the cards it shows are taken out. (A world the
    // sampling bots deal from what is left would otherwise have a slot no card
    // can fill.)
    const int min_value = min_value_for(np);
    uint64_t seen = 0;
    if (g->has_flipped) {
        if (!card_in_deck(g->flipped, min_value)) return GAME_INVALID_CARD;
        if (g->flipped.suit != g->power_suit) return GAME_INVALID_FLIPPED;
        card_first_sighting(&seen, g->flipped);
    }
    for (int i = 0; i < g->num_battles; i++) {
        const Battle *b = &g->table_battles[i];
        if (!card_in_deck(b->attack, min_value)) return GAME_INVALID_CARD;
        if (!card_first_sighting(&seen, b->attack)) return GAME_INVALID_DUPLICATE_CARD;
        if (card_is_none(b->defense)) continue;
        if (!card_in_deck(b->defense, min_value)) return GAME_INVALID_CARD;
        if (!card_first_sighting(&seen, b->defense)) return GAME_INVALID_DUPLICATE_CARD;
    }
    int hidden = 0;
    for (int i = 0; i < g->deck_count; i++) {
        if (masked && card_is_hidden(g->deck[i])) { hidden++; continue; }
        if (!card_in_deck(g->deck[i], min_value)) return GAME_INVALID_CARD;
        if (!card_first_sighting(&seen, g->deck[i])) return GAME_INVALID_DUPLICATE_CARD;
    }
    for (int p = 0; p < np; p++) {
        const Player *pl = &g->players[p];
        for (int j = 0; j < pl->hand_count; j++) {
            if (masked && card_is_hidden(pl->hand[j])) { hidden++; continue; }
            if (!card_in_deck(pl->hand[j], min_value)) return GAME_INVALID_CARD;
            if (!card_first_sighting(&seen, pl->hand[j])) return GAME_INVALID_DUPLICATE_CARD;
        }
    }
    // A whole board's cards are all real and all distinct, so it can only hide
    // too many when it is masked.
    if (masked && hidden + __builtin_popcountll(seen) > NUM_SUITS * (ACE_VALUE - min_value + 1))
        return GAME_INVALID_COUNT;
    return GAME_VALID;
}

uint32_t game_human_mask(const Game *g) {
    if (!g) return 0;
    uint32_t m = 0;
    for (int i = 0; i < g->num_players; i++)
        if (g->players[i].strategy_key == STRATEGY_KEY_HUMAN) m |= (1u << i);
    return m;
}

int game_lobby_seat(Game *g, int strategy_key) {
    if (!g || !game_lobby_has_room(g->num_players, g->status == GAME_STATUS_WAITING)) return -1;
    const int i = g->num_players++;
    Player *p = &g->players[i];
    p->strategy_key = (int8_t)strategy_key;
    // A bot is ready the moment it sits down; a human has to say so.
    p->status = (strategy_key == STRATEGY_KEY_HUMAN)
        ? PLAYER_STATUS_IDLE : PLAYER_STATUS_READY;
    p->hand_count = 0;
    p->awaiting_attack = false;
    return i;
}

int game_lobby_has_room(int seats, int waiting) {
    return waiting && seats >= 0 && seats < MAX_PLAYERS;
}

int game_lobby_ready(Game *g, int seat) {
    if (!g || g->status != GAME_STATUS_WAITING) return 0;
    if (seat < 0 || seat >= g->num_players) return 0;
    if (g->players[seat].status == PLAYER_STATUS_READY) return 0;
    g->players[seat].status = PLAYER_STATUS_READY;
    return 1;
}

int game_lobby_unseat(Game *g, int seat) {
    if (!g || g->status != GAME_STATUS_WAITING || seat < 0 || seat >= g->num_players) return 0;
    for (int i = seat; i + 1 < g->num_players; i++) g->players[i] = g->players[i + 1];
    g->num_players--;
    memset(&g->players[g->num_players], 0, sizeof(Player));
    return 1;
}

int game_lobby_reorder(Game *g, const int8_t *perm, int n) {
    Player old[MAX_PLAYERS];
    unsigned seen = 0;
    if (!g || !perm || g->status != GAME_STATUS_WAITING || n != g->num_players || n < 0 || n > MAX_PLAYERS) return 0;
    for (int i = 0; i < n; i++) {
        if (perm[i] < 0 || perm[i] >= n || (seen & (1u << perm[i]))) return 0;
        seen |= 1u << perm[i];
    }
    for (int i = 0; i < n; i++) old[i] = g->players[i];
    for (int i = 0; i < n; i++) g->players[i] = old[perm[i]];
    return 1;
}

int game_rearrange_hand(Game *g, int seat, const unsigned char *idx, int n) {
    if (!g || seat < 0 || seat >= g->num_players) return 0;
    Player *pl = &g->players[seat];
    if (n != pl->hand_count || n < 0 || n > MAX_HAND_SIZE || (n > 0 && !idx)) return 0;
    unsigned char seen[MAX_HAND_SIZE];
    Card out[MAX_HAND_SIZE];
    for (int i = 0; i < n; i++) seen[i] = 0;
    for (int i = 0; i < n; i++) {
        if (idx[i] >= (unsigned char)n || seen[idx[i]]) return 0;
        seen[idx[i]] = 1;
        out[i] = pl->hand[idx[i]];
    }
    for (int i = 0; i < n; i++) pl->hand[i] = out[i];
    return 1;
}

int game_lobby_can_set_rules(int seat, int waiting) {
    return seat >= 0 && waiting;
}

int game_lobby_set_rules(Game *g, int passing) {
    if (!g || g->status != GAME_STATUS_WAITING || (passing != 0 && passing != 1)) return 0;
    const int8_t rules = (int8_t)(passing ? g->rules & ~GAME_RULE_NO_PASS : g->rules | GAME_RULE_NO_PASS);
    if (rules == g->rules) return 0;
    g->rules = rules;
    return 1;
}

int game_lobby_can_deal(const Game *g) {
    if (!g || g->status != GAME_STATUS_WAITING) return 0;
    if (g->num_players < 2) return 0;
    for (int i = 0; i < g->num_players; i++)
        if (g->players[i].status != PLAYER_STATUS_READY) return 0;
    return 1;
}

void game_seat_and_deal(Game *g, const int8_t *strategy_keys, int n) {
    if (!g || n < 2 || n > MAX_PLAYERS) return;
    g->num_players = (int8_t)n;
    // NULL keeps whatever kind the seats already hold - the incremental-lobby
    // case, where a host wired strategy_key as each player joined.
    if (strategy_keys)
        for (int i = 0; i < n; i++) g->players[i].strategy_key = strategy_keys[i];
    start_game(g);   // deals; start_game_reset assigns each seated player's status
}

// ---------- Logs -------------------------------------------------------


static GameLog *log_alloc(Game *g, int log_type, int player_idx) {
    bool drop;
    if (g->log_cap > 0) {
        // Short-log instance (sampled-world slot, see game.h): keep only
        // LOG_DISCARD entries, and only while a full-size instance would
        // still have kept the append (log_virt mirrors what num_logs would
        // be if every append had landed) - so espresso's discard memory
        // sees the exact same discard set as before.
        int virt = g->log_virt;
        if (virt < MAX_LOGS) g->log_virt = (int16_t)(virt + 1);
        drop = virt >= MAX_LOGS || log_type != LOG_DISCARD
            || g->num_logs >= g->log_cap;
    } else {
        // Should never happen at MAX_LOGS=512 for sane games. Drop silently.
        // A slot with less room than that (log_room, game.h) drops at its own
        // end; a room past MAX_LOGS is no room at all, never an overrun.
        const int room = g->log_room > 0 && g->log_room < MAX_LOGS ? g->log_room : MAX_LOGS;
        drop = g->num_logs >= room;
    }
    if (drop) {
        // _Thread_local (Stage 5): this IS live on the server's concurrent
        // play path (a log-cap overflow during a real game) - two games'
        // handle_* calls overflowing in the same instant would otherwise tear
        // one shared GameLog between threads.
        static _Thread_local GameLog scratch;
        memset(&scratch, 0, sizeof(scratch));
        scratch.log_type = log_type;
        scratch.player_idx = player_idx;
        scratch.defender_index = -1;
        return &scratch;
    }
    GameLog *l = &g->logs[g->num_logs++];
    l->log_type = log_type;
    l->player_idx = player_idx;
    l->defender_index = -1;
    l->num_pairs = 0;
    return l;
}

static void log_add_card(GameLog *l, Card c) {
    if (l->num_pairs >= MAX_LOG_PAIRS) return;
    LogPair *p = &l->pairs[l->num_pairs++];
    p->primary = c;
    p->target = CARD_NONE;
}

static void log_add_pair(GameLog *l, Card primary, Card target) {
    if (l->num_pairs >= MAX_LOG_PAIRS) return;
    LogPair *p = &l->pairs[l->num_pairs++];
    p->primary = primary;
    p->target = target;
}

// ---------- Hand ops ---------------------------------------------------

static void hand_remove_card(Player *p, Card c) {
    for (int i = 0; i < p->hand_count; i++) {
        if (card_eq(p->hand[i], c)) {
            for (int j = i + 1; j < p->hand_count; j++) p->hand[j - 1] = p->hand[j];
            p->hand_count--;
            return;
        }
    }
}

static bool hand_contains(const Player *p, Card c) {
    for (int i = 0; i < p->hand_count; i++) if (card_eq(p->hand[i], c)) return true;
    return false;
}

// ---------- Deck / draw ------------------------------------------------

static void refill_deck(Game *g) {
    int idx = 0;
    int min_v = min_value_for(g->num_players);
    for (int suit = 0; suit < NUM_SUITS; suit++) {
        for (int v = min_v; v <= ACE_VALUE; v++) {
            g->deck[idx].suit = (int8_t)suit;
            g->deck[idx].value = (int8_t)v;
            idx++;
        }
    }
    g->deck_count = (int16_t)idx;
}

// Draw one card. Mirrors common_utils.ts `draw`: picks a random card from the
// deck (Math.random()) and splices it; if the deck is empty, returns the
// flipped card if any.
static bool draw_card(Game *g, Card *out) {
    if (g->deck_count == 0) {
        if (!g->has_flipped) return false;
        *out = g->flipped;
        g->has_flipped = false;
        return true;
    }
    int idx = draw_index(g, g->deck_count);
    *out = g->deck[idx];
    for (int i = idx + 1; i < g->deck_count; i++) g->deck[i - 1] = g->deck[i];
    g->deck_count--;
    return true;
}

// DRAWN SEAT-MAJOR, SHOWN ROUND-ROBIN.
//
// The DRAWS are seat-major and must stay so: seat 0 takes its six, then seat 1,
// and so on. That order is what every hand, the stock, the RNG stream and every
// replay code are a function of (docs/DEAL_ORDER.md), so a deal that drew
// round-robin would be a different game for every seed ever dealt.
//
// What the table SEES is round-robin: one card to seat 0, one to seat 1, ...,
// then the second round, until every seat holds six. So the draws land in a
// staging area first, and a reveal pass hands them out one at a time, firing
// one ENGINE_HOOK_DEAL per card with the seat that just received it.
//
// Every snapshot is honest kernel state, not a picture evwire paints later. The
// cards not yet revealed go back on TOP of the stock, in the order they are
// about to be dealt, and each reveal pops the top - exactly the draw a
// deterministic deck makes. So at hook k the stock really does hold the
// initial count minus (k+1), the seat that just received holds r+1, the seats
// before it in the round r+1 and the seats after it r, and every card is in
// exactly one place. Once the last card is revealed the stock is the drawn
// stock again, and the whole deck array is put back byte for byte, so the board
// the pass leaves is the board the seat-major loop left.
//
// A short deck (a rebuilt game handed fewer cards than the table needs) ends
// the draws where the old loop ended them, and a round simply skips a seat
// whose staging ran out: the hands come out identical either way.
_Static_assert(MAX_PLAYERS * CARDS_PER_PLAYER <= MAX_DECK,
               "the deal's staged cards must fit back on the stock");
static void deal_initial(Game *g) {
    const int np = g->num_players;
    Card staged[MAX_PLAYERS][CARDS_PER_PLAYER];
    int n_staged[MAX_PLAYERS];
    for (int j = 0; j < np; j++) { g->players[j].hand_count = 0; n_staged[j] = 0; }
    for (int j = 0; j < np; j++) {
        for (int i = 0; i < CARDS_PER_PLAYER; i++) {
            Card c;
            if (!draw_card(g, &c)) break;
            staged[j][n_staged[j]++] = c;
        }
        // A DEALT HAND IS HELD IN ASCENDING CARD ORDER. A hand is a set, and
        // the replay codec records the opening one as a set (replay.c codes it
        // as a combination, ascending), so the order the stock happened to
        // hand the cards over in is not in any replay code. Left in draw order,
        // a rebuilt game (start_game_with_deck, fed that set) held the same
        // cards in a different order from the game it was cut from, and every
        // later board of it did too. Sorting here makes both deals one rule.
        for (int a = 1; a < n_staged[j]; a++) {
            const Card t = staged[j][a];
            int b = a;
            for (; b > 0 && card_to_id(staged[j][b - 1]) > card_to_id(t); b--)
                staged[j][b] = staged[j][b - 1];
            staged[j][b] = t;
        }
    }

    // The stock as the draws left it, restored whole after the reveal.
    Card drawn_deck[MAX_DECK];
    const int16_t drawn_count = g->deck_count;
    memcpy(drawn_deck, g->deck, sizeof drawn_deck);

    // The unrevealed cards on top, in reveal order, over the drawn stock. The
    // two together are the stock the deal started from, so they fit - except in
    // the short-deck case where the flip itself was dealt into a hand, and there
    // the drawn stock is empty and the staged cards alone are at most
    // MAX_PLAYERS * CARDS_PER_PLAYER, which the assert above holds to MAX_DECK.
    int n_top = 0;
    for (int j = 0; j < np; j++) n_top += n_staged[j];
    memcpy(g->deck + n_top, drawn_deck, (size_t)drawn_count * sizeof(Card));
    for (int r = 0, k = 0; r < CARDS_PER_PLAYER; r++)
        for (int j = 0; j < np; j++)
            if (r < n_staged[j]) g->deck[k++] = staged[j][r];
    g->deck_count = (int16_t)(n_top + drawn_count);

    for (int r = 0; r < CARDS_PER_PLAYER; r++) {
        for (int j = 0; j < np; j++) {
            if (r >= n_staged[j]) continue;
            // Pop the top: it is staged[j][r], because the top was laid out in
            // this very order.
            Player *p = &g->players[j];
            p->hand[p->hand_count++] = staged[j][r];
            for (int i = 1; i < g->deck_count; i++) g->deck[i - 1] = g->deck[i];
            g->deck_count--;
            SNAP(g, ENGINE_HOOK_DEAL, j);
        }
    }

    memcpy(g->deck, drawn_deck, sizeof drawn_deck);
    g->deck_count = drawn_count;
}

// When nobody was dealt a trump there is nothing to derive the first attacker
// FROM, and the engine rolls for it (deal_index). That roll is unreproducible
// from a replay code - the code records the deal, not the RNG state it was
// rolled against - so a replay of such a game would rebuild the right hands and
// then pick a different opening seat, at random, on every run.
//
// A replay sets this to the seat its header recorded, which is what that game
// really rolled. It is only consulted on the no-trump branch: when a trump was
// dealt, the seat is derived, and a replay that derives a different one has
// rebuilt the wrong hands and must say so rather than paper over it.
//
// Rare but real: ~1.4% of 2-player deals (12 cards from 36, 9 of them trumps)
// have no trump at all. Those replays used to fail with "trump not in alphabet"
// - REPLAY_EHEADER's message, which is about a different fault entirely.
//
// Thread-local, like the two overrides below it. It is set and cleared around
// one deal (replay_steps.c's replay_deal_start), and a deal on another thread in
// between - a live game's, a rematch's - must not see it: it would open on the
// replayed game's seat. The Stage 5 audit (SERVER_SCALING.md) left it a plain
// global because the native server never rebuilt a replay; the analyser does,
// on its world threads, and any host that replays and plays at once would.
static _Thread_local int g_forced_first_attacker = -1;

void game_force_first_attacker(int seat) { g_forced_first_attacker = seat; }

// The fool's-penalty override (the "teach the last fool a lesson" rule): a
// rematch among the SAME players, in the same cycle, opens on the seat to the
// right of the previous game's fool instead of on the lowest trump. Unlike
// g_forced_first_attacker above this is UNCONDITIONAL - it beats a derived
// seat, which is the whole point - and it is set from the wire (msg_wire.c's
// `opening` byte, replay.c's v8 forced bit), never guessed by a host.
//
// The derive still RUNS when this is set, and its result is kept in
// g_derived_opening. Two reasons, both load-bearing:
//   * the no-trump branch rolls (deal_index), and the roll must stay in the
//     RNG stream whether or not the override fires, or the same seed would
//     deal one deck for a rematch and another for a fresh game; and
//   * a v8 replay code records the derived seat so replay_steps can still
//     prove the hands came back right - the check the override would
//     otherwise cost us (see replay_steps.c).
//
// Both are the calling thread's. msg_replay pins g_open_seat around its re-deal
// of a rematch envelope, which a link unfurl runs on a request thread while the
// server deals live games on others: as a process global, a deal that landed in
// that window opened on the envelope's seat (tests/replay_threads_test.c). And
// every deal writes g_derived_opening, which its own caller reads back.
static _Thread_local int g_open_seat = -1;
static _Thread_local int g_derived_opening = -1;

void game_open_at_seat(int seat) { g_open_seat = seat; }
int  game_derived_opening(void) { return g_derived_opening; }

// The lowest-trump seat, or -1 when NOBODY was dealt a trump. Raw: the
// no-trump fallback is applied by the caller, so this can report the "there is
// nothing to derive from" case honestly to the recorders above.
static int derive_lowest_power_index(const Game *g) {
    int lowest_v = ACE_VALUE + 1;
    int lowest_p = -1;
    for (int i = 0; i < g->num_players; i++) {
        for (int j = 0; j < g->players[i].hand_count; j++) {
            Card c = g->players[i].hand[j];
            if (c.suit == g->power_suit && c.value < lowest_v) {
                lowest_v = c.value;
                lowest_p = i;
            }
        }
    }
    return lowest_p;
}

static int determine_lowest_power_index(Game *g) {
    int lowest_p = derive_lowest_power_index(g);
    g_derived_opening = lowest_p;
    if (lowest_p == -1) {
        lowest_p = (g_forced_first_attacker >= 0 && g_forced_first_attacker < g->num_players)
                 ? g_forced_first_attacker
                 : deal_index(g->num_players);
    }
    if (g_open_seat >= 0 && g_open_seat < g->num_players) lowest_p = g_open_seat;
    return lowest_p;
}

// The lobby->playing reset every start path shares.
static void start_game_reset(Game *g) {
    g->status = GAME_STATUS_PLAYING;
    // A DEALT GAME IS A WHOLE GAME: it carries the repetition rule, with a new
    // history (game.h game_rep_attach) - unless it marks itself a short slot
    // (log_cap or log_room, a re-deal scratch), whose storage ends before the ring.
    if (g->log_cap == 0 && g->log_room == 0) game_rep_attach(g);
    else g->rep_live = false;
    g->num_battles = 0;
    g->num_eliminated = 0;
    g->num_logs = 0;
    g->discard_pile_length = 0;
    g->good_players_mask = 0;
    g->has_good_timestamp = false;

    // Game start log (system event, no player_idx).
    log_alloc(g, LOG_GAME_START, -1);

    for (int i = 0; i < g->num_players; i++) {
        g->players[i].status = PLAYER_STATUS_IN;
    }
}

// Is a non-Ace left in the stock? The flip's one question (start_game_dealt).
static bool stock_holds_a_non_ace(const Game *g) {
    for (int i = 0; i < g->deck_count; i++)
        if (g->deck[i].value != ACE_VALUE) return true;
    return false;
}

// Everything downstream of "the deck is sitting there in pop order": the deal,
// the flip, the opening seats. Split out of start_game so a rebuilt deck runs
// the identical path (start_game_with_deck) - the alternative was a second
// deal in replay_steps.c, which is the duplication this consolidation exists
// to delete.
static void start_game_dealt(Game *g) {
    // Nobody leads or defends until the trump has turned: every board from here
    // to START_DEFENDER says so. Whatever seats the Game held before (a lobby, a
    // rebuilt replay's zeroed Game) are not the opening's, and START_MAGIC,
    // every DEAL and FLIPPED used to carry them - which drew seat 0's shield
    // through the whole deal on every host.
    g->first_attacker = GAME_SEAT_NONE;
    g->defender = GAME_SEAT_NONE;
    // TS emits its opening MAGIC_TRANSITION here: PLAYING status, full deck,
    // hands still empty from the lobby.
    SNAP(g, ENGINE_HOOK_START_MAGIC, -1);
    deal_initial(g);

    // THE TRUMP RULE. An Ace is not turned while a non-Ace is left to turn
    // instead: it goes back on the stock and the flip draws again (the house
    // rule "туз колоду не ведёт", the Ace does not lead the deck). When
    // the stock holds Aces only, the rule is moot and the Ace is the trump, as
    // in standard Durak. Only an 8-seat table gets there (48 of 52 dealt, and 1
    // deal in C(52,4) = 270,725 leaves the four Aces); the stock's contents say
    // so, so nothing here counts seats. Every path agrees: the seeded shuffle,
    // the random draw and the rebuilt deck all reach this one loop, and the
    // replay's trump alphabet is the whole deck (replay.c trump_alphabet).
    // Before this rule the loop never ended on a stock of Aces: `cbase serve`'s
    // request worker spun in it holding the table.
    Card f;
    while (true) {
        if (!draw_card(g, &f)) break;
        if (f.value == ACE_VALUE && stock_holds_a_non_ace(g)) {
            // push back to deck; same as TS (no shuffle, but draw picks random)
            g->deck[g->deck_count++] = f;
            continue;
        }
        break;
    }
    g->flipped = f;
    g->has_flipped = true;
    g->power_suit = f.suit;
    SNAP(g, ENGINE_HOOK_FLIPPED, -1);

    int lowest = determine_lowest_power_index(g);
    g->first_attacker = (int8_t)lowest;
    g->defender = (int8_t)((lowest + 1) % g->num_players);
    SNAP(g, ENGINE_HOOK_START_DEFENDER, g->defender);
}

void start_game(Game *g) {
    start_game_reset(g);

    refill_deck(g);
    // Record how this game draws, so mid-game kernel calls (which restore this
    // from the durable blob, not the thread-local) keep popping the pre-shuffled
    // deck. Legacy deals leave it false and draw at random, exactly as before.
    g->deterministic_deck = g_deal_wide ? true : false;
    // Seed-dealt game: shuffle the whole deck once from the ChaCha stream, then
    // every draw below (and every mid-game refill) pops the top - the full deal
    // and game are reproducible from the seed.
    if (g_deal_wide) deal_shuffle(g);
    start_game_dealt(g);
}

void game_reset_to_lobby(Game *g, unsigned int bot_mask) {
    g->status = GAME_STATUS_WAITING;
    if (g->rep_live) memset(&g->rep, 0, sizeof g->rep);

    for (int i = 0; i < g->num_players; i++) {
        Player *p = &g->players[i];
        p->status = (bot_mask & (1u << i)) ? PLAYER_STATUS_READY : PLAYER_STATUS_IDLE;
        p->hand_count = 0;
        p->awaiting_attack = false;
    }

    g->deck_count = 0;
    g->discard_pile_length = 0;
    g->has_flipped = false;
    g->flipped = CARD_NONE;
    g->power_suit = 0;
    // A lobby names nobody: it is the board a host has on screen when the deal
    // starts, and a seat it named would wear the shield through the whole deal.
    g->first_attacker = GAME_SEAT_NONE;
    g->defender = GAME_SEAT_NONE;
    g->num_battles = 0;
    g->num_eliminated = 0;
    // The server's handleContinue left these two set and leaned on the next
    // start_game to clear them; the web client's mirror cleared them here. The
    // client was right - between the reset and the deal the lobby is on screen,
    // and stale good state is visible in it. One definition, so the divergence
    // is settled rather than mirrored.
    g->good_players_mask = 0;
    g->has_good_timestamp = false;
}

void start_game_with_deck(Game *g, const Card *deck, int n_deck) {
    start_game_reset(g);

    if (n_deck < 0) n_deck = 0;
    if (n_deck > MAX_DECK) n_deck = MAX_DECK;
    for (int i = 0; i < n_deck; i++) g->deck[i] = deck[i];
    g->deck_count = (int16_t)n_deck;
    // Pop the top, never at random: draw_index reads this, and it is what makes
    // the supplied order mean anything. A rebuilt game is a deterministic-deck
    // game in the same sense a seeded one is.
    g->deterministic_deck = true;

    start_game_dealt(g);
}

// Refill phase. THE DEAL ORDER, and it is a rule, not an implementation
// detail: the bout's first attacker draws first, then the rest of the table
// clockwise SKIPPING THE DEFENDER, and the defender draws LAST. Always - even
// when the stock is deep, and even when the defender ended the bout with an
// empty hand.
//
// It matters because the talon runs out: the seat that draws last is the seat
// that gets nothing, and under the old order that was whoever happened to sit
// before the first attacker. Standard Durak (pagat.com/beating/podkidnoy_durak)
// puts the defender there, and the face-up trump at the bottom of the talon is
// therefore the last card dealt in the game.
//
// Two things this replaced. The first was a special case that dealt to the
// defender BEFORE everyone else when a clean cover had emptied their hand -
// exactly backwards, and worth its own mention because it decided who wins a
// tight endgame. The second was subtler: the walk simply started at
// first_attacker and took the defender in their natural rotation slot, which is
// right only in the two-player game and at no other table size.
//
// Changing this changed every game the kernel plays, which is why the replay
// codes cut before it are rejected rather than re-read (replay.h).
static bool no_cards_left(const Game *g) {
    return g->deck_count == 0 && !g->has_flipped;
}

// ---------- the repetition draw (game.h GameRepetition) -------------------------

static uint64_t rep_mix(uint64_t h, uint64_t v) { return rng_splitmix64_at(h ^ v); }

uint64_t game_rep_position(const GameRepPosition *p) {
    uint64_t h = RNG_GOLDEN;
    h = rep_mix(h, (uint8_t)p->rules);
    h = rep_mix(h, (uint8_t)p->num_players);
    h = rep_mix(h, (uint8_t)p->power_suit);
    h = rep_mix(h, (uint8_t)p->first_attacker);
    h = rep_mix(h, (uint8_t)p->defender);
    h = rep_mix(h, (uint8_t)p->has_flipped);
    h = rep_mix(h, (uint8_t)p->flipped);
    h = rep_mix(h, (uint16_t)p->discard);
    h = rep_mix(h, (uint16_t)p->deck_count);
    h = rep_mix(h, p->stock);
    h = rep_mix(h, p->good_mask);
    h = rep_mix(h, (uint8_t)p->has_good_timestamp);
    const int nb = p->num_battles < 0 ? 0 : p->num_battles > MAX_BATTLES ? MAX_BATTLES : p->num_battles;
    h = rep_mix(h, (uint8_t)nb);
    for (int i = 0; i < nb; i++) h = rep_mix(h, (uint64_t)(uint8_t)p->attack[i] << 8 | (uint8_t)p->defense[i]);
    const int np = p->num_players < 0 ? 0 : p->num_players > MAX_PLAYERS ? MAX_PLAYERS : p->num_players;
    for (int s = 0; s < np; s++) {
        h = rep_mix(h, (uint8_t)p->status[s]);
        h = rep_mix(h, (p->awaiting >> s) & 1u);
        h = rep_mix(h, p->hand[s]);
    }
    const int ne = p->num_eliminated < 0 ? 0 : p->num_eliminated > MAX_PLAYERS ? MAX_PLAYERS : p->num_eliminated;
    h = rep_mix(h, (uint8_t)ne);
    for (int i = 0; i < ne; i++) h = rep_mix(h, (uint8_t)p->elimination[i]);
    return h;
}

bool game_rep_checkpoint(GameRepetition *r, uint64_t fp, int stock, int discard, uint32_t in_mask) {
    // A new history whenever the stock, the discard or the seats still in
    // changed: no position can come back across any of them.
    if (r->fill && (r->stock != stock || r->discard != discard || r->in_mask != (uint8_t)in_mask))
        memset(r, 0, sizeof *r);
    if (!r->fill) {
        r->stock = (int16_t)stock;
        r->discard = (int16_t)discard;
        r->in_mask = (uint8_t)in_mask;
    }
    int seen = 0;
    for (int i = 0; i < r->fill; i++) seen += r->fp[i] == fp;
    r->fp[r->head] = fp;
    r->head = (uint8_t)((r->head + 1) % GAME_REP_RING);
    if (r->fill < GAME_REP_RING) r->fill++;
    return seen >= 2;   // seen twice before: this is the third time
}

static int8_t rep_id(Card c) {
    const int id = card_to_id(c);
    return (int8_t)(id >= 0 && id < 64 ? id : -1);
}

// The engine's position (game.h GameRepPosition). False for a board that cannot
// say what its position is: a hidden card in a hand or in the stock (a host's
// masked mirror).
static bool rep_position(const Game *g, GameRepPosition *p) {
    memset(p, 0, sizeof *p);
    p->rules = g->rules;
    p->num_players = g->num_players;
    p->power_suit = g->power_suit;
    p->first_attacker = g->first_attacker;
    p->defender = g->defender;
    p->has_flipped = g->has_flipped;
    p->flipped = g->has_flipped ? rep_id(g->flipped) : -1;
    p->discard = g->discard_pile_length;
    p->deck_count = g->deck_count;
    for (int i = 0; i < g->deck_count && i < MAX_DECK; i++) {
        if (card_is_hidden(g->deck[i]) || rep_id(g->deck[i]) < 0) return false;
        p->stock |= 1ull << rep_id(g->deck[i]);
    }
    p->good_mask = g->good_players_mask;
    p->has_good_timestamp = g->has_good_timestamp;
    p->num_battles = g->num_battles;
    for (int i = 0; i < g->num_battles && i < MAX_BATTLES; i++) {
        p->attack[i] = rep_id(g->table_battles[i].attack);
        p->defense[i] = card_is_none(g->table_battles[i].defense) ? -1 : rep_id(g->table_battles[i].defense);
    }
    for (int s = 0; s < g->num_players && s < MAX_PLAYERS; s++) {
        const Player *pl = &g->players[s];
        p->status[s] = pl->status;
        if (pl->awaiting_attack) p->awaiting |= (uint8_t)(1u << s);
        for (int i = 0; i < pl->hand_count; i++) {
            if (card_is_hidden(pl->hand[i]) || rep_id(pl->hand[i]) < 0) return false;
            p->hand[s] |= 1ull << rep_id(pl->hand[i]);
        }
    }
    p->num_eliminated = g->num_eliminated;
    for (int i = 0; i < g->num_eliminated && i < MAX_PLAYERS; i++) p->elimination[i] = g->elimination_order[i];
    return true;
}

void game_rep_attach(Game *g) {
    g->rep_live = true;
    memset(&g->rep, 0, sizeof g->rep);
}

void game_copy_head(Game *dst, const Game *src, size_t n) {
    if (n > offsetof(Game, logs)) n = offsetof(Game, logs);
    memcpy(dst, src, n);
    if (n > offsetof(Game, rep_live)) dst->rep_live = false;
}

// The engine's checkpoint, right after a pickup, on a game still running.
// `drew` says whether the pickup's refill handed anyone a card. True for a draw.
static bool rep_checkpoint(Game *g, bool drew) {
    // Only a full Game its owner attached has a ring to keep (Game.rep_live).
    if (!g->rep_live || drew || g->status != GAME_STATUS_PLAYING || game_done(g) >= 0) return false;
    GameRepetition *r = &g->rep;
    GameRepPosition p;
    if (!rep_position(g, &p)) { memset(r, 0, sizeof *r); return false; }
    uint32_t in_mask = 0;
    for (int s = 0; s < g->num_players && s < MAX_PLAYERS; s++)
        if (g->players[s].status == PLAYER_STATUS_IN) in_mask |= 1u << s;
    return game_rep_checkpoint(r, game_rep_position(&p), g->deck_count + (g->has_flipped ? 1 : 0),
                               g->discard_pile_length, in_mask);
}

// One seat's turn at the talon: draw to six, log it as one DRAW, and drop a
// seat that came out of it with nothing while the stock still had cards for
// someone else. The OUT check sits AFTER the hook on purpose - TS pushed the
// refill event (and its snapshot) before the zero-hand check, and that ordering
// is a parity contract.
static void draw_up_to_six(Game *g, int seat) {
    Card drawn[CARDS_PER_PLAYER];
    int n_drawn = 0;
    while (g->players[seat].hand_count < CARDS_PER_PLAYER) {
        Card c;
        if (!draw_card(g, &c)) break;
        EngineReveal *rv = engine_reveal;
        if (rv && seat == rv->seat) {
            if (rv->at < rv->n) c = rv->cards[rv->at++];
            else rv->missing++;
        }
        g->players[seat].hand[g->players[seat].hand_count++] = c;
        drawn[n_drawn++] = c;
    }
    if (n_drawn > 0) {
        GameLog *l = log_alloc(g, LOG_DRAW, seat);
        for (int i = 0; i < n_drawn; i++) log_add_card(l, drawn[i]);
        SNAP(g, ENGINE_HOOK_DRAW, seat);
    }
    if (g->players[seat].hand_count == 0
        && g->players[seat].status == PLAYER_STATUS_IN) {
        g->players[seat].status = PLAYER_STATUS_OUT;
        g->players[seat].awaiting_attack = false;
        g->elimination_order[g->num_eliminated++] = (int8_t)seat;
    }
}

static void refill_player_hands(Game *g) {
    // A BOUT'S END CLEARS awaiting_attack. The flag is a bout's: the first
    // attack sets it, and with no bout open nobody is being asked to throw in.
    // Without this, a bout a pickup ended left every attacker that had not
    // said good flagged into the next bout's opening, before anyone attacked.
    // (It was first added for the replay's final board, but that divergence
    // was a good writing the flag - handle_good no longer does - and
    // tests/replay_rebuild_difftest.c stays at zero without this line.)
    for (int i = 0; i < g->num_players; i++) g->players[i].awaiting_attack = false;
    if (no_cards_left(g)) {
        for (int i = 0; i < g->num_players; i++) {
            if (g->players[i].hand_count == 0 && g->players[i].status == PLAYER_STATUS_IN) {
                g->players[i].status = PLAYER_STATUS_OUT;
                g->players[i].awaiting_attack = false;
                g->elimination_order[g->num_eliminated++] = (int8_t)i;
            }
        }
        return;
    }

    const int defender = g->defender;

    int p_idx = g->first_attacker;
    bool visited[MAX_PLAYERS] = { false };
    do {
        if (visited[p_idx]) break;
        visited[p_idx] = true;
        if (p_idx != defender) draw_up_to_six(g, p_idx);
        p_idx = get_next_player_index(g, p_idx);
    } while (p_idx != g->first_attacker);

    // Last, always.
    draw_up_to_six(g, defender);
}

// ---------- Action: attack --------------------------------------------

static int count_uncovered(const Game *g) {
    int n = 0;
    for (int i = 0; i < g->num_battles; i++) if (!!card_is_none(g->table_battles[i].defense)) n++;
    return n;
}

static bool table_has_value(const Game *g, int v) {
    for (int i = 0; i < g->num_battles; i++) {
        if (g->table_battles[i].attack.value == v) return true;
        if (!card_is_none(g->table_battles[i].defense) && g->table_battles[i].defense.value == v) return true;
    }
    return false;
}

// Shared move-validation predicates. Pure (no state mutation, no reject
// side-effect): each handler keeps its own REJECT at its own call site, so
// the per-handler reject-code ORDER - a tested parity contract vs the old TS
// validators - is untouched. Factored out so attack/cover/pass don't each
// inline their own copy of these sweeps (-Oz keeps them as one shared func).
static bool all_in_hand(const Player *p, const Card *c, int n) {
    for (int i = 0; i < n; i++) if (!hand_contains(p, c[i])) return false;
    return true;
}
static bool has_dup(const Card *c, int n) {
    for (int i = 0; i < n; i++)
        for (int j = i + 1; j < n; j++) if (card_eq(c[i], c[j])) return true;
    return false;
}
static bool all_same_value(const Card *c, int n) {
    for (int i = 1; i < n; i++) if (c[i].value != c[0].value) return false;
    return true;
}

// May a move be made at all? A playing game whose opening seats are named. The
// opening deal's boards before START_DEFENDER are PLAYING with nobody defending
// (GAME_SEAT_NONE); no move belongs to one, and without this a seat could say
// good on one, since it is neither the defender nor the first attacker.
static bool in_play(const Game *g) {
    return g->status == GAME_STATUS_PLAYING && g->defender != GAME_SEAT_NONE;
}

bool handle_attack(Game *g, int player_idx, const Card *cards, int n_cards) {
    engine_last_reject = ENGINE_REJECT_NONE;
    if (n_cards <= 0) REJECT(ENGINE_REJECT_EMPTY);
    if (!in_play(g)) REJECT(ENGINE_REJECT_NOT_PLAYING);
    if (player_idx == g->defender) REJECT(ENGINE_REJECT_IS_DEFENDER);

    // Validation ordering mirrors TS validateAttack: full in-hand sweep
    // first, then the duplicate sweep, so multi-fault inputs reject for the
    // same reason on both engines.
    Player *p = &g->players[player_idx];
    if (!all_in_hand(p, cards, n_cards)) REJECT(ENGINE_REJECT_NOT_IN_HAND);
    if (has_dup(cards, n_cards)) REJECT(ENGINE_REJECT_DUPLICATES);

    bool first_attack = (g->num_battles == 0);
    if (first_attack) {
        if (!all_same_value(cards, n_cards)) REJECT(ENGINE_REJECT_NOT_SAME_VALUE);
        if (player_idx != g->first_attacker) REJECT(ENGINE_REJECT_NOT_FIRST_ATTACKER);
    } else {
        for (int i = 0; i < n_cards; i++) {
            if (!table_has_value(g, cards[i].value)) REJECT(ENGINE_REJECT_VALUE_NOT_ON_TABLE);
        }
    }

    int uncovered = count_uncovered(g);
    int defender_cards = g->players[g->defender].hand_count;
    if (defender_cards < uncovered + n_cards) REJECT(ENGINE_REJECT_DEFENDER_CAPACITY);
    // A legal table never gets here (game.h GAME_LEGAL_BATTLES_MAX): a board no game reaches does.
    if (g->num_battles + n_cards > MAX_BATTLES) REJECT(ENGINE_REJECT_DEFENDER_CAPACITY);

    // Apply.
    for (int i = 0; i < n_cards; i++) {
        hand_remove_card(p, cards[i]);
        Battle *b = &g->table_battles[g->num_battles++];
        b->attack = cards[i];
        b->defense = CARD_NONE;
    }

    GameLog *l = log_alloc(g, LOG_ATTACK, player_idx);
    for (int i = 0; i < n_cards; i++) log_add_card(l, cards[i]);

    g->good_players_mask = 0;
    g->has_good_timestamp = false;
    SNAP(g, ENGINE_HOOK_ATTACK, player_idx);

    // Attackers only LEAVE the game when the stock is exhausted too - with
    // cards still in the deck they sit out the bout and refill at round end
    // (mirrors the TS no_cards_left guard; without it, dumping a whole hand
    // as throw-ins "won" instantly with 20+ cards still in the stock).
    if (p->hand_count == 0 && no_cards_left(g)) {
        p->status = PLAYER_STATUS_OUT;
        p->awaiting_attack = false;
        g->elimination_order[g->num_eliminated++] = (int8_t)player_idx;
        log_alloc(g, LOG_PLAYER_OUT, player_idx);
        SNAP(g, ENGINE_HOOK_OUT, player_idx);
        return true;
    }

    bool was_first = (g->num_battles == n_cards);
    if (was_first) {
        for (int i = 0; i < g->num_players; i++) if (i != g->defender) g->players[i].awaiting_attack = true;
    } else {
        p->awaiting_attack = true;
    }
    return true;
}

// ---------- Action: cover ---------------------------------------------

bool handle_cover(Game *g, int player_idx,
                  const Card *cover_cards, const Card *attack_cards, int n) {
    engine_last_reject = ENGINE_REJECT_NONE;
    if (!in_play(g)) REJECT(ENGINE_REJECT_NOT_PLAYING);
    if (n <= 0) REJECT(ENGINE_REJECT_EMPTY);

    // TS validateCover checks for uncovered attacks BEFORE the defender
    // check; keep that priority.
    int uncovered = count_uncovered(g);
    if (uncovered == 0) REJECT(ENGINE_REJECT_NO_UNCOVERED);
    if (player_idx != g->defender) REJECT(ENGINE_REJECT_NOT_DEFENDER);

    Player *def = &g->players[player_idx];
    if (!all_in_hand(def, cover_cards, n)) REJECT(ENGINE_REJECT_NOT_IN_HAND);
    if (has_dup(cover_cards, n)) REJECT(ENGINE_REJECT_DUPLICATES);

    // Each attack card must be on the table & uncovered - matched by EXACT
    // card (suit+value), not just value. The value-only lookup let a request
    // naming an already-covered card slip past validation when another
    // same-rank attack was still uncovered (the defender double-tap bug the
    // TS side fixed in validateCover).
    for (int i = 0; i < n; i++) {
        bool found = false;
        for (int j = 0; j < g->num_battles; j++) {
            if (!!card_is_none(g->table_battles[j].defense)
                && card_eq(g->table_battles[j].attack, attack_cards[i])) {
                found = true; break;
            }
        }
        if (!found) REJECT(ENGINE_REJECT_ATTACK_NOT_ON_TABLE);
    }
    if (has_dup(attack_cards, n)) REJECT(ENGINE_REJECT_DUPLICATES);
    for (int i = 0; i < n; i++) {
        if (!can_cover(attack_cards[i], cover_cards[i], g->power_suit)) REJECT(ENGINE_REJECT_CANNOT_COVER);
    }

    // A COVER CLEARS THE GOODS, and it clears them BEFORE its snapshots. Any
    // good still set here was said over an uncovered table - a covered table has
    // nothing left to cover - so it is a silent good (game_shown_good_mask) and
    // no viewer was ever told about it. Clearing it after the SNAPs below put it
    // on the cover step's own board, and the client's opening beat
    // (anim_goods_opening reads the first step's mask) then flipped every one of
    // those badges to a check at the moment the cover landed.
    g->good_players_mask = 0;
    g->has_good_timestamp = false;

    // Apply each cover (with logging) and record discards if defender clears
    // their hand.
    for (int i = 0; i < n; i++) {
        Card cover_card = cover_cards[i];
        Card attack_card = attack_cards[i];
        int idx = -1;
        for (int j = 0; j < g->num_battles; j++) {
            if (!!card_is_none(g->table_battles[j].defense)
                && card_eq(g->table_battles[j].attack, attack_card)) {
                idx = j; break;
            }
        }
        if (idx < 0) REJECT(ENGINE_REJECT_ATTACK_NOT_ON_TABLE);
        g->table_battles[idx].defense = cover_card;
        hand_remove_card(def, cover_card);

        GameLog *l = log_alloc(g, LOG_COVER, player_idx);
        log_add_pair(l, cover_card, attack_card);
        if (i > 0) l->defender_index = COVER_JOINS_MARK;
        SNAP(g, ENGINE_HOOK_COVER, idx);
    }

    if (def->hand_count == 0) {
        // Discard all table cards, refill, advance defender. Mirrors the TS
        // `executeCover` end-of-round branch.
        int discarded = g->num_battles * 2;
        g->discard_pile_length += discarded;

        GameLog *l = log_alloc(g, LOG_DISCARD, -1);
        for (int i = 0; i < g->num_battles; i++) {
            log_add_card(l, g->table_battles[i].attack);
            if (!card_is_none(g->table_battles[i].defense)) log_add_card(l, g->table_battles[i].defense);
        }

        g->num_battles = 0;
        SNAP(g, ENGINE_HOOK_DISCARD, -1);

        refill_player_hands(g);

        g->first_attacker = (int8_t)g->defender;
        g->good_players_mask = 0;
        g->has_good_timestamp = false;

        if (def->hand_count == 0) {
            // Defender still empty after refill - they win.
            bool was_in = (g->players[g->first_attacker].status == PLAYER_STATUS_IN);
            g->players[g->first_attacker].status = PLAYER_STATUS_OUT;
            g->players[g->first_attacker].awaiting_attack = false;
            if (was_in) g->elimination_order[g->num_eliminated++] = g->first_attacker;
            log_alloc(g, LOG_PLAYER_OUT, g->first_attacker);
            SNAP(g, ENGINE_HOOK_OUT, g->first_attacker);
            g->first_attacker = (int8_t)get_next_player_index(g, g->first_attacker);
        }
        g->defender = (int8_t)get_next_player_index(g, g->first_attacker);

        GameLog *dc = log_alloc(g, LOG_DEFENDER_CHANGE, -1);
        dc->defender_index = g->defender;
        SNAP(g, ENGINE_HOOK_DEFENDER_MOVE, g->defender);
        return true;
    }

    g->good_players_mask = 0;
    g->has_good_timestamp = false;

    bool all_covered = (g->num_battles > 0);
    for (int i = 0; i < g->num_battles; i++) {
        if (!!card_is_none(g->table_battles[i].defense)) { all_covered = false; break; }
    }
    if (all_covered) {
        g->has_good_timestamp = true; // matches `game.good_timestamp = Date.now()`
        for (int i = 0; i < g->num_players; i++) {
            if (i != g->defender && g->players[i].status == PLAYER_STATUS_IN) {
                g->players[i].awaiting_attack = true;
            }
        }
    }
    return true;
}

// ---------- Action: pass ----------------------------------------------

bool handle_pass(Game *g, int player_idx, const Card *cards, int n_cards) {
    engine_last_reject = ENGINE_REJECT_NONE;
    if (!in_play(g)) REJECT(ENGINE_REJECT_NOT_PLAYING);
    // PODKIDNOY (GAME_RULE_NO_PASS): this table plays the throw-in game, where
    // the defender covers or picks up and there is no transfer at all. Checked
    // FIRST, ahead of every card-shape rule below, because it is not a fact
    // about these cards - the answer is the same for every hand a defender
    // could hold, and a "wrong values" reason for a move the game does not have
    // would send a UI hunting for a better card.
    if (!game_pass_allowed(g)) REJECT(ENGINE_REJECT_PASS_DISABLED);
    if (n_cards <= 0) REJECT(ENGINE_REJECT_EMPTY);

    // TS validatePass priority: same-value → duplicates → defender →
    // in-hand → table-nonempty → cover-present → values-match → capacity.
    int v = cards[0].value;
    if (!all_same_value(cards, n_cards)) REJECT(ENGINE_REJECT_NOT_SAME_VALUE);
    if (has_dup(cards, n_cards)) REJECT(ENGINE_REJECT_DUPLICATES);
    if (player_idx != g->defender) REJECT(ENGINE_REJECT_NOT_DEFENDER);

    Player *def = &g->players[player_idx];
    if (!all_in_hand(def, cards, n_cards)) REJECT(ENGINE_REJECT_NOT_IN_HAND);
    if (g->num_battles == 0) REJECT(ENGINE_REJECT_NO_TABLE_CARDS);
    for (int i = 0; i < g->num_battles; i++) if (!card_is_none(g->table_battles[i].defense)) REJECT(ENGINE_REJECT_COVER_PRESENT);
    for (int i = 0; i < g->num_battles; i++) if (g->table_battles[i].attack.value != v) REJECT(ENGINE_REJECT_PASS_VALUES);

    int next = get_next_player_index(g, g->defender);
    if (g->players[next].hand_count < n_cards + g->num_battles) REJECT(ENGINE_REJECT_PASS_CAPACITY);
    // A legal table never gets here (game.h GAME_LEGAL_BATTLES_MAX): a board no game reaches does.
    if (g->num_battles + n_cards > MAX_BATTLES) REJECT(ENGINE_REJECT_PASS_CAPACITY);

    GAME_PASS_PROBE_HIT();
    for (int i = 0; i < n_cards; i++) {
        hand_remove_card(def, cards[i]);
        Battle *b = &g->table_battles[g->num_battles++];
        b->attack = cards[i];
        b->defense = CARD_NONE;
    }

    GameLog *l = log_alloc(g, LOG_PASS, player_idx);
    for (int i = 0; i < n_cards; i++) log_add_card(l, cards[i]);

    g->good_players_mask = 0;
    g->has_good_timestamp = false;
    SNAP(g, ENGINE_HOOK_PASS, player_idx);

    if (no_cards_left(g) && def->hand_count == 0) {
        def->status = PLAYER_STATUS_OUT;
        def->awaiting_attack = false;
        g->elimination_order[g->num_eliminated++] = (int8_t)player_idx;
        log_alloc(g, LOG_PLAYER_OUT, player_idx);
        SNAP(g, ENGINE_HOOK_OUT, player_idx);
    }

    g->defender = (int8_t)next;
    GameLog *dc = log_alloc(g, LOG_DEFENDER_CHANGE, -1);
    dc->defender_index = g->defender;

    int uncovered = count_uncovered(g);
    int defender_cards = g->players[g->defender].hand_count;
    if (uncovered > defender_cards) {
        // TS throws here (post-mutation, so the move never commits). We
        // treat as fatal - abort the game - and report the reason.
        g->status = GAME_STATUS_GAME_OVER;
        REJECT(ENGINE_REJECT_PASS_OVERFLOW);
    }
    return true;
}

// ---------- Action: pickup --------------------------------------------

bool handle_pickup(Game *g, int player_idx) {
    engine_last_reject = ENGINE_REJECT_NONE;
    if (!in_play(g)) REJECT(ENGINE_REJECT_NOT_PLAYING);
    if (player_idx != g->defender) REJECT(ENGINE_REJECT_NOT_DEFENDER);
    if (g->num_battles == 0) REJECT(ENGINE_REJECT_NO_TABLE_CARDS);

    Player *def = &g->players[player_idx];
    GameLog *l = log_alloc(g, LOG_PICKUP, player_idx);
    // Before the PICKUP snapshot, for the reason handle_cover gives: a defender
    // picks up only while an attack is uncovered, so any good still set is a
    // silent one, and the pickup step's board must not be the first to show it.
    g->good_players_mask = 0;
    g->has_good_timestamp = false;

    // TS pickup logs table cards attack-major (all attacks' cards in battle
    // order, defense right after its attack) - same interleaving here.
    //
    // The hand append is BOUNDED, like log_add_card beside it. A legal bout can
    // never fill a 64-card hand (a defender may face at most hand_count attacks,
    // so pickup at worst doubles a hand that was already under the cap), but
    // this is the engine, and a caller that hands it a wide table - a corrupt
    // row, a hostile marshal, a bot's sampled world - used to walk straight off
    // the end of `hand`: 2 cards per battle, no check. It cost real time to find
    // (the door fuzz, then e2e/wasm_kernel_fuzz and now tests.c
    // test_doors_survive_hostile_bytes; 40 battles: 3 + 2*40 = 83 into hand[64], a wasm trap
    // ~19 cards past the end) because the wide table only reaches this path
    // through a ROLLOUT, so it read as a bot bug for hours. Drop the excess: a
    // truncated hand is a wrong game, but a corrupted Game is a wrong process.
    for (int i = 0; i < g->num_battles; i++) {
        Battle *b = &g->table_battles[i];
        log_add_card(l, b->attack);
        if (def->hand_count < MAX_HAND_SIZE) def->hand[def->hand_count++] = b->attack;
        if (!card_is_none(b->defense)) {
            log_add_card(l, b->defense);
            if (def->hand_count < MAX_HAND_SIZE) def->hand[def->hand_count++] = b->defense;
        }
    }
    g->num_battles = 0;
    SNAP(g, ENGINE_HOOK_PICKUP, player_idx);

    // Whether the refill hands anyone a card: the stock, or the trump under it.
    const int stock_before = g->deck_count;
    const bool flip_before = g->has_flipped;
    refill_player_hands(g);

    g->first_attacker = (int8_t)get_next_player_index(g, g->defender);
    g->defender = (int8_t)get_next_player_index(g, g->first_attacker);

    GameLog *dc = log_alloc(g, LOG_DEFENDER_CHANGE, -1);
    dc->defender_index = g->defender;
    g->good_players_mask = 0;
    g->has_good_timestamp = false;

    // THE REPETITION DRAW's one checkpoint (game.h GameRepetition): a pickup that
    // drew nobody a card. The game's own status says it is over, so every apply
    // path - awire_apply, the replay's replay_action_apply, a bot's rollout -
    // ends here alike, and game_done reads it as over with every seat still in
    // a fool.
    if (rep_checkpoint(g, g->deck_count != stock_before || g->has_flipped != flip_before))
        g->status = GAME_STATUS_GAME_OVER;
    return true;
}

// ---------- Action: good ----------------------------------------------

static void execute_round_transition(Game *g) {
    // TS emits a MAGIC_TRANSITION event with the pre-discard state.
    SNAP(g, ENGINE_HOOK_MAGIC_TRANSITION, -1);

    int discarded = g->num_battles * 2;
    g->discard_pile_length += discarded;

    GameLog *l = log_alloc(g, LOG_DISCARD, -1);
    for (int i = 0; i < g->num_battles; i++) {
        log_add_card(l, g->table_battles[i].attack);
        if (!card_is_none(g->table_battles[i].defense)) log_add_card(l, g->table_battles[i].defense);
    }
    g->num_battles = 0;
    SNAP(g, ENGINE_HOOK_TRASH, -1);

    refill_player_hands(g);

    g->first_attacker = (int8_t)g->defender;
    g->defender = (int8_t)get_next_player_index(g, g->first_attacker);

    GameLog *dc = log_alloc(g, LOG_DEFENDER_CHANGE, -1);
    dc->defender_index = g->defender;

    g->good_players_mask = 0;
    g->has_good_timestamp = false;
}

bool game_seat_awaiting(const Game *g, int seat) {
    const Player *p = &g->players[seat];
    return p->awaiting_attack && p->status == PLAYER_STATUS_IN && seat != g->defender
           && !(g->good_players_mask & (1u << seat));
}

uint32_t game_shown_good_mask(const Game *g) {
    if (g->num_battles == 0 || count_uncovered(g) > 0) return 0;
    return g->good_players_mask;
}

uint32_t game_viewer_good_mask(const Game *g, int viewer) {
    const uint32_t own = viewer >= 0 && viewer < g->num_players ? 1u << viewer : 0u;
    return count_uncovered(g) > 0 ? g->good_players_mask & own : g->good_players_mask;
}

void game_log_join_cover(Game *g) {
    for (int i = g->num_logs - 1; i >= 0; i--)
        if (g->logs[i].log_type == LOG_COVER) { g->logs[i].defender_index = COVER_JOINS_MARK; return; }
}

bool handle_good(Game *g, int player_idx) {
    engine_last_reject = ENGINE_REJECT_NONE;
    if (!in_play(g)) REJECT(ENGINE_REJECT_NOT_PLAYING);
    if (g->players[player_idx].status != PLAYER_STATUS_IN) REJECT(ENGINE_REJECT_NOT_IN_STATUS);
    if (player_idx == g->defender) REJECT(ENGINE_REJECT_IS_DEFENDER);
    if (g->num_battles == 0 && player_idx == g->first_attacker) REJECT(ENGINE_REJECT_FIRST_MUST_ATTACK);
    if (g->good_players_mask & (1u << player_idx)) REJECT(ENGINE_REJECT_ALREADY_GOOD);

    // A good lives in the mask and nowhere else. It used to clear the seat's
    // awaiting_attack too, and the next attack, cover, transfer or pickup -
    // which zeroes the mask - left that flag cleared: a silent good leaving a
    // trace on the board after it was gone. The replay codec drops a good the
    // next move supersedes (replay.c log_atom_kind), because it is dead state,
    // so the rebuilt game kept the flag set and finished on a different board.
    // game_seat_awaiting reads the mask instead.
    g->good_players_mask |= (1u << player_idx);
    log_alloc(g, LOG_GOOD, player_idx);

    // Count attackers and check all_attackers_good.
    int n_attackers = 0;
    bool all_good = true;
    for (int i = 0; i < g->num_players; i++) {
        if (i != g->defender && g->players[i].status == PLAYER_STATUS_IN) {
            n_attackers++;
            if (!(g->good_players_mask & (1u << i))) all_good = false;
        }
    }
    if (n_attackers == 0) all_good = false;

    bool all_covered = (g->num_battles > 0);
    for (int i = 0; i < g->num_battles; i++) {
        if (!!card_is_none(g->table_battles[i].defense)) { all_covered = false; break; }
    }
    if (all_good && all_covered) execute_round_transition(g);
    return true;
}

// One decoded action applied - the kind->handler dispatch every host used to
// copy (iOS fio_apply_awire, the native server's apply_move_json, bot_drive's
// own apply_move). The switch is a kernel fact, so it lives here beside the
// handlers, and callers route through it instead of re-enumerating move types.
// awire_decode already guarantees a cover frame's covering/attack cards pair up
// n-for-n, so no arity re-check is needed. engine_last_reject holds the reason
// on a false return; the caller owns any snapshot/event bookkeeping around it.
bool awire_apply(Game *g, int seat, const AwireAction *a) {
    if (!g || !a || seat < 0 || seat >= g->num_players) return false;
    bool ok;
    switch (a->kind) {
        case AWIRE_ATTACK: ok = handle_attack(g, seat, a->cards, a->n); break;
        case AWIRE_COVER:  ok = handle_cover(g, seat, a->cards, a->attacks, a->n); break;
        case AWIRE_PASS:   ok = handle_pass(g, seat, a->cards, a->n); break;
        case AWIRE_PICKUP: ok = handle_pickup(g, seat); break;
        case AWIRE_GOOD:   ok = handle_good(g, seat); break;
        default:           return false;
    }
    if (ok) game_settle_status(g);   // the kernel records its own game-over
    return ok;
}

// Standalone entries mirroring the TS exports (see game.h).
void engine_run_round_transition(Game *g) { execute_round_transition(g); }
void engine_run_refill(Game *g) { refill_player_hands(g); }

// ---------- should_bot_act --------------------------------------------

bool should_bot_act(const Game *g, int bot_idx) {
    if (g->status != GAME_STATUS_PLAYING) return false;
    if (g->players[bot_idx].status != PLAYER_STATUS_IN) return false;
    bool all_covered = (g->num_battles > 0);
    for (int i = 0; i < g->num_battles; i++) {
        if (!!card_is_none(g->table_battles[i].defense)) { all_covered = false; break; }
    }
    return turn_may_act(g->status, g->players[bot_idx].status, bot_idx, g->num_battles, all_covered,
                        g->first_attacker, g->defender, g->good_players_mask);
}

// ---------- Clone -----------------------------------------------------

void game_clone(Game *dst, const Game *src) {
    memcpy(dst, src, sizeof(Game));
}
