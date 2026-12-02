# bastrack.py: f0 (FFT 8192 peak, parabolic, 25-90 Hz) and harmonic levels h2,h3 re h1 of the bass, every 20 ms (fitting side)
import sys, numpy as np, lab
x = lab.load(sys.argv[1]); n = 8192; w = np.hanning(n); f = np.fft.rfftfreq(n, 1 / lab.SR); m = np.where((f > 25) & (f < 90))[0]; ref = None
t0, t1 = float(sys.argv[2]), float(sys.argv[3])
for c in np.arange(t0, t1, 0.02):
    i = int(c * lab.SR); seg = x[max(i - n // 2, 0):i + n // 2]; seg = np.pad(seg, (0, n - len(seg))); P = np.abs(np.fft.rfft(seg * w)) ** 2
    k = m[np.argmax(P[m])]; a, b, cc = np.log(P[k - 1:k + 2] + 1e-30); d = 0.5 * (a - cc) / (a - 2 * b + cc); f0 = (k + d) * lab.SR / n
    if ref is None: ref = P.max()
    h = [10 * np.log10(P[int(round(j * f0 * n / lab.SR)) - 1:int(round(j * f0 * n / lab.SR)) + 2].max() / P[k]) for j in (2, 3, 4)]
    print('%.2f %5.1f %4.0f | %3.0f %3.0f %3.0f' % (c, f0, 10 * np.log10(P[k] / ref), *h))
