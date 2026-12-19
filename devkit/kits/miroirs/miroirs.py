"""Mirrors (kit 'miroirs', dev kit 1.2.1, for kit 1.25.1): a glider and its exact mirror image, sent at each other.

The engine treats a world and its mirror image alike (its kernels have no left or right), so a glider and its mirror
image, placed symmetrically about a plane, stay each other's reflection: where they meet, each behaves as if it met
a perfect mirror wall (reflection). Shift one sideways and the meeting is glancing; put a slab of matter in the plane
and both must cross it (refraction, absorption, a mess). The cube's faces join, so they meet again across them.

How a run is set up (all from the glider's own Study 10 start, settings and seed, mutation off):
  1. its heading: the ball runs alone for 300 steps in Study 10's cube of 32; the axis it goes furthest along is the
     mirror's axis;
  2. the glider is placed `gap` / 2 cells before the mirror plane, heading for it; its mirror image is the same
     field reflected across the plane, shifted sideways by `offset` cells (0: a perfect mirror);
  3. optional: a slab of matter in the plane, `thickness` cells thick, `density` matter a cell (the same rule).
Measured as it goes: the bodies (pieces of at least 20 cells above 0.1), the largest, the matter (conserved), and how
far the world is from its own mirror image (0: perfect reflection; a shift or a slab breaks it on purpose).
Saved in <data folder>/miroirs/: the start (npz), the settings (json), the series (csv), and the video if asked.
PROPOSALS: every number here. Nothing here is declared alive.
"""
import json
import math
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QThread, Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QSpinBox, QVBoxLayout, QWidget)

def L(fr, en):
    """The kit's own words: French when the Atelier is in French, else English (an add-on is not in the catalogue)."""
    try:
        from primordial.i18n import chosen
        return fr if str(chosen()).startswith('fr') else en
    except Exception:
        return fr


TOOL = dict(key='miroirs', nom=L('Miroirs', 'Mirrors'),
            quoi=L('Un planeur et son image dans un miroir, lancés l’un vers l’autre : reflet, réfraction, traversée',
                   'A glider and its mirror image, sent at each other: reflection, refraction, crossing'))


# ---------- the world
def heading(entry, steps=300):
    """The unit vector a glider's ball travels along, alone, in Study 10's cube of 32 (robustesse.Setting)."""
    from primordial import robustesse as R
    s = R.Setting(entry, 'ref')
    s.end = steps
    s.advance(steps)
    d = np.array(s.rows[-1][1:4]) - np.array(s.rows[0][1:4])
    n = float(np.linalg.norm(d))
    return d / n if n > 1e-6 else np.array([1., 0., 0.]), n


def place(field, n, centre):
    """A (C, m, m, m) field put into a wrapped (C, n, n, n) cube, its middle at `centre` (cells)."""
    C, m = field.shape[0], field.shape[1]
    out = np.zeros((C, n, n, n))
    out[:, :m, :m, :m] = field
    shift = [int(round(c - m / 2)) for c in centre]
    return np.roll(out, shift, axis=(1, 2, 3))


def mirrored(A, axis):
    """The world reflected across the plane through the cube's middle, perpendicular to `axis` (0, 1 or 2)."""
    return np.flip(A, axis=axis + 1)


