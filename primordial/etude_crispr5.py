"""Study 5 (PROTOCOLE_RECHERCHE_5.md): replication of study 4 on new seeds, and a test of its unplanned lead.
Same worlds, same measures, same blinding as study 4 (`etude_crispr.py`, unchanged: its fingerprint is sealed in
study 4). Only the plan and the analysis differ.

  python -m primordial.etude_crispr5 plan    FOLDER
  python -m primordial.etude_crispr  run     FOLDER      (study 4's runner, unchanged)
  python -m primordial.etude_crispr  measure FOLDER      (study 4's measures, unchanged)
  python -m primordial.etude_crispr5 unblind FOLDER SHA256_OF_THE_KEY

Two groups of pairs, each pair one world without and one with CRISPR from the same start:
  A  replication   the 9 kept physics x 2 new seeds = 18 pairs
  B  closed boxes  the 3 closed physics (Essaim, Bourgeons, Scissions lentes) x 6 new seeds = 18 pairs;
                   the 6 closed pairs of A are 2 of each physics' 6: they are shared, not run twice
So 9 x 2 + 3 x 4 = 30 pairs, 60 worlds.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

from . import etude_crispr as E

MASTER_SEED = 20261205
OPEN, CLOSED = [0, 1, 2, 3, 4, 5], [6, 7, 8]
A_SEEDS, B_SEEDS = 2, 6
CONFIRM = ('diversite', 'durables')          # the two confirmatory tests (Holm), one per group
SECONDARY = ('regles', 'lignees', 'dominance', 'corps')


def plan(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=False)
    rng = np.random.default_rng(MASTER_SEED)
    worlds = []
    for p in OPEN + CLOSED:
        for k in range(B_SEEDS if p in CLOSED else A_SEEDS):
            worlds.append(dict(physique=p, graine=int(rng.integers(2 ** 31)), A=k < A_SEEDS, B=p in CLOSED))
    runs = [dict(w, paire=i, crispr=c) for i, w in enumerate(worlds) for c in (False, True)]
    codes = [f'S{i:02d}' for i in rng.permutation(len(runs))]
    key = dict(zip(codes, runs))
    text = json.dumps(dict(format='etude5-cle/1', taille=E.SIZE, pas=E.STEPS, cle=dict(sorted(key.items()))), indent=1)
    (folder / 'sealed').mkdir()
    with open(folder / 'sealed' / 'cle.json', 'x', encoding='utf-8') as f:
        f.write(text)
    with open(folder / 'codes.txt', 'x', encoding='utf-8') as f:
        f.write('\n'.join(sorted(key)) + '\n')
    print('codes:', len(key), 'key sha256:', hashlib.sha256(text.encode('utf-8')).hexdigest())


def holm(ps):
    """Holm-adjusted p-values, in the given order."""
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    out, run = [0.] * len(ps), 0.
    for rank, i in enumerate(order):
        run = max(run, min(1., (len(ps) - rank) * ps[i]))
        out[i] = run
    return out


def unblind(folder, expected_sha):
    folder = Path(folder)
    text = (folder / 'sealed' / 'cle.json').read_text(encoding='utf-8')
    sha = hashlib.sha256(text.encode('utf-8')).hexdigest()
    if sha != expected_sha:
        raise SystemExit(f'the key changed: {sha} != {expected_sha}')
    key = json.loads(text)['cle']
    m = json.loads((folder / 'mesures.json').read_text(encoding='utf-8'))
    pairs = {}
    for code, r in key.items():
        p = pairs.setdefault(r['paire'], dict(physique=r['physique'], A=r['A'], B=r['B']))
        p['avec' if r['crispr'] else 'sans'] = (code, m[code])

    def test(group, name):
        sel = [p for _, p in sorted(pairs.items()) if p[group]]
        d = np.array([p['avec'][1][name] - p['sans'][1][name] for p in sel], float)
        return dict(groupe=group, paires=len(sel), moyenne_sans=float(np.mean([p['sans'][1][name] for p in sel])),
                    moyenne_avec=float(np.mean([p['avec'][1][name] for p in sel])), difference_moyenne=float(d.mean()),
                    difference_mediane=float(np.median(d)), paires_plus=int((d > 0).sum()), paires_moins=int((d < 0).sum()),
                    paires_egales=int((d == 0).sum()), p=E.sign_flip(d))

    report = dict(cle_sha256=sha, paires=len(pairs))
    report['confirmatoire'] = {'diversite': test('A', 'diversite'), 'durables': test('B', 'durables')}
    adj = holm([report['confirmatoire'][k]['p'] for k in CONFIRM])
    for k, a in zip(CONFIRM, adj):
        report['confirmatoire'][k]['p_holm'] = a
    report['secondaire'] = {k: test('A', k) for k in SECONDARY}
    report['secondaire']['confirmees_B'] = test('B', 'confirmees')
    report['secondaire']['rejointes_B'] = test('B', 'rejointes')
    report['par_paire'] = {int(k): dict(physique=v['physique'], A=v['A'], B=v['B'], sans=v['sans'][0], avec=v['avec'][0],
                                        sans_mesures=v['sans'][1], avec_mesures=v['avec'][1]) for k, v in sorted(pairs.items())}
    with open(folder / 'resultats.json', 'x', encoding='utf-8') as f:
        json.dump(report, f, indent=1)
    return report


if __name__ == '__main__':
    what, folder = sys.argv[1], sys.argv[2]
    plan(folder) if what == 'plan' else unblind(folder, sys.argv[3])
