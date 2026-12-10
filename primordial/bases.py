"""The base of a world (1.22.0): the live world, its dishes and its rooms on the base of any model, with everything
else the Atelier has (rules carried as genes, mutations, CRISPR, walls, terrain, food, heat, light, kingdoms).

A world's settings may carry a key "base". Without it, or with base "rouxel", the world is Rouxel Lenia+, the engine
as published and sealed by Study 6 (univers3d.py, untouched: this module only adds a subclass beside it, and
python verifier.py still checks the engine). With another base, one step of the world is:

    the motor turns (moteur.py)
    for each operator of the base, in order:            (the affinity U and the defence V are worked out again
                                                          from the matter before each operator, by the rules' genes)
        rouxel       Rouxel Lenia+: the matter flows along U and away from crowds, and each cell takes the rule of
                     the incoming matter with the best score (the engine's own moves and deposit)
        lenia        Lenia (Chan 2019):         A <- clip(A + dt_lenia U, 0, 1)
        asymptotique asymptotic Lenia:          A <- A + dt_asymptotique (clip((U + 1) / 2, 0, 1) - A)
        mace         MaCE (Papadopoulos and Guichard 2025): each cell shares its matter among itself and its 26
                     neighbours in proportion to exp(beta_mace U) at the receiver; each cell then takes the rule of
                     the incoming matter with the best score, as in the engine's deposit
        gray_scott   Gray-Scott (Pearson 1993) on the first two channels: U = A[0], V = A[1]
    then, as in the engine: eating, breaking down, cooling, the terrain's springs, light, boiling, mutations, CRISPR,
    the kingdoms' police.

The bases offered: "rouxel", "lenia", "asymptotique", "mace", "gray_scott", "metaordial", which applies the
operators listed in "operateurs" (any of the five, in that order), and "lois", THE TEST BASE: THE LAWS PER SPOT.

THE LAWS PER SPOT ("lois"). Each rule carries, beside its kernel genes P and Q, five law weights L (>= 0, adding up to 1)
for Lenia, asymptotic Lenia, Gray-Scott, Rouxel Lenia+ and MaCE. Each spot follows the laws of the rule that holds it,
in those proportions: its matter grows or shrinks by the three local laws (weighted), then the part weighted by
Rouxel Lenia+ flows and the part weighted by MaCE is shared, while the rest stays; the incoming matter decides the
spot's rule as in the engine. A new rule (a mutation, a CRISPR birth) inherits its parent's laws, nudged. So no model
is imposed: the laws rise, spread and mix where they hold, piece by piece. The affinity is worked out once a step for
all the laws (a choice: cheaper, and the same field for every law at a spot). It is a test base for everyone to run
the same way first; nothing here is a result until a sealed study says so. Walls and closed sides hold everywhere: nothing is
felt across them (the engine's padded kernels), MaCE sends nothing across them nor into a wall, Gray-Scott spreads
only along open links (the food and heat links).

OUR CHOICES, written here so they can be corrected: the order of the operators; the target of asymptotic Lenia is
clipped to [0, 1] because U, a sum of the rules' weighted growths, can leave [-1, 1]; MaCE's rule choice copies the
engine's (beta * matter sent * V + luck); Gray-Scott takes the first two channels and leaves the third alone.
Lenia, asymptotic Lenia and Gray-Scott do not conserve matter: the live world's count says by how much it changes.
Nothing here is declared alive.
"""
import math

import numpy as np

from . import gravite, moteur
from . import univers3d as U
from . import vite

OPERATORS = ('lenia', 'asymptotique', 'gray_scott', 'rouxel', 'mace')
BASES = ('rouxel', 'lenia', 'asymptotique', 'mace', 'gray_scott', 'metaordial', 'lois')
DEFAULT = dict(nom='rouxel', operateurs=['lenia', 'asymptotique', 'rouxel', 'mace'], dt_lenia=.1, dt_asymptotique=.1,
               beta_mace=8., du=2e-5, dv=1e-5, longueur=2.5, maillage=256, dt_gs=1., apport=.04, retrait=.06,
               melange=.5, ecart_lois=.1)
LAW_COLOURS = np.array([(.25, .50, .85),    # Lenia: blue
                        (.90, .62, .00),    # asymptotic Lenia: orange
                        (.18, .63, .35),    # Gray-Scott: green
                        (.10, .80, .72),    # Rouxel Lenia+: teal
                        (.80, .47, .65)])   # MaCE: pink


