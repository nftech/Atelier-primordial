"""Exploratory single-channel search (see PLAN.md). Resumable: one JSON line per world in results.jsonl."""
import importlib.util
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

KIT = '/tmp/kitfull'
sys.path.insert(0, KIT)
OUT = Path('/home/claude/onechan/results.jsonl')
CFG = dict(settle=200, end=1000, look=20, min_piece=50, travel=5.0, straight=0.5)


def load_e9():
    spec = importlib.util.spec_from_file_location('etude9', f'{KIT}/etude9.py')
    E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
    return E


def plan():
    from primordial import univers3d as U
    jobs = []
    ra = np.random.default_rng(20261214)
    for i in range(120):
        s = U.draw(ra, k=9, channels=1, genomes=1)
        jobs.append(dict(id=f'A{i:03d}', group='A', channels=1, s=U.to_json(s)))
    rb = np.random.default_rng(20261215)
    for i in range(40):
        s = U.draw(rb, k=9, channels=3, genomes=1)
        jobs.append(dict(id=f'B{i:03d}', group='B', channels=3, s=U.to_json(s)))
    z = np.load(f'{KIT}/etude9_donnees.npz'); meta = json.loads(str(z['meta']))
    ph = meta['H1']['physique']
    base = dict(ph, P=[z['H1_P'][5].tolist()], Q=[z['H1_Q'][5].tolist()], seed=1)
    jobs.append(dict(id='C3', group='C', channels=3, s=base, name='Riliara chlorensis, three channels'))
    one = dict(base, c0=[0] * 9, c1=[0] * 9)
    jobs.append(dict(id='C1', group='C', channels=1, s=one, name='Riliara chlorensis, rewired to one channel'))
    return jobs


def run(job):
    E = load_e9()
    from primordial import univers3d as U, corps
    from primordial.bases import universe
    s = U.from_json(dict(job['s'], rate=0.))
    s['murs'] = [0, 0, 0]
    u = universe(s, n=32)
    tot = np.array([700., 0, 0]) if job['channels'] == 1 else np.array([700 / 3] * 3)
    body = np.zeros((3, 10, 10, 9)); body[:] = (tot / 900)[:, None, None, None]   # 900 cells, matter per channel
    rng = np.random.default_rng(abs(hash(job['id'])) % 2 ** 32 if False else int.from_bytes(job['id'].encode(), 'big') % 2 ** 32)
    u.A[:] = E.ball(body, u.n, rng)
    u.G[:] = 0
    rows, lost = E.track(u, dict(CFG), corps)
    m = E.measures_of(dict(genre=np.array('deplacement'), lignes=rows, perdu=np.bool_(lost), derive=np.float64(0)), CFG)
    m.update(id=job['id'], group=job['group'], channels=job['channels'], name=job.get('name'),
             theta=float(s['theta']), R=float(s['R']), ch_end=[float(x) for x in u.A.sum(axis=(1, 2, 3))])
    with open(OUT, 'a') as f:
        f.write(json.dumps(m) + '\n')
    return job['id'], m['voyage'], round(m['distance'], 2)


if __name__ == '__main__':
    done = {json.loads(l)['id'] for l in OUT.read_text().splitlines()} if OUT.exists() else set()
    jobs = [j for j in plan() if j['id'] not in done]
    jobs.sort(key=lambda j: {'C': 0, 'A': 1, 'B': 2}[j['group']])          # C first: a quick check of the pipeline
    with Pool(2) as p:
        for r in p.imap_unordered(run, jobs):
            print(*r, flush=True)
