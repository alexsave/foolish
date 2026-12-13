// ad_sbm0.c - the bench-history adapter for M0 (2a2ec5974, 2026-09-18, #166):
// the Supabase backend with the C game shape, before the binary ask. One seat a
// process, over bh_sb.h (supabase-js's headers, the browser's preflight, GoTrue,
// Phoenix vsn 2.0.0: realtime-js of supabase-js 2.106.2).
//
// THE WIRE, as the web app of that commit spoke it (src/contexts/ServerContext.tsx,
// AnimationContext.tsx, src/state/RealtimeAnimationFeed.tsx, sdk/ts/wire/awire.ts):
//   sign-up  POST /auth/v1/signup (GoTrue JSON) -> {access_token, user:{id}}
//   create   POST /functions/v1/create, JSON body {} -> the creator's envelope
//   meta     POST /functions/v1/meta, JSON {"type":"join"|"start","game_id":G}
//            -> the asker's envelope
//   action   POST /functions/v1/action, octets: encodeActionRequest(G, awire,
//            the version held) (format 2) -> [1][status][code][u32 version LE]
//   refusal  a non-2xx answer with a JSON {error} body
//   refetch  GET /rest/v1/player_views?select=view&game_id=eq.G -> [{"view":"\\x<hex>"}]
//   pushes   the private channel "realtime:gu-<G>-<user>", event "broadcast",
//            payload {event:"animation_events", payload:{t:"as3", s, v, b}}:
//            b is base64 of the as3 push, v the committed version. The kernel
//            opens it with client_push_open(as3 = 1, the kept identity, v).
// M0's C tree has no encoder of the action request or decoder of its answer
// (the TS client made them), so this file ports sdk/ts/wire/awire.ts's
// encodeActionRequest and decodeActionResponse byte for byte (m0_action_request,
// m0_action_response). test_sbm0.c compares them with the TS output.
// The functions answer preflights with Access-Control-Max-Age 7200 (cors.ts);
// the other routes have none (5 s, Chrome's default).
//
// THE GAME and THE MATCHING RULE: ad_phoenix.c's. The creator creates and joins
// its gu- channel; the joiner asks join, then joins the channel. Each seat asks
// start once its board shows two players and its channel join is answered. The
// ack is the action's answer: applied when status is 0 (APPLIED), at its
// version. A receipt is a board the seat now holds: a push that passes the web's
// gate (anim_should_drop_stale on v) and opens, or a refetched row. A push that
// does not open refetches the row (cast_refetch). A move that did not apply at
// a version newer than the board held refetches after 2 x ANIM_TIME_MS if no
// push has caught up (ServerContext reconcileAfter).
#include "bh.h"
#include "bh_sb.h"

#include "anim_plan.h"
#include "awire.h"
#include "client_table.h"
#include "legal.h"

#define M0_BODY_MAX (1 << 20)
#define M0_WSIN_MAX (1 << 18)
#define M0_REJOIN_MS 1000
#define M0_RECONCILE_MS (2 * ANIM_TIME_MS)
#define M0_CLIENT_INFO "supabase-js-web/2.106.2"   // package-lock.json
#define M0_FN_MAX_AGE_S 7200                      // functions/_shared/adapter/cors.ts

// ---- the TS encoders, ported (sdk/ts/wire/awire.ts at 2a2ec5974) ----
// encodeActionRequest with an intent version: [2][gid_len][gid][u32 intent LE][wire].
static int m0_action_request(const char *gid, const uint8_t *wire, int wn, uint32_t intent, uint8_t *out, int cap) {
    int gl = (int)strlen(gid);
    if (gl > 255 || wn < 0 || 2 + gl + 4 + wn > cap) return -1;
    int p = 0;
    out[p++] = 2;
    out[p++] = (uint8_t)gl;
    memcpy(out + p, gid, (size_t)gl);
    p += gl;
    out[p++] = (uint8_t)(intent & 0xff);
    out[p++] = (uint8_t)((intent >> 8) & 0xff);
    out[p++] = (uint8_t)((intent >> 16) & 0xff);
    out[p++] = (uint8_t)((intent >> 24) & 0xff);
    memcpy(out + p, wire, (size_t)wn);
    return p + wn;
}
// decodeActionResponse: 0 and the fields, or -1 (shorter than 7 bytes, or not format 1).
static int m0_action_response(const uint8_t *b, int n, int *status, int *code, uint32_t *version) {
    if (n < 7 || b[0] != 1) return -1;
    *status = b[1];
    *code = b[2];
    *version = (uint32_t)b[3] | (uint32_t)b[4] << 8 | (uint32_t)b[5] << 16 | (uint32_t)b[6] << 24;
    return 0;
}

