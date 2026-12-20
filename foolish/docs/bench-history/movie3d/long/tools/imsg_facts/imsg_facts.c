// imsg_facts - the numbers of scene I01, from the real kernel on one seeded game.
// Plays one game (two seats, bot "robusta" on both, deal seed from splitmix64),
// cuts its replay code with replay_encode_v6_from_game, and prints the facts.
// run.sh builds and runs it. Usage: imsg_facts [seed0 [players]]   seed0 = 0 searches for the first seed whose
// game has seat 0 attack with the ace of hearts from a menu of 2 or more.
#include "game.h"
#include "legal.h"
#include "awire.h"
#include "bot_roster.h"
#include "msg_wire.h"
#include "replay.h"
#include "rng.h"
#include <limits.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { int8_t kind; int8_t a; int8_t id; } Opt;   // replay.c's Opt, same layout
typedef struct { int n, k, kind, a, id; uint32_t w, M, cum; Opt o[16]; uint32_t ow[16]; } Pick;
static Pick g_picks[4096];
static int g_n_picks, g_tracing;
static const char *KIND[] = { "cover", "pass", "pickup", "attack", "round end", "good" };

void imsg_trace(const void *opts, const uint32_t *w, int n, int k, int encode) {
    if (!g_tracing || !encode || g_n_picks >= 4096) return;
    const Opt *o = (const Opt *)opts;
    Pick *p = &g_picks[g_n_picks++];
    p->n = n; p->k = k; p->kind = o[k].kind; p->a = o[k].a; p->id = o[k].id;
    p->w = w[k]; p->M = 0; p->cum = 0;
    for (int i = 0; i < k; i++) p->cum += w[i];
    for (int i = 0; i < n; i++) { p->M += w[i]; if (i < 16) { p->o[i] = o[i]; p->ow[i] = w[i]; } }
}

static const char *card_name(int id, char *buf) {
    static const char *R[] = { "2", "3", "4", "5", "6", "7", "8", "9", "10", "jack", "queen", "king", "ace" };
    static const char *S[] = { "spades", "hearts", "clubs", "diamonds" };
    sprintf(buf, "%s of %s", R[id % 13], S[id / 13]);
    return buf;
}

static const char *card_code(Card c, char *buf) {    // "AH", as the film writes a card
    sprintf(buf, "%c%c", "23456789TJQKA"[c.value - 1], "SHCD"[c.suit]);
    return buf;
}

static void seed_fill(uint8_t *seed, uint32_t s) {
    uint64_t r = s ? s : 1;
    for (int i = 0; i < MSG_SEED_LEN; i++) seed[i] = (uint8_t)(rng_u32(&r) >> 13);
}

