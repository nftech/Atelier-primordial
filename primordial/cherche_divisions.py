"""The search of PROTOCOLE_RECHERCHE_3.md: settings where bodies still divide in a closed box after step 300.
Use: python -m primordial.cherche_divisions OUT_DIR PHASE   (PHASE: A, B1, B2, C). Every trial is kept in
OUT_DIR/essais.jsonl; settings in OUT_DIR/reglages.jsonl (same order)."""
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

import numpy as np

from . import corps, univers3d as U
from .univers import MUT_RATE, THETA

SIDE, STEPS, AFTER, LOOK, FOG = 32, 600, 300, 20, .6
SEED = 20261202
KNOWN_WORLD = None          # settings of Hasard 896204251, passed by the caller for phase A


def trial(args):
    settings, side, steps = args
    s = dict(settings, rate=0., murs=(1, 1, 1))
    s.pop('echanges', None)
    s.pop('terrain', None)
    u = U.Universe(s, n=side)
    total0 = u.total()
    b = corps.Bodies(every=LOOK)
    t0 = time.time()
    for _ in range(steps):
        u.step()
        if u.tick % LOOK == 0:
            b.look(u)
    divs = [e for e in b.events if e['quoi'] == 'division']
    late = [e for e in divs if e['statut'] == 'confirmée' and e['pas'] >= AFTER]
    early = [e for e in divs if e['statut'] == 'confirmée' and e['pas'] < AFTER]
    alive = set(b.ids.values())
    durable = [e for e in late if all(f in alive for f in e['filles'])]
    fus_late = [e for e in b.events if e['quoi'] == 'fusion' and e['pas'] >= AFTER]
    filled = float((u.A.sum(axis=0) > corps.THR).mean())
    return dict(score=len(late), durables=len(durable), avant_300=len(early), annulees=sum(e['statut'] == 'annulée' for e in divs),
                fusions_apres_300=len(fus_late), corps_fin=b.count, rempli=round(filled, 3), brouillard=filled > FOG,
                ecart_matiere=abs(u.total() - total0) / total0, secondes=round(time.time() - t0),
                divisions=[dict(pas=e['pas'], cases=e['cases'], statut=e['statut']) for e in divs])


RANGES3 = dict(U.RANGES, theta=THETA)


def neighbour(rng, s, scale=.1, rewire=.1):
    out = dict(s)
    for key, (lo, hi) in RANGES3.items():
        if key in s:
            v = np.asarray(s[key], float)
            out[key] = np.clip(v + rng.normal(0, scale * (hi - lo), v.shape), lo, hi)
            if np.ndim(s[key]) == 0:
                out[key] = float(out[key])
    for key in ('P', 'Q'):
        out[key] = np.clip(np.asarray(s[key], float) + rng.normal(0, scale, np.shape(s[key])), 0, 1)
    for key in ('c0', 'c1'):
        v = np.asarray(s[key]).astype(int)
        out[key] = np.where(rng.random(v.shape) < rewire, rng.integers(0, 3, v.shape), v)
    out['seed'] = int(rng.integers(0, 2 ** 31))
    return out


def rank_key(r):
    return (r['score'], r['durables'], r['corps_fin'])


def load(out):
    rows, sets = [], []
    if (out / 'essais.jsonl').exists():
        rows = [json.loads(l) for l in open(out / 'essais.jsonl', encoding='utf-8')]
        sets = [U.from_json(json.loads(l)) for l in open(out / 'reglages.jsonl', encoding='utf-8')]
    return rows, sets


def run(out, phase, batch, labels, side=SIDE, steps=STEPS):
    rows, _ = load(out)
    first = len(rows)
    t0 = time.time()
    with mp.Pool(2) as pool, open(out / 'essais.jsonl', 'a', encoding='utf-8') as f, open(out / 'reglages.jsonl', 'a', encoding='utf-8') as g:
        for k, r in enumerate(pool.imap(trial, [(s, side, steps) for s in batch])):
            r.update(essai=first + k, phase=phase, origine=labels[k], cote=side, pas=steps)
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
            g.write(json.dumps(U.to_json(batch[k])) + '\n')
            f.flush()
            g.flush()
            print(phase, first + k, labels[k], 'score', r['score'], 'durables', r['durables'], 'avant', r['avant_300'],
                  'corps', r['corps_fin'], 'rempli', r['rempli'], round(time.time() - t0), 's', flush=True)


def main(argv):
    out, phase = Path(argv[0]), argv[1]
    out.mkdir(parents=True, exist_ok=True)
    rows, sets = load(out)
    if phase == 'A':
        from .app.vivant import presets
        batch, labels = [], []
        for name, s in presets():
            batch.append(s)
            labels.append('retenu : ' + name)
        known = json.load(open(argv[2], encoding='utf-8'))['reglages']
        batch.append(U.from_json(known))
        labels.append('Hasard 896204251')
        rng = np.random.default_rng(SEED)
        for i in range(48):
            batch.append(U.draw(rng))
            labels.append(f'hasard {i}')
        run(out, 'A', batch, labels)
    elif phase.startswith('B'):
        rng = np.random.default_rng(SEED + int(phase[1:]))
        best = sorted(range(len(rows)), key=lambda i: rank_key(rows[i]), reverse=True)[:6]
        batch, labels = [], []
        for i in best:
            for _ in range(4):
                batch.append(neighbour(rng, sets[i]))
                labels.append(f'voisin de {i}')
        run(out, phase, batch, labels)
    elif phase == 'C':
        scored = [i for i in range(len(rows)) if rows[i]['cote'] == SIDE]
        best = sorted(scored, key=lambda i: rank_key(rows[i]), reverse=True)[:3]
        run(out, 'C', [sets[i] for i in best], [f'validation de {i}' for i in best], side=48, steps=1200)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
