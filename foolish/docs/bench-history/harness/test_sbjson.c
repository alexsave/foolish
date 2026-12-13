// test_sbjson.c - unit test of ad_sbjson.c (M-5 to M-2): the matching rule (the
// history file, and the version gate of M-3 and M-2 on the pushes), how a
// move's answer is counted, the legal moves of each era's rules, and the bodies
// of the moves. test_adapters.sh builds and runs it, and checks SBJ_ROWS against
// each commit's own files:
//   test_sbjson          the checks
//   test_sbjson --rows   one line a row: COMMIT JS VERSIONED HANDS (test_adapters.sh
//                        compares them with package-lock.json, supabase/functions/action
//                        and ServerContext.tsx's handsQuery of each commit)
#include "ad_sbjson.c"

#include <sys/stat.h>

static int fails;
#define CHECK(c) do { if (!(c)) { fprintf(stderr, "FAIL %s:%d %s\n", __FILE__, __LINE__, #c); fails++; } } while (0)

static int n_recv, n_ack, n_err;
static int ack_applied, ack_code;
static uint32_t ack_v, recv_v;
static char err_kind[32];
void bh_note_recv(int seat, uint32_t version) { (void)seat; n_recv++; recv_v = version; }
void bh_note_ack(int seat, int applied, int why, int status, int code, uint32_t v) {
    (void)seat; (void)why; (void)status;
    n_ack++;
    ack_applied = applied; ack_code = code; ack_v = v;
}
void bh_note_err(int seat, const char *kind, int code) { (void)seat; (void)code; n_err++; snprintf(err_kind, sizeof err_kind, "%s", kind); }
void bh_note_conn(int seat, int64_t a, int64_t b, int64_t c, int tls) { (void)seat; (void)a; (void)b; (void)c; (void)tls; }
static int64_t now_us = 1000000;
int64_t bh_now_us(void) { return now_us; }
static void reset_notes(void) { n_recv = n_ack = n_err = 0; err_kind[0] = 0; recv_v = ack_v = 0; }

// A PersonalGame of the seat u1 (player 0) against u2 (player 1).
static int game(char *out, size_t cap, const char *status, int defender, int first, const char *table, const char *hand,
                int hl0, int hl1, const char *more) {
    return snprintf(out, cap,
                    "{\"id\":\"g1\",\"status\":\"%s\",\"deck_length\":12,\"flipped\":{\"suit\":2,\"value\":6},\"power_suit\":2,"
                    "\"first_attacker\":%d,\"defender\":%d,\"table_battles\":%s,"
                    "\"players\":[{\"player_id\":\"u1\",\"status\":\"in\",\"name\":\"a\",\"hand_length\":%d,\"is_ai\":false},"
                    "{\"player_id\":\"u2\",\"status\":\"in\",\"name\":\"b\",\"hand_length\":%d,\"is_ai\":false}]%s,"
                    "\"self\":{\"player_id\":\"u1\",\"hand\":%s,\"awaiting_attack\":true}}",
                    status, first, defender, table, hl0, hl1, more, hand);
}

// An animation_events push in the row's serializer.
static void push(BhAd *a, const char *g, long version) {
    char frame[8192], ver[32] = "";
    if (version >= 0) snprintf(ver, sizeof ver, "\"version\":%ld,", version);
    int n;
    if (a->sb.vsn2)
        n = snprintf(frame, sizeof frame,
                     "[null,null,\"realtime:gu-g1-u1\",\"broadcast\",{\"event\":\"animation_events\",\"payload\":"
                     "{\"type\":\"animation_sequence\",\"events\":[],\"sequence_id\":\"s\",\"timestamp\":1,%s\"game\":%s},\"type\":\"broadcast\"}]",
                     ver, g);
    else
        n = snprintf(frame, sizeof frame,
                     "{\"topic\":\"realtime:gu-g1-u1\",\"event\":\"broadcast\",\"payload\":{\"type\":\"broadcast\",\"event\":\"animation_events\","
                     "\"payload\":{\"type\":\"animation_sequence\",\"events\":[],\"sequence_id\":\"s\",\"timestamp\":1,%s\"game\":%s}},\"ref\":null}",
                     ver, g);
    sj_on_text(a, frame, n);
}

static BhAd *seat(const char *commit, uint64_t *rng) {
    setenv("BH_COMMIT", commit, 1);
    BhNet net = { .port = 1 };   // nothing listens: a call fails at once (http_io)
    BhAd *a = ad_new(&net, 0, rng);
    CHECK(a != NULL);
    if (!a) exit(1);
    snprintf(a->gid, sizeof a->gid, "g1");
    snprintf(a->sb.uid, sizeof a->sb.uid, "u1");
    snprintf(a->topic, sizeof a->topic, "gu-g1-u1");
    snprintf(a->chat, sizeof a->chat, "chat:g1");
    return a;
}

static void answer(BhAd *a, const char *g) {
    size_t n = strlen(g);
    memcpy(a->sb.body, g, n + 1);
    a->sb.body_len = n;
    sj_answer(a, 200);
}

