"""The Flow-Lenia universe of univers.py, in three dimensions, written to run live.

Same step: channels, rules that travel with the matter, negotiation, mutations (see univers.py
and the paper, arXiv 2505.15998v4). One world, a cube with Pac-Man walls. NumPy only.

What changes in 3D, all PROPOSALS (the paper is in 2D):
  - kernels are shells; their radius is drawn between 4 and 10 voxels (the 2D radii would fill the cube);
  - the slope is the 3D Sobel divided by 4, so a flow is about as strong as in 2D;
  - a cell's matter is dropped on its 27 nearest cells: its move per step is held to 0.85 voxel
    (0.87 in 2D), which keeps every bit of it inside those 27 cells, so matter is exactly conserved;
  - the negotiation's random draw uses one random number per sending cell and step, not one per
    pair of cells: each cell still chooses fairly among its senders, at a 27th of the cost.

Walls: each direction is either a Pac-Man wall (what leaves by one face comes back by the opposite one) or
closed (settings['murs'], one 0/1 per axis): a closed wall is solid, matter neither crosses it nor feels
across it. Closing one direction makes a slab between a floor and a ceiling, two a channel, three a box.

Exchanges (settings['echanges'], off when absent; every rate a PROPOSAL):
  food F and heat H are fields of the world. Where a species thrives (its affinity U_c > 0) and matter is
  already there, it turns food (rate `manger`) and heat (rate `thermo`) into its own matter. Everywhere its
  matter slowly breaks down (rate `defaire`, faster where U_c < 0): a share `part_chaleur` becomes heat,
  the rest food. Heat cools into food (rate `refroidir`), and a share of it is lost (rate `perte`, 1.18.0: it leaves
  the world as radiation, counted in heat_out with the faces' radiation). Food and heat spread (rate `diffusion`).
Terrain (settings['terrain'], off when absent): the lab's shells and plates become solid walls that matter,
  food and heat cannot enter; its masses become deposits of food, its heat points stores of heat, each
  releasing a share `debit` of what it holds at every step.
Nothing is made or lost: bodies + food + heat + what the terrain still holds stays the same (total()).

Arrays: A (C, X, Y, Z), G (X, Y, Z), F, H, Tf, Th (X, Y, Z), S solid (X, Y, Z). Nothing here is declared alive.
"""
from __future__ import annotations

import numpy as np

from . import gravite, immunite, lumiere, moteur, vite

from .flowlenia import DT, SIGMA
from .univers import BETA, MUT_RATE, THETA, colours

try:
    from scipy import fft as _fft
except Exception:                            # pragma: no cover
    _fft = np.fft

MOVE = 1.5 - SIGMA                           # 0.85: the farthest a cell's matter may move in a step
SHIFTS = [(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)]
RANGES = dict(R=(4., 10.), r=(.4, 1.), m=(.05, .5), s=(.001, .18), a=(0., 1.), b=(.001, 1.), w=(.01, .5))
MUT_SIDE, MUT_SIGMA = 8, .15


SHOWS = ('especes', 'canaux', 'energie', 'mouvement', 'rotation', 'motifs', 'nourriture', 'chaleur', 'roles')
EXCHANGES = dict(manger=.04, thermo=.02, defaire=.004, part_chaleur=.5, refroidir=.01, diffusion=.12, perte=0.)   # PROPOSAL
TERRAIN = dict(graine=12345, murs=1, gisements=1, sources=1, nourriture=1., chaleur=.3, debit=.002)       # PROPOSAL
SHOW_LABELS = {'motifs': 'Motifs : les petits groupes suivis (organites) dans leur couleur, le reste en gris pâle', 'rotation': 'Rotation : sombre, la matière ne tourne pas ; jaune, elle tourne vite (tourbillons, spirales)', 'roles': 'Rôles : vert, plante ; orange, champignon ; jaune, les deux ; gris, aucun', 'especes': 'Espèces : une couleur par règle', 'canaux': 'Canaux : les trois matières en rouge, vert, bleu',
               'energie': 'Énergie : orange, la matière y est attirée ; bleu, elle en est chassée',
               'mouvement': 'Mouvement : violet sombre, immobile ; jaune, le plus rapide',
               'nourriture': 'Nourriture : la nourriture du monde, plus dense plus opaque (les corps ne sont pas montrés)',
               'chaleur': 'Chaleur : la chaleur du monde, plus chaude plus opaque (les corps ne sont pas montrés)'}
