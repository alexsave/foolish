// stabfused.c: the bass stab with PER-BAND envelopes, as the original mix's edges show them at 1 ms (seoul11_own/glidy_edges_original_1ms.png, loud/edges_*.txt):
//   tone partials (k = 2..16 of the recipe-1 stack, about 90 Hz-1.1 kHz): attack ta, flat, a sharp release tr at the gate end (the abrupt part)
//   root f0: a slow raised-cosine swell peaking at rs after the onset, flat, then an exponential fade of -50 dB over rf after the gate end
//   ADSR variants (Y*): tone partials and the noise raise follow attack, a 50 ms decay to the sustain (sus dB under the peak), and a release of a chosen shape
//   NOISE (the measured colour, stabnoise.h: Gaussian, f^-1.8, high-pass 700 Hz, L/R correlation 0.4): ONE continuous stream that is never gated off.
//     The bed is that stream through the bed's falling sweep (2 kHz + 13 kHz exp(-(t-0.1)/0.94 s), Q 1.5, every 6 s).
//     Each hit adds the same stream unswept so the total rises +step dB over the bed in 5 ms (raised cosine), sags 3.5 dB by 100 ms, and from the gate end
//     eases back to the bed linearly in dB over nr: the gaps stay filled.
// Noise colour: four octave-band gains (1.2-2.5, 2.5-5, 5-9, 9-14 kHz) fitted here (3 passes) so the noise inside the hits (onset + 0.03..0.17 s) sits at the measured
// table -12/-14/-16/-19 dB re the tone's 40-75 Hz band; the levels of tone and noise in a mix are set by the caller (tools/loud_set.py).
// The table VARS[] is the one owner of every variant. Output: interleaved stereo float 48 kHz, 12.6 s; the tone scale is glidycand's.
// Randomness: the one generator G seeded by SEED (each pass restarts it, so the fitted noise is the written noise).
// build: clang -O2 -o stabfused stabfused.c ; run: ./stabfused render NAME|INDEX out.f32 [tone|noise] | key | count
#include "../engine/dsp.h"
#define SEED 20261116ULL
static Rng G = {SEED};
#include "stabnoise.h"
#define DUR_S 12.6
#define NS ((long)(DUR_S * SR))
typedef struct {
    const char *name, *desc;
    double ta, tr;        // tone partials: attack, release at the gate end (s)
    double rs, rf;        // root: swell peak time, fade time to -50 dB after the gate end (s)
    double step, nr;      // noise: hit step over the bed (dB), ease back to the bed after the gate end (s, linear in dB)
    int sweep;            // 1 = the bed goes through the falling sweep (0 = a static bed with the measured colour)
    int adsr;             // 1 = the ADSR model below replaces ta/tr and step/nr (tone partials and the noise raise; the root keeps rs/rf)
    double sus, dec;      // sustain dB below the peak, decay time to the sustain (s, 95 %)
    int rshape; double rt, nrt;   // release shape (0 linear in dB over rt to -60 dB / to the bed, 1 exponential with time constant rt, 2 raised-cosine S-curve over rt); tone rt, noise nrt
    double jaw;           // dB on the tone partials between 140 and 550 Hz (the 'jaw' stack)
} Var;
enum { R_LINDB, R_EXP, R_SCURVE };
static const Var VARS[] = {
    {"W1", "per-band edges; noise eases back over 150 ms; root fade 80 ms", 0.010, 0.020, 0.030, 0.080, 10, 0.150, 1},
    {"W2", "per-band edges; noise eases back over 300 ms; root fade 80 ms", 0.010, 0.020, 0.030, 0.080, 10, 0.300, 1},
    {"W3", "per-band edges; noise eases back over 150 ms; root fade 120 ms", 0.010, 0.020, 0.030, 0.120, 10, 0.150, 1},
    {"W4", "per-band edges; noise eases back over 300 ms; root fade 120 ms (the caller adds +6 dB on the noise)", 0.010, 0.020, 0.030, 0.120, 10, 0.300, 1},
    {"W5", "per-band edges; noise eases back over 150 ms; root fade 80 ms (the caller adds +6 dB on the noise)", 0.010, 0.020, 0.030, 0.080, 10, 0.150, 1},
    {"X1", "as W1 with a STATIC bed (no sweep)", 0.010, 0.020, 0.030, 0.080, 10, 0.150, 0},
    {"X2", "as W2 with a STATIC bed (no sweep)", 0.010, 0.020, 0.030, 0.080, 10, 0.300, 0},
    {"X3", "as W3 with a STATIC bed (no sweep)", 0.010, 0.020, 0.030, 0.120, 10, 0.150, 0},
    {"X4", "as W4 with a STATIC bed (no sweep; the caller adds +6 dB on the noise)", 0.010, 0.020, 0.030, 0.120, 10, 0.300, 0},
    {"X5", "as W5 with a STATIC bed (no sweep; the caller adds +6 dB on the noise)", 0.010, 0.020, 0.030, 0.080, 10, 0.150, 0},
    // ADSR set (static bed; noise peak +12 dB over the bed; tone and noise share the sustain and the release shape; decay 50 ms)
    {"Y1", "ADSR: sustain 3 dB under the peak; release linear in dB, 20 ms (tone to silence, noise to the bed)", 0.010, 0, 0.030, 0.080, 12, 0, 0, 1, 3, 0.050, R_LINDB, 0.020, 0.020},
    {"Y2", "ADSR: sustain 6 dB under the peak; release linear in dB, 20 ms", 0.010, 0, 0.030, 0.080, 12, 0, 0, 1, 6, 0.050, R_LINDB, 0.020, 0.020},
    {"Y3", "ADSR: sustain 10 dB under the peak; release linear in dB, 20 ms", 0.010, 0, 0.030, 0.080, 12, 0, 0, 1, 10, 0.050, R_LINDB, 0.020, 0.020},
    {"Y4", "ADSR: sustain 6 dB under the peak; release exponential, time constant 40 ms", 0.010, 0, 0.030, 0.080, 12, 0, 0, 1, 6, 0.050, R_EXP, 0.040, 0.040},
    {"Y5", "ADSR: sustain 6 dB under the peak; release raised-cosine S-curve, 30 ms", 0.010, 0, 0.030, 0.080, 12, 0, 0, 1, 6, 0.050, R_SCURVE, 0.030, 0.030},
    {"Y6", "ADSR fitted to the original (loud/adsr_original.txt): sustain 6.5 dB under the peak, decay 50 ms; tone release linear in dB 20 ms; noise eases linear in dB back to the bed over 150 ms", 0.010, 0, 0.030, 0.080, 12, 0, 0, 1, 6.5, 0.050, R_LINDB, 0.020, 0.150},
    {"Z4", "as Y7 with the tone partials between 140 and 550 Hz +6 dB (the 'jaw' stack)", 0.010, 0, 0.030, 0.080, 18, 0, 0, 1, 6.5, 0.050, R_LINDB, 0.020, 0.150, 6},
    {"Y7", "as Y6 with the bed 6 dB lower (the hit peaks 18 dB over the bed): the fit of Y1-Y6 showed our peaks only 6-10 dB over the pre-level and no fall after the gate, against 9-14 dB and -2..-5 dB in the original", 0.010, 0, 0.030, 0.080, 18, 0, 0, 1, 6.5, 0.050, R_LINDB, 0.020, 0.150},
};
#define NVAR ((int)(sizeof VARS / sizeof VARS[0]))
static const double TABLE[4] = {-12, -14, -16, -19}, BLO[4] = {1200, 2500, 5000, 9000}, BHI[4] = {2500, 5000, 9000, 14000};

