// test_express.c - unit test of ad_express.c's matching rule: the fingerprint of a view is the same
// for both seats, the history file numbers states as the header says, and a lobby view is not a game.
//   scripts/test_express.sh
#include "ad_express.c"

void bh_note_recv(int seat, uint32_t version) { (void)seat; (void)version; }
void bh_note_ack(int seat, int applied, int why, int status, int code, uint32_t v) { (void)seat; (void)applied; (void)why; (void)status; (void)code; (void)v; }
void bh_note_err(int seat, const char *kind, int code) { (void)seat; fprintf(stderr, "error %s %d\n", kind, code); exit(1); }
void bh_note_conn(int seat, int64_t a, int64_t b, int64_t c, int tls) { (void)seat; (void)a; (void)b; (void)c; (void)tls; }
int64_t bh_now_us(void) { return 0; }

static int fails;
#define CHECK(c) do { if (!(c)) { fprintf(stderr, "FAIL %s:%d %s\n", __FILE__, __LINE__, #c); fails++; } } while (0)

static const char *VIEW =
    "{\"deck_length\":20,\"flipped\":{\"suit\":1,\"value\":9},\"self\":{\"id\":\"%s\",\"name\":\"x\",\"hand\":%s,\"status\":\"in\"},"
    "\"players\":[{\"name\":\"a\",\"id\":\"aaaaaa\",\"hand_length\":%d,\"status\":\"in\"},{\"name\":\"b\",\"id\":\"bbbbbb\",\"hand_length\":%d,\"status\":\"in\"}],"
    "\"status\":\"%s\",\"powerSuit\":1,\"firstAttacker\":0,\"currentlyAttacked\":1,\"previousFirstAttacker\":0,\"previousCurrentlyAttacked\":1,"
    "\"table\":[{\"attack\":{\"suit\":0,\"value\":10},\"defense\":null}]}";

static int read_view(const char *id, const char *hand, int ha, int hb, const char *status, View *v, Tok *tk) {
    char js[2048];
    snprintf(js, sizeof js, VIEW, id, hand, ha, hb, status);
    int nt = jparse(js, (int)strlen(js), tk);
    return nt > 0 && view_read(js, tk, 0, v);
}

int main(void) {
    static Tok tk[TOK_MAX];
    View va, vb, vc;
    CHECK(read_view("aaaaaa", "[{\"suit\":0,\"value\":9},{\"suit\":2,\"value\":12}]", 2, 3, "free_play", &va, tk));
    CHECK(read_view("bbbbbb", "[{\"suit\":3,\"value\":13}]", 2, 3, "free_play", &vb, tk));
    CHECK(va.me == 0 && vb.me == 1);
    CHECK(va.fp == vb.fp);        // the public view is one for both seats
    CHECK(va.board != vb.board);  // the seat's board holds its hand
    CHECK(read_view("aaaaaa", "[]", 2, 2, "free_play", &vc, tk));
    CHECK(vc.fp != va.fp);        // a hand_length is public
    CHECK(read_view("aaaaaa", "[]", 0, 0, "waiting", &vc, tk));
    CHECK(vc.over && vc.fp == over_fp());   // both hands empty with the deck back: the end

    // The history: the mover's state is a line of its own, a push finds the latest line of its fp.
    char dir[] = "/tmp/bh-test-express-XXXXXX";
    CHECK(mkdtemp(dir) != NULL);
    BhAd a = { 0 };
    snprintf(a.hist, sizeof a.hist, "%s", dir);
    snprintf(a.gid, sizeof a.gid, "g1");
    CHECK(hist_mark(&a, 11, 1) == 1);
    CHECK(hist_mark(&a, 11, 1) == 1);   // the same state again: the last line
    CHECK(hist_mark(&a, 22, 1) == 2);
    CHECK(hist_mark(&a, 11, 0) == 1);   // a stale push of the first state does not move history back
    CHECK(hist_mark(&a, 33, 0) == 3);   // a state nobody wrote (the server's timer): appended
    CHECK(hist_mark(&a, 33, 1) == 3);   // then the mover's own answer for it is that line
    CHECK(hist_mark(&a, 11, 1) == 4);   // a state that comes back is a new line for its mover
    CHECK(hist_mark(&a, 11, 0) == 4);   // and a push of it is read as the latest
    CHECK(hist_mark(&a, 44, 0) == 5);   // a push wrote a state that the mover answers late
    CHECK(hist_mark(&a, 55, 1) == 6);   // another state came behind it
    CHECK(hist_mark(&a, 44, 1) == 5);   // the mover takes the line the push wrote: a window of two lines
    char cmd[300];
    snprintf(cmd, sizeof cmd, "rm -rf %s", dir);
    CHECK(system(cmd) == 0);
    puts(fails ? "test_express: FAILED" : "test_express: ok");
    return fails != 0;
}
