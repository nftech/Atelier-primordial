"""Locating a species (1.22.0): in a world, in a dish, in the 3D view, and for the pipette."""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from primordial import boite as B, chambres as CH, univers3d as U   # noqa: E402


def world(n=20, steps=6):
    from primordial.app import vivant
    u = U.Universe(dict(vivant.presets()[0][1], seed=3), n=n)
    for _ in range(steps):
        u.step()
    return u


def second_rule(u):
    shares = u.shares()
    return int(np.argsort(-shares)[1])


class Locate(unittest.TestCase):
    def test_it_finds_the_densest_cell_of_the_species(self):
        u = world()
        r = second_rule(u)
        f = B.locate(u, [r])
        self.assertIsNotNone(f)
        self.assertEqual(int(u.G[f['point']]), r)
        tot = u.A.sum(axis=0)
        self.assertAlmostEqual(f['matter'], float(tot[(u.G == r) & (tot > B.corps.THR)].sum()), places=9)
        self.assertIsNone(B.locate(u, []))
        self.assertIsNone(B.locate(u, [10 ** 6]))

    def test_the_pipette_takes_the_located_species(self):
        u = world()
        r = second_rule(u)
        names = [f'r{i}' for i in range(len(u.P))]
        f = B.locate(u, [r])
        s = B.take(u, names, rules=[r])
        self.assertIn(f'r{r}', s['noms'])
        self.assertGreater(s['matiere'], 0)
        self.assertLess(float(u.A[(slice(None),) + f['point']].sum()), 1e-12)   # its densest cell was emptied

    def test_pictures_fade_the_rest(self):
        u = world()
        r = second_rule(u)
        flat = B.picture(u)
        focused = B.picture(u, focus=[r])
        self.assertEqual(flat.shape, focused.shape)
        self.assertLess(int(focused.sum()), int(flat.sum()) * 2)
        res = CH.do_rgba(1., 'especes', focus=[r])(u)
        mask = B.locate(u, [r])['mask']
        plain = u.rgba(1., 1.2, 'especes')
        self.assertTrue(np.array_equal(res['rgba'][mask], plain[mask]))
        self.assertTrue((res['rgba'][~mask, 3] <= plain[~mask, 3]).all())
        self.assertEqual(res['trouve']['point'], B.locate(u, [r])['point'])


class Windows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def pump(self, t):
        end = time.time() + t
        while time.time() < end:
            self.app.processEvents()
            time.sleep(.01)

    def test_the_live_world_locates_and_follows(self):
        from primordial.app import vivant
        with tempfile.TemporaryDirectory() as d:
            w = vivant.Live(force_cpu=True, n=24, folder=Path(d) / 'mondes')
            w.show()
            self.pump(1.5)
            p = w.show_params() if hasattr(w, 'show_params') else w.params
            top = w.stepper.facts.get('top') or []
            self.assertTrue(top)
            rule = top[0][0]
            w.locate(rule)
            self.pump(2.)
            w.toggle_pause()                                              # held still: the last frame and its point agree
            self.pump(1.5)
            loc = w.stepper.located
            self.assertIsNotNone(loc)
            self.assertEqual(w.point, list(loc.get('view_point', loc['point'])))
            w.toggle_pause()
            p.refresh()
            self.assertIn(rule, [p.find.itemData(k) for k in range(p.find.count())])
            w.locate(None)
            self.pump(.5)
            self.assertIsNone(w.stepper.focus)
            w.close()
            self.pump(.3)

    def test_a_dish_locates_and_its_pipette_takes_that_species(self):
        from primordial.app import paillasse as PA
        u = world(24, 4)
        r = second_rule(u)
        dish = B.cut_out(u, B.locate(u, [r])['point'])
        with tempfile.TemporaryDirectory() as d:
            bench = PA.Paillasse(Path(d) / 'paillasse')
            bench.show()
            panel = bench.add(dish, 'nu', 'sans')
            self.pump(2.)
            panel.refresh(True)
            self.assertGreater(panel.find.count(), 1)
            panel.find.setCurrentIndex(1)
            panel._find()
            self.pump(1.5)
            panel.refresh(True)
            self.assertEqual(panel.runner.focus, [panel.find.itemData(1)])
            self.assertTrue(panel.found_note.text())
            job = panel.runner.ask_take()
            end = time.time() + 5
            while not job.done and time.time() < end:
                self.pump(.05)
            res = job.result or {}
            if res.get('prelevement'):
                self.assertIn(panel.runner.names[panel.find.itemData(1)], res['prelevement']['noms'])
            bench.close()
            self.pump(.3)


class TheLauncher(unittest.TestCase):
    def test_two_columns_seeds_in_a_small_box_and_the_live_world_button(self):
        from PySide6.QtWidgets import QApplication, QPushButton
        app = QApplication.instance() or QApplication([])
        from primordial import accueil
        w = accueil.Launcher()
        w.show()
        app.processEvents()
        self.assertFalse(w.seed.isVisible())                     # the seeds are no longer a column of their own
        self.assertTrue(w.seeds_b.isVisible())
        box = accueil.SeedBox(w, 77, 3)
        self.assertEqual((box.seed.value(), box.per.value()), (77, 3))
        names = [b.text() for b in w.findChildren(QPushButton)]
        self.assertTrue(any('vivant' in n.lower() or 'live world' in n.lower() for n in names))
        w.close()


if __name__ == '__main__':
    unittest.main()
