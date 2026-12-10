"""Gravity, boiling, the paddle motor and the known-answer checks: what they do, and nothing made or lost."""
import tempfile
import unittest
from pathlib import Path

import numpy as np

from primordial import boite, etats, gravite, moteur, pile as PL, temoins, univers3d as U


def base(seed=3, **extra):
    s = U.draw(np.random.default_rng(seed))
    s.update(R=4., rate=0.)
    s.update(extra)
    return s


def height(u, ax=0):
    m = u.A.sum(axis=0)
    idx = np.arange(m.shape[ax]).reshape([-1 if a == ax else 1 for a in range(3)])
    return float((m * idx).sum() / m.sum())


class Gravity(unittest.TestCase):
    def test_off_changes_nothing_and_on_pulls_down_onto_a_floor(self):
        a, b = U.Universe(base(), n=16), U.Universe(base(gravite=None, ebullition=None, moteur=None), n=16)
        for _ in range(3):
            a.step(); b.step()
        np.testing.assert_array_equal(a.A, b.A)
        u = U.Universe(base(gravite=dict(force=.1)), n=16)
        self.assertEqual(u.closed[0], 1)                          # a floor and a ceiling
        m0, h0 = u.total(), height(u)
        for _ in range(40):
            u.step()
        self.assertLess(height(u), h0 - 1)
        self.assertAlmostEqual(u.total() / m0, 1., places=12)

    def test_weights_by_rule_and_in_a_stack_down_is_the_bottom_room(self):
        w = gravite.weights(np.random.default_rng(1).random((50, 9)), np.random.default_rng(2).random((50, 9)))
        self.assertTrue((w >= .25 - 1e-12).all() and (w <= 1.75 + 1e-12).all())
        self.assertGreater(w.std(), .05)
        s = PL.new_settings([base(), base()], barrier='ouverte')
        s['gravite'] = dict(force=.1)
        u = PL.make(s, n=12)
        m0, h0 = u.total(), height(u, 2)
        for _ in range(30):
            u.step()
        self.assertLess(height(u, 2), h0 - .5)
        self.assertAlmostEqual(u.total() / m0, 1., places=12)


class Boiling(unittest.TestCase):
    def test_hot_matter_boils_off_rises_and_comes_back_as_food(self):
        u = U.Universe(base(ebullition=dict(seuil=.02), murs=(1, 0, 0)), n=16)
        u.A[:] = 0
        u.A[:, :3] = .3 / u.C
        u.H[:3] = .08
        m0, a0 = u.total(), float(u.A.sum())
        for _ in range(40):
            u.step()
            self.assertAlmostEqual(u.total() / m0, 1., places=12)
        self.assertGreater(gravite.vapour_total(u), 0)
        self.assertLess(float(u.A.sum()), a0)                      # some matter boiled off
        self.assertGreater(float(u.vap[4:].sum()), 0)              # and rose above where it was
        self.assertEqual(float(u.vap.min()) >= 0, True)
        cold = U.Universe(base(ebullition=dict(seuil=.02)), n=16)  # no heat: nothing boils
        cold.H[:] = 0
        cold.step()
        self.assertEqual(gravite.vapour_total(cold), 0.)


class LostHeat(unittest.TestCase):
    def test_lost_heat_leaves_the_world_and_is_counted(self):
        ex = dict(U.EXCHANGES)
        a = U.Universe(base(echanges=dict(ex)), n=16)
        b = U.Universe(base(echanges=dict(ex, perte=0.)), n=16)
        c = U.Universe(base(echanges=dict(ex, perte=.05)), n=16)
        for u in (a, b, c):
            u.H[:] = .01
        m0 = c.total()
        for _ in range(20):
            for u in (a, b, c):
                u.step()
        np.testing.assert_array_equal(a.A, b.A)                    # 0: nothing changes
        self.assertLess(float(c.H.sum()), float(a.H.sum()))
        self.assertGreater(c.heat_out, 0)
        self.assertAlmostEqual((c.total() + c.heat_out) / m0, 1., places=12)
        s = PL.new_settings([base(echanges=dict(ex, perte=.05)), base(echanges=dict(ex, perte=.05))], barrier='permeable')
        p = PL.make(s, n=12)
        p.H[:] = .01
        m0 = p.total()
        for _ in range(10):
            p.step()
        self.assertGreater(p.heat_out, 0)
        self.assertAlmostEqual((p.total() - p.light_in + p.heat_out) / m0, 1., places=12)


