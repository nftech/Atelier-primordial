"""Food, heat, terrain, and bodies followed over time."""
import unittest

import numpy as np

from primordial import corps, univers3d as U


def world(n=24, **kw):
    s = U.draw(np.random.default_rng(5))
    s.update(kw)
    return U.Universe(s, n=n)


class Exchanges(unittest.TestCase):
    def test_nothing_is_made_or_lost(self):
        for kw in (dict(echanges={}), dict(echanges={}, terrain={}), dict(echanges={}, terrain={}, murs=(1, 1, 1))):
            u = world(**kw)
            t0 = u.total()
            for _ in range(60):
                u.step()
            self.assertAlmostEqual(u.total() / t0, 1., places=11)
            for X in (u.A, u.F, u.H, u.Tf, u.Th):
                self.assertGreaterEqual(float(X.min()), -1e-12)

    def test_without_exchanges_the_world_is_as_before(self):
        a, b = world(), world()
        b.F[:] = 0
        for _ in range(10):
            a.step()
            b.step()
        np.testing.assert_array_equal(a.A, b.A)
        self.assertEqual(float(a.F.sum() + a.H.sum()), 0.)

    def test_a_species_eats_where_it_thrives_and_breaks_down_into_food_and_heat(self):
        u = world(echanges=dict(manger=.5, thermo=0., defaire=.1, part_chaleur=.25, refroidir=0., diffusion=0.))
        u.A[:] = 0
        u.A[:, 5, 5, 5] = 1.
        u.F[:] = 1.
        U_ = np.zeros((3, 24, 24, 24))
        U_[:, 5, 5, 5] = 1.                                    # it thrives here
        before = float(u.A[:, 5, 5, 5].sum())
        u._exchange(U_)
        self.assertGreater(float(u.A[:, 5, 5, 5].sum()), before)
        self.assertLess(float(u.F[5, 5, 5]), 1.)
        u2 = world(echanges=dict(manger=0., thermo=0., defaire=.1, part_chaleur=.25, refroidir=0., diffusion=0.))
        u2.A[:] = 0
        u2.A[0, 3, 3, 3] = 1.
        u2._exchange(-np.ones((3, 24, 24, 24)))                # it does badly here: it breaks down
        lost = 1 - float(u2.A[0, 3, 3, 3])
        self.assertAlmostEqual(float(u2.H[3, 3, 3]), .25 * lost)
        self.assertAlmostEqual(float(u2.F[3, 3, 3]), .75 * lost)

    def test_terrain_walls_keep_matter_and_food_out(self):
        u = world(n=32, echanges={}, terrain=dict(gisements=0, sources=0))
        self.assertTrue(u.S.any())
        for _ in range(30):
            u.step()
        self.assertEqual(float(u.A[:, u.S].sum()), 0.)
        self.assertEqual(float(u.F[u.S].sum() + u.H[u.S].sum()), 0.)
        v = world(n=32, echanges={}, terrain=dict(murs=0))
        self.assertGreater(float(v.Tf.sum()), 0.)
        self.assertGreater(float(v.Th.sum()), 0.)
        store = float(v.Tf.sum())
        v.step()
        self.assertLess(float(v.Tf.sum()), store)              # the deposits give out food

    def test_bodies_divide_fuse_and_are_confirmed(self):
        class W:
            pass
        n = 24
        A = np.zeros((3, n, n, n))
        A[0, 5:15, 8:12, 8:12] = 1
        b = corps.Bodies(every=1, confirm=2)

        def look(A, t):
            w = W()
            w.A, w.G, w.closed, w.tick = A, np.zeros((n, n, n), int), (0, 0, 0), t
            return [e['quoi'] for e in b.look(w)]
        look(A, 0)
        cut = A.copy()
        cut[0, 9:11] = 0
        self.assertEqual(look(cut, 1), ['division'])
        self.assertEqual(look(cut, 2), ['division confirmée'])
        self.assertEqual((b.count, b.divisions), (2, 1))
        self.assertEqual(look(A, 3), ['fusion', 'division rejointe'])   # the two daughters are one body again
        flick = A.copy()
        flick[0, 9:11] = 0
        look(flick, 4)
        self.assertIn('division annulée', look(A, 5))          # joined again before it was confirmed
        self.assertEqual(b.divisions, 1)


