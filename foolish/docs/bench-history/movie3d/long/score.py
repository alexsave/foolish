"""The score and the sound effects of the long cut (STORYBOARD section 8).

    python3 long/score.py OUT.wav [--gen AUDIO_DIR] [--scene S07 [S08 ...]] [--stems DIR]

Without --scene the file is the whole film: stereo, 48 kHz, 24 bit, exactly story.LENGTH seconds.
With --scene the file is the range of those scenes (a test clip).
Every time comes from long/story.py. The tune is Korobeiniki; the instruments are those of ../score.py.
All randomness: score_inst.R, one seed (score_inst.SEED)."""
import argparse
import os
import subprocess
import sys

import numpy as np
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import fftconvolve, resample_poly, sosfilt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import story                                           # noqa: E402
import score_inst as I                                 # noqa: E402
import score_loud as LD                                # noqa: E402
from score_inst import SR, R, lp, hp                   # noqa: E402

DEFAULT_GEN = "/Users/alex/Dev/foolish/foolish/public/audio/gen"
SC = {s.id: s for s in story.SCENES}
FILM_LUFS = -16.0           # integrated loudness of the film
TP_LIMIT = -1.2             # true peak ceiling in dBFS (the target is under -1 dBTP)
FRAME = 1 / story.FPS
DUCK_TARGET = 4.0           # an effect must stand this many dB above the music in its own band
DUCK_MAX = 14.0             # the most that the music goes down for one effect, dB


def T(sid, off=0.0):
    return SC[sid].t0 + off


def E(sid, off=0.0):
    """The end of a scene, moved by off seconds."""
    return SC[sid].t0 + SC[sid].len + off


def snd(sid, name):
    """The times of the sounds with this name in a scene (film time), one for each repeat."""
    return [SC[sid].t0 + s.t + i * s.gap for s in SC[sid].sounds if s.name == name for i in range(s.n)]


# ---------------------------------------------------------------- the tune
# One phrase is 8 bars: (midi, beats). None is a rest. The tune and the chords are those of ../score.py.
A = [(76, 1), (71, .5), (72, .5), (74, 1), (72, .5), (71, .5), (69, 1), (69, .5), (72, .5), (76, 1), (74, .5), (72, .5), (71, 1.5), (72, .5), (74, 1), (76, 1), (72, 1), (69, 1), (69, 1), (None, 1),
     (None, .5), (74, 1), (77, .5), (81, 1), (79, .5), (77, .5), (76, 1.5), (72, .5), (76, 1), (74, .5), (72, .5), (71, 1), (71, .5), (72, .5), (74, 1), (76, 1), (72, 1), (69, 1), (69, 1), (None, 1)]
CA = ["E", "Am", "E", "Am", "Dm", "C", "E", "Am"]
B = [(69, .5), (72, .5), (76, 1), (76, .5), (77, .5), (76, 1), (74, .5), (71, .5), (67, 1), (74, .5), (76, .5), (74, 1), (72, .5), (69, .5), (65, 1), (72, .5), (74, .5), (72, 1), (71, .5), (72, .5), (71, .5), (68, .5), (64, 2),
     (69, .5), (72, .5), (76, 1), (81, .5), (79, .5), (76, 1), (79, .5), (77, .5), (74, 1), (71, 1), (74, 1), (72, .5), (74, .5), (76, .5), (77, .5), (76, .5), (74, .5), (72, .5), (71, .5), (69, 1), (76, 1), (69, 1), (None, 1)]
CB = ["Am", "G", "F", "E", "Am", "G", "E", "Am"]
CH = {"Am": (57, 60, 64), "E": (56, 59, 64), "Dm": (57, 62, 65), "C": (55, 60, 64), "G": (55, 59, 62), "F": (57, 60, 65)}
ROOT = {"Am": 45, "E": 40, "Dm": 38, "C": 36, "G": 43, "F": 41}
assert sum(d for _, d in A) == 32 and sum(d for _, d in B) == 32
PHRASES = {"A": (A, CA), "B": (B, CB)}


def take(mel, beats):
    """The first notes of a melody that fit in this many beats."""
    out, acc = [], 0.0
    for m, d in mel:
        if acc + d > beats + 1e-9:
            break
        out.append((m, d))
        acc += d
    return out


def notes_of(mel, b0=0.0, shift=0):
    out, b = [], b0
    for m, d in mel:
        if m is not None:
            out.append((b, m + shift, d))
        b += d
    return out


def clock(knots):
    """The beat clock. knots: [(film time, bpm)]. The result maps a beat number to a film time."""
    ts = [k[0] for k in knots]
    t = np.arange(ts[0], ts[-1] + 120, .005)
    bpm = np.interp(t, ts, [k[1] for k in knots])
    b = np.concatenate([[0], np.cumsum(bpm[:-1] / 60 * .005)])
    return lambda x: float(np.interp(x, b, t))


def flat(t0, spb):
    return lambda b: t0 + b * spb


