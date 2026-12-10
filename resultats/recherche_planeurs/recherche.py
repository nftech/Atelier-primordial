import sys
sys.path.insert(0, '/home/claude/atelier')
from primordial import cherche_planeurs as CP
from primordial.app import vivant
seed, count = int(sys.argv[1]), int(sys.argv[2])
starts = vivant.presets() if seed == 1 else []
folder = CP.search('/home/claude/shots/planeurs/recherches', count, starts, seed=seed,
                   progress=lambda k, c, line, f: print(k, line['origine'], line['nom'][:40], line['score'], line['secondes'], 's', flush=True))
print('dossier', folder)