TEST_SEED, TEST_SIDE = 2026, 48
TEST_NAME = "Base d'essai commune : les lois par endroit (graine 2026)"


def test_base():
    """THE SHARED TEST BASE, the same for everyone: (name, settings, side). The physics of the kept world named "Lagune"
    (drawn at random and kept by eye at the start; the name says how it looked, nothing in it is a lagoon),
    the three kingdoms under light from the top, food, heat, terrain, simulated CRISPR at its default rates, closed walls,
    seed 2026, a cube of 48, and the laws per spot, each rule starting from its own drawn mixture of the five laws.
    Everyone runs this first, unchanged: "essai" tells the live world that its boxes must not change it."""
    import json
    from pathlib import Path
    from . import immunite, regnes, reglages
    worlds = {}
    for name in ('univers3d.json', 'univers3d_divisions.json'):
        path = Path(__file__).resolve().parent / 'data' / name
        if path.exists():
            worlds.update({w['name']: U.from_json(w['settings']) for w in json.loads(path.read_text(encoding='utf-8'))})
    lagune = worlds[reglages.KEPT['lagune']]
    s = regnes.ecosystem(lagune, regnes.KINGDOMS, TEST_SIDE, TEST_SEED)
    s.update(crispr=dict(immunite.DEFAULTS), murs=(1, 1, 1), base=dict(nom='lois', essai=True))
    return TEST_NAME, s, TEST_SIDE


def base_of(settings):
    """The base asked by these settings, completed with the defaults; None for Rouxel Lenia+ as it is."""
    b = settings.get('base') if isinstance(settings, dict) else None
    if not b or (b.get('nom') or 'rouxel') == 'rouxel':
        return None
    out = dict(DEFAULT, **b)
    if out['nom'] == 'lois':
        out['operateurs'] = list(OPERATORS)
    else:
        out['operateurs'] = [o for o in OPERATORS if o in (out['operateurs'] if out['nom'] == 'metaordial' else [out['nom']])]
    return out


def extras(settings):
    """True when the world has air and wet soil (air.py) or a fruiting fungus (champignon.py)."""
    s = settings or {}
    return bool(s.get('air') or s.get('fructification'))


def universe(settings, n=48, channels=3, **kw):
    """The right world for these settings: Rouxel Lenia+ as it is, or on another base, or with air and a mushroom."""
    if base_of(settings) or extras(settings):
        return BaseUniverse(settings, n=n, channels=channels, **kw)
    return U.Universe(settings, n=n, channels=channels, **kw)


