// glidycand.c: candidate instruments for the Seoul 11 "glidy", each playing Alex's glidy loop (two 6 s loops) in isolation.
// Scratch renderer for a blind listening test; it reuses the engine's primitives (../engine/dsp.h: biquads, SVF, polyBLEP, seeded Rng).
// Every candidate is a different real production instrument family; the table CANDS[] at the bottom is the one owner of the names,
// the build notes and the parameters, and `glidycand key` prints it (KEY.txt is generated from it).
//
// Timing rule (the same for every candidate): every component of a note (tone, noise, envelope) starts at Alex's note time from
// alex_glidy_loop_0-6s.txt (loop 2 = +6.000 s). Pitch = Alex's MIDI - 12 (the measured root: F#2 92.9 Hz for his 54).
// Gate: "natural" candidates use Alex's note length as the gate and their own envelope; "measured" candidates ignore the length and use
// the consensus swell: attack ea, hold to eh, release er (default 25 ms / 140 ms / 60 ms) for every note.
// Bed (option): noise with the measured bed spectrum (bed_spectrum.txt, 1/3-octave levels) under everything, level set so the note's hold sits +rise dB over it in 80-3000 Hz,
// ducked after every note (duck dB at 200-240 ms, back by 380 ms).
// Randomness: the one generator G below, seeded by SEED (change that one line to change every draw).
//
// build: clang -O2 -o glidycand glidycand.c ; run: ./glidycand render N out.f32 | ./glidycand key | ./glidycand count
#include "../engine/dsp.h"

#define SEED 20261116ULL
static Rng G = {SEED};

#define DUR_S 12.6
#define NS ((long)(DUR_S * SR))
#define NOTE_FILE "alex_glidy_loop_0-6s.txt"
#define STAB_FILE "fable_loop.txt"
#define NZ_AUTO 90   // nz >= this: the noise layer is the measured broadband part (excess_spectrum.txt), levelled against the tone root

typedef struct { double t, len; int midi; } Ev;
static Ev ev[64]; static int nev;
static double g_t0;   // absolute start time of the note being rendered (for free-running LFOs: tremulant, PWM)
static double g_prevr = 1;   // previous note's root / this note's root (the loop wraps: the first note follows the last)

enum { NAT = 0, MEAS = 1 };
struct Cand;
typedef void (*VoiceFn)(const struct Cand *, double f0, double gate, float *o, long n);
typedef void (*PostFn)(const struct Cand *, float *x, long n);
typedef struct Cand {
    const char *family, *how;
    VoiceFn voice; PostFn post;
    int env; double ea, eh, er;      // MEAS envelope: attack, hold end, release (s)
    int bed; double rise, duck;      // bed on/off, note hold over bed in 80-3000 Hz (dB), duck depth after the note (dB, 0 = none; < 0 = a note-keyed compressor, 5 ms / 200 ms)
    double nz;                       // per-note broadband noise layer (300 Hz - 12 kHz) with the note's envelope, dB re the tone RMS (-200 = off)
    double glide;                    // portamento: 95 % of the way from the previous note's pitch in this many s (0 = none)
    double p[16];
    int stab;                        // 1: the bass-stab notes (fable_loop.txt) at their own MIDI, raw level (no normalisation); 0: Alex's glidy loop at MIDI - 12
} Cand;

// ---------------- helpers ----------------
static inline double sn(double ph) { return sin(TAU * ph); }
static inline double frac(double x) { return x - floor(x); }
static double gatenv(double t, double gate, double a, double r) {
    double v = t < a ? t / a : 1;
    if (t > gate) v *= exp(-(t - gate) / r);
    return v;
}
static double measenv(const Cand *c, double t) {
    if (t < 0) return 0;
    if (t < c->ea) { double u = t / c->ea; return sin(0.5 * M_PI * u) * sin(0.5 * M_PI * u); }
    if (t < c->eh) return 1;
    if (t < c->eh + c->er) { double u = (t - c->eh) / c->er; return 0.5 + 0.5 * cos(M_PI * u); }
    return 0;
}
static void bq_run(Bq f, float *x, long n) { for (long i = 0; i < n; i++) x[i] = (float)bq(&f, x[i]); }
static float *fdup(const float *x, long n) { float *y = malloc(n * sizeof *y); memcpy(y, x, n * sizeof *y); return y; }
static inline double rd(const float *x, long n, double pos) {   // linear-interpolated read, 0 outside
    long i = (long)floor(pos); double u = pos - i;
    double a = (i >= 0 && i < n) ? x[i] : 0, b = (i + 1 >= 0 && i + 1 < n) ? x[i + 1] : 0;
    return a + (b - a) * u;
}
// modulated-delay chorus / ensemble: nv taps, each delay = base + d1*tri/sin(rate1) + d2*sin(rate2), phases spread; out = (1-mix) dry + mix mean(taps)
static void fx_chorus(float *x, long n, int nv, double base_ms, double d1_ms, double rate1, double d2_ms, double rate2, double mix, int tri) {
    float *in = fdup(x, n);
    for (long i = 0; i < n; i++) {
        double t = (double)i / SR, w = 0;
        for (int v = 0; v < nv; v++) {
            double ph1 = frac(rate1 * t + (double)v / nv), m1 = tri ? (4 * fabs(ph1 - 0.5) - 1) : sn(ph1);
            double d = (base_ms + d1_ms * m1 + d2_ms * sn(rate2 * t + (double)v / nv)) * 1e-3 * SR;
            w += rd(in, n, i - d);
        }
        x[i] = (float)((1 - mix) * in[i] + mix * w / nv);
    }
    free(in);
}
// Hammond scanner vibrato/chorus: one delay swept by a 6.8 Hz triangle; chorus mode = dry + vibrato
static void fx_scanner(float *x, long n, double rate, double depth_ms, double drymix) {
    float *in = fdup(x, n);
    for (long i = 0; i < n; i++) { double t = (double)i / SR, tri = 4 * fabs(frac(rate * t) - 0.5) - 1;
        double v = rd(in, n, i - (depth_ms * (1 + tri) + 0.05) * 1e-3 * SR); x[i] = (float)(drymix * in[i] + (1 - drymix) * v); }
    free(in);
}
// Leslie 122 (mono pickup): crossover 800 Hz, rotating horn (doppler + AM) and drum (smaller doppler + AM)
static void fx_leslie(float *x, long n, double horn_hz, double drum_hz, double am) {
    float *lo = fdup(x, n), *hi = fdup(x, n); Bq a = bq_lp(800, 0.707), b = bq_lp(800, 0.707), c = bq_hp(800, 0.707), d = bq_hp(800, 0.707);
    for (long i = 0; i < n; i++) { lo[i] = (float)bq(&b, bq(&a, lo[i])); hi[i] = (float)bq(&d, bq(&c, hi[i])); }
    for (long i = 0; i < n; i++) {
        double t = (double)i / SR, ph = horn_hz * t, pd = drum_hz * t + 0.3;
        double h = rd(hi, n, i - (0.6 + 0.35 * sn(ph)) * 1e-3 * SR) * (1 - am * (0.5 + 0.5 * sn(ph + 0.25)));
        double l = rd(lo, n, i - (0.6 + 0.2 * sn(pd)) * 1e-3 * SR) * (1 - 0.7 * am * (0.5 + 0.5 * sn(pd + 0.25)));
        x[i] = (float)(h + l);
    }
    free(lo); free(hi);
}
static void fx_drive(float *x, long n, double g, double asym) { double o = tanh(g * asym), pk = 0;
    for (long i = 0; i < n; i++) if (fabs(x[i]) > pk) pk = fabs(x[i]);
    if (pk <= 0) return;
    for (long i = 0; i < n; i++) x[i] = (float)((tanh(g * (x[i] / pk + asym)) - o) * pk / g);
}
static void fx_trem(float *x, long n, double rate, double depth) { for (long i = 0; i < n; i++) x[i] *= (float)(1 - depth * (0.5 + 0.5 * sn(rate * i / (double)SR))); }
// small Schroeder room (4 combs + 2 allpasses), short decay
static void fx_room(float *x, long n, double mix, double rt) {
    static const int cl[4] = {1557, 1617, 1491, 1422}, al[2] = {225, 556}; float *w = calloc(n, sizeof *w);
    for (int c = 0; c < 4; c++) { double g = pow(10, -3.0 * cl[c] / SR / rt); float *buf = calloc(cl[c], sizeof *buf); int k = 0; double lp = 0;
        for (long i = 0; i < n; i++) { double y = buf[k]; lp = 0.7 * y + 0.3 * lp; buf[k] = (float)(x[i] + g * lp); k = (k + 1) % cl[c]; w[i] += (float)(y * 0.25); } free(buf); }
    for (int a = 0; a < 2; a++) { float *buf = calloc(al[a], sizeof *buf); int k = 0;
        for (long i = 0; i < n; i++) { double b = buf[k], y = -0.5 * w[i] + b; buf[k] = (float)(w[i] + 0.5 * y); k = (k + 1) % al[a]; w[i] = (float)y; } free(buf); }
    for (long i = 0; i < n; i++) x[i] = (float)((1 - mix) * x[i] + mix * w[i]);
    free(w);
}
static double white(void) { return rgauss(&G); }
// legato portamento as a pitch ratio: starts at the previous note's pitch, exponential, 95 % there after c->glide s
static double glide_f(const struct Cand *c, double t) { return c->glide > 0 ? 1 + (g_prevr - 1) * exp(-3 * t / c->glide) : 1; }

