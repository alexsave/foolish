// ad_ws.c - the bench-history adapter for the VM milestones (#391 on): HTTP
// requests and the GET /ws stream with binary netwire frames, through the
// kernel client of the milestone's own commit (netclient, client_table, awire,
// ask), over the harness's own transport (bh_net.c). It is p3load3.c's loop (c_base/bench/
// nano), one seat a process.
//
// netclient.c keeps its state in file-scope statics: one client a process.
// bh_core.c runs each seat in its own process, so the milestone's kernel client
// is linked as it is (build_client.sh checks each file against the commit).
//
// THE ERAS. BH_DELTA (set by the build when the milestone's client_table.h has
// client_delta_attach, #407/#408 on): a cast can be a delta, rebuilt on the
// board the slot kept, so the seat attaches a ClientDelta and hands the kept
// board to client_cast_open. Before it, client_cast_open takes no board.
//
// THE STREAM. The netclient names the stream's path (nc_req_stream) and owns
// every byte on it; this file only frames them. BH_STREAM_PROTO is the
// WebSocket subprotocol to offer: none for /ws (#391 on), "mqtt" for M3's
// /mqtt, where the netclient's bytes are MQTT 3.1.1 packets (ad_mqtt.c).
#include "bh.h"
#include "bh_rand.h"

#include "net/ws.h"
#include "util/clock.h"
#include "bh_net.h"

#include "ask.h"
#include "awire.h"
#include "client_table.h"
#include "evwire.h"
#include "netclient.h"
#include "netwire.h"

#include <errno.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <unistd.h>

#ifndef BH_STREAM_PROTO
#define BH_STREAM_PROTO NULL
#define BH_AD_NAME (BH_DELTA ? "ws-netwire-delta" : "ws-netwire")
#endif

#ifndef BH_DELTA
#error "BH_DELTA must be 0 or 1 (scripts/build_client.sh sets it from the milestone's client_table.h)"
#endif

#define BODY_MAX (1 << 20)
#define WSIN_MAX (1 << 18)

struct BhAd {
    int seat;
    BnTarget net, st;               // st: the stream's (bn_stream_target)
    const char *spath;              // the stream's path when the environment sets it, else NULL
    char extra[160];
    uint64_t *rng;
    BnConn *http, *ws;
    uint8_t *body;
    int body_len;
    uint8_t *wsin;
    size_t wsn;
    ClientSlot slot;
    ClientTable c;
#if BH_DELTA
    ClientDelta delta;
    uint8_t board[CLIENT_BOARD_KEEP_MAX];
#endif
    uint8_t ident[4096];
    LegalMoves moves;
    char gid[NW_GID_MAX + 1];
    int have, creator, ready_sent, failed;
    uint32_t can_v;                   // the version can_move was worked out for
    int can_have, can;
};

const char *ad_name(void) { return BH_AD_NAME; }

// ---- HTTP: one kept-alive connection ----
static int send_req(BhAd *a, const NcRequest *q) {
    a->body_len = 0;
    char path[NC_PATH_MAX + 1], headers[NC_AUTH_MAX + 256];
    memcpy(path, q->path, q->path_len);
    path[q->path_len] = 0;
    int h = 0;
    if (q->auth_len) h += snprintf(headers + h, sizeof headers - (size_t)h, "Authorization: %.*s\r\n", (int)q->auth_len, q->auth);
    if (q->method == NC_POST) h += snprintf(headers + h, sizeof headers - (size_t)h, "Content-Type: application/octet-stream\r\n");
    snprintf(headers + h, sizeof headers - (size_t)h, "Connection: keep-alive\r\n");
    for (int attempt = 0; attempt < 2; attempt++) {
        if (!a->http) a->http = bn_open(&a->net);
        if (!a->http) { bh_note_err(a->seat, "connect", errno); return 0; }
        size_t n = 0;
        int close_after = 0;
        int st = bn_request(a->http, &a->net, q->method == NC_GET ? "GET" : "POST", path, headers, q->body, q->body_len,
                            120000, a->body, BODY_MAX, &n, &close_after);
        if (st < 0) { bn_close(a->http); a->http = NULL; continue; }
        if (st >= 400 && st != 409) bh_note_err(a->seat, "http", st);
        if (close_after) { bn_close(a->http); a->http = NULL; }
        a->body_len = (int)n;
        return st;
    }
    bh_note_err(a->seat, "http_io", 0);
    return 0;
}

