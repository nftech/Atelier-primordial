"""Exploratory checks of the one-channel traveller A016: is its travel an artefact of the time step or of the grid?
  python chk.py smooth            step-by-step record, steps 1000..1200
  python chk.py dt F              time step 0.2/F, F times the steps
  python chk.py fine              grid and kernels 1.5 times finer (n=48), 2.25 times the steps"""
import json, sys, time
import numpy as np
sys.path.insert(0, '/home/claude/onechan')
import search as S
E = S.load_e9()
from primordial import univers3d as U, corps
from primordial.bases import universe
job = [j for j in S.plan() if j['id'] == 'C3'][0]

def world(n=32, dt=None, Rx=1.):
    s = U.from_json(dict(job['s'], rate=0.)); s['murs'] = [0, 0, 0]
    if dt: s['dt'] = dt
    s['R'] = float(s['R']) * Rx
    u = universe(s, n=n)
    body = np.zeros((3, 10, 10, 9)); body[:] = (np.array([700 / 3] * 3) / 900)[:, None, None, None]
    rng = np.random.default_rng(int.from_bytes(b'C3', 'big') % 2 ** 32)
    A = E.ball(body, 32, rng)
    if n != 32:
        from scipy.ndimage import zoom
        A = np.stack([zoom(a, n / 32, order=1, mode='grid-wrap', grid_mode=True) for a in A])
    u.A[:] = A; u.G[:] = 0
    return u

mode = sys.argv[1]; t0 = time.time()
if mode == 'smooth':
    u = world()
    for _ in range(600): u.step()
    rows = []; prev2 = prev = None
    for t in range(200):
        a = u.A.sum(0).copy(); c = E.circ_com(a)
        r = dict(t=1000 + t, com=[float(x) for x in c], mx=float(a.max()))
        if prev is not None: r['d1'] = float(np.abs(a - prev).sum() / a.sum())
        if prev2 is not None: r['d2'] = float(np.abs(a - prev2).sum() / a.sum())
        rows.append(r); prev2, prev = prev, a; u.step()
    json.dump(rows, open('smooth3.json', 'w'))
else:
    if mode == 'dt':
        F = float(sys.argv[2]); u = world(dt=.2 / F); scale = 1.; tag = f'dt{sys.argv[2]}'
    else:
        F = 2.25; u = world(n=48, Rx=1.5); scale = 1.5; tag = 'fine'
    cfg = dict(S.CFG, settle=int(200 * F), end=int(1000 * F), look=int(20 * F), min_piece=int(50 * scale ** 3))
    rows, lost = E.track(u, cfg, corps)
    m = E.measures_of(dict(genre=np.array('deplacement'), lignes=rows, perdu=np.bool_(lost), derive=np.float64(0)), cfg)
    m.update(tag=tag, physical_distance=m['distance'] / scale, mass=float(u.A.sum()), secs=time.time() - t0)
    open('out3.jsonl', 'a').write(json.dumps(m) + '\n')
print(mode, 'done', round(time.time() - t0), flush=True)
