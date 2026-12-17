"""Exploratory, unplanned (17 Dec 2026): remove the matter of one channel from a travelling body, in open space.
For each three-channel single-body traveller of the Study 10 catalogue:
  settle 600 steps in open space from its own ball, save the state, then four branches of 1,400 steps:
  'none' (control), and channel 0, 1 or 2 emptied at that moment.
One JSON line per (traveller, branch) in knockout.jsonl; resumable.
  python knockout.py [CODE ...]"""
import json, pickle, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, '/tmp/kitfull'); sys.path.insert(0, str(Path(__file__).parent))
import etude10 as E
from open_space import OpenSpace

HERE = Path(__file__).parent; OUT = HERE / 'knockout.jsonl'
KEY = json.load(open('/tmp/e10open/res/sealed/cle.json')); CFG = KEY['reglages']
CODES = ['Y015', 'Y234', 'Y263', 'Y212', 'Y062', 'Y048', 'Y140', 'Y077', 'Y116']
B, SETTLE, AFTER = 48, 600, 1400


def build(code):
    from primordial import univers3d as U
    from primordial.bases import universe
    r = KEY['cle'][code]
    s = U.from_json(dict(r['reglages'], rate=0.)); s['murs'] = [0, 0, 0]
    u = universe(s, n=B)
    A = E.ball(E.synthetic_body(CFG['ball_cells'], CFG['ball_matter'], r['voies']), 32, np.random.default_rng(r['graine']))
    c = np.round(E.circ_com(A.sum(0))).astype(int); A = np.roll(A, tuple(16 - c), axis=(1, 2, 3))
    big = np.zeros((3, B, B, B)); o = (B - 32) // 2; big[:, o:o + 32, o:o + 32, o:o + 32] = A
    u.A[:] = big; u.G[:] = 0
    os_ = OpenSpace(u); os_.R = float(s['R'])
    return os_


def branch(os_, cond):
    path, every = [], 20
    vox_i, vox_v = [], []
    for t in range(AFTER + 1):
        if t % every == 0:
            p = os_.position(); path.append(None if p is None else p.tolist())
            T = os_.u.A.sum(0); keep = T > 2e-3 * max(T.max(), 1e-12)
            vox_i.append(np.argwhere(keep).astype(np.int16)); vox_v.append(os_.u.A[:, keep].T.astype(np.float16))
        if t < AFTER: os_.step()
    ok = [p for p in path if p is not None]
    P = np.array(ok) if ok else np.zeros((1, 3))
    net = float(np.linalg.norm(P[-1] - P[0])) if len(P) > 1 else 0.
    seg = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()) if len(P) > 1 else 0.
    half = len(P) // 2
    late = float(np.linalg.norm(P[-1] - P[half])) if len(P) > 2 else 0.
    return dict(distance=net, straightness=net / seg if seg > 0 else 0., late_distance=late, lost_body=len(ok) < len(path),
                body_matter=os_.body_matter().round(2).tolist(), box_matter=os_.u.A.sum((1, 2, 3)).round(2).tolist(),
                left=os_.left.round(3).tolist(), min_clearance=round(float(os_.min_clearance), 1)), path, vox_i, vox_v


if __name__ == '__main__':
    codes = sys.argv[1:] or CODES
    import os
    for code in codes:
        done = {(j['code'], j['cond']) for j in map(json.loads, OUT.read_text().splitlines())} if OUT.exists() else set()
        conds = [c for c in ('none', 0, 1, 2) if (code, c) not in done]
        if not conds: continue
        lock = HERE / f'lock_{code}'
        if lock.exists():
            try: os.kill(int(lock.read_text()), 0); continue          # another live process has it
            except (OSError, ValueError): pass
        lock.write_text(str(os.getpid()))
        t0 = time.time(); os_ = build(code); sf = HERE / f'settled_{code}.pkl'
        if sf.exists():
            st = pickle.load(open(sf, 'rb')); os_.restore(st)
        else:
            for _ in range(SETTLE): os_.step()
            st = os_.save(); pickle.dump(st, open(str(sf) + '.tmp', 'wb')); Path(str(sf) + '.tmp').rename(sf)
        before = os_.body_matter().round(2).tolist()
        for cond in conds:
            os_.restore(st)
            if cond != 'none': os_.u.A[cond] = 0.
            res, path, vi, vv = branch(os_, cond)
            res.update(code=code, cond=cond, settle=SETTLE, after=AFTER, box=B, body_before=before, secs=round(time.time() - t0))
            np.savez_compressed(HERE / f'ko_{code}_{cond}.npz', path=np.array([p if p else [np.nan] * 3 for p in path]),
                                idx=np.concatenate(vi), val=np.concatenate(vv), n=np.array([len(x) for x in vi]))
            with open(OUT, 'a') as f: f.write(json.dumps(res) + '\n')
            print(code, cond, round(res['distance'], 1), round(res['straightness'], 2), res['body_matter'], flush=True)
            t0 = time.time()
