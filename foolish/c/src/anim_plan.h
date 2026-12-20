// anim_plan ("animation core") - the platform-independent half of the animation
// pipeline, moved OUT of TypeScript (src/contexts/AnimationContext.tsx, the pure
// modules under src/state/) and Swift (ios/FoolishKit/Boards/MessageTableView's
// runEventStream/veil/count-freeze) into the one place both already agree they
// want to be. One derivation is the only way to guarantee a card that flies right
// on the phone flies right in the browser (the same argument msg_wire.h and
// evwire.h make for their layers).
//
// WHICH CLIENT IS THE SPEC - CORRECTED, 2026-09-05. This header opened by saying
// the WEB is the spec, because the web had hardened the behaviour through months
// of glitch-fixing while iOS re-derived it second. That is no longer the owner's
// position: "the imessage behavior and layout and animation is slightly
// different from the webs, and I prefer the imessage version." The iMessage
// board has since grown a RICHER model than the one here - beats rather than
// steps, a bout-end hold, an out-collapse that rides its own card motion, and a
// role hand-off this file has no concept of at all.
//
// So the direction of travel is INVERTED. When an iMessage rule lands here it
// REPLACES the rule it meets rather than being reconciled with it, and the web
// becomes the client that re-derives. Do not "fix" an incoming rule to conform
// to what is already here; that is exactly backwards. ConflictModel.swift's
// header states the same thing from the other side.
//
// THE BOUNDARY (agreed with the owner). Only RENDERING is irreducibly
// per-platform: interpolation/springs, view updates, screen coordinates, gesture
// previews. Everything above it is pure data transformation and lives here:
//
//   1. PLAN BUILDING (anim_build_plan). A decoded viewer sequence -> an ordered
//      plan of steps, each carrying {duration_ms, start_ms} plus the COUNT-FREEZE
//      the display obeys (which deck/discard/seat-hand values hold until which
//      step lands) and the VEIL (which real card identities are "not there yet"
//      until their step reveals them). This is exactly what the web's queue +
//      ANIMATION_TIME pacing and the iMessage board's freeze + preHide veil each
//      re-derived, written once. The FREEZE is the iMessage rule, not the web's.
//   2. OPTIMISTIC POLICY (the predicted-move layer): the version gate
//      (anim_should_drop_stale), the release of confirmed optimistic cards
//      (anim_stale_optimistic_on_table), the revert-vs-keep-vs-clear decision for
//      a still-pending attack/cover (anim_resolve_unconfirmed_attack_covers), and
//      the dedup signature (anim_event_key) that lets a confirming broadcast
//      recognise an already-played optimistic card instead of animating it twice.
//   3. TIMING POLICY: ANIM_TIME_MS and the per-event duration rule as C
//      constants the plan emits, so a platform never invents its own pacing.
//   4. THE CONFLICT MODEL (anim_conflict_*): what has to leave a board that no
//      move took off it, and the order it flies back in. This is the iMessage
//      rule, lifted whole - and it is the one incoming rule that does NOT
//      replace what it met, because anim_resolve_unconfirmed_attack_covers in
//      (2) answers a different question against a server verdict. Both are
//      live; the conflict section below says what separates them.
//
// STYLE (msg_wire.h / evwire.h): fixed-size structs, NO allocation, every input
// range-checked, errors as negative defines. The decoded-event inputs BORROW
// their card storage from the caller (like EvwEvent) - no copy. The plan output
// is a fixed struct the caller owns.
//
// WHAT DID NOT MOVE, and why. evwire DECODING (packed bytes -> events + per-step
// snapshots) still lives in the platform decoders (sdk/ts/wire/evwire.ts,
// sdk/swift/EvWire.swift) that the replay-parity tests pin; this layer consumes
// their OUTPUT (AnimPlanEvent, each step's own board included). The React
// queue's setState/timeout machinery and the SwiftUI matchedGeometry flights
// stay per-platform - they are the rendering the boundary leaves behind. See
// docs/ANIMATION_CORE_C.md.
#ifndef CNITRO_ANIM_PLAN_H
#define CNITRO_ANIM_PLAN_H

#include "card.h"
#include "game.h"   // MAX_PLAYERS, MAX_HAND_SIZE, MAX_BATTLES

// ---------- timing policy -------------------------------------------------
// ANIMATION_TIME (src/common/constants.ts) - every event animates for this
// long. The web's processAnimationQueue then waits ANIM_GAP_MS before creating
// the next event's cards; the two are a matched pair (see the comment there:
// the gap is coupled to the overlay's clear timeout, "don't lower one without
// the other"). iOS's playStep awaits each flight for its plan step's
// duration_ms and the gap after it.
#define ANIM_TIME_MS 500
#define ANIM_GAP_MS  25

// ONE DEALT CARD's flight. The opening deal goes round the table a card at a
// time, one ANIM_EVT_DEAL per card (game.c deal_initial). Only the opening deal
// paces at this; a refill is a seat's whole draw in one event and keeps
// ANIM_TIME_MS. Each card is still its own beat, so ANIM_GAP_MS sits between
// cards and no two flights overlap.
//
// THE PACE IS A PROFESSIONAL DEALER'S. At 100 ms the owner said "slow the 1
// card initial deal a bit it looks insane. like imagine a professional poker
// dealer": 350 ms in the air plus the gap is 375 ms a card, about 2.7 cards a
// second. Measured off the plan (tests.c test_opening_deal_plan_paces_card_by_card
// prints it): at 2 seats the deal runs 525..5000 ms and the whole opening plan
// 6575 ms; at 8 seats the deal runs 525..18500 ms and the plan 20075 ms.
//
// THE ONE KNOB for deal speed. The web and the iMessage board both pace from
// the plan's step durations, and the iMessage extension's wait for a running
// sequence (BoardAnimator.waitForSettle) reads the plan's total_ms, so retuning
// this is the whole change.
#define ANIM_DEAL_CARD_MS 350

// THE BOUT-END HOLD: the rest a sequence takes after a cover that ENDED its
// bout, before the sweep takes the table away. The one gap in a sequence that
// is not ANIM_GAP_MS, and the only one that exists so that nothing moves - the
// card that decided the bout is on the table for about a frame otherwise, and a
// board is only readable when the eye stops.
//
// AGAINST ANIM_TIME_MS, never a bare 1500, for the reason every other duration
// in this file is: a filmed or slowed sequence keeps its proportions instead of
// the hold shrinking to nothing as the flights stretch. Three flights' worth is
// deliberately longer than anything else here.
//
// THE NUMBER IS THE OWNER'S, ASKED FOR TWICE. Round 16 ("when you cover and
// cause the deck to discard (last defense), it should give some time to let
// people see what you covered with") put it at 0.9x a flight; round 20 took it
// to 3x ("for last defense, still not enough of a pause in animation when they
// cover. Both for finish and for the other one. Make it like 1.5 second").
// "Both" is the two ends anim_build_beats scans for - the bout that closes into
// the DISCARD and the last one of a game, which closes into the TRASH.
//
// WHICH beat rests is ANIM_BEAT_HOLDS (anim_build_beats); HOW LONG is here,
// because "for how long" is this layer's half of the boundary. iOS reads it as
// the plan step's hold_ms (MessageTableView.pace) and sleeps it between beats; a host
// with a frame loop never sees it at all - anim_build_plan has already pushed
// the next beat's start_ms out by it, so the rest comes out of the sampler.
#define ANIM_BOUT_END_HOLD_MS (ANIM_TIME_MS * 3)

// THE BRISK TEMPO: a table only bots are still playing moves at bot speed, so
// every flight, dealt card and bout-end hold is 2/5 of its usual length. Which
// tables those are is bot_drive.h's rule for the server (bot_brisk) and
// client_table.c's for a page; both clocks must read the same lengths, or a
// page falls behind the bots and draws boards out of turn.
#define ANIM_BRISK(ms) ((ms) * 2 / 5)

// ---------- event types (mirror ANIMATION_EVENT_TYPE / EVW_T_*) -----------
#define ANIM_EVT_MAGIC_TRANSITION 0
#define ANIM_EVT_DEAL             1
#define ANIM_EVT_FLIPPED          2
#define ANIM_EVT_DEFENDER_MOVE    3
#define ANIM_EVT_ATTACK_PASS      4
#define ANIM_EVT_COVER            5
#define ANIM_EVT_PICKUP           6
#define ANIM_EVT_DISCARD          7
#define ANIM_EVT_OUT              8
#define ANIM_EVT_REFILL           9
#define ANIM_EVT_CARDS_TO_TRASH   10
// CLIENT-ONLY: not a kernel event. AnimationContext synthesises this to fly a
// rejected optimistic card back to hand; it has no evwire byte.
#define ANIM_EVT_REVERT           11

// ---------- locations (mirror EVW_LOC_*) ---------------------------------
#define ANIM_LOC_DECK    0
#define ANIM_LOC_HAND    1
#define ANIM_LOC_TABLE   2
#define ANIM_LOC_DISCARD 3
#define ANIM_LOC_FLIPPED 4
#define ANIM_LOC_NONE    0xFF

#define ANIM_SEAT_NONE (-1)

// ---------- caps (fixed, build-variant-independent) ----------------------
// The SAME cap as ANIM_MAX_BEATS, deliberately: a stream the beats accept must
// have a plan too, or a client would animate a sequence it has no count-freeze
// for and open on the settled board. A bubble carries everything its sender
// staged, which is what sizes both.
#define ANIM_MAX_STEPS 128
// One event's card count: a bout-end pickup sweeps the whole table, MAX_BATTLES
// (64 on the wasm build) x2 = 128. Sized for that hostile-but-legal worst.
#define ANIM_MAX_CARDS 128
// Every card a WHOLE sequence names, for a bridge that has to park them
// somewhere. Far above a full deck swept and re-dealt several times over; the
// per-step product (steps x cards) was two orders of magnitude of dead static.
#define ANIM_MAX_CARD_POOL 1024
// The veil pool: every distinct card the whole sequence touches. A table + a
// full refill is the ceiling; 160 covers it with slack.
#define ANIM_MAX_VEIL  160
// The widest card LIST the policy functions accept as input (an authoritative
// table, or the union of a broadcast's named cards): a full table is
// MAX_BATTLES(64)x2 = 128; 160 covers it with slack. Used by the wasm bridge to
// bound its input scratch.
#define ANIM_MAX_TABLE_INPUT 160

// ---------- sound cues -----------------------------------------------------
//
// WHAT A SEQUENCE SOUNDS LIKE, AND WHEN. A cue names a KIND of sound and the
// moment it is struck, measured from the sequence's start on the same clock
// every step's start_ms is on. Which beat makes which cue, at its opening or
// at its landing, and how a move of several cards is spread, are rules, so
// they are answered here once and a host only maps a kind to a sound it owns
// and schedules it (docs/AUDIO.md). A host never looks at an event type to
// decide what to play: two hosts that did would be two sound designs.
//
// THE IDS ARE STABLE AND APPEND-ONLY. A host's asset table is keyed by them,
// so renumbering one silently re-voices every client built against the old
// header. A cue nobody wants any more keeps its number and is mapped to no
// sound by the hosts.
//
// THREE SOURCES, because a sequence's sounds are not all in its steps:
//   the PLAN   AnimPlan.cues - everything a step's own motion makes.
//   the ROLES  anim_role_cue - a good said, the shield and the sword changing
//              seats. Those are not steps (a plain good emits no event at
//              all), so the host asks as it turns the marks, which it already
//              does on the kernel's word (the role beat, below).
//   the END    anim_finish_cue - the result screen coming up.
#define ANIM_CUE_NONE     0
// One card off the stock: every card of the opening deal, and each card of a
// refill. Struck as the card LEAVES - a deal is heard at the dealer's hand.
#define ANIM_CUE_DEAL     1
// The trump turned face up under the stock, as it lands in its slot.
#define ANIM_CUE_FLIP     2
// Cards leaving a hand for the table - the opening of an attack, a throw-in,
// a transfer or a cover. One per BEAT, however many cards the beat carries.
#define ANIM_CUE_LIFT     3
// A card landing on the table uncovered: an attack, a throw-in, a transfer.
// The wire names all three as one event type (ANIM_EVT_ATTACK_PASS) and this
// layer is not told which it was; a transfer is told apart by the shield it
// sends on, which is ANIM_CUE_HAND_OFF's to sound.
#define ANIM_CUE_PLACE    4
// A cover landing on the attack it beats.
#define ANIM_CUE_COVER    5
// The table taken into a hand, as the cards lift off it.
#define ANIM_CUE_PICKUP   6
// The table swept away to the discard pile, as the sweep opens...
#define ANIM_CUE_SWEEP    7
// ...and the same cards coming to rest on the pile, as it lands.
#define ANIM_CUE_PILE     8
// A seat going out. Struck with the landing of the move that put them out,
// because that is when the badge has collapsed (the OUTS rule of the beats).
#define ANIM_CUE_OUT      9
// A refused move flying home (ANIM_EVT_REVERT, a client synthesis). NOT A
// SOUND OF ITS OWN: an undone move sounds like that move played backwards, so
// this cue carries the cue it undoes (AnimCue.undoes - PLACE for a refused
// attack, COVER for a refused cover, PICKUP for a refused pickup) and a host
// plays THAT cue's sound reversed. No host keeps a revert asset, and a move
// whose sound is replaced has its revert replaced with it.
#define ANIM_CUE_REVERT   10
// A good being said: a sword turning into a check (anim_role_cue).
#define ANIM_CUE_GOOD     11
// The shield or the opening sword changing seats: a transfer, or the hand-off
// that closes a bout (anim_role_cue).
#define ANIM_CUE_HAND_OFF 12
// The game is over and the viewer is not the fool - or is nobody at the table
// (anim_finish_cue).
#define ANIM_CUE_FINISH   13
// The game is over and the viewer is the fool (anim_finish_cue).
#define ANIM_CUE_FOOL     14
// A dealt card LANDING at its seat: every card of the opening deal and of a
// refill, struck at the landing once a card, the way PLACE is. DEAL is the
// dealer's hand (the thumb slide and the grab as the card leaves); this is the
// card meeting the cloth at the seat it was dealt to, so a host may set its
// level by that seat's distance from the viewer (anim_seat_level_mb).
#define ANIM_CUE_DEAL_LAND 15
// The trump turned off the stock, as its flight OPENS: the thumb pushing the
// card off and the snap as it turns. FLIP is the same card landing face up in
// its slot, ANIM_TIME_MS later.
#define ANIM_CUE_TURN     16
// A TRANSFER's card slid on across the cloth, struck at the transfer's landing
// beside its PLACE (the card lands like an attack, then is pushed on). Made
// only by an ATTACK_PASS the event says was a pass (AnimPlanEvent.passed), so a
// stream that cannot say makes PLACE alone, as before.
#define ANIM_CUE_PASS     17
// The table taken into a hand ARRIVING there: struck at a pickup's landing.
// PICKUP is the cards leaving the table, as the flight opens.
#define ANIM_CUE_INTO_HAND 18

