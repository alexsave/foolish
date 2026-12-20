// anim_plan.c - the animation core (see anim_plan.h). Pure data transformation:
// no allocation, no I/O, no rules question. Every function here is the single C
// port of a web behaviour the glitch-fixing hardened, with the iOS re-derivation
// noted where it agrees.

#include "anim_plan.h"
#include <string.h>  // memset, for the frame sample's zero-fill

// ---- small helpers --------------------------------------------------------

// getCardKey parity: a real card's identity, ignoring event fields. Kept local
// (the header inlines anim_card_key for callers).
static int card_id_or_neg(Card c) {
    // A viewer-masked back is {-1,-1}; the "no card" sentinel is {-2,-2}. Neither
    // has a dense id - return -1 so the veil skips it.
    if (c.suit < 0 || c.value < 1 || c.value > 13) return -1;
    return card_to_id(c);
}

// A tiny presence set over card keys (anim_card_key packs suit/value into <256),
// used by the linear scans below. Sequences are short, so a flat bool table is
// both the simplest and the fastest structure.
#define KEYSET_N 256
static void keyset_clear(unsigned char *s) {
    for (int i = 0; i < KEYSET_N; i++) s[i] = 0;
}
static void keyset_add_card(unsigned char *s, Card c) {
    int k = anim_card_key(c);
    if (k >= 0 && k < KEYSET_N) s[k] = 1;
}
static int keyset_has_card(const unsigned char *s, Card c) {
    int k = anim_card_key(c);
    return (k >= 0 && k < KEYSET_N) ? s[k] : 0;
}

// One dense card id as its bit in the u64 sets this file speaks in. Up here
// rather than beside the veil it was written for: the plan's per-step reveal
// set is the same bit, and a helper declared below its first caller does not
// compile.
static uint64_t ap_bit(int id) {
    return (id >= 0 && id < 52) ? ((uint64_t)1 << id) : 0;
}

// ---- timing policy --------------------------------------------------------

int anim_step_duration_ms(int event_type) {
    // AN `out` IS A NOTICE: no cards, no flight, NO TIME. It is the one type
    // that does not pace at ANIMATION_TIME, and the beats section says why -
    // the beat that MOVED something adopts the outs trailing it and collapses
    // those badges with its own card motion, so an out left to spend a step of
    // its own is half a second of a board where nothing happens. iOS reaches
    // the same answer by building no flights for it and returning from
    // playStep immediately (MessageTableView+Sequence.swift).
    if (event_type == ANIM_EVT_OUT) return 0;
    // A DEALT CARD is one card of a deal that goes round the table a card at a
    // time; it flies for ANIM_DEAL_CARD_MS (anim_plan.h says why).
    if (event_type == ANIM_EVT_DEAL) return ANIM_DEAL_CARD_MS;
    // Everything else paces at ANIMATION_TIME; a revert is a client synthesis
    // that flies the same distance and gets the same beat. A magic transition
    // keeps its time deliberately: it carries no card but it IS a message the
    // board shows, and a beat nobody has to watch a card cross still has to
    // last long enough to be read (the same argument ANIM_SURFACE_HOLD_MS makes).
    return ANIM_TIME_MS;
}

// ---- the beat shape: the grouping and the hold, once ----------------------
//
// EXTRACTED SO THE PLAN AND THE BEATS CANNOT DISAGREE. anim_build_beats answers
// the whole beat model; anim_build_plan needs two facts out of it - where each
// beat begins, and which beat rests - to lay its steps out in beats. A second
// copy of the grouping rule inside the plan is exactly the "told two different
// things" anim_plan.h's beats section names, and it would show as a two-card
// cover whose second card flies on its own clock.
//
// TYPES AND SEATS ONLY, which is all either rule needs. The cards decide what a
// beat CARRIES (its placed ids, the outs it adopts, its good mask); they never
// decide where it starts or whether it holds. That is what lets the plan call
// this without the good masks it has no field for.
typedef struct {
    int           n_beats;
    unsigned char first[ANIM_MAX_BEATS];   // each beat's first event index
    unsigned char holds[ANIM_MAX_BEATS];   // 1 => the sequence rests after it
} BeatShape;

static int beat_shape(const int *types, const int *seats, int n, BeatShape *s) {
    if (!s || n < 0) return ANIM_EBADARG;
    // REFUSED, never truncated: half a sequence played as a whole one is worse
    // than none. The cap is ANIM_MAX_STEPS' twin for exactly this reason.
    if (n > ANIM_MAX_BEATS) return ANIM_ECAP;
    if (n > 0 && (!types || !seats)) return ANIM_EBADARG;
    s->n_beats = 0;

    // Grouping. ONLY consecutive covers by one seat merge: an attack or a pass
    // already carries every card of its move in one event, deals and refills are
    // per seat, and a bout's closing discard/refill are the cover's consequences
    // rather than part of the same movement - they keep their own beats, which is
    // what makes the counts settle in the right order. Consecutive, so a bout
    // boundary splits a run: the discard between two covers ends it.
    for (int i = 0; i < n; i++) {
        const int g = s->n_beats;
        if (g > 0 && types[i] == ANIM_EVT_COVER
            && types[s->first[g - 1]] == ANIM_EVT_COVER
            && seats[s->first[g - 1]] == seats[i]) continue;   // merged into g-1
        s->first[g] = (unsigned char)i;
        s->holds[g] = 0;
        s->n_beats++;
    }

    // The hold: a COVER whose bout end follows. Not merely the next beat -
    // a bout that ends because the defender's last card went down puts their
    // OUT (and, at the end of a game, a magic transition) between the cover
    // and the trash, and those are notices, so they neither separate the
    // cover from its consequence nor earn a hold of their own. Anything that
    // DOES move a card ends the scan: a refill or a pickup after a cover
    // means the table did not close on it, and holding there would stall a
    // sequence that is still going somewhere.
    for (int g = 0; g < s->n_beats; g++) {
        if (types[s->first[g]] != ANIM_EVT_COVER) continue;
        for (int j = g + 1; j < s->n_beats; j++) {
            const int t = types[s->first[j]];
            if (t == ANIM_EVT_DISCARD || t == ANIM_EVT_CARDS_TO_TRASH) { s->holds[g] = 1; break; }
            if (t == ANIM_EVT_OUT || t == ANIM_EVT_MAGIC_TRANSITION
                || t == ANIM_EVT_FLIPPED) continue;
            break;
        }
    }
    return s->n_beats;
}

// One beat's span, from the shape: [first[g], end).
static int beat_end(const BeatShape *s, int g, int n_events) {
    return (g + 1 < s->n_beats) ? (int)s->first[g + 1] : n_events;
}

// ---- the clock: a stream laid out in beats, once -------------------------
//
// Consecutive covers by one seat open together, a beat of pure notices takes no
// time, and a bout-ending cover pushes what follows out by ANIM_BOUT_END_HOLD_MS.
// A host sampling anim_plan_at per frame then needs no scheduler of its own -
// the rest comes out of the sampler, which is the whole reason it is here rather
// than in a setTimeout on the other side of the boundary.
//
// ONE LAYOUT FOR TWO QUESTIONS. anim_build_plan asks it for every step's start
// and duration; anim_stream_ms asks it only how long the whole stream plays
// (the server's bot wait, bot_drive.h bot_wait_ms). `steps` NULL is the second
// question. Returns the stream's wall time - the last beat's opening plus its
// flight, so neither the trailing gap nor a trailing hold counts (see the note
// at the end of anim_build_plan) - or a negative ANIM_E*.
static int beat_clock(const int *types, const int *seats, const unsigned char *brisk, int n,
                      AnimPlanStep *steps) {
    BeatShape shape;
    const int nb = beat_shape(types, seats, n, &shape);
    if (nb < 0) return nb;

    int open = 0;   // when the next beat opens, from the sequence's start
    int total = 0;  // when the last beat so far lands
    for (int g = 0; g < nb; g++) {
        const int first = (int)shape.first[g];
        const int end = beat_end(&shape, g, n);
        // ONE duration for the whole beat: its cards fly together, so they
        // land together. The longest of them is the beat's: ANIM_DEAL_CARD_MS
        // for a dealt card, ANIM_TIME_MS for anything else that moves, and 0
        // for a beat of notices (anim_step_duration_ms).
        int dur = 0;
        for (int i = first; i < end; i++) {
            const int d = anim_step_duration_ms(types[i]);
            if (d > dur) dur = d;
        }
        int hold = shape.holds[g] ? ANIM_BOUT_END_HOLD_MS : 0;
        // One tempo a beat, its first step's.
        if (brisk && brisk[first]) { dur = ANIM_BRISK(dur); hold = ANIM_BRISK(hold); }
        for (int i = first; steps && i < end; i++) {
            AnimPlanStep *st = &steps[i];
            st->start_ms = open;
            st->duration_ms = dur;
            st->beat_first = first;
            st->beat_n = end - first;
            st->hold_ms = hold;
        }
        total = open + dur;
        // A beat that took no time waits no gap either - a notice rides the
        // landing of the beat that caused it rather than opening a slot of
        // its own. Then the rest, which is already the next beat's start.
        if (dur > 0) open += dur + ANIM_GAP_MS;
        open += hold;
    }
    return total;
}

int anim_stream_ms(const int *types, const int *seats, int n, int brisk) {
    if (n < 0 || (n > 0 && (!types || !seats))) return ANIM_EBADARG;
    if (n > ANIM_MAX_STEPS) return ANIM_ECAP;
    unsigned char each[ANIM_MAX_STEPS];
    memset(each, brisk ? 1 : 0, (size_t)n);
    return beat_clock(types, seats, each, n, 0);
}

// ---- sound cues -----------------------------------------------------------
//
// WHAT EACH STEP SOUNDS LIKE, read off the plan's own steps once the clock is
// on them (anim_plan.h, the sound cues section). Everything here reads a
// step's type, its card count, its place in its beat and the steps BEFORE it -
// never a step after it - which is what lets a host append to a run in flight
// and find every cue it already scheduled exactly where it was.

_Static_assert(ANIM_MAX_STEPS <= 256 && ANIM_SOUND_MAX_HITS <= 255 && ANIM_N_CUES <= 256,
               "an AnimCue's step, its hits and its kind are one byte each");

// At most two a step, so ANIM_MAX_CUES cannot be passed; the guard is for the
// reader, and so a third cue added to some step one day is dropped rather than
// written past the array.
static void cue_push(AnimPlan *p, int kind, int step, int at_ms, int hits, int n_cards) {
    if (p->n_cues >= ANIM_MAX_CUES) return;
    AnimCue *c = &p->cues[p->n_cues++];
    c->at_ms = at_ms;
    c->kind = (uint8_t)kind;
    c->step = (uint8_t)step;
    c->hits = (uint8_t)hits;
    c->n_cards = (uint8_t)(n_cards > 255 ? 255 : n_cards);
    c->undoes = ANIM_CUE_NONE;
}

// WHICH MOVE A REVERT UNDOES, as the cue that move made (AnimCue.undoes).
// Cards going back to the TABLE were taken off it: a pickup, and the direction
// says so on its own. Cards going home to a hand were laid, and the stream says
// how: the nearest step before the revert that laid one of them was a cover or
// it was not. With no such step in the stream a card laid is all that is known.
static int revert_undoes(const AnimPlanEvent *events, int i) {
    const AnimPlanEvent *rv = &events[i];
    if (rv->to == ANIM_LOC_TABLE) return ANIM_CUE_PICKUP;
    for (int j = i - 1; j >= 0; j--) {
        const AnimPlanEvent *ev = &events[j];
        if (ev->type != ANIM_EVT_COVER && ev->type != ANIM_EVT_ATTACK_PASS) continue;
        if (ev->mask_cards || rv->mask_cards || !ev->cards || !rv->cards) continue;
        for (int a = 0; a < rv->n_cards; a++)
            for (int b = 0; b < ev->n_cards; b++)
                if (rv->cards[a].suit == ev->cards[b].suit && rv->cards[a].value == ev->cards[b].value)
                    return ev->type == ANIM_EVT_COVER ? ANIM_CUE_COVER : ANIM_CUE_PLACE;
    }
    return ANIM_CUE_PLACE;
}

// A STRIKE A CARD, for the sounds that are struck that way: `n` cards whose
// beat has already struck `before` times. THE ONE PLACE the two numbers of the
// spread are applied - the strikes of a beat start where the last ones left
// off, ANIM_SOUND_STAGGER_MS apart, and a beat never strikes more than
// ANIM_SOUND_MAX_HITS times, so cards past that are in the cue's n_cards and
// are not heard one by one.
static void cue_strikes(AnimPlan *p, int kind, int step, int at_ms, int before, int n) {
    const int room = ANIM_SOUND_MAX_HITS - before;
    if (n < 1 || room < 1) return;
    cue_push(p, kind, step, at_ms + before * ANIM_SOUND_STAGGER_MS, n < room ? n : room, n);
}

// Does a step of this type move a card at all? The gate on "the move that put
// a seat out": the same two lists anim_build_beats reads for ANIM_BEAT_MOVED
// (is_placement and moves_cards, below), asked of a type because a plan holds
// no card identities to ask of.
static int is_placement(int type);
static int moves_cards(int type);

