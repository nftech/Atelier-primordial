"""A flat grid of rooms (1.16.0): 4 x 4 cubes of 48 side by side, the owner's « version géante » for his PC.

The owner asked for a world much bigger than ours, still small next to research computers, on his own PC (8 GB of
memory). He chose sixteen cubes of 48 in a 4 x 4 grid: 1.8 million cells, sixteen times a cube of 48.

Shape (n, rows * n, cols * n): the grid lies flat, along array axes 1 and 2; axis 0 is the height, the vertical
of the 3D view, as in a single cube (so gravity pulls along axis 0, as in a cube). The six outer faces are closed.
Room r is at row r // cols, column r % cols; each room keeps its own physics (its kernels, its numbers, its
exchanges, its terrain), as the rooms of a stack (pile.py) do. The walls between neighbouring rooms are all of one
kind, as in a stack (settings['barrieres'], the same kind repeated):
  fermee     nothing crosses: neither matter, nor food and heat;
  permeable  food and heat cross, matter does not;
  ouverte    matter crosses too, and then lives under the physics of the room it entered.
1.16.0 has no « sensible » wall, and every room senses only itself, even through an open wall: in a stack, an open
or sensing wall joins the rooms for the convolution, but in a grid the joined rooms would not make a box. So a body
across an open wall feels each half in its own room. PROPOSAL, to change if it matters.
Speed: a room that holds no matter at all is not convolved, and when the walls keep matter in its room, matter is
moved room by room and empty rooms are skipped (nothing can move where there is nothing; exact: the test checks the
same steps with the skip switched off). Memory: about 1.5 GB for 16 cubes of 48 in double
precision. Nothing is made or lost: total() stays the same to about 1e-13.
"""
import numpy as np

from . import gravite, immunite, lumiere, moteur, univers3d as U, vite
from .pile import FEEDS, MOVES, Pile
from .univers3d import BETA, MOVE, _weights, kernels_hat, slope

KINDS = ('fermee', 'permeable', 'ouverte')


def is_grid(settings):
    return isinstance(settings, dict) and 'grille' in settings


def new_settings(rooms, grid=(4, 4), barrier='fermee', seed=1):
    """Settings for a grid from a list of room settings, row after row (rows * cols of them)."""
    rows, cols = (int(x) for x in grid)
    if len(rooms) != rows * cols:
        raise ValueError(f'une grille de {rows} × {cols} demande {rows * cols} pièces, pas {len(rooms)}')
    if barrier not in KINDS:
        raise ValueError(f'mur inconnu pour une grille : {barrier}')
    return dict(pieces=[dict(r) for r in rooms], grille=[rows, cols], barrieres=[barrier] * (len(rooms) - 1),
                murs_xy=[1, 1], seed=int(seed))


