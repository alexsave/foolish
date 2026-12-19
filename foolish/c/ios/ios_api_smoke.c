// ios_api_smoke.c - a host-side smoke test for the iOS bridge. NOT part of the
// xcframework; compiled natively (clang) to prove new->legal->apply->state
// round-trips and that a full bot-vs-bot game runs to a fool through the same
// entry points Swift uses. Build/run:
//   clang -O2 -Isrc -Iios/include -Iios/include-bots/CFoolishBots \
//         -DMAX_LOG_PAIRS=64 -DMAX_BATTLES=64 -DMAX_MOVE_CARDS=28 \
//         ios/ios_api_smoke.c ios/ios_api.c ios/ios_bots_api.c <CORE_SRC> -lm
#include "ios_api.h"
// The bot entries are declared in the OTHER header (the split, see ios_api.h):
// this test drives a bot-vs-bot game, so it names them, and a compiler that
// makes an implicit declaration an error - any recent clang - needs this.
#include "ios_bots_api.h"
#include "ios_internal.h" // FioSession: the fresh-session check reads it where it lies
#include "replay.h"   // the codec version this build stamps (-Isrc)
#include "replay_extras.h"
#include "evwire.h"   // the packed event reader - see smoke_walk_frames
#include "msg_wire.h" // MsgHeader: the envelope's header, read where it lies
#include "view.h"
#include "client_table.h"  // PushEvent: the step a push walk hands back
#include "anim_plan.h"     // AnimPlan: the plan, read where it lies
#include "hand_layout.h"   // HandMetrics: the hand's shape, crossing as its structs
#include "ask.h"           // ask_decode: what the server reads of the body the app posts
#include "cue_voice.h"     // CueTakeRow, CueStrike: what a cue plays, read where it lies
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <unistd.h>

static char buf[1 << 16];
// The event stream is read into its own buffer: `buf` still holds the legal
// menu the current move was picked out of.
static char evbuf[1 << 18];

// A PACKED ROSTER (ios_api.h): n_joins(1) then n_joins x {seat, name_len, name}.
// The smoke builds one for every roster it needs.
typedef struct { int seat; const char *name; } SmokeJoin;
static int pack_joins(unsigned char *out, int cap, const SmokeJoin *js, int n) {
    int p = 0;
    if (cap < 1) return -1;
    out[p++] = (unsigned char)n;
    for (int i = 0; i < n; i++) {
        const int nl = (int)strlen(js[i].name);
        if (p + 2 + nl > cap) return -1;
        out[p++] = (unsigned char)js[i].seat;
        out[p++] = (unsigned char)nl;
        memcpy(out + p, js[i].name, (size_t)nl);
        p += nl;
    }
    return p;
}

// From the PACKED legal wire (fio_legal_packed: u32 count, then per move
// {type,n,cards[n],attacks[n]}), build the awire frame for the first pickup(3)/
// good(4) move if present - a real player ends the round rather than piling
// optional attacks - else the first legal move. Returns awire length, or 0.
// Mirrors the frame first_move_awire builds in ios_goldens.c.
static int pick_move_awire(const unsigned char *packed, int len, unsigned char *out) {
    if (len < 4) return 0;
    unsigned int n = (unsigned)packed[0] | ((unsigned)packed[1] << 8)
                   | ((unsigned)packed[2] << 16) | ((unsigned)packed[3] << 24);
    const unsigned char *p = packed + 4, *end = packed + len;
    const unsigned char *first = NULL, *chosen = NULL;
    for (unsigned int i = 0; i < n && p + 2 <= end; i++) {
        int nc = p[1];
        const unsigned char *rec = p;
        p += 2 + 2 * nc;
        if (p > end) break;
        if (!first) first = rec;
        if ((rec[0] == 3 || rec[0] == 4) && !chosen) chosen = rec;
    }
    const unsigned char *m = chosen ? chosen : first;
    if (!m) return 0;
    int t = m[0], nc = m[1];
    const unsigned char *cards = m + 2, *attacks = m + 2 + nc;
    int o = 0;
    if (t == 3 || t == 4) { out[o++] = (unsigned char)t; out[o++] = 0; return o; } // pickup/good
    out[o++] = (unsigned char)t; out[o++] = (unsigned char)nc;
    for (int i = 0; i < nc; i++) out[o++] = cards[i];
    if (t == 1) for (int i = 0; i < nc; i++) out[o++] = attacks[i];   // cover carries attacks
    return o;
}


// ---------- reading the packed event frames --------------------------------
//
// fio_replay_last_events_packed emits u16-LE-length-prefixed evwire frames.
// Everything below goes through the KERNEL's own reader (evwire_read) and its
// own state decoder (view.c's state_get), so no byte offset is restated here -
// this walker cannot drift from the format the way the strstr checks it
// replaces could not detect drift at all.
//
// `viewer` is the seat the frames were masked for (-1 spectating). Returns the
// event count, or -1 with a printed reason. Every event must carry a snapshot;
// in each snapshot every seat that is NOT the viewer must have a masked hand,
// and *real_seen is set when the viewer's own hand came back real - so a run
// that masked EVERYTHING (the failure mode a leak test cannot see) still fails.
static Game g_smoke_board;

// What the evwire walk saw, so the SAME frames can be stepped through the entry
// points Swift uses and the two readings diffed (smoke_push_frames).
#define SMOKE_MAX_EVENTS 2048
typedef struct { int n; int type[SMOKE_MAX_EVENTS], seat[SMOKE_MAX_EVENTS], n_cards[SMOKE_MAX_EVENTS]; } SmokeSeen;
typedef struct { int viewer; int n; int bad; int real_seen; SmokeSeen seen; } SmokeEvCtx;

static void smoke_ev_sink(void *ctx, int index, const EvwRead *ev) {
    SmokeEvCtx *c = (SmokeEvCtx *)ctx;
    (void)index;
    c->n++;
    if (c->seen.n < SMOKE_MAX_EVENTS) {
        const int i = c->seen.n++;
        c->seen.type[i] = ev->type;
        c->seen.seat[i] = ev->seat;
        c->seen.n_cards[i] = ev->n_cards;
    }
    if (!ev->snap || ev->snap_len <= 0) {
        printf("FAIL packed events: an event carried no per-step board\n");
        c->bad = 1;
        return;
    }
    memset(&g_smoke_board, 0, sizeof g_smoke_board);
    state_get(&g_smoke_board, ev->snap, ev->snap_len, /*masked=*/1);
    for (int p = 0; p < g_smoke_board.num_players; p++) {
        const Player *pl = &g_smoke_board.players[p];
        if (p == c->viewer) {
            for (int i = 0; i < pl->hand_count; i++)
                if (!card_is_hidden(pl->hand[i])) c->real_seen = 1;
            continue;
        }
        // A hand of two or more identical cards is not a hand - it is the
        // placeholder, repeated. That is what a masked hand looks like after
        // state_get, and a real one can never look like it.
        int masked = 1;
        for (int i = 0; i < pl->hand_count; i++)
            if (!card_is_hidden(pl->hand[i])) masked = 0;
        if (!masked) {
            printf("FAIL packed events: seat %d's hand came back real to viewer %d\n",
                   p, c->viewer);
            c->bad = 1;
            return;
        }
    }
}

// THE SAME FRAMES THROUGH THE ENTRY POINTS SWIFT USES (fio_evw_frames +
// fio_push_open/next/final, the kernel's client slot). EvWire.swift used to walk
// these bytes itself; now it steps them through here, and the only thing that
// says the two walks agree is a test that runs both over the same stream.
//
// Returns the flattened event count, or -1 with a message.
static int smoke_push_frames(const unsigned char *frames, int len, int viewer,
                             const SmokeSeen *want) {
    static int off[1024], flen[1024];
    const int nf = fio_evw_frames(frames, len, off, flen, 1024);
    if (nf < 0) { printf("FAIL push walk: fio_evw_frames refused a stream evwire read (%d)\n", nf); return -1; }
    int seen = 0;
    for (int f = 0; f < nf; f++) {
        if (fio_push_open(frames + off[f], flen[f]) != 0) {
            printf("FAIL push walk: frame %d would not open\n", f);
            return -1;
        }
        int rc;
        while ((rc = fio_push_next()) == 1) {
            const PushEvent *e = (const PushEvent *)fio_push_event_ptr();
            const TableView *v = (const TableView *)fio_view_ptr();
            if (seen >= want->n) { printf("FAIL push walk: more events than evwire read\n"); return -1; }
            if (e->type != want->type[seen] || e->seat != want->seat[seen] ||
                e->n_cards != want->n_cards[seen]) {
                printf("FAIL push walk: event %d is (%d,%d,%d), evwire read (%d,%d,%d)\n",
                       seen, e->type, e->seat, e->n_cards,
                       want->type[seen], want->seat[seen], want->n_cards[seen]);
                return -1;
            }
            // …and the step's own board came with it, masked for this viewer.
            if (v->my_seat != viewer || v->num_players < 2) {
                printf("FAIL push walk: event %d board is for seat %d, not %d\n", seen, v->my_seat, viewer);
                return -1;
            }
            seen++;
        }
        if (rc != 0) { printf("FAIL push walk: frame %d stepped to %d\n", f, rc); return -1; }
        if (fio_push_final() != 0) { printf("FAIL push walk: frame %d has no committed board\n", f); return -1; }
        const TableView *v = (const TableView *)fio_view_ptr();
        if (v->num_players < 2) { printf("FAIL push walk: frame %d committed no board\n", f); return -1; }
    }
    if (seen != want->n) {
        printf("FAIL push walk: %d events, evwire read %d\n", seen, want->n);
        return -1;
    }
    return seen;
}

static int smoke_walk_frames(const unsigned char *frames, int len, int viewer,
                             int *real_seen_out) {
    // Static: a whole game's stream is thousands of events, and this records
    // every one of them to diff the two readers against each other.
    static SmokeEvCtx c;
    memset(&c, 0, sizeof c);
    c.viewer = viewer;
    int q = 0;
    while (q + 2 <= len) {
        const int flen = frames[q] | (frames[q + 1] << 8);
        q += 2;
        if (flen <= 0 || q + flen > len) { printf("FAIL packed events: truncated frame\n"); return -1; }
        EvwHeader h;
        if (evwire_read_header(frames + q, flen, &h) != 0) {
            printf("FAIL packed events: unreadable frame header\n");
            return -1;
        }
        if (h.viewer != viewer) {
            printf("FAIL packed events: frame masked for %d, asked for %d\n", h.viewer, viewer);
            return -1;
        }
        if (evwire_read(frames + q, flen, 0, 0, 0, smoke_ev_sink, &c) < 0) {
            printf("FAIL packed events: frame did not decode whole\n");
            return -1;
        }
        if (c.bad) return -1;
        q += flen;
    }
    if (real_seen_out) *real_seen_out = c.real_seen;
    if (smoke_push_frames(frames, len, viewer, &c.seen) != c.n) return -1;
    return c.n;
}

// Replay round-trip over MANY seeds and player counts.
//
// The single-seed round-trip at the end of main() is not enough: it hid a bug
// that broke ~50% of 2p and ~75% of 4p offline share codes for months. The
// encoder stamped g->first_attacker (which is REASSIGNED every bout) into the
// header slot meaning "the seat that opened the game", so encode died with
// REPLAY_ENOTINMENU on step 0 for every game whose last attacker was not its
// first. The one hard-coded seed happened to be a game where those coincided.
// Whether a given seed trips it is a property of the DEAL, so the only honest
// guard is a sweep.
//
// handwritten (fast, no sampling) keeps this cheap enough for CI.
static int replay_sweep(void) {
    int strat = -1;
    for (int i = 0; i < fio_strategy_count(); i++) {
        char nm[64];
        if (fio_strategy_name(i, nm, sizeof(nm)) > 0 && !strcmp(nm, "handwritten")) { strat = i; break; }
    }
    if (strat < 0) { printf("FAIL replay sweep: no handwritten rung\n"); return 1; }

    const int counts[] = { 2, 3, 4, 6 };
    int checked = 0, skipped = 0, ev_checked = 0;
    for (int ci = 0; ci < (int)(sizeof(counts) / sizeof(counts[0])); ci++) {
        for (int s = 0; s < 12; s++) {
            int players = counts[ci];
            unsigned char seed[32];
            for (int i = 0; i < 32; i++) seed[i] = (unsigned char)(i * 31 + s * 7 + players);

            if (fio_new_game(seed, 32, players) != FIO_EOK) { printf("FAIL sweep new_game\n"); return 1; }
            for (int p = 0; p < players; p++) fio_set_seat_strategy(p, strat);

            int steps = 0;
            while (fio_game_over() < 0 && steps++ < 5000)
                if (fio_bot_drive(0) < 0) break;   // human_mask 0 -> all bots

            int fool = fio_game_over();
            if (fool < 0) { printf("FAIL sweep p=%d seed=%d did not finish\n", players, s); return 1; }

            // These games are dealt from a 32-byte seed, so the kernel can
            // re-derive the deal and the share carries exact hands. Goes through
            // fio_replay_share_code_b32 - the call the app actually makes.
            static char code6[8192];
            int c6 = fio_replay_share_code_b32(code6, sizeof(code6));
            if (c6 < 0) {
                // A game longer than MAX_LOGS cannot be encoded at all - a
                // documented build limit, not an encoder fault.
                if (fio_last_replay_error() == REPLAY_ETOOLONG) { skipped++; continue; }
                printf("FAIL sweep encode p=%d seed=%d err=%d detail=%d steps=%d\n",
                       players, s, c6, fio_last_replay_error(), steps);
                return 1;
            }
            if (fio_replay_decode_packed(code6, (unsigned char *)buf, sizeof(buf)) < 0) {
                printf("FAIL sweep v6 decode p=%d seed=%d err=%d\n", players, s,
                       fio_last_replay_error());
                return 1;
            }
            // The version has moved with the codec: 7 added the pass-mode bit,
            // 8 the forced-opening bit, and 10 is the same wire again under the
            // corrected deal order. None of those were additive - each retired
            // its predecessors outright, and dropping the retrodiction line took
            // 9 with them (replay.h) - so a fresh encode must be 10 and nothing
            // else.
            if ((unsigned char)buf[0] != REPLAY_FORMAT_VERSION_V11) {   // version is byte[0]
                printf("FAIL sweep v6 version p=%d seed=%d got=%d\n", players, s,
                       (unsigned char)buf[0]);
                return 1;
            }
            if (((unsigned char)buf[4] == 0xFF ? -1 : (unsigned char)buf[4]) != fool) {
                printf("FAIL sweep v6 fool mismatch p=%d seed=%d\n", players, s);
                return 1;
            }
            // A5: the same code plays back as the board's own animation events
            // - the kernel rebuilds the game and replays it (replay_steps.c),
            // so this is the live stream, not a replay-shaped imitation. Every
            // event carries its step's board (the A3 amendment): without it a
            // replay could only be drawn at its final state. Spectating, so no
            // seat's hand may come back real.
            static unsigned char ev[1 << 20];
            int elen = fio_replay_last_events_packed(code6, -1, 0, ev, sizeof(ev));
            if (elen < 0) {
                printf("FAIL sweep v6 events p=%d seed=%d err=%d detail=%d\n",
                       players, s, elen, fio_last_replay_error());
                return 1;
            }
            int n_ev = smoke_walk_frames(ev, elen, -1, 0);
            if (n_ev < 0) { printf("  (p=%d seed=%d)\n", players, s); return 1; }
            if (n_ev == 0) {
                printf("FAIL sweep v6 events empty p=%d seed=%d\n", players, s);
                return 1;
            }
            ev_checked++;
            checked++;
        }
    }
    printf("replay sweep OK (%d games round-tripped with exact hands, "
           "%d replayed as live events, %d skipped as over-long)\n",
           checked, ev_checked, skipped);
    return 0;
}

// ---------- FMSG: the iMessage envelope, through the SHIM ------------------
//
// The point of running this on Linux: M1 is otherwise gated on a Mac, and this
// is the half that need not be. If the shim is proven here, the Mac day starts
// with the bridge already known-good and only Xcode left to do.
//
// What it drives is the real send/receive loop: deal -> play -> seal -> decode
// (adopt) -> Rule P -> rebase. No Swift, no simulator.
static int fmsg_check(void) {
    unsigned char seed[32];
    for (int i = 0; i < 32; i++) seed[i] = (unsigned char)(i * 11 + 3);
    if (fio_new_game(seed, 32, 4) != FIO_EOK) { printf("FAIL fmsg new_game\n"); return 1; }

    // Play a few moves so the chain is a real mid-game turn, not a fresh deal.
    for (int step = 0; step < 12 && fio_game_over() < 0; step++) {
        const int mask = fio_actor_mask();
        int seat = -1;
        for (int s = 0; s < 4; s++) if (mask & (1 << s)) { seat = s; break; }
        if (seat < 0) break;
        int lrc = fio_legal_packed(seat, buf, sizeof(buf));
        if (lrc < 0) break;
        unsigned char aw[64];
        int al = pick_move_awire((const unsigned char *)buf, lrc, aw);
        if (al == 0) break;
        if (fio_apply_awire(seat, aw, al) != FIO_EOK) break;
    }

    const SmokeJoin jspec[4] = { {0,"Sveta"}, {1,"Ann"}, {2,"Bo"}, {3,"Cy"} };
    unsigned char joins[128];
    const int joins_n = pack_joins(joins, (int)sizeof joins, jspec, 4);
    unsigned char pay[2048];
    const uint8_t zero8[8] = {0};
    const int n = fio_msg_encode(2 /* LIVE */, 0, 0x0123456789abcdefULL, zero8, joins, joins_n, 0 /* no send clock in this smoke */, pay, sizeof(pay));
    if (n <= 0) { printf("FAIL fmsg encode: %d (msg_err=%d)\n", n, fio_last_msg_error()); return 1; }

    // The size claim the whole design rests on (§4.4): base32 is 8 chars/5 bytes.
    const int chars = (n + 4) / 5 * 8;
    if (chars >= 1000) { printf("FAIL fmsg envelope %d chars >= 1000\n", chars); return 1; }

    // Decode ADOPTS: the payload's game becomes the resident one. The header
    // lands where it lies (fio_msg_header_ptr, msg_wire.h MsgHeader) and is read
    // by its FIELDS - the packed blob this used to walk by offset is gone, and
    // with it the second statement of that layout.
    if (fio_msg_decode(pay, n) != FIO_EOK) {
        printf("FAIL fmsg decode: msg_err=%d\n", fio_last_msg_error()); return 1;
    }
    const MsgHeader *hdr = (const MsgHeader *)fio_msg_header_ptr();
    if (hdr->e.phase != 2 /* LIVE */ || hdr->e.n_players != 4 ||
        hdr->e.game_id != 81985529216486895ULL) {
        printf("FAIL fmsg decode shape: phase=%d n=%d gid=%llu\n",
               hdr->e.phase, hdr->e.n_players, (unsigned long long)hdr->e.game_id); return 1;
    }
    // Seat 0's join is "Sveta".
    if (!(hdr->e.n_joins >= 1 && hdr->e.joins[0].seat == 0 && hdr->e.joins[0].name_len == 5 &&
          memcmp(hdr->e.joins[0].name, "Sveta", 5) == 0)) {
        printf("FAIL fmsg decode: seat-0 join not Sveta\n"); return 1;
    }
    // ...and this chain is the classic game, said by the rule that resolves the
    // variant against the format rather than assumed by its absence.
    if (fio_msg_passing() != 1) { printf("FAIL fmsg decode: passing = %d\n", fio_msg_passing()); return 1; }
    // The digest (Rule P's tiebreak) is present and not all-zero.
    { int allzero = 1; for (int i = 0; i < 32; i++) if (hdr->digest[i]) { allzero = 0; break; }
      if (allzero) { printf("FAIL fmsg digest all-zero\n"); return 1; } }
    // The BODY is not handed over: it borrows bytes the next call may overwrite.
    if (hdr->e.actions || hdr->e.actions_len || hdr->e.n_actions) {
        printf("FAIL fmsg decode: the header carries the borrowed body\n"); return 1; }
    // The adopted chain's round - Rule R compares a pending move's round to it.
    const int adopted_round = hdr->e.round;

    // Hostile bytes: every truncation is refused and nothing crashes; then the
    // full payload re-adopts cleanly.
    for (int cut = 0; cut < n; cut++) (void)fio_msg_decode(pay, cut);
    if (fio_msg_decode(pay, n) != FIO_EOK) { printf("FAIL fmsg re-adopt\n"); return 1; }

    // Rule P: a chain never beats itself, and the verdict is symmetric.
    if (fio_msg_rule_p(pay, n, pay, n) != 0) { printf("FAIL rule_p reflexive\n"); return 1; }

    // Build a child by playing one more move, and it must WIN Rule P (more turns).
    const int mask = fio_actor_mask();
    int seat = -1;
    for (int s = 0; s < 4; s++) if (mask & (1 << s)) { seat = s; break; }
    if (seat >= 0) {
        const int lrc = fio_legal_packed(seat, buf, sizeof(buf));
        if (lrc < 0) { printf("FAIL fmsg legal\n"); return 1; }
        unsigned char move[64];
        const int mn = pick_move_awire((const unsigned char *)buf, lrc, move);
        if (mn == 0) { printf("FAIL fmsg legal: eligible seat with no concrete move\n"); return 1; }

        // Rule R on the adopted chain: the same move, composed against THIS
        // round, must RE-APPLY - nothing has moved on under it.
        const int v = fio_msg_rebase_awire(adopted_round, seat, move, mn);
        if (v != FIO_REBASE_REAPPLY && v != FIO_REBASE_DISCARD_ILLEGAL) {
            printf("FAIL fmsg rebase verdict %d\n", v); return 1;
        }
        if (v == FIO_REBASE_REAPPLY) {
            unsigned char child[2048];
            const int cn = fio_msg_encode(2, seat, 0x0123456789abcdefULL, zero8, joins, joins_n, 0 /* no send clock in this smoke */, child, sizeof(child));
            if (cn <= 0) { printf("FAIL fmsg child encode %d\n", cn); return 1; }
            if (fio_msg_rule_p(child, cn, pay, n) >= 0) {
                printf("FAIL rule_p: the child chain must win\n"); return 1;
            }
        }
    }

    // THE guard (§7.4): a move composed against a round the chain has since
    // closed is DISCARDED - never silently re-applied as an opening attack of
    // the next round, which is legal per the kernel and not what the player
    // chose. Only reachable once a round HAS closed under us.
    if (adopted_round > 0) {
        // Re-adopt first: the rebase above cloned onto the resident game.
        if (fio_msg_decode(pay, n) != FIO_EOK) { printf("FAIL fmsg re-adopt (awire)\n"); return 1; }
        // "good" is awire {kind=4, n=0}.
        const unsigned char good_awire[2] = { 4, 0 };
        const int stale_w = fio_msg_rebase_awire(adopted_round - 1, 0, good_awire, 2);
        if (stale_w != FIO_REBASE_DISCARD_ROUND) {
            printf("FAIL fmsg awire round guard: got %d, want %d\n", stale_w, FIO_REBASE_DISCARD_ROUND);
            return 1;
        }
    }

    printf("fmsg OK (envelope %d B = %d base32 chars, decode+ruleP+rebase)\n", n, chars);
    return 0;
}

