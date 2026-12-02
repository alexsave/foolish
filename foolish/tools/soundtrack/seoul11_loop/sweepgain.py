# sweepgain.py SP_BASE "sweep row" GAIN1,GAIN2,... : render with each sweep gain, print the cross-section bump at the law frequency (synths-only and mix) and the mix loss
import sys, numpy as np, loop, sweepfit as s, subprocess
base, row, gains = sys.argv[1], sys.argv[2].split(), [float(g) for g in sys.argv[3].split(',')]
def at_law(S): return np.array([r[np.argmin(abs(s.FR - s.law(c)))] for c, r in zip(s.TS, S)])
o_syn = at_law(s.slices(loop.ORIG_SYN, True)); o_mix = at_law(s.slices(loop.ORIG_MIX, True))
print('orig syn', ' '.join('%+.1f' % v for v in o_syn), '| orig mix', ' '.join('%+.1f' % v for v in o_mix))
for g in gains:
    rows = [r for r in loop.read_sp(base) if r[0] not in ('sweep', 'gain:sweep')] + [[row[0]] + [float(v) for v in row[1:]], ['gain:sweep', g]]
    p = loop.WORK + '/sg_%g.txt' % g; loop.write_sp(rows, p); outs, w = loop.render('sg', './score_loop2', p, loop.HERE + '/data_it11')
    a = at_law(s.slices(w + '/o_syn/full_solo.wav', True)); b = at_law(s.slices(w + '/o_mix/full_solo.wav', True)); tot, res = loop.score('sg', outs, chart=False)
    print('gain %+.0f: ours syn' % g, ' '.join('%+.1f' % v for v in a), '(rms err %.1f) | ours mix' % np.sqrt(np.mean((a - o_syn) ** 2)), ' '.join('%+.1f' % v for v in b), '(rms err %.1f) | loss %.3f mix %.3f syn %.3f' % (np.sqrt(np.mean((b - o_mix) ** 2)), tot, res['mix'][0], res['syn'][0]), flush=True)
