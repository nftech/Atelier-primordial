"""The bank of motifs (1.13.0, key O in the live world): every organite kept by the worlds that were recorded.

Each recorded world writes its ended organites to its folder, in motifs/ (carnet.Carnet.motifs). This window only
reads them: newest first, with their picture (the plane that best holds the path, the host and the motif outlined,
the path inside the host in yellow, its last place in white) and their numbers. Nothing is written here.
"""
import json
from ..i18n import tr
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QCheckBox, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton, QSplitter,
                               QVBoxLayout, QWidget)


def read(root):
    """[(path, facts)] of every motif under root (the folder of the worlds), newest first. Unreadable files are skipped."""
    out = []
    for path in Path(root).glob('*/motifs/motif_*.json'):
        try:
            facts = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if isinstance(facts, dict) and isinstance(facts.get('mesures'), dict):
            out.append((path, facts))
    return sorted(out, key=lambda x: (x[0].stat().st_mtime, x[0].name), reverse=True)


def title(facts):
    m = facts['mesures']
    return (f"{facts.get('monde', '?')} · motif {m.get('numero')} · règle {m.get('regle')} · "
            f"{m.get('parcours', 0):.1f} cases · {m.get('courant', '')}" + (' · traverse' if m.get('traverse') else ''))


def details(facts):
    m = facts['mesures']
    lines = [f"Monde : {facts.get('monde', '?')}",
             f"Règle du motif : {m.get('regle')} ; règle principale de son hôte : {m.get('regle_hote')}",
             f"Suivi du pas {m.get('debut')} au pas {m.get('fin')} ({m.get('duree')} pas, {m.get('regards')} regards)",
             f"Taille au dernier regard : {m.get('cases')} cases, dans le corps {m.get('hote')} de {m.get('hote_cases')} cases",
             f"Parcours dans son hôte, en ligne droite : {m.get('parcours', 0):.1f} cases ; à travers sa matière : {m.get('a_travers', 0):.1f} cases",
             f"Vitesse : {m.get('vitesse', 0):.1f} cases par 100 pas ; {m.get('courant', '')}"
             + (f" (il va {m['rapport_au_courant']:.1f} fois aussi vite que sa matière)" if m.get('rapport_au_courant') is not None else ''),
             'Il a traversé son hôte : à travers sa matière, plus loin que le rayon de l\'hôte.' if m.get('traverse')
             else "Il n'a pas traversé son hôte : à travers sa matière, moins loin que le rayon de l'hôte.",
             f"Changements de corps : {m.get('changements_hote', 0)}"]
    if facts.get('P') is not None:
        lines.append(f"Les nombres de sa règle sont gardés ({len(facts['P'])} poids P, {len(facts.get('Q') or [])} poids Q).")
    return '\n'.join(lines)


class MotifBank(QWidget):
    def __init__(self, root):
        super().__init__()
        self.root = Path(root)
        self.setWindowTitle(tr('lab.banque_motifs.banque_de_motifs_organites', 'Banque de motifs (organites)'))
        self.resize(1100, 720)
        self.items = []
        self.list = QListWidget()
        self.list.currentRowChanged.connect(self.pick)
        self.only = QCheckBox(tr('lab.banque_motifs.seulement_ceux_qui_traversent_leur_hote', 'Seulement ceux qui traversent leur hôte'))
        self.only.toggled.connect(self.reload)
        again = QPushButton(tr('lab.banque_motifs.relire', 'Relire'))
        again.clicked.connect(self.reload)
        self.count = QLabel()
        left = QWidget()
        lv = QVBoxLayout(left)
        top = QHBoxLayout()
        top.addWidget(self.only)
        top.addWidget(again)
        lv.addLayout(top)
        lv.addWidget(self.count)
        lv.addWidget(self.list)
        self.picture = QLabel(tr('lab.banque_motifs.choisissez_un_motif', 'Choisissez un motif.'))
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.picture.setMinimumSize(400, 400)
        self.text = QLabel()
        self.text.setWordWrap(True)
        self.text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        note = QLabel(tr('lab.banque_motifs.image_le_plan_qui_contient_le_mieux_son', 'Image : le plan qui contient le mieux son chemin ; son hôte et lui sont cernés de blanc ; son chemin '
                      'dans son hôte en jaune, sa dernière place en blanc. Rien ici n\'est déclaré vivant.'))
        note.setWordWrap(True)
        right = QWidget()
        rv = QVBoxLayout(right)
        rv.addWidget(self.picture, 1)
        rv.addWidget(self.text)
        rv.addWidget(note)
        split = QSplitter()
        split.addWidget(left)
        split.addWidget(right)
        split.setSizes([450, 650])
        QVBoxLayout(self).addWidget(split)
        self.reload()

    def reload(self, *_):
        everything = read(self.root)
        self.items = [x for x in everything if not self.only.isChecked() or x[1]['mesures'].get('traverse')]
        self.list.clear()
        for path, facts in self.items:
            QListWidgetItem(title(facts), self.list)
        self.count.setText(tr('lab.banque_motifs.motifs_gardes_dans', '{len} motifs gardés dans {root}').format(len=len(everything), root=self.root) if everything else
                           tr('lab.banque_motifs.aucun_motif_encore_ils_sont_gardes_quand', "Aucun motif encore : ils sont gardés quand le monde est enregistré et qu'un organite se termine."))
        if self.items:
            self.list.setCurrentRow(0)
        else:
            self.picture.setText(tr('lab.banque_motifs.choisissez_un_motif', 'Choisissez un motif.'))
            self.text.setText('')

    def pick(self, row):
        if not 0 <= row < len(self.items):
            return
        path, facts = self.items[row]
        png = path.with_suffix('.png')
        pix = QPixmap(str(png)) if png.exists() else QPixmap()
        if pix.isNull():
            self.picture.setText(tr('lab.banque_motifs.pas_d_image_pour_ce_motif', 'Pas d\'image pour ce motif.'))
        else:
            self.picture.setPixmap(pix.scaled(self.picture.size(), Qt.AspectRatioMode.KeepAspectRatio,
                                              Qt.TransformationMode.FastTransformation))
        self.text.setText(details(facts))
