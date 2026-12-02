// noisekinds.c: NOISE-ONLY renders of the bass stab's gates (fable_loop.txt, two 6 s loops), one kind of noise per file, for Alex's
// "it's a SPECIFIC noise, not just white noise". Every kind goes through the same band shaper (Linkwitz-Riley 4th-order splits: 1.2-2.5, 2.5-5, 5-9, 9-14 kHz)
// with per-kind band gains from noise_gains.txt (fitted by tools/noise_cal.py so every kind has the same band levels as the stab's matched noise layer),
// and the same gate: 22 ms linear attack, -5 dB across the note, 2 ms release (hard off).
// Output: interleaved stereo float 48 kHz (mono kinds are dual mono; the "wide" kinds draw L and R independently).
// Randomness: the one generator G seeded by SEED.
// build: clang -O2 -o noisekinds noisekinds.c ; run: ./noisekinds render K out.f32 | key | count
#include "../engine/dsp.h"

#define SEED 20261116ULL
static Rng G = {SEED};
#include "stabnoise.h"
#define DUR_S 12.6
#define NS ((long)(DUR_S * SR))
#define GAIN_FILE "noise_gains.txt"

static double gate_env(double u, double len) {
    if (u < 0) return 0;
    double a = clampd(u / 0.022, 0, 1) * db2a(-5 * clampd(u / len, 0, 1));
    return u < len ? a : a * clampd(1 - (u - len) / 0.002, 0, 1);
}
enum { K_WHITE = 1, K_PINK, K_UNIFORM, K_KURT04, K_CRUSH, K_SH, K_ALIAS, K_RING, K_FIZZ, K_SNARE, K_HAT, K_CRACKLE, K_FBFM, K_WIDE_WHITE, K_WIDE_RING,
       K_M_MATCH, K_M_WHITE, K_M_MONO, K_M_SH, K_M_FIZZ, NKIND = K_M_FIZZ };   // 16-20: the measured noise (glidy_fable noise report) and its four controls
static const char *KNAME[NKIND + 1] = {"",
    "white Gaussian noise",
    "pink noise (Kellet filter)",
    "uniform-distributed white noise (sub-Gaussian, kurtosis -1.2 before the band shaper)",
    "kurtosis -0.4 white noise (Gaussian + uniform, 58 % of the variance uniform)",
    "bit-crushed white noise (4 bit, 16 kHz effective rate by sample-and-hold)",
    "sample-and-hold stepped random noise at 12 kHz (full resolution)",
    "aliased oscillator fizz: a naive (not band-limited) saw at 9.7 kHz + a naive 25 % pulse at 11.3 kHz",
    "ring-modulated noise: white x the stab tone (noise that pulses with the tone's period)",
    "distortion fizz derived from the tone: the stab tone x 40 through a sine wavefolder (no separate generator)",
    "snare-wire / clap-like noise: white through resonant band-passes at 2.2 kHz (Q 2) and 3.6 kHz (Q 2.5)",
    "808-style metallic hi-hat noise: 6 square oscillators at 205.3, 304.4, 369.6, 522.7, 540, 800 Hz",
    "granular crackle: random signed 0.2 ms clicks, 1500 per second (Poisson)",
    "feedback-FM chaotic noise: one sine operator at 6 kHz feeding back on itself (one-sample feedback, beta 3.2: chaotic)",
    "WIDE white Gaussian noise (L and R independent)",
    "WIDE ring-modulated noise (L and R independent noise x the same tone)",
    "MEASURED MATCH: Gaussian noise coloured f^-1.8 (-5.4 dB/oct), high-pass 700 Hz 12 dB/oct, L/R correlation 0.4, attack 2 ms, 3.5 dB sag by 100 ms, cut at the gate, 5 ms release",
    "control: plain WHITE noise, the same high-pass, stereo, envelope and total 1.2-14 kHz level as the match",
    "control: the match's colour but MONO and without the sag",
    "control: sample-and-hold noise at 11 kHz hold rate, then the match's colour, stereo and envelope",
    "control: FIZZ: the match's coloured noise multiplied by the rectified stab tone (pulses at f0), stereo and envelope as the match"};

