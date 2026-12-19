"""The Films tab of the 1.25 window: gliders filmed as the tournament's check replays them, every view side by side,
one glider or a day's best movers in one MP4, sized for Discord or made in HD or 4K (films.py does the work).
The film is made on this computer, in the background; it shows in the running strip at the top and can be paused.
Films go to <data folder>/films/. Nothing is written over. Nothing here is declared alive."""
import json
import time
from pathlib import Path

from PySide6.QtCore import QThread, QUrl, Qt, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QGridLayout, QHBoxLayout, QLabel,
                               QMessageBox, QProgressBar, QPushButton, QSpinBox, QSplitter, QTreeWidget, QTreeWidgetItem,
                               QVBoxLayout, QWidget)

from .. import films as F
from .. import tournoi as T
from ..i18n import tr

KIT = Path(__file__).resolve().parent.parent.parent


def presets():
    return [('discord', tr('lab.films.q_discord', 'Discord : 720p, 20 Mo au plus (la limite gratuite)')),
            ('nitro', tr('lab.films.q_nitro', 'Discord Nitro Basic : 1080p, 50 Mo au plus')),
            ('hd', tr('lab.films.q_hd', 'HD : 1080p, haute qualité, toute taille')),
            ('4k', tr('lab.films.q_4k', '4K : 2160p, haute qualité, toute taille (long à faire)'))]


class Maker(QThread):
    said = Signal(str)

    def __init__(self, sources, folder, how):
        super().__init__()
        self.sources, self.folder, self.how = sources, folder, how
        self.stop, self.paused, self.done, self.total, self.left, self.result, self.error = False, False, 0, 1, 0., None, None
        self.t0 = time.time()

    def _halt(self):
        while self.paused and not self.stop:
            time.sleep(.2)
        return self.stop

    def _progress(self, done, total, left):
        self.done, self.total, self.left = done, total, left

    def run(self):
        try:
            self.result = F.make(self.sources, self.folder, progress=self._progress, stop=self._halt, **self.how)
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'

    def label(self):
        return tr('lab.films.chip', 'Film : {k} planeur(s), {p} %').format(k=len(self.sources), p=int(100 * self.done / max(self.total, 1)))