// WHEN THE STOCK COMES DOWN, from the moment the trump lands face up. Through the opening
// deal the stock is held in the air (the host draws it as big as a card in flight); it is set
// down this long after the trump lands, and the "stock set down on it" in the FLIP take is made
// to be heard at that same moment (soundgen reads this, so tuning.tsv has no time for it:
// Alex: "have it play at the same time the deck in the air stuff ends, so I don't have to
// twiddle with the delay"). One number, owned here, read by the picture and the sound alike.
#define ANIM_DECK_DOWN_MS 250

// One past the last cue id, for a host sizing a table by it. NOT named
// ANIM_CUE_*, like the three knobs under it: structgen writes a value -> name
// table from that prefix, and it must hold the cues and nothing else.
#define ANIM_N_CUES 19

// SEVERAL CARDS, SEVERAL STRIKES, BUT NOT A CHORD. A move of n cards lands as
// one movement, and n copies of one sound started in the same sample are one
// louder, harsher sound (they sum in phase) rather than n cards. So the
// strikes of one beat are spread this far apart, from the landing ONWARDS: a
// sound that trails its picture by a few frames reads as its consequence,
// while one that leads it reads as a mistake. A dealer's fingers manage about
// this.
#define ANIM_SOUND_STAGGER_MS 45
// ...and no beat strikes more than this many times, whatever it carries. Six
// is a full refill; a table of twelve cards swept away is one sweep, not
// twelve taps, which is why the sweeps are a kind of their own.
#define ANIM_SOUND_MAX_HITS 6
// How long after the landing that put a seat out its cue is struck, so that
// it follows the cards' own strikes instead of sitting under them.
#define ANIM_SOUND_OUT_LAG_MS (2 * ANIM_SOUND_STAGGER_MS)

// One cue. `hits` strikes of `kind`, the first at `at_ms` and each one after
// ANIM_SOUND_STAGGER_MS behind the last. Twelve bytes, and counted: the plan
// is static storage in every module that links it, and the wasm builds' linear
// memory is pinned to the page.
typedef struct {
    int     at_ms;     // from the sequence's start, like AnimPlanStep.start_ms
    uint8_t kind;      // ANIM_CUE_*, never ANIM_CUE_NONE
    uint8_t step;      // the step that makes it: its seat is steps[step].seat,
                       //   and (step, kind) names a cue uniquely within a plan
    uint8_t hits;      // 1..ANIM_SOUND_MAX_HITS
    uint8_t n_cards;   // how many cards it stands for (255 = that or more). A
                       //   sweep of ten cards is ONE hit of ten cards, and how
                       //   that sounds heavier is the host's rendering.
    uint8_t undoes;    // for ANIM_CUE_REVERT, the cue of the move being undone,
                       //   whose sound is played backwards; ANIM_CUE_NONE on
                       //   every other cue.
                       //
                       //   WHICH MOVE: cards going back to the table undo a
                       //   PICKUP. Cards going home to a hand were laid, and
                       //   the nearest step before the revert that laid one
                       //   of them says whether as a COVER or not (PLACE). A
                       //   revert whose move is not in the stream (the
                       //   refusal came after that run had ended) is read as
                       //   PLACE, which is wrong for a late-refused cover:
                       //   telling the two apart there needs the host to say
                       //   so on the step.
} AnimCue;

// A step makes at most three: one as it opens, one as it lands, and for a
// transfer the slide on after its landing.
#define ANIM_MAX_CUES (3 * ANIM_MAX_STEPS)

// ---------- the one table layout ------------------------------------------
// 2 bytes per battle - the attack, then its cover or ANIM_TABLE_NONE. The same
// table layout PlayBoard takes (legal.h): one shape for a table in this
// codebase, not a second one per answer.
//
// UP HERE, not beside the pre-bout table it was born for, because the PLAN
// carries a row now too (AnimCounts.battles) and a struct declared above the
// constant it is sized by does not compile.
#define ANIM_TABLE_NONE 0xFE
// A flat reading lays every card of a pickup in its own cell, so the widest
// answer is one battle per card the wire can name.
#define ANIM_MAX_PRE_BATTLES ANIM_MAX_CARDS
// The widest row a BRIDGE carries. A rendered battle row is MAX_BATTLES wide at
// worst and every real one is a handful; the flat pickup reading (one cell per
// card) is the only thing that ever approaches ANIM_MAX_PRE_BATTLES, and it is
// answered in place rather than shipped through a plan. A row wider than this
// crosses as NO row, never a truncated one: a caller with no row paints the
// live table, exactly as it did before the row was in the plan at all, where a
// table missing cards is a new defect. Kept equal to the iOS wire's
// FIO_PLAN_BATTLES by a static assert in ios_api.c.
#define ANIM_PLAN_ROW_MAX 32
// "this step carried no board of its own", for AnimPreEvent.n_battles, for
// AnimPlanEvent.n_battles and for the prior board. A board with an EMPTY table
// says the same thing to those rules - there is no table on it - so 0 and
// ANIM_NO_BOARD are one case.
#define ANIM_NO_BOARD (-1)

// ---------- errors (all negative; 0 is never an error) -------------------
#define ANIM_EOK      0
#define ANIM_ECAP    -1   // an output buffer / cap would be exceeded
#define ANIM_EBADARG -2   // a NULL pointer, a count out of range, a bad enum
#define ANIM_ETRANSPORT -3 // a question that depends on the transport, asked
                           //   before anyone said which one this is

// ---------- the transport ------------------------------------------------
//
// HOW A CLIENT LEARNS THAT ITS OWN OPTIMISTIC CARD SURVIVED. Set once at
// initialization, because it is a property of the app rather than of the
// question being asked - iMessage is the odd one out and every other client
// shares the server's shape.
//
//   CHAIN   every message carries the whole game, totally ordered (iMessage).
//           A newer chain is the complete truth, so doom is knowable locally
//           and immediately.
//   SERVER  a card's confirmation is its own later broadcast (web, iOS, watch,
//           Steam). "The newest news does not mention my card" means the
//           receipt is still in the post, not that the card was rejected, and
//           reading the second as the first is the card-out / card-home-in-red
//           / card-out-again stutter.
//
// It controls exactly one question - the last `if` in anim_conflict_verdict -
// and it has NO DEFAULT: a verdict that reaches that question with nothing set
// returns ANIM_ETRANSPORT rather than guessing which client it is inside.
#define ANIM_TRANSPORT_UNSET  0
#define ANIM_TRANSPORT_CHAIN  1
#define ANIM_TRANSPORT_SERVER 2

// Returns ANIM_EOK, or ANIM_EBADARG for a value that is not one of the three.
int anim_set_transport(int transport);
// What is set, for diagnostics: a wrong-mode bug looks exactly like an
// animation bug, and reading the mode back is the cheap way to tell them apart.
int anim_transport(void);

// One decoded animation event as this layer sees it - the output of the
// platform evwire decoder, one step of a viewer's sequence. `cards` BORROWS the
// caller's storage (valid for the call only), exactly like EvwEvent: the plan
// reads card identities for the veil and never copies them.
typedef struct {
    int         type;      // ANIM_EVT_*
    int         seat;      // acting seat, or ANIM_SEAT_NONE
    int         from, to;  // ANIM_LOC_*
    const Card *cards;     // n_cards entries; may be NULL iff n_cards == 0
    int         n_cards;
    int         mask_cards; // 1 => cards are viewer-masked backs (no identity);
                            //      excluded from the veil (they animate as backs)
} AnimEvent;

// The freeze the plan emits. Before the sequence starts the display holds these
// values (the board as it looked BEFORE this move); each step then advances to
// that step's own board as its flight lands. How the freeze is derived - and
// why it is not a walk back from the final board - is anim_build_plan's
// business.
//
// THE ROW IS ONE OF THEM, and for eleven rounds it was not. The three scalars
// froze and the battle row did not, so a replay opened with the deck badge
// correctly held at its pre-move value and the row beside it already showing
// the arrangement the move produced - a card 36pt (half a slot plus its gap)
// to the side of where it belonged on the very first painted frame, and never
// moving, because a cold open has no previous layout to interpolate away from.
// It read as a pre-bump on every pass and every throw-in (a move that ADDS a
// pile) and was invisible on a cover (which adds none). The removal direction
// had had its own answer since round 12 (anim_pre_bout_table); this is the same
// question asked of the other half of the moves, and `pre` now means what its
// name says - THE BOARD, not three numbers off it.
typedef struct {
    int deck;
    int discard;
    int hand[MAX_PLAYERS];   // per-seat hand size
    int n_players;
    // The battle row as it stood before this stream, in the 2-bytes-per-battle
    // layout (attack, then its cover or ANIM_TABLE_NONE). 0 when this stream
    // opened on an empty table OR when no input could say - the two are one
    // case to a caller, which paints nothing either way.
    //
    // A SWEEP STREAM'S ROW IS THE TABLE IT IS ABOUT TO TAKE, cover and all -
    // anim_pre_bout_table's answer, unchanged, because the grid must hold a
    // slot for a bout-ending cover to fly INTO before that table is swept off.
    // A cover never adds a cell, so the two readings never disagree about the
    // row's shape. See anim_pre_stream_table.
    int n_battles;
    unsigned char battles[2 * ANIM_MAX_PRE_BATTLES];
    // 1 when the row came off a board the kernel really had, 0 when it is the
    // flat one-cell-per-card reading of a pickup. AnimPreTable.paired, carried
    // through: a caller choosing between two tables must not treat the second
    // as a table.
    int paired;
    // THE STOCK'S OTHER HALF: the flipped trump lying UNDER the deck, or
    // CARD_NONE once a refill has dealt it out.
    //
    // Here for the same reason the row above it is, one corner of the board
    // over, and it was missing for the same reason too. The deck count froze
    // and the trump did not: a bout-ending `good` whose refill reaches PAST
    // the deck hands the trump out, so the board that move commits has no
    // flipped card at all - and a well drawing a frozen pile of four with
    // nothing under it has hidden the trump in the place it still IS while it
    // waits to fly from there. (Owner, 1.1(55): "if the flipped card would've
    // been animated in the resulting animation, it DOES NOT SHOW at first in
    // the pile BEFORE the deal animations play. The deck shows, but not the
    // flipped card.") The badge is wrong through the same window for the same
    // reason - it counts deck + trump.
    //
    // THE IDENTITY HAS TO TRAVEL, not just a flag. Once the trump is drawn the
    // kernel keeps a stale card in g->flipped (state_put writes a canonical
    // placeholder over it for exactly that reason - see view.c), so a caller
    // told only "there was one" would draw a wrong face.
    Card flipped;
} AnimCounts;

// One planned step: the event's identity plus its timing and the board counts
// the display jumps to as this step's flight lands.
//
// THE TIMING IS LAID OUT IN BEATS, NOT IN STEPS, and for eleven rounds it was
// not. A stream's events are not its beats (see the beats section below): the
// kernel spends one COVER event per card, an `out` is a notice that moves
// nothing, and a cover that ended its bout has to rest before the sweep. Laying
// every step out at i x (ANIM_TIME_MS + ANIM_GAP_MS) said the opposite of all
// three - a two-card cover crawled across the table one card at a time, an
// `out` burned a silent half second, and the sweep took the table away 25ms
// after the card that won it landed. A host that asked for the beats separately
// and then re-paced the plan itself would be the "told two different things"
// the beats section warns about, so the plan is laid out beat by beat here and
// a host that re-asks it per frame (anim_plan_at) gets the pacing for free.
typedef struct {
    int type;
    int seat;
    int from, to;
    int n_cards;
    // The flight this step's BEAT gets: ANIM_TIME_MS, or 0 for a beat that is
    // pure notice (anim_step_duration_ms). Every step of one beat shares it.
    int duration_ms;
    // When this step opens, from the sequence's start. Every step of one beat
    // shares it - that is what "fly together" means - and a beat opens after
    // the one before it landed, its gap, and its hold if it earned one.
    int start_ms;
    // THE BEAT THIS STEP BELONGS TO, as the span [beat_first, beat_first +
    // beat_n) over the plan's own steps. The host needs the grouping and the
    // timing from the SAME answer: a caller that draws steps[i] as a flight and
    // pages through `landed` has to merge its own list exactly where the plan
    // merged the clock, or it will draw one card of a two-card cover.
    int beat_first;
    int beat_n;
    // The rest that follows this beat's landing before the next one opens:
    // ANIM_BOUT_END_HOLD_MS for a bout-ending cover (ANIM_BEAT_HOLDS), 0 for
    // everything else. Already inside the NEXT beat's start_ms - it is carried
    // here so a caller can say why the clock jumped, never so it can add it.
    int hold_ms;
    // Post-step counts (the display advances to these as the flight lands).
    int deck;
    int discard;
    int hand[MAX_PLAYERS];
    // in-flight-from-deck bookkeeping (web inFlightFromDeck / inFlightToFlipped):
    // how many of this step's cards left the deck, and how many of those are
    // bound for the flipped (trump) slot (which does NOT reduce the deck badge).
    // A trump the step deals out (`trump_out` below) leaves the flipped slot,
    // not the pile, so it is not counted here: n_cards - 1 for that step.
    int in_flight_from_deck;
    int in_flight_to_flipped;
    // WHICH VEILED CARDS THIS STEP LIFTS, as dense-id bits. AnimPlan.veil_ids
    // says which identities the whole sequence brings into being; it cannot
    // answer "is this card still veiled at now_ms", because that needs to know
    // WHICH step reveals it. A caller sampling the plan per frame unions the
    // reveals of every step that has not landed (anim_plan_at).
    uint64_t reveals;
    // THE FLIPPED TRUMP THIS STEP DEALS OUT, or CARD_NONE. Owner: "Flipped
    // card should also have a deal animation to whoever gets it."
    //
    // The trump is the last card a game deals: draw_card hands it out once the
    // deck is empty, as the LAST card of that seat's draw (game.c
    // draw_up_to_six), so the step is one REFILL whose n_cards include it.
    // Nothing on the event says so - the wire names the draw as deck -> hand
    // and masks every card of it for everyone but the receiver - but the plan
    // holds both boards either side of the step, and the one before it has a
    // trump that the step's own board does not.
    //
    // THE IDENTITY IS THE TRUMP'S, FOR EVERY VIEWER. It lay face up; a masked
    // viewer's event names backs, but its boards name the trump, and that is
    // where this is read from. `trump_from` is where that last card leaves
    // from: ANIM_LOC_FLIPPED when `trump_out` is a card, ANIM_LOC_NONE
    // otherwise. The step's other n_cards - 1 still leave from `from`, and the
    // whole step keeps its seat, its `to`, its beat and its clock.
    Card trump_out;
    int  trump_from;
} AnimPlanStep;

