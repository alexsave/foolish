// ad_phoenix.c - the bench-history adapter for M2 (bea9d1976, 2026-10-14,
// #286): c_base behind its Supabase facade. In production the HTTP routes are
// a Lambda Function URL behind CloudFront and the realtime socket is an API
// Gateway WebSocket (rt_apigw.c); under `cbase serve` the same routes and the
// same Phoenix protocol are served in process (rt_local.c). One seat a
// process, over the harness's own transport (bh_net.c).
//
// THE WIRE, as the web app of that commit spoke it (foolish/src/contexts/
// ServerContext.tsx, AnimationContext.tsx, AuthContext.tsx; supabase-js):
//   sign-up  POST /auth/v1/signup {email, password, data:{username}} (GoTrue
//            JSON) -> {access_token, user:{id}}. Every route takes the anon key
//            as the apikey header; BH_ANON_KEY holds it.
//   create   POST /functions/v1/create, no body -> the creator's envelope
//   meta     POST /functions/v1/meta, an ask (ask_encode) -> the asker's envelope
//   action   POST /functions/v1/action, table_request_encode([gid][awire],
//            intent = the version held) -> TableResponse (table_response_decode)
//   refusal  400 (500 for the server's own failure) with an AskRefusal body
//   refetch  GET /rest/v1/player_views?select=view&game_id=eq.<gid> ->
//            [{"view":"\\x<hex envelope>"}]
//   pushes   GET /realtime/v1/websocket?apikey=K&vsn=2.0.0: Phoenix arrays
//            [join_ref, ref, topic, event, payload] in text frames. The seat
//            joins "realtime:gu-<game>-<user>" (private, the token in the join
//            payload) and hears event "broadcast" with payload
//            {event:"animation_events", payload:{b: base64(cast)}}; a
//            heartbeat on topic "phoenix" every 25 s keeps the socket.
// HOSTED (-DBH_SB_HOSTED, build_client.sh adapter "sbphoenix"): M1 (6dca797e6,
// 2026-10-14), the last Supabase production code, on a Supabase stack. Its web
// speaks this same wire (M2's facade copied it); the browser adds what this
// build adds: X-Client-Info and Origin on every request, and the CORS
// preflight (BH_BROWSER, default 1) whenever its cache has expired: 7200 s on
// /functions/v1 (the functions' Access-Control-Max-Age), 5 s elsewhere. The
// refetch is the same GET: postgrest-js 2.106.2's maybeSingle() sends no
// object Accept header and takes the array.
// Every byte that is the game's goes through the commit's own kernel client
// (client_table, ask, awire, table_request_encode, table_response_decode,
// evwire_cast_header_get, anim_should_drop_stale), under build_client.sh's
// sha gate. JSON is read here because the facade speaks it (bh_json.h).
//
// THE GAME, as the web played it. The creator creates and joins its game's
// gu- channel. The joiner asks JOIN (the channel admits members only, so the
// join comes first), then joins the channel. Each seat asks START once its
// board shows two players and its channel join is answered: the web ignores
// START's answer and takes the deal from the cast, so the channel must be live
// first. A move is a legal move other than a wait, picked by the seat's stream.
//
// THE MATCHING RULE: ad_ws.c's. The ack is the action's answer: applied when
// its status is TABLE_STATUS_APPLIED, and its version is v_after. A receipt
// (bh_note_recv) is a board the seat now holds: a cast that passes the web's
// version gate (anim_should_drop_stale: newer than the board held) and opens,
// or a refetched player_views row. A cast that does not open refetches the row
// (counted as cast_refetch), as AnimationContext does. A move refused at a
// version newer than the board held refetches the row after 2 x ANIM_TIME_MS
// if no push has caught up by then (ServerContext reconcileAfter).
//
// COUNTING. A 200 answer that did not apply, and a 400, are REFUSALS
// (bh_note_ack applied 0; a 400's why and code are its AskRefusal's). A 5xx is
// a refusal and an "http" error, a failed connection an "http_io" error and a
// refusal with ASK_WHY_INTERNAL, so the move is always answered.
#include "bh.h"
#include "bh_json.h"
#include "bh_net.h"
#include "bh_rand.h"

