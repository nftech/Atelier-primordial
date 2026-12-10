"""The tesseract world: Baloo's four dimensions, top to bottom.

Baloo's matrix (baloo/matrice4d.py) has four poles, and a signed axis for each.
A tesseract has four dimensions and is bounded by eight cubes, two per
dimension. So the world is eight cubic territories, one per end of each axis:

    arts: tradition / experimentation      sciences: theorique / empirique
    savoirs: tacite / explicite            techniques: manuel / automatise

Walls are doors, Pac-Man style: each cube has six walls and each opens on one
of the six cubes of the three other poles (never on its opposite). Going
straight, one crosses four cubes and comes back. A wall between two poles
carries Baloo's primitive for that pair; crossing it one way is one of its two
derivatives.

Geometry: the territory (P, s) is the cube x_P = s of [-1, 1]^4; its three
array axes are the three other poles, in Baloo's order. Along an edge three
cubes meet instead of four, so a voxel there has fewer neighbours: that is the
curvature of the tesseract's skin, and the ghost voxels there are empty.

What crosses walls in this version: everything a population senses (the 26
neighbours of Bays, the kernels of Chan's creatures) and so the life that
grows from it. The amino-acid soups stay inside their cube for now.
The natures given to the eight territories are a proposal, not a decision.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import amino as amino_mod
from . import kernels as K
from . import lenia
from .baloo_parts import matrice4d as M
from .eco import PALETTE, Pop, _khat
from .world import BAYS_RULES, ERODE_RATE, HEAT_PER_MASS, InvariantError, structures
from . import bays as bays_mod

POLES = M.POLES
CELLS = tuple((p, s) for p in range(4) for s in (-1, 1))        # index 2 p + (s > 0)


def cell(p, s):
    return 2 * p + (s > 0)


def axes_of(p):
    """The pole carried by each array axis of a territory of pole p."""
    return [q for q in range(4) if q != p]


def name(c):
    p, s = CELLS[c]
    return f'{POLES[p]} · {M.POLARITY_AXES[POLES[p]][0 if s < 0 else 1]}'


def opposite(c):
    p, s = CELLS[c]
    return cell(p, -s)


def wall(c, d):
    """The wall between two neighbouring territories: (primitive, derivative when going from c to d)."""
    a, b = POLES[CELLS[c][0]], POLES[CELLS[d][0]]
    if a == b:
        raise ValueError('ces deux territoires ne se touchent pas')
    prim = next(k for k, v in M.PRIMITIVES.items() if set(v.pair) == {a, b})
    deriv = next(k for k, v in M.DERIVATIVES.items() if v.primitive == prim and v.input_poles == (a,) and v.output_poles == (b,))
    return prim, deriv


def step_out(c, index, axis, direction, n):
    """The voxel one step from `index` (array order) in territory c along `axis`: (territory, index).
    Inside the cube it is the plain neighbour; through a wall it is the voxel just behind the door."""
    i = list(index)
    i[axis] += direction
    if 0 <= i[axis] < n:
        return c, tuple(i)
    p, s = CELLS[c]
    q, t = axes_of(p)[axis], direction
    d = cell(q, t)
    coord = dict(zip(axes_of(p), index))                      # pole -> index, for the two shared poles
    coord[p] = n - 1 if s > 0 else 0                            # just behind the wall x_p = s
    return d, tuple(coord[r] for r in axes_of(q))


def slab(arrays, c, q, t, g):
    """The g layers beyond the wall x_q = t of territory c, nearest first: axes (depth, the two shared poles)."""
    p, s = CELLS[c]
    m = np.moveaxis(arrays[cell(q, t)], axes_of(q).index(p), 0)
    return m[::-1][:g] if s > 0 else m[:g]


def pad(arrays, c, g):
    """Territory c with g ghost layers from its six neighbours; edges and corners stay empty."""
    a = arrays[c]
    n = a.shape[0]
    if not 0 < g <= n:
        raise ValueError('épaisseur')
    out = np.zeros((n + 2 * g,) * 3 + a.shape[3:], a.dtype)
    out[g:g + n, g:g + n, g:g + n] = a
    for k, q in enumerate(axes_of(CELLS[c][0])):
        view = np.moveaxis(out, k, 0)
        view[g + n:, g:g + n, g:g + n] = slab(arrays, c, q, 1, g)
        view[:g, g:g + n, g:g + n] = slab(arrays, c, q, -1, g)[::-1]
    return out


def unfold(arrays, centre=0):
    """The eight territories laid out in 3D as the tesseract's net (the cross): the centre, its six neighbours
    around it, and its opposite beyond the neighbour at the far end of the first axis. Shape (4n, 3n, 3n, ...)."""
    a = arrays[centre]
    n = a.shape[0]
    cross = pad(arrays, centre, n)
    out = np.zeros((4 * n,) + cross.shape[1:], a.dtype)
    out[:3 * n] = cross
    out[3 * n:, n:2 * n, n:2 * n] = arrays[opposite(centre)][::-1]
    return out


def where_in_net(centre=0):
    """For each territory, the block (in units of the side) it occupies in unfold(): {territory: (i, j, k)}."""
    p, s = CELLS[centre]
    place = {centre: (1, 1, 1), opposite(centre): (3, 1, 1)}
    for k, q in enumerate(axes_of(p)):
        for t in (-1, 1):
            block = [1, 1, 1]
            block[k] += t
            place[cell(q, t)] = tuple(block)
    return place


# The proposal: eight territories that are not alike. Which terrain and which heat goes with which end of an
# axis is arbitrary here; it is the owner's to decide.
NATURES = (
    dict(kinds=('shells',), heat=25., wet=200, seed=11),                 # arts · tradition
    dict(kinds=('masses', 'points'), heat=35., wet=120, seed=12),        # arts · experimentation
    dict(kinds=(), heat=15., wet=0, seed=13),                            # sciences · theorique (bare and cold)
    dict(kinds=('plates',), heat=25., wet=200, seed=14),                 # sciences · empirique
    dict(kinds=('masses',), heat=30., wet=80, seed=15),                  # savoirs · tacite
    dict(kinds=('plates', 'shells'), heat=25., wet=300, seed=16),        # savoirs · explicite
    dict(kinds=('shells', 'masses', 'points'), heat=40., wet=160, seed=17),   # techniques · manuel
    dict(kinds=('plates', 'points'), heat=55., wet=240, seed=18),        # techniques · automatise (hot)
)


class Tesseract:
    def __init__(self, side=32, coupling=.25, terrain_weight=0., erode=2, rng_seed=1, doors=True):
        if not 16 <= side <= 96 or side % 2:
            raise ValueError('configuration')
        self.n = side
        self.shape = (side,) * 3
        self.coupling, self.terrain_weight, self.erode, self.doors = float(coupling), float(terrain_weight), erode, bool(doors)
        self.rng = np.random.default_rng(rng_seed)
        made = [structures(side, nat['seed'], nat['kinds'], nat['heat']) for nat in NATURES]
        self.pops, self.weights = [], []
        self.state = dict(tick=0, solid=[m[0] for m in made], heat=[m[1] for m in made],
                          gas=[np.zeros(self.shape) for _ in range(8)], fields=[])
        self.log, self.error = [], None
        self._record()

    # ---------- reading
    def density(self, k, st=None):
        f = (st or self.state)['fields'][k]
        return [x.occupancy() for x in f] if self.pops[k].kind == 'amino' else f

    def masses(self, st=None):
        """Per population, the mass in each of the eight territories."""
        st = st or self.state
        return [[float(len(x.typ)) if p.kind == 'amino' else float(x.sum()) for x in f] for p, f in zip(self.pops, st['fields'])]

    def _record(self):
        st = self.state
        self.log.append((st['tick'], self.masses(), [float(s.sum()) for s in st['solid']]))

    def _add(self, pop, fields):
        self.pops.append(pop)
        self.weights.append(0. if pop.kind == 'amino' else 1.)
        self.state = {**self.state, 'fields': self.state['fields'] + [fields]}
        self.log = []
        self._record()
        return pop

    def _free(self, c):
        taken = self.state['solid'][c] >= .5
        for k, p in enumerate(self.pops):
            if p.kind != 'amino':
                taken = taken | (self.state['fields'][k][c] > .02)
        return taken

    def _box(self, taken, size, clear=2, tries=300):
        n = self.n
        if any(s + 2 * clear >= n for s in size):
            return None
        for _ in range(tries):
            start = [int(self.rng.integers(clear, n - s - clear)) for s in size]
            box = tuple(slice(a - clear, a + s + clear) for a, s in zip(start, size))
            if not taken[box].any():
                taken[box] = True
                return tuple(slice(a, a + s) for a, s in zip(start, size))
        return None

    # ---------- populations
    def add_bays(self, rule=0, gliders=6, soups=2, where=range(8)):
        fields, kinds = [np.zeros(self.shape) for _ in range(8)], bays_mod.orientations()
        for c in where:
            taken = self._free(c)
            for _ in range(gliders if rule == 0 else 0):
                box = self._box(taken, (5, 5, 5))
                if box is None:
                    break
                cells = kinds[int(self.rng.integers(len(kinds)))] + np.array([box[2].start + 2, box[1].start + 2, box[0].start + 2])
                fields[c][cells[:, 2], cells[:, 1], cells[:, 0]] = 1
            for _ in range(soups):
                box = self._box(taken, (7, 7, 7))
                if box is None:
                    break
                fields[c][box] = self.rng.random((7, 7, 7)) < .3
        return self._add(Pop(f"Bays {'5766' if rule == 0 else '4555'}", 'bays', PALETTE[len(self.pops) % len(PALETTE)], dict(rule=int(rule))), fields)

    def add_chan(self, creature, where=(0,), copies=1):
        if 2 * creature.R > self.n:
            raise ValueError(f'{creature.label} : rayon {creature.R}, il faut un côté d’au moins {2 * creature.R}')
        fields, placed = [np.zeros(self.shape) for _ in range(8)], 0
        for c in where:
            taken = self._free(c)
            for _ in range(copies):
                box = self._box(taken, creature.cells.shape, clear=max(2, creature.R // 3))
                if box is not None:
                    fields[c][box] = creature.cells
                    placed += 1
        if not placed:
            raise ValueError(f'pas de place pour {creature.label}')
        return self._add(Pop(f'Chan · {creature.name or creature.code} × {placed}', 'lenia', PALETTE[len(self.pops) % len(PALETTE)],
                             dict(creature=creature)), fields)

    def add_amino(self, residues=1500):
        soups = [amino_mod.new_soup(self.shape, residues, np.where(self._free(c) | (self.state['solid'][c] >= K.SOLID), 1., 0.), self.rng)
                 for c in range(8)]
        return self._add(Pop(f'Acides aminés × {residues} par territoire', 'amino', (255, 235, 120), {}), soups)

    # ---------- one generation
    def _halo(self, arrays, c, g):
        """Territory c with what lies behind its doors (or nothing, when the doors are shut)."""
        if self.doors:
            return pad(arrays, c, g)
        out = np.zeros((self.n + 2 * g,) * 3)
        out[g:-g, g:-g, g:-g] = arrays[c]
        return out

    def step(self):
        st, n = self.state, self.n
        S, heat, gas = st['solid'], st['heat'], st['gas']
        cpl, wt = self.coupling, self.terrain_weight
        D = [self.density(k, st) for k in range(len(self.pops))]
        W = self.weights
        total = [sum((W[k] * D[k][c] for k in range(len(D)) if W[k]), np.zeros(self.shape)) for c in range(8)]
        own = [1 - cpl * w for w in W]
        new = []
        for k, p in enumerate(self.pops):
            if p.kind == 'amino':
                out = []
                for c in range(8):
                    q = amino_mod.Params(wet_period=NATURES[c]['wet'])
                    out.append(amino_mod.step(st['fields'][k][c], S[c], heat[c], self.rng, q))
                new.append(out)
                continue
            sensed = [own[k] * (D[k][c] >= .5 if p.kind == 'bays' else D[k][c]) + cpl * total[c] for c in range(8)]
            out = []
            for c in range(8):
                open_ = S[c] < K.SOLID
                if p.kind == 'bays':
                    cnt = K.neighbours26(self._halo(sensed, c, 1), float)[1:-1, 1:-1, 1:-1]
                    if wt > 0:
                        cnt = np.where(cnt > 0, cnt + wt * K.neighbours26(self._halo(S, c, 1), float)[1:-1, 1:-1, 1:-1], cnt)
                    cnt = np.floor(cnt + .5)
                    occ = D[k][c] >= .5
                    (b0, b1), (s0, s1) = BAYS_RULES[p.params['rule']]
                    out.append((open_ & np.where(occ, (cnt >= s0) & (cnt <= s1), (cnt >= b0) & (cnt <= b1))).astype(float))
                else:
                    cr = p.params['creature']
                    g = min(cr.R, n)
                    x = self._halo(sensed, c, g)
                    if wt > 0:
                        x = x + wt * self._halo(S, c, g)
                    size = tuple(K._fast(m) for m in x.shape)
                    U = K._fft.irfftn(K._fft.rfftn(x, size, **K._KW) * _khat(size, cr.R, cr.b, cr.kn), size, **K._KW)[g:g + n, g:g + n, g:g + n]
                    out.append(np.clip(D[k][c] + lenia._GROWTH[cr.gn](U, cr.m, cr.s) / cr.T, 0, 1) * open_)
            new.append(out)
        if self.erode and D:
            clipped = [np.clip(t, 0, 1) for t in total]
            S2, heat2, gas2 = [], [], []
            for c in range(8):
                eaten = np.minimum(S[c], ERODE_RATE * K.neighbours26(self._halo(clipped, c, 1), float)[1:-1, 1:-1, 1:-1] / 26.) if S[c].any() else 0.
                S2.append(S[c] - eaten)
                heat2.append(heat[c] + HEAT_PER_MASS * eaten if self.erode == 1 else heat[c])
                gas2.append(gas[c] + eaten if self.erode == 2 else gas[c])
            if self.erode == 2 and abs(sum(x.sum() for x in S2 + gas2) - sum(x.sum() for x in S + gas)) > 1e-6 * max(1., sum(x.sum() for x in S)):
                raise InvariantError('terrain + gaz non conservé')
            S, heat, gas = S2, heat2, gas2
        self.state = dict(tick=st['tick'] + 1, solid=S, heat=heat, gas=gas, fields=new)
        self._record()
        return self.state

    def advance(self, steps, should_stop=lambda: False):
        done = 0
        while done < steps and not should_stop():
            try:
                self.step()
            except (ArithmeticError, ValueError) as e:
                self.error = str(e)
                break
            done += 1
        return done


def memory(side, pops):
    return int(8 * side ** 3 * 8 * (2 * (3 + len(pops)) + 8) + 36 * side ** 3 * 8)


def preset(side=32, rng_seed=3):
    """Eight unlike territories with Bays life in all of them, amino acids in all of them, and Chan's creatures
    where there is room for them."""
    t = Tesseract(side, rng_seed=rng_seed)
    t.add_bays(0, gliders=max(4, side // 6), soups=max(2, side // 12))
    for code, where in (('4Gu2s', (2, 5)), ('1Sp1l', (3, 6))):
        try:
            t.add_chan(lenia.find(3, code), where)
        except ValueError:
            pass
    t.add_amino(max(600, side ** 3 // 40))
    return t
