"""Robustness presets (robustesse.py, onglet_robustesse.py): the zoom and the centre are the lab's, the three settings
keep their matter and stay in step in physical time, the verdicts follow the rule, and the tab runs a test."""
import json
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np
from PySide6.QtWidgets import QApplication

from primordial import films as F
from primordial import robustesse as R

app = QApplication.instance() or QApplication([])


class Engine(unittest.TestCase):
    def test_zoom_is_the_labs(self):
        a = np.random.default_rng(3).random((16, 16, 16))
        z = R.zoom15(a)
        self.assertEqual(z.shape, (24, 24, 24))
        self.assertAlmostEqual(float(z.mean()), float(a.mean()), places=10)
        try:
            from scipy.ndimage import zoom
        except ImportError:
            return
        self.assertLess(float(np.abs(zoom(a, 1.5, order=1, mode='grid-wrap', grid_mode=True) - z).max()), 1e-12)

    def test_circular_centre_wraps(self):
        w = np.zeros((16, 16, 16))
        w[15, 0, 8] = w[0, 0, 8] = 1.
        c = R.circ_com(w)
        self.assertAlmostEqual(abs((c[0] + 16) % 16 - 15.5), 0., places=6)

    def test_verdicts(self):
        r = lambda v: dict(voyage=v)
        self.assertEqual(R.verdict(dict(ref=r(True), half=r(True), fine=r(True))), 'holds')
        self.assertEqual(R.verdict(dict(ref=r(True), half=r(False), fine=r(True))), 'space')
        self.assertEqual(R.verdict(dict(ref=r(True), half=r(True), fine=r(False))), 'time')
        self.assertEqual(R.verdict(dict(ref=r(True), half=r(False), fine=r(False))), 'artefact')
        self.assertEqual(R.verdict(dict(ref=r(False), half=r(True), fine=r(True))), 'still')

    def test_three_settings_in_step_and_saved(self):
        with tempfile.TemporaryDirectory() as d:
            t = R.Test(F.source_code('Y015'), d)
            self.assertEqual({m: s.n for m, s in t.settings.items()}, dict(ref=32, half=32, fine=48))
            self.assertAlmostEqual(t.settings['half'].u.dt, t.settings['ref'].u.dt / 2)
            self.assertAlmostEqual(t.settings['fine'].R, t.settings['ref'].R * 1.5)
            for _ in range(4):
                t.tick(5.)
            self.assertEqual({m: s.t for m, s in t.settings.items()}, dict(ref=20, half=40, fine=45))   # the same physical time
            for s in t.settings.values():
                self.assertLess(abs(s.u.A.sum() / s.A0 - 1), 1e-9)
            folder = t.save()
            r = json.loads((folder / 'resultat.json').read_text(encoding='utf-8'))
            self.assertEqual(set(r['reglages']), {'ref', 'half', 'fine'})
            self.assertIn('verdict', r)
            self.assertTrue((folder / 'chemin_fine.csv').exists())


class Tab(unittest.TestCase):
    def test_the_tab_runs_a_test(self):
        from primordial.app.onglet_robustesse import Robustness

        class Main:
            def __init__(self, d):
                self.d = Path(d)

            def data_folder(self):
                return self.d

            def with_workers(self, t):
                pass

            def folder_of(self, p):
                pass
        with tempfile.TemporaryDirectory() as d:
            w = Robustness(Main(d))
            w.test(F.source_code('Y015'))
            end = time.time() + 60
            while time.time() < end and not (w.runner and w.runner.test and w.runner.test.settings['ref'].t >= 10):
                app.processEvents()
                time.sleep(.05)
            self.assertEqual(len(w.running()), 1)
            self.assertIsNotNone(w.running()[0][-1]['progress'])
            w.stop_all()
            app.processEvents()
            w.tick()
            self.assertIsNone(w.runner)


if __name__ == '__main__':
    unittest.main()
