import json, itertools
from pathlib import Path
import numpy as np
rows = [json.loads(l) for f in sorted(Path('/home/claude/shots/planeurs').glob('regnes_*.jsonl')) for l in f.read_text().splitlines()]
rows.sort(key=lambda r: (r['preset'], r['graine']))

def sign_flip(d):
    d = np.asarray(d, float); obs = abs(d.mean()); n = len(d)
    signs = np.array(list(itertools.product((1, -1), repeat=n)))
    return float((np.abs((signs * d).mean(axis=1)) >= obs - 1e-15).mean())

def diff(r, key, kingdom):
    w = [l[key] for l in r['lignes'] if kingdom in l['regnes']]
    wo = [l[key] for l in r['lignes'] if kingdom not in l['regnes']]
    return np.mean(w) - np.mean(wo)

print(len(rows), 'mondes')
for name, key, k in (('R1 matière vivante, avec plantes − sans', 'matiere_vivante', 'plante'),
                     ('R2 nourriture libre, avec champignons − sans', 'nourriture', 'champignon')):
    d = [diff(r, key, k) for r in rows]
    print(f'{name} : moyenne {np.mean(d):+.4f}, {sum(x > 0 for x in d)} sur {len(d)} positifs, p = {sign_flip(d):.4g}')
sets = [l['regnes'] for l in rows[0]['lignes']]
print('\nDescription (moyennes sur les mondes) :')
keys = ('matiere_vivante', 'nourriture', 'chaleur', 'lumiere_entree', 'corps', 'divisions', 'durables', 'fusions', 'regles_plus_1pc', 'planeurs')
print('ensemble'.ljust(32) + ' '.join(k[:10].rjust(10) for k in keys))
for i, s in enumerate(sets):
    vals = [np.mean([r['lignes'][i][k] for r in rows]) for k in keys]
    print(s.ljust(32) + ' '.join(f'{v:10.3f}' for v in vals))
print('écart de conservation max', max(l['ecart'] for r in rows for l in r['lignes']))
