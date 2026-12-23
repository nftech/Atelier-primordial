"""The Gliders tab of the 1.25 window: every glider and lead in one list, any of them opened in open space on the
Petri dish, and the day's seed space mined on this computer as the browser miner does (100 universes of 1,000
worlds; 11, 22 ... 99 with two channels). The engine is the sealed one; a run here is a preview, the lab's daily
check is what counts. What each run keeps follows the storage level (poste.py):
  light    the entry, one line of numbers, the body's path every 10 steps
  normal   + the three channels seen from above every 250 steps, a picture at the end; every 10th step for travellers
  full     + every 10th step for every run
Since 1.29 each world mined is also recorded as a run file for the players (runs.py), in <data folder>/runs/hoper/, unless
the Player tab says otherwise: the matter and every view of it, at no extra computing.
Everything goes to <data folder>/tournoi/jour_DATE/uU_wN/. Nothing is written over. Nothing here is declared alive."""
import datetime
import json
import random
import shutil
import time
import urllib.parse
from pathlib import Path

import numpy as np
from PySide6.QtCore import QThread, QUrl, Qt, Signal
from PySide6.QtGui import QDesktopServices, QImage
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox, QProgressBar,
                               QPushButton, QSpinBox, QSplitter, QTableWidget, QTableWidgetItem, QTreeWidget,
                               QTreeWidgetItem, QVBoxLayout, QWidget)

from .. import tournoi as T
from ..i18n import tr

KIT = Path(__file__).resolve().parent.parent.parent
GH = 'https://github.com/nftech/Atelier-primordial'
SITE = 'https://nftech.github.io/Atelier-primordial/'


def today():
    return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


