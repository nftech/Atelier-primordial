"""One traveller, one scheme (ref | half | fine), from the Study 10 start; exploratory, after opening.
3D frames every 20 reference steps; every single step in a window of 40 reference steps (a slice through the body).
  xvfb-run ... python cmp.py CODE MODE OUTDIR"""
import sys, json
CODE, MODE, OUTD = sys.argv[1], sys.argv[2], sys.argv[3]
sys.argv = [sys.argv[0], '/tmp/dtdx_unused']
exec(open('/tmp/film/capture_hd.py').read().split('# ------------------------------------------------------------------ 1.')[0])
import numpy as np                                                            # noqa: E402
sys.path.insert(0, '/tmp/kitfull')
import etude10 as E                                                           # noqa: E402
from primordial import univers3d as U2                                        # noqa: E402
from primordial.bases import universe                                         # noqa: E402
from primordial.app.volume import Volume                                      # noqa: E402
KEY = json.loads(open('/tmp/e10open/sealed_key.json' if False else '/tmp/e10open/res/sealed/cle.json').read())
CFG = KEY['reglages']; r = KEY['cle'][CODE]
s = U2.from_json(dict(r['reglages'], rate=0.)); s['murs'] = [0, 0, 0]
F, scale = {'ref': (1., 1.), 'half': (2., 1.), 'fine': (2.25, 1.5)}[MODE]
if MODE == 'half': s['dt'] = .1
if MODE == 'fine': s['R'] = float(s['R']) * 1.5
n = int(CFG['n_rand'] * scale)
u = universe(s, n=n)
A = E.ball(E.synthetic_body(CFG['ball_cells'], CFG['ball_matter'], r['voies']), CFG['n_rand'], np.random.default_rng(r['graine']))
if MODE == 'fine':
    from scipy.ndimage import zoom
    A = np.stack([zoom(a, 1.5, order=1, mode='grid-wrap', grid_mode=True) for a in A])
u.A[:] = A; u.G[:] = 0
v = Volume(); v.resize(960, 540); v.grid, v.smooth, v.show_cut = True, True, False; v.show()
v.cam.az, v.cam.el = .55, .42
pump(1.)
OUT = Path(OUTD) / f'{CODE}_{MODE}'; (OUT / 'v3d').mkdir(parents=True, exist_ok=True)
END = CFG['end']                       # 3000 reference steps
W0, W1 = 1500, 1540                    # the every-step window, in reference steps
show = 'canaux' if r['voies'] == 3 else 'especes'
total_steps = int(round(END * F))
every3d = int(round(20 * F)) if MODE != 'fine' else 45
w0, w1 = int(round(W0 * F)), int(round(W1 * F))
slices, times, d1, d2, prev, prev2, k = [], [], [], [], None, None, 0
centre = None
for t in range(total_steps + 1):
    if t % every3d == 0:
        v.set_volume(u.rgba(show=show)); v.update(); pump(.03)
        img = v.grab().toImage(); img.setDevicePixelRatio(1.0)
        img.save(str(OUT / 'v3d' / f'{k:05d}.jpg'), 'JPG', 90); k += 1
    if w0 - 2 <= t <= w1:
        a = u.A.sum(0)
        if centre is None:
            centre = [int(round(c)) % n for c in E.circ_com(a)]
        if prev is not None: d1.append(float(np.abs(a - prev).sum() / a.sum()))
        if prev2 is not None: d2.append(float(np.abs(a - prev2).sum() / a.sum()))
        prev2, prev = prev, a.copy()
        if t >= w0:
            slices.append(np.roll(u.A[:3, :, :, :], [-c + n // 2 for c in centre], axis=(1, 2, 3))[:, :, :, n // 2].astype(np.float32))
            times.append(t / F)
    if t < total_steps:
        u.step()
d1a, d2a = np.array(d1), np.array(d2)
np.savez_compressed(OUT / 'window.npz', slices=np.array(slices), times=np.array(times))
(OUT / 'info.json').write_text(json.dumps(dict(code=CODE, mode=MODE, F=F, scale=scale, n=n, every3d=every3d, frames=k,
    moved=float(d1a.mean() / 2), ratio=float((d2a / d1a[1:]).mean()), dt=float(u.dt), R=float(s['R']))))
print(CODE, MODE, 'done', k, flush=True)
import os; os._exit(0)
