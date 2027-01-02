// unfurl_payloads.c - prints the replay-format fixtures of two server tests:
// the /m/<payload> cases in foolish/server/test/fixture_unfurl.h, and REAL_CODE
// in foolish/server/test/unit_v1.c. Run it again when the replay or message
// format changes.
//
// The kernel makes every byte. It deals from a fixed seed, plays legal moves,
// seals with msg_seal (or msg_rematch_lobby), and encodes with msg_encode. Names
// are edited where a case needs other names. No byte of an envelope is laid out
// here. The moves are not random: the lowest seat that can act plays the first
// legal move. The only input is FIRST_SEED, so each run prints the same bytes.
//
// Output: one "label<TAB>payload" line per unfurl case, the payload exactly as
// it goes after /m/ in the URL (already percent-encoded where a case needs it).
// The last line is "REAL_CODE<TAB>" and the bytes of the C array.
//
// The expected tags in fixture_unfurl.h are an independent oracle. Do not make
// them from the output of the C route.
//
//   make -C c_base build/unfurl-payloads && c_base/build/unfurl-payloads
#include "game.h"
#include "legal.h"
#include "msg_wire.h"
#include "replay.h"

#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// The one seed value. Each fixture tries the seeds from here upward and keeps
// the first game that reaches its target.
#define FIRST_SEED 1u
#define LAST_SEED  (FIRST_SEED + 10000u)

static const char *const ANNS[] = { "Ann0", "Ann1", "Ann2" };
static const char *const FOUR[] = { "Alex", "Mira", "Jonas", "Priya" };

typedef struct {
    unsigned char bytes[1024];
    int n;
} Wire;

static unsigned char g_out[8192];
static char g_b32[16384];
static Game g_game, g_scratch;

static void set_name(MsgEnvelope *e, int i, const char *name) {
    size_t n = strlen(name);
    memcpy(e->joins[i].name, name, n);
    e->joins[i].name_len = (uint8_t)n;
}

static void fill_seed(unsigned char *seed, uint32_t s) {
    for (int i = 0; i < MSG_SEED_LEN; i++) seed[i] = (unsigned char)((s >> (8 * (i % 4))) + i);
}

static void deal(Game *g, const unsigned char *seed, int n_players) {
    game_set_deal_seed_bytes(seed, MSG_SEED_LEN);
    memset(g, 0, sizeof *g);
    g->num_players = (int8_t)n_players;
    for (int i = 0; i < n_players; i++) g->players[i].status = PLAYER_STATUS_READY;
    start_game(g);
}

// One move: the lowest seat that can act plays its first legal move.
static int step(Game *g) {
    static LegalMoves ml;
    if (game_done(g) >= 0) return 0;
    for (int s = 0; s < g->num_players; s++) {
        if (g->players[s].status != PLAYER_STATUS_IN) continue;
        calculate_legal_moves(g, s, &ml);
        for (int i = 0; i < ml.n; i++)
            if (ml.moves[i].type != MOVE_WAIT) return legal_move_apply(g, s, &ml.moves[i]);
    }
    return 0;
}

// A sealed game of `n_players`: live at exactly `turn`, or, when `turn` is 0,
// played to its end.
static Wire sealed_game(const char *const *names, int n_players, int turn) {
    for (uint32_t s = FIRST_SEED; s < LAST_SEED; s++) {
        MsgEnvelope e;
        msg_envelope_init(&e);
        fill_seed(e.seed, s);
        e.game_id = 0x0123456789abcdefULL;
        e.n_players = (uint8_t)n_players;
        e.n_joins = n_players;
        for (int i = 0; i < n_players; i++) {
            e.joins[i].seat = (uint8_t)i;
            set_name(&e, i, names[i]);
        }
        deal(&g_game, e.seed, n_players);
        for (int moves = 0; moves < 2000 && step(&g_game); moves++) {
            const int over = game_done(&g_game) >= 0;
            if (turn == 0 && !over) continue;
            e.phase = over ? MSG_PHASE_FINISHED : MSG_PHASE_LIVE;
            static unsigned char body[1024];
            if (msg_seal(&e, &g_game, MSG_NO_BASE, body, sizeof body, &g_scratch) != MSG_EOK) break;
            if (turn != 0 && (over || e.turn > turn)) break;
            if (turn != 0 && e.turn < turn) continue;
            Wire w;
            w.n = msg_encode(&e, w.bytes, sizeof w.bytes);
            if (w.n < 0) { fprintf(stderr, "msg_encode: %d\n", w.n); exit(1); }
            return w;
        }
    }
    fprintf(stderr, "no seed makes a %d player game for turn %d\n", n_players, turn);
    exit(1);
}