// ---- the stream ----
// A masked client frame, the mask from the seat's stream (bh_rand.h).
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
static void stream_flush(BhAd *a) {
    for (const NcOut *o; (o = nc_stream_next(cb_now_ms()));) ws_send(a, CB_WS_OP_BIN, o->bytes, o->len);
}
static int stream_open(BhAd *a) {
    const NcRequest *q = nc_req_stream();
    char path[NC_PATH_MAX + 1];
    memcpy(path, q->path, q->path_len);
    path[q->path_len] = 0;
    a->ws = bn_ws_open(&a->st, a->spath ? a->spath : path, BH_STREAM_PROTO);
    a->wsn = 0;
    if (!a->ws) { bh_note_err(a->seat, "stream_open", 0); return -1; }
    nc_stream_opened(cb_now_ms());
    stream_flush(a);
    return 0;
}

// ---- the table ----
static int adopt_env(BhAd *a, const uint8_t *p, int n) {
    client_init(&a->c, &a->slot);
#if BH_DELTA
    client_delta_attach(&a->c, &a->delta);
#endif
    if (client_adopt_envelope(&a->c, p, n) < 0) { bh_note_err(a->seat, "envelope", n); return 0; }
    a->have = 1;
    return 1;
}
static int apply_cast(BhAd *a, const uint8_t *p, int n) {
    if (!a->have) return 0;
    int il = client_identity(&a->c, a->ident, sizeof a->ident);
    if (il < 0) il = 0;
#if BH_DELTA
    int bl = client_board_keep(&a->c, a->board, sizeof a->board);
    if (bl < 0) bl = 0;
    int cor = client_cast_open(&a->c, p, n, a->ident, il, a->board, bl);
#else
    int cor = client_cast_open(&a->c, p, n, a->ident, il);
#endif
    if (cor < 0) {
        // The table cannot open this cast (a delta it cannot rebuild, a gap):
        // fetch the game, as the web host does. Counted apart from errors.
        bh_note_err(a->seat, "cast_refetch", cor);
        // The client has handed this version out already; forget that, or the
        // answer comes back stale and is never adopted.
        nc_gate_reset(a->gid, (int)strlen(a->gid));
        NcIntent in;
        memset(&in, 0, sizeof in);
        in.kind = NC_DO_OPEN_GAME;
        in.flag = 1;   // the board this seat holds is of no use
        in.gid_len = (uint8_t)strlen(a->gid);
        memcpy(in.gid, a->gid, in.gid_len);
        if (!nc_do(&in, cb_now_ms())) bh_note_err(a->seat, "intent_refused", NC_DO_OPEN_GAME * 1000 + nc_error()->why);
        return 0;
    }
    while (client_push_next(&a->c) == 1) {}
    client_push_final(&a->c);
    return 1;
}

static void read_events(BhAd *a) {
    size_t gl = strlen(a->gid);
    for (int i = 0;; i++) {
        const NcEvent *e = nc_event(i);
        if (!e) break;
        if (!gl || e->gid_len != gl || memcmp(e->gid, a->gid, gl) != 0) continue;
        // A receipt is a board the seat now holds: a cast it could not open is
        // received when the refetched view lands.
        int held = 0;
        if (e->kind == NC_EV_VIEW && e->payload_len) held = adopt_env(a, nc_event_payload(i), (int)e->payload_len);
        else if (e->kind == NC_EV_CAST && e->payload_len) held = apply_cast(a, nc_event_payload(i), (int)e->payload_len);
        if (held) bh_note_recv(a->seat, a->c.view.version);
    }
}

static void on_done(BhAd *a, const NcDone *d, const uint8_t *body) {
    switch (d->kind) {
    case NC_DO_CREATE:
        if (d->why) { bh_note_err(a->seat, "create", d->why); a->failed = 1; break; }
        snprintf(a->gid, sizeof a->gid, "%.*s", (int)d->gid_len, d->gid);
        break;
    case NC_DO_ASK:
        if (d->why) bh_note_err(a->seat, "ask", d->why);
        break;
    case NC_DO_PLAY:
        bh_note_ack(a->seat, d->why == 0 && d->action_status == TABLE_STATUS_APPLIED, d->why, d->action_status, d->code, d->version);
        break;
    default:
        if (d->why) { bh_note_err(a->seat, "intent", d->kind * 1000 + d->why); a->failed = 1; }
        break;
    }
    if (body && d->a_len && !d->stale && d->kind != NC_DO_PLAY && adopt_env(a, body + d->a_off, (int)d->a_len) && a->gid[0])
        bh_note_recv(a->seat, a->c.view.version);
}

