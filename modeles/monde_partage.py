"""A shared world: several populations in one grid, each on its own model, and a rule for when they meet (1.22.0).

The owner: "rules have to be tested". So no meeting rule is chosen here: three are written, each with what defines it
checked (tests/test_monde_partage.py), and they can be run side by side on the same start (`compare_rules`). What the
runs show describes; it tests nothing until a sealed study says so.

A POPULATION is a metaordial model (metaordial.py) with its own operators switched on, and its own field of matter.
Its colour in the pictures is its own. Every population shares the ring and mu, sigma of the comparison tool.

THE START, and the density of rules. The shared first world (compare.first_world) is cut into `densite` pieces along
each axis (densite^dim pieces in all); the pieces are dealt to the populations in turn. densite = 1: the whole start
goes to the first population. The pieces add up to the first world exactly. More pieces: the same matter, more mixed
between populations: the density of rules.

THE MEETING RULES (each population is stepped by its own model, one after another, on its own field):
    aveugles     they do not see each other: each is exactly its model alone on its own pieces (the control)
    voient_tout  each sees all the matter: its affinity is G(K * (its matter + the others')); what it does with it
                 (grow, flow, share) acts on its own matter only
    place        they do not see each other, but share the room: after each step, where the matter of all of them
                 is over `place` in a cell, the extra is pushed into the cells around it with room left, each
                 population in proportion to what it has there, through the six faces, in `passes` rounds (nothing
                 is made or lost by this; as primordial/air.py does in the live world)
"""
import numpy as np

import compare as C
import metaordial as MO

RULES = ('aveugles', 'voient_tout', 'place')
POPULATIONS = dict(lenia=dict(lenia=1), asymptotic=dict(asymptotic=1), flow=dict(flow=1), rouxel=dict(rouxel=1),
                   mace=dict(mace=1))
NAMES = dict(lenia='Lenia', asymptotic='Asymptotic Lenia', flow='Flow-Lenia', rouxel='Rouxel Lenia+', mace='MaCE')
COLOURS = dict(lenia=(.30, .55, 1.), asymptotic=(1., .62, .10), flow=(.25, .85, .40), rouxel=(.15, .90, .85),
               mace=(1., .40, .70))


def pieces(start, k, densite):
    """The start dealt into k parts: densite pieces along each axis, given to the populations in turn."""
    parts = [np.zeros_like(start) for _ in range(k)]
    edges = [np.linspace(0, n, densite + 1).astype(int) for n in start.shape]
    for i, idx in enumerate(np.ndindex(*(densite,) * start.ndim)):
        sl = tuple(slice(e[j], e[j + 1]) for e, j in zip(edges, idx))
        parts[i % k][sl] = start[sl]
    return parts


class World:
    """Several populations in one grid. kinds: names of POPULATIONS (or dicts of metaordial switches)."""

    def __init__(self, start, kinds, rule='aveugles', densite=2, place=1.0, passes=6, **settings):
        assert rule in RULES, rule
        self.kinds = list(kinds)
        self.rule, self.place, self.passes = rule, float(place), int(passes)
        switches = [POPULATIONS[k] if isinstance(k, str) else dict(k) for k in self.kinds]
        self.pops = [MO.Metaordial(part, **dict(MO.ONLY, **sw), **settings)
                     for part, sw in zip(pieces(start, len(self.kinds), densite), switches)]
        self.tick = 0

    def fields(self):
        return [p.a for p in self.pops]

    def total(self):
        return sum(self.fields())

    def step(self):
        all_matter = self.total() if self.rule == 'voient_tout' else None
        for p in self.pops:
            p.others = None if all_matter is None else all_matter - p.a
            p.step()
            p.others = None
            if all_matter is not None:                    # the next one sees this one as it is now
                all_matter = sum(q.a for q in self.pops)
        if self.rule == 'place':
            self.make_room()
        self.tick += 1

    def make_room(self):
        """Push the matter over `place` into the cells around with room left, each population by its share."""
        dim = self.pops[0].a.ndim
        moves = [(ax, s) for ax in range(dim) for s in (1, -1)]
        for _ in range(self.passes):
            tot = self.total()
            over = np.clip(tot - self.place, 0, None)
            if float(over.max()) <= 1e-12:
                return
            free = np.clip(self.place - tot, 0, None)
            offers = [np.roll(free, -s, axis=ax) for ax, s in moves]
            Z = sum(offers)
            give = np.minimum(over, Z)
            frac = np.where(tot > 0, give / np.maximum(tot, 1e-300), 0.)
            for p in self.pops:
                out = p.a * frac
                p.a = p.a - out
                for (ax, s), offer in zip(moves, offers):
                    p.a = p.a + np.roll(np.where(Z > 0, out * offer / np.maximum(Z, 1e-300), 0.), s, axis=ax)

    def shares(self):
        """Each population's share of all the matter now."""
        m = np.array([float(f.sum()) for f in self.fields()])
        return m / m.sum() if m.sum() > 0 else m

    def mixing(self):
        """How mixed the populations are where there is matter: the effective number of populations per cell
        (exp of the entropy of their shares there), averaged over the matter. 1: each cell holds one; k: all equal."""
        f = np.stack(self.fields())
        tot = f.sum(axis=0)
        p = np.where(tot > 0, f / np.maximum(tot, 1e-300), 0.)
        ent = -(np.where(p > 0, p * np.log(np.maximum(p, 1e-300)), 0.)).sum(axis=0)
        return float((np.exp(ent) * tot).sum() / max(tot.sum(), 1e-300))

    def picture(self):
        """An RGB array: each cell in the colours of its populations, mixed by their shares, as bright as its matter."""
        f = np.stack(self.fields())
        tot = f.sum(axis=0)
        col = np.array([COLOURS[k] if isinstance(k, str) else (.8, .8, .8) for k in self.kinds])
        mix = np.tensordot(np.moveaxis(f, 0, -1), col, axes=1) / np.maximum(tot, 1e-12)[..., None]
        light = np.clip(tot / max(float(np.percentile(tot[tot > 0], 98)) if (tot > 0).any() else 1., 1e-9), 0, 1)
        return mix * light[..., None]


def effective(p):
    p = np.asarray(p, float)
    p = p[p > 0]
    return float(np.exp(-(p * np.log(p)).sum())) if p.size else 0.


def compare_rules(kinds, shape=(64, 64), steps=300, seed=1, densites=(1, 2, 4), rules=RULES, every=50):
    """The same start, the same populations, each meeting rule and density. Rows of measures; this describes."""
    rows = []
    start = C.first_world(shape, seed)
    for densite in densites:
        for rule in rules:
            w = World(start, kinds, rule=rule, densite=densite)
            m0 = float(w.total().sum())
            for t in range(steps + 1):
                if t:
                    w.step()
                if t % every == 0 or t == steps:
                    tot = w.total()
                    rows.append(dict(densite=densite, regle=rule, pas=t, total=float(tot.sum()) / m0,
                                     fini=bool(np.isfinite(tot).all()), minimum=float(min(f.min() for f in w.fields())),
                                     populations_effectives=effective(w.shares()), melange=w.mixing(),
                                     **{f'part_{k}': float(x) for k, x in zip(w.kinds, w.shares())}))
    return rows
