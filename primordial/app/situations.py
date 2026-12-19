"""The window of the situations (1.14.0, SITUATIONS.cmd): draw situations, look at one, run a series on this PC.

Nothing is written before « Lancer la série »: then a new folder in Documents/Atelier primordial/series/, one
folder per world inside it, serie.csv filled as each world ends. « Arrêter » ends the series after the current step
of the current world; what was done is kept.
"""
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (QCheckBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QListWidget, QPushButton,
                               QSpinBox, QVBoxLayout, QWidget)

from .. import serie, situations as S
from ..i18n import tr
from .vivant import default_folder, presets


def pixmap(rgb):
    rgb = np.ascontiguousarray(rgb)
    img = QImage(rgb.data, rgb.shape[1], rgb.shape[0], 3 * rgb.shape[1], QImage.Format.Format_RGB888)
    return QPixmap.fromImage(img.copy())


class Runner(QThread):
    done = Signal(int, int, object, str)

    def __init__(self, kwargs):
        super().__init__()
        self.kwargs, self.halt, self.folder, self.error = kwargs, False, None, None

    def run(self):
        try:
            self.folder = serie.run(stop=lambda: self.halt, progress=lambda k, c, line, f: self.done.emit(k, c, line, str(f)),
                                    **self.kwargs)
        except Exception as e:                                  # shown, never hidden
            self.error = f'{type(e).__name__} : {e}'
            self.done.emit(-1, 0, None, '')


