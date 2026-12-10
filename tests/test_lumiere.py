"""Light through windows, the roles written in the gene, and fungi that eat what breaks down."""
import tempfile
import unittest
from pathlib import Path

import numpy as np

from primordial import boite as B, etats, lumiere as L, univers3d as U
from tests.test_boite import two_species, world_with_a_body

REFERENCE = Path('/home/claude/shots/reference_avant_lumiere.npz')


def rule(chloro, champi, k=9):
    """Numbers P, Q giving a rule with the asked roles at their extremes (1: fully, 0: not at all)."""
    w1, w2 = L._recipe(k, 1309), L._recipe(k, 2711)
    return .5 + (chloro - .5) * np.sign(w1), .5 + (champi - .5) * np.sign(w2)


def world(n=12, **settings):
    s = U.draw(np.random.default_rng(5))
    s.update(R=3., rate=0., murs=[1, 1, 1], **settings)
    u = U.Universe(s, n=n)
    u.A[:] = 0
    u.G[:] = 0
    return u


class Roles(unittest.TestCase):
    def test_traits_are_read_from_the_numbers(self):
        rng = np.random.default_rng(0)
        P, Q = rng.uniform(0, 1, (300, 9)), rng.uniform(0, 1, (300, 9))
        c, f = L.traits(P, Q)
        self.assertTrue(((0 <= c) & (c <= 1)).all() and ((0 <= f) & (f <= 1)).all())
        for t in (c, f):                                       # a spread: some have the role, some do not
            self.assertGreater((t > .8).mean(), .1)
            self.assertGreater((t < .2).mean(), .1)
        np.testing.assert_array_equal(L.traits(P, Q)[0], c)    # the same numbers, the same roles
        p, q = rule(1, 0)
        self.assertEqual(L.roles(np.array([p]), np.array([q]), 0), ['plante'])
        p, q = rule(0, 1)
        self.assertEqual(L.roles(np.array([p]), np.array([q]), 0), ['champignon'])

    def test_worlds_without_light_or_fungi_are_unchanged(self):
        if not REFERENCE.exists():
            self.skipTest('the reference is kept on the build machine only')
        ref = np.load(REFERENCE)
        s = U.draw(np.random.default_rng(3))
        s.update(R=4., rate=.3, echanges={}, terrain=dict(U.TERRAIN), crispr=dict(acquisition=.5, coupe=.5, chaque=2))
        u = U.Universe(s, n=16)
        for _ in range(30):
            u.step()
        for k, x in (('uA', u.A), ('uG', u.G), ('uF', u.F), ('uH', u.H), ('uP', u.P)):
            np.testing.assert_array_equal(ref[k], x, err_msg=k)


class Light(unittest.TestCase):
    def test_light_enters_at_the_window_is_shaded_and_counted(self):
        u = world(lumiere=dict(fenetres=[dict(face='gauche', taille='moyen')]))
        n = u.n
        p, q = rule(1, 0)
        u.P[0], u.Q[0] = p, q                                  # rule 0: a plant
        u.A[:, 4:8, 4:8, 2:10] = .4                            # a bar of matter along the light's path
        t0 = u.total()
        got = L.shine(u)
        self.assertGreater(got, 0)
        self.assertAlmostEqual(u.total() - u.light_in + u.heat_out, t0, places=12)
        food = u.F[4:8, 4:8, :].sum(axis=(0, 1))
        self.assertGreater(food[2], food[5])                   # the near side takes most: it shades the far side
        self.assertEqual(float(food[:2].sum()), 0.)            # empty space takes nothing
        self.assertEqual(float(u.H[4:8, 4:8, 2:10].sum()), 0.) # a plant turns all it takes into food
        self.assertEqual(float(u.F[:, :, 2:10][u.A[:, :, :, 2:10].sum(0) == 0].sum()), 0.)

    def test_non_plants_turn_light_into_heat_and_rocks_stop_it(self):
        u = world(lumiere=dict(fenetres=[dict(face='haut', taille='grand')]))
        p, q = rule(0, 0)
        u.P[0], u.Q[0] = p, q
        u.A[:, 4:8, 3:9, 4:8] = .5
        u.S[:, 5, :] = True                                    # a rock floor across the light's path
        u.A[:, u.S] = 0
        L.shine(u)
        self.assertEqual(float(u.F.sum()), 0.)
        self.assertGreater(float(u.H[:, 3:5].sum()), 0.)
        self.assertEqual(float(u.H[:, 6:].sum()), 0.)          # nothing behind the rock

    def test_heat_leaves_by_the_faces_and_a_whole_world_keeps_its_count(self):
        u = world(n=14, lumiere=dict(fenetres=[dict(face='haut', taille='moyen'), dict(face='droite', taille='petit')]),
                  champignons={})
        self.assertIsNotNone(u.ex)                             # light brings exchanges with it
        u.A[:, 4:10, 4:10, 4:10] = np.random.default_rng(1).uniform(0, 1, (3, 6, 6, 6))
        u.G[4:10, 4:10, 7:10] = 1
        u.H[0] = .5                                            # warm outer face
        t0 = u.total()
        for _ in range(15):
            u.step()
        self.assertGreater(u.light_in, 0)
        self.assertGreater(u.heat_out, 0)
        self.assertAlmostEqual((u.total() - u.light_in + u.heat_out) / t0, 1., places=11)
        self.assertGreaterEqual(float(min(u.A.min(), u.F.min(), u.H.min())), 0.)


