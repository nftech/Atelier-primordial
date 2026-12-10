"""The two chambers' windows (1.20.0): contamination and sterilization, for the dishes of the bench and the live
world. What they do is in chambres.py; here, what the person chooses. Every change is done between two steps of the
world, and counted: the matter added or taken away enters its count of everything.
"""
from pathlib import Path

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QListWidget,
                               QListWidgetItem, QPushButton)

from .. import boite as B, chambres as CH, especes, etats
from ..i18n import tr

KINDS = (('banque', tr('lab.chambres_ui.espece_de_la_banque', 'Espèce de la banque')), ('corps', tr('lab.chambres_ui.corps_garde_boite_de_petri', 'Corps gardé (boîte de Petri)')), ('motif', tr('lab.chambres_ui.motif_garde_organite', 'Motif gardé (organite)')),
         ('cristal', tr('lab.chambres_ui.structure_cristallisee', 'Structure cristallisée')), ('monde', tr('lab.chambres_ui.un_monde_entier', 'Un monde entier')))
PLACES = (('pres', tr('lab.chambres_ui.pres_du_corps_boite_au_point_des_coupes', 'près du corps (boîte) · au point des coupes (monde vivant)')), ('centre', tr('lab.chambres_ui.au_centre', 'au centre')), ('hasard', tr('lab.chambres_ui.au_hasard', 'au hasard')))


def _note(text):
    lab = QLabel(text)
    lab.setWordWrap(True)
    lab.setStyleSheet('color: #8a92a8; font-size: 11px;')
    return lab


class _Targets(QListWidget):
    """The open worlds, ticked or not."""
    def __init__(self, bench, chosen):
        super().__init__()
        self.ends = bench.ends()
        chosen = list(chosen)
        for e in self.ends:
            it = QListWidgetItem(e.name())
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if any(e == c for c in chosen) else Qt.CheckState.Unchecked)
            self.addItem(it)
        self.setMaximumHeight(160)

    def ticked(self):
        return [e for k, e in enumerate(self.ends) if self.item(k).checkState() == Qt.CheckState.Checked]