// WHEN A SEAT'S OUT IS STRUCK: AS THE SEAT RELEASES ITS FINAL HAND (Alex), which is when its
// last card sets off, not when it lands. An OUT notice exists only for a seat that really is out
// (a seat that is refilled never gets one: it is dealt cards, or the deck is not dealt to it), so
// the sound is struck the instant the seat's own last move opens: the nearest step before the
// notice that this seat made and that took a card out of its hand.
//
// A notice with no such step (a stream that leads with one, or whose last move is not in the
// stream) rides the nearest step before it that moved a card, as it did: its landing is when the
// badge has collapsed, a short lag on so it trails the cards' own strikes. NOT the out's own
// start_ms, which looks like the same number and is not: an out behind a bout-ending cover opens
// after the cover's HOLD, a second and a half after the badge went. And with nothing in front of
// it at all it is struck where it stands.
static int out_cue_ms(const AnimPlanStep *steps, const AnimPlanEvent *events, int i) {
    for (int k = i - 1; k >= 0 && events; k--) {
        if (steps[k].type == ANIM_EVT_OUT || events[k].seat != events[i].seat) continue;
        if (is_placement(steps[k].type) || steps[k].type == ANIM_EVT_COVER) return steps[k].start_ms;
    }
    int j = i - 1;
    while (j >= 0 && steps[j].type == ANIM_EVT_OUT) j--;
    if (j >= 0 && (is_placement(steps[j].type) || moves_cards(steps[j].type)))
        return steps[j].start_ms + steps[j].duration_ms + ANIM_SOUND_OUT_LAG_MS;
    return steps[i].start_ms;
}

static void build_cues(AnimPlan *p, const AnimPlanEvent *events) {
    p->n_cues = 0;
    for (int i = 0; i < p->n_steps; i++) {
        const AnimPlanStep *st = &p->steps[i];
        const int n = st->n_cards;
        const int land = st->start_ms + st->duration_ms;
        switch (st->type) {
            case ANIM_EVT_DEAL:
            case ANIM_EVT_REFILL:
                // Heard at the stock, a card at a time. A refill's cards fly
                // as one flight and still leave the pile one after another.
                // ...a refill is ONE pack (a seat's whole draw leaves together) and sounds once,
                // as it lands does; each card of the opening deal is a step of its own.
                if (st->type == ANIM_EVT_REFILL) { if (n > 0) cue_push(p, ANIM_CUE_DEAL, i, st->start_ms, 1, n); }
                else cue_strikes(p, ANIM_CUE_DEAL, i, st->start_ms, 0, n);
                // ...and land at the seat: a dealt card a strike each, as PLACE does, but a REFILL is
                // a seat's whole draw landing together and sounds ONCE (Alex: not "brrrrt", the
                // card landing on the cloth a bunch of times, for every card of it).
                if (st->type == ANIM_EVT_REFILL) { if (n > 0) cue_push(p, ANIM_CUE_DEAL_LAND, i, land, 1, n); }
                else cue_strikes(p, ANIM_CUE_DEAL_LAND, i, land, 0, n);
                break;
            case ANIM_EVT_FLIPPED:
                // Turned off the stock as it leaves, face up as it lands.
                if (n > 0) {
                    cue_push(p, ANIM_CUE_TURN, i, st->start_ms, 1, n);
                    cue_push(p, ANIM_CUE_FLIP, i, land, 1, n);
                }
                break;
            case ANIM_EVT_ATTACK_PASS:
            case ANIM_EVT_COVER: {
                if (n <= 0) break;
                // ONE LIFT A BEAT: a defender covering two attacks takes both
                // cards out of the hand in one gesture. It counts the cards of
                // the step that opens the beat, never the beat's, so a cover
                // appended to a beat in flight does not rewrite it.
                if (i == st->beat_first) cue_push(p, ANIM_CUE_LIFT, i, st->start_ms, 1, n);
                // THE LANDING IS STRUCK ONCE A CARD, spread from the landing
                // on, and the spread runs across the whole BEAT: the second
                // cover of a two-cover move is the beat's second strike, not a
                // second first one in the same sample.
                int before = 0;
                for (int k = st->beat_first; k < i; k++) before += p->steps[k].n_cards;
                cue_strikes(p, st->type == ANIM_EVT_COVER ? ANIM_CUE_COVER : ANIM_CUE_PLACE, i,
                            land, before, n);
                // A TRANSFER lands like an attack and is then slid on to the
                // next defender: one slide a step, from its landing.
                if (st->type == ANIM_EVT_ATTACK_PASS && events[i].passed)
                    cue_push(p, ANIM_CUE_PASS, i, land, 1, n);
                break;
            }
            case ANIM_EVT_PICKUP:
                // The table lifted as the flight opens, and the cards slid into
                // the hand as they land.
                if (n > 0) {
                    cue_push(p, ANIM_CUE_PICKUP, i, st->start_ms, 1, n);
                    cue_push(p, ANIM_CUE_INTO_HAND, i, land, 1, n);
                }
                break;
            case ANIM_EVT_DISCARD:
            case ANIM_EVT_CARDS_TO_TRASH:
                if (n > 0) {
                    cue_push(p, ANIM_CUE_SWEEP, i, st->start_ms, 1, n);
                    cue_push(p, ANIM_CUE_PILE, i, land, 1, n);
                }
                break;
            case ANIM_EVT_OUT:
                cue_push(p, ANIM_CUE_OUT, i, out_cue_ms(p->steps, events, i), 1, 0);
                break;
            case ANIM_EVT_REVERT:
                // Heard as it sets off, like the move it undoes heard backwards.
                if (n > 0 && p->n_cues < ANIM_MAX_CUES) {
                    cue_push(p, ANIM_CUE_REVERT, i, st->start_ms, 1, n);
                    p->cues[p->n_cues - 1].undoes = (uint8_t)revert_undoes(events, i);
                }
                break;
            default:
                // A magic transition and a defender move carry no card. What
                // they mean to the marks is anim_role_cue's to sound.
                break;
        }
    }
}

// ---- plan building --------------------------------------------------------

// The per-event count delta, POSITIVE direction (forward in time):
//   deal/refill  deck -= n, acting hand += n   (deck -> a hand)
//   discard/trash  discard += n                (table -> the pile)
//   pickup       acting hand += n              (table -> a hand)
//   attack/cover/defender_move  acting hand -= n   (a hand -> the table)
//   flipped/magic_transition/out  no count change - the flipped (trump) card
//     stays in the deck badge (web: "cards bound for the flipped slot ... don't
//     affect the badge total"), and a transition/out moves no card.
static void apply_forward(const AnimPlanEvent *ev, AnimCounts *c) {
    const int n = ev->n_cards;
    const int s = ev->seat;
    switch (ev->type) {
        case ANIM_EVT_DEAL:
        case ANIM_EVT_REFILL:
            c->deck -= n;
            if (s >= 0 && s < c->n_players) c->hand[s] += n;
            break;
        case ANIM_EVT_DISCARD:
        case ANIM_EVT_CARDS_TO_TRASH:
            c->discard += n;
            break;
        case ANIM_EVT_PICKUP:
            if (s >= 0 && s < c->n_players) c->hand[s] += n;
            break;
        case ANIM_EVT_ATTACK_PASS:
        case ANIM_EVT_COVER:
        case ANIM_EVT_DEFENDER_MOVE:
            if (s >= 0 && s < c->n_players) c->hand[s] -= n;
            break;
        default:
            break;   // flipped, magic_transition, out, revert
    }
}

// The undo (negative direction): the exact inverse of apply_forward. Applied to
// ONE event (the first) in the normal path - see anim_build_plan.
static void apply_undo(const AnimPlanEvent *ev, AnimCounts *c) {
    const int n = ev->n_cards;
    const int s = ev->seat;
    switch (ev->type) {
        case ANIM_EVT_DEAL:
        case ANIM_EVT_REFILL:
            c->deck += n;
            if (s >= 0 && s < c->n_players) c->hand[s] -= n;
            break;
        case ANIM_EVT_DISCARD:
        case ANIM_EVT_CARDS_TO_TRASH:
            c->discard -= n;
            break;
        case ANIM_EVT_PICKUP:
            if (s >= 0 && s < c->n_players) c->hand[s] -= n;
            break;
        case ANIM_EVT_ATTACK_PASS:
        case ANIM_EVT_COVER:
        case ANIM_EVT_DEFENDER_MOVE:
            if (s >= 0 && s < c->n_players) c->hand[s] += n;
            break;
        default:
            break;
    }
}
// NOTHING ABOVE TOUCHES `flipped`, and that is the rule rather than an
// omission. This runs on exactly one event - the first - and a stream never
// leads with the refill that deals the trump out, so the anchor board's trump
// is already the pre-stream trump. See anim_plan.h.

// Adopt a step's own board, when it carries one.
static void adopt_counts(const AnimPlanEvent *ev, AnimCounts *c) {
    c->deck = ev->deck;
    c->discard = ev->discard;
    // …AND THE FLIPPED TRUMP, which is half of what the well draws. Adopted,
    // never undone - anim_plan.h says why, and apply_undo says it again where
    // the temptation to undo it would be.
    c->flipped = ev->flipped;
    for (int s = 0; s < c->n_players; s++) c->hand[s] = ev->hand[s];
}

static int carries_counts(const AnimPlanEvent *ev) {
    return ev->has_counts && ev->hand != 0;
}

