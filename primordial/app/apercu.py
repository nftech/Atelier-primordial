"""A small 3D viewer for the 1.25 window (apercu = preview): see a glider, or the world a simulation is running now.

Two ways to feed it:
  play(source)   replays a glider exactly as the tournament's check replays it (films.replay: open space, box of 48),
                 in its own thread, the camera turning; the view can be the channels, energy, rotation or movement.
  watch(grab)    shows what grab() returns, every half second: (A, step, caption), A the matter (channels, n, n, n) of
                 a world being computed elsewhere (the miner's world, for the eye button of the running strip).
Drawn by the graphics card since 1.29 (eclat.py); without one, on the processor, at a small size, then smoothed up.
Since 1.25.2 the view follows the matter and frames it (regard.framed: a small body fills the view, a big world shows
whole); drag to turn it (it then stops turning by itself), the wheel to come closer, a double click to frame again.
Nothing here is declared alive.
"""
import time

import numpy as np
from PySide6.QtCore import QThread, QTimer, Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from .. import films as F
from ..i18n import tr

SIDE = 200          # the 3D picture is drawn at this size, then smoothed up to the panel


def rgba_of(A):
    """An rgba volume (n, n, n, 4) uint8 from matter A (channels, n, n, n): the channels as red, green, blue, the
    opacity from the total matter. For worlds watched from outside (the engine's own colours need its universe)."""
    A = np.asarray(A, dtype=np.float32)
    T = A.sum(axis=0)
    top = T.max()
    top = max(float(np.percentile(T[T > .1 * top], 90)), 1e-6) if top > 0 else 1.   # a haze stays faint (regard.level_of)
    rgb = np.zeros(T.shape + (3,), np.float32)
    for c in range(min(3, A.shape[0])):
        rgb[..., c] = A[c] / top
    if A.shape[0] == 1:
        rgb[..., 1] = rgb[..., 2] = rgb[..., 0]
    a = np.clip(T / top, 0, 1) ** .8
    out = np.concatenate([np.clip(rgb / max(float(rgb.max()), 1e-6) * 1.4, 0, 1), a[..., None]], axis=-1)
    return (out * 255).astype(np.uint8)