class Sterilisation(QDialog):
    """Every living cell stops: the core of the bodies becomes rock, the rest of the matter hard food where it lies."""
    def __init__(self, bench, chosen=()):
        super().__init__(bench)
        self.bench, self.jobs, self.folder = bench, [], None
        self.setWindowTitle(tr('lab.chambres_ui.chambre_de_sterilisation', 'Chambre de stérilisation'))
        form = QFormLayout(self)
        form.addRow(_note(tr('lab.chambres_ui.intro_sterilisation', 'La vie s\'arrête dans les mondes cochés : le cœur des corps (la matière dense entourée de matière) devient '
                          'roche, tout le reste devient nourriture dure dans le terrain, à sa place. La matière devenue roche sort du '
                          'compte ; la nourriture dure y reste. Ce qui reste est une structure cristallisée : elle peut servir de '
                          'terrain à un nouveau monde, ou contaminer un autre. On ne revient pas en arrière, sauf par l\'état d\'avant.')))
        self.targets = _Targets(bench, chosen)
        form.addRow(tr('lab.chambres_ui.mondes', 'Mondes'), self.targets)
        self.keep = QCheckBox(tr('lab.chambres_ui.garder_la_structure_comme_cristal_dossie', 'Garder la structure comme cristal (dossier « cristaux »)'))
        self.keep.setChecked(True)
        self.before = QCheckBox(tr('lab.chambres_ui.garder_l_etat_d_avant_dossier_sauvegarde', 'Garder l\'état d\'avant (dossier « sauvegardes »)'))
        self.before.setChecked(True)
        form.addRow(self.keep)
        form.addRow(self.before)
        self.said = QLabel()
        self.said.setWordWrap(True)
        self.said.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        b = QPushButton(tr('lab.chambres_ui.steriliser', 'Stériliser'))
        b.clicked.connect(self.go)
        form.addRow(b)
        form.addRow(self.said)
        self.resize(560, 420)

    def go(self):
        ends = self.targets.ticked()
        if not ends:
            self.said.setText(tr('lab.chambres_ui.coche_au_moins_un_monde', 'Coche au moins un monde.'))
            return None
        self.folder = CH.new_save_folder(self.bench.saves, 'avant_sterilisation') if self.before.isChecked() else None
        crystals = self.bench.crystals if self.keep.isChecked() else None
        self.jobs = []
        for e in ends:
            before = e.ask_state('avant_sterilisation') if self.folder else None
            self.jobs.append((e, before, e.ask(CH.do_sterilize(crystals, e.name(), dict(monde=e.name())), tr('lab.chambres_ui.sterilisation_2', 'stérilisation'))))
        self.said.setText(tr('lab.chambres_ui.sterilisation_demandee', 'Stérilisation demandée…'))
        self.bench.wait_for([j for _, b, k in self.jobs for j in (b, k) if j], self._done)
        return self.jobs

    def _done(self):
        lines, pieces = [], []
        for k, (e, before, job) in enumerate(self.jobs):
            if before is not None and before.done and not before.error:
                arrays, meta = before.result['etat']
                path = etats.write(arrays, meta, etats.new_path(self.folder, meta['pas'], f'{k + 1:02d}_{especes._safe(e.name())[:40]}'))[0]
                pieces.append(dict(quoi=e.name(), fichiers=[str(path)]))
            if not job.done or job.error:
                lines.append(f"{e.name()} : impossible ({job.error or 'pas de réponse'})")
                continue
            r = job.result
            lines.append(f"{e.name()} : {r['roche_cases']} cases de roche, {r['nourriture_dure']:.2f} de nourriture dure"
                         + (f" · cristal : {Path(r['cristal']).name}" if r.get('cristal') else ''))
        if self.folder is not None:
            CH.write_manifest(self.folder, pieces)
            lines.append(f'États d\'avant : {self.folder}')
        self.said.setText('\n'.join(lines))
        self.bench.say(tr('lab.chambres_ui.sterilisation', 'Stérilisation : ') + ' · '.join(lines[:2]))