typedef struct {
    int          n_steps;
    AnimPlanStep steps[ANIM_MAX_STEPS];
    AnimCounts   pre;        // the count-freeze (pre-sequence display values)
    int          total_ms;   // wall time of the whole sequence
    // The veil: real card identities the sequence brings into being that are
    // "not there yet" until their step lands (a card in transit - dealt/refilled
    // into a hand, or an attack/cover placed on the table). Packed as dense ids
    // (card_to_id, 0..51). A platform hides these until the revealing step.
    int          n_veil;
    unsigned char veil_ids[ANIM_MAX_VEIL];
    // WHAT THE SEQUENCE SOUNDS LIKE (the sound cues section, above), in step
    // order - which is not time order: a seat's out is struck back at the
    // landing of the move that caused it. A host schedules each cue once, by
    // its (step, kind), as its moment comes within reach.
    //
    // A CUE NEVER MOVES ONCE IT IS IN A PLAN. A host with a frame loop appends
    // to a run in flight and re-plans it, and every rule above reads only the
    // step's own beat and the steps BEFORE it, so the longer plan has the
    // shorter one's cues at the same milliseconds and only adds to them.
    int          n_cues;
    AnimCue      cues[ANIM_MAX_CUES];
} AnimPlan;

// One decoded event as the PLAN sees it: the step, PLUS the board that step
// committed. `cards` and `hand` BORROW the caller's storage for the call only,
// exactly like EvwEvent.
//
// The board is not decoration. Every evwire event carries the state it produced
// (EvwEvent.snap, GameEvent.state), and that snapshot is the only thing that
// makes the count-freeze derivable at all - see anim_build_plan.
typedef struct {
    int         type;      // ANIM_EVT_*
    int         seat;      // acting seat, or ANIM_SEAT_NONE
    int         from, to;  // ANIM_LOC_*
    const Card *cards;     // n_cards entries; may be NULL iff n_cards == 0
    int         n_cards;
    int         mask_cards; // 1 => cards are viewer-masked backs (no identity);
                            //      excluded from the veil (they animate as backs)
    int         has_counts; // 1 => deck/discard/hand/flipped are THIS step's
                            //      own board
    int         deck, discard;
    Card        flipped;   // that board's flipped trump, CARD_NONE once it has
                           // been dealt out. Read only when has_counts is 1.
    const int  *hand;      // n_players entries; NULL iff has_counts == 0
    // …AND THE ROW that board carried, same borrow, same layout as everywhere
    // else (2 bytes per battle). ANIM_NO_BOARD or 0 for a step that carries
    // none. It is what makes AnimCounts.battles derivable: the row before a
    // pass is this row with the passed card taken back off it.
    int                  n_battles;
    const unsigned char *battles;   // 2 x n_battles bytes
    // 1 => this ATTACK_PASS was a TRANSFER (the wire's EVW_MSG_PASSED), which
    //      sounds as its own gesture (ANIM_CUE_PASS). 0 for every other step,
    //      and for a transfer a stream cannot name, which then sounds as an
    //      attack.
    int                  passed;
    // 1 => this step plays at the brisk tempo (ANIM_BRISK).
    int                  brisk;
} AnimPlanEvent;

// ---- timing policy: the one place a duration is decided -------------------
// Every event that MOVES something paces at ANIM_TIME_MS. An `out` is the one
// that does not: it is a notice - no cards, no flight, no time - so it answers
// 0, and a beat made only of notices takes none of the sequence's clock. That
// is the per-event-type rule this seam was left for; a platform asks here
// instead of inventing pacing.
int anim_step_duration_ms(int event_type);

// ---- plan building --------------------------------------------------------
// Build the timed plan for a decoded viewer sequence. `final_deck`,
// `final_discard`, `final_flipped` and `final_hand` (length n_players) are the
// FINAL committed board - the state the platform renders immediately; the plan
// freezes the DISPLAY back to the pre-sequence values and reveals forward per
// step. `final_flipped` is CARD_NONE when that board has no flipped trump left,
// and is read ONLY on the boardless fallback below.
//
// THE CLOCK IT LAYS OUT IS THE BEATS', and it derives them from the same rule
// anim_build_beats does (one static, called by both) rather than from a second
// copy of it. The grouping needs only the events' types and seats, which this
// entry already has, so a caller gets the shape and the timing from ONE answer:
// consecutive covers by one seat share a start_ms, a beat of pure notices takes
// no time at all, and a bout-ending cover pushes the sweep out by
// ANIM_BOUT_END_HOLD_MS. A caller wanting the rest of the beat model - the
// placed set, the outs a beat adopts, the good masks - asks anim_build_beats;
// the two cannot disagree about where a beat begins or which one rests.
//
// THE FREEZE ANCHORS ON THE FIRST EVENT'S OWN BOARD AND UNDOES EXACTLY ONE
// EVENT. events[0]'s snapshot IS the board one event in, so one undo reaches
// the board before it. That is not a shortcut for undoing all of them; it is
// the only version that is right. A REFILL hands out cards the deck count never
// held - the flipped trump lies UNDER the deck and is dealt last without ever
// being counted - so undoing a refill by putting every card back overshoots the
// deck by one, and the badge opens a card too high near the end of a game.
// Round 16, the owner: "I sometimes saw the deck suddenly go to 5 cards, then
// deal, and now I have 6 cards? Is it a problem with the flipped card?" It was.
//
// A stream never LEADS with a refill - a refill is always some bout end's
// consequence, so a pickup, a trash or a magic transition comes first - which is
// what makes one undo safe where n are not. Undoing all n survives only as the
// fallback for a stream carrying no boards at all, which the packed evwire never
// produces (every event carries one).
//
// THE FLIPPED TRUMP IS ADOPTED AND NEVER UNDONE, and that same sentence is why.
// The one event the undo runs on is the first, and the first is never the refill
// that deals the trump out - so the anchor board's own trump IS the pre-stream
// trump and there is nothing to take back. Nor could it be taken back: an event
// says how many cards it moved, never whether the last of them came from under
// the deck rather than off the top of it, which is the same blind spot that
// makes the n-undo walk read the deck one card high.
//
// THE STEP THAT DEALS THE TRUMP OUT IS TOLD BY ITS BOARDS, which is where the
// blind spot above ends. Going FORWARD the plan holds the board before a step
// and the step's own board, and a draw whose board before had a trump and whose
// own board does not is the draw that took it (AnimPlanStep.trump_out). A step
// with no board of its own never says so.
//
// Each step's POST counts are that step's OWN board, not a forward derivation
// of it: committing the step's snapshot as its flight lands is what every client
// actually does (iOS GameEvent.state, the web's updateGameState). A step with no
// board of its own carries the derivation forward instead.
//
// Returns ANIM_EOK, or ANIM_ECAP (n_events > ANIM_MAX_STEPS, or the veil
// overflows) / ANIM_EBADARG (NULL out/final_hand, NULL events with n_events > 0,
// n_players outside 1..MAX_PLAYERS). ONE seat is a table: a lobby the host sits
// in alone is a board a screen holds, and a guest leaving it is a push to plan.
// No seat at all is not one.
int anim_build_plan(const AnimPlanEvent *events, int n_events, int n_players,
                    int final_deck, int final_discard, Card final_flipped,
                    const int *final_hand, AnimPlan *out);

// ---- the plan, asked as one struct ------------------------------------------
// THE SAME QUESTION AS anim_build_plan, IN THE SHAPE A HOST CAN FILL. An
// AnimPlanEvent borrows its cards, its hand and its row through pointers, which
// a caller on the far side of a bridge cannot hold: the wasm entry used to take
// the stream as a byte format of its own instead, written by hand in
// TypeScript, parsed by hand in the shim and described only by a comment there.
// These two structs are that format as a layout structgen can read, so the host
// fills them through a generated writer and no line of it knows an offset.
//
// One event owns its storage. `cards` are Cards as they lie everywhere else
// ({-1,-1} a masked back, CARD_NONE no card), `row` is the one table layout (2
// bytes per battle, `n_row` its BYTE count) and `hand` is plain ints because
// that is what AnimPlanEvent.hand points at, so the kernel reads all three
// where the host put them and copies none of them.
//
// SIZED BY THE DECK, NOT BY THE WORST A WIRE COULD NAME. One event moves at most
// every card there is, and the widest row is that deck laid out with nothing
// covered. The build's own caps are wider (ANIM_MAX_CARDS is 128 cards an
// event; MAX_HAND_SIZE and MAX_BATTLES are 64 on wasm), and at 128 events the
// difference is real: sized by those the ask is 30,248 B, which is what took
// web.wasm from 26 pages of linear memory to 27 (e2e/mem/wasm_memory.test.ts).
// Sized by the deck it is 25,640 B, under the 28,672 B of pools the hand
// parser it replaced kept, for a stream no deal can produce being refused.
#define ANIM_ASK_MAX_CARDS (NUM_SUITS * ACE_VALUE)
#define ANIM_ASK_MAX_ROW   (2 * ANIM_ASK_MAX_CARDS)
typedef struct {
    int8_t  type;        // ANIM_EVT_*
    int8_t  seat;        // acting seat, or ANIM_SEAT_NONE
    uint8_t from, to;    // ANIM_LOC_*
    bool    mask_cards;  // AnimPlanEvent.mask_cards
    bool    has_counts;  // deck/discard/flipped/hand are THIS step's own board
    uint8_t n_cards;
    uint8_t n_row;       // BYTES of `row`, so twice the battles it holds. 0 is
                         // a step that carries no row, and needs no flag of
                         // its own: an empty table and ANIM_NO_BOARD are one
                         // case to every rule that reads a row.
    uint8_t deck, discard;
    bool    passed;      // AnimPlanEvent.passed
    bool    brisk;       // AnimPlanEvent.brisk
    Card    flipped;     // CARD_NONE once it has been dealt out
    int     hand[MAX_PLAYERS];
    Card    cards[ANIM_ASK_MAX_CARDS];
    uint8_t row[ANIM_ASK_MAX_ROW];
} AnimPlanAskEvent;

typedef struct {
    uint8_t n_events, n_players;
    // The FINAL committed board, as anim_build_plan takes it.
    uint8_t final_deck, final_discard;
    Card    final_flipped;
    int     final_hand[MAX_PLAYERS];
    AnimPlanAskEvent events[ANIM_MAX_STEPS];
} AnimPlanAsk;

// Build the plan `ask` describes: anim_build_plan over the ask's own arrays,
// with nothing decided here that it does not decide. Returns what it returns,
// or before it is ever called ANIM_ECAP (more events than ANIM_MAX_STEPS, an
// event with more cards than ANIM_ASK_MAX_CARDS or a row longer than
// ANIM_ASK_MAX_ROW) / ANIM_EBADARG (NULL ask, or a row of an odd number of
// bytes, which is half a battle).
int anim_plan_ask(const AnimPlanAsk *ask, AnimPlan *out);

// ---- how long a stream plays ----------------------------------------------
// The wall time anim_build_plan would give a stream of these event types and
// acting seats (AnimPlan.total_ms), from the same beat layout: the timing needs
// types and seats only, so a caller holding no boards and no cards - the server
// deciding how long its viewers are busy with a commit (bot_drive.h
// bot_wait_ms) - asks here instead of building a whole plan. Returns the ms, or
// ANIM_ECAP (n over ANIM_MAX_STEPS) / ANIM_EBADARG.
int anim_stream_ms(const int *types, const int *seats, int n, int brisk);

// ---- the plan, RE-ASKED ---------------------------------------------------
//
// A PLAN IS NOT A SCHEDULE, and a host with a frame loop wants the second one.
// The web's answer was a chain of setTimeouts, one per step, each committing a
// board and arming the next; a push arriving mid-flight could then only be
// applied by editing the queue the chain was walking, which is what the four
// insertion branches in AnimationContext.tsx were. This entry inverts it: ask
// "where does this stand at now_ms" every frame and the answer is a value, so
// an arrival is answered by the NEXT call and nothing has to be cancelled.
//
// THE CLOCK IS AN ARGUMENT. This file calls nothing (the import-free kernel
// rule), so `now_ms` is measured from the sequence's start and the host owns
// the origin - the same shape msg_pickup_hold_remaining takes its `now` in.
//
// Everything the web held in React state while its chain walked is a field
// here: which step is flying, how far into it, which board to commit, which
// badges to show, and which cards are still in the air.

