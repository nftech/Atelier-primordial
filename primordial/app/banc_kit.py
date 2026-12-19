"""The kit bench (1.25.9): what the small question-kits share, so that each one is its question and little else.

  setting, grown, clone   a glider from its own ball in the lab's reference setting (robustesse.Setting), or at half the
                          time step ('half') or on a grid 1.5 times finer ('fine'); grown alone for some steps; copied
  run_on                  step it on, feeding the viewer; the path it gives is in reference cells and reference steps,
                          whatever the mode, so numbers compare across the three
  speed, heading, travels, angle, ball_like, Tracker     the measures
  Batch, Panel            a list of jobs run one after the other in a thread, each giving one line of resultats.csv;
                          the tab around it: controls on the left, the viewer on the right, the report under it
  ends                    the worlds that run (the live world, the dishes), to ask between two of their steps

A kit built on it gives, at module level: TOOL, jobs(how, mode='ref') -> [(label, fn(batch, folder) -> dict)], and
VERDICT, the key of its lines that says yes or no. That is what lets « Confirm this lead » run the same jobs again at
dt/2 and on the finer grid. PROPOSALS: travelling is TRAVEL cells per 100 steps or more, on a path at least STRAIGHT.
"""
import copy
import json
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QThread, QTimer
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

TRAVEL, STRAIGHT = .5, .5


def L(fr, en):
    try:
        from ..i18n import chosen
        return fr if chosen() == 'fr' else en
    except ImportError:
        return fr


def names():
    from ..espace_ouvert import gliders
    return dict(gliders())


def setting(code, mode='ref', matter=1.):
    """A glider's own ball in the lab's setting; `matter` scales the ball (1: as in the tournament)."""
    from .. import robustesse as R, tournoi as T
    s = R.Setting(T.entry_of(code), mode)
    if matter != 1.:
        s.u.A *= float(matter)
        s.A0 = float(s.u.A.sum())
    s.end = 10 ** 9
    return s


def grown(code, warm, mode='ref'):
    s = setting(code, mode)
    s.advance(warm)
    return s


def clone(s):
    return copy.deepcopy(s)


def run_on(s, steps, batch=None, measures=None):
    """Step the setting `steps` reference steps further. Returns its path since now: rows [step, x, y, z]."""
    start = len(s.rows) - 1
    goal = s.t / s.F + steps
    t0, at = time.time(), s.t
    while s.t / s.F < goal - 1e-9:
        if batch is not None and batch.wait():
            break
        s.advance(min(goal, s.t / s.F + 5))
        if batch is not None:
            batch.t, batch.ms = int(s.t / s.F), (time.time() - t0) * 1000 / max(s.t - at, 1)
            if int(round(s.t / s.F)) % 10 == 0:
                rows = s.rows[start:]
                batch.show(s.t / s.F, s.u, dict(vitesse=round(speed(rows), 3), distance=round(gone(rows), 3), **(measures(s) if measures else {})))
    return s.rows[start:]


def gone(rows):
    return float(np.linalg.norm(np.array(rows[-1][1:4]) - np.array(rows[0][1:4]))) if len(rows) > 1 else 0.


def speed(rows):
    """Cells per 100 steps over the second half of a path."""
    if len(rows) < 3:
        return 0.
    k = len(rows) // 2
    dt = rows[-1][0] - rows[k][0]
    return gone(rows[k:]) / dt * 100 if dt > 0 else 0.


