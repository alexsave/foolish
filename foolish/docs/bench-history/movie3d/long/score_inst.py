"""Instruments, the one random source and the canvas of the long score.
The instruments come from ../score.py (the short cut); that file is not changed.
All randomness: the function R(*key) below, seeded by SEED.
Each instrument draws from its own generator, keyed by its name and arguments,
so a note sounds the same in a test clip of one scene and in the whole film."""
import glob
import os
import subprocess
import zlib

import numpy as np
from scipy.signal import butter, lfilter, sosfilt

SR = 48000
SEED = 0x5eed      # the one seed; change this line and every draw changes


def R(*key):
    """A generator for one key. The same key gives the same numbers in every run."""
    return np.random.default_rng([SEED, zlib.crc32(repr(key).encode())])


def tt(d):
    return np.arange(int(d * SR)) / SR


def lp(x, f, o=2):
    return sosfilt(butter(o, min(f, SR * .45), fs=SR, output="sos"), x)


def hp(x, f, o=2):
    return sosfilt(butter(o, f, "high", fs=SR, output="sos"), x)


def bp(x, a, b):
    return sosfilt(butter(2, [a, b], "band", fs=SR, output="sos"), x)


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


memo = {}


def cache(f):
    def g(*a):
        k = (f.__name__, *a)
        if k not in memo:
            memo[k] = f(*a)
        return memo[k]
    return g


def fade(x, d=.01):
    n = int(d * SR)
    x = x.copy()
    x[-n:] *= np.linspace(1, 0, n)
    return x


# ---------------------------------------------------------------- music instruments
@cache
def box(m):
    t = tt(2.6)
    f = hz(m)
    x = sum(a * np.sin(2 * np.pi * f * r * t + p) * np.exp(-t * d) for r, a, d, p in ((1, 1, 2.2, 0), (2.003, .32, 3.4, 1), (3.01, .10, 5, 2), (5.42, .16, 11, 0), (8.9, .07, 22, 1)) if f * r < 20000)
    return fade(x * np.minimum(1, t / .002) + bp(R("box", m).standard_normal(len(t)), 2000, 7000) * np.exp(-t * 400) * .25, .2) * .33


@cache
def pluck(m, d, br):
    """Karplus-Strong string with a small wooden body."""
    rg = R("pluck", m, d, br)
    p = SR / hz(m)
    n = int(p)
    fr = p - n
    L = int(d * SR)
    ex = np.zeros(L)
    ex[:n] = lp(rg.uniform(-1, 1, n), br, 1)
    g = .9965 if m > 60 else .9985
    a = np.zeros(n + 3)
    a[0] = 1
    a[n] -= g * .5 * (1 - fr)
    a[n + 1] -= g * .5
    a[n + 2] -= g * .5 * fr
    x = lfilter([1], a, ex)
    body = bp(x, 180, 420) * .9 + bp(x, 700, 1100) * .4
    return fade(x * .6 + body, min(.08, d / 3)) * .5


@cache
def reed(m, d):
    """Accordion: three detuned reeds through a soft low-pass."""
    t = tt(d)
    f = hz(m)
    x = sum(((f * c * t + p) % 1) * 2 - 1 for c, p in ((1, 0), (1.0055, .3), (.9945, .6))) + .5 * np.sign(np.sin(2 * np.pi * f * 2 * t))
    e = np.minimum(1, t / .035) * np.minimum(1, (d - t) / .06)
    return lp(x, 2100) * e * .085


@cache
def organ(m, d):
    """Barrel organ: the reed voice with a 6 Hz tremolo and a little breath."""
    t = tt(d)
    x = reed(m, d) * (1 + .38 * np.sin(2 * np.pi * 6 * t))
    return x + lp(R("organ", m, d).standard_normal(len(t)), 3000) * np.minimum(1, t / .02) * np.minimum(1, (d - t) / .05) * .012


