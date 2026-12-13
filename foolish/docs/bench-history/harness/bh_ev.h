// bh_ev.h - the event record of bench-history runs: one fixed 56-byte record an
// event, little-endian, written by bh_core.c and read by bh_merge.c and
// bh_summary.c. Times are CLOCK_MONOTONIC microseconds of the client's box.
//
// THE FILES OF A RUN (RUNDIR):
//   conf.txt     the settings, "key value" lines (text: a handful of lines)
//   ev.head      the launcher's records: O, Q, D
//   ev.<seat>    each seat's records, in the order it wrote them (time order)
//   gid.<seat>   "k gid" lines: the game id behind each game's hash
//   ev.bin       bh-merge's output: every record above, then a P or L record
//                for each applied move
//
// THE RECORD (offsets in bytes):
//   0  u8  kind     'O' 'Q' 'D' 'U' 'G' 'M' 'R' 'E' 'H' 'P' 'L'
//   1  u8  flag     U: ok; G: end (0 over, 1 stall, 2 deadline); M: applied; E: the kind (BH_ERR_*); H: tls
//   2  u16 seat     P and L: the mover's opponent (the seat that should hear the push)
//   4  u32 k        the game index of the seat (M, R, P, L: the game the move was made in)
//   8  i64 t        the main time
//  16  i32 d1       a second time, as t + d1
//  20  i32 d2       a third time, as t + d2
//  24  u64 x        G, M, R, P, L: FNV-1a 64 of the game id; O, D: the epoch time (an IEEE double)
//  32  u32 v        M: play_v; R: the version held; P, L: the move's v_after
//  36  u32 v2       M: v_after
//  40  i32 a        M: why; E: code
//  44  i32 b        M: status
//  48  i32 c        M: code
//  52  u32 pad      0
//
// What each kind holds:
//   O t=t_go x=epoch_s                  the go
//   Q t=t_stop                          the deadline: no move is sent after it
//   D t=t_done x=epoch_s                the end of the run
//   U t=t_start d1=t_end-t ok           a sign-up (before the go)
//   H t=t_start d1=tcp_done-t d2=done-t tls   a connection set up (TCP, then TLS when flag is 1)
//   G t=t_start d1=t_end-t end          a game of a seat
//   M t=t_send d1=t_ack-t               a move and its answer
//   R t=t_recv v                        the seat now holds a board of version v
//   E t a=code flag=kind                an error (kept apart from refused moves)
//   P t=t_send d1=t_ack-t d2=t_recv-t   a push: the opponent first held version >= v at t_recv
//   L t=t_send d1=t_ack-t               a lost push
#ifndef BH_EV_H
#define BH_EV_H

#include <stdint.h>
#include <string.h>

typedef struct {
    uint8_t  kind;
    uint8_t  flag;
    uint16_t seat;
    uint32_t k;
    int64_t  t;
    int32_t  d1, d2;
    uint64_t x;
    uint32_t v, v2;
    int32_t  a, b, c;
    uint32_t pad;
} BhRec;

_Static_assert(sizeof(BhRec) == 56, "BhRec is the 56-byte record of bh_ev.h");
_Static_assert(__BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__, "the record is written as the CPU lays it out: little-endian only");

#define BH_G_OVER     0
#define BH_G_STALL    1
#define BH_G_DEADLINE 2

// The error kinds. A new kind is a new row at the end: old files keep their numbers.
#define BH_ERR_KINDS(X) \
    X(ask) X(cast_refetch) X(connect) X(create) X(envelope) X(http) X(http_io) X(intent) X(intent_refused) \
    X(sign_up) X(stream_closed) X(stream_open) X(ws_frame) X(ws_send) X(stall) X(pair_pipe) X(move_not_sent) \
    X(join) X(stray_ack) X(tls) X(phx_join) X(phx_frame) X(preflight)
#define BH_ERR_ENUM(n) BH_ERR_##n,
enum { BH_ERR_KINDS(BH_ERR_ENUM) BH_ERR_N };
#undef BH_ERR_ENUM

static inline const char *bh_err_name(int i) {
#define BH_ERR_STR(n) #n,
    static const char *const names[] = { BH_ERR_KINDS(BH_ERR_STR) };
#undef BH_ERR_STR
    return i >= 0 && i < BH_ERR_N ? names[i] : "unknown";
}

static inline int bh_err_id(const char *name) {
    for (int i = 0; i < BH_ERR_N; i++)
        if (strcmp(bh_err_name(i), name) == 0) return i;
    return -1;
}

static inline uint64_t bh_gid_hash(const char *s) {
    uint64_t h = 0xcbf29ce484222325ull;
    for (; *s; s++) h = (h ^ (uint8_t)*s) * 0x100000001b3ull;
    return h;
}

static inline uint64_t bh_dbl_bits(double d) { uint64_t u; memcpy(&u, &d, 8); return u; }
static inline double bh_bits_dbl(uint64_t u) { double d; memcpy(&d, &u, 8); return d; }

#endif
