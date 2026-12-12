// bh_core.c - the bench-history driver core: one load client for every era of
// foolish's backend. It plays GAMES two-player games at once, two seats per game,
// every seat a thread of this one process, so the mover's send and the
// opponent's receipt are stamped on one CLOCK_MONOTONIC. An adapter (bh.h)
// speaks one era's protocol; this file is the same for all of them.
//
//   bh-client -p PORT -g GAMES -t THINK_MIN_US -T THINK_MAX_US -d SECONDS -n NAMEPREFIX -l LABEL -o EVFILE
//
// Each seat signs up, then waits for the go. From the go, each pair plays games
// back to back (the two seats take turns to create) until SECONDS have passed,
// then listens for 3 s more so that late answers and pushes are still counted.
//
// THE EVENT FILE (plain text, one event a line, times in CLOCK_MONOTONIC
// microseconds unless named epoch):
//   C key value                                   the run's settings
//   U seat t_start t_end ok                       a sign-up (before the go: outside every window)
//   O t_go epoch_s                                the go
//   G seat k gid t_start t_end end                a game of a seat: end is over, stall or deadline
//   M seat k gid play_v t_send t_ack v_after applied why status code
//                                                 a move: send to answer; refused when applied is 0
//                                                 (k and gid: the game the move was made in)
//   P seat k gid v t_send t_ack t_recv            a push: SEAT (the mover's opponent) first held a board
//                                                 of version >= v (the move's v_after) at t_recv
//   L seat k gid v t_send t_ack                   a lost push: SEAT never held version v of that game
//   E seat t kind code                            an error (kept apart from refused moves)
//   Q t_stop                                      the deadline: no move is sent after it
//   D t_done epoch_s                              the end of the run
// bh_summary.py reads it.
#include "bh.h"
#include "bh_rand.h"

#include <pthread.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define RING 64        // the receipts kept per seat for push matching
#define PEND 64        // moves per seat whose push the opponent has not had yet
#define STALL_US 60000000
#define GRACE_US 3000000
#define STACK_BYTES (4 << 20)

static int64_t mono_us(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (int64_t)ts.tv_sec * 1000000 + ts.tv_nsec / 1000;
}
static double epoch_s(void) {
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return (double)ts.tv_sec + ts.tv_nsec / 1e9;
}

// ---- the event file: stdio locks the stream for each call, so a line is never torn ----
static FILE *g_ev;
static void ev(const char *fmt, ...) {
    va_list ap;
    va_start(ap, fmt);
    vfprintf(g_ev, fmt, ap);
    va_end(ap);
}

typedef struct { int k; uint32_t v; int64_t t; } Recv;
typedef struct { int k; uint32_t v; int64_t t_send, t_ack; char gid[BH_GID_MAX + 1]; } Pend;

// One game table: its two seats, the game id the creator hands over, and the
// receipts and outstanding pushes of each side.
typedef struct {
    pthread_mutex_t mu;
    pthread_cond_t cv;
    int k_pub;                        // the last game index whose gid is published, -1 none
    char gid[BH_GID_MAX + 1];
    int dead;                         // a seat of the pair has quit
    Recv ring[2][RING];
    int ring_n[2];                    // receipts written, ever (the ring keeps the last RING)
    Pend pend[2][PEND];               // pend[s]: pushes seat side s still waits for
    int npend[2];
} Pair;

typedef struct {
    int id, side;                     // seat id; side 0 or 1 of its pair
    Pair *pair;
    BhAd *ad;
    uint64_t rng;
    int k;                            // the game index being played
    char gid[BH_GID_MAX + 1];
    int pending;                      // a move is out, not yet answered
    int mv_k;                         // the game of the move that is out (its answer can land in the next game)
    char mv_gid[BH_GID_MAX + 1];
    int64_t t_send;
    uint32_t play_v;
    uint32_t refused_v;               // the board the last refused move was made on
    int signed_up;
} Seat;

static Seat *g_seats;
static Pair *g_pairs;
static int g_games;
static uint64_t g_think_min, g_think_max;
static int64_t g_t_go, g_deadline;
static const char *g_prefix = "bh";
static BhNet g_net;

static pthread_mutex_t g_go_mu = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t g_go_cv = PTHREAD_COND_INITIALIZER;
static int g_n_signed, g_go;

