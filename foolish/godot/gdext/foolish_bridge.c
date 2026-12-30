// foolish_bridge.c - Pure C desktop bridge for Godot + Steamworks.
#include "foolish_bridge.h"
#include "ach_watch.h"
#include "ask.h"
#include "cue_voice.h"
#include "evwire.h"
#include "key_play.h"
#include "role_coins.h"
#include "steam_bridge.h"

#include "bot_roster.h"
#include "bots.h"
#include "card.h"
#include "client_table.h"
#include "game.h"
#include "legal.h"
#include "netwire.h"
#include "strategy.h"
#include "table.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

// Single-line deterministic seed override: 0 = OS entropy, non-zero = fixed seed.
static uint64_t g_fixed_seed = 0;
static uint64_t g_rng_state  = 0x9E3779B97F4A7C15ULL;

static uint64_t next_seed_u64(void) {
    if (g_fixed_seed != 0) {
        g_rng_state = g_rng_state * 6364136223846793005ULL + 1442695040888963407ULL;
        return g_rng_state ^ g_fixed_seed;
    }
    uint64_t s = (uint64_t)time(NULL) ^ (uint64_t)(uintptr_t)&g_rng_state;
    g_rng_state = g_rng_state * 6364136223846793005ULL + s;
    return g_rng_state;
}

void fb_set_fixed_seed(uint64_t seed) {
    g_fixed_seed = seed;
    g_rng_state  = seed ? seed : 0x9E3779B97F4A7C15ULL;
}

static struct {
    bool            initialized;
    bool            active;
    Game            game;
    LegalMoves      moves;
    int             bot_roster_idx[MAX_PLAYERS];
    char            bot_keys[MAX_PLAYERS][BOT_ROSTER_KEY_MAX];
    AchProfile      ach_profile;
    AchMatchTracker ach_tracker;
    AchWatch        ach_watch;       // the server game
    uint64_t        pending_unlocks;
    bool            game_over_recorded;
    bool            server_mode;
    ClientSlot      server_slot;
    ClientDelta     server_delta;
    ClientTable     server_ct;
    uint32_t        server_version;
    uint8_t         server_identity[2048];
    int             server_identity_len;
    uint8_t         server_board_keep[CLIENT_BOARD_KEEP_MAX];
    int             server_board_keep_len;
    RoleCoins       coins;
    KeyPlay         keys;
    // My hand as I arranged it: every card I held, in my order. A card that left keeps its
    // place for a return (reconcileHandMemory, clientReconcile.ts).
    Card            hand_memory[52];
    int             hand_memory_n;
} g_fb;

// The inverse of card_of_id.
static int id_of(Card c) { return c.suit * 13 + c.value - 1; }

// My hand in my order. Returns its size.
static int hand_shown(Card *out) {
    const TableView *v = &g_fb.server_ct.view;
    if (v->status != GAME_STATUS_PLAYING) g_fb.hand_memory_n = 0;
    Card *mem = g_fb.hand_memory;
    uint64_t kept = 0, held = 0;
    for (int i = 0; i < g_fb.hand_memory_n; i++) kept |= 1ULL << id_of(mem[i]);
    for (int i = 0; i < v->my_hand_count; i++) {
        if (card_is_none(v->my_hand[i])) continue;
        const uint64_t bit = 1ULL << id_of(v->my_hand[i]);
        held |= bit;
        if (!(kept & bit)) mem[g_fb.hand_memory_n++] = v->my_hand[i];
        kept |= bit;
    }
    int n = 0;
    for (int i = 0; i < g_fb.hand_memory_n; i++) if (held >> id_of(mem[i]) & 1) out[n++] = mem[i];
    return n;
}

static void push_steam_unlocks(uint64_t mask) {
    if (!mask) return;
    g_fb.pending_unlocks |= mask;
    bool any = false;
    for (int i = 0; i < ACH_COUNT; i++) {
        if (mask & (1ULL << (uint32_t)i)) {
            const AchDef *d = ach_def((AchId)i);
            if (d && steam_bridge_unlock_achievement(d->api_name)) any = true;
        }
    }
    if (any) steam_bridge_store_stats();
}

static void observe_hands_and_finish(void) {
    if (!g_fb.active) return;
    Game *g = &g_fb.game;
    game_settle_status(g);
    int counts[MAX_PLAYERS] = {0};
    bool active[MAX_PLAYERS] = {false};
    for (int s = 0; s < g->num_players; s++) {
        counts[s] = g->players[s].hand_count;
        active[s] = (g->players[s].status == PLAYER_STATUS_IN);
    }
    uint64_t u = ach_on_hand_state(&g_fb.ach_tracker, &g_fb.ach_profile,
                                   g->players[0].hand, g->players[0].hand_count,
                                   counts, active, g->num_players);
    push_steam_unlocks(u);

    if (g->status == GAME_STATUS_GAME_OVER && !g_fb.game_over_recorded) {
        g_fb.game_over_recorded = true;
        bool stalemate = game_drawn(g);
        bool viewer_won = false;
        if (!stalemate) {
            int fool = -1;
            for (int s = 0; s < g->num_players; s++) {
                if (g->players[s].status == PLAYER_STATUS_IN) { fool = s; break; }
            }
            viewer_won = (fool != 0);
        }
        const char *beaten[MAX_PLAYERS];
        int n_beaten = 0;
        if (viewer_won) {
            for (int s = 1; s < g->num_players; s++) {
                if (g_fb.bot_keys[s][0]) beaten[n_beaten++] = g_fb.bot_keys[s];
            }
        }
        uint64_t gu = ach_on_game_over(&g_fb.ach_tracker, &g_fb.ach_profile,
                                       viewer_won, stalemate, beaten, n_beaten);
        push_steam_unlocks(gu);
    }
}

bool fb_init(uint32_t steam_app_id) {
    memset(&g_fb, 0, sizeof g_fb);
    steam_bridge_init(steam_app_id);
    g_fb.initialized = true;
    steam_bridge_set_rich_presence("status", "In Main Menu");
    return true;
}

void fb_shutdown(void) {
    if (!g_fb.initialized) return;
    steam_bridge_clear_rich_presence();
    steam_bridge_shutdown();
    memset(&g_fb, 0, sizeof g_fb);
}

void fb_poll(void) {
    steam_bridge_run_callbacks();
}

