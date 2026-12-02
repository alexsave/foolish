// syn_m2ebass.h: a fingerstyle electric bass from physics (a new file; no sample, nothing fitted to the Lyria clip). Alex (2026-11-16):
// "in the original it sounds more like an ELECTRIC BASS ... try to use an actual electric bass sound". No electric-bass samples exist in
// /Users/alex/Dev/soundtrack-samples (only double-bass and contrabass pizzicato), so this is a plucked stiff string with loss, solved by
// the explicit finite-difference scheme of Bilbao (Numerical Sound Synthesis, ch. 7), read through a magnetic pickup.
// Real constants (34-inch 5-string, nickel roundwound 45-130, the usual published tensions), not fitted:
//   scale 0.864 m; open strings B0 E1 A1 D2 G2 at 32 / 40 / 42 / 41 / 40 lb (142 / 178 / 187 / 182 / 178 N); mass per length from
//   tension and open pitch (mu = T / (2 L f)^2); hex steel cores 0.38 x the outer gauge (.130 .100 .080 .065 .045 in), E = 2e11 Pa;
//   loss sigma0 0.86 /s (a 8 s T60 at the fundamental), sigma1 5e-4 m^2/s (the highs die in about 2 s);
//   fingers pluck 0.13 m from the bridge (the string pulled into a triangle, its apex rounded by a 15 mm fingertip; 1 mm of it in the vertical plane the pickup sees, at full velocity);
//   a split-coil pickup 0.15 m from the bridge, 5 mm pole aperture, the string 4 mm above the pole: the coil voltage is d/dt of the
//   flux, flux ~ 1 / ((h - y)^2 + w^2) (the pickup's nonlinearity: even harmonics grow with the swing), then the coil + cable resonance
//   (2nd-order low-pass 3 kHz, q 1.2). The note's end mutes the string (sigma0 rises to 40 /s over the release).
// String and fret per note: the lowest fret (0-12) of the five strings; the fretted length is 0.864 x 2^(-fret/12).
// sp 0 output gain, 1 pluck position m, 2 pickup position m, 3 pickup height m, 4 release s, 5 coil resonance Hz (0 = 3000), 6 its q,
//    7 brightness of the pluck (fingertip width m, 0 = 0.015), 8 debug (1 = output the raw displacement at the pickup),
//    9 fundamental T60 s (0 = 8 s; a long-sustain bass is 15-20 s), 10 (v3) the frequency-dependent loss sigma1 m^2/s (0 = 5e-4; older
//       roundwounds lose their highs faster: the "twang" is bright partials that die within 0.1-0.2 s),
//    11 (v3) finger/string noise: a short band-passed noise burst at each pluck (the nail scraping the wound string), level re the
//       note, 12 its decay tau s (0 = 0.03), 13 its centre Hz (0 = 2500). The Lyria bass stem's valleys between harmonics are 8-13 dB
//       fuller than our clean string's
//    14 (v4) tension modulation on (1): the string's tension grows with its total stretch (Kirchhoff-Carrier: T(t) = T + EA/(2L)
//       integral of u_x^2), EA from the steel core; a large pluck starts sharp and settles. 15 pluck depth m (0 = 0.001)   (defaults when 0: 1, 0.13, 0.15, 0.0025, 0.03, 3000, 1.2, 0.015)
#pragma once
#include "../engine/synth.h"
static void syn_m2ebass(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; const double SCALE = 0.864, YM = 2e11; double S1 = p[10] > 0 ? p[10] : 5e-4, S0 = p[9] > 0 ? 6.91 / p[9] : 0.86;
    static const double OPEN[5] = {23, 28, 33, 38, 43}, TEN[5] = {142, 178, 187, 182, 178}, GAUGE_IN[5] = {0.130, 0.100, 0.080, 0.065, 0.045};
    int st = 0, fret = 99; for (int s = 0; s < 5; s++) { int fr = (int)lround(n->pitch - OPEN[s]); if (fr >= 0 && fr <= 12 && fr < fret) { fret = fr; st = s; } }
    if (fret == 99) { st = 0; fret = (int)fmax(0, lround(n->pitch - OPEN[0])); }
    double f_open = mtof(OPEN[st]), T = TEN[st], mu = T / pow(2 * SCALE * f_open, 2), Lf = SCALE * pow(2, -fret / 12.0) * pow(2, -(n->pitch - OPEN[st] - fret) / 12.0);
    double dcore = 0.38 * GAUGE_IN[st] * 0.0254, I = M_PI * pow(dcore, 4) / 64, kap = sqrt(YM * I / mu), c = sqrt(T / mu), k = 1.0 / SR;
    double cm = c * (p[14] > 0 ? 1.06 : 1);   // grid margin for the tension-modulated wave speed
    double hmin = sqrt((cm * cm * k * k + 4 * S1 * k + sqrt(pow(cm * cm * k * k + 4 * S1 * k, 2) + 16 * kap * kap * k * k)) / 2);
    int N = (int)floor(Lf / hmin); if (N > 600) N = 600; if (N < 8) N = 8; double h = Lf / N;
    double EA = YM * M_PI * dcore * dcore / 4, tmk = p[14] > 0 ? EA / (2 * Lf * T) : 0;   // dT/T per unit integral of u_x^2
    double lam2 = c * c * k * k / (h * h), mu2 = kap * kap * k * k / (h * h * h * h), s1 = 2 * S1 * k / (h * h);
    double rel = p[4] > 0 ? p[4] : 0.03, xpl = p[1] > 0 ? p[1] : 0.13, xpk = p[2] > 0 ? p[2] : 0.15, hp = p[3] > 0 ? p[3] : 0.004, fw = p[7] > 0 ? p[7] : 0.015;
    NOTE_SPAN(n, n->dur + rel * 6 + 0.02);
    double *u0 = calloc(N + 3, sizeof(double)), *u1 = calloc(N + 3, sizeof(double)), *u2 = calloc(N + 3, sizeof(double));
    // positions measured from the bridge end (index 0); a fretted note shortens the string from the nut side, the bridge stays put
    // a pluck: the finger pulls the whole string into a triangle with its apex at the pluck point and lets go (zero velocity);
    // the fingertip rounds the apex (a moving average over its width)
    { double *tri = calloc(N + 1, sizeof(double)); for (int i = 0; i <= N; i++) { double x = i * h; tri[i] = (p[15] > 0 ? p[15] : 0.001) * n->vel * (x < xpl ? x / xpl : (Lf - x) / (Lf - xpl)); }
      int m = (int)fmax(0, lround(fw / h / 2));
      for (int i = 1; i < N; i++) { double a = 0; int c = 0; for (int j = i - m; j <= i + m; j++) if (j >= 0 && j <= N) { a += tri[j]; c++; } a /= c; u1[i + 1] = a; u0[i + 1] = a; }
      free(tri); }
    int ip = (int)fmin(N - 1, fmax(1, lround(xpk / h))), iw = (int)fmax(0, lround(0.0025 / h));
    Bq scr = bq_bp(p[13] > 0 ? p[13] : 2500, 0.7); double sct = p[12] > 0 ? p[12] : 0.03;
    Bq coil = bq_lp(p[5] > 0 ? p[5] : 3000, p[6] > 0 ? p[6] : 1.2); double prevflux = 0, w2 = 0.0025 * 0.0025, dc = 0;
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR, sg = S0 + (t > n->dur ? 40 * fmin(1, (t - n->dur) / rel) : 0);
        // ghost points for simply supported ends: u[-1] = -u[1], u[N+1] = -u[N-1] (arrays are offset by one)
        u1[0] = -u1[2]; u1[N + 2] = -u1[N]; u0[0] = -u0[2]; u0[N + 2] = -u0[N];
        double lt = lam2;
        if (tmk > 0) { double I2 = 0; for (int j = 1; j <= N; j++) { double d = u1[j + 1] - u1[j]; I2 += d * d / h; } lt = lam2 * fmin(1 + tmk * I2, 1.1); }
        for (int j = 2; j <= N; j++) {
            double dxx = u1[j + 1] - 2 * u1[j] + u1[j - 1], dxx0 = u0[j + 1] - 2 * u0[j] + u0[j - 1];
            double d4 = u1[j + 2] - 4 * u1[j + 1] + 6 * u1[j] - 4 * u1[j - 1] + u1[j - 2];
            u2[j] = (2 * u1[j] - (1 - sg * k) * u0[j] + lt * dxx - mu2 * d4 + s1 * (dxx - dxx0)) / (1 + sg * k);
        }
        u2[1] = 0; u2[N + 1] = 0;
        double y = 0; int cnt = 0; for (int j = ip - iw; j <= ip + iw; j++) if (j >= 1 && j < N) { y += u2[j + 1]; cnt++; } y /= cnt > 0 ? cnt : 1;
        double flux = 1 / ((hp - y) * (hp - y) + w2), v = (flux - prevflux) * SR; prevflux = flux;
        if (i == 0) v = 0;
        if (p[8] == 1) v = y * 1e4;   // debug: the raw displacement at the pickup
        // the scrape goes through the pickup's coil and tone like the string (it12 had it after them: +10 dB at 16 kHz)
        if (p[11] > 0 && t < sct * 8) v += p[11] / 2e-7 * n->vel * bq(&scr, rn(&rg)) * exp(-t / sct);   // p11 in output units (a note peaks near 1)
        dc += (v - dc) * 0.0005; v = bq(&coil, v - dc);
        double *tmp = u0; u0 = u1; u1 = u2; u2 = tmp;
        put(L, R, nf, s0 + i, v * 2e-7 * (p[0] > 0 ? p[0] : 1), 0);
    }
    free(u0); free(u1); free(u2);
}
