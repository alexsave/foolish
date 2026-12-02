// syn_gstack (v17): the glidy tone, an octave-and-fifth stack on the root: sines at k x f0 for k = 1, 2, 3, 4, 6, 8 (k = 5 weak, 7/11/13 absent in the original),
// each as a pair of voices 6.7 Hz apart (sidebands about 6.7 Hz from every root peak in the original). sp 0-5 level of k = 1,2,3,4,6,8 in dB, 6 pair spacing Hz, 7 attack s, 8 release s.
static void syn_gstack(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; double f0 = mtof(n->pitch); static const int K[6] = {1, 2, 3, 4, 6, 8}; double att = p[7] > 0 ? p[7] : 0.02, rel = p[8] > 0 ? p[8] : 0.06, dt = p[6];
    NOTE_SPAN(n, n->dur + rel * 7 + att);
    double ph[12], am[6]; for (int a = 0; a < 6; a++) { am[a] = pow(10, p[a] / 20); ph[2 * a] = r01(&rg); ph[2 * a + 1] = r01(&rg); }
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR, v = 0;
        for (int a = 0; a < 6; a++) { double f = K[a] * f0; if (f > SR * 0.45) continue; ph[2 * a] += (f - dt / 2) / SR; ph[2 * a + 1] += (f + dt / 2) / SR; v += am[a] * 0.5 * (fsin(ph[2 * a]) + fsin(ph[2 * a + 1])); }
        double env = (t < att ? t / att : 1) * (t > n->dur ? exp(-(t - n->dur) / rel) : 1);
        double g = v * env * n->vel * 0.25; put2(L, R, nf, s0 + i, g, g);
    }
}
