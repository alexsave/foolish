"""Loudness meter (ITU-R BS.1770 K-weighting, 48 kHz) and true peak, for the long score.
Used by score.py and check_sound.py. numpy and scipy only."""
import numpy as np
from scipy.signal import lfilter, resample_poly

SR = 48000
_B1, _A1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585]
_B2, _A2 = [1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621]


def kweight(x):
    """x has shape (2, n). The result has the same shape."""
    return lfilter(_B2, _A2, lfilter(_B1, _A1, x, axis=1), axis=1)


def block_power(x, win=.4, step=.1):
    """Mean square of the K-weighted signal (summed over the two channels) for each block."""
    z = kweight(x.astype(np.float64)) ** 2
    c = np.concatenate([[0], np.cumsum(z.sum(0))])
    w, s = int(win * SR), int(step * SR)
    i = np.arange(0, max(1, z.shape[1] - w + 1), s)
    return (c[np.minimum(i + w, len(c) - 1)] - c[i]) / w


def lufs(p):
    return -.691 + 10 * np.log10(np.maximum(p, 1e-12))


def integrated(x):
    """Gated integrated loudness (absolute gate -70, relative gate -10)."""
    p = block_power(x)
    p = p[lufs(p) > -70]
    if not len(p):
        return -70.0
    g = lufs(p.mean()) - 10
    return float(lufs(p[lufs(p) > g].mean()))


def mean_loudness(x):
    """Ungated loudness of a range: the level that the ear tracks in a scene."""
    z = kweight(x.astype(np.float64)) ** 2
    return float(lufs(z.sum(0).mean()))


def true_peak_db(x):
    """True peak by 4 times oversampling, in dBFS."""
    y = resample_poly(x.astype(np.float64), 4, 1, axis=1)
    return float(20 * np.log10(max(np.abs(y).max(), 1e-9)))
