"""The 1.25 window (pre-release): every tool of the lab in one window, as tabs that can be pulled out into their own
windows, with every simulation that runs shown in a strip at the very top.

  - It opens with three tools, in this order: the gliders, the Petri dish, the live world (Settings changes which).
  - The + button opens any other tool: the studies, the models of other researchers, the library, the situations,
    the voxel lab, watch and play, the classic launcher.
  - The Petri dish is the live world's own bench: the pipette, a copied region and a glider sent to a dish work
    between tabs as they did between windows.
  - Settings: drawing on the graphics card or the processor (the engine always computes on the processor); the cores
    each simulation's FFTs use (checked: the same numbers, bit for bit, on one core or several); the storage level
    (light, normal, full: what a run keeps, onglet_planeurs.py); the tools at start.
Settings live in config.json, under 'poste'. The engine is the sealed one. Nothing here is declared alive."""
import functools
import json
import os
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QTimer, Qt
from PySide6.QtGui import QAction
from PySide6.QtCore import QThread, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel,
                               QListWidget, QListWidgetItem, QMainWindow, QMenu, QMessageBox, QPushButton, QScrollArea,
                               QSpinBox, QTabWidget, QToolButton, QVBoxLayout, QWidget)

from PySide6.QtWidgets import QApplication
from .flow import Flow
from .. import VERSION
from ..i18n import tr
from ..langues import save_settings, settings

DEFAULT_START = ['planeurs', 'lecteur', 'lanceur', 'paillasse', 'vivant']


def default_start():
    """The tools open at start when the person has not chosen: a kit made by devkit/make_kit.py may set them
    (primordial/ajouts/_kit.json, key 'depart'); else gliders, Petri dish, live world."""
    p = Path(__file__).resolve().parent.parent / 'ajouts' / '_kit.json'
    try:
        d = json.loads(p.read_text(encoding='utf-8')).get('depart')
        return [str(k) for k in d] if d else list(DEFAULT_START)
    except (OSError, ValueError, AttributeError):
        return list(DEFAULT_START)
LEVELS = ('leger', 'normal', 'complet')


def tools():
    """key: (name, what it is). The order of the + menu."""
    return {
        'planeurs': (tr('lab.poste.t_planeurs', 'Planeurs'), tr('lab.poste.q_planeurs', 'Les planeurs, les pistes et les trouvailles ; miner l’espace du jour')),
        'paillasse': (tr('lab.poste.t_paillasse', 'Boîte de Petri'), tr('lab.poste.q_paillasse', 'La paillasse : boîtes avec ou sans murs, points de reprise, carte des chemins')),
        'vivant': (tr('lab.poste.t_vivant', 'Monde vivant'), tr('lab.poste.q_vivant', 'Rouxel Lenia+ en 3D, ses paramètres, la pipette')),
        'lecteur': (tr('lab.poste.t_lecteur', 'Lecteur'), tr('lab.poste.q_lecteur', 'Chasser un planeur en 3D, revoir chaque simulation enregistrée, aller droit à une adresse')),
        'quetes': (tr('lab.poste.t_quetes', 'Quêtes'), tr('lab.poste.q_quetes', 'Les kits un par un, en petites études : un tirage au hasard, ce que vous avez vu, de l’XP, votre journal')),
        'profil': (tr('lab.poste.t_profil', 'Profil'), tr('lab.poste.q_profil', 'Votre profil, gardé d’une version à l’autre : pseudo, niveau, succès, favoris et notes ; l’exporter, l’importer')),
        'kits': (tr('lab.poste.t_kits', 'Kits'), tr('lab.poste.q_kits', 'Tous les kits de ce téléchargement, par ce sur quoi ils se branchent, avec leurs règles')),
        'mur': (tr('lab.poste.t_mur', 'Toutes les simulations'), tr('lab.poste.q_mur', 'Tout ce qui tourne sur un seul écran : la vue 3D et l’accéléré de chacun')),
        'etudes': (tr('lab.poste.t_etudes', 'Études'), tr('lab.poste.q_etudes', 'Les études 1 à 10 : protocoles, sceaux, résultats, et ce que le kit peut refaire')),
        'robustesse': (tr('lab.poste.t_robustesse', 'Robustesse'), tr('lab.poste.q_robustesse', 'Le test du labo : référence, pas de temps divisé par deux, grille plus fine, côte à côte')),
        'nuages': (tr('lab.poste.t_nuages', 'Nuages'), tr('lab.poste.q_nuages', 'Un monde immense parti d’un nuage de matière, pour les grosses machines')),
        'films': (tr('lab.poste.t_films', 'Films'), tr('lab.poste.q_films', 'Filmer un planeur ou les meilleurs du jour, toutes les vues côte à côte : Discord, HD, 4K')),
        'modeles': (tr('lab.poste.t_modeles', 'Modèles des chercheurs'), tr('lab.poste.q_modeles', 'Lenia, Flow-Lenia, MaCE… à côté de Rouxel Lenia+')),
        'bibliotheque': (tr('lab.poste.t_bibliotheque', 'Bibliothèque'), tr('lab.poste.q_bibliotheque', 'Les espèces gardées et leurs courbes')),
        'situations': (tr('lab.poste.t_situations', 'Situations'), tr('lab.poste.q_situations', 'Des situations dessinées et lancées en série')),
        'atelier': (tr('lab.poste.t_atelier', 'Atelier des voxels'), tr('lab.poste.q_atelier', 'Créer un monde case par case, les coupes, le plan')),
        'regarder': (tr('lab.poste.t_regarder', 'Regarder et jouer'), tr('lab.poste.q_regarder', 'Les mondes de l’article, à la souris, et le jeu')),
        'lanceur': (tr('lab.poste.t_lanceur', 'Lanceur classique'), tr('lab.poste.q_lanceur', 'Le lanceur de 1.24, pour toutes les commandes')),
        **{k: (m.TOOL['nom'], m.TOOL.get('quoi', '')) for k, m in add_ons().items()},
    }


@functools.lru_cache(maxsize=1)
def add_ons():
    """Tools added to the kit (1.25): every module of primordial/ajouts/ with a TOOL dict (key, nom, quoi) and a
    make(main) returning a QWidget (optional: running(), stop_all(), tick()). Only the files in that folder of this
    kit run: put nothing there you have not read. A module that fails to load is left out and said on the console."""
    import importlib
    import pkgutil
    out = {}
    try:
        from .. import ajouts
    except ImportError:
        return out
    for info in sorted(pkgutil.iter_modules(ajouts.__path__), key=lambda i: i.name):
        if info.name.startswith('_'):
            continue
        try:
            m = importlib.import_module(f'primordial.ajouts.{info.name}')
            key = str(m.TOOL['key'])
            if callable(getattr(m, 'make', None)) and key not in out:
                out[key] = m
        except Exception as e:                               # never stops the window
            print(f'ajout {info.name} : {type(e).__name__}: {e}')
    return out


