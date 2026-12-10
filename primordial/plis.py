"""Films, folds and poles in the mixed ecosystem (eco.py), as sealed in resultats/plis_et_poles/PROTOCOLE_PLIS.md.

Twins: the same ready ecosystem (eco.preset, same side, same seed) twice; in the twin the Bays cells are taken out at
step 0, everything else is the same (same Chan creatures, same matter, same soup, same terrain). Both are stepped
together; every LOOK steps:

  film share   of the Chan matter (the three Lenia populations, added): the matter on the skin of the pieces
               (cells above THR with a face neighbour at or below THR) over all the matter above THR.
               A thin film is all skin (1); a full ball has little skin.
  poles        around every live Bays cell of the world with Bays: the mean Chan matter close to it (core, at most
               CORE cells away on each axis) and in the ring around (more than CORE, at most RING cells away),
               in the world with Bays and, at the same places, in the twin. More near, less in the ring = it pulls
               matter in and digs around.
  short movers Bays pieces (live cells at most 3 cells from one another) followed from look to look: how long,
               how far in a straight line, and how they end (melted, swallowed by another piece, still there),
               and whether they come from the cells placed at the start.

All thresholds are PROPOSALS, sealed before the run. Pure NumPy (corps.label uses SciPy when present: same answer).
Nothing here is declared alive.
"""
import numpy as np

from . import eco
from .corps import centre, label, separation

THR = .1
CORE, RING = 1, 4
LOOK, START, END = 5, 50, 150
LASTS, TRAVELS = 40, 2.
SIDE = 48


def box_sum(a, r):
    """Sum over the cube of side 2r+1 around each cell, walls wrapping."""
    out = np.asarray(a, float)
    for ax in range(3):
        acc = np.zeros_like(out)
        for s in range(-r, r + 1):
            acc += np.roll(out, s, axis=ax)
        out = acc
    return out


def film_share(d):
    """Matter on the skin over all the matter above THR (nan when there is none)."""
    m = d > THR
    if not m.any():
        return float('nan')
    inner = m.copy()
    for ax in range(3):
        for s in (1, -1):
            inner &= np.roll(m, s, axis=ax)
    return float(d[m & ~inner].sum() / d[m].sum())


def twins(side=SIDE, seed=1):
    """(world with Bays, twin without, index of the Bays population, indices of the Chan populations)."""
    a, b = eco.preset(side, rng_seed=seed), eco.preset(side, rng_seed=seed)
    kinds = [p.kind for p in a.pops]
    k = kinds.index('bays')
    chan = [i for i, x in enumerate(kinds) if x == 'lenia']
    b.state = {**b.state, 'fields': [np.zeros(a.shape) if i == k else f for i, f in enumerate(b.state['fields'])]}
    return a, b, k, chan


def chan_matter(e, chan):
    f = e.state['fields']
    return sum((f[i] for i in chan), np.zeros(e.shape))


def pieces(occ):
    """Bays pieces: live cells at most 3 cells from one another (labels on live cells, 0 elsewhere)."""
    if not occ.any():
        return np.zeros(occ.shape, int)
    return np.where(occ, label(box_sum(occ, 1) > 0), 0)


