// Miami 00 (Lyria probe clip) reproduced with our own engine instruments: same notes, rhythm, structure and roles, our own sound.
// Every input is a data file in data/ derived mechanically from the analysis (notefind tables via nf_events.py, fitted synth
// parameters in params.txt): no audio is read at render time. Times in the .ev files are beats at 100 BPM from the clip start.
// Randomness: only the engine's per-note seeded generator (note seeds), offset by the one named seed below.
#include "../engine/render.h"
#include "syn_mpluck.h"
#include "syn_mbass.h"
#include "syn_mkick.h"
#include "syn_mcrash.h"
#include "syn_mnoise.h"
#include "syn_ebass.h"
#define MIAMI00_SEED 20261115ULL   // the one seed: every note's seed is xored with it (change this line to re-roll all noise)
static int KICK, CLAP, HAT, BASS, PLUCK, SWELL, CRASH, DUCKTRIG, PAD, KCLICK, SNAP, TZZT;
static FILE *dat(const char *name) { char p[256]; snprintf(p, sizeof p, "data/%s", name); FILE *f = fopen(p, "r"); if (!f) { fprintf(stderr, "missing %s\n", p); exit(1); } return f; }
static int trk(const char *nm) { for (int t = 0; t < g_ntr; t++) if (!strcmp(g_tr[t].name, nm)) return t; fprintf(stderr, "params.txt: no track %s\n", nm); exit(1); }
// params.txt: one setting per line (# comments):  sp TRACK v0 v1 ... | gain TRACK dB | send TRACK bus level | pan TRACK p | width TRACK w
//   chorus TRACK mix ms depth_ms hz | drive TRACK amount [mix] | eq TRACK type hz q gain | duck GROUP db release_s | rev rt60 rt60_hi predelay_ms size hp lp er width mod_hz mod_depth | revgain dB
//   mcomp thr_db ratio att_s rel_s | mtape amount | room dBFS (pink room-tone floor) | meq type hz q gain (master bus) | revduck db rel_s (the reverb return ducked by the kick) | ggain GROUP dB | geq GROUP type hz q gain | lufs target | delay TRACK ms | tduck TRACK db att_s rel_s (ducked by the silent ducktrig track: the kicks, delayed)
static void params(void) {
    FILE *f = dat("params.txt"); char line[1024];
    while (fgets(line, sizeof line, f)) {
        char key[32], nm[32]; double v[24]; int k = 0; char *s = line; if (line[0] == '#' || sscanf(s, "%31s", key) != 1) continue;
        s += strlen(key); while (*s == ' ') s++;
        int named = strcmp(key, "rev") && strcmp(key, "revgain") && strcmp(key, "duck") && strcmp(key, "ggain") && strcmp(key, "lufs") && strcmp(key, "geq") && strcmp(key, "revduck") && strcmp(key, "mcomp") && strcmp(key, "mtape") && strcmp(key, "meq") && strcmp(key, "room");
        if (named) { if (sscanf(s, "%31s", nm) != 1) continue; s += strlen(nm); }
        while (k < 24) { while (*s == ' ') s++; char *e; double x = strtod(s, &e); if (e == s) break; v[k++] = x; s = e; }
        if (!strcmp(key, "sp")) { int t = trk(nm); for (int i = 0; i < k; i++) g_tr[t].sp[i] = v[i]; }
        else if (!strcmp(key, "gain")) g_tr[trk(nm)].gain_db = v[0];
        else if (!strcmp(key, "send")) g_tr[trk(nm)].send[(int)v[0]] = v[1];
        else if (!strcmp(key, "pan")) g_tr[trk(nm)].pan = v[0];
        else if (!strcmp(key, "width")) g_tr[trk(nm)].width = v[0];
        else if (!strcmp(key, "chorus")) { int t = trk(nm); g_tr[t].chorus_mix = v[0]; g_tr[t].chorus_ms = v[1]; g_tr[t].chorus_depth_ms = v[2]; g_tr[t].chorus_hz = v[3]; }
        else if (!strcmp(key, "delay")) g_tr[trk(nm)].delay_ms = v[0];
        else if (!strcmp(key, "drive")) { int t = trk(nm); g_tr[t].drive = v[0]; if (k > 1) g_tr[t].drive_mix = v[1]; }
        else if (!strcmp(key, "eq")) eq(trk(nm), (int)v[0], v[1], v[2], v[3]);
        else if (!strcmp(key, "duck")) { int gi = (int)v[0]; g_grp[gi].duck_db = v[1]; g_grp[gi].duck_rel = v[2]; g_grp[gi].duck_src = KICK; }
        else if (!strcmp(key, "tduck")) { int t = trk(nm); g_tr[t].duck_src = DUCKTRIG; g_tr[t].duck_db = v[0]; g_tr[t].duck_att = v[1]; g_tr[t].duck_rel = v[2]; }
        else if (!strcmp(key, "geq")) { Group *G = &g_grp[(int)v[0]]; G->eq[G->neq++] = (EqBand){(int)v[1], v[2], v[3], v[4]}; }
        else if (!strcmp(key, "ggain")) g_grp[(int)v[0]].gain_db = v[1];
        else if (!strcmp(key, "rev")) g_bus[0] = (Bus){.type = 1, .rev = {v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8], v[9]}, .gain_db = g_bus[0].gain_db, .duck_src = -1};
        else if (!strcmp(key, "revgain")) g_bus[0].gain_db = v[0];
        else if (!strcmp(key, "revduck")) { g_bus[0].duck_src = KICK; g_bus[0].duck_db = v[0]; g_bus[0].duck_rel = v[1]; }
        else if (!strcmp(key, "lufs")) g_master.lufs = v[0];
        else if (!strcmp(key, "mcomp")) { g_master.cthr = v[0]; g_master.cratio = v[1]; g_master.catt = v[2]; g_master.crel = v[3]; }
        else if (!strcmp(key, "mtape")) g_master.tape = v[0];
        else if (!strcmp(key, "room")) g_master.room_db = v[0];
        else if (!strcmp(key, "meq")) g_master.eq[g_master.neq++] = (EqBand){(int)v[0], v[1], v[2], v[3]};
        else { fprintf(stderr, "params.txt: unknown key %s\n", key); exit(1); }
    }
    fclose(f);
}
void city_setup(void) {
    tempo(0, 100);
    KICK = syn_track("kick", syn_mkick); g_tr[KICK].group = 1;
    CLAP = syn_track("clap", syn_mnoise); g_tr[CLAP].group = 1;
    HAT = syn_track("hat", syn_mnoise); g_tr[HAT].group = 1;
    KCLICK = syn_track("kclick", syn_mnoise); g_tr[KCLICK].group = 1;   // v3: the bright click layered on the Lyria kick (above 1 kHz, first 30 ms)
    SNAP = syn_track("snap", syn_mnoise); g_tr[SNAP].group = 1;
    TZZT = syn_track("tzzt", syn_mnoise); g_tr[TZZT].group = 1;      // v4: the high sizzle burst train on every clap ("tzzt", Alex)       // v3: the finger-snap pop layered on the clap (a resonance at 2.13 kHz)
    BASS = syn_track("bass", syn_ebass);   // v5: a physical electric bass (syn_ebass) instead of the fitted additive sine (syn_mbass) g_tr[BASS].group = 3;
    PLUCK = syn_track("pluck", syn_mpluck); g_tr[PLUCK].group = 2;
    PAD = syn_track("pad", syn_pad);   // the wide pumped chord pad that only loop 1 has (found by nf_pad, v2)
    SWELL = syn_track("swell", syn_riser); g_tr[SWELL].group = 4;
    CRASH = syn_track("crash", syn_mcrash); g_tr[CRASH].group = 4;
    DUCKTRIG = syn_track("ducktrig", syn_mkick); g_tr[DUCKTRIG].gain_db = -200;   // silent: its onsets (the kicks plus its delay) drive the track ducks
    g_bus[0].duck_src = -1; params();
    g_tail_s = 1;
}
static void events(const char *file, int tr) {
    FILE *f = dat(file); double b, l, p, v; while (fscanf(f, "%lf %lf %lf %lf", &b, &l, &p, &v) == 4) { Note *n = note(tr, b, l, p, v); n->seed ^= MIAMI00_SEED; } fclose(f);
}
// bass.ev (v5): re-plucked on every beat (the original's level is steady beat to beat over its 4-beat notes, within 1 dB:
// a decaying string must be struck again)
double city_loop(void) {
    events("kick.ev", KICK); events("kick.ev", DUCKTRIG); events("kick.ev", KCLICK); events("clap.ev", CLAP); events("clap.ev", SNAP); { FILE *tf = fopen("data/tzzt.ev", "r"); if (tf) { fclose(tf); events("tzzt.ev", TZZT); } } events("hat.ev", HAT); { FILE *bf = dat("bass.ev"); double b, l, p, v; while (fscanf(bf, "%lf %lf %lf %lf", &b, &l, &p, &v) == 4) for (double k = 0; k < l - 0.01; k += 1) { Note *nn = note(BASS, b + k, fmin(1, l - k), p, v); nn->seed ^= MIAMI00_SEED; } fclose(bf); }
    { FILE *pf = fopen("data/pad.ev", "r"); if (pf) { fclose(pf); events("pad.ev", PAD); } } { FILE *f = dat("pluck.ev"); char ln[256]; while (fgets(ln, sizeof ln, f)) { double b, l, p, v, br = 0; int k = sscanf(ln, "%lf %lf %lf %lf %lf", &b, &l, &p, &v, &br); if (k < 4) continue; Note *n = note(PLUCK, b, l, p, v); n->seed ^= MIAMI00_SEED; if (k == 5) n->p[0] = br; } fclose(f); }   // pluck.ev: beat len midi vel [brightness]
    FILE *f = dat("fx.ev"); double b, l, kind, lev, p1, p2;
    while (fscanf(f, "%lf %lf %lf %lf %lf %lf", &b, &l, &kind, &lev, &p1, &p2) == 6) {
        Note *n = note(kind == 1 ? SWELL : CRASH, b, l, 60, 1.0); n->seed ^= MIAMI00_SEED;
        if (kind == 2 && p1 > 0) n->p[0] = p1;   // the measured decay overrides the crash's (syn_mcrash reads sp only; kept for the record)
    }
    fclose(f);
    return 52;
}
void city_full(void) { city_loop(); }
