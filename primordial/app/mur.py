"""Everything at once (the tool 'mur', 1.25.7): every simulation that runs, each in its own small 3D view with its
time-lapse, on one screen. Seb: « the voxel views and the time lapse for EVERYTHING at one screen ».

One cell per thing that runs and can be pictured (a dish, the live world, a robustness test, a cloud, a kit's run):
its name in the colour of its state, its 3D view (follows the matter; drag to turn, wheel to come closer, double click
to frame again), and its time-lapse (⤢ puts one in big, like one cube picked up from a table of cubes): a slider over the pictures kept since the wall opened (40 at most, thinned as
they come), ▶ plays them again. A double click on a name shows its tool.

All the cells are drawn by ONE thread of low priority, each in turn, on the processor: the views are centralised here,
none makes its own thread or window. Hidden (another tab in front), the wall draws nothing and asks nothing.
A tool offers its picture with `grab` in the dict of its running() entry: a function that returns None (nothing new),
(step, rgba or matter), or a job of chambres (a dish, the live world).
"""
import time

import numpy as np
from PySide6.QtCore import QThread, QTimer, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSlider, QVBoxLayout, QWidget

from ..i18n import tr
from .apercu import rgba_of
from .regard import Camera, Moments, View3D, shrink_matter, shrink_rgba

SIDE, BIG, KEEP = 230, 560, 40


class Cell(QWidget):
    def __init__(self, wall, ident):
        super().__init__()
        self.wall, self.ident, self.key = wall, ident, ident.split('#')[0]
        self.cam, self.moments, self.cursor, self.job, self.grab = Camera(), Moments(every=0, cap=KEEP), None, None, None
        self.vol, self.t, self.image, self.seen, self.asked, self.playing, self.gone = None, None, None, None, 0., False, False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 4, 4, 4)
        self.name = QPushButton()
        self.name.setFlat(True)
        self.name.setToolTip(tr('lab.mur.vers_outil', 'Montrer son outil'))
        self.name.clicked.connect(lambda: wall.main.show_tool(self.key) if self.key in wall.main.widgets else None)
        head = QHBoxLayout()
        head.addWidget(self.name, 1)
        self.zoom = QPushButton('⤢')
        self.zoom.setFixedWidth(30)
        self.zoom.setToolTip(tr('lab.mur.agrandir', 'Le voir en grand (ou le remettre avec les autres)'))
        self.zoom.clicked.connect(lambda: wall.focus(None if wall.focused == self.ident else self.ident))
        head.addWidget(self.zoom)
        lay.addLayout(head)
        self.side = SIDE
        self.view = View3D(self.cam)
        self.view.setText('…')
        self.view.setMinimumSize(SIDE, SIDE)
        lay.addWidget(self.view, 1)
        row = QHBoxLayout()
        self.play = QPushButton('▶')
        self.play.setFixedWidth(30)
        self.play.setToolTip(tr('lab.mur.rejouer', 'Rejouer son accéléré'))
        self.play.clicked.connect(self.toggle_play)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setEnabled(False)
        self.slider.valueChanged.connect(self.slide)
        self.when = QLabel()
        self.when.setStyleSheet('color:#9aa5ad;font-size:11px')
        row.addWidget(self.play)
        row.addWidget(self.slider, 1)
        row.addWidget(self.when)
        lay.addLayout(row)
        self._moving = False

    def slide(self, i):
        if self._moving:
            return
        n = len(self.moments.items)
        self.cursor = None if i >= n - 1 else i
        self.cam.changed()

    def toggle_play(self):
        self.playing = not self.playing
        self.play.setText('⏸' if self.playing else '▶')
        if self.playing and (self.cursor is None or self.cursor >= len(self.moments.items) - 1):
            self.cursor = 0

    def shown_volume(self):
        if self.cursor is not None and self.moments.items:
            return self.moments.get(min(self.cursor, len(self.moments.items) - 1))
        return (self.t, self.vol) if self.vol is not None else None

    def take(self, t, what):
        """A new picture of the world (from the drawing thread)."""
        vol = shrink_rgba(what, 96) if (what.ndim == 4 and what.shape[-1] == 4 and what.dtype == np.uint8) else rgba_of(shrink_matter(np.asarray(what, np.float32), 96))
        if self.t != t:
            self.moments.add(int(t), vol)
        self.t, self.vol = int(t), vol
        self.cam.changed()


