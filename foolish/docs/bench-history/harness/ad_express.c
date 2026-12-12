// ad_express.c - the bench-history adapter for M-6 (commit e4245f12e, 2025-06-26): the
// old Express + ws server of textVersion/network. Moves go over HTTP (POST, JSON,
// port 3009) and pushes come over a ws server (port 3001) on one socket a seat.
// One seat a process, over the harness's own transport (bh_net.c). JSON is
// allowed in this file only: the server speaks nothing else. The parser here
// is the minimum: a token array, no copies, no escapes decoded.
//
// THE ROUTES (all POST, body JSON, reply JSON; a refusal is HTTP 400 {"error":...}):
//   /login  {name}                       -> {name, player_id}
//   /create {player_id}                  -> {game_id, game: lobby view}
//   /join   {player_id, game_id}         -> {game_id, game: lobby view}
//   /start  {player_id, game_id}         -> {game_id, game: lobby view}; the game deals when 2+ seats are ready
//   /status /attack /cover /pass /pickup /good {player_id, game_id, ...} -> {game_id, game: personal view}
//   attack/pass: cards [{suit,value}]; cover: cover_cards, attack_cards (one pair a move here)
// The ws: the seat sends {"type":"websocket_connect","player_id":ID}; the server
// sends {"type":"welcome",...} and, from a 1 s timer, wrapped events
// {game_id, message:{type, message, game, ...}} to both seats of the game (and
// {user_id, message:{...game}} to one seat: ignored, see on_message). `game` is the personal view when the
// game runs, the lobby view when it waits. Other messages (player_refilled,
// flipped_card, ...) are sent at once, bare, with no view: this adapter ignores them.
//
// THE GAME. The creator creates and readies (/start) at once; the joiner joins
// and readies, which deals. The joiner then fetches /status. The creator hears of
// the deal from the game_started push. A move comes from the seat's view: the
// legal moves are listed (attack, cover, pass, pickup, good) and the seat's
// stream picks one (bh_rand.h). /good is a legal move only for a seat that holds
// a card that can still be added (and the flipped card still exists: the server's /good
// throws without it); when nobody can add, the server's own timer (5 to 25 s) ends the round. The game is over when both hand_length are 0 and the
// deck is back at 36 (check_win), or when a lobby view comes after the deal.
//
// THE MATCHING RULE (what a move's push is). The server has no move counter.
// A move's version is the place of the state it made in the game's HISTORY, a
// file BH_HIST/<gid> of 17-byte lines, "<fp>\n", fp = 16 hex digits of an FNV-1a
// 64 of the PUBLIC view (status, deck_length, flipped, firstAttacker,
// currentlyAttacked, the table, each player's hand_length and status; every
// state of the end is one fp, "over"). Both seats of a game share the file:
//   - a seat's move, when answered, takes the view of the answer: if one of the last
//     two lines is that fp, its number; else the fp is appended (flock) and its number
//     is the line count. That number is v_after of the move (bh_note_ack).
//   - a ws push that carries a view takes the LATEST line with that fp; an fp not in
//     the file (a state that the server's timer made, or the answer not yet written by
//     the mover) is appended.
//     bh_note_recv(seat, number) then records the receipt (R). The mover's own answer
//     and a /status fetch are not receipts: only ws pushes are.
// bh-merge then takes, for each applied move, the first receipt of the other seat
// with a number >= v_after: that is the first push to the opponent that holds the
// move's state or a later one (the server sends the state at the tick, so a push
// can carry two moves). The seat's board version for the core (ad_poll) is its own
// counter, up from one when the held public view or the seat's hand changes.
// Two limits. A state that comes back (a cycle in the end game) has the fp of an
// earlier line; a push of it is read as the latest line with that fp. A mover whose
// append comes late (the CPUs are full) takes a line after the opponent's later state,
// so its push can be matched one push late.
// The seat's own board is taken by another rule: a push of the public view that the
// seat's last move was made on is older than the answer it holds, and is not taken.
// A lobby view ("waiting") is the end of the game only after a personal push of the
// game: the server can send a lobby view before the deal that the joiner reads after
// it has fetched its hand.
//
// Counting. A 400 answer is a REFUSAL (bh_note_ack applied 0, why 1, code from the
// error text, see refusal_code). A connection failure or a 5xx is an ERROR
// (bh_note_err, ad_move returns -1). Ports: the server's two ports are 8 apart
// (3009 and 3001); BH_WS_PORT overrides the ws port.
// Through a front door (the AWS trip's CloudFront arm) both go to one host on 443
// with TLS (-S): BH_WS_PORT=443, and BH_WS_PATH (for example /ws) is the path the
// front door sends to the ws origin. The ws server takes any path; the default is "/".
#include "bh.h"
#include "bh_net.h"
#include "bh_rand.h"

#include <ctype.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>

