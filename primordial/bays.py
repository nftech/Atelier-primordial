"""More Bays life: gliders in every orientation, random soups, a whole volume
populated at once, and a count of what is left. Binary cells; not biology."""
from itertools import permutations, product

import numpy as np

from . import kernels as K

_BASE = np.array([(dx - 1, dy - 1, dz) for dz in (0, 1) for dx, dy in ((1, 0), (2, 1), (0, 2), (1, 2), (2, 2))])


def orientations():
    """The 5766 glider (Conway's, extruded on two layers) in each distinct
    orientation: axis permutations and mirrors. Rows of (x, y, z) offsets."""
    seen, out = set(), []
    for perm in permutations(range(3)):
        for signs in product((1, -1), repeat=3):
            cells = _BASE[:, perm] * np.array(signs)
            key = tuple(sorted(map(tuple, cells - cells.min(axis=0))))
            if key not in seen:
                seen.add(key)
                out.append(cells)
    return out


def populate(s, gliders=0, soups=0, soup_side=7, soup_density=.3, rng_seed=1, clear=2):
    """Put gliders (random place and orientation) and soups (random cubes) in the
    free parts of a Bays world. With contact on, nothing is placed within `clear`
    voxels of terrain. Returns (new snapshot, number of gliders placed, soups placed)."""
    if s.mode != 'bays':
        raise ValueError('populate is for the Bays engine')
    rng = np.random.default_rng(rng_seed)
    n = np.array(s.shape[::-1])
    a = s.fields['a'].copy()
    solid = s.fields['solid']
    blocked = (solid > .05) if s.params['contact'] else np.zeros(s.shape, bool)
    taken = a >= .5
    kinds = orientations()
    placed = [0, 0]
    for kind, wanted in ((0, gliders), (1, soups)):
        tries = 0
        while placed[kind] < wanted and tries < wanted * 40:
            tries += 1
            half = 2 if kind == 0 else soup_side // 2
            c = rng.integers(half + clear + 1, n - half - clear - 1, 3)
            box = tuple(slice(int(c[k]) - half - clear, int(c[k]) + half + clear + 1) for k in (2, 1, 0))
            if blocked[box].any() or taken[box].any():
                continue
            if kind == 0:
                cells = kinds[int(rng.integers(len(kinds)))] + c
                a[cells[:, 2], cells[:, 1], cells[:, 0]] = 1
            else:
                inner = tuple(slice(int(c[k]) - half, int(c[k]) + half + 1) for k in (2, 1, 0))
                a[inner] = rng.random(a[inner].shape) < soup_density
            taken[box] = True
            placed[kind] += 1
    return s.with_fields(a=a), placed[0], placed[1]


def census(s):
    """Counts only: live cells, live cells touching terrain, terrain mass."""
    occ = s.fields['a'] >= .5
    near = K.neighbours26(s.fields['solid'] > .05) > 0
    return dict(tick=s.tick, cells=int(occ.sum()), cells_near_terrain=int((occ & near).sum()),
                terrain_mass=float(s.fields['solid'].sum()), terrain_voxels=int((s.fields['solid'] > .05).sum()))


FATES = ('', 'naît', 'reste', 's’éteint')


def fate(s):
    """What the rule does to each voxel at the next step, and the count it used:
    0 nothing, 1 born, 2 stays, 3 goes out. Returns (fate, neighbour count)."""
    from .world import step
    now = s.fields['a'] >= .5
    nxt = step(s).fields['a'] >= .5
    out = np.zeros(s.shape, np.uint8)
    out[nxt & ~now] = 1
    out[nxt & now] = 2
    out[now & ~nxt] = 3
    return out, K.neighbours26(now)