class Painter(QThread):
    """The one thread that asks each cell's world for its picture and draws every cell, in turn."""

    def __init__(self, wall):
        super().__init__()
        self.wall, self.stop = wall, False

    def run(self):
        w = self.wall
        while not self.stop:
            if not w.shown:
                time.sleep(.3)
                continue
            busy = False
            for c in list(w.cells.values()):
                if self.stop:
                    return
                try:
                    if c.job is not None:
                        if c.job.done:
                            res, c.job = c.job.result or {}, None
                            if res.get('rgba') is not None:
                                c.take(res.get('pas', 0), res['rgba'])
                    elif c.grab is not None and not c.gone and time.time() - c.asked > w.every:
                        c.asked = time.time()
                        got = c.grab()
                        if got is not None and hasattr(got, 'done'):
                            c.job = got
                        elif got is not None:
                            c.take(*got)
                    key = (c.cam.version, c.cursor, c.t, c.side)
                    turning = c.cam.turning and not c.cam.dragging and w.turn
                    if key != c.seen or (turning and time.time() - getattr(c, 'drawn', 0) > 1.5):
                        sv = c.shown_volume()
                        if sv is not None:
                            c.cam.turning = c.cam.turning and w.turn
                            c.image, c.seen, c.drawn = c.cam.draw(sv[1], side=c.side), key, time.time()
                            c.shown_t = sv[0]
                            busy = True
                except Exception as e:                           # one cell that fails does not stop the wall
                    c.error = f'{type(e).__name__}: {e}'
            time.sleep(.05 if busy else .15)


