// bh_sb.h - the transport that every Supabase-era adapter shares (M-5 to M1):
// one kept-alive HTTP connection with supabase-js's headers, the browser's CORS
// preflight, GoTrue sign-up, and one Realtime socket in either Phoenix
// serializer (vsn 1.0.0: JSON objects; vsn 2.0.0: JSON arrays).
//
// THE HEADERS, as supabase-js sent them from a browser: apikey (the anon key),
// Authorization: Bearer <the user's token, else the anon key>, X-Client-Info,
// and Content-Type when there is a body.
//
// BROWSER MODE (BH_BROWSER, default 1: the web client is the spec). A browser
// sends a request with these headers cross-origin, so it sends a CORS preflight
// (OPTIONS) first, unless its preflight cache still holds the URL. Without an
// Access-Control-Max-Age the cache holds an entry for 5 s (Chrome's default);
// an era whose functions send Max-Age sets sb->max_age_s. The cache is per
// URL, with the query. BH_BROWSER=0 sends no preflight.
//
// REALTIME COUNTS. sb->rt_recv counts every broadcast frame the socket gave this
// seat; the adapter prints it at ad_free when BH_RT_COUNT=1 (the probe).
//
// Every random draw (the WebSocket mask) goes through bh_rand.h.
#ifndef BH_SB_H
#define BH_SB_H

#include "bh.h"
#include "bh_json.h"
#include "bh_net.h"
#include "bh_rand.h"

#include <errno.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SB_TOKEN_MAX 2048
#define SB_TOPIC_MAX 160
#define SB_PREFLIGHT_MAX 32
#define SB_HEARTBEAT_MS 25000   // realtime-js 2.x
#define SB_PASSWORD "bh-pass-123456"
#define SB_ORIGIN "http://localhost:3000"

typedef struct {
    char path[256];
    int64_t at_ms;
} SbPre;

typedef struct {
    int seat;
    uint64_t *rng;
    BnTarget net;
    BnConn *http, *ws;
    uint8_t *body;
    size_t body_len, body_cap;
    uint8_t *wsin;
    size_t wsn, wsin_cap;
    Tok *tk;
    const char *anon;
    const char *client_info;   // the X-Client-Info value of the era's supabase-js
    char token[SB_TOKEN_MAX], uid[64];
    int browser, max_age_s;
    int fn_max_age_s;          // the Access-Control-Max-Age of /functions/v1 (cors.ts), 0: max_age_s
    SbPre pre[SB_PREFLIGHT_MAX];
    int npre;
    int vsn2;                  // 1: Phoenix vsn 2.0.0 arrays; 0: vsn 1.0.0 objects
    unsigned ref;
    int64_t hb_due;
    long rt_recv, rt_sent_client;   // broadcast frames in; frames this seat sent (joins, heartbeats)
} Sb;

static inline int64_t sb_ms(void) { return bh_now_us() / 1000; }

static inline int sb_init(Sb *s, const BhNet *net, int seat, uint64_t *rng, size_t body_cap, size_t wsin_cap) {
    memset(s, 0, sizeof *s);
    const char *anon = getenv("BH_ANON_KEY");
    if (!anon || !*anon || strlen(anon) > 1024) { fprintf(stderr, "bh_sb: set BH_ANON_KEY to the stack's anon key\n"); return -1; }
    const char *br = getenv("BH_BROWSER");
    s->browser = !(br && br[0] == '0');
    s->anon = anon;
    s->seat = seat;
    s->rng = rng;
    s->net.host = net->host;
    s->net.port = net->port;
    s->net.tls = net->tls;
    s->net.ca_file = net->ca_file;
    s->net.seat = seat;
    s->net.extra = "";
    s->body_cap = body_cap;
    s->wsin_cap = wsin_cap;
    s->body = malloc(body_cap + 1);
    s->wsin = malloc(wsin_cap);
    s->tk = malloc(sizeof(Tok) * TOK_MAX);
    s->hb_due = -1;
    if (!s->body || !s->wsin || !s->tk) return -1;
    return 0;
}

static inline void sb_free(Sb *s) {
    bn_close(s->http);
    bn_close(s->ws);
    free(s->body);
    free(s->wsin);
    free(s->tk);
}