class Movers:
    """Bays pieces followed from look to look (matched by the cells they reach within 2 cells)."""

    def __init__(self):
        self.prev, self.names, self.next = None, {}, 1
        self.track, self.origin, self.ended = {}, {}, {}

    def _new(self, origin):
        self.next += 1
        self.origin[self.next - 1] = origin
        return self.next - 1

    def look(self, tick, occ):
        lab = pieces(occ)
        ids, size = np.unique(lab[lab > 0], return_counts=True)
        names = {}
        if self.prev is None:
            for b in ids.tolist():
                names[b] = self._new('départ')
        else:
            reach = self._reach(self.prev)
            both = (reach > 0) & (lab > 0)
            old_to, claimed = {}, {}
            if both.any():
                pairs, shared = np.unique(np.stack([reach[both], lab[both]]), axis=1, return_counts=True)
                for (a, b), c in zip(pairs.T.tolist(), shared.tolist()):
                    old_to.setdefault(a, []).append((c, b))
            for a, outs in old_to.items():
                outs.sort(reverse=True)
                claimed.setdefault(outs[0][1], []).append((self.prev_size[a], a))
            for b in ids.tolist():
                if b in claimed:
                    claimed[b].sort(reverse=True)
                    names[b] = self.names[claimed[b][0][1]]
                    for _, a in claimed[b][1:]:
                        self.ended[self.names[a]] = 'absorbé'
            reached = {b for outs in old_to.values() for _, b in outs}
            for b in ids.tolist():
                if b not in names:
                    names[b] = self._new('division' if b in reached else 'né')
            for a in self.names:
                if a not in old_to:
                    self.ended[self.names[a]] = 'fondu'
        for b, s in zip(ids.tolist(), size.tolist()):
            self.track.setdefault(names[b], []).append((tick, centre(lab == b), s))
        self.prev, self.prev_size, self.names = lab, dict(zip(ids.tolist(), size.tolist())), names

    @staticmethod
    def _reach(lab):
        """Each cell within 2 cells of a piece gets that piece's label (the larger label where two reach)."""
        out = lab.copy()
        for ax in range(3):
            acc = out.copy()
            for s in (-2, -1, 1, 2):
                acc = np.maximum(acc, np.roll(out, s, axis=ax))
            out = acc
        return out

    def summary(self, shape):
        rows = []
        for name, t in self.track.items():
            if len(t) < 2:
                net = 0.
            else:
                q = max(1, len(t) // 4)
                c0 = np.mean([x[1] for x in t[:q]], axis=0)
                c1 = np.mean([x[1] for x in t[-q:]], axis=0)
                net = float(np.linalg.norm(separation(c0, c1, shape)))
            end = self.ended.get(name, 'encore là')
            dur = t[-1][0] - t[0][0]
            rows.append(dict(nom=name, origine=self.origin[name], debut=t[0][0], fin=t[-1][0], duree=dur, net=round(net, 2),
                             taille=int(np.median([x[2] for x in t])), fin_de_vie=end,
                             b1=bool(dur >= LASTS and net >= TRAVELS and end == 'fondu')))
        return rows


def run(seed, side=SIDE, steps=END):
    """One pair of twins. Returns one row: the looks (film shares, pole profiles) and the Bays pieces."""
    a, b, k, chan = twins(side, seed)
    out = dict(graine=seed, cote=side, populations=[p.name for p in a.pops], chan=len(chan), regards=[])
    movers = Movers()
    if not chan:
        out['erreur'] = 'aucune créature de Chan placée'
        return out
    movers.look(0, a.state['fields'][k] >= .5)
    for _ in range(steps):
        a.step()
        b.step()
        t = a.state['tick']
        if t % LOOK:
            continue
        occ = a.state['fields'][k] >= .5
        movers.look(t, occ)
        if t < START:
            continue
        ca, cb = chan_matter(a, chan), chan_matter(b, chan)
        look = dict(pas=t, film_avec=film_share(ca), film_sans=film_share(cb), bays=int(occ.sum()),
                    par_population={a.pops[i].name: (film_share(a.state['fields'][i]), film_share(b.state['fields'][i])) for i in chan})
        if occ.any():
            near = (2 * CORE + 1) ** 3
            far = (2 * RING + 1) ** 3 - near
            for tag, c in (('avec', ca), ('sans', cb)):
                s1, s4 = box_sum(c, CORE), box_sum(c, RING)
                look[f'coeur_{tag}'] = float((s1[occ] / near).mean())
                look[f'anneau_{tag}'] = float(((s4[occ] - s1[occ]) / far).mean())
        out['regards'].append(look)
    out['mouvements'] = movers.summary(a.shape)
    out['masses_avec'], out['masses_sans'] = a.masses(), b.masses()
    return out


def seed_numbers(row):
    """The three numbers of one seed: film gap, core gap, ring gap (with Bays minus without)."""
    looks = row.get('regards', [])
    film = [x['film_avec'] - x['film_sans'] for x in looks if np.isfinite(x['film_avec']) and np.isfinite(x['film_sans'])]
    core = [x['coeur_avec'] - x['coeur_sans'] for x in looks if 'coeur_avec' in x]
    ring = [x['anneau_avec'] - x['anneau_sans'] for x in looks if 'anneau_avec' in x]
    m = lambda v: float(np.mean(v)) if v else float('nan')
    return m(film), m(core), m(ring)


def sign_flip(d, larger=True):
    """Exact one-sided sign-flip test of the mean of d (nan dropped): (mean, p, n)."""
    d = np.asarray([x for x in d if np.isfinite(x)], float)
    n = len(d)
    if n == 0:
        return float('nan'), float('nan'), 0
    signs = 1 - 2 * ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1)
    means = (signs * d).mean(axis=1)
    obs = d.mean()
    p = float((means >= obs - 1e-15).mean() if larger else (means <= obs + 1e-15).mean())
    return float(obs), p, n


def holm(ps, alpha=.05):
    """Which of the p-values pass, Holm's order."""
    order = np.argsort(ps)
    ok = [False] * len(ps)
    for rank, i in enumerate(order):
        if ps[i] <= alpha / (len(ps) - rank):
            ok[i] = True
        else:
            break
    return ok
