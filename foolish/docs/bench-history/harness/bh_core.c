// bh_core.c - the bench-history driver core: one load client for every era of
// foolish's backend. It plays GAMES two-player games at once, two seats per
// game, every seat its own process (as p3load3 did), so each seat links the
// milestone's kernel client as it is. CLOCK_MONOTONIC is one clock for every
// process of the box, so the mover's send and the opponent's receipt compare.
// An adapter (bh.h) speaks one era's protocol; this file is the same for all.
//
//   bh-client [-H HOST] [-S] [-C CAFILE] [-O SECRETFILE] [-r MOVES_PER_S] -p PORT -g GAMES -t THINK_MIN_US -T THINK_MAX_US -d SECONDS -n NAMEPREFIX -l LABEL -o RUNDIR
//
// HOST: the server's name or address (default loopback). SECRETFILE: a file that
// holds the server's CBASE_ORIGIN_SECRET, for a seat that goes to the origin
// direct (CloudFront adds it otherwise). The secret is never written anywhere.
// -S: HTTPS and WSS (TLS 1.2 or newer, the server's certificate verified);
// CAFILE: the PEM bundle to verify it with (default: bh_net.c's search). Each
// seat sets its connections up before the go; an H record times each one.
//
// THE CEILING. -r MOVES_PER_S (0 or absent: none) caps the moves the whole
// client sends: every seat takes a send slot from one schedule in memory the
// seat processes share (slots 1/MOVES_PER_S s apart), and a move goes out at
// its slot, never before. The seat keeps reading its socket while it waits, so
// a push to it is stamped when it arrives. The move's time starts at the send,
// after the wait. A move whose board moved on during the wait is not sent, and
// its slot is lost. conf.txt records the ceiling.
//
// The launcher forks 2 x GAMES seat processes before it touches the network.
// Each seat signs up and reports on the ready pipe. When all have reported, the
// launcher stamps the go, writes RUNDIR/go and closes the go pipe: every seat
// sees the end of the pipe at once. From the go, each pair plays games back to
// back (the two seats take turns to create; the creator hands the game id to
// the other seat on a pipe) until SECONDS have passed, then listens 3 s more.
//
// THE EVENT FILES: bh_ev.h gives the record and the files of a run. The
// launcher writes RUNDIR/conf.txt and RUNDIR/ev.head, each seat RUNDIR/ev.<seat>
// and RUNDIR/gid.<seat>; bh-merge joins them into RUNDIR/ev.bin and adds the
// P and L records.
#include "bh.h"
#include "bh_ev.h"
#include "bh_pace.h"
#include "bh_rand.h"

#include <errno.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define STALL_US 60000000
#define GRACE_US 3000000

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

// ---- the event file of this process ----
static FILE *g_ev, *g_gid;
static void rec(const BhRec *r) {
    if (fwrite(r, sizeof *r, 1, g_ev) != 1) { perror("event file"); _exit(1); }
}
// A time as a difference from the record's main time, in its 32 bits.
static int32_t dt(int64_t later, int64_t t) {
    int64_t d = later - t;
    return d > INT32_MAX ? INT32_MAX : d < INT32_MIN ? INT32_MIN : (int32_t)d;
}

// ---- the seat of this process ----
typedef struct {
    int id;
    BhAd *ad;
    uint64_t rng;
    int to_peer, from_peer;           // the pipes of the pair: game ids out, game ids in
    int k;                            // the game index being played
    char gid[BH_GID_MAX + 1];
    int pending;                      // a move is out, not yet answered
    int mv_k;                         // the game of the move that is out (its answer can land in the next game)
    char mv_gid[BH_GID_MAX + 1];
    int64_t t_send;
    uint32_t play_v;
    uint32_t refused_v;               // the board the last refused move was made on
} Seat;

static Seat g_seat;
static int g_games;
static uint64_t g_think_min, g_think_max;
static int64_t g_deadline;
static const char *g_prefix = "bh";
static BhNet g_net;

// ---- what the adapter reports ----
void bh_note_err(int seat, const char *kind, int code) {
    int id = bh_err_id(kind);
    if (id < 0) { fprintf(stderr, "bh-client: error kind %s is not in bh_ev.h\n", kind); _exit(1); }
    BhRec r = { .kind = 'E', .flag = (uint8_t)id, .seat = (uint16_t)seat, .t = mono_us(), .a = code };
    rec(&r);
}

void bh_note_conn(int seat, int64_t t_start, int64_t t_tcp, int64_t t_done, int tls) {
    BhRec r = { .kind = 'H', .flag = (uint8_t)(tls != 0), .seat = (uint16_t)seat, .t = t_start,
                .d1 = dt(t_tcp, t_start), .d2 = dt(t_done, t_start) };
    rec(&r);
}

