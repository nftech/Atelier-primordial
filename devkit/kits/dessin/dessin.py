"""The drawing (kit 'dessin', dev kit 1.2.3, for kit 1.25.8): paint a body as it was drawn, then let the physics
decide what becomes of it.

The drawing (Seb, 19 December 2026): a yellow outline, a purple lattice inside it, a small green piece; beside it the
words lipid vesicle, liposome, polymersome, phospholipids, bacterium. This tool paints it in 3D as a starting world:

  the outline   a closed shell: a ball (a vesicle) or a capsule (a rod with round ends, as a bacterium is drawn);
  the lattice   rods along the three axes, every `spacing` cells, filling the inside;
  the piece     a small ball set in a hole of the lattice, off centre.

Each part is made of one channel of matter (by default three different ones) and can carry its own rule when the
rules chosen have several strains. The cube is fitted to the drawing (machine.side_for), its faces join, and the
sealed engine runs it: nothing is added to the physics, and nothing holds the drawing in place.

Every look: the bodies, whether a membrane is still there (one channel on the surface, another inside:
primordial/organites.py), the organelles, and how much of the matter is still inside the outline that was drawn.

One set of rules says little: « Rules to try » runs the same drawing under several random draws of rules, one after
the other, and ranks them: the ones that keep a membrane first, then by the matter kept inside. A set of rules that
keeps the drawing is a lead to look at closely, not a finding.

Saved in <data folder>/dessin/<run>/: reglages.json, essai_K.csv, resultats.csv, the moments. Words and thresholds
are proposals; nothing here is declared alive.
"""
import json
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QThread, QTimer
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel, QPushButton, QSpinBox,
                               QVBoxLayout, QWidget)

try:
    from primordial.i18n import chosen as _chosen
except ImportError:
    def _chosen():
        return 'fr'


def L(fr, en):
    return fr if _chosen() == 'fr' else en


TOOL = dict(key='dessin', prise='recette', nom=L('Le dessin', 'The drawing'),
            quoi=L('Peindre un corps comme sur le dessin (un contour, un treillis dedans, une petite pièce) et voir ce qu’il devient',
                   'Paint a body as in the drawing (an outline, a lattice inside, a small piece) and see what becomes of it'))
YELLOW, PURPLE, GREEN = (245, 205, 70), (175, 95, 235), (95, 215, 125)      # the drawing's own colours
SERIES = [('dedans', L('matière restée dans le contour (%)', 'matter still inside the outline (%)'), False),
          ('membranes', L('corps à membrane', 'bodies with a membrane'), False), ('organites', L('organites', 'organelles'), False),
          ('corps', L('corps', 'bodies'), False)]


def paint(n, shape='boule', radius=12., thick=2., spacing=6, rod=2., piece=2.5, length=0.):
    """(outline, lattice, piece, hull): four masks (n, n, n) of the drawing, centred. `hull` is everything inside the
    outline's outer face. A capsule is `length` cells longer than a ball, along the first axis."""
    g = np.indices((n, n, n)).astype(float) - (n - 1) / 2
    if shape == 'capsule':
        along = np.clip(np.abs(g[0]) - length / 2, 0, None)
        d = np.sqrt(along ** 2 + g[1] ** 2 + g[2] ** 2)
    else:
        d = np.sqrt((g ** 2).sum(axis=0))
    hull = d < radius
    inside = d < radius - thick
    outline = hull & ~inside
    near = [np.abs(((g[i] + spacing / 2) % spacing) - spacing / 2) < rod / 2 for i in range(3)]
    lattice = inside & ((near[0] & near[1]) | (near[1] & near[2]) | (near[0] & near[2]))
    off = np.array([spacing / 2, spacing * max(1, round((radius - thick) / 2 / spacing)) - spacing / 2, -spacing / 2])
    ball = np.sqrt(((g - off[:, None, None, None]) ** 2).sum(axis=0)) < piece
    bit = ball & inside
    return outline, lattice & ~ball, bit, hull


def extent_of(shape, radius, length):
    return int(np.ceil(2 * radius + (length if shape == 'capsule' else 0)))


def fit_side(shape, radius, length):
    """The content first: the cube for this drawing, with room to move."""
    from primordial import machine
    return machine.side_for(extent_of(shape, radius, length), 1, room=2.)


