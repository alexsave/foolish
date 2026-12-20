#include "replay_steps.h"
#include "legal.h"
#include "snap_room.h"
#include "card.h"
#include "view.h"
#include "../../../shared/c/le_bytes.h"
#include <string.h>

// Two passes, because a deck has to exist before the deal that consumes it:
// pass 1 decodes the code for its atoms (the hands, the draw order, the moves);
// pass 2 builds the deck those atoms imply and plays the moves through the
// engine. The decode is where the cost is and it happens once.

// One step's hooks (the snapshots reset per step), and the deal is a step: the
// kernel's one snapshot-store size, MAX_SNAPS (game.h), which holds it.
#define RS_MAX_SNAPS   MAX_SNAPS

typedef struct {
    Card hands[MAX_PLAYERS][CARDS_PER_PLAYER];
    int  dealt[MAX_PLAYERS];        // cards recorded per seat
    int  n_dealt_seats;
    Card draws[MAX_DECK];
    int  n_draws;
    ReplayAction *acts;             // caller storage
    int  acts_cap;
    int  n_acts;
    int  overflow;                  // latched; a truncated stream is not replayable
} RsCollect;

static void rs_collect(void *ctx, const ReplayAtom *a) {
    RsCollect *c = (RsCollect *)ctx;
    switch (a->kind) {
        case REPLAY_ATOM_DEAL:
            if (a->seat < 0 || a->seat >= MAX_PLAYERS ||
                a->n_cards != CARDS_PER_PLAYER) { c->overflow = 1; return; }
            for (int i = 0; i < CARDS_PER_PLAYER; i++) c->hands[a->seat][i] = a->cards[i];
            c->dealt[a->seat] = a->n_cards;
            if (a->seat + 1 > c->n_dealt_seats) c->n_dealt_seats = a->seat + 1;
            return;
        case REPLAY_ATOM_DRAW:
            for (int i = 0; i < a->n_cards; i++) {
                if (c->n_draws >= MAX_DECK) { c->overflow = 1; return; }
                c->draws[c->n_draws++] = a->cards[i];
            }
            return;
        default: {
            if (c->n_acts >= c->acts_cap) { c->overflow = 1; return; }
            ReplayAction *r = &c->acts[c->n_acts++];
            r->kind = a->kind;
            r->seat = a->seat;
            r->n_cards = a->n_cards;
            for (int i = 0; i < a->n_cards; i++) r->cards[i] = a->cards[i];
            r->target = a->target;
            r->joins = a->joins;
            return;
        }
    }
}

/* ---------------------------- snapshot capture ---------------------------- */
// Same trick as the iOS bridge: state_put/put_state read only the Game prefix,
// so a prefix copy can stand in for a Game when an event is rendered.

#define RS_GAME_PREFIX (__builtin_offsetof(Game, num_logs))
typedef struct { _Alignas(8) unsigned char bytes[RS_GAME_PREFIX]; } RsSnapSlot;

static RsSnapSlot g_rs_snaps[RS_MAX_SNAPS];
static int        g_rs_tags[RS_MAX_SNAPS];
static int        g_rs_aux[RS_MAX_SNAPS];
static int        g_rs_n;

static void rs_snap_cb(const Game *g, int tag, int aux) {
    ENGINE_SNAP_ROOM(g_rs_n < RS_MAX_SNAPS);
    if (g_rs_n >= RS_MAX_SNAPS) return;
    game_copy_head((Game *)(void *)g_rs_snaps[g_rs_n].bytes, g, RS_GAME_PREFIX);
    g_rs_tags[g_rs_n] = tag;
    g_rs_aux[g_rs_n] = aux;
    g_rs_n++;
}

// Walk what the last engine call produced, then forget it. The logs are sliced
// from 0 because rs_step clears them per action: unlike the iOS bridge's
// resident Game (whose log is the whole history the encoder reads back), this
// game is a scratch playback and nothing reads its past.
static void rs_walk(const Game *g, int viewer, EvwSink sink, void *ctx) {
    EvSnap refs[RS_MAX_SNAPS];
    for (int i = 0; i < g_rs_n; i++) {
        refs[i].g = (const Game *)(const void *)g_rs_snaps[i].bytes;
        refs[i].tag = g_rs_tags[i];
        refs[i].aux = g_rs_aux[i];
    }
    evwire_walk(refs, g_rs_n, g->logs, g->num_logs, viewer, sink, ctx);
}

/* ------------------------------ deck rebuild ------------------------------ */