class Settings(QDialog):
    def __init__(self, main):
        super().__init__(main)
        self.setWindowTitle(tr('lab.poste.reglages', 'Réglages'))
        s = main.settings
        form = QFormLayout(self)
        self.draw = QComboBox()
        self.draw.addItem(tr('lab.poste.dessin_gpu', 'Carte graphique (OpenGL)'), 'gpu')
        self.draw.addItem(tr('lab.poste.dessin_cpu', 'Processeur'), 'cpu')
        self.draw.setCurrentIndex(1 if s.get('dessin') == 'cpu' else 0)
        form.addRow(tr('lab.poste.dessin', 'Dessin des vues 3D'), self.draw)
        self.fine = QComboBox()                                  # 1.29
        for k, name in (('auto', tr('lab.poste.fin_auto', 'Automatique : suit la carte graphique')), ('hd', 'HD'),
                        ('ultra', tr('lab.poste.fin_ultra', 'Ultra : pour une carte graphique puissante'))):
            self.fine.addItem(name, k)
        self.fine.setCurrentIndex(max(0, self.fine.findData(s.get('finesse', 'auto'))))
        form.addRow(tr('lab.poste.fin', 'Finesse des vues 3D'), self.fine)
        self.cores = QSpinBox()
        n = os.cpu_count() or 1
        self.cores.setRange(1, n)
        self.cores.setValue(int(s.get('coeurs', max(1, n - 1))))
        form.addRow(tr('lab.poste.coeurs', 'Cœurs pour le calcul (par simulation)'), self.cores)
        self.level = QComboBox()
        for k, name in zip(LEVELS, (tr('lab.poste.leger', 'Léger : les chiffres, le chemin, les graines'),
                                    tr('lab.poste.normal', 'Normal : + les vues des canaux, une image finale ; chaque 10e pas des voyageurs'),
                                    tr('lab.poste.complet', 'Complet : + chaque 10e pas de chaque essai'))):
            self.level.addItem(name, k)
        self.level.setCurrentIndex(max(0, self.level.findData(s.get('stockage', 'normal'))))
        form.addRow(tr('lab.poste.stockage', 'Ce qu’un essai garde'), self.level)
        self.start = QListWidget()
        self.start.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        chosen = s.get('depart', default_start())
        names = tools()
        for k in chosen + [k for k in names if k not in chosen]:
            it = QListWidgetItem(names[k][0])
            it.setData(Qt.ItemDataRole.UserRole, k)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if k in chosen else Qt.CheckState.Unchecked)
            self.start.addItem(it)
        form.addRow(tr('lab.poste.depart', 'Outils ouverts au départ (glisser pour l’ordre)'), self.start)
        note = QLabel(tr('lab.poste.reglages_note', 'Le moteur calcule toujours sur le processeur ; la carte graphique dessine. '
                                                    'Le dessin et les outils de départ servent aux outils ouverts ensuite. '
                                                    'Un ou plusieurs cœurs donnent les mêmes nombres, au bit près.'))
        note.setWordWrap(True)
        note.setStyleSheet('color: #8a92a8; font-size: 11px;')
        form.addRow(note)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        form.addRow(bb)

    def value(self):
        start = [self.start.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.start.count())
                 if self.start.item(i).checkState() == Qt.CheckState.Checked]
        return dict(dessin=self.draw.currentData(), finesse=self.fine.currentData(), coeurs=self.cores.value(), stockage=self.level.currentData(), depart=start)


class Chip(QToolButton):
    """One running simulation in the strip: a click shows its tool; the small button pauses it."""


