// bh_summary.c - the numbers of one bench-history run, from its merged records
// (bh_ev.h) and its conf.txt.
//
//   bh-summary EVBIN [--conf CONF] [--warmup 10] [--window 60] [--cpu-mac LOG | --cpu-linux LOG]
//   bh-summary --table SUMMARY...     one Markdown row per summary.txt
//
// CONF defaults to conf.txt beside EVBIN. The window is [t_go + warmup,
// t_go + warmup + window] on the client's CLOCK_MONOTONIC. A move is in the
// window when its answer (t_ack) is; a push or a lost push when the answer of
// the move it carries is. Sign-ups and the connections set up before the go
// are outside every window and reported apart. Prints key=value lines; the run
// script keeps them as summary.txt. The CPU logs come from bh-cpu (bh_cpu.c).
#include "bh_ev.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// ---- small growable arrays ----
typedef struct { double *p; size_t n, cap; } Dv;
static void dv_push(Dv *v, double x) {
    if (v->n == v->cap) {
        v->cap = v->cap ? v->cap * 2 : 1024;
        v->p = realloc(v->p, v->cap * sizeof *v->p);
        if (!v->p) { perror("bh-summary"); exit(1); }
    }
    v->p[v->n++] = x;
}
static int cmp_d(const void *a, const void *b) {
    double p = *(const double *)a, q = *(const double *)b;
    return (p > q) - (p < q);
}
static void dv_sort(Dv *v) { qsort(v->p, v->n, sizeof *v->p, cmp_d); }
// The percentile rule: index int(q * (n - 1) + 0.5) of the sorted values.
static double pct(const Dv *v, double q) {
    if (!v->n) return NAN;
    size_t i = (size_t)(q * (double)(v->n - 1) + .5);
    return v->p[i < v->n - 1 ? i : v->n - 1];
}
static double last(const Dv *v) { return v->n ? v->p[v->n - 1] : NAN; }

// ---- a string counter, printed in byte order ----
typedef struct { char k[96]; long n; } Cnt;
typedef struct { Cnt *p; size_t n, cap; } Counter;
static void cnt_add(Counter *c, const char *k) {
    for (size_t i = 0; i < c->n; i++)
        if (strcmp(c->p[i].k, k) == 0) { c->p[i].n++; return; }
    if (c->n == c->cap) { c->cap = c->cap ? c->cap * 2 : 16; c->p = realloc(c->p, c->cap * sizeof *c->p); }
    snprintf(c->p[c->n].k, sizeof c->p[c->n].k, "%s", k);
    c->p[c->n++].n = 1;
}
static long cnt_get(const Counter *c, const char *k) {
    for (size_t i = 0; i < c->n; i++)
        if (strcmp(c->p[i].k, k) == 0) return c->p[i].n;
    return 0;
}
static int cmp_cnt(const void *a, const void *b) { return strcmp(((const Cnt *)a)->k, ((const Cnt *)b)->k); }
static long cnt_sum(const Counter *c) { long s = 0; for (size_t i = 0; i < c->n; i++) s += c->p[i].n; return s; }

// ---- conf.txt ----
static char g_conf[64][2][128];
static int g_nconf;
static void conf_copy(char dst[128], const char *src) {
    size_t k = strnlen(src, 127);
    memcpy(dst, src, k);
    dst[k] = 0;
}
static void conf_load(const char *path) {
    FILE *f = fopen(path, "r");
    if (!f) return;
    char line[512];
    while (fgets(line, sizeof line, f) && g_nconf < 64) {
        line[strcspn(line, "\r\n")] = 0;
        char *sp = strchr(line, ' ');
        if (!sp) continue;
        *sp = 0;
        conf_copy(g_conf[g_nconf][0], line);   // a key or value past 127 bytes is cut, on purpose
        conf_copy(g_conf[g_nconf][1], sp + 1);
        g_nconf++;
    }
    fclose(f);
}
static const char *conf(const char *k) {
    const char *v = "";
    for (int i = 0; i < g_nconf; i++)
        if (strcmp(g_conf[i][0], k) == 0) v = g_conf[i][1];   // the last one wins
    return v;
}

