"""Shaded voxel pixels."""
import unittest

import numpy as np

from primordial import voxels as V


class Voxels(unittest.TestCase):
    def test_the_largest_piece_is_found_across_the_walls(self):
        m = np.zeros((12, 12, 12), bool)
        m[10:12, 3, 3] = m[0:3, 3, 3] = True                  # five cells, cut by a wall
        m[6, 6:9, 6] = True                                     # three cells
        piece = V.largest_piece(m)
        self.assertEqual(int(piece.sum()), 5)
        rolled, shift = V.unwrap(piece)
        xs = np.flatnonzero(rolled.any(axis=(1, 2)))
        self.assertEqual(int(xs.max() - xs.min()), 4)          # whole again, in one run of cells

    def test_numpy_alone_gives_the_same_piece(self):
        import builtins
        real = builtins.__import__
        builtins.__import__ = lambda name, *a, **k: (_ for _ in ()).throw(ImportError()) if name.startswith('scipy') else real(name, *a, **k)
        try:
            m = np.random.default_rng(0).random((10, 10, 10)) > .6
            a = V.largest_piece(m)
        finally:
            builtins.__import__ = real
        np.testing.assert_array_equal(a, V.largest_piece(m))

    def test_only_visible_faces_are_drawn(self):
        cube = np.ones((3, 3, 3))
        w, h, polys = V.faces(cube, (200, 100, 50))
        self.assertEqual(len(polys), 3 * 9)                     # three sides of nine cells each
        tops = [rgb for pts, rgb in polys if pts[0][1] < pts[2][1] and len(pts) == 4][:1]
        self.assertTrue(all(0 <= c <= 255 for c in tops[0]))
        self.assertGreater(w, 0)
        self.assertEqual(V.faces(np.zeros((3, 3, 3)), (1, 2, 3))[2], [])


if __name__ == '__main__':
    unittest.main()
