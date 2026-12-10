"""Flow-Lenia universes: several channels, rules that travel with the matter, and the
"negotiation" rule that decides whose rule a cell keeps.

After Michel, Cvjetko, Hamon, Oudeyer and Moulin-Frier, "Exploring Flow-Lenia Universes with a
Curiosity-driven AI Scientist" (arXiv 2505.15998v4), equations 1 to 12. Their program was not
available to read; this is written from the paper's equations, on top of the step already
checked in flowlenia.py. Where the paper is silent, the choice made here is marked PROPOSAL.

One step, per world:
  U_j  = sum_i P_i(x) G_i(K_i * A_c0(i)) [c1(i) = j]         affinity of channel j          (eq. 3)
  F_j  = (1 - a) grad U_j - a grad A_sum, a = clip((A_sum / theta)^2, 0, 1)                 (eq. 2)
  A'   = each cell's matter moves to x + dt F and is dropped as a small square: only moved, never made.
  V    = sum_i Q_i(x) G_i(...)                                how well a rule likes its spot  (eq. 8)
  rule = the cell keeps the rule of ONE sender, drawn with weight exp(beta x matter sent x V)  (eq. 7)
  now and then a square of the world has its rules nudged at random: a mutation              (eq. 9)

A rule ("genome") is a row of numbers: P (weights of the kernels) and Q (weights used only to
negotiate). The map G says which row each cell carries, so a rule is identical wherever it is
carried, which is what the evolutionary-activity measure counts.

Arrays: A (B, C, X, Y), G (B, X, Y). Pac-Man walls. Nothing here is declared alive.
"""
from __future__ import annotations

import subprocess
import zlib

import numpy as np

from .flowlenia import DT, OFFSETS, RANGES, REACH, SIGMA, sobel

try:                                         # SciPy is optional: same numbers, faster
    from scipy import fft as _fft
except Exception:                            # pragma: no cover
    _fft = np.fft

BETA = 100.                                  # the paper's value
THETA = (1., 3.)                             # PROPOSAL: range searched for the strength of diffusion (the earlier work uses 2)
MUT_RATE = (0., .05)                         # PROPOSAL: chance of one mutation per step, range searched
MUT_SIDE, MUT_SIGMA = 12, .15                # PROPOSAL: side of the mutated square, size of the nudge


def draw(rng, k=9, channels=3, genomes=4):
    """One universe's settings, drawn at random. A plain dict of arrays, so it can be saved and mutated."""
    u = lambda key, shape: rng.uniform(*RANGES[key], size=shape)
    return dict(R=u('R', ()), r=u('r', (k,)), m=u('m', (k,)), s=u('s', (k,)),
                a=u('a', (k, 3)), b=u('b', (k, 3)), w=u('w', (k, 3)),
                c0=rng.integers(0, channels, k), c1=rng.integers(0, channels, k),
                theta=rng.uniform(*THETA), rate=rng.uniform(*MUT_RATE),
                P=rng.uniform(0, 1, (genomes, k)), Q=rng.uniform(0, 1, (genomes, k)),
                seed=int(rng.integers(0, 2 ** 31)))


_BOUNDS = dict(RANGES, theta=THETA, rate=MUT_RATE, P=(0., 1.), Q=(0., 1.))


def mutate(rng, s, scale=.1, rewire=.1):
    """A neighbour of the settings s: every number nudged by Gaussian noise (the paper's operator),
    each kernel's channels redrawn with a small chance. PROPOSAL: scale and rewire."""
    out = {}
    for key, v in s.items():
        if key in _BOUNDS:
            lo, hi = _BOUNDS[key]
            out[key] = np.clip(v + rng.normal(0, scale * (hi - lo), np.shape(v)), lo, hi)
        elif key in ('c0', 'c1'):
            channels = int(max(s['c0'].max(), s['c1'].max())) + 1
            out[key] = np.where(rng.random(v.shape) < rewire, rng.integers(0, max(channels, 3), v.shape), v)
        else:
            out[key] = int(rng.integers(0, 2 ** 31))
    return out


def kernels_hat(R, r, a, b, w, size):
    """rfft2 of each normalised kernel: (K, X, Y//2+1). Same shape of kernel as flowlenia.kernels_hat."""
    mid = size // 2
    g = np.mgrid[-mid:size - mid, -mid:size - mid]
    D = np.sqrt((g ** 2).sum(axis=0))[None] / ((R + 15) * r)[:, None, None]
    rings = (b[:, None, None, :] * np.exp(-(D[..., None] - a[:, None, None, :]) ** 2 / w[:, None, None, :])).sum(-1)
    kern = .5 * (np.tanh(-(D - 1) * 10 / 2) + 1) * rings
    kern = kern / kern.sum(axis=(1, 2), keepdims=True)
    return _fft.rfft2(np.fft.fftshift(kern, axes=(1, 2)), axes=(1, 2))