#include "net/ws.h"
#include "util/b64.h"
#include "util/hex.h"

#include "anim_plan.h"
#include "ask.h"
#include "awire.h"
#include "client_table.h"
#include "evwire.h"
#include "legal.h"
#include "table.h"

#include <errno.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define BODY_MAX (1 << 20)
#define WSIN_MAX (1 << 18)
#define TOKEN_MAX 2048
#define TOPIC_MAX 160   // "gu-" + game id (up to 64) + "-" + user id (up to 63) + NUL fits
#define HEARTBEAT_MS 25000   // realtime-js 2.x's heartbeat interval
#define REJOIN_MS 1000       // a refused or closed channel joins again after this
#define RECONCILE_MS (2 * ANIM_TIME_MS)
#define PASSWORD "bh-pass-123456"
#ifdef BH_SB_HOSTED
// M1 (6dca797e6) on a Supabase stack: the browser's view of the same wire.
#define SB_CLIENT_INFO "supabase-js-web/2.106.2"   // the web's supabase-js (package-lock.json)
#define SB_ORIGIN "http://localhost:3000"
#define SB_FN_MAX_AGE_S 7200                      // functions/_shared/adapter/cors.ts
#define PRE_MAX 16
#endif

struct BhAd {
    int seat;
    BnTarget net, st;               // st: the stream's (bn_stream_target)
    const char *spath;              // the stream's path when the environment sets it, else NULL
    char extra[160];
    uint64_t *rng;
    BnConn *http, *ws;
    uint8_t *body;
    size_t body_len;
    uint8_t *wsin;
    size_t wsn;
    Tok *tk;
    const char *anon;
    char token[TOKEN_MAX], uid[64];
    ClientSlot slot;
    ClientTable c;
    uint8_t ident[4096];
    LegalMoves moves;
    char gid[ROSTER_GAME_ID_MAX + 1];
    char topic[TOPIC_MAX];        // "gu-<game>-<user>" while the seat holds a game, else ""
    int have, ready_sent;
    int joined;                   // the channel join was answered ok
    unsigned ref, join_ref;       // Phoenix refs: every message's, and the open join's
    int64_t hb_due, rejoin_due, reconcile_due;   // monotonic ms, -1 for none
    uint32_t reconcile_v;
    uint32_t can_v;
    int can_have, can;
    long rt_recv;                 // broadcast frames heard (BH_RT_COUNT=1 prints them at ad_free)
#ifdef BH_SB_HOSTED
    int browser;
    struct { char path[256]; int64_t at; } pre[PRE_MAX];
    int npre;
#endif
};

#ifdef BH_SB_HOSTED
const char *ad_name(void) { return "phoenix-supabase-hosted"; }
#else
const char *ad_name(void) { return "phoenix-supabase"; }
#endif

static int64_t mono_ms(void) { return bh_now_us() / 1000; }

// ---- HTTP: one kept-alive connection ----
// One request with HEADERS. The HTTP status, or 0 when the connection failed
// twice (counted as http_io). The answer is a->body.
static int send_req(BhAd *a, const char *method, const char *path, const char *headers, const void *body, size_t n) {
    a->body_len = 0;
    for (int attempt = 0; attempt < 2; attempt++) {
        if (!a->http) a->http = bn_open(&a->net);
        if (!a->http) { bh_note_err(a->seat, "connect", errno); return 0; }
        size_t got = 0;
        int close_after = 0;
        int st = bn_request(a->http, &a->net, method, path, headers, body, n, 120000, a->body, BODY_MAX, &got, &close_after);
        if (st < 0) { bn_close(a->http); a->http = NULL; continue; }
        if (close_after) { bn_close(a->http); a->http = NULL; }
        a->body_len = got;
        return st;
    }
    bh_note_err(a->seat, "http_io", 0);
    return 0;
}

