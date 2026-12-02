// syn_m2tom.h: the low-mid roll in Miami 02's kickless bars (a new file): 16th hits at 145-290 Hz whose pitch rises through bar 10
// (measured per hit on the drums stem, written as the note's pitch). A sine dropping from (1 + sweep) x f0 to f0, an exp decay, and a
// band-passed noise share (the snare-like part).
// sp 0 sweep (fraction above f0 at the onset), 1 sweep tau s, 2 decay tau s, 3 noise level, 4 noise centre Hz, 5 noise q, 6 noise tau s
#pragma once
#include "../engine/synth.h"
static void syn_m2tom(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; double f0 = mtof(n->pitch), dec = p[2] > 0 ? p[2] : 0.06; NOTE_SPAN(n, dec * 7 + 0.01);
    Bq bp = bq_bp(p[4] > 0 ? p[4] : 1500, p[5] > 0 ? p[5] : 0.8); double ph = 0, nt = p[6] > 0 ? p[6] : 0.03;
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR, f = f0 * (1 + p[0] * exp(-t / fmax(p[1], 1e-3))); ph += f / SR;
        double v = fsin(ph) * exp(-t / dec) * (t < 0.001 ? t / 0.001 : 1);
        if (p[3] > 0) v += p[3] * bq(&bp, rn(&rg)) * exp(-t / nt);
        put(L, R, nf, s0 + i, v * n->vel, 0);
    }
}
