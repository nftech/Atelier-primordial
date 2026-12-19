"""The Robustness tab of the 1.25 window: the lab's refinement test (robustesse.py) for a glider, a lead or a mined
world, the three settings side by side, live: the reference, half the time step, a grid 1.5 times finer. The verdict
comes in the strip's colours: green holds, orange holds in space or in time only, red an artefact or still.
Results go to <data folder>/robustesse/. Nothing is written over. Nothing here is declared alive."""
import time

from PySide6.QtCore import QThread, Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from .. import films as F
from .. import robustesse as R
from ..i18n import tr
from .apercu import to_image

COLOURS = {'holds': '#4fd1a5', 'space': '#f2a65a', 'time': '#f2a65a', 'artefact': '#ef6b6b', 'still': '#ef6b6b'}


def mode_names():
    return {'ref': tr('lab.robustesse.ref', 'Référence : cube de 32, pas de temps du monde'),
            'half': tr('lab.robustesse.half', 'Pas de temps divisé par deux'),
            'fine': tr('lab.robustesse.fine', 'Grille 1,5 fois plus fine, noyaux 1,5 fois plus larges')}


def verdict_text(v):
    return {'holds': tr('lab.robustesse.v_holds', 'Il tient quand le temps et l’espace sont affinés.'),
            'space': tr('lab.robustesse.v_space', 'Il tient quand l’espace est affiné, pas le temps.'),
            'time': tr('lab.robustesse.v_time', 'Il tient quand le temps est affiné, pas l’espace.'),
            'artefact': tr('lab.robustesse.v_artefact', 'Il ne voyage qu’au réglage de référence : un artefact de la grille.'),
            'still': tr('lab.robustesse.v_still', 'Il ne voyage pas au réglage de référence.')}[v]


class Runner(QThread):
    def __init__(self, source, folder):
        super().__init__()
        self.source, self.folder = source, folder
        self.stop, self.paused, self.test, self.error, self.images, self.result = False, False, None, None, {}, None

    def run(self):
        try:
            self.test = R.Test(self.source, self.folder)
            drawn = 0.
            while not self.test.done() and not self.stop:
                if self.paused:
                    time.sleep(.2)
                    continue
                self.test.tick(5.)
                if time.time() - drawn > .6:                       # the pictures: twice a second at most
                    drawn = time.time()
                    for m, s in self.test.settings.items():
                        Tm = s.u.A.sum(0)
                        level = max(float(Tm.max()) * .6, 1e-6)
                        self.images[m] = to_image(F.volume_picture(s.u.rgba(level=level, show='canaux'), 150, zoom=1.))
            self.test.save()
            self.result = self.test.results()
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'