// hands (seat-major, as dealt: deal_initial takes all CARDS_PER_PLAYER for one
// seat before the next) ++ the flip ++ every stock draw in pop order ++ the
// cards that never came out.
//
// The tail matters even though it is never drawn: deck_count is on screen. Its
// identities do not - nothing reveals them, by construction - but its SIZE is
// the difference between a truthful deck and a wrong one.
//
// The trump is skipped when copying draws: the engine holds the flip outside
// the deck (has_flipped) and hands it over when the stock runs dry, so the
// decoder's last DRAW - the flipped_held branch - is already accounted for.
// Copying it too would deal the trump twice.
static int rs_build_deck(const RsCollect *c, int n, int trump_id, Card *deck) {
    const int min_v = min_value_for(n);
    int pos = 0;

    for (int s = 0; s < n; s++)
        for (int k = 0; k < CARDS_PER_PLAYER; k++) deck[pos++] = c->hands[s][k];

    deck[pos++] = card_of_id(trump_id);

    for (int i = 0; i < c->n_draws; i++) {
        if (card_to_id(c->draws[i]) == trump_id) continue;
        if (pos >= MAX_DECK) return -1;
        deck[pos++] = c->draws[i];
    }

    unsigned long long seen = 0;
    for (int i = 0; i < pos; i++) seen |= 1ull << card_to_id(deck[i]);
    for (int suit = 0; suit < NUM_SUITS; suit++) {
        for (int v = min_v; v <= ACE_VALUE; v++) {
            Card t; t.suit = (int8_t)suit; t.value = (int8_t)v;
            if (seen & (1ull << card_to_id(t))) continue;
            if (pos >= MAX_DECK) return -1;
            deck[pos++] = t;
        }
    }
    return pos;
}

/* -------------------------------- playback -------------------------------- */

// One action: capture its hooks, then walk them into events. Logs are cleared
// first so the walk sees this action's records and no others.
#define RS_STEP_BEGIN(g) do { g_rs_n = 0; (g)->num_logs = 0; } while (0)

int replay_bout_goods(const Game *g, int8_t *seats) {
    int n = 0;
    if (g->num_battles <= 0) return 0;
    for (int k = 0, s = g->first_attacker; k < g->num_players; k++, s = (s + 1) % g->num_players) {
        if (s == g->defender || g->players[s].status != PLAYER_STATUS_IN) continue;
        if (g->good_players_mask & (1u << s)) continue;   // said already: its good has its own step
        // An attacker's menu lists its throw-ins before its GOOD (legal.c
        // calc_moves), so a menu cut at one move is a throw-in exactly when the
        // seat has any.
        LegalMove first;
        if (legal_moves_into(g, s, &first, 1) == 1 && first.type == MOVE_ATTACK) seats[n++] = (int8_t)s;
    }
    return n;
}

void replay_action_apply(Game *g, const ReplayAction *a) {
    switch (a->kind) {
        case REPLAY_ATOM_ATTACK:
            handle_attack(g, a->seat, a->cards, a->n_cards);
            break;
        case REPLAY_ATOM_COVER:
            handle_cover(g, a->seat, a->cards, &a->target, 1);
            if (a->joins) game_log_join_cover(g);
            break;
        case REPLAY_ATOM_PASS:
            handle_pass(g, a->seat, a->cards, a->n_cards);
            break;
        case REPLAY_ATOM_PICKUP:
            handle_pickup(g, a->seat);
            break;
        case REPLAY_ATOM_GOOD:
            // A good the bout survived - the codec only emits one when another
            // attacker has yet to declare, so this never reaches the transition
            // below. Seats already good here are the ROUND_END loop's problem.
            handle_good(g, a->seat);
            break;
        case REPLAY_ATOM_ROUND_END:
            // The live path: every IN attacker says good, and the last one to
            // do it triggers the transition (handle_good). A round whose
            // attackers are ALL out says nothing and would hang here, so the
            // transition is run directly - the same branch apply_round_end has
            // for it, and the reason the decoder reports ROUND_END as an atom
            // instead of leaving it to be inferred from a GOOD that never came.
            // The goods stop at the one that closes the bout. A replay says the
            // judged goods first (rs_play), so that one may come before the
            // end of the seats, and a seat past it would say good again into
            // the next bout.
            for (int s = 0; s < g->num_players && g->num_battles > 0; s++) {
                if (s == g->defender) continue;
                if (g->players[s].status != PLAYER_STATUS_IN) continue;
                if (g->good_players_mask & (1u << s)) continue;
                handle_good(g, s);
            }
            if (g->num_battles > 0) engine_run_round_transition(g);
            break;
        default:
            break;
    }
}

