# stemchart.py: FFT-n spectrogram of each solo stem of one work dir plus the original mix (same dB scale re the original's max)
import sys, os, numpy as np, lab
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
w, out, n = sys.argv[1], sys.argv[2], int(sys.argv[3]); fmin = float(sys.argv[4]) if len(sys.argv) > 4 else 30
items = [('original mix', lab.load('/Users/alex/Dev/lyria-cities/3_seoul/se_11_song_club_mix.mp3'))]
gains = {}
for d in sorted(os.listdir(w)):
    if d.startswith('st_') and os.path.exists(w + '/' + d + '/full_solo.wav'): items.append((d[3:], lab.load(w + '/' + d + '/full_solo.wav')))
mixr = lab.load(w + '/o_mix/full_solo.wav'); g = lab.gain_match(items[0][1], mixr)
items.insert(1, ('ours mix', mixr * g)); items = [items[0], items[1]] + [(a, x * g) for a, x in items[2:]]
fig, axs = plt.subplots(len(items), 1, figsize=(16, 1.9 * len(items)), sharex=True)
P0, t, f = lab.stft_pow(items[0][1], n); mx = 10 * np.log10(P0.max()); m = f >= fmin
for ax, (nm, x) in zip(axs, items):
    P, t, f = lab.stft_pow(x, n); ax.pcolormesh(t, f[m], 10 * np.log10(P[m] + 1e-20) - mx, vmin=-80, vmax=0, cmap='magma', shading='auto'); ax.set_yscale('log'); ax.set_ylabel(nm)
    for b in np.arange(lab.GRID0, 12, lab.BEAT * 4): ax.axvline(b, color='w', lw=0.5, alpha=0.5)
axs[0].set_title('%s: stems, FFT %d, same scale (dB re original max)' % (os.path.basename(w), n)); axs[-1].set_xticks(np.arange(0, 12.01, 0.75))
fig.tight_layout(); fig.savefig(out, dpi=60)
