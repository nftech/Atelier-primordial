"""Rooms stacked into one tall world: cubes of side n piled along the third axis (vertical on screen).

Each room has its own physics (kernels, growth, diffusion θ, time step, negotiation β, mutations) and its own
environment (food and heat, terrain), exactly as a single world of univers3d.py. Between two rooms is a barrier:
  fermee      closed: nothing passes, nothing is felt across. Two separate worlds.
  permeable   food and heat pass; matter does not, and nothing is felt across.
  sensible    each side feels the other's matter across the barrier; nothing passes.
  ouverte     open: everything passes and is felt. Each side keeps its own physics: matter that crosses lives
              under the physics of the room it enters (its rule is the same row of numbers, read by other kernels).
The outer faces of the stack are closed on the third axis; on the first two, closed or Pac-Man (settings murs_xy).

Settings: dict(pieces=[room settings, bottom first], barrieres=[one word per pair], murs_xy=[1, 1], seed=...).
A room's settings are those of univers3d (from draw, a preset, or the bank), with echanges and terrain if wanted.
Nothing is made or lost (total()). Nothing here is declared alive.
"""
import numpy as np

from . import gravite, immunite, lumiere, moteur, univers3d as U, vite
from .univers3d import BETA, MOVE, SHIFTS, _weights, kernels_hat, slope

try:
    from scipy import fft as _fft
except Exception:                            # pragma: no cover
    _fft = np.fft

BARRIERS = ('fermee', 'permeable', 'sensible', 'ouverte')
BARRIER_LABELS = {'fermee': 'Fermée : rien ne passe, rien ne se sent',
                  'permeable': 'Perméable : nourriture et chaleur passent, pas la matière',
                  'sensible': 'Sensible : chaque côté sent l\'autre, rien ne passe',
                  'ouverte': 'Ouverte : tout passe ; chaque côté garde sa physique'}
SENSES, MOVES, FEEDS = ('sensible', 'ouverte'), ('ouverte',), ('permeable', 'ouverte')


def is_pile(settings):
    return isinstance(settings, dict) and 'pieces' in settings