// THE REMATCH through the bridge the phone calls: a finished 4-seat game, two
// taps on it (fio_msg_rematch), the lobby adopted, Start dealt
// (fio_msg_start_rematch -> fio_reseat_game), and the live bubble sealed. What
// can only break at this layer is the session: the rematch's seed and game id
// have to survive the decode, the re-deal at Start and every seal after it.
static int rematch_check(void) {
    int strat = -1;
    for (int i = 0; i < fio_strategy_count(); i++) {
        char nm[64];
        if (fio_strategy_name(i, nm, sizeof(nm)) > 0 && !strcmp(nm, "handwritten")) { strat = i; break; }
    }
    unsigned char seed[32];
    for (int i = 0; i < 32; i++) seed[i] = (unsigned char)(i * 13 + 5);
    if (fio_new_game(seed, 32, 4) != FIO_EOK) { printf("FAIL rematch new_game\n"); return 1; }
    for (int p = 0; p < 4; p++) fio_set_seat_strategy(p, strat);
    for (int steps = 0; fio_game_over() < 0 && steps < 5000; steps++)
        if (fio_bot_drive(0) < 0) break;
    const int fool = fio_game_over();
    if (fool < 0) { printf("FAIL rematch: the game did not finish\n"); return 1; }

    const SmokeJoin jspec[4] = { {0,"Sveta"}, {1,"Ann"}, {2,"Bo"}, {3,"Cy"} };
    unsigned char joins[128];
    const int joins_n = pack_joins(joins, (int)sizeof joins, jspec, 4);
    static unsigned char fin[2048], a[2048], b[2048], live[2048];
    const uint8_t zero8[8] = {0};
    const uint64_t gid = 0x5151AA00BB11CC22ULL;
    const int nf = fio_msg_encode(3 /* FINISHED */, 0, gid, zero8, joins, joins_n, 0x0101, fin, sizeof(fin));
    if (nf <= 0) { printf("FAIL rematch: finished encode %d (msg_err=%d)\n", nf, fio_last_msg_error()); return 1; }

    // Two seats tap at two moments: two lobbies of the same game, two deals.
    const int na = fio_msg_rematch(fin, nf, 0x0111ull * 1000u, 1, a, sizeof(a));
    const int nb = fio_msg_rematch(fin, nf, 0x0222ull * 1000u, 2, b, sizeof(b));
    if (na <= 0 || nb <= 0) { printf("FAIL rematch: taps %d / %d (msg_err=%d)\n", na, nb, fio_last_msg_error()); return 1; }
    if (fio_msg_peek(b, nb) != FIO_EOK) { printf("FAIL rematch: the second tap does not read\n"); return 1; }
    uint8_t seed_b[MSG_SEED_LEN];
    {
        const MsgHeader *hb = (const MsgHeader *)fio_msg_header_ptr();
        memcpy(seed_b, hb->e.seed, MSG_SEED_LEN);
        if (hb->e.last_actor_seat != 2 || hb->e.game_id != gid) {
            printf("FAIL rematch: the second tap is not seat 2's lobby of the game\n"); return 1;
        }
    }
    if (fio_msg_rule_p(fin, nf, a, na) <= 0) { printf("FAIL rematch: the finished game beat its rematch\n"); return 1; }
    if (fio_msg_rule_p(fin, nf, b, nb) <= 0) { printf("FAIL rematch: the finished game beat the second tap\n"); return 1; }

    if (fio_msg_decode(a, na) != FIO_EOK) { printf("FAIL rematch: the lobby does not adopt\n"); return 1; }
    const MsgHeader *h = (const MsgHeader *)fio_msg_header_ptr();
    uint8_t want_seed[MSG_SEED_LEN];
    msg_rematch_seed(seed, 0x0111ull * 1000u, want_seed);
    if (h->e.phase != 0 || h->e.game_id != gid || h->e.n_joins != 4 || h->e.last_actor_seat != 1
        || memcmp(h->e.seed, want_seed, MSG_SEED_LEN) != 0 || !memcmp(h->e.seed, seed_b, MSG_SEED_LEN)) {
        printf("FAIL rematch: lobby phase %d same-id %d joins %d\n",
               h->e.phase, h->e.game_id == gid, h->e.n_joins);
        return 1;
    }
    // The creator (seat 1) is held back from Start by the kernel's changer
    // gate; seat 0, who did not tap, is offered it.
    {
        const int mine1 = h->e.last_actor_seat == 1, mine0 = h->e.last_actor_seat == 0;
        const int rem = h->e.carry_key != 0;
        if (fio_msg_lobby_offered(1, 4, 4, mine1, fio_msg_lobby_changer(0, mine1, rem)) != MSG_LOBBY_WAITING
            || fio_msg_lobby_offered(0, 4, 4, mine0, fio_msg_lobby_changer(0, mine0, rem)) != MSG_LOBBY_START) {
            printf("FAIL rematch: the creator may Start, or the others may not\n"); return 1;
        }
    }
    const uint32_t key = h->e.carry_key;
    const int carry_fool = h->e.carry_fool;
    int opening = -1;
    if (fio_msg_start_rematch(joins, joins_n, key, carry_fool, &opening) != FIO_EOK || opening < 0) {
        printf("FAIL rematch: Start refused or punished nobody (%d)\n", opening); return 1;
    }
    if ((opening + 1) % 4 != fool) { printf("FAIL rematch: opened %d, the fool was %d\n", opening, fool); return 1; }
    uint8_t parent[8];
    { uint8_t d[32]; msg_digest(a, na, d); memcpy(parent, d, 8); }
    const int nl = fio_msg_encode(2 /* LIVE */, 0, gid, parent, joins, joins_n, 0x0333, live, sizeof(live));
    if (nl <= 0) { printf("FAIL rematch: live encode %d (msg_err=%d)\n", nl, fio_last_msg_error()); return 1; }
    if (fio_msg_decode(live, nl) != FIO_EOK) { printf("FAIL rematch: the live chain does not adopt\n"); return 1; }
    if (h->e.game_id != gid || memcmp(h->e.seed, want_seed, MSG_SEED_LEN) != 0) {
        printf("FAIL rematch: Start sealed another deal (the re-deal dropped the seed?)\n");
        return 1;
    }
    if (fio_msg_rule_p(fin, nf, live, nl) <= 0 || fio_msg_rule_p(live, nl, fin, nf) >= 0) {
        printf("FAIL rematch: the finished game beat the rematch in play\n"); return 1;
    }
    const SmokeJoin j2[2] = { {0,"Sveta"}, {1,"Ann"} };
    const int j2n = pack_joins(joins, (int)sizeof joins, j2, 2);
    if (fio_new_game(seed, 32, 2) != FIO_EOK) { printf("FAIL rematch: new_game\n"); return 1; }
    const int n0 = fio_msg_encode(0, 0, 0x77, zero8, joins, j2n, 0x0444, a, sizeof(a));
    if (n0 <= 0) { printf("FAIL rematch: lobby encode %d\n", n0); return 1; }
    // Not a finished chain: refused, so the host starts an ordinary game.
    if (fio_msg_rematch(a, n0, 0x0555ull * 1000u, 0, b, sizeof(b)) >= 0) { printf("FAIL rematch: a lobby was rematched\n"); return 1; }
    printf("rematch OK (two taps two deals of one game, the creator held back, the same game through Start, fool %d defends)\n", fool);
    return 0;
}

// ---------- the bubble delta survives being READ (round 16) ----------------
//
// A bubble states how many atoms it added (msg_wire.h's n_new), and its
// recipient animates - and its sender captions - exactly that many. The count
// is taken against the chain this device ADOPTED, which the kernel remembers.
//
// So READING a payload must not move that memory, and a decode does: it
// replays the chain and re-bases on it. The composer reads its own outgoing
// bubble (for the joins and the summary line) between one staged action and
// the next, and that read used to tell the kernel the staged half was somebody
// else's history - so a turn of two actions sealed as a delta of one, and
// everything downstream described only its tail.
//
// fio_msg_peek is the read that changes nothing; this is the proof.
// The turn itself: two actions on the chain `parent`, sealed after each, with
// the composer's read of its own staged bubble in between when `with_read`.
// Hands back what the FINAL bubble says about itself.
static int delta_stage_two(const unsigned char *parent, int pn,
                           const unsigned char *joins, int joins_n,
                           int with_read, int *turn_out, int *delta_out) {
    const uint8_t zero8[8] = {0};
    const MsgHeader *hdr = (const MsgHeader *)fio_msg_header_ptr();
    if (fio_msg_decode(parent, pn) != FIO_EOK) return -1;

    int applied = 0, bn = 0;
    unsigned char bubble[2048];
    for (int i = 0; i < 2; i++) {
        const int mask = fio_actor_mask();
        int seat = -1;
        for (int s = 0; s < 4; s++) if (mask & (1 << s)) { seat = s; break; }
        if (seat < 0) break;
        const int lrc = fio_legal_packed(seat, buf, sizeof(buf));
        if (lrc < 0) break;
        unsigned char aw[64];
        const int al = pick_move_awire((const unsigned char *)buf, lrc, aw);
        if (al == 0 || fio_apply_awire(seat, aw, al) != FIO_EOK) break;
        applied++;
        bn = fio_msg_encode(2, seat, 0xD00DULL, zero8, joins, joins_n, 0, bubble, sizeof(bubble));
        if (bn <= 0) return -1;
        // THE READ: what the composer does with the bubble it has just staged,
        // before the human plays the rest of the turn.
        if (with_read && fio_msg_peek(bubble, bn) != FIO_EOK) return -1;
    }
    if (applied != 2) return -1;
    if (fio_msg_peek(bubble, bn) != FIO_EOK) return -1;
    *turn_out = hdr->e.turn;
    *delta_out = hdr->e.n_new;

    // The peek says the same about these bytes as a decode does - same header,
    // one adopts and one does not. (Last, because it re-adopts.)
    MsgHeader peeked = *hdr;
    if (fio_msg_decode(bubble, bn) != FIO_EOK) return -1;
    if (memcmp(&peeked, hdr, sizeof peeked) != 0) return -2;
    return 0;
}

static int bubble_delta_check(void) {
    unsigned char seed[32];
    for (int i = 0; i < 32; i++) seed[i] = (unsigned char)(i * 7 + 5);
    const SmokeJoin jspec[4] = { {0,"Sveta"}, {1,"Ann"}, {2,"Bo"}, {3,"Cy"} };
    unsigned char joins[128];
    const int joins_n = pack_joins(joins, (int)sizeof joins, jspec, 4);
    const uint8_t zero8[8] = {0};

    // A turn of two actions that really is two ATOMS wide - not one the codec
    // folded back down to one, where a lost base would be invisible. Deal,
    // play a prelude of n moves, seal that as the parent, and take the first
    // parent whose silent run comes back with a delta of 2.
    unsigned char parent[2048];
    int pn = 0, silent_turn = 0, silent_delta = 0, prelude = -1;
    for (int n_pre = 1; n_pre <= 24; n_pre++) {
        if (fio_new_game(seed, 32, 4) != FIO_EOK) { printf("FAIL delta new_game\n"); return 1; }
        int played = 0;
        for (; played < n_pre && fio_game_over() < 0; played++) {
            const int mask = fio_actor_mask();
            int seat = -1;
            for (int s = 0; s < 4; s++) if (mask & (1 << s)) { seat = s; break; }
            if (seat < 0) break;
            const int lrc = fio_legal_packed(seat, buf, sizeof(buf));
            if (lrc < 0) break;
            unsigned char aw[64];
            const int al = pick_move_awire((const unsigned char *)buf, lrc, aw);
            if (al == 0 || fio_apply_awire(seat, aw, al) != FIO_EOK) break;
        }
        if (played != n_pre) break;
        pn = fio_msg_encode(2, 0, 0xD00DULL, zero8, joins, joins_n, 0, parent, sizeof(parent));
        if (pn <= 0) { printf("FAIL delta parent encode %d\n", pn); return 1; }
        if (delta_stage_two(parent, pn, joins, joins_n, 0, &silent_turn, &silent_delta) != 0) continue;
        if (silent_delta == 2) { prelude = n_pre; break; }
    }
    if (prelude < 0) { printf("FAIL delta: no two-atom turn found to test\n"); return 1; }

    // The SAME turn again, this time with the read in between. What the bubble
    // says about itself must not depend on who looked at it.
    int read_turn = 0, read_delta = 0;
    const int rc = delta_stage_two(parent, pn, joins, joins_n, 1, &read_turn, &read_delta);
    if (rc == -2) { printf("FAIL delta: peek and decode disagree about the same bytes\n"); return 1; }
    if (rc != 0) { printf("FAIL delta: the read run did not stage its turn\n"); return 1; }

    if (read_turn != silent_turn || read_delta != silent_delta) {
        printf("FAIL delta: reading the staged bubble changed it - "
               "silent turn=%d n_new=%d, read turn=%d n_new=%d\n",
               silent_turn, silent_delta, read_turn, read_delta);
        return 1;
    }
    printf("bubble delta OK (2 actions after %d, read in between, n_new=%d unchanged)\n",
           prelude, read_delta);
    return 0;
}

// ---------- where an arriving chain's replay starts ------------------------
//
// fio_msg_open_boundary is the bridge onto msg_open_boundary (msg_wire_test
// pins its cases at 2/3/4 seats); this pins the BRIDGE: the arguments reach
// it, a cold open is the claim, a child opens at its claim over its parent and
// an older chain opens at its end, and nothing is adopted on the way.
static int open_boundary_check(void) {
    unsigned char seed[32];
    for (int i = 0; i < 32; i++) seed[i] = (unsigned char)(i * 11 + 3);
    const SmokeJoin jspec[3] = { {0,"Sveta"}, {1,"Ann"}, {2,"Bo"} };
    unsigned char joins[128];
    const int joins_n = pack_joins(joins, (int)sizeof joins, jspec, 3);
    const uint8_t zero8[8] = {0};
    if (fio_new_game(seed, 32, 3) != FIO_EOK) { printf("FAIL open boundary new_game\n"); return 1; }

    unsigned char parent[2048], child[2048];
    int pn = 0, cn = 0;
    for (int k = 0; k < 4; k++) {
        const int mask = fio_actor_mask();
        int seat = -1;
        for (int s = 0; s < 3; s++) if (mask & (1 << s)) { seat = s; break; }
        const int lrc = seat < 0 ? -1 : fio_legal_packed(seat, buf, sizeof(buf));
        unsigned char aw[64];
        const int al = lrc < 0 ? 0 : pick_move_awire((const unsigned char *)buf, lrc, aw);
        if (al == 0 || fio_apply_awire(seat, aw, al) != FIO_EOK) {
            printf("FAIL open boundary: move %d did not apply\n", k);
            return 1;
        }
        if (k == 2) {
            pn = fio_msg_encode(2, seat, 0xB0BULL, zero8, joins, joins_n, 0, parent, sizeof(parent));
            // Adopt it, so the child's delta is measured from it as a phone's is.
            if (pn <= 0 || fio_msg_decode(parent, pn) != FIO_EOK) { printf("FAIL open boundary parent\n"); return 1; }
        }
        if (k == 3) cn = fio_msg_encode(2, seat, 0xB0BULL, zero8, joins, joins_n, 0, child, sizeof(child));
    }
    if (cn <= 0) { printf("FAIL open boundary child encode %d\n", cn); return 1; }

    const MsgHeader *hdr = (const MsgHeader *)fio_msg_header_ptr();
    if (fio_msg_peek(child, cn) != FIO_EOK) { printf("FAIL open boundary peek\n"); return 1; }
    const int c_turn = hdr->e.turn, c_new = hdr->e.n_new;
    const int claim = c_new == 255 ? c_turn : (c_new > 0 ? c_turn - c_new : -1);
    if (fio_msg_peek(parent, pn) != FIO_EOK) { printf("FAIL open boundary peek\n"); return 1; }
    const int p_turn = hdr->e.turn;
    const MsgHeader before = *hdr;

    int ab = -9;
    if (fio_msg_open_boundary(NULL, 0, child, cn, &ab) != FIO_EOK || ab != claim) {
        printf("FAIL open boundary cold: %d, want the claim %d\n", ab, claim);
        return 1;
    }
    if (fio_msg_open_boundary(parent, pn, child, cn, &ab) != FIO_EOK || ab != claim) {
        printf("FAIL open boundary child over parent: %d, want the claim %d\n", ab, claim);
        return 1;
    }
    if (fio_msg_open_boundary(child, cn, parent, pn, &ab) != FIO_EOK || ab != p_turn) {
        printf("FAIL open boundary older chain: %d, want its end %d\n", ab, p_turn);
        return 1;
    }
    const unsigned char junk[4] = { 1, 2, 3, 4 };
    if (fio_msg_open_boundary(parent, pn, junk, 4, &ab) != FIO_EMSG
        || fio_msg_open_boundary(parent, pn, NULL, 0, &ab) != FIO_EBADARG
        || fio_msg_open_boundary(parent, pn, child, cn, NULL) != FIO_EBADARG) {
        printf("FAIL open boundary: bad arguments were answered\n");
        return 1;
    }
    if (fio_msg_open_boundary(junk, 4, child, cn, &ab) != FIO_EOK || ab != claim) {
        printf("FAIL open boundary: an unreadable shown chain clamped to %d\n", ab);
        return 1;
    }
    // fio_msg_staged_fate is the bridge onto msg_staged_fate (msg_wire_test
    // pins its cases at 2/3/4 seats, every move kind). Here: the arguments
    // reach it in order, junk is refused, and nothing is adopted. These two
    // are not linked by parent8, so the atoms answer: the child holds the
    // parent, the parent is held by the child.
    int fate = -9;
    if (fio_msg_staged_fate(child, cn, parent, pn, &fate) != FIO_EOK || fate != FIO_FATE_STANDS) {
        printf("FAIL staged fate: the child over its parent is %d, want STANDS\n", fate);
        return 1;
    }
    if (fio_msg_staged_fate(parent, pn, child, cn, &fate) != FIO_EOK || fate != FIO_FATE_LANDED) {
        printf("FAIL staged fate: the parent under its child is %d, want LANDED\n", fate);
        return 1;
    }
    if (fio_msg_staged_fate(parent, pn, junk, 4, &fate) != FIO_EMSG
        || fio_msg_staged_fate(NULL, 0, child, cn, &fate) != FIO_EBADARG
        || fio_msg_staged_fate(parent, pn, child, cn, NULL) != FIO_EBADARG) {
        printf("FAIL staged fate: bad arguments were answered\n");
        return 1;
    }
    if (fio_msg_turn_field_after_arrival(FIO_TURN_READY | FIO_TURN_STAGED, FIO_FATE_SUPERSEDED)
            != FIO_TURN_FIELD_NOTHING
        || fio_msg_turn_field_after_arrival(FIO_TURN_READY | FIO_TURN_STAGED, -1) != FIO_TURN_FIELD_KEEP) {
        printf("FAIL field after arrival: the bridge does not reach the rule\n");
        return 1;
    }
    if (memcmp(&before, hdr, sizeof before) != 0) {
        printf("FAIL open boundary: asking moved the header\n");
        return 1;
    }
    printf("open boundary OK (claim %d over parent turn %d; older chain opens at its end; "
           "staged fate bridged)\n", claim, p_turn);
    return 0;
}

