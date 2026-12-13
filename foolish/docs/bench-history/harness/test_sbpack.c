// test_sbpack.c - unit test of ad_sbpack.c (M-1): the packed envelope, the walk
// to the evwire trailer, the version gate on the as2 pushes (the matching rule),
// how a move's answer is counted, and the bytes of a move. The game states come
// from the commit's own kernel (start_game, state_put, handle_attack).
// test_adapters.sh builds it against M-1's cnitro and runs it.
#include "ad_sbpack.c"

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

static void put16(uint8_t *p, unsigned v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }

// encodeGameResponse: the envelope of seat SEAT at VERSION, with STATUS in the roster.
static size_t envelope(uint8_t *out, const Game *g, int seat, uint32_t version, const char *status) {
    char roster[256];
    int rl = snprintf(roster, sizeof roster,
                      "{\"id\":\"g1\",\"name\":\"n\",\"players\":[{\"player_id\":\"u1\",\"name\":\"a\",\"is_ai\":false},"
                      "{\"player_id\":\"u2\",\"name\":\"b\",\"is_ai\":false}],\"status\":\"%s\",\"good_players\":[],\"good_timestamp\":null}",
                      status);
    size_t q = 0;
    out[q++] = 1;
    out[q++] = 1;
    out[q++] = (uint8_t)seat;
    out[q++] = (uint8_t)version; out[q++] = (uint8_t)(version >> 8); out[q++] = (uint8_t)(version >> 16); out[q++] = (uint8_t)(version >> 24);
    put16(out + q, (unsigned)rl);
    q += 2;
    memcpy(out + q, roster, (size_t)rl);
    q += (size_t)rl;
    uint8_t view[4096];
    view[0] = VIEW_FORMAT_VERSION;
    view[1] = (uint8_t)seat;
    int vl = 2 + state_put(g, seat, view + 2);
    put16(out + q, (unsigned)vl);
    q += 2;
    memcpy(out + q, view, (size_t)vl);
    return q + (size_t)vl;
}

// An evwire buffer for VIEWER: one event (a card, the target and battle bytes,
// the snapshot SNAP), then the trailer FINAL.
static size_t evwire(uint8_t *out, const Game *snap, const Game *final, int viewer) {
    size_t q = 0;
    out[q++] = EVWIRE_FORMAT_VERSION;
    out[q++] = (uint8_t)viewer;
    out[q++] = 0xFF;
    out[q++] = 1;
    uint8_t ev[] = { EVW_T_ATTACK_PASS, 0, 0, 0xFF, EVW_LOC_TABLE, 3, 1, 5, 6, 0 };
    memcpy(out + q, ev, sizeof ev);
    q += sizeof ev;
    int sl = state_put(snap, viewer, out + q + 2);
    put16(out + q, (unsigned)sl);
    q += 2 + (size_t)sl;
    int fl = state_put(final, viewer, out + q + 2);
    put16(out + q, (unsigned)fl);
    return q + 2 + (size_t)fl;
}

