# search10.py (copy of search06.py from it09): the seeded random local search (loop.search) over the remaining parameters, from sp_it06 (data_it05f)
import sys, loop
S = [('quack', 3, 0.3, 0.8, 4), ('quack', 4, 2, 2, 20), ('quack', 5, 0.05, 0.05, 0.6), ('quack', 6, 0.7, 0.7, 8), ('quack', 8, 0.04, 0.02, 0.4),
     ('pad', 15, 0.2, 0, 2), ('pad', 16, 150, 50, 3000), ('pad', 17, 1, -6, 0), ('pad', 3, 1, 1, 10),
     ('columns', 15, 0.15, 0, 2), ('columns', 16, 500, 300, 8000), ('columns', 17, 1, -6, 0), ('columns', 3, 8, 5, 60),
     ('root', 3, 0.3, 0.5, 4), ('root', 7, 0.2, 0.1, 2), ('sub', 2, 0.15, 0, 1.5),
     ('kick', 2, 30, 120, 320), ('kick', 3, 0.01, 0.01, 0.1), ('kick', 4, 0.02, 0.03, 0.3), ('kick', 6, 0.5, 0, 6)] + \
    [('gain:' + t, 1, 1.5, -60, 30) for t in ('sub', 'kick', 'quack', 'pad', 'columns', 'root', 'hat', 'clap', 'sweep', 'oct', 'perc')]
n = int(sys.argv[1]) if len(sys.argv) > 1 else 30
print('best', loop.search('s10', loop.HERE + '/data/sp_it09.txt', n, loop.HERE + '/score_loop2', S, loop.HERE + '/data_it07h'))
