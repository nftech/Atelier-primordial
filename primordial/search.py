"""The search of PROTOCOLE_RECHERCHE.md: many small Flow-Lenia worlds, measured the same way,
every one kept. Use: python -m primordial.search PHASE FIRST_BATCH N_BATCHES OUT_PREFIX"""
import json
import sys
import time

import numpy as np

from . import flowlenia as F

SIZE, BATCH = 64, 32
STEPS = {'A': 400, 'B': 400, 'C': 600}
THRESHOLDS = dict(spread=(.002, .30), travel=8., activity=.002, share=.10, variants=5, variant_share=.02)


def setup(phase, batch):
    """The worlds of one batch, rebuilt the same from (phase, batch)."""
    rng = np.random.default_rng([ord(phase), batch])
    w = F.Worlds(F.draw_bank(rng, BATCH), SIZE, rng)
    if phase == 'A':
        weights = rng.uniform(0, 1, (BATCH, 1, w.K))
        for i in range(BATCH):
            w.seed(i, 22, 22, 20, weights[i, 0])
    else:
        weights = rng.uniform(0, 1, (BATCH, 3, w.K))
        for i in range(BATCH):
            for k, (x, y) in enumerate(((8, 8), (8, 40), (40, 24))):
                w.seed(i, x, y, 14, weights[i, k])
    return w, weights


def run(phase, batch):
    w, weights = setup(phase, batch)
    steps = STEPS[phase]
    m0 = w.mass()
    half, activity = None, np.zeros(BATCH)
    for t in range(steps):
        before = w.A
        w.step(mutate=.1 if phase == 'C' else 0.)
        if t + 1 == steps // 2:
            half = w.centre()
        if t >= steps - 20:
            activity += np.abs(w.A - before).sum(axis=(1, 2)) / m0 / 20
    spread, trip = w.spread(), F.travel(half, w.centre(), SIZE)
    rows = []
    for i in range(BATCH):
        r = dict(phase=phase, batch=batch, world=i, mass=float(m0[i]), mass_drift=float(abs(w.mass()[i] - m0[i]) / m0[i]),
                 spread=float(spread[i]), travel=float(trip[i]), activity=float(activity[i]), peak=float(w.A[i].max()))
        holds = THRESHOLDS['spread'][0] <= r['spread'] <= THRESHOLDS['spread'][1]
        r.update(tient=bool(holds), bouge=bool(holds and r['travel'] >= THRESHOLDS['travel']), actif=bool(holds and r['activity'] >= THRESHOLDS['activity']))
        if phase != 'A':
            P, A = w.P[i].reshape(-1, w.K), w.A[i].ravel()
            kind = np.abs(P[:, None, :] - weights[i][None]).sum(axis=2).argmin(axis=1)
            share = np.bincount(kind, weights=A, minlength=3) / A.sum()
            r.update(shares=[float(x) for x in share], cohabitent=bool((share >= THRESHOLDS['share']).sum() >= 2))
        if phase == 'C':
            live = A > 1e-3
            rowsP, inv = np.unique(np.round(P[live], 6), axis=0, return_inverse=True)
            m = np.bincount(inv.ravel(), weights=A[live]) / A.sum()
            r.update(variants=int((m >= THRESHOLDS['variant_share']).sum()), variants_total=int(len(rowsP)),
                     se_diversifie=bool((m >= THRESHOLDS['variant_share']).sum() >= THRESHOLDS['variants']))
        rows.append(r)
    return rows


def main(argv):
    phase, first, count, out = argv[0], int(argv[1]), int(argv[2]), argv[3]
    t0 = time.time()
    with open(out + '.jsonl', 'a', encoding='utf-8') as f:
        for b in range(first, first + count):
            for r in run(phase, b):
                f.write(json.dumps(r) + '\n')
            f.flush()
            print(phase, 'batch', b, 'done', round(time.time() - t0), 's', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
