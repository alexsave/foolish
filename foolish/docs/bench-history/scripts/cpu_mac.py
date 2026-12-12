#!/usr/bin/env python3
# cpu_mac.py PID OUT - samples the CPU time of process PID every 0.2 s with ps
# until it ends, one line a sample:  P <epoch_s> <cpu_s (user + system)>
# RIG-ONLY: macOS has no /proc, so this is the process total, not per thread,
# at ps's 10 ms resolution. bh_summary.py --cpu-mac reads it and labels it so.
import subprocess
import sys
import time

pid, out = sys.argv[1], sys.argv[2]


def cpu_s(text):
    # ps -o time=: "M:SS.ss" or "H:MM:SS.ss" (also "D-HH:MM:SS")
    t = text.strip().split('-')[-1]
    s = 0.0
    for part in t.split(':'):
        s = s * 60 + float(part)
    return s


with open(out, 'w') as f:
    while True:
        t = time.time()
        r = subprocess.run(['ps', '-o', 'time=', '-p', pid], capture_output=True, text=True)
        if r.returncode != 0 or not r.stdout.strip():
            break
        f.write(f"P {t:.6f} {cpu_s(r.stdout):.3f}\n")
        f.flush()
        time.sleep(0.2)
