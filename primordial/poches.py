"""Closed pockets (1.19.2): empty space sealed on every side by matter, the « mousse » of the notebook (thin walls
around closed empty pockets), seen in the owner's coupes of 4 December 2026 (rings in all three planes).

  walls      cells where the matter is above a threshold; looked at for several thresholds at once, because a
             pocket that only exists at one threshold is a matter of display (the notebook's rule: look without a
             single threshold first).
  empty      the other cells, joined through faces, edges AND corners (26 neighbours): a pocket must be sealed
             against diagonal leaks too, so the count is cautious.
  outside    the largest empty piece (in a world with open walls there is no other outside). Every other empty piece
             is a pocket. A tube open at both ends joins the outside: it is not a pocket. A bubble is. The inside of a
             tube that goes round the world through an open wall is sealed too, but it is not a bubble: it is
             marked « tube » (tourbillons.wraps) and counted apart.
  the wall   of a pocket: the matter cells touching it; which rule carries most of that wall, and how thick it is.
  background the same count on the same matter values shuffled in space (same amount, no shape): what chance gives.

Pure NumPy. Thresholds are PROPOSALS. Nothing here is declared alive.
"""
import numpy as np

from .tourbillons import wraps

THRESHOLDS = (.02, .05, .1)
SMALLEST = 2                     # a pocket has at least this many empty cells (PROPOSAL)


def _shifts(r=1):
    return [(a, b, c) for a in range(-r, r + 1) for b in range(-r, r + 1) for c in range(-r, r + 1) if (a, b, c) != (0, 0, 0)]


def _roll(x, s, closed, fill):
    out = x
    for ax, k in enumerate(s):
        if k == 0:
            continue
        out = np.roll(out, k, axis=ax)
        if closed[ax]:                               # a closed wall: nothing comes in from the other side
            sl = [slice(None)] * 3
            sl[ax] = slice(0, k) if k > 0 else slice(k, None)
            out[tuple(sl)] = fill
    return out


def label26(mask, closed=(0, 0, 0)):
    """Labels of the pieces of `mask` joined through faces, edges and corners (0 outside the mask)."""
    lab = np.where(mask, np.arange(1, mask.size + 1).reshape(mask.shape), 0)
    shifts = _shifts()
    while True:
        best = lab.copy()
        for s in shifts:
            best = np.maximum(best, _roll(lab, s, closed, 0))
        best = np.where(mask, best, 0)
        if np.array_equal(best, lab):
            break
        lab = best
    ids, inv = np.unique(lab, return_inverse=True)
    return inv.reshape(mask.shape) if ids[0] == 0 else inv.reshape(mask.shape) + 1


def pockets(total, thr, closed=(0, 0, 0), G=None, smallest=SMALLEST):
    """The pockets at one threshold: list of dict(cases, mur_cases, mur_epaisseur, regle_du_mur), biggest first."""
    wall = total > thr
    empty = ~wall
    if not empty.any() or not wall.any():
        return []
    lab = label26(empty, closed)
    sizes = np.bincount(lab.ravel())
    sizes[0] = 0
    outside = int(sizes.argmax())
    out = []
    for k in np.flatnonzero(sizes):
        if k == outside or sizes[k] < smallest:
            continue
        hole = lab == k
        touch = np.zeros_like(hole)
        for s in _shifts():
            touch |= _roll(hole, s, closed, False)
        rim = touch & wall
        thick = rim.copy()                           # the wall's thickness: how far the matter goes on outward
        layers = 1
        grown = hole | rim
        for _ in range(6):
            nxt = np.zeros_like(grown)
            for s in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                nxt |= _roll(grown, s, closed, False)
            ring = nxt & ~grown & wall
            if ring.sum() < .5 * rim.sum():
                break
            layers += 1
            grown |= ring
        rule = None
        if G is not None:
            w = total[rim]
            g = G[rim]
            if w.sum() > 0:
                rule = int(np.bincount(g, weights=w).argmax())
        out.append(dict(cases=int(sizes[k]), mur_cases=int(rim.sum()), mur_epaisseur=layers, regle_du_mur=rule,
                        tube=bool(wraps(hole, closed))))
    return sorted(out, key=lambda d: -d['cases'])


def survey(total, closed=(0, 0, 0), G=None, thresholds=THRESHOLDS, seed=1):
    """For each threshold: the pockets of the world, and of the same matter shuffled (the background)."""
    rng = np.random.default_rng(seed)
    flat = total.ravel().copy()
    rng.shuffle(flat)
    shuffled = flat.reshape(total.shape)
    rows = []
    for thr in thresholds:
        mine = pockets(total, thr, closed, G)
        bg = pockets(shuffled, thr, closed)
        bubbles = [p for p in mine if not p['tube']]
        rows.append(dict(seuil=thr, poches=len(bubbles), tubes=len(mine) - len(bubbles), cases=sum(p['cases'] for p in bubbles),
                         plus_grande=bubbles[0]['cases'] if bubbles else 0, au_hasard=len([p for p in bg if not p['tube']]),
                         cases_au_hasard=sum(p['cases'] for p in bg if not p['tube']), detail=mine[:20]))
    return rows
