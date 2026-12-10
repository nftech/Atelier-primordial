"""The window of the glider search (1.17.0): try physics on this PC, keep those whose bodies move, check them.

Nothing is written before « Lancer la recherche »: then a new folder in Documents/Atelier primordial/planeurs/
(essais.jsonl, one line per trial as it ends; meilleurs/ at the end). « Vérifier A1 » runs the criterion exactly on
the chosen physics (three seeds, 1 200 steps, cube of 40: long on a small PC). « Garder ce monde » writes it to
Documents/Atelier primordial/mondes_trouves/, and the live world lists it after the nine kept worlds. A physics is
kept because its bodies moved in a few trials: it is a candidate, not a discovery.
"""
import json
import time
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import QLabel, QListWidget, QHBoxLayout, QPushButton, QSpinBox, QFormLayout, QVBoxLayout, QWidget

from .. import cherche_planeurs as CP, univers3d as U
from ..i18n import tr
from .vivant import default_folder, found_folder, presets


class Worker(QThread):
    step = Signal(int, int, object)

    def __init__(self, job):
        super().__init__()
        self.job, self.halt, self.result, self.error = job, False, None, None

    def run(self):
        try:
            self.result = self.job(self)
        except Exception as e:                                   # shown, never hidden
            self.error = f'{type(e).__name__} : {e}'
        self.step.emit(-1, 0, None)


