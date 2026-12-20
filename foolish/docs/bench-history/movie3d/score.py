"""The soundtrack, made from story.py: python3 score.py OUT.wav AUDIO_GEN_DIR
Music: the folk tune Korobeiniki (1861) on synthesized music box, balalaika, accordion, bass and drums. The tempo rises with the server.
Sounds: the game's own card samples (public/audio/gen), plus synthesized wood, bells and hits. All draws come from one seeded source."""
import glob
import os
import subprocess
import sys

import numpy as np
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

import story as S

SR = 48000
rng = np.random.default_rng(0x5eed)
T = S.TOTAL + 1.5
N = int(T * SR)
DRY, WET = np.zeros((N, 2)), np.zeros((N, 2))
AUD = sys.argv[2]   # public/audio/gen of a checkout that has the generated card sounds

def add(x, t, g=1.0, pan=0.0, wet=.25):
    i = int(t * SR)
    if i < 0 or i >= N: return
    x = x[:N - i] * g; a = (pan + 1) * np.pi / 4; st = np.stack([x * np.cos(a), x * np.sin(a)], 1)
    DRY[i:i + len(x)] += st; WET[i:i + len(x)] += st * wet

def tt(d): return np.arange(int(d * SR)) / SR
def lp(x, f, o=2): return sosfilt(butter(o, min(f, SR * .45), fs=SR, output="sos"), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, "high", fs=SR, output="sos"), x)
def bp(x, a, b): return sosfilt(butter(2, [a, b], "band", fs=SR, output="sos"), x)
def hz(m): return 440 * 2 ** ((m - 69) / 12)
memo = {}
def cache(f):
    def g(*a):
        k = (f.__name__, *a)
        if k not in memo: memo[k] = f(*a)
        return memo[k]
    return g
def fade(x, d=.01): n = int(d * SR); x = x.copy(); x[-n:] *= np.linspace(1, 0, n); return x

@cache
def box(m):
    t = tt(2.6); f = hz(m); x = sum(a * np.sin(2 * np.pi * f * r * t + p) * np.exp(-t * d) for r, a, d, p in ((1, 1, 2.2, 0), (2.003, .32, 3.4, 1), (3.01, .10, 5, 2), (5.42, .16, 11, 0), (8.9, .07, 22, 1)) if f * r < 20000)
    return fade(x * np.minimum(1, t / .002) + bp(rng.standard_normal(len(t)), 2000, 7000) * np.exp(-t * 400) * .25, .2) * .33

@cache
def pluck(m, d, br):
    """Karplus-Strong string with a small wooden body."""
    p = SR / hz(m); n = int(p); fr = p - n; L = int(d * SR); ex = np.zeros(L); ex[:n] = lp(rng.uniform(-1, 1, n), br, 1); g = .9965 if m > 60 else .9985
    a = np.zeros(n + 3); a[0] = 1; a[n] -= g * .5 * (1 - fr); a[n + 1] -= g * .5; a[n + 2] -= g * .5 * fr; x = lfilter([1], a, ex); body = bp(x, 180, 420) * .9 + bp(x, 700, 1100) * .4
    return fade(x * .6 + body, min(.08, d / 3)) * .5

@cache
def reed(m, d):
    """Accordion: three detuned reeds through a soft low-pass."""
    t = tt(d); f = hz(m); x = sum(((f * c * t + p) % 1) * 2 - 1 for c, p in ((1, 0), (1.0055, .3), (.9945, .6))) + .5 * np.sign(np.sin(2 * np.pi * f * 2 * t)); e = np.minimum(1, t / .035) * np.minimum(1, (d - t) / .06)
    return lp(x, 2100) * e * .085

@cache
def bass(m, d):
    t = tt(d); f = hz(m); return fade(np.tanh(1.6 * (np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) + .12 * np.sin(6 * np.pi * f * t))) * np.exp(-t * 3.2) * np.minimum(1, t / .004) * .5, .02)