typedef struct { double b0, b1, b2, hold, sh_ph, ph1, ph2, fb1, fb2, sq[6]; double tph[8]; } Gen;
static double tone(Gen *g, double f0) { double v = 0; for (int k = 0; k < 8; k++) { g->tph[k] += TK[k] * f0 / SR; v += db2a(TL[k]) * sn(g->tph[k]); } return v; }
static double gen(int kind, Gen *g, double f0) {
    switch (kind) {
    case K_WHITE: case K_WIDE_WHITE: return rgauss(&G);
    case K_PINK: { double w = rgauss(&G); g->b0 = 0.99765 * g->b0 + w * 0.0990460; g->b1 = 0.96300 * g->b1 + w * 0.2965164; g->b2 = 0.57000 * g->b2 + w * 1.0526913; return g->b0 + g->b1 + g->b2 + w * 0.1848; }
    case K_UNIFORM: return sqrt(3.0) * rn(&G);
    case K_KURT04: return sqrt(0.42) * rgauss(&G) + sqrt(0.58) * sqrt(3.0) * rn(&G);
    case K_CRUSH: { g->sh_ph += 16000.0 / SR; if (g->sh_ph >= 1) { g->sh_ph -= 1; g->hold = floor(clampd(rgauss(&G) / 3, -1, 0.999) * 8) / 8; } return g->hold; }
    case K_SH: { g->sh_ph += 12000.0 / SR; if (g->sh_ph >= 1) { g->sh_ph -= 1; g->hold = rgauss(&G); } return g->hold; }
    case K_ALIAS: { g->ph1 = frac(g->ph1 + 9700.0 / SR); g->ph2 = frac(g->ph2 + 11300.0 / SR); return (2 * g->ph1 - 1) + (g->ph2 < 0.25 ? 1 : -1); }
    case K_RING: case K_WIDE_RING: return rgauss(&G) * tone(g, f0);
    case K_FIZZ: { double x = 40 * tone(g, f0); return sin(x); }
    case K_SNARE: return rgauss(&G);   // the resonances are applied in render()
    case K_HAT: { static const double F[6] = {205.3, 304.4, 369.6, 522.7, 540, 800}; double v = 0; for (int k = 0; k < 6; k++) { g->sq[k] = frac(g->sq[k] + F[k] / SR); v += g->sq[k] < 0.5 ? 1 : -1; } return v; }
    case K_CRACKLE: return r01(&G) < 1500.0 / SR ? rn(&G) * 20 : 0;
    case K_FBFM: { g->ph1 = frac(g->ph1 + 6000.0 / SR); double y = sin(TAU * g->ph1 + 3.2 * g->fb1); g->fb1 = y; return y; }
    }
    return 0;
}
// band shaper: LR4 = two cascaded Butterworth biquads
typedef struct { Bq a, b; } LR4;
static LR4 lr_lp(double f) { LR4 z = {bq_lp(f, 0.70710678), bq_lp(f, 0.70710678)}; return z; }
static LR4 lr_hp(double f) { LR4 z = {bq_hp(f, 0.70710678), bq_hp(f, 0.70710678)}; return z; }
static inline double lr(LR4 *z, double x) { return bq(&z->b, bq(&z->a, x)); }
typedef struct { LR4 h12, l25, h25, l50, h50, l90, h90, l140; } Shaper;
static Shaper sh_init(void) { Shaper s = {lr_hp(1200), lr_lp(2500), lr_hp(2500), lr_lp(5000), lr_hp(5000), lr_lp(9000), lr_hp(9000), lr_lp(14000)}; return s; }
static double shape(Shaper *s, double x, const double *gdb) {
    double y = lr(&s->h12, x), b1 = lr(&s->l25, y), r1 = lr(&s->h25, y), b2 = lr(&s->l50, r1), r2 = lr(&s->h50, r1), b3 = lr(&s->l90, r2), b4 = lr(&s->l140, lr(&s->h90, r2));
    return db2a(gdb[0]) * b1 + db2a(gdb[1]) * b2 + db2a(gdb[2]) * b3 + db2a(gdb[3]) * b4;
}
static void read_gains(int kind, double *g) {
    g[0] = g[1] = g[2] = g[3] = 0; FILE *f = fopen(GAIN_FILE, "r"); if (!f) return;
    char line[256]; while (fgets(line, sizeof line, f)) { int k; double a, b, c, d; if (line[0] != '#' && sscanf(line, "%d %lf %lf %lf %lf", &k, &a, &b, &c, &d) == 5 && k == kind) { g[0] = a; g[1] = b; g[2] = c; g[3] = d; } }
    fclose(f);
}
static void render(int kind, const char *outp) {
    float *O = calloc(2 * NS, sizeof *O); double gdb[4]; read_gains(kind, gdb); int wide = kind == K_WIDE_WHITE || kind == K_WIDE_RING;
    for (int ch = 0; ch < (wide ? 2 : 1); ch++) {
        Shaper s = sh_init(); Bq r1 = bq_bp(2200, 2), r2 = bq_bp(3600, 2.5); Gen g; memset(&g, 0, sizeof g);
        for (int k = 0; k < 8; k++) g.tph[k] = r01(&G);
        for (long i = 0; i < NS; i++) {
            double t = (double)i / SR, e = 0, f0 = 0;
            for (int k = 0; k < nev; k++) { double u = t - ev[k].t; if (u >= 0 && u < ev[k].len + 0.01) { e = gate_env(u, ev[k].len); f0 = mtof(ev[k].midi); } }
            double x = 0;
            if (e > 0) { x = gen(kind, &g, f0); if (kind == K_SNARE) x = bq(&r1, x) + 0.8 * bq(&r2, x); }
            double y = shape(&s, x * e, gdb) * 0.05;
            if (wide) O[2 * i + ch] = (float)y; else O[2 * i] = O[2 * i + 1] = (float)y;
        }
    }
    FILE *f = fopen(outp, "wb"); fwrite(O, sizeof *O, 2 * NS, f); fclose(f); free(O);
}
// ---- the measured noise (16-20): the colour from stabnoise.h; three streams C, A, B: L = sqrt(0.4) C + sqrt(0.6) A, R = sqrt(0.4) C + sqrt(0.6) B; one overall gain (gain file column 1)
static double env_m(double u, double len, int sag) {
    if (u < 0) return 0;
    double a = clampd(u / 0.002, 0, 1) * (sag ? db2a(-3.5 * (1 - exp(-u / 0.035))) : 1);
    return u < len ? a : a * clampd(1 - (u - len) / 0.005, 0, 1);
}
static void render_measured(int kind, const char *outp) {
    float *O = calloc(2 * NS, sizeof *O); double gdb[4]; read_gains(kind, gdb); double g = db2a(gdb[0]) * 0.05;
    int white = kind == K_M_WHITE, mono = kind == K_M_MONO, sag = kind != K_M_MONO;
    Col cc = col_init(white), ca = col_init(white), cb = col_init(white); double hc = 0, ha = 0, hb = 0, shp = 0, tph[8]; for (int k = 0; k < 8; k++) tph[k] = r01(&G);
    for (long i = 0; i < NS; i++) {
        double t = (double)i / SR, e = 0, f0 = 0;
        for (int k = 0; k < nev; k++) { double u = t - ev[k].t; if (u >= 0 && u < ev[k].len + 0.01) { e = env_m(u, ev[k].len, sag); f0 = mtof(ev[k].midi); } }
        double C = rgauss(&G), A = rgauss(&G), B = rgauss(&G);
        if (kind == K_M_SH) { shp += 11000.0 / SR; if (shp >= 1) { shp -= 1; hc = C; ha = A; hb = B; } C = hc; A = ha; B = hb; }
        double yc = col(&cc, C), ya = col(&ca, A), yb = col(&cb, B), L, R;
        if (mono) L = R = yc; else { L = sqrt(0.4) * yc + sqrt(0.6) * ya; R = sqrt(0.4) * yc + sqrt(0.6) * yb; }
        if (kind == K_M_FIZZ) { double v = 0; for (int k = 0; k < 8; k++) { tph[k] += TK[k] * f0 / SR; v += db2a(TL[k]) * sn(tph[k]); } v = 2.2 * fabs(v); L *= v; R *= v; }
        O[2 * i] = (float)(g * e * L); O[2 * i + 1] = (float)(g * e * R);
    }
    FILE *f = fopen(outp, "wb"); fwrite(O, sizeof *O, 2 * NS, f); fclose(f); free(O);
}
int main(int argc, char **argv) {
    if (argc >= 2 && !strcmp(argv[1], "count")) { printf("%d\n", NKIND); return 0; }
    if (argc >= 2 && !strcmp(argv[1], "key")) { for (int k = 1; k <= NKIND; k++) printf("N%02d|%s\n", k, KNAME[k]); return 0; }
    if (argc != 4 || strcmp(argv[1], "render")) { fprintf(stderr, "usage: noisekinds render K out.f32 | key | count\n"); return 1; }
    int k = atoi(argv[2]); if (k < 1 || k > NKIND) { fprintf(stderr, "K 1..%d\n", NKIND); return 1; }
    load_notes(); if (k >= K_M_MATCH) render_measured(k, argv[3]); else render(k, argv[3]); return 0;
}