def short(text, n):
    """A label cut to n characters with an ellipsis in the middle, so its start (what it is) and end (which one) stay."""
    return text if len(text) <= n else text[:n - n // 3 - 1] + '…' + text[-(n // 3):]


# The strip's colours (1.25): a chip's state at a glance. PROPOSALS for the shades; the meaning is fixed.
STATE_COLOURS = {
    'running': '#4fd1a5',       # green: running
    'paused': '#a9c9f0',        # pastel blue: paused
    'warning': '#f2a65a',       # orange: a warning (very slow, for one)
    'error': '#ef6b6b',         # red: stopped on an error
    'interesting': '#c3a6f2',   # purple: something worth a look (a world that travels)
}
VIEW_COLOUR = '#f3e3a0'         # pastel yellow: the 3D views, easy to spot
SLOW_MS = 5000                  # PROPOSAL: a step slower than this is a warning


def chip_state(paused, ms, state=None, slow_ok=False):
    """The colour key of a chip: an explicit state wins, then paused, then slow (unless slowness is its way:
    the viewer uses only free time), else running."""
    if state in STATE_COLOURS:
        return state
    if paused:
        return 'paused'
    if ms and ms > SLOW_MS and not slow_ok:
        return 'warning'
    return 'running'


STATE_TIPS = None


class ChipRow(QWidget):
    """One simulation of the strip: its chip, its 3D button, its pause button. The row is kept and only what changed is
    set again (text, colour, progress), so the strip does not flicker when it refreshes twice a second."""

    def __init__(self, window):
        super().__init__()
        self.window_ = window
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self.chip = Chip()
        self.eye = QToolButton(text='👁 3D')
        self.eye.setStyleSheet(f'QToolButton {{ background: {VIEW_COLOUR}; color: #1b1e27; border-radius: 9px; padding: 2px 8px; font-weight: 600; }}')
        self.eye.setToolTip(tr('lab.poste.voir_aide', 'Voir cette simulation'))
        self.pb = QToolButton()
        self.pb.setToolTip(tr('lab.poste.pause_aide', 'Mettre en pause ou reprendre'))
        for w in (self.chip, self.eye, self.pb):
            lay.addWidget(w)
        self.entry, self._style, self._text, self._tip = None, None, None, None
        self.chip.clicked.connect(self._chip)
        self.eye.clicked.connect(lambda: self.entry and self.window_.look_at(self.entry['key'], self.entry['view']))
        self.pb.clicked.connect(lambda: self.entry and self.entry['toggle'] and self.entry['toggle']())

    def _chip(self):
        e = self.entry
        if e:
            self.window_.chip_menu(self.chip, e['key'], e['view'], e['toggle'], e['actions'], e['paused'])

    def set(self, key, label, step, ms, paused, toggle, *rest):
        view = rest[0] if rest else None
        extra = next((x for x in rest[1:] if isinstance(x, dict)), {})
        state = chip_state(paused, ms, next((x for x in rest[1:] if isinstance(x, str)), extra.get('state')), extra.get('slow_ok', False))
        colour = STATE_COLOURS[state]
        progress = extra.get('progress')
        self.entry = dict(key=key, view=view, toggle=toggle, actions=extra.get('actions', []), paused=paused)
        full = label + (tr('lab.poste.pas_n', ' · pas {n}').format(n=step) if step is not None else '')
        if ms:
            full += f' · {ms:.0f} ms'
        if paused:
            full += tr('lab.poste.en_pause', ' · en pause')
        crowd = getattr(self.window_, 'crowd', 0)              # many running: short chips, the whole text on hover
        if crowd > 6:
            text = short(label, 30 if crowd <= 12 else 22)
            if progress is None and step is not None and crowd <= 12:
                text += f' · {step}'
        else:
            text = short(label, 60) + full[len(label):]
        r_, g_, b_ = (int(colour[i:i + 2], 16) for i in (1, 3, 5))
        fill = f'rgba({r_},{g_},{b_},0.22)'                     # Qt reads #RRGGBBAA as #AARRGGBB: rgba() it is
        if progress is not None:                               # the chip fills up as the work goes, by whole percents
            p_ = round(min(max(float(progress), 0.), 1.), 2)
            fill = (f'qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba({r_},{g_},{b_},0.55), stop:{p_:.2f} rgba({r_},{g_},{b_},0.55), '
                    f'stop:{min(p_ + .001, 1.):.3f} rgba({r_},{g_},{b_},0.12), stop:1 rgba({r_},{g_},{b_},0.12))')
            text += f' · {int(p_ * 100)} %'
            full += f' · {int(p_ * 100)} %'
        style = f'QToolButton {{ border: 2px solid {colour}; border-radius: 11px; padding: 2px 10px; background: {fill}; }}'
        if text != self._text:
            self._text = text
            self.chip.setText(text)
        tip_state = {'running': tr('lab.poste.etat_tourne', 'Tourne'), 'paused': tr('lab.poste.etat_pause', 'En pause'),
                                  'warning': tr('lab.poste.etat_attention', 'Attention : très lent'),
                                  'error': tr('lab.poste.etat_erreur', 'Arrêté sur une erreur : cliquez pour voir'),
                                  'interesting': tr('lab.poste.etat_interessant', 'Quelque chose à regarder')}[state]
        if style != self._style:                               # restyling repaints: only when the colour or fill moves
            self._style = style
            self.chip.setStyleSheet(style)
        tip = f'{full}\n{tip_state}'
        if tip != self._tip:
            self._tip = tip
            self.chip.setToolTip(tip)
        self.chip.setProperty('full', full)
        self.chip.setProperty('progress', progress)
        self.chip.setProperty('state', state)
        if self.eye.isVisibleTo(self) != (view is not None):
            self.eye.setVisible(view is not None)
        pb = '▶' if paused else '❚❚'
        if self.pb.text() != pb:
            self.pb.setText(pb)
        if self.pb.isVisibleTo(self) != (toggle is not None):
            self.pb.setVisible(toggle is not None)


class Poste(QMainWindow):
    def __init__(self, force_cpu=False):
        super().__init__()
        self.setWindowTitle(tr('lab.poste.titre', 'Atelier primordial {v}').format(v=VERSION))
        self.settings = dict(settings().get('poste') or {})
        if force_cpu:
            self.settings['dessin'] = 'cpu'
        self._apply_drawing()
        self.widgets, self.windows, self._live, self._bench = {}, {}, None, None
        self.docked = []                                      # 1.25.11: what older tools used to open as windows
        from . import onglets
        onglets.HOST = self
        self._patch_threads()

        central = QWidget()
        lay = QVBoxLayout(central)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        # the running strip
        self.strip = QWidget()
        self.strip.setObjectName('strip')
        self.strip.setStyleSheet('#strip { background: rgba(79,209,192,0.10); border-bottom: 1px solid rgba(128,128,128,0.35); }')
        sl = QHBoxLayout(self.strip)
        sl.setContentsMargins(10, 6, 10, 6)
        self.strip_label = QLabel()
        self.strip_label.setStyleSheet('font-weight: 600;')
        sl.addWidget(self.strip_label, 0, Qt.AlignmentFlag.AlignTop)
        self.chip_box = QWidget()                              # the chips wrap over as many lines as they need;
        self.chips = Flow(self.chip_box)                       # past three lines the strip scrolls (1.25.3)
        self.chip_scroll = QScrollArea()
        self.chip_scroll.setWidget(self.chip_box)
        self.chip_scroll.setWidgetResizable(True)
        self.chip_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.chip_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.chip_scroll.setStyleSheet('QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }')
        self.chip_scroll.setFixedHeight(28)
        sl.addWidget(self.chip_scroll, 1)
        self.crowd = 0
        lay.addWidget(self.strip)
        # the tabs
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.setDocumentMode(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        corner = QWidget()
        cl = QHBoxLayout(corner)
        cl.setContentsMargins(4, 0, 4, 0)
        plus = QToolButton(text='+')
        plus.setToolTip(tr('lab.poste.plus_aide2', 'Ajouter un outil ou un kit au bureau, sur tout le bureau ou à côté'))
        plus.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.menu = QMenu(plus)
        plus.setMenu(self.menu)
        self.menu.aboutToShow.connect(self.fill_menu)
        cl.addWidget(plus)
        out = QToolButton(text='⧉')
        out.setToolTip(tr('lab.poste.sortir_aide', 'Sortir cet onglet dans sa propre fenêtre'))
        out.clicked.connect(lambda: self.pull_out(self.tabs.currentIndex()))
        cl.addWidget(out)
        star = QToolButton(text='★')
        star.setToolTip(tr('lab.poste.garder_aide', 'Garder cette disposition : les outils ouverts, leur ordre et ceux mis à côté reviendront au prochain démarrage'))
        star.clicked.connect(self.keep_layout)
        cl.addWidget(star)
        gear = QPushButton(tr('lab.poste.reglages', 'Réglages'))
        gear.clicked.connect(self.edit_settings)
        cl.addWidget(gear)
        beside = QToolButton(text='⫼')
        beside.setToolTip(tr('lab.poste.cote_aide', 'Mettre cet onglet à côté (ou le remettre)'))
        beside.clicked.connect(lambda: self.move_beside(self.tabs.currentWidget()))
        cl.insertWidget(2, beside)
        self.tabs.setCornerWidget(corner, Qt.Corner.TopRightCorner)
        # the second pane (1.25): a tab beside another, so open space sits next to the list that opened it
        self.side_tabs = QTabWidget()
        self.side_tabs.setTabsClosable(True)
        self.side_tabs.setMovable(True)
        self.side_tabs.setDocumentMode(True)
        self.side_tabs.tabCloseRequested.connect(lambda i: self.close_tab(i, self.side_tabs))
        back = QToolButton(text='⫼')
        back.setToolTip(tr('lab.poste.cote_aide', 'Mettre cet onglet à côté (ou le remettre)'))
        back.clicked.connect(lambda: self.move_beside(self.side_tabs.currentWidget()))
        self.side_tabs.setCornerWidget(back, Qt.Corner.TopRightCorner)
        self.side_tabs.hide()
        from PySide6.QtWidgets import QSplitter
        self.panes = QSplitter(Qt.Orientation.Horizontal)
        self.panes.addWidget(self.tabs)
        self.panes.addWidget(self.side_tabs)
        lay.addWidget(self.panes, 1)
        self.setCentralWidget(central)

        for k in self.settings.get('depart', default_start()):
            if k in tools():
                self.open_tool(k)
        for k in self.settings.get('a_cote', []):                 # the layout kept with ★ (1.25.7)
            if k in self.widgets and self.pane_of(self.widgets[k]) is self.tabs and self.tabs.count() > 1:
                self.move_beside(self.widgets[k])
        if self.tabs.count():
            self.tabs.setCurrentIndex(0)
        QApplication.instance().installEventFilter(self)          # the keys 1 to 9 show the tabs
        self.timer = QTimer(self, interval=500)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        self.refresh()

    # ---------- settings
    def keep_layout(self):
        """★: the tools open now, in their order, and the ones beside, become the start of the next sessions."""
        main = [getattr(self.tabs.widget(i), '_poste_key', None) for i in range(self.tabs.count())]
        side = [getattr(self.side_tabs.widget(i), '_poste_key', None) for i in range(self.side_tabs.count())]
        self.settings['depart'] = [k for k in main + side if k]
        self.settings['a_cote'] = [k for k in side if k]
        save_settings(poste=self.settings)
        self.statusBar().showMessage(tr('lab.poste.garde', 'Disposition gardée : {n} outils au démarrage, dont {c} à côté.').format(
            n=len(self.settings['depart']), c=len(self.settings['a_cote'])), 6000)

    def eventFilter(self, obj, e):
        """The keys 1 to 9 show the first to ninth tab (1.25.7). Ctrl+1 to Ctrl+9 always do. The plain keys are left
        alone while something is typed into, and inside the live world, where 1 to 9 choose its worlds."""
        from PySide6.QtCore import QEvent
        if e.type() == QEvent.Type.KeyPress and self.isActiveWindow():
            mods = e.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
            ctrl = mods == Qt.KeyboardModifier.ControlModifier
            k = e.key() - Qt.Key.Key_1
            if 0 <= k <= 8 and (ctrl or not mods):
                from PySide6.QtWidgets import QAbstractSpinBox, QLineEdit, QPlainTextEdit, QTextEdit
                f = QApplication.focusWidget()
                typing = isinstance(f, (QAbstractSpinBox, QLineEdit, QPlainTextEdit, QTextEdit)) or (isinstance(f, QComboBox) and f.isEditable())
                live = self._live
                in_live = live is not None and f is not None and (f is live or live.isAncestorOf(f))
                if (ctrl or not (typing or in_live)) and k < self.tabs.count():
                    self.tabs.setCurrentIndex(k)
                    return True
        return super().eventFilter(obj, e)

    def number_tabs(self):
        """Each tab of the main pane says its key: « 1 · Gliders » (the key 1, or Ctrl+1 from anywhere)."""
        import re
        for i in range(self.tabs.count()):
            bare = re.sub(r'^\d · ', '', self.tabs.tabText(i))
            want = f'{i + 1} · {bare}' if i < 9 else bare
            if self.tabs.tabText(i) != want:
                self.tabs.setTabText(i, want)
        for i in range(self.side_tabs.count()):
            bare = re.sub(r'^\d · ', '', self.side_tabs.tabText(i))
            if self.side_tabs.tabText(i) != bare:
                self.side_tabs.setTabText(i, bare)

    def setting(self, key, default=None):
        return self.settings.get(key, default)

    def set_setting(self, key, value):
        self.settings[key] = value
        save_settings(poste=self.settings)

    def edit_settings(self):
        d = Settings(self)
        if d.exec():
            self.settings.update(d.value())
            save_settings(poste=self.settings)
            self._apply_storage()
            self._apply_drawing()

    def _apply_drawing(self):
        from . import eclat
        eclat.want(self.settings.get('dessin') != 'cpu')
        eclat.quality = self.settings.get('finesse') if self.settings.get('finesse') in eclat.QUALITIES else 'auto'

    def workers(self):
        return max(1, int(self.settings.get('coeurs', max(1, (os.cpu_count() or 1) - 1))))

    def with_workers(self, thread):
        """Run a thread's simulation with the chosen number of FFT threads (same numbers on any count)."""
        run, main = thread.run, self

        def wrapped():
            try:
                from scipy import fft
            except ImportError:
                return run()
            with fft.set_workers(main.workers()):
                return run()
        thread.run = wrapped

    def _patch_threads(self):
        """The Petri dishes and the live world step in their own threads: give them the chosen cores."""
        main = self

        def patch(cls):
            if getattr(cls, '_poste', False):
                return
            orig = cls.run

            def run(self):
                try:
                    from scipy import fft
                except ImportError:
                    return orig(self)
                with fft.set_workers(main.workers()):
                    return orig(self)
            cls.run, cls._poste = run, True
        from .paillasse import Runner
        from .vivant import Stepper
        patch(Runner)
        patch(Stepper)

    def _apply_storage(self):
        b = self._bench
        if b is not None and hasattr(b, 'record'):
            b.record.setChecked(self.settings.get('stockage', 'normal') != 'leger')

    def data_folder(self):
        from .vivant import default_folder
        return default_folder().parent

    # ---------- tools
    def force_cpu(self):
        return self.settings.get('dessin') == 'cpu'

    def live(self):
        if self._live is None:
            from .vivant import Live
            self._live = Live(force_cpu=self.force_cpu())
            self._live.show_bench = self._show_bench_tab              # the live world's bench is the Petri tab
            self._live.bench = self.bench()
            self._live.bench.set_live(self._live)                       # 1.25.12: a bench opened first reaches it too
            self._live.show_parameters = lambda: self.show_tool('vivant')
        return self._live

    def bench(self):
        if self._bench is None:
            from .paillasse import Paillasse
            root = self.data_folder()
            self._bench = Paillasse(root / 'boites', root / 'banque', live=self._live, worlds=root / 'mondes')
            self._apply_storage()
            if self._live is not None:
                self._live.bench = self._bench
        return self._bench

    def _show_bench_tab(self, show=True):
        b = self.bench()
        if show:
            self.show_tool('paillasse')
        return b

    def make(self, key):
        if key == 'mur':
            from .mur import Wall
            return Wall(self)
        if key == 'kits':
            from .prises import Hub
            return Hub(self)
        if key == 'quetes':
            from .quetes import Board
            return Board(self)
        if key == 'profil':
            from .profil import Profile
            return Profile(self)
        if key == 'planeurs':
            from .onglet_planeurs import Gliders
            return Gliders(self)
        if key == 'lecteur':
            from .onglet_lecteur import Theatre
            return Theatre(self)
        if key == 'paillasse':
            return self.bench()
        if key == 'vivant':
            from PySide6.QtWidgets import QSplitter
            live = self.live()
            if self._bench is not None:
                self._bench.live = live
            split = QSplitter(Qt.Orientation.Horizontal)
            split.addWidget(live)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            live.params.setWindowFlags(Qt.WindowType.Widget)
            scroll.setWidget(live.params)
            split.addWidget(scroll)
            split.setSizes([1000, 380])
            split._inner = live
            return split
        if key == 'robustesse':
            from .onglet_robustesse import Robustness
            return Robustness(self)
        if key == 'nuages':
            from .onglet_nuages import Clouds
            return Clouds(self)
        if key == 'films':
            from .onglet_films import Films
            return Films(self)
        if key in add_ons():
            return add_ons()[key].make(self)
        if key == 'etudes':
            from .onglet_etudes import Studies
            return Studies(self)
        if key == 'modeles':
            from .modeles import Models
            return Models()
        if key == 'bibliotheque':
            from .bibliotheque import Bibliotheque
            from .vivant import default_folder
            return Bibliotheque(default_folder())
        if key == 'situations':
            from .situations import Situations
            return Situations()
        if key == 'atelier':
            from .window import Window
            w = Window(force_cpu=self.force_cpu())
            w.setWindowFlags(Qt.WindowType.Widget)
            return w
        if key == 'regarder':
            from ..regarder import Window
            return Window()
        if key == 'lanceur':
            from ..accueil import Launcher
            w = Launcher()
            w.setWindowFlags(Qt.WindowType.Widget)
            return w
        raise KeyError(key)

    def open_tool(self, key, place=None):
        """Open a tool or a kit on the desk; `place` ('bureau', 'moitie', 'petit') says where, and moves it there when
        it is open already (1.25.11). Without it, a tool opens on the whole desk, or is shown where it is."""
        if key in self.widgets:
            if place is not None and key not in self.windows:
                self.put_on_desk(self.widgets[key], tools()[key][0], place)
            return self.show_tool(key)
        w = self.make(key)
        w.setWindowFlags(Qt.WindowType.Widget)
        w._poste_key = key
        self.widgets[key] = w
        self.put_on_desk(w, tools()[key][0], place)
        self.show_tool(key)
        return w

    def show_tool(self, key):
        if key not in self.widgets:
            return self.open_tool(key)
        w = self.widgets[key]
        if key in self.windows:
            self.windows[key].raise_()
            self.windows[key].activateWindow()
        else:
            pane = self.pane_of(w) or self.tabs
            pane.setCurrentWidget(w)
        return w

    def pane_of(self, w):
        for pane in (self.tabs, self.side_tabs):
            if pane.indexOf(w) >= 0:
                return pane
        return None

    def move_beside(self, w):
        """A tab goes to the other pane; the second pane shows only when it holds a tab."""
        pane = self.pane_of(w) if w is not None else None
        if pane is None:
            return
        other = self.side_tabs if pane is self.tabs else self.tabs
        i = pane.indexOf(w)
        title = pane.tabText(i)
        pane.removeTab(i)
        other.addTab(w, title)
        other.setCurrentWidget(w)
        self.side_tabs.setVisible(self.side_tabs.count() > 0)
        if self.side_tabs.count() and pane is self.tabs:
            total = max(self.panes.width(), 800)
            self.panes.setSizes([total // 2, total - total // 2])

    def show_beside(self, key, of=None):
        """Show a tool next to another (of: the tool that asked): open space beside the list of gliders, the list
        staying where it is."""
        asker = self.widgets.get(of) if of else None
        if key not in self.widgets:
            self.open_tool(key)
        w = self.widgets[key]
        if key in self.windows:
            return self.show_tool(key)
        if asker is not None and self.pane_of(w) is self.pane_of(asker):
            self.move_beside(w)
        pane = self.pane_of(w)
        if pane is not None:
            pane.setCurrentWidget(w)
        if asker is not None and self.pane_of(asker) is not None:
            self.pane_of(asker).setCurrentWidget(asker)
        return w

    def place(self):
        p = self.settings.get('place', 'bureau')
        return p if p in ('bureau', 'moitie', 'petit') else 'bureau'

    def set_place(self, p):
        self.settings['place'] = p
        try:
            save_settings(poste=self.settings)
        except Exception:
            pass

    def fill_menu(self):
        """The + of the desk (1.25.11): where what is added lands (the whole desk, beside at half, beside small: kept
        for next time), then the tools, then the kits by what they plug into. A tool already open is moved there."""
        from PySide6.QtGui import QActionGroup
        self.menu.clear()
        self.menu.addSection(tr('lab.poste.ou', 'Où le poser sur le bureau'))
        group = QActionGroup(self.menu)
        for p, label in (('bureau', tr('lab.poste.place_bureau', 'Sur tout le bureau')), ('moitie', tr('lab.poste.place_moitie', 'À côté, la moitié')),
                         ('petit', tr('lab.poste.place_petit', 'À côté, en petit'))):
            a = QAction(label, self.menu, checkable=True)
            a.setChecked(self.place() == p)
            a.triggered.connect(lambda _=False, p=p: self.set_place(p))
            group.addAction(a)
            self.menu.addAction(a)
        try:
            from .prises import SOCKETS, socket_of
        except Exception:
            SOCKETS, socket_of = [], None
        kits = add_ons()
        self.menu.addSection(tr('lab.poste.outils', 'Les outils'))

        def item(menu, k, name, what):
            a = QAction(name + ('  ✓' if k in self.widgets else ''), menu)
            a.setToolTip(what)
            a.setStatusTip(what)
            a.triggered.connect(lambda _=False, k=k: self.open_tool(k, self.place()))
            menu.addAction(a)
        for k, (name, what) in tools().items():
            if k not in kits:
                item(self.menu, k, name, what)
        if kits:
            self.menu.addSection(tr('lab.poste.les_kits', 'Les kits'))
            for socket, title in SOCKETS:
                mine = [(k, m) for k, m in kits.items() if socket_of(m) == socket]
                if mine:
                    sub = self.menu.addMenu(title)
                    sub.setToolTipsVisible(True)
                    for k, m in mine:
                        item(sub, k, m.TOOL['nom'], m.TOOL.get('quoi', ''))
        self.menu.setToolTipsVisible(True)

    # ---------- the desk: what older tools opened as windows comes here (onglets.show)
    def put_on_desk(self, w, title, place=None):
        """Put a widget in a pane: the whole desk, or beside at half or a third. Returns the pane."""
        place = place or 'bureau'
        pane = self.side_tabs if place in ('moitie', 'petit') else self.tabs
        now = self.pane_of(w)
        if now is not None and now is not pane:
            i = now.indexOf(w)
            title = now.tabText(i)
            now.removeTab(i)
        if pane.indexOf(w) < 0:
            pane.addTab(w, title)
        pane.setCurrentWidget(w)
        self.side_tabs.setVisible(self.side_tabs.count() > 0)
        if pane is self.side_tabs:
            total = max(self.panes.width(), 600)
            share = .5 if place == 'moitie' else .32
            self.panes.setSizes([int(total * (1 - share)), int(total * share)])
        return pane

    def dock(self, w, title, place=None):
        """A window of an older tool, as a tab of the desk. Its own close (a button of it, the tab's ×) takes it off
        the desk again; a 3D view is only hidden, as before."""
        if self.pane_of(w) is None:
            w.setWindowFlags(Qt.WindowType.Widget)
            if not hasattr(w, '_dock_filter'):
                w._dock_filter = _Undock(self, w)
                w.installEventFilter(w._dock_filter)
                if isinstance(w, QDialog):
                    w.finished.connect(lambda *_, w=w: QTimer.singleShot(0, lambda: self.undock(w)))
                w.windowTitleChanged.connect(lambda t, w=w: self._retitle(w, t))
        if w not in self.docked:
            self.docked.append(w)
        self.put_on_desk(w, title, place or getattr(w, '_dock_place', None))
        w.show()
        return w

    def _retitle(self, w, title):
        pane = self.pane_of(w)
        if pane is not None and title:
            pane.setTabText(pane.indexOf(w), title)

    def undock(self, w):
        pane = self.pane_of(w)
        if pane is not None:
            pane.removeTab(pane.indexOf(w))
        if w in self.docked:
            self.docked.remove(w)
        self.side_tabs.setVisible(self.side_tabs.count() > 0)

    def close_tab(self, i, pane=None):
        pane = pane or self.tabs
        w = pane.widget(i)
        if w in self.docked:                                  # a window of an older tool: its own close decides
            w.close()
            self.undock(w)
            return
        key = getattr(w, '_poste_key', None)
        if self._busy(key):                                   # anything still running in it: ask first
            if QMessageBox.question(self, tr('lab.poste.fermer', 'Fermer'),
                                    tr('lab.poste.fermer_onglet', 'Des simulations tournent dans cet outil. Les arrêter et fermer l’onglet ?')) \
                    != QMessageBox.StandardButton.Yes:
                return
        pane.removeTab(i)
        self._stop(key, w)
        self.widgets.pop(key, None)
        self.side_tabs.setVisible(self.side_tabs.count() > 0)

    def pull_out(self, i):
        """The tab becomes its own window; closing that window puts it back."""
        if i < 0:
            return
        w = self.tabs.widget(i)
        key = getattr(w, '_poste_key', None)
        title = self.tabs.tabText(i)
        self.tabs.removeTab(i)
        holder = Holder(self, key, w, title)
        self.windows[key] = holder
        holder.resize(1100, 800)
        holder.show()

    def put_back(self, key, w, title):
        self.windows.pop(key, None)
        w.setParent(None)
        w.setWindowFlags(Qt.WindowType.Widget)
        self.tabs.addTab(w, title)
        self.tabs.setCurrentWidget(w)

    # ---------- the running strip
    def kit_actions(self, world):
        """The world socket (1.25.9): for a world that runs, a line of its chip's menu for each kit that plugs into
        a world; the kit opens with that world chosen."""
        from .prises import kits_for, plug
        return [(tr('lab.poste.menu_kit', 'Kit : {n}').format(n=name), lambda key=key, world=world: plug(self, key, ('monde', world))) for key, name in kits_for('monde')]

    def running(self):
        """[(tool key, label, step, ms, paused, toggle[, view[, state]])] for every simulation that runs, in any tool;
        view, when given, shows that very simulation (the eye of its chip); state: 'error', 'warning' or 'interesting'
        when there is more to say than running or paused (STATE_COLOURS). A dish stopped on an error stays here, red."""
        out = []
        b = self._bench
        if b is not None:
            for p in list(getattr(b, 'panels', [])):
                r = getattr(p, 'runner', None)
                if r is not None and r.isRunning():
                    out.append(('paillasse', tr('lab.poste.chip_boite', 'Petri : {n}').format(n=p.name()), r.tick, r.ms, r.paused,
                                lambda p=p: p.pause.setChecked(not p.pause.isChecked()), lambda p=p, b=b: self.see_dish(b, p),
                                dict(grab=lambda r=r: self.picture_of(r), actions=[(tr('lab.poste.menu_reprise', 'Point de reprise (garder son état)'), lambda p=p, b=b: b.checkpoint(p)),
                                              (tr('lab.poste.menu_dossier', 'Ses données (le dossier)'), lambda r=r: self.folder_of(r.folder)),
                                              (tr('lab.poste.menu_export', 'Exporter ses données (un zip)'), lambda r=r, p=p: self.export(r.folder, p.name())),
                                              (tr('lab.poste.menu_video_boite2', 'Une vidéo… (tour en 3D ou ce qu’elle a enregistré)'), lambda r=r, p=p: self.dish_video(r.folder, p.name(), panel=p)),
                                              (tr('lab.poste.menu_atelier', 'Enregistrer en .atelier (à revoir, à envoyer)'), lambda r=r, p=p: self.record_run(r, p.name(), dish=True)),
                                              *self.kit_actions(id(p)),
                                              (tr('lab.poste.menu_retirer', 'Arrêter et retirer'), lambda p=p, b=b: b.remove(p))])))
                elif r is not None and r.error:
                    out.append(('paillasse', tr('lab.poste.chip_erreur', '{n} : arrêtée sur une erreur').format(n=p.name()), r.tick, None, False,
                                None, lambda p=p, b=b: b.choose(p) if hasattr(b, 'choose') else None,
                                dict(state='error', actions=[(tr('lab.poste.menu_dossier', 'Ses données (le dossier)'), lambda r=r: self.folder_of(r.folder)),
                                                             (tr('lab.poste.menu_export', 'Exporter ses données (un zip)'), lambda r=r, p=p: self.export(r.folder, p.name())),
                                                             (tr('lab.poste.menu_retirer', 'Arrêter et retirer'), lambda p=p, b=b: b.remove(p))])))
        live = self._live
        st = getattr(live, 'stepper', None) if live is not None else None
        if st is not None and st.isRunning():
            out.append(('vivant', tr('lab.poste.chip_vivant', 'Monde vivant : {n}').format(n=st.name), getattr(st, 'serial', None), st.ms, st.paused,
                        lambda st=st: setattr(st, 'paused', not st.paused), self.see_live,   # 1.25.5: its own 3D window
                        dict(grab=lambda st=st: self.picture_of(st), actions=[(tr('lab.poste.menu_5min', 'Garder les 5 dernières minutes'), lambda live=live: live.save_states('5min')),
                                      (tr('lab.poste.menu_tout', 'Tout sauvegarder'), lambda live=live: live.save_states('tout')),
                                      (tr('lab.poste.menu_dossier', 'Ses données (le dossier)'), lambda live=live: self.folder_of(live.base_folder)),
                                      (tr('lab.poste.menu_export', 'Exporter ses données (un zip)'), lambda live=live, st=st: self.export(live.base_folder, st.name)),
                                      (tr('lab.poste.menu_atelier', 'Enregistrer en .atelier (à revoir, à envoyer)'), lambda st=st: self.record_run(st, st.name)),
                                      *self.kit_actions('vivant')])))
        for key, w in list(self.widgets.items()):           # 1.25.11: every tool, not five of them
            if key in ('paillasse', 'vivant'):
                continue
            inner = getattr(w, '_inner', w)
            if hasattr(inner, 'running'):
                try:
                    out += [(key, *x) for x in inner.running()]
                except Exception:
                    pass
            else:
                out += [(key, *x) for x in threads_of(inner, tools().get(key, (key,))[0])]
        for w in list(self.docked):                           # and what older tools opened on the desk
            out += [(None, *x) for x in (w.running() if hasattr(w, 'running') else threads_of(w, w.windowTitle()))]
        return out + self._jobs_running()

    def chip_menu(self, chip, key, view=None, toggle=None, actions=(), paused=False):
        """A click on a chip: what can be done with that simulation, where it is."""
        m = QMenu(self)                                  # the window's, not the chip's: the strip rebuilds its chips twice a second
        if key in tools():                                 # a background job has no tool of its own
            m.addAction(tr('lab.poste.menu_montrer', 'Montrer l’outil'), lambda: self.show_tool(key))
        if view is not None:
            m.addAction('👁 ' + tr('lab.poste.menu_3d', 'Vue 3D'), lambda: self.look_at(key, view))
        if toggle is not None:
            m.addAction(tr('lab.poste.menu_reprendre', 'Reprendre') if paused else tr('lab.poste.menu_pause', 'Pause'), toggle)
        if actions:
            m.addSeparator()
            for label, fn in actions:
                m.addAction(label, fn)
        m.popup(chip.mapToGlobal(chip.rect().bottomLeft()))
        self._menu = m
        return m

    def chip_widgets(self):
        """The strip's visible buttons (chips and 3D buttons), for tests and for looking."""
        out = []
        for r in getattr(self, '_rows', []):
            if r.isVisibleTo(self):
                out += [r.chip] + ([r.eye] if r.eye.isVisibleTo(self) else [])
        return out

    def film(self, sources):
        """Make a film of these sources (films.source_* dicts) with the Films tab's settings, without leaving where
        one is; it joins the strip, and waits its turn behind a film already being made."""
        here = self.tabs.currentWidget()
        if 'films' not in self.widgets:
            self.open_tool('films')
        w = self.widgets['films']
        if here is not None and self.pane_of(here) is not None:
            self.pane_of(here).setCurrentWidget(here)
        w.queue_film(sources)
        return w

    def robustness(self, source, of=None):
        """Test a glider's robustness (the three settings side by side), beside the tool that asked."""
        w = self.show_beside('robustesse', of=of) if of else self.show_tool('robustesse')
        w.test(source)
        return w

    # ---------- background jobs: exports and dish videos (travaux.py)
    def export(self, folder, name):
        """Pack a run's folder into one zip in <data folder>/exports/, in the background, shown in the strip."""
        from .travaux import Export
        if not folder or not Path(folder).exists():
            return None
        return self._job(Export(folder, self.data_folder() / 'exports', name))

    def dish_video(self, folder, name, panel=None, options=None):
        """A video of a dish, in <data folder>/films/, in the background: its options asked first (what, size, colours,
        length, title, the name on it); a 3D tour of it now, or the pictures it recorded."""
        from .travaux import DishTour, DishVideo, ask_options
        o = options or ask_options(self, name, self.setting('pseudo', '') if hasattr(self, 'setting') else '',
                                   can_record=bool(folder))
        if not o:
            return None
        if o['kind'] == 'tour' and panel is not None:
            return self._job(DishTour(panel, self.data_folder() / 'films', o['title'], o['size'], o['colour'], o['seconds'], o['by']))
        if not folder:
            return None
        return self._job(DishVideo(Path(folder) / 'images', self.data_folder() / 'films', o['title'], size=o['size'], by=o['by']))

    def record_run(self, runner, name, dish=False):
        """Record a world or a dish that runs, from now, as a .atelier file of <data folder>/runs/mondes/ (1.29.1). The same
        one is not recorded twice at once."""
        from .travaux import Recording
        for j in getattr(self, 'jobs', []):
            if isinstance(j, Recording) and j.runner is runner and j.isRunning():
                return j
        return self._job(Recording(runner, self.data_folder() / 'runs' / 'mondes', name, dish=dish, by=self.setting('pseudo', '') or None))

    def what_runs(self):
        """[(name, runner, is it a dish)]: what can be recorded as a .atelier now (the Player tab's button)."""
        out = []
        st = getattr(self._live, 'stepper', None) if self._live is not None else None
        if st is not None and st.isRunning():
            out.append((st.name, st, False))
        for p in list(getattr(self._bench, 'panels', [])) if self._bench is not None else []:
            r = getattr(p, 'runner', None)
            if r is not None and r.isRunning():
                out.append((p.name(), r, True))
        return out

    def play_run(self, path):
        """A run file, played in the Player tab."""
        w = self.show_tool('lecteur')
        w = getattr(w, '_inner', w)
        w.reload()
        w.open(path)
        return w

    def _job(self, job):
        self.jobs = getattr(self, 'jobs', [])
        self.jobs.append(job)
        job.start(QThread.Priority.LowPriority)              # below the simulations and their saves
        return job

    def _jobs_running(self):
        out = []
        for j in list(getattr(self, 'jobs', [])):
            if j.isRunning():
                out.append(('jobs', j.label(), None, None, j.paused, lambda j=j: setattr(j, 'paused', not j.paused), None,
                            dict(progress=j.progress(), actions=([(tr('lab.travaux.terminer', 'Terminer et garder'), lambda j=j: setattr(j, 'finish', True))] if hasattr(j, 'finish') else [])
                                 + [(tr('lab.travaux.annuler', 'Annuler'), lambda j=j: setattr(j, 'stop', True))])))
            elif j.error:
                out.append(('jobs', j.label() + ' · ' + j.error[:60], None, None, False, None, None,
                            dict(state='error', actions=[(tr('lab.poste.menu_vu', 'Vu : retirer de la barre'), lambda j=j: self.jobs.remove(j))])))
            elif j.result:
                p = Path(j.result)
                out.append(('jobs', tr('lab.travaux.pret', '{l} : prêt').format(l=j.label()), None, None, False, None, None,
                            dict(state='interesting', actions=[
                                (tr('lab.travaux.ouvrir', 'Ouvrir'), lambda p=p, j=j: (self.play_run(p) if p.suffix == '.atelier' else QDesktopServices.openUrl(QUrl.fromLocalFile(str(p))), self.jobs.remove(j))),
                                (tr('lab.travaux.ouvrir_dossier', 'Ouvrir le dossier'), lambda p=p: self.folder_of(p.parent)),
                                (tr('lab.poste.menu_vu', 'Vu : retirer de la barre'), lambda j=j: self.jobs.remove(j))])))
            else:
                self.jobs.remove(j)                               # cancelled
        return out

    def folder_of(self, path):
        from pathlib import Path as P
        if path:
            P(path).mkdir(parents=True, exist_ok=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def picture_of(self, runner, show='especes'):
        """A job that gives a running dish's or live world's 3D picture (for the wall of everything, mur.py)."""
        from .regard import ask_picture
        return ask_picture(runner.ask, show, getattr(runner, 'focus', None)) if runner.isRunning() else None

    def see_dish(self, bench, panel):
        """The 3D button of a dish: the dish chosen on the bench, and its 3D view opened in front (1.25.3: one button,
        and it shows the 3D; before, the strip's button only chose the dish and a second menu line opened the view)."""
        if hasattr(bench, 'choose'):
            bench.choose(panel)
        return bench.view3d(panel)

    def window3d(self, key, title, grab, views=None):
        """A 3D window for what runs (regard.Window3D): one per key, brought back to the front when asked again."""
        from .regard import VIEWS, Window3D
        if not hasattr(self, 'views3d'):
            self.views3d = {}
        w = self.views3d.get(key)
        if w is None or w.closed:
            w = self.views3d[key] = Window3D(self, title, grab, views=views or VIEWS)
        return w.bring()

    def see_live(self):
        """The live world in 3D, in its own window (the stepper is read at each picture: a world started again is followed)."""
        from .. import univers3d as U
        from .regard import ask_picture
        live = self._live

        def grab():
            st = getattr(live, 'stepper', None)
            if st is None or not st.isRunning():
                return None
            return ask_picture(st.ask, w.look.view(), getattr(st, 'focus', None))
        st = getattr(live, 'stepper', None)
        w = self.window3d('vivant', getattr(st, 'name', tr('lab.poste.vivant', 'Monde vivant')), grab, views=U.SHOWS)
        return w

    def look_at(self, key, view=None):
        """The eye of a chip: bring its tool forward, then show the simulation itself in 3D when the tool can (its window
        then comes in front of the tool)."""
        if key in tools():
            self.show_tool(key)
        if view is not None:
            return view()

    def refresh(self):
        menu = getattr(self, '_menu', None)
        if menu is not None and menu.isVisible():                # a chip's menu is open: the strip waits
            return
        self.number_tabs()
        runs = self.running()
        self.crowd = len(runs)
        text = (tr('lab.poste.en_cours', 'En cours ({n})').format(n=len(runs)) if runs
                else tr('lab.poste.rien', 'Rien ne tourne pour l’instant'))
        if not runs and self.strip_label.text() != text:
            self.strip_label.setText(text)
        rows = getattr(self, '_rows', None)
        if rows is None:
            rows = self._rows = []
        while len(rows) < min(len(runs), 200):                    # the strip keeps its buttons: no flicker (1.25)
            r = ChipRow(self)
            rows.append(r)
            self.chips.addWidget(r)
        moved = False
        for i, row in enumerate(rows):
            if i < len(runs):
                before = row.sizeHint()
                row.set(*runs[i])
                if not row.isVisibleTo(self.chip_box):
                    row.setVisible(True)
                    moved = True
                moved = moved or row.sizeHint() != before
            elif row.isVisibleTo(self.chip_box):
                row.hide()
                moved = True
        if runs:                                                  # what needs a look is counted beside the total
            states = [r.chip.property('state') for r in rows[:len(runs)]]
            for st, word in (('error', tr('lab.poste.n_erreur', '{n} en erreur')), ('interesting', tr('lab.poste.n_a_voir', '{n} à regarder')),
                             ('warning', tr('lab.poste.n_lent', '{n} très lent')), ('paused', tr('lab.poste.n_pause', '{n} en pause'))):
                if states.count(st):
                    text += '\n' + word.format(n=states.count(st))
            if self.strip_label.text() != text:
                self.strip_label.setText(text)
        width = self.chip_scroll.viewport().width()
        if moved or width != getattr(self, '_strip_width', None):   # lines are counted again only when something moved
            self._strip_width = width
            self.chips.invalidate()
            need = self.chips.heightForWidth(max(width, 100)) if runs else 0
            line = rows[0].sizeHint().height() if rows else 26
            tall = max(min(need, 3 * line + 2 * self.chips.gap), line)
            self.chip_box.setMinimumHeight(need)
            if self.chip_scroll.height() != tall:
                self.chip_scroll.setFixedHeight(tall)
        for key in ('planeurs', 'lecteur', 'films', 'nuages', *add_ons()):
            w = self.widgets.get(key)
            if w is not None and hasattr(w, 'tick'):
                w.tick()

    def _busy(self, key):
        return any(r[0] == key and (r[7] if len(r) > 7 and isinstance(r[7], dict) else {}).get('state') not in ('interesting', 'error')
                   for r in self.running())

    def _stop(self, key, w):
        inner = getattr(w, '_inner', w)
        if key == 'vivant':                                  # the 1.24 live world closes its own bench when it closes:
            inner.bench = None                               # here the bench is the window's, and its dishes go on
        if hasattr(inner, 'stop_all'):
            inner.stop_all()
        else:
            inner.close()
        if key == 'vivant':
            self._live = None
        if key == 'paillasse':
            self._bench = None
            if self._live is not None:
                self._live.bench = None

    def keep_recordings(self, most=60):
        """Quitting keeps what a .atelier recording has so far (1.29.1): each is finished and written before anything stops."""
        from .travaux import Recording
        going = [j for j in getattr(self, 'jobs', []) if isinstance(j, Recording) and j.isRunning()]
        for j in going:
            j.finish = True
        for j in going:
            j.wait(int(most * 1000))

    def closeEvent(self, e):
        if self.running():
            if QMessageBox.question(self, tr('lab.poste.fermer', 'Fermer'),
                                    tr('lab.poste.fermer_tout', 'Des simulations tournent. Les arrêter et fermer l’Atelier ? Chaque boîte écrit son résumé avant.')) \
                    != QMessageBox.StandardButton.Yes:
                e.ignore()
                return
        self.timer.stop()
        self.keep_recordings()
        QApplication.instance().removeEventFilter(self)
        for w3 in list(getattr(self, 'views3d', {}).values()):        # the 3D windows first: their drawing threads stop
            w3.end()
        for d in list(self.docked):                                   # what older tools opened on the desk
            try:
                d.end() if hasattr(d, 'end') else d.close()
            except RuntimeError:
                pass
        from . import onglets
        if onglets.HOST is self:
            onglets.HOST = None
        for key, w in list(self.widgets.items()):
            self._stop(key, w)
        for h in list(self.windows.values()):
            h.closing = True
            h.close()
        super().closeEvent(e)


class Holder(QMainWindow):
    """A tool pulled out of the tabs."""

    def __init__(self, main, key, w, title):
        super().__init__()
        self.main, self.key, self.w, self.title, self.closing = main, key, w, title, False
        self.setWindowTitle(f'{title} · Atelier primordial {VERSION}')
        self.setCentralWidget(w)
        w.show()                                               # a page taken out of the tabs is hidden (1.29: the window was empty)

    def closeEvent(self, e):
        if not self.closing:
            self.takeCentralWidget()
            self.main.put_back(self.key, self.w, self.title)
        super().closeEvent(e)


class _Undock(QObject):
    """Takes an older tool's window off the desk when it closes itself."""

    def __init__(self, main, w):
        super().__init__(w)
        self.main, self.w = main, w

    def eventFilter(self, obj, e):
        if e.type() == QEvent.Type.Close:
            QTimer.singleShot(0, lambda: self.main.undock(self.w))
        return False


RUNNERS = ('runner', 'worker', 'work', 'stepper', 'miner', 'maker', 'proc', 'search', 'thread')


def threads_of(w, name):
    """1.25.11: what an older tool runs, for the strip, when it does not say it itself: a thread or a process kept as
    one of RUNNERS, with a pause when it has one and a stop."""
    from PySide6.QtCore import QProcess, QThread
    out = []
    for attr in RUNNERS:
        r = getattr(w, attr, None)
        try:
            if isinstance(r, QThread) and r.isRunning():
                pause = (lambda r=r: setattr(r, 'paused', not r.paused)) if hasattr(r, 'paused') else None
                stop = (lambda r=r: setattr(r, 'stop', True)) if hasattr(r, 'stop') and not callable(getattr(r, 'stop')) else r.requestInterruption
                out.append((f'{name}', getattr(r, 'tick', getattr(r, 't', None)), getattr(r, 'ms', None), bool(getattr(r, 'paused', False)), pause, None,
                            dict(slow_ok=True, actions=[(tr('lab.poste.menu_arreter2', 'Arrêter'), stop)])))
            elif isinstance(r, QProcess) and r.state() != QProcess.ProcessState.NotRunning:
                out.append((f'{name} · {getattr(w, "task", "") or ""}'.rstrip(' ·'), None, None, False, None, None,
                            dict(slow_ok=True, actions=[(tr('lab.poste.menu_arreter2', 'Arrêter'), r.kill)])))
        except RuntimeError:
            pass
    return out


def crash_log():
    """Keep a trace when something goes wrong (1.25.7): <data folder>/atelier_journal.log gets every error a button or
    a thread raises (the Atelier goes on), and, if the program itself dies, where each thread was (faulthandler).
    Send that file with a report. Nothing else is written there."""
    import datetime
    import faulthandler
    import sys
    import threading
    import traceback
    from .. import VERSION, langues
    try:
        folder = Path(langues.settings().get('dossier') or Path.home() / 'Atelier primordial')
        folder.mkdir(parents=True, exist_ok=True)
        log = open(folder / 'atelier_journal.log', 'a', encoding='utf-8', buffering=1)
    except OSError:
        return None
    log.write(f'\n--- Atelier primordial {VERSION}, {datetime.datetime.now().isoformat(timespec="seconds")}\n')
    faulthandler.enable(file=log, all_threads=True)

    def keep(kind, value, tb, where=''):
        text = ''.join(traceback.format_exception(kind, value, tb))
        log.write(f'{datetime.datetime.now().isoformat(timespec="seconds")} {where}\n{text}\n')
        sys.__stderr__ and sys.__stderr__.write(text)
    sys.excepthook = keep
    threading.excepthook = lambda a: keep(a.exc_type, a.exc_value, a.exc_traceback, f'(thread {a.thread.name if a.thread else "?"})')
    main._log = log                                              # kept open as long as the program runs
    return log


def main(force_cpu=False):
    import sys
    from PySide6.QtGui import QSurfaceFormat
    from PySide6.QtWidgets import QApplication
    fmt = QSurfaceFormat()
    fmt.setVersion(3, 3)
    fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
    QSurfaceFormat.setDefaultFormat(fmt)
    app = QApplication.instance() or QApplication(sys.argv)
    crash_log()
    from .. import icone, theme
    from ..bienvenue import ask
    from ..presse import install
    from .window import dark
    icone.apply(app)
    install(app)
    theme.apply(app, True)
    ask(app)
    dark(app)
    w = Poste(force_cpu=force_cpu)
    g = w.screen().availableGeometry()
    w.resize(int(g.width() * .92), int(g.height() * .9))
    w.move(g.left() + int(g.width() * .04), g.top() + int(g.height() * .04))
    w.show()
    return app.exec()
