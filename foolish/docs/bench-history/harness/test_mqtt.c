// test_mqtt.c - unit test of ad_mqtt.c (M3): MQTT packets in WebSocket frames,
// as AWS IoT Core and M3's `cbase serve` may cut them, reach M3's own netclient
// whole, and the matching rule holds on the far side (a cast is a receipt at
// its version; a stale or skipped one is not). The packets are written by M3's
// own MQTT writers (shared/c/mqtt) around M3's own netwire frames and casts
// (test_table.h), as rt_local.c and rt_iot.c send them.
//   BH_WORK=<scratch dir> scripts/test_adapters.sh
#include "ad_mqtt.c"
#include "test_table.h"

#include "../../../../shared/c/mqtt/mqtt.h"

static int fails;
#define CHECK(c) do { if (!(c)) { fprintf(stderr, "FAIL %s:%d %s\n", __FILE__, __LINE__, #c); fails++; } } while (0)

static int n_recv, n_err;
static uint32_t last_recv;
void bh_note_recv(int seat, uint32_t version) { (void)seat; n_recv++; last_recv = version; }
void bh_note_ack(int seat, int applied, int why, int status, int code, uint32_t v) { (void)seat; (void)applied; (void)why; (void)status; (void)code; (void)v; }
void bh_note_err(int seat, const char *kind, int code) { (void)seat; n_err++; fprintf(stderr, "error %s %d\n", kind, code); }
void bh_note_conn(int seat, int64_t a, int64_t b, int64_t c, int tls) { (void)seat; (void)a; (void)b; (void)c; (void)tls; }
int64_t bh_now_us(void) { return 1000000; }

// One server frame (unmasked, binary) holding P[0..N), appended to the seat's input.
static void put_frame(BhAd *a, const uint8_t *p, int n) {
    uint8_t hdr[14];
    size_t hn = cb_ws_frame_header(hdr, true, CB_WS_OP_BIN, (uint64_t)n, NULL);
    memcpy(a->wsin + a->wsn, hdr, hn);
    memcpy(a->wsin + a->wsn + hn, p, (size_t)n);
    a->wsn += hn + (size_t)n;
}

// A PUBLISH of seat B's cast at VERSION on its game topic, into OUT: its length.
static int publish_cast(const uint8_t *cast, int cast_len, uint32_t version, uint8_t *out, int cap) {
    static uint8_t frame[1 << 15];
    NwFrame f;
    memset(&f, 0, sizeof f);
    f.kind = NW_WS_CAST;
    f.gid_len = (uint8_t)strlen(TT_GID);
    memcpy(f.gid, TT_GID, f.gid_len);
    f.version = version;
    f.blob.p = cast;
    f.blob.len = (uint32_t)cast_len;
    int fl = nw_frame_encode(&f, frame, sizeof frame);
    const char *topic = "u/" TT_ID_B "/c/" TT_GID;
    return fl > 0 ? mqtt_write_publish(out, cap, topic, (int)strlen(topic), frame, fl) : -1;
}

// The next packet the client has for the broker, or 0 for none.
static int next_out(uint8_t *first, int *len) {
    const NcOut *o = nc_stream_next(cb_now_ms());
    if (!o) return 0;
    *first = o->bytes[0];
    if (len) *len = o->len;
    return 1;
}

