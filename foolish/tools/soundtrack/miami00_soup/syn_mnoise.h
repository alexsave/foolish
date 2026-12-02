// syn_mnoise.h: noise percussion for the Miami 00 reproduction (a new file): hat/shaker and clap from white noise through two
// resonant band-passes and a high-pass, under a burst envelope. Fitted to the band-time envelopes of the Lyria hits.
// sp 0 band 1 Hz, 1 q1, 2 band 2 Hz, 3 q2, 4 band-2 mix (0..1), 5 high-pass Hz, 6 attack s, 7 decay tau s,
//    8 bursts (1 = one), 9 burst spacing s, 10 tail tau s (last burst), 11 broadband (unfiltered) share 0..1,
//    12-17 (v4) explicit burst times in s after the first (used when sp 12 > 0; irregular trains like the Miami clap's tzzt),
//    18 (v5) stereo decorrelation d (0 = mono; the right channel is sqrt(1-d^2) x + d x2 through its own filters; side/mid = (1-r)/(1+r), r = sqrt(1-d^2))
#pragma once
#include "../engine/synth.h"
static void syn_mnoise(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; int nb = p[8] >= 1 ? (int)p[8] : 1; double sp_ = p[9], tail = p[10] > 0 ? p[10] : p[7];
    double last = p[12] > 0 ? p[11 + (nb - 1 < 7 ? nb - 1 : 6)] : (nb - 1) * sp_; NOTE_SPAN(n, last + fmax(tail, p[7]) * 7 + p[6] + 0.01);
    Bq b1 = bq_bp(p[0], p[1] > 0 ? p[1] : 1), b2 = bq_bp(p[2], p[3] > 0 ? p[3] : 1), h = bq_hp(p[5] > 20 ? p[5] : 20, 0.7);
    double att = p[6] > 0 ? p[6] : 0.0005; Bq c1 = b1, c2 = b2, hr = h; double dd = clampd(p[18], 0, 1), cc = sqrt(1 - dd * dd);
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR, env = 0;
        for (int k = 0; k < nb; k++) { double tk = t - (p[12] > 0 ? (k ? p[11 + (k < 7 ? k : 6)] : 0) : k * sp_); if (tk < 0) continue; double e = (tk < att ? tk / att : 1) * exp(-(tk - (tk < att ? tk : att)) / (k == nb - 1 ? tail : p[7])); if (e > env) env = e; }
        double x = rn(&rg), v = (bq(&b1, x) * (1 - p[4]) + bq(&b2, x) * p[4]) * (1 - p[11]) + x * p[11];
        if (dd > 0) { double xr = cc * x + dd * rn(&rg), vr = (bq(&c1, xr) * (1 - p[4]) + bq(&c2, xr) * p[4]) * (1 - p[11]) + xr * p[11];
            put2(L, R, nf, s0 + i, bq(&h, v) * env * n->vel, bq(&hr, vr) * env * n->vel); }   // put() scales a centred mono source by sqrt(2)*cos(pi/4) = 1: same level
        else put(L, R, nf, s0 + i, bq(&h, v) * env * n->vel, 0);
    }
}