@cache
def held(m, d, up, down):
    """A long reed note that swells in and out."""
    t = tt(d)
    x = reed(m, d) / np.maximum(np.minimum(1, t / .035) * np.minimum(1, (d - t) / .06), 1e-3)
    return np.nan_to_num(x * np.minimum(1, t / up) ** 2 * np.minimum(1, (d - t) / down) ** 2) * .9


@cache
def bass(m, d):
    t = tt(d)
    f = hz(m)
    return fade(np.tanh(1.6 * (np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) + .12 * np.sin(6 * np.pi * f * t))) * np.exp(-t * 3.2) * np.minimum(1, t / .004) * .5, .02)


@cache
def kick():
    t = tt(.35)
    return np.sin(2 * np.pi * (48 * t + 5.5 * (1 - np.exp(-t * 34)))) * np.exp(-t * 9) * .95 + hp(R("kick").standard_normal(len(t)), 3000) * np.exp(-t * 300) * .12


@cache
def clap():
    t = tt(.3)
    return bp(R("clap").standard_normal(len(t)), 900, 4200) * (np.exp(-t * 24) + .6 * np.exp(-np.abs(t - .012) * 300) + .6 * np.exp(-np.abs(t - .024) * 300)) * .38


@cache
def tamb(v):
    t = tt(.16)
    return hp(R("tamb", v).standard_normal(len(t)), 6500) * np.exp(-t * 38) * .20 + sum(np.sin(2 * np.pi * f * t) for f in (8200, 9700, 11300)) * np.exp(-t * 30) * .018


@cache
def crash():
    t = tt(3.2)
    return hp(R("crash").standard_normal(len(t)), 4200) * np.exp(-t * 1.7) * .30


@cache
def voice(m, d):
    """A wordless choir: saws through two vowel bands."""
    t = tt(d)
    f = hz(m)
    v = .004 * np.sin(2 * np.pi * 5.1 * t)
    x = sum(((f * c * (t + v / 8) + p) % 1) * 2 - 1 for c, p in ((1, .1), (1.007, .5), (.993, .8), (1.003, .3)))
    e = np.minimum(1, t / .3) * np.minimum(1, (d - t) / .5)
    return (bp(x, 450, 900) + .5 * bp(x, 1000, 1400) + .12 * bp(x, 2400, 3200)) * np.clip(e, 0, 1) * .12


# ---------------------------------------------------------------- sound effects
@cache
def wood(f, d=.22):
    t = tt(d)
    return (sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * q) for r, a, q in ((1, 1, 28), (2.4, .5, 45), (4.1, .25, 80))) + bp(R("wood", f, d).standard_normal(len(t)), 800, 5000) * np.exp(-t * 160) * .8) * .5


@cache
def bell(f, d=3):
    t = tt(d)
    return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * q) for r, a, q in ((.5, .4, 1.1), (1, 1, 1.5), (1.19, .5, 2), (2, .6, 2.8), (2.74, .35, 4), (5.4, .15, 9))) * .25


@cache
def swish(d, a, b, g=.3):
    t = tt(d)
    return bp(R("swish", d, a, b).standard_normal(len(t)), a, b) * np.sin(np.pi * t / d) ** 2 * g


@cache
def boom(g=1.0):
    t = tt(1.8)
    return np.sin(2 * np.pi * (34 * t + 4 * (1 - np.exp(-t * 14)))) * np.exp(-t * 2.6) * g


@cache
def stamp():
    """KEEP done: the boom of the short cut, cut to 0.25 s."""
    return fade(boom(.5)[:int(.25 * SR)], .06)


@cache
def buzz():
    """A refused write: 110 Hz square, 0.2 s, low-passed at 600 Hz."""
    t = tt(.2)
    return lp(np.sign(np.sin(2 * np.pi * 110 * t)), 600) * np.minimum(1, t / .004) * np.minimum(1, (.2 - t) / .02) * .55