#define BODY_MAX (1 << 18)
#define WSIN_MAX (1 << 18)
#define TOK_MAX 4096
#define HIST_LINE 17
#define HIST_READ (HIST_LINE * 4096)
#define DECK_FULL_MIN 1
#define MOVER_LINES 2
#define FNV0 0xcbf29ce484222325ull

// ---- JSON: tokens over the text ----
typedef struct { char t; int s, e, nx; } Tok;   // t: o a s p; [s,e) the text; nx: the token after this subtree

static int jscan(const char *js, int len, int *pos, Tok *tk, int *nt, int cap) {
    while (*pos < len && isspace((unsigned char)js[*pos])) (*pos)++;
    if (*pos >= len || *nt >= cap) return -1;
    int me = (*nt)++;
    char c = js[*pos];
    tk[me].s = *pos;
    if (c == '{' || c == '[') {
        tk[me].t = c == '{' ? 'o' : 'a';
        (*pos)++;
        for (;;) {
            while (*pos < len && isspace((unsigned char)js[*pos])) (*pos)++;
            if (*pos >= len) return -1;
            if (js[*pos] == (c == '{' ? '}' : ']')) { (*pos)++; break; }
            if (js[*pos] == ',') { (*pos)++; continue; }
            if (c == '{') {
                if (js[*pos] != '"' || jscan(js, len, pos, tk, nt, cap) < 0) return -1;
                while (*pos < len && isspace((unsigned char)js[*pos])) (*pos)++;
                if (*pos >= len || js[*pos] != ':') return -1;
                (*pos)++;
            }
            if (jscan(js, len, pos, tk, nt, cap) < 0) return -1;
        }
    } else if (c == '"') {
        tk[me].t = 's';
        (*pos)++;
        tk[me].s = *pos;
        while (*pos < len && js[*pos] != '"') *pos += js[*pos] == '\\' ? 2 : 1;
        if (*pos >= len) return -1;
        tk[me].e = *pos;
        (*pos)++;
        tk[me].nx = *nt;
        return me;
    } else {
        tk[me].t = 'p';
        while (*pos < len && !strchr(",]} \t\r\n", js[*pos])) (*pos)++;
    }
    tk[me].e = *pos;
    tk[me].nx = *nt;
    return me;
}

static int jparse(const char *js, int len, Tok *tk) {
    int pos = 0, nt = 0;
    return jscan(js, len, &pos, tk, &nt, TOK_MAX) < 0 ? -1 : nt;
}

static int jkey(const char *js, const Tok *tk, int obj, const char *key) {
    if (obj < 0 || tk[obj].t != 'o') return -1;
    size_t kl = strlen(key);
    for (int i = obj + 1; i < tk[obj].nx;) {
        int v = i + 1;
        if ((size_t)(tk[i].e - tk[i].s) == kl && memcmp(js + tk[i].s, key, kl) == 0) return v;
        i = tk[v].nx;
    }
    return -1;
}
static int jat(const Tok *tk, int arr, int n) {
    if (arr < 0 || tk[arr].t != 'a') return -1;
    int i = arr + 1;
    for (; n > 0 && i < tk[arr].nx; n--) i = tk[i].nx;
    return i < tk[arr].nx ? i : -1;
}
static int jlen(const Tok *tk, int arr) {
    int n = 0;
    if (arr < 0 || tk[arr].t != 'a') return 0;
    for (int i = arr + 1; i < tk[arr].nx; i = tk[i].nx) n++;
    return n;
}
static long jnum(const char *js, const Tok *tk, int i, long dflt) {
    if (i < 0 || tk[i].t != 'p' || tk[i].e - tk[i].s > 20) return dflt;
    char b[24];
    memcpy(b, js + tk[i].s, (size_t)(tk[i].e - tk[i].s));
    b[tk[i].e - tk[i].s] = 0;
    char *end;
    long v = strtol(b, &end, 10);
    return *end ? dflt : v;
}
static int jnull(const char *js, const Tok *tk, int i) { return i < 0 || (tk[i].t == 'p' && js[tk[i].s] == 'n'); }
static int jstr(const char *js, const Tok *tk, int i, char *out, size_t cap) {
    if (i < 0 || tk[i].t != 's') return 0;
    size_t n = (size_t)(tk[i].e - tk[i].s);
    if (n >= cap) n = cap - 1;
    memcpy(out, js + tk[i].s, n);
    out[n] = 0;
    return 1;
}

// ---- the view ----
typedef struct { int suit, value; } Card;
typedef struct { Card a, d; int has_d; } Battle;
#define HAND_MAX 40
#define TABLE_MAX 20
typedef struct {
    int full;           // a personal view (it has self): 0 a lobby view
    int over;           // the end of a game (see the header)
    char status[24];
    int deck, has_flipped, first, cur, power, me;
    Card flipped;
    int np, hl[2];
    char pstat[2];      // the first letter of each player's status
    int ntable;
    Battle table[TABLE_MAX];
    int nhand;
    Card hand[HAND_MAX];
    uint64_t fp, board;  // the public view, and that with the seat's hand
} View;

