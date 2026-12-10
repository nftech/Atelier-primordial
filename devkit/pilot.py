"""Pilot before a sealed study: four versions in the same engine, the same worlds, the same seeds.

    python pilot.py KIT WORLD SEED_FROM SEED_TO

Versions, each adding one thing to the one before (all in the Atelier kit's 3D engine, unchanged):
  A  flow_one_rule    Flow-Lenia with a single rule (no travelling rules, no chance, no mutations)
  B  flow_travelling  Flow-Lenia as its authors designed it: rules travel with the matter, and where matter from
                      several cells lands, the rule is drawn by chance in proportion to what each sent
  C  atelier          B + mutations: new rules appear from time to time
  D  atelier_crispr   C + the simulated CRISPR

Measures, written before the pilot was run (steps 150 to 250 of 250, cube of 20):
  change    share of the matter that changed place after 50 steps (real reorganisation)
  flicker   change after 1 step minus change after 2 steps (above 0: back and forth)
  novelty   rules absent at the start that come to hold at least 1 % of the matter at some point
  rules     effective number of rules at the last step
  bodies    pieces holding at least twice the world's average matter, at the last step
  drift     matter lost or gained, relative (should be about 0)
This is a pilot: it is not sealed and decides nothing. Its use is to see the spread between seeds and choose
the measures, the worlds and the number of seeds for the sealed study.
"""
import csv
import sys

import numpy as np

KIT, WORLD, S0, S1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
sys.path.insert(0, KIT)
import compare as C
from primordial.app import vivant
from primordial import univers3d as U

SIZE, STEPS = 20, 250
NAME, BASE = vivant.presets()[WORLD]


def versions(b):
    return dict(flow_one_rule=(dict(b, P=[b['P'][0]], Q=[b['Q'][0]], rate=0.0, beta=1e9), None),
                flow_travelling=(dict(b, rate=0.0), None),
                atelier=(dict(b), None),
                atelier_crispr=(dict(b), {}))


def half_change(F, lag):
    return float(np.mean([np.abs(F[t + lag] - F[t]).sum() / F[t].sum() for t in range(150, STEPS - 50)])) / 2


rows = []
for seed in range(S0, S1 + 1):
    for name, (s, crispr) in versions(BASE).items():
        u = U.Universe(dict(s, seed=seed, crispr=crispr), n=SIZE)
        start_rules, m0 = len(u.P), u.total()
        F, novel = [], set()
        for t in range(STEPS + 1):
            F.append(u.A.sum(axis=0).copy())
            if t % 10 == 0:
                sh = np.asarray(u.shares(), float)
                novel |= {int(i) for i in np.nonzero(sh >= 0.01)[0] if i >= start_rules}
            if t < STEPS:
                u.step()
        sh = np.asarray(u.shares(), float); p = sh[sh > 0]
        rows.append(dict(world=NAME, version=name, seed=seed,
                         change=round(half_change(F, 50), 4),
                         flicker=round(half_change(F, 1) - half_change(F, 2), 4),
                         novelty=len(novel),
                         rules=round(float(np.exp(-(p * np.log(p)).sum())), 3) if p.size else 0,
                         bodies=C.bodies(F[-1])[0],
                         drift=float(abs(u.total() / m0 - 1))))
    print(NAME, 'seed', seed, flush=True)
with open(f'pilot_{WORLD}_{S0}_{S1}.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
