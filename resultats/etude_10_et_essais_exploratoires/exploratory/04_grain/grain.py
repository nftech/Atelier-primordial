"""Exploratory: the 10 single-body travellers at several grains (grid and kernels scaled together, dt 0.2, steps x scale^2).
Saves the track, so direction and speed can be compared across grains."""
import json, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
sys.path.insert(0, '/tmp/kitfull')
import etude10 as E
RES = Path('/tmp/e10open/res'); HERE = Path('/home/claude/grain'); OUT = HERE / 'grain.jsonl'
KEY = json.loads((RES / 'sealed/cle.json').read_text()); CFG = KEY['reglages']
ORDER = ['Y015', 'Y263', 'Y212', 'Y062', 'Y048', 'Y140', 'Y077', 'Y234', 'Y116', 'Y173']

def go(job):
    code, scale = job
    from primordial import univers3d as U, corps
    from primordial.bases import universe
    from scipy.ndimage import zoom
    r = KEY['cle'][code]; t0 = time.time(); F = scale ** 2
    s = U.from_json(dict(r['reglages'], rate=0.)); s['murs'] = [0, 0, 0]; s['R'] = float(s['R']) * scale
    n = int(round(CFG['n_rand'] * scale)); u = universe(s, n=n)
    A = E.ball(E.synthetic_body(CFG['ball_cells'], CFG['ball_matter'], r['voies']), CFG['n_rand'], np.random.default_rng(r['graine']))
    if scale != 1:
        A = np.stack([zoom(a, scale, order=1, mode='grid-wrap', grid_mode=True) for a in A])
    u.A[:] = A; u.G[:] = 0
    c = dict(CFG, settle=int(CFG['settle'] * F), end=int(CFG['end'] * F), look=max(1, int(round(CFG['look'] * F))), min_piece=int(CFG['min_piece'] * scale ** 3))
    rows, lost = E.track(u, c, corps)
    np.save(HERE / f'rows_{code}_{scale}.npy', rows)
    m = E.measures_of(dict(lignes=rows, perdu=np.bool_(lost), derive=0., voies_vides=0., seuil=CFG['travel'] * scale), c)
    net = rows[-1, 1:4] - rows[0, 1:4]; d = float(np.linalg.norm(net))
    out = dict(code=code, scale=scale, distance=m['distance'] / scale, rectitude=m['rectitude'], cases=m['cases_fin'] / scale ** 3,
               perdu=bool(m['perdu']), dir=(net / d).tolist() if d > 0 else [0, 0, 0], secs=round(time.time() - t0))
    with open(OUT, 'a') as f: f.write(json.dumps(out) + '\n')
    return code, scale, round(out['distance'], 1), out['secs']

if __name__ == '__main__':
    scales = [float(x) for x in sys.argv[1:]]
    done = {(j['code'], j['scale']) for j in map(json.loads, OUT.read_text().splitlines())} if OUT.exists() else set()
    jobs = [(c, s) for s in scales for c in ORDER if (c, s) not in done]
    with Pool(2) as p:
        for x in p.imap_unordered(go, jobs): print(*x, flush=True)
