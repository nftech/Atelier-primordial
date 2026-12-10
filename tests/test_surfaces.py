"""Cutting surfaces through a cube with Pac-Man walls."""
import unittest

import numpy as np

from primordial import surfaces as S


class Surfaces(unittest.TestCase):
    def setUp(self):
        self.n = 16
        self.vol = np.random.default_rng(0).random((16, 16, 16))
        self.p = np.array([3., 9., 14.])

    def test_flat_cuts_are_exactly_the_cube_s_slices(self):
        for ax, kind in enumerate('XYZ'):
            got = S.sample(self.vol, S.points(kind, self.n, self.p))
            np.testing.assert_array_equal(got, np.take(self.vol, int(self.p[ax]), axis=ax))

    def test_tilted_rectangle_lies_in_its_plane(self):
        pts = S.points('incline', self.n, self.p, az=40, el=25, offset=3)
        nrm = S.direction(40, 25)
        np.testing.assert_allclose((pts - self.p) @ nrm, 3., atol=1e-9)
        self.assertEqual(pts.shape, (16, 32, 3))
        S.sample(self.vol, pts)                                   # leaves the cube and comes back: no error

    def test_sphere_and_cylinder_keep_their_radius(self):
        pts = S.points('sphere', self.n, self.p, radius=5)
        np.testing.assert_allclose(np.linalg.norm(pts - self.p, axis=-1), 5., atol=1e-9)
        self.assertEqual(pts.shape[1], 2 * pts.shape[0])          # unrolled: longitude twice as wide as latitude
        axis = S.direction(10, 60)
        pts = S.points('cylindre', self.n, self.p, az=10, el=60, radius=4)
        d = pts - self.p
        np.testing.assert_allclose(np.linalg.norm(d - (d @ axis)[..., None] * axis, axis=-1), 4., atol=1e-9)

    def test_walls_wrap(self):
        vol = np.zeros((8, 8, 8))
        vol[0, 2, 3] = 1
        self.assertEqual(S.sample(vol, np.array([[[8., 2., 3.], [-8., 10., 3.]]])).tolist(), [[1., 1.]])


if __name__ == '__main__':
    unittest.main()
