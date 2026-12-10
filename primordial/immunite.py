"""CRISPR-Cas9 inside the live cells (1.5.0): a model on letters, nothing here is a laboratory protocol.

Every species (a rule: its rows of P and Q) has a GENE: its numbers written in the four letters A, C, G, T,
four letters a number. A species that carries Cas9 keeps GUIDES of 20 letters.
  acquiring  where a carrier touches another species it has no guide against, it sometimes copies 20 letters
             of that species' gene, next to an N-G-G (a spacer, as bacteria keep pieces of their viruses);
             never letters found in its own gene.
  cutting    where a carrier touches a species one of its guides matches (exactly, with the N-G-G after it),
             part of the touched cells of that species are cut. The repair decides what the cut does:
               perte    letters are lost, the rule is broken: the matter of the cell becomes food and heat
                        (only in a world with exchanges, where food is eaten again; elsewhere this repair is
                        left out, or the world would slowly empty)
               ajout    one letter is added at the cut, a copy of the letter before it (the most common small
                        insertion Cas9 leaves): the gene, read again, is a new rule, a new species whose
                        parent is the cut one (it carries the same guides); the guide no longer matches it
               modele   the gene is rewritten from the cutter's: the cell's matter now carries the cutter's rule
  escaping   a mutation that changes the letters under the guide, or an `ajout` repair, and the guide is blind.
Nothing is made or lost: matter stays matter, or becomes food and heat, to the last digit.
PROPOSALS, all of them: the way numbers are written in letters, exact matching, the rates, the three repairs and
their shares, half food and half heat, guides inherited by the mutants, how many guides a species keeps.
"""
import numpy as np

from . import crispr

LETTERS = 'ACGT'
LO, HI = -.5, 1.5                       # the span of a number written in four letters (256 steps)
LIVE, MIN_FACES = .05, 4                # matter that counts as present; faces two species must share to meet
REPAIRS = ('perte', 'ajout', 'modele')
REPAIR_WORDS = {'perte': 'perte (la matière devient nourriture et chaleur)', 'ajout': 'ajout (une nouvelle espèce)',
                'modele': 'modèle (la cellule prend la règle de celle qui coupe)'}
DEFAULTS = dict(porteurs=1., acquisition=.01, coupe=.05, perte=.4, ajout=.3, modele=.3, chaque=10, guides_max=4)


def gene_of(P, Q):
    """The gene of a rule: each number of P then Q as four letters (most significant first)."""
    v = np.concatenate([np.asarray(P, float).ravel(), np.asarray(Q, float).ravel()])
    q = np.clip(np.rint((v - LO) / (HI - LO) * 255), 0, 255).astype(int)
    return ''.join(LETTERS[(x >> s) & 3] for x in q for s in (6, 4, 2, 0))


def rule_of(gene, P0, Q0, gene0=None):
    """The rule a gene codes for, read four letters a number (letters past the end are lost, missing ones keep the
    old number). Where the four letters are those of `gene0`, the exact number of (P0, Q0) is kept."""
    P0, Q0 = np.asarray(P0, float), np.asarray(Q0, float)
    old = np.concatenate([P0, Q0])
    gene0 = gene_of(P0, Q0) if gene0 is None else gene0
    new = old.copy()
    for i in range(len(old)):
        word = gene[4 * i:4 * i + 4]
        if len(word) == 4 and word != gene0[4 * i:4 * i + 4]:
            q = 0
            for ch in word:
                q = q * 4 + LETTERS.index(ch)
            new[i] = LO + q / 255 * (HI - LO)
    return new[:len(P0)], new[len(P0):]


def has_exchanges(u):
    """Food is eaten somewhere in this world (a cube with exchanges, or a stack with one such room)."""
    if hasattr(u, 'us'):
        return any(r.ex for r in u.us)
    return bool(getattr(u, 'ex', None))


def attach(u, settings):
    """Give the world its CRISPR (settings['crispr'], a dict of rates), update it, or take it away (None)."""
    cfg = settings.get('crispr')
    cur = getattr(u, 'crispr', None)
    if cfg is None:
        u.crispr = None
    elif cur is None:
        u.crispr = Immunity(cfg, int(settings.get('seed', 0)))
    else:
        cur.cfg = dict(DEFAULTS, **cfg)


