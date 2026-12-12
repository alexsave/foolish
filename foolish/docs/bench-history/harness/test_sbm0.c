// test_sbm0.c - unit test of ad_sbm0.c (M0): the matching rule (which push is a
// receipt), how an action's answer is counted, and the ported TS encoders.
//   test_sbm0          the checks
//   test_sbm0 --wire   prints the action requests and answers of the fixed
//                      inputs, one hex line each; test_adapters.sh compares
//                      them with sdk/ts/wire/awire.ts of 2a2ec5974 (node).
#include "ad_sbm0.c"

static int fails;
#define CHECK(c) do { if (!(c)) { fprintf(stderr, "FAIL %s:%d %s\n", __FILE__, __LINE__, #c); fails++; } } while (0)

static int n_recv, n_ack, n_err;
static int ack_applied, ack_why, ack_status, ack_code;
static uint32_t ack_v;
static char err_kind[32];
void bh_note_recv(int seat, uint32_t version) { (void)seat; (void)version; n_recv++; }
void bh_note_ack(int seat, int applied, int why, int status, int code, uint32_t v) {
    (void)seat;
    n_ack++;
    ack_applied = applied; ack_why = why; ack_status = status; ack_code = code; ack_v = v;
}
void bh_note_err(int seat, const char *kind, int code) { (void)seat; (void)code; n_err++; snprintf(err_kind, sizeof err_kind, "%s", kind); }
void bh_note_conn(int seat, int64_t a, int64_t b, int64_t c, int tls) { (void)seat; (void)a; (void)b; (void)c; (void)tls; }
int64_t bh_now_us(void) { return 1000000; }
static void reset_notes(void) { n_recv = n_ack = n_err = 0; err_kind[0] = 0; }

// The fixed inputs: a game id, an awire, an intent version.
static const struct { const char *gid; uint8_t wire[8]; int wn; uint32_t intent; } REQ[] = {
    { "5f3a9c", { 0, 1, 12 }, 3, 0 },
    { "abcdef", { 1, 1, 20, 7 }, 4, 1 },
    { "0123456789abcdef", { 3, 0 }, 2, 0x01020304u },
    { "z", { 2, 2, 5, 18 }, 4, 0xffffffffu },
};
static const uint8_t RESP[][7] = {
    { 1, 0, 0, 7, 0, 0, 0 }, { 1, 1, 100, 0x10, 0x27, 0, 0 }, { 1, 2, 0, 0xff, 0xff, 0xff, 0xff },
};

static void print_wire(void) {
    for (size_t i = 0; i < sizeof REQ / sizeof REQ[0]; i++) {
        uint8_t out[128];
        int n = m0_action_request(REQ[i].gid, REQ[i].wire, REQ[i].wn, REQ[i].intent, out, sizeof out);
        printf("req");
        for (int k = 0; k < n; k++) printf(" %02x", out[k]);
        printf("\n");
    }
    for (size_t i = 0; i < sizeof RESP / sizeof RESP[0]; i++) {
        int s, c;
        uint32_t v;
        if (m0_action_response(RESP[i], 7, &s, &c, &v) == 0) printf("resp %d %d %u\n", s, c, v);
        else printf("resp null\n");
    }
}

// A broadcast frame (vsn 2.0.0) as Realtime sends the functions' REST broadcast.
static void feed(BhAd *a, const char *topic, const char *t, long v, const char *b64) {
    char frame[4096];
    int n = snprintf(frame, sizeof frame,
                     "[null,null,\"realtime:%s\",\"broadcast\",{\"event\":\"animation_events\",\"payload\":{\"t\":\"%s\",\"s\":\"x\",\"v\":%ld,\"b\":\"%s\"},\"type\":\"broadcast\"}]",
                     topic, t, v, b64);
    on_text(a, frame, n);
}

int main(int argc, char **argv) {
    if (argc > 1 && strcmp(argv[1], "--wire") == 0) { print_wire(); return 0; }
    setenv("BH_ANON_KEY", "test-anon", 1);
    setenv("BH_BROWSER", "0", 1);
    uint64_t rng = 1;
    BhNet net = { .port = 1 };   // nothing listens: a refetch fails at once (http_io)
    BhAd *a = ad_new(&net, 0, &rng);
    CHECK(a != NULL);
    snprintf(a->gid, sizeof a->gid, "g1");
    snprintf(a->sb.uid, sizeof a->sb.uid, "u1");
    snprintf(a->topic, sizeof a->topic, "gu-g1-u1");
    client_init(&a->c, &a->slot);
    a->have = 1;
    a->c.view.version = 5;

    // The matching rule: a push at or below the version held is not a receipt and fetches nothing.
    reset_notes();
    feed(a, "gu-g1-u1", "as3", 5, "AAAA");
    feed(a, "gu-g1-u1", "as3", 3, "AAAA");
    CHECK(n_recv == 0 && n_err == 0);
    // Another game's channel is not this seat's.
    feed(a, "gu-g2-u1", "as3", 9, "AAAA");
    CHECK(n_recv == 0 && n_err == 0);
    // A newer push that does not open refetches the row (cast_refetch), and is no receipt.
    reset_notes();
    feed(a, "gu-g1-u1", "as3", 6, "AAAA");
    CHECK(n_recv == 0 && n_err >= 1);
    CHECK(strcmp(err_kind, "http_io") == 0 || strcmp(err_kind, "connect") == 0);
    // An envelope that is not as3 is a protocol error.
    reset_notes();
    feed(a, "gu-g1-u1", "as2", 7, "AAAA");
    CHECK(n_err == 1 && strcmp(err_kind, "phx_frame") == 0);

    // The answer: applied at its version.
    reset_notes();
    memcpy(a->sb.body, RESP[0], 7);
    a->sb.body_len = 7;
    read_answer(a, 200, 5);
    CHECK(n_ack == 1 && ack_applied == 1 && ack_v == 7 && ack_status == 0);
    CHECK(a->reconcile_due < 0);
    // Refused at a newer version: refused, and a refetch is due.
    reset_notes();
    memcpy(a->sb.body, RESP[1], 7);
    read_answer(a, 200, 5);
    CHECK(n_ack == 1 && ack_applied == 0 && ack_status == 1 && ack_code == 100 && ack_v == 10000);
    CHECK(a->reconcile_due >= 0 && a->reconcile_v == 10000);
    // A JSON refusal (400): refused, the status is the code, no error.
    reset_notes();
    read_answer(a, 400, 5);
    CHECK(n_ack == 1 && ack_applied == 0 && ack_code == 400 && n_err == 0);
    // A short answer is an envelope error and a refusal.
    reset_notes();
    a->sb.body_len = 3;
    read_answer(a, 200, 5);
    CHECK(n_ack == 1 && ack_applied == 0 && n_err == 1);

    // The ported encoder, against the bytes the TS source gives (also compared live by test_adapters.sh).
    uint8_t out[64];
    int n = m0_action_request("abcdef", REQ[1].wire, 4, 1, out, sizeof out);
    static const uint8_t want[] = { 2, 6, 'a', 'b', 'c', 'd', 'e', 'f', 1, 0, 0, 0, 1, 1, 20, 7 };
    CHECK(n == (int)sizeof want && memcmp(out, want, sizeof want) == 0);
    ad_free(a);
    if (fails) { fprintf(stderr, "test_sbm0: %d failed\n", fails); return 1; }
    fprintf(stderr, "test_sbm0: ok\n");
    return 0;
}