class Pile:
    def __init__(self, settings, n=48, channels=3):
        self.settings = settings = dict(settings)
        self.n, self.C = n, channels
        self.k = len(settings['pieces'])
        self.shape = (n, n, self.k * n)
        self.barriers = list(settings.get('barrieres') or ['fermee'] * (self.k - 1))
        mxy = list(settings.get('murs_xy', (1, 1)))
        self.closed = (int(bool(mxy[0])), int(bool(mxy[1])), 1)
        self.rng = np.random.default_rng(int(settings.get('seed', 1)))
        self.us, rows, A, G, F, H, Tf, Th, S = [], 0, [], [], [], [], [], [], []
        self.P, self.Q, self.parent, self.row_room, self.origins = [], [], [], [], {}
        for r, room in enumerate(settings['pieces']):
            room = dict(room, murs=(self.closed[0], self.closed[1], 1))
            if settings.get('regnes') and not room.get('regnes'):    # the stack's kingdoms, unless the room has its own
                room['regnes'] = list(settings['regnes'])
            if room.get('terrain') is not None:                  # each room its own terrain
                room['terrain'] = dict(U.TERRAIN, **room['terrain'])
                room['terrain'].setdefault('graine', U.TERRAIN['graine'])
                room['terrain']['graine'] = int(room['terrain']['graine']) + 7 * r
            from .bases import universe                          # a room on the base of any model (1.22.0)
            u = universe(room, n=n, channels=channels)
            self.us.append(u)
            A.append(u.A), G.append(u.G + rows), F.append(u.F), H.append(u.H), Tf.append(u.Tf), Th.append(u.Th), S.append(u.S)
            self.P.append(u.P), self.Q.append(u.Q)
            self.parent += [-1] * len(u.P)
            self.row_room += [r] * len(u.P)
            for i, o in u.origins.items():
                self.origins[rows + i] = dict(o)
            rows += len(u.P)
            u.A = u.G = u.F = u.H = u.Tf = u.Th = None                # the room keeps its physics only
        self.K = self.us[0].K
        if any(u.K != self.K for u in self.us):
            raise ValueError('toutes les pièces doivent avoir le même nombre de noyaux')
        cat = lambda xs: np.concatenate(xs, axis=-1)
        self.A, self.G = cat(A), cat(G).astype(np.int32)
        self.F, self.H, self.Tf, self.Th, self.S = cat(F), cat(H), cat(Tf), cat(Th), cat(S)
        self.P, self.Q = np.vstack(self.P), np.vstack(self.Q)
        self.parent, self.row_room = np.array(self.parent), np.array(self.row_room)
        self.tick, self.outside, self._fk = 0, None, {}
        self.light_in, self.heat_out = 0., 0.                    # light that came in, heat that left (lumiere.py)
        self._links()
        immunite.attach(self, settings)

    # ---------- geometry
    def slab(self, r):
        return slice(r * self.n, (r + 1) * self.n)

    def _reach(self, lo, hi, passes):
        """The run of rooms around [lo, hi) joined by barriers of the given kinds."""
        while lo > 0 and self.barriers[lo - 1] in passes:
            lo -= 1
        while hi < self.k and self.barriers[hi - 1] in passes:
            hi += 1
        return lo, hi

    def _per_layer(self, values):
        """One number per room, as an array over the third axis (broadcasts over a field)."""
        return np.repeat(np.asarray(values, float), self.n)

    def _links(self):
        """Which neighbouring cells food and heat flow between: not into solids, closed outer faces, or barriers
        that do not let food through."""
        X, Y, Z = self.shape
        self.link = []
        for ax in range(3):
            ok = ~self.S & ~np.roll(self.S, -1, axis=ax)
            if self.closed[ax]:
                edge = [slice(None)] * 3
                edge[ax] = self.shape[ax] - 1
                ok[tuple(edge)] = False
            if ax == 2:
                for b, kind in enumerate(self.barriers):
                    if kind not in FEEDS:
                        ok[:, :, (b + 1) * self.n - 1] = False
            self.link.append(ok.astype(float))

    # ---------- one step
    def _kernels(self, r, shape):
        key = (r, shape)
        if key not in self._fk:
            self._fk[key] = kernels_hat(self.us[r].settings, shape)
        return self._fk[key]

    def fields(self):
        """U (C, X, Y, Z) and V (X, Y, Z): each room computes its own, with its kernels, from the matter it feels."""
        n = self.n
        U_ = np.zeros((self.C,) + self.shape)
        V = np.zeros(self.shape)
        for r, u in enumerate(self.us):
            lo, hi = self._reach(r, r + 1, SENSES)
            A = self.A[..., lo * n:hi * n]
            reach = int(np.ceil(float(u.settings['R']) * float(np.max(u.settings['r'])))) + 1
            pad = [vite.padded(side, reach, c) - side for side, c in zip(A.shape[1:], (self.closed[0], self.closed[1], 1))]
            Ap = np.pad(A, [(0, 0)] + [(0, p) for p in pad])          # empty cells after each closed side
            fK = self._kernels(r, Ap.shape[1:])
            Uk = vite.convolve(fK, Ap, u.c0)
            z0 = (r - lo) * n
            Uk = Uk[:, :n, :n, z0:z0 + n]
            Gk = np.exp(-((Uk - u.m) / u.s) ** 2 / 2) * 2 - 1
            g = self.G[..., self.slab(r)]
            U_[..., self.slab(r)] = np.tensordot(u.to, np.moveaxis(self.P[g], -1, 0) * Gk, axes=1)
            V[..., self.slab(r)] = (np.moveaxis(self.Q[g], -1, 0) * Gk).sum(axis=0)
        if self.outside is not None:
            U_ = U_ + self.outside[None]
        return U_, V

    def moves(self, U_):
        """How far the matter of each cell moves, per kind: slopes are taken within each run of open rooms."""
        n = self.n
        total = self.A.sum(axis=0)
        theta = self._per_layer([u.theta for u in self.us])
        dt = self._per_layer([u.dt for u in self.us])
        alpha = np.clip((total / theta) ** 2, 0, 1)[None, ..., None]
        gU, gT = np.zeros(U_.shape + (3,)), np.zeros(total.shape + (3,))
        r = 0
        while r < self.k:
            lo, hi = self._reach(r, r + 1, MOVES)
            sl = slice(lo * n, hi * n)
            gU[..., sl, :] = slope(U_[..., sl], self.closed)
            gT[..., sl, :] = slope(total[..., sl], self.closed)
            r = hi
        d = np.clip(dt[None, ..., None] * (gU * (1 - alpha) - gT[None] * alpha), -MOVE, MOVE)
        d = gravite.add_to_moves(self, d, MOVE)                   # gravity and boiling (gravite.py): nothing when off
        return moteur.add_to_moves(self, d, MOVE)                 # the paddle motor (moteur.py)

    def step(self):
        moteur.turn(self)                                         # the paddle turns (moteur.py)
        A = self.A
        U_, V = self.fields()
        d = self.moves(U_)
        self.last_moves, self._last = d, (A, U_)
        ws = vite.each(lambda a: _weights(d[..., a]), range(3))
        for a, c in enumerate(self.closed):                       # outer faces
            if c:
                for side, out in ((0, 0), (-1, 2)):
                    edge = (slice(None),) * (1 + a) + (side,)
                    ws[a][1][edge] += ws[a][out][edge]
                    ws[a][out][edge] = 0
        for b, kind in enumerate(self.barriers):                  # barriers that matter does not cross
            if kind not in MOVES:
                for layer, out in (((b + 1) * self.n - 1, 2), ((b + 1) * self.n, 0)):
                    edge = (slice(None), slice(None), slice(None), layer)
                    ws[2][1][edge] += ws[2][out][edge]
                    ws[2][out][edge] = 0
        beta = self._per_layer([u.beta for u in self.us])
        luck = self.rng.gumbel(size=V.shape)
        self.A, self.G = vite.deposit(A, self.G, ws, V, luck, beta, self.S)
        self._exchange(U_)
        if self.settings.get('ebullition'):
            gravite.vapour(self)
        self.tick += 1
        born = len(self.P)
        for r, u in enumerate(self.us):
            if u.rate > 0 and self.rng.random() < u.rate:
                self.mutation(r)
        if self.crispr is not None:
            self.crispr.step(self)
        if len(self.P) > born:
            from . import regnes
            if regnes.active(self):
                regnes.police(self, born)
        return self.A

    def _exchange(self, U_):
        """Each room eats and breaks down with its own rates; food and heat spread through the links."""
        bring = lumiere.on(self.settings)                    # light and fungi bring exchanges to rooms that have none
        on = [u.ex or (dict(U.EXCHANGES) if bring else None) for u in self.us]
        lost_all = np.zeros(self.G.shape)
        for r, ex in enumerate(on):
            if not ex:
                continue
            sl = self.slab(r)
            A, F, H, Ur = self.A[..., sl], self.F[..., sl], self.H[..., sl], U_[..., sl]
            here = np.clip(A.sum(axis=0) / .1, 0, 1)
            good, bad = np.clip(Ur, 0, 1), np.clip(-Ur, 0, 1)
            eatF = ex['manger'] * good * here * F
            eatH = ex['thermo'] * good * here * H
            for eat, X in ((eatF, F), (eatH, H)):
                want = eat.sum(axis=0)
                eat *= np.where(want > X, X / np.maximum(want, 1e-300), 1.)[None]
            loss = ex['defaire'] * A * (.2 + bad)
            lost_all[..., sl] = loss.sum(axis=0)
            self.A[..., sl] = A + eatF + eatH - loss
            self.F[..., sl] = F - eatF.sum(axis=0)
            self.H[..., sl] = H - eatH.sum(axis=0)
        if self.settings.get('champignons'):                     # fungi take their share of what breaks down, across walls food crosses
            lost_all = lost_all - lumiere.feed_fungi(self, lost_all)
        for r, ex in enumerate(on):
            if not ex:
                continue
            sl = self.slab(r)
            lost = lost_all[..., sl]
            self.F[..., sl] = self.F[..., sl] + (1 - ex['part_chaleur']) * lost
            self.H[..., sl] = self.H[..., sl] + ex['part_chaleur'] * lost
            cool = ex['refroidir'] * self.H[..., sl]
            self.H[..., sl] -= cool
            self.F[..., sl] += cool
            gone = float(ex.get('perte', 0.) or 0.)
            if gone > 0:                                             # heat that leaves the world (counted)
                out = gone * self.H[..., sl]
                self.H[..., sl] -= out
                self.heat_out += float(out.sum())
        rates = [float(ex['diffusion']) for ex in on if ex]
        if rates:                                                    # PROPOSAL: food spreads alike everywhere
            D = min(max(rates), 1 / 6)
            for X in (self.F, self.H):
                for ax in range(3):
                    f = D * (np.roll(X, -1, axis=ax) - X) * self.link[ax]
                    X += f - np.roll(f, 1, axis=ax)
        if self.settings.get('lumiere'):                             # light in through the windows, heat out by the faces
            lumiere.shine(self)
        for r, u in enumerate(self.us):                              # each room's springs
            sl = self.slab(r)
            rate = float((u.settings.get('terrain') or U.TERRAIN).get('debit', U.TERRAIN['debit']))
            for store, X in ((self.Tf, self.F), (self.Th, self.H)):
                s = store[..., sl]
                if s.any():
                    out = rate * s
                    store[..., sl] = s - out
                    X[..., sl] += out

    def light_stops(self, ax, high):
        """The layers light cannot reach along axis `ax`, coming from the high side or the low one: behind each closed
        wall between rooms (PROPOSAL: the other walls let light through)."""
        if ax != 2:
            return []
        n = self.n
        return [(b + 1) * n - 1 if high else (b + 1) * n for b, kind in enumerate(self.barriers) if kind == 'fermee']

    def mutation(self, r):
        """A cube inside room r: every rule found there becomes a new, nudged rule, born in room r."""
        u, n = self.us[r], self.n
        side = min(int(u.mut_side), n)
        x, y = self.rng.integers(0, n, 2)
        z = r * n + int(self.rng.integers(0, n - side + 1))
        sl = np.ix_(np.arange(x, x + side) % n, np.arange(y, y + side) % n, np.arange(z, z + side))
        old, inv = np.unique(self.G[sl], return_inverse=True)
        eP, eQ = self.rng.normal(0, u.mut_sigma, self.K), self.rng.normal(0, u.mut_sigma, self.K)
        new = len(self.P) + np.arange(len(old))
        self.P = np.vstack([self.P, self.P[old] + eP])
        self.Q = np.vstack([self.Q, self.Q[old] + eQ])
        self.parent = np.concatenate([self.parent, old])
        self.row_room = np.concatenate([self.row_room, np.full(len(old), r)])
        self.G[sl] = new[inv].reshape(self.G[sl].shape).astype(np.int32)

    def plant(self, P, Q, point, block=None, origin=None, side=8):
        """As univers3d.Universe.plant, in the room of `point`; matter is added and stays inside that room."""
        P, Q = np.asarray(P, float), np.asarray(Q, float)
        if P.shape != (self.K,) or Q.shape != (self.K,):
            raise ValueError(f'cette espèce a {P.size} poids, ce monde a {self.K} noyaux')
        if block is None:
            block = np.random.default_rng(int(self.rng.integers(2 ** 31))).uniform(0, 1, (self.C, side, side, side))
        block = np.asarray(block, float)[:self.C, :self.n, :self.n, :self.n]
        if block.shape[0] < self.C:
            block = np.concatenate([block, np.zeros((self.C - block.shape[0],) + block.shape[1:])])
        r = int(np.clip(int(point[2]) // self.n, 0, self.k - 1))
        b = block.shape[1:]
        z0 = int(np.clip(round(point[2]) - b[2] // 2, r * self.n, (r + 1) * self.n - b[2]))
        idx = [(np.arange(b[0]) - b[0] // 2 + int(round(point[0]))) % self.n,
               (np.arange(b[1]) - b[1] // 2 + int(round(point[1]))) % self.n, np.arange(z0, z0 + b[2])]
        I, J, K = np.ix_(*idx)
        new = len(self.P)
        self.P, self.Q = np.vstack([self.P, P]), np.vstack([self.Q, Q])
        self.parent = np.append(self.parent, -1)
        self.row_room = np.append(self.row_room, r)
        before = self.A[:, I, J, K].sum(axis=0)
        block = block * ~self.S[I, J, K][None]                       # nothing inside a wall
        self.A[:, I, J, K] += block
        self.G[I, J, K] = np.where(block.sum(axis=0) > before, new, self.G[I, J, K])
        if origin:
            self.origins[new] = dict(origin)
        return new, float(block.sum())

    def retune(self, settings):
        """New settings for a running stack: barriers, outer walls, and each room's physics; matter and rules stay."""
        old_barriers = list(self.barriers)
        self.settings = dict(self.settings, **{k: v for k, v in settings.items() if k != 'seed'})
        self.barriers = list(self.settings.get('barrieres') or self.barriers)
        for r, room in enumerate(self.settings['pieces']):
            before = self.us[r].settings
            self.us[r].retune(dict(room, murs=(self.closed[0], self.closed[1], 1)))
            if any(not np.array_equal(np.asarray(before.get(k, 0)), np.asarray(room.get(k, 0))) for k in ('R', 'r', 'a', 'b', 'w')):
                self._fk = {key: v for key, v in self._fk.items() if key[0] != r}
        immunite.attach(self, self.settings)
        if self.barriers != old_barriers:
            self._links()

    def room_of_rows(self):
        """For each rule: the room holding most of its matter now (-1 if it holds none)."""
        total = self.A.sum(axis=0)
        out = np.full(len(self.P), -1)
        best = np.zeros(len(self.P))
        for r in range(self.k):
            sl = self.slab(r)
            m = np.bincount(self.G[..., sl].ravel(), weights=total[..., sl].ravel(), minlength=len(self.P))
            out = np.where(m > best, r, out)
            best = np.maximum(best, m)
        return out

    def masses(self):
        """Matter in each room."""
        return [float(self.A[..., self.slab(r)].sum()) for r in range(self.k)]

    # ---------- shared with univers3d.Universe (same arrays, same meaning)
    last_energy, last_speed, last_flow = U.Universe.last_energy, U.Universe.last_speed, U.Universe.last_flow
    mass = U.Universe.mass
    shares = U.Universe.shares
    living_rules = U.Universe.living_rules
    total = U.Universe.total
    pursuit = U.Universe.pursuit
    spin = U.Universe.spin
    rgba = U.Universe.rgba


def make(settings, n=48, channels=3):
    """The right engine for these settings: a flat grid of rooms (grille.py), a stack of rooms, or one cube."""
    if isinstance(settings, dict) and 'grille' in settings:
        from .grille import Grille
        return Grille(settings, n, channels)
    from .bases import universe                                  # Rouxel Lenia+, or the base of any model (1.22.0)
    return Pile(settings, n, channels) if is_pile(settings) else universe(settings, n=n, channels=channels)


def new_settings(rooms, barrier='fermee', murs_xy=(1, 1), seed=1):
    """Settings for a stack from a list of room settings (bottom first)."""
    return dict(pieces=[dict(r) for r in rooms], barrieres=[barrier] * (len(rooms) - 1), murs_xy=list(murs_xy), seed=int(seed))
