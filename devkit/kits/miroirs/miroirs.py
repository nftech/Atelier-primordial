"""Mirrors (kit 'miroirs', dev kit 1.2.2, for kit 1.25.2): a glider and its exact mirror image, sent at each other.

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
Seen with the Atelier's Regard (app/regard.py): the 3D view follows the matter, the mirror plane (and the slab) is
drawn in it and on the three flat views of the whole cube, the curves show the measures, and the moment the number of
bodies changes (they meet, merge, split) is marked in purple. A small copy of the picture is kept every 50 steps, to go
back with the slider, even after the run (« Look at a past run »).
Saved in <data folder>/miroirs/: the start (npz), the settings (json), the series (csv), the moments, the video if asked.
PROPOSALS: every number here. Nothing here is declared alive.
"""
import json
import math
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QThread, QTimer
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
                               QLineEdit, QPushButton, QSpinBox, QVBoxLayout, QWidget)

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


SERIES = [('corps', L('corps', 'bodies'), False), ('plus_grand', L('le plus grand (cases)', 'the largest (cells)'), False),
          ('asymetrie', L('écart à son reflet', 'distance from its reflection'), True), ('matiere', L('matière', 'matter'), False)]


def events_of(before, now, perfect):
    """What happened between two measures: the number of bodies changed, or a perfect mirror stopped being one."""
    out = []
    if before and before['corps'] != now['corps']:
        out.append(L(f"{before['corps']} → {now['corps']} corps", f"{before['corps']} → {now['corps']} bodies"))
    if perfect and before and before['asymetrie'] < 1e-6 <= now['asymetrie']:
        out.append(L('la symétrie se casse', 'the symmetry breaks'))
    return out