// One request on the kept-alive connection. The HTTP status, or 0 when the
// connection failed twice (counted as http_io). The answer is s->body (NUL ended).
static inline int sb_raw(Sb *s, const char *method, const char *path, const char *headers, const void *body, size_t n) {
    s->body_len = 0;
    for (int attempt = 0; attempt < 2; attempt++) {
        if (!s->http) s->http = bn_open(&s->net);
        if (!s->http) { bh_note_err(s->seat, "connect", errno); return 0; }
        size_t got = 0;
        int close_after = 0;
        int st = bn_request(s->http, &s->net, method, path, headers, body, n, 120000, s->body, s->body_cap, &got, &close_after);
        if (st < 0) { bn_close(s->http); s->http = NULL; continue; }
        if (close_after) { bn_close(s->http); s->http = NULL; }
        s->body_len = got;
        s->body[got] = 0;
        return st;
    }
    bh_note_err(s->seat, "http_io", 0);
    return 0;
}

// The browser's preflight for PATH, when its cache entry has expired.
static inline void sb_preflight(Sb *s, const char *method, const char *path, int has_body) {
    if (!s->browser) return;
    int age = s->max_age_s > 0 ? s->max_age_s : 5;
    if (s->fn_max_age_s > 0 && strncmp(path, "/functions/v1/", 14) == 0) age = s->fn_max_age_s;
    int64_t now = sb_ms(), ttl = (int64_t)age * 1000;
    int slot = -1, oldest = 0;
    for (int i = 0; i < s->npre; i++) {
        if (strcmp(s->pre[i].path, path) == 0) { slot = i; break; }
        if (s->pre[i].at_ms < s->pre[oldest].at_ms) oldest = i;
    }
    if (slot >= 0 && now - s->pre[slot].at_ms < ttl) return;
    if (slot < 0) slot = s->npre < SB_PREFLIGHT_MAX ? s->npre++ : oldest;
    char h[512];
    snprintf(h, sizeof h,
             "Origin: %s\r\nAccess-Control-Request-Method: %s\r\n"
             "Access-Control-Request-Headers: apikey,authorization,%sx-client-info\r\nConnection: keep-alive\r\n",
             SB_ORIGIN, method, has_body ? "content-type," : "");
    int st = sb_raw(s, "OPTIONS", path, h, NULL, 0);
    if (st != 200 && st != 204) bh_note_err(s->seat, "preflight", st);
    snprintf(s->pre[slot].path, sizeof s->pre[slot].path, "%s", path);
    s->pre[slot].at_ms = sb_ms();
}

// A supabase-js request: the preflight (browser mode), then the request.
static inline int sb_call(Sb *s, const char *method, const char *path, const char *ctype, const void *body, size_t n,
                          const char *more) {
    sb_preflight(s, method, path, ctype != NULL);
    char h[SB_TOKEN_MAX + 1024];
    int k = snprintf(h, sizeof h, "apikey: %s\r\nAuthorization: Bearer %s\r\nX-Client-Info: %s\r\n", s->anon,
                     s->token[0] ? s->token : s->anon, s->client_info ? s->client_info : "supabase-js-web/2");
    if (s->browser) k += snprintf(h + k, sizeof h - (size_t)k, "Origin: %s\r\n", SB_ORIGIN);
    if (ctype) k += snprintf(h + k, sizeof h - (size_t)k, "Content-Type: %s\r\n", ctype);
    if (more) k += snprintf(h + k, sizeof h - (size_t)k, "%s", more);
    snprintf(h + k, sizeof h - (size_t)k, "Connection: keep-alive\r\n");
    return sb_raw(s, method, path, h, body, n);
}

// GoTrue sign-up: {email, password, data:{username}} -> access_token, user.id.
static inline int sb_sign_up(Sb *s, const char *email, const char *username) {
    char body[512];
    int n = snprintf(body, sizeof body, "{\"email\":\"%s\",\"password\":\"%s\",\"data\":{\"username\":\"%s\"}}", email,
                     SB_PASSWORD, username);
    int st = 0;
    for (int tries = 0; tries < 5 && st == 0; tries++) {
        if (tries) poll(NULL, 0, 200 * tries);
        st = sb_call(s, "POST", "/auth/v1/signup", "application/json;charset=UTF-8", body, (size_t)n, NULL);
    }
    const char *js = (const char *)s->body;
    int nt = st == 200 ? jparse(js, (int)s->body_len, s->tk) : -1;
    if (nt <= 0 || !jstr(js, s->tk, jkey(js, s->tk, 0, "access_token"), s->token, sizeof s->token) ||
        !jstr(js, s->tk, jkey(js, s->tk, jkey(js, s->tk, 0, "user"), "id"), s->uid, sizeof s->uid)) {
        s->token[0] = 0;
        bh_note_err(s->seat, "sign_up", st);
        return -1;
    }
    return 0;
}

