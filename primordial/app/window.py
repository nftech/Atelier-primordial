"""The lab's window: 3D view, three linked cuts, an oblique cut, tools, the
plan before a run, the history and the points. All texts in French."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import Qt, QThread, QTimer
from PySide6.QtGui import QAction, QColor, QPalette
from PySide6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QComboBox, QDockWidget, QDoubleSpinBox, QFileDialog,
                               QFormLayout, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QListWidget, QMainWindow, QMessageBox,
                               QPlainTextEdit, QPushButton, QRadioButton, QScrollArea, QSlider, QSpinBox, QVBoxLayout, QWidget)

from .. import VERSION, bays, budget, compare, observe, storage
from ..i18n import tr
from ..baloo_parts.matrice4d import POLES
from ..edit import diff, paint, replay
from ..geometry import disc
from ..runner import Run
from ..world import BAYS_RULES, FIELDS, MODES, SEEDS, TERRAINS, new_world, seed
from .colors import DEFAULT_VISIBLE, LAYERS, volume_rgba
from .slices import SliceView
from .volume import CpuVolume, Volume

MODE_NAMES = {'bays': tr('lab.window.bays_3d_b6_s57_controle_binaire', 'Bays 3D · B6/S5–7 (contrôle binaire)'), 'lenia': tr('lab.window.lenia_3d_temoin_continu_non_conservatif', 'Lenia 3D (témoin continu, non conservatif)'),
              'flowrt': tr('lab.window.flow_lenia_adapte_reintegration', 'Flow-Lenia adapté (réintégration)'), 'flow': tr('lab.window.transport_par_faces_tension_moyenne', 'Transport par faces (tension moyenne)'),
              'chem': tr('lab.window.chimie_a_2b3b_masse_conventionnelle', 'Chimie A+2B→3B (masse conventionnelle)')}
TERRAIN_NAMES = {'marsh': tr('lab.window.marais_chaud', 'Marais chaud'), 'fault': tr('lab.window.terres_de_failles', 'Terres de failles'), 'sea': tr('lab.window.mer_nourriciere', 'Mer nourricière'), 'open': tr('lab.window.volume_ouvert_temoin', 'Volume ouvert (témoin)'),
                 'structures': tr('lab.window.structures_coques_plans_masses_points_ch', 'Structures (coques, plans, masses, points chauds)')}
RULE_NAMES = ('5766 · B6/S5–7', '4555 · B5/S4–5')
ERODE_NAMES = (tr('lab.window.le_terrain_nest_jamais_entame', 'Le terrain n’est jamais entamé'), tr('lab.window.entame_par_le_vivant_il_devient_chaleur', 'Entamé par le vivant, il devient chaleur'), tr('lab.window.entame_par_le_vivant_il_devient_gaz', 'Entamé par le vivant, il devient gaz'))
CONTACT_NAMES = (tr('lab.window.le_terrain_est_ignore', 'Le terrain est ignoré'), tr('lab.window.la_roche_pleine_est_fermee', 'La roche pleine est fermée'), tr('lab.window.la_masse_du_terrain_compte', 'La masse du terrain compte'), tr('lab.window.la_masse_compte_au_contact_du_vivant', 'La masse compte au contact du vivant'))
SEED_NAMES = {'ring': tr('lab.window.anneau', 'Anneau'), 'pair': tr('lab.window.deux_lobes', 'Deux lobes'), 'ball': tr('lab.window.boule', 'Boule')}
POLE_NAMES = {'arts': tr('lab.window.arts', 'Arts'), 'sciences': tr('lab.window.sciences', 'Sciences'), 'savoirs': tr('lab.window.savoirs', 'Savoirs'), 'techniques': tr('lab.window.techniques', 'Techniques')}
FIELD_NAMES = {name: label for name, label, *_ in LAYERS}


class Worker(QThread):
    """Computes the plan off the window's thread; stops between two steps."""

    def __init__(self, run, steps, keep):
        super().__init__()
        self.run_, self.steps, self.keep, self.stop, self.done = run, steps, keep, False, 0

    def run(self):
        self.done = self.run_.advance(self.steps, self.keep, should_stop=lambda: self.stop)