// The replay code of a two player game played to its end (unit_v1.c REAL_CODE).
static void print_real_code(void) {
    for (uint32_t s = FIRST_SEED; s < LAST_SEED; s++) {
        unsigned char seed[MSG_SEED_LEN], code[512];
        fill_seed(seed, s);
        deal(&g_game, seed, 2);
        for (int moves = 0; moves < 2000 && step(&g_game); moves++) {}
        if (game_done(&g_game) < 0) continue;
        int n = replay_encode_v6_from_game(&g_game, seed, MSG_SEED_LEN, INT_MAX, code, sizeof code);
        if (n < 0) { fprintf(stderr, "replay_encode_v6_from_game: %d\n", n); exit(1); }
        printf("REAL_CODE\t");
        for (int i = 0; i < n; i++) printf("0x%02x,%s", code[i], i + 1 < n ? " " : "\n");
        return;
    }
    fprintf(stderr, "no seed makes a finished two player game\n");
    exit(1);
}

// Decodes `from`, lets `edit` change the envelope, encodes it again, proves it
// replays (when `must_replay`), and returns its base32 in g_b32.
static const char *make(const Wire *from, void (*edit)(MsgEnvelope *), int must_replay) {
    MsgEnvelope e;
    if (msg_decode(from->bytes, from->n, &e) != MSG_EOK) { fprintf(stderr, "fixture does not decode\n"); exit(1); }
    if (edit) edit(&e);
    int m = msg_encode(&e, g_out, sizeof g_out);
    if (m < 0) { fprintf(stderr, "msg_encode: %d\n", m); exit(1); }
    MsgEnvelope back;
    int rc = msg_decode(g_out, m, &back);
    if (rc == MSG_EOK) rc = msg_replay(&back, &g_game);
    if (must_replay && rc != MSG_EOK) { fprintf(stderr, "case does not replay: %d\n", rc); exit(1); }
    if (!must_replay && (msg_decode(g_out, m, &back) != MSG_EOK || rc == MSG_EOK)) {
        fprintf(stderr, "case meant to decode and then fail its replay did not\n");
        exit(1);
    }
    if (b32_encode(g_out, m, g_b32, sizeof g_b32) < 0) { fprintf(stderr, "b32\n"); exit(1); }
    return g_b32;
}

// Names an HTML page must escape, one of each of the five characters.
static void edit_html(MsgEnvelope *e) {
    set_name(e, 0, "<b>Ann</b>");
    set_name(e, 1, "Tom & \"Jerry\" 'J'");
}
// Names that are not ASCII.
static void edit_utf8(MsgEnvelope *e) {
    set_name(e, 0, "\xd0\x81\xd0\xbb\xd0\xba\xd0\xb0");   // Cyrillic
    set_name(e, 1, "Zo\xc3\xab \xf0\x9f\x83\x8f");        // e-diaeresis, a joker card emoji
}
// Bytes that are not UTF-8: a lone continuation byte and a cut sequence.
// msg_decode lets them through (only control bytes are refused), so the TS
// route showed whatever TextDecoder made of them.
static void edit_bad_utf8(MsgEnvelope *e) {
    set_name(e, 0, "A\x80" "B");
    set_name(e, 1, "C\xe2\x82");
}
// Two seats, one of them unnamed: the empty name is dropped before the count,
// so the title says "2 players".
static void edit_one_empty(MsgEnvelope *e) {
    set_name(e, 0, "");
    set_name(e, 1, "Bob");
}
// A lobby with one named seat: the title falls back to "N players".
static void edit_one_join(MsgEnvelope *e) {
    e->n_joins = 1;
    e->carry_key = 0;
    e->carry_fool = MSG_NO_FOOL;
}
// A plain (not rematch) lobby, two seats joined of four.
static void edit_plain_lobby(MsgEnvelope *e) {
    e->n_joins = 2;
    e->carry_key = 0;
    e->carry_fool = MSG_NO_FOOL;
}