bool fb_new_local_game(int num_players, const char *const *bot_keys, bool no_pass) {
    if (num_players < 2 || num_players > MAX_PLAYERS) return false;
    memset(&g_fb.game, 0, sizeof g_fb.game);
    memset(g_fb.bot_keys, 0, sizeof g_fb.bot_keys);
    g_fb.game_over_recorded = false;

    int8_t strats[MAX_PLAYERS];
    strats[0] = -1; // human in seat 0
    g_fb.bot_roster_idx[0] = -1;

    for (int s = 1; s < num_players; s++) {
        const char *key = (bot_keys && bot_keys[s - 1]) ? bot_keys[s - 1] : "handwritten";
        int idx = bot_roster_find(key);
        if (idx < 0) idx = bot_roster_find("handwritten");
        if (idx < 0) idx = 0;
        g_fb.bot_roster_idx[s] = idx;
        strats[s] = (int8_t)bot_roster_strat(idx);
        const BotDef *def = bot_roster_at(idx);
        if (def && def->key) {
            size_t len = strlen(def->key);
            if (len >= BOT_ROSTER_KEY_MAX) len = BOT_ROSTER_KEY_MAX - 1;
            memcpy(g_fb.bot_keys[s], def->key, len);
            g_fb.bot_keys[s][len] = 0;
        }
    }

    uint64_t seed = next_seed_u64();
    game_set_seed((uint32_t)(seed ^ (seed >> 32)));
    random_strategy_set_seed(seed);
    g_fb.game.rules = no_pass ? GAME_RULE_NO_PASS : 0;
    game_rep_attach(&g_fb.game);
    game_seat_and_deal(&g_fb.game, strats, num_players);
    g_fb.active = true;
    g_fb.server_mode = false;

    ach_tracker_init(&g_fb.ach_tracker, 0, g_fb.game.power_suit);
    observe_hands_and_finish();

    char rp[96];
    snprintf(rp, sizeof rp, "Playing Durak vs %s (%dP)", g_fb.bot_keys[1][0] ? g_fb.bot_keys[1] : "Bot", num_players);
    steam_bridge_set_rich_presence("status", rp);
    return true;
}

void fb_get_snapshot(FbSnapshot *out) {
    memset(out, 0, sizeof *out);
    out->fool_seat = -1;
    if (g_fb.server_mode) {
        const TableView *v = &g_fb.server_ct.view;
        out->status         = v->status;
        out->num_players    = v->num_players;
        out->viewer_seat    = v->my_seat >= 0 ? v->my_seat : 0;
        out->first_attacker = v->first_attacker;
        out->defender       = v->defender;
        out->trump_suit     = v->power_suit;
        out->trump_card     = v->has_flipped ? v->flipped : CARD_NONE;
        out->deck_count     = v->deck_count;
        out->discard_count  = v->discard_pile_length;
        out->battle_count   = v->num_battles;
        for (int i = 0; i < v->num_battles && i < MAX_BATTLES; i++) {
            out->battles[i] = v->battles[i];
        }
        for (int s = 0; s < v->num_players && s < MAX_PLAYERS; s++) {
            out->hand_counts[s]   = v->seats[s].hand_count;
            out->player_status[s] = v->seats[s].status;
        }
        out->viewer_hand_len = hand_shown(out->viewer_hand);
        ViewRules vr;
        client_view_rules(v, 0, 0, 0, &vr);
        bool is_def = (v->status == GAME_STATUS_PLAYING && v->my_seat >= 0 && v->defender == v->my_seat);
        bool has_uncovered = false;
        for (int i = 0; i < v->num_battles; i++) {
            if (card_is_none(v->battles[i].defense)) { has_uncovered = true; break; }
        }
        out->viewer_can_pass = (is_def && v->passing && v->num_battles > 0 && has_uncovered);
        out->viewer_can_take = (is_def && has_uncovered);
        out->viewer_can_done = vr.can_say_good;
        out->fool_seat       = v->fool;
        out->is_stalemate    = v->drawn;
        out->recent_achievements = g_fb.pending_unlocks;
        out->rules     = vr;
        out->good_mask = v->good_mask;
        for (int s = 0; s < v->num_players && s < MAX_PLAYERS; s++) out->is_ai[s] = v->seats[s].is_ai;
        return;
    }
    if (!g_fb.active) return;

    const Game *g = &g_fb.game;
    out->status         = g->status;
    out->num_players    = g->num_players;
    out->viewer_seat    = 0;
    out->first_attacker = g->first_attacker;
    out->defender       = g->defender;
    out->trump_suit     = g->power_suit;
    out->trump_card     = g->has_flipped ? g->flipped : CARD_NONE;
    out->deck_count     = g->deck_count;
    out->discard_count  = g->discard_pile_length;
    out->battle_count   = g->num_battles;
    for (int i = 0; i < g->num_battles && i < MAX_BATTLES; i++) {
        out->battles[i] = g->table_battles[i];
    }
    for (int s = 0; s < g->num_players; s++) {
        out->hand_counts[s]   = g->players[s].hand_count;
        out->player_status[s] = g->players[s].status;
    }
    out->viewer_hand_len = g->players[0].hand_count;
    for (int i = 0; i < g->players[0].hand_count && i < MAX_HAND_SIZE; i++) {
        out->viewer_hand[i] = g->players[0].hand[i];
    }

    if (g->status == GAME_STATUS_PLAYING) {
        calculate_legal_moves(g, 0, &g_fb.moves);
        for (int i = 0; i < g_fb.moves.n; i++) {
            int mt = g_fb.moves.moves[i].type;
            if (mt == MOVE_PASS)   out->viewer_can_pass = true;
            if (mt == MOVE_PICKUP) out->viewer_can_take = true;
            if (mt == MOVE_GOOD)   out->viewer_can_done = true;
        }
    } else if (g->status == GAME_STATUS_GAME_OVER) {
        out->is_stalemate = game_drawn(g);
        if (!out->is_stalemate) {
            for (int s = 0; s < g->num_players; s++) {
                if (g->players[s].status == PLAYER_STATUS_IN) {
                    out->fool_seat = s;
                    break;
                }
            }
        }
    }
    out->recent_achievements = g_fb.pending_unlocks;
}

uint64_t fb_take_unlocked_achievements(void) {
    uint64_t m = g_fb.pending_unlocks;
    g_fb.pending_unlocks = 0;
    return m;
}

int fb_legal_moves(LegalMove *out, int cap) {
    if (!g_fb.active || g_fb.game.status != GAME_STATUS_PLAYING) return 0;
    calculate_legal_moves(&g_fb.game, 0, &g_fb.moves);
    int n = g_fb.moves.n < cap ? g_fb.moves.n : cap;
    if (out && n > 0) memcpy(out, g_fb.moves.moves, (size_t)n * sizeof(LegalMove));
    return n;
}

