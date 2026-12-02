// syn_sawstab.h: the glidy family as measured on se_13 (glidy_scan/se13_measure/tables/se13_stab.txt, Fable 2026-11-16): a hard-gated bright wide CHORD STAB of
// detuned saw voices (a supersaw stab) on a low 808-style root. Engine-style voice code on dsp.h primitives (polyBLEP saw, Rng); include after dsp.h with a global Rng G.
//   Layer A (root): an 808-style tone at the chord root: the pitch sweeps from sweep_hz to the root (95 % in 3 x sweep_tau), the level rises over root_rise (raised
//     cosine), then falls root_dec dB per 100 ms; tanh drive root_drive adds the root's own harmonics; cut 20 ms after the stab's gate (15 ms raised cosine), mono.
//   Layer B (stab): every chord tone as nv detuned band-limited saws (+-detune cents on a detune law, free-running phases, a slow random drift), voices alternating L/R (0.5-1 x spread);
//     note levels: given per tone (transcribed), or Gaussian in octaves around wcenter (sd wsd). Envelope: the level jumps to -swell_db within 2.5 ms and swells to the peak at swell_t,
//     flat to the gate, 10 dB down in 15 ms, a tail at -20 dB to 120 ms after the gate, gone 30 ms later. No filter movement, no pitch envelope, no vibrato.
// The parameters were fitted on se_13 against the metrics_v2 discriminator (glidy_candidates/sawstab/DISC_ITERATIONS.txt).
#pragma once
typedef struct {
    double detune_c, spread, wcenter, wsd;       // stab voices
    double swell_db, swell_t;                    // stab attack: jump to -swell_db, then up to the peak at swell_t
    double sweep_hz, sweep_tau, root_rise, root_dec, root_drive;   // root
    int nv; double dlaw, drift_c;               // unison voices per tone, detune law (offset = sign(x)|x|^dlaw: > 1 packs voices near the centre), slow random drift (+-cents)
} SawStab;
static double stab_weight(const SawStab *p, double f) { double o = log2(f / p->wcenter); return exp(-o * o / (2 * p->wsd * p->wsd)); }
static double stab_env_p(const SawStab *p, double u, double gate) {
    if (u < 0) return 0;
    double a = clampd(u / 0.0025, 0, 1) * (p->swell_db > 0 ? db2a(-p->swell_db * (1 - clampd(u / p->swell_t, 0, 1))) : 1);
    if (u < gate) return a;
    double r = u - gate;
    if (r < 0.015) return db2a(-10 * r / 0.015);
    if (r < 0.045) return db2a(-10 - 10 * (r - 0.015) / 0.030);
    if (r < 0.120) return db2a(-20);
    if (r < 0.150) return db2a(-20) * (1 - (r - 0.120) / 0.030);
    return 0;
}
// render one stab into L/R (adds), notes = chord tone frequencies, gdb = their levels in dB (NULL: the weight curve)
static void sawstab_note(const SawStab *p, const double *notes, const double *gdb, int nn, double gate, float *L, float *R, long n) {
    for (int k = 0; k < nn; k++) {
        double w = (gdb ? db2a(gdb[k]) : stab_weight(p, notes[k])) / sqrt((double)p->nv);
        for (int v = 0; v < p->nv; v++) {
            double x = p->nv > 1 ? 2.0 * v / (p->nv - 1) - 1 : 0, c = p->detune_c * (x < 0 ? -1 : 1) * pow(fabs(x), p->dlaw) + rr(&G, -0.3, 0.3) * p->detune_c / p->nv;
            double fr = rr(&G, 0.2, 1.5), dp = r01(&G), ph = r01(&G);   // free-running start phase, a slow drift of its own
            double pan = clampd(p->spread * (v % 2 ? 1 : -1) * rr(&G, 0.5, 1), -1, 1), gl = cos(M_PI / 4 * (1 + pan)), gr = sin(M_PI / 4 * (1 + pan));
            if (notes[k] / SR > 0.45) continue;
            for (long i = 0; i < n; i++) { double u = (double)i / SR, e = stab_env_p(p, u, gate); if (e <= 0 && u > gate) break;
                double dt = notes[k] * pow(2, (c + p->drift_c * sin(TAU * (fr * u + dp))) / 1200) / SR;
                ph += dt; if (ph >= 1) ph -= 1; double s = w * e * osc_saw(ph, dt); L[i] += (float)(gl * s); R[i] += (float)(gr * s); }
        }
    }
}
static void root808_note(const SawStab *p, double root, double gate, float *L, float *R, long n, double level) {
    double ph = 0, st = 0, norm = p->root_drive > 0 ? 1 / tanh(p->root_drive) : 1;
    for (long i = 0; i < n; i++) {
        double u = (double)i / SR, f = root + (p->sweep_hz - root) * exp(-u / p->sweep_tau);
        double a = (u < p->root_rise ? 0.5 - 0.5 * cos(M_PI * u / p->root_rise) : 1) * db2a(-p->root_dec * u / 0.1), cut = gate + 0.020;
        if (u > cut) { double r = (u - cut) / 0.015; if (r >= 1) break; a *= 0.5 + 0.5 * cos(M_PI * r); }
        ph += f / SR; double s = sin(TAU * ph);
        if (p->root_drive > 0) s = tanh_aa(&st, p->root_drive * s) * norm;
        s *= level * a; L[i] += (float)s; R[i] += (float)s;
    }
}
