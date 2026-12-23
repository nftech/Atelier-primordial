"""The Player tab (1.29): one big lit view, and three ways to fill it.

  hunt      « Mine a world » draws a world of the day nobody has tried on this computer and shows it as the engine
            computes it: the body, the floor passing under it, how far it is from the start and from the 15 cells of the
            tournament's rule. The miner is the Gliders tab's own (onglet_planeurs.Miner): same worlds, same files.
  library   every recorded run (runs.py) of <data folder>/runs: what you mined and the batches (lots.py), sorted by
            batch, kingdom, channels, kernel or action. A run is replayed from its file: nothing is computed, and any
            view (channels, one channel, energy, rotation, movement, rule) is chosen while it plays.
  address   one line that says a world (jour/2026-12-22/u7/w123, planeur/Y015…). « Go » opens its run, or computes it
            and records it when it is not here yet. The website's addresses of a glider are read too.
Nothing here is declared alive."""
import random
import sys
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QProcess, QThread, QTimer, QUrl, Qt
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QMenu, QProgressBar, QPushButton, QSlider, QSplitter, QVBoxLayout, QWidget)

from .. import lots, runs
from .. import tournoi as T
from ..i18n import tr
from . import eclat
from .regard import Camera, View3D

KIT = Path(__file__).resolve().parent.parent.parent
FPS = 12.


def words():
    return {'plante': tr('lab.lecteur.plantes', 'plantes'), 'champignon': tr('lab.lecteur.champignons', 'champignons'), 'mangeur': tr('lab.lecteur.mangeurs', 'mangeurs'),
            'plante et champignon': tr('lab.lecteur.les_deux', 'plantes et champignons'), 'court': tr('lab.lecteur.court', 'noyau court'),
            'moyen': tr('lab.lecteur.moyen', 'noyau moyen'), 'long': tr('lab.lecteur.long', 'noyau long'), 'seul': tr('lab.lecteur.seul', 'seul'),
            'monde': tr('lab.lecteur.monde', 'monde'), 'face': tr('lab.lecteur.face', 'rencontre de face'), 'poursuite': tr('lab.lecteur.poursuite', 'poursuite'),
            'croix': tr('lab.lecteur.croix', 'rencontre en croix'), 'voisins': tr('lab.lecteur.voisins', 'nés côte à côte'),
            'blessure_avant': tr('lab.lecteur.b_avant', 'blessé à l’avant'), 'blessure_arriere': tr('lab.lecteur.b_arriere', 'blessé à l’arrière'),
            'blessure_cote': tr('lab.lecteur.b_cote', 'blessé sur un côté'), 'rouge': tr('lab.poste.rouge', 'rouge'), 'vert': tr('lab.poste.vert', 'vert'), 'bleu': tr('lab.poste.bleu', 'bleu')}


def facts_text(f):
    """A run's card in one line."""
    w, out = words(), []
    if f.get('regnes_permis'):
        out.append(' + '.join(w.get(x, x) for x in f['regnes_permis']))
    elif f.get('action'):
        out.append(w.get(f['action'], f['action']))
    if f.get('canaux'):
        out.append(tr('lab.lecteur.n_canaux', 'canaux : {n}').format(n=f['canaux']))
    if f.get('noyau'):
        out.append(tr('lab.lecteur.n_noyau', '{t} n° {n}').format(t=w.get(f.get('taille_noyau'), ''), n=f['noyau']))
    if f.get('vitesse') is not None:
        out.append(tr('lab.lecteur.vitesse', '{v:g} cases par 100 pas').format(v=f['vitesse']))
    if f.get('par'):
        out.append(tr('lab.lecteur.par', 'trouvé par {p}').format(p=f['par']))
    return ' · '.join(out)


class Maker(QThread):
    """Computes and records one address, showing each kept step."""

    def __init__(self, job, path):
        super().__init__()
        self.job, self.path, self.stop, self.paused, self.error, self.made = job, path, False, False, None, None
        self.last, self.trip, self.share, self.t0 = None, None, 0., time.time()

    def run(self):
        def see(t, u, travel):
            self.last, self.trip = (np.array(u.A, copy=True), t), None if travel is None else np.array(travel)

        def tick(share):
            self.share = share
            while self.paused and not self.stop:
                time.sleep(.1)
            return self.stop
        try:
            self.made = lots.record(self.job, self.path, tick=tick, see=see)
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'


