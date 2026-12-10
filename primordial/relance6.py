"""Study 6 again, on new seeds: exploratory. The registered study is not run again here; its worlds are.

    python -m primordial relance6 GRAINE [--par-physique 2] [FOLDER]

GRAINE is your own master seed (any whole number). From it the plan draws, for each of the nine physics,
`--par-physique` seeds never used by studies 4, 5 or 6, then plays each start four ways (S, C, M, T), blind,
exactly as Study 6 does (same scripts, same measures, same tests). The verdict sentence it prints is the one the
Study 6 protocol wrote in advance; on new seeds it is a description, not a registered result.
Everyone who picks another master seed gets other worlds: put your results beside the others (README).
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

from . import etude_crispr6 as S6


def study6_seeds():
    rng = np.random.default_rng(20261207)
    old, out = S6.earlier_seeds(), []
    for p in S6.PHYSICS:
        for _ in range(2):
            g = int(rng.integers(2 ** 31))
            while g in old or g in out:
                g = int(rng.integers(2 ** 31))
            out.append(g)
    return set(out)


def main(argv):
    if not argv or not argv[0].lstrip('-').isdigit():
        raise SystemExit(__doc__)
    master = int(argv[0])
    per = 2
    if '--par-physique' in argv:
        per = int(argv[argv.index('--par-physique') + 1])
    rest = [a for i, a in enumerate(argv[1:], 1) if not a.startswith('--') and argv[i - 1] != '--par-physique']
    if master == 20261207:
        raise SystemExit('20261207 is the master seed of Study 6 itself: use "etude6" to replay it, or pick another seed.')
    from .app.vivant import default_folder
    folder = Path(rest[0]) if rest else default_folder().parent / f'relance6_graine{master}'
    before = S6.earlier_seeds
    used = study6_seeds()
    S6.earlier_seeds = lambda: before() | used               # never the seeds of studies 4, 5 and 6
    S6.MASTER_SEED, S6.SEEDS_PER_PHYSICS = master, per
    if not folder.exists():
        folder.mkdir(parents=True)
        (folder / 'EXPLORATOIRE.md').write_text(
            f'# Study 6 replayed on new seeds (exploratory)\n\nMaster seed {master}, {per} seeds per physics, '
            f'{9 * per} starts, {36 * per} worlds. Started {time.strftime("%Y-%m-%d %H:%M")}, kit 1.21.0.\n'
            'Same scripts, measures and tests as the registered Study 6. Not a registered result.\n', encoding='utf-8')
        folder = folder / 'etude'
    else:
        folder = folder / 'etude'
    S6.tout(folder)


if __name__ == '__main__':
    main(sys.argv[1:])
