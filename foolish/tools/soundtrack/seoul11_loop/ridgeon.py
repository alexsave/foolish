# ridgeon.py: contrast (dB above the paths a sixth of an octave above and below) along one fixed sweep law, for several files; fitting side
import sys, numpy as np, lab
fs, fe, tau, ts, te = [float(v) for v in sys.argv[1].split(',')]
for p in sys.argv[2:]:
    x = lab.load(p, 0, 12); P, t, f = lab.stft_pow(x, 2048); D = 10 * np.log10(P + 1e-20); D -= np.median(D, 1, keepdims=True)
    sel = np.where((t >= ts) & (t <= te))[0]; fr = fe + (fs - fe) * np.exp(-(t[sel] - ts) / tau); df = f[1]
    k = np.round(fr / df).astype(int); k2 = np.round(fr * 1.12 / df).astype(int); k3 = np.round(fr / 1.12 / df).astype(int)
    on = np.maximum(D[k, sel], np.maximum(D[k - 1, sel], D[k + 1, sel])); off = 0.5 * (D[np.minimum(k2, len(f) - 1), sel] + D[k3, sel])
    c = on - off; q = [np.median(c[(t[sel] >= a) & (t[sel] < a + 0.5)]) for a in np.arange(ts, te, 0.5)]
    print('%-40s median %.1f dB; per 0.5 s: %s' % (p.split('/')[-1][:40], np.median(c), ' '.join('%.0f' % v for v in q)))