// One game, as c/tests/msg_wire_test.c play_game_rules plays it. Returns kernel actions.
static int play(const uint8_t *seed, int np, int bot, Game *end, int *sizes, int *n_sizes) {
    random_strategy_set_seed(((uint32_t)seed[0] << 24) | ((uint32_t)seed[1] << 16) |
                             ((uint32_t)seed[2] << 8) | (uint32_t)seed[3] | 1u);
    game_set_deal_seed_bytes(seed, MSG_SEED_LEN);
    static Game g;
    memset(&g, 0, sizeof g);
    g.num_players = (int8_t)np;
    for (int i = 0; i < np; i++) g.players[i].status = PLAYER_STATUS_READY;
    start_game(&g);
    static LegalMoves ml;
    int acts = 0;
    for (int step = 0; step < 4000; step++) {
        if (game_done(&g) >= 0 || g.status != GAME_STATUS_PLAYING) break;
        int seat = -1;
        for (int s = 0; s < np && seat < 0; s++) {
            if (g.players[s].status != PLAYER_STATUS_IN) continue;
            calculate_legal_moves(&g, s, &ml);
            for (int i = 0; i < ml.n; i++) if (ml.moves[i].type != MOVE_WAIT) { seat = s; break; }
        }
        if (seat < 0) break;
        calculate_legal_moves(&g, seat, &ml);
        int pick = bot_roster_choose(bot, &g, seat, &ml);
        if (pick < 0 || pick >= ml.n) pick = 0;
        const LegalMove *m = &ml.moves[pick];
        if (m->type == MOVE_WAIT) continue;
        bool ok;
        switch (m->type) {
            case MOVE_ATTACK: ok = handle_attack(&g, seat, m->cards, m->n_cards); break;
            case MOVE_COVER:  ok = handle_cover(&g, seat, m->cards, m->attack_cards, m->n_cards); break;
            case MOVE_PASS:   ok = handle_pass(&g, seat, m->cards, m->n_cards); break;
            case MOVE_PICKUP: ok = handle_pickup(&g, seat); break;
            default:          ok = handle_good(&g, seat); break;
        }
        if (!ok) continue;
        acts++;
        if (sizes) {   // the envelope a phone would send after this action
            MsgEnvelope e; msg_envelope_init(&e);
            e.phase = (game_done(&g) >= 0) ? MSG_PHASE_FINISHED : MSG_PHASE_LIVE;
            e.game_id = 0x0123456789abcdefULL; e.n_players = (uint8_t)np;
            e.last_actor_seat = (uint8_t)seat; e.variant = MSG_VARIANT_PASS;
            memcpy(e.seed, seed, MSG_SEED_LEN);
            e.n_joins = np;
            for (int i = 0; i < np; i++) {
                e.joins[i].seat = (uint8_t)i;
                e.joins[i].name_len = (uint8_t)sprintf(e.joins[i].name, "Player %c", 'A' + i);
            }
            static unsigned char body[4096], wire[8192];
            static Game scratch;
            int rc = msg_seal(&e, &g, MSG_NO_BASE, body, sizeof body, &scratch);
            int w = rc == MSG_EOK ? msg_encode(&e, wire, sizeof wire) : rc;
            if (w > 0) {
                // prove it: decode and replay through the kernel, compare the hands
                MsgEnvelope d; static Game back;
                if (msg_decode(wire, w, &d) != MSG_EOK || msg_replay(&d, &back) != MSG_EOK) w = -99;
                else for (int i = 0; i < np; i++)
                    if (back.players[i].hand_count != g.players[i].hand_count) w = -98;
            }
            sizes[(*n_sizes)++] = w;
            if (w > 0 && e.phase == MSG_PHASE_FINISHED) {
                static char lt[16384];
                b32_encode(wire, w, lt, sizeof lt);
                printf("last link https://foolish.cards/m/1%s\n", lt);
            }
            if (getenv("IMSG_BOARDS")) {        // the board after each coded move; a later line of the same move takes the place of an earlier one
                char cb[4];
                printf("board %d stock %d", e.turn, g.deck_count);
                for (int i = 0; i < np; i++) {
                    printf(" hand");
                    for (int k = 0; k < g.players[i].hand_count; k++) printf(" %s", card_code(g.players[i].hand[k], cb));
                }
                printf(" table");
                for (int k = 0; k < g.num_battles; k++) {
                    printf(" %s", card_code(g.table_battles[k].attack, cb));
                    if (g.table_battles[k].defense.value > 0) printf("/%s", card_code(g.table_battles[k].defense, cb));
                }
                printf("\n");
            }
        }
    }
    *end = g;
    return acts;
}

static int encode(const Game *g, const uint8_t *seed, unsigned char *out, int cap) {
    g_n_picks = 0; g_tracing = 1;
    int n = replay_encode_v6_from_game(g, seed, MSG_SEED_LEN, INT_MAX, out, cap);
    g_tracing = 0;
    return n;
}

