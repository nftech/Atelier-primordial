"""The Studies tab of the 1.25 window: every study of the project, its question, its status, its records, its
protocol and its results, and the commands the kit can run again. A command runs as its own process; its output is
shown here and it appears in the running strip. Studies 9 and 10 are their own study kits' files, unchanged (the
seals say so). Study 7 is not disclosed."""
import sys
from pathlib import Path

from PySide6.QtCore import QProcess, QUrl, Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPlainTextEdit, QPushButton,
                               QSplitter, QVBoxLayout, QWidget)

from ..i18n import tr

KIT = Path(__file__).resolve().parent.parent.parent
DOI = 'https://doi.org/10.5281/zenodo.'


def studies():
    """(number, title, status, question, protocol, results, records [(label, doi)], commands [(label, args, how long)])."""
    paper = (tr('lab.etudes.article', 'L’article, version 3'), '24926102')
    return [
        (1, tr('lab.etudes.t1', 'Première recherche'), tr('lab.etudes.s_ecrit', 'protocole écrit avant de lancer'),
         tr('lab.etudes.q1', 'Tirages au hasard, un canal : des corps tiennent-ils ?'), 'PROTOCOLE_RECHERCHE.md', 'resultats/recherche_1_3d', [paper], []),
        (2, tr('lab.etudes.t2', 'Suivre l’article'), tr('lab.etudes.s_ecrit', 'protocole écrit avant de lancer'),
         tr('lab.etudes.q2', 'Les mondes de Flow-Lenia, refaits comme publiés.'), 'PROTOCOLE_RECHERCHE_2.md', 'resultats/recherche_2', [paper], []),
        (3, tr('lab.etudes.t3', 'Des corps qui se divisent'), tr('lab.etudes.s_ecrit', 'protocole écrit avant de lancer'),
         tr('lab.etudes.q3', 'Une physique où les corps se divisent encore.'), 'PROTOCOLE_RECHERCHE_3.md', 'resultats/recherche_3', [paper], []),
        (4, tr('lab.etudes.t4', 'CRISPR et les lignées'), tr('lab.etudes.s_enregistree', 'enregistrée, menée à l’aveugle'),
         tr('lab.etudes.q4', 'Un CRISPR simulé garde-t-il plus de lignées en vie ?'), 'PROTOCOLE_RECHERCHE_4.md', 'resultats/recherche_4', [paper], []),
        (5, tr('lab.etudes.t5', 'Réplication de l’étude 4'), tr('lab.etudes.s_enregistree', 'enregistrée, menée à l’aveugle'),
         tr('lab.etudes.q5', 'L’effet de l’étude 4 tient-il sur de nouvelles graines, et sa piste ?'), 'PROTOCOLE_RECHERCHE_5.md', 'resultats/recherche_5', [paper], []),
        (6, tr('lab.etudes.t6', 'CRISPR contre un témoin'), tr('lab.etudes.s_scellee', 'scellée, menée à l’aveugle'),
         tr('lab.etudes.q6', 'CRISPR monte-t-il la diversité au-delà d’autant de nouvelles règles ?'), 'PROTOCOLE_RECHERCHE_6.md', 'sceaux/etude6',
         [(tr('lab.etudes.preenreg', 'Pré-enregistrement'), '24856157'), paper],
         [(tr('lab.etudes.c_essai', 'Essai en miniature'), ['-m', 'primordial', 'essai'], tr('lab.etudes.minutes', 'quelques minutes')),
          (tr('lab.etudes.c_etude6', 'L’étude 6, exactement'), ['-m', 'primordial', 'etude6'], tr('lab.etudes.heures', 'plusieurs heures')),
          (tr('lab.etudes.c_relance6', 'Sur de nouvelles graines (graine 1)'), ['-m', 'primordial', 'relance6', '1'], tr('lab.etudes.heures', 'plusieurs heures'))]),
        (7, tr('lab.etudes.t7', 'Étude 7'), tr('lab.etudes.s_non_divulguee', 'non divulguée'), '', '', '', [], []),
        (8, tr('lab.etudes.t8', 'Le transit fongique'), tr('lab.etudes.s_brouillon', 'brouillon, pas scellé'),
         tr('lab.etudes.q8', 'Les champignons font-ils passer la nourriture le long de leur corps ?'), '', '', [],
         [(tr('lab.etudes.c_etude8', 'Le brouillon de l’étude 8'), ['-m', 'primordial', 'etude8'], tr('lab.etudes.heures', 'plusieurs heures'))]),
        (9, tr('lab.etudes.t9', 'Des corps qui bougent seuls en 3D'), tr('lab.etudes.s_menee', 'enregistrée, menée, publiée'),
         tr('lab.etudes.q9', 'Les nouveaux corps de Helus violacula et Zelaix violacifera voyagent-ils ?'), 'PROTOCOLE_RECHERCHE_9.md', '',
         [(tr('lab.etudes.preenreg', 'Pré-enregistrement'), '25151557'), (tr('lab.etudes.resultats', 'Résultats'), '25181084')],
         [(tr('lab.etudes.c_essai9', 'Essai en miniature'), ['etude9.py', 'essai'], tr('lab.etudes.minutes', 'quelques minutes')),
          (tr('lab.etudes.c_tout9', 'L’étude entière, de nouveau'), ['etude9.py', 'tout', '@/etude9_refaite'], tr('lab.etudes.h68', '6 à 8 heures'))]),
        (10, tr('lab.etudes.t10', 'Des corps qui voyagent, un canal et trois'), tr('lab.etudes.s_archivee', 'enregistrée, menée, archivée'),
         tr('lab.etudes.q10', 'Une boule de matière devient-elle un corps qui voyage, avec un canal et avec trois ?'), 'PROTOCOLE_RECHERCHE_10.md',
         'resultats/etude_10_et_essais_exploratoires',
         [(tr('lab.etudes.preenreg', 'Pré-enregistrement'), '25197973'), (tr('lab.etudes.donnees', 'Données, graines, méthode, vidéos'), '25317469')],
         [(tr('lab.etudes.c_essai10', 'Essai en miniature'), ['etude10.py', 'essai'], tr('lab.etudes.minutes', 'quelques minutes')),
          (tr('lab.etudes.c_tout10', 'L’étude entière, de nouveau'), ['etude10.py', 'tout', '@/etude10_refaite'], tr('lab.etudes.heures', 'plusieurs heures'))]),
    ]


