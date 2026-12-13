// ad_sbpack.c - the bench-history adapter for M-1 (9270d6361, 2026-07-09; moved from c3077229a): the
// last Supabase era before the monorepo, with the packed wire (#26, #51). The
// rules ran in the cnitro C kernel (rules.wasm on the server, guards.wasm in
// the browser); the web held packed views and sent packed moves. One seat a
// process, over the harness's own transport (bh_net.c), on bh_sb.h.
//
// THE WIRE, as the web app of that commit spoke it (src/contexts/
// ServerContext.tsx, src/contexts/AnimationContext.tsx, src/state/
// RealtimeAnimationFeed.tsx, supabase/functions/_shared/wire/{view,awire,
// evwire}.ts; supabase-js 2.106.2, Phoenix vsn 2.0.0):
//   create   POST /functions/v1/create {} -> application/octet-stream: the
//            creator's packed envelope (see below). ServerContext.createGame
//            decodes it. NOTE: at c3077229a the Create button reads data.id
//            from the Blob and fails; its child 9270d6361 (#52, the same day,
//            that one file) routes the button through createGame. This adapter
//            speaks 9270d6361's create; the server is the same in both.
//   join     POST /functions/v1/meta {"type":"join","game_id":G} -> JSON.
//   start    POST /functions/v1/meta {"type":"start","game_id":G}, once the
//            board shows two players and the gu- channel is joined. A refused
//            start is pressed again after SBP_READY_RETRY_MS.
//   move     POST /functions/v1/action, application/octet-stream:
//            [u8 1 | u8 gid_len | gid | awire]. The answer is
//            [u8 1 | u8 status | u8 reject_code | u32 LE version]; status 0
//            APPLIED, 1 REJECTED, 2 MOOT.
//   load     GET /rest/v1/player_views?select=view&game_id=eq.G (maybeSingle:
//            postgrest-js 2.106.2 sends no object Accept header and takes the
//            array) -> [{"view":"\\x<hex envelope>"}].
//   envelope u8 1 | u8 flags (bit0: a player) | u8 seat | u32 LE version |
//            u16 LE roster_len | roster JSON | u16 LE view_len |
//            [u8 VIEW_FORMAT_VERSION | u8 viewer | the masked put_state].
//            The roster's "status" is the games.status column, and it rules
//            over the blob's copy (decodePackedGame).
//   channels gu-G-U (private) hears "animation_events" with payload
//            {t:"as2", s, v, b: base64(evwire)}; chat:G (private); and
//            pv-U (postgres_changes on player_views, filter player_id=eq.U),
//            joined at sign-up. pv- rows of the game on screen are dropped
//            (applyRow), so pv- frames count as received and change nothing.
//   evwire   u8 fmt | u8 viewer | u8 actor | u8 n_events | events
//            (7 bytes, the cards, the optional target and battle bytes,
//            u16 LE snap_len + snap) | trailer: u16 LE final_len + the
//            masked put_state of the committed state.
//
// THE MATCHING RULE: the version gate. Every push carries games.version (v).
// The web drops a push at or below the version it holds (shouldDropStaleSequence);
// a push it takes is a receipt at v (bh_note_recv). A load takes the envelope's
// version. The ack is the action's answer: applied when the status is APPLIED,
// at the version it carries. A push that does not open refetches the row
// (refetchForEnvelope), and so does a channel RE-subscribe.
//
// Every byte that is the game's goes through the commit's own kernel:
// state_get reads the masked state, calculate_legal_moves picks the move, and
// wire_from_card writes the awire cards. JSON (the facade's) is read with
// bh_json.h.

#define TOK_MAX 4096
#include "bh.h"
#include "bh_sb.h"

#include "game.h"
#include "legal.h"
#include "view.h"
#include "evwire.h"
#include "awire.h"
#include "../wasm/wire.h"

#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SBP_JS "2.106.2"
#define SBP_BODY_MAX (1 << 20)
#define SBP_WSIN_MAX (1 << 21)
#define SBP_BIN_MAX (1 << 16)
#define SBP_REJOIN_MS 1000
#define SBP_READY_RETRY_MS 2000
#define SBP_ENV_FMT 1
#define SBP_REQ_FMT 1
#define SBP_RESP_FMT 1
#define SBP_APPLIED 0
#define SBP_REJECTED 1
#define SBP_MOOT 2

