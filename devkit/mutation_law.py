"""Does variety follow the mutation rate the way it does in real populations: rising, then levelling off?

    python mutation_law.py KIT WORLD SEED_FROM SEED_TO

The kit's world as kept, with only its mutation rate changed (the chance per step that one new rule appears).
Measure: the effective number of rules, averaged over steps 150 to 250 (cube of 20).
A small-scale check, not sealed.
"""
import csv
import sys

import numpy as np

KIT, WORLD, S0, S1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
sys.path.insert(0, KIT)
from primordial.app import vivant
from primordial import univers3d as U

RATES = [0.0, 0.005, 0.01, 0.02, 0.04, 0.08, 0.16, 0.32, 0.64, 1.0]
NAME, BASE = vivant.presets()[WORLD]


def effective(u):
    p = np.asarray(u.shares(), float); p = p[p > 0]
    return float(np.exp(-(p * np.log(p)).sum())) if p.size else 0.0


rows = []
for seed in range(S0, S1 + 1):
    for rate in RATES:
        u = U.Universe(dict(BASE, seed=seed, rate=rate, crispr=None), n=20)
        late = []
        for t in range(251):
            if t >= 150 and t % 10 == 0:
                late.append(effective(u))
            if t < 250:
                u.step()
        rows.append(dict(world=NAME, seed=seed, rate=rate, rules=round(float(np.mean(late)), 3), born=len(u.P) - len(BASE['P'])))
    print(NAME, 'seed', seed, flush=True)
with open(f'mutlaw_{WORLD}_{S0}_{S1}.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