class Wall(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main, self.cells, self.shown, self.every, self.turn = main, {}, True, 1.5, True
        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        self.title = QLabel('<b>' + tr('lab.mur.titre', 'Tout ce qui tourne, d’un coup d’œil') + '</b>')
        top.addWidget(self.title, 1)
        self.turn_all = QPushButton(tr('lab.mur.tourner', 'Tourner : oui'))
        self.turn_all.clicked.connect(self.toggle_turn)
        play = QPushButton(tr('lab.mur.tout_rejouer', '▶ Tout rejouer'))
        play.clicked.connect(lambda: [c.toggle_play() for c in self.cells.values() if not c.playing])
        top.addWidget(self.turn_all)
        top.addWidget(play)
        lay.addLayout(top)
        self.empty = QLabel(tr('lab.mur.vide', 'Rien à montrer pour l’instant : lancez une boîte, le monde vivant, un test de robustesse, un nuage… chacun aura ici sa vue 3D et son accéléré.'))
        self.empty.setWordWrap(True)
        self.empty.setStyleSheet('color:#9aa5ad')
        lay.addWidget(self.empty)
        self.box = QWidget()
        self.grid = QGridLayout(self.box)
        self.grid.setSpacing(6)
        scroll = QScrollArea()
        scroll.setWidget(self.box)
        scroll.setWidgetResizable(True)
        body = QHBoxLayout()
        self.big = QVBoxLayout()                                 # the one looked at closely, when there is one
        body.addLayout(self.big, 3)
        body.addWidget(scroll, 2)
        lay.addLayout(body, 1)
        self.scroll, self.focused = scroll, None
        self.painter = Painter(self)
        self.painter.start(QThread.Priority.LowPriority)
        self.timer = QTimer(self, interval=150)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        self._layout, self._last_sync = None, 0.

    def toggle_turn(self):
        self.turn = not self.turn
        self.turn_all.setText(tr('lab.mur.tourner', 'Tourner : oui') if self.turn else tr('lab.mur.tourner_non', 'Tourner : non'))
        for c in self.cells.values():
            c.cam.turning = self.turn
            c.cam.changed()

    def focus(self, ident):
        """Put one cell in big on the left (None: all back together)."""
        old = self.cells.get(self.focused)
        if old is not None:
            self.big.removeWidget(old)
            old.side = SIDE
            old.view.setMinimumSize(SIDE, SIDE)
            old.cam.changed()
        self.focused = ident if ident in self.cells else None
        c = self.cells.get(self.focused)
        if c is not None:
            self.grid.removeWidget(c)
            self.big.addWidget(c)
            c.side = BIG
            c.cam.changed()
        self._layout = None
        self.sync()

    def sync(self):
        """The cells follow what runs: one per entry that offers `grab`; a cell whose world stopped stays, greyed, with
        its time-lapse, until « ✕ »."""
        from .poste import STATE_COLOURS, chip_state
        seen, count = set(), {}
        for r in self.main.running():
            extra = r[7] if len(r) > 7 and isinstance(r[7], dict) else {}
            grab = extra.get('grab')
            if grab is None or r[0] == 'mur':
                continue
            count[r[0]] = count.get(r[0], 0) + 1
            ident = f'{r[0]}#{count[r[0]]}'
            seen.add(ident)
            c = self.cells.get(ident)
            if c is None:
                c = self.cells[ident] = Cell(self, ident)
            c.grab, c.gone = grab, False
            state = chip_state(r[4], r[3], extra.get('state'), extra.get('slow_ok', False))
            text = r[1] if len(r[1]) < 46 else r[1][:44] + '…'
            style = f'QPushButton {{ color: {STATE_COLOURS[state]}; font-weight: 600; text-align: left; border: none; }}'
            if c.name.text() != text:
                c.name.setText(text)
            if c.name.styleSheet() != style:
                c.name.setStyleSheet(style)
        for ident, c in self.cells.items():
            if ident not in seen and not c.gone:
                c.gone = True
                c.name.setStyleSheet('QPushButton { color: #7a828c; text-align: left; border: none; }')
                c.name.setText(c.name.text() + tr('lab.mur.arrete', ' (arrêté)'))
        others = [c for k, c in self.cells.items() if k != self.focused]
        cols = max(1, self.scroll.viewport().width() // (SIDE + 30))
        layout = (tuple(self.cells), cols, self.focused)
        if layout != self._layout:
            self._layout = layout
            for i, c in enumerate(others):
                self.grid.addWidget(c, i // cols, i % cols)
            self.grid.setRowStretch(len(others) // cols + 1, 1)
            self.scroll.setVisible(bool(others) or self.focused is None)
        self.empty.setVisible(not self.cells)

    def refresh(self):
        self.shown = self.isVisible() and not self.window().isMinimized()
        if not self.shown:
            return
        if time.time() - self._last_sync > 1.:
            self._last_sync = time.time()
            self.sync()
        for c in self.cells.values():
            c.cam.shown = True
            n = len(c.moments.items)
            if c.playing and n > 1:
                c.cursor = (c.cursor or 0) + 1
                if c.cursor >= n - 1:
                    c.cursor, c.playing = None, False
                    c.play.setText('▶')
                c.cam.changed()
            c._moving = True
            c.slider.setEnabled(n > 1)
            if c.slider.maximum() != max(n - 1, 0):
                c.slider.setRange(0, max(n - 1, 0))
            c.slider.setValue(n - 1 if c.cursor is None else c.cursor)
            c._moving = False
            img = c.image
            if img is not None and img is not getattr(c, '_shown', None):
                c._shown = img
                s = max(min(c.view.width(), c.view.height()) - 4, 80)
                c.view.setPixmap(QPixmap.fromImage(img).scaled(s, s, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
                c.when.setText(tr('lab.regard.pas', 'pas {t}').format(t=getattr(c, 'shown_t', c.t)))

    def running(self):
        return []

    def stop_all(self):
        self.timer.stop()
        self.painter.stop = True
        self.painter.wait(8000)