def picture(A, path, side=256):
    """The three channels seen from above (largest value down each column), as a PNG."""
    top = A.max(axis=3)                                          # (3, x, y)
    m = float(top.max()) or 1.
    rgb = np.clip(top / m * 255, 0, 255).astype(np.uint8).transpose(2, 1, 0).copy()   # (y, x, 3)
    h, w = rgb.shape[:2]
    img = QImage(rgb.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()
    img.scaled(side, side, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation).save(str(path))


class Miner(QThread):
    """Runs worlds of one universe of the day, one after another, until a body travels or it is stopped."""
    found = Signal(dict)
    nick = ''

    def __init__(self, date, univers, tried, folder, level, keep_going=False, runs='tous', runs_in=None, first=None):
        super().__init__()
        self.runs, self.runs_in, self.first, self.trip, self.recorded = runs, runs_in, first, None, None    # 1.29
        self.date, self.univers, self.tried, self.folder, self.level, self.keep_going = date, univers, set(tried), folder, level, keep_going
        self.stop, self.paused, self.tick, self.ms, self.world, self.name, self.error = False, False, 0, None, None, '', None
        self.last = None             # (matter, step) of the world being mined, for the viewer (1.25)

    def label(self):
        return tr('lab.poste.miner_chip', 'Planeurs : univers {u}, monde {w}').format(u=self.univers, w=self.world if self.world is not None else '…')

    def run(self):
        try:
            while not self.stop:
                free = [k for k in range(T.DAY_WORLDS) if k not in self.tried]
                if not free:
                    return
                k = self.first if self.first in free else random.choice(free)
                self.first = None
                self.world, self.tick = k, 0
                r = self.one(k)
                if r is None:
                    return
                self.tried.add(k)
                self.found.emit(r)
                if r['voyage'] and not self.keep_going:
                    return
        except Exception as e:                                    # shown in the tab, never silent
            self.error = f'{type(e).__name__}: {e}'

    def one(self, k):
        w = T.day_world(self.date, k, self.univers)
        e = T.day_entry(self.date, k, univers=self.univers)
        self.name = T.auto_name(e)
        d = self.folder / f'u{self.univers:03d}_w{k:03d}'
        d.mkdir(parents=True, exist_ok=True)
        path, views, steps, t0 = [], [], [], time.time()

        class Stop(Exception):
            pass

        def watch(t, A, pos):
            while self.paused and not self.stop:
                time.sleep(.2)
            if self.stop:
                raise Stop()
            self.tick = t
            self.ms = (time.time() - t0) * 1000 / max(t, 1)
            self.last = (np.array(A, copy=True), t)
            self.trip = np.array(pos)
            path.append([t, *[round(float(x), 3) for x in pos]])
            if self.level != 'leger' and t % 250 == 0:
                views.append(A.max(axis=3).astype(np.float32))
            if self.level != 'leger':
                steps.append(np.clip(A / max(float(A.max()), 1e-12) * 255, 0, 255).astype(np.uint8))
            if t == T.STEPS and self.level != 'leger':
                picture(A, d / 'fin.png')
        from .. import lots, runs
        rec = None
        if self.runs in ('tous', 'voyageurs'):
            rec = runs.Recorder(dict(adresse=f'jour/{self.date}/u{self.univers}/w{k}', lot='hoper', action='seul', genre='glider', nom=self.name,
                                     par=self.nick or None), e)
        final = {}

        def see(t, u, pos, centre):
            final['u'] = u
            rec.keep(t, u, travel=pos, centre=centre)
        try:
            dist, st, cells, hops = T.follow_in_cube(w['reglages'], w['graine'], watch=watch, watch_every=10,
                                                     emptied=T.TWO_CHANNEL.get(self.univers, -1), see=see if rec else None)
        except Stop:
            return None
        travels = bool(dist >= T.TRAVEL and st >= T.STRAIGHT)
        row = dict(date=self.date, univers=self.univers, numero=k, nom=self.name, distance=round(dist, 2), rectitude=round(st, 3),
                   cases=int(cells), sauts_suivi=int(hops), voyage=travels, secondes=round(time.time() - t0), niveau=self.level,
                   moteur=T._engine())
        self.recorded = None
        if rec and (travels or self.runs == 'tous'):               # the run, for the players; a disk that fills up stops nothing
            try:
                root = self.runs_in or lots.folder()
                root.mkdir(parents=True, exist_ok=True)
                if shutil.disk_usage(root).free > lots.DISK_LEFT:
                    lots.facts_of(final['u'], rec)
                    rec.fiche.update(voyage=travels, distance=row['distance'], rectitude=row['rectitude'])
                    self.recorded = rec.save(lots.file_of(dict(lot='hoper', adresse=rec.fiche['adresse']), root))
            except OSError as err:
                self.error = f'{type(err).__name__}: {err}'
        if not (d / 'resultat.json').exists():
            (d / 'resultat.json').write_text(json.dumps(dict(row, entree=e), ensure_ascii=False, indent=1), encoding='utf-8')
        if not (d / 'chemin.csv').exists():
            (d / 'chemin.csv').write_text('pas,x,y,z\n' + ''.join(f'{p[0]},{p[1]},{p[2]},{p[3]}\n' for p in path), encoding='utf-8')
        if views and not (d / 'vues.npz').exists():
            np.savez_compressed(d / 'vues.npz', vues=np.array(views), pas=np.arange(len(views)) * 250)
        if steps and (self.level == 'complet' or travels) and not (d / 'pas.npz').exists():
            np.savez_compressed(d / 'pas.npz', A=np.array(steps), pas=np.arange(len(steps)) * 10)
        with open(self.folder / 'essais.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
        return row


class Gliders(QWidget):
    """Left: the gliders and leads. Right: mining the day's seed space."""

    def __init__(self, main):
        super().__init__()
        self.main, self.miner, self.date = main, None, today()
        split = QSplitter(Qt.Orientation.Horizontal)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.addWidget(split)

        # ---- left: the list
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.addWidget(QLabel('<b>' + tr('lab.poste.planeurs_titre', 'Les planeurs et les pistes') + '</b>'))
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([tr('lab.poste.col_nom', 'Nom'), tr('lab.poste.col_ou', 'D’où il vient'), tr('lab.poste.col_etat', 'Où il en est')])
        self.tree.header().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.tree.itemDoubleClicked.connect(lambda *_: self.open_selected())
        self.tree.currentItemChanged.connect(lambda *_: (self.preview_selected(), self.show_note()))
        from .apercu import Preview
        self.preview = Preview()
        vsplit = QSplitter(Qt.Orientation.Vertical)
        vsplit.addWidget(self.tree)
        vsplit.addWidget(self.preview)
        vsplit.setSizes([380, 420])
        ll.addWidget(vsplit, 1)
        row = QHBoxLayout()
        self.side = QComboBox()
        for s in (32, 48, 64, 80):
            self.side.addItem(tr('lab.poste.boite_de', 'boîte de {n}').format(n=s), s)
        self.side.setCurrentIndex(1)
        b = QPushButton(tr('lab.poste.ouvrir_espace_ouvert', 'Ouvrir en espace ouvert'))
        b.clicked.connect(self.open_selected)
        row.addWidget(b)
        row.addWidget(self.side)
        rob = QPushButton(tr('lab.robustesse.bouton', 'Tester sa robustesse'))
        rob.setToolTip(tr('lab.robustesse.bouton_aide', 'Référence, pas de temps divisé par deux, grille plus fine : côte à côte'))
        rob.clicked.connect(self.test_selected)
        row.addWidget(rob)
        page = QPushButton(tr('lab.poste.page_site', 'La page des planeurs'))
        page.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(SITE + 'gliders.html')))
        row.addWidget(page)
        row.addStretch(1)
        ll.addLayout(row)
        row2 = QHBoxLayout()                                     # 1.25.7: yours to mark, privately
        self.star = QPushButton(tr('lab.poste.favori', '★ Favori'))
        self.star.setToolTip(tr('lab.poste.favori_aide', 'Garder ce planeur parmi vos favoris (pour vous seul, sur cet ordinateur)'))
        self.star.clicked.connect(self.toggle_favourite)
        row2.addWidget(self.star)
        note_b = QPushButton(tr('lab.poste.note_bouton', 'Note…'))
        note_b.setToolTip(tr('lab.poste.note_aide', 'Une note privée sur ce planeur, ou un petit signalement à envoyer au labo : ce n’est pas une participation au tournoi'))
        note_b.clicked.connect(self.edit_note)
        row2.addWidget(note_b)
        self.kit_b = QPushButton(tr('lab.poste.demander_kit', 'Demander à un kit…'))       # 1.25.9: the glider socket
        self.kit_b.setToolTip(tr('lab.poste.demander_kit_aide', 'Ouvrir un kit avec ce planeur déjà choisi (les kits qui se branchent sur un planeur du catalogue)'))
        self.kit_b.clicked.connect(self.ask_kit)
        row2.addWidget(self.kit_b)
        self.note_shown = QLabel()
        self.note_shown.setWordWrap(True)
        self.note_shown.setStyleSheet('color: #8a92a8;')
        row2.addWidget(self.note_shown, 1)
        ll.addLayout(row2)
        split.addWidget(left)

        # ---- right: mining
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.addWidget(QLabel('<b>' + tr('lab.poste.miner_titre', 'Miner l’espace de graines du jour') + '</b>'))
        note = QLabel(tr('lab.poste.miner_note', 'Chaque jour (UTC) a 100 univers de 1 000 mondes, tirés par le code à partir de la date, '
                                                  'les mêmes pour tous ; dans les univers 11, 22, 33 … 99, un canal est vidé au départ. '
                                                  'Un monde ici est un aperçu : l’ordinateur du labo vérifie chaque trouvaille de la même façon, '
                                                  'et seule cette vérification compte.'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        rl.addWidget(note)
        form = QHBoxLayout()
        self.day = QLabel()
        form.addWidget(self.day)
        form.addWidget(QLabel(tr('lab.poste.univers', 'Univers')))
        self.univ = QSpinBox()
        self.univ.setRange(1, T.DAY_UNIVERSES)
        self.univ.valueChanged.connect(self.refresh)
        form.addWidget(self.univ)
        self.two = QLabel()
        form.addWidget(self.two)
        form.addStretch(1)
        rl.addLayout(form)
        nick = QHBoxLayout()
        nick.addWidget(QLabel(tr('lab.poste.pseudo', 'Pseudo')))
        self.nick = QLineEdit(main.setting('pseudo', ''))
        self.nick.setMaxLength(24)
        self.nick.setPlaceholderText(tr('lab.poste.pseudo_aide', 'pour les scores du tournoi'))
        self.nick.editingFinished.connect(lambda: main.set_setting('pseudo', self.nick.text().strip()))
        nick.addWidget(self.nick, 1)
        rl.addLayout(nick)
        go = QHBoxLayout()
        self.go = QPushButton(tr('lab.poste.miner', 'Miner'))
        self.go.clicked.connect(self.toggle)
        go.addWidget(self.go)
        eye = QPushButton('👁 ' + tr('lab.apercu.voir_mineur', 'Voir le monde miné'))
        eye.setToolTip(tr('lab.apercu.voir_mineur_aide', 'Montre en 3D le monde que le mineur essaie en ce moment'))
        eye.clicked.connect(self.watch_miner)
        go.addWidget(eye)
        self.progress = QProgressBar()
        self.progress.setRange(0, T.STEPS)
        go.addWidget(self.progress, 1)
        rl.addLayout(go)
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([tr('lab.poste.col_univers', 'Univers'), tr('lab.poste.col_monde', 'Monde'), tr('lab.poste.col_nom', 'Nom'),
                                              tr('lab.poste.col_distance', 'Depuis le départ'), tr('lab.poste.col_rectitude', 'Rectitude'),
                                              tr('lab.poste.col_cases', 'Cases'), tr('lab.poste.col_voyage', 'Voyage')])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.itemSelectionChanged.connect(self.preview_found)
        rl.addWidget(self.table, 1)
        acts = QHBoxLayout()
        for label, fn in ((tr('lab.poste.ouvrir_trouvaille', 'Ouvrir en espace ouvert'), self.open_found),
                          (tr('lab.poste.envoyer_planeur', 'Envoyer au tournoi'), self.send_glider),
                          (tr('lab.poste.envoyer_resultats', 'Envoyer mes résultats'), self.send_results),
                          (tr('lab.poste.dossier', 'Le dossier'), lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.folder()))))):
            b = QPushButton(label)
            b.clicked.connect(fn)
            acts.addWidget(b)
        acts.addStretch(1)
        rl.addLayout(acts)
        self.say = QLabel()
        self.say.setWordWrap(True)
        rl.addWidget(self.say)
        split.addWidget(right)
        split.setSizes([480, 640])
        self.fill_tree()
        self.refresh()

    # ---------- favourites and notes (1.25.7): private, in <data folder>/planeurs_marques.json
    @staticmethod
    def key_of(what):
        return ':'.join(str(x) for x in (what[:4] if what[0] == 'jour' else what[:2]))

    def marks(self):
        if getattr(self, '_marks', None) is None:
            try:
                self._marks = json.loads((self.main.data_folder() / 'planeurs_marques.json').read_text(encoding='utf-8'))
            except (OSError, ValueError):
                self._marks = {}
        return self._marks

    def save_marks(self):
        f = self.main.data_folder() / 'planeurs_marques.json'
        f.parent.mkdir(parents=True, exist_ok=True)
        keep = {k: v for k, v in self.marks().items() if v.get('favori') or v.get('note')}
        tmp = f.with_suffix('.tmp')
        tmp.write_text(json.dumps(keep, ensure_ascii=False, indent=1), encoding='utf-8')
        tmp.replace(f)
        self._marks = keep

    def current_what(self):
        it = self.tree.currentItem()
        return it.data(0, Qt.ItemDataRole.UserRole) if it else None

    def name_of_current(self):
        import re
        it = self.tree.currentItem()
        return re.sub(r'^[★✎ ]+', '', it.text(0)) if it else ''

    def toggle_favourite(self):
        what = self.current_what()
        if not what:
            self.say.setText(tr('lab.robustesse.choisir', 'Choisissez d’abord un planeur, une piste ou un de vos mondes.'))
            return
        m = self.marks().setdefault(self.key_of(what), {})
        m['favori'] = not m.get('favori')
        m.setdefault('nom', self.name_of_current())
        m['quoi'] = list(what)
        self.save_marks()
        self.fill_tree(select=what)

    def fingerprint_of(self, what):
        """The fingerprint of a body the lab has registered (a world of a day that was sent and checked), or None."""
        if what[0] != 'jour':
            return None
        try:
            for line in json.loads((KIT / 'planeurs' / 'registre.json').read_text(encoding='utf-8')).get('lignes', []):
                j = (line.get('entree') or {}).get('jour') or {}
                if isinstance(j, dict) and j.get('date') == what[1] and j.get('numero') == what[2] and j.get('univers', 1) == what[3]:
                    return line.get('empreinte')
        except (OSError, ValueError):
            pass
        return None

    def note_url(self, what, name, text):
        """The GitHub page that sends this note to the lab: on a registered body, the note form (it goes to the body's
        page after the daily run); otherwise a plain issue that says what it is about. Never a tournament entry."""
        fp = self.fingerprint_of(what)
        if fp and len(text) <= T.NOTE_MAX:
            block = '```atelier-note\n' + json.dumps(dict(format=T.NOTE_FORMAT, corps=fp[:12], texte=text), ensure_ascii=False) + '\n```'
            return f"{GH}/issues/new?template=note.yml&title={urllib.parse.quote('Note: ' + name)}&block={urllib.parse.quote(block)}"
        about = dict(code=f'catalogue, world {what[1]}', piste=f'lead {what[1]}').get(what[0]) or f'day {what[1]}, universe {what[3]}, world {what[2]}'
        from .. import VERSION
        body = f'{text}\n\n---\nAbout: {name} ({about}). A note or a small issue, not a tournament entry. Kit {VERSION}.'
        return f"{GH}/issues/new?title={urllib.parse.quote('Note: ' + name)}&body={urllib.parse.quote(body)}"

    def edit_note(self):
        from PySide6.QtWidgets import QDialog, QDialogButtonBox, QPlainTextEdit
        what = self.current_what()
        if not what:
            self.say.setText(tr('lab.robustesse.choisir', 'Choisissez d’abord un planeur, une piste ou un de vos mondes.'))
            return
        name = self.name_of_current()
        m = self.marks().get(self.key_of(what), {})
        d = QDialog(self)
        d.setWindowTitle(tr('lab.poste.note_titre', 'Note sur {n}').format(n=name))
        lay = QVBoxLayout(d)
        info = QLabel(tr('lab.poste.note_explique', 'Une note pour vous (une remarque, un petit problème, une idée). Elle reste sur cet ordinateur. '
                                                    '« Garder et envoyer au labo » ouvre en plus GitHub avec la note déjà écrite : là, elle devient publique, '
                                                    'sous votre nom GitHub, et c’est vous qui l’envoyez. Ce n’est pas une participation au tournoi.'))
        info.setWordWrap(True)
        lay.addWidget(info)
        text = QPlainTextEdit(m.get('note', ''))
        text.setMinimumSize(460, 160)
        lay.addWidget(text)
        box = QDialogButtonBox()
        keep = box.addButton(tr('lab.poste.note_garder', 'Garder (privée)'), QDialogButtonBox.ButtonRole.AcceptRole)
        send = box.addButton(tr('lab.poste.note_envoyer', 'Garder et envoyer au labo…'), QDialogButtonBox.ButtonRole.ActionRole)
        box.addButton(QDialogButtonBox.StandardButton.Cancel)
        lay.addWidget(box)
        box.rejected.connect(d.reject)
        keep.clicked.connect(d.accept)
        send.clicked.connect(lambda: d.done(2))
        got = d.exec()
        if not got:
            return
        self.set_note(what, name, text.toPlainText().strip())
        if got == 2 and text.toPlainText().strip():
            QDesktopServices.openUrl(QUrl(self.note_url(what, name, text.toPlainText().strip())))

    def set_note(self, what, name, text):
        m = self.marks().setdefault(self.key_of(what), {})
        m['note'], m['quoi'] = text, list(what)
        m.setdefault('nom', name)
        m['quand'] = time.strftime('%Y-%m-%d %H:%M')
        self.save_marks()
        self.fill_tree(select=what)

    def ask_kit(self):
        """The kits that plug into a glider, as a menu; the one chosen opens with this glider in it."""
        from PySide6.QtWidgets import QMenu
        from .banc_kit import code_of
        from .prises import kits_for, plug
        what = self.current_what()
        code, found = code_of(what), kits_for('planeur')
        if code is None or not found:
            self.say.setText(tr('lab.poste.demander_kit_non2', 'Choisissez un planeur, une piste ou un de vos mondes ; les kits viennent avec le téléchargement « tout en un ».'))
            return None
        name = self.name_of_current()
        menu = QMenu(self)
        for key, title in found:
            menu.addAction(title, lambda key=key: plug(self.main, key, ('planeur', code, name)))
        menu.popup(self.kit_b.mapToGlobal(self.kit_b.rect().bottomLeft()))
        self._kit_menu = menu
        return menu

    def show_note(self):
        what = self.current_what()
        m = self.marks().get(self.key_of(what), {}) if what else {}
        self.star.setText(tr('lab.poste.favori_oui', '★ Favori (retirer)') if m.get('favori') else tr('lab.poste.favori', '★ Favori'))
        self.note_shown.setText('✎ ' + m['note'] if m.get('note') else '')

    # ---------- the list
    def fill_tree(self, select=None):
        if select is None and self.tree.currentItem() is not None:
            select = self.tree.currentItem().data(0, Qt.ItemDataRole.UserRole)
        self.tree.blockSignals(True)
        self.tree.clear()
        groups = {}
        marks = self.marks()

        def group(key, title):
            if key not in groups:
                groups[key] = QTreeWidgetItem([title])
                groups[key].setFirstColumnSpanned(True)
                self.tree.addTopLevelItem(groups[key])
            return groups[key]
        from ..espace_ouvert import gliders
        g = group('cat', tr('lab.poste.groupe_catalogue', 'Le catalogue de l’étude 10'))
        for code, name, *_ in gliders():
            it = QTreeWidgetItem([name, tr('lab.poste.etude10_monde', 'étude 10, monde {code}').format(code=code), tr('lab.poste.catalogue', 'catalogue')])
            it.setData(0, Qt.ItemDataRole.UserRole, ('code', code))
            g.addChild(it)
        reg = KIT / 'pistes' / 'pistes.json'
        if reg.exists():
            leads = json.loads(reg.read_text(encoding='utf-8')).get('pistes', [])
            for L in sorted(leads, key=lambda L: L['id'], reverse=True):
                if 'rencontre' in L:
                    continue
                inprog = L.get('statut') == 'en cours'
                g = group('in' if inprog else 'out', tr('lab.poste.groupe_pistes', 'Les pistes, dernières trouvées d’abord') if inprog
                          else tr('lab.poste.groupe_ecartees', 'Les pistes écartées, avec la raison'))
                state = tr('lab.poste.etape', 'étape {n}').format(n=L['etape']) if inprog else L['statut']
                it = QTreeWidgetItem([f"{L['id']} · {L.get('nom', '')}", L['monde'], state])
                it.setData(0, Qt.ItemDataRole.UserRole, ('piste', L['id']))
                g.addChild(it)
        # every world this computer has mined, every day, newest first: kept to try again (1.25)
        mine = []
        for f in (self.main.data_folder() / 'tournoi').glob('jour_*/u*_w*/resultat.json'):
            try:
                r = json.loads(f.read_text(encoding='utf-8'))
                mine.append(r)
            except (OSError, ValueError):
                continue
        mine.sort(key=lambda r: (r.get('date', ''), r.get('fini', ''), r.get('numero', 0)), reverse=True)
        if mine:
            g = group('mine', tr('lab.poste.groupe_mes_mondes', 'Mes mondes minés, les plus récents d’abord'))
            for r in mine:
                state = (tr('lab.poste.voyage_oui', 'voyage : {d:g} cases') if r.get('voyage') else tr('lab.poste.voyage_non', 'ne voyage pas ({d:g} cases)')).format(d=r.get('distance', 0))
                it = QTreeWidgetItem([r.get('nom', ''), f"{r.get('date', '')} · u{r.get('univers', 1)} · w{r.get('numero', '')}", state])
                it.setData(0, Qt.ItemDataRole.UserRole, ('jour', r.get('date'), r.get('numero'), r.get('univers', 1), r.get('nom')))
                g.addChild(it)
        found = None
        favourites = []
        for gi in range(self.tree.topLevelItemCount()):          # ★ and ✎ on what you marked; your note on hover
            top = self.tree.topLevelItem(gi)
            for ci in range(top.childCount()):
                it = top.child(ci)
                what = it.data(0, Qt.ItemDataRole.UserRole)
                m = marks.get(self.key_of(what), {}) if what else {}
                if m.get('favori') or m.get('note'):
                    it.setText(0, ('★ ' if m.get('favori') else '') + ('✎ ' if m.get('note') else '') + it.text(0))
                    if m.get('note'):
                        it.setToolTip(0, m['note'])
                    if m.get('favori'):
                        favourites.append(it)
                if select is not None and what is not None and tuple(what) == tuple(select):
                    found = it
        if favourites:                                           # the favourites first, as a group of their own
            fav = QTreeWidgetItem([tr('lab.poste.groupe_favoris', '★ Mes favoris')])
            fav.setFirstColumnSpanned(True)
            self.tree.insertTopLevelItem(0, fav)
            for it in favourites:
                c = it.clone()
                fav.addChild(c)
            self.tree.expandItem(fav)
        self.tree.expandItem(groups.get('cat'))
        if 'in' in groups:
            self.tree.expandItem(groups['in'])
        if 'mine' in groups:
            self.tree.expandItem(groups['mine'])
        self.tree.blockSignals(False)
        if found is not None:
            self.tree.blockSignals(True)                         # the same one stays chosen, without playing it again
            self.tree.setCurrentItem(found)
            self.tree.blockSignals(False)
        self.show_note()

    def preview_selected(self):
        """Play the glider or lead clicked in the list, as the check replays it."""
        it = self.tree.currentItem()
        what = it.data(0, Qt.ItemDataRole.UserRole) if it else None
        if not what:
            return
        from .. import films as F
        try:
            src = (F.source_code(what[1]) if what[0] == 'code' else F.source_day(*what[1:]) if what[0] == 'jour'
                   else F.source_lead(KIT / 'pistes' / what[1]))
        except Exception as e:
            self.say.setText(f'{type(e).__name__}: {e}')
            return
        self.preview.play(src)

    def selected_source(self):
        it = self.tree.currentItem()
        what = it.data(0, Qt.ItemDataRole.UserRole) if it else None
        if not what:
            return None
        from .. import films as F
        return (F.source_code(what[1]) if what[0] == 'code' else F.source_day(*what[1:]) if what[0] == 'jour'
                else F.source_lead(KIT / 'pistes' / what[1]))

    def test_selected(self):
        try:
            src = self.selected_source()
        except Exception as e:
            self.say.setText(f'{type(e).__name__}: {e}')
            return
        if src is None:
            self.say.setText(tr('lab.robustesse.choisir', 'Choisissez d’abord un planeur, une piste ou un de vos mondes.'))
            return
        self.main.robustness(src, of='planeurs')

    def preview_found(self):
        r = self.chosen()
        if not r:
            return
        from .. import films as F
        self.preview.play(F.source_day(r['date'], r['numero'], r.get('univers', 1), r.get('nom')))

    def look_at_spotted(self):
        r, self.spotted = getattr(self, 'spotted', None), None
        if r:
            from .. import films as F
            self.preview.play(F.source_day(r['date'], r['numero'], r.get('univers', 1), r.get('nom')))

    def watch_miner(self):
        """Show the world the miner is trying now (the eye of the running strip comes here too)."""
        m = self.miner
        if m is None or not m.isRunning():
            self.say.setText(tr('lab.apercu.mineur_arrete', 'Le mineur ne tourne pas : lancez « Miner » d’abord.'))
            return

        def grab():
            last = m.last if m.isRunning() else None
            if last is None:
                return None
            A, t = last
            return A, t, tr('lab.apercu.legende_mineur', 'univers {u}, monde {w} · {n} · pas {t}').format(u=m.univers, w=m.world, n=m.name, t=t), m.trip
        self.preview.watch(grab, tr('lab.apercu.titre_mineur', 'Le mineur, en direct'))

    def open_selected(self):
        try:
            self._open_selected()
        except Exception as e:                               # never silent: say what went wrong
            self.say.setText(tr('lab.poste.erreur', 'Le moteur s’est arrêté : {e}').format(e=f'{type(e).__name__}: {e}'))

    def _open_selected(self):
        it = self.tree.currentItem()
        what = it.data(0, Qt.ItemDataRole.UserRole) if it else None
        if not what:
            return
        bench = self.main.bench()
        side = self.side.currentData()
        if what[0] == 'code':
            bench.add_glider(what[1], side)
        elif what[0] == 'jour':
            e = T.day_entry(what[1], what[2], univers=what[3])
            d = e['depart']
            self.open_world(e['monde'], d['graine'], d['canaux'], d['canal_vide'], what[4] or T.auto_name(e), side)
        else:
            r = json.loads((KIT / 'pistes' / what[1] / 'reglages.json').read_text(encoding='utf-8'))
            self.open_world(r['reglages'], r['graine_boule'], r['canaux'], r.get('canal_vide_au_depart', -1), r.get('nom') or what[1], side)
        self.main.show_beside('paillasse', of='planeurs')

    def open_world(self, settings, seed, channels, emptied, name, side):
        from ..espace_ouvert import world_start
        from .. import boite as B                           # T_REF: the reference temperature, as the bench's own add_glider
        bench = self.main.bench()
        try:
            dish, start = world_start(settings, int(seed), int(channels), (int(emptied),) if emptied is not None and int(emptied) >= 0 else (),
                                      name, T.BALL, int(side))
        except ValueError as e:
            self.say.setText(str(e))
            return
        bench.add(dish, 'espace ouvert', 'espace ouvert', (), B.T_REF, start=start, reseed=False)

    # ---------- mining
    def folder(self):
        f = self.main.data_folder() / 'tournoi' / f'jour_{self.date}'
        f.mkdir(parents=True, exist_ok=True)
        return f

    def rows(self):
        p = self.folder() / 'essais.jsonl'
        return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x.strip()] if p.exists() else []

    def refresh(self, *_):
        if self.date != today() and not (self.miner and self.miner.isRunning()):
            self.date = today()
        self.day.setText(tr('lab.poste.jour', 'Jour {d}').format(d=self.date))
        u = self.univ.value()
        c = T.TWO_CHANNEL.get(u)
        self.two.setText(tr('lab.poste.deux_canaux', 'deux canaux : {c} vidé au départ').format(
            c=[tr('lab.poste.rouge', 'rouge'), tr('lab.poste.vert', 'vert'), tr('lab.poste.bleu', 'bleu')][c]) if c is not None else '')
        rows = self.rows()
        self.table.setRowCount(len(rows))
        for i, r in enumerate(reversed(rows)):
            vals = [r.get('univers', 1), r['numero'], r['nom'], r['distance'], r['rectitude'], r['cases'],
                    tr('lab.poste.oui', 'oui') if r['voyage'] else tr('lab.poste.non', 'non')]
            for j, v in enumerate(vals):
                item = QTableWidgetItem(str(v))
                item.setData(Qt.ItemDataRole.UserRole, r)
                self.table.setItem(i, j, item)

    def toggle(self):
        if self.miner and self.miner.isRunning():
            self.miner.stop = True
            self.miner.wait(30000)
            self.after()
            return
        u = self.univ.value()
        tried = {r['numero'] for r in self.rows() if r.get('univers', 1) == u}
        self.miner = Miner(self.date, u, tried, self.folder(), self.main.setting('stockage', 'normal'),
                           runs=self.main.setting('enregistrer', 'tous'), runs_in=self.main.data_folder() / 'runs')
        self.miner.nick = self.nick.text().strip()
        self.miner.found.connect(self.on_found)
        self.miner.finished.connect(self.after)
        self.main.with_workers(self.miner)
        self.miner.start()
        self.go.setText(tr('lab.poste.arreter', 'Arrêter'))
        self.say.setText('')

    def after(self):
        self.go.setText(tr('lab.poste.miner', 'Miner'))
        self.progress.setValue(0)
        if self.miner and self.miner.error:
            self.say.setText(tr('lab.poste.erreur', 'Le moteur s’est arrêté : {e}').format(e=self.miner.error))

    def on_found(self, r):
        if r.get('voyage'):
            self.spotted = r                                    # purple in the strip until it is looked at
        self.refresh()
        self.fill_tree()                                   # the new world joins « Mes mondes minés »
        if r['voyage']:
            self.say.setText(tr('lab.poste.voyage_trouve', '{n} voyage : {d} cases depuis le départ, rectitude {s}. Envoyez-le au tournoi : le labo le vérifiera.')
                             .format(n=r['nom'], d=r['distance'], s=r['rectitude']))

    def tick(self):
        """Called by the window every half second."""
        if self.miner and self.miner.isRunning():
            self.progress.setValue(int(self.miner.tick))

    def running(self):
        """For the running strip: [(label, step, ms, paused, toggle[, view[, extra]])]."""
        from .. import films as F
        m = self.miner
        if m and m.isRunning():
            out = [(m.label(), m.tick, m.ms, m.paused, lambda: setattr(m, 'paused', not m.paused), self.watch_miner,
                    dict(progress=m.tick / T.STEPS,
                         actions=[(tr('lab.poste.menu_video_monde', 'Une vidéo de ce monde'), lambda: m.world is not None and self.main.film(
                                       [F.source_day(m.date, m.world, m.univers, m.name)])),
                                  (tr('lab.poste.menu_arreter_mineur', 'Arrêter le mineur'), self.toggle),
                                  (tr('lab.poste.menu_dossier', 'Ses données (le dossier)'), lambda: self.main.folder_of(self.folder())),
                                  (tr('lab.poste.menu_export', 'Exporter ses données (un zip)'), lambda: self.main.export(self.folder(), 'tournoi_' + self.date))]))]
        elif m is not None and m.error:
            out = [(tr('lab.poste.chip_mineur_erreur', 'Mineur arrêté sur une erreur'), None, None, False, None, None, 'error')]
        else:
            out = []
        r = getattr(self, 'spotted', None)
        if r:
            src = F.source_day(r['date'], r['numero'], r.get('univers', 1), r.get('nom'))
            out.append((tr('lab.poste.chip_trouve', '{n} voyage : {d:g} cases').format(n=r['nom'], d=r['distance']), None, None, False, None,
                        self.look_at_spotted, dict(state='interesting', actions=[
                            (tr('lab.poste.menu_video', 'Faire une vidéo de ce planeur'), lambda s=src: self.main.film([s])),
                            (tr('lab.robustesse.bouton', 'Tester sa robustesse'), lambda s=src: self.main.robustness(s, of='planeurs')),
                            (tr('lab.poste.menu_vu', 'Vu : retirer de la barre'), lambda: setattr(self, 'spotted', None))])))
        for x in self.preview.running():
            src = self.preview.source
            out.append((*x, lambda: None, dict(progress=(x[1] or 0) / T.STEPS, slow_ok=True,   # its 3D is the viewer; free time only
                                       actions=[(tr('lab.poste.menu_video', 'Faire une vidéo de ce planeur'), lambda s=src: self.main.film([s])),
                                                (tr('lab.robustesse.bouton', 'Tester sa robustesse'), lambda s=src: self.main.robustness(s, of='planeurs')),
                                                (tr('lab.poste.menu_arreter_apercu', 'Arrêter l’aperçu'), self.preview.stop)])))
        return out

    def stop_all(self):
        self.preview.stop()
        if self.miner and self.miner.isRunning():
            self.miner.stop = True
            self.miner.wait(30000)

    # ---------- sending
    def chosen(self):
        it = self.table.currentItem()
        return it.data(Qt.ItemDataRole.UserRole) if it else None

    def open_found(self):
        try:
            self._open_found()
        except Exception as e:
            self.say.setText(tr('lab.poste.erreur', 'Le moteur s’est arrêté : {e}').format(e=f'{type(e).__name__}: {e}'))

    def _open_found(self):
        r = self.chosen()
        if not r:
            return
        e = T.day_entry(r['date'], r['numero'], univers=r.get('univers', 1))
        d = e['depart']
        self.open_world(e['monde'], d['graine'], d['canaux'], d['canal_vide'], r['nom'], self.side.currentData())
        self.main.show_beside('paillasse', of='planeurs')

    def send_glider(self):
        self.send(self.chosen())

    def send(self, r):
        """Open GitHub with the entry of a mined world written in (also for the Player tab, 1.29): the person sends it."""
        if not r or not r['voyage']:
            QMessageBox.information(self, tr('lab.poste.envoyer_planeur', 'Envoyer au tournoi'),
                                    tr('lab.poste.choisir_voyageur', 'Choisissez d’abord un monde dont le corps voyage.'))
            return
        j = dict(date=r['date'], numero=r['numero'])
        if r.get('univers', 1) != 1:
            j['univers'] = r['univers']
        e = dict(format='planeur/1', jour=j)
        p = self.nick.text().strip()
        if p:
            e['pseudo'] = p
        block = '```atelier-planeur\n' + json.dumps(e) + '\n```'
        title = f"Glider: {r['nom']} ({r['date']}, universe {r.get('univers', 1)}, world {r['numero']})"
        QDesktopServices.openUrl(QUrl(f"{GH}/issues/new?template=planeur.yml&title={urllib.parse.quote(title)}&block={urllib.parse.quote(block)}"))

    def send_results(self):
        rows = [r for r in self.rows() if r['date'] == self.date]
        if not rows:
            return
        o = dict(format='essais/1', jour=self.date, essais=[[r['numero'], r['distance'], r['rectitude'], r['cases'], int(r['voyage']), r.get('univers', 1)] for r in rows])
        p = self.nick.text().strip()
        if p:
            o['pseudo'] = p
        block = '```atelier-essais\n' + json.dumps(o) + '\n```'
        url = f"{GH}/issues/new?template=essais.yml&title={urllib.parse.quote(f'Results: {p} {self.date} ({len(rows)})')}&block={urllib.parse.quote(block)}"
        if len(url) > 7600:
            from PySide6.QtWidgets import QApplication
            QApplication.clipboard().setText(block)
            QMessageBox.information(self, tr('lab.poste.envoyer_resultats', 'Envoyer mes résultats'),
                                    tr('lab.poste.trop_long', 'Trop de résultats pour un lien : le bloc est copié. Collez-le dans un nouveau ticket « Results ».'))
            url = f'{GH}/issues/new?template=essais.yml'
        QDesktopServices.openUrl(QUrl(url))
