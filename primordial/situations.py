"""Situations (1.14.0): worlds that are not a cube filled evenly, and things that happen during a run.

The owner: "I need automated situations, barriers, holes, I need something else than a matrix to fill a matrix,
it's too homogenous: waves, chaos, bézier". His choices: the shapes draw the walls and their holes, where the
matter starts, and the food, heat and light; and both a series of worlds run one after another and events during
a world.

Three ways to draw a shape in the cube, each from its own seed (the same seed always gives the same shape):
  vagues   a few waves crossing the cube (sines with whole numbers of waves along each side, so they join across
           the open walls). Walls: the thin sheets where a wave crosses zero, with holes where another is high.
  chaos    the Lorenz attractor (a curve that never repeats itself) drawn as a tube; or the logistic map
           x -> r x (1 - x) run in every cell with r changing across the cube: ordered in places, chaotic in others.
  bezier   smooth curves (cubic Bézier) drawn as tubes, and curved sheets (bicubic Bézier patches) with holes.
Each can be used for:
  murs     solid cells (S), at most MAX_WALLS of the cube: nothing enters them, light stops on them.
  matiere  where the matter starts, instead of the grid of cubes; the rules take bands of it in turn. The matter
           has the same total as the grid of cubes would have had.
  champs   the terrain's stores of food (Tf) and of heat (Th), laid along a shape and released slowly (the same
           springs as the lab's terrain), and sometimes a window of light on one face.
Events during a run, each at a step:
  trou              a hole opens in a wall (the solid cells in a ball become empty)
  barriere          a curved wall goes up (a Bézier sheet): matter already there is not removed, it can only leave
  vague_nourriture  a front crosses the cube; where it passes, the food stores release ten times faster
  lumiere           the window is switched off, or on again
Nothing is made or lost: walls change only where things can go, the food wave only releases what the stores hold,
light in and heat out are counted as before (total() - light_in + heat_out stays the same).
A situation is a recipe (a small dict, written as recette.json): its seed, the physics (one of the nine kept
worlds), the shape for each use, the events. `build` makes the world from it, `Events` plays its events.
1.14.0: one cube only, not stacks of rooms. PROPOSALS: every number below and every number `draw` picks.
"""
import numpy as np

FORMS = ('vagues', 'chaos', 'bezier')
USES = ('murs', 'matiere', 'champs')
EVENTS = ('trou', 'barriere', 'vague_nourriture', 'lumiere')
MAX_WALLS = .2                  # share of the cube that may be solid
MATTER_SHARE = .12              # share of the cube where matter starts
FOOD, HEAT = 1., .3             # stores: food and heat, against the matter of the bodies (as the lab's terrain)
WAVE_RELEASE = 10.              # how much faster the stores release where a food wave passes
WAVE_WIDTH = 3.                 # cells


def _grid(n):
    return np.indices((n, n, n)).astype(float)


def _blur(field, sigma):
    """Gaussian blur across open walls (FFT)."""
    n = field.shape[0]
    k = np.fft.fftfreq(n)
    kk = k[:, None, None] ** 2 + k[None, :, None] ** 2 + k[None, None, :] ** 2
    return np.real(np.fft.ifftn(np.fft.fftn(field) * np.exp(-2 * (np.pi * sigma) ** 2 * kk)))


def _splat(points, n, sigma):
    """Points (m, 3) drawn into the cube, softened: a tube or a sheet, 0 to 1."""
    grid = np.zeros((n, n, n))
    idx = np.round(points).astype(int) % n
    np.add.at(grid, tuple(idx.T), 1.)
    out = _blur(grid, sigma)
    return np.clip(out / max(out.max(), 1e-12), 0, 1)


def _norm(x):
    lo, hi = float(x.min()), float(x.max())
    return (x - lo) / (hi - lo) if hi > lo else np.zeros_like(x)


