# ridge.py: the original's 500 Hz-16 kHz band at FFT 2048 and 8192, each row minus its own median over time (ridges stand out); fitting side
import sys, numpy as np, lab
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
p, out, t0, dur = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
x = lab.load(p, t0, dur)
fig, axs = plt.subplots(2, 1, figsize=(16, 9))
for ax, n in zip(axs, (2048, 8192)):
    P, t, f = lab.stft_pow(x, n); m = (f > 300) & (f < 16000); D = 10 * np.log10(P[m] + 1e-20); D -= np.median(D, 1, keepdims=True)
    ax.pcolormesh(t + t0, f[m], D, vmin=-5, vmax=20, cmap='magma', shading='auto'); ax.set_yscale('log'); ax.set_ylabel('FFT %d' % n)
    ax.set_yticks([400, 800, 1600, 3200, 6400, 12800]); ax.set_yticklabels(['400', '800', '1.6k', '3.2k', '6.4k', '12.8k'])
    for b in np.arange(lab.GRID0, dur, lab.BEAT * 4): ax.axvline(b + t0, color='w', lw=0.6, alpha=0.5)
axs[0].set_title('%s %.0f-%.0f s, rows minus their time median' % (p.split('/')[-1], t0, t0 + dur)); fig.tight_layout(); fig.savefig(out, dpi=65)