struct BhAd {
    Sb sb;
    char gid[BH_GID_MAX + 1];
    char topic[SB_TOPIC_MAX], chat[SB_TOPIC_MAX], pv[SB_TOPIC_MAX];
    unsigned join_ref, chat_ref, pv_ref;
    int joined, joins_ok, ready_sent, have, seat_idx;
    int64_t rejoin_due, ready_due;
    long version;           // the version held (-1: none)
    Game g;                 // the board held, as the kernel reads it
    LegalMoves lm;
    uint8_t bin[SBP_BIN_MAX];
};

const char *ad_name(void) { return "supabase-packed"; }

static unsigned sbp_u16(const uint8_t *p) { return (unsigned)p[0] | (unsigned)p[1] << 8; }
static uint32_t sbp_u32(const uint8_t *p) { return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24; }

// Takes a board. RECV: it came by a push (a receipt). Returns 1 when taken.
static int sbp_adopt(BhAd *a, const Game *g, int seat, long version, int recv) {
    if (recv && a->have && version <= a->version) return 0;   // shouldDropStaleSequence
    if (recv) bh_note_recv(a->sb.seat, (uint32_t)version);
    a->g = *g;
    a->seat_idx = seat;
    a->version = version;
    a->have = 1;
    return 1;
}

// The status word of a roster ("waiting", "playing", "game_over") as the kernel's.
static int sbp_status(const char *s, int dflt) {
    if (strcmp(s, "waiting") == 0) return GAME_STATUS_WAITING;
    if (strcmp(s, "playing") == 0) return GAME_STATUS_PLAYING;
    if (strcmp(s, "game_over") == 0) return GAME_STATUS_GAME_OVER;
    return dflt;
}

// decodePackedGame: an envelope into a board. Returns 1 when it reads.
static int sbp_envelope(BhAd *a, const uint8_t *b, size_t n, Game *g, int *seat, long *version) {
    if (n < 11 || b[0] != SBP_ENV_FMT || !(b[1] & 1)) return 0;
    *seat = b[2];
    *version = (long)sbp_u32(b + 3);
    size_t rl = sbp_u16(b + 7), q = 9 + rl;
    if (q + 2 > n) return 0;
    size_t vl = sbp_u16(b + q);
    q += 2;
    if (vl < 3 || q + vl > n || b[q] != VIEW_FORMAT_VERSION) return 0;
    memset(g, 0, sizeof *g);
    state_get(g, b + q + 2, 1);
    // The roster's status is the column's, and it rules over the blob's copy.
    char roster[2048], st[24] = "";
    if (rl >= sizeof roster) return 0;
    memcpy(roster, b + 9, rl);
    roster[rl] = 0;
    Tok *tk = a->sb.tk;
    if (jparse(roster, (int)rl, tk) <= 0 || !jstr(roster, tk, jkey(roster, tk, 0, "status"), st, sizeof st)) return 0;
    g->status = (int8_t)sbp_status(st, g->status);
    return 1;
}

// The trailer of an evwire buffer: the committed state. Returns 1 when it reads.
static int sbp_evwire(const uint8_t *b, size_t n, Game *g, int *seat) {
    if (n < 4 || b[0] != EVWIRE_FORMAT_VERSION || b[1] == 0xFF) return 0;
    *seat = b[1];
    size_t q = 4;
    for (int e = 0; e < b[3]; e++) {
        if (q + 7 > n) return 0;
        int flags = b[q + 5], nc = b[q + 6];
        q += 7 + (size_t)nc + (flags & 1) + ((flags >> 1) & 1);
        if (q + 2 > n) return 0;
        q += 2 + sbp_u16(b + q);
    }
    if (q + 2 > n) return 0;
    size_t fl = sbp_u16(b + q);
    q += 2;
    if (fl == 0 || q + fl > n) return 0;
    memset(g, 0, sizeof *g);
    state_get(g, b + q, 1);
    return 1;
}

