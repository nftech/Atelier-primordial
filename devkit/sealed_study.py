"""A sealed, blind, paired study for any model: the method of the Atelier's studies 4 to 7, in one file.

You write a study file (see example_study.py) that defines:
    NAME         a short name, e.g. 'beta_and_bodies'
    PROTOCOL     the file name of your protocol (written before anything runs)
    MASTER_SEED  the seed that draws the starts and the codes
    STARTS       how many paired starts (each start is run once in every arm)
    ARMS         the arm names, e.g. ('A', 'B')
    simulate(arm, seed)  -> dict of NumPy arrays: the raw record of one world (what you will measure)
    measures(record)     -> dict of numbers: computed from one record alone, without knowing its arm
    CONFIRM      list of (question, measure, arm X, arm Y, 'higher' or 'lower'): the confirmatory tests
    FILES        other files whose fingerprint goes into the seal (your model, your study file...)

Then:
    python sealed_study.py my_study.py plan    FOLDER   draw the starts and the blind codes; write the sealed key
    python sealed_study.py my_study.py seal    FOLDER   SEAL.txt: SHA-256 of the protocol, the files and the key
    python sealed_study.py my_study.py run     FOLDER   every world not yet done (resumes after a stop)
    python sealed_study.py my_study.py measure FOLDER   measures from the records alone, frozen, fingerprint noted
    python sealed_study.py my_study.py open    FOLDER   check both seals, open the key, test, print the verdict
    python sealed_study.py my_study.py all     FOLDER   all of it in order

The test is the exact two-sided sign-flip test on paired differences; the p-values of the confirmatory tests are
corrected together with Holm's method. A question is answered yes when its corrected p is below ALPHA (0.05) and
the mean difference goes the stated way. Nothing here depends on the Atelier: it works with any model.
MIT licence.
"""
import hashlib
import importlib.util
import json
import sys
import time
from pathlib import Path

import numpy as np

ALPHA = 0.05
EXACT_UP_TO = 20                                   # exact enumeration of signs up to 20 pairs; beyond, 200 000 random flips


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(study_file):
    spec = importlib.util.spec_from_file_location('study', study_file)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.__file__ = str(Path(study_file).resolve())
    return m


def sign_flip(d, seed=0):
    """Two-sided paired test: the share of sign patterns whose mean is at least as far from 0 as the observed one."""
    d = np.asarray(d, float); n = len(d)
    if n <= EXACT_UP_TO:
        signs = ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1) * 2 - 1
    else:
        signs = np.random.default_rng(seed).choice((-1, 1), size=(200_000, n))
    means = (signs * d).mean(axis=1)
    return float((np.abs(means) >= abs(d.mean()) - 1e-12).mean())


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    out, worst = [0.] * len(ps), 0.
    for rank, i in enumerate(order):
        worst = max(worst, min(1., (len(ps) - rank) * ps[i]))
        out[i] = worst
    return out


def plan(S, folder):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=False)
    rng = np.random.default_rng(S.MASTER_SEED)
    seeds = [int(s) for s in rng.choice(2 ** 31, size=S.STARTS, replace=False)]
    runs = [dict(start=i, seed=s, arm=a) for i, s in enumerate(seeds) for a in S.ARMS]
    codes = [f'W{i:04d}' for i in rng.permutation(len(runs))]
    key = dict(sorted(zip(codes, runs)))
    text = json.dumps(dict(study=S.NAME, key=key), indent=1)
    (folder / 'sealed').mkdir()
    (folder / 'sealed' / 'key.json').open('x', encoding='utf-8').write(text)
    (folder / 'codes.txt').open('x', encoding='utf-8').write('\n'.join(key) + '\n')
    print(f'Plan: {len(key)} worlds ({S.STARTS} starts x {len(S.ARMS)} arms). Key fingerprint: {hashlib.sha256(text.encode()).hexdigest()}')


def sealed_files(S):
    here = Path(S.__file__).parent
    return [Path(S.__file__)] + [here / S.PROTOCOL] + [here / f for f in getattr(S, 'FILES', ())] + [Path(__file__).resolve()]


def seal(S, folder):
    folder = Path(folder)
    lines = [f'{sha256(p)}  {p.name}' for p in sealed_files(S)] + [f'{sha256(folder / "sealed" / "key.json")}  sealed/key.json']
    (folder / 'SEAL.txt').open('x', encoding='utf-8').write(
        f'{S.NAME}, sealed on {time.strftime("%Y-%m-%d %H:%M:%S")}, before the first world.\n' + '\n'.join(lines) + '\n')
    print('Seal written:', folder / 'SEAL.txt')


def in_seal(folder, sealfile, name):
    for line in (Path(folder) / sealfile).read_text(encoding='utf-8').splitlines():
        p = line.split()
        if len(p) == 2 and p[1] == name:
            return p[0]
    raise SystemExit(f'{name} is not in {sealfile}')


