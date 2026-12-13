// bh_rand.h - the harness's one source of randomness and its think-time draw.
//
// Every random draw of the client (think times, which legal move, the
// WebSocket mask) comes from rng_splitmix64 (shared/c/rng.h) over a state
// derived from BH_SEED. Change BH_SEED here to change every sequence; nothing
// else seeds anything, and nothing reads the time to seed.
#ifndef BH_RAND_H
#define BH_RAND_H

#include "../../../../shared/c/rng.h"   // the harness's own copy: the draws do not move with a milestone

#include <stdint.h>

#define BH_SEED UINT64_C(0x5eed00000000b1e1)

// The stream of seat SEAT: one mix of the seed and the seat number.
static inline uint64_t bh_seat_state(uint64_t seed, int seat) {
    return rng_splitmix64_at(seed ^ ((uint64_t)(uint32_t)seat * RNG_GOLDEN));
}

// The think time before a move, in microseconds: MIN + draw % (SPAN + 1), so
// both ends are inclusive, "0 0" is exactly 0 and "2000000 4000000" is 2 to 4 s.
// MAX below MIN is taken as MAX = MIN. One draw every call, also when SPAN is 0,
// so the sequence does not depend on the think range.
static inline uint64_t bh_think_us(uint64_t *state, uint64_t min_us, uint64_t max_us) {
    uint64_t span = max_us > min_us ? max_us - min_us : 0;
    uint64_t r = rng_splitmix64(state);
    return min_us + (span == UINT64_MAX ? r : r % (span + 1));
}

#endif