struct BhAd {
    Sb sb;
    ClientSlot slot;
    ClientTable c;
    uint8_t ident[4096];
    LegalMoves moves;
    char gid[ROSTER_GAME_ID_MAX + 1];
    char topic[SB_TOPIC_MAX];     // "gu-<game>-<user>" while the seat holds a game
    int have, ready_sent, joined;
    unsigned join_ref;
    int64_t rejoin_due, reconcile_due;
    uint32_t reconcile_v, can_v;
    int can_have, can;
};

const char *ad_name(void) { return "supabase-m0"; }

static int adopt_env(BhAd *a, const uint8_t *p, int n) {
    client_init(&a->c, &a->slot);
    if (client_adopt_envelope(&a->c, p, n) < 0) { bh_note_err(a->sb.seat, "envelope", n); return 0; }
    a->have = 1;
    return 1;
}

static int hexv(int c) { return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1; }

// GET the seat's player_views row and take it whole (loadGameFromCache).
static void refetch(BhAd *a) {
    if (!a->gid[0]) return;
    char path[256];
    snprintf(path, sizeof path, "/rest/v1/player_views?select=view&game_id=eq.%s", a->gid);
    int st = sb_call(&a->sb, "GET", path, NULL, NULL, 0, NULL);
    if (st != 200) { if (st) bh_note_err(a->sb.seat, "http", st); return; }
    const char *js = (const char *)a->sb.body;
    Tok *tk = a->sb.tk;
    int nt = jparse(js, (int)a->sb.body_len, tk);
    int v = nt > 0 && tk[0].t == 'a' ? jkey(js, tk, jat(tk, 0, 0), "view") : -1;
    if (v < 0 || tk[v].t != 's') { bh_note_err(a->sb.seat, "envelope", -1); return; }
    const char *h = js + tk[v].s;
    int hl = tk[v].e - tk[v].s;
    // The JSON text is "\\x<hex>".
    if (hl >= 3 && h[0] == '\\' && h[1] == '\\' && h[2] == 'x') { h += 3; hl -= 3; }
    else if (hl >= 2 && h[0] == '\\' && h[1] == 'x') { h += 2; hl -= 2; }
    static uint8_t env[M0_BODY_MAX / 2];
    int n = 0;
    for (int i = 0; i + 1 < hl && n < (int)sizeof env; i += 2) {
        int hi = hexv(h[i]), lo = hexv(h[i + 1]);
        if (hi < 0 || lo < 0) { bh_note_err(a->sb.seat, "envelope", -2); return; }
        env[n++] = (uint8_t)(hi << 4 | lo);
    }
    if (n <= 0) { bh_note_err(a->sb.seat, "envelope", -2); return; }
    if (adopt_env(a, env, n)) bh_note_recv(a->sb.seat, a->c.view.version);
}

// A push off the channel: the web's version gate, then the kernel's open.
static void on_push(BhAd *a, const uint8_t *p, int n, uint32_t v) {
    if (anim_should_drop_stale(a->have, (int)a->c.view.version, 1, (int)v)) return;
    if (!a->have) { refetch(a); return; }
    int il = client_identity(&a->c, a->ident, sizeof a->ident);
    if (il < 0) il = 0;
    int rc = client_push_open(&a->c, p, n, 1, a->ident, il, v);
    if (rc < 0) { bh_note_err(a->sb.seat, "cast_refetch", rc); refetch(a); return; }
    while (client_push_next(&a->c) == 1) {}
    if (client_push_final(&a->c) < 0) { bh_note_err(a->sb.seat, "cast_refetch", -2); refetch(a); return; }
    bh_note_recv(a->sb.seat, a->c.view.version);
}

