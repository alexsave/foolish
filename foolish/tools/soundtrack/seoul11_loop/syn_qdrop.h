// syn_saw_drop: a copy of the engine's syn_saw (synth.h) with a per-note pitch envelope; the engine core is not modified.
// per note: n->p[0] = start offset in semitones above the note pitch, n->p[1] = drop time constant in seconds (0 = no drop).
// sp: 0 voices, 1 detune cents, 2 cutoff base mult, 3 env amount mult, 4 env tau, 5 q, 6 amp decay tau (0 = hold), 7 release, 8 square mix, 9 attack (as syn_saw)
static void syn_saw_drop(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; int nv = p[0] > 0 ? (int)p[0] : 2; double f0 = mtof(n->pitch), rel = p[7] > 0 ? p[7] : 0.05;
    double dr = n->p[0], dtau = n->p[1];
    NOTE_SPAN(n, n->dur + rel * 7);
    double ph[8], cf[8], pn[8]; Svf a = {0}, b = {0};
    for (int k = 0; k < nv; k++) { ph[k] = r01(&rg); double c = nv > 1 ? p[1] * (2.0 * k / (nv - 1) - 1) : 0; cf[k] = pow(2, c / 1200); pn[k] = nv > 1 ? (2.0 * k / (nv - 1) - 1) * 0.7 : 0; }
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR, l = 0, r = 0;
        double fm = f0 * (dtau > 0 ? pow(2, dr * exp(-t / dtau) / 12) : 1);
        for (int k = 0; k < nv; k++) { double d = fm * cf[k] / SR; ph[k] += d; if (ph[k] >= 1) ph[k] -= 1; double s = osc_saw(ph[k], d) * (1 - p[8]) + p[8] * osc_sq(ph[k], d, 0.5);
            double ang = (pn[k] + 1) * M_PI / 4; l += s * cos(ang); r += s * sin(ang); }
        double fc = f0 * (p[2] + p[3] * exp(-t / p[4]));
        l = svf(&a, l, fc, p[5] > 0 ? p[5] : 0.8, 0, 0); r = svf(&b, r, fc, p[5] > 0 ? p[5] : 0.8, 0, 0);
        double att = p[9] > 0 ? p[9] : 0.002;
        double env = (t < att ? t / att : 1) * (p[6] > 0 ? exp(-t / p[6]) : 1) * (t > n->dur ? exp(-(t - n->dur) / rel) : 1);
        double g = env * n->vel * 0.4 / sqrt(nv);
        put2(L, R, nf, s0 + i, l * g, r * g);
    }
}

// syn_saw_glide (v13): the pew-pew voice. Like syn_saw_drop, but the pitch falls LINEARLY in semitones (the measured pew-pew contour), n->p[0] = start offset in semitones, n->p[1] = fall time in seconds,
// then holds the note pitch. sp as syn_saw (0 voices, 1 detune, 2 cutoff mult, 3 env amount, 4 env tau, 5 q, 6 amp decay tau, 7 release, 8 square mix, 9 attack).
static void syn_saw_glide(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; int nv = p[0] > 0 ? (int)p[0] : 1; double f0 = mtof(n->pitch), rel = p[7] > 0 ? p[7] : 0.03; double dr = n->p[0], ft = n->p[1] > 0 ? n->p[1] : 0.06;
    NOTE_SPAN(n, n->dur + rel * 7 + 0.05);
    double ph[8], cf[8]; Svf a = {0}, b = {0};
    for (int k = 0; k < nv; k++) { ph[k] = r01(&rg); double c = nv > 1 ? p[1 - 0] * 0 : 0; (void)c; cf[k] = nv > 1 ? pow(2, (p[8 + 0] * 0 + 0) / 1200) : 1; }
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR, l = 0;
        double fm = f0 * pow(2, dr * (t < ft ? 1 - t / ft : 0) / 12);
        for (int k = 0; k < nv; k++) { double d = fm * cf[k] / SR; ph[k] += d; if (ph[k] >= 1) ph[k] -= 1; l += osc_saw(ph[k], d); }
        double fc = f0 * (p[2] + p[3] * exp(-t / fmax(p[4], 1e-3)));
        l = svf(&a, l, fc, p[5] > 0 ? p[5] : 0.8, 0, 0);
        double att = p[9] > 0 ? p[9] : 0.002;
        double env = (t < att ? t / att : 1) * (p[6] > 0 ? exp(-t / p[6]) : 1) * (t > n->dur ? exp(-(t - n->dur) / rel) : 1);
        double g = env * n->vel * 0.4;
        put2(L, R, nf, s0 + i, l * g, l * g);
    }
}
