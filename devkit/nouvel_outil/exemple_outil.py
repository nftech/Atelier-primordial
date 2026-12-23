"""A template for a new tool of the 1.25 window (dev kit 1.4, kit 1.25.6 to 1.29.1; the guide: devkit/BUILD_ON_TOP.md, step 0). Copy this file into primordial/ajouts/ under a name of
its own (letters, digits and _), change TOOL, and build your panel in make(). The window opens it from the + menu;
it can be pulled out into its own window like every tab.

To show a 3D world well, use the Atelier's Regard (1.25.2): look = primordial.app.regard.Regard() in your panel,
look.start(title, folder), then look.feed(t, rgba=universe.rgba(level, show=look.view()), measures={...}) from your
thread; it follows and frames the matter, shows the whole cube from three sides, your curves, and kept moments. See
devkit/kits/miroirs/miroirs.py for a whole tool built on it.

The contract (all but make and TOOL are optional):
  TOOL = dict(key=..., nom=..., quoi=...)  key: unique, lower case; nom: the tab's name; quoi: one line for the menu
  make(main) -> QWidget                      main is the window: main.data_folder(), main.bench(), main.live(),
                                             main.show_tool(key), main.with_workers(thread) (the chosen cores)
  widget.running() -> [(label, step, ms, paused, toggle[, view[, extra]])]   what this tool runs, for the strip at the top:
      label, step (or None), ms a step (or None), paused, toggle() to pause or resume (or None)
      view()      optional: shows the simulation itself; the chip then gets a 👁 3D button (None: no 3D button)
      extra dict  optional, 1.25.1:
        progress  0 to 1: the chip fills up as the work goes
        state     'error', 'warning' or 'interesting' (red, orange, purple); else green running, pastel blue paused
        actions   [(text, function)]: the menu a click on the chip opens (save its state, export, stop...)
        slow_ok   True for work that is slow on purpose (free time only): never flagged orange
  main.export(folder, name)                  1.25.1: a folder packed into one zip, in the strip, in the background
  main.film([source]) / main.robustness(source)   1.25.1: a film, the lab's robustness test (films.source_* dicts)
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
            return [('Exemple', r.tick, r.ms, r.paused, lambda: setattr(r, 'paused', not r.paused), None,
                     dict(progress=min(r.tick / 1000, 1.),                              # a goal of 1,000 steps, say
                          actions=[('Arrêter', lambda: setattr(r, 'stop', True))]))]
        return []

    def stop_all(self):
        if self.runner and self.runner.isRunning():
            self.runner.stop = True
            self.runner.wait(10000)


def make(main):
    return Panel(main)
