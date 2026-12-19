"""The Clouds tab of the 1.25 window: a huge world started as a diffuse cloud of matter (nuages.py), sized for the
computer it runs on. The memory and the time a step are said before it starts; the views and the series are written
as it goes, in <data folder>/nuages/. Nothing is written over. Nothing here is declared alive."""
import time

import numpy as np

from PySide6.QtCore import QThread, QUrl, Qt
from PySide6.QtGui import QDesktopServices, QImage, QPixmap
from PySide6.QtWidgets import (QComboBox, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel, QPushButton, QSpinBox,
                               QVBoxLayout, QWidget)

from .. import nuages as N
from ..i18n import tr


class Stepper(QThread):
    def __init__(self, how):
        super().__init__()
        self.how, self.run_, self.error, self.stop, self.paused = how, None, None, False, False

    def run(self):
        try:
            self.run_ = N.Run(**self.how)
            self.run_.stop, self.run_.paused = self.stop, self.paused
            while self.run_.t < self.run_.steps and not self.stop:
                if self.paused:
                    time.sleep(.2)
                    continue
                self.run_.step_once()
                if getattr(self.run_, 'save_now', False):           # asked from the strip: saved by the thread that steps
                    self.run_.save_now = False
                    self.run_.save()
            self.run_.save()
            self.run_.csv.close()
        except MemoryError:
            self.error = tr('lab.nuages.memoire', 'Pas assez de mémoire pour ce cube : choisissez un côté plus petit.')
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'


