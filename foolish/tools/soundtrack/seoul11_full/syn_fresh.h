// syn_fresh.h: voices ported from the fresh-eyes agents' recipes (parameters only; no audio from them).
// All randomness is the engine's per-note seeded Rng (one generator type, seeds derived from the note), so the same notes give the same render.
#pragma once
#define GRID_OFF 0.064   // bar 0 of the song (agent two's grid origin), seconds
// ---- beat-locked pump curve (dB per 1/24 beat), agent two's measured shape, used 1.25 x deeper; written for the chord layer
static const double PUMP_DB[24] = {-12.5, -13.8, -12.5, -10.0, -8.8, -7.5, -6.2, -5.0, -3.8, -3.8, -3.8, -3.8, -2.5, -1.2, 0, 0, 0, 0, -1.2, -2.5, -3.8, -5.0, -6.2, -7.5};
static inline double pump_gain(double t_abs, double depth) {
    double beat = 0.375, ph = fmod(t_abs - GRID_OFF, beat); if (ph < 0) ph += beat; ph = ph / beat * 24; int i = (int)ph; double f = ph - i;
    double a = PUMP_DB[i % 24], b = PUMP_DB[(i + 1) % 24]; return pow(10, (a + (b - a) * f) * depth / 20);
}
// ---- syn_chordsaw: 7-voice supersaw (detune -20 -13 -6 0 +5.5 +12 +19 cents, pans -.9 .6 -.4 0 .4 -.6 .9, centre weight 0.6, random phase per note), mild tanh, 4 ms attack, sustain 0.85.
// sp 0 drive, 1 attack s, 2 sustain, 3 default release s, 4 centre weight, 5 pump depth scale (1 = the curve as listed), 6 decay s to sustain, 7 octave layers level (0 = off; adds f/2 and 2f), 8 detune scale
// per note: p[0] pump flag (1 = pumped), p[1] release override s (0 = sp3), p[2] scoop start offset in semitones (falls... rises into the note over 40 ms)
static void syn_chordsaw(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; static const double CT[7] = {-20, -13, -6, 0, 5.5, 12, 19}, PN[7] = {-0.9, 0.6, -0.4, 0, 0.4, -0.6, 0.9};
    double f0 = mtof(n->pitch), att = p[1] > 0 ? p[1] : 0.004, sus = p[2] > 0 ? p[2] : 0.85, rel = n->p[1] > 0 ? n->p[1] : (p[3] > 0 ? p[3] : 0.05), cw = p[4] > 0 ? p[4] : 0.6, dec = p[6] > 0 ? p[6] : 0.3, drive = p[0] > 0 ? p[0] : 1.5, oct = p[7], ds = p[8] > 0 ? p[8] : 1.0;
    NOTE_SPAN(n, n->dur + rel * 6 + 0.05);
    int nl = oct > 0 ? 3 : 1; double ph[3][7], gl[7], gr[7]; for (int a = 0; a < nl; a++) for (int k = 0; k < 7; k++) ph[a][k] = r01(&rg);
    for (int k = 0; k < 7; k++) { double ang = (PN[k] + 1) * M_PI / 4, w = (k == 3 ? cw : 1.0); gl[k] = cos(ang) * w * 1.414; gr[k] = sin(ang) * w * 1.414; }
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR, l = 0, r = 0, sc = n->p[2] != 0 ? pow(2, n->p[2] * exp(-t / 0.015) / 12) : 1.0;
        for (int a = 0; a < nl; a++) { double m = a == 0 ? 1.0 : (a == 1 ? 0.5 : 2.0), lv = a == 0 ? 1.0 : oct;
            for (int k = 0; k < 7; k++) { double d = f0 * m * sc * pow(2, CT[k] * ds / 1200) / SR; ph[a][k] += d; if (ph[a][k] >= 1) ph[a][k] -= 1; double s = osc_saw(ph[a][k], d) * lv; l += s * gl[k]; r += s * gr[k]; } }
        l = tanh(drive * l / 7.0 * 2.2) ; r = tanh(drive * r / 7.0 * 2.2);
        double env = (t < att ? t / att : 1) * (t < att + dec ? 1 - (1 - sus) * ((t - att) > 0 ? (t - att) / dec : 0) : sus) * (t > n->dur ? exp(-(t - n->dur) / rel) : 1);
        double g = env * n->vel * (n->p[0] > 0.5 ? pump_gain(n->t + t, p[5] > 0 ? p[5] : 1.0) : 1.0) * 0.5;
        put2(L, R, nf, s0 + i, l * g, r * g);
    }
}
// ---- syn_kick2 (agent one): f(t) = sp0 + sp1 e^(-t/sp2) + sp3 e^(-t/sp4), a short high-passed click (sp5 level, 6 ms), tanh drive sp6, length sp7 s, flat then faded (amp tau sp8, 0 = linear fade)
static void syn_kick2(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; double dur = p[7] > 0 ? p[7] : 0.3; NOTE_SPAN(n, dur + 0.02); double ph = 0; Bq hp = bq_hp(2500, 0.7);
    for (long i = 0; i < len; i++) { double t = (double)i / SR; double f = p[0] + p[1] * exp(-t / p[2]) + p[3] * exp(-t / (p[4] > 0 ? p[4] : 1)); ph += f / SR;
        double env = (t < 0.0015 ? t / 0.0015 : 1) * (p[8] > 0 ? exp(-t / p[8]) : fmax(0, 1 - pow(t / dur, 2.5)));
        double v = fsin(ph) * env; if (p[6] > 0) v = tanh(p[6] * v) / tanh(p[6]); if (p[5] > 0) v += p[5] * bq(&hp, rn(&rg)) * exp(-t / 0.002);
        put(L, R, nf, s0 + i, v * n->vel, 0); }
}
// ---- syn_bass2 (agent two): sine sub + band-limited saw through a low-pass falling 2 kHz -> 220 Hz in 50 ms, soft clipped. sp 0 mid-section decay tau (0 = gate), 1 saw level, 2 cutoff base, 3 cutoff env, 4 env tau
// per note: p[0] pump flag, p[1] glide-from midi (0 none, 25 ms glide)
static void syn_bass2(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; double f0 = mtof(n->pitch), fg = n->p[1] > 0 ? mtof(n->p[1]) : f0; NOTE_SPAN(n, n->dur + 0.2); double ph = 0, sp = r01(&rg); Svf a = {0};
    double ct = p[2] > 0 ? p[2] : 220, ce = p[3] > 0 ? p[3] : 1800, et = p[4] > 0 ? p[4] : 0.05, gs = p[5], gt = p[6] > 0 ? p[6] : 0.012;   // sp5 glide start in semitones above the note (0 = off), sp6 its fall time constant
    for (long i = 0; i < len; i++) { double t = (double)i / SR, f = (f0 + (fg - f0) * exp(-t / 0.025)) * (gs != 0 ? pow(2, gs * exp(-t / gt) / 12) : 1.0); ph += f / SR; sp += f / SR; if (sp >= 1) sp -= 1;
        double fc = (p[0] > 0 ? 650 : ct + ce * exp(-t / et)), x = fsin(ph) + p[1] * svf(&a, osc_saw(sp, f / SR), fc, 0.2, 0, 0); x = tanh(1.2 * x);
        double env = (t < 0.006 ? t / 0.006 : 1) * (p[0] > 0 ? exp(-t / p[0]) : 1) * (t > n->dur ? exp(-(t - n->dur) / 0.015) : 1);
        double g = env * n->vel * (n->p[0] > 0.5 ? pump_gain(n->t + t, 1.0) : 1.0) * 0.6; put(L, R, nf, s0 + i, x * g, 0); }
}
// ---- syn_snare2 (agent two/one): noise band-passed at sp0 Hz plus a 185 Hz body, decay sp1 s
static void syn_snare2(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; double tau = p[1] > 0 ? p[1] : 0.11; NOTE_SPAN(n, tau * 7); Bq b = bq_bp(p[0] > 0 ? p[0] : 1800, 0.8); double ph = 0;
    for (long i = 0; i < len; i++) { double t = (double)i / SR; ph += (185 + 60 * exp(-t / 0.02)) / SR; double x = bq(&b, rn(&rg)) * 1.5 + 0.5 * fsin(ph) * exp(-t / 0.05); put(L, R, nf, s0 + i, x * exp(-t / tau) * n->vel * 0.8, 0); }
}
// ---- syn_nriser: white noise through a low-pass opening exponentially sp0 -> sp1 Hz over the note, level (t/dur)^sp2 (agent one's noise riser: 600 -> 24 kHz, t^2). Also serves as the reverse noise swell.
static void syn_nriser(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; NOTE_SPAN(n, n->dur + 0.05); Svf a = {0}, b = {0}; double pw = p[2] > 0 ? p[2] : 2;
    for (long i = 0; i < len; i++) { double t = (double)i / SR, x = fmin(t / n->dur, 1); double fc = fmin(p[0] * pow(p[1] / p[0], x), SR * 0.45); double w = rn(&rg);
        double v = svf(&b, svf(&a, w, fc, 0.7, 0, 0), fc, 0.7, 0, 0); double env = pow(x, pw) * (t > n->dur ? exp(-(t - n->dur) / 0.02) : 1); put(L, R, nf, s0 + i, v * env * n->vel, rr(&rg, -0.3, 0.3)); }
}
// ---- syn_triser: two saws 1 percent apart gliding exponentially from pitch to p[0] semitones... n->p[0] = end Hz; start Hz = pitch as Hz via mtof
static void syn_triser(Track *tr, const Note *n, float *L, float *R, long nf) {
    double f0 = mtof(n->pitch), f1 = n->p[0] > 0 ? n->p[0] : f0; NOTE_SPAN(n, n->dur + 0.05); double p1 = r01(&rg), p2 = r01(&rg);
    for (long i = 0; i < len; i++) { double t = (double)i / SR, x = fmin(t / n->dur, 1), f = f0 * pow(f1 / f0, x); double d1 = f / SR, d2 = f * 1.01 / SR; p1 += d1; p2 += d2; if (p1 >= 1) p1 -= 1; if (p2 >= 1) p2 -= 1;
        double v = 0.5 * (osc_saw(p1, d1) + osc_saw(p2, d2)); double env = (0.2 + 0.8 * x) * (t > n->dur ? exp(-(t - n->dur) / 0.03) : 1); put(L, R, nf, s0 + i, v * env * n->vel * 0.4, 0); }
}