# ---------------------------------------------------------------- the phrase engine
def play(cv, notes, chords, tof, level_at, key=0, end=1e9, lull=None):
    """notes: (beat, midi, beats). chords: (beat, name), one for each bar.
    level_at(t) gives the layer gains of the scene at t. lull(t) gives (melody factor, bass factor)."""
    lull = lull or (lambda t: (1.0, 1.0))
    for b, m, d in notes:
        t0, t1 = tof(b), tof(b + d)
        if t0 >= end or t0 > cv.t1 or t1 < cv.t0 - 4:
            continue
        L = level_at(t0)
        f = lull(t0)[0]
        if not f:
            continue
        g = lambda n: L.get(n, 0) * f
        dd, m = t1 - t0, m + key
        if g("box"):
            cv.add("music", I.box(m + 12), t0, g("box"), .15, .5)
            cv.add("music", I.box(m), t0, g("box") * .4, -.2, .5)
        if g("str"):
            cv.add("music", I.pluck(m, round(min(1.4, dd * 1.6), 2), 7000), t0, g("str"), -.18, .22)
            if L.get("trem") and d >= 1:
                n = max(2, int(dd / .085))
                for i in range(1, n):
                    cv.add("music", I.pluck(m, .3, 5200), t0 + i * dd / n, g("str") * L["trem"] * (.7 + .3 * (i % 2)), -.3, .2)
        if g("third"):
            cv.add("music", I.pluck(m - (3 if (m - key) in (72, 76, 79, 67) else 4), .7, 4200), t0, g("third"), .3, .22)
        if g("lead"):
            cv.add("music", I.reed(m, round(max(.09, dd * .92), 2)), t0, g("lead"), .22, .25)
        if g("organ"):
            cv.add("music", I.organ(m, round(max(.09, dd * .95), 2)), t0, g("organ"), .1, .3)
        if g("oct"):
            cv.add("music", I.pluck(m + 12, .5, 8000), t0, g("oct"), .35, .3)
    for b, c in chords:
        for q in range(4):
            t0 = tof(b + q)
            if t0 >= end or t0 > cv.t1 or t0 < cv.t0 - 4:
                continue
            bd = tof(b + q + 1) - t0
            L = level_at(t0)
            f, fb = lull(t0)
            g = lambda n: L.get(n, 0) * f
            r = ROOT[c] + key
            if L.get("bass") and q % 2 == 0 and fb:
                cv.add("music", I.bass(r if q == 0 else (r + 7 if r < 41 else r - 5), round(bd * 1.7, 2)), t0, L["bass"] * fb * .72, 0, .05)
            if g("chord"):
                for j, n in enumerate(CH[c]):
                    cv.add("music", I.reed(n + key, round(bd * .34, 2)), t0 + bd / 2, g("chord"), .35 - .2 * j, .2)
            if g("strum"):
                for j, n in enumerate(CH[c]):
                    cv.add("music", I.pluck(n + key + 12, .35, 4500), t0 + bd / 2 + j * .012, g("strum"), .3, .2)
            if g("kick") and (q % 2 == 0 or L.get("four")):
                cv.add("music", I.kick(), t0, g("kick") * .85, 0, .03)
            if g("clap") and q % 2 == 1:
                cv.add("music", I.clap(), t0, g("clap"), .05, .25)
            if g("tamb"):
                for h in (0, 1):
                    cv.add("music", I.tamb(0), t0 + h * bd / 2, g("tamb") * (1 if h else .6), .4, .15)
            if q == 0 and g("choir"):
                d = round(tof(b + 4) - t0 + .3, 1)
                for n, p in zip(CH[c], (-.6, 0, .6)):
                    cv.add("music", I.voice(n + key + 12, d), t0, g("choir"), p, .6)


def chord_hit(cv, t, key, size, name="Am"):
    """The ending chord of a section. size is 1 (soft) to 3 (large)."""
    cv.add("music", I.bass(ROOT[name] + key - 12 if size > 1 else ROOT[name] + key, 3.5), t, .8 * size / 2, 0, .1)
    for j, n in enumerate(CH[name] + (CH[name][0] + 12,)):
        cv.add("music", I.reed(n + key, 2.4 + .6 * size), t, .5, -.4 + .27 * j, .4)
        cv.add("music", I.box(n + key + 12), t + .01 * j, .45, .3 - .2 * j, .6)
        if size > 1:
            cv.add("music", I.pluck(n + key, 2.4, 5000), t, .5, -.3 + .2 * j, .5)
    if size > 1:
        cv.add("music", I.crash(), t, .35 * size / 2, .1, .5)
        cv.add("music", I.kick(), t, .8, 0, .3)
        for n, p in zip(CH[name], (-.6, 0, .6)):
            cv.add("music", I.voice(n + key + 12, 4.5), t, .3 * size / 2, p, .7)


