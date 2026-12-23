"""Recorded runs (1.29): one file per run, everything a displayer needs, nothing to compute again.

The engine computes and records; the players show. A run file (.atelier) holds the matter of every kept step and what
each view measures in it, so one recording is seen in channels, one channel alone, energy, rotation, movement or
rule, turned and slowed, on any computer or phone.

    b'ATELIER1'  4 bytes: length of the header (little endian)  header: JSON, UTF-8  then the steps, one zlib stream

Header: format 'run/1', n (cells a side), couches (the layers, in order), steps, counts and gaps (cells kept, bytes of
their positions, per step), centre (per step, in cells, axes 0 up, 1, 2), voyage (per step: how far the body really
went on each axis, or null), regles (the colour of each rule), palette, fiche (name, address, kingdom, channels,
kernel, action, speed: what the player sorts by), origine (the entry: settings and seeds, to compute it again).
A step: the kept cells' positions (gap to the one before, 7 bits a byte), then one byte per cell for each layer:
    A matter (its share of the run's dense level) · R G B the shares of the channels · E energy, 128 is none
    W rotation · M movement · S the rule's number
The first four layers and the positions are the web player's own (joueur/data/*.bin): for_web() gives its files.

What is lost: matter is kept to 1/255 of the dense level (1/128 in a world full of matter, its haze under 1/40 left
out), the other layers to 32 levels, and cells under 1/255 are dropped. A recording is a picture
of a run, for the eyes; numbers come from the engine, with the seed in `origine`. Nothing here is declared alive."""
import json
import math
import zlib
from pathlib import Path

import numpy as np

MAGIC, FORMAT, SUFFIX = b'ATELIER1', 'run/1', '.atelier'
LAYERS = ('A', 'R', 'G', 'B', 'E', 'W', 'M', 'S')
VIEWS = ('canaux', 'rouge', 'vert', 'bleu', 'energie', 'rotation', 'mouvement', 'especes')
PALETTE = ((255, 78, 64), (64, 232, 124), (74, 128, 255))
MOST = 1 << 31                                                 # a file that says more than this unpacked is refused


def view_names():
    from .i18n import tr
    return {'canaux': tr('lab.runs.v_canaux', 'Les trois canaux'), 'rouge': tr('lab.runs.v_rouge', 'Canal 1 seul (rouge)'),
            'vert': tr('lab.runs.v_vert', 'Canal 2 seul (vert)'), 'bleu': tr('lab.runs.v_bleu', 'Canal 3 seul (bleu)'),
            'energie': tr('lab.runs.v_energie', 'Énergie : orange attire, bleu chasse'),
            'rotation': tr('lab.runs.v_rotation', 'Rotation du flot'), 'mouvement': tr('lab.runs.v_mouvement', 'Mouvement de la matière'),
            'especes': tr('lab.runs.v_especes', 'La règle portée')}


# ---------- the positions
def pack_gaps(idx):
    """Sorted cell numbers as gaps (minus one), 7 bits a byte, the high bit when more follows."""
    g = np.diff(idx, prepend=-1) - 1
    size = np.ones(len(g), np.int64)
    for k in (7, 14, 21, 28):
        size += g >= (1 << k)
    end = np.cumsum(size)
    out = np.zeros(int(end[-1]) if len(end) else 0, np.uint8)
    first = end - size
    for k in range(int(size.max()) if len(size) else 0):
        on = size > k
        out[first[on] + k] = (g[on] >> (7 * k) & 127) | np.where(size[on] > k + 1, 128, 0)
    return out.tobytes()


def unpack_gaps(raw):
    b = np.frombuffer(raw, np.uint8).astype(np.int64)
    if not len(b):
        return b
    last = b < 128
    first = np.concatenate([[0], np.flatnonzero(last)[:-1] + 1])
    k = np.arange(len(b)) - np.repeat(first, np.diff(np.append(first, len(b))))
    return np.cumsum(np.add.reduceat((b & 127) << (7 * k), first) + 1) - 1


