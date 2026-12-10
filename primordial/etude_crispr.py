"""Study 4 (PROTOCOLE_RECHERCHE_4.md): does CRISPR-Cas9, as the lab implements it, keep more lineages alive?
Paired, blinded: each world is run twice from the same start, with and without CRISPR, under random codes.

  python -m primordial.etude_crispr plan    FOLDER   draw the codes, write the sealed key, print its SHA-256
  python -m primordial.etude_crispr run     FOLDER   run every coded world not yet done (prints codes only)
  python -m primordial.etude_crispr measure FOLDER   the measures of each code, from coded files only (never the key)
  python -m primordial.etude_crispr unblind FOLDER   check the key's SHA-256, join, paired tests

What `run` writes per code: runs/CODE/serie.npz (neutral measures only: every 10 steps the share of matter of
each rule, the parents; every 20 steps the bodies) and, apart, sealed/CODE_crispr.json (CRISPR's record, for
the exploratory look after unblinding). Nothing in runs/ names the condition.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

SIZE, STEPS, SAMPLE, LOOK = 40, 800, 10, 20
PHYSICS = list(range(9))                          # the nine kept physics (presets 1 to 9 of the live window)
SEEDS_PER_PHYSICS, MASTER_SEED = 2, 20261203
SHARE = .01                                       # a rule or a lineage counts when it holds 1 % of the matter


def plan(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=False)
    rng = np.random.default_rng(MASTER_SEED)
    worlds = [(p, int(rng.integers(2 ** 31))) for p in PHYSICS for _ in range(SEEDS_PER_PHYSICS)]
    runs = [dict(physique=p, graine=g, paire=k, crispr=c) for k, (p, g) in enumerate(worlds) for c in (False, True)]
    codes = [f'R{i:02d}' for i in rng.permutation(len(runs))]
    key = {code: run for code, run in zip(codes, runs)}
    text = json.dumps(dict(format='etude4-cle/1', taille=SIZE, pas=STEPS, cle=dict(sorted(key.items()))), indent=1)
    (folder / 'sealed').mkdir()
    with open(folder / 'sealed' / 'cle.json', 'x', encoding='utf-8') as f:
        f.write(text)
    with open(folder / 'codes.txt', 'x', encoding='utf-8') as f:     # the codes alone, in a neutral order
        f.write('\n'.join(sorted(key)) + '\n')
    print('codes:', len(key), 'key sha256:', hashlib.sha256(text.encode('utf-8')).hexdigest())


def run(folder):
    from . import univers3d as U, corps
    from .app import vivant                       # the presets as the live window loads them (no window is opened)
    folder = Path(folder)
    key = json.loads((folder / 'sealed' / 'cle.json').read_text(encoding='utf-8'))['cle']
    presets = vivant.presets()
    for code in sorted(key):
        out = folder / 'runs' / code
        if (out / 'serie.npz').exists():
            continue
        r = key[code]
        s = dict(presets[r['physique']][1], seed=r['graine'], crispr={} if r['crispr'] else None)
        t0 = time.time()
        u = U.Universe(s, n=SIZE)
        m0 = u.total()
        b = corps.Bodies(every=LOOK)
        ticks, shares, btick, bcount, lasting, rejoined, divisions = [], [], [], [], [], [], []
        for step in range(STEPS + 1):
            if step % SAMPLE == 0:
                ticks.append(u.tick)
                shares.append(u.shares().copy())
            if step % LOOK == 0:
                b.look(u)
                btick.append(u.tick)
                bcount.append(b.count)
                lasting.append(b.lasting)
                rejoined.append(b.rejoined)
                divisions.append(b.divisions)
            if step < STEPS:
                u.step()
        rows = len(u.P)
        S = np.zeros((len(shares), rows))
        for i, x in enumerate(shares):
            S[i, :len(x)] = x
        out.mkdir(parents=True)
        with open(out / 'serie.npz', 'xb') as f:
            np.savez_compressed(f, ticks=np.array(ticks), shares=S, parent=np.array(u.parent), btick=np.array(btick),
                                bodies=np.array(bcount), lasting=np.array(lasting), rejoined=np.array(rejoined),
                                divisions=np.array(divisions), drift=np.float64(abs(u.total() / m0 - 1)))
        if u.crispr is not None:
            with open(folder / 'sealed' / f'{code}_crispr.json', 'x', encoding='utf-8') as f:
                json.dump(u.crispr.record(u), f)
        print(code, f'{time.time() - t0:.0f} s', flush=True)


# ---------- measures: from runs/ only; this function never opens sealed/
def lineages(parent):
    """The founder of each rule (following parents back to a rule with none)."""
    parent = np.asarray(parent)
    out = np.arange(len(parent))
    for i in range(len(parent)):
        j, seen = i, 0
        while parent[j] >= 0 and seen < len(parent):
            j, seen = int(parent[j]), seen + 1
        out[i] = j
    return out


def measures(serie):
    z = serie
    ticks, S = z['ticks'], z['shares']
    half = ticks >= STEPS // 2
    found = lineages(z['parent'])
    L = np.zeros((len(S), int(found.max()) + 1))
    for i, f in enumerate(found):
        L[:, f] += S[:, i]
    p = np.where(S > 0, S, 1)
    effective = np.exp(-(S * np.log(p)).sum(axis=1))
    top = S.argmax(axis=1)[half]
    bhalf = z['btick'] >= STEPS // 2
    return dict(lignees=float((L[half] >= SHARE).sum(axis=1).mean()),
                regles=float((S[half] >= SHARE).sum(axis=1).mean()),
                diversite=float(effective[half].mean()),
                dominance=float(L[half].max(axis=1).mean()),
                changements_de_tete=int((np.diff(top) != 0).sum()),
                corps=float(z['bodies'][bhalf].mean()),
                durables=int(z['lasting'][-1]), confirmees=int(z['divisions'][-1]), rejointes=int(z['rejoined'][-1]),
                regles_apparues=int(S.shape[1]), ecart=float(z['drift']))


def measure(folder):
    folder = Path(folder)
    codes = (folder / 'codes.txt').read_text(encoding='utf-8').split()
    rows = {}
    for code in codes:
        with np.load(folder / 'runs' / code / 'serie.npz', allow_pickle=False) as z:
            rows[code] = measures(z)
    with open(folder / 'mesures.json', 'x', encoding='utf-8') as f:
        json.dump(rows, f, indent=1)
    print('measured', len(rows), 'codes; sha256 of mesures.json:',
          hashlib.sha256((folder / 'mesures.json').read_bytes()).hexdigest())


# ---------- unblinding
def sign_flip(d):
    """Two-sided exact paired test: the share of the 2^n sign flips whose mean is at least as far from 0."""
    d = np.asarray(d, float)
    n = len(d)
    signs = ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1) * 2 - 1
    means = (signs * d).mean(axis=1)
    return float((np.abs(means) >= abs(d.mean()) - 1e-12).mean())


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
        pairs.setdefault(r['paire'], {})['avec' if r['crispr'] else 'sans'] = (code, r['physique'], m[code])
    names = list(next(iter(m.values())).keys())
    report = dict(cle_sha256=sha, paires=len(pairs), mesures={})
    for name in names:
        d = np.array([pairs[k]['avec'][2][name] - pairs[k]['sans'][2][name] for k in sorted(pairs)], float)
        report['mesures'][name] = dict(moyenne_sans=float(np.mean([pairs[k]['sans'][2][name] for k in pairs])),
                                       moyenne_avec=float(np.mean([pairs[k]['avec'][2][name] for k in pairs])),
                                       difference_moyenne=float(d.mean()), difference_mediane=float(np.median(d)),
                                       paires_plus=int((d > 0).sum()), paires_moins=int((d < 0).sum()), paires_egales=int((d == 0).sum()),
                                       p=sign_flip(d))
    report['par_paire'] = {int(k): dict(physique=v['sans'][1], sans=v['sans'][0], avec=v['avec'][0],
                                        sans_mesures=v['sans'][2], avec_mesures=v['avec'][2]) for k, v in sorted(pairs.items())}
    with open(folder / 'resultats.json', 'x', encoding='utf-8') as f:
        json.dump(report, f, indent=1)
    return report


if __name__ == '__main__':
    what, folder = sys.argv[1], sys.argv[2]
    {'plan': plan, 'run': run, 'measure': measure}.get(what, lambda f: unblind(f, sys.argv[3]))(folder)
