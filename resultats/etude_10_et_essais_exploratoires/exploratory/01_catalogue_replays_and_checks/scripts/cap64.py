"""Replay one Study 10 traveller exactly as etude10.run_one builds it, and draw it with the app's 3D view.
  xvfb-run -a -s "-screen 0 1920x1080x24" python cap10.py CODE OUTDIR    frames every 8 steps, 0..3000"""
import sys, json
CODE, OUTD = sys.argv[1], sys.argv[2]
EVERY = int(sys.argv[3]) if len(sys.argv) > 3 else 10
END = int(sys.argv[4]) if len(sys.argv) > 4 else None
sys.argv = [sys.argv[0], '/tmp/e10cap_unused']
exec(open('/tmp/film/capture_hd.py').read().split('# ------------------------------------------------------------------ 1.')[0])
import numpy as np                                                            # noqa: E402
sys.path.insert(0, '/tmp/kitfull')
import etude10 as E                                                           # noqa: E402
from primordial import univers3d as U2                                        # noqa: E402
from primordial.bases import universe                                         # noqa: E402
from primordial.app.volume import Volume                                      # noqa: E402
KEY = json.loads(open('/tmp/e10open/res/sealed/cle.json').read()); CFG = KEY['reglages']; r = KEY['cle'][CODE]
s = U2.from_json(dict(r['reglages'], rate=0.)); s['murs'] = [0, 0, 0]
N = 64
u = universe(s, n=N)
u.A[:] = E.ball(E.synthetic_body(CFG['ball_cells'], CFG['ball_matter'], r['voies']), N, np.random.default_rng(r['graine']))
u.G[:] = 0
v = Volume(); v.resize(960, 540); v.grid, v.smooth, v.show_cut = True, True, False; v.show()
v.cam.az, v.cam.el = .55, .42
pump(1.)
OUT = Path(OUTD) / CODE; OUT.mkdir(parents=True, exist_ok=True)
steps, cents = [], []
show = 'canaux' if r['voies'] == 3 else 'especes'
LAST = END or CFG['end']
for t in range(LAST + 1):
    if t % EVERY == 0:
        v.set_volume(u.rgba(show=show)); v.update(); pump(.03)
        img = v.grab().toImage(); img.setDevicePixelRatio(1.0)
        img.save(str(OUT / f'{t // EVERY:05d}.jpg'), 'JPG', 92)
        steps.append(t); cents.append(E.circ_com(u.A.sum(0)).tolist())
    if t < LAST:
        u.step()
(OUT / 'steps.json').write_text(json.dumps(dict(steps=steps, centres=cents)))
print(CODE, 'frames', len(steps), flush=True)
import os; os._exit(0)
