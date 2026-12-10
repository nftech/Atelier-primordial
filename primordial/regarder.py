"""Look at the worlds: one window, the mouse only. Nothing to edit, nothing to set but which world to watch.

    python -m primordial regarder

The worlds are those of the paper: the nine kept physics, the starts of Study 6 (from its published key), and the
worlds of the capture run. Each is rebuilt from its settings and its seed, so everyone sees the same world.

The mouse:
  drag left or right    turn the world a quarter
  wheel                 slide the cut plane through it
  right click           change what the colours show: rule, kingdom, CRISPR, matter
  double click          pause or go on (paused, the picture is drawn finely)

The game (Play): the chosen world from its start, 600 steps, 30 clicks. Click to feed (left) or destroy (right) a
ball of matter, + and - change the ball's size. The score is how many rules really share the world at the end
(the effective number). Each game is kept with its clicks and a SHA-256 fingerprint; the best scores are listed,
and anyone can replay a game to check its score (python -m primordial verifier_partie FILE).
The research notebook (Documents/Atelier primordial/carnet):
  Picture        the picture and its sheet (world, seed, step, view, what the world holds, time)
  Note           a dated note about what you see, tied to the world and the step
  Keep creature  everything needed to see this world again: its recipe (settings, seed, step), its state
                 (the matter and the rules, as arrays), its picture, with their SHA-256 fingerprints
  Open           a creature someone shared: the world is rebuilt from its recipe and played to its step
  Share          the whole notebook as one zip with a manifest (files, fingerprints, times), ready to send
Nothing is written over. Times are UTC. Nothing here is declared alive.
"""
import datetime
import hashlib
import json
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
from PySide6.QtCore import QThread, Qt, Signal
from PySide6.QtGui import QImage, QPainter, QPixmap
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout, QInputDialog,
                               QLabel, QMessageBox, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget)

from . import VERSION, bocal, immunite, jeu, regnes, reglages, rendu
from .langues import t
from . import univers3d as U
from .app import vivant
from .capture_papier import _plain, glass
from .especes import png_bytes

SIZE = 40
MODES = (('especes', 'by rule'), ('regnes', 'by kingdom'), ('crispr', 'by CRISPR'), ('matiere', 'by matter'))
STUDY6_KEY = Path(__file__).resolve().parent / 'data' / 'etude6_cle.json'


def worlds():
    """[(label, settings)]: every world the window can show, rebuilt from settings and seed."""
    pr = vivant.presets()
    out = [(t('Kept physics: {name}').format(name=name), s) for name, s in pr]
    by = dict(pr)
    lagune = by[reglages.KEPT['lagune']]
    out.append((t('Capture run: simulated CRISPR at its default rates (Lagune)'), dict(lagune, crispr=dict(immunite.DEFAULTS))))
    out.append((t('Capture run: plants and fungi under light'), regnes.ecosystem(lagune, ('plante', 'champignon'), SIZE, int(lagune.get('seed', 1)))))
    out.append((t('Capture run: plants, fungi and eaters under light'), regnes.ecosystem(lagune, regnes.KINGDOMS, SIZE, int(lagune.get('seed', 1)))))
    if STUDY6_KEY.exists():
        key = json.loads(STUDY6_KEY.read_text(encoding='utf-8'))['cle']
        starts = {}
        for r in key.values():
            starts.setdefault(r['depart'], r)
        crispr_of = {'S': None, 'C': {}, 'M': {'ajout': 0.}}
        names = {'S': t('without CRISPR'), 'C': t('with CRISPR'), 'M': t('CRISPR without insertions')}
        for k in sorted(starts):
            r = starts[k]
            for arm in ('S', 'C', 'M'):
                name, base = pr[r['physique']]                 # as Study 6 runs it: presets[physique][1]
                out.append((t('Study 6, start {k}: {name}, seed {g}, {arm}').format(k=k + 1, name=name, g=r['graine'], arm=names[arm]),
                            dict(base, seed=r['graine'], crispr=crispr_of[arm])))
    return out


def folder():
    f = vivant.default_folder().parent / 'carnet'
    f.mkdir(parents=True, exist_ok=True)
    return f