int main(int argc, char **argv) {
    uint32_t seed0 = argc > 1 ? (uint32_t)strtoul(argv[1], 0, 10) : 0;
    int np = argc > 2 ? atoi(argv[2]) : 2;
    int bot = bot_roster_find("robusta");
    if (bot < 0) { printf("no robusta\n"); return 1; }
    uint8_t seed[MSG_SEED_LEN];
    static Game g;
    static unsigned char code[8192];
    int len = 0, acts = 0;
    const int ACE_HEARTS = 1 * 13 + 12;
    if (seed0 == 0) {
#ifndef IMSG_TRACED
        printf("the search needs the traced build\n"); return 1;
#endif
        for (uint32_t s = 1; s < 5000 && !seed0; s++) {
            seed_fill(seed, s);
            acts = play(seed, np, bot, &g, 0, 0);
            if (game_done(&g) < 0) continue;
            len = encode(&g, seed, code, sizeof code);
            if (len <= 0) continue;
            for (int i = 0; i < g_n_picks; i++)
                if (g_picks[i].kind == 3 && g_picks[i].a == 0 && g_picks[i].id == ACE_HEARTS && g_picks[i].n >= 2) { seed0 = s; break; }
        }
        if (!seed0) { printf("no seed found\n"); return 1; }
    }
    seed_fill(seed, seed0);
    static int sizes[4096]; int n_sizes = 0;
    acts = play(seed, np, bot, &g, sizes, &n_sizes);
    len = encode(&g, seed, code, sizeof code);
    printf("seed0 %u  players %d  bot robusta  fool seat %d\n", seed0, np, game_done(&g));
    printf("deal seed (hex) "); for (int i = 0; i < MSG_SEED_LEN; i++) printf("%02x", seed[i]); printf("\n");
    printf("kernel actions %d  logs %d\n", acts, g.num_logs);
    if (len <= 0) { printf("encode failed %d\n", len); return 1; }
    printf("code bytes %d  letters %d  bits %d\n", len, B32_LEN(len), len * 8);
    printf("code hex "); for (int i = 0; i < len; i++) printf("%02x", code[i]); printf("\n");
    static char text[16384];
    b32_encode(code, len, text, sizeof text);
    printf("code base32 %s\n", text);
    // decimal
    static unsigned char tmp[8192]; static char dec[32768]; int nd = 0, tl = len;
    memcpy(tmp, code, (size_t)len);
    int start = 0;
    while (start < tl) {
        int rem = 0;
        for (int i = start; i < tl; i++) { int v = rem * 256 + tmp[i]; tmp[i] = (unsigned char)(v / 10); rem = v % 10; }
        dec[nd++] = (char)('0' + rem);
        while (start < tl && tmp[start] == 0) start++;
    }
    printf("code decimal digits %d\ncode decimal ", nd);
    for (int i = nd - 1; i >= 0; i--) putchar(dec[i]);
    printf("\n");
    // the code decodes
    static unsigned char out[65536];
    int dl = replay_decode(code, len, out, sizeof out);
    printf("decode: %d bytes, version %d, players %d, trump card id %d, first attacker %d, fool %d\n",
           dl, out[0], out[1], out[2], out[3], out[4]);
    // envelopes
    int bad = 0; for (int i = 0; i < n_sizes; i++) if (sizes[i] <= 0) bad++;
    if (n_sizes) {
        printf("message after action 1: %d bytes, %d letters; after the last: %d bytes, %d letters; link length %d; failed seals or replays %d of %d\n",
               sizes[0], B32_LEN(sizes[0]), sizes[n_sizes - 1], B32_LEN(sizes[n_sizes - 1]),
               (int)strlen("https://foolish.cards/m/1") + B32_LEN(sizes[n_sizes - 1]), bad, n_sizes);
    }
#ifdef IMSG_TRACED
    double bits = 0; int forced = 0, maxn = 0;
    for (int i = 0; i < g_n_picks; i++) {
        if (g_picks[i].n == 1) forced++; else bits += log2((double)g_picks[i].M / g_picks[i].w);
        if (g_picks[i].n > maxn) maxn = g_picks[i].n;
    }
    printf("coded moves (atoms) %d  with one option only %d  largest menu %d\n", g_n_picks, forced, maxn);
    printf("bits for the moves %.1f (%.2f a move)  bits for header, deal and draws %.1f\n",
           bits, bits / g_n_picks, len * 8 - bits);
    char b[32];
    for (int i = 0; i < g_n_picks; i++) {
        const Pick *p = &g_picks[i];
        int has_card = p->kind == 0 || p->kind == 1 || p->kind == 3;
        printf("move %3d: option %2d of %2d  weight %2u of %3u from %2u  %-9s %s%s\n", i + 1, p->k + 1, p->n, p->w, p->M, p->cum,
               KIND[p->kind], has_card ? card_name(p->id, b) : "",
               (p->kind == 3 && p->a == 0 && p->id == ACE_HEARTS) ? "   <- seat 0, the ace of hearts" : "");
    }
    if (getenv("IMSG_PARTS"))       // the notches of every part of every wheel
        for (int i = 0; i < g_n_picks; i++) {
            printf("parts %d", i + 1);
            for (int j = 0; j < g_picks[i].n && j < 16; j++) printf(" %u", g_picks[i].ow[j]);
            printf("\n");
        }
    for (int i = 8; i <= 10 && i < g_n_picks; i++) {   // the three moves of the close shot, each with its whole menu
        const Pick *p = &g_picks[i];
        printf("menu of move %d:", i + 1);
        for (int j = 0; j < p->n && j < 16; j++) {
            int hc = p->o[j].kind == 0 || p->o[j].kind == 1 || p->o[j].kind == 3;
            printf("  %d) %s%s%s seat %d weight %u%s", j + 1, KIND[p->o[j].kind], hc ? " " : "", hc ? card_name(p->o[j].id, b) : "",
                   (p->o[j].kind == 3 || p->o[j].kind == 5) ? p->o[j].a : -1, p->ow[j], j == p->k ? " <- chosen" : "");
        }
        printf("\n");
    }
    int kinds[6] = {0};
    for (int i = 0; i < g_n_picks; i++) kinds[g_picks[i].kind]++;
    printf("kinds: cover %d  pass %d  pickup %d  attack %d  round end %d  good %d\n", kinds[0], kinds[1], kinds[2], kinds[3], kinds[4], kinds[5]);
#endif
    return 0;
}
