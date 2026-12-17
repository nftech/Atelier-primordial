"""Replay one sealed Study 9 world from its seed, exactly as etude9.run_one builds it, and draw it with the app's 3D view.

  python replay_cap.py CODE OUTDIR [every]     frames every `every` steps (default 2), steps 0..1700
Writes OUTDIR/CODE/00000.jpg ... and steps.json, plus the total-matter centre per frame (for the check).
"""
import sys, json
CODE, OUTD = sys.argv[1], sys.argv[2]
EVERY = int(sys.argv[3]) if len(sys.argv) > 3 else 2
sys.argv = [sys.argv[0], '/tmp/e9cap_unused']
exec(open('/tmp/film/capture_hd.py').read().split('# ------------------------------------------------------------------ 1.')[0])
import numpy as np                                                            # noqa: E402
sys.path.insert(0, '/tmp/kitfull'); sys.path.insert(0, '/home/claude/onechan')
import search as S                                                            # noqa: E402
from primordial import univers3d as U2                                        # noqa: E402
from primordial.bases import universe                                         # noqa: E402
from primordial.app.volume import Volume                                      # noqa: E402
E = S.load_e9()
job = [j for j in S.plan() if j['id'] == CODE][0]
s = U2.from_json(dict(job['s'], rate=0.)); s['murs'] = [0, 0, 0]
u = universe(s, n=32)
tot = np.array([700., 0, 0])
body = np.zeros((3, 10, 10, 9)); body[:] = (tot / 900)[:, None, None, None]
rng = np.random.default_rng(int.from_bytes(job['id'].encode(), 'big') % 2 ** 32)
u.A[:] = E.ball(body, u.n, rng); u.G[:] = 0
v = Volume(); v.resize(960, 540); v.grid, v.smooth, v.show_cut = True, True, False; v.show()
v.cam.az, v.cam.el = .55, .42
pump(1.)
OUT = Path(OUTD) / CODE; OUT.mkdir(parents=True, exist_ok=True)
steps, cents = [], []
END = 4000
for t in range(END + 1):
    if t % EVERY == 0:
        v.set_volume(u.rgba(show='especes')); v.update(); pump(.04)
        img = v.grab().toImage(); img.setDevicePixelRatio(1.0)
        img.save(str(OUT / f'{t // EVERY:05d}.jpg'), 'JPG', 92)
        steps.append(t); cents.append(E.circ_com(u.A.sum(0)).tolist())
    if t < END:
        u.step()
(OUT / 'steps.json').write_text(json.dumps(dict(steps=steps, centres=cents)))
print(CODE, 'frames', len(steps), flush=True)
import os; os._exit(0)
