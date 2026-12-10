"""The 3D universe that runs live."""
import json
import unittest
from pathlib import Path

import numpy as np

from primordial import univers3d as U


def world(seed=5, n=16, **kw):
    s = U.draw(np.random.default_rng(seed))
    s['R'] = 4.
    return U.Universe(s, n=n, **kw)


class Universe3D(unittest.TestCase):
    def test_matter_is_only_moved_channel_by_channel(self):
        u = world()
        per = u.A.sum(axis=(1, 2, 3))
        for _ in range(40):
            u.step()
        np.testing.assert_allclose(u.A.sum(axis=(1, 2, 3)), per, rtol=1e-11)
        self.assertGreaterEqual(float(u.A.min()), 0)

    def test_the_three_shares_of_a_move_add_up_to_one(self):
        d = np.linspace(-U.MOVE, U.MOVE, 41)
        w = U._weights(d)
        np.testing.assert_allclose(sum(w), 1, atol=1e-12)
        self.assertEqual(float(U._weights(np.array([0.]))[1][0]), 1 / (2 * .65))     # no move: the box covers its own cell fully
        self.assertGreater(float(U._weights(np.array([.8]))[2][0]), float(U._weights(np.array([.8]))[0][0]))

    def test_matter_goes_where_it_is_pushed(self):
        u = world()
        u.A[:] = 0
        u.A[0, 5, 5, 5] = 1.
        u.fields = lambda: (np.zeros((3, 16, 16, 16)), np.zeros((16, 16, 16)))
        u.moves = lambda U_: np.broadcast_to(np.array([.8, 0., 0.]), (3, 16, 16, 16, 3))
        u.step()
        self.assertGreater(float(u.A[0, 6, 5, 5]), float(u.A[0, 5, 5, 5]))            # pushed along the first axis
        self.assertEqual(float(u.A[0, 4].sum()), 0.)
        self.assertAlmostEqual(float(u.A.sum()), 1.)

    def test_rules_travel_and_negotiation_prefers_the_suited_rule(self):
        u = world()
        u.rate = 0.                                                                   # no mutation in this test
        u.A[:] = 0
        u.G[:] = 0
        u.A[0, 8, 8, 7], u.G[8, 8, 7] = .9, 1
        u.A[0, 8, 8, 9], u.G[8, 8, 9] = .05, 2
        V = np.zeros((16, 16, 16))
        V[8, 8, 7], V[8, 8, 9] = .1, 400.
        u.fields = lambda: (np.zeros((3, 16, 16, 16)), V)
        u.step()
        self.assertGreater(float(u.A[0, 8, 8, 8]), 0)
        self.assertEqual(int(u.G[8, 8, 8]), 2)                                        # little matter, far better suited: it wins
        self.assertEqual(int(u.G[8, 8, 6]), 1)                                        # and each rule went with its matter
        self.assertEqual(int(u.G[0, 0, 0]), 0)                                        # where nothing arrived, nothing changed

    def test_same_settings_same_world_and_a_mutation_moves_nothing(self):
        a, b = world(seed=9), world(seed=9)
        for _ in range(8):
            a.step()
            b.step()
        np.testing.assert_array_equal(a.A, b.A)
        np.testing.assert_array_equal(a.G, b.G)
        A, rows = a.A.copy(), len(a.P)
        a.mutation()
        np.testing.assert_array_equal(a.A, A)
        self.assertGreater(len(a.P), rows)

    def test_retuning_a_running_world_keeps_its_matter_and_rules(self):
        u = world()
        for _ in range(3):
            u.step()
        A, G, P, fK = u.A.copy(), u.G.copy(), u.P.copy(), u.fK.copy()
        s = dict(u.settings, theta=2.5, rate=0., beta=10., dt=.1, mut_side=4, mut_sigma=.3, m=u.settings['m'] * .5)
        u.retune(s)
        np.testing.assert_array_equal(u.A, A)
        np.testing.assert_array_equal(u.G, G)
        np.testing.assert_array_equal(u.P, P)
        np.testing.assert_array_equal(u.fK, fK)                                       # kernels untouched: not rebuilt
        self.assertEqual((u.theta, u.rate, u.beta, u.dt, u.mut_side, u.mut_sigma), (2.5, 0., 10., .1, 4, .3))
        u.retune(dict(u.settings, r=u.settings['r'] * .8))
        self.assertFalse(np.allclose(u.fK, fK))                                       # a new radius: new kernels
        m = u.mass()
        for _ in range(5):
            u.step()
        self.assertAlmostEqual(u.mass() / m, 1., places=11)
        self.assertLessEqual(float(np.abs(u.moves(u.fields()[0])).max()), U.MOVE)

    def test_every_way_of_colouring_keeps_the_matter_as_opacity(self):
        u = world()
        u.step()
        alpha = u.rgba()[..., 3]
        for show in ('especes', 'canaux', 'energie', 'mouvement'):    # the views of matter (food and heat show the world's fields)
            p = u.rgba(show=show)
            np.testing.assert_array_equal(p[..., 3], alpha)
        self.assertEqual(u.rgba(show='nourriture').shape, alpha.shape + (4,))
        e = u.rgba(show='energie')[..., :3].astype(int)
        self.assertGreater(len(np.unique(e.reshape(-1, 3), axis=0)), 10)
        np.testing.assert_allclose(U.lut(U.DIVERGING, np.array([0., .5, 1.])), U.DIVERGING[[0, 2, 4]])

    def test_a_closed_wall_lets_nothing_through(self):
        s = U.draw(np.random.default_rng(5))
        s['R'], s['rate'], s['murs'] = 4., 0., (1, 0, 0)
        u = U.Universe(s, n=16)
        u.A[:] = 0
        u.A[0, 15, 5, 5] = 1.                                                          # against the closed wall
        u.fields = lambda: (np.zeros((3, 16, 16, 16)), np.zeros((16, 16, 16)))
        u.moves = lambda U_: np.broadcast_to(np.array([.8, 0., 0.]), (3, 16, 16, 16, 3))   # pushed into the wall
        u.step()
        self.assertEqual(float(u.A[0, 0].sum()), 0.)                                   # nothing came out the other side
        self.assertAlmostEqual(float(u.A.sum()), 1.)                                    # and nothing was lost
        open_ = U.Universe(dict(s, murs=(0, 0, 0)), n=16)
        open_.A[:] = u.A[:] = 0
        for w in (u, open_):
            w.A[0, 0, 8, 8] = 5.                                                       # a lump at the low face
            w.fields = U.Universe.fields.__get__(w)
        u.G[:] = open_.G[:] = 0
        spread = lambda w: max(float(np.ptp(w.fields()[0][c, 15])) for c in range(3))   # how much the opposite face varies
        far_closed, far_open = spread(u), spread(open_)
        self.assertLess(far_closed, 1e-9 + .01 * far_open)                            # closed: nothing felt across the wall

    def test_pursuit_and_spin_read_the_last_step(self):
        u = world()
        self.assertIsNone(u.pursuit())
        u.A[:] = 0
        u.A[0, 4:8, 6:10, 6:10] = 1.                                                   # red, and blue next to it
        u.A[2, 9:12, 6:10, 6:10] = 1.
        u.fields = lambda: (np.zeros((3, 16, 16, 16)), np.zeros((16, 16, 16)))
        push = np.zeros((3, 16, 16, 16, 3))
        push[0, ..., 0] = .5                                                           # red moves toward blue, blue stays
        u.moves = lambda U_: push
        u.step()
        t = u.pursuit()
        self.assertGreater(t[0, 2], .3)                                                # red goes toward blue
        self.assertEqual(t[2, 0], 0.)                                                  # blue does not move
        v = world()
        v.A[:] = 0
        v.A[0, 5:11, 5:11, 7:9] = 1.
        g = np.indices((16, 16, 16)).astype(float)
        turn = np.zeros((3, 16, 16, 16, 3))
        turn[0, ..., 0], turn[0, ..., 1] = -(g[1] - 7.5) * .05, (g[0] - 7.5) * .05     # a turn around the third axis
        v.fields = lambda: (np.zeros((3, 16, 16, 16)), np.zeros((16, 16, 16)))
        v.moves = lambda U_: turn
        before = v.A.sum(axis=0) > .1
        v.step()
        deg, axis = v.spin(before)
        self.assertGreater(deg, 1.)
        self.assertAlmostEqual(abs(axis[2]), 1., places=1)

    def test_picture_and_kept_worlds(self):
        u = world()
        p = u.rgba()
        self.assertEqual((p.shape, p.dtype), ((16, 16, 16, 4), np.uint8))
        self.assertEqual(int(p[..., 3][u.A.sum(axis=0) == 0].max(initial=0)), 0)      # empty space is transparent
        with open(Path(U.__file__).parent / 'data' / 'univers3d.json', encoding='utf-8') as f:
            kept = json.load(f)
        self.assertEqual(len(kept), 6)
        with open(Path(U.__file__).parent / 'data' / 'univers3d_divisions.json', encoding='utf-8') as f:
            dividing = json.load(f)
        self.assertEqual([d['name'] for d in dividing], ['Essaim', 'Bourgeons', 'Scissions lentes'])
        self.assertTrue(all(list(d['settings']['murs']) == [1, 1, 1] for d in dividing))
        s = U.from_json(kept[0]['settings'])
        again = U.from_json(json.loads(json.dumps(U.to_json(s))))
        np.testing.assert_array_equal(again['P'], s['P'])
        U.Universe(s, n=16).step()


if __name__ == '__main__':
    unittest.main()
