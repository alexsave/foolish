// ad_sbjson.c - the bench-history adapter of the Supabase JSON eras, before the
// C kernel reached the client: M-5 (956918be2), M-4 (30a38591b), M-3 (8ca788b16)
// and M-2 (53955c78e). The game rules ran in TypeScript edge functions, and the
// web held the game as JSON (PersonalGame). One seat a process, over bh_sb.h
// (supabase-js's headers, the browser's preflight, GoTrue, one Realtime socket).
// The build names the commit (-DBH_COMMIT): SBJ_ROWS below holds what differs
// between the four web clients, copied from each commit (test_adapters.sh
// compares each row with `git show COMMIT:path`).
//
// THE WIRE, as the web of each commit spoke it (src/contexts/ServerContext.tsx,
// AnimationContext.tsx or src/state/RealtimeAnimationFeed.tsx, Dashboard):
//   create   POST /functions/v1/create, no body (Dashboard: functions.invoke('create'))
//            -> the creator's PersonalGame; the web then opens /<id> (loadGame).
//   join     M-5, M-4: POST /functions/v1/join {"game_id":G}
//            M-3, M-2: POST /functions/v1/meta {"type":"join","game_id":G}
//            The web then subscribes, loads the chat, and opens /<id> (loadGame).
//   loadGame GET /rest/v1/player_hands?select=<the commit's handsQuery>&game_id=eq.G
//            &player_id=eq.U with .single() (Accept: application/vnd.pgrst.object+json):
//            the row's games and hand make the seat's PersonalGame. M-5 then asks
//            POST /functions/v1/bot_bump {"game_id":G} (later commits: only with bots).
//            Then the chat history: GET /rest/v1/chat_messages?select=*&game_id=eq.G
//            &order=created_at.asc&limit=100, and the channels gu-G-U and chat:G.
//   start    the Ready button, once the board shows two players:
//            M-5, M-4: POST /functions/v1/start {"game_id":G}; M-3, M-2: meta {"type":"start",...}
//            A refused start leaves the seat idle and the button shown (Lobby.tsx shows
//            it while the server's status is idle): the seat presses it again after
//            SBJ_READY_RETRY_MS. M-5's start can fail under load: its functions keep
//            the animation events of a request in one module-level manager
//            (utils.ts animationEvents), and a worker that serves two requests at
//            once mixes them ("Player ... not found in game state").
//   moves    M-5, M-4: POST /functions/v1/<attack|pass|pickup|cover|good> {"game_id":G,...}
//            M-3, M-2: POST /functions/v1/action {"type":KIND,"game_id":G,...}
//            attack, pass: "cards":[card]; cover: "cover_cards":[c],"attack_cards":[a]
//            -> 200 and the mover's PersonalGame, or 400 {"error":text} (a refusal).
//   pushes   the private channel "realtime:gu-<G>-<U>", event "broadcast", payload
//            {event:"animation_events", payload:{type, events, sequence_id, timestamp,
//            [version,] game}}: game is the seat's PersonalGame after the move.
// The web takes the board from the pushes and from loadGame only: invokeGameFunctions
// drops the answers of the moves ("TEMPORARILY DISABLED"), and so does this adapter.
// realtime-js dedupes channel() by topic (2.106.2's RealtimeClient.channel), so the
// web's second subscribe of gu- and chat: (ServerContext and the animation feed) is
// one join here.
// M-5 only: 12 s after the last push (or the game's load) with none since, the
// animation context asks bot_bump once (BOT_BUMP_TIMEOUT).
//
// THE MATCHING RULE: ad_express.c's history file (bh_hist.h, BH_HIST), in all four
// commits. No answer carries a version (M-3 and M-2 push games.version, but their
// answer is personalize_game's, which has none), so a move is found by its state.
//   The fingerprint of a view is its public part: status, deck_length, flipped,
//   first_attacker, defender, the table, each player's hand_length and status.
//   A move's answer gives the move's line (mover). A push the seat takes gives its
//   line, and that is its receipt (bh_note_recv).
//   M-3, M-2: the web drops a push at or below the games.version it holds
//   (clientReconcile.ts shouldDropStaleSequence): no board, no receipt. After a
//   channel RE-subscribe the web reloads the game (RealtimeAnimationFeed.tsx), and
//   so does this adapter. The core's board version is games.version.
//   M-5, M-4: every push is taken. The core's board version is the adapter's own
//   counter, up from one when the board (the public part and the seat's hand,
//   awaiting_attack and good_players) changes.
//
// THE MOVES: the commit's own rules (supabase/functions/_shared/actions/*.ts) and
// the web's checks (src/utils/gameValidation.ts). One card a move.
//   attacker (not the defender): an empty table: the first attacker, any card; else
//     a card whose value is on the table. Uncovered attacks + 1 must not pass the
//     defender's hand_length (the web's check, and the server's from M-4).
//   defender: cover an uncovered attack (canCover); pick up; pass (transfer) when no
//     attack is covered, the card's value equals every attack, and the other seat
//     holds the table + 1 cards.
//   good: a seat that is in and not the defender, all attacks covered, the table not
//     empty. M-5: self.awaiting_attack. From M-4 (the view has good_players): not
//     said yet this bout.
#define TOK_MAX 32768
#include "bh.h"
#include "bh_hist.h"
#include "bh_sb.h"

