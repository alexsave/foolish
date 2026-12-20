// See bot_drive.h.

#include "bot_drive.h"
#include "bot_memory.h"

#include "bot_roster.h"
#include "game.h"
#include "legal.h"
#include "../../../shared/c/rng.h"
#include "../../../shared/c/fnv.h"
#include <string.h>

// ---------- pacing ---------------------------------------------------------

// The values are bot_drive.h's (BOT_PACE_MS_*), where the reason for each is.

int bot_pacing_ms(int pacing_class, int humans_present) {
    switch (pacing_class) {
        case BOT_PACE_MOVE:
        case BOT_PACE_ROUND_TRANSITION:
            return humans_present ? BOT_PACE_MS_WITH_HUMANS : BOT_PACE_MS_BOTS_ONLY;
        // Nothing became visible, so there is nothing to give the eye time to
        // follow. NOTE this is deliberately stricter than the server's current
        // rule, which skips the wait only in bots-only games and otherwise
        // pauses 3000ms even for a cycle that changed nothing on screen - i.e.
        // it pads a game with silent passives. Bundling exists precisely so
        // those coalesce and cost nothing.
        case BOT_PACE_BUNDLED_PASSIVE:
        case BOT_PACE_NONE:
        default:
            return 0;
    }
}

// A human is still IN: they set the tempo. OUT humans still watch, but a game
// they left plays at the bots-only pace, as it always has.
static int humans_in(const Game *g, uint32_t human_mask) {
    for (int i = 0; i < g->num_players; i++)
        if ((human_mask & (1u << i)) && g->players[i].status == PLAYER_STATUS_IN) return 1;
    return 0;
}

int bot_brisk(const Game *g, uint32_t human_mask) {
    if (!g || (g->status != GAME_STATUS_PLAYING && g->status != GAME_STATUS_GAME_OVER)) return 0;
    const uint32_t seats = (1u << g->num_players) - 1u;
    return (seats & ~human_mask) != 0 && !humans_in(g, human_mask);
}

// The wait for one drive cycle, in a single call: the max pacing class across
// the cycle's visible actions, priced by bot_pacing_ms, reduced when a human is
// still IN (they set the tempo). Zero when nothing visible happened. Every host
// used to reduce the actions to a max and re-check humans itself (the native
// loop, fio_bot_drive); that "how long" is the kernel's to say, once, so
// the trampoline host is left owning only the loop and the actual sleep.
int bot_cycle_delay_ms(const Game *g, uint32_t human_mask, const BotDriveOut *drv) {
    if (!g || !drv) return 0;
    int pace = BOT_PACE_NONE;
    for (int i = 0; i < drv->n; i++)
        if (drv->actions[i].pacing_class > pace) pace = drv->actions[i].pacing_class;
    return bot_pacing_ms(pace, humans_in(g, human_mask));
}

// See bot_drive.h. The pace is a visible move's: an operation that showed a
// viewer nothing never moved the clock (table.c), so the clock only ever names
// something somebody watched.
int bot_wait_ms(const Game *g, uint32_t human_mask, int64_t shown_ms, int64_t settles_ms, int64_t now_ms) {
    if (!g) return 0;
    const int humans = humans_in(g, human_mask);
    const int64_t from = humans ? settles_ms : shown_ms;
    int64_t at = from + bot_pacing_ms(BOT_PACE_MOVE, humans);
    // Bots alone still wait out the animation (a bout end is longer than the
    // pace): a page that is sent the next move early draws it out of turn.
    if (!humans && settles_ms + BOT_PACE_MS_SETTLED > at) at = settles_ms + BOT_PACE_MS_SETTLED;
    const int64_t wait = at - now_ms;
    if (from <= 0 || wait <= 0) return 0;
    // A clock on another host's time says the two clocks disagree, not that a
    // viewer is busy (the same test table.c next_clock queues by).
    if (bot_clock_foreign(shown_ms, settles_ms, now_ms)) return 0;
    return wait > BOT_PACE_WAIT_MAX_MS ? BOT_PACE_WAIT_MAX_MS : (int)wait;
}

int bot_clock_foreign(int64_t shown_ms, int64_t settles_ms, int64_t now_ms) {
    return shown_ms - now_ms > BOT_PACE_WAIT_MAX_MS || settles_ms - now_ms > BOT_CLOCK_HORIZON_MS;
}

// ---------- eligibility ----------------------------------------------------

