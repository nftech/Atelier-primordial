"""Speed, with NumPy only (1.5.0): the same step, computed on several cores.

NumPy lets go of Python's lock inside its Fourier transforms and its array arithmetic, so plain threads share
the work: the nine kernels are transformed side by side, and the 27 directions of the deposit in three groups.
The three groups are always the same three, merged in the same order: the result does not depend on how many
cores there are. Closed walls pad the cube after one side only (the wrap does the rest),
rounded up to a length the transform handles fast (PROPOSALS: the number of threads, the fast lengths).
"""
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np

try:
    from scipy import fft as _fft
except Exception:
    _fft = np.fft

THREADS = max(1, min(8, int(os.environ.get('PRIMORDIAL_FILS') or os.cpu_count() or 1)))
_pool = ThreadPoolExecutor(THREADS) if THREADS > 1 else None


def each(f, items):
    """[f(x) for x in items], side by side when there are cores for it."""
    items = list(items)
    if _pool is None or len(items) < 2:
        return [f(x) for x in items]
    return list(_pool.map(f, items))


def fast_len(n):
    """The smallest length >= n whose only factors are 2, 3, 5 and 7."""
    n = int(n)
    while True:
        m = n
        for p in (2, 3, 5, 7):
            while m % p == 0:
                m //= p
        if m == 1:
            return n
        n += 1


def padded(n, reach, closed):
    """The length to transform for a side of n cells: n when it wraps; with a closed wall, at least 2 x `reach`
    empty cells after it (the same gap as before 1.5.0, when `reach` cells were added on each side: the kernels'
    soft edge reaches a little past `reach`), rounded up to a fast length."""
    return fast_len(n + 2 * reach) if closed else n


def convolve(fK, A, c0):
    """Each kernel over its channel: irfftn(fK[k] * rfftn(A[c0[k]])), shape (K,) + A.shape[1:]."""
    shape = A.shape[1:]
    fA = each(lambda a: _fft.rfftn(a, axes=(0, 1, 2)), A)
    out = np.empty((len(fK),) + shape)

    def one(k):
        out[k] = _fft.irfftn(fK[k] * fA[c0[k]], s=shape, axes=(0, 1, 2))
    each(one, range(len(fK)))
    return out


def deposit(A, G, ws, V, luck, beta, S=None):
    """Move the matter and settle whose rule each cell takes. A (C, X, Y, Z); ws: for each axis, the three shares
    (one back, in place, one on); a cell takes the rule of the incoming matter with the best score
    beta * sent * V + luck. S: solid cells nothing enters. Returns (new A, new G)."""
    wx, wy, wz = ws
    solid = S is not None and bool(S.any())

    def group(i):
        newA = np.zeros_like(A)
        best = np.full(V.shape, -np.inf)
        newG = np.zeros_like(G)
        ax = A * wx[i]
        for j in range(3):
            axy = ax * wy[j]
            for k in range(3):
                part = axy * wz[k]                                             # what each cell sends that way
                shift = (i - 1, j - 1, k - 1)
                if solid and shift != (0, 0, 0):                               # into a wall: it stays where it was
                    stop = np.roll(S, (1 - i, 1 - j, 1 - k), axis=(0, 1, 2))
                    newA += part * stop
                    part = part * ~stop
                newA += np.roll(part, shift, axis=(1, 2, 3))
                sent = part.sum(axis=0)
                score = np.roll(np.where(sent > 0, beta * sent * V + luck, -np.inf), shift, axis=(0, 1, 2))
                win = score > best
                np.copyto(best, score, where=win)
                np.copyto(newG, np.roll(G, shift, axis=(0, 1, 2)), where=win)
        return newA, best, newG

    (newA, best, newG), *rest = each(group, range(3))
    newG = np.where(np.isfinite(best), newG, G)                                # a cell nothing reaches keeps its rule
    for a, b, g in rest:
        newA += a
        win = b > best
        np.copyto(best, b, where=win)
        np.copyto(newG, g, where=win)
    return newA, newG