// ---- time series of the CPU logs ----
typedef struct { double *t, *v; size_t n, cap; } Ser;
static void ser_push(Ser *s, double t, double v) {
    if (s->n == s->cap) {
        s->cap = s->cap ? s->cap * 2 : 512;
        s->t = realloc(s->t, s->cap * sizeof *s->t);
        s->v = realloc(s->v, s->cap * sizeof *s->v);
    }
    s->t[s->n] = t;
    s->v[s->n++] = v;
}
// Linear between the samples around t; the end values outside them.
static double interp(const Ser *s, double t) {
    if (!s->n) return NAN;
    if (t <= s->t[0]) return s->v[0];
    for (size_t i = 0; i + 1 < s->n; i++) {
        double t0 = s->t[i], v0 = s->v[i], t1 = s->t[i + 1], v1 = s->v[i + 1];
        if (t1 >= t) return t1 > t0 ? v0 + (v1 - v0) * (t - t0) / (t1 - t0) : v1;
    }
    return s->v[s->n - 1];
}

static int tokens(char *line, char **tok, int max) {
    int n = 0;
    for (char *p = strtok(line, " \t\r\n"); p && n < max; p = strtok(NULL, " \t\r\n")) tok[n++] = p;
    return n;
}

static void cpu_mac(const char *path, double e0, double e1, long moves) {
    FILE *f = fopen(path, "r");
    if (!f) { perror(path); exit(1); }
    Ser s = { 0 };
    char line[512], *tok[16];
    while (fgets(line, sizeof line, f)) {
        int n = tokens(line, tok, 16);
        if (n >= 3 && strcmp(tok[0], "P") == 0) ser_push(&s, strtod(tok[1], NULL), strtod(tok[2], NULL));
    }
    fclose(f);
    double c = interp(&s, e1) - interp(&s, e0);
    printf("cpu_source=mac_ps_rig_only\nserver_cpu_s=%.3f\nserver_cpu_us_per_move=%.1f\nserver_cpu_of_one_core_pct=%.1f\n",
           c, moves ? c * 1e6 / (double)moves : NAN, 100 * c / (e1 - e0));
}

typedef struct { char key[32], comm[64]; Ser cpu, wait; } Thr;

static int cmp_thr(const void *a, const void *b) { return strcmp(((const Thr *)a)->key, ((const Thr *)b)->key); }

static Thr *thr_get(Thr **th, size_t *n, size_t *cap, const char *key) {
    for (size_t i = 0; i < *n; i++)
        if (strcmp((*th)[i].key, key) == 0) return &(*th)[i];
    if (*n == *cap) { *cap = *cap ? *cap * 2 : 64; *th = realloc(*th, *cap * sizeof **th); }
    Thr *t = &(*th)[(*n)++];
    memset(t, 0, sizeof *t);
    snprintf(t->key, sizeof t->key, "%s", key);
    snprintf(t->comm, sizeof t->comm, "?");
    return t;
}