// ---- syn_chordsaw2: the chord layer EXACTLY as agent two built it, so that the same notes give the same sound.
// supersaw = sum over 7 voices of equal-power pan(saw * (0.6 centre | 1) ) / 7; x = tanh(1.5 x) / tanh(1); envelope: attack 4 ms, exponential decay (tau 0.3 s) to sustain 0.85, linear release (0.05 s; per-note p[1] override) after the note length;
// then the bus chain per note (linear, so per-note equals on the bus): TPT state-variable low-pass (res 0.15, cutoff by section), high-pass (res 0, 380 Hz drops / 60 Hz elsewhere), + 0.8 x band-pass (1 kHz, res 0.3), + 1.0 x high-pass 2 kHz (res 0); then the pump gain.
// sp 0 pump depth (1.25 = agent two's depth), 1 output scale (agent two's stem = 0.275), 2 low-pass cutoff default Hz. per note: p[0] = 1 beat pump, 2 kick duck (0.15 + 0.85 duck), p[1] release, p[2] low-pass cutoff override (0 = sp2), p[3] high-pass cutoff (0 = 380)
static double g_kick_t[2048]; static int g_kick_n;
static double kick_duck_gain(double t) {
    double m = 1.0; for (int i = 0; i < g_kick_n; i++) { double d = t - g_kick_t[i] + 0.004; if (d < -1) break; if (d >= 0 && d < 0.21) { double x = pow(d / 0.21, 1.8); if (x < m) m = x; } else if (d < 0 && d > -0.0) {} }
    return 0.15 + 0.85 * m;
}
typedef struct { double ic1, ic2; } Tpt;
static inline double tpt(Tpt *s, double x, double fc, double res, int mode) {
    if (fc > SR * 0.45) fc = SR * 0.45; if (fc < 10) fc = 10; double k = 2 - 2 * res, g = tan(M_PI * fc / SR), a1 = 1 / (1 + g * (g + k)), a2 = g * a1, a3 = g * a2;
    double v3 = x - s->ic2, v1 = a1 * s->ic1 + a2 * v3, v2 = s->ic2 + a2 * s->ic1 + a3 * v3; s->ic1 = 2 * v1 - s->ic1; s->ic2 = 2 * v2 - s->ic2; return mode == 0 ? v2 : mode == 1 ? v1 : x - k * v1 - v2;
}
static void syn_chordsaw2(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; static const double DT[7] = {-0.20, -0.13, -0.06, 0.0, 0.055, 0.12, 0.19}, PN[7] = {-0.9, 0.6, -0.4, 0.0, 0.4, -0.6, 0.9};
    double f0 = mtof(n->pitch), rel = n->p[1] > 0 ? n->p[1] : 0.05, lpc = n->p[2] > 0 ? n->p[2] : (p[2] > 0 ? p[2] : 16000), hpc = p[3] > 0 ? p[3] : 380, depth = p[0] > 0 ? p[0] : 1.25, scale = p[1] > 0 ? p[1] : 0.275;
    NOTE_SPAN(n, n->dur + 0.25 + 0.1);
    double ph[7], gl[7], gr[7]; for (int k = 0; k < 7; k++) { ph[k] = r01(&rg); double a = (PN[k] + 1) * M_PI / 4, w = (k == 3 ? 0.6 : 1.0); gl[k] = cos(a) * w; gr[k] = sin(a) * w; }
    Tpt lpl = {0, 0}, lpr = {0, 0}, hpl = {0, 0}, hpr = {0, 0}, bpl = {0, 0}, bpr = {0, 0}, shl = {0, 0}, shr = {0, 0};
    double nlen = n->dur + 0.25;
    for (long i = 0; i < len; i++) {
        double t = (double)i / SR, l = 0, r = 0; if (t > nlen) break;
        for (int k = 0; k < 7; k++) { double d = f0 * pow(2, DT[k] / 12) / SR; ph[k] += d; if (ph[k] >= 1) ph[k] -= 1; double s = osc_saw(ph[k], d); l += s * gl[k]; r += s * gr[k]; }
        l = tanh(1.5 * l / 7) / tanh(1.0); r = tanh(1.5 * r / 7) / tanh(1.0);
        double env = (t < 0.004 ? t / 0.004 : 0.85 + 0.15 * exp(-(t - 0.004) / 0.3)) * (t > n->dur ? fmax(0, 1 - (t - n->dur) / rel) : 1);
        l *= env * n->vel; r *= env * n->vel;
        l = tpt(&lpl, l, lpc, 0.15, 0); r = tpt(&lpr, r, lpc, 0.15, 0); l = tpt(&hpl, l, hpc, 0.0, 2); r = tpt(&hpr, r, hpc, 0.0, 2);
        l = l + 0.8 * tpt(&bpl, l, 1000, 0.3, 1); r = r + 0.8 * tpt(&bpr, r, 1000, 0.3, 1);
        l = l + tpt(&shl, l, 2000, 0.0, 2); r = r + tpt(&shr, r, 2000, 0.0, 2);
        double pg = n->p[0] > 1.5 ? kick_duck_gain(n->t + t) : (n->p[0] > 0.5 ? pump_gain(n->t + t, depth / 1.25 * 1.0) : 1.0);
        put2(L, R, nf, s0 + i, l * pg * scale, r * pg * scale);
    }
}
// ---- syn_padbass (agent two's breakdown pad bass): sine + 0.3 x low-passed (400 Hz) saw on the chord roots, adsr(0.02, 0.5, 0.8, 0.2); scale 0.5 on a mono-to-stereo bus, then the chord stem scale (sp0, default 0.275)
static void syn_padbass(Track *tr, const Note *n, float *L, float *R, long nf) {
    double *p = tr->sp; double f0 = mtof(n->pitch), sc = (p[0] > 0 ? p[0] : 0.275) * 0.5; NOTE_SPAN(n, n->dur + 0.35); double ph = 0, sp = r01(&rg); Tpt a = {0, 0};
    for (long i = 0; i < len; i++) { double t = (double)i / SR; ph += f0 / SR; sp += f0 / SR; if (sp >= 1) sp -= 1; double x = fsin(ph) + 0.3 * tpt(&a, osc_saw(sp, f0 / SR), 400, 0.0, 0);
        double env = (t < 0.02 ? t / 0.02 : 0.8 + 0.2 * exp(-(t - 0.02) / 0.5)) * (t > n->dur ? fmax(0, 1 - (t - n->dur) / 0.2) : 1); put2(L, R, nf, s0 + i, x * env * n->vel * sc, x * env * n->vel * sc); }
}
// ---- syn_lead1 (agent one's lead, used 1:1 in the stop bars): two saws a factor 1.006 apart (0.5 each), envelope attack 2 ms, decay tau 0.16 s to sustain 0.35, release 0.07 s at the note length,
// per-note brightness: low-pass 5 kHz plus 0.9 x (high-pass 1.5 kHz x e^(-t/50 ms)); mono, scale 0.9 x 0.6.
static void syn_lead1(Track *tr, const Note *n, float *L, float *R, long nf) {
    double f0 = mtof(n->pitch); NOTE_SPAN(n, n->dur + 0.35); double p1 = 0.1, p2 = 0.6; Tpt lp1 = {0, 0}, lp2 = {0, 0}, hp1 = {0, 0}, hp2 = {0, 0};
    for (long i = 0; i < len; i++) { double t = (double)i / SR; double d1 = f0 / SR, d2 = f0 * 1.006 / SR; p1 += d1; p2 += d2; if (p1 >= 1) p1 -= 1; if (p2 >= 1) p2 -= 1;
        double o = 0.5 * osc_saw(p1, d1) + 0.5 * osc_saw(p2, d2); double lpv = tpt(&lp2, tpt(&lp1, o, 5000, 0.0, 0), 5000, 0.0, 0), hpv = tpt(&hp2, tpt(&hp1, o, 1500, 0.0, 2), 1500, 0.0, 2) * exp(-t / 0.05);
        double env = (t < 0.002 ? t / 0.002 : 0.35 + 0.65 * exp(-(t - 0.002) / 0.16)) * (t > n->dur ? fmax(0, 1 - (t - n->dur) / 0.07) : 1);
        double v = (lpv + 0.9 * hpv) * env * n->vel * 0.54; put2(L, R, nf, s0 + i, v, v); }
}
