"""Light, roles and fungi (1.10.0): energy coming in from outside, and species that recycle.

Asked by the owner: "fungi, treating the 3rd part of the recycling of matter/energy, we forgot sunlight".
His choices: light comes in through windows he places; it becomes food on plant-like species and heat elsewhere
(his "mix"); some species are fungi and eat the matter breaking down around them, the world's own breakdown going
on more slowly beside them.

  ROLES       Each rule has two traits between 0 and 1, read from its own numbers (a fixed recipe, like its
              colour): `chlorophylle` from P, `champignon` from Q. They are part of the gene: a mutant inherits
              them nearly unchanged, and a CRISPR cut that changes the numbers changes them.
  LIGHT       settings['lumiere'] = dict(fenetres=[dict(face, taille)], flux, absorption, rayonnement). Each
              window is a disc in the middle of one face of the box. Light enters there, goes straight across,
              and matter absorbs it as it goes (Beer-Lambert: a share 1 - exp(-absorption x matter) per cell):
              the matter near the window shades what lies behind. Rocks stop it (it is sent back out, not
              counted). Of what a cell absorbs, a share `chlorophylle` of its rule becomes food, the rest heat.
              Light that crosses empty space leaves by the far side, never counted. Heat leaves the box by its
              six faces (`rayonnement` per step of the heat in the outer cells). Both are counted in the world:
              light_in and heat_out, so total() - light_in + heat_out stays the same to the last digits.
  FUNGI       settings['champignons'] = dict(efficacite, demi). Of the matter breaking down in a cell, a share
              efficacite x S / (S + demi) goes to the fungi around it (S: the matter of fungi in the cell and its
              six neighbours, weighted by `champignon`), shared among them by how much each has; the rest becomes
              food and heat as before. Nothing is made or lost.
1.11.0: also in the live world and in stacks of rooms. A window may name its axis and side (`axe`, `cote`), as
the live window does from what the 3D view shows (in a dish, `face` alone is read from the dish's picture), and
take a whole face (`taille` 'tout': the sun). In a stack, a closed wall between rooms stops the light; the other
walls let it through. PROPOSALS, all of them: the recipe of the traits, the amounts below, windows in the
middle of a face, heat leaving by every face, which walls stop the light.
"""
import numpy as np

LUMIERE = dict(flux=.01, absorption=3., rayonnement=.02)          # per window cell per step; per unit of matter; per step
CHAMPIGNONS = dict(efficacite=.8, demi=.5)
TRANSIT = dict(tours=0, taux=.16, demi=.5, temoin=None)        # 1.22.0, PROPOSAL: off unless `tours` is set
FACES = {'avant': (0, 0), 'arrière': (0, 1), 'haut': (1, 0), 'bas': (1, 1), 'gauche': (2, 0), 'droite': (2, 1)}
RADII = {'petit': 2, 'moyen': 3, 'grand': 5}               # 'tout': the whole face
GAIN = 1.7


def _recipe(k, seed):
    w = np.random.default_rng(seed).normal(size=64)[:k]
    return w / np.linalg.norm(w)


def traits(P, Q):
    """(chlorophylle, champignon) of each rule, each between 0 and 1."""
    P, Q = np.atleast_2d(np.asarray(P, float)), np.atleast_2d(np.asarray(Q, float))
    chloro = np.clip((P - .5) @ _recipe(P.shape[1], 1309) * GAIN + .5, 0, 1)
    champi = np.clip((Q - .5) @ _recipe(Q.shape[1], 2711) * GAIN + .5, 0, 1)
    return chloro, champi


def roles(P, Q, i):
    """The words for rule i: 'plante', 'champignon', both, or none."""
    c, f = traits(P[i:i + 1], Q[i:i + 1])
    return [w for w, v in (('plante', c[0]), ('champignon', f[0])) if v >= .5]


def on(settings):
    return bool(settings.get('lumiere') or settings.get('champignons'))


def side_of(w):
    """(axis, 0 for the low side or 1 for the high side) of a window."""
    if 'axe' in w:
        return int(w['axe']), int(w['cote'])
    return FACES[w['face']]


def window_mask(shape2, size):
    """The cells of a window, as a 2D mask over the face (its two other axes, of sizes shape2): a disc in the middle
    of the face, or the whole face for 'tout'."""
    if size == 'tout':
        return np.ones(shape2, bool)
    r = RADII.get(size, size) if not isinstance(size, (int, float)) else size
    a, b = np.meshgrid(np.arange(shape2[0]), np.arange(shape2[1]), indexing='ij')
    return (a - (shape2[0] - 1) / 2) ** 2 + (b - (shape2[1] - 1) / 2) ** 2 <= r ** 2 + .5