// The header claims one more finished bout than the chain closed.
static void edit_lying_round(MsgEnvelope *e) { e->round = (uint8_t)(e->round + 1); }

int main(void) {
    const Wire w3 = sealed_game(ANNS, 3, 10);
    const Wire w2 = sealed_game(ANNS, 2, 12);
    const Wire w4 = sealed_game(FOUR, 4, 0);
    // The rematch lobby of the finished game, as the kernel builds it on a tap.
    Wire re;
    re.n = msg_rematch_lobby(w4.bytes, w4.n, 1700000000000ULL, 0, re.bytes, sizeof re.bytes, &g_scratch);
    if (re.n < 0) { fprintf(stderr, "msg_rematch_lobby: %d\n", re.n); exit(1); }

    char *live3 = strdup(make(&w3, NULL, 1));
    printf("live3_turn10\t1%s\n", live3);
    printf("live2_turn12\t1%s\n", make(&w2, NULL, 1));
    printf("finished4\t1%s\n", make(&w4, NULL, 1));
    printf("rematch4\t1%s\n", make(&re, NULL, 1));
    printf("lobby_one_name\t1%s\n", make(&re, edit_one_join, 1));
    printf("lobby_plain\t1%s\n", make(&re, edit_plain_lobby, 1));
    printf("names_html\t1%s\n", make(&w2, edit_html, 1));
    printf("names_utf8\t1%s\n", make(&w2, edit_utf8, 1));
    printf("names_bad_utf8\t1%s\n", make(&w2, edit_bad_utf8, 1));
    printf("names_one_empty\t1%s\n", make(&w2, edit_one_empty, 1));
    char *share = strdup(make(&w2, NULL, 1));
    // A share link's extras suffix: b32_decode stops at the dash.
    printf("share_suffix\t1%s-ABCDEFGH\n", share);
    // Base32 is case-blind in the kernel's decoder.
    for (char *p = share; *p; p++) if (*p >= 'A' && *p <= 'Z') *p = (char)(*p - 'A' + 'a');
    printf("lowercase\t1%s\n", share);
    // Percent-encoded blanks around it: the route decodes, then trims.
    printf("percent_blanks\t%%20%%0A1%s%%20\n", live3);
    // Cut in half: msg_decode or msg_replay refuses it.
    live3[strlen(live3) / 2] = 0;
    printf("truncated\t1%s\n", live3);
    printf("other_version\t2%s\n", make(&w3, NULL, 1));
    printf("garbage\thello-world\n");
    printf("one_garbage\t1zzzz9999\n");
    printf("bad_escape\t1%%E0%%A4%%A\n");
    // A good game with an escape that is not UTF-8 after it: decodeURIComponent
    // throws on it, so the whole link is generic, though the base32 decoder
    // would have skipped the byte.
    printf("bad_utf8_escape\t1%s%%FF\n", make(&w2, NULL, 1));
    // A header that claims a bout the chain never closed: msg_decode accepts it
    // and only msg_replay (MSG_EROUND) refuses it, so a route that skipped the
    // replay would claim "turn 10" here.
    printf("replay_refuses\t1%s\n", make(&w3, edit_lying_round, 0));
    print_real_code();
    return 0;
}