int anim_build_plan(const AnimPlanEvent *events, int n_events, int n_players,
                    int final_deck, int final_discard, Card final_flipped,
                    const int *final_hand, AnimPlan *out) {
    // A lobby of one is a table (anim_plan.h), so the floor is one seat.
    if (!out || !final_hand || n_players < 1 || n_players > MAX_PLAYERS) return ANIM_EBADARG;
    if (n_events < 0) return ANIM_EBADARG;
    if (n_events > ANIM_MAX_STEPS) return ANIM_ECAP;
    if (n_events > 0 && !events) return ANIM_EBADARG;

    out->n_steps = n_events;
    out->total_ms = 0;
    out->n_veil = 0;
    out->n_cues = 0;

    // The freeze. ONE undo off the first event's own board, because a refill
    // hands out cards the deck count never held (the flipped trump) and undoing
    // every event would put them all back - see anim_plan.h. The n-undo walk
    // back from the final board survives only for a stream carrying no boards.
    AnimCounts cur;
    cur.n_players = n_players;
    if (n_events > 0 && carries_counts(&events[0])) {
        adopt_counts(&events[0], &cur);
        apply_undo(&events[0], &cur);
    } else {
        cur.deck = final_deck;
        cur.discard = final_discard;
        // The trump is the final board's, unwound by nothing: this branch has
        // no board to anchor on, and an undo cannot tell whether a deal took
        // the card from under the deck (see anim_plan.h). It reads the deck one
        // card high in the same case for the same reason; the packed evwire
        // never reaches here.
        cur.flipped = final_flipped;
        for (int s = 0; s < n_players; s++) cur.hand[s] = final_hand[s];
        for (int i = n_events - 1; i >= 0; i--) apply_undo(&events[i], &cur);
    }
    out->pre = cur;   // cur is now the pre-sequence board

    // …AND THE ROW, which for eleven rounds `pre` silently left out. Same
    // question, same anchor, one rule (anim_pre_stream_table): a stream that
    // sweeps gets the table it is about to take, one that ADDS gets the row
    // with its placement taken back off. Without this the three scalars froze
    // and the battle row did not, and a replayed pass opened half a slot to the
    // side and stayed there - see AnimCounts.
    //
    // THE ADAPTER IS ON THE STACK AND CARRIES NO CARDS BUT THE SWEEP'S. The
    // pre-table rule reads `cards` on exactly one event (the sweep it is
    // checking a candidate board against) and nothing but `type`/`battles` on
    // the rest, so only that one is converted to dense ids. ~2.5 KB of frame on
    // wasm32; the alternative was static scratch, and msg.wasm's linear memory
    // is pinned to the page.
    {
        // ZEROED WHOLE, not up to n_events. Only the first n_events entries
        // are ever read, but the array crosses into anim_pre_stream_table as
        // one object and gcc says so (-Wmaybe-uninitialized); an array a rule
        // walks should not have an undefined tail for anyone to be right about.
        AnimPreEvent pre_evs[ANIM_MAX_STEPS] = {0};
        unsigned char sweep_ids[ANIM_MAX_CARDS];
        int n_sweep_ids = 0, sweep_at = -1;
        for (int i = 0; i < n_events; i++) {
            const int t = events[i].type;
            if (sweep_at < 0 && (t == ANIM_EVT_PICKUP || t == ANIM_EVT_DISCARD
                                 || t == ANIM_EVT_CARDS_TO_TRASH)) sweep_at = i;
        }
        for (int i = 0; i < n_events; i++) {
            const AnimPlanEvent *ev = &events[i];
            pre_evs[i].type = ev->type;
            pre_evs[i].n_battles = (ev->n_battles > 0 && ev->battles)
                                   ? ev->n_battles : ANIM_NO_BOARD;
            pre_evs[i].battles = ev->battles;
            pre_evs[i].n_cards = 0;
            pre_evs[i].cards = 0;
        }
        // The one event whose cards are read: the sweep, or - for an addition -
        // the first event, whose placement is what gets undone. A masked step
        // names nothing and stays empty, which is what makes the rule fall back
        // to the prior board instead of inventing a row.
        const int carries = sweep_at >= 0 ? sweep_at : 0;
        if (n_events > 0 && !events[carries].mask_cards
            && events[carries].cards && events[carries].n_cards > 0) {
            for (int k = 0; k < events[carries].n_cards
                            && n_sweep_ids < ANIM_MAX_CARDS; k++) {
                const int id = card_id_or_neg(events[carries].cards[k]);
                if (id >= 0) sweep_ids[n_sweep_ids++] = (unsigned char)id;
            }
            // All or nothing: a partially named sweep would fail the
            // exact-account test as if the board were wrong.
            if (n_sweep_ids == events[carries].n_cards) {
                pre_evs[carries].n_cards = n_sweep_ids;
                pre_evs[carries].cards = sweep_ids;
            }
        }
        // NO PRIOR BOARD, deliberately. The pre-table rule offers one as a
        // fallback for its other caller, which has it; a plan keeps the single
        // anchor its count-freeze keeps - the first event's own board, one undo
        // back - and takes a widened signature and a prior board on the wire
        // for a case no real stream reaches (a masked placement, or a step
        // carrying no board, which the packed evwire never emits). When it
        // cannot answer it says so, and the caller paints the live row exactly
        // as it did before this existed.
        AnimPreTable row;
        const int rc = anim_pre_stream_table(pre_evs, n_events, ANIM_NO_BOARD, 0, &row);
        if (rc < 0) { out->pre.n_battles = 0; out->pre.paired = 0; }
        else {
            out->pre.n_battles = row.n_battles;
            out->pre.paired = row.paired;
            for (int i = 0; i < 2 * row.n_battles; i++) out->pre.battles[i] = row.battles[i];
        }
    }

    // …AND THE CLOCK, laid out in BEATS rather than in steps (beat_clock, the
    // one layout anim_stream_ms answers from too). The grouping is the beats'
    // own (beat_shape, the one the beats entry uses), so the plan and
    // anim_build_beats cannot name different boundaries.
    //
    // ARRAYS ZEROED WHOLE for the same reason pre_evs above is: only the first
    // n_events entries are read, but they cross into beat_shape as one object
    // and an array a rule walks should not have an undefined tail. ~1 KB of
    // frame on wasm32, against the ~2.5 KB the row adapter already spends.
    int clock_ms;
    {
        int types[ANIM_MAX_STEPS] = {0}, seats[ANIM_MAX_STEPS] = {0};
        unsigned char brisk[ANIM_MAX_STEPS] = {0};
        for (int i = 0; i < n_events; i++) {
            types[i] = events[i].type;
            seats[i] = events[i].seat;
            brisk[i] = events[i].brisk ? 1 : 0;
        }
        clock_ms = beat_clock(types, seats, brisk, n_events, out->steps);
        if (clock_ms < 0) return clock_ms;
    }

    // Forward walk from the freeze -> each step's post counts + veil. The
    // timing is already on the steps, laid out beat by beat above.
    unsigned char veil_seen[KEYSET_N];   // dense-id presence, dedups the veil
    keyset_clear(veil_seen);
    for (int i = 0; i < n_events; i++) {
        const AnimPlanEvent *ev = &events[i];
        // The trump lying in its slot as this step opens: the board before it.
        const Card trump_before = cur.flipped;
        // A step's post counts ARE its own board; the delta only carries the
        // walk forward across a step that has none.
        if (carries_counts(ev)) adopt_counts(ev, &cur);
        else                    apply_forward(ev, &cur);

        AnimPlanStep *st = &out->steps[i];
        // THE TRUMP THIS STEP DEALS OUT: a draw whose board before it had a
        // trump and whose own board does not. Read off the BOARDS, never the
        // cards - a masked viewer's cards are backs, and the trump lay face up
        // for everyone. Only a step carrying its own board can say so: a
        // boardless step's trump is carried forward unchanged (apply_forward
        // never touches it), so such a step never reads as taking it.
        const int deals_trump = (ev->type == ANIM_EVT_REFILL || ev->type == ANIM_EVT_DEAL)
            && ev->n_cards > 0
            && !card_is_none(trump_before) && card_is_none(cur.flipped);
        st->trump_out = deals_trump ? trump_before : CARD_NONE;
        st->trump_from = deals_trump ? ANIM_LOC_FLIPPED : ANIM_LOC_NONE;
        st->type = ev->type;
        st->seat = ev->seat;
        st->from = ev->from;
        st->to = ev->to;
        st->n_cards = ev->n_cards;
        st->deck = cur.deck;
        st->discard = cur.discard;
        for (int s = 0; s < n_players; s++) st->hand[s] = cur.hand[s];

        // in-flight-from-deck (web inFlightFromDeck / inFlightToFlipped): a step
        // whose cards leave the deck drops the deck badge NOW; the flipped subset
        // does not count against the badge. A trump the step deals out never
        // lay in the pile, so it is not one of the cards that left it.
        if (ev->from == ANIM_LOC_DECK && ev->n_cards > 0) {
            st->in_flight_from_deck = ev->n_cards - (deals_trump ? 1 : 0);
            st->in_flight_to_flipped = (ev->to == ANIM_LOC_FLIPPED) ? ev->n_cards : 0;
        } else {
            st->in_flight_from_deck = 0;
            st->in_flight_to_flipped = 0;
        }

        // Veil: a real card landing in a hand or on the table is in transit until
        // this step; hide it so it flies rather than popping in. Masked backs and
        // cards headed to the discard pile (no rendered identity) are not veiled.
        //
        // The bit goes on THIS step's `reveals` in the same pass, off the same
        // dedup: the step that first veils a card is the step that lifts it, so
        // a second walk could only ever disagree.
        st->reveals = 0;
        if ((ev->to == ANIM_LOC_HAND || ev->to == ANIM_LOC_TABLE) && !ev->mask_cards
            && ev->cards && ev->n_cards > 0) {
            for (int k = 0; k < ev->n_cards; k++) {
                int id = card_id_or_neg(ev->cards[k]);
                if (id < 0 || id >= KEYSET_N || veil_seen[id]) continue;
                if (out->n_veil >= ANIM_MAX_VEIL) return ANIM_ECAP;
                veil_seen[id] = 1;
                out->veil_ids[out->n_veil++] = (unsigned char)id;
                st->reveals |= ap_bit(id);
            }
        }
    }
    // Wall time: beat_clock's answer, the last step's start + its duration (the trailing gap is dead air
    // the queue does not wait on, and a trailing HOLD is too - a hold exists to
    // let the table be read before the sweep, and a stream with nothing after
    // the cover has no sweep to hold against. anim_build_beats only ever sets
    // ANIM_BEAT_HOLDS when a discard or a trash follows, so the last beat of a
    // plan cannot be the one holding; this is the belt to that braces).
    out->total_ms = clock_ms;
    // …AND WHAT IT SOUNDS LIKE, last, because a cue is read off a step's clock
    // and its card count and both are on the steps only now.
    build_cues(out, events);
    return ANIM_EOK;
}

// The plan asked as one struct (anim_plan.h AnimPlanAsk). Every borrow points
// INTO the ask - its cards, its hand, its row - so the only thing built here is
// the array of events that carry those pointers.
//
// THAT ARRAY IS ON THE STACK, 7,168 B on wasm32, and not static scratch. With
// anim_build_plan's own frames under it a full 128-event stream peaks at
// 11,056 B of shadow stack (measured by canary on bots.wasm and web.wasm),
// below the 14.3 KiB the cover enumeration already costs their 22 KiB stack
// (c/Makefile WASM_BOT_LDFLAGS), and a static would be the same bytes held for
// the life of every module instead of for one call.
int anim_plan_ask(const AnimPlanAsk *ask, AnimPlan *out) {
    if (!ask) return ANIM_EBADARG;
    if (ask->n_events > ANIM_MAX_STEPS) return ANIM_ECAP;
    AnimPlanEvent events[ANIM_MAX_STEPS];
    for (int i = 0; i < ask->n_events; i++) {
        const AnimPlanAskEvent *a = &ask->events[i];
        AnimPlanEvent *ev = &events[i];
        if (a->n_cards > ANIM_ASK_MAX_CARDS || a->n_row > ANIM_ASK_MAX_ROW) return ANIM_ECAP;
        ev->type = a->type;
        ev->seat = a->seat;
        ev->from = a->from;
        ev->to = a->to;
        ev->cards = a->n_cards ? a->cards : 0;
        ev->n_cards = a->n_cards;
        ev->mask_cards = a->mask_cards ? 1 : 0;
        ev->passed = a->passed ? 1 : 0;
        ev->brisk = a->brisk ? 1 : 0;
        // `has_counts` is the whole gate, here as in anim_build_plan: a step
        // without it has counts in its struct all the same - whatever the last
        // stream left there - and nothing reads them. The hand is NULL for such
        // a step because that is what AnimPlanEvent says it is.
        ev->has_counts = a->has_counts ? 1 : 0;
        ev->deck = a->deck;
        ev->discard = a->discard;
        ev->flipped = a->flipped;
        ev->hand = a->has_counts ? a->hand : 0;
        if (a->n_row % 2) return ANIM_EBADARG;
        ev->n_battles = a->n_row ? a->n_row / 2 : ANIM_NO_BOARD;
        ev->battles = a->n_row ? a->row : 0;
    }
    return anim_build_plan(events, ask->n_events, ask->n_players,
                           ask->final_deck, ask->final_discard, ask->final_flipped,
                           ask->final_hand, out);
}

// ---- the plan, re-asked ---------------------------------------------------
//
// ONE PASS OVER THE STEPS, and no state kept between calls. A frame is a pure
// function of (plan, now_ms), which is the whole property that lets a host
// re-ask instead of cancelling a timer chain: two calls with the same clock
// cannot disagree, and a call with a later clock needs nothing the earlier one
// left behind.
//
// A STEP HAS LANDED AT start_ms + duration_ms, inclusive. The instant of the
// landing belongs to the landed board and not to the flight, because that is
// what the web's setTimeout callback did - it committed the board and cleared
// the flight in one commit - and a frame that still drew the flight there
// would show the card twice, on the board it landed on and in the air.
int anim_plan_at(const AnimPlan *plan, int now_ms, AnimFrame *out) {
    if (!plan || !out || now_ms < 0) return ANIM_EBADARG;
    if (plan->n_steps < 0 || plan->n_steps > ANIM_MAX_STEPS) return ANIM_EBADARG;

    const int n = plan->n_steps;
    // The badges open on the FREEZE and walk forward one landing at a time,
    // which is the same board anim_build_plan already put in `pre`. Nothing is
    // re-derived here; the plan is read.
    out->n_players = plan->pre.n_players;
    out->deck = plan->pre.deck;
    out->discard = plan->pre.discard;
    out->flipped = plan->pre.flipped;
    for (int s = 0; s < MAX_PLAYERS; s++)
        out->hand[s] = (s < plan->pre.n_players) ? plan->pre.hand[s] : 0;

    out->step = ANIM_STEP_NONE;
    out->elapsed_ms = 0;
    out->in_flight_from_deck = 0;
    out->in_flight_to_flipped = 0;
    out->landed = 0;
    out->next_ms = ANIM_NEVER;
    out->veiled = 0;
    out->trump_flight = CARD_NONE;

    for (int i = 0; i < n; i++) {
        const AnimPlanStep *st = &plan->steps[i];
        const int land = st->start_ms + st->duration_ms;
        if (now_ms >= land) {
            // Landed: its own board is what shows, and its veil is lifted. A
            // trump it dealt out is in a hand now, not in its slot.
            out->landed = i + 1;
            if (!card_is_none(st->trump_out)) out->flipped = CARD_NONE;
            out->deck = st->deck;
            out->discard = st->discard;
            for (int s = 0; s < plan->pre.n_players && s < MAX_PLAYERS; s++)
                out->hand[s] = st->hand[s];
            continue;
        }
        // The first step that has not landed decides the rest of the answer:
        // it is either in flight or still ahead of us, and either way nothing
        // after it can be playing (the steps are laid out in order).
        out->veiled |= st->reveals;
        if (out->next_ms == ANIM_NEVER) {
            if (now_ms >= st->start_ms) {
                out->step = i;
                out->elapsed_ms = now_ms - st->start_ms;
                out->in_flight_from_deck = st->in_flight_from_deck;
                out->in_flight_to_flipped = st->in_flight_to_flipped;
                // A trump this step deals leaves its slot as the flight opens
                // and is drawn in the air, and only there, until it lands.
                if (!card_is_none(st->trump_out)) {
                    out->flipped = CARD_NONE;
                    out->trump_flight = st->trump_out;
                }
                out->next_ms = land;          // the landing is the next change
            } else {
                out->next_ms = st->start_ms;  // we are in the gap before it
            }
        }
    }
    // A HAND DROPS AS ITS CARDS LEAVE, not as they land (Alex: a seat was heard going out while its
    // last card was still in the air, and its hand still showed it). Every step of the sequence that
    // is in the air now and puts a card down from a hand (an attack, a transfer, a cover) takes its
    // cards off its seat's badge from the moment its flight opens - a beat of two covers is two such
    // steps, opened together. The landing's board then says the same number.
    for (int i = 0; i < n; i++) {
        const AnimPlanStep *st = &plan->steps[i];
        if (now_ms < st->start_ms || now_ms >= st->start_ms + st->duration_ms) continue;
        if (!anim_badge_drops_as_cards_leave(st->type)) continue;
        if (st->seat < 0 || st->seat >= plan->pre.n_players || st->seat >= MAX_PLAYERS) continue;
        out->hand[st->seat] -= st->n_cards;
        if (out->hand[st->seat] < 0) out->hand[st->seat] = 0;
    }
    // THE TRUMP IS THE FREEZE'S UNTIL THE STEP THAT DEALS IT OUT OPENS, which
    // is the rule the owner stated at 1.1(55): it lies in its slot while every
    // step before that one plays. From that step's opening it is in the air
    // (`trump_flight`), and from its landing it is in a hand; either way the
    // slot is empty. The plan knows which step that is because anim_build_plan
    // reads it off the boards either side of the step (AnimPlanStep.trump_out),
    // never off the event, which names a draw as deck -> hand.
    out->done = (out->landed >= n) ? 1 : 0;
    return ANIM_EOK;
}

