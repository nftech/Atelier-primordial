"""Lenia as published by Bert Wang-Chak Chan, in 2D and 3D: the baseline.

Written from the definitions of his reference program (LeniaND.py, MIT):
kernel made of concentric shells with peaks b, a kernel core, a growth mapping,
time step 1/T, values clipped to [0, 1], and a world that wraps around (torus).
His creatures are read from his own files, copied unchanged in data/chan/.

This is the witness to compare ours with. It does not conserve mass, and
nothing in it is declared alive.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

import numpy as np

from .kernels import _KW, _fft

DATA = Path(__file__).parent / 'data' / 'chan'
FILES = {2: 'animals.json', 3: 'animals3D.json'}
_DELIMS = ('$', '%')


def _value(token):
    if token in '.b':
        return 0
    if token == 'o':
        return 255
    if len(token) == 1:
        return ord(token) - ord('A') + 1
    return (ord(token[0]) - ord('p')) * 24 + (ord(token[1]) - ord('A') + 25)


def decode(cells, dim):
    """A creature's run-length text to an array ([y, x] or [z, y, x]), values 0..1."""
    stacks = [[] for _ in range(dim)]
    last = count = ''
    for ch in cells.rstrip('!') + _DELIMS[dim - 2]:
        if ch.isdigit():
            count += ch
        elif ch in 'pqrstuvwxy@':
            last = ch
        else:
            token = last + ch
            n = int(count) if count else 1
            if token in _DELIMS[:dim - 1]:
                for d in range(_DELIMS.index(token) + 1):
                    stacks[d + 1].append(stacks[d])
                    stacks[d + 1].extend([[]] * (n - 1))
                    stacks[d] = []
            else:
                stacks[0].extend([_value(token) / 255] * n)
            last = count = ''
    nested = stacks[dim - 1]
    if dim == 2:
        nested = [nested]
    shape = (len(nested), max(len(p) for p in nested), max((len(r) for p in nested for r in p), default=0))
    out = np.zeros(shape)
    for k, plane in enumerate(nested):
        for j, row in enumerate(plane):
            out[k, j, :len(row)] = row
    return out[0] if dim == 2 else out


@dataclass(frozen=True)
class Creature:
    dim: int
    code: str
    name: str
    R: int
    T: int
    b: tuple
    m: float
    s: float
    kn: int
    gn: int
    cells: np.ndarray

    @property
    def label(self):
        return f'{self.name or "(sans nom)"} [{self.code}]'


@lru_cache(maxsize=2)
def catalogue(dim):
    """Every creature of Chan's file that carries cells, in file order."""
    out = []
    for a in json.loads((DATA / FILES[dim]).read_text(encoding='utf-8')):
        if 'cells' in a and 'params' in a:
            p = a['params']
            b = tuple(float(Fraction(x)) for x in str(p['b']).split(','))
            cells = decode(a['cells'], dim)
            if cells.size:
                out.append(Creature(dim, a.get('code', ''), a.get('name', ''), int(p['R']), int(p['T']), b, float(p['m']),
                                    float(p['s']), int(p.get('kn', 1)), int(p.get('gn', 1)), cells))
    return tuple(out)


def find(dim, code_or_name):
    for c in catalogue(dim):
        if code_or_name in (c.code, c.name):
            return c
    raise KeyError(code_or_name)


# Chan numbers kernel cores and growth mappings from 1; in his program 1 is the polynomial pair
# (his table index is kn - 1 over polynomial, exponential, step, staircase). Every creature of the
# two files uses kn = 1 and gn = 1.
_CORE = {
    1: lambda r: (4 * r * (1 - r)) ** 4,                                 # polynomial
    2: lambda r: np.exp(4 - 1 / np.maximum(r * (1 - r), 1e-12)),         # exponential bump
    3: lambda r: ((r >= .25) & (r <= .75)).astype(float),                # step
    4: lambda r: ((r >= .25) & (r <= .75)) + (r < .25) * .5,             # staircase (Life)
}
_GROWTH = {
    1: lambda u, m, s: np.maximum(0, 1 - (u - m) ** 2 / (9 * s * s)) ** 4 * 2 - 1,
    2: lambda u, m, s: np.exp(-(u - m) ** 2 / (2 * s * s)) * 2 - 1,
    3: lambda u, m, s: (np.abs(u - m) <= s) * 2. - 1,
}