class Immunity:
    def __init__(self, cfg=None, seed=0):
        self.cfg = dict(DEFAULTS, **(cfg or {}))
        self.rng = np.random.default_rng(int(seed) + 9)
        self.cas, self.guides = [], []            # per rule: carries Cas9; its guides (20 letters each)
        self._genes, self._sites, self._made = {}, {}, {}
        self.events = []                          # what happened since the last `take_events`
        self.counts = dict(espaceurs=0, coupes=0, perte=0, ajout=0, modele=0, cases=0)
        self._told = set()

    # ---------- rules, genes, guides
    def _sync(self, u):
        """Rules that appeared (mutations, plantings): a mutant carries what its parent carries."""
        for r in range(len(self.cas), len(u.P)):
            p = int(u.parent[r])
            if 0 <= p < len(self.cas):
                self.cas.append(self.cas[p])
                self.guides.append(list(self.guides[p]))
            else:
                self.cas.append(bool(self.rng.random() < self.cfg['porteurs']))
                self.guides.append([])

    def gene(self, u, r):
        if r not in self._genes:
            self._genes[r] = gene_of(u.P[r], u.Q[r])
        return self._genes[r]

    def sites(self, u, r):
        """{guide: cut position} for every place Cas9 could cut the gene of rule r."""
        if r not in self._sites:
            self._sites[r] = {g: cut for g, cut, _ in reversed(crispr.sites(self.gene(u, r)))}
        return self._sites[r]

    def hit(self, u, i, j):
        """(guide, cut position) when a guide of rule i matches the gene of rule j, else None."""
        sites = self.sites(u, j)
        for g in self.guides[i]:
            if g in sites:
                return g, sites[g]
        return None

    # ---------- who touches whom
    @staticmethod
    def _walls(u, m, ax):
        """No meeting through a closed outer wall, nor through a wall between rooms that matter cannot cross."""
        cut = [slice(None)] * 3
        if u.closed[ax]:
            cut[ax] = -1
            m[tuple(cut)] = False
        if hasattr(u, 'cuts'):                                                  # a grid of rooms (grille.py)
            for layer in u.cuts(ax, ('ouverte',)):
                cut = [slice(None)] * 3
                cut[ax] = layer
                m[tuple(cut)] = False
        elif ax == 2 and hasattr(u, 'barriers'):
            for b, kind in enumerate(u.barriers):
                if kind != 'ouverte':
                    m[:, :, (b + 1) * u.n - 1] = False
        return m

    def _around(self, u):
        """For one look: the rule of each cell's matter (-1 where there is none), and the same for its six
        neighbours (-1 too where a wall stands between them)."""
        here = np.where(u.A.sum(axis=0) > LIVE, u.G, -1)
        around = []
        for ax in range(3):
            ok = self._walls(u, np.ones(here.shape, bool), ax)                 # may this cell meet the next one?
            around.append(np.where(ok, np.roll(here, -1, ax), -1))                              # the next cell
            around.append(np.where(np.roll(ok, 1, ax), np.roll(here, 1, ax), -1))               # the one before
        return here, around

    def contacts(self, u, view=None):
        """{(i, j): faces shared by matter of rule i and matter of rule j} (both orders)."""
        here, around = view or self._around(u)
        out = {}
        rows = len(u.P)
        for b in around[::2]:
            m = (here >= 0) & (b >= 0) & (here != b)
            if m.any():
                code, count = np.unique(here[m].astype(np.int64) * rows + b[m], return_counts=True)
                for c, k in zip(code.tolist(), count.tolist()):
                    i, j = divmod(c, rows)
                    out[(i, j)] = out.get((i, j), 0) + k
                    out[(j, i)] = out.get((j, i), 0) + k
        return out

    def touching(self, u, i, j, view=None):
        """The cells of rule j whose matter touches matter of rule i."""
        here, around = view or self._around(u)
        near = around[0] == i
        for b in around[1:]:
            near |= b == i
        return near & (here == j) & (u.G == j)

    # ---------- one look
    def step(self, u):
        self._sync(u)
        if u.tick % int(self.cfg['chaque']):
            return
        view = self._around(u)                                  # as the look begins; cells cut during it are checked again
        for (i, j), faces in sorted(self.contacts(u, view).items()):
            if faces < MIN_FACES or not self.cas[i]:
                continue
            found = self.hit(u, i, j)
            if found:
                self._cut(u, i, j, *found, view)
            elif self.rng.random() < self.cfg['acquisition']:
                self._acquire(u, i, j)

    def _acquire(self, u, i, j):
        own = self.gene(u, i) + ' ' + crispr.reverse(self.gene(u, i))
        choice = [g for g in sorted(self.sites(u, j)) if g not in own and g not in self.guides[i]]
        if not choice:
            return
        g = choice[int(self.rng.integers(len(choice)))]
        self.guides[i] = (self.guides[i] + [g])[-int(self.cfg['guides_max']):]
        self.counts['espaceurs'] += 1
        self.events.append(dict(pas=u.tick, quoi='espaceur', par=i, cible=j, guide=g))

    def _cut(self, u, i, j, guide, cut, view=None):
        where = np.argwhere(self.touching(u, i, j, view))
        where = where[self.rng.random(len(where)) < self.cfg['coupe']]
        k = len(where)
        if not k:
            return
        cells = tuple(where.T)
        inA = (slice(None),) + cells
        w = np.array([max(float(self.cfg[r]), 0.) for r in REPAIRS])
        if not has_exchanges(u):
            w[0] = 0.
        if w.sum() <= 0:
            return
        repair = REPAIRS[int(self.rng.choice(3, p=w / w.sum()))]
        matter = float(u.A[inA].sum())
        new, born = None, False
        if repair == 'perte':
            heat = float((getattr(u, 'ex', None) or {}).get('part_chaleur', .5))
            m = u.A[inA].sum(axis=0)
            u.F[cells] += (1 - heat) * m
            u.H[cells] += heat * m
            u.A[inA] = 0
        elif repair == 'ajout':
            old = self.gene(u, j)
            gene = crispr.insert(old, cut, old[max(cut - 1, 0)])
            new = self._made.get((j, gene))
            if new is None:
                P, Q = rule_of(gene, u.P[j], u.Q[j], self.gene(u, j))
                new = self._made[(j, gene)] = len(u.P)
                u.P, u.Q = np.vstack([u.P, P]), np.vstack([u.Q, Q])
                u.parent = np.append(u.parent, j)
                if hasattr(u, 'row_room'):
                    u.row_room = np.append(u.row_room, u.row_room[j])
                self._sync(u)
                born = True
            u.G[cells] = new
        else:
            u.G[cells] = i
        self.counts['coupes'] += 1
        self.counts[repair] += 1
        self.counts['cases'] += k
        first = (i, j, repair) not in self._told
        self._told.add((i, j, repair))
        self.events.append(dict(pas=u.tick, quoi='coupe', par=i, cible=j, guide=guide, reparation=repair, cases=k,
                                matiere=matter, regle=new, nouvelle=new if born else None, premiere=first))

    # ---------- telling
    def take_events(self):
        out, self.events = self.events, []
        return out

    def summary(self, u=None):
        c = self.counts
        carriers = f'{sum(self.cas)} règles porteuses de Cas9 sur {len(self.cas)} · ' if self.cas else ''
        return (f"CRISPR : {carriers}{c['espaceurs']} espaceurs acquis · {c['coupes']} coupes "
                f"({c['perte']} pertes, {c['ajout']} ajouts, {c['modele']} modèles), {c['cases']} cases coupées")

    def record(self, u, rules=None):
        """What to keep of it with a saved world: the rates, the counts, and for each rule its gene and guides."""
        self._sync(u)
        rules = range(len(u.P)) if rules is None else rules
        return dict(format='primordial-crispr/1', reglages=self.cfg, comptes=self.counts,
                    regles=[dict(numero=int(r), cas9=bool(self.cas[r]), gene=self.gene(u, r), guides=list(self.guides[r]),
                                 parent=int(u.parent[r])) for r in rules])


def text(ev):
    """One event in plain French, for the notebook."""
    if ev['quoi'] == 'espaceur':
        return f"CRISPR : la règle {ev['par']} garde un espaceur de la règle {ev['cible']} : {ev['guide']}"
    more = f", nouvelle règle {ev['nouvelle']}" if ev.get('nouvelle') is not None else ''
    return (f"CRISPR : la règle {ev['par']} coupe la règle {ev['cible']} (guide {ev['guide']}) · réparation : "
            f"{REPAIR_WORDS[ev['reparation']]} · {ev['cases']} cases, {ev['matiere']:.1f} de matière{more}")