// LegalMoves is far too big for the wasm module's 22KiB shadow stack (the same
// reason robusta/blackpowder hoist their MC scratch off the stack). One shared
// static is safe within a thread: bot_drive is never re-entered, and the MC
// bots it invokes keep their own scratch. _Thread_local (Stage 5,
// SERVER_SCALING.md) makes "one shared static" true PER THREAD instead of
// process-wide - the native server drives concurrent games' bot_drive calls
// on different threads (each already serialized against itself by its own
// per-game lock), and a single process-wide g_scratch would let two games'
// eligibility scans tear each other's move list. wasm stays a plain global
// (c/Makefile's `-D_Thread_local=`, single-threaded module, unaffected).
static _Thread_local LegalMoves g_scratch;

static int seat_can_act(const Game *g, int seat, uint32_t human_mask, LegalMoves *lm) {
    if (human_mask & (1u << seat)) return 0;
    if (!should_bot_act(g, seat)) return 0;
    calculate_legal_moves(g, seat, lm);
    return lm->n > 0;
}

// seat_can_act's answer without the menu (legal.h legal_any): for a question that reads nothing
// else of it - which seats are eligible - so no combinatorial enumeration runs per commit.
static int seat_may_act(const Game *g, int seat, uint32_t human_mask) {
    if (human_mask & (1u << seat)) return 0;
    if (!should_bot_act(g, seat)) return 0;
    return legal_any(g, seat);
}

uint32_t bot_drive_eligible_mask(const Game *g, uint32_t human_mask) {
    if (!g || game_done(g) >= 0) return 0;
    uint32_t mask = 0;
    for (int seat = 0; seat < g->num_players; seat++)
        if (seat_may_act(g, seat, human_mask)) mask |= (1u << seat);
    return mask;
}

// ---------- fair selection -------------------------------------------------

// A shuffle seed derived from PUBLIC game state only. Deterministic (so a
// replay or a test reproduces the same bot order), varies every action (so no
// seat holds a systematic tempo advantage), and consumes no RNG - drawing from
// the game stream here would shift every subsequent refill and break the
// "reproducible from the deal seed" property.
static uint32_t drive_seed(const Game *g) {
    uint32_t h = 0x9E3779B9u;
#define MIX(v) do { h ^= (uint32_t)(v); h *= 0x85EBCA77u; h ^= h >> 13; } while (0)
    MIX(bot_mem_records(g));
    MIX(g->num_battles);
    MIX(g->deck_count);
    MIX(g->discard_pile_length);
    MIX(g->defender);
    MIX(g->first_attacker);
    MIX(g->good_players_mask);
    for (int i = 0; i < g->num_players; i++) MIX(g->players[i].hand_count * 31 + i);
#undef MIX
    return h ? h : 1;
}

// The few scalars that tell a silent `good` from a round-transitioning one.
// Snapshotting the whole Game would put ~100KB (logs[] included) on the stack,
// which the wasm shadow stack cannot hold.
typedef struct { int16_t discard; int8_t defender; int8_t battles; uint32_t shown_goods; } BoardMark;

static BoardMark mark(const Game *g) {
    BoardMark m;
    m.discard     = g->discard_pile_length;
    m.defender    = g->defender;
    m.battles     = g->num_battles;
    m.shown_goods = game_shown_good_mask(g);
    return m;
}

// Did applying this move put anything on screen?
//
// TWO KINDS OF `good`, and only one of them is a move.
//
// A good said over a FULLY COVERED table is the real thing - the only good a
// human can say (play_can_say_good), the Russian "bito". Its badge turns on its
// own push (TableCommit.goods_changed) and it is paced like any other move.
//
// A good said while an attack is still UNCOVERED is a bot declining to throw
// in. Bots need it - it is how a seat leaves the eligible set - but in the real
// game you skip attacking by simply not attacking, and it is SILENT: classed
// BUNDLED_PASSIVE, so it rides the same cycle as the next visible action and
// costs no beat. Pricing it as a move (#229) turned "bot attacks, bot attacks"
// into "good, good, good, attack, good, good, good, attack" at 3000ms a beat.
// The next card clears it anyway, so nothing a viewer is shown ever wears it.
//
// The test is game_shown_good_mask, the same one table.c's goods_changed asks,
// so the pacing and the push can never disagree about which goods are silent.
//
// ROUND TRANSITION outranks both: a good that empties the table is paced by the
// sweep it caused. `wait` is never enumerated and changes nothing, so it stays
// silent.
static int classify(int move_type, const BoardMark *before, const Game *after) {
    if (move_type != MOVE_GOOD && move_type != MOVE_WAIT) return BOT_PACE_MOVE;
    if (after->discard_pile_length != before->discard
        || after->defender != before->defender
        || after->num_battles != before->battles) return BOT_PACE_ROUND_TRANSITION;
    if (game_shown_good_mask(after) != before->shown_goods) return BOT_PACE_MOVE;
    return BOT_PACE_BUNDLED_PASSIVE;
}

