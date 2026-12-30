// role_coins.h - The role marks over the seats: which mark each seat wears, how it turns
// over when it changes, and the shield and the lead sword that fly to another seat.
//
// The website's rule (RoleCoin.tsx, roleMotion.ts, useRoleMotion.ts). WHEN a mark changes is
// the kernel's (anim_goods_opening, anim_goods_cleared, anim_pass_hand_off).
#ifndef FOOLISH_ROLE_COINS_H
#define FOOLISH_ROLE_COINS_H

#include <stdbool.h>
#include <stdint.h>

#include "anim_plan.h"
#include "game.h"

enum { ROLE_NONE = 0, ROLE_SHIELD = 1, ROLE_LEAD_SWORD = 2, ROLE_SWORD = 3, ROLE_CHECK = 4 };

typedef struct {
    int    kind;                 // the mark this seat has to wear
    bool   departing, arriving;  // its mark flies away, or one flies to it
    int    shown;                // the mark at rest
    bool   turning;
    int    from, to;             // of the turn
    double delay_ms, elapsed_ms;
} RoleCoin;

typedef struct { int kind, from, to; } RoleFlight;

typedef struct {
    bool       seeded;           // a board was shown
    AnimRoles  roles;
    bool       table_open;
    unsigned   out_mask;         // seats that are out
    int        n_seats;
    RoleCoin   coin[MAX_PLAYERS];
    int        n_flights;
    RoleFlight flight[2];
    double     flight_ms;
} RoleCoins;

typedef struct {
    int face[MAX_PLAYERS];       // ROLE_* to draw
    int scale_ppm[MAX_PLAYERS];  // its width, 1000000 = full
    int flight_ppm;              // how far along the flights are, eased
} RoleFrame;

void role_coins_reset(RoleCoins *c);
// The marks are now `roles`. Returns the ANIM_CUE_* to play. `animated` false: no turn.
int  role_coins_sync(RoleCoins *c, AnimRoles roles, bool table_open, unsigned out_mask,
                     int n_seats, bool animated);
// `dt_ms` later: moves every turn and flight on, and says what to draw.
void role_coins_step(RoleCoins *c, double dt_ms, RoleFrame *out);

#endif
