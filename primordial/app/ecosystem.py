"""Mixed ecosystems: every model as a population in one 3D world. Display and
gestures only; the rules are in eco.py. Texts in French."""
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, QThread, QTimer
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout, QLabel,
                               QListWidget, QListWidgetItem, QPlainTextEdit, QPushButton, QSlider, QSpinBox, QVBoxLayout, QWidget)

from .. import amino, budget, eco, lenia
from ..i18n import size as size_tr, tr
from .volume import CpuVolume, Volume

TERRAIN = (0.59, 0.60, 0.65)
ERODE = (tr('lab.ecosystem.le_terrain_nest_jamais_entame', 'Le terrain n’est jamais entamé'), tr('lab.ecosystem.entame_par_la_matiere_il_devient_chaleur', 'Entamé par la matière, il devient chaleur'), tr('lab.ecosystem.entame_par_la_matiere_il_devient_gaz', 'Entamé par la matière, il devient gaz'))


def render(e, state=None):
    """uint8 [z, y, x, 4]: each population in its colour, terrain in grey."""
    st = state or e.state
    shape = e.shape
    rgb = np.zeros(shape + (3,), np.float32)
    total = np.zeros(shape, np.float32)
    through = np.ones(shape, np.float32)

    def lay(alpha, colour):
        nonlocal total, through
        rgb[...] += alpha[..., None] * np.asarray(colour, np.float32)
        total += alpha
        through *= 1 - alpha

    lay((.30 * st['solid']).astype(np.float32), np.array(TERRAIN) * 255)
    for p, f in zip(e.pops, st['fields']):
        if p.kind == 'amino':
            a = amino.rgba(f)
            alpha = a[..., 3].astype(np.float32) / 255
            rgb[...] += alpha[..., None] * a[..., :3]
            total += alpha
            through *= 1 - alpha
        elif p.kind == 'lenia':
            lay((.22 * np.clip(f, 0, 1)).astype(np.float32), p.colour)
        else:
            d = f[1] if p.kind == 'chem' else f
            lay((np.clip(d, 0, 1) ** .6).astype(np.float32), p.colour)
    out = np.empty(shape + (4,), np.uint8)
    np.divide(rgb, total[..., None], out=rgb, where=total[..., None] > 0)
    out[..., :3] = np.clip(rgb, 0, 255)
    out[..., 3] = np.clip((1 - through) * 255, 0, 255)
    return out


def projection(rgba, axis):
    """Brightest colour seen along one axis, as a QImage."""
    lit = rgba[..., :3].astype(np.float32) * (rgba[..., 3:4].astype(np.float32) / 255)
    img = np.ascontiguousarray(np.clip(lit.max(axis=axis) * 1.15 + 14, 0, 255).astype(np.uint8)[::-1])
    return QImage(img.data, img.shape[1], img.shape[0], img.shape[1] * 3, QImage.Format.Format_RGB888).copy()


class View(QWidget):
    def __init__(self, title):
        super().__init__()
        self.title, self.img = title, None
        self.setMinimumSize(170, 170)

    def paintEvent(self, _):
        q = QPainter(self)
        q.fillRect(self.rect(), QColor('#14151c'))
        if self.img is not None:
            side = min(self.width(), self.height() - 18)
            q.drawImage(QRectF((self.width() - side) / 2, 18, side, side), self.img)
        q.setPen(QColor('#9a9cab'))
        q.drawText(6, 13, self.title)


class Curves(QWidget):
    """Each population's mass relative to its start, in its colour (log scale, 1 in the middle)."""

    def __init__(self):
        super().__init__()
        self.series = []
        self.setMinimumHeight(90)

    def paintEvent(self, _):
        q = QPainter(self)
        q.fillRect(self.rect(), QColor('#14151c'))
        q.setPen(QColor('#9a9cab'))
        q.drawText(6, 14, tr('lab.ecosystem.masse_de_chaque_population_rapportee_a_s', 'Masse de chaque population, rapportée à son départ (échelle logarithmique : ÷32 en bas, ×32 en haut)'))
        w, h = self.width() - 12, self.height() - 26
        q.setPen(QPen(QColor('#2a2c38'), 1))
        q.drawLine(6, int(22 + h / 2), 6 + w, int(22 + h / 2))
        for colour, values in self.series:
            if len(values) < 2 or values[0] <= 0:
                continue
            r = np.clip(np.log2(np.maximum(np.asarray(values) / values[0], 1e-9)) / 5, -1, 1)
            pts = [QPointF(6 + w * i / (len(r) - 1), 22 + h * (.5 - .5 * x)) for i, x in enumerate(r)]
            q.setPen(QPen(QColor(*colour), 1.5))
            q.drawPolyline(QPolygonF(pts))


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