def now():
    """(stamp for file names, ISO time in UTC for the sheets)."""
    t = datetime.datetime.now(datetime.timezone.utc)
    return t.strftime('%Y%m%d_%H%M%S'), t.isoformat(timespec='seconds')


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def share(notebook, out_dir):
    """The notebook as one zip, with MANIFEST.json: every file, its size, its fingerprint, the kit, the time."""
    stamp, iso = now()
    files = sorted(p for p in Path(notebook).rglob('*') if p.is_file())
    manifest = dict(format='primordial-partage/1', kit=VERSION, cree_utc=iso,
                    fichiers=[dict(nom=str(p.relative_to(notebook)).replace('\\', '/'), octets=p.stat().st_size,
                                   sha256=sha256(p)) for p in files],
                    note='Observations of single worlds, not results. Nothing here is declared alive.')
    out = Path(out_dir) / f'partage_carnet_{stamp}.zip'
    with zipfile.ZipFile(out, 'x', zipfile.ZIP_DEFLATED) as z:
        z.writestr('MANIFEST.json', json.dumps(manifest, ensure_ascii=False, indent=1))
        for p in files:
            z.write(p, 'carnet/' + str(p.relative_to(notebook)).replace('\\', '/'))
    return out


class NoteDialog(QDialog):
    def __init__(self, parent, title):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.text = QPlainTextEdit()
        self.text.setPlaceholderText(t('What you see, what you think it is, what would test it.'))
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay = QVBoxLayout(self)
        lay.addWidget(self.text)
        lay.addWidget(bb)
        self.resize(520, 320)


class Runner(QThread):
    """Steps the world and draws it; the window only shows what it sends."""
    picture = Signal(object, dict, object)
    ended = Signal()                                       # (QThread already has its own `finished`)

    def __init__(self, settings):
        super().__init__()
        self.u = U.Universe(settings, n=SIZE)
        self.settings = settings
        self.running, self.alive = True, True
        self.turn, self.open_x, self.mode = 0, 1.0, 0
        self.dirty = True
        self.target = None                                    # replaying a shared creature up to this step
        self.snap = None
        self.game, self.queue = None, []                      # the game: its clicks so far; clicks waiting for a step
        self.look = rendu.current()

    def draw(self, quality):
        snap = bocal.snapshot(self.u)
        mode = MODES[self.mode][0]
        if mode == 'crispr' and not snap.get('genes'):
            mode = 'especes'
        cells = bocal.matter_colours(snap) if mode == 'matiere' else None
        jar = bocal.Jar(snap['total'], snap['G'], bocal.palette(snap, mode), turn=self.turn, quality=quality,
                        open_to=(self.open_x, 1., 1.), cells=cells, smooth=True)
        for _ in jar.draw():
            pass
        e = bocal.ecosystem(snap)
        facts = dict(pas=int(snap['pas']), regles=int(e['regles_presentes']), diversite=float(e['diversite']), score=jeu.score(self.u),
                     couleurs=MODES[self.mode][1] if mode == MODES[self.mode][0] else 'by rule (no CRISPR here)')
        self.snap = snap
        look = rendu.apply(glass(jar, jar.smoothed()), self.look)            # the look set in Settings (background, lines, colours)
        self.picture.emit(np.ascontiguousarray(look), facts, (jar.cells.copy(), jar.shape0))
        return snap

    def run(self):
        while self.alive:
            if self.target is not None:
                if self.u.tick < self.target:
                    self.u.step()
                    if self.u.tick % 25 == 0 or self.u.tick == self.target:
                        self.draw('vite')
                    continue
                self.target, self.running, self.dirty = None, False, True
            if self.queue:                                    # clicks are applied between two steps, and noted
                for act in self.queue:
                    act = dict(act, pas=int(self.u.tick))
                    jeu.apply(self.u, act)
                    if self.game is not None:
                        self.game.append(act)
                self.queue = []
                self.draw('vite')
            if self.game is not None and self.u.tick >= jeu.GAME_STEPS:
                if self.running:
                    self.running = False
                    self.draw('fin')
                    self.ended.emit()
                time.sleep(0.03)
                continue
            if self.running:
                self.u.step()
                if self.u.tick % (3 if self.game is not None else 2) == 0:
                    self.draw('vite')
            elif self.dirty:
                self.dirty = False
                self.draw(self.look.get('qualite', 'fin') if self.look.get('qualite') != 'minutieux' else 'tres_fin')
            else:
                time.sleep(0.03)