// "no step is playing right now", for a gap between two flights and for a
// sequence that has ended. A caller drawing a flight for a step that is not
// playing is the stale-overlay class of bug.
#define ANIM_STEP_NONE (-1)
// "the answer will not change again", for AnimFrame.next_ms. Distinct from 0,
// which would mean "re-ask immediately".
#define ANIM_NEVER (-1)

typedef struct {
    int step;         // the step whose flight is playing, or ANIM_STEP_NONE
    int elapsed_ms;   // how far into that step's flight; 0 when none is playing
    // HOW MANY STEPS HAVE LANDED, which is the board to commit: 0 means the
    // freeze is what shows, n means steps[n-1]'s own board does. It is a count
    // and not an index precisely so that "nothing has landed yet" is
    // expressible without a second sentinel.
    int landed;
    // THE NEXT MOMENT THE ANSWER CHANGES, from the sequence's start: the
    // landing of the step in flight, or the start of the next one, or
    // ANIM_NEVER. A caller with a frame loop uses it to skip work; a caller
    // with a timer uses it as the one deadline it has to arm.
    int next_ms;
    int done;         // 1 once every step has landed
    // THE BADGES AS OF NOW: the freeze until step 0 lands, then the last
    // landed step's own board. The same walk anim_build_plan already did,
    // sampled rather than replayed. A hand badge is the exception that leads
    // the board: it drops as the cards of an attack, a transfer or a cover LEAVE
    // (anim_badge_drops_as_cards_leave), not when they land.
    int deck, discard;
    int hand[MAX_PLAYERS];
    int n_players;
    Card flipped;     // the freeze's trump until the step that deals it out opens
    // Of the step in flight: how many of its cards are out of the deck, and
    // how many of those are bound for the trump's slot.
    int in_flight_from_deck, in_flight_to_flipped;
    // THE VEIL AS OF NOW, as dense-id bits: every identity the sequence brings
    // into being whose own step has not landed. Union of the reveals of the
    // steps still to come, which is why AnimPlanStep carries `reveals`.
    uint64_t veiled;
    // THE TRUMP IN THE AIR: the step in flight's `trump_out`, or CARD_NONE.
    // While it is a card, `flipped` above is CARD_NONE - the trump has left
    // its slot and the flight is the one place it is drawn - and before that
    // step opens `flipped` is still the freeze's trump (owner rule 1.1(55)).
    Card trump_flight;
} AnimFrame;

// Sample `plan` at `now_ms` (from the sequence's start).
// Returns ANIM_EOK, or ANIM_EBADARG (NULL plan or out, a negative clock, a
// plan whose step count is out of range).
int anim_plan_at(const AnimPlan *plan, int now_ms, AnimFrame *out);

// ---- beats: the SHAPE a sequence plays in ---------------------------------
//
// A stream's events are not its beats. The kernel spends one COVER event per
// card, so a defender who covered two attacks in ONE move arrives as two events
// and must still fly as one movement; consecutive covers by the same seat are
// therefore one beat and nothing else ever merges. On top of that grouping sit
// the rules that decide what a beat carries with it:
//
//   the HOLD    a cover that ended its bout rests before the sweep takes the
//               table away, so the covered table is readable for a moment.
//   the OUTS    an `out` is a notice - no cards, no flight, no time - so a beat
//               that MOVED something adopts the out notices trailing it and
//               collapses those badges with its own card motion instead of a
//               beat later.
//   the PLACED  the identities a beat, and the whole stream, puts DOWN on the
//               table. A later sweep is drawn from these.
//   the BADGE   whose hand count drops as the cards LEAVE rather than as they
//               land (a badge reading 6 with two of that seat's cards in the air
//               is claiming eight).
//
// One entry answers all of them together, because a client that asked for a
// beat's grouping and its hold separately could be told two different things.
//
// …AND THE PLAN IS THAT ENTRY TOO, for the half a host with a frame loop needs.
// iOS walks these beats itself and sleeps between them; a host that samples
// anim_plan_at every frame and schedules nothing cannot, so anim_build_plan
// lays its steps out in beats (AnimPlanStep.beat_first / beat_n / hold_ms) off
// the SAME grouping this entry uses. Two readings of one rule, never two rules.

// The SAME cap as ANIM_MAX_STEPS, so a stream the beats accept always has a
// plan: a bubble carries everything its sender staged. A stream over the cap is
// REFUSED rather than truncated (half a sequence played as a whole one is worse
// than none).
#define ANIM_MAX_BEATS 128

// "this step carries no board of its own", for good_mask below.
#define ANIM_NO_MASK (-1)

// One event as the beat rules see it. `cards` BORROWS the caller's storage like
// AnimEvent; only real identities count, so a masked back names nothing.
typedef struct {
    int         type;        // ANIM_EVT_*
    int         seat;        // acting seat, or ANIM_SEAT_NONE
    const Card *cards;       // n_cards entries; may be NULL iff n_cards == 0
    int         n_cards;
    int         mask_cards;  // 1 => card backs, no identity
    int         good_mask;   // good_players_mask of THIS step's own board, or
                             //   ANIM_NO_MASK
} AnimBeatEvent;

// Beat flags.
#define ANIM_BEAT_HOLDS  1   // the sequence rests after this beat
#define ANIM_BEAT_MOVED  2   // this beat moved a card at all
#define ANIM_BEAT_PLACED 4   // this beat put a card down on the table
#define ANIM_BEAT_DROPS  8   // the acting badge drops as these cards LEAVE

typedef struct {
    int      first;             // index of the beat's first event
    int      n_events;
    int      type;              // the lead event's type
    int      seat;              // the lead event's seat
    int      flags;             // ANIM_BEAT_*
    unsigned outs_mask;         // seats that go out WITH this beat's motion
    unsigned attack_pass_seats; // seats that laid cards via ATTACK_PASS here;
                                //   the defender among them made a transfer
    uint64_t placed_ids;        // dense card ids this beat puts on the table
    int      good_mask;         // the LAST event's good mask, or ANIM_NO_MASK
} AnimBeat;

typedef struct {
    int      n_beats;
    AnimBeat beats[ANIM_MAX_BEATS];
    uint64_t placed_ids;        // every card the whole stream puts down
    int      first_good_mask;   // event 0's good mask, or ANIM_NO_MASK
} AnimBeats;

// Group a stream into beats and answer every rule above for each one.
// Returns the beat count, or ANIM_EBADARG / ANIM_ECAP.
int anim_build_beats(const AnimBeatEvent *events, int n_events, AnimBeats *out);

// Does a step of this kind take cards OUT of the acting seat's hand? (The
// ANIM_BEAT_DROPS flag as a question, for a caller holding one event.) An
// unrecognised type moves nobody's hand.
int anim_badge_drops_as_cards_leave(int type);

// ---- the role beat --------------------------------------------------------
//
// WHICH marks change at WHICH point of a sequence, which is three different
// timings and not one:
//   a good being SET leads the stream - it is somebody's move, and the
//     transition, the discard and the deal behind it are its consequences;
//   a good being CLEARED runs parallel with the throw-in that cleared it, since
//     the card and the marks are one event and neither leads;
//   a PASS hands the shield over WITH the transfer card.
// Everything else waits for the closing beat at the end of the sequence.
//
// `shown` is what the badges are WEARING, which is not the live board: a
// sequence freezes the marks and walks them forward, so a rule that read the
// resident game would answer about a position nobody is looking at. It crosses
// as an argument, and so does `final_defender`: a pass is snapshotted BEFORE the
// hand-over and writes no event for it, so the new defender appears nowhere in
// the stream - only on the bubble's final board.
typedef struct { int defender; int first_attacker; int good_mask; } AnimRoles;

// Each returns 1 and fills `out` when the marks change, 0 when nothing does.
// A good mask of ANIM_NO_MASK ("this step carried no board") is always 0.
// Only the named bits move; the seats are carried over untouched, so nothing
// flies for a goods change.
int anim_goods_opening(AnimRoles shown, int first_good_mask, AnimRoles *out);
int anim_goods_cleared(AnimRoles shown, int step_good_mask, AnimRoles *out);
// A transfer is told from an attack by the RULES, not by the wire: the two are
// the same event type, and a defender may not attack, so cards laid by the seat
// currently wearing the shield can only be a pass. A pass onto the lead seat
// shows the lead on the passer, so the sword flies with the shield.
int anim_pass_hand_off(AnimRoles shown, unsigned attack_pass_seats,
                       int final_defender, AnimRoles *out);

// WHAT A CHANGE OF THE MARKS SOUNDS LIKE: the cue for the badges going from
// `shown` to `next`, whichever of the three rules above (or the closing beat)
// produced `next`. Asked by the host at the one place it turns the marks, so
// the sound is struck with the turn.
//   the shield or the opening sword went from one seat to ANOTHER
//                                 ANIM_CUE_HAND_OFF
//   else a good was ADDED         ANIM_CUE_GOOD
//   else                          ANIM_CUE_NONE
// A good being CLEARED is silent on purpose: it is cleared by a throw-in, the
// card and the mark are one event, and the card is already making a sound. A
// hand-off outranks a good said in the same turn of the marks for the same
// reason - one event, one sound. A mark that appears where there was none
// (the opening, once the trump has turned) or goes away altogether (the table
// reset for a rematch) travelled nowhere and is not a hand-off. A mask of
// ANIM_NO_MASK says nothing about the goods.
int anim_role_cue(AnimRoles shown, AnimRoles next);

// HOW LOUD A CARD LANDING AT `seat` IS TO THE VIEWER AT `viewer`, of a table of
// `n_seats`, against one landing in front of the viewer: a linear gain in
// thousandths. The inverse-distance law (-6 dB a doubling) over the table's
// geometry as Alex set it for the deal (tools/soundgen/deal/an/deal_game.py):
// the seats on a circle of radius 0.5 m, a seat's cards landing 0.15 m in from
// it, the viewer's head 0.40 m above their own seat. At 4 seats the neighbours
// are -4.7 dB (585) and the seat across -6.8 dB (455). 1000 for the viewer's
// own seat, for a spectator (viewer < 0) and for any seat out of range: a
// sound nobody can place is heard at the one level that is never wrong.
// ANIM_CUE_DEAL_LAND's step names the seat (AnimPlanStep.seat).
int anim_seat_gain_pm(int viewer, int seat, int n_seats);

// WHAT THE END OF THE GAME SOUNDS LIKE: anim_finish_cue, with the end screen
// below, because it is asked the end screen's own question (AnimFinishAsk).

// ---- which cues could sound NEXT ------------------------------------------
//
// A host has to fetch and decode a sound before it can strike it, and it does
// not have to fetch them all at once: from any one board only some moves can
// be made, so only some cues can be the next thing heard. This is that set, as
// one bit per ANIM_CUE_* (bit k is cue k), for the board a viewer is holding.
// A host loads the cues it names first and the rest behind them.
//
// "NEXT" IS ONE MOVE, WITH EVERYTHING THAT MOVE BRINGS WITH IT: the move any
// seat could make from here (not only the viewer's), and its whole stream - a
// cover that closes the bout brings the sweep, the pile, the refills, a seat
// going out and the hand-off; the last card of a game brings its end.
//
// A SUPERSET, DELIBERATELY, AND NEVER LESS. It is a hint about order, so a cue
// named and not played costs nothing but its place in a queue, while a cue
// played and not named is a sound that may not have arrived - the one failure
// this must not have, and the one tests.c test_next_cues_cover_every_move
// plays whole games to look for. So the rule reads the few facts that decide
// reachability and no hands or ranks at all:
//
//   a lobby             the deal it can make: DEAL, FLIP
//   a finished game     nothing (a rematch is a lobby first)
//   a game in play      LIFT and PLACE always - somebody can lay a card
//     no trump turned yet DEAL, FLIP: the opening is still being dealt
//     an uncovered attack COVER, PICKUP
//     cards on the table  SWEEP, PILE, GOOD, HAND_OFF: the bout can close, and
//                         a transfer or a good needs a bout to be in;
//                         DEAL too while there is stock to refill from
//     the stock can run out on this move (it is empty, or the bout can close
//       and its refills, six a seat at most, could take all of it)
//                         OUT, FINISH, and FOOL for a viewer who is seated
//
// REVERT is never named: it has no sound of its own to load. A refused move
// is the viewer's own, and the cue it would play backwards (PLACE, COVER or
// PICKUP) is already named wherever that move can be made.
//
// The ask is scalars a host already holds, in a struct so a generated writer
// carries them. `deck` does not count the trump lying under it.
typedef struct {
    int8_t  status;       // GAME_STATUS_*
    int8_t  my_seat;      // negative for a spectator
    uint8_t n_players;
    uint8_t n_battles;    // piles on the table
    uint8_t n_covered;    // ...of which covered
    bool    has_flipped;  // the trump is lying face up under the stock
    int16_t deck;         // cards in the stock, the trump not among them
} AnimCueAsk;

// The mask above. An unknown status answers every cue: a board this rule
// cannot read is no reason to load anything late.
uint32_t anim_cues_next(const AnimCueAsk *q);
#define ANIM_CUES_ALL (((uint32_t)1 << ANIM_N_CUES) - 2)   // every cue; NONE is not one