static int sbp_fn(BhAd *a, const char *name, const char *ctype, const void *body, size_t n) {
    char path[96];
    snprintf(path, sizeof path, "/functions/v1/%s", name);
    return sb_call(&a->sb, "POST", path, ctype, body, n, NULL);
}

static int sbp_meta(BhAd *a, const char *type) {
    char body[200];
    snprintf(body, sizeof body, "{\"type\":\"%s\",\"game_id\":\"%s\"}", type, a->gid);
    return sbp_fn(a, "meta", "application/json", body, strlen(body));
}

static int sbp_hex(char c) { return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1; }

// loadGame (loadGameFromCache): the seat's player_views row.
static void sbp_load(BhAd *a) {
    char path[256];
    snprintf(path, sizeof path, "/rest/v1/player_views?select=view&game_id=eq.%s", a->gid);
    int st = sb_call(&a->sb, "GET", path, NULL, NULL, 0, NULL);
    if (st != 200) { bh_note_err(a->sb.seat, "http", st); return; }
    const char *js = (const char *)a->sb.body;
    Tok *tk = a->sb.tk;
    int vi = jparse(js, (int)a->sb.body_len, tk) > 0 ? jkey(js, tk, jat(tk, 0, 0), "view") : -1;
    if (vi < 0 || tk[vi].t != 's') { bh_note_err(a->sb.seat, "envelope", 0); return; }
    // The JSON text is "\\x<hex>": skip the escaped backslash and the x.
    int s = tk[vi].s, e = tk[vi].e;
    if (e - s >= 3 && js[s] == '\\' && js[s + 1] == '\\' && js[s + 2] == 'x') s += 3;
    size_t n = 0;
    for (int i = s; i + 1 < e && n < sizeof a->bin; i += 2) {
        int h = sbp_hex(js[i]), l = sbp_hex(js[i + 1]);
        if (h < 0 || l < 0) { bh_note_err(a->sb.seat, "envelope", 1); return; }
        a->bin[n++] = (uint8_t)(h << 4 | l);
    }
    Game g;
    int seat;
    long version;
    if (!sbp_envelope(a, a->bin, n, &g, &seat, &version)) { bh_note_err(a->sb.seat, "envelope", 2); return; }
    sbp_adopt(a, &g, seat, version, 0);
}

static void sbp_chat_history(BhAd *a) {
    char path[256];
    snprintf(path, sizeof path, "/rest/v1/chat_messages?select=%%2A&game_id=eq.%s&order=created_at.asc&limit=100", a->gid);
    int st = sb_call(&a->sb, "GET", path, NULL, NULL, 0, NULL);
    if (st != 200) bh_note_err(a->sb.seat, "http", st);
}

// pv-U: postgres_changes on the user's player_views rows (not private).
static void sbp_pv_join(BhAd *a) {
    char t[SB_TOPIC_MAX + 16], payload[SB_TOKEN_MAX + 1024];
    snprintf(a->pv, sizeof a->pv, "pv-%s", a->sb.uid);
    snprintf(t, sizeof t, "realtime:%s", a->pv);
    snprintf(payload, sizeof payload,
             "{\"config\":{\"broadcast\":{\"ack\":false,\"self\":false},\"presence\":{\"key\":\"\"},\"postgres_changes\":["
             "{\"event\":\"INSERT\",\"schema\":\"public\",\"table\":\"player_views\",\"filter\":\"player_id=eq.%s\"},"
             "{\"event\":\"UPDATE\",\"schema\":\"public\",\"table\":\"player_views\",\"filter\":\"player_id=eq.%s\"},"
             "{\"event\":\"DELETE\",\"schema\":\"public\",\"table\":\"player_views\",\"filter\":\"player_id=eq.%s\"}],"
             "\"private\":false},\"access_token\":\"%s\"}",
             a->sb.uid, a->sb.uid, a->sb.uid, a->sb.token);
    a->pv_ref = a->sb.ref + 1;
    sb_phx_send(&a->sb, a->pv_ref, t, "phx_join", payload);
}

