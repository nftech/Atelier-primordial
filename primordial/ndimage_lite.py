"""The few image tools the body measures need, without scipy (1.25.12).

scipy is optional in the Atelier (requirements.txt): the engine and the sealed studies use NumPy's Fourier transform,
and a computer without scipy must still run everything. The measures of bodies, membranes and enclosed pieces
(organites.py) and two kits used scipy.ndimage; on a computer without it they failed with « No module named scipy ».
`ndimage` here is scipy.ndimage when it is there, and these NumPy versions when it is not: label (faces touching,
no wrap), find_objects, binary_fill_holes, distance_transform_cdt (taxicab), gaussian_filter (faces joining, as
mode='wrap'). They give the same results as scipy's on what the Atelier asks of them (tests/test_ndimage_lite.py).
"""
import numpy as np


def _faces(shape):
    return [(ax, s) for ax in range(len(shape)) for s in (1, -1)]


def _shift_closed(a, ax, s, fill):
    """a moved by one cell along ax (s = ±1), nothing coming round: the edge gets `fill`."""
    out = np.roll(a, s, axis=ax)
    edge = [slice(None)] * a.ndim
    edge[ax] = 0 if s == 1 else -1
    out[tuple(edge)] = fill
    return out


class Lite:
    @staticmethod
    def label(mask):
        """(labels 1..n, n) of the pieces of a boolean array, faces touching, nothing wrapping; numbered in the order
        of their first cell, as scipy does."""
        mask = np.asarray(mask, bool)
        lab = np.where(mask, np.arange(1, mask.size + 1).reshape(mask.shape), 0)
        while True:
            before = lab
            for ax, s in _faces(mask.shape):
                lab = np.where(mask, np.maximum(lab, _shift_closed(lab, ax, s, 0)), 0)
            if np.array_equal(lab, before):
                break
        flat = lab.ravel()
        firsts = {}
        for i in np.flatnonzero(flat):
            firsts.setdefault(int(flat[i]), len(firsts) + 1)
        if not firsts:
            return np.zeros(mask.shape, np.int32), 0
        keys = np.array(list(firsts.keys()))
        table = np.zeros(int(flat.max()) + 1, np.int32)
        table[keys] = np.array(list(firsts.values()), np.int32)
        return table[lab], len(firsts)

    @staticmethod
    def find_objects(lab):
        """[slices] of the box of each label 1..max (None for a label with no cell)."""
        lab = np.asarray(lab)
        n = int(lab.max()) if lab.size else 0
        out = [None] * n
        idx = np.nonzero(lab)
        if not len(idx[0]):
            return out
        vals = lab[idx]
        lo = np.full((n + 1, lab.ndim), np.iinfo(np.int64).max)
        hi = np.full((n + 1, lab.ndim), -1)
        for d in range(lab.ndim):
            np.minimum.at(lo[:, d], vals, idx[d])
            np.maximum.at(hi[:, d], vals, idx[d])
        for k in range(1, n + 1):
            if hi[k, 0] >= 0:
                out[k - 1] = tuple(slice(int(lo[k, d]), int(hi[k, d]) + 1) for d in range(lab.ndim))
        return out

    @staticmethod
    def binary_fill_holes(mask):
        """The mask with every empty pocket that does not reach the edge filled."""
        mask = np.asarray(mask, bool)
        outside = np.zeros(mask.shape, bool)
        for ax in range(mask.ndim):
            for i in (0, -1):
                edge = [slice(None)] * mask.ndim
                edge[ax] = i
                outside[tuple(edge)] = ~mask[tuple(edge)]
        while True:                                   # the outside grows through empty cells, faces touching
            grown = outside.copy()
            for ax, s in _faces(mask.shape):
                grown |= _shift_closed(outside, ax, s, False)
            grown &= ~mask
            if np.array_equal(grown, outside):
                return ~outside
            outside = grown

    @staticmethod
    def distance_transform_cdt(mask, metric='taxicab'):
        """For each cell of the mask, how many steps (faces touching) to the nearest cell outside it; 0 outside.
        Cells beyond the edge do not count as outside (as scipy: pad the mask to make the edge outside)."""
        mask = np.asarray(mask, bool)
        d = np.where(mask, -1, 0).astype(np.int64)
        k = 0
        while (d < 0).any():
            k += 1
            front = d == k - 1
            near = np.zeros(mask.shape, bool)
            for ax, s in _faces(mask.shape):
                near |= _shift_closed(front, ax, s, False)
            new = near & (d < 0)
            if not new.any():
                d[d < 0] = k                          # no outside reachable at all
                break
            d[new] = k
        return d

    @staticmethod
    def binary_dilation(a, iterations=1, mask=None):
        """The cells of `a` grown by one cell (faces touching, nothing wrapping) `iterations` times, kept within `mask`."""
        out = np.asarray(a, bool).copy()
        for _ in range(int(iterations)):
            grown = out.copy()
            for ax, s in _faces(out.shape):
                grown |= _shift_closed(out, ax, s, False)
            out = grown if mask is None else grown & np.asarray(mask, bool) | out
        return out

    @staticmethod
    def gaussian_filter(a, sigma, mode='wrap', truncate=4.):
        """A Gaussian blur, faces joining (mode 'wrap' only)."""
        a = np.asarray(a, float)
        r = int(truncate * float(sigma) + .5)
        x = np.arange(-r, r + 1)
        w = np.exp(-.5 * (x / float(sigma)) ** 2)
        w /= w.sum()
        out = a
        for ax in range(a.ndim):
            out = sum(wi * np.roll(out, int(-xi), axis=ax) for xi, wi in zip(x, w))
        return out


try:
    from scipy import ndimage  # noqa: F401
    HAS_SCIPY = True
except ImportError:
    ndimage = Lite()
    HAS_SCIPY = False