static uint64_t fnv(uint64_t h, const void *p, size_t n) {
    const unsigned char *b = p;
    for (size_t i = 0; i < n; i++) h = (h ^ b[i]) * 0x100000001b3ull;
    return h;
}
static uint64_t fnv_int(uint64_t h, long v) { return fnv(h, &v, sizeof v); }
// Every state at the end of a game has this fp, a lobby view after the deal included.
static uint64_t over_fp(void) { return fnv(FNV0, "over", 4); }

static int jcard(const char *js, const Tok *tk, int i, Card *c) {
    int s = jkey(js, tk, i, "suit"), v = jkey(js, tk, i, "value");
    if (s < 0 || v < 0) return 0;
    c->suit = (int)jnum(js, tk, s, -1);
    c->value = (int)jnum(js, tk, v, -1);
    return 1;
}

// Reads the view at token G. 0 if it is not a view.
static int view_read(const char *js, const Tok *tk, int g, View *v) {
    memset(v, 0, sizeof *v);
    if (g < 0 || tk[g].t != 'o') return 0;
    if (!jstr(js, tk, jkey(js, tk, g, "status"), v->status, sizeof v->status)) return 0;
    int pl = jkey(js, tk, g, "players");
    v->np = jlen(tk, pl);
    if (v->np > 2) v->np = 2;
    int self = jkey(js, tk, g, "self");
    v->full = self >= 0;
    char sid[24] = "";
    if (v->full) {
        jstr(js, tk, jkey(js, tk, self, "id"), sid, sizeof sid);
        int h = jkey(js, tk, self, "hand");
        v->nhand = jlen(tk, h);
        if (v->nhand > HAND_MAX) return 0;
        for (int i = 0; i < v->nhand; i++)
            if (!jcard(js, tk, jat(tk, h, i), &v->hand[i])) return 0;
    }
    v->me = -1;
    int zero = v->np > 0;
    for (int i = 0; i < v->np; i++) {
        int p = jat(tk, pl, i);
        char id[24] = "", st[16] = "";
        jstr(js, tk, jkey(js, tk, p, "id"), id, sizeof id);
        jstr(js, tk, jkey(js, tk, p, "status"), st, sizeof st);
        v->pstat[i] = st[0];
        if (v->full && strcmp(id, sid) == 0) v->me = i;
        if (v->full) {
            v->hl[i] = (int)jnum(js, tk, jkey(js, tk, p, "hand_length"), -1);
            if (v->hl[i] != 0) zero = 0;
        }
    }
    uint64_t h = FNV0;
    if (!v->full) {
        for (int i = 0; i < v->np; i++) h = fnv_int(h, v->pstat[i]);
        h = fnv(h, v->status, strlen(v->status));
        v->fp = v->board = h;
        return 1;
    }
    if (v->me < 0) return 0;
    v->deck = (int)jnum(js, tk, jkey(js, tk, g, "deck_length"), -1);
    int fl = jkey(js, tk, g, "flipped");
    v->has_flipped = !jnull(js, tk, fl) && jcard(js, tk, fl, &v->flipped);
    v->first = (int)jnum(js, tk, jkey(js, tk, g, "firstAttacker"), 0);
    v->cur = (int)jnum(js, tk, jkey(js, tk, g, "currentlyAttacked"), 0);
    v->power = (int)jnum(js, tk, jkey(js, tk, g, "powerSuit"), 0);
    int tb = jkey(js, tk, g, "table");
    v->ntable = jlen(tk, tb);
    if (v->ntable > TABLE_MAX) return 0;
    for (int i = 0; i < v->ntable; i++) {
        int b = jat(tk, tb, i), d = jkey(js, tk, b, "defense");
        if (!jcard(js, tk, jkey(js, tk, b, "attack"), &v->table[i].a)) return 0;
        v->table[i].has_d = !jnull(js, tk, d) && jcard(js, tk, d, &v->table[i].d);
    }
    v->over = zero && v->deck >= DECK_FULL_MIN;
    if (v->over) { v->fp = v->board = over_fp(); return 1; }
    h = fnv(h, v->status, strlen(v->status));
    h = fnv_int(h, v->deck);
    h = fnv_int(h, v->has_flipped ? v->flipped.suit * 100 + v->flipped.value : -1);
    h = fnv_int(h, v->first);
    h = fnv_int(h, v->cur);
    for (int i = 0; i < v->ntable; i++) {
        h = fnv_int(h, v->table[i].a.suit * 100 + v->table[i].a.value);
        h = fnv_int(h, v->table[i].has_d ? v->table[i].d.suit * 100 + v->table[i].d.value : -1);
    }
    for (int i = 0; i < v->np; i++) { h = fnv_int(h, v->hl[i]); h = fnv_int(h, v->pstat[i]); }
    v->fp = h;
    uint64_t b = h;
    for (int i = 0; i < v->nhand; i++) b = fnv_int(b, v->hand[i].suit * 100 + v->hand[i].value);
    v->board = b;
    return 1;
}