bool fb_play_attack(const Card *cards, int count) {
    if (!g_fb.active || !cards || count <= 0) return false;
    int prev_battles = g_fb.game.num_battles;
    if (!handle_attack(&g_fb.game, 0, cards, count)) return false;
    uint64_t u = ach_on_attack(&g_fb.ach_tracker, &g_fb.ach_profile, 0, cards, count);
    push_steam_unlocks(u);
    if (g_fb.game.num_battles == 0 && prev_battles > 0) ach_on_bout_end(&g_fb.ach_tracker);
    observe_hands_and_finish();
    return true;
}

bool fb_play_cover(Card attack_card, Card cover_card) {
    if (!g_fb.active) return false;
    int prev_battles = g_fb.game.num_battles;
    if (!handle_cover(&g_fb.game, 0, &cover_card, &attack_card, 1)) return false;
    uint64_t u = ach_on_cover(&g_fb.ach_tracker, &g_fb.ach_profile, 0,
                              &attack_card, &cover_card, 1, g_fb.game.players[0].hand_count);
    push_steam_unlocks(u);
    if (g_fb.game.num_battles == 0 && prev_battles > 0) ach_on_bout_end(&g_fb.ach_tracker);
    observe_hands_and_finish();
    return true;
}

bool fb_play_pass(const Card *cards, int count) {
    if (!g_fb.active || !cards || count <= 0) return false;
    if (!handle_pass(&g_fb.game, 0, cards, count)) return false;
    uint64_t u = ach_on_pass(&g_fb.ach_tracker, &g_fb.ach_profile, 0, cards, count);
    push_steam_unlocks(u);
    observe_hands_and_finish();
    return true;
}

bool fb_play_take(void) {
    if (!g_fb.active) return false;
    if (!handle_pickup(&g_fb.game, 0)) return false;
    ach_on_bout_end(&g_fb.ach_tracker);
    observe_hands_and_finish();
    return true;
}

bool fb_play_done(void) {
    if (!g_fb.active) return false;
    int prev_battles = g_fb.game.num_battles;
    if (!handle_good(&g_fb.game, 0)) return false;
    if (g_fb.game.num_battles == 0 && prev_battles > 0) ach_on_bout_end(&g_fb.ach_tracker);
    observe_hands_and_finish();
    return true;
}

bool fb_step_bot(void) {
    if (!g_fb.active || g_fb.game.status != GAME_STATUS_PLAYING) return false;
    Game *g = &g_fb.game;
    for (int s = 1; s < g->num_players; s++) {
        if (!should_bot_act(g, s)) continue;
        calculate_legal_moves(g, s, &g_fb.moves);
        if (g_fb.moves.n <= 0) continue;
        // Skip WAIT-only turns.
        if (g_fb.moves.n == 1 && g_fb.moves.moves[0].type == MOVE_WAIT) continue;

        int chosen = bot_roster_choose(g_fb.bot_roster_idx[s], g, s, &g_fb.moves);
        if (chosen < 0 || chosen >= g_fb.moves.n) chosen = 0;
        const LegalMove *m = &g_fb.moves.moves[chosen];
        if (m->type == MOVE_WAIT) continue;

        int prev_battles = g->num_battles;
        bool ok = legal_move_apply(g, s, m);
        if (ok) {
            if (m->type == MOVE_ATTACK) {
                push_steam_unlocks(ach_on_attack(&g_fb.ach_tracker, &g_fb.ach_profile, s, m->cards, m->n_cards));
            } else if (m->type == MOVE_COVER) {
                push_steam_unlocks(ach_on_cover(&g_fb.ach_tracker, &g_fb.ach_profile, s,
                                                m->attack_cards, m->cards, m->n_cards, g->players[s].hand_count));
            } else if (m->type == MOVE_PASS) {
                push_steam_unlocks(ach_on_pass(&g_fb.ach_tracker, &g_fb.ach_profile, s, m->cards, m->n_cards));
            } else if (m->type == MOVE_PICKUP) {
                ach_on_bout_end(&g_fb.ach_tracker);
            }
            if (g->num_battles == 0 && prev_battles > 0) ach_on_bout_end(&g_fb.ach_tracker);
            observe_hands_and_finish();
            return true;
        }
    }
    return false;
}

int fb_bot_count(void) { return bot_roster_count(); }

const char *fb_bot_key(int idx) {
    const BotDef *d = bot_roster_at(idx);
    return d ? d->key : NULL;
}

const AchProfile *fb_ach_profile(void) { return &g_fb.ach_profile; }

bool fb_save_profile(const char *local_path) {
    uint8_t buf[ACH_PROFILE_WIRE_SIZE];
    int n = ach_profile_encode(&g_fb.ach_profile, buf, (int)sizeof buf);
    if (n != ACH_PROFILE_WIRE_SIZE) return false;
    steam_bridge_cloud_write("foolish_profile.bin", buf, n);
    if (local_path && local_path[0]) {
        FILE *f = fopen(local_path, "wb");
        if (!f) return false;
        bool ok = fwrite(buf, 1, (size_t)n, f) == (size_t)n;
        fclose(f);
        return ok;
    }
    return true;
}

bool fb_load_profile(const char *local_path) {
    uint8_t buf[ACH_PROFILE_WIRE_SIZE];
    AchProfile loaded;
    int cn = steam_bridge_cloud_read("foolish_profile.bin", buf, (int)sizeof buf);
    if (cn == ACH_PROFILE_WIRE_SIZE && ach_profile_decode(buf, cn, &loaded)) {
        g_fb.ach_profile.unlocked_mask |= loaded.unlocked_mask;
        if (loaded.total_wins > g_fb.ach_profile.total_wins) g_fb.ach_profile.total_wins = loaded.total_wins;
        if (loaded.total_games > g_fb.ach_profile.total_games) g_fb.ach_profile.total_games = loaded.total_games;
        return true;
    }
    if (local_path && local_path[0]) {
        FILE *f = fopen(local_path, "rb");
        if (!f) return false;
        size_t rn = fread(buf, 1, sizeof buf, f);
        fclose(f);
        if (rn == ACH_PROFILE_WIRE_SIZE && ach_profile_decode(buf, (int)rn, &loaded)) {
            g_fb.ach_profile = loaded;
            return true;
        }
    }
    return false;
}

