"""The shape of a world: what lies beyond a wall.

  closed     one cube, nothing beyond its walls
  pacman     one cube; leave by a face, come back by the opposite one (3D torus)
  tesseract  eight cubes, the walls of a 4D cube. Each cube touches six others;
             leaving a cube by a wall enters the neighbouring cube, turned by a
             quarter. The whole has no outside and no edge. Mass is conserved
             over the tesseract, not cube by cube.

Fields are always arrays [cube, i, j, k] (one cube for closed and pacman).
In the tesseract, cube number 2a + (1 if side > 0 else 0) is the wall of the
4D cube where coordinate a is at its low or high end; its three axes are the
other three 4D axes, in increasing order.

Around an edge of a cube only three cubes meet (not four as in flat space), so
there is nothing "diagonally across an edge": a neighbourhood stops there.
"""
from __future__ import annotations

from functools import cached_property, lru_cache

import numpy as np

from . import kernels as K

NAMES = ('closed', 'pacman', 'tesseract')


def axes_of(a):
    return [b for b in range(4) if b != a]


class Topology:
    def __init__(self, name, n):
        if name not in NAMES or n < 4:
            raise ValueError('topology')
        self.name, self.n = name, n
        self.cubes = 8 if name == 'tesseract' else 1
        self.shape = (self.cubes, n, n, n)
        self.wrap = name == 'pacman'

    # ---------- the tesseract's gluing
    def halo(self, F, g):
        """[cube, n+2g, ...]: each cube with g layers of what lies beyond each wall (zeros beyond edges)."""
        n = self.n
        if g > n:
            raise ValueError('voisinage plus grand que le cube')
        out = np.zeros((8,) + (n + 2 * g,) * 3, F.dtype)
        mid = slice(g, n + g)
        out[:, mid, mid, mid] = F
        for a in range(4):
            for s in (0, 1):
                cube = 2 * a + s
                for k, b in enumerate(axes_of(a)):
                    ka = axes_of(b).index(a)                       # where axis a sits in the neighbour
                    for t in (0, 1):
                        take = [slice(None)] * 3
                        take[ka] = slice(n - g, n) if s else slice(0, g)
                        slab = np.moveaxis(F[2 * b + t][tuple(take)], ka, k)
                        if s == t:
                            slab = np.flip(slab, axis=k)
                        put = [mid] * 3
                        put[k] = slice(n + g, n + 2 * g) if t else slice(0, g)
                        out[cube][tuple(put)] = slab
        return out

    @cached_property
    def nb6(self):
        """[voxels, 6] index of the face neighbour in each direction (-axis0, +axis0, -axis1, ...), -1 when none."""
        n, C = self.n, self.cubes
        idx = np.arange(C * n ** 3).reshape(self.shape)
        if self.name == 'tesseract':
            big = self.halo(idx + 1, 1) - 1                      # -1 where nothing
        else:
            big = np.pad(idx, ((0, 0), (1, 1), (1, 1), (1, 1)), mode='wrap' if self.wrap else 'constant', constant_values=-1)
        out = np.empty((idx.size, 6), np.int64)
        for d in range(6):
            sl = [slice(None), slice(1, n + 1), slice(1, n + 1), slice(1, n + 1)]
            sl[1 + d // 2] = slice(2, n + 2) if d % 2 else slice(0, n)
            out[:, d] = big[tuple(sl)].ravel()
        return out

    @cached_property
    def edges(self):
        """Each pair of face neighbours once, as two index arrays."""
        nb = self.nb6
        i = np.repeat(np.arange(len(nb)), 6)
        j = nb.ravel()
        keep = (j >= 0) & (i < j)
        return i[keep], j[keep]

    # ---------- what every model needs
    def count26(self, a, dtype=float):
        """Sum over the voxels that touch each voxel (26 in the open, fewer along a tesseract cube's edges)."""
        if self.name == 'tesseract':
            big = self.halo(np.asarray(a, dtype), 1)
            return np.stack([K.neighbours26(c, dtype)[1:-1, 1:-1, 1:-1] for c in big])
        return K.neighbours26(a[0], dtype, self.wrap)[None]

    def shell(self, a):
        """The lab's shell kernel (radius 3) summed around each voxel."""
        if self.name == 'tesseract':
            big = self.halo(a, 3)
            return np.stack([K.convolve_shell(c)[3:-3, 3:-3, 3:-3] for c in big])
        return K.convolve_shell(a[0], wrap=self.wrap)[None]

    def potential(self, a, creature):
        """Chan's kernel of this creature summed around each voxel."""
        from . import lenia
        R, n = creature.R, self.n
        if self.name == 'tesseract':
            big = self.halo(a, min(R, n))
            g = big.shape[1] - n >> 1
            return np.stack([_conv_closed(c, R, creature.b, creature.kn)[g:g + n, g:g + n, g:g + n] for c in big])
        if self.wrap:
            if n < 2 * R + 1:
                raise ValueError('monde trop petit pour cette créature')
            hat = _khat((n, n, n), R, creature.b, creature.kn)
            return K._fft.irfftn(K._fft.rfftn(a[0], **K._KW) * hat, (n, n, n), **K._KW)[None]
        return _conv_closed(a[0], R, creature.b, creature.kn)[None]

    def transfer(self, a, solid, potential, rate):
        """Face transport; what leaves a voxel reaches its neighbour, through walls too."""
        if self.name != 'tesseract':
            return K.transfer(a[0], solid[0], potential[0], rate, wrap=self.wrap)[None]
        i, j = self.edges
        A, S, P = a.ravel(), solid.ravel(), potential.ravel()
        if A.min() < -K.RESIDUE:
            raise ValueError('negative mass before transport')
        A = np.maximum(A, 0.)
        perm = (1 - S[i]) * (1 - S[j]) * (S[i] < K.SOLID) * (S[j] < K.SOLID)
        d = rate * perm * (P[i] - P[j])
        f = np.minimum(np.maximum(d, 0), A[i])
        b = np.minimum(np.maximum(-d, 0), A[j])
        outgoing = np.bincount(i, f, len(A)) + np.bincount(j, b, len(A))
        scale = np.ones_like(A)
        np.divide(A, outgoing, out=scale, where=outgoing > 0)
        scale = np.minimum(1, scale)
        net = f * scale[i] - b * scale[j]
        out = A - np.bincount(i, net, len(A)) + np.bincount(j, net, len(A))
        if out.min() < -K.RESIDUE:
            raise ArithmeticError('negative mass after transport')
        return np.maximum(out, 0.).reshape(a.shape)


@lru_cache(maxsize=8)
def _khat(shape, R, b, kn):
    from . import lenia
    return K._fft.rfftn(np.fft.ifftshift(lenia.kernel(shape, R, b, kn)), **K._KW)


def _conv_closed(a, R, b, kn):
    """Chan's kernel around each voxel of one cube, nothing outside it."""
    padded = tuple(K._fast(m + R) for m in a.shape)
    return K._fft.irfftn(K._fft.rfftn(a, padded, **K._KW) * _khat(padded, R, b, kn), padded, **K._KW)[:a.shape[0], :a.shape[1], :a.shape[2]]
