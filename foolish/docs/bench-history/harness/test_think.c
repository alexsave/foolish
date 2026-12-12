// test_think.c - the think-time draw (bh_rand.h): both ends inclusive, "0 0"
// is exactly 0, and one seed gives one sequence.
//
//   cc -std=gnu11 -O2 -Wall -Wextra -Werror test_think.c -o test_think && ./test_think
#include "bh_rand.h"

#include <stdio.h>
#include <stdlib.h>

static int g_fail;
#define CHECK(c, ...) do { if (!(c)) { g_fail++; printf("FAIL %s:%d %s: ", __FILE__, __LINE__, #c); printf(__VA_ARGS__); printf("\n"); } } while (0)

// Draws N times over [MIN, MAX]: every draw inside, and both ends seen.
static void range_case(uint64_t min, uint64_t max, int n) {
    uint64_t s = bh_seat_state(BH_SEED, 7);
    int lo = 0, hi = 0, out = 0;
    for (int i = 0; i < n; i++) {
        uint64_t t = bh_think_us(&s, min, max);
        if (t < min || t > max) out++;
        if (t == min) lo = 1;
        if (t == max) hi = 1;
    }
    CHECK(out == 0, "range %llu..%llu: %d draws outside", (unsigned long long)min, (unsigned long long)max, out);
    CHECK(lo, "range %llu..%llu: the low end never drawn", (unsigned long long)min, (unsigned long long)max);
    CHECK(hi, "range %llu..%llu: the high end never drawn", (unsigned long long)min, (unsigned long long)max);
}

int main(void) {
    // "0 0" is exactly zero, every time.
    uint64_t s = bh_seat_state(BH_SEED, 0);
    int nonzero = 0;
    for (int i = 0; i < 10000; i++) if (bh_think_us(&s, 0, 0) != 0) nonzero++;
    CHECK(nonzero == 0, "think 0 0 drew %d nonzero values", nonzero);

    // Both ends inclusive: "0 1" draws 1 too, a small range draws its top.
    range_case(0, 1, 1000);
    range_case(5, 7, 1000);
    range_case(2000000, 2000003, 1000);

    // "2000000 4000000" stays inside 2 to 4 s.
    s = bh_seat_state(BH_SEED, 3);
    int out = 0;
    for (int i = 0; i < 100000; i++) { uint64_t t = bh_think_us(&s, 2000000, 4000000); if (t < 2000000 || t > 4000000) out++; }
    CHECK(out == 0, "think 2 to 4 s: %d draws outside", out);

    // One seed, one sequence: two streams from the same seed and seat agree,
    // another seat differs, and the first draws are pinned.
    uint64_t a = bh_seat_state(BH_SEED, 11), b = bh_seat_state(BH_SEED, 11), c = bh_seat_state(BH_SEED, 12);
    int differ = 0, same_as_other = 0;
    for (int i = 0; i < 1000; i++) {
        uint64_t x = bh_think_us(&a, 2000000, 4000000), y = bh_think_us(&b, 2000000, 4000000), z = bh_think_us(&c, 2000000, 4000000);
        if (x != y) differ++;
        if (x == z) same_as_other++;
    }
    CHECK(differ == 0, "same seed and seat: %d draws differ", differ);
    CHECK(same_as_other < 10, "seats 11 and 12 share %d draws", same_as_other);
    s = bh_seat_state(BH_SEED, 0);
    uint64_t got[4];
    for (int i = 0; i < 4; i++) got[i] = bh_think_us(&s, 2000000, 4000000);
    if (getenv("BH_PRINT_GOLDEN")) printf("golden %llu %llu %llu %llu\n", (unsigned long long)got[0], (unsigned long long)got[1], (unsigned long long)got[2], (unsigned long long)got[3]);
    static const uint64_t want[4] = { 3870585, 2648345, 2223407, 2448268 };   // BH_SEED, seat 0, 2 to 4 s
    for (int i = 0; i < 4; i++) CHECK(got[i] == want[i], "seat 0 draw %d is %llu, pinned %llu", i, (unsigned long long)got[i], (unsigned long long)want[i]);

    printf("%s\n", g_fail ? "test_think: FAILED" : "test_think: ok");
    return g_fail != 0;
}