// ---- the pre-bout table ---------------------------------------------------
//
// THE TABLE A BOUT END SWEEPS, as it stood the instant before the sweep took
// it. A board opening on a pickup or a discard has to lay that table out to fly
// each card from where it actually sat; the settled board it holds is already
// empty, so without this every swept card starts from one shared centre point.
//
// The pairing is the whole difficulty. A pickup crosses the wire as a FLAT card
// list, so a table that really held two battles with one of them covered reads
// back as three single-card cells - a different grid, which the board animates
// every card into before anything flies off it (round 12, the owner: "they did
// not animate directly from their table positions, but seemed to spread out to
// an evenly spaced row, AND THEN fly to the hand"). A board carries its battles
// with the attack/defence pairing intact, so the answer is to find the step
// whose board still HELD the table rather than to infer the pairing at all.
//
// The rule: walk back from the sweep step to the last board that still had
// cards on it, and for a pickup accept it only if it accounts for exactly the
// cards the pickup takes - a board holding more, or fewer, is describing some
// other moment. Then the board this whole stream OPENED on, under the same
// test. Only then the flat reading.
//
// THE FLAT READING SURVIVES, and the output says so rather than passing it off
// as a table. A pickup that leads its stream carries no earlier board - the
// pickup step's own board is the emptied table - so for a single-action pickup
// turn the pairing lives ONLY in the prior board, and a caller that has no
// prior has nothing better than one cell per card. Measured over 5810 pickups
// (2-6 players, 30 deals, every viewer): 0 recoverable from the stream alone,
// 5653 from the prior board, the remaining 157 needing a prior the caller does
// not have. The flat shape differs from the real table in 3027 of them, which
// is why "is this a real pairing" is an output and not an implementation note.

// The 2-bytes-per-battle layout, ANIM_TABLE_NONE, ANIM_MAX_PRE_BATTLES and
// ANIM_NO_BOARD are all up in the caps section - the plan's own row is sized by
// them, and it is declared long before here.

// One event as this rule sees it: what KIND of step it was, the board it
// committed, and the cards it moved. `battles` and `cards` BORROW the caller's
// storage for the call only, like every other input here.
typedef struct {
    int type;                      // ANIM_EVT_*
    int n_battles;                 // this step's own board, or ANIM_NO_BOARD
    const unsigned char *battles;  // 2 x n_battles bytes
    int n_cards;                   // the step's cards - a pickup's ARE the table
    const unsigned char *cards;    // n_cards dense ids (card_to_id)
} AnimPreEvent;

typedef struct {
    int n_battles;
    unsigned char battles[2 * ANIM_MAX_PRE_BATTLES];
    // 1 when the pairing came off a real board, 0 when it is the flat reading -
    // the same cards in a shape nobody vouched for. A caller choosing between
    // two tables must not treat the second as a table.
    int paired;
} AnimPreTable;

// The table above. `prior` is the board the stream opened on (2 bytes per
// battle), or n_prior == ANIM_NO_BOARD for none. Returns the battle count (0
// when the stream ends no bout), or ANIM_EBADARG / ANIM_ECAP.
int anim_pre_bout_table(const AnimPreEvent *events, int n_events,
                        int n_prior, const unsigned char *prior,
                        AnimPreTable *out);

// THE ROW A STREAM OPENS ON - the same question asked of EVERY stream, not only
// one that sweeps.
//
// anim_pre_bout_table above answers for the streams that take cards OFF the row
// and declines - returns 0 - for every stream that puts cards ON it, because it
// was written as "what table is about to be swept". That decline is why a
// replayed pass or throw-in had no pre-move row to open on and drew the arrived
// one from frame 0 (see AnimCounts). The inputs were never short: `prior` IS
// the board the stream opened on, and every event carries the board it
// committed.
//
// The rule, in falling order:
//   1. a sweep stream - anim_pre_bout_table, verbatim, `paired` and the flat
//      pickup fallback included. Its answer is the table the sweep TAKES, which
//      is the row the grid must hold (a cover flies into a slot on it before it
//      goes). Nothing about that behaviour changes, and its callers are not
//      routed through here.
//   2. an addition - UNDO THE FIRST EVENT off its own board, which is the same
//      anchor the count-freeze uses and exact for a placement: a pass or a
//      throw-in appends its battles, a cover fills one in, and both are
//      reversible from the cards the event names. One undo, not n: the row
//      before the stream is the row before its FIRST event.
//   3. failing that (a masked placement, a step carrying no board, a type that
//      is neither), the board the stream OPENED on, when the caller has one.
//   4. failing that, 0 - no row, and a caller paints the live one as before.
//
// Returns the battle count (0 for "nothing to say"), or ANIM_EBADARG/ANIM_ECAP.
int anim_pre_stream_table(const AnimPreEvent *events, int n_events,
                          int n_prior, const unsigned char *prior,
                          AnimPreTable *out);

// ---- optimistic policy ----------------------------------------------------

// Canonical dedup key - the C twin of createCardEventString
// (src/utils/animationUtils.ts). Two events collide iff they name the same
// (type, card, from, to, seat). The web keys on a string that includes the
// player_id; a plan is per-viewer, so the only actor whose optimistic key can
// collide with a confirming broadcast is the local seat, and we carry the seat
// in place of the uuid. Packs into a u64 so a set of keys needs no allocation.
uint64_t anim_event_key(int type, Card card, int from, int to, int seat);

// The card-identity key getCardKey uses (`${suit}-${value}`), as a small int -
// suit*16 + value. Compares two cards for "same card on the table" without the
// event fields. (Distinct from anim_event_key: getCardKey ignores type/from/to.)
// A multiply, not a shift: CARD_NONE's suit is -1, and a left shift of a
// negative int is undefined (UBSan stops tests-asan on it). The key is the same
// -32 either way, which the callers' range checks reject.
static inline int anim_card_key(Card c) { return ((int)c.suit * 32) | ((int)c.value & 31); }

// Live broadcast ordering gate, and the feed's one dedup rule. A
// broadcast carries the committed games.version; drop any at or below the newest
// already applied (strictly superseded - each sequence carries the full state).
// `has_last`/`has_incoming` model TS null: a replay sequence has no version
// (has_incoming == 0) and is never dropped. Returns 1 (drop) or 0 (apply).
int anim_should_drop_stale(int has_last, int last_version,
                           int has_incoming, int incoming_version);

// The version gate's optimistic release (the web asks it inside client_table.h client_push_settle).
// When an authoritative broadcast lands, release the local player's optimistic
// entries for any of its cards the server's table now shows BUT whose own
// confirming event this broadcast does NOT name (their broadcast was dropped by
// the gate). Cards this broadcast DOES name are left for the per-event dedup -
// releasing them here first makes their own confirming event look un-optimistic
// and animate a SECOND time (the double-play bug).
//
//   opt_cards[n_opt]     the local player's pending optimistic cards
//   table_cards[n_table] the authoritative table cards this broadcast shows
//   named_cards[n_named] the union of this broadcast's events' cards
//   out_release[cap]     receives the INDICES into opt_cards to release
// Returns the release count, or ANIM_ECAP if it would exceed `cap`.
int anim_stale_optimistic_on_table(const Card *opt_cards, int n_opt,
                                   const Card *table_cards, int n_table,
                                   const Card *named_cards, int n_named,
                                   int *out_release, int cap);

// THE SAME QUESTION AS ONE VALUE, for a host that crosses a boundary to ask it.
// The three lists go in as a struct and the indices come back as one, so a
// generated writer and a generated reader carry them and no host packs a card
// byte of its own (the wasm entry used to take three runs of wire bytes and
// hand back a run of index bytes, a layout only a comment described).
//
// THE CARDS ARE READ THE WAY THAT WIRE READ THEM, because that is what every
// caller of the byte entry was getting and a release decision must not move
// with the plumbing: the hidden card (-1/-1) stays hidden, and so matches
// nothing; every other card is clamped onto the deck (suit 0.., value
// 1..ACE_VALUE). CARD_NONE is not a card of any of these lists and is clamped
// like any other off-deck value - a caller with no card leaves it out.
//
// Returns the release count, or ANIM_ECAP for a count past its array /
// ANIM_EBADARG; `out->n` is 0 on a refusal.
typedef struct {
    uint8_t n_opt, n_table, n_named;
    Card    opt[ANIM_MAX_CARDS];            // the local player's pending cards
    Card    table[ANIM_MAX_TABLE_INPUT];    // what the authoritative table shows
    Card    named[ANIM_MAX_TABLE_INPUT];    // every card this broadcast's events name
} AnimStaleAsk;
typedef struct {
    uint8_t n;
    uint8_t release[ANIM_MAX_CARDS];        // INDICES into AnimStaleAsk.opt
} AnimStaleRelease;
_Static_assert(ANIM_MAX_CARDS <= 255 && ANIM_MAX_TABLE_INPUT <= 255,
               "an AnimStaleAsk count, and a release index, is one byte");
int anim_stale_optimistic_ask(const AnimStaleAsk *q, AnimStaleRelease *out);

// A pending optimistic attack/cover, for the revert decision below.
typedef struct {
    Card card;
    int  is_cover;   // 1 if a COVER (the defender's own play - excluded from the
                     //   attack-capacity rule)
} AnimPending;

// The final personalized state fields the capacity rule reads (a whole game is
// not needed - only these scalars).
typedef struct {
    int defender;                 // seat, or ANIM_SEAT_NONE if undefined
    int n_players;
    int hand_length[MAX_PLAYERS];
    int final_uncovered_attacks;  // table_battles with no defense, in the final state
} AnimFinalState;

// The three-way verdict of anim_resolve_unconfirmed_attack_covers, each a subset
// of the pending cards. Indices into the caller's `pending` array.
typedef struct {
    int n_revert; int revert[ANIM_MAX_CARDS]; // fly back to hand (never accepted)
    int n_merge;  int merge[ANIM_MAX_CARDS];  // keep + merge (not yet confirmed)
    int n_clear;  int clear[ANIM_MAX_CARDS];  // was accepted then swept off; drop
                                              //   tracking, NO revert animation
} AnimResolve;

// The "my optimistically-played attack/cover is not (yet) on the authoritative
// table" decision. This is
// the hardened fix for the "card jumps to the table, snaps back to my hand, then
// re-appears" flicker.
//
// THE DECISION IS anim_conflict_verdict's, under ANIM_TRANSPORT_SERVER. What is
// left here is marshalling: the broadcast's cards become the same facts an
// arriving chain builds (the swept set is what the stream MOVES, the
// authoritative table is what it VOUCHES for), the capacity scalars become an
// AnimServerHope, and the three verdicts become the three index sets this
// caller speaks. A KEEP the server table already shows is in NO set - it needs
// no merging, and the per-event dedup upstream owns it.
//
//   events[n_events]   the broadcast's events (type + cards; the clear set is the
//                      union of pickup/cards_to_trash cards)
//   server_table[...]  the authoritative table cards this broadcast shows
//   fin                the final personalized state's scalars
// Returns ANIM_EOK, ANIM_EBADARG (NULL out / bad counts / a pending card with no
// identity), or ANIM_ETRANSPORT if no transport has been set.
int anim_resolve_unconfirmed_attack_covers(const AnimPending *pending, int n_pending,
                                           const Card *server_table, int n_server_table,
                                           const AnimEvent *events, int n_events,
                                           const AnimFinalState *fin,
                                           AnimResolve *out);

// ---- the conflict model ---------------------------------------------------
//
// WHAT HAS TO LEAVE A BOARD THAT NO MOVE TOOK OFF IT: a staged move an arrival
// overrides, a sequence a newer arrival supersedes. The board REVERSES those
// motions before it plays anything else - the cards fly back the way they came,
// tinted red - and only when it stands at a state the newest chain vouches for
// does that chain animate forward. Never a cut, never a snap.
//
// The verdict is per card and asks one thing: does the arriving chain account
// for the card being where the doomed motion put it?
//
//   CLEAR   the chain's own stream moves the card. Its forward replay animates
//           it, so a red flight first is the "I put a card down, someone picked
//           it up, and it flew back to my hand" flicker.
//   KEEP    the card stands at its post spot on the board the chain OPENS on
//           and the chain does not move it. The chain itself is its
//           confirmation; flying it home only for the incoming board to snap it
//           back is that same flicker one board later.
//   REVERT  nothing in the newest truth accounts for it. Unsent staged cards
//           are the canonical case - no other device ever saw them.
//
// PRECEDENCE IS THE RULE, not an implementation detail: CLEAR is tested BEFORE
// the standing sets, because a card the incoming stream moves may also stand on
// its opening table - a pickup's cards do by definition - and a red flight
// first is the flicker.
//
// A masked back is KEPT: it has no identity to conflict on and no per-card view
// to fly back from, having landed INTO a badge. So is anything that went to a
// POOL (the discard pile, the deck, an opponent's badge), because conjuring a
// ghost back OUT of a pile is how the "deal from the pile onto the table" class
// of bug happens.
//
// ONE RULE, TWO TRANSPORTS. anim_resolve_unconfirmed_attack_covers below is no
// longer a second rule: it marshals a server broadcast's inputs into these same
// facts and buckets these same verdicts. Everything above - the precedence, the
// standing sets, the pool and masked-back rules, the reversal's order - is
// identical in both transports. What differs is one question, asked only after
// both tests have failed: is "not accounted for" CONCLUSIVE? A chain is
// complete and totally ordered, so yes. A server broadcast is a partial delta,
// so no, and the server asks its own extra question (AnimServerHope) before
// concluding. See docs/ANIMATION_CORE_C.md.

// The verdict.
#define ANIM_CONFLICT_REVERT 0
#define ANIM_CONFLICT_KEEP   1
#define ANIM_CONFLICT_CLEAR  2

// Where a doomed motion PUT its card - which side of the arriving board the
// standing check reads. POOL is a destination with no persistent per-card view.
#define ANIM_DEST_TABLE   0
#define ANIM_DEST_MY_HAND 1
#define ANIM_DEST_POOL    2

// A motion whose card has no identity (a viewer-masked back), and the same
// sentinel in a card-id list.
#define ANIM_CARD_NONE (-1)

