// test_phoenix.c - unit test of ad_phoenix.c (M2): the Phoenix frames it reads,
// the matching rule (which board is a receipt, at which version) and how an
// action's answer is counted. The envelopes and casts are M2's own kernel's
// (test_table.h), sent as the facade sends them (base64 in a broadcast).
// Built with -DBH_SB_HOSTED against M1's kernel (6dca797e6), it is the test of
// the sbphoenix adapter: the same checks with M1's kernel, and the browser's
// preflight cache (7200 s on /functions/v1, 5 s elsewhere).
//   BH_WORK=<scratch dir> scripts/test_adapters.sh
#include "ad_phoenix.c"
#include "test_table.h"

static int fails;
#define CHECK(c) do { if (!(c)) { fprintf(stderr, "FAIL %s:%d %s\n", __FILE__, __LINE__, #c); fails++; } } while (0)

// What the adapter reported.
static int n_recv, n_ack, n_err;
static uint32_t last_recv;
static int ack_applied, ack_why, ack_status, ack_code;
static uint32_t ack_v;
static char err_kind[32];
static int err_code;
void bh_note_recv(int seat, uint32_t version) { (void)seat; n_recv++; last_recv = version; }
void bh_note_ack(int seat, int applied, int why, int status, int code, uint32_t v) {
    (void)seat;
    n_ack++;
    ack_applied = applied; ack_why = why; ack_status = status; ack_code = code; ack_v = v;
}
void bh_note_err(int seat, const char *kind, int code) { (void)seat; n_err++; snprintf(err_kind, sizeof err_kind, "%s", kind); err_code = code; }
void bh_note_conn(int seat, int64_t a, int64_t b, int64_t c, int tls) { (void)seat; (void)a; (void)b; (void)c; (void)tls; }
static int64_t now_us = 1000000;
int64_t bh_now_us(void) { return now_us; }

static void reset_notes(void) { n_recv = n_ack = n_err = 0; last_recv = 0; err_kind[0] = 0; }

// A broadcast of CAST on TOPIC, as rt_publish_cast frames it (vsn 2.0.0).
static void feed_cast(BhAd *a, const char *topic, const uint8_t *cast, int n) {
    static char b64[1 << 16], frame[1 << 17];
    cb_b64_encode(cast, (size_t)n, b64, sizeof b64);
    int fl = snprintf(frame, sizeof frame,
                      "[null,null,\"realtime:%s\",\"broadcast\",{\"event\":\"animation_events\",\"payload\":{\"b\":\"%s\"},\"type\":\"broadcast\"}]",
                      topic, b64);
    on_frame(a, frame, fl);
}

// An action's answer, in a->body, then counted.
static void answer(BhAd *a, int st, const uint8_t *body, int n, uint32_t held) {
    memcpy(a->body, body, (size_t)n);
    a->body_len = (size_t)n;
    read_answer(a, st, held);
}