#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SBJ_BODY_MAX (1 << 20)
#define SBJ_WSIN_MAX (1 << 21)
#define SBJ_REJOIN_MS 1000
#define SBJ_READY_RETRY_MS 2000
#define SBJ_HAND_MAX 40
#define SBJ_TABLE_MAX 24
#define SBJ_PLAYERS_MAX 6
#define SBJ_MOVES_MAX 200
#define SBJ_ID_MAX 64
#define SBJ_FNV0 0xcbf29ce484222325ull

// ---- what differs between the commits (copied from each; test_adapters.sh checks) ----
typedef struct {
    const char *commit;
    const char *js;        // package-lock.json: @supabase/supabase-js (X-Client-Info supabase-js-web/<js>)
    int vsn2;              // @supabase/realtime-js's default serializer: 1 vsn 2.0.0, 0 vsn 1.0.0
    int versioned;         // 1: one action and one meta function, pushes carry version (M-3, M-2)
    int bump_on_load;      // loadGame asks bot_bump with no bot in the game (M-5)
    int bump_idle_ms;      // the animation context's bot_bump timer (M-5: 12000), 0 none
    const char *hands;     // ServerContext.tsx handsQuery, whitespace removed (postgrest-js)
} SbjRow;

static const SbjRow SBJ_ROWS[] = {
    { "956918be2", "2.50.2", 0, 0, 1, 12000,
      "game_id,hand,awaiting_attack,games!inner(defender,deck_length,first_attacker,flipped,id,name,players,power_suit,status,"
      "table_battles,discard_pile_length,updated_at)" },
    { "30a38591b", "2.89.0", 0, 0, 0, 0,
      "game_id,hand,awaiting_attack,games!inner(defender,deck_length,first_attacker,flipped,id,name,players,power_suit,status,"
      "table_battles,discard_pile_length,updated_at,elimination_order,good_timestamp,good_players)" },
    { "8ca788b16", "2.106.2", 1, 1, 0, 0,
      "game_id,hand,awaiting_attack,games!inner(defender,deck_length,first_attacker,flipped,id,name,players,power_suit,status,"
      "table_battles,discard_pile_length,updated_at,elimination_order,good_timestamp,good_players,version)" },
    { "53955c78e", "2.106.2", 1, 1, 0, 0,
      "game_id,hand,awaiting_attack,games!inner(defender,deck_length,first_attacker,flipped,id,name,players,power_suit,status,"
      "table_battles,discard_pile_length,updated_at,elimination_order,good_timestamp,good_players,version)" },
};

static const SbjRow *sbj_row(const char *commit) {
    for (size_t i = 0; i < sizeof SBJ_ROWS / sizeof SBJ_ROWS[0]; i++)
        if (commit && strncmp(commit, SBJ_ROWS[i].commit, 9) == 0) return &SBJ_ROWS[i];
    return NULL;
}

