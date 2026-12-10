"""Chan's Lenia creatures, playable: 2D as an image, 3D in the GPU view with two
projections. His files, his rule, a world that wraps around. Mass is shown as it
is: Lenia does not conserve it. Display only; nothing here touches the lab's world."""
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QImage, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (QComboBox, QFileDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QPlainTextEdit,
                               QCheckBox, QPushButton, QSpinBox, QVBoxLayout, QWidget)

from .. import catalogue, lenia
from ..i18n import tr
from .colors import volume_rgba
from .volume import CpuVolume, Volume


def to_image(a, side=None):
    """Values 0..1 as a QImage (v upwards), optionally scaled to a square of `side` pixels."""
    a = np.clip(a, 0, 1) ** .7
    rgb = np.ascontiguousarray(np.stack([20 + 235 * a, 21 + 170 * a, 28 + 40 * a], -1).astype(np.uint8)[::-1])
    img = QImage(rgb.data, rgb.shape[1], rgb.shape[0], rgb.shape[1] * 3, QImage.Format.Format_RGB888).copy()
    return img.scaled(side, side, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.FastTransformation) if side else img


class Picture(QWidget):
    """A square image of values 0..1, nearest sampling."""

    def __init__(self, title=''):
        super().__init__()
        self.title, self._img = title, None
        self.setMinimumSize(160, 160)

    def show_values(self, a):
        a = np.clip(a, 0, 1) ** .7
        rgb = np.ascontiguousarray(np.stack([20 + 235 * a, 21 + 170 * a, 28 + 40 * a], -1).astype(np.uint8)[::-1])
        self._keep = rgb
        self._img = QImage(rgb.data, rgb.shape[1], rgb.shape[0], rgb.shape[1] * 3, QImage.Format.Format_RGB888)
        self.update()

    def paintEvent(self, _):
        q = QPainter(self)
        q.fillRect(self.rect(), QColor('#14151c'))
        if self._img is not None:
            side = min(self.width(), self.height() - 18)
            q.drawImage(QRectF((self.width() - side) / 2, 18, side, side), self._img)
        q.setPen(QColor('#9a9cab'))
        q.drawText(6, 13, self.title)


class Curve(QWidget):
    """Mass over time, from its lowest to its highest value seen."""

    def __init__(self):
        super().__init__()
        self.values = []
        self.setMinimumHeight(70)

    def paintEvent(self, _):
        q = QPainter(self)
        q.fillRect(self.rect(), QColor('#14151c'))
        q.setPen(QColor('#9a9cab'))
        v = self.values
        if len(v) < 2:
            q.drawText(6, 14, tr('lab.baseline.masse_au_fil_des_pas', 'Masse au fil des pas'))
            return
        lo, hi = min(v), max(v)
        q.drawText(6, 14, tr('lab.baseline.masse_au_fil_des_pas_de_a_depart_mainten', 'Masse au fil des pas : de {lo:.1f} à {hi:.1f} (départ {v:.1f}, maintenant {v2:.1f})').format(lo=lo, hi=hi, v=v[0], v2=v[-1]))
        span = (hi - lo) or 1.
        w, h = self.width() - 12, self.height() - 28
        pts = [QPointF(6 + w * i / (len(v) - 1), 22 + h * (1 - (x - lo) / span)) for i, x in enumerate(v)]
        q.setPen(QPen(QColor(255, 190, 60), 1.5))
        q.drawPolyline(QPolygonF(pts))


