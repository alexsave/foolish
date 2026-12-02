# lowtrack.py: f0 (peak, parabolic) and level of the strongest partial in 25-140 Hz over time (fitting side)
import sys, numpy as np, lab
x = lab.load(sys.argv[1]); n = 16384; hop = 441; w = np.hanning(n); pad = np.pad(x, (n // 2, n // 2)); nfr = 1 + (len(pad) - n) // hop
idx = np.arange(n)[None, :] + hop * np.arange(nfr)[:, None]; P = np.abs(np.fft.rfft(pad[idx] * w, axis=1)) ** 2; f = np.fft.rfftfreq(n, 1 / lab.SR)
lo, hi = float(sys.argv[2]) if len(sys.argv) > 2 else 25, float(sys.argv[3]) if len(sys.argv) > 3 else 140
m = np.where((f > lo) & (f < hi))[0]; ref = P.max()
for i in range(0, nfr, int(sys.argv[4]) if len(sys.argv) > 4 else 5):
    k = m[np.argmax(P[i, m])]; a, b, c = np.log(P[i, k - 1:k + 2] + 1e-30); d = 0.5 * (a - c) / (a - 2 * b + c)
    print('%.2f %6.1f Hz %6.1f dB' % (i * hop / lab.SR, (k + d) * lab.SR / n, 10 * np.log10(P[i, k] / ref)))