// ---- the adapter ----
struct BhAd {
    int seat;
    BnTarget http_t, ws_t;
    uint64_t *rng;
    BnConn *http, *ws;
    uint8_t *body, *wsin;
    size_t wsn;
    Tok *tk;
    char pid[24], gid[BH_GID_MAX + 1], hist[512], ws_path[64];
    View cur;
    int have, started, over, lobby;
    uint32_t bver, held_idx;
    uint64_t held_board;
    int64_t last_fetch, changed;   // the last status fetch; the last change of the board
    int dumped;
    uint32_t push_idx;   // the history place of the last push (for the log)
    int views;           // boards taken in this game
    int push_full;       // a personal view came by the ws in this game: a lobby view after it is the end
    uint64_t prev_fp;    // the public view the seat's last move was made on
};

const char *ad_name(void) { return "express-http-ws-json"; }

// ---- the history file (see the header) ----
// Number of the line for FP. LATEST: the move's own state, a line of its own unless it
// is the last line; else the latest line of FP, appended when there is none.
static uint32_t hist_mark(BhAd *a, uint64_t fp, int mover) {
    char path[640], want[24];
    snprintf(path, sizeof path, "%s/%s", a->hist, a->gid);
    snprintf(want, sizeof want, "%016llx\n", (unsigned long long)fp);
    int fd = open(path, O_RDWR | O_CREAT | O_APPEND, 0644);
    if (fd < 0) { bh_note_err(a->seat, "http_io", errno); return 0; }
    flock(fd, LOCK_EX);
    struct stat st;
    uint32_t n = 0, idx = 0;
    if (fstat(fd, &st) == 0) {
        n = (uint32_t)(st.st_size / HIST_LINE);
        uint32_t rd = n > HIST_READ / HIST_LINE ? HIST_READ / HIST_LINE : n;
        char *buf = malloc(HIST_READ);
        if (buf && rd && pread(fd, buf, (size_t)rd * HIST_LINE, (off_t)(n - rd) * HIST_LINE) == (ssize_t)rd * HIST_LINE) {
            // A push takes the latest line of its fp. A mover takes it among the last MOVER_LINES lines only: a state
            // that comes back is a line of its own, and the line of the mover's own state may be there already (a seat's
            // push appended it) or have a later state behind it (the mover's append came late).
            uint32_t from = mover && rd > MOVER_LINES ? rd - MOVER_LINES : 0;
            for (uint32_t i = rd; i > from; i--)
                if (memcmp(buf + (size_t)(i - 1) * HIST_LINE, want, HIST_LINE) == 0) { idx = n - rd + i; break; }
        }
        free(buf);
    }
    if (!idx) {
        if (write(fd, want, HIST_LINE) == HIST_LINE) idx = n + 1;
        else bh_note_err(a->seat, "http_io", errno);
    }
    flock(fd, LOCK_UN);
    close(fd);
    return idx;
}

// ---- HTTP ----
static int post(BhAd *a, const char *path, const char *json, size_t *rl) {
    for (int attempt = 0; attempt < 2; attempt++) {
        if (!a->http) a->http = bn_open(&a->http_t);
        if (!a->http) { bh_note_err(a->seat, "connect", errno); return -1; }
        int close_after = 0;
        int st = bn_request(a->http, &a->http_t, "POST", path, "Content-Type: application/json\r\nConnection: keep-alive\r\n",
                            json, strlen(json), 60000, a->body, BODY_MAX - 1, rl, &close_after);
        if (st < 0) { bn_close(a->http); a->http = NULL; continue; }   // the idle connection was closed: once more
        if (close_after) { bn_close(a->http); a->http = NULL; }
        a->body[*rl] = 0;
        return st;
    }
    bh_note_err(a->seat, "http_io", 0);
    return -1;
}

// ---- the ws ----
static void ws_text(BhAd *a, const char *s, int op) {
    if (!a->ws) return;
    size_t n = strlen(s);
    uint8_t mask[4], *f = malloc(n + 14);
    if (!f) return;
    uint32_t m = rng_u32(a->rng);
    memcpy(mask, &m, 4);
    size_t h = 0;
    f[h++] = (uint8_t)(0x80 | op);
    if (n < 126) f[h++] = (uint8_t)(0x80 | n);
    else { f[h++] = 0x80 | 126; f[h++] = (uint8_t)(n >> 8); f[h++] = (uint8_t)n; }
    memcpy(f + h, mask, 4);
    h += 4;
    for (size_t i = 0; i < n; i++) f[h + i] = (uint8_t)s[i] ^ mask[i & 3];
    if (bn_write(a->ws, f, h + n) != 0) bh_note_err(a->seat, "ws_send", errno);
    free(f);
}