static int count(const SjMove *mv, int n, int type) {
    int k = 0;
    for (int i = 0; i < n; i++) k += mv[i].type == type;
    return k;
}

int main(int argc, char **argv) {
    if (argc > 1 && strcmp(argv[1], "--rows") == 0) {
        for (size_t i = 0; i < sizeof SBJ_ROWS / sizeof SBJ_ROWS[0]; i++)
            printf("%s %s %d %s\n", SBJ_ROWS[i].commit, SBJ_ROWS[i].js, SBJ_ROWS[i].versioned, SBJ_ROWS[i].hands);
        return 0;
    }
    setenv("BH_ANON_KEY", "test-anon", 1);
    setenv("BH_BROWSER", "0", 1);
    char dir[] = "/tmp/test_sbjson.XXXXXX";
    if (!mkdtemp(dir)) { perror("mkdtemp"); return 1; }
    setenv("BH_HIST", dir, 1);
    uint64_t rng = 1;
    char g[2048], g2[2048];
    const char *T1 = "[{\"attack\":{\"suit\":0,\"value\":9},\"defense\":null}]";
    const char *H1 = "[{\"suit\":0,\"value\":12},{\"suit\":2,\"value\":7},{\"suit\":0,\"value\":9},{\"suit\":1,\"value\":5}]";

    // ---- M-5: the history file ----
    BhAd *a = seat("956918be2", &rng);
    CHECK(a->row->vsn2 == 0 && a->row->versioned == 0 && a->row->bump_on_load == 1);
    game(g, sizeof g, "playing", 0, 1, T1, H1, 4, 5, "");
    reset_notes();
    push(a, g, -1);
    CHECK(n_recv == 1 && recv_v == 1 && n_err == 0);
    uint32_t b1 = a->bver;
    // The same state again (the spectator copy, a resend): the latest line of its fp, and the board does not move.
    push(a, g, -1);
    CHECK(n_recv == 2 && recv_v == 1 && a->bver == b1);
    // Another channel is not this seat's.
    char other[512];
    int on = snprintf(other, sizeof other, "{\"topic\":\"realtime:gu-g2-u1\",\"event\":\"broadcast\",\"payload\":{\"event\":\"animation_events\",\"payload\":{}},\"ref\":null}");
    sj_on_text(a, other, on);
    CHECK(n_recv == 2 && n_err == 0);
    // The move's answer: a new state is a new line, and the ack is at it; the board stays (the web drops answers).
    game(g2, sizeof g2, "playing", 0, 1, "[{\"attack\":{\"suit\":0,\"value\":9},\"defense\":{\"suit\":0,\"value\":12}}]", H1, 3, 5, "");
    reset_notes();
    answer(a, g2);
    CHECK(n_ack == 1 && ack_applied == 1 && ack_v == 2);
    CHECK(a->bver == b1);
    // The opponent's push of that state is the receipt at the same line.
    reset_notes();
    push(a, g2, -1);
    CHECK(n_recv == 1 && recv_v == 2 && a->bver == b1 + 1);
    // A refusal: 400, the status is the code.
    reset_notes();
    sj_answer(a, 400);
    CHECK(n_ack == 1 && ack_applied == 0 && ack_code == 400 && n_err == 0);
    // The defender's moves at T1: cover with a higher spade or a trump, pick up, pass with the other 9.
    SjMove mv[SBJ_MOVES_MAX];
    game(g, sizeof g, "playing", 0, 1, T1, H1, 4, 5, "");
    push(a, g, -1);
    int n = sj_legal(&a->cur, mv);
    CHECK(count(mv, n, SJ_COVER) == 2 && count(mv, n, SJ_PICKUP) == 1 && count(mv, n, SJ_PASS) == 1 && count(mv, n, SJ_ATTACK) == 0);
    // Pass only when the other seat holds the table + 1 cards.
    game(g, sizeof g, "playing", 0, 1, T1, H1, 4, 1, "");
    push(a, g, -1);
    n = sj_legal(&a->cur, mv);
    CHECK(count(mv, n, SJ_PASS) == 0);
    // The first attacker on an empty table: any card; M-5 says good only with awaiting_attack and all covered.
    game(g, sizeof g, "playing", 1, 0, "[]", H1, 4, 6, "");
    push(a, g, -1);
    n = sj_legal(&a->cur, mv);
    CHECK(count(mv, n, SJ_ATTACK) == 4 && count(mv, n, SJ_GOOD) == 0);
    game(g, sizeof g, "playing", 1, 0, "[{\"attack\":{\"suit\":3,\"value\":10},\"defense\":{\"suit\":3,\"value\":11}}]", H1, 4, 5, "");
    push(a, g, -1);
    n = sj_legal(&a->cur, mv);
    CHECK(count(mv, n, SJ_ATTACK) == 0 && count(mv, n, SJ_GOOD) == 1);
    // No room in the defender's hand: no attack.
    game(g, sizeof g, "playing", 1, 0, "[{\"attack\":{\"suit\":3,\"value\":9},\"defense\":null}]", H1, 4, 1, "");
    push(a, g, -1);
    n = sj_legal(&a->cur, mv);
    CHECK(count(mv, n, SJ_ATTACK) == 0);
    // The body of a cover, in the web's key order.
    char body[512];
    const char *fn;
    SjMove cov = { SJ_COVER, { 0, 12 }, { 0, 9 } };
    sj_move_body(a, &cov, body, sizeof body, &fn);
    CHECK(strcmp(fn, "cover") == 0);
    CHECK(strcmp(body, "{\"game_id\":\"g1\",\"cover_cards\":[{\"suit\":0,\"value\":12}],\"attack_cards\":[{\"suit\":0,\"value\":9}]}") == 0);
    ad_free(a);

    // ---- M-4: good_players ----
    a = seat("30a38591b", &rng);
    CHECK(a->row->versioned == 0 && a->row->bump_on_load == 0 && a->row->bump_idle_ms == 0);
    game(g, sizeof g, "playing", 1, 0, "[{\"attack\":{\"suit\":3,\"value\":10},\"defense\":{\"suit\":3,\"value\":11}}]", H1, 4, 5,
         ",\"good_players\":[\"u1\"]");
    push(a, g, -1);
    n = sj_legal(&a->cur, mv);
    CHECK(count(mv, n, SJ_GOOD) == 0);
    game(g, sizeof g, "playing", 1, 0, "[{\"attack\":{\"suit\":3,\"value\":10},\"defense\":{\"suit\":3,\"value\":11}}]", H1, 4, 5,
         ",\"good_players\":[]");
    push(a, g, -1);
    n = sj_legal(&a->cur, mv);
    CHECK(count(mv, n, SJ_GOOD) == 1);
    ad_free(a);

    // ---- M-3: the version gate on the pushes ----
    char d3[sizeof dir + 8];
    snprintf(d3, sizeof d3, "%s/m3", dir);
    mkdir(d3, 0700);
    setenv("BH_HIST", d3, 1);
    a = seat("8ca788b16", &rng);
    CHECK(a->sb.vsn2 == 1 && a->row->versioned == 1);
    game(g, sizeof g, "playing", 0, 1, T1, H1, 4, 5, "");
    reset_notes();
    push(a, g, 5);
    CHECK(n_recv == 1 && recv_v == 1 && a->have && a->cur.version == 5);
    uint32_t vv;
    int sst, scan;
    ad_poll(a, 0, &sst, &vv, &scan);
    CHECK(vv == 5);   // the core's board version is games.version
    // At or below the version held: dropped, no receipt, the board stays.
    game(g2, sizeof g2, "playing", 0, 1, "[]", H1, 4, 5, "");
    push(a, g2, 5);
    push(a, g2, 4);
    CHECK(n_recv == 1 && a->cur.version == 5 && a->cur.ntable == 1);
    // Newer: taken, a receipt at its history line.
    push(a, g2, 7);
    CHECK(n_recv == 2 && recv_v == 2 && a->cur.version == 7 && a->cur.ntable == 0);
    // A push with no version is a protocol error.
    reset_notes();
    push(a, g, -1);
    CHECK(n_recv == 0 && n_err == 1 && strcmp(err_kind, "phx_frame") == 0);
    // The answer carries no version: applied at its state's history line (a new state: line 3).
    game(g2, sizeof g2, "playing", 0, 1, "[{\"attack\":{\"suit\":1,\"value\":5},\"defense\":null}]", H1, 3, 5, "");
    reset_notes();
    answer(a, g2);
    CHECK(n_ack == 1 && ack_applied == 1 && ack_v == 3);
    // The Ready button: pressed once the lobby shows two players and the channel is joined;
    // a refused start (nothing listens here) is pressed again after SBJ_READY_RETRY_MS.
    game(g, sizeof g, "waiting", 0, 0, "[]", "[]", 0, 0, "");
    push(a, g, 20);
    a->joined = 1;
    int st, can;
    uint32_t ver;
    ad_poll(a, 0, &st, &ver, &can);
    CHECK(st == BH_ST_LOBBY && ver == 20 && a->ready_sent == 1 && a->ready_due >= 0);
    int64_t first_due = a->ready_due;
    ad_poll(a, 0, &st, &ver, &can);
    CHECK(a->ready_due == first_due);   // not pressed again before the retry time
    now_us += (SBJ_READY_RETRY_MS + 1) * 1000;
    ad_poll(a, 0, &st, &ver, &can);
    CHECK(a->ready_sent == 1 && a->ready_due > first_due);   // pressed again, and refused again
    SjMove pk = { SJ_PICKUP, { 0, 0 }, { 0, 0 } };
    sj_move_body(a, &pk, body, sizeof body, &fn);
    CHECK(strcmp(fn, "action") == 0 && strcmp(body, "{\"type\":\"pickup\",\"game_id\":\"g1\"}") == 0);
    ad_free(a);

    char cmd[600];
    snprintf(cmd, sizeof cmd, "rm -rf '%s'", dir);
    if (system(cmd) != 0) fprintf(stderr, "test_sbjson: could not remove %s\n", dir);
    if (fails) { fprintf(stderr, "test_sbjson: %d failed\n", fails); return 1; }
    fprintf(stderr, "test_sbjson: ok\n");
    return 0;
}