// ---------- one cover per bubble animates ONE cover ------------------------
//
// THE SPEC SENTENCE, from ios_api.h at fio_replay_last_events_packed: "A player
// may stage several actions before sending, so a double cover replays BOTH -
// and a cover SENT SEPARATELY from the next one does not." Everything about
// that boundary is decided by ONE number, `atoms_before`, which a receiver
// reads off the envelope as `turn - n_new`; the group is every step after it.
//
// It is asserted HERE, over the shipping entry points, because that is the only
// place both halves meet: msg_wire seals the delta, ios_api remembers the log
// mark it is measured from, and this function turns the pair back into frames.
// A test on either half alone passes while the boundary is a move out.
//
// WHAT THIS PINS, on one deal, with the same two covers each way:
//
//   TWO BUBBLES - cover, send, cover, send. The last bubble added ONE atom and
//                 opening it animates ONE event, the defender's second cover.
//   ONE BUBBLE  - cover, cover, send. Two atoms, two cover events.
//
// It also settles what an atom IS, which is the question a capture lane cannot
// answer from a film: an ordinary cover is ONE atom and renders as ONE event,
// so `n=2 [cover cover]` is two covers and never one cover drawn twice.
//
// 2026-09-07, which is why it exists: the replay lane filmed `openReplay
// events=2 / stream#1 begin n=2 [cover@1x1 cover@1x1]` on a two-bubble payload
// and filed a shipping regression. The kernel was right and the FIXTURE was
// wrong - it had sealed with the parent's atom count where a log mark belongs
// (see msg_wire_test.c's test_twocover_fixture) - but nothing in C would have
// caught either mistake, because nothing asserted the boundary end to end.
//
// The seat that COVERS is the one whose device seals, and the seat that OPENS
// is the attacker: a receiver animating somebody else's move is the case the
// spec sentence is about.

// The first move of `want_type` with exactly `want_n` cards, as an awire frame.
// Returns the frame length, or 0 when the menu holds no such move.
static int pick_typed_awire(const unsigned char *packed, int len,
                            int want_type, int want_n, unsigned char *out) {
    if (len < 4) return 0;
    unsigned int n = (unsigned)packed[0] | ((unsigned)packed[1] << 8)
                   | ((unsigned)packed[2] << 16) | ((unsigned)packed[3] << 24);
    const unsigned char *p = packed + 4, *end = packed + len;
    for (unsigned int i = 0; i < n && p + 2 <= end; i++) {
        const unsigned char *rec = p;
        const int nc = p[1];
        p += 2 + 2 * nc;
        if (p > end) break;
        if (rec[0] != want_type || nc != want_n) continue;
        const unsigned char *cards = rec + 2, *attacks = rec + 2 + nc;
        int o = 0;
        out[o++] = (unsigned char)want_type;
        out[o++] = (unsigned char)nc;
        for (int k = 0; k < nc; k++) out[o++] = cards[k];
        if (want_type == 1) for (int k = 0; k < nc; k++) out[o++] = attacks[k];
        return o;
    }
    return 0;
}

// How many cards `seat` holds on the RESIDENT game, read the way a board reads
// it (the packed spectator state through the kernel's own decoder), or -1.
static int smoke_hand_count(int seat) {
    char sb[1 << 15];
    const int sl = fio_state_packed(-1, sb, sizeof sb);
    if (sl < 0) return -1;
    static Game g;
    memset(&g, 0, sizeof g);
    state_get(&g, (const unsigned char *)sb, sl, /*masked=*/1);
    if (seat < 0 || seat >= g.num_players) return -1;
    return g.players[seat].hand_count;
}

// The event types of one packed frame set, in play order. Returns the count or
// -1; `types` must hold `cap`.
typedef struct { int *types; int cap; int n; } SmokeTypeCtx;
static void smoke_type_sink(void *ctx, int index, const EvwRead *ev) {
    SmokeTypeCtx *c = (SmokeTypeCtx *)ctx;
    (void)index;
    if (c->n < c->cap) c->types[c->n] = ev->type;
    c->n++;
}
static int smoke_frame_types(const unsigned char *frames, int len, int *types, int cap) {
    SmokeTypeCtx c = { types, cap, 0 };
    int q = 0;
    while (q + 2 <= len) {
        const int flen = frames[q] | (frames[q + 1] << 8);
        q += 2;
        if (flen <= 0 || q + flen > len) return -1;
        if (evwire_read(frames + q, flen, 0, 0, 0, smoke_type_sink, &c) < 0) return -1;
        q += flen;
    }
    return c.n;
}

// Open `payload` as a receiver does: adopt it, take the boundary off its own
// header, and ask the kernel for the frames of its last bubble. Hands back the
// event types and the delta the bubble claimed.
static int smoke_open_bubble(const unsigned char *payload, int pn, int viewer,
                             int *types, int cap, int *n_new_out, int *turn_out) {
    if (fio_msg_decode(payload, pn) != FIO_EOK) return -1;
    const MsgHeader *h = (const MsgHeader *)fio_msg_header_ptr();
    const int turn  = h->e.turn;
    const int n_new = h->e.n_new;
    if (n_new_out) *n_new_out = n_new;
    if (turn_out)  *turn_out  = turn;
    // MessageEnvelope.atomsBefore, in the one form the kernel takes.
    const int atoms_before = n_new == 255 ? turn : (n_new > 0 ? turn - n_new : -1);
    char code[4096];
    if (fio_replay_share_code_b32(code, sizeof code) < 0) return -1;
    const int fl = fio_replay_last_events_packed(code, viewer, atoms_before,
                                                 (unsigned char *)evbuf, sizeof evbuf);
    if (fl < 0) return -1;
    return smoke_frame_types((const unsigned char *)evbuf, fl, types, cap);
}

static int chained_cover_check(void) {
    const SmokeJoin jspec[2] = { {0,"Ann"}, {1,"Bo"} };
    unsigned char joins[64];
    const int joins_n = pack_joins(joins, (int)sizeof joins, jspec, 2);
    const uint8_t zero8[8] = {0};

    for (int trial = 0; trial < 400; trial++) {
        unsigned char seed[32];
        for (int i = 0; i < 32; i++) seed[i] = (unsigned char)(i * 7 + trial * 13 + 1);
        if (fio_new_game(seed, 32, 2) != FIO_EOK) { printf("FAIL chained cover new_game\n"); return 1; }

        // Two single-card attacks by the opener, so the defender has two slots
        // to cover ONE AT A TIME. A throw-in needs its rank on the table, so
        // only a deal where the attacker holds a pair poses this.
        int attacker = -1;
        const int m0 = fio_actor_mask();
        for (int s = 0; s < 2; s++) if (m0 & (1 << s)) { attacker = s; break; }
        if (attacker < 0) continue;
        int thrown = 0;
        for (; thrown < 2; thrown++) {
            const int lrc = fio_legal_packed(attacker, buf, sizeof buf);
            if (lrc < 0) break;
            unsigned char aw[64];
            const int al = pick_typed_awire((const unsigned char *)buf, lrc, 0 /*attack*/, 1, aw);
            if (al == 0 || fio_apply_awire(attacker, aw, al) != FIO_EOK) break;
        }
        if (thrown < 2) continue;
        const int defender = 1 - attacker;
        // Both covers must leave the defender holding something: a cover that
        // empties the hand SWEEPS the table and ends the bout, which folds a
        // round_end atom into the bubble and is a different fixture.
        if (smoke_hand_count(defender) < 3) continue;

        unsigned char parent[2048];
        const int par_n = fio_msg_encode(2, attacker, 0xC0FFEEULL, zero8, joins, joins_n,
                                         1000, parent, sizeof parent);
        if (par_n <= 0) continue;

        // ---- TWO BUBBLES: cover, send, cover, send ----
        if (fio_msg_decode(parent, par_n) != FIO_EOK) continue;
        unsigned char b1[2048], b2[2048];
        int n1 = 0, n2 = 0, ok = 1;
        for (int i = 0; i < 2 && ok; i++) {
            const int lrc = fio_legal_packed(defender, buf, sizeof buf);
            unsigned char aw[64];
            const int al = lrc < 0 ? 0
                         : pick_typed_awire((const unsigned char *)buf, lrc, 1 /*cover*/, 1, aw);
            if (al == 0 || fio_apply_awire(defender, aw, al) != FIO_EOK) { ok = 0; break; }
            unsigned char *dst = i == 0 ? b1 : b2;
            const int n = fio_msg_encode(2, defender, 0xC0FFEEULL, zero8, joins, joins_n,
                                         1030 + i * 30, dst, 2048);
            if (n <= 0) { ok = 0; break; }
            if (i == 0) n1 = n; else n2 = n;
            // …and SEND: the board rebases onto the bytes that went out, which
            // is where the next bubble's mark comes from (MessageTurnController
            // markSent). Adopting again rather than staging on is the ONLY
            // difference between this and the control below.
            if (i == 0 && fio_msg_decode(dst, n) != FIO_EOK) { ok = 0; break; }
        }
        if (!ok) continue;

        int t1[64], t2[64], nn1 = 0, nn2 = 0, turn1 = 0, turn2 = 0;
        const int e1 = smoke_open_bubble(b1, n1, attacker, t1, 64, &nn1, &turn1);
        const int e2 = smoke_open_bubble(b2, n2, attacker, t2, 64, &nn2, &turn2);
        if (e1 < 0 || e2 < 0) { printf("FAIL chained cover: a bubble would not open\n"); return 1; }

        // ---- ONE BUBBLE, the control: cover, cover, send ----
        if (fio_msg_decode(parent, par_n) != FIO_EOK) continue;
        unsigned char both[2048];
        int nb = 0;
        ok = 1;
        for (int i = 0; i < 2 && ok; i++) {
            const int lrc = fio_legal_packed(defender, buf, sizeof buf);
            unsigned char aw[64];
            const int al = lrc < 0 ? 0
                         : pick_typed_awire((const unsigned char *)buf, lrc, 1 /*cover*/, 1, aw);
            if (al == 0 || fio_apply_awire(defender, aw, al) != FIO_EOK) ok = 0;
        }
        if (!ok) continue;
        nb = fio_msg_encode(2, defender, 0xC0FFEEULL, zero8, joins, joins_n, 1090, both, sizeof both);
        if (nb <= 0) continue;
        int tb[64], nnb = 0, turnb = 0;
        const int eb = smoke_open_bubble(both, nb, attacker, tb, 64, &nnb, &turnb);
        if (eb < 0) { printf("FAIL chained cover: the control would not open\n"); return 1; }

        // The two runs must be the SAME CHAIN - same atoms, same final turn -
        // or the pair compares two games instead of two boundaries.
        if (turn2 != turnb) {
            printf("FAIL chained cover: two bubbles ended at turn %d, one bubble at %d\n",
                   turn2, turnb);
            return 1;
        }
        if (nn1 != 1 || nn2 != 1) {
            printf("FAIL chained cover: covers sent one per bubble claimed %d and %d atoms, want 1 each\n",
                   nn1, nn2);
            return 1;
        }
        if (e2 != 1 || t2[0] != EVW_T_COVER) {
            printf("FAIL chained cover: opening the SECOND cover's bubble replayed %d events"
                   " (first type %d) - the spec says only that cover\n",
                   e2, e2 > 0 ? t2[0] : -1);
            return 1;
        }
        if (e1 != 1 || t1[0] != EVW_T_COVER) {
            printf("FAIL chained cover: the first cover's bubble replayed %d events, want 1\n", e1);
            return 1;
        }
        if (nnb != 2) {
            printf("FAIL chained cover: a staged double cover claimed %d atoms, want 2\n", nnb);
            return 1;
        }
        if (eb != 2 || tb[0] != EVW_T_COVER || tb[1] != EVW_T_COVER) {
            printf("FAIL chained cover: the staged double cover replayed %d events"
                   " (%d,%d), want 2 covers\n", eb, eb > 0 ? tb[0] : -1, eb > 1 ? tb[1] : -1);
            return 1;
        }
        printf("chained cover OK (sent apart: 1 atom -> 1 cover event each;"
               " staged together: 2 atoms -> 2 cover events; turn %d both ways)\n", turn2);
        return 0;
    }
    printf("FAIL chained cover: no 2p deal in 400 tries posed two coverable throw-ins\n");
    return 1;
}

// ---------- Lobby v2: open-count WAITING -> Start reseat -> LIVE -----------
//
// Proves the mechanism batch 6 / item C picked for the iMessage group lobby
// (docs/IMESSAGE_LOBBY_V3.md): a group lobby is created OPEN (n_players=8, the
// wire's max) so seats stay free; "Start" re-derives the SAME locked seed at
// the ACTUAL joined count via fio_reseat_game, and the resulting LIVE
// envelope's n_players (3) legitimately differs from its WAITING parent's (8)
// - nothing in msg_wire.c cross-checks a child's n_players against a parent
// (parentage is only the 8-byte digest tag, msg_wire.h's parent8), so this is
// a property of the wire, not a hole: each envelope is independently sealed
// and independently replayed from its OWN header.
static int lobby_v2_reseat_check(void) {
    unsigned char seed[32];
    for (int i = 0; i < 32; i++) seed[i] = (unsigned char)(i * 13 + 5);

    // Create: lock the seed in at the wire's max capacity (8) - the "open
    // lobby" convention - and seal WAITING with just the creator's join.
    if (fio_new_game(seed, 32, 8) != FIO_EOK) { printf("FAIL lobby new_game(8)\n"); return 1; }
    const uint8_t zero8[8] = {0};
    const SmokeJoin jspec1[1] = { {0,"Alex"} };
    unsigned char joins1[64];
    const int joins1_n = pack_joins(joins1, (int)sizeof joins1, jspec1, 1);
    unsigned char waiting[2048];
    const int wn = fio_msg_encode(0 /* WAITING */, 0, 0xF001ULL, zero8, joins1, joins1_n, 0 /* no send clock in this smoke */, waiting, sizeof(waiting));
    if (wn <= 0) { printf("FAIL lobby waiting encode: %d (msg_err=%d)\n", wn, fio_last_msg_error()); return 1; }

    // Two joins land (seats 1, 2) - mechanically identical to today's join
    // flow, just never auto-starting: still WAITING, still n_players=8.
    const MsgHeader *hdr = (const MsgHeader *)fio_msg_header_ptr();
    if (fio_msg_decode(waiting, wn) != FIO_EOK) {
        printf("FAIL lobby waiting decode: msg_err=%d\n", fio_last_msg_error()); return 1;
    }
    const SmokeJoin jspec3[3] = { {0,"Alex"}, {1,"Sveta"}, {2,"Boris"} };
    unsigned char joins3[128];
    const int joins3_n = pack_joins(joins3, (int)sizeof joins3, jspec3, 3);
    unsigned char waiting3[2048];
    const int wn3 = fio_msg_encode(0, 2, 0xF001ULL, zero8, joins3, joins3_n, 0 /* no send clock in this smoke */, waiting3, sizeof(waiting3));
    if (wn3 <= 0) { printf("FAIL lobby waiting3 encode: %d\n", wn3); return 1; }
    if (fio_msg_decode(waiting3, wn3) != FIO_EOK) {
        printf("FAIL lobby waiting3 decode: msg_err=%d\n", fio_last_msg_error()); return 1;
    }
    if (hdr->e.phase != 0 || hdr->e.n_players != 8) {
        printf("FAIL lobby: expected WAITING/8 after 2 joins, got phase=%d n=%d\n",
               hdr->e.phase, hdr->e.n_players);
        return 1;   // never auto-starts, whatever the join count
    }

    // Start: re-adopt is already resident (the decode above), so just reseat
    // at the actual joined count (3) from the SAME locked seed, then seal LIVE.
    if (fio_reseat_game(3) != FIO_EOK) { printf("FAIL lobby reseat(3)\n"); return 1; }
    unsigned char live[2048];
    const int ln = fio_msg_encode(2 /* LIVE */, 0, 0xF001ULL, zero8, joins3, joins3_n, 0 /* no send clock in this smoke */, live, sizeof(live));
    if (ln <= 0) { printf("FAIL lobby live encode: %d (msg_err=%d)\n", ln, fio_last_msg_error()); return 1; }

    // THE claim: the wire accepts a LIVE child whose n_players (3) differs
    // from its WAITING parent's (8) - decode+replay (validation IS replay)
    // succeeds standalone, exactly as any other envelope would.
    if (fio_msg_decode(live, ln) != FIO_EOK) {
        printf("FAIL lobby live decode: msg_err=%d\n", fio_last_msg_error()); return 1;
    }
    if (hdr->e.phase != 2 || hdr->e.n_players != 3) {
        printf("FAIL lobby: expected LIVE/3 after start, got phase=%d n=%d\n",
               hdr->e.phase, hdr->e.n_players);
        return 1;
    }
    // Someone (the first attacker on the freshly-dealt 3p game) can act.
    if (fio_actor_mask() == 0) { printf("FAIL lobby: no seat can act after start\n"); return 1; }

    printf("lobby v2 OK (WAITING/8 -> 3 joins, still WAITING/8 -> reseat(3) -> LIVE/3, wire accepted)\n");
    return 0;
}

// ---------- the started bubble plays the deal ------------------------------
//
// The owner, on iMessage: "Did not see card deal". Start seals a LIVE bubble at
// turn 0, and opening it asks the kernel for that bubble's frames exactly as
// smoke_open_bubble does: adopt, share code, last events. The deal is the one
// thing such a chain has to show, so every seat and a spectator get one frame
// holding players x CARDS_PER_PLAYER deal events, round-robin from seat 0 - at
// the boundary the bubble itself claims AND at the board's floor of 0 (a cold
// open clamps to what it has already shown, which is nothing).
typedef struct { int n_deal, bad; int np; } SmokeDealCtx;
static void smoke_deal_sink(void *ctx, int index, const EvwRead *ev) {
    SmokeDealCtx *c = (SmokeDealCtx *)ctx;
    (void)index;
    if (ev->type != EVW_T_DEAL) return;
    if (ev->seat != c->n_deal % c->np || ev->n_cards != 1) c->bad = 1;
    c->n_deal++;
}

static int started_deal_check(void) {
    static const int nps[] = { 2, 4 };
    const SmokeJoin jspec[4] = { {0,"Ann"}, {1,"Bo"}, {2,"Cy"}, {3,"Di"} };
    const uint8_t zero8[8] = {0};
    for (int pi = 0; pi < 2; pi++) {
        const int np = nps[pi];
        unsigned char seed[32];
        for (int i = 0; i < 32; i++) seed[i] = (unsigned char)(i * 11 + np * 5 + 3);
        if (fio_new_game(seed, 32, np) != FIO_EOK) { printf("FAIL started deal: new_game(%d)\n", np); return 1; }
        unsigned char joins[128];
        const int joins_n = pack_joins(joins, (int)sizeof joins, jspec, np);
        unsigned char live[2048];
        const int ln = fio_msg_encode(2 /* LIVE */, 0, 0xDEA1ULL, zero8, joins, joins_n, 0, live, sizeof live);
        if (ln <= 0) { printf("FAIL started deal (%dp): LIVE encode %d\n", np, ln); return 1; }
        for (int viewer = -1; viewer < np; viewer++) {
            for (int floor_open = 0; floor_open < 2; floor_open++) {
                if (fio_msg_decode(live, ln) != FIO_EOK) { printf("FAIL started deal (%dp): decode\n", np); return 1; }
                const MsgHeader *h = (const MsgHeader *)fio_msg_header_ptr();
                if (h->e.phase != 2 || h->e.turn != 0) {
                    printf("FAIL started deal (%dp): phase %d turn %d\n", np, h->e.phase, h->e.turn); return 1;
                }
                const int n_new = h->e.n_new, turn = h->e.turn;
                int atoms_before = n_new == 255 ? turn : (n_new > 0 ? turn - n_new : -1);
                if (floor_open && atoms_before < 0) atoms_before = 0;   // MessageKernel.openChain's floor
                char code[4096];
                const int cl = fio_replay_share_code_b32(code, sizeof code);
                if (cl < 0) {
                    printf("FAIL started deal (%dp, viewer %d): the started game has no replay code (%d, detail %d)\n",
                           np, viewer, cl, fio_last_replay_error());
                    return 1;
                }
                const int fl = fio_replay_last_events_packed(code, viewer, atoms_before,
                                                             (unsigned char *)evbuf, sizeof evbuf);
                SmokeDealCtx c = { 0, 0, np };
                int q = 0;
                while (fl > 0 && q + 2 <= fl) {
                    const unsigned char *b = (const unsigned char *)evbuf;
                    const int flen = b[q] | (b[q + 1] << 8);
                    q += 2;
                    if (flen <= 0 || q + flen > fl || evwire_read(b + q, flen, 0, 0, 0, smoke_deal_sink, &c) < 0) {
                        c.bad = 1; break;
                    }
                    q += flen;
                }
                if (fl < 0 || c.bad || c.n_deal != np * CARDS_PER_PLAYER) {
                    printf("FAIL started deal (%dp, viewer %d, atoms_before %d): %d deal events (rc %d, order %s), want %d\n",
                           np, viewer, atoms_before, c.n_deal, fl, c.bad ? "broken" : "ok", np * CARDS_PER_PLAYER);
                    return 1;
                }
            }
        }
    }
    printf("started deal OK (2p and 4p, every seat and a spectator, both boundaries)\n");
    return 0;
}

