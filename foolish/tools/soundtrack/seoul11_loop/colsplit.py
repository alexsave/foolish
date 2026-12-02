# colsplit.py: split the original's 3-12 kHz noise into a SLOW part (per-frequency running median over 0.6 s = the sweep/bed)
# and a FAST part (power above it = the glidy columns); measure each column's rise and its fall to -6/-12/-20 dB, on the
# fast part and on the unsplit band for comparison; optional chart (fitting side)
import sys, numpy as np, lab
from scipy.signal.windows import blackmanharris
from scipy.ndimage import median_filter
p = sys.argv[1]; x = lab.load(p); n = 1024; hop = 128; w = blackmanharris(n); pad = np.pad(x, (n // 2, n // 2)); nfr = 1 + (len(pad) - n) // hop
idx = np.arange(n)[None, :] + hop * np.arange(nfr)[:, None]; P = (np.abs(np.fft.rfft(pad[idx] * w, axis=1)) ** 2).T; f = np.fft.rfftfreq(n, 1 / lab.SR); dt = hop / lab.SR; t = np.arange(nfr) * dt
m = (f >= 3000) & (f <= 12000); Pm = P[m]
slow = 10 ** (median_filter(10 * np.log10(Pm + 1e-20), size=(1, int(0.6 / dt) | 1)) / 10); fast = np.maximum(Pm - slow, 0)
E_all = 10 * np.log10(Pm.sum(0) + 1e-20); E_fast = 10 * np.log10(fast.sum(0) + 1e-20); E_slow = 10 * np.log10(slow.sum(0) + 1e-20)
ON = [0.0, 0.6175, 1.6487, 1.93, 2.8675, 3.1488, 3.5238, 4.555, 5.1175, 5.3987, 5.7737]; ON = ON + [o + 6 for o in ON]
AL = [0.43, 0.1875, 0.1875, 0.1875, 0.1875, 0.2813, 0.2813, 0.2813, 0.2813, 0.2813, 0.2813] * 2
def meas(E, o, L):
    a, b = int(max(o - 0.05, 0) / dt), int(min(o + 0.15, 11.99) / dt); i = a + np.argmax(E[a:b]); pk = E[i]
    lo = int(max(o - 0.1, 0) / dt); base = np.min(E[lo:i + 1]); j = lo
    while j < i and E[j] < pk - 0.9 * (pk - base): j += 1   # 10 percent (in dB) above the base: rise start
    out = [t[i] - t[j]]
    for d in (6, 12, 20):
        k = i
        while k < len(E) - 1 and E[k] > pk - d and t[k] < o + L + 1.0: k += 1
        out.append(t[k] - (o + L))   # time past the end of Alex's note
    return t[i], pk, out
print('note_on  Alex_len | FAST: peak_t rise  -6/-12/-20 dB after note end | ALL (unsplit 3-12 kHz): -6/-12/-20 | slow-part level at peak re fast')
res = []
for o, L in zip(ON, AL):
    tf, pf, mf = meas(E_fast, o, L); ta, pa, ma = meas(E_all, o, L); i = int(tf / dt)
    res.append((mf, ma)); print('%6.3f %5.3f | %6.3f %4.0fms %+5.0f %+5.0f %+5.0f ms | %+5.0f %+5.0f %+5.0f ms | %+.1f dB' % (o, L, tf, mf[0] * 1000, mf[1] * 1000, mf[2] * 1000, mf[3] * 1000, ma[1] * 1000, ma[2] * 1000, ma[3] * 1000, E_slow[i] - pf))
mf = np.array([r[0] for r in res]); ma = np.array([r[1] for r in res])
print('MEDIAN fast: rise %.0f ms, -6 %+.0f, -12 %+.0f, -20 %+.0f ms past note end | unsplit: -6 %+.0f, -12 %+.0f, -20 %+.0f' % tuple(np.r_[np.median(mf, 0) * 1000, np.median(ma[:, 1:], 0) * 1000]))
if len(sys.argv) > 2:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(3, 1, figsize=(16, 9), sharex=True); mx = 10 * np.log10(Pm.max())
    for ax, A, nm in ((axs[0], Pm, 'original 3-12 kHz'), (axs[1], slow, 'SLOW part (0.6 s running median per bin): the sweep / bed'), (axs[2], fast, 'FAST part (above the slow part): the columns')):
        ax.pcolormesh(t, f[m], 10 * np.log10(A + 1e-20) - mx, vmin=-70, vmax=0, cmap='magma', shading='auto'); ax.set_ylabel(nm, fontsize=8)
        for o in ON: ax.axvline(o, color='c', lw=0.5, alpha=0.6)
    axs[0].set_title('%s: slow/fast split, FFT 1024 BH (cyan = Alex glidy onsets)' % p.split('/')[-1]); fig.tight_layout(); fig.savefig(sys.argv[2], dpi=60)