// ---- the view (a PersonalGame) ----
typedef struct { int suit, value; } SjCard;
typedef struct { SjCard a, d; int has_d; } SjBattle;
typedef struct {
    char status[16];       // waiting, playing, game_over
    int deck, has_flipped, power, first, defender, me, np;
    SjCard flipped;
    int hl[SBJ_PLAYERS_MAX];
    char pstat[SBJ_PLAYERS_MAX];   // the first letter of each player's status
    int ntable;
    SjBattle table[SBJ_TABLE_MAX];
    int nhand;
    SjCard hand[SBJ_HAND_MAX];
    int awaiting;          // self.awaiting_attack
    int has_good;          // the view has good_players (M-4 on)
    int said_good;         // this seat is in good_players
    long version;          // games.version, -1 when absent
    uint64_t fp, board;
} SjView;

static uint64_t sj_fnv(uint64_t h, long v) {
    const unsigned char *b = (const unsigned char *)&v;
    for (size_t i = 0; i < sizeof v; i++) h = (h ^ b[i]) * 0x100000001b3ull;
    return h;
}
static uint64_t sj_fnv_s(uint64_t h, const char *s) {
    for (; *s; s++) h = (h ^ (unsigned char)*s) * 0x100000001b3ull;
    return h;
}

static int sj_card(const char *js, const Tok *tk, int i, SjCard *c) {
    if (i < 0 || tk[i].t != 'o') return 0;
    int s = jkey(js, tk, i, "suit"), v = jkey(js, tk, i, "value");
    if (s < 0 || v < 0) return 0;
    c->suit = (int)jnum(js, tk, s, -1);
    c->value = (int)jnum(js, tk, v, -1);
    return 1;
}

// Reads a view: the public game at token G, the seat's hand at HAND and its
// awaiting_attack at AWAIT (-1: none), for the user UID. 0 if it is not a game.
static int sj_view_read(const char *js, const Tok *tk, int g, int hand, int await, const char *uid, SjView *v) {
    memset(v, 0, sizeof *v);
    v->me = -1;
    v->version = -1;
    if (g < 0 || tk[g].t != 'o') return 0;
    if (!jstr(js, tk, jkey(js, tk, g, "status"), v->status, sizeof v->status)) return 0;
    int pl = jkey(js, tk, g, "players");
    if (pl < 0 || tk[pl].t != 'a') return 0;
    v->np = jlen(tk, pl);
    if (v->np > SBJ_PLAYERS_MAX) return 0;
    for (int i = 0; i < v->np; i++) {
        int p = jat(tk, pl, i);
        char id[SBJ_ID_MAX] = "", st[16] = "";
        jstr(js, tk, jkey(js, tk, p, "player_id"), id, sizeof id);
        jstr(js, tk, jkey(js, tk, p, "status"), st, sizeof st);
        v->pstat[i] = st[0];
        v->hl[i] = (int)jnum(js, tk, jkey(js, tk, p, "hand_length"), 0);
        if (uid && strcmp(id, uid) == 0) v->me = i;
    }
    v->deck = (int)jnum(js, tk, jkey(js, tk, g, "deck_length"), 0);
    int fl = jkey(js, tk, g, "flipped");
    v->has_flipped = !jnull(js, tk, fl) && sj_card(js, tk, fl, &v->flipped);
    v->power = (int)jnum(js, tk, jkey(js, tk, g, "power_suit"), 0);
    v->first = (int)jnum(js, tk, jkey(js, tk, g, "first_attacker"), 0);
    v->defender = (int)jnum(js, tk, jkey(js, tk, g, "defender"), 0);
    int vi = jkey(js, tk, g, "version");
    if (vi >= 0 && !jnull(js, tk, vi)) v->version = jnum(js, tk, vi, -1);
    int tb = jkey(js, tk, g, "table_battles");
    v->ntable = tb >= 0 && tk[tb].t == 'a' ? jlen(tk, tb) : 0;
    if (v->ntable > SBJ_TABLE_MAX) return 0;
    for (int i = 0; i < v->ntable; i++) {
        int b = jat(tk, tb, i), d = jkey(js, tk, b, "defense");
        if (!sj_card(js, tk, jkey(js, tk, b, "attack"), &v->table[i].a)) return 0;
        v->table[i].has_d = !jnull(js, tk, d) && sj_card(js, tk, d, &v->table[i].d);
    }
    if (hand >= 0 && tk[hand].t == 'a') {
        v->nhand = jlen(tk, hand);
        if (v->nhand > SBJ_HAND_MAX) return 0;
        for (int i = 0; i < v->nhand; i++)
            if (!sj_card(js, tk, jat(tk, hand, i), &v->hand[i])) return 0;
    }
    v->awaiting = await >= 0 && tk[await].t == 'p' && js[tk[await].s] == 't';
    int gp = jkey(js, tk, g, "good_players");
    v->has_good = gp >= 0;
    if (gp >= 0 && tk[gp].t == 'a' && uid)
        for (int i = 0; i < jlen(tk, gp); i++) {
            char id[SBJ_ID_MAX] = "";
            if (jstr(js, tk, jat(tk, gp, i), id, sizeof id) && strcmp(id, uid) == 0) v->said_good = 1;
        }
    uint64_t h = sj_fnv_s(SBJ_FNV0, v->status);
    h = sj_fnv(h, v->deck);
    h = sj_fnv(h, v->has_flipped ? v->flipped.suit * 100 + v->flipped.value : -1);
    h = sj_fnv(h, v->first);
    h = sj_fnv(h, v->defender);
    for (int i = 0; i < v->ntable; i++) {
        h = sj_fnv(h, v->table[i].a.suit * 100 + v->table[i].a.value);
        h = sj_fnv(h, v->table[i].has_d ? v->table[i].d.suit * 100 + v->table[i].d.value : -1);
    }
    for (int i = 0; i < v->np; i++) { h = sj_fnv(h, v->hl[i]); h = sj_fnv(h, v->pstat[i]); }
    v->fp = h;
    uint64_t b = h;
    for (int i = 0; i < v->nhand; i++) b = sj_fnv(b, v->hand[i].suit * 100 + v->hand[i].value);
    v->board = sj_fnv(sj_fnv(b, v->awaiting), v->said_good);
    return 1;
}