// ---------- the lobby's rules checkbox (podkidnoy) --------------------------
//
// The same lobby flow, with the transfer turned off - through the API the app
// really uses, in the order it really uses it: adopt the lobby, set the rule,
// seal. Two things have to survive that: the WAITING bubble must SAY podkidnoy
// (a lobby has no body to say it in), and the Start that re-derives the locked
// seed must not quietly hand the transfer back.
static int lobby_rules_check(void) {
    unsigned char seed[32];
    for (int i = 0; i < 32; i++) seed[i] = (unsigned char)(i * 7 + 3);
    const uint8_t zero8[8] = {0};
    const MsgHeader *hdr = (const MsgHeader *)fio_msg_header_ptr();

    if (fio_new_game(seed, 32, 8) != FIO_EOK) { printf("FAIL rules new_game(8)\n"); return 1; }
    if (!fio_passing_allowed()) { printf("FAIL rules: a fresh game was not the classic one\n"); return 1; }

    // The checkbox comes OFF: the lobby is resealed, and this is the bubble the
    // others will open.
    if (fio_set_passing(0) != FIO_EOK) { printf("FAIL rules set_passing(0)\n"); return 1; }
    const SmokeJoin jspec2[2] = { {0,"Alex"}, {1,"Dima"} };
    unsigned char joins2[128];
    const int joins2_n = pack_joins(joins2, (int)sizeof joins2, jspec2, 2);
    unsigned char waiting[2048];
    const int wn = fio_msg_encode(0 /* WAITING */, 0, 0xF003ULL, zero8, joins2, joins2_n, 0, waiting, sizeof(waiting));
    if (wn <= 0) { printf("FAIL rules waiting encode: %d (msg_err=%d)\n", wn, fio_last_msg_error()); return 1; }
    if (fio_msg_decode(waiting, wn) != FIO_EOK) {
        printf("FAIL rules waiting decode: msg_err=%d\n", fio_last_msg_error()); return 1;
    }
    if (fio_msg_passing() != 0) { printf("FAIL rules: the lobby did not say podkidnoy (%d)\n", fio_msg_passing()); return 1; }

    // Start. The deal is re-derived from the locked seed at the joined count,
    // and the rules ride across it.
    if (fio_reseat_game(2) != FIO_EOK) { printf("FAIL rules reseat(2)\n"); return 1; }
    if (fio_passing_allowed()) { printf("FAIL rules: the re-deal restored the transfer\n"); return 1; }
    unsigned char live[2048];
    const int ln = fio_msg_encode(2 /* LIVE */, 0, 0xF003ULL, zero8, joins2, joins2_n, 0, live, sizeof(live));
    if (ln <= 0) { printf("FAIL rules live encode: %d (msg_err=%d)\n", ln, fio_last_msg_error()); return 1; }
    if (fio_msg_decode(live, ln) != FIO_EOK) {
        printf("FAIL rules live decode: msg_err=%d\n", fio_last_msg_error()); return 1;
    }
    if (fio_msg_passing() != 0) { printf("FAIL rules: the live game lost the rule (%d)\n", fio_msg_passing()); return 1; }

    // And the board this produces offers no transfer - which is the whole point,
    // and is read through the SAME packed menu the app draws its buttons from.
    for (int seat = 0; seat < 2; seat++) {
        char lb[8192];
        const int n = fio_legal_packed(seat, lb, (int)sizeof lb);
        if (n < 4) continue;
        // Layout (MoveWire): u32 count, then per move type(1) n_cards(1)
        // cards[n] attacks[n]. MOVE_PASS is 2 (legal.h).
        const unsigned char *p = (const unsigned char *)lb;
        long count = (long)p[0] | ((long)p[1] << 8) | ((long)p[2] << 16) | ((long)p[3] << 24);
        int q = 4;
        for (long m = 0; m < count && q + 1 < n; m++) {
            const int type = p[q], nc = p[q + 1];
            if (type == 2) { printf("FAIL rules: seat %d was offered a transfer\n", seat); return 1; }
            q += 2 + 2 * nc;
        }
    }

    printf("lobby rules OK (podkidnoy chosen, sealed, re-dealt at Start, no transfer offered)\n");
    return 0;
}

// 1.1(56) - THE SURFACE WIRE: what an open lobby is told to do with an arriving
// chain (fio_msg_surface_plan). The RULES are pinned natively (msg_wire_test's
// test_surface_delta and anim_plan_test's test_surface_plan); this is the
// crossing - the stride, the field order, and that FIO_* names the same numbers
// the planner emits, which nothing else compares.
//
// MUTATION-CHECKED: writing `passing` where `transition` goes, a stride of 5,
// and FIO_TRANS_FADE renumbered each fail here.
static int surface_wire_check(void) {
    unsigned char seed[32];
    for (int i = 0; i < 32; i++) seed[i] = (unsigned char)(i * 5 + 11);
    const uint8_t zero8[8] = {0};
    const SmokeJoin one[1] = { {0,"Alex"} };
    const SmokeJoin two[2] = { {0,"Alex"}, {1,"Dima"} };
    unsigned char j1[128], j2[128];
    const int j1n = pack_joins(j1, (int)sizeof j1, one, 1);
    const int j2n = pack_joins(j2, (int)sizeof j2, two, 2);

    if (fio_new_game(seed, 32, 8) != FIO_EOK) { printf("FAIL surface new_game\n"); return 1; }
    unsigned char lob[2048], joined[2048], live[2048];
    const int ln = fio_msg_encode(0, 0, 0xF00AULL, zero8, j1, j1n, 0, lob, sizeof lob);
    const int jn = fio_msg_encode(0, 1, 0xF00AULL, zero8, j2, j2n, 0, joined, sizeof joined);
    if (ln <= 0 || jn <= 0) { printf("FAIL surface lobby encode %d/%d\n", ln, jn); return 1; }
    if (fio_reseat_game(2) != FIO_EOK) { printf("FAIL surface reseat\n"); return 1; }
    const int vn = fio_msg_encode(2, 1, 0xF00AULL, zero8, j2, j2n, 0, live, sizeof live);
    if (vn <= 0) { printf("FAIL surface live encode %d\n", vn); return 1; }

    // THE PLAN IS THE STRUCT (anim_plan.h AnimSurfacePlan), read where it lies.
    const AnimSurfacePlan *sp = (const AnimSurfacePlan *)fio_surface_plan_ptr();

    // A JOIN ARRIVING ON A LOBBY is a snap, and a snap is the adopt the caller
    // was going to do anyway - so the wire stages NO BEAT, not "one empty beat".
    // It does carry a SETTLE, and the two halves are the 1.1(68) report: a
    // caller that reads only the beat count has no length to hold the snap on
    // screen for, and collapses the drawer over it ("i just confirmed the leave
    // snap happens mid collapse").
    if (fio_msg_surface_plan(lob, ln, joined, jn) != FIO_EOK) {
        printf("FAIL surface: a lone join was refused\n"); return 1;
    }
    if (sp->n != 0 || sp->total_ms != 0 || sp->settle_ms != fio_anim_surface_beat_ms()) {
        printf("FAIL surface lone join n=%d total=%d settle=%d\n", sp->n, sp->total_ms, sp->settle_ms);
        return 1;
    }
    // A JOIN AND A START IN ONE TEXT - the report. Two beats: the roster snaps,
    // rests, and then the table fades in.
    if (fio_msg_surface_plan(lob, ln, live, vn) != FIO_EOK) {
        printf("FAIL surface plan (msg_err=%d)\n", fio_last_msg_error()); return 1;
    }
    if (sp->n != 2) { printf("FAIL surface n_beats %d\n", sp->n); return 1; }
    const AnimSurfaceBeat *b0 = &sp->beats[0], *b1 = &sp->beats[1];
    if (b0->kind != FIO_SURFACE_ROSTER || b0->transition != FIO_TRANS_SNAP
        || b0->controls != FIO_CONTROLS_HELD || b0->duration_ms != 0 || b0->start_ms != 0) {
        printf("FAIL surface beat0 %d/%d/%d/%d/%d\n", b0->kind, b0->transition, b0->controls,
               b0->duration_ms, b0->start_ms);
        return 1;
    }
    if (b1->kind != FIO_SURFACE_BOARD || b1->transition != FIO_TRANS_FADE || b1->start_ms <= 0) {
        printf("FAIL surface beat1 %d/%d/%d\n", b1->kind, b1->transition, b1->start_ms); return 1;
    }
    const int start1 = b1->start_ms;
    if (sp->total_ms != b1->start_ms + b1->duration_ms) { printf("FAIL surface total_ms %d\n", sp->total_ms); return 1; }
    // A LONE RULES CHANGE - the beat that went missing on a real device in
    // 1.1(58) ("incoming pass toggle unfortunately is a snap too, not a
    // rotate"). One beat, a TURN, and a duration a view can actually animate:
    // the join+start case above never touches the RULES row, so nothing was
    // checking that a turn crosses this wire with its 500ms intact.
    if (fio_set_passing(0) != FIO_EOK) { printf("FAIL surface set_passing\n"); return 1; }
    unsigned char ruled[2048];
    const int rn = fio_msg_encode(0, 0, 0xF00AULL, zero8, j1, j1n, 0, ruled, sizeof ruled);
    if (fio_set_passing(1) != FIO_EOK) { printf("FAIL surface set_passing back\n"); return 1; }
    if (rn <= 0) { printf("FAIL surface ruled encode %d\n", rn); return 1; }
    if (fio_msg_surface_plan(lob, ln, ruled, rn) != FIO_EOK) {
        printf("FAIL surface rules (msg_err=%d)\n", fio_last_msg_error()); return 1;
    }
    const AnimSurfaceBeat *r0 = &sp->beats[0];
    if (sp->n != 1 || r0->kind != FIO_SURFACE_RULES || r0->transition != FIO_TRANS_TURN) {
        printf("FAIL surface rules beat %d/%d/%d\n", sp->n, r0->kind, r0->transition); return 1;
    }
    if (r0->controls != FIO_CONTROLS_LIVE || r0->duration_ms <= 0 || r0->start_ms != 0) {
        printf("FAIL surface rules shape controls=%d dur=%d start=%d\n",
               r0->controls, r0->duration_ms, r0->start_ms); return 1;
    }
    const int turn_ms = r0->duration_ms;

    // THE REVERSAL, 1.1(68): a BOARD on screen and this game's LOBBY arriving is
    // the X on a staged Start, and it crosses as one whole-surface FADE - the
    // same idiom the start wore, read the other way round. It is also the one
    // shape no text can produce, so without this row the wire's only board-side
    // answer would be "nothing".
    if (fio_msg_surface_plan(live, vn, lob, ln) != FIO_EOK) {
        printf("FAIL surface undo (msg_err=%d)\n", fio_last_msg_error()); return 1;
    }
    const AnimSurfaceBeat *u0 = &sp->beats[0];
    if (sp->n != 1 || u0->kind != FIO_SURFACE_LOBBY || u0->transition != FIO_TRANS_FADE
        || u0->controls != FIO_CONTROLS_LIVE || u0->duration_ms <= 0 || u0->start_ms != 0) {
        printf("FAIL surface undo beat %d/%d/%d/%d/%d/%d\n",
               sp->n, u0->kind, u0->transition, u0->controls, u0->duration_ms, u0->start_ms); return 1;
    }
    if (sp->settle_ms != sp->total_ms) {
        printf("FAIL surface undo settle %d vs total %d\n", sp->settle_ms, sp->total_ms); return 1;
    }

    // A board taking an ARRIVAL is handed nothing at all - no beats and, unlike
    // the lone join above, nothing to wait for either. Same two words the
    // no-op rule uses: two chains that describe the same surface settle in 0.
    if (fio_msg_surface_plan(live, vn, live, vn) != FIO_EOK) {
        printf("FAIL surface: a board was refused\n"); return 1;
    }
    if (sp->n != 0 || sp->settle_ms != 0) {
        printf("FAIL surface board n=%d settle=%d\n", sp->n, sp->settle_ms); return 1;
    }
    if (fio_msg_surface_plan(lob, ln, live, 3) != FIO_EMSG) {
        printf("FAIL surface: a truncated chain was accepted\n"); return 1;
    }
    printf("surface wire OK (join+start = snap then fade at %dms, "
           "rules alone = one turn of %dms, a discarded start fades back)\n",
           start1, turn_ms);
    return 0;
}

// THE SHAPE OF A SEQUENCE, over the bytes a board would hold (fio_beats
// and the role beat). Portable proof that the crossing packs what the Swift
// decoder reads: the beat stride, the flags byte, the out and attack-pass seat
// masks and the 52-bit placed set. The rules themselves are pinned in
// tests/tests.c; this is the layout.
//
// MUTATION-CHECKED against c/ios/ios_api.c, one at a time: the placed id set
// written little-endian at the wrong offset, the beat stride written as 16, the
// out mask and the attack-pass mask swapped, and the role answer returning the
// FINAL defender in the first_attacker slot. Each fails here.
static int beats_wire_check(void) {
    // Seat 0 attacks with one card, seat 1 covers with two (one move, two
    // events), a bout end follows, and seat 1 goes out on the way.
    //   type, seat, has_good, good, n_ids, ids...
    const unsigned char in[] = {
        FIO_BEATS_VERSION, 5,
        4, 0, 1, 0x04, 1, 6,          // ATTACK_PASS seat 0, card 6, good mask 0b100
        5, 1, 1, 0x00, 1, 22,         // COVER seat 1, card 22, good cleared
        5, 1, 1, 0x00, 1, 30,         // COVER seat 1, card 30 - the same move
        8, 1, 0, 0x00, 0,             // OUT seat 1 - a notice
        10, 0xFF, 1, 0x00, 0,         // CARDS_TO_TRASH, no seat
    };
    // THE BEATS ARE THE STRUCT (anim_plan.h AnimBeats), read where they lie.
    const AnimBeats *bs = (const AnimBeats *)fio_beats_ptr();
    if (fio_beats(in, (int)sizeof in) != FIO_EOK) { printf("FAIL beats build\n"); return 1; }
    if (bs->n_beats != 4) { printf("FAIL beats %d\n", bs->n_beats); return 1; }
    if (bs->first_good_mask != 0x04) { printf("FAIL beats first good mask\n"); return 1; }

    if (bs->placed_ids != (((unsigned long long)1 << 6) | ((unsigned long long)1 << 22)
                         | ((unsigned long long)1 << 30))) {
        printf("FAIL beats placed set %llx\n", (unsigned long long)bs->placed_ids); return 1;
    }

    const AnimBeat *b0 = &bs->beats[0], *b1 = &bs->beats[1];
    if (b0->first != 0 || b0->n_events != 1 || b0->type != 4 || b0->seat != 0) { printf("FAIL beat 0 head\n"); return 1; }
    if (b1->first != 1 || b1->n_events != 2 || b1->type != 5 || b1->seat != 1) { printf("FAIL beat 1 head\n"); return 1; }
    // The two covers are one beat, it holds before the sweep, and it adopts the
    // out notice behind it.
    if ((b1->flags & ANIM_BEAT_HOLDS) == 0) { printf("FAIL beat 1 does not hold\n"); return 1; }
    if ((b0->flags & ANIM_BEAT_HOLDS) != 0) { printf("FAIL the attack holds\n"); return 1; }
    if (b1->outs_mask != (1u << 1)) { printf("FAIL beat 1 outs %u\n", b1->outs_mask); return 1; }
    if (b0->outs_mask != 0) { printf("FAIL the attack adopted an out\n"); return 1; }
    if (b0->attack_pass_seats != (1u << 0) || b1->attack_pass_seats != 0) { printf("FAIL attack-pass seats\n"); return 1; }
    if (b1->good_mask != 0) { printf("FAIL beat 1 good mask\n"); return 1; }
    if (b1->placed_ids != (((unsigned long long)1 << 22) | ((unsigned long long)1 << 30))) {
        printf("FAIL beat 1 placed %llx\n", (unsigned long long)b1->placed_ids); return 1;
    }

    // The role beat, answered off that same beat: seat 0 is defending in the
    // board the badges are WEARING and laid a card, so it is a transfer.
    int roles[FIO_ROLES_OUT];
    if (fio_roles_pass_hand_off(0, 3, 0x04, (int)b0->attack_pass_seats, 1, 3, roles) != 1) {
        printf("FAIL hand-off not seen\n"); return 1;
    }
    if (roles[0] != 1 || roles[1] != 3 || roles[2] != 0x04) {
        printf("FAIL hand-off roles %d/%d/%d\n", roles[0], roles[1], roles[2]); return 1;
    }
    if (fio_roles_pass_hand_off(2, 3, 0x04, (int)b0->attack_pass_seats, 1, 3, roles) != 0) {
        printf("FAIL an attacker's throw read as a transfer\n"); return 1;
    }
    if (fio_roles_goods_cleared(1, 3, 0x04, b1->good_mask, roles) != 1 || roles[2] != 0) {
        printf("FAIL the good the throw-in cleared\n"); return 1;
    }
    if (fio_roles_goods_opening(1, 3, 0x00, bs->first_good_mask, roles) != 1 || roles[2] != 0x04) {
        printf("FAIL the good this stream opens on\n"); return 1;
    }
    if (fio_badge_drops_as_cards_leave(4) != 1 || fio_badge_drops_as_cards_leave(6) != 0) {
        printf("FAIL badge direction\n"); return 1;
    }

    // A foreign version and a truncated stream are refused, never half-read.
    unsigned char bad[sizeof in];
    memcpy(bad, in, sizeof in);
    bad[0] = 9;
    if (fio_beats(bad, (int)sizeof bad) != FIO_EPARSE) {
        printf("FAIL beats accepted a foreign version\n"); return 1;
    }
    if (fio_beats(in, 8) != FIO_EPARSE) {
        printf("FAIL beats accepted a truncated stream\n"); return 1;
    }
    printf("beats wire OK (4 beats)\n");
    return 0;
}