class PlaneurSearch(QWidget):
    def __init__(self, base=None, found=None):
        super().__init__()
        self.setWindowTitle(tr('lab.planeurs.chercher_des_planeurs_atelier_primordial', 'Chercher des planeurs — Atelier primordial'))
        self.resize(900, 700)
        self.base = Path(base) if base else default_folder().parent / 'planeurs'
        self.found = Path(found) if found else found_folder()
        self.worker, self.best = None, []
        form = QFormLayout()
        self.count = QSpinBox(); self.count.setRange(1, 2000); self.count.setValue(60)
        self.seed = QSpinBox(); self.seed.setRange(0, 2 ** 31 - 1); self.seed.setValue(int(time.time()) % 1000000)
        form.addRow(tr('lab.planeurs.nombre_d_essais_environ_1_min_chacun_ici', 'Nombre d\'essais (environ 1 min chacun ici, deux mondes par essai ; à mesurer sur ce PC)'), self.count)
        form.addRow(tr('lab.planeurs.graine', 'Graine'), self.seed)
        note = QLabel(tr('lab.planeurs.chaque_essai_une_physique_deux_mondes_cu', 'Chaque essai : une physique, deux mondes (cube de 32 aux murs ouverts, quelques taches de matière au '
                      'hasard, 600 pas), et la moyenne de leurs scores. Le score : combien de rayons le meilleur corps ferait en 1 000 pas, en entier s\'il va droit '
                      'sans perdre sa matière. On part des neuf mondes, puis un tiers de physiques nouvelles et deux tiers de '
                      'variations des meilleures. Un monde gardé est un candidat : « Vérifier A1 » le teste pour de bon.'))
        note.setWordWrap(True)
        buttons = QHBoxLayout()
        self.go = QPushButton(tr('lab.planeurs.lancer_la_recherche', 'Lancer la recherche')); self.go.clicked.connect(self.start)
        self.halt = QPushButton(tr('lab.planeurs.arreter', 'Arrêter')); self.halt.clicked.connect(self.stop); self.halt.setEnabled(False)
        self.check = QPushButton(tr('lab.planeurs.verifier_a1', 'Vérifier A1')); self.check.clicked.connect(self.confirm); self.check.setEnabled(False)
        self.keep = QPushButton(tr('lab.planeurs.garder_ce_monde', 'Garder ce monde')); self.keep.clicked.connect(self.keep_world); self.keep.setEnabled(False)
        for b in (self.go, self.halt, self.check, self.keep):
            buttons.addWidget(b)
        self.list = QListWidget()
        self.list.currentRowChanged.connect(lambda _=0: (self.check.setEnabled(self._picked() is not None),
                                                         self.keep.setEnabled(self._picked() is not None)))
        self.status = QLabel(tr('lab.planeurs.rien_n_est_ecrit_avant_lancer_la_recherc', "Rien n'est écrit avant « Lancer la recherche ». Les recherches vont dans : {base}").format(base=self.base))
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        v = QVBoxLayout(self)
        v.addLayout(form)
        v.addWidget(note)
        v.addLayout(buttons)
        v.addWidget(self.status)
        v.addWidget(self.list, 1)

    def _picked(self):
        i = self.list.currentRow()
        return self.best[i] if 0 <= i < len(self.best) else None

    def start(self):
        count, seed, base = self.count.value(), self.seed.value(), self.base
        self.best, self.lines = [], []
        self.list.clear()

        def job(w):
            return CP.search(base, count, presets(), seed=seed, stop=lambda: w.halt,
                             progress=lambda k, c, line, f: w.step.emit(k, c, dict(line, dossier=str(f))))
        self.worker = Worker(job)
        self.worker.step.connect(self.progress)
        self.go.setEnabled(False)
        self.halt.setEnabled(True)
        self.status.setText(tr('lab.planeurs.recherche_lancee', 'Recherche lancée…'))
        self.worker.start()

    def stop(self):
        if self.worker is not None:
            self.worker.halt = True
            self.status.setText(tr('lab.planeurs.arret_demande_l_essai_en_cours_se_termin', 'Arrêt demandé : l\'essai en cours se termine, ce qui est fait est gardé.'))

    def progress(self, k, count, line):
        if k >= 0 and line is not None:
            self.lines.append(line)
            self.status.setText(tr('lab.planeurs.essai_sur_score_dossier', 'Essai {k} sur {count} : {nom} · score {score:.2f} · dossier {dossier}').format(k=k, count=count, nom=line['nom'], score=line['score'], dossier=line['dossier']))
            return
        self.go.setEnabled(True)
        self.halt.setEnabled(False)
        if self.worker.error:
            self.status.setText(tr('lab.planeurs.erreur', 'Erreur : {error}').format(error=self.worker.error))
            return
        folder = self.worker.result
        if isinstance(folder, Path) and (folder / 'meilleurs').exists():
            self.best = [json.loads(p.read_text(encoding='utf-8')) for p in sorted((folder / 'meilleurs').glob('*.json'))]
            self.list.clear()
            for b in self.best:
                m = b.get('meilleur_corps') or {}
                self.list.addItem(tr('lab.planeurs.score', '{name} · score {score:.2f}').format(name=b['name'], score=b['score']) + (
                    tr('lab.planeurs.rayons_pour_1_000_pas_droiture_matiere', ' · {get:.2f} rayons pour 1 000 pas, droiture {get2:.2f}, matière {v}').format(get=m.get('rayons_par_fenetre', 0), get2=m.get('droit', 0), v='stable' if m.get('matiere_stable') else 'qui change') if m else ''))
            self.status.setText(tr('lab.planeurs.recherche_terminee_choisissez_un_monde_p', 'Recherche terminée : {folder}. Choisissez un monde pour le vérifier ou le garder.').format(folder=folder))
        elif isinstance(folder, list):                                      # a confirmation
            n = sum(len(x) for x in folder)
            self.status.setText(tr('lab.planeurs.a1_verifie_sur_trois_graines_corps_le_re', "A1 vérifié sur trois graines : {n} corps le remplissent ({join} par graine). Rien n'est déclaré vivant.").format(n=n, join=', '.join(str(len(x)) for x in folder)))

    def confirm(self):
        b = self._picked()
        if b is None:
            return
        s = U.from_json(b['settings'])
        self.worker = Worker(lambda w: CP.confirm(s))
        self.worker.step.connect(self.progress)
        self.go.setEnabled(False)
        self.status.setText(tr('lab.planeurs.verification_de_a1_pour_trois_graines_de', 'Vérification de A1 pour {name} : trois graines de 1 200 pas…').format(name=b['name']))
        self.worker.start()

    def keep_world(self):
        b = self._picked()
        if b is None:
            return None
        self.found.mkdir(parents=True, exist_ok=True)
        stem = time.strftime('%Y-%m-%d_%Hh%Mm%S') + '_planeur'
        path = self.found / f'{stem}.json'
        i = 2
        while True:
            try:
                with open(path, 'x', encoding='utf-8') as f:
                    json.dump(dict(name=b['name'].replace('Planeur ?', 'Trouvé'), score=b['score'], settings=b['settings']),
                              f, ensure_ascii=False, indent=1)
                break
            except FileExistsError:
                path = self.found / f'{stem}_{i}.json'
                i += 1
        self.status.setText(tr('lab.planeurs.garde_le_monde_vivant_le_montre_dans_sa', 'Gardé : {path}. Le monde vivant le montre dans sa liste au prochain lancement.').format(path=path))
        return path

    def closeEvent(self, e):
        if self.worker is not None and self.worker.isRunning():
            self.worker.halt = True
            self.worker.wait(60000)
        super().closeEvent(e)
