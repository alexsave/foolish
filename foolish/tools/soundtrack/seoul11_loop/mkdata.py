# mkdata.py SRC DST [root_gate_mult] : derived data set; the glidy root's note lengths become the measured gate lengths (isolate_v2 table means) x mult,
# instead of being held to the next note (the old held-root assumption); every other file is copied
import sys, os, shutil
src, dst = sys.argv[1], sys.argv[2]; mult = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
GATE = [0.594, 0.348, 0.268, 0.410, 0.260, 0.366, 0.285, 0.325, 0.233, 0.380, 0.209]   # s, per slot of the 11-note glidy loop (mean of loops 0 and 1, the 0.052 s misses dropped)
os.makedirs(dst, exist_ok=True)
for f in os.listdir(src):
    if not os.path.isdir(src + '/' + f): shutil.copy(src + '/' + f, dst + '/' + f)
L = [l.split() for l in open(src + '/glidy.ev') if l.strip()]
with open(dst + '/glidy.ev', 'w') as f:
    for i, r in enumerate(L):
        held = float(r[1]); g = GATE[i % 11] * mult / 0.375
        r[1] = '%.5f' % min(held, g); f.write(' '.join(r) + '\n')
