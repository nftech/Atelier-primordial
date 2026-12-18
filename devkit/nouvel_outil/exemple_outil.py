"""A template for a new tool of the 1.25 window (dev kit 1.2). Copy this file into primordial/ajouts/ under a name of
its own (letters, digits and _), change TOOL, and build your panel in make(). The window opens it from the + menu;
it can be pulled out into its own window like every tab.

The contract (all but make and TOOL are optional):
  TOOL = dict(key=..., nom=..., quoi=...)  key: unique, lower case; nom: the tab's name; quoi: one line for the menu
  make(main) -> QWidget                      main is the window: main.data_folder(), main.bench(), main.live(),
                                             main.show_tool(key), main.with_workers(thread) (the chosen cores)
  widget.running() -> [(label, step, ms, paused, toggle)]   what this tool has running, for the strip at the top
  widget.stop_all()                          stop everything before the tab or the window closes
  widget.tick()                              called twice a second while the window is open
The sealed engine (primordial/univers3d.py) is never changed by a tool: use it, do not edit it. Nothing a tool shows
is declared alive.
"""
import time

import numpy as np
from PySide6.QtCore import QThread
from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

TOOL = dict(key='exemple', nom='Exemple', quoi='Un modèle d’outil : un monde de 32 qui tourne, sa matière comptée')


class Runner(QThread):
    def __init__(self):
        super().__init__()
        self.stop, self.paused, self.tick, self.ms, self.mass = False, False, 0, 0., 0.

    def run(self):
        from primordial import univers3d as U
        u = U.Universe(U.draw(np.random.default_rng(1)), n=32)   # nine rules drawn from a seed, as the lab draws them
        t0 = time.time()
        while not self.stop:
            if self.paused:
                time.sleep(.1)
                continue
            u.step()
            self.tick += 1
            self.ms = (time.time() - t0) * 1000 / self.tick
            self.mass = float(np.asarray(u.A).sum())


class Panel(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main, self.runner = main, None
        lay = QVBoxLayout(self)
        self.say = QLabel('Rien ne tourne.')
        go = QPushButton('Lancer / arrêter')
        go.clicked.connect(self.toggle)
        lay.addWidget(go)
        lay.addWidget(self.say)
        lay.addStretch(1)

    def toggle(self):
        if self.runner and self.runner.isRunning():
            self.runner.stop = True
            return
        self.runner = Runner()
        self.main.with_workers(self.runner)
        self.runner.start()

    def tick(self):
        r = self.runner
        if r and r.isRunning():
            self.say.setText(f'pas {r.tick} · matière {r.mass:.6f}')

    def running(self):
        r = self.runner
        if r and r.isRunning():
            return [('Exemple', r.tick, r.ms, r.paused, lambda: setattr(r, 'paused', not r.paused))]
        return []

    def stop_all(self):
        if self.runner and self.runner.isRunning():
            self.runner.stop = True
            self.runner.wait(10000)


def make(main):
    return Panel(main)