#ifdef BH_SB_HOSTED
// The browser's CORS preflight (BH_BROWSER, default 1): supabase-js sends
// apikey, Authorization and X-Client-Info cross-origin, so the browser sends an
// OPTIONS first unless its cache holds the URL. The functions answer with
// Access-Control-Max-Age 7200 (cors.ts); a route without it is held 5 s
// (Chrome's default).
static void preflight(BhAd *a, const char *method, const char *path, int has_body) {
    if (!a->browser) return;
    int64_t now = mono_ms(), ttl = strncmp(path, "/functions/v1/", 14) == 0 ? SB_FN_MAX_AGE_S * 1000 : 5000;
    int slot = -1, oldest = 0;
    for (int i = 0; i < a->npre; i++) {
        if (strcmp(a->pre[i].path, path) == 0) { slot = i; break; }
        if (a->pre[i].at < a->pre[oldest].at) oldest = i;
    }
    if (slot >= 0 && now - a->pre[slot].at < ttl) return;
    if (slot < 0) slot = a->npre < PRE_MAX ? a->npre++ : oldest;
    char h[512];
    snprintf(h, sizeof h,
             "Origin: " SB_ORIGIN "\r\nAccess-Control-Request-Method: %s\r\n"
             "Access-Control-Request-Headers: apikey,authorization,%sx-client-info\r\nConnection: keep-alive\r\n",
             method, has_body ? "content-type," : "");
    int st = send_req(a, "OPTIONS", path, h, NULL, 0);
    if (st != 200 && st != 204) bh_note_err(a->seat, "preflight", st);
    snprintf(a->pre[slot].path, sizeof a->pre[slot].path, "%s", path);
    a->pre[slot].at = mono_ms();
}
#endif

// One request with the web's headers (and, hosted, the browser's preflight first).
static int call(BhAd *a, const char *method, const char *path, const char *ctype, const void *body, size_t n) {
    char headers[TOKEN_MAX + 512];
    int h = snprintf(headers, sizeof headers, "apikey: %s\r\nAuthorization: Bearer %s\r\n", a->anon,
                     a->token[0] ? a->token : a->anon);
#ifdef BH_SB_HOSTED
    preflight(a, method, path, ctype != NULL);
    h += snprintf(headers + h, sizeof headers - (size_t)h, "X-Client-Info: " SB_CLIENT_INFO "\r\n");
    if (a->browser) h += snprintf(headers + h, sizeof headers - (size_t)h, "Origin: " SB_ORIGIN "\r\n");
#endif
    if (ctype) h += snprintf(headers + h, sizeof headers - (size_t)h, "Content-Type: %s\r\n", ctype);
    snprintf(headers + h, sizeof headers - (size_t)h, "Connection: keep-alive\r\n");
    return send_req(a, method, path, headers, body, n);
}
static int post_octets(BhAd *a, const char *path, const uint8_t *body, int n) {
    return call(a, "POST", path, "application/octet-stream", body, (size_t)n);
}

