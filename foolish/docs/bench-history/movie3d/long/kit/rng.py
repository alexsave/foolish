"""The one source of random draws (STORYBOARD 4.10). Change SEED here and every draw changes.
Make each draw in rig units, in build() or at import, and never in pose()."""
import random
import zlib

SEED = 0x5eed


def _seed(name): return (SEED << 32) | zlib.crc32(name.encode())


def rng(name):
    """A generator for one named use. The same name gives the same draws in every scene and process."""
    return random.Random(_seed(name))


def nrng(name):
    """The same for numpy arrays."""
    import numpy as np
    return np.random.default_rng(_seed(name))