// ---- beats ----------------------------------------------------------------

// The three types that put a card DOWN on the table. Not "the acting seat's
// hand shrank": a pickup shrinks the table, a discard the table too, and the
// cards a beat placed are what a later sweep is drawn from.
static int is_placement(int type) {
    return type == ANIM_EVT_ATTACK_PASS
        || type == ANIM_EVT_DEFENDER_MOVE
        || type == ANIM_EVT_COVER;
}

// The identities one event puts on the table, as dense-id bits. A masked back
// names nothing, which is why this can be empty for a non-empty event.
static uint64_t placed_of(const AnimBeatEvent *ev) {
    if (!is_placement(ev->type) || ev->mask_cards || !ev->cards) return 0;
    uint64_t ids = 0;
    for (int k = 0; k < ev->n_cards; k++) {
        const int id = card_id_or_neg(ev->cards[k]);
        if (id >= 0 && id < 52) ids |= (uint64_t)1 << id;
    }
    return ids;
}

// A beat that moved a card at all - the gate on adopting the out notices that
// follow it. Wider than "placed": taking the table, sweeping it to the pile and
// dealing all move cards and all can put a seat out.
static int moves_cards(int type) {
    switch (type) {
        case ANIM_EVT_PICKUP:
        case ANIM_EVT_DISCARD:
        case ANIM_EVT_CARDS_TO_TRASH:
        case ANIM_EVT_REFILL:
        case ANIM_EVT_DEAL:
            return 1;
        default:
            return 0;
    }
}

int anim_badge_drops_as_cards_leave(int type) {
    return type == ANIM_EVT_ATTACK_PASS || type == ANIM_EVT_COVER;
}

// A notice: no cards, no flight, no time of its own.
static int is_out_only(const AnimBeat *b, const AnimBeatEvent *events) {
    for (int k = 0; k < b->n_events; k++)
        if (events[b->first + k].type != ANIM_EVT_OUT) return 0;
    return 1;
}

int anim_build_beats(const AnimBeatEvent *events, int n_events, AnimBeats *out) {
    if (!out || n_events < 0) return ANIM_EBADARG;
    if (n_events > 0 && !events) return ANIM_EBADARG;
    if (n_events > ANIM_MAX_BEATS) return ANIM_ECAP;

    out->n_beats = 0;
    out->placed_ids = 0;
    out->first_good_mask = n_events > 0 ? events[0].good_mask : ANIM_NO_MASK;

    // Grouping and the hold, from the ONE rule (beat_shape). anim_build_plan
    // reads the same answer to lay its clock out; a second copy here is how the
    // two would come to name different boundaries.
    {
        int types[ANIM_MAX_BEATS] = {0}, seats[ANIM_MAX_BEATS] = {0};
        for (int i = 0; i < n_events; i++) {
            types[i] = events[i].type;
            seats[i] = events[i].seat;
        }
        BeatShape shape;
        const int nb = beat_shape(types, seats, n_events, &shape);
        if (nb < 0) return nb;
        out->n_beats = nb;
        for (int g = 0; g < nb; g++) {
            AnimBeat *b = &out->beats[g];
            b->first = (int)shape.first[g];
            b->n_events = beat_end(&shape, g, n_events) - b->first;
            b->type = events[b->first].type;
            b->seat = events[b->first].seat;
            b->flags = shape.holds[g] ? ANIM_BEAT_HOLDS : 0;
            b->outs_mask = 0;
            b->attack_pass_seats = 0;
            b->placed_ids = 0;
            b->good_mask = ANIM_NO_MASK;
        }
    }

    // Per-beat facts that read only the beat's own events.
    for (int g = 0; g < out->n_beats; g++) {
        AnimBeat *b = &out->beats[g];
        for (int k = 0; k < b->n_events; k++) {
            const AnimBeatEvent *ev = &events[b->first + k];
            b->placed_ids |= placed_of(ev);
            if (ev->type == ANIM_EVT_OUT && ev->seat >= 0 && ev->seat < 32)
                b->outs_mask |= 1u << ev->seat;
            if (ev->type == ANIM_EVT_ATTACK_PASS && ev->seat >= 0 && ev->seat < 32)
                b->attack_pass_seats |= 1u << ev->seat;
            if (moves_cards(ev->type)) b->flags |= ANIM_BEAT_MOVED;
        }
        // The board the beat settles to is its LAST event's: the intermediate
        // boards inside one move are boards nobody was ever shown.
        b->good_mask = events[b->first + b->n_events - 1].good_mask;
        if (b->placed_ids) b->flags |= ANIM_BEAT_PLACED | ANIM_BEAT_MOVED;
        if (anim_badge_drops_as_cards_leave(b->type)) b->flags |= ANIM_BEAT_DROPS;
        out->placed_ids |= b->placed_ids;
    }

    // The outs a beat adopts. Looks FORWARD, so it runs once the beats above
    // exist. (The hold is the shape's, above - it is the half anim_build_plan
    // needs too, and it reads nothing but types.)
    //
    // Only a beat that actually moved something may adopt what follows it - an
    // out belongs to the move that caused it, never to one two beats later -
    // and the lookahead stops at the first beat that is not purely notices.
    for (int g = 0; g < out->n_beats; g++) {
        AnimBeat *b = &out->beats[g];
        if (!(b->flags & ANIM_BEAT_MOVED)) continue;
        for (int j = g + 1; j < out->n_beats; j++) {
            if (!is_out_only(&out->beats[j], events)) break;
            b->outs_mask |= out->beats[j].outs_mask;
        }
    }
    return out->n_beats;
}

// ---- the role beat --------------------------------------------------------

int anim_goods_opening(AnimRoles shown, int first_good_mask, AnimRoles *out) {
    if (!out || first_good_mask == ANIM_NO_MASK) return 0;
    // ADDED goods only. A good being set is somebody's move and belongs in front
    // of the consequences it caused; one being cleared is the consequence of an
    // attack that reopened the bout and belongs at the back with the rest.
    const int added = first_good_mask & ~shown.good_mask;
    if (!added) return 0;
    out->defender = shown.defender;
    out->first_attacker = shown.first_attacker;
    out->good_mask = shown.good_mask | added;
    return 1;
}

int anim_goods_cleared(AnimRoles shown, int step_good_mask, AnimRoles *out) {
    if (!out || step_good_mask == ANIM_NO_MASK) return 0;
    const int removed = shown.good_mask & ~step_good_mask;
    if (!removed) return 0;
    out->defender = shown.defender;
    out->first_attacker = shown.first_attacker;
    out->good_mask = shown.good_mask & ~removed;
    return 1;
}

int anim_pass_hand_off(AnimRoles shown, unsigned attack_pass_seats,
                       int final_defender, AnimRoles *out) {
    if (!out || final_defender == shown.defender) return 0;
    if (shown.defender < 0 || shown.defender >= 32) return 0;
    if (!(attack_pass_seats & (1u << shown.defender))) return 0;
    // The lead moves only when the transfer lands on it, to the passer (a board
    // never shows a defender leading). Taking the final board's lead instead
    // would let a stream that ALSO ended a bout hand the sword over early.
    out->defender = final_defender;
    out->first_attacker = final_defender == shown.first_attacker ? shown.defender : shown.first_attacker;
    out->good_mask = shown.good_mask;
    return 1;
}

// A mark that TRAVELLED: it was on a seat and is on another one now. A mark
// appearing where there was none (the opening, once the trump has turned) or
// going away altogether (the table reset for a rematch) went nowhere.
static int mark_moved(int from, int to) {
    return from >= 0 && to >= 0 && from != to;
}

int anim_role_cue(AnimRoles shown, AnimRoles next) {
    // A mark that travels is the one sound of that turn of the marks, whatever
    // else turned with it.
    if (mark_moved(shown.defender, next.defender)
        || mark_moved(shown.first_attacker, next.first_attacker))
        return ANIM_CUE_HAND_OFF;
    if (shown.good_mask == ANIM_NO_MASK || next.good_mask == ANIM_NO_MASK) return ANIM_CUE_NONE;
    // ADDED goods only, the same reading anim_goods_opening makes: a good that
    // is taken away went with the throw-in that cleared it, and that card is
    // already making a sound.
    return (next.good_mask & ~shown.good_mask) ? ANIM_CUE_GOOD : ANIM_CUE_NONE;
}

// cos(2 pi num / den), num in [0, den), without libm: the modules that link
// this carry none. Folded onto [0, pi/2] and summed to x^14, which is within
// 1e-9 there - far finer than the gain is rounded to.
static double cos_turn(int num, int den) {
    double x = 6.283185307179586 * num / den;               // [0, 2 pi)
    if (x > 3.141592653589793) x = 6.283185307179586 - x;   // cos is even about pi
    double sign = 1;
    if (x > 1.5707963267948966) { x = 3.141592653589793 - x; sign = -1; }
    const double x2 = x * x;
    double term = 1, sum = 1;
    for (int k = 1; k <= 7; k++) { term *= -x2 / ((2 * k - 1) * (2 * k)); sum += term; }
    return sign * sum;
}

int anim_seat_gain_pm(int viewer, int seat, int n_seats) {
    if (viewer < 0 || seat < 0 || n_seats < 2 || viewer >= n_seats || seat >= n_seats || seat == viewer)
        return 1000;
    // The geometry of deal_game.py: the viewer's head at (R, 0, H); a seat k
    // round the table lands its cards at (R - IN)(cos t, sin t), t = 2 pi k / n.
    const double R = 0.5, IN = 0.15, H = 0.40, r = R - IN;
    const double own2 = IN * IN + H * H;
    const double c = cos_turn((seat - viewer + n_seats) % n_seats, n_seats);
    const double d2 = r * r - 2 * R * r * c + R * R + H * H;
    // 1000 x sqrt(own2 / d2): the ratio of the distances, rounded.
    const double q = own2 / d2;
    double g = q < 1 ? q : 1;                               // a Newton square root, no libm
    for (int i = 0; i < 30; i++) g = 0.5 * (g + q / g);
    return (int)(1000 * g + 0.5);
}

#define CUE(k) ((uint32_t)1 << (k))

uint32_t anim_cues_next(const AnimCueAsk *q) {
    if (!q) return ANIM_CUES_ALL;
    if (q->status == GAME_STATUS_WAITING)
        return CUE(ANIM_CUE_DEAL) | CUE(ANIM_CUE_DEAL_LAND) | CUE(ANIM_CUE_TURN) | CUE(ANIM_CUE_FLIP);
    if (q->status == GAME_STATUS_GAME_OVER) return 0;
    if (q->status != GAME_STATUS_PLAYING) return ANIM_CUES_ALL;

    uint32_t m = CUE(ANIM_CUE_LIFT) | CUE(ANIM_CUE_PLACE) | CUE(ANIM_CUE_PASS);
    const int seated = q->my_seat >= 0;   // only a seat can be the fool
    const int stock = (q->deck > 0 ? q->deck : 0) + (q->has_flipped ? 1 : 0);
    const int on_table = q->n_battles > 0;
    // The trump is turned as the opening deal ends, so a stock with no trump
    // under it is a deal still going round.
    if (q->deck > 0 && !q->has_flipped)
        m |= CUE(ANIM_CUE_DEAL) | CUE(ANIM_CUE_DEAL_LAND) | CUE(ANIM_CUE_TURN) | CUE(ANIM_CUE_FLIP);
    if (q->n_battles > q->n_covered) m |= CUE(ANIM_CUE_COVER) | CUE(ANIM_CUE_PICKUP) | CUE(ANIM_CUE_INTO_HAND);
    if (on_table) {
        m |= CUE(ANIM_CUE_SWEEP) | CUE(ANIM_CUE_PILE) | CUE(ANIM_CUE_GOOD) | CUE(ANIM_CUE_HAND_OFF);
        if (stock > 0) m |= CUE(ANIM_CUE_DEAL) | CUE(ANIM_CUE_DEAL_LAND);
    }
    // A seat goes out when its hand is empty and there is nothing left to
    // draw. That is now, with the stock already gone, or at the end of a bout
    // whose refills (six a seat at the very most) could take all of it.
    if (stock == 0 || (on_table && stock <= 6 * (int)q->n_players)) {
        m |= CUE(ANIM_CUE_OUT) | CUE(ANIM_CUE_FINISH);
        if (seated) m |= CUE(ANIM_CUE_FOOL);
    }
    return m;
}

