#!/usr/bin/env python3
"""Server time per move request over commit date, hum96 r1 (no queueing), mean of the runs.
Supabase: edge function execution_time p50 (all calls, wall). Lambda: duration p50 (wall).
Self-hosted (M-6 Express, M4-M7 cbase): server CPU per move (the box's CPU over the window / moves)."""
import os, re, json, subprocess, statistics, datetime as dt
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as mdates, matplotlib.ticker as tk
BH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = "/Users/alex/Dev/foolish-bench-history-raw"
RUN_RE = re.compile(r"^(M-?\d+(?:fix)?)-hum96-r1-(s\d|L|sb)-(\d+)$")
rows = {}
for l in open(f"{BH}/scripts/milestones.txt"):
    p = l.split()
    if len(p) > 2 and re.match(r"^M-?\d+(fix)?$", p[0]): rows[p[0]] = p[1]
for _r in ("M-5", "M2"): rows.pop(_r, None)
date = {r: dt.date.fromisoformat(subprocess.run(["git","-C",BH,"show","-s","--format=%cs",c],capture_output=True,text=True).stdout.strip()) + dt.timedelta() for r,c in rows.items()}
vals, kind = {}, {}
seen = set()
for root in [f"{BH}/results/{t}" for t in ("trip1","m6","lambda1","sb")] + [f"{RAW}/lambda1", f"{RAW}/sb"]:
    if not os.path.isdir(root): continue
    for n in sorted(os.listdir(root)):
        m = RUN_RE.match(n)
        if not m or n in seen: continue
        d = f"{root}/{n}"; v = None
        if m.group(2) == "sb" and os.path.isfile(f"{d}/fn.txt"):
            t = open(f"{d}/fn.txt").read().split("# all functions\n")
            if len(t) > 1: v = json.loads(t[1].split("\n")[0]).get("p50_ms"); kind[m.group(1)] = "sb"
        elif m.group(2) == "L" and os.path.isfile(f"{d}/lambda.txt"):
            for l in open(f"{d}/lambda.txt"):
                if l.startswith("duration_p50_ms"): v = float(l.split()[1]); kind[m.group(1)] = "L"
        else:
            f = f"{d}/summary.txt"
            if os.path.isfile(f):
                s = dict(l.strip().split("=",1) for l in open(f) if "=" in l)
                try: v = float(s["server_cpu_us_per_move"]) / 1000; kind[m.group(1)] = "cpu"
                except (KeyError, ValueError): pass
        if v is not None and v == v:
            seen.add(n); vals.setdefault(m.group(1), []).append(v)
pts = sorted((date[r], statistics.mean(v), r) for r, v in vals.items() if r in rows)
def whisk():
    for d, v, r in pts:
        lo, hi = min(vals[r]), max(vals[r])
        if hi - lo < 1e-12: continue
        ax.errorbar([d], [v], yerr=[[v - lo], [hi - v]], fmt="none", ecolor=COL[kind[r]], elinewidth=1.2, capsize=4, capthick=1.2, alpha=0.75, zorder=2)
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
COL = {"sb": "#00b894", "L": "#f47230", "cpu": "#257de0"}
NAME = {"sb": "Supabase edge function, wall time p50", "L": "Lambda duration p50 (wall)", "cpu": "self-hosted box: server CPU per move (Express, cbase)"}
fig, ax = plt.subplots(figsize=(12, 6.5), dpi=150)
for sp in ("top","right"): ax.spines[sp].set_visible(False)
for sp in ("left","bottom"): ax.spines[sp].set_color(GRID)
ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
whisk()
main = [p for p in pts if not p[2].endswith("@none")]
ax.plot([d for d,_,_ in main], [v for _,v,_ in main], "-", color="#c8c8c8", lw=1.5, zorder=1)
for k in ("sb","L","cpu"):
    q = [p for p in main if kind[p[2]] == k]
    ax.plot([d for d,_,_ in q], [v for _,v,_ in q], "o", ms=9, color=COL[k], mec="white", mew=2, label=NAME[k], zorder=3)
for d, v, r in pts:
    if r.endswith("@none"):
        b = next(p for p in main if p[2] == r[:-3])
        ax.plot([b[0], d], [b[1], v], ls=(0,(2,2)), lw=1.2, color=COL[kind[r]])
        ax.plot([d], [v], "o", ms=9, mfc="white", mec=COL[kind[r]], mew=2, zorder=3)
        ax.annotate(r, (d, v), xytext=(8, 4), textcoords="offset points", fontsize=8, color=INK)
    else:
        lab = f"{v*1000:.0f} us" if v < 1 else f"{v:.0f} ms"
        OFF = {"M-3": (-22, 8, "right"), "M-2": (0, -26, "center"), "M1": (-14, 6, "right"), "M2fix": (-14, -16, "right"), "M3": (12, -6, "left"), "M4": (12, -6, "left"), "M5": (-12, -14, "right"), "M6": (0, 12, "center"), "M7": (12, -12, "left")}
        dx, dy, ha = OFF.get(r, (0, 10, "center"))
        ax.annotate(f"{r} {lab}" if r in OFF else f"{r}\n{lab}", (d, v), xytext=(dx, dy), textcoords="offset points", ha=ha, fontsize=7.5, color=INK, linespacing=1.1)
ax.set_yscale("log"); ax.set_ylim(0.01, 3000)
ax.yaxis.set_major_formatter(tk.FuncFormatter(lambda y,_: f"{y*1000:g} us" if y < 1 else f"{y:g} ms"))
ax.set_ylabel("server time per move (log), hum96, r1\nmean of runs, bars = min to max run", color=INK)
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y")); ax.tick_params(colors=INK2, labelsize=9)
ax.set_title("foolish backend: server time per move over commit date", loc="left", color=INK, fontsize=14, pad=14)
ax.legend(loc="upper right", frameon=False, fontsize=9, labelcolor=INK)
fig.text(0.01, 0.01, "Hosted platforms show wall time inside the function (their CPU cannot be seen); self-hosted rows show CPU per move, which also covers the pushes. M-5 and M2 are shown as their minimal-fix rows.", fontsize=8, color=INK2)
fig.tight_layout(rect=(0,0.03,1,1))
out = f"{BH}/charts/server_time.png"; fig.savefig(out); print(out)
for d,v,r in pts: print(r, kind[r], round(v,4), len(vals[r]))
