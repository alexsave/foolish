// sawstab.c: renders the saw-chord stab (syn_sawstab.h) on a hit list, in three variants over the same 808 root ("the same kick"):
//   S = saws only (+ root), N = saws + Gaussian noise (f^-1.8 colour, stabnoise.h) on the stab's gate, 4 dB under the saws in 4-10 kHz (THE fitted voice: it fills the
//   valleys between the chord lines as the original's do, sawstab/DISC_ITERATIONS.txt),
//   O = the earlier organ recipe for contrast: the additive partial stack k = 2..16 of the root (recipe 1) + the same noise, levelled to the saws' 140-750 Hz and 4-10 kHz.
// Levels: the root (35-110 Hz, onset +60..150 ms) sits 8 dB over the stab's 140-750 Hz (onset +20..150 ms), as measured on se_13.
// Hit lists: "se13": se13_hits.txt (start len root_Hz chord, from glidy_scan se13_notes.txt); "seoul": fable_loop.txt tiled twice with the chord rule below.
// Seoul 11 chords (until a transcription exists): F# roots = root + fifth + octave (no third); A = A major, A# = A# minor, B = B major, C# = C# major, G# = G# minor
// (triads in F# major); chord tones voiced from 100 to 900 Hz. Output: interleaved stereo float 48 kHz. Randomness: the one generator G seeded by SEED.
// build: clang -O2 -o sawstab sawstab.c ; run: ./sawstab se13 S|N|O T0 DUR out.f32 | ./sawstab seoul S|N|O out.f32 [tone|noise]
#include "../engine/dsp.h"
#define SEED 20261116ULL
static Rng G = {SEED};
#include "stabnoise.h"
#include "syn_sawstab.h"
typedef struct { double t, len, root; double notes[32], gdb[32]; int nn, has_db; } Hit;
static Hit H[128]; static int nh;
static void voicing(Hit *h, const int *pcs, int npc) {   // chord pitch classes (0 = C) voiced 100-900 Hz
    h->nn = 0;
    for (int m = 36; m <= 84 && h->nn < 16; m++) { int pc = m % 12; for (int k = 0; k < npc; k++) if (pcs[k] == pc) { double f = mtof(m); if (f >= 100 && f <= 900) h->notes[h->nn++] = f; } }
}
static void chord_by_name(Hit *h, const char *nm) {
    static const int Bmaj[3] = {11, 3, 6}, Csmaj[3] = {1, 5, 8}, Dsmin[3] = {3, 6, 10};
    if (!strcmp(nm, "Bmaj")) voicing(h, Bmaj, 3); else if (!strcmp(nm, "C#maj")) voicing(h, Csmaj, 3); else voicing(h, Dsmin, 3);
}
static void load_se13_chords(void) {   // se13_chords.txt: start gate root | midi:dB ...
    FILE *f = fopen("se13_chords.txt", "r"); if (!f) { fprintf(stderr, "missing se13_chords.txt\n"); exit(1); }
    char line[1024];
    while (fgets(line, sizeof line, f)) { if (line[0] == '#') continue; Hit *h = &H[nh]; char *bar = strchr(line, '|'); if (!bar || sscanf(line, "%lf %lf %lf", &h->t, &h->len, &h->root) != 3) continue;
        h->nn = 0; h->has_db = 1; char *s = bar + 1; int m, d, used;
        while (h->nn < 32 && sscanf(s, " %d:%d%n", &m, &d, &used) == 2) { h->notes[h->nn] = mtof(m); h->gdb[h->nn++] = d; s += used; }
        nh++; }
    fclose(f);
}
static void load_se13(void) {
    FILE *f = fopen("se13_hits.txt", "r"); if (!f) { fprintf(stderr, "missing se13_hits.txt\n"); exit(1); }
    char line[256], cn[16]; double t, l, r;
    while (fgets(line, sizeof line, f)) if (line[0] != '#' && sscanf(line, "%lf %lf %lf %15s", &t, &l, &r, cn) == 4) { Hit *h = &H[nh++]; h->t = t; h->len = l; h->root = r; chord_by_name(h, cn); }
    fclose(f);
}
// Seoul 11: the se_13 consensus voicing of a major chord (Fable: B2 -9, F#3 -6, B3 -6, D#4 -7, F#4 -3, B4 -2, F#5 0 dB), transposed to each root with the bottom
// tone at MIDI 44-55; minor chords take the minor third, F# roots take no third (root + fifth + octaves)
static const int VI[7] = {0, 7, 12, 16, 19, 24, 31}; static const double VDB[7] = {-9, -6, -6, -7, -3, -2, 0};
static void load_seoul(void) {
    load_notes();   // stabnoise.h: fable_loop.txt, two loops
    for (int k = 0; k < nev; k++) {
        Hit *h = &H[nh++]; h->t = ev[k].t; h->len = ev[k].len - 0.015; h->root = mtof(ev[k].midi); int pc = ev[k].midi % 12, base = 44 + ((pc - 8 + 12) % 12);
        int third = (pc == 9 || pc == 11 || pc == 1) ? 4 : (pc == 10 || pc == 8) ? 3 : -1;   // A, B, C# major; A#, G# minor; F# none
        h->nn = 0; h->has_db = 1;
        for (int i = 0; i < 7; i++) { int iv = VI[i]; if (iv == 16) { if (third < 0) continue; iv = 12 + third; } h->notes[h->nn] = mtof(base + iv); h->gdb[h->nn++] = VDB[i]; }
    }
}
// band power of the left channel inside the hits, onset + a..b s, [lo, hi) Hz (4th-order Butterworth pair)
static double hitband(const float *O, long n, double t0, double lo, double hi, double a, double b) {
    Bq h1 = bq_hp(lo, 0.7071), h2 = bq_hp(lo, 0.7071), l1 = bq_lp(hi, 0.7071), l2 = bq_lp(hi, 0.7071); double s = 0; long c = 0;
    for (long i = 0; i < n; i++) { double y = bq(&l2, bq(&l1, bq(&h2, bq(&h1, O[2 * i])))), t = t0 + (double)i / SR;
        for (int k = 0; k < nh; k++) if (t >= H[k].t + a && t < H[k].t + b) { s += y * y; c++; break; } }
    return s / (c ? c : 1);
}
static void room(float *O, long n, double rt, double mix) {   // Schroeder room on an interleaved stereo buffer (each channel; the channel combs differ by 23 samples)
    static const int cl[4] = {1557, 1617, 1491, 1422}, al[2] = {225, 556};
    for (int ch = 0; ch < 2; ch++) { float *w = calloc(n, sizeof *w);
        for (int c = 0; c < 4; c++) { int L = cl[c] + 23 * ch; double g = pow(10, -3.0 * L / SR / rt); float *buf = calloc(L, sizeof *buf); int k = 0; double lp = 0;
            for (long i = 0; i < n; i++) { double y = buf[k]; lp = 0.7 * y + 0.3 * lp; buf[k] = (float)(O[2 * i + ch] + g * lp); k = (k + 1) % L; w[i] += (float)(y * 0.25); } free(buf); }
        for (int a = 0; a < 2; a++) { float *buf = calloc(al[a], sizeof *buf); int k = 0;
            for (long i = 0; i < n; i++) { double b = buf[k], y = -0.5 * w[i] + b; buf[k] = (float)(w[i] + 0.5 * y); k = (k + 1) % al[a]; w[i] = (float)y; } free(buf); }
        for (long i = 0; i < n; i++) O[2 * i + ch] = (float)((1 - mix) * O[2 * i + ch] + mix * w[i]);
        free(w); }
}
static void add(float *dst, const float *src, long n2, double g) { for (long i = 0; i < n2; i++) dst[i] += (float)(g * src[i]); }
int main(int argc, char **argv) {
    if (argc == 4 && !strcmp(argv[1], "render")) { static char *a2[4]; a2[0] = argv[0]; a2[1] = "seoul"; a2[2] = atoi(argv[2]) == 2 ? "N" : atoi(argv[2]) == 3 ? "O" : "S"; a2[3] = argv[3]; argv = a2; }   // test_rng.sh interface: render K out.f32
    if (argc < 3) { fprintf(stderr, "usage: sawstab se13 S|N|O T0 DUR out.f32 | sawstab seoul S|N|O out.f32\n"); return 1; }
    double t0 = 0, dur = 12.6; const char *out; char var = argv[2][0];
    if (!strcmp(argv[1], "se13")) { if (argc != 6) return 1; t0 = atof(argv[3]); dur = atof(argv[4]); out = argv[5]; if (getenv("OLD_CHORDS")) load_se13(); else load_se13_chords(); }
    else { if (argc != 4) return 1; out = argv[3]; load_seoul(); }
    long n = (long)(dur * SR); float *S = calloc(2 * n, sizeof *S), *A = calloc(2 * n, sizeof *A), *Nz = calloc(2 * n, sizeof *Nz), *Og = calloc(2 * n, sizeof *Og);
    // the fitted parameters (sawstab/DISC_ITERATIONS.txt); the environment overrides exist for the discriminator tuning runs only
    #define TUNE(name, def) (getenv(name) ? atof(getenv(name)) : (def))
    SawStab p = {TUNE("DET", 18), TUNE("SPR", 1.0), TUNE("WC", 900), TUNE("WSD", 1.1), TUNE("SWELL_DB", 0), TUNE("SWELL_T", 0.06),
                 TUNE("SWEEP_HZ", 110), TUNE("SWEEP_TAU", 0.010), TUNE("ROOT_RISE", 0.035), TUNE("ROOT_DEC", 5), TUNE("ROOT_DRIVE", 0),
                 (int)TUNE("VOICES", 11), TUNE("DLAW", 1.6), TUNE("DRIFT", 4)};
    double room_mix = TUNE("ROOM_MIX", 0.25), room_rt = TUNE("ROOM_RT", 0.5);
    double shelf = getenv("SHELF") ? atof(getenv("SHELF")) : 6;   // static high shelf at 5 kHz on the stab (dB); the env overrides are for the tuning runs only
    long span = (long)(0.7 * SR); float *l = calloc(span, sizeof *l), *r = calloc(span, sizeof *r);
    Col cc = col_init(0), ca = col_init(0), cb = col_init(0); double tph[8] = {0};
    for (int k = 0; k < nh; k++) {
        Hit *h = &H[k]; long s0 = (long)((h->t - t0) * SR); if (s0 + span < 0 || s0 >= n) continue;
        memset(l, 0, span * sizeof *l); memset(r, 0, span * sizeof *r); sawstab_note(&p, h->notes, h->has_db ? h->gdb : NULL, h->nn, h->len, l, r, span);
        for (long i = 0; i < span; i++) if (s0 + i >= 0 && s0 + i < n) { S[2 * (s0 + i)] += l[i]; S[2 * (s0 + i) + 1] += r[i]; }
        memset(l, 0, span * sizeof *l); memset(r, 0, span * sizeof *r); root808_note(&p, h->root, h->len, l, r, span, 1.0);
        for (long i = 0; i < span; i++) if (s0 + i >= 0 && s0 + i < n) { A[2 * (s0 + i)] += l[i]; A[2 * (s0 + i) + 1] += r[i]; }
    }
    // noise (N, O) on the stab's envelope, and the organ partial stack (O), sample by sample over the timeline
    for (long i = 0; i < n; i++) {
        double t = t0 + (double)i / SR, e = 0, f0 = 0, u = -1, gate = 0;
        for (int k = 0; k < nh; k++) if (t >= H[k].t) { u = t - H[k].t; gate = H[k].len; f0 = H[k].root; }
        if (u >= 0) e = stab_env_p(&p, u, gate);
        double C = col(&cc, rgauss(&G)), Aa = col(&ca, rgauss(&G)), B = col(&cb, rgauss(&G));
        Nz[2 * i] = (float)(e * (sqrt(0.4) * C + sqrt(0.6) * Aa)); Nz[2 * i + 1] = (float)(e * (sqrt(0.4) * C + sqrt(0.6) * B));
        double o = 0; if (u >= 0 && e > 0) for (int k = 1; k < 8; k++) { tph[k] += TK[k] * f0 / SR; o += db2a(TL[k]) * sn(tph[k]); }
        Og[2 * i] = Og[2 * i + 1] = (float)(e * o);
    }
    double lshelf = getenv("LSHELF") ? atof(getenv("LSHELF")) : 0;   // static low shelf at 600 Hz on the stab (dB): the measured tone-to-noise balance
    { Bq a = bq_hshelf(5000, shelf), b = bq_hshelf(5000, shelf), c = bq_lshelf(600, lshelf), d = bq_lshelf(600, lshelf);
      for (long i = 0; i < n; i++) { S[2 * i] = (float)bq(&c, bq(&a, S[2 * i])); S[2 * i + 1] = (float)bq(&d, bq(&b, S[2 * i + 1])); } }
    if (room_mix > 0) room(S, n, room_rt, room_mix);
    double sTone = hitband(S, n, t0, 140, 750, 0.02, 0.15), sTop = hitband(S, n, t0, 4000, 10000, 0.02, 0.15);
    double gA = sqrt(sTone * db2a(8) * db2a(8) / hitband(A, n, t0, 35, 110, 0.06, 0.15));
    double ndb = TUNE("NOISE_DB", -4), gN = sqrt(sTop * db2a(ndb) * db2a(ndb) / hitband(Nz, n, t0, 4000, 10000, 0.02, 0.15));
    double gNo = sqrt(sTop / hitband(Nz, n, t0, 4000, 10000, 0.02, 0.15)), gO = sqrt(sTone / hitband(Og, n, t0, 140, 750, 0.02, 0.15));
    float *O = calloc(2 * n, sizeof *O); add(O, A, 2 * n, gA);
    if (var == 'S') add(O, S, 2 * n, 1);
    else if (var == 'N') { add(O, S, 2 * n, 1); add(O, Nz, 2 * n, gN); }
    else { add(O, Og, 2 * n, gO); add(O, Nz, 2 * n, gNo); }
    fprintf(stderr, "%s %c: %d hits, root gain %.2f, noise gain %.3f\n", argv[1], var, nh, gA, var == 'N' ? gN : gNo);
    FILE *f = fopen(out, "wb"); fwrite(O, sizeof *O, 2 * n, f); fclose(f);
    return 0;
}