static void sbp_channels_join(BhAd *a) {
    a->joined = 0;
    a->rejoin_due = -1;
    if (!a->sb.ws) return;
    sbp_pv_join(a);
    if (!a->topic[0]) return;
    a->join_ref = sb_join(&a->sb, a->topic);
    a->chat_ref = sb_join(&a->sb, a->chat);
}

static void sbp_open(BhAd *a) {
    if (sb_ws_open(&a->sb) == 0) sbp_channels_join(a);
}

// One as2 push: the board it commits, through the version gate.
static void sbp_as2(BhAd *a, const char *js, const Tok *tk, int pl) {
    long v = jnum(js, tk, jkey(js, tk, pl, "v"), -1);
    int bi = jkey(js, tk, pl, "b");
    char t[8] = "";
    jstr(js, tk, jkey(js, tk, pl, "t"), t, sizeof t);
    if (strcmp(t, "as2") != 0 || v < 0 || bi < 0 || tk[bi].t != 's') { bh_note_err(a->sb.seat, "phx_frame", -2); return; }
    int n = sb_b64_decode(js + tk[bi].s, tk[bi].e - tk[bi].s, a->bin, (int)sizeof a->bin);
    Game g;
    int seat;
    if (n <= 0 || !sbp_evwire(a->bin, (size_t)n, &g, &seat)) {
        bh_note_err(a->sb.seat, "cast_refetch", n);
        sbp_load(a);   // refetchForEnvelope
        return;
    }
    sbp_adopt(a, &g, seat, v, 1);
}

// One Phoenix message (a text frame).
static void sbp_on_text(void *ad, const char *js, int len) {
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
    int gu = a->topic[0] && strcmp(bare, a->topic) == 0;
    int other = (a->chat[0] && strcmp(bare, a->chat) == 0) || (a->pv[0] && strcmp(bare, a->pv) == 0);
    if (!gu && !other) return;
    if (strcmp(event, "postgres_changes") == 0) { a->sb.rt_recv++; return; }   // applyRow drops the game on screen
    if (strcmp(event, "phx_reply") == 0) {
        char ref[16] = "", status[16] = "";
        jstr(js, tk, m.ref, ref, sizeof ref);
        if (!gu || (unsigned)strtoul(ref, NULL, 10) != a->join_ref) return;
        jstr(js, tk, jkey(js, tk, m.payload, "status"), status, sizeof status);
        if (strcmp(status, "ok") != 0) { bh_note_err(a->sb.seat, "phx_join", 0); a->rejoin_due = sb_ms() + SBP_REJOIN_MS; return; }
        a->joined = 1;
        if (a->joins_ok++ > 0) sbp_load(a);   // a re-subscribe reloads (RealtimeAnimationFeed.tsx)
    } else if (strcmp(event, "phx_close") == 0 || strcmp(event, "phx_error") == 0) {
        if (!gu) return;
        bh_note_err(a->sb.seat, "phx_join", 1);
        a->joined = 0;
        a->rejoin_due = sb_ms() + SBP_REJOIN_MS;
    } else if (strcmp(event, "broadcast") == 0) {
        a->sb.rt_recv++;
        char ev[32] = "";
        jstr(js, tk, jkey(js, tk, m.payload, "event"), ev, sizeof ev);
        if (gu && strcmp(ev, "animation_events") == 0) sbp_as2(a, js, tk, jkey(js, tk, m.payload, "payload"));
    }
}

BhAd *ad_new(const BhNet *net, int seat, uint64_t *rng) {
    BhAd *a = calloc(1, sizeof *a);
    if (!a) return NULL;
    if (sb_init(&a->sb, net, seat, rng, SBP_BODY_MAX, SBP_WSIN_MAX) != 0) { sb_free(&a->sb); free(a); return NULL; }
    a->sb.client_info = "supabase-js-web/" SBP_JS;
    a->sb.vsn2 = 1;
    a->rejoin_due = a->ready_due = -1;
    a->version = -1;
    return a;
}