class Loader(QThread):
    """Reads the library's headers, or one run and its next steps, away from the window's thread."""

    def __init__(self):
        super().__init__()
        self.stop, self.want, self.want_list, self.run_, self.view, self.near = False, None, None, None, 'canaux', 0
        self.cache, self.found, self.error = {}, None, None

    def run(self):
        while not self.stop:
            if self.want_list is not None:
                root, self.want_list = self.want_list, None
                out = []
                for f in sorted(root.rglob('*.atelier')) if root.exists() else []:
                    if self.stop:
                        return
                    try:
                        out.append((f, runs.read_header(f).get('fiche') or {}))
                    except (OSError, ValueError):
                        continue
                self.found = out
            if self.want is not None:
                path, self.want = self.want, None
                try:
                    r = runs.Run(path)
                    self.cache, self.run_ = {}, r
                except Exception as e:
                    self.error = str(e)
            r, busy = self.run_, False
            if r is not None:
                for i in range(self.near, min(self.near + 5, len(r))):       # the step shown and the four after it
                    k = (id(r), i, self.view)
                    if k not in self.cache:
                        try:
                            self.cache[k] = eclat.Frame(r.volume(i, self.view), centre=r.h['centre'][i], travel=r.travel(i), t=r.steps[i], ready=True)
                        except Exception as e:
                            self.error, self.run_ = str(e), None
                            break
                        busy = True
                        break
                if len(self.cache) > 40:
                    for k in list(self.cache)[:12]:
                        self.cache.pop(k, None)
            if not busy:
                time.sleep(.02)