// ---- the pre-bout table ---------------------------------------------------

// Does this board name EXACTLY the cards the sweep takes? Multiplicity does not
// come into it: a table holds 52 distinct cards at most, so a presence set over
// dense ids answers it, and the two counts settle "exactly" against "at least".
#define PRE_IDS 52
static int table_accounts_for(const unsigned char *bat, int n_bat,
                              const unsigned char *cards, int n_cards) {
    unsigned char seen[PRE_IDS];
    int n = 0;
    for (int i = 0; i < PRE_IDS; i++) seen[i] = 0;
    for (int i = 0; i < n_bat; i++) {
        for (int h = 0; h < 2; h++) {
            const unsigned char c = bat[2 * i + h];
            if (c >= PRE_IDS) continue;          // an uncovered half names nothing
            if (!seen[c]) { seen[c] = 1; n++; }
        }
    }
    if (n != n_cards) return 0;
    for (int i = 0; i < n_cards; i++) {
        if (cards[i] >= PRE_IDS || !seen[cards[i]]) return 0;
    }
    return 1;
}

static int pre_take_board(AnimPreTable *out, const unsigned char *bat, int n_bat) {
    if (n_bat > ANIM_MAX_PRE_BATTLES) return ANIM_ECAP;
    for (int i = 0; i < 2 * n_bat; i++) out->battles[i] = bat[i];
    out->n_battles = n_bat;
    out->paired = 1;
    return n_bat;
}

int anim_pre_bout_table(const AnimPreEvent *events, int n_events,
                        int n_prior, const unsigned char *prior,
                        AnimPreTable *out) {
    if (!out) return ANIM_EBADARG;
    out->n_battles = 0;
    out->paired = 0;
    if (n_events < 0 || (n_events > 0 && !events)) return ANIM_EBADARG;
    if (n_prior > 0 && !prior) return ANIM_EBADARG;

    // The step that takes the table away. The FIRST one: a stream can carry a
    // pickup and the trash of the next bout, and it is the first sweep the
    // board is about to play.
    int bi = -1;
    for (int i = 0; i < n_events && bi < 0; i++) {
        const int t = events[i].type;
        if (t == ANIM_EVT_PICKUP || t == ANIM_EVT_DISCARD || t == ANIM_EVT_CARDS_TO_TRASH) bi = i;
    }
    if (bi < 0) return 0;
    const AnimPreEvent *sweep = &events[bi];
    if (sweep->n_cards < 0 || (sweep->n_cards > 0 && !sweep->cards)) return ANIM_EBADARG;
    const int is_pickup = sweep->type == ANIM_EVT_PICKUP;

    // Back from the sweep to the last board that still had cards on it. That is
    // the table about to be taken. A clean defence is grouped from its last
    // cover, whose board still shows the whole covered table; the trash step's
    // own board is already empty.
    for (int i = bi; i >= 0; i--) {
        const AnimPreEvent *e = &events[i];
        if (e->n_battles <= 0) continue;
        if (!e->battles) return ANIM_EBADARG;
        // A pickup names its cards, so a candidate can be CHECKED rather than
        // trusted; stop at the first board that fails, since anything older
        // describes an even earlier moment.
        if (is_pickup && !table_accounts_for(e->battles, e->n_battles,
                                             sweep->cards, sweep->n_cards)) break;
        return pre_take_board(out, e->battles, e->n_battles);
    }

    // Only a pickup gets this far: a discard's table is always on some step of
    // its own stream (the cover that closed the bout), and a discard names the
    // pile rather than the table, so there is nothing to check a guess against.
    if (!is_pickup) return 0;

    // The board the whole stream OPENED on, under the same exact-account test -
    // for the single-action pickup turn, which carries no earlier step at all.
    if (n_prior > 0 && table_accounts_for(prior, n_prior, sweep->cards, sweep->n_cards))
        return pre_take_board(out, prior, n_prior);

    // The flat reading: one uncovered cell per picked-up card. The right SET of
    // cards every time and the wrong SHAPE about half the time, so it is
    // reported as unpaired and a caller may refuse it.
    if (sweep->n_cards > ANIM_MAX_PRE_BATTLES) return ANIM_ECAP;
    for (int i = 0; i < sweep->n_cards; i++) {
        if (sweep->cards[i] >= PRE_IDS) return ANIM_EBADARG;
        out->battles[2 * i] = sweep->cards[i];
        out->battles[2 * i + 1] = ANIM_TABLE_NONE;
    }
    out->n_battles = sweep->n_cards;
    out->paired = 0;
    return out->n_battles;
}

// ---- the row a stream opens on --------------------------------------------

// Is this card id on the row, and where? -1 for "not on it". Both halves are
// searched: a cover is found in the second.
static int pre_find(const unsigned char *bat, int n_bat, unsigned char id, int *out_half) {
    for (int i = 0; i < n_bat; i++) {
        for (int h = 0; h < 2; h++) {
            if (bat[2 * i + h] == id) { if (out_half) *out_half = h; return i; }
        }
    }
    return -1;
}

// UNDO ONE PLACEMENT off the board it produced.
//
// The exact inverse of what the kernel did, per type, and nothing weaker: an
// attack or a pass APPENDED a battle per card, a cover FILLED IN the second
// half of one, and each is reversible from the cards the event names. It
// refuses rather than guesses - a card the event names that is not on the row
// it supposedly produced is not a placement this rule understands, and a row
// invented for the grid is worse than none (the caller falls back to the prior
// board, and failing that paints the live row exactly as it did before).
//
// Returns the battle count, or -1 for "cannot".
static int pre_undo_placement(AnimPreTable *out, const AnimPreEvent *e) {
    if (e->n_battles <= 0 || !e->battles) return -1;
    if (e->n_battles > ANIM_MAX_PRE_BATTLES) return -1;
    // A masked step names nothing, so there is nothing to take back off.
    if (e->n_cards <= 0 || !e->cards) return -1;

    unsigned char bat[2 * ANIM_MAX_PRE_BATTLES];
    int n = e->n_battles;
    for (int i = 0; i < 2 * n; i++) bat[i] = e->battles[i];

    switch (e->type) {
        case ANIM_EVT_ATTACK_PASS:
        case ANIM_EVT_DEFENDER_MOVE: {
            // Each card came down as a battle of its own. Drop it - and only
            // an UNCOVERED one: an attack cannot be laid and covered inside a
            // single event, so a covered cell naming this card is some older
            // battle and this is not the board the event produced.
            for (int k = 0; k < e->n_cards; k++) {
                const unsigned char id = e->cards[k];
                if (id >= PRE_IDS) return -1;
                const int at = pre_find(bat, n, id, 0);
                // ONE TEST, not two. "Its cell is bare" already answers "it is
                // not somebody's cover": a card sitting in a cover half IS that
                // half, and a card is on a table once. A second `half == 0`
                // beside this was unkillable - no input could tell the two
                // spellings apart - and unkillable code is not defence in
                // depth, it is a second rule nobody is checking.
                if (at < 0 || bat[2 * at + 1] != ANIM_TABLE_NONE) return -1;
                for (int i = at; i < n - 1; i++) {
                    bat[2 * i]     = bat[2 * i + 2];
                    bat[2 * i + 1] = bat[2 * i + 3];
                }
                n--;
            }
            break;
        }
        case ANIM_EVT_COVER: {
            // Each card filled the second half of an existing battle. Empty it.
            for (int k = 0; k < e->n_cards; k++) {
                const unsigned char id = e->cards[k];
                if (id >= PRE_IDS) return -1;
                int half = -1;
                const int at = pre_find(bat, n, id, &half);
                if (at < 0 || half != 1) return -1;
                bat[2 * at + 1] = ANIM_TABLE_NONE;
            }
            break;
        }
        default:
            return -1;   // nothing else puts a card on the row
    }
    return pre_take_board(out, bat, n);
}

int anim_pre_stream_table(const AnimPreEvent *events, int n_events,
                          int n_prior, const unsigned char *prior,
                          AnimPreTable *out) {
    // A SWEEP STREAM IS ANSWERED BY THE SWEEP RULE, verbatim - including its
    // argument checks, its `paired` flag and its flat pickup fallback. This is
    // a generalisation of that function and not a second reading of the same
    // stream; two readings is how a grid ends up animating cards between two
    // shapes of the same table.
    const int rc = anim_pre_bout_table(events, n_events, n_prior, prior, out);
    if (rc != 0) return rc;          // a sweep stream, or an argument error
    if (n_events <= 0) return 0;

    // AN ADDITION. The row before the stream is the row before its FIRST event,
    // which is one undo off that event's own board - the same anchor, and for
    // the same reason, as the count-freeze in anim_build_plan.
    const int undone = pre_undo_placement(out, &events[0]);
    if (undone >= 0) return undone;

    // …or the board the stream opened on, for a caller that has one. Reached by
    // a masked placement and by a step carrying no board of its own.
    if (n_prior > 0) return pre_take_board(out, prior, n_prior);

    out->n_battles = 0;
    out->paired = 0;
    return 0;
}

// ---- optimistic policy ----------------------------------------------------

uint64_t anim_event_key(int type, Card card, int from, int to, int seat) {
    // Pack the five discriminators createCardEventString serialises. Bytes, not
    // bit-fields, so the layout is obvious and two keys compare with a single
    // integer ==. suit/value are masked to a byte (a real card is in range; a
    // sentinel would still pack distinctly and never collide with a real one).
    uint64_t k = 0;
    k |= (uint64_t)(type & 0xff);
    k |= (uint64_t)(from & 0xff) << 8;
    k |= (uint64_t)(to   & 0xff) << 16;
    k |= (uint64_t)(seat & 0xff) << 24;
    k |= (uint64_t)((unsigned)(card.suit)  & 0xff) << 32;
    k |= (uint64_t)((unsigned)(card.value) & 0xff) << 40;
    return k;
}

int anim_should_drop_stale(int has_last, int last_version,
                           int has_incoming, int incoming_version) {
    // A replay sequence carries no version (has_incoming == 0) and is never gated.
    if (!has_incoming) return 0;
    if (!has_last) return 0;
    return incoming_version <= last_version ? 1 : 0;
}

int anim_stale_optimistic_on_table(const Card *opt_cards, int n_opt,
                                   const Card *table_cards, int n_table,
                                   const Card *named_cards, int n_named,
                                   int *out_release, int cap) {
    if (n_opt < 0 || n_table < 0 || n_named < 0) return ANIM_EBADARG;
    if (n_opt > 0 && !opt_cards) return ANIM_EBADARG;
    if (n_opt > 0 && !out_release) return ANIM_EBADARG;

    unsigned char on_table[KEYSET_N];
    unsigned char named[KEYSET_N];
    keyset_clear(on_table);
    keyset_clear(named);
    for (int i = 0; i < n_table; i++) keyset_add_card(on_table, table_cards[i]);
    for (int i = 0; i < n_named; i++) keyset_add_card(named, named_cards[i]);

    int n = 0;
    for (int i = 0; i < n_opt; i++) {
        // On the authoritative table AND not named by this broadcast -> release.
        if (keyset_has_card(on_table, opt_cards[i]) && !keyset_has_card(named, opt_cards[i])) {
            if (n >= cap) return ANIM_ECAP;
            out_release[n++] = i;
        }
    }
    return n;
}

// A card as an ask struct's caller meant it, which is how the wire's card byte
// read it before these questions were structs: the hidden card stays hidden,
// and anything else is clamped onto the deck. The suit needs no ceiling - its
// field cannot exceed 3 (card.h pins that) - so only its floor is checked.
static Card ask_card(Card c) {
    if (card_is_hidden(c)) return c;
    Card r;
    r.suit = (int8_t)(c.suit < 0 ? 0 : c.suit);
    r.value = (int8_t)(c.value < 1 ? 1 : c.value > ACE_VALUE ? ACE_VALUE : c.value);
    return r;
}

int anim_stale_optimistic_ask(const AnimStaleAsk *q, AnimStaleRelease *out) {
    if (!out) return ANIM_EBADARG;
    out->n = 0;
    if (!q) return ANIM_EBADARG;
    if (q->n_opt > ANIM_MAX_CARDS || q->n_table > ANIM_MAX_TABLE_INPUT
        || q->n_named > ANIM_MAX_TABLE_INPUT) return ANIM_ECAP;
    Card opt[ANIM_MAX_CARDS], table[ANIM_MAX_TABLE_INPUT], named[ANIM_MAX_TABLE_INPUT];
    for (int i = 0; i < q->n_opt; i++)   opt[i]   = ask_card(q->opt[i]);
    for (int i = 0; i < q->n_table; i++) table[i] = ask_card(q->table[i]);
    for (int i = 0; i < q->n_named; i++) named[i] = ask_card(q->named[i]);
    int rel[ANIM_MAX_CARDS];
    const int n = anim_stale_optimistic_on_table(opt, q->n_opt, table, q->n_table,
                                                 named, q->n_named, rel, ANIM_MAX_CARDS);
    if (n < 0) return n;
    for (int i = 0; i < n; i++) out->release[i] = (uint8_t)rel[i];
    out->n = (uint8_t)n;
    return n;
}