static int ws_open(BhAd *a) {
    a->ws = bn_ws_open(&a->ws_t, a->ws_path);
    a->wsn = 0;
    if (!a->ws) { bh_note_err(a->seat, "stream_open", 0); return -1; }
    char m[160];
    snprintf(m, sizeof m, "{\"type\":\"websocket_connect\",\"player_id\":\"%s\",\"message\":\"\"}", a->pid);
    ws_text(a, m, 1);
    return 0;
}

// ---- the board the seat holds ----
static void reset_game(BhAd *a) {
    a->have = a->started = a->over = a->lobby = 0;
    a->held_idx = 0;
    a->held_board = 0;
    a->views = 0;
    a->push_full = 0;
    a->prev_fp = 0;
    a->last_fetch = bh_now_us();
    memset(&a->cur, 0, sizeof a->cur);
}

// A view the seat takes (a push, an answer or a fetch). IDX: its place in the history.
// A push older than the held board is not taken.
static void adopt(BhAd *a, const View *v, uint32_t idx, int newest) {
    a->views++;
    if ((!v->full ? a->push_full : v->over) && a->views <= 4)
        fprintf(stderr, "ad_express: seat %d game %s: over after %d boards: full %d status %s hands %d/%d deck %d started %d\n",
                a->seat, a->gid, a->views, v->full, v->status, v->hl[0], v->hl[1], v->deck, a->started);
    if (!v->full) {
        if (a->push_full && !a->over) { a->over = 1; a->bver++; }   // a lobby view after the deal: the game ended
        else if (!a->started) { a->have = 1; a->lobby = 1; }
        return;
    }
    // A push of the board that the seat's last move was made on is older than the answer it holds.
    if (!newest && a->have && v->fp == a->prev_fp && v->fp != a->cur.fp) return;
    if (newest) a->prev_fp = a->have ? a->cur.fp : 0;
    if (!a->have || v->board != a->held_board) { a->bver++; a->changed = bh_now_us(); a->dumped = 0; }
    a->have = 1;
    a->lobby = 0;
    a->cur = *v;
    a->held_idx = idx;
    a->held_board = v->board;
    if (strcmp(v->status, "waiting") != 0) a->started = 1;
    a->over = v->over;
}

static void on_message(BhAd *a, const char *js, int len) {
    int nt = jparse(js, len, a->tk);
    if (nt <= 0) { bh_note_err(a->seat, "ws_frame", 1); return; }
    int msg = jkey(js, a->tk, 0, "message");
    if (msg < 0 || a->tk[msg].t != 'o' || !a->gid[0]) return;
    char gid[BH_GID_MAX + 1];
    // Only the wrapped events of this game, sent to both seats. A private event ({user_id, message}) names no
    // game and its view is made at the tick: a late one of the last game would be read as this game's.
    if (!jstr(js, a->tk, jkey(js, a->tk, 0, "game_id"), gid, sizeof gid) || strcmp(gid, a->gid) != 0) return;
    View v;
    if (!view_read(js, a->tk, jkey(js, a->tk, msg, "game"), &v)) return;
    // A lobby view that the server sent before the deal can be read after it (the joiner has fetched its
    // hand already): only a lobby view that follows a personal push of the game is the end.
    if (!v.full && a->push_full) { v.fp = over_fp(); }
    else if (!v.full) { adopt(a, &v, 0, 0); return; }
    if (v.full) a->push_full = 1;
    uint32_t idx = hist_mark(a, v.fp, 0);
    a->push_idx = idx;
    bh_note_recv(a->seat, idx);
    adopt(a, &v, idx, 0);
}

static void ws_read(BhAd *a) {
    ssize_t r = bn_read(a->ws, a->wsin + a->wsn, WSIN_MAX - a->wsn);
    if (r <= 0) {
        if (r < 0 && (errno == EINTR || errno == EAGAIN)) return;
        bh_note_err(a->seat, "stream_closed", r < 0 ? errno : 0);
        bn_close(a->ws);
        a->ws = NULL;
        ws_open(a);
        return;
    }
    a->wsn += (size_t)r;
    size_t off = 0;
    for (;;) {
        const uint8_t *p = a->wsin + off;
        size_t avail = a->wsn - off;
        if (avail < 2) break;
        int op = p[0] & 15, masked = p[1] >> 7;
        uint64_t len = p[1] & 127;
        size_t h = 2;
        if (len == 126) { if (avail < 4) break; len = (uint64_t)p[2] << 8 | p[3]; h = 4; }
        else if (len == 127) {
            if (avail < 10) break;
            len = 0;
            for (int i = 0; i < 8; i++) len = len << 8 | p[2 + i];
            h = 10;
        }
        if (masked) h += 4;
        if (len > WSIN_MAX - 16) { bh_note_err(a->seat, "ws_frame", 2); a->wsn = 0; return; }
        if (avail < h + len) break;
        uint8_t *pl = a->wsin + off + h;
        if (masked) for (uint64_t i = 0; i < len; i++) pl[i] ^= p[h - 4 + (i & 3)];
        if (op == 1 && (p[0] & 0x80)) on_message(a, (const char *)pl, (int)len);
        else if (op == 9) { char t[128]; size_t n = len < sizeof t - 1 ? (size_t)len : sizeof t - 1; memcpy(t, pl, n); t[n] = 0; ws_text(a, t, 10); }
        else if (op == 8) {
            bh_note_err(a->seat, "stream_closed", 0);
            bn_close(a->ws);
            a->ws = NULL;
            ws_open(a);
            return;
        } else if (op != 1 && op != 10) bh_note_err(a->seat, "ws_frame", 3);
        off += h + len;
    }
    memmove(a->wsin, a->wsin + off, a->wsn - off);
    a->wsn -= off;
}

