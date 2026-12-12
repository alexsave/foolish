// bh.h - the line between the driver core (bh_core.c) and one adapter.
//
// The core owns the game flow, the think time, the clocks, the rendezvous of
// the two seats of a game, the push matching and the event file. An adapter
// owns one protocol era: its transport and the kernel client of its own
// commit. Each seat is its own process: the adapter holds one seat, and
// reports back through the bh_note_* calls in that process.
#ifndef BH_H
#define BH_H

#include <stdint.h>

#define BH_GID_MAX 64

// What the adapter says the seat's table is.
#define BH_ST_NONE   0   // no board yet
#define BH_ST_LOBBY  1
#define BH_ST_PLAY   2
#define BH_ST_OVER   3

typedef struct BhAd BhAd;   // the adapter's per-seat state

typedef struct {
    int         port;
    const char *host;           // a name or an address; NULL: loopback
    const char *origin_secret;  // the server's CBASE_ORIGIN_SECRET when the seat goes direct; NULL or "": none
    int         tls;            // 1: HTTPS and WSS
    const char *ca_file;        // a PEM bundle to verify the server with; NULL: the default search (bh_net.c)
} BhNet;

// ---- the adapter: one implementation per protocol era ----
const char *ad_name(void);                                   // for the event file's C lines
BhAd *ad_new(const BhNet *net, int seat, uint64_t *rng);     // rng: the seat's stream, owned by the core
int   ad_sign_up(BhAd *a, const char *name);                 // 0 ok
int   ad_create(BhAd *a, char *gid, int cap);                // 0 ok; the creator holds the game
int   ad_join(BhAd *a, const char *gid);                     // 0 ok
// Waits up to timeout_ms for input and handles what came. The table the
// adapter now holds: *status (BH_ST_*), *version, *can_move (a legal move
// other than a wait exists for this seat).
void  ad_poll(BhAd *a, int timeout_ms, int *status, uint32_t *version, int *can_move);
int   ad_move(BhAd *a);                                      // 1 sent, 0 nothing legal, -1 refused before the wire
void  ad_leave(BhAd *a);                                     // the game is over: stop hearing it
void  ad_free(BhAd *a);

// ---- the core: what an adapter reports ----
// A board of the seat's current game arrived (a push or a view): stamped now.
void bh_note_recv(int seat, uint32_t version);
// The seat's last move was answered. APPLIED 1: the table took it. Else WHY
// (the protocol's refusal), STATUS (the table's verdict) and CODE say why not.
void bh_note_ack(int seat, int applied, int why, int status, int code, uint32_t version_after);
// Anything that went wrong: KIND one of bh_ev.h's BH_ERR_KINDS, CODE its number.
void bh_note_err(int seat, const char *kind, int code);
// A connection was set up: TCP done at t_tcp, TLS (when tls is 1) done at t_done.
void bh_note_conn(int seat, int64_t t_start, int64_t t_tcp, int64_t t_done, int tls);
// The core's clock (CLOCK_MONOTONIC microseconds).
int64_t bh_now_us(void);

#endif