// ---- the socket: Phoenix in text frames ----
static void ws_send(BhAd *a, int op, const void *p, size_t n) {
    if (!a->ws) return;
    uint8_t mask[4];
    uint32_t m = rng_u32(a->rng);
    memcpy(mask, &m, 4);
    uint8_t hdr[14];
    size_t hn = cb_ws_frame_header(hdr, true, op, n, mask);
    uint8_t *f = malloc(hn + n);
    if (!f) return;
    memcpy(f, hdr, hn);
    memcpy(f + hn, p, n);
    cb_ws_unmask(f + hn, n, mask);
    if (bn_write(a->ws, f, hn + n) != 0) bh_note_err(a->seat, "ws_send", errno);
    free(f);
}
// One vsn 2.0.0 message: [join_ref, ref, topic, event, payload]. Returns its ref.
static unsigned phx_send(BhAd *a, unsigned join_ref, const char *topic, const char *event, const char *payload) {
    char msg[TOKEN_MAX + 512], jr[16] = "null";
    unsigned ref = ++a->ref;
    if (join_ref) snprintf(jr, sizeof jr, "\"%u\"", join_ref);
    int n = snprintf(msg, sizeof msg, "[%s,\"%u\",\"%s\",\"%s\",%s]", jr, ref, topic, event, payload);
    if (n > 0 && (size_t)n < sizeof msg) ws_send(a, CB_WS_OP_TEXT, msg, (size_t)n);
    return ref;
}
static void channel_join(BhAd *a) {
    a->joined = 0;
    a->rejoin_due = -1;
    if (!a->ws || !a->topic[0]) return;
    char topic[TOPIC_MAX + 16], payload[TOKEN_MAX + 256];
    snprintf(topic, sizeof topic, "realtime:%s", a->topic);
    snprintf(payload, sizeof payload,
             "{\"config\":{\"broadcast\":{\"ack\":false,\"self\":false},\"presence\":{\"key\":\"\"},"
             "\"postgres_changes\":[],\"private\":true},\"access_token\":\"%s\"}", a->token);
    a->join_ref = a->ref + 1;
    phx_send(a, a->join_ref, topic, "phx_join", payload);
}
static void channel_leave(BhAd *a) {
    if (a->ws && a->topic[0] && a->join_ref) {
        char topic[TOPIC_MAX + 16];
        snprintf(topic, sizeof topic, "realtime:%s", a->topic);
        phx_send(a, a->join_ref, topic, "phx_leave", "{}");
    }
    a->topic[0] = 0;
    a->joined = 0;
    a->join_ref = 0;
    a->rejoin_due = -1;
}
static int stream_open(BhAd *a) {
    char path[512];
    // Production's CloudFront rewrote /realtime/v1/websocket to the API Gateway stage
    // (/prod); a box that goes to API Gateway direct names the stage in BH_STREAM_PATH.
    const char *base = a->spath ? a->spath : "/realtime/v1/websocket";
    snprintf(path, sizeof path, "%s%sapikey=%s&vsn=2.0.0", base, strchr(base, '?') ? "&" : "?", a->anon);
    a->ws = bn_ws_open(&a->st, path, NULL);
    a->wsn = 0;
    if (!a->ws) { bh_note_err(a->seat, "stream_open", 0); return -1; }
    a->hb_due = mono_ms() + HEARTBEAT_MS;
    channel_join(a);   // a game held across a reconnect joins its channel again
    return 0;
}

// ---- the table ----
static int adopt_env(BhAd *a, const uint8_t *p, int n) {
    client_init(&a->c, &a->slot);
    if (client_adopt_envelope(&a->c, p, n) < 0) { bh_note_err(a->seat, "envelope", n); return 0; }
    a->have = 1;
    return 1;
}

// GET the seat's player_views row of the game and take it whole, as the web's
// loadFromCache does. A receipt when it lands.
static void refetch(BhAd *a) {
    if (!a->gid[0]) return;
    char path[256];
    snprintf(path, sizeof path, "/rest/v1/player_views?select=view&game_id=eq.%s", a->gid);
    int st = call(a, "GET", path, NULL, NULL, 0);
    if (st != 200) { if (st) bh_note_err(a->seat, "http", st); return; }
    const char *js = (const char *)a->body;
    int nt = jparse(js, (int)a->body_len, a->tk);
    int v = nt > 0 ? jkey(js, a->tk, jat(a->tk, 0, 0), "view") : -1;
    if (v < 0 || a->tk[v].t != 's') { bh_note_err(a->seat, "envelope", -1); return; }
    // The JSON text is "\\x<hex>": cb_hex_decode takes the one backslash.
    const char *h = js + a->tk[v].s;
    size_t hl = (size_t)(a->tk[v].e - a->tk[v].s);
    if (hl >= 2 && h[0] == '\\' && h[1] == '\\') { h++; hl--; }
    static uint8_t env[BODY_MAX / 2];
    int n = cb_hex_decode(h, hl, env, sizeof env);
    if (n <= 0) { bh_note_err(a->seat, "envelope", -2); return; }
    if (adopt_env(a, env, n)) bh_note_recv(a->seat, a->c.view.version);
}

