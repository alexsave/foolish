// stabnoise.h: the bass stab's shared pieces (glidy_fable analysis, 2026-11-16), used by noisekinds.c and stabfused.c:
// the notes (fable_loop.txt, two 6 s loops), the recipe-1 tone stack, and the measured noise colour (Gaussian, f^-1.8, high-pass 700 Hz 12 dB/oct).
// Include after ../engine/dsp.h; the including file owns the one generator G.
#pragma once
#define STAB_FILE "fable_loop.txt"
typedef struct { double t, len; int midi; } Ev;
static Ev ev[64]; static int nev;
static void load_notes(void) {
    FILE *f = fopen(STAB_FILE, "r"); if (!f) { fprintf(stderr, "missing %s\n", STAB_FILE); exit(1); }
    char line[256]; Ev loop[32]; int nl = 0;
    while (fgets(line, sizeof line, f)) { char lane[32]; double s, l; int m; if (line[0] == '#') continue;
        if (sscanf(line, "%31s %lf %lf %d", lane, &s, &l, &m) == 4) loop[nl++] = (Ev){s, l, m}; }
    fclose(f);
    for (int k = 0; k < 2; k++) for (int i = 0; i < nl; i++) ev[nev++] = (Ev){loop[i].t + 6.0 * k, loop[i].len, loop[i].midi};
}
static inline double sn(double ph) { return sin(TAU * ph); }
static inline double frac(double x) { return x - floor(x); }
// the recipe-1 tone: sines at f0 x 1,2,3,4,6,8,12,16 at 0/-14/-17/-17/-20/-22/-22/-27 dB
static const double TK[8] = {1, 2, 3, 4, 6, 8, 12, 16}, TL[8] = {0, -14, -17, -17, -20, -22, -22, -27};
// the measured noise colour: 1st-order pole/zero sections one octave apart (pole fp, zero at 2^0.9 fp: -5.4 dB/oct, density f^-1.8), then high-pass 700 Hz 12 dB/oct
typedef struct { double b0, b1, a1, x1, y1; } P1;
static P1 p1_pz(double fz, double fp) {   // bilinear (1 + s/wz)/(1 + s/wp), prewarped
    double K = 1 / tan(M_PI / SR), wz = tan(M_PI * fz / SR) * K, wp = tan(M_PI * fp / SR) * K, cz = K / wz, cp = K / wp;
    double a0 = 1 + cp; P1 f = {(1 + cz) / a0, (1 - cz) / a0, (1 - cp) / a0, 0, 0}; return f;
}
static inline double p1(P1 *f, double x) { double y = f->b0 * x + f->b1 * f->x1 - f->a1 * f->y1; f->x1 = x; f->y1 = y; return y; }
#define NSEC 8
typedef struct { P1 s[NSEC]; Bq hp1; int white; } Col;
static Col col_init(int white) { Col c; c.white = white; for (int k = 0; k < NSEC; k++) { double fp = 150 * pow(2, k); c.s[k] = p1_pz(fp * pow(2, 0.9), fp); } c.hp1 = bq_hp(700, 0.70710678); return c; }
static double col(Col *c, double x) { if (!c->white) for (int k = 0; k < NSEC; k++) x = p1(&c->s[k], x); return bq(&c->hp1, x); }