int ad_sign_up(BhAd *a, const char *name) {
    char email[160];
    snprintf(email, sizeof email, "%s@bench.invalid", name);
    if (sb_sign_up(&a->sb, email, name) != 0) return -1;
    sbp_open(a);
    return a->sb.ws ? 0 : -1;
}

static void sbp_reset(BhAd *a) {
    sb_leave(&a->sb, a->topic, a->join_ref);
    sb_leave(&a->sb, a->chat, a->chat_ref);
    a->topic[0] = a->chat[0] = 0;
    a->join_ref = a->chat_ref = 0;
    a->joined = a->joins_ok = a->ready_sent = a->have = 0;
    a->rejoin_due = a->ready_due = -1;
    a->version = -1;
}

// The game's page: the gu- and chat channels, and the chat history.
static void sbp_enter(BhAd *a) {
    snprintf(a->topic, sizeof a->topic, "gu-%s-%s", a->gid, a->sb.uid);
    snprintf(a->chat, sizeof a->chat, "chat:%s", a->gid);
    if (a->sb.ws) {
        a->joined = 0;
        a->join_ref = sb_join(&a->sb, a->topic);
        a->chat_ref = sb_join(&a->sb, a->chat);
    }
    sbp_chat_history(a);
}

int ad_create(BhAd *a, char *gid, int cap) {
    sbp_reset(a);
    a->gid[0] = 0;
    int st = sbp_fn(a, "create", "application/json", "{}", 2);
    Game g;
    int seat;
    long version;
    if (st != 200 || !sbp_envelope(a, a->sb.body, a->sb.body_len, &g, &seat, &version)) {
        bh_note_err(a->sb.seat, "create", st);
        return -1;
    }
    // The game id is the roster's "id".
    size_t rl = sbp_u16(a->sb.body + 7);
    char roster[2048], id[BH_GID_MAX + 1] = "";
    if (rl >= sizeof roster) return -1;
    memcpy(roster, a->sb.body + 9, rl);
    roster[rl] = 0;
    Tok *tk = a->sb.tk;
    if (jparse(roster, (int)rl, tk) <= 0 || !jstr(roster, tk, jkey(roster, tk, 0, "id"), id, sizeof id) || !id[0]) {
        bh_note_err(a->sb.seat, "create", -1);
        return -1;
    }
    snprintf(a->gid, sizeof a->gid, "%s", id);
    sbp_adopt(a, &g, seat, version, 0);
    sbp_enter(a);
    snprintf(gid, (size_t)cap, "%s", a->gid);
    return 0;
}

int ad_join(BhAd *a, const char *gid) {
    sbp_reset(a);
    snprintf(a->gid, sizeof a->gid, "%s", gid);
    int st = sbp_meta(a, "join");
    if (st != 200) { bh_note_err(a->sb.seat, "join", st); return -1; }
    sbp_enter(a);   // joinGame's onSuccess: the channels and the chat history
    sbp_load(a);    // the page loads the seat's row
    return 0;
}

// The legal moves of the seat held (this legal.c emits no MOVE_WAIT). Returns the count.
static int sbp_legal(BhAd *a) {
    if (!a->have || a->g.status != GAME_STATUS_PLAYING || a->seat_idx < 0 || a->seat_idx >= a->g.num_players) return 0;
    calculate_legal_moves(&a->g, a->seat_idx, &a->lm);
    return a->lm.n;
}

static int64_t sbp_sooner(int64_t t, int64_t u) { return t < 0 ? u : u < 0 ? t : t < u ? t : u; }