# ---------------------------------------------------------------- layers of each scene
# Layer gains. The leveling stage of the mix sets the loudness of each scene, so these set the balance inside a scene.
LEV = {}
LEV["S04"] = dict(box=.95, bass=.55)
LEV["S05"] = dict(lead=1.0, chord=.7, bass=1.0)
LEV["S06"] = dict(str=.65, lead=.45, bass=.7, chord=.4)
LEV["S07"] = dict(str=.65, lead=.45, bass=.7, chord=.45, tamb=.4)
LEV["S08"] = dict(str=.65, lead=.5, bass=.72, chord=.5, tamb=.5, kick=.3)
LEV["S09"] = dict(str=.7, trem=.4, third=.3, bass=.7, strum=.2, tamb=.5, kick=.4)
LEV["S10"] = dict(str=.7, trem=.45, third=.35, bass=.75, strum=.22, tamb=.55, kick=.45, clap=.3)
LEV["S11"] = dict(str=.75, trem=.5, third=.4, bass=.8, strum=.25, tamb=.55, kick=.5, clap=.4)
LEV["S12"] = dict(box=.6, oct=.35, choir=.2, strum=.14, bass=.55)
LEV["S13"] = dict(box=.6, oct=.4, choir=.24, strum=.16, bass=.6, tamb=.25)
LEV["S14"] = dict(str=.7, trem=.4, third=.35, bass=.8, chord=.8, kick=.75, clap=.6, tamb=.7, lead=.55)
LEV["S15"] = dict(str=.72, trem=.45, third=.36, bass=.82, chord=.82, kick=.8, clap=.65, tamb=.75, lead=.6)
LEV["S16"] = dict(str=.75, trem=.5, third=.4, oct=.25, bass=.85, chord=.9, kick=.85, clap=.75, tamb=.8, lead=.7)
LEV["S17"] = dict(str=.8, trem=.5, third=.45, oct=.3, bass=.9, chord=1.0, kick=.9, clap=.8, tamb=.85, lead=.8, choir=.2)
LEV["I01"] = dict(box=.75, strum=.22, bass=.35, tamb=.2)
for i in (18, 19, 20):
    LEV["S%d" % i] = dict(box=.85, bass=.6)


def level_at(t):
    for s in story.SCENES:
        if s.t0 <= t < s.t0 + s.len:
            L = dict(LEV.get(s.id, {}))
            if s.id == "S12" and t < s.t0 + 12:         # airy: no bass in the first 12 s
                L.pop("bass", None)
            return L
    return {}


def lull_of(scene_ids):
    """Where the melody rests: in the build cards, under dense effect runs, and between the trips of S05.
    Returns a function t -> (melody factor, bass factor)."""
    wins = []
    for sid in scene_ids:
        s = SC[sid]
        if s.card:
            wins.append((s.t0 + s.card.t0 - .3, s.t0 + s.card.t1 + .2, 0.0, .55))
        for x in s.sounds:
            if x.n >= 4 and x.name not in ("clockwork", "tick", "organ slow", "organ fast"):
                wins.append((s.t0 + x.t - .3, s.t0 + x.t + (x.n - 1) * x.gap + .6, 0.0, .7))
        run = []                                       # single sounds in a close run (the card deal of I01) rest the melody like one long run
        for x in sorted(s.sounds, key=lambda y: y.t) + [None]:
            if run and (x is None or x.name != run[-1].name or x.n != 1 or x.t - run[-1].t > .5):
                if len(run) >= 8:
                    wins.append((s.t0 + run[0].t - .6, s.t0 + run[-1].t + .6, 0.0, .4))
                run = []
            if x is not None and x.n == 1:
                run.append(x)
        if sid == "S05":
            for h in s.hops:
                wins.append((s.t0 + h.t0 - .5, s.t0 + h.t1 + 1.1, 0.0, .5))
    wins.sort()

    def lull(t):
        for a, b, fm, fb in wins:
            if a <= t < b:
                return fm, fb
            if a > t:
                break
        return 1.0, 1.0
    return lull


# ---------------------------------------------------------------- sections
def group(cv, a, b, knots, key, plan, scenes, cadence=1):
    """A run of phrases from film time a to b with one tempo map (knots: [(time, bpm)]).
    The last phrase stops on a two-bar line, then the ending chord of size `cadence` (0 for none)."""
    tof = clock([(a, knots[0][1])] + knots[1:])
    lull = lull_of(scenes)
    stop = b - (2.6 if cadence else .3)
    p = 0
    while True:
        mel, ch = PHRASES[plan[p % len(plan)]]
        b0 = p * 32
        if tof(b0) >= stop - 3.0:
            end_t = tof(b0)
            break
        lines = 0
        for bar in range(0, 8, 2):
            if tof(b0 + bar * 4 + 8) > stop:
                break
            lines += 1
        lim = lines * 8
        notes = [(bb, m, d) for bb, m, d in notes_of(mel, b0) if bb < b0 + lim]
        chords = [(b0 + 4 * i, c) for i, c in enumerate(ch) if 4 * i < lim]
        play(cv, notes, chords, tof, level_at, key, 1e9, lull)
        if lines < 4:
            end_t = tof(b0 + lim)
            break
        p += 1
    if cadence:
        chord_hit(cv, end_t, key, cadence)


