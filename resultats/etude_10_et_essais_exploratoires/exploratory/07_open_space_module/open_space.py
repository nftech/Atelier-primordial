"""Open space for Rouxel Lenia+ (exploratory, toward Atelier primordial 1.23). Version 2.

A world with no walls, computed only around one body.

The sealed engine (primordial/univers3d.py) runs unchanged, in a wrapped box of side B. After every step:
  1. Edge: the outer `margin` cells of the box are reset to the medium. What was there, minus the medium,
     is counted per channel in `left` (matter exchanged with the outside; positive = out).
  2. Follow: the box is shifted by whole cells so the followed body sits in the middle. A whole-cell shift
     of a wrapped grid is exact, so the engine sees nothing. The shift is added to `origin`, the position of
     the box in an unbounded virtual world. The cells that wrapped round to the front are set to the medium
     found at their new place in the virtual world.
  3. Grow (optional, needs `make`): if the clearance falls below `grow_below`, the box is rebuilt `grow_by`
     cells wider, with the old box in its middle and the medium all round it.

The medium is either 3 numbers (an endless uniform bath, 0 by default) or a map: a function
f(x, y, z) -> array (3, ...) giving the density of each channel at any point of the virtual world (whole-cell
coordinates). A map is fixed in the world: the body moves through it. Where the box has been, the map is
whatever the engine made of it; ahead of the body it is the map.

The body followed is the largest connected piece above `body_frac` of the densest cell, measured above the
medium (so a bud, a fog or the bath does not drag the box). Its position in the virtual world is `position()`.

Valid while the body plus the kernel reach on both sides fits in the box: `clearance` = B - extent - 2 R
must stay above 0, otherwise the body could sense its own image across the wrapped box. The run reports the
smallest clearance seen.

Nothing in the engine is changed; this file only moves arrays, resets the edge and rebuilds the box.
With a uniform medium and no growth it gives exactly the same numbers as version 1.
"""
import numpy as np
from scipy import ndimage

SPATIAL = ('A', 'G', 'F', 'H', 'Tf', 'Th', 'S')          # every per-cell array of a Universe
SIZED = ('n', 'fK', 'pad', 'closed')                   # attributes that depend on the box side