def kernel(shape, R, b, kn=1):
    """Normalised kernel centred on the grid's middle (as in the reference)."""
    grids = np.ogrid[tuple(slice(0, n) for n in shape)]
    D = np.sqrt(sum(((g - n // 2) / R) ** 2 for g, n in zip(grids, shape)))
    B = len(b)
    Br = B * D
    peak = np.asarray(b)[np.minimum(np.floor(Br).astype(int), B - 1)]
    k = (D < 1) * _CORE[kn](np.minimum(Br % 1, 1)) * peak
    return k / k.sum()


class World:
    """One Lenia world on a torus. step() replaces the field; mass is read, never forced."""

    def __init__(self, creature, shape, at=None, scale=1, copies=1, rng_seed=1):
        self.c = creature
        self.shape = tuple(shape)
        self.dt = 1 / creature.T
        cells = creature.cells
        if scale > 1:                                   # the reference zooms creatures the same way (R scales too)
            for ax in range(cells.ndim):
                cells = np.repeat(cells, scale, axis=ax)
        if any(c > n for c, n in zip(cells.shape, self.shape)):
            raise ValueError('monde plus petit que le motif')
        self.R = creature.R * scale
        self.A = np.zeros(self.shape)
        self.copies = 1
        if copies > 1:
            self.copies = self._scatter(cells, copies, rng_seed)
        else:
            start = [(n - c) // 2 for n, c in zip(self.shape, cells.shape)] if at is None else list(at)
            self.A[tuple(slice(s, s + c) for s, c in zip(start, cells.shape))] = cells
        k = kernel(self.shape, self.R, creature.b, creature.kn)
        self._khat = _fft.rfftn(np.fft.ifftshift(k), **_KW)
        self.gen = 0
        self.potential = np.zeros(self.shape)
        self.growth = np.zeros(self.shape)

    def _scatter(self, cells, copies, rng_seed):
        """An ecosystem of one kind: copies at random places, each turned or mirrored at random, with a gap of half a
        radius between them (the world wraps around). Returns how many found room."""
        rng = np.random.default_rng(rng_seed)
        taken = np.zeros(self.shape, bool)
        gap = max(1, self.R // 2)
        placed = 0
        for _ in range(copies * 30):
            if placed == copies:
                break
            one = cells
            for _ in range(int(rng.integers(0, 4))):
                axes = rng.choice(one.ndim, 2, replace=False)
                one = np.rot90(one, axes=tuple(int(a) for a in axes))
            if rng.random() < .5:
                one = np.flip(one, axis=int(rng.integers(0, one.ndim)))
            start = [int(rng.integers(0, n)) for n in self.shape]
            idx = np.ix_(*[np.arange(s - gap, s + c + gap) % n for s, c, n in zip(start, one.shape, self.shape)])
            if taken[idx].any():
                continue
            taken[idx] = True
            self.A[np.ix_(*[np.arange(s, s + c) % n for s, c, n in zip(start, one.shape, self.shape)])] = one
            placed += 1
        return placed

    def step(self):
        c = self.c
        self.potential = _fft.irfftn(_fft.rfftn(self.A, **_KW) * self._khat, self.shape, **_KW)
        self.growth = _GROWTH[c.gn](self.potential, c.m, c.s)
        self.A = np.clip(self.A + self.dt * self.growth, 0, 1)
        self.gen += 1
        return self.A

    def mass(self):
        return float(self.A.sum())

    def centre(self):
        """Mass centre on the torus (circular mean per axis), in array order; None when empty."""
        total = self.A.sum()
        if total <= 0:
            return None
        out = []
        for ax, n in enumerate(self.shape):
            w = self.A.sum(axis=tuple(i for i in range(self.A.ndim) if i != ax))
            ang = np.arange(n) * 2 * np.pi / n
            out.append(float(np.arctan2((w * np.sin(ang)).sum(), (w * np.cos(ang)).sum()) % (2 * np.pi) * n / (2 * np.pi)))
        return tuple(out)


def focus(A, centre, margin=3):
    """The field re-centred on the mass centre (the world wraps) and cropped to a
    square or cube that just holds everything above 5 % of the peak. Display only."""
    if centre is None or A.max() <= 0:
        return A
    mid = [n // 2 for n in A.shape]
    B = np.roll(A, [m - int(round(c)) for m, c in zip(mid, centre)], axis=tuple(range(A.ndim)))
    idx = np.argwhere(B > .05 * B.max())
    half = int(max(np.abs(idx - np.array(mid)).max() + margin, 4))
    if any(half >= m for m in mid):
        return B
    return B[tuple(slice(m - half, m + half + 1) for m in mid)]


def travel(a, b, shape):
    """Shortest displacement from centre a to centre b on the torus."""
    return tuple(((y - x + n / 2) % n) - n / 2 for x, y, n in zip(a, b, shape))


def survey(creature, steps=200, margin=3, size=None):
    """Run one creature alone and measure, without judging: mass at start, lowest,
    highest and at the end, how far the mass centre went, and how it ended."""
    side = size or max(max(creature.cells.shape) + 2 * margin * creature.R, 4 * creature.R)
    if size is None and 'membranome' in creature.name.lower():
        side = max(creature.cells.shape)        # a membrane spans its world and joins itself across the edges
    side = int(min(side, 160 if creature.dim == 3 else 512))
    w = World(creature, (side,) * creature.dim)
    start, last = w.centre(), w.centre()
    m0 = w.mass()
    lo = hi = m0
    path = np.zeros(creature.dim)
    for _ in range(steps):
        w.step()
        m = w.mass()
        lo, hi = min(lo, m), max(hi, m)
        if m <= 0 or m > .5 * w.A.size:
            break
        now = w.centre()
        path += travel(last, now, w.shape)
        last = now
    m = w.mass()
    end = 'vide' if m <= 0 else 'envahit le monde' if m > .5 * w.A.size else 'présent'
    return dict(code=creature.code, name=creature.name, dim=creature.dim, R=creature.R, side=side, steps=w.gen, end=end,
                mass_start=m0, mass_min=lo, mass_max=hi, mass_end=m, travel=float(np.linalg.norm(path)),
                travel_in_R=float(np.linalg.norm(path) / creature.R))