def start(masks, channels, per_cell=(.6, .6, .6), parts=(0, 1, 2), soft=.6):
    """A (channels, n, n, n): each part's cells filled with `per_cell` of matter in its channel (`parts`: the channel
    of the outline, of the lattice, of the piece), the edges softened a little (matter kept, faces joining)."""
    from primordial.ndimage_lite import ndimage    # scipy.ndimage, or NumPy alone without scipy (1.25.12)
    outline, lattice, bit, _ = masks
    A = np.zeros((channels,) + outline.shape)
    for m, c, v in zip((outline, lattice, bit), parts, per_cell):
        A[c % channels][m] += v
    if soft > 0:
        for c in range(channels):
            before = A[c].sum()
            if before > 0:
                A[c] = ndimage.gaussian_filter(A[c], soft, mode='wrap')
                A[c] *= before / A[c].sum()
    return A


def rules_grid(masks, rules, own_rule=True):
    """G: which rule each cell starts with. One rule a part when there are several and `own_rule`; else rule 0."""
    outline, lattice, bit, _ = masks
    G = np.zeros(outline.shape, np.int32)
    if own_rule and rules > 1:
        G[lattice] = 1 % rules
        G[bit] = 2 % rules
    return G


def make_world(source, n, masks, per_cell, parts, own_rule=True):
    from primordial import nuages as N, univers3d as U
    from primordial.bases import universe
    settings, channels, _emptied, _name = N.rules_of(source)
    s = U.from_json(settings)
    s['murs'] = [0, 0, 0]
    u = universe(s, n=int(n), channels=channels)
    u.A[:] = start(masks, channels, per_cell, parts)
    u.G[:] = rules_grid(masks, len(u.P), own_rule)
    return u


def measures(u, hull):
    from primordial import organites as O
    T = u.A.sum(axis=0)
    m = O.summary(O.inside(T, u.A)[1])
    total = float(T.sum())
    m.update(matiere=total, dedans=round(100 * float(T[hull].sum()) / max(total, 1e-12), 2))
    return m


def colours(A, level, parts, gamma=1.2):
    """The world in the drawing's colours: each channel in the colour of the part it was painted with."""
    C = A.shape[0]
    cols = np.zeros((C, 3))
    used = np.zeros(C)
    for c, col in zip(parts, (YELLOW, PURPLE, GREEN)):
        cols[c % C] += col
        used[c % C] += 1
    cols[used == 0] = (150, 160, 175)
    cols[used > 0] /= used[used > 0][:, None]
    T = A.sum(axis=0)
    light = np.clip(T / level, 0, 1)
    out = np.empty(T.shape + (4,), np.uint8)
    out[..., :3] = np.clip(np.tensordot(A, cols, axes=(0, 0)) / np.maximum(T, 1e-12)[..., None], 0, 255)
    out[..., 3] = light ** gamma * 255
    return out


def cut_open(rgba, T):
    """The picture with the front half hidden (beyond the matter's middle along the third axis): the inside shows."""
    w = T.sum(axis=(0, 1))
    mid = int(round(float((np.arange(len(w)) * w).sum() / max(float(w.sum()), 1e-12))))
    out = rgba.copy()
    out[:, :, mid + 1:, 3] = 0
    return out


def ranked(results):
    """The tries, best first: those that keep a membrane, then by the matter kept inside the outline."""
    return sorted(results, key=lambda r: (-int(r['membranes'] > 0), -r['dedans'], r['essai']))


