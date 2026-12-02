// syn_mcrash.h: crash for the Miami 00 reproduction (a new file; copied unchanged for Miami 02). White noise, high-passed, through a low-pass whose cutoff falls
// from fc0 to fc1 (time constant ftau: the measured crash darkens from about 10 kHz to 3 kHz over 2 s), exponential decay;
// left and right are independent noise (a wide cymbal).
// sp 0 decay tau s, 1 hp Hz, 2 fc0 Hz, 3 fc1 Hz, 4 ftau s, 5 attack s
#pragma once
#include "../engine/synth.h"
static void syn_mcrash(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; NOTE_SPAN(n, p[0] * 7 + 0.05);
    Bq hl = bq_hp(p[1] > 0 ? p[1] : 2000, 0.7), hr = hl; Svf al = {0}, ar = {0}; double att = p[5] > 0 ? p[5] : 0.002;
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR, fc = p[3] + (p[2] - p[3]) * exp(-t / fmax(p[4], 1e-3));
        double env = (t < att ? t / att : 1) * exp(-t / p[0]);
        double l = svf(&al, bq(&hl, rn(&rg)), fc, 0.7, 0, 0), r = svf(&ar, bq(&hr, rn(&rg)), fc, 0.7, 0, 0);
        put2(L, R, nf, s0 + i, l * env * n->vel, r * env * n->vel);
    }
}