// ---------------- voices: o[] gets the raw note (gate = note length for NAT, the hold length for MEAS) ----------------
// 1. Hammond tonewheel organ. p[0..8] drawbars 16' 5 1/3' 8' 4' 2 2/3' 2' 1 3/5' 1 1/3' 1' (0-8, 3 dB per step), p[9] key click dB,
// p[10] percussion harmonic (0 off), p[11] percussion decay s, p[12] percussion level
static void v_hammond(const Cand *c, double f0, double gate, float *o, long n) {
    static const double R[9] = {0.5, 1.5, 1, 2, 3, 4, 5, 6, 8};
    double ph[9], on[9], amp[9], tot = 0;
    for (int k = 0; k < 9; k++) { ph[k] = r01(&G); on[k] = rr(&G, 0, 0.004); amp[k] = c->p[k] > 0 ? db2a(-3 * (8 - c->p[k])) : 0; tot += amp[k]; }
    double pph = r01(&G), clk = db2a(c->p[9]); Bq hc = bq_hp(1500, 0.7); double off = gate + rr(&G, 0, 0.003);
    for (long i = 0; i < n; i++) {
        double t = (double)i / SR, v = 0;
        for (int k = 0; k < 9; k++) { if (!amp[k]) continue; double f = R[k] * f0; ph[k] += f / SR;
            double g = clampd((t - on[k]) / 0.0003, 0, 1) * clampd((off - t) / 0.0003, 0, 1); v += amp[k] * g * sn(ph[k]); }
        v /= tot;
        if (c->p[10] > 0) { pph += c->p[10] * f0 / SR; v += c->p[12] * exp(-t / c->p[11]) * sn(pph) * (t < off ? 1 : 0); }
        double cn = bq(&hc, white()) * clk * (exp(-t / 0.0025) + 0.5 * (t > off ? exp(-(t - off) / 0.002) : 0));
        o[i] = (float)(v + cn);
    }
}
static void p_hammond(const Cand *c, float *x, long n) {
    if (c->p[13] > 0) fx_scanner(x, n, 6.8, c->p[13], c->p[14]);
    if (c->p[15] > 0) fx_drive(x, n, c->p[15], 0.05);
    fx_leslie(x, n, c->p[5] >= 0 ? (c->p[15] > 0 ? 6.7 : 0.8) : 0.8, c->p[15] > 0 ? 6.7 : 0.7, 0.5);
}
// 3. Accordion, musette register: three M (8') reeds, centre and +-p[0] Hz (beat 2*p[0] at every reed fundamental), H (4') reed level p[1],
// bellows body (peak 1.1 kHz, low-pass 3.5 kHz), reed air noise p[2] dB
static void v_accordion(const Cand *c, double f0, double gate, float *o, long n) {
    double fr[5] = {f0, f0 + c->p[0], f0 - c->p[0], 2 * f0, 3 * f0}, am[5] = {1, c->p[0] > 0 ? 0.9 : 0, c->p[0] > 0 ? 0.9 : 0, c->p[1], c->p[3]}, ph[5];
    for (int k = 0; k < 5; k++) ph[k] = r01(&G);
    Svf lp = {0}; Bq pk = bq_peak(1100, 1.2, 6), air = bq_bp(3200, 1.0); double na = db2a(c->p[2]);
    for (long i = 0; i < n; i++) {
        double t = (double)i / SR, v = 0;
        for (int k = 0; k < 5; k++) { if (!am[k]) continue; double dt = fr[k] / SR; ph[k] = frac(ph[k] + dt); v += am[k] * (0.6 * osc_sq(ph[k], dt, 0.22) + 0.4 * osc_saw(ph[k], dt)); }
        double e = (1 - exp(-t / 0.012)) * (t > gate ? exp(-(t - gate) / 0.025) : 1);
        v = bq(&pk, svf(&lp, v, 3500, 0.7, 0, 0)) + na * bq(&air, white());
        o[i] = (float)(0.25 * e * v);
    }
}
// 4. Wurlitzer 200A: reed sine with a decaying bark, asymmetric pickup (x^2, x^3, x^4: strong 2nd harmonic), attack transient; tremolo in post.
// p[0] bark (x^2 weight), p[1] tremolo depth, p[2] tremolo rate
static void v_wurli(const Cand *c, double f0, double gate, float *o, long n) {
    double ph = r01(&G), tp[5]; for (int k = 0; k < 5; k++) tp[k] = r01(&G);
    for (long i = 0; i < n; i++) {
        double t = (double)i / SR; ph += f0 / SR;
        double a = exp(-t / 1.4) * (t > gate ? exp(-(t - gate) / 0.04) : 1) * (1 - exp(-t / 0.0015)), x = a * sn(ph);
        double b = c->p[0] * (0.45 + 0.55 * exp(-t / 0.07));
        double y = x + b * x * x + 0.25 * b * x * x * x + 0.3 * b * x * x * x * x, tr = 0;
        for (int k = 0; k < 5; k++) { tp[k] += (k + 2) * f0 / SR; tr += sn(tp[k]) * 0.35 / (k + 1); }
        o[i] = (float)(0.6 * (y + tr * exp(-t / 0.015) * a));
    }
    Bq h = bq_hp(40, 0.7); bq_run(h, o, n);
}
static void p_wurli(const Cand *c, float *x, long n) { fx_trem(x, n, c->p[2], c->p[1]); }
// 5. String machine (Solina / ARP String Ensemble): divide-down saws 8' + 4', low-pass 3.2 kHz, ensemble chorus (3 taps, 0.63 Hz + 6.7 Hz)
static void v_strings(const Cand *c, double f0, double gate, float *o, long n) {
    double p1 = r01(&G), p2 = r01(&G); Svf lp = {0};
    for (long i = 0; i < n; i++) { double t = (double)i / SR, d1 = f0 / SR, d2 = 2 * f0 / SR; p1 = frac(p1 + d1); p2 = frac(p2 + d2);
        double v = osc_saw(p1, d1) + c->p[0] * osc_saw(p2, d2), e = (1 - exp(-t / 0.03)) * (t > gate ? exp(-(t - gate) / 0.08) : 1);
        o[i] = (float)(0.3 * e * svf(&lp, v, 3200, 0.6, 0, 0)); }
}
static void p_strings(const Cand *c, float *x, long n) { fx_chorus(x, n, 3, 6, 1.2, 0.63, 0.22, 6.7, 0.8, 0); }
// 8. Juno-60 style stab: saw + PWM pulse + sub square, 24 dB low-pass with a fast filter envelope, ADSR; Juno chorus II in post
static void v_juno(const Cand *c, double f0, double gate, float *o, long n) {
    double p = r01(&G), s = r01(&G); Svf a = {0}, b = {0};
    for (long i = 0; i < n; i++) { double t = (double)i / SR, dt = f0 / SR; p = frac(p + dt); s = frac(s + dt / 2);
        double pw = 0.5 + 0.3 * sn(0.7 * (g_t0 + t)), v = osc_saw(p, dt) + 0.7 * osc_sq(p, dt, pw) + 0.35 * osc_sq(s, dt / 2, 0.5);
        double fe = (1 - exp(-t / 0.002)) * exp(-t / c->p[0]), fc = 220 + c->p[1] * fe + 2.5 * f0;
        double y = svf(&b, svf(&a, v, fc, 1.1, 0, 0), fc, 0.7, 0, 0);
        o[i] = (float)(0.3 * adsr(t, gate, 0.004, 0.25, 0.7, 0.06) * y); }
}
static void p_juno(const Cand *c, float *x, long n) { Bq h = bq_hp(70, 0.7); bq_run(h, x, n); fx_chorus(x, n, 2, 3.2, 1.8, 0.83, 0, 0, 0.5, 1); }
// 9. Supersaw (JP-8000 type): 7 detuned saws, high-pass 100, low-pass 5.5 kHz, a little drive
static void v_supersaw(const Cand *c, double f0, double gate, float *o, long n) {
    static const double D[7] = {0, -11, 11, -22, 22, -35, 35}; double ph[7]; for (int k = 0; k < 7; k++) ph[k] = r01(&G);
    Svf lp = {0}, hp = {0};
    for (long i = 0; i < n; i++) { double t = (double)i / SR, v = 0;
        for (int k = 0; k < 7; k++) { double dt = f0 * pow(2, D[k] * c->p[0] / 1200) / SR; ph[k] = frac(ph[k] + dt); v += (k ? 0.6 : 1) * osc_saw(ph[k], dt); }
        double h; svf(&hp, v, 100, 0.7, 0, &h); double y = svf(&lp, h, 5500, 0.7, 0, 0);
        o[i] = (float)(0.12 * tanh(1.5 * y) * gatenv(t, gate, 0.003, 0.03)); }
}
// 10. Reese bass: two saws at f0 -+ p[0] Hz (a beat of 2 p[0] Hz), a sine sub, 24 dB low-pass (resonant), drive
static void v_reese(const Cand *c, double f0, double gate, float *o, long n) {
    double a = r01(&G), b = r01(&G), s = r01(&G); Svf l1 = {0}, l2 = {0};
    for (long i = 0; i < n; i++) { double t = (double)i / SR, gf = glide_f(c, t), da = (f0 * gf - c->p[0]) / SR, db = (f0 * gf + c->p[0]) / SR; a = frac(a + da); b = frac(b + db); s += f0 * gf / SR;
        double v = osc_saw(a, da) + osc_saw(b, db) + 0.5 * sn(s), y = svf(&l2, svf(&l1, v, c->p[1], 1.6, 0, 0), c->p[1], 0.7, 0, 0);
        o[i] = (float)(0.3 * tanh(2 * y) * gatenv(t, gate, 0.003, 0.03)); }
}
// 11. 808 with saturation: sine with a small pitch dive (+p[0] fraction, tau 35 ms), long decay, asymmetric drive (even + odd harmonics), click
static void v_808(const Cand *c, double f0, double gate, float *o, long n) {
    double ph = 0; Bq cl = bq_lp(4000, 0.7);
    for (long i = 0; i < n; i++) { double t = (double)i / SR; ph += f0 * glide_f(c, t) * (1 + c->p[0] * exp(-t / 0.035)) / SR;
        double a = exp(-t / 0.35) * (1 - exp(-t / 0.001)) * (t > gate ? exp(-(t - gate) / 0.03) : 1), y = a * sn(ph);
        y = tanh(c->p[1] * (y + 0.2)) - tanh(c->p[1] * 0.2);
        o[i] = (float)(0.4 * y + 0.3 * bq(&cl, white()) * exp(-t / 0.0015)); }
}
// 12. Choir "ooh" (ROMpler vocal): 3 voices +-9 cents, glottal-like source (saw through a 900 Hz one-pole), formants 300/870/2240 Hz,
// delayed 5.6 Hz vibrato, breath noise through the same formants, air above 5 kHz
static void v_choir(const Cand *c, double f0, double gate, float *o, long n) {
    static const double D[3] = {0, 9, -9}; double ph[3]; for (int k = 0; k < 3; k++) ph[k] = r01(&G);
    Op tilt = {0}; Bq f1 = bq_bp(300, 5), f2 = bq_bp(870, 9), f3 = bq_bp(2240, 18), ah = bq_hp(5000, 0.7); double vp = r01(&G);
    for (long i = 0; i < n; i++) { double t = (double)i / SR, vib = 1 + 0.005 * clampd(t / 0.12, 0, 1) * sn(5.6 * t + vp), v = 0;
        for (int k = 0; k < 3; k++) { double dt = f0 * vib * pow(2, D[k] / 1200) / SR; ph[k] = frac(ph[k] + dt); v += osc_saw(ph[k], dt); }
        double src = op_lp(&tilt, v, 900) + c->p[0] * white();
        double y = bq(&f1, src) + 0.45 * bq(&f2, src) + 0.12 * bq(&f3, src) + 0.02 * bq(&ah, white());
        o[i] = (float)(0.5 * y * gatenv(t, gate, 0.05, 0.1)); }
}
// 13. Vocoder chord stab: carrier = saws at 1, 2, 3 x f0 (octave + twelfth), 16-band filterbank 120 Hz - 8 kHz shaped by an "ah" envelope
// (formants 700/1220/2600), unvoiced noise in the bands above 2.5 kHz, a consonant noise burst at the onset
#define VB 16
static void v_vocoder(const Cand *c, double f0, double gate, float *o, long n) {
    Bq bc[VB], bn[VB]; double gv[VB], gn[VB]; static const double F[3] = {700, 1220, 2600}, W[3] = {1, 0.7, 0.35};
    for (int b = 0; b < VB; b++) { double fc = 120 * pow(8000 / 120.0, b / (VB - 1.0)); bc[b] = bq_bp(fc, 6); bn[b] = bq_bp(fc, 6);
        double g = 0.05; for (int k = 0; k < 3; k++) g = fmax(g, W[k] * exp(-pow(log2(fc / F[k]) / 0.35, 2))); gv[b] = g; gn[b] = fc > 2500 ? 0.35 : 0.02; }
    double p1 = r01(&G), p2 = r01(&G), p3 = r01(&G);
    for (long i = 0; i < n; i++) { double t = (double)i / SR, d1 = f0 / SR; p1 = frac(p1 + d1); p2 = frac(p2 + 2 * d1); p3 = frac(p3 + 3 * d1);
        double car = osc_saw(p1, d1) + 0.7 * osc_saw(p2, 2 * d1) + 0.5 * osc_saw(p3, 3 * d1), nz = white(), burst = 1 + 3 * exp(-t / 0.02), y = 0;
        for (int b = 0; b < VB; b++) y += gv[b] * bq(&bc[b], car) + gn[b] * burst * c->p[0] * bq(&bn[b], nz);
        o[i] = (float)(0.35 * y * gatenv(t, gate, 0.005, 0.03)); }
}
// 16. Wavetable synth (Serum type): frames sine -> organ (k 1,2,3,4,6,8) -> saw -> vowel; position starts at p[0] and falls to 1 (organ) with tau 50 ms,
// a 6.7 Hz LFO on the position (+-p[1]), 3 unison voices +-10 cents; additive render up to 48 harmonics
#define WH 48
static double wt_amp(int frame, int k, double f0) {
    switch (frame) {
    case 0: return k == 1;
    case 1: { static const double O[9] = {0, 1, 0.7, 0.6, 0.5, 0.1, 0.35, 0, 0.3}; return k <= 8 ? O[k] : 0; }
    case 2: return 1.0 / k;
    default: { double f = k * f0; return (1.0 / k) * (1 + 4 * exp(-pow(log2(f / 700) / 0.3, 2)) + 3 * exp(-pow(log2(f / 1200) / 0.3, 2))) / 3; }
    }
}
static void v_wavetable(const Cand *c, double f0, double gate, float *o, long n) {
    static const double D[3] = {0, 10, -10}; double ph[3][WH + 1], am[WH + 1] = {0};
    for (int u = 0; u < 3; u++) for (int k = 1; k <= WH; k++) ph[u][k] = r01(&G);
    for (long i = 0; i < n; i++) { double t = (double)i / SR;
        if (i % 64 == 0) { double pos = clampd(1 + (c->p[0] - 1) * exp(-t / 0.05) + c->p[1] * sn(6.7 * (g_t0 + t)), 0, 2.999); int fl = (int)pos; double u = pos - fl;
            for (int k = 1; k <= WH; k++) am[k] = (1 - u) * wt_amp(fl, k, f0) + u * wt_amp(fl + 1, k, f0); }
        double v = 0;
        for (int u = 0; u < 3; u++) { double fu = f0 * pow(2, D[u] / 1200); for (int k = 1; k <= WH; k++) { double f = k * fu; if (f > 16000) break; ph[u][k] += f / SR; v += am[k] * sn(ph[u][k]); } }
        o[i] = (float)(0.15 * v * gatenv(t, gate, 0.003, 0.03)); }
}
// 17. Hoover (Alpha Juno "What The"): PWM saws detuned +-25 cents plus an octave-down voice, a 2-semitone scoop up into the note (tau 45 ms), heavy chorus
static void v_hoover(const Cand *c, double f0, double gate, float *o, long n) {
    static const double D[4] = {0, 25, -25, -1200}, A[4] = {1, 0.8, 0.8, 0.5}; double ph[4]; for (int k = 0; k < 4; k++) ph[k] = r01(&G); Svf lp = {0};
    for (long i = 0; i < n; i++) { double t = (double)i / SR, bend = pow(2, -c->p[0] * exp(-t / 0.045) / 12), pw = 0.3 + 0.15 * sn(1.3 * (g_t0 + t)), v = 0;
        for (int k = 0; k < 4; k++) { double dt = f0 * bend * pow(2, D[k] / 1200) / SR; ph[k] = frac(ph[k] + dt); double p2 = frac(ph[k] + pw); v += A[k] * (osc_saw(ph[k], dt) - osc_saw(p2, dt)); }
        o[i] = (float)(0.15 * svf(&lp, v, 6000, 0.7, 0, 0) * adsr(t, gate, 0.005, 0.3, 0.8, 0.07)); }
}
static void p_hoover(const Cand *c, float *x, long n) { fx_chorus(x, n, 2, 8, 3, 0.5, 0, 0, 0.5, 0); }
// 18. Synth brass stab (Oberheim / K-pop brass): two saws +-6 cents + a saw an octave up, a +25 cent blip into the note, filter envelope swell
static void v_brass(const Cand *c, double f0, double gate, float *o, long n) {
    double a = r01(&G), b = r01(&G), d = r01(&G); Svf lp = {0};
    for (long i = 0; i < n; i++) { double t = (double)i / SR, bl = pow(2, 25 * exp(-t / 0.02) / 1200), da = f0 * bl * pow(2, -6 / 1200.0) / SR, db = f0 * bl * pow(2, 6 / 1200.0) / SR, dd = 2 * f0 * bl / SR;
        a = frac(a + da); b = frac(b + db); d = frac(d + dd);
        double fe = clampd(t / 0.025, 0, 1) * (0.35 + 0.65 * exp(-fmax(0, t - 0.025) / 0.12)) * (t > gate ? exp(-(t - gate) / 0.05) : 1);
        double v = osc_saw(a, da) + osc_saw(b, db) + 0.3 * osc_saw(d, dd), y = svf(&lp, v, f0 * (1.5 + 14 * fe), 0.9, 0, 0);
        o[i] = (float)(0.25 * y * adsr(t, gate, 0.012, 0.2, 0.8, 0.07)); }
}
// 19. Granular pad (grain cloud): 35-60 ms Hann grains of an octave-and-fifth stack (k 1,2,3,4,6,8) with +-15 cent jitter, plus band-noise grains
static void v_granular(const Cand *c, double f0, double gate, float *o, long n) {
    static const int K[6] = {1, 2, 3, 4, 6, 8}; static const double A[6] = {1, 0.7, 0.6, 0.5, 0.35, 0.3};
    double win = gate + 0.02; int ng = (int)(c->p[0] * win);
    for (int g = 0; g < ng; g++) {
        double gs = rr(&G, -0.02, win - 0.035), gl = rr(&G, 0.035, 0.06), cents = rr(&G, -15, 15), ga = rr(&G, 0.5, 1); int noisy = r01(&G) < 0.3;
        double ph[6]; for (int k = 0; k < 6; k++) ph[k] = r01(&G); Bq nb = bq_bp(rr(&G, 1000, 8000), 2);
        long a = (long)(fmax(gs, 0) * SR), m = (long)(gl * SR);
        for (long j = 0; j < m && a + j < n; j++) { double w = 0.5 - 0.5 * cos(TAU * j / m), v = 0;
            if (noisy) v = 2 * bq(&nb, white());
            else for (int k = 0; k < 6; k++) { ph[k] += K[k] * f0 * pow(2, cents / 1200) / SR; v += A[k] * sn(ph[k]); }
            o[a + j] += (float)(0.1 * ga * w * v); }
    }
}

