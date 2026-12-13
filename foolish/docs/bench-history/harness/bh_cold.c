// bh_cold.c (bh-cold) - N first requests at once, for the cold starts of a
// Lambda era. Each request is its own process with its own new connection, so
// N requests that land on a function with no warm container start N new ones.
// The processes connect first, then wait at one go (a pipe the launcher
// closes), then each sends one GET and times it from the send to the answer.
//
//   bh-cold -H HOST [-p 443] [-S] [-C CAFILE] [-O SECRETFILE] [-A KEYFILE] [-n 20] [-P /health]
//
// -A KEYFILE (the Supabase eras): sends the key in the file (a project's anon key)
// as "apikey" and "Authorization: Bearer", as supabase-js does, so the gateway's
// JWT check passes and the GET reaches the edge function (which boots for it).
//
// One line a request on stdout: "cold I STATUS REQUEST_MS CONNECT_MS"
// (CONNECT_MS: TCP and TLS, before the go). The Lambda side (Init Duration,
// Duration) comes from the function's REPORT lines, which run.sh reads.
#include "bh_net.h"

#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define MAX_N 200

static int64_t mono_us(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (int64_t)ts.tv_sec * 1000000 + ts.tv_nsec / 1000;
}
// bh_net.c reports each connection here; bh-cold keeps the last one's times.
static int64_t g_conn_us;
void bh_note_conn(int seat, int64_t t_start, int64_t t_tcp, int64_t t_done, int tls) {
    (void)seat; (void)t_tcp; (void)tls;
    g_conn_us = t_done - t_start;
}
int64_t bh_now_us(void) { return mono_us(); }
void bh_note_err(int seat, const char *kind, int code) { fprintf(stderr, "bh-cold: request %d: %s %d\n", seat, kind, code); }

static void usage(void) {
    fprintf(stderr, "usage: bh-cold -H HOST [-p PORT] [-S] [-C CAFILE] [-O SECRETFILE] [-A KEYFILE] [-n N] [-P PATH]\n");
    exit(2);
}

int main(int argc, char **argv) {
    BnTarget t = { .port = 443, .extra = "" };
    const char *path = "/health", *secret_file = NULL, *key_file = NULL;
    int n = 20, c;
    while ((c = getopt(argc, argv, "H:p:SC:O:A:n:P:")) != -1) {
        switch (c) {
        case 'H': t.host = optarg; break;
        case 'p': t.port = atoi(optarg); break;
        case 'S': t.tls = 1; break;
        case 'C': t.ca_file = optarg; break;
        case 'O': secret_file = optarg; break;
        case 'A': key_file = optarg; break;
        case 'n': n = atoi(optarg); break;
        case 'P': path = optarg; break;
        default: usage();
        }
    }
    if (!t.host || n < 1 || n > MAX_N || path[0] != '/') usage();
    static char extra[4608];
    int xn = 0;
    if (secret_file) {
        char secret[256];
        FILE *f = fopen(secret_file, "r");
        if (!f || !fgets(secret, sizeof secret, f)) { fprintf(stderr, "bh-cold: cannot read the secret file\n"); return 2; }
        fclose(f);
        secret[strcspn(secret, "\r\n")] = 0;
        xn += snprintf(extra + xn, sizeof extra - (size_t)xn, "X-Cbase-Origin: %s\r\n", secret);
        t.extra = extra;
    }
    if (key_file) {
        char key[2048];
        FILE *f = fopen(key_file, "r");
        if (!f || !fgets(key, sizeof key, f)) { fprintf(stderr, "bh-cold: cannot read the key file\n"); return 2; }
        fclose(f);
        key[strcspn(key, "\r\n")] = 0;
        xn += snprintf(extra + xn, sizeof extra - (size_t)xn, "apikey: %s\r\nAuthorization: Bearer %s\r\n", key, key);
        t.extra = extra;
    }
    int ready[2], go[2], out[2];
    if (pipe(ready) || pipe(go) || pipe(out)) { perror("pipe"); return 1; }
    fflush(NULL);
    for (int i = 0; i < n; i++) {
        pid_t p = fork();
        if (p < 0) { perror("fork"); return 1; }
        if (p == 0) {
            close(ready[0]);
            close(go[1]);
            close(out[0]);
            t.seat = i;
            BnConn *conn = bn_open(&t);
            char r = conn ? 1 : 0;
            if (write(ready[1], &r, 1) != 1) _exit(1);
            char g;
            while (read(go[0], &g, 1) < 0 && errno == EINTR) {}   // the go: the launcher closes the pipe
            char line[160];
            int st = -1;
            int64_t t0 = mono_us(), t1 = t0;
            if (conn) {
                static unsigned char body[1 << 16];
                size_t bl = 0;
                int close_after = 0;
                st = bn_request(conn, &t, "GET", path, "", NULL, 0, 60000, body, sizeof body, &bl, &close_after);
                t1 = mono_us();
            }
            int ln = snprintf(line, sizeof line, "cold %d %d %.3f %.3f\n", i, st, (t1 - t0) / 1000.0, g_conn_us / 1000.0);
            if (write(out[1], line, (size_t)ln) != ln) _exit(1);   // one write under PIPE_BUF: whole or not at all
            _exit(conn && st > 0 ? 0 : 1);
        }
    }
    close(ready[1]);
    close(go[0]);
    close(out[1]);
    int got = 0, up = 0;
    char b;
    while (got < n) {
        ssize_t r = read(ready[0], &b, 1);
        if (r < 0 && errno == EINTR) continue;
        if (r <= 0) break;
        got++;
        up += b == 1;
    }
    fprintf(stderr, "bh-cold: %d of %d connected; go\n", up, n);
    close(go[1]);
    char buf[4096];
    ssize_t r;
    while ((r = read(out[0], buf, sizeof buf)) != 0) {
        if (r < 0 && errno == EINTR) continue;
        if (r < 0) break;
        fwrite(buf, 1, (size_t)r, stdout);
    }
    int failed = 0;
    for (int i = 0; i < n; i++) {
        int st;
        while (wait(&st) < 0 && errno == EINTR) {}
        if (!WIFEXITED(st) || WEXITSTATUS(st) != 0) failed++;
    }
    fprintf(stderr, "bh-cold: %d of %d requests failed\n", failed, n);
    return failed != 0;
}