def build(entry, n=96, gap=40, offset=0, thickness=0, density=.05, head=None):
    """(universe, start matter A, info) of a mirror world."""
    from primordial import tournoi as T
    from primordial import univers3d as U
    from primordial.bases import universe
    from primordial.espace_ouvert import _ball
    from primordial.robustesse import parts
    settings, seed, channels, emptied = parts(entry)
    s = U.from_json(dict(settings, rate=0.))
    s['murs'] = [0, 0, 0]
    cfg = T.BALL
    ball = _ball(int(cfg['ball_cells']), float(cfg['ball_matter']), channels, int(cfg['n_rand']), seed, emptied)
    h, run = head if head is not None else heading(entry)
    axis = int(np.argmax(np.abs(h)))
    sign = 1. if h[axis] >= 0 else -1.
    mid = (n - 1) / 2
    centre = [mid, mid, mid]
    centre[axis] = mid - sign * gap / 2                       # before the plane, heading for it
    A = place(ball, n, centre)
    B = mirrored(A, axis)
    if offset:
        side = (axis + 1) % 3
        B = np.roll(B, int(offset), axis=side + 1)
    W = A + B
    if thickness > 0 and density > 0:                        # a slab of matter in the mirror plane, smooth edges
        x = np.arange(n) - mid
        prof = 1. / (1. + np.exp((np.abs(x) - thickness / 2) / .8))
        shape = [1, 1, 1]
        shape[axis] = n
        slab = np.broadcast_to(prof.reshape(shape), (n, n, n)).copy()
        slab *= density * thickness * n * n / max(slab.sum(), 1e-12)
        k = [c for c in range(W.shape[0]) if c not in emptied] or [0]
        for c in k:
            W[c] += slab / len(k)
    u = universe(s, n=n, channels=W.shape[0])
    u.A[:] = W
    u.G[:] = 0
    info = dict(axe=axis, sens=sign, cap=[round(float(v), 3) for v in h], course_seule=round(float(run), 2), cote=n, ecart=gap,
                decalage=offset, epaisseur=thickness, densite=density)
    return u, W, info


def measure(u, axis):
    from primordial import corps
    A = u.A
    T = A.sum(0)
    lab = corps.label(T > corps.THR)
    cells = np.bincount(lab.ravel())
    cells[0] = 0
    asym = float(np.abs(A - mirrored(A, axis)).sum() / max(float(A.sum()), 1e-12) / 2)
    return dict(corps=int((cells >= corps.MIN_CELLS).sum()), plus_grand=int(cells.max()) if len(cells) else 0,
                matiere=float(T.sum()), asymetrie=round(asym, 6))


class Run(QThread):
    def __init__(self, source, how, folder, video=None):
        super().__init__()
        self.source, self.how, self.folder, self.video = source, how, folder, video
        self.stop, self.paused, self.t, self.ms, self.last, self.image, self.error, self.done_path = False, False, 0, None, {}, None, None, None
        self.steps = int(how.get('steps', 3000))
        self.phase = ''

    def run(self):
        try:
            from primordial import films as F
            from primordial.app.apercu import to_image
            from primordial.app.travaux import frame, free, plain, SIZES
            self.phase = 'cap'
            u, W, info = build(self.source['entree'], self.how['n'], self.how['gap'], self.how['offset'], self.how['thickness'], self.how['density'])
            self.info, axis = info, info['axe']
            base = Path(self.folder)
            base.mkdir(parents=True, exist_ok=True)
            k = 1
            while (base / f"miroir_{plain(self.source['code'])}_{k:03d}").exists():
                k += 1
            d = base / f"miroir_{plain(self.source['code'])}_{k:03d}"
            d.mkdir()
            self.done_path = d
            np.savez_compressed(d / 'depart.npz', A=W)
            (d / 'reglages.json').write_text(json.dumps(dict(format='miroir/1', nom=self.source['nom'], code=self.source['code'],
                                                             entree=self.source['entree'], **info), ensure_ascii=False, indent=1), encoding='utf-8')
            csv = open(d / 'serie.csv', 'w', encoding='utf-8')
            csv.write('pas,corps,plus_grand,matiere,asymetrie\n')
            enc = None
            if self.video:
                Wv, Hv, mb = SIZES[self.video['size']]
                enc = F.Encoder(free(d, 'video', '.mp4'), Wv, Hv, 30, seconds=self.steps / 10 / 30, mb=mb)
            self.phase = 'run'
            t0 = time.time()
            for t in range(self.steps + 1):
                while self.paused and not self.stop:
                    time.sleep(.2)
                if self.stop:
                    break
                if t:
                    u.step()
                self.t = t
                self.ms = (time.time() - t0) * 1000 / max(t, 1)
                if t % 10 == 0:
                    self.last = measure(u, axis)
                    csv.write(f"{t},{self.last['corps']},{self.last['plus_grand']},{self.last['matiere']:.9g},{self.last['asymetrie']}\n")
                    Tm = u.A.sum(0)
                    level = max(float(np.percentile(Tm[Tm > 1e-3], 99)) if (Tm > 1e-3).any() else 1., 1e-6)
                    yaw = .6 + 2 * math.pi * t / 1200.
                    rgb = F.volume_picture(u.rgba(level=level, show=self.how.get('colour', 'canaux')), 260, yaw=yaw, zoom=1.)
                    self.image = to_image(rgb)
                    if enc is not None:
                        enc.add(frame(rgb, enc.w, enc.h, f"{self.source['nom']} · " + L('miroir', 'mirror'), self.video.get('by'),
                                      L(f"pas {t} · {self.last['corps']} corps", f"step {t} · {self.last['corps']} bodies")))
            csv.close()
            if enc is not None:
                self.video_path = enc.close()
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'


