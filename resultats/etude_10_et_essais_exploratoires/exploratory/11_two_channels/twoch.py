"""Exploratory, unplanned (17 Dec 2026): the missing middle of Study 10.
Study 10 found travellers in 12 of 80 random worlds with three channels and 2 of 160 with one. Here the same 80
three-channel worlds (same physics, same ball seed) are run with two channels: one channel of the ball is emptied
(chosen at random per world, seeded) and its matter shared by the other two, so the total is unchanged.
Same cube (32, faces join), same 3,000 steps, same tracker and same travel rule as the sealed study.
One JSON line per world in twoch.jsonl; resumable. Run as: python twoch.py PART NPARTS"""
import json, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, '/tmp/kitfull')
import etude10 as E

HERE = Path(__file__).parent; OUT = HERE / 'twoch.jsonl'
KEY = json.load(open('/tmp/e10open/res/sealed/cle.json')); CFG = KEY['reglages']
SEALED = json.load(open('/tmp/e10open/res/mesures.json'))
WORLDS = sorted(c for c, r in KEY['cle'].items() if r['bras'] == 'trois_voies')
DROP = dict(zip(WORLDS, np.random.default_rng(20261217).integers(0, 3, len(WORLDS)).tolist()))


def run(code):
    from primordial import univers3d as U, corps
    from primordial.bases import universe
    r = KEY['cle'][code]; drop = DROP[code]
    body = E.synthetic_body(CFG['ball_cells'], CFG['ball_matter'], 3)
    body[drop] = 0; body *= CFG['ball_matter'] / body.sum()
    s = U.from_json(dict(r['reglages'], rate=0.)); s['murs'] = [0, 0, 0]
    u = universe(s, n=CFG['n_rand'])
    u.A[:] = E.ball(body, u.n, np.random.default_rng(r['graine'])); u.G[:] = 0
    m0 = u.A.sum((1, 2, 3))
    rows, lost = E.track(u, dict(CFG, travel=CFG['travel']), corps)
    m1 = u.A.sum((1, 2, 3))
    m = E.measures_of(dict(lignes=rows, perdu=np.bool_(lost), derive=abs(m1.sum() / m0.sum() - 1), voies_vides=float(m1[drop]), seuil=CFG['travel']), CFG)
    three = SEALED[code]
    return dict(code=code, dropped=drop, travels=m['voyage'], distance=round(m['distance'], 2), straightness=round(m['rectitude'], 3),
                cells=m['cases_fin'], lost=m['perdu'], empty_channel_after=round(float(m1[drop]), 6),
                three_channels=dict(travels=bool(three['voyage']), distance=round(three['distance'], 2)))


if __name__ == '__main__':
    part, nparts = int(sys.argv[1]), int(sys.argv[2])
    for i, code in enumerate(WORLDS):
        if i % nparts != part: continue
        done = {json.loads(l)['code'] for l in OUT.read_text().splitlines()} if OUT.exists() else set()
        if code in done: continue
        t0 = time.time(); res = run(code); res['secs'] = round(time.time() - t0)
        with open(OUT, 'a') as f: f.write(json.dumps(res) + '\n')
        print(code, res['dropped'], res['travels'], res['distance'], '| three channels:', res['three_channels'], res['secs'], flush=True)
