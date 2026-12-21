// fusion_facts: the replayed decision of scene B11 and the twins decision of B08 (STORYBOARD_BOTS.md 8.1).
//
// The file has two roles. run.sh builds it two times:
//   (default)    the trace. It is linked into cnitro_eval beside a copy of octogen_strategy.c that calls
//                ff_world after the fold of each world and ff_race_end at the end of fusion's noisy race.
//                It writes the decisions of seat 0 to the file in FF_OUT. Without FF_OUT it writes nothing.
//                It only reads its arguments, so the game does not change (run.sh proves this).
//   -DFF_MAIN    the selector. It reads the --inspect transcript and the trace, finds the move number of
//                each decision, and prints the list of decisions and game_b11.py.
//
// A place is the finish place of one play-out (1 is the winner). A tile of a world is the place of
// octogen's pick minus the place of the noisy pick in the noisy race: positive means the noisy pick
// placed better in that world (the sign of BF76 to BF78).

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <math.h>

#define FF_CANDS 32
#define FF_WORLDS 4096
#define FF_SEATS 8

#ifndef FF_MAIN

#include "game.h"
#include "legal.h"
#include "../cardtext/card_text.h"

int og_fusion_overrules(double dsum, double d2sum, int n, double pen_gap, int k10);

static signed char ff_q[FF_WORLDS][FF_CANDS], ff_n[FF_WORLDS][FF_CANDS];
static int ff_qw, ff_nw, ff_dec;
static FILE *ff_out;
static int ff_off;

static FILE *ff_file(void) {
    if (ff_out || ff_off) return ff_out;
    const char *p = getenv("FF_OUT");
    if (!p || !p[0]) { ff_off = 1; return NULL; }
    ff_out = fopen(p, "w");
    if (!ff_out) ff_off = 1;
    return ff_out;
}

// After the fold of each world of a race. fusion: the race is fusion's (octogen's own races are not
// written). noisy: the shadow race. The places of the culled candidates are 0.
void ff_world(int fusion, int noisy, int w, int n, const bool *alive, const double *wfp) {
    if (!fusion || !ff_file() || w >= FF_WORLDS || n > FF_CANDS) return;
    signed char (*t)[FF_CANDS] = noisy ? ff_n : ff_q;
    int *cnt = noisy ? &ff_nw : &ff_qw;
    if (w == 0) *cnt = 0;
    for (int i = 0; i < n; i++) t[w][i] = alive[i] ? (signed char)wfp[i] : 0;
    *cnt = w + 1;
}

static void ff_card(FILE *f, Card c) { fprintf(f, "%s%c", card_rank_text(c.value), card_suit_letter(c.suit)); }
static void ff_cards(FILE *f, const Card *c, int n) {
    for (int i = 0; i < n; i++) { if (i) fputc(',', f); ff_card(f, c[i]); }
    if (n == 0) fputc('-', f);
}
static void ff_places(FILE *f, char tag, signed char (*t)[FF_CANDS], int nw, int n) {
    for (int w = 0; w < nw; w++) {
        fprintf(f, "%c %d", tag, w);
        for (int i = 0; i < n; i++) fprintf(f, " %d", t[w][i]);
        fputc('\n', f);
    }
}