DIVERGING = np.array([[.23, .42, .95], [.40, .78, 1.], [.92, .93, .96], [1., .72, .30], [.98, .40, .12]])
FOOD = np.array([[.10, .22, .12], [.20, .48, .20], [.55, .75, .25], [.92, .86, .40], [1., .97, .75]])
SEQUENTIAL = np.array([[.18, .07, .38], [.55, .12, .62], [.90, .30, .45], [.99, .62, .22], [.99, .93, .45]])


def lut(stops, x):
    """Colours from evenly spaced stops (k, 3), for values x in [0, 1]: shape x.shape + (3,)."""
    t = np.clip(x, 0, 1) * (len(stops) - 1)
    i = np.minimum(t.astype(int), len(stops) - 2)
    f = (t - i)[..., None]
    return stops[i] * (1 - f) + stops[i + 1] * f


def draw(rng, k=9, channels=3, genomes=4):
    """One universe's settings, drawn at random: a plain dict."""
    u = lambda key, shape: rng.uniform(*RANGES[key], size=shape)
    return dict(R=float(u('R', ())), r=u('r', (k,)), m=u('m', (k,)), s=u('s', (k,)),
                a=u('a', (k, 3)), b=u('b', (k, 3)), w=u('w', (k, 3)),
                c0=rng.integers(0, channels, k), c1=rng.integers(0, channels, k),
                theta=float(rng.uniform(*THETA)), rate=float(rng.uniform(*MUT_RATE)),
                P=rng.uniform(0, 1, (genomes, k)), Q=rng.uniform(0, 1, (genomes, k)),
                seed=int(rng.integers(0, 2 ** 31)))


def to_json(s):
    """Settings as plain lists and numbers (rooms of a stack included)."""
    def plain(v):
        if isinstance(v, np.ndarray):
            return v.tolist()
        if isinstance(v, dict):
            return {k: plain(x) for k, x in v.items()}
        if isinstance(v, (list, tuple)):
            return [plain(x) for x in v]
        if isinstance(v, np.generic):
            return v.item()
        return v
    return plain(s)


def _from_list(k, v):
    """Numbers become arrays; a list of words (the kingdoms allowed, 'regnes') stays a list: an array of words has no
    single truth value, and `if settings.get('regnes')` failed on it (1.20.1: a dish cut out of a world with only
    some kingdoms stopped at its first step, and such a world could not be restarted from a point de reprise)."""
    if not isinstance(v, list) or k == 'origines':
        return v
    if v and all(isinstance(x, str) for x in v):
        return list(v)
    return np.asarray(v)


def from_json(d):
    if 'pieces' in d:                                                         # a stack of rooms
        return dict(d, pieces=[from_json(r) for r in d['pieces']], barrieres=list(d.get('barrieres') or []))
    out = {k: _from_list(k, v) for k, v in d.items()}
    for key in ('c0', 'c1'):
        out[key] = out[key].astype(int)
    return out