typedef struct { Bq a, b; } LR4;
static LR4 lr_lp(double f) { LR4 z = {bq_lp(f, 0.70710678), bq_lp(f, 0.70710678)}; return z; }
static LR4 lr_hp(double f) { LR4 z = {bq_hp(f, 0.70710678), bq_hp(f, 0.70710678)}; return z; }
static inline double lr(LR4 *z, double x) { return bq(&z->b, bq(&z->a, x)); }
typedef struct { LR4 l25, h25, l50, h50, l90, h90, l140; } Shaper;
static Shaper sh_init(void) { Shaper s = {lr_lp(2500), lr_hp(2500), lr_lp(5000), lr_hp(5000), lr_lp(9000), lr_hp(9000), lr_lp(14000)}; return s; }
static double shape(Shaper *s, double x, const double *g) {   // below 2.5 kHz rides with band 1 (the colour's own high-pass is at 700 Hz)
    double b1 = lr(&s->l25, x), r1 = lr(&s->h25, x), b2 = lr(&s->l50, r1), r2 = lr(&s->h50, r1), b3 = lr(&s->l90, r2), b4 = lr(&s->l140, lr(&s->h90, r2));
    return g[0] * b1 + g[1] * b2 + g[2] * b3 + g[3] * b4;
}
static double rc(double x) { x = clampd(x, 0, 1); return 0.5 - 0.5 * cos(M_PI * x); }   // raised cosine 0 -> 1
static double rel_amp(int shape, double r, double T) {   // release factor on an amplitude, r s after the gate end
    switch (shape) { case R_LINDB: return db2a(-60 * r / T); case R_EXP: return exp(-r / T); default: return r < T ? 0.5 + 0.5 * cos(M_PI * r / T) : 0; }
}
static double ds_db(const Var *v, double u) { return -v->sus * (1 - exp(-3 * fmax(u - v->ta, 0) / v->dec)); }   // decay from the peak to the sustain (95 % at dec)
static double partial_env(const Var *v, double u, double len) {
    if (u < 0) return 0;
    if (v->adsr) return rc(u / v->ta) * db2a(ds_db(v, fmin(u, len))) * (u < len ? 1 : rel_amp(v->rshape, u - len, v->rt));
    return rc(u / v->ta) * (u < len ? 1 : 1 - rc((u - len) / v->tr));
}
static double root_env(const Var *v, double u, double len) { return u < 0 ? 0 : rc(u / v->rs) * (u < len ? 1 : db2a(-50 * (u - len) / v->rf)); }
// the noise level over the bed (dB): +step in 5 ms, the 3.5 dB sag by 100 ms, from the gate end linear in dB back to 0 over nr
static double noise_db(const Var *v, double u, double len) {
    if (u < 0) return 0;
    if (v->adsr) {   // the total over the bed: +step peak (5 ms raised cosine), decay to step - sus, at the gate the release shape back to the bed
        double held = (v->step + ds_db(v, fmin(u, len))) * rc(u / 0.005);
        if (u < len) return held;
        double r = u - len;
        if (v->rshape == R_LINDB) return held * clampd(1 - r / v->nrt, 0, 1);
        if (v->rshape == R_EXP) return fmax(held - 8.686 * r / v->nrt, 0);
        return 20 * log10(1 + (db2a(held) - 1) * rel_amp(R_SCURVE, r, v->nrt));
    }
    double sag = -3.5 * (1 - exp(-u / 0.035)), held = v->step * rc(u / 0.005) + sag * rc(u / 0.005);
    if (u < len) return held;
    double atend = v->step - 3.5 * (1 - exp(-len / 0.035)); return atend * clampd(1 - (u - len) / v->nr, 0, 1);
}
static double sweep_fc(double t) { double tl = fmod(t, 6.0); return 2000 + 13000 * exp(-fmax(tl - 0.1, 0) / 0.94); }
static void hit_at(double t, double *u, double *len, double *f0) {   // the latest hit at time t
    *u = -1; for (int k = 0; k < nev; k++) if (t >= ev[k].t) { *u = t - ev[k].t; *len = ev[k].len; *f0 = mtof(ev[k].midi); }
}
static void render(const Var *v, int tone_on, int noise_on, const double *g, float *O) {
    G.s = SEED; Col cc = col_init(0), ca = col_init(0), cb = col_init(0); Shaper sc = sh_init(), sa = sh_init(), sb = sh_init();
    Svf swl = {0}, swr = {0}; double ph[8]; for (int k = 0; k < 8; k++) ph[k] = r01(&G);
    double bedg = db2a(-v->step);   // the bed sits step dB under the hit's onset
    for (long i = 0; i < NS; i++) {
        double t = (double)i / SR, u, len = 1, f0 = 0; hit_at(t, &u, &len, &f0);
        double tone = 0;
        if (u >= 0 && u < len + v->rf + fmax(v->tr, 0.2) + 0.05) {
            double pe = partial_env(v, u, len), re = root_env(v, u, len);
            for (int k = 0; k < 8; k++) { double fk = TK[k] * f0; ph[k] += fk / SR; tone += db2a(TL[k] + (fk >= 140 && fk <= 550 ? v->jaw : 0)) * sn(ph[k]) * (k ? pe : re); }
        }
        double xc = shape(&sc, col(&cc, rgauss(&G)), g), xa = shape(&sa, col(&ca, rgauss(&G)), g), xb = shape(&sb, col(&cb, rgauss(&G)), g);
        double NL = sqrt(0.4) * xc + sqrt(0.6) * xa, NR = sqrt(0.4) * xc + sqrt(0.6) * xb;
        // total noise = bed (swept) + raise (unswept, same stream): the raise amplitude a makes bed + a over the bed reach noise_db (coherent sum, unswept bed level)
        double a = db2a(noise_db(v, u, len)) - 1, bl = bedg * NL, br = bedg * NR;
        if (v->sweep) { double fc = sweep_fc(t); bl = svf(&swl, bl, fc, 1.5, 0, 0); br = svf(&swr, br, fc, 1.5, 0, 0); }
        double L = (tone_on ? tone : 0) + (noise_on ? bl + bedg * a * NL : 0), R = (tone_on ? tone : 0) + (noise_on ? br + bedg * a * NR : 0);
        O[2 * i] = (float)(0.25 * L); O[2 * i + 1] = (float)(0.25 * R);
    }
}
static double hitpow(const float *O, double lo, double hi) {   // mean power inside the hits (onset + 0.03..0.17 s), left channel, LR4 band
    LR4 a = lr_hp(lo), b = lr_lp(hi); double s = 0; long n = 0;
    for (long i = 0; i < NS; i++) { double y = lr(&b, lr(&a, O[2 * i])), t = (double)i / SR; int in = 0;
        for (int k = 0; k < nev; k++) if (t >= ev[k].t + 0.03 && t < ev[k].t + 0.17) { in = 1; break; }
        if (in) { s += y * y; n++; } }
    return s / (n ? n : 1);
}
int main(int argc, char **argv) {
    if (argc >= 2 && !strcmp(argv[1], "count")) { printf("%d\n", NVAR); return 0; }
    if (argc >= 2 && !strcmp(argv[1], "key")) { for (int k = 0; k < NVAR; k++) printf("%s|%s\n", VARS[k].name, VARS[k].desc); return 0; }
    if (argc < 4 || strcmp(argv[1], "render")) { fprintf(stderr, "usage: stabfused render NAME|INDEX out.f32 [tone|noise] | key | count\n"); return 1; }
    const Var *v = 0; for (int k = 0; k < NVAR; k++) if (!strcmp(argv[2], VARS[k].name)) v = &VARS[k];
    if (!v) { int k = atoi(argv[2]); if (k >= 1 && k <= NVAR) v = &VARS[k - 1]; }
    if (!v) { fprintf(stderr, "unknown variant %s\n", argv[2]); return 1; }
    int tone_on = argc < 5 || strcmp(argv[4], "noise"), noise_on = argc < 5 || strcmp(argv[4], "tone");
    load_notes(); float *O = calloc(2 * NS, sizeof *O); double g[4] = {1, 1, 1, 1};
    render(v, 1, 0, g, O); double ref = hitpow(O, 40, 75);
    for (int pass = 0; pass < 3; pass++) { render(v, 0, 1, g, O); for (int b = 0; b < 4; b++) g[b] *= sqrt(ref * pow(10, TABLE[b] / 10) / hitpow(O, BLO[b], BHI[b])); }
    render(v, 0, 1, g, O); fprintf(stderr, "%s noise bands re the tone 40-75 Hz:", v->name); for (int b = 0; b < 4; b++) fprintf(stderr, " %.1f", 10 * log10(hitpow(O, BLO[b], BHI[b]) / ref)); fprintf(stderr, "\n");
    render(v, tone_on, noise_on, g, O);
    FILE *f = fopen(argv[3], "wb"); fwrite(O, sizeof *O, 2 * NS, f); fclose(f); free(O); return 0;
}