// ---- the moves ----
enum { SJ_ATTACK, SJ_COVER, SJ_PASS, SJ_PICKUP, SJ_GOOD };
typedef struct { int type; SjCard c, a; } SjMove;

static int sj_can_cover(SjCard att, SjCard def, int power) {
    if (def.suit != att.suit) return def.suit == power && att.suit != power;
    return def.value > att.value;
}

static int sj_legal(const SjView *v, SjMove *mv) {
    if (strcmp(v->status, "playing") != 0 || v->me < 0 || v->np < 2) return 0;
    int me = v->me, n = 0, unc = 0, covered_all = v->ntable > 0;
    for (int i = 0; i < v->ntable; i++) { unc += !v->table[i].has_d; covered_all = covered_all && v->table[i].has_d; }
    if (v->defender == me) {
        if (v->ntable == 0) return 0;
        for (int t = 0; t < v->ntable; t++) {
            if (v->table[t].has_d) continue;
            for (int i = 0; i < v->nhand && n < SBJ_MOVES_MAX; i++)
                if (sj_can_cover(v->table[t].a, v->hand[i], v->power)) mv[n++] = (SjMove){ SJ_COVER, v->hand[i], v->table[t].a };
        }
        if (n < SBJ_MOVES_MAX) mv[n++] = (SjMove){ SJ_PICKUP, { 0, 0 }, { 0, 0 } };
        int next = (v->defender + 1) % v->np, same = 1;
        for (int t = 0; t < v->ntable; t++) same = same && !v->table[t].has_d && v->table[t].a.value == v->table[0].a.value;
        if (same && v->hl[next] >= v->ntable + 1)
            for (int i = 0; i < v->nhand && n < SBJ_MOVES_MAX; i++)
                if (v->hand[i].value == v->table[0].a.value) mv[n++] = (SjMove){ SJ_PASS, v->hand[i], { 0, 0 } };
        return n;
    }
    if (unc + 1 <= v->hl[v->defender]) {
        for (int i = 0; i < v->nhand && n < SBJ_MOVES_MAX; i++) {
            int on = v->ntable == 0 && v->first == me;
            for (int t = 0; t < v->ntable; t++)
                if (v->table[t].a.value == v->hand[i].value || (v->table[t].has_d && v->table[t].d.value == v->hand[i].value)) on = 1;
            if (on) mv[n++] = (SjMove){ SJ_ATTACK, v->hand[i], { 0, 0 } };
        }
    }
    int in = v->pstat[me] == 'i';
    if (in && covered_all && n < SBJ_MOVES_MAX && (v->has_good ? !v->said_good : v->awaiting))
        mv[n++] = (SjMove){ SJ_GOOD, { 0, 0 }, { 0, 0 } };
    return n;
}