class Films(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main, self.maker, self.queue = main, None, []      # queue: films asked while one is being made
        self.date = T.today()
        split = QSplitter(Qt.Orientation.Horizontal)
        lay = QVBoxLayout(self)
        lay.addWidget(split)

        # ---------- what to film
        left = QWidget()
        ll = QVBoxLayout(left)
        title = QLabel('<b>' + tr('lab.films.quoi', 'Quoi filmer') + '</b>')
        ll.addWidget(title)
        ll.addWidget(QLabel(tr('lab.films.quoi_note', 'Cochez un ou plusieurs planeurs : ils passent l’un après l’autre dans le même film, dans cet ordre.')))
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([tr('lab.poste.col_nom', 'Nom'), tr('lab.poste.col_ou', 'D’où il vient'), tr('lab.films.col_distance', 'Distance vérifiée')])
        self.tree.header().setStretchLastSection(True)
        self.tree.setColumnWidth(0, 260)
        self.tree.setColumnWidth(1, 170)
        ll.addWidget(self.tree, 1)
        row = QHBoxLayout()
        self.best_n = QSpinBox()
        self.best_n.setRange(1, 20)
        self.best_n.setValue(5)
        best = QPushButton(tr('lab.films.meilleurs', 'Les meilleurs du jour'))
        best.clicked.connect(self.check_best)
        none = QPushButton(tr('lab.films.aucun', 'Tout décocher'))
        none.clicked.connect(lambda: self.set_all(False))
        row.addWidget(best)
        row.addWidget(self.best_n)
        row.addStretch(1)
        row.addWidget(none)
        ll.addLayout(row)
        split.addWidget(left)

        # ---------- how
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.addWidget(QLabel('<b>' + tr('lab.films.comment', 'Le film') + '</b>'))
        form = QFormLayout()
        self.quality = QComboBox()
        for k, text in presets():
            self.quality.addItem(text, k)
        self.quality.currentIndexChanged.connect(self.quality_changed)
        form.addRow(tr('lab.films.qualite', 'Qualité'), self.quality)
        self.mb = QDoubleSpinBox()
        self.mb.setRange(1, 4000)
        self.mb.setSuffix(' Mo')
        self.mb.setDecimals(0)
        form.addRow(tr('lab.films.taille', 'Taille au plus'), self.mb)
        self.seconds = QSpinBox()
        self.seconds.setRange(3, 120)
        self.seconds.setValue(15)
        self.seconds.setSuffix(' s')
        self.seconds.valueChanged.connect(self.estimate)
        form.addRow(tr('lab.films.secondes', 'Durée par planeur'), self.seconds)
        self.steps = QSpinBox()
        self.steps.setRange(100, 20000)
        self.steps.setSingleStep(500)
        self.steps.setValue(T.STEPS)
        self.steps.valueChanged.connect(self.estimate)
        form.addRow(tr('lab.films.pas', 'Pas par planeur (le contrôle : 3000)'), self.steps)
        self.turn = QCheckBox(tr('lab.films.tourne', 'La caméra tourne autour du corps'))
        self.turn.setChecked(True)
        form.addRow(self.turn)
        from PySide6.QtWidgets import QLineEdit
        self.by = QLineEdit(self.main.setting('pseudo', '') if hasattr(self.main, 'setting') else '')
        self.by.setMaxLength(40)
        self.by.setPlaceholderText(tr('lab.films.nom_aide', 'votre nom ou pseudo, montré sur le film (facultatif)'))
        form.addRow(tr('lab.films.nom', 'Votre nom sur le film'), self.by)
        self.big = QCheckBox(tr('lab.films.grande', 'La première vue en grand, les autres en petit, chacune dans sa boîte'))
        self.big.setChecked(True)
        form.addRow(self.big)
        rl.addLayout(form)
        rl.addWidget(QLabel(tr('lab.films.vues', 'Les vues, côte à côte')))
        grid = QGridLayout()
        self.views = {}
        for i, (k, text) in enumerate(F.labels().items()):
            b = QCheckBox(text)
            b.setChecked(k in F.DEFAULT_VIEWS)
            b.toggled.connect(self.estimate)
            self.views[k] = b
            grid.addWidget(b, i // 2, i % 2)
        rl.addLayout(grid)
        self.guess = QLabel()
        self.guess.setWordWrap(True)
        rl.addWidget(self.guess)
        row = QHBoxLayout()
        self.go = QPushButton(tr('lab.films.filmer', 'Filmer'))
        self.go.clicked.connect(self.toggle)
        self.bar = QProgressBar()
        row.addWidget(self.go)
        row.addWidget(self.bar, 1)
        rl.addLayout(row)
        self.say = QLabel()
        self.say.setWordWrap(True)
        self.say.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        rl.addWidget(self.say)
        row = QHBoxLayout()
        self.open_btn = QPushButton(tr('lab.films.ouvrir', 'Voir le film'))
        self.open_btn.clicked.connect(self.open_film)
        self.open_btn.setEnabled(False)
        folder = QPushButton(tr('lab.poste.dossier', 'Le dossier'))
        folder.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.folder()))))
        row.addWidget(self.open_btn)
        row.addWidget(folder)
        row.addStretch(1)
        rl.addLayout(row)
        note = QLabel('<small>' + tr('lab.films.note', 'Chaque planeur est rejoué comme le contrôle du tournoi le rejoue (espace ouvert, boîte de 48). Avec ffmpeg sur l’ordinateur, la taille est visée puis vérifiée ; sans lui, le codeur de Qt la vise sans la garantir.') + '</small>')
        note.setWordWrap(True)                               # 1.25.6: a long line no longer widens the window
        rl.addWidget(note)
        rl.addStretch(1)
        split.addWidget(right)
        split.setSizes([520, 520])
        self.fill()
        self.quality_changed()
        self.tree.itemChanged.connect(lambda *_: self.estimate())

    # ---------- the list
    def folder(self):
        f = self.main.data_folder() / 'films'
        f.mkdir(parents=True, exist_ok=True)
        return f

    def _group(self, text):
        g = QTreeWidgetItem([text])
        g.setFlags(Qt.ItemFlag.ItemIsEnabled)
        self.tree.addTopLevelItem(g)
        g.setExpanded(True)
        return g

    def _item(self, group, name, where, dist, what):
        it = QTreeWidgetItem([name, where, dist])
        it.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsSelectable)
        it.setCheckState(0, Qt.CheckState.Unchecked)
        it.setData(0, Qt.ItemDataRole.UserRole, what)
        group.addChild(it)
        return it

    def fill(self):
        from ..espace_ouvert import gliders
        self.tree.clear()
        self.best_items = []
        g = self._group(tr('lab.films.g_jour', 'Les meilleurs du jour {d}, vérifiés par le labo').format(d=self.date))
        for s in F.best_of_day(self.date, 50):
            self.best_items.append(self._item(g, s['nom'], s['code'] + (f" · {s['par']}" if s.get('par') else ''), f"{s['verifie']['distance']:g}", ('best', s['code'])))
        self._best = {s['code']: s for s in F.best_of_day(self.date, 50)}
        g = self._group(tr('lab.films.g_mes', 'Mes trouvailles du jour (des aperçus)'))
        base = self.main.data_folder() / 'tournoi' / f'jour_{self.date}'
        if base.exists():
            for p in sorted(base.glob('u*_w*/resultat.json')):
                try:
                    r = json.loads(p.read_text(encoding='utf-8'))
                except (OSError, ValueError):
                    continue
                if r.get('voyage'):
                    self._item(g, r.get('nom', p.parent.name), f"u{r['univers']} · w{r['numero']}", f"({r['distance']:g})", ('jour', r['date'], r['numero'], r['univers'], r.get('nom')))
        g = self._group(tr('lab.poste.groupe_pistes', 'Les pistes, dernières trouvées d’abord'))
        for d in sorted((KIT / 'pistes').glob('P[0-9][0-9][0-9]'), reverse=True):
            if (d / 'reglages.json').exists():
                try:
                    nom = json.loads((d / 'reglages.json').read_text(encoding='utf-8')).get('nom') or d.name
                except (OSError, ValueError):
                    continue
                self._item(g, f'{d.name} · {nom}', tr('lab.films.piste', 'piste'), '', ('piste', d.name))
        g = self._group(tr('lab.poste.groupe_catalogue', 'Le catalogue de l’étude 10'))
        for code, name in gliders():
            self._item(g, name, tr('lab.poste.etude10_monde', 'étude 10, monde {code}').format(code=code), '', ('code', code))

    def checked(self):
        out = []
        for i in range(self.tree.topLevelItemCount()):
            g = self.tree.topLevelItem(i)
            for j in range(g.childCount()):
                it = g.child(j)
                if it.checkState(0) == Qt.CheckState.Checked:
                    out.append(it.data(0, Qt.ItemDataRole.UserRole))
        return out

    def set_all(self, on):
        for i in range(self.tree.topLevelItemCount()):
            g = self.tree.topLevelItem(i)
            for j in range(g.childCount()):
                g.child(j).setCheckState(0, Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)

    def check_best(self):
        for k, it in enumerate(self.best_items):
            it.setCheckState(0, Qt.CheckState.Checked if k < self.best_n.value() else Qt.CheckState.Unchecked)
        if not self.best_items:
            self.say.setText(tr('lab.films.pas_de_meilleurs', 'Le registre de ce kit n’a pas encore de planeur vérifié pour ce jour. Le registre du site est à jour chaque jour.'))

    def sources(self):
        out = []
        for w in self.checked():
            if w[0] == 'best':
                out.append(self._best[w[1]])
            elif w[0] == 'jour':
                out.append(F.source_day(w[1], w[2], w[3], w[4]))
            elif w[0] == 'piste':
                out.append(F.source_lead(KIT / 'pistes' / w[1]))
            else:
                out.append(F.source_code(w[1]))
        return out

    # ---------- the film
    def quality_changed(self):
        p = F.PRESETS[self.quality.currentData()]
        self.mb.setEnabled(p['mb'] is not None)
        if p['mb']:
            self.mb.setValue(p['mb'])
        self.estimate()

    def chosen_views(self):
        return [k for k, b in self.views.items() if b.isChecked()]

    def estimate(self):
        n = len(self.checked())
        if not n:
            self.guess.setText(tr('lab.films.rien_coche', 'Cochez au moins un planeur.'))
            return
        every, per, secs = F.plan([None] * n, self.steps.value(), self.seconds.value())
        p = F.PRESETS[self.quality.currentData()]
        vols = len([v for v in self.chosen_views() if v != 'chemin'])
        minutes = n * (self.steps.value() * .1 + per * vols * .15 * (4 if p['w'] > 2000 else 1)) / 60   # PROPOSAL: a mid PC
        self.guess.setText(tr('lab.films.estimation', '{n} planeur(s) · un film de {s:.0f} s ({w}×{h}) · une image tous les {e} pas · environ {m:.0f} min à faire sur un ordinateur moyen').format(
            n=n, s=secs, w=p['w'], h=p['h'], e=every, m=max(1, minutes)))

    def toggle(self):
        if self.maker and self.maker.isRunning():
            self.maker.stop = True
            self.go.setText(tr('lab.films.filmer', 'Filmer'))
            return
        try:
            src = self.sources()
        except Exception as e:
            self.say.setText(f'{type(e).__name__}: {e}')
            return
        if not src:
            self.say.setText(tr('lab.films.rien_coche', 'Cochez au moins un planeur.'))
            return
        self.start_film(src)

    def how(self):
        q = self.quality.currentData()
        return dict(preset=q, views=self.chosen_views() or list(F.DEFAULT_VIEWS), steps=self.steps.value(),
                    seconds_each=float(self.seconds.value()), turn=self.turn.isChecked(), big=self.big.isChecked(),
                    mb=float(self.mb.value()) if F.PRESETS[q]['mb'] else None, stem='planeurs_' + self.date,
                    by=self.by.text().strip() or None)

    def start_film(self, src):
        self.maker = Maker(src, self.folder(), self.how())
        self.main.with_workers(self.maker)
        self.maker.start(QThread.Priority.LowestPriority)   # films come after the simulations and their saves
        self.go.setText(tr('lab.poste.arreter', 'Arrêter'))
        self.open_btn.setEnabled(False)
        self.say.setText('')

    def queue_film(self, sources):
        """A film asked from elsewhere (a chip's menu): now, or after the one being made."""
        if self.maker and self.maker.isRunning():
            self.queue.append(list(sources))
        else:
            self.start_film(list(sources))

    def tick(self):
        m = self.maker
        if m is None:
            return
        self.bar.setValue(int(100 * m.done / max(m.total, 1)))
        if m.isRunning():
            self.say.setText(tr('lab.films.reste', '{d} images sur {t} · encore environ {m:.0f} min').format(d=m.done, t=m.total, m=m.left / 60))
            return
        self.go.setText(tr('lab.films.filmer', 'Filmer'))
        if m.error:
            self.say.setText(tr('lab.poste.erreur', 'Le moteur s’est arrêté : {e}').format(e=m.error))
        elif m.result:
            r = m.result
            size = f" · {r['bytes'] / 1e6:.1f} Mo" if r.get('bytes') else ''
            self.say.setText(tr('lab.films.fait', 'Fait : {p} ({s:g} s{size}, écrit par {how}).').format(p=r['path'], s=r['seconds'], size=size, how=r['how']))
            self.film_path = r['path']
            self.open_btn.setEnabled(True)
        self.maker = None if not m.isRunning() else m
        if self.maker is None:
            self._last = m
        if self.maker is None and self.queue:
            self.start_film(self.queue.pop(0))

    def open_film(self):
        p = getattr(self, 'film_path', None)
        if p:
            QDesktopServices.openUrl(QUrl.fromLocalFile(p))

    def running(self):
        m = self.maker
        if m and m.isRunning():
            out = [(tr('lab.films.chip_nom', 'Film : {n}').format(n=', '.join(s['nom'] for s in m.sources)), None, None, m.paused, lambda: setattr(m, 'paused', not m.paused), None,
                    dict(progress=m.done / max(m.total, 1),
                         actions=[(tr('lab.films.menu_arreter', 'Arrêter ce film'), lambda: setattr(m, 'stop', True)),
                                  (tr('lab.poste.menu_dossier', 'Ses données (le dossier)'), lambda: self.main.folder_of(self.folder()))]))]
            out += [(tr('lab.films.chip_attente', 'Film en attente : {n}').format(n=', '.join(s['nom'] for s in q)), None, None, True, None, None,
                     dict(actions=[(tr('lab.films.menu_annuler', 'Annuler'), lambda q=q: q in self.queue and self.queue.remove(q))]))
                    for q in self.queue]
            return out
        if getattr(self, '_last', None) is not None and self._last.error:
            return [(tr('lab.films.chip_erreur', 'Film arrêté sur une erreur'), None, None, False, None, None, 'error')]
        return []

    def stop_all(self):
        if self.maker and self.maker.isRunning():
            self.maker.stop = True
            self.maker.wait(60000)