def straight(rows):
    P = np.array([r[1:4] for r in rows[len(rows) // 2:]])
    seg = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()) if len(P) > 1 else 0.
    return float(np.linalg.norm(P[-1] - P[0])) / seg if seg > 1e-9 else 0.


def heading(rows):
    """The unit vector of the second half of a path, or None when it goes nowhere."""
    if len(rows) < 3:
        return None
    d = np.array(rows[-1][1:4]) - np.array(rows[len(rows) // 2][1:4])
    n = float(np.linalg.norm(d))
    return d / n if n > 1e-6 else None


def travels(rows):
    return bool(speed(rows) >= TRAVEL and straight(rows) >= STRAIGHT)


def angle(a, b):
    if a is None or b is None:
        return None
    c = float(np.dot(a, b) / max(float(np.linalg.norm(a) * np.linalg.norm(b)), 1e-12))
    return float(np.degrees(np.arccos(np.clip(c, -1, 1))))


def offsets(shape, centre):
    """For each cell, its offset from `centre` along each axis, the short way round (faces join): (3, n, n, n)."""
    n = shape[0]
    out = np.zeros((3,) + tuple(shape))
    for ax in range(3):
        sh = [1, 1, 1]
        sh[ax] = n
        out[ax] = ((np.arange(n) - centre[ax] + n / 2) % n - n / 2).reshape(sh)
    return out


def ball_like(A):
    """A round, even ball with A's matter in each channel, centred on the cell nearest A's centre, same spread."""
    from .regard import centre_of
    T = A.sum(axis=0)
    d = offsets(T.shape, np.round(centre_of(T)) % T.shape[0])
    r2 = (d ** 2).sum(axis=0)
    inside = r2 <= 5 / 3 * float((T * r2).sum() / max(float(T.sum()), 1e-12))
    if not inside.any():
        inside = r2 == 0
    B = np.zeros_like(A, dtype=float)
    for c in range(A.shape[0]):
        B[c][inside] = float(A[c].sum()) / int(inside.sum())
    return B


def bodies(u):
    """How many bodies a world holds (corps.label, the lab's thresholds), and the largest one's share of the matter."""
    from .. import corps
    T = u.A.sum(axis=0)
    lab = corps.label(T > corps.THR)
    cells = np.bincount(lab.ravel())
    w = np.bincount(lab.ravel(), weights=T.ravel())
    cells[0] = 0
    keep = cells >= corps.MIN_CELLS
    return int(keep.sum()), float(w[keep].max() / max(float(T.sum()), 1e-12)) if keep.any() else 0.


class Tracker:
    """The path of the largest body of any world whose faces join (as robustesse.Setting follows it): rows."""

    def __init__(self):
        self.pos, self.prev, self.rows = np.zeros(3), None, []

    def look(self, u, t):
        from .. import corps, robustesse as R
        T = u.A.sum(axis=0)
        lab = corps.label(T > max(.05 * float(T.max()), 1e-12))
        w = np.bincount(lab.ravel(), weights=T.ravel())
        w[0] = 0
        c = R.circ_com(np.where(lab == int(w.argmax()), T, 0.))
        if self.prev is not None:
            n = T.shape[0]
            d = (c - self.prev + n / 2) % n - n / 2
            if np.linalg.norm(d) <= R.HOP:
                self.pos = self.pos + d
        self.prev = c
        self.rows.append([t, *self.pos.round(3)])
        return self.rows


def run_world(u, steps, batch=None, every=5):
    """Step any universe `steps` times, following its largest body. Returns the path rows."""
    tr = Tracker()
    tr.look(u, 0)
    t0 = time.time()
    for t in range(1, int(steps) + 1):
        if batch is not None and batch.wait():
            break
        u.step()
        if t % every == 0:
            tr.look(u, t)
            if batch is not None:
                batch.t, batch.ms = t, (time.time() - t0) * 1000 / t
                if t % (2 * every) == 0:
                    batch.show(t, u, dict(vitesse=round(speed(tr.rows), 3), distance=round(gone(tr.rows), 3)))
    return tr.rows


def ends(main):
    """[(name, ask, key, panel or None)] of the worlds that run: the live world, then the dishes of the bench."""
    out = []
    st = getattr(getattr(main, '_live', None), 'stepper', None)
    if st is not None and st.isRunning():
        out.append((L('le monde vivant', 'the live world'), st.ask, 'vivant', None))
    for p in (getattr(getattr(main, '_bench', None), 'panels', None) or []):
        r = getattr(p, 'runner', None)
        if r is not None and r.isRunning():
            out.append((p.name(), p.ask, id(p), p))
    return out


class Batch(QThread):
    """Jobs run one after the other; each gives one line (a dict) written to resultats.csv as it comes."""

    def __init__(self, name, jobs, how, folder, look=None):
        super().__init__()
        self.name, self.jobs, self.how, self.folder, self.look = name, list(jobs), how, Path(folder), look
        self.stop, self.paused, self.t, self.ms, self.error = False, False, 0, None, None
        self.rows, self.k, self.now, self.finished, self.where = [], 0, '', False, None

    def wait(self):
        while self.paused and not self.stop:
            time.sleep(.1)
        return self.stop

    def show(self, t, u, measures=None):
        if self.look is None:
            return
        from .regard import level_of, shrink_rgba
        T = u.A.sum(axis=0)
        self.look.feed(int(t), rgba=shrink_rgba(u.rgba(level_of(T), 1.2, self.look.view())), measures=measures or {})

    def write(self):
        cols = []
        for r in self.rows:
            cols += [c for c in r if c not in cols]
        (self.where / 'resultats.csv').write_text(','.join(cols) + '\n' + ''.join(
            ','.join('' if r.get(c) is None else str(r.get(c)) for c in cols) + '\n' for r in self.rows), encoding='utf-8')

    def run(self):
        try:
            k = 1
            while (self.folder / f'{self.name}_{k:03d}').exists():
                k += 1
            self.where = self.folder / f'{self.name}_{k:03d}'
            self.where.mkdir(parents=True)
            (self.where / 'reglages.json').write_text(json.dumps(dict(kit=self.name, **self.how), ensure_ascii=False, indent=1), encoding='utf-8')
            for i, (label, fn) in enumerate(self.jobs):
                if self.stop:
                    break
                self.k, self.now = i, label
                if self.look is not None:
                    self.look.start(label, self.where / f'{i + 1:03d}', every=50)
                r = fn(self, self.where)
                if r is None or self.stop:
                    break
                self.rows.append(dict(essai=label, **r))
                self.write()
            self.finished = not self.stop
        except MemoryError:
            self.error = L('Pas assez de mémoire pour ce monde.', 'Not enough memory for this world.')
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'


SERIES = [('vitesse', L('vitesse (cases par 100 pas)', 'speed (cells per 100 steps)'), False), ('distance', L('distance (cases)', 'distance (cells)'), False)]


class Panel(QWidget):
    """The tab of a kit. A kit gives: NAME (its folder), NOTE (html), SERIES, controls() -> [(label, widget)],
    how() -> a dict that json can write, jobs(how) -> [(label, fn)], report(rows, done) -> html."""
    NAME, NOTE, SERIES, GO = 'kit', '', SERIES, None

    def __init__(self, main):
        super().__init__()
        from .regard import Regard
        self.main, self.run_ = main, None
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        note = QLabel(self.NOTE)
        note.setWordWrap(True)
        left.addWidget(note)
        for label, w in self.controls():
            if label:
                left.addWidget(QLabel(label))
            left.addWidget(w)
        self.go = QPushButton(self.GO or L('Lancer', 'Start'))
        self.go.clicked.connect(self.toggle)
        left.addWidget(self.go)
        self.confirm = QPushButton(L('Confirmer cette piste (dt/2, grille fine)…', 'Confirm this lead (dt/2, finer grid)…'))
        self.confirm.setToolTip(L('Ouvre le kit « Confirmer cette piste » sur cet essai, une fois fini', 'Opens the kit « Confirm this lead » on this run, once it is done'))
        self.confirm.clicked.connect(self.ask_confirm)
        self.confirm.setVisible(False)                           # shown when the run is done and this kit can be confirmed
        left.addWidget(self.confirm)
        left.addStretch(1)
        box = QWidget()
        box.setLayout(left)
        box.setMaximumWidth(390)
        lay.addWidget(box)
        right = QVBoxLayout()
        self.look = Regard()
        self.look.set_series(self.SERIES)
        self.look.start(L('Réglez, puis lancez.', 'Set it, then start.'))
        right.addWidget(self.look, 1)
        self.say = QLabel()
        self.say.setWordWrap(True)
        right.addWidget(self.say)
        lay.addLayout(right, 1)
        self.timer = QTimer(self, interval=500)
        self.timer.timeout.connect(self.tick)
        self.timer.start()

    def controls(self):
        return []

    def take(self, what):
        """Something plugged into this kit: ('planeur', code[, name]) chooses that glider, lead or day's world when the
        kit has a `glider` box or a `list` to tick (it is added when it is not in it)."""
        if what[0] != 'planeur':
            return
        if getattr(self, 'glider', None) is not None:
            choose(self.glider, what[1], what[2] if len(what) > 2 else None)
        elif getattr(self, 'list', None) is not None:
            tick_only(self.list, what[1], what[2] if len(what) > 2 else None)

    def can_confirm(self):
        """The run-of-a-kit socket: this kit's last run can go to « Confirm this lead » (when that kit is here)."""
        try:
            from .prises import kits
            found = kits().get('confirmer')
        except Exception:
            found = None
        r = self.run_
        return bool(found is not None and self.NAME in getattr(found, 'KITS', ()) and r is not None and r.finished and not r.isRunning() and r.rows)

    def ask_confirm(self):
        from .prises import plug
        if self.can_confirm() and hasattr(self.main, 'show_tool'):
            return plug(self.main, 'confirmer', ('essai', self.run_.where))
        return None

    def glider_box(self):
        self.glider = combo([(c, f'{n} ({c})') for c, n in names().items()])
        return self.glider

    def how(self):
        return {}

    def jobs(self, how):
        return []

    def report(self, rows, done):
        return ''

    def toggle(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            return
        how = self.how()
        jobs = self.jobs(how)
        if not jobs:
            self.say.setText(L('Rien à lancer : choisissez d’abord.', 'Nothing to run: choose first.'))
            return
        folder = Path(self.main.data_folder()) / self.NAME
        folder.mkdir(parents=True, exist_ok=True)
        self.run_ = Batch(self.NAME, jobs, how, folder, self.look)
        self.main.with_workers(self.run_)
        self.run_.start()
        self.go.setText(L('Arrêter', 'Stop'))

    def tick(self):
        r = self.run_
        if r is None:
            return
        if r.error:
            self.say.setText(r.error)
        else:
            head = L(f'{r.k + 1} sur {len(r.jobs)} · {r.now}, pas {r.t}', f'{r.k + 1} of {len(r.jobs)} · {r.now}, step {r.t}') if r.isRunning() else \
                L('Fini.', 'Done.') if r.finished else L('Arrêté ; ce qui est fait est gardé.', 'Stopped; what is done is kept.')
            self.say.setText(head + '<br>' + self.report(r.rows, r.finished and not r.isRunning()))
        if not r.isRunning():
            self.go.setText(self.GO or L('Lancer', 'Start'))
        self.confirm.setVisible(self.can_confirm())

    def running(self):
        r = self.run_
        if r is None or not r.isRunning():
            return []
        return [(TOOLS.get(self.NAME, self.NAME) + L(' : ', ': ') + str(r.now), r.t, r.ms, r.paused, lambda: setattr(r, 'paused', not r.paused), None,
                 dict(grab=self.look.newest_picture, progress=min(r.k / max(len(r.jobs), 1), 1.), slow_ok=True,
                      actions=[(L('Arrêter', 'Stop'), lambda: setattr(r, 'stop', True))]))]

    def stop_all(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            self.run_.wait(60000)
        self.look.stop()


TOOLS = {}                # kit folder name -> the name its chip shows (each kit adds its own)


def table(rows, cols):
    """A small html table: cols [(key, title)]; None shows as a dash, True and False as yes and no."""
    def cell(v):
        return '—' if v is None else (L('oui', 'yes') if v else L('non', 'no')) if isinstance(v, bool) else v
    head = ''.join(f'<th align="right">&nbsp;{t}&nbsp;</th>' for _, t in cols)
    return '<table cellspacing="0"><tr>' + head + '</tr>' + ''.join(
        '<tr>' + ''.join(f'<td align="right">&nbsp;{cell(r.get(k))}&nbsp;</td>' for k, _ in cols) + '</tr>' for r in rows) + '</table>'


def combo(items, chosen=None):
    from PySide6.QtWidgets import QComboBox
    c = QComboBox()
    for data, text in items:
        c.addItem(str(text), data)
    if chosen is not None:
        c.setCurrentIndex(max(0, c.findData(chosen)))
    return c


def spin(lo, hi, value, step=1, suffix=''):
    from PySide6.QtWidgets import QSpinBox
    s = QSpinBox()
    s.setRange(lo, hi)
    s.setSingleStep(step)
    s.setValue(value)
    if suffix:
        s.setSuffix(suffix)
    return s


def ticks(items, first=3, height=150):
    """A list of things to tick: items [(data, text)]; ticked(list) gives the data of the ticked ones."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QListWidget, QListWidgetItem
    w = QListWidget()
    for i, (data, text) in enumerate(items):
        it = QListWidgetItem(str(text))
        it.setData(Qt.ItemDataRole.UserRole, data)
        it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        it.setCheckState(Qt.CheckState.Checked if i < first else Qt.CheckState.Unchecked)
        w.addItem(it)
    w.setMaximumHeight(height)
    return w


def choose(box, code, name=None):
    """Choose `code` in a combo box, adding it at the end when it is not there (a lead, a day's world)."""
    i = box.findData(code)
    if i < 0:
        box.addItem(f'{name} ({code})' if name else str(code), code)
        i = box.count() - 1
    box.setCurrentIndex(i)
    return i


def tick_only(w, code, name=None):
    """Tick `code` alone in a list of things to tick, adding it when it is not there."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QListWidgetItem
    found = False
    for i in range(w.count()):
        it = w.item(i)
        me = it.data(Qt.ItemDataRole.UserRole) == code
        found |= me
        it.setCheckState(Qt.CheckState.Checked if me else Qt.CheckState.Unchecked)
    if not found:
        it = QListWidgetItem(f'{name} ({code})' if name else str(code))
        it.setData(Qt.ItemDataRole.UserRole, code)
        it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        it.setCheckState(Qt.CheckState.Checked)
        w.addItem(it)


def code_of(what):
    """The code a kit takes for an item of the Gliders tab: 'Y015', 'P021' or 'jour:date:numero:univers'; None."""
    if not what:
        return None
    if what[0] in ('code', 'piste'):
        return str(what[1])
    if what[0] == 'jour':
        return f'jour:{what[1]}:{int(what[2])}:{int(what[3] or 1)}'
    return None


def ticked(w):
    from PySide6.QtCore import Qt
    return [w.item(i).data(Qt.ItemDataRole.UserRole) for i in range(w.count()) if w.item(i).checkState() == Qt.CheckState.Checked]


def channels_rgba(A, gamma=1.2):
    """Any matter (C, n, n, n) as a picture, the first three channels in red, green and blue (no world needed)."""
    from .regard import level_of
    T = A.sum(axis=0)
    level = level_of(T)
    out = np.zeros(T.shape + (4,), np.uint8)
    for c in range(min(3, A.shape[0])):
        out[..., c] = np.clip(A[c] / np.maximum(T, 1e-12), 0, 1) * 255
    out[..., 3] = np.clip(T / level, 0, 1) ** gamma * 255
    return out


def wait_for(job, batch, limit=60.):
    """Wait, in a kit's thread, for something asked of a running world. Returns its result, or None."""
    t0 = time.time()
    while not job.done and time.time() - t0 < limit and not batch.stop:
        time.sleep(.05)
    return job.result if job.done and not job.error else None


def spectrum(A):
    """The size of each wave a body is made of: it sees the shape and not the place (faces joining)."""
    return np.abs(np.fft.rfftn(np.asarray(A, float), axes=(1, 2, 3)))


def shape_change(before, now):
    """How much the shape changed between two spectra, in %."""
    return 100. * float(np.linalg.norm(now - before)) / max(float(np.linalg.norm(now)), 1e-12)


def numbers(text, least=0.):
    """'0.5, 1 2' -> [0.5, 1.0, 2.0]: the numbers of a line, each once, in order of size."""
    out = set()
    for bit in str(text).replace(',', ' ').replace(';', ' ').split():
        try:
            v = float(bit)
        except ValueError:
            continue
        if v >= least:
            out.add(v)
    return sorted(out)
