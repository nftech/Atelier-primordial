"""Gravity and boiling (1.15.0).

The owner: "What about boiling matter and gravity?" His choices: boiling is both heat that stirs matter where it
stands and a vapour that rises; gravity is both the same pull on all matter and heavy and light rules; in the big
world, in stacks and in Petri dishes, each one switched on or off. And: "we should simulate regular things with our
models and see if our measures are far off in ratio" (temoins.py).

**Down** is the bottom of the 3D view: array axis 0 going down in a cube or a dish, axis 2 going down in a stack.

**Gravity** (settings['gravite']) adds to every cell's move, each step, a pull down of `force` cells per step
times the weight of the cell's rule. This world has no inertia: each step a cell's matter moves by what pulls it,
as a grain in honey does, not as a stone in air. So a body falls at a steady speed, not faster and faster.
- poids 'egal': every rule weighs 1.
- poids 'regles': each rule weighs between 1 - ecart and 1 + ecart, read from its numbers P and Q by a fixed
  recipe (like the light traits): heavier ones push down harder; at the floor, crowding sorts them.
- sol: with gravity on, the walls at the top and the bottom of a cube are closed (a floor; otherwise matter would
  fall out of the bottom and back in at the top, through the open walls).

**Boiling** (settings['ebullition']), where a cell's heat H is over `seuil`:
- agitation: the matter there gets a random push each step, as large as `agitation` times how far the heat is over
  the threshold (up to twice it): it stirs where it stands, and calms down when it cools.
- vapeur: a part of the matter boils off into vapour (it no longer carries a rule), and takes some heat with it
  (`latent` units of heat per unit of matter): boiling cools the hot place. Vapour rises (`monte` of it goes one
  cell up each step, never into rock, through a closed wall or a closed barrier), spreads like food and heat, and
  where it is cool it condenses: into food, giving back the heat it took. A cycle, as for water.
Nothing is made or lost: the vapour is counted in total().
PROPOSALS: every number in GRAVITE and EBULLITION, the recipe of the weights.
"""
import numpy as np

GRAVITE = dict(force=.05, poids='egal', ecart=.75, sol=True)
EBULLITION = dict(seuil=.05, agitation=.3, vapeur=.02, latent=1., monte=.3, condense=.05, diffusion=.1)
GAIN = 1.7


def gravity(settings):
    g = (settings or {}).get('gravite')
    return dict(GRAVITE, **g) if g else None


def boiling(settings):
    b = (settings or {}).get('ebullition')
    return dict(EBULLITION, **b) if b else None


def prepare(settings):
    """Settings with a floor when gravity asks for one (the walls of axis 0 closed). Returns a new dict."""
    s = dict(settings)
    g = gravity(s)
    if g and g.get('sol', True):
        walls = list(np.asarray(s.get('murs', (0, 0, 0))).ravel()[:3])
        walls += [0] * (3 - len(walls))
        walls[0] = 1
        s['murs'] = tuple(int(bool(w)) for w in walls)
    return s


def weights(P, Q, ecart=GRAVITE['ecart']):
    """The weight of each rule, between 1 - ecart and 1 + ecart, from its numbers (a fixed recipe)."""
    P, Q = np.atleast_2d(np.asarray(P, float)), np.atleast_2d(np.asarray(Q, float))
    PQ = np.concatenate([P, Q], axis=1)
    w = np.random.default_rng(4241).normal(size=PQ.shape[1])
    t = np.clip((PQ - .5) @ (w / np.sqrt(len(w))) * GAIN + .5, 0, 1)
    return 1 + ecart * (2 * t - 1)


def down_axis(u):
    return 2 if hasattr(u, 'barriers') and not hasattr(u, 'grid') else 0      # a grid lies flat: down is axis 0


def add_to_moves(u, d, move):
    """Gravity and the stirring of boiling, added to the moves d (C, X, Y, Z, 3); clipped to `move` again."""
    g, b = gravity(u.settings), boiling(u.settings)
    if not g and not b:
        return d
    d = d.copy()
    if g:
        if g.get('poids_par_regle') is not None:                     # given rule by rule (the témoins)
            w = np.resize(np.asarray(g['poids_par_regle'], float), len(u.P))
        else:
            w = np.ones(len(u.P)) if g['poids'] == 'egal' else weights(u.P, u.Q, g['ecart'])
        d[..., down_axis(u)] -= float(g['force']) * w[u.G][None]
    if b and b['agitation'] > 0:
        hot = np.clip((u.H - b['seuil']) / b['seuil'], 0, 2)
        if hot.any():
            push = u.rng.normal(size=u.G.shape + (3,))
            push /= np.maximum(np.linalg.norm(push, axis=-1, keepdims=True), 1e-12)
            d += (float(b['agitation']) * hot)[None, ..., None] * push[None]
    return np.clip(d, -move, move)


def vapour(u):
    """Boiling off, rising, spreading and condensing, once a step (after the other exchanges)."""
    b = boiling(u.settings)
    if not b:
        return
    if getattr(u, 'vap', None) is None or u.vap.shape != u.G.shape:
        u.vap = np.zeros(u.G.shape)
    up = down_axis(u)
    if b['vapeur'] > 0:
        hot = np.clip((u.H - b['seuil']) / b['seuil'], 0, 2)
        boil = float(b['vapeur']) * hot[None] * u.A                    # matter that boils off, per channel
        heat = boil.sum(axis=0) * float(b['latent'])
        scale = np.where(heat > u.H, u.H / np.maximum(heat, 1e-300), 1.)   # never more heat than is there
        boil *= scale[None]
        heat *= scale
        u.A = u.A - boil
        u.H = u.H - heat
        u.vap = u.vap + boil.sum(axis=0) + heat
    link = u.link
    rise = float(b['monte']) * u.vap * link[up]                       # one cell up, where the way is open
    u.vap = u.vap - rise + np.roll(rise, 1, axis=up)
    D = min(float(b['diffusion']), 1 / 6)
    for ax in range(3):
        f = D * (np.roll(u.vap, -1, axis=ax) - u.vap) * link[ax]
        u.vap = u.vap + f - np.roll(f, 1, axis=ax)
    cool = np.clip(1 - u.H / b['seuil'], 0, 1)
    rain = float(b['condense']) * cool * u.vap
    u.vap = u.vap - rain
    share = float(b['latent']) / (1 + float(b['latent']))
    u.F = u.F + rain * (1 - share)
    u.H = u.H + rain * share


def vapour_total(u):
    v = getattr(u, 'vap', None)
    return 0. if v is None else float(v.sum())
