"""A guided search for physics where bodies move (1.17.0).

The owner: "solve the moving creatures". The nine kept worlds were chosen for their divisions, never for movement.
In Chan's Lenia, what makes a creature move is an asymmetry, and a few settings: the width and place of the kernel
rings, the growth window (m, s), the time step. Here a search tries physics, keeps those whose bodies go furthest,
straight, without losing their matter, and tries variations of them: a simple guided search, as in Michel,
Cvjetko et al. (2025), much smaller.

One trial: on `graines` worlds (two by default; their mean score), a cube of `cote` with open walls (a moving body is not stopped by a wall), a few blobs of random matter
(random, so not symmetric: a symmetric body has no reason to go one way), `pas` steps, a look every `regard` steps.
Score: for the best body followed at least half the trial, how many radii it would go in 1000 steps (planeurs.py),
full if its path is straight (>= planeurs.STRAIGHT) and its matter steady, else a fifth of it times its straightness,
so that the search can climb toward straight movers. Gravity, the motor and light are off: nothing pushes.
A physics the search keeps is only a candidate: `confirm` runs criterion A1 exactly (planeurs.py, 1000 steps after
200, cube of 40, three seeds). PROPOSALS: every number below.
"""
import json
import time
from pathlib import Path

import numpy as np

from . import corps, planeurs as PZ, univers3d as U

TRIAL = dict(cote=32, pas=600, regard=10, taches=4, graines=2)
KEEP = 8


def blobs(u, rng, count=4):
    """Replace the matter of u by `count` blobs of random matter, each about the size of the kernel's reach."""
    n = u.n
    total = float(u.A.sum())
    A = np.zeros_like(u.A)
    G = np.zeros(u.G.shape, np.int32)
    x = np.indices((n, n, n)).astype(float)
    r0 = max(2., float(u.settings['R']) * 1.2)
    for b in range(count):
        c = rng.uniform(0, n, 3)
        d2 = sum(((x[a] - c[a] + n / 2) % n - n / 2) ** 2 for a in range(3))
        inside = d2 <= r0 ** 2
        A[:, inside] += rng.uniform(0, 1, (u.C, int(inside.sum())))
        G[inside] = rng.integers(len(u.P))
    if A.sum() > 0:
        A *= total / A.sum()
    u.A, u.G = A, G
    return u


def world(settings, n, seed):
    s = dict(settings, seed=int(seed), murs=(0, 0, 0), rate=0.)
    for key in ('gravite', 'moteur', 'lumiere', 'ebullition', 'echanges', 'terrain', 'crispr'):
        s.pop(key, None)
    u = U.Universe(s, n=n)
    return blobs(u, np.random.default_rng(int(seed) + 1), TRIAL['taches'])


def score_of(m):
    if m is None:
        return 0.
    if m['droit'] >= PZ.STRAIGHT and m['matiere_stable']:
        return float(m['rayons_par_fenetre'])
    return .2 * float(m['rayons_par_fenetre']) * float(m['droit'])