// Binary encoder for c_base POST /v1/auth/oidc (cbase/auth_wire.h):
//   [CBW_V=1][CBW_OIDC=7][idp=CBW_IDP_STEAM(2)][flags]
//   str16(ticket_hex) str8(nonce) str16(code="") str8(username)
int fb_encode_steam_oidc_request(const char *ticket_hex, const char *nonce,
                                 const char *username, bool link_flag,
                                 uint8_t *out, int cap) {
    if (!ticket_hex || !out) return -1;
    size_t tlen = strlen(ticket_hex);
    size_t nlen = nonce ? strlen(nonce) : 0;
    size_t ulen = username ? strlen(username) : 0;
    if (tlen == 0 || tlen > 8192 || nlen > 128 || ulen > 64) return -1;

    size_t need = 4 + (2 + tlen) + (1 + nlen) + 2 + (1 + ulen);
    if ((int)need > cap) return -1;

    int at = 0;
    out[at++] = 1;                  // CBW_V
    out[at++] = 7;                  // CBW_OIDC
    out[at++] = 2;                  // CBW_IDP_STEAM
    out[at++] = link_flag ? 1 : 0;  // CBW_OIDC_LINK

    out[at++] = (uint8_t)(tlen & 0xFF);
    out[at++] = (uint8_t)((tlen >> 8) & 0xFF);
    memcpy(out + at, ticket_hex, tlen);
    at += (int)tlen;

    out[at++] = (uint8_t)nlen;
    if (nlen > 0) {
        memcpy(out + at, nonce, nlen);
        at += (int)nlen;
    }

    // Empty authorization code (str16 = 0)
    out[at++] = 0;
    out[at++] = 0;

    out[at++] = (uint8_t)ulen;
    if (ulen > 0) {
        memcpy(out + at, username, ulen);
        at += (int)ulen;
    }
    return at;
}

bool fb_apply_server_view(const uint8_t *nw_view_body, int len, char *gid_out, int gid_cap) {
    if (gid_out && gid_cap > 0) gid_out[0] = 0;
    if (!nw_view_body || len <= 0) return false;
    uint32_t ver = 0;
    NwBlob env;
    const uint8_t *env_p = nw_view_body;
    int env_len = len;
    if (nw_view_decode(nw_view_body, len, &ver, &env) == NW_OK) {
        env_p = env.p;
        env_len = (int)env.len;
    }
    char was[ROSTER_GAME_ID_MAX + 1];
    snprintf(was, sizeof was, "%s", g_fb.server_mode ? g_fb.server_ct.view.game_id : "");
    client_init(&g_fb.server_ct, &g_fb.server_slot);
    client_delta_attach(&g_fb.server_ct, &g_fb.server_delta);
    if (client_adopt_envelope(&g_fb.server_ct, env_p, env_len) != CLIENT_OK) return false;
    if (strcmp(was, g_fb.server_ct.view.game_id) != 0) {
        role_coins_reset(&g_fb.coins);
        key_play_reset(&g_fb.keys);
        g_fb.hand_memory_n = 0;
    }
    g_fb.server_mode = true;
    g_fb.server_version = ver;
    int idn = client_identity(&g_fb.server_ct, g_fb.server_identity, (int)sizeof g_fb.server_identity);
    g_fb.server_identity_len = idn > 0 ? idn : 0;
    int kbn = client_board_keep(&g_fb.server_ct, g_fb.server_board_keep, (int)sizeof g_fb.server_board_keep);
    g_fb.server_board_keep_len = kbn > 0 ? kbn : 0;
    push_steam_unlocks(ach_watch_board(&g_fb.ach_watch, &g_fb.ach_profile, &g_fb.server_ct.view, ver));
    if (gid_out && gid_cap > 0 && g_fb.server_ct.gid_len > 0) {
        int n = g_fb.server_ct.gid_len < gid_cap - 1 ? g_fb.server_ct.gid_len : gid_cap - 1;
        memcpy(gid_out, g_fb.server_ct.gid, (size_t)n);
        gid_out[n] = 0;
    }
    return true;
}

typedef struct {
    int8_t  n_cards;
    bool    has_target;
    Card    target;
    Card    cards[MAX_HAND_SIZE];
} FbStepCards;

// The plan of the last push that moved a card.
static AnimPlan g_plan;

// The battles before the plan's first step, and after each step: what the table draws while
// the plan plays. `cards` are the ones that each step moves.
typedef struct { int8_t n; int good_mask; Battle b[MAX_BATTLES]; } FbRow;
static FbRow g_rows[ANIM_MAX_STEPS + 1];
static FbStepCards g_step_cards[ANIM_MAX_STEPS];
static int g_roles_step = -1;   // the plan's steps whose marks have moved; -1: the push just came

static void keep_row(FbRow *r, const TableView *v) {
    r->n = v->num_battles;
    r->good_mask = (int)v->good_mask;
    memcpy(r->b, v->battles, sizeof r->b);
}

// The takes the plan's first `n_cues` cues play, by the kernel's voice, from `at` on.
// A dealt card lands as loud as its seat is near mine, and the first card of a deal opens
// its run (useAnimationRun.ts asks the same). Returns the new end.
static int put_strikes(int n_cues, int32_t *out, int at, int cap) {
    static bool seeded = false;
    if (!seeded) { cue_table_seed((uint32_t)next_seed_u64()); seeded = true; }
    const TableView *v = &g_fb.server_ct.view;
    if (at + 1 > cap) return at;
    const int n_at = at++;
    int n = 0, first_deal = -1;
    for (int i = n_cues - 1; i >= 0; i--) if (g_plan.cues[i].kind == ANIM_CUE_DEAL) first_deal = g_plan.cues[i].step;
    for (int i = 0; i < n_cues; i++) {
        const AnimCue *c = &g_plan.cues[i];
        const int gain = c->kind == ANIM_CUE_DEAL_LAND
            ? anim_seat_gain_pm(v->my_seat, g_plan.steps[c->step].seat, v->num_players) : 1000;
        for (int h = 0; h < c->hits; h++) {
            const int lead_us = (c->at_ms + h * ANIM_SOUND_STAGGER_MS) * 1000;
            const CueStrike *s = c->kind == ANIM_CUE_DEAL && c->step == first_deal
                ? cue_table_strike_opening(c->kind, lead_us, c->n_cards, c->undoes, gain)
                : cue_table_strike(c->kind, lead_us, c->n_cards, c->undoes, gain);
            if (!s || s->take < 0) continue;
            const int32_t row[2][5] = {
                { s->prelude, s->prelude_start_us / 1000, s->prelude_gain_pm, s->prelude_rate_pm, 0 },
                { s->take, s->start_us / 1000, s->gain_pm, s->rate_pm, s->backwards },
            };
            for (int k = s->prelude >= 0 ? 0 : 1; k < 2; k++) {
                if (at + 6 > cap) { out[n_at] = n; return at; }
                out[at++] = i;
                for (int j = 0; j < 5; j++) out[at++] = row[k][j];
                n++;
            }
        }
    }
    out[n_at] = n;
    return at;
}

