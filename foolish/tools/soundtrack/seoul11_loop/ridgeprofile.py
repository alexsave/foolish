# ridgeprofile.py FILE... : the ridge's own cross-section: per frame (FFT 4096 BH, hop 256, 0.25-2.4 s of each loop) centred on the cutoff law
# of the cutoff law, the spectrum re-sampled on an octave offset grid around that peak, frames averaged in dB, minus the median of the +-1..1.5 oct flanks
import sys, numpy as np, lab
from scipy.signal.windows import blackmanharris
def law(t): return 2000 + 13000 * np.exp(-(t - 0.1) / 0.94)
OFF = np.linspace(-1.5, 1.5, 121)
def profile(p):
    x = lab.load(p); n = 4096; hop = 256; w = blackmanharris(n); pad = np.pad(x, (n // 2, n // 2)); nfr = 1 + (len(pad) - n) // hop
    idx = np.arange(n)[None, :] + hop * np.arange(nfr)[:, None]; P = (np.abs(np.fft.rfft(pad[idx] * w, axis=1)) ** 2); f = np.fft.rfftfreq(n, 1 / lab.SR); t = np.arange(nfr) * hop / lab.SR
    acc = []
    for i in range(nfr):
        lt = t[i] % 6
        if not (0.25 <= lt <= 2.4) or t[i] > 12: continue
        fc = law(lt)   # aligned on the fitted law, not on a per-frame peak (picking the max of noise would make a spike by itself)
        fr = fc * 2 ** OFF; ok = fr < 20000
        L = np.full(len(OFF), np.nan); L[ok] = 10 * np.log10(np.interp(fr[ok], f, P[i]) + 1e-20); acc.append(L)
    A = np.nanmean(np.array(acc), 0); fl = (np.abs(OFF) >= 1) & (np.abs(OFF) <= 1.5) & ~np.isnan(A); A = A - np.nanmedian(A[fl])
    c = np.argmin(np.abs(OFF)); h = A[c]; above = np.where(A >= h - 3)[0]; above = above[np.abs(OFF[above]) < 0.6]
    lo = A[(OFF > -1.0) & (OFF < -0.5)].mean(); hi = A[(OFF > 0.5) & (OFF < 1.0)].mean()
    return A, h, OFF[above].max() - OFF[above].min(), lo, hi
if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    out = sys.argv[1]; fig, ax = plt.subplots(figsize=(10, 5))
    for a in sys.argv[2:]:
        nm, p = a.split('=', 1); A, h, wd, lo, hi = profile(p)
        print('%-28s ridge height %+.1f dB over the +-1-1.5 oct flanks, -3 dB width %.2f oct, mean -1..-0.5 oct %+.1f, +0.5..+1 oct %+.1f' % (nm, h, wd, lo, hi))
        ax.plot(OFF, A, label='%s: %+.1f dB, %.2f oct' % (nm, h, wd))
    ax.axvline(0, color='k', lw=0.5); ax.set_xlabel('octaves from the cutoff law 2k+13k exp(-(t-0.1)/0.94) (frame by frame, 0.25-2.4 s of both loops)'); ax.set_ylabel('dB re flanks'); ax.legend(); ax.grid(alpha=0.3)
    ax.set_title('Seoul 11 noise sweep: the ridge cross-section, original vs ours'); fig.tight_layout(); fig.savefig(out, dpi=80)
