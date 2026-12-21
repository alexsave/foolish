"""The score of the city bots film (STORYBOARD_BOTS section 12, Q4: the real city music).

    python3 bots/score.py OUT.wav [--cues CUES.txt] [--gen AUDIO_DIR] [--scene B02 [B03 ...]] [--stems DIR]

Without --scene the file is the whole film: stereo, 48 kHz, 24 bit, exactly story.LENGTH seconds.
With --scene the file is the range of those scenes (a test clip).
All music is Lyria audio that Alex graded, cut and arranged on the clips' own beats (score_cues.py).
Nothing is synthesised for the music. The mechanism sounds are small and sit on top.
Every time comes from bots/story.py. All randomness: score_inst.R, one seed (score_inst.SEED)."""
import argparse
import os
import subprocess
import sys
from fractions import Fraction

import numpy as np
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import fftconvolve, resample_poly, sosfilt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import story                                           # noqa: E402
import score_cues as Q                                 # noqa: E402
import score_inst as I                                 # noqa: E402
import score_loud as LD                                # noqa: E402
from score_inst import SR, R                           # noqa: E402

DEFAULT_GEN = "/Users/alex/Dev/foolish/foolish/public/audio/gen"
SC = {s.id: s for s in story.SCENES}
FILM_LUFS = -16.0           # integrated loudness of the film
PART_LUFS = -16.0           # each part of a clip is set to this loudness before the film gain (plus the part's own gain)
MAX_RATE = .03              # the most that a run may play faster or slower than the source (3% is half a semitone)
JOIN = .015                 # the crossfade at a join of two clips, on a beat, seconds
JUMP = .010                 # the crossfade at a jump inside one clip, on a downbeat, seconds
EDGE_IN, EDGE_OUT = .005, .025   # the edges of a run (the picture is black there)
FX_DB = -6.0                # the mechanism sounds sit this far below the long cut's levels
DUCK_TARGET = 1.0           # an effect must stand this many dB above the music in its own band
DUCK_MAX = 5.0              # the most that the music goes down for one effect, dB
FRAME = 1 / story.FPS


# ---------------------------------------------------------------- the clips and their beats
_audio, _beats = {}, {}


def clip_path(cid):
    return os.path.join(Q.LYRIA, Q.CLIPS[cid][1])


def audio(cid):
    """The clip, stereo float32 at SR, with the trailing silence (below -60 dBFS) cut off."""
    if cid not in _audio:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", clip_path(cid), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                             capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32).reshape(-1, 2).T.copy()
        loud = np.nonzero(np.abs(x).max(0) > 1e-3)[0]
        _audio[cid] = x[:, :loud[-1] + 1]
    return _audio[cid]


def beats(cid):
    """(times, downbeat flags) of the clip, from the suite builders' beat table."""
    if cid not in _beats:
        t, d = [], []
        with open(os.path.join(Q.GRID, cid + ".beats")) as f:
            for line in f:
                w = line.split()
                if w and w[0] == "beat":
                    t.append(float(w[1]))
                    d.append(w[2] == "1")
        _beats[cid] = (np.array(t), np.array(d))
    return _beats[cid]


def at_time(p):
    sid, off = p.at
    return SC[sid].t0 + off


# ---------------------------------------------------------------- the plan
class Piece:
    """The plan of one part: its source ranges, in order."""

    def __init__(self, part, ranges):
        self.part, self.ranges = part, ranges
        self.dur = sum(b - a for a, b in ranges)


def stream(p):
    """The beats of a part in play order: (index of the beat, True at a jump). It jumps back to the loop point at a bar line."""
    t, d = beats(p.clip)
    lo, hi = Q.CLIPS[p.clip][3]
    hi = min(hi if hi is not None else 1e9, audio(p.clip).shape[1] / SR)
    start = max(p.src, lo)
    i = int(np.nonzero(d & (t >= start - .02))[0][0])
    down = np.nonzero(d)[0]
    last_bar = down[t[down] <= hi][-1]                  # the last bar line inside the window: the part may not pass it
    loop = None
    if p.loop is not None:
        loop = int(np.nonzero(d & (t >= max(p.loop, lo) - .02))[0][0])
        if loop >= last_bar:                            # the jump would land on the last bar line again: it never advances
            raise SystemExit(f"score: {p.clip} loop point {p.loop} s is on the last bar line of its window ({t[last_bar]:.2f} s); move it earlier")
    jump = False
    while True:
        yield i, jump
        jump = False
        if i == last_bar:
            if loop is None:
                return
            i, jump = loop, True
            continue
        i += 1