int64_t bh_now_us(void) { return mono_us(); }

void bh_note_recv(int seat, uint32_t version) {
    Seat *s = &g_seat;
    if (!s->gid[0]) return;   // the creator's own first board, before the core holds the game id: no move waits on it
    BhRec r = { .kind = 'R', .seat = (uint16_t)seat, .k = (uint32_t)s->k, .t = mono_us(), .x = bh_gid_hash(s->gid), .v = version };
    rec(&r);
}

void bh_note_ack(int seat, int applied, int why, int status, int code, uint32_t version_after) {
    int64_t t = mono_us();
    Seat *s = &g_seat;
    if (!s->pending) { bh_note_err(seat, "stray_ack", why); return; }
    s->pending = 0;
    int ok = why == 0 && applied;
    BhRec r = { .kind = 'M', .flag = (uint8_t)ok, .seat = (uint16_t)seat, .k = (uint32_t)s->mv_k, .t = s->t_send,
                .d1 = dt(t, s->t_send), .x = bh_gid_hash(s->mv_gid), .v = s->play_v, .v2 = version_after,
                .a = why, .b = status, .c = code };
    rec(&r);
    if (!ok) s->refused_v = s->play_v;
}

// ---- the pair's pipe: one game id a line ----
// Reads the next game id from the other seat. 0 ok, -1 the other seat is gone or the time is up.
static int read_gid(Seat *s) {
    int n = 0;
    for (;;) {
        int64_t left = g_deadline - mono_us();
        if (left <= 0) return -1;
        struct pollfd p = { s->from_peer, POLLIN, 0 };
        int r = poll(&p, 1, (int)(left / 1000 + 1));
        if (r < 0 && errno == EINTR) continue;
        if (r <= 0) continue;
        char c;
        ssize_t got = read(s->from_peer, &c, 1);
        if (got < 0 && errno == EINTR) continue;
        if (got <= 0) return -1;
        if (c == '\n') { s->gid[n] = 0; return n > 0 ? 0 : -1; }
        if (n < BH_GID_MAX) s->gid[n++] = c;
    }
}
static void write_gid(Seat *s) {
    char line[BH_GID_MAX + 2];
    int n = snprintf(line, sizeof line, "%s\n", s->gid);
    if (write(s->to_peer, line, (size_t)n) != n) bh_note_err(s->id, "pair_pipe", errno);   // one write under PIPE_BUF: whole or not at all
}