// 20. Harmonium / reed organ with an octave coupler and a quint (2 2/3') stop: reuses the reed model of v_accordion with p[3] the quint level
// 21. FM bell-bass (DX7 type): 1:1 body (index 2 -> 0.4, tau 0.15 s) + a bell pair two octaves up (c 4, m 5.6, inharmonic, tau 0.3 s)
static void v_fmbell(const Cand *c, double f0, double gate, float *o, long n) {
    double a = r01(&G), m = r01(&G), b = r01(&G), m2 = r01(&G);
    for (long i = 0; i < n; i++) { double t = (double)i / SR, f = f0 * glide_f(c, t); a += f / SR; m += f / SR; b += 4 * f / SR; m2 += 5.6 * f / SR;
        double env = (1 - exp(-t / 0.002)) * exp(-t / 0.6) * (t > gate ? exp(-(t - gate) / 0.04) : 1);
        double v = sin(TAU * a + (2 * exp(-t / 0.15) + 0.4) * sn(m)) + c->p[0] * exp(-t / 0.3) * sin(TAU * b + 1.5 * sn(m2));
        o[i] = (float)(0.35 * env * v); }
}
// 22. Talking filter ("yoi" / talkbox-style formant sweep) on a saw + octave saw: two formant band-passes moving o -> a -> o over the note
static void v_talk(const Cand *c, double f0, double gate, float *o, long n) {
    double p1 = r01(&G), p2 = r01(&G); Svf a = {0}, b = {0}, l = {0};
    for (long i = 0; i < n; i++) { double t = (double)i / SR, f = f0 * glide_f(c, t), d1 = f / SR; p1 = frac(p1 + d1); p2 = frac(p2 + 2 * d1);
        double m = sin(M_PI * clampd(t / c->p[0], 0, 1)), F1 = 450 + 300 * m, F2 = 800 + 450 * m, v = osc_saw(p1, d1) + 0.6 * osc_saw(p2, 2 * d1), bp1, bp2;
        svf(&a, v, F1, 5, &bp1, 0); svf(&b, v, F2, 7, &bp2, 0); double lo = svf(&l, v, 250, 0.7, 0, 0);
        o[i] = (float)(0.3 * (bp1 + 0.6 * bp2 + 0.5 * lo) * gatenv(t, gate, 0.004, 0.03)); }
}
// 23. Low whistle / flute with breath: near-sine with a weak 2nd and 3rd, delayed vibrato, breath noise band-passed around the fundamental and a 4-8 kHz air band
static void v_flute(const Cand *c, double f0, double gate, float *o, long n) {
    f0 *= 2;   // Alex's DAW octave (F#3): a flute cannot play F#2
    double ph = r01(&G); Bq nb = bq_bp(f0 * 2, 3), air = bq_bp(5500, 0.8);
    for (long i = 0; i < n; i++) { double t = (double)i / SR, vib = 1 + 0.004 * clampd((t - 0.08) / 0.1, 0, 1) * sn(5.2 * t); ph += f0 * vib / SR;
        double e = gatenv(t, gate, 0.03, 0.05), v = sn(ph) + 0.25 * sn(2 * ph) + 0.08 * sn(3 * ph);
        double br = c->p[0] * (bq(&nb, white()) + 0.5 * bq(&air, white())) * (0.6 + 1.5 * exp(-t / 0.04));
        o[i] = (float)(0.4 * e * (v + br)); }
}
// 24. Jersey club "bed squeak" + stab: a pitched squeak chirp (harmonic, 16 f0 -> 22 f0 -> 18 f0 in 120 ms, formant 2 kHz) layered on a saw + octave stab
static void v_jersey(const Cand *c, double f0, double gate, float *o, long n) {
    double sq = r01(&G), a = r01(&G), b = r01(&G); Bq fm = bq_peak(2000, 2, 8); Svf lp = {0};
    for (long i = 0; i < n; i++) { double t = (double)i / SR, u = clampd(t / 0.12, 0, 1), r = u < 0.5 ? 16 + 12 * u : 22 - 8 * (u - 0.5), d1 = f0 / SR;
        sq += r * f0 / SR; a = frac(a + d1); b = frac(b + 2 * d1);
        double s = (sn(sq) + 0.4 * sn(2 * sq)) * (t < 0.12 ? sin(M_PI * u) : 0), st = svf(&lp, osc_saw(a, d1) + 0.6 * osc_saw(b, 2 * d1), 1800, 0.8, 0, 0) * gatenv(t, gate, 0.003, 0.04);
        o[i] = (float)(0.3 * (c->p[0] * bq(&fm, s) + st)); }
}