// ---- the adapter ----
struct BhAd {
    Sb sb;
    const SbjRow *row;
    char hist[512];
    char gid[BH_GID_MAX + 1];
    char topic[SB_TOPIC_MAX], chat[SB_TOPIC_MAX];
    unsigned join_ref, chat_ref;
    int joined, joins_ok, ready_sent, have;
    int64_t rejoin_due, bump_due, ready_due;
    SjView cur;
    uint32_t bver;          // the board counter (M-5, M-4) for the core
    uint64_t held_board;
};

const char *ad_name(void) { return "supabase-json"; }

// Takes a view as the seat's board. RECV: it came by a push (a receipt).
static void sj_adopt(BhAd *a, const SjView *v, int recv) {
    if (a->row->versioned && a->have && v->version >= 0 && a->cur.version >= 0 && v->version <= a->cur.version) return;   // shouldDropStaleSequence
    if (recv) bh_note_recv(a->sb.seat, bh_hist_mark(a->hist, a->gid, a->sb.seat, v->fp, 0));
    if (!a->have || v->board != a->held_board) a->bver++;
    a->held_board = v->board;
    a->cur = *v;
    a->have = 1;
}

// A function call: POST /functions/v1/NAME with BODY (NULL: none). The HTTP status.
static int sj_fn(BhAd *a, const char *name, const char *body) {
    char path[96];
    snprintf(path, sizeof path, "/functions/v1/%s", name);
    return sb_call(&a->sb, "POST", path, body ? "application/json" : NULL, body, body ? strlen(body) : 0, NULL);
}

// application/x-www-form-urlencoded, as URLSearchParams writes a value.
static void sj_qenc(const char *in, char *out, size_t cap) {
    size_t k = 0;
    for (; *in && k + 4 < cap; in++) {
        unsigned char c = (unsigned char)*in;
        if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '*' || c == '-' || c == '.' || c == '_') out[k++] = (char)c;
        else k += (size_t)snprintf(out + k, cap - k, "%%%02X", c);
    }
    out[k] = 0;
}

// loadGame: the seat's row of player_hands with its game (.single()).
static void sj_load(BhAd *a) {
    char sel[1024], path[1400];
    sj_qenc(a->row->hands, sel, sizeof sel);
    snprintf(path, sizeof path, "/rest/v1/player_hands?select=%s&game_id=eq.%s&player_id=eq.%s", sel, a->gid, a->sb.uid);
    int st = sb_call(&a->sb, "GET", path, NULL, NULL, 0, "Accept: application/vnd.pgrst.object+json\r\n");
    if (st != 200) { bh_note_err(a->sb.seat, "http", st); return; }
    const char *js = (const char *)a->sb.body;
    Tok *tk = a->sb.tk;
    SjView v;
    if (jparse(js, (int)a->sb.body_len, tk) <= 0 ||
        !sj_view_read(js, tk, jkey(js, tk, 0, "games"), jkey(js, tk, 0, "hand"), jkey(js, tk, 0, "awaiting_attack"), a->sb.uid, &v)) {
        bh_note_err(a->sb.seat, "envelope", 1);
        return;
    }
    sj_adopt(a, &v, 0);
}

static void sj_chat_history(BhAd *a) {
    char path[256];
    snprintf(path, sizeof path, "/rest/v1/chat_messages?select=%%2A&game_id=eq.%s&order=created_at.asc&limit=100", a->gid);
    int st = sb_call(&a->sb, "GET", path, NULL, NULL, 0, NULL);
    if (st != 200) bh_note_err(a->sb.seat, "http", st);
}

static void sj_bump(BhAd *a) {
    char body[160];
    snprintf(body, sizeof body, "{\"game_id\":\"%s\"}", a->gid);
    int st = sj_fn(a, "bot_bump", body);
    if (st != 200) bh_note_err(a->sb.seat, "ask", st);
}

static void sj_channels_join(BhAd *a) {
    a->joined = 0;
    a->rejoin_due = -1;
    if (!a->sb.ws || !a->topic[0]) return;
    a->join_ref = sb_join(&a->sb, a->topic);
    a->chat_ref = sb_join(&a->sb, a->chat);
}