class Universes:
    """B universes of the same size, stepped together."""

    def __init__(self, settings, size=64, channels=3, tiles=1, mixing='negotiation'):
        self.settings, self.size, self.C, self.mixing = settings, size, channels, mixing
        self.B, self.K = len(settings), len(settings[0]['r'])
        st = lambda key: np.stack([np.asarray(s[key]) for s in settings])
        self.fK = np.stack([kernels_hat(s['R'], s['r'], s['a'], s['b'], s['w'], size) for s in settings])
        self.m, self.s = st('m')[:, :, None, None], st('s')[:, :, None, None]
        self.c0 = st('c0')
        self.to = np.eye(channels)[st('c1')]                                   # (B, K, C)
        self.theta, self.rate = st('theta'), st('rate')
        self.rngs = [np.random.default_rng(s['seed']) for s in settings]
        self.A = np.zeros((self.B, channels, size, size))
        self.G = np.zeros((self.B, size, size), dtype=np.int64)
        # the table of rules: one row per genome, all worlds together; owner says whose it is
        self.P = np.concatenate([np.asarray(s['P'], float) for s in settings])
        self.Q = np.concatenate([np.asarray(s['Q'], float) for s in settings])
        self.owner = np.concatenate([np.full(len(s['P']), i) for i, s in enumerate(settings)])
        self.parent = np.full(len(self.P), -1)
        self.tick = 0
        idx = np.arange(size)
        self.pos = np.stack(np.meshgrid(idx, idx, indexing='ij'), axis=-1) + .5
        first = np.concatenate([[0], np.cumsum([len(s['P']) for s in settings])])
        for i, s in enumerate(settings):
            self._seed(i, first[i], len(s['P']), tiles)
        self._ea_prev, self.ea = self.shares(), np.zeros(self.B)

    def _seed(self, i, first, genomes, tiles):
        """PROPOSAL (the paper does not give its start): squares of random matter, one genome each,
        on a grid; `tiles` repeats the same start side by side, as the paper does to scale up."""
        rng = np.random.default_rng(self.settings[i]['seed'] + 1)
        base = self.size // tiles
        per = int(np.ceil(np.sqrt(genomes)))
        cell = base // per
        side = max(4, int(cell * .62))
        matter = rng.uniform(0, 1, (genomes, self.C, side, side))
        self.G[i] = first
        for g in range(genomes):
            x0, y0 = (g // per) * cell + (cell - side) // 2, (g % per) * cell + (cell - side) // 2
            for tx in range(tiles):
                for ty in range(tiles):
                    sl = (slice(tx * base + x0, tx * base + x0 + side), slice(ty * base + y0, ty * base + y0 + side))
                    self.A[(i, slice(None)) + sl] = matter[g]
                    self.G[(i,) + sl] = first + g

    # ---------- one step
    def fields(self):
        """(U, V): U (B, C, X, Y) the affinity per channel, V (B, X, Y) the negotiating affinity."""
        n = self.size
        fA = _fft.rfft2(self.A, axes=(2, 3))
        src = np.take_along_axis(fA, self.c0[:, :, None, None], axis=1)                      # (B, K, X, Yf)
        Uk = _fft.irfft2(self.fK * src, s=(n, n), axes=(2, 3))
        Gk = np.exp(-((Uk - self.m) / self.s) ** 2 / 2) * 2 - 1                              # (B, K, X, Y)
        P = np.moveaxis(self.P[self.G], -1, 1)                                               # (B, K, X, Y)
        U = np.einsum('bkxy,bkc->bcxy', P * Gk, self.to)
        V = (np.moveaxis(self.Q[self.G], -1, 1) * Gk).sum(axis=1)
        return U, V

    def flow(self, U):
        total = self.A.sum(axis=1)
        alpha = np.clip((total / self.theta[:, None, None]) ** 2, 0, 1)[:, None, :, :, None]
        return np.clip(sobel(U) * (1 - alpha) - sobel(total)[:, None] * alpha, -REACH, REACH)

    def step(self):
        A, n = self.A, self.size
        U, V = self.fields()
        mu = self.pos + np.clip(DT * self.flow(U), -REACH, REACH)                            # (B, C, X, Y, 2)
        total = A.sum(axis=1)
        newA = np.zeros_like(A)
        best = np.full(total.shape, -np.inf)
        pick = np.full(total.shape, -1)
        noise = np.stack([r.gumbel(size=(len(OFFSETS), n, n)) for r in self.rngs], axis=1)   # (25, B, X, Y)
        for i, (dx, dy) in enumerate(OFFSETS):
            d = np.abs(self.pos - np.roll(mu, (dx, dy), axis=(2, 3)))
            d = np.minimum(d, n - d)
            area = np.prod(np.clip(.5 - d + SIGMA, 0, min(1, 2 * SIGMA)), axis=-1) / (4 * SIGMA ** 2)
            part = np.roll(A, (dx, dy), axis=(2, 3)) * area                                  # (B, C, X, Y)
            newA += part
            sent = part.sum(axis=1)
            if self.mixing == 'negotiation':
                score = BETA * sent * np.roll(V, (dx, dy), axis=(1, 2))
            else:                                                                            # 'stochastic': the older rule
                score = np.log(np.maximum(sent, 1e-300))
            score = np.where(sent > 0, score + noise[i], -np.inf)                            # PROPOSAL: only cells that sent matter can win
            win = score > best
            best = np.where(win, score, best)
            pick = np.where(win, i, pick)
        off = np.array(OFFSETS)[np.maximum(pick, 0)]
        bi, xi, yi = np.indices(total.shape)
        self.G = np.where(pick >= 0, self.G[bi, (xi - off[..., 0]) % n, (yi - off[..., 1]) % n], self.G)
        self.A = newA
        self.tick += 1
        for b in range(self.B):
            if self.rate[b] > 0 and self.rngs[b].random() < self.rate[b]:
                self.mutation(b)
        return self.A

    def mutation(self, b, side=MUT_SIDE, sigma=MUT_SIGMA):
        """A square of world b: every rule found there becomes a new, nudged rule."""
        rng, n = self.rngs[b], self.size
        x, y = rng.integers(0, n, 2)
        xs, ys = np.arange(x, x + side) % n, np.arange(y, y + side) % n
        patch = self.G[b][np.ix_(xs, ys)]
        old, inv = np.unique(patch, return_inverse=True)
        eP, eQ = rng.normal(0, sigma, self.K), rng.normal(0, sigma, self.K)
        new = len(self.P) + np.arange(len(old))
        self.P = np.concatenate([self.P, self.P[old] + eP])
        self.Q = np.concatenate([self.Q, self.Q[old] + eQ])
        self.owner = np.concatenate([self.owner, np.full(len(old), b)])
        self.parent = np.concatenate([self.parent, old])
        self.G[b][np.ix_(xs, ys)] = new[inv].reshape(patch.shape)

    # ---------- measures
    def mass(self):
        return self.A.sum(axis=(1, 2, 3))

    def shares(self):
        """Share of each world's matter carried by each rule: one number per row of the table."""
        m = np.bincount(self.G.ravel(), weights=self.A.sum(axis=1).ravel(), minlength=len(self.P))
        return m / self.mass()[self.owner]

    def sample_activity(self):
        """Non-neutral evolutionary activity (eq. 10-11), added up at each call: per world, the sum
        over rules of (rise of its share since the last call) squared."""
        p = self.shares()
        prev = np.zeros(len(p))
        prev[:len(self._ea_prev)] = self._ea_prev
        self.ea += np.bincount(self.owner, weights=np.maximum(p - prev, 0) ** 2, minlength=self.B)
        self._ea_prev = p
        return self.ea

    def entropy(self, side):
        """Entropy of where the matter is, seen on a side x side grid, divided by its largest
        possible value: 1 = spread evenly, 0 = all in one square (eq. 12, normalised: PROPOSAL)."""
        f = self.size // side
        t = self.A.sum(axis=1).reshape(self.B, side, f, side, f).sum(axis=(2, 4)).reshape(self.B, -1)
        p = t / t.sum(axis=1, keepdims=True)
        return -(p * np.log(np.where(p > 0, p, 1))).sum(axis=1) / np.log(side * side)

    def living_rules(self, share=.01):
        """How many rules each carry at least `share` of their world's matter."""
        return np.bincount(self.owner, weights=self.shares() >= share, minlength=self.B).astype(int)

    # ---------- pictures
    def matter_rgb(self, b):
        """The three channels as red, green, blue."""
        a = np.clip(self.A[b, :3], 0, 1)
        if a.shape[0] < 3:
            a = np.concatenate([a, np.zeros((3 - a.shape[0],) + a.shape[1:])])
        return (np.moveaxis(a, 0, -1) * 255).astype(np.uint8)

    def rule_rgb(self, b, palette=None):
        """Colour = which rule the matter carries (close rules, close colours); brightness = how much matter."""
        col = colours(self.P) if palette is None else palette(self.P)
        light = np.clip(self.A[b].sum(axis=0), 0, 1) ** .55
        return (col[self.G[b]] * light[..., None] * 255).astype(np.uint8)


_PROJ = np.random.default_rng(2505).normal(size=(64, 3))


def colours(P):
    """A fixed map from a rule's numbers to a bright colour: the same rule always gets the same colour."""
    v = (P - .5) @ _PROJ[:P.shape[1]] * 1.6
    hue = (np.arctan2(v[:, 1], v[:, 0]) / (2 * np.pi)) % 1
    sat = .55 + .45 / (1 + np.exp(-v[:, 2]))
    k = (np.array([5., 3., 1.])[None] + hue[:, None] * 6) % 6
    return 1 - sat[:, None] * np.clip(np.minimum(k, 4 - k), 0, 1)


def mp4_size(frames, fps=20):
    """Bytes of the frames once encoded as MP4 (the paper's measure). None if ffmpeg is not there."""
    h, w = frames[0].shape[:2]
    try:
        out = subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}',
                              '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-f', 'mp4',
                              '-movflags', 'frag_keyframe+empty_moov', '-'],
                             input=b''.join(f.tobytes() for f in frames), capture_output=True, check=True)
        return len(out.stdout)
    except Exception:
        return None


def zlib_size(frames):
    """Stand-in when ffmpeg is missing: bytes of the frames once compressed with zlib."""
    return len(zlib.compress(b''.join(f.tobytes() for f in frames), 6))
