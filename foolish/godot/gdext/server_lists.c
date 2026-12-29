// server_lists.c - see server_lists.h.
#include "server_lists.h"
#include "bot_roster.h"
#include "foolish_bridge.h"
#include "netwire.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

_Static_assert(FL_GAMES == NW_GAMES && FL_BOTS == NW_BOTS && FL_BOARD == NW_BOARD && FL_HISTORY == NW_HISTORY,
               "a list's number is its body's kind");

static struct { TableView    *v; int n; } g_games;
static struct { NwBot        *v; int n; } g_bots;
static struct { NwBoardRow   *v; int n; } g_board;
static struct { NwHistoryRow *v; int n; int has_rating; uint32_t rating; } g_history;

static int load_games(const uint8_t *p, int len, int n) {
    TableView *v = calloc((size_t)n + 1, sizeof *v);
    ClientTable *c = malloc(sizeof *c);          // not the live board's table
    ClientSlot *slot = malloc(sizeof *slot);
    int kept = 0;
    if (!v || !c || !slot) kept = -1;
    for (int i = 0; kept >= 0 && i < n; i++) {
        uint32_t version;
        NwBlob env;
        if (nw_get_game(p, len, i, &version, &env) != NW_OK) { kept = -1; break; }
        client_init(c, slot);
        // A game the kernel cannot read is left out, and the others still show.
        if (client_adopt_envelope(c, env.p, (int)env.len) == CLIENT_OK) v[kept++] = c->view;
    }
    free(c);
    free(slot);
    if (kept < 0) { free(v); return -1; }
    free(g_games.v);
    g_games.v = v;
    g_games.n = kept;
    return kept;
}

// The bot picker's order (src/common/botLadder.ts): up the ladder by the kernel's tier,
// then by the account's number, then by the stored name.
static int bot_cmp(const void *pa, const void *pb) {
    const NwBot *b[2] = { pa, pb };
    int tier[2], inst[2];
    for (int i = 0; i < 2; i++) {
        char key[NW_KEY_MAX + 1];
        memcpy(key, b[i]->key, b[i]->key_len);
        key[b[i]->key_len] = 0;
        const BotDef *d = bot_roster_at(bot_roster_find(key));
        tier[i] = d ? d->tier : INT32_MAX;
        BotNickname nick;
        inst[i] = bot_nickname_read(b[i]->nickname, b[i]->nickname_len, &nick) == BOT_NICK_CITY ? nick.instance : INT32_MAX;
    }
    if (tier[0] != tier[1]) return tier[0] < tier[1] ? -1 : 1;
    if (inst[0] != inst[1]) return inst[0] < inst[1] ? -1 : 1;
    const int n = b[0]->nickname_len < b[1]->nickname_len ? b[0]->nickname_len : b[1]->nickname_len;
    const int c = memcmp(b[0]->nickname, b[1]->nickname, (size_t)n);
    return c ? c : b[0]->nickname_len - b[1]->nickname_len;
}

static int load_bots(const uint8_t *p, int len, int n) {
    NwBot *v = calloc((size_t)n + 1, sizeof *v);
    if (!v) return -1;
    for (int i = 0; i < n; i++) if (nw_get_bot(p, len, i, &v[i]) != NW_OK) { free(v); return -1; }
    qsort(v, (size_t)n, sizeof *v, bot_cmp);
    free(g_bots.v);
    g_bots.v = v;
    return g_bots.n = n;
}

static int load_board(const uint8_t *p, int len, int n) {
    NwBoardRow *v = calloc((size_t)n + 1, sizeof *v);
    if (!v) return -1;
    for (int i = 0; i < n; i++) {
        NwBoardRow r;
        if (nw_get_board(p, len, i, &r) != NW_OK) { free(v); return -1; }
        int at = i;      // equal ratings keep the server's order
        while (at > 0 && v[at - 1].rating < r.rating) { v[at] = v[at - 1]; at--; }
        v[at] = r;
    }
    free(g_board.v);
    g_board.v = v;
    return g_board.n = n < FL_BOARD_SIZE ? n : FL_BOARD_SIZE;
}

static int load_history(const uint8_t *p, int len, int n) {
    int has = 0;
    uint32_t rating = 0;
    if (nw_history_rating(p, len, &has, &rating) != NW_OK) return -1;
    NwHistoryRow *v = calloc((size_t)n + 1, sizeof *v);
    if (!v) return -1;
    int kept = 0;
    for (int i = 0; i < n; i++) {
        if (nw_get_history(p, len, i, &v[kept]) != NW_OK) { free(v); return -1; }
        // A row from before the summaries says nothing to show (matchHistoryRow.ts).
        if (v[kept].rank != 0 && v[kept].seat != NW_HISTORY_NONE) kept++;
    }
    free(g_history.v);
    g_history.v = v;
    g_history.has_rating = has;
    g_history.rating = rating;
    return g_history.n = kept;
}

int fl_load(int kind, const uint8_t *body, int len) {
    if (!body || len <= 0) return -1;
    if (kind != FL_GAMES && kind != FL_BOTS && kind != FL_BOARD && kind != FL_HISTORY) return -1;
    const int n = nw_list_open(body, len, (uint8_t)kind);
    if (n < 0) return -1;
    switch (kind) {
        case FL_GAMES: return load_games(body, len, n);
        case FL_BOTS:  return load_bots(body, len, n);
        case FL_BOARD: return load_board(body, len, n);
        default:       return load_history(body, len, n);
    }
}

