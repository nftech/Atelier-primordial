"""Static chemistry with an exact atom balance (a verified micro-reactor).

The catalogue is fixed for a whole run. Counts are whole numbers; a reaction
never invents or loses an atom: E.S = 0 is checked when the catalogue is made
and a catalogue that fails is refused. The symbols stand for no real molecule.
Not yet coupled to the voxel fields of the five engines.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Substance:
    name: str
    atoms: tuple            # (('X', 1), ('Y', 1))
    phase: str = 'L'        # S, L or G: a phase change never changes the atoms


@dataclass(frozen=True)
class Reaction:
    name: str
    reactants: tuple        # (('X', 1), ('Y', 1))
    products: tuple
    cap: int = 0            # most advances per voxel per tick; 0 = no cap


@dataclass(frozen=True)
class Chemistry:
    atoms: tuple
    substances: tuple
    reactions: tuple

    def __post_init__(self):
        names = [s.name for s in self.substances]
        if len(set(names)) != len(names) or len(set(self.atoms)) != len(self.atoms):
            raise ValueError('catalogue : noms en double')
        for s in self.substances:
            if s.phase not in 'SLG' or any(a not in self.atoms or n < 1 for a, n in s.atoms):
                raise ValueError(f'substance {s.name}')
        E, S = self.E, self.S
        for j, r in enumerate(self.reactions):
            if r.cap < 0 or not r.reactants or any(n < 1 for _, n in r.reactants + r.products):
                raise ValueError(f'réaction {r.name}')
            if (E @ S[:, j]).any():
                raise ValueError(f'réaction {r.name} : le bilan atomique n’est pas nul')

    def index(self, name):
        for i, s in enumerate(self.substances):
            if s.name == name:
                return i
        raise ValueError(f'substance inconnue : {name}')

    @property
    def E(self):
        """E[e, s] = atoms of type e in substance s."""
        E = np.zeros((len(self.atoms), len(self.substances)), np.int64)
        for j, s in enumerate(self.substances):
            for a, n in s.atoms:
                E[self.atoms.index(a), j] += n
        return E

    @property
    def S(self):
        """S[s, r] = products minus reactants."""
        S = np.zeros((len(self.substances), len(self.reactions)), np.int64)
        for j, r in enumerate(self.reactions):
            for name, n in r.reactants:
                S[self.index(name), j] -= n
            for name, n in r.products:
                S[self.index(name), j] += n
        return S

    @property
    def digest(self):
        return hashlib.sha256(json.dumps([self.atoms, self.substances, self.reactions], default=lambda o: o.__dict__).encode()).hexdigest()

    def atom_totals(self, counts):
        """Atoms of each type in counts[s, ...]."""
        return self.E @ np.asarray(counts, np.int64).reshape(len(self.substances), -1).sum(axis=1)

    def react(self, counts):
        """One tick in every voxel. Arbitration when two reactions want the same
        reactant: declared order, each takes what is left (reproducible).
        Returns (new counts, advances[r, ...])."""
        c = np.array(counts, np.int64)
        if c.shape[0] != len(self.substances) or (c < 0).any():
            raise ValueError('quantités')
        advances = np.zeros((len(self.reactions),) + c.shape[1:], np.int64)
        for j, r in enumerate(self.reactions):
            x = np.min([c[self.index(name)] // n for name, n in r.reactants], axis=0)
            if r.cap:
                x = np.minimum(x, r.cap)
            for name, n in r.reactants:
                c[self.index(name)] -= n * x
            for name, n in r.products:
                c[self.index(name)] += n * x
            advances[j] = x
        return c, advances


def example():
    """Two fictitious atom types: X + Y <-> XY and X + X <-> X2."""
    X, Y = Substance('X', (('X', 1),)), Substance('Y', (('Y', 1),))
    XY, X2 = Substance('XY', (('X', 1), ('Y', 1))), Substance('X2', (('X', 2),))
    return Chemistry(('X', 'Y'), (X, Y, XY, X2), (
        Reaction('lier XY', (('X', 1), ('Y', 1)), (('XY', 1),), cap=2),
        Reaction('lier X2', (('X', 2),), (('X2', 1),), cap=1),
        Reaction('délier XY', (('XY', 1),), (('X', 1), ('Y', 1)), cap=1),
        Reaction('délier X2', (('X2', 1),), (('X', 2),), cap=1)))