// ---- what the adapter reports ----
void bh_note_err(int seat, const char *kind, int code) {
    ev("E %d %lld %s %d\n", seat, (long long)mono_us(), kind, code);
}

void bh_note_recv(int seat, uint32_t version) {
    int64_t t = mono_us();
    Seat *s = &g_seats[seat];
    Pair *p = s->pair;
    pthread_mutex_lock(&p->mu);
    Recv *r = &p->ring[s->side][p->ring_n[s->side]++ % RING];
    r->k = s->k; r->v = version; r->t = t;
    // Every push this seat waited for that this board answers.
    for (int i = 0; i < p->npend[s->side];) {
        Pend *q = &p->pend[s->side][i];
        if (q->k == s->k && q->v <= version) {
            ev("P %d %d %s %u %lld %lld %lld\n", seat, q->k, q->gid, q->v, (long long)q->t_send, (long long)q->t_ack, (long long)t);
            *q = p->pend[s->side][--p->npend[s->side]];
        } else i++;
    }
    pthread_mutex_unlock(&p->mu);
}

void bh_note_ack(int seat, int applied, int why, int status, int code, uint32_t version_after) {
    int64_t t = mono_us();
    Seat *s = &g_seats[seat];
    if (!s->pending) { bh_note_err(seat, "stray_ack", why); return; }
    s->pending = 0;
    int ok = why == 0 && applied;
    ev("M %d %d %s %u %lld %lld %u %d %d %d %d\n", seat, s->mv_k, s->mv_gid, s->play_v, (long long)s->t_send, (long long)t, version_after, ok, why, status, code);
    if (!ok) { s->refused_v = s->play_v; return; }
    // The opponent may hold the new board already (it can come before the answer).
    Pair *p = s->pair;
    int o = s->side ^ 1, oseat = seat ^ 1;
    pthread_mutex_lock(&p->mu);
    int n = p->ring_n[o], first = n > RING ? n - RING : 0;
    for (int i = first; i < n; i++) {
        Recv *r = &p->ring[o][i % RING];
        if (r->k == s->mv_k && r->v >= version_after && r->t >= s->t_send) {
            ev("P %d %d %s %u %lld %lld %lld\n", oseat, s->mv_k, s->mv_gid, version_after, (long long)s->t_send, (long long)t, (long long)r->t);
            pthread_mutex_unlock(&p->mu);
            return;
        }
    }
    if (p->npend[o] == PEND) {   // full: the oldest is reported lost
        Pend *q = &p->pend[o][0];
        ev("L %d %d %s %u %lld %lld\n", oseat, q->k, q->gid, q->v, (long long)q->t_send, (long long)q->t_ack);
        *q = p->pend[o][--p->npend[o]];
    }
    Pend *q = &p->pend[o][p->npend[o]++];
    q->k = s->mv_k; q->v = version_after; q->t_send = s->t_send; q->t_ack = t;
    snprintf(q->gid, sizeof q->gid, "%s", s->mv_gid);
    pthread_mutex_unlock(&p->mu);
}

// ---- one seat ----
static void quit_pair(Seat *s) {
    pthread_mutex_lock(&s->pair->mu);
    s->pair->dead = 1;
    pthread_cond_broadcast(&s->pair->cv);
    pthread_mutex_unlock(&s->pair->mu);
}

// The joiner's wait for game K's id. 0 ok, -1 the pair is gone or the time is up.
static int wait_gid(Seat *s, int k) {
    Pair *p = s->pair;
    int rc = -1;
    pthread_mutex_lock(&p->mu);
    while (!p->dead && p->k_pub < k && mono_us() < g_deadline) {
        struct timespec ts;
        clock_gettime(CLOCK_REALTIME, &ts);
        ts.tv_nsec += 100 * 1000000;
        if (ts.tv_nsec >= 1000000000) { ts.tv_sec++; ts.tv_nsec -= 1000000000; }
        pthread_cond_timedwait(&p->cv, &p->mu, &ts);
    }
    if (p->k_pub >= k) { snprintf(s->gid, sizeof s->gid, "%s", p->gid); rc = 0; }
    pthread_mutex_unlock(&p->mu);
    return rc;
}