int fb_apply_server_cast(const uint8_t *ws_frame, int len, int32_t *out_ints, int cap_ints) {
    if (!ws_frame || len <= 0 || !out_ints || cap_ints < 2) return -1;
    NwFrame frame;
    if (nw_frame_decode(ws_frame, len, &frame) != NW_OK) return -1;

    // The stream carries every game of mine; the board on screen is one of them.
    if (g_fb.server_mode && (frame.gid_len != g_fb.server_ct.gid_len
        || memcmp(frame.gid, g_fb.server_ct.gid, frame.gid_len) != 0)) return 0;

    if (frame.kind == NW_WS_VIEW) {
        // No envelope: my seat is gone. Only a read says what a watcher sees now.
        if (frame.blob.len == 0) return -1;
        // The answer to my own ask can land before the push of an older board.
        if (g_fb.server_mode && frame.version < g_fb.server_version) return 0;
        if (!fb_apply_server_view(frame.blob.p, (int)frame.blob.len, NULL, 0)) return -1;
        g_fb.server_version = frame.version;
        out_ints[0] = 0;
        out_ints[1] = 0;
        return 2;
    }
    if (frame.kind != NW_WS_CAST && frame.kind != NW_WS_SPECT) return -1;
    if (!g_fb.server_mode) return -1;
    // A subscriber gets the watchers' cast too. A seated player's own cast carries the
    // hand; the watchers' copy of the same move would put a board without it back.
    if (frame.kind == NW_WS_SPECT && g_fb.server_ct.view.my_seat >= 0) return 0;
    // A board read at or past this version already holds the move.
    if (frame.version <= g_fb.server_version) return 0;

    client_delta_attach(&g_fb.server_ct, &g_fb.server_delta);
    static FbRow before;
    keep_row(&before, &g_fb.server_ct.view);
    int rc = client_cast_open(&g_fb.server_ct, frame.blob.p, (int)frame.blob.len,
                              g_fb.server_identity, g_fb.server_identity_len,
                              g_fb.server_board_keep, g_fb.server_board_keep_len);
    if (rc != CLIENT_OK) return -1;
    g_rows[0] = before;

    static AnimPlanAsk ask;
    FbStepCards *sc = g_step_cards;
    int n_steps = 0;

    while (n_steps < ANIM_MAX_STEPS) {
        int nxt = client_push_next(&g_fb.server_ct);
        if (nxt <= 0) break;
        const PushEvent *ev = &g_fb.server_ct.event;
        push_steam_unlocks(ach_watch_step(&g_fb.ach_watch, &g_fb.ach_profile, ev, &g_fb.server_ct.view));
        ClientPlanStep cs;
        memset(&cs, 0, sizeof cs);
        cs.type    = ev->type;
        cs.seat    = ev->seat;
        cs.from    = ev->from >= 0 ? (uint8_t)ev->from : (uint8_t)ANIM_LOC_NONE;
        cs.to      = ev->to   >= 0 ? (uint8_t)ev->to   : (uint8_t)ANIM_LOC_NONE;
        cs.msg     = ev->msg;
        int nc = ev->n_cards < ANIM_ASK_MAX_CARDS ? ev->n_cards : ANIM_ASK_MAX_CARDS;
        cs.n_cards = (uint8_t)nc;
        for (int i = 0; i < nc; i++) cs.cards[i] = ev->cards[i];

        sc[n_steps].n_cards    = (int8_t)(ev->n_cards < MAX_HAND_SIZE ? ev->n_cards : MAX_HAND_SIZE);
        sc[n_steps].has_target = ev->has_target;
        sc[n_steps].target     = ev->target;
        for (int i = 0; i < sc[n_steps].n_cards; i++) sc[n_steps].cards[i] = ev->cards[i];

        if (client_plan_step(&ask, n_steps, &cs, &g_fb.server_ct.view) == ANIM_EOK) {
            keep_row(&g_rows[n_steps + 1], &g_fb.server_ct.view);
            n_steps++;
        }
    }

    if (client_push_final(&g_fb.server_ct) != CLIENT_OK) return -1;
    g_fb.server_version = frame.version;
    push_steam_unlocks(ach_watch_push_end(&g_fb.ach_watch, &g_fb.ach_profile, &g_fb.server_ct.view, frame.version));
    int idn = client_identity(&g_fb.server_ct, g_fb.server_identity, (int)sizeof g_fb.server_identity);
    if (idn > 0) g_fb.server_identity_len = idn;
    int kbn = client_board_keep(&g_fb.server_ct, g_fb.server_board_keep, (int)sizeof g_fb.server_board_keep);
    if (kbn > 0) g_fb.server_board_keep_len = kbn;

    if (n_steps == 0) {
        out_ints[0] = 0;
        out_ints[1] = 0;
        return 2;
    }

    memset(&g_plan, 0, sizeof g_plan);
    g_roles_step = -1;
    if (client_plan(&ask, n_steps, &g_fb.server_ct.view, &g_plan) != ANIM_EOK) {
        g_plan.n_steps = 0;
        out_ints[0] = 0;
        out_ints[1] = 0;
        return 2;
    }

    int at = 1;
    int written = 0;
    for (int i = 0; i < g_plan.n_steps && i < n_steps; i++) {
        const AnimPlanStep *ps = &g_plan.steps[i];
        int nc = sc[i].n_cards;
        if (at + 11 + nc * 2 > cap_ints) break;
        out_ints[at++] = ps->type;
        out_ints[at++] = ps->seat;
        out_ints[at++] = ps->from;
        out_ints[at++] = ps->to;
        out_ints[at++] = ps->start_ms;
        out_ints[at++] = ps->duration_ms;
        out_ints[at++] = ps->hold_ms;
        out_ints[at++] = sc[i].has_target ? 1 : 0;
        out_ints[at++] = sc[i].has_target ? sc[i].target.suit : -1;
        out_ints[at++] = sc[i].has_target ? sc[i].target.value : -1;
        out_ints[at++] = nc;
        for (int c = 0; c < nc; c++) {
            out_ints[at++] = sc[i].cards[c].suit;
            out_ints[at++] = sc[i].cards[c].value;
        }
        written++;
    }
    out_ints[0] = written;
    int nq = g_plan.n_cues;
    if (at + 1 > cap_ints) return -1;
    if (at + 1 + nq * 5 > cap_ints) nq = (cap_ints - at - 1) / 5;
    out_ints[at++] = nq;
    for (int i = 0; i < nq; i++) {
        out_ints[at++] = g_plan.cues[i].at_ms;
        out_ints[at++] = g_plan.cues[i].kind;
        out_ints[at++] = g_plan.cues[i].hits;
        out_ints[at++] = g_plan.cues[i].n_cards;
        out_ints[at++] = g_plan.cues[i].undoes;
    }
    return put_strikes(nq, out_ints, at, cap_ints);
}

