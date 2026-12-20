"""The models of other researchers, preloaded and ready to run beside the Atelier: Lenia, asymptotic Lenia, Flow-Lenia,
MaCE, Gray-Scott, and any model added to the kit's modeles/ folder with the writer kit (1.22.0).

THE VIEWS. At the top left, one toggle per dimension (1D, 2D, 3D), each with three states:
  on    the view is shown for every model: run natively when the model can, otherwise seen from a run in a higher
        dimension (the Atelier, which runs in 3D only), otherwise marked "not offered" (Gray-Scott in 3D)
  auto  the view is shown only where the model runs natively in that dimension: no shadows, no empty boxes
  off   the view is hidden
Their models run natively in 1D, 2D and 3D from the same first world (the same seed). The Atelier runs in 3D from its
own first world (same seed). A world is seen with fewer dimensions through cuts by the middle, each cell's density as it
is (or, chosen in the Parameters tab, through shadows, the depth added up, which flattens it); a 1D view is the line
over time (a space-time picture, newest at the bottom). SCALE: the Parameters tab sets the size, the scale (the ring's
radius) and the density of matter at the start, the same share of full cells in 1D, 2D and 3D.

ONE WINDOW OR SEVERAL. The checkbox at the bottom opens each model in its own window instead of the grid. Any model
also opens in a new window of its own ("New instance": the same original world, its own views), as many as wanted.
In such a window, "Extract a body to a dish" then a click on a body puts that body alone in a new world (a dish) of the
same model, to watch it grow in 2D or 3D; the Atelier opens in the live world instead, with its bench and dishes.

Each model is one file of modeles/: its card, one class, its components and its replication tests. A file is READ
before it is run (check_model.read): a file outside the writer kit's scope is listed but never imported. These are our
implementations of published equations, written without the authors' explicit permission, not their code, and not
reviewed by them, which the window says ("Why they are here").
"""
import inspect
import json
import sys
from pathlib import Path

import numpy as np
from PySide6.QtCore import QProcess, QProcessEnvironment, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QFont, QImage, QPixmap
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout,
                               QLabel, QLineEdit, QListWidget, QListWidgetItem, QPlainTextEdit, QPushButton, QScrollArea,
                               QSizePolicy, QSpinBox, QSplitter, QTabWidget, QTextBrowser, QVBoxLayout, QWidget)

from ..i18n import tr

ROOT = Path(__file__).resolve().parent.parent.parent
FOLDER = ROOT / 'modeles'
NOT_MODELS = {'compare.py', 'check_model.py', 'monde_partage.py'}
SPEED = {'gray_scott': 25}                     # steps a frame: Gray-Scott needs thousands of steps to draw its patterns
SIZES = {1: 256, 2: 64, 3: 24}                 # cells per side, by dimension (the Parameters tab changes them)
ROWS = 220                                     # how many lines a 1D picture keeps
STATES = ('off', 'on', 'auto')
DEFAULT = {1: 'auto', 2: 'on', 3: 'auto'}


def _tools():
    """The checker and the comparison tool, from modeles/ (they are part of the kit)."""
    if str(FOLDER) not in sys.path:
        sys.path.insert(0, str(FOLDER))
    import check_model as CM
    import compare as C
    return CM, C


def title_of(path):
    """The model's name: the first words of its file's first line ("Lenia (Chan 2019), ..." gives "Lenia")."""
    import ast
    try:
        doc = ast.get_docstring(ast.parse(path.read_text(encoding='utf-8'))) or path.stem
    except SyntaxError:
        return path.stem
    first = doc.splitlines()[0]
    for cut in (' (', ',', ':'):
        first = first.split(cut)[0]
    return first.strip() or path.stem


def default_opts(entries=()):
    """Every parameter of every model, in one place: the sizes, the scale (the ring's radius times this), the density of
    matter at the start, how a 3D world is seen in fewer dimensions (a cut, densities as they are, or a shadow, its
    depth added up), the ring and mu, sigma shared by all, and each model's own settings from its card."""
    _, C = _tools()
    opts = dict(sizes=dict(SIZES), scale=1.0, density=0.0, view='cut', ring=dict(C.RING), likes=dict(C.LIKES), settings={})
    for e in entries:
        if not e.atelier and e.card:
            opts['settings'][e.path.stem] = {k: v[0] for k, v in (e.card.get('settings') or {}).items()
                                             if isinstance(v, (tuple, list)) and isinstance(v[0], (int, float)) and not isinstance(v[0], bool)}
    return opts


def model_kw(entry, opts):
    """The keyword arguments a model is made with, from the parameters (nothing: its own defaults)."""
    if not opts:
        return {}
    ring = dict(opts['ring'])
    ring['radius'] = ring['radius'] * opts.get('scale', 1.0)
    return dict(ring=ring, likes=dict(opts['likes']), **opts['settings'].get(entry.path.stem, {}))


def start_world(shape, seed, opts=None):
    """The first world. By default the comparison tool's own (three blobs of matter, compare.first_world), so that every
    model here starts exactly as in the checker. With a density, blobs of the scaled ring's radius are added until that
    share of the cells holds matter, the same share in 1D, 2D and 3D: a 3D world is then as dense as a 2D one, cell for
    cell, instead of three blobs filling half a small cube."""
    _, C = _tools()
    scale, density = (opts or {}).get('scale', 1.0), (opts or {}).get('density', 0.0)
    if density <= 0 and scale == 1.0:
        return C.first_world(shape, seed)
    rng = np.random.default_rng(seed)
    radius = (opts or {}).get('ring', C.RING)['radius'] * scale
    grid = np.meshgrid(*[np.arange(n) for n in shape], indexing='ij')
    a = np.zeros(shape)
    for k in range(400):
        if (density <= 0 and k >= 3) or (density > 0 and (a > 0).mean() >= density):
            break
        centre = [rng.integers(0, n) for n in shape]
        d = [np.minimum(abs(g - c), n - abs(g - c)) for g, c, n in zip(grid, centre, shape)]
        a = np.maximum(a, (np.sqrt(sum(x.astype(float) ** 2 for x in d)) <= radius) * rng.random(shape))
    return a


def found():
    first = ('rouxel_lenia', 'lenia', 'asymptotic_lenia', 'flow_lenia', 'mace', 'gray_scott', 'metaordial')
    return sorted((p for p in FOLDER.glob('*.py') if p.name not in NOT_MODELS),
                  key=lambda p: (first.index(p.stem) if p.stem in first else len(first), p.stem))


# ============================================================================ the models
class Entry:
    """One file of modeles/: read first; imported only if the reading finds nothing outside the scope."""
    atelier = False

    def __init__(self, path):
        CM, _ = _tools()
        self.path, self.title, self.cls, self.module = path, title_of(path), None, None
        rep = CM.Report(quiet=True)
        self.card, name = CM.read(path, rep)
        self.reading = rep.lines
        self.refused = [f'{r} {text}' for r, state, text in rep.lines if state == 'FAIL']
        if not self.refused and name:
            try:
                self.module = CM.load(path)
                self.cls = getattr(self.module, name)
            except Exception as e:                      # the window says what broke, whatever it is
                self.refused = [f'{type(e).__name__}: {e}']

    def native(self):
        """The dimensions this model runs in."""
        return tuple((self.card or {}).get('spaces') or ())

    def components(self):
        return dict(getattr(self.cls, 'COMPONENTS', {}) or {}) if self.cls else {}

    def source(self):
        return self.path.read_text(encoding='utf-8')

    def make(self, seed, dim, size, start=None, without=(), opts=None):
        _, C = _tools()
        first = start_world((size,) * dim, seed, opts) if start is None else start
        return self.cls(first, without=tuple(without), **model_kw(self, opts))


class AtelierEntry:
    """Rouxel Lenia+, the Atelier primordial's own engine (primordial/univers3d.py, unchanged), as one more model to
    compare, in 3D only, through compare.atelier (the comparison tool's wrapper, the dev kit's "3D model interpreter"). It makes its
    own first world (genes, kingdoms, food, heat) from one of the nine kept worlds and the seed."""
    atelier, module, refused, reading = True, None, [], []

    def __init__(self):
        self.path = ROOT / 'primordial' / 'univers3d.py'
        self.title = tr('lab.modeles.atelier_titre2', 'Rouxel Lenia+ (le vôtre, 3D)')
        self.world, self.cls = 0, True
        self.card = dict(
            paper='Rouxel Lenia+, as published in: S. Rouxel, A three-dimensional Flow-Lenia laboratory with sealed '
                  'protocols, version 3 (2026), doi:10.5281/zenodo.24926102',
            link='https://doi.org/10.5281/zenodo.24926102',
            implements=['U_k = K_k * A[c0_k], each kernel over its source channel',
                        'G_k = 2 exp(-((U_k - m_k) / s_k)^2 / 2) - 1',
                        'U_c = sum over the kernels k going to channel c of P[rule, k] G_k: what pulls each channel, '
                        'by the rule of the cell',
                        'alpha = clip((total / theta)^2, 0, 1); move = clip(dt ((1 - alpha) grad U - alpha grad total), '
                        '-0.85, 0.85)',
                        'the matter laid on the 27 cells around where it lands; the rule of a cell chosen by score and '
                        'chance; mutations (the dev kit\'s MATHS.md, section 1)'],
            left_out=['in this window: the CRISPR, walls, light and the other options of the live world; the kept world '
                      'runs as it is (the live world has all of them)'],
            deviations=['its first world is its own (genes, kingdoms, food, heat), made from the kept world and the seed: '
                        'it shares the size and the seed with the other models, not their first world',
                        'it runs in 3D only: in 1D and 2D it is seen through cuts of its 3D world (or its shadows)',
                        'the picture is the matter of every channel added up'],
            start='the kept world chosen, at the seed of the window',
            settings=dict(), spaces=(3,), written_by='Rouxel Lenia+, the engine of the Atelier primordial, used as it is')

    def native(self):
        return (3,)

    def components(self):
        return {}

    def worlds(self):
        from .vivant import presets
        return [name for name, _ in presets()]

    def settings(self, seed):
        from .vivant import presets
        name, s = presets()[self.world]
        return name, dict(s, seed=seed, crispr=None)

    def source(self):
        _, C = _tools()
        return ('# The wrapper that runs the Atelier\'s engine beside the other models (modeles/compare.py).\n'
                '# The engine itself is primordial/univers3d.py, unchanged; python verifier.py checks it.\n\n'
                + inspect.getsource(C.atelier))

    def make(self, seed, dim=3, size=24, start=None, without=(), opts=None):
        _, C = _tools()
        return C.atelier(ROOT, seed, 'S', self.world)(np.zeros((size,) * 3))


# ============================================================================ pictures
def colours():
    """A dark-to-light ramp (deep blue, teal, green, yellow), 256 steps."""
    anchors = np.array([(13, 8, 40), (28, 58, 118), (24, 140, 138), (110, 205, 96), (250, 232, 90)], float)
    x = np.linspace(0, len(anchors) - 1, 256)
    i = np.minimum(x.astype(int), len(anchors) - 2)
    f = (x - i)[:, None]
    return (anchors[i] * (1 - f) + anchors[i + 1] * f).astype(np.uint8)


LUT = colours()


def shadow(field, dim):
    """A projection: the world with its first axes added up, down to `dim` axes (a shadow, not a run in fewer dimensions)."""
    a = np.asarray(field, float)
    while a.ndim > dim:
        a = a.sum(0)
    return a