int main(void) {
    uint64_t rng = bh_seat_state(BH_SEED, 1);
    BhNet net = { .port = 1 };
    BhAd *a = ad_new(&net, 1, &rng);
    CHECK(a != NULL);

    // Seat B, signed in (the /v1 session answer, as the server writes it), holding the dealt board.
    NwSession s;
    memset(&s, 0, sizeof s);
    s.access_len = 11;
    memcpy(s.access, "test.tok.en", 11);
    s.refresh_len = 1;
    s.refresh[0] = 'r';
    s.expires_at_ms = (uint64_t)cb_now_ms() + 3600000;
    s.user_id_len = (uint8_t)strlen(TT_ID_B);
    memcpy(s.user_id, TT_ID_B, s.user_id_len);
    s.username_len = 1;
    s.username[0] = 'B';
    uint8_t sb[4096];
    int sl = nw_session_encode(&s, sb, sizeof sb);
    CHECK(sl > 0 && nc_session_read(200, sb, sl) == NW_OK);
    static TestTable tt;
    static uint8_t env[1 << 15], cast[11][1 << 15];
    int cl[11] = { 0 };
    CHECK(tt_deal(&tt) == 0);
    int el = tt_envelope_b(&tt, env, sizeof env);
    CHECK(el > 0 && adopt_env(a, env, el) && a->c.view.version == 3);
    for (uint32_t v = 4; v <= 10; v++) {
        CHECK(tt_move(&tt) == 0 && tt.version == v);
        cl[v] = tt_cast_b(&tt, cast[v], sizeof cast[v]);
        CHECK(cl[v] > 0);
    }
    snprintf(a->gid, sizeof a->gid, "%s", TT_GID);
    CHECK(nc_stream_sub(NW_SUB_GAME, TT_GID, (int)strlen(TT_GID)) == NW_OK);

    // The socket opens: the CONNECT goes out.
    nc_stream_opened(cb_now_ms());
    uint8_t first = 0;
    CHECK(next_out(&first, NULL) && first == 0x10);
    while (next_out(&first, NULL)) {}

    // A CONNACK cut over two WebSocket messages: nothing is live after the first half.
    uint8_t pk[1 << 16];
    int n = mqtt_write_connack(pk, sizeof pk, 0, MQTT_RC_ACCEPTED);
    CHECK(n == 4);
    put_frame(a, pk, 2);
    ws_frames(a);
    CHECK(!next_out(&first, NULL));
    put_frame(a, pk + 2, n - 2);
    ws_frames(a);
    int sub_len = 0;
    CHECK(next_out(&first, &sub_len) && first == 0x82);   // live: the SUBSCRIBE of the game goes out

    // The SUBACK and the cast at version 4 in ONE WebSocket message: a receipt at 4.
    // (The SUBSCRIBE's packet id is 1: the client's first.)
    uint8_t ok = 0;
    n = mqtt_write_suback(pk, sizeof pk, 1, &ok, 1);
    int m = publish_cast(cast[4], cl[4], 4, pk + n, (int)sizeof pk - n);
    CHECK(n > 0 && m > 0);
    n_recv = n_err = 0;
    put_frame(a, pk, n + m);
    ws_frames(a);
    CHECK(n_recv == 1 && last_recv == 4 && n_err == 0);

    // The cast at version 5 cut over THREE messages: one receipt at 5, after the last part only.
    n = publish_cast(cast[5], cl[5], 5, pk, sizeof pk);
    CHECK(n > 10);
    n_recv = 0;
    put_frame(a, pk, 3);
    put_frame(a, pk + 3, n / 2 - 3);
    ws_frames(a);
    CHECK(n_recv == 0);
    put_frame(a, pk + n / 2, n - n / 2);
    ws_frames(a);
    CHECK(n_recv == 1 && last_recv == 5);

    // Two casts (6 and 7) in one message: two receipts, in order.
    n = publish_cast(cast[6], cl[6], 6, pk, sizeof pk);
    m = publish_cast(cast[7], cl[7], 7, pk + n, (int)sizeof pk - n);
    n_recv = 0;
    put_frame(a, pk, n + m);
    ws_frames(a);
    CHECK(n_recv == 2 && last_recv == 7 && a->c.view.version == 7);

    // The cast at 8 in one WebSocket frame that arrives in two reads: one receipt, after the second.
    n = publish_cast(cast[8], cl[8], 8, pk, sizeof pk);
    size_t before = a->wsn;
    put_frame(a, pk, n);
    size_t whole = a->wsn - before;
    static uint8_t rest[1 << 16];
    memcpy(rest, a->wsin + before + whole / 2, whole - whole / 2);
    a->wsn = before + whole / 2;
    n_recv = 0;
    ws_frames(a);
    CHECK(n_recv == 0);
    memcpy(a->wsin + a->wsn, rest, whole - whole / 2);
    a->wsn += whole - whole / 2;
    ws_frames(a);
    CHECK(n_recv == 1 && last_recv == 8);

    // The cast at 8 again is stale, and the one at 10 skips 9: neither is a receipt (10 refetches the game).
    n = publish_cast(cast[8], cl[8], 8, pk, sizeof pk);
    m = publish_cast(cast[10], cl[10], 10, pk + n, (int)sizeof pk - n);
    n_recv = 0;
    put_frame(a, pk, n + m);
    ws_frames(a);
    CHECK(n_recv == 0 && a->c.view.version == 8 && n_err == 0);

    ad_free(a);
    puts(fails ? "test_mqtt: FAILED" : "test_mqtt: ok");
    return fails != 0;
}