// Plays game K to its end, the deadline or a stall. Returns "over", "stall" or "deadline".
static const char *play_game(Seat *s) {
    int64_t think_due = -1, last_change = mono_us();
    uint32_t played_v = 0, retried_v = 0, seen_v = 0;
    for (;;) {
        int64_t now = mono_us();
        if (now >= g_deadline) return "deadline";
        int64_t to = 200000;
        if (think_due >= 0 && think_due - now < to) to = think_due > now ? think_due - now : 0;
        int st = 0, can = 0;
        uint32_t v = 0;
        ad_poll(s->ad, (int)((to + 999) / 1000), &st, &v, &can);
        now = mono_us();
        if (v != seen_v) { seen_v = v; last_change = now; }
        if (st == BH_ST_OVER) return "over";
        if (now - last_change > STALL_US) { bh_note_err(s->id, "stall", (int)v); return "stall"; }
        if (st != BH_ST_PLAY) { think_due = -1; continue; }
        if (s->pending) continue;
        // A refusal at the board it moved on gets one more try on that board.
        if (think_due < 0 && v > 0 && s->refused_v == v && v == played_v && retried_v != v) { retried_v = v; played_v = v - 1; }
        if (think_due < 0 && can && v > played_v) think_due = now + (int64_t)bh_think_us(&s->rng, g_think_min, g_think_max);
        if (think_due >= 0 && now >= think_due) {
            think_due = -1;
            if (!can || v <= played_v) continue;   // the board moved on under the think: think again
            s->pending = 1;
            s->mv_k = s->k;
            snprintf(s->mv_gid, sizeof s->mv_gid, "%s", s->gid);
            s->play_v = v;
            played_v = v;
            s->t_send = mono_us();
            int r = ad_move(s->ad);
            if (r <= 0) {
                s->pending = 0;
                if (r < 0) bh_note_err(s->id, "move_not_sent", (int)v);
            }
        }
    }
}

static void *seat_main(void *arg) {
    Seat *s = arg;
    s->ad = ad_new(&g_net, s->id, &s->rng);
    char name[64];
    snprintf(name, sizeof name, "%s%05d", g_prefix, s->id);
    int64_t t0 = mono_us();
    int ok = s->ad && ad_sign_up(s->ad, name) == 0;
    ev("U %d %lld %lld %d\n", s->id, (long long)t0, (long long)mono_us(), ok);
    s->signed_up = ok;
    pthread_mutex_lock(&g_go_mu);
    g_n_signed++;
    pthread_cond_broadcast(&g_go_cv);
    while (!g_go) pthread_cond_wait(&g_go_cv, &g_go_mu);
    pthread_mutex_unlock(&g_go_mu);
    if (!ok) { quit_pair(s); return NULL; }

    for (s->k = 0; mono_us() < g_deadline; s->k++) {
        int creator = s->side ^ (s->k & 1);   // the two take turns to create (a create limit per account)
        int64_t tg = mono_us();
        if (creator) {
            if (ad_create(s->ad, s->gid, sizeof s->gid) != 0) { bh_note_err(s->id, "create", s->k); quit_pair(s); break; }
            pthread_mutex_lock(&s->pair->mu);
            snprintf(s->pair->gid, sizeof s->pair->gid, "%s", s->gid);
            s->pair->k_pub = s->k;
            pthread_cond_broadcast(&s->pair->cv);
            pthread_mutex_unlock(&s->pair->mu);
        } else {
            if (wait_gid(s, s->k) != 0) break;
            if (ad_join(s->ad, s->gid) != 0) { bh_note_err(s->id, "join", s->k); quit_pair(s); break; }
        }
        const char *end = play_game(s);
        ev("G %d %d %s %lld %lld %s\n", s->id, s->k, s->gid, (long long)tg, (long long)mono_us(), end);
        if (strcmp(end, "deadline") == 0) break;   // keep the game: its last answers and pushes still count
        ad_leave(s->ad);
        if (strcmp(end, "over") != 0) break;
    }
    // Listen on, without moving, so answers and pushes of the last moves still land.
    int64_t until = g_deadline + GRACE_US;
    for (int64_t now; (now = mono_us()) < until;) {
        int st, can;
        uint32_t v;
        ad_poll(s->ad, (int)((until - now) / 1000 < 200 ? (until - now) / 1000 : 200), &st, &v, &can);
    }
    return NULL;
}