class BaseUniverse(U.Universe):
    """A world of the Atelier on the base of another model (see the top of this file)."""

    def __init__(self, settings, n=48, channels=3, blocks=None, fill=.5):
        super().__init__(settings, n=n, channels=channels, blocks=blocks, fill=fill)
        self.base = base_of(settings)
        from . import air, champignon
        if air.config(settings) or champignon.config(settings):           # the air and the wet soil (air.py)
            if not air.config(settings):
                self.settings = settings = dict(settings, air=True)
            air.prepare(self)
        if champignon.config(settings):                                    # the mushroom (champignon.py)
            champignon.prepare(self)
        if self.base is not None and self.base['nom'] == 'lois':
            given = settings.get('lois')
            if given is not None and len(given) == len(self.P):                  # a dish, a world reopened: its own laws
                self.L = np.asarray(given, float)
            else:                                                                 # each rule its mixture of laws, drawn
                rng = np.random.default_rng(int(settings.get('seed', 1)) + 7)
                self.L = rng.dirichlet(np.full(len(OPERATORS), float(self.base['melange'])), size=len(self.P))
            self.law_rng = np.random.default_rng(int(settings.get('seed', 1)) + 8)

    def total(self):
        """The engine's total, and the mushrooms' tissue and spores (champignon.py)."""
        out = super().total()
        mass = getattr(self, 'spore_mass', None)
        if mass is not None and len(mass):
            out += float(mass.sum())
        tissue = getattr(self, 'tissue', None)
        return out + float(tissue.sum()) if tissue is not None else out

    def _after(self):
        """After the step: the room of the air (air.py), then the mushroom (champignon.py)."""
        if getattr(self, 'air_cfg', None):
            from . import air
            self.last_room = air.make_room(self)
        if getattr(self, 'fruit_cfg', None):
            from . import champignon
            champignon.step(self)
            if getattr(self, 'L', None) is not None:
                self._inherit_laws()                                              # spore lines are new rules

    def _inherit_laws(self):
        """New rules (mutations, CRISPR births) take their parent's laws, nudged; any rule without a parent draws its own."""
        k = len(self.P) - len(self.L)
        if k <= 0:
            return
        new = []
        for r in range(len(self.L), len(self.P)):
            par = int(self.parent[r]) if r < len(self.parent) else -1
            base = self.L[par] if 0 <= par < len(self.L) else self.law_rng.dirichlet(np.ones(len(OPERATORS)))
            x = np.clip(base + self.law_rng.normal(0, float(self.base['ecart_lois']), len(OPERATORS)), 0, None)
            new.append(x / x.sum() if x.sum() > 0 else base)
        self.L = np.concatenate([self.L, np.array(new)])

    def _with_mushrooms(self, out, level, gamma, spores=False):
        """The fruiting bodies in the colour of their rule, firm (champignon.py); with spores, the spores in yellow."""
        tissue = getattr(self, 'tissue', None)
        if tissue is not None and (tissue > 0).any():
            body = tissue > 0
            col = U.colours(self.P)[np.maximum(self.tissue_rule[body], 0)]
            light = np.clip(tissue[body] / max(level * .5, 1e-9), .35, 1)
            out[body, :3] = (col * (.45 + .55 * light[:, None]) * 255).astype(np.uint8)
            out[body, 3] = np.maximum(out[body, 3], (light ** gamma * 255).astype(np.uint8))
        pos = getattr(self, 'spore_pos', None)
        if spores and pos is not None and len(pos):
            n = np.array(self.G.shape)
            x, y, z = np.clip(np.rint(pos).astype(int), 0, n - 1).T
            out[x, y, z] = (255, 230, 60, 255)
        return out

    def _medium_picture(self, level, gamma):
        out = super().rgba(level=level, gamma=gamma, show='especes')
        soil = getattr(self, 'soil', None)
        if soil is not None:
            bare = soil & (out[..., 3] < 40)
            out[bare] = (120, 92, 60, 22)                                         # wet soil, faint
        return self._with_mushrooms(out, level, gamma, spores=True)

    def law_shares(self):
        """How much of the world's matter each law moves: [(name, share)], the matter-weighted mean of the spots' laws."""
        if getattr(self, 'L', None) is None:
            return None
        total = self.A.sum(axis=0)
        W = self.L[self.G]
        m = float(total.sum()) or 1.0
        shares = (W * total[..., None]).reshape(-1, len(OPERATORS)).sum(axis=0) / m
        return [(name, float(x)) for name, x in zip(('Lenia', 'Asymptotic Lenia', 'Gray-Scott', 'Rouxel Lenia+', 'MaCE'), shares)]

    def rgba(self, level=1., gamma=1.2, show='especes'):
        """The engine's pictures, and two more: "lois", each spot in the colours of its laws, mixed as they are mixed;
        "milieu", the soil in faint brown, the matter in the colour of its rule, the spores in the air in bright yellow."""
        if show == 'milieu':
            return self._medium_picture(level, gamma)
        if show != 'lois' or getattr(self, 'L', None) is None:
            return self._with_mushrooms(super().rgba(level=level, gamma=gamma, show=show if show != 'lois' else 'especes'), level, gamma)
        total = self.A.sum(axis=0)
        light = np.clip(total / level, 0, 1)
        col = self.L[self.G] @ LAW_COLOURS
        out = np.empty(self.G.shape + (4,), np.uint8)
        out[..., :3] = col * (.35 + .65 * light[..., None]) * 255
        out[..., 3] = light ** gamma * 255
        if self.S.any():
            out[self.S] = (106, 110, 124, 150)
        return out

    def retune(self, settings):
        super().retune(settings)
        self.base = base_of(self.settings) or dict(DEFAULT, operateurs=['rouxel'])

    # ---- the operators
    def _rouxel(self, Uf, V):
        """The engine's own moves and deposit (univers3d.Universe.step, the lines between fields() and the exchanges)."""
        A = self.A
        d = self.moves(Uf)
        self.last_moves, self._last = d, (A, Uf)
        ws = vite.each(lambda a: U._weights(d[..., a]), range(3))
        for a, c in enumerate(self.closed):
            if c:
                for side, out in ((0, 0), (-1, 2)):
                    edge = (slice(None),) * (1 + a) + (side,)
                    ws[a][1][edge] += ws[a][out][edge]
                    ws[a][out][edge] = 0
        luck = self.rng.gumbel(size=V.shape)
        self.A, self.G = vite.deposit(A, self.G, ws, V, luck, self.beta, self.S)

    def _lenia(self, Uf, V):
        self.A = np.clip(self.A + float(self.base['dt_lenia']) * Uf, 0, 1)
        self.A[:, self.S] = 0

    def _asymptotique(self, Uf, V):
        self.A = self.A + float(self.base['dt_asymptotique']) * (np.clip((Uf + 1) / 2, 0, 1) - self.A)
        self.A[:, self.S] = 0

    def _valid(self, o):
        """For each sender, whether the neighbour at offset o is inside the world (not across a closed side)."""
        ok = np.ones((self.n,) * 3, bool)
        for ax, (c, s) in enumerate(zip(self.closed, o)):
            if c and s:
                edge = [slice(None)] * 3
                edge[ax] = self.n - 1 if s > 0 else 0
                ok[tuple(edge)] = False
        return ok

    def _mace(self, Uf, V):
        A, G, S = self.A, self.G, self.S
        beta = float(self.base['beta_mace'])
        e = np.exp(beta * (Uf - Uf.max(axis=(1, 2, 3), keepdims=True)))          # (C, X, Y, Z): the appeal of each receiver
        e[:, S] = 0                                                               # nothing enters a wall
        offs = U.SHIFTS
        valid = {o: self._valid(o) for o in offs}
        at = {o: np.roll(e, tuple(-x for x in o), axis=(1, 2, 3)) * valid[o][None] for o in offs}   # receiver's appeal, seen from the sender
        Z = sum(at.values())
        stay = Z <= 0                                                             # a sender with nowhere to go keeps its matter
        Z = np.where(stay, 1.0, Z)
        newA = np.where(stay, A, 0.0)
        best = np.full(V.shape, -np.inf)
        newG = G.copy()
        luck = self.rng.gumbel(size=V.shape)
        for o in offs:
            part = np.where(stay, 0.0, A * at[o] / Z)                             # what each sender sends to o
            newA += np.roll(part, o, axis=(1, 2, 3))
            sent = part.sum(axis=0)
            score = np.roll(np.where(sent > 0, self.beta * sent * V + luck, -np.inf), o, axis=(0, 1, 2))
            win = score > best
            np.copyto(best, score, where=win)
            np.copyto(newG, np.roll(G, o, axis=(0, 1, 2)), where=win)
        self.A, self.G = newA, np.where(np.isfinite(best), newG, G)
        self.last_moves = np.zeros(A.shape + (3,))

    def _gray_scott(self, Uf, V, bounded=False):
        """Gray-Scott on channels 0 (u) and 1 (v). bounded: u and v held in [0, 1], the range the reaction is written
        for; the laws per spot need it, since food and heat can bring a spot's matter above 1."""
        b = self.base
        if self.C < 2:
            return
        dx = float(b['longueur']) / float(b['maillage'])
        r = max(float(b['du']), float(b['dv'])) * float(b['dt_gs']) / dx ** 2
        k = max(1, math.ceil(r * 6 / 0.95))                                       # 3D forward Euler stays stable
        dt = float(b['dt_gs']) / k
        u, v = self.A[0], self.A[1]
        if bounded:
            u, v = np.clip(u, 0, 1), np.clip(v, 0, 1)
        for _ in range(k):
            lap = []
            for X, D in ((u, float(b['du'])), (v, float(b['dv']))):
                L = np.zeros_like(X)
                for ax in range(3):                                               # only along open links (as food and heat)
                    f = (np.roll(X, -1, axis=ax) - X) * self.link[ax]
                    L += f - np.roll(f, 1, axis=ax)
                lap.append(D * L / dx ** 2)
            uvv = u * v * v
            u, v = (u + dt * (lap[0] - uvv + float(b['apport']) * (1 - u)),
                    v + dt * (lap[1] + uvv - (float(b['apport']) + float(b['retrait'])) * v))
            if bounded:
                u, v = np.clip(u, 0, 1), np.clip(v, 0, 1)
        self.A = self.A.copy()
        self.A[0], self.A[1] = u, v
        self.A[:, self.S] = 0

    def _laws_step(self):
        """One step of the laws per spot (see the top of this file)."""
        b, A, G, S = self.base, self.A, self.G, self.S
        Uf, V = self.fields()
        W = self.L[G]                                                             # (X, Y, Z, 5): the laws of each spot
        wl, wa, wg, wr, wm = (W[..., i][None] for i in range(len(OPERATORS)))
        # 1. the local laws, weighted
        dA = wl * (np.clip(A + float(b['dt_lenia']) * Uf, 0, 1) - A)
        dA += wa * float(b['dt_asymptotique']) * (np.clip((Uf + 1) / 2, 0, 1) - A)
        if self.C >= 2 and (W[..., 2] > 0).any():
            keep = self.A
            self.A = np.clip(keep, 0, 1)
            before = self.A
            self._gray_scott(Uf, V, bounded=True)
            dA += wg * (self.A - before)
            self.A = keep
        A1 = np.clip(A + dA, 0, None)
        A1[:, S] = 0
        # 2. the moving laws: the Rouxel Lenia+ part flows, the MaCE part is shared, the rest stays
        d = self.moves(Uf)
        self.last_moves, self._last = d * wr[..., None], (A1, Uf)
        ws = [list(U._weights(d[..., a])) for a in range(3)]
        for a, c in enumerate(self.closed):
            if c:
                for side, out in ((0, 0), (-1, 2)):
                    edge = (slice(None),) * (1 + a) + (side,)
                    ws[a][1][edge] += ws[a][out][edge]
                    ws[a][out][edge] = 0
        e = np.exp(float(b['beta_mace']) * (Uf - Uf.max(axis=(1, 2, 3), keepdims=True)))
        e[:, S] = 0
        offs = U.SHIFTS
        at = {o: np.roll(e, tuple(-x for x in o), axis=(1, 2, 3)) * self._valid(o)[None] for o in offs}
        Z = sum(at.values())
        alone = Z <= 0
        Z = np.where(alone, 1.0, Z)
        Ar, Am = A1 * wr, A1 * wm
        As = A1 - Ar - Am + np.where(alone, Am, 0.0)                             # MaCE matter with nowhere to go stays
        Am = np.where(alone, 0.0, Am)
        newA = np.zeros_like(A1)
        best = np.full(V.shape, -np.inf)
        newG = G.copy()
        luck = self.rng.gumbel(size=V.shape)
        solid = bool(S.any())
        for o in offs:
            i, j, k = (x + 1 for x in o)
            part = Ar * (ws[0][i] * ws[1][j] * ws[2][k]) + Am * at[o] / Z
            if o == (0, 0, 0):
                part = part + As
            if solid and o != (0, 0, 0):                                          # into a wall: it stays where it was
                stop = np.roll(S, tuple(-x for x in o), axis=(0, 1, 2))
                newA += part * stop
                part = part * ~stop
            newA += np.roll(part, o, axis=(1, 2, 3))
            sent = part.sum(axis=0)
            score = np.roll(np.where(sent > 0, self.beta * sent * V + luck, -np.inf), o, axis=(0, 1, 2))
            win = score > best
            np.copyto(best, score, where=win)
            np.copyto(newG, np.roll(G, o, axis=(0, 1, 2)), where=win)
        self.A, self.G = newA, np.where(np.isfinite(best), newG, G)
        return Uf

    # ---- one step
    def step(self):
        if self.base is None or self.base['operateurs'] == ['rouxel'] and self.base['nom'] != 'lois':
            out = super().step()                                                  # Rouxel Lenia+ exactly
            self._after()
            return out
        moteur.turn(self)
        self.last_moves = np.zeros(self.A.shape + (3,))
        Uf = V = None
        if self.base['nom'] == 'lois':
            Uf = self._laws_step()
        else:
            for op in self.base['operateurs']:
                Uf, V = self.fields()                                             # from the matter as it is now
                getattr(self, '_' + op)(Uf, V)
        if getattr(self, '_last', None) is None:
            self._last = (self.A, Uf)
        if self.ex or self.Tf.any() or self.Th.any():
            self._exchange(Uf)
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
        if getattr(self, 'L', None) is not None:
            self._inherit_laws()
        self._after()
        return self.A