static void cpu_linux(const char *path, double e0, double e1, long moves) {
    FILE *f = fopen(path, "r");
    if (!f) { perror(path); exit(1); }
    double clk = 100.0;
    Ser S[8] = { 0 }, P = { 0 };
    Thr *th = NULL;
    size_t nth = 0, cth = 0;
    int have_w = 0;
    char line[1024], *tok[32];
    while (fgets(line, sizeof line, f)) {
        int n = tokens(line, tok, 32);
        if (!n) continue;
        if (strcmp(tok[0], "K") == 0 && n >= 2) clk = strtod(tok[1], NULL);
        else if (strcmp(tok[0], "S") == 0 && n >= 10) {
            double t = strtod(tok[1], NULL);
            for (int i = 0; i < 8; i++) ser_push(&S[i], t, strtod(tok[2 + i], NULL));
        } else if (strcmp(tok[0], "P") == 0 && n >= 4) {
            ser_push(&P, strtod(tok[1], NULL), strtod(tok[2], NULL) + strtod(tok[3], NULL));
        } else if (strcmp(tok[0], "T") == 0 && n >= 5) {
            char key[32];
            snprintf(key, sizeof key, "T%s", tok[2]);
            Thr *t = thr_get(&th, &nth, &cth, key);
            ser_push(&t->cpu, strtod(tok[1], NULL), strtod(tok[3], NULL) + strtod(tok[4], NULL));
            snprintf(t->comm, sizeof t->comm, "%s", n > 6 ? tok[6] : "?");
        } else if (strcmp(tok[0], "W") == 0 && n >= 5) {   // schedstat: W epoch tid run_ns wait_ns slices
            char key[32];
            snprintf(key, sizeof key, "T%s", tok[2]);
            Thr *t = thr_get(&th, &nth, &cth, key);
            ser_push(&t->wait, strtod(tok[1], NULL), strtod(tok[4], NULL));
            have_w = 1;
        }
    }
    fclose(f);
    double pt = (interp(&P, e1) - interp(&P, e0)) / clk;
    printf("cpu_source=linux_proc\nserver_cpu_s=%.3f\nserver_cpu_us_per_move=%.1f\nserver_cpu_of_one_core_pct=%.1f\n",
           pt, moves ? pt * 1e6 / (double)moves : NAN, 100 * pt / (e1 - e0));
    if (S[0].n) {
        double d[8], tot = 0;
        for (int i = 0; i < 8; i++) d[i] = interp(&S[i], e1) - interp(&S[i], e0);
        for (int i = 0; i < 8; i++) tot += d[i];
        printf("box_busy_pct=%.2f\n", tot != 0 ? 100 * (tot - d[3] - d[4]) / tot : NAN);
    }
    qsort(th, nth, sizeof *th, cmp_thr);
    for (size_t i = 0; i < nth; i++) {
        if (!th[i].cpu.n) continue;
        double dt = (interp(&th[i].cpu, e1) - interp(&th[i].cpu, e0)) / clk;
        if (dt > 0) {
            printf("thread_%s_%s_cpu_s=%.3f\n", th[i].key + 1, th[i].comm, dt);
            printf("thread_%s_%s_cpu_us_per_move=%.1f\n", th[i].key + 1, th[i].comm, moves ? dt * 1e6 / (double)moves : NAN);
            if (have_w && th[i].wait.n)
                printf("thread_%s_%s_runq_wait_ms=%.1f\n", th[i].key + 1, th[i].comm,
                       (interp(&th[i].wait, e1) - interp(&th[i].wait, e0)) / 1e6);
        }
    }
}

static const char *COLS[] = { "label", "games", "moves_per_s", "move_p50_ms", "move_p99_ms", "move_max_ms", "push_p50_ms",
                              "push_p99_ms", "push_max_ms", "push_lost", "refused", "errors_in_window",
                              "cast_refetch_in_window", "server_cpu_us_per_move", "server_cpu_of_one_core_pct", "cpu_source" };
#define NCOLS (sizeof COLS / sizeof COLS[0])

static void table(int n, char **paths) {
    printf("|");
    for (size_t c = 0; c < NCOLS; c++) printf(" %s |", COLS[c]);
    printf("\n|");
    for (size_t c = 0; c < NCOLS; c++) printf("---|");
    printf("\n");
    for (int i = 0; i < n; i++) {
        char val[NCOLS][256];
        memset(val, 0, sizeof val);
        FILE *f = fopen(paths[i], "r");
        if (!f) { perror(paths[i]); exit(1); }
        char line[1024];
        while (fgets(line, sizeof line, f)) {
            line[strcspn(line, "\n")] = 0;
            char *eq = strchr(line, '=');
            if (!eq) continue;
            *eq = 0;
            for (size_t c = 0; c < NCOLS; c++)
                if (strcmp(line, COLS[c]) == 0) snprintf(val[c], sizeof val[c], "%s", eq + 1);
        }
        fclose(f);
        printf("|");
        for (size_t c = 0; c < NCOLS; c++) printf(" %s |", val[c]);
        printf("\n");
    }
}