def bed(cv, a, b, key, g=.035):
    """A low room tone under a stretch of the film: three sine tones that breathe slowly. It holds the quiet stretches together."""
    n = int((b - a) * SR)
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * I.hz(m + key) * t + i * 2.1) * w for i, (m, w) in enumerate(((33, .6), (45, .4), (52, .25))))
    x = x * (.75 + .25 * np.sin(2 * np.pi * .08 * t)) * np.minimum(1, t / 2.5) * np.minimum(1, (b - a - t) / 2.5)
    cv.add("music", x, a, g, 0, .4)


# the stretches of the room tone: (first scene, last scene, key, gain)
BEDS = [("S01", "S03", 0, .035), ("S04", "S04", 0, .035), ("S05", "S11", 0, .035), ("S12", "S13", 2, .035), ("S14", "S17", 3, .035),
        ("I01", "I01", 0, .035), ("S18", "S20", -3, .035), ("S21", "S21", 0, .05), ("S22", "S23", 5, .035)]


def sections(cv):
    """The music of the whole film, section by section (STORYBOARD section 8)."""
    for first, last, key, g in BEDS:
        bed(cv, T(first) - 2.0 if first != "S01" else T(first), E(last) + 2.0, key, g)
    # ---- Act I: the music box alone, then the barrel organ
    box_only = {"box": .8}
    play(cv, notes_of(take(A, 8)), [], flat(T("S01", 5.0), 1.25), lambda t: box_only, 0)              # the first phrase at half speed
    play(cv, notes_of(take(A[10:], 4)), [], flat(T("S01", 19.6), 1.0), lambda t: {"box": .6}, 0)
    box_soft = {"box": .75, "bass": .3}
    play(cv, notes_of(A), [(4 * i, c) for i, c in enumerate(CA)], flat(T("S02", 1.5), 5 / 6), lambda t: box_soft, 0, E("S02", -9.0))
    play(cv, notes_of(take(B, 8.5)), [], flat(T("S02", 33.0), 5 / 6), lambda t: {"box": .6}, 0)
    # S03: the barrel organ plays the tune slowly, then fast, then at 72
    og = {"organ": .85, "box": .3}
    play(cv, notes_of(take(A, 8)), [], flat(snd("S03", "organ slow")[0], .9), lambda t: og, 0)
    play(cv, notes_of(A), [], flat(snd("S03", "organ fast")[0], .28), lambda t: dict(og, box=0), 0)
    play(cv, notes_of(take(B, 8)), [(0, "Am"), (4, "G")], flat(T("S03", 25.0), .8), lambda t: dict(og, bass=.6), 0)
    chord_hit(cv, E("S03", -2.7), 0, 3)
    # ---- Act II: M0, a music box and a bass
    group(cv, T("S04", .5), E("S04"), [(T("S04"), 84), (E("S04"), 84)], 0, ["A", "B"], ["S04"], 1)
    # ---- Act III: the rented town
    group(cv, T("S05", .5), E("S05"), [(T("S05"), 76), (E("S05"), 76)], 0, ["A", "B", "A"], ["S05"], 1)
    group(cv, T("S06", .3), E("S08"), [(T("S06"), 88), (T("S07"), 96), (T("S08"), 100), (E("S08"), 100)], 0, ["A", "B", "A"], ["S06", "S07", "S08"], 1)
    group(cv, T("S09", .3), E("S11"), [(T("S09"), 104), (T("S10"), 112), (E("S11"), 112)], 0, ["B", "A", "B"], ["S09", "S10", "S11"], 3)
    # ---- Act IV: key up 2, airy
    group(cv, T("S12", .3), E("S13"), [(T("S12"), 116), (T("S13"), 124), (E("S13"), 124)], 2, ["B", "A"], ["S12", "S13"], 2)
    # ---- Act V: key up 3, the full band, faster and faster
    group(cv, T("S14", .3), E("S17"), [(T("S14"), 132), (T("S15"), 144), (T("S16"), 152), (T("S17"), 160), (E("S17"), 160)], 3, ["A", "A", "B", "A"], ["S14", "S15", "S16", "S17"], 3)
    # ---- I01, the iMessage interlude: lighter than the acts around it
    group(cv, T("I01", .5), E("I01"), [(T("I01"), 96), (E("I01"), 96)], 0, ["A", "B"], ["I01"], 1)
    # ---- Act VI: half time, a music box, a bass and the clock (the ticks come from story.py)
    group(cv, T("S18", .6), E("S20"), [(T("S18"), 80), (E("S20"), 80)], -3, ["B", "A", "B"], ["S18", "S19", "S20"], 2)
    # S21: one held accordion note, then silence and a thin drone; the falling notes come from story.py
    t0 = snd("S21", "accordion note")[0]
    cv.add("music", I.held(45, 9.0, 1.6, 3.0), t0, .9, 0, .5)
    cv.add("music", I.held(57, 9.0, 2.2, 3.0), t0 + .3, .5, .2, .5)
    # ---- Act VII: the finale of the short cut
    finale(cv)