static uint64_t conflict_bit(int id) {
    return (id >= 0 && id < 52) ? ((uint64_t)1 << id) : 0;
}

// THE TRANSPORT (anim_plan.h). Session-scoped, set once at initialization,
// deliberately unset until somebody says - see anim_conflict_verdict for the
// one question that reads it.
static int g_anim_transport = ANIM_TRANSPORT_UNSET;

int anim_set_transport(int transport) {
    if (transport != ANIM_TRANSPORT_UNSET && transport != ANIM_TRANSPORT_CHAIN
        && transport != ANIM_TRANSPORT_SERVER) return ANIM_EBADARG;
    g_anim_transport = transport;
    return ANIM_EOK;
}

int anim_transport(void) { return g_anim_transport; }

// THE SERVER'S EXTRA QUESTION. Asked only where the shared tests could not
// account for the card: could this card still be accepted, so that a red flight
// now would be undone by its own broadcast a moment later?
//
// Order matters. A sweep that took the table is evidence against anything it
// did not name, cover or not; and the capacity rule after that is an ATTACK
// rule (game.c handle_attack DEFENDER_CAPACITY), so a legal in-flight attack
// keeps total attacks <= the defender's hand and never false-reverts.
static int server_may_still_accept(const AnimServerHope *h) {
    if (h->table_cleared) return 0;
    if (h->is_cover)      return 1;
    if (h->pending_attacks <= 0) return 1;
    return h->final_uncovered + h->pending_attacks <= h->defender_hand;
}

int anim_resolve_unconfirmed_attack_covers(const AnimPending *pending, int n_pending,
                                           const Card *server_table, int n_server_table,
                                           const AnimEvent *events, int n_events,
                                           const AnimFinalState *fin,
                                           AnimResolve *out) {
    if (!out || !fin) return ANIM_EBADARG;
    if (n_pending < 0 || n_pending > ANIM_MAX_CARDS) return ANIM_EBADARG;
    if (n_pending > 0 && !pending) return ANIM_EBADARG;
    if (n_server_table < 0 || (n_server_table > 0 && !server_table)) return ANIM_EBADARG;
    if (n_events < 0 || (n_events > 0 && !events)) return ANIM_EBADARG;
    out->n_revert = out->n_merge = out->n_clear = 0;
    if (n_pending == 0) return ANIM_EOK;

    // THE SAME FACTS AN ARRIVING CHAIN BUILDS, said in the server's words. What
    // the stream MOVES is the sweep: a pickup or trash names the cards it
    // carries off, and those are exactly the ones a revert would fly home out
    // of somebody else's hand. What it VOUCHES for is the authoritative table.
    AnimConflictFacts f;
    f.incoming_moved = f.table_at_open = f.my_hand_at_open = 0;
    int table_cleared = 0;
    int moved[ANIM_MAX_CARD_POOL];
    const int n_moved = anim_conflict_sweep(events, n_events, moved,
                                            (int)(sizeof moved / sizeof moved[0]),
                                            &table_cleared);
    if (n_moved < 0) return n_moved;
    for (int i = 0; i < n_moved; i++) f.incoming_moved |= conflict_bit(moved[i]);
    for (int i = 0; i < n_server_table; i++)
        f.table_at_open |= conflict_bit(card_to_id(server_table[i]));

    // The capacity scalars. A broadcast that shows SOME of my pending cards is
    // judged card by card from here - the ones it shows are standing and the
    // ones it does not still have to answer for themselves. The rule this
    // replaces short-circuited the whole set on the first accepted card; no
    // caller can produce that shape (AnimationContext only asks when NONE is
    // accepted) and per-card is the question actually being asked.
    AnimServerHope hope;
    hope.table_cleared = table_cleared;
    hope.pending_attacks = 0;
    hope.defender_hand = 0;
    hope.final_uncovered = fin->final_uncovered_attacks;
    if (fin->defender >= 0 && fin->defender < fin->n_players
        && fin->n_players <= MAX_PLAYERS) {
        hope.defender_hand = fin->hand_length[fin->defender];
    }
    for (int i = 0; i < n_pending; i++) {
        const int id = card_to_id(pending[i].card);
        // One of my own plays always has an identity; a card with none is a
        // caller mistake, not a masked back that could be kept.
        if (id < 0 || id >= 52) return ANIM_EBADARG;
        if (!pending[i].is_cover) hope.pending_attacks++;
    }

    for (int i = 0; i < n_pending; i++) {
        const int id = card_to_id(pending[i].card);
        hope.is_cover = pending[i].is_cover;
        const int v = anim_conflict_verdict(id, ANIM_DEST_TABLE, &f, &hope);
        if (v < 0) return v;
        if (v == ANIM_CONFLICT_CLEAR)       out->clear[out->n_clear++] = i;
        else if (v == ANIM_CONFLICT_REVERT) out->revert[out->n_revert++] = i;
        // A KEEP the server table already shows needs no merging into a state
        // that has it - that is the per-event dedup's card, and putting it in
        // `merge` would make its own confirming event look un-optimistic and
        // animate it a second time.
        else if (!(f.table_at_open & conflict_bit(id))) out->merge[out->n_merge++] = i;
    }
    return ANIM_EOK;
}

// ---- the conflict model ---------------------------------------------------
// See anim_plan.h. The three sets are u64 bitsets over dense card ids, so every
// membership test here is one shift and one and.


// The sweep, from the arriving stream's own events. See anim_plan.h: the
// "pickup or trash" test is the rule that sets table_cleared, so it is written
// once here and both doors onto the conflict model come through it. It used to
// be inline in anim_resolve_unconfirmed_attack_covers, which meant the web's
// wasm entry re-derived it in TypeScript.
int anim_conflict_sweep(const AnimEvent *events, int n_events,
                        int *moved_out, int cap, int *table_cleared_out) {
    if (n_events < 0 || (n_events > 0 && !events)) return ANIM_EBADARG;
    if (cap < 0 || (cap > 0 && !moved_out)) return ANIM_EBADARG;
    int cleared = 0, n = 0;
    for (int e = 0; e < n_events; e++) {
        if (events[e].type != ANIM_EVT_PICKUP && events[e].type != ANIM_EVT_CARDS_TO_TRASH)
            continue;
        // The sweep happened even if it named no card this viewer can see.
        cleared = 1;
        if (!events[e].cards) continue;
        // A masked back names nothing, so it cannot make anything CLEAR.
        if (events[e].mask_cards) continue;
        for (int k = 0; k < events[e].n_cards; k++) {
            const int id = card_to_id(events[e].cards[k]);
            if (id < 0 || id >= 52) continue;
            if (n >= cap) return ANIM_ECAP;
            moved_out[n++] = id;
        }
    }
    if (table_cleared_out) *table_cleared_out = cleared;
    return n;
}

int anim_conflict_facts(const int *moved_ids, int n_moved,
                        const unsigned char *open_table, int n_open_battles,
                        const unsigned char *my_hand_ids, int n_my_hand,
                        AnimConflictFacts *out) {
    if (!out) return ANIM_EBADARG;
    if (n_moved < 0 || n_open_battles < 0 || n_my_hand < 0) return ANIM_EBADARG;
    if (n_moved > 0 && !moved_ids) return ANIM_EBADARG;
    if (n_open_battles > 0 && !open_table) return ANIM_EBADARG;
    if (n_my_hand > 0 && !my_hand_ids) return ANIM_EBADARG;
    out->incoming_moved = out->table_at_open = out->my_hand_at_open = 0;

    for (int i = 0; i < n_moved; i++) out->incoming_moved |= conflict_bit(moved_ids[i]);
    // Both sides of a battle STAND: a covered attack and the cover that covers
    // it are each at their post spot, and dropping the cover would false-revert
    // a standing one.
    for (int i = 0; i < n_open_battles; i++) {
        out->table_at_open |= conflict_bit(open_table[2 * i]);
        const unsigned char cover = open_table[2 * i + 1];
        if (cover != ANIM_TABLE_NONE) out->table_at_open |= conflict_bit(cover);
    }
    for (int i = 0; i < n_my_hand; i++) out->my_hand_at_open |= conflict_bit(my_hand_ids[i]);
    return ANIM_EOK;
}

int anim_conflict_verdict(int card_id, int dest, const AnimConflictFacts *facts,
                          const AnimServerHope *hope) {
    if (!facts) return ANIM_EBADARG;
    // A masked back names nothing and landed into a badge - there is no view to
    // fly home, so the newest sequence's count freeze owns it from here.
    if (card_id == ANIM_CARD_NONE) return ANIM_CONFLICT_KEEP;
    if (card_id < 0 || card_id >= 52) return ANIM_EBADARG;
    if (dest != ANIM_DEST_POOL && dest != ANIM_DEST_TABLE && dest != ANIM_DEST_MY_HAND)
        return ANIM_EBADARG;
    const uint64_t bit = conflict_bit(card_id);
    // CLEAR FIRST. A card the incoming stream moves may also stand on its
    // opening table (a pickup's do by definition); the replay taking it off IS
    // the animation, and a red flight first is the flicker.
    if (facts->incoming_moved & bit) return ANIM_CONFLICT_CLEAR;
    // A pool has no persistent per-card view to fly back from.
    if (dest == ANIM_DEST_POOL) return ANIM_CONFLICT_KEEP;
    // STANDING where the motion put it, on the board the newest truth vouches
    // for. The server calls that board the authoritative table and iMessage
    // calls it the arriving chain's opening board; same question, same set.
    const uint64_t standing = (dest == ANIM_DEST_TABLE) ? facts->table_at_open
                                                        : facts->my_hand_at_open;
    if (standing & bit) return ANIM_CONFLICT_KEEP;

    // NOT ACCOUNTED FOR - and this is the whole of the transport. No default:
    // guessing here is the A1 roster cutover's mistake in another costume.
    if (g_anim_transport == ANIM_TRANSPORT_UNSET) return ANIM_ETRANSPORT;
    if (g_anim_transport == ANIM_TRANSPORT_SERVER) {
        if (!hope) return ANIM_EBADARG;
        if (server_may_still_accept(hope)) return ANIM_CONFLICT_KEEP;
    }
    return ANIM_CONFLICT_REVERT;
}

int anim_conflict_dest(int event_type, int seat, int my_seat) {
    switch (event_type) {
        case ANIM_EVT_ATTACK_PASS:
        case ANIM_EVT_COVER:
        case ANIM_EVT_DEFENDER_MOVE:
            return ANIM_DEST_TABLE;
        case ANIM_EVT_DEAL:
        case ANIM_EVT_REFILL:
        case ANIM_EVT_PICKUP:
            return (seat == my_seat) ? ANIM_DEST_MY_HAND : ANIM_DEST_POOL;
        default:
            return ANIM_DEST_POOL;
    }
}

int anim_conflict_reversal(const AnimConflictMotion *motions, int n_motions,
                           const int *group_sizes, int n_groups,
                           const AnimConflictFacts *facts,
                           AnimConflictPlan *out) {
    if (!out || !facts) return ANIM_EBADARG;
    if (n_motions < 0 || n_motions > ANIM_MAX_CONFLICT_MOTIONS) return ANIM_ECAP;
    if (n_groups < 0 || n_groups > ANIM_MAX_CONFLICT_GROUPS) return ANIM_ECAP;
    if (n_motions > 0 && !motions) return ANIM_EBADARG;
    if (n_groups > 0 && !group_sizes) return ANIM_EBADARG;

    out->n_verdicts = 0;
    out->n_steps = 0;
    out->n_order = 0;

    // The groups must account for exactly the motions handed over - a slicing
    // that runs past the array, or leaves motions in no group, is describing
    // some other sequence.
    int total = 0;
    for (int g = 0; g < n_groups; g++) {
        if (group_sizes[g] < 0) return ANIM_EBADARG;
        total += group_sizes[g];
        if (total > n_motions) return ANIM_EBADARG;
    }
    if (total != n_motions) return ANIM_EBADARG;

    // A reversal is asked only about motions the caller ALREADY knows are
    // doomed, which is a thing only a total order over complete chains can
    // know. There is no AnimServerHope to pass and none would mean anything.
    if (anim_transport() == ANIM_TRANSPORT_SERVER) return ANIM_EBADARG;
    for (int i = 0; i < n_motions; i++) {
        const int v = anim_conflict_verdict(motions[i].card_id, motions[i].dest, facts, 0);
        if (v < 0) return v;
        out->verdicts[i] = (unsigned char)v;
    }
    out->n_verdicts = n_motions;
    return anim_reversal_order(out->verdicts, n_motions, group_sizes, n_groups, out);
}