# ---------------------------------------------------------------- the three shapes
def waves(n, rng, count=3):
    """A few waves crossing the cube, -1 to 1 (whole numbers of waves per side: they join across open walls)."""
    X = _grid(n)
    out = np.zeros((n, n, n))
    for _ in range(count):
        k = rng.integers(-3, 4, size=3)
        while not k.any():
            k = rng.integers(-3, 4, size=3)
        out += np.sin(2 * np.pi * np.tensordot(k, X, axes=1) / n + rng.uniform(0, 2 * np.pi))
    return out / count


def lorenz(n, rng, steps=6000, sigma=1.):
    """The Lorenz attractor (sigma 10, rho 28, beta 8/3), turned at random, drawn as a tube, 0 to 1."""
    p = np.array([1., 1., 1.]) + rng.normal(0, .1, 3)
    dt, pts = .005, []
    f = lambda v: np.array([10 * (v[1] - v[0]), v[0] * (28 - v[2]) - v[1], v[0] * v[1] - 8 / 3 * v[2]])
    for i in range(steps + 1000):
        k1 = f(p); k2 = f(p + dt / 2 * k1); k3 = f(p + dt / 2 * k2); k4 = f(p + dt * k3)
        p = p + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        if i >= 1000:
            pts.append(p)
    pts = np.array(pts)
    q, _ = np.linalg.qr(rng.normal(size=(3, 3)))              # a random turn
    pts = (pts - pts.mean(axis=0)) @ q
    pts = pts / np.abs(pts).max() * (.42 * n) + n / 2
    return _splat(pts, n, sigma)


def logistic(n, rng):
    """x -> r x (1 - x) run 300 times in every cell, r from 3.5 (ordered) to 4 (chaotic) along a wave: 0 to 1."""
    r = 3.5 + .5 * _norm(waves(n, rng, 2))
    x = .5 + .01 * _norm(waves(n, rng, 2))
    for _ in range(300):
        x = r * x * (1 - x)
    return x


def chaos(n, rng):
    return lorenz(n, rng) if rng.random() < .5 else logistic(n, rng)


def bezier_curve(n, rng, count=3, sigma=1.):
    """A few cubic Bézier curves through the cube, drawn as tubes, 0 to 1."""
    t = np.linspace(0, 1, 600)[:, None]
    pts = []
    for _ in range(count):
        c = rng.uniform(.1 * n, .9 * n, size=(4, 3))
        pts.append((1 - t) ** 3 * c[0] + 3 * (1 - t) ** 2 * t * c[1] + 3 * (1 - t) * t ** 2 * c[2] + t ** 3 * c[3])
    return _splat(np.concatenate(pts), n, sigma)


