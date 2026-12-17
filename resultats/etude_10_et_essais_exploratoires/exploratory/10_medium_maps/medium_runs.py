"""Exploratory, unplanned (17 Dec 2026): a glider meets a medium map in open space (open_space.py version 2).
From the settled state (step 600) of Thalia indigans (Y015) and Moriix roseina (Y263), 1,400 steps with:
  band_c  : a slab of channel c at density D, across the path, from 12 to 28 cells ahead of the body centre
  slope_c : channel c rising across the path, from 0 to 2 D over 40 cells, sideways (D where the body starts)
Same start state as the control branch of knockout.py ('none'), which is the same run with an empty medium.
One JSON line per (glider, condition) in medium.jsonl, voxels in med_<code>_<cond>.npz; resumable, lock files.
  python medium_runs.py [CODE ...]"""
import json, os, pickle, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, '/tmp/kitfull'); sys.path.insert(0, str(Path(__file__).parent))
from primordial import univers3d as U
from primordial.bases import universe
from open_space import OpenSpace

HERE = Path(__file__).parent; OUT = HERE / 'medium.jsonl'
KEY = json.load(open('/tmp/e10open/res/sealed/cle.json'))['cle']
CODES = ['Y015', 'Y263']; D = 0.02; AFTER = 1400; EVERY = 20
CONDS = [f'{k}_{c}' for k in ('band', 'slope') for c in (0, 1, 2)]


def heading(code):
    P = np.load(HERE / f'ko_{code}_none.npz')['path']; h = P[-1] - P[0]
    return P[0], h / np.linalg.norm(h)


def side(h):
    """A unit vector across the path."""
    e = np.eye(3)[np.argmin(np.abs(h))]; g = e - (e @ h) * h
    return g / np.linalg.norm(g)


def uphill(code, kind):
    """The direction in which a slope rises: sideways (slope), the other side (slopeneg), or the third way (slopew)."""
    p0, h = heading(code); g = side(h)
    return dict(slope=g, slopeneg=-g, slopew=np.cross(h, g)).get(kind)


def make_map(code, cond):
    p0, h = heading(code); kind, c = cond.split('_'); c = int(c); g = uphill(code, kind)

    def f(x, y, z):
        out = np.zeros((3,) + x.shape)
        if kind == 'band':
            a = (x - p0[0]) * h[0] + (y - p0[1]) * h[1] + (z - p0[2]) * h[2]
            out[c] = D * ((a >= 12) & (a < 28))
        else:                                              # a slope, rising towards g
            b = (x - p0[0]) * g[0] + (y - p0[1]) * g[1] + (z - p0[2]) * g[2]
            out[c] = np.clip(D * (1 + b / 20), 0, 2 * D)
        return out
    return f


def run(code, cond):
    s = U.from_json(dict(KEY[code]['reglages'], rate=0.)); s['murs'] = [0, 0, 0]
    st = pickle.load(open(HERE / f'settled_{code}.pkl', 'rb'))
    u = universe(s, n=48)
    o = OpenSpace(u, R=s['R']); o.restore(st)                 # the control's exact start
    o.map, o.uniform, o._cache = make_map(code, cond), None, None
    M = o.field(); inside = ~o.edge
    u.A[:, inside] += M[:, inside]; u.A[:, o.edge] = M[:, o.edge]   # the bath laid into the box
    o.left[:] = 0; m0 = o.box_matter().copy()
    path, bm, vi, vv, org, cl = [], [], [], [], [], []
    swelled = None
    for t in range(AFTER + 1):
        if t % EVERY == 0:
            cl.append(float(getattr(o, 'clearance', np.inf)))
            p = o.position(); path.append(p.tolist() if p is not None else [np.nan] * 3)
            bm.append(o.body_matter().tolist())
            T = u.A.sum(0); keep = T > 2e-3 * max(T.max(), 1e-12)
            vi.append(np.argwhere(keep).astype(np.int16)); vv.append(u.A[:, keep].T.astype(np.float16))
            org.append(o.origin.copy())
        if t % EVERY == 0 and cl[-1] < 0:                 # the body no longer fits: stop, the rest would not be valid
            swelled = t; break
        if t < AFTER: o.step()
    P = np.array(path); ok = ~np.isnan(P[:, 0]); Q = P[ok]
    net = float(np.linalg.norm(Q[-1] - Q[0])); seg = float(np.linalg.norm(np.diff(Q, axis=0), axis=1).sum())
    p0, h = heading(code); g = side(h); up = uphill(code, cond.split('_')[0])
    return dict(code=code, cond=cond, density=D, toward_richer=None if up is None else round(float((Q[-1] - Q[0]) @ up), 2), distance=round(net, 2), straightness=round(net / seg, 3) if seg else 0,
                along=round(float((Q[-1] - Q[0]) @ h), 2), across=round(float((Q[-1] - Q[0]) @ g), 2),
                lost_body=bool((~ok).any()), body_matter_start=np.round(bm[0], 2).tolist(), body_matter_end=np.round(bm[-1], 2).tolist(),
                balance=np.round(o.box_matter() + o.left - m0, 8).tolist(), min_clearance=round(float(o.min_clearance), 1), swelled_at=swelled, steps=t), \
        dict(path=P, body=np.array(bm), origin=np.array(org), clearance=np.array(cl), idx=np.concatenate(vi), val=np.concatenate(vv), n=np.array([len(x) for x in vi]))


if __name__ == '__main__':
    todo = [(c, k) for c in CODES for k in CONDS] + [('Y015', 'slopeneg_2'), ('Y015', 'slopew_2')]
    if sys.argv[1:]: todo = [t for t in todo if t[0] in sys.argv[1:]]
    for code, cond in todo:
        if True:
            done = {(j['code'], j['cond']) for j in map(json.loads, OUT.read_text().splitlines())} if OUT.exists() else set()
            if (code, cond) in done: continue
            lock = HERE / f'mlock_{code}_{cond}'
            if lock.exists():
                try: os.kill(int(lock.read_text()), 0); continue
                except (OSError, ValueError): pass
            lock.write_text(str(os.getpid()))
            t0 = time.time(); res, arr = run(code, cond); res['secs'] = round(time.time() - t0)
            np.savez_compressed(HERE / f'med_{code}_{cond}.npz', **arr)
            with open(OUT, 'a') as f: f.write(json.dumps(res) + '\n')
            print(json.dumps(res), flush=True)
