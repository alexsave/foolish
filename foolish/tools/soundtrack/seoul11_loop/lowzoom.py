# lowzoom.py: 25-500 Hz zoom of several signals (fitting-side chart)
import sys, numpy as np, lab
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
out = sys.argv[1]; title = sys.argv[2]; items = [a.split('=', 1) for a in sys.argv[3:]]
fig, axs = plt.subplots(len(items), 1, figsize=(16, 2.4 * len(items)))
for ax, (nm, p) in zip(axs, items):
    x = lab.load(p); n = 8192; hop = 256; w = np.hanning(n); pad = np.pad(x, (n // 2, n // 2)); nfr = 1 + (len(pad) - n) // hop
    idx = np.arange(n)[None, :] + hop * np.arange(nfr)[:, None]; P = np.abs(np.fft.rfft(pad[idx] * w, axis=1)).T ** 2; f = np.fft.rfftfreq(n, 1 / lab.SR)
    m = (f > 25) & (f < 500); D = 10 * np.log10(P[m] + 1e-12); D -= D.max(); t = np.arange(nfr) * hop / lab.SR
    ax.pcolormesh(t, f[m], D, vmin=-60, vmax=0, cmap='magma', shading='auto'); ax.set_yscale('log'); ax.set_yticks([30, 50, 80, 130, 200, 300, 450]); ax.set_yticklabels(['30', '50', '80', '130', '200', '300', '450'])
    for b in np.arange(lab.GRID0, 12, lab.BEAT): ax.axvline(b, color='w', lw=0.3 if round((b - lab.GRID0) / lab.BEAT) % 4 else 1, alpha=0.5)
    ax.set_ylabel(nm); ax.set_xticks(np.arange(0, 12.01, 0.375 * 2))
axs[0].set_title(title); fig.tight_layout(); fig.savefig(out, dpi=70)
