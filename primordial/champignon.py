"""A mushroom: a fungus that lives in the soil, grows a fruiting body up into the air, and lets spores go (1.22.0).

The owner: "I wanted to grow a mushroom first"; "focus on the mushroom by making space for spores and fruit body to
grow out of my rules space"; "I dont think mycelium and mushroom need any plant". It needs the air and the wet soil
(air.py). The fungi are the engine's own: a rule is a fungus when its fungus trait, read from its own numbers
(lumiere.traits), is 0.5 or more; its strength below is that trait, so a rule more strongly a fungus builds and
sporulates faster. The mushroom comes out of the rules.

The loop, each step, after the engine's step and the room of air.py:
1. THE MYCELIUM is the fungal matter in the soil, moved by the engine as any matter. It eats the soil's food (the
   engine's exchanges; eaten soil opens room, air.py) and the matter breaking down (the engine's fungi).
2. A COLONY IS READY where the fungal matter in the soil under a square of side 2 `voisinage` + 1 (the whole depth of
   the soil) reaches `seuil` units. At most `max_champignons` mushrooms grow at once, each at the richest place of its
   colony (far enough apart that their caps do not meet), and each takes the rule that holds most of the matter under it.
3. THE FRUITING BODY IS TISSUE: matter the colony has carried up and built into a firm body. The engine's flow does
   not move it, as a real mushroom keeps its shape (a choice: without it, the flow pulled every stipe back into the
   ball within a few steps). Each step a mushroom draws `pousse` x trait of the fungal matter under it out of the
   soil (taken from those cells in proportion) and builds with it, each cell filled to `plein`: first a cord through
   the soil from the top of the colony up to the ground (as hyphae gather into a cord), then the stipe, straight up
   from the ground, `hauteur` cells; then the cap, a disc of radius `chapeau` at the top. The body takes room as matter does: free matter is pushed out of it (air.py).
4. SPORES: once the cap is built the mushroom is mature. Every `chaque` steps each cap cell lets one spore go, of
   `taille` units times the trait, taken from the cap. A spore keeps its rule and its channels. The owner: "air is
   moving, we dont have complex thermodynamics ... air would be blown from above and cause normal distribution
   dispersion of physical items in air only". So the air blows from above: each step a spore is pushed down
   `souffle` cells and scattered by a normal draw of standard deviation `alea` cells along each axis (`vent`, a
   steady wind, is zero: storms come later). Nothing is made heavier. At most `max_spores` in the air at once.
5. LANDING: a spore that reaches the soil (or rock, or the bottom, or a fruiting body) lands: its matter joins that
   cell. In an empty cell, or one holding less matter than the spore, its rule takes the cell: a new colony can start.
GENERATIONS. When a mushroom matures, its spores get a rule of their own: a copy of the mushroom's rule (the same
numbers), recorded as its child, as a mutation is. The first colony is generation 1; a mushroom is of the generation
of the rule it is built from (a rule born by mutation keeps its parent's generation); its spores are of the next one.
So a colony or a mushroom of generation 2 grew from spores, wherever it stands.
6. ROT: `vie` steps after it matured, the mushroom rots: what is left of it becomes food where it stood (the engine's
   food spreads and is eaten again). The loop closes.
Nothing is made or lost: the tissue and the spores in the air are counted in total().
PROPOSALS, all the numbers and every step above. Not yet: gills, a body that can break or be eaten, spores that wait
for moisture, fungi that need a partner (lichens), dust and other light things the air could carry.
"""
import numpy as np

from .lumiere import traits

FRUCTIFICATION = dict(inoculum=0, seuil=20., voisinage=2, max_champignons=3, pousse=.004, plein=.5, hauteur=8,
                      chapeau=3, chaque=4, taille=.02, souffle=.12, alea=.6, vent=(0., 0., 0.), max_spores=3000, vie=300)
EMPTY = 1e-6


def config(settings):
    f = (settings or {}).get('fructification')
    if not f:
        return None
    return dict(FRUCTIFICATION, **(f if isinstance(f, dict) else {}))