// Power-chord stab (K-pop / EDM): root + fifth (1.5 f0) + octave, each a pair of saws +-7 cents through a 24 dB low-pass at p[1] x f0 with a short filter envelope;
// fifth level p[0], octave level p[2]; portamento via glide_f
static void v_power(const Cand *c, double f0, double gate, float *o, long n) {
    static const double R[3] = {1, 1.5, 2}; double ph[6]; for (int k = 0; k < 6; k++) ph[k] = r01(&G); Svf a = {0}, b = {0};
    double A[3] = {1, c->p[0], c->p[2]};
    for (long i = 0; i < n; i++) { double t = (double)i / SR, gf = glide_f(c, t), v = 0;
        for (int k = 0; k < 3; k++) for (int d = 0; d < 2; d++) { double dt = R[k] * f0 * gf * pow(2, (d ? 7 : -7) / 1200.0) / SR; ph[2 * k + d] = frac(ph[2 * k + d] + dt); v += A[k] * osc_saw(ph[2 * k + d], dt); }
        double fc = f0 * (c->p[1] + 4 * exp(-t / 0.05)), y = svf(&b, svf(&a, v, fc, 0.9, 0, 0), fc, 0.7, 0, 0);
        o[i] = (float)(0.2 * y * gatenv(t, gate, 0.004, 0.03)); }
}

// ---- the dispatcher's Gemini hypotheses (2026-11-16), unverified, built as specified ----
// noise burst shared by G1 and the two-layer control: white, 5 ms attack, decays to -40 dB by p_dec s
static double burst(double t, double dec) { return (t < 0.005 ? t / 0.005 : exp(-(t - 0.005) * 4.6 / dec)); }
// G1 FM hollow brass / donk: sine carrier at f0 with two parallel modulators at 2 f0 (index p[0]) and 3 f0 (index p[1]), free 6.5 Hz LFO on fine pitch
// (+-p[2] cents), 12 dB low-pass 2.8 kHz with a short envelope (+3 kHz, tau 30 ms), plus a bright white-noise burst p[3] dB re the tone (5 ms / 90 ms)
static void v_g1fm(const Cand *c, double f0, double gate, float *o, long n) {
    double a = r01(&G), m1 = r01(&G), m2 = r01(&G); Svf lp = {0}; double nb = db2a(c->p[3]);
    for (long i = 0; i < n; i++) { double t = (double)i / SR, f = f0 * pow(2, c->p[2] * sn(6.5 * (g_t0 + t)) / 1200);
        a += f / SR; m1 += 2 * f / SR; m2 += 3 * f / SR;
        double y = sin(TAU * a + c->p[0] * sn(m1) + c->p[1] * sn(m2)); y = svf(&lp, y, 2800 + 3000 * exp(-t / 0.03), 0.707, 0, 0);
        o[i] = (float)(0.4 * (y + nb * 0.7 * white() * burst(t, 0.09))); }
}
static void p_g1fm(const Cand *c, float *x, long n) { fx_room(x, n, 0.12, 0.4); }
// G2 muted trombone / horn stab: additive brass (k 1-12, octave and fifth emphasised, upper harmonics grow with the attack), straight-mute resonance 1.5 kHz,
// natural vibrato 6.5 Hz +-6 cents, a short filtered noise burst, high-pass 85 Hz, low-pass 3.2 kHz 18 dB/oct, transient boost over the first 20 ms; chorus 6.5 Hz in post
static void v_g2brass(const Cand *c, double f0, double gate, float *o, long n) {
    static const double A[13] = {0, 1, 0.9, 0.7, 0.6, 0.25, 0.45, 0.1, 0.3, 0.1, 0.08, 0.04, 0.07}; double ph[13]; for (int k = 1; k <= 12; k++) ph[k] = r01(&G);
    Bq mute = bq_peak(1500, 2, 6), hp = bq_hp(85, 0.707), nbp = bq_bp(2000, 2); Svf lp = {0}; Op lp3 = {0};
    for (long i = 0; i < n; i++) { double t = (double)i / SR, vib = pow(2, 6 * sn(6.5 * (g_t0 + t)) / 1200), br = clampd(t / 0.03, 0, 1), v = 0;
        for (int k = 1; k <= 12; k++) { double f = k * f0 * vib; ph[k] += f / SR; v += A[k] * pow(br, 0.3 * (k - 1)) * sn(ph[k]); }
        v = bq(&mute, v) + 0.3 * bq(&nbp, white()) * exp(-t / 0.012);
        double y = op_lp(&lp3, svf(&lp, bq(&hp, v), 3200, 0.707, 0, 0), 3200) * (1 + 0.5 * exp(-t / 0.02));
        o[i] = (float)(0.35 * y); }
}
static void p_g2brass(const Cand *c, float *x, long n) { fx_chorus(x, n, 2, 7, 1.0, 6.5, 0, 0, 0.3, 0); }
// G3 pulse-width stack: pulse (width p[0]) at f0 + square at 2 f0 (-6 dB), white noise ring-modulated by the pulse (p[3]), PWM LFO 6.5 Hz (+-p[1] x width),
// fine pitch +-p[2] cents at 6.5 Hz, 24 dB low-pass 2.2 kHz (resonance ~30 %)
static void v_g3pulse(const Cand *c, double f0, double gate, float *o, long n) {
    double a = r01(&G), b = r01(&G); Svf l1 = {0}, l2 = {0};
    for (long i = 0; i < n; i++) { double t = (double)i / SR, lfo = sn(6.5 * (g_t0 + t)), f = f0 * pow(2, c->p[2] * lfo / 1200), da = f / SR, db = 2 * f / SR;
        a = frac(a + da); b = frac(b + db); double pw = c->p[0] * (1 + c->p[1] * lfo), pu = osc_sq(a, da, pw) - (2 * pw - 1);   // remove the pulse's DC
        double v = pu + 0.5 * osc_sq(b, db, 0.5) + c->p[3] * white() * pu, y = svf(&l2, svf(&l1, v, 2200, 1.0, 0, 0), 2200, 0.6, 0, 0);
        o[i] = (float)(0.3 * y); }
}
// two-layer control: the measured tone stack k = 1, 2, 3, 4, 6, 8 (syn_gstack levels 0/-3/-4/-5/-9/-11 dB) and a separate white-noise burst (5 ms / 90 ms, p[0] dB)
static void v_twolayer(const Cand *c, double f0, double gate, float *o, long n) {
    static const int K[6] = {1, 2, 3, 4, 6, 8}; static const double L[6] = {0, -3, -4, -5, -9, -11}; double ph[6]; for (int k = 0; k < 6; k++) ph[k] = r01(&G);
    double nb = db2a(c->p[0]); Bq hp = bq_hp(300, 0.707);
    for (long i = 0; i < n; i++) { double t = (double)i / SR, v = 0; for (int k = 0; k < 6; k++) { ph[k] += K[k] * f0 / SR; v += db2a(L[k]) * sn(ph[k]); }
        o[i] = (float)(0.3 * (v / 2.5 + nb * bq(&hp, white()) * burst(t, 0.09))); }
}