// Sends every request the pump has, feeding the answers back.
static void pump(BhAd *a) {
    for (const NcRequest *q; (q = nc_next_request(cb_now_ms()));) {
        uint32_t id = q->id;
        int st = send_req(a, q);
        const NcDone *d = nc_on_response(id, st, a->body, a->body_len, cb_now_ms());
        read_events(a);
        if (d) on_done(a, d, a->body);
    }
    for (const NcDone *d; (d = nc_next_done());) on_done(a, d, NULL);
    stream_flush(a);
}

// Every whole frame in the seat's input, in order: a frame's payload goes to
// the netclient whole, and the netclient joins what one frame carries to the
// next (an MQTT packet may span messages, and one message may carry several).
static void ws_frames(BhAd *a) {
    size_t off = 0;
    for (;;) {
        cb_ws_frame f;
        int n = cb_ws_frame_parse(a->wsin + off, a->wsn - off, WSIN_MAX, &f);
        if (n < 0) { bh_note_err(a->seat, "ws_frame", n); a->wsn = 0; return; }
        if (n == 0) break;
        const uint8_t *pl = a->wsin + off + f.header_len;
        if (f.opcode == CB_WS_OP_PING) ws_send(a, CB_WS_OP_PONG, pl, (size_t)f.len);
        else if (f.opcode == CB_WS_OP_TEXT || f.opcode == CB_WS_OP_BIN) {
            nc_stream_in(pl, (int)f.len, f.opcode == CB_WS_OP_TEXT, cb_now_ms());
            read_events(a);
            for (const NcDone *d; (d = nc_next_done());) on_done(a, d, NULL);   // an action answered on the socket
        }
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
        nc_stream_closed(cb_now_ms());
        stream_open(a);
        return;
    }
    a->wsn += (size_t)r;
    ws_frames(a);
}

static int submit(BhAd *a, int kind, const void *bytes, int n, int64_t intent) {
    NcIntent in;
    memset(&in, 0, sizeof in);
    in.kind = (uint8_t)kind;
    if (a->gid[0] && kind != NC_DO_CREATE) { in.gid_len = (uint8_t)strlen(a->gid); memcpy(in.gid, a->gid, in.gid_len); }
    if (n > 0) { in.bytes_len = (uint16_t)n; memcpy(in.bytes, bytes, (size_t)n); }
    in.intent = intent;
    if (!nc_do(&in, cb_now_ms())) { bh_note_err(a->seat, "intent_refused", kind * 1000 + nc_error()->why); return 0; }
    return 1;
}
static void submit_ask(BhAd *a, int kind) {
    TableAsk q;
    memset(&q, 0, sizeof q);
    q.kind = (uint8_t)kind;
    q.gid_len = (uint8_t)strlen(a->gid);
    memcpy(q.gid, a->gid, q.gid_len);
    uint8_t body[ASK_BYTES_MAX];
    int n = ask_encode(&q, body, sizeof body);
    submit(a, NC_DO_ASK, body, n, -1);
}

// A legal move other than a wait, as the kernel's wire, starting the search at
// START (the seat's stream picks it when it moves; 0 to only ask whether one exists).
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
    BhAd *a = calloc(1, sizeof *a);
    if (!a) return NULL;
    a->seat = seat;
    a->net.host = net->host;
    a->net.port = net->port;
    a->net.tls = net->tls;
    a->net.ca_file = net->ca_file;
    a->net.seat = seat;
    // Production's origin refuses a request without CloudFront's secret header.
    // Through CloudFront the edge adds it; a box that goes direct sends it itself.
    a->net.extra = "";
    if (net->origin_secret && net->origin_secret[0]) {
        snprintf(a->extra, sizeof a->extra, "X-Cbase-Origin: %s\r\n", net->origin_secret);
        a->net.extra = a->extra;
    }
    a->spath = bn_stream_target(&a->net, &a->st);
    a->rng = rng;
    a->http = a->ws = NULL;
    a->body = malloc(BODY_MAX);
    a->wsin = malloc(WSIN_MAX);
    if (!a->body || !a->wsin) { free(a->body); free(a->wsin); free(a); return NULL; }
    nc_reset();          // this process's one client
    nc_set_boards(0);    // the web model: casts applied by the client table
    return a;
}

