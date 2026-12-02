// Miami 02 (Lyria clip "EDM synth lead") reproduced with our own engine instruments: same notes, rhythm, structure and roles, our
// own sound. Every input is a data file in data/ derived mechanically from the analysis (the repro tool/ scripts: nf_melody,
// nf_leadfilter, nf_fx, notefind grid/hits, nf2_events) and the fitted synth parameters in params.txt: no audio is read at render
// time. Times in the .ev files are beats at 122.0436 BPM from the clip start. Structure (see repro/ANALYSIS.md): a build (lead
// high-passed, rising) into a drop at 7.03 s, an 8-bar drop loop (Gm Eb Bb D), a kickless bar, an outro with the lead holding G4.
// Randomness: only the engine's per-note seeded generator, offset by the one named seed below.
#include "../engine/render.h"
#include "syn_mkick.h"
#include "syn_mnoise.h"
#include "syn_mbass.h"
#include "syn_mcrash.h"
#include "syn_m2lead.h"
#include "syn_m2tom.h"
#include "syn_m2ebass.h"
#define MIAMI02_SEED 20261116ULL   // the one seed: every note's seed is xored with it (change this line to re-roll all noise)
static int KICK, CLAP, HAT, BASS, LEAD, PAD, SWELL, CRASH, DUCKTRIG, TOM;
static FILE *dat(const char *name) { char p[256]; snprintf(p, sizeof p, "data/%s", name); FILE *f = fopen(p, "r"); if (!f) { fprintf(stderr, "missing %s\n", p); exit(1); } return f; }
static int trk(const char *nm) { for (int t = 0; t < g_ntr; t++) if (!strcmp(g_tr[t].name, nm)) return t; fprintf(stderr, "params.txt: no track %s\n", nm); exit(1); }
// params.txt: one setting per line (# comments):  sp TRACK v0 v1 ... | gain TRACK dB | send TRACK bus level | pan TRACK p | width TRACK w
//   chorus TRACK mix ms depth_ms hz | eq TRACK type hz q gain | rev rt60 rt60_hi predelay_ms size hp lp er width mod_hz mod_depth | revgain dB
//   dly left_s right_s feedback lp_hz hp_hz gain_db (bus 1, ping-pong) | ggain GROUP dB | geq GROUP type hz q gain | lufs target | delay TRACK ms | tduck TRACK db att_s rel_s (ducked by the silent ducktrig
//   track, which plays every beat: the Lyria pump runs in the kick gaps too)
static void params(void) {
    FILE *f = dat("params.txt"); char line[1024];
    while (fgets(line, sizeof line, f)) {
        char key[32], nm[32]; double v[24]; int k = 0; char *s = line; if (line[0] == '#' || sscanf(s, "%31s", key) != 1) continue;
        s += strlen(key); while (*s == ' ') s++;
        int named = strcmp(key, "rev") && strcmp(key, "dly") && strcmp(key, "revgain") && strcmp(key, "ggain") && strcmp(key, "lufs") && strcmp(key, "ceil") && strcmp(key, "busduck") && strcmp(key, "tape") && strcmp(key, "room") && strcmp(key, "geq");
        if (named) { if (sscanf(s, "%31s", nm) != 1) continue; s += strlen(nm); }
        while (k < 24) { while (*s == ' ') s++; char *e; double x = strtod(s, &e); if (e == s) break; v[k++] = x; s = e; }
        if (!strcmp(key, "sp")) { int t = trk(nm); for (int i = 0; i < k; i++) g_tr[t].sp[i] = v[i]; }
        else if (!strcmp(key, "gain")) g_tr[trk(nm)].gain_db = v[0];
        else if (!strcmp(key, "send")) g_tr[trk(nm)].send[(int)v[0]] = v[1];
        else if (!strcmp(key, "pan")) g_tr[trk(nm)].pan = v[0];
        else if (!strcmp(key, "width")) g_tr[trk(nm)].width = v[0];
        else if (!strcmp(key, "chorus")) { int t = trk(nm); g_tr[t].chorus_mix = v[0]; g_tr[t].chorus_ms = v[1]; g_tr[t].chorus_depth_ms = v[2]; g_tr[t].chorus_hz = v[3]; }
        else if (!strcmp(key, "delay")) g_tr[trk(nm)].delay_ms = v[0];
        else if (!strcmp(key, "eq")) eq(trk(nm), (int)v[0], v[1], v[2], v[3]);
        else if (!strcmp(key, "tduck")) { int t = trk(nm); g_tr[t].duck_src = DUCKTRIG; g_tr[t].duck_db = v[0]; g_tr[t].duck_att = v[1]; g_tr[t].duck_rel = v[2]; }
        else if (!strcmp(key, "geq")) { Group *G = &g_grp[(int)v[0]]; G->eq[G->neq++] = (EqBand){(int)v[1], v[2], v[3], v[4]}; }
        else if (!strcmp(key, "ggain")) g_grp[(int)v[0]].gain_db = v[1];
        else if (!strcmp(key, "rev")) g_bus[0] = (Bus){.type = 1, .rev = {v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8], v[9]}, .gain_db = g_bus[0].gain_db, .duck_src = -1};
        else if (!strcmp(key, "revgain")) g_bus[0].gain_db = v[0];
        else if (!strcmp(key, "dly")) g_bus[1] = (Bus){.type = 2, .dl_s = v[0], .dr_s = v[1], .fb = v[2], .lp = v[3], .hp = v[4], .gain_db = v[5], .duck_src = -1};   // v3: a ping-pong delay bus
        else if (!strcmp(key, "lufs")) g_master.lufs = v[0];
        else if (!strcmp(key, "tape")) g_master.tape = v[0];   // v3: the engine's master tape saturation
        else if (!strcmp(key, "room")) g_master.room_db = v[0];   // v3: the engine's master noise floor (dB)
        else if (!strcmp(key, "busduck")) { int b = (int)v[0]; g_bus[b].duck_src = DUCKTRIG; g_bus[b].duck_db = v[1]; g_bus[b].duck_rel = v[2]; }   // v4: a return ducked by the beat pump
        else if (!strcmp(key, "ceil")) { g_master.ceil_db = v[0]; if (k > 1) g_master.lim_rel = v[1]; }   // v3: the master limiter's ceiling (and release)
        else { fprintf(stderr, "params.txt: unknown key %s\n", key); exit(1); }
    }
    fclose(f);
}
void city_setup(void) {
    tempo(0, 122.0436);
    KICK = syn_track("kick", syn_mkick); g_tr[KICK].group = 1;
    CLAP = syn_track("clap", syn_mnoise); g_tr[CLAP].group = 1;
    HAT = syn_track("hat", syn_mnoise); g_tr[HAT].group = 1;
    TOM = syn_track("tom", syn_m2tom); g_tr[TOM].group = 1;   // the low-mid roll of the kickless bars (it13)
    // BASSAB=pizz renders the A/B candidate (the local double-bass pizzicato samples, SAMPLES=/Users/alex/Dev/soundtrack-samples); default: the physical bass
    BASS = (getenv("BASSAB") && !strcmp(getenv("BASSAB"), "pizz")) ? smp_track("bass", "../samples/manifests/dbass_pizz.txt") : syn_track("bass", syn_m2ebass); g_tr[BASS].group = 3;   // v2 (Alex: "an actual electric bass"): the physical fingerstyle bass (it17 used syn_mbass)
    LEAD = syn_track("lead", syn_m2lead); g_tr[LEAD].group = 2;
    PAD = syn_track("pad", syn_pad); g_tr[PAD].group = 2;
    SWELL = syn_track("swell", syn_riser); g_tr[SWELL].group = 4;
    CRASH = syn_track("crash", syn_mcrash); g_tr[CRASH].group = 4;
    DUCKTRIG = syn_track("ducktrig", syn_mkick); g_tr[DUCKTRIG].gain_db = -200;   // silent: its onsets (every beat) drive the track ducks
    g_bus[0].duck_src = -1; params();
    g_tail_s = 1;
}
static void events(const char *file, int tr) {
    FILE *f = dat(file); double b, l, p, v; while (fscanf(f, "%lf %lf %lf %lf", &b, &l, &p, &v) == 4) { Note *n = note(tr, b, l, p, v); n->seed ^= MIAMI02_SEED; } fclose(f);
}
double city_loop(void) {
    events("kick.ev", KICK); events("duck.ev", DUCKTRIG); events("clap.ev", CLAP); events("hat.ev", HAT); { FILE *tf = fopen("data/tom.ev", "r"); if (tf) { fclose(tf); events("tom.ev", TOM); } } events("bass.ev", BASS); events("pad.ev", PAD);
    { FILE *f = dat("lead.ev"); char ln[256]; while (fgets(ln, sizeof ln, f)) { double b, l, p, v, h0 = 0, l0 = 0, h1 = 0, l1 = 0;   // lead.ev: beat len midi vel hp0 lp0 hp1 lp1
        if (sscanf(ln, "%lf %lf %lf %lf %lf %lf %lf %lf", &b, &l, &p, &v, &h0, &l0, &h1, &l1) < 4) continue;
        Note *n = note(LEAD, b, l, p, v); n->seed ^= MIAMI02_SEED; n->p[0] = h0; n->p[1] = l0; n->p[2] = h1; n->p[3] = l1; } fclose(f); }
    FILE *f = dat("fx.ev"); double b, l, kind, lev, p1, p2;
    while (fscanf(f, "%lf %lf %lf %lf %lf %lf", &b, &l, &kind, &lev, &p1, &p2) == 6) { Note *n = note(kind == 1 ? SWELL : CRASH, b, l, 60, lev); n->seed ^= MIAMI02_SEED; }   // fx.ev: beat len kind vel p1 p2
    fclose(f);
    return 63;
}
void city_full(void) { city_loop(); }