def kernels_hat(s, n):
    """rfftn of each normalised shell kernel: (K, X, Y, Z//2+1). n: the side, or the three sides."""
    shape = (n, n, n) if np.isscalar(n) else tuple(n)
    g = np.stack(np.meshgrid(*[np.arange(k) - k // 2 for k in shape], indexing='ij'))
    D = np.sqrt((g ** 2).sum(axis=0))[None] / (s['R'] * s['r'])[:, None, None, None]
    e = lambda x: x[:, None, None, None, :]
    rings = (e(s['b']) * np.exp(-(D[..., None] - e(s['a'])) ** 2 / e(s['w']))).sum(-1)
    kern = .5 * (np.tanh(-(D - 1) * 5) + 1) * rings
    kern = kern / kern.sum(axis=(1, 2, 3), keepdims=True)
    return _fft.rfftn(np.fft.ifftshift(kern, axes=(1, 2, 3)), axes=(1, 2, 3))   # ifftshift: right for odd sides too


def slope(x, closed=(0, 0, 0)):
    """3D Sobel / 4 along the last three axes, wrapping; across a closed wall the edge value is repeated
    (no slope through the wall). Shape (..., 3)."""
    if any(closed):
        pad = [(0, 0)] * (x.ndim - 3) + [(1, 1) if c else (0, 0) for c in closed]
        crop = (Ellipsis,) + tuple(slice(1, -1) if c else slice(None) for c in closed) + (slice(None),)
        return slope(np.pad(x, pad, mode='edge'))[crop]
    out = []
    for ax in (-3, -2, -1):
        d = np.roll(x, -1, ax) - np.roll(x, 1, ax)
        for other in (-3, -2, -1):
            if other != ax:
                d = np.roll(d, 1, other) + 2 * d + np.roll(d, -1, other)
        out.append(d * .25)
    return np.stack(out, axis=-1)


def _weights(d):
    """For a move d along one axis: the share of a cell's matter that lands one cell back, in place,
    one cell on. The three shares add up to 1 when |d| <= MOVE."""
    return [np.clip(np.minimum(s + .5, d + SIGMA) - np.maximum(s - .5, d - SIGMA), 0, None) / (2 * SIGMA) for s in (-1, 0, 1)]


class Universe:
    def __init__(self, settings, n=48, channels=3, blocks=None, fill=.5):
        if settings.get('gravite'):                                              # a floor under gravity (gravite.py)
            settings = gravite.prepare(settings)
        self.settings, self.n, self.C = settings, n, channels
        self.K = len(settings['r'])
        self._walls(settings)
        self.m, self.s = settings['m'][:, None, None, None], settings['s'][:, None, None, None]
        self.c0 = np.asarray(settings['c0'])
        self.to = np.eye(channels)[np.asarray(settings['c1'])].T.copy()          # (C, K)
        self.theta, self.rate = float(settings['theta']), float(settings['rate'])
        self.beta, self.dt = float(settings.get('beta', BETA)), float(settings.get('dt', DT))
        self.mut_side, self.mut_sigma = int(settings.get('mut_side', MUT_SIDE)), float(settings.get('mut_sigma', MUT_SIGMA))
        self.rng = np.random.default_rng(settings['seed'])
        self.P, self.Q = np.array(settings['P'], float), np.array(settings['Q'], float)
        if settings.get('regnes'):                                                 # only some kingdoms (regnes.py)
            from . import regnes
            self.P, self.Q = regnes.conform(self.P, self.Q, set(settings['regnes']),
                                            np.random.default_rng(int(settings.get('seed', 1)) + 99))
        self.parent = np.full(len(self.P), -1)
        immunite.attach(self, settings)                                          # CRISPR-Cas9 in the cells, when asked
        # species planted from the bank keep their names: {rule: dict(nom, genre, epithete, ...)}
        self.origins = {i: dict(o) for i, o in enumerate(settings.get('origines') or []) if o}
        self.A = np.zeros((channels, n, n, n))
        self.G = np.zeros((n, n, n), dtype=np.int32)
        self.tick = 0
        self.outside = None                                                      # other populations sharing the cube, already weighted
        self._seed(blocks, fill)
        self._world(settings)
        if settings.get('depart') == 'taches':                                    # a scenario: blobs of random matter (1.18.0)
            from .cherche_planeurs import TRIAL, blobs
            blobs(self, np.random.default_rng(int(settings.get('seed', 1)) + 1), TRIAL['taches'])
            self.A[:, self.S] = 0

    def _world(self, s):
        """Food, heat and terrain, when the settings ask for them (else empty: the world is as before)."""
        n = self.n
        self.F, self.H = np.zeros((n, n, n)), np.zeros((n, n, n))
        self.Tf, self.Th = np.zeros((n, n, n)), np.zeros((n, n, n))
        self.S = np.zeros((n, n, n), bool)
        self.ex = self._exchanges(s)
        self.light_in, self.heat_out = 0., 0.                    # light that came in, heat that left (lumiere.py)
        t = s.get('terrain')
        if t is None:
            self._links()
            return
        t = dict(TERRAIN, **t)
        self.terrain = t
        from .world import structures
        g = int(t['graine'])
        body = float(self.A.sum())
        if t['murs']:
            self.S = structures(n, g, ('shells', 'plates'))[0] > .3
        if t['gisements']:
            dep = structures(n, g + 1, ('masses',))[0]
            if dep.sum() > 0:
                self.Tf = dep / dep.sum() * t['nourriture'] * body
        if t['sources']:
            hot = structures(n, g + 2, ('points',), base_heat=0.)[1]
            if hot.sum() > 0:
                self.Th = hot / hot.sum() * t['chaleur'] * body
        for X in (self.Tf, self.Th):
            X[self.S] = 0
        self.A[:, self.S] = 0                                       # no matter inside a wall from the start
        self._links()

    @staticmethod
    def _exchanges(s):
        """The exchange rates, or None. Light and fungi need exchanges: they bring the defaults when none are set."""
        if s.get('echanges') is not None:
            return dict(EXCHANGES, **s['echanges'])
        return dict(EXCHANGES) if (lumiere.on(s) or s.get('ebullition')) else None   # boiling needs heat: exchanges too

    def _links(self):
        """Which neighbouring cells food and heat can flow between: not through a wall, a closed side or a solid."""
        n = self.n
        self.link = []
        for ax in range(3):
            ok = ~self.S & ~np.roll(self.S, -1, axis=ax)
            if self.closed[ax]:
                edge = [slice(None)] * 3
                edge[ax] = n - 1
                ok[tuple(edge)] = False
            self.link.append(ok.astype(float))

    def _walls(self, s):
        """Kernels for these walls: along a closed direction the cube is padded with empty cells as deep as the
        widest kernel, so nothing is felt across it."""
        self.closed = tuple(int(bool(c)) for c in np.asarray(s.get('murs', (0, 0, 0))).ravel()[:3])
        reach = int(np.ceil(float(s['R']) * float(np.max(s['r'])))) + 1
        self.pad = tuple(vite.padded(self.n, reach, c) - self.n for c in self.closed)   # empty cells after each closed side
        self.fK = kernels_hat(s, tuple(self.n + p for p in self.pad))

    def _seed(self, blocks, fill):
        """PROPOSAL: cubes of random matter on a grid, the rules taken in turn."""
        n, genomes = self.n, len(self.P)
        rng = np.random.default_rng(self.settings['seed'] + 1)
        per = blocks or max(2, n // 16)
        cell = n // per
        side = max(3, int(cell * fill))
        i = 0
        for x in range(per):
            for y in range(per):
                for z in range(per):
                    sl = tuple(slice(c * cell + (cell - side) // 2, c * cell + (cell - side) // 2 + side) for c in (x, y, z))
                    self.A[(slice(None),) + sl] = rng.uniform(0, 1, (self.C, side, side, side))
                    self.G[sl] = (x + 2 * y + 3 * z + i) % genomes
                    i += x == per - 1 and y == per - 1

    def retune(self, settings):
        """Change the settings of a world that is running: the matter and the rules it carries stay,
        the kernels and the numbers that drive them are rebuilt. The seed and the rules' rows are not touched."""
        old = self.settings
        self.settings = s = dict(old, **{k: v for k, v in settings.items() if k not in ('P', 'Q', 'seed')})
        if any(not np.array_equal(np.asarray(s.get(k, 0)), np.asarray(old.get(k, 0))) for k in ('R', 'r', 'a', 'b', 'w', 'murs')):
            self._walls(s)
        self.m, self.s = np.asarray(s['m'], float)[:, None, None, None], np.asarray(s['s'], float)[:, None, None, None]
        self.c0 = np.asarray(s['c0']).astype(int)
        self.to = np.eye(self.C)[np.asarray(s['c1']).astype(int)].T.copy()
        self.theta, self.rate = float(s['theta']), float(s['rate'])
        self.beta, self.dt = float(s.get('beta', BETA)), float(s.get('dt', DT))
        self.mut_side, self.mut_sigma = int(s.get('mut_side', MUT_SIDE)), float(s.get('mut_sigma', MUT_SIGMA))
        self.ex = self._exchanges(s)
        immunite.attach(self, s)
        if hasattr(self, 'link') and len(self.link) == 3:
            self._links()

    # ---------- one step
    def fields(self):
        n, pad = self.n, self.pad
        A = np.pad(self.A, [(0, 0)] + [(0, p) for p in pad]) if any(pad) else self.A
        Uk = vite.convolve(self.fK, A, self.c0)
        if any(pad):
            Uk = Uk[:, :n, :n, :n]
        Gk = np.exp(-((Uk - self.m) / self.s) ** 2 / 2) * 2 - 1                   # (K, X, Y, Z)
        P = np.moveaxis(self.P[self.G], -1, 0)
        U = np.tensordot(self.to, P * Gk, axes=1)                                  # (C, X, Y, Z)
        if self.outside is not None:                                               # the other populations pull (or push)
            U = U + self.outside[None]
        V = (np.moveaxis(self.Q[self.G], -1, 0) * Gk).sum(axis=0)
        return U, V

    def moves(self, U):
        total = self.A.sum(axis=0)
        alpha = np.clip((total / self.theta) ** 2, 0, 1)[None, ..., None]
        *gU, gT = vite.each(lambda x: slope(x, self.closed), list(U) + [total])
        d = np.clip(self.dt * (np.stack(gU) * (1 - alpha) - gT[None] * alpha), -MOVE, MOVE)
        d = gravite.add_to_moves(self, d, MOVE)                                   # gravity, boiling: nothing when off
        return moteur.add_to_moves(self, d, MOVE)                                 # the paddle motor: nothing when off

    def step(self):
        moteur.turn(self)                                                          # the paddle turns (moteur.py)
        A = self.A
        U, V = self.fields()
        d = self.moves(U)                                                          # (C, X, Y, Z, 3)
        self.last_moves, self._last = d, (A, U)                                    # for pursuit() and the display, worked out when asked
        ws = vite.each(lambda a: _weights(d[..., a]), range(3))
        for a, c in enumerate(self.closed):                                        # a closed wall: what would cross it stays
            if c:
                for side, out in ((0, 0), (-1, 2)):
                    edge = (slice(None),) * (1 + a) + (side,)
                    ws[a][1][edge] += ws[a][out][edge]
                    ws[a][out][edge] = 0
        luck = self.rng.gumbel(size=V.shape)
        self.A, self.G = vite.deposit(A, self.G, ws, V, luck, self.beta, self.S)
        if self.ex or self.Tf.any() or self.Th.any():
            self._exchange(U)
        if self.settings.get('ebullition'):
            gravite.vapour(self)
        self.tick += 1
        born = len(self.P)
        if self.rate > 0 and self.rng.random() < self.rate:
            self.mutation()
        if self.crispr is not None:
            self.crispr.step(self)
        if len(self.P) > born and self.settings.get('regnes'):
            from . import regnes
            regnes.police(self, born)
        return self.A

    def _exchange(self, U):
        """Eating, breaking down, cooling, spreading, and the terrain's springs. Nothing made, nothing lost."""
        e = self.ex
        if e:
            A = self.A
            here = np.clip(A.sum(axis=0) / .1, 0, 1)                             # only where matter already is
            good, bad = np.clip(U, 0, 1), np.clip(-U, 0, 1)
            eatF = e['manger'] * good * here * self.F
            eatH = e['thermo'] * good * here * self.H
            for eat, X in ((eatF, self.F), (eatH, self.H)):                       # never more than is there
                want = eat.sum(axis=0)
                eat *= np.where(want > X, X / np.maximum(want, 1e-300), 1.)[None]
            loss = e['defaire'] * A * (.2 + bad)
            self.A = A + eatF + eatH - loss
            lost = loss.sum(axis=0)
            if self.settings.get('champignons'):                                 # fungi take their share first
                lost = lost - lumiere.feed_fungi(self, lost)
            self.F = self.F - eatF.sum(axis=0) + (1 - e['part_chaleur']) * lost
            self.H = self.H - eatH.sum(axis=0) + e['part_chaleur'] * lost
            cool = e['refroidir'] * self.H
            self.H, self.F = self.H - cool, self.F + cool
            gone = float(e.get('perte', 0.) or 0.)
            if gone > 0:                                                         # heat that leaves the world (counted)
                out = gone * self.H
                self.H = self.H - out
                self.heat_out = getattr(self, 'heat_out', 0.) + float(out.sum())
            D = min(float(e['diffusion']), 1 / 6)
            for X in (self.F, self.H):
                for ax in range(3):
                    f = D * (np.roll(X, -1, axis=ax) - X) * self.link[ax]          # what flows from the next cell to this one
                    X += f - np.roll(f, 1, axis=ax)
            if (self.settings.get('champignons') or {}).get('transit'):             # fungi pass food along their body (1.22.0)
                lumiere.transit(self)
        if self.settings.get('lumiere'):                                         # light in through the windows, heat out by the faces
            lumiere.shine(self)
        rate = float(getattr(self, 'terrain', TERRAIN)['debit'])
        for store, X in ((self.Tf, self.F), (self.Th, self.H)):
            if store.any():
                out = rate * store
                store -= out
                X += out

    # kept from the last step for the display only: worked out when a view asks, not at every step
    @property
    def last_energy(self):
        last = getattr(self, '_last', None)
        return None if last is None else last[1].sum(axis=0)

    @property
    def last_speed(self):
        d = getattr(self, 'last_moves', None)
        return None if d is None else np.sqrt((d ** 2).sum(axis=-1)).mean(axis=0)

    @property
    def last_flow(self):
        """Where the matter of each cell went on the last step: (X, Y, Z, 3)."""
        last = getattr(self, '_last', None)
        if last is None:
            return None
        A, d = last[0], self.last_moves
        return (A[..., None] * d).sum(axis=0) / np.maximum(A.sum(axis=0), 1e-9)[..., None]

    def pursuit(self):
        """Who chases whom, measured on the last step: a (C, C) table. Entry [j][i] is how much matter of kind j
        moves toward (+) or away from (-) the places where kind i is denser, from -1 to 1 (the mean of the
        cosine between j's move and the slope of i, weighted by j's matter). When j chases i while i flees j,
        the pair cannot settle: it turns or travels. None before the first step."""
        d = getattr(self, 'last_moves', None)
        if d is None:
            return None
        out = np.zeros((self.C, self.C))
        for i in range(self.C):
            a = self.A[i]
            for ax in range(3):                                                  # a light blur: the slope of the body, not of its grain
                a = (np.roll(a, 1, ax) + 2 * a + np.roll(a, -1, ax)) / 4
            g = slope(a, self.closed)
            gn = np.sqrt((g ** 2).sum(axis=-1)) + 1e-12
            for j in range(self.C):
                dn = np.sqrt((d[j] ** 2).sum(axis=-1)) + 1e-12
                w = self.A[j] * (gn > 1e-6) * (dn > 1e-9)
                out[j, i] = float(((d[j] * g).sum(axis=-1) / (dn * gn) * w).sum() / max(w.sum(), 1e-12))
        return out

    def spin(self, mask):
        """How a body turns on itself on the last step: (turn in degrees per step, axis as 3 numbers).
        From the matter's moves around the body's centre (mask must not cross a wall)."""
        f = getattr(self, 'last_flow', None)
        if f is None or not mask.any():
            return 0., (0., 0., 0.)
        m = self.A.sum(axis=0)[mask]
        r = np.argwhere(mask).astype(float)
        c = (r * m[:, None]).sum(axis=0) / m.sum()
        r -= c
        v = f[mask] - (f[mask] * m[:, None]).sum(axis=0) / m.sum()
        L = (np.cross(r, v) * m[:, None]).sum(axis=0)
        inertia = (m * (r ** 2).sum(axis=1)).sum() * 2 / 3 + 1e-12
        w = L / inertia
        size = float(np.linalg.norm(w))
        return float(np.degrees(size)), tuple((w / size).round(2)) if size > 0 else (0., 0., 0.)

    def total(self):
        """Everything there is: bodies, food, heat, what the terrain still holds, and vapour (gravite.py)."""
        return float(self.A.sum() + self.F.sum() + self.H.sum() + self.Tf.sum() + self.Th.sum()) + gravite.vapour_total(self)

    def plant(self, P, Q, point, block=None, origin=None, side=8):
        """Put a new species in the world: its rule becomes a new row (a founder here, parent -1), and its
        matter is added around `point` (walls wrapping). block: (C, b, b, b) matter to add, else a cube of
        random matter of `side`. Where the added matter outweighs what was there, the cell takes the new rule.
        Matter is ADDED: the world's total grows by what is planted. Returns (rule, matter added)."""
        P, Q = np.asarray(P, float), np.asarray(Q, float)
        if P.shape != (self.K,) or Q.shape != (self.K,):
            raise ValueError(f'cette espèce a {P.size} poids, ce monde a {self.K} noyaux')
        if block is None:
            block = np.random.default_rng(int(self.rng.integers(2 ** 31))).uniform(0, 1, (self.C, side, side, side))
        block = np.asarray(block, float)[:self.C, :self.n, :self.n, :self.n]
        if block.shape[0] < self.C:
            block = np.concatenate([block, np.zeros((self.C - block.shape[0],) + block.shape[1:])])
        new = len(self.P)
        self.P, self.Q = np.vstack([self.P, P]), np.vstack([self.Q, Q])
        self.parent = np.append(self.parent, -1)
        idx = [(np.arange(b) - b // 2 + int(round(c))) % self.n for b, c in zip(block.shape[1:], point)]
        I, J, K = np.ix_(*idx)
        before = self.A[:, I, J, K].sum(axis=0)
        self.A[:, I, J, K] += block
        self.G[I, J, K] = np.where(block.sum(axis=0) > before, new, self.G[I, J, K])
        if origin:
            self.origins[new] = dict(origin)
        return new, float(block.sum())

    def mutation(self, side=None, sigma=None):
        """A cube of the world: every rule found there becomes a new, nudged rule."""
        side, sigma = side or self.mut_side, self.mut_sigma if sigma is None else sigma
        n = self.n
        idx = [np.arange(c, c + side) % n for c in self.rng.integers(0, n, 3)]
        sl = np.ix_(*idx)
        old, inv = np.unique(self.G[sl], return_inverse=True)
        eP, eQ = self.rng.normal(0, sigma, self.K), self.rng.normal(0, sigma, self.K)
        new = len(self.P) + np.arange(len(old))
        self.P = np.concatenate([self.P, self.P[old] + eP])
        self.Q = np.concatenate([self.Q, self.Q[old] + eQ])
        self.parent = np.concatenate([self.parent, old])
        self.G[sl] = new[inv].reshape(self.G[sl].shape).astype(np.int32)

    # ---------- measures and pictures
    def mass(self):
        return float(self.A.sum())

    def shares(self):
        """Share of the matter each rule carries (all zero in a world left without matter: a sterilized one)."""
        carried = np.bincount(self.G.ravel(), weights=self.A.sum(axis=0).ravel(), minlength=len(self.P))
        m = self.mass()
        return carried / m if m > 0 else carried * 0.

    def living_rules(self, share=.01):
        return int((self.shares() >= share).sum())

    def rgba(self, level=1., gamma=1.2, show='especes'):
        """uint8 (n, n, n, 4) for the views. Opacity is always how much matter there is; the colour shows
          especes    the rule the matter carries (one colour, one species)
          canaux     the three channels of matter, as red, green and blue
          energie    the pull the matter feels: orange where it is drawn in, blue where it is pushed out
          mouvement  how far the matter moves in a step: dark violet still, yellow fastest"""
        total = self.A.sum(axis=0)
        light = np.clip(total / level, 0, 1)
        out = np.empty(self.G.shape + (4,), np.uint8)
        if show == 'canaux':
            a = self.A[:3]
            col = np.moveaxis(a / np.maximum(a.max(axis=0), 1e-9), 0, -1)
            if col.shape[-1] < 3:
                col = np.concatenate([col, np.zeros(col.shape[:-1] + (3 - col.shape[-1],))], axis=-1)
        elif show == 'energie' and getattr(self, 'last_energy', None) is not None:
            e = self.last_energy
            scale = max(float(np.percentile(np.abs(e[total > .05]), 98)) if (total > .05).any() else 1., 1e-6)
            col = lut(DIVERGING, np.clip(e / scale, -1, 1) * .5 + .5)
        elif show == 'mouvement' and getattr(self, 'last_speed', None) is not None:
            col = lut(SEQUENTIAL, np.clip(self.last_speed / MOVE, 0, 1) ** .6)
        elif show in ('nourriture', 'chaleur'):
            X = self.F if show == 'nourriture' else self.H
            top = float(np.percentile(X[X > 0], 99)) if (X > 0).any() else 1.
            light = np.clip(X / max(top, 1e-12), 0, 1)
            col = lut(FOOD if show == 'nourriture' else SEQUENTIAL, light ** .7)
        elif show == 'rotation' and getattr(self, 'last_flow', None) is not None:   # how much the flow turns at each cell
            from .tourbillons import curl
            w = np.sqrt((curl(self.last_flow) ** 2).sum(axis=-1))
            top = max(float(np.percentile(w[total > .05], 98)) if (total > .05).any() else 1., 1e-9)
            col = lut(SEQUENTIAL, np.clip(w / top, 0, 1) ** .7)
        elif show == 'roles':                                                    # the roles written in the gene (lumiere.py)
            c, f = lumiere.traits(self.P, self.Q)
            c, f = c[:, None], f[:, None]
            rule = (np.array([.42, .46, .56]) * (1 - c) * (1 - f) + np.array([.25, .9, .3]) * c * (1 - f)
                    + np.array([1., .55, .15]) * f * (1 - c) + np.array([1., .9, .25]) * c * f)
            col = rule[self.G]
        else:
            col = colours(self.P)[self.G]
        mine = None
        if show == 'motifs':                                                     # the followed motifs (motifs.py), the rest pale
            from .motifs import mask
            mine = mask(self.G, total, getattr(self, 'motif_marks', ()), getattr(self, 'closed', (0, 0, 0)))
            col = np.where(mine[..., None], col, .55)
        out[..., :3] = col * (.35 + .65 * light[..., None]) * 255
        out[..., 3] = light ** gamma * 255
        if mine is not None:
            out[..., 3] = np.where(mine, np.maximum(out[..., 3], 200), out[..., 3] * .18).astype(np.uint8)
        if self.S.any():                                                         # walls of the terrain: grey stone
            out[self.S] = (106, 110, 124, 150)
        return out