// At the end of fusion's noisy race: the state, the candidates, the places of both races and the verdict.
// The table is written in the format of the --inspect transcript, so the selector can find the move.
void ff_race_end(const Game *g, int seat, const LegalMoves *moves, const int *idx, int n,
                 const double *keep_pen, int o, int f, const double *d, const double *d2, const int *nn,
                 int worlds, int k10) {
    FILE *out = ff_file();
    if (!out || n > FF_CANDS) return;
    fprintf(out, "D %d seat %d\n", ff_dec++, seat);
    fprintf(out, "trump %c flipped ", card_suit_letter(g->power_suit));
    if (g->has_flipped) ff_card(out, g->flipped); else fputc('-', out);
    fprintf(out, " deck %d\n", g->deck_count);
    fprintf(out, "hand ");
    ff_cards(out, g->players[seat].hand, g->players[seat].hand_count);
    fprintf(out, "\ncounts");
    for (int p = 0; p < g->num_players; p++) fprintf(out, " %d", g->players[p].hand_count);
    fprintf(out, "\ntable ");
    if (g->num_battles == 0) fprintf(out, "(empty)");
    for (int b = 0; b < g->num_battles; b++) {
        ff_card(out, g->table_battles[b].attack);
        fputc('/', out);
        if (card_is_none(g->table_battles[b].defense)) fputc('_', out); else ff_card(out, g->table_battles[b].defense);
        fputc(' ', out);
    }
    fputc('\n', out);
    for (int i = 0; i < n; i++) {
        const LegalMove *m = &moves->moves[idx[i]];
        fprintf(out, "cand %d %d %g ", i, m->type, keep_pen[i]);
        ff_cards(out, m->cards, m->n_cards);
        if (m->type == MOVE_COVER) { fputc(' ', out); ff_cards(out, m->attack_cards, m->n_cards); }
        fputc('\n', out);
    }
    ff_places(out, 'Q', ff_q, ff_qw, n);
    ff_places(out, 'N', ff_n, ff_nw, n);
    int v = 0;
    double pen = 0, m = 0, se = 0;
    if (f >= 0 && f != o && nn[f] >= 2) {
        pen = keep_pen[f] - keep_pen[o];
        m = d[f] / nn[f];
        double var = d2[f] / nn[f] - m * m;
        se = sqrt(var > 0 ? var / nn[f] : 0);
        v = og_fusion_overrules(d[f], d2[f], nn[f], pen, k10);
    }
    fprintf(out, "pick o %d f %d n %d worlds %d mean %.6f pen %g se %.6f k10 %d verdict %d\n",
            o, f, f >= 0 ? nn[f] : 0, worlds, m, pen, se, k10, v);
    fprintf(out, "end\n");
    fflush(out);
    ff_qw = ff_nw = 0;
}

#else  // FF_MAIN: the selector

typedef struct {
    int type, nc;
    char cards[FF_CANDS][8], under[FF_CANDS][8];
    double pen;
} Cand;

typedef struct {
    int seat, move;
    char ptype[16], pcards[256];    // the move the transcript shows
    char trump, flipped[8], hand[256], table[256];
    int deck, counts[FF_SEATS], nseats;
    int n;
    Cand c[FF_CANDS];
    int qw, nw;
    signed char q[FF_WORLDS][FF_CANDS], nz[FF_WORLDS][FF_CANDS];
    int o, f, nn, worlds, k10, verdict;
    double mean, pen, se;
} Dec;

static Dec decs[256];
static int ndec;

static int split_cards(const char *s, char out[][8], int cap) {
    int k = 0;
    if (!strcmp(s, "-")) return 0;
    while (*s && k < cap) {
        int j = 0;
        while (*s && *s != ',' && j < 7) out[k][j++] = *s++;
        out[k][j] = 0; k++;
        if (*s == ',') s++;
    }
    return k;
}

static void read_trace(const char *path) {
    FILE *fp = fopen(path, "r");
    if (!fp) { perror(path); exit(2); }
    char line[4096];
    Dec *d = NULL;
    while (fgets(line, sizeof line, fp)) {
        line[strcspn(line, "\n")] = 0;
        if (!strncmp(line, "D ", 2)) {
            d = &decs[ndec++];
            memset(d, 0, sizeof *d);
            sscanf(line, "D %*d seat %d", &d->seat);
        } else if (!d) {
            continue;
        } else if (!strncmp(line, "trump ", 6)) {
            sscanf(line, "trump %c flipped %7s deck %d", &d->trump, d->flipped, &d->deck);
        } else if (!strncmp(line, "hand ", 5)) {
            snprintf(d->hand, sizeof d->hand, "%s", line + 5);
        } else if (!strncmp(line, "counts", 6)) {
            char *s = line + 6; int v, used;
            while (sscanf(s, "%d%n", &v, &used) == 1) { d->counts[d->nseats++] = v; s += used; }
        } else if (!strncmp(line, "table ", 6)) {
            snprintf(d->table, sizeof d->table, "%s", line + 6);
        } else if (!strncmp(line, "cand ", 5)) {
            int i, t; double pen; char a[256] = "", b[256] = "";
            sscanf(line, "cand %d %d %lf %255s %255s", &i, &t, &pen, a, b);
            Cand *c = &d->c[i];
            c->type = t; c->pen = pen;
            c->nc = split_cards(a, c->cards, FF_CANDS);
            if (b[0]) split_cards(b, c->under, FF_CANDS);
            if (i + 1 > d->n) d->n = i + 1;
        } else if (line[0] == 'Q' || line[0] == 'N') {
            char *s = line + 2; int w, v, used;
            sscanf(s, "%d%n", &w, &used); s += used;
            signed char *row = line[0] == 'Q' ? d->q[w] : d->nz[w];
            for (int i = 0; i < d->n && sscanf(s, "%d%n", &v, &used) == 1; i++) { row[i] = (signed char)v; s += used; }
            if (line[0] == 'Q') d->qw = w + 1; else d->nw = w + 1;
        } else if (!strncmp(line, "pick ", 5)) {
            sscanf(line, "pick o %d f %d n %d worlds %d mean %lf pen %lf se %lf k10 %d verdict %d",
                   &d->o, &d->f, &d->nn, &d->worlds, &d->mean, &d->pen, &d->se, &d->k10, &d->verdict);
        }
    }
    fclose(fp);
}

