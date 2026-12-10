"""Replication with a second criterion, R2, measured in the frame of the world's matter (1.19.0).

Sealed as an amendment (resultats/recherche_relative/AMENDEMENT_R2.md) before any replication data of the
drift-relative search. The first criterion (replication.run_seed: A1 on the path in the grid, and the drift witness)
is unchanged and stays the primary one.

Why: the witness compares the size of the world's drift with the body's move, whatever their directions. A body that
goes against the drift is set aside like one carried by it. In the drift-relative search (4 December 2026), the best
body of « Lagune » went 11.3 cells while the world drifted 10.8 cells, and 19.5 cells relative to the matter.

R2: a body counts when A1 holds on its path taken relative to the centre of all the matter (cherche_relatif.relative):
over WINDOW steps, at least RADII radii, straightness >= STRAIGHT, matter steady. The grid is not a physical frame
(the rules are the same everywhere), the matter is. A body that stays put in the grid while all the rest drifts
counts in R2 and not in the first criterion: both are reported. For the bodies of the first criterion, the cosine
between the body's move and the world's drift is written (1: carried along, -1: against).
"""
import numpy as np

from . import cherche_planeurs as CP, corps, planeurs as PZ
from .cherche_relatif import relative
from .corps import separation
from .replication import LOOK, WARM, WINDOW, centre


def run_seed_both(settings, k, n=40, warm=WARM, window=WINDOW, look=LOOK):
    """One seed: (first criterion's bodies as replication.run_seed, with the drift's direction), R2's bodies."""
    u = CP.world(settings, n, 7919 * k + 1)
    b = corps.Bodies(every=look)
    drift, last, acc = {}, None, np.zeros(3)
    rel, seen = [], set()
    for _ in range(warm + window):
        u.step()
        if u.tick % look:
            continue
        b.look(u)
        c = centre(u.A.sum(axis=0))
        if last is not None:
            acc = acc + separation(last, c, u.G.shape, (0, 0, 0))
        drift[u.tick], last = acc.copy(), c
        for name, p in b.planeurs.paths.items():
            if name in seen or p[-1][0] - p[0][0] < window:
                continue
            m = PZ.measure(relative(p, drift), u.G.shape, (0, 0, 0), window, None)
            if m and m['avance']:
                a = PZ.measure(p, u.G.shape, (0, 0, 0), window, None)
                m.update(corps=name, net_absolu=a['net'] if a else None,
                         derive_monde=float(np.linalg.norm(drift[m['fin']] - drift[m['debut']])))
                rel.append(m)
                seen.add(name)
    first = []
    for m in b.planeurs.found:
        ticks = sorted(t for t in drift if m['debut'] <= t <= m['fin'])
        d = drift[ticks[-1]] - drift[ticks[0]] if len(ticks) > 1 else np.zeros(3)
        size = float(np.linalg.norm(d))
        p = [x for x in b.planeurs.paths.get(m['corps'], []) if m['debut'] <= x[0] <= m['fin']]
        cos = None
        if len(p) > 1 and size > 1e-9:
            mv = np.sum([separation(x[1], y[1], u.G.shape, (0, 0, 0)) for x, y in zip(p, p[1:])], axis=0)
            if np.linalg.norm(mv) > 1e-9:
                cos = float(mv @ d / np.linalg.norm(mv) / size)
        first.append(dict(m, derive_du_monde=size, compte=bool(size < m['net'] / 3), cos_derive=cos))
    return first, rel