int main(int argc, char **argv) {
    if (argc > 1 && strcmp(argv[1], "--table") == 0) { table(argc - 2, argv + 2); return 0; }
    const char *ev = NULL, *confp = NULL, *cmac = NULL, *clin = NULL;
    double warmup = 10, window = 60;
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--conf") == 0 && i + 1 < argc) confp = argv[++i];
        else if (strcmp(argv[i], "--warmup") == 0 && i + 1 < argc) warmup = strtod(argv[++i], NULL);
        else if (strcmp(argv[i], "--window") == 0 && i + 1 < argc) window = strtod(argv[++i], NULL);
        else if (strcmp(argv[i], "--cpu-mac") == 0 && i + 1 < argc) cmac = argv[++i];
        else if (strcmp(argv[i], "--cpu-linux") == 0 && i + 1 < argc) clin = argv[++i];
        else if (!ev && argv[i][0] != '-') ev = argv[i];
        else { fprintf(stderr, "usage: bh-summary EVBIN [--conf CONF] [--warmup S] [--window S] [--cpu-mac LOG | --cpu-linux LOG]\n"); return 2; }
    }
    if (!ev) { fprintf(stderr, "usage: bh-summary EVBIN ...\n"); return 2; }
    char cbuf[4096];
    if (!confp) {
        snprintf(cbuf, sizeof cbuf, "%s", ev);
        char *sl = strrchr(cbuf, '/');
        if (sl) snprintf(sl + 1, sizeof cbuf - (size_t)(sl + 1 - cbuf), "conf.txt");
        else snprintf(cbuf, sizeof cbuf, "conf.txt");
        confp = cbuf;
    }
    conf_load(confp);

    FILE *f = fopen(ev, "rb");
    if (!f) { perror(ev); return 1; }
    BhRec *r = NULL;
    size_t n = 0, cap = 0;
    for (;;) {
        if (n == cap) { cap = cap ? cap * 2 : 1 << 16; r = realloc(r, cap * sizeof *r); }
        if (fread(&r[n], sizeof *r, 1, f) != 1) break;
        n++;
    }
    fclose(f);

    int have_go = 0;
    int64_t t_go = 0;
    double go_epoch = 0;
    for (size_t i = 0; i < n; i++)
        if (r[i].kind == 'O') { have_go = 1; t_go = r[i].t; go_epoch = bh_bits_dbl(r[i].x); }
    if (!have_go) { fprintf(stderr, "bh-summary: no O record (the run never started)\n"); return 1; }
    double w0 = (double)t_go + warmup * 1e6;
    double w1 = w0 + window * 1e6;