def finale(cv):
    """S22 and S23: the held breath, the accelerando, the last chord, the music box (score.py of the short cut)."""
    fin = snd("S22", "held chord")[0]
    c0, c1 = snd("S22", "accelerando")[0], snd("S22", "final chord")[0]
    for m, p in ((48, -.5), (55, 0), (64, .5)):
        cv.add("music", I.voice(m, 3.4), fin, .3, p, .7)
    t = I.tt(3.6)
    cv.add("music", I.bp(R("swell").standard_normal(len(t)), 500, 5000) * (t / 3.6) ** 3 * .25, fin, 1, 0, .4)
    nb = 40
    f = lambda b: c0 + (c1 - c0) * ((b / nb) * 1.28 - .28 * (b / nb) ** 2)       # later beats are closer
    full = dict(str=.8, trem=.5, third=.45, oct=.35, bass=.95, chord=1.0, kick=.95, four=1, clap=.8, tamb=.9, lead=.95, choir=.42)
    play(cv, notes_of(A), [(4 * i, c) for i, c in enumerate(CA)], f, lambda t: full, 5, c1 - .02)
    play(cv, notes_of(A[:10], 32), [(32 + 4 * i, c) for i, c in enumerate(CA[:2])], f, lambda t: dict(full, choir=.6), 5, c1 - .02)
    cv.add("music", I.crash(), c0, .9, .1, .5)
    cv.add("music", I.crash(), c1, 1.2, -.1, .7)
    cv.add("music", I.kick(), c1, 1.4, 0, .3)
    for m, p in ((38, 0), (50, -.3), (57, .3), (62, 0), (65, -.5), (69, .5), (74, .2)):
        cv.add("music", I.pluck(m, 3.2, 6000), c1, .8, p, .6)
        cv.add("music", I.voice(m + 12 if m < 50 else m, 5.0), c1, .5, p, .7)
    for m, p in ((45, -.3), (57, 0), (64, .3)):                    # the final chord rings through the orbit of S22
        cv.add("music", I.held(m, 14.0, .5, 9.0), c1, .45, p, .6)
    # the riffle of cards under the accelerando
    smp = SAMPLES()
    rg = R("riffle")
    u = np.sort(rg.random(1500))
    for j, x in enumerate(u):
        L = smp["place"] if j % 2 else smp["deal"]
        cv.add("sfx", L[rg.integers(len(L))], c0 + x * (c1 - c0), .05 + .07 * x, rg.uniform(-.9, .9), .15)
    # the music box phrases: slow, at the end of S22 and at the start of S23
    mb = snd("S22", "music box")[0]
    play(cv, notes_of(A[:5]), [], flat(mb, .9), lambda t: {"box": .8}, 3)
    mb2 = snd("S23", "music box")[0]
    play(cv, notes_of(A[5:10]), [], flat(mb2, .9), lambda t: {"box": .6}, 3)
    # the tune's last phrase, then the last chord
    last = [(81, 1), (76, .5), (77, .5), (79, 1), (77, .5), (76, .5), (74, 1), (74, .5), (77, .5), (81, 1), (79, .5), (77, .5), (76, 1.5), (77, .5), (79, 1), (81, 1), (77, 1.4), (74, 1.6), (74, 4)]
    play(cv, notes_of(last), [], flat(T("S23", 8.0), .5), lambda t: {"box": .85}, 0)
    lc = snd("S23", "last chord")[0]
    for m, p in ((38, 0), (50, -.3), (57, .3), (62, 0), (65, .4)):
        cv.add("music", I.pluck(m, 3.0, 4500), lc, .55, p, .6)
    for m, p in ((50, -.4), (57, 0), (65, .4)):
        cv.add("music", I.voice(m + 12, 3.0), lc, .25, p, .7)


_smp = {}


def SAMPLES():
    if not _smp:
        for k in ("place", "deal", "pass", "sweep"):
            _smp[k] = I.sample_dir(ARGS.gen, k + "_?.m4a")
    return _smp


# ---------------------------------------------------------------- sound effects
def pick(lst, *key):
    return lst[R("pick", *key).integers(len(lst))]


PAN_TO = {"A": -.6, "kong": -.4, "furl": -.4, "gotrue": -.3, "pgrest": .25, "postgrest": .25, "pg": .5, "postgres": .5, "dyn": .4, "rt": .5, "realtime": .5, "apigw": .5, "iot": .5, "B": .65}
SLOW = {"bellows", "air", "whoosh", "wheel", "reel", "broom", "pen", "paper", "rising run", "beads roll"}   # the sound grows after its start
# rising scale of the 'note' of the build card, the 'rising run' and the 'falling note' (A minor pentatonic)
NOTE_UP = (81, 84, 86, 88, 91)
RUN = (72, 74, 76, 79, 81, 84, 86, 88, 91)
FALL = (69 + 31, 69 + 29, 69 + 27, 69 + 24, 69 + 22, 69 + 19, 69 + 17, 69 + 15, 69 + 12, 69 + 10, 69 + 7, 69 + 5, 69 + 3, 69)