class Robustness(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main, self.runner, self.queue = main, None, []
        lay = QVBoxLayout(self)
        self.title = QLabel('<b>' + tr('lab.robustesse.titre', 'Tester la robustesse') + '</b>')
        lay.addWidget(self.title)
        note = QLabel(tr('lab.robustesse.note', 'Le même départ dans trois réglages, sur le même temps physique, comme le test du labo : '
                                                'le cube de 32 de l’étude 10, puis un pas de temps divisé par deux, puis une grille 1,5 fois '
                                                'plus fine. Un réglage est réussi quand le corps voyage selon la règle du tournoi '
                                                '(15 cases ou plus, rectitude 0,5 ou plus). Exploratoire : un essai par réglage.'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8;')
        lay.addWidget(note)
        grid = QGridLayout()
        self.pics, self.facts = {}, {}
        for i, (m, name) in enumerate(mode_names().items()):
            head = QLabel('<b>' + name + '</b>')
            head.setWordWrap(True)
            grid.addWidget(head, 0, i)
            pic = QLabel()
            pic.setMinimumSize(220, 220)
            pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pic.setStyleSheet('background:#0b0e14;border-radius:8px;color:#9aa5ad')
            grid.addWidget(pic, 1, i)
            fact = QLabel()
            fact.setWordWrap(True)
            grid.addWidget(fact, 2, i)
            self.pics[m], self.facts[m] = pic, fact
        lay.addLayout(grid, 1)
        self.verdict = QLabel(tr('lab.robustesse.vide', 'Choisissez un planeur dans l’onglet Planeurs, puis « Tester sa robustesse ».'))
        self.verdict.setWordWrap(True)
        self.verdict.setStyleSheet('font-size: 15px; padding: 8px; border-radius: 8px;')
        lay.addWidget(self.verdict)
        row = QHBoxLayout()
        self.stop_btn = QPushButton(tr('lab.poste.arreter', 'Arrêter'))
        self.stop_btn.clicked.connect(self.stop_all)
        folder = QPushButton(tr('lab.poste.dossier', 'Le dossier'))
        folder.clicked.connect(lambda: self.main.folder_of(self.folder()))
        row.addWidget(self.stop_btn)
        row.addWidget(folder)
        row.addStretch(1)
        lay.addLayout(row)
        self.timer = QTimer(self, interval=400)
        self.timer.timeout.connect(self.tick)
        self.timer.start()

    def folder(self):
        return self.main.data_folder() / 'robustesse'

    def test(self, source):
        """Test this source now, or after the one being tested."""
        if self.runner and self.runner.isRunning():
            self.queue.append(source)
            return
        self.title.setText('<b>' + tr('lab.robustesse.titre_de', 'Robustesse : {n}').format(n=source['nom']) + '</b>')
        self.verdict.setText(tr('lab.robustesse.en_cours', 'Les trois réglages tournent…'))
        self.verdict.setStyleSheet('font-size: 15px; padding: 8px; border-radius: 8px;')
        for m in self.pics:
            self.pics[m].clear()
            self.facts[m].setText('')
        self.runner = Runner(source, self.folder())
        self.main.with_workers(self.runner)
        self.runner.start()

    def tick(self):
        r = self.runner
        if r is None:
            return
        t = r.test
        if t is not None:
            for m, s in t.settings.items():
                img = r.images.get(m)
                if img is not None and self.pics[m].property('img') is not id(img):
                    self.pics[m].setProperty('img', id(img))
                    side = max(min(self.pics[m].width(), self.pics[m].height()) - 8, 100)
                    self.pics[m].setPixmap(QPixmap.fromImage(img).scaled(side, side, Qt.AspectRatioMode.KeepAspectRatio,
                                                                         Qt.TransformationMode.SmoothTransformation))
                res = s.result()
                self.facts[m].setText(tr('lab.robustesse.fait', 'pas {t} / {e} · {d:.1f} cases · rectitude {r:.2f}{v}').format(
                    t=s.t, e=s.end, d=res['distance'], r=res['rectitude'],
                    v=(' · ' + (tr('lab.robustesse.voyage', 'voyage') if res['voyage'] else tr('lab.robustesse.ne_voyage_pas', 'ne voyage pas'))) if s.done() else ''))
        if not r.isRunning():
            if r.error:
                self.verdict.setText(tr('lab.poste.erreur', 'Le moteur s’est arrêté : {e}').format(e=r.error))
                self.verdict.setStyleSheet(f'font-size: 15px; padding: 8px; border-radius: 8px; border: 2px solid {COLOURS["still"]};')
            elif r.result and 'verdict' in r.result:
                v = r.result['verdict']
                self.verdict.setText(verdict_text(v) + '  ' + tr('lab.robustesse.garde', 'Gardé dans {f}').format(f=r.test.folder))
                self.verdict.setStyleSheet(f'font-size: 15px; padding: 8px; border-radius: 8px; border: 2px solid {COLOURS[v]};')
                self.last = r.result
            self.runner = None
            if self.queue:
                self.test(self.queue.pop(0))

    def matter_of(self, r):
        st = (getattr(r.test, 'settings', None) or {}).get('ref') if r.test else None
        u = getattr(st, 'u', None)
        return None if u is None else (int(u.tick), u.A.copy())

    def see(self, r, name):
        """The reference world of the test running, in 3D (1.25.5)."""
        def grab():
            st = (getattr(r.test, 'settings', None) or {}).get('ref') if r.test else None
            u = getattr(st, 'u', None)
            return None if u is None else (int(u.tick), u.A.copy())
        return self.main.window3d('robustesse', tr('lab.robustesse.chip', 'Robustesse : {n}').format(n=name), grab)

    def running(self):
        r = self.runner
        out = []
        if r and r.isRunning():
            name = r.source['nom']
            out.append((tr('lab.robustesse.chip', 'Robustesse : {n}').format(n=name), None, None, r.paused,
                        lambda: setattr(r, 'paused', not r.paused), lambda r=r, name=name: self.see(r, name),
                        dict(grab=lambda r=r: self.matter_of(r), progress=r.test.progress() if r.test else 0.,
                             actions=[(tr('lab.robustesse.menu_arreter', 'Arrêter ce test'), lambda: setattr(r, 'stop', True)),
                                      (tr('lab.poste.menu_dossier', 'Ses données (le dossier)'), lambda: self.main.folder_of(self.folder())),
                                      (tr('lab.poste.menu_export', 'Exporter ses données (un zip)'), lambda: self.main.export(self.folder(), 'robustesse'))])))
        out += [(tr('lab.robustesse.chip_attente', 'Robustesse en attente : {n}').format(n=s['nom']), None, None, True, None, None, {})
                for s in self.queue]
        return out

    def stop_all(self):
        self.queue.clear()
        if self.runner and self.runner.isRunning():
            self.runner.stop = True
            self.runner.wait(30000)
