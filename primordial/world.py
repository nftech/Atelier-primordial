"""World state as immutable snapshots, and one pure step: old -> new.

A snapshot never changes once made (its arrays are read-only), so it can be
shared between the compute thread, the screen and the history at no cost;
fields a step does not touch are shared between snapshots, not copied.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, replace
from functools import cached_property
from types import MappingProxyType
from typing import Mapping
from uuid import uuid4

import numpy as np

from . import kernels as K

FIELDS = ('a', 'b', 'w', 'gas', 'water', 'solid', 'heat')
MODES = ('bays', 'lenia', 'flowrt', 'flow', 'chem')
TERRAINS = ('marsh', 'fault', 'sea', 'open', 'structures')
SEEDS = ('ring', 'pair', 'ball')
CONSERVATIVE = ('flowrt', 'flow', 'chem')
DEFAULTS = dict(mu=.23, sigma=.065, dt=.12, mob=.18, theta=1., feed=.023, kill=.055, storm=0., rule=0., contact=1., erode=0., wrap=0.)
LEGACY = ('mu', 'sigma', 'dt', 'mob', 'theta', 'feed', 'kill', 'storm')     # the parameters of 0.3
# Bays only. rule: 0 = B6/S5-7 (5766), 1 = B5/S4-5 (4555).
# contact, how life meets the terrain: 0 = it does not (terrain ignored), 1 = full rock is closed to cells,
# 2 = as 1, and the terrain's density also counts in the neighbour sum (rounded to the nearest whole number),
# 3 = as 2, but only where at least one neighbour is a live cell (terrain alone starts nothing).
# erode, a first proposal for "what is destroyed becomes matter or heat" (owner, 1 December): each step a terrain
# voxel loses ERODE_RATE x (live neighbours / 26) of density. 0 = terrain is never eaten, 1 = what it loses becomes
# heat on the spot (HEAT_PER_MASS degrees per unit), 2 = it becomes gas on the spot (terrain + gas is then conserved).
BAYS_RULES = {0: ((6, 6), (5, 7)), 1: ((5, 5), (4, 5))}
ERODE_RATE, HEAT_PER_MASS = .5, 40.
# wrap, every engine: 0 = nothing beyond the walls, 1 = Pac-Man walls (leave by one face, come back by the opposite one).
MAX_SIDE = 256


class InvariantError(ArithmeticError):
    """A step broke a declared invariant; the new state is not committed."""


def frozen(a):
    a = np.ascontiguousarray(a, dtype=np.float64)
    if a.flags.writeable:
        a.setflags(write=False)
    return a


@dataclass(frozen=True, eq=False)
class Snapshot:
    fields: Mapping[str, np.ndarray]
    mode: str = 'flowrt'
    terrain: str = 'open'
    tick: int = 0
    params: Mapping[str, float] | None = None
    run_id: str = ''
    parent: str = ''                      # digest of the state this run branched from

    def __post_init__(self):
        object.__setattr__(self, 'fields', MappingProxyType({k: frozen(self.fields[k]) for k in FIELDS}))
        object.__setattr__(self, 'params', MappingProxyType({k: float((self.params or DEFAULTS).get(k, DEFAULTS[k])) for k in DEFAULTS}))
        if not self.run_id:
            object.__setattr__(self, 'run_id', uuid4().hex[:12])

    @property
    def shape(self):
        return self.fields['a'].shape

    def matter(self):
        return ('a', 'b', 'w') if self.mode == 'chem' else ('a',)

    def mass(self):
        return float(sum(self.fields[k].sum() for k in self.matter()))

    def gas(self):
        return float(self.fields['gas'].sum())

    @cached_property
    def digest(self):
        """Content fingerprint: what a pointer must match to be resolvable."""
        h = hashlib.sha256()
        shown = sorted((k, v) for k, v in self.params.items() if k in LEGACY or v != DEFAULTS[k])   # 0.3 fingerprints still hold
        h.update(json.dumps([self.mode, self.terrain, self.tick, list(self.shape), shown]).encode())
        for k in FIELDS:
            h.update(self.fields[k].tobytes())
        return h.hexdigest()

    def with_fields(self, **changes):
        return replace(self, fields={**self.fields, **changes})

    def validate(self):
        s = self.shape
        if self.mode not in MODES or self.terrain not in TERRAINS or len(s) != 3 or not all(1 <= n <= MAX_SIDE for n in s):
            raise ValueError('world')
        for k, v in self.fields.items():
            if v.shape != s or not np.isfinite(v).all() or v.min() < -K.RESIDUE:
                raise ValueError(f'field {k}')
        if any(self.fields[k].max() > 1 for k in ('solid', 'water')):
            raise ValueError('fraction')
        p = self.params
        if any(not np.isfinite(v) or v < 0 for v in p.values()) or min(p['sigma'], p['theta'], p['dt']) <= 0:
            raise ValueError('parameters')
        if not isinstance(self.tick, int) or self.tick < 0:
            raise ValueError('tick')
        if int(p['rule']) not in BAYS_RULES or p['rule'] % 1 or p['contact'] not in (0., 1., 2., 3.) or p['erode'] not in (0., 1., 2.) or p['wrap'] not in (0., 1.):
            raise ValueError('bays parameters')
        rock = self.fields['solid'] >= K.SOLID
        if self.mode == 'bays' and p['contact'] == 0:
            return self
        if any((self.fields[k][rock] > K.RESIDUE).any() for k in ('a', 'b', 'w')):
            raise ValueError('solid exclusion')
        return self


def new_world(n=24, mode='flowrt', terrain='marsh', params=None):
    """A starting scene. Coordinates scale with the side; 24 is the 0.2 fixture."""
    if not isinstance(n, int) or not 4 <= n <= MAX_SIDE or mode not in MODES or terrain not in TERRAINS:
        raise ValueError('configuration')
    z, y, x = np.indices((n, n, n))
    f = {k: np.zeros((n, n, n)) for k in FIELDS}
    X, Y, Z = (v * 24 / n for v in (x, y, z))
    if terrain == 'fault':
        f['solid'][:] = (X >= 11) & (X <= 12) & ~((Z >= 4) & (Z <= 7) & (Y >= 8) & (Y <= 15))
    if terrain == 'marsh':
        f['solid'][:] = Z < 3 + np.floor(1.5 * np.sin(X * .4) * np.cos(Y * .3))
    f['water'][:] = np.where(Z < 12, .85, .25) if terrain == 'marsh' else {'fault': .55, 'sea': .95, 'open': .7, 'structures': .6}[terrain]
    if terrain == 'marsh':
        f['heat'][:] = 25 + 15 * np.maximum(0, 1 - np.maximum(0, np.abs(X - 8) - 2) / 8)
    elif terrain == 'fault':
        f['heat'][:] = 25 + 35 * (1 - z / (n - 1))
    else:
        f['heat'][:] = 25
    if terrain == 'structures':
        f['solid'][:], f['heat'][:] = structures(n)
    f['gas'][:] = np.where(f['solid'] > K.SOLID, .15, .5)
    if mode == 'chem':
        f['a'][:] = 1 - f['solid']
    p = {**DEFAULTS, 'storm': .25 if terrain == 'marsh' else 0., **(params or {})}
    return Snapshot(f, mode, terrain, 0, p)


def structures(n, rng_seed=12345, kinds=('shells', 'plates', 'masses', 'points'), base_heat=25.):
    """A volume filled with terrain structures, the same for a given side:
    hollow shells and flat plates of one density each, masses whose density falls
    from the core outwards, and points of heat. Returns (density 0..1, heat).
    Conventional shapes; nothing here is a prediction."""
    rng = np.random.default_rng(rng_seed)
    z, y, x = np.indices((n, n, n))
    solid = np.zeros((n, n, n))
    heat = np.full((n, n, n), float(base_heat))
    count = max(2, round(n ** 3 / 60000))
    top = max(5, n // 8)
    for _ in range(count if 'shells' in kinds else 0):       # shells
        c, r, d = rng.integers(0, n, 3), rng.integers(4, top + 4), rng.uniform(.35, 1.)
        dist = np.sqrt((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2)
        solid = np.maximum(solid, d * (np.abs(dist - r) < .75))
    for i in range(count if 'plates' in kinds else 0):       # plates: faces along an axis, or diagonal
        c, half, d = rng.integers(0, n, 3), rng.integers(3, max(5, n // 6)), rng.uniform(.35, 1.)
        u = (x - c[0], y - c[1], z - c[2])
        ax = int(rng.integers(0, 3))
        normal = u[ax] if i % 2 else (u[ax] + u[(ax + 1) % 3]) / np.sqrt(2)
        inside = np.maximum.reduce([np.abs(v) for v in u]) <= half
        solid = np.maximum(solid, d * ((np.abs(normal) < .5) & inside))
    for _ in range(count if 'masses' in kinds else 0):       # masses of graded density
        c, sig = rng.integers(0, n, 3), rng.uniform(1.5, max(2.5, n / 20))
        r2 = (x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2
        g = np.exp(-r2 / (2 * sig * sig))
        solid = np.maximum(solid, np.where(g > .05, g, 0.))
    for _ in range(count if 'points' in kinds else 0):       # points of heat
        c = rng.integers(0, n, 3)
        heat += 40 * np.exp(-((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2) / 18.)
    return np.clip(solid, 0, 1), heat


def seed(s, kind='ring', center=None):
    """Inject a synthetic shape (an outside intervention). Returns a new snapshot."""
    n = s.shape
    cx, cy, cz = center or (n[2] // 3, n[1] // 2, n[0] // 2)
    f = {k: s.fields[k].copy() for k in ('a', 'b', 'w')}
    solid = s.fields['solid']
    if s.mode == 'bays':
        for dz in (0, 1):
            for dx, dy in ((1, 0), (2, 1), (0, 2), (1, 2), (2, 2)):
                x, y, z = cx + dx - 1, cy + dy - 1, cz + dz
                if 0 <= z < n[0] and 0 <= y < n[1] and 0 <= x < n[2] and (solid[z, y, x] < K.SOLID or not s.params['contact']):
                    f['a'][z, y, x] = 1
        return s.with_fields(a=f['a'])
    z, y, x = np.indices(n)
    x, y, z = x - cx, y - cy, z - cz
    if kind == 'ring':
        v = np.exp(-((np.hypot(x, y) - 3) ** 2 + z * z) / 2)
    elif kind == 'pair':
        v = np.maximum(np.exp(-((x - 2) ** 2 + y * y + z * z) / 4), np.exp(-((x + 2) ** 2 + y * y + z * z) / 4))
    elif kind == 'ball':
        v = np.exp(-(x * x + y * y + z * z) / 7)
    else:
        raise ValueError('seed')
    active = (v >= .04) & (np.maximum.reduce([abs(x), abs(y), abs(z)]) <= 5) & (solid < K.SOLID)
    if s.mode == 'chem':
        f['b'][active] = np.maximum(f['b'][active], .45 * v[active])
        f['a'][active] = np.maximum(0, 1 - f['b'][active] - f['w'][active])
        return s.with_fields(a=f['a'], b=f['b'])
    f['a'][active] = np.maximum(f['a'][active], .85 * v[active])
    return s.with_fields(a=f['a'])


def step(s):
    """One generation. Every sub-step reads the previous state (double buffer).

    Order of sub-steps (versioned with the app): matter, gas, storm every 30
    ticks. For the conservative modes the mass and the gas are checked; on a
    failure InvariantError is raised and the caller keeps the last valid state.
    """
    f, p = s.fields, s.params
    a, solid, water = f['a'], f['solid'], f['water']
    open_ = solid < K.SOLID
    wrap = bool(p['wrap'])
    new = {}
    if s.mode == 'bays':                 # 26 neighbours, dead outside; see DEFAULTS for rule and contact
        occ = a >= .5
        n = K.neighbours26(occ, wrap=wrap)
        if p['erode'] and solid.any():
            eaten = np.minimum(solid, ERODE_RATE * n / 26.)
            new['solid'] = solid - eaten
            if p['erode'] == 1:
                new['heat'] = f['heat'] + HEAT_PER_MASS * eaten
        if p['contact'] >= 2:            # the terrain's mass weighs in the count
            weighed = np.floor(n + K.neighbours26(solid, float, wrap) + .5).astype(np.int16)
            n = weighed if p['contact'] == 2 else np.where(n > 0, weighed, n)
        (b0, b1), (s0, s1) = BAYS_RULES[int(p['rule'])]
        free = open_ if p['contact'] else True
        new['a'] = (free & np.where(occ, (n >= s0) & (n <= s1), (n >= b0) & (n <= b1))).astype(float)
    elif s.mode == 'lenia':              # not conservative: a continuous witness
        new['a'] = np.where(open_, np.clip(a + p['dt'] * K.affinity(a, solid, p, wrap), 0, 1), 0.)
    elif s.mode == 'flowrt':             # adapted Flow-Lenia: affinity moves matter
        new['a'] = K.reintegrate(a, solid, K.affinity(a, solid, p, wrap), p, wrap)
    elif s.mode == 'flow':               # Baloo face transport on a mean tension
        alpha = np.clip((a / p['theta']) ** 2, 0, 1)
        new['a'] = K.transfer(a, solid, alpha * a - (1 - alpha) * K.affinity(a, solid, p, wrap), p['mob'], water, wrap)
    elif s.mode == 'chem':               # A+2B->3B, B->W, W->A: closed conventional mass
        a, b, v = [K.transfer(f[k], solid, f[k], p['mob'] * m, water, wrap) for k, m in zip(('a', 'b', 'w'), (.6, .24, .4))]
        k = .3 + .7 * np.clip((f['heat'] - 10) / 50, 0, 1)
        r = np.minimum(a, p['dt'] * k * a * b * b) * open_
        d = np.minimum(b, p['dt'] * (p['feed'] + p['kill']) * b) * open_
        back = np.minimum(v, p['dt'] * p['feed'] * v) * open_
        new.update(a=a - r + back, b=b + r - d, w=v + d - back)
    else:
        raise ValueError('mode')
    new['gas'] = K.transfer(f['gas'], solid * .8, f['gas'], .08, wrap=wrap)
    gas_in = 0.
    if s.mode == 'bays' and p['erode'] == 2 and 'solid' in new:
        new['gas'] = new['gas'] + eaten                  # matter is moved, not made: terrain + gas stays the same
        gas_in = float(eaten.sum())
    tick = s.tick + 1
    if p['storm'] > 0 and tick % 30 == 0 and s.mode in CONSERVATIVE:
        for k in s.matter()[:2]:
            new[k] = K.transfer(new.get(k, f[k]), solid, new.get(k, f[k]), p['storm'] * .25, water, wrap)
    out = replace(s, fields={**f, **new}, tick=tick)
    for k, v in new.items():
        if not np.isfinite(v).all() or v.min() < -K.RESIDUE:
            raise InvariantError(f'champ {k} : valeur non finie ou négative au pas {tick}')
    checks = [('gaz', s.gas() + gas_in, out.gas())]
    if s.mode in CONSERVATIVE:
        checks.append(('masse', s.mass(), out.mass()))
    for name, before, after in checks:
        if abs(after - before) > 1e-9 * max(1., abs(before)):
            raise InvariantError(f'{name} non conservé(e) au pas {tick} : {before!r} -> {after!r}')
    return out