const char *fb_cue_take(int take) {
    const CueTakeRow *t = cue_table_take(take);
    return t ? t->name : "";
}

static bool step_moves(const FbStepCards *s, Card c) {
    for (int i = 0; i < s->n_cards; i++) if (!card_is_none(c) && card_eq(s->cards[i], c)) return true;
    return false;
}

// The row at `now_ms`, the website's rule (TableBattles.tsx): a card thrown in has its cell
// from the start of its flight, an attack turns while its cover flies, and a card in the air
// is not on the table.
static int put_row(int landed, int now_ms, int32_t *out) {
    const FbRow *row = &g_rows[landed];
    int open_end = landed;
    while (open_end < g_plan.n_steps && g_plan.steps[open_end].start_ms <= now_ms) open_end++;
    for (int i = landed; i < open_end; i++) if (g_plan.steps[i].type == EVW_T_ATTACK_PASS) row = &g_rows[i + 1];
    int at = 0;
    out[at++] = row->n;
    for (int b = 0; b < row->n; b++) {
        const Card atk = row->b[b].attack, def = row->b[b].defense;
        int flags = card_is_none(def) ? 0 : FB_CELL_TURNED;
        for (int i = landed; i < open_end; i++) {
            const FbStepCards *s = &g_step_cards[i];
            if (step_moves(s, atk)) flags |= FB_CELL_ATTACK_FLIES;
            if (step_moves(s, def)) flags |= FB_CELL_COVER_FLIES;
            if (g_plan.steps[i].type == EVW_T_COVER && s->has_target && card_eq(s->target, atk)) flags |= FB_CELL_TURNED;
        }
        out[at++] = atk.suit;
        out[at++] = atk.value;
        out[at++] = card_is_none(def) ? -1 : def.suit;
        out[at++] = card_is_none(def) ? -1 : def.value;
        out[at++] = flags;
    }
    return at;
}

int fb_plan_at(int now_ms, int32_t *out, int cap) {
    AnimFrame f;
    if (!out || cap < FB_PLAN_AT_MAX || g_plan.n_steps <= 0) return -1;
    if (anim_plan_at(&g_plan, now_ms, &f) != ANIM_EOK) return -1;
    // The view rules read the stock off a table: this one, with the stock of this moment.
    static TableView v;
    v = g_fb.server_ct.view;
    const bool trump_out = !card_is_none(f.trump_flight);
    // The frame knows the trump that lay there before the run. A trump that the run turns
    // lies there from the landing of its step.
    for (int i = 0; i < f.landed; i++) if (g_plan.steps[i].in_flight_to_flipped > 0) f.flipped = v.flipped;
    v.deck_count = f.deck;
    v.has_flipped = trump_out || !card_is_none(f.flipped);
    ViewRules vr;
    if (client_view_rules(&v, f.in_flight_from_deck, f.in_flight_to_flipped, trump_out, &vr) != CLIENT_OK) return -1;
    // The stock is in the air through an opening deal: until it is set down on the trump.
    int down_ms = 0;
    for (int i = 0; i < g_plan.n_cues; i++)
        if (g_plan.cues[i].kind == ANIM_CUE_FLIP) { down_ms = g_plan.cues[i].at_ms + ANIM_DECK_DOWN_MS; break; }
    const Card *shown[2] = { &f.flipped, &f.trump_flight };
    int at = 0;
    out[at++] = f.step;
    out[at++] = f.elapsed_ms;
    out[at++] = f.landed;
    out[at++] = f.next_ms;
    out[at++] = f.done;
    out[at++] = vr.deck_pile;
    out[at++] = vr.deck_badge;
    out[at++] = f.discard;
    out[at++] = now_ms < down_ms;
    for (int i = 0; i < 2; i++) {
        const bool none = card_is_none(*shown[i]);
        out[at++] = none ? -1 : shown[i]->suit;
        out[at++] = none ? -1 : shown[i]->value;
    }
    out[at++] = f.n_players;
    for (int i = 0; i < f.n_players; i++) out[at++] = f.hand[i];
    const int n_at = at++;
    out[n_at] = 0;
    for (int id = 0; id < 52; id++) {
        if (!(f.veiled >> id & 1)) continue;
        const Card c = card_of_id(id);
        out[at++] = c.suit;
        out[at++] = c.value;
        out[n_at]++;
    }
    out[at++] = vr.show_trump_icon;
    return at + put_row(f.landed, now_ms, out + at);
}

// The website's units (foolish/src/components/GameDisplay/handShape.tsx WEB_HAND).
static const HandMetrics WEB_HAND = {
    .card_w_max = 50, .card_w_min = 20, .card_h = 70, .gap = 2, .row_gap = 6, .row_pad = 0, .split_below = 34,
};

static unsigned seats_out(const TableView *v) {
    unsigned m = 0;
    for (int s = 0; s < v->num_players; s++) if (v->seats[s].status == PLAYER_STATUS_OUT) m |= 1u << s;
    return m;
}

// One cue that sounds now: n (0 or 1), then its take. Returns the ints written.
static int put_strike(int cue, int32_t *out) {
    const CueStrike *s = cue == ANIM_CUE_NONE ? NULL : cue_table_strike(cue, 0, 1, 0, 1000);
    out[0] = s && s->take >= 0;
    if (!out[0]) return 1;
    out[1] = s->take;
    out[2] = s->start_us / 1000;
    out[3] = s->gain_pm;
    out[4] = s->rate_pm;
    out[5] = s->backwards;
    return 6;
}