static void sj_open(BhAd *a) {
    if (sb_ws_open(&a->sb) == 0) sj_channels_join(a);
}

// One Phoenix message (a text frame).
static void sj_on_text(void *ad, const char *js, int len) {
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
    int gu = a->topic[0] && strcmp(bare, a->topic) == 0, chat = a->chat[0] && strcmp(bare, a->chat) == 0;
    if (!gu && !chat) return;
    if (strcmp(event, "phx_reply") == 0) {
        char ref[16] = "", status[16] = "";
        jstr(js, tk, m.ref, ref, sizeof ref);
        if (!gu || (unsigned)strtoul(ref, NULL, 10) != a->join_ref) return;
        jstr(js, tk, jkey(js, tk, m.payload, "status"), status, sizeof status);
        if (strcmp(status, "ok") != 0) { bh_note_err(a->sb.seat, "phx_join", 0); a->rejoin_due = sb_ms() + SBJ_REJOIN_MS; return; }
        a->joined = 1;
        if (a->joins_ok++ > 0 && a->row->versioned) sj_load(a);   // a re-subscribe reloads (RealtimeAnimationFeed.tsx)
    } else if (strcmp(event, "phx_close") == 0 || strcmp(event, "phx_error") == 0) {
        if (!gu) return;
        bh_note_err(a->sb.seat, "phx_join", 1);
        a->joined = 0;
        a->rejoin_due = sb_ms() + SBJ_REJOIN_MS;
    } else if (strcmp(event, "broadcast") == 0) {
        a->sb.rt_recv++;
        char ev[32] = "";
        jstr(js, tk, jkey(js, tk, m.payload, "event"), ev, sizeof ev);
        if (!gu || strcmp(ev, "animation_events") != 0) return;
        int pl = jkey(js, tk, m.payload, "payload");
        int g = jkey(js, tk, pl, "game");
        int self = jkey(js, tk, g, "self");
        SjView v;
        if (!sj_view_read(js, tk, g, jkey(js, tk, self, "hand"), jkey(js, tk, self, "awaiting_attack"), a->sb.uid, &v)) {
            bh_note_err(a->sb.seat, "phx_frame", -1);
            return;
        }
        if (a->row->versioned) {
            int vi = jkey(js, tk, pl, "version");
            v.version = vi >= 0 ? jnum(js, tk, vi, -1) : -1;
            if (v.version < 0) { bh_note_err(a->sb.seat, "phx_frame", -2); return; }
        }
        if (a->row->bump_idle_ms) a->bump_due = sb_ms() + a->row->bump_idle_ms;
        sj_adopt(a, &v, 1);
    }
}

BhAd *ad_new(const BhNet *net, int seat, uint64_t *rng) {
#ifdef BH_COMMIT
    const SbjRow *row = sbj_row(BH_COMMIT);
#else
    const SbjRow *row = sbj_row(getenv("BH_COMMIT"));
#endif
    if (!row) { fprintf(stderr, "ad_sbjson: the commit is not one of SBJ_ROWS\n"); return NULL; }
    const char *hist = getenv("BH_HIST");
    if (!hist || !*hist) { fprintf(stderr, "ad_sbjson: set BH_HIST to a directory (the history files)\n"); return NULL; }
    BhAd *a = calloc(1, sizeof *a);
    if (!a) return NULL;
    if (sb_init(&a->sb, net, seat, rng, SBJ_BODY_MAX, SBJ_WSIN_MAX) != 0) { sb_free(&a->sb); free(a); return NULL; }
    static char info[64];
    snprintf(info, sizeof info, "supabase-js-web/%s", row->js);
    a->sb.client_info = info;
    a->sb.vsn2 = row->vsn2;
    a->row = row;
    snprintf(a->hist, sizeof a->hist, "%s", hist ? hist : "");
    a->rejoin_due = a->bump_due = a->ready_due = -1;
    return a;
}

int ad_sign_up(BhAd *a, const char *name) {
    char email[160];
    snprintf(email, sizeof email, "%s@bench.invalid", name);
    if (sb_sign_up(&a->sb, email, name) != 0) return -1;
    sj_open(a);
    return a->sb.ws ? 0 : -1;
}