int anim_reversal_order(const unsigned char *verdicts, int n_motions,
                        const int *group_sizes, int n_groups,
                        AnimConflictPlan *out) {
    if (!out) return ANIM_EBADARG;
    if (n_motions < 0 || n_motions > ANIM_MAX_CONFLICT_MOTIONS) return ANIM_ECAP;
    if (n_groups < 0 || n_groups > ANIM_MAX_CONFLICT_GROUPS) return ANIM_ECAP;
    if (n_motions > 0 && !verdicts) return ANIM_EBADARG;
    if (n_groups > 0 && !group_sizes) return ANIM_EBADARG;

    int total = 0;
    for (int g = 0; g < n_groups; g++) {
        if (group_sizes[g] < 0) return ANIM_EBADARG;
        total += group_sizes[g];
        if (total > n_motions) return ANIM_EBADARG;
    }
    if (total != n_motions) return ANIM_EBADARG;

    // A caller that already ran anim_conflict_reversal hands back the plan's OWN
    // verdict array, so this is often a copy onto itself - which is exactly what
    // it does, element by element in ascending order, and costs nothing to
    // allow. There is deliberately no aliasing guard: one was written and
    // mutation-checked away, because a self-copy has nothing to prevent.
    for (int i = 0; i < n_motions; i++) out->verdicts[i] = verdicts[i];
    out->n_verdicts = n_motions;
    out->n_steps = 0;
    out->n_order = 0;

    // The starting index of each group, so the walk can run backwards.
    int start[ANIM_MAX_CONFLICT_GROUPS];
    int at = 0;
    for (int g = 0; g < n_groups; g++) { start[g] = at; at += group_sizes[g]; }

    for (int g = n_groups - 1; g >= 0; g--) {
        const int n_before = out->n_order;
        for (int k = 0; k < group_sizes[g]; k++) {
            const int i = start[g] + k;
            if (out->verdicts[i] == ANIM_CONFLICT_REVERT) out->order[out->n_order++] = i;
        }
        const int flown = out->n_order - n_before;
        // A group the verdicts emptied is dropped, not played as silence.
        if (flown > 0) out->step_count[out->n_steps++] = flown;
    }
    return out->n_steps;
}

int anim_reversal_order_ask(const AnimReversalAsk *q, AnimConflictPlan *out) {
    if (!out) return ANIM_EBADARG;
    // Emptied before anything can refuse: the plan is read where it lies, and a
    // refusal must not leave the last question's steps lying there. Once is
    // enough - anim_reversal_order refuses before it writes.
    out->n_verdicts = 0;
    out->n_steps = 0;
    out->n_order = 0;
    if (!q) return ANIM_EBADARG;
    return anim_reversal_order(q->verdicts, q->n_motions, q->group_sizes, q->n_groups, out);
}

// ---- the board's own sets and small rules ---------------------------------
// See anim_plan.h. Card sets are u64 bitsets over dense ids, so every one of
// these is set algebra a compiler turns into a handful of instructions.

// A dense id as a bit. An id outside the deck - a viewer-masked back, or a
// corrupt byte - contributes nothing, which is the same thing the conflict
// model says about it.
uint64_t anim_veil_veiled(uint64_t hidden, uint64_t pending_open,
                          int has_hand_before, uint64_t hand_before,
                          int has_my_hand, uint64_t my_hand) {
    uint64_t ids = hidden | pending_open;
    // Live play: cards this move just put in my hand, which nothing has
    // pre-hidden yet (that happens a paint late). Both halves are needed - no
    // hand is no fan to veil, and no "before" is nothing to diff against.
    if (has_hand_before && has_my_hand) ids |= (my_hand & ~hand_before);
    return ids;
}

uint64_t anim_veil_flying(uint64_t hidden, uint64_t pre_hidden) {
    return hidden & ~pre_hidden;
}

uint64_t anim_veil_hand_slot_deferred(uint64_t veiled, uint64_t flying,
                                      uint64_t holdback) {
    return veiled & ~flying & ~holdback;
}

uint64_t anim_veil_fan(uint64_t veiled, uint64_t holdback) {
    return veiled & ~holdback;
}

void anim_veil_grid(int sweeping, uint64_t veiled,
                    uint64_t swept_flown, uint64_t sweep_unplaced,
                    uint64_t sweep_arriving, uint64_t flying,
                    uint64_t *out_hidden, uint64_t *out_flying) {
    // A sweep answers off its own two sets, one for each end of the sequence:
    // what has left, and what has not arrived. The only thing that can be
    // coming DOWN onto a table everything else is leaving is sweep_arriving.
    const uint64_t h = sweeping ? (swept_flown | sweep_unplaced) : veiled;
    const uint64_t f = sweeping ? sweep_arriving : flying;
    if (out_hidden) *out_hidden = h;
    if (out_flying) *out_flying = f;
}

uint64_t anim_veil_sweep_unplaced(uint64_t placed, uint64_t table) {
    return placed & table;
}

void anim_veil_teardown(uint64_t opened, uint64_t orphaned, int is_newest,
                        uint64_t *out_reveal, uint64_t *out_carry) {
    if (out_reveal) *out_reveal = is_newest ? (opened | orphaned) : 0;
    if (out_carry)  *out_carry  = is_newest ? 0 : (orphaned | opened);
}

void anim_veil_handover(uint64_t standing, uint64_t placing,
                        uint64_t *out_reveal, uint64_t *out_veil) {
    if (out_reveal) *out_reveal = standing & ~placing;
    if (out_veil)   *out_veil   = placing;
}

int anim_veil_unstarted_replay(int replay_pending, int n_events) {
    return (replay_pending && n_events > 0) ? 1 : 0;
}

int anim_holdback_is_mine(int armed_at, int teardown_at) {
    return armed_at <= teardown_at ? 1 : 0;
}

uint64_t anim_selection_after_tap(uint64_t selection, int card_id, uint64_t hand) {
    // Sweep first: an id that has since left my hand is dropped whatever this
    // tap was for. A stale one can only ever go on to disable the action bar.
    uint64_t next = selection & hand;
    const uint64_t bit = ap_bit(card_id);
    if (!bit || !(hand & bit)) return next;
    return (next & bit) ? (next & ~bit) : (next | bit);
}

int anim_is_placement(int event_type) {
    switch (event_type) {
        case ANIM_EVT_ATTACK_PASS:
        case ANIM_EVT_DEFENDER_MOVE:
        case ANIM_EVT_COVER:
            return 1;
        default:
            return 0;
    }
}

int anim_is_my_placement(int event_type, int seat, int my_seat) {
    // A seatless viewer owns nothing. The kernel spends -1 on "no particular
    // player" as well as on "no seat", so seat == my_seat is only meaningful
    // once somebody is actually seated.
    if (my_seat < 0) return 0;
    return (seat == my_seat && anim_is_placement(event_type)) ? 1 : 0;
}

int anim_fan_cards(const unsigned char *hand, int n_hand,
                   const unsigned char *held, int n_held,
                   unsigned char *out, int cap) {
    if (!out || n_hand < 0 || n_held < 0) return ANIM_EBADARG;
    if (n_hand > 0 && !hand) return ANIM_EBADARG;
    if (n_held > 0 && !held) return ANIM_EBADARG;
    if (cap < n_hand) return ANIM_ECAP;
    uint64_t present = 0;
    int w = 0;
    for (int i = 0; i < n_hand; i++) { out[w++] = hand[i]; present |= ap_bit(hand[i]); }
    for (int i = 0; i < n_held; i++) {
        const uint64_t bit = ap_bit(held[i]);
        if (!bit || (present & bit)) continue;
        if (w >= cap) return ANIM_ECAP;
        out[w++] = held[i];
        present |= bit;
    }
    return w;
}

int anim_laid_count(const unsigned char *hand, int n_hand,
                    const unsigned char *held, int n_held, uint64_t deferred) {
    static unsigned char fan[52];
    const int n = anim_fan_cards(hand, n_hand, held, n_held, fan, (int)sizeof fan);
    if (n < 0) return n;
    int laid = 0;
    for (int i = 0; i < n; i++) if (!(deferred & ap_bit(fan[i]))) laid++;
    return laid;
}

int anim_hand_laid_out(const unsigned char *cards, int n_cards, uint64_t deferred,
                       const unsigned char *order, int n_order,
                       unsigned char *out, int cap) {
    if (!out || n_cards < 0 || n_order < 0) return ANIM_EBADARG;
    if (n_cards > 0 && !cards) return ANIM_EBADARG;
    if (n_order > 0 && !order) return ANIM_EBADARG;

    // Which ids are actually in the hand and not deferred. A deferred card
    // reserves nothing and must not be placed by `order` either.
    uint64_t live = 0;
    for (int i = 0; i < n_cards; i++) {
        const uint64_t bit = ap_bit(cards[i]);
        if (bit && !(deferred & bit)) live |= bit;
    }

    uint64_t seen = 0;
    int w = 0;
    for (int i = 0; i < n_order; i++) {
        const uint64_t bit = ap_bit(order[i]);
        // Stale ids (a played card the sticky memory still remembers) and
        // repeats drop out by construction.
        if (!bit || !(live & bit) || (seen & bit)) continue;
        if (w >= cap) return ANIM_ECAP;
        out[w++] = order[i];
        seen |= bit;
    }
    for (int i = 0; i < n_cards; i++) {
        const uint64_t bit = ap_bit(cards[i]);
        if (!bit || !(live & bit) || (seen & bit)) continue;
        if (w >= cap) return ANIM_ECAP;
        out[w++] = cards[i];
        seen |= bit;
    }
    return w;
}

// The same rule with the one thing identities cannot carry: a slot holding a
// card nobody can name. See the header for why the web had three of these.
int anim_hand_laid_out_masked(const unsigned char *cards, int n_cards, uint64_t deferred,
                              const unsigned char *order, int n_order,
                              unsigned char *out, int cap) {
    if (!out || n_cards < 0 || n_order < 0) return ANIM_EBADARG;
    if (n_cards > 0 && !cards) return ANIM_EBADARG;
    if (n_order > 0 && !order) return ANIM_EBADARG;

    // The live known ids, exactly as the dense-id rule reads them, plus a
    // COUNT of the backs - which is all a back can be reconciled by, having no
    // identity to be stale about.
    uint64_t live = 0;
    int backs = 0;
    for (int i = 0; i < n_cards; i++) {
        if (cards[i] == ANIM_TABLE_UNKNOWN) { backs++; continue; }
        const uint64_t bit = ap_bit(cards[i]);
        if (bit && !(deferred & bit)) live |= bit;
    }

    uint64_t seen = 0;
    int left = backs, w = 0;
    for (int i = 0; i < n_order; i++) {
        if (order[i] == ANIM_TABLE_UNKNOWN) {
            // One back per back the hand really holds; an order asking for more
            // is a memory of a hand that is gone, and the extras fall out here
            // rather than drawing a card that is not there.
            if (left <= 0) continue;
            if (w >= cap) return ANIM_ECAP;
            out[w++] = ANIM_TABLE_UNKNOWN;
            left--;
            continue;
        }
        const uint64_t bit = ap_bit(order[i]);
        if (!bit || !(live & bit) || (seen & bit)) continue;
        if (w >= cap) return ANIM_ECAP;
        out[w++] = order[i];
        seen |= bit;
    }
    for (int i = 0; i < n_cards; i++) {
        if (cards[i] == ANIM_TABLE_UNKNOWN) {
            if (left <= 0) continue;
            if (w >= cap) return ANIM_ECAP;
            out[w++] = ANIM_TABLE_UNKNOWN;
            left--;
            continue;
        }
        const uint64_t bit = ap_bit(cards[i]);
        if (!bit || !(live & bit) || (seen & bit)) continue;
        if (w >= cap) return ANIM_ECAP;
        out[w++] = cards[i];
        seen |= bit;
    }
    return w;
}

// A hand slot in the byte alphabet the rule above speaks (the header's table).
static unsigned char ask_hand_slot(Card c) {
    if (card_is_none(c)) return ANIM_TABLE_UNKNOWN;
    if (card_is_hidden(c)) return ANIM_TABLE_NONE;
    return (unsigned char)card_to_id(ask_card(c));
}

int anim_hand_laid_out_ask(const AnimHandAsk *q, AnimHandLaid *out) {
    if (!out) return ANIM_EBADARG;
    out->n = 0;
    if (!q) return ANIM_EBADARG;
    if (q->n_cards > MAX_HAND_SIZE || q->n_order > MAX_HAND_SIZE) return ANIM_ECAP;
    unsigned char hand[MAX_HAND_SIZE], order[MAX_HAND_SIZE], laid[MAX_HAND_SIZE];
    for (int i = 0; i < q->n_cards; i++) hand[i] = ask_hand_slot(q->cards[i]);
    for (int i = 0; i < q->n_order; i++) order[i] = ask_hand_slot(q->order[i]);
    const int n = anim_hand_laid_out_masked(hand, q->n_cards, q->deferred,
                                            order, q->n_order, laid, MAX_HAND_SIZE);
    if (n < 0) return n;
    // Everything the rule writes it copied from its input, so a byte that is
    // not a back is a dense id.
    for (int i = 0; i < n; i++)
        out->cards[i] = laid[i] == ANIM_TABLE_UNKNOWN ? CARD_NONE : card_of_id(laid[i]);
    out->n = (uint8_t)n;
    return n;
}