class Clouds(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main, self.stepper = main, None
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel('<b>' + tr('lab.nuages.titre', 'Un monde immense, parti d’un nuage de matière') + '</b>'))
        note = QLabel(tr('lab.nuages.note', 'Tout le cube est rempli d’un nuage diffus, tiré d’une graine ; des corps peuvent s’en condenser. La matière reste la même, à l’arrondi près. Fait pour les grosses machines : la mémoire et le temps sont dits avant de lancer.'))
        note.setWordWrap(True)
        lay.addWidget(note)
        form = QFormLayout()
        self.side = QSpinBox()
        self.side.setRange(32, 1024)
        self.side.setSingleStep(32)
        self.side.setValue(96)
        self.rules = QComboBox()
        from ..espace_ouvert import gliders
        for code, name in gliders():
            self.rules.addItem(tr('lab.nuages.monde_de', 'Le monde de {n} ({c})').format(n=name, c=code), code)
        for k in (1, 7, 42):
            self.rules.addItem(tr('lab.nuages.tirage', 'Un tirage au hasard (graine {k}), plusieurs souches').format(k=k), f'tirage:{k}')
        self.density = QDoubleSpinBox()
        self.density.setRange(.001, 1.)
        self.density.setDecimals(3)
        self.density.setSingleStep(.01)
        self.density.setValue(.05)
        self.grain = QDoubleSpinBox()
        self.grain.setRange(1., 64.)
        self.grain.setValue(6.)
        self.seed = QSpinBox()
        self.seed.setRange(0, 2 ** 31 - 1)
        self.seed.setValue(1)
        self.steps = QSpinBox()
        self.steps.setRange(10, 10 ** 7)
        self.steps.setSingleStep(1000)
        self.steps.setValue(5000)
        self.every = QSpinBox()
        self.every.setRange(1, 100000)
        self.every.setValue(50)
        for label, w in ((tr('lab.nuages.cote', 'Côté du cube (cases)'), self.side), (tr('lab.nuages.regles', 'Les règles'), self.rules),
                         (tr('lab.nuages.densite', 'Matière par case, en moyenne'), self.density), (tr('lab.nuages.grain', 'Grain du nuage (cases)'), self.grain),
                         (tr('lab.nuages.graine', 'Graine'), self.seed), (tr('lab.nuages.pas', 'Pas'), self.steps),
                         (tr('lab.nuages.vues', 'Une vue tous les … pas'), self.every)):
            form.addRow(label, w)
        lay.addLayout(form)
        self.guess = QLabel()
        self.guess.setWordWrap(True)
        lay.addWidget(self.guess)
        for w in (self.side, self.steps):
            w.valueChanged.connect(self.estimate)
        row = QHBoxLayout()
        self.go = QPushButton(tr('lab.nuages.lancer', 'Lancer'))
        self.go.clicked.connect(self.toggle)
        folder = QPushButton(tr('lab.poste.dossier', 'Le dossier'))
        folder.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.folder()))))
        self.bench = QPushButton(tr('lab.nuages.mesurer', 'Mesurer cet ordinateur'))
        self.bench.setToolTip(tr('lab.nuages.mesurer_aide', 'Quelques minutes : le temps d’un pas pour des cubes de plus en plus grands et plusieurs nombres de cœurs, sur cette machine'))
        self.bench.clicked.connect(self.measure)
        self.measurer, self.lines = None, []
        row.addWidget(self.go)
        row.addWidget(folder)
        row.addWidget(self.bench)
        row.addStretch(1)
        lay.addLayout(row)
        self.say = QLabel()
        self.say.setWordWrap(True)
        lay.addWidget(self.say)
        self.picture = QLabel()
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.picture, 1)
        self.estimate()

    def folder(self):
        f = self.main.data_folder() / 'nuages'
        f.mkdir(parents=True, exist_ok=True)
        return f

    def measure(self):
        """Measure this computer (machine.py) in a thread; the lines are shown as they come, the result kept."""
        from .. import machine
        m = self.measurer
        if m is not None and m.isRunning():
            m.stop = True
            return
        tab = self

        class Measurer(QThread):
            stop, result = False, None

            def run(self):
                try:
                    self.result = machine.measure(say=tab.lines.append, stop=lambda: self.stop)
                    if self.result:
                        machine.save(self.result, tab.main.data_folder())
                except Exception as e:
                    tab.lines.append(f'{type(e).__name__}: {e}')
        self.lines = []
        self.measurer = Measurer()
        self.measurer.start(QThread.Priority.LowPriority)
        self.bench.setText(tr('lab.nuages.mesure_arreter', 'Arrêter la mesure'))

    def measured(self):
        from .. import machine
        if getattr(self, '_measure', None) is None:
            self._measure = machine.newest(self.main.data_folder())
        return self._measure

    def estimate(self):
        b, s = N.estimate(self.side.value())
        res = self.measured()
        if res:                                                  # this computer was measured: its own numbers
            from .. import machine
            ms, cores = machine.cost(res, self.side.value())
            mem = res.get('memoire')
            self.guess.setText(tr('lab.nuages.estimation_mesuree', 'Cube de {n} : environ {g:.1f} Go de mémoire{m} ; sur cet ordinateur (mesuré), environ {ms:,.0f} ms par pas avec {c} cœur(s), soit {h:.1f} h pour {p} pas. À l’aise pour regarder jusqu’à {a} ; pour une longue série, {l}.').format(
                n=self.side.value(), g=b / 1e9, m=(tr('lab.nuages.sur_memoire', ' sur {t:.0f}').format(t=mem / 1e9) if mem else ''), ms=ms, c=cores,
                h=ms / 1000 * self.steps.value() / 3600, p=self.steps.value(), a=res['conseil']['confort'], l=res['conseil']['long']))
            return
        self.guess.setText(tr('lab.nuages.estimation', 'Cube de {n} : environ {g:.1f} Go de mémoire ; environ {s:.1f} s par pas sur le petit ordinateur du labo (2 cœurs), soit {h:.1f} h pour {p} pas. Une machine plus grosse va plus vite.').format(
            n=self.side.value(), g=b / 1e9, s=s, h=s * self.steps.value() / 3600, p=self.steps.value()))

    def toggle(self):
        if self.stepper and self.stepper.isRunning():
            self.stepper.stop = True
            return
        how = dict(folder=self.folder(), n=self.side.value(), rules=self.rules.currentData(), density=self.density.value(),
                   grain=self.grain.value(), seed=self.seed.value(), steps=self.steps.value(), every=self.every.value())
        self.stepper = Stepper(how)
        self.main.with_workers(self.stepper)
        self.stepper.start()
        self.go.setText(tr('lab.poste.arreter', 'Arrêter'))

    def tick(self):
        m = self.measurer
        if m is not None:
            if self.lines:
                self.say.setText('<br>'.join(self.lines[-12:]))
            if not m.isRunning():
                self.measurer, self._measure = None, m.result or getattr(self, '_measure', None)
                self.bench.setText(tr('lab.nuages.mesurer', 'Mesurer cet ordinateur'))
                self.estimate()
        st = self.stepper
        if st is None:
            return
        r = st.run_
        if r is not None and r.last:
            self.say.setText(tr('lab.nuages.etat', 'pas {t} / {n} · {c} corps · le plus grand {g} cases · {r} règles vivantes · matière {m:.6f} (départ {m0:.6f}) · {d}').format(
                t=r.t, n=r.steps, c=r.last['corps'], g=r.last['plus_grand'], r=r.last['regles'], m=r.last['matiere'], m0=r.m0, d=r.folder))
            pic = getattr(r, 'picture', None)
            if pic is not None and getattr(self, '_shown', None) is not pic:
                self._shown = pic
                h, w = pic.shape[:2]
                pic = np.ascontiguousarray(pic)
                img = QImage(pic.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()
                self.picture.setPixmap(QPixmap.fromImage(img).scaledToWidth(min(900, max(300, self.width() - 40)), Qt.TransformationMode.SmoothTransformation))
        if not st.isRunning():
            self.go.setText(tr('lab.nuages.lancer', 'Lancer'))
            if st.error:
                self.say.setText(st.error)

    def running(self):
        st = self.stepper
        if st and st.isRunning() and st.run_ is not None:
            r = st.run_
            return [(tr('lab.nuages.chip', 'Nuage de {n}').format(n=r.n), r.t, r.ms, st.paused, lambda: setattr(st, 'paused', not st.paused),
                     lambda r=r: self.main.window3d('nuages', tr('lab.nuages.chip', 'Nuage de {n}').format(n=r.n), lambda: (r.t, r.u.A)),
                     dict(grab=lambda r=r: (r.t, r.u.A.copy()), progress=r.t / max(r.steps, 1),
                          actions=[(tr('lab.nuages.menu_reprise', 'Point de reprise maintenant'), lambda: setattr(r, 'save_now', True)),
                                   (tr('lab.poste.menu_dossier', 'Ses données (le dossier)'), lambda: self.main.folder_of(r.folder)),
                                   (tr('lab.poste.menu_export', 'Exporter ses données (un zip)'), lambda: self.main.export(r.folder, r.folder.name)),
                                   (tr('lab.nuages.menu_arreter', 'Arrêter (un point de reprise est écrit)'), lambda: setattr(st, 'stop', True))]))]
        if st is not None and not st.isRunning() and st.error:
            return [(tr('lab.nuages.chip_erreur', 'Nuage arrêté : {e}').format(e=st.error[:60]), None, None, False, None, None, 'error')]
        return []

    def stop_all(self):
        if self.measurer is not None and self.measurer.isRunning():
            self.measurer.stop = True
            self.measurer.wait(60000)
        if self.stepper and self.stepper.isRunning():
            self.stepper.stop = True
            self.stepper.wait(120000)
