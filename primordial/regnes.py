"""Kingdoms (1.17.0): worlds where only some kingdoms are allowed.

The owner: "different ecosystems where only certain kingdoms are allowed, what's different". A rule's kingdom comes
from its two light traits (lumiere.traits, read from its numbers P and Q): « plante » when its chlorophyll is 0.5 or
more, « champignon » when its fungus trait is 0.5 or more, both when both, and « mangeur » when neither (it lives
on food and heat only). settings['regnes'] = a list of allowed kingdoms (a room of a stack or a grid may have its
own). A rule is allowed when every kingdom it belongs to is allowed (PROPOSAL: a plant that is also a fungus needs
both).
- At the start, every rule outside the allowed kingdoms has its numbers redrawn near what they were, until it fits.
- A rule born later (a mutation, a CRISPR repair) outside them is nudged again from its parent's numbers, up to
  TRIES times; if it still does not fit, it takes its parent's numbers exactly (born, but no change).
- A species planted by hand is never changed: that is the owner's gesture.
Matter is never touched: only the numbers of the rules. Nothing is made or lost.
"""
import numpy as np

from .lumiere import traits

KINGDOMS = ('plante', 'champignon', 'mangeur')
LABELS = {'plante': 'Plantes (chlorophylle, lumière)', 'champignon': 'Champignons (recyclent la matière qui se défait)',
          'mangeur': 'Mangeurs (ni l\'un ni l\'autre : nourriture et chaleur seulement)'}
TRIES = 30


def of(P, Q):
    """The kingdoms of each rule: a list of tuples."""
    c, f = traits(np.atleast_2d(P), np.atleast_2d(Q))
    out = []
    for ci, fi in zip(c, f):
        k = tuple(w for w, v in (('plante', ci), ('champignon', fi)) if v >= .5)
        out.append(k or ('mangeur',))
    return out


def allowed_of(settings):
    r = (settings or {}).get('regnes')
    return set(r) if r else None


def fits(P, Q, allowed):
    return np.array([set(k) <= allowed for k in of(P, Q)])


def conform(P, Q, allowed, rng):
    """Rules redrawn near their numbers until each fits the allowed kingdoms (start of a world)."""
    P, Q = np.array(P, float), np.array(Q, float)
    if not allowed:
        return P, Q
    for i in np.flatnonzero(~fits(P, Q, allowed)):
        for t in range(400):
            sd = .1 + .4 * t / 400
            p = np.clip(P[i] + rng.normal(0, sd, P.shape[1]), 0, 1)
            q = np.clip(Q[i] + rng.normal(0, sd, Q.shape[1]), 0, 1)
            if fits(p, q, allowed)[0]:
                P[i], Q[i] = p, q
                break
        else:
            raise ValueError(f'aucune règle trouvée dans les règnes {sorted(allowed)}')
    return P, Q


def room_allowed(u, i):
    """The allowed kingdoms for rule i of u (its room's, in a stack or a grid)."""
    if hasattr(u, 'us') and hasattr(u, 'row_room'):
        r = int(u.row_room[i]) if i < len(u.row_room) else 0
        return allowed_of(u.us[r].settings) or allowed_of(u.settings)
    return allowed_of(u.settings)


def active(u):
    if allowed_of(getattr(u, 'settings', None)):
        return True
    return any(allowed_of(x.settings) for x in getattr(u, 'us', []))


def police(u, first):
    """Rules born from row `first` on: those outside their kingdoms are nudged from their parent, or copy it."""
    sigma = float(getattr(u, 'mut_sigma', .15) or .15)
    changed = 0
    for i in range(first, len(u.P)):
        allowed = room_allowed(u, i)
        if not allowed or fits(u.P[i], u.Q[i], allowed)[0]:
            continue
        p = int(u.parent[i]) if i < len(u.parent) else -1
        if p < 0:
            continue                                                # planted by hand: never changed
        for _ in range(TRIES):
            cp = u.P[p] + u.rng.normal(0, sigma, u.P.shape[1])
            cq = u.Q[p] + u.rng.normal(0, sigma, u.Q.shape[1])
            if fits(cp, cq, allowed)[0]:
                u.P[i], u.Q[i] = cp, cq
                break
        else:
            u.P[i], u.Q[i] = u.P[p], u.Q[p]
        changed += 1
    return changed


def census(u):
    """Matter in each kingdom now: {kingdom: share}."""
    shares = np.bincount(u.G.ravel(), weights=u.A.sum(axis=0).ravel(), minlength=len(u.P))
    total = max(float(shares.sum()), 1e-300)
    out = dict.fromkeys(KINGDOMS + ('plante et champignon',), 0.)
    for i, k in enumerate(of(u.P, u.Q)):
        key = 'plante et champignon' if len(k) == 2 else k[0]
        out[key] += float(shares[i]) / total
    return out


SETS = (('plante',), ('champignon',), ('mangeur',), ('plante', 'champignon'), ('plante', 'mangeur'),
        ('champignon', 'mangeur'), KINGDOMS)


def ecosystem(base, kingdoms, n=32, seed=1, perte=0.):
    """The settings of one ecosystem: the physics `base`, only `kingdoms`, light from the top, fungi, food and terrain."""
    from . import lumiere, univers3d as U
    s = {k: v for k, v in base.items() if k not in ('gravite', 'moteur', 'ebullition', 'crispr')}
    return dict(s, seed=int(seed), regnes=list(kingdoms), echanges=dict(U.EXCHANGES, perte=float(perte)), terrain=dict(U.TERRAIN),
                lumiere=dict(lumiere.LUMIERE, fenetres=[dict(face='haut', axe=0, cote=1, taille='tout')]),
                champignons=dict(lumiere.CHAMPIGNONS))


def compare(base, sets=SETS, n=32, steps=1500, seed=1, look=20, progress=None, perte=0.):
    """The same physics and seed under each set of kingdoms: one line of measures per set (nothing written)."""
    from . import corps, univers3d as U
    rows = []
    for kingdoms in sets:
        u = U.Universe(ecosystem(base, kingdoms, n, seed, perte), n=n)
        b = corps.Bodies(every=look)
        m0 = u.total()
        for _ in range(steps):
            u.step()
            if u.tick % look == 0:
                b.look(u)
        shares = u.shares()
        total = u.total()
        rows.append(dict(regnes=' + '.join(kingdoms), corps=b.count, divisions=b.divisions, durables=b.lasting,
                         fusions=b.fusions, regles_plus_1pc=int((shares >= .01).sum()),
                         matiere_vivante=float(u.A.sum() / total), nourriture=float(u.F.sum() / total),
                         chaleur=float(u.H.sum() / total), lumiere_entree=float(u.light_in / m0),
                         planeurs=len(b.planeurs.found), recensement=census(u), total_final=float(total / m0),
                         chaleur_sortie=float(u.heat_out / m0),
                         ecart=abs(total - u.light_in + u.heat_out - m0) / m0))
        if progress:
            progress(rows[-1])
    return rows