def trial(settings, seed=1, n=None, steps=None, every=None, seeds=None):
    """One physics tried on `seeds` worlds (TRIAL['graines']): (the mean of their scores, the best body's measures or
    None, seconds). One world alone misled the first search (1.17.0): 9 of its 11 best physics failed A1."""
    n, steps, every = n or TRIAL['cote'], steps or TRIAL['pas'], every or TRIAL['regard']
    seeds = seeds or int(TRIAL.get('graines', 1))
    t0 = time.time()
    scores, bests = [], []
    for k in range(seeds):
        u = world(settings, n, int(seed) + 7919 * k)
        b = corps.Bodies(every=every)
        for _ in range(steps):
            u.step()
            if u.tick % every == 0:
                b.look(u)
        ms = b.planeurs.movers(u.G.shape, u.closed, least=steps // 2)
        best = max(ms, key=score_of) if ms else None
        scores.append(score_of(best))
        bests.append(best)
    top = int(np.argmax(scores))
    return float(np.mean(scores)), bests[top], time.time() - t0


def mutate(settings, rng, strength=1.):
    """A nearby physics: every number nudged a little, sometimes a kernel's channels changed."""
    s = {k: (np.array(v, copy=True) if isinstance(v, np.ndarray) else v) for k, v in settings.items()}
    k = len(s['m'])
    f = float(strength)
    s['R'] = float(np.clip(s['R'] * np.exp(rng.normal(0, .12 * f)), *U.RANGES['R']))
    for key, sd in (('r', .06), ('m', .03), ('s', .015), ('a', .06), ('b', .1), ('w', .03)):
        lo, hi = U.RANGES[key]
        s[key] = np.clip(s[key] + rng.normal(0, sd * f, s[key].shape), lo, hi)
    s['theta'] = float(np.clip(s['theta'] * np.exp(rng.normal(0, .1 * f)), *U.THETA))
    for key in ('P', 'Q'):
        s[key] = np.clip(s[key] + rng.normal(0, .08 * f, s[key].shape), 0, 1)
    if rng.random() < .3:                                       # one kernel reads or acts on another channel
        key = 'c0' if rng.random() < .5 else 'c1'
        s[key] = np.array(s[key], copy=True)
        s[key][int(rng.integers(k))] = int(rng.integers(3))
    return s


def new_folder(base):
    stem = time.strftime('%Y-%m-%d_%Hh%Mm%S') + '_planeurs'
    i = 1
    while True:
        folder = Path(base) / (stem if i == 1 else f'{stem}_{i}')
        try:
            folder.mkdir(parents=True, exist_ok=False)
            return folder
        except FileExistsError:
            i += 1


def search(base_folder, count, starts, seed=1, stop=None, progress=None, trial_fn=None):
    """count trials. starts: [(name, settings)] to begin from (the kept worlds); a third of the trials are new
    physics drawn at random, the rest variations of the best so far. Each trial is written as it ends
    (essais.jsonl); the best KEEP physics are written in meilleurs/. Returns the folder.
    trial_fn: another way to score a trial (cherche_relatif.trial, 1.19.0); same random draws."""
    folder = new_folder(base_folder)
    rng = np.random.default_rng(seed)
    pool = []                                                  # (score, name, settings, measures)
    with open(folder / 'essais.jsonl', 'x', encoding='utf-8'):
        pass
    for t in range(count):
        if stop is not None and stop():
            break
        if t < len(starts):
            name, s = starts[t]
            origin = 'monde gardé'
        elif not pool or rng.random() < 1 / 3:
            s, name, origin = U.draw(rng), f'tirage {t + 1}', 'nouveau'
        else:
            top = sorted(pool, key=lambda x: -x[0])[:KEEP]
            parent = top[int(rng.integers(len(top)))]
            s, name, origin = mutate(parent[2], rng), f'{parent[1]} › {t + 1}', 'variation'
        score, best, sec = (trial_fn or trial)(s, seed=int(rng.integers(2 ** 31)))
        pool.append((score, name, s, best))
        line = dict(essai=t + 1, nom=name, origine=origin, score=round(score, 3), secondes=round(sec, 1),
                    meilleur_corps=best, reglages=U.to_json(s))
        with open(folder / 'essais.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(line, ensure_ascii=False, default=float) + '\n')
        if progress:
            progress(t + 1, count, line, folder)
    keep = folder / 'meilleurs'
    keep.mkdir()
    for i, (score, name, s, best) in enumerate(sorted(pool, key=lambda x: -x[0])[:KEEP]):
        with open(keep / f'{i + 1:02d}.json', 'x', encoding='utf-8') as f:
            json.dump(dict(name=f'Planeur ? {i + 1} ({name})', score=score, meilleur_corps=best, settings=U.to_json(s)),
                      f, ensure_ascii=False, indent=1, default=float)
    return folder


def confirm(settings, seeds=(0, 1, 2), n=40, warm=200, window=PZ.WINDOW, every=20):
    """Criterion A1 exactly, on a physics: [per seed, the bodies that met it]."""
    out = []
    for k in seeds:
        u = world(settings, n, 7919 * k + 1)
        b = corps.Bodies(every=every)
        for _ in range(warm + window):
            u.step()
            if u.tick % every == 0:
                b.look(u)
        out.append(list(b.planeurs.found))
    return out
