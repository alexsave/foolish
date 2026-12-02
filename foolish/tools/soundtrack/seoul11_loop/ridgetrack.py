# ridgetrack.py: follow the descending ridge (FFT 2048, rows minus time median) from a start point, peak within +-12 percent of a local-slope prediction
import sys, numpy as np, lab
x = lab.load(sys.argv[1], float(sys.argv[2]), float(sys.argv[3])); t0 = float(sys.argv[2]); fs, ts = float(sys.argv[4]), float(sys.argv[5])
P, t, f = lab.stft_pow(x, 2048); D = 10 * np.log10(P + 1e-20); D -= np.median(D, 1, keepdims=True)
from scipy.ndimage import uniform_filter1d
D = uniform_filter1d(D, 3, axis=1)   # light time smoothing
i = np.searchsorted(t, ts - t0); cur = fs; slope = 0.0; tr = []
while i < len(t):
    pred = cur * 2 ** (slope * (t[1] - t[0])); m = np.where((f > pred * 0.9) & (f < pred * 1.1))[0]
    if len(m) == 0: break
    k = m[np.argmax(D[m, i])]; snr = D[k, i]
    if tr and len(tr) > 6: slope = 0.8 * slope + 0.2 * np.log2(f[k] / tr[-1][1]) / (t[1] - t[0])
    tr.append((t[i] + t0, f[k], snr)); cur = f[k]; i += 1
tr = np.array(tr)
for r in tr[::4]: print('%.2f %6.0f %5.1f' % tuple(r), end=' | ')
print()
ok = tr[:, 2] > 6
if ok.sum() > 5:
    a = np.polyfit(tr[ok, 0], np.log2(tr[ok, 1]), 1); b = np.polyfit(tr[ok, 0], tr[ok, 1], 1)
    print('fit (snr>6 dB, %d frames): %.2f oct/s, %.0f Hz/s; f(%.2f)=%.0f f(%.2f)=%.0f' % (ok.sum(), a[0], b[0], tr[ok, 0][0], 2 ** np.polyval(a, tr[ok, 0][0]), tr[ok, 0][-1], 2 ** np.polyval(a, tr[ok, 0][-1])))
    ra = np.std(np.log2(tr[ok, 1]) - np.polyval(a, tr[ok, 0])); rb = np.std(np.log2(tr[ok, 1]) - np.log2(np.maximum(np.polyval(b, tr[ok, 0]), 1)))
    print('residual (octaves): exponential(linear in oct) %.3f, linear in Hz %.3f' % (ra, rb))