// The game the last successful replay_steps_v6 rebuilt - the state a code
// decodes TO. A mid-game code's continuation (an iMessage turn) plays on from
// exactly this, so it outlives the call rather than being scratch.
static Game g_rs_game;

const Game *replay_steps_last_game(void) { return &g_rs_game; }

// The action `step` is being called for, or NULL for the opening deal. The
// step callbacks that need to know WHAT they are looking at read it here rather
// than take it as a parameter, so the two consumers that do not care (the
// phone's sink, the web's frames) keep the same signature.
static const ReplayAction *g_rs_cur;

// THE GOODS AT A BOUT'S END (replay_steps.h replay_bout_goods). A code keeps
// one ROUND_END for them, so the playback says them itself: one GOOD step per
// attacker who could have thrown in, in attacker order, before the ROUND_END
// step. When every attacker still in could have, the last of them is the good
// that closed the bout, so it IS the ROUND_END step and that step carries its
// seat. g_rs_bout holds the order and how many of it were said before the step
// now playing, for the memory (rs_step_memory).
typedef struct {
    int8_t seats[MAX_PLAYERS];
    int    n;      // the goods judged at this bout's end
    int    said;   // of them, the goods said before the step now playing
    int    seat;   // the ROUND_END step's own good, or -1 when it had no choice
} RsBoutGoods;
static _Thread_local RsBoutGoods g_rs_bout;
static _Thread_local ReplayAction g_rs_good;   // the bout-end GOOD step now playing
static _Thread_local int g_rs_atom;            // the atom the step now playing belongs to, -1 for the deal

typedef struct { EvwSink sink; void *ctx; } RsWalkCtx;

// What a playback does at each step (the deal, then one per action, and the
// goods a bout's end adds: g_rs_bout). The two
// consumers differ ONLY here: the phone walks the events to its own sink, the
// web serializes the same events into the packed frame it already renders.
// Neither re-derives anything - both are evwire_walk, once, from real hooks.
typedef void (*RsStepFn)(const Game *g, int viewer, void *u);

static void rs_step_walk(const Game *g, int viewer, void *u) {
    RsWalkCtx *w = (RsWalkCtx *)u;
    rs_walk(g, viewer, w->sink, w->ctx);
}

static int rs_play(const unsigned char *code, int code_len, int viewer,
                   ReplayHeader *hdr_out, RsStepFn step, void *u) {
    static ReplayAction acts[REPLAY_MAX_ACTIONS];
    Game *gp = &g_rs_game;

    ReplayHeader hdr;
    Card deck[MAX_DECK];
    int n_deck = 0, n_acts = 0;
    int r = replay_deal_v6(code, code_len, &hdr, deck, MAX_DECK, &n_deck,
                           acts, REPLAY_MAX_ACTIONS, &n_acts);
    if (hdr_out && r >= 0) *hdr_out = hdr;
    if (r < 0) return r;

    // The deal and the opening flip are events too - a replay opens with the
    // same deal animation live play does, for free, because it IS the deal.
    void (*saved_hook)(const Game *, int, int) = engine_snap_hook;
    engine_snap_hook = rs_snap_cb;

    RS_STEP_BEGIN(gp);
    g_rs_cur = 0;                       // the deal is nobody's action
    g_rs_atom = -1;
    r = replay_deal_start(gp, &hdr, deck, n_deck);
    if (r < 0) { engine_snap_hook = saved_hook; return r; }
    step(gp, viewer, u);

    for (int i = 0; i < n_acts; i++) {
        g_rs_atom = i;
        g_rs_bout.seat = -1;
        if (acts[i].kind == REPLAY_ATOM_ROUND_END) {
            g_rs_bout.n = replay_bout_goods(gp, g_rs_bout.seats);
            int rest = 0;   // attackers still in whose good was no choice
            for (int s = 0; s < gp->num_players; s++)
                if (s != gp->defender && gp->players[s].status == PLAYER_STATUS_IN
                    && !(gp->good_players_mask & (1u << s))) rest++;
            rest -= g_rs_bout.n;
            const int own = rest == 0 && g_rs_bout.n > 0 ? 1 : 0;
            for (g_rs_bout.said = 0; g_rs_bout.said < g_rs_bout.n - own; g_rs_bout.said++) {
                RS_STEP_BEGIN(gp);
                memset(&g_rs_good, 0, sizeof g_rs_good);
                g_rs_good.kind = REPLAY_ATOM_GOOD;
                g_rs_good.seat = g_rs_bout.seats[g_rs_bout.said];
                g_rs_cur = &g_rs_good;
                handle_good(gp, g_rs_good.seat);
                step(gp, viewer, u);
            }
            if (own) g_rs_bout.seat = g_rs_bout.seats[g_rs_bout.n - 1];
        }
        RS_STEP_BEGIN(gp);
        g_rs_cur = &acts[i];
        replay_action_apply(gp, &acts[i]);
        step(gp, viewer, u);
    }
    g_rs_bout.seat = -1;

    g_rs_cur = 0;
    engine_snap_hook = saved_hook;
    return REPLAY_EOK;
}