class Run(QThread):
    def __init__(self, how, folder, look):
        super().__init__()
        self.how, self.folder, self.look = how, folder, look
        self.stop, self.paused, self.t, self.ms, self.error = False, False, 0, None, None
        self.results, self.k, self.now, self.finished = [], 0, '', False
        self.opened = lambda: False

    def one(self, k, source, d, masks):
        from primordial.app.regard import level_of, shrink_rgba
        h = self.how
        u = make_world(source, h['side'], masks, h['per_cell'], h['parts'], h['own_rule'])
        m0, last = float(u.A.sum()), None
        self.now = str(source)
        self.look.start(L(f'Le dessin sous les règles « {source} »', f'The drawing under the rules « {source} »'), d / f'essai_{k + 1:02d}', every=h['every'])
        with open(d / f'essai_{k + 1:02d}.csv', 'w', encoding='utf-8') as f:
            f.write('pas,dedans_pct,corps,membranes,organites,creux,plus_grand,matiere\n')
            t = 0
            while not self.stop:
                if self.paused:
                    time.sleep(.1)
                    continue
                if t % h['every'] == 0 or t == h['steps']:
                    m = last = measures(u, masks[3])
                    f.write(f"{t},{m['dedans']},{m['corps']},{m['membranes']},{m['organites']},{m['creux']},{m['plus_grand']},{m['matiere']:.9g}\n")
                    f.flush()
                    T = u.A.sum(axis=0)
                    view = self.look.view()
                    rgba = colours(u.A, level_of(T), h['parts']) if view == 'dessin' else u.rgba(level_of(T), 1.2, view)
                    if self.opened():
                        rgba = cut_open(rgba, T)
                    self.look.feed(t, rgba=shrink_rgba(rgba), measures={key: m[key] for key, _, _ in SERIES})
                if t >= h['steps']:
                    break
                t0 = time.time()
                u.step()
                t += 1
                dt = (time.time() - t0) * 1000
                self.t, self.ms = t, dt if self.ms is None else .8 * self.ms + .2 * dt
        if self.stop or last is None:
            return None
        return dict(essai=k + 1, regles=str(source), dedans=last['dedans'], membranes=last['membranes'], organites=last['organites'], corps=last['corps'],
                    derive=abs(last['matiere'] / m0 - 1))

    def run(self):
        try:
            h = self.how
            k = 1
            while (self.folder / f'dessin_{k:03d}').exists():
                k += 1
            d = self.folder / f'dessin_{k:03d}'
            d.mkdir(parents=True)
            self.where = d
            (d / 'reglages.json').write_text(json.dumps(dict(format='dessin/1', **h), ensure_ascii=False, indent=1), encoding='utf-8')
            masks = paint(h['side'], h['shape'], h['radius'], h['thick'], h['spacing'], h['rod'], h['piece'], h['length'])
            for i, source in enumerate(h['sources']):
                if self.stop:
                    break
                self.k = i
                r = self.one(i, source, d, masks)
                if r:
                    self.results.append(r)
                    cols = list(r)
                    (d / 'resultats.csv').write_text(','.join(cols) + '\n' + ''.join(','.join(str(x[c]) for c in cols) + '\n' for x in ranked(self.results)),
                                                     encoding='utf-8')
            self.finished = not self.stop
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'