// The transcript lines of seat 0: "[ 12] p0  ATTACK  [9C,9H   ]  hand=6  table=[...]".
// Decision k is the first seat line after decision k-1 with the same hand count and table.
static int moves_ok;
static void match_moves(const char *path) {
    FILE *fp = fopen(path, "r");
    if (!fp) { perror(path); exit(2); }
    char line[1024];
    int k = 0;
    while (fgets(line, sizeof line, fp) && k < ndec) {
        int step, seat, hc; char type[16], cards[256] = "", table[512];
        if (sscanf(line, "[%d] p%d %15s [%255[^]]] hand=%d table=[%511[^]]]", &step, &seat, type, cards, &hc, table) != 6
            && sscanf(line, "[%d] p%d %15s [ ] hand=%d table=[%511[^]]]", &step, &seat, type, &hc, table) != 5) continue;
        Dec *d = &decs[k];
        if (seat != d->seat || hc != d->counts[d->seat] || strcmp(table, d->table) != 0) continue;
        d->move = step;
        snprintf(d->ptype, sizeof d->ptype, "%s", type);
        char *e = cards + strlen(cards); while (e > cards && e[-1] == ' ') *--e = 0;
        snprintf(d->pcards, sizeof d->pcards, "%s", cards);
        k++;
    }
    fclose(fp);
    moves_ok = k == ndec;
}

static const char *kind(int t) {
    return t == 0 ? "attack" : t == 1 ? "cover" : t == 2 ? "pass" : t == 3 ? "pickup" : t == 4 ? "done" : "?";
}

// "9C" -> "the 9 of clubs"
static void card_words(const char *c, char *out, size_t n) {
    char r[4]; int l = (int)strlen(c);
    snprintf(r, sizeof r, "%.*s", l - 1, c);
    const char *rank = !strcmp(r, "J") ? "jack" : !strcmp(r, "Q") ? "queen" : !strcmp(r, "K") ? "king" : !strcmp(r, "A") ? "ace" : r;
    char s = c[l - 1];
    const char *suit = s == 'S' ? "spades" : s == 'H' ? "hearts" : s == 'C' ? "clubs" : s == 'D' ? "diamonds" : "?";
    snprintf(out, n, "the %s of %s", rank, suit);
}

static void move_words(const Cand *c, char *out, size_t n) {
    char list[512] = "";
    for (int i = 0; i < c->nc; i++) {
        char w[64]; card_words(c->cards[i], w, sizeof w);
        if (i) strncat(list, i + 1 == c->nc ? " and " : ", ", sizeof list - strlen(list) - 1);
        strncat(list, w, sizeof list - strlen(list) - 1);
    }
    if (c->type == 3) snprintf(out, n, "take the cards");
    else if (c->type == 2 || c->type == 4) snprintf(out, n, "%s", c->nc ? list : "no card");
    else snprintf(out, n, "%s", list);
}

