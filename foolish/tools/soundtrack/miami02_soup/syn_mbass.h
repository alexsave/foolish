// syn_mbass.h: additive bass for the Miami 00 reproduction (a new file; copied unchanged for Miami 02). A sine with harmonics 2-7 at levels (dB re the
// fundamental) interpolated between two reference pitches, measured on the Lyria bass stem; mono; optional soft saturation.
// sp 0 attack s, 1 release s, 2 low reference MIDI, 3 high reference MIDI, 4-9 h2..h7 dB at the low reference,
//    10-15 h2..h7 dB at the high reference, 16 drive (0 = none), 17 amp decay tau (0 = hold),
//    18 second-oscillator level (v3: the Lyria bass beats slowly, about 4 Hz, 1.9 dB deep on B2), 19 its offset in Hz
#pragma once
#include "../engine/synth.h"
static void syn_mbass(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; double f0 = mtof(n->pitch), rel = p[1] > 0 ? p[1] : 0.03, att = p[0] > 0 ? p[0] : 0.004;
    NOTE_SPAN(n, n->dur + rel * 7);
    double x = p[3] > p[2] ? clampd((n->pitch - p[2]) / (p[3] - p[2]), 0, 1) : 0, a[8]; a[1] = 1;
    for (int h = 2; h <= 7; h++) a[h] = db2a(p[2 + h] * (1 - x) + p[8 + h] * x);
    double ph = 0, ph2 = r01(&rg);
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR; ph += f0 / SR;
        double v = 0; for (int h = 1; h <= 7; h++) if (f0 * h < SR * 0.45) v += a[h] * fsin(h * ph);
        if (p[18] > 0) { ph2 += (f0 + p[19]) / SR; v += p[18] * fsin(ph2); }
        if (p[16] > 0) v = tanh(v * (1 + p[16])) / tanh(1 + p[16]);
        double env = (t < att ? t / att : 1) * (p[17] > 0 ? exp(-t / p[17]) : 1) * (t > n->dur ? exp(-(t - n->dur) / rel) : 1);
        put(L, R, nf, s0 + i, v * env * n->vel * 0.5, 0);
    }
}