class Situations(QWidget):
    def __init__(self, base=None):
        super().__init__()
        self.setWindowTitle(tr('lab.situations.situations_automatiques_atelier_primordi', 'Situations automatiques — Atelier primordial'))
        self.resize(1100, 860)
        self.base = Path(base) if base else default_folder().parent / 'series'
        self.presets = presets()
        self.runner = None
        form = QFormLayout()
        self.count = QSpinBox(); self.count.setRange(1, 500); self.count.setValue(12)
        self.steps = QSpinBox(); self.steps.setRange(50, 200000); self.steps.setSingleStep(500); self.steps.setValue(2000)
        self.side = QSpinBox(); self.side.setRange(16, 128); self.side.setSingleStep(8); self.side.setValue(40)
        self.seed = QSpinBox(); self.seed.setRange(0, 2 ** 31 - 1); self.seed.setValue(int(time.time()) % 1000000)
        form.addRow(tr('lab.situations.nombre_de_mondes', 'Nombre de mondes'), self.count)
        form.addRow(tr('lab.situations.pas_par_monde', 'Pas par monde'), self.steps)
        form.addRow(tr('lab.situations.cote_du_cube_cases', 'Côté du cube (cases)'), self.side)
        form.addRow(tr('lab.situations.graine_de_la_serie_la_meme_graine_refait', 'Graine de la série (la même graine refait les mêmes situations)'), self.seed)
        uses = QGroupBox(tr('lab.situations.ce_que_les_formes_dessinent', 'Ce que les formes dessinent'))
        ul = QHBoxLayout(uses)
        self.uses = {}
        for key, text in (('murs', tr('lab.situations.murs_barrieres_et_trous', 'Murs, barrières et trous')), ('matiere', tr('lab.situations.ou_la_matiere_commence', 'Où la matière commence')), ('champs', tr('lab.situations.nourriture_chaleur_lumiere', 'Nourriture, chaleur, lumière'))):
            self.uses[key] = QCheckBox(text); self.uses[key].setChecked(True); ul.addWidget(self.uses[key])
        forms = QGroupBox(tr('lab.situations.les_formes', 'Les formes'))
        fl = QHBoxLayout(forms)
        self.forms = {}
        for key, text in (('vagues', tr('lab.situations.vagues', 'Vagues')), ('chaos', tr('lab.situations.chaos_lorenz_logistique', 'Chaos (Lorenz, logistique)')), ('bezier', tr('lab.situations.courbes_et_nappes_de_bezier', 'Courbes et nappes de Bézier'))):
            self.forms[key] = QCheckBox(text); self.forms[key].setChecked(True); fl.addWidget(self.forms[key])
        self.events = QCheckBox(tr('lab.situations.des_evenements_en_cours_de_route_un_trou', 'Des événements en cours de route : un trou s\'ouvre, une barrière monte, une vague de nourriture passe, la lumière s\'éteint'))
        self.events.setChecked(True)
        buttons = QHBoxLayout()
        self.look = QPushButton(tr('lab.situations.apercu_d_une_situation', 'Aperçu d\'une situation')); self.look.clicked.connect(self.preview)
        self.go = QPushButton(tr('lab.situations.lancer_la_serie', 'Lancer la série')); self.go.clicked.connect(self.start)
        self.halt = QPushButton(tr('lab.situations.arreter', 'Arrêter')); self.halt.clicked.connect(self.stop); self.halt.setEnabled(False)
        gliders = QPushButton(tr('lab.situations.chercher_des_planeurs', 'Chercher des planeurs…')); gliders.clicked.connect(self.show_gliders)
        for b in (self.look, self.go, self.halt, gliders):
            buttons.addWidget(b)
        self.picture = QLabel(tr('lab.situations.l_apercu_montre_trois_plans_par_le_milie', 'L\'aperçu montre trois plans par le milieu du cube : murs en gris, matière dans la couleur de sa règle, '
                              'réserves de nourriture en vert, de chaleur en orange.'))
        self.picture.setWordWrap(True)
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.picture.setMinimumHeight(330)
        self.recipe = QLabel(); self.recipe.setWordWrap(True)
        self.recipe.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.status = QLabel(tr('lab.situations.rien_n_est_ecrit_avant_lancer_la_serie_l', "Rien n'est écrit avant « Lancer la série ». Les séries vont dans : {base}").format(base=self.base))
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.results = QListWidget()
        v = QVBoxLayout(self)
        v.addLayout(form)
        v.addWidget(uses)
        v.addWidget(forms)
        v.addWidget(self.events)
        v.addLayout(buttons)
        v.addWidget(self.picture)
        v.addWidget(self.recipe)
        v.addWidget(self.status)
        v.addWidget(self.results, 1)
        self._preview_rng = None

    def chosen(self):
        uses = tuple(k for k, c in self.uses.items() if c.isChecked())
        forms = tuple(k for k, c in self.forms.items() if c.isChecked()) or S.FORMS
        return uses, forms

    def preview(self):
        """A situation drawn from the series' seed, one after another at each click: built, not run, not written."""
        uses, forms = self.chosen()
        if self._preview_rng is None or getattr(self, '_preview_seed', None) != self.seed.value():
            self._preview_rng, self._preview_seed = np.random.default_rng(self.seed.value()), self.seed.value()
        recipe = S.draw(self._preview_rng, self.side.value(), self.steps.value(), len(self.presets), uses, forms, self.events.isChecked())
        name, base = self.presets[recipe['monde']]
        u = S.build(recipe, base)
        self.picture.setPixmap(pixmap(S.picture(u)))
        self.recipe.setText(f'{name} · ' + S.describe(recipe) + tr('lab.situations.murs_du_cube', ' · murs {v:.0f} % du cube').format(v=u.S.mean() * 100))
        return u

    def start(self):
        uses, forms = self.chosen()
        self.results.clear()
        self.runner = Runner(dict(base_folder=self.base, count=self.count.value(), steps=self.steps.value(), n=self.side.value(),
                                  seed=self.seed.value(), presets=self.presets, uses=uses, forms=forms, events=self.events.isChecked()))
        self.runner.done.connect(self.progress)
        self.runner.finished.connect(self.finished)
        self.go.setEnabled(False)
        self.halt.setEnabled(True)
        self.status.setText(tr('lab.situations.serie_lancee', 'Série lancée…'))
        self.runner.start()

    def stop(self):
        if self.runner is not None:
            self.runner.halt = True
            self.status.setText(tr('lab.situations.arret_demande_le_monde_en_cours_s_arrete', 'Arrêt demandé : le monde en cours s\'arrête au prochain pas, ce qui est fait est gardé.'))

    def progress(self, k, count, line, folder):
        if k < 0:
            self.status.setText(tr('lab.situations.erreur', 'Erreur : {error}').format(error=self.runner.error))
            return
        if line is None:
            self.status.setText(tr('lab.situations.monde_sur_en_cours_dossier', 'Monde {v} sur {count} en cours · dossier : {folder}').format(v=k + 1, count=count, folder=folder))
            return
        self.results.addItem(tr('lab.situations.corps_divisions_durables_organites_murs', '{situation} · {corps} corps, {divisions} divisions ({durables} durables), {organites} organites · murs {v}, matière {v2} · {secondes:.0f} s · écart {ecart_conservation}').format(situation=line['situation'], corps=line['corps'], divisions=line['divisions'], durables=line['durables'], organites=line['organites'], v=line['murs'] or '—', v2=line['matiere'] or '—', secondes=line['secondes'], ecart_conservation=line['ecart_conservation']))
        self.status.setText(tr('lab.situations.mondes_sur_faits_dossier', '{k} mondes sur {count} faits · dossier : {folder}').format(k=k, count=count, folder=folder))

    def finished(self):
        self.go.setEnabled(True)
        self.halt.setEnabled(False)
        if self.runner is not None and self.runner.folder is not None:
            self.status.setText(tr('lab.situations.serie_terminee_serie_csv_un_dossier_par', "Série terminée : {folder} (serie.csv, un dossier par monde). Rien n'est déclaré vivant.").format(folder=self.runner.folder))

    def show_gliders(self):
        from .planeurs import PlaneurSearch
        if getattr(self, 'gliders', None) is None:
            self.gliders = PlaneurSearch()
        from .onglets import show as on_desk
        return on_desk(self.gliders, self.gliders.windowTitle(), 'moitie')

    def closeEvent(self, e):
        if self.runner is not None and self.runner.isRunning():
            self.runner.halt = True
            self.runner.wait(30000)
        super().closeEvent(e)