class Studies(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main, self.procs = main, []
        split = QSplitter(Qt.Orientation.Horizontal)
        QVBoxLayout(self).addWidget(split)
        self.list = QListWidget()
        for s in studies():
            it = QListWidgetItem(f'{s[0]} · {s[1]}')
            it.setData(Qt.ItemDataRole.UserRole, s)
            self.list.addItem(it)
        self.list.currentItemChanged.connect(self.show_study)
        split.addWidget(self.list)
        right = QWidget()
        self.rl = QVBoxLayout(right)
        self.card = QLabel()
        self.card.setWordWrap(True)
        self.card.setTextFormat(Qt.TextFormat.RichText)
        self.card.setOpenExternalLinks(True)
        self.card.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.rl.addWidget(self.card)
        self.buttons = QHBoxLayout()
        self.rl.addLayout(self.buttons)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setPlaceholderText(tr('lab.etudes.journal', 'Ce que disent les commandes lancées d’ici.'))
        self.rl.addWidget(self.log, 1)
        split.addWidget(right)
        split.setSizes([300, 800])
        self.list.setCurrentRow(9)

    def show_study(self, it, *_):
        if not it:
            return
        n, title, status, q, proto, res, recs, cmds = it.data(Qt.ItemDataRole.UserRole)
        h = f'<h2>{tr("lab.etudes.etude_n", "Étude {n}").format(n=n)} · {title}</h2><p><i>{status}</i></p>'
        if q:
            h += f'<p>{q}</p>'
        if recs:
            h += '<p>' + ' · '.join(f'<a href="{DOI}{d}">{lab}</a> (DOI 10.5281/zenodo.{d})' for lab, d in recs) + '</p>'
        if not cmds and n != 7:
            h += '<p style="color:#8a92a8">' + tr('lab.etudes.pas_de_commande', 'Le kit garde son protocole et ses résultats ; il n’a pas de commande pour la refaire.') + '</p>'
        self.card.setText(h)
        while self.buttons.count():
            w = self.buttons.takeAt(0).widget()
            if w:
                w.deleteLater()
        for label, path in ((tr('lab.etudes.protocole', 'Le protocole'), proto), (tr('lab.etudes.resultats_dossier', 'Les résultats'), res)):
            if path and (KIT / path).exists():
                b = QPushButton(label)
                b.clicked.connect(lambda _=False, p=KIT / path: QDesktopServices.openUrl(QUrl.fromLocalFile(str(p))))
                self.buttons.addWidget(b)
        for label, args, how in cmds:
            b = QPushButton(f'▶ {label} ({how})')
            b.clicked.connect(lambda _=False, a=args, lab=f'{n} · {label}': self.run(lab, a))
            self.buttons.addWidget(b)
        self.buttons.addStretch(1)

    def run(self, label, args):
        data = self.main.data_folder()
        args = [a.replace('@', str(data)) for a in args]
        p = QProcess(self)
        p.setWorkingDirectory(str(KIT))
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        p.readyReadStandardOutput.connect(lambda: self.log.appendPlainText(bytes(p.readAllStandardOutput()).decode('utf-8', 'replace').rstrip()))
        p.finished.connect(lambda *_: (self.log.appendPlainText(tr('lab.etudes.fini', '— fini : {l}').format(l=label)), self.procs.remove(rec) if rec in self.procs else None))
        rec = [label, p]
        self.procs.append(rec)
        self.log.appendPlainText(f'\n> python {" ".join(args)}')
        p.start(sys.executable, args)

    def running(self):
        out = []
        for label, p in list(self.procs):
            if p.state() != QProcess.ProcessState.NotRunning:
                out.append((tr('lab.etudes.chip', 'Étude {l}').format(l=label), None, None, False, None))
        return out

    def stop_all(self):
        for _, p in list(self.procs):
            p.kill()
            p.waitForFinished(5000)