/* --------------------------- deal and actions ----------------------------- */
// The playback above, cut in two at its own seam. Everything up to "a Game
// dealt and ready to take the recorded moves" is here, because that is exactly
// what a branching analyser needs and it must not be a second copy: a deck
// rebuilt a second way, or a ROUND_END translated a second way, is a different
// game wearing the same code.

int replay_deal_v6(const unsigned char *code, int code_len, ReplayHeader *hdr_out,
                   Card *deck, int deck_cap, int *n_deck,
                   ReplayAction *acts, int acts_cap, int *n_acts) {
    RsCollect col;
    memset(&col, 0, sizeof col);
    col.acts = acts;
    col.acts_cap = acts_cap;

    ReplayHeader hdr;
    int r = replay_decode_atoms_v6(code, code_len, &hdr, rs_collect, &col);
    if (r < 0) return r;
    if (hdr_out) *hdr_out = hdr;
    if (col.overflow) return -REPLAY_ECAP;

    const int n = hdr.n;
    if (n < 2 || n > MAX_PLAYERS) return -REPLAY_EHEADER;
    // Every seat must have shown a full opening hand, or the deck below is
    // built from a hole and the deal silently shifts.
    if (col.n_dealt_seats != n) return -REPLAY_EINPUT;
    for (int s = 0; s < n; s++)
        if (col.dealt[s] != CARDS_PER_PLAYER) return -REPLAY_EINPUT;

    if (deck_cap < MAX_DECK) return -REPLAY_ECAP;
    int nd = rs_build_deck(&col, n, hdr.trump_id, deck);
    if (nd < 0) return -REPLAY_ECAP;
    if (n_deck) *n_deck = nd;
    if (n_acts) *n_acts = col.n_acts;
    return REPLAY_EOK;
}

int replay_deal_start(Game *g, const ReplayHeader *hdr, const Card *deck, int n_deck) {
    memset(g, 0, sizeof *g);
    g->num_players = (int8_t)hdr->n;
    // The rebuilt game is played under the rules the CODE was cut under, not
    // under this host's default: a replay re-runs the real engine over the
    // rebuilt deal, and a podkidnoy chain applied by a perevodnoy engine would
    // be legal (its moves are a subset) but would render a board offering a
    // transfer no step of it can contain.
    if (!hdr->pass_allowed) g->rules |= GAME_RULE_NO_PASS;

    // A deal with no trump in any hand has no derivable opening seat - the
    // engine rolls for it, and that roll is not in the code. Hand it the seat
    // the code recorded; on every other deal this is not consulted and the
    // check below keeps its teeth.
    game_force_first_attacker(hdr->first_attacker);
    // The fool's penalty (replay.h v8): this code's opener was IMPOSED, so the
    // deal must not derive one. Unconditional, unlike the line above.
    if (hdr->forced_opening) game_open_at_seat(hdr->first_attacker);
    start_game_with_deck(g, deck, n_deck);
    game_force_first_attacker(-1);
    game_open_at_seat(-1);

    // The rebuilt deal must be the one the code describes. first_attacker is
    // the check with teeth: the engine derives it from the lowest trump
    // (determine_lowest_power_index) while the header carries what was
    // recorded, so agreement means the hands really came back.
    //
    // A forced opening would fail that check for an innocent reason, so v8
    // moves the teeth rather than pulling them: the code carries the seat the
    // deal DERIVES, and that is what the rebuilt hands must still produce.
    // Either way one recorded seat is proven against the rebuild.
    if (hdr->forced_opening) {
        if (game_derived_opening() != hdr->derived_opening
            || g->first_attacker != (int8_t)hdr->first_attacker) return -REPLAY_EHEADER;
    } else if (g->first_attacker != (int8_t)hdr->first_attacker) {
        return -REPLAY_EHEADER;
    }
    return REPLAY_EOK;
}