// A cast off the channel: the web's version gate, then the kernel's open.
static void on_cast(BhAd *a, const uint8_t *p, int n) {
    uint32_t v = 0;
    if (evwire_cast_header_get(p, n, &v) < 0) { bh_note_err(a->seat, "cast_refetch", -1); refetch(a); return; }
    if (anim_should_drop_stale(a->have, (int)a->c.view.version, 1, (int)v)) return;
    if (!a->have) { refetch(a); return; }   // no identity to open it with: the row carries one
    int il = client_identity(&a->c, a->ident, sizeof a->ident);
    if (il < 0) il = 0;
    int cor = client_cast_open(&a->c, p, n, a->ident, il);
    if (cor < 0) { bh_note_err(a->seat, "cast_refetch", cor); refetch(a); return; }
    while (client_push_next(&a->c) == 1) {}
    if (client_push_final(&a->c) < 0) { bh_note_err(a->seat, "cast_refetch", -2); refetch(a); return; }
    bh_note_recv(a->seat, a->c.view.version);
}

// One Phoenix message (a text frame).
static void on_frame(BhAd *a, const char *js, int len) {
    int nt = jparse(js, len, a->tk);
    if (nt <= 0 || a->tk[0].t != 'a' || jlen(a->tk, 0) != 5) { bh_note_err(a->seat, "phx_frame", len); return; }
    char topic[TOPIC_MAX + 16], event[32];
    if (!jstr(js, a->tk, jat(a->tk, 0, 2), topic, sizeof topic) || !jstr(js, a->tk, jat(a->tk, 0, 3), event, sizeof event)) {
        bh_note_err(a->seat, "phx_frame", len);
        return;
    }
    int payload = jat(a->tk, 0, 4);
    const char *bare = strncmp(topic, "realtime:", 9) == 0 ? topic + 9 : topic;
    if (!a->topic[0] || strcmp(bare, a->topic) != 0) return;   // the heartbeat's reply, an old game's channel
    if (strcmp(event, "phx_reply") == 0) {
        char ref[16] = "", status[16] = "";
        jstr(js, a->tk, jat(a->tk, 0, 1), ref, sizeof ref);
        if ((unsigned)strtoul(ref, NULL, 10) != a->join_ref) return;
        jstr(js, a->tk, jkey(js, a->tk, payload, "status"), status, sizeof status);
        if (strcmp(status, "ok") == 0) a->joined = 1;
        else { bh_note_err(a->seat, "phx_join", 0); a->rejoin_due = mono_ms() + REJOIN_MS; }
    } else if (strcmp(event, "phx_close") == 0 || strcmp(event, "phx_error") == 0) {
        bh_note_err(a->seat, "phx_join", 1);
        a->joined = 0;
        a->rejoin_due = mono_ms() + REJOIN_MS;
    } else if (strcmp(event, "broadcast") == 0) {
        char ev[32] = "";
        jstr(js, a->tk, jkey(js, a->tk, payload, "event"), ev, sizeof ev);
        if (strcmp(ev, "animation_events") != 0) return;
        a->rt_recv++;
        int b = jkey(js, a->tk, jkey(js, a->tk, payload, "payload"), "b");
        if (b < 0 || a->tk[b].t != 's') { bh_note_err(a->seat, "phx_frame", -1); return; }
        static uint8_t cast[WSIN_MAX];
        int n = cb_b64_decode(js + a->tk[b].s, (size_t)(a->tk[b].e - a->tk[b].s), cast, sizeof cast);
        if (n <= 0) { bh_note_err(a->seat, "phx_frame", -2); return; }
        on_cast(a, cast, n);
    }
}

