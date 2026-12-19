"""Speed and path (kit 'vitesse', dev kit 1.2.2, for kit 1.25.6): the first worked example of the build-on-top guide
(devkit/BUILD_ON_TOP.md, step 1). A tool that runs a world of its own.

One glider of the catalogue runs alone in the lab's reference setting (a cube of 32, its world's time step: the same
as the first column of the robustness test, robustesse.Setting). Every look (5 steps times the world's F) its centre is
followed across the wrapped edges; shown: how far it has gone, its speed, how straight its path is, its matter. The 3D
view is the Atelier's Regard. Saved in <data folder>/vitesse/: the series (serie.csv), the kept moments.

What it shows a builder, in about 150 lines: TOOL and make(main); a QThread that steps a world from an entry of the
catalogue; Regard (start, set_series, feed); running() for the strip; stop_all(). The engine is used, never changed.
Nothing here is declared alive.
"""
import json
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QThread, QTimer
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout, QWidget

try:
    from primordial.i18n import chosen as _chosen
except ImportError:                                   # an older kit: French
    def _chosen():
        return 'fr'


def L(fr, en):
    return fr if _chosen() == 'fr' else en


TOOL = dict(key='vitesse', prise='planeur', nom=L('Vitesse et chemin', 'Speed and path'),
            quoi=L('Un planeur seul : sa vitesse, son chemin, sa droiture (exemple du kit de développement)',
                   'One glider alone: its speed, its path, how straight it goes (a dev kit example)'))

SERIES = [('distance', L('distance parcourue (cases)', 'distance travelled (cells)'), False),
          ('vitesse', L('vitesse (cases par 100 pas)', 'speed (cells per 100 steps)'), False),
          ('droiture', L('droiture (1 : tout droit)', 'straightness (1: straight on)'), False),
          ('matiere', L('matière', 'matter'), False)]


