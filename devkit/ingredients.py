"""What keeps the Atelier moving? Switch its ingredients on and off, one at a time, on many seeds.

    python ingredients.py --kit PATH_TO_THE_ATELIER_KIT [--seeds 10]

The world is the kit's first kept world ("Sphères"), which has no light, food or heat. Versions:
  as kept          the world as it is
  fed              + light through one window, food deposits, heat sources, fungi (the kit's defaults)
  no mutations     the random new rules that appear from time to time are switched off
  no chance        each cell keeps the rule that brings the most matter, without a random draw (beta very large)
  one rule         every cell starts with the same rule
  none of these    no mutations, no chance, one rule: closest to plain Flow-Lenia in the kit's engine
and Flow-Lenia (the teaching version in compare.py, with its kept settings) as the reference.
The measure is the late activity: the share of the matter that changes per step over the last quarter of the run.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

import compare as C
from reassess import activity

SIZE, STEPS = 20, 200


def versions(base):
    fed = dict(base, terrain={}, lumiere=dict(fenetres=[dict(face='haut', taille='grand')]), champignons={})
    one = dict(base, P=[base['P'][0]], Q=[base['Q'][0]])
    return {
        'as kept': base,
        'fed': fed,
        'no mutations': dict(base, rate=0.0),
        'no chance': dict(base, beta=1e9),
        'one rule': one,
        'none of these': dict(one, rate=0.0, beta=1e9),
    }


def run_kit(settings, seed):
    from primordial import univers3d as U
    u = U.Universe(dict(settings, seed=seed, crispr=None), n=SIZE)
    frames = []
    for t in range(STEPS + 1):
        if t % 5 == 0:
            frames.append(u.A.sum(axis=0).copy())
        if t < STEPS:
            u.step()
    return activity(frames), u


if __name__ == '__main__':
    g = argparse.ArgumentParser(); g.add_argument('--kit', required=True); g.add_argument('--seeds', type=int, default=10); a = g.parse_args()
    sys.path.insert(0, str(Path(a.kit).resolve()))
    from primordial.app import vivant
    base = vivant.presets()[0][1]
    tuned = json.loads(Path('tuned.json').read_text(encoding='utf-8'))
    rows = []
    for seed in range(1, a.seeds + 1):
        for name, s in versions(base).items():
            act, u = run_kit(s, seed)
            rows.append(dict(version=name, seed=seed, activity=round(act, 5), rules_alive=int(u.living_rules()),
                             food=round(float(u.F.sum() + u.Tf.sum()), 2)))
        m = C.Flow(C.first_world((SIZE,) * 3, seed), likes=tuned['flow']['likes'])
        frames = []
        for t in range(STEPS + 1):
            if t % 5 == 0:
                frames.append(m.field().copy())
            if t < STEPS:
                m.step()
        rows.append(dict(version='Flow-Lenia (reference)', seed=seed, activity=round(activity(frames), 5), rules_alive=1, food=0))
        print('seed', seed, 'done', flush=True)
    with open('ingredients.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print('written ingredients.csv')
