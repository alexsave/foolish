# ridgeband.py: the broad falling band tracer (fitting side): FFT 2048 Blackman-Harris, log-frequency 12 bins/oct 1-15 kHz,
# gaussian smoothing 0.5 oct x 0.3 s, minus each row's long-term median, argmax per frame; prints the ridge every 0.1 s and its prominence
import sys, numpy as np, lab
from scipy.signal.windows import blackmanharris
from scipy.ndimage import gaussian_filter
p, t0, dur = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
x = lab.load(p, t0, dur); n = 2048; hop = 256; w = blackmanharris(n); pad = np.pad(x, (n // 2, n // 2)); nfr = 1 + (len(pad) - n) // hop
idx = np.arange(n)[None, :] + hop * np.arange(nfr)[:, None]; P = (np.abs(np.fft.rfft(pad[idx] * w, axis=1)) ** 2).T; f = np.fft.rfftfreq(n, 1 / lab.SR)
fc = 1000 * 2 ** (np.arange(0, np.log2(15) * 12 + 1) / 12); L = 10 * np.log10(lab.to_log(P, f, fc) + 1e-20)
L = gaussian_filter(L, (6, 0.3 / (hop / lab.SR))); L -= np.median(L, 1, keepdims=True); t = np.arange(nfr) * hop / lab.SR + t0
k = np.argmax(L, 0); out = []
for c in np.arange(t0 + 0.05, t0 + dur, 0.1):
    i = np.argmin(np.abs(t - c)); out.append('%.1f:%.0f/%.1f' % (c, fc[k[i]], L[k[i], i]))
print(' '.join(out))
if len(sys.argv) > 4:   # save the ridge for the score's curve table
    np.savetxt(sys.argv[4], np.c_[t, fc[k], L[k, np.arange(nfr)]], fmt='%.4f')