def fx(cv, sid, name, t, i, n):
    """One sound of one event. Every name has one sound; the repeat index i only picks a pitch where the story asks for a run."""
    s = SC[sid]
    S = SAMPLES()
    add = lambda x, g, pan=0.0, wet=.2, dt=0.0: cv.add("sfx", x, t + dt, g, pan, wet)
    k = (sid, name, round(t, 3), i)
    if name == "trip":
        pan = 0.0
        for h in s.hops:
            if abs(s.t0 + h.t1 - t) < .02:
                pan = PAN_TO.get(h.to, 0.0)
        add(I.wood(880), .5, pan, .3)
    elif name == "bell":
        add(I.bell(1320), .3, .5, .6)
    elif name == "stamp":
        add(I.stamp(), 1.8, 0, .4)
    elif name == "padlock":
        add(I.wood(440), .6, -.2, .3)
        add(I.wood(330), .6, -.2, .3, .04)
    elif name == "dial":
        for j in range(5):
            add(I.wood(2200, .05), .35, .3, .2, j * .03)
    elif name == "buzz":
        add(I.buzz(), .8, 0, .2)
    elif name == "block":
        add(I.bell(4200, .08), .35, .2 * np.sin(i), .15)
    elif name == "tick":
        add(I.wood(1760, .05), .8, 0, .15)
    elif name == "chime":
        add(I.bell(1760, 2.5), .3, -.1, .6)
        add(I.bell(2640, 2.5), .3, .1, .6)
    elif name == "pop":
        add(I.pop(), .8, 0, .3)
    elif name == "card fan":
        add(pick(S["sweep"], k), .6, 0, .3)
    elif name == "card play":
        add(pick(S["pass"], k), .7, 0, .3)
    elif name == "card place":
        add(pick(S["place"], k), .8, 0, .4)
    elif name == "card deal":
        add(pick(S["deal"], k), .7, .5 * (-1) ** i, .3)
    elif name == "knock":
        add(I.wood(300, .2), .8, 0, .3)
    elif name == "thud":
        add(I.boom(.9), 1.0, 0, .3)
    elif name == "paper":
        add(I.swish(.3, 2500, 9000, .5), 1.0, .2, .2)
    elif name == "pen":
        add(I.pen(), 1.0, .3, .2)
    elif name == "book":
        add(I.wood(150, .25), .9, 0, .3)
        add(I.boom(.3)[:int(.15 * SR)], .8, 0, .2)
    elif name == "step":
        add(I.wood(200, .1), .6, -.3 + .12 * i, .3)
    elif name == "board flat":
        add(I.wood(520, .15), .6, -.4 + .27 * i, .3)
    elif name == "wheel":
        add(I.wheel(), 2.4, -.2, .3)
    elif name == "turnstile":
        add(I.wood(700, .06), .5, .1, .25)
        add(I.wood(470, .09), .5, .1, .25, .02)
    elif name == "punch":
        add(I.punch(), 1.2, .4, .15)
    elif name == "broom":
        add(I.swish(.7, 600, 3500, .5), 1.0, -.2, .2)
    elif name == "clatter":
        add(I.clatter(), .7, 0, .3)
    elif name == "glass":
        add(I.bell(3100, 1.4), .3, .3, .5)
    elif name == "whoosh":
        add(I.swish(.5, 300, 4500, .5), 1.0, .3, .3)
    elif name == "reel":
        add(I.reel(), .9, -.2, .2)
    elif name == "low note":
        add(I.bass(33, 3.5), 1.2, 0, .4)
    elif name == "air":
        add(I.rush(4.2), .9, 0, .4)
    elif name == "beads roll":
        rg = R("beads", sid, round(t, 2))
        tt_ = 0.0
        for j in range(18):
            add(I.wood(1100, .05), .3 * rg.uniform(.7, 1), -.3 + .6 * j / 18, .2, tt_)
            tt_ += .075 * (1 - j / 26)
    elif name == "wood roll":
        add(I.wood(1300, .05), .28, 0, .25)
    elif name == "wood":
        add(I.wood(1200, .1), .4, 0, .2)
    elif name == "bellows":
        add(I.bellows(), .8, 0, .3)
    elif name == "clockwork":
        add(I.wood(2600, .03), .7, 0, .1)
    elif name == "note":
        add(I.box(NOTE_UP[i % 5]), .5, -.4 + .2 * i, .5)
    elif name == "falling note":
        add(I.box(FALL[i % 14]), .35, -.7 + .1 * i, .6)
    elif name == "music box" and sid == "S01":
        add(I.box(88), .5, 0, .6)
    elif name in ("music box", "accordion note", "organ slow", "organ fast", "held chord", "accelerando", "final chord", "last chord"):
        return False        # played by the music plan at this time
    else:
        raise KeyError(name)
    return True


def rising_run(cv, sid, t, g=.35):
    for j, m in enumerate(RUN):
        cv.add("sfx", I.box(m), t + j * .13, g, -.5 + .12 * j, .5)