class DivisionsFollowed(unittest.TestCase):
    """What became of each confirmed division: rejoined (after how long), lasting, or a daughter gone."""
    n = 24

    def setUp(self):
        n = self.n
        self.whole = np.zeros((3, n, n, n))
        self.whole[0, 5:15, 8:12, 8:12] = 1
        self.cut = self.whole.copy()
        self.cut[0, 9:11] = 0
        self.b = corps.Bodies(every=1, confirm=2, durable=6)

    def look(self, A, t):
        class W:
            pass
        w = W()
        w.A, w.G, w.closed, w.tick = A, np.zeros((self.n,) * 3, int), (0, 0, 0), t
        return [e for e in self.b.look(w)]

    def test_a_body_that_splits_and_joins_again_and_again_beats(self):
        t = 0
        self.look(self.whole, t)
        for gap in (3, 2):                                     # apart for 3 looks, joined; apart for 2, joined
            for _ in range(gap):
                t += 1
                self.look(self.cut, t)
            t += 1
            back = [e for e in self.look(self.whole, t) if e['quoi'] == 'division rejointe']
            self.assertEqual(len(back), 1)
            self.assertEqual(back[0]['separees'], gap)
        self.assertEqual((self.b.divisions, self.b.rejoined, self.b.lasting), (2, 2, 0))
        (mother, gaps), = self.b.beats()
        self.assertEqual(gaps, [3, 2])
        self.assertIn('2 rejointes avant 6 pas', self.b.summary())

    def test_daughters_long_apart_make_a_lasting_division(self):
        self.look(self.whole, 0)
        kinds = []
        for t in range(1, 9):
            kinds += [e['quoi'] for e in self.look(self.cut, t)]
        self.assertEqual(kinds.count('division durable'), 1)
        self.assertEqual(self.b.lasting, 1)
        self.assertIn('1 séparées 6 pas ou plus (dont 0 rejointes plus tard, 1 encore séparées)', self.b.summary())

    def test_each_division_is_counted_once(self):
        t = 0
        self.look(self.whole, t)
        for _ in range(8):                                     # apart 8 looks: lasting (durable = 6) ...
            t += 1
            self.look(self.cut, t)
        t += 1
        self.look(self.whole, t)                               # ... then rejoined
        b = self.b
        self.assertEqual((b.divisions, b.lasting, b.rejoined, b.lasting_rejoined), (1, 1, 1, 1))
        self.assertIn('1 divisions confirmées : 0 rejointes avant 6 pas · 1 séparées 6 pas ou plus (dont 1 rejointes plus tard, 0 encore séparées)',
                      b.summary())

    def test_a_daughter_that_falls_apart_is_said(self):
        self.look(self.whole, 0)
        self.look(self.cut, 1)
        self.look(self.cut, 2)                                 # confirmed
        gone = self.cut.copy()
        gone[0, 11:15] = 0                                     # the smaller daughter is gone
        kinds = [e['quoi'] for e in self.look(gone, 3)]
        self.assertIn('division : une fille a disparu', kinds)
        self.assertEqual(self.b.lost, 1)

    def test_a_daughter_swallowed_by_a_third_body_still_counts_when_it_comes_back(self):
        n = self.n
        self.look(self.whole, 0)
        self.look(self.cut, 1)
        self.look(self.cut, 2)                                 # confirmed: the big daughter (5..8) and the small one (11..14)
        third = self.cut.copy()
        third[0, 11:15, 14:20, 8:12] = 1                       # a third body grows next to the small daughter ...
        self.look(third, 3)
        both = third.copy()
        both[0, 9:11] = 1                                      # ... then all three are one
        kinds = [e['quoi'] for e in self.look(both, 4)]
        self.assertIn('division rejointe', kinds)

    def test_replay_of_a_saved_world(self):
        import json
        rows = [dict(pas='10', evenement='division', corps='5', details=json.dumps(dict(filles=[5, 9], numero=1))),
                dict(pas='20', evenement='division confirmée', corps='', details=json.dumps(dict(filles=[5, 9], numero=1, rang=1))),
                dict(pas='30', evenement='fusion', corps='7', details=json.dumps(dict(avec=[9]))),
                dict(pas='45', evenement='fusion', corps='5', details=json.dumps(dict(avec=[7])))]
        (d,) = corps.replay(rows)
        self.assertEqual((d['rang'], d['pas'], d['rejointe'], d['separees']), (1, 10, 45, 35))


