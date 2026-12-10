"""Rooms stacked into one tall world, and the barriers between them."""
import unittest

import numpy as np

from primordial import corps, especes, pile as PL, univers3d as U


def rooms(food=False):
    a, b = U.draw(np.random.default_rng(3)), U.draw(np.random.default_rng(4))
    for r in (a, b):
        r['R'], r['rate'] = 4., 0.
        if food:
            r['echanges'] = {}
    return a, b


def stack(barrier, n=16, food=False, **kw):
    return PL.Pile(PL.new_settings(rooms(food), barrier, seed=2), n=n, **kw)


class Barriers(unittest.TestCase):
    def test_the_shape_and_nothing_made_or_lost(self):
        for barrier in PL.BARRIERS:
            p = stack(barrier, food=True)
            self.assertEqual(p.A.shape, (3, 16, 16, 32))
            t0 = p.total()
            for _ in range(15):
                p.step()
            self.assertAlmostEqual(p.total() / t0, 1., places=11)
            self.assertGreaterEqual(float(p.A.min()), 0.)

    def _lump(self, barrier):
        p = stack(barrier)
        p.A[:] = 0
        p.G[:] = 0
        p.A[0, 8, 8, 15] = 1.                                   # in the bottom room, against the wall between the rooms
        push = np.zeros((3,) + p.shape + (3,))
        push[..., 2] = .8                                       # pushed up, into the other room
        p.fields = lambda: (np.zeros((3,) + p.shape), np.zeros(p.shape))
        p.moves = lambda U_: push
        p.step()
        return p

    def test_only_an_open_wall_lets_matter_through(self):
        for barrier in PL.BARRIERS:
            p = self._lump(barrier)
            above = float(p.A[..., 16:].sum())
            if barrier == 'ouverte':
                self.assertGreater(above, .1)
            else:
                self.assertEqual(above, 0.)
            self.assertAlmostEqual(float(p.A.sum()), 1.)

    def test_food_passes_permeable_and_open_walls_only(self):
        for barrier in PL.BARRIERS:
            p = stack(barrier, food=True)
            p.A[:] = 0
            p.F[:] = 0
            p.F[:, :, 15] = 1.                                  # food against the wall, in the bottom room
            p._exchange(np.zeros((3,) + p.shape))
            above = float(p.F[..., 16:].sum())
            (self.assertGreater if barrier in PL.FEEDS else self.assertEqual)(above, 0.)

    def test_feeling_across_only_for_sensing_and_open_walls(self):
        for barrier in PL.BARRIERS:
            p = stack(barrier)
            p.A[:] = 0
            p.G[:] = 0
            base = p.fields()[0][..., 16:18].copy()
            p.A[:, :, :, 13:16] = 1.                            # a slab of matter just below the wall
            felt = float(np.abs(p.fields()[0][..., 16:18] - base).max())
            if barrier in PL.SENSES:
                self.assertGreater(felt, 1e-3)
            else:
                self.assertLess(felt, 1e-9)

    def test_each_room_keeps_its_physics(self):
        p = stack('ouverte')
        p.A[:] = 0
        p.G[:] = 0
        p.A[:, 4:8, 4:8, 6:10] = 1.                             # the same lump, same rule, in each room
        p.A[:, 4:8, 4:8, 22:26] = 1.
        U_ = p.fields()[0]
        self.assertFalse(np.allclose(U_[..., 6:10], U_[..., 22:26]))     # felt through different kernels
        same = PL.Pile(PL.new_settings([rooms()[0]] * 2, 'fermee', seed=2), n=16)
        same.A[:] = p.A
        same.G[:] = 0
        U2 = same.fields()[0]
        np.testing.assert_allclose(U2[..., 6:10], U2[..., 22:26], atol=1e-9)   # same physics, same field

    def test_barrier_changes_while_running_and_rooms_and_mutations(self):
        a, b = rooms()
        a['rate'] = 1.
        p = PL.Pile(PL.new_settings([a, b], 'fermee', seed=5), n=16)
        rows = len(p.P)
        p.step()
        self.assertGreater(len(p.P), rows)
        self.assertTrue((p.row_room[rows:] == 0).all())          # born in the room that mutated
        new = dict(p.settings, barrieres=['ouverte'])
        p.retune(new)
        self.assertEqual(p.barriers, ['ouverte'])
        self.assertEqual(float(p.link[2][:, :, 15].min()), 1.)   # food now passes the wall
        rule, added = p.plant(p.P[0], p.Q[0], (8, 8, 24))
        self.assertEqual(int(p.row_room[rule]), 1)
        self.assertGreater(added, 0)
        m = p.masses()
        self.assertEqual(len(m), 2)
        self.assertAlmostEqual(sum(m), p.mass())

    def test_settings_round_trip_and_tools_on_a_tall_world(self):
        p = stack('permeable')
        js = U.to_json(p.settings)
        back = U.from_json(js)
        self.assertEqual(back['barrieres'], ['permeable'])
        self.assertEqual(back['pieces'][0]['c0'].dtype.kind, 'i')
        for _ in range(3):
            p.step()
        b = corps.Bodies(every=1)
        b.look(p)
        self.assertGreaterEqual(b.count, 1)
        body = especes.body_of(p.A, p.G, int(p.G[8, 8, 8]))
        self.assertEqual(body.shape, (3, 16, 16, 16))
        self.assertEqual(especes.portrait(p.A, p.G, int(p.G[8, 8, 8]), p.P).shape[0], 16)
        self.assertEqual(p.rgba().shape, (16, 16, 32, 4))


if __name__ == '__main__':
    unittest.main()
