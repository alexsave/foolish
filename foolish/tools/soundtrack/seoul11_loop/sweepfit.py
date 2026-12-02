# sweepfit.py: cross-sections of the falling noise band (loops at t and t+6 s averaged, +-40 ms, FFT 4096 Blackman-Harris),
# on the slow part (per-bin running median over 0.6 s, which removes the glidy columns) minus each bin's 0-12 s median;
# fits plain biquad responses (LP, BP, HP, peaking EQ; RBJ cookbook) with the cutoff law fc(t) = 2 kHz + 13 kHz exp(-(t - 0.1)/0.94) x scale.
# usage: sweepfit.py FILE [FILE2 ...]   (fitting side; prints the slices and the best fit per type)
import sys, numpy as np, lab
from scipy.signal.windows import blackmanharris
from scipy.ndimage import median_filter, uniform_filter1d
TS = [0.3, 0.5, 0.8, 1.1, 1.4, 1.8, 2.2, 2.6, 3.0]
FR = 1000 * 2 ** (np.arange(0, np.log2(16) * 12 + 1) / 12)          # 1-16 kHz, 12 rows per octave
def law(t, s=1.0): return (2000 + 13000 * np.exp(-(t - 0.1) / 0.94)) * s
def slices(path, slow=True):
    x = lab.load(path); n = 4096; hop = 256; w = blackmanharris(n); pad = np.pad(x, (n // 2, n // 2)); nfr = 1 + (len(pad) - n) // hop
    idx = np.arange(n)[None, :] + hop * np.arange(nfr)[:, None]; P = (np.abs(np.fft.rfft(pad[idx] * w, axis=1)) ** 2).T; f = np.fft.rfftfreq(n, 1 / lab.SR)
    L = 10 * np.log10(lab.to_log(P, f, FR) + 1e-20); dt = hop / lab.SR; t = np.arange(nfr) * dt
    if slow: L = median_filter(L, size=(1, int(0.6 / dt) | 1))
    L = uniform_filter1d(L, 3, axis=0); base = np.median(L, 1, keepdims=True); R = L - base
    out = []
    for c in TS:
        m = (np.abs(t - c) <= 0.04) | (np.abs(t - c - 6) <= 0.04); out.append(R[:, m].mean(1))
    return np.array(out)
def H2(typ, f, fc, q, g=0):
    w = 2 * np.pi * fc / lab.SR; al = np.sin(w) / (2 * q); c = np.cos(w)
    if typ == 'LP': b = [(1 - c) / 2, 1 - c, (1 - c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif typ == 'HP': b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif typ == 'BP': b = [al, 0, -al]; a = [1 + al, -2 * c, 1 - al]
    else: A = 10 ** (g / 40); b = [1 + al * A, -2 * c, 1 - al * A]; a = [1 + al / A, -2 * c, 1 - al / A]
    z = np.exp(-1j * 2 * np.pi * f / lab.SR); return np.abs((b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)) ** 2
def model(typ, q, lvl, s):
    out = []
    for c in TS:
        fc = min(law(c, s), 19000)
        r = 20 * np.log10(np.sqrt(H2('PK', FR, fc, q, lvl))) if typ == 'PK' else 10 * np.log10(1 + 10 ** (lvl / 10) * H2(typ, FR, fc, q))
        out.append(r)
    return np.array(out)
def fit(S):
    best = {}
    for typ in ('LP', 'BP', 'HP', 'PK'):
        for q in (0.4, 0.6, 0.8, 1.0, 1.4, 2, 3, 4, 6):
            for lvl in range(-12, 25, 2):
                for s in (0.7, 0.85, 1.0, 1.2, 1.4):
                    M = model(typ, q, lvl, s); D = S - M; D -= D.mean(1, keepdims=True); e = np.sqrt(np.mean(D ** 2))
                    if typ not in best or e < best[typ][0]: best[typ] = (e, q, lvl, s)
    return best
if __name__ == '__main__':
    for p in sys.argv[1:]:
        for slow in (True, False):
            S = slices(p, slow)
            print('== %s (%s)' % (p.split('/')[-1], 'slow part' if slow else 'raw'))
            for c, r in zip(TS, S):
                k = np.argmax(r); hi = r[k]; above = np.where(r >= hi - 3)[0]
                print('  t %.1f law %5.0f Hz | peak %5.0f Hz %+.1f dB, -3 dB width %.2f oct | mean below 0.5xpeak %+.1f, above 1.5xpeak %+.1f' % (c, law(c), FR[k], hi, (above.max() - above.min()) / 12, r[FR < FR[k] / 2].mean() if (FR < FR[k] / 2).any() else np.nan, r[FR > FR[k] * 1.5].mean() if (FR > FR[k] * 1.5).any() else np.nan))
            b = fit(S); null = np.sqrt(np.mean((S - S.mean(1, keepdims=True)) ** 2))
            print('  fit rms dB (flat model %.2f): ' % null + '; '.join('%s %.2f (Q %.1f, level %+d dB, law x%.2f)' % (k, *v) for k, v in sorted(b.items(), key=lambda kv: kv[1][0])))