// The three sets a verdict reads, as dense-id bitsets (card_to_id, 0..51 - a
// deck fits a u64, so the sets need no allocation and no hashing).
typedef struct {
    uint64_t incoming_moved;    // identities the arriving stream itself moves
    uint64_t table_at_open;     // identities standing on its opening table
    uint64_t my_hand_at_open;   // identities in MY hand on that board
} AnimConflictFacts;

// THE ARRIVING STREAM'S SWEEP, derived from its own events: which identities it
// moves, and whether it took the table away.
//
// A pickup or a trash names the cards it carries off, and those are exactly the
// ones a revert would fly home out of somebody else's hand; anything else moves
// nothing this rule cares about. That "pickup or trash" test IS the rule - it
// decides table_cleared, which short-circuits the server transport's hope - so
// it is stated once, here, and every caller derives its facts through it rather
// than restating the two event types.
//
// `moved_out` receives up to `cap` dense ids (a masked back names nothing and is
// dropped). Returns the number written, or ANIM_ECAP / ANIM_EBADARG.
int anim_conflict_sweep(const AnimEvent *events, int n_events,
                        int *moved_out, int cap, int *table_cleared_out);

// Build the facts from what an arrival already carries. `moved_ids` are the
// stream's cards (ANIM_CARD_NONE entries are masked backs, which name nothing
// and are dropped); `open_table` is the opening board's table in the 2-bytes-
// per-battle layout every table in this codebase uses (attack, then its cover
// or ANIM_TABLE_NONE) and BOTH sides stand on it, so a cover is in the set;
// `my_hand_ids` is my hand there. A chain that could not be read passes zero of
// everything, which makes every card REVERT - the honest default, since a chain
// nobody can read vouches for nothing.
// Returns ANIM_EOK or ANIM_EBADARG.
int anim_conflict_facts(const int *moved_ids, int n_moved,
                        const unsigned char *open_table, int n_open_battles,
                        const unsigned char *my_hand_ids, int n_my_hand,
                        AnimConflictFacts *out);

// THE SERVER TRANSPORT'S EXTRA QUESTION, as the scalars that answer it: after
// the shared tests have failed, could this card still be accepted? Only read
// under ANIM_TRANSPORT_SERVER, where it is REQUIRED - a NULL there is
// ANIM_EBADARG, because a broadcast that cannot say is not a broadcast that
// says no. Ignored entirely under ANIM_TRANSPORT_CHAIN.
typedef struct {
    int is_cover;         // the defender's own play - the capacity rule is an
                          //   ATTACK rule (game.c handle_attack) and excludes it
    int table_cleared;    // a pickup or trash took the table away; a card the
                          //   sweep did not name never reached it
    int pending_attacks;  // my still-unconfirmed attacks, covers excluded
    int defender_hand;    // the defender's hand in the final state
    int final_uncovered;  // uncovered attacks the final state shows
} AnimServerHope;

// The verdict for one card. `card_id` is a dense id, or ANIM_CARD_NONE for a
// masked back. `hope` is the server transport's extra inputs (see above); pass
// NULL under the chain transport. Returns ANIM_CONFLICT_*, ANIM_EBADARG, or
// ANIM_ETRANSPORT when no transport has been set.
int anim_conflict_verdict(int card_id, int dest, const AnimConflictFacts *facts,
                          const AnimServerHope *hope);

// Which KIND of place an event's cards went, for the verdict above. Placements
// land on the table; my own draws and pickups land in my hand; everything else -
// an opponent's draw or pickup, a discard sweep, the no-flight notices - lands
// in a pool. An unrecognised type is a pool.
int anim_conflict_dest(int event_type, int seat, int my_seat);

// One motion a doomed sequence actually made, as this rule sees it: which card
// it moved and what kind of place it put it. The FLIGHT is the caller's - rects
// and angles are rendering.
typedef struct {
    int card_id;   // dense id, or ANIM_CARD_NONE for a masked back
    int dest;      // ANIM_DEST_*
} AnimConflictMotion;

// A superseded sequence's motions arrive grouped as it flew them (one group per
// parallel step). Sized like the streams that produce them: ANIM_MAX_BEATS
// groups, and no more motions than a whole sequence's cards.
#define ANIM_MAX_CONFLICT_GROUPS  ANIM_MAX_BEATS
#define ANIM_MAX_CONFLICT_MOTIONS 256

typedef struct {
    // Per input motion, in input order.
    int           n_verdicts;
    unsigned char verdicts[ANIM_MAX_CONFLICT_MOTIONS];
    // The reversal: which motions fly back, in which order, in which steps.
    // `order` holds motion indices with the steps laid end to end, and
    // step i owns step_count[i] of them starting at the running sum.
    int n_steps;
    int step_count[ANIM_MAX_CONFLICT_GROUPS];
    int n_order;
    int order[ANIM_MAX_CONFLICT_MOTIONS];
} AnimConflictPlan;

// THE REVERSAL'S SHAPE. Chain transport only - it reverses motions the caller
// already knows are doomed, which is a thing only a total order can know, so it
// passes no AnimServerHope and a SERVER-transport call is ANIM_EBADARG.
// `group_sizes` slices `motions` in the order they flew.
// Steps come back in REVERSE group order - the cards travel back the way they
// came, last motion first - each group staying one parallel step, and a group
// no motion reverts is DROPPED rather than played as a beat of silence.
// Returns the step count, or ANIM_EBADARG / ANIM_ECAP.
int anim_conflict_reversal(const AnimConflictMotion *motions, int n_motions,
                           const int *group_sizes, int n_groups,
                           const AnimConflictFacts *facts,
                           AnimConflictPlan *out);

// THE ORDER ALONE, for a caller that already holds the verdicts.
//
// THE DECISION IS TRANSPORT-DEPENDENT AND THE ORDER IS NOT, which is the whole
// reason this is a second entry rather than a flag on the first. Deciding that
// a card is doomed from silence is a thing only a total order can do, so
// anim_conflict_reversal refuses a SERVER-transport call; but "the cards travel
// back the way they came, last group first, and a group nothing reverts is
// dropped rather than played as a beat of silence" is a fact about a reversal,
// not about how its doom was learned. A server client reaches the same order by
// asking anim_conflict_verdict per card first - which it must do anyway, since
// only that entry asks the AnimServerHope - and handing the verdicts here.
//
// `verdicts` is n_motions of ANIM_CONFLICT_*, in the order the motions flew,
// sliced by `group_sizes` exactly as above; passing `out->verdicts` back in is
// explicitly allowed. Returns the step count, or ANIM_EBADARG / ANIM_ECAP.
int anim_reversal_order(const unsigned char *verdicts, int n_motions,
                        const int *group_sizes, int n_groups,
                        AnimConflictPlan *out);

// THE SAME QUESTION AS ONE VALUE (see AnimStaleAsk for why): the verdicts and
// the groups go in through a generated writer and the AnimConflictPlan is read
// where it lies, so the host slices `order` by `step_count` and knows no byte
// of either. The arrays are the widths anim_reversal_order takes, so they are
// handed straight to it and every refusal is its own: a count past its array is
// ANIM_ECAP, exactly as above. `out` is left with no steps on any refusal, so a
// reader that ignored the return code plays nothing rather than the previous
// question's answer.
typedef struct {
    uint16_t n_motions;
    uint8_t  n_groups;
    uint8_t  verdicts[ANIM_MAX_CONFLICT_MOTIONS];   // ANIM_CONFLICT_*, in flight order
    int      group_sizes[ANIM_MAX_CONFLICT_GROUPS];
} AnimReversalAsk;
_Static_assert(ANIM_MAX_CONFLICT_MOTIONS <= 65535 && ANIM_MAX_CONFLICT_GROUPS <= 255,
               "an AnimReversalAsk count fits its field");
int anim_reversal_order_ask(const AnimReversalAsk *q, AnimConflictPlan *out);

// ---- the board's own sets and small rules ---------------------------------
//
// THE VEIL, THE HAND, THE TABLE AND THE END SCREEN, lifted whole out of
// ios/FoolishKit/Boards/MessageTableView.swift where they were the last pure
// statics on the view. iMessage is the spec, so these ARE the rule; a client
// that draws the same board on another screen asks here rather than re-deriving.
//
// CARD SETS ARE u64 BITSETS over dense ids (card_to_id, 0..51), the
// representation AnimConflictFacts already uses: a deck fits in 64 bits, so
// membership is a shift and an and, and there is nothing to allocate. A card
// that is not in the deck - a viewer-masked back - has no bit, which is the
// same thing the conflict model says about it: a back has no identity to veil.
//
// ORDERED lists of cards cross as arrays of those same ids, because the fan
// places cards by INDEX and order is the whole point of the rule.

// ---- the veil ----
//
// Four sets are what the veil answers, and everything else about it is state
// (upstream) or a view (downstream).
//
//   veiled            every card the board must render as not-yet-there
//   flying            the ones whose flight is playing THIS INSTANT
//   hand_slot_deferred which veiled hand cards reserve no fan width yet
//   fan               which veiled cards the fan draws nothing for
//
// THREE SOURCES, UNIONED, deliberately not "whichever is up": the animator's
// own hidden set, an arriving replay the board has not begun to animate, and
// the cards THIS live move just put in my hand. `has_my_hand` false takes the
// third source out entirely - that is a spectator, or a board with no view yet,
// and neither has a fan to veil.
uint64_t anim_veil_veiled(uint64_t hidden, uint64_t pending_open,
                          int has_hand_before, uint64_t hand_before,
                          int has_my_hand, uint64_t my_hand);

// "IN THE AIR RIGHT NOW": hidden \ pre_hidden. A pre-hide puts a card in both
// sets and the opening of its own step takes it out of pre_hidden alone, so the
// difference is exactly the flights that are playing.
uint64_t anim_veil_flying(uint64_t hidden, uint64_t pre_hidden);

// Which veiled hand cards reserve NO fan width yet: everything veiled except
// the card whose flight is playing (it needs a real landing frame) and except a
// HELD-BACK card, which is the one veiled card the fan does draw. Without the
// holdback term the fan drops the very cards the holdback exists to keep on
// screen and the hand renders closed.
uint64_t anim_veil_hand_slot_deferred(uint64_t veiled, uint64_t flying,
                                      uint64_t holdback);

// Which veiled cards the fan draws nothing for. A held-back card is veiled so
// its TABLE copy stays invisible until its ghost lands; the hand must un-veil
// its own copy or the fan reserves a slot and draws a gap. INVARIANT:
// anim_veil_hand_slot_deferred is a subset of this - the fan never withholds a
// slot from a card it is drawing.
uint64_t anim_veil_fan(uint64_t veiled, uint64_t holdback);

// What the battle grid is told, once the caller knows WHICH table it is
// drawing. The two branches answer with different state rather than a different
// filter over one, and that is the point: a picked-up card lives in the hand
// AND on the sweeping grid in the same paint, so honouring the hand veil there
// would take the table copy away before its own flight ever lifted it.
void anim_veil_grid(int sweeping, uint64_t veiled,
                    uint64_t swept_flown, uint64_t sweep_unplaced,
                    uint64_t sweep_arriving, uint64_t flying,
                    uint64_t *out_hidden, uint64_t *out_flying);

// WHAT THE PRE-BOUT GRID IS STILL WAITING FOR: of everything a replay PLACES,
// the cards that grid actually holds a slot for. Both callers are the same
// board a paint apart - the one that renders the pending table before the
// sequence starts, and the setter that starts it - and a board that answered
// this only at the second one drew a bout-ending cover already lying on its
// attack, so the pair opened TILTED and had to straighten before the cover flew
// in. A card the grid has no slot for is not "un-arrived", it is elsewhere:
// intersecting is what keeps a pickup's hand-bound cards out of the sweep's veil.
uint64_t anim_veil_sweep_unplaced(uint64_t placed, uint64_t table);

// WHAT A FINISHING SEQUENCE OWES THE BOARD. The newest sequence is the last one
// standing, so it reveals its own opens and every orphan handed to it. A
// SUPERSEDED one reveals nothing - its replacement has pre-hidden cards of its
// own it has not flown yet - but must pass its opens ON, because opening a slot
// takes a card out of the pre-hidden set and the blanket net can no longer
// reach it.
void anim_veil_teardown(uint64_t opened, uint64_t orphaned, int is_newest,
                        uint64_t *out_reveal, uint64_t *out_carry);

// WHAT A NEW PLAY OWES THE ONE IT REPLACES. The pending-placement ledger holds
// one slot, so a play that finds an earlier one still standing must take that
// veil down before raising its own; nothing else ever will. The cards the new
// play is placing are the exception - revealing those first would flash them
// back into the fan.
void anim_veil_handover(uint64_t standing, uint64_t placing,
                        uint64_t *out_reveal, uint64_t *out_veil);

// IS THERE A REPLAY THE BOARD HAS NOT STARTED? The window the veil is up for.
// Both halves matter: a pending flag with no events veils nothing, and events
// with the flag down belong to a replay already running, whose veil is the
// animator's. Ignoring the flag makes the veil never lift.
int anim_veil_unstarted_replay(int replay_pending, int n_events);

// THE HOLDBACK'S RESCUE. A teardown owns the holdback only if the holdback was
// armed no later than the veil that teardown raised; one armed AFTER belongs to
// the sequence that replaced this one and must survive. Equal epochs ARE the
// same sequence, so this is <= and not <.
int anim_holdback_is_mine(int armed_at, int teardown_at);

// THE SELECTION MAY ONLY EVER NAME CARDS THAT ARE IN MY HAND. A plain toggle
// was true by accident until a played card stayed DRAWN in the fan while its
// replay flew: tapping it inserted an identity the kernel hand no longer held,
// the move was never playable, and the identity stayed for the life of the
// board with the action bar gated off it. Stale ids are swept whatever the tap
// was for, so the bad state is not representable at all.
uint64_t anim_selection_after_tap(uint64_t selection, int card_id, uint64_t hand);

// ---- the hand's layout ----

// Does this step put a card from a hand onto the table?
int anim_is_placement(int event_type);