@cache
def kick(): t = tt(.35); return np.sin(2 * np.pi * (48 * t + 5.5 * (1 - np.exp(-t * 34)))) * np.exp(-t * 9) * .95 + hp(rng.standard_normal(len(t)), 3000) * np.exp(-t * 300) * .12
@cache
def clap(): t = tt(.3); return bp(rng.standard_normal(len(t)), 900, 4200) * (np.exp(-t * 24) + .6 * np.exp(-np.abs(t - .012) * 300) + .6 * np.exp(-np.abs(t - .024) * 300)) * .38
@cache
def tamb(v): t = tt(.16); return hp(rng.standard_normal(len(t)), 6500) * np.exp(-t * 38) * .20 + sum(np.sin(2 * np.pi * f * t) for f in (8200, 9700, 11300)) * np.exp(-t * 30) * .018
@cache
def crash(): t = tt(3.2); return hp(rng.standard_normal(len(t)), 4200) * np.exp(-t * 1.7) * .30
@cache
def voice(m, d):
    """A wordless choir: saws through two vowel bands."""
    t = tt(d); f = hz(m); v = .004 * np.sin(2 * np.pi * 5.1 * t); x = sum(((f * c * (t + v / 8) + p) % 1) * 2 - 1 for c, p in ((1, .1), (1.007, .5), (.993, .8), (1.003, .3))); e = np.minimum(1, t / .3) * np.minimum(1, (d - t) / .5)
    return (bp(x, 450, 900) + .5 * bp(x, 1000, 1400) + .12 * bp(x, 2400, 3200)) * np.clip(e, 0, 1) * .12

# ---------------------------------------------------------------- tempo: beats as a function of time
FIN, C0, C1, HOLD = S.FIN, S.COUNT0, S.COUNT1, S.HOLD
M0 = S.R[0]["t0"]
g = np.linspace(0, T, int(T * 200)); bpm = np.interp(g, [M0, S.R[1]["t0"], S.R[6]["t0"], S.R[10]["t0"], S.R[12]["t0"], FIN], [76, 84, 104, 132, 152, 160])
bt = np.cumsum(bpm / 60) / 200; at = lambda x: np.interp(x, g, bt)
B0, BF = at(M0), at(FIN); bars = round((BF - B0) / 4); k = bars * 4 / (BF - B0)      # a whole number of bars up to the finale
def time_of(b): return float(np.interp(B0 + b / k, bt, g))

# One phrase is 8 bars: (midi, beats). None is a rest.
A = [(76, 1), (71, .5), (72, .5), (74, 1), (72, .5), (71, .5), (69, 1), (69, .5), (72, .5), (76, 1), (74, .5), (72, .5), (71, 1.5), (72, .5), (74, 1), (76, 1), (72, 1), (69, 1), (69, 1), (None, 1),
     (None, .5), (74, 1), (77, .5), (81, 1), (79, .5), (77, .5), (76, 1.5), (72, .5), (76, 1), (74, .5), (72, .5), (71, 1), (71, .5), (72, .5), (74, 1), (76, 1), (72, 1), (69, 1), (69, 1), (None, 1)]
CA = ["E", "Am", "E", "Am", "Dm", "C", "E", "Am"]
B = [(69, .5), (72, .5), (76, 1), (76, .5), (77, .5), (76, 1), (74, .5), (71, .5), (67, 1), (74, .5), (76, .5), (74, 1), (72, .5), (69, .5), (65, 1), (72, .5), (74, .5), (72, 1), (71, .5), (72, .5), (71, .5), (68, .5), (64, 2),
     (69, .5), (72, .5), (76, 1), (81, .5), (79, .5), (76, 1), (79, .5), (77, .5), (74, 1), (71, 1), (74, 1), (72, .5), (74, .5), (76, .5), (77, .5), (76, .5), (74, .5), (72, .5), (71, .5), (69, 1), (76, 1), (69, 1), (None, 1)]
CB = ["Am", "G", "F", "E", "Am", "G", "E", "Am"]
CH = {"Am": (57, 60, 64), "E": (56, 59, 64), "Dm": (57, 62, 65), "C": (55, 60, 64), "G": (55, 59, 62), "F": (57, 60, 65)}
ROOT = {"Am": 45, "E": 40, "Dm": 38, "C": 36, "G": 43, "F": 41}
assert sum(d for _, d in A) == 32 and sum(d for _, d in B) == 32, (sum(d for _, d in A), sum(d for _, d in B))