class Ecosystem(QWidget):
    def __init__(self, force_cpu=False):
        super().__init__()
        self.setWindowTitle(tr('lab.ecosystem.ecosysteme_mixte_tous_les_modeles_dans_u', 'Écosystème mixte · tous les modèles dans un même monde'))
        self.resize(1400, 880)
        self.runner = None
        self.shot_folder = None
        self._seen = None
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        box = QGroupBox(tr('lab.ecosystem.le_monde', 'Le monde'))
        form = QFormLayout(box)
        self.side = QSpinBox(minimum=32, maximum=128, value=64, singleStep=16)
        self.terrain = QComboBox()
        self.terrain.addItems([tr('lab.ecosystem.structures_coques_plans_masses_points_ch', 'Structures (coques, plans, masses, points chauds)'), tr('lab.ecosystem.vide', 'Vide')])
        self.coupling = QSlider(Qt.Orientation.Horizontal, minimum=0, maximum=100, value=25)
        self.coupling_label = QLabel()
        self.tweight = QSlider(Qt.Orientation.Horizontal, minimum=0, maximum=100, value=0)
        self.tweight_label = QLabel()
        self.erode = QComboBox()
        self.erode.addItems(ERODE)
        self.erode.setCurrentIndex(2)
        for s in (self.coupling, self.tweight):
            s.valueChanged.connect(self._knobs)
        self.erode.currentIndexChanged.connect(self._knobs)
        form.addRow(tr('lab.ecosystem.cote_voxels', 'Côté (voxels)'), self.side)
        form.addRow(tr('lab.ecosystem.terrain', 'Terrain'), self.terrain)
        form.addRow(self.coupling_label, self.coupling)
        form.addRow(self.tweight_label, self.tweight)
        form.addRow(tr('lab.ecosystem.erosion', 'Érosion'), self.erode)
        self.wrap = QCheckBox(tr('lab.ecosystem.murs_pac_man_on_sort_par_une_face_on_ren', 'Murs Pac-Man (on sort par une face, on rentre par l’opposée)'))
        self.wrap.setChecked(True)
        self.wrap.toggled.connect(self._knobs)
        form.addRow(self.wrap)
        row = QHBoxLayout()
        empty = QPushButton(tr('lab.ecosystem.creer_ce_monde_vide', 'Créer ce monde, vide'))
        empty.clicked.connect(self.create)
        ready = QPushButton(tr('lab.ecosystem.ecosysteme_type', 'Écosystème type'))
        ready.setToolTip(tr('lab.ecosystem.structures_vie_de_bays_trois_sortes_de_c', 'Structures, vie de Bays, trois sortes de créatures de Chan, matière conservative, acides aminés.'))
        ready.clicked.connect(self.preset)
        row.addWidget(empty)
        row.addWidget(ready)
        form.addRow(row)
        left.addWidget(box)
        box = QGroupBox(tr('lab.ecosystem.ajouter_une_population_monde_a_larret', 'Ajouter une population (monde à l’arrêt)'))
        form = QFormLayout(box)
        self.what = QComboBox()
        self.what.addItem(tr('lab.ecosystem.bays_5766_planeurs_et_soupes', 'Bays 5766 : planeurs et soupes'), 'bays0')
        self.what.addItem(tr('lab.ecosystem.bays_4555_soupes', 'Bays 4555 : soupes'), 'bays1')
        self.what.addItem(tr('lab.ecosystem.acides_amines_soupe_qui_sassemble_1000', 'Acides aminés : soupe qui s’assemble (× 1000)'), 'amino')
        self.what.addItem(tr('lab.ecosystem.matiere_conservative_transport_par_faces', 'Matière conservative (transport par faces)'), 'flow')
        self.what.addItem(tr('lab.ecosystem.chimie_a_2b3b', 'Chimie A+2B→3B'), 'chem')
        for c in lenia.catalogue(3):
            if 'membranome' not in c.name.lower() and c.name:
                self.what.addItem(tr('lab.ecosystem.chan_r', 'Chan · {label} · R {r}').format(label=c.label, r=c.R), c)
        self.count = QSpinBox(minimum=1, maximum=500, value=5)
        add = QPushButton(tr('lab.ecosystem.ajouter', 'Ajouter'))
        add.clicked.connect(self.add)
        form.addRow(self.what)
        form.addRow(tr('lab.ecosystem.combien', 'Combien'), self.count)
        form.addRow(add)
        left.addWidget(box)
        self.pops = QListWidget()
        self.pops.setMaximumHeight(170)
        left.addWidget(QLabel(tr('lab.ecosystem.populations_masse_et_poids_ce_que_les_au', 'Populations (masse, et poids : ce que les autres en ressentent)')))
        left.addWidget(self.pops)
        row = QHBoxLayout()
        self.weight = QSpinBox(minimum=0, maximum=100, value=100, suffix=' %')
        setw = QPushButton(tr('lab.ecosystem.donner_ce_poids_a_la_population_choisie', 'Donner ce poids à la population choisie'))
        setw.clicked.connect(self.set_weight)
        row.addWidget(self.weight)
        row.addWidget(setw, 1)
        left.addLayout(row)
        row = QHBoxLayout()
        self.play = QPushButton(tr('lab.ecosystem.lancer', '▶ Lancer'))
        self.play.clicked.connect(self.toggle)
        one = QPushButton(tr('lab.ecosystem.1_pas', '+1 pas'))
        one.clicked.connect(lambda: self.steps(1))
        shot = QPushButton(tr('lab.ecosystem.image', 'Image…'))
        shot.clicked.connect(self.save_picture)
        for b in (self.play, one, shot):
            row.addWidget(b)
        left.addLayout(row)
        row = QHBoxLayout()
        self.auto = QCheckBox(tr('lab.ecosystem.une_image_tous_les', 'Une image tous les'))
        self.every = QSpinBox(minimum=1, maximum=1000, value=5, suffix=tr('lab.ecosystem.suffixe_pas', ' pas'))
        folder = QPushButton(tr('lab.ecosystem.dans_le_dossier', 'dans le dossier…'))
        folder.clicked.connect(self.choose_folder)
        for wdg in (self.auto, self.every, folder):
            row.addWidget(wdg)
        left.addLayout(row)
        self.info = QPlainTextEdit(readOnly=True)
        left.addWidget(self.info, 1)
        holder = QWidget()
        holder.setLayout(left)
        holder.setMaximumWidth(430)
        lay.addWidget(holder)
        right = QVBoxLayout()
        views = QGridLayout()
        self.volume = CpuVolume() if force_cpu else Volume()
        if not force_cpu:
            self.volume.show_cut = False
            self.volume.cursor = (-9, -9, -9)
        self.proj = [View('Vue de dessus (le long de z)'), View('Vue de face (le long de y)')]
        views.addWidget(self.volume, 0, 0, 2, 2)
        views.addWidget(self.proj[0], 0, 2)
        views.addWidget(self.proj[1], 1, 2)
        views.setColumnStretch(0, 2)
        views.setColumnStretch(2, 1)
        right.addLayout(views, 1)
        self.curves = Curves()
        right.addWidget(self.curves)
        lay.addLayout(right, 1)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(60)
        self.world = eco.Eco(32, 'none')
        self._knobs()
        self.preset(side=64)

    # ---------- the world
    def running(self):
        return self.runner is not None and self.runner.isRunning()

    def halt(self):
        if self.runner is not None:
            self.runner.stop = True
            self.runner.wait()
            self.runner = None
        self.play.setText(tr('lab.ecosystem.lancer', '▶ Lancer'))

    def _knobs(self, *_):
        c, w = self.coupling.value() / 100, self.tweight.value() / 100
        self.coupling_label.setText(tr('lab.ecosystem.couplage_entre_sortes', 'Couplage entre sortes : {c:.2f}').format(c=c))
        self.tweight_label.setText(tr('lab.ecosystem.poids_du_terrain', 'Poids du terrain : {w:.2f}').format(w=w))
        self.world.coupling, self.world.terrain_weight, self.world.erode = c, w, self.erode.currentIndex()
        self.world.wrap = self.wrap.isChecked()

    def _fits(self, side, kinds):
        need, (ceiling, _) = eco.memory(side, kinds), budget.memory_ceiling()
        if need > ceiling:
            self.say(tr('lab.ecosystem.refuse_avant_de_commencer_il_faudrait_le', 'Refusé avant de commencer : il faudrait {human}, le plafond est {human2}. Réduire le côté ou le nombre de populations.').format(human=size_tr(need), human2=size_tr(ceiling)))
            return False
        return True

    def create(self):
        if not self._fits(self.side.value(), []):
            return False
        self.halt()
        self.world = eco.Eco(self.side.value(), 'structures' if self.terrain.currentIndex() == 0 else 'none',
                             rng_seed=int(time.time()) % 100000)
        self._knobs()
        self.say(tr('lab.ecosystem.monde_vide_de_cote', 'Monde vide de côté {value}.').format(value=self.side.value()))
        self._refresh(True)
        return True

    def preset(self, _=False, side=None):
        side = side or self.side.value()
        if not self._fits(side, ['bays', 'lenia', 'lenia', 'lenia', 'flow', 'amino']):
            return False
        self.halt()
        self.world = eco.preset(side, wrap=self.wrap.isChecked())
        for wdg, value in ((self.side, side), (self.coupling, int(self.world.coupling * 100)), (self.tweight, 0)):
            wdg.blockSignals(True)
            wdg.setValue(value)
            wdg.blockSignals(False)
        self.terrain.setCurrentIndex(0)
        self.erode.setCurrentIndex(self.world.erode)
        self._knobs()
        note = '' if any(p.kind == 'lenia' for p in self.world.pops) else tr('lab.ecosystem.pas_de_place_pour_les_creatures_de_chan', ' Pas de place pour les créatures de Chan à cette taille : prendre 64 ou plus.')
        self.say(tr('lab.ecosystem.ecosysteme_type_de_cote_populations', 'Écosystème type de côté {side} : {len} populations.').format(side=side, len=len(self.world.pops)) + note)
        self._refresh(True)
        return True

    def add(self):
        if self.running():
            self.say(tr('lab.ecosystem.le_monde_calcule_arreter_avant_dajouter', 'Le monde calcule : arrêter avant d’ajouter.'))
            return False
        what, n, e = self.what.currentData(), self.count.value(), self.world
        kind = what if isinstance(what, str) else 'lenia'
        if not self._fits(e.shape[0], [p.kind for p in e.pops] + [kind.rstrip('01')]):
            return False
        try:
            if what == 'bays0':
                p = e.add_bays(0, gliders=n, soups=n // 5 + 1)
            elif what == 'bays1':
                p = e.add_bays(1, gliders=0, soups=n)
            elif what == 'amino':
                p = e.add_amino(n * 1000)
            elif what == 'flow':
                p = e.add_flow(n)
            elif what == 'chem':
                p = e.add_chem(n)
            else:
                p = e.add_chan(what, n)
        except ValueError as err:
            self.say(tr('lab.ecosystem.pas_ajoute', 'Pas ajouté : {err}').format(err=err))
            return False
        self.say(tr('lab.ecosystem.ajoute', 'Ajouté : {name}.').format(name=p.name))
        self._refresh(True)
        return True

    def set_weight(self):
        k = self.pops.currentRow()
        if 0 <= k < len(self.world.weights):
            self.world.weights[k] = self.weight.value() / 100
            self._refresh(True)

    def toggle(self):
        if self.running():
            self.halt()
            return
        if not self.world.pops:
            self.say(tr('lab.ecosystem.ce_monde_est_vide_ajouter_une_population', 'Ce monde est vide : ajouter une population, ou « Écosystème type ».'))
            return
        self.world.error = None
        self.runner = Runner(self.world)
        self.runner.start()
        self.play.setText(tr('lab.ecosystem.arreter', '⏸ Arrêter'))

    def steps(self, n):
        if not self.running():
            self.world.advance(n)
            self._refresh(True)

    # ---------- display
    def say(self, text):
        self._note = text
        self._seen = None

    def _tick(self):
        if self.runner is not None and not self.runner.isRunning():
            self.halt()
        self._refresh()

    def _refresh(self, force=False):
        e = self.world
        st = e.state
        if not force and self._seen is st:
            return
        self._seen = st
        rgba = render(e, st)
        self._rgba = rgba
        self.volume.set_volume(rgba)
        for k, v in enumerate(self.proj):
            v.img = projection(rgba, k)
            v.update()
        masses = e.masses(st)
        chains = e.chains(st)
        row = self.pops.currentRow()
        self.pops.clear()
        for k, (p, m) in enumerate(zip(e.pops, masses)):
            extra = f' · {chains[k][0]} liaisons, plus longue chaîne {chains[k][1]}' if k in chains else ''
            item = QListWidgetItem(tr('lab.ecosystem.masse_poids', '{name} · masse {m:.0f} · poids {v:.2f}{extra}').format(name=p.name, m=m, v=e.weights[k], extra=extra))
            item.setForeground(QColor(*p.colour))
            self.pops.addItem(item)
        self.pops.setCurrentRow(row)
        log = e.log
        self.curves.series = [(p.colour, [r[1][k] for r in log]) for k, p in enumerate(e.pops) if p.kind != 'amino']
        self.curves.update()
        ms = self.runner.ms if self.runner is not None and self.runner.ms else None
        lines = [getattr(self, '_note', ''), '',
                 f'pas {st["tick"]} · côté {e.shape[0]} · ' + ('murs Pac-Man' if e.wrap else 'murs fermés') + (f' · {ms:.0f} ms par pas' if ms else ''),
                 f'terrain {st["solid"].sum():.0f} · gaz {st["gas"].sum():.0f} · chaleur au-dessus de 25° : {(st["heat"] - 25).clip(0).sum():.0f}',
                 f'mémoire prévue : {size_tr(eco.memory(e.shape[0], [p.kind for p in e.pops]))}']
        if e.error:
            lines.append(f'ARRÊT sur invariant : {e.error} (dernier état valide gardé)')
        lines += ['', 'Couplage : ce que chaque sorte ressent des autres dans son voisinage (0 : elles se traversent).',
                  'Ces couplages sont des propositions. Rien ici n’est déclaré vivant.']
        self.info.setPlainText('\n'.join(lines))
        if self.auto.isChecked() and self.shot_folder and st['tick'] % self.every.value() == 0:
            self.picture().save(str(self.shot_folder / f'pas_{st["tick"]:06d}.png'))

    # ---------- pictures (explicit gestures; nothing is overwritten)
    def picture(self, size=420):
        parts = []
        if isinstance(self.volume, Volume) and self.volume.ok:
            self.volume.repaint()
            g = self.volume.grabFramebuffer()
            side = min(g.width(), g.height())
            parts.append(g.copy((g.width() - side) // 2, (g.height() - side) // 2, side, side).scaled(
                size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        for k in (0, 1):
            parts.append(projection(self._rgba, k).scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.FastTransformation))
        out = QImage(size * len(parts), size, QImage.Format.Format_RGB888)
        out.fill(QColor('#14151c'))
        q = QPainter(out)
        for i, part in enumerate(parts):
            q.drawImage(i * size, 0, part)
        q.end()
        return out

    def save_picture(self, path=None):
        if not path:
            path, _ = QFileDialog.getSaveFileName(self, tr('lab.ecosystem.enregistrer_limage', 'Enregistrer l’image'), str(Path.home() / time.strftime('ecosysteme_%Y%m%d_%H%M%S.png')),
                                                  'PNG (*.png)', options=QFileDialog.Option.DontConfirmOverwrite)
        if not path:
            return False
        if Path(path).exists():
            self.say(tr('lab.ecosystem.existe_deja_choisir_un_autre_nom_rien_ne', '{name} existe déjà : choisir un autre nom (rien n’est écrasé).').format(name=Path(path).name))
            return False
        self.picture().save(str(path))
        self.say(tr('lab.ecosystem.image_enregistree', 'Image enregistrée : {path}').format(path=path))
        return True

    def choose_folder(self, folder=None):
        folder = folder or QFileDialog.getExistingDirectory(self, tr('lab.ecosystem.dossier_ou_ranger_les_images', 'Dossier où ranger les images'), str(Path.home()))
        if folder:
            self.shot_folder = Path(folder) / time.strftime('ecosysteme_%Y%m%d_%H%M%S')
            self.shot_folder.mkdir(parents=True, exist_ok=False)
            self.auto.setChecked(True)
            self.say(tr('lab.ecosystem.les_images_iront_dans', 'Les images iront dans {shot_folder}').format(shot_folder=self.shot_folder))

    def closeEvent(self, e):
        self.halt()
        self.timer.stop()
        if hasattr(self.volume, '_cleanup'):
            self.volume._cleanup()
        e.accept()