class Baseline(QWidget):
    def __init__(self, force_cpu=False):
        super().__init__()
        self.setWindowTitle(tr('lab.baseline.reference_lenia_de_bert_chan_mit_2d_et_3', 'Référence · Lenia de Bert Chan (MIT) — 2D et 3D'))
        self.resize(1250, 800)
        self.world = None
        self.items = []
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        self.dim = QComboBox()
        self.dim.addItems([tr('lab.baseline.2d_548_creatures', '2D · 548 créatures'), tr('lab.baseline.3d_36_creatures', '3D · 36 créatures')])
        self.dim.currentIndexChanged.connect(self._fill)
        self.search = QLineEdit(placeholderText=tr('lab.baseline.chercher_un_nom_ou_un_code', 'Chercher un nom ou un code…'))
        self.search.textChanged.connect(self._fill)
        self.names = QListWidget()
        self.names.currentRowChanged.connect(self._choose)
        self.side = QSpinBox(minimum=16, maximum=256, value=128)
        self.speed = QSpinBox(minimum=1, maximum=20, value=1)
        row = QHBoxLayout()
        self.play = QPushButton(tr('lab.baseline.lancer', '▶ Lancer'))
        self.play.clicked.connect(self.toggle)
        again = QPushButton(tr('lab.baseline.recommencer', 'Recommencer'))
        again.clicked.connect(self.reload)
        one = QPushButton(tr('lab.baseline.1_pas', '+1 pas'))
        one.clicked.connect(lambda: self.advance(1))
        for b in (self.play, one, again):
            row.addWidget(b)
        for wdg in (self.dim, self.search, self.names):
            left.addWidget(wdg)
        form = QGridLayout()
        form.addWidget(QLabel(tr('lab.baseline.cote_du_monde', 'Côté du monde')), 0, 0)
        form.addWidget(self.side, 0, 1)
        form.addWidget(QLabel(tr('lab.baseline.pas_par_image', 'Pas par image')), 1, 0)
        form.addWidget(self.speed, 1, 1)
        self.copies = QSpinBox(minimum=1, maximum=60, value=1)
        self.copies.setToolTip(tr('lab.baseline.ecosysteme_plusieurs_exemplaires_de_la_m', 'Écosystème : plusieurs exemplaires de la même créature, posés et tournés au hasard dans un même monde.'))
        self.copies.valueChanged.connect(lambda _: self.reload())
        form.addWidget(QLabel(tr('lab.baseline.exemplaires_ecosysteme', 'Exemplaires (écosystème)')), 2, 0)
        form.addWidget(self.copies, 2, 1)
        self.tour_steps = QSpinBox(minimum=10, maximum=2000, value=120, singleStep=10)
        form.addWidget(QLabel(tr('lab.baseline.tournee_pas_par_creature', 'Tournée : pas par créature')), 3, 0)
        form.addWidget(self.tour_steps, 3, 1)
        left.addLayout(form)
        self.follow = QCheckBox(tr('lab.baseline.suivre_la_creature_la_centrer_et_lagrand', 'Suivre la créature : la centrer et l’agrandir'))
        self.follow.setChecked(True)
        self.follow.toggled.connect(lambda _: self.world is not None and self._show())
        left.addWidget(self.follow)
        left.addLayout(row)
        row2 = QHBoxLayout()
        self.tour_button = QPushButton(tr('lab.baseline.tournee_de_la_liste_avec_images', 'Tournée de la liste, avec images…'))
        self.tour_button.clicked.connect(self.tour_clicked)
        self.open_folder = QPushButton(tr('lab.baseline.ouvrir_le_dossier', 'Ouvrir le dossier'))
        self.open_folder.setEnabled(False)
        self.open_folder.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.tour_folder))))
        row2.addWidget(self.tour_button, 2)
        row2.addWidget(self.open_folder, 1)
        left.addLayout(row2)
        self.tour = None
        self.tour_folder = None
        self.tour_timer = QTimer(self)
        self.tour_timer.timeout.connect(self._tour_tick)
        self.info = QPlainTextEdit(readOnly=True)
        self.info.setMaximumHeight(190)
        left.addWidget(self.info)
        holder = QWidget()
        holder.setLayout(left)
        holder.setMaximumWidth(360)
        lay.addWidget(holder)
        right = QVBoxLayout()
        self.views = QGridLayout()
        self.flat = Picture('Le champ (2D)')
        self.volume = CpuVolume() if force_cpu else Volume()
        if not force_cpu:
            self.volume.show_cut = False
            self.volume.cursor = (-9, -9, -9)
            self.volume.failed.connect(lambda why: self.info.appendPlainText('OpenGL 3.3 indisponible : projections seulement.'))
        self.proj = [Picture('Projection le long de z (somme)'), Picture('Projection le long de y (somme)')]
        self.views.addWidget(self.flat, 0, 0, 2, 2)
        self.views.addWidget(self.volume, 0, 0, 2, 2)
        self.views.addWidget(self.proj[0], 0, 2)
        self.views.addWidget(self.proj[1], 1, 2)
        self.views.setColumnStretch(0, 2)
        self.views.setColumnStretch(2, 1)
        right.addLayout(self.views, 1)
        self.curve = Curve()
        right.addWidget(self.curve)
        lay.addLayout(right, 1)
        self.timer = QTimer(self)
        self.timer.timeout.connect(lambda: self.advance(self.speed.value()))
        self._fill()

    def _fill(self, *_):
        dim = 2 + self.dim.currentIndex()
        text = self.search.text().strip().lower()
        self.items = [c for c in lenia.catalogue(dim) if text in c.label.lower()]
        self.names.blockSignals(True)
        self.names.clear()
        self.names.addItems([c.label for c in self.items])
        self.names.blockSignals(False)
        for wdg in (self.volume, *self.proj):
            wdg.setVisible(dim == 3)
        self.flat.setVisible(dim == 2)
        if self.items:
            self.names.setCurrentRow(0)

    @staticmethod
    def default_side(c):
        if 'membranome' in c.name.lower():
            side = max(c.cells.shape)                    # a membrane spans its world
        else:
            side = max(max(c.cells.shape) + 4 * c.R, 64)
        return int(min(side, 256 if c.dim == 2 else 128))

    def _choose(self, row):
        if 0 <= row < len(self.items):
            self.side.setValue(self.default_side(self.items[row]))
            self.reload()

    def reload(self):
        row = self.names.currentRow()
        if 0 <= row < len(self.items):
            self.load(self.items[row])

    def load(self, c):
        side = max(self.side.value(), max(c.cells.shape))
        if c.dim == 3 and side > 160:
            side = 160
        copies = self.copies.value()
        if copies > 1:                                   # room for the ecosystem: grow the world if the spin box is too small
            need = int(np.ceil((copies * 2.2) ** (1 / c.dim) * (max(c.cells.shape) + c.R)))
            side = min(max(side, need), 512 if c.dim == 2 else 160)
        self.world = lenia.World(c, (side,) * c.dim, copies=copies, rng_seed=1 + lenia.catalogue(c.dim).index(c))
        self.start_centre = self.last_centre = self.world.centre()
        self.path = np.zeros(c.dim)
        self.curve.values = [self.world.mass()]
        self._show()

    def toggle(self):
        if self.timer.isActive():
            self.timer.stop()
            self.play.setText(tr('lab.baseline.lancer', '▶ Lancer'))
        else:
            self.timer.start(40)
            self.play.setText(tr('lab.baseline.arreter', '⏸ Arrêter'))

    def advance(self, steps):
        w = self.world
        if w is None:
            return
        for _ in range(steps):
            w.step()
            now = w.centre()
            if now is not None and self.last_centre is not None:
                self.path += lenia.travel(self.last_centre, now, w.shape)
            self.last_centre = now
            self.curve.values.append(w.mass())
        if len(self.curve.values) > 4000:
            self.curve.values = self.curve.values[::2]
        self._show()

    def seen(self):
        """What is drawn: the creature re-centred and enlarged, or the whole world (ecosystems, membranes)."""
        w = self.world
        if self.follow.isChecked() and w.copies == 1 and 'membranome' not in w.c.name.lower():
            return lenia.focus(w.A, w.centre())
        return w.A

    def _show(self):
        w, c = self.world, self.world.c
        A = self.seen()
        if c.dim == 2:
            self.flat.show_values(A)
        else:
            self.volume.set_volume(volume_rgba({'a': A * .12}, {'a': True}))      # translucent: the inside stays visible
            for k, view in enumerate(self.proj):
                p = A.sum(axis=k)
                view.show_values(p / max(1e-9, p.max()))
        b = ', '.join(f'{x:.3g}' for x in c.b)
        end = 'vide' if w.mass() <= 0 else 'envahit le monde' if w.mass() > .5 * w.A.size else 'présent'
        self.info.setPlainText('\n'.join([
            c.label, f'R {c.R} · T {c.T} · pics du noyau b = {b}', f'centre de croissance m = {c.m} · largeur s = {c.s}',
            f'monde {" × ".join(str(n) for n in w.shape)}, qui se referme sur lui-même'
            + (f' · {w.copies} exemplaire(s) posé(s)' if self.copies.value() > 1 else ''),
            f'pas {w.gen} · état : {end}', f'masse {w.mass():.2f} (départ {self.curve.values[0]:.2f})',
            f'trajet du centre de masse : {np.linalg.norm(self.path):.1f} voxels = {np.linalg.norm(self.path) / c.R:.2f} R',
            '', 'Lenia ne conserve pas la masse. Rien ici n’est déclaré vivant.',
            'Source : github.com/Chakazul/Lenia, fichiers non modifiés.']))
        self.curve.update()

    # ---------- the tour: every creature of the list, one by one, a picture of each
    def picture(self, size=360):
        """The current world as one image: 2D, the field; 3D, the 3D view (when there is one) and two projections."""
        w, A = self.world, self.seen()
        if w.c.dim == 2:
            return to_image(A, size)
        parts = []
        if isinstance(self.volume, Volume) and self.volume.ok:
            self.volume.repaint()
            g = self.volume.grabFramebuffer()
            side = min(g.width(), g.height())
            parts.append(g.copy((g.width() - side) // 2, (g.height() - side) // 2, side, side).scaled(
                size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        for k in (0, 1):
            p = A.sum(axis=k)
            parts.append(to_image(p / max(1e-9, p.max()), size))
        out = QImage(size * len(parts), size, QImage.Format.Format_RGB888)
        out.fill(QColor('#14151c'))
        q = QPainter(out)
        for i, part in enumerate(parts):
            q.drawImage(i * size, 0, part)
        q.end()
        return out

    def tour_clicked(self):
        if self.tour:
            self.tour['stop'] = True
            return
        folder = QFileDialog.getExistingDirectory(self, tr('lab.baseline.dossier_ou_ranger_les_images_de_la_tourn', 'Dossier où ranger les images de la tournée'), str(Path.home()))
        if folder:
            self.start_tour(folder)

    def start_tour(self, folder, items=None):
        """Runs each creature of the list for the chosen number of steps, saves its picture, and writes catalogue.csv
        and catalogue.html. Everything goes in a new folder; nothing existing is touched."""
        if self.timer.isActive():
            self.toggle()
        items = list(items if items is not None else self.items)
        if not items:
            return None
        target = Path(folder) / time.strftime(f'tournee_{items[0].dim}D_%Y%m%d_%H%M%S')
        target.mkdir(parents=True, exist_ok=False)
        self.tour_folder = target
        self.tour = dict(items=items, i=-1, rows=[], steps=self.tour_steps.value(), stop=False, t0=time.time())
        self.tour_button.setText(tr('lab.baseline.arreter_la_tournee', 'Arrêter la tournée'))
        self.open_folder.setEnabled(True)
        self._tour_next()
        self.tour_timer.start(0)
        return target

    def _tour_next(self):
        t = self.tour
        t['i'] += 1
        if t['i'] >= len(t['items']) or t['stop']:
            return self._tour_end()
        c = t['items'][t['i']]
        if c in self.items:                               # follow along in the list
            self.names.blockSignals(True)
            self.names.setCurrentRow(self.items.index(c))
            self.names.blockSignals(False)
        self.side.setValue(self.default_side(c))
        self.load(c)
        t['lo'] = t['hi'] = self.world.mass()
        self.setWindowTitle(tr('lab.baseline.tournee_sur', 'Tournée : {v} sur {len} · {label}').format(v=t["i"] + 1, len=len(t["items"]), label=c.label))

    def _tour_tick(self):
        t, w = self.tour, self.world
        if t is None:
            return
        if t['stop']:
            return self._tour_end()
        chunk = 8 if w.c.dim == 2 else 2
        left = t['steps'] - w.gen
        gone = w.mass() <= 0 or w.mass() > .5 * w.A.size
        if left > 0 and not gone:
            self.advance(min(chunk, left))
            t['lo'], t['hi'] = min(t['lo'], min(self.curve.values[-chunk:])), max(t['hi'], max(self.curve.values[-chunk:]))
            return
        c = w.c
        n = t['i'] + 1
        name = catalogue.file_name(n, c.code)
        self.picture().save(str(self.tour_folder / name))
        trip = float(np.linalg.norm(self.path))
        t['rows'].append(dict(
            n=n, code=c.code, nom=c.name, dim=c.dim, R=c.R, T=c.T, b=', '.join(f'{x:.3g}' for x in c.b), m=c.m, s=c.s,
            exemplaires=w.copies, monde='x'.join(str(v) for v in w.shape), pas=w.gen,
            etat='vide' if w.mass() <= 0 else 'envahit le monde' if w.mass() > .5 * w.A.size else 'présent',
            masse_depart=round(self.curve.values[0], 2), masse_min=round(t['lo'], 2), masse_max=round(t['hi'], 2),
            masse_fin=round(w.mass(), 2), trajet_voxels=round(trip, 1), trajet_en_R=round(trip / c.R, 2), image=name))
        self._tour_next()

    def _tour_end(self):
        t, self.tour = self.tour, None
        self.tour_timer.stop()
        self.tour_button.setText(tr('lab.baseline.tournee_de_la_liste_avec_images', 'Tournée de la liste, avec images…'))
        self.setWindowTitle(tr('lab.baseline.reference_lenia_de_bert_chan_mit_2d_et_3', 'Référence · Lenia de Bert Chan (MIT) — 2D et 3D'))
        if t['rows']:
            dim = t['rows'][0]['dim']
            catalogue.write_csv(self.tour_folder / 'catalogue.csv', t['rows'])
            catalogue.write_html(self.tour_folder / 'catalogue.html', t['rows'], f'Créatures de Chan en {dim}D · tournée du {time.strftime("%d/%m/%Y %H:%M")}',
                                 f'{t["steps"]} pas par créature, chacune dans son monde' + (' · tournée arrêtée avant la fin.' if t['stop'] else '.'))
        self.info.appendPlainText(f'\nTournée {"arrêtée" if t["stop"] else "finie"} : {len(t["rows"])} image(s) en {time.time() - t["t0"]:.0f} s\n{self.tour_folder}\n'
                                  'Ouvre catalogue.html pour tout voir d’un coup.')

    def closeEvent(self, e):
        if self.tour:
            self.tour['stop'] = True
            self._tour_end()
        self.timer.stop()
        if hasattr(self.volume, '_cleanup'):
            self.volume._cleanup()
        e.accept()
