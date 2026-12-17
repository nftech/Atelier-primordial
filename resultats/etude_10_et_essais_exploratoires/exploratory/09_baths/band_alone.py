"""Is the red band's pattern made by Moriix, or by the computed box? Same band, same box position, no body.
Box side B (48 = as in the run, or another), edge held at the map, no following. Prints the red pattern every 100 steps."""
import json, pickle, sys
import numpy as np
sys.path.insert(0, '/tmp/kitfull'); sys.path.insert(0, '/home/claude/openspace')
from primordial import univers3d as U
from primordial.bases import universe
import medium_runs as MR
B = int(sys.argv[1]); STEPS = 200
KEY = json.load(open('/tmp/e10open/res/sealed/cle.json'))['cle']
s = U.from_json(dict(KEY['Y263']['reglages'], rate=0.)); s['murs'] = [0, 0, 0]
st = pickle.load(open('/home/claude/openspace/settled_Y263.pkl', 'rb'))
origin = st['origin'] + 24 - B // 2                      # same centre as the real run's box at the branch
f = MR.make_map('Y263', 'band_0'); g = np.arange(B)
x, y, zz = np.meshgrid(g + origin[0], g + origin[1], g + origin[2], indexing='ij'); M = f(x, y, zz)
u = universe(s, n=B); u.A[:] = M; u.G[:] = 0
edge = np.ones((B,) * 3, bool); edge[2:-2, 2:-2, 2:-2] = False
for t in range(STEPS + 1):
    if t % 100 == 0 or t == STEPS:
        R = u.A[0]; print(B, t, 'red max %.3f' % R.max(), flush=True)
    if t < STEPS: u.step(); u.A[:, edge] = M[:, edge]
np.save(f'/tmp/band_alone_{B}.npy', u.A[0].astype(np.float32)); np.save(f'/tmp/band_alone_{B}_origin.npy', origin)