class OpenSpace:
    def __init__(self, u, medium=(0., 0., 0.), margin=2, body_frac=0.05, R=None, fill=False,
                 make=None, grow_below=None, grow_by=16, max_side=96):
        self.map = medium if callable(medium) else None
        self.uniform = None if self.map else np.asarray(medium, float)
        self.margin, self.body_frac = margin, body_frac
        self.make, self.grow_below, self.grow_by, self.max_side = make, grow_below, grow_by, max_side
        self.origin = np.zeros(3, int)                    # virtual coordinates of box cell (0, 0, 0)
        self.left = np.zeros(3)                           # matter per channel exchanged with the outside
        self.min_clearance = np.inf; self.t = 0; self.grown = []
        self._attach(u)
        self.R = float(R) if R is not None else float(u.settings.get('R', 0)) if isinstance(getattr(u, 'settings', None), dict) else 0.
        M = self.field()
        inside = ~self.edge
        if fill: u.A[:, inside] += M[:, inside]          # the world = the body plus the bath
        if self.map is not None or self.uniform.any():
            u.A[:, inside] = np.maximum(u.A[:, inside], 0)
            u.A[:, self.edge] = M[:, self.edge]
        self.follow()

    def _attach(self, u):
        self.u = u; self.B = u.A.shape[1]; m = self.margin
        self.edge = np.ones((self.B,) * 3, bool); self.edge[m:-m, m:-m, m:-m] = False
        self._cache = None

    # --- the medium
    def field(self, where=None):
        """Medium per channel over the whole box at the current origin, shape (3, B, B, B)."""
        if self.map is None:
            return np.broadcast_to(self.uniform[:, None, None, None], (3,) + (self.B,) * 3)
        key = (tuple(self.origin), self.B)
        if self._cache is None or self._cache[0] != key:
            g = np.arange(self.B)
            x, y, z = np.meshgrid(g + self.origin[0], g + self.origin[1], g + self.origin[2], indexing='ij')
            self._cache = (key, np.asarray(self.map(x, y, z), float))
        return self._cache[1]

    def _reset(self, mask):
        M = self.field(); A = self.u.A
        self.left += (A[:, mask] - M[:, mask]).sum(1)
        A[:, mask] = M[:, mask]

    # --- the followed body
    def body(self):
        T = self.u.A.sum(0) - self.field().sum(0)
        lab, n = ndimage.label(T > self.body_frac * T.max())
        if n == 0: return None
        sizes = ndimage.sum(T, lab, range(1, n + 1))
        return lab == (1 + int(np.argmax(sizes)))

    def centre(self, mask):
        T = np.clip(self.u.A.sum(0) - self.field().sum(0), 0, None) * mask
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
            entered = np.zeros((self.B,) * 3, bool)       # cells that wrapped round to the front
            for ax, s in enumerate(sh):
                sl = [slice(None)] * 3
                if s > 0: sl[ax] = slice(0, s)
                elif s < 0: sl[ax] = slice(self.B + s, self.B)
                else: continue
                entered[tuple(sl)] = True
            self._reset(entered)                          # uniform medium: changes nothing (they were edge)
            mask = np.roll(mask, tuple(sh), axis=(0, 1, 2))
        self.clearance = self.B - self.extent(mask) - 2 * self.R
        self.min_clearance = min(self.min_clearance, self.clearance)

    # --- a wider box
    def grow(self, by=None):
        by = by or self.grow_by; old = self.u; B2 = self.B + by; o = by // 2
        new = self.make(B2)
        for k, v in vars(old).items():
            if k in SPATIAL or k in SIZED: continue
            setattr(new, k, v)                            # rng, tick, genomes... carried over as they are
        self.origin = self.origin - o
        self._attach(new)
        M = self.field()
        for name in SPATIAL:
            a = getattr(old, name, None)
            if not isinstance(a, np.ndarray) or a.shape[-3:] != (old.A.shape[1],) * 3: continue
            if name == 'A':
                big = np.array(M, copy=True)
            else:
                big = np.zeros(a.shape[:-3] + (B2,) * 3, a.dtype); big[...] = a[..., 0, 0, 0]   # the edge value
            big[..., o:o + a.shape[-1], o:o + a.shape[-1], o:o + a.shape[-1]] = a
            getattr(new, name)[...] = big
        self.grown.append((self.t, B2))

    # --- one step
    def step(self):
        self.u.step(); self.t += 1
        self._reset(self.edge)
        self.follow()
        if (self.make and self.grow_below is not None and getattr(self, 'clearance', np.inf) < self.grow_below
                and self.B + self.grow_by <= self.max_side):
            self.grow()

    def position(self):
        mask = self.body()
        return None if mask is None else self.origin + self.centre(mask)

    def body_matter(self):
        mask = self.body()
        return np.zeros(3) if mask is None else np.clip(self.u.A[:, mask] - self.field()[:, mask], 0, None).sum(1)

    def box_matter(self):
        return self.u.A.sum((1, 2, 3))

    # --- copy and restore, for experiments that branch from one state (same box side)
    def save(self):
        return dict({n: getattr(self.u, n).copy() for n in SPATIAL if isinstance(getattr(self.u, n, None), np.ndarray)},
                    origin=self.origin.copy(), left=self.left.copy(), t=self.t, rng=self.u.rng.bit_generator.state)

    def restore(self, st):
        if st['A'].shape[1] != self.B: raise ValueError('saved state has another box side')
        for n in SPATIAL:
            if n in st: getattr(self.u, n)[...] = st[n]
        self.origin = st['origin'].copy(); self.left = st['left'].copy(); self.t = st['t']
        self.u.rng.bit_generator.state = st['rng']; self._cache = None