int main(void) {
    setenv("BH_ANON_KEY", "test-anon-key", 1);
    uint64_t rng = bh_seat_state(BH_SEED, 1);
    BhNet net = { .port = 1 };   // nothing listens: a refetch fails at once, counted as connect
    BhAd *a = ad_new(&net, 1, &rng);
    CHECK(a != NULL);
    snprintf(a->uid, sizeof a->uid, "%s", TT_ID_B);
    snprintf(a->gid, sizeof a->gid, "%s", TT_GID);
    snprintf(a->topic, sizeof a->topic, "gu-%s-%s", TT_GID, TT_ID_B);

    static TestTable tt;
    static uint8_t env[1 << 15], cast4[1 << 15], cast6[1 << 15];
    CHECK(tt_deal(&tt) == 0);
    int el = tt_envelope_b(&tt, env, sizeof env);
    CHECK(el > 0 && adopt_env(a, env, el));
    CHECK(a->c.view.version == 3);
    CHECK(tt_move(&tt) == 0);
    int c4 = tt_cast_b(&tt, cast4, sizeof cast4);
    CHECK(tt_move(&tt) == 0 && tt_move(&tt) == 0);
    int c6 = tt_cast_b(&tt, cast6, sizeof cast6);
    CHECK(c4 > 0 && c6 > 0);

    // The channel join: only the reply to the open join's ref counts.
    a->join_ref = 7;
    char reply[256];
    int rl = snprintf(reply, sizeof reply, "[\"7\",\"8\",\"realtime:%s\",\"phx_reply\",{\"status\":\"ok\",\"response\":{}}]", a->topic);
    on_frame(a, reply, rl);
    CHECK(a->joined == 0);   // ref 8 is not the join's
    rl = snprintf(reply, sizeof reply, "[\"7\",\"7\",\"realtime:%s\",\"phx_reply\",{\"status\":\"ok\",\"response\":{}}]", a->topic);
    on_frame(a, reply, rl);
    CHECK(a->joined == 1);
    reset_notes();
    rl = snprintf(reply, sizeof reply, "[\"7\",\"7\",\"realtime:%s\",\"phx_reply\",{\"status\":\"error\",\"response\":{\"reason\":\"no\"}}]", a->topic);
    on_frame(a, reply, rl);
    CHECK(n_err == 1 && strcmp(err_kind, "phx_join") == 0 && a->rejoin_due >= 0);

    // A cast newer than the board held is a receipt at the cast's version.
    reset_notes();
    feed_cast(a, a->topic, cast4, c4);
    CHECK(n_recv == 1 && last_recv == 4 && n_err == 0);
    CHECK(a->c.view.version == 4);
    // The same cast again is stale (anim_should_drop_stale): no receipt, the board stays.
    reset_notes();
    feed_cast(a, a->topic, cast4, c4);
    CHECK(n_recv == 0 && n_err == 0 && a->c.view.version == 4);
    // Another game's channel, and the heartbeat's reply, are not this seat's.
    feed_cast(a, "gu-othergame-" TT_ID_B, cast6, c6);
    const char *hb = "[null,\"3\",\"phoenix\",\"phx_reply\",{\"status\":\"ok\",\"response\":{}}]";
    on_frame(a, hb, (int)strlen(hb));
    CHECK(n_recv == 0 && n_err == 0);
    // M2's casts carry the whole board: one past a skipped version opens, and is a receipt at its own version.
    feed_cast(a, a->topic, cast6, c6);
    CHECK(n_recv == 1 && last_recv == 6 && a->c.view.version == 6);
    // A frame that is not a Phoenix array, and a cast that is not base64: errors, no receipt.
    reset_notes();
    const char *obj = "{\"event\":\"x\"}";
    on_frame(a, obj, (int)strlen(obj));
    CHECK(n_err == 1 && strcmp(err_kind, "phx_frame") == 0);
    reset_notes();
    rl = snprintf(reply, sizeof reply, "[null,null,\"realtime:%s\",\"broadcast\",{\"event\":\"animation_events\",\"payload\":{\"b\":\"*\"}}]", a->topic);
    on_frame(a, reply, rl);
    CHECK(n_err == 1 && strcmp(err_kind, "phx_frame") == 0 && n_recv == 0);
    // A cast whose header does not read is refetched (cast_refetch, then the row; nothing listens here).
    reset_notes();
    static const uint8_t junk[8] = { 0xff, 0xfe, 0, 1, 2, 3, 4, 5 };
    feed_cast(a, a->topic, junk, sizeof junk);
    CHECK(n_recv == 0 && n_err >= 1);

    // The action's answer. APPLIED: the ack, applied, at the answer's version.
    uint8_t body[64];
    int bl = table_action_response(TABLE_APPLIED, 0, 7, body, sizeof body);
    reset_notes();
    answer(a, 200, body, bl, 6);
    CHECK(n_ack == 1 && ack_applied == 1 && ack_why == 0 && ack_v == 7 && a->reconcile_due < 0);
    // REJECTED at a newer version: a refusal (status and reject code kept), and the reconcile is armed.
    bl = table_action_response(TABLE_REJECTED, TABLE_REJECT_STALE_ROUND, 9, body, sizeof body);
    reset_notes();
    answer(a, 200, body, bl, 6);
    CHECK(n_ack == 1 && ack_applied == 0 && ack_why == 0 && ack_status == TABLE_STATUS_REJECTED &&
          ack_code == TABLE_REJECT_STALE_ROUND && ack_v == 9);
    CHECK(a->reconcile_due >= 0 && a->reconcile_v == 9);
    // MOOT at the board held: a refusal, no reconcile.
    a->reconcile_due = -1;
    bl = table_action_response(TABLE_MOOT, 0, 6, body, sizeof body);
    reset_notes();
    answer(a, 200, body, bl, 6);
    CHECK(n_ack == 1 && ack_applied == 0 && ack_status == TABLE_STATUS_MOOT && a->reconcile_due < 0);
    // 400: the AskRefusal's why and code; no error.
    AskRefusal f = { ASK_WHY_REFUSED, TABLE_E_NOT_SEATED, 0 };
    bl = ask_refusal_encode(&f, body, sizeof body);
    reset_notes();
    answer(a, 400, body, bl, 6);
    CHECK(n_ack == 1 && ack_applied == 0 && ack_why == ASK_WHY_REFUSED && ack_code == TABLE_E_NOT_SEATED && n_err == 0);
    // 500: a refusal and an http error.
    AskRefusal g = { ASK_WHY_INTERNAL, 0, 0 };
    bl = ask_refusal_encode(&g, body, sizeof body);
    reset_notes();
    answer(a, 500, body, bl, 6);
    CHECK(n_ack == 1 && ack_applied == 0 && ack_why == ASK_WHY_INTERNAL && n_err == 1 && strcmp(err_kind, "http") == 0);
    // No answer at all (the connection failed): still answered, as INTERNAL.
    reset_notes();
    answer(a, 0, body, 0, 6);
    CHECK(n_ack == 1 && ack_applied == 0 && ack_why == ASK_WHY_INTERNAL);

#ifdef BH_SB_HOSTED
    // The browser's preflight cache (nothing listens: each preflight that goes out is a "preflight" error).
    CHECK(strcmp(ad_name(), "phoenix-supabase-hosted") == 0 && a->browser == 1);
    int pre_errs = 0;
    #define PRE(path) do { reset_notes(); preflight(a, "POST", path, 1); pre_errs = strcmp(err_kind, "preflight") == 0; } while (0)
    PRE("/functions/v1/action");
    CHECK(pre_errs == 1);
    PRE("/rest/v1/player_views?select=view&game_id=eq.g");
    CHECK(pre_errs == 1);
    now_us += 4000000;   // 4 s: both are held
    PRE("/functions/v1/action");
    CHECK(pre_errs == 0);
    PRE("/rest/v1/player_views?select=view&game_id=eq.g");
    CHECK(pre_errs == 0);
    now_us += 2000000;   // 6 s: the REST entry (5 s, Chrome's default) expired; the function's (7200 s) holds
    PRE("/rest/v1/player_views?select=view&game_id=eq.g");
    CHECK(pre_errs == 1);
    PRE("/functions/v1/action");
    CHECK(pre_errs == 0);
    now_us += 7200000000LL;   // past Access-Control-Max-Age 7200
    PRE("/functions/v1/action");
    CHECK(pre_errs == 1);
    #undef PRE
#endif
    ad_free(a);
#ifdef BH_SB_HOSTED
    puts(fails ? "test_sbphoenix: FAILED" : "test_sbphoenix: ok");
    return fails != 0;
#endif
    puts(fails ? "test_phoenix: FAILED" : "test_phoenix: ok");
    return fails != 0;
}