def bezier_sheet(n, rng, holes=4, hole_radius=None):
    """A curved sheet across the cube (a bicubic Bézier patch, its edges at the walls), two cells thick, with round
    holes: a bool mask."""
    ax = int(rng.integers(3))
    others = [a for a in range(3) if a != ax]
    ctrl = np.zeros((4, 4, 3))
    for i in range(4):
        for j in range(4):
            ctrl[i, j, others[0]] = i / 3 * (n - 1)
            ctrl[i, j, others[1]] = j / 3 * (n - 1)
            ctrl[i, j, ax] = n / 2 + rng.normal(0, n / 6)
    m = 4 * n
    u = np.linspace(0, 1, m)
    B = np.stack([(1 - u) ** 3, 3 * (1 - u) ** 2 * u, 3 * (1 - u) * u ** 2, u ** 3], axis=1)    # (m, 4)
    pts = np.einsum('ai,bj,ijk->abk', B, B, ctrl).reshape(-1, 3)
    pts[:, ax] = np.clip(pts[:, ax], 1, n - 2)
    sheet = np.zeros((n, n, n), bool)
    idx = np.round(pts).astype(int) % n
    sheet[tuple(idx.T)] = True
    sheet |= np.roll(sheet, 1, axis=ax)                         # two cells thick
    hr = hole_radius or max(2, n // 10)
    X = _grid(n)
    for p in pts[rng.choice(len(pts), size=holes, replace=False)]:
        d = sum(((X[a] - p[a] + n / 2) % n - n / 2) ** 2 for a in range(3))
        sheet[d <= hr * hr] = False
    return sheet


# ---------------------------------------------------------------- shapes for each use
def wall_mask(form, n, rng):
    """Solid cells for a form: at most MAX_WALLS of the cube."""
    if form == 'vagues':
        a, b = waves(n, rng), waves(n, rng)
        mask = (np.abs(a) < .1) & (b < .55)                     # sheets where a wave crosses zero; holes where another is high
    elif form == 'chaos':
        c = chaos(n, rng)
        mask = c > np.quantile(c, 1 - .5 * MAX_WALLS) if c.std() > 0 else np.zeros((n, n, n), bool)
    elif form == 'bezier':
        mask = bezier_sheet(n, rng) | bezier_sheet(n, rng)
    else:
        return np.zeros((n, n, n), bool)
    cap = int(MAX_WALLS * mask.size)
    if mask.sum() > cap:                                          # never more than MAX_WALLS: drop cells at random
        idx = np.flatnonzero(mask)
        mask.ravel()[rng.choice(idx, size=len(idx) - cap, replace=False)] = False
    return mask


def soft_field(form, n, rng):
    """A field 0 to 1 for a form: where matter starts, where food or heat is stored."""
    if form == 'vagues':
        return _norm(waves(n, rng)) ** 3
    if form == 'chaos':
        return _norm(chaos(n, rng))
    if form == 'bezier':
        return bezier_curve(n, rng, sigma=1.5)
    return np.zeros((n, n, n))


# ---------------------------------------------------------------- the recipe, the world, the events
def draw(rng, n, steps, presets=9, uses=USES, forms=FORMS, events=True):
    """A situation at random, for the series. Every number a PROPOSAL."""
    pick = lambda: str(forms[int(rng.integers(len(forms)))])
    seed = lambda: int(rng.integers(0, 2 ** 31))
    r = dict(format='primordial-situation/1', graine=seed(), monde=int(rng.integers(presets)), cote=int(n), pas=int(steps),
             murs=dict(forme=pick(), graine=seed()) if 'murs' in uses else None,
             matiere=dict(forme=pick(), graine=seed()) if 'matiere' in uses else None,
             champs=dict(nourriture=dict(forme=pick(), graine=seed()), chaleur=dict(forme=pick(), graine=seed()),
                         fenetre=(dict(axe=int(rng.integers(3)), cote=int(rng.integers(2)),
                                       taille=str(rng.choice(['moyen', 'grand', 'tout']))) if rng.random() < .5 else None))
             if 'champs' in uses else None, evenements=[])
    if events:
        kinds = [k for k in EVENTS if (k != 'trou' or r['murs']) and (k != 'vague_nourriture' or r['champs'])
                 and (k != 'lumiere' or (r['champs'] and r['champs']['fenetre']))]
        for _ in range(int(rng.integers(1, 4))):
            k = str(kinds[int(rng.integers(len(kinds)))])
            ev = dict(pas=int(rng.integers(int(.2 * steps), max(int(.8 * steps), int(.2 * steps) + 1))), quoi=k, graine=seed())
            if k == 'vague_nourriture':
                ev['duree'] = int(rng.integers(max(steps // 10, 2), max(steps // 4, 3)))
            r['evenements'].append(ev)
        r['evenements'].sort(key=lambda e: e['pas'])
    return r


def settings_for(recipe, base):
    """The physics of the world, with what the situation needs: exchanges and an empty terrain when it stores food
    and heat, a window when it has one."""
    s = dict(base)
    s['seed'] = int(recipe['graine'])
    ch = recipe.get('champs')
    if ch:
        s['echanges'] = dict(s.get('echanges') or {})
        s['terrain'] = dict(murs=0, gisements=0, sources=0)       # the springs, without the lab's own terrain shapes
        if ch.get('fenetre'):
            s['lumiere'] = dict(fenetres=[dict(ch['fenetre'])])
    elif recipe.get('murs'):
        s['terrain'] = dict(murs=0, gisements=0, sources=0)
    return s


def build(recipe, base):
    """The world of a situation. base: the physics (settings of one of the kept worlds)."""
    from . import univers3d as U
    n = int(recipe['cote'])
    u = U.Universe(settings_for(recipe, base), n=n)
    body = float(u.A.sum())                                       # what the grid of cubes would have had
    if recipe.get('murs'):
        w = recipe['murs']
        u.S = wall_mask(w['forme'], n, np.random.default_rng(w['graine']))
    if recipe.get('matiere'):
        m = recipe['matiere']
        rng = np.random.default_rng(m['graine'])
        f = soft_field(m['forme'], n, rng)
        f[u.S] = 0
        where = f > np.quantile(f, 1 - MATTER_SHARE) if f.max() > 0 else np.zeros_like(f, bool)
        A = np.zeros_like(u.A)
        A[:, where] = rng.uniform(.3, 1., (u.C, int(where.sum()))) * f[where][None]
        if A.sum() > 0:
            A *= body / A.sum()
        d = rng.normal(size=3)                                    # the rules take bands across the shape, in turn
        proj = np.tensordot(d / np.linalg.norm(d), _grid(n), axes=1)
        bands = np.linspace(proj[where].min(), proj[where].max(), len(u.P) + 1)[1:-1] if where.any() else []
        G = np.zeros((n, n, n), np.int32)
        G[where] = np.searchsorted(bands, proj[where]).astype(np.int32) % len(u.P)
        u.A, u.G = A, G
    u.A[:, u.S] = 0
    if u.A.sum() > 0 and u.A.sum() != body and not recipe.get('matiere'):
        u.A *= body / u.A.sum()                                   # walls took some cells: the same matter all the same
    ch = recipe.get('champs')
    if ch:
        for key, share, name in (('nourriture', FOOD, 'Tf'), ('chaleur', HEAT, 'Th')):
            c = ch[key]
            f = soft_field(c['forme'], n, np.random.default_rng(c['graine']))
            f[u.S] = 0
            setattr(u, name, f / f.sum() * share * body if f.sum() > 0 else np.zeros_like(f))
    for X in (u.F, u.H, u.Tf, u.Th):
        X[u.S] = 0
    u._links()
    u.situation = recipe
    return u


class Events:
    """Plays a situation's events: call `before(u)` before each step."""

    def __init__(self, recipe):
        self.todo = sorted(recipe.get('evenements') or [], key=lambda e: e['pas'])
        self.waves, self.done, self.window = [], [], None

    def before(self, u):
        while self.todo and self.todo[0]['pas'] <= u.tick:
            ev = self.todo.pop(0)
            self.done.append(dict(ev, fait=self._apply(ev, u)))
        # A wave that has crossed is dropped by identity: list.remove compared it with the others, arrays inside,
        # and failed when two waves were crossing at once (the owner's series of 4 December 2026, situation 3).
        self.waves = [w for w in self.waves if u.tick < w['fin']]
        for w in list(self.waves):                                 # food fronts crossing the cube
            pos = (u.tick - w['debut']) / max(w['fin'] - w['debut'], 1) * u.n
            band = np.abs((w['x'] - pos + u.n / 2) % u.n - u.n / 2) < WAVE_WIDTH / 2
            rate = min(float(getattr(u, 'terrain', {}).get('debit', .002)) * (WAVE_RELEASE - 1), 1.)
            out = rate * u.Tf * band
            u.Tf -= out
            u.F += out

    def _apply(self, ev, u):
        """Returns a short text of what happened."""
        rng = np.random.default_rng(ev.get('graine', 0))
        n = u.n
        if ev['quoi'] == 'trou':
            cells = np.argwhere(u.S)
            if not len(cells):
                return 'aucun mur'
            c = cells[rng.integers(len(cells))]
            r = max(2, n // 12)
            X = _grid(n)
            d = sum(((X[a] - c[a] + n / 2) % n - n / 2) ** 2 for a in range(3))
            hole = u.S & (d <= r * r)
            u.S = u.S & ~hole
            u._links()
            return f'trou de {int(hole.sum())} cases autour de {tuple(int(x) for x in c)}'
        if ev['quoi'] == 'barriere':
            sheet = bezier_sheet(n, rng, holes=2)
            new = sheet & ~u.S
            if (u.S | new).mean() > MAX_WALLS:
                return 'pas de barrière : les murs prennent déjà assez de place'
            u.S = u.S | new
            u._links()
            return f'barrière de {int(new.sum())} cases'
        if ev['quoi'] == 'vague_nourriture':
            d = rng.normal(size=3)
            d /= np.linalg.norm(d)
            x = np.tensordot(d, _grid(n), axes=1) % n
            self.waves.append(dict(x=x, debut=u.tick, fin=u.tick + int(ev.get('duree', 100))))
            return f"vague de nourriture pendant {int(ev.get('duree', 100))} pas"
        if ev['quoi'] == 'lumiere':
            if u.settings.get('lumiere'):
                self.window = u.settings['lumiere']
                u.settings = dict(u.settings, lumiere=None)
                return 'lumière éteinte'
            if self.window:
                u.settings = dict(u.settings, lumiere=self.window)
                return 'lumière rallumée'
            return 'pas de fenêtre'
        return 'inconnu'


def picture(u, ax=0):
    """Three planes through the middle of the world, side by side: walls grey, matter in the colour of its rule,
    food stores green, heat stores orange. (h, w, 3) uint8."""
    from .univers import colours
    n = u.n
    col = colours(np.asarray(u.P, float))
    total = u.A.sum(axis=0)
    panels = []
    for a in range(3):
        t = np.take(total, n // 2, axis=a)
        g = np.take(u.G, n // 2, axis=a)
        s = np.take(u.S, n // 2, axis=a)
        tf = np.take(u.Tf, n // 2, axis=a)
        th = np.take(u.Th, n // 2, axis=a)
        img = np.zeros((n, n, 3)) + np.array([12., 14., 21.])
        food = np.clip(tf / max(float(u.Tf.max()), 1e-12), 0, 1)[..., None] ** .5
        heat = np.clip(th / max(float(u.Th.max()), 1e-12), 0, 1)[..., None] ** .5
        img = img * (1 - .6 * food) + np.array([60., 170., 70.]) * .6 * food
        img = img * (1 - .35 * heat) + np.array([230., 130., 40.]) * .35 * heat
        light = np.clip(t, 0, 1)[..., None] ** .6
        img = img * (1 - light) + col[np.clip(g, 0, len(col) - 1)] * 255 * light
        img[s] = (120, 124, 138)
        k = max(1, 300 // n)
        panels.append(np.kron(np.clip(img, 0, 255).astype(np.uint8), np.ones((k, k, 1), np.uint8)))
        panels.append(np.zeros((panels[-1].shape[0], 8, 3), np.uint8))
    return np.concatenate(panels[:-1], axis=1)


def describe(recipe):
    """The recipe in a few French words."""
    parts = []
    if recipe.get('murs'):
        parts.append(f"murs : {recipe['murs']['forme']}")
    if recipe.get('matiere'):
        parts.append(f"matière : {recipe['matiere']['forme']}")
    ch = recipe.get('champs')
    if ch:
        parts.append(f"nourriture : {ch['nourriture']['forme']}, chaleur : {ch['chaleur']['forme']}"
                     + (', une fenêtre' if ch.get('fenetre') else ''))
    if recipe.get('evenements'):
        parts.append('événements : ' + ', '.join(f"{e['quoi']} au pas {e['pas']}" for e in recipe['evenements']))
    return ' · '.join(parts) or 'cube rempli comme avant'
