"""Open space (1.23.0): a dish with no walls, computed only around its body.

The engine (univers3d.py) runs unchanged in a box of `side` cells whose faces join. After every step:
  EDGE    the outer EDGE cells are set back to the medium. What was there, minus the medium, has left the box: it is
          counted per channel (`left`) and it does not come back.
  ZONE    while the body's centre stays within ZONE cells of the box's middle, the box does not move: you see the body
          go. When it would leave that zone, a save point is written first (by the dish that runs it), then the box is
          shifted by whole cells so the body is in the middle again. On a grid whose faces join, a whole-cell shift
          changes nothing in the physics: the numbers stay the same to rounding (1e-15). With several species, the
          chance that decides which species takes a cell is drawn cell by cell in the box: after a shift it falls
          differently (the same law, another draw). The shift is added to `origin`, where the box sits in a world
          with no end, and the body's path is read there.
  ROOM    the room left around the body (the side, less its length, less twice the kernels' reach) is watched: below
          0 the body could feel itself across the box, and the dish says so.
  PIECES  when the body is in several pieces, each piece can be copied into a box of its own (`piece_start`); a
          region drawn by hand too (`region_start`). These are copies: the dish they come from goes on unchanged.
Open space carries matter and its rules only: no rock, food, heat or light (PROPOSAL). The medium is nothing, or one
density per channel, the same everywhere.
The fifteen gliders whose settings and seeds are public (data/planeurs_publics.json: byte for byte the
gliders_with_seeds.json of the archive 10.5281/zenodo.25317469) start as in Study 10: the study's ball from its own
seed, its world's own chance, the growth rate at 0. Any other Study 10 world starts the same way from the opened key
(data/etude10_cle.json, the same archive).
Checked before this module (exploratory, 17 Dec 2026, open_space.py in that archive): distances within 3 % of a
wrapped cube of 64 for four Study 10 travellers; matter accounted for to 1e-10.
PROPOSALS: the side 48, the edge 2 cells, the zone 6 cells, a piece counts from 5 % of the matter and 20 cells.
Nothing here is declared alive.
"""
import json
from pathlib import Path

import numpy as np

from . import corps, especes, etats, univers3d as U

SIDE, SIDES = 48, (32, 48, 64, 80)
EDGE, ZONE = 2, 6
BODY_FRAC, PIECE_SHARE = .05, .05
SPATIAL = ('A', 'G', 'F', 'H', 'Tf', 'Th', 'S')
DATA = Path(__file__).resolve().parent / 'data'
GLIDERS, KEY10 = DATA / 'planeurs_publics.json', DATA / 'etude10_cle.json'
ARCHIVE = 'https://doi.org/10.5281/zenodo.25317469'
NICK = {'Y015': 'var. cyanescens'}


def reach(settings):
    """How far a cell feels, in cells: the kernels' radius times their largest ring."""
    r = settings.get('r', 1.)
    return float(settings['R']) * float(np.max(r))


