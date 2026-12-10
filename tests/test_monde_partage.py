"""The shared world (modeles/monde_partage.py): what defines each meeting rule, checked (1.22.0).
These check the rules as written, in 1D, 2D and 3D; they say nothing about which rule is right."""
import sys
import unittest
from pathlib import Path

import numpy as np

FOLDER = Path(__file__).resolve().parent.parent / 'modeles'
sys.path.insert(0, str(FOLDER))

import compare as C            # noqa: E402
import metaordial as MO        # noqa: E402
import monde_partage as W      # noqa: E402

SHAPES = ((96,), (32, 32), (12, 12, 12))


class Start(unittest.TestCase):
    def test_pieces_add_up_to_the_first_world_and_are_dealt_in_turn(self):
        for shape in SHAPES:
            start = C.first_world(shape, 3)
            for densite in (1, 2, 3):
                parts = W.pieces(start, 3, densite)
                self.assertTrue(np.array_equal(sum(parts), start))
                self.assertTrue(all(((a > 0) & (b > 0)).sum() == 0 for i, a in enumerate(parts) for b in parts[i + 1:]))
            self.assertTrue(np.array_equal(W.pieces(start, 3, 1)[0], start))     # densite 1: all to the first


class Rules(unittest.TestCase):
    def test_blind_populations_are_each_their_model_alone(self):
        for shape in SHAPES:
            start = C.first_world(shape, 2)
            w = W.World(start, ['lenia', 'flow', 'rouxel', 'mace'], rule='aveugles', densite=2)
            alone = [MO.Metaordial(part, **dict(MO.ONLY, **W.POPULATIONS[k]))
                     for part, k in zip(W.pieces(start, 4, 2), w.kinds)]
            for _ in range(15):
                w.step()
                for m in alone:
                    m.step()
            for p, m in zip(w.pops, alone):
                self.assertTrue(np.array_equal(p.a, m.a))

    def test_seeing_all_with_one_population_is_its_model_and_with_more_it_changes(self):
        start = C.first_world((32, 32), 4)
        one, alone = W.World(start, ['flow'], rule='voient_tout', densite=2), MO.Metaordial(start, **dict(MO.ONLY, flow=1))
        for _ in range(15):
            one.step()
            alone.step()
        self.assertTrue(np.array_equal(one.pops[0].a, alone.a))
        blind, see = (W.World(start, ['flow', 'mace'], rule=r, densite=2) for r in ('aveugles', 'voient_tout'))
        for _ in range(15):
            blind.step()
            see.step()
        self.assertFalse(np.array_equal(blind.total(), see.total()))

    def test_room_moves_matter_without_making_or_losing_any(self):
        for shape in SHAPES:
            start = C.first_world(shape, 5) * 3.                                  # crowded: the room has work to do
            w = W.World(start, ['flow', 'rouxel', 'mace'], rule='place', densite=2, place=1.)
            m0 = float(w.total().sum())
            over0 = float(np.clip(w.total() - 1, 0, None).sum())
            for _ in range(10):
                w.step()
            self.assertAlmostEqual(float(w.total().sum()) / m0, 1., places=10)
            self.assertLess(float(np.clip(w.total() - 1, 0, None).sum()), over0)
            self.assertGreaterEqual(min(float(f.min()) for f in w.fields()), 0.)

    def test_room_never_reached_is_the_blind_rule(self):
        start = C.first_world((32, 32), 6)
        a = W.World(start, ['lenia', 'mace'], rule='place', densite=2, place=1e9)
        b = W.World(start, ['lenia', 'mace'], rule='aveugles', densite=2)
        for _ in range(15):
            a.step()
            b.step()
        self.assertTrue(np.array_equal(a.total(), b.total()))


class Measures(unittest.TestCase):
    def test_mixing_shares_picture_and_the_comparison(self):
        start = C.first_world((32, 32), 1)
        w = W.World(start, ['lenia', 'flow', 'mace'], rule='voient_tout', densite=3)
        for _ in range(10):
            w.step()
        self.assertAlmostEqual(float(w.shares().sum()), 1., places=12)
        self.assertTrue(1. <= w.mixing() <= 3. + 1e-9)
        self.assertEqual(w.picture().shape, (32, 32, 3))
        rows = W.compare_rules(['flow', 'mace'], shape=(24, 24), steps=20, densites=(2,), every=10)
        self.assertEqual({r['regle'] for r in rows}, set(W.RULES))
        self.assertTrue(all(r['fini'] for r in rows))


class TheWindow(unittest.TestCase):
    def test_the_shared_world_tab(self):
        import os
        import time
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        from primordial.app import modeles as M
        w = M.Models()
        w.show()
        w.right.setCurrentWidget(w.shared)
        end = time.time() + 1.5
        while time.time() < end:
            app.processEvents()
            time.sleep(.01)
        self.assertGreater(w.shared.world.tick, 0)
        self.assertIn('Rouxel Lenia+', w.shared.facts.text())
        w.shared.rule.setCurrentIndex(w.shared.rule.findData('place'))
        w.shared.restart()
        self.assertEqual(w.shared.world.rule, 'place')
        w.shared.density.setValue(2)
        self.assertEqual(w.shared.world.tick, 0)
        w.close()


if __name__ == '__main__':
    unittest.main()