int replay_steps_v6(const unsigned char *code, int code_len, int viewer,
                    ReplayHeader *hdr_out, EvwSink sink, void *ctx) {
    RsWalkCtx w = { sink, ctx };
    return rs_play(code, code_len, viewer, hdr_out, rs_step_walk, &w);
}

/* ------------------------------ packed frames ----------------------------- */
// The web renders live play from evwire FRAMES (one per action, per viewer), so
// a replay hands it the same thing. It cannot be ONE frame for the whole game:
// evwire_serialize backpatches n_events as a u8, so 255 events is the ceiling
// and a 4p game clears that easily. One frame per action is also what live play
// produces, which is the point - same bytes, same decoder, same renderer.
//
// Chunked because the frames of a whole game (each carrying a masked board
// snapshot) outgrow any single wasm IO buffer: the caller asks for actions
// [from, ...) and gets as many WHOLE frames as fit, plus the cursor to resume
// from. Each frame is preceded by a u16 LE length.
typedef struct {
    unsigned char *out;
    int cap, len;
    int from;        // first step index to emit
    int idx;         // step cursor
    int n;           // frames written
    int next;        // first step NOT written
    int err;
} RsFrameCtx;

static void rs_step_frame(const Game *g, int viewer, void *u) {
    RsFrameCtx *f = (RsFrameCtx *)u;
    const int me = f->idx++;
    if (f->err || me < f->from) return;
    if (f->next != me) return;            // already full: stop taking frames

    EvSnap refs[RS_MAX_SNAPS];
    for (int i = 0; i < g_rs_n; i++) {
        refs[i].g = (const Game *)(const void *)g_rs_snaps[i].bytes;
        refs[i].tag = g_rs_tags[i];
        refs[i].aux = g_rs_aux[i];
    }
    if (f->len + 2 > f->cap) return;      // no room for even the length
    int wrote = evwire_serialize(refs, g_rs_n, g->logs, g->num_logs, g,
                                 viewer, -1, 0, f->out + f->len + 2,
                                 f->cap - f->len - 2);
    if (wrote < 0) return;                // would not fit - leave `next` here
    if (wrote > 0xFFFF) { f->err = REPLAY_ECAP; return; }
    f->out[f->len]     = (unsigned char)(wrote & 0xFF);
    f->out[f->len + 1] = (unsigned char)((wrote >> 8) & 0xFF);
    f->len += 2 + wrote;
    f->n++;
    f->next = me + 1;
}

int replay_steps_frames_v6(const unsigned char *code, int code_len, int viewer,
                           int from, ReplayHeader *hdr_out,
                           unsigned char *out, int out_cap,
                           int *n_frames, int *next_step) {
    RsFrameCtx f;
    memset(&f, 0, sizeof f);
    f.out = out;
    f.cap = out_cap;
    f.from = from < 0 ? 0 : from;
    f.next = f.from;
    int r = rs_play(code, code_len, viewer, hdr_out, rs_step_frame, &f);
    if (r < 0) return r;
    if (f.err) return -f.err;
    if (n_frames) *n_frames = f.n;
    // Nothing left to emit: report the cursor as the end of the stream.
    if (next_step) *next_step = f.next;
    return f.len;
}

/* ------------------------------- step index ------------------------------- */
// One record per step saying what it is - see replay_steps.h for the layout and
// for why the web cannot honestly derive this from the frames themselves.

typedef struct {
    unsigned char *out;
    int cap, len, err;
} RsIndexCtx;

// What the step now playing is (g_rs_cur): the index's record.
static ReplayStep rs_step_record(void) {
    // The deal is nobody's action. A ROUND_END is the goods of every attacker
    // left, so it is nobody in particular's, unless it is one attacker's good
    // that was a choice (g_rs_bout.seat).
    const int kind = g_rs_cur ? g_rs_cur->kind : REPLAY_ATOM_DEAL;
    const int seat = !g_rs_cur ? RS_SEAT_NONE
                   : g_rs_cur->kind == REPLAY_ATOM_ROUND_END ? (g_rs_bout.seat >= 0 ? g_rs_bout.seat : RS_SEAT_NONE)
                   : g_rs_cur->seat >= 0 ? g_rs_cur->seat : RS_SEAT_NONE;
    // How many of the step's cards the MOVE named. A pickup takes whatever is
    // on the table and a good names nothing: the act IS the choice, so neither
    // names a card, however many the step moves. Everything else named what it
    // played.
    int named = 0;
    if (g_rs_cur) {
        switch (g_rs_cur->kind) {
            case REPLAY_ATOM_ATTACK:
            case REPLAY_ATOM_COVER:
            case REPLAY_ATOM_PASS: named = g_rs_cur->n_cards; break;
            default: named = 0; break;      // pickup, good, draw, round end
        }
    }
    return (ReplayStep){ (uint8_t)kind, (int8_t)(uint8_t)seat, (uint8_t)named };
}