// One Phoenix message (a text frame).
static void on_text(void *ad, const char *js, int len) {
    BhAd *a = ad;
    SbMsg m;
    Tok *tk = a->sb.tk;
    if (!sb_msg_read(&a->sb, js, len, &m)) { bh_note_err(a->sb.seat, "phx_frame", len); return; }
    char topic[SB_TOPIC_MAX + 16], event[32];
    if (!jstr(js, tk, m.topic, topic, sizeof topic) || !jstr(js, tk, m.event, event, sizeof event)) {
        bh_note_err(a->sb.seat, "phx_frame", len);
        return;
    }
    const char *bare = strncmp(topic, "realtime:", 9) == 0 ? topic + 9 : topic;
    if (!a->topic[0] || strcmp(bare, a->topic) != 0) return;
    if (strcmp(event, "phx_reply") == 0) {
        char ref[16] = "", status[16] = "";
        jstr(js, tk, m.ref, ref, sizeof ref);
        if ((unsigned)strtoul(ref, NULL, 10) != a->join_ref) return;
        jstr(js, tk, jkey(js, tk, m.payload, "status"), status, sizeof status);
        if (strcmp(status, "ok") == 0) a->joined = 1;
        else { bh_note_err(a->sb.seat, "phx_join", 0); a->rejoin_due = sb_ms() + M0_REJOIN_MS; }
    } else if (strcmp(event, "phx_close") == 0 || strcmp(event, "phx_error") == 0) {
        bh_note_err(a->sb.seat, "phx_join", 1);
        a->joined = 0;
        a->rejoin_due = sb_ms() + M0_REJOIN_MS;
    } else if (strcmp(event, "broadcast") == 0) {
        char ev[32] = "", t[8] = "";
        jstr(js, tk, jkey(js, tk, m.payload, "event"), ev, sizeof ev);
        if (strcmp(ev, "animation_events") != 0) return;
        a->sb.rt_recv++;
        int pl = jkey(js, tk, m.payload, "payload");
        int b = jkey(js, tk, pl, "b"), vi = jkey(js, tk, pl, "v");
        jstr(js, tk, jkey(js, tk, pl, "t"), t, sizeof t);
        if (strcmp(t, "as3") != 0 || b < 0 || tk[b].t != 's' || vi < 0) { bh_note_err(a->sb.seat, "phx_frame", -1); return; }
        long v = jnum(js, tk, vi, -1);
        static uint8_t push[M0_WSIN_MAX];
        int n = sb_b64_decode(js + tk[b].s, tk[b].e - tk[b].s, push, sizeof push);
        if (n <= 0 || v < 0) { bh_note_err(a->sb.seat, "phx_frame", -2); return; }
        on_push(a, push, n, (uint32_t)v);
    }
}

static void channel_join(BhAd *a) {
    a->joined = 0;
    a->rejoin_due = -1;
    if (!a->sb.ws || !a->topic[0]) return;
    a->join_ref = sb_join(&a->sb, a->topic);
}
static void channel_leave(BhAd *a) {
    sb_leave(&a->sb, a->topic, a->join_ref);
    a->topic[0] = 0;
    a->joined = 0;
    a->join_ref = 0;
    a->rejoin_due = -1;
}
static void stream_open(BhAd *a) {
    if (sb_ws_open(&a->sb) == 0) channel_join(a);
}

// A meta request: {"type":KIND,"game_id":G}. The HTTP status; the answer is the body.
static int meta(BhAd *a, const char *kind) {
    char body[160];
    int n = snprintf(body, sizeof body, "{\"type\":\"%s\",\"game_id\":\"%s\"}", kind, a->gid);
    int st = sb_call(&a->sb, "POST", "/functions/v1/meta", "application/json", body, (size_t)n, NULL);
    if (st != 200) bh_note_err(a->sb.seat, "ask", st);
    return st;
}