// Standard base64 (with or without padding) into OUT: its length, or -1.
static inline int sb_b64_decode(const char *in, int n, uint8_t *out, int cap) {
    uint32_t acc = 0;
    int bits = 0, k = 0;
    for (int i = 0; i < n; i++) {
        int c = (unsigned char)in[i], v;
        if (c >= 'A' && c <= 'Z') v = c - 'A';
        else if (c >= 'a' && c <= 'z') v = c - 'a' + 26;
        else if (c >= '0' && c <= '9') v = c - '0' + 52;
        else if (c == '+') v = 62;
        else if (c == '/') v = 63;
        else if (c == '=') break;
        else return -1;
        acc = acc << 6 | (uint32_t)v;
        bits += 6;
        if (bits >= 8) {
            bits -= 8;
            if (k >= cap) return -1;
            out[k++] = (uint8_t)(acc >> bits);
        }
    }
    return k;
}

// ---- the socket ----
static inline void sb_ws_send(Sb *s, int op, const void *p, size_t n) {
    if (!s->ws) return;
    uint8_t mask[4], hdr[14];
    uint32_t m = rng_u32(s->rng);
    memcpy(mask, &m, 4);
    size_t h = 0;
    hdr[h++] = (uint8_t)(0x80 | op);
    if (n < 126) hdr[h++] = (uint8_t)(0x80 | n);
    else if (n < 65536) { hdr[h++] = 0x80 | 126; hdr[h++] = (uint8_t)(n >> 8); hdr[h++] = (uint8_t)n; }
    else { hdr[h++] = 0x80 | 127; for (int i = 7; i >= 0; i--) hdr[h++] = (uint8_t)((uint64_t)n >> (8 * i)); }
    memcpy(hdr + h, mask, 4);
    h += 4;
    uint8_t *f = malloc(h + n);
    if (!f) return;
    memcpy(f, hdr, h);
    for (size_t i = 0; i < n; i++) f[h + i] = ((const uint8_t *)p)[i] ^ mask[i & 3];
    if (bn_write(s->ws, f, h + n) != 0) bh_note_err(s->seat, "ws_send", errno);
    free(f);
}

// One Phoenix message in the era's serializer. Returns its ref.
static inline unsigned sb_phx_send(Sb *s, unsigned join_ref, const char *topic, const char *event, const char *payload) {
    size_t cap = strlen(payload) + strlen(topic) + 256;
    char *msg = malloc(cap);
    if (!msg) return 0;
    unsigned ref = ++s->ref;
    int n;
    if (s->vsn2) {
        char jr[16] = "null";
        if (join_ref) snprintf(jr, sizeof jr, "\"%u\"", join_ref);
        n = snprintf(msg, cap, "[%s,\"%u\",\"%s\",\"%s\",%s]", jr, ref, topic, event, payload);
    } else if (join_ref) {
        n = snprintf(msg, cap, "{\"topic\":\"%s\",\"event\":\"%s\",\"payload\":%s,\"ref\":\"%u\",\"join_ref\":\"%u\"}", topic, event,
                     payload, ref, join_ref);
    } else {
        n = snprintf(msg, cap, "{\"topic\":\"%s\",\"event\":\"%s\",\"payload\":%s,\"ref\":\"%u\"}", topic, event, payload, ref);
    }
    if (n > 0 && (size_t)n < cap) { sb_ws_send(s, 1, msg, (size_t)n); s->rt_sent_client++; }
    free(msg);
    return ref;
}

// Joins "realtime:TOPIC" (private) with the user's token. Returns the join's ref.
static inline unsigned sb_join(Sb *s, const char *topic) {
    char t[SB_TOPIC_MAX + 16], payload[SB_TOKEN_MAX + 256];
    snprintf(t, sizeof t, "realtime:%s", topic);
    snprintf(payload, sizeof payload,
             "{\"config\":{\"broadcast\":{\"ack\":false,\"self\":false},\"presence\":{\"key\":\"\"},"
             "\"postgres_changes\":[],\"private\":true},\"access_token\":\"%s\"}", s->token);
    unsigned jr = s->ref + 1;
    sb_phx_send(s, jr, t, "phx_join", payload);
    return jr;
}
static inline void sb_leave(Sb *s, const char *topic, unsigned join_ref) {
    if (!s->ws || !topic[0] || !join_ref) return;
    char t[SB_TOPIC_MAX + 16];
    snprintf(t, sizeof t, "realtime:%s", topic);
    sb_phx_send(s, join_ref, t, "phx_leave", "{}");
}