class Fungi(unittest.TestCase):
    def test_fungi_take_what_breaks_down_next_to_them_and_nothing_is_lost(self):
        u = world(champignons={})
        p, q = rule(0, 1)
        u.P[1], u.Q[1] = p, q                                  # rule 1: a fungus
        p, q = rule(0, 0)
        u.P[0], u.Q[0] = p, q
        u.A[:, 4:8, 4:8, 2:6] = .5                             # rule 0 here
        u.A[:, 4:8, 4:8, 6:8] = .3                             # the fungus right next to it
        u.G[4:8, 4:8, 6:8] = 1
        lost = np.zeros(u.G.shape)
        lost[4:8, 4:8, 2:6] = .01
        before, fungus0 = u.A.sum(), float(u.A[:, u.G == 1].sum())
        taken = L.feed_fungi(u, lost)
        self.assertAlmostEqual(float(u.A.sum() - before), float(taken.sum()), places=12)   # sums of ~50: rounding only
        self.assertGreater(float(taken[4:8, 4:8, 5].sum()), 0)   # next to the fungus
        self.assertEqual(float(taken[4:8, 4:8, 2:4].sum()), 0)   # too far from it
        self.assertAlmostEqual(float(u.A[:, u.G == 1].sum()) - fungus0, float(taken.sum()), places=14)
        u.P[1], u.Q[1] = rule(0, 0)
        self.assertEqual(float(L.feed_fungi(u, lost).sum()), 0.)   # no fungus: nothing taken

    def test_a_world_with_fungi_and_light_restarts_exactly(self):
        u = world(n=12, lumiere=dict(fenetres=[dict(face='avant', taille='moyen')]), champignons={})
        u.A[:, 3:9, 3:9, 3:9] = np.random.default_rng(2).uniform(0, 1, (3, 6, 6, 6))
        u.G[3:9, 3:9, 6:9] = 2
        for _ in range(5):
            u.step()
        with tempfile.TemporaryDirectory() as tmp:
            v, _ = etats.restore(etats.save(u, Path(tmp) / 'a.npz')[0])
        self.assertEqual((v.light_in, v.heat_out), (u.light_in, u.heat_out))
        for _ in range(5):
            u.step()
            v.step()
        np.testing.assert_array_equal(u.A, v.A)
        np.testing.assert_array_equal(u.F, v.F)
        self.assertEqual(u.light_in, v.light_in)


class Dishes(unittest.TestCase):
    def test_a_printed_window_and_fungi_in_a_dish(self):
        a, b = two_species()
        with self.assertRaises(ValueError):
            B.compose([a], ['centre'], items=[dict(quoi='fenetre', place='centre', taille='moyen')])
        d = B.compose([a, b], ['gauche', 'droite'], 'proches', [dict(quoi='fenetre', place='haut', taille='grand')], champignons=True)
        u = B.make_world(d, 'imprime', 'sans')
        self.assertEqual(u.settings['lumiere']['fenetres'], [dict(face='haut', taille='grand')])
        self.assertEqual(u.settings['lumiere']['rayonnement'], 0.)      # in a dish the bath takes the heat back
        self.assertIsNotNone(u.settings['champignons'])
        self.assertIsNotNone(u.ex)
        self.assertFalse(u.S.any())                            # a window is not a rock
        follow = B.Suivi(u, d)
        t0, given = u.total(), 0.
        for _ in range(8):
            u.step()
            given += B.bath(u, 300.)
            follow.add(u)
        self.assertAlmostEqual((u.total() - given - u.light_in + u.heat_out) / t0, 1., places=11)
        self.assertIn('lumière reçue', follow.text())
        rgb = B.picture(u)
        self.assertTrue((rgb == (255, 226, 120)).all(axis=-1).any())   # the window is drawn on the picture's edge
        plain = B.make_world(B.compose([a], ['centre']), 'imprime', 'sans')
        self.assertIsNone(plain.settings['lumiere'])
        self.assertIsNone(plain.settings['champignons'])

    def test_comparison_counts_the_light(self):
        a, b = two_species()
        d = B.compose([a, b], ['gauche', 'droite'], 'collés', [dict(quoi='fenetre', place='gauche', taille='moyen')], champignons=True)
        rows = B.compare(d, 'imprime', 'sans', kelvins=(293.15,), steps=4)
        self.assertTrue(all(r['ecart'] < 1e-11 for r in rows))