// ...and is it MINE? The seed for the holdback: a placement by any other seat,
// and every non-placement step, moves nothing out of my hand. A seatless viewer
// (a spectator, my_seat < 0) places nothing - the kernel spends -1 on "no
// particular player" too, so the comparison has to be asked and not assumed.
int anim_is_my_placement(int event_type, int seat, int my_seat);

// WHAT THE FAN IS ASKED TO LAY OUT: my hand, plus whatever an open replay is
// still holding back. A held-back card appears ONCE, and a card the kernel hand
// already contains is never doubled by it - the fan places by index, so a
// duplicate identity is two cards in one slot. Writes at most n_hand + n_held
// ids and returns the count, or ANIM_ECAP / ANIM_EBADARG.
int anim_fan_cards(const unsigned char *hand, int n_hand,
                   const unsigned char *held, int n_held,
                   unsigned char *out, int cap);

// How many cards the fan LAYS OUT: the hand it is really given, minus the deals
// still deferring their slot. Returns the count or ANIM_EBADARG.
int anim_laid_count(const unsigned char *hand, int n_hand,
                    const unsigned char *held, int n_held, uint64_t deferred);

// THE ARRAY THE FAN IS ACTUALLY GIVEN, in the order it draws. `deferred` drops
// out first; then the local arrangement decides: ids `order` knows keep their
// relative order from it, ids it does not know append in kernel order, and
// stale or repeated entries in `order` fall out by construction. `order` is a
// grow-only memory of where cards have sat, so it names cards that are not in
// the hand at all. Returns the count written, or ANIM_ECAP / ANIM_EBADARG.
int anim_hand_laid_out(const unsigned char *cards, int n_cards, uint64_t deferred,
                       const unsigned char *order, int n_order,
                       unsigned char *out, int cap);

// THE SAME ARRAY FOR A HAND THAT HAS FACE-DOWN SLOTS IN IT. An
// ANIM_TABLE_UNKNOWN entry is a card that is there and has no dense id - a
// back the caller cannot name - and it is the one thing the rule above cannot
// express, because everything it decides it decides by identity.
//
// THREE IMPLEMENTATIONS OF THIS SHIPPED ON THE WEB, and that is what this
// closes. mergeReplayHandOrder (src/components/ReplayScreen.tsx) reconciled
// backs BY COUNT over a `(Card | null)[]`; displayedHand
// (src/state/clientReconcile.ts) reconciled BY KEY and had no way to hold a
// back at all; anim_hand_laid_out took dense ids only. So one rearrangement
// scrubbed through a replay and played live could produce two different
// arrays, which is the hand-order divergence the iMessage work found.
//
// A BACK IS RECONCILED BY COUNT, because it has no identity to be stale
// about: each ANIM_TABLE_UNKNOWN in `order` consumes one of the hand's backs
// while any are left, and the extras fall out. Everything else is the rule
// above, unchanged - stale and repeated known ids drop out, deferred cards
// reserve nothing, and the hand's leftovers append in kernel order. A hand
// with no backs in it gets the identical answer from both entries.
// Returns the count written, or ANIM_ECAP / ANIM_EBADARG.
int anim_hand_laid_out_masked(const unsigned char *cards, int n_cards, uint64_t deferred,
                              const unsigned char *order, int n_order,
                              unsigned char *out, int cap);

// THE SAME QUESTION AS ONE VALUE, IN CARDS (see AnimStaleAsk for why). The
// rule above speaks in bytes - a dense id, or a sentinel - and a host does not:
// it holds cards, and a slot it cannot name. So the alphabet is translated
// HERE, both ways, and no host carries ANIM_TABLE_UNKNOWN or a dense id.
//
//   in    CARD_NONE          a slot the caller cannot name -> ANIM_TABLE_UNKNOWN
//         the hidden card    (-1/-1) -> ANIM_TABLE_NONE, which has no bit and
//                            so drops out: a back is CARD_NONE here, and a
//                            card that merely has no face is not a back
//         any other card     clamped onto the deck (suit 0.., value
//                            1..ACE_VALUE), then its dense id
//   out   ANIM_TABLE_UNKNOWN -> CARD_NONE; a dense id -> its card
//
// That is the byte entry's reading of the same hands, kept on purpose: the web
// reached it through the wire's card byte, which clamped and which spelled the
// hidden card 0xFE - the same byte as ANIM_TABLE_NONE.
// Returns the count laid out, or ANIM_ECAP for a count past MAX_HAND_SIZE /
// ANIM_EBADARG; `out->n` is 0 on a refusal.
typedef struct {
    uint64_t deferred;               // dense-id bits: deals still holding their slot back
    uint8_t  n_cards, n_order;
    Card     cards[MAX_HAND_SIZE];   // the hand, in kernel order
    Card     order[MAX_HAND_SIZE];   // the viewer's preferred arrangement
} AnimHandAsk;
typedef struct {
    uint8_t n;
    Card    cards[MAX_HAND_SIZE];
} AnimHandLaid;
_Static_assert(MAX_HAND_SIZE <= 255, "an AnimHandAsk count is one byte");
int anim_hand_laid_out_ask(const AnimHandAsk *q, AnimHandLaid *out);

// ---- the table under the sweep ----

// A cell holding a card the caller cannot NAME - not an empty cell, which is
// ANIM_TABLE_NONE, but a card that is there and has no dense id. It contributes
// no bit, and on the INNER side of the subset test below it refuses outright: a
// card nothing can name is a card no table can be shown to account for, and
// this rule exists to guarantee a sweep never drops one.
#define ANIM_TABLE_UNKNOWN 0xFF
// Both sentinels must stay OFF the deck: anim_table_card_ids reads every cell
// through the same id-to-bit step and lets the range check answer for them, so
// a sentinel that ever landed inside 0..51 would name a real card.
_Static_assert(ANIM_TABLE_NONE >= 52 && ANIM_TABLE_UNKNOWN >= 52,
               "a table sentinel must not be a card");

// The identities a battle table holds - each attack, and its cover where it has
// one. `table` is the 2-bytes-per-battle layout every table here uses (attack,
// then its cover or ANIM_TABLE_NONE).
uint64_t anim_table_card_ids(const unsigned char *table, int n_battles);

// Does `outer` account for every card on `inner`? The one subset test two
// table choices rest on, so "accounts for every card on it" cannot come to mean
// two different things. An ANIM_TABLE_UNKNOWN cell on the inner table is never
// accounted for.
int anim_table_covers(const unsigned char *outer, int n_outer,
                      const unsigned char *inner, int n_inner);

// Should a bout-ending cover sweep off the KERNEL's covered table rather than
// the one the board already holds? Only when that table is a real board the
// kernel had (`paired`), is not empty, and accounts for everything the live
// sweep already holds. The live sweep is the real prior view and is never wrong
// about which cards were on the table; the swap is only ever earned by ADDING
// the cover to it. The `paired` test is not redundant with the subset one: a
// pickup reconstructed flat, one cell per card, names exactly the same cards in
// a shape nobody vouched for, and the grid animates every card into its new
// cell before anything flies off it.
int anim_covered_sweep_accepts(int paired,
                               const unsigned char *pre, int n_pre,
                               const unsigned char *cur, int n_cur);

// WHICH TABLE THE GRID PAINTS, and whether it is a sweep. Three sources: the
// row an open replay has not started animating yet, the live table, and the
// sweep a move of my own captured synchronously.
//
// THE PENDING ROW OUTRANKS THE LIVE ONE, and the header used to say the
// opposite - "the answer turns on emptiness alone", live winning whenever it
// held anything. That was the bug written down as the rule. A pending row
// exists in exactly one window: an arrival or a cold open has published its
// view and the sequence that animates the move has not begun. In that window
// the live table is the board one move AHEAD of anything the player has been
// shown, so painting it is painting the future. It only ever looked right
// because a move that ends a bout empties the live table and lost the tie by
// being empty; a pass or a throw-in won it and opened the row already
// rearranged.
//
// LIVE STILL OUTRANKS THE SWEEP, unchanged: a bout-ending cover of my own sets
// the sweep synchronously in `play`, a paint before `apply` publishes the empty
// table, and for that one paint the live table is the newer truth.
//
// `out_sweeping` is about the row's DIRECTION, not about which source won it. A
// pending row is a sweep only when the move empties the table - which is what a
// live table with nothing left on it says. An addition's pending row is not
// sweeping: nothing is leaving it, and telling the grid otherwise swaps the
// veil it filters by (anim_veil_grid) for the sweep's two sets and hides the
// row it was asked to draw. Returns ANIM_SHOWN_*; `out_sweeping` may be NULL.
#define ANIM_SHOWN_NONE    (-1)
#define ANIM_SHOWN_LIVE      0
#define ANIM_SHOWN_SWEEP     1
#define ANIM_SHOWN_PENDING   2
int anim_shown_table(int n_live, int n_sweep, int n_pending, int *out_sweeping);
// The same choice, given the rows. With `hold_leaving` set, a sweep that holds
// every card of a non-empty live table AND at least one more is cards on their
// way OFF a table that stays (an undone throw-in or cover, a retraction), and
// the sweep is drawn - as a sweep, so each card is hidden by its own flight
// rather than by the live veil. `hold_leaving` 0 is `anim_shown_table`.
int anim_shown_table_rows(const unsigned char *live, int n_live,
                          const unsigned char *sweep, int n_sweep,
                          int n_pending, int hold_leaving, int *out_sweeping);

// THE PASS PREVIEW'S EMPTY SLOT. While a card is dragged to pass, the table
// opens the slot it will land in and the pairs slide aside for it. Owner, on
// the pass: "the worst". Filmed, the pairs moved three times for one pass:
//   - the finger crossing a pair turns the drop into a cover the kernel refuses,
//     the preview goes, the slot closes and the pairs slide back - then open
//     again the moment the finger is past it (ANIM_PASS_STICKY keeps the slot
//     for the rest of that drag instead);
//   - the finger lifts, the drag state goes, the slot closes and the pairs head
//     back to the two-pair centre - until the kernel publishes the pair a beat
//     later and they turn round (ANIM_PASS_HOLD keeps the slot from the release
//     until the table has the new pair, which then takes the slot's place with
//     nothing moving).
// `previewing`: a pass preview right now. `seen_this_drag`: one was shown
// earlier in this drag. `over_dead_pair`: the finger is over a pair it can
// make no legal move onto. `held_at`: the table's pair count when a pass was
// released, or negative for none. Returns 1 to show the slot.
#define ANIM_PASS_HOLD   1
#define ANIM_PASS_STICKY 2
int anim_pass_slot_shown(int previewing, int dragging, int seen_this_drag,
                         int over_dead_pair, int held_at, int n_battles, int rules);

// ---- the end screen ----

// THE FINISH ORDER: rank 1 is the first player out, counting up to the fools
// last. `elimination` is first-out first. `game_over` is negative while the
// game is still running, and otherwise a fool's seat (game.h game_done): then
// EVERY seat the elimination does not name is a fool and takes the last place,
// by seat - the one seat still holding cards after a game lost on cards, every
// seat still in after a repetition draw (game.h game_fools). The last place is
// the seat count, so a row knows it is a fool without consulting the list, and
// the fools of a draw share it.
typedef struct {
    int place;    // 1..total
    int seat;
    int is_you;   // seat == my_seat; a spectator (my_seat < 0) owns no row
} AnimFinishRow;

int anim_finish_rows(const unsigned char *elimination, int n_elim,
                     int game_over, int n_players, int my_seat,
                     AnimFinishRow *out, int cap);

// THE SAME QUESTION AS ONE VALUE (see AnimStaleAsk for why): the list and the
// three scalars in, the rows out, each through a generated writer or reader.
// A seat count no table has (negative, or past MAX_PLAYERS) and a list longer
// than a table are ANIM_EBADARG; `out->n` is 0 on a refusal.
typedef struct {
    int     game_over;                   // a fool's seat, negative while the game runs
    int     n_players;
    int     my_seat;                     // negative for a spectator
    uint8_t n_elim;
    uint8_t elimination[MAX_PLAYERS];    // first out first
} AnimFinishAsk;
typedef struct {
    uint8_t       n;
    AnimFinishRow rows[MAX_PLAYERS + 1]; // everyone out, then the fools
} AnimFinish;
int anim_finish_ask(const AnimFinishAsk *q, AnimFinish *out);

// WHAT THE END OF THE GAME SOUNDS LIKE to the viewer `q->my_seat` (negative for
// a spectator), asked with the SAME question as the finish order, so the sound
// and the list can never disagree about who the fool is: ANIM_CUE_FOOL when the
// viewer is a fool, ANIM_CUE_FINISH for everyone else (a spectator included),
// ANIM_CUE_NONE while the game is still running. The fools are anim_finish_rows'
// - every seat the elimination does not name - so a REPETITION DRAW, where
// every seat still in is a fool, sounds FOOL to each of them and FINISH to the
// seats that went out before it. A NULL ask, or one anim_finish_ask would
// refuse, is NONE: no end is sounded off a question no screen could draw. The
// host strikes it as the results come up.
int anim_finish_cue(const AnimFinishAsk *q);