void ad_poll(BhAd *a, int timeout_ms, int *status, uint32_t *version, int *can_move) {
    int64_t now = sb_ms(), due = sbp_sooner(sbp_sooner(a->sb.hb_due, a->rejoin_due), a->ready_due);
    int to = timeout_ms;
    if (due >= 0 && due - now < to) to = (int)(due > now ? due - now : 0);
    if (a->sb.ws) {
        struct pollfd p = { bn_fd(a->sb.ws), POLLIN, 0 };
        if (bn_pending(a->sb.ws) > 0 || poll(&p, 1, to) > 0) {
            if (sb_ws_read(&a->sb, sbp_on_text, a) < 0) sbp_open(a);
        }
    } else {
        if (to > 0) poll(NULL, 0, to);
        sbp_open(a);
    }
    sb_tick(&a->sb);
    now = sb_ms();
    if (a->rejoin_due >= 0 && now >= a->rejoin_due) sbp_channels_join(a);
    if (a->ready_due >= 0 && now >= a->ready_due) { a->ready_due = -1; a->ready_sent = 0; }
    if (a->have && a->joined && !a->ready_sent && a->g.status == GAME_STATUS_WAITING && a->g.num_players >= 2) {
        a->ready_sent = 1;
        int st = sbp_meta(a, "start");
        if (st != 200) { bh_note_err(a->sb.seat, "ask", st); a->ready_due = sb_ms() + SBP_READY_RETRY_MS; }
    }
    *version = a->have && a->version > 0 ? (uint32_t)a->version : 0;
    if (!a->have) *status = BH_ST_NONE;
    else if (a->g.status == GAME_STATUS_GAME_OVER) *status = BH_ST_OVER;
    else if (a->g.status == GAME_STATUS_PLAYING) *status = BH_ST_PLAY;
    else *status = BH_ST_LOBBY;
    *can_move = *status == BH_ST_PLAY && sbp_legal(a) > 0;
}

// encodeActionRequest(gid, encodeAction(move)). Returns the length.
static int sbp_request(const BhAd *a, const LegalMove *m, uint8_t *out, int cap) {
    int gl = (int)strlen(a->gid), n = m->n_cards, k = 0;
    if (m->type == MOVE_PICKUP || m->type == MOVE_GOOD) n = 0;
    if (4 + gl + 2 * n > cap) return -1;
    out[k++] = SBP_REQ_FMT;
    out[k++] = (uint8_t)gl;
    memcpy(out + k, a->gid, (size_t)gl);
    k += gl;
    _Static_assert(MOVE_ATTACK == AWIRE_ATTACK && MOVE_COVER == AWIRE_COVER && MOVE_PASS == AWIRE_PASS &&
                   MOVE_PICKUP == AWIRE_PICKUP && MOVE_GOOD == AWIRE_GOOD, "the legal move kinds are the awire kinds");
    out[k++] = (uint8_t)m->type;
    out[k++] = (uint8_t)n;
    for (int i = 0; i < n; i++) out[k++] = wire_from_card(m->cards[i]);
    if (m->type == MOVE_COVER)
        for (int i = 0; i < n; i++) out[k++] = wire_from_card(m->attack_cards[i]);
    return k;
}

// The answer of a move, as the core counts it.
static void sbp_answer(BhAd *a, int st) {
    const uint8_t *b = a->sb.body;
    if (st == 200 && a->sb.body_len >= 7 && b[0] == SBP_RESP_FMT) {
        uint32_t v = sbp_u32(b + 3);
        if (b[1] == SBP_APPLIED) bh_note_ack(a->sb.seat, 1, 0, 0, 0, v);
        else bh_note_ack(a->sb.seat, 0, 1, b[1], b[2], v);   // REJECTED, or MOOT (a no-op)
        return;
    }
    if (st == 200) bh_note_err(a->sb.seat, "envelope", (int)a->sb.body_len);
    if (st >= 500 || st == 0) bh_note_err(a->sb.seat, "http", st);
    bh_note_ack(a->sb.seat, 0, 1, 0, st, 0);
}

int ad_move(BhAd *a) {
    int n = sbp_legal(a);
    if (n <= 0) return 0;
    const LegalMove *m = &a->lm.moves[rng_u32(a->sb.rng) % (uint32_t)n];
    uint8_t req[300];
    int k = sbp_request(a, m, req, (int)sizeof req);
    if (k < 0) return 0;
    sbp_answer(a, sbp_fn(a, "action", "application/octet-stream", req, (size_t)k));
    return 1;
}

void ad_leave(BhAd *a) {
    sbp_reset(a);
    a->gid[0] = 0;
}

void ad_free(BhAd *a) {
    sb_rt_report(&a->sb, "packed");
    sb_free(&a->sb);
    free(a);
}
