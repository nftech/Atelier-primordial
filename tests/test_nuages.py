"""Clouds (nuages.py): the cloud holds exactly the matter asked, the same seed gives the same cloud, a run keeps its
matter and can go on from its save point, and the window's tab starts and stops one."""
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np
from PySide6.QtWidgets import QApplication

from primordial import nuages as N

app = QApplication.instance() or QApplication([])


class Cloud(unittest.TestCase):
    def test_matter_and_seed(self):
        A = N.cloud(24, 3, .05, 4., 3, emptied=(1,))
        self.assertAlmostEqual(float(A.sum()) / 24 ** 3, .05, places=12)
        self.assertEqual(float(A[1].sum()), 0.)
        self.assertTrue((A >= 0).all())
        self.assertTrue(np.array_equal(A, N.cloud(24, 3, .05, 4., 3, emptied=(1,))))
        self.assertFalse(np.array_equal(A, N.cloud(24, 3, .05, 4., 4, emptied=(1,))))
        G = N.patches(24, 4, 4., 3)
        self.assertEqual(set(np.unique(G)), {0, 1, 2, 3})

    def test_estimate_grows_with_the_cube(self):
        b1, s1 = N.estimate(128)
        b2, s2 = N.estimate(256)
        self.assertAlmostEqual(b2 / b1, 8.)
        self.assertGreater(s2, 8 * s1)

    def test_run_keeps_matter_and_resumes(self):
        with tempfile.TemporaryDirectory() as d:
            r = N.Run(d, 24, 'Y015', .05, 4., 1, steps=6, every=3)
            r.go()
            self.assertEqual(r.t, 6)
            self.assertLess(abs(r.last['matiere'] - r.m0) / r.m0, 1e-9)
            files = sorted(p.name for p in (r.folder / 'vues').iterdir())
            self.assertEqual(files, ['pas_000000.png', 'pas_000003.png', 'pas_000006.png'])
            again = N.Run(d, 24, 'Y015', .05, 4., 1, steps=8, every=4, resume=r.folder / 'reprise_000006.npz')
            self.assertEqual(again.t, 6)
            again.go()
            self.assertEqual(again.t, 8)
            straight = N.Run(d, 24, 'Y015', .05, 4., 1, steps=8, every=4)
            straight.go()
            self.assertTrue(np.array_equal(again.u.A, straight.u.A))      # going on from a save point changes nothing


class Tab(unittest.TestCase):
    def test_tab_starts_and_stops(self):
        from primordial.app.onglet_nuages import Clouds

        class Main:
            def __init__(self, d):
                self.d = Path(d)

            def data_folder(self):
                return self.d

            def with_workers(self, t):
                pass
        with tempfile.TemporaryDirectory() as d:
            w = Clouds(Main(d))
            w.side.setValue(32)
            w.steps.setValue(10)
            w.every.setValue(5)
            self.assertIn('32', w.guess.text())
            w.toggle()
            end = time.time() + 60
            while time.time() < end and w.stepper.isRunning():
                app.processEvents()
                w.tick()
                time.sleep(.05)
            w.tick()
            self.assertIsNone(w.stepper.error)
            self.assertEqual(w.stepper.run_.t, 10)
            self.assertEqual(len(list((Path(d) / 'nuages').glob('nuage_32_1_*/vues/*.png'))), 3)


if __name__ == '__main__':
    unittest.main()