static void py_cards(const Cand *c) {
    printf("(");
    for (int i = 0; i < c->nc; i++) printf("\"%s\"%s", c->cards[i], c->nc == 1 ? "," : i + 1 < c->nc ? ", " : "");
    printf(")");
}

static void py_split(const char *s) {
    printf("(");
    char tmp[256]; snprintf(tmp, sizeof tmp, "%s", s);
    int first = 1;
    for (char *t = strtok(tmp, " ,"); t; t = strtok(NULL, " ,")) {
        if (!strcmp(t, "(empty)") || !strcmp(t, "-")) continue;
        printf("%s\"%s\"", first ? "" : ", ", t); first = 0;
    }
    printf(first ? ")" : ",)");
}

static void py_places(const char *name, signed char (*t)[FF_CANDS], int nw, int n, const char *doc) {
    printf("\n# %s\n%s = [\n", doc, name);
    for (int w = 0; w < nw; w++) {
        printf("    (");
        for (int i = 0; i < n; i++) {
            if (t[w][i]) printf("%d", t[w][i]); else printf("None");
            printf(i + 1 < n ? ", " : ")");
        }
        printf(",%s", (w + 1) % 4 == 0 || w + 1 == nw ? "\n" : " ");
    }
    printf("]\n");
}

// The transcript shows candidate i as the move played (octogen's rule that hides a doomed cover can play another move).
static int played(const Dec *d, int i) {
    static const char *const T[] = { "ATTACK", "COVER", "PASS", "PICKUP", "GOOD" };
    const Cand *c = &d->c[i];
    if (c->type < 0 || c->type > 4 || strcmp(d->ptype, T[c->type])) return 0;
    char list[256] = "";
    for (int j = 0; j < c->nc; j++) {
        if (j) strncat(list, ",", sizeof list - strlen(list) - 1);
        strncat(list, c->cards[j], sizeof list - strlen(list) - 1);
    }
    return !strcmp(list, d->pcards);
}

// The quiet race's last two candidates (alive at the last world) have the same place in each world.
static int twins_pair(const Dec *d, int *a, int *b) {
    if (d->qw == 0) return 0;
    *a = *b = -1;
    for (int i = 0; i < d->n; i++)
        if (d->q[d->qw - 1][i]) { if (*a < 0) *a = i; else if (*b < 0) *b = i; else return 0; }
    if (*b < 0) return 0;
    for (int w = 0; w < d->qw; w++) if (d->q[w][*a] != d->q[w][*b]) return 0;
    return 1;
}

