"""Flow-Lenia universes: channels, travelling rules, negotiation, measures."""
import unittest

import numpy as np

from primordial import flowlenia as F
from primordial import univers as U


def settings(n, seed=3, **kw):
    rng = np.random.default_rng(seed)
    return [U.draw(rng, **kw) for _ in range(n)]


class Universes(unittest.TestCase):
    def test_one_channel_moves_matter_like_the_checked_step(self):
        """With one channel and theta = 2, the matter after a step is the matter of flowlenia.py."""
        st = settings(2, k=5, channels=1, genomes=1)
        for s in st:
            s['theta'], s['rate'] = 2., 0.
        u = U.Universes(st, size=32, channels=1)
        bank = F.Bank(*(np.stack([s[key] for s in st]) for key in 'RrmsaBw'.replace('B', 'b')))
        w = F.Worlds(bank, 32, np.random.default_rng(0))
        w.A[:] = u.A[:, 0]
        w.P[:] = u.P[u.G]
        for _ in range(5):
            u.step()
            w.step()
            np.testing.assert_allclose(u.A[:, 0], w.A, atol=1e-12)

    def test_matter_is_only_moved_and_never_negative(self):
        u = U.Universes(settings(3), size=48)
        m0, per_channel = u.mass(), u.A.sum(axis=(2, 3))
        for _ in range(50):
            u.step()
        np.testing.assert_allclose(u.mass(), m0, rtol=1e-9)
        np.testing.assert_allclose(u.A.sum(axis=(2, 3)), per_channel, rtol=1e-9)     # no channel turns into another
        self.assertGreaterEqual(float(u.A.min()), 0)

    def test_same_settings_same_universe(self):
        a, b = U.Universes(settings(2), size=32), U.Universes(settings(2), size=32)
        for _ in range(20):
            a.step()
            b.step()
        np.testing.assert_array_equal(a.A, b.A)
        np.testing.assert_array_equal(a.G, b.G)

    def test_negotiation_lets_the_better_suited_rule_win_against_more_matter(self):
        """Two senders reach one cell. The small one has the higher affinity: it keeps the cell under
        negotiation, and loses it (almost always) under the older rule."""
        wins = {}
        for mixing in ('negotiation', 'stochastic'):
            count = 0
            for seed in range(40):
                st = settings(1, seed=seed, genomes=2)
                st[0]['rate'] = 0.
                u = U.Universes(st, size=16, mixing=mixing)
                u.A[:] = 0
                u.G[:] = 0
                u.A[0, 0, 8, 7], u.G[0, 8, 7] = .9, 0          # much matter, rule 0
                u.A[0, 0, 8, 9], u.G[0, 8, 9] = .05, 1         # little matter, rule 1
                V = np.zeros((1, 16, 16))
                V[0, 8, 7], V[0, 8, 9] = .1, 60.               # rule 1 suits its spot far better
                u.fields = lambda V=V: (np.zeros((1, 3, 16, 16)), V)
                u.flow = lambda field: np.zeros((1, 3, 16, 16, 2))
                u.step()                                       # no flow: each cell spreads a little to its neighbours
                self.assertGreater(float(u.A[0, 0, 8, 8]), 0)
                count += int(u.G[0, 8, 8] == 1)
            wins[mixing] = count
        self.assertEqual(wins['negotiation'], 40)
        self.assertLess(wins['stochastic'], 10)

    def test_a_mutation_makes_new_rules_and_moves_no_matter(self):
        st = settings(1)
        st[0]['rate'] = 0.
        u = U.Universes(st, size=32)
        A, rows = u.A.copy(), len(u.P)
        u.mutation(0)
        np.testing.assert_array_equal(u.A, A)
        self.assertGreater(len(u.P), rows)
        self.assertTrue((u.parent[rows:] < rows).all() and (u.owner[rows:] == 0).all())
        self.assertFalse(np.allclose(u.P[rows], u.P[u.parent[rows]]))

    def test_evolutionary_activity_counts_only_rising_shares(self):
        st = settings(1, genomes=2)
        st[0]['rate'] = 0.
        u = U.Universes(st, size=16)
        u.A[:] = 0
        u.A[0, 0, :8] = 1
        u.G[0, :8], u.G[0, 8:] = 0, 1                          # all the matter carries rule 0
        u._ea_prev = u.shares()
        self.assertEqual(float(u.sample_activity()[0]), 0.)    # nothing changed: nothing counted
        u.G[0, :2] = 1                                         # a quarter of the matter changes rule
        self.assertAlmostEqual(float(u.sample_activity()[0]), .25 ** 2)
        u.G[0, :2] = 0                                         # and back: rule 0 rises by a quarter
        self.assertAlmostEqual(float(u.sample_activity()[0]), 2 * .25 ** 2)

    def test_entropy_runs_from_one_square_to_evenly_spread(self):
        u = U.Universes(settings(1), size=32)
        u.A[:] = 0
        u.A[0, 0, 3, 3] = 1
        self.assertAlmostEqual(float(u.entropy(8)[0]), 0.)
        u.A[:] = 1
        self.assertAlmostEqual(float(u.entropy(8)[0]), 1.)
        self.assertAlmostEqual(float(u.entropy(32)[0]), 1.)

    def test_tiling_repeats_the_same_start(self):
        st = settings(1)
        small, big = U.Universes(st, size=32), U.Universes(st, size=64, tiles=2)
        for sl in ((slice(0, 32), slice(0, 32)), (slice(32, 64), slice(32, 64))):
            np.testing.assert_array_equal(big.A[(0, slice(None)) + sl], small.A[0])
            np.testing.assert_array_equal(big.G[(0,) + sl], small.G[0])

    def test_a_neighbour_of_the_settings_stays_in_bounds(self):
        rng = np.random.default_rng(1)
        s = U.draw(rng)
        t = U.mutate(rng, s)
        for key, (lo, hi) in U._BOUNDS.items():
            self.assertTrue((np.asarray(t[key]) >= lo).all() and (np.asarray(t[key]) <= hi).all())
        self.assertFalse(np.allclose(t['m'], s['m']))
        self.assertTrue(((t['c0'] >= 0) & (t['c0'] < 3)).all())

    def test_pictures_and_sizes(self):
        u = U.Universes(settings(1), size=32)
        frames = [u.matter_rgb(0), u.rule_rgb(0)]
        self.assertEqual(frames[0].shape, (32, 32, 3))
        self.assertEqual(frames[1].dtype, np.uint8)
        self.assertGreater(U.zlib_size(frames), 0)


if __name__ == '__main__':
    unittest.main()
