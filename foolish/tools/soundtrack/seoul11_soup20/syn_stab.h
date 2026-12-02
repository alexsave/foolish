// syn_stab (v18): the Seoul 11 glidy = a bass stab: hard gate, flat, additive sines on octaves and fifths of f0 (x1,2,3,4,6,8,12,16 at 0,-14,-17,-17,-20,-22,-22,-27 dB),
// the f0 partial starts 20 ms later with a 30 ms attack, plus a white noise layer on the same gate (high-pass 1.2 kHz, low-pass 10 kHz, level falling 5 dB across the note).
// sp 0 noise level re the f0 partial (dB), 1 harmonic scale (dB added to all partials above f0), 2 tone attack s, 3 release s.
static void syn_stab(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; double f0 = mtof(n->pitch); static const int K[8] = {1, 2, 3, 4, 6, 8, 12, 16}; static const double LV[8] = {0, -14, -17, -17, -20, -22, -22, -27};
    double att = p[2] > 0 ? p[2] : 0.02, rel = p[3] > 0 ? p[3] : 0.01, nl = pow(10, p[0] / 20), hs = pow(10, p[1] / 20), tl = p[4] != 0 ? pow(10, p[4] / 20) : 1.0;
    NOTE_SPAN(n, n->dur + rel * 8 + 0.05);
    double ph[8], am[8]; for (int a = 0; a < 8; a++) { ph[a] = r01(&rg); am[a] = pow(10, LV[a] / 20) * (a ? hs : 1); }
    Bq h1 = bq_hp(700, 0.7), h2 = bq_hp(700, 0.7); double lpl = 0, lpr = 0, lc = 0, a1 = 1 - exp(-TAU * 1000.0 / SR), cc = sqrt(0.4), ca = sqrt(0.6);   // noise: gaussian-ish, one-pole low-pass at 1 kHz (about -6 dB/oct), L/R correlation 0.4
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR, v = 0;
        for (int a = 0; a < 8; a++) { double f = K[a] * f0; if (f > SR * 0.45) continue; ph[a] += f / SR; double e = a == 0 ? (t < 0.02 ? 0 : fmin(1, (t - 0.02) / 0.03)) : fmin(1, t / att); v += am[a] * e * fsin(ph[a]); }
        double nc = rn(&rg), na = rn(&rg), nb = rn(&rg); lc += a1 * (nc - lc); lpl += a1 * (na - lpl); lpr += a1 * (nb - lpr);
        double ng = nl * fmin(1.0, t / 0.002) * pow(10, -3.5 * fmin(t / 0.1, 1.0) / 20) * 6.0;
        double zl = bq(&h2, bq(&h1, cc * lc + ca * lpl)) * ng, zr = zl * 0; (void)zr; double zR = (cc * lc + ca * lpr) * ng; double z = zl;
        double env = t > n->dur ? exp(-(t - n->dur) / rel) : 1; double gL = (v * tl + z) * env * n->vel * 0.5, gR = (v * tl + zR) * env * n->vel * 0.5; put2(L, R, nf, s0 + i, gL, gR);
    }
}
