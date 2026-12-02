// syn_saw_jn.h: syn_saw plus per-voice random-walk pitch jitter, per-voice amplitude shimmer and a noise bed.
// A new file: it includes synth.h and changes nothing in it. Register with syn_track("arp_jn", syn_saw_jn).
// Parameters 0-9 are exactly syn_saw's (same meaning, same random draws in the same order), 10-19 are new, so with 10-19 at 0
// (and the noise level 0) the output is bit-identical to syn_saw.
// sp 0 voices (max 8), 1 detune cents, 2 cutoff base mult, 3 env amount mult, 4 env tau, 5 q, 6 amp decay tau (0 = hold), 7 release,
//    8 square mix, 9 attack,
//    10 jitter Hz       rms of each voice's own random frequency offset, in Hz at the fundamental (harmonic h moves h times as much)
//    11 jitter rate Hz  corner of the walk (one-pole low-pass of white gauss noise; 0 = 15 Hz)
//    12 shimmer         rms of each voice's random amplitude modulation (0..1 of its level); gives every partial a line width
//                       that does not grow with the harmonic number
//    13 shimmer rate Hz corner of that modulation (0 = 10 Hz)
//    14 noise level     broadband noise bed mixed in after the filter, in units of the white noise whose spectral density at 5 kHz
//                       is the same (so the level is the same density at 5 kHz for every tilt); follows the amp envelope
//    15 noise HP Hz     high-pass corner of the bed (0 = none)
//    16 noise tilt      dB per octave, 0 (white) to -6 (brown above 100 Hz), pink is -3
// All randomness comes from the note's own Rng (the engine's seeded generator): the draws after the phases are the extra ones.
#pragma once
#include "../engine/synth.h"

static void syn_saw_jn(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; int nv = p[0] > 0 ? (int)p[0] : 2; if (nv > 8) nv = 8; double f0 = mtof(n->pitch), rel = p[7] > 0 ? p[7] : 0.05;
    NOTE_SPAN(n, n->dur + rel * 7);
    double ph[8], dt[8], pn[8]; Svf a = {0}, b = {0};
    for (int k = 0; k < nv; k++) { ph[k] = r01(&rg); double c = nv > 1 ? p[1] * (2.0 * k / (nv - 1) - 1) : 0; dt[k] = f0 * pow(2, c / 1200) / SR; pn[k] = nv > 1 ? (2.0 * k / (nv - 1) - 1) * 0.7 : 0; }
    // the new state
    double jhz = p[10], jfc = p[11] > 0 ? p[11] : 15, shm = p[12], sfc = p[13] > 0 ? p[13] : 10;
    double ja = 1 - exp(-TAU * jfc / SR), jn = 1 / sqrt(ja / (2 - ja)), sa = 1 - exp(-TAU * sfc / SR), sn = 1 / sqrt(sa / (2 - sa));
    double jy[8] = {0}, sy[8] = {0};
    double nl = p[14] * 0.4, tilt = clampd(p[16], -6, 0);
    Bq hl = bq_hp(p[15] > 0 ? p[15] : 20, 0.7), hr = hl;
    double wp = tilt > -3 ? -tilt / 3 : 1, wb = tilt > -3 ? 0 : (-tilt - 3) / 3;   // pink share, brown share (weights below)
    double pl0 = 0, pl1 = 0, pl2 = 0, pr0 = 0, pr1 = 0, pr2 = 0, bl = 0, br = 0, ba = 1 - exp(-TAU * 100 / SR);
    // unit-density gains (calibrated so the 4-6 kHz spectral density equals white's)
    const double GP = 0.4327, GB = 48.14;
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR, l = 0, r = 0;
        for (int k = 0; k < nv; k++) {
            double d = dt[k];
            if (jhz > 0) { jy[k] += ja * (rgauss(&rg) - jy[k]); d += jhz * jn * jy[k] / SR; }
            double am = 1; if (shm > 0) { sy[k] += sa * (rgauss(&rg) - sy[k]); am = fmax(0, 1 + shm * sn * sy[k]); }
            ph[k] += d; if (ph[k] >= 1) ph[k] -= 1; if (ph[k] < 0) ph[k] += 1;
            double s = (osc_saw(ph[k], d) * (1 - p[8]) + p[8] * osc_sq(ph[k], d, 0.5)) * am;
            double ang = (pn[k] + 1) * M_PI / 4; l += s * cos(ang); r += s * sin(ang); }
        double fc = f0 * (p[2] + p[3] * exp(-t / p[4]));
        l = svf(&a, l, fc, p[5] > 0 ? p[5] : 0.8, 0, 0); r = svf(&b, r, fc, p[5] > 0 ? p[5] : 0.8, 0, 0);
        double att = p[9] > 0 ? p[9] : 0.002;
        double env = (t < att ? t / att : 1) * (p[6] > 0 ? exp(-t / p[6]) : 1) * (t > n->dur ? exp(-(t - n->dur) / rel) : 1);
        double g = env * n->vel * 0.4 / sqrt(nv);
        double zl = 0, zr = 0;
        if (nl > 0) {
            double wl = rn(&rg), wr = rn(&rg);
            pl0 = 0.99765 * pl0 + wl * 0.0990460; pl1 = 0.96300 * pl1 + wl * 0.2965164; pl2 = 0.57000 * pl2 + wl * 1.0526913;
            pr0 = 0.99765 * pr0 + wr * 0.0990460; pr1 = 0.96300 * pr1 + wr * 0.2965164; pr2 = 0.57000 * pr2 + wr * 1.0526913;
            bl += ba * (wl - bl); br += ba * (wr - br);
            double ql = (pl0 + pl1 + pl2 + wl * 0.1848) * GP, qr = (pr0 + pr1 + pr2 + wr * 0.1848) * GP;
            double sl, sr_;
            if (tilt > -3) { sl = wl * (1 - wp) + ql * wp; sr_ = wr * (1 - wp) + qr * wp; }
            else { sl = ql * (1 - wb) + bl * GB * wb; sr_ = qr * (1 - wb) + br * GB * wb; }
            zl = bq(&hl, sl) * nl * env * n->vel; zr = bq(&hr, sr_) * nl * env * n->vel;
        }
        put2(L, R, nf, s0 + i, l * g + zl, r * g + zr);
    }
}
