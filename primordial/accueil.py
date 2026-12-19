"""The launcher: everything the kit does, one click each, in one window. The default when the kit starts.

    python -m primordial            (or Atelier primordial.cmd, or ./atelier-primordial.sh)

Menus: File (the data folder, open it, choose another), Settings (the look of the pictures), Language (six),
Help (manual, paper, Discord, licence, about). Long tasks run beside the window, their lines shown below; one at
a time, and each can be stopped (the studies resume where they were when started again).
"""
import sys
from pathlib import Path

import numpy as np
from PySide6.QtCore import QProcess, QProcessEnvironment, Qt, QUrl
from PySide6.QtGui import QAction, QActionGroup, QDesktopServices, QFont, QImage, QPixmap
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QFrame,
                               QGridLayout, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton,
                               QScrollArea, QSizePolicy, QSlider, QSpinBox, QToolButton, QVBoxLayout, QWidget)

from . import VERSION, rendu
from .langues import LANGUAGES, save_settings, settings, t
from .i18n import tr

ROOT = Path(__file__).resolve().parent.parent
DOI = 'https://doi.org/10.5281/zenodo.24926102'
DISCORD = 'https://discord.gg/6xhWtqsrdd'
SAMPLE = Path(__file__).resolve().parent / 'data' / 'apercu_bocal.png'


def data_folder():
    from .app.vivant import default_folder
    return default_folder().parent