static const TableView *view_of(int kind, int row) {
    if (kind == FL_LIVE) return row == 0 ? fb_server_view() : NULL;
    return kind == FL_GAMES && row >= 0 && row < g_games.n ? &g_games.v[row] : NULL;
}

// The server ranks every fool at the seat count, both fools of a draw included.
static bool was_fool(const NwHistoryRow *r) { return r->rank == r->n_players; }

int fl_ints(int kind, int row, int32_t *out, int cap) {
    if (!out || cap < 10 + 3 * MAX_PLAYERS) return -1;
    int at = 0;
    if (kind == FL_LIVE || kind == FL_GAMES) {
        const TableView *v = view_of(kind, row);
        if (!v) return -1;
        ViewRules r;
        client_view_rules(v, 0, 0, 0, &r);
        out[at++] = v->status;
        out[at++] = v->num_players;
        out[at++] = v->my_seat;
        out[at++] = v->power_suit;
        out[at++] = v->deck_count + (v->has_flipped ? 1 : 0);
        out[at++] = v->defender;
        out[at++] = v->first_attacker;
        out[at++] = v->passing;
        out[at++] = r.can_set_rules;
        out[at++] = r.can_join;
        for (int s = 0; s < v->num_players && s < MAX_PLAYERS; s++) {
            out[at++] = v->seats[s].status;
            out[at++] = v->seats[s].is_ai;
            out[at++] = v->seats[s].hand_count;
        }
        return at;
    }
    if (kind == FL_BOARD && row >= 0 && row < g_board.n) {
        const NwBoardRow *r = &g_board.v[row];
        out[at++] = row + 1;
        out[at++] = r->is_bot;
        out[at++] = (int32_t)r->rating;
        out[at++] = (int32_t)r->games;
        return at;
    }
    if (kind == FL_HISTORY && row == FL_TOTALS) {
        int fools = 0;
        for (int i = 0; i < g_history.n; i++) fools += was_fool(&g_history.v[i]);
        const int n = g_history.n;
        out[at++] = g_history.has_rating;
        out[at++] = (int32_t)g_history.rating;
        out[at++] = n;
        out[at++] = fools;
        out[at++] = n ? (200 * (n - fools) + n) / (2 * n) : 0;    // to the nearest percent
        return at;
    }
    if (kind == FL_HISTORY && row >= 0 && row < g_history.n) {
        const NwHistoryRow *r = &g_history.v[row];
        out[at++] = r->n_players;
        out[at++] = r->seat;
        out[at++] = r->rank;
        out[at++] = r->fool == NW_HISTORY_NONE ? -1 : r->fool;
        out[at++] = r->duration_s == NW_HISTORY_NO_TIME ? -1 : (int32_t)r->duration_s;
        out[at++] = !was_fool(r);
        out[at++] = (int32_t)(r->created_ms / 1000);
        return at;
    }
    return -1;
}

static int put(const char *s, int n, char *out, int cap) {
    if (n > cap - 1) return -1;
    memcpy(out, s, (size_t)n);
    out[n] = 0;
    return n;
}

int fl_text(int kind, int row, int field, char *out, int cap) {
    if (!out || cap <= 0) return -1;
    out[0] = 0;
    const int seat = field % 10;
    if (kind == FL_LIVE || kind == FL_GAMES) {
        const TableView *v = view_of(kind, row);
        if (!v) return -1;
        if (field == 0) return put(v->game_id, v->gid_len, out, cap);
        if (field == 1) return put(v->title, v->title_len, out, cap);
        if (field < 10 || field > 29 || seat >= v->num_players) return -1;
        const ViewSeat *s = &v->seats[seat];
        return field < 20 ? put(s->name, s->name_len, out, cap) : put(s->id, s->id_len, out, cap);
    }
    if (kind == FL_BOTS && row >= 0 && row < g_bots.n) {
        const NwBot *b = &g_bots.v[row];
        if (field == 0) return put(b->id, b->id_len, out, cap);
        if (field == 1) return put(b->nickname, b->nickname_len, out, cap);
        return -1;
    }
    if (kind == FL_BOARD && row >= 0 && row < g_board.n) {
        const NwBoardRow *r = &g_board.v[row];
        if (field == 0) return put(r->id, r->id_len, out, cap);
        if (field == 1 && r->name_len > 0) return put(r->name, r->name_len, out, cap);
        if (field == 1) {
            char s[10] = "#";
            const int n = r->id_len < 8 ? r->id_len : 8;
            memcpy(s + 1, r->id, (size_t)n);
            return put(s, n + 1, out, cap);
        }
        return -1;
    }
    if (kind == FL_HISTORY && row >= 0 && row < g_history.n) {
        const NwHistoryRow *r = &g_history.v[row];
        if (field == 0) return put(r->id, r->id_len, out, cap);
        if (field < 10 || field > 19 || seat >= r->n_players) return -1;
        if (r->n_names == r->n_players) return put(r->name[seat], r->name_len[seat], out, cap);
        char s[8];
        return put(s, snprintf(s, sizeof s, "#%d", seat + 1), out, cap);
    }
    return -1;
}
