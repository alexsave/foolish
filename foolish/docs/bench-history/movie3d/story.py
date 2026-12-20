"""The timeline: what each row shows and when. Shared by film.py, hud.py and score.py."""
import math

FPS = 60
Q = 0.88                          # scale of doll k+1 against doll k
DELTA = math.log(1 / Q) * 11 / 2  # turn per row; this slope follows a vine of the (11, -2) log-polar floor
INTRO = 9.0
TR = 1.5                          # the unpack move at the start of each row

# Numbers: RESULTS.md. ms = move p50, hum96 r1; sat = moves/s at saturation, r1 (sat40 on Supabase, sat96 on the rest).
R = [
    dict(n="M0", t="One Express process", s="A 1 s timer sends every push", ms=1.14, sat=55.5, dur=13.0),
    dict(n="M1", t="Supabase, one function per action", s="About 10 REST calls in sequence, and lock tables", ms=1178, sat=13.1, dur=15.0, fix=1),
    dict(n="M2", t="A faster copy of the game", s="The lock tables stay", ms=474, sat=7.2, dur=7.0),
    dict(n="M3", t="The locks leave", s="A version check guards each commit", ms=149, sat=26.5, dur=10.0),
    dict(n="M4", t="One broadcast, not three", s="A commit sends one POST to Realtime", ms=138, sat=39.0, dur=6.5),
    dict(n="M5", t="JSON becomes packed bytes", s="The function checks the token itself", ms=532, sat=27.7, dur=6.5),
    dict(n="M6", t="The C kernel arrives", s="The rules run as WASM in the function", ms=80.4, sat=154.6, dur=9.5),
    dict(n="M7", t="The city bots move in", s="The last Supabase build", ms=60.4, sat=151.5, dur=5.5),
    dict(n="M8", t="Lambda and DynamoDB", s="One C binary that exists only during a call", ms=68.0, sat=333.5, dur=12.0, fix=1),
    dict(n="M9", t="One write, MQTT pushes", s="The load test stops at 500 moves/s here", ms=19.1, sat=393.6, dur=8.0),
    dict(n="M10", t="One small machine", s="SQLite on the local disk of a t4g.nano", ms=0.37, sat=9753, dur=13.0),
    dict(n="M11", t="A journal", s="A move appends one record", ms=0.21, sat=18637, dur=9.0),
    dict(n="M12", t="Four workers become one", s="Deltas, and threads pinned to cores", ms=0.23, sat=33609, dur=7.5),
    dict(n="M13", t="No view without a viewer", s="An absent seat costs nothing", ms=0.21, sat=52672, dur=8.0),
]
t = INTRO
for r in R:
    r["t0"] = t
    t += r["dur"]
FIN = t                 # the finale starts
COUNT0, COUNT1 = FIN + 3.0, FIN + 15.0   # one real second, slowed to 12 s
HOLD = COUNT1 + 5.5
TOTAL = HOLD + 6.5
FRAMES = int(TOTAL * FPS)
N = [round(r["sat"]) for r in R]         # cards in each stack: one card is one move

# The hero card: run window in row time, then the stops. Times are screen times, not real ones; the HUD counts real ms.
REST = ["doll", "pgrest", "pg", "pgrest"]
PATH = {
    0: (3.0, 9.6, ["A", "doll", "B"]),
    1: (5.2, 13.2, ["A", "kong", "doll", "gotrue"] + REST * 10 + ["doll", "rt", "B"]),
    2: (2.2, 5.9, ["A", "kong", "doll", "gotrue"] + REST * 10 + ["doll", "rt", "B"]),
    3: (5.4, 8.6, ["A", "kong"] + REST + ["doll", "rt", "B"]),
    4: (2.0, 5.2, ["A", "kong"] + REST + ["doll", "rt", "B"]),
    5: (2.0, 5.2, ["A", "kong"] + REST + ["doll", "rt", "B"]),
    6: (5.6, 8.2, ["A", "kong"] + REST + ["doll", "rt", "B"]),
    7: (2.2, 4.4, ["A", "kong"] + REST + ["doll", "rt", "B"]),
    8: (6.0, 10.0, ["A", "furl", "doll", "dyn", "doll", "apigw", "B"]),
    9: (3.6, 6.2, ["A", "furl", "doll", "dyn", "doll", "iot", "B"]),
    10: (7.6, 9.6, ["A", "doll", "B"]),
    11: (4.6, 6.0, ["A", "doll", "B"]),
    12: (4.4, 5.6, ["A", "doll", "B"]),
    13: (4.6, 5.6, ["A", "doll", "B"]),
}


def hops(k):
    """[(from, to, start, end)] in absolute time."""
    a, b, s = PATH[k]
    t0 = R[k]["t0"]
    if k == 0:   # 1.14 ms in, then the wait for the timer
        return [("A", "doll", t0 + a, t0 + a + .8), ("doll", "B", t0 + b - .8, t0 + b)]
    n = len(s) - 1
    w = [1.0] * n
    if n > 20:   # ends slow enough to read, the REST storm fast
        w = [4.0 if i < 3 or i >= n - 2 else 1.0 for i in range(n)]
        w = [x * (1.6 - 1.2 * min(1, max(0, i - 3) / 14)) if 3 <= i < n - 2 else x for i, x in enumerate(w)]
    tot, out, x = sum(w), [], t0 + a
    for i in range(n):
        d = (b - a) * w[i] / tot
        out.append((s[i], s[i + 1], x, x + d))
        x += d
    return out