static void usage(void) {
    fprintf(stderr, "usage: bh-client -p PORT -g GAMES -t THINK_MIN_US -T THINK_MAX_US -d SECONDS -n NAMEPREFIX -l LABEL -o EVFILE\n");
    exit(2);
}

int main(int argc, char **argv) {
    const char *out = NULL, *label = "";
    double dur = 75;
    int c;
    g_think_max = UINT64_MAX;
    while ((c = getopt(argc, argv, "p:H:g:t:T:d:n:l:o:")) != -1) {
        switch (c) {
        case 'p': g_net.port = atoi(optarg); break;
        case 'H': g_net.host = optarg; break;
        case 'g': g_games = atoi(optarg); break;
        case 't': g_think_min = strtoull(optarg, NULL, 10); break;
        case 'T': g_think_max = strtoull(optarg, NULL, 10); break;
        case 'd': dur = atof(optarg); break;
        case 'n': g_prefix = optarg; break;
        case 'l': label = optarg; break;
        case 'o': out = optarg; break;
        default: usage();
        }
    }
    if (!g_net.port || g_games <= 0 || !out || g_think_max == UINT64_MAX || g_think_max < g_think_min) usage();
    signal(SIGPIPE, SIG_IGN);
    g_ev = fopen(out, "w");
    if (!g_ev) { perror(out); return 1; }
    setvbuf(g_ev, NULL, _IOFBF, 1 << 20);
    ev("C format bh-ev-1\nC adapter %s\nC label %s\nC games %d\nC seats %d\nC think_min_us %llu\nC think_max_us %llu\n"
       "C seed 0x%016llx\nC duration_s %.3f\nC grace_s %.3f\n",
       ad_name(), label, g_games, 2 * g_games, (unsigned long long)g_think_min, (unsigned long long)g_think_max,
       (unsigned long long)BH_SEED, dur, GRACE_US / 1e6);

    int n = 2 * g_games;
    g_seats = calloc((size_t)n, sizeof *g_seats);
    g_pairs = calloc((size_t)g_games, sizeof *g_pairs);
    pthread_t *th = calloc((size_t)n, sizeof *th);
    for (int i = 0; i < g_games; i++) {
        pthread_mutex_init(&g_pairs[i].mu, NULL);
        pthread_cond_init(&g_pairs[i].cv, NULL);
        g_pairs[i].k_pub = -1;
    }
    pthread_attr_t at;
    pthread_attr_init(&at);
    pthread_attr_setstacksize(&at, STACK_BYTES);
    g_deadline = INT64_MAX;
    for (int i = 0; i < n; i++) {
        Seat *s = &g_seats[i];
        s->id = i; s->side = i & 1; s->pair = &g_pairs[i / 2];
        s->rng = bh_seat_state(BH_SEED, i);
        if (pthread_create(&th[i], &at, seat_main, s) != 0) { perror("pthread_create"); return 1; }
    }
    pthread_mutex_lock(&g_go_mu);
    while (g_n_signed < n) pthread_cond_wait(&g_go_cv, &g_go_mu);
    int signed_ok = 0;
    for (int i = 0; i < n; i++) signed_ok += g_seats[i].signed_up;
    g_t_go = mono_us();
    g_deadline = g_t_go + (int64_t)(dur * 1e6);
    ev("O %lld %.6f\n", (long long)g_t_go, epoch_s());
    fprintf(stderr, "bh-client: %d of %d seats signed up; go\n", signed_ok, n);
    g_go = 1;
    pthread_cond_broadcast(&g_go_cv);
    pthread_mutex_unlock(&g_go_mu);
    for (int i = 0; i < n; i++) pthread_join(th[i], NULL);
    ev("Q %lld\n", (long long)g_deadline);
    // What no seat ever received.
    for (int i = 0; i < g_games; i++)
        for (int side = 0; side < 2; side++)
            for (int j = 0; j < g_pairs[i].npend[side]; j++) {
                Pend *q = &g_pairs[i].pend[side][j];
                ev("L %d %d %s %u %lld %lld\n", 2 * i + side, q->k, q->gid, q->v, (long long)q->t_send, (long long)q->t_ack);
            }
    ev("D %lld %.6f\n", (long long)mono_us(), epoch_s());
    fclose(g_ev);
    for (int i = 0; i < n; i++) if (g_seats[i].ad) ad_free(g_seats[i].ad);
    return 0;
}