def phrase(mel, ch, tof, b0, level, key, end=1e9):
    """level: dict of layer gains."""
    L = lambda n: level.get(n, 0); b = 0
    for m, d in mel:
        t0, t1 = tof(b0 + b), tof(b0 + b + d); dd = t1 - t0; b += d
        if m is None or t0 >= end: continue
        m += key
        if L("box"): add(box(m + 12), t0, L("box"), .15, .5); add(box(m), t0, L("box") * .4, -.2, .5)
        if L("str"):
            add(pluck(m, round(min(1.4, dd * 1.6), 2), 7000), t0, L("str"), -.18, .22)
            if L("trem") and d >= 1:
                n = max(2, int(dd / .085)); [add(pluck(m, .3, 5200), t0 + i * dd / n, L("str") * L("trem") * (.7 + .3 * (i % 2)), -.3, .2) for i in range(1, n)]
        if L("third"): add(pluck(m - (3 if (m - key) in (72, 76, 79, 67) else 4), .7, 4200), t0, L("third"), .3, .22)
        if L("lead"): add(reed(m, round(max(.09, dd * .92), 2)), t0, L("lead"), .22, .25)
        if L("oct"): add(pluck(m + 12, .5, 8000), t0, L("oct"), .35, .3)
    for i, c in enumerate(ch):
        for q in range(4):
            t0 = tof(b0 + i * 4 + q); bd = tof(b0 + i * 4 + q + 1) - t0
            if t0 >= end: continue
            r = ROOT[c] + key
            if L("bass") and q % 2 == 0: add(bass(r if q == 0 else (r + 7 if r < 41 else r - 5), round(bd * 1.7, 2)), t0, L("bass") * .72, 0, .05)
            if L("chord"): [add(reed(n + key, round(bd * .34, 2)), t0 + bd / 2, L("chord"), .35 - .2 * j, .2) for j, n in enumerate(CH[c])]
            if L("strum"): [add(pluck(n + key + 12, .35, 4500), t0 + bd / 2 + j * .012, L("strum"), .3, .2) for j, n in enumerate(CH[c])]
            if L("kick") and (q % 2 == 0 or L("four")): add(kick(), t0, L("kick") * .85, 0, .03)
            if L("clap") and q % 2 == 1: add(clap(), t0, L("clap"), .05, .25)
            if L("tamb"): [add(tamb(0), t0 + h * bd / 2, L("tamb") * (1 if h else .6), .4, .15) for h in (0, 1)]
            if q == 0 and L("choir"): d = round(tof(b0 + i * 4 + 4) - t0 + .3, 1); [add(voice(n + key + 12, d), t0, L("choir"), p, .6) for n, p in zip(CH[c], (-.6, 0, .6))]

# ---------------------------------------------------------------- arrangement
def slow(t0, spb): return lambda b: t0 + b * spb
t = tt(9.5); dr = sum(np.sin(2 * np.pi * hz(m) * t + i) * a for i, (m, a) in enumerate(((33, .5), (45, .35), (52, .22), (57, .12)))) * np.minimum(1, t / 3) * np.minimum(1, (9.5 - t) / 2.5); add(dr, 0, .12, 0, .4)
phrase(A[:10], [], slow(2.4, .78), 0, dict(box=.8), 0, 8.6)
row_at = lambda x: max([0] + [i for i, r in enumerate(S.R) if x >= r["t0"] - .3])
LEV = [dict(box=1.0, bass=.28)] + [dict(box=.35, str=.55, bass=.5, strum=.16)] * 2 + [dict(box=.2, str=.65, bass=.6, strum=.2, tamb=.35)] + [dict(str=.65, third=.3, bass=.6, strum=.2, tamb=.5, lead=.5)] * 2 + \
      [dict(str=.6, third=.3, bass=.65, chord=.7, tamb=.6, kick=.5, lead=.6)] * 2 + [dict(box=.5, str=.5, oct=.25, bass=.7, kick=.5, choir=.28, tamb=.4)] * 2 + \
      [dict(str=.7, trem=.4, third=.35, bass=.8, chord=.8, kick=.75, clap=.6, tamb=.7, lead=.6)] + [dict(str=.75, trem=.5, third=.4, oct=.25, bass=.85, chord=.9, kick=.85, clap=.75, tamb=.8, lead=.75)] * 3