def plan_part(p, need, fill):
    """The source ranges of part p that last about need seconds. The part stops on a bar line ('bar'), on any beat
    ('beat'), or, when it fills the end of a run, on the beat nearest to need."""
    t, d = beats(p.clip)
    if p.end:
        e = min(audio(p.clip).shape[1] / SR, float(t[-1]) + END_TAIL)   # the last chord, then 1 s of its decay: the film ends there, with no silent hole
        ok = np.nonzero((t >= Q.CLIPS[p.clip][3][0]) & (t >= p.src - .02))[0]
        k = ok[np.argmin(np.abs((e - t[ok]) - need))]
        return [(float(t[k]), e)]
    ranges, total, best, pos = [], 0.0, None, None
    for i, jump in stream(p):
        if pos is None or jump:
            ranges.append([float(t[i]), float(t[i])])
        else:
            ranges[-1][1] = float(t[i])
            total += t[i] - t[pos]
        pos = i
        if (p.unit == "beat" or fill or d[i]) and total > 0:
            err = abs(total - need)
            if best is None or err < best[0]:
                best = (err, [tuple(r) for r in ranges if r[1] > r[0]])
        if total > need + 4:
            break
    if best is None:
        raise SystemExit(f"score: {p.clip} has no beats to fill {need:.2f} s")
    return best[1]


def plan_run(run):
    """The pieces of a run and its rate (source seconds for one film second)."""
    f0 = SC[run.a].t0
    f1 = SC[run.b].t0 + SC[run.b].len
    parts = [p for p in run.parts if p.at[0] in SC]
    pieces, cum = [], 0.0
    for k, p in enumerate(parts):
        last = k == len(parts) - 1
        goal = (f1 if last else at_time(parts[k + 1])) - f0
        pc = Piece(p, plan_part(p, goal - cum, fill=last))
        pieces.append(pc)
        cum += pc.dur
    rate = cum / (f1 - f0)
    if abs(rate - 1) > MAX_RATE:
        raise SystemExit(f"score: run {run.a}-{run.b} needs a rate of {rate:.4f}; change the cue plan")
    return pieces, rate, f0, f1


def plan():
    return [(run,) + plan_run(run) for run in Q.RUNS if run.a in SC and run.b in SC]


# ---------------------------------------------------------------- the music
def xfade_concat(chunks, xf):
    """Joins stereo chunks with an equal-power crossfade of xf seconds centred on each join.
    Each chunk is (source array, a, b) in samples; it borrows xf / 2 on both sides of its range from its own source."""
    h = int(xf * SR / 2)
    out = []
    for k, (x, a, b) in enumerate(chunks):
        a0, b0 = max(0, a - (h if k else 0)), min(x.shape[1], b + (h if k < len(chunks) - 1 else 0))
        seg = x[:, a0:b0].astype(np.float32).copy()
        if k:
            n = min(2 * h, seg.shape[1], out[-1].shape[1])
            seg[:, :n] *= np.sin(np.linspace(0, np.pi / 2, n, dtype=np.float32))
            out[-1][:, -n:] += seg[:, :n]
            seg = seg[:, n:]
        if k < len(chunks) - 1:
            n = min(2 * h, seg.shape[1])
            seg[:, seg.shape[1] - n:] *= np.cos(np.linspace(0, np.pi / 2, n, dtype=np.float32))
        out.append(seg)
    return np.concatenate(out, 1)


def piece_audio(pc):
    x = audio(pc.part.clip)
    y = xfade_concat([(x, int(round(a * SR)), int(round(b * SR))) for a, b in pc.ranges], JUMP)
    g = PART_LUFS + pc.part.gain - LD.integrated(y) if y.shape[1] > .5 * SR else pc.part.gain
    return y * np.float32(10 ** (g / 20))