class Grille(Pile):
    def __init__(self, settings, n=48, channels=3):
        self.settings = settings = dict(settings)
        self.n, self.C = n, channels
        self.rows, self.cols = (int(x) for x in settings['grille'])
        self.grid = (self.rows, self.cols)
        self.k = self.rows * self.cols
        if len(settings['pieces']) != self.k:
            raise ValueError(f'une grille de {self.rows} × {self.cols} demande {self.k} pièces')
        self.shape = (n, self.rows * n, self.cols * n)
        kind = (settings.get('barrieres') or ['fermee'])[0]
        self.barriers = [kind if kind in KINDS else 'fermee'] * (self.k - 1)
        self.closed = (1, 1, 1)
        self.rng = np.random.default_rng(int(settings.get('seed', 1)))
        self.skip_empty = True
        self.us = []
        self.A = np.zeros((channels,) + self.shape)
        self.G = np.zeros(self.shape, np.int32)
        self.F, self.H, self.Tf, self.Th = (np.zeros(self.shape) for _ in range(4))
        self.S = np.zeros(self.shape, bool)
        P, Q, parent, row_room, self.origins, rows = [], [], [], [], {}, 0
        for r, room in enumerate(settings['pieces']):
            room = dict(room, murs=(1, 1, 1))
            if settings.get('regnes') and not room.get('regnes'):    # the grid's kingdoms, unless the room has its own
                room['regnes'] = list(settings['regnes'])
            for key in ('gravite', 'ebullition', 'moteur', 'lumiere', 'champignons'):
                room.pop(key, None)                                  # world-wide settings: the grid's own
            if room.get('terrain') is not None:                      # each room its own terrain
                room['terrain'] = dict(U.TERRAIN, **room['terrain'])
                room['terrain'].setdefault('graine', U.TERRAIN['graine'])
                room['terrain']['graine'] = int(room['terrain']['graine']) + 7 * r
            from .bases import universe                          # a room on the base of any model (1.22.0)
            u = universe(room, n=n, channels=channels)
            reg = self.slab(r)
            self.A[(slice(None),) + reg] = u.A
            self.G[reg] = u.G + rows
            self.F[reg], self.H[reg], self.Tf[reg], self.Th[reg], self.S[reg] = u.F, u.H, u.Tf, u.Th, u.S
            P.append(u.P), Q.append(u.Q)
            parent += [-1] * len(u.P)
            row_room += [r] * len(u.P)
            for i, o in u.origins.items():
                self.origins[rows + i] = dict(o)
            rows += len(u.P)
            u.A = u.G = u.F = u.H = u.Tf = u.Th = None                # the room keeps its physics only
            self.us.append(u)
        self.K = self.us[0].K
        if any(u.K != self.K for u in self.us):
            raise ValueError('toutes les pièces doivent avoir le même nombre de noyaux')
        self.P, self.Q = np.vstack(P), np.vstack(Q)
        self.parent, self.row_room = np.array(parent), np.array(row_room)
        self.tick, self.outside, self._fk = 0, None, {}
        self.light_in, self.heat_out = 0., 0.
        if settings.get('ensemencees') is not None:                 # only these rooms start with matter
            self.empty({int(r) for r in settings['ensemencees']})
        self._links()
        immunite.attach(self, settings)

    # ---------- geometry
    def slab(self, r):
        """The cells of room r, as a tuple of slices for the three space axes (A needs (slice(None),) before it)."""
        i, j, n = r // self.cols, r % self.cols, self.n
        return (slice(None), slice(i * n, (i + 1) * n), slice(j * n, (j + 1) * n))

    def room_at(self, point):
        """The room holding a point (x, y, z) of the world."""
        i = int(np.clip(int(point[1]) // self.n, 0, self.rows - 1))
        j = int(np.clip(int(point[2]) // self.n, 0, self.cols - 1))
        return i * self.cols + j

    def kind(self):
        return self.barriers[0] if self.barriers else 'fermee'

    def cuts(self, ax, passes):
        """The last layer of each room before a wall that does not let `passes` through, along axis ax (1 or 2)."""
        if ax == 0 or self.kind() in passes:
            return []
        count = self.rows if ax == 1 else self.cols
        return [(b + 1) * self.n - 1 for b in range(count - 1)]

    def _per_room(self, values):
        """One number per room, as a (rows * n, cols * n) array (broadcasts over a field)."""
        return np.kron(np.asarray(values, float).reshape(self.rows, self.cols), np.ones((self.n, self.n)))

    def _links(self):
        """Which neighbouring cells food and heat flow between: not into solids, the outer faces, or walls that do
        not let food through."""
        self.link = []
        for ax in range(3):
            ok = ~self.S & ~np.roll(self.S, -1, axis=ax)
            edge = [slice(None)] * 3
            edge[ax] = self.shape[ax] - 1
            ok[tuple(edge)] = False
            for layer in self.cuts(ax, FEEDS):
                cut = [slice(None)] * 3
                cut[ax] = layer
                ok[tuple(cut)] = False
            self.link.append(ok.astype(float))

    def light_stops(self, ax, high):
        """Closed walls between rooms stop light (PROPOSAL, as in a stack)."""
        if self.kind() != 'fermee':
            return []
        return [layer if high else layer + 1 for layer in self.cuts(ax, ())]

    # ---------- one step
    def fields(self):
        """U and V room by room, each room with its own kernels, sensing only itself."""
        n = self.n
        U_ = np.zeros((self.C,) + self.shape)
        V = np.zeros(self.shape)
        for r, u in enumerate(self.us):
            reg = self.slab(r)
            A = self.A[(slice(None),) + reg]
            if self.skip_empty and not A.any():                      # nothing there: nothing can move, nothing is felt
                continue
            reach = int(np.ceil(float(u.settings['R']) * float(np.max(u.settings['r'])))) + 1
            pad = vite.padded(n, reach, 1) - n
            Ap = np.pad(A, [(0, 0)] + [(0, pad)] * 3)
            fK = self._kernels(r, Ap.shape[1:])
            Uk = vite.convolve(fK, Ap, u.c0)[:, :n, :n, :n]
            Gk = np.exp(-((Uk - u.m) / u.s) ** 2 / 2) * 2 - 1
            g = self.G[reg]
            U_[(slice(None),) + reg] = np.tensordot(u.to, np.moveaxis(self.P[g], -1, 0) * Gk, axes=1)
            V[reg] = (np.moveaxis(self.Q[g], -1, 0) * Gk).sum(axis=0)
        if self.outside is not None:
            U_ = U_ + self.outside[None]
        return U_, V

    def moves(self, U_):
        """Slopes room by room (every room closed for its slopes); then gravity, boiling and the motor."""
        total = self.A.sum(axis=0)
        d = np.zeros(U_.shape + (3,))
        for r, u in enumerate(self.us):
            reg = self.slab(r)
            t = total[reg]
            if self.skip_empty and not t.any():
                continue
            alpha = np.clip((t / u.theta) ** 2, 0, 1)[None, ..., None]
            gU, gT = slope(U_[(slice(None),) + reg], (1, 1, 1)), slope(t, (1, 1, 1))
            d[(slice(None),) + reg] = np.clip(u.dt * (gU * (1 - alpha) - gT[None] * alpha), -MOVE, MOVE)
        d = gravite.add_to_moves(self, d, MOVE)
        return moteur.add_to_moves(self, d, MOVE)

    def step(self):
        moteur.turn(self)
        A = self.A
        U_, V = self.fields()
        d = self.moves(U_)
        self.last_moves, self._last = d, (A, U_)
        ws = vite.each(lambda a: _weights(d[..., a]), range(3))
        for a in range(3):                                            # outer faces
            for side, out in ((0, 0), (-1, 2)):
                edge = (slice(None),) * (1 + a) + (side,)
                ws[a][1][edge] += ws[a][out][edge]
                ws[a][out][edge] = 0
        for a in (1, 2):                                              # walls that matter does not cross
            for layer in self.cuts(a, MOVES):
                for at, out in ((layer, 2), (layer + 1, 0)):
                    edge = (slice(None),) * (1 + a) + (at,)
                    ws[a][1][edge] += ws[a][out][edge]
                    ws[a][out][edge] = 0
        luck = self.rng.gumbel(size=V.shape)
        if self.skip_empty and self.kind() not in MOVES:              # matter stays in its room: room by room, empty ones skipped
            newA, newG = np.zeros_like(A), self.G.copy()              # (exact: the same arrays as the whole grid at once)
            for r, u in enumerate(self.us):
                reg = self.slab(r)
                Ar = A[(slice(None),) + reg]
                if not Ar.any():
                    continue
                wr = [[w[(slice(None),) + reg] for w in wa] for wa in ws]
                newA[(slice(None),) + reg], newG[reg] = vite.deposit(Ar, self.G[reg], wr, V[reg], luck[reg], u.beta, self.S[reg])
            self.A, self.G = newA, newG
        else:
            beta = self._per_room([u.beta for u in self.us])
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
        bring = lumiere.on(self.settings) or bool(self.settings.get('ebullition'))
        on = [u.ex or (dict(U.EXCHANGES) if bring else None) for u in self.us]
        lost_all = np.zeros(self.G.shape)
        for r, ex in enumerate(on):
            if not ex:
                continue
            reg = self.slab(r)
            A, F, H, Ur = self.A[(slice(None),) + reg], self.F[reg], self.H[reg], U_[(slice(None),) + reg]
            here = np.clip(A.sum(axis=0) / .1, 0, 1)
            good, bad = np.clip(Ur, 0, 1), np.clip(-Ur, 0, 1)
            eatF = ex['manger'] * good * here * F
            eatH = ex['thermo'] * good * here * H
            for eat, X in ((eatF, F), (eatH, H)):
                want = eat.sum(axis=0)
                eat *= np.where(want > X, X / np.maximum(want, 1e-300), 1.)[None]
            loss = ex['defaire'] * A * (.2 + bad)
            lost_all[reg] = loss.sum(axis=0)
            self.A[(slice(None),) + reg] = A + eatF + eatH - loss
            self.F[reg] = F - eatF.sum(axis=0)
            self.H[reg] = H - eatH.sum(axis=0)
        if self.settings.get('champignons'):
            lost_all = lost_all - lumiere.feed_fungi(self, lost_all)
        for r, ex in enumerate(on):
            if not ex:
                continue
            reg = self.slab(r)
            lost = lost_all[reg]
            self.F[reg] = self.F[reg] + (1 - ex['part_chaleur']) * lost
            self.H[reg] = self.H[reg] + ex['part_chaleur'] * lost
            cool = ex['refroidir'] * self.H[reg]
            self.H[reg] -= cool
            self.F[reg] += cool
            gone = float(ex.get('perte', 0.) or 0.)
            if gone > 0:                                              # heat that leaves the world (counted)
                out = gone * self.H[reg]
                self.H[reg] -= out
                self.heat_out += float(out.sum())
        rates = [float(ex['diffusion']) for ex in on if ex]
        if rates:                                                     # PROPOSAL: food spreads alike everywhere
            D = min(max(rates), 1 / 6)
            for X in (self.F, self.H):
                for ax in range(3):
                    f = D * (np.roll(X, -1, axis=ax) - X) * self.link[ax]
                    X += f - np.roll(f, 1, axis=ax)
        if self.settings.get('lumiere'):
            lumiere.shine(self)
        for r, u in enumerate(self.us):                               # each room's springs
            reg = self.slab(r)
            rate = float((u.settings.get('terrain') or U.TERRAIN).get('debit', U.TERRAIN['debit']))
            for store, X in ((self.Tf, self.F), (self.Th, self.H)):
                s = store[reg]
                if s.any():
                    out = rate * s
                    store[reg] = s - out
                    X[reg] += out

    def mutation(self, r):
        """A cube inside room r: every rule found there becomes a new, nudged rule, born in room r."""
        u, n = self.us[r], self.n
        side = min(int(u.mut_side), n)
        i, j = r // self.cols, r % self.cols
        x = int(self.rng.integers(0, n - side + 1))
        y = i * n + int(self.rng.integers(0, n - side + 1))
        z = j * n + int(self.rng.integers(0, n - side + 1))
        sl = np.ix_(np.arange(x, x + side), np.arange(y, y + side), np.arange(z, z + side))
        old, inv = np.unique(self.G[sl], return_inverse=True)
        eP, eQ = self.rng.normal(0, u.mut_sigma, self.K), self.rng.normal(0, u.mut_sigma, self.K)
        new = len(self.P) + np.arange(len(old))
        self.P = np.vstack([self.P, self.P[old] + eP])
        self.Q = np.vstack([self.Q, self.Q[old] + eQ])
        self.parent = np.concatenate([self.parent, old])
        self.row_room = np.concatenate([self.row_room, np.full(len(old), r)])
        self.G[sl] = new[inv].reshape(self.G[sl].shape).astype(np.int32)

    def plant(self, P, Q, point, block=None, origin=None, side=8):
        """As univers3d.Universe.plant, in the room of `point`; the block is kept inside that room."""
        P, Q = np.asarray(P, float), np.asarray(Q, float)
        if P.shape != (self.K,) or Q.shape != (self.K,):
            raise ValueError(f'cette espèce a {P.size} poids, ce monde a {self.K} noyaux')
        if block is None:
            block = np.random.default_rng(int(self.rng.integers(2 ** 31))).uniform(0, 1, (self.C, side, side, side))
        block = np.asarray(block, float)[:self.C, :self.n, :self.n, :self.n]
        if block.shape[0] < self.C:
            block = np.concatenate([block, np.zeros((self.C - block.shape[0],) + block.shape[1:])])
        r = self.room_at(point)
        n, b = self.n, block.shape[1:]
        lo = (0, (r // self.cols) * n, (r % self.cols) * n)
        start = [int(np.clip(round(point[a]) - b[a] // 2, lo[a], lo[a] + n - b[a])) for a in range(3)]
        I, J, K = np.ix_(*[np.arange(start[a], start[a] + b[a]) for a in range(3)])
        new = len(self.P)
        self.P, self.Q = np.vstack([self.P, P]), np.vstack([self.Q, Q])
        self.parent = np.append(self.parent, -1)
        self.row_room = np.append(self.row_room, r)
        before = self.A[:, I, J, K].sum(axis=0)
        block = block * ~self.S[I, J, K][None]
        self.A[:, I, J, K] += block
        self.G[I, J, K] = np.where(block.sum(axis=0) > before, new, self.G[I, J, K])
        if origin:
            self.origins[new] = dict(origin)
        return new, float(block.sum())

    def retune(self, settings):
        """New settings for a running grid: the walls, and each room's physics; matter and rules stay."""
        old = list(self.barriers)
        self.settings = dict(self.settings, **{k: v for k, v in settings.items() if k != 'seed'})
        kind = (self.settings.get('barrieres') or [self.kind()])[0]
        self.barriers = [kind if kind in KINDS else 'fermee'] * (self.k - 1)
        for r, room in enumerate(self.settings['pieces']):
            room = {key: v for key, v in room.items() if key not in ('gravite', 'ebullition', 'moteur', 'lumiere', 'champignons')}
            before = self.us[r].settings
            self.us[r].retune(dict(room, murs=(1, 1, 1)))
            if any(not np.array_equal(np.asarray(before.get(k, 0)), np.asarray(room.get(k, 0))) for k in ('R', 'r', 'a', 'b', 'w')):
                self._fk = {key: v for key, v in self._fk.items() if key[0] != r}
        immunite.attach(self, self.settings)
        if self.barriers != old:
            self._links()

    def room_of_rows(self):
        total = self.A.sum(axis=0)
        out, best = np.full(len(self.P), -1), np.zeros(len(self.P))
        for r in range(self.k):
            reg = self.slab(r)
            m = np.bincount(self.G[reg].ravel(), weights=total[reg].ravel(), minlength=len(self.P))
            out = np.where(m > best, r, out)
            best = np.maximum(best, m)
        return out

    def masses(self):
        return [float(self.A[(slice(None),) + self.slab(r)].sum()) for r in range(self.k)]

    def empty(self, keep):
        """Empty every room not in `keep` (their matter goes; for a grid seeded in a few rooms only, at the start)."""
        for r in range(self.k):
            if r not in keep:
                self.A[(slice(None),) + self.slab(r)] = 0