uint64_t anim_table_card_ids(const unsigned char *table, int n_battles) {
    uint64_t ids = 0;
    if (!table || n_battles <= 0) return 0;
    // BOTH cells go through ap_bit and nothing else. An empty cell and a card
    // nobody can name are both outside the deck, so ap_bit already answers zero
    // for them; a second `!= ANIM_TABLE_NONE` branch beside it was unkillable
    // code - no input could tell the two spellings apart - and the static
    // assert in the header is what keeps that true.
    for (int i = 0; i < n_battles; i++) {
        ids |= ap_bit(table[2 * i]);
        ids |= ap_bit(table[2 * i + 1]);
    }
    return ids;
}

int anim_table_covers(const unsigned char *outer, int n_outer,
                      const unsigned char *inner, int n_inner) {
    if (n_outer < 0 || n_inner < 0) return ANIM_EBADARG;
    if (n_outer > 0 && !outer) return ANIM_EBADARG;
    if (n_inner > 0 && !inner) return ANIM_EBADARG;
    // A card the caller could not name is never accounted for. It has no bit,
    // so without this it drops out of the subset test entirely and the swap is
    // granted over a table that IS losing a card.
    for (int i = 0; i < 2 * n_inner; i++) if (inner[i] == ANIM_TABLE_UNKNOWN) return 0;
    const uint64_t have = anim_table_card_ids(outer, n_outer);
    const uint64_t need = anim_table_card_ids(inner, n_inner);
    return (need & ~have) == 0 ? 1 : 0;
}

int anim_covered_sweep_accepts(int paired,
                               const unsigned char *pre, int n_pre,
                               const unsigned char *cur, int n_cur) {
    if (!paired || n_pre <= 0) return 0;
    return anim_table_covers(pre, n_pre, cur, n_cur);
}

int anim_shown_table(int n_live, int n_sweep, int n_pending, int *out_sweeping) {
    int which = ANIM_SHOWN_NONE, sweeping = 0;
    // The pending row FIRST. It exists only while a replay the board was handed
    // has not started, and in that window the live table is a move ahead of
    // anything anybody has been shown. Ranking it below "live, if non-empty"
    // was the pre-bump: only a move that empties the table could reach it.
    if (n_pending > 0) {
        which = ANIM_SHOWN_PENDING;
        // …and the DIRECTION is the move's, not the source's. A table that ends
        // up empty is a sweep; a pass or a throw-in is cards coming down onto a
        // row that stays, and calling that a sweep hands the grid the sweep's
        // two veil sets (anim_veil_grid) instead of the veil, which hides the
        // very row this exists to draw.
        sweeping = (n_live == 0);
    }
    else if (n_live > 0)  { which = ANIM_SHOWN_LIVE; }
    else if (n_sweep > 0) { which = ANIM_SHOWN_SWEEP; sweeping = 1; }
    if (out_sweeping) *out_sweeping = sweeping;
    return which;
}

int anim_shown_table_rows(const unsigned char *live, int n_live,
                          const unsigned char *sweep, int n_sweep,
                          int n_pending, int hold_leaving, int *out_sweeping) {
    // CARDS LEAVING A TABLE THAT STAYS. By the counts alone a non-empty live
    // table always wins, which is right for a new bout arriving over the last
    // one's sweep and wrong for an undo: the live table is the old one MINUS
    // the undone card, so the card vanished from the grid a paint after the
    // undo and ~90ms before its flight home existed. A sweep that holds every
    // live card and more is exactly that shape - and nothing else is: the last
    // bout's sweep shares no card with a new table, an identical table leaves
    // nothing, and a table gaining cards is not covered by the smaller one.
    if (hold_leaving && n_pending <= 0 && n_live > 0 && n_sweep > 0
        && anim_table_covers(sweep, n_sweep, live, n_live) == 1
        && anim_table_card_ids(sweep, n_sweep) != anim_table_card_ids(live, n_live)) {
        if (out_sweeping) *out_sweeping = 1;
        return ANIM_SHOWN_SWEEP;
    }
    return anim_shown_table(n_live, n_sweep, n_pending, out_sweeping);
}

int anim_pass_slot_shown(int previewing, int dragging, int seen_this_drag,
                         int over_dead_pair, int held_at, int n_battles, int rules) {
    if (previewing) return 1;
    // Crossing a pair mid-drag: the drop there is a cover the kernel refuses, not
    // a change of mind - keep the slot the finger is on its way to.
    if ((rules & ANIM_PASS_STICKY) && dragging && seen_this_drag && over_dead_pair) return 1;
    // Released, and the kernel has not published the pair yet: the slot IS where
    // it is going. Once the table has grown the pair stands in the same place.
    if ((rules & ANIM_PASS_HOLD) && !dragging && held_at >= 0 && n_battles <= held_at) return 1;
    return 0;
}

// THE FOOLS of a finished game, as a seat mask: every seat the elimination
// does not name (game.h game_fools) - the one seat still holding cards after a
// game lost on cards, every seat still in after a repetition draw. 0 while the
// game runs. A seat number past the table names nobody. The one owner of the
// answer for the end screen's list and its sound alike.
static uint32_t finish_fools(const unsigned char *elimination, int n_elim, int game_over, int n_players) {
    if (game_over < 0) return 0;
    uint32_t fools = n_players >= 32 ? ~0u : (1u << n_players) - 1u;
    for (int i = 0; i < n_elim; i++)
        if (elimination[i] < 32) fools &= ~(1u << elimination[i]);
    return fools;
}

int anim_finish_rows(const unsigned char *elimination, int n_elim,
                     int game_over, int n_players, int my_seat,
                     AnimFinishRow *out, int cap) {
    if (!out || n_elim < 0 || n_players < 0) return ANIM_EBADARG;
    if (n_elim > 0 && !elimination) return ANIM_EBADARG;
    uint32_t fools = finish_fools(elimination, n_elim, game_over, n_players);
    int rows = n_elim;
    for (uint32_t f = fools; f; f &= f - 1u) rows++;
    if (rows > cap) return ANIM_ECAP;
    int w = 0;
    for (int i = 0; i < n_elim; i++) {
        out[w].place = i + 1;
        out[w].seat = elimination[i];
        out[w].is_you = (my_seat >= 0 && (int)elimination[i] == my_seat) ? 1 : 0;
        w++;
    }
    // Each fool takes the last place, by seat - which is the SEAT COUNT, not the
    // row count: a row knows it is a fool by place == total, and two fools of a
    // draw share it.
    for (int s = 0; s < 32 && fools; s++) {
        if (!((fools >> s) & 1u)) continue;
        fools &= ~(1u << s);
        out[w].place = n_players;
        out[w].seat = s;
        out[w].is_you = (my_seat >= 0 && s == my_seat) ? 1 : 0;
        w++;
    }
    return w;
}

int anim_finish_ask(const AnimFinishAsk *q, AnimFinish *out) {
    if (!out) return ANIM_EBADARG;
    out->n = 0;
    if (!q) return ANIM_EBADARG;
    if (q->n_elim > MAX_PLAYERS) return ANIM_EBADARG;
    // No floor here: anim_finish_rows refuses a negative seat count itself.
    if (q->n_players > MAX_PLAYERS) return ANIM_EBADARG;
    const int n = anim_finish_rows(q->elimination, q->n_elim, q->game_over, q->n_players,
                                   q->my_seat, out->rows, MAX_PLAYERS + 1);
    if (n < 0) return n;
    out->n = (uint8_t)n;
    return n;
}

int anim_finish_cue(const AnimFinishAsk *q) {
    if (!q || q->n_elim > MAX_PLAYERS || q->n_players < 0 || q->n_players > MAX_PLAYERS) return ANIM_CUE_NONE;
    if (q->game_over < 0) return ANIM_CUE_NONE;
    const uint32_t fools = finish_fools(q->elimination, q->n_elim, q->game_over, q->n_players);
    return (q->my_seat >= 0 && q->my_seat < 32 && ((fools >> q->my_seat) & 1u)) ? ANIM_CUE_FOOL : ANIM_CUE_FINISH;
}

unsigned anim_board_chrome(int is_over, int results_shown, int spectating, int rules) {
    const unsigned board = ANIM_CHROME_HAND | ANIM_CHROME_PILLS | ANIM_CHROME_UNDO
                         | ANIM_CHROME_SQUARES;
    // The list needs BOTH: a finished game, and the beat that says its last
    // flight has landed. `results_shown` alone is stale state between games.
    if (is_over && results_shown)
        return ANIM_CHROME_RESULTS
             | ((rules & ANIM_CHROME_RULE_CLEAR_ON_RESULTS) ? 0u : board);
    return board | (spectating ? 0u : ANIM_CHROME_SELF_MARK);
}

int anim_shown_ledger_allows(int claim, int sequencing) {
    return (claim == ANIM_CLAIM_BYSTANDER && sequencing) ? 0 : 1;
}

// ---- the surface plan (anim_plan.h has the report and the argument) --------

// Append one beat, spaced a REST after whatever precedes it. The spacing is the
// only arithmetic here and it is the same for every kind: a beat starts once
// the one before it has finished moving and been looked at.
static void push_surface(AnimSurfacePlan *p, int kind, int transition,
                         int passing, int duration_ms) {
    if (p->n >= ANIM_SURFACE_MAX_BEATS) return;
    AnimSurfaceBeat *b = &p->beats[p->n];
    b->kind = kind;
    b->transition = transition;
    b->passing = passing;
    b->controls = ANIM_SURFACE_CONTROLS_LIVE;   // settled below, once the stream is known
    b->duration_ms = duration_ms;
    b->start_ms = p->n == 0 ? 0 : p->total_ms + ANIM_SURFACE_HOLD_MS;
    p->total_ms = b->start_ms + b->duration_ms;
    p->n++;
}

int anim_surface_swap(int passing, AnimSurfacePlan *out) {
    if (!out) return 0;
    out->n = 0;
    out->total_ms = 0;
    out->settle_ms = 0;
    push_surface(out, ANIM_SURFACE_LOBBY, ANIM_TRANSITION_FADE, passing, ANIM_TIME_MS);
    out->settle_ms = out->total_ms;
    return out->n;
}

int anim_surface_plan(int on_a_lobby, int roster_moved,
                      int passing_before, int passing_after, int started,
                      int ended, AnimSurfacePlan *out) {
    if (!out) return 0;
    out->n = 0;
    out->total_ms = 0;
    out->settle_ms = 0;
    // THE BOARD GIVING WAY BACK TO THE LOBBY, which is the one thing a board
    // does have a plan for - and it is ONE beat whatever else the delta says.
    // See ANIM_SURFACE_LOBBY: the board never showed the roster it is going
    // back to, so there is nothing to snap on the way, and a rule that moved
    // while the draft was staged is part of the surface being faded into
    // rather than a beat of its own. First, because `started` and `ended` are
    // the same boundary and a chain cannot be on both sides of it.
    if (ended) {
        push_surface(out, ANIM_SURFACE_LOBBY, ANIM_TRANSITION_FADE, passing_after, ANIM_TIME_MS);
        out->settle_ms = out->total_ms;
        return out->n;
    }
    // A BOARD TAKES AN ARRIVAL THE WAY IT ALWAYS HAS. The live controller folds
    // the new chain in without a teardown (ArrivalReadoptTests), and a plan here
    // would be a second, competing opinion about a transition that is already
    // the board's own.
    if (!on_a_lobby) return 0;

    // The three actions a lobby message can carry, in the only order they can
    // have happened in. Each is a beat; `push_surface` rests between them.
    if (roster_moved)
        push_surface(out, ANIM_SURFACE_ROSTER, ANIM_TRANSITION_SNAP, passing_before, 0);
    if (passing_after != passing_before)
        push_surface(out, ANIM_SURFACE_RULES, ANIM_TRANSITION_TURN, passing_after, ANIM_TIME_MS);
    if (started)
        push_surface(out, ANIM_SURFACE_BOARD, ANIM_TRANSITION_FADE, passing_after, ANIM_TIME_MS);

    // A STREAM THAT ENDS AT THE BOARD TOUCHES NO CONTROL. Settled here rather
    // than in `push_surface`, because it is not a fact about a beat - it is a
    // fact about what comes AFTER it, and no beat knows that while it is being
    // built. See the header for the owner's four cases.
    if (started)
        for (int i = 0; i < out->n; i++) out->beats[i].controls = ANIM_SURFACE_CONTROLS_HELD;

    // A LONE SNAP IS NOT A SEQUENCE. One beat with no motion in it is exactly
    // the adopt the caller was going to do anyway, so staging it costs an extra
    // render and buys nothing; the caller reads 0 and takes the ordinary path.
    // That is the owner's "just snap to the state where they are in the lobby
    // and do nothing else", said in the plan rather than in a view.
    if (out->n == 1 && out->beats[0].transition == ANIM_TRANSITION_SNAP) {
        out->n = 0;
        out->total_ms = 0;
    }
    // AND IT IS STILL SOMETHING TO LOOK AT. The fold above is about staging
    // renders, not about time: a roster that snapped is exactly as much a thing
    // the human has to read as one that turned, and the caller who is about to
    // collapse the drawer needs a length for it. See `settle_ms`.
    out->settle_ms = out->n > 0 ? out->total_ms
                   : ((roster_moved || passing_after != passing_before || started)
                      ? ANIM_SURFACE_HOLD_MS : 0);
    return out->n;
}
