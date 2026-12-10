"""Edits as records with values before and after, so each one can be undone.
An edit is an intervention from outside the rules, and is logged as such."""
import numpy as np

from . import kernels as K

BASELINE = {'heat': 25.}          # what the eraser leaves; 0 for every other layer


def paint(s, voxels, field, value, erase=False):
    """Set `field` at source voxels (rows of x, y, z). Returns (snapshot, record);
    record is None when nothing changes. Matter cannot be put inside full rock;
    painting full rock removes A, B and W there."""
    v = np.asarray(voxels, int).reshape(-1, 3)
    flat = np.unique(np.ravel_multi_index((v[:, 2], v[:, 1], v[:, 0]), s.shape))
    value = BASELINE.get(field, 0.) if erase else float(value)
    if field in ('solid', 'water'):
        value = min(1., max(0., value))
    elif s.mode == 'bays' and field == 'a':
        value = 1. if value >= .5 else 0.
    else:
        value = max(0., value)
    targets = {field: (flat, value)}
    if field in ('a', 'b', 'w'):
        targets[field] = (flat[s.fields['solid'].ravel()[flat] < K.SOLID], value)
    if field == 'solid' and value >= K.SOLID:
        for k in ('a', 'b', 'w'):
            targets[k] = (flat, 0.)
    record, changed = {}, {}
    for k, (idx, val) in targets.items():
        before = s.fields[k].ravel()[idx]
        keep = before != val
        if keep.any():
            arr = s.fields[k].copy()
            arr.ravel()[idx[keep]] = val
            changed[k] = arr
            record[k] = (idx[keep], before[keep].copy(), np.full(int(keep.sum()), val))
    return (s.with_fields(**changed), record) if record else (s, None)


def replay(s, record, undo):
    """Put back the values before (undo) or after (redo) of a record."""
    changed = {}
    for k, (idx, before, after) in record.items():
        arr = s.fields[k].copy()
        arr.ravel()[idx] = before if undo else after
        changed[k] = arr
    return s.with_fields(**changed)


def diff(old, new):
    """Record of every voxel that differs between two snapshots of one grid."""
    record = {}
    for k in old.fields:
        if old.fields[k] is not new.fields[k]:
            idx = np.flatnonzero(old.fields[k].ravel() != new.fields[k].ravel())
            if len(idx):
                record[k] = (idx, old.fields[k].ravel()[idx].copy(), new.fields[k].ravel()[idx].copy())
    return record
