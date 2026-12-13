// bh_pace.h - the client's move ceiling (bh-client -r): one schedule of send
// slots, 1/RATE s apart, in a page every seat process shares (made before the
// fork). A seat takes the next free slot and sends at that time, never before,
// so the whole client sends at most RATE moves a second.
#ifndef BH_PACE_H
#define BH_PACE_H

#include <stddef.h>
#include <stdint.h>
#include <sys/mman.h>

static int64_t *g_pace_next;   // the next free slot (CLOCK_MONOTONIC us); NULL: no ceiling
static int64_t g_pace_gap_us;

// 0 ok (RATE 0: no ceiling), -1 the page could not be made.
static int pace_init(double rate) {
    if (rate <= 0) { g_pace_next = NULL; return 0; }
    void *p = mmap(NULL, sizeof *g_pace_next, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    if (p == MAP_FAILED) return -1;
    g_pace_next = p;
    *g_pace_next = 0;
    g_pace_gap_us = (int64_t)(1e6 / rate + 0.5);
    if (g_pace_gap_us < 1) g_pace_gap_us = 1;
    return 0;
}

// Takes the next free slot at or after NOW and returns its time.
static int64_t pace_slot(int64_t now) {
    int64_t cur = __atomic_load_n(g_pace_next, __ATOMIC_ACQUIRE);
    for (;;) {
        int64_t at = cur > now ? cur : now;
        if (__atomic_compare_exchange_n(g_pace_next, &cur, at + g_pace_gap_us, 0, __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) return at;
    }
}

#endif