// A legal move other than a wait, as the kernel's awire.
static int legal_wire(BhAd *a, uint8_t *wire, int cap, int pick) {
    if (!a->have) return 0;
    int seat = a->c.view.my_seat;
    if (seat < 0 || a->c.view.status != GAME_STATUS_PLAYING) return 0;
    calculate_legal_moves(a->c.g, seat, &a->moves);
    if (!a->moves.n) return 0;
    int start = pick ? (int)(rng_u32(a->sb.rng) % (uint32_t)a->moves.n) : 0;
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

BhAd *ad_new(const BhNet *net, int seat, uint64_t *rng) {
    BhAd *a = calloc(1, sizeof *a);
    if (!a) return NULL;
    if (sb_init(&a->sb, net, seat, rng, M0_BODY_MAX, M0_WSIN_MAX) != 0) { sb_free(&a->sb); free(a); return NULL; }
    a->sb.client_info = M0_CLIENT_INFO;
    a->sb.fn_max_age_s = M0_FN_MAX_AGE_S;
    a->sb.vsn2 = 1;
    a->rejoin_due = a->reconcile_due = -1;
    return a;
}

int ad_sign_up(BhAd *a, const char *name) {
    char email[160];
    snprintf(email, sizeof email, "%s@bench.invalid", name);
    if (sb_sign_up(&a->sb, email, name) != 0) return -1;
    stream_open(a);
    return a->sb.ws ? 0 : -1;
}

static void reset_game(BhAd *a) {
    channel_leave(a);
    a->have = a->ready_sent = 0;
    a->can_have = 0;
    a->reconcile_due = -1;
}
static void hold_game(BhAd *a) {
    snprintf(a->topic, sizeof a->topic, "gu-%s-%s", a->gid, a->sb.uid);
    channel_join(a);
}

int ad_create(BhAd *a, char *gid, int cap) {
    reset_game(a);
    a->gid[0] = 0;
    int st = sb_call(&a->sb, "POST", "/functions/v1/create", "application/json", "{}", 2, NULL);
    if (st != 200) { bh_note_err(a->sb.seat, "create", st); return -1; }
    if (!adopt_env(a, a->sb.body, (int)a->sb.body_len)) return -1;
    snprintf(a->gid, sizeof a->gid, "%.*s", (int)a->c.gid_len, a->c.gid);
    if (!a->gid[0]) { bh_note_err(a->sb.seat, "create", -1); return -1; }
    hold_game(a);
    snprintf(gid, (size_t)cap, "%s", a->gid);
    return 0;
}

int ad_join(BhAd *a, const char *gid) {
    reset_game(a);
    snprintf(a->gid, sizeof a->gid, "%s", gid);
    if (meta(a, "join") != 200) return -1;
    if (adopt_env(a, a->sb.body, (int)a->sb.body_len)) bh_note_recv(a->sb.seat, a->c.view.version);
    hold_game(a);
    return 0;
}

static int64_t sooner(int64_t t, int64_t u) { return t < 0 ? u : u < 0 ? t : t < u ? t : u; }

void ad_poll(BhAd *a, int timeout_ms, int *status, uint32_t *version, int *can_move) {
    int64_t now = sb_ms(), due = sooner(sooner(a->sb.hb_due, a->rejoin_due), a->reconcile_due);
    int to = timeout_ms;
    if (due >= 0 && due - now < to) to = (int)(due > now ? due - now : 0);
    if (a->sb.ws) {
        struct pollfd p = { bn_fd(a->sb.ws), POLLIN, 0 };
        if (bn_pending(a->sb.ws) > 0 || poll(&p, 1, to) > 0) {
            if (sb_ws_read(&a->sb, on_text, a) < 0) stream_open(a);
        }
    } else {
        if (to > 0) poll(NULL, 0, to);
        stream_open(a);
    }
    sb_tick(&a->sb);
    now = sb_ms();
    if (a->rejoin_due >= 0 && now >= a->rejoin_due) channel_join(a);
    if (a->reconcile_due >= 0 && now >= a->reconcile_due) {
        a->reconcile_due = -1;
        if (!a->have || a->c.view.version < a->reconcile_v) refetch(a);
    }
    if (a->have && a->joined && a->c.view.status != GAME_STATUS_PLAYING && a->c.view.status != GAME_STATUS_GAME_OVER &&
        !a->ready_sent && a->c.view.num_players >= 2) {
        a->ready_sent = 1;
        meta(a, "start");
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

// The action's answer, as the core counts it.
static void read_answer(BhAd *a, int st, uint32_t held) {
    if (st == 200) {
        int status, code;
        uint32_t v;
        if (m0_action_response(a->sb.body, (int)a->sb.body_len, &status, &code, &v) != 0) {
            bh_note_err(a->sb.seat, "envelope", (int)a->sb.body_len);
            bh_note_ack(a->sb.seat, 0, 1, 0, 0, 0);
            return;
        }
        int applied = status == 0;
        bh_note_ack(a->sb.seat, applied, 0, status, code, v);
        if (!applied && v > held) {   // reconcileAfter
            a->reconcile_v = v;
            a->reconcile_due = sb_ms() + M0_RECONCILE_MS;
        }
        return;
    }
    if (st >= 500 || st == 0) bh_note_err(a->sb.seat, "http", st);
    bh_note_ack(a->sb.seat, 0, 1, 0, st, 0);   // a JSON {error}: the HTTP status is the code
}

int ad_move(BhAd *a) {
    uint8_t w[64];
    int n = legal_wire(a, w, sizeof w, 1);
    if (n <= 0) return 0;
    uint8_t req[ROSTER_GAME_ID_MAX + 128];
    uint32_t held = a->c.view.version;
    int rl = m0_action_request(a->gid, w, n, held, req, sizeof req);
    if (rl <= 0) return -1;
    read_answer(a, sb_call(&a->sb, "POST", "/functions/v1/action", "application/octet-stream", req, (size_t)rl, NULL), held);
    return 1;
}

void ad_leave(BhAd *a) {
    reset_game(a);
    a->gid[0] = 0;
}

void ad_free(BhAd *a) {
    sb_rt_report(&a->sb, "m0");
    sb_free(&a->sb);
    free(a);
}