def run_audio(pieces, rate, f0, f1):
    ys = [piece_audio(pc) for pc in pieces]
    y = xfade_concat([(v, 0, v.shape[1]) for v in ys], JOIN) if len(ys) > 1 else ys[0]
    fr = Fraction(1 / rate).limit_denominator(4000)              # varispeed, like a pitch fader: no stretch artefacts
    if fr != 1:
        y = resample_poly(y, fr.numerator, fr.denominator, axis=1).astype(np.float32)
    n = int(round((f1 - f0) * SR))
    y = y[:, :n] if y.shape[1] >= n else np.pad(y, ((0, 0), (0, n - y.shape[1])))
    a, b = int(EDGE_IN * SR), int(EDGE_OUT * SR)
    y[:, :a] *= np.linspace(0, 1, a, dtype=np.float32)
    y[:, -b:] *= np.linspace(1, 0, b, dtype=np.float32)
    return y


def music(cv, plans):
    for run, pieces, rate, f0, f1 in plans:
        y = run_audio(pieces, rate, f0, f1)
        i = int(round((f0 - cv.t0) * SR))
        a, b = max(0, i), min(cv.n, i + y.shape[1])
        if b > a:
            cv.dry["music"][:, a:b] += y[:, a - i:b - i]


def cue_lines(plans):
    """The cue list: one line for each source range, in film time."""
    out = ["# film_s\tscene\tcity\tclip\tsource_in_s\tsource_out_s\trate\tfile\twhy",
           f"# the score of the city bots film, {story.LENGTH:.3f} s; files under {Q.LYRIA}"]
    for run, pieces, rate, f0, f1 in plans:
        t = f0
        for pc in pieces:
            for a, b in pc.ranges:
                sid = next(s.id for s in story.SCENES if s.t0 <= t + 1e-6 < s.t0 + s.len)
                c = Q.CLIPS[pc.part.clip]
                out.append(f"{t:8.3f}\t{sid}\t{c[0]}\t{pc.part.clip}\t{a:7.3f}\t{b:7.3f}\t{rate:.4f}\t{c[1]}\t{pc.part.why}")
                t += (b - a) / rate
        out.append(f"{f1:8.3f}\t-\trun end ({run.a} to {run.b})")
    return out


# ---------------------------------------------------------------- the mechanism sounds
_smp = {}


def SAMPLES():
    if not _smp:
        for k in ("place", "deal"):
            _smp[k] = I.sample_dir(ARGS.gen, k + "_?.m4a")
    return _smp


def pick(lst, *key):
    return lst[R("pick", *key).integers(len(lst))]


END_TAIL = 1.0              # seconds of the last chord ring kept after the last beat of an ending part
SLOW = ("whistle", "hum", "paper", "wind", "slide", "flutter", "roll", "whoosh", "rustle", "tear", "comb", "sweep", "sliding", "glint")   # the sound grows after its start
# The words of the storyboard's music cues: the clips play the music, so the effects skip these.
MUSIC_WORDS = ("motif", "tune", "chord", "note", "tone", "song", "anthem", "bell", "silence", "run", "music", "chime")
KINDS = ((("card", "slap"), "card"), (("deal",), "deal"), (("dice", "die"), "dice"), (("pencil", "tick", "baton"), "tick"),
         (("marble", "roll"), "roll"), (("horse", "gallop"), "gallop"), (("bead",), "bead"), (("stamp", "heel"), "stamp"),
         (("rail",), "rail"), (("top", "spin"), "top"), (("coin",), "coin"), (("pin", "knock"), "knock"), (("tile", "click"), "tile"),
         (("rule", "slide", "sliding", "sweep"), "slide"), (("paper", "tear", "page", "rustle", "flutter", "kite"), "paper"),
         (("drawer", "lid"), "drawer"), (("ratchet", "dial"), "ratchet"), (("punch",), "punch"), (("mallet", "wood"), "mallet"),
         (("comb",), "comb"), (("pop", "fan", "snap"), "pop"), (("whistle", "wind", "glint", "hum", "whoosh"), "air"))


def kind(name):
    """The kind of sound for a story sound name, or None for a music cue."""
    n = name.lower()
    if any(w in n for w in MUSIC_WORDS):
        return None
    for words, k in KINDS:
        if any(w in n for w in words):
            return k
    return "tick"