int fb_roles_at(int plan_ms, double dt_ms, int32_t *out, int cap) {
    if (!out || cap < FB_ROLES_AT_MAX || !g_fb.server_mode) return -1;
    const TableView *v = &g_fb.server_ct.view;
    RoleCoins *c = &g_fb.coins;
    int cue = ANIM_CUE_NONE;
    if (plan_ms >= 0 && g_plan.n_steps > 0 && c->seeded) {
        AnimRoles next;
        const int n = c->n_seats;
        if (g_roles_step < 0) {
            g_roles_step = 0;
            if (anim_goods_opening(c->roles, g_rows[1].good_mask, &next))
                cue = role_coins_sync(c, next, c->table_open, c->out_mask, n, true);
        }
        for (; g_roles_step < g_plan.n_steps && g_plan.steps[g_roles_step].start_ms <= plan_ms; g_roles_step++) {
            if (g_plan.steps[g_roles_step].to == EVW_LOC_TABLE
                && anim_goods_cleared(c->roles, g_rows[g_roles_step + 1].good_mask, &next))
                role_coins_sync(c, next, true, c->out_mask, n, true);
        }
        // A transfer hands the shield on with the sound of its slide.
        for (int i = 0; i < g_plan.n_cues; i++) {
            const AnimCue *q = &g_plan.cues[i];
            if (q->kind != ANIM_CUE_PASS || q->at_ms + cue_table_late_us(q->kind) / 1000 > plan_ms) continue;
            const int seat = g_plan.steps[q->step].seat;
            if (seat >= 0 && anim_pass_hand_off(c->roles, 1u << seat, v->defender, &next))
                cue = role_coins_sync(c, next, true, c->out_mask, n, true);
        }
    } else if (plan_ms < 0) {
        // Everything else moves when the cards are down.
        const bool plays = v->status == GAME_STATUS_PLAYING;
        const AnimRoles roles = plays ? (AnimRoles){ v->defender, v->first_attacker, (int)v->good_mask }
                                      : (AnimRoles){ -1, -1, 0 };
        cue = role_coins_sync(c, roles, plays && v->num_battles > 0, seats_out(v), v->num_players,
                              v->status != GAME_STATUS_GAME_OVER);
    }
    RoleFrame f;
    role_coins_step(c, dt_ms, &f);
    int at = 0;
    out[at++] = c->n_seats;
    for (int s = 0; s < c->n_seats; s++) { out[at++] = f.face[s]; out[at++] = f.scale_ppm[s]; }
    out[at++] = c->n_flights;
    out[at++] = f.flight_ppm;
    for (int i = 0; i < c->n_flights; i++) {
        out[at++] = c->flight[i].kind;
        out[at++] = c->flight[i].from;
        out[at++] = c->flight[i].to;
    }
    return at + put_strike(cue, out + at);
}

int fb_finish(bool sound, int32_t *out, int cap) {
    if (!out || cap < FB_FINISH_MAX || !g_fb.server_mode) return -1;
    const TableView *v = &g_fb.server_ct.view;
    const bool over = v->status == GAME_STATUS_GAME_OVER;
    ViewRules vr;
    if (client_view_rules(v, 0, 0, 0, &vr) != CLIENT_OK) return -1;
    AnimFinishAsk q = { .game_over = over ? v->fool : -1, .n_players = v->num_players, .my_seat = v->my_seat };
    for (int i = 0; i < v->num_players && v->elimination[i] >= 0; i++)
        q.elimination[q.n_elim++] = (uint8_t)v->elimination[i];
    AnimFinish f;
    if (anim_finish_ask(&q, &f) < 0) return -1;
    int at = 0;
    out[at++] = over;
    out[at++] = v->rated;
    out[at++] = v->drawn;
    out[at++] = vr.wants_envelope;
    out[at++] = f.n;
    for (int i = 0; i < f.n; i++) {
        const int s = f.rows[i].seat;
        out[at++] = f.rows[i].place;
        out[at++] = s;
        out[at++] = f.rows[i].is_you;
        out[at++] = v->rating_before[s];
        out[at++] = v->rating_after[s];
        out[at++] = v->rating_delta[s];
    }
    return at + put_strike(sound ? anim_finish_cue(&q) : ANIM_CUE_NONE, out + at);
}

bool fb_hand_swap(Card a, Card b) {
    int ia = -1, ib = -1;
    for (int i = 0; i < g_fb.hand_memory_n; i++) {
        if (card_eq(g_fb.hand_memory[i], a)) ia = i;
        if (card_eq(g_fb.hand_memory[i], b)) ib = i;
    }
    if (ia < 0 || ib < 0 || ia == ib) return false;
    g_fb.hand_memory[ia] = b;
    g_fb.hand_memory[ib] = a;
    return true;
}

void fb_hand_order_reset(void) { g_fb.hand_memory_n = 0; }

int fb_encode_hand_order(const char *gid, uint8_t *out, int cap) {
    if (!gid || !out || !g_fb.server_mode || strlen(gid) > ROSTER_GAME_ID_MAX) return -1;
    const TableView *v = &g_fb.server_ct.view;
    Card hand[MAX_HAND_SIZE];
    const int n = hand_shown(hand);
    if (n == 0 || n != v->my_hand_count) return -1;
    TableAsk a;
    memset(&a, 0, sizeof a);
    a.kind = ASK_REARRANGE_HAND;
    a.gid_len = (uint8_t)strlen(gid);
    memcpy(a.gid, gid, a.gid_len);
    a.n_idx = (uint8_t)n;
    for (int i = 0; i < n; i++)
        for (int j = 0; j < n; j++) if (card_eq(hand[i], v->my_hand[j])) a.idx[i] = (uint8_t)j;
    return ask_encode(&a, out, cap);
}

int fb_key(int key, int mods, const Card *sel, int n_sel, int32_t *out, int cap) {
    if (!out || cap < FB_KEY_MAX || !g_fb.server_mode) return -1;
    Card hand[MAX_HAND_SIZE];
    const int n = hand_shown(hand);
    KeyAct a = {0};
    KeyPlay *k = &g_fb.keys;
    if (key >= 0) key_play_press(k, key, mods, &g_fb.server_ct.view, hand, n, sel, n_sel, &a);
    else          key_play_fit(k, &g_fb.server_ct.view, n);
    if (a.act == KEY_ACT_SWAP) fb_hand_swap(a.cards[0], a.cards[1]);
    const bool aims = k->n_targets > 0;
    int at = 0;
    out[at++] = a.act;
    out[at++] = k->cursor;
    out[at++] = aims;
    out[at++] = aims ? k->targets[k->target] : 0;
    out[at++] = a.target;
    out[at++] = a.n_cards;
    for (int i = 0; i < a.n_cards; i++) { out[at++] = a.cards[i].suit; out[at++] = a.cards[i].value; }
    return at;
}

int fb_hand_layout(int count, double width, HandLayout *out) {
    return hand_layout(&WEB_HAND, count, width, out);
}

