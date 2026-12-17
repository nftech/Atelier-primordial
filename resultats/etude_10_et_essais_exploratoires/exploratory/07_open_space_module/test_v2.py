"""Checks for open_space.py version 2 (short runs from Thalia's settled state)."""
import json, pickle, sys, time
import numpy as np
sys.path.insert(0, '/tmp/kitfull'); sys.path.insert(0, '/home/claude/openspace')
from primordial import univers3d as U
from primordial.bases import universe
import open_space as V2, open_space_v1 as V1

KEY = json.load(open('/tmp/e10open/res/sealed/cle.json'))['cle']
code = sys.argv[1] if len(sys.argv) > 1 else 'Y015'
s = U.from_json(dict(KEY[code]['reglages'], rate=0.)); s['murs'] = [0, 0, 0]
st = pickle.load(open(f'/home/claude/openspace/settled_{code}.pkl', 'rb'))
N = 60


def fresh(cls, **kw):
    u = universe(s, n=48)
    o = cls.OpenSpace(u, **kw) if cls is V1 else cls.OpenSpace(u, R=s['R'], **kw)
    o.R = float(s['R']); o.restore(st); return o


# 1. same numbers as version 1 with an empty medium
a, b = fresh(V1), fresh(V2)
for _ in range(N): a.step(); b.step()
print('1. v2 == v1 (empty medium):', np.array_equal(a.u.A, b.u.A), np.array_equal(a.origin, b.origin), np.allclose(a.left, b.left, atol=1e-12))

# 2. a map: matter is accounted for (box + exchanged = constant)
band = lambda x, y, z: np.stack([0 * x, 0 * x, 0.02 * ((x % 30) < 10)]).astype(float)
c = fresh(V2, medium=band)
c.u.A[2] = np.maximum(c.u.A[2], c.field()[2])     # put the band in the box too
c._reset(c.edge); c.left[:] = 0
m0 = c.box_matter().copy()
for _ in range(N): c.step()
print('2. map: box + exchanged - start =', (c.box_matter() + c.left - m0).round(10), 'origin', c.origin)

# 3. growth: the box widens to 64 mid-run, matter still accounted for, body still followed
d = fresh(V2, make=lambda n: universe(s, n=n), grow_below=1e9, grow_by=16, max_side=64)
m0 = d.box_matter() + d.left
t0 = time.time()
for _ in range(N): d.step()
print('3. grow:', d.grown, 'side', d.B, 'box + exchanged - start =', (d.box_matter() + d.left - m0).round(10),
      'pos v2-48', b.position().round(2), 'pos grown', d.position().round(2), f'{time.time() - t0:.0f}s')