def to_image(rgb):
    h, w = rgb.shape[:2]
    rgb = np.ascontiguousarray(rgb)
    return QImage(rgb.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()


class Player(QThread):
    """Replays a source and keeps the newest picture."""

    def __init__(self, source, view, cam=None):
        super().__init__()
        from .regard import Camera
        self.cam = cam or Camera()
        self.source, self.view, self.stop, self.paused, self.cost = source, view, False, False, .1
        self.image, self.caption, self.t, self.ms, self.error = None, '', 0, None, None

    def run(self):
        try:
            t0 = drawn = time.time()
            drawn = 0.
            for t, fr in F.replay(self.source, every=2, views=[self.view], stop=lambda: self.stop):
                vol, seen, ch = fr['views'][self.view], None, self.view == 'canaux'
                far = fr['chemin'][-1][1:]
                while self.paused and not self.stop:                                  # paused: it can still be turned
                    if self.cam.version != seen:
                        seen = self.cam.version
                        self.image = self.cam.draw(vol, channels=ch, travel=far)
                    time.sleep(.05)
                if self.stop:
                    return
                self.t, self.ms = t, (time.time() - t0) * 1000 / max(t, 1)
                rest = .08 if self.cam.dragging else max(.25, 3 * self.cost)          # the replay comes first (1.25.5)
                if (time.time() - drawn < rest or not self.cam.shown) and t < F.T.STEPS:
                    continue
                drawn = time.time()
                self.image = self.cam.draw(vol, channels=ch, travel=far)
                self.cost = time.time() - drawn if not self.cam.dragging else self.cost
                self.caption = tr('lab.apercu.legende', '{nom} · pas {t} / {n} · {d:.1f} cases depuis le départ').format(
                    nom=self.source['nom'], t=t, n=F.T.STEPS, d=fr['distance'])
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'


class Watcher(QThread):
    """Draws what grab() returns, twice a second, until stopped or grab() returns None."""

    def __init__(self, grab, cam=None):
        super().__init__()
        from .regard import Camera
        self.cam = cam or Camera()
        self.grab, self.stop, self.image, self.caption, self.error = grab, False, None, '', None

    def run(self):
        try:
            vol, last = None, 0.
            while not self.stop:
                if time.time() - last > .4 or vol is None:                            # the world, twice a second
                    got = self.grab()
                    if got is None:
                        time.sleep(.3)
                        continue
                    A, t, caption = got[:3]
                    if A is not getattr(self, '_A', None):        # nothing new: the picture stays the same object
                        self._A, self.trip = A, got[3] if len(got) > 3 else None
                        if self.cam.gpu:
                            from .eclat import picture_of
                            vol = picture_of(A)
                        else:
                            vol = rgba_of(A)
                    last = time.time()
                    self.caption = caption
                if not self.cam.shown:                                                # hidden: nothing drawn
                    time.sleep(.3)
                    continue
                t_ = time.time()
                self.image = self.cam.draw(vol, channels=True, travel=self.trip)
                cost = time.time() - t_
                time.sleep(.05 if self.cam.dragging else max(.35, 3 * cost))
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'


class Preview(QWidget):
    def __init__(self):
        super().__init__()
        self.worker, self.source = None, None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        self.title = QLabel('<b>' + tr('lab.apercu.titre', 'Aperçu') + '</b>')
        row.addWidget(self.title)
        row.addStretch(1)
        self.view = QComboBox()
        for k in ('canaux', 'energie', 'rotation', 'mouvement'):
            self.view.addItem(F.labels()[k], k)
        self.view.currentIndexChanged.connect(lambda *_: self.source and self.play(self.source))
        row.addWidget(self.view)
        from PySide6.QtWidgets import QCheckBox
        self.follow = QCheckBox(tr('lab.regard.suivre_court', 'Suivre'))
        self.follow.setChecked(True)
        self.follow.setToolTip(tr('lab.regard.suivre_aide', 'Centre la vue sur la matière et la cadre ; décoché : tout le cube'))
        self.follow.toggled.connect(self._follow)
        row.addWidget(self.follow)
        self.pause = QPushButton('❚❚')
        self.pause.setFixedWidth(34)
        self.pause.setToolTip(tr('lab.poste.pause_aide', 'Mettre en pause ou reprendre'))
        self.pause.clicked.connect(self.toggle)
        row.addWidget(self.pause)
        lay.addLayout(row)
        from .regard import Camera, View3D
        self.cam = Camera()
        self.picture = View3D(self.cam)
        self.picture.setText(tr('lab.apercu.vide', 'Cliquez un planeur pour le voir voyager.'))
        self.picture.setMinimumSize(220, 220)
        lay.addWidget(self.picture, 1)
        self.caption = QLabel()
        self.caption.setWordWrap(True)
        lay.addWidget(self.caption)
        self.timer = QTimer(self, interval=60)
        self.timer.timeout.connect(self.show_newest)
        self.timer.start()
        self._shown = None

    def _follow(self, on):
        self.cam.follow = on
        self.cam.changed()

    def stop(self):
        w = self.worker
        if w is not None and w.isRunning():
            w.stop = True
            w.wait(300)                       # 1.25.11: no longer 5 s with the window frozen; a thread still finishing
        self.worker = None                    # its step is kept until it has (primordial/app/fils.py)

    def play(self, source):
        """Replay a glider (a films.source_* dict)."""
        self.stop()
        self.source = source
        self.view.setEnabled(True)
        self.title.setText('<b>' + source['nom'] + '</b>')
        self.picture.setText(tr('lab.apercu.calcul', 'Le moteur calcule les premiers pas…'))
        self.worker = Player(source, self.view.currentData(), self.cam)
        self.worker.start(QThread.Priority.IdlePriority)   # only the time the computer has free

    def watch(self, grab, title):
        """Show a world computed elsewhere: grab() -> (A, step, caption) or None."""
        self.stop()
        self.source = None
        self.view.setEnabled(False)
        self.title.setText('<b>' + title + '</b>')
        self.picture.setText(tr('lab.apercu.attente', 'En attente du monde…'))
        self.worker = Watcher(grab, self.cam)
        self.worker.start(QThread.Priority.IdlePriority)   # only the time the computer has free

    def toggle(self):
        w = self.worker
        if isinstance(w, Player):
            w.paused = not w.paused
            self.pause.setText('▶' if w.paused else '❚❚')
        elif isinstance(w, Watcher):
            if w.isRunning():
                w.stop = True
                self.pause.setText('▶')

    def show_newest(self):
        self.cam.shown = self.isVisible() and not self.window().isMinimized()
        w = self.worker
        if w is None:
            return
        if w.error:
            self.picture.setText(w.error)
            return
        img = w.image
        if img is not None and img is not self._shown:
            self._shown = img
            self.picture.put(img)
            self.caption.setText(w.caption)

    def running(self):
        w = self.worker
        if isinstance(w, Player) and w.isRunning():
            return [(tr('lab.apercu.chip', 'Aperçu : {n}').format(n=w.source['nom']), w.t, w.ms, w.paused, self.toggle)]
        return []