// ---- the moves ----
enum { MV_ATTACK, MV_COVER, MV_PASS, MV_PICKUP, MV_GOOD };
typedef struct { int type; Card c, a; } Move;
#define MOVES_MAX 160

static int can_cover(Card att, Card def, int power) {
    if (def.suit != att.suit) return def.suit == power && att.suit != power;
    return def.value > att.value;
}

static int legal(const BhAd *a, Move *mv) {
    const View *v = &a->cur;
    if (!a->have || !v->full || a->over || a->lobby || v->me < 0 || v->np < 2) return 0;
    int me = v->me, other = 1 - me, n = 0;
    int defender = v->cur == me;
    int unc = 0;
    for (int i = 0; i < v->ntable; i++) unc += !v->table[i].has_d;
    int dh = v->hl[v->cur];
    if (strcmp(v->status, "first_attacker") == 0) {
        if (v->first == me && !defender && dh >= 1)
            for (int i = 0; i < v->nhand && n < MOVES_MAX; i++) mv[n++] = (Move){ MV_ATTACK, v->hand[i], { 0, 0 } };
    } else if (strcmp(v->status, "free_play") == 0 || strcmp(v->status, "only_defend") == 0 || strcmp(v->status, "wait_for_attackers") == 0) {
        int wait = strcmp(v->status, "wait_for_attackers") == 0;
        if (defender) {
            if (!wait && v->ntable > 0) {
                for (int t = 0; t < v->ntable; t++) {
                    if (v->table[t].has_d) continue;
                    for (int i = 0; i < v->nhand && n < MOVES_MAX; i++)
                        if (can_cover(v->table[t].a, v->hand[i], v->power)) mv[n++] = (Move){ MV_COVER, v->hand[i], v->table[t].a };
                }
                if (n < MOVES_MAX) mv[n++] = (Move){ MV_PICKUP, { 0, 0 }, { 0, 0 } };
                int same = 1;
                for (int t = 0; t < v->ntable; t++) same = same && !v->table[t].has_d && v->table[t].a.value == v->table[0].a.value;
                if (same && v->hl[other] >= v->ntable + 1)
                    for (int i = 0; i < v->nhand && n < MOVES_MAX; i++)
                        if (v->hand[i].value == v->table[0].a.value) mv[n++] = (Move){ MV_PASS, v->hand[i], { 0, 0 } };
            }
        } else if (strcmp(v->status, "only_defend") != 0 && unc + 1 <= dh) {
            int any = 0;
            for (int i = 0; i < v->nhand && n < MOVES_MAX; i++) {
                int on = 0;
                for (int t = 0; t < v->ntable; t++)
                    if (v->table[t].a.value == v->hand[i].value || (v->table[t].has_d && v->table[t].d.value == v->hand[i].value)) on = 1;
                if (on) { mv[n++] = (Move){ MV_ATTACK, v->hand[i], { 0, 0 } }; any = 1; }
            }
            // /good only for a seat that can still add (when nobody can, the server's timer ends the round), and
            // only while the flipped card exists: the server reads game.flipped!.value in /good and throws without it.
            if (wait && any && v->has_flipped && n < MOVES_MAX) mv[n++] = (Move){ MV_GOOD, { 0, 0 }, { 0, 0 } };
        }
    }
    return n;
}

// The code of a refusal, from its text: kept apart so the summary shows them.
static int refusal_code(const char *err) {
    static const struct { const char *s; int c; } T[] = {
        { "not the first attacker", 401 }, { "defender", 402 }, { "free_play or only_defend", 403 },
        { "wait_for_attackers", 403 }, { "not enough cards", 404 }, { "cannot cover", 405 },
        { "not on the table", 406 }, { "not in player", 407 }, { "only_defend", 408 }, { "Cover present", 409 },
        { "Cannot read properties", 410 },
    };
    for (size_t i = 0; i < sizeof T / sizeof T[0]; i++)
        if (strstr(err, T[i].s)) return T[i].c;
    return 400;
}

