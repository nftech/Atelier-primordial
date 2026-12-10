"""Amino acids as the building blocks: a lattice soup that assembles chains.

Each occupied voxel holds one residue of one of the 20 amino acids. Residues
wander; two neighbours can join by a peptide bond (one's C end to the other's
N end), which releases one water; a bond can be cut again by water. So chains
grow, fold a little and break.

Conventions (assumed wrong in their numbers, kept simple on purpose):
  moves      a residue may step to a free neighbouring voxel only if it stays
             next to the residues it is bonded to (the Verdier-Stockmayer moves
             of lattice polymers); full rock is closed.
  contacts   an HP-style energy with charges: hydrophobic next to hydrophobic
             and opposite charges are favoured, like charges are not; a move is
             accepted with the Metropolis rule at a temperature read from the
             heat field.
  bonding    more likely where it is hot and when the world is dry;
  cutting    more likely when the world is wet (wet/dry cycles, as storms).

The formulas are the real ones, so the atom bookkeeping is exact: residues are
never created or lost, and water released = bonds present, at every step.
Nothing here is a protein simulator and nothing is declared alive.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from . import kernels as K
from .chemistry import Chemistry, Reaction, Substance

# code, letter, (C, H, N, O, S), class: 0 hydrophobic, 1 polar, 2 positive, 3 negative
AMINO = (
    ('Gly', 'G', (2, 5, 1, 2, 0), 0), ('Ala', 'A', (3, 7, 1, 2, 0), 0), ('Val', 'V', (5, 11, 1, 2, 0), 0),
    ('Leu', 'L', (6, 13, 1, 2, 0), 0), ('Ile', 'I', (6, 13, 1, 2, 0), 0), ('Pro', 'P', (5, 9, 1, 2, 0), 0),
    ('Met', 'M', (5, 11, 1, 2, 1), 0), ('Phe', 'F', (9, 11, 1, 2, 0), 0), ('Trp', 'W', (11, 12, 2, 2, 0), 0),
    ('Ser', 'S', (3, 7, 1, 3, 0), 1), ('Thr', 'T', (4, 9, 1, 3, 0), 1), ('Cys', 'C', (3, 7, 1, 2, 1), 1),
    ('Asn', 'N', (4, 8, 2, 3, 0), 1), ('Gln', 'Q', (5, 10, 2, 3, 0), 1), ('Tyr', 'Y', (9, 11, 1, 3, 0), 1),
    ('Lys', 'K', (6, 14, 2, 2, 0), 2), ('Arg', 'R', (6, 14, 4, 2, 0), 2), ('His', 'H', (6, 9, 3, 2, 0), 2),
    ('Asp', 'D', (4, 7, 1, 4, 0), 3), ('Glu', 'E', (5, 9, 1, 4, 0), 3),
)
ATOMS = ('C', 'H', 'N', 'O', 'S')
WATER = (0, 2, 0, 1, 0)
CLASS = np.array([a[3] for a in AMINO])
CLASS_NAMES = ('hydrophobe', 'polaire', 'chargé +', 'chargé −')
CLASS_COLOURS = ((255, 190, 60), (80, 220, 230), (110, 140, 255), (240, 90, 90))
FORMULA = np.array([a[2] for a in AMINO])
# contact energy between classes (rows and columns: hydrophobic, polar, +, -); negative = favoured
J = np.array([[-1., 0., 0., 0.], [0., 0., 0., 0.], [0., 0., .5, -1.], [0., 0., -1., .5]])
DIRS = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)])      # (z, y, x) steps


def peptide_bond_is_balanced(i=0, j=1):
    """The catalogue check on real formulas: X + Y -> X-Y + H2O loses no atom."""
    f = lambda t: tuple((a, int(n)) for a, n in zip(ATOMS, t) if n)
    di = FORMULA[i] + FORMULA[j] - np.array(WATER)
    kinds = {AMINO[i][0]: f(FORMULA[i]), AMINO[j][0]: f(FORMULA[j])}                 # one entry when both are the same kind
    subs = tuple(Substance(name, atoms) for name, atoms in kinds.items()) + (Substance('dipeptide', f(di)), Substance('H2O', f(WATER)))
    reactants = ((AMINO[i][0], 2),) if i == j else ((AMINO[i][0], 1), (AMINO[j][0], 1))
    Chemistry(ATOMS, subs, (Reaction('liaison peptidique', reactants, (('dipeptide', 1), ('H2O', 1))),))
    return True


@dataclass(frozen=True)
class Params:
    move: float = .25          # share of residues that try a step in each of the 4 sub-steps
    kT: float = .6             # temperature of the contact rule at 25 degrees
    form: float = .25          # chance per step that two free ends side by side join, when hot and dry
    cut: float = .01           # chance per step that a bond is cut, when fully wet
    wet_period: int = 200      # steps of one wet/dry cycle; 0 = always half wet


@dataclass(frozen=True)
class Soup:
    pos: np.ndarray            # (N, 3) z, y, x
    typ: np.ndarray            # (N,) index in AMINO
    c_to: np.ndarray           # (N,) residue bonded to my C end, or -1
    n_to: np.ndarray           # (N,) residue bonded to my N end, or -1
    grid: np.ndarray           # [z, y, x] residue index, or -1
    tick: int = 0
    water: int = 0             # waters released so far minus waters used to cut: always the number of bonds

    def bonds(self):
        return int((self.c_to >= 0).sum())

    def occupancy(self):
        return (self.grid >= 0).astype(float)

    def atoms(self):
        """Atoms of each type in the residues, with the released water counted back in."""
        return FORMULA[self.typ].sum(axis=0) - self.bonds() * np.array(WATER) + self.water * np.array(WATER)

    def chains(self):
        """Chain label per residue (smallest index in the chain) and the length of each residue's chain."""
        lab = np.arange(len(self.typ))
        while True:
            new = lab.copy()
            for to in (self.c_to, self.n_to):
                has = to >= 0
                new[has] = np.minimum(new[has], lab[to[has]])
            new = new[new]
            if (new == lab).all():
                break
            lab = new
        return lab, np.bincount(lab, minlength=len(lab))[lab]