class Worlds(unittest.TestCase):
    """1.11.0: light and fungi in the live world and in stacks."""

    def test_a_stack_without_light_or_fungi_is_unchanged(self):
        ref = Path('/home/claude/shots/reference_pile_avant_lumiere.npz')
        if not ref.exists():
            self.skipTest('the reference is kept on the build machine only')
        from primordial import pile as PL
        ref = np.load(ref)
        a, b = U.draw(np.random.default_rng(3)), U.draw(np.random.default_rng(4))
        for r in (a, b):
            r['R'], r['rate'] = 4., .3
        a['echanges'] = {}
        b['echanges'] = {}
        b['terrain'] = dict(U.TERRAIN)
        p = PL.Pile(dict(PL.new_settings([a, b], 'permeable', seed=2), crispr=dict(acquisition=.5, coupe=.5, chaque=2)), n=12)
        for _ in range(25):
            p.step()
        for k in ('A', 'G', 'F', 'H', 'P'):
            np.testing.assert_array_equal(ref[k], getattr(p, k), err_msg=k)

    def test_sunlight_from_the_top_of_a_stack_a_closed_wall_stops_it(self):
        from primordial import pile as PL
        a, b = U.draw(np.random.default_rng(3)), U.draw(np.random.default_rng(4))
        for r in (a, b):
            r['R'], r['rate'] = 3., 0.
        sun = dict(fenetres=[dict(face='haut', axe=2, cote=1, taille='tout')])
        for barrier, lower_lit in (('fermee', False), ('ouverte', True), ('sensible', True)):
            p = PL.Pile(dict(PL.new_settings([a, b], barrier, seed=2), lumiere=sun), n=10)
            p.A[:] = 0
            p.A[:, 3:7, 3:7, 2:5] = .1                         # thin matter in the lower room
            p.A[:, 3:7, 3:7, 13:15] = .1                       # and in the upper room
            p.H[:] = 0
            t0 = p.total()
            L.shine(p)
            self.assertGreater(float((p.F + p.H)[..., 10:].sum()), 0)
            self.assertEqual(float((p.F + p.H)[..., :10].sum()) > 0, lower_lit, barrier)
            self.assertAlmostEqual(p.total() - p.light_in + p.heat_out, t0, places=12)

    def test_a_stack_with_light_and_fungi_keeps_its_count_and_restarts_exactly(self):
        from primordial import pile as PL
        a, b = U.draw(np.random.default_rng(3)), U.draw(np.random.default_rng(4))
        for r in (a, b):
            r['R'], r['rate'] = 3., .2
        s = dict(PL.new_settings([a, b], 'permeable', seed=2), champignons={},
                 lumiere=dict(fenetres=[dict(face='haut', axe=2, cote=1, taille='tout')]))
        p = PL.Pile(s, n=10)
        t0 = p.total()
        for _ in range(12):
            p.step()
        self.assertGreater(p.light_in, 0)
        self.assertAlmostEqual((p.total() - p.light_in + p.heat_out) / t0, 1., places=11)
        with tempfile.TemporaryDirectory() as tmp:
            v, _ = etats.restore(etats.save(p, Path(tmp) / 'p.npz')[0])
        for _ in range(4):
            p.step()
            v.step()
        np.testing.assert_array_equal(p.A, v.A)
        self.assertEqual(p.light_in, v.light_in)

    def test_the_roles_view(self):
        u = world(n=8)
        u.P[0], u.Q[0] = rule(1, 0)
        u.P[1], u.Q[1] = rule(0, 1)
        u.A[:, :4] = .8
        u.A[:, 4:] = .8
        u.G[4:] = 1
        img = u.rgba(show='roles')
        plant, fungus = img[1, 1, 1, :3].astype(int), img[6, 6, 6, :3].astype(int)
        self.assertGreater(plant[1], plant[0])                 # green
        self.assertGreater(fungus[0], fungus[2])               # orange
        self.assertIn('roles', U.SHOWS)


if __name__ == '__main__':
    unittest.main()