// ---- synth brass stab family (dispatcher, 2026-11-16: an independent ear impression of a buzzy synth-brass stab with a noise click) ----
// p[0] saws per layer, p[1] detune spread cents, p[2] filter base (x f0), p[3] filter envelope (x f0), p[4] resonance Q, p[5] drive, p[6] breath noise level,
// p[7] click dB (white HP 2 kHz, 2 ms / 25 ms), p[8] low shelf at 220 Hz dB (the root under the 280-740 Hz stack), p[9] layers: 0 = saw + octave saw, 1 = orchestra-hit stack 1,2,4,8 + fifths 3,6
// filter envelope: opens over 25 ms (the swell), then closes to 30 % with tau 80 ms
static void v_sbrass(const Cand *c, double f0, double gate, float *o, long n) {
    static const double LR0[2] = {1, 2}, LA0[2] = {1, 0.45}, LR1[6] = {1, 2, 4, 8, 3, 6}, LA1[6] = {0.8, 1, 0.8, 0.4, 0.7, 0.5};
    int nl = c->p[9] > 0 ? 6 : 2, ns = (int)c->p[0]; const double *LR = nl == 6 ? LR1 : LR0, *LA = nl == 6 ? LA1 : LA0;
    double ph[6][8]; for (int l = 0; l < nl; l++) for (int k = 0; k < ns; k++) ph[l][k] = r01(&G);
    Svf f1 = {0}, f2 = {0}; Bq ls = bq_lshelf(220, c->p[8]), ck = bq_hp(2000, 0.707), brb = bq_bp(1800, 1.2); double ds = 0, cl = db2a(c->p[7]);
    for (long i = 0; i < n; i++) { double t = (double)i / SR, v = 0;
        for (int l = 0; l < nl; l++) for (int k = 0; k < ns; k++) { double cents = ns > 1 ? c->p[1] * (2.0 * k / (ns - 1) - 1) : 0, dt = LR[l] * f0 * pow(2, cents / 1200) / SR;
            if (dt > 0.45) continue; ph[l][k] = frac(ph[l][k] + dt); v += LA[l] * osc_saw(ph[l][k], dt) / ns; }
        double fe = t < 0.025 ? sin(0.5 * M_PI * t / 0.025) : 0.3 + 0.7 * exp(-(t - 0.025) / 0.08), fc = f0 * (c->p[2] + c->p[3] * fe);
        double y = svf(&f2, svf(&f1, v, fc, c->p[4], 0, 0), fc, 0.7, 0, 0) + c->p[6] * bq(&brb, white()) * fe;
        y = c->p[5] > 0 ? tanh_aa(&ds, c->p[5] * y) / c->p[5] : y;
        y = bq(&ls, y) + cl * bq(&ck, white()) * (t < 0.002 ? t / 0.002 : exp(-(t - 0.002) / 0.008));
        o[i] = (float)(0.4 * y); }
}
static void p_sbrass(const Cand *c, float *x, long n) { if (c->p[10] > 0) fx_chorus(x, n, 3, 6, 1.0, 0.7, 0, 0, c->p[10], 0); }

// ---- vocal chop family (dispatcher, 2026-11-16: independent listeners heard "pitch-shifted vocal chops", "breathy, formant-like") ----
// source-filter voice: band-limited pulse train through a glottal tilt (one-pole 700 Hz), vibrato 6.7 Hz +-12 cents plus a slow drift of a few cents,
// 4 formant resonators p[0..3] Hz (levels 0/-6/-16/-22 dB); p[4] = 0: formants fixed while the pitch changes, else the pitch (Hz) the chop was "sung" at:
// formants scale by f0 / p[4] (a sample pitched down); aspiration noise 2-8 kHz p[5] with its own 5 ms / 90 ms envelope; p[6] s of breath-only 'h' before voicing
static void v_vox(const Cand *c, double f0, double gate, float *o, long n) {
    static const double FL[4] = {0, -6, -16, -22}, BW[4] = {80, 90, 120, 150};
    double sc = c->p[4] > 0 ? f0 / c->p[4] : 1, ph = r01(&G), dr = rr(&G, -4, 4), vp = r01(&G); Bq fm[4], fn[4];
    for (int k = 0; k < 4; k++) { double F = c->p[k] * sc; fm[k] = bq_bp(F, F / (BW[k] * fmax(sc, 0.5))); fn[k] = fm[k]; }
    Op tilt = {0}; Bq a1 = bq_hp(2000, 0.707), a2 = bq_lp(8000, 0.707); double asp = c->p[5], h0 = c->p[6];
    for (long i = 0; i < n; i++) { double t = (double)i / SR, cents = 12 * sn(6.7 * t + vp) + dr * t / 0.2, f = f0 * pow(2, cents / 1200), dt = f / SR; ph = frac(ph + dt);
        double voiced = t < h0 ? 0 : clampd((t - h0) / 0.015, 0, 1), src = op_lp(&tilt, osc_saw(ph, dt), 700) * voiced, nz = white(), y = 0;
        for (int k = 0; k < 4; k++) y += db2a(FL[k]) * (bq(&fm[k], src) + 0.15 * asp * bq(&fn[k], nz) * (t < h0 + 0.03 ? 1 : 0.3));
        double ae = t < 0.005 ? t / 0.005 : exp(-(t - 0.005) * 4.6 / 0.09);
        o[i] = (float)(0.6 * (y + asp * 0.3 * bq(&a2, bq(&a1, nz)) * ae)); }
}

// ---- the bass stab (glidy_fable analysis, 2026-11-16): notes from fable_loop.txt at their own MIDI (F#1..C#2), raw level (no normalisation) ----
// envelopes shared by the three recipes: tone 20 ms linear attack, flat, 10 ms linear release after the gate; the f0 partial (recipes 1 and 3) starts 20 ms later
// with a 30 ms attack; noise: pinked white, high-pass 1.2 kHz and low-pass 10 kHz (12 dB/oct each), 1 ms attack, falling 5 dB across the note, 5 ms release,
// each octave band 1.2-9 kHz about p[2] dB re the f0 partial (calibrated on the 2.4-4.8 kHz band). p[0] tone on, p[1] noise on, p[2] noise level dB re f0, p[4] noise low-pass Hz (0 = 10 kHz)
static double rel_lin(double t, double gate, double r) { return t < gate ? 1 : clampd(1 - (t - gate) / r, 0, 1); }
static double stab_tone_env(double t, double gate) { return clampd(t / 0.020, 0, 1) * rel_lin(t, gate, 0.010); }
static double stab_f0_env(double t, double gate) { return clampd((t - 0.020) / 0.030, 0, 1) * rel_lin(t, gate, 0.010); }
static double g_noise_cal = 0;   // gain that puts the 2.4-4.8 kHz octave of the noise chain at 0 dB re a unit sine's power (computed once)
typedef struct { double b0, b1, b2; Bq hp, lp; } NzChain;
static NzChain nz_init(double lp) { NzChain z = {0, 0, 0, bq_hp(1200, 0.707), bq_lp(lp > 0 ? lp : 10000, 0.707)}; return z; }
static double nz_next(NzChain *z) { double w = white(); z->b0 = 0.99765 * z->b0 + w * 0.0990460; z->b1 = 0.96300 * z->b1 + w * 0.2965164; z->b2 = 0.57000 * z->b2 + w * 1.0526913;
    return bq(&z->lp, bq(&z->hp, z->b0 + z->b1 + z->b2 + w * 0.1848)); }
static void nz_calibrate(void) {
    if (g_noise_cal > 0) return;
    NzChain z = nz_init(10000); Bq a = bq_hp(2400, 0.707), b = bq_hp(2400, 0.707), c = bq_lp(4800, 0.707), d = bq_lp(4800, 0.707); double p = 0; long n = 2 * SR;
    for (long i = 0; i < n; i++) { double y = bq(&d, bq(&c, bq(&b, bq(&a, nz_next(&z))))); if (i > SR / 10) p += y * y; }
    p /= n - SR / 10; g_noise_cal = sqrt(0.5 / p);
}
static double stab_noise(const Cand *c, NzChain *z, double t, double gate) {
    double e = clampd(t / 0.001, 0, 1) * db2a(-5 * clampd(t / gate, 0, 1)) * (t < gate ? 1 : clampd(1 - (t - gate) / 0.005, 0, 1));
    return e > 0 ? g_noise_cal * db2a(c->p[2]) * e * nz_next(z) : 0;
}
// Recipe 1: additive sines at f0 x {1,2,3,4,6,8,12,16}, levels {0,-14,-17,-17,-20,-22,-22,-27} dB, + the noise
static void v_stab1(const Cand *c, double f0, double gate, float *o, long n) {
    static const double K[8] = {1, 2, 3, 4, 6, 8, 12, 16}, L[8] = {0, -14, -17, -17, -20, -22, -22, -27}; double ph[8]; for (int k = 0; k < 8; k++) ph[k] = r01(&G);
    nz_calibrate(); NzChain z = nz_init(c->p[4]);
    for (long i = 0; i < n; i++) { double t = (double)i / SR, v = 0;
        if (c->p[0] > 0) for (int k = 0; k < 8; k++) { ph[k] += K[k] * f0 / SR; v += db2a(L[k]) * sn(ph[k]) * (k ? stab_tone_env(t, gate) : stab_f0_env(t, gate)); }
        if (c->p[1] > 0) v += stab_noise(c, &z, t, gate);
        o[i] = (float)(0.25 * v); }
}
// Recipe 2: FM, carrier sine at f0 with modulators at 2 f0 and 3 f0 (index p[3] each) + a sine at 4 f0 at -17 dB, + the noise (tone envelope on the whole FM tone)
static void v_stab2(const Cand *c, double f0, double gate, float *o, long n) {
    double a = r01(&G), m1 = r01(&G), m2 = r01(&G), q = r01(&G); nz_calibrate(); NzChain z = nz_init(c->p[4]);
    for (long i = 0; i < n; i++) { double t = (double)i / SR, v = 0; a += f0 / SR; m1 += 2 * f0 / SR; m2 += 3 * f0 / SR; q += 4 * f0 / SR;
        if (c->p[0] > 0) v = (sin(TAU * a + c->p[3] * sn(m1) + c->p[3] * sn(m2)) + db2a(-17) * sn(q)) * stab_tone_env(t, gate);
        if (c->p[1] > 0) v += stab_noise(c, &z, t, gate);
        o[i] = (float)(0.25 * v); }
}
// Recipe 3: sine at f0 (0 dB) + a 50 % pulse at 2 f0 through a 24 dB/oct low-pass at 600 Hz (its fundamental -14 dB) + a sine at 3 f0 (-17 dB), + the noise
static void v_stab3(const Cand *c, double f0, double gate, float *o, long n) {
    double a = r01(&G), p = r01(&G), d = r01(&G); Svf l1 = {0}, l2 = {0}; nz_calibrate(); NzChain z = nz_init(c->p[4]);
    for (long i = 0; i < n; i++) { double t = (double)i / SR, v = 0, dt = 2 * f0 / SR; a += f0 / SR; p = frac(p + dt); d += 3 * f0 / SR;
        double pu = svf(&l2, svf(&l1, osc_sq(p, dt, 0.5), 600, 0.54, 0, 0), 600, 1.31, 0, 0) * (M_PI / 4) * db2a(-14);   // Butterworth 4th order; square fundamental 4/pi -> 1
        if (c->p[0] > 0) v = sn(a) * stab_f0_env(t, gate) + (pu + db2a(-17) * sn(d)) * stab_tone_env(t, gate);
        if (c->p[1] > 0) v += stab_noise(c, &z, t, gate);
        o[i] = (float)(0.25 * v); }
}