int main(int argc, char **argv) {
    if (argc != 4) { fprintf(stderr, "usage: fusion_facts_sel SEED TRANSCRIPT TRACE\n"); return 2; }
    const char *seed = argv[1];
    read_trace(argv[3]);
    match_moves(argv[2]);
    if (!moves_ok) { fprintf(stderr, "a decision has no line in the transcript\n"); return 1; }

    // The list of all decisions goes to stderr; run.sh keeps it in out/decisions.txt.
    int pick = -1, twin = -1;
    for (int k = 0; k < ndec; k++) {
        Dec *d = &decs[k]; int a, b;
        int tw = twins_pair(d, &a, &b) && played(d, d->o);
        fprintf(stderr, "move %3d  candidates %2d  quiet pick %d  noisy pick %d  worlds %d  mean %+.4f  se %.4f  verdict %s%s  played %s [%s]\n",
                d->move, d->n, d->o, d->f, d->worlds, -d->mean, d->se,
                d->f == d->o ? "same pick" : d->verdict ? "overrule" : "keep", tw ? "  twins" : "", d->ptype, d->pcards);
        if (pick < 0 && d->verdict && d->n >= 3 && d->n <= 4 && played(d, d->f)) pick = k;
        if (tw && (twin < 0 || (decs[twin].n != 3 && d->n == 3) || (decs[twin].n > 4 && d->n == 4))) twin = k;
    }
    if (pick < 0) { fprintf(stderr, "no overrule with three or four candidates at this seed\n"); return 3; }
    if (twin < 0) { fprintf(stderr, "no twins decision at this seed\n"); return 4; }

    Dec *d = &decs[pick];
    char wo[512], wf[512];
    move_words(&d->c[d->o], wo, sizeof wo);
    move_words(&d->c[d->f], wf, sizeof wf);
    printf("\"\"\"The replayed decision of scene B11 and the twins decision of B08, as the real kernel plays them:\n"
           "tools/fusion_facts/run.sh prints this file (storyboard section 8.1).\n"
           "Four seats, fusion (Moscow) at seat 0, octogen (St. Petersburg) at seats 1 to 3, deal seed %s, kernel commit 9883e25e.\n"
           "A place is the finish place of one play-out (1 is the winner); None is a candidate that the race culled before that world.\n"
           "A tile is the place of octogen's pick minus the place of the noisy pick in the same noisy world: positive means the noisy pick placed better.\n"
           "facts.py holds the single numbers (BF75).\"\"\"\n\n", seed);
    printf("SEED = %s\nMOVE = %d    # the move number of the --inspect transcript\n", seed, d->move);
    printf("\n# Moscow's hand, the table (\"9C/JC\" is a 9 of clubs covered by a jack of clubs, \"9C/_\" has no cover), the trump.\n");
    printf("HAND = "); py_split(d->hand); printf("\nTABLE = "); py_split(d->table);
    printf("\nTRUMP_SUIT = \"%c\"\nTRUMP_CARD = %s%s%s    # the card under the deck\nDECK = %d\n",
           d->trump, strcmp(d->flipped, "-") ? "\"" : "", strcmp(d->flipped, "-") ? d->flipped : "None",
           strcmp(d->flipped, "-") ? "\"" : "", d->deck);
    printf("HAND_COUNTS = (");
    for (int p = 0; p < d->nseats; p++) printf("%d%s", d->counts[p], p + 1 < d->nseats ? ", " : ")");
    printf("    # seats 0 to %d\n", d->nseats - 1);
    printf("\n# The candidates in rank order (\"dump widest, spend cheapest\"): (kind, cards, words).\nCANDIDATES = (\n");
    for (int i = 0; i < d->n; i++) {
        char w[512]; move_words(&d->c[i], w, sizeof w);
        printf("    (\"%s\", ", kind(d->c[i].type)); py_cards(&d->c[i]); printf(", \"%s\"),\n", w);
    }
    printf(")\nPINNED = %d    # octogen's pick in the quiet race (index into CANDIDATES)\nNOISY = %d    # the noisy race's pick\n", d->o, d->f);
    py_places("QUIET", d->q, d->qw, d->n, "The quiet race: the place of each candidate in each world.");
    py_places("NOISY_PLACES", d->nz, d->nw, d->n, "The noisy race (the pin never culled): the place of each candidate in each world.");
    printf("\n# The tile of each noisy world.\nTILES = (");
    for (int w = 0; w < d->nw; w++) printf("%d%s", d->nz[w][d->o] - d->nz[w][d->f], w + 1 < d->nw ? ", " : ",)\n");
    printf("\n# BF75. diff: the mean tile; bar: 2 standard errors of the paired difference; the trump-keep tax gap is %g.\n", d->pen);
    printf("WORLDS = %d\nDIFF = %.3f\nSE = %.3f\nBAR = %.3f\nVERDICT = \"%s\"\n",
           d->worlds, -(d->mean + d->pen), d->se, d->k10 / 10.0 * d->se, d->verdict ? "overrule" : "keep");
    printf("PINNED_WORDS = \"%s\"\nNOISY_WORDS = \"%s\"\n", wo, wf);

    Dec *t = &decs[twin]; int a, b; twins_pair(t, &a, &b);
    printf("\n# The twins decision for B08: the last two candidates of the quiet race have the same place in each world;\n"
           "# octogen keeps the one that it ranked first.\nTWINS_MOVE = %d\nTWINS_CANDIDATES = (\n", t->move);
    for (int i = 0; i < t->n; i++) {
        char w[512]; move_words(&t->c[i], w, sizeof w);
        printf("    (\"%s\", ", kind(t->c[i].type)); py_cards(&t->c[i]); printf(", \"%s\"),\n", w);
    }
    printf(")\nTWINS = (%d, %d)    # the two candidates that tie\nTWINS_PICK = %d\n", a, b, t->o);
    py_places("TWINS_QUIET", t->q, t->qw, t->n, "The quiet race of the twins decision.");
    return 0;
}

#endif
