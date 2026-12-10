"""Points before conclusions: threshold observations with their provenance.

A point is a connected component seen at one threshold in one snapshot. It is
not an entity, an organism or a species. Detection never changes the world.
Each point carries the four pole measures of Baloo's Matrice 4D, as defined in
baloo/matrice4d.py (copied unchanged in baloo_parts/): unknown until a person
or a declared method evaluates them; unknown is never zero. The poles have no
effect on any computation here.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import kernels as K
from .baloo_parts.matrice4d import POLES, Measure

try:
    from scipy import ndimage as _ndi
except Exception:                       # pragma: no cover - depends on the PC
    _ndi = None


def label6(mask, pure=False):
    """Components by shared faces, numbered in scan order. NumPy fallback when
    SciPy is absent (slower on long winding shapes, same result)."""
    if _ndi is not None and not pure:
        return _ndi.label(mask, _ndi.generate_binary_structure(3, 1))
    lab = np.where(mask, np.arange(1, mask.size + 1).reshape(mask.shape), 0)
    big = mask.size + 1
    while True:
        low = np.where(mask, lab, big)
        new = low.copy()
        for i, j in K.pairs(mask.shape):
            new[i] = np.minimum(new[i], low[j])
            new[j] = np.minimum(new[j], low[i])
        new = np.where(mask, new, 0)
        if (new == lab).all():
            break
        lab = new
    ids = np.unique(lab[lab > 0])
    out = np.searchsorted(ids, lab) + 1
    return np.where(mask, out, 0).astype(np.int32), len(ids)


@dataclass(frozen=True)
class Point:
    id: str                    # pointer: run:tick:field:threshold:label
    run: str
    tick: int
    field: str
    threshold: float
    label: int
    snapshot: str              # digest of the snapshot it was seen in
    voxels: int
    mass: float
    centroid_xyz: tuple
    bbox_xyz: tuple            # (min xyz, max xyz)
    exposed_faces: int
    poles: dict = field(default_factory=lambda: {p: Measure(None) for p in POLES})

    def to_json(self):
        d = {k: getattr(self, k) for k in ('id', 'run', 'tick', 'field', 'threshold', 'label', 'snapshot', 'voxels', 'mass',
                                           'centroid_xyz', 'bbox_xyz', 'exposed_faces')}
        d['nature'] = 'composante connexe (6 faces) au seuil'
        d['poles'] = {p: dict(intensity=m.intensity, polarity=m.polarity, confidence=m.confidence, provenance=list(m.provenance))
                      for p, m in self.poles.items()}
        return d


def detect(s, field=None, threshold=.2):
    """Returns (labels, points). The snapshot is left untouched."""
    field = field or ('b' if s.mode == 'chem' else 'a')
    if not np.isfinite(threshold) or threshold <= 0:
        raise ValueError('threshold')
    a = s.fields[field]
    mask = a >= threshold
    if field in ('a', 'b', 'w'):
        mask &= s.fields['solid'] < K.SOLID
    labels, n = label6(mask)
    points = []
    if n:
        idx = np.arange(1, n + 1)
        z, y, x = np.nonzero(labels)
        lab = labels[z, y, x]
        m = a[z, y, x]
        count = np.bincount(lab, minlength=n + 1)[1:]
        mass = np.bincount(lab, weights=m, minlength=n + 1)[1:]
        cen = [np.bincount(lab, weights=c * m, minlength=n + 1)[1:] / mass for c in (x, y, z)]
        lo = [np.full(n + 1, 10 ** 9) for _ in range(3)]
        hi = [np.full(n + 1, -1) for _ in range(3)]
        for k, c in enumerate((x, y, z)):
            np.minimum.at(lo[k], lab, c)
            np.maximum.at(hi[k], lab, c)
        shared = np.zeros(n + 1, np.int64)       # faces between two voxels of one component
        for i, j in K.pairs(labels.shape):
            same = (labels[i] == labels[j]) & (labels[i] > 0)
            shared += np.bincount(labels[i][same], minlength=n + 1)
        for i in idx:
            points.append(Point(f'{s.run_id}:{s.tick}:{field}:{threshold!r}:{i}', s.run_id, s.tick, field, float(threshold), int(i),
                                s.digest, int(count[i - 1]), float(mass[i - 1]),
                                tuple(float(c[i - 1]) for c in cen),
                                (tuple(int(l[i]) for l in lo), tuple(int(h[i]) for h in hi)),
                                int(6 * count[i - 1] - 2 * shared[i])))
    return labels, points


def links(old_labels, new_labels, min_overlap=.1):
    """Candidate relations between two detections by overlap. One-to-one is a
    candidate geometric continuity, one-to-many a branching, many-to-one a
    convergence; no overlap proves nothing. Not identity, birth or lineage."""
    a, b = old_labels.ravel(), new_labels.ravel()
    na, nb = np.bincount(a), np.bincount(b)
    both = (a > 0) & (b > 0)
    if not both.any():
        return []
    prs, counts = np.unique(np.column_stack([a[both], b[both]]), axis=0, return_counts=True)
    return [dict(source=int(i), target=int(j), shared=int(c), overlap=float(c / min(na[i], nb[j])),
                 jaccard=float(c / (na[i] + nb[j] - c)))
            for (i, j), c in zip(prs, counts) if c / min(na[i], nb[j]) >= min_overlap]


def resolve(point, run):
    """The voxels a pointer designates, if its snapshot is still held.
    Returns a boolean mask, or None when the pointer can no longer be resolved."""
    s = run.find(point.snapshot)
    if s is None:
        return None
    labels, _ = detect(s, point.field, point.threshold)
    return labels == point.label


def measure(point, pole, intensity, polarity=None, confidence=0., provenance=()):
    """A person's or a declared method's evaluation of one pole. Provenance is
    required; the point is not changed: a new point value is returned."""
    if pole not in POLES or not provenance:
        raise ValueError('une mesure de pôle demande un pôle connu et une provenance')
    from dataclasses import replace
    return replace(point, poles={**point.poles, pole: Measure(intensity, polarity, confidence, tuple(provenance))})