// ---------------- the candidates (the one owner of names, builds and parameters) ----------------
#define MEASDEF MEAS, 0.025, 0.14, 0.06
#define NATDEF NAT, 0, 0, 0
// field order: family, how, voice, post, env (MEAS/NAT, attack, hold end, release), bed, rise dB, duck dB, note-noise dB, glide s, p[]
static const Cand CANDS[] = {
    {"Hammond B3 tonewheel organ (drawbars 00 8786 066: 8' 4' 2 2/3' 2' 1 1/3' 1'), key click, scanner chorus C3 6.8 Hz, Leslie slow, noise bed",
     "9 tonewheel sines at drawbar ratios, contacts closing at random 0-4 ms (the click), C3 chorus = dry + 6.8 Hz triangle-swept delay, Leslie 122 crossover 800 Hz (horn 0.8 Hz, drum 0.7 Hz), per-note noise layer",
     v_hammond, p_hammond, MEASDEF, 1, 4, 5, 99, 0, {0, 0, 8, 7, 8, 7, 0, 6, 6, -24, 0, 0, 0, 0.6, 0.5, 0}},
    {"Hammond B3, same drawbars, natural organ gate, 2nd-harmonic percussion, overdrive into a Leslie FAST 6.7 Hz, no bed",
     "as 01 but the gate is Alex's note length, percussion 2nd (decay 0.2 s), tube overdrive into a Leslie at 6.7 Hz (horn and drum)",
     v_hammond, p_hammond, NATDEF, 0, 0, 0, -200, 0, {0, 0, 8, 7, 8, 7, 0, 6, 6, -20, 2, 0.2, 0.6, 0, 0, 2.5}},
    {"Accordion, musette register (three 8' reeds +-3.35 Hz: a 6.7 Hz beat) + 4' reed, bellows body, reed air, noise bed",
     "band-limited reed waves (pulse 22 % + saw), centre and +-3.35 Hz reeds, H reed -6 dB, body peak 1.1 kHz, low-pass 3.5 kHz, air at 3.2 kHz",
     v_accordion, 0, MEASDEF, 1, 4, 4, 99, 0, {3.35, 0.5, -30, 0}},
    {"Accordion, musette register, natural gate, no bed",
     "as 03 with Alex's note length as the gate, more air, no 4' reed",
     v_accordion, 0, NATDEF, 0, 0, 0, -200, 0, {3.35, 0, -24, 0}},
    {"Harmonium / reed organ: 8' reed + octave coupler (4') + quint stop (2 2/3'), no musette, noise bed",
     "the reed model of 03 with a single in-tune 8' reed, 4' at -2 dB and a 2 2/3' reed at -4 dB (the octave-and-fifth stack built from reeds)",
     v_accordion, 0, MEAS, 0.03, 0.14, 0.06, 1, 4, 5, 99, 0, {0, 0.8, -32, 0.63}},
    {"Wurlitzer 200A electric piano, deep tremolo 6.7 Hz, measured swell, noise bed",
     "reed sine with a decaying bark through an asymmetric pickup (x^2 x^3 x^4: strong 2nd), attack transient; tremolo AM 6.7 Hz depth 0.85; per-note noise layer",
     v_wurli, p_wurli, MEASDEF, 1, 4, 4, 99, 0, {0.8, 0.85, 6.7}},
    {"Wurlitzer 200A, natural decay, tremolo 5.8 Hz moderate, no bed",
     "as 06 with Alex's note length as the damper gate, stronger bark, tremolo 5.8 Hz depth 0.5 (the 200A's own rate)",
     v_wurli, p_wurli, NATDEF, 0, 0, 0, -200, 0, {1.1, 0.5, 5.8}},
    {"String machine (Solina / ARP String Ensemble) 8' + 4', gated by a sidechain, ensemble chorus, noise bed",
     "divide-down saws 8' and 4' (-3 dB), low-pass 3.2 kHz, 3-tap ensemble (0.63 Hz 1.2 ms + 6.7 Hz 0.22 ms), slower swell 40 ms",
     v_strings, p_strings, MEAS, 0.04, 0.15, 0.07, 1, 3, 3, 99, 0, {0.7}},
    {"FM bell-bass (DX7 type): 1:1 bass body + an inharmonic bell pair two octaves up",
     "body index 2 -> 0.4 (tau 0.15 s), bell carrier 4 f0 with modulator 5.6 f0 (index 1.5, tau 0.3 s), natural decay",
     v_fmbell, 0, NATDEF, 0, 0, 0, -200, 0, {0.6}},
    {"Juno-60 style poly stab: saw + PWM pulse + sub, 24 dB low-pass with snappy filter envelope, Juno chorus II",
     "filter 220 Hz + 2.5 f0 + 2.5 kHz x env (decay 0.12 s), ADSR 4 ms/0.25/0.7/60 ms, chorus II (0.83 Hz, BBD-like 3.2 +- 1.8 ms)",
     v_juno, p_juno, NATDEF, 0, 0, 0, -200, 0, {0.12, 2500}},
    {"Supersaw pad through a trance gate (gate open on the glidy slots), noise layer, sidechain-ducked noise bed",
     "7 saws (+-11/22/35 cents), high-pass 100 Hz, low-pass 5.5 kHz, soft clip; a hard 20 ms / 130 ms / 50 ms gate; bed ducked 4 dB",
     v_supersaw, 0, MEAS, 0.02, 0.13, 0.05, 1, 4, 5, 99, 0, {1.0}},
    {"Reese bass: two saws 6.7 Hz apart, sine sub, resonant 24 dB low-pass 650 Hz, drive, noise layer, noise bed",
     "saws at f0 -+ 3.35 Hz, sub sine -6 dB, two SVF low-passes (Q 1.6 and 0.7), tanh drive 2",
     v_reese, 0, MEASDEF, 1, 5, 5, 99, 0, {3.35, 650}},
    {"Reese bass WITH portamento (legato glide 70 ms from the previous note), noise layer, no bed",
     "as 12, each note starts at the previous note's pitch and glides exponentially (tau 23 ms, 95 % in 70 ms); natural gate",
     v_reese, 0, NATDEF, 0, 0, 0, -10, 0.07, {3.35, 800}},
    {"Slide 808 (trap / K-pop): sine 808 with portamento between notes (90 ms) and distortion",
     "sine, glide from the previous note (95 % in 90 ms), +10 % attack dive, amplitude tau 0.35 s, asymmetric tanh drive 4, click; natural gate",
     v_808, 0, NATDEF, 0, 0, 0, -200, 0.09, {0.10, 4.0}},
    {"808 bass with saturation and a small pitch dive (about 9 Hz at the root), no slide",
     "as 14 without the slide, drive 3",
     v_808, 0, NATDEF, 0, 0, 0, -200, 0, {0.10, 3.0}},
    {"Choir 'ooh' (ROMpler vocal ensemble) with breath, gated by a sidechain, noise bed",
     "3 voices +-9 cents, glottal-like tilted saw, formants 300/870/2240 Hz, delayed 5.6 Hz vibrato, breath through the formants, air above 5 kHz; measured gate",
     v_choir, 0, MEAS, 0.03, 0.15, 0.07, 1, 4, 4, 99, 0, {0.15}},
    {"Vocoder chord stab (VP-330 / K-pop vocoder): octave + twelfth saw carrier through an 'ah' filterbank, sibilant noise, noise bed",
     "carrier saws 1, 2, 3 x f0; 16 bands 120 Hz-8 kHz (Q 6), vowel envelope 700/1220/2600 Hz; unvoiced noise above 2.5 kHz with an onset burst",
     v_vocoder, 0, MEAS, 0.015, 0.13, 0.08, 1, 4, 4, -200, 0, {1.0}},
    {"Talking filter ('yoi' formant sweep, talkbox-like) on a saw + octave saw, with portamento 40 ms",
     "two formant band-passes o (450/800 Hz) -> a (750/1250 Hz) -> o over 160 ms, low-pass body under 250 Hz; glide 40 ms; natural gate",
     v_talk, 0, NATDEF, 0, 0, 0, -200, 0.04, {0.16}},
    {"Synth brass stab with an octave layer (Oberheim / K-pop brass)",
     "two saws +-6 cents + a saw an octave up, +25 cent blip (20 ms), filter f0 x (1.5 + 14 env) attack 25 ms decay 0.12 s, ADSR 12 ms",
     v_brass, 0, NATDEF, 0, 0, 0, -200, 0, {0}},
    {"Granular chop of a sustained octave-and-fifth tone (grain cloud) with noise grains, sidechain-ducked noise bed",
     "250 grains/s, 35-60 ms Hann, +-15 cents, 30 % band-noise grains at 1-8 kHz; measured gate; bed ducked 4 dB",
     v_granular, 0, MEASDEF, 1, 4, 6, 99, 0, {250}},
    {"Low whistle / flute with breath noise (played at Alex's DAW octave, F#3: a flute cannot reach F#2)",
     "near-sine + weak 2nd/3rd, delayed 5.2 Hz vibrato, breath band-passed at 2 f0 plus a 4-8 kHz air band, stronger at the onset; natural gate",
     v_flute, 0, NATDEF, 0, 0, 0, -200, 0, {0.5}},
    {"Jersey club bed-squeak + stab hybrid",
     "a harmonic squeak chirp 16 -> 22 -> 18 x f0 in 120 ms through a 2 kHz formant, on a saw + octave stab low-passed at 1.8 kHz; natural gate",
     v_jersey, 0, NATDEF, 0, 0, 0, -200, 0, {0.6}},
    {"Wavetable synth (Serum type): bright vowel frame sweeping to an organ frame, 6.7 Hz position LFO, unison 3, noise bed",
     "frames sine / organ (k 1 2 3 4 6 8) / saw / vowel; position 2.8 -> 1 (tau 50 ms) +- 0.25 at 6.7 Hz; 3 voices +-10 cents; noise layer",
     v_wavetable, 0, MEAS, 0.02, 0.16, 0.06, 1, 4, 3, 99, 0, {2.8, 0.25}},
    {"Hoover (Alpha Juno 'What The'): detuned PWM saws + octave down, 2-semitone scoop into each note, heavy chorus",
     "4 PWM saws (0, +-25 cents, -1 octave), pitch from -2 st to 0 with tau 45 ms, low-pass 6 kHz, chorus 8 +- 3 ms at 0.5 Hz",
     v_hoover, p_hoover, NATDEF, 0, 0, 0, -200, 0, {2}},
    {"Power-chord synth stab (K-pop / EDM): root + fifth + octave, detuned saw pairs, 24 dB low-pass, measured swell, noise bed",
     "root, 1.5 f0 at -5 dB and 2 f0 at -6 dB, each two saws +-7 cents, low-pass at 6 f0 (+4 f0 for 50 ms); the real consensus has a 1.5 x root line (+6.6 dB contrast) that swells with the note",
     v_power, 0, MEASDEF, 1, 4, 4, 99, 0, {0.56, 6, 0.5}},
    {"Power-chord synth stab with portamento (60 ms legato glide), natural gate, no bed",
     "as 25, every note glides from the previous root (95 % in 60 ms); the gate is Alex's note length",
     v_power, 0, NATDEF, 0, 0, 0, -200, 0.06, {0.56, 6, 0.5}},
    {"FM hollow-brass / 'donk' (Gemini G1): sine carrier + modulators at 2:1 and 3:1, 6.5 Hz fine-pitch LFO, 12 dB low-pass 2.8 kHz, bright noise burst, short room, ghost-bus ducked bed",
     "indices 1.2 (2:1) and 0.7 (3:1) for 'depth 35 % / 20 %', LFO +-10 cents, filter env +3 kHz tau 30 ms, white burst -14 dB 5 ms/90 ms, Schroeder room 0.4 s 12 %; bed ducked by a note-keyed compressor (6 dB, 5 ms attack, 200 ms release)",
     v_g1fm, p_g1fm, MEASDEF, 1, 4, -6, -200, 0, {1.2, 0.7, 10, -14}},
    {"FM 1:2:3 at low index (Gemini G1 variant), no bed",
     "as 27 with indices 0.6 (2:1) and 0.35 (3:1), LFO +-8 cents, no bed",
     v_g1fm, p_g1fm, MEASDEF, 0, 0, 0, -200, 0, {0.6, 0.35, 8, -14}},
    {"Muted trombone / horn stab (Gemini G2): additive brass with octave/fifth emphasis, straight mute, vibrato 6.5 Hz, noise burst, chorus",
     "harmonics 1-12 (k 1 2 3 4 6 8 strong, 5 7 weak), brightness grows over 30 ms, mute peak 1.5 kHz, HP 85 Hz, LP 3.2 kHz 18 dB/oct, transient +50 % in 20 ms, chorus 6.5 Hz 30 % mix",
     v_g2brass, p_g2brass, MEASDEF, 0, 0, 0, -200, 0, {0}},
    {"Pulse-width stack (Gemini G3): pulse 28 % + square an octave up, ring-modulated noise, PWM and pitch LFO 6.5 Hz, 24 dB low-pass 2.2 kHz, noise bed",
     "pulse width 0.28 +- 10 %, square at 2 f0 -6 dB, noise x pulse at 0.15, +-6 cents, two SVF low-passes at 2.2 kHz",
     v_g3pulse, 0, MEASDEF, 1, 4, 4, -200, 0, {0.28, 0.1, 6, 0.15}},
    {"Pulse-width stack, width exactly 1/3 (no PWM), no bed",
     "as 30 with width 1/3 and no PWM: a 1/3 pulse has NO k = 3, 6, 9 (the octave square adds 2, 6, 10 back)",
     v_g3pulse, 0, MEASDEF, 0, 0, 0, -200, 0, {1.0 / 3, 0, 6, 0.15}},
    {"Pulse-width stack, width exactly 1/5 (no PWM), no bed",
     "as 30 with width 1/5 and no PWM: a 1/5 pulse has NO k = 5, 10 (keeps 7)",
     v_g3pulse, 0, MEASDEF, 0, 0, 0, -200, 0, {0.2, 0, 6, 0.15}},
    {"Two-layer control: the measured tone stack k = 1,2,3,4,6,8 (additive, as syn_gstack) + a separate bright noise burst, measured noise part, noise bed",
     "sines k 1 2 3 4 6 8 at 0/-3/-4/-5/-9/-11 dB, white burst (HP 300 Hz) -10 dB 5 ms/90 ms, the auto broadband part, bed ducked 4 dB",
     v_twolayer, 0, MEASDEF, 1, 4, 4, 99, 0, {-10}},
    {"Analog synth brass stab (Jupiter-8 / OB-X / Prophet 'Brass'): two detuned saws + octave saw, resonant filter swell, ensemble chorus, click, mild saturation, ghost-bus ducked bed",
     "2 saws +-8 cents per layer, 24 dB low-pass f0 x (3 + 9 env), Q 1.4, drive 1.5, root shelved -8 dB under the 280-740 Hz stack, click -12 dB, ensemble 40 %; bed ducked 3.5 dB by a note-keyed compressor (5 ms / 200 ms)",
     v_sbrass, p_sbrass, MEASDEF, 1, 4, -3.5, -200, 0, {2, 8, 3, 9, 1.4, 1.5, 0, -12, -8, 0, 0.4}},
    {"Orchestra hit / brass hit (stacked octave layers 1,2,4,8 + fifth layers 3,6), click, no bed",
     "6 layers of 2 saws +-6 cents, low-pass f0 x (4 + 12 env), Q 1.0, drive 2, root shelved -6 dB, click -10 dB; the measured gate",
     v_sbrass, p_sbrass, MEASDEF, 0, 0, 0, -200, 0, {2, 6, 4, 12, 1.0, 2, 0, -10, -6, 1, 0}},
    {"Distorted / saturated brass stab with noise breath (clipped horn blat), ghost-bus ducked bed",
     "2 saws +-10 cents + octave saw, low-pass f0 x (3 + 10 env), Q 1.8, drive 4 (anti-aliased tanh), breath noise at 1.8 kHz following the filter, root shelved -8 dB, click -14 dB; ghost-bus duck 4 dB",
     v_sbrass, p_sbrass, MEASDEF, 1, 4, -4, -200, 0, {2, 10, 3, 10, 1.8, 4, 0.25, -14, -8, 0, 0}},
    {"Future-bass detuned-saw brass stab with a noise click, ghost-bus ducked bed",
     "5 saws +-22 cents per layer + octave layer, low-pass f0 x (4 + 14 env), Q 1.2, drive 1.5, root shelved -10 dB, click -8 dB, ensemble 30 %; ghost-bus duck 3 dB",
     v_sbrass, p_sbrass, MEASDEF, 1, 4, -3, -200, 0, {5, 22, 4, 14, 1.2, 1.5, 0, -8, -10, 0, 0.3}},
    {"Muted brass section stab with saturation (mid-stack voiced), noise burst, ghost-bus ducked bed",
     "as 29 (additive muted brass) with a ghost-bus ducked bed (3.5 dB, 5 ms / 200 ms) and the measured broadband part",
     v_g2brass, p_g2brass, MEASDEF, 1, 4, -3.5, 99, 0, {0}},
    {"Vocal chop 'ah' (pitched sung syllable, source-filter), formants FIXED (700/1100/2600/3300 Hz), breath aspiration, noise bed",
     "glottal-tilted pulse train, vibrato 6.7 Hz +-12 cents + a few cents drift, 4 formant resonators, aspiration 2-8 kHz 5 ms/90 ms; measured swell; bed ducked 4 dB",
     v_vox, 0, MEASDEF, 1, 4, 4, -200, 0, {700, 1100, 2600, 3300, 0, 1.0, 0}},
    {"Vocal chop 'oh', formants FIXED (500/900/2400/3200 Hz), breath aspiration, noise bed",
     "as 39 with the closed 'oh' vowel",
     v_vox, 0, MEASDEF, 1, 4, 4, -200, 0, {500, 900, 2400, 3200, 0, 1.0, 0}},
    {"Vocal chop 'ah' PITCHED DOWN (formants scale with the pitch: sung at F#3 185 Hz, played an octave lower), breath, noise bed",
     "as 39 but every formant is multiplied by f0 / 185 Hz (about 0.5 on F#2: the dark, slowed-down sample sound)",
     v_vox, 0, MEASDEF, 1, 4, 4, -200, 0, {700, 1100, 2600, 3300, 185, 1.0, 0}},
    {"Vocal chop 'oh' PITCHED DOWN (formants scale with the pitch), breath, noise bed",
     "as 40 with the formants multiplied by f0 / 185 Hz",
     v_vox, 0, MEASDEF, 1, 4, 4, -200, 0, {500, 900, 2400, 3200, 185, 1.0, 0}},
    {"Vocal chop 'hup' (breath 'h' onset, closed 'u' vowel, cut off hard), fixed formants, no bed",
     "18 ms of aspiration before voicing, formants 350/800/2300/3000 Hz, stronger aspiration; a hard 15 ms / 120 ms / 25 ms gate (the 'p' closure)",
     v_vox, 0, MEAS, 0.015, 0.12, 0.025, 0, 0, 0, -200, 0, {350, 800, 2300, 3000, 0, 1.6, 0.018}},
    {"BASS STAB recipe 1 (glidy_fable): additive octave-and-fifth stack on F#1..C#2 + noise on the same gate",
     "sines f0 x 1,2,3,4,6,8,12,16 at 0/-14/-17/-17/-20/-22/-22/-27 dB, 20 ms attack, flat, 10 ms release; f0 partial delayed 20 ms with a 30 ms attack; pinked noise 1.2-13 kHz at -15 dB per octave re f0 (matched to the band table over the context), 1 ms attack, -5 dB across the note, 5 ms release",
     v_stab1, 0, NATDEF, 0, 0, 0, -200, 0, {1, 1, -15, 0, 13000}, 1},
    {"BASS STAB recipe 2 (glidy_fable): FM (carrier f0, modulators 2 f0 and 3 f0 at index 0.4) + sine 4 f0 + noise",
     "FM tone with the stab tone envelope, sine at 4 f0 -17 dB, the same noise as 44",
     v_stab2, 0, NATDEF, 0, 0, 0, -200, 0, {1, 1, -15, 0.4, 13000}, 1},
    {"BASS STAB recipe 3 (glidy_fable): sine f0 + 50 % pulse at 2 f0 low-passed 600 Hz (24 dB/oct) + sine 3 f0 + noise",
     "sine f0 (delayed f0 envelope), pulse fundamental -14 dB, sine 3 f0 -17 dB, the same noise as 44",
     v_stab3, 0, NATDEF, 0, 0, 0, -200, 0, {1, 1, -15, 0, 13000}, 1},
    {"BASS STAB recipe 1, TONE ONLY (for the over-context experiment)", "as 44 without the noise", v_stab1, 0, NATDEF, 0, 0, 0, -200, 0, {1, 0, -15, 0, 13000}, 1},
    {"BASS STAB recipe 1, NOISE ONLY on the same gates (for the over-context experiment)", "as 44 without the tone", v_stab1, 0, NATDEF, 0, 0, 0, -200, 0, {0, 1, -15, 0, 13000}, 1},
};
#define NCAND ((int)(sizeof CANDS / sizeof CANDS[0]))