def prepare(u, fresh=True):
    """fresh: with `inoculum` (a radius), the world starts from one colony in the middle of the soil, nothing else."""
    u.fruit_cfg = cfg = config(u.settings)
    u.tissue = np.zeros(u.G.shape)                      # the fruiting bodies' matter
    u.tissue_rule = np.full(u.G.shape, -1, np.int64)
    u.mushrooms = []                                    # dicts: y, z, rule, tip, stage, matured
    u.spore_pos = np.zeros((0, 3))
    u.spore_mass = np.zeros((0, u.C))
    u.spore_rule = np.zeros(0, np.int64)
    u.spores_released = u.spores_landed = u.spores_new_colonies = u.mushrooms_rotted = 0
    u.spore_gen = {}                                    # rule of a line of spores: its generation
    u.mushroom_log = []                                 # every mushroom that matured: step, place, rule, generation
    r = cfg.get('inoculum')
    if fresh and r:
        n = np.array(u.G.shape)
        centre = np.array([max(u.ground - 1 - r, r), n[1] // 2, n[2] // 2])
        X, Y, Z = np.ogrid[:n[0], :n[1], :n[2]]
        ball = ((X - centre[0]) ** 2 + (Y - centre[1]) ** 2 + (Z - centre[2]) ** 2 <= r * r) & u.soil
        rule = int(np.bincount(u.G[ball].ravel()).argmax()) if ball.any() else 0
        u.A = np.where(ball[None], np.minimum(u.A, u.room[None] / u.C), 0.)
        u.A[:, ball] = np.maximum(u.A[:, ball], .5 * u.room[ball][None] / u.C)
        u.G = np.where(ball, rule, u.G).astype(u.G.dtype)


def generation(u, rule):
    """1 for the first colony's rules; a spore line's generation; a mutant's is its parent's."""
    seen = 0
    r = int(rule)
    while r >= 0 and seen < 10000:
        if r in u.spore_gen:
            return u.spore_gen[r]
        r = int(u.parent[r]) if r < len(u.parent) else -1
        seen += 1
    return 1


def _spore_line(u, rule):
    """A new rule for a mushroom's spores: its rule's numbers, its rule as parent."""
    new = len(u.P)
    u.P = np.concatenate([u.P, u.P[rule][None]])
    u.Q = np.concatenate([u.Q, u.Q[rule][None]])
    u.parent = np.concatenate([u.parent, [rule]])
    u.spore_gen[new] = generation(u, rule) + 1
    return new


def strength_of(u):
    """The fungus trait of each rule, 0 for a rule that is not a fungus (trait under 0.5)."""
    f = traits(u.P, u.Q)[1]
    return np.where(f >= .5, f, 0.)


def fungus_strength(u):
    return strength_of(u)[u.G]


def _box(X, r, axes=(1, 2)):
    """The sum over a square of side 2r + 1 in the plane of the two axes (open walls wrap, as the world does)."""
    out = np.zeros_like(X)
    for i in range(-r, r + 1):
        for j in range(-r, r + 1):
            out += np.roll(X, (i, j), axis=axes)
    return out


def _square(u, y, z, r):
    n1, n2 = u.G.shape[1:]
    ys = np.arange(y - r, y + r + 1) % n1 if not u.closed[1] else np.arange(max(0, y - r), min(n1, y + r + 1))
    zs = np.arange(z - r, z + r + 1) % n2 if not u.closed[2] else np.arange(max(0, z - r), min(n2, z + r + 1))
    return ys, zs


def _sites(u):
    """Step 2: where new mushrooms start."""
    cfg = u.fruit_cfg
    r = int(cfg['voisinage'])
    fungal = u.A.sum(axis=0) * (fungus_strength(u) > 0)
    column = _box(np.where(u.soil, fungal, 0.).sum(axis=0)[None], r)[0]
    g = u.ground
    if g >= u.G.shape[0]:
        return
    free_ground = ~u.S[g] & (u.tissue[g] <= 0)
    taken = [(m['y'], m['z']) for m in u.mushrooms]
    while len(u.mushrooms) < int(cfg['max_champignons']):
        cand = np.where(free_ground & (column >= float(cfg['seuil'])), column, -1.)
        for y, z in taken:                                     # no two mushrooms close together: their caps do not meet
            ys, zs = _square(u, y, z, max(2 * r, 2 * int(cfg['chapeau'])))
            cand[np.ix_(ys, zs)] = -1.
        if cand.max() < 0:
            return
        y, z = (int(v) for v in np.unravel_index(int(np.argmax(cand)), cand.shape))
        ys, zs = _square(u, y, z, r)
        under = np.zeros(u.G.shape, bool)
        under[np.ix_(np.arange(g), ys, zs)] = True
        under &= u.soil & (fungal > 0)
        rule = int(np.bincount(u.G[under].ravel(), weights=fungal[under]).argmax())
        dense = under & (fungal >= .1 * float(cfg['plein']))                   # the colony itself, not its traces
        layers = np.where(dense.any(axis=(1, 2)))[0]
        root = int(layers.max()) if len(layers) else g - 1                    # the top of the colony under it
        u.mushrooms.append(dict(y=y, z=z, rule=rule, tip=0, stage='pied', matured=None, root=root))
        taken.append((y, z))


def _plan(u, m):
    """The cells of mushroom m, in the order they are built: the stipe from the ground up, then the cap."""
    cfg, g, n0 = u.fruit_cfg, u.ground, u.G.shape[0]
    top = min(g + int(cfg['hauteur']) - 1, n0 - 1)
    cells = [(x, m['y'], m['z']) for x in range(m.get('root', g - 1) + 1, g)]     # the cord through the soil
    cells += [(x, m['y'], m['z']) for x in range(g, top + 1)]
    R = int(cfg['chapeau'])
    disc = []
    for dy in range(-R, R + 1):
        for dz in range(-R, R + 1):
            if (dy or dz) and dy * dy + dz * dz <= R * R:
                ys, zs = _square(u, m['y'] + dy, m['z'] + dz, 0)
                if len(ys) and len(zs):
                    disc.append((dy * dy + dz * dz, (top, int(ys[0]), int(zs[0]))))
    cells += [c for _, c in sorted(disc)]
    return [c for c in cells if not u.S[c]]


def build(u):
    """Step 3: each mushroom draws matter from the colony under it and builds its next cells."""
    cfg = u.fruit_cfg
    strength = strength_of(u)
    r, g = int(cfg['voisinage']), u.ground
    built = 0.
    for m in u.mushrooms:
        if m['stage'] not in ('pied', 'chapeau'):
            continue
        ys, zs = _square(u, m['y'], m['z'], r)
        sl = np.ix_(np.arange(g), ys, zs)
        A = u.A[(slice(None),) + sl]
        fungal = A.sum(axis=0) * (strength[u.G[sl]] > 0) * u.soil[sl]
        have = float(fungal.sum())
        want = float(cfg['pousse']) * float(strength[m['rule']]) * have
        plan = _plan(u, m)
        todo = [c for c in plan if u.tissue[c] < float(cfg['plein']) - 1e-12]
        if not todo:
            m['stage'], m['matured'] = 'mur', u.tick
            m['gen'] = generation(u, m['rule'])
            m['spores'] = _spore_line(u, m['rule'])
            strength = strength_of(u)
            u.mushroom_log.append(dict(pas=u.tick, y=m['y'], z=m['z'], regle=m['rule'], generation=m['gen']))
            continue
        need = sum(float(cfg['plein']) - u.tissue[c] for c in todo)
        take = min(want, need, have)
        if take <= 0:
            continue
        frac = np.where(fungal > 0, take / have, 0.)
        u.A[(slice(None),) + sl] = A - A * frac[None]
        left = take
        for c in todo:                                      # fill the next cells in order
            put = min(left, float(cfg['plein']) - u.tissue[c])
            u.tissue[c] += put
            u.tissue_rule[c] = m['rule']
            left -= put
            if left <= 1e-15:
                break
        cord = _cord(u, m)
        stipe = plan[cord:cord + int(cfg['hauteur'])]
        m['tip'] = sum(1 for c in stipe if u.tissue[c] >= float(cfg['plein']) - 1e-12)
        m['stage'] = 'chapeau' if m['tip'] >= len(stipe) else 'pied'
        built += take
    return built


def _cord(u, m):
    return max(0, u.ground - m.get('root', u.ground - 1) - 1)


def _cap_cells(u, m):
    plan = _plan(u, m)
    return plan[_cord(u, m) + int(u.fruit_cfg['hauteur']):] or plan[-1:]


def release(u):
    """Step 4: mature caps let spores go."""
    cfg = u.fruit_cfg
    if u.tick % int(cfg['chaque']):
        return 0
    strength = strength_of(u)
    out = 0
    for m in u.mushrooms:
        if m['stage'] != 'mur':
            continue
        for c in _cap_cells(u, m):
            if len(u.spore_rule) >= int(cfg['max_spores']):
                break
            take = min(float(cfg['taille']) * float(strength[m['rule']]), u.tissue[c])
            if take <= 0:
                continue
            u.tissue[c] -= take
            u.spore_pos = np.concatenate([u.spore_pos, np.array([c], float)])
            u.spore_mass = np.concatenate([u.spore_mass, np.full((1, u.C), take / u.C)])
            u.spore_rule = np.concatenate([u.spore_rule, [m.get('spores', m['rule'])]])
            out += 1
    u.spores_released += out
    return out


def drift(u):
    """Steps 4 and 5: the spores are blown and scattered; those that reach soil, rock, tissue or the bottom land."""
    if not len(u.spore_rule):
        return 0
    cfg = u.fruit_cfg
    n = np.array(u.G.shape)
    old = u.spore_pos
    move = np.asarray(cfg['vent'], float)[None] + float(cfg['alea']) * u.rng.normal(size=old.shape)
    move[:, 0] -= float(cfg['souffle'])                  # the air blows from above (down is the low side of axis 0)
    new = old + move
    for ax in range(3):                                   # closed walls hold them in; open walls wrap
        if u.closed[ax]:
            new[:, ax] = np.clip(new[:, ax], 0, n[ax] - 1)
        else:
            new[:, ax] %= n[ax]
    cell = np.clip(np.rint(new).astype(int), 0, n - 1)
    was = np.clip(np.rint(old).astype(int), 0, n - 1)
    ct = tuple(cell.T)
    hit_tissue = (u.tissue[ct] > 0) & ~np.all(cell == was, axis=1)
    blocked = u.soil[ct] | u.S[ct] | (new[:, 0] <= 0) | hit_tissue
    if blocked.any():
        at = np.where((u.S[ct] | hit_tissue)[:, None], was, cell)[blocked]   # into rock or a body: it stays before it
        m, r = u.spore_mass[blocked], u.spore_rule[blocked]
        for (x, y, z), mm, rr in zip(at, m, r):
            here = float(u.A[:, x, y, z].sum())
            u.A[:, x, y, z] += mm
            if here <= EMPTY or here < float(mm.sum()):
                u.G[x, y, z] = rr
                u.spores_new_colonies += 1
        u.spores_landed += int(blocked.sum())
    keep = ~blocked
    u.spore_pos, u.spore_mass, u.spore_rule = new[keep], u.spore_mass[keep], u.spore_rule[keep]
    return int(blocked.sum())


def rot(u):
    """Step 6: old mushrooms become food where they stood."""
    vie = int(u.fruit_cfg['vie'])
    for m in list(u.mushrooms):
        if m['stage'] == 'mur' and u.tick - m['matured'] >= vie:
            for c in _plan(u, m):
                if u.tissue_rule[c] == m['rule'] and u.tissue[c] > 0:
                    u.F[c] += u.tissue[c]
                    u.tissue[c] = 0.
                    u.tissue_rule[c] = -1
            u.mushrooms.remove(m)
            u.mushrooms_rotted += 1


def step(u):
    _sites(u)
    built = build(u)
    released = release(u)
    landed = drift(u)
    rot(u)
    u.last_fruit = dict(built=built, released=released, landed=landed)


def facts(u):
    """What the mushrooms do now."""
    strength = fungus_strength(u)
    tot = u.A.sum(axis=0)
    gens = np.array([generation(u, r) for r in range(len(u.P))]) if len(u.P) else np.ones(0, int)
    soil_fungus = np.where(u.soil, tot * (strength > 0), 0.)
    by_gen = np.bincount(gens[u.G].ravel(), weights=soil_fungus.ravel())
    return dict(champignons=len(u.mushrooms), murs=sum(1 for m in u.mushrooms if m['stage'] == 'mur'),
                generation_max=max([g['generation'] for g in u.mushroom_log], default=0),
                murs_par_generation={int(g): sum(1 for x in u.mushroom_log if x['generation'] == g)
                                     for g in sorted({x['generation'] for x in u.mushroom_log})},
                mycelium_par_generation={int(g): round(float(v), 3) for g, v in enumerate(by_gen) if g and v > 0},
                hauteur=max([m['tip'] for m in u.mushrooms], default=0),
                mycelium=float((tot * (strength > 0))[u.soil].sum()), corps_fruitier=float(u.tissue.sum()),
                spores_air=len(u.spore_rule), spores_lachees=u.spores_released, spores_posees=u.spores_landed,
                nouvelles_colonies=u.spores_new_colonies, pourris=u.mushrooms_rotted)


MONDE_SIDE, MONDE_SEED = 48, 2026
MONDE_NAME = 'Un champignon : sol mouillé, air, une colonie (graine 2026)'


def world():
    """(name, settings, side): the first mushroom. The physics of the kept world "Sphères" (calm bodies), only fungi,
    a closed jar of 48, wet rich soil in its lowest third, air above, one colony in the middle of the soil, the engine's
    exchanges (eating, breaking down) and fungi that eat what breaks down; no plants, no light (a fungus needs neither).
    "fixe": the live world's boxes do not change it, so everyone starts from the same world."""
    import json
    from pathlib import Path
    from . import reglages, regnes, univers3d as U
    worlds = {}
    for name in ('univers3d.json', 'univers3d_divisions.json'):
        path = Path(__file__).resolve().parent / 'data' / name
        if path.exists():
            worlds.update({w['name']: U.from_json(w['settings']) for w in json.loads(path.read_text(encoding='utf-8'))})
    s = regnes.ecosystem(worlds[reglages.KEPT['spheres']], ('champignon',), MONDE_SIDE, MONDE_SEED)
    s.update(lumiere=None, terrain=None, murs=(1, 1, 1), air=dict(sol=.33), fructification=dict(FRUCTIFICATION, inoculum=4),
             fixe=True)
    return MONDE_NAME, s, MONDE_SIDE
