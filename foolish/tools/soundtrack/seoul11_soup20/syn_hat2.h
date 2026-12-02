// syn_hat2 (v20): syn_hat with band-limited (polyBLEP) squares, so nothing folds back between the partials; same parameters as syn_hat.
static void syn_hat2(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; double tau = n->p[0] > 0 ? n->p[0] : p[0]; NOTE_SPAN(n, tau * 7 + 0.005);
    static const double fr[6] = {205.3, 304.4, 369.6, 522.7, 540.0, 800.0};
    double ph[6] = {0}; for (int k = 0; k < 6; k++) ph[k] = r01(&rg);
    Bq b = bq_bp(p[4] > 0 ? p[4] : 10000, 1.2), h1 = bq_hp(p[3], 0.7), h2 = bq_hp(p[3], 0.7);
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR, m = 0;
        for (int k = 0; k < 6; k++) { double d = fr[k] * p[1] / SR; ph[k] += d; ph[k] -= floor(ph[k]); m += osc_sq(ph[k], d, 0.5); }
        double x = bq(&b, m / 6) * (1 - p[2]) + rn(&rg) * p[2];
        double env = (t < (p[6] > 0 ? p[6] : 0.0005) ? t / (p[6] > 0 ? p[6] : 0.0005) : 1) * exp(-t / tau);
        put(L, R, nf, s0 + i, bq(&h2, bq(&h1, x)) * env * n->vel * 1.6, 0);
    }
}