// ---------------- rendering ----------------
static int g_pitch_off = 12;   // root = MIDI - this (12 for Alex's DAW file, 0 for the stab file)
static void load_notes(const char *path) {
    FILE *f = fopen(path, "r"); if (!f) { fprintf(stderr, "missing %s\n", path); exit(1); }
    char line[256]; Ev loop[32]; int nl = 0;
    while (fgets(line, sizeof line, f)) { char lane[32]; double s, l; int m; if (line[0] == '#') continue;
        if (sscanf(line, "%31s %lf %lf %d", lane, &s, &l, &m) == 4) loop[nl++] = (Ev){s, l, m}; }
    fclose(f);
    for (int k = 0; k < 2; k++) for (int i = 0; i < nl; i++) ev[nev++] = (Ev){loop[i].t + 6.0 * k, loop[i].len, loop[i].midi};
}
static double band_pow(const float *x, long n, double lo, double hi, int hold_only, const Cand *c) {
    Bq a = bq_hp(lo, 0.707), b = bq_hp(lo, 0.707), d = bq_lp(hi, 0.707), e = bq_lp(hi, 0.707); double s = 0; long cnt = 0;
    double h0 = 0.03, h1 = c->env == MEAS ? c->eh : 0.12;
    for (long i = 0; i < n; i++) { double y = bq(&e, bq(&d, bq(&b, bq(&a, x[i])))); double t = (double)i / SR; int in = !hold_only;
        if (hold_only) for (int k = 0; k < nev; k++) if (t >= ev[k].t + h0 && t < ev[k].t + h1) { in = 1; break; }
        if (in && t > 0.2) { s += y * y; cnt++; } }
    return s / (cnt ? cnt : 1);
}
static int read_table(const char *p, double *x, double *y, int cap) {   // "x y" lines, # comments
    FILE *f = fopen(p, "r"); if (!f) { fprintf(stderr, "missing %s\n", p); exit(1); }
    char line[256]; int n = 0; while (fgets(line, sizeof line, f)) if (line[0] != '#' && n < cap && sscanf(line, "%lf %lf", &x[n], &y[n]) == 2) n++;
    fclose(f); return n;
}
static void render(int ci, const char *outp) {
    const Cand *c = &CANDS[ci]; float *V = calloc(NS, sizeof *V), *N = calloc(NS, sizeof *N), *B = calloc(NS, sizeof *B);
    long tail = (long)(1.0 * SR);
    for (int k = 0; k < nev; k++) {
        double f0 = mtof(ev[k].midi - g_pitch_off), gate = c->env == MEAS ? c->eh + c->er : ev[k].len; g_t0 = ev[k].t; g_prevr = mtof(ev[(k + nev - 1) % nev].midi - g_pitch_off) / f0;
        long n = (long)(gate * SR) + tail; float *o = calloc(n, sizeof *o); c->voice(c, f0, gate, o, n);
        long s0 = (long)(ev[k].t * SR);
        for (long i = 0; i < n && s0 + i < NS; i++) { double t = (double)i / SR; V[s0 + i] += (float)(o[i] * (c->env == MEAS ? measenv(c, t) : 1)); }
        free(o);
    }
    if (c->post) c->post(c, V, NS);
    double vr = 0; for (long i = 0; i < NS; i++) vr += (double)V[i] * V[i]; vr = sqrt(vr / NS); if (vr <= 0) vr = 1;
    if (!c->stab) for (long i = 0; i < NS; i++) V[i] = (float)(V[i] * 0.1 / vr);   // the stab renders keep their raw level (the context experiment sets it)
    // per-note envelope sum (the noise layer follows the note)
    float *E = calloc(NS, sizeof *E);
    for (long i = 0; i < NS; i++) { double t = (double)i / SR, e = 0;
        for (int k = 0; k < nev; k++) { double u = t - ev[k].t; if (u < 0 || u > 1.0) continue; e += c->env == MEAS ? measenv(c, u) : gatenv(u, ev[k].len, 0.01, 0.03); }
        E[i] = (float)e; }
    if (c->nz >= NZ_AUTO) {   // auto noise layer = the glidy's measured broadband part: excess_spectrum.txt (800 Hz-10 kHz), density re the tone's root band as measured
        double ec[40], el[40]; int ne = read_table("excess_spectrum.txt", ec, el, 40); Bq fb[40]; for (int k = 0; k < ne; k++) fb[k] = bq_bp(ec[k], 4.32);
        for (long i = 0; i < NS; i++) { double w = white(), y = 0; for (int k = 0; k < ne; k++) y += db2a(el[k]) * bq(&fb[k], w); N[i] = (float)(y * E[i]); }
        double root_d = band_pow(V, NS, 85, 125, 1, c) / 22.9, n1k_d = band_pow(N, NS, 891, 1122, 1, c) / 231.0, ref1k = -8.57;
        double g = sqrt(root_d * pow(10, ref1k / 10) / n1k_d); for (long i = 0; i < NS; i++) V[i] += (float)(g * N[i]);
    } else if (c->nz > -100) {   // fixed noise layer: broadband 300 Hz - 12 kHz with the note's envelope, nz dB re the tone RMS
        Bq a = bq_hp(300, 0.707), b = bq_lp(12000, 0.707);
        for (long i = 0; i < NS; i++) V[i] += (float)(bq(&b, bq(&a, white())) * E[i] * 0.1 * db2a(c->nz) / 0.7);
    }
    if (c->bed) {   // the measured bed: white noise through 1/3-octave band-passes at the levels of bed_spectrum.txt (real consensus, 50 ms before the edge)
        double bc[40], bl[40]; int nb = read_table("bed_spectrum.txt", bc, bl, 40); Bq fb[40]; for (int k = 0; k < nb; k++) fb[k] = bq_bp(bc[k], 4.32);
        for (long i = 0; i < NS; i++) { double w = white(), y = 0; for (int k = 0; k < nb; k++) y += db2a(bl[k]) * bq(&fb[k], w); B[i] = (float)y; }
        double pv = band_pow(V, NS, 80, 3000, 1, c), pb = band_pow(B, NS, 80, 3000, 0, c), g = sqrt(pv / (pb * (pow(10, c->rise / 10) - 1)));
        for (long i = 0; i < NS; i++) B[i] = (float)(B[i] * g);
    }
    if (c->bed) {   // the bed, ducked after every note: duck dB at 220-240 ms, back by 380 ms
        double dd = 1 - db2a(-c->duck), fol = 0;
        for (long i = 0; i < NS; i++) { double t = (double)i / SR, du = 1;
            if (c->duck < 0) { double e = clampd(E[i], 0, 1); fol += (e > fol ? 1 - exp(-1.0 / (0.005 * SR)) : 1 - exp(-1.0 / (0.2 * SR))) * (e - fol); du = db2a(c->duck * fol); }
            if (c->duck > 0) for (int k = 0; k < nev; k++) { double u = t - ev[k].t, bump = 0;
                if (u > 0.15 && u < 0.22) bump = 0.5 - 0.5 * cos(M_PI * (u - 0.15) / 0.07); else if (u >= 0.22 && u <= 0.24) bump = 1; else if (u > 0.24 && u < 0.38) bump = 0.5 + 0.5 * cos(M_PI * (u - 0.24) / 0.14);
                du *= 1 - dd * bump; }
            V[i] += (float)(du * B[i]); }
    }
    free(E);
    if (!c->stab) { Bq hp = bq_hp(30, 0.707); double pk = 0; for (long i = 0; i < NS; i++) { V[i] = (float)bq(&hp, V[i]); if (fabs(V[i]) > pk) pk = fabs(V[i]); }
        for (long i = 0; i < NS; i++) V[i] = (float)(V[i] * 0.5 / pk); }
    FILE *f = fopen(outp, "wb"); fwrite(V, sizeof *V, NS, f); fclose(f);
    free(V); free(N); free(B);
}
int main(int argc, char **argv) {
    if (argc >= 2 && !strcmp(argv[1], "count")) { printf("%d\n", NCAND); return 0; }
    if (argc >= 2 && !strcmp(argv[1], "key")) {
        for (int i = 0; i < NCAND; i++) { const Cand *c = &CANDS[i];
            printf("%02d|%s|%s|env=%s", i + 1, c->family, c->how, c->env == MEAS ? "measured swell" : "natural (Alex's note lengths)");
            if (c->env == MEAS) printf(" attack %.0f ms, hold to %.0f ms, release %.0f ms", c->ea * 1e3, c->eh * 1e3, c->er * 1e3);
            printf("; bed=%s", c->bed ? "on" : "off"); if (c->bed && c->duck >= 0) printf(" (hold +%.0f dB over it in 80-3000 Hz, duck %.0f dB at 200-240 ms)", c->rise, c->duck);
            if (c->bed && c->duck < 0) printf(" (hold +%.0f dB over it in 80-3000 Hz, ghost-bus duck %.0f dB keyed by the note, 5 ms attack, 200 ms release)", c->rise, -c->duck);
            printf("; portamento=%s", c->glide > 0 ? "on" : "off"); if (c->glide > 0) printf(" (%.0f ms)", c->glide * 1e3);
            printf("; note noise layer=%s", c->nz >= NZ_AUTO ? "auto (the measured broadband part: excess_spectrum.txt 800 Hz-10 kHz, density re the tone root as measured)" : c->nz > -100 ? "on" : "off"); if (c->nz > -100 && !(c->nz >= NZ_AUTO)) printf(" (%.0f dB re tone, 300 Hz-12 kHz)", c->nz);
            printf("\n"); }
        return 0; }
    if (argc != 4 || strcmp(argv[1], "render")) { fprintf(stderr, "usage: glidycand render N out.f32 | key | count\n"); return 1; }
    int ci = atoi(argv[2]) - 1; if (ci < 0 || ci >= NCAND) { fprintf(stderr, "N 1..%d\n", NCAND); return 1; }
    if (CANDS[ci].stab) { g_pitch_off = 0; load_notes(STAB_FILE); } else load_notes(NOTE_FILE); render(ci, argv[3]); return 0;
}