// Plays game K to its end, the deadline or a stall. Returns "over", "stall" or "deadline".
static const char *play_game(Seat *s) {
    int64_t think_due = -1, last_change = mono_us();
    int slotted = 0;   // think_due is a send slot already taken (the ceiling)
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
        if (st != BH_ST_PLAY) { think_due = -1; slotted = 0; continue; }
        if (s->pending) continue;
        // A refusal at the board it moved on gets one more try on that board.
        if (think_due < 0 && v > 0 && s->refused_v == v && v == played_v && retried_v != v) { retried_v = v; played_v = v - 1; }
        if (think_due < 0 && can && v > played_v) think_due = now + (int64_t)bh_think_us(&s->rng, g_think_min, g_think_max);
        if (think_due >= 0 && now >= think_due) {
            think_due = -1;
            if (!can || v <= played_v) { slotted = 0; continue; }   // the board moved on under the think (or the wait): think again
            if (g_pace_next && !slotted) {
                int64_t at = pace_slot(now);
                if (at > now) { think_due = at; slotted = 1; continue; }
            }
            slotted = 0;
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

// The life of one seat process. Returns its exit status.
static int seat_main(Seat *s, const char *rundir, int ready_fd, int go_fd) {
    char path[1024];
    snprintf(path, sizeof path, "%s/ev.%d", rundir, s->id);
    g_ev = fopen(path, "wb");
    if (!g_ev) { perror(path); return 1; }
    setvbuf(g_ev, NULL, _IOFBF, 1 << 18);
    snprintf(path, sizeof path, "%s/gid.%d", rundir, s->id);
    g_gid = fopen(path, "w");
    if (!g_gid) { perror(path); return 1; }
    s->ad = ad_new(&g_net, s->id, &s->rng);
    char name[64];
    snprintf(name, sizeof name, "%s%05d", g_prefix, s->id);
    int64_t t0 = mono_us();
    char ok = s->ad && ad_sign_up(s->ad, name) == 0;
    BhRec u = { .kind = 'U', .flag = (uint8_t)ok, .seat = (uint16_t)s->id, .t = t0, .d1 = dt(mono_us(), t0) };
    rec(&u);
    if (write(ready_fd, &ok, 1) != 1) return 1;
    close(ready_fd);
    char c;
    while (read(go_fd, &c, 1) < 0 && errno == EINTR) {}   // the launcher closes the pipe: the go
    close(go_fd);
    snprintf(path, sizeof path, "%s/go", rundir);
    FILE *g = fopen(path, "r");
    long long t_go = 0, dl = 0;
    if (!g || fscanf(g, "%lld %lld", &t_go, &dl) != 2) { fprintf(stderr, "seat %d: no go file\n", s->id); return 1; }
    fclose(g);
    g_deadline = dl;
    if (!ok) { fclose(g_ev); fclose(g_gid); return 1; }

    for (s->k = 0; mono_us() < g_deadline; s->k++) {
        int creator = (s->id & 1) ^ (s->k & 1);   // the two take turns to create (a create limit per account)
        int64_t tg = mono_us();
        if (creator) {
            if (ad_create(s->ad, s->gid, sizeof s->gid) != 0) { bh_note_err(s->id, "create", s->k); break; }
            write_gid(s);
        } else {
            if (read_gid(s) != 0) break;
            if (ad_join(s->ad, s->gid) != 0) { bh_note_err(s->id, "join", s->k); break; }
        }
        const char *end = play_game(s);
        BhRec gr = { .kind = 'G', .seat = (uint16_t)s->id, .k = (uint32_t)s->k, .t = tg, .d1 = dt(mono_us(), tg), .x = bh_gid_hash(s->gid),
                     .flag = strcmp(end, "over") == 0 ? BH_G_OVER : strcmp(end, "stall") == 0 ? BH_G_STALL : BH_G_DEADLINE };
        rec(&gr);
        fprintf(g_gid, "%d %s\n", s->k, s->gid);
        if (strcmp(end, "deadline") == 0) break;   // keep the game: its last answers and pushes still count
        ad_leave(s->ad);
        s->gid[0] = 0;
        if (strcmp(end, "over") != 0) break;
    }
    close(s->to_peer);   // the other seat sees the end of the pipe if it still waits for a game
    // Listen on, without moving, so answers and pushes of the last moves still land.
    int64_t until = g_deadline + GRACE_US;
    for (int64_t now; (now = mono_us()) < until;) {
        int st, can;
        uint32_t v;
        ad_poll(s->ad, (int)((until - now) / 1000 < 200 ? (until - now) / 1000 : 200), &st, &v, &can);
    }
    fclose(g_ev);
    fclose(g_gid);
    ad_free(s->ad);
    return 0;
}

static void usage(void) {
    fprintf(stderr, "usage: bh-client [-H HOST] [-S] [-C CAFILE] [-O SECRETFILE] [-r MOVES_PER_S] -p PORT -g GAMES -t THINK_MIN_US -T THINK_MAX_US -d SECONDS -n NAMEPREFIX -l LABEL -o RUNDIR\n");
    exit(2);
}

int main(int argc, char **argv) {
    const char *rundir = NULL, *label = "";
    double dur = 75;
    int c;
    g_think_max = UINT64_MAX;
    static char secret[256];
    const char *secret_file = NULL;
    double rate = 0;
    while ((c = getopt(argc, argv, "p:H:SC:O:r:g:t:T:d:n:l:o:")) != -1) {
        switch (c) {
        case 'p': g_net.port = atoi(optarg); break;
        case 'H': g_net.host = optarg; break;
        case 'O': secret_file = optarg; break;
        case 'S': g_net.tls = 1; break;
        case 'C': g_net.ca_file = optarg; break;
        case 'r': rate = atof(optarg); break;
        case 'g': g_games = atoi(optarg); break;
        case 't': g_think_min = strtoull(optarg, NULL, 10); break;
        case 'T': g_think_max = strtoull(optarg, NULL, 10); break;
        case 'd': dur = atof(optarg); break;
        case 'n': g_prefix = optarg; break;
        case 'l': label = optarg; break;
        case 'o': rundir = optarg; break;
        default: usage();
        }
    }
    if (!g_net.port || g_games <= 0 || !rundir || g_think_max == UINT64_MAX || g_think_max < g_think_min) usage();
    if (secret_file) {
        FILE *f = fopen(secret_file, "r");
        if (!f || !fgets(secret, sizeof secret, f)) { fprintf(stderr, "bh-client: cannot read the secret file\n"); return 2; }
        fclose(f);
        secret[strcspn(secret, "\r\n")] = 0;
        g_net.origin_secret = secret;
    }
    if (rate < 0 || (rate > 0 && rate > 1e6)) usage();
    if (pace_init(rate) != 0) { perror("mmap"); return 1; }   // before the fork: every seat shares the page
    signal(SIGPIPE, SIG_IGN);
    int n = 2 * g_games;

    // The pipes: ready (seats to launcher), go (closed by the launcher), and two a pair.
    int ready[2], go[2];
    if (pipe(ready) || pipe(go)) { perror("pipe"); return 1; }
    int (*pp)[2][2] = calloc((size_t)g_games, sizeof *pp);   // pp[pair][d]: seat 2p+d writes [1], the other reads [0]
    if (!pp) { perror("calloc"); return 1; }
    for (int i = 0; i < g_games; i++)
        if (pipe(pp[i][0]) || pipe(pp[i][1])) { perror("pipe (raise ulimit -n)"); return 1; }
    pid_t *pid = calloc(2 * (size_t)(unsigned)g_games, sizeof *pid);   // n seats; unsigned: a range GCC's -Walloc-size-larger-than can bound
    if (!pid) { perror("calloc"); return 1; }
    fflush(NULL);
    for (int i = 0; i < n; i++) {
        pid[i] = fork();
        if (pid[i] < 0) { perror("fork (raise ulimit -u)"); return 1; }
        if (pid[i] == 0) {
            Seat *s = &g_seat;
            s->id = i;
            s->rng = bh_seat_state(BH_SEED, i);
            int p = i / 2, d = i & 1;
            s->to_peer = pp[p][d][1];
            s->from_peer = pp[p][d ^ 1][0];
            for (int j = 0; j < g_games; j++)
                for (int e = 0; e < 2; e++)
                    for (int f = 0; f < 2; f++) {
                        int fd = pp[j][e][f];
                        if (fd != s->to_peer && fd != s->from_peer) close(fd);
                    }
            close(ready[0]);
            close(go[1]);
            _exit(seat_main(s, rundir, ready[1], go[0]));
        }
    }
    close(ready[1]);
    close(go[0]);
    for (int j = 0; j < g_games; j++)
        for (int e = 0; e < 2; e++)
            for (int f = 0; f < 2; f++) close(pp[j][e][f]);

    char path[1024];
    snprintf(path, sizeof path, "%s/conf.txt", rundir);
    FILE *conf = fopen(path, "w");
    if (!conf) { perror(path); return 1; }
    fprintf(conf, "format bh-ev-3\nadapter %s\nlabel %s\ngames %d\nseats %d\nthink_min_us %llu\nthink_max_us %llu\n"
            "seed 0x%016llx\nduration_s %.3f\ngrace_s %.3f\nseat_model process\nhost %s\nport %d\ntls %s\norigin_header %s\n"
            "ceiling_moves_per_s %g\n",
            ad_name(), label, g_games, n, (unsigned long long)g_think_min, (unsigned long long)g_think_max,
            (unsigned long long)BH_SEED, dur, GRACE_US / 1e6, g_net.host ? g_net.host : "loopback", g_net.port,
            g_net.tls ? "on" : "off", g_net.origin_secret ? "sent" : "none", rate);
    snprintf(path, sizeof path, "%s/ev.head", rundir);
    g_ev = fopen(path, "wb");
    if (!g_ev) { perror(path); return 1; }

    int got = 0, signed_ok = 0;
    while (got < n) {
        char b[256];
        ssize_t r = read(ready[0], b, sizeof b);
        if (r < 0 && errno == EINTR) continue;
        if (r <= 0) break;   // every seat gone
        for (ssize_t i = 0; i < r; i++) signed_ok += b[i] == 1;
        got += (int)r;
    }
    int64_t t_go = mono_us();
    int64_t dl = t_go + (int64_t)(dur * 1e6);
    char tmp[1100];
    snprintf(path, sizeof path, "%s/go", rundir);
    snprintf(tmp, sizeof tmp, "%s.tmp", path);
    FILE *g = fopen(tmp, "w");
    if (!g) { perror(tmp); return 1; }
    fprintf(g, "%lld %lld\n", (long long)t_go, (long long)dl);
    fclose(g);
    rename(tmp, path);
    BhRec o = { .kind = 'O', .t = t_go, .x = bh_dbl_bits(epoch_s()) };
    rec(&o);
    fprintf(stderr, "bh-client: %d of %d seats signed up; go\n", signed_ok, n);
    close(go[1]);   // the go
    int failed = 0;
    for (int i = 0; i < n; i++) {
        int st;
        while (waitpid(pid[i], &st, 0) < 0 && errno == EINTR) {}
        if (!WIFEXITED(st) || WEXITSTATUS(st) != 0) failed++;
    }
    BhRec q = { .kind = 'Q', .t = dl };
    rec(&q);
    BhRec d = { .kind = 'D', .t = mono_us(), .x = bh_dbl_bits(epoch_s()) };
    rec(&d);
    fclose(g_ev);
    fprintf(conf, "seats_failed %d\n", failed);
    fclose(conf);
    return 0;
}