// Every whole frame in the seat's input, in order.
static void ws_frames(BhAd *a) {
    size_t off = 0;
    for (;;) {
        cb_ws_frame f;
        int n = cb_ws_frame_parse(a->wsin + off, a->wsn - off, WSIN_MAX, &f);
        if (n < 0) { bh_note_err(a->seat, "ws_frame", n); a->wsn = 0; return; }
        if (n == 0) break;
        const uint8_t *pl = a->wsin + off + f.header_len;
        if (f.opcode == CB_WS_OP_PING) ws_send(a, CB_WS_OP_PONG, pl, (size_t)f.len);
        else if (f.opcode == CB_WS_OP_TEXT) on_frame(a, (const char *)pl, (int)f.len);
        off += (size_t)n;
    }
    memmove(a->wsin, a->wsin + off, a->wsn - off);
    a->wsn -= off;
}

static void stream_read(BhAd *a) {
    ssize_t r = bn_read(a->ws, a->wsin + a->wsn, WSIN_MAX - a->wsn);
    if (r <= 0) {
        if (r < 0 && (errno == EINTR || errno == EAGAIN)) return;
        bh_note_err(a->seat, "stream_closed", r < 0 ? errno : 0);
        bn_close(a->ws);
        a->ws = NULL;
        stream_open(a);
        return;
    }
    a->wsn += (size_t)r;
    ws_frames(a);
}

// An ask to /functions/v1/meta. The HTTP status; the answer is a->body.
static int ask(BhAd *a, int kind) {
    TableAsk q;
    memset(&q, 0, sizeof q);
    q.kind = (uint8_t)kind;
    q.gid_len = (uint8_t)strlen(a->gid);
    memcpy(q.gid, a->gid, q.gid_len);
    uint8_t body[ASK_BYTES_MAX];
    int n = ask_encode(&q, body, sizeof body);
    if (n <= 0) { bh_note_err(a->seat, "ask", n); return 0; }
    int st = post_octets(a, "/functions/v1/meta", body, n);
    if (st != 200) bh_note_err(a->seat, "ask", kind * 1000 + st);
    return st;
}

// A legal move other than a wait, as the kernel's wire (ad_ws.c's legal_wire).
static int legal_wire(BhAd *a, uint8_t *wire, int cap, int pick) {
    if (!a->have) return 0;
    int seat = a->c.view.my_seat;
    if (seat < 0 || a->c.view.status != GAME_STATUS_PLAYING) return 0;
    calculate_legal_moves(a->c.g, seat, &a->moves);
    if (!a->moves.n) return 0;
    int start = pick ? (int)(rng_u32(a->rng) % (uint32_t)a->moves.n) : 0;
    for (int k = 0; k < a->moves.n; k++) {
        const LegalMove *m = &a->moves.moves[(start + k) % a->moves.n];
        if (m->type == MOVE_WAIT) continue;
        AwireAction w;
        memset(&w, 0, sizeof w);
        w.kind = m->type;
        w.n = m->n_cards;
        for (int i = 0; i < m->n_cards; i++) { w.cards[i] = m->cards[i]; w.attacks[i] = m->attack_cards[i]; }
        int n = awire_encode(&w, wire, cap);
        if (n > 0 && client_validate(&a->c, &a->c.view, wire, n) == 0) return n;
    }
    return 0;
}

// ---- the adapter ----
BhAd *ad_new(const BhNet *net, int seat, uint64_t *rng) {
    const char *anon = getenv("BH_ANON_KEY");
    if (!anon || !*anon || strlen(anon) > 256) { fprintf(stderr, "ad_phoenix: set BH_ANON_KEY to the server's anon key\n"); return NULL; }
    BhAd *a = calloc(1, sizeof *a);
    if (!a) return NULL;
    a->seat = seat;
    a->net.host = net->host;
    a->net.port = net->port;
    a->net.tls = net->tls;
    a->net.ca_file = net->ca_file;
    a->net.seat = seat;
    a->net.extra = "";
    if (net->origin_secret && net->origin_secret[0]) {
        snprintf(a->extra, sizeof a->extra, "X-Cbase-Origin: %s\r\n", net->origin_secret);
        a->net.extra = a->extra;
    }
    a->spath = bn_stream_target(&a->net, &a->st);
    a->rng = rng;
    a->anon = anon;
    a->hb_due = a->rejoin_due = a->reconcile_due = -1;
#ifdef BH_SB_HOSTED
    const char *br = getenv("BH_BROWSER");
    a->browser = !(br && br[0] == '0');
#endif
    a->body = malloc(BODY_MAX);
    a->wsin = malloc(WSIN_MAX);
    a->tk = malloc(sizeof(Tok) * TOK_MAX);
    if (!a->body || !a->wsin || !a->tk) { free(a->body); free(a->wsin); free(a->tk); free(a); return NULL; }
    return a;
}

