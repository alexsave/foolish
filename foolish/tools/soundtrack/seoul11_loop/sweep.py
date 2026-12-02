# sweep.py: f0 trajectory and level of each low sweep after given onsets (fitting side); FFT n, peak in 28-400 Hz, parabolic
import sys, numpy as np, lab
x = lab.load(sys.argv[1]); n = int(sys.argv[2]); ons = [float(v) for v in sys.argv[3].split(',')]
w = np.hanning(n); f = np.fft.rfftfreq(n, 1 / lab.SR); m = np.where((f > 28) & (f < 400))[0]
ref = None
for o in ons:
    row = []
    for dt in (0.02, 0.04, 0.06, 0.08, 0.10, 0.13, 0.16, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5, 0.6):
        c = int((o + dt) * lab.SR); seg = x[max(c - n // 2, 0):c + n // 2]; seg = np.pad(seg, (0, n - len(seg)))
        P = np.abs(np.fft.rfft(seg * w)) ** 2; k = m[np.argmax(P[m])]; a, b, cc = np.log(P[k - 1:k + 2] + 1e-30); d = 0.5 * (a - cc) / (a - 2 * b + cc)
        if ref is None: ref = P[k]
        row.append('%.2f:%.0fHz/%.0f' % (dt, (k + d) * lab.SR / n, 10 * np.log10(P[k] / ref)))
    print('%.3f ' % o + ' '.join(row))