static void rs_step_index(const Game *g, int viewer, void *u) {
    (void)viewer;
    (void)g;
    RsIndexCtx *x = (RsIndexCtx *)u;
    if (x->err) return;
    if (x->len + RS_INDEX_STRIDE > x->cap) { x->err = REPLAY_ECAP; return; }
    const ReplayStep rec = rs_step_record();
    memcpy(x->out + x->len, &rec, sizeof rec);
    x->len += RS_INDEX_STRIDE;
}

int replay_steps_index_v6(const unsigned char *code, int code_len,
                          ReplayHeader *hdr_out, unsigned char *out, int out_cap) {
    RsIndexCtx x;
    memset(&x, 0, sizeof x);
    x.out = out;
    x.cap = out_cap;
    int r = rs_play(code, code_len, VIEW_SPECTATOR, hdr_out, rs_step_index, &x);
    if (r < 0) return r;
    if (x.err) return -x.err;
    return x.len;
}

/* ------------------------- a step, as a screen plays it -------------------- */

static int rs_move_log_type(int kind);

typedef struct {
    RsIndexCtx    o;
    const double *gaps;
    int           n_gaps, g;      // the gaps, and the next one to spend
    double        at;
    ReplayStep    prev;
    int           prev_battles;   // the table the step before this one left
} RsPlayCtx;

static void rs_step_play(const Game *g, int viewer, void *u) {
    (void)viewer;
    RsPlayCtx *x = (RsPlayCtx *)u;
    if (x->o.err) return;
    if (x->o.len + RS_PLAY_STRIDE > x->o.cap) { x->o.err = REPLAY_ECAP; return; }
    const ReplayStep s = rs_step_record();
    ReplayPlayStep rec;
    memset(&rec, 0, sizeof rec);
    rec.kind = s.kind;
    rec.seat = s.seat;
    rec.named = s.named;
    rec.opens_bout = s.kind == REPLAY_ATOM_ATTACK && x->prev_battles == 0;
    rec.joins = s.kind == REPLAY_ATOM_COVER && g_rs_cur->joins;
    if (rs_move_log_type(s.kind) >= 0) {
        if (x->g < x->n_gaps) x->at += x->gaps[x->g];
        x->g++;
    }
    rec.at = x->at;
    memcpy(x->o.out + x->o.len, &rec, sizeof rec);
    x->o.len += RS_PLAY_STRIDE;
    x->prev = s;
    x->prev_battles = g->num_battles;
}

int replay_steps_play_v6(const unsigned char *code, int code_len,
                         double start_time, const double *gaps, int n_gaps,
                         unsigned char *out, int out_cap) {
    RsPlayCtx x;
    memset(&x, 0, sizeof x);
    x.o.out = out;
    x.o.cap = out_cap;
    x.gaps = gaps;
    x.n_gaps = gaps ? n_gaps : 0;
    x.at = start_time;
    const int r = rs_play(code, code_len, VIEW_SPECTATOR, 0, rs_step_play, &x);
    if (r < 0) return r;
    if (x.o.err) return -x.o.err;
    return x.o.len / RS_PLAY_STRIDE;
}

/* ------------------------------- a code at a glance ------------------------ */

static void rs_count_moves(void *ctx, const ReplayAtom *a) {
    if (rs_move_log_type(a->kind) >= 0) (*(int *)ctx)++;
}