class Motor(unittest.TestCase):
    def test_the_paddle_turns_stops_reverses_and_goes_away(self):
        u = U.Universe(base(moteur=dict(vitesse=3.)), n=20)
        m0 = u.total()
        for _ in range(10):
            u.step()
        self.assertAlmostEqual(u.motor_angle, 30.)
        self.assertGreater(int(u.S.sum()), 50)                     # a solid blade
        self.assertEqual(float(u.A[:, u.S].sum()) >= 0, True)
        first = u.S.copy()
        u.retune(dict(u.settings, moteur=dict(vitesse=3., marche=False)))
        for _ in range(5):
            u.step()
        self.assertAlmostEqual(u.motor_angle, 30.)                 # off: it stays where it stopped
        u.retune(dict(u.settings, moteur=dict(vitesse=3., sens=-1)))
        for _ in range(4):
            u.step()
        self.assertAlmostEqual(u.motor_angle, 18.)
        self.assertFalse(np.array_equal(u.S, first))
        self.assertAlmostEqual(u.total() / m0, 1., places=12)
        u.retune(dict(u.settings, moteur=None))
        u.step()
        self.assertEqual(int(u.S.sum()), 0)                        # the rock as it was: none

    def test_the_matter_near_the_blade_is_carried_and_a_reprise_keeps_everything(self):
        u = U.Universe(base(moteur=dict(vitesse=4.), gravite=dict(force=.05), ebullition=dict(seuil=.002)), n=20)
        for _ in range(6):
            u.step()
        m = moteur.settings_of(u)
        _, near, r, a = moteur.blade(u.G.shape, u.motor_angle, m)
        d = u.last_moves
        far = np.linalg.norm(r[near], axis=1).argmax()
        self.assertGreater(float(np.abs(d[0][near][far]).max()), .2)   # carried at the blade's speed there
        with tempfile.TemporaryDirectory() as tmp:
            etats.save(u, Path(tmp) / 'e.npz')
            v, _ = etats.restore(Path(tmp) / 'e.npz')
            for _ in range(4):
                u.step(); v.step()
            np.testing.assert_array_equal(u.A, v.A)
            np.testing.assert_array_equal(u.vap, v.vap)
            self.assertEqual(u.motor_angle, v.motor_angle)


class KnownAnswers(unittest.TestCase):
    def test_the_checks_that_must_be_close_are_close(self):
        got = {l['temoin']: l for l in temoins.run()}
        self.assertEqual(len(got), len(temoins.ALL))
        self.assertFalse([l for l in got.values() if l['verdict'] == 'erreur'])
        for start in ('Chute : deux fois plus de force', 'Diffusion', 'Mesure : une rotation', 'Moteur'):
            l = next(v for k, v in got.items() if k.startswith(start))
            self.assertEqual(l['verdict'], 'proche', l)

    def test_the_classic_window_switches_the_forces_live(self):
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
            pump(.5)
            p = w.params
            p.motor_on.setChecked(True)
            p.gravity_on.setChecked(True)
            p.boil_on.setChecked(True)
            pump(1.5)
            s = w.stepper.settings
            self.assertTrue(s.get('moteur') and s.get('gravite') and s.get('ebullition'))
            self.assertIn('moteur', boite.FORCES)
            p.motor_run.setChecked(False)
            p.motor_way.setCurrentIndex(1)
            pump(1.)
            self.assertFalse(w.stepper.settings['moteur']['marche'])
            self.assertEqual(w.stepper.settings['moteur']['sens'], -1)
            self.assertLess(w.stepper.facts.get('drift', 0), 1e-9)
            self.assertIn('PROCHE', vivant.checks_text([dict(temoin='x', attendu=1., mesure=1., ecart='0 %', verdict='proche', note='n')]))
            p.motor_on.setChecked(False); p.gravity_on.setChecked(False); p.boil_on.setChecked(False)
            pump(.5)
            self.assertEqual(boite.FORCES, {})
            w.close()
            pump(.3)

    def test_a_tall_stack_of_four_small_cubes(self):
        import time
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        from primordial.app import vivant

        def pump(t):
            end = time.time() + t
            while time.time() < end:
                app.processEvents()
                time.sleep(.01)
        u = PL.make(PL.new_settings([base(seed=k) for k in range(4)], barrier='permeable'), n=16)
        self.assertEqual(u.A.shape[1:], (16, 16, 64))
        m0 = u.total()
        for _ in range(20):
            u.step()
        self.assertAlmostEqual(u.total() / m0, 1., places=12)
        with tempfile.TemporaryDirectory() as d:
            w = vivant.Live(force_cpu=True, n=32, folder=Path(d) / 'mondes')
            w.show()
            pump(.4)
            p = w.params
            p.pile_height.setCurrentIndex(vivant.PILE_HEIGHTS.index(4))
            p._pile_rows()
            p.pile_size.setCurrentIndex(vivant.PILE_SIZES.index(16))
            p._start_pile()
            pump(2.)
            self.assertEqual(len(w.stepper.settings['pieces']), 4)
            self.assertEqual(tuple(w.world_shape()), (16, 16, 64))
            self.assertGreater(w.stepper.facts.get('tick', 0), 0)
            self.assertLess(w.stepper.facts.get('drift', 0), 1e-9)
            p.refresh()
            self.assertEqual(p.room_pick.count(), 4)
            w.resize_world(1)                                      # no crash on a size that is not in the list
            w.close()
            pump(.3)


if __name__ == '__main__':
    unittest.main()
