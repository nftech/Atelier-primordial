"""Open space (1.23.0): the public gliders start as in Study 10, matter is accounted for, the box's shift changes
nothing to rounding,
copies of a body, of its pieces and of a drawn region keep their matter."""
import unittest

import numpy as np

from primordial import espace_ouvert as EO, etats


class OpenSpace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dish, (cls.arrays, cls.meta) = EO.glider_start('Y015')

    def world(self):
        u, _ = etats.restore_arrays(self.arrays, self.meta)
        return u, EO.Espace.from_meta(u, self.meta['espace'])

    def test_fifteen_public_gliders(self):
        codes = [c for c, _ in EO.gliders()]
        self.assertEqual(len(codes), 15)
        self.assertIn('Y015', codes)
        self.assertIn('Y027', codes)

    def test_study_ball_and_own_chance(self):
        A = np.asarray(self.arrays['A'])
        self.assertEqual(A.shape, (3, 48, 48, 48))
        self.assertAlmostEqual(float(A.sum()), 700., places=6)                  # the study's ball: 700 of matter
        self.assertTrue(np.allclose(A.sum(axis=(1, 2, 3)), 700 / 3))
        self.assertEqual(self.meta['reglages']['murs'], [0, 0, 0])
        self.assertEqual(float(self.meta['reglages']['rate']), 0.)
        _, (a2, _) = EO.glider_start('Y027')                                     # two channels: red emptied, matter shared
        self.assertEqual(float(np.asarray(a2['A'])[0].sum()), 0.)
        self.assertAlmostEqual(float(np.asarray(a2['A']).sum()), 700., places=6)

    def test_matter_accounted_for(self):
        u, sp = self.world()
        m0 = float(u.A.sum())
        for _ in range(12):
            u.step()
            sp.clear_edge()
            sp.look()
            if sp.leaving():
                sp.follow()
        self.assertLess(abs(float(u.A.sum()) + float(sp.left.sum()) - m0), 1e-8)

    def test_shift_is_exact(self):
        u1, s1 = self.world()
        u2, _ = self.world()
        for _ in range(4):
            u1.step()
            u2.step()
        sh = (3, -2, 5)
        for name in EO.SPATIAL:
            a = getattr(u2, name)
            a[...] = np.roll(a, sh, axis=(-3, -2, -1))
        for _ in range(4):
            u1.step()
            u2.step()
        self.assertLess(float(np.abs(np.roll(u2.A, tuple(-s for s in sh), axis=(1, 2, 3)) - u1.A).max()), 1e-12)   # to rounding
        self.assertTrue(np.array_equal(np.roll(u2.G, tuple(-s for s in sh), axis=(0, 1, 2)), u1.G))                     # one species

    def test_copies_keep_their_matter(self):
        A = np.asarray(self.arrays['A'])
        two = dict(self.arrays, A=A + np.roll(A, 20, axis=1))
        parts = EO.piece_masks(two, self.meta)
        self.assertEqual(len(parts), 2)
        for m in parts:
            a2, m2 = EO.open_start(two, self.meta, m, 48)
            self.assertAlmostEqual(float(np.asarray(a2['A']).sum()), float(np.asarray(two['A'])[:, m].sum()), places=6)
            self.assertIn('espace', m2)
        whole = EO.region_mask(A.shape[1:], 0, (0, 47), (0, 47))
        a3, _ = EO.open_start(self.arrays, self.meta, whole, 64)
        self.assertAlmostEqual(float(np.asarray(a3['A']).sum()), 700., places=6)
        with self.assertRaises(ValueError):
            EO.open_start(two, self.meta, two["A"].sum(axis=0) > 0, 24)          # two bodies 20 cells apart do not fit in 24


if __name__ == '__main__':
    unittest.main()
