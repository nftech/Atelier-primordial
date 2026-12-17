"""Study 10 catalogue, exploratory (after opening): replay each traveller, then the same start with a halved time
step and on a 1.5x finer grid (kernels 1.5x wider), over the same physical time.
  python robust.py   resumable, one JSON line per (code, mode) in robust.jsonl"""
import json, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
KIT = '/tmp/kitfull'; sys.path.insert(0, KIT)
import etude10 as E
RES = Path('/tmp/e10open/res'); OUT = Path('/home/claude/e10cat/robust.jsonl')
KEY = json.loads((RES / 'sealed/cle.json').read_text()); CFG = KEY['reglages']
CAT = json.loads((RES / 'resultats.json').read_text())['catalogue']


def go(job):
    code, mode = job
    from primordial import univers3d as U, corps
    from primordial.bases import universe
    r = KEY['cle'][code]; t0 = time.time()
    s = U.from_json(dict(r['reglages'], rate=0.)); s['murs'] = [0, 0, 0]
    F, scale, n = 1., 1., CFG['n_rand']
    if mode == 'half':
        F = 2.; s['dt'] = .1
    if mode == 'fine':
        F, scale = 2.25, 1.5; s['R'] = float(s['R']) * 1.5
    u = universe(s, n=int(n * scale))
    A = E.ball(E.synthetic_body(CFG['ball_cells'], CFG['ball_matter'], r['voies']), n, np.random.default_rng(r['graine']))
    if mode == 'fine':
        from scipy.ndimage import zoom
        A = np.stack([zoom(a, 1.5, order=1, mode='grid-wrap', grid_mode=True) for a in A])
    u.A[:] = A; u.G[:] = 0
    c = dict(CFG, settle=int(CFG['settle'] * F), end=int(CFG['end'] * F), look=int(CFG['look'] * F),
             min_piece=int(CFG['min_piece'] * scale ** 3))
    rows, lost = E.track(u, c, corps)
    m = E.measures_of(dict(lignes=rows, perdu=np.bool_(lost), derive=0., voies_vides=0., seuil=CFG['travel'] * scale), c)
    out = dict(code=code, mode=mode, distance=m['distance'] / scale, rectitude=m['rectitude'],
               cases=m['cases_fin'] / scale ** 3, perdu=m['perdu'], secs=round(time.time() - t0))
    if mode == 'replay':
        pc = np.load(RES / 'runs' / code / 'serie.npz')['lignes']
        out['ecart_max'] = float(np.abs(rows[:, 1:4] - pc[:, 1:4]).max()) if rows.shape == pc.shape else None
        np.save(f'/home/claude/e10cat/end_{code}.npy', u.A.astype(np.float32))
        prev2 = prev = None; d1, d2, com = [], [], []          # the step-by-step slosh, 40 steps after the end
        for t in range(41):
            a = u.A.sum(0).copy(); com.append(E.circ_com(a))
            if prev is not None: d1.append(np.abs(a - prev).sum() / a.sum())
            if prev2 is not None: d2.append(np.abs(a - prev2).sum() / a.sum())
            prev2, prev = prev, a; u.step()
        out['slosh'] = float(np.mean(d1)); out['d2_sur_d1'] = float(np.mean(np.array(d2) / np.array(d1[1:])))
    with open(OUT, 'a') as f:
        f.write(json.dumps(out) + '\n')
    return code, mode, round(out['distance'], 1), out['secs']


if __name__ == '__main__':
    done = {(j['code'], j['mode']) for j in map(json.loads, OUT.read_text().splitlines())} if OUT.exists() else set()
    jobs = [(e['code'], m) for m in ('replay', 'half', 'fine') for e in CAT if (e['code'], m) not in done]
    with Pool(2) as p:
        for x in p.imap_unordered(go, jobs):
            print(*x, flush=True)
