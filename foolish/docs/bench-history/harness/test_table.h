// test_table.h - a real table for the adapter tests (test_phoenix.c,
// test_mqtt.c): the milestone's own kernel (table.h) makes the envelopes and
// casts the server would send, so a test feeds the adapter bytes the commit
// itself wrote. Two seats, a fixed deal seed: the same game every run.
#ifndef BH_TEST_TABLE_H
#define BH_TEST_TABLE_H

#include "legal.h"
#include "table.h"

#include <stdlib.h>
#include <string.h>

#define TT_GID "bhtestgame01"
#define TT_ID_A "00000000-0000-4000-8000-00000000000a"
#define TT_ID_B "00000000-0000-4000-8000-00000000000b"

typedef struct {
    Table t;
    Game *g;
    TableSnaps *snaps;
    uint32_t version;   // the version of the last operation, as a server counts them (create is 1)
} TestTable;

// Creates, joins and deals: version 3 when it returns 0.
static int tt_deal(TestTable *x) {
    static const uint8_t seed[FOOLISH_SEED_LEN] = { 0x5e, 0xed, 0xb1, 0xe1 };
    x->g = calloc(1, sizeof *x->g);
    x->snaps = calloc(1, sizeof *x->snaps);
    if (!x->g || !x->snaps) return -1;
    table_init(&x->t, x->g, x->snaps);
    if (table_create(&x->t, TT_ID_A, (int)strlen(TT_ID_A), "A", 1) < 0) return -2;
    if (table_join(&x->t, TT_ID_B, (int)strlen(TT_ID_B), "B", 1) < 0) return -3;
    if (table_ready(&x->t, TT_ID_A, (int)strlen(TT_ID_A), seed) < 0) return -4;
    if (table_ready(&x->t, TT_ID_B, (int)strlen(TT_ID_B), seed) < 0) return -5;
    x->version = 3;
    return x->g->status == GAME_STATUS_PLAYING ? 0 : -6;
}

// One applied move that is not a wait, by whichever seat has one: version + 1.
static int tt_move(TestTable *x) {
    static LegalMoves moves;
    const char *ids[2] = { TT_ID_A, TT_ID_B };
    for (int s = 0; s < 2; s++) {
        int seat = table_seat_of(&x->t, ids[s], (int)strlen(ids[s]));
        calculate_legal_moves(x->g, seat, &moves);
        for (int k = 0; k < moves.n; k++) {
            const LegalMove *m = &moves.moves[k];
            if (m->type == MOVE_WAIT) continue;
            AwireAction w;
            memset(&w, 0, sizeof w);
            w.kind = m->type;
            w.n = m->n_cards;
            for (int i = 0; i < m->n_cards; i++) { w.cards[i] = m->cards[i]; w.attacks[i] = m->attack_cards[i]; }
            uint8_t wire[64];
            int n = awire_encode(&w, wire, sizeof wire);
            if (n > 0 && table_act(&x->t, ids[s], (int)strlen(ids[s]), wire, n, -1, 0) == TABLE_APPLIED) {
                x->version++;
                return 0;
            }
        }
    }
    return -1;
}

// Seat B's envelope and cast of the last operation, at the table's version.
static int tt_envelope_b(TestTable *x, uint8_t *out, int cap) {
    int seat = table_seat_of(&x->t, TT_ID_B, (int)strlen(TT_ID_B));
    return table_envelope(&x->t, TT_GID, (int)strlen(TT_GID), seat, x->version, out, cap);
}
static int tt_cast_b(TestTable *x, uint8_t *out, int cap) {
    int seat = table_seat_of(&x->t, TT_ID_B, (int)strlen(TT_ID_B));
    return table_cast(&x->t, TT_GID, (int)strlen(TT_GID), seat, x->version, out, cap);
}

#endif