// ---------- the cycle ------------------------------------------------------

// _Thread_local for the reason engine_snap_hook is (game.h): every host
// installs this around one drive and puts the previous one back, and a native
// host drives several games at once on several threads. Shared, one thread's
// install would seed another thread's decisions from the wrong game's base.
// wasm stays a plain global (c/Makefile's `-D_Thread_local=`, single-threaded).
_Thread_local void (*bot_drive_pre_action_hook)(const Game *g, int seat, int phase) = 0;

void bot_drive_seed_decision(const Game *g, uint32_t base, uint32_t log_offset, int phase) {
    // The progress term, folded into the secret base so it reaches every salt's
    // stream through the one mix game_state_seed already avalanches (its final
    // xorshift-multiply chain), and so a host with no base still gets a seed
    // that moves. Knuth's multiplicative constant spreads +1 across all 32 bits.
    const uint32_t progress = bot_mem_bound(g) ? bot_mem_records(g) : log_offset + (uint32_t)g->num_logs;
    base ^= progress * 2654435761u;
    if (phase == BOT_DRIVE_PHASE_CHOOSE) {
        random_strategy_set_seed(game_state_seed(g, base, GAME_SEED_SALT_STRATEGY));
        game_rng_set(game_state_seed(g, base, GAME_SEED_SALT_SEARCH));
    } else {
        game_rng_set(game_state_seed(g, base, GAME_SEED_SALT_DRAW));
    }
}

uint32_t bot_drive_seed_base(const uint8_t *seed, int len) {
    if (!seed || len <= 0) return 0u;
    return fnv1a32(FNV32_OFFSET, seed, (size_t)len);
}

// Choose with the snapshot hook OFF.
//
// A strategy's deliberation is not the board. The Monte-Carlo bots search by
// running real handle_* calls over scratch games (world/trial), and
// engine_snap_hook is global - so a cycle that left it installed across the
// choose would hand the host an animation plan built from a rollout's imaginary
// cards, and fill MAX_SNAPS with them before the real move even landed.
//
// Hosts that choose and apply in SEPARATE calls never see this: they reset the
// snapshot buffer when they open the apply, which is after the choose (the wasm
// bridge's begin_action). A cycle does both in one call, so it must say so.
// Restores rather than clears: whether snapshots are wanted at all is the
// host's call, and a bundle's earlier actions have already recorded theirs.
static int choose_move(BotDriveChoose choose, const Game *g, int seat, const LegalMoves *moves) {
    void (*saved)(const Game *, int, int) = engine_snap_hook;
    engine_snap_hook = 0;
    int idx = choose(g, seat, moves);
    engine_snap_hook = saved;
    return idx;
}

int bot_drive_roster_choose(const Game *g, int seat, const LegalMoves *moves) {
    // Seats carry a STRAT_* id by kernel-wide convention (the kernel itself
    // reads it - espresso_prod checks strategy_key == STRAT_RANDOM), so the
    // roster entry is resolved back from the brain. That mapping is 1:1 and the
    // roster tests pin it that way.
    return bot_roster_choose(bot_roster_find_by_strat(g->players[seat].strategy_key), g, seat, moves);
}

// Same move? Compares what the kernel's enumerator produced, so this is an
// exact structural match (type + cards + cover targets), not a heuristic.
static int same_move(const LegalMove *a, const LegalMove *b) {
    if (a->type != b->type || a->n_cards != b->n_cards) return 0;
    for (int i = 0; i < a->n_cards; i++) {
        if (a->cards[i].suit != b->cards[i].suit || a->cards[i].value != b->cards[i].value) return 0;
        if (a->type == MOVE_COVER
            && (a->attack_cards[i].suit != b->attack_cards[i].suit
                || a->attack_cards[i].value != b->attack_cards[i].value)) return 0;
    }
    return 1;
}

// The seat's preferred move, but only if the CURRENT menu still contains it -
// legality is never taken on the host's word. Returns its index in `moves`, or
// -1 to mean "search normally".
static int pref_index(const BotDrivePref *pref, int n_pref, int seat,
                      const LegalMoves *moves) {
    if (!pref) return -1;
    for (int p = 0; p < n_pref; p++) {
        if (pref[p].seat != seat) continue;
        for (int i = 0; i < moves->n; i++)
            if (same_move(&moves->moves[i], &pref[p].move)) return i;
        return -1;   // stale: the reloaded state took it away - re-choose
    }
    return -1;
}

int bot_drive(Game *g, uint32_t human_mask, int max_actions,
              const BotDrivePref *pref, int n_pref, BotDriveOut *out) {
    return bot_drive_with(g, human_mask, max_actions, pref, n_pref, bot_drive_roster_choose, out);
}

