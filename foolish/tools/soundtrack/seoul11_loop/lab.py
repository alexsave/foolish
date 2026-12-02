# lab.py: analysis side of the Seoul 11 0-12 s analysis-by-synthesis loop (fitting only: reads the original, never ships).
# Multi-FFT log-frequency spectrograms, a note-axis CQT, the difference images, the loss, a blob reader and the charts.
import os, subprocess, numpy as np
from scipy.ndimage import gaussian_filter, label, find_objects
SR = 44100; DUR = 12.0; NS = int(SR * DUR)
FFTS = [256, 512, 1024, 2048, 8192, 32768]
F_LO, F_HI, NF = 30.0, 16000.0, 180
FC = np.geomspace(F_LO, F_HI, NF)                  # log-frequency rows
BEAT = 0.375; GRID0 = 0.055

def load(path, t0=0.0, dur=DUR):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t0), '-t', str(dur), '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         check=True, capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    n = int(SR * dur); return np.pad(x, (0, max(0, n - len(x))))[:n]

def stft_pow(x, n):
    hop = max(n // 4, 64) if n <= 8192 else n // 8
    w = np.hanning(n); pad = np.pad(x, (n // 2, n // 2))
    nfr = 1 + (len(pad) - n) // hop
    idx = np.arange(n)[None, :] + hop * np.arange(nfr)[:, None]
    P = np.abs(np.fft.rfft(pad[idx] * w, axis=1)) ** 2 / (w ** 2).sum()
    t = np.arange(nfr) * hop / SR
    return P.T, t, np.fft.rfftfreq(n, 1 / SR)

def to_log(P, f, fc=FC):
    # each log row: mean power of the FFT bins inside its band; where bands are narrower than a bin, interpolate
    edges = np.sqrt(fc[1:] * fc[:-1]); edges = np.concatenate([[fc[0] ** 2 / edges[0]], edges, [fc[-1] ** 2 / edges[-1]]])
    out = np.empty((len(fc), P.shape[1])); c = np.concatenate([np.zeros((1, P.shape[1])), np.cumsum(P, 0)])
    for i in range(len(fc)):
        a, b = np.searchsorted(f, edges[i]), np.searchsorted(f, edges[i + 1])
        if b - a >= 1: out[i] = (c[b] - c[a]) / (b - a)
        else:
            j = min(max(np.searchsorted(f, fc[i]) - 1, 0), len(f) - 2); u = (fc[i] - f[j]) / (f[j + 1] - f[j]); out[i] = P[j] * (1 - u) + P[j + 1] * u
    return out

# note axis: C1 .. C9, 3 rows per semitone; each row from the shortest STFT whose resolution resolves a third of a semitone (capped), on a 10 ms grid
NOTE_LO, NOTE_HI = 24, 120
NOTE_F = 440 * 2 ** ((np.arange(NOTE_LO * 3, NOTE_HI * 3 + 1) / 3 - 69) / 12)
def cqt(x):
    tg = np.arange(0, DUR, 0.01); out = np.empty((len(NOTE_F), len(tg)))
    Q = 1 / (2 ** (1 / 36) - 1); need = Q * SR / NOTE_F
    sizes = np.clip(2 ** np.ceil(np.log2(need)), 512, 16384).astype(int)
    for n in np.unique(sizes):
        P, t, f = stft_pow(x, n); rows = np.where(sizes == n)[0]
        L = to_log(P, f, NOTE_F[rows])
        for k, r in enumerate(rows): out[r] = np.interp(tg, t, L[k])
    return out, tg

def specs(x):
    S = {}
    for n in FFTS:
        P, t, f = stft_pow(x, n); S[n] = (to_log(P, f), t)
    S['cqt'] = cqt(x); return S

def db(P, ref):  return 10 * np.log10(np.maximum(P, ref))

def gain_match(xo, xr):
    # one global gain: equal total power 30 Hz - 16 kHz over the window
    return np.sqrt(np.sum(xo ** 2) / max(np.sum(xr ** 2), 1e-20))

FLOOR_DB = 80.0
def diffs(So, Sr):
    # D = original - ours in dB, both floored at (original's max - 80 dB)
    D = {}
    for k in So:
        Po, t = So[k]; Pr = Sr[k][0]; ref = Po.max() * 10 ** (-FLOOR_DB / 10)
        D[k] = (db(Po, ref) - db(Pr, ref), t, db(Po, ref) - 10 * np.log10(Po.max()))
    return D

def loss(D):
    # per spectrogram: mean |D| (weighted by where the original has energy above -60 dB re max, so the floor does not dominate)
    # plus structure: mean |smoothed D| (blobs, lines, tilts survive the smoothing, noise-like residual averages away)
    # plus flatness of the diff image's 2-D spectrum (1 = white, structureless)
    out = {}
    for k, (d, t, lo) in D.items():
        w = np.clip((lo + 70) / 50, 0.05, 1.0)   # energy weight: cells near the original's noise floor count little (a log ratio there is mostly floor noise)
        dt = np.median(np.diff(t)); st = max(0.06 / dt, 1.0)
        sf = 4.0 if k != 'cqt' else 6.0
        sm = gaussian_filter(d, (sf, st))
        l1 = np.sum(np.abs(d) * w) / w.sum(); s1 = np.sum(np.abs(sm) * w) / w.sum()
        F = np.abs(np.fft.rfft2(d - d.mean())) ** 2 + 1e-12; flat = np.exp(np.mean(np.log(F))) / np.mean(F)
        bands = {}
        for nm, a, b in (('lo', 30, 200), ('mid', 200, 2000), ('hi', 2000, 16000)):
            fr = FC if k != 'cqt' else NOTE_F; m = (fr >= a) & (fr < b); bands[nm] = float(np.sum(d[m] * w[m]) / w[m].sum())
        out[k] = dict(l1=float(l1), s=float(s1), flat=float(flat), **bands)
    tot = float(np.mean([v['l1'] + 2 * v['s'] for v in out.values()]))
    return tot, out

def blobs(D, key=2048, thr=6.0, minarea=12):
    # residual blob reader on one spectrogram: components of the smoothed diff above +thr (ours lacks) or below -thr (ours too much)
    d, t, lo = D[key]; fr = FC if key != 'cqt' else NOTE_F
    dt = np.median(np.diff(t)); sm = gaussian_filter(d, (2.0, max(0.03 / dt, 0.7)))
    res = []
    for sign in (1, -1):
        m = (sign * sm > thr) & (lo > -70); lab, n = label(m)
        for i, sl in enumerate(find_objects(lab)):
            reg = lab[sl] == i + 1; area = reg.sum()
            if area < minarea: continue
            fi, ti = np.nonzero(reg); fi = fi + sl[0].start; ti = ti + sl[1].start
            f0, f1 = fr[fi.min()], fr[fi.max()]; t0, t1 = t[ti.min()], t[ti.max()]
            val = float(np.mean(sm[fi, ti]))
            # shape: time-frequency slope (octaves per second) from the covariance of the member cells
            ct = np.cov(t[ti], np.log2(fr[fi])) if len(ti) > 2 else np.zeros((2, 2))
            slope = ct[0, 1] / ct[0, 0] if ct[0, 0] > 1e-6 else 0.0
            oct_span = np.log2(f1 / f0); dur = t1 - t0
            # edge sharpness: the column's mean diff rise over the first 30 ms vs the fall over the last 30 ms
            prof = np.mean(np.where(reg, sign * d[sl], np.nan), 0); prof = prof[~np.isnan(prof)] if np.any(~np.isnan(prof)) else np.zeros(1)
            kind = classify(oct_span, dur, slope, f0, f1, sign)
            res.append(dict(sign=sign, t0=float(t0), t1=float(t1), f0=float(f0), f1=float(f1), db=val, area=int(area), slope=float(slope), kind=kind))
    res.sort(key=lambda b: -abs(b['db']) * b['area']); return res

def classify(oct_span, dur, slope, f0, f1, sign):
    if sign < 0: return 'f:ours-too-much'
    if slope < -1.5 and dur > 0.08: return 'c/d:falling'
    if oct_span > 2.5 and dur < 0.8: return 'b:column'
    if oct_span < 0.7 and dur > 0.4: return 'e:horizontal'
    if oct_span > 1.5 and dur > 1.5: return 'a:noise-bed'
    return 'unclear'

def chart(D, path, title, keys=None, vlim=20):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    keys = keys or list(D.keys())
    fig, axs = plt.subplots(len(keys), 1, figsize=(16, 2.6 * len(keys)), squeeze=False)
    for ax, k in zip(axs[:, 0], keys):
        d, t, lo = D[k]; fr = FC if k != 'cqt' else NOTE_F
        im = ax.pcolormesh(t, fr, np.where(lo > -75, d, 0), cmap='RdBu_r', vmin=-vlim, vmax=vlim, shading='auto')
        ax.set_yscale('log'); ax.set_ylim(fr[0], fr[-1])
        if k == 'cqt':
            ax.set_yticks([440 * 2 ** ((m - 69) / 12) for m in range(24, 121, 12)]); ax.set_yticklabels(['C%d' % o for o in range(1, 10)])
        else:
            ax.set_yticks([50, 100, 200, 400, 800, 1600, 3200, 6400, 12800]); ax.set_yticklabels(['50', '100', '200', '400', '800', '1.6k', '3.2k', '6.4k', '12.8k'])
        for b in np.arange(GRID0, DUR, BEAT): ax.axvline(b, color='k', lw=0.3 if round((b - GRID0) / BEAT) % 4 else 0.9, alpha=0.5)
        ax.set_xlim(0, DUR); ax.set_ylabel('FFT %s' % k if k != 'cqt' else 'CQT note')
    axs[0, 0].set_title(title + '   (red = original has energy we lack, blue = ours too much, +-%d dB)' % vlim)
    axs[-1, 0].set_xticks(np.arange(0, 12.01, 0.75)); axs[-1, 0].set_xlabel('s (thin lines every beat 0.375 s, thick every bar)')
    fig.colorbar(im, ax=axs[:, 0].tolist(), shrink=0.4, pad=0.01); fig.savefig(path, dpi=70); plt.close(fig)

def chart_pair(So, Sr, path, title, k=1024, vrange=70):
    # the original and ours side by side (same scale) for one spectrogram
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(2, 1, figsize=(16, 6.5)); Po, t = So[k]; Pr = Sr[k][0]; fr = FC if k != 'cqt' else NOTE_F; mx = 10 * np.log10(Po.max())
    for ax, P, nm in ((axs[0], Po, 'original'), (axs[1], Pr, 'ours')):
        ax.pcolormesh(t, fr, 10 * np.log10(P + 1e-20) - mx, vmin=-vrange, vmax=0, cmap='magma', shading='auto'); ax.set_yscale('log'); ax.set_ylim(fr[0], fr[-1]); ax.set_ylabel(nm)
        for b in np.arange(GRID0, DUR, BEAT): ax.axvline(b, color='w', lw=0.3, alpha=0.4)
    axs[0].set_title(title); fig.savefig(path, dpi=70); plt.close(fig)