int ad_sign_up(BhAd *a, const char *name) {
    char body[512];
    int n = snprintf(body, sizeof body, "{\"email\":\"%s@bench.invalid\",\"password\":\"%s\",\"data\":{\"username\":\"%s\"}}",
                     name, PASSWORD, name);
    // A burst of sign-ups can overflow a small listen backlog: a sign-up that did not connect tries again.
    int st = 0;
    for (int tries = 0; tries < 5 && st == 0; tries++) {
        if (tries) poll(NULL, 0, 200 * tries);
        st = call(a, "POST", "/auth/v1/signup", "application/json", body, (size_t)n);
    }
    const char *js = (const char *)a->body;
    int nt = st == 200 ? jparse(js, (int)a->body_len, a->tk) : -1;
    if (nt <= 0 || !jstr(js, a->tk, jkey(js, a->tk, 0, "access_token"), a->token, sizeof a->token) ||
        !jstr(js, a->tk, jkey(js, a->tk, jkey(js, a->tk, 0, "user"), "id"), a->uid, sizeof a->uid)) {
        a->token[0] = 0;
        bh_note_err(a->seat, "sign_up", st);
        return -1;
    }
    return stream_open(a);
}

static void reset_game(BhAd *a) {
    channel_leave(a);
    a->have = a->ready_sent = 0;
    a->can_have = 0;
    a->reconcile_due = -1;
}
static void hold_game(BhAd *a) {
    snprintf(a->topic, sizeof a->topic, "gu-%s-%s", a->gid, a->uid);
    channel_join(a);
}

int ad_create(BhAd *a, char *gid, int cap) {
    reset_game(a);
    a->gid[0] = 0;
    int st = call(a, "POST", "/functions/v1/create", NULL, NULL, 0);
    if (st != 200) { bh_note_err(a->seat, "create", st); return -1; }
    if (!adopt_env(a, a->body, (int)a->body_len)) return -1;
    snprintf(a->gid, sizeof a->gid, "%.*s", (int)a->c.gid_len, a->c.gid);
    if (!a->gid[0]) { bh_note_err(a->seat, "create", -1); return -1; }
    hold_game(a);
    snprintf(gid, (size_t)cap, "%s", a->gid);
    return 0;
}

int ad_join(BhAd *a, const char *gid) {
    reset_game(a);
    snprintf(a->gid, sizeof a->gid, "%s", gid);
    if (ask(a, ASK_JOIN) != 200) return -1;
    if (adopt_env(a, a->body, (int)a->body_len)) bh_note_recv(a->seat, a->c.view.version);
    hold_game(a);
    return 0;
}

static int64_t sooner(int64_t t, int64_t u) { return t < 0 ? u : u < 0 ? t : t < u ? t : u; }

