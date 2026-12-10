"""The ingredients test again, separating flicker (change over 1 step) from real reorganisation (change over 50 steps)."""
import sys, json, csv
import numpy as np
sys.path.insert(0, sys.argv[1])
import compare as C, ingredients as I
from primordial.app import vivant
from primordial import univers3d as U
base = vivant.presets()[0][1]; tuned = json.load(open('tuned.json'))
seeds = range(int(sys.argv[2]), int(sys.argv[3]) + 1)

def lags(F):
    return [float(np.mean([np.abs(F[t + l] - F[t]).sum() / F[t].sum() for t in range(150, 200)])) / 2 for l in (1, 2, 50)]   # share of the matter that changed place

rows = []
for seed in seeds:
    for name, s in I.versions(base).items():
        u = U.Universe(dict(s, seed=seed, crispr=None), n=20); F = []
        for t in range(251):
            F.append(u.A.sum(axis=0).copy()); u.step()
        a1, a2, a50 = lags(F); rows.append(dict(version=name, seed=seed, lag1=a1, lag2=a2, lag50=a50))
    m = C.Flow(C.first_world((20,) * 3, seed), likes=tuned['flow']['likes']); F = []
    for t in range(251):
        F.append(m.field().copy()); m.step()
    a1, a2, a50 = lags(F); rows.append(dict(version='Flow-Lenia (reference)', seed=seed, lag1=a1, lag2=a2, lag50=a50))
    print('seed', seed, flush=True)
out = f'ingredients_lags_{seeds[0]}_{seeds[-1]}.csv'
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
