"""Every number of a finished study as plain CSV files, readable in any spreadsheet.

    python -m primordial csv FOLDER        (FOLDER: the study's folder, after the key is opened)

Writes FOLDER/csv/: mondes.csv (one line per world: start, physics, seed, arm and its measures) and, for each world,
parts_<code>.csv (the share of the matter of every rule, every 10 steps). Nothing is written over.
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np


def main(argv):
    folder = Path(argv[0])
    key = json.loads((folder / 'sealed' / 'cle.json').read_text(encoding='utf-8'))['cle']
    if not (folder / 'resultats.json').exists():
        raise SystemExit('The key is not opened yet: finish the study first (its verdict is written).')
    m = json.loads((folder / 'mesures.json').read_text(encoding='utf-8'))
    out = folder / 'csv'
    out.mkdir()
    names = sorted({k for v in m.values() for k in v})
    with open(out / 'mondes.csv', 'x', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['code', 'depart', 'physique', 'graine', 'bras'] + names)
        for code in sorted(key):
            r = key[code]
            w.writerow([code, r['depart'], r['physique'], r['graine'], r['bras']] + [m.get(code, {}).get(n, '') for n in names])
    for code in sorted(key):
        p = folder / 'runs' / code / 'serie.npz'
        if not p.exists():
            continue
        with np.load(p, allow_pickle=False) as z:
            S, ticks = z['shares'], z['ticks']
        keep = np.flatnonzero(S.max(axis=0) > 0)
        with open(out / f'parts_{code}.csv', 'x', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(['pas'] + [f'regle_{i}' for i in keep])
            for t, row in zip(ticks, S[:, keep]):
                w.writerow([int(t)] + [f'{x:.6g}' for x in row])
    print(f'CSV written in {out}')


if __name__ == '__main__':
    main(sys.argv[1:])