# ---------- writing
class Recorder:
    """keep(u) at each step to keep, then save(path). Reads the universe, changes nothing in it."""

    def __init__(self, fiche=None, origine=None, layers=LAYERS, dense=False, rules=None):
        self.fixed = rules                                     # the colour of each rule, when chosen (a meeting: host, guest)
        self.dense = dense                                     # a world full of matter: its thin haze and last bit are left out
        self.fiche, self.origine, self.layers = dict(fiche or {}), origine, tuple(layers)
        self.n, self.steps, self.counts, self.gaps, self.centre, self.travel = None, [], [], [], [], []
        self.rules, self.level, self._z, self._parts, self.level0 = [], None, zlib.compressobj(7), [], []

    def keep(self, t, u, travel=None, centre=None):
        """u: a universe of the engine (A, G, and what its last step measured)."""
        A = np.asarray(u.A)
        T = A.sum(axis=0)
        n = T.shape[0]
        self.n = self.n or n
        if n != self.n:
            raise ValueError(f'a run keeps one size: {self.n}, then {n}')
        on = T > 1e-3
        level = max(float(np.percentile(T[on], 99)) if on.any() else 1., 1e-6)
        self.level = level if self.level is None else self.level + .15 * (level - self.level)    # no flicker of light
        a = np.clip(T / self.level, 0, 1)
        byte = np.rint(a * 255).astype(np.uint8).ravel()
        if self.dense:
            byte = np.where(byte < 6, 0, byte & 0xFE).astype(np.uint8)
        idx = np.flatnonzero(byte)
        out = {'A': byte[idx]}
        flat = A.reshape(A.shape[0], -1)[:, idx]
        top = np.maximum(flat[:3].max(axis=0), 1e-12) if len(idx) else 1.
        for k, c in enumerate('RGB'):
            out[c] = np.rint(flat[k] / top * 255).astype(np.uint8) if k < flat.shape[0] else np.zeros(len(idx), np.uint8)
        body = T.ravel()[idx] > .05
        none = np.zeros(len(idx), np.uint8)
        e = getattr(u, 'last_energy', None) if 'E' in self.layers and t else None
        if e is not None:
            e = np.asarray(e).ravel()[idx]
            s = max(float(np.percentile(np.abs(e[body]), 98)) if body.any() else 1., 1e-6)
            out['E'] = np.rint(np.clip(e / s, -1, 1) * 127 + 128).astype(np.uint8)
        else:
            out['E'] = none + 128
        v = getattr(u, 'last_flow', None) if 'W' in self.layers and t else None
        if v is not None:
            from .tourbillons import curl
            w = np.sqrt((curl(v) ** 2).sum(axis=-1)).ravel()[idx]
            out['W'] = np.rint(np.clip(w / max(float(np.percentile(w[body], 98)) if body.any() else 1., 1e-9), 0, 1) * 255).astype(np.uint8)
        else:
            out['W'] = none
        m = getattr(u, 'last_speed', None) if 'M' in self.layers and t else None
        from . import univers3d as U
        out['M'] = none if m is None else np.rint(np.clip(np.asarray(m).ravel()[idx] / U.MOVE, 0, 1) * 255).astype(np.uint8)
        G = np.asarray(u.G).ravel()[idx]
        out['S'] = np.minimum(G, 255).astype(np.uint8)
        if self.fixed is not None:
            self.rules = [list(map(int, c)) for c in self.fixed]
        elif len(self.rules) < min(len(u.P), 256):
            self.rules = [[int(x * 255) for x in c] for c in np.asarray(U.colours(u.P))[:256]]
        for c in 'RGBEWM':                                     # colour only: 32 levels, which the eye cannot tell, half the size
            out[c] = np.where(out[c] >= 252, 255, (out[c].astype(np.int16) + 4) & 0xF8).astype(np.uint8)
        g = pack_gaps(idx)
        self._parts.append(self._z.compress(g + b''.join(out[c].tobytes() for c in self.layers)))
        if centre is None:
            ang = 2 * np.pi * np.arange(n) / n
            centre = [float(np.angle((T.sum(axis=tuple(j for j in range(3) if j != i)) * np.exp(1j * ang)).sum()) * n / (2 * np.pi) % n)
                      for i in range(3)]
        self.steps.append(int(t))
        self.counts.append(len(idx))
        self.gaps.append(len(g))
        self.centre.append([round(float(x), 2) for x in centre])
        self.travel.append(None if travel is None else [round(float(x), 2) for x in travel])

    def header(self):
        from . import VERSION
        known = all(v is not None for v in self.travel) and bool(self.travel)
        return dict(format=FORMAT, kit=VERSION, n=int(self.n), couches=list(self.layers), steps=self.steps, counts=self.counts, gaps=self.gaps,
                    centre=self.centre, voyage=self.travel if known else None, regles=self.rules, palette=PALETTE,
                    fiche=self.fiche, origine=self.origine)

    def save(self, path):
        """Writes the file whole, then gives it its name: a run cut short never leaves half a file."""
        if not self.steps:
            raise ValueError('nothing was kept')
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        h = json.dumps(self.header(), ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        tmp = path.with_suffix('.tmp')
        with open(tmp, 'wb') as f:
            f.write(MAGIC + len(h).to_bytes(4, 'little') + h)
            for p in self._parts:
                f.write(p)
            f.write(self._z.flush())
        tmp.replace(path)
        return path


# ---------- reading
def read_header(path):
    """The header alone (a library of hundreds of runs opens at once)."""
    with open(path, 'rb') as f:
        if f.read(8) != MAGIC:
            raise ValueError(f'{Path(path).name}: not a run of the Atelier')
        size = int.from_bytes(f.read(4), 'little')
        if size > 1 << 26:
            raise ValueError(f'{Path(path).name}: header too long')
        h = json.loads(f.read(size).decode('utf-8'))
    if h.get('format') != FORMAT:
        raise ValueError(f"{Path(path).name}: format {h.get('format')}, this kit reads {FORMAT}")
    n, k = int(h['n']), len(h['steps'])
    if not 4 <= n <= 256 or not k or not all(len(h[c]) == k for c in ('counts', 'gaps', 'centre')) or not set('ARGB') <= set(h['couches']):
        raise ValueError(f'{Path(path).name}: damaged header')
    if not all(0 <= c <= n ** 3 for c in h['counts']):
        raise ValueError(f'{Path(path).name}: damaged header')
    h['_debut'] = 12 + size
    return h


class Run:
    """A run read back: volume(i, view) is step i coloured by a view, ready for the card (app/eclat.py)."""

    def __init__(self, path):
        self.path = Path(path)
        self.h = h = read_header(path)
        L = len(h['couches'])
        sizes = [g + L * c for g, c in zip(h['gaps'], h['counts'])]
        total = sum(sizes)
        if total > MOST:
            raise ValueError(f'{self.path.name}: too big')
        d = zlib.decompressobj()
        self.raw = d.decompress(self.path.read_bytes()[h['_debut']:], total + 1)
        if len(self.raw) != total:
            raise ValueError(f'{self.path.name}: cut short')
        self.at = np.concatenate([[0], np.cumsum(sizes)]).astype(int)
        self.n, self.steps, self.fiche = int(h['n']), h['steps'], h.get('fiche') or {}

    def __len__(self):
        return len(self.steps)

    def cells(self, i):
        """(positions, {layer: bytes}) of step i."""
        o, g, c = int(self.at[i]), self.h['gaps'][i], self.h['counts'][i]
        idx = unpack_gaps(self.raw[o:o + g])
        if len(idx) != c or (c and idx[-1] >= self.n ** 3):
            raise ValueError(f'{self.path.name}: step {self.steps[i]} is damaged')
        o += g
        return idx, {k: np.frombuffer(self.raw, np.uint8, c, o + j * c) for j, k in enumerate(self.h['couches'])}

    def volume(self, i, view='canaux'):
        """(n, n, n, 4) uint8, the colour multiplied by the opacity."""
        from . import univers3d as U
        idx, L = self.cells(i)
        a = L['A'].astype(np.float32)
        if view in ('rouge', 'vert', 'bleu'):
            k = ('rouge', 'vert', 'bleu').index(view)
            s = [L[c].astype(np.float32) for c in 'RGB']
            a = a * s[k] / np.maximum(s[0] + s[1] + s[2], 1.)
            col = np.broadcast_to(np.array(self.h['palette'][k], np.float32), (len(idx), 3))
        elif view == 'energie' and 'E' in L:
            col = U.lut(U.DIVERGING, (L['E'].astype(np.float32) - 1) / 254) * 255
        elif view == 'rotation' and 'W' in L:
            col = U.lut(U.SEQUENTIAL, (L['W'] / 255.) ** .7) * 255
        elif view == 'mouvement' and 'M' in L:
            col = U.lut(U.SEQUENTIAL, (L['M'] / 255.) ** .6) * 255
        elif view == 'especes' and 'S' in L and self.h.get('regles'):
            r = np.array(self.h['regles'], np.float32)
            col = r[np.minimum(L['S'], len(r) - 1)]
        else:
            col = np.stack([L[c] for c in 'RGB'], axis=-1).astype(np.float32)
            col = col @ np.array(self.h['palette'], np.float32) / 255.      # shares of the channels, at full brightness
            col *= 255. / np.maximum(col.max(axis=-1, keepdims=True), 1.)
        out = np.zeros((self.n ** 3, 4), np.uint8)
        out[idx, :3] = np.clip(col * a[:, None] / 255., 0, 255)
        out[idx, 3] = a
        return out.reshape(self.n, self.n, self.n, 4)

    def travel(self, i):
        v = self.h.get('voyage')
        return np.array(v[i]) if v else None

    def for_web(self):
        """(entry, bytes) for the web player as it is: an entry of its RUNS and its data/NAME.bin."""
        z, gaps = zlib.compressobj(9), []
        parts = []
        for i in range(len(self)):
            idx, L = self.cells(i)
            g = self.raw[int(self.at[i]):int(self.at[i]) + self.h['gaps'][i]]
            gaps.append(len(g))
            parts.append(z.compress(g + b''.join(L[c].tobytes() for c in 'ARGB')))
        data = b''.join(parts) + z.flush()
        f = self.fiche
        return dict(n=self.n, steps=self.steps, counts=self.h['counts'], gaps=gaps, bytes=len(data),
                    faits={k: v for k, v in dict(cote=self.n, vitesse_100=f.get('vitesse'), corps=f.get('corps')).items() if v is not None},
                    chemin=[[t, *c] for t, c in zip(self.steps, self.h['centre'])],
                    kind=f.get('genre') or 'glider', halo=0), data


# ---------- what the player sorts by
def kernel_of(settings):
    """The kernel that weighs most for the first rule: (number from 1, its reach in cells, 'court', 'moyen' or 'long')."""
    P = np.atleast_2d(np.asarray(settings['P'], float))[0]
    r, w = np.asarray(settings['r'], float), np.asarray(settings['w'], float)
    b = np.asarray(settings['b'], float)
    a = np.asarray(settings['a'], float)
    k = int(np.argmax(P))
    reach = float(settings['R']) * float(r[k]) * float((a[k] * b[k] * w[k]).sum() / max((b[k] * w[k]).sum(), 1e-9))
    return k + 1, round(reach, 2), 'court' if reach < 2.5 else 'moyen' if reach < 4.5 else 'long'


def kingdom_of(u):
    """The kingdom that holds most of the matter, from the roles written in the genes (lumiere.traits), when the world
    has light or fungi: 'plantes', 'champignons', 'mangeurs'; None in a world without kingdoms."""
    from . import lumiere
    s = u.settings
    if not (lumiere.on(s) or s.get('regnes') or s.get('echanges')):
        return None
    c, f = lumiere.traits(u.P, u.Q)
    T = np.asarray(u.A).sum(axis=0)
    mine = np.bincount(np.asarray(u.G).ravel(), weights=T.ravel(), minlength=len(c))[:len(c)]
    share = dict(plantes=float(mine[(c >= .5) & (c >= f)].sum()), champignons=float(mine[(f >= .5) & (f > c)].sum()))
    share['mangeurs'] = float(mine.sum()) - sum(share.values())
    return max(share, key=share.get)


def channels_of(u):
    """(channels that hold matter, the one that holds most: 'rouge', 'vert', 'bleu')."""
    m = np.asarray(u.A).reshape(len(u.A), -1).sum(axis=1)
    return int((m > .01 * m.sum()).sum()), ('rouge', 'vert', 'bleu')[min(int(m.argmax()), 2)]


def speed_of(steps, travel):
    """Cells per 100 steps over the second half of a run, or None."""
    if not travel or travel[0] is None or len(steps) < 4:
        return None
    k = len(steps) // 2
    d = math.dist(travel[-1], travel[k])
    return round(d / max(steps[-1] - steps[k], 1) * 100, 2)