def shine(u):
    """One step of light through every window: food on plants, heat on the rest. Returns the light absorbed."""
    cfg = dict(LUMIERE, **(u.settings.get('lumiere') or {}))
    if not cfg.get('fenetres'):
        return 0.
    shape = u.A.shape[1:]
    total = u.A.sum(axis=0)
    chloro = traits(u.P, u.Q)[0][u.G]
    taken = 0.
    for w in cfg['fenetres']:
        ax, high = side_of(w)
        dark = u.S.copy()                                      # rocks, and cells behind a wall that stops light
        for layer in (u.light_stops(ax, high) if hasattr(u, 'light_stops') else ()):
            cut = [slice(None)] * 3
            cut[ax] = layer
            dark[tuple(cut)] = True
        dense = np.where(dark, 1e9, total) * float(cfg['absorption'])
        I0 = float(cfg['flux']) * window_mask(tuple(s for a, s in enumerate(shape) if a != ax), w.get('taille', 'moyen'))
        d = np.moveaxis(dense, ax, 0)
        if high:
            d = d[::-1]
        out = np.exp(-np.cumsum(d, axis=0))                    # light left after each cell
        into = np.concatenate([np.ones((1,) + out.shape[1:]), out[:-1]])
        got = I0[None] * (into - out)
        if high:
            got = got[::-1]
        got = np.moveaxis(got, 0, ax)
        got[dark] = 0.                                         # a rock or a wall sends the light back out
        u.F += chloro * got
        u.H += (1 - chloro) * got
        taken += float(got.sum())
    rad = float(cfg['rayonnement'])
    edge = np.zeros(shape, bool)
    for ax in range(3):
        for side in (0, -1):
            cut = [slice(None)] * 3
            cut[ax] = side
            edge[tuple(cut)] = True
    gone = rad * u.H * edge
    u.H -= gone
    u.light_in += taken
    u.heat_out += float(gone.sum())
    return taken


def around(X, link):
    """X in each cell plus in its six neighbours where food can flow between them (walls and rocks cut it)."""
    out = X.copy()
    for ax in range(3):
        out += np.roll(X, -1, axis=ax) * link[ax] + np.roll(X * link[ax], 1, axis=ax)
    return out


def transit(u):
    """Fungi pass food along their own body (1.22.0, study 8; the owner: fungi "transit nutrients").
    settings['champignons']['transit'] = dict(tours, taux, demi, temoin). Each cell conducts food as much as it
    holds fungus: c = phi / (phi + demi), phi the matter of fungal rules there. Between two neighbouring cells the
    food flows down its own slope at the rate taux x min(c, c'), `tours` times a step, on top of the world's
    ordinary spreading. So food moves fast only along cells that both hold fungus: along a connected fungal body.
    temoin 'uniforme' (the control): the same conductance in total, spread evenly over every pair of cells food can
    flow between, so the same capacity to move food with no fungal path; with `capacites` (a list, one per step) the
    total is the one another world had at that step. Nothing is made or lost: what leaves a
    cell enters its neighbour. u.transit_moved adds up the food moved; u.transit_across the net food carried
    across the middle of the first axis, toward the low side. Returns the conductances used (three arrays)."""
    cfg = dict(TRANSIT, **((u.settings.get('champignons') or {}).get('transit') or {}))
    rounds = int(cfg['tours'])
    if rounds <= 0:
        return None
    total = u.A.sum(axis=0)
    phi = traits(u.P, u.Q)[1][u.G] * total
    c = phi / (phi + float(cfg['demi']))
    rate = min(float(cfg['taux']), 1 / 6)
    g = [rate * np.minimum(c, np.roll(c, -1, axis=ax)) * u.link[ax] for ax in range(3)]
    capacity = float(sum(x.sum() for x in g))
    if cfg.get('temoin') == 'uniforme':
        plan = cfg.get('capacites')                               # the capacity of the paired world, step by step (study 8)
        if plan is not None:
            capacity = float(plan[min(int(u.tick), len(plan) - 1)])
        links = float(sum(l.sum() for l in u.link))
        g = [(capacity / links if links else 0.) * u.link[ax] for ax in range(3)]
    if not hasattr(u, 'transit_capacity'):
        u.transit_capacity = []
    u.transit_capacity.append(capacity)
    F, mid = u.F, u.n // 2
    for _ in range(rounds):
        for ax in range(3):
            f = g[ax] * (np.roll(F, -1, axis=ax) - F)              # from the next cell to this one
            F += f - np.roll(f, 1, axis=ax)
            u.transit_moved = getattr(u, 'transit_moved', 0.) + float(np.abs(f).sum())
            if ax == 0:
                u.transit_across = getattr(u, 'transit_across', 0.) + float(f[mid - 1].sum())
    return g


def feed_fungi(u, lost):
    """Give fungi their share of the matter breaking down around them. Returns what they took, per cell
    (the caller turns the rest into food and heat)."""
    cfg = dict(CHAMPIGNONS, **(u.settings.get('champignons') or {}))
    total = u.A.sum(axis=0)
    phi = traits(u.P, u.Q)[1][u.G] * total
    if not phi.any():
        return np.zeros_like(lost)
    S = around(phi, u.link)
    taken = float(cfg['efficacite']) * S / (S + float(cfg['demi'])) * lost
    share = np.where(S > 0, taken / np.maximum(S, 1e-300), 0.)
    got = phi * around(share, u.link)                          # sums to what was taken: the neighbourhood is symmetric
    u.A += u.A / np.maximum(total, 1e-300)[None] * got[None]   # into the fungus's own channels
    return taken