def seen(field, axis, mode):
    """A world seen with one axis less. "cut": the slice through the middle, each cell's density as it is (as the live
    world's cuts). "shadow": every cell along the axis added up, which flattens the world and makes it look denser."""
    a = np.moveaxis(np.asarray(field, float), axis, 0)
    return a[a.shape[0] // 2] if mode == 'cut' else a.sum(0)


def lower(field, dim, mode):
    """The world down to `dim` axes, by cuts through the middle or by shadows."""
    a = np.asarray(field, float)
    while a.ndim > dim:
        a = seen(a, 0, mode)
    return a


def _pixmap(a, w, h, keep_ratio):
    a = np.asarray(a, float)
    if a.ndim == 1:
        a = a[None, :]
    gaps = np.isnan(a)                                              # the lines between the three shadows of a 3D world
    a = np.nan_to_num(a, nan=0.0, posinf=0.0, neginf=0.0)
    top = float(np.percentile(a[~gaps], 99.5)) if (~gaps).any() else 1.0
    lo = min(0.0, float(a.min())) if a.size else 0.0
    v = np.clip((a - lo) / (top - lo if top > lo else 1.0), 0, 1)
    rgb = LUT[(v * 255).astype(np.uint8)]
    rgb[gaps] = (246, 244, 238)
    rgb = np.ascontiguousarray(rgb)
    img = QImage(rgb.data, rgb.shape[1], rgb.shape[0], rgb.shape[1] * 3, QImage.Format.Format_RGB888).copy()
    mode = Qt.AspectRatioMode.KeepAspectRatio if keep_ratio else Qt.AspectRatioMode.IgnoreAspectRatio
    return QPixmap.fromImage(img).scaled(w, h, mode, Qt.TransformationMode.FastTransformation)


class Run:
    """One model running natively in one dimension, from the shared first world, from a dish, or (the Atelier) its own."""
    def __init__(self, entry, seed, dim, size, start=None, without=(), opts=None):
        self.entry, self.dim, self.seed, self.step_n, self.broke, self.rows = entry, dim, seed, 0, '', []
        self.opts = opts or {}
        self.model = entry.make(seed, dim, size, start, without, opts)
        self.dim = 3 if entry.atelier else (start.ndim if start is not None else dim)
        self.total0 = self.total()
        self.keep()

    def field(self):
        return self.model.field()

    def total(self):
        m = self.model
        return float(m.everything()) if hasattr(m, 'everything') else float(m.field().sum())

    def keep(self):
        self.rows = (self.rows + [lower(self.field(), 1, self.opts.get('view', 'cut'))])[-ROWS:]

    def advance(self, k):
        if self.broke:
            return
        try:
            for _ in range(k):
                self.model.step()
                self.step_n += 1
            if not np.isfinite(self.field()).all():
                self.broke = tr('lab.modeles.explose', 'les nombres ne sont plus finis : cette version explose')
            self.keep()
        except Exception as e:
            self.broke = f'{type(e).__name__}: {e}'

    def pixmap(self, view, w, h, mode='cut'):
        if view == 1:
            return _pixmap(np.array(self.rows), w, h, False)
        f = np.asarray(self.field(), float)
        if view == 3 and self.dim == 3:                             # three views, along each axis (as the live world's cuts)
            views = [seen(f, 0, mode), seen(f, 1, mode), seen(f, 2, mode)]
            gap = np.full((views[0].shape[0], 1), np.nan)
            return _pixmap(np.hstack([views[0], gap, views[1], gap, views[2]]), w, h, True)
        return _pixmap(lower(f, 2, mode), w, h, True)

    def faithful(self):
        """Can a body of this world be put in a dish as it is? Yes when the field is the model's whole state."""
        a = getattr(self.model, 'a', None)
        return (not self.entry.atelier) and a is not None and np.shares_memory(a, self.field())


def plan(entry, states):
    """Which views a model gets: [(view dim, native run dim or None, how)] for the toggles' states."""
    native = entry.native() if entry.cls is not None else ()
    out = []
    for d in (1, 2, 3):
        st = states.get(d, 'off')
        if st == 'off':
            continue
        if d in native:
            out.append((d, d, 'native'))
        elif st == 'on':
            higher = [n for n in native if n > d]
            out.append((d, max(higher), 'shadow') if higher else (d, None, 'absent'))
    return out


def how(view, run_dim, kind, mode='cut'):
    cut = mode == 'cut'
    if kind == 'absent':
        return tr('lab.modeles.pas_dans_cette_dimension', 'Pas proposé en {d}D (voir sa fiche).').format(d=view)
    if kind == 'shadow':
        return (tr('lab.modeles.coupe_de', 'coupe {d}D de son monde {n}D, par le milieu').format(d=view, n=run_dim) if cut
                else tr('lab.modeles.ombre_de', 'ombre {d}D de son monde {n}D').format(d=view, n=run_dim))
    if view == 3:
        return (tr('lab.modeles.trois_coupes', 'en 3D : trois coupes par le milieu') if cut
                else tr('lab.modeles.trois_ombres', 'en 3D : ses trois ombres (dessus, face, côté)'))
    if view == 1:
        return tr('lab.modeles.ligne_dans_le_temps', 'en 1D, la ligne au fil du temps')
    return tr('lab.modeles.en_2d', 'en 2D')


def body_at(field, at):
    """The body under a click: `at` holds a coordinate for each of the field's last axes seen (2D shadow or 1D line).
    The world wraps around, so it is first rolled to bring the click to the centre. Returns the body alone, cropped
    with a margin, or None. A cell belongs to a body when it holds at least twice the world's average (compare.bodies)."""
    from ..ndimage_lite import HAS_SCIPY, ndimage       # scipy.ndimage, or NumPy alone (1.25.12)
    a = np.asarray(field, float)
    shift = [0] * a.ndim
    seen = list(range(a.ndim - len(at), a.ndim))
    for ax, c in zip(seen, at):
        shift[ax] = a.shape[ax] // 2 - int(c)
    a = np.roll(a, shift, axis=tuple(range(a.ndim)))
    solid = a > 2 * a.mean()
    lab, n = ndimage.label(solid)
    if not n:
        return None
    centre = tuple(a.shape[ax] // 2 for ax in seen)
    if len(seen) == a.ndim:
        k = lab[centre]
        if not k:                                              # the nearest body to the click
            if HAS_SCIPY:
                d = ndimage.distance_transform_edt(lab == 0, return_indices=True)[1]
                k = lab[tuple(idx[centre] for idx in d)]
            else:
                cells = np.argwhere(lab > 0)
                k = lab[tuple(cells[int(np.argmin(((cells - np.array(centre)) ** 2).sum(1)))])]
    else:                                                      # a click on a shadow: the heaviest body along the depth
        column = lab[(slice(None),) * (a.ndim - len(seen)) + centre]
        ks = [x for x in np.unique(column) if x]
        if not ks:
            return None
        k = max(ks, key=lambda x: a[lab == x].sum())
    mask = ndimage.binary_dilation(lab == k, iterations=3, mask=a > 0)      # the body and the thin matter that holds it
    idx = np.argwhere(mask)
    lo, hi = idx.min(0), idx.max(0) + 1
    margin = 12
    side = int(max(24, (hi - lo).max() + 2 * margin))
    out = np.zeros((side,) * a.ndim)
    body = (a * mask)[tuple(slice(l, h) for l, h in zip(lo, hi))]
    at0 = tuple((side - s) // 2 for s in body.shape)
    out[tuple(slice(p, p + s) for p, s in zip(at0, body.shape))] = body
    return out


def point_of(f, view, fx, fy, mode):
    """The cell of a 3D world under a click on one of its views: the clicked cut (or, for a shadow, the cell holding the
    most matter along the depth)."""
    n = f.shape
    if view == 1:
        return [n[0] // 2, n[1] // 2, int(fx * (n[2] - 1))]
    k = min(2, int(fx * 3)) if view == 3 else 0
    lx = fx * 3 - k if view == 3 else fx
    rest = [a for a in range(3) if a != k]
    y, x = int(fy * (n[rest[0]] - 1)), int(lx * (n[rest[1]] - 1))
    p = [0, 0, 0]
    p[rest[0]], p[rest[1]] = y, x
    if mode == 'cut':
        p[k] = n[k] // 2
    else:
        line = np.moveaxis(f, k, -1)[tuple(p[a] for a in rest)]
        p[k] = int(np.argmax(line))
    return p


# ============================================================================ Petri dishes
_BENCH = []


def real_bench():
    """The Atelier's own Petri bench (paillasse.py), as in the live world: 3D dishes of Rouxel Lenia+."""
    from .paillasse import Paillasse
    from .vivant import default_folder
    if not _BENCH:
        worlds = default_folder()
        _BENCH.append(Paillasse(worlds.parent / 'boites', worlds.parent / 'banque', live=None, worlds=worlds))
    b = _BENCH[0]
    b.show()
    b.raise_()
    return b


def bench_here():
    """1.25.11: with the main window open, its own bench (the Petri tab), not a second one in a window of its own."""
    from .onglets import host
    h = host()
    if h is not None:
        b = h.bench()
        h.show_tool('paillasse')
        return b
    return real_bench()


def bench_body(run, point):
    """The body of Rouxel Lenia+ at a point, on the real bench. Returns a message."""
    from .. import boite
    try:
        dish = boite.cut_out(run.model.u, point)
    except Exception as e:
        return f'{type(e).__name__}: {e}'
    if dish is None:
        return tr('lab.modeles.pas_de_corps', 'Pas de corps à cet endroit.')
    try:
        boite.side_for(dish)
    except ValueError as e:
        return str(e)
    panel = bench_here().add(dish, 'nu', 'sans')
    return (tr('lab.modeles.mis_en_boite', '{name} mis en boîte sur la paillasse ({cells} cases, {rules} règles).').format(
        name=dish['nom'], cells=dish['source']['cases'], rules=len(dish['P'])) if panel
        else tr('lab.vivant.la_paillasse_est_pleine', 'La paillasse est pleine.'))


class Dish:
    """One dish of the dish bench: one of Chan's creatures, or a body taken from one of their models' worlds, alone."""
    FEED = 0.5                    # matter added to each cell of the ball when fed, as in the game (jeu.FEED)

    def __init__(self, title, model=None, world=None, dim=2):
        self.title, self.model, self.world, self.dim, self.n, self.broke = title, model, world, dim, 0, ''
        self.total0 = self.total() or 1.0
        self.fed = self.destroyed = 0

    def touch(self, point, radius, feed=True):
        """The game's two gestures on a dish (row 8): feed adds FEED to every cell of a ball around point, destroy
        empties it. The world wraps as the dish does. Returns how much matter it added (+) or took (-)."""
        a = self.world.A if self.world is not None else self.model.a
        shape = a.shape
        axes = [np.minimum(np.abs(np.arange(n) - int(c) % n), n - np.abs(np.arange(n) - int(c) % n)) for n, c in zip(shape, point)]
        ball = sum(g.astype(float) ** 2 for g in np.meshgrid(*axes, indexing='ij')) <= radius * radius
        before = float(a[ball].sum())
        if feed:
            a[ball] += self.FEED
            self.fed += 1
        else:
            a[ball] = 0.
            self.destroyed += 1
        return float(a[ball].sum()) - before

    def field(self):
        return self.world.A if self.world is not None else self.model.field()

    def total(self):
        if self.world is not None:
            return float(self.world.A.sum())
        m = self.model
        return float(m.everything()) if hasattr(m, 'everything') else float(m.field().sum())

    def step(self):
        if self.broke:
            return
        try:
            (self.world or self.model).step()
            self.n += 1
            if not np.isfinite(self.field()).all():
                self.broke = tr('lab.modeles.explose', 'les nombres ne sont plus finis : cette version explose')
        except Exception as e:
            self.broke = f'{type(e).__name__}: {e}'


def chan_dish(creature, entry=None, opts=None, side=None):
    """Chan's creature in a dish: in his Lenia as published (primordial/lenia.py, from his own files), or in one of the
    models of this folder, its cells as the start and his settings where the model has them (R, mu, sigma, dt = 1/T)."""
    from .. import lenia as L
    cells = creature.cells
    auto = max(64 if cells.ndim == 2 else 32, 3 * max(cells.shape) if cells.ndim == 2 else 2 * max(cells.shape))
    side = max(auto, int(side or 0))                         # a chosen size, never smaller than the creature needs
    shape = (side,) * cells.ndim
    if entry is None:
        return Dish(creature.label + ' · ' + tr('lab.modeles.lenia_de_chan', 'Lenia de Chan, tel que publié'),
                    world=L.World(creature, shape), dim=cells.ndim)
    start = np.zeros(shape)
    at = [(s - c) // 2 for s, c in zip(shape, cells.shape)]
    start[tuple(slice(a, a + c) for a, c in zip(at, cells.shape))] = cells
    o = dict(opts or default_opts([entry]))
    o = dict(o, scale=1.0, ring=dict(o['ring'], radius=float(creature.R)), likes=dict(mu=creature.m, sigma=creature.s),
             settings={entry.path.stem: dict((o.get('settings') or {}).get(entry.path.stem, {}))})
    own = o['settings'][entry.path.stem]
    for key in ('dt', 'dt_lenia', 'dt_asymptotic'):
        if key in own:
            own[key] = 1 / creature.T
    return Dish(creature.label + ' · ' + entry.title, model=entry.make(1, cells.ndim, side, start, (), o), dim=cells.ndim)


class DishTile(QWidget):
    removed = Signal(object)

    def __init__(self, dish, opts):
        super().__init__()
        self.dish, self.opts = dish, opts
        lay = QVBoxLayout(self)
        lay.setContentsMargins(3, 3, 3, 3)
        top = QHBoxLayout()
        self.label = QLabel(wordWrap=True)
        top.addWidget(self.label, 1)
        x = QPushButton('×')
        x.setFixedWidth(26)
        x.setToolTip(tr('lab.modeles.retirer_boite', 'Retirer cette boîte'))
        x.clicked.connect(lambda: self.removed.emit(self))
        top.addWidget(x)
        lay.addLayout(top)
        self.view = ClickView(alignment=Qt.AlignmentFlag.AlignCenter)
        self.view.setMinimumSize(220, 200)
        self.view.setStyleSheet('background:#0d0820;color:#cfd3e0;')
        self.view.setToolTip(tr('lab.modeles.boite_jouer', 'Clic : nourrir · clic droit : détruire (une boule autour du point)'))
        self.view.pressed.connect(self.play_at)
        lay.addWidget(self.view, 1)
        self.setStyleSheet('DishTile{border:1px solid #33364a;border-radius:8px;}')

    def point_at(self, fx, fy):
        """The cell under a click: in 2D the picture is the dish; in 3D, the three cuts through the middle side by side."""
        shape = np.asarray(self.dish.field()).shape
        if len(shape) == 2:
            return (min(int(fy * shape[0]), shape[0] - 1), min(int(fx * shape[1]), shape[1] - 1))
        n = shape[0]
        col, row = int(fx * (3 * n + 2)), min(int(fy * n), n - 1)
        panel, inside = col // (n + 1), col % (n + 1)
        if panel > 2 or inside >= n:
            return None                                          # on a line between two cuts
        return ((n // 2, row, inside), (row, n // 2, inside), (row, inside, n // 2))[panel]

    def play_at(self, fx, fy, right):
        point = self.point_at(fx, fy)
        if point is None or self.dish.broke:
            return
        self.dish.touch(point, int(self.opts.get('brush', 4)), feed=not right)
        self.draw()

    def draw(self):
        d = self.dish
        f = np.asarray(d.field(), float)
        if not d.broke:
            if f.ndim == 3:
                mode = self.opts.get('view', 'cut')
                views = [seen(f, 0, mode), seen(f, 1, mode), seen(f, 2, mode)]
                gap = np.full((views[0].shape[0], 1), np.nan)
                pm = _pixmap(np.hstack([views[0], gap, views[1], gap, views[2]]), self.view.width() - 4, self.view.height() - 4, True)
            else:
                pm = _pixmap(f, self.view.width() - 4, self.view.height() - 4, True)
            self.view.setPixmap(pm)
        share = d.total() / d.total0 if d.total0 else 0.0
        played = (' · ' + tr('lab.modeles.boite_gestes', 'nourrie {f} fois, détruite {k} fois').format(f=d.fed, k=d.destroyed)
                  if d.fed or d.destroyed else '')
        self.label.setText(f'<b>{esc(d.title)}</b><br>' + tr('lab.modeles.boite_etat', '{d}D · pas {n} · matière {v:.0f} % du départ').format(
            d=d.dim, n=d.n, v=100 * share) + played + (f" · <span style='color:#c0392b'>{esc(d.broke)}</span>" if d.broke else ''))


class DishBench(QWidget):
    """Petri dishes for their models, in 2D and 3D: Chan's creatures from his own files, or a body taken from a world."""
    MOST = 12

    def __init__(self, entries, opts):
        super().__init__()
        self.setWindowFlag(Qt.WindowType.Window, True)
        self.setWindowTitle(tr('lab.modeles.boites_titre', 'Boîtes de Petri de leurs modèles · Atelier primordial'))
        self.resize(1380, 860)
        self.entries, self.opts, self.tiles, self.playing = [e for e in entries if not e.atelier and e.cls is not None], opts, [], True
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        left.addWidget(QLabel(tr('lab.modeles.boites_chapeau',
                                 '<b>Une créature, seule dans sa boîte.</b> Les créatures de Bert Chan viennent de ses propres '
                                 'fichiers (licence MIT), 548 en 2D et 36 en 3D. Faites-les pousser dans son Lenia tel que publié, '
                                 'ou dans un autre modèle, avec ses réglages à elle. Un corps pris dans un monde (« Extraire un corps '
                                 'dans une boîte ») arrive ici aussi. Votre moteur a sa propre paillasse.'), wordWrap=True))
        row = QHBoxLayout()
        self.dim = QComboBox()
        self.dim.addItem('2D', 2)
        self.dim.addItem('3D', 3)
        self.dim.activated.connect(lambda _=0: self.fill())
        self.find = QLineEdit(placeholderText=tr('lab.modeles.chercher_creature', 'Chercher : Orbium, O2u…'))
        self.find.textChanged.connect(lambda _='': self.fill())
        row.addWidget(self.dim)
        row.addWidget(self.find, 1)
        left.addLayout(row)
        self.list = QListWidget()
        self.list.currentRowChanged.connect(self.show_info)
        left.addWidget(self.list, 1)
        self.info = QLabel(wordWrap=True)
        left.addWidget(self.info)
        mrow = QHBoxLayout()
        mrow.addWidget(QLabel(tr('lab.modeles.modele_boite', 'Dans')))
        self.model = QComboBox()
        self.model.addItem(tr('lab.modeles.lenia_de_chan', 'Lenia de Chan, tel que publié'), None)
        for e in self.entries:
            self.model.addItem(e.title, e.path.stem)
        mrow.addWidget(self.model, 1)
        left.addLayout(mrow)
        srow = QHBoxLayout()
        srow.addWidget(QLabel(tr('lab.modeles.taille_boite', 'Taille de la boîte')))
        self.side = QComboBox()
        self.side.addItem(tr('lab.paillasse.taille_auto', 'automatique (juste ce qu’il faut au corps)'), None)
        for n in (64, 96, 128, 192, 256):
            self.side.addItem(f'2D {n} × {n} · 3D {max(32, n // 2)}³', n)
        self.side.setToolTip(tr('lab.modeles.taille_boite_aide', 'Jamais plus petite que ce que le corps demande ; plus grande, elle lui '
                                                                'laisse de la place (le chemin vers les bocaux).'))
        srow.addWidget(self.side, 1)
        left.addLayout(srow)
        add = QPushButton(tr('lab.modeles.mettre_en_boite', 'Mettre dans une boîte'))
        add.clicked.connect(self.add_creature)
        left.addWidget(add)
        every = QPushButton(tr('lab.modeles.une_boite_par_modele', 'Peupler : la même créature, une boîte par modèle'))
        every.setToolTip(tr('lab.modeles.une_boite_par_modele_aide', 'La créature choisie dans le Lenia de Chan tel que publié, et dans '
                                                                    'chaque modèle qui tourne dans sa dimension, côte à côte, du même départ.'))
        every.clicked.connect(self.populate)
        left.addWidget(every)
        self.every_b = every
        self.note = QLabel(wordWrap=True)
        left.addWidget(self.note)
        lw = QWidget()
        lw.setLayout(left)
        lw.setMaximumWidth(380)
        lay.addWidget(lw)
        right = QVBoxLayout()
        bar = QHBoxLayout()
        self.play = QPushButton(tr('lab.modeles.pause', 'Pause'))
        self.play.clicked.connect(self.toggle)
        bar.addWidget(self.play)
        bar.addWidget(QLabel(tr('lab.modeles.boite_jouer', 'Clic : nourrir · clic droit : détruire (une boule autour du point)')))
        bar.addWidget(QLabel(tr('lab.modeles.boule', 'Rayon de la boule')))
        self.brush = QSpinBox(minimum=1, maximum=16, value=int(self.opts.get('brush', 4)))
        self.brush.valueChanged.connect(lambda v: self.opts.__setitem__('brush', int(v)))
        bar.addWidget(self.brush)
        bar.addStretch(1)
        right.addLayout(bar)
        self.grid = QGridLayout()
        right.addLayout(self.grid, 1)
        lay.addLayout(right, 1)
        self.creatures = []
        self.fill()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(40)

    def fill(self):
        from .. import lenia as L
        want = self.find.text().strip().lower()
        self.creatures = [c for c in L.catalogue(self.dim.currentData()) if not want or want in c.label.lower()]
        self.list.clear()
        for c in self.creatures:
            self.list.addItem(c.label)
        if self.creatures:
            self.list.setCurrentRow(0)

    def show_info(self, k):
        if 0 <= k < len(self.creatures):
            c = self.creatures[k]
            self.info.setText(f'<b>{esc(c.label)}</b><br>R {c.R} · T {c.T} · mu {c.m:g} · sigma {c.s:g} · b {", ".join(f"{x:g}" for x in c.b)}'
                              f' · {"×".join(map(str, c.cells.shape))}')

    def add_creature(self):
        k = self.list.currentRow()
        if not (0 <= k < len(self.creatures)):
            return
        stem = self.model.currentData()
        entry = next((e for e in self.entries if e.path.stem == stem), None)
        if entry is not None and self.creatures[k].dim not in entry.native():
            self.note.setText(tr('lab.modeles.pas_dans_cette_dimension', 'Pas proposé en {d}D (voir sa fiche).').format(d=self.creatures[k].dim))
            return
        n = self.side.currentData()
        side = None if n is None else (n if self.creatures[k].dim == 2 else max(32, n // 2))
        self.add(chan_dish(self.creatures[k], entry, self.opts, side))

    def populate(self):
        """The chosen creature in Chan's Lenia as published and in every model that runs in its dimension: one dish
        each, side by side, from the same start (1.22.0). The dishes already on the bench are replaced."""
        k = self.list.currentRow()
        if not (0 <= k < len(self.creatures)):
            return
        c = self.creatures[k]
        for tile in list(self.tiles):
            self.remove(tile)
        n = self.side.currentData()
        side = None if n is None else (n if c.dim == 2 else max(32, n // 2))
        models = [None] + [e for e in self.entries if c.dim in e.native()]
        for entry in models[:self.MOST]:
            try:
                self.add(chan_dish(c, entry, self.opts, side))
            except Exception as err:                       # a model that cannot take this creature: said, the others go on
                self.note.setText(f'{entry.title if entry else "Lenia"} : {err}')
        self.note.setText(tr('lab.modeles.peuple', '{name} dans {n} modèles, côte à côte.').format(name=c.label, n=len(self.tiles)))

    def add_body(self, entry, body, title, without=()):
        n = self.side.currentData()
        want = None if n is None else (n if body.ndim == 2 else max(32, n // 2))
        if want and want > body.shape[0]:                     # a larger dish: the body in the middle of more room
            room = np.zeros((want,) * body.ndim)
            at = [(want - s) // 2 for s in body.shape]
            room[tuple(slice(a, a + s) for a, s in zip(at, body.shape))] = body
            body = room
        self.add(Dish(title, model=entry.make(1, body.ndim, body.shape[0], body, without, self.opts), dim=body.ndim))

    def add(self, dish):
        if len(self.tiles) >= self.MOST:
            self.note.setText(tr('lab.modeles.boites_pleines', 'Toutes les places sont prises ({n}) : retirez une boîte.').format(n=self.MOST))
            return None
        t = DishTile(dish, self.opts)
        t.removed.connect(self.remove)
        self.tiles.append(t)
        self.place()
        from .onglets import show as on_desk
        on_desk(self, self.windowTitle() or tr('lab.modeles.boites_titre', 'Boîtes de Petri de leurs modèles · Atelier primordial'))
        return t

    def remove(self, t):
        self.tiles.remove(t)
        t.hide()
        t.setParent(None)
        t.deleteLater()
        self.place()

    def place(self):
        for t in self.tiles:
            self.grid.removeWidget(t)
        for k, t in enumerate(self.tiles):
            self.grid.addWidget(t, k // 3, k % 3)

    def toggle(self):
        self.playing = not self.playing
        self.play.setText(tr('lab.modeles.pause', 'Pause') if self.playing else tr('lab.modeles.reprendre', 'Reprendre'))

    def tick(self):
        if not self.playing:
            return
        for t in self.tiles:
            t.dish.step()
            t.draw()


_DISHES = []


def dish_bench(entries=(), opts=None):
    if not _DISHES:
        _DISHES.append(DishBench(entries, opts if opts is not None else default_opts(entries)))
    b = _DISHES[0]
    from .onglets import show as on_desk
    return on_desk(b, b.windowTitle() or tr('lab.modeles.boites_titre', 'Boîtes de Petri de leurs modèles · Atelier primordial'))


def send_to_dish(entry, run, payload, seed, opts, without=(), entries=()):
    """Where a clicked body goes: Rouxel Lenia+ to the real bench, their models to the dish bench. Returns a message."""
    if entry.atelier:
        return bench_body(run, payload[1])
    if payload is None:
        return tr('lab.modeles.pas_de_corps', 'Pas de corps à cet endroit.')
    if not run.faithful():
        return tr('lab.modeles.boite_impossible', 'Ce modèle garde plus que ce qu’on voit (Gray-Scott : U et V) : '
                                                  'une boîte ne le reprendrait pas tel quel.')
    title = tr('lab.modeles.boite_titre', 'Boîte : un corps de {name}, graine {seed}, pas {n}').format(name=entry.title, seed=seed, n=run.step_n)
    dish_bench(entries or [entry], opts).add_body(entry, payload, title, without)
    return tr('lab.modeles.dans_les_boites', 'Le corps est dans les boîtes de Petri.')


# ============================================================================ the settings, while the world runs
def labels():
    """Each setting's name and what it does, as in the live world's settings window."""
    return {
        'dt': (tr('lab.modeles.s_dt', 'Pas de temps'), tr('lab.modeles.s_dt_aide', 'De combien le monde avance à chaque pas. Petit : plus lent et plus fin.')),
        'dt_lenia': (tr('lab.modeles.s_dt_lenia', 'Pas de temps de Lenia'), tr('lab.modeles.s_dt_aide', 'De combien le monde avance à chaque pas. Petit : plus lent et plus fin.')),
        'dt_asymptotic': (tr('lab.modeles.s_dt_asym', 'Pas de temps de Lenia asymptotique'), tr('lab.modeles.s_dt_asym_aide', 'La part du chemin vers la cible faite à chaque pas.')),
        'dt_rouxel': (tr('lab.modeles.s_dt_rouxel', 'Pas de temps de Rouxel Lenia+'), tr('lab.modeles.s_dt_rouxel_aide', 'Jusqu’où la matière glisse à chaque pas, le long de la pente lissée du moteur.')),
        'theta': (tr('lab.modeles.s_theta', 'Seuil de foule θ (Rouxel Lenia+)'), tr('lab.modeles.s_theta_aide', 'Au-dessus de cette quantité, la matière fuit la foule ; chaque monde du moteur a le sien.')),
        'dt_flow': (tr('lab.modeles.s_dt_flow', 'Pas de temps de Flow-Lenia'), tr('lab.modeles.s_dt_flow_aide', 'Jusqu’où la matière glisse à chaque pas.')),
        'crowd': (tr('lab.modeles.s_crowd', 'Seuil de foule θ_A'), tr('lab.modeles.s_crowd_aide', 'Au-dessus de cette quantité, la matière fuit la foule au lieu de suivre l’affinité.')),
        'spread': (tr('lab.modeles.s_spread', 'Demi-largeur du dépôt s'), tr('lab.modeles.s_spread_aide', 'Sur quelle largeur la matière qui arrive est posée.')),
        'beta': (tr('lab.modeles.s_beta', 'Température inverse β'), tr('lab.modeles.s_beta_aide', '0 : la matière s’étale seulement. Grand : elle va toute vers la meilleure voisine.')),
        'du': (tr('lab.modeles.s_du', 'Diffusion de U'), tr('lab.modeles.s_du_aide', 'La vitesse à laquelle U s’étale.')),
        'dv': (tr('lab.modeles.s_dv', 'Diffusion de V'), tr('lab.modeles.s_dv_aide', 'La vitesse à laquelle V s’étale.')),
        'length': (tr('lab.modeles.s_length', 'Taille du système'), tr('lab.modeles.s_length_aide', 'La longueur du côté, dans les unités de l’article.')),
        'mesh': (tr('lab.modeles.s_mesh', 'Points de grille de l’article'), tr('lab.modeles.s_mesh_aide', 'Avec la taille, donne la longueur d’une case.')),
        'dt_gs': (tr('lab.modeles.s_dt_gs', 'Pas de temps de Gray-Scott'), tr('lab.modeles.s_dt_aide', 'De combien le monde avance à chaque pas. Petit : plus lent et plus fin.')),
        'feed': (tr('lab.modeles.s_feed', 'Apport F'), tr('lab.modeles.s_feed_aide', 'U est apporté de l’extérieur, vers 1.')),
        'kill': (tr('lab.modeles.s_kill', 'Retrait k'), tr('lab.modeles.s_kill_aide', 'V est retiré à ce rythme (en plus de F).')),
        'radius': (tr('lab.modeles.s_radius', 'Rayon de l’anneau'), tr('lab.modeles.s_radius_aide', 'Jusqu’où chaque case regarde autour d’elle. Change la taille des corps.')),
        'peak': (tr('lab.modeles.s_peak', 'Sommet de l’anneau'), tr('lab.modeles.s_peak_aide', 'À quelle distance, en part du rayon, l’anneau compte le plus.')),
        'width': (tr('lab.modeles.s_width', 'Largeur de l’anneau'), tr('lab.modeles.s_width_aide', 'Fin : la case regarde une couronne étroite. Large : un disque.')),
        'mu': (tr('lab.modeles.s_mu', 'Ce qu’une case préfère μ'), tr('lab.modeles.s_mu_aide', 'La quantité de matière dans l’anneau qu’une case aime le plus.')),
        'sigma': (tr('lab.modeles.s_sigma', 'Exigence σ'), tr('lab.modeles.s_sigma_aide', 'Petit : la case est exigeante. Grand : elle se contente de presque tout.')),
    }


OPERATORS = [('lenia', 'Lenia'), ('asymptotic', 'Asymptotic Lenia'), ('gray_scott', 'Gray-Scott'), ('flow', 'Flow-Lenia'),
             ('rouxel', 'Rouxel Lenia+'), ('mace', 'MaCE')]


def apply_live(run, key, value):
    """One setting changed in a running world: the world goes on, its matter stays (as in the live world)."""
    _, C = _tools()
    m = run.model
    if key in ('radius', 'peak', 'width'):
        m.ring = dict(m.ring, **{key: value})
        m.khat = C.ring_hat(m.a.shape, **m.ring)
    elif key in ('mu', 'sigma'):
        m.likes = dict(m.likes, **{key: value})
    elif key == 'without':
        m.without = tuple(value)
    else:
        setattr(m, key, value)


class LiveSettings(QWidget):
    """The settings of the chosen model, beside it, each with its name and what it does, applied while it runs."""
    def __init__(self, entry, opts, runs, live_button=None):
        super().__init__()
        self.entry, self.opts, self.runs = entry, opts, runs
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        if entry.atelier:
            lay.addWidget(QLabel(tr('lab.modeles.p_atelier2', '<b>Rouxel Lenia+</b> garde ses réglages dans le monde vivant : la fenêtre '
                                                             'des paramètres (touche P), la paillasse et ses boîtes de Petri.'), wordWrap=True))
            if live_button is not None:
                lay.addWidget(live_button)
            lay.addStretch(1)
            return
        own = (opts['settings'].get(entry.path.stem) or {})
        card = (entry.card or {}).get('settings') or {}
        names = labels()
        self.groups = {}
        switches = [k for k, _ in OPERATORS if k in own and str(card.get(k, ('', ''))[1]).startswith('switch')]
        if switches:
            box = QGroupBox(tr('lab.modeles.s_melange', 'Les modèles mélangés : cochez ceux qui agissent, dans cet ordre'))
            v = QVBoxLayout(box)
            for k, title in OPERATORS:
                if k in switches:
                    c = QCheckBox(title, checked=bool(own[k]))
                    c.toggled.connect(lambda on, k=k: self.set(k, int(on)))
                    v.addWidget(c)
            lay.addWidget(box)
        group_of = {'dt_lenia': 'lenia', 'dt_asymptotic': 'asymptotic', 'dt_flow': 'flow', 'crowd': 'flow', 'spread': 'flow',
                    'dt_rouxel': 'rouxel', 'theta': 'rouxel',
                    'beta': 'mace', 'du': 'gray_scott', 'dv': 'gray_scott', 'length': 'gray_scott', 'mesh': 'gray_scott',
                    'dt_gs': 'gray_scott', 'feed': 'gray_scott', 'kill': 'gray_scott'} if switches else {}
        box = QGroupBox(tr('lab.modeles.s_reglages', 'Ses réglages : le monde continue, sa matière reste'))
        form = QVBoxLayout(box)
        for k, value in own.items():
            if k in switches:
                continue
            label, help_ = names.get(k, (k, ''))
            row = self.row(label, help_ + (f" ({card[k][1]})" if k in card else ''), value, lambda v, k=k: self.set(k, v), k)
            form.addWidget(row)
            if k in group_of:
                self.groups.setdefault(group_of[k], []).append(row)
        lay.addWidget(box)
        shared = QGroupBox(tr('lab.modeles.s_partages', 'L’anneau et ce qu’une case préfère (partagés : onglet Paramètres pour tous)'))
        form = QVBoxLayout(shared)
        for k, src in (('radius', 'ring'), ('peak', 'ring'), ('width', 'ring'), ('mu', 'likes'), ('sigma', 'likes')):
            label, help_ = names[k]
            form.addWidget(self.row(label, help_, opts[src][k], lambda v, k=k, src=src: self.set_shared(k, src, v), k))
        lay.addWidget(shared)
        comps = entry.components()
        if comps:
            box = QGroupBox(tr('lab.modeles.composants_titre', 'Ses composants (décochez pour l’enlever)'))
            v = QVBoxLayout(box)
            self.parts = {}
            for name, what in comps.items():
                c = QCheckBox(f'{name}: {what}', checked=True)
                c.toggled.connect(lambda _=False: self.set('without', [n for n, b in self.parts.items() if not b.isChecked()]))
                v.addWidget(c)
                self.parts[name] = c
            lay.addWidget(box)
        lay.addStretch(1)
        self.grey()

    def row(self, label, help_, value, setter, key):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 4, 0, 4)
        top = QHBoxLayout()
        top.addWidget(QLabel(f'<b>{esc(label)}</b>'), 1)
        if isinstance(value, int) and not isinstance(value, bool):
            spin = QSpinBox(minimum=1, maximum=100000, value=int(value))
        else:
            dec = 6 if 0 < abs(value) < 1e-3 else 4 if abs(value) < 1 else 3
            hi = 100.0 if key in ('radius',) else max(10.0, abs(value) * 20)
            spin = QDoubleSpinBox(decimals=dec, minimum=0.0, maximum=hi, singleStep=(abs(value) / 10) or 0.01, value=float(value))
        spin.setMinimumWidth(110)
        spin.valueChanged.connect(setter)
        top.addWidget(spin)
        v.addLayout(top)
        h = QLabel(esc(help_), wordWrap=True)
        h.setStyleSheet('color:#8a92a8;font-size:11px;')
        v.addWidget(h)
        return w

    def set(self, key, value):
        if key != 'without':
            self.opts['settings'].setdefault(self.entry.path.stem, {})[key] = value
        for r in self.runs():
            apply_live(r, key, value)
        self.grey()

    def set_shared(self, key, src, value):
        self.opts[src][key] = value
        if key == 'radius':
            value = value * self.opts.get('scale', 1.0)
        for r in self.runs():
            apply_live(r, key, value)

    def grey(self):
        own = self.opts['settings'].get(self.entry.path.stem) or {}
        for op, rows in getattr(self, 'groups', {}).items():
            for w in rows:
                w.setEnabled(bool(own.get(op, 1)))


# ============================================================================ widgets
class ClickView(QLabel):
    """A picture that says where it was clicked, as fractions of the picture drawn (pressed: and with which button)."""
    clicked = Signal(float, float)
    pressed = Signal(float, float, bool)

    def mousePressEvent(self, ev):
        pm = self.pixmap()
        if pm is None or pm.isNull():
            return
        x0, y0 = (self.width() - pm.width()) / 2, (self.height() - pm.height()) / 2
        fx, fy = (ev.position().x() - x0) / pm.width(), (ev.position().y() - y0) / pm.height()
        if 0 <= fx <= 1 and 0 <= fy <= 1:
            self.clicked.emit(fx, fy)
            self.pressed.emit(fx, fy, ev.button() == Qt.MouseButton.RightButton)


class DimToggles(QWidget):
    """1D, 2D, 3D: each on, auto or off; a click goes to the next state."""
    changed = Signal()

    def __init__(self, states=None):
        super().__init__()
        self.states = dict(states or DEFAULT)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(QLabel('<b>' + tr('lab.modeles.vues', 'Vues') + '</b>'))
        self.buttons = {}
        for d in (1, 2, 3):
            b = QPushButton()
            b.setMinimumWidth(78)
            b.setToolTip(tr('lab.modeles.etats_aide', 'Un clic change l’état. Allumé : la vue pour tous les modèles (en ombre si '
                                                     'le modèle tourne dans une dimension plus haute). Auto : seulement là où le '
                                                     'modèle tourne vraiment dans cette dimension. Éteint : cachée.'))
            b.clicked.connect(lambda _=False, d=d: self.next(d))
            self.buttons[d] = b
            lay.addWidget(b)
        lay.addStretch(1)
        self.paint()

    def next(self, d):
        self.states[d] = STATES[(STATES.index(self.states[d]) + 1) % len(STATES)]
        if all(s == 'off' for s in self.states.values()):          # at least one view stays
            self.states[d] = 'on'
        self.paint()
        self.changed.emit()

    def paint(self):
        words = {'on': tr('lab.modeles.etat_on', 'allumé'), 'auto': tr('lab.modeles.etat_auto', 'auto'),
                 'off': tr('lab.modeles.etat_off', 'éteint')}
        styles = {'on': 'background:#0f7f72;color:white;font-weight:600',
                  'auto': 'border:2px solid #0f7f72;color:#0f7f72;font-weight:600;background:transparent',
                  'off': 'color:#8a8c99;background:transparent'}
        for d, b in self.buttons.items():
            b.setText(f'{d}D · {words[self.states[d]]}')
            b.setStyleSheet(f'QPushButton{{{styles[self.states[d]]};border-radius:6px;padding:4px 6px}}')


class ModelPanel(QWidget):
    """One model with its views side by side, for the toggles' states. Used in the grid, in a model's own window and
    in a dish."""
    picked = Signal(object, object)                 # (run, body) when a body is clicked in "extract" mode

    def __init__(self, entry, seed, states, opts, start=None, title=None, without=()):
        super().__init__()
        self.entry, self.seed, self.states, self.opts, self.start = entry, seed, dict(states), opts, start
        self.title_text, self.without, self.extracting, self.runs, self.views = title or entry.title, tuple(without), False, {}, []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(2, 2, 2, 2)
        self.label = QLabel(f'<b>{esc(self.title_text)}</b>')
        lay.addWidget(self.label)
        self.row = QHBoxLayout()
        lay.addLayout(self.row, 1)
        self.build()

    def build(self):
        clear(self.row)
        self.views = []
        want = plan(self.entry, self.states) if self.start is None else self.dish_plan()
        need = {n for _, n, kind in want if n is not None}
        self.runs = {n: r for n, r in self.runs.items() if n in need}
        for n in sorted(need):
            if n not in self.runs:
                try:
                    size = max(24, self.opts['sizes'][3]) if self.entry.atelier else self.opts['sizes'][n]
                    self.runs[n] = Run(self.entry, self.seed, n, size, self.start, self.without, self.opts)
                except Exception as ex:
                    self.label.setText(f'<b>{esc(self.title_text)}</b> · {type(ex).__name__}: {esc(ex)}')
        for view, n, kind in want:
            box = QVBoxLayout()
            pic = ClickView(alignment=Qt.AlignmentFlag.AlignCenter)
            pic.setMinimumSize(170, 150)
            pic.setStyleSheet('background:#0d0820;color:#cfd3e0;')
            pic.setWordWrap(True)
            cap = QLabel(wordWrap=True)
            cap.setStyleSheet('color:#7a7f8c;font-size:11px;')
            box.addWidget(pic, 1)
            box.addWidget(cap)
            holder = QWidget()
            holder.setLayout(box)
            self.row.addWidget(holder, 1)
            if kind == 'absent' or n not in self.runs:
                pic.setText(how(view, n, kind, self.opts.get('view', 'cut')))
            pic.clicked.connect(lambda fx, fy, view=view, n=n: self.click(view, n, fx, fy))
            self.views.append((view, n, kind, pic, cap))
        self.draw()

    def dish_plan(self):
        """A dish runs in its own dimension; lower views are its shadows when on."""
        d = self.start.ndim
        out = []
        for v in (1, 2, 3):
            st = self.states.get(v, 'off')
            if v == d and st != 'off':
                out.append((v, d, 'native'))
            elif v < d and st == 'on':
                out.append((v, d, 'shadow'))
        return out or [(d, d, 'native')]

    def set_states(self, states):
        self.states = dict(states)
        self.build()

    def advance(self):
        k = SPEED.get(self.entry.path.stem, 1)
        for r in self.runs.values():
            r.advance(k)

    def draw(self):
        steps = []
        for view, n, kind, pic, cap in self.views:
            r = self.runs.get(n)
            if r is None or kind == 'absent':
                continue
            if not r.broke:
                pic.setPixmap(r.pixmap(view, max(120, pic.width() - 4), max(100, pic.height() - 4), self.opts.get('view', 'cut')))
            cap.setText(how(view, n, kind, self.opts.get('view', 'cut')) + (f" · <span style='color:#c0392b'>{esc(r.broke)}</span>" if r.broke else ''))
            steps.append(r.step_n)
        self.label.setText(f'<b>{esc(self.title_text)}</b>'
                           + (' · ' + tr('lab.modeles.pas_n', 'pas {n}').format(n=max(steps)) if steps else ''))
        if self.start is not None and self.runs:                    # a dish says whether its body holds
            r = next(iter(self.runs.values()))
            share = r.total() / r.total0 if r.total0 else 0.0
            self.label.setText(self.label.text() + ' · ' + tr('lab.modeles.matiere_restante', 'matière : {v:.0f} % du départ').format(v=100 * share))

    def click(self, view, n, fx, fy):
        r = self.runs.get(n)
        if not self.extracting or r is None:
            return
        f = r.field()
        mode = self.opts.get('view', 'cut')
        if self.entry.atelier:                                      # a point of the 3D world, for the real bench
            self.picked.emit(r, ('point', point_of(f, view, fx, fy, mode)))
            return
        if view == 1:
            at = (fx * (f.shape[-1] - 1),)
        elif view == 3 and f.ndim == 3:
            k = min(2, int(fx * 3))
            g = np.moveaxis(f, k, 0)
            at = (fy * (g.shape[1] - 1), (fx * 3 - k) * (g.shape[2] - 1))
            f = g
        else:
            at = (fy * (f.shape[-2] - 1), fx * (f.shape[-1] - 1))
        self.picked.emit(r, body_at(f, at))


# ============================================================================ a model in its own window
OPEN_WINDOWS = []                                   # every window opened from here, kept alive


class ModelWindow(QWidget):
    """A model in a window of its own: the same original world (an instance), or a dish holding one of its bodies."""
    def __init__(self, entry, seed, states=None, opts=None, start=None, title=None, without=()):
        super().__init__()
        self.setWindowFlag(Qt.WindowType.Window, True)
        self.entry, self.seed, self.start, self.without = entry, seed, start, without
        self.opts = opts if opts is not None else default_opts([entry])
        self.setWindowTitle((title or entry.title) + ' · Atelier primordial')
        self.resize(1000, 520)
        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        self.toggles = DimToggles(states)
        self.toggles.changed.connect(lambda: self.panel.set_states(self.toggles.states))
        top.addWidget(self.toggles)
        top.addStretch(1)
        self.play = QPushButton(tr('lab.modeles.pause', 'Pause'))
        self.play.clicked.connect(self.toggle)
        top.addWidget(self.play)
        lay.addLayout(top)
        self.panel = ModelPanel(entry, seed, self.toggles.states, self.opts, start, title, without)
        self.panel.picked.connect(self.picked)
        lay.addWidget(self.panel, 1)
        bottom = QHBoxLayout()
        self.again = QPushButton(tr('lab.modeles.nouvelle_instance', 'Nouvelle instance de ce monde'))
        self.again.clicked.connect(lambda: open_window(self.entry, self.seed, self.toggles.states, self.opts, self.start, title, self.without))
        bottom.addWidget(self.again)
        self.extract = QPushButton(tr('lab.modeles.extraire', 'Extraire un corps dans une boîte'), checkable=True)
        self.extract.toggled.connect(self.extract_mode)
        bottom.addWidget(self.extract)
        if entry.atelier:
            live = QPushButton(tr('lab.modeles.ouvrir_vivant', 'Ouvrir dans le monde vivant (paillasse, boîtes, espèces)'))
            live.clicked.connect(self.to_live)
            bottom.addWidget(live)
        self.note = QLabel(wordWrap=True)
        bottom.addWidget(self.note, 1)
        lay.addLayout(bottom)
        self.playing = True
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(40)

    def toggle(self):
        self.playing = not self.playing
        self.play.setText(tr('lab.modeles.pause', 'Pause') if self.playing else tr('lab.modeles.reprendre', 'Reprendre'))

    def tick(self):
        if self.playing:
            self.panel.advance()
            self.panel.draw()

    def extract_mode(self, on):
        self.panel.extracting = on
        self.note.setText(tr('lab.modeles.cliquez_un_corps', 'Cliquez un corps dans une vue : il part seul dans une boîte.') if on else '')

    def picked(self, run, payload):
        self.note.setText(send_to_dish(self.entry, run, payload, self.seed, self.opts, self.without))
        self.extract.setChecked(False)

    def to_live(self):
        """The Atelier's world in the live world (vivant), where the bench, the dishes and the species are."""
        from ..univers3d import to_json
        name, settings = self.entry.settings(self.seed)
        folder = ModelsHome.data() / 'mondes_envoyes'
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f'{name}_graine{self.seed}.json'.replace(' ', '_')
        k = 2
        while path.exists():
            path = folder / f'{name}_graine{self.seed}_{k}.json'.replace(' ', '_')
            k += 1
        path.write_text(json.dumps(dict(name=name, n=max(24, self.opts['sizes'][3]), settings=to_json(settings)), ensure_ascii=False), encoding='utf-8')
        from .onglets import host
        h = host()
        if h is not None:                                      # 1.25.11: the live world of this window, not another program
            h.show_tool('vivant')
            h.live().paste_world(json.loads(path.read_text(encoding='utf-8')))
            self.note.setText(tr('lab.modeles.vivant_ouvert', 'Le monde vivant s’ouvre avec ce monde ({name}, graine {seed}).').format(name=name, seed=self.seed))
            return
        env = QProcessEnvironment.systemEnvironment()
        env.insert('ATELIER_MONDE', str(path))                 # read by python -m primordial vivant (__main__.py)
        p = QProcess(self)
        p.setProcessEnvironment(env)
        p.setProgram(sys.executable)
        p.setArguments(['-m', 'primordial', 'vivant'])
        p.setWorkingDirectory(str(ROOT))
        ok = p.startDetached()
        self.note.setText(tr('lab.modeles.vivant_ouvert', 'Le monde vivant s’ouvre avec ce monde ({name}, graine {seed}).').format(
            name=name, seed=self.seed) if (ok[0] if isinstance(ok, tuple) else ok) else 'QProcess: ' + tr('lab.modeles.echec', 'échec'))

    def closeEvent(self, ev):
        self.timer.stop()
        if self in OPEN_WINDOWS:
            OPEN_WINDOWS.remove(self)
        super().closeEvent(ev)


def open_window(entry, seed, states, opts=None, start=None, title=None, without=()):
    w = ModelWindow(entry, seed, states, opts, start, title, without)
    OPEN_WINDOWS.append(w)
    n = len(OPEN_WINDOWS)
    w.move(80 + 28 * (n % 12), 60 + 28 * (n % 12))
    from .onglets import show as on_desk
    return on_desk(w, w.windowTitle() or title or entry.get('name', ''))


# ============================================================================ the window
def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def clear(layout):
    """Empty a layout now: hidden and detached at once, deleted later."""
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is None and item.layout() is not None:
            clear(item.layout())
        if w:
            w.hide()
            w.setParent(None)
            w.deleteLater()


PAPERS = [
    ('Lenia', 'Bert Wang-Chak Chan', 'Lenia: Biology of Artificial Life, Complex Systems 28 (2019)', 'https://arxiv.org/abs/1812.05433'),
    ('Asymptotic Lenia', 'Takako Kawaguchi, Reiji Suzuki, Takaya Arita, Bert Chan',
     'Introducing asymptotics to the state-updating rule in Lenia, ALIFE 2021', 'https://doi.org/10.1162/isal_a_00425'),
    ('Flow-Lenia', 'Erwan Plantec, Gautier Hamon, Mayalen Etcheverry, Pierre-Yves Oudeyer, Clément Moulin-Frier, Bert Wang-Chak Chan',
     'Flow-Lenia: Towards open-ended evolution in cellular automata through mass conservation and parameter localization, ALIFE 2023',
     'https://arxiv.org/abs/2212.07906'),
    ('MaCE', 'Vassilis Papadopoulos, Etienne Guichard', 'MaCE: General Mass Conserving Dynamics for Cellular Automata (2025)',
     'https://arxiv.org/abs/2507.12306'),
    ('Gray-Scott', 'John E. Pearson', 'Complex Patterns in a Simple System, Science 261 (1993)', 'https://arxiv.org/abs/patt-sol/9304003'),
    ('AI & ALife Glossary', 'Bert Wang-Chak Chan', 'the glossary we follow for the words', ''),
]


def about_html():
    """Why these models are here: permission, licences, open science, the aim, the glossaries, every author cited."""
    try:
        chan = json.loads((ROOT / 'langs' / 'glossaire.json').read_text(encoding='utf-8')).get('chan_link', '')
    except (OSError, ValueError):
        chan = ''
    rows = ''.join(f"<li><b>{esc(m)}</b>: {esc(who)}, " + (f"<a href='{esc(url or chan)}'>{esc(what)}</a>" if (url or chan) else esc(what))
                   + '</li>' for m, who, what, url in PAPERS)
    return ('<h3>' + tr('lab.modeles.pourquoi_titre', 'Pourquoi ces modèles sont ici') + '</h3><p>'
            + tr('lab.modeles.pourquoi_permission',
                 'Je n’ai pas demandé la permission explicite des auteurs avant d’écrire ces modèles. Chacun est écrit '
                 'd’après les équations publiées dans son article, cité avec tous ses auteurs ; aucune ligne de leur code '
                 'n’est copiée, et leur propre code garde sa licence. Si un auteur souhaite un changement, ou le retrait '
                 'de son modèle, nous le ferons.') + '</p><p>'
            + tr('lab.modeles.pourquoi_heritage',
                 'Notre héritage est celui de la science ouverte : notre code est sous licence MIT, nos textes sous CC BY '
                 '4.0 ; tout se lit, se relance et se corrige, et chaque résultat garde de quoi être rejoué.') + '</p><p>'
            + tr('lab.modeles.pourquoi_but',
                 'Le but : une vraie communauté de chercheurs qui comparent leurs modèles en les faisant tourner ensemble, '
                 'des mêmes graines, avec les mêmes mesures et les mêmes vues en 1D, 2D et 3D ; une intelligence '
                 'collective, où chacun corrige en public le code des autres ; et des mots partagés, en suivant les '
                 'glossaires : celui du projet, et l’AI & ALife Glossary de Bert Chan (nous le suivons, sans prétendre '
                 'qu’il approuve ce projet).') + '</p><p>'
            + tr('lab.modeles.pourquoi_pratique', 'Ceci décrit une pratique, pas un avis juridique.') + '</p><h3>'
            + tr('lab.modeles.cites', 'Cités, avec tous leurs auteurs') + f'</h3><ul>{rows}</ul>')


class SharedPanel(QWidget):
    """The shared world (modeles/monde_partage.py): several populations in one grid, each on its own model, and a rule
    for when they meet. The rules are offered to be tried and compared, not chosen: nothing here is a result."""
    def __init__(self, seed_box):
        super().__init__()
        CM, C = _tools()
        import monde_partage as W
        self.W, self.C, self.seed_box, self.world = W, C, seed_box, None
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(tr('lab.modeles.partage_chapeau',
                                '<b>Un monde partagé.</b> Plusieurs populations dans la même grille, chacune avec son modèle, '
                                'partent du même premier monde coupé en morceaux. Une règle dit ce qui se passe quand elles se '
                                'rencontrent : les règles sont à essayer et à comparer, aucune n’est choisie ici. Rien n’est un '
                                'résultat tant qu’une étude scellée ne l’a pas dit.'), wordWrap=True))
        row = QHBoxLayout()
        self.boxes = {}
        for k in W.POPULATIONS:
            c = QCheckBox(W.NAMES[k], checked=k in ('lenia', 'flow', 'rouxel', 'mace'))
            r, g, b = (int(255 * x) for x in W.COLOURS[k])
            c.setStyleSheet(f'QCheckBox {{ color: rgb({r},{g},{b}); }}')
            c.toggled.connect(lambda _=False: self.restart())
            self.boxes[k] = c
            row.addWidget(c)
        lay.addLayout(row)
        row = QHBoxLayout()
        row.addWidget(QLabel(tr('lab.modeles.partage_regle', 'Quand elles se rencontrent')))
        self.rule = QComboBox()
        for key, text in (('aveugles', tr('lab.modeles.regle_aveugles', 'Aveugles : elles ne se voient pas (le témoin)')),
                          ('voient_tout', tr('lab.modeles.regle_voient', 'Elles voient toute la matière, mais n’agissent que sur la leur')),
                          ('place', tr('lab.modeles.regle_place', 'Elles se partagent la place : au-delà de 1 par case, la matière est poussée'))):
            self.rule.addItem(text, key)
        self.rule.activated.connect(lambda _=0: self.restart())
        row.addWidget(self.rule, 1)
        row.addWidget(QLabel(tr('lab.modeles.partage_densite', 'Densité de règles (morceaux par côté)')))
        self.density = QSpinBox(minimum=1, maximum=16, value=4)
        self.density.valueChanged.connect(lambda _=0: self.restart())
        row.addWidget(self.density)
        row.addWidget(QLabel(tr('lab.modeles.partage_cote', 'Côté')))
        self.side = QSpinBox(minimum=24, maximum=256, value=96, singleStep=8)
        self.side.valueChanged.connect(lambda _=0: self.restart())
        row.addWidget(self.side)
        again = QPushButton(tr('lab.modeles.partage_recommencer', 'Recommencer'))
        again.clicked.connect(self.restart)
        row.addWidget(again)
        lay.addLayout(row)
        self.view = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self.view.setMinimumSize(320, 320)
        self.view.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        lay.addWidget(self.view, 1)
        self.facts = QLabel(wordWrap=True)
        lay.addWidget(self.facts)
        self.restart()

    def kinds(self):
        return [k for k, c in self.boxes.items() if c.isChecked()]

    def restart(self):
        kinds = self.kinds()
        if not kinds:
            self.world = None
            self.facts.setText(tr('lab.modeles.partage_aucune', 'Cochez au moins une population.'))
            return
        n = self.side.value()
        start = self.C.first_world((n, n), self.seed_box.value())
        self.world = self.W.World(start, kinds, rule=self.rule.currentData(), densite=self.density.value())
        self.m0 = float(self.world.total().sum())
        self.draw()

    def advance(self):
        if self.world is not None:
            self.world.step()

    def draw(self):
        w = self.world
        if w is None:
            return
        rgb = np.ascontiguousarray((np.clip(w.picture(), 0, 1) * 255).astype(np.uint8))
        img = QImage(rgb.data, rgb.shape[1], rgb.shape[0], rgb.shape[1] * 3, QImage.Format.Format_RGB888).copy()
        size = self.view.size()
        self.view.setPixmap(QPixmap.fromImage(img).scaled(size.width(), size.height(), Qt.AspectRatioMode.KeepAspectRatio,
                                                          Qt.TransformationMode.FastTransformation))
        parts = ', '.join(f'{self.W.NAMES[k]} {x:.0%}' for k, x in zip(w.kinds, w.shares()))
        self.facts.setText(tr('lab.modeles.partage_faits', 'Pas {n} · parts de la matière : {parts} · mélange par case {mix:.2f} · '
                                                          'matière totale ×{total:.3f} depuis le départ').format(
            n=w.tick, parts=parts, mix=w.mixing(), total=float(w.total().sum()) / max(self.m0, 1e-300)))


class ModelsHome:
    @staticmethod
    def data():
        try:
            from .vivant import default_folder
            return default_folder().parent
        except Exception:
            return Path.home() / 'Atelier primordial'


class Models(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(tr('lab.modeles.titre_fenetre', 'Les modèles des autres chercheurs · Atelier primordial'))
        self.resize(1400, 900)
        self.atelier = AtelierEntry()
        self.entries = [self.atelier] + [Entry(p) for p in found()]
        self.panels, self.separate, self.checker, self.playing, self.parts, self.one_panel = [], [], None, True, {}, None
        self.opts = default_opts(self.entries)

        # ---- top left: the views (1D, 2D, 3D: on, auto, off), the seed, your world
        left = QWidget()
        lv = QVBoxLayout(left)
        self.toggles = DimToggles()
        self.toggles.changed.connect(self.views_changed)
        lv.addWidget(self.toggles)
        seedrow = QHBoxLayout()
        seedrow.addWidget(QLabel(tr('lab.modeles.graine', 'Graine du départ')))
        self.seed = QSpinBox(minimum=1, maximum=10 ** 6, value=1)
        seedrow.addWidget(self.seed, 1)
        lv.addLayout(seedrow)
        worldrow = QHBoxLayout()
        worldrow.addWidget(QLabel(tr('lab.modeles.monde_atelier', 'Votre monde')))
        self.world = QComboBox()
        self.world.addItems(self.atelier.worlds())
        worldrow.addWidget(self.world, 1)
        lv.addLayout(worldrow)
        self.seed.valueChanged.connect(lambda _=0: self.rebuild())
        self.world.activated.connect(lambda k: (setattr(self.atelier, 'world', k), self.rebuild()))
        lv.addWidget(QLabel(tr('lab.modeles.chapeau',
                               '<b>Leurs modèles, dans l’atelier.</b> Chacun est écrit d’après les équations publiées, '
                               'avec sa fiche : ce qu’il reprend, ce qu’il laisse, où il s’écarte. Une erreur dans les maths '
                               'ou le code ? Corrigez-la sur GitHub.'), wordWrap=True))
        self.list = QListWidget()
        for e in self.entries:
            it = QListWidgetItem(e.title if not e.refused else e.title + tr('lab.modeles.refuse_suffixe', ' (refusé à la lecture)'))
            it.setToolTip(e.path.name)
            self.list.addItem(it)
        self.list.currentRowChanged.connect(self.choose)
        lv.addWidget(self.list, 1)
        self.own_b = QPushButton(tr('lab.modeles.ouvrir_fenetre', 'Ouvrir ce modèle dans sa fenêtre'))
        self.own_b.clicked.connect(lambda: self.entry() and open_window(self.entry(), self.seed.value(), self.toggles.states, self.opts))
        lv.addWidget(self.own_b)
        self.bench_b = QPushButton(tr('lab.modeles.paillasse_vous', 'Paillasse de Rouxel Lenia+ (vos boîtes 3D)'))
        self.bench_b.clicked.connect(real_bench)
        lv.addWidget(self.bench_b)
        self.dishes_b = QPushButton(tr('lab.modeles.boites_eux', 'Boîtes de Petri de leurs modèles (2D, 3D, créatures de Chan)'))
        self.dishes_b.clicked.connect(lambda: dish_bench(self.entries, self.opts))
        lv.addWidget(self.dishes_b)
        self.folder_b = QPushButton(tr('lab.modeles.ouvrir_dossier', 'Ouvrir le dossier des modèles'))
        self.folder_b.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(FOLDER))))
        lv.addWidget(self.folder_b)
        lv.addWidget(QLabel(tr('lab.modeles.ajouter', 'Votre modèle : écrivez-le avec le kit d’écriture (modeles/README.md) et '
                                                     'posez le fichier dans ce dossier.'), wordWrap=True))
        self.multi = QCheckBox(tr('lab.modeles.plusieurs_fenetres', 'Ouvrir en plusieurs fenêtres (une par modèle)'))
        self.multi.toggled.connect(lambda _=False: self.rebuild())
        lv.addWidget(self.multi)

        # ---- all side by side
        self.many = QWidget()
        mv = QVBoxLayout(self.many)
        self.many_note = QLabel(wordWrap=True)
        mv.addWidget(self.many_note)
        self.many_grid = QGridLayout()
        mv.addLayout(self.many_grid, 1)

        # ---- one model: its card, its views, its code, its checks
        self.one = QWidget()
        rv = QVBoxLayout(self.one)
        self.head = QLabel(wordWrap=True, openExternalLinks=True)
        self.head.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        rv.addWidget(self.head)
        mid = QHBoxLayout()
        self.one_holder = QVBoxLayout()
        mid.addLayout(self.one_holder, 3)
        ctl = QVBoxLayout()
        row = QHBoxLayout()
        self.play_b = QPushButton(tr('lab.modeles.pause', 'Pause'))
        self.play_b.clicked.connect(self.toggle)
        self.again_b = QPushButton(tr('lab.modeles.recommencer', 'Recommencer'))
        self.again_b.clicked.connect(self.restart)
        row.addWidget(self.play_b)
        row.addWidget(self.again_b)
        ctl.addLayout(row)
        self.dish_b = QPushButton(tr('lab.modeles.extraire', 'Extraire un corps dans une boîte'), checkable=True)
        self.dish_b.setToolTip(tr('lab.modeles.extraire_aide', 'Puis cliquez un corps : Rouxel Lenia+ va sur sa paillasse (boîtes 3D), '
                                                             'les autres dans les boîtes de Petri de leurs modèles (2D ou 3D).'))
        self.dish_b.toggled.connect(lambda on: self.one_panel is not None and setattr(self.one_panel, 'extracting', on))
        ctl.addWidget(self.dish_b)
        self.facts = QLabel(wordWrap=True)
        ctl.addWidget(self.facts)
        self.settings_scroll = QScrollArea(widgetResizable=True)
        self.settings_scroll.setMinimumWidth(360)
        self.settings_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        ctl.addWidget(self.settings_scroll, 1)
        self.fix_b = QPushButton(tr('lab.modeles.corriger_github', 'Corriger ce modèle sur GitHub'))
        self.fix_b.setToolTip(tr('lab.modeles.corriger_aide', 'Ouvre le fichier dans l’éditeur de GitHub : votre changement devient une '
                                                            'demande de fusion, le vérificateur la contrôle, et le mainteneur la relit.'))
        self.fix_b.clicked.connect(self.correct)
        ctl.addWidget(self.fix_b)
        self.fix_note = QLabel(wordWrap=True)
        ctl.addWidget(self.fix_note)
        mid.addLayout(ctl, 1)
        rv.addLayout(mid, 3)
        self.tabs = QTabWidget()
        self.math = QTextBrowser(openExternalLinks=True)
        self.math.document().setDefaultStyleSheet('a { color: #8ab4ff; }')
        self.code = QPlainTextEdit(readOnly=True)
        self.code.setFont(QFont('Consolas, Menlo, DejaVu Sans Mono, monospace', 9))
        self.code.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        checks = QWidget()
        cv = QVBoxLayout(checks)
        self.check_b = QPushButton(tr('lab.modeles.lancer_verifs', 'Lancer le vérificateur (lecture, essais, avec et sans chaque composant)'))
        self.check_b.clicked.connect(self.check)
        self.check_out = QPlainTextEdit(readOnly=True)
        self.check_out.setFont(QFont('Consolas, Menlo, DejaVu Sans Mono, monospace', 9))
        cv.addWidget(self.check_b)
        cv.addWidget(self.check_out, 1)
        self.tabs.addTab(self.math, tr('lab.modeles.onglet_maths', 'Les maths et la fiche'))
        self.tabs.addTab(self.code, tr('lab.modeles.onglet_code', 'Le code'))
        self.tabs.addTab(checks, tr('lab.modeles.onglet_verifs', 'Le vérificateur'))
        rv.addWidget(self.tabs, 2)

        # ---- why they are here
        self.about = QTextBrowser(openExternalLinks=True)
        self.about.document().setDefaultStyleSheet('a { color: #8ab4ff; }')
        self.about.setHtml(about_html())

        self.right = QTabWidget()
        self.right.setDocumentMode(True)
        self.right.addTab(self.many, tr('lab.modeles.tous', 'Tous côte à côte'))
        self.right.addTab(self.one, tr('lab.modeles.un_modele', 'Un modèle'))
        self.shared = SharedPanel(self.seed)                            # row 7: populations, each on its model, and meeting rules
        self.right.addTab(self.shared, tr('lab.modeles.onglet_partage', 'Un monde partagé'))
        self.right.addTab(self.params_tab(), tr('lab.modeles.onglet_parametres', 'Paramètres de tous les modèles'))
        self.right.addTab(self.about, tr('lab.modeles.onglet_pourquoi', 'Pourquoi ils sont là'))
        split = QSplitter()
        split.addWidget(left)
        split.addWidget(self.right)
        split.setSizes([300, 1100])
        lay = QHBoxLayout(self)
        lay.addWidget(split)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(40)
        self.list.blockSignals(True)
        lenia = next((i for i, e in enumerate(self.entries) if getattr(e, 'path', None) is not None and e.path.stem == 'lenia'), None)
        self.list.setCurrentRow(lenia if lenia is not None else (1 if len(self.entries) > 1 else 0))
        self.list.blockSignals(False)
        self.choose()
        self.rebuild()
        self.right.setCurrentIndex(0)

    # ---------- every parameter of every model, in one place
    def params_tab(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.addWidget(QLabel(tr('lab.modeles.p_chapeau2', '<b>Tous les paramètres de tous les modèles, ensemble.</b> L’échelle, la '
                                                           'taille et la densité d’abord ; puis l’anneau et mu, sigma, partagés par tous ; '
                                                           'puis les réglages de chacun, avec leur source. Un changement relance tous les '
                                                           'modèles depuis la même graine.'), wordWrap=True))
        scroll = QScrollArea(widgetResizable=True)
        inner = QWidget()
        col = QVBoxLayout(inner)
        self.param_timer = QTimer(self, singleShot=True, interval=500)
        self.param_timer.timeout.connect(self.rebuild)
        self.param_widgets = []

        def number(value, lo, hi, step, decimals, setter, tip='', live=False):
            if isinstance(value, int) and decimals == 0:
                w = QSpinBox(minimum=int(lo), maximum=int(hi), value=int(value), singleStep=int(step))
            else:
                w = QDoubleSpinBox(decimals=decimals, minimum=lo, maximum=hi, singleStep=step, value=float(value))
            w.setToolTip(tip)
            w.valueChanged.connect(lambda v: (setter(v), None if live else self.param_timer.start()))
            self.param_widgets.append((w, value))
            return w

        top = QGroupBox(tr('lab.modeles.p_echelle2', 'Échelle, taille, densité'))
        f = QFormLayout(top)
        for d, lo, hi in ((1, 32, 2048), (2, 16, 256), (3, 8, 64)):
            f.addRow(tr('lab.modeles.p_taille_d', 'Taille en {d}D (cases par côté)').format(d=d),
                     number(self.opts['sizes'][d], lo, hi, 8 if d > 1 else 32, 0, lambda v, d=d: self.opts['sizes'].__setitem__(d, int(v))))
        f.addRow(tr('lab.modeles.p_echelle_anneau', 'Échelle (rayon de l’anneau × ce nombre)'),
                 number(1.0, 0.25, 4.0, 0.05, 2, lambda v: self.opts.__setitem__('scale', v),
                        tr('lab.modeles.p_echelle_aide', 'Plus grand : des corps plus grands, il faut un monde plus grand.')))
        f.addRow(tr('lab.modeles.p_densite', 'Densité du départ (% des cases avec de la matière ; 0 : celui du vérificateur)'),
                 number(0.0, 0.0, 80.0, 1.0, 0, lambda v: self.opts.__setitem__('density', v / 100),
                        tr('lab.modeles.p_densite_aide', 'La même part de cases pleines en 1D, 2D et 3D : un monde 3D aussi dense '
                                                         'qu’un monde 2D, case pour case.')))
        self.view_mode = QComboBox()
        self.view_mode.addItem(tr('lab.modeles.p_coupe', 'une coupe par le milieu : chaque case avec sa densité, rien d’aplati'), 'cut')
        self.view_mode.addItem(tr('lab.modeles.p_ombre', 'une ombre : toute la profondeur additionnée (aplatit, paraît plus dense)'), 'shadow')
        self.view_mode.activated.connect(lambda _=0: (self.opts.__setitem__('view', self.view_mode.currentData()), self.rebuild()))
        f.addRow(tr('lab.modeles.p_vue', 'Un monde vu avec moins de dimensions'), self.view_mode)
        col.addWidget(top)

        shared = QGroupBox(tr('lab.modeles.p_partages', 'Partagés par tous les modèles : l’anneau et ce qu’une case préfère'))
        f = QFormLayout(shared)
        for key, lo, hi, step, dec, what in (('radius', 2, 40, 1, 1, 'ring'), ('peak', 0.05, 0.95, 0.05, 2, 'ring'),
                                             ('width', 0.02, 0.6, 0.01, 2, 'ring'), ('mu', 0.01, 0.6, 0.005, 3, 'likes'),
                                             ('sigma', 0.003, 0.3, 0.002, 3, 'likes')):
            f.addRow(key, number(self.opts[what][key], lo, hi, step, dec, lambda v, w=what, k=key: self.opts[w].__setitem__(k, v)))
        col.addWidget(shared)

        for e in self.entries:
            if e.atelier:
                box = QGroupBox(e.title)
                QVBoxLayout(box).addWidget(QLabel(tr('lab.modeles.p_atelier', 'Ses réglages sont dans le monde vivant (fenêtre des '
                                                                             'paramètres, touche P) : « Ouvrir dans le monde vivant ».'),
                                                  wordWrap=True))
                col.addWidget(box)
                continue
            own = self.opts['settings'].get(e.path.stem) or {}
            if not own:
                continue
            box = QGroupBox(e.title)
            f = QFormLayout(box)
            for k, v in own.items():
                src = str((e.card.get('settings') or {}).get(k, ('', ''))[1])
                switch = isinstance(v, int) and v in (0, 1) and src.startswith('switch')
                if switch:
                    w = QCheckBox(src.split(':', 1)[-1].split('(')[0].strip() or k, checked=bool(v))
                    w.toggled.connect(lambda on, s=e.path.stem, k=k: (self.opts['settings'][s].__setitem__(k, int(on)), self.param_timer.start()))
                    self.param_widgets.append((w, v))
                elif isinstance(v, int):
                    w = number(v, 0, 1 if switch else 100000, 1, 0, lambda x, s=e.path.stem, k=k: self.opts['settings'][s].__setitem__(k, int(x)), src)
                else:
                    dec = 6 if abs(v) < 1e-3 else 4 if abs(v) < 1 else 3
                    w = number(v, 0.0, max(10.0, abs(v) * 20), abs(v) / 10 or 0.01, dec,
                               lambda x, s=e.path.stem, k=k: self.opts['settings'][s].__setitem__(k, x), src)
                f.addRow(k, w)
            col.addWidget(box)
        col.addStretch(1)
        scroll.setWidget(inner)
        outer.addWidget(scroll, 1)
        reset = QPushButton(tr('lab.modeles.p_remettre', 'Revenir aux valeurs des fiches'))
        reset.clicked.connect(self.reset_params)
        outer.addWidget(reset)
        return page

    def reset_params(self):
        fresh = default_opts(self.entries)
        self.opts.clear()
        self.opts.update(fresh)
        for w, value in self.param_widgets:
            w.blockSignals(True)
            if isinstance(w, QCheckBox):
                w.setChecked(bool(value))
            else:
                w.setValue(value)
            w.blockSignals(False)
        self.view_mode.setCurrentIndex(0)
        self.rebuild()

    # ---------- the grid, or one window per model
    def views_changed(self):
        for p in self.panels:
            p.set_states(self.toggles.states)
        for w in self.separate:
            w.toggles.states = dict(self.toggles.states)
            w.toggles.paint()
            w.panel.set_states(self.toggles.states)
        if self.one_panel is not None:
            self.one_panel.set_states(self.toggles.states)
        self.note()

    def note(self):
        on = [f'{d}D' for d in (1, 2, 3) if self.toggles.states[d] != 'off']
        self.many_note.setText(tr('lab.modeles.note_tous2', '<b>{dims}, graine {seed}.</b> Leurs modèles tournent dans chaque dimension '
                                                           'depuis le même premier monde ; le vôtre tourne en 3D depuis le sien (même '
                                                           'graine). Un monde est vu avec moins de dimensions par une coupe par le milieu, '
                                                           'sans rien aplatir (ou par son ombre : onglet Paramètres) ; en 1D, chaque image '
                                                           'est la ligne au fil du temps.').format(dims=' · '.join(on), seed=self.seed.value()))

    def rebuild(self):
        clear(self.many_grid)
        self.panels = []
        for w in list(self.separate):
            w.close()
        self.separate = []
        seed = self.seed.value()
        ok = [e for e in self.entries if e.cls is not None]
        if self.multi.isChecked():
            for e in ok:
                self.separate.append(open_window(e, seed, self.toggles.states, self.opts))
            msg = QLabel(tr('lab.modeles.en_fenetres', 'Chaque modèle est ouvert dans sa fenêtre. Décochez « plusieurs fenêtres » '
                                                     'pour les revoir ici.'), wordWrap=True)
            self.many_grid.addWidget(msg, 0, 0)
        else:
            for k, e in enumerate(ok):
                p = ModelPanel(e, seed, self.toggles.states, self.opts)
                self.panels.append(p)
                self.many_grid.addWidget(p, k // 2, k % 2)
        self.note()
        self.restart()

    # ---------- one model
    def entry(self):
        k = self.list.currentRow()
        return self.entries[k] if 0 <= k < len(self.entries) else None

    def choose(self, _k=0):
        e = self.entry()
        if e is None:
            return
        self.code.setPlainText('\n'.join(f'{i + 1:4}  {line}' for i, line in enumerate(e.source().splitlines())))
        self.check_out.clear()
        self.fix_note.clear()
        self.parts = {}
        live = None
        if e.atelier:
            live = QPushButton(tr('lab.modeles.ouvrir_vivant', 'Ouvrir dans le monde vivant (paillasse, boîtes, espèces)'))
            live.clicked.connect(lambda: open_window(e, self.seed.value(), {1: 'off', 2: 'on', 3: 'on'}, self.opts).to_live())
        self.live_settings = LiveSettings(e, self.opts, lambda: list(self.one_panel.runs.values()) if self.one_panel else [], live)
        self.settings_scroll.setWidget(self.live_settings)
        self.check_b.setEnabled(not e.atelier)
        card = e.card or {}
        paper, link = esc(card.get('paper', '')), card.get('link')
        warn = (tr('lab.modeles.atelier_note2', 'Votre moteur, tel qu’il est : il tourne en 3D ; en 1D et 2D, on voit des coupes de son monde 3D.')
                if e.atelier else tr('lab.modeles.avertissement', 'Notre écriture des équations publiées, pas le code des auteurs ; '
                                                                  'aucun auteur ne l’a relue. Les corrections sont bienvenues.'))
        self.head.setText(f"<span style='font-size:17px'><b>{esc(e.title)}</b></span><br>"
                          + (f"<a style='color:#8ab4ff' href='{esc(link)}'>{paper}</a>" if link else paper) + '<br>'
                          + f"<span style='color:#7a7f8c'>{warn}</span>")
        self.math.setHtml(self.card_html(e))
        if self.sender() is self.list:
            self.right.setCurrentIndex(1)
        self.restart()

    def card_html(self, e):
        c = e.card or {}

        def items(key):
            return ''.join(f'<li>{esc(x)}</li>' for x in c.get(key) or []) or f"<li><i>{tr('lab.modeles.rien', 'rien')}</i></li>"

        settings = ''.join(f'<tr><td><code>{esc(k)}</code></td><td>{esc(v[0])}</td><td>{esc(v[1])}</td></tr>'
                           for k, v in (c.get('settings') or {}).items())
        refused = ''.join(f'<li>{esc(x)}</li>' for x in e.refused)
        return (("<p style='color:#c0392b'><b>" + tr('lab.modeles.refuse_titre', 'Refusé à la lecture : ce fichier n’est pas lancé.')
                 + f'</b></p><ul>{refused}</ul>' if e.refused else '')
                + f"<h3>{tr('lab.modeles.reprend', 'Ce que le code reprend des maths')}</h3><ul>{items('implements')}</ul>"
                + f"<h3>{tr('lab.modeles.laisse', 'Ce qu’il laisse de côté')}</h3><ul>{items('left_out')}</ul>"
                + f"<h3>{tr('lab.modeles.ecarts', 'Où il s’écarte de l’article')}</h3><ul>{items('deviations')}</ul>"
                + f"<h3>{tr('lab.modeles.reglages', 'Les réglages, chacun avec sa source')}</h3><table cellpadding='3'>{settings}</table>"
                + f"<p><b>{tr('lab.modeles.depart', 'Départ')} :</b> {esc(c.get('start', ''))}<br>"
                + f"<b>{tr('lab.modeles.ecrit_par', 'Écrit par')} :</b> {esc(c.get('written_by', ''))}<br>"
                + f"<b>{tr('lab.modeles.fichier', 'Fichier')} :</b> {esc(e.path.relative_to(ROOT).as_posix())}</p>")

    def without(self):
        parts = getattr(getattr(self, 'live_settings', None), 'parts', {})
        return [n for n, b in parts.items() if not b.isChecked()]

    def restart(self):
        clear(self.one_holder)
        self.one_panel = None
        e = self.entry()
        if e is None or e.cls is None:
            self.one_holder.addWidget(QLabel(tr('lab.modeles.pas_lance', 'Ce fichier n’est pas lancé (voir la fiche).')))
            return
        self.one_panel = ModelPanel(e, self.seed.value(), self.toggles.states, self.opts, without=self.without())
        self.one_panel.extracting = self.dish_b.isChecked()
        self.one_panel.picked.connect(lambda run, payload, e=e: (self.facts.setText(
            send_to_dish(e, run, payload, self.seed.value(), self.opts, self.without(), self.entries)), self.dish_b.setChecked(False)))
        self.one_holder.addWidget(self.one_panel, 1)

    def toggle(self):
        self.playing = not self.playing
        self.play_b.setText(tr('lab.modeles.pause', 'Pause') if self.playing else tr('lab.modeles.reprendre', 'Reprendre'))

    def tick(self):
        if not self.playing:
            return
        k = self.right.currentIndex()
        if k == 1 and self.one_panel is not None:
            self.one_panel.advance()
            self.one_panel.draw()
            r = next(iter(self.one_panel.runs.values()), None)
            if r is not None:
                total = r.total()
                change = (total / r.total0 - 1) if r.total0 else 0.0
                self.facts.setText(tr('lab.modeles.faits', 'Pas {n} · matière totale {total:.4g} ({change:+.2e} depuis le départ)').format(
                    n=r.step_n, total=total, change=change))
        elif k == 0:
            for p in self.panels:
                p.advance()
                p.draw()
        elif k == 2:
            self.shared.advance()
            self.shared.draw()

    # ---------- the checker and GitHub
    def check(self):
        e = self.entry()
        if e is None or e.atelier or (self.checker is not None and self.checker.state() != QProcess.ProcessState.NotRunning):
            return
        self.check_out.setPlainText(tr('lab.modeles.verif_en_cours', 'Le vérificateur lit le fichier, puis le lance… (une minute environ)') + '\n')
        self.checker = QProcess(self)
        self.checker.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.checker.setWorkingDirectory(str(FOLDER))
        self.checker.readyRead.connect(lambda: self.check_out.appendPlainText(
            bytes(self.checker.readAll()).decode('utf-8', 'replace').rstrip('\n')))
        out = ModelsHome.data() / 'verifications_modeles'
        out.mkdir(parents=True, exist_ok=True)
        self.checker.start(sys.executable, [str(FOLDER / 'check_model.py'), e.path.name, '--size', '32', '--steps', '120',
                                            '--seeds', '2', '--out', str(out / e.path.stem)])

    def correct(self):
        e = self.entry()
        if e is None:
            return
        try:
            p = json.loads((ROOT / 'langs' / 'projet.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            p = {}
        repo, branch = p.get('repo', ''), p.get('branch', 'main')
        rel = e.path.relative_to(ROOT).as_posix()
        if not repo or repo.startswith('OWNER/'):
            self.fix_note.setText(tr('lab.modeles.depot_absent', 'L’adresse GitHub du projet n’est pas encore remplie '
                                                                '(langs/projet.json). Le fichier est ici : modeles/{name}').format(name=e.path.name)
                                  if not e.atelier else rel)
            return
        QDesktopServices.openUrl(QUrl(f'https://github.com/{repo}/edit/{branch}/{rel}'))
        self.fix_note.setText(tr('lab.modeles.github_ouvert', 'GitHub s’ouvre sur le fichier. Votre changement deviendra une demande '
                                                             'de fusion ; le vérificateur la contrôle avant toute relecture.'))

    def closeEvent(self, ev):
        self.timer.stop()
        for w in list(self.separate):
            w.close()
        if self.checker is not None:
            self.checker.kill()
        super().closeEvent(ev)
