// syn_m2lead.h: the Miami 02 lead (a new file; the engine is not modified). A detuned saw unison (measured on the Lyria lead's held
// G4 in the outro: every partial spreads by a constant 20-40 cents, so the voices sit about +-25 cents apart; the side channel
// carries the lead almost as strongly as the mid), an optional octave-up saw (the lead's 2nd harmonic is often as strong as its
// fundamental), its own static tone low-pass, and per-note filter automation read from the score data: a 2-pole high-pass and a
// 2-pole low-pass whose cut-offs move linearly over the note (the build's rising high-pass, the outro's closing low-pass).
// sp 0 voices (max 12), 1 detune cents (edge to edge), 2 stereo spread 0..1, 3 octave-up level, 4 tone low-pass (x f0, 0 = none),
//    5 tone q, 6 attack s, 7 release s, 8 square mix, 9 drive (0 = none), 10 vibrato depth cents, 11 vibrato Hz, 12 tone low-pass floor Hz,
//    16 (v3) per-voice pitch jitter, cents rms (a slow random walk per voice, the engine's seeded generator), 17 its corner Hz (0 = 8),
//    18 (v3) breath noise level (white noise through the same filters, following the envelope): Alex heard ours as a 'file-compressed'
//       version; the Lyria lead stem's valleys between harmonics sit 18-20 dB higher than ours (nf_density)
//    19 (v4) per-note tone cut-off spread (sd of a log-normal factor; Alex: "too synth": the Lyria lead's brightness varies between
//       repeats of the same pitch with a 134-cent centroid sd, ours 72), 20 per-note level spread dB sd, 21 per-note detune spread (sd fraction)
//    15 irregular detune spacing (1 = the 7-voice supersaw offsets; needs sp 0 = 7)
//    13 filter-envelope amount (the tone cut-off is x(1 + amount) at the onset), 14 its decay tau s (it11: the Lyria lead's 6-15 kHz
//       falls 6 dB in 38 ms after each onset, ours held for 140 ms: metrics_v2 T6)
// per note (from lead.ev): p[0] hp Hz at the start, p[1] lp Hz at the start, p[2] hp Hz at the end, p[3] lp Hz at the end
#pragma once
#include "../engine/synth.h"
static void syn_m2lead(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; int nv = p[0] > 0 ? (int)fmin(12, p[0]) : 7; double f0 = mtof(n->pitch), rel = p[7] > 0 ? p[7] : 0.05, att = p[6] > 0 ? p[6] : 0.004;
    NOTE_SPAN(n, n->dur + rel * 7);
    double ph[13], dt[13], gl[13], gr[13];
    for (int k = 0; k < nv; k++) {
        // v2 (Alex: "a bit buzzy: check for accidental LFOs"): evenly spaced voices beat at ONE rate and its multiples (55 cents over 7
        // voices = 2.1 Hz at G4, 4.2 at h2 ...: the modulation spectrum showed that comb, the original has none). sp 15 = 1 uses an
        // irregular spacing (the classic 7-voice supersaw offsets, measured on the JP-8000 by Szabo), so the beat rates never line up
        static const double IRR[7] = {-1.0, -0.5716, -0.1775, 0.0, 0.1810, 0.5650, 0.9766};
        double x = nv > 1 ? 2.0 * k / (nv - 1) - 1 : 0; if (p[15] > 0 && nv == 7) x = IRR[k];
        ph[k] = r01(&rg); dt[k] = f0 * pow(2, x * p[1] / 2 / 1200) / SR;
        double pan = x * (p[2] > 0 ? p[2] : 0.8) * ((k & 1) ? 1 : -1); double a = (pan + 1) * M_PI / 4; gl[k] = cos(a); gr[k] = sin(a);
    }
    double oph = r01(&rg), odt = 2 * f0 / SR, vph = r01(&rg), jy[13] = {0}, jc = 1 - exp(-TAU * (p[17] > 0 ? p[17] : 8) / SR), jn = sqrt((2 - jc) / jc);
    Svf tl = {0}, trr = {0}, hl1 = {0}, hr1 = {0}, ll1 = {0}, lr1 = {0};
    double hp0 = n->p[0] > 0 ? n->p[0] : 20, lp0 = n->p[1] > 0 ? n->p[1] : 20000, hp1 = n->p[2] > 0 ? n->p[2] : hp0, lp1 = n->p[3] > 0 ? n->p[3] : lp0;
    // per-note variation from the note's own seeded generator, drawn after the voice phases
    double vtone = p[19] > 0 ? exp(p[19] * rgauss(&rg)) : 1, vlev = p[20] > 0 ? db2a(p[20] * rgauss(&rg)) : 1, vdet = p[21] > 0 ? fmax(0.3, 1 + p[21] * rgauss(&rg)) : 1;
    for (int k = 0; k < nv; k++) dt[k] = f0 / SR + (dt[k] - f0 / SR) * vdet;
    double tone = p[4] > 0 ? fmax(p[12], f0 * p[4]) * vtone : 0, norm = 1 / sqrt(nv), aal = 0, aar = 0;
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR, l = 0, r = 0, vib = p[10] > 0 ? pow(2, p[10] / 1200 * fsin(vph)) : 1;
        if (p[10] > 0) vph += p[11] / SR;
        for (int k = 0; k < nv; k++) { double d = dt[k] * vib;
            if (p[16] > 0) { jy[k] += jc * (rgauss(&rg) - jy[k]); d *= pow(2, p[16] * jn * jy[k] / 1200); }
            ph[k] += d; if (ph[k] >= 1) ph[k] -= 1; if (ph[k] < 0) ph[k] += 1;
            double s = osc_saw(ph[k], d) * (1 - p[8]) + p[8] * osc_sq(ph[k], d, 0.5); l += s * gl[k]; r += s * gr[k]; }
        l *= norm; r *= norm;
        if (p[18] > 0) { double nl = rn(&rg), nr = rn(&rg); l += p[18] * nl; r += p[18] * nr; }
        if (p[3] > 0) { double d = odt * vib; oph += d; if (oph >= 1) oph -= 1; double s = osc_saw(oph, d) * p[3]; l += s; r += s; }
        if (tone > 0) { double tc = tone * (1 + (p[13] > 0 ? p[13] * exp(-t / fmax(p[14], 1e-3)) : 0));
            l = svf(&tl, l, tc, p[5] > 0 ? p[5] : 0.7, 0, 0); r = svf(&trr, r, tc, p[5] > 0 ? p[5] : 0.7, 0, 0); }
        double x = n->dur > 0 ? clampd(t / n->dur, 0, 1) : 0, fh = hp0 + (hp1 - hp0) * x, fl = lp0 + (lp1 - lp0) * x, hl, hr;
        // the drive comes BEFORE the automated filters (it09: after them it rebuilt the highs the outro's closing low-pass had removed)
        if (p[9] > 0) { double k = tanh(1 + p[9]); l = tanh_aa(&aal, l * (1 + p[9])) / k; r = tanh_aa(&aar, r * (1 + p[9])) / k; }
        // the drive also makes difference tones between the detuned voices (a few Hz up to tens of Hz): the high-pass never goes under
        // half the fundamental (it01-it04 charts: ours had a low rumble under the lead in the build where the original has none)
        fh = fmax(fh, p[9] > 0 ? f0 * 0.5 : 0);
        if (fh > 25) { svf(&hl1, l, fh, 0.707, 0, &hl); svf(&hr1, r, fh, 0.707, 0, &hr); l = hl; r = hr; }
        if (fl < 19000) { l = svf(&ll1, l, fl, 0.707, 0, 0); r = svf(&lr1, r, fl, 0.707, 0, 0); }
        double env = (t < att ? t / att : 1) * (t > n->dur ? exp(-(t - n->dur) / rel) : 1), g = env * n->vel * 0.4 * vlev;
        put2(L, R, nf, s0 + i, l * g, r * g);
    }
}