def wetness(tick, p):
    return .5 if not p.wet_period else .5 + .5 * np.sin(2 * np.pi * tick / p.wet_period)


def new_soup(shape, count, solid=None, rng=None, composition=None):
    rng = rng or np.random.default_rng(1)
    free = np.flatnonzero((solid < K.SOLID).ravel()) if solid is not None else np.arange(int(np.prod(shape)))
    count = min(count, len(free))
    sites = rng.choice(free, count, replace=False)
    pos = np.column_stack(np.unravel_index(sites, shape)).astype(np.int32)
    typ = rng.choice(len(AMINO), count, p=composition).astype(np.int16)
    grid = np.full(shape, -1, np.int32)
    grid[pos[:, 0], pos[:, 1], pos[:, 2]] = np.arange(count)
    none = np.full(count, -1, np.int32)
    return Soup(pos, typ, none, none.copy(), grid)


def _energy(grid, sites, who, cls, c_to, n_to, wrap=False):
    """Contact energy of residue `who` if it sat at `sites`, bonded partners and itself left out."""
    shape = np.array(grid.shape)
    nb = sites[:, None, :] + DIRS[None, :, :]
    if wrap:
        nb = nb % shape
    inside = ((nb >= 0) & (nb < shape)).all(axis=2)
    nb = np.clip(nb, 0, shape - 1)
    ids = np.where(inside, grid[nb[..., 0], nb[..., 1], nb[..., 2]], -1)
    count = (ids >= 0) & (ids != who[:, None]) & (ids != c_to[who][:, None]) & (ids != n_to[who][:, None])
    return np.where(count, J[cls[who][:, None], cls[np.maximum(ids, 0)]], 0.).sum(axis=1)


def _apart(a, b, shape, wrap):
    """Steps between two voxels, the short way round when the walls are Pac-Man walls."""
    d = np.abs(a - b)
    return (np.minimum(d, shape - d) if wrap else d).sum(axis=1)


