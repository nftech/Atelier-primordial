"""Kingdoms: only some kingdoms allowed, at the start and for every rule born later; matter untouched."""
import unittest

import numpy as np

from primordial import pile as PL, regnes as R, univers3d as U


def base(seed=3, **extra):
    s = U.draw(np.random.default_rng(seed))
    s.update(R=4.)
    s.update(extra)
    return s


class Kingdoms(unittest.TestCase):
    def test_off_changes_nothing(self):
        a, b = U.Universe(base(), n=12), U.Universe(base(regnes=None), n=12)
        np.testing.assert_array_equal(a.P, b.P)

    def test_each_kingdom_alone_and_births_stay_inside(self):
        for k in R.KINGDOMS:
            u = U.Universe(base(regnes=[k], rate=1.), n=16)
            self.assertTrue(R.fits(u.P, u.Q, {k}).all(), k)
            m0 = u.total()
            for _ in range(25):
                u.step()
            self.assertGreater(len(u.P), 4)                       # rules were born
            self.assertTrue(R.fits(u.P, u.Q, {k}).all(), k)
            self.assertAlmostEqual(u.total() / m0, 1., places=12)
            c = R.census(u)
            self.assertAlmostEqual(sum(c.values()), 1., places=9)
            self.assertAlmostEqual(c[k], 1., places=9)

    def test_rooms_of_a_stack_each_their_kingdom_and_planting_is_never_changed(self):
        rooms = [base(seed=4, regnes=['plante'], rate=1.), base(seed=5, regnes=['champignon'], rate=1.)]
        u = PL.make(PL.new_settings(rooms, barrier='permeable'), n=12)
        for _ in range(20):
            u.step()
        for i in range(len(u.P)):
            want = {'plante'} if u.row_room[i] == 0 else {'champignon'}
            self.assertTrue(R.fits(u.P[i], u.Q[i], want)[0])
        v = U.Universe(base(regnes=['plante']), n=12)
        P, Q = v.P[0].copy(), v.Q[0].copy()
        P[:] = 0.
        Q[:] = 1.
        new, _ = v.plant(P, Q, (6, 6, 6), side=4)
        R.police(v, new)
        np.testing.assert_array_equal(v.P[new], P)                # the owner's gesture stays as it is


class HuntModes(unittest.TestCase):
    def test_each_mode_starts_its_world(self):
        import tempfile
        import time
        from pathlib import Path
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
            for key, want in (('plantes', {'plante'}), ('amibes', {'mangeur'}), ('champignons', {'champignon', 'mangeur'})):
                p.hunt_mode.setCurrentIndex([k for k, _ in vivant.HUNT_MODES].index(key))
                p.start_hunt()
                pump(1.5)
                s = w.stepper.settings
                self.assertEqual(set(s['regnes']), want, key)
                self.assertEqual(bool(s.get('lumiere')), key == 'plantes', key)
                self.assertEqual(bool(s.get('champignons')), key == 'champignons', key)
                self.assertGreater(w.stepper.facts.get('tick', 0), 0, key)
            p.hunt_mode.setCurrentIndex([k for k, _ in vivant.HUNT_MODES].index('separes'))
            p.start_hunt()
            pump(2.)
            s = w.stepper.settings
            self.assertEqual([r['regnes'] for r in s['pieces']], [['mangeur'], ['champignon'], ['plante']])
            self.assertTrue(s.get('lumiere') and s.get('champignons'))
            pump(1.)
            p.refresh()
            self.assertIn('matière', p.hunt_label.text())
            self.assertIn('A1', vivant.hunt_text(dict(regnes=dict(plante=1.), planeurs=[], planeurs_meilleurs=[])))
            w.close()
            pump(.3)


if __name__ == '__main__':
    unittest.main()
