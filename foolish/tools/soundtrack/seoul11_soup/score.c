// Seoul 11 soup as an engine score: the quacky (syn_saw), the glidy (supersaw stack as the old Seoul score's lead), the kick pump through the engine's group ducking, drums from the engine's synths.
// Every input is a data file in data/ (notes, automation points, kick times): no audio is read at render time.
#include "../engine/render.h"
#include "../engine/scoretxt.h"
#include "syn_qdrop.h"
#include "syn_saw_jn.h"
#define SP(t, ...) do { double v_[] = {__VA_ARGS__}; memcpy(g_tr[t].sp, v_, sizeof v_); } while (0)
static int BED, ROOT2, ROOT, PEW, PAD, QUACK, GL, GLLO, GLHI, NOISE, KICK, KDUCK, CLAP, HAT;
static FILE *dat(const char *name) { char p[256]; snprintf(p, sizeof p, "data/%s", name); FILE *f = fopen(p, "r"); if (!f) { fprintf(stderr, "missing %s\n", p); exit(1); } return f; }
void city_setup(void) {
    tempo(0, 160);
    QUACK = syn_track("quack", syn_saw_drop);   SP(QUACK, 2, 28, 3.0, 8, 0.103, 0.98, 0, 0.04, 0.1, 0.004); 
    // STAB (old Seoul score: syn_saw 5 voices, 16 ct, cutoff 2.5 x f0, env 10 x, tau 0.05, q 0.8, decay 0.12, rel 0.05, atk 1 ms, chorus 0.5/8 ms/2 ms, high-pass 250) is the source of every part
    #define STAB_SP(t) SP(t, 5, 16, 2.5, 10, 0.05, 0.8, 0.12, 0.05, 0, 0.001); g_tr[t].chorus_mix = 0.5; g_tr[t].chorus_ms = 8; g_tr[t].chorus_depth_ms = 2; eq(t, 2, 250, 0.7, 0); g_tr[t].group = 2
    STAB_SP(QUACK);
    PEW = syn_track("pew", syn_saw_glide); STAB_SP(PEW); g_tr[PEW].chorus_mix = 0;
    PAD = syn_track("pad", syn_saw_jn); SP(PAD, 6, 20, 3.0, 0, 0.1, 0.8, 0, 0.8, 0, 0.9, 1.2, 0.5, 0.9, 3, 0.45, 150, -3); g_tr[PAD].group = 2;   // swelling noisy bed: detuned saws with jitter/shimmer, a noise bed, 0.9 s attack, 0.8 s release
    // glidy = ARP_C (syn_saw_jn, the new synth from seoul_leads_glidy_variants/ARP_C): 6 voices, 3 ct, cutoff 230.6 x, env 29.07 x, tau 0.0283, q 1.497, jitter 0.258 Hz at 0.5, shimmer 0.79 at 10.82, noise 0.5 above 3465 Hz tilt -4.49, drive 2.966, +6.53 dB shelf at 4 kHz
    #define ARPC_SP(t) SP(t, 6, 3, 230.577, 29.0726, 0.028298, 1.49727, 0.15, 0.04, 0, 0.001, 0.258117, 0.5, 0.789625, 10.8185, 0.5, 3464.75, -4.49445); g_tr[t].drive = 2.96589; eq(t, 5, 4000, 0.7, 6.53424); g_tr[t].group = 2
    GL = syn_track("glidy", syn_saw_jn); ARPC_SP(GL); GLLO = syn_track("glidylo", syn_saw_jn); ARPC_SP(GLLO); GLHI = syn_track("glidyhi", syn_saw_jn); ARPC_SP(GLHI);
    NOISE = syn_track("columns", syn_saw_jn); ARPC_SP(NOISE);   // v12: the bright gated column voice (hard gate: release 10 ms), tuned in sp.txt
    ROOT = syn_track("root", syn_saw); SP(ROOT, 2, 6, 4.0, 0, 0.1, 0.7, 0, 0.2, 0, 0.01); g_tr[ROOT].group = 2;
    BED = syn_track("bed", syn_saw_jn); ARPC_SP(BED);   // v14: the noise bed that runs under and between the columns to the next onset (tuned in sp.txt)
    ROOT2 = syn_track("root2", syn_saw); SP(ROOT2, 2, 6, 4.0, 0, 0.1, 0.7, 0, 0.2, 0, 0.01); g_tr[ROOT2].group = 2;   // v13: the slow second stage of the root fade   // v12: the clean held root, a low-pass saw pair
    // drums: engine synths with the fitted kick parameters (drums/synth/kick_params.txt) and the old score's clap
    KICK = syn_track("kick", syn_kick);   SP(KICK, 44.63, 223.98, 0.0288, 0.0632, 0.05, 3, 1.277, 0.00046); g_tr[KICK].gain_db = -5; g_tr[KICK].group = 1;
    KDUCK = syn_track("kickduck", syn_kick); SP(KDUCK, 44.63, 223.98, 0.0288, 0.0632, 0, 0, 1, 0); g_tr[KDUCK].gain_db = -200;   // silent: its on-beat kick onsets drive the bus pump
    CLAP = syn_track("clap", syn_clap);   SP(CLAP, 1450, 1.2, 0.07, 6, 3, 900); g_tr[CLAP].gain_db = -6; g_tr[CLAP].group = 1;
    HAT = syn_track("hat", syn_hat);      SP(HAT, 0.025, 2.1, 0.4, 8000, 11000, 0, 0.001); g_tr[HAT].gain_db = -8; g_tr[HAT].group = 1;
    { FILE *f = fopen("data/sp.txt", "r"); if (f) { char nm[32]; double v[24]; char line[512]; while (fgets(line, sizeof line, f)) { int k = 0; char *s = line; if (sscanf(s, "%31s", nm) != 1) continue; s += strlen(nm) + 1; while (k < 24 && sscanf(s, "%lf", &v[k]) == 1) { k++; while (*s && *s != ' ') s++; while (*s == ' ') s++; }
        if (!strncmp(nm, "drive:", 6)) { for (int t = 0; t < g_ntr; t++) if (!strcmp(g_tr[t].name, nm + 6)) g_tr[t].drive = v[0]; continue; }
        int isg = !strncmp(nm, "gain:", 5), isc = !strncmp(nm, "chorus:", 7); if (isc) { for (int t = 0; t < g_ntr; t++) if (!strcmp(g_tr[t].name, nm + 7)) { g_tr[t].chorus_mix = v[0]; g_tr[t].chorus_ms = v[1]; g_tr[t].chorus_depth_ms = v[2]; } continue; } for (int t = 0; t < g_ntr; t++) if (!strcmp(g_tr[t].name, nm + (isg ? 5 : 0))) { if (isg) g_tr[t].gain_db = v[0]; else for (int i = 0; i < k; i++) g_tr[t].sp[i] = v[i]; } } fclose(f); } }   // sp.txt: one line per track, "<track> v0 v1 ..." overrides the SP array (parameters only)
    g_grp[2] = (Group){.duck_db = 8, .duck_rel = 0.12, .duck_src = KDUCK};
    g_bus[0] = (Bus){.type = 1, .rev = {0.6, 0.35, 5, 0.6, 300, 9000, 0.15, 1.0, 0, 0}, .gain_db = -80, .duck_src = -1};
}
static void events(const char *file, int tr, double dpitch, double vmul) {
    FILE *f = dat(file); double b, l, p, v; while (fscanf(f, "%lf %lf %lf %lf", &b, &l, &p, &v) == 4) note(tr, b, l, p + dpitch, v * vmul); fclose(f);
}
double city_loop(void) {
    { const char *fn[2] = {"quack.ev", "pew.ev"}; int tk[2] = {QUACK, PEW}; for (int k = 0; k < 2; k++) { FILE *qf = dat(fn[k]); double qb, ql, qp, qv, qd, qt; while (fscanf(qf, "%lf %lf %lf %lf %lf %lf", &qb, &ql, &qp, &qv, &qd, &qt) == 6) { Note *nn = note(tk[k], qb, ql, qp, qv); nn->p[0] = qd; nn->p[1] = qt; } fclose(qf); } }
    events("pad.ev", PAD, 0, 1);
    FILE *f = dat("rolloff.ev"); double b, hz; autolp(QUACK, -0.01, 19000); while (fscanf(f, "%lf %lf", &b, &hz) == 2) autolp(QUACK, b, hz); fclose(f);
    f = dat("glidy.ev"); double l, p, lv, tail, gn; while (fscanf(f, "%lf %lf %lf %lf %lf %lf", &b, &l, &p, &lv, &tail, &gn) == 6) { double v = fmin(1, fmax(0.3, 0.6 + (lv + 25) / 40)) * gn;
        note(ROOT, b, l, p, v); note(ROOT2, b, l, p, v); } fclose(f);   // v12: the root voice only; the old three-layer stack is retired
    { FILE *gf = dat("glidy.ev"); double gb[200], gp[200]; int gn = 0; double q1, q2, q3, q4; while (fscanf(gf, "%lf %lf %lf %lf %lf %lf", &gb[gn], &q1, &gp[gn], &q2, &q3, &q4) == 6) gn++; fclose(gf);
      FILE *cf = dat("columns.ev"); double cb, cl, cp, cv; while (fscanf(cf, "%lf %lf %lf %lf", &cb, &cl, &cp, &cv) == 4) { double p0 = 42; for (int i = 0; i < gn; i++) if (gb[i] <= cb + 0.05) p0 = gp[i]; note(NOISE, cb, cl, p0 + 12, cv); } fclose(cf); } events("bed.ev", BED, 0, 1); events("kick.ev", KICK, 0, 1); events("kickon.ev", KDUCK, 0, 1); events("clap.ev", CLAP, 0, 1); events("hat.ev", HAT, 0, 1);
    return 112.0;
}
void city_full(void) { city_loop(); }