class Contamination(QDialog):
    """Put something into running worlds: a banked species, a kept body or motif, a crystal, or a whole world."""
    def __init__(self, bench, chosen=()):
        super().__init__(bench)
        self.bench, self.jobs, self.wait_source = bench, [], None
        self.setWindowTitle(tr('lab.chambres_ui.chambre_de_contamination', 'Chambre de contamination'))
        form = QFormLayout(self)
        form.addRow(_note(tr('lab.chambres_ui.intro_contamination', 'Choisis ce qui contamine, combien, où, et dans quels mondes. La matière ajoutée est comptée (comme la pipette) ; '
                          'les règles qui arrivent sont suivies. Un cristal pose sa roche (jamais sur de la matière) et sa nourriture dure. '
                          'Un monde entier est mêlé case par case, ramené à la taille de la cible, centre sur centre. Il faut le même '
                          'nombre de noyaux et de canaux. La dose et les places sont des propositions.')))
        self.kind = QComboBox()
        for key, label in KINDS:
            self.kind.addItem(label, key)
        self.kind.activated.connect(lambda _: self.fill())
        form.addRow(tr('lab.chambres_ui.quoi', 'Quoi'), self.kind)
        row = QHBoxLayout()
        self.source = QComboBox()
        self.source.setMinimumWidth(320)
        other = QPushButton(tr('lab.chambres_ui.autre_fichier', 'Autre fichier…'))
        other.clicked.connect(self.pick_file)
        row.addWidget(self.source, 1)
        row.addWidget(other)
        form.addRow(tr('lab.chambres_ui.lequel', 'Lequel'), row)
        self.dose = QDoubleSpinBox(decimals=2, minimum=.05, maximum=4., singleStep=.05)
        self.dose.setValue(1.)
        form.addRow(tr('lab.chambres_ui.dose_fois_la_matiere_d_origine', 'Dose (fois la matière d\'origine)'), self.dose)
        self.place = QComboBox()
        for key, label in PLACES:
            self.place.addItem(label, key)
        form.addRow(tr('lab.chambres_ui.ou', 'Où'), self.place)
        self.targets = _Targets(bench, chosen)
        form.addRow(tr('lab.chambres_ui.dans', 'Dans'), self.targets)
        b = QPushButton(tr('lab.chambres_ui.contaminer', 'Contaminer'))
        b.clicked.connect(self.go)
        form.addRow(b)
        self.said = QLabel()
        self.said.setWordWrap(True)
        self.said.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        form.addRow(self.said)
        self.resize(620, 520)
        self.fill()

    # ---------- the sources
    def fill(self):
        kind, bench = self.kind.currentData(), self.bench
        items = []
        if kind == 'banque' and bench.bank:
            items = [((tr('lab.vivant.exemple_prefixe', 'Exemple · ') if e.get('exemple') else '') + e['nom'], ('banque', e))
                     for e in especes.load_banks(bench.bank)]
        elif kind == 'corps':
            items = [(f'Boîte ouverte : {p.name()}', ('boite', p.dish)) for p in bench.panels]
            if bench.base.exists():
                items += [(f'Gardé : {f.parent.name}', ('fichier_boite', f)) for f in sorted(bench.base.glob('*/boite.npz'), reverse=True)[:150]]
        elif kind == 'motif' and bench.worlds.exists():
            items = [(f'{f.parent.parent.name} · {f.stem}', ('motif', f)) for f in sorted(bench.worlds.glob('*/motifs/motif_*.npz'), reverse=True)[:300]]
        elif kind == 'cristal' and bench.crystals.exists():
            items = [(f"{meta['nom']} · {p.name}", ('cristal', p)) for p, meta in CH.list_crystals(bench.crystals)]
        elif kind == 'monde':
            items = [(f'{e.name()}, tel qu\'il est maintenant', ('fin', e)) for e in bench.ends()]
        self.source.clear()
        for label, data in items:
            self.source.addItem(label, data)
        if not items:
            self.source.addItem(tr('lab.chambres_ui.rien_de_garde_ici_autre_fichier', '— rien de gardé ici : « Autre fichier… » —'), None)
        self.dose.setValue(.25 if kind == 'monde' else 1.)
        self.place.setEnabled(kind not in ('cristal', 'monde'))

    def pick_file(self):
        kind = self.kind.currentData()
        start = {'corps': self.bench.base, 'motif': self.bench.worlds, 'cristal': self.bench.crystals}.get(kind, self.bench.saves)
        filters = {'corps': 'Boîtes (boite.npz *.npz)', 'motif': 'Motifs (motif_*.npz)', 'cristal': 'Cristaux (cristal_*.npz)',
                   'monde': 'Points de reprise (etat_*.npz depart.npz)', 'banque': 'Espèces de la banque (*.json)'}[kind]
        path, _ = QFileDialog.getOpenFileName(self, tr('lab.chambres_ui.choisir', 'Choisir'), str(start if Path(start).exists() else Path.home()), filters)
        if path:
            self.add_file(path)

    def add_file(self, path):
        """A file chosen by hand, as a source (also for the tests)."""
        kind, path = self.kind.currentData(), Path(path)
        data = {'corps': ('fichier_boite', path), 'motif': ('motif', path), 'cristal': ('cristal', path), 'monde': ('etat', path)}.get(kind)
        if kind == 'banque':
            entry = next((e for e in especes.load_bank(path.parent) if Path(e['fichier']) == path), None)
            data = ('banque', entry) if entry else None
        if data is None:
            self.said.setText(tr('lab.chambres_ui.pas_lisible_ici', '{name} : pas lisible ici.').format(name=path.name))
            return
        if self.source.count() == 1 and self.source.itemData(0) is None:
            self.source.clear()
        self.source.addItem(tr('lab.chambres_ui.fichier', 'Fichier : {name}').format(name=path.name), data)
        self.source.setCurrentIndex(self.source.count() - 1)

    # ---------- contaminating
    def go(self):
        data, ends = self.source.currentData(), self.targets.ticked()
        if not ends:
            self.said.setText(tr('lab.chambres_ui.coche_au_moins_un_monde_ou_contaminer', 'Coche au moins un monde où contaminer.'))
            return None
        if not data:
            self.said.setText(tr('lab.chambres_ui.choisis_ce_qui_contamine', 'Choisis ce qui contamine.'))
            return None
        what, x = data
        dose, place = self.dose.value(), self.place.currentData()
        try:
            if what == 'fin':                                     # a running world: its state first, between two of its steps
                job = x.ask_state('contamination')
                self.wait_source = job
                self.said.setText(tr('lab.chambres_ui.etat_de_demande', 'État de « {name} » demandé…').format(name=x.name()))
                self.bench.wait_for([job], lambda: self._from_world(job, x.name(), [e for e in ends if e != x], dose))
                return job
            if what == 'etat':
                arrays, meta = CH.read_state(x)
                return self._mix(self._other(arrays, meta, Path(x).stem), ends, dose)
            if what == 'cristal':
                c = CH.load_crystal(x)
                return self._send([(e, e.ask(CH.do_crystal(c), 'cristal')) for e in ends], f"cristal {c['nom']}")
            if what == 'banque':
                sample = CH.sample_of_species(x, dose, self.bench.next_seed())
            elif what == 'boite':
                sample = CH.sample_of_dish(x, dose)
            elif what == 'fichier_boite':
                sample = CH.sample_of_dish(B.load(x), dose)
            else:
                sample = CH.sample_of_motif(x, dose)
        except Exception as e:
            self.said.setText(tr('lab.chambres_ui.impossible_2', 'Impossible : {e}').format(e=e))
            return None
        return self._send([(e, e.ask(CH.do_put(sample, e.where(place), self.bench.next_seed()), 'contamination')) for e in ends],
                          sample['quoi'])

    @staticmethod
    def _other(arrays, meta, name):
        box = meta.get('boite') or {}
        return dict(A=arrays['A'], G=arrays['G'], P=arrays['P'], Q=arrays['Q'], noms=list(box.get('noms') or []), nom=box.get('nom') or name)

    def _from_world(self, job, name, ends, dose):
        if not job.done or job.error:
            self.said.setText(tr('lab.chambres_ui.impossible', 'Impossible : {v}').format(v=job.error or 'pas de réponse'))
            return
        if not ends:
            self.said.setText(tr('lab.chambres_ui.un_monde_ne_se_contamine_pas_avec_lui_me', 'Un monde ne se contamine pas avec lui-même : coche un autre monde.'))
            return
        arrays, meta = job.result['etat']
        self._mix(self._other(arrays, meta, name), ends, dose)

    def _mix(self, other, ends, dose):
        return self._send([(e, e.ask(CH.do_mix(other, dose, f"le monde « {other['nom']} »"), 'contamination')) for e in ends],
                          f"monde {other['nom']}")

    def _send(self, jobs, what):
        self.jobs = jobs
        self.said.setText(tr('lab.chambres_ui.contamination_par_demandee', 'Contamination par {what} demandée…').format(what=what))
        self.bench.wait_for([j for _, j in jobs], lambda: self._done(what))
        return jobs

    def _done(self, what):
        lines = []
        for e, job in self.jobs:
            if not job.done or job.error:
                lines.append(f"{e.name()} : impossible ({job.error or 'pas de réponse'})")
            else:
                r = job.result
                lines.append(f"{e.name()} : {r.get('delta', 0.):+.2f} de matière" + (f", {len(r['arrivees'][0])} règle(s)" if r.get('arrivees') else ''))
        self.said.setText(f'{what} :\n' + '\n'.join(lines))
        self.bench.say(tr('lab.chambres_ui.contamination_par', 'Contamination par {what} : ').format(what=what) + ' · '.join(lines[:2]))
