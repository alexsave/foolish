"""Checks of the city bots score without ears.

    python3 bots/check_sound.py OUT.wav [--gen DIR] [--shots DIR] [--wav-only]

Renders the film like score.py (to OUT.wav), then measures:
length, integrated loudness and true peak (ffmpeg loudnorm, print_format summary), clipping,
loudness of each scene and its step from the scene before, the time of every effect against story.py,
the level of every effect over the music in its own band, silent holes, clicks at scene joins,
and the music plan: each doll's scene plays its city, each range is inside the window that Alex approved, each run's rate.
With --shots it also writes one spectrogram image for each scene.
With --wav-only it skips the render and measures an existing file (the effect checks are skipped)."""
import argparse
import os
import re
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import score as SCO                                    # noqa: E402
import score_loud as LD                                # noqa: E402
import story                                           # noqa: E402

SR = SCO.SR


def read_wav(path):
    w = wave.open(path, "rb")
    n, ch, sw = w.getnframes(), w.getnchannels(), w.getsampwidth()
    raw = w.readframes(n)
    assert sw == 3 and ch == 2 and w.getframerate() == SR, (sw, ch, w.getframerate())
    b = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int32)
    v = (b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16))
    v = np.where(v >= 1 << 23, v - (1 << 24), v)
    return (v.reshape(-1, 2).T / float(1 << 23)).astype(np.float32), n


LOUD_ENOUGH = -10.0        # effects stay small (FX_DB -6): up to 10 dB under the music in their own band still shows as a distinct tick or click; a 15 dB or deeper effect is inaudible


def music_checks(plans):
    """The plan against the rules of the brief. Returns the names of the failed checks."""
    bad = []
    print("\nmusic plan:")
    films = sorted((f0, f1) for _, _, _, f0, f1 in plans)
    gaps = [(a1, b0) for (a0, a1), (b0, b1) in zip(films, films[1:]) if abs(b0 - a1) > 1e-6]
    cover = films and abs(films[0][0]) < 1e-6 and abs(films[-1][1] - story.LENGTH) < 1e-6 and not gaps
    print(f"  {len(plans)} runs cover the film from 0 to {story.LENGTH} s without a gap: {'OK' if cover else 'NO ' + str(gaps)}")
    cover or bad.append("music gap")
    for run, pieces, rate, f0, f1 in plans:
        if abs(rate - 1) > SCO.MAX_RATE:
            print(f"  {run.a}-{run.b}: rate {rate:.4f} is out of +-{SCO.MAX_RATE}")
            bad.append("rate")
        t = f0
        for pc in pieces:
            c = SCO.Q.CLIPS[pc.part.clip]
            lo, hi = c[3]
            for a, b in pc.ranges:
                if a < lo - .05 or (hi is not None and b > hi + .6):
                    print(f"  {pc.part.clip} {a:.2f}-{b:.2f} leaves the approved window {lo}-{hi}")
                    bad.append("window")
                sid = next(s.id for s in story.SCENES if s.t0 <= t + 1e-6 < s.t0 + s.len)
                want = SCO.Q.DOLL.get(sid)
                ok = want is None or c[0] in want(t - SCO.SC[sid].t0)
                if not ok:
                    print(f"  {t:8.2f} {sid}: {c[0]} plays; the doll on screen is {want(t - SCO.SC[sid].t0)}")
                    bad.append("city")
                t += (b - a) / rate
    print(f"  rates {min(p[2] for p in plans):.4f} .. {max(p[2] for p in plans):.4f}; " + ("cities and windows OK" if not bad else "FAILED"))
    return bad