def step(s, solid, heat, rng, p=Params(), wrap=False):
    """One generation: four rounds of moves, then joining, then cutting. Returns a new Soup.
    With wrap, a residue leaving by one face comes back by the opposite one (the side must be even)."""
    pos, grid = s.pos.copy(), s.grid.copy()
    c_to, n_to = s.c_to.copy(), s.n_to.copy()
    cls = CLASS[s.typ]
    shape = np.array(grid.shape)
    n = len(s.typ)
    for _ in range(4):
        sel = rng.random(n) < p.move
        both = np.zeros(n, bool)                       # two bonded residues never move in the same round
        for to in (c_to, n_to):
            has = to >= 0
            both[has] |= sel[to[has]]
        who = np.flatnonzero(sel & ~both)
        if not len(who):
            continue
        target = pos[who] + DIRS[rng.integers(0, 6, len(who))]
        if wrap:
            target = target % shape
        ok = ((target >= 0) & (target < shape)).all(axis=1)
        t = np.clip(target, 0, shape - 1)
        ok &= (grid[t[:, 0], t[:, 1], t[:, 2]] < 0) & (solid[t[:, 0], t[:, 1], t[:, 2]] < K.SOLID)
        for to in (c_to, n_to):                        # stay next to what I am bonded to
            partner = to[who]
            has = partner >= 0
            ok &= ~has | (_apart(target, pos[np.maximum(partner, 0)], shape, wrap) == 1)
        who, target = who[ok], target[ok]
        flat = np.ravel_multi_index(target.T, grid.shape)
        _, first = np.unique(flat, return_index=True)   # one mover per free voxel
        who, target = who[first], target[first]
        dE = _energy(grid, target, who, cls, c_to, n_to, wrap) - _energy(grid, pos[who], who, cls, c_to, n_to, wrap)
        here = pos[who]
        kT = p.kT * np.maximum(heat[here[:, 0], here[:, 1], here[:, 2]], 1.) / 25.
        go = rng.random(len(who)) < np.exp(np.minimum(0., -dE / kT))
        who, target, here = who[go], target[go], here[go]
        grid[here[:, 0], here[:, 1], here[:, 2]] = -1
        grid[target[:, 0], target[:, 1], target[:, 2]] = who
        pos[who] = target
    tick = s.tick + 1
    wet = wetness(tick, p)
    made = 0
    if p.form > 0:
        hot = .1 + .9 * np.clip((heat - 25) / 35, 0, 1)
        if wrap and any(n % 2 for n in grid.shape):
            raise ValueError('murs Pac-Man : le côté doit être pair')
        for ax in range(3):
            nxt = np.roll(grid, -1, axis=ax)             # the neighbour one step further along this axis
            index = np.arange(grid.shape[ax]).reshape([-1 if k == ax else 1 for k in range(3)])
            for parity in (0, 1):                      # each residue is in at most one pair per pass
                pair = (grid >= 0) & (nxt >= 0) & (index % 2 == parity) & (rng.random(grid.shape) < p.form * hot * (1 - wet))
                if not wrap:
                    pair &= index < grid.shape[ax] - 1
                x, y = grid[pair], nxt[pair]
                flip = rng.random(len(x)) < .5           # which one gives its C end
                x, y = np.where(flip, y, x), np.where(flip, x, y)
                free = (c_to[x] < 0) & (n_to[y] < 0) & (c_to[y] != x)
                x, y = x[free], y[free]
                c_to[x], n_to[y] = y, x
                made += len(x)
    cutn = 0
    if p.cut > 0:
        bonded = np.flatnonzero(c_to >= 0)
        gone = bonded[rng.random(len(bonded)) < p.cut * wet]
        n_to[c_to[gone]] = -1
        c_to[gone] = -1
        cutn = len(gone)
    return replace(s, pos=pos, grid=grid, c_to=c_to, n_to=n_to, tick=tick, water=s.water + made - cutn)


def check(s, wrap=False):
    """Structural invariants; raises AssertionError when one is broken."""
    n = len(s.typ)
    assert (s.grid >= 0).sum() == n and (s.grid[s.pos[:, 0], s.pos[:, 1], s.pos[:, 2]] == np.arange(n)).all(), 'grille'
    has = s.c_to >= 0
    assert (s.n_to[s.c_to[has]] == np.flatnonzero(has)).all() and (s.n_to >= 0).sum() == has.sum(), 'liaisons'
    assert (_apart(s.pos[has], s.pos[s.c_to[has]], np.array(s.grid.shape), wrap) == 1).all(), 'liaison entre voisins'
    assert s.water == s.bonds(), 'eau'
    return True


def rgba(s, by='classe'):
    """uint8 [z, y, x, 4]: residues coloured by class; chains of 3 and more are brighter, single residues dimmer."""
    out = np.zeros(s.grid.shape + (4,), np.uint8)
    _, length = s.chains()
    colour = np.array(CLASS_COLOURS)[CLASS[s.typ]].astype(float)
    if by == 'longueur':
        t = np.clip(np.log2(np.maximum(length, 1)) / 5, 0, 1)[:, None]
        colour = (1 - t) * np.array((70, 90, 150.)) + t * np.array((255, 235, 120.))
    alpha = np.where(length >= 3, 255, np.where(length == 2, 140, 40))
    out[s.pos[:, 0], s.pos[:, 1], s.pos[:, 2], :3] = colour
    out[s.pos[:, 0], s.pos[:, 1], s.pos[:, 2], 3] = alpha
    return out
