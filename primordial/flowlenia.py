"""Flow-Lenia with rules that travel with the matter (parameter localisation).

After Plantec, Hamon, Etcheverry, Oudeyer, Moulin-Frier and Chan, and their
reference program (github.com/erwanplantec/FlowLenia): read, not run, and
rewritten here in NumPy for many worlds at once.

One step, per world:
  U_k   = growth_k(K_k * A)                      K kernels, each a sum of three rings
  U     = sum_k P_k(x) U_k(x)                    P: the weights each bit of matter carries
  F     = (1 - a) grad U - a grad A,  a = clip((A/2)^2, 0, 1)
  A'    = every cell's mass is moved to x + dt F and dropped as a small square (reintegration):
          mass is only moved, never made.
  P'    = each cell takes the weights of ONE of the cells that sent it mass, drawn with
          a chance proportional to what each sent. So rules travel with matter, and two
          kinds stay two kinds when they meet.

Arrays carry a leading batch axis: A (B, X, Y), P (B, X, Y, K). Walls are Pac-Man walls.
One channel. Nothing here is declared alive.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

DT, SIGMA, REACH = .2, .65, 5 - .65          # the reference's time step, deposit half-width, and flow bound (dd = 5)
OFFSETS = [(dx, dy) for dx in range(-2, 3) for dy in range(-2, 3)]   # dt x REACH + SIGMA < 2: farther cells receive nothing
RANGES = dict(R=(2., 17.), r=(.2, 1.), m=(.05, .5), s=(.001, .18), a=(0., 1.), b=(.001, 1.), w=(.01, .5))


@dataclass
class Bank:
    """The kernels of B worlds: K kernels each."""
    R: np.ndarray        # (B,)
    r: np.ndarray        # (B, K)
    m: np.ndarray
    s: np.ndarray
    a: np.ndarray        # (B, K, 3)
    b: np.ndarray
    w: np.ndarray


def draw_bank(rng, worlds, k=10):
    u = lambda key, shape: rng.uniform(*RANGES[key], size=shape)
    return Bank(u('R', (worlds,)), u('r', (worlds, k)), u('m', (worlds, k)), u('s', (worlds, k)),
                u('a', (worlds, k, 3)), u('b', (worlds, k, 3)), u('w', (worlds, k, 3)))


def kernels_hat(bank, size):
    """rfft2 of each normalised kernel, centred on the origin: (B, K, X, Y//2+1)."""
    mid = size // 2
    g = np.mgrid[-mid:mid, -mid:mid]
    dist = np.sqrt((g ** 2).sum(axis=0))                                             # (X, Y)
    D = dist[None, None] / ((bank.R[:, None] + 15) * bank.r)[:, :, None, None]       # (B, K, X, Y)
    rings = (bank.b[:, :, None, None, :] * np.exp(-(D[..., None] - bank.a[:, :, None, None, :]) ** 2 / bank.w[:, :, None, None, :])).sum(-1)
    kern = .5 * (np.tanh(-(D - 1) * 10 / 2) + 1) * rings
    kern = kern / kern.sum(axis=(2, 3), keepdims=True)
    return np.fft.rfft2(np.fft.fftshift(kern, axes=(2, 3)), axes=(2, 3))


def sobel(a):
    """(d/d axis -2, d/d axis -1) with the reference's 3x3 weights, wrapping at the walls. Shape (..., 2)."""
    def along(x, ax, other):
        d = np.roll(x, -1, ax) - np.roll(x, 1, ax)
        return np.roll(d, 1, other) + 2 * d + np.roll(d, -1, other)
    return np.stack([along(a, -2, -1), along(a, -1, -2)], axis=-1)


class Worlds:
    def __init__(self, bank, size=64, rng=None):
        self.bank, self.size = bank, size
        self.B, self.K = bank.r.shape
        self.rng = rng or np.random.default_rng(0)
        self.fK = kernels_hat(bank, size)
        self.A = np.zeros((self.B, size, size))
        self.P = np.zeros((self.B, size, size, self.K))
        self.tick = 0
        idx = np.arange(size)
        self.pos = np.stack(np.meshgrid(idx, idx, indexing='ij'), axis=-1) + .5        # (X, Y, 2)

    def seed(self, world, top, left, side, weights, rng=None):
        """A square of random matter carrying one set of weights."""
        rng = rng or self.rng
        sl = (world, slice(top, top + side), slice(left, left + side))
        self.A[sl] = rng.uniform(0, 1, (side, side))
        self.P[sl] = weights

    def potential(self):
        fA = np.fft.rfft2(self.A, axes=(1, 2))
        Uk = np.fft.irfft2(self.fK * fA[:, None], s=(self.size, self.size), axes=(2, 3))    # (B, K, X, Y)
        m, s = self.bank.m[:, :, None, None], self.bank.s[:, :, None, None]
        G = np.exp(-((Uk - m) / s) ** 2 / 2) * 2 - 1
        return (G * np.moveaxis(self.P, -1, 1)).sum(axis=1)

    def flow(self):
        alpha = np.clip((self.A / 2) ** 2, 0, 1)[..., None]
        return np.clip(sobel(self.potential()) * (1 - alpha) - sobel(self.A) * alpha, -REACH, REACH)

    def step(self, mutate=0., mutate_side=10):
        A, P, n = self.A, self.P, self.size
        mu = self.pos + np.clip(DT * self.flow(), -REACH, REACH)                         # where each cell's mass goes
        parts = np.empty((len(OFFSETS),) + A.shape)
        for i, (dx, dy) in enumerate(OFFSETS):
            d = np.abs(self.pos - np.roll(mu, (dx, dy), axis=(1, 2)))
            d = np.minimum(d, n - d)                                                     # the short way round
            area = np.prod(np.clip(.5 - d + SIGMA, 0, min(1, 2 * SIGMA)), axis=-1) / (4 * SIGMA ** 2)
            parts[i] = np.roll(A, (dx, dy), axis=(1, 2)) * area
        newA = parts.sum(axis=0)
        cum = np.cumsum(parts, axis=0)                                                   # which sender gives its weights
        pick = (cum < self.rng.random(A.shape) * newA).sum(axis=0).clip(0, len(OFFSETS) - 1)
        off = np.array(OFFSETS)[pick]                                                    # (B, X, Y, 2)
        bi, xi, yi = np.indices(A.shape)
        newP = P[bi, (xi - off[..., 0]) % n, (yi - off[..., 1]) % n]
        self.P = np.where((newA > 0)[..., None], newP, P)
        self.A = newA
        self.tick += 1
        if mutate > 0:                                                                   # the reference's "beam": a local nudge of the weights
            for wld in np.flatnonzero(self.rng.random(self.B) < mutate):
                x, y = self.rng.integers(0, n - mutate_side, 2)
                self.P[wld, x:x + mutate_side, y:y + mutate_side] += self.rng.normal(size=self.K)
        return self.A

    # ---------- measures (definitions fixed in PROTOCOLE_RECHERCHE.md)
    def mass(self):
        return self.A.sum(axis=(1, 2))

    def centre(self):
        """Mass centre on the torus, per world: (B, 2)."""
        out = []
        for ax in (1, 2):
            w = self.A.sum(axis=3 - ax)
            ang = np.arange(self.size) * 2 * np.pi / self.size
            out.append(np.arctan2((w * np.sin(ang)).sum(1), (w * np.cos(ang)).sum(1)) % (2 * np.pi) * self.size / (2 * np.pi))
        return np.stack(out, axis=1)

    def spread(self, level=.05):
        return (self.A > level).mean(axis=(1, 2))


def travel(a, b, size):
    d = (b - a + size / 2) % size - size / 2
    return np.sqrt((d ** 2).sum(axis=-1))