def effects(cv, scene_ids):
    seen = set()
    for sid in scene_ids:
        s = SC[sid]
        stamps = [s.t0 + x.t for x in s.sounds if x.name == "stamp"]
        for x in s.sounds:
            for i in range(x.n):
                t = s.t0 + x.t + i * x.gap
                if (x.name, round(t, 4)) in seen:                  # two equal sounds at one time are one sound
                    cv.dropped.append((sid, x.name, t, "same sound at the same time"))
                    continue
                seen.add((x.name, round(t, 4)))
                if x.name == "trip" and any(abs(t - a) < FRAME for a in stamps):
                    cv.dropped.append((sid, x.name, t, "the stamp of KEEP is on the same event"))
                    continue
                if x.name == "rising run":
                    rising_run(cv, sid, t)
                    cv.events.append((t, x.name, sid))
                    continue
                if fx(cv, sid, x.name, t, i, x.n):
                    cv.events.append((t, x.name, sid))


# ---------------------------------------------------------------- mix
def room_ir():
    n = int(2.4 * SR)
    rg = R("room")
    e = np.exp(-np.arange(n) / SR * 2.9)
    ir = np.stack([lp(rg.standard_normal(n), 5200, 1) * e for _ in (0, 1)], 0)
    return ir / np.sqrt((ir ** 2).sum(1, keepdims=True))


def reverb(cv, bus, ir):
    """dry + .85 * (the wet send through the room), in blocks."""
    out = cv.dry[bus].copy()
    w = sosfilt(I.butter(2, 180, "high", fs=SR, output="sos"), cv.wet[bus], axis=1)
    B = 20 * SR
    for a in range(0, cv.n, B):
        blk = w[:, a:a + B]
        if not np.any(blk):
            continue
        for c in (0, 1):
            y = fftconvolve(blk[c], ir[c]).astype(np.float32) * .85
            m = min(len(y), cv.n - a)
            out[c, a:a + m] += y[:m]
    return out


def band_power(x, f0, f1):
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x)), 8192)) ** 2
    fr = np.fft.rfftfreq(8192, 1 / SR)
    return float(sp[(fr >= f0) & (fr <= f1)].sum()) + 1e-20


def event_window(cv, t, name):
    a = int(round((t - cv.t0) * SR))
    if name == "air":
        a += int(3.5 * SR)
        return a, a + 4096 * 3
    if name in SLOW:
        a += int(.15 * SR)
        return a, a + 4096 * 3
    return a, a + 4096


def duck_need(cv, M, X, events):
    """For each event: the dB by which the music must go down so that the effect stands DUCK_TARGET dB above it in the effect's own band."""
    need = []
    for t, name, sid in events:
        a, b = event_window(cv, t, name)
        if a < 0 or b > cv.n:
            need.append(0.0)
            continue
        fx_ = X[:, a:b].sum(0)
        fm = M[:, a:b].sum(0)
        px = np.abs(np.fft.rfft(fx_ * np.hanning(len(fx_)), 8192)) ** 2
        fr = np.fft.rfftfreq(8192, 1 / SR)
        pk = fr[np.argmax(px * (fr > 120))]
        f0, f1 = pk / 1.5, pk * 1.5
        d = 10 * np.log10(band_power(fx_, f0, f1) / band_power(fm, f0, f1))
        need.append(float(np.clip(DUCK_TARGET - d, 0, DUCK_MAX if name != "clockwork" else 6.0)))
    return need


def duck_curve(cv, events, need):
    """A gain in dB (zero or below) for the music, at 1 kHz, then at the sample rate."""
    ctl = np.zeros(int(cv.n / SR * 1000) + 2)
    for (t, name, sid), d in zip(events, need):
        if d <= 0:
            continue
        i = int((t - cv.t0) * 1000)
        if i < 0 or i >= len(ctl):
            continue
        hold = 160 if name not in SLOW else 600
        seg = np.concatenate([np.linspace(0, d, 26)[1:], np.full(hold, d), np.linspace(d, 0, 361)[1:]])
        a = max(0, i - 25)
        seg = seg[a - (i - 25):]
        ctl[a:a + len(seg)] = np.maximum(ctl[a:a + len(seg)], seg[:len(ctl) - a])
    return ctl


def apply_curve(ctl, n, sign=-1):
    g = 10 ** (sign * ctl / 20)
    return np.interp(np.arange(n) / SR * 1000, np.arange(len(g)), g).astype(np.float32)


# the loudness of each scene relative to the film target, dB (a high number is a loud scene)
REL = dict(S01=-3, S02=-4, S03=0, S04=-3, S05=-3, S06=-2, S07=-3, S08=-2, S09=-3, S10=-3, S11=0, S12=-2, S13=-1, S14=-2, S15=-2, S16=-2, S17=1, I01=-4,
           S18=-4, S19=-4, S20=-3, S21=-9, S22=1, S23=-1)


