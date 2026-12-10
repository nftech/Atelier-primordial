"""The flat grid of rooms: same steps as a closed cube for one room, walls that hold, nothing made or lost."""
import tempfile
import unittest
from pathlib import Path

import numpy as np

from primordial import etats, gravite, grille as GR, pile as PL, univers3d as U


def room(seed=3, **extra):
    s = U.draw(np.random.default_rng(seed))
    s.update(R=4., rate=0.)
    s.update(extra)
    return s


def grid(kind='fermee', rows=2, cols=2, n=16, seed=5, **world):
    s = GR.new_settings([room(seed=10 + r) for r in range(rows * cols)], (rows, cols), kind, seed=seed)
    s.update(world)
    return PL.make(s, n=n)


class Grid(unittest.TestCase):
    def test_one_room_is_a_closed_cube(self):
        r = room(seed=4)
        g = PL.make(GR.new_settings([r], (1, 1), seed=9), n=16)
        c = U.Universe(dict(r, murs=(1, 1, 1)), n=16)
        np.testing.assert_array_equal(g.A, c.A)
        g.rng, c.rng = np.random.default_rng(1), np.random.default_rng(1)
        for _ in range(5):
            g.step()
            c.step()
        np.testing.assert_allclose(g.A, c.A, rtol=0, atol=1e-12)
        np.testing.assert_array_equal(g.G, c.G)

    def test_shape_rooms_and_a_closed_wall_holds_each_room(self):
        g = grid('fermee')
        self.assertEqual(g.A.shape[1:], (16, 32, 32))
        self.assertTrue(PL.is_pile(g.settings) and GR.is_grid(g.settings))
        before = g.masses()
        for _ in range(15):
            g.step()
        np.testing.assert_allclose(g.masses(), before, rtol=1e-12)      # no exchanges: each room keeps its matter
        self.assertEqual(g.room_at((0, 20, 3)), 2)

    def test_food_crosses_a_permeable_wall_and_matter_an_open_one(self):
        g = grid('permeable', echanges=None)
        for u in g.us:
            u.ex = dict(U.EXCHANGES, manger=0., defaire=0., thermo=0., refroidir=0.)
        g.F[:] = 0
        g.F[8, 8, 8] = 1.                                                # food in room 0 only
        m = g.masses()
        for _ in range(60):
            g.step()
        self.assertGreater(float(g.F[:, 16:, :].sum() + g.F[:, :, 16:].sum()), 0)
        np.testing.assert_allclose(g.masses(), m, rtol=1e-12)          # matter does not cross
        h = grid('ouverte')
        h.empty({0})
        h.A[:, 6:10, 12:16, 12:16] = .6 / h.C                           # a block against room 0's corner walls
        for _ in range(30):
            h.step()
        self.assertGreater(sum(h.masses()[1:]), 0)                      # matter crossed into the next rooms

    def test_nothing_made_or_lost_with_every_force_and_a_reprise(self):
        g = grid('ouverte', gravite=dict(force=.05), ebullition=dict(seuil=.002), moteur=dict(vitesse=3.),
                 lumiere=dict(fenetres=[dict(axe=0, cote=1, taille='grand')]))
        self.assertEqual(gravite.down_axis(g), 0)
        m0 = g.total()
        for _ in range(20):
            g.step()
            self.assertAlmostEqual((g.total() - g.light_in + g.heat_out) / m0, 1., places=11)
        self.assertGreater(int(g.S.sum()), 0)                            # the paddle stands in the middle
        with tempfile.TemporaryDirectory() as d:
            etats.save(g, Path(d) / 'e.npz')
            h, meta = etats.restore(Path(d) / 'e.npz')
            self.assertIsInstance(h, GR.Grille)
            for _ in range(3):
                g.step()
                h.step()
            np.testing.assert_array_equal(g.A, h.A)
            np.testing.assert_array_equal(g.G, h.G)

    def test_skipping_empty_rooms_changes_nothing(self):
        a, b = grid('fermee', seed=7), grid('fermee', seed=7)
        for x in (a, b):
            x.empty({0, 3})
        b.skip_empty = False
        for _ in range(6):
            a.step()
            b.step()
        np.testing.assert_array_equal(a.A, b.A)
        np.testing.assert_array_equal(a.G, b.G)

    def test_mutation_planting_and_crispr_stay_in_their_room(self):
        g = grid('fermee', crispr=dict())
        rows = len(g.P)
        g.mutation(3)
        self.assertTrue((g.row_room[rows:] == 3).all())
        new, added = g.plant(g.P[0], g.Q[0], (8, 24, 24), side=6)
        self.assertEqual(int(g.row_room[new]), 3)
        self.assertGreater(added, 0)
        self.assertTrue((g.G[:, 16:, 16:] == new).any())
        for _ in range(3):
            g.step()
        with self.assertRaises(ValueError):
            GR.new_settings([room()] * 3, (2, 2))


class Window(unittest.TestCase):
    def test_the_grid_starts_from_the_live_window_and_lies_flat(self):
        import time
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        from primordial.app import vivant

        def pump(t):
            end = time.time() + t
            while time.time() < end:
                app.processEvents()
                time.sleep(.01)
        with tempfile.TemporaryDirectory() as d:
            w = vivant.Live(force_cpu=True, n=32, folder=Path(d) / 'mondes')
            w.show()
            pump(.4)
            p = w.params
            p.pile_height.setCurrentIndex(len(vivant.PILE_HEIGHTS))
            p._pile_rows()
            self.assertEqual(p.pile_k(), 16)
            p.pile_size.setCurrentIndex(vivant.PILE_SIZES.index(16))
            p.grid_each.setChecked(True)
            p.grid_seeded.setValue(4)
            p.barrier.setCurrentIndex(GR.KINDS.index('permeable') if False else 1)
            p._start_pile()
            pump(3.)
            s = w.stepper.settings
            self.assertTrue(GR.is_grid(s))
            self.assertEqual(len(s['ensemencees']), 4)
            self.assertEqual(tuple(w.world_shape()), (16, 64, 64))
            self.assertFalse(vivant.standing(s))
            self.assertGreater(w.stepper.facts.get('tick', 0), 0)
            self.assertLess(w.stepper.facts.get('drift', 0), 1e-9)
            p.refresh()
            self.assertEqual(p.room_pick.count(), 16)
            self.assertIn('rangée 4, colonne 4', p.room_pick.itemText(15))
            p.gravity_on.setChecked(True)
            pump(1.)
            self.assertEqual(w.stepper.settings['gravite']['force'], p.gravity_force.value())
            w.close()
            pump(.3)


if __name__ == '__main__':
    unittest.main()