@cache
def pop():
    """A doll that appears: a falling blip and a soft click."""
    t = tt(.16)
    return (np.sin(2 * np.pi * (110 * t + 190 * (1 - np.exp(-30 * t)) / 30)) * np.exp(-t * 22) * .8 + bp(R("pop").standard_normal(len(t)), 1500, 6000) * np.exp(-t * 300) * .2) * np.minimum(1, t / .001)


@cache
def pen():
    t = tt(.6)
    return bp(R("pen").standard_normal(len(t)), 3000, 9000) * (.6 + .4 * np.sin(2 * np.pi * 16 * t)) * np.sin(np.pi * t / .6) ** 2 * .25


@cache
def wheel():
    t = tt(1.0)
    return bp(R("wheel").standard_normal(len(t)), 500, 2200) * (.5 + .5 * np.sign(np.sin(2 * np.pi * (14 + 24 * t) * t))) * np.minimum(1, t / .01) * np.exp(-t * 2) * .4


@cache
def reel():
    t = tt(1.0)
    return bp(R("reel").standard_normal(len(t)), 800, 4000) * (.5 + .5 * np.sin(2 * np.pi * 30 * t)) * np.minimum(1, t / .01) * np.minimum(1, (1 - t) / .1) * .3


@cache
def punch():
    t = tt(.08)
    return np.sin(2 * np.pi * (200 - 800 * t) * t) * np.exp(-t * 70) * .5 * np.minimum(1, t / .001) + bp(R("punch").standard_normal(len(t)), 2000, 7000) * np.exp(-t * 400) * .35


@cache
def bellows():
    t = tt(2.6)
    return lp(R("bellows").standard_normal(len(t)), 900) * np.sin(np.pi * np.minimum(1, t / 2.6) ** .8) ** 2 * np.minimum(1, t / .01) * .5


@cache
def rush(d):
    """Air rush: noise that rises in pitch and level."""
    t = tt(d)
    x = R("rush", d).standard_normal(len(t))
    return (lp(x, 700) * .5 + bp(x, 1500, 5000) * (t / d) ** 2) * np.minimum(1, t / .01) * (t / d) ** 1.4 * .9


@cache
def clatter():
    rg = R("clatter")
    out = np.zeros(int(.6 * SR))
    for k in range(14):
        i = 0 if k == 0 else int(rg.uniform(0, .4) * SR)
        x = wood(float(rg.choice([420, 560, 700, 910, 1250])), .08) * rg.uniform(.4, 1)
        out[i:i + len(x)] += x[:len(out) - i]
    return out


def sample_dir(path, pat):
    """The game's card samples, mono, normalised, with the leading silence removed."""
    out = []
    for f in sorted(glob.glob(os.path.join(path, pat))):
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float)
        x = x / (np.abs(x).max() + 1e-9)
        i = int(np.argmax(np.abs(x) > .02))
        out.append(x[max(0, i - int(.002 * SR)):])
    assert out, pat
    return out


# ---------------------------------------------------------------- canvas
class Canvas:
    """Stereo buses for the film range [t0, t1) plus a tail. Every bus has a dry and a wet part."""

    def __init__(self, t0, t1, tail=4.0, buses=("music", "sfx")):
        self.t0, self.t1 = t0, t1
        self.n = int((t1 - t0 + tail) * SR)
        self.dry = {b: np.zeros((2, self.n), np.float32) for b in buses}
        self.wet = {b: np.zeros((2, self.n), np.float32) for b in buses}
        self.events = []        # (film time, name, scene id) of every sound effect, for the checks

    def add(self, bus, x, t, g=1.0, pan=0.0, wet=.25):
        i = int(round((t - self.t0) * SR))
        if i >= self.n or i + len(x) <= 0:
            return
        if i < 0:
            x = x[-i:]
            i = 0
        x = x[:self.n - i] * g
        a = (pan + 1) * np.pi / 4
        c, s = np.cos(a), np.sin(a)
        j = i + len(x)
        self.dry[bus][0, i:j] += x * c
        self.dry[bus][1, i:j] += x * s
        self.wet[bus][0, i:j] += x * c * wet
        self.wet[bus][1, i:j] += x * s * wet
