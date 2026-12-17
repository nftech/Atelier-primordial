"""A traveller found in the two-channel batch, run again in open space (exploratory).
Same physics and ball seed as its Study 10 world, the same channel emptied at the start, box 48, 3,000 steps.
Writes box_<CODE>_48d<ch>.npy (position every step) and vox_<CODE>_48d<ch>.npz (every 20 steps) in the openbox
format, so the perspective renderer can draw it.  python new_glider_run.py CODE CHANNEL"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, '/tmp/kitfull'); sys.path.insert(0, '/home/claude/openspace')
import etude10 as E
from open_space import OpenSpace
from primordial import univers3d as U
from primordial.bases import universe
CODE, CH = sys.argv[1], int(sys.argv[2]); B, STEPS = 48, 3000
KEY = json.load(open('/tmp/e10open/res/sealed/cle.json')); CFG = KEY['reglages']; r = KEY['cle'][CODE]
s = U.from_json(dict(r['reglages'], rate=0.)); s['murs'] = [0, 0, 0]
body = E.synthetic_body(CFG['ball_cells'], CFG['ball_matter'], 3); body[CH] = 0; body *= CFG['ball_matter'] / body.sum()
A = E.ball(body, 32, np.random.default_rng(r['graine']))
c = np.round(E.circ_com(A.sum(0))).astype(int); A = np.roll(A, tuple(16 - c), axis=(1, 2, 3))
u = universe(s, n=B); big = np.zeros((3, B, B, B)); o = (B - 32) // 2; big[:, o:o + 32, o:o + 32, o:o + 32] = A
u.A[:] = big; u.G[:] = 0
os_ = OpenSpace(u, R=s['R'])
path, vi, vv, vn, off = [], [], [], [], []
for t in range(STEPS + 1):
    p = os_.position(); path.append(p.tolist() if p is not None else path[-1])
    if t % 20 == 0:
        T = u.A.sum(0); keep = T > 2e-3 * max(T.max(), 1e-12); idx = np.argwhere(keep)
        vi.append(idx.astype(np.int16)); vv.append(u.A[:, keep].T.astype(np.float16)); vn.append(len(idx)); off.append(os_.origin.copy())
    if t < STEPS: os_.step()
H = Path('/home/claude/openbox'); tag = f'd{CH}'
np.save(H / f'box_{CODE}_{B}{tag}.npy', np.array(path))
np.savez_compressed(H / f'vox_{CODE}_{B}{tag}.npz', idx=np.concatenate(vi), val=np.concatenate(vv), n=np.array(vn), off=np.array(off), mid=0)
P = np.array(path); net = float(np.linalg.norm(P[-1] - P[0])); seg = float(np.linalg.norm(np.diff(P[::20], axis=0), axis=1).sum())
res = dict(code=CODE, dropped=CH, steps=STEPS, box=B, distance=round(net, 2), straightness=round(net / seg, 3),
           body_matter=os_.body_matter().round(2).tolist(), left=os_.left.round(3).tolist(), min_clearance=round(float(os_.min_clearance), 1))
with open('/home/claude/openspace/new_glider.jsonl', 'a') as f: f.write(json.dumps(res) + '\n')
print(res)
