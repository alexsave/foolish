// syn_sweep.h: a falling resonant peak on noise (the descending filter ridge of Seoul 11's intro), a new file: changes nothing in the engine.
// The centre follows an exponential approach f(t) = fe + (fs - fe) exp(-t / tau) (measured: fs 15 kHz, fe 2 kHz, tau 0.94 s from 0.1 s).
// sp 0 Q (0 = 6), 1 attack s, 2 release s, 3 second peak at this ratio of f (0 = none), 4 its level re the first, 5 high-pass Hz of the noise
// note p[0] fs Hz, p[1] fe Hz, p[2] tau s. All randomness from the note's own Rng (the engine's seeded generator).
// Curve mode (note p[0] < 0): the centre follows the measured breakpoint curve g_swc (seconds after the note onset, Hz; log-interpolated),
// filled by the score from data/sweep_curve.tab (the broad falling band: 15 kHz at 0.1 s to 2.5 kHz at 3.1 s and 1 kHz at 4.5 s).
#pragma once
#include "../engine/synth.h"
static double g_swc_t[64], g_swc_f[64]; static int g_swc_n;
static double swc_at(double t) {
    if (g_swc_n < 1) return 2000; if (t <= g_swc_t[0]) return g_swc_f[0];
    for (int i = 1; i < g_swc_n; i++) if (t < g_swc_t[i]) { double x = (t - g_swc_t[i - 1]) / (g_swc_t[i] - g_swc_t[i - 1]); return g_swc_f[i - 1] * pow(g_swc_f[i] / g_swc_f[i - 1], x); }
    return g_swc_f[g_swc_n - 1];
}

static void syn_sweep(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp, q = p[0] > 0 ? p[0] : 6, att = p[1] > 0 ? p[1] : 0.01, rel = p[2] > 0 ? p[2] : 0.2;
    double fs = n->p[0] > 0 ? n->p[0] : 15000, fe = n->p[1] > 0 ? n->p[1] : 2000, tau = n->p[2] > 0 ? n->p[2] : 0.94;
    NOTE_SPAN(n, n->dur + rel * 6);
    Svf a = {0}, b = {0}, c = {0}, d = {0}; Bq hl = bq_hp(p[5] > 0 ? p[5] : 200, 0.7), hr = hl;
    double g = sqrt(1.0 / q);   // keeps the band power roughly independent of Q
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR, f = n->p[0] < 0 ? swc_at(t) : fe + (fs - fe) * exp(-t / tau), wl = bq(&hl, rgauss(&rg)), wr = bq(&hr, rgauss(&rg)), bl, br, bl2 = 0, br2 = 0;
        svf(&a, wl, f, q, &bl, 0); svf(&b, wr, f, q, &br, 0);
        if (p[3] > 0) { svf(&c, wl, f * p[3], q, &bl2, 0); svf(&d, wr, f * p[3], q, &br2, 0); }
        double env = (t < att ? 0.5 - 0.5 * cos(M_PI * t / att) : 1) * (t > n->dur ? exp(-(t - n->dur) / rel) : 1);
        double v = env * n->vel * g * 0.5;
        put2(L, R, nf, s0 + i, (bl + p[4] * bl2) * v, (br + p[4] * br2) * v);
    }
}
