// syn_ebass.h: an electric bass from physics (a new file, v5; Alex: "the original sounds like an electric bass, not a fitted sine").
// A plucked string as a digital waveguide (Karplus-Strong loop with a fractional-delay all-pass and a frequency-dependent loss filter set
// from T60 at the fundamental and at 1 kHz), excited by a finger: a soft displacement (a smoothed triangle peaked at the pluck point) plus a
// little low-passed noise; a magnetic pickup read at a point along the string (the comb of the two travelling waves) with its coil resonance
// (a resonant 2-pole low-pass), an amp tone low-pass and a soft saturation. Nothing here is fitted to the clip: the values are typical of a
// fingered 34-inch-scale bass (pickup 0.2 of the length from the bridge, pluck 0.25, coil resonance 2.5 kHz Q 2, T60 6 s at the fundamental).
// sp 0 T60 at the fundamental s, 1 T60 at 1 kHz s, 2 pluck position (0..0.5), 3 pickup position (0..0.5), 4 coil resonance Hz, 5 coil Q,
//    6 tone low-pass Hz, 7 drive (0 = none), 8 finger noise share, 9 finger softness (excitation low-pass Hz), 10 release s (string damped by the hand),
//    11 attack s (the finger's contact time; 1.5 ms default clicked as a broadband spike on every beat in the chart)
#pragma once
#include "../engine/synth.h"
static void syn_ebass(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; double f0 = mtof(n->pitch), rel = p[10] > 0 ? p[10] : 0.04; NOTE_SPAN(n, n->dur + rel * 8 + 0.01);
    // loss filter first: its delay at f0 is taken out of the loop length so the pitch is exact
    double T0 = p[0] > 0 ? p[0] : 6, T1 = p[1] > 0 ? p[1] : 1.5;
    double g0 = pow(10, -3 / (T0 * f0)), g1 = pow(10, -3 / (T1 * f0));   // per period at f0 and (wanted) at 1 kHz
    double w1 = TAU * 1000 / SR, a = 0.5;   // one-pole y = (1-a) x + a y: solve |H(1 kHz)| = g1/g0
    for (int it = 0; it < 40; it++) { double h = (1 - a) / sqrt(1 - 2 * a * cos(w1) + a * a); if (h > g1 / g0) a += 0.5 / (1 << (it + 1)); else a -= 0.5 / (1 << (it + 1)); a = clampd(a, 0, 0.99); }
    double w0 = TAU * f0 / SR, gd = (a * cos(w0) - a * a) / (1 - 2 * a * cos(w0) + a * a);   // one-pole group delay at f0 (samples)
    double period = SR / f0 - gd; int D = (int)floor(period); double frac = period - D; if (frac < 0.1) { D--; frac += 1; } if (D < 8) return;
    float *buf = calloc(D + 2, sizeof(float)); int hist_n = D * 2 + 4; float *hist = calloc(hist_n, sizeof(float));
    // excitation: displacement of a string plucked at beta (triangle), smoothed by the finger, plus a little noise
    double beta = p[2] > 0 ? p[2] : 0.25; int pk = (int)fmax(1, beta * D); Op sm = {0}; double fs = p[9] > 0 ? p[9] : 1200;
    for (int i = 0; i < D; i++) { double tri = i < pk ? (double)i / pk : (double)(D - i) / (D - pk); buf[i] = (float)(tri + (p[8] > 0 ? p[8] * rn(&rg) : 0)); }
    for (int pass = 0; pass < 3; pass++) for (int i = 0; i < D; i++) buf[i] = (float)op_lp(&sm, buf[i], fs);   // finger softness
    double mean = 0; for (int i = 0; i < D; i++) mean += buf[i]; mean /= D; for (int i = 0; i < D; i++) buf[i] -= (float)mean;
    double ap = (1 - frac) / (1 + frac), apx = 0, apy = 0, lpy = 0;
    double pu = p[3] > 0 ? p[3] : 0.2; int pd = (int)fmax(1, round(2 * pu * D));   // pickup comb: the two travelling waves meet the pickup pd samples apart
    double fc = p[4] > 0 ? p[4] : 2500, q = p[5] > 0 ? p[5] : 2; Svf coil = {0}; Bq tone = bq_lp(p[6] > 0 ? p[6] : 2000, 0.707), dcb = bq_hp(25, 0.7);
    int pos = 0, hp = 0; double drv = p[7];
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR;
        double x = buf[pos];
        double damp = t > n->dur ? exp(-1 / (rel * f0)) : 1;          // the hand stops the string after the gate
        lpy = (1 - a) * x + a * lpy; double y = ap * (lpy - apy) + apx; apx = lpy; apy = y;   // loss low-pass, then the fractional all-pass
        buf[pos] = (float)(y * g0 * damp); pos = (pos + 1) % D;
        hist[hp] = (float)x; double pick = x - hist[(hp - pd + hist_n) % hist_n]; hp = (hp + 1) % hist_n;
        double v = svf(&coil, pick, fc, q, 0, 0); v = bq(&tone, v); v = bq(&dcb, v);
        if (drv > 0) v = tanh(v * (1 + drv)) / tanh(1 + drv);
        double at = p[11] > 0 ? p[11] : 0.0015, env = t < at ? 0.5 - 0.5 * cos(M_PI * t / at) : 1;
        put(L, R, nf, s0 + i, v * env * n->vel, 0);
    }
    free(buf); free(hist);
}
