"""The models of other researchers in the browser (Pyodide): the same files as the kit's modeles/ folder.
The page calls these functions; pictures come back as RGBA bytes. NumPy only."""
import ast
import json
import sys

import numpy as np

sys.path.insert(0, '/home/pyodide/m')
import compare as C  # noqa: E402

S = dict(mods={}, one=None, side=[])


def title_of(src, stem):
    doc = ast.get_docstring(ast.parse(src)) or stem
    first = doc.splitlines()[0]
    for cut in (' (', ',', ':'):
        first = first.split(cut)[0]
    return first.strip() or stem


def load(names_json):
    """Import each model file and return, for the page: its title, card, components and source."""
    import importlib
    out = []
    for stem in json.loads(names_json):
        src = open(f'/home/pyodide/m/{stem}.py', encoding='utf-8').read()
        mod = importlib.import_module(stem)
        cls = [v for v in vars(mod).values() if isinstance(v, type) and issubclass(v, C.Model) and v is not C.Model
               and getattr(v, '__module__', '') == stem][0]
        S['mods'][stem] = cls
        out.append(dict(stem=stem, title=title_of(src, stem), card=mod.CARD, components=dict(cls.COMPONENTS), code=src))
    return json.dumps(out, default=list)


HISTORY = 160                 # the rows a 1D picture keeps: the line over time, the latest at the bottom


class Run:
    def __init__(self, stem, size, seed, without=(), dim=2):
        self.stem, self.n, self.broke, self.dim = stem, 0, '', int(dim)
        cls = S['mods'][stem]
        spaces = tuple(getattr(__import__(stem), 'CARD', {}).get('spaces', (1, 2, 3)))
        if self.dim not in spaces:
            self.m, self.broke = None, f'this model runs in {", ".join(f"{d}D" for d in spaces)} only'
            self.total0, self.rows = 0.0, []
            return
        self.m = cls(C.first_world((size,) * self.dim, seed), without=tuple(without))
        self.total0 = self.total()
        self.rows = [np.asarray(self.m.field(), float).copy()] if self.dim == 1 else []

    def total(self):
        if self.m is None:
            return 0.0
        return float(self.m.everything()) if hasattr(self.m, 'everything') else float(self.m.field().sum())

    def advance(self, k):
        if self.broke:
            return
        for _ in range(k):
            self.m.step()
            self.n += 1
            if self.dim == 1:
                self.rows.append(np.asarray(self.m.field(), float).copy())
                del self.rows[:-HISTORY]
        if not np.isfinite(self.m.field()).all():
            self.broke = 'the numbers stop being finite: this version blows up'

    def facts(self):
        t = self.total()
        return dict(step=self.n, total=t, change=(t / self.total0 - 1) if self.total0 else 0.0, broke=self.broke)


def _lut():
    anchors = np.array([(13, 8, 40), (28, 58, 118), (24, 140, 138), (110, 205, 96), (250, 232, 90)], float)
    x = np.linspace(0, len(anchors) - 1, 256)
    i = np.minimum(x.astype(int), len(anchors) - 2)
    f = (x - i)[:, None]
    return (anchors[i] * (1 - f) + anchors[i + 1] * f).astype(np.uint8)


LUT = _lut()


def picture_of(r):
    """What is drawn: in 1D the line over time (one row per step, the latest at the bottom); in 2D the field; in 3D
    the three cuts through the middle side by side (across axis 0, 1, 2), as in the desktop window. NaN: a gap."""
    if r.m is None:
        return np.full((8, 8), np.nan)
    a = np.asarray(r.m.field(), float)
    if r.dim == 1:                                     # the full height from the start: empty rows above the first
        rows = np.array(r.rows)
        return np.vstack([np.zeros((HISTORY - len(rows), rows.shape[1])), rows]) if len(rows) < HISTORY else rows
    if r.dim == 2:
        return a
    n = a.shape
    cuts = [a[n[0] // 2], a[:, n[1] // 2], a[:, :, n[2] // 2]]
    h = max(c.shape[0] for c in cuts)
    gap = np.full((h, 1), np.nan)
    pad = [np.vstack([c, np.full((h - c.shape[0], c.shape[1]), np.nan)]) if c.shape[0] < h else c for c in cuts]
    return np.hstack([pad[0], gap, pad[1], gap, pad[2]])


def _rgba(r):
    a = picture_of(r)
    hole = ~np.isfinite(a)
    seen = a[~hole]
    top, lo = (float(np.percentile(seen, 99.5)), min(0.0, float(seen.min()))) if seen.size else (1.0, 0.0)
    v = np.clip((np.where(hole, lo, a) - lo) / (top - lo if top > lo else 1.0), 0, 1)
    rgb = LUT[(v * 255).astype(np.uint8)]
    out = np.empty(a.shape + (4,), np.uint8)
    out[..., :3], out[..., 3] = rgb, 255
    out[hole] = (255, 255, 255, 255)
    return a.shape[1], a.shape[0], out.tobytes()


def start(stem, size, seed, without_json='[]', dim=2):
    S['one'] = Run(stem, int(size), int(seed), json.loads(without_json), int(dim))
    return json.dumps(S['one'].facts())


def step(k):
    S['one'].advance(int(k))
    return json.dumps(S['one'].facts())


def render():
    return _rgba(S['one'])


def side_start(names_json, size, seed, dim=2):
    S['side'] = [Run(stem, int(size), int(seed), (), int(dim)) for stem in json.loads(names_json)]


def side_step(speeds_json):
    sp = json.loads(speeds_json)
    for r in S['side']:
        r.advance(int(sp.get(r.stem, 1)))
    return json.dumps([r.facts() for r in S['side']])


def side_render(i):
    return _rgba(S['side'][int(i)])