static void sj_reset(BhAd *a) {
    sb_leave(&a->sb, a->topic, a->join_ref);
    sb_leave(&a->sb, a->chat, a->chat_ref);
    a->topic[0] = a->chat[0] = 0;
    a->join_ref = a->chat_ref = 0;
    a->joined = a->joins_ok = a->ready_sent = a->have = 0;
    a->rejoin_due = a->bump_due = a->ready_due = -1;
    memset(&a->cur, 0, sizeof a->cur);
    a->held_board = 0;
}

// The game's page: the channels, loadGame (with M-5's bot_bump) and the chat history.
static void sj_enter(BhAd *a, int load) {
    snprintf(a->topic, sizeof a->topic, "gu-%s-%s", a->gid, a->sb.uid);
    snprintf(a->chat, sizeof a->chat, "chat:%s", a->gid);
    sj_channels_join(a);
    if (load) {
        sj_load(a);
        if (a->row->bump_on_load) sj_bump(a);
    }
    sj_chat_history(a);
    if (a->row->bump_idle_ms) a->bump_due = sb_ms() + a->row->bump_idle_ms;
}

int ad_create(BhAd *a, char *gid, int cap) {
    sj_reset(a);
    a->gid[0] = 0;
    int st = sj_fn(a, "create", NULL);
    const char *js = (const char *)a->sb.body;
    Tok *tk = a->sb.tk;
    char id[BH_GID_MAX + 1] = "";
    if (st != 200 || jparse(js, (int)a->sb.body_len, tk) <= 0 || !jstr(js, tk, jkey(js, tk, 0, "id"), id, sizeof id) || !id[0]) {
        bh_note_err(a->sb.seat, "create", st);
        return -1;
    }
    snprintf(a->gid, sizeof a->gid, "%s", id);
    sj_enter(a, 1);
    snprintf(gid, (size_t)cap, "%s", a->gid);
    return 0;
}

int ad_join(BhAd *a, const char *gid) {
    sj_reset(a);
    snprintf(a->gid, sizeof a->gid, "%s", gid);
    char body[200];
    int st;
    if (a->row->versioned) {
        snprintf(body, sizeof body, "{\"type\":\"join\",\"game_id\":\"%s\"}", a->gid);
        st = sj_fn(a, "meta", body);
    } else {
        snprintf(body, sizeof body, "{\"game_id\":\"%s\"}", a->gid);
        st = sj_fn(a, "join", body);
    }
    if (st != 200) { bh_note_err(a->sb.seat, "join", st); return -1; }
    sj_enter(a, 0);   // joinGame's onSuccess: the channels and the chat history
    sj_load(a);       // then the page opens: loadGame
    if (a->row->bump_on_load) sj_bump(a);
    sj_chat_history(a);
    return 0;
}

static int64_t sj_sooner(int64_t t, int64_t u) { return t < 0 ? u : u < 0 ? t : t < u ? t : u; }

void ad_poll(BhAd *a, int timeout_ms, int *status, uint32_t *version, int *can_move) {
    int64_t now = sb_ms(), due = sj_sooner(sj_sooner(sj_sooner(a->sb.hb_due, a->rejoin_due), a->bump_due), a->ready_due);
    int to = timeout_ms;
    if (due >= 0 && due - now < to) to = (int)(due > now ? due - now : 0);
    if (a->sb.ws) {
        struct pollfd p = { bn_fd(a->sb.ws), POLLIN, 0 };
        if (bn_pending(a->sb.ws) > 0 || poll(&p, 1, to) > 0) {
            if (sb_ws_read(&a->sb, sj_on_text, a) < 0) sj_open(a);
        }
    } else {
        if (to > 0) poll(NULL, 0, to);
        sj_open(a);
    }
    sb_tick(&a->sb);
    now = sb_ms();
    if (a->rejoin_due >= 0 && now >= a->rejoin_due) sj_channels_join(a);
    if (a->bump_due >= 0 && now >= a->bump_due) { a->bump_due = -1; if (a->gid[0]) sj_bump(a); }
    if (a->ready_due >= 0 && now >= a->ready_due) { a->ready_due = -1; a->ready_sent = 0; }
    const SjView *v = &a->cur;
    if (a->have && a->joined && !a->ready_sent && strcmp(v->status, "waiting") == 0 && v->np >= 2) {
        a->ready_sent = 1;
        char body[200];
        int st;
        if (a->row->versioned) {
            snprintf(body, sizeof body, "{\"type\":\"start\",\"game_id\":\"%s\"}", a->gid);
            st = sj_fn(a, "meta", body);
        } else {
            snprintf(body, sizeof body, "{\"game_id\":\"%s\"}", a->gid);
            st = sj_fn(a, "start", body);
        }
        if (st != 200) { bh_note_err(a->sb.seat, "ask", st); a->ready_due = sb_ms() + SBJ_READY_RETRY_MS; }
    }
    *version = !a->have ? 0 : a->row->versioned ? (uint32_t)(v->version > 0 ? v->version : 0) : a->bver;
    if (!a->have) *status = BH_ST_NONE;
    else if (strcmp(v->status, "game_over") == 0) *status = BH_ST_OVER;
    else if (strcmp(v->status, "playing") == 0) *status = BH_ST_PLAY;
    else *status = BH_ST_LOBBY;
    SjMove mv[SBJ_MOVES_MAX];
    *can_move = *status == BH_ST_PLAY && sj_legal(v, mv) > 0;
}