class Espace:
    """The open space around one universe `u` whose faces join (walls 0)."""

    def __init__(self, u, medium=None, edge=EDGE, zone=ZONE, origin=(0, 0, 0), left=None, jumps=0):
        self.u = u
        self.n, self.k = int(u.A.shape[1]), int(u.A.shape[0])
        self.medium = np.zeros(self.k) if medium is None else np.asarray(medium, float)
        self.edge_cells, self.zone = int(edge), float(zone)
        self.edge = np.ones((self.n,) * 3, bool)
        e = self.edge_cells
        self.edge[e:-e, e:-e, e:-e] = False
        self.origin = np.array(origin, int)
        self.left = np.zeros(self.k) if left is None else np.asarray(left, float)
        self.jumps, self.R = int(jumps), reach(u.settings)
        self.mask, self.centre, self.room, self.least_room, self.pieces, self.start = None, None, np.inf, np.inf, [], None
        self.look()
        self.start = self.position()

    # ---------- the edge
    def clear_edge(self):
        """The edge back to the medium. Returns the matter that left the box this time (all channels)."""
        A = self.u.A
        out = A[:, self.edge].sum(axis=1) - self.medium * self.edge.sum()
        self.left += out
        A[:, self.edge] = self.medium[:, None]
        return float(out.sum())

    # ---------- the body and its pieces
    def density(self):
        return np.clip(self.u.A.sum(axis=0) - self.medium.sum(), 0, None)

    def look(self):
        """Find the body (the largest piece) and the pieces; measure the room left around the body."""
        T = self.density()
        top = float(T.max())
        if top <= 0:
            self.mask, self.centre, self.pieces = None, None, []
            return
        lab = corps.label(T > max(BODY_FRAC * top, 1e-12))
        sizes = np.bincount(lab.ravel(), weights=T.ravel())
        cells = np.bincount(lab.ravel())
        sizes[0] = 0
        big = int(sizes.argmax())
        self.mask = lab == big
        self.centre = self._centre(self.mask, T)
        total = float(sizes.sum())
        self.pieces = [dict(rang=int(i), cases=int(cells[i]), matiere=float(sizes[i]))
                       for i in np.argsort(-sizes) if i and cells[i] >= corps.MIN_CELLS and sizes[i] >= PIECE_SHARE * total]
        self._labels = lab
        length = max(int(self.mask.any(axis=tuple(j for j in range(3) if j != a)).sum()) for a in range(3))
        self.room = self.n - length - 2 * self.R
        self.least_room = min(self.least_room, self.room)

    def _centre(self, mask, T):
        w = T * mask
        idx = np.indices(mask.shape).reshape(3, -1)
        return (idx * w.ravel()).sum(axis=1) / max(float(w.sum()), 1e-12)

    def position(self):
        """The body's centre in the world with no end (cells), or None."""
        return None if self.centre is None else self.origin + self.centre

    def travelled(self):
        p = self.position()
        return 0. if p is None or self.start is None else float(np.linalg.norm(p - self.start))

    def leaving(self):
        """True when the body's centre is more than ZONE cells from the box's middle."""
        return self.centre is not None and float(np.abs(self.centre - self.n // 2).max()) > self.zone

    def follow(self):
        """Shift the box by whole cells so the body is in the middle again (the same physics, to rounding). Returns the shift."""
        if self.centre is None:
            return np.zeros(3, int)
        sh = np.round(self.n // 2 - self.centre).astype(int)
        if not sh.any():
            return sh
        for name in SPATIAL:
            a = getattr(self.u, name, None)
            if isinstance(a, np.ndarray) and a.shape[-3:] == (self.n,) * 3:
                a[...] = np.roll(a, tuple(int(s) for s in sh), axis=(-3, -2, -1))
        self.origin -= sh
        self.jumps += 1
        self.look()
        return sh

    def meta(self):
        """What a save point keeps of the open space, beside the world's own state."""
        return dict(origine=[int(v) for v in self.origin], sortie=[float(v) for v in self.left], cote=self.n, bord=self.edge_cells,
                    zone=self.zone, milieu=[float(v) for v in self.medium], sauts=self.jumps,
                    depart=None if self.start is None else [float(v) for v in self.start])

    @classmethod
    def from_meta(cls, u, m):
        s = cls(u, m.get('milieu'), m.get('bord', EDGE), m.get('zone', ZONE), m.get('origine', (0, 0, 0)), m.get('sortie'), m.get('sauts', 0))
        if m.get('depart') is not None:
            s.start = np.asarray(m['depart'], float)
        return s

    def text(self):
        from .i18n import tr
        p = self.position()
        where = tr('lab.espace.corps_perdu', 'corps perdu') if p is None else f"({p[2]:.0f}, {p[1]:.0f}, {p[0]:.0f})"
        room = f"{self.room:.0f}" if np.isfinite(self.room) else '–'
        out = tr('lab.espace.texte', 'espace ouvert {side}³ · {d:.1f} cases parcourues · au point {where} (x, y, z) · {jumps} recentrages · '
                                     'place autour du corps {room} (au plus juste {least:.0f}) · sortie de la boîte {left:.3f}').format(
            side=self.n, d=self.travelled(), where=where, jumps=self.jumps, room=room, least=self.least_room, left=float(self.left.sum()))
        if len(self.pieces) > 1:
            out += tr('lab.espace.morceaux_n', ' · {n} morceaux').format(n=len(self.pieces))
        if self.room < 0:
            out += tr('lab.espace.trop_pres', ' · TROP PRÈS : le corps peut se sentir à travers la boîte')
        return out


# ---------- a new open box from any state: the whole body, one piece, or a region drawn by hand
def open_start(arrays, meta, keep, side=SIDE, name=None, zone=ZONE, medium=None):
    """(arrays, meta) of a new open box of `side`, holding the matter of `arrays` where `keep` (a mask of the source
    world) is true, its centre in the middle. Only matter and its rules come along (no rock, food, heat or light).
    The source may be a closed dish, a world whose faces join, or an open box (its place in the endless world is kept).
    Raises ValueError when nothing is kept or the kept matter does not fit."""
    A = np.asarray(arrays['A'], float)
    G = np.asarray(arrays['G'], np.int32)
    n = A.shape[1]
    keep = np.asarray(keep, bool) & (A.sum(axis=0) > 0)
    if not keep.any():
        raise ValueError('rien à garder ici : pas de matière')
    src = meta.get('espace') or {}
    walls = [int(w) for w in (meta['reglages'].get('murs') or [0, 0, 0])]
    T = A.sum(axis=0) * keep
    idx = np.argwhere(keep)
    c = np.zeros(3)
    for ax in range(3):                                   # across faces that join (open boxes too): the circular mean
        p = T.sum(axis=tuple(j for j in range(3) if j != ax))
        if walls[ax]:
            c[ax] = (np.arange(n) * p).sum() / p.sum()
        else:
            ang = 2 * np.pi * np.arange(n) / n
            c[ax] = (np.angle((p * np.exp(1j * ang)).sum()) * n / (2 * np.pi)) % n
    c = np.round(c).astype(int)
    d = idx - c
    for ax in range(3):
        if not walls[ax]:
            d[:, ax] = (d[:, ax] + n // 2) % n - n // 2
    new = d + side // 2
    inside = ((new >= 0) & (new < side)).all(axis=1)
    if not inside.all():
        raise ValueError(f'trop grand pour une boîte de {side} : choisis un côté plus grand')
    out = {}
    for key, v in arrays.items():
        v = np.asarray(v)
        if key in SPATIAL:
            out[key] = np.zeros(v.shape[:-3] + (side,) * 3, v.dtype)
        elif v.ndim >= 3 and v.shape[-3:] == (n,) * 3:      # vapour, rock under a paddle: features open space leaves out
            continue
        else:
            out[key] = v.copy()
    med = np.zeros(A.shape[0]) if medium is None else np.asarray(medium, float)
    out['A'][:] = med[:, None, None, None]
    out['A'][:, new[:, 0], new[:, 1], new[:, 2]] = A[:, idx[:, 0], idx[:, 1], idx[:, 2]]
    out['G'][new[:, 0], new[:, 1], new[:, 2]] = G[idx[:, 0], idx[:, 1], idx[:, 2]]
    m = json.loads(json.dumps(meta))
    r = m['reglages']
    r['murs'] = [0, 0, 0]
    for key in ('terrain', 'lumiere', 'champignons', 'gravite', 'ebullition', 'moteur', 'echanges'):
        if key in r:
            r[key] = None
    m['cote'] = int(side)
    m['genre'] = 'cube'
    m['raison'] = 'espace ouvert'
    if name:
        m['nom'] = name
    origin = np.asarray(src.get('origine', (0, 0, 0)), int) + c - side // 2
    m['espace'] = dict(origine=[int(v) for v in origin], sortie=[0.] * int(A.shape[0]), cote=int(side), bord=EDGE, zone=float(zone),
                       milieu=[float(v) for v in med], sauts=0, depart=None,
                       vient_de=dict(nom=str(meta.get('nom') or ''), pas=int(meta.get('pas', 0)), matiere_gardee=float(T.sum())))
    if m.get('boite'):
        m['boite'] = dict(m['boite'], substrat='espace ouvert', milieu='espace ouvert')
    return out, m


def body_mask(arrays, meta):
    """The largest body of a state (as Espace.look, but on saved arrays)."""
    T = np.asarray(arrays['A'], float).sum(axis=0)
    lab = corps.label(T > max(BODY_FRAC * float(T.max()), 1e-12), [int(w) for w in (meta['reglages'].get('murs') or [0, 0, 0])])
    sizes = np.bincount(lab.ravel(), weights=T.ravel())
    sizes[0] = 0
    return lab == int(sizes.argmax())


def piece_masks(arrays, meta, least_share=PIECE_SHARE):
    """The pieces of a state, largest first, as masks (grown by one cell, so each keeps its thin edge)."""
    T = np.asarray(arrays['A'], float).sum(axis=0)
    closed = [int(w) for w in (meta['reglages'].get('murs') or [0, 0, 0])]
    lab = corps.label(T > max(BODY_FRAC * float(T.max()), 1e-12), closed)
    sizes = np.bincount(lab.ravel(), weights=T.ravel())
    cells = np.bincount(lab.ravel())
    sizes[0] = 0
    out = []
    for i in np.argsort(-sizes):
        if i and cells[i] >= corps.MIN_CELLS and sizes[i] >= least_share * sizes.sum():
            m = lab == i
            g = m.copy()
            for ax in range(3):
                g |= np.roll(m, 1, ax) | np.roll(m, -1, ax)
            out.append(g)
    return out


def region_mask(shape, plane_axis, rows, cols):
    """Every cell under a rectangle drawn on a picture of one plane: the rectangle's rows and columns, all the depth."""
    m = np.zeros(shape, bool)
    axes = [a for a in range(3) if a != plane_axis]
    sl = [slice(None)] * 3
    sl[axes[0]] = slice(int(rows[0]), int(rows[1]) + 1)
    sl[axes[1]] = slice(int(cols[0]), int(cols[1]) + 1)
    m[tuple(sl)] = True
    return m


# ---------- the public gliders and the Study 10 worlds
def gliders():
    """[(code, name)] of the gliders whose settings and seeds are public."""
    data = json.loads(GLIDERS.read_text(encoding='utf-8'))
    out = []
    for g in data['gliders']:
        from .i18n import tr
        name = g['name'] or (tr('lab.poste.monde_deux_canaux', 'Monde {c}, deux canaux').format(c=g['code']) if g.get('channels') == 2
                             else tr('lab.poste.monde_code', 'Monde {c}').format(c=g['code']))
        if g['code'] in NICK:
            name += ' ' + NICK[g['code']]
        out.append((g['code'], name))
    return out


def _smooth(a, sigma=1.5):
    """Study 10's smoothing (etude10.py, sealed): Gaussian on the wrapped grid, by NumPy's Fourier transform."""
    n = a.shape[-1]
    f = np.fft.fftfreq(n)
    k2 = f[:, None, None] ** 2 + f[None, :, None] ** 2 + f[None, None, :] ** 2
    g = np.exp(-2 * (np.pi * sigma) ** 2 * k2)
    return np.real(np.fft.ifftn(np.fft.fftn(a, axes=(-3, -2, -1)) * g, axes=(-3, -2, -1)))


def _ball(cells, matter, channels, n, seed, emptied=()):
    """Study 10's starting ball (etude10.synthetic_body and etude10.ball, sealed): `cells` cells of smoothed noise
    from its own seed, the matter shared equally between the channels (all in the first with one channel). A channel
    emptied at the start (the two-channel batch) gives its matter to the others."""
    side = int(np.ceil(cells ** (1 / 3)))
    body = np.zeros((3, side, side, side))
    share = np.array([1., 0, 0]) if channels == 1 else np.full(3, 1 / 3)
    body.reshape(3, -1)[:, :cells] = (matter * share / cells)[:, None]
    for c in emptied:
        body[c] = 0
    if emptied:
        body *= matter / body.sum()
    rng = np.random.default_rng(int(seed))
    count = int((body.sum(0) > .1).sum())
    r = (3 * count / (4 * np.pi)) ** (1 / 3)
    x = np.arange(n) - (n - 1) / 2
    inside = (x[:, None, None] ** 2 + x[None, :, None] ** 2 + x[None, None, :] ** 2) <= r * r
    a = _smooth(rng.uniform(0, 1, (body.shape[0], n, n, n))) * inside
    target = body.sum(axis=(1, 2, 3))
    with np.errstate(invalid='ignore', divide='ignore'):
        a = a * np.nan_to_num(target / a.sum(axis=(1, 2, 3)))[:, None, None, None]
    return a


def _entry(code):
    """(settings, seed, channels, emptied, name, study settings) of a public glider or a Study 10 world."""
    pub = json.loads(GLIDERS.read_text(encoding='utf-8'))
    for g in pub['gliders']:
        if g['code'] == code:
            emptied = (g['channel_emptied_at_start'],) if g.get('channel_emptied_at_start') is not None else ()
            channels = 3 if emptied else int(g['channels'])
            name = dict(gliders())[code]
            return g['settings'], g['seed'], channels, emptied, name, pub['study10_settings']
    if not KEY10.exists():
        raise ValueError(f'{code} : ni un planeur publié ni un monde connu')
    key = json.loads(KEY10.read_text(encoding='utf-8'))
    r = key['cle'].get(code)
    if r is None:
        raise ValueError(f"{code} : pas un monde de l'étude 10")
    return r['reglages'], r['graine'], int(r['voies']), (), f'Monde {code}', key['reglages']


def glider_start(code, side=SIDE, zone=ZONE, medium=None):
    """(dish, (arrays, meta)) for a public glider or a Study 10 world, in an open box of `side`: the study's ball
    from its seed, its world's own chance, the growth rate at 0, the ball's centre in the middle (as the open-space
    runs of the archive)."""
    settings, seed, channels, emptied, name, cfg = _entry(code)
    return world_start(settings, seed, channels, emptied, name, cfg, side, zone, medium,
                       came_from=dict(etude10=code, graine=int(seed), canaux=channels, canal_vide=list(emptied), archive=ARCHIVE))


def world_start(settings, seed, channels, emptied, name, cfg, side=SIDE, zone=ZONE, medium=None, came_from=None):
    """(dish, (arrays, meta)) for any world started as in Study 10 (its settings, its ball's seed and channels), in an
    open box of `side`. glider_start and the tournament entries (tournoi.py) both start here."""
    from .bases import universe
    s = U.from_json(dict(settings, rate=0.))
    s['murs'] = [0, 0, 0]
    u = universe(s, n=int(side))
    n0 = int(cfg['n_rand'])
    if side < n0:
        raise ValueError(f'une boîte de {side} est plus petite que le cube de l’étude ({n0})')
    A = _ball(int(cfg['ball_cells']), float(cfg['ball_matter']), channels, n0, seed, emptied)
    T = A.sum(axis=0)
    ang = 2 * np.pi * np.arange(n0) / n0
    c = np.round([np.angle((T.sum(axis=tuple(j for j in range(3) if j != ax)) * np.exp(1j * ang)).sum()) * n0 / (2 * np.pi)
                  for ax in range(3)]).astype(int)
    A = np.roll(A, tuple(int(n0 // 2 - v) for v in c), axis=(1, 2, 3))
    o = (side - n0) // 2
    u.A[:] = 0
    u.A[:, o:o + n0, o:o + n0, o:o + n0] = A
    u.G[:] = 0
    arrays, meta = etats.state(u, 'depart', name)
    med = np.zeros(u.A.shape[0]) if medium is None else np.asarray(medium, float)
    meta['espace'] = dict(origine=[0, 0, 0], sortie=[0.] * int(u.A.shape[0]), cote=int(side), bord=EDGE, zone=float(zone),
                          milieu=[float(v) for v in med], sauts=0, depart=None,
                          vient_de=came_from or dict(graine=int(seed), canaux=channels, canal_vide=list(emptied)))
    rules = list(range(len(u.P)))
    names = especes.names(u.P, u.parent, rules, getattr(u, 'origins', None))
    meta['boite'] = dict(nom=name, noms=[str(names[i][2]) for i in rules], substrat='espace ouvert', milieu='espace ouvert',
                         kelvin=293.15, sans=[], chaleur0=0., graine=int(s['seed']))
    dish = dict(nom=name, physique={k: v for k, v in U.to_json(s).items() if k not in ('P', 'Q', 'seed', 'terrain', 'murs', 'origines', 'echanges', 'crispr', 'boite')},
                P=np.asarray(u.P).copy(), Q=np.asarray(u.Q).copy(), A=A, G=np.zeros(A.shape[1:], np.int32),
                noms=meta['boite']['noms'], source=dict(**({'etude10': came_from['etude10']} if came_from and 'etude10' in came_from else {}), graine=int(seed), cases=int((A.sum(0) > corps.THR).sum()), matiere=float(A.sum())))
    return dish, (arrays, meta)