static size_t b64(const uint8_t *in, size_t n, char *out) {
    static const char A[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    size_t k = 0;
    for (size_t i = 0; i < n; i += 3) {
        uint32_t v = (uint32_t)in[i] << 16 | (i + 1 < n ? (uint32_t)in[i + 1] << 8 : 0) | (i + 2 < n ? in[i + 2] : 0);
        out[k++] = A[v >> 18 & 63];
        out[k++] = A[v >> 12 & 63];
        out[k++] = i + 1 < n ? A[v >> 6 & 63] : '=';
        out[k++] = i + 2 < n ? A[v & 63] : '=';
    }
    out[k] = 0;
    return k;
}

// An as2 push (vsn 2.0.0) of the evwire bytes EW at version V.
static void push(BhAd *a, const uint8_t *ew, size_t n, long v) {
    static char frame[1 << 16], b[1 << 15];
    b64(ew, n, b);
    int k = snprintf(frame, sizeof frame,
                     "[null,null,\"realtime:gu-g1-u1\",\"broadcast\",{\"event\":\"animation_events\",\"payload\":"
                     "{\"t\":\"as2\",\"s\":\"s1\",\"v\":%ld,\"b\":\"%s\"},\"type\":\"broadcast\"}]", v, b);
    sbp_on_text(a, frame, k);
}

static void answer(BhAd *a, int status, int code, uint32_t v) {
    uint8_t r[7] = { 1, (uint8_t)status, (uint8_t)code, (uint8_t)v, (uint8_t)(v >> 8), (uint8_t)(v >> 16), (uint8_t)(v >> 24) };
    memcpy(a->sb.body, r, sizeof r);
    a->sb.body_len = sizeof r;
    sbp_answer(a, 200);
}

int main(void) {
    uint64_t rng = 1;
    setenv("BH_ANON_KEY", "test-anon", 1);
    BhNet net = { .port = 1 };   // nothing listens: a call fails at once (http_io)
    BhAd *a = ad_new(&net, 0, &rng);
    CHECK(a != NULL);
    if (!a) return 1;
    snprintf(a->gid, sizeof a->gid, "g1");
    snprintf(a->sb.uid, sizeof a->sb.uid, "u1");
    snprintf(a->topic, sizeof a->topic, "gu-g1-u1");
    snprintf(a->chat, sizeof a->chat, "chat:g1");

    // A dealt game of two, from the kernel.
    static Game g0, g1, rd;
    g0.num_players = 2;
    game_set_seed(7);
    start_game(&g0);
    CHECK(g0.status == GAME_STATUS_PLAYING);
    int fa = g0.first_attacker, other = 1 - fa;

    // ---- The envelope: the seat, the version and the roster's status ----
    static uint8_t env[8192];
    size_t n = envelope(env, &g0, fa, 12, "playing");
    int seat = -1;
    long ver = -1;
    CHECK(sbp_envelope(a, env, n, &rd, &seat, &ver) && seat == fa && ver == 12 && rd.status == GAME_STATUS_PLAYING);
    CHECK(rd.players[fa].hand_count == g0.players[fa].hand_count && rd.num_players == 2);
    // The column's status rules over the blob's.
    n = envelope(env, &g0, fa, 12, "game_over");
    CHECK(sbp_envelope(a, env, n, &rd, &seat, &ver) && rd.status == GAME_STATUS_GAME_OVER);
    env[0] = 2;
    CHECK(!sbp_envelope(a, env, n, &rd, &seat, &ver));   // an unknown format

    // ---- The pushes: the trailer, and the version gate ----
    // g1: the first attacker has attacked with its first card.
    g1 = g0;
    Card c0 = g1.players[fa].hand[0];
    CHECK(handle_attack(&g1, fa, &c0, 1));
    static uint8_t ew[8192];
    size_t en = evwire(ew, &g1, &g0, fa);   // the snapshot has the attack; the final state does not
    reset_notes();
    push(a, ew, en, 5);
    CHECK(n_recv == 1 && recv_v == 5 && a->have && a->version == 5 && a->seat_idx == fa && a->g.num_battles == 0);
    en = evwire(ew, &g0, &g1, fa);
    push(a, ew, en, 5);   // at the version held: dropped
    push(a, ew, en, 4);   // below: dropped
    CHECK(n_recv == 1 && a->version == 5 && a->g.num_battles == 0);
    push(a, ew, en, 7);   // newer: taken
    CHECK(n_recv == 2 && recv_v == 7 && a->version == 7 && a->g.num_battles == 1);
    // A push whose bytes do not open: no receipt, and the row is refetched (no server here).
    reset_notes();
    push(a, ew, en - 3, 9);
    CHECK(n_recv == 0 && a->version == 7 && n_err >= 1);
    // The core's board version is the version held.
    int st, can;
    uint32_t v;
    a->joined = 1;
    ad_poll(a, 0, &st, &v, &can);
    CHECK(st == BH_ST_PLAY && v == 7);

    // ---- The legal moves: the kernel's ----
    // At g0, the first attacker attacks and the defender waits.
    sbp_adopt(a, &g0, fa, 20, 0);
    CHECK(sbp_legal(a) > 0);
    for (int i = 0; i < a->lm.n; i++) CHECK(a->lm.moves[i].type == MOVE_ATTACK);
    sbp_adopt(a, &g0, other, 21, 0);
    CHECK(sbp_legal(a) == 0);
    ad_poll(a, 0, &st, &v, &can);
    CHECK(st == BH_ST_PLAY && can == 0);
    // At g1, the defender may cover or pick up.
    sbp_adopt(a, &g1, other, 22, 0);
    int nm = sbp_legal(a), pick = 0;
    for (int i = 0; i < nm; i++) pick += a->lm.moves[i].type == MOVE_PICKUP;
    CHECK(nm >= 1 && pick == 1);

    // ---- The bytes of a move: encodeActionRequest(gid, encodeAction(move)) ----
    uint8_t req[300];
    LegalMove m = { .type = MOVE_ATTACK, .n_cards = 1 };
    m.cards[0] = (Card){ .suit = 1, .value = 6 };
    int k = sbp_request(a, &m, req, (int)sizeof req);
    uint8_t want_attack[] = { 1, 2, 'g', '1', AWIRE_ATTACK, 1, 1 * 13 + 5 };
    CHECK(k == (int)sizeof want_attack && memcmp(req, want_attack, sizeof want_attack) == 0);
    LegalMove cv = { .type = MOVE_COVER, .n_cards = 1 };
    cv.cards[0] = (Card){ .suit = 2, .value = 9 };
    cv.attack_cards[0] = (Card){ .suit = 2, .value = 3 };
    k = sbp_request(a, &cv, req, (int)sizeof req);
    uint8_t want_cover[] = { 1, 2, 'g', '1', AWIRE_COVER, 1, 2 * 13 + 8, 2 * 13 + 2 };
    CHECK(k == (int)sizeof want_cover && memcmp(req, want_cover, sizeof want_cover) == 0);
    LegalMove pk = { .type = MOVE_PICKUP, .n_cards = 0 };
    k = sbp_request(a, &pk, req, (int)sizeof req);
    uint8_t want_pickup[] = { 1, 2, 'g', '1', AWIRE_PICKUP, 0 };
    CHECK(k == (int)sizeof want_pickup && memcmp(req, want_pickup, sizeof want_pickup) == 0);
    // The kernel reads the same bytes back.
    AwireAction back;
    CHECK(awire_decode(want_cover + 4, (int)sizeof want_cover - 4, &back) && back.kind == AWIRE_COVER && back.cards[0].value == 9 &&
          back.attacks[0].value == 3);

    // ---- The answers ----
    reset_notes();
    answer(a, SBP_APPLIED, 0, 9);
    CHECK(n_ack == 1 && ack_applied == 1 && ack_v == 9);
    reset_notes();
    answer(a, SBP_REJECTED, 7, 9);
    CHECK(n_ack == 1 && ack_applied == 0 && ack_code == 7);
    reset_notes();
    answer(a, SBP_MOOT, 0, 9);
    CHECK(n_ack == 1 && ack_applied == 0);
    reset_notes();
    a->sb.body_len = 0;
    sbp_answer(a, 400);
    CHECK(n_ack == 1 && ack_applied == 0 && ack_code == 400);

    ad_free(a);
    printf("test_sbpack: %s\n", fails ? "FAILED" : "ok");
    if (fails) fprintf(stderr, "test_sbpack: %d failed\n", fails);
    return fails ? 1 : 0;
}