KEY = [0] * 8 + [2] * 2 + [3] * 4
for p in range(0, bars, 8):
    mel, ch = (A, CA) if (p // 8) % 3 != 2 else (B, CB)
    for bar in range(0, 8, 2):                       # the layers change on two-bar lines
        if p + bar >= bars: break
        acc, ev = 0, []
        for m, d in mel:
            if bar * 4 <= acc < bar * 4 + 8: ev.append((m, d)) if ev or acc == bar * 4 else ev.extend([(None, acc - bar * 4), (m, d)])
            acc += d
        r = row_at(time_of((p + bar) * 4) + .05); up = np.interp(r, [0, 1, 5, 6, 8, 10, 13], [1, 1.5, 1.5, 1.15, 1.05, 1, 1.05]); phrase(ev, ch[bar:bar + 2], time_of, (p + bar) * 4, {n: g * up for n, g in LEV[r].items()}, KEY[r], FIN - .05)
# The one real second: a held breath, then everything, faster and faster, to the last card.
add(crash(), FIN, .5, 0, .6); [add(voice(m, 3.2), FIN + .1, .45, p, .7) for m, p in ((48, -.5), (55, 0), (64, .5))]
phrase(A[:5], [], slow(FIN + .5, .5), 0, dict(box=.9), 3)
t = tt(3.0); add(bp(rng.standard_normal(len(t)), 500, 5000) * (t / 3) ** 3 * .25, FIN, 1, 0, .4)
nb = 40; c = (C1 - C0); f = lambda b: C0 + c * (1 - (1 - b / nb) ** 1.0) if False else C0 + c * ((b / nb) * 1.28 - .28 * (b / nb) ** 2)   # accelerates backwards in b: later beats are closer
full = dict(str=.8, trem=.5, third=.45, oct=.35, bass=.95, chord=1.0, kick=.95, four=1, clap=.8, tamb=.9, lead=.95, choir=.42)
phrase(A, CA, f, 0, full, 5, C1 - .02); phrase(A[:10], CA[:2], f, 32, dict(full, choir=.6), 5, C1 - .02)
add(crash(), C0, .9, .1, .5); add(crash(), C1, 1.2, -.1, .7); add(kick(), C1, 1.4, 0, .3)
for m, p in ((38, 0), (50, -.3), (57, .3), (62, 0), (65, -.5), (69, .5), (74, .2)): add(pluck(m, 3.2, 6000), C1, .8, p, .6); add(voice(m + 12 if m < 50 else m, 5.0), C1, .5, p, .7)
phrase([(81, 1), (76, .5), (77, .5), (79, 1), (77, .5), (76, .5), (74, 1), (74, .5), (77, .5), (81, 1), (79, .5), (77, .5), (76, 1.5), (77, .5), (79, 1), (81, 1), (77, 1.4), (74, 1.6), (74, 4)], [], slow(C1 + 2.2, .5), 0, dict(box=.85), 0)
for m, p in ((38, 0), (50, -.3), (57, .3), (62, 0), (65, .4)): add(pluck(m, 3.0, 4500), HOLD + 5.05, .55, p, .6)

# ---------------------------------------------------------------- sounds
def sample(pat):
    out = []
    for f in sorted(glob.glob(os.path.join(AUD, pat))):
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float); out.append(x / (np.abs(x).max() + 1e-9))
    assert out, pat; return out
PLACE, DEAL, FLIP = sample("place_?.m4a"), sample("deal_?.m4a"), sample("flip_?.m4a")
pick = lambda L: L[rng.integers(len(L))]
def wood(f, d=.22): t = tt(d); return (sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * q) for r, a, q in ((1, 1, 28), (2.4, .5, 45), (4.1, .25, 80))) + bp(rng.standard_normal(len(t)), 800, 5000) * np.exp(-t * 160) * .8) * .5
def bell(f, d=3): t = tt(d); return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * q) for r, a, q in ((.5, .4, 1.1), (1, 1, 1.5), (1.19, .5, 2), (2, .6, 2.8), (2.74, .35, 4), (5.4, .15, 9))) * .25
def swish(d, a, b, g=.3): t = tt(d); return bp(rng.standard_normal(len(t)), a, b) * np.sin(np.pi * t / d) ** 2 * g
def boom(g=1.0): t = tt(1.8); return np.sin(2 * np.pi * (34 * t + 4 * (1 - np.exp(-t * 14)))) * np.exp(-t * 2.6) * g

for i in range(9): add(pick(FLIP), .5 + i * .58, .10 + .012 * i, .4 * np.sin(i), .5)                      # the first card falls
add(pick(PLACE), 5.6, .8, 0, .5); add(boom(.5), 5.6, 1, 0, .4)
for i, r in enumerate(S.R):
    t0 = r["t0"]; w = 330 / S.Q ** i
    if i: add(wood(w * 1.25), t0 + .03, .55, 0, .35); add(swish(.6, 500, 3000), t0 + .35, .5, -.3, .3); add(wood(w * .8), t0 + 1.1, .6, 0, .3); add(wood(w * 1.1), t0 + 1.33, .75, -.45, .4)
    L = S.hops(i)
    for j, (a, b, h0, h1) in enumerate(L):
        pan = {"A": -.6, "kong": -.4, "furl": -.4, "gotrue": -.3, "pgrest": .25, "pg": .5, "dyn": .4, "rt": .5, "apigw": .5, "iot": .5, "B": .65}.get(b, 0); storm = len(L) > 20 and 3 <= j < len(L) - 2
        if not storm or j % 2 == 0: add(pick(DEAL), h0, .20 if storm else .34, pan, .2)
        add(pick(PLACE), h1 - .02, .26 if storm else .5, pan, .25)
        if b == "rt": add(bell(1046), h1, .30, .5, .6)
        if b == "pg" and i in (1, 2): add(wood(1500, .1), h1, .12, .5, .2)
        if b in ("furl", "iot", "apigw"): add(box(88), h1, .25, pan, .7)