def fx(cv, sid, name, t, i):
    """One sound of one event. Each kind has one sound."""
    k = kind(name)
    if k is None:
        return False
    g0 = 10 ** (FX_DB / 20)
    add = lambda x, g, pan=0.0, wet=.2, dt=0.0: cv.add("sfx", x, t + dt, g * g0, pan, wet)
    if k in ("card", "deal"):
        add(pick(SAMPLES()["place" if k == "card" else "deal"], sid, t), 2.2 if k == "deal" or "deal" in name.lower() else 1.3, 0, .15)
    elif k == "dice":
        for j, f in enumerate((1250, 910, 1250)):
            add(I.wood(f, .08), .5, .2, .2, j * .07)
    elif k == "tick":
        add(I.wood(1760, .05), 1.2, 0, .15)
    elif k == "roll":
        add(I.reel(), 1.2, 0, .2)
    elif k == "gallop":
        for j in range(3):
            add(I.wood(660, .08), .55, .1, .2, j * .09)
    elif k == "bead":
        add(I.bell(4200, .08), .35, .2 * np.sin(i), .15)
    elif k == "stamp":
        add(I.stamp(), 1.4, 0, .4)
    elif k == "rail":
        add(I.wood(2200, .05), .5, .3, .2)
    elif k == "top":
        add(I.wheel(), 1.4, 0, .2)
    elif k == "coin":
        add(I.bell(2640, .4), .35, 0, .3)
    elif k == "knock":
        add(I.wood(440), .7, -.2, .3)
    elif k == "tile":
        add(I.wood(1250, .08), .5, .2 * np.sin(i), .15)
    elif k == "slide":
        add(I.swish(.4, 800, 3000), 2.2, 0, .2)
    elif k == "paper":
        add(I.pen(), 1.0, 0, .2)
    elif k == "drawer":
        add(I.wood(330), .7, -.2, .3)
        add(I.wood(440), .5, -.2, .3, .05)
    elif k == "ratchet":
        for j in range(5):
            add(I.wood(2200, .05), .35, .3, .2, j * .03)
    elif k == "punch":
        add(I.punch(), 1.0, 0, .3)
    elif k == "mallet":
        add(I.wood(220), .9, 0, .3)
    elif k == "comb":
        for j in range(6):
            add(I.bell(2000 + 300 * j, .3), .15, .2, .3, j * .03)
    elif k == "pop":
        add(I.pop(), .8, 0, .2)
    elif k == "air":
        add(I.swish(.6, 1500, 6000, .2), 1.8, 0, .4)
    return True


def effects(cv, scene_ids):
    seen = set()
    for sid in scene_ids:
        s = SC[sid]
        for x in s.sounds:
            for i in range(x.n):
                t = s.t0 + x.t + i * x.gap
                if (x.name, round(t, 4)) in seen:                  # two equal sounds at one time are one sound
                    cv.dropped.append((sid, x.name, t, "same sound at the same time"))
                    continue
                seen.add((x.name, round(t, 4)))
                if fx(cv, sid, x.name, t, i):
                    cv.events.append((t, x.name, sid))
                else:
                    cv.skipped.append((sid, x.name, t))


# ---------------------------------------------------------------- mix
def room_ir():
    n = int(1.6 * SR)
    rg = R("room")
    e = np.exp(-np.arange(n) / SR * 3.5)
    ir = np.stack([I.lp(rg.standard_normal(n), 5200, 1) * e for _ in (0, 1)], 0)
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


def is_slow(name):
    return any(w in name.lower() for w in SLOW)


def band_power(x, f0, f1):
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x)), 8192)) ** 2
    fr = np.fft.rfftfreq(8192, 1 / SR)
    return float(sp[(fr >= f0) & (fr <= f1)].sum()) + 1e-20


def event_window(cv, t, name):
    a = int(round((t - cv.t0) * SR))
    if is_slow(name):
        a += int(.15 * SR)
        return a, a + 4096 * 3
    return a, a + 4096


def duck_need(cv, M, X, events):
    """For each event: the dB by which the music must go down so that the effect stands DUCK_TARGET dB above it in its own band."""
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
        d = 10 * np.log10(band_power(fx_, pk / 1.5, pk * 1.5) / band_power(fm, pk / 1.5, pk * 1.5))
        need.append(float(np.clip(DUCK_TARGET - d, 0, DUCK_MAX)))
    return need