def loudnorm(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=summary", "-f", "null", "-"], capture_output=True, text=True)
    out = {}
    for line in r.stderr.splitlines():
        m = re.match(r"\s*(Input Integrated|Input True Peak|Input LRA):\s*(-?[\d.]+)", line)
        if m:
            out[m.group(1)] = float(m.group(2))
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--gen", default=SCO.DEFAULT_GEN)
    ap.add_argument("--shots")
    ap.add_argument("--wav-only", action="store_true")
    a = ap.parse_args(argv)
    SCO.ARGS = argparse.Namespace(gen=a.gen, scene=None, stems=None)
    info = None
    if not a.wav_only:
        y, info = SCO.render([s.id for s in story.SCENES], True)
        SCO.write_wav(a.out, y)
    x, n = read_wav(a.out)
    bad = []

    want = round(story.LENGTH * SR)
    print(f"length: {n} samples = {n / SR:.4f} s; film {story.LENGTH} s = {want} samples -> {'OK' if n == want else 'WRONG'}")
    n == want or bad.append("length")

    ln = loudnorm(a.out)
    mine = LD.integrated(x)
    tp = LD.true_peak_db(x)
    print(f"loudnorm summary: integrated {ln.get('Input Integrated')} LUFS, true peak {ln.get('Input True Peak')} dBTP, LRA {ln.get('Input LRA')} LU")
    print(f"own meter:        integrated {mine:.2f} LUFS, true peak {tp:.2f} dBTP (target -16 LUFS, peak under -1 dBTP)")
    abs(mine + 16) < .5 or bad.append("loudness")
    tp < -1 or bad.append("true peak")
    pk = np.abs(x).max()
    print(f"clipping: sample peak {20 * np.log10(pk):.2f} dBFS, samples at full scale {(np.abs(x) >= .9999).sum()}")

    print("\nscene loudness (ungated LUFS) and the step from the scene before:")
    prev = None
    for s in story.SCENES:
        seg = x[:, int(s.t0 * SR):int((s.t0 + s.len) * SR)]
        L = LD.mean_loudness(seg)
        st = LD.lufs(LD.block_power(seg, 3.0, 1.0))
        d = "" if prev is None else f"{L - prev:+.1f}"
        print(f"  {s.id} {s.t0:7.1f} s {s.len:3.0f} s  {L:6.1f} LUFS  step {d:>5}  short-term range {st.min():6.1f} .. {st.max():6.1f}")
        prev = L

    print("\nsilent holes (1 s windows below -55 dBFS):")
    r = np.sqrt((x.astype(np.float64) ** 2).mean(0))
    w = SR
    cs = np.concatenate([[0], np.cumsum(r ** 2)])
    holes = [(i / SR) for i in range(0, len(r) - w, SR // 4) if 10 * np.log10((cs[i + w] - cs[i]) / w + 1e-20) < -55]
    print("  none" if not holes else "  at film times " + ", ".join(f"{h:.2f}" for h in holes[:40]))
    holes and bad.append("silent holes")

    print("\nclicks at scene joins (largest sample step within 3 ms of the join, against the 99.9th percentile step of the 2 s around):")
    worst = 0
    for s in story.SCENES[1:]:
        i = int(s.t0 * SR)
        loc = np.abs(np.diff(x[:, i - SR:i + SR], axis=1)).max(0)
        j = np.abs(np.diff(x[:, i - 144:i + 144], axis=1)).max(0).max()
        ratio = j / (np.percentile(loc, 99.9) + 1e-9)
        worst = max(worst, ratio)
        if ratio > 3:
            print(f"  {s.id}: step {j:.4f}, ratio {ratio:.2f}")
    e = np.abs(np.diff(x[:, -2400:], axis=1)).max()
    print(f"  worst ratio {worst:.2f}; step in the last 50 ms {e:.5f}; first sample {abs(x[:, 0]).max():.5f}; last sample {abs(x[:, -1]).max():.5f}")
    worst > 3 and bad.append("click at a join")

    if info:
        bad += music_checks(info["plans"])
        cv = info["cv"]
        print(f"\neffects: {len(cv.events)} placed, {len(cv.dropped)} dropped (same sound at the same time, or the KEEP stamp on the same event)")
        sfx, mus = info["sfx"], info["music"]
        late, masked, quiet = [], 0, []
        for t, name, sid in cv.events:
            a0 = int((t - .005) * SR)
            seg = sfx[:, a0:a0 + int(.4 * SR)].sum(0)
            ref = np.abs(seg[int(.005 * SR):int(.12 * SR)]).max()
            if ref < 1e-6:
                continue
            idx = np.argmax(np.abs(seg) > .05 * ref)
            err = (a0 + idx) / SR - t
            if idx == 0:
                masked += 1
            elif not SCO.is_slow(name) and abs(err) > SCO.FRAME:
                late.append((t, name, err))
        print(f"  timing: {len(late)} effects off by more than one frame (1/60 s) among sharp sounds; {masked} start inside the ring of the one before")
        for t, name, err in late[:15]:
            print(f"    {t:8.3f} {name}: {err * 1000:+.1f} ms")
        late and bad.append("effect timing")
        for t, name, sid in cv.events:
            a0, b0 = SCO.event_window(cv, t, name)
            a0 += int(round(cv.t0 * SR)) * 0
            fx_, fm = sfx[:, a0:b0].sum(0), mus[:, a0:b0].sum(0)
            if len(fx_) < 4096:
                continue
            px = np.abs(np.fft.rfft(fx_ * np.hanning(len(fx_)), 8192)) ** 2
            fr = np.fft.rfftfreq(8192, 1 / SR)
            pkf = fr[np.argmax(px * (fr > 120))]
            d = 10 * np.log10(SCO.band_power(fx_, pkf / 1.5, pkf * 1.5) / SCO.band_power(fm, pkf / 1.5, pkf * 1.5))
            quiet.append((d, t, name, sid))
        quiet.sort()
        ds = np.array([q[0] for q in quiet])
        print(f"  level over the music in the effect's own band (effect minus music): min {ds.min():.1f} dB, median {np.median(ds):.1f} dB; below {LOUD_ENOUGH:+.0f} dB: {(ds < LOUD_ENOUGH).sum()} of {len(ds)}")
        for d, t, name, sid in quiet[:12]:
            print(f"    {t:8.3f} {sid} {name}: {d:+.1f} dB")
        (ds < LOUD_ENOUGH).sum() and bad.append("effects under the music")
        print(f"  the music goes down for effects by at most {max(info['need']):.1f} dB; mean {np.mean(info['need']):.2f} dB")

    if a.shots:
        os.makedirs(a.shots, exist_ok=True)
        for s in story.SCENES:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s.t0), "-t", str(s.len), "-i", a.out, "-lavfi", "showspectrumpic=s=1400x420:legend=1:scale=log:fscale=log:stop=16000", "-frames:v", "1", os.path.join(a.shots, s.id + ".png")], check=True)
        print("\nspectrograms:", a.shots)
    print("\nRESULT:", "all checks pass" if not bad else "FAILED: " + ", ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
