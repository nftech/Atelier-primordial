"""Exploratory: each catalogue traveller from the same ball and seed in a cube of 64 (same grain, same physics, same 3,000 steps).
Does speed or behaviour change when the world is bigger and the body meets its own wake less often?"""
import json, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
sys.path.insert(0, '/tmp/kitfull')
import etude10 as E
RES = Path('/tmp/e10open/res'); OUT = Path('/home/claude/e10more/big.jsonl')
KEY = json.loads((RES / 'sealed/cle.json').read_text()); CFG = KEY['reglages']
CAT = json.loads((RES / 'resultats.json').read_text())['catalogue']
N = 64

def go(code):
    from primordial import univers3d as U, corps
    from primordial.bases import universe
    r = KEY['cle'][code]; t0 = time.time()
    s = U.from_json(dict(r['reglages'], rate=0.)); s['murs'] = [0, 0, 0]
    u = universe(s, n=N)
    u.A[:] = E.ball(E.synthetic_body(CFG['ball_cells'], CFG['ball_matter'], r['voies']), N, np.random.default_rng(r['graine']))
    u.G[:] = 0
    rows, lost = E.track(u, CFG, corps)
    np.save(f'/home/claude/e10more/big_{code}.npy', rows)
    m = E.measures_of(dict(lignes=rows, perdu=np.bool_(lost), derive=0., voies_vides=0., seuil=CFG['travel']), CFG)
    out = dict(code=code, n=N, distance=m['distance'], rectitude=m['rectitude'], cases=m['cases_fin'], perdu=m['perdu'],
               pieces_end=int(rows[-1, 5]), pieces_max=int(rows[:, 5].max()), secs=round(time.time() - t0))
    with open(OUT, 'a') as f:
        f.write(json.dumps(out) + '\n')
    return code, round(out['distance'], 1), out['secs']

if __name__ == '__main__':
    done = {json.loads(l)['code'] for l in OUT.read_text().splitlines()} if OUT.exists() else set()
    order = ['Y015', 'Y140', 'Y263', 'Y234', 'Y062', 'Y048', 'Y116', 'Y077', 'Y212', 'Y173']  # true travellers, wide ones first; fragmenting worlds left out
    jobs = [c for c in order if c not in done]
    with Pool(2) as p:
        for x in p.imap_unordered(go, jobs):
            print(*x, flush=True)