t0 = S.R[0]["t0"]
for i in range(8): add(wood(1900 if i % 2 else 1500, .08), t0 + 1.8 + i, .28, 0, .4)                        # the 1 s timer
add(bell(523, 4), S.hops(0)[1][2], .9, 0, .7); [add(pick(DEAL), S.hops(0)[1][2] + .07 * j, .4, .5 * (-1) ** j, .3) for j in range(6)]
for j in range(7): add(wood(260 + 40 * j), S.R[1]["t0"] + 2.0 + j * .2, .3, -.6 + .2 * j, .4)                # the town comes up
for j in (0, 1): x = S.R[3]["t0"] + 3.0 + j * .45; add(bell(2300, .8), x, .5, .4, .4); add(wood(700), x, .6, .4, .3); add(bell(1800, .5), x + .78, .35, .4, .4)
x = S.R[6]["t0"]; add(swish(1.1, 200, 1800, .5), x + 1.9, .8, 0, .4); add(boom(.8), x + 3.95, 1, 0, .4); add(bell(392, 3), x + 3.95, .5, 0, .7)
for j in range(6): add(wood(620 + 70 * j, .14), S.R[7]["t0"] + 2.4 + j * .16, .4, -.6 + .24 * j, .3)
x = S.R[8]["t0"]
for j in range(6): add(wood(300 - 25 * j), x + .2 + j * .08, .4, .5 - .2 * j, .4)
add(box(93), x + 3.6, .7, 0, .9); add(box(81), S.hops(8)[1][3], 1.0, 0, .9)
x = S.R[10]["t0"]
for j, d in enumerate((0, .35, .7, 1.1)): add(swish(.5, 300, 2500, .5), x + 2.0 + d, .7, (-.5, .5, .5, 0)[j], .3); add(wood(210 + 30 * j), x + 2.5 + d, .7, 0, .3)
add(boom(.85), x + 3.6, 1, 0, .4)
add(swish(1.8, 2500, 9000, .25), S.R[11]["t0"] + 2.6, .6, .2, .2)
for j in range(3): add(swish(.4, 900, 5000), S.R[12]["t0"] + 3.4 + j * .22, .5, .3, .3)
for j in range(2): add(bell(1568, .6), S.R[12]["t0"] + 4.25 + j * .25, .5, .1, .3)
n = 1500; u = np.sort(rng.random(n)); [add(pick(PLACE if j % 2 else DEAL), C0 + x * (C1 - C0), .05 + .07 * x, rng.uniform(-.9, .9), .15) for j, x in enumerate(u)]   # the riffle
for i in range(14): add(box(69 + [0, 3, 5, 7, 10, 12, 15, 17, 19, 22, 24, 27, 29, 31][i]), C1 + .2 + i * .09, .35, -.7 + .1 * i, .6)
add(wood(1500), HOLD + 2.45, .6, 0, .4); add(swish(2.2, 300, 3500, .4), HOLD + 2.8, .7, 0, .4); add(pick(PLACE), HOLD + 5.0, .9, 0, .6); add(boom(.8), HOLD + 5.05, 1, 0, .4)

# ---------------------------------------------------------------- room and master
n = int(2.4 * SR); e = np.exp(-np.arange(n) / SR * 2.9); ir = np.stack([lp(rng.standard_normal(n), 5200, 1) * e for _ in (0, 1)], 1); ir /= np.sqrt((ir ** 2).sum(0))
wet = np.stack([fftconvolve(hp(WET[:, c], 180), ir[:, c])[:N] for c in (0, 1)], 1)
mix = DRY + wet * .85; mix = np.stack([hp(mix[:, c], 28) for c in (0, 1)], 1)
mix /= np.percentile(np.abs(mix), 99.7); mix = np.tanh(mix * .95) / np.tanh(1.6) * .86
end = int(S.TOTAL * SR); mix[end - int(.8 * SR):end] *= np.linspace(1, 0, int(.8 * SR))[:, None]; mix = mix[:end]
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "loudnorm=I=-15:TP=-1.2:LRA=14", "-ar", str(SR), sys.argv[1]], input=mix.astype(np.float32).tobytes(), check=True)
print(f"bars {bars}, rms by 10 s:", [round(float(np.sqrt((mix[i:i + 10 * SR] ** 2).mean())), 3) for i in range(0, end, 10 * SR)])
