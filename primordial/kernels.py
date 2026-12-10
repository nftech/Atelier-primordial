"""Numerical kernels, NumPy only (SciPy's FFT is used when present, for speed).

Ported from the reference core of the 1 December transmission; same equations,
same conventions. They approximate the papers; they do not reproduce them.
"""
from functools import lru_cache
from itertools import product

import numpy as np

try:                                    # optional: threaded FFT
    from scipy import fft as _fft
    _KW = {'workers': -1}
    _fast = _fft.next_fast_len
except Exception:                       # pragma: no cover - depends on the PC
    from numpy import fft as _fft
    _KW = {}

    def _fast(n):
        while True:
            m = n
            for p in (2, 3, 5):
                while m % p == 0:
                    m //= p
            if m == 1:
                return n
            n += 1

SOLID = .99            # a voxel at or above this solid fraction is closed
RESIDUE = 1e-10        # negative rounding residue brought back to zero


@lru_cache(maxsize=8)
def shell(radius=3):
    """Radial shell kernel K >= 0, sum K = 1 (Lenia ring carried to 3D)."""
    z, y, x = np.indices((2 * radius + 1,) * 3) - radius
    r = np.sqrt(x * x + y * y + z * z) / radius
    k = np.exp(-.5 * ((r - .55) / .18) ** 2) * ((r <= 1) & (r > 0))
    return k / k.sum()


@lru_cache(maxsize=4)
def _shell_hat(padded, radius):
    k = np.zeros(padded)
    w = 2 * radius + 1
    k[:w, :w, :w] = shell(radius)
    return _fft.rfftn(np.roll(k, (-radius,) * 3, axis=(0, 1, 2)), **_KW)


@lru_cache(maxsize=4)
def _shell_hat_wrap(shape, radius):
    k = np.zeros(shape)
    w = 2 * radius + 1
    k[:w, :w, :w] = shell(radius)
    return _fft.rfftn(np.roll(k, (-radius,) * 3, axis=(0, 1, 2)), **_KW)


def convolve_shell(a, radius=3, wrap=False):
    """U(p) = sum_q K(q) a(p+q). Zero outside the volume, or, with wrap, the
    volume joins itself across each face (Pac-Man walls). O(V log V)."""
    if wrap:
        if min(a.shape) < 2 * radius + 1:
            raise ValueError('monde trop petit pour ce noyau')
        return _fft.irfftn(_fft.rfftn(a, **_KW) * _shell_hat_wrap(a.shape, radius), a.shape, **_KW)
    padded = tuple(_fast(n + radius) for n in a.shape)
    out = _fft.irfftn(_fft.rfftn(a, padded, **_KW) * _shell_hat(padded, radius), padded, **_KW)
    return out[:a.shape[0], :a.shape[1], :a.shape[2]]


def neighbours26(occupied, dtype=np.int16, wrap=False):
    """Sum over the 26 neighbours; nothing outside, or the opposite face with wrap.
    Exact for whole numbers; pass dtype=float to sum a density instead of a count."""
    n = occupied.shape
    if wrap:
        p = np.pad(np.asarray(occupied, dtype), 1, mode='wrap')
    else:
        p = np.zeros(tuple(s + 2 for s in n), dtype)
        p[1:-1, 1:-1, 1:-1] = occupied
    total = np.zeros(n, dtype)
    for dz, dy, dx in product(range(3), repeat=3):
        total += p[dz:dz + n[0], dy:dy + n[1], dx:dx + n[2]]
    return total - occupied


def affinity(a, solid, p, wrap=False):
    """Growth response G(K*A) = 2 exp(-(U-mu)^2 / (2 sigma^2)) - 1, zero in rock."""
    u = convolve_shell(a, wrap=wrap)
    return np.where(solid >= SOLID, 0., 2 * np.exp(-.5 * ((u - p['mu']) / p['sigma']) ** 2) - 1)


