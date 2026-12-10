"""The fast step gives the same world as the plain one."""
import unittest

import numpy as np

from primordial import univers3d as U, vite


def plain_deposit(A, G, ws, V, luck, beta, S):
    """The deposit as it was written before 1.5.0, one direction after the other."""
    wx, wy, wz = ws
    solid = bool(S.any())
    newA, best, newG = np.zeros_like(A), np.full(V.shape, -np.inf), G.copy()
    for i in range(3):
        for j in range(3):
            for k in range(3):
                part = A * wx[i] * wy[j] * wz[k]
                shift = (i - 1, j - 1, k - 1)
                if solid and shift != (0, 0, 0):
                    stop = np.roll(S, (1 - i, 1 - j, 1 - k), axis=(0, 1, 2))
                    newA += part * stop
                    part = part * ~stop
                newA += np.roll(part, shift, axis=(1, 2, 3))
                sent = part.sum(axis=0)
                score = np.roll(np.where(sent > 0, beta * sent * V + luck, -np.inf), shift, axis=(0, 1, 2))
                win = score > best
                best = np.where(win, score, best)
                newG = np.where(win, np.roll(G, shift, axis=(0, 1, 2)), newG)
    return newA, newG


class Fast(unittest.TestCase):
    def test_fast_lengths(self):
        self.assertEqual([vite.fast_len(n) for n in (55, 62, 64, 121)], [56, 63, 64, 125])
        self.assertEqual(vite.padded(48, 7, 0), 48)
        self.assertEqual(vite.padded(48, 7, 1), 63)

    def test_the_deposit_is_the_plain_one(self):
        rng = np.random.default_rng(1)
        n = 12
        A = rng.random((3, n, n, n)) * (rng.random((n, n, n)) < .6)
        G = rng.integers(0, 5, (n, n, n))
        d = rng.uniform(-U.MOVE, U.MOVE, (3, n, n, n, 3))
        ws = [U._weights(d[..., a]) for a in range(3)]
        V, luck = rng.normal(size=(n, n, n)), rng.gumbel(size=(n, n, n))
        for S in (np.zeros((n, n, n), bool), rng.random((n, n, n)) < .1):
            a0, g0 = plain_deposit(A, G, ws, V, luck, 100., S)
            a1, g1 = vite.deposit(A, G, ws, V, luck, 100., S)
            np.testing.assert_allclose(a1, a0, atol=1e-14)
            np.testing.assert_array_equal(g1, g0)
            self.assertAlmostEqual(float(a1.sum()), float(A.sum()), places=11)

    def test_closed_walls_feel_the_same_with_the_short_padding(self):
        s = U.draw(np.random.default_rng(2))
        s['R'], s['murs'] = 4., [1, 0, 1]
        u = U.Universe(s, n=16)
        reach = int(np.ceil(float(s['R']) * float(np.max(s['r'])))) + 1
        pad = [(0, 0)] + [(reach, reach) if c else (0, 0) for c in u.closed]      # as before 1.5.0: both sides
        Ap = np.pad(u.A, pad)
        fK = U.kernels_hat(s, Ap.shape[1:])
        old = np.fft.irfftn(fK * np.fft.rfftn(Ap, axes=(1, 2, 3))[u.c0], s=Ap.shape[1:], axes=(1, 2, 3))
        old = old[(slice(None),) + tuple(slice(reach, reach + 16) if c else slice(None) for c in u.closed)]
        new = vite.convolve(u.fK, np.pad(u.A, [(0, 0)] + [(0, p) for p in u.pad]), u.c0)[:, :16, :16, :16]
        np.testing.assert_allclose(new, old, atol=1e-12)

    def test_one_thread_or_several_the_same_world(self):
        s = U.draw(np.random.default_rng(3))
        s['R'] = 4.
        a = U.Universe(s, n=16)
        for _ in range(3):
            a.step()
        pool, vite._pool = vite._pool, None
        try:
            b = U.Universe(s, n=16)
            for _ in range(3):
                b.step()
        finally:
            vite._pool = pool
        np.testing.assert_array_equal(a.A, b.A)
        np.testing.assert_array_equal(a.G, b.G)


if __name__ == '__main__':
    unittest.main()
