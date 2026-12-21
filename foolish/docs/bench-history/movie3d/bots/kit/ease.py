"""Easing. Every function is pure and clamps its input."""
import math


def cl(x): return 0.0 if x < 0 else 1.0 if x > 1 else x
def seg(t, a, b): return cl((t - a) / (b - a)) if b > a else float(t >= a)
def sm(x): x = cl(x); return x * x * (3 - 2 * x)
def smer(x): x = cl(x); return x ** 3 * (x * (6 * x - 15) + 10)
def outb(x): x = cl(x) - 1; return 1 + 2.4 * x ** 3 + 1.4 * x * x      # overshoots, then settles
def inc(x): x = cl(x); return x * x * x
def outc(x): return 1 - inc(1 - cl(x))
def lerp(a, b, x): return a + (b - a) * x
def span(t, a, b, i=.5, o=.5):
    """0, then up to 1 in `i` seconds from a, then back to 0 in `o` seconds before b."""
    return sm(seg(t, a, a + i)) * (1 - sm(seg(t, b - o, b)))
def bump(x): x = cl(x); return 4 * x * (1 - x)
def ring_down(t, f=9.0, d=1.6):
    """A hit at t = 0 that rings and dies: for a bell, a lock, a doll that lands."""
    return 0.0 if t < 0 else math.exp(-t * d) * math.sin(t * f)