int ad_sign_up(BhAd *a, const char *name) {
    NcIntent in;
    memset(&in, 0, sizeof in);
    in.kind = NC_DO_SIGN_UP;
    in.name_len = (uint8_t)strlen(name);
    memcpy(in.name, name, in.name_len);
    in.password_len = 14;
    memcpy(in.password, "bh-pass-123456", 14);
    // A burst of sign-ups can overflow a small listen backlog (macOS caps it
    // at kern.ipc.somaxconn): a sign-up that did not connect tries again.
    for (int tries = 0; tries < 5 && !nc_session_info()->signed_in; tries++) {
        if (tries) poll(NULL, 0, 200 * tries);
        nc_do(&in, cb_now_ms());
        pump(a);
    }
    if (!nc_session_info()->signed_in) {
        bh_note_err(a->seat, "sign_up", nc_error()->why * 1000 + nc_error()->status);
        return -1;
    }
    return stream_open(a);
}

static void reset_game(BhAd *a) {
    a->have = a->ready_sent = a->failed = 0;
    a->can_have = 0;
}

int ad_create(BhAd *a, char *gid, int cap) {
    reset_game(a);
    a->creator = 1;
    a->gid[0] = 0;
    if (!submit(a, NC_DO_CREATE, NULL, 0, -1)) return -1;
    pump(a);
    if (!a->gid[0]) return -1;
    nc_stream_sub(NW_SUB_GAME, a->gid, (int)strlen(a->gid));
    stream_flush(a);
    snprintf(gid, (size_t)cap, "%s", a->gid);
    return 0;
}

int ad_join(BhAd *a, const char *gid) {
    reset_game(a);
    a->creator = 0;
    snprintf(a->gid, sizeof a->gid, "%s", gid);
    nc_gate_reset(a->gid, (int)strlen(a->gid));
    nc_stream_sub(NW_SUB_GAME, a->gid, (int)strlen(a->gid));
    stream_flush(a);
    submit_ask(a, ASK_JOIN);
    pump(a);
    return a->failed ? -1 : 0;
}

void ad_poll(BhAd *a, int timeout_ms, int *status, uint32_t *version, int *can_move) {
    int due = nc_due_ms(cb_now_ms());
    int to = timeout_ms;
    if (due >= 0 && due < to) to = due;
    if (to < 0) to = 0;
    if (a->ws) {
        // TLS may hold decrypted bytes that poll() cannot see.
        struct pollfd p = { bn_fd(a->ws), POLLIN, 0 };
        if (bn_pending(a->ws) > 0 || poll(&p, 1, to) > 0) stream_read(a);
    } else if (to > 0) {
        poll(NULL, 0, to);
        stream_open(a);
    }
    pump(a);
    // The lobby: every seat readies a full table (the table deals when all are ready).
    if (a->have && a->c.view.status != GAME_STATUS_PLAYING && a->c.view.status != GAME_STATUS_GAME_OVER &&
        !a->ready_sent && a->c.view.num_players >= 2) {
        a->ready_sent = 1;
        submit_ask(a, ASK_START);
        pump(a);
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

int ad_move(BhAd *a) {
    uint8_t w[64];
    int n = legal_wire(a, w, sizeof w, 1);
    if (n <= 0) return 0;
    if (!submit(a, NC_DO_PLAY, w, n, a->c.view.version)) return -1;
    pump(a);
    return 1;
}

void ad_leave(BhAd *a) {
    if (a->gid[0]) nc_stream_unsub(NW_SUB_GAME, a->gid, (int)strlen(a->gid));
    stream_flush(a);
    reset_game(a);
    a->gid[0] = 0;   // a late push of the old game is no longer this seat's
}

void ad_free(BhAd *a) {
    bn_close(a->http);
    bn_close(a->ws);
    free(a->body);
    free(a->wsin);
    free(a);
}
