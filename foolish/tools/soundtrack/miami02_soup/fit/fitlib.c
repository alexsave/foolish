// fitlib.c (Miami 02): renders one note with the engine's own synth code and the miami02 synth headers, for analysis-by-synthesis
// fits from Python (ctypes). Build: clang -O2 -shared -o fit/fitlib.dylib fit/fitlib.c
#include "../../engine/synth.h"
#include "../syn_mbass.h"
#include "../syn_mkick.h"
#include "../syn_mnoise.h"
#include "../syn_m2lead.h"
#include "../syn_m2ebass.h"
static SynthFn fns[] = {syn_kick, syn_hat, syn_clap, syn_shaker, syn_riser, syn_m2lead, syn_mbass, syn_808, syn_sub, syn_mkick, syn_mnoise, syn_pad, syn_supersaw, syn_m2ebass};
int render_note(int which, const double *sp, int nsp, double pitch, double vel, double dur, const double *np4, unsigned long long seed, float *L, float *R, long n) {
    sin_init(); if (which < 0 || which >= (int)(sizeof fns / sizeof fns[0])) return -1;
    Track tr; memset(&tr, 0, sizeof tr); for (int i = 0; i < nsp && i < 24; i++) tr.sp[i] = sp[i];
    Note no; memset(&no, 0, sizeof no); no.pitch = pitch; no.vel = vel; no.t = 0; no.dur = dur; no.seed = seed; for (int i = 0; i < 4; i++) no.p[i] = np4[i];
    fns[which](&tr, &no, L, R, n); return 0;
}