class Theatre(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main, self.miner, self.maker, self.playing, self.pos, self.run_, self.shown_A = main, None, None, True, 0., None, None
        self.picked, self.items, self.process, self.pending, self.mode, self.found_now = False, [], None, None, 'vide', None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 6)
        # ---- the hunt and the address
        top = QHBoxLayout()
        self.hunt = QPushButton(tr('lab.lecteur.miner', '⛏ Miner un monde'))
        self.hunt.setToolTip(tr('lab.lecteur.miner_aide', 'Tire un monde du jour que cet ordinateur n’a pas essayé et le montre pendant que le moteur le calcule'))
        self.hunt.clicked.connect(self.toggle_hunt)
        top.addWidget(self.hunt)
        self.again = QCheckBox(tr('lab.lecteur.encore', 'Enchaîner jusqu’à un planeur'))
        self.again.setChecked(bool(main.setting('chasse_encore', True)))
        self.again.toggled.connect(lambda on: main.set_setting('chasse_encore', bool(on)))
        top.addWidget(self.again)
        self.keep = QComboBox()
        for k, name in (('tous', tr('lab.lecteur.garder_tous', 'Enregistrer chaque monde miné')), ('voyageurs', tr('lab.lecteur.garder_voy', 'Enregistrer ceux qui voyagent')),
                        ('non', tr('lab.lecteur.garder_non', 'Ne rien enregistrer'))):
            self.keep.addItem(name, k)
        self.keep.setCurrentIndex(max(0, self.keep.findData(main.setting('enregistrer', 'tous'))))
        self.keep.setToolTip(tr('lab.lecteur.garder_aide', 'Environ 2 à 5 Mo par monde. Vaut aussi pour le mineur de l’onglet Planeurs.'))
        self.keep.activated.connect(lambda _: main.set_setting('enregistrer', self.keep.currentData()))
        top.addWidget(self.keep)
        top.addSpacing(16)
        self.address = QLineEdit()
        self.address.setPlaceholderText(tr('lab.lecteur.adresse', 'Une adresse : planeur/Y015, jour/2026-12-22/u7/w123, monde/Lagune…'))
        self.address.returnPressed.connect(self.go)
        top.addWidget(self.address, 1)
        b = QPushButton(tr('lab.lecteur.aller', 'Aller'))
        b.clicked.connect(self.go)
        top.addWidget(b)
        lay.addLayout(top)
        split = QSplitter(Qt.Orientation.Horizontal)
        lay.addWidget(split, 1)
        # ---- the library
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        self.count = QLabel()
        ll.addWidget(self.count)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr('lab.lecteur.chercher', 'Chercher un nom'))
        self.search.textChanged.connect(self.fill)
        ll.addWidget(self.search)
        row = QHBoxLayout()
        self.by, self.which = QComboBox(), QComboBox()
        for k, name in (('lot', tr('lab.lecteur.par_lot', 'Par lot')), ('regne', tr('lab.lecteur.par_regne', 'Par règne')), ('canaux', tr('lab.lecteur.par_canaux', 'Par canaux')),
                        ('taille_noyau', tr('lab.lecteur.par_noyau', 'Par noyau')), ('action', tr('lab.lecteur.par_action', 'Par action'))):
            self.by.addItem(name, k)
        self.by.currentIndexChanged.connect(self.fill_which)
        self.which.currentIndexChanged.connect(self.fill)
        row.addWidget(self.by, 1)
        row.addWidget(self.which, 1)
        ll.addLayout(row)
        self.list = QListWidget()
        self.list.setWordWrap(True)
        self.list.setSpacing(3)
        self.list.itemActivated.connect(lambda it: self.open(it.data(Qt.ItemDataRole.UserRole)))
        self.list.itemClicked.connect(lambda it: self.open(it.data(Qt.ItemDataRole.UserRole)))
        ll.addWidget(self.list, 1)
        self.batch = QPushButton(tr('lab.lecteur.lots', 'Lancer un lot'))
        self.batch.clicked.connect(self.batches)
        ll.addWidget(self.batch)
        self.now = QPushButton(tr('lab.lecteur.enregistrer', '● Enregistrer un monde qui tourne'))
        self.now.setToolTip(tr('lab.lecteur.enregistrer_aide', 'Le monde vivant ou une boîte de Petri, gardé en .atelier depuis maintenant : pour le revoir ici, l’ouvrir sur le site ou l’envoyer. Il continue pendant ce temps.'))
        self.now.clicked.connect(self.record_menu)
        ll.addWidget(self.now)
        share = QPushButton(tr('lab.lecteur.page', 'Une page à partager…'))
        share.setToolTip(tr('lab.lecteur.page_aide', 'Un seul fichier HTML avec les simulations de la liste : il s’ouvre sur tout ordinateur ou téléphone, sans rien installer'))
        share.clicked.connect(self.make_page)
        ll.addWidget(share)
        split.addWidget(left)
        # ---- the view
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(6, 0, 0, 0)
        self.title = QLabel()
        self.title.setStyleSheet('font-size:18px;font-weight:600')
        self.title.setWordWrap(True)
        rl.addWidget(self.title)
        self.facts = QLabel()
        self.facts.setWordWrap(True)
        self.facts.setStyleSheet('color:#9aa5ad')
        rl.addWidget(self.facts)
        self.cam = Camera()
        self.cam.pitch = -.38
        self.view = View3D(self.cam)
        self.view.setText(tr('lab.lecteur.vide', 'Minez un monde, ou choisissez une simulation dans la liste.'))
        rl.addWidget(self.view, 1)
        self.gauge = QProgressBar()                              # how far the body is, against the tournament's rule
        self.gauge.setRange(0, 1000)
        self.gauge.hide()
        rl.addWidget(self.gauge)
        line = QHBoxLayout()
        self.play = QPushButton('❚❚')
        self.play.setFixedWidth(40)
        self.play.setToolTip(tr('lab.poste.pause_aide', 'Mettre en pause ou reprendre'))
        self.play.clicked.connect(self.toggle_play)
        line.addWidget(self.play)
        self.seek = QSlider(Qt.Orientation.Horizontal)
        self.seek.sliderMoved.connect(self.jump)
        line.addWidget(self.seek, 1)
        self.when = QLabel()
        self.when.setMinimumWidth(90)
        line.addWidget(self.when)
        rl.addLayout(line)
        tools = QGridLayout()
        self.colour = QComboBox()
        for k, name in runs.view_names().items():
            self.colour.addItem(name, k)
        self.colour.currentIndexChanged.connect(self.recolour)
        tools.addWidget(self.colour, 0, 0)
        self.rate = QComboBox()
        for v in (.5, 1., 2., 4.):
            self.rate.addItem(f'{v:g}×', v)
        self.rate.setCurrentIndex(1)
        tools.addWidget(self.rate, 0, 1)
        self.boxes = {}
        for i, (k, name, on) in enumerate((('turn', tr('lab.regard.tourner', 'Tourner'), True), ('follow', tr('lab.regard.suivre_court', 'Suivre'), True),
                                           ('glow', tr('lab.lecteur.lueur', 'Lueur'), True), ('cut', tr('lab.lecteur.couper', 'Couper'), False))):
            c = self.boxes[k] = QCheckBox(name)
            c.setChecked(on)
            c.toggled.connect(self.apply_boxes)
            tools.addWidget(c, 0, 2 + i)
        self.acts = {}
        for i, (k, name, fn) in enumerate((('copy', tr('lab.lecteur.copier', 'Copier l’adresse'), self.copy), ('site', tr('lab.lecteur.site', 'Le voir sur le site'), self.on_site),
                                           ('open', tr('lab.poste.ouvrir_espace_ouvert', 'Ouvrir en espace ouvert'), self.open_space), ('send', tr('lab.poste.envoyer_planeur', 'Envoyer au tournoi'), self.send),
                                           ('shot', tr('lab.regard.photo', 'Image'), self.picture))):
            b = self.acts[k] = QPushButton(name)
            b.clicked.connect(fn)
            tools.addWidget(b, 1, i)
        rl.addLayout(tools)
        self.say = QLabel()
        self.say.setWordWrap(True)
        rl.addWidget(self.say)
        split.addWidget(right)
        split.setStretchFactor(1, 1)
        split.setSizes([300, 900])
        self.loader = Loader()
        self.loader.start(QThread.Priority.LowPriority)
        self.timer = QTimer(self, interval=33)
        self.timer.timeout.connect(self.beat)
        self.timer.start()
        self.last, self.card = time.time(), {}
        self.buttons()
        self.reload()

    # ---------- the library
    def root(self):
        return self.main.data_folder() / 'runs'

    def reload(self):
        self.loader.want_list = self.root()

    def value(self, f):
        v = f.get(self.by.currentData())
        return None if v is None else str(v)

    def fill_which(self, *_):
        k, w, keep = self.by.currentData(), words(), self.which.currentData()
        self.which.blockSignals(True)
        self.which.clear()
        self.which.addItem(tr('lab.lecteur.tout', 'Tout'), None)
        for v in sorted({self.value(f) for _, f in self.items} - {None}):
            name = f'{v.capitalize()} · {lots.about().get(v, "")}' if k == 'lot' else tr('lab.lecteur.n_canaux', 'canaux : {n}').format(n=v) if k == 'canaux' else w.get(v, v)
            self.which.addItem(name, v)
        self.which.setCurrentIndex(max(0, self.which.findData(keep)))
        self.which.blockSignals(False)
        self.fill()

    def fill(self, *_):
        want, q = self.which.currentData(), self.search.text().strip().lower()
        self.list.clear()
        for path, f in self.items:
            if (want is None or self.value(f) == want) and (not q or q in f"{f.get('nom', '')} {f.get('adresse', '')}".lower()):
                it = QListWidgetItem(('★ ' if f.get('voyage') else '') + f"{f.get('nom') or path.stem}\n{facts_text(f)}")
                it.setData(Qt.ItemDataRole.UserRole, str(path))
                it.setToolTip(f.get('adresse', ''))
                self.list.addItem(it)
        self.count.setText(tr('lab.lecteur.n_runs', '{k} simulations sur {n}').format(k=self.list.count(), n=len(self.items)))

    def open(self, path):
        """Play a run file. A hunt going on goes on, out of sight."""
        self.pending = Path(path)
        self.loader.want = self.pending
        self.mode, self.pos, self.playing = 'run', 0., True
        self.gauge.hide()
        self.view.setText(tr('lab.lecteur.ouverture', 'Ouverture de la simulation…'))

    # ---------- the hunt
    def toggle_hunt(self):
        if self.miner is not None and self.miner.isRunning():
            self.miner.stop = True
            self.say.setText(tr('lab.lecteur.arret', 'Le mineur s’arrête…'))
            return
        self.start_hunt()

    def start_hunt(self, date=None, univers=None, world=None):
        import json
        from .onglet_planeurs import Miner, today
        date, univers = date or today(), univers or random.randint(1, T.DAY_UNIVERSES)
        folder = self.main.data_folder() / 'tournoi' / f'jour_{date}'
        folder.mkdir(parents=True, exist_ok=True)
        tried, f = set(), folder / 'essais.jsonl'
        for line in f.read_text(encoding='utf-8').splitlines() if f.exists() else []:
            try:
                r = json.loads(line)
                if r.get('univers', 1) == univers:
                    tried.add(r['numero'])
            except (ValueError, KeyError):
                continue
        m = self.miner = Miner(date, univers, tried, folder, self.main.setting('stockage', 'normal'), keep_going=False,
                               runs=self.keep.currentData(), runs_in=self.root(), first=world)
        m.nick = str(self.main.setting('pseudo', '') or '')
        if not self.again.isChecked():
            m.keep_going = 'un'
        m.found.connect(self.on_found)
        m.finished.connect(self.after_hunt)
        self.main.with_workers(m)
        m.start()
        self.mode, self.found_now = 'chasse', None
        self.hunt.setText(tr('lab.lecteur.arreter', '■ Arrêter le mineur'))
        self.view.setText(tr('lab.apercu.attente', 'En attente du monde…'))
        self.say.setText('')

    def on_found(self, r):
        if r.get('voyage'):
            self.found_now = r
            path = self.miner.recorded
            self.say.setText(tr('lab.poste.voyage_trouve', '{n} voyage : {d} cases depuis le départ, rectitude {s}. Envoyez-le au tournoi : le labo le vérifiera.')
                             .format(n=r['nom'], d=r['distance'], s=r['rectitude']))
            if path:
                self.open(path)                                  # the find, from its first step
        elif self.mode == 'chasse':
            self.say.setText(tr('lab.lecteur.pas_voyage', '{n} ne voyage pas ({d:g} cases).').format(n=r['nom'], d=r['distance']))
        if self.miner.keep_going == 'un':                        # one world only: the run is replayed, and that is all
            self.miner.stop = True
            if not r.get('voyage') and self.miner.recorded and self.mode == 'chasse':
                self.open(self.miner.recorded)
        self.reload()

    def after_hunt(self):
        self.hunt.setText(tr('lab.lecteur.miner', '⛏ Miner un monde'))
        if self.miner is not None and self.miner.error:
            self.say.setText(tr('lab.poste.erreur', 'Le moteur s’est arrêté : {e}').format(e=self.miner.error))
        self.buttons()

    # ---------- an address
    def go(self, text=None):
        text = text if isinstance(text, str) else self.address.text()
        if not text.strip():
            return
        try:
            job = lots.read_address(text)
        except lots.Address as e:
            self.say.setText(tr('lab.lecteur.adresse_non', 'Adresse inconnue : {a}. Exemples : planeur/Y015, piste/P020, jour/2026-12-22/u7/w123, monde/Lagune/plante, rencontre/Y015/Y234/face.').format(a=e))
            return
        self.address.setText(job['adresse'])
        path = lots.file_of(job, self.root())
        if path.exists():
            self.open(path)
            return
        if self.maker is not None and self.maker.isRunning():
            self.say.setText(tr('lab.lecteur.deja', 'Une simulation est déjà en calcul : attendez sa fin ou arrêtez-la (menu de sa pastille, en haut).'))
            return
        k = self.maker = Maker(job, path)
        k.finished.connect(self.after_make)
        self.main.with_workers(k)
        k.start()
        self.mode = 'calcul'
        self.view.setText(tr('lab.lecteur.calcul', 'Cette simulation n’est pas encore ici : le moteur la calcule et l’enregistre…'))
        self.say.setText('')

    def after_make(self):
        k = self.maker
        if k.error:
            self.say.setText(tr('lab.poste.erreur', 'Le moteur s’est arrêté : {e}').format(e=k.error))
        elif k.made:
            self.reload()
            if self.mode == 'calcul':
                self.open(k.made)

    # ---------- the screen
    def beat(self):
        now = time.time()
        dt, self.last = min(now - self.last, .2), now
        lo = self.loader
        if lo.found is not None:
            self.items, lo.found = lo.found, None
            self.fill_which()
        if lo.error:
            self.say.setText(tr('lab.lecteur.illisible', 'Cette simulation ne s’ouvre pas : {e}').format(e=lo.error))
            lo.error = None
        self.cam.shown = self.isVisible() and not self.window().isMinimized()
        if not self.cam.shown:
            return
        if self.mode in ('chasse', 'calcul'):
            self.beat_live()
        elif self.mode == 'run':
            self.beat_run(dt)

    def beat_live(self):
        w = self.miner if self.mode == 'chasse' else self.maker
        last = w.last if w is not None else None
        if last is None or last[0] is self.shown_A:
            return
        self.shown_A = last[0]
        self.view.put(self.cam.draw(eclat.picture_of(last[0]), channels=True, travel=w.trip))
        t = last[1]
        self.when.setText(tr('lab.regard.pas', 'pas {t}').format(t=t))
        if self.mode == 'chasse':
            self.card = dict(adresse=f'jour/{w.date}/u{w.univers}/w{w.world}', nom=w.name, action='seul')
            d = float(np.linalg.norm(w.trip)) if w.trip is not None else 0.
            self.title.setText(w.name)
            self.facts.setText(tr('lab.lecteur.en_chasse', 'univers {u}, monde {w} · {d:.1f} cases depuis le départ, il en faut {r:g} · pas {t} / {n}').format(
                u=w.univers, w=w.world, d=d, r=T.TRAVEL, t=t, n=T.STEPS))
            self.gauge.setFormat(tr('lab.lecteur.jauge', '{d:.1f} / {r:g} cases').format(d=d, r=T.TRAVEL))
            self.gauge.setValue(int(min(d / T.TRAVEL, 1.) * 1000))
        else:
            self.card = dict(adresse=w.job['adresse'])
            self.title.setText(w.job['adresse'])
            self.facts.setText('')
            self.gauge.setFormat('%p %')
            self.gauge.setValue(int(w.share * 1000))
        self.gauge.show()
        self.buttons()

    def beat_run(self, dt):
        r = self.loader.run_
        if r is None or r.path != self.pending:
            return
        if r is not self.run_:                                   # it has just been read
            self.run_, self.card = r, r.fiche
            self.seek.setRange(0, max(len(r) - 1, 1))
            self.title.setText(r.fiche.get('nom') or r.path.stem)
            self.facts.setText(facts_text(r.fiche))
            self.boxes['follow'].setChecked(r.fiche.get('genre') == 'glider')
            if not self.picked:                                  # a meeting is first seen by whose rule the matter carries
                self.colour.blockSignals(True)
                self.colour.setCurrentIndex(self.colour.findData('especes' if r.fiche.get('genre') == 'meeting' else 'canaux'))
                self.colour.blockSignals(False)
                self.loader.view = self.colour.currentData()
            self.play.setText('❚❚')
            self.address.setText(r.fiche.get('adresse', ''))
            self.buttons()
        n = len(r)
        i = min(int(self.pos), n - 1)
        self.loader.near = i if self.pos < n - 1 else 0          # at the end, the start is made ready again
        cache, v = self.loader.cache, self.loader.view
        a, b = cache.get((id(r), i, v)), cache.get((id(r), min(i + 1, n - 1), v))
        if self.pos >= n - 1 and self.view.glass is not None:    # the last step stays while the start is made ready
            a = b = self.view.glass.frames[1]
        if a is None or b is None:                               # not ready: the time waits
            return
        if self.view.glass is not None:
            self.view.glass.show_pair(a, b, min(self.pos - i, 1.))
            self.view.glass.setGeometry(self.view.rect())
            self.view.glass.show()
        elif getattr(self, '_drawn', None) != (id(a), self.cam.version) and time.time() - getattr(self, '_when', 0) > .15:
            self._drawn, self._when = (id(a), self.cam.version), time.time()
            vol = a.data.copy()                                  # the processor's drawing wants the colour not multiplied
            vol[..., :3] = np.minimum(vol[..., :3].astype(np.float32) * 255 / np.maximum(vol[..., 3:4], 1), 255)
            self.view.put(self.cam.draw(vol))
        self.when.setText(tr('lab.regard.pas', 'pas {t}').format(t=int(round(r.steps[i] + (r.steps[min(i + 1, n - 1)] - r.steps[i]) * min(self.pos - i, 1.)))))
        if not self.seek.isSliderDown():
            self.seek.setValue(i)
        if self.playing:
            self.pos += dt * FPS * float(self.rate.currentData())
            if self.pos >= n - 1:
                self.pos = 0. if self.pos > n + 10 else self.pos       # about a second on the last step, then again

    def jump(self, i):
        self.pos, self.playing = float(i), False
        self.play.setText('▶')

    def toggle_play(self):
        if self.mode in ('chasse', 'calcul'):
            w = self.miner if self.mode == 'chasse' else self.maker
            if w is not None and w.isRunning():
                w.paused = not w.paused
                self.play.setText('▶' if w.paused else '❚❚')
            return
        self.playing = not self.playing
        self.play.setText('❚❚' if self.playing else '▶')

    def recolour(self, *_):
        self.picked = True
        self.loader.view = self.colour.currentData()

    def apply_boxes(self, *_):
        self.cam.turning, self.cam.follow = self.boxes['turn'].isChecked(), self.boxes['follow'].isChecked()
        g = self.view.glass
        if g is not None:
            g.glow, g.cut = .9 if self.boxes['glow'].isChecked() else 0., self.boxes['cut'].isChecked()
        self.cam.changed()

    def buttons(self):
        a = self.card.get('adresse', '')
        self.colour.setEnabled(self.mode == 'run')              # while the engine computes, the view is the channels
        self.seek.setEnabled(self.mode == 'run')
        self.acts['copy'].setEnabled(bool(a))
        self.acts['site'].setEnabled(lots.on_site(a) is not None)
        self.acts['open'].setEnabled(a.split('/')[0] in ('planeur', 'piste', 'jour'))
        self.acts['send'].setEnabled(a.startswith('jour/') and bool(self.card.get('voyage')))

    # ---------- what one does with it
    def copy(self):
        QGuiApplication.clipboard().setText(self.card.get('adresse', ''))
        self.say.setText(tr('lab.lecteur.copiee', 'Adresse copiée : {a}').format(a=self.card.get('adresse', '')))

    def on_site(self):
        u = lots.on_site(self.card.get('adresse', ''))
        if u:
            QDesktopServices.openUrl(QUrl(u))

    def open_space(self):
        try:
            job = lots.read_address(self.card['adresse'])
            e, name = lots.entry_of(dict(job, nom=self.card.get('nom')))
            d = e['depart']
            self.main.show_tool('planeurs')
            g = self.main.widgets['planeurs']
            getattr(g, '_inner', g).open_world(e['monde'], d['graine'], d['canaux'], d['canal_vide'], name, 48)
            self.main.show_beside('paillasse', of='planeurs')
        except Exception as e:                                   # never silent
            self.say.setText(tr('lab.poste.erreur', 'Le moteur s’est arrêté : {e}').format(e=f'{type(e).__name__}: {e}'))

    def send(self):
        j = lots.read_address(self.card['adresse'])
        self.main.show_tool('planeurs')
        g = self.main.widgets['planeurs']
        getattr(g, '_inner', g).send(dict(date=j['date'], numero=j['numero'], univers=j['univers'], nom=self.card.get('nom', ''), voyage=self.card.get('voyage')))

    def picture(self):
        g = self.view.glass
        img = g.sharp() if g is not None and g.isVisible() else self.view.grab().toImage()
        d = self.root() / 'images'
        d.mkdir(parents=True, exist_ok=True)
        k, stem = 1, lots.slug(self.card.get('adresse') or 'image')
        while (d / f'{stem}_{k:03d}.png').exists():
            k += 1
        img.save(str(d / f'{stem}_{k:03d}.png'))
        self.say.setText(tr('lab.regard.enregistre', 'Image enregistrée : {f}').format(f=d / f'{stem}_{k:03d}.png'))

    def make_page(self):
        files = [self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count())]
        if not files:
            self.say.setText(tr('lab.lecteur.page_vide', 'La liste est vide : rien à mettre dans la page.'))
            return
        out, _ = QFileDialog.getSaveFileName(self, tr('lab.lecteur.page', 'Une page à partager…'), str(self.root() / 'mes_runs.html'), 'HTML (*.html)')
        if not out:
            return
        from ..lecteur import pages
        try:
            got = pages(files, out, title=self.which.currentText() if self.which.currentData() else 'Atelier primordial')
        except OSError as e:
            self.say.setText(str(e))
            return
        self.say.setText(tr('lab.lecteur.page_faite', '{k} page(s) écrite(s), {n} simulations : {f}').format(k=len(got), n=len(files), f=got[0]))
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(got[0])))

    # ---------- the batches
    def record_menu(self):
        """What runs in the window, to record one as a .atelier (1.29.1); a second click finishes the one going on."""
        from .travaux import Recording
        m = QMenu(self)
        going = [j for j in getattr(self.main, 'jobs', []) if isinstance(j, Recording) and j.isRunning()]
        for j in going:
            m.addAction('■ ' + tr('lab.lecteur.terminer_nom', 'Terminer et garder {n}').format(n=j.name), lambda j=j: setattr(j, 'finish', True))
        m.addSeparator()
        found = [x for x in self.main.what_runs() if not any(j.runner is x[1] for j in going)]
        for name, runner, dish in found:
            m.addAction('● ' + name, lambda name=name, runner=runner, dish=dish: self.record_now(runner, name, dish))
        if not found and not going:
            self.say.setText(tr('lab.lecteur.rien_ne_tourne', 'Rien ne tourne : ouvrez le monde vivant ou une boîte de Petri, puis revenez ici.'))
            return
        up = self.now.mapToGlobal(self.now.rect().topLeft())
        up.setY(up.y() - m.sizeHint().height())                  # above the button: it is at the bottom of the window
        m.popup(up)
        self._menu = m

    def record_now(self, runner, name, dish):
        self.main.record_run(runner, name, dish=dish).finished.connect(self.reload)
        self.say.setText(tr('lab.lecteur.enregistre_maintenant', '{n} s’enregistre depuis maintenant. Pour finir : le même bouton, ou le menu de sa pastille, en haut.').format(n=name))

    def batches(self):
        if self.process is not None:
            self.process.terminate()
            return
        m = QMenu(self)
        for n in lots.NAMES:
            m.addAction(f'{n.capitalize()} · {lots.about()[n]}', lambda n=n: self.run_batch([n]))
        m.addAction(tr('lab.lecteur.quatre', 'Les quatre'), lambda: self.run_batch(['tous']))
        m.addSeparator()
        for k in (1, 2):
            m.addAction(tr('lab.lecteur.moitie', 'Les quatre, ordinateur {k} sur 2').format(k=k), lambda k=k: self.run_batch(['tous', '--part', f'{k}/2']))
        m.popup(self.batch.mapToGlobal(self.batch.rect().topLeft()))
        self._menu = m

    def run_batch(self, args):
        p = self.process = QProcess(self)
        p.setWorkingDirectory(str(KIT))
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        p.readyRead.connect(self.batch_says)
        p.finished.connect(self.batch_done)
        exe = Path(sys.executable)
        if exe.stem.lower() == 'pythonw':                        # pythonw says nothing back
            exe = exe.with_name('python' + exe.suffix)
        p.start(str(exe), ['-u', '-X', 'utf8', '-m', 'primordial', 'lots', *args, '--dossier', str(self.root()), '--coeurs', str(self.main.workers())])
        self.batch.setText(tr('lab.lecteur.arreter_lot', 'Arrêter le lot'))
        self.batch_line = tr('lab.lecteur.lot_part', 'Le lot démarre…')
        self.say.setText(self.batch_line)

    def batch_says(self):
        lines = bytes(self.process.readAll()).decode('utf-8', 'replace').strip().splitlines()
        if lines:
            self.batch_line = ' '.join(lines[-1].split())
            self.say.setText(self.batch_line)
            if time.time() - getattr(self, '_listed', 0) > 15:
                self._listed = time.time()
                self.reload()

    def batch_done(self, *_):
        self.process = None
        self.batch.setText(tr('lab.lecteur.lots', 'Lancer un lot'))
        self.reload()

    # ---------- for the window
    def tick(self):
        pass

    def running(self):
        out = []
        m, k = self.miner, self.maker
        if m is not None and m.isRunning():
            out.append((m.label(), m.tick, m.ms, m.paused, lambda: setattr(m, 'paused', not m.paused), lambda: setattr(self, 'mode', 'chasse'),
                        dict(progress=m.tick / T.STEPS, actions=[(tr('lab.poste.menu_arreter_mineur', 'Arrêter le mineur'), self.toggle_hunt)])))
        if k is not None and k.isRunning():
            out.append((tr('lab.lecteur.pastille', 'Simulation : {a}').format(a=k.job['adresse']), int(k.share * lots.STEPS), None, k.paused, lambda: setattr(k, 'paused', not k.paused),
                        lambda: setattr(self, 'mode', 'calcul'), dict(progress=k.share, actions=[(tr('lab.poste.arreter', 'Arrêter'), lambda: setattr(k, 'stop', True))])))
        if self.process is not None:
            out.append((tr('lab.lecteur.pastille_lot', 'Lot : {l}').format(l=getattr(self, 'batch_line', '')), None, None, False, None, None,
                        dict(actions=[(tr('lab.lecteur.arreter_lot', 'Arrêter le lot'), self.batches)])))
        return out

    def stop_all(self):
        self.timer.stop()
        self.loader.stop = True
        for w in (self.miner, self.maker):
            if w is not None and w.isRunning():
                w.stop, w.paused = True, False
                w.wait(30000)
        if self.process is not None:
            self.process.finished.disconnect()
            self.process.terminate()
            if not self.process.waitForFinished(3000):
                self.process.kill()
                self.process.waitForFinished(2000)
            self.process = None
        self.loader.wait(5000)