// The answer of a move, as the core counts it.
static void sj_answer(BhAd *a, int st) {
    if (st == 200) {
        const char *js = (const char *)a->sb.body;
        Tok *tk = a->sb.tk;
        SjView v;
        int g = jparse(js, (int)a->sb.body_len, tk) > 0 ? 0 : -1;
        int self = g >= 0 ? jkey(js, tk, 0, "self") : -1;
        if (g < 0 || !sj_view_read(js, tk, 0, jkey(js, tk, self, "hand"), -1, a->sb.uid, &v)) {
            bh_note_err(a->sb.seat, "envelope", (int)a->sb.body_len);
            bh_note_ack(a->sb.seat, 0, 1, 0, 0, 0);
            return;
        }
        bh_note_ack(a->sb.seat, 1, 0, 0, 0, bh_hist_mark(a->hist, a->gid, a->sb.seat, v.fp, 1));
        return;
    }
    if (st >= 500 || st == 0) bh_note_err(a->sb.seat, "http", st);
    bh_note_ack(a->sb.seat, 0, 1, 0, st, 0);   // a 400 {error}: the HTTP status is the code
}

static int sj_cards(char *out, size_t cap, const char *key, SjCard c) {
    return snprintf(out, cap, ",\"%s\":[{\"suit\":%d,\"value\":%d}]", key, c.suit, c.value);
}

// The body of move M (the web's object literal order).
static int sj_move_body(const BhAd *a, const SjMove *m, char *out, size_t cap, const char **fn) {
    static const char *KIND[] = { "attack", "cover", "pass", "pickup", "good" };
    int k;
    if (a->row->versioned) { *fn = "action"; k = snprintf(out, cap, "{\"type\":\"%s\",\"game_id\":\"%s\"", KIND[m->type], a->gid); }
    else { *fn = KIND[m->type]; k = snprintf(out, cap, "{\"game_id\":\"%s\"", a->gid); }
    if (m->type == SJ_ATTACK || m->type == SJ_PASS) k += sj_cards(out + k, cap - (size_t)k, "cards", m->c);
    else if (m->type == SJ_COVER) {
        k += sj_cards(out + k, cap - (size_t)k, "cover_cards", m->c);
        k += sj_cards(out + k, cap - (size_t)k, "attack_cards", m->a);
    }
    k += snprintf(out + k, cap - (size_t)k, "}");
    return k;
}

int ad_move(BhAd *a) {
    SjMove mv[SBJ_MOVES_MAX];
    int n = sj_legal(&a->cur, mv);
    if (n <= 0) return 0;
    SjMove m = mv[rng_u32(a->sb.rng) % (uint32_t)n];
    char body[512];
    const char *fn;
    sj_move_body(a, &m, body, sizeof body, &fn);
    sj_answer(a, sj_fn(a, fn, body));
    return 1;
}

void ad_leave(BhAd *a) {
    sj_reset(a);
    a->gid[0] = 0;
}

void ad_free(BhAd *a) {
    sb_rt_report(&a->sb, "json");
    sb_free(&a->sb);
    free(a);
}
