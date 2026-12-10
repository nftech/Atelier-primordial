"""The glider search scored against the world's drift (1.19.0).

Why: in the replications of 4 December 2026, the bodies that met A1 moved 3.5 to 9.3 cells while the whole world's
matter drifted 1 to 6 cells; the drift witness set most of them aside (checked afterwards: the bodies weigh less than
1 % of the matter, so the witness was fair). The first search scored the absolute move, so it climbed toward worlds
that flow as a whole.

Here a trial is the same as in cherche_planeurs (same worlds, same draws, same score formula), but each body's path
is first taken relative to the centre of all the matter (circular mean on each axis, replication.centre): at each
look, the world's drift since the first look is subtracted from the body's centre. A body carried by a current
scores nothing; a body that goes through its matter keeps its score. The body itself is in « all the matter », but
it weighs about 1 % of it.
The candidates still have to pass the sealed criterion (A1 + drift witness, replication.py). PROPOSAL, like the rest.
"""
import sys
import time

import numpy as np

from . import cherche_planeurs as CP, corps, planeurs as PZ
from .corps import separation
from .replication import centre
from .sans_scipy import same_paths


def relative(path, drift):
    """A path [(step, centre, cells, mass, gF, gH)] with the world's drift at each step taken off its centres."""
    return [(t, np.asarray(c, float) - drift[t], *rest) for t, c, *rest in path if t in drift]


LONG = dict(cote=40, pas=1200, regard=20, graines=2)        # trials the size of the replication (PROPOSAL)


def one_world(settings, n, seed, steps, every):
    """One world of a trial: (score, the best body's measures or None)."""
    u = CP.world(settings, n, seed)
    b = corps.Bodies(every=every)
    drift, last, acc = {}, None, np.zeros(3)
    for _ in range(steps):
        u.step()
        if u.tick % every == 0:
            b.look(u)
            c = centre(u.A.sum(axis=0))
            if last is not None:
                acc = acc + separation(last, c, u.G.shape, (0, 0, 0))
            drift[u.tick], last = acc.copy(), c
    best = None
    for name, p in b.planeurs.paths.items():
        if p[-1][0] - p[0][0] < steps // 2:
            continue
        m = PZ.measure(relative(p, drift), u.G.shape, (0, 0, 0), None, None)
        if m is None:
            continue
        a = PZ.measure(p, u.G.shape, (0, 0, 0), None, None)
        m.update(corps=name, net_absolu=a['net'] if a else None,
                 derive_monde=float(np.linalg.norm(drift[p[-1][0]] - drift[p[0][0]])))
        if best is None or CP.score_of(m) > CP.score_of(best):
            best = m
    return CP.score_of(best), best


def trial(settings, seed=1, n=None, steps=None, every=None, seeds=None, size=None, workers=1):
    """As cherche_planeurs.trial, scored on paths relative to the world's matter. size: CP.TRIAL (default) or LONG.
    workers > 1 runs the worlds of a trial side by side (same answer). The best body's measures carry the absolute
    move too (« net_absolu ») and the world's drift over its path (« derive_monde »)."""
    T = size or CP.TRIAL
    n, steps, every = n or T['cote'], steps or T['pas'], every or T['regard']
    seeds = seeds or int(T.get('graines', 1))
    t0 = time.time()
    jobs = [(settings, n, int(seed) + 7919 * k, steps, every) for k in range(seeds)]
    if workers > 1:                                    # fresh processes ('spawn'): a fork after threads can hang
        import multiprocessing as mp
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(min(workers, seeds), mp_context=mp.get_context('spawn'),
                                 initializer=same_paths, initargs=('scipy' in sys.modules and sys.modules['scipy'] is None,)) as pool:
            res = list(pool.map(one_world, *zip(*jobs)))
    else:
        res = [one_world(*j) for j in jobs]
    scores = [r[0] for r in res]
    top = int(np.argmax(scores))
    return float(np.mean(scores)), res[top][1], time.time() - t0


def long_trial(settings, seed=1):
    """A trial the size of the replication, its two worlds side by side."""
    return trial(settings, seed=seed, size=LONG, workers=2)


def search(base_folder, count, starts, seed=1, stop=None, progress=None, long=False):
    """cherche_planeurs.search with this trial: same draws, same files (essais.jsonl, meilleurs/).
    long: trials the size of the replication (LONG), two worlds side by side."""
    return CP.search(base_folder, count, starts, seed=seed, stop=stop, progress=progress,
                     trial_fn=long_trial if long else trial)