int bot_drive_with(Game *g, uint32_t human_mask, int max_actions,
                   const BotDrivePref *pref, int n_pref, BotDriveChoose choose, BotDriveOut *out) {
    if (!g || !out || !choose) return -1;
    out->n = 0;
    out->stop = BOT_STOP_NO_ELIGIBLE;
    out->ended = -1;

    if (max_actions <= 0 || max_actions > BOT_DRIVE_MAX_ACTIONS)
        max_actions = BOT_DRIVE_MAX_ACTIONS;

    out->ended = game_done(g);
    if (out->ended >= 0) { game_settle_status(g); out->stop = BOT_STOP_ENDED; return 0; }

    // Collect the eligible bot seats, then shuffle ONCE and walk that order -
    // exactly the server's cycle. Re-collecting after each bundled passive
    // would be equivalent (a silent `good` only ever clears the ACTOR's own bit
    // in good_players_mask; anything that changes another seat's eligibility is
    // a round transition, which is not silent and therefore ends the cycle) but
    // it would also reorder the bundle, and the products must stay comparable
    // to the TS cycle byte-for-byte.
    int order[MAX_PLAYERS];
    int n_order = 0;
    for (int seat = 0; seat < g->num_players; seat++)
        if (seat_may_act(g, seat, human_mask)) order[n_order++] = seat;

    if (n_order == 0) { out->stop = BOT_STOP_NO_ELIGIBLE; return 0; }

    uint64_t rs = drive_seed(g);
    for (int i = n_order - 1; i > 0; i--) {
        int j = (int)(rng_u32(&rs) % (uint32_t)(i + 1));
        int t = order[i]; order[i] = order[j]; order[j] = t;
    }

    for (int i = 0; i < n_order && out->n < max_actions; i++) {
        int seat = order[i];
        // Re-verify: an earlier action in this same cycle may have taken this
        // seat's move away.
        if (!seat_can_act(g, seat, human_mask, &g_scratch)) continue;

        // A move this seat already chose in a failed CAS attempt, if the
        // reloaded state still allows it - reusing it skips the search, which
        // is the entire point (see BotDrivePref). No CHOOSE phase then: there
        // is no search to seed, exactly as on the host's own replay path.
        int idx = pref_index(pref, n_pref, seat, &g_scratch);
        if (idx < 0) {
            if (bot_drive_pre_action_hook)
                bot_drive_pre_action_hook(g, seat, BOT_DRIVE_PHASE_CHOOSE);
            idx = choose_move(choose, g, seat, &g_scratch);
        }
        if (idx < 0 || idx >= g_scratch.n) continue;

        // The move as the action records it: its own cards and nothing else. A menu entry's slots past
        // n_cards (and a non-cover's attack_cards) hold whatever an earlier enumeration left in the
        // scratch, so a copy of the entry would make the action's bytes depend on what was enumerated
        // before it, not on the move: the same row would drive byte-different cycles on two tables.
        const LegalMove *pick = &g_scratch.moves[idx];
        LegalMove move;
        memset(&move, 0, sizeof move);
        move.type = pick->type;
        move.n_cards = pick->n_cards;
        for (int k = 0; k < pick->n_cards && k < MAX_MOVE_CARDS; k++) {
            move.cards[k] = pick->cards[k];
            if (pick->type == MOVE_COVER) move.attack_cards[k] = pick->attack_cards[k];
        }
        BoardMark before = mark(g);
        // Per-DECISION, not per-cycle, and after the search: a strategy's
        // rollouts refill scratch games off the draw stream, so this both
        // undoes that consumption and is the point a one-move-per-call host
        // seeds at. Choosing cannot change the real board, so the seed is the
        // same value it would have been before the search.
        if (bot_drive_pre_action_hook)
            bot_drive_pre_action_hook(g, seat, BOT_DRIVE_PHASE_APPLY);
        if (!legal_move_apply(g, seat, &move)) continue;   // rejected: try the next bot

        BotDriveAction *a = &out->actions[out->n++];
        a->seat = (int8_t)seat;
        a->move = move;
        a->pacing_class = (uint8_t)classify(move.type, &before, g);

        out->ended = game_done(g);
        if (out->ended >= 0) { game_settle_status(g); out->stop = BOT_STOP_ENDED; return out->n; }

        // Silent actions bundle: keep going and let the next bot ride the same
        // cycle. Anything visible ends the cycle so the host can render it.
        if (a->pacing_class != BOT_PACE_BUNDLED_PASSIVE) {
            out->stop = BOT_STOP_EVENTS;
            return out->n;
        }
    }

    out->stop = (out->n >= max_actions) ? BOT_STOP_MAX : BOT_STOP_NO_ELIGIBLE;
    return out->n;
}