int replay_summary_v6(const unsigned char *code, int code_len, ReplaySummary *out) {
    ReplayHeader hdr;
    int moves = 0;
    const int r = replay_decode_atoms_v6(code, code_len, &hdr, rs_count_moves, &moves);
    if (r < 0) return r;
    if (hdr.n < 2 || hdr.n > MAX_PLAYERS || hdr.num_eliminated < 0 || hdr.num_eliminated > hdr.n) return -REPLAY_EHEADER;
    memset(out, 0, sizeof *out);
    out->version = (uint8_t)hdr.version;
    out->trump = card_of_id(hdr.trump_id);
    out->discard_pile_length = (int16_t)hdr.discard_count;
    out->num_players = (int8_t)hdr.n;
    out->power_suit = (int8_t)(hdr.trump_id / 13);
    out->first_attacker = (int8_t)hdr.first_attacker;
    out->fool = (int8_t)(hdr.fool >= 0 && hdr.fool < hdr.n ? hdr.fool : -1);
    out->num_eliminated = (int8_t)hdr.num_eliminated;
    for (int i = 0; i < hdr.num_eliminated; i++) out->elimination[i] = (int8_t)hdr.elim[i];
    out->moves = (int16_t)moves;
    return REPLAY_EOK;
}

/* ------------------------- a decision, for an analyser --------------------- */

typedef struct {
    unsigned char *out;
    int want;        // the step whose board is written
    int viewer;
    int idx;         // step cursor; the step count once the playback ends
    int len, err;
} RsBoardCtx;

static void rs_step_board(const Game *g, int viewer, void *u) {
    (void)viewer;
    RsBoardCtx *b = (RsBoardCtx *)u;
    if (b->idx++ != b->want) return;
    if (b->viewer >= g->num_players) { b->err = REPLAY_EINPUT; return; }
    b->len = state_put(g, b->viewer, b->out);
}

int replay_steps_board_v6(const unsigned char *code, int code_len, int step, int viewer,
                          unsigned char *out, int out_cap) {
    if (step < 1 || viewer < VIEW_SPECTATOR) return -REPLAY_EINPUT;
    if (out_cap < RS_BOARD_MAX) return -REPLAY_ECAP;
    RsBoardCtx b;
    memset(&b, 0, sizeof b);
    b.out = out;
    b.want = step - 1;
    b.viewer = viewer;
    b.len = -1;
    const int r = rs_play(code, code_len, VIEW_SPECTATOR, 0, rs_step_board, &b);
    if (r < 0) return r;
    if (b.err) return -b.err;
    // The board was written, but `step` itself must be a step the code has.
    if (b.len < 0 || b.idx <= step) return -REPLAY_EINPUT;
    return b.len;
}

// The one log type each move step is recorded as; -1 for a step with none.
static int rs_move_log_type(int kind) {
    switch (kind) {
        case REPLAY_ATOM_ATTACK: return LOG_ATTACK;
        case REPLAY_ATOM_COVER:  return LOG_COVER;
        case REPLAY_ATOM_PASS:   return LOG_PASS;
        case REPLAY_ATOM_PICKUP: return LOG_PICKUP;
        default:                 return -1;
    }
}

typedef struct {
    const unsigned char *rec;   // the decoded records (replay.h DECODE output, past its header)
    int n_logs;
    int at, li;                 // the next record: its byte offset and its index
    int want, idx;              // the step asked about, and the step cursor
    int paired;                 // records before the asked step's own, or -1
    int8_t said[MAX_PLAYERS];   // a bout-end good: the goods said before it
    int n_said;
} RsMemoryCtx;

// Walks the steps and the records side by side: each move step takes the next
// move record, and the asked step is paired only if that record is its move.
static void rs_step_memory(const Game *g, int viewer, void *u) {
    (void)g;
    (void)viewer;
    RsMemoryCtx *m = (RsMemoryCtx *)u;
    const int me = m->idx++;
    if (me > m->want || !g_rs_cur) return;
    // A good at a bout's end: the decoder writes the bout's goods as one run in
    // its own order, and the playback says them in attacker order. Its memory
    // is the log before that run, then the goods said before it in the
    // playback's order, which is what its board shows. The run is left for the
    // steps after it to pass over.
    const bool bout_end = g_rs_cur == &g_rs_good
                       || (g_rs_cur->kind == REPLAY_ATOM_ROUND_END && g_rs_bout.seat >= 0);
    if (bout_end) {
        while (m->li < m->n_logs && m->rec[m->at] != LOG_GOOD && m->rec[m->at] != LOG_ATTACK
               && m->rec[m->at] != LOG_COVER && m->rec[m->at] != LOG_PASS && m->rec[m->at] != LOG_PICKUP) {
            m->at += 4 + 2 * m->rec[m->at + 3];
            m->li++;
        }
        if (me != m->want || m->li >= m->n_logs || m->rec[m->at] != LOG_GOOD) return;
        m->paired = m->li;
        m->n_said = g_rs_bout.said;
        for (int k = 0; k < m->n_said; k++) m->said[k] = g_rs_bout.seats[k];
        return;
    }
    int type = rs_move_log_type(g_rs_cur->kind), seat = g_rs_cur->seat;
    if (g_rs_cur->kind == REPLAY_ATOM_GOOD) type = LOG_GOOD;
    if (type < 0) return;
    while (m->li < m->n_logs && m->rec[m->at] != LOG_ATTACK && m->rec[m->at] != LOG_COVER
           && m->rec[m->at] != LOG_PASS && m->rec[m->at] != LOG_PICKUP
           && !(type == LOG_GOOD && m->rec[m->at] == LOG_GOOD && m->rec[m->at + 1] == (unsigned char)seat)) {
        m->at += 4 + 2 * m->rec[m->at + 3];
        m->li++;
    }
    if (m->li >= m->n_logs) return;
    if (me == m->want && m->rec[m->at] == type
        && m->rec[m->at + 1] == (unsigned char)seat) m->paired = m->li;
    m->at += 4 + 2 * m->rec[m->at + 3];
    m->li++;
}