def duck_curve(cv, events, need):
    """A gain in dB (zero or below) for the music, at 1 kHz."""
    ctl = np.zeros(int(cv.n / SR * 1000) + 2)
    for (t, name, sid), d in zip(events, need):
        if d <= 0:
            continue
        i = int((t - cv.t0) * 1000)
        if i < 0 or i >= len(ctl):
            continue
        hold = 160 if not is_slow(name) else 600
        seg = np.concatenate([np.linspace(0, d, 26)[1:], np.full(hold, d), np.linspace(d, 0, 361)[1:]])
        a = max(0, i - 25)
        seg = seg[a - (i - 25):]
        ctl[a:a + len(seg)] = np.maximum(ctl[a:a + len(seg)], seg[:len(ctl) - a])
    return ctl


def apply_curve(ctl, n, sign=-1):
    g = 10 ** (sign * ctl / 20)
    return np.interp(np.arange(n) / SR * 1000, np.arange(len(g)), g).astype(np.float32)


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
    order = [s.id for s in story.SCENES]
    scene_ids = sorted(scene_ids, key=order.index)
    t0 = SC[scene_ids[0]].t0
    t1 = SC[scene_ids[-1]].t0 + SC[scene_ids[-1]].len
    plans = plan()
    cv = I.Canvas(t0, t1, 2.0)
    cv.dropped, cv.skipped = [], []
    music(cv, plans)
    effects(cv, scene_ids)
    M = cv.dry["music"]
    X = reverb(cv, "sfx", room_ir())
    cv.dry = cv.wet = None
    need = [0.0] * len(cv.events)
    for _ in range(2):                                     # the music goes down a little under the effects
        dn = duck_need(cv, M * apply_curve(duck_curve(cv, cv.events, need), cv.n), X, cv.events)
        need = [min(a + b, DUCK_MAX) for a, b in zip(need, dn)]
    n = int(round((t1 - t0) * SR))
    Md = (M * apply_curve(duck_curve(cv, cv.events, need), cv.n))[:, :n]
    X = X[:, :n]
    mix = Md + X
    for c in (0, 1):                                       # a gentle high pass against rumble
        mix[c] = sosfilt(I.butter(2, 28, "high", fs=SR, output="sos"), mix[c])
    # one gain for the whole range: the film at FILM_LUFS integrated; a clip at the level that the film would have
    gdb = 0.0 if whole else FILM_LUFS - PART_LUFS
    for _ in range(4):
        y = limit(mix * np.float32(10 ** (gdb / 20)), 10 ** (-1.4 / 20))
        if not whole:
            break
        err = FILM_LUFS - LD.integrated(y)
        if abs(err) < .05:
            break
        gdb += err
    k = np.float32(10 ** (gdb / 20))
    return y, dict(cv=cv, gain_db=gdb, music=Md * k, sfx=X * k, need=need, t0=t0, t1=t1, plans=plans)


def write_wav(path, y):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", "-ar", str(SR), path],
                   input=np.ascontiguousarray(y.T).astype(np.float32).tobytes(), check=True)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--cues", help="write the cue list here (default: OUT with .cues.txt)")
    ap.add_argument("--gen", default=DEFAULT_GEN, help="folder of the game's card samples (public/audio/gen)")
    ap.add_argument("--scene", nargs="*", help="scene ids; the file holds only their range")
    ap.add_argument("--stems", help="folder for the music and effect stems of the range")
    global ARGS
    ARGS = ap.parse_args(argv)
    ids = ARGS.scene or [s.id for s in story.SCENES]
    y, info = render(ids, whole=not ARGS.scene)
    write_wav(ARGS.out, y)
    cues = ARGS.cues or os.path.splitext(ARGS.out)[0] + ".cues.txt"
    with open(cues, "w") as f:
        f.write("\n".join(cue_lines(info["plans"])) + "\n")
    if ARGS.stems:
        os.makedirs(ARGS.stems, exist_ok=True)
        write_wav(os.path.join(ARGS.stems, "music.wav"), info["music"])
        write_wav(os.path.join(ARGS.stems, "sfx.wav"), info["sfx"])
    rates = [r for _, _, r, _, _ in info["plans"]]
    print(f"{ARGS.out}: {y.shape[1] / SR:.3f} s, gain {info['gain_db']:+.2f} dB, {len(info['cv'].events)} effects, "
          f"{len(info['cv'].dropped)} dropped, {len(info['cv'].skipped)} music cues left to the clips; "
          f"rates {min(rates):.4f} .. {max(rates):.4f}; cues {cues}")


ARGS = argparse.Namespace(gen=DEFAULT_GEN, scene=None, stems=None)

if __name__ == "__main__":
    main(sys.argv[1:])