// ---- the adapter ----
BhAd *ad_new(const BhNet *net, int seat, uint64_t *rng) {
    const char *hist = getenv("BH_HIST");
    const char *wpath = getenv("BH_WS_PATH");
    if (!hist || !*hist) {
        fprintf(stderr, "ad_express: set BH_HIST to a directory (the history files)\n");
        return NULL;
    }
    if (wpath && *wpath && (wpath[0] != '/' || strlen(wpath) >= 64)) {
        fprintf(stderr, "ad_express: BH_WS_PATH must start with / and be under 64 bytes\n");
        return NULL;
    }
    BhAd *a = calloc(1, sizeof *a);
    if (!a) return NULL;
    snprintf(a->hist, sizeof a->hist, "%s", hist);
    snprintf(a->ws_path, sizeof a->ws_path, "%s", wpath && *wpath ? wpath : "/");
    a->seat = seat;
    a->rng = rng;
    const char *wp = getenv("BH_WS_PORT");
    a->http_t = (BnTarget){ .host = net->host ? net->host : "127.0.0.1", .port = net->port, .tls = net->tls, .ca_file = net->ca_file, .extra = "", .seat = seat };
    a->ws_t = a->http_t;
    a->ws_t.port = wp && *wp ? atoi(wp) : net->port - 8;
    a->body = malloc(BODY_MAX);
    a->wsin = malloc(WSIN_MAX);
    a->tk = malloc(sizeof(Tok) * TOK_MAX);
    if (!a->body || !a->wsin || !a->tk) { free(a->body); free(a->wsin); free(a->tk); free(a); return NULL; }
    return a;
}

int ad_sign_up(BhAd *a, const char *name) {
    char req[128];
    snprintf(req, sizeof req, "{\"name\":\"%s\"}", name);
    for (int tries = 0; tries < 5 && !a->pid[0]; tries++) {
        if (tries) poll(NULL, 0, 200 * tries);
        size_t rl;
        int st = post(a, "/login", req, &rl);
        if (st != 200) continue;
        int n = jparse((char *)a->body, (int)rl, a->tk);
        if (n <= 0 || !jstr((char *)a->body, a->tk, jkey((char *)a->body, a->tk, 0, "player_id"), a->pid, sizeof a->pid)) a->pid[0] = 0;
    }
    if (!a->pid[0]) { bh_note_err(a->seat, "sign_up", 0); return -1; }
    reset_game(a);
    return ws_open(a);
}

// A game call: path and the body's tail. Returns the HTTP status, or -1 (an error was noted).
static int game_post(BhAd *a, const char *path, const char *tail, size_t *rl) {
    char req[512];
    snprintf(req, sizeof req, "{\"player_id\":\"%s\",\"game_id\":\"%s\"%s}", a->pid, a->gid, tail);
    return post(a, path, req, rl);
}

// Fetches /status and takes the view.
static int fetch_status(BhAd *a) {
    size_t rl;
    a->last_fetch = bh_now_us();
    if (game_post(a, "/status", "", &rl) != 200) return -1;
    int nt = jparse((char *)a->body, (int)rl, a->tk);
    View v;
    if (nt <= 0 || !view_read((char *)a->body, a->tk, jkey((char *)a->body, a->tk, 0, "game"), &v)) { bh_note_err(a->seat, "envelope", 1); return -1; }
    adopt(a, &v, v.full ? hist_mark(a, v.fp, 0) : 0, 0);
    return 0;
}

int ad_create(BhAd *a, char *gid, int cap) {
    reset_game(a);
    a->gid[0] = 0;
    size_t rl;
    char req[128];
    snprintf(req, sizeof req, "{\"player_id\":\"%s\"}", a->pid);
    if (post(a, "/create", req, &rl) != 200) return -1;
    int nt = jparse((char *)a->body, (int)rl, a->tk);
    char id[BH_GID_MAX + 1];
    if (nt <= 0 || !jstr((char *)a->body, a->tk, jkey((char *)a->body, a->tk, 0, "game_id"), id, sizeof id)) { bh_note_err(a->seat, "create", 1); return -1; }
    snprintf(a->gid, sizeof a->gid, "%s", id);
    if (game_post(a, "/start", "", &rl) != 200) return -1;   // ready at once: the joiner's /start deals
    snprintf(gid, (size_t)cap, "%s", a->gid);
    return 0;
}