class Run(QThread):
    def __init__(self, source, how, folder, video=None, look=None):
        super().__init__()
        self.source, self.how, self.folder, self.video, self.look = source, how, folder, video, look
        self.stop, self.paused, self.t, self.ms, self.last, self.image, self.error, self.done_path = False, False, 0, None, {}, None, None, None
        self.steps = int(how.get('steps', 3000))
        self.phase = ''

    def run(self):
        try:
            from primordial import films as F
            from primordial.app.regard import framed, level_of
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
            n, perfect = info['cote'], not self.how['offset'] and not self.how['thickness']
            if self.look is not None:
                self.look.start(f"{self.source['nom']} · " + L('miroir', 'mirror'), d, every=50)
                self.look.set_marks([dict(axis=axis, at=(n - 1) / 2, width=self.how['thickness'], label=L('miroir', 'mirror'))])
            self.events = []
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
                    before, self.last = self.last, measure(u, axis)
                    happened = events_of(before, self.last, perfect)
                    self.events += [(t, e) for e in happened]
                    csv.write(f"{t},{self.last['corps']},{self.last['plus_grand']},{self.last['matiere']:.9g},{self.last['asymetrie']}\n")
                    level = level_of(u.A.sum(0))
                    show = self.look.view() if self.look is not None else self.how.get('colour', 'canaux')
                    vol = u.rgba(level=level, show=show)
                    if self.look is not None:
                        self.look.feed(t, rgba=vol, measures=self.last, events=happened)
                    if enc is not None:
                        yaw = .6 + 2 * math.pi * t / 1200.
                        rgb = F.volume_picture(framed(vol)[0], 360, yaw=yaw, zoom=1.)
                        enc.add(frame(rgb, enc.w, enc.h, f"{self.source['nom']} · " + L('miroir', 'mirror'), self.video.get('by'),
                                      L(f"pas {t} · {self.last['corps']} corps", f"step {t} · {self.last['corps']} bodies")
                                      + (' · ' + ' · '.join(happened) if happened else '')))
            if self.events:
                (d / 'evenements.txt').write_text(''.join(f'{t}\t{e}\n' for t, e in self.events), encoding='utf-8')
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
        self.record = QCheckBox(L('Enregistrer une vidéo', 'Record a video'))
        self.size = QComboBox()
        from primordial.app.travaux import size_names
        for k, text in size_names():
            self.size.addItem(text, k)
        self.by = QLineEdit(main.setting('pseudo', '') if hasattr(main, 'setting') else '')
        for label, w in ((L('Le planeur', 'The glider'), self.glider), (L('Le monde', 'The world'), self.side), (L('Écart au départ', 'Gap at the start'), self.gap),
                         (L('Décalage du reflet (0 : miroir parfait)', 'Shift of the reflection (0: a perfect mirror)'), self.offset),
                         (L('Couche de matière dans le miroir', 'Slab of matter in the mirror'), self.thick),
                         (L('Matière par case de la couche', 'Matter a cell in the slab'), self.density), (L('Pas', 'Steps'), self.steps),
                         ('', self.record), (L('Taille de la vidéo', 'Video size'), self.size), (L('Votre nom sur la vidéo', 'Your name on the video'), self.by)):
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
        past = QPushButton(L('Regarder une course passée…', 'Look at a past run…'))
        past.setToolTip(L('Ses moments gardés et ses courbes, avec le curseur', 'Its kept moments and its curves, with the slider'))
        past.clicked.connect(self.look_past)
        left.addWidget(past)
        how = QLabel(L('<small>Vue 3D : glisser pour tourner, molette pour s’approcher, double clic pour recadrer. '
                       'Les vues plates montrent tout le cube vu à travers ; le cadre bleu est la partie montrée en 3D ; '
                       'le trait jaune, le miroir. En violet : le nombre de corps change.</small>',
                       '<small>3D view: drag to turn, wheel to come closer, double click to frame again. The flat views '
                       'show the whole cube seen through; the blue frame is the part shown in 3D; the yellow line, the mirror. '
                       'In purple: the number of bodies changes.</small>'))
        how.setWordWrap(True)
        how.setStyleSheet('color:#9aa5ad')
        left.addWidget(how)
        self.say = QLabel()
        self.say.setWordWrap(True)
        left.addWidget(self.say)
        left.addStretch(1)
        box = QWidget()
        box.setLayout(left)
        box.setMaximumWidth(460)
        lay.addWidget(box, 0)
        from primordial.app.regard import Regard
        self.look = Regard()
        self.look.set_series(SERIES)
        self.look.start(L('Choisissez un planeur, puis Lancer.', 'Choose a glider, then Start.'))
        lay.addWidget(self.look, 1)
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
                   density=self.density.value(), steps=self.steps.value())
        video = dict(size=self.size.currentData(), by=self.by.text().strip() or None) if self.record.isChecked() else None
        self.run_ = Run(self.source(), how, self.folder(), video, self.look)
        self.main.with_workers(self.run_)
        self.run_.start()
        self.go.setText(L('Arrêter', 'Stop'))

    def look_past(self, folder=None):
        """Show a past run's moments and curves (a folder miroir_*), chosen in a dialog when not given."""
        if not folder:
            self.folder().mkdir(parents=True, exist_ok=True)
            folder = QFileDialog.getExistingDirectory(self, L('Une course passée (dossier miroir_…)', 'A past run (folder miroir_…)'), str(self.folder()))
        if not folder:
            return 0
        folder = Path(folder)
        k = self.look.open(folder, folder.name)
        try:
            info = json.loads((folder / 'reglages.json').read_text(encoding='utf-8'))
            self.look.set_marks([dict(axis=info['axe'], at=(info['cote'] - 1) / 2, width=info.get('epaisseur', 0))])
            self.look.title_text = f"{info.get('nom', folder.name)} · " + L('miroir', 'mirror') + f' ({folder.name})'
        except (OSError, ValueError, KeyError):
            pass
        ev = folder / 'evenements.txt'
        if ev.exists():
            with self.look.lock:
                for line in ev.read_text(encoding='utf-8').splitlines():
                    t, _, e = line.partition('\t')
                    if t.isdigit():
                        self.look.events.append((int(t), e))
        self.say.setText(L(f'{k} moments gardés' if k else 'Aucun moment gardé dans ce dossier', f'{k} kept moments' if k else 'No kept moments in this folder'))
        return k

    def tick(self):
        r = self.run_
        if r is None:
            return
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
            seen = self.look.spotted()
            return [(L('Miroir : ', 'Mirror: ') + r.source['nom'] + (f' · {seen}' if seen else ''), r.t, r.ms, r.paused,
                     lambda: setattr(r, 'paused', not r.paused), lambda: None,
                     dict(progress=r.t / max(r.steps, 1), state='interesting' if seen else None, actions=[(L('Arrêter', 'Stop'), lambda: setattr(r, 'stop', True)),
                                                                    (L('Le dossier', 'The folder'), lambda: self.main.folder_of(self.folder()))]))]
        return []

    def stop_all(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            self.run_.wait(30000)
        self.look.stop()


def make(main):
    return Panel(main)
