"""Trajectories of two runs, measured the same way and set side by side.
No model: counts and sums only. Use: python -m primordial.compare a.zip b.zip
"""
import sys

import numpy as np

from . import observe, storage

COLUMNS = ('tick', 'run', 'masse', 'gaz', 'points', 'masse_du_plus_grand', 'x', 'y', 'z', 'entropie_blocs_4')


def entropy(a, block=4):
    """H = -sum p log p over blocks of `block` voxels a side (0 log 0 = 0)."""
    n = [s // block * block for s in a.shape]
    if min(n) == 0:
        return 0.
    b = a[:n[0], :n[1], :n[2]].reshape(n[0] // block, block, n[1] // block, block, n[2] // block, block).sum(axis=(1, 3, 5))
    total = b.sum()
    if total <= 0:
        return 0.
    p = b[b > 0] / total
    return float(-(p * np.log(p)).sum())


def trajectory(snapshots, field=None, threshold=.2):
    """One row per snapshot, in order. Thresholds and fields are the caller's,
    fixed before looking at the results."""
    rows = []
    for s in snapshots:
        f = field or ('b' if s.mode == 'chem' else 'a')
        _, pts = observe.detect(s, f, threshold)
        big = max(pts, key=lambda p: p.mass, default=None)
        rows.append((s.tick, s.run_id, s.mass(), s.gas(), len(pts), big.mass if big else 0.,
                     *(big.centroid_xyz if big else (float('nan'),) * 3), entropy(s.fields[f])))
    return rows


def write_csv(path, rows, note=''):
    with open(path, 'x', encoding='utf-8', newline='') as f:
        if note:
            f.write('# ' + note + '\n')
        f.write(','.join(COLUMNS) + '\n')
        for r in rows:
            f.write(','.join(str(v) if isinstance(v, (int, str)) else repr(float(v)) for v in r) + '\n')
    return path


def side_by_side(a, b, column='masse_du_plus_grand'):
    """Rows (tick, value in a, value in b, b - a) for ticks present in both.
    A tick kept twice (before and after an edit) is paired in order."""
    k = COLUMNS.index(column)

    def keyed(rows):
        seen, out = {}, {}
        for r in rows:
            seen[r[0]] = seen.get(r[0], 0) + 1
            out[(r[0], seen[r[0]])] = r[k]
        return out
    ka, kb = keyed(a), keyed(b)
    return [(t, ka[(t, i)], kb[(t, i)], kb[(t, i)] - ka[(t, i)]) for (t, i) in ka if (t, i) in kb]


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    column = argv[2] if len(argv) > 2 else 'masse_du_plus_grand'
    a, b = (trajectory(storage.load(p)[0]) for p in argv[:2])
    print(f'tick,{column}_A,{column}_B,B_moins_A')
    for row in side_by_side(a, b, column):
        print(','.join(repr(v) for v in row))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
