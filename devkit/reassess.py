"""Check yesterday's pictures on many starts instead of one.

    python reassess.py --kit PATH_TO_THE_ATELIER_KIT [--seeds 10]

Three questions, each asked on every seed:
  A. 2D: do the kept settings (tuned.json) give separate bodies on other starts, and do they last?
     Lenia starts from Orbium with a little noise added, different for each seed.
  B. 3D: does the matter keep moving late in the run? (activity: how much the world changes, per step,
     over the last quarter, relative to its own matter)
  C. 3D, the Atelier's four versions: in what order do they end on the effective number of rules?
Writes reassess.csv and views/reassess.png.
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

import compare as C
import replicate as R
import tune as T

SIZE2, STEPS2 = 64, 400
SIZE3, STEPS3 = 20, 200


def activity(frames):
    """How much the world still changes late in the run, per step, relative to its matter (0 = frozen)."""
    f = frames[-len(frames) // 4:]
    d = [np.abs(b - a).sum() / (a.sum() + 1e-12) for a, b in zip(f[:-1], f[1:])]
    return float(np.mean(d)) if d else 0.0


def part_a(seed, tuned):
    rows = []
    for cls in C.MODELS:
        kw = dict(likes=tuned[cls.name]['likes'])
        if cls.name == 'lenia':
            st = np.zeros((SIZE2, SIZE2)); st[10:30, 10:30] = R.ORBIUM
            st = np.clip(st + 0.02 * np.random.default_rng(seed).standard_normal(st.shape) * (st > 0), 0, 1)
            kw['ring'] = dict(radius=13)
        else:
            st = C.first_world((SIZE2, SIZE2), seed)
        m = cls(st, **kw)
        s250 = None
        for t in range(1, STEPS2 + 1):
            m.step()
            if t == 250:
                s250 = T.score(m.field())
        s400 = T.score(m.field())
        rows.append(dict(part='A', model=cls.name, seed=seed, bodies_250=s250[1], good_250=s250[0] > 0,
                         bodies_400=s400[1], good_400=s400[0] > 0, alive=bool(m.field().sum() > 1e-6)))
    return rows


def part_bc(seed, tuned, kit):
    start = C.first_world((SIZE3,) * 3, seed)
    classes = list(C.MODELS) + ([C.atelier(kit, seed, arm, 0) for arm in ('S', 'C', 'M', 'T')] if kit else [])
    rows = []
    for cls in classes:
        likes = tuned.get(cls.name, {}).get('likes')
        m = cls(start, likes=likes) if likes else cls(start)
        frames = []
        for t in range(STEPS3 + 1):
            if t % 5 == 0:
                frames.append(m.field().copy())
            if t < STEPS3:
                m.step()
        if hasattr(m, 'finish'):
            m.finish()
        rows.append(dict(part='B', model=cls.name, seed=seed, activity=round(activity(frames), 5),
                         alive=bool(m.field().sum() > 1e-6),
                         rules=round(m.rules(), 3) if hasattr(m, 'rules') else ''))
    return rows


if __name__ == '__main__':
    g = argparse.ArgumentParser(); g.add_argument('--kit'); g.add_argument('--seeds', type=int, default=10); a = g.parse_args()
    tuned = json.loads(Path('tuned.json').read_text(encoding='utf-8'))
    rows = []
    for seed in range(1, a.seeds + 1):
        rows += part_a(seed, tuned) + part_bc(seed, tuned, a.kit)
        print('seed', seed, 'done', flush=True)
    keys = sorted({k for r in rows for k in r}, key=lambda k: ['part', 'model', 'seed'].index(k) if k in ('part', 'model', 'seed') else 9)
    with open('reassess.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    print('written reassess.csv')
