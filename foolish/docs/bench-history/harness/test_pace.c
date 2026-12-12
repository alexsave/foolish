// test_pace.c - unit test of the move ceiling (bh_pace.h): seat processes that
// take slots at once from the shared schedule get distinct slots, each at
// least 1/RATE s after the one before, and never before the time asked.
//   cc -O2 -Wall -Werror -o test_pace test_pace.c && ./test_pace
#include "bh_pace.h"

#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <unistd.h>

#define PROCS 16
#define TAKES 200

static int cmp(const void *a, const void *b) {
    int64_t x = *(const int64_t *)a, y = *(const int64_t *)b;
    return x < y ? -1 : x > y;
}

int main(void) {
    int fails = 0;
    if (pace_init(500) != 0 || g_pace_gap_us != 2000) { puts("FAIL pace_init 500: gap 2000 us"); return 1; }
    int fd[2];
    if (pipe(fd)) return 1;
    for (int p = 0; p < PROCS; p++) {
        if (fork() == 0) {
            close(fd[0]);
            for (int i = 0; i < TAKES; i++) {
                int64_t now = 1000000 + i;   // all ask at about the same time
                int64_t at = pace_slot(now);
                if (at < now) _exit(3);
                if (write(fd[1], &at, sizeof at) != sizeof at) _exit(4);
            }
            _exit(0);
        }
    }
    close(fd[1]);
    static int64_t all[PROCS * TAKES];
    int n = 0;
    int64_t v;
    while (n < PROCS * TAKES && read(fd[0], &v, sizeof v) == sizeof v) all[n++] = v;
    for (int p = 0; p < PROCS; p++) {
        int st;
        wait(&st);
        if (!WIFEXITED(st) || WEXITSTATUS(st) != 0) { printf("FAIL a seat took a slot before its time (status %d)\n", WEXITSTATUS(st)); fails++; }
    }
    if (n != PROCS * TAKES) { printf("FAIL %d slots, expected %d\n", n, PROCS * TAKES); fails++; }
    qsort(all, (size_t)n, sizeof *all, cmp);
    for (int i = 1; i < n; i++)
        if (all[i] - all[i - 1] < 2000) { printf("FAIL slots %lld and %lld are under 2000 us apart\n", (long long)all[i - 1], (long long)all[i]); fails++; break; }
    // The first slot is the time asked: an idle client is not held back.
    if (n && all[0] != 1000000) { printf("FAIL first slot %lld, expected 1000000\n", (long long)all[0]); fails++; }
    // No ceiling: pace_init(0) leaves the schedule off.
    if (pace_init(0) != 0 || g_pace_next) { puts("FAIL pace_init 0 keeps a schedule"); fails++; }
    puts(fails ? "test_pace: FAILED" : "test_pace: ok");
    return fails != 0;
}
