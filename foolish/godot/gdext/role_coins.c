#include "role_coins.h"

#include <math.h>
#include <string.h>

// roleMotion.ts, on the kernel's beat.
#define FLIGHT_MS       (ANIM_TIME_MS * 0.8)
#define HALF_MS         (ANIM_TIME_MS * 0.22)
#define SETTLE_MS       (HALF_MS * 0.3 < 30.0 ? HALF_MS * 0.3 : 30.0)
#define COLLAPSE_MS     (HALF_MS - SETTLE_MS)
#define MAKE_WAY_MS     (FLIGHT_MS - HALF_MS)
#define PASS_SWORD_MS   (FLIGHT_MS / 3.0)
#define FLIGHT_ARM_MS   25.0
#define FRAME_CAP_MS    (1000.0 / 60.0)
#define EDGE_ON         0.001
#define HALF_PI         1.57079632679489661923

void role_coins_reset(RoleCoins *c) { memset(c, 0, sizeof *c); }

static int mark_worn(const RoleCoins *c, int s) {
    if (c->out_mask >> s & 1) return ROLE_NONE;
    if (c->roles.good_mask >> s & 1) return ROLE_CHECK;
    if (c->roles.defender == s) return ROLE_SHIELD;
    if (c->roles.first_attacker == s) return ROLE_LEAD_SWORD;
    return c->table_open ? ROLE_SWORD : ROLE_NONE;
}

static void stand(RoleCoin *k, int mark) {
    k->shown = mark;
    k->turning = false;
}

static void turn(RoleCoin *k, int from, int to, double delay_ms) {
    k->turning = true;
    k->from = from;
    k->to = to;
    k->delay_ms = delay_ms;
    k->elapsed_ms = 0.0;
}

static void advance(RoleCoin *k, int kind, bool departing, bool arriving) {
    const RoleCoin was = *k;
    if (kind == was.kind && departing == was.departing && arriving == was.arriving) return;
    k->kind = kind;
    k->departing = departing;
    k->arriving = arriving;
    const int target = arriving ? ROLE_NONE : kind;
    if (departing && !was.departing) {      // the mark is in the air; the next one turns in
        stand(k, ROLE_NONE);
        if (target) turn(k, ROLE_NONE, target, PASS_SWORD_MS);
        return;
    }
    if (was.arriving && !arriving) {        // the mark that flew here is down
        stand(k, departing ? ROLE_NONE : target);
        return;
    }
    if (arriving && !was.arriving) {        // the old mark turns away before the new one lands
        const int wearing = !was.turning ? was.shown : was.to == kind ? was.from : was.to;
        stand(k, wearing);
        if (wearing) turn(k, wearing, ROLE_NONE, MAKE_WAY_MS);
        return;
    }
    const int resting = was.turning && was.from ? was.from : was.shown;
    if (resting == target) {
        if (was.turning) stand(k, target);
        return;
    }
    k->shown = resting;
    turn(k, resting, target, 0.0);
}

static void advance_all(RoleCoins *c) {
    unsigned departing = 0, arriving = 0;
    for (int i = 0; i < c->n_flights; i++) {
        departing |= 1u << c->flight[i].from;
        arriving  |= 1u << c->flight[i].to;
    }
    for (int s = 0; s < c->n_seats; s++)
        advance(&c->coin[s], mark_worn(c, s), departing >> s & 1, arriving >> s & 1);
}

static void fly(RoleCoins *c, int kind, int from, int to) {
    if (from == to || from < 0 || to < 0 || from >= c->n_seats || to >= c->n_seats) return;
    c->flight[c->n_flights++] = (RoleFlight){ kind, from, to };
}

int role_coins_sync(RoleCoins *c, AnimRoles roles, bool table_open, unsigned out_mask,
                    int n_seats, bool animated) {
    const AnimRoles was = c->roles;
    const bool turns = c->seeded && animated && n_seats == c->n_seats;
    if (c->seeded && n_seats == c->n_seats && table_open == c->table_open && out_mask == c->out_mask
        && was.defender == roles.defender && was.first_attacker == roles.first_attacker
        && was.good_mask == roles.good_mask) return ANIM_CUE_NONE;
    c->seeded = true;
    c->roles = roles;
    c->table_open = table_open;
    c->out_mask = out_mask;
    c->n_seats = n_seats;
    if (!turns) {
        c->n_flights = 0;
        for (int s = 0; s < MAX_PLAYERS; s++) {
            memset(&c->coin[s], 0, sizeof c->coin[s]);
            if (s < n_seats) c->coin[s].kind = c->coin[s].shown = mark_worn(c, s);
        }
        return ANIM_CUE_NONE;
    }
    if (was.defender != roles.defender || was.first_attacker != roles.first_attacker) {
        c->n_flights = 0;
        c->flight_ms = 0.0;
        fly(c, ROLE_SHIELD, was.defender, roles.defender);
        fly(c, ROLE_LEAD_SWORD, was.first_attacker, roles.first_attacker);
    }
    advance_all(c);
    return anim_role_cue(was, roles);
}

// CSS cubic-bezier(0.25, 0.46, 0.45, 0.94).
static double ease(double t) {
    if (t <= 0.0) return 0.0;
    if (t >= 1.0) return 1.0;
    double lo = 0.0, hi = 1.0;
    for (int i = 0; i < 40; i++) {
        const double u = (lo + hi) / 2.0, v = 1.0 - u;
        if (3.0 * 0.25 * u * v * v + 3.0 * 0.45 * u * u * v + u * u * u < t) lo = u; else hi = u;
    }
    const double v = 1.0 - lo;
    return 3.0 * 0.46 * lo * v * v + 3.0 * 0.94 * lo * lo * v + lo * lo * lo;
}

static double coin_frame(const RoleCoin *k, int *face) {
    *face = k->shown;
    if (!k->turning) return 1.0;
    double t = k->elapsed_ms - k->delay_ms;
    *face = k->from;
    if (t < 0.0) return 1.0;
    if (k->from) {
        if (t < COLLAPSE_MS) return fmax(EDGE_ON, cos(t / COLLAPSE_MS * HALF_PI));
        if (t < HALF_MS) return EDGE_ON;
        t -= HALF_MS;
    }
    *face = k->to;
    return k->to ? fmax(EDGE_ON, sin(fmin(1.0, t / HALF_MS) * HALF_PI)) : 1.0;
}

void role_coins_step(RoleCoins *c, double dt_ms, RoleFrame *out) {
    const double dt = fmax(0.0, fmin(dt_ms, FRAME_CAP_MS));
    memset(out, 0, sizeof *out);
    if (c->n_flights > 0) {
        c->flight_ms += dt;
        if (c->flight_ms >= FLIGHT_ARM_MS + FLIGHT_MS) {
            c->n_flights = 0;
            advance_all(c);
        } else {
            out->flight_ppm = (int)(ease((c->flight_ms - FLIGHT_ARM_MS) / FLIGHT_MS) * 1e6);
        }
    }
    for (int s = 0; s < c->n_seats; s++) {
        RoleCoin *k = &c->coin[s];
        if (k->turning) {
            k->elapsed_ms += dt;
            const double total = k->delay_ms + (k->from ? HALF_MS : 0.0) + (k->to ? HALF_MS : 0.0);
            if (k->elapsed_ms >= total) stand(k, k->to);
        }
        out->scale_ppm[s] = (int)(coin_frame(k, &out->face[s]) * 1e6);
    }
}
