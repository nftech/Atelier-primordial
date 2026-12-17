"""Exploratory: is the start chaotic? One traveller, its own ball, and copies nudged by one part in a million (or a billion).
Base and copy are stepped together; we record how far apart they are at each step, and each one's heading."""
import json, sys, time
from multiprocessing import Pool
import numpy as np
sys.path.insert(0, '/tmp/kitfull')
import etude10 as E
KEY = json.load(open('/tmp/e10open/res/sealed/cle.json')); CFG = KEY['reglages']
CODE = sys.argv[1]; STEPS = 1200

def make(eps, k):
    from primordial import univers3d as U
    from primordial.bases import universe
    r = KEY['cle'][CODE]
    s = U.from_json(dict(r['reglages'], rate=0.)); s['murs'] = [0, 0, 0]
    u = universe(s, n=CFG['n_rand'])
    A = E.ball(E.synthetic_body(CFG['ball_cells'], CFG['ball_matter'], r['voies']), CFG['n_rand'], np.random.default_rng(r['graine']))
    if eps:
        tot = A.sum(); A = A * (1 + eps * np.random.default_rng(1000 + k).standard_normal(A.shape)); A *= tot / A.sum()
    u.A[:] = A; u.G[:] = 0
    return u

def go(job):
    eps, k = job
    a, b = make(0., 0), make(eps, k)
    n = a.A.shape[1]; dist = []; pos = np.zeros(3); prev = E.circ_com(b.A.sum(0)); path = [pos.copy()]
    for t in range(STEPS):
        a.step(); b.step()
        dist.append(float(np.abs(a.A - b.A).sum() / a.A.sum() / 2))
        c = E.circ_com(b.A.sum(0)); d = (c - prev + n / 2) % n - n / 2; pos = pos + d; prev = c; path.append(pos.copy())
    path = np.array(path); net = path[-1] - path[200]
    return dict(eps=eps, k=k, dist=dist, heading=(net / np.linalg.norm(net)).tolist(), travelled=float(np.linalg.norm(net)))

if __name__ == '__main__':
    jobs = [(1e-6, k) for k in range(6)] + [(1e-9, k) for k in range(6, 8)] + [(0., 99)]
    out = []
    with Pool(2) as p:
        for r in p.imap_unordered(go, jobs):
            out.append(r); d = r['dist']
            print(r['eps'], r['k'], 'apart at 50/100/200/400/800/1200:', ' '.join(f'{d[i-1]:.1e}' for i in (50, 100, 200, 400, 800, 1200)), '| heading', [round(x, 2) for x in r['heading']], round(r['travelled'], 1), flush=True)
    json.dump(out, open(f'nudge_{CODE}.json', 'w'))