class Panel(QWidget):
    def __init__(self, main):
        super().__init__()
        from primordial.app.regard import VIEWS, Regard
        from primordial.espace_ouvert import gliders
        self.main, self.run_ = main, None
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        note = QLabel(L('<b>Le dessin</b><br>Un contour <span style="color:#f5cd46">jaune</span>, un treillis '
                        '<span style="color:#af5feb">violet</span> dedans, une petite pièce <span style="color:#5fd77d">verte</span> : '
                        'peints en 3D comme point de départ, puis le moteur seul décide. Rien ne tient le dessin en place. '
                        'Essayez-le sous plusieurs règles : celles qui gardent une membrane sont des pistes.',
                        '<b>The drawing</b><br>A <span style="color:#f5cd46">yellow</span> outline, a <span style="color:#af5feb">purple</span> '
                        'lattice inside, a small <span style="color:#5fd77d">green</span> piece: painted in 3D as a start, then the engine '
                        'alone decides. Nothing holds the drawing in place. Try it under several rules: those that keep a membrane are leads.'))
        note.setWordWrap(True)
        left.addWidget(note)
        form = QFormLayout()
        self.shape = QComboBox()
        self.shape.addItem(L('une boule (vésicule)', 'a ball (vesicle)'), 'boule')
        self.shape.addItem(L('une capsule (bactérie)', 'a capsule (bacterium)'), 'capsule')
        self.radius, self.thick, self.rod, self.piece, self.length = (QDoubleSpinBox() for _ in range(5))
        for w, lo, hi, v in ((self.radius, 5, 60, 12), (self.thick, 1, 8, 2), (self.rod, 1, 6, 2), (self.piece, 1, 12, 2.5), (self.length, 0, 120, 12)):
            w.setRange(lo, hi)
            w.setSingleStep(.5)
            w.setValue(v)
        self.spacing = QSpinBox()
        self.spacing.setRange(3, 30)
        self.spacing.setValue(6)
        self.matter = QDoubleSpinBox()
        self.matter.setDecimals(2)
        self.matter.setRange(.05, 5.)
        self.matter.setSingleStep(.1)
        self.matter.setValue(.6)
        self.chans = []
        for default in (0, 1, 2):
            c = QComboBox()
            for i in range(3):
                c.addItem(L(f'canal {i + 1}', f'channel {i + 1}'), i)
            c.setCurrentIndex(default)
            self.chans.append(c)
        self.rules = QComboBox()
        for k in (1, 2, 3):
            self.rules.addItem(L(f'Un tirage au hasard (graine {k}), plusieurs souches', f'A random draw (seed {k}), several strains'), f'tirage:{k}')
        for code, name in gliders():
            self.rules.addItem(L(f'Le monde de {name} ({code})', f'The world of {name} ({code})'), code)
        self.tries = QSpinBox()
        self.tries.setRange(1, 500)
        self.tries.setToolTip(L('1 : les règles choisies. Plus : autant de tirages au hasard, à partir de la graine des règles choisies (ou de 1), classés à la fin',
                                '1: the rules chosen. More: that many random draws, from the seed of the rules chosen (or from 1), ranked at the end'))
        self.own = QCheckBox(L('Une règle par partie (quand il y a plusieurs souches)', 'A rule a part (when there are several strains)'))
        self.own.setChecked(True)
        self.side = QComboBox()
        self.side.addItem(L('cube taillé pour le dessin', 'cube cut for the drawing'), 0)
        for n in (32, 48, 64, 80, 96, 128):
            self.side.addItem(L(f'cube de {n}', f'cube of {n}'), n)
        self.steps, self.every = QSpinBox(), QSpinBox()
        self.steps.setRange(20, 100000)
        self.steps.setSingleStep(50)
        self.steps.setValue(300)
        self.every.setRange(1, 1000)
        self.every.setValue(10)
        for label, w in ((L('Forme', 'Shape'), self.shape), (L('Rayon (cases)', 'Radius (cells)'), self.radius), (L('Longueur en plus (capsule)', 'Extra length (capsule)'), self.length),
                         (L('Épaisseur du contour', 'Thickness of the outline'), self.thick), (L('Pas du treillis', 'Spacing of the lattice'), self.spacing),
                         (L('Épaisseur des barres', 'Thickness of the rods'), self.rod), (L('Rayon de la pièce', 'Radius of the piece'), self.piece),
                         (L('Matière par case', 'Matter per cell'), self.matter),
                         (L('Le contour (jaune)', 'The outline (yellow)'), self.chans[0]), (L('Le treillis (violet)', 'The lattice (purple)'), self.chans[1]),
                         (L('La pièce (verte)', 'The piece (green)'), self.chans[2]),
                         (L('Les règles', 'The rules'), self.rules), (L('Règles à essayer', 'Rules to try'), self.tries),
                         (L('Le monde', 'The world'), self.side), (L('Pas', 'Steps'), self.steps), (L('Un regard tous les … pas', 'A look every … steps'), self.every)):
            form.addRow(label, w)
        left.addLayout(form)
        left.addWidget(self.own)
        self.open = QCheckBox(L('Vue en coupe (la moitié avant cachée : on voit dedans)', 'Cut-open view (the front half hidden: the inside shows)'))
        self.open.setChecked(True)
        self.open.toggled.connect(lambda *_: self.preview())
        left.addWidget(self.open)
        self.fit = QLabel()
        self.fit.setWordWrap(True)
        left.addWidget(self.fit)
        row = QHBoxLayout()
        self.show_b = QPushButton(L('Voir le dessin', 'See the drawing'))
        self.show_b.clicked.connect(self.preview)
        row.addWidget(self.show_b)
        self.go = QPushButton(L('Lancer', 'Start'))
        self.go.clicked.connect(self.toggle)
        row.addWidget(self.go)
        left.addLayout(row)
        left.addStretch(1)
        box = QWidget()
        box.setLayout(left)
        box.setMaximumWidth(420)
        lay.addWidget(box)
        right = QVBoxLayout()
        self.look = Regard()
        self.look.set_views(VIEWS)
        self.look.view_box.insertItem(0, L('comme le dessin', 'as in the drawing'), 'dessin')
        self.look.view_box.setCurrentIndex(0)
        self.look.set_series(SERIES)
        right.addWidget(self.look, 1)
        self.say = QLabel()
        self.say.setWordWrap(True)
        right.addWidget(self.say)
        lay.addLayout(right, 1)
        for w in (self.shape, self.side):
            w.currentIndexChanged.connect(self.sized)
        for w in (self.radius, self.length):
            w.valueChanged.connect(self.sized)
        self.timer = QTimer(self, interval=500)
        self.timer.timeout.connect(self.tick)
        self.timer.start()
        self.sized()
        self.preview()

    def how(self):
        shape = self.shape.currentData()
        first = self.rules.currentData()
        if self.tries.value() > 1:
            k0 = int(first.split(':')[1]) if str(first).startswith('tirage:') else 1
            sources = [f'tirage:{k0 + i}' for i in range(self.tries.value())]
        else:
            sources = [first]
        return dict(shape=shape, radius=self.radius.value(), thick=self.thick.value(), spacing=self.spacing.value(), rod=self.rod.value(),
                    piece=self.piece.value(), length=self.length.value() if shape == 'capsule' else 0.,
                    per_cell=[self.matter.value()] * 3, parts=[c.currentData() for c in self.chans], own_rule=self.own.isChecked(),
                    side=self.side.currentData() or fit_side(shape, self.radius.value(), self.length.value()), sources=sources,
                    steps=self.steps.value(), every=self.every.value())

    def sized(self, *_):
        from primordial import machine
        h = self.how()
        self.length.setEnabled(h['shape'] == 'capsule')
        across = extent_of(h['shape'], h['radius'], h['length'])
        text = L(f"Le dessin fait {across} cases de long : un cube de {h['side']}", f"The drawing is {across} cells long: a cube of {h['side']}")
        if h['side'] < across + 4:
            text += L(' (trop petit : il se toucherait lui-même par les faces)', ' (too small: it would touch itself through the faces)')
        try:
            m = machine.newest(self.main.data_folder())
        except Exception:
            m = None
        if m:
            ms, _ = machine.cost(m, h['side'])
            text += L(f" ; environ {ms:,.0f} ms par pas ici, soit {ms * h['steps'] * len(h['sources']) / 60000:.1f} min en tout",
                      f"; about {ms:,.0f} ms a step here, {ms * h['steps'] * len(h['sources']) / 60000:.1f} min in all")
        self.fit.setText(text + '.')

    def preview(self):
        """The drawing as it will start, before any step."""
        from primordial.app.regard import level_of, shrink_rgba
        if self.run_ and self.run_.isRunning():
            return
        h = self.how()
        masks = paint(h['side'], h['shape'], h['radius'], h['thick'], h['spacing'], h['rod'], h['piece'], h['length'])
        A = start(masks, 3, h['per_cell'], h['parts'])
        self.look.start(L('Le dessin, avant le premier pas', 'The drawing, before the first step'))
        T = A.sum(axis=0)
        rgba = colours(A, level_of(T), h['parts'])
        self.look.feed(0, rgba=shrink_rgba(cut_open(rgba, T) if self.open.isChecked() else rgba))
        self.say.setText(L(f"contour : {int(masks[0].sum())} cases · treillis : {int(masks[1].sum())} · pièce : {int(masks[2].sum())}",
                           f"outline: {int(masks[0].sum())} cells · lattice: {int(masks[1].sum())} · piece: {int(masks[2].sum())}"))

    def toggle(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            return
        folder = Path(self.main.data_folder()) / 'dessin'
        folder.mkdir(parents=True, exist_ok=True)
        self.run_ = Run(self.how(), folder, self.look)
        self.run_.opened = self.open.isChecked
        self.main.with_workers(self.run_)
        self.run_.start()
        self.go.setText(L('Arrêter', 'Stop'))

    def tick(self):
        r = self.run_
        if r is None:
            return
        if r.error:
            self.say.setText(r.error)
        else:
            lines = [L(f"« {x['regles']} » : {x['dedans']:.0f} % dedans, {'membrane' if x['membranes'] else 'pas de membrane'}, {x['organites']} organite(s), {x['corps']} corps",
                       f"« {x['regles']} »: {x['dedans']:.0f} % inside, {'membrane' if x['membranes'] else 'no membrane'}, {x['organites']} organelle(s), {x['corps']} body(ies)")
                     for x in ranked(r.results)[:8]]
            head = L(f"essai {r.k + 1} sur {len(r.how['sources'])}, pas {r.t}", f"try {r.k + 1} of {len(r.how['sources'])}, step {r.t}") if r.isRunning() else \
                L('Fini. Les meilleures règles d’abord :', 'Done. The best rules first:') if r.finished else L('Arrêté.', 'Stopped.')
            self.say.setText(head + ('<br>' + '<br>'.join(lines) if lines else ''))
        if not r.isRunning():
            self.go.setText(L('Lancer', 'Start'))

    def running(self):
        r = self.run_
        if r is None or not r.isRunning():
            return []
        total = len(r.how['sources'])
        done = (r.k + min(1., r.t / max(r.how['steps'], 1))) / total
        return [(L('Dessin : ', 'Drawing: ') + f'{r.now} ({r.k + 1} / {total})', r.t, r.ms, r.paused, lambda: setattr(r, 'paused', not r.paused), None,
                 dict(grab=self.look.newest_picture, progress=min(done, 1.), slow_ok=True, actions=[(L('Arrêter', 'Stop'), lambda: setattr(r, 'stop', True))]))]

    def stop_all(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            self.run_.wait(60000)
        self.look.stop()


def make(main):
    return Panel(main)