def picture_of(r, side):
    img = QImage(str(SAMPLE)).convertToFormat(QImage.Format.Format_RGB888)
    w, h = img.width(), img.height()
    a = np.frombuffer(img.constBits(), np.uint8, count=img.bytesPerLine() * h).reshape(h, img.bytesPerLine())[:, :w * 3]
    a = rendu.apply(a.reshape(h, w, 3).copy(), r)
    q = QImage(a.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()
    return QPixmap.fromImage(q).scaled(side, side, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)


class Settings(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(t('Settings'))
        self.r = rendu.current()
        self.fond = QComboBox()
        self.fond.addItem(t('light'), 'clair')
        self.fond.addItem(t('dark'), 'sombre')
        self.fond.setCurrentIndex(0 if self.r['fond'] == 'clair' else 1)
        self.traits = QSlider(Qt.Orientation.Horizontal)
        self.traits.setRange(0, 100)
        self.traits.setValue(int(round(float(self.r['traits']) * 100)))
        self.couleurs = QSlider(Qt.Orientation.Horizontal)
        self.couleurs.setRange(40, 120)
        self.couleurs.setValue(int(round(float(self.r['couleurs']) * 100)))
        self.qualite = QComboBox()
        for key, name in (('fin', t('fine')), ('tres_fin', t('very fine')), ('minutieux', t('finest (slow)'))):
            self.qualite.addItem(name, key)
        self.qualite.setCurrentIndex(max(0, self.qualite.findData(self.r['qualite'])))
        self.preview = QLabel()
        self.preview.setMinimumSize(300, 300)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        form = QFormLayout()
        form.addRow(QLabel(t('Look of the pictures (window, kept pictures, web pages)')))
        form.addRow(t('Background'), self.fond)
        form.addRow(t('Lines between colours'), self.traits)
        form.addRow(t('Colour strength'), self.couleurs)
        form.addRow(t('Shading of kept pictures'), self.qualite)
        bb = QDialogButtonBox()
        bb.addButton(t('Save'), QDialogButtonBox.ButtonRole.AcceptRole)
        bb.addButton(t('Cancel'), QDialogButtonBox.ButtonRole.RejectRole)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        left.addLayout(form)
        left.addStretch(1)
        left.addWidget(bb)
        lay.addLayout(left, 1)
        lay.addWidget(self.preview)
        for w in (self.fond, self.qualite):
            w.currentIndexChanged.connect(self.show_preview)
        for w in (self.traits, self.couleurs):
            w.valueChanged.connect(self.show_preview)
        self.show_preview()

    def value(self):
        return dict(fond=self.fond.currentData(), traits=self.traits.value() / 100, couleurs=self.couleurs.value() / 100,
                    qualite=self.qualite.currentData())

    def show_preview(self, *_):
        self.preview.setPixmap(picture_of(dict(rendu.DEFAULT, **self.value()), 300))


class SeedBox(QDialog):
    """The settings of « Study 6 on new seeds », in a small box of their own (1.22.0): the master seed and the number
    of seeds per physics. Opened by the small button beside that row, so the launcher keeps its room for the buttons."""
    def __init__(self, parent, seed, per):
        super().__init__(parent)
        self.setWindowTitle(tr('lab.accueil.graines_titre', 'Graines de « Étude 6 sur de nouvelles graines »'))
        form = QFormLayout(self)
        form.addRow(QLabel(tr('lab.accueil.graines_aide', 'La graine maîtresse tire toutes les graines de la relance ; '
                                                          'le même nombre redonne les mêmes mondes.'), wordWrap=True))
        self.seed = QSpinBox()
        self.seed.setRange(1, 2 ** 31 - 1)
        self.seed.setValue(int(seed))
        self.per = QSpinBox()
        self.per.setRange(1, 20)
        self.per.setValue(int(per))
        form.addRow(t('Master seed'), self.seed)
        form.addRow(t('Seeds per physics'), self.per)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        form.addRow(bb)


class Launcher(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{t('Atelier primordial · open kit')} {VERSION}")
        self.proc, self.task, self.viewer = None, '', None
        self.build_menus()
        central = QWidget()
        lay = QVBoxLayout(central)
        top = QHBoxLayout()
        self.cover = QLabel()
        self.cover.setPixmap(picture_of(rendu.current(), 150))
        title = QLabel(f"<b style='font-size:20px'>Atelier primordial</b> · {VERSION}<br>"
                       f"{t('A 3D artificial-life world in Python. Watch it, play with it, run its studies again. Nothing here is declared alive.')}")
        title.setWordWrap(True)
        top.addWidget(self.cover)
        top.addWidget(title, 1)
        lay.addLayout(top)
        grid = QVBoxLayout()
        grid.setSpacing(6)
        self.seed = QSpinBox()                          # kept, not shown: the small box below reads and sets them
        self.seed.setRange(1, 2 ** 31 - 1)
        self.seed.setValue(int(settings().get('graine', 1234)))
        self.per = QSpinBox()
        self.per.setRange(1, 20)
        self.per.setValue(2)
        rows = [
            (tr('lab.accueil.modeles', 'Les modèles des chercheurs'), tr('lab.accueil.modeles_quoi2', 'Lenia, Flow-Lenia, MaCE… à côté de Rouxel Lenia+ : les lancer, les comparer, les corriger.'), lambda: self.window('modeles')),
            (tr('lab.accueil.monde_vivant', 'Le monde vivant'), tr('lab.accueil.monde_vivant_quoi', 'Rouxel Lenia+ en 3D : choisir ou créer un monde, le regarder, la paillasse et la pipette, localiser une espèce, les champignons.'), lambda: self.window('vivant')),
            (tr('lab.accueil.espace', 'Les planeurs en espace ouvert'), tr('lab.accueil.espace_quoi', 'Les planeurs publics, ou tout monde de l’étude 10, dans des boîtes de Petri sans murs, au même zoom : la boîte suit le corps et écrit des points de reprise.'), lambda: self.window('espace')),
            (t('Open the lab'), tr('lab.accueil.atelier_quoi', 'Le laboratoire des voxels : créer un monde case par case, le pinceau, la gomme, la pipette, les coupes, le plan.'), lambda: self.window('atelier')),
            (t('Look and play'), t('The worlds of the paper, the mouse only, and the game.'), self.look),
            (t('Library of species'), t('Every species of every saved world, as cards with their family tree.'), lambda: self.window('bibliotheque')),
            (t('Situations'), t('Situations drawn and run in series.'), lambda: self.window('situations')),
            (t('Petri bench, double blind'), t('The bench in the console, in double blind.'), lambda: self.run('banc', [])),
            (t('Study 8, fungal transit (draft)'), t('A protocol open for comment, not sealed. Several hours.'), lambda: self.run('etude8', [])),
            (t('Check the kit'), t('Study 6 in miniature, a few minutes.'), lambda: self.run('essai', [])),
            (t('Study 6, exactly'), t('Same seeds, same key, to the verdict. About 2 to 3 hours.'), lambda: self.run('etude6', [])),
            (t('Study 6 on new seeds'), t('Your master seed; exploratory. About 2 to 3 hours for 2 seeds per physics.'), self.relance),
            (t('Film frames'), t('Worlds that move and the views of the jar. About an hour.'), lambda: self.run('film', [str(data_folder())])),
            (t('Pictures of the paper'), t('The capture run of the paper. A few minutes.'), lambda: self.run('images', [str(data_folder())])),
            (t('Web page to host yourself'), t('Turn a film capture into a page any web host can serve.'), self.web),
            (t('Export a study to CSV'), t('Every number of a finished study, for any spreadsheet.'), self.csv),
            (t('Check a game'), t('Replay a game file and check its score and fingerprint.'), self.check_game),
        ]
        for i, (name, what, fn) in enumerate(rows):          # one line a button: the button, then what it does (1.22.0)
            line = QHBoxLayout()
            line.setContentsMargins(0, 0, 0, 0)
            line.setSpacing(12)
            b = QPushButton(name)
            b.setFixedWidth(250)
            b.clicked.connect(fn)
            line.addWidget(b, 0, Qt.AlignmentFlag.AlignVCenter)
            lab = QLabel(what)
            lab.setWordWrap(True)
            line.addWidget(lab, 1)
            if fn == self.relance:                       # its seeds behind a small button
                self.seeds_b = QToolButton(text='⚙ ' + tr('lab.accueil.graines_bouton', 'Graines…'))
                self.seeds_b.setToolTip(tr('lab.accueil.graines_bouton_aide', 'La graine maîtresse et le nombre de graines par physique'))
                self.seeds_b.clicked.connect(self.edit_seeds)
                line.addWidget(self.seeds_b, 0, Qt.AlignmentFlag.AlignVCenter)
            grid.addLayout(line)
        grid.addStretch(1)
        rows_w = QWidget()
        rows_w.setLayout(grid)
        scroll = QScrollArea()                           # every line readable, whatever the window's size (1.22.0)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(rows_w)
        lay.addWidget(scroll, 1)
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        lay.addWidget(line)
        status = QHBoxLayout()
        self.state = QLabel(t('Data folder: {p}').format(p=data_folder()))
        self.stop_b = QPushButton(t('Stop'))
        self.stop_b.setEnabled(False)
        self.stop_b.clicked.connect(self.stop)
        status.addWidget(self.state, 1)
        status.addWidget(self.stop_b)
        lay.addLayout(status)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setFont(QFont('Consolas, Menlo, monospace', 9))
        self.log.setMaximumBlockCount(5000)
        self.log.setMinimumHeight(70)
        self.log.setMaximumHeight(150)
        lay.addWidget(self.log)
        self.setCentralWidget(central)
        self.resize(980, 860)

    # ---- menus ----
    def build_menus(self):
        m = self.menuBar()
        f = m.addMenu(t('File'))
        for name, fn in ((t('Open the data folder'), self.open_folder), (t('Choose the data folder…'), self.choose_folder),
                         (tr('lab.accueil.raccourci_bureau', 'Raccourci sur le bureau'), self.make_shortcut)):
            a = QAction(name, self)
            a.triggered.connect(fn)
            f.addAction(a)
        f.addSeparator()
        q = QAction(t('Quit'), self)
        q.triggered.connect(self.close)
        f.addAction(q)
        s = m.addMenu(t('Settings'))
        a = QAction(t('Settings…'), self)
        a.triggered.connect(self.edit_settings)
        s.addAction(a)
        from . import theme
        nightly = QAction(tr('lab.accueil.mode_nuit', 'Mode nuit'), self, checkable=True)
        nightly.setChecked(theme.night())
        nightly.toggled.connect(lambda on: theme.set_night(QApplication.instance(), on))
        s.addAction(nightly)
        lang = m.addMenu(t('Language'))
        group = QActionGroup(self)
        from . import i18n
        current = i18n.chosen()
        for code, name in i18n.available():                    # every variant found: the kit's, then your private ones (1.22.0)
            a = QAction(name, self, checkable=True)
            a.setChecked(code == current)
            a.triggered.connect(lambda _=False, c=code: self.set_language(c))
            group.addAction(a)
            lang.addAction(a)
        h = m.addMenu(t('Help'))
        for name, fn in ((t('Manual'), self.manual), (t('The paper (Zenodo)'), lambda: QDesktopServices.openUrl(QUrl(DOI))),
                         (t('Discord'), lambda: QDesktopServices.openUrl(QUrl(DISCORD))),
                         (t('Licence'), lambda: self.open_file(ROOT / 'LICENSE')), (t('About'), self.about)):
            a = QAction(name, self)
            a.triggered.connect(fn)
            h.addAction(a)

    def open_file(self, p):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))

    def open_folder(self):
        f = data_folder()
        f.mkdir(parents=True, exist_ok=True)
        self.open_file(f)

    def make_shortcut(self):
        """File menu (1.22.0): a shortcut with the Atelier's icon on the desktop, that opens this launcher."""
        from . import icone
        made, why = icone.shortcut()
        title = tr('lab.accueil.raccourci_bureau', 'Raccourci sur le bureau')
        if made:
            QMessageBox.information(self, title, tr('lab.accueil.raccourci_fait', 'Raccourci posé, avec l\'icône :\n{paths}')
                                    .format(paths='\n'.join(str(p) for p in made)))
        elif why == 'macOS':
            QMessageBox.information(self, title, tr('lab.accueil.raccourci_mac', 'Pas encore sous macOS : ouvrez l\'atelier '
                                    'avec atelier-primordial.sh, dans le Terminal.'))
        else:
            QMessageBox.warning(self, title, tr('lab.accueil.raccourci_echec', 'Le raccourci n\'a pas pu être posé ({why}). '
                                'À la main : clic droit sur « Atelier primordial.cmd », Envoyer vers, Bureau ; puis Propriétés, '
                                'Changer d\'icône, et choisissez {ico}.').format(why=why, ico=icone.ICO))

    def choose_folder(self):
        d = QFileDialog.getExistingDirectory(self, t('Choose the data folder…'), str(data_folder()))
        if d:
            save_settings(dossier=d)
            self.state.setText(t('Data folder: {p}').format(p=data_folder()))

    def set_language(self, code):
        from .i18n import base
        short = base(code).split('-')[0]
        save_settings(variante=code, langue=short if short in dict(LANGUAGES) else 'en')
        QMessageBox.information(self, t('Language'), t('The language changes when the window opens again.'))

    def edit_settings(self):
        d = Settings(self)
        if d.exec() == QDialog.DialogCode.Accepted:
            save_settings(rendu=d.value())
            self.cover.setPixmap(picture_of(rendu.current(), 150))
            self.state.setText(t('Settings saved. Windows opened from now on use them.'))

    def manual(self):
        lang = settings().get('langue', 'en')
        for name in (f'MANUEL_{lang.upper()}.pdf', 'MANUAL_EN.pdf', 'MANUEL_FR.pdf', 'README.md'):
            p = ROOT / 'docs' / name if name.endswith('.pdf') else ROOT / name
            if p.exists():
                return self.open_file(p)

    def about(self):
        QMessageBox.about(self, t('About'), f"Atelier primordial {VERSION}<br>Sébastien Rouxel, 2026 · MIT<br>"
                                            f"<a href='{DOI}'>{DOI}</a><br>Lenia: Bert Wang-Chak Chan · Flow-Lenia: Plantec et al.")

    # ---- tasks ----
    def look(self):
        from .app.onglets import host
        if host() is not None:                                  # 1.25.11: on the desk of the window
            return host().open_tool('regarder')
        from .regarder import Window
        self.viewer = Window()
        self.viewer.show()

    def window(self, what):
        """A window of the lab, in its own process: the launcher stays free (1.22.0). In the 1.25 window, the tool
        comes onto its desk instead (1.25.11): nothing opens elsewhere."""
        from .app.onglets import host
        key = dict(modeles='modeles', vivant='vivant', atelier='atelier', bibliotheque='bibliotheque', situations='situations',
                   espace='paillasse').get(what)
        if host() is not None and key is not None:
            host().open_tool(key)
            self.log.appendPlainText(f'\n> {what}: ' + t('on the desk'))
            return
        res = QProcess.startDetached(sys.executable, ['-m', 'primordial', what], str(ROOT))
        ok = res[0] if isinstance(res, tuple) else bool(res)           # PySide6 answers (started, pid)
        self.log.appendPlainText(f'\n> python -m primordial {what}' + ('' if ok else f'  ({t("could not start")})'))

    def edit_seeds(self):
        box = SeedBox(self, self.seed.value(), self.per.value())
        if box.exec():
            self.seed.setValue(box.seed.value())
            self.per.setValue(box.per.value())
            save_settings(graine=self.seed.value())

    def relance(self):
        save_settings(graine=self.seed.value())
        self.run('relance6', [str(self.seed.value()), '--par-physique', str(self.per.value())])

    def web(self):
        d = QFileDialog.getExistingDirectory(self, t('Choose a film capture folder (capture_film_…)'), str(data_folder()))
        if d:
            self.run('web', [d])

    def csv(self):
        d = QFileDialog.getExistingDirectory(self, t('Choose a finished study folder'), str(data_folder()))
        if d:
            self.run('csv', [d])

    def check_game(self):
        p, _ = QFileDialog.getOpenFileName(self, t('Choose a game file (partie_….json)'), str(data_folder()), 'partie_*.json (*.json)')
        if p:
            self.run('verifier_partie', [p])

    def run(self, what, args):
        if self.proc is not None:
            QMessageBox.information(self, '', t('One task at a time: stop the running one first.'))
            return
        self.task = what
        self.proc = QProcess(self)
        env = QProcessEnvironment.systemEnvironment()
        env.insert('PYTHONIOENCODING', 'utf-8')
        env.insert('PYTHONUNBUFFERED', '1')
        self.proc.setProcessEnvironment(env)
        self.proc.setWorkingDirectory(str(ROOT))
        self.proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.proc.readyReadStandardOutput.connect(self.read)
        self.proc.finished.connect(self.done)
        self.log.appendPlainText(f'\n> python -m primordial {what} {" ".join(args)}')
        self.state.setText(t('Running: {w}').format(w=what))
        self.stop_b.setEnabled(True)
        self.proc.start(sys.executable, ['-m', 'primordial', what] + args)

    def read(self):
        text = bytes(self.proc.readAllStandardOutput()).decode('utf-8', 'replace')
        self.log.insertPlainText(text)
        self.log.ensureCursorVisible()

    def done(self, *_):
        stopped = self.proc.exitStatus() != QProcess.ExitStatus.NormalExit
        self.state.setText((t('Stopped: {w} (it resumes where it was when started again)') if stopped else t('Finished: {w}')).format(w=self.task))
        self.proc, self.task = None, ''
        self.stop_b.setEnabled(False)

    def stop(self):
        if self.proc is not None:
            self.proc.kill()

    def closeEvent(self, e):
        self.stop()
        if self.viewer is not None:
            self.viewer.close()
        super().closeEvent(e)


def main():
    app = QApplication.instance() or QApplication(sys.argv)
    from . import icone
    icone.apply(app)                               # the Atelier's icon on every window, and in the taskbar (1.22.0)
    from .presse import install
    install(app)                                   # Ctrl+C and Ctrl+V everywhere (1.22.0)
    from . import theme
    theme.apply(app)                               # night mode, on unless turned off (1.22.0)
    from .bienvenue import ask
    ask(app)                                       # the first launch only: the language and a name (1.22.0)
    w = Launcher()
    w.show()
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