int replay_steps_memory_v6(const unsigned char *code, int code_len, int step,
                           unsigned char *out, int out_cap) {
    if (step < 1) return -REPLAY_EINPUT;
    int r = replay_decode(code, code_len, out, out_cap);
    if (r < 0) return r;
    if (r < REPLAY_DEC_HDR) return -REPLAY_EINPUT;

    RsMemoryCtx m;
    memset(&m, 0, sizeof m);
    m.rec = out + REPLAY_DEC_HDR;
    m.n_logs = (int)le_get_u32(out + 16);
    m.want = step;
    m.paired = -1;
    r = rs_play(code, code_len, VIEW_SPECTATOR, 0, rs_step_memory, &m);
    if (r < 0) return r;
    if (m.paired < 0) return -REPLAY_EINPUT;

    // The records before the move, moved down over the decode header one at a
    // time (each lands at or before where it was read), each draw's card hidden.
    const int n = m.paired < MAX_LOGS ? m.paired : MAX_LOGS;
    unsigned char *dst = out + 2;
    const unsigned char *src = m.rec;
    for (int i = 0; i < n; i++) {
        const int len = 4 + 2 * src[3];
        for (int k = 0; k < len; k++) dst[k] = src[k];   // forward: dst never passes src
        if (dst[0] == LOG_DRAW)
            for (int k = 0; k < dst[3]; k++) dst[4 + 2 * k] = REPLAY_CARD_HIDDEN;
        dst += len;
        src += len;
    }
    // A bout-end good's earlier goods, written where the run they stand for
    // began: the run holds a record for each of them, so they fit.
    int k = 0;
    for (; k < m.n_said && n + k < MAX_LOGS; k++) {
        dst[0] = LOG_GOOD;
        dst[1] = (unsigned char)m.said[k];
        dst[2] = 0xFF;
        dst[3] = 0;
        dst += 4;
    }
    le_put_u16(out, (uint16_t)(n + k));
    return (int)(dst - out);
}

typedef struct { int atoms, idx, at; } RsAtomCtx;

static void rs_step_atom(const Game *g, int viewer, void *u) {
    (void)g;
    (void)viewer;
    RsAtomCtx *x = (RsAtomCtx *)u;
    if (x->at < 0 && g_rs_atom >= x->atoms) x->at = x->idx;
    x->idx++;
}

int replay_steps_of_atoms_v6(const unsigned char *code, int code_len, int atoms) {
    RsAtomCtx x = { atoms < 0 ? 0 : atoms, 0, -1 };
    const int r = rs_play(code, code_len, VIEW_SPECTATOR, 0, rs_step_atom, &x);
    if (r < 0) return r;
    return x.at >= 0 ? x.at : x.idx;
}

// Total steps a code replays to: the deal, then one per action and the goods a
// bout's end adds. The web sizes
// its scrubber from this before it starts pulling frames.
int replay_steps_count_v6(const unsigned char *code, int code_len,
                          ReplayHeader *hdr_out) {
    RsFrameCtx f;
    memset(&f, 0, sizeof f);
    f.from = 0x7FFFFFFF;   // count only: every step is skipped
    f.next = f.from;
    int r = rs_play(code, code_len, VIEW_SPECTATOR, hdr_out, rs_step_frame, &f);
    if (r < 0) return r;
    return f.idx;
}
