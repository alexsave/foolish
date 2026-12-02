// syn_mpluck.h: additive pluck for the Miami 00 reproduction (a new file; the engine core is not modified).
// Two layers of harmonics (the note and an octave above it), each partial h with amplitude h^-tilt, through a low-pass whose
// cutoff (absolute Hz) falls from fc0 to fc1 with time constant ftau after the attack; a two-stage amplitude decay, higher
// partials decaying faster; left and right detuned against each other for width. Measured on the Lyria pluck (other stem):
// strong 2nd harmonic (octave layer), weak odd partials, partials above ~2 kHz fading within ~50 ms.
// sp 0 octave-layer level, 1 tilt (note layer), 2 fc0 Hz, 3 fc1 Hz, 4 ftau s, 5 low-pass order, 6 tau1 s, 7 slow share,
//    8 tau2 s, 9 release s, 10 attack s, 11 L/R detune cents, 12 harmonics per layer (max 16), 13 tilt (octave layer),
//    14 HF decay exponent (tau_h = tau1 * (f/1 kHz)^-x for f > 1 kHz), 15 odd-harmonic weight of the note layer (1 = all),
//    19 HF exponent of the slow decay (tau2_h = tau2 * (f/1 kHz)^-x for f > 1 kHz)
//    20 octave-layer fade pitch (MIDI; the layer fades out above it over about 4 semitones; 0 = never): the Lyria notes above B5 have no octave layer
// per note: n->p[0] > 0 multiplies both cut-offs (the brightness of that note; the Lyria pluck is brighter in loop 1)
//    21 (v6) unison detune cents: two more copies of every partial at +-this, same in left and right (their beating is the 8-32 Hz
//       roughness metrics_v2 found in the original and missing in ours), 22 unison level (relative), 23 noise bed level (white noise
//       high-passed at 1.2 kHz under the amp envelope: the original's 1.5-3 kHz harmonic-to-noise ratio is 9 dB, ours was 19)
//    16 attack click level (high-passed noise burst, the broadband line at each Lyria pluck onset), 17 click tau s, 18 click high-pass Hz
#pragma once
#include "../engine/synth.h"
static void syn_mpluck(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; double f0 = mtof(n->pitch), rel = p[9] > 0 ? p[9] : 0.08, att = p[10] > 0 ? p[10] : 0.002;
    double tail = fmax(p[8], p[6]) * 5; NOTE_SPAN(n, fmin(n->dur + rel * 7, tail + 0.05));
    int H = p[12] > 0 ? (int)fmin(16, p[12]) : 8; int np = 0; double fr[96], a0[96], ph[2][96], tauh[96], tau2h[96];
    double dc = p[11] / 2400;   // half the detune, in octaves
    for (int lay = 0; lay < 2; lay++) for (int h = 1; h <= H; h++) {
        double f = f0 * h * (lay ? 2 : 1); if (f * pow(2, fabs(dc)) > SR * 0.45) break;
        double ofade = p[20] > 0 ? 1 / (1 + exp((n->pitch - p[20]) / 1.5)) : 1;
        double a = lay ? p[0] * ofade * pow(h, -p[13]) : pow(h, -p[1]) * ((h & 1) && h > 1 ? p[15] : 1);
        if (a <= 0) continue;
        fr[np] = f; a0[np] = a; ph[0][np] = r01(&rg); ph[1][np] = ph[0][np];   // the same start phase left and right: the detune alone widens (independent phases made L and R uncorrelated)
        tauh[np] = f > 1000 && p[14] > 0 ? p[6] * pow(f / 1000, -p[14]) : p[6];
        tau2h[np] = f > 1000 && p[19] > 0 ? p[8] * pow(f / 1000, -p[19]) : p[8]; np++;
    }
    int nbase = np;
    if (p[21] > 0 && p[22] > 0) for (int k = 0; k < nbase; k++) for (int sgn = -1; sgn <= 1; sgn += 2) {   // unison copies (v6)
        double f = fr[k] * pow(2, sgn * p[21] / 1200); if (f > SR * 0.45 || np >= 96) continue;
        fr[np] = f; a0[np] = a0[k] * p[22]; ph[0][np] = r01(&rg); ph[1][np] = ph[0][np]; tauh[np] = tauh[k]; tau2h[np] = tau2h[k]; np++;
    }
    double ord = p[5] > 0 ? p[5] : 2, gl[96]; const int CR = 32; Bq nzh = bq_hp(1200, 0.7); double nzl = p[23];
    Bq chl = bq_hp(p[18] > 0 ? p[18] : 3000, 0.7); double ctau = p[17] > 0 ? p[17] : 0.004;
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR;
        if (i % CR == 0) { double fc = (p[3] + (p[2] - p[3]) * exp(-t / fmax(p[4], 1e-4))) * (n->p[0] > 0 ? n->p[0] : 1);
            for (int k = 0; k < np; k++) { double x = fr[k] / fc; double lp = 1 / sqrt(1 + pow(x, 2 * ord));
                double e = (1 - p[7]) * exp(-t / fmax(tauh[k], 1e-4)) + p[7] * exp(-t / fmax(tau2h[k], 1e-4)); gl[k] = a0[k] * lp * e; } }
        double env = (t < att ? t / att : 1) * (t > n->dur ? exp(-(t - n->dur) / rel) : 1);
        double l = 0, r = 0;
        for (int k = 0; k < np; k++) { double fl = fr[k] * (1 - dc * 0.693147), frr = fr[k] * (1 + dc * 0.693147);
            ph[0][k] += fl / SR; ph[1][k] += frr / SR; l += gl[k] * fsin(ph[0][k]); r += gl[k] * fsin(ph[1][k]); }
        double g = env * n->vel * 0.35;
        if (nzl > 0) { double e1 = (1 - p[7]) * exp(-t / fmax(p[6], 1e-4)) + p[7] * exp(-t / fmax(p[8], 1e-4)); double z = nzl * e1 * bq(&nzh, rn(&rg)); l += z; r += z; }
        if (p[16] > 0 && t < ctau * 8) { double ce = p[16] * exp(-t / ctau), cn = bq(&chl, rn(&rg)); l += ce * cn; r += ce * cn; }   // one click, centred (independent L/R noise made the highs too wide)
        put2(L, R, nf, s0 + i, l * g, r * g);
    }
}
