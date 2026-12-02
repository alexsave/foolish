// syn_mkick.h: kick for the Miami 00 reproduction (a new file). A sine whose pitch falls exponentially from f_start to f_end, under
// a held-then-falling envelope exp(-(t/T)^q) (the Lyria kick holds about 0.12 s, then falls about 40 dB in 0.15 s), plus a short
// band-passed noise click and optional soft saturation. Phase starts at ph0 (cycles).
// sp 0 f_end Hz, 1 f_start Hz, 2 sweep tau s, 3 T s, 4 q, 5 click level, 6 click centre Hz, 7 click tau s, 8 drive, 9 ph0
#pragma once
#include "../engine/synth.h"
static void syn_mkick(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; NOTE_SPAN(n, p[3] * 2.2 + 0.05);
    double ph = p[9]; Bq cl = bq_bp(p[6] > 0 ? p[6] : 3500, 0.9); double ct = p[7] > 0 ? p[7] : 0.003;
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR, f = p[0] + (p[1] - p[0]) * exp(-t / p[2]);
        ph += f / SR;
        double env = (t < 0.001 ? t / 0.001 : 1) * exp(-pow(t / p[3], p[4]));
        double v = fsin(ph) * env;
        if (p[8] > 0) v = tanh(v * (1 + p[8])) / tanh(1 + p[8]);
        if (p[5] > 0) v += p[5] * bq(&cl, rn(&rg)) * exp(-t / ct);
        put(L, R, nf, s0 + i, v * n->vel, 0);
    }
}
