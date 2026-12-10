"""The tesseract world on screen: the eight territories unfolded as the cross,
each wall a door. Display and gestures only; the rules are in tesseract.py."""
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PySide6.QtCore import Qt, QThread, QTimer
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QPlainTextEdit,
                               QPushButton, QSlider, QSpinBox, QVBoxLayout, QWidget)

from .. import budget, tesseract as T
from ..i18n import size as size_tr, tr
from .ecosystem import projection, render
from .volume import CpuVolume, Volume


def picture(world, centre=0, state=None):
    """uint8 [4n, 3n, 3n, 4]: the eight territories, coloured, laid out as the net around `centre`.
    A thin frame marks each territory."""
    st = state or world.state
    cubes = []
    for c in range(8):
        shim = SimpleNamespace(shape=world.shape, pops=world.pops)
        one = dict(solid=st['solid'][c], fields=[f[c] for f in st['fields']])
        a = render(shim, one)
        edge = np.zeros(world.shape, bool)
        n = world.n
        idx = np.indices(world.shape)
        on = ((idx == 0) | (idx == n - 1)).sum(axis=0)
        edge[on >= 2] = True                                    # the twelve edges of the cube
        a[edge] = (150, 165, 200, 90)
        cubes.append(a)
    return T.unfold(cubes, centre)


class Runner(QThread):
    def __init__(self, world):
        super().__init__()
        self.world, self.stop, self.ms = world, False, None

    def run(self):
        while not self.stop:
            t = time.perf_counter()
            if self.world.advance(1) == 0:
                break
            self.ms = (time.perf_counter() - t) * 1000