def run(S, folder):
    folder = Path(folder)
    if not (folder / 'SEAL.txt').exists():
        raise SystemExit('Seal the study before running it.')
    key = json.loads((folder / 'sealed' / 'key.json').read_text(encoding='utf-8'))['key']
    todo = sorted(key, key=lambda c: (key[c]['start'], S.ARMS.index(key[c]['arm'])))
    for k, code in enumerate(todo):
        out = folder / 'runs' / f'{code}.npz'
        if out.exists():
            continue
        t0 = time.time()
        rec = S.simulate(key[code]['arm'], key[code]['seed'])
        out.parent.mkdir(exist_ok=True)
        part = out.with_suffix('.part.npz'); np.savez_compressed(part, **rec); part.replace(out)
        print(f'{code}  ({k + 1}/{len(todo)})  {time.time() - t0:.1f} s', flush=True)


def measure(S, folder):
    folder = Path(folder)
    key = json.loads((folder / 'sealed' / 'key.json').read_text(encoding='utf-8'))['key']
    done = sorted((folder / 'runs').glob('W*.npz'))
    if len(done) < len(key):
        raise SystemExit(f'Only {len(done)} of {len(key)} worlds are done: run them all before measuring.')
    m = {p.stem: {k: float(v) for k, v in S.measures(dict(np.load(p))).items()} for p in done}
    (folder / 'measures.json').open('x', encoding='utf-8').write(json.dumps(m, indent=1, sort_keys=True))
    (folder / 'SEAL_MEASURES.txt').open('x', encoding='utf-8').write(
        f'{S.NAME}, measures frozen on {time.strftime("%Y-%m-%d %H:%M:%S")}, before opening the key.\n{sha256(folder / "measures.json")}  measures.json\n')
    print(f'Measures of {len(m)} worlds frozen. Fingerprint: {sha256(folder / "measures.json")}')


def open_(S, folder):
    folder = Path(folder)
    if (folder / 'results.json').exists():
        raise SystemExit('This study is already open: its results are in results.json (they are never rewritten).')
    if sha256(folder / 'sealed' / 'key.json') != in_seal(folder, 'SEAL.txt', 'sealed/key.json'):
        raise SystemExit('The key differs from its seal: the study cannot be opened.')
    if sha256(folder / 'measures.json') != in_seal(folder, 'SEAL_MEASURES.txt', 'measures.json'):
        raise SystemExit('The measures differ from their seal: the study cannot be opened.')
    for p in sealed_files(S):
        if sha256(p) != in_seal(folder, 'SEAL.txt', p.name):
            print(f'WARNING: {p.name} has changed since the seal.')
    key = json.loads((folder / 'sealed' / 'key.json').read_text(encoding='utf-8'))['key']
    m = json.loads((folder / 'measures.json').read_text(encoding='utf-8'))
    starts = {}
    for code, r in key.items():
        starts.setdefault(r['start'], {})[r['arm']] = m[code]
    results = []
    for q, name, x, y, way in S.CONFIRM:
        pairs = [s for s in starts.values() if x in s and y in s]
        d = np.array([s[x][name] - s[y][name] for s in pairs])
        results.append(dict(question=q, measure=name, comparison=f'{x} - {y}', expected=way, pairs=len(d),
                            mean_x=float(np.mean([s[x][name] for s in pairs])), mean_y=float(np.mean([s[y][name] for s in pairs])),
                            mean_difference=float(d.mean()), higher=int((d > 0).sum()), lower=int((d < 0).sum()), p=sign_flip(d)))
    for r, p in zip(results, holm([r['p'] for r in results])):
        r['p_holm'] = p
        went = r['mean_difference'] > 0 if r['expected'] == 'higher' else r['mean_difference'] < 0
        r['answer'] = 'yes' if p < ALPHA and went else 'no'
    (folder / 'results.json').open('x', encoding='utf-8').write(json.dumps(dict(study=S.NAME, results=results), indent=1))
    for r in results:
        print(f"{r['question']}: {r['comparison']} on {r['measure']} ({r['expected']} expected): {r['mean_x']:.4g} vs {r['mean_y']:.4g}, "
              f"higher in {r['higher']}/{r['pairs']}, p = {r['p']:.4f}, Holm p = {r['p_holm']:.4f} -> {r['answer'].upper()}")


if __name__ == '__main__':
    S = load(sys.argv[1]); cmd, folder = sys.argv[2], sys.argv[3]
    steps = {'plan': [plan], 'seal': [seal], 'run': [run], 'measure': [measure], 'open': [open_],
             'all': [plan, seal, run, measure, open_]}[cmd]
    for f in steps:
        f(S, folder)
