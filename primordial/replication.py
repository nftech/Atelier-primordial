"""Replication of the two candidate physics (1.18.0), as sealed in resultats/replication_planeurs/PROTOCOLE_REPLICATION.md.

Each candidate, seeds 7919 k + 1 for k = 3 to 12, in the worlds of the search (cherche_planeurs.world: cube of 40, open
walls, four blobs of random matter; gravity, motor, light, boiling, food, terrain, CRISPR off), 200 steps then 1 000,
a look every 20 steps. A body counts when it meets A1 (planeurs.py) and, over its window, the centre of all the
world's matter moved less than a third of its own move (the drift witness). A candidate replicates when at least 5
seeds of 10 have such a body.
Run in small batches (`run_batch`): each batch takes the next seeds not yet done and writes one new file
(lot_NNN.json, never written over) in the folder; `verdict` reads them all.
"""
import json
import time
from pathlib import Path

import numpy as np

from . import cherche_planeurs as CP, corps, univers3d as U
from .corps import separation

SEEDS = tuple(range(3, 13))
NEEDED = 5
WARM, WINDOW, LOOK = 200, 1000, 20
DATA = Path(__file__).resolve().parent / 'data' / 'scenarios'
CANDIDATES = ('candidat_essaim', 'candidat_lagune')


def load(name):
    d = json.loads((DATA / f'{name}.json').read_text(encoding='utf-8'))
    return d['name'], U.from_json(d['settings'])


def centre(total):
    """The centre of all the matter, by axis, as a mean on a circle (the walls are open)."""
    n = np.array(total.shape)
    out = np.zeros(3)
    for ax in range(3):
        m = total.sum(axis=tuple(a for a in range(3) if a != ax))
        a = np.arange(n[ax]) / n[ax] * 2 * np.pi
        out[ax] = (np.arctan2((m * np.sin(a)).sum(), (m * np.cos(a)).sum()) % (2 * np.pi)) / (2 * np.pi) * n[ax]
    return out


def run_seed(settings, k, n=40):
    """One seed: the bodies that met A1, each with the drift of the world's centre over its window."""
    u = CP.world(settings, n, 7919 * k + 1)
    b = corps.Bodies(every=LOOK)
    centres = {}
    for _ in range(WARM + WINDOW):
        u.step()
        if u.tick % LOOK == 0:
            b.look(u)
            centres[u.tick] = centre(u.A.sum(axis=0))
    out = []
    for m in b.planeurs.found:
        ticks = sorted(t for t in centres if m['debut'] <= t <= m['fin'])
        moves = np.sum([separation(centres[a], centres[c], u.G.shape, (0, 0, 0)) for a, c in zip(ticks, ticks[1:])], axis=0) \
            if len(ticks) > 1 else np.zeros(3)
        drift = float(np.linalg.norm(moves))
        out.append(dict(m, derive_du_monde=drift, compte=bool(drift < m['net'] / 3)))
    return out


def run_batch(folder, size=2, candidates=CANDIDATES, progress=None):
    """The next `size` seeds not yet done, for each candidate in turn; one new file. Returns its path, or None."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    done = {(r['candidat'], r['graine']) for r in read(folder)}
    todo = [(c, k) for c in candidates for k in SEEDS if (c, k) not in done][:size]
    if not todo:
        return None
    rows = []
    for c, k in todo:
        name, s = load(c)
        t0 = time.time()
        found = run_seed(s, k)
        rows.append(dict(candidat=c, nom=name, graine=k, corps=found, compte=any(f['compte'] for f in found),
                         secondes=round(time.time() - t0)))
        if progress:
            progress(rows[-1])
    i = 1
    while True:
        path = folder / f'lot_{i:03d}.json'
        try:
            with open(path, 'x', encoding='utf-8') as f:
                json.dump(dict(format='primordial-replication/1', lignes=rows), f, ensure_ascii=False, indent=1, default=float)
            return path
        except FileExistsError:
            i += 1


def read(folder):
    rows = []
    for path in sorted(Path(folder).glob('lot_*.json')):
        try:
            rows += json.loads(path.read_text(encoding='utf-8'))['lignes']
        except (OSError, ValueError, KeyError):
            continue
    return rows


def verdict(folder):
    """{candidate: (seeds done, seeds with a body that counts, words)}."""
    rows = read(folder)
    out = {}
    for c in CANDIDATES:
        mine = {r['graine']: r for r in rows if r['candidat'] == c}
        hits = sum(r['compte'] for r in mine.values())
        if len(mine) < len(SEEDS):
            word = f'en cours ({len(mine)} graines sur {len(SEEDS)})'
        else:
            word = 'se réplique' if hits >= NEEDED else 'ne se réplique pas'
        out[c] = (len(mine), hits, word)
    return out


def main(folder):
    """REPLICATION.cmd: one batch, then the verdict so far (French words in the console window)."""
    print(' Réplication des deux candidats : un lot de deux graines, quelques minutes.', flush=True)
    path = run_batch(folder, progress=lambda r: print(f"  {r['nom']}, graine {r['graine']} : "
                                                       f"{'un corps qui compte' if r['compte'] else 'aucun corps qui compte'} "
                                                       f"({r['secondes']} s)", flush=True))
    print(f' Lot écrit : {path}' if path else ' Toutes les graines sont faites.')
    for c, (n, hits, word) in verdict(folder).items():
        print(f'  {c} : {hits} graines sur {n} avec un corps qui avance · {word}')
    print(' Rien n\'est déclaré vivant ni nouveau. Envoyez le dossier zippé pour le compte rendu.')
