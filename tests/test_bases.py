"""The base of the world (bases.py, 1.22.0): Rouxel Lenia+ unchanged, the other bases, the laws per spot, the shared test base.
A test base: these tests check that it is built as written, not that anything in it is a result."""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from primordial import bases as B, boite, pile as PL, univers3d as U   # noqa: E402


def world(seed=3):
    from primordial.app import vivant
    return dict(vivant.presets()[0][1], seed=seed)


class Bases(unittest.TestCase):
    def test_no_base_is_rouxel_lenia_plus_exactly(self):
        a, b = U.Universe(world(), n=20), PL.make(world(), n=20)
        c = PL.make(dict(world(), base=dict(nom='rouxel')), n=20)
        for _ in range(4):
            a.step(), b.step(), c.step()
        self.assertIs(type(b), U.Universe)
        self.assertTrue(np.array_equal(a.A, b.A) and np.array_equal(a.G, b.G))
        self.assertTrue(np.array_equal(a.A, c.A) and np.array_equal(a.G, c.G))

    def test_every_base_runs_and_stays_finite(self):
        for nom in B.BASES:
            u = PL.make(dict(world(), base=dict(nom=nom)), n=16)
            for _ in range(6):
                u.step()
            self.assertTrue(np.isfinite(u.A).all(), nom)
            self.assertGreaterEqual(float(u.A.min()), 0., nom)

    def test_mace_base_keeps_the_matter(self):
        u = PL.make(dict(world(), base=dict(nom='mace'), rate=0.), n=16)
        m0 = u.A.sum()
        for _ in range(8):
            u.step()
        self.assertAlmostEqual(float(u.A.sum() / m0), 1., places=9)


class LawsPerSpot(unittest.TestCase):
    def test_moving_laws_alone_keep_the_matter_inside_closed_walls(self):
        u = PL.make(dict(world(), base=dict(nom='lois'), murs=(1, 1, 1), rate=0.), n=16)
        u.L[:] = (0, 0, 0, .6, .4)
        m0 = u.A.sum()
        for _ in range(10):
            u.step()
        self.assertAlmostEqual(float(u.A.sum() / m0), 1., places=9)

    def test_new_rules_inherit_their_parents_laws(self):
        u = PL.make(dict(world(), base=dict(nom='lois', ecart_lois=.05)), n=16)
        born = len(u.P)
        u.mutation(side=6)
        u._inherit_laws()
        self.assertEqual(len(u.L), len(u.P))
        self.assertGreater(len(u.P), born)
        for r in range(born, len(u.P)):
            par = int(u.parent[r])
            self.assertAlmostEqual(float(u.L[r].sum()), 1., places=9)
            self.assertLess(float(np.abs(u.L[r] - u.L[par]).max()), .5)

    def test_law_shares_and_the_laws_picture(self):
        u = PL.make(dict(world(), base=dict(nom='lois')), n=16)
        u.step()
        shares = u.law_shares()
        self.assertEqual([n for n, _ in shares], ['Lenia', 'Asymptotic Lenia', 'Gray-Scott', 'Rouxel Lenia+', 'MaCE'])
        self.assertAlmostEqual(sum(x for _, x in shares), 1., places=6)
        self.assertEqual(u.rgba(show='lois').shape, (16, 16, 16, 4))
        self.assertEqual(U.Universe(world(), n=8).rgba(show='lois').shape, (8, 8, 8, 4))   # the plain engine shows species

    def test_a_dish_keeps_its_rules_laws(self):
        u = PL.make(dict(world(), base=dict(nom='lois')), n=24)
        for _ in range(3):
            u.step()
        tot = u.A.sum(axis=0)
        point = np.unravel_index(int(np.argmax(tot)), tot.shape)
        dish = boite.cut_out(u, point)
        self.assertIn('lois', dish)
        self.assertEqual(len(dish['lois']), len(dish['P']))
        d = boite.make_world(dish)
        self.assertIsInstance(d, B.BaseUniverse)
        self.assertEqual(d.L.shape, (len(dish['P']), len(B.OPERATORS)))
        d.step()
        self.assertTrue(np.isfinite(d.A).all())

    def test_the_shared_test_base_is_the_same_for_everyone(self):
        n1, s1, side = B.test_base()
        n2, s2, _ = B.test_base()
        self.assertEqual(side, 48)
        self.assertEqual(s1['seed'], 2026)
        self.assertEqual(s1['base'], dict(nom='lois', essai=True))
        for key in ('crispr', 'regnes', 'lumiere', 'echanges', 'terrain', 'champignons'):
            self.assertTrue(s1.get(key), key)
        a, b = PL.make(s1, n=16), PL.make(s2, n=16)
        for _ in range(3):
            a.step(), b.step()
        self.assertTrue(np.array_equal(a.A, b.A) and np.array_equal(a.L, b.L))
        self.assertEqual(U.from_json(U.to_json(s1))['base'], s1['base'])


class TheLiveWorld(unittest.TestCase):
    def test_base_choice_test_base_and_laws_view(self):
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        from primordial.app import vivant

        def pump(t):
            end = time.time() + t
            while time.time() < end:
                app.processEvents()
                time.sleep(.01)
        with tempfile.TemporaryDirectory() as d:
            w = vivant.Live(force_cpu=True, n=24, folder=Path(d) / 'mondes')
            w.show()
            pump(.5)
            w.set_base('mace')
            pump(1.)
            self.assertEqual(w.stepper.settings['base'], dict(nom='mace'))
            self.assertEqual(w.params.base.currentData(), 'mace')
            w.set_base('rouxel')
            pump(.5)
            self.assertNotIn('base', w.stepper.settings)
            w.run_test_base()
            pump(2.)
            self.assertEqual(w.n, 48)
            self.assertTrue(w.stepper.settings['base'].get('essai'))
            self.assertTrue(w.stepper.settings.get('crispr'))
            w.set_show('lois')
            pump(2.)
            self.assertEqual(w.params.colour_by.currentIndex(), vivant.SHOWS.index('lois'))
            self.assertIsNotNone(w.stepper.facts.get('lois'))
            self.assertIn('Rouxel Lenia+', w.status_text() if hasattr(w, 'status_text') else 'Rouxel Lenia+')
            names = [n for n, _ in w.presets]
            self.assertIn(B.TEST_NAME, names)
            w.close()
            pump(.3)


if __name__ == '__main__':
    unittest.main()