class Hypercube(QWidget):
    def __init__(self, force_cpu=False, side=32):
        super().__init__()
        self.setWindowTitle(tr('lab.hypercube.tesseract_les_quatre_dimensions_de_baloo', 'Tesseract · les quatre dimensions de Baloo, huit territoires'))
        self.resize(1400, 880)
        self.runner, self._seen, self.shot_folder, self._note = None, None, None, ''
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        box = QGroupBox(tr('lab.hypercube.le_monde', 'Le monde'))
        form = QFormLayout(box)
        self.side = QSpinBox(minimum=16, maximum=64, value=side, singleStep=8)
        self.coupling = QSlider(Qt.Orientation.Horizontal, minimum=0, maximum=100, value=25)
        self.coupling_label = QLabel()
        self.coupling.valueChanged.connect(self._knobs)
        self.doors = QCheckBox(tr('lab.hypercube.les_murs_sont_des_portes_sinon_chaque_te', 'Les murs sont des portes (sinon chaque territoire est fermé)'))
        self.doors.setChecked(True)
        self.doors.toggled.connect(self._knobs)
        make = QPushButton(tr('lab.hypercube.creer_le_tesseract', 'Créer le tesseract'))
        make.clicked.connect(self.create)
        form.addRow(tr('lab.hypercube.cote_dun_territoire', 'Côté d’un territoire'), self.side)
        form.addRow(self.coupling_label, self.coupling)
        form.addRow(self.doors)
        form.addRow(make)
        left.addWidget(box)
        self.centre = QComboBox()
        for c in range(8):
            self.centre.addItem(T.name(c))
        self.centre.currentIndexChanged.connect(lambda _: self._refresh(True))
        left.addWidget(QLabel(tr('lab.hypercube.territoire_au_centre_de_la_vue_depliee', 'Territoire au centre de la vue dépliée')))
        left.addWidget(self.centre)
        row = QHBoxLayout()
        self.play = QPushButton(tr('lab.hypercube.lancer', '▶ Lancer'))
        self.play.clicked.connect(self.toggle)
        one = QPushButton(tr('lab.hypercube.1_pas', '+1 pas'))
        one.clicked.connect(lambda: self.steps(1))
        shot = QPushButton(tr('lab.hypercube.image', 'Image…'))
        shot.clicked.connect(self.save_picture)
        for b in (self.play, one, shot):
            row.addWidget(b)
        left.addLayout(row)
        row = QHBoxLayout()
        self.auto = QCheckBox(tr('lab.hypercube.une_image_tous_les', 'Une image tous les'))
        self.every = QSpinBox(minimum=1, maximum=1000, value=5, suffix=tr('lab.hypercube.suffixe_pas', ' pas'))
        folder = QPushButton(tr('lab.hypercube.dans_le_dossier', 'dans le dossier…'))
        folder.clicked.connect(self.choose_folder)
        for wdg in (self.auto, self.every, folder):
            row.addWidget(wdg)
        left.addLayout(row)
        self.info = QPlainTextEdit(readOnly=True)
        left.addWidget(self.info, 1)
        holder = QWidget()
        holder.setLayout(left)
        holder.setMaximumWidth(470)
        lay.addWidget(holder)
        self.volume = CpuVolume() if force_cpu else Volume()
        if not force_cpu:
            self.volume.show_cut = False
            self.volume.cursor = (-9, -9, -9)
            self.volume.cam.dist = 1.85
        lay.addWidget(self.volume, 1)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(60)
        self.world = None
        self.create()

    def running(self):
        return self.runner is not None and self.runner.isRunning()

    def halt(self):
        if self.runner is not None:
            self.runner.stop = True
            self.runner.wait()
            self.runner = None
        self.play.setText(tr('lab.hypercube.lancer', '▶ Lancer'))

    def _knobs(self, *_):
        self.coupling_label.setText(tr('lab.hypercube.couplage_entre_sortes', 'Couplage entre sortes : {v:.2f}').format(v=self.coupling.value() / 100))
        if self.world is not None:
            self.world.coupling, self.world.doors = self.coupling.value() / 100, self.doors.isChecked()

    def create(self):
        side = self.side.value() // 2 * 2
        need, (ceiling, _) = T.memory(side, ['bays', 'lenia', 'lenia', 'amino']), budget.memory_ceiling()
        if need > ceiling:
            self._note = tr('lab.hypercube.refuse_avant_de_commencer_il_faudrait_le', 'Refusé avant de commencer : il faudrait {human}, le plafond est {human2}.').format(human=size_tr(need), human2=size_tr(ceiling))
            self._seen = None
            return False
        self.halt()
        self.world = T.preset(side, rng_seed=int(time.time()) % 100000)
        self._knobs()
        self._note = tr('lab.hypercube.tesseract_de_huit_territoires_de_cote', 'Tesseract de huit territoires de côté {side}.').format(side=side)
        self._refresh(True)
        return True

    def toggle(self):
        if self.running():
            self.halt()
            return
        self.world.error = None
        self.runner = Runner(self.world)
        self.runner.start()
        self.play.setText(tr('lab.hypercube.arreter', '⏸ Arrêter'))

    def steps(self, n):
        if not self.running():
            self.world.advance(n)
            self._refresh(True)

    def _tick(self):
        if self.runner is not None and not self.runner.isRunning():
            self.halt()
        self._refresh()

    def _refresh(self, force=False):
        w = self.world
        st = w.state
        if not force and self._seen is st:
            return
        self._seen = st
        c0 = self.centre.currentIndex()
        self._rgba = picture(w, c0, st)
        self.volume.set_volume(self._rgba)
        ms = self.runner.ms if self.runner is not None and self.runner.ms else None
        lines = [self._note, '', f'pas {st["tick"]} · côté {w.n} · ' + ('murs-portes' if w.doors else 'territoires fermés')
                 + (f' · {ms:.0f} ms par pas' if ms else ''), '']
        masses = w.masses(st)
        for c in range(8):
            parts = [f'{p.name.split(" × ")[0].split(" · ")[-1] if p.kind == "lenia" else p.name.split(" × ")[0]} {m[c]:.0f}'
                     for p, m in zip(w.pops, masses) if p.kind != 'amino']
            for k, p in enumerate(w.pops):
                if p.kind == 'amino':
                    parts.append(f'liaisons {st["fields"][k][c].bonds()}')
            lines.append(f'{T.name(c)} : terrain {st["solid"][c].sum():.0f}, chaleur de fond {T.NATURES[c]["heat"]:.0f}° · ' + ' · '.join(parts))
        lines += ['', f'Les six portes de « {T.name(c0)} » (primitive du mur, dérivée en sortant) :']
        for d in range(8):
            if d != c0 and d != T.opposite(c0):
                prim, deriv = T.wall(c0, d)
                lines.append(f'  vers {T.name(d)} : {prim} → {deriv}')
        lines.append(f'  son opposé, {T.name(T.opposite(c0))}, est de l’autre côté : aucune porte directe.')
        if w.error:
            lines.append(f'ARRÊT : {w.error} (dernier état valide gardé)')
        lines += ['', 'Les natures des huit territoires sont une proposition. Rien ici n’est déclaré vivant.']
        self.info.setPlainText('\n'.join(lines))
        if self.auto.isChecked() and self.shot_folder and st['tick'] % self.every.value() == 0:
            self.image().save(str(self.shot_folder / f'pas_{st["tick"]:06d}.png'))

    def image(self, size=520):
        parts = []
        if isinstance(self.volume, Volume) and self.volume.ok:
            self.volume.repaint()
            g = self.volume.grabFramebuffer()
            side = min(g.width(), g.height())
            parts.append(g.copy((g.width() - side) // 2, (g.height() - side) // 2, side, side).scaled(
                size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        parts.append(projection(self._rgba, 2).scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.FastTransformation))
        out = QImage(size * len(parts), size, QImage.Format.Format_RGB888)
        out.fill(QColor('#14151c'))
        q = QPainter(out)
        for i, part in enumerate(parts):
            q.drawImage(i * size + (size - part.width()) // 2, (size - part.height()) // 2, part)
        q.end()
        return out

    def save_picture(self, path=None):
        if not path:
            path, _ = QFileDialog.getSaveFileName(self, tr('lab.hypercube.enregistrer_limage', 'Enregistrer l’image'), str(Path.home() / time.strftime('tesseract_%Y%m%d_%H%M%S.png')),
                                                  'PNG (*.png)', options=QFileDialog.Option.DontConfirmOverwrite)
        if not path:
            return False
        if Path(path).exists():
            self._note = tr('lab.hypercube.existe_deja_choisir_un_autre_nom_rien_ne', '{name} existe déjà : choisir un autre nom (rien n’est écrasé).').format(name=Path(path).name)
            self._seen = None
            return False
        self.image().save(str(path))
        self._note = tr('lab.hypercube.image_enregistree', 'Image enregistrée : {path}').format(path=path)
        self._seen = None
        return True

    def choose_folder(self, folder=None):
        folder = folder or QFileDialog.getExistingDirectory(self, tr('lab.hypercube.dossier_ou_ranger_les_images', 'Dossier où ranger les images'), str(Path.home()))
        if folder:
            self.shot_folder = Path(folder) / time.strftime('tesseract_%Y%m%d_%H%M%S')
            self.shot_folder.mkdir(parents=True, exist_ok=False)
            self.auto.setChecked(True)

    def closeEvent(self, e):
        self.halt()
        self.timer.stop()
        if hasattr(self.volume, '_cleanup'):
            self.volume._cleanup()
        e.accept()
