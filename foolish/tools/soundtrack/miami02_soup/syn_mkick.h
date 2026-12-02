// syn_mkick.h: kick for the Miami 00 reproduction (a new file; copied unchanged for Miami 02). A sine whose pitch falls exponentially from f_start to f_end, under
// a held-then-falling envelope exp(-(t/T)^q) (the Lyria kick holds about 0.12 s, then falls about 40 dB in 0.15 s), plus a short
// band-passed noise click and optional soft saturation. Phase starts at ph0 (cycles).
// sp 0 f_end Hz, 1 f_start Hz, 2 sweep tau s, 3 T s, 4 q, 5 click level, 6 click centre Hz, 7 click tau s, 8 drive, 9 ph0,
//    10 (Miami 02 v3) late glide: the end pitch itself keeps falling towards f_end x sp10 (0 = off), 11 its onset s, 12 its time
//       constant s (the Lyria kick's body falls 44 -> 36 -> 34 -> 26 Hz at 0.15 / 0.25 / 0.3 / 0.35 s; ours held 44 Hz and Alex heard it
//       as cut off too soon), 13 extra tail: a second, slower envelope exp(-t / sp13) mixed in at sp14 (0 = none)
#pragma once
#include "../engine/synth.h"
static void syn_mkick(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; NOTE_SPAN(n, fmax(p[3] * 2.2 + 0.05, p[13] > 0 ? p[13] * 7 : 0));
    double ph = p[9]; Bq cl = bq_bp(p[6] > 0 ? p[6] : 3500, 0.9); double ct = p[7] > 0 ? p[7] : 0.003;
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR, fe = p[10] > 0 && t > p[11] ? p[0] * (p[10] + (1 - p[10]) * exp(-(t - p[11]) / fmax(p[12], 1e-3))) : p[0];
        double f = fe + (p[1] - p[0]) * exp(-t / p[2]);
        ph += f / SR;
        double env = (t < 0.001 ? t / 0.001 : 1) * exp(-pow(t / p[3], p[4]));
        if (p[13] > 0 && p[14] > 0) env = fmax(env, p[14] * exp(-t / p[13]) * (t < 0.001 ? t / 0.001 : 1));
        double v = fsin(ph) * env;
        if (p[8] > 0) v = tanh(v * (1 + p[8])) / tanh(1 + p[8]);
        if (p[5] > 0) v += p[5] * bq(&cl, rn(&rg)) * exp(-t / ct);
        put(L, R, nf, s0 + i, v * n->vel, 0);
    }
}
