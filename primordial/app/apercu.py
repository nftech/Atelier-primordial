"""A small 3D viewer for the 1.25 window (apercu = preview): see a glider, or the world a simulation is running now.

Two ways to feed it:
  play(source)   replays a glider exactly as the tournament's check replays it (films.replay: open space, box of 48),
                 in its own thread, the camera turning; the view can be the channels, energy, rotation or movement.
  watch(grab)    shows what grab() returns, every half second: (A, step, caption), A the matter (channels, n, n, n) of
                 a world being computed elsewhere (the miner's world, for the eye button of the running strip).
Pictures are drawn on the processor (films.volume_picture), at a small size, then smoothed up. Nothing is written.
Nothing here is declared alive.
"""
import math
import time

import numpy as np
from PySide6.QtCore import QThread, QTimer, Qt, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from .. import films as F
from ..i18n import tr

SIDE = 200          # the 3D picture is drawn at this size, then smoothed up to the panel


def rgba_of(A):
    """An rgba volume (n, n, n, 4) uint8 from matter A (channels, n, n, n): the channels as red, green, blue, the
    opacity from the total matter. For worlds watched from outside (the engine's own colours need its universe)."""
    A = np.asarray(A, dtype=np.float32)
    T = A.sum(axis=0)
    top = max(float(np.percentile(T[T > 1e-3], 99)) if (T > 1e-3).any() else 1., 1e-6)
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

    def __init__(self, source, view):
        super().__init__()
        self.source, self.view, self.stop, self.paused = source, view, False, False
        self.image, self.caption, self.t, self.ms, self.error = None, '', 0, None, None

    def run(self):
        try:
            t0 = drawn = time.time()
            drawn = 0.
            for t, fr in F.replay(self.source, every=2, views=[self.view], stop=lambda: self.stop):
                while self.paused and not self.stop:
                    time.sleep(.1)
                if self.stop:
                    return
                self.t, self.ms = t, (time.time() - t0) * 1000 / max(t, 1)
                if time.time() - drawn < .25 and t < F.T.STEPS:                       # at most 4 pictures a second
                    continue
                drawn = time.time()
                yaw = .6 + 2 * math.pi * (time.time() - t0) / 24.                     # a turn every 24 s
                self.image = to_image(F.volume_picture(fr['views'][self.view], SIDE, yaw=yaw))
                self.caption = tr('lab.apercu.legende', '{nom} · pas {t} / {n} · {d:.1f} cases depuis le départ').format(
                    nom=self.source['nom'], t=t, n=F.T.STEPS, d=fr['distance'])
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'


class Watcher(QThread):
    """Draws what grab() returns, twice a second, until stopped or grab() returns None."""

    def __init__(self, grab):
        super().__init__()
        self.grab, self.stop, self.image, self.caption, self.error = grab, False, None, '', None

    def run(self):
        t0 = time.time()
        try:
            while not self.stop:
                got = self.grab()
                if got is None:
                    time.sleep(.3)
                    continue
                A, t, caption = got
                yaw = .6 + 2 * math.pi * (time.time() - t0) / 24.
                self.image = to_image(F.volume_picture(rgba_of(A), SIDE, yaw=yaw))
                self.caption = caption
                time.sleep(.4)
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
        self.pause = QPushButton('❚❚')
        self.pause.setFixedWidth(34)
        self.pause.setToolTip(tr('lab.poste.pause_aide', 'Mettre en pause ou reprendre'))
        self.pause.clicked.connect(self.toggle)
        row.addWidget(self.pause)
        lay.addLayout(row)
        self.picture = QLabel(tr('lab.apercu.vide', 'Cliquez un planeur pour le voir voyager.'))
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.picture.setMinimumSize(220, 220)
        self.picture.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.picture.setStyleSheet('background:#0b0e14;border-radius:8px;color:#9aa5ad')
        lay.addWidget(self.picture, 1)
        self.caption = QLabel()
        self.caption.setWordWrap(True)
        lay.addWidget(self.caption)
        self.timer = QTimer(self, interval=60)
        self.timer.timeout.connect(self.show_newest)
        self.timer.start()
        self._shown = None

    def stop(self):
        w = self.worker
        if w is not None and w.isRunning():
            w.stop = True
            w.wait(5000)
        self.worker = None

    def play(self, source):
        """Replay a glider (a films.source_* dict)."""
        self.stop()
        self.source = source
        self.view.setEnabled(True)
        self.title.setText('<b>' + source['nom'] + '</b>')
        self.picture.setText(tr('lab.apercu.calcul', 'Le moteur calcule les premiers pas…'))
        self.worker = Player(source, self.view.currentData())
        self.worker.start(QThread.Priority.IdlePriority)   # only the time the computer has free

    def watch(self, grab, title):
        """Show a world computed elsewhere: grab() -> (A, step, caption) or None."""
        self.stop()
        self.source = None
        self.view.setEnabled(False)
        self.title.setText('<b>' + title + '</b>')
        self.picture.setText(tr('lab.apercu.attente', 'En attente du monde…'))
        self.worker = Watcher(grab)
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
        w = self.worker
        if w is None:
            return
        if w.error:
            self.picture.setText(w.error)
            return
        img = w.image
        if img is not None and img is not self._shown:
            self._shown = img
            s = min(self.picture.width(), self.picture.height()) - 8
            self.picture.setPixmap(QPixmap.fromImage(img).scaled(max(s, 100), max(s, 100), Qt.AspectRatioMode.KeepAspectRatio,
                                                                 Qt.TransformationMode.SmoothTransformation))
            self.caption.setText(w.caption)

    def running(self):
        w = self.worker
        if isinstance(w, Player) and w.isRunning():
            return [(tr('lab.apercu.chip', 'Aperçu : {n}').format(n=w.source['nom']), w.t, w.ms, w.paused, self.toggle)]
        return []