// WHAT THE BOARD'S OWN CHROME DRAWS, end screen included.
//
// The ranked list takes the BOARD's place when the game is over and the last
// flight has landed (`results_shown`, the host's beat - the board stays the
// stage until then). But a host draws its chrome - my own fan, the action
// pills, Undo, the settings and help squares, my role mark - in layers that
// sit OVER whatever fills the board's box, so swapping the board for the list
// does not take any of them away. Each one has to be told, and asking each
// piece separately is how they drifted: the role mark learned it once (a lone
// shield over an empty table), and the fool's hand did not - owner: "the last
// players (the fools) cards are still seen in the end 'game over' screen... it
// also blocks the 'new game' button". At four players the squares sat on the
// fool's own row of the list as well.
//
// So ONE answer for all of it. On the end screen nothing of the board's draws:
// not the hand (only the fool still holds cards, and none of them can be
// played), not a pill or Undo (the ending move, while it is staged, is taken
// back with the bubble's X like any staged move), not the squares (the corners
// are the list's). Before the end screen everything draws as it did; a
// spectator holds no seat and so wears no mark of their own.
//
// `rules`: ANIM_CHROME_RULE_CLEAR_ON_RESULTS is the end-screen half, so a host
// can put the old screen back behind a flag. Without it the chrome draws over
// the list exactly as it used to; the RESULTS bit and the role mark's gate are
// the same either way, because those were already right.
#define ANIM_CHROME_HAND      (1u << 0)   // my own fan
#define ANIM_CHROME_PILLS     (1u << 1)   // the action column (Attack, Cover, Pass, Take, Good)
#define ANIM_CHROME_UNDO      (1u << 2)   // the Undo pill's slot
#define ANIM_CHROME_SQUARES   (1u << 3)   // settings + help
#define ANIM_CHROME_SELF_MARK (1u << 4)   // my own shield / sword / check
#define ANIM_CHROME_RESULTS   (1u << 5)   // the ranked list in the board's place
#define ANIM_CHROME_RULE_CLEAR_ON_RESULTS 1
unsigned anim_board_chrome(int is_over, int results_shown, int spectating, int rules);

// ---- who may say what the badges are showing ----
//
// The shown deck/discard/hand counts, the out badges and the role marks belong
// to whoever is ANIMATING: a running sequence freezes them to the board before
// its move and walks them forward one step per landing flight. A caller that is
// not that sequence must not write them, or every badge snaps to a value the
// cards on screen have not earned and the stream's next step puts it back.
// Only a bystander ever stands down; the other three claims are the owner in
// one of its three shapes, and guarding the owner's own advance would freeze
// every badge for the life of the board.
#define ANIM_CLAIM_SEQUENCE   0   // the running sequence, advancing its own ledger
#define ANIM_CLAIM_ARMING     1   // seeding a ledger for a sequence about to start
#define ANIM_CLAIM_HAND_OFF   2   // a role hand-off, which flies what it changes
#define ANIM_CLAIM_BYSTANDER  3   // everybody else
int anim_shown_ledger_allows(int claim, int sequencing);

// ---- the SURFACE plan: how an open lobby takes an arriving chain ----------
//
// 1.1(56), owner: "LOBBY DID NOT UPDATE LIVE! ... I think it should fade from
// lobby to the game in this case", and then on what that means when one text
// carries more than one action:
//
//   "it should snap to the state where there are two or whatever people in the
//    lobby, wait a bit, then fade. If they only join, and send a join text,
//    just snap to the state where they are in the lobby and do nothing else."
//   "if they only send a text that changes the passing/nonpassing while
//    remaining in the lobby, then just snap to that. But if they join, then
//    change the passing/nonpassing ... a snap to the state where they are in
//    the game, then a pause, then a snap to the state where the
//    passing/nonpassing checkbox changes"
//
// ONE LOOP, NOT FIVE BRANCHES. Every action the arriving envelope carries is its
// own beat, laid end to end with a rest between them, and the only thing that
// varies per beat is which idiom the platform renders it with:
//
//   ANIM_SURFACE_ROSTER   somebody sat down (or the roster changed in a way
//                         that cannot be decomposed)          -> a SNAP
//   ANIM_SURFACE_RULES    the table's rules moved              -> the checkbox TURNS
//   ANIM_SURFACE_BOARD    the game is dealt, the lobby ends    -> a FADE
//
// The ORDER is not a choice this file makes - it is what a lobby makes possible.
// A message comes from ONE participant: they may seat themselves (or get up)
// once, they must hold a seat to move the rules, and Start deals the roster it
// is handed. So a roster action is never later than a rule change and a start is
// never anything but last. ONE TEXT can therefore carry five streams, which are
// the five the owner enumerated: roster; rules; roster then rules; roster then
// start; start. Note that TWO of them end in the LOBBY - a stream that begins
// with a roster snap is not on its way to the table, and the plan says so by
// simply having no BOARD beat.
//
// THERE IS A SIXTH, and it is reachable only from a STALE SURFACE: roster, then
// rules, then start. No single text can be it, because whoever moves the rules
// is barred from starting (msg_wire.h `msg_lobby_offered`) - but a surface that
// was open and fell behind is diffed against WHAT IS ON SCREEN, not against the
// previous message, so two texts collapse into one stream and all three beats
// play. Owner, asked directly: "compose some stream of snap/rotate/fade if you
// need to." Nothing here special-cases it; it falls out of laying the actions
// down in the only order they can have happened in, which is why the composition
// is written as three independent `if`s rather than as a table of five.
//
// A REVERSAL IS NOT A SEVENTH CASE. 1.1(68), owner: "if I X on the staged
// bubble ... it should 'fade back' to the lobby state it was in previously",
// "if i leave, it stages a bubble. then if I X on that bubble, it should snap
// me back in. and same for toggling passing, it should 'unrotate'."
//
// Three idioms, and they are the three above - so undoing a staged lobby action
// is this same function asked the other way round: `showing` is the surface the
// draft produced and `arriving` is the chain the thread still has. A rules
// reversal comes back as a RULES beat and TURNS, a roster reversal as a roster
// SNAP, a start reversal as the LOBBY beat below and FADES. Nothing anywhere
// tracks WHICH action was staged, and that is what makes the owner's no-op rule
// free: "if you toggle, then toggle back, then X the staged, it should detect
// that the resulting state is the same, and do zero animation. same if you
// leave then join AND END UP IN SAME ORDER IN GAME." Two chains that describe
// the same table diff to nothing, and nothing is what plays.
//
// WHY THE TIMING IS HERE rather than in a view. It is the same question every
// other beat in this file answers - how long does this take, and how long do we
// rest before the next - and the same answer, ANIM_TIME_MS, so a lobby's beats
// and a board's beats keep the same pulse. A number typed into a SwiftUI file
// is a second timing policy that nothing compares against the first.
#define ANIM_SURFACE_MAX_BEATS 10

#define ANIM_SURFACE_ROSTER 1
#define ANIM_SURFACE_RULES  2
#define ANIM_SURFACE_BOARD  3
// THE BOARD GIVES WAY BACK TO THE LOBBY, and it is the only beat here that no
// arriving text can produce (msg_wire.h `ended` says why). It is the X on the
// staged bubble: a Start that was staged and never sent is discarded, and the
// surface goes back to the table the thread still has. Owner: "it should still
// 'fade back' to the lobby state it was in previously if I X on the staged
// bubble. kinda like how X on the stage bubble undoes a staged move mid game."
//
// A FADE, because it is the same boundary ANIM_SURFACE_BOARD crosses and an
// idiom is a fact about the CHANGE, not about its direction: a whole surface
// replacing another one looks the same going back. That is the one rule that
// makes every reversal here fall out rather than being written twice - the
// reverse of a delta is the delta computed the other way round, so a rules
// reversal TURNS, a roster reversal SNAPS, and a start reversal FADES, with no
// per-action case anywhere.
//
// ALONE, ALWAYS. A board never showed the roster it is going back to, so there
// is no intermediate lobby to snap on the way; the fade lands on the arriving
// chain entire, which keeps "the last beat IS the adopt" true here too.
//
// The kind names the surface the change is ABOUT rather than its direction:
// `anim_surface_swap` emits it for a lobby APPEARING over the New game screen
// and for that same lobby being discarded again, which are the other two edges
// of the same square.
#define ANIM_SURFACE_LOBBY  4

// HOW a beat arrives. Carried as DATA rather than derived from `kind` by each
// platform: which idiom an action wears is a fact about the action, a C enum can
// say it, and two clients that each mapped kind -> idiom themselves would be two
// places to get it wrong. What is left for a platform is the only part C cannot
// do - the curve, the anchor, the frame-by-frame interpolation.
#define ANIM_TRANSITION_SNAP 0   // it is simply true now; no motion at all
#define ANIM_TRANSITION_TURN 1   // the control that changed rotates out and back
#define ANIM_TRANSITION_FADE 2   // one whole surface cross-fades into another

// WHAT THE CONTROLS DO WHILE A BEAT IS ON SCREEN. Owner, on watching a join
// arrive as Alex, who created the game:
//
//   "i create a game and start out not being able to start the game due to the
//    fact there is only 1 player. Then if vera just joins, it should snap her in
//    and give me the 'start' and 'leave' buttons. If Vera joins and toggles the
//    passing, it should do that, but then rotate the checkbox after a beat. If
//    the game was already startable as there were 2 players in, then it should
//    ONLY snap her in and not affect the buttons. If she joins and starts the
//    game (I believe only possible in 1:1 chats) then we snap her in (NOT
//    AFFECTING ALEXS BUTTONS) and then fade to the game"
//
// THE RULE UNDERNEATH IT: a control must not appear during an intermediate beat
// if a later beat in the same stream is about to take it away. Flashing Start
// and Leave into existence and dissolving the whole lobby half a second later is
// a flicker, and it is what the owner first read as "why does 'start playing'
// become disabled for Alex temporarily".
//
// So: a stream that ENDS IN THE LOBBY lets each beat offer what its own state
// offers - Vera joining really does hand Alex a Start button, and that is the end
// state, so it appears and stays. A stream that ends AT THE BOARD holds the
// controls exactly as the human already had them for its whole length; the roster
// still snaps, because the roster is the thing he asked to see.
//
// Here rather than in a view, under the standing rule: "does this stream continue
// past this beat" is a fact about the stream, and `started` already knows it.
#define ANIM_SURFACE_CONTROLS_LIVE 0   // draw what THIS beat's state offers
#define ANIM_SURFACE_CONTROLS_HELD 1   // draw what the human already had

// The REST between two beats: long enough that the roster which just changed is
// a thing the human read rather than a frame they missed. ANIM_TIME_MS, because
// a beat nobody has to watch a card cross still has to last as long as one.
#define ANIM_SURFACE_HOLD_MS ANIM_TIME_MS

typedef struct {
    int kind;         // ANIM_SURFACE_*
    int transition;   // ANIM_TRANSITION_*
    // WHAT THIS BEAT SHOWS. The roster is always the ARRIVING chain's - a
    // message carries at most one roster action, so there is no intermediate
    // roster to draw - and `passing` is the rule as of this beat, which is the
    // OLD one until the rules beat moves it. The last beat therefore always
    // shows the arriving chain exactly, which is what makes playing the last
    // beat the same thing as adopting it.
    int passing;
    int controls;     // ANIM_SURFACE_CONTROLS_*
    int duration_ms;  // this beat's own motion; 0 is a snap
    int start_ms;     // when it begins, measured from the arrival
} AnimSurfaceBeat;

typedef struct {
    int n;
    int total_ms;     // start_ms + duration_ms of the last beat
    // HOW LONG THE SURFACE MUST BE ON SCREEN before it may be PUT AWAY - which
    // is a different question from how long its beats take, and the one the
    // drawer asks.
    //
    // 1.1(68), owner: "do lobby animation (fade/rotate/snap) THEN collapse. I
    // notice that the leave snap and the collapse also seem to happen at the
    // same time", and then from the device: "i just confirmed the leave snap
    // happens mid collapse."
    //
    // An ARRIVING chain never needs this: nothing is taking the surface away,
    // so the beats are the whole story. A LOCAL tap does - it stages a bubble,
    // and staging collapses the drawer - and for the one case the beats cannot
    // answer: a lone roster snap is folded to NO beats below, because for an
    // arrival the ordinary adopt already is that snap. It is still a thing the
    // human has to be given time to read before the drawer eats it, and
    // total_ms of 0 would say "collapse now".
    //
    // So: 0 when the two chains describe the same surface (nothing changed, so
    // there is nothing to watch - the owner's no-op rule: "if you toggle, then
    // toggle back, then X the staged, it should detect that the resulting state
    // is the same, and do zero animation"), the beats' own length when there
    // are beats, and one REST when the change is real but silent.
    //
    // Here rather than in a view under this file's standing rule: a number
    // typed into a SwiftUI file is a second timing policy that nothing compares
    // against the first.
    int settle_ms;
    AnimSurfaceBeat beats[ANIM_SURFACE_MAX_BEATS];
} AnimSurfacePlan;

// Lay `d` (msg_surface_delta's answer, passed field by field so this file stays
// free of the wire) out as beats. Returns the beat count, which is 0 whenever
// there is nothing to stage - a board taking an arrival, or two envelopes that
// describe the same lobby - and a caller that gets 0 adopts the way it always
// did. Takes its inputs as ints rather than a struct so anim_plan.c keeps no
// dependency on msg_wire.h: rules.wasm builds the wire WITHOUT this file.
// ONE WHOLE-SURFACE CHANGE THE WIRE CANNOT DIFF, and the reason it cannot is
// that one of the two sides is NOT A CHAIN: the New game screen giving way to
// the lobby it creates, and that lobby being discarded again with the X.
//
// 1.1(68), owner, on the audit's U6: "for U6 ... lets prefer fades". Those two
// edges CUT while their mirror images fade, which is the one inconsistency in
// the idiom - a whole surface replacing another one is a FADE, and that is a
// fact about the change, not about which of the two happens to be describable
// as an envelope. `anim_surface_plan` needs two chains to diff and there is
// only one here, so the caller says so by calling this instead; what it must
// NOT do is decide for itself that the change is a fade, or how long it takes.
//
// `passing` only fills the beat's own field, so the plan a client renders has
// the same shape whichever entry produced it. Always exactly one beat.
int anim_surface_swap(int passing, AnimSurfacePlan *out);

// `ended` is msg_surface_delta's other boundary - the surface is a BOARD and the
// arriving chain is its lobby, which only a REVERSAL can be. It outranks
// everything else in the delta: see ANIM_SURFACE_LOBBY.
int anim_surface_plan(int on_a_lobby, int roster_moved,
                      int passing_before, int passing_after, int started,
                      int ended, AnimSurfacePlan *out);

#endif
