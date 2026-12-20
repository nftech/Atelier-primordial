"""1.25.12: the body measures without scipy give what they give with it (scipy is optional in the Atelier)."""
import glob
import importlib
import subprocess
import sys
import unittest
from pathlib import Path

import numpy as np

from primordial.ndimage_lite import Lite

KIT = Path(__file__).resolve().parent.parent
try:
    from scipy import ndimage as S
except ImportError:
    S = None


@unittest.skipIf(S is None, 'scipy is not here to compare with')
class SameAsScipy(unittest.TestCase):
    def test_each_tool(self):
        rng = np.random.default_rng(4)
        for trial in range(6):
            m = rng.random((14, 11, 9)) > .55
            a, na = Lite.label(m)
            b, nb = S.label(m)
            self.assertEqual(na, nb)
            self.assertTrue(np.array_equal(a, b))
            self.assertEqual(Lite.find_objects(a), S.find_objects(b))
            self.assertTrue(np.array_equal(Lite.binary_fill_holes(m), S.binary_fill_holes(m)))
            p = np.pad(m, 1)
            self.assertTrue(np.array_equal(Lite.distance_transform_cdt(p), S.distance_transform_cdt(p, metric='taxicab')))
            g = rng.random((14, 11, 9)) > .3
            self.assertTrue(np.array_equal(Lite.binary_dilation(m, iterations=3, mask=g), S.binary_dilation(m, iterations=3, mask=g)))
            f = rng.random((12, 12, 12))
            self.assertTrue(np.allclose(Lite.gaussian_filter(f, .6, mode='wrap'), S.gaussian_filter(f, .6, mode='wrap')))
        shell = np.zeros((9, 9, 9), bool)
        shell[2:7, 2:7, 2:7] = True
        shell[3:6, 3:6, 3:6] = False
        self.assertEqual(int(Lite.binary_fill_holes(shell).sum()), 125)


class WithoutScipy(unittest.TestCase):
    def test_the_measures_run_and_agree_without_scipy(self):
        """organites.inside in a process where scipy cannot be imported: it runs, and finds what it finds with scipy."""
        code = '''
import sys, json
sys.modules['scipy'] = None
sys.path.insert(0, %r)
import numpy as np
from primordial import organites as O
from primordial import ndimage_lite
assert not ndimage_lite.HAS_SCIPY
rng = np.random.default_rng(7)
g = np.indices((24, 24, 24)).astype(float)
r = np.sqrt(((g - 11.5) ** 2).sum(0))
A = np.zeros((3, 24, 24, 24))
A[0][(r >= 5) & (r < 7)] = 1.
A[1][r < 5] = 1.
A[2][np.sqrt(((g - np.array([11.5, 11.5, 13.])[:, None, None, None]) ** 2).sum(0)) < 1.6] = 3.
print(json.dumps([{k: v for k, v in b.items() if k != 'label'} for b in O.inside(A.sum(0), A)[1]]))
from primordial import machine
assert machine.core_choices(8) == [1]
assert machine.time_step(16, 4, steps=1) > 0
from primordial.app.modeles import body_at
f = np.zeros((20, 20)); f[3:6, 3:6] = 5.; f[14:17, 12:15] = 9.
assert body_at(f, (1, 1)) is not None
''' % str(KIT)
        out = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, timeout=120)
        self.assertEqual(out.returncode, 0, out.stderr[-800:])
        import json
        lite = json.loads(out.stdout.strip().splitlines()[-1])
        self.assertEqual(len(lite), 1)
        self.assertTrue(lite[0]['membrane'])
        self.assertGreaterEqual(lite[0]['organelles'], 1)
        if S is not None:
            from primordial import organites as O
            g = np.indices((24, 24, 24)).astype(float)
            r = np.sqrt(((g - 11.5) ** 2).sum(0))
            A = np.zeros((3, 24, 24, 24))
            A[0][(r >= 5) & (r < 7)] = 1.
            A[1][r < 5] = 1.
            A[2][np.sqrt(((g - np.array([11.5, 11.5, 13.])[:, None, None, None]) ** 2).sum(0)) < 1.6] = 3.
            ref = [{k: v for k, v in b.items() if k != 'label'} for b in O.inside(A.sum(0), A)[1]]
            self.assertEqual(lite, ref)


if __name__ == '__main__':
    unittest.main()