// THE PRE-BOUT TABLE, over the bytes a board would hold. The rule is pinned in
// tests/tests.c; this is the layout, and the two answers it can give.
//
// The fixture is the owner's round-12 report as ids: the 6 of diamonds (44)
// covered by the king of hearts (25), and a bare king of diamonds (51). Three
// cards, TWO battles - a flat reading would say three.
//
// MUTATION-CHECKED against c/ios/ios_api.c, one at a time: the paired flag
// written at the wrong offset, the head written as 2, the prior board's bytes
// consumed as one per battle rather than two, and the "no prior" sentinel read
// as a count of 254. Each fails here. Both bounds fault on the guard page when
// loosened, for the reason the plan's do.
static int pretable_wire_check(void) {
    const unsigned char in[] = {
        FIO_PRETABLE_VERSION, 2, 2, 44, 25, 51, FIO_PRETABLE_NONE,
        4, FIO_PRETABLE_NONE, 1, 51,          // ATTACK_PASS, no board, laid card 51
        6, FIO_PRETABLE_NONE, 3, 44, 51, 25,  // PICKUP, no board, took all three
    };
    unsigned char out[512];
    int n = fio_pre_bout_table_packed(in, (int)sizeof in, (char *)out, sizeof out);
    if (n != FIO_PRETABLE_HEAD + 4) { printf("FAIL pre-bout rc=%d\n", n); return 1; }
    if (out[0] != FIO_PRETABLE_VERSION || out[1] != 2 || out[2] != 1) {
        printf("FAIL pre-bout header %d/%d/%d\n", out[0], out[1], out[2]); return 1;
    }
    if (out[3] != 44 || out[4] != 25 || out[5] != 51 || out[6] != FIO_PRETABLE_NONE) {
        printf("FAIL pre-bout table %d+%d,%d+%d\n", out[3], out[4], out[5], out[6]); return 1;
    }

    // With no prior board there is nothing but the flat reading, and it says so.
    unsigned char flat[sizeof in];
    memcpy(flat, in, sizeof in);
    flat[2] = FIO_PRETABLE_NONE;
    // …which shortens the input by the prior board's four bytes.
    memmove(flat + 3, flat + 7, sizeof in - 7);
    n = fio_pre_bout_table_packed(flat, (int)sizeof in - 4, (char *)out, sizeof out);
    if (n != FIO_PRETABLE_HEAD + 6 || out[1] != 3 || out[2] != 0) {
        printf("FAIL pre-bout flat rc=%d n=%d paired=%d\n", n, out[1], out[2]); return 1;
    }
    if (out[3] != 44 || out[4] != FIO_PRETABLE_NONE || out[7] != 25) {
        printf("FAIL pre-bout flat cells\n"); return 1;
    }

    unsigned char bad[sizeof in];
    const struct { int at; unsigned char to; int want; const char *what; } forged[] = {
        { 0, 9,   FIO_EPARSE, "a foreign version" },
        { 1, 200, FIO_ECAP,   "more events than the rule holds" },
        { 2, 60,  FIO_EPARSE, "a prior board wider than the buffer" },
        { 3, 52,  FIO_EPARSE, "a prior card off the end of the deck" },
        { 16, 52, FIO_EPARSE, "a swept card off the end of the deck" },
        { 9, 40,  FIO_EPARSE, "an event claiming more cards than it carries" },
    };
    for (int i = 0; i < (int)(sizeof forged / sizeof forged[0]); i++) {
        memcpy(bad, in, sizeof in);
        bad[forged[i].at] = forged[i].to;
        if (fio_pre_bout_table_packed(bad, (int)sizeof bad, (char *)out, sizeof out)
            != forged[i].want) {
            printf("FAIL pre-bout accepted %s\n", forged[i].what); return 1;
        }
    }

    // A BOARD HOLDING A CARD NOBODY CAN NAME is neither a corrupt wire nor a
    // board: the answer is a table to be laid out, and that cell has no face
    // (ios_api.h, fio_table_encode). It is consumed off the wire and the rule
    // proceeds as if no board came. Over the pickup above that is the flat
    // reading, which the exact-account test would have reached anyway - so the
    // case that PROVES the rule is a discard, whose table is taken off the
    // last board with cards on it unchecked. With the cell honoured, that
    // board is skipped and there is no table; without it, a 0xFF cell reaches
    // the host to be drawn as a card.
    unsigned char masked[sizeof in];
    memcpy(masked, in, sizeof in);
    masked[4] = FIO_TABLE_UNKNOWN;   // the 6d's cover, which the viewer may not see
    n = fio_pre_bout_table_packed(masked, (int)sizeof masked, (char *)out, sizeof out);
    if (n != FIO_PRETABLE_HEAD + 6 || out[1] != 3 || out[2] != 0) {
        printf("FAIL pre-bout masked prior rc=%d n=%d paired=%d (want the flat reading)\n",
               n, out[1], out[2]); return 1;
    }
    const unsigned char discard_in[] = {
        FIO_PRETABLE_VERSION, 2, FIO_PRETABLE_NONE,   // no prior board
        5, 1, 44, FIO_TABLE_UNKNOWN, 0,               // COVER: 6d under a card the viewer may not see
        7, 0, 0,                                      // DISCARD: the emptied table
    };
    n = fio_pre_bout_table_packed(discard_in, (int)sizeof discard_in, (char *)out, sizeof out);
    if (n != FIO_PRETABLE_HEAD || out[1] != 0) {
        printf("FAIL pre-bout masked discard rc=%d n=%d (a board nobody can lay out was laid out)\n",
               n, out[1]); return 1;
    }

    // EVERY short prefix, flush against a PROT_NONE guard page - see the plan's
    // loop for why a return code is not enough on its own.
    const long page = sysconf(_SC_PAGESIZE);
    unsigned char *probe = mmap(0, (size_t)page * 2, PROT_READ | PROT_WRITE,
                                MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (probe == MAP_FAILED || mprotect(probe + page, (size_t)page, PROT_NONE) != 0) {
        printf("FAIL pre-bout guard page\n"); return 1;
    }
    for (int L = 0; L <= (int)sizeof in; L++) {
        unsigned char *edge = probe + page - L;
        memcpy(edge, in, (size_t)L);
        const int r = fio_pre_bout_table_packed(edge, L, (char *)out, sizeof out);
        if (L < (int)sizeof in ? (r >= 0) : (r <= 0)) {
            printf("FAIL pre-bout at %d bytes rc=%d\n", L, r); return 1;
        }
    }
    munmap(probe, (size_t)page * 2);
    if (fio_pre_bout_table_packed(in, (int)sizeof in, (char *)out, FIO_PRETABLE_HEAD)
        != FIO_ECAP) {
        printf("FAIL pre-bout wrote past its buffer\n"); return 1;
    }
    printf("pre-bout table wire OK (2 battles paired, 3 cells flat)\n");
    return 0;
}

// THE CONFLICT MODEL, over the bytes a board would hold. The rule is pinned in
// tests/tests.c; this is the layout and the two answers it carries back at once
// - the per-motion verdicts and the reversal's shape.
//
// The fixture: an arriving chain that MOVES the king of diamonds (51), opens on
// a table holding the 6 of diamonds (44) covered by the king of hearts (25),
// and shows the 10 of spades (9) in my hand. Two flown groups over that.
//
// MUTATION-CHECKED against c/ios/ios_api.c, one at a time: the verdicts written
// before the count, the step sizes written after the indices, the group counts
// read as motion counts, and the "no card" sentinel read as id 254. Each fails
// here. Both bounds fault on the guard page when loosened, as the plan's do.
static int conflict_wire_check(void) {
    // The chain transport is what a reversal IS - motions the caller already
    // knows are doomed, which only a total order can know. Unset, the kernel
    // refuses to answer (FIO_ETRANSPORT) rather than picking a client.
    unsigned char tprobe[] = { FIO_CONFLICT_VERSION, 0, 0, 0, 1, 1, 30, FIO_CONFLICT_DEST_TABLE };
    unsigned char tpout[64];
    if (fio_set_transport(FIO_TRANSPORT_UNSET) != FIO_EOK) { printf("FAIL transport unset\n"); return 1; }
    if (fio_transport() != FIO_TRANSPORT_UNSET) { printf("FAIL transport readback\n"); return 1; }
    if (fio_conflict_packed(tprobe, (int)sizeof tprobe, (char *)tpout, sizeof tpout) != FIO_ETRANSPORT) {
        printf("FAIL conflict answered with no transport set\n"); return 1;
    }
    if (fio_set_transport(FIO_TRANSPORT_CHAIN) != FIO_EOK) { printf("FAIL transport chain\n"); return 1; }
    if (fio_transport() != FIO_TRANSPORT_CHAIN) { printf("FAIL transport chain readback\n"); return 1; }

    const unsigned char in[] = {
        FIO_CONFLICT_VERSION,
        1, 51,                  // the arriving stream moves the king of diamonds
        1, 44, 25,              // …opening on a table of 6d covered by kh
        1, 9,                   // …with the 10 of spades in my hand
        2, 2, 3,                // two flown groups, of two and three motions
        44, FIO_CONFLICT_DEST_TABLE,    // stands on the opening table   -> KEEP
        30, FIO_CONFLICT_DEST_TABLE,    // nothing accounts for it       -> REVERT
        51, FIO_CONFLICT_DEST_TABLE,    // the arriving replay moves it  -> CLEAR
        9,  FIO_CONFLICT_DEST_MY_HAND,  // my hand holds it there        -> KEEP
        7,  FIO_CONFLICT_DEST_MY_HAND,  // my hand does not              -> REVERT
    };
    unsigned char out[512];
    int n = fio_conflict_packed(in, (int)sizeof in, (char *)out, sizeof out);
    if (n != 12) { printf("FAIL conflict rc=%d\n", n); return 1; }
    if (out[0] != FIO_CONFLICT_VERSION || out[1] != 5) {
        printf("FAIL conflict header %d/%d\n", out[0], out[1]); return 1;
    }
    if (out[2] != FIO_CONFLICT_V_KEEP   || out[3] != FIO_CONFLICT_V_REVERT
        || out[4] != FIO_CONFLICT_V_CLEAR || out[5] != FIO_CONFLICT_V_KEEP
        || out[6] != FIO_CONFLICT_V_REVERT) {
        printf("FAIL conflict verdicts %d%d%d%d%d\n",
               out[2], out[3], out[4], out[5], out[6]); return 1;
    }
    // Two steps, LAST group first, one flight each: the second group's 7 before
    // the first group's 30.
    if (out[7] != 2 || out[8] != 1 || out[9] != 1 || out[10] != 4 || out[11] != 1) {
        printf("FAIL conflict reversal %d [%d,%d] [%d,%d]\n",
               out[7], out[8], out[9], out[10], out[11]); return 1;
    }

    // A masked back names nothing and is KEPT, on any destination - the wire
    // has to carry "no identity" as well as a card.
    unsigned char masked[sizeof in];
    memcpy(masked, in, sizeof in);
    masked[13] = FIO_CONFLICT_NONE;   // the REVERT motion's card
    n = fio_conflict_packed(masked, (int)sizeof masked, (char *)out, sizeof out);
    if (n <= 0 || out[3] != FIO_CONFLICT_V_KEEP) {
        printf("FAIL conflict masked back rc=%d v=%d\n", n, out[3]); return 1;
    }

    // A CARD NOBODY CAN NAME on the opening table is TAKEN, not refused, and
    // its named neighbour still stands: the 6d covered by a card the viewer may
    // not see is still the 6d on the table, so the motion that put it there
    // keeps. Refusing the board here would revert that card for no reason;
    // reading the cell as bare would be wrong the other way on the pre-bout
    // table, which is why the byte is its own (ios_api.h, fio_table_encode).
    memcpy(masked, in, sizeof in);
    masked[5] = FIO_TABLE_UNKNOWN;    // the king of hearts, masked
    n = fio_conflict_packed(masked, (int)sizeof masked, (char *)out, sizeof out);
    if (n != 12 || out[2] != FIO_CONFLICT_V_KEEP || out[3] != FIO_CONFLICT_V_REVERT) {
        printf("FAIL conflict masked cover rc=%d v=%d/%d (the 6d must still stand)\n",
               n, out[2], out[3]); return 1;
    }

    unsigned char bad[sizeof in];
    const struct { int at; unsigned char to; int want; const char *what; } forged[] = {
        { 0, 9,   FIO_EPARSE, "a foreign version" },
        { 1, 200, FIO_EPARSE, "more moved cards than the buffer holds" },
        { 2, 52,  FIO_EPARSE, "a moved card off the end of the deck" },
        { 3, 60,  FIO_EPARSE, "an opening table wider than the buffer" },
        { 4, 52,  FIO_EPARSE, "an opening-table card off the end of the deck" },
        { 6, 60,  FIO_EPARSE, "a hand wider than the buffer" },
        { 7, 52,  FIO_EPARSE, "a hand card off the end of the deck" },
        { 8, 200, FIO_ECAP,   "more groups than the rule holds" },
        { 9, 200, FIO_EPARSE, "a group wider than the motions it carries" },
        { 11, 52, FIO_EPARSE, "a flown card off the end of the deck" },
        { 12, 9,  FIO_EPARSE, "a motion that went nowhere nameable" },
    };
    for (int i = 0; i < (int)(sizeof forged / sizeof forged[0]); i++) {
        memcpy(bad, in, sizeof in);
        bad[forged[i].at] = forged[i].to;
        if (fio_conflict_packed(bad, (int)sizeof bad, (char *)out, sizeof out)
            != forged[i].want) {
            printf("FAIL conflict accepted %s\n", forged[i].what); return 1;
        }
    }

    // EVERY short prefix, flush against a PROT_NONE guard page.
    const long page = sysconf(_SC_PAGESIZE);
    unsigned char *probe = mmap(0, (size_t)page * 2, PROT_READ | PROT_WRITE,
                                MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (probe == MAP_FAILED || mprotect(probe + page, (size_t)page, PROT_NONE) != 0) {
        printf("FAIL conflict guard page\n"); return 1;
    }
    for (int L = 0; L <= (int)sizeof in; L++) {
        unsigned char *edge = probe + page - L;
        memcpy(edge, in, (size_t)L);
        const int r = fio_conflict_packed(edge, L, (char *)out, sizeof out);
        if (L < (int)sizeof in ? (r >= 0) : (r <= 0)) {
            printf("FAIL conflict at %d bytes rc=%d\n", L, r); return 1;
        }
    }
    munmap(probe, (size_t)page * 2);
    if (fio_conflict_packed(in, (int)sizeof in, (char *)out, 4) != FIO_ECAP) {
        printf("FAIL conflict wrote past its buffer\n"); return 1;
    }

    // The dest mapping, which decides which side of the arriving board a
    // motion's standing check reads.
    if (fio_conflict_dest(4, 2, 0) != FIO_CONFLICT_DEST_TABLE
        || fio_conflict_dest(6, 0, 0) != FIO_CONFLICT_DEST_MY_HAND
        || fio_conflict_dest(6, 2, 0) != FIO_CONFLICT_DEST_POOL
        || fio_conflict_dest(-1, 0, 0) != FIO_CONFLICT_DEST_POOL) {
        printf("FAIL conflict dest mapping\n"); return 1;
    }
    printf("conflict wire OK (5 verdicts, 2 reversal steps)\n");
    return 0;
}

// THE BOARD'S SETS AND SMALL RULES, across the bridge. These cross as ints and
// u64 bitsets rather than as packed records, so what this proves is the CROSSING
// - the bitset arithmetic survives the ABI, the array readers stay inside the
// lengths they were given, and the packed finish rows come back in the layout
// the header states.
//
// MUTATION-CHECKED on the bridge, each caught by the check it is named for:
// fio_veil_grid pinned to sweeping=1 ("FAIL grid live"); fio_selection_after_tap
// handed the hand as its own state ("FAIL selection at card 0"); fio_fan_cards
// forwarding `cap` as the hand length ("FAIL fan cards"); fio_finish_rows
// writing the row count where the seat count goes ("FAIL finish rows total is
// the seat count" - which needed a roster with fewer rows than seats to see at
// all, and survived until one was added); fio_shown_table returning the sweeping
// flag rather than the choice ("FAIL shown table").
#define SMOKE_ID(suit, value) ((unsigned char)((suit) * 13 + ((value) - 1)))
#define SMOKE_SET(id) ((uint64_t)1 << (id))

static int board_rules_check(void) {
    const unsigned char six = SMOKE_ID(0, 6), nine = SMOKE_ID(1, 9), ace = SMOKE_ID(3, 13);

    // The veil's four outs, with the LAST card of the deck in the sets: a dense
    // id off by one is invisible everywhere else.
    if (fio_veil_veiled(SMOKE_SET(six), SMOKE_SET(ace), 0, 0, 0, 0)
        != (SMOKE_SET(six) | SMOKE_SET(ace))) {
        printf("FAIL veil union\n"); return 1;
    }
    if (fio_veil_veiled(0, 0, 1, SMOKE_SET(six), 1, SMOKE_SET(six) | SMOKE_SET(ace))
        != SMOKE_SET(ace)) {
        printf("FAIL veil live source\n"); return 1;
    }
    if (fio_veil_veiled(0, 0, 0, SMOKE_SET(six), 1, SMOKE_SET(ace)) != 0
        || fio_veil_veiled(0, 0, 1, SMOKE_SET(six), 0, SMOKE_SET(ace)) != 0) {
        printf("FAIL veil live source needs both halves\n"); return 1;
    }
    if (fio_veil_flying(SMOKE_SET(six) | SMOKE_SET(ace), SMOKE_SET(ace)) != SMOKE_SET(six)) {
        printf("FAIL veil flying\n"); return 1;
    }
    if (fio_veil_hand_slot_deferred(SMOKE_SET(six) | SMOKE_SET(ace), 0, SMOKE_SET(ace))
        != SMOKE_SET(six)) {
        printf("FAIL veil deferral\n"); return 1;
    }
    if (fio_veil_fan(SMOKE_SET(six) | SMOKE_SET(ace), SMOKE_SET(ace)) != SMOKE_SET(six)) {
        printf("FAIL veil fan\n"); return 1;
    }

    uint64_t hidden = 0, flying = 0;
    fio_veil_grid(0, SMOKE_SET(six), SMOKE_SET(nine), SMOKE_SET(ace), SMOKE_SET(nine),
                  SMOKE_SET(six), &hidden, &flying);
    if (hidden != SMOKE_SET(six) || flying != SMOKE_SET(six)) {
        printf("FAIL grid live\n"); return 1;
    }
    fio_veil_grid(1, SMOKE_SET(six), SMOKE_SET(nine), SMOKE_SET(ace), SMOKE_SET(six),
                  SMOKE_SET(six), &hidden, &flying);
    if (hidden != (SMOKE_SET(nine) | SMOKE_SET(ace)) || flying != SMOKE_SET(six)) {
        printf("FAIL grid sweeping\n"); return 1;
    }

    uint64_t reveal = 0, carry = 0;
    fio_veil_teardown(SMOKE_SET(six), SMOKE_SET(ace), 1, &reveal, &carry);
    if (reveal != (SMOKE_SET(six) | SMOKE_SET(ace)) || carry != 0) {
        printf("FAIL teardown newest\n"); return 1;
    }
    fio_veil_teardown(SMOKE_SET(six), SMOKE_SET(ace), 0, &reveal, &carry);
    if (reveal != 0 || carry != (SMOKE_SET(six) | SMOKE_SET(ace))) {
        printf("FAIL teardown superseded\n"); return 1;
    }
    fio_veil_handover(SMOKE_SET(six) | SMOKE_SET(ace), SMOKE_SET(ace), &reveal, &carry);
    if (reveal != SMOKE_SET(six) || carry != SMOKE_SET(ace)) {
        printf("FAIL handover\n"); return 1;
    }

    if (fio_veil_unstarted_replay(1, 2) != 1 || fio_veil_unstarted_replay(0, 2) != 0
        || fio_veil_unstarted_replay(1, 0) != 0) {
        printf("FAIL unstarted replay\n"); return 1;
    }
    if (fio_holdback_is_mine(7, 7) != 1 || fio_holdback_is_mine(8, 7) != 0) {
        printf("FAIL holdback epoch\n"); return 1;
    }
    if (fio_shown_ledger_allows(FIO_CLAIM_BYSTANDER, 1) != 0
        || fio_shown_ledger_allows(FIO_CLAIM_BYSTANDER, 0) != 1
        || fio_shown_ledger_allows(FIO_CLAIM_SEQUENCE, 1) != 1
        || fio_shown_ledger_allows(FIO_CLAIM_ARMING, 1) != 1
        || fio_shown_ledger_allows(FIO_CLAIM_HAND_OFF, 1) != 1) {
        printf("FAIL ledger ownership\n"); return 1;
    }
    // The two sounds that are not steps (anim_role_cue, anim_finish_cue): the
    // scalars cross in the order the header gives them.
    if (fio_role_cue(1, 0, 0x1, 1, 0, 0x5) != ANIM_CUE_GOOD
        || fio_role_cue(1, 0, 0x5, 1, 0, 0x1) != ANIM_CUE_NONE
        || fio_role_cue(1, 0, 0x1, 2, 0, 0x1) != ANIM_CUE_HAND_OFF
        || fio_role_cue(1, 0, 0x1, -1, -1, 0x1) != ANIM_CUE_NONE
        || fio_finish_cue(NULL, 0, -1, 3, 0) != ANIM_CUE_NONE
        || fio_finish_cue((const uint8_t[]){ 0, 1 }, 2, 2, 3, 2) != ANIM_CUE_FOOL
        || fio_finish_cue((const uint8_t[]){ 0, 1 }, 2, 2, 3, 0) != ANIM_CUE_FINISH
        || fio_finish_cue((const uint8_t[]){ 0, 1 }, 2, 2, 3, -1) != ANIM_CUE_FINISH
        // a repetition draw: seat 0 went out, seats 1 and 2 are both fools
        || fio_finish_cue((const uint8_t[]){ 0 }, 1, 1, 3, 2) != ANIM_CUE_FOOL
        || fio_finish_cue((const uint8_t[]){ 0 }, 1, 1, 3, 0) != ANIM_CUE_FINISH) {
        printf("FAIL sound cues\n"); return 1;
    }
    // What could sound next: a lobby can only deal, and the scalars cross in
    // AnimCueAsk's order (an uncovered attack is n_battles 1, n_covered 0).
    if (fio_cues_next(GAME_STATUS_WAITING, 0, 2, 0, 0, 0, 0) != ((1u << ANIM_CUE_DEAL) | (1u << ANIM_CUE_DEAL_LAND) | (1u << ANIM_CUE_TURN) | (1u << ANIM_CUE_FLIP))
        || !(fio_cues_next(GAME_STATUS_PLAYING, 0, 2, 1, 0, 1, 20) & (1u << ANIM_CUE_COVER))
        || (fio_cues_next(GAME_STATUS_PLAYING, 0, 2, 1, 1, 1, 20) & (1u << ANIM_CUE_COVER))
        || (fio_cues_next(GAME_STATUS_PLAYING, -1, 2, 1, 0, 0, 0) & (1u << ANIM_CUE_FOOL))
        || !(fio_cues_next(GAME_STATUS_PLAYING, 1, 2, 1, 0, 0, 0) & (1u << ANIM_CUE_FOOL))) {
        printf("FAIL next cues\n"); return 1;
    }
    // How loud a dealt card lands at a seat (anim_seat_gain_pm): one's own at
    // full, at four seats a neighbour -4.7 dB and the seat across -6.8 dB, a
    // spectator hears every seat at full.
    if (fio_seat_gain_pm(0, 0, 4) != 1000 || fio_seat_gain_pm(0, 1, 4) != 585
        || fio_seat_gain_pm(0, 2, 4) != 455 || fio_seat_gain_pm(0, 3, 4) != 585
        || fio_seat_gain_pm(-1, 2, 4) != 1000) {
        printf("FAIL seat gain %d %d %d\n", fio_seat_gain_pm(0, 1, 4), fio_seat_gain_pm(0, 2, 4), fio_seat_gain_pm(-1, 2, 4));
        return 1;
    }
    // What a cue plays: soundgen's table as this build links it, and the
    // strike rules over it (cue_voice.h; their cases are anim_plan_test's).
    {
        const int n = fio_cue_n_takes();
        int voiced = 0;
        for (int i = 0; i < n; i++) {
            const CueTakeRow *t = fio_cue_take(i);
            if (!t || t->name_len == 0 || t->name_len >= CUE_NAME_MAX || strlen(t->name) != t->name_len
                || t->cue == ANIM_CUE_NONE || t->cue >= ANIM_N_CUES || t->cue == ANIM_CUE_REVERT
                || t->rate <= 0 || t->n_samples <= 0) {
                printf("FAIL cue take %d\n", i); return 1;
            }
            voiced |= 1 << t->cue;
        }
        // Every cue the kernel can make has a sound, but REVERT, which is
        // another's backwards.
        const int want = ((1 << ANIM_N_CUES) - 1) & ~(1 << ANIM_CUE_NONE) & ~(1 << ANIM_CUE_REVERT);
        if (n < 100 || voiced != want || fio_cue_take(n) || fio_cue_take(-1)) {
            printf("FAIL cue table: %d takes, cues 0x%x\n", n, voiced); return 1;
        }
        fio_cue_seed(7);
        // A deal with no time before it plays a TIGHT take, whole, from now (the lift has ONE take, so
        // with no time it plays that, late); with a second to go an ordinary one, its anchor before
        // the moment.
        const CueStrike *lone = fio_cue_strike(ANIM_CUE_LIFT, 0, 1, 0, 1000);
        const CueTakeRow *tlone = lone->take >= 0 ? fio_cue_take(lone->take) : NULL;
        if (!tlone || tlone->role != CUE_ROLE_MAIN || lone->start_us != 0) {
            printf("FAIL cue strike lift now\n"); return 1;
        }
        const CueStrike *now = fio_cue_strike(ANIM_CUE_DEAL, 0, 1, 0, 1000);
        const CueTakeRow *tn = now->take >= 0 ? fio_cue_take(now->take) : NULL;
        if (!tn || tn->role != CUE_ROLE_TIGHT || now->start_us != 0 || now->prelude != -1 || now->gain_pm != 1000) {
            printf("FAIL cue strike now\n"); return 1;
        }
        // THE FIRST CARD OF A DEAL OPENS ITS RUN: with a second to go it still plays a tight take, its
        // anchor on the moment (cue_table_strike_opening); and the pass's slide is heard after its moment.
        const CueStrike *op = cue_table_strike_opening(ANIM_CUE_DEAL, 1000000, 1, 0, 1000);
        const CueTakeRow *top = op->take >= 0 ? fio_cue_take(op->take) : NULL;
        if (!top || top->role != CUE_ROLE_TIGHT || op->start_us != 1000000 - top->anchor_us
            || cue_table_late_us(ANIM_CUE_PASS) <= 0 || cue_table_late_us(ANIM_CUE_LIFT) != 0) {
            printf("FAIL cue strike opening / late\n"); return 1;
        }
        const CueStrike *later = fio_cue_strike(ANIM_CUE_LIFT, 1000000, 1, 0, 1000);
        const CueTakeRow *tl = later->take >= 0 ? fio_cue_take(later->take) : NULL;
        if (!tl || tl->role != CUE_ROLE_MAIN || later->start_us != 1000000 - tl->anchor_us) {
            printf("FAIL cue strike later\n"); return 1;
        }
        // A sweep of ten cards is gathered in four strokes first; a refused
        // attack is PLACE backwards, with none; a dealt card at a far seat is
        // struck at the seat's level; a cue with nothing to undo is silent.
        const CueStrike *sw = fio_cue_strike(ANIM_CUE_SWEEP, 5000000, 10, 0, 1000);
        const CueTakeRow *tp = sw->prelude >= 0 ? fio_cue_take(sw->prelude) : NULL;
        if (!tp || tp->cue != ANIM_CUE_SWEEP || tp->role != CUE_ROLE_PRELUDE || tp->level != 4
            || sw->prelude_start_us != 5000000 - tp->anchor_us) {
            printf("FAIL cue strike sweep\n"); return 1;
        }
        const CueStrike *rv = fio_cue_strike(ANIM_CUE_REVERT, 0, 1, ANIM_CUE_PLACE, 1000);
        const CueTakeRow *tr = rv->take >= 0 ? fio_cue_take(rv->take) : NULL;
        if (!tr || tr->cue != ANIM_CUE_PLACE || !rv->backwards || rv->prelude != -1) {
            printf("FAIL cue strike revert\n"); return 1;
        }
        if (((const CueStrike *)fio_cue_strike(ANIM_CUE_DEAL_LAND, 0, 1, 0, fio_seat_gain_pm(0, 2, 4)))->gain_pm != 455
            || ((const CueStrike *)fio_cue_strike(ANIM_CUE_REVERT, 0, 1, ANIM_CUE_NONE, 1000))->take != -1) {
            printf("FAIL cue strike gain / silent revert\n"); return 1;
        }
        // THE TUNER'S TABLE (cue_table_load): the linked table as bytes, one row moved and
        // one mix changed, is taken in its place; bytes that are not such a table are
        // refused and change nothing; the linked table's own bytes put it back.
        {
            const int nb = 8 + n * (int)sizeof(CueTakeRow) + ANIM_N_CUES * (int)sizeof(CueMix);
            unsigned char *orig = malloc((size_t)nb), *b = malloc((size_t)nb);
            const uint32_t magic = CUE_TABLE_MAGIC;
            const int32_t rows = n;
            memcpy(orig, &magic, 4);
            memcpy(orig + 4, &rows, 4);
            for (int i = 0; i < n; i++) memcpy(orig + 8 + i * (int)sizeof(CueTakeRow), fio_cue_take(i), sizeof(CueTakeRow));
            unsigned char *mixes = orig + 8 + n * (int)sizeof(CueTakeRow);
            memset(mixes, 0, ANIM_N_CUES * sizeof(CueMix));
            for (int k = 1; k < ANIM_N_CUES; k++) memcpy(mixes + k * (int)sizeof(CueMix), cue_table_mix(k), sizeof(CueMix));
            const int32_t anchor0 = ((const CueTakeRow *)fio_cue_take(0))->anchor_us, gain_lift = cue_table_mix(ANIM_CUE_LIFT)->gain_pm;
            memcpy(b, orig, (size_t)nb);
            ((CueTakeRow *)(void *)(b + 8))->anchor_us = anchor0 + 1234;
            ((CueMix *)(void *)(b + 8 + n * (int)sizeof(CueTakeRow) + ANIM_CUE_LIFT * (int)sizeof(CueMix)))->gain_pm = 777;
            if (cue_table_load(b, nb) != 0 || fio_cue_n_takes() != n
                || ((const CueTakeRow *)fio_cue_take(0))->anchor_us != anchor0 + 1234
                || cue_table_mix(ANIM_CUE_LIFT)->gain_pm != 777
                || ((const CueStrike *)fio_cue_strike(ANIM_CUE_LIFT, 1000000, 1, 0, 1000))->gain_pm != 777) {
                printf("FAIL cue table load\n"); return 1;
            }
            // Refused: a wrong magic, a byte short or over, a row of no cue, and a name
            // length past the field on the LAST row, whose next byte (the empty mix row
            // of NONE) is 0, so only the length check stands between it and a read
            // outside the row.
            unsigned char *bad = calloc((size_t)nb + 1, 1);
            const int last = 8 + (n - 1) * (int)sizeof(CueTakeRow);
            const struct { int at; unsigned char v; int len; const char *what; } cases[] = {
                { 0, 'X', nb, "magic" },
                { -1, 0, nb - 1, "short length" },
                { -1, 0, nb + 1, "long length" },
                { 8 + 12, ANIM_CUE_NONE, nb, "cue" },
                { last + 15, CUE_NAME_MAX, nb, "name length" },
            };
            for (unsigned c = 0; c < sizeof cases / sizeof cases[0]; c++) {
                memcpy(bad, orig, (size_t)nb);
                bad[nb] = 0;
                if (cases[c].at >= 0) bad[cases[c].at] = cases[c].v;
                if (cue_table_load(bad, cases[c].len) != -1 || ((const CueTakeRow *)fio_cue_take(0))->anchor_us != anchor0 + 1234) {
                    printf("FAIL cue table load took a bad %s\n", cases[c].what); return 1;
                }
            }
            if (cue_table_load(orig, nb) != 0 || ((const CueTakeRow *)fio_cue_take(0))->anchor_us != anchor0
                || cue_table_mix(ANIM_CUE_LIFT)->gain_pm != gain_lift) {
                printf("FAIL cue table load back\n"); return 1;
            }
            free(bad); free(b); free(orig);
        }
        // The output mix: a take starts on its frame, at its gain.
        void *mx = fio_mix_new(48000);
        const float take[3] = { 1, 1, 1 };
        float blk[8];
        if (fio_mix_add(mx, take, 3, 2, 0.5f) != 0 || fio_mix_live(mx) != 1) { printf("FAIL mix add\n"); return 1; }
        fio_mix_render(mx, blk, 8, 0);
        if (blk[1] != 0 || blk[2] != 0.5f || blk[4] != 0.5f || blk[5] != 0 || fio_mix_live(mx) != 0 || fio_mix_now(mx) != 8
            || fio_mix_frame_at(mx, 123, 0) != 8) {
            printf("FAIL mix render\n"); return 1;
        }
        fio_mix_clear(mx);
        fio_mix_free(mx);
    }
    // The end screen clears the board's chrome (anim_board_chrome).
    if (fio_board_chrome(1, 1, 0, FIO_CHROME_RULE_CLEAR_ON_RESULTS) != FIO_CHROME_RESULTS
        || (fio_board_chrome(0, 0, 0, FIO_CHROME_RULE_CLEAR_ON_RESULTS) & FIO_CHROME_HAND) == 0
        || (fio_board_chrome(1, 1, 0, 0) & FIO_CHROME_HAND) == 0) {
        printf("FAIL board chrome\n"); return 1;
    }

    // The selection, over the whole deck both ways.
    for (int id = 0; id < 52; id++) {
        const uint64_t only = SMOKE_SET(id);
        if (fio_selection_after_tap(0, id, only) != only
            || fio_selection_after_tap(only, id, only) != 0
            || fio_selection_after_tap(0, id, 0) != 0) {
            printf("FAIL selection at card %d\n", id); return 1;
        }
    }

    if (fio_is_placement(5) != 1 || fio_is_placement(9) != 0
        || fio_is_my_placement(5, 2, 2) != 1 || fio_is_my_placement(5, 3, 2) != 0
        || fio_is_my_placement(5, -1, -1) != 0) {
        printf("FAIL placement mapping\n"); return 1;
    }

    // The fan and the layout, as arrays of dense ids.
    unsigned char out[64];
    const unsigned char hand[3] = { six, nine, ace };
    const unsigned char held[2] = { SMOKE_ID(2, 7), nine };
    int n = fio_fan_cards(hand, 3, held, 2, (char *)out, sizeof out);
    if (n != 4 || out[0] != six || out[3] != SMOKE_ID(2, 7)) {
        printf("FAIL fan cards rc=%d\n", n); return 1;
    }
    if (fio_fan_cards(hand, 3, held, 2, (char *)out, 2) != FIO_ECAP) {
        printf("FAIL fan cards wrote past its buffer\n"); return 1;
    }
    if (fio_laid_count(hand, 3, held, 2, SMOKE_SET(ace)) != 3) {
        printf("FAIL laid count\n"); return 1;
    }
    const unsigned char order[3] = { ace, nine, six };
    n = fio_hand_laid_out(hand, 3, 0, order, 3, (char *)out, sizeof out);
    if (n != 3 || out[0] != ace || out[1] != nine || out[2] != six) {
        printf("FAIL laid out rc=%d\n", n); return 1;
    }
    n = fio_hand_laid_out(hand, 3, SMOKE_SET(nine), order, 3, (char *)out, sizeof out);
    if (n != 2 || out[0] != ace || out[1] != six) {
        printf("FAIL laid out deferral rc=%d\n", n); return 1;
    }
    if (fio_hand_laid_out(hand, 3, 0, order, 3, (char *)out, 1) != FIO_ECAP) {
        printf("FAIL laid out wrote past its buffer\n"); return 1;
    }

    // The hand's shape through the bridge: eleven cards at 398 points are the
    // owner's "5 up top and 6 below", and the codes are the bridge's own.
    {
        const HandMetrics m = { 52, 22, 72, 4, 6, 8, 34 };
        HandRows r;
        HandRect slots[11];
        if (fio_hand_rows(&m, 11, 398, &r) != FIO_EOK || r.rows != 2 || r.row_n[0] != 5
            || r.row_n[1] != 6 || r.card_w != 52 || r.height != 166) {
            printf("FAIL hand rows\n"); return 1;
        }
        n = fio_hand_slots(&m, 11, 398, slots, 11);
        if (n != 11 || slots[0].x != 61 || slots[5].x != 33 || slots[5].y != 86) {
            printf("FAIL hand slots rc=%d\n", n); return 1;
        }
        if (fio_hand_slots(&m, 11, 398, slots, 10) != FIO_ECAP
            || fio_hand_slots(NULL, 11, 398, slots, 11) != FIO_EBADARG
            || fio_hand_rows(&m, -1, 398, &r) != FIO_EBADARG) {
            printf("FAIL hand shape refusals\n"); return 1;
        }
    }

    // THE TABLE, WRITTEN (fio_table_encode): the one place a table byte is
    // chosen. The masked back is the byte that is a card and not the byte
    // that is no card - reading the two the same way is the vanishing cover -
    // and a pair no host can build (a bare ATTACK) is still an unnameable card
    // rather than a refusal, so the encoder stays total. The full vector set
    // is ios/Fixtures/table_goldens.bin (ios_table_goldens.c); this pins the
    // rule from C so a Swift suite is not the only reader of it.
    {
        const int8_t pairs[] = {
            0, 6,  FIO_CARD_NONE, FIO_CARD_NONE,   // 6s, bare
            0, 6,  -1, -1,                         // 6s under a card the viewer may not see
            -1, -1, FIO_CARD_NONE, FIO_CARD_NONE,  // an attack the viewer may not see, bare
            FIO_CARD_NONE, FIO_CARD_NONE, 1, 9,    // no attack at all: not a shape, still a cell
            4, 6,  0, 14,                          // off the deck both ways
        };
        unsigned char wire[10];
        const int rc = fio_table_encode(pairs, 5, (char *)wire, (int)sizeof wire);
        const unsigned char want[10] = {
            six, FIO_CONFLICT_NONE,
            six, FIO_TABLE_UNKNOWN,
            FIO_TABLE_UNKNOWN, FIO_CONFLICT_NONE,
            FIO_TABLE_UNKNOWN, nine,
            FIO_TABLE_UNKNOWN, FIO_TABLE_UNKNOWN,
        };
        if (rc != 10 || memcmp(wire, want, 10) != 0) {
            printf("FAIL table encode rc=%d [%d %d %d %d %d %d %d %d %d %d]\n", rc,
                   wire[0], wire[1], wire[2], wire[3], wire[4],
                   wire[5], wire[6], wire[7], wire[8], wire[9]); return 1;
        }
        // A bare cover is only a bare COVER: the same pair as an attack is a
        // card nobody can name, never "no card" in a slot that cannot be empty.
        if (wire[6] == FIO_CONFLICT_NONE) { printf("FAIL table encode emptied an attack\n"); return 1; }
        if (fio_table_encode(pairs, 5, (char *)wire, 9) != FIO_ECAP
            || fio_table_encode(0, 1, (char *)wire, 10) != FIO_EBADARG
            || fio_table_encode(pairs, -1, (char *)wire, 10) != FIO_EBADARG
            || fio_table_encode(0, 0, (char *)wire, 0) != 0) {
            printf("FAIL table encode refusals\n"); return 1;
        }
    }

    // The table, 2 bytes per battle, and the two choices that rest on it.
    const unsigned char covered[4] = { six, nine, ace, FIO_CONFLICT_NONE };
    const unsigned char uncovered[2] = { six, FIO_CONFLICT_NONE };
    if (fio_table_card_ids(covered, 2) != (SMOKE_SET(six) | SMOKE_SET(nine) | SMOKE_SET(ace))) {
        printf("FAIL table ids\n"); return 1;
    }
    const unsigned char unnameable[2] = { FIO_TABLE_UNKNOWN, FIO_CONFLICT_NONE };
    if (fio_table_covers(covered, 2, uncovered, 1) != 1
        || fio_table_covers(uncovered, 1, covered, 2) != 0
        || fio_table_covers(covered, 2, unnameable, 1) != 0) {
        printf("FAIL table covers\n"); return 1;
    }
    if (fio_covered_sweep_accepts(1, covered, 2, uncovered, 1) != 1
        || fio_covered_sweep_accepts(0, covered, 2, uncovered, 1) != 0) {
        printf("FAIL covered sweep\n"); return 1;
    }
    int sweeping = -1;
    // THE PENDING ROW OUTRANKS THE LIVE ONE. A non-empty live table used to
    // win here, and only a move that EMPTIED it could ever let the pre-move row
    // through - which is why a replayed pickup opened correctly and a replayed
    // pass opened already rearranged.
    if (fio_shown_table(2, 0, 1, &sweeping) != FIO_SHOWN_PENDING || sweeping != 0) {
        printf("FAIL shown table pending under a live row (the pre-bump)\n"); return 1;
    }
    // …and its DIRECTION is the move's, not the source's: a row the move leaves
    // empty is a sweep, a row cards come down onto is not.
    if (fio_shown_table(0, 0, 1, &sweeping) != FIO_SHOWN_PENDING || sweeping != 1) {
        printf("FAIL shown table pending sweep\n"); return 1;
    }
    // Live still outranks the sweep - a bout-ending cover of my own sets the
    // sweep a paint before `apply` publishes the empty table, and for that one
    // paint the live table is the newer truth.
    if (fio_shown_table(1, 1, 0, &sweeping) != FIO_SHOWN_LIVE || sweeping != 0
        || fio_shown_table(0, 1, 0, &sweeping) != FIO_SHOWN_SWEEP || sweeping != 1
        || fio_shown_table(0, 0, 0, &sweeping) != FIO_SHOWN_NONE || sweeping != 0) {
        printf("FAIL shown table\n"); return 1;
    }

    // The finish rows, in the packed layout the header states.
    const unsigned char elim[3] = { 2, 0, 3 };
    n = fio_finish_rows(elim, 3, 1, 4, 0, (char *)out, sizeof out);
    if (n != FIO_FINISH_HEAD + 3 * 4 || out[0] != FIO_FINISH_VERSION
        || out[1] != 4 || out[2] != 4) {
        printf("FAIL finish rows header rc=%d\n", n); return 1;
    }
    if (out[3] != 1 || out[4] != 2 || out[5] != 0
        || out[6] != 2 || out[7] != 0 || out[8] != 1
        || out[12] != 4 || out[13] != 1 || out[14] != 0) {
        printf("FAIL finish rows body\n"); return 1;
    }
    if (fio_finish_rows(elim, 3, 1, 4, 0, (char *)out, 4) != FIO_ECAP) {
        printf("FAIL finish rows wrote past its buffer\n"); return 1;
    }
    // A FINISHED GAME WITH SEATS THE ELIMINATION DOES NOT NAME: every one of them is
    // a fool at the SEAT count (anim_plan.h anim_finish_rows, c/REPETITION.md) -
    // the fools of a repetition draw. Six seats, two out: four fool rows, by seat,
    // all at place 6.
    n = fio_finish_rows(elim, 2, 1, 6, -1, (char *)out, sizeof out);
    if (n != FIO_FINISH_HEAD + 3 * 6 || out[1] != 6 || out[2] != 6
        || out[9] != 6 || out[10] != 1 || out[12] != 6 || out[13] != 3
        || out[15] != 6 || out[16] != 4 || out[18] != 6 || out[19] != 5) {
        printf("FAIL finish rows total is the seat count rc=%d\n", n); return 1;
    }

    // EVERY ARRAY READER, FLUSH AGAINST A PROT_NONE PAGE. There is no record to
    // parse here - the caller's count IS the bound - so this is what proves the
    // bound is real rather than a static array's slack.
    const long page = sysconf(_SC_PAGESIZE);
    unsigned char *probe = mmap(0, (size_t)page * 2, PROT_READ | PROT_WRITE,
                                MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (probe == MAP_FAILED || mprotect(probe + page, (size_t)page, PROT_NONE) != 0) {
        printf("FAIL board guard page\n"); return 1;
    }
    unsigned char *edge = probe + page - 3;
    memcpy(edge, hand, 3);
    if (fio_fan_cards(edge, 3, NULL, 0, (char *)out, sizeof out) != 3
        || fio_laid_count(edge, 3, NULL, 0, 0) != 3
        || fio_hand_laid_out(edge, 3, 0, NULL, 0, (char *)out, sizeof out) != 3
        || fio_hand_laid_out(hand, 3, 0, edge, 3, (char *)out, sizeof out) != 3
        || fio_fan_cards(hand, 3, edge, 3, (char *)out, sizeof out) != 3) {
        printf("FAIL board guard hand\n"); return 1;
    }
    memcpy(edge, elim, 3);
    if (fio_finish_rows(edge, 3, 1, 4, 0, (char *)out, sizeof out) != FIO_FINISH_HEAD + 12) {
        printf("FAIL board guard elimination\n"); return 1;
    }
    unsigned char *tedge = probe + page - 4;
    memcpy(tedge, covered, 4);
    if (fio_table_card_ids(tedge, 2) != (SMOKE_SET(six) | SMOKE_SET(nine) | SMOKE_SET(ace))
        || fio_table_covers(tedge, 2, tedge, 2) != 1
        || fio_covered_sweep_accepts(1, tedge, 2, tedge, 2) != 1) {
        printf("FAIL board guard table\n"); return 1;
    }
    munmap(probe, (size_t)page * 2);

    printf("board rules OK (veil, hand, table, finish, ledger)\n");
    return 0;
}

// MUTATION-CHECKED. On the rule: the freeze walking back over every event says
// deck 2 here; anchoring without undoing says hands 3/9; undoing two events says
// deck 3; a step deriving forward gets step 1's board wrong. On the wire: the
// version, seat-count, event-cap, identity-count and card-id checks each fail a
// forged-header case; the output cap check fails the small-buffer case; and each
// of the three bounds (the event's count fields, its whole extent, the final
// hand block) faults on the guard page when loosened, because the reader would
// still RETURN an error while having read past the caller's buffer to get there.
//
// THE COUNT FREEZE, over the shape that broke it: a bout end off a deck of ONE
// whose next card is the flipped trump. Seat 1 takes the table, then seat 0
// draws TWO - one more than deck_count ever held, because the trump lies under
// the deck and is dealt last without being counted. Undoing every event puts
// both back and opens the deck badge at 2; anchoring on the first event's own
// board and undoing ONE says 1, which is what the board really showed. Round
// 16's "deck suddenly go to 5 cards, then deal, and now I have 6?".
static int plan_wire_check(void) {
    //  ver, np, n_events, final deck, final discard, final hands
    //  then per event: type seat from to n_cards n_ids has_counts deck discard
    //                  hand[np] ids... n_battles [2 x n_battles] msg
    const unsigned char in[] = {
        FIO_PLAN_VERSION, 2, 2, 0, 20, FIO_PLAN_NO_FLIP, 5, 9,
        // PICKUP seat 1, 4 table cards -> hand. Its board: deck 1, hands [3,9],
        // and NO row on the wire at all (0xFE) - which is the case a pickup
        // that leads its stream really is.
        6, 1, 2, 1, 4, 4, 1, 1, 20, 33, 3, 9, 2, 14, 27, 40, FIO_PRETABLE_NONE, 0,
        // REFILL seat 0, 2 cards off a deck of 1. Its board: deck 0, hands
        // [5,9], table empty (0 battles - the bout is over).
        9, 0, 0, 1, 2, 2, 1, 0, 20, FIO_PLAN_NO_FLIP, 5, 9, 6, 33, 0, 0,
    };
    // A REPLAYED PASS, and the fixture whose ROW BYTES ARE ACTUALLY READ. Card
    // 3 is the pile already down; card 17 is the card being passed. Declared up
    // here beside `in` because the guard-page sweep below has to walk it: `in`
    // carries no row at all (its pickup crosses as FIO_PRETABLE_NONE and its
    // refill as an empty table), so a sweep over `in` alone never dereferences a
    // borrowed row and the row bound goes untested. It did: dropping
    // `p + 2 * n_bat > len` passed the whole suite until this fixture was moved
    // here.
    const unsigned char pass_in[] = {
        FIO_PLAN_VERSION, 2, 1, 12, 0, FIO_PLAN_NO_FLIP, 5, 6,
        // ATTACK_PASS seat 0, one card, hand -> table. Its own board: the row
        // with BOTH battles on it, uncovered, which is what the kernel
        // committed and what the arrived view shows.
        4, 0, 1, 2, 1, 1, 1, 12, 0, FIO_PLAN_NO_FLIP, 5, 6, 17,
        2, 3, FIO_PRETABLE_NONE, 17, FIO_PRETABLE_NONE, 2,
    };
    // THE PLAN IS THE STRUCT (anim_plan.h AnimPlan), read where it lies. This
    // used to walk a packed block of the same numbers by offset - the same
    // layout ios_api.c wrote and AnimPlanWire.swift read, stated a third time
    // here, which is how a test comes to pass against a wire nobody else reads.
    const AnimPlan *pl = (const AnimPlan *)fio_anim_plan_ptr();
    if (fio_anim_plan(in, (int)sizeof in) != FIO_EOK) { printf("FAIL plan build\n"); return 1; }
    if (pl->n_steps != 2 || pl->pre.n_players != 2 || pl->n_veil != 6) {
        printf("FAIL plan shape %d/%d/%d\n", pl->n_steps, pl->pre.n_players, pl->n_veil); return 1;
    }

    // The freeze: the board BEFORE the pickup. A deck of ONE, not two.
    if (pl->pre.deck != 1) { printf("FAIL plan pre deck %d (the flipped trump was counted back)\n", pl->pre.deck); return 1; }
    if (pl->pre.discard != 20) { printf("FAIL plan pre discard %d\n", pl->pre.discard); return 1; }
    if (pl->pre.hand[0] != 3 || pl->pre.hand[1] != 5) { printf("FAIL plan pre hands %d/%d\n", pl->pre.hand[0], pl->pre.hand[1]); return 1; }

    // …AND THE PRE ROW, which is the half of the freeze this wire used to leave
    // out. This stream SWEEPS, and neither its own steps nor a prior board
    // carry the table it took, so the answer is the flat one-cell-per-card
    // reading of exactly the cards the pickup moved - reported UNPAIRED, which
    // is the whole point of that flag: the right cards in a shape nobody
    // vouched for. Nothing about the sweep path changed; this pins that.
    {
        if (pl->pre.n_battles != 4 || pl->pre.paired != 0) {
            printf("FAIL plan pre row %d/%d (want 4 cells, unpaired)\n", pl->pre.n_battles, pl->pre.paired); return 1;
        }
        const unsigned char want_row[8] = { 2, FIO_PRETABLE_NONE, 14, FIO_PRETABLE_NONE,
                                            27, FIO_PRETABLE_NONE, 40, FIO_PRETABLE_NONE };
        for (int i = 0; i < 8; i++)
            if (pl->pre.battles[i] != want_row[i]) { printf("FAIL plan pre row[%d]=%d\n", i, pl->pre.battles[i]); return 1; }
    }

    const AnimPlanStep *s0 = &pl->steps[0], *s1 = &pl->steps[1];
    // Each step lands on its OWN board, and the last one is the final board.
    if (s0->deck != 1 || s0->hand[0] != 3 || s0->hand[1] != 9) { printf("FAIL plan step 0 board\n"); return 1; }
    if (s1->deck != 0 || s1->hand[0] != 5 || s1->hand[1] != 9) { printf("FAIL plan step 1 board\n"); return 1; }
    // The refill draws the stock's last card AND the trump (card 33) from under
    // it: the plan names the trump, from its slot, and only the stock card
    // leaves the pile (anim_plan.h AnimPlanStep.trump_out).
    if (s0->in_flight_from_deck != 0 || s1->in_flight_from_deck != 1 || s1->in_flight_to_flipped != 0) {
        printf("FAIL plan in-flight from deck %d/%d\n", s0->in_flight_from_deck, s1->in_flight_from_deck); return 1;
    }
    if (!card_is_none(s0->trump_out) || s0->trump_from != ANIM_LOC_NONE
        || card_to_id(s1->trump_out) != 33 || s1->trump_from != ANIM_LOC_FLIPPED) {
        printf("FAIL plan trump out %d/%d from %d/%d\n", card_to_id(s0->trump_out), card_to_id(s1->trump_out),
               s0->trump_from, s1->trump_from); return 1;
    }
    // Timing: ANIMATION_TIME each, staggered by TIME+GAP, and the wall time.
    if (s0->duration_ms != 500 || s1->start_ms != 525 || pl->total_ms != 1025) {
        printf("FAIL plan timing %d/%d/%d\n", s0->duration_ms, s1->start_ms, pl->total_ms); return 1;
    }
    // The veil: every real identity this stream lands, in order, once each.
    const unsigned char want[6] = { 2, 14, 27, 40, 6, 33 };
    for (int i = 0; i < 6; i++)
        if (pl->veil_ids[i] != want[i]) { printf("FAIL plan veil[%d]=%d\n", i, pl->veil_ids[i]); return 1; }

    // A foreign version, a forged header and a buffer that cannot hold the
    // answer are refused, never half-written. The header fields are what size
    // the fixed scratch this reader fills, so a forged one is a write past it.
    unsigned char bad[sizeof in];
    const struct { int at; unsigned char to; int want; const char *what; } forged[] = {
        { 0, 9,   FIO_EPARSE, "a foreign version" },
        { 1, 1,   FIO_EPARSE, "a one-seat table" },
        { 1, 9,   FIO_EPARSE, "a nine-seat table" },
        { 2, 200, FIO_ECAP,   "more events than a plan holds" },
        { 13, 12, FIO_ECAP,   "more identities than the event has cards" },
        { 20, 52, FIO_EPARSE, "a card id off the end of the deck" },
    };
    for (int i = 0; i < (int)(sizeof forged / sizeof forged[0]); i++) {
        memcpy(bad, in, sizeof in);
        bad[forged[i].at] = forged[i].to;
        if (fio_anim_plan(bad, (int)sizeof bad) != forged[i].want) {
            printf("FAIL plan accepted %s\n", forged[i].what); return 1;
        }
    }
    // EVERY short prefix, not one: a bound that is off by a byte is refused at
    // exactly one length, and picking that length by hand is guesswork. Each
    // prefix sits flush against a PROT_NONE guard page, so the last byte the
    // reader may touch is the last readable byte: a bound that still RETURNS an
    // error while reading one past it kills the process instead of passing.
    // (evwire's reader is held to the same standard, for the same reason - there
    // is no ASAN in this repo.)
    const long page = sysconf(_SC_PAGESIZE);
    unsigned char *probe = mmap(0, (size_t)page * 2, PROT_READ | PROT_WRITE,
                                MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (probe == MAP_FAILED || mprotect(probe + page, (size_t)page, PROT_NONE) != 0) {
        printf("FAIL plan guard page\n"); return 1;
    }
    // BOTH fixtures. `in` bounds the counts, the ids and the seat block; only
    // `pass_in` carries a row whose bytes the reader hands STRAIGHT to the
    // kernel (they are borrowed, not copied - see fio_anim_plan_packed), so it
    // is the only one whose truncation can be read past.
    const struct { const unsigned char *b; int n; const char *what; } sweeps[] = {
        { in, (int)sizeof in, "plan" },
        { pass_in, (int)sizeof pass_in, "plan row" },
    };
    for (int f = 0; f < (int)(sizeof sweeps / sizeof sweeps[0]); f++) {
        for (int L = 0; L <= sweeps[f].n; L++) {
            unsigned char *edge = probe + page - L;
            memcpy(edge, sweeps[f].b, (size_t)L);
            const int r = fio_anim_plan(edge, L);
            if (L < sweeps[f].n ? (r >= 0) : (r != FIO_EOK)) {
                printf("FAIL %s at %d bytes rc=%d\n", sweeps[f].what, L, r); return 1;
            }
        }
    }
    munmap(probe, (size_t)page * 2);

    // ---- THE PRE-BUMP, and the one assertion that fails against it ----------
    //
    // A REPLAYED PASS. One event, one card, onto a row that already held one
    // battle: the arrived board shows TWO and the row the display must open on
    // shows ONE. Before the row was in the plan there was nothing here to ask,
    // the board laid out the arrived table on its first painted frame, and the
    // card that was already down sat half a slot plus its gap - 36pt - to the
    // side from frame 0 and never moved (a cold open has no previous layout to
    // interpolate away from).
    //
    // MUTATION-CHECKED, all four against this fixture: dropping the undo (the
    // plan answering with the first event's own row) says 2 cells; undoing the
    // wrong half (clearing a cover instead of dropping a battle) refuses and
    // falls through to 0; letting the undo take a COVERED cell says the wrong
    // card is left standing; and ranking the sweep rule after the addition one
    // turns the pickup case above into a 0-cell answer.
    {
        if (fio_anim_plan(pass_in, (int)sizeof pass_in) != FIO_EOK || pl->n_steps != 1) {
            printf("FAIL pass plan\n"); return 1;
        }
        // …AND IT IS HEARD AS A TRANSFER: its msg byte is EVW_MSG_PASSED, so it
        // slides on after it lands (ANIM_CUE_PASS), where an attack would not.
        int heard_pass = 0;
        for (int k = 0; k < pl->n_cues; k++) heard_pass |= pl->cues[k].kind == ANIM_CUE_PASS;
        if (!heard_pass) { printf("FAIL a transfer on the plan wire made no ANIM_CUE_PASS\n"); return 1; }
        // ONE cell, not two, and it is the pile that was already there.
        if (pl->pre.n_battles != 1) {
            printf("FAIL pass pre row %d cells (the pre-bump: the arrived row is 2)\n",
                   pl->pre.n_battles); return 1;
        }
        // …off a real board, so a caller may treat it as a table.
        if (pl->pre.paired != 1) { printf("FAIL pass pre row unpaired\n"); return 1; }
        if (pl->pre.battles[0] != 3 || pl->pre.battles[1] != FIO_PRETABLE_NONE) {
            printf("FAIL pass pre row cell %d/%d (want the standing attack, bare)\n",
                   pl->pre.battles[0], pl->pre.battles[1]); return 1;
        }
        // The passed card is veiled - it flies IN to the slot the row grows.
        if (pl->n_veil != 1 || pl->veil_ids[0] != 17) {
            printf("FAIL pass veil\n"); return 1;
        }

        // …AND A ROW HOLDING A CARD NOBODY CAN NAME IS NO ROW. The freeze's
        // row is copied out verbatim and laid out by identity, so a 0xFF cell
        // that got through would be drawn as a card. The plan still builds -
        // the host paints the live row, as it did before rows crossed at all -
        // while a byte that is neither a card nor a sentinel refuses the plan.
        unsigned char masked_row[sizeof pass_in];
        memcpy(masked_row, pass_in, sizeof pass_in);
        masked_row[23] = FIO_TABLE_UNKNOWN;   // the standing pile's cover, masked
        if (fio_anim_plan(masked_row, (int)sizeof masked_row) != FIO_EOK || pl->pre.n_battles != 0) {
            printf("FAIL masked row: pre row %d cells (want none - a cell nobody can name has no face)\n",
                   pl->pre.n_battles); return 1;
        }
        masked_row[23] = 200;
        if (fio_anim_plan(masked_row, (int)sizeof masked_row) != FIO_EPARSE) {
            printf("FAIL a row cell that is no card and no sentinel built a plan\n"); return 1;
        }

        // A COVER takes the other branch: the row keeps its cell count (a cover
        // never adds one) and opens with the attack BARE, so the cover flies
        // down onto it instead of being lying there already.
        const unsigned char cover_in[] = {
            FIO_PLAN_VERSION, 2, 1, 12, 0, FIO_PLAN_NO_FLIP, 5, 5,
            5, 1, 1, 2, 1, 1, 1, 12, 0, FIO_PLAN_NO_FLIP, 5, 5, 17,
            1, 3, 17, 0,
        };
        if (fio_anim_plan(cover_in, (int)sizeof cover_in) != FIO_EOK || pl->n_steps != 1) {
            printf("FAIL cover plan\n"); return 1;
        }
        if (pl->pre.n_battles != 1 || pl->pre.paired != 1 ||
            pl->pre.battles[0] != 3 || pl->pre.battles[1] != FIO_PRETABLE_NONE) {
            printf("FAIL cover pre row %d/%d %d/%d (want 1 bare cell)\n",
                   pl->pre.n_battles, pl->pre.paired, pl->pre.battles[0], pl->pre.battles[1]); return 1;
        }

        // A MASKED placement names nothing, so there is nothing to take back
        // off: the plan says NO row rather than inventing one, and a caller
        // lays out the live table exactly as it did before any of this existed.
        const unsigned char masked_in[] = {
            FIO_PLAN_VERSION, 2, 1, 12, 0, FIO_PLAN_NO_FLIP, 5, 6,
            4, 0, 1, 2, 1, 0, 1, 12, 0, FIO_PLAN_NO_FLIP, 5, 6,
            2, 3, FIO_PRETABLE_NONE, 17, FIO_PRETABLE_NONE, 1,
        };
        if (fio_anim_plan(masked_in, (int)sizeof masked_in) != FIO_EOK || pl->n_steps != 1) {
            printf("FAIL masked plan\n"); return 1;
        }
        for (int k = 0; k < pl->n_cues; k++) {
            if (pl->cues[k].kind == ANIM_CUE_PASS) { printf("FAIL an attack (EVW_MSG_ATTACKED) slid on like a transfer\n"); return 1; }
        }
        if (pl->pre.n_battles != 0) {
            printf("FAIL masked pre row %d (a row was invented for a card nobody named)\n",
                   pl->pre.n_battles); return 1;
        }
    }

    printf("plan wire OK (freeze deck=1 over a flipped-trump refill, "
           "pre row 4-flat / pass 1-of-2 / cover bare / masked none)\n");
    return 0;
}

// ---------- The 8-seat cap against a 9th player -----------------------------
//
// A 9+-person group chat racing into an open lobby: the 9th join must be
// impossible at every layer the bridge owns. (The DECODE side - a forged
// n_joins=9 header - is the tamper matrix's job, msg_wire_test.c.) The Swift
// halves - the full lobby offering only "lobby full", and a raced-out
// claimant's disowned cache reading as spectator - are pinned in
// Round5LobbyTests.testNinthPlayerAgainstAFullLobbyIsRejectedNotSeated.
static int nine_player_cap_check(void) {
    unsigned char seed[32];
    for (int i = 0; i < 32; i++) seed[i] = (unsigned char)(i * 29 + 11);
    if (fio_new_game(seed, 32, 8) != FIO_EOK) { printf("FAIL cap new_game(8)\n"); return 1; }

    const uint8_t zero8[8] = {0};
    unsigned char out[2048];

    // A full 8-join WAITING lobby seals fine (the cap itself is reachable)…
    SmokeJoin jspec8[9];
    char names8[9][8];
    for (int s = 0; s < 9; s++) {
        snprintf(names8[s], sizeof names8[s], "P%d", s);
        jspec8[s].seat = s; jspec8[s].name = names8[s];
    }
    unsigned char joins8[256];
    const int joins8_n = pack_joins(joins8, (int)sizeof joins8, jspec8, 8);
    if (fio_msg_encode(0, 7, 0xF002ULL, zero8, joins8, joins8_n, 0 /* no send clock in this smoke */, out, sizeof(out)) <= 0) {
        printf("FAIL cap: a full 8-join lobby refused to seal (msg_err=%d)\n",
               fio_last_msg_error());
        return 1;
    }

    // …a 9th join in the list does not (fio_read_joins caps at MSG_MAX_JOINS)…
    unsigned char joins9[256];
    const int joins9_n = pack_joins(joins9, (int)sizeof joins9, jspec8, 9);
    if (fio_msg_encode(0, 7, 0xF002ULL, zero8, joins9, joins9_n, 0 /* no send clock in this smoke */, out, sizeof(out)) > 0) {
        printf("FAIL cap: a 9-join lobby sealed\n"); return 1;
    }

    // …a claim on seat 8 (outside the 0..7 wire range) does not…
    const SmokeJoin jbad[2] = { {0,"A"}, {8,"I"} };
    unsigned char joinsbad[64];
    const int joinsbad_n = pack_joins(joinsbad, (int)sizeof joinsbad, jbad, 2);
    if (fio_msg_encode(0, 0, 0xF002ULL, zero8, joinsbad, joinsbad_n, 0 /* no send clock in this smoke */,
                       out, sizeof(out)) > 0) {
        printf("FAIL cap: a seat-8 claim sealed\n"); return 1;
    }

    // …and neither does a roster the caller and the kernel would read
    // differently: a length that runs past the blob, or bytes left over.
    if (fio_msg_encode(0, 7, 0xF002ULL, zero8, joins8, joins8_n - 1, 0, out, sizeof(out)) > 0
        || fio_msg_encode(0, 7, 0xF002ULL, zero8, joins8, joins8_n + 1, 0, out, sizeof(out)) > 0
        || fio_msg_encode(0, 7, 0xF002ULL, zero8, joins8, 0, 0, out, sizeof(out)) > 0) {
        printf("FAIL cap: a roster that does not measure up sealed\n"); return 1;
    }

    // …nor does a name longer than the MsgJoin it has to land in. name_len is
    // a byte and the slot is 64, so an unchecked 200 writes past the struct.
    {
        unsigned char longname[512];
        int q = 0;
        longname[q++] = 2;
        longname[q++] = 0; longname[q++] = 1; longname[q++] = 'A';
        longname[q++] = 1; longname[q++] = 200;
        for (int i = 0; i < 200; i++) longname[q++] = 'x';
        // FIO_EPARSE exactly: the ROSTER READER has to be the one that refuses
        // it. Something downstream also refuses the result, but only after 200
        // bytes have been copied into a 64-byte MsgJoin.name.
        if (fio_msg_encode(0, 1, 0xF002ULL, zero8, longname, q, 0, out, sizeof(out)) != FIO_EPARSE) {
            printf("FAIL cap: a 200-byte name was not refused by the roster reader\n"); return 1;
        }
        longname[5] = 60;   // …and the same blob at a legal length does seal
        if (fio_msg_encode(0, 1, 0xF002ULL, zero8, longname, 6 + 60, 0, out, sizeof(out)) <= 0) {
            printf("FAIL cap: a 60-byte name was refused\n"); return 1;
        }
    }

    // THE ROSTER READER, FLUSH AGAINST A PROT_NONE GUARD PAGE. Every short
    // prefix of a valid blob, with its LAST byte on the page boundary: a count
    // read before its record is bounded faults here rather than in the field.
    // One sweep covers all four entries - they share fio_read_joins.
    {
        const long page = sysconf(_SC_PAGESIZE);
        unsigned char *probe = mmap(0, (size_t)page * 2, PROT_READ | PROT_WRITE,
                                    MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        if (probe == MAP_FAILED || mprotect(probe + page, (size_t)page, PROT_NONE) != 0) {
            printf("FAIL roster guard page\n"); return 1;
        }
        for (int L = 0; L <= joins8_n; L++) {
            unsigned char *edge = probe + page - L;
            memcpy(edge, joins8, (size_t)L);
            const int r = fio_msg_encode(0, 7, 0xF002ULL, zero8, edge, L, 0, out, sizeof(out));
            if (L < joins8_n ? (r > 0) : (r <= 0)) {
                printf("FAIL roster at %d bytes rc=%d\n", L, r); return 1;
            }
            uint32_t k = 0; int fi = 0;
            const int c = fio_msg_carry(edge, L, 0, &k, &fi);
            if (L < joins8_n ? (c == FIO_EOK) : (c != FIO_EOK)) {
                printf("FAIL roster carry at %d bytes rc=%d\n", L, c); return 1;
            }
        }
        munmap(probe, (size_t)page * 2);
    }

    // …and no 9-player deal exists to start into.
    if (fio_reseat_game(9) == FIO_EOK) { printf("FAIL cap: reseat(9) accepted\n"); return 1; }
    if (fio_reseat_game(8) != FIO_EOK) { printf("FAIL cap: reseat(8) refused\n"); return 1; }

    printf("nine-player cap OK (8-join seals; 9th join / seat 8 / reseat(9) all refused)\n");
    return 0;
}

// The whole share link (#113): the phone's path through fio_replay_share_link,
// run wherever clang runs. The FORMAT is proved in c/tests/tests.c
// (test_extras_blob_is_the_layout_it_claims, test_extras_corpus_round_trips);
// what this adds is that the bridge builds
// the link the extension puts in a bubble - prefix, moves untouched, one dash,
// base32 after it, and nothing at all when the table is anonymous.
static int extras_link_check(void) {
    const char *moves = "MZXW6YTBOI7654321ABCDEFG";
    const char *bare = REPLAY_LINK_PREFIX "MZXW6YTBOI7654321ABCDEFG";
    // Two seats: "Ann" and a Cyrillic name, packed [u16 len][bytes] each.
    static const unsigned char roster[] = {
        3, 0, 'A', 'n', 'n',
        8, 0, 0xd0, 0x92, 0xd0, 0xbb, 0xd0, 0xb0, 0xd0, 0xb4,
    };
    char out[512];
    unsigned char blob[256], want[256], args[64];
    int blen = (int)strlen(bare);
    int n = fio_replay_share_link(moves, roster, (int)sizeof(roster), 2, out, sizeof(out));
    if (n < 0) { printf("FAIL share link err=%d\n", n); return 1; }
    if ((int)strlen(out) != n) { printf("FAIL share link length disagrees with its string\n"); return 1; }
    if (strncmp(out, bare, (size_t)blen) != 0 || out[blen] != '-') {
        printf("FAIL share link disturbed the bare link: %s\n", out); return 1;
    }
    // The segment decodes back to the blob the codec would write for that roster.
    {
        int b = b32_decode(out + blen + 1, blob, sizeof(blob));
        int w = 0, nw;
        args[w++] = REPLAY_EXTRAS_FLAG_NAMES;
        args[w++] = 2;
        for (int i = 0; i < (int)sizeof(roster); i++) args[w++] = roster[i];
        nw = replay_extras_encode(args, w, want, sizeof(want));
        if (nw < 0 || b < nw || memcmp(blob, want, (size_t)nw) != 0) {
            printf("FAIL share link segment is not the codec's blob (b=%d nw=%d)\n", b, nw);
            return 1;
        }
    }
    // An anonymous table gets the bare link, byte for byte what every build
    // before names emitted.
    {
        static const unsigned char anon[] = { 0, 0, 0, 0 };
        n = fio_replay_share_link(moves, anon, (int)sizeof(anon), 2, out, sizeof(out));
        if (n != blen || strcmp(out, bare) != 0) {
            printf("FAIL anonymous table wrote a segment: %s\n", out); return 1;
        }
    }
    n = fio_replay_share_link(moves, 0, 0, 0, out, sizeof(out));
    if (n != blen || strcmp(out, bare) != 0) {
        printf("FAIL empty roster wrote a segment: %s\n", out); return 1;
    }
    // A buffer too small for the bare link is refused rather than truncated.
    if (fio_replay_share_link(moves, roster, (int)sizeof(roster), 2, out, 4) != FIO_ECAP) {
        printf("FAIL share link accepted a buffer it cannot fill\n"); return 1;
    }
    printf("share link OK (%d chars bare)\n", blen);
    return 0;
}

int main(void) {
    unsigned char seed[32];
    for (int i = 0; i < 32; i++) seed[i] = (unsigned char)(i * 7 + 1);

    // THE FRESH SESSION, before anything has touched it. g_session is __bss
    // (ios_api.c: a 136 KB initialised global was 136 KB of shipped __data)
    // and a load-time constructor writes the three non-zero sentinels; this is
    // the check that they are there when the first call arrives. Mutation-
    // checked: with the constructor's body emptied, all three lines fail.
    {
        const FioSession *s = fio_session();
        if (s->has_game) { printf("FAIL fresh session has a game\n"); return 1; }
        if (s->msg_base_logs != -1) { printf("FAIL fresh msg_base_logs = %d\n", s->msg_base_logs); return 1; }
        if (s->msg_opening != MSG_NO_OPENING) { printf("FAIL fresh msg_opening = %d\n", s->msg_opening); return 1; }
        if (s->msg_carry_fool != MSG_NO_FOOL) { printf("FAIL fresh msg_carry_fool = %d\n", s->msg_carry_fool); return 1; }
        if (fio_msg_staged_atoms_before() != -1) { printf("FAIL fresh staged_atoms_before\n"); return 1; }
    }

    // AN ASK, as the online app writes one (fio_ask_encode) and the server reads
    // it (ask_decode): every kind the app sends, read back field for field, and
    // the refusals. Mutation-checked: with the door writing the player where the
    // bot goes, the exit line fails.
    {
        uint8_t body[ASK_BYTES_MAX];
        TableAsk a;
        static const int kinds[] = { FIO_ASK_JOIN, FIO_ASK_START, FIO_ASK_ADD_BOT, FIO_ASK_EXIT, FIO_ASK_CONTINUE, FIO_ASK_BUMP };
        for (unsigned i = 0; i < sizeof(kinds) / sizeof(kinds[0]); i++) {
            const int n = fio_ask_encode(kinds[i], "g-12ab", 6, 0, 0, 0, 0, body, sizeof(body));
            if (n <= 0 || ask_decode(body, n, &a) != ASK_OK || a.kind != kinds[i] || a.gid_len != 6
                || memcmp(a.gid, "g-12ab", 6) != 0 || a.bot_len != 0 || a.player_len != 0) {
                printf("FAIL ask kind %d does not read back (%d)\n", kinds[i], n); return 1;
            }
        }
        int n = fio_ask_encode(FIO_ASK_EXIT, "g", 1, "bot-1", 5, "p-77", 4, body, sizeof(body));
        if (n <= 0 || ask_decode(body, n, &a) != ASK_OK || a.bot_len != 5 || memcmp(a.bot, "bot-1", 5) != 0
            || a.player_len != 4 || memcmp(a.player, "p-77", 4) != 0) { printf("FAIL ask exit: the bot and the player\n"); return 1; }
        n = fio_ask_encode(FIO_ASK_ADD_BOT, "g", 1, "bot-1", 5, 0, 0, body, sizeof(body));
        if (n <= 0 || ask_decode(body, n, &a) != ASK_OK || a.bot_len != 5 || a.player_len != 0) { printf("FAIL ask add-bot: the bot\n"); return 1; }
        if (fio_ask_encode(FIO_ASK_JOIN, "", 0, 0, 0, 0, 0, body, sizeof(body)) != FIO_EBADARG) { printf("FAIL ask with no game id\n"); return 1; }
        if (fio_ask_encode(7, "g", 1, 0, 0, 0, 0, body, sizeof(body)) != FIO_EBADARG) { printf("FAIL ask of a kind the app does not send\n"); return 1; }
        if (fio_ask_encode(FIO_ASK_JOIN, "g", 1, 0, 0, 0, 0, body, 3) != FIO_ECAP) { printf("FAIL ask into a short buffer\n"); return 1; }
        if (fio_ask_encode(FIO_ASK_EXIT, "g", 1, 0, 0, (const char *)body, 37, body, sizeof(body)) != FIO_EBADARG) { printf("FAIL ask with an over-long id\n"); return 1; }
        printf("ask door OK\n");
    }

    if (fio_new_game(seed, 32, 4) != FIO_EOK) { printf("FAIL new_game\n"); return 1; }
    printf("strategies=%d\n", fio_strategy_count());
    for (int i = 0; i < fio_strategy_count(); i++) {
        fio_strategy_name(i, buf, sizeof(buf));
        printf("  strat %d = %s\n", i, buf);
    }
    // seat 0 human, others cordite
    for (int s = 1; s < 4; s++) fio_set_seat_strategy(s, 8 /* cordite */);

    int slen0 = fio_state_packed(0, buf, sizeof(buf));
    if (slen0 < 0) { printf("FAIL state_packed\n"); return 1; }
    printf("state[0] packed %d bytes\n", slen0);

    if (fio_legal_packed(0, buf, sizeof(buf)) < 0) { printf("FAIL legal\n"); return 1; }
    printf("legal[0] packed OK\n");

    // THE BOARD RULES, over the bytes a board would hold (fio_play_probe /
    // fio_play_human_menu). Portable proof that the crossing packs what the
    // Swift decoder reads: the flags byte, the -1 cover target, the coverable
    // mask and a one-entry move wire. The rules themselves are pinned in
    // tests/tests.c; this is the layout.
    //
    // MUTATION-CHECKED against c/ios/ios_api.c, one at a time: the move wire
    // written a byte early, the attack flag written in the pass bit, the
    // coverable mask written a byte into the cover-target slot, and the probe
    // answering the HAND target as if it were the open table. Each fails here.
    {
        // The opening actor, whichever seat holds the lowest trump.
        int actor = -1, m0 = fio_actor_mask();
        for (int s = 0; s < 4; s++) if (m0 & (1 << s)) { actor = s; break; }
        if (actor < 0) { printf("FAIL probe fixture: nobody may open\n"); return 1; }
        int lrc = fio_legal_packed(actor, buf, sizeof(buf));
        if (lrc < 0) { printf("FAIL legal for probe\n"); return 1; }
        unsigned char menu[1 << 16];
        memcpy(menu, buf, (size_t)lrc);
        // The opening table is empty, so the seat that acts first has attacks
        // on its menu; its own cards are the selection that resolves to one.
        int q = 4, at = -1;
        while (q + 2 <= lrc) {
            if (menu[q] == 0 /* MOVE_ATTACK */) { at = q; break; }
            q += 2 + 2 * menu[q + 1];
        }
        if (at < 0) { printf("FAIL probe fixture: no attack on the opening menu\n"); return 1; }
        const int n_sel = menu[at + 1];
        unsigned char probe[512];
        // Seat 0 looking, seat 1 defending: an attacker's board.
        int prc = fio_play_probe(menu, lrc, 0, 0, 0, 0, 1, menu + at + 2, n_sel,
                                 FIO_PLAY_TARGET_TABLE, (char *)probe, sizeof probe);
        if (prc < FIO_PLAY_PROBE_HEAD + 4) { printf("FAIL probe rc=%d\n", prc); return 1; }
        if ((probe[0] & PLAY_ANSWER_ATTACK) == 0) { printf("FAIL probe: the attack was not offered\n"); return 1; }
        if ((signed char)probe[1] != -1) { printf("FAIL probe: a cover target on an empty table\n"); return 1; }
        for (int i = 0; i < 8; i++)
            if (probe[2 + i]) { printf("FAIL probe: a coverable battle on an empty table\n"); return 1; }
        const unsigned char *mv = probe + FIO_PLAY_PROBE_HEAD;
        if (mv[0] != 1 || mv[4] != 0 || mv[5] != n_sel) { printf("FAIL probe: the move did not come back\n"); return 1; }
        // …and the hand is a rearrange, for the attacker too.
        prc = fio_play_probe(menu, lrc, 0, 0, 0, 0, 1, menu + at + 2, n_sel,
                             FIO_PLAY_TARGET_HAND, (char *)probe, sizeof probe);
        if (prc < 0 || probe[FIO_PLAY_PROBE_HEAD] != 0) { printf("FAIL probe: the hand played a card\n"); return 1; }
        // The pills cross the same board: the attack is the one pill, and a
        // staged move takes it down.
        if (fio_play_pills(menu, lrc, 0, 0, 0, 0, 1, PLAYER_STATUS_IN, GAME_STATUS_PLAYING,
                           menu + at + 2, n_sel, 0) != PLAY_PILL_ATTACK) {
            printf("FAIL pills: the attack is not the one pill\n"); return 1;
        }
        if (fio_play_pills(menu, lrc, 0, 0, 0, 0, 1, PLAYER_STATUS_IN, GAME_STATUS_PLAYING,
                           menu + at + 2, n_sel, PLAY_HOST_STAGED) != 0) {
            printf("FAIL pills: a staged move left a play pill\n"); return 1;
        }

        unsigned char human[1 << 16];
        int hrc = fio_play_human_menu(menu, lrc, 0, 0, (char *)human, sizeof human);
        if (hrc < 4) { printf("FAIL human menu rc=%d\n", hrc); return 1; }
        printf("play probe OK (menu %d -> human %d bytes)\n", lrc, hrc);
    }

    // Drive the game to completion: at each step, if seat 0 (human) is eligible,
    // play its first legal move via the awire path; then let bots step.
    int steps = 0;
    while (fio_game_over() < 0 && steps++ < 5000) {
        int mask = fio_actor_mask();
        if (mask & 1) {
            // human seat 0 is eligible: pick its move from the PACKED legal wire
            // (preferring an ending move) and apply it through the awire path the
            // app ships - the same fio_apply_awire a real move POSTs.
            int lrc = fio_legal_packed(0, buf, sizeof(buf));
            if (lrc < 0) break;
            unsigned char aw[64];
            int al = pick_move_awire((const unsigned char *)buf, lrc, aw);
            if (al == 0) break;   // seat 0 flagged eligible but no concrete move
            int r = fio_apply_awire(0, aw, al);
            if (r == FIO_EREJECT) { printf("human reject code=%d\n", fio_last_reject()); break; }
            if (r < 0) { printf("human apply error r=%d\n", r); break; }
        } else {
            // not the human's turn: drive the bots one cycle (all seats but 0).
            if (fio_bot_drive(1) < 0) break;
        }
    }

    int fool = fio_game_over();
    printf("game over after %d steps, fool seat = %d\n", steps, fool);
    if (fool < 0) { printf("FAIL game did not finish\n"); return 1; }

    // The animation plan for the game just played (§16.B4): the human's own card
    // flies by the kernel's plan exactly as a bot's does. Read it back the way
    // the app does - off the chain, as packed evwire (fio_replay_last_events_packed
    // replays through replay_steps.c) - masked for SEAT 0 this time, so the walker
    // checks the other half of the rule: the viewer's own hand comes back real
    // while every other seat's is the placeholder.
    {
        static char vcode[8192];
        const int vc = fio_replay_share_code_b32(vcode, sizeof(vcode));
        if (vc < 0) { printf("FAIL events: share code err=%d detail=%d\n", vc, fio_last_replay_error()); return 1; }
        const int el = fio_replay_last_events_packed(vcode, 0, 0,
                                                    (unsigned char *)evbuf, sizeof(evbuf));
        if (el < 0) { printf("FAIL events err=%d detail=%d\n", el, fio_last_replay_error()); return 1; }
        int real_seen = 0;
        const int n_ev = smoke_walk_frames((const unsigned char *)evbuf, el, 0, &real_seen);
        if (n_ev < 0) return 1;
        if (n_ev == 0) { printf("FAIL no animation events observed\n"); return 1; }
        if (!real_seen) { printf("FAIL events: seat 0 never saw its own hand\n"); return 1; }
        printf("events: %d packed events, all carrying per-step state, masked for seat 0\n", n_ev);
    }

    { int fsl = fio_state_packed(0, buf, sizeof(buf)); printf("final state packed %d bytes\n", fsl); }

    // Replay round-trip (§16.C): encode the finished game to a base32 code,
    // decode it back, and check the decoded fool matches the game's fool.
    static char code[8192];
    int clen = fio_replay_share_code_b32(code, sizeof(code));
    if (clen < 0) { printf("FAIL replay encode err=%d detail=%d\n", clen, fio_last_replay_error()); return 1; }
    printf("replay code (%d chars): %.60s%s\n", clen, code, clen > 60 ? "..." : "");
    int dlen = fio_replay_decode_packed(code, (unsigned char *)buf, sizeof(buf));
    if (dlen < 0) { printf("FAIL replay decode err=%d detail=%d\n", dlen, fio_last_replay_error()); return 1; }
    // replay.h DECODE binary: version byte[0], fool byte[4] (0xFF → -1).
    int decoded_fool = (unsigned char)buf[4] == 0xFF ? -1 : (unsigned char)buf[4];
    printf("decoded %d bytes (v%d, fool=%d)\n", dlen, (unsigned char)buf[0], decoded_fool);
    if (decoded_fool != fool) { printf("FAIL replay fool mismatch: decoded=%d game=%d\n", decoded_fool, fool); return 1; }
    printf("replay round-trip OK (fool=%d)\n", decoded_fool);

    if (replay_sweep() != 0) return 1;
    if (fmsg_check() != 0) return 1;
    if (rematch_check() != 0) return 1;
    if (bubble_delta_check() != 0) return 1;
    if (open_boundary_check() != 0) return 1;
    if (chained_cover_check() != 0) return 1;
    if (lobby_v2_reseat_check() != 0) return 1;
    if (lobby_rules_check() != 0) return 1;
    if (started_deal_check() != 0) return 1;
    if (surface_wire_check() != 0) return 1;
    if (nine_player_cap_check() != 0) return 1;
    if (beats_wire_check() != 0) return 1;
    if (plan_wire_check() != 0) return 1;
    if (pretable_wire_check() != 0) return 1;
    if (conflict_wire_check() != 0) return 1;
    if (board_rules_check() != 0) return 1;
    if (extras_link_check() != 0) return 1;

    printf("SMOKE OK\n");
    return 0;
}
