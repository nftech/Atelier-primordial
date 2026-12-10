"""Flow-Lenia with rules that travel with the matter."""
import unittest

import numpy as np

from primordial import flowlenia as F


def one_step_written_again(A, P, bank, w):
    """The published step for one world, written a second way: plain loops, no batch."""
    n = A.shape[0]
    mid = n // 2
    yy, xx = np.mgrid[-mid:mid, -mid:mid]
    dist = np.sqrt(xx ** 2 + yy ** 2)
    U = np.zeros_like(A)
    fA = np.fft.fft2(A)
    for k in range(P.shape[-1]):
        D = dist / ((bank.R[w] + 15) * bank.r[w, k])
        ker = sum(bank.b[w, k, j] * np.exp(-(D - bank.a[w, k, j]) ** 2 / bank.w[w, k, j]) for j in range(3)) / (1 + np.exp((D - 1) * 10))
        ker /= ker.sum()
        u = np.real(np.fft.ifft2(np.fft.fft2(np.fft.fftshift(ker)) * fA))
        U += (np.exp(-((u - bank.m[w, k]) / bank.s[w, k]) ** 2 / 2) * 2 - 1) * P[..., k]

    def grad(x):
        out = np.zeros(x.shape + (2,))
        for i in range(n):
            for j in range(n):
                g = lambda a, b: x[(i + a) % n, (j + b) % n]
                out[i, j, 0] = (g(1, -1) + 2 * g(1, 0) + g(1, 1)) - (g(-1, -1) + 2 * g(-1, 0) + g(-1, 1))
                out[i, j, 1] = (g(-1, 1) + 2 * g(0, 1) + g(1, 1)) - (g(-1, -1) + 2 * g(0, -1) + g(1, -1))
        return out
    alpha = np.clip((A / 2) ** 2, 0, 1)[..., None]
    flow = np.clip(grad(U) * (1 - alpha) - grad(A) * alpha, -4.35, 4.35)
    new = np.zeros_like(A)
    for i in range(n):
        for j in range(n):
            mu = np.array([i + .5, j + .5]) + .2 * flow[i, j]
            for a in range(-2, 3):
                for b in range(-2, 3):
                    ti, tj = (i + a) % n, (j + b) % n
                    d = np.abs(np.array([ti + .5, tj + .5]) - mu)
                    d = np.minimum(d, n - d)
                    new[ti, tj] += A[i, j] * np.prod(np.clip(.5 - d + .65, 0, 1)) / (4 * .65 ** 2)
    return new


class FlowLenia(unittest.TestCase):
    def worlds(self, n=4, size=32, seed=1, kinds=1):
        rng = np.random.default_rng(seed)
        w = F.Worlds(F.draw_bank(rng, n), size, rng)
        self.weights = rng.uniform(0, 1, (n, kinds, w.K))
        for i in range(n):
            for k in range(kinds):
                w.seed(i, 4 + 12 * k, 6 + 9 * k, 10, self.weights[i, k])
        return w

    def test_one_step_is_the_published_step(self):
        w = self.worlds(n=2, size=24)
        A, P = w.A.copy(), w.P.copy()
        w.step()
        for i in range(2):
            np.testing.assert_allclose(w.A[i], one_step_written_again(A[i], P[i], w.bank, i), atol=1e-12)

    def test_mass_is_only_moved(self):
        w = self.worlds()
        m0 = w.mass()
        for _ in range(60):
            w.step()
        np.testing.assert_allclose(w.mass(), m0, rtol=1e-9)
        self.assertGreaterEqual(float(w.A.min()), 0)
        self.assertFalse(np.allclose(w.A, 0))

    def test_rules_travel_with_matter_and_kinds_stay_kinds(self):
        w = self.worlds(n=3, kinds=2)
        for _ in range(40):
            w.step()
        for i in range(3):
            carried = w.P[i][w.A[i] > 1e-6]                                # every bit of matter carries one of the two starting sets
            d = np.abs(carried[:, None, :] - self.weights[i][None]).max(axis=2).min(axis=1)
            self.assertEqual(float(d.max()), 0.)
        moved = (w.P[0] != 0).any(axis=-1).sum()
        self.assertGreater(int(moved), 2 * 100)                            # the weights have spread with the matter

    def test_same_seed_same_worlds_and_mutation_changes_weights(self):
        a, b = self.worlds(seed=7), self.worlds(seed=7)
        for _ in range(15):
            a.step()
            b.step()
        np.testing.assert_array_equal(a.A, b.A)
        np.testing.assert_array_equal(a.P, b.P)
        before = np.unique(a.P.reshape(-1, a.K), axis=0).shape[0]
        for _ in range(10):
            a.step(mutate=1.)
        self.assertGreater(np.unique(a.P.reshape(-1, a.K), axis=0).shape[0], before)
        np.testing.assert_allclose(a.mass(), b.mass(), rtol=1e-9)          # a mutation changes rules, not mass

    def test_measures(self):
        w = self.worlds(n=1, size=32)
        w.A[:] = 0
        w.A[0, 30:32, 30:32] = 1
        w.A[0, 0:2, 0:2] = 1                                               # one blob lying across the corner
        c = w.centre()[0]
        self.assertTrue(all(min(v, 32 - v) < 1 for v in c))
        self.assertAlmostEqual(float(w.spread()[0]), 8 / 1024)
        self.assertAlmostEqual(float(F.travel(np.array([31., 31.]), np.array([1., 1.]), 32)), 8 ** .5)


if __name__ == '__main__':
    unittest.main()