def level_curve(cv, mix, scene_ids):
    """One gain for each scene so that its loudness is FILM_LUFS + REL (at most 5 dB of change), with 1.5 s ramps."""
    kx, ky, gains = [], [], {}
    for sid in scene_ids:
        s = SC[sid]
        a, b = int((s.t0 - cv.t0) * SR), int((s.t0 + s.len - cv.t0) * SR)
        L = LD.mean_loudness(mix[:, a:b])
        g = float(np.clip(FILM_LUFS + REL[sid] - L, -5, 5))
        gains[sid] = (L, g)
        kx += [s.t0 + .75, s.t0 + s.len - .75]
        ky += [g, g]
    t = cv.t0 + np.arange(cv.n) / SR
    return (10 ** (np.interp(t, kx, ky) / 20)).astype(np.float32), gains


def tp_env(x):
    """The largest true-peak value of the two channels at each sample (4 times oversampling), in blocks."""
    out = np.zeros(x.shape[1], np.float32)
    B = 10 * SR
    for a in range(0, x.shape[1], B):
        blk = x[:, max(0, a - 256):a + B + 256].astype(np.float64)
        y = resample_poly(blk, 4, 1, axis=1)
        e = np.abs(y).reshape(2, -1, 4).max(2).max(0)
        lo = a - max(0, a - 256)
        out[a:a + B] = e[lo:lo + min(B, x.shape[1] - a)]
    return out


def limit(x, thr):
    """A look-ahead limiter on the true peak: the gain never goes above thr / true peak."""
    env = tp_env(x)
    need = np.minimum(1.0, thr / np.maximum(env, 1e-9)).astype(np.float32)
    w = int(.003 * SR) * 2 + 1
    g = uniform_filter1d(minimum_filter1d(need, w), w)
    return x * g


def render(scene_ids, whole):
    t0 = SC[scene_ids[0]].t0
    t1 = SC[scene_ids[-1]].t0 + SC[scene_ids[-1]].len
    cv = I.Canvas(t0, t1, 4.0)
    cv.dropped = []
    sections(cv)
    effects(cv, scene_ids)
    ir = room_ir()
    M = reverb(cv, "music", ir)
    X = reverb(cv, "sfx", ir)
    cv.dry = cv.wet = None
    need = [0.0] * len(cv.events)
    for _ in range(2):                                     # the music goes down under the effects; the second pass fixes what is left
        dn = duck_need(cv, M * apply_curve(duck_curve(cv, cv.events, need), cv.n), X, cv.events)
        need = [a + b for a, b in zip(need, dn)]
        need = [min(a, DUCK_MAX) for a in need]
    Md = M * apply_curve(duck_curve(cv, cv.events, need), cv.n)
    mix = Md + X
    del M
    n = int(round((t1 - t0) * SR))
    lv, gains = level_curve(cv, mix, scene_ids)
    mix = (mix * lv)[:, :n]
    Md, X = (Md * lv)[:, :n], (X * lv)[:, :n]
    for c in (0, 1):                                       # a gentle high pass against rumble
        mix[c] = sosfilt(I.butter(2, 28, "high", fs=SR, output="sos"), mix[c])
    # one gain for the whole range: the film at FILM_LUFS integrated, a clip at the level that the film would have
    gdb = 0.0
    if whole:
        gdb = FILM_LUFS - LD.integrated(mix)
    for _ in range(3):
        y = limit(mix * np.float32(10 ** (gdb / 20)), 10 ** (-1.4 / 20))
        if whole:
            err = FILM_LUFS - LD.integrated(y)
            if abs(err) < .05:
                break
            gdb += err
        else:
            break
    y[:, :int(.005 * SR)] *= np.linspace(0, 1, int(.005 * SR))
    if whole:
        y[:, -int(.03 * SR):] *= np.linspace(1, 0, int(.03 * SR))        # the film ends in black: 30 ms against a click
    k = np.float32(10 ** (gdb / 20))
    return y, dict(cv=cv, gain_db=gdb, music=Md * k, sfx=X * k, scene_gains=gains, need=need, t0=t0, t1=t1)


def write_wav(path, y):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", "-ar", str(SR), path],
                   input=np.ascontiguousarray(y.T).astype(np.float32).tobytes(), check=True)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--gen", default=DEFAULT_GEN, help="folder of the game's card samples (public/audio/gen)")
    ap.add_argument("--scene", nargs="*", help="scene ids; the file holds only their range")
    ap.add_argument("--stems", help="folder for the music and effect stems of the range")
    global ARGS
    ARGS = ap.parse_args(argv)
    ids = ARGS.scene or [s.id for s in story.SCENES]
    order = [s.id for s in story.SCENES]
    ids = sorted(ids, key=order.index)
    y, info = render(ids, whole=not ARGS.scene)
    write_wav(ARGS.out, y)
    if ARGS.stems:
        os.makedirs(ARGS.stems, exist_ok=True)
        write_wav(os.path.join(ARGS.stems, "music.wav"), info["music"])
        write_wav(os.path.join(ARGS.stems, "sfx.wav"), info["sfx"])
    print(f"{ARGS.out}: {y.shape[1] / SR:.3f} s, gain {info['gain_db']:+.2f} dB, {len(info['cv'].events)} effects, {len(info['cv'].dropped)} dropped")
    for d in info["cv"].dropped:
        print("  dropped", d)


if __name__ == "__main__":
    main(sys.argv[1:])
