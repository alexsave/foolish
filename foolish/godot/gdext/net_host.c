// net_host.c - see net_host.h.
#include "net_host.h"
#include "table.h"

#include "foolish_bridge.h"
#include "netclient.h"
#include "server_lists.h"

#include <string.h>
#include <time.h>

static const NcRequest *g_req;     // the last request, good until the next call to the client
static char g_gid[NW_GID_MAX + 1];

static int64_t now_ms(void) {
    struct timespec t;
    timespec_get(&t, TIME_UTC);
    return (int64_t)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

static int put_text(const char *p, int n, char *out, int cap) {
    if (!out || cap <= 0) return 0;
    if (n > cap - 1) n = cap - 1;
    memcpy(out, p, (size_t)n);
    out[n] = 0;
    return n;
}

static void name_game(const char *gid, int n) { put_text(gid, n, g_gid, (int)sizeof g_gid); }

uint32_t nh_do(int kind, const char *gid, const uint8_t *bytes, int n, int flag) {
    NcIntent in;
    memset(&in, 0, sizeof in);
    const size_t gl = gid ? strlen(gid) : 0;
    if (gl > sizeof in.gid || n < 0 || n > (int)sizeof in.bytes) return 0;
    in.kind = (uint8_t)kind;
    in.flag = (uint8_t)flag;
    in.gid_len = (uint8_t)gl;
    if (gl) memcpy(in.gid, gid, gl);
    in.bytes_len = (uint16_t)n;
    if (n) memcpy(in.bytes, bytes, (size_t)n);
    in.intent = -1;
    return nc_do(&in, now_ms());
}

uint32_t nh_sign(int kind, const char *name, const char *password) {
    NcIntent in;
    memset(&in, 0, sizeof in);
    const size_t nl = strlen(name), pl = strlen(password);
    if (nl > sizeof in.name || pl > sizeof in.password) return 0;
    in.kind = (uint8_t)kind;
    in.name_len = (uint8_t)nl;
    memcpy(in.name, name, nl);
    in.password_len = (uint8_t)pl;
    memcpy(in.password, password, pl);
    in.intent = -1;
    return nc_do(&in, now_ms());
}

uint32_t nh_next(int *post) {
    g_req = nc_next_request(now_ms());
    if (!g_req) return 0;
    *post = g_req->method == NC_POST;
    return g_req->id;
}

const uint8_t *nh_body(int *n) {
    *n = g_req ? g_req->body_len : 0;
    return g_req ? g_req->body : NULL;
}

static int put_done(const NcDone *d, const uint8_t *body, int32_t *out, int cap) {
    if (!d || cap < NH_ANSWER_INTS) return 0;
    int rows = d->n_rows, shown = 0;
    if (d->why == 0 && d->a_len > 0 && d->kind != NC_DO_REPLAY)
        shown = fb_apply_envelope(body + d->a_off, (int)d->a_len, d->version);
    if (d->why == 0 && d->list_kind) rows = fl_load(d->list_kind, body, (int)d->b_len);
    name_game(d->gid, d->gid_len);
    out[0] = (int32_t)d->ticket;
    out[1] = d->why;
    out[2] = d->action_status == TABLE_STATUS_REJECTED ? d->reject_code : d->code;
    out[3] = d->status;
    out[4] = d->action_status;
    out[5] = rows;
    out[6] = shown;
    return NH_ANSWER_INTS;
}

int nh_answer(uint32_t id, int status, const uint8_t *body, int len, int32_t *out, int cap) {
    const NcDone *d = nc_on_response(id, status, body, len, now_ms());
    if (!d) return 0;
    NcDone kept = *d;
    if (kept.list_kind) kept.b_len = (uint32_t)len;   // a list is the whole body
    return put_done(&kept, body, out, cap);
}

int nh_done(int32_t *out, int cap) { return put_done(nc_next_done(), NULL, out, cap); }

void nh_opened(void) { nc_stream_opened(now_ms()); }
int  nh_closed(void) { return nc_stream_closed(now_ms()); }
void nh_in(const uint8_t *frame, int len, int is_text) { nc_stream_in(frame, len, is_text, now_ms()); }

int nh_out(const uint8_t **p) {
    const NcOut *o = nc_stream_next(now_ms());
    if (!o) return 0;
    *p = o->bytes;
    return o->len ? o->len : -1;
}

int nh_hear(int what, const char *gid, int on) {
    const int n = (int)strlen(gid);
    return on ? nc_stream_sub(what, gid, n) : nc_stream_unsub(what, gid, n);
}

int nh_event(int i, int32_t *out, int cap) {
    const NcEvent *e = nc_event(i);
    if (!e || cap < 5) return 0;
    name_game(e->gid, e->gid_len);
    // A view of my list of games is the dashboard's, but for the one that says my seat is gone.
    const int listed = e->what == NW_SUB_GAMES && e->payload_len > 0;
    const int mine = e->gid_len > 0 && !listed && fb_on_board(g_gid);
    out[0] = e->kind;
    out[1] = e->what;
    out[2] = mine;
    if (!mine) return 3;
    if (e->kind == NC_EV_CAST) {
        const int n = fb_apply_cast(nc_event_payload(i), (int)e->payload_len, e->version, out + 3, cap - 3);
        if (n >= 0) return 3 + n;
    } else if (e->kind == NC_EV_VIEW) {
        if (e->payload_len && fb_apply_envelope(nc_event_payload(i), (int)e->payload_len, e->version)) {
            out[3] = out[4] = 0;   // a new board, and no card flies
            return 5;
        }
    } else {
        return 3;
    }
    out[3] = -1;   // the seat is gone, or the board refused it: read the game again
    return 4;
}

void nh_reset(void) { g_req = NULL; nc_reset(); }

int nh_text(int which, char *out, int cap) {
    const NcSessionInfo *s = nc_session_info();
    switch (which) {
        case NH_TEXT_PATH:     return g_req ? put_text(g_req->path, g_req->path_len, out, cap) : put_text("", 0, out, cap);
        case NH_TEXT_AUTH:     return g_req ? put_text(g_req->auth, g_req->auth_len, out, cap) : put_text("", 0, out, cap);
        case NH_TEXT_USER_ID:  return put_text(s->user_id, s->user_id_len, out, cap);
        case NH_TEXT_USERNAME: return put_text(s->username, s->username_len, out, cap);
        case NH_TEXT_GID:      return put_text(g_gid, (int)strlen(g_gid), out, cap);
        case NH_TEXT_STREAM_PATH: {
            const NcRequest *r = nc_req_stream();
            return put_text(r->path, r->path_len, out, cap);
        }
        default:               return put_text("", 0, out, cap);
    }
}

int nh_session(int status, const uint8_t *body, int len, int32_t *out) {
    out[0] = nc_session_read(status, body, len);
    out[1] = out[0] ? nc_error()->code : 0;
    return 2;
}

int nh_bearer(char *out, int cap) {
    // Any request of the user carries it; this one is built and not sent.
    const NcRequest *r = nc_req_games(now_ms());
    return r && !r->is_refresh ? put_text(r->auth, r->auth_len, out, cap) : put_text("", 0, out, cap);
}