def measures(rows, matter):
    """From the path rows [step, x, y, z] (in cells, followed across the edges): the distance from the start, the speed
    over the last tenth of the path, and the straightness (the distance from the start over the length walked)."""
    p = np.array([r[1:4] for r in rows], float)
    t = np.array([r[0] for r in rows], float)
    gone = float(np.linalg.norm(p[-1] - p[0]))
    walked = float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()) if len(p) > 1 else 0.
    k = max(1, len(p) // 10)
    dt = t[-1] - t[-1 - k] if len(p) > k else 0.
    speed = float(np.linalg.norm(p[-1] - p[-1 - k])) / dt * 100 if dt > 0 else 0.
    return dict(distance=round(gone, 3), vitesse=round(speed, 3), droiture=round(gone / walked, 4) if walked > 1e-9 else 0.,
                matiere=round(matter, 6))


class Run(QThread):
    def __init__(self, code, steps, folder, look):
        super().__init__()
        self.code, self.steps, self.folder, self.look = code, steps, folder, look
        self.stop, self.paused, self.t, self.ms, self.last, self.error = False, False, 0, None, None, None

    def run(self):
        try:
            from primordial import robustesse as R, tournoi as T
            from primordial.app.regard import level_of
            s = R.Setting(T.entry_of(self.code), 'ref')            # the lab's reference setting
            s.end = self.steps
            k = 1
            while (self.folder / f'{self.code}_{k:03d}').exists():
                k += 1
            d = self.folder / f'{self.code}_{k:03d}'
            d.mkdir(parents=True)
            self.look.start(f'{self.code} · ' + L('vitesse et chemin', 'speed and path'), d, every=100)
            csv = open(d / 'serie.csv', 'w', encoding='utf-8')
            csv.write('pas,' + ','.join(k for k, _, _ in SERIES) + '\n')
            t0, seen = time.time(), 0
            while not self.stop and not s.done():
                if self.paused:
                    time.sleep(.1)
                    continue
                s.advance(s.t / s.F + 5)                            # five reference steps at a time
                self.t, self.ms = s.t, (time.time() - t0) * 1000 / max(s.t, 1)
                if len(s.rows) > seen:                              # a new look at the path
                    seen = len(s.rows)
                    self.last = measures(s.rows, float(s.u.A.sum()))
                    csv.write(f'{s.t},' + ','.join(str(self.last[k]) for k, _, _ in SERIES) + '\n')
                    self.look.feed(s.t, rgba=s.u.rgba(level_of(s.u.A.sum(0)), show=self.look.view()), measures=self.last)
            csv.close()
            (d / 'reglages.json').write_text(json.dumps(dict(format='vitesse/1', code=self.code, pas=s.t, fin=self.last),
                                                        ensure_ascii=False, indent=1), encoding='utf-8')
            self.folder_done = d
        except Exception as e:                                     # said, never a crash
            self.error = f'{type(e).__name__}: {e}'


class Panel(QWidget):
    def __init__(self, main):
        super().__init__()
        from primordial.app.regard import Regard
        from primordial.espace_ouvert import gliders
        self.main, self.run_ = main, None
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        note = QLabel(L('<b>Vitesse et chemin</b><br>Un planeur du catalogue, seul dans le réglage de référence du labo (un cube '
                        'de 32). Exemple du kit de développement : voir devkit/BUILD_ON_TOP.md, étape 1.',
                        '<b>Speed and path</b><br>A glider of the catalogue, alone in the lab\'s reference setting (a cube '
                        'of 32). A dev kit example: see devkit/BUILD_ON_TOP.md, step 1.'))
        note.setWordWrap(True)
        left.addWidget(note)
        self.glider = QComboBox()
        for code, name in gliders():
            self.glider.addItem(f'{name} ({code})', code)
        self.steps = QSpinBox()
        self.steps.setRange(100, 20000)
        self.steps.setSingleStep(500)
        self.steps.setValue(1500)
        for label, w in ((L('Le planeur', 'The glider'), self.glider), (L('Pas', 'Steps'), self.steps)):
            left.addWidget(QLabel(label))
            left.addWidget(w)
        self.go = QPushButton(L('Lancer', 'Start'))
        self.go.clicked.connect(self.toggle)
        left.addWidget(self.go)
        self.say = QLabel()
        self.say.setWordWrap(True)
        left.addWidget(self.say)
        left.addStretch(1)
        box = QWidget()
        box.setLayout(left)
        box.setMaximumWidth(360)
        lay.addWidget(box)
        self.look = Regard()
        self.look.set_series(SERIES)
        self.look.start(L('Choisissez un planeur, puis Lancer.', 'Choose a glider, then Start.'))
        lay.addWidget(self.look, 1)
        self.timer = QTimer(self, interval=500)
        self.timer.timeout.connect(self.tick)
        self.timer.start()

    def folder(self):
        return Path(self.main.data_folder()) / 'vitesse'

    def toggle(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            return
        self.folder().mkdir(parents=True, exist_ok=True)
        self.run_ = Run(self.glider.currentData(), self.steps.value(), self.folder(), self.look)
        self.main.with_workers(self.run_)
        self.run_.start()
        self.go.setText(L('Arrêter', 'Stop'))

    def tick(self):
        r = self.run_
        if r is None:
            return
        if r.error:
            self.say.setText(r.error)
        elif r.last:
            m = r.last
            self.say.setText(L(f"pas {r.t} · {m['distance']:.1f} cases · vitesse {m['vitesse']:.2f} · droiture {m['droiture']:.3f}",
                               f"step {r.t} · {m['distance']:.1f} cells · speed {m['vitesse']:.2f} · straightness {m['droiture']:.3f}"))
        if not r.isRunning():
            self.go.setText(L('Lancer', 'Start'))

    def running(self):
        r = self.run_
        if r is None or not r.isRunning():
            return []
        return [(L('Vitesse : ', 'Speed: ') + r.code, r.t, r.ms, r.paused, lambda: setattr(r, 'paused', not r.paused), None,
                 dict(grab=self.look.newest_picture, progress=r.t / max(r.steps, 1), actions=[(L('Arrêter', 'Stop'), lambda: setattr(r, 'stop', True))]))]

    def stop_all(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            self.run_.wait(30000)
        self.look.stop()


def make(main):
    return Panel(main)
