"""The air and the wet soil (air.py) and the first mushroom (champignon.py), 1.22.0.
These tests check that they are built as written (room, conservation, the loop), not that anything is a result."""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from primordial import air, bases as B, champignon as C, pile as PL, univers3d as U   # noqa: E402


def small_world(side=24, **fruit):
    name, s, _ = C.world()
    return dict(s, fructification=dict(C.FRUCTIFICATION, inoculum=3, seuil=8., hauteur=5, chapeau=2, vie=40, **fruit)), side


class Air(unittest.TestCase):
    def test_room_pushes_extra_matter_and_keeps_every_bit(self):
        from primordial.app import vivant
        s = dict(vivant.presets()[0][1], air=dict(sol=.5, ouvre=False), murs=(1, 1, 1), seed=4)
        u = PL.make(s, n=16)
        self.assertIsInstance(u, B.BaseUniverse)
        u.A[:] = 0
        u.A[:, 4, 8, 8] = 1.                                       # 3 in all: far too much in one soil cell
        m0 = u.A.sum()
        air.make_room(u)
        self.assertAlmostEqual(float(u.A.sum()), float(m0), places=9)
        self.assertLess(float(u.A[:, 4, 8, 8].sum()), 3.)
        self.assertGreater(int((u.A.sum(axis=0) > 0).sum()), 1)

    def test_eaten_soil_opens_room(self):
        from primordial.app import vivant
        u = PL.make(dict(vivant.presets()[0][1], air=dict(sol=.5), seed=4), n=12)
        full = air.soil_room(u)[u.soil].mean()
        u.F[u.soil] = 0.
        eaten = air.soil_room(u)[u.soil].mean()
        self.assertAlmostEqual(float(full), air.AIR['place_sol'], places=6)
        self.assertAlmostEqual(float(eaten), air.AIR['place_air'], places=6)

    def test_no_air_no_change(self):
        from primordial.app import vivant
        a, b = U.Universe(dict(vivant.presets()[0][1], seed=3), n=16), PL.make(dict(vivant.presets()[0][1], seed=3), n=16)
        for _ in range(3):
            a.step(), b.step()
        self.assertTrue(np.array_equal(a.A, b.A))


class Mushroom(unittest.TestCase):
    def test_the_whole_loop_and_nothing_lost(self):
        s, side = small_world()
        u = PL.make(s, n=side)
        m0 = u.total()
        seen = dict(built=False, mature=False, spores=False, landed=False, rotted=False)
        for _ in range(260):
            u.step()
            f = C.facts(u)
            seen['built'] |= f['corps_fruitier'] > 0
            seen['mature'] |= f['murs'] > 0
            seen['spores'] |= f['spores_lachees'] > 0
            seen['landed'] |= f['spores_posees'] > 0
            seen['rotted'] |= f['pourris'] > 0
            self.assertLess(abs(u.total() - m0) / m0, 1e-9)
        self.assertTrue(all(seen.values()), seen)
        self.assertTrue(np.isfinite(u.A).all())

    def test_spores_start_a_new_generation(self):
        s, side = small_world()
        u = PL.make(s, n=side)
        for _ in range(200):
            u.step()
            if u.mushroom_log:
                break
        self.assertTrue(u.mushroom_log)
        m = next(m for m in u.mushrooms if m['stage'] == 'mur')
        line = m['spores']
        self.assertEqual(int(u.parent[line]), m['rule'])
        self.assertTrue(np.array_equal(u.P[line], u.P[m['rule']]) and np.array_equal(u.Q[line], u.Q[m['rule']]))
        self.assertEqual(C.generation(u, m['rule']), 1)
        self.assertEqual(C.generation(u, line), 2)
        u.mutation(side=side)                                       # a mutant keeps its parent's generation
        kids = [r for r in range(line + 1, len(u.P)) if int(u.parent[r]) == line]
        for r in kids:
            self.assertEqual(C.generation(u, r), 2)
        for _ in range(40):
            u.step()
        self.assertGreater(C.facts(u)['mycelium_par_generation'].get(2, 0.), 0.)   # spores landed and took cells

    def test_spores_are_blown_from_above_and_scattered(self):
        s, side = small_world()
        u = PL.make(s, n=side)
        u.spore_pos = np.tile([[20., 12., 12.]], (400, 1))
        u.spore_mass = np.full((400, u.C), 1e-3)
        u.spore_rule = np.zeros(400, np.int64)
        start = u.spore_pos.copy()
        C.drift(u)
        moved = u.spore_pos - start[:len(u.spore_pos)]
        self.assertLess(float(moved[:, 0].mean()), 0.)                       # pushed down on average
        self.assertAlmostEqual(float(moved[:, 1].std()), C.FRUCTIFICATION['alea'], delta=.1)   # a normal scatter

    def test_mushroom_world_is_the_same_for_everyone(self):
        n1, s1, side = C.world()
        self.assertEqual((side, s1['seed']), (48, 2026))
        self.assertTrue(s1['fixe'])
        self.assertEqual(s1['regnes'], ['champignon'])
        self.assertIsNone(s1.get('lumiere'))
        s, side = small_world()
        a, b = PL.make(s, n=side), PL.make(s, n=side)
        for _ in range(30):
            a.step(), b.step()
        self.assertTrue(np.array_equal(a.A, b.A) and np.array_equal(a.tissue, b.tissue))

    def test_pictures(self):
        s, side = small_world()
        u = PL.make(s, n=side)
        for _ in range(60):
            u.step()
        for show in ('milieu', 'especes'):
            self.assertEqual(u.rgba(show=show).shape, (side, side, side, 4))


class TheLiveWorld(unittest.TestCase):
    def test_the_mushroom_button(self):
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
            w.run_mushroom()
            pump(3.)
            self.assertEqual(w.n, 48)
            self.assertTrue(w.stepper.settings.get('fructification'))
            self.assertIsNone(w.stepper.settings.get('lumiere'))            # the light box does not change it
            self.assertEqual(w.stepper.show, 'milieu')
            self.assertIsNotNone(w.stepper.facts.get('champignon'))
            w.close()
            pump(.3)


if __name__ == '__main__':
    unittest.main()