static inline int sb_ws_open(Sb *s) {
    char path[1400];
    snprintf(path, sizeof path, "/realtime/v1/websocket?apikey=%s&vsn=%s", s->anon, s->vsn2 ? "2.0.0" : "1.0.0");
    s->ws = bn_ws_open(&s->net, path, NULL);
    s->wsn = 0;
    if (!s->ws) { bh_note_err(s->seat, "stream_open", 0); return -1; }
    s->hb_due = sb_ms() + SB_HEARTBEAT_MS;
    return 0;
}

// One Phoenix message read from a text frame: the token indexes of its parts.
typedef struct { int topic, event, payload, ref; } SbMsg;
static inline int sb_msg_read(Sb *s, const char *js, int len, SbMsg *m) {
    int nt = jparse(js, len, s->tk);
    if (nt <= 0) return 0;
    if (s->vsn2) {
        if (s->tk[0].t != 'a' || jlen(s->tk, 0) != 5) return 0;
        m->ref = jat(s->tk, 0, 1);
        m->topic = jat(s->tk, 0, 2);
        m->event = jat(s->tk, 0, 3);
        m->payload = jat(s->tk, 0, 4);
    } else {
        if (s->tk[0].t != 'o') return 0;
        m->ref = jkey(js, s->tk, 0, "ref");
        m->topic = jkey(js, s->tk, 0, "topic");
        m->event = jkey(js, s->tk, 0, "event");
        m->payload = jkey(js, s->tk, 0, "payload");
    }
    return m->topic >= 0 && m->event >= 0 && m->payload >= 0;
}

// Every whole frame in the input: text frames go to ON_TEXT; pings get a pong.
// Returns -1 when the server closed the socket.
typedef void (*SbOnText)(void *ad, const char *js, int len);
static inline int sb_ws_read(Sb *s, SbOnText on_text, void *ad) {
    ssize_t r = bn_read(s->ws, s->wsin + s->wsn, s->wsin_cap - s->wsn);
    if (r <= 0) {
        if (r < 0 && (errno == EINTR || errno == EAGAIN)) return 0;
        bh_note_err(s->seat, "stream_closed", r < 0 ? errno : 0);
        bn_close(s->ws);
        s->ws = NULL;
        return -1;
    }
    s->wsn += (size_t)r;
    size_t off = 0;
    for (;;) {
        const uint8_t *p = s->wsin + off;
        size_t avail = s->wsn - off;
        if (avail < 2) break;
        int op = p[0] & 15;
        uint64_t len = p[1] & 127;
        size_t h = 2;
        if (len == 126) { if (avail < 4) break; len = (uint64_t)p[2] << 8 | p[3]; h = 4; }
        else if (len == 127) {
            if (avail < 10) break;
            len = 0;
            for (int i = 0; i < 8; i++) len = len << 8 | p[2 + i];
            h = 10;
        }
        if (len > s->wsin_cap - 16) { bh_note_err(s->seat, "ws_frame", 2); s->wsn = 0; return 0; }
        if (avail < h + len) break;
        uint8_t *pl = s->wsin + off + h;
        if (op == 1) on_text(ad, (const char *)pl, (int)len);
        else if (op == 9) sb_ws_send(s, 10, pl, (size_t)len);
        else if (op == 8) {
            bh_note_err(s->seat, "stream_closed", 0);
            bn_close(s->ws);
            s->ws = NULL;
            return -1;
        }
        off += h + len;
    }
    memmove(s->wsin, s->wsin + off, s->wsn - off);
    s->wsn -= off;
    return 0;
}

// The heartbeat, when due.
static inline void sb_tick(Sb *s) {
    if (s->ws && s->hb_due >= 0 && sb_ms() >= s->hb_due) {
        sb_phx_send(s, 0, "phoenix", "heartbeat", "{}");
        s->hb_due = sb_ms() + SB_HEARTBEAT_MS;
    }
}

static inline void sb_rt_report(const Sb *s, const char *who) {
    const char *c = getenv("BH_RT_COUNT");
    if (c && c[0] == '1') fprintf(stderr, "bh_rt %s seat %d recv %ld sent %ld\n", who, s->seat, s->rt_recv, s->rt_sent_client);
}

#endif