void ad_poll(BhAd *a, int timeout_ms, int *status, uint32_t *version, int *can_move) {
    int64_t now = mono_ms(), due = sooner(sooner(a->hb_due, a->rejoin_due), a->reconcile_due);
    int to = timeout_ms;
    if (due >= 0 && due - now < to) to = (int)(due > now ? due - now : 0);
    if (a->ws) {
        // TLS may hold decrypted bytes that poll() cannot see.
        struct pollfd p = { bn_fd(a->ws), POLLIN, 0 };
        if (bn_pending(a->ws) > 0 || poll(&p, 1, to) > 0) stream_read(a);
    } else {
        if (to > 0) poll(NULL, 0, to);
        stream_open(a);
    }
    now = mono_ms();
    if (a->ws && a->hb_due >= 0 && now >= a->hb_due) {
        phx_send(a, 0, "phoenix", "heartbeat", "{}");
        a->hb_due = now + HEARTBEAT_MS;
    }
    if (a->rejoin_due >= 0 && now >= a->rejoin_due) channel_join(a);
    if (a->reconcile_due >= 0 && now >= a->reconcile_due) {
        a->reconcile_due = -1;
        if (!a->have || a->c.view.version < a->reconcile_v) refetch(a);
    }
    // The lobby: every seat readies a full table once its channel is live (the
    // web takes the deal from the cast, not from START's answer).
    if (a->have && a->joined && a->c.view.status != GAME_STATUS_PLAYING && a->c.view.status != GAME_STATUS_GAME_OVER &&
        !a->ready_sent && a->c.view.num_players >= 2) {
        a->ready_sent = 1;
        ask(a, ASK_START);
    }
    *version = a->have ? a->c.view.version : 0;
    if (!a->have) *status = BH_ST_NONE;
    else if (a->c.view.status == GAME_STATUS_GAME_OVER) *status = BH_ST_OVER;
    else if (a->c.view.status == GAME_STATUS_PLAYING) *status = BH_ST_PLAY;
    else *status = BH_ST_LOBBY;
    if (*status != BH_ST_PLAY) { *can_move = 0; return; }
    if (!a->can_have || a->can_v != *version) {
        uint8_t w[64];
        a->can = legal_wire(a, w, sizeof w, 0) > 0;
        a->can_v = *version;
        a->can_have = 1;
    }
    *can_move = a->can;
}

// The action's answer, as the core counts it (see COUNTING above).
static void read_answer(BhAd *a, int st, uint32_t held) {
    if (st == 200) {
        TableResponse r;
        if (table_response_decode(a->body, (int)a->body_len, &r) != 0) {
            bh_note_err(a->seat, "envelope", (int)a->body_len);
            bh_note_ack(a->seat, 0, ASK_WHY_INTERNAL, 0, 0, 0);
            return;
        }
        int applied = r.status == TABLE_STATUS_APPLIED;
        bh_note_ack(a->seat, applied, 0, r.status, r.reject_code, r.version);
        if (!applied && r.version > held) {   // ServerContext reconcileAfter
            a->reconcile_v = r.version;
            a->reconcile_due = mono_ms() + RECONCILE_MS;
        }
        return;
    }
    if (st >= 500) bh_note_err(a->seat, "http", st);
    AskRefusal f;
    if (st && ask_refusal_decode(a->body, (int)a->body_len, &f) == ASK_OK) bh_note_ack(a->seat, 0, f.why, 0, f.code, 0);
    else bh_note_ack(a->seat, 0, ASK_WHY_INTERNAL, 0, st, 0);
}

int ad_move(BhAd *a) {
    uint8_t w[64];
    int n = legal_wire(a, w, sizeof w, 1);
    if (n <= 0) return 0;
    uint8_t req[ROSTER_GAME_ID_MAX + 128];
    int gl = (int)strlen(a->gid);
    memcpy(req, a->gid, (size_t)gl);
    memcpy(req + gl, w, (size_t)n);
    uint32_t held = a->c.view.version;
    int rl = table_request_encode(req, sizeof req, gl, n, true, held);
    if (rl <= 0) return -1;
    read_answer(a, post_octets(a, "/functions/v1/action", req, rl), held);
    return 1;
}

void ad_leave(BhAd *a) {
    reset_game(a);
    a->gid[0] = 0;   // a late push of the old game is no longer this seat's
}

void ad_free(BhAd *a) {
    const char *rc = getenv("BH_RT_COUNT");
    if (rc && rc[0] == '1') fprintf(stderr, "bh_rt seat %d recv %ld\n", a->seat, a->rt_recv);
    bn_close(a->http);
    bn_close(a->ws);
    free(a->body);
    free(a->wsin);
    free(a->tk);
    free(a);
}