class View(QLabel):
    def __init__(self, owner):
        super().__init__()
        self.owner, self.x0 = owner, None
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(520, 520)
        from . import theme
        self.setStyleSheet('background:' + theme.picture_background())
        self.img = None

    def show_array(self, a):
        h, w, _ = a.shape
        self.img = QImage(a.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()
        self.refresh()

    def refresh(self):
        if self.img is None:
            return
        pm = QPixmap.fromImage(self.img).scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio,
                                                Qt.TransformationMode.SmoothTransformation)
        self.setPixmap(pm)

    def resizeEvent(self, e):
        self.refresh()
        super().resizeEvent(e)

    def mousePressEvent(self, e):
        self.x0, self.y0 = e.position().x(), e.position().y()

    def mouseReleaseEvent(self, e):
        if self.x0 is None:
            return
        dx, dy = e.position().x() - self.x0, e.position().y() - self.y0
        right = e.button() == Qt.MouseButton.RightButton
        if abs(dx) > 30 and not right:
            self.owner.turn(1 if dx > 0 else -1)
        elif abs(dx) < 6 and abs(dy) < 6:
            self.owner.clicked(self.to_picture(e.position()), right)
        self.x0 = None

    def to_picture(self, pos):
        """Where a point of the widget falls in the jar's picture (which is drawn scaled and centred)."""
        pm = self.pixmap()
        if self.img is None or pm is None or pm.isNull():
            return None
        ox, oy = (self.width() - pm.width()) / 2, (self.height() - pm.height()) / 2
        k = self.img.width() / pm.width()
        return (pos.x() - ox) * k, (pos.y() - oy) * k

    def mouseDoubleClickEvent(self, e):
        self.owner.pause()

    def wheelEvent(self, e):
        self.owner.cut(-0.05 if e.angleDelta().y() > 0 else 0.05)


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{t('Atelier primordial · look at the worlds')} · {VERSION}")
        self.choices = worlds()
        self.pick = QComboBox()
        self.pick.addItems([c[0] for c in self.choices])
        self.pick.currentIndexChanged.connect(self.start)
        self.play = QPushButton(t('Pause'))
        self.play.clicked.connect(self.pause)
        self.keep = QPushButton(t('Picture'))
        self.keep.clicked.connect(self.save)
        self.note_b = QPushButton(t('Note'))
        self.note_b.clicked.connect(self.note)
        self.creature_b = QPushButton(t('Keep creature'))
        self.creature_b.clicked.connect(self.keep_creature)
        self.open_b = QPushButton(t('Open'))
        self.open_b.clicked.connect(self.open_creature)
        self.share_b = QPushButton(t('Share'))
        self.share_b.clicked.connect(self.share)
        self.colours_b = QPushButton(t('Colours'))
        self.colours_b.clicked.connect(self.next_mode)
        self.play_b = QPushButton(t('Play'))
        self.play_b.clicked.connect(self.new_game)
        self.minus_b = QPushButton('-')
        self.plus_b = QPushButton('+')
        for b in (self.minus_b, self.plus_b):
            b.setFixedWidth(34)
        self.minus_b.clicked.connect(lambda: self.brush(-1))
        self.plus_b.clicked.connect(lambda: self.brush(1))
        self.best_b = QPushButton(t('Best scores'))
        self.best_b.clicked.connect(self.show_best)
        self.radius, self.cellmap = 3, None
        self.game_line = QLabel('')
        self.game_line.setStyleSheet('font-weight:600')
        self.facts = QLabel('')
        self.help = QLabel(t('Drag: turn · wheel: cut · double click: pause · in a game, click: feed, right click: destroy, + and -: size'))
        from . import theme
        self.help.setStyleSheet('color:' + theme.soft_text())
        self.view = View(self)
        top = QHBoxLayout()
        top.addWidget(self.pick, 1)
        top.addWidget(self.play)
        top.addWidget(self.keep)
        bottom = QHBoxLayout()
        for b in (self.note_b, self.creature_b, self.open_b, self.share_b, self.colours_b):
            bottom.addWidget(b)
        bottom.addStretch(1)
        gamebar = QHBoxLayout()
        for b in (self.play_b, self.minus_b, self.plus_b, self.best_b):
            gamebar.addWidget(b)
        gamebar.addWidget(self.game_line, 1)
        lay = QVBoxLayout(self)
        lay.addLayout(top)
        lay.addWidget(self.view, 1)
        lay.addWidget(self.facts)
        lay.addLayout(bottom)
        lay.addLayout(gamebar)
        lay.addWidget(self.help)
        self.runner, self.last = None, None
        self.resize(820, 900)
        self.start(0)

    def paste_world(self, world):
        """Ctrl+V of a copied world (1.22.0): the same settings and seed, from step 0, in this window's cube."""
        self.start(0, U.from_json(world['settings']), f"{world.get('name') or 'pasted'} · pasted")

    def start(self, i, settings=None, label=None, target=None):
        if self.runner:
            self.runner.alive = False
            self.runner.wait()
        if settings is None:
            self.label, settings = self.choices[i]
        else:
            self.label = label
        self.runner = Runner(settings)
        self.runner.target = target
        self.runner.ended.connect(self.game_over)
        self.game_line.setText('')
        self.runner.picture.connect(self.shown)
        self.runner.start()
        self.play.setText(t('Pause'))

    def shown(self, a, facts, cellmap):
        self.last = (a, facts)
        self.cellmap = cellmap
        g = self.runner.game
        if g is not None:
            self.game_line.setText(t('Game · step {pas} of {n} · clicks left {k} · ball {r} · score {s}').format(
                pas=facts['pas'], n=jeu.GAME_STEPS, k=jeu.ACTIONS - len(g) - len(self.runner.queue), r=self.radius, s=f"{facts['score']:.2f}"))
        self.view.show_array(a)
        self.facts.setText(t('step {pas} · {regles} rules · effective number {d} · colours {c}').format(
            pas=facts['pas'], regles=facts['regles'], d=f"{facts['diversite']:.1f}", c=t(facts['couleurs'])))

    def pause(self):
        r = self.runner
        r.running = not r.running
        r.dirty = True
        self.play.setText(t('Go on') if not r.running else t('Pause'))

    def turn(self, k):
        self.runner.turn = (self.runner.turn + k) % 4
        self.runner.dirty = True

    def cut(self, dx):
        self.runner.open_x = float(np.clip(self.runner.open_x + dx, 0.1, 1.0))
        self.runner.dirty = True

    def next_mode(self):
        self.runner.mode = (self.runner.mode + 1) % len(MODES)
        self.runner.dirty = True

    def sheet(self, iso, **more):
        a, facts = self.last
        r = self.runner
        return dict(format='primordial-regard/1', kit=VERSION, horodatage_utc=iso, monde=self.label, cote=SIZE,
                    graine=r.settings.get('seed'), tourne=r.turn, coupe=r.open_x, **facts, **more,
                    note='One world, one seed: an observation, not a result. Nothing here is declared alive.')

    def tell(self, text):
        self.facts.setText(text)

    def fine_picture(self):
        """The picture to keep: the instant shown, drawn again at the shading chosen in Settings, in its look."""
        r = self.runner
        snap = r.snap
        if snap is None:
            return self.last[0]
        mode = MODES[r.mode][0]
        if mode == 'crispr' and not snap.get('genes'):
            mode = 'especes'
        cells = bocal.matter_colours(snap) if mode == 'matiere' else None
        jar = bocal.Jar(snap['total'], snap['G'], bocal.palette(snap, mode), turn=r.turn, quality=r.look.get('qualite', 'fin'),
                        open_to=(r.open_x, 1., 1.), cells=cells, smooth=True)
        for _ in jar.draw():
            pass
        return np.ascontiguousarray(rendu.apply(glass(jar, jar.smoothed()), r.look))

    def save(self):
        if not self.last:
            return
        stamp, iso = now()
        out = folder()
        with open(out / f'image_{stamp}.png', 'xb') as f:
            f.write(png_bytes(self.fine_picture()))
        sheet = self.sheet(iso, image=f'image_{stamp}.png', image_sha256=sha256(out / f'image_{stamp}.png'))
        with open(out / f'image_{stamp}.json', 'x', encoding='utf-8') as f:
            json.dump(sheet, f, ensure_ascii=False, indent=1, default=str)
        self.tell(t('Picture kept in {p}').format(p=out))

    def note(self):
        if not self.last:
            return
        d = NoteDialog(self, t('A note about this world'))
        if d.exec() != QDialog.DialogCode.Accepted or not d.text.toPlainText().strip():
            return
        stamp, iso = now()
        _, facts = self.last
        out = folder()
        text = (f'# Note, {iso} (UTC)\n\nWorld: {self.label}  \nSeed: {self.runner.settings.get("seed")}  \n'
                f'Step: {facts["pas"]} · {facts["regles"]} rules · effective number {facts["diversite"]:.2f}  \n'
                f'Kit: {VERSION}\n\n{d.text.toPlainText().strip()}\n')
        with open(out / f'note_{stamp}.md', 'x', encoding='utf-8') as f:
            f.write(text)
        with open(out / 'CARNET.md', 'a', encoding='utf-8') as f:
            f.write(f'- {iso} · note_{stamp}.md · {self.label}, step {facts["pas"]}\n')
        self.tell(t('Note kept in {p}').format(p=out))

    def keep_creature(self):
        r = self.runner
        if not self.last or r.snap is None:
            return
        if r.running:
            self.pause()
        stamp, iso = now()
        out = folder() / f'creature_{stamp}'
        out.mkdir()
        u = r.u
        with open(out / 'image.png', 'xb') as f:
            f.write(png_bytes(self.fine_picture()))
        with open(out / 'etat.npz', 'xb') as f:
            np.savez_compressed(f, A=np.asarray(u.A, np.float32), G=np.asarray(u.G), P=np.asarray(u.P),
                                Q=np.asarray(u.Q), parent=np.asarray(u.parent), pas=np.int64(u.tick))
        sheet = self.sheet(iso, format_creature='primordial-creature/1', pas_exact=int(u.tick),
                           reglages=_plain(r.settings), image='image.png', image_sha256=sha256(out / 'image.png'),
                           etat='etat.npz', etat_sha256=sha256(out / 'etat.npz'),
                           comment_revoir='Open it in the window (Open): the world is rebuilt from reglages and seed, '
                                          'then played to pas_exact. etat.npz holds the matter (A, z y x) and the rules.')
        with open(out / 'creature.json', 'x', encoding='utf-8') as f:
            json.dump(sheet, f, ensure_ascii=False, indent=1, default=str)
        with open(folder() / 'CARNET.md', 'a', encoding='utf-8') as f:
            f.write(f'- {iso} · creature_{stamp} · {self.label}, step {u.tick}\n')
        self.tell(t('Creature kept in {p}').format(p=out))

    def open_creature(self):
        path, _ = QFileDialog.getOpenFileName(self, t('Open a creature (creature.json)'), str(folder()), 'Creature (creature.json)')
        if not path:
            return
        self.load(path)

    def load(self, path):
        d = json.loads(Path(path).read_text(encoding='utf-8'))
        settings = U.from_json(d['reglages'])
        self.start(0, settings=settings, label=t('Shared creature: {m}').format(m=d.get('monde', '?')), target=int(d['pas_exact']))
        self.runner.turn, self.runner.open_x = int(d.get('tourne', 0)), float(d.get('coupe', 1.0))
        self.play.setText(t('Go on'))
        self.tell(t('Replaying the shared creature to step {n}…').format(n=d['pas_exact']))

    def share(self):
        out = share(folder(), folder().parent)
        self.tell(t('Notebook ready to send: {p}').format(p=out))

    # ---- the game ----
    def new_game(self):
        self.start(self.pick.currentIndex())
        self.runner.game = []
        self.game_line.setText(t('Game · {n} steps, {k} clicks · click: feed, right click: destroy').format(n=jeu.GAME_STEPS, k=jeu.ACTIONS))

    def brush(self, k):
        i = jeu.RADII.index(self.radius) if self.radius in jeu.RADII else 2
        self.radius = jeu.RADII[max(0, min(len(jeu.RADII) - 1, i + k))]
        self.tell(t('Ball of radius {r}').format(r=self.radius))

    def keyPressEvent(self, e):
        if e.text() in ('+', '='):
            self.brush(1)
        elif e.text() in ('-', '_'):
            self.brush(-1)
        else:
            super().keyPressEvent(e)

    def clicked(self, where, right):
        r = self.runner
        if r.game is None:
            if right:
                self.next_mode()
            return
        if where is None or self.cellmap is None or len(r.game) + len(r.queue) >= jeu.ACTIONS or r.u.tick >= jeu.GAME_STEPS:
            return
        cells, shape = self.cellmap
        u_, v_ = int(where[0]), int(where[1])
        if not (0 <= v_ < cells.shape[0] and 0 <= u_ < cells.shape[1]) or cells[v_, u_] < 0:
            self.tell(t('Click on matter (not on air).'))
            return
        x, y, z = (int(c) for c in np.unravel_index(int(cells[v_, u_]), shape))
        r.queue.append(dict(quoi='detruire' if right else 'nourrir', x=x, y=y, z=z, r=self.radius))

    def player(self):
        f = folder() / 'joueur.txt'
        if f.exists():
            return f.read_text(encoding='utf-8').strip()
        from .langues import settings
        if settings().get('bienvenue'):                 # the name given at the first launch, even empty (1.22.0)
            return settings().get('nom', '')
        name, ok = QInputDialog.getText(self, t('Your name for the scores'), t('A name or a nickname (optional):'))
        name = name.strip() if ok else ''
        f.write_text(name, encoding='utf-8')
        return name

    def game_over(self):
        r = self.runner
        if r.game is None:
            return
        stamp, iso = now()
        sc = jeu.score(r.u)
        sheet = dict(format='primordial-partie/1', kit=VERSION, horodatage_utc=iso, joueur=self.player(), monde=self.label,
                     reglages=_plain(r.settings), cote=SIZE, pas=jeu.GAME_STEPS, actions=r.game, score=sc)
        sheet['empreinte'] = jeu.fingerprint(sheet)
        out = folder() / f'partie_{stamp}.json'
        with open(out, 'x', encoding='utf-8') as f:
            json.dump(sheet, f, ensure_ascii=False, indent=1, default=str)
        best_f = folder() / 'meilleurs_scores.json'
        best = json.loads(best_f.read_text(encoding='utf-8')) if best_f.exists() else []
        best.append(dict(score=round(sc, 4), joueur=sheet['joueur'], monde=self.label, clics=len(r.game), horodatage_utc=iso,
                         partie=out.name, empreinte=sheet['empreinte']))
        best = sorted({b['empreinte']: b for b in best}.values(), key=lambda b: -b['score'])[:20]   # the same game counts once
        best_f.write_text(json.dumps(best, ensure_ascii=False, indent=1), encoding='utf-8')
        rank = next(i for i, b in enumerate(best, 1) if b['empreinte'] == sheet['empreinte']) if any(
            b['empreinte'] == sheet['empreinte'] for b in best) else None
        r.game = None
        self.play.setText(t('Go on'))
        self.game_line.setText(t('Game over · score {s}').format(s=f'{sc:.2f}') + (t(' · rank {k} of your best scores').format(k=rank) if rank else ''))
        self.tell(t('Game kept with its fingerprint {f}… in {p}').format(f=sheet['empreinte'][:12], p=out.name))

    def show_best(self):
        best_f = folder() / 'meilleurs_scores.json'
        best = json.loads(best_f.read_text(encoding='utf-8')) if best_f.exists() else []
        lines = [f'{i}. {b["score"]:.2f} · {b["joueur"] or "?"} · {b["monde"]} · {b["clics"]} {t("clicks")} · {b["empreinte"][:12]}…'
                 for i, b in enumerate(best[:10], 1)] or [t('No game yet: press Play.')]
        QMessageBox.information(self, t('Best scores'), '\n'.join(lines) +
                                '\n\n' + t('Each score can be checked: python -m primordial verifier_partie partie_….json'))

    def closeEvent(self, e):
        if self.runner:
            self.runner.alive = False
            self.runner.wait()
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
    w = Window()
    w.show()
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
