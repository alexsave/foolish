// Seoul 11, the whole song (0-122.8 s): engine score. Data in data/ (notes tables measured from the original by us and by the fresh-eyes agents; no audio at render time).
// Chords = supersaw (agent two's recipe, syn_chordsaw), pumped in the drops; drums and stop bars after agent one; our quacky/pad/sweep kept for the intro (0-42 s).
#include "../engine/render.h"
#include "../engine/scoretxt.h"
#include "syn_qdrop.h"
#include "syn_saw_jn.h"
#include "syn_sweep.h"
#include "syn_hat2.h"
#include "syn_fresh.h"
#define SP(t, ...) do { double v_[] = {__VA_ARGS__}; memcpy(g_tr[t].sp, v_, sizeof v_); } while (0)
static int CHO, LEAD1, PADB, CH60, CH, CHI, BASS, BASSM, KICK, BOOM, HATC, HATO, SNARE, PERC, LEAD, ARP, PLUCK, GLIDE, TOM, CRASH, PULSE, SUBFX, NRISE, SWELL, TRISE, QUACK, PAD, SWEEP;
static FILE *dat(const char *name) { char p[256]; snprintf(p, sizeof p, "data/%s", name); FILE *f = fopen(p, "r"); if (!f) { fprintf(stderr, "missing %s\n", p); exit(1); } return f; }
static void ev7(const char *file, int tr) { FILE *f = dat(file); double b, l, p, v, a, c, d; while (fscanf(f, "%lf %lf %lf %lf %lf %lf %lf", &b, &l, &p, &v, &a, &c, &d) == 7) { Note *nn = note(tr, b, l, p, v); nn->p[0] = a; nn->p[1] = c; nn->p[2] = d; } fclose(f); }
void city_setup(void) {
    tempo(0, 160);
    CH = syn_track("chords", syn_chordsaw2); SP(CH, 1.25, 0.275, 16000, 380); g_tr[CH].group = 2;      // agent two's chord layer exactly (drops, high-pass 380 Hz)
    CH60 = syn_track("chords60", syn_chordsaw2); SP(CH60, 1.25, 0.275, 16000, 60); g_tr[CH60].group = 2;   // the same voice with the 60 Hz high-pass of the middle, breakdown and build
    CHI = syn_track("chordi", syn_chordsaw2); SP(CHI, 1.25, 0.275, 9000, 380); g_tr[CHI].group = 2;        // intro: the gated stab pattern
    PADB = syn_track("padbass", syn_padbass); SP(PADB, 0.275); g_tr[PADB].group = 2;
    CHO = syn_track("chordoct", syn_chordsaw2); SP(CHO, 1.25, 0.275, 16000, 380); g_tr[CHO].group = 2;   // octave doubling of the drop chords (density), same synthesis family
    LEAD1 = syn_track("lead1", syn_lead1); g_tr[LEAD1].group = 2; g_tr[LEAD1].send[0] = 0.25; g_tr[LEAD1].send[2] = 0.35;   // agent one's lead recipe, stop bars
    BASS = syn_track("bass", syn_bass2); SP(BASS, 0, 0.25, 220, 1800, 0.05); g_tr[BASS].group = 1;
    BASSM = syn_track("bassm", syn_bass2); SP(BASSM, 0.9, 0.25, 220, 1800, 0.05); g_tr[BASSM].group = 1;
    KICK = syn_track("kick", syn_kick2); SP(KICK, 47, 150, 0.018, 62, 0.07, 0.15, 3.0, 0.3, 0); g_tr[KICK].group = 1;
    BOOM = syn_track("boom", syn_kick2); SP(BOOM, 40, 160, 0.12, 0, 1, 0, 2.0, 0.9, 0.45); g_tr[BOOM].group = 1;
    HATC = syn_track("hat", syn_hat2); SP(HATC, 0.015, 2.1, 0.4, 7500, 11000, 0, 0.001); g_tr[HATC].group = 1;
    HATO = syn_track("hato", syn_hat2); SP(HATO, 0.04, 2.1, 0.4, 3500, 9000, 0, 0.001); g_tr[HATO].group = 1;
    SNARE = syn_track("snare", syn_snare2); SP(SNARE, 1800, 0.11); g_tr[SNARE].group = 1; g_tr[SNARE].send[0] = 0.15;
    PERC = syn_track("perc", syn_kick2); SP(PERC, 205, 0, 0.01, 0, 1, 0, 0, 0.3, 0.08); g_tr[PERC].group = 1;
    LEAD = syn_track("lead", syn_chordsaw); SP(LEAD, 1.3, 0.004, 0.85, 0.06, 0.6, 1.0, 0.3, 0.35, 0.6); eq(LEAD, 2, 200, 0.7, 0); g_tr[LEAD].group = 2; g_tr[LEAD].send[0] = 0.1;
    ARP = syn_track("arp", syn_saw_drop); SP(ARP, 2, 14, 3.0, 8, 0.05, 1.0, 0, 0.06, 0.3, 0.004); g_tr[ARP].group = 2;
    PLUCK = syn_track("pluck", syn_saw); SP(PLUCK, 2, 8, 1.2, 9, 0.03, 1.0, 0.22, 0.08, 0.4, 0.002); g_tr[PLUCK].group = 2; g_tr[PLUCK].send[2] = 0.3;
    GLIDE = syn_track("glide", syn_saw_drop); SP(GLIDE, 2, 6, 3.0, 0, 0.1, 0.8, 0, 0.12, 0.5, 0.01); g_tr[GLIDE].group = 2; g_tr[GLIDE].send[2] = 0.35;
    TOM = syn_track("tom", syn_kick2); SP(TOM, 100, 60, 0.05, 0, 1, 0, 1.0, 0.35, 0.12); g_tr[TOM].group = 1;
    CRASH = syn_track("crash", syn_hat2); SP(CRASH, 0.7, 2.6, 0.7, 5000, 10000, 0, 0.001); g_tr[CRASH].group = 1;
    PULSE = syn_track("pulse", syn_chordsaw); SP(PULSE, 1.2, 0.003, 0.9, 0.02, 0.6, 1.0, 0.3, 0, 0.4); g_tr[PULSE].group = 2;
    SUBFX = syn_track("subfx", syn_kick2); SP(SUBFX, 62, 20, 0.05, 0, 1, 0, 0, 0.6, 0.22); g_tr[SUBFX].group = 1;
    NRISE = syn_track("nriser", syn_nriser); SP(NRISE, 600, 20000, 2.0); g_tr[NRISE].group = 1;
    SWELL = syn_track("swell", syn_nriser); SP(SWELL, 6000, 6000, 3.0); g_tr[SWELL].group = 1;
    TRISE = syn_track("triser", syn_triser); SP(TRISE); g_tr[TRISE].group = 2;
    QUACK = syn_track("quack", syn_saw_drop); SP(QUACK, 5, 5, 1.829, 9.756, 0.192216, 2.70874, 0, 0.123444, 0.129, 0.004); g_tr[QUACK].chorus_mix = 0.5; g_tr[QUACK].chorus_ms = 8; g_tr[QUACK].chorus_depth_ms = 2; eq(QUACK, 2, 250, 0.7, 0); g_tr[QUACK].group = 2;
    PAD = syn_track("pad", syn_saw_jn); SP(PAD, 6, 20, 3.0, 0, 0.1, 0.8, 0, 0.8, 0, 0.9, 1.2, 0.5, 0.9, 3, 0.25, 150, -4); g_tr[PAD].group = 2;
    SWEEP = syn_track("sweep", syn_sweep); SP(SWEEP, 1.5, 0.02, 0.3, 0, 0, 200, 2, 0, 0, 1); g_tr[SWEEP].group = 2;
    g_bus[0] = (Bus){.type = 1, .rev = {2.2, 1.0, 25, 1.2, 250, 8000, 0.1, 1.0, 0.2, 0.2}, .gain_db = -7, .duck_src = -1};
    g_bus[2] = (Bus){.type = 2, .dl_s = 0.375 * 0.75, .dr_s = 0.375 * 0.75 + 0.012, .fb = 0.35, .lp = 5000, .hp = 600, .gain_db = -10, .duck_src = -1};
    { FILE *f = fopen(getenv("SOUP_SP") ? getenv("SOUP_SP") : "data/sp_full.txt", "r"); if (f) { char nm[32]; double v[24]; char line[512]; while (fgets(line, sizeof line, f)) { int k = 0; char *s = line; if (sscanf(s, "%31s", nm) != 1) continue; s += strlen(nm) + 1; while (k < 24 && sscanf(s, "%lf", &v[k]) == 1) { k++; while (*s && *s != ' ') s++; while (*s == ' ') s++; }
        if (!strncmp(nm, "shelf:", 6)) { for (int t = 0; t < g_ntr; t++) if (!strcmp(g_tr[t].name, nm + 6)) eq(t, 5, v[0], 0.7, v[1]); continue; }
        if (!strncmp(nm, "drive:", 6)) { for (int t = 0; t < g_ntr; t++) if (!strcmp(g_tr[t].name, nm + 6)) g_tr[t].drive = v[0]; continue; }
        int isg = !strncmp(nm, "gain:", 5), isc = !strncmp(nm, "chorus:", 7); if (isc) { for (int t = 0; t < g_ntr; t++) if (!strcmp(g_tr[t].name, nm + 7)) { g_tr[t].chorus_mix = v[0]; g_tr[t].chorus_ms = v[1]; g_tr[t].chorus_depth_ms = v[2]; } continue; } for (int t = 0; t < g_ntr; t++) if (!strcmp(g_tr[t].name, nm + (isg ? 5 : 0))) { if (isg) g_tr[t].gain_db = v[0]; else for (int i = 0; i < k; i++) g_tr[t].sp[i] = v[i]; } } fclose(f); } }   // sp.txt: one line per track, "<track> v0 v1 ..." overrides the SP array (parameters only)
}
double city_loop(void) {
    { FILE *kf = dat("kick.ev"); double b, l, p, v, a_, c_, d_; while (g_kick_n < 2000 && fscanf(kf, "%lf %lf %lf %lf %lf %lf %lf", &b, &l, &p, &v, &a_, &c_, &d_) == 7) g_kick_t[g_kick_n++] = b * 0.375; fclose(kf); }
    ev7("chord_intro.ev", CHI); ev7("chords.ev", CH); ev7("chords60.ev", CH60); ev7("padbass.ev", PADB); ev7("lead1.ev", LEAD1); ev7("chords_oct.ev", CHO); ev7("bass.ev", BASS); ev7("bass_mid.ev", BASSM); ev7("kick.ev", KICK); ev7("boom.ev", BOOM);
    ev7("hat_c.ev", HATC); ev7("hat_o.ev", HATO); ev7("snare.ev", SNARE); ev7("perc.ev", PERC); ev7("lead.ev", LEAD); ev7("pluck.ev", PLUCK); ev7("glide.ev", GLIDE);
    ev7("tom.ev", TOM); ev7("crash.ev", CRASH); ev7("pulse.ev", PULSE); ev7("subfx.ev", SUBFX); ev7("nriser.ev", NRISE); ev7("swell.ev", SWELL); ev7("triser.ev", TRISE);
    { FILE *qf = dat("quack.ev"); double qb, ql, qp, qv, qd, qt; while (fscanf(qf, "%lf %lf %lf %lf %lf %lf", &qb, &ql, &qp, &qv, &qd, &qt) == 6) { Note *nn = note(QUACK, qb, ql, qp, qv); nn->p[0] = qd; nn->p[1] = qt; } fclose(qf); }
    { FILE *pf = dat("arp71.ev"); double b, l, p, v, a, c, d; while (fscanf(pf, "%lf %lf %lf %lf %lf %lf %lf", &b, &l, &p, &v, &a, &c, &d) == 7) note(QUACK, b, l, p, v); fclose(pf); }
    { FILE *f = dat("pad.ev"); double b, l, p, v; while (fscanf(f, "%lf %lf %lf %lf", &b, &l, &p, &v) == 4) note(PAD, b, l, p, v); fclose(f); }
    { FILE *cf2 = dat("sweep_curve.tab"); while (g_swc_n < 64 && fscanf(cf2, "%lf %lf", &g_swc_t[g_swc_n], &g_swc_f[g_swc_n]) == 2) g_swc_n++; fclose(cf2); }
    { FILE *wf = dat("sweep.ev"); double wb, wl, wfs, wfe, wt, wv; while (fscanf(wf, "%lf %lf %lf %lf %lf %lf", &wb, &wl, &wfs, &wfe, &wt, &wv) == 6) { Note *nn = note(SWEEP, wb, wl, 60, wv); nn->p[0] = wfs; nn->p[1] = wfe; nn->p[2] = wt; } fclose(wf); }
    { FILE *lf = dat("lpcurve.ev"); char ln[32]; double lb, lh; while (fscanf(lf, "%31s %lf %lf", ln, &lb, &lh) == 3) for (int t = 0; t < g_ntr; t++) if (!strcmp(g_tr[t].name, ln)) autolp(t, lb, lh); fclose(lf); }
    { FILE *f = dat("rolloff.ev"); double b, hz; autolp(QUACK, -0.01, 19000); while (fscanf(f, "%lf %lf", &b, &hz) == 2) autolp(QUACK, b, hz); fclose(f); }
    // chord-bus low-pass by section (agent two): intro 5200, drops open, mid 1500, breakdown 950, build 1800 opening to 7000 in bar 55
    { static const double B_[] = {0, 12, 28, 44, 51, 55, 56, 72, 80}, C_[] = {5200, 16000, 2600, 1700, 2600, 2600, 16000, 16000, 16000}; for (int i = 0; i < 9; i++) { double bt = (0.064 + 1.5 * B_[i]) / 0.375;  autolp(LEAD, bt, i >= 2 && i < 4 ? 2500 : 16000); }  }
    return 328.0;
}
void city_full(void) { city_loop(); }