bool fb_play(const Card *cards, int n, int target, ClientPlay *out) {
    static unsigned char menu[1 << 20];
    if (!out || !g_fb.server_mode || g_fb.server_ct.view.my_seat < 0) return false;
    if (n < 0 || n > MAX_MOVE_CARDS || (n > 0 && !cards)) return false;
    ClientGesture g;
    memset(&g, 0, sizeof g);
    g.n_cards = (int8_t)n;
    g.target  = (int8_t)target;
    for (int i = 0; i < n; i++) g.cards[i] = cards[i];
    const ClientPlayScratch scratch = { .moves = &g_fb.moves, .wire = menu, .wire_cap = (int)sizeof menu };
    // The rules read a copy of the slot, so the board on screen stays as it is.
    static ClientSlot  slot;
    static ClientTable rules;
    static TableView   view;
    view = g_fb.server_ct.view;
    client_init(&rules, &slot);
    return client_play(&rules, &view, &g, &scratch, out) == CLIENT_OK;
}

int fb_encode_play(const char *gid, const Card *cards, int n, int target, uint8_t *out, int cap) {
    ClientPlay p;
    if (!gid || !out || !fb_play(cards, n, target, &p)) return -1;
    ClientMove m;
    memset(&m, 0, sizeof m);
    switch (p.move_type) {
        case MOVE_ATTACK: m.kind = AWIRE_ATTACK; break;
        case MOVE_COVER:  m.kind = AWIRE_COVER;  break;
        case MOVE_PASS:   m.kind = AWIRE_PASS;   break;
        default: return -1;
    }
    if (p.n_cards > AWIRE_MAX_CARDS) return -1;
    m.n_cards = (uint8_t)p.n_cards;
    for (int i = 0; i < p.n_cards; i++) m.cards[i] = p.cards[i];
    if (p.move_type == MOVE_COVER) {
        m.n_attacks = m.n_cards;
        for (int i = 0; i < p.n_cards; i++) m.attack_cards[i] = p.attack_cards[i];
    }
    uint8_t aw[256];
    int aw_len = client_move_wire(&m, aw, (int)sizeof aw);
    int glen = (int)strlen(gid);
    if (aw_len < 0 || glen + aw_len + 8 > cap) return -1;
    memcpy(out, gid, (size_t)glen);
    memcpy(out + glen, aw, (size_t)aw_len);
    return table_request_encode(out, cap, glen, aw_len, false, 0);
}

int fb_encode_ask(int kind, const char *gid, const char *bot_id, bool passing, uint8_t *out, int cap) {
    if (!gid || !out) return -1;
    TableAsk a;
    memset(&a, 0, sizeof a);
    a.kind = (uint8_t)kind;
    size_t glen = strlen(gid);
    if (glen > sizeof a.gid) return -1;
    memcpy(a.gid, gid, glen);
    a.gid_len = (uint8_t)glen;
    if (bot_id && bot_id[0]) {
        size_t blen = strlen(bot_id);   // a UUID fills the field: the ask holds no NUL
        if (blen > sizeof a.bot) return -1;
        memcpy(a.bot, bot_id, blen);
        a.bot_len = (uint8_t)blen;
    }
    a.passing = passing ? 1 : 0;
    return ask_encode(&a, out, cap);
}

int fb_encode_lobby_ask(int kind, const char *gid, const char *text, bool is_bot, uint8_t *out, int cap) {
    if (!gid || !text || !out) return -1;
    TableAsk a;
    memset(&a, 0, sizeof a);
    const size_t glen = strlen(gid), tlen = strlen(text);
    if (glen > sizeof a.gid) return -1;
    a.kind = (uint8_t)kind;
    a.gid_len = (uint8_t)glen;
    memcpy(a.gid, gid, glen);
    switch (kind) {
        case ASK_JOIN:
            break;
        case ASK_EXIT:
            if (tlen > sizeof a.bot) return -1;
            memcpy(is_bot ? a.bot : a.player, text, tlen);
            if (is_bot) a.bot_len = (uint8_t)tlen;
            else        a.player_len = (uint8_t)tlen;
            break;
        case ASK_UPDATE_NAME:
            if (tlen > sizeof a.title) return -1;
            memcpy(a.title, text, tlen);
            a.title_len = (uint16_t)tlen;
            break;
        case ASK_REARRANGE_PLAYERS:
            for (const char *p = text; *p;) {
                const size_t n = strcspn(p, ",");
                if (n == 0 || n > sizeof a.order[0].id || a.n_order == MAX_PLAYERS) return -1;
                memcpy(a.order[a.n_order].id, p, n);
                a.order[a.n_order++].len = (uint8_t)n;
                p += n + (p[n] == ',');
            }
            break;
        default:
            return -1;
    }
    return ask_encode(&a, out, cap);
}

const TableView *fb_server_view(void) { return g_fb.server_mode ? &g_fb.server_ct.view : NULL; }

int fb_encode_action(const char *gid, int move_type, Card c1, Card c2, uint8_t *out, int cap) {
    if (!gid || !out) return -1;
    AwireAction act;
    memset(&act, 0, sizeof act);
    switch (move_type) {
        case MOVE_ATTACK:
            act.kind = AWIRE_ATTACK;
            act.n = 1;
            act.cards[0] = c1;
            break;
        case MOVE_COVER:
            act.kind = AWIRE_COVER;
            act.n = 1;
            act.cards[0] = c2; // cover card
            act.attacks[0] = c1; // attack card
            break;
        case MOVE_PASS:
            act.kind = AWIRE_PASS;
            act.n = 1;
            act.cards[0] = c1;
            break;
        case MOVE_PICKUP:
            act.kind = AWIRE_PICKUP;
            break;
        case MOVE_GOOD:
            act.kind = AWIRE_GOOD;
            break;
        default:
            return -1;
    }
    unsigned char aw[128];
    int aw_len = awire_encode(&act, aw, (int)sizeof aw);
    if (aw_len < 0) return -1;
    int glen = (int)strlen(gid);
    if (glen + aw_len + 8 > cap) return -1;
    memcpy(out, gid, (size_t)glen);
    memcpy(out + glen, aw, (size_t)aw_len);
    return table_request_encode(out, cap, glen, aw_len, false, 0);
}

int fb_server_seat_name(int s, char *out, int cap) {
    if (!out || cap <= 0) return 0;
    out[0] = 0;
    if (!g_fb.server_mode) return 0;
    const TableView *v = &g_fb.server_ct.view;
    if (s < 0 || s >= v->num_players) return 0;
    int n = v->seats[s].name_len < cap - 1 ? v->seats[s].name_len : cap - 1;
    memcpy(out, v->seats[s].name, (size_t)n);
    out[n] = 0;
    return n;
}