class DivisionPictures(unittest.TestCase):
    def test_a_split_is_pictured_once_and_cancelled_ones_are_kept_apart(self):
        import tempfile
        from pathlib import Path
        from primordial import carnet
        n = 24

        class W:
            pass

        def world(A, t):
            w = W()
            w.A, w.G, w.closed, w.tick = A, np.zeros((n, n, n), int), (0, 0, 0), t
            w.P = np.random.default_rng(0).random((1, 9))
            return w
        A = np.zeros((3, n, n, n))
        A[0, 5:15, 8:12, 8:12] = 1
        cut = A.copy()
        cut[0, 9:11] = 0
        b = corps.Bodies(every=1, confirm=2)
        b.look(world(A, 0))
        b.look(world(cut, 1))
        self.assertEqual(b.take_pictures(), [])                      # not settled yet
        b.look(world(cut, 2))
        (number, status, snap) = b.take_pictures()[0]
        self.assertEqual((number, status), (1, 'confirmée'))
        ax, pos = snap['plan']
        self.assertNotEqual(ax, 0)                                    # the plane holds both daughters (they lie along x)
        for name in ('avant', 'separation', 'fin'):
            self.assertEqual(snap[name].dtype, np.uint8)
            self.assertEqual(snap[name].shape[0] % n, 0)               # whole pixels per cell
        self.assertGreater(int((snap['separation'] == 255).sum() + (snap['separation'] > 200).sum()), 0)   # outlines drawn
        b.look(world(A, 3))                                            # they fuse
        b.look(world(cut, 4))                                          # split again ...
        b.look(world(A, 5))                                            # ... and back before it was confirmed
        cancelled = b.take_pictures()
        self.assertEqual([s_ for _, s_, _ in cancelled], ['annulée'])
        self.assertEqual(cancelled[0][0], 1)                          # the first cancelled one, counted apart from the confirmed
        s = dict(R=4., r=np.ones(9) * .5, m=np.ones(9) * .1, s=np.ones(9) * .1, a=np.zeros((9, 3)), b=np.ones((9, 3)),
                 w=np.ones((9, 3)) * .1, c0=np.zeros(9, int), c1=np.zeros(9, int), theta=2., rate=0., P=np.ones((1, 9)), Q=np.ones((1, 9)), seed=1)
        with tempfile.TemporaryDirectory() as d:
            c = carnet.Carnet(d, 'essai', n, s)
            done = c.divisions([(number, status, snap)] + cancelled)
            self.assertEqual(len(done), 6)
            self.assertEqual(sorted(p.parent.name for p in done), ['annulees'] * 3 + ['divisions'] * 3)
            self.assertEqual(c.divisions([(number, status, snap)]), [])   # a second time: nothing written over
            self.assertEqual(Path(done[0]).read_bytes()[:8], b'\x89PNG\r\n\x1a\n')
            v1, = [c.division_view_path(1)]
            v1.write_bytes(b'x')
            self.assertNotEqual(c.division_view_path(1), v1)
            c.close()


class Couples(unittest.TestCase):
    def test_two_bodies_that_approach_and_two_that_circle(self):
        n = 32

        class W:
            pass
        b = corps.Bodies(every=10)
        for t in range(6):
            A = np.zeros((3, n, n, n))
            A[0, 4:8, 4:8, 4 + t:8 + t] = 1                              # moves toward the next one
            A[0, 4:8, 4:8, 20:24] = 1
            ang = np.radians(15 * t)                                     # two that turn round each other
            for sgn in (1, -1):
                x, y = 16 + sgn * 5 * np.cos(ang), 22 + sgn * 5 * np.sin(ang)
                A[0, int(x) - 1:int(x) + 2, int(y) - 1:int(y) + 2, 14:17] = 1
            w = W()
            w.A, w.G, w.closed, w.tick = A, np.zeros((n, n, n), int), (0, 0, 0), 10 * t
            b.look(w)
        kinds = {c['genre'] for c in b.couples(near=20)}
        self.assertIn("s'approche", kinds)
        self.assertIn('tourne', kinds)
        self.assertTrue(all(c['distance'] <= 20 for c in b.couples(near=20)))
        self.assertAlmostEqual(float(np.linalg.norm(corps.separation([1, 1, 1], [31, 1, 1], 32))), 2.)          # round the open wall
        self.assertAlmostEqual(float(np.linalg.norm(corps.separation([1, 1, 1], [31, 1, 1], 32, (1, 0, 0)))), 30.)   # not through a closed one


class SharedCube(unittest.TestCase):
    def test_each_side_feels_the_other_and_keeps_its_own_matter(self):
        from primordial import eco as E
        u = world(n=24)
        e = E.Eco(side=24, terrain='none', coupling=.5, wrap=True, rng_seed=3)
        e.add_bays(0, gliders=4, soups=1)
        before = u.fields()[0].copy()
        u.outside = np.zeros((24, 24, 24))
        u.outside[10:14, 10:14, 10:14] = 1.
        self.assertGreater(float(np.abs(u.fields()[0] - before).max()), .5)   # the species feel the others
        m = u.mass()
        u.step()
        self.assertAlmostEqual(u.mass() / m, 1., places=11)                    # and keep their matter
        alone = E.Eco(side=24, terrain='none', coupling=.5, wrap=True, rng_seed=3)
        alone.add_bays(0, gliders=4, soups=1)
        e.outside = np.ones((24, 24, 24)) * 2.                                   # the others feel the species
        e.step()
        alone.step()
        self.assertFalse(np.array_equal(e.densities()[0], alone.densities()[0]))


if __name__ == '__main__':
    unittest.main()
