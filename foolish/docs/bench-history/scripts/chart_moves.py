#!/usr/bin/env python3
"""moves/s over commit date, arm r1, from the kept summary.txt of every run (mean of the runs)."""
import os, re, subprocess, statistics, datetime as dt
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

BH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = "/Users/alex/Dev/foolish-bench-history-raw"
RUN_RE = re.compile(r"^(M-?\d+(?:fix)?)-(hum|sat)(\d+)-(r1)-(s\d|L|sb)-(\d+)$")
rows = {}
for l in open(f"{BH}/scripts/milestones.txt"):
    p = l.split()
    if len(p) > 2 and re.match(r"^M-?\d+(fix)?$", p[0]):
        rows[p[0]] = p[1]
for _r in ("M-5", "M2"): rows.pop(_r, None)
date = {}
for r, c in rows.items():
    d = subprocess.run(["git", "-C", BH, "show", "-s", "--format=%cs", c], capture_output=True, text=True).stdout.strip()
    date[r] = dt.date.fromisoformat(d)
vals = {}
for root in [f"{BH}/results/{t}" for t in ("trip1", "m6", "lambda1", "sb")] + [f"{RAW}/lambda1", f"{RAW}/sb"]:
    if not os.path.isdir(root):
        continue
    for n in os.listdir(root):
        m = RUN_RE.match(n)
        if not m:
            continue
        f = next((x for x in (f"{root}/{n}/summary.txt", f"{root}/{n}/load/summary.txt") if os.path.isfile(x)), None)
        if not f:
            continue
        s = dict(l.strip().split("=", 1) for l in open(f) if "=" in l)
        try:
            v = float(s.get("moves_per_s", "nan"))
        except ValueError:
            continue
        if v != v:
            continue
        vals.setdefault((m.group(1), m.group(2) + m.group(3)), {})[n] = v
def mean(r, shape):
    d = vals.get((r, shape))
    return statistics.mean(d.values()) if d else None
def rng(r, shape):
    d = vals.get((r, shape))
    return (max(min(d.values()), 1/60), max(max(d.values()), 1/60)) if d else (None, None)
def whisk(pts, shape_of, col):
    for d, v, r in pts:
        lo, hi = rng(r, shape_of(r))
        if lo is None or hi - lo < 1e-9: continue
        ax.errorbar([d], [v], yerr=[[v - lo], [hi - v]], fmt="none", ecolor=col, elinewidth=1.2, capsize=4, capthick=1.2, alpha=0.75, zorder=2)
SB = lambda r: r.startswith("M-") and r != "M-6" or r in ("M0", "M1")
hum, sat = [], []
for r in rows:
    h = mean(r, "hum96")
    s = mean(r, "sat40" if SB(r) else "sat96")
    if h is not None: hum.append((date[r], max(h, 1/60), r))
    if s is not None: sat.append((date[r], max(s, 1/60), r))
hum.sort(); sat.sort()
hum0, sat0 = hum, sat
fixes = [(x, c) for x in (hum, sat) for c in [t for t in x if t[2].endswith("@none")]]
hum = [t for t in hum if not t[2].endswith("@none")]; sat = [t for t in sat if not t[2].endswith("@none")]

INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
C1, C2 = "#257de0", "#f47230"
fig, ax = plt.subplots(figsize=(12, 6.5), dpi=150)
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
for sp in ("left", "bottom"): ax.spines[sp].set_color(GRID)
ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
ax.plot([d for d, _, _ in sat], [v for _, v, _ in sat], "-o", color=C2, lw=2, ms=8, mec="white", mew=2, label="saturation (sat96; Supabase rows sat40; Lambda capped at 500 by the client)")
ax.plot([d for d, _, _ in hum], [v for _, v, _ in hum], "-o", color=C1, lw=2, ms=8, mec="white", mew=2, label="human pace, 96 games (about 48 moves/s offered)")
whisk(hum0, lambda r: "hum96", C1); whisk(sat0, lambda r: "sat40" if SB(r) else "sat96", C2)
for series, (d, v, r) in fixes:
    col = C1 if series is not None and any(t is not None for t in []) else None
for x, col in ((hum, C1), (sat, C2)):
    pass
def fixdraw(lst, col):
    for d, v, r in lst:
        base = next(t for t in (hum if col == C1 else sat) if t[2] == r[:-3])
        ax.plot([base[0], d], [base[1], v], ls=(0, (2, 2)), lw=1.2, color=col)
        ax.plot([d], [v], "o", ms=9, mfc="white", mec=col, mew=2)
        ax.annotate(r, (d, v), xytext=(8, -3), textcoords="offset points", fontsize=8, color=INK)
fixdraw([t for x, t in fixes if x is hum0], C1); fixdraw([t for x, t in fixes if x is sat0], C2)
SOFF = {"M1": (-6, -14, "right"), "M2fix": (-8, 2, "right"), "M3": (8, -2, "left"), "M4": (-8, -3, "right"), "M5": (-8, 2, "right"), "M6": (-8, 2, "right"), "M7": (0, 9, "center"), "M-2": (-6, 6, "right"), "M-1": (6, 6, "left")}
for d, v, r in sat:
    dx, dy, ha = SOFF.get(r, (0, 9, "center"))
    ax.annotate(r, (d, v), xytext=(dx, dy), textcoords="offset points", ha=ha, fontsize=8, color=INK)
for d, v, r in hum:
    if v <= 1/60 + 1e-9 or r in ("M-6", "M-5fix", "M2fix"):
        ax.annotate(r, (d, v), xytext=(0, -15), textcoords="offset points", ha="center", fontsize=8, color=INK2)
ax.axhline(48, color=INK2, lw=1, ls=(0, (2, 3)))
ax.text(dt.date(2025, 6, 1), 52, "48 moves/s offered at hum96", fontsize=8, color=INK2)
ax.set_yscale("log")
ax.set_ylim(1/100, 2e5)
ax.set_ylabel("moves/s (log), arm r1 in us-east-1\nmean of runs, bars = min to max run", color=INK)
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda y, _: "<1/60" if abs(y - 1/60) < 1e-6 else (f"{y:g}" if y >= 1 else f"{y:g}")))
ax.set_yticks([1/60, 0.1, 1, 10, 100, 1000, 10000, 100000])
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.tick_params(colors=INK2, labelsize=9)
ax.set_title("foolish backend: moves/s over commit date", loc="left", color=INK, fontsize=14, pad=14)
ax.legend(loc="upper left", frameon=False, fontsize=9, labelcolor=INK)
fig.text(0.01, 0.01, "M-5 and M2 are shown as their minimal-fix rows (M-5fix: start push; M2fix: WebSocket throttle raised).", fontsize=8, color=INK2)
fig.tight_layout(rect=(0, 0.03, 1, 1))
out = f"{BH}/charts/moves_over_time.png"
fig.savefig(out); print(out)
for r in rows: print(r, date[r], mean(r, "hum96"), mean(r, "sat40" if SB(r) else "sat96"), len(vals.get((r, "hum96"), {})))
