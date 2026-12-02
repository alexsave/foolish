# ridgehough.py: best descending ridge in a window by a line search over sweep laws (fitting side)
#   law A (linear in octaves): f = fs * 2^(-s (t - ts));  law B (exponential approach): f = fe + (fs - fe) exp(-(t - ts)/tau)
import sys, numpy as np, lab
from scipy.ndimage import uniform_filter1d
p, w0, w1, ts = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
x = lab.load(p, w0, w1 - w0); x = x[::-1].copy() if len(sys.argv) > 5 else x; P, t, f = lab.stft_pow(x, 2048); D = 10 * np.log10(P + 1e-20); D -= np.median(D, 1, keepdims=True); D = np.maximum(D, -10)
t = t + w0; sel = (t >= ts) & (t <= w1); T = t[sel]; DD = D[:, sel]; df = f[1]
def score(fr):
    k = np.round(fr / df).astype(int); ok = (k > 10) & (k < len(f) - 2)
    if ok.sum() < 10: return -99, 0
    v = np.maximum(DD[k[ok], np.where(ok)[0]], np.maximum(DD[k[ok] - 1, np.where(ok)[0]], DD[k[ok] + 1, np.where(ok)[0]]))
    # contrast against the same path one-eighth octave above and below
    k2 = np.round(fr * 1.19 / df).astype(int); k3 = np.round(fr / 1.19 / df).astype(int); ok2 = ok & (k2 < len(f) - 1)
    c = np.median(v - 0.5 * (DD[k2[ok], np.where(ok)[0]] + DD[np.maximum(k3[ok], 0), np.where(ok)[0]])) if ok2.all() else -99
    return c, ok.sum()
best = []
for fs in np.geomspace(3000, 18000, 40):
    for s in np.linspace(0.2, 2.5, 47):
        c, n = score(fs * 2 ** (-s * (T - ts))); best.append((c, 'A', fs, s, 0))
    for fe in (500, 1000, 1500, 2000, 2500, 3000):
        if fe >= fs * 0.7: continue
        for tau in np.geomspace(0.2, 4, 30):
            c, n = score(fe + (fs - fe) * np.exp(-(T - ts) / tau)); best.append((c, 'B', fs, fe, tau))
best.sort(key=lambda r: -r[0])
for r in best[:6]: print('contrast %.2f dB law %s fs %.0f %s' % (r[0], r[1], r[2], ('slope %.2f oct/s' % r[3]) if r[1] == 'A' else ('fe %.0f tau %.2f s' % (r[3], r[4]))))
c, l, fs, a, b = best[0]; fr = fs * 2 ** (-a * (T - ts)) if l == 'A' else a + (fs - a) * np.exp(-(T - ts) / b)
k = np.round(fr / df).astype(int); ok = (k > 10) & (k < len(f) - 2)
prof = [DD[k[i], i] if ok[i] else np.nan for i in range(len(T))]
print('path (t, Hz, dB above row median), every 0.2 s:', ' '.join('%.1f:%.0f/%.0f' % (T[i], fr[i], prof[i]) for i in range(0, len(T), max(1, int(0.2 / (T[1] - T[0]))))))