# ---------- the tab
class Panel(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main, self.run_ = main, None
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        note = QLabel(L('<b>Miroirs</b><br>Un planeur et son image exacte dans un miroir, lancés l’un vers l’autre. Le moteur '
                      'traite un monde et son reflet de la même façon : à la rencontre, chacun se comporte comme devant un '
                      'mur-miroir parfait. Décalez-en un, ou mettez une couche de matière entre eux, pour casser la symétrie.',
                      '<b>Mirrors</b><br>A glider and its exact mirror image, sent at each other. The engine treats a world '
                      'and its reflection alike: where they meet, each behaves as if it met a perfect mirror wall. Shift one, '
                      'or put a slab of matter between them, to break the symmetry.'))
        note.setWordWrap(True)
        left.addWidget(note)
        form = QFormLayout()
        self.glider = QComboBox()
        from primordial.espace_ouvert import gliders
        for code, name in gliders():
            self.glider.addItem(f'{name} ({code})', ('code', code))
        kit = Path(__file__).resolve().parent.parent.parent
        reg = kit / 'pistes' / 'pistes.json'
        if reg.exists():
            for lead in json.loads(reg.read_text(encoding='utf-8')).get('pistes', []):    # not « L »: that is the words
                if lead.get('statut') == 'en cours' and 'rencontre' not in lead:
                    self.glider.addItem(f"{lead['id']} · {lead.get('nom', '')}", ('piste', lead['id']))
        self.side = QComboBox()
        for n in (64, 80, 96, 128):
            self.side.addItem(L(f'cube de {n}', f'cube of {n}'), n)
        self.side.setCurrentIndex(2)
        self.gap = QSpinBox()
        self.gap.setRange(16, 120)
        self.gap.setValue(40)
        self.gap.setSuffix(L(' cases', ' cells'))
        self.offset = QSpinBox()
        self.offset.setRange(0, 40)
        self.offset.setSuffix(L(' cases', ' cells'))
        self.thick = QSpinBox()
        self.thick.setRange(0, 30)
        self.thick.setSuffix(L(' cases', ' cells'))
        self.density = QDoubleSpinBox()
        self.density.setRange(0., 2.)
        self.density.setDecimals(3)
        self.density.setValue(.05)
        self.steps = QSpinBox()
        self.steps.setRange(100, 100000)
        self.steps.setSingleStep(500)
        self.steps.setValue(3000)
        self.colour = QComboBox()
        for k, text in (('canaux', L('canaux', 'channels')), ('energie', L('énergie', 'energy')), ('rotation', 'rotation'), ('mouvement', L('mouvement', 'movement'))):
            self.colour.addItem(text, k)
        self.record = QCheckBox(L('Enregistrer une vidéo (Discord, 720p)', 'Record a video (Discord, 720p)'))
        self.by = QLineEdit(main.setting('pseudo', '') if hasattr(main, 'setting') else '')
        for label, w in ((L('Le planeur', 'The glider'), self.glider), (L('Le monde', 'The world'), self.side), (L('Écart au départ', 'Gap at the start'), self.gap),
                         (L('Décalage du reflet (0 : miroir parfait)', 'Shift of the reflection (0: a perfect mirror)'), self.offset),
                         (L('Couche de matière dans le miroir', 'Slab of matter in the mirror'), self.thick),
                         (L('Matière par case de la couche', 'Matter a cell in the slab'), self.density), (L('Pas', 'Steps'), self.steps),
                         (L('Couleurs', 'Colours'), self.colour), ('', self.record), (L('Votre nom sur la vidéo', 'Your name on the video'), self.by)):
            form.addRow(label, w)
        left.addLayout(form)
        row = QHBoxLayout()
        self.go = QPushButton(L('Lancer', 'Start'))
        self.go.clicked.connect(self.toggle)
        folder = QPushButton(L('Le dossier', 'The folder'))
        folder.clicked.connect(lambda: main.folder_of(self.folder()))
        row.addWidget(self.go)
        row.addWidget(folder)
        left.addLayout(row)
        self.say = QLabel()
        self.say.setWordWrap(True)
        left.addWidget(self.say)
        left.addStretch(1)
        lay.addLayout(left, 1)
        self.picture = QLabel(L('Choisissez un planeur, puis Lancer.', 'Choose a glider, then Start.'))
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.picture.setMinimumSize(320, 320)
        self.picture.setStyleSheet('background:#0b0e14;border-radius:8px;color:#9aa5ad')
        lay.addWidget(self.picture, 2)
        self.timer = QTimer(self, interval=300)
        self.timer.timeout.connect(self.tick)
        self.timer.start()

    def folder(self):
        return self.main.data_folder() / 'miroirs'

    def source(self):
        from primordial import films as F
        kind, code = self.glider.currentData()
        kit = Path(__file__).resolve().parent.parent.parent
        return F.source_code(code) if kind == 'code' else F.source_lead(kit / 'pistes' / code)

    def toggle(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            return
        how = dict(n=self.side.currentData(), gap=self.gap.value(), offset=self.offset.value(), thickness=self.thick.value(),
                   density=self.density.value(), steps=self.steps.value(), colour=self.colour.currentData())
        video = dict(size='discord', by=self.by.text().strip() or None) if self.record.isChecked() else None
        self.run_ = Run(self.source(), how, self.folder(), video)
        self.main.with_workers(self.run_)
        self.run_.start()
        self.go.setText(L('Arrêter', 'Stop'))

    def tick(self):
        r = self.run_
        if r is None:
            return
        if r.image is not None and self.picture.property('img') != id(r.image):
            self.picture.setProperty('img', id(r.image))
            side = max(min(self.picture.width(), self.picture.height()) - 8, 100)
            self.picture.setPixmap(QPixmap.fromImage(r.image).scaled(side, side, Qt.AspectRatioMode.KeepAspectRatio,
                                                                     Qt.TransformationMode.SmoothTransformation))
        if r.phase == 'cap':
            self.say.setText(L('Le planeur court seul 300 pas pour trouver son cap…', 'The glider runs alone for 300 steps to find its heading…'))
        elif r.last:
            m = r.last
            self.say.setText(L(f"pas {r.t} / {r.steps} · {m['corps']} corps · le plus grand {m['plus_grand']} cases · "
                               f"matière {m['matiere']:.4f} · écart à son reflet {m['asymetrie']:.2e}",
                               f"step {r.t} / {r.steps} · {m['corps']} bodies · the largest {m['plus_grand']} cells · "
                               f"matter {m['matiere']:.4f} · distance from its reflection {m['asymetrie']:.2e}"))
        if not r.isRunning():
            self.go.setText(L('Lancer', 'Start'))
            if r.error:
                self.say.setText(L('Arrêté : ', 'Stopped: ') + r.error)
            elif r.done_path:
                self.say.setText(self.say.text() + L(' · gardé dans ', ' · kept in ') + str(r.done_path))
            self.run_ = None if r.error or r.done_path is None else r
            if self.run_ is r:
                self.run_ = None

    def running(self):
        r = self.run_
        if r and r.isRunning():
            return [(L('Miroir : ', 'Mirror: ') + r.source['nom'], r.t, r.ms, r.paused, lambda: setattr(r, 'paused', not r.paused), lambda: None,
                     dict(progress=r.t / max(r.steps, 1), actions=[(L('Arrêter', 'Stop'), lambda: setattr(r, 'stop', True)),
                                                                    (L('Le dossier', 'The folder'), lambda: self.main.folder_of(self.folder()))]))]
        return []

    def stop_all(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            self.run_.wait(30000)


def make(main):
    return Panel(main)