#define INW(t) (w0 <= (double)(t) && (double)(t) < w1)

    Dv rtt = { 0 }, push = { 0 }, su = { 0 }, tcp = { 0 }, hs = { 0 };
    Counter refused = { 0 }, errs_w = { 0 }, errs_all = { 0 };
    long moves = 0, applied = 0, lost = 0, push_neg = 0, nU = 0, su_ok = 0, g_over = 0, g_stall = 0, g_dl = 0;
    long nH = 0, nH_tls = 0, nH_win = 0;
    for (size_t i = 0; i < n; i++) {
        const BhRec *x = &r[i];
        int64_t ack = x->t + x->d1;
        switch (x->kind) {
        case 'M':
            if (!INW(ack)) break;
            moves++;
            dv_push(&rtt, (double)(ack - x->t) / 1000);
            if (x->flag) applied++;
            else {
                char k[96];
                snprintf(k, sizeof k, "why%d_status%d_code%d", x->a, x->b, x->c);
                cnt_add(&refused, k);
            }
            break;
        case 'P':
            if (INW(ack)) dv_push(&push, (double)(x->t + x->d2 - x->t) / 1000);
            break;
        case 'L':
            if (INW(ack)) lost++;
            break;
        case 'E':
            if (INW(x->t)) cnt_add(&errs_w, bh_err_name(x->flag));
            cnt_add(&errs_all, bh_err_name(x->flag));
            break;
        case 'U':
            nU++;
            su_ok += x->flag;
            dv_push(&su, (double)(x->t + x->d1 - x->t) / 1000);
            break;
        case 'G':
            g_over += x->flag == BH_G_OVER;
            g_stall += x->flag == BH_G_STALL;
            g_dl += x->flag == BH_G_DEADLINE;
            break;
        case 'H':
            nH++;
            nH_tls += x->flag;
            if (INW(x->t)) nH_win++;
            dv_push(&tcp, (double)x->d1 / 1000);
            if (x->flag) dv_push(&hs, (double)(x->d2 - x->d1) / 1000);
            break;
        }
    }
    dv_sort(&rtt);
    dv_sort(&push);
    dv_sort(&su);
    dv_sort(&tcp);
    dv_sort(&hs);
    for (size_t i = 0; i < push.n; i++) push_neg += push.p[i] < 0;
    qsort(refused.p, refused.n, sizeof *refused.p, cmp_cnt);
    qsort(errs_all.p, errs_all.n, sizeof *errs_all.p, cmp_cnt);

    printf("label=%s\nadapter=%s\ngames=%s\nthink_us=%s..%s\nseed=%s\n", conf("label"), conf("adapter"), conf("games"),
           conf("think_min_us"), conf("think_max_us"), conf("seed"));
    printf("warmup_s=%g\nwindow_s=%g\n", warmup, window);
    printf("moves=%ld\nmoves_applied=%ld\nmoves_per_s=%.1f\n", moves, applied, (double)applied / window);
    printf("move_p50_ms=%.2f\nmove_p95_ms=%.2f\nmove_p99_ms=%.2f\nmove_max_ms=%.2f\n", pct(&rtt, .5), pct(&rtt, .95),
           pct(&rtt, .99), last(&rtt));
    printf("push_n=%zu\npush_p50_ms=%.2f\npush_p95_ms=%.2f\npush_p99_ms=%.2f\npush_max_ms=%.2f\n", push.n, pct(&push, .5),
           pct(&push, .95), pct(&push, .99), last(&push));
    printf("push_lost=%ld\npush_neg=%ld\nrefused=%ld\n", lost, push_neg, cnt_sum(&refused));
    for (size_t i = 0; i < refused.n; i++) printf("refused_%s=%ld\n", refused.p[i].k, refused.p[i].n);
    printf("errors_in_window=%ld\n", cnt_sum(&errs_w) - cnt_get(&errs_w, "cast_refetch"));
    printf("cast_refetch_in_window=%ld\n", cnt_get(&errs_w, "cast_refetch"));
    for (size_t i = 0; i < errs_all.n; i++) printf("err_run_%s=%ld\n", errs_all.p[i].k, errs_all.p[i].n);
    printf("signup_n=%ld\nsignup_ok=%ld\nsignup_p50_ms=%.1f\nsignup_max_ms=%.1f\n", nU, su_ok, pct(&su, .5), last(&su));
    printf("games_over=%ld\ngames_stall=%ld\ngames_deadline=%ld\n", g_over, g_stall, g_dl);
    if (nH) {
        // The connections: set up before the go (a sign-up-phase number), unless the window count says otherwise.
        printf("conn_n=%ld\nconn_tls=%ld\nconn_in_window=%ld\n", nH, nH_tls, nH_win);
        printf("tcp_connect_p50_ms=%.2f\ntcp_connect_max_ms=%.2f\n", pct(&tcp, .5), last(&tcp));
        if (hs.n) printf("tls_handshake_p50_ms=%.2f\ntls_handshake_p99_ms=%.2f\ntls_handshake_max_ms=%.2f\n", pct(&hs, .5),
                         pct(&hs, .99), last(&hs));
    }
    double e0 = go_epoch + warmup, e1 = e0 + window;
    if (cmac) cpu_mac(cmac, e0, e1, applied);
    if (clin) cpu_linux(clin, e0, e1, applied);
    return 0;
}
