// bh_merge.c - bh-merge RUNDIR: joins the records of one run (RUNDIR/ev.head
// and RUNDIR/ev.<seat>, bh_ev.h gives the layout) into RUNDIR/ev.bin, and adds
// a P or an L record for every applied move. Also joins RUNDIR/gid.<seat> into
// RUNDIR/gids.txt ("seat k gid").
//
// THE PUSH RULE (as foolish/docs/memtest/nano-2026-11/campaign/trip2/scripts/pushlat.py):
// for an applied move of seat S in game GID with v_after V, take the R records
// of the other seat of the pair (S xor 1) for GID in time order; the first one
// with a version >= V gives the push latency t_recv - t_send. None: a lost push
// (L). Both seats stamp CLOCK_MONOTONIC on the same box, so the difference
// needs no cross-process clock. A move answered later than its push still gets
// its P record.
//
// ev.bin's order: the head's records but Q and D, every seat's records (seats
// in number order, each in its own order), the P and L records, then Q and D.
#include "bh_ev.h"

#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { BhRec *p; size_t n, cap; } Recs;

static void push(Recs *r, const BhRec *x) {
    if (r->n == r->cap) {
        r->cap = r->cap ? r->cap * 2 : 4096;
        r->p = realloc(r->p, r->cap * sizeof *r->p);
        if (!r->p) { perror("bh-merge"); exit(1); }
    }
    r->p[r->n++] = *x;
}

static void load(Recs *r, const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) { perror(path); exit(1); }
    BhRec x;
    size_t got;
    while ((got = fread(&x, 1, sizeof x, f)) == sizeof x) push(r, &x);
    if (got != 0) { fprintf(stderr, "bh-merge: %s ends in a part record\n", path); exit(1); }
    fclose(f);
}

// A receipt: the seat that held it, the game, the order it was written in.
typedef struct { uint16_t seat; uint64_t x; size_t idx; int64_t t; uint32_t v, top; } Recv;

static int cmp_recv(const void *a, const void *b) {
    const Recv *p = a, *q = b;
    if (p->seat != q->seat) return p->seat < q->seat ? -1 : 1;
    if (p->x != q->x) return p->x < q->x ? -1 : 1;
    return p->idx < q->idx ? -1 : p->idx > q->idx;
}

static int cmp_int(const void *a, const void *b) {
    int p = *(const int *)a, q = *(const int *)b;
    return (p > q) - (p < q);
}

int main(int argc, char **argv) {
    if (argc != 2) { fprintf(stderr, "usage: bh-merge RUNDIR\n"); return 2; }
    const char *d = argv[1];
    char path[4096];
    Recs head = { 0 }, all = { 0 };
    snprintf(path, sizeof path, "%s/ev.head", d);
    load(&head, path);

    // The seat files, in seat number order.
    DIR *dir = opendir(d);
    if (!dir) { perror(d); return 1; }
    int *seats = NULL, ns = 0, cap = 0;
    for (struct dirent *e; (e = readdir(dir));) {
        const char *n = e->d_name;
        if (strncmp(n, "ev.", 3) != 0 || !n[3]) continue;
        char *end;
        long s = strtol(n + 3, &end, 10);
        if (*end || s < 0) continue;
        if (ns == cap) { cap = cap ? cap * 2 : 512; seats = realloc(seats, (size_t)cap * sizeof *seats); }
        seats[ns++] = (int)s;
    }
    closedir(dir);
    qsort(seats, (size_t)ns, sizeof *seats, cmp_int);
    snprintf(path, sizeof path, "%s/gids.txt", d);
    FILE *gids = fopen(path, "w");
    if (!gids) { perror(path); return 1; }
    for (int i = 0; i < ns; i++) {
        snprintf(path, sizeof path, "%s/ev.%d", d, seats[i]);
        load(&all, path);
        snprintf(path, sizeof path, "%s/gid.%d", d, seats[i]);
        FILE *g = fopen(path, "r");
        if (g) {
            char line[256];
            while (fgets(line, sizeof line, g)) fprintf(gids, "%d %s", seats[i], line);
            fclose(g);
        }
    }
    fclose(gids);

    // The receipts per receiver and game, in file order, with the running highest version.
    size_t nr = 0;
    for (size_t i = 0; i < all.n; i++) nr += all.p[i].kind == 'R';
    Recv *rv = malloc((nr ? nr : 1) * sizeof *rv);
    nr = 0;
    for (size_t i = 0; i < all.n; i++)
        if (all.p[i].kind == 'R') rv[nr++] = (Recv){ all.p[i].seat, all.p[i].x, i, all.p[i].t, all.p[i].v, 0 };
    qsort(rv, nr, sizeof *rv, cmp_recv);
    long nonmono = 0;
    for (size_t i = 0; i < nr; i++) {
        int first = i == 0 || rv[i].seat != rv[i - 1].seat || rv[i].x != rv[i - 1].x;
        uint32_t top = first ? 0 : rv[i - 1].top;
        if (!first && rv[i].v < top) nonmono++;
        rv[i].top = first || rv[i].v > top ? rv[i].v : top;
    }

    Recs added = { 0 };
    long moves = 0, lost = 0;
    for (size_t i = 0; i < all.n; i++) {
        const BhRec *m = &all.p[i];
        if (m->kind != 'M' || !m->flag) continue;
        moves++;
        uint16_t other = m->seat ^ 1;
        // The group (other, gid): the first receipt with a top >= v_after.
        size_t lo = 0, hi = nr;
        while (lo < hi) {
            size_t mid = (lo + hi) / 2;
            if (rv[mid].seat < other || (rv[mid].seat == other && rv[mid].x < m->x)) lo = mid + 1;
            else hi = mid;
        }
        size_t g0 = lo, g1 = lo;
        while (g1 < nr && rv[g1].seat == other && rv[g1].x == m->x) g1++;
        lo = g0;
        hi = g1;
        while (lo < hi) {
            size_t mid = (lo + hi) / 2;
            if (rv[mid].top < m->v2) lo = mid + 1;
            else hi = mid;
        }
        BhRec p = { .seat = other, .k = m->k, .t = m->t, .d1 = m->d1, .x = m->x, .v = m->v2 };
        if (lo < g1) {
            p.kind = 'P';
            int64_t d2 = rv[lo].t - m->t;
            p.d2 = d2 > INT32_MAX ? INT32_MAX : d2 < INT32_MIN ? INT32_MIN : (int32_t)d2;
        } else {
            p.kind = 'L';
            lost++;
        }
        push(&added, &p);
    }

    snprintf(path, sizeof path, "%s/ev.bin", d);
    FILE *out = fopen(path, "wb");
    if (!out) { perror(path); return 1; }
    for (size_t i = 0; i < head.n; i++)
        if (head.p[i].kind != 'Q' && head.p[i].kind != 'D') fwrite(&head.p[i], sizeof head.p[i], 1, out);
    fwrite(all.p, sizeof *all.p, all.n, out);
    fwrite(added.p, sizeof *added.p, added.n, out);
    for (size_t i = 0; i < head.n; i++)
        if (head.p[i].kind == 'Q' || head.p[i].kind == 'D') fwrite(&head.p[i], sizeof head.p[i], 1, out);
    if (fclose(out) != 0) { perror(path); return 1; }
    printf("bh-merge: %d seat files, %ld applied moves, %ld lost pushes, %ld receipts below an earlier version\n",
           ns, moves, lost, nonmono);
    return 0;
}