def pairs(shape, wrap=False):
    """Index pairs of face neighbours along each axis; with wrap, the last layer
    is also the neighbour of the first."""
    for ax in range(3):
        lo = [slice(None)] * 3
        hi = lo.copy()
        lo[ax] = slice(None, -1)
        hi[ax] = slice(1, None)
        yield tuple(lo), tuple(hi)
        if wrap and shape[ax] > 2:
            lo, hi = lo.copy(), hi.copy()
            lo[ax] = slice(-1, None)
            hi[ax] = slice(0, 1)
            yield tuple(lo), tuple(hi)


def transfer(a, solid, potential, rate, wet=None, wrap=False):
    """Simultaneous face flux; each source shares one outgoing mass budget.

    What leaves i reaches j: conservation comes from the fluxes, never from a
    global renormalisation afterwards.
    """
    if a.min() < -RESIDUE:
        raise ValueError('negative mass before transport')
    a = np.maximum(a, 0.)
    outgoing = np.zeros_like(a)
    edges = []
    for i, j in pairs(a.shape, wrap):
        perm = (1 - solid[i]) * (1 - solid[j]) * (solid[i] < SOLID) * (solid[j] < SOLID)
        if wet is not None:
            perm = perm * (.15 + .85 * (wet[i] + wet[j]) / 2)
        d = rate * perm * (potential[i] - potential[j])
        f = np.minimum(np.maximum(d, 0), a[i])
        b = np.minimum(np.maximum(-d, 0), a[j])
        outgoing[i] += f
        outgoing[j] += b
        edges.append((i, j, f, b))
    scale = np.ones_like(a)
    np.divide(a, outgoing, out=scale, where=outgoing > 0)
    scale = np.minimum(1, scale)
    delta = np.zeros_like(a)
    for i, j, f, b in edges:
        net = f * scale[i] - b * scale[j]
        delta[i] -= net
        delta[j] += net
    result = a + delta
    if result.min() < -RESIDUE:
        raise ArithmeticError('negative mass after transport')
    return np.maximum(result, 0.)


def gradient(a, solid, axis, wrap=False):
    if wrap:
        before, after = np.roll(a, 1, axis), np.roll(a, -1, axis)
        left = np.where(np.roll(solid, 1, axis) >= SOLID, a, before)
        right = np.where(np.roll(solid, -1, axis) >= SOLID, a, after)
        return (right - left) / 2
    left = a.copy()
    right = a.copy()
    lo, hi = list(pairs(a.shape))[axis]
    left[hi] = np.where(solid[lo] >= SOLID, a[hi], a[lo])
    right[lo] = np.where(solid[hi] >= SOLID, a[lo], a[hi])
    return (right - left) / 2


def reintegrate(a, solid, q, p, wrap=False):
    """Eight overlap weights of a shifted unit cube; blocked shares go back to
    their source. Diagonal corner crossing is allowed (as in atelier 0.2)."""
    alpha = np.clip((a / p['theta']) ** 2, 0, 1)
    coord = np.indices(a.shape)
    dest = coord + np.array([np.clip(p['mob'] * ((1 - alpha) * gradient(q, solid, i, wrap) - alpha * gradient(a, solid, i, wrap)), -.45, .45)
                             for i in range(3)])
    low = np.floor(dest).astype(np.intp)
    frac = dest - low
    src = np.arange(a.size).reshape(a.shape)
    result = np.zeros(a.size)
    for bits in product((0, 1), repeat=3):
        sel = np.array(bits)[:, None, None, None]
        d = low + sel
        weight = np.prod(np.where(sel, frac, 1 - frac), axis=0)
        if wrap:                                     # what leaves through a face comes back through the opposite one
            valid = np.ones(a.shape, bool)
            safe = tuple(d[k] % a.shape[k] for k in range(3))
        else:
            valid = np.logical_and.reduce([(d[k] >= 0) & (d[k] < a.shape[k]) for k in range(3)])
            safe = tuple(np.clip(d[k], 0, a.shape[k] - 1) for k in range(3))
        valid &= solid[safe] < SOLID
        ids = np.where(valid, np.ravel_multi_index(safe, a.shape), src)
        result += np.bincount(ids.ravel(), weights=(a * weight).ravel(), minlength=a.size)
    return result.reshape(a.shape)