class Window(QMainWindow):
    def __init__(self, force_cpu=False):
        super().__init__()
        self.setWindowTitle(tr('lab.window.baloo_atelier_primordial', 'Baloo · Atelier primordial {version}').format(version=VERSION))
        self.resize(1500, 920)
        self.visible = dict(DEFAULT_VISIBLE)
        self.oblique = [35., 55., 0., 0.]
        self.worker = None
        self.saved = True
        self.points, self.labels, self.shown_points = [], None, []
        self.undo, self.redo = [], []
        self.stroke = None
        self._shown = None
        self._build(force_cpu or bool(os.environ.get('PRIMORDIAL_CPU')))
        self.start(new_world(24, 'flowrt', 'marsh'), ask=False)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(40)

    # ---------- construction
    def _build(self, force_cpu):
        self.volume = CpuVolume() if force_cpu else Volume()
        if not force_cpu:
            self.volume.failed.connect(self._no_gpu)
        self.cuts = {a: SliceView(a) for a in ('xy', 'xz', 'yz', 'oblique')}
        for axis, view in self.cuts.items():
            view.pressed.connect(lambda r, c, right, v=view: self._press(v, r, c, right))
            view.dragged.connect(lambda r, c, v=view: self._drag(v, r, c))
            view.released.connect(self._release)
            view.scrolled.connect(lambda d, a=axis: self._scroll(a, d))
        centre = QWidget()
        self.grid = QGridLayout(centre)
        self.grid.setContentsMargins(4, 4, 4, 4)
        self.grid.addWidget(self.volume, 0, 0, 2, 2)
        self.grid.addWidget(self.cuts['oblique'], 2, 0, 1, 2)
        for i, a in enumerate(('xy', 'xz', 'yz')):
            self.grid.addWidget(self.cuts[a], i, 2)
        self.grid.setColumnStretch(0, 2)
        self.grid.setColumnStretch(2, 1)
        self.setCentralWidget(centre)
        bar = self.addToolBar('Projet')
        bar.setMovable(False)
        for text, slot, key in ((tr('lab.window.ouvrir', 'Ouvrir…'), self.open_project, 'Ctrl+O'), (tr('lab.window.enregistrer', 'Enregistrer…'), self.save_project, 'Ctrl+S'),
                                (tr('lab.window.annuler', '↩ Annuler'), self.do_undo, 'Ctrl+Z'), (tr('lab.window.retablir', '↪ Rétablir'), self.do_redo, 'Ctrl+Y'),
                                (tr('lab.window.reference_chan', 'Référence Chan…'), self.open_baseline, 'Ctrl+R'), (tr('lab.window.ecosysteme_mixte', 'Écosystème mixte…'), self.open_ecosystem, 'Ctrl+E'),
                                (tr('lab.window.tesseract', 'Tesseract…'), self.open_tesseract, 'Ctrl+T')):
            act = QAction(text, self)
            act.setShortcut(key)
            act.triggered.connect(slot)
            bar.addAction(act)
            setattr(self, 'act_' + key[-1].lower(), act)
        self.head = QLabel()
        bar.addSeparator()
        bar.addWidget(self.head)
        self._dock(tr('lab.window.monde_et_outils', 'Monde et outils'), Qt.DockWidgetArea.LeftDockWidgetArea, self._left())
        self._dock(tr('lab.window.point_et_observations', 'Point et observations'), Qt.DockWidgetArea.RightDockWidgetArea, self._right())
        self._dock(tr('lab.window.plan_histoire_et_journal', 'Plan, histoire et journal'), Qt.DockWidgetArea.BottomDockWidgetArea, self._bottom())

    def _dock(self, title, area, widget):
        d = QDockWidget(title, self)
        d.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetMovable | QDockWidget.DockWidgetFeature.DockWidgetFloatable)
        if area == Qt.DockWidgetArea.LeftDockWidgetArea:      # taller than a small screen: scroll, never overlap
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QScrollArea.Shape.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            scroll.setWidget(widget)
            scroll.setMinimumWidth(widget.sizeHint().width() + 18)
            widget = scroll
        d.setWidget(widget)
        self.addDockWidget(area, d)

    def _left(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        box = QGroupBox(tr('lab.window.nouveau_monde', 'Nouveau monde'))
        form = QFormLayout(box)
        self.size = QSpinBox(minimum=8, maximum=128, value=24, singleStep=8)
        self.mode = QComboBox()
        for m in MODES:
            self.mode.addItem(MODE_NAMES[m], m)
        self.mode.setCurrentIndex(2)
        self.terrain = QComboBox()
        for t in TERRAINS:
            self.terrain.addItem(TERRAIN_NAMES[t], t)
        create = QPushButton(tr('lab.window.creer_ce_monde', 'Créer ce monde'))
        create.clicked.connect(self.create)
        self.rule = QComboBox()
        self.rule.addItems(RULE_NAMES)
        self.contact = QComboBox()
        self.contact.addItems(CONTACT_NAMES)
        self.contact.setCurrentIndex(1)
        form.addRow(tr('lab.window.cote_voxels', 'Côté (voxels)'), self.size)
        form.addRow(tr('lab.window.moteur', 'Moteur'), self.mode)
        form.addRow(tr('lab.window.territoire', 'Territoire'), self.terrain)
        form.addRow(tr('lab.window.bays_regle', 'Bays : règle'), self.rule)
        form.addRow(tr('lab.window.bays_terrain', 'Bays : terrain'), self.contact)
        self.erode = QComboBox()
        self.erode.addItems(ERODE_NAMES)
        form.addRow(tr('lab.window.bays_erosion', 'Bays : érosion'), self.erode)
        self.wrap = QCheckBox(tr('lab.window.murs_pac_man_on_sort_par_une_face_on_ren', 'Murs Pac-Man : on sort par une face,\non rentre par la face opposée'))
        form.addRow(self.wrap)
        form.addRow(create)
        row = QHBoxLayout()
        self.n_gliders = QSpinBox(minimum=0, maximum=2000, value=20)
        self.n_soups = QSpinBox(minimum=0, maximum=500, value=4)
        fill = QPushButton(tr('lab.window.peupler', 'Peupler'))
        fill.clicked.connect(self.populate)
        for wdg in (QLabel(tr('lab.window.planeurs', 'planeurs')), self.n_gliders, QLabel(tr('lab.window.soupes', 'soupes')), self.n_soups, fill):
            row.addWidget(wdg)
        form.addRow(row)
        lay.addWidget(box)
        box = QGroupBox(tr('lab.window.outil_sur_une_coupe_monde_a_larret', 'Outil (sur une coupe, monde à l’arrêt)'))
        form = QFormLayout(box)
        row = QHBoxLayout()
        self.tools = QButtonGroup(self)
        for i, name in enumerate((tr('lab.window.outil_pipette', 'Pipette'), tr('lab.window.outil_pinceau', 'Pinceau'), tr('lab.window.outil_gomme', 'Gomme'))):
            b = QRadioButton(name)
            b.setChecked(i == 0)
            self.tools.addButton(b, i)
            row.addWidget(b)
        form.addRow(row)
        self.layer = QComboBox()
        for f in FIELDS:
            self.layer.addItem(FIELD_NAMES[f], f)
        self.value = QDoubleSpinBox(minimum=0, maximum=100, value=.85, singleStep=.05, decimals=2)
        self.radius = QSpinBox(minimum=0, maximum=12, value=1)
        form.addRow(tr('lab.window.calque', 'Calque'), self.layer)
        form.addRow(tr('lab.window.valeur', 'Valeur'), self.value)
        form.addRow(tr('lab.window.rayon', 'Rayon'), self.radius)
        self.seed_kind = QComboBox()
        for k in SEEDS:
            self.seed_kind.addItem(SEED_NAMES[k], k)
        inject = QPushButton(tr('lab.window.injecter_la_graine_au_curseur', 'Injecter la graine au curseur'))
        inject.clicked.connect(self.inject)
        form.addRow(tr('lab.window.graine', 'Graine'), self.seed_kind)
        form.addRow(inject)
        lay.addWidget(box)
        box = QGroupBox(tr('lab.window.calques_visibles', 'Calques visibles'))
        v = QVBoxLayout(box)
        self.checks = {}
        for name, label, colour, *_ in LAYERS:
            c = self.checks[name] = QCheckBox(label)
            c.setChecked(self.visible[name])
            c.setStyleSheet('QCheckBox { color: rgb(%d,%d,%d); }' % colour)
            c.toggled.connect(lambda on, n=name: self._layer(n, on))
            v.addWidget(c)
        self.fate = QCheckBox(tr('lab.window.bays_montrer_le_pas_suivant_sur_les_coup', 'Bays : montrer le pas suivant sur les coupes\n(vert naît · ambre reste · rouge s’éteint)'))
        self.fate.toggled.connect(lambda _: self._refresh(force=True))
        v.addWidget(self.fate)
        lay.addWidget(box)
        box = QGroupBox(tr('lab.window.coupe_oblique', 'Coupe oblique'))
        form = QFormLayout(box)
        self.sliders = []
        for i, (label, lo, hi) in enumerate(((tr('lab.window.azimut', 'Azimut'), 0, 360), (tr('lab.window.inclinaison', 'Inclinaison'), 0, 180), (tr('lab.window.rotation', 'Rotation'), 0, 360), (tr('lab.window.decalage', 'Décalage'), -64, 64))):
            s = QSlider(Qt.Orientation.Horizontal, minimum=lo, maximum=hi, value=int(self.oblique[i]))
            s.valueChanged.connect(lambda val, k=i: self._oblique(k, val))
            form.addRow(label, s)
            self.sliders.append(s)
        export = QPushButton(tr('lab.window.exporter_cette_coupe_csv', 'Exporter cette coupe (CSV)…'))
        export.clicked.connect(self.export_cut)
        form.addRow(export)
        lay.addWidget(box)
        lay.addStretch(1)
        return w

    def _right(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        self.inspector = QPlainTextEdit(readOnly=True)
        self.inspector.setMaximumHeight(190)
        lay.addWidget(QLabel(tr('lab.window.voxel_au_curseur', 'Voxel au curseur')))
        lay.addWidget(self.inspector)
        row = QHBoxLayout()
        self.obs_field = QComboBox()
        for f in ('a', 'b', 'w', 'gas'):
            self.obs_field.addItem(FIELD_NAMES[f], f)
        self.threshold = QDoubleSpinBox(minimum=.01, maximum=10, value=.2, singleStep=.05, decimals=2)
        go = QPushButton(tr('lab.window.observer', 'Observer'))
        go.clicked.connect(self.observe)
        row.addWidget(self.obs_field)
        row.addWidget(QLabel(tr('lab.window.seuil', 'seuil')))
        row.addWidget(self.threshold)
        row.addWidget(go)
        lay.addLayout(row)
        self.point_list = QListWidget()
        self.point_list.currentRowChanged.connect(self._point)
        lay.addWidget(self.point_list, 1)
        self.point_text = QPlainTextEdit(readOnly=True)
        lay.addWidget(self.point_text, 2)
        export = QPushButton(tr('lab.window.exporter_les_points_json', 'Exporter les points (JSON)…'))
        export.clicked.connect(self.export_points)
        lay.addWidget(export)
        return w

    def _bottom(self):
        w = QWidget()
        lay = QHBoxLayout(w)
        box = QGroupBox(tr('lab.window.le_plan_avant_de_lancer', 'Le plan, avant de lancer'))
        form = QFormLayout(box)
        self.steps = QSpinBox(minimum=1, maximum=100000, value=100)
        self.keep = QSpinBox(minimum=0, maximum=1000, value=10)
        self.keep.setSpecialValueText('aucun')
        self.steps.valueChanged.connect(self._plan)
        self.keep.valueChanged.connect(self._plan)
        form.addRow(tr('lab.window.pas_a_calculer', 'Pas à calculer'), self.steps)
        form.addRow(tr('lab.window.point_de_reprise_tous_les', 'Point de reprise tous les'), self.keep)
        row = QHBoxLayout()
        self.go = QPushButton(tr('lab.window.lancer_le_plan', '▶ Lancer le plan'))
        self.go.clicked.connect(self.launch)
        self.one = QPushButton(tr('lab.window.1_pas', '+1 pas'))
        self.one.clicked.connect(lambda: self.launch(1))
        self.halt = QPushButton(tr('lab.window.arreter', '⏸ Arrêter'))
        self.halt.clicked.connect(self.stop)
        for b in (self.go, self.one, self.halt):
            row.addWidget(b)
        form.addRow(row)
        lay.addWidget(box)
        self.plan_text = QPlainTextEdit(readOnly=True)
        self.plan_text.setMinimumHeight(150)
        lay.addWidget(self.plan_text, 2)
        box = QGroupBox(tr('lab.window.histoire_points_de_reprise_gardes', 'Histoire (points de reprise gardés)'))
        v = QVBoxLayout(box)
        self.timeline = QSlider(Qt.Orientation.Horizontal, minimum=0, maximum=0)
        self.timeline.valueChanged.connect(self._look)
        self.time_label = QLabel()
        self.time_label.setWordWrap(True)
        resume = QPushButton(tr('lab.window.reprendre_ici_nouvelle_branche', 'Reprendre ici (nouvelle branche)'))
        resume.clicked.connect(self.resume)
        back = QPushButton(tr('lab.window.revenir_a_letat_courant', 'Revenir à l’état courant'))
        back.clicked.connect(lambda: self._look(-1))
        v.addWidget(self.timeline)
        v.addWidget(self.time_label)
        row = QHBoxLayout()
        row.addWidget(resume)
        row.addWidget(back)
        v.addLayout(row)
        traj = QPushButton(tr('lab.window.exporter_la_trajectoire_csv', 'Exporter la trajectoire (CSV)…'))
        traj.clicked.connect(self.export_trajectory)
        v.addWidget(traj)
        lay.addWidget(box, 1)
        self.log = QPlainTextEdit(readOnly=True)
        lay.addWidget(self.log, 2)
        return w

    def open_baseline(self):
        from .baseline import Baseline
        self.baseline = Baseline(force_cpu=not isinstance(self.volume, Volume))
        from .onglets import show as on_desk
        return on_desk(self.baseline, self.baseline.windowTitle())

    def open_tesseract(self, side=32):
        from .hypercube import Hypercube
        self.hypercube = Hypercube(force_cpu=not isinstance(self.volume, Volume), side=side or 32)
        from .onglets import show as on_desk
        return on_desk(self.hypercube, self.hypercube.windowTitle())

    def open_ecosystem(self):
        from .ecosystem import Ecosystem
        self.ecosystem = Ecosystem(force_cpu=not isinstance(self.volume, Volume))
        from .onglets import show as on_desk
        return on_desk(self.ecosystem, self.ecosystem.windowTitle())

    # ---------- state
    def start(self, snapshot, ask=True, history=None, events=None):
        if ask and not self._may_leave():
            return False
        self.stop(wait=True)
        self.run = Run(snapshot)
        if history:
            self.run.history = list(history)
            self.run.events = list(events or self.run.events)
        n = snapshot.shape
        self.cursor = (n[2] // 3, n[1] // 2, n[0] // 2)
        self.looking = None
        self.points, self.labels, self.shown_points = [], None, []
        self.undo, self.redo = [], []
        self.point_list.clear()
        self.point_text.clear()
        self.sliders[3].setRange(-max(n), max(n))
        chem = snapshot.mode == 'chem'              # in the chemistry engine A is the substrate, everywhere
        self.checks['a'].setChecked(not chem)
        self.obs_field.setCurrentIndex(1 if chem else 0)
        self.saved = True
        self._say(tr('lab.window.monde_voxels', 'Monde {run_id} : {v}, {v2}, {v3}×{v4}×{v5} voxels.').format(run_id=snapshot.run_id, v=MODE_NAMES[snapshot.mode], v2=TERRAIN_NAMES[snapshot.terrain], v3=n[2], v4=n[1], v5=n[0]))
        self._plan()
        self._refresh(force=True)
        return True

    def shown(self):
        """What is on screen: a checkpoint being looked at, a stroke in progress, or the current state."""
        if self.stroke:
            return self.stroke['preview']
        return self.run.history[self.looking] if self.looking is not None else self.run.current

    def running(self):
        return self.worker is not None and self.worker.isRunning()

    def _may_leave(self):
        if self.saved:
            return True
        box = QMessageBox(self)
        box.setWindowTitle(tr('lab.window.monde_non_enregistre', 'Monde non enregistré'))
        box.setText(tr('lab.window.ce_monde_et_son_histoire_ne_sont_pas_enr', 'Ce monde et son histoire ne sont pas enregistrés. Les quitter les fait disparaître.'))
        keep = box.addButton('Enregistrer d’abord…', QMessageBox.ButtonRole.AcceptRole)
        leave = box.addButton('Quitter ce monde', QMessageBox.ButtonRole.DestructiveRole)
        box.addButton('Rester', QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is keep:
            return self.save_project()
        return box.clickedButton() is leave

    def closeEvent(self, e):
        if self._may_leave():
            self.stop(wait=True)
            self.timer.stop()
            if hasattr(self.volume, '_cleanup'):
                self.volume._cleanup()
            for name in ('baseline', 'ecosystem', 'hypercube'):
                if getattr(self, name, None) is not None:
                    getattr(self, name).close()
            e.accept()
        else:
            e.ignore()

    def _say(self, text):
        self.log.appendPlainText(time.strftime('%H:%M:%S ') + text)
        self.statusBar().showMessage(text, 8000)

    def _no_gpu(self, why):
        self._say(tr('lab.window.opengl_3_3_indisponible_rendu_de_secours', 'OpenGL 3.3 indisponible ({v}) : rendu de secours sur le processeur.').format(v=why[:80]))
        QTimer.singleShot(0, self._swap_volume)

    def _swap_volume(self):
        old, self.volume = self.volume, CpuVolume()
        self.grid.replaceWidget(old, self.volume)
        old.deleteLater()
        self._plan()
        self._refresh(force=True)

    # ---------- display
    def _tick(self):
        if self.worker is not None and not self.worker.isRunning():
            done, self.worker = self.worker.done, None
            msg = tr('lab.window.pas_calcules_tick', '{done} pas calculés · tick {tick}').format(done=done, tick=self.run.current.tick)
            if self.run.error:
                msg += f' · ARRÊT sur invariant : {self.run.error} (dernier état valide gardé)'
            self._say(msg)
            self._plan()
        self._refresh()

    def _refresh(self, force=False):
        s = self.shown()
        key = (id(s), tuple(self.cursor), tuple(self.oblique), tuple(self.visible.items()))
        if not force and key == self._shown:
            return
        new_state = force or self._shown is None or self._shown[0] != key[0] or self._shown[3] != key[3]
        self._shown = key
        self._s = s                                  # keeps the id alive while shown
        if new_state:
            self.volume.set_volume(volume_rgba(s.fields, self.visible))
        fate = None
        if self.fate.isChecked() and s.mode == 'bays':
            if getattr(self, '_fate', (None,))[0] is not s:
                try:
                    self._fate = (s, *bays.fate(s))
                except ArithmeticError:
                    self._fate = (s, None, None)
            fate = self._fate[1]
        for view in self.cuts.values():
            view.show_cut(s, self.visible, self.cursor, self.oblique, fate)
        p = self.cuts['oblique'].plane
        self.volume.set_overlay((*p['n'], float(p['n'] @ p['origin'])), self.cursor)
        x, y, z = self.cursor
        lines = [tr('lab.window.x_y_z_tick', 'x {x} · y {y} · z {z}   (tick {tick})').format(x=x, y=y, z=z, tick=s.tick)]
        lines += [f'{FIELD_NAMES[f]:<15} {float(s.fields[f][z, y, x]):.6g}' for f in FIELDS]
        if fate is not None:
            (b0, b1), (s0, s1) = BAYS_RULES[int(s.params['rule'])]
            lines += ['', tr('lab.window.voisins_vivants_sur_26', 'Voisins vivants : {int} sur 26').format(int=int(self._fate[2][z, y, x])),
                      tr('lab.window.regle_nait_de_a_reste_de_a', 'Règle : naît de {b0} à {b1}, reste de {s0} à {s1}').format(b0=b0, b1=b1, s0=s0, s1=s1) + (tr('lab.window.la_masse_du_terrain_sajoute_au_compte', ' (la masse du terrain s’ajoute au compte)') if s.params['contact'] >= 2 else ''),
                      tr('lab.window.au_pas_suivant', 'Au pas suivant : ') + (bays.FATES[int(fate[z, y, x])] or (tr('lab.window.reste_vide', 'reste vide') if s.fields['a'][z, y, x] < .5 else '—'))]
        self.inspector.setPlainText('\n'.join(lines))
        state = tr('lab.window.calcul_en_cours', 'calcul en cours') if self.running() else (tr('lab.window.vue_dun_point_de_reprise_lecture_seule', 'vue d’un point de reprise (lecture seule)') if self.looking is not None else tr('lab.window.a_larret', 'à l’arrêt'))
        ms = f' · {self.run.ms_per_step:.0f} ms/pas' if self.run.ms_per_step else ''
        self.head.setText(tr('lab.window.run_tick_masse_terrain_gaz', '  run {run_id} · tick {tick} · masse {mass:.6f} · terrain {float:.1f} · gaz {gas:.4f} · {state}{ms}').format(run_id=s.run_id, tick=s.tick, mass=s.mass(), float=float(s.fields["solid"].sum()), gas=s.gas(), state=state, ms=ms)
                          + ('' if self.saved else tr('lab.window.non_enregistre', ' · non enregistré')))
        last = len(self.run.history) - 1
        self.timeline.blockSignals(True)
        self.timeline.setMaximum(last)
        self.timeline.setValue(self.looking if self.looking is not None else last)
        self.timeline.blockSignals(False)
        self.time_label.setText(tr('lab.window.point_s_de_reprise_affiche_tick', '{v} point(s) de reprise · affiché : tick {tick}').format(v=last + 1, tick=s.tick))
        editable = not self.running() and self.looking is None
        self.go.setEnabled(editable and self._estimate.ok)
        self.one.setEnabled(editable)
        self.halt.setEnabled(self.running())
        self.act_z.setEnabled(editable and bool(self.undo))
        self.act_y.setEnabled(editable and bool(self.redo))

    def _layer(self, name, on):
        self.visible[name] = on
        self._refresh()

    def _oblique(self, k, value):
        self.oblique[k] = float(value)
        self._refresh()

    def _scroll(self, axis, d):
        if axis == 'oblique':
            self.sliders[3].setValue(self.sliders[3].value() + d)
            return
        k = {'xy': 2, 'xz': 1, 'yz': 0}[axis]
        c = list(self.cursor)
        c[k] = int(np.clip(c[k] + d, 0, self.shown().shape[::-1][k] - 1))
        self.cursor = tuple(c)
        self._refresh()

    # ---------- the plan and the run
    def _plan(self, *_):
        s = self.run.current
        self._estimate = budget.estimate(budget.Plan(s.shape, s.mode, self.steps.value(), self.keep.value(), len(self.run.history),
                                                     self.run.ms_per_step, gpu=isinstance(self.volume, Volume)))
        self.plan_text.setPlainText(budget.text(self._estimate))
        self.go.setEnabled(self._estimate.ok and not self.running() and getattr(self, 'looking', None) is None)

    def launch(self, steps=None):
        if self.running() or self.looking is not None:
            return False
        s = self.run.current
        n = steps or self.steps.value()
        e = budget.estimate(budget.Plan(s.shape, s.mode, n, self.keep.value() if not steps else 0, len(self.run.history),
                                        self.run.ms_per_step, gpu=isinstance(self.volume, Volume)))
        if not e.ok:
            self._say(tr('lab.window.plan_refuse', 'Plan refusé : ') + ' '.join(e.reasons))
            return False
        self.undo, self.redo = [], []            # the state before the run is kept as a checkpoint
        self.saved = False
        self.run.events.append(dict(type='plan', run=s.run_id, tick=s.tick, steps=n, keep_every=self.keep.value() if not steps else 0,
                                    memory=e.memory, ceiling=e.ceiling))
        self.worker = Worker(self.run, n, self.keep.value() if not steps else 0)
        self.worker.start()
        return True

    def stop(self, wait=False):
        if self.worker is not None:
            self.worker.stop = True
            if wait:
                self.worker.wait()

    def _look(self, index):
        if self.running():
            return
        self.looking = None if index < 0 or index >= len(self.run.history) - 1 and self.run.history[-1] is self.run.current else index
        self._plan()
        self._refresh()

    def resume(self):
        if self.looking is None or self.running():
            return
        new = self.run.resume_from(self.looking)
        self.looking, self.saved = None, False
        self.undo, self.redo = [], []
        self._say(tr('lab.window.reprise_au_tick_nouvelle_branche_rien_na', 'Reprise au tick {tick} : nouvelle branche {run_id}. Rien n’a été retiré de l’histoire.').format(tick=new.tick, run_id=new.run_id))
        self._plan()
        self._refresh()

    def create(self):
        n, mode, terrain = self.size.value(), self.mode.currentData(), self.terrain.currentData()
        e = budget.estimate(budget.Plan((n, n, n), mode, 1, 0, gpu=isinstance(self.volume, Volume)))
        if not e.ok:
            self._say(tr('lab.window.monde_refuse', 'Monde refusé : ') + ' '.join(e.reasons))
            return False
        return self.start(new_world(n, mode, terrain, {'rule': self.rule.currentIndex(), 'contact': self.contact.currentIndex(), 'erode': self.erode.currentIndex(), 'wrap': int(self.wrap.isChecked())}))

    def populate(self):
        """Bays only: gliders in random places and orientations, and random soups (an intervention)."""
        if not self._editable():
            return
        old = self.run.current
        if old.mode != 'bays':
            self._say(tr('lab.window.peupler_sert_au_moteur_bays_planeurs_et', 'Peupler sert au moteur Bays (planeurs et soupes binaires).'))
            return
        new, g, so = bays.populate(old, self.n_gliders.value(), self.n_soups.value(), rng_seed=len(self.run.events))
        record = diff(old, new)
        if record:
            self._commit(new, record, tool='peuplement', gliders=g, soups=so)
            self._refresh()
        self._say(tr('lab.window.planeur_s_et_soupe_s_poses_demandes_et', '{g} planeur(s) et {so} soupe(s) posés (demandés : {value} et {value2}).').format(g=g, so=so, value=self.n_gliders.value(), value2=self.n_soups.value()))

    # ---------- editing
    def _editable(self):
        if self.running():
            self._say(tr('lab.window.le_monde_calcule_arreter_avant_de_modifi', 'Le monde calcule : arrêter avant de modifier.'))
        elif self.looking is not None:
            self._say(tr('lab.window.point_de_reprise_en_lecture_seule_repren', 'Point de reprise en lecture seule : « Reprendre ici » pour le modifier.'))
        else:
            return True
        return False

    def _press(self, view, row, col, right):
        p = view.plane
        if not p['valid'][row, col]:
            return
        self.cursor = tuple(int(c) for c in p['xyz'][row, col])
        tool = 0 if right else self.tools.checkedId()
        if tool and self._editable():
            self.stroke = dict(view=view, base=self.run.current, voxels=np.empty((0, 3), int), preview=self.run.current,
                               record=None, erase=tool == 2, field=self.layer.currentData(), value=self.value.value())
            self._drag(view, row, col)
        self._refresh()

    def _drag(self, view, row, col):
        st = self.stroke
        if not st or st['view'] is not view:
            if view.plane['valid'][row, col] and not self.stroke:
                self.cursor = tuple(int(c) for c in view.plane['xyz'][row, col])
                self._refresh()
            return
        st['voxels'] = np.unique(np.vstack([st['voxels'], disc(view.plane, row, col, self.radius.value())]), axis=0)
        st['preview'], st['record'] = paint(st['base'], st['voxels'], st['field'], st['value'], st['erase'])
        self._refresh()

    def _release(self):
        st, self.stroke = self.stroke, None
        if st and st['record']:
            what = 'gomme' if st['erase'] else 'pinceau'
            self._commit(st['preview'], st['record'], tool=what, field=st['field'], value=st['value'],
                         voxels=int(sum(len(r[0]) for r in st['record'].values())))
        self._refresh()

    def _commit(self, new, record, **what):
        new = self.run.intervene(new, **what)
        self.undo.append((record, what))
        self.redo = []
        self.saved = False
        ev = self.run.events[-1]
        self._say(tr('lab.window.intervention_masse_branche', 'Intervention ({tool}) : masse {mass_before:.6f} → {mass_after:.6f} · branche {run_id}').format(tool=what['tool'], mass_before=ev['mass_before'], mass_after=ev['mass_after'], run_id=new.run_id))
        self._plan()

    def inject(self):
        if not self._editable():
            return
        old = self.run.current
        new = seed(old, self.seed_kind.currentData(), self.cursor)
        record = diff(old, new)
        if record:
            self._commit(new, record, tool='graine', kind=self.seed_kind.currentData(), at=list(self.cursor))
            self._refresh()

    def do_undo(self):
        if self.undo and self._editable():
            record, what = self.undo.pop()
            self.run.intervene(replay(self.run.current, record, True), tool='annulation', of=what['tool'])
            self.redo.append((record, what))
            self._say(tr('lab.window.annule', 'Annulé : {tool}.').format(tool=what['tool']))
            self._plan()
            self._refresh()

    def do_redo(self):
        if self.redo and self._editable():
            record, what = self.redo.pop()
            self.run.intervene(replay(self.run.current, record, False), tool='rétablissement', of=what['tool'])
            self.undo.append((record, what))
            self._say(tr('lab.window.retabli', 'Rétabli : {tool}.').format(tool=what['tool']))
            self._plan()
            self._refresh()

    # ---------- observation
    def observe(self):
        s = self.shown()
        field, th = self.obs_field.currentData(), self.threshold.value()
        labels, pts = observe.detect(s, field, th)
        cand = []
        if self.labels is not None and self.labels[0] == (field, th) and self.labels[1].shape == labels.shape:
            cand = observe.links(self.labels[1], labels)
        self.labels = ((field, th), labels, s.tick)
        self.links = cand
        self.shown_points = pts
        self.points += pts
        self.saved = self.saved and not pts
        self.point_list.clear()
        for p in pts:
            self.point_list.addItem(tr('lab.window.n_voxel_s_masse', 'n° {label} · {voxels} voxel(s) · masse {mass:.4f}').format(label=p.label, voxels=p.voxels, mass=p.mass))
        self._say(tr('lab.window.observation_au_tick_seuil_point_s_lien_s', 'Observation au tick {tick} ({v}, seuil {th}) : {len} point(s), {len2} lien(s) candidat(s) avec l’observation précédente. Le monde n’a pas été modifié.').format(tick=s.tick, v=FIELD_NAMES[field], th=th, len=len(pts), len2=len(cand)))
        return pts

    def _point(self, row):
        if not 0 <= row < len(self.shown_points):
            return
        p = self.shown_points[row]
        self.cursor = tuple(int(round(c)) for c in p.centroid_xyz)
        held = self.run.find(p.snapshot) is not None
        t = [f'Pointeur : {p.id}', 'Nature : composante connexe (6 faces) au seuil — ni entité, ni organisme',
             f'Champ {FIELD_NAMES[p.field]} · seuil {p.threshold} · tick {p.tick} · run {p.run}',
             f'Voxels {p.voxels} · masse {p.mass:.6f} · faces exposées {p.exposed_faces}',
             'Centre (x, y, z) : ' + ', '.join(f'{c:.2f}' for c in p.centroid_xyz),
             f'Boîte : {p.bbox_xyz[0]} → {p.bbox_xyz[1]}',
             f'Instantané {p.snapshot[:16]}… : ' + ('gardé, pointeur résolvable' if held else
                                                    'non gardé — résolvable seulement si un point de reprise ou un enregistrement le contient'),
             '', 'Matrice 4D (observation seulement, sans effet sur le calcul) :']
        for pole in POLES:
            m = p.poles[pole]
            t.append(f'  {POLE_NAMES[pole]} : ' + ('inconnu' if m.intensity is None else f'{m.intensity} (confiance {m.confidence})'))
        mine = [l for l in getattr(self, 'links', []) if l['target'] == p.label]
        if mine:
            t += ['', 'Liens candidats avec l’observation précédente (recouvrement, pas une filiation) :']
            t += [f"  n° {l['source']} → n° {l['target']} · recouvrement {l['overlap']:.2f} · Jaccard {l['jaccard']:.2f}" for l in mine]
        self.point_text.setPlainText('\n'.join(t))
        self._refresh()

    # ---------- files (explicit gestures only; nothing is overwritten)
    def _new_path(self, title, name, kind):
        path, _ = QFileDialog.getSaveFileName(self, title, str(Path.home() / name), kind,
                                              options=QFileDialog.Option.DontConfirmOverwrite)
        return Path(path) if path else None

    def save_project(self, path=None):
        self.stop(wait=True)
        path = path or self._new_path(tr('lab.window.enregistrer_le_projet', 'Enregistrer le projet'), time.strftime('primordial_%Y%m%d_%H%M%S.zip'), 'Projet primordial (*.zip)')
        if not path:
            return False
        snaps = list(self.run.history) + ([] if self.run.history[-1] is self.run.current else [self.run.current])
        try:
            storage.save(path, snaps, self.points, self.run.events)
        except (storage.ProjectError, OSError) as e:
            self._say(tr('lab.window.non_enregistre_2', 'Non enregistré : {e}').format(e=e))
            return False
        self.saved = True
        self._say(tr('lab.window.enregistre_instantane_s_point_s', 'Enregistré : {path} ({len} instantané(s), {len2} point(s)).').format(path=path, len=len(snaps), len2=len(self.points)))
        self._refresh(force=True)
        return True

    def open_project(self, path=None):
        if not path:
            path, _ = QFileDialog.getOpenFileName(self, tr('lab.window.ouvrir_un_projet', 'Ouvrir un projet'), str(Path.home()), 'Projet primordial (*.zip)')
        if not path:
            return False
        try:
            snaps, points, events = storage.load(path)
        except storage.ProjectError as e:
            self._say(tr('lab.window.projet_refuse_rien_na_ete_charge', 'Projet refusé : {e}. Rien n’a été chargé.').format(e=e))
            return False
        if not self.start(snaps[-1], history=snaps, events=events):
            return False
        self._say(tr('lab.window.ouvert_instantane_s_point_s_enregistres', 'Ouvert : {path} ({len} instantané(s), {len2} point(s) enregistrés dans le fichier).').format(path=path, len=len(snaps), len2=len(points)))
        return True

    def export_cut(self, path=None):
        path = path or self._new_path(tr('lab.window.exporter_la_coupe_oblique', 'Exporter la coupe oblique'), time.strftime('coupe_%Y%m%d_%H%M%S.csv'), 'CSV (*.csv)')
        if path:
            try:
                storage.export_slice_csv(path, self.shown(), self.cuts['oblique'].plane)
                self._say(tr('lab.window.coupe_exportee', 'Coupe exportée : {path}').format(path=path))
            except (storage.ProjectError, OSError) as e:
                self._say(tr('lab.window.non_exporte', 'Non exporté : {e}').format(e=e))

    def export_trajectory(self, path=None):
        """One row per kept checkpoint, measured at the field and threshold of the observation panel."""
        path = path or self._new_path(tr('lab.window.exporter_la_trajectoire', 'Exporter la trajectoire'), time.strftime('trajectoire_%Y%m%d_%H%M%S.csv'), 'CSV (*.csv)')
        if path:
            snaps = list(self.run.history) + ([] if self.run.history[-1] is self.run.current else [self.run.current])
            field, th = self.obs_field.currentData(), self.threshold.value()
            try:
                compare.write_csv(path, compare.trajectory(snaps, field, th), f'champ={field} seuil={th} composantes=6_faces')
                self._say(tr('lab.window.trajectoire_exportee_instantanes', 'Trajectoire exportée ({len} instantanés) : {path}').format(len=len(snaps), path=path))
            except OSError as e:
                self._say(tr('lab.window.non_exporte', 'Non exporté : {e}').format(e=e))

    def export_points(self, path=None):
        path = path or self._new_path(tr('lab.window.exporter_les_points', 'Exporter les points'), time.strftime('points_%Y%m%d_%H%M%S.json'), 'JSON (*.json)')
        if path:
            try:
                with open(path, 'x', encoding='utf-8') as f:
                    json.dump([p.to_json() for p in self.points], f, ensure_ascii=False, indent=1)
                self._say(tr('lab.window.point_s_exportes', '{len} point(s) exportés : {path}').format(len=len(self.points), path=path))
            except OSError as e:
                self._say(tr('lab.window.non_exporte', 'Non exporté : {e}').format(e=e))


def dark(app):
    app.setStyle('Fusion')
    p = QPalette()
    for role, colour in ((QPalette.ColorRole.Window, '#1b1c24'), (QPalette.ColorRole.Base, '#14151c'),
                         (QPalette.ColorRole.AlternateBase, '#1f2029'), (QPalette.ColorRole.Button, '#262833'),
                         (QPalette.ColorRole.Text, '#e6e6ea'), (QPalette.ColorRole.WindowText, '#e6e6ea'),
                         (QPalette.ColorRole.ButtonText, '#e6e6ea'), (QPalette.ColorRole.Highlight, '#3d6fd6'),
                         (QPalette.ColorRole.HighlightedText, '#ffffff'), (QPalette.ColorRole.ToolTipBase, '#262833'),
                         (QPalette.ColorRole.ToolTipText, '#e6e6ea'), (QPalette.ColorRole.PlaceholderText, '#8a8c99')):
        p.setColor(role, QColor(colour))
    p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor('#6d6f7c'))
    p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor('#6d6f7c'))
    app.setPalette(p)
