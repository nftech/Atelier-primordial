"""Open space for Rouxel Lenia+ (exploratory, toward Atelier primordial 1.23).

A world with no walls, computed only around one body.

The sealed engine (primordial/univers3d.py) runs unchanged, in a wrapped box of side B. After every step:
  1. Edge: the outer `margin` cells of the box are reset to the medium. What was there, minus the medium,
     is counted per channel as matter that left (`left`). With medium 0 the edge absorbs; with a medium the
     box sits in an endless bath of fixed density.
  2. Follow: the box is shifted by whole cells so the followed body sits in the middle. A whole-cell shift
     of a wrapped grid is exact, so the engine sees nothing. The shift is added to `origin`, the position of
     the box in an unbounded virtual world.

The body followed is the largest connected piece above `body_frac` of the densest cell (not the centre of all
matter, so a bud or a fog does not drag the box). Its position in the virtual world is `position()`.

Valid while the body plus the kernel reach on both sides fits in the box: `clearance()` = B - extent - 2 R
must stay above 0, otherwise the body could sense its own image across the wrapped box. The run reports the
smallest clearance seen.

Nothing in the engine is changed; this file only moves arrays and resets the edge.
"""
import numpy as np
from scipy import ndimage

SPATIAL = ('A', 'G', 'F', 'H', 'Tf', 'Th', 'S')          # every per-cell array of a Universe


class OpenSpace:
    def __init__(self, u, medium=(0., 0., 0.), margin=2, body_frac=0.05):
        self.u = u; self.B = u.A.shape[1]; self.margin = margin; self.body_frac = body_frac
        self.medium = np.asarray(medium, float)
        self.R = float(u.settings['R']) if hasattr(u, 'settings') and 'R' in u.settings else float(getattr(u, 'R', 0) or 0)
        self.edge = np.ones((self.B,) * 3, bool); m = margin; self.edge[m:-m, m:-m, m:-m] = False
        self.origin = np.zeros(3, int)                    # virtual coordinates of box cell (0, 0, 0)
        self.left = np.zeros(3)                           # matter per channel that left through the edge
        self.min_clearance = np.inf; self.t = 0
        if self.medium.any():
            u.A[:, ~self.edge] = np.maximum(u.A[:, ~self.edge], 0)
            u.A[:, self.edge] = self.medium[:, None]
        self.follow()

    # --- the followed body
    def body(self):
        T = self.u.A.sum(0) - self.medium.sum()
        lab, n = ndimage.label(T > self.body_frac * T.max())
        if n == 0: return None
        sizes = ndimage.sum(T, lab, range(1, n + 1))
        return lab == (1 + int(np.argmax(sizes)))

    def centre(self, mask):
        T = np.clip(self.u.A.sum(0) - self.medium.sum(), 0, None) * mask
        idx = np.indices(T.shape).reshape(3, -1)
        return (idx * T.ravel()).sum(1) / T.sum()

    def extent(self, mask):
        return max(int(mask.any(axis=tuple(j for j in range(3) if j != a)).sum()) for a in range(3))

    def follow(self):
        mask = self.body()
        if mask is None: return
        c = self.centre(mask); sh = np.round(self.B // 2 - c).astype(int)
        if sh.any():
            for name in SPATIAL:
                a = getattr(self.u, name, None)
                if isinstance(a, np.ndarray) and a.shape[-3:] == (self.B,) * 3:
                    a[...] = np.roll(a, tuple(sh), axis=(-3, -2, -1))
            self.origin -= sh
        self.min_clearance = min(self.min_clearance, self.B - self.extent(mask) - 2 * self.R)

    # --- one step
    def step(self):
        self.u.step(); self.t += 1
        A = self.u.A
        self.left += A[:, self.edge].sum(1) - self.medium * int(self.edge.sum())
        A[:, self.edge] = self.medium[:, None]
        self.follow()

    def position(self):
        mask = self.body()
        return None if mask is None else self.origin + self.centre(mask)

    def body_matter(self):
        mask = self.body()
        return np.zeros(3) if mask is None else np.clip(self.u.A[:, mask] - self.medium[:, None], 0, None).sum(1)

    # --- copy and restore, for experiments that branch from one state
    def save(self):
        return dict({n: getattr(self.u, n).copy() for n in SPATIAL if isinstance(getattr(self.u, n, None), np.ndarray)},
                    origin=self.origin.copy(), left=self.left.copy(), t=self.t, rng=self.u.rng.bit_generator.state)

    def restore(self, st):
        for n in SPATIAL:
            if n in st: getattr(self.u, n)[...] = st[n]
        self.origin = st['origin'].copy(); self.left = st['left'].copy(); self.t = st['t']
        self.u.rng.bit_generator.state = st['rng']
