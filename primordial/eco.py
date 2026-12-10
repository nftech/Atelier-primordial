"""One engine for every model: populations sharing one 3D world.

A world is a cube with a terrain (density 0..1, heat, gas). Its walls are
Pac-Man walls by default: what leaves by one face comes back by the opposite
one, on the three axes (wrap=False gives dead walls: nothing outside). In it
live populations, each stepped by its own model:

  bays   binary cells, rule 5766 or 4555 (Conway carried to 3D by Bays)
  lenia  one of Chan's creatures with its own kernel, growth and time step
  flow   matter that is only moved, never made (face transport on a mean tension)
  chem   A + 2B -> 3B, B -> W, W -> A (conventional closed mass)
  amino  a soup of the 20 amino acids that wander, join into chains and are cut again (see amino.py)

What ties them together is one rule, the same for every model: a population
reads its neighbourhood in a weighted sum of all the matter there,

    sensed_k = own density + coupling x sum over the others of (their weight x their density)
                           + terrain_weight x (terrain density)

through its own neighbourhood (26 neighbours for Bays, its kernel for Lenia and
flow). coupling = 0: kinds pass through each other; 1: matter is matter. A
population's weight says how much the others feel it (0: they do not; it still
feels them). The amino soup starts at weight 0: it is thin and everywhere, and
at weight 1 it floods every count.
Full rock (density >= 0.99) is closed to every population. With erosion on,
terrain next to any matter is eaten and becomes heat or gas.

These couplings are proposals, not the owner's decisions. Every step reads the
previous state only. Nothing is declared alive.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np

from . import amino as amino_mod
from . import bays as bays_mod
from . import kernels as K
from . import lenia
from .world import BAYS_RULES, DEFAULTS, ERODE_RATE, HEAT_PER_MASS, InvariantError, structures

KINDS = ('bays', 'lenia', 'flow', 'chem', 'amino')
PALETTE = ((255, 190, 60), (235, 80, 200), (80, 220, 230), (120, 220, 120), (240, 110, 60), (150, 140, 255),
           (250, 240, 120), (255, 150, 180), (120, 180, 255), (200, 255, 160))
MAX_SIDE, MAX_POPS = 128, 10


@dataclass(frozen=True)
class Pop:
    name: str
    kind: str
    colour: tuple
    params: dict = field(default_factory=dict)       # bays: rule · lenia: creature · flow, chem: engine parameters


@lru_cache(maxsize=6)
def _khat(padded, R, b, kn):
    return K._fft.rfftn(np.fft.ifftshift(lenia.kernel(padded, R, b, kn)), **K._KW)


def n26(a, wrap=False):
    return K.neighbours26(a, float, wrap)


class Eco:
    def __init__(self, side=64, terrain='none', coupling=1., terrain_weight=0., erode=0, rng_seed=1, wrap=True):
        if not 16 <= side <= MAX_SIDE or side % 2 or terrain not in ('none', 'structures') or erode not in (0, 1, 2):
            raise ValueError('configuration')
        self.shape = (side,) * 3
        self.coupling = float(np.clip(coupling, 0, 1))
        self.terrain_weight = float(np.clip(terrain_weight, 0, 1))
        self.erode = erode
        self.wrap = bool(wrap)
        self.terrain = terrain
        self.rng = np.random.default_rng(rng_seed)
        solid, heat = structures(side) if terrain == 'structures' else (np.zeros(self.shape), np.full(self.shape, 25.))
        self.pops = []
        self.weights = []                            # how much the others feel each population
        self.state = dict(tick=0, solid=solid, heat=heat, gas=np.zeros(self.shape), fields=[])
        self.log = []                                # (tick, [mass per population], terrain mass, heat sum, gas sum)
        self.error = None
        self.outside = None                          # matter of another engine sharing the cube (felt, not exchanged)
        self._record()

    # ---------- reading
    @staticmethod
    def density_of(pop, f):
        if pop.kind == 'amino':
            return f.occupancy()                     # one residue = one full voxel of matter
        return f[1] if pop.kind == 'chem' else f     # for the chemistry, what the others meet is B

    def densities(self, state=None):
        st = state or self.state
        return [self.density_of(p, f) for p, f in zip(self.pops, st['fields'])]

    def masses(self, state=None):
        st = state or self.state
        return [float(len(f.typ)) if p.kind == 'amino' else float(sum(x.sum() for x in f)) if p.kind == 'chem' else float(f.sum())
                for p, f in zip(self.pops, st['fields'])]

    def chains(self, state=None):
        """For each amino population: (bonds, longest chain, residues in chains of 3 or more)."""
        out = {}
        for k, (p, f) in enumerate(zip(self.pops, (state or self.state)['fields'])):
            if p.kind == 'amino':
                length = f.chains()[1]
                out[k] = (f.bonds(), int(length.max()) if len(length) else 0, int((length >= 3).sum()))
        return out

    def _record(self):
        st = self.state
        self.log.append((st['tick'], self.masses(), float(st['solid'].sum()), float(st['heat'].sum()), float(st['gas'].sum())))

    # ---------- adding populations (interventions from outside)
    def _colour(self):
        return PALETTE[len(self.pops) % len(PALETTE)]

    def _occupied(self):
        st = self.state
        taken = st['solid'] >= .5                   # light terrain can be shared; dense terrain is left alone
        for p, d in zip(self.pops, self.densities()):
            if p.kind != 'amino':                    # the soup is thin and everywhere: it does not reserve room
                taken |= d > .02
        return taken

    def _place(self, taken, size, clear=2, tries=400):
        """A random box of `size` (z, y, x) with nothing in it or within `clear` voxels; None when there is no room."""
        n = self.shape[0]
        for _ in range(tries):
            if any(s + 2 * clear >= n for s in size):
                return None
            start = [int(self.rng.integers(clear, n - s - clear)) for s in size]
            box = tuple(slice(a - clear, a + s + clear) for a, s in zip(start, size))
            if not taken[box].any():
                taken[box] = True
                return tuple(slice(a, a + s) for a, s in zip(start, size))
        return None

    def _add(self, pop, fld):
        if len(self.pops) >= MAX_POPS:
            raise ValueError(f'au plus {MAX_POPS} populations')
        self.pops.append(pop)
        self.weights.append(0. if pop.kind == 'amino' else 1.)
        self.state = {**self.state, 'fields': self.state['fields'] + [fld]}
        self.log = []
        self._record()
        return pop

    def add_bays(self, rule=0, gliders=10, soups=2, soup_side=7, soup_density=.3):
        a = np.zeros(self.shape)
        taken = self._occupied()
        kinds = bays_mod.orientations()
        placed = [0, 0]
        for _ in range(gliders if rule == 0 else 0):
            box = self._place(taken, (5, 5, 5))
            if box is None:
                break
            cells = kinds[int(self.rng.integers(len(kinds)))] + np.array([box[2].start + 2, box[1].start + 2, box[0].start + 2])
            a[cells[:, 2], cells[:, 1], cells[:, 0]] = 1
            placed[0] += 1
        for _ in range(soups):
            box = self._place(taken, (soup_side,) * 3)
            if box is None:
                break
            a[box] = self.rng.random(a[box].shape) < soup_density
            placed[1] += 1
        if (soups or (gliders and rule == 0)) and not any(placed):   # asked for some, none found room: no empty population
            raise ValueError('pas de place pour la vie de Bays dans ce monde')
        name = f"Bays {'5766' if rule == 0 else '4555'} · {placed[0]} planeur(s), {placed[1]} soupe(s)"
        return self._add(Pop(name, 'bays', self._colour(), dict(rule=int(rule))), a)

    def add_chan(self, creature, copies=1):
        if creature.dim != 3:
            raise ValueError('une créature 3D de Chan')
        a = np.zeros(self.shape)
        taken = self._occupied()
        placed = 0
        for _ in range(copies):
            one = creature.cells
            for _ in range(int(self.rng.integers(0, 4))):
                axes = self.rng.choice(3, 2, replace=False)
                one = np.rot90(one, axes=tuple(int(x) for x in axes))
            box = self._place(taken, one.shape, clear=max(2, creature.R // 3))
            if box is None:
                break
            a[box] = one
            placed += 1
        if not placed:
            raise ValueError(f'pas de place pour {creature.label} dans ce monde')
        return self._add(Pop(f'Chan · {creature.name or creature.code} × {placed}', 'lenia', self._colour(), dict(creature=creature)), a)

    def _balls(self, count, radius=5, amplitude=.85):
        a = np.zeros(self.shape)
        taken = self._occupied()
        g = np.indices((2 * radius + 1,) * 3) - radius
        ball = np.exp(-(g ** 2).sum(axis=0) / 7.)
        ball[ball < .04] = 0
        placed = 0
        for _ in range(count):
            box = self._place(taken, ball.shape)
            if box is None:
                break
            a[box] = amplitude * ball
            placed += 1
        return a, placed

    def add_flow(self, blobs=3):
        a, placed = self._balls(blobs)
        return self._add(Pop(f'Matière conservative × {placed}', 'flow', self._colour(), dict(DEFAULTS)), a)

    def add_amino(self, residues=5000, params=None):
        taken = self._occupied() | (self.state['solid'] >= K.SOLID)
        free = np.flatnonzero(~taken.ravel())
        residues = min(residues, len(free) // 4)
        soup = amino_mod.new_soup(self.shape, residues, np.where(taken, 1., 0.), self.rng)
        return self._add(Pop(f'Acides aminés × {residues}', 'amino', (255, 235, 120), dict(params=params or amino_mod.Params())), soup)

    def add_chem(self, seeds=3):
        b, placed = self._balls(seeds, amplitude=.45)
        a = np.where(self.state['solid'] < K.SOLID, np.maximum(0, 1 - self.state['solid'] - b), 0.)
        return self._add(Pop(f'Chimie A+2B→3B × {placed} graine(s)', 'chem', self._colour(), dict(DEFAULTS)), (a, b, np.zeros(self.shape)))

    # ---------- one generation
    def step(self):
        st = self.state
        S, heat, gas = st['solid'], st['heat'], st['gas']
        open_ = S < K.SOLID
        c, wt, wrap = self.coupling, self.terrain_weight, self.wrap
        D = self.densities(st)
        W = list(self.weights)
        total = sum(w * d for w, d in zip(W, D) if w) if any(W) else np.zeros(self.shape)   # what the others feel
        if self.outside is not None:                 # another engine's matter in the same cube: felt like any other
            total = total + self.outside
        own = [1 - c * w for w in W]                 # sensed_k = own[k] x D[k] + c x total
        new = [None] * len(self.pops)

        lenias = [k for k, p in enumerate(self.pops) if p.kind == 'lenia']
        if lenias:                                   # one padded size for all: zero outside the cube, no wrap-around
            reach = max(self.pops[k].params['creature'].R for k in lenias)
            padded = self.shape if wrap else tuple(K._fast(n + reach) for n in self.shape)   # Pac-Man walls: no padding, as in Chan's own worlds
            shared = K._fft.rfftn(c * total + wt * S, padded, **K._KW) if (c > 0 or wt > 0) else 0.
            for k in lenias:
                cr = self.pops[k].params['creature']
                src = shared + own[k] * K._fft.rfftn(D[k], padded, **K._KW) if own[k] else shared
                U = K._fft.irfftn(src * _khat(padded, cr.R, cr.b, cr.kn), padded, **K._KW)[:self.shape[0], :self.shape[1], :self.shape[2]]
                new[k] = np.clip(D[k] + lenia._GROWTH[cr.gn](U, cr.m, cr.s) / cr.T, 0, 1) * open_

        terrain_count = n26(S, wrap) if wt > 0 and S.any() else None
        for k, p in enumerate(self.pops):
            if p.kind == 'bays':
                occ = D[k] >= .5
                n = n26(own[k] * occ + c * total, wrap) if c > 0 else K.neighbours26(occ, wrap=wrap).astype(float)
                if terrain_count is not None:        # terrain weighs in only next to something: alone it starts nothing
                    n = np.where(n > 0, n + wt * terrain_count, n)
                n = np.floor(n + .5)
                (b0, b1), (s0, s1) = BAYS_RULES[p.params['rule']]
                new[k] = (open_ & np.where(occ, (n >= s0) & (n <= s1), (n >= b0) & (n <= b1))).astype(float)
            elif p.kind == 'flow':
                a, q = D[k], p.params
                sensed = own[k] * a + c * total + wt * S
                alpha = np.clip((a / q['theta']) ** 2, 0, 1)
                out = K.transfer(a, S, alpha * a - (1 - alpha) * K.affinity(sensed, S, q, wrap), q['mob'], wrap=wrap)
                if abs(out.sum() - a.sum()) > 1e-9 * max(1., a.sum()):
                    raise InvariantError(f'{p.name} : masse non conservée')
                new[k] = out
            elif p.kind == 'amino':
                new[k] = amino_mod.step(st['fields'][k], S, heat, self.rng, p.params['params'], wrap)
                if new[k].water != new[k].bonds():
                    raise InvariantError(f'{p.name} : eau et liaisons ne correspondent plus')
            elif p.kind == 'chem':
                q = p.params
                a, b, w = [K.transfer(x, S, x, q['mob'] * m, wrap=wrap) for x, m in zip(st['fields'][k], (.6, .24, .4))]
                rate = .3 + .7 * np.clip((heat - 10) / 50, 0, 1)
                r = np.minimum(a, q['dt'] * rate * a * b * b) * open_
                d = np.minimum(b, q['dt'] * (q['feed'] + q['kill']) * b) * open_
                back = np.minimum(w, q['dt'] * q['feed'] * w) * open_
                out = (a - r + back, b + r - d, w + d - back)
                before = sum(x.sum() for x in st['fields'][k])
                if abs(sum(x.sum() for x in out) - before) > 1e-9 * max(1., before):
                    raise InvariantError(f'{p.name} : masse non conservée')
                new[k] = out

        if gas.any():
            gas = K.transfer(gas, S * .8, gas, .08, wrap=wrap)
        if self.erode and S.any() and D:             # what is eaten becomes heat, or gas, on the spot
            eaten = np.minimum(S, ERODE_RATE * n26(np.clip(total, 0, 1), wrap) / 26.)
            before = float(S.sum() + gas.sum())
            S = S - eaten
            if self.erode == 1:
                heat = heat + HEAT_PER_MASS * eaten
            else:
                gas = gas + eaten
                if abs(S.sum() + gas.sum() - before) > 1e-9 * max(1., before):
                    raise InvariantError('terrain + gaz non conservé')
        for f in new:
            for x in (() if isinstance(f, amino_mod.Soup) else f if isinstance(f, tuple) else (f,)):
                if not np.isfinite(x).all() or x.min() < -K.RESIDUE:
                    raise InvariantError('valeur non finie ou négative')
        self.state = dict(tick=st['tick'] + 1, solid=S, heat=heat, gas=gas, fields=new)   # one swap: readers never see half a step
        self._record()
        return self.state

    def advance(self, steps, should_stop=lambda: False):
        done = 0
        while done < steps and not should_stop():
            try:
                self.step()
            except (ArithmeticError, ValueError) as e:      # the last valid state stays
                self.error = str(e)
                break
            done += 1
        return done


def memory(side, pops):
    """Bytes a world of this side with these population kinds needs, counted high."""
    v = side ** 3 * 8
    fields = 3 + sum(3 if k == 'chem' else 1 for k in pops)
    work = 6 + (26 if any(k in ('flow', 'chem') for k in pops) else 0) + (2 if 'amino' in pops else 0)
    if 'lenia' in pops:
        work += 8 + 3 * pops.count('lenia')          # padded transforms and one kernel transform per creature kind
    return int(v * (2 * fields + work) + side ** 3 * 8)


def preset(side=96, rng_seed=7, wrap=True):
    """A ready mixed ecosystem: terrain structures, Bays life, three kinds of Chan creatures, conservative matter."""
    e = Eco(side, 'structures', coupling=.25, terrain_weight=0., erode=2, rng_seed=rng_seed, wrap=wrap)
    scale = (side / 96) ** 3
    e.add_bays(0, gliders=max(6, round(60 * scale)), soups=max(2, round(10 * scale)))
    for code, n in (('4Gu2s', 3), ('1Sp1l', 2), ('3Gu2t', 2)):
        try:
            e.add_chan(lenia.find(3, code), max(1, round(n * scale)))
        except ValueError:
            pass
    e.add_flow(max(2, round(4 * scale)))
    e.add_amino(max(2000, round(20000 * scale)))
    return e