int ad_join(BhAd *a, const char *gid) {
    reset_game(a);
    snprintf(a->gid, sizeof a->gid, "%s", gid);
    size_t rl;
    if (game_post(a, "/join", "", &rl) != 200) { bh_note_err(a->seat, "join", 1); return -1; }
    if (game_post(a, "/start", "", &rl) != 200) { bh_note_err(a->seat, "join", 2); return -1; }
    int nt = jparse((char *)a->body, (int)rl, a->tk);
    char st[24] = "";
    if (nt > 0) jstr((char *)a->body, a->tk, jkey((char *)a->body, a->tk, jkey((char *)a->body, a->tk, 0, "game"), "status"), st, sizeof st);
    if (strcmp(st, "playing") == 0) fetch_status(a);   // the deal is done: the seat's hand
    return 0;
}

void ad_poll(BhAd *a, int timeout_ms, int *status, uint32_t *version, int *can_move) {
    if (a->ws) {
        struct pollfd p = { bn_fd(a->ws), POLLIN, 0 };
        if (bn_pending(a->ws) > 0 || poll(&p, 1, timeout_ms < 0 ? 0 : timeout_ms) > 0) ws_read(a);
    } else {
        if (timeout_ms > 0) poll(NULL, 0, timeout_ms);
        ws_open(a);
    }
    // The creator hears of the deal by a push; if none came in 3 s, ask.
    if (a->gid[0] && !a->started && !a->over && bh_now_us() - a->last_fetch > 3000000) fetch_status(a);
    *version = a->bver;
    if (!a->have) *status = BH_ST_NONE;
    else if (a->over) *status = BH_ST_OVER;
    else if (a->lobby || !a->started) *status = BH_ST_LOBBY;
    else *status = BH_ST_PLAY;
    *can_move = 0;
    if (*status == BH_ST_PLAY) {
        Move mv[MOVES_MAX];
        *can_move = legal(a, mv) > 0;
        // A board with no move for 30 s (the server's timer ends a round in 25 s at most): say so once, for the log.
        if (!a->dumped && bh_now_us() - a->changed > 30000000) {
            const View *v = &a->cur;
            a->dumped = 1;
            int cov = 0;
            for (int i = 0; i < v->ntable; i++) cov += v->table[i].has_d;
            fprintf(stderr, "ad_express: seat %d game %s: no move for 30 s (can %d, held %u, pushed %u): status %s first %d cur %d me %d hands %d/%d deck %d flipped %d table %d covered %d\n",
                    a->seat, a->gid, *can_move, a->held_idx, a->push_idx, v->status, v->first, v->cur, v->me, v->hl[0], v->hl[1], v->deck, v->has_flipped, v->ntable, cov);
        }
    }
}

static void cards_json(char *out, size_t cap, const char *key, Card c) {
    snprintf(out, cap, "\"%s\":[{\"suit\":%d,\"value\":%d}]", key, c.suit, c.value);
}

int ad_move(BhAd *a) {
    Move mv[MOVES_MAX];
    int n = legal(a, mv);
    if (n <= 0) return 0;
    Move m = mv[rng_u32(a->rng) % (uint32_t)n];
    char tail[256], k1[96], k2[96];
    const char *path = "/pickup";
    tail[0] = 0;
    switch (m.type) {
    case MV_ATTACK: path = "/attack"; cards_json(k1, sizeof k1, "cards", m.c); snprintf(tail, sizeof tail, ",%s", k1); break;
    case MV_PASS: path = "/pass"; cards_json(k1, sizeof k1, "cards", m.c); snprintf(tail, sizeof tail, ",%s", k1); break;
    case MV_COVER:
        path = "/cover";
        cards_json(k1, sizeof k1, "cover_cards", m.c);
        cards_json(k2, sizeof k2, "attack_cards", m.a);
        snprintf(tail, sizeof tail, ",%s,%s", k1, k2);
        break;
    case MV_GOOD: path = "/good"; break;
    default: break;
    }
    size_t rl;
    int st = game_post(a, path, tail, &rl);
    if (st < 0) return -1;
    const char *js = (const char *)a->body;
    int nt = jparse(js, (int)rl, a->tk);
    if (st == 400) {
        char err[160] = "";
        if (nt > 0) jstr(js, a->tk, jkey(js, a->tk, 0, "error"), err, sizeof err);
        bh_note_ack(a->seat, 0, 1, 0, refusal_code(err), 0);
        return 1;
    }
    View v;
    if (st != 200 || nt <= 0 || !view_read(js, a->tk, jkey(js, a->tk, 0, "game"), &v) || !v.full) {
        bh_note_err(a->seat, st == 200 ? "envelope" : "http", st);
        return -1;
    }
    uint32_t idx = hist_mark(a, v.fp, 1);
    bh_note_ack(a->seat, 1, 0, 0, 0, idx);
    adopt(a, &v, idx, 1);
    return 1;
}

void ad_leave(BhAd *a) {
    reset_game(a);
    a->gid[0] = 0;   // a late push of the old game is no longer this seat's
}

void ad_free(BhAd *a) {
    bn_close(a->http);
    bn_close(a->ws);
    free(a->body);
    free(a->wsin);
    free(a->tk);
    free(a);
}
