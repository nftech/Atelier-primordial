"""Bodies of the live world (kit 'corps_vivant', dev kit 1.2.2, for kit 1.25.6): the second worked example of the
build-on-top guide (devkit/BUILD_ON_TOP.md, step 2). A tool that watches a world already running, without stepping it.

Every few seconds it asks the live world, between two of its steps (stepper.ask: also while paused), for its bodies:
the connected pieces of matter above a threshold (corps.label, walls wrapping). For each: its size, and whether it is
**hollow**: a closed shell with less matter inside than in its wall, found by filling the body's holes
(scipy.ndimage.binary_fill_holes) and comparing. A hollow body is a candidate vesicle, a PROPOSAL of a word, not a
finding: the thresholds below are proposals too. A change in the number of bodies or of hollow ones, once it has held
for three looks, is marked in purple (a split, a merger, a vesicle that forms or bursts) and the strip's chip turns
purple. The 3D view is the Atelier's Regard, coloured as the live world is; « Only the hollow ones » fades the rest.

Saved in <data folder>/corps_vivant/: serie.csv, evenements.txt, the kept moments. Nothing here is declared alive.
"""
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QCheckBox, QDoubleSpinBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

try:
    from primordial.i18n import chosen as _chosen
except ImportError:
    def _chosen():
        return 'fr'


def L(fr, en):
    return fr if _chosen() == 'fr' else en


TOOL = dict(key='corps_vivant', nom=L('Corps du monde vivant', 'Bodies of the live world'),
            quoi=L('Compte les corps du monde vivant, repère les creux (des vésicules ?), les divisions et les fusions',
                   'Counts the live world\'s bodies, spots the hollow ones (vesicles?), splits and mergers'))
MIN_CELLS = 30            # PROPOSAL: a body has at least this many cells
HOLLOW = .15              # PROPOSAL: hollow when the filled holes add at least this share to its cells
SERIES = [('corps', L('corps', 'bodies'), False), ('creux', L('corps creux (vésicules ?)', 'hollow bodies (vesicles?)'), False),
          ('plus_grand', L('le plus grand (cases)', 'the largest (cells)'), False),
          ('taille_moyenne', L('taille moyenne (cases)', 'mean size (cells)'), False)]


def bodies(T, thr=.1, min_cells=MIN_CELLS, hollow=HOLLOW):
    """The bodies of a matter field T (n, n, n): (labels, list of dict(label, cells, holes, hollow)). Labels follow
    corps.label (walls wrapping); holes are the cells a filled body gains (its closed cavities)."""
    from scipy import ndimage
    from primordial import corps
    occ = T > thr * float(T.max()) if T.max() > 0 else np.zeros(T.shape, bool)
    lab = corps.label(occ)
    out = []
    for k, sl in enumerate(ndimage.find_objects(lab), start=1):
        if sl is None:
            continue
        piece = lab[sl] == k
        cells = int(piece.sum())
        if cells < min_cells:
            continue
        holes = int(ndimage.binary_fill_holes(piece).sum()) - cells
        out.append(dict(label=k, cells=cells, holes=holes, hollow=holes >= hollow * cells))
    return lab, out


def summary(found):
    sizes = [b['cells'] for b in found]
    return dict(corps=len(found), creux=sum(b['hollow'] for b in found), plus_grand=max(sizes) if sizes else 0,
                taille_moyenne=round(float(np.mean(sizes)), 1) if sizes else 0.)


class Held:
    """A number said once it has held for `hold` looks in a row (a body flickering round the threshold is no event)."""

    def __init__(self, hold=3):
        self.hold, self.said, self.maybe, self.streak = hold, None, None, 0

    def tell(self, n):
        before = self.said
        if self.said is None:
            self.said = n
        elif n != self.said:
            self.streak = self.streak + 1 if n == self.maybe else 1
            self.maybe = n
            if self.streak >= self.hold:
                self.said, self.maybe, self.streak = n, None, 0
        else:
            self.maybe, self.streak = None, 0
        return (self.said if before is None else before), self.said


def events(held, m):
    out = []
    for key, fr, en in (('corps', 'corps', 'bodies'), ('creux', 'corps creux', 'hollow bodies')):
        a, b = held[key].tell(m[key])
        if a != b:
            out.append(L(f'{a} → {b} {fr}', f'{a} → {b} {en}'))
    return out


def ask_bodies(only_hollow, show='especes'):
    """The job given to the live world: its picture and its bodies, computed between two of its steps."""
    def fn(u):
        from primordial.app.regard import level_of
        T = u.A.sum(0)
        lab, found = bodies(T)
        rgba = u.rgba(level_of(T), 1.2, show)
        if only_hollow:
            keep = np.isin(lab, [b['label'] for b in found if b['hollow']])
            rgba = rgba.copy()
            rgba[~keep, 3] = (rgba[~keep, 3] * .12).astype(np.uint8)
        return dict(rgba=rgba, pas=int(u.tick), mesures=summary(found))
    return fn


class Panel(QWidget):
    def __init__(self, main):
        super().__init__()
        from primordial.app.regard import Regard
        self.main, self.job, self.on, self.last, self.t0 = main, None, False, None, 0.
        self.held = dict(corps=Held(), creux=Held())
        self.csv, self.folder_now, self.state = None, None, None
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        note = QLabel(L('<b>Corps du monde vivant</b><br>Regarde le monde vivant sans le faire tourner : ses corps, les creux '
                        '(une coque fermée, moins de matière dedans : des vésicules ?), les divisions et les fusions. Les seuils '
                        'sont des propositions. Exemple du kit de développement : devkit/BUILD_ON_TOP.md, étape 2.',
                        '<b>Bodies of the live world</b><br>Watches the live world without stepping it: its bodies, the hollow '
                        'ones (a closed shell, less matter inside: vesicles?), splits and mergers. The thresholds are proposals. '
                        'A dev kit example: devkit/BUILD_ON_TOP.md, step 2.'))
        note.setWordWrap(True)
        left.addWidget(note)
        self.every = QDoubleSpinBox()
        self.every.setRange(.5, 60.)
        self.every.setValue(2.)
        self.every.setSuffix(' s')
        left.addWidget(QLabel(L('Regarder toutes les', 'Look every')))
        left.addWidget(self.every)
        self.only = QCheckBox(L('Seulement les creux (les autres pâlis)', 'Only the hollow ones (the rest faded)'))
        left.addWidget(self.only)
        self.go = QPushButton(L('Regarder', 'Watch'))
        self.go.clicked.connect(self.toggle)
        left.addWidget(self.go)
        self.say = QLabel(L('Ouvrez le monde vivant, puis Regarder.', 'Open the live world, then Watch.'))
        self.say.setWordWrap(True)
        left.addWidget(self.say)
        left.addStretch(1)
        box = QWidget()
        box.setLayout(left)
        box.setMaximumWidth(360)
        lay.addWidget(box)
        self.look = Regard()
        self.look.set_series(SERIES)
        lay.addWidget(self.look, 1)
        self.timer = QTimer(self, interval=200)
        self.timer.timeout.connect(self.tick)
        self.timer.start()

    def stepper(self):
        live = self.main.live() if hasattr(self.main, 'live') else None
        st = getattr(live, 'stepper', None)
        return st if st is not None and st.isRunning() else None

    def toggle(self):
        if self.on:
            self.on = False
            self.go.setText(L('Regarder', 'Watch'))
            if self.csv:
                self.csv.close()
                self.csv = None
            return
        st = self.stepper()
        if st is None:
            self.say.setText(L('Le monde vivant ne tourne pas : ouvrez-le d\'abord (onglet Monde vivant).',
                               'The live world is not running: open it first (Live world tab).'))
            return
        base = Path(self.main.data_folder()) / 'corps_vivant'
        k = 1
        while (base / f'regard_{k:03d}').exists():
            k += 1
        self.folder_now = base / f'regard_{k:03d}'
        self.folder_now.mkdir(parents=True)
        self.look.start(L('Corps de ', 'Bodies of ') + str(getattr(st, 'name', '')), self.folder_now, every=1)
        self.csv = open(self.folder_now / 'serie.csv', 'w', encoding='utf-8')
        self.csv.write('pas,' + ','.join(k for k, _, _ in SERIES) + '\n')
        self.held = dict(corps=Held(), creux=Held())
        self.on, self.t0 = True, 0.
        self.go.setText(L('Arrêter de regarder', 'Stop watching'))

    def tick(self):
        if not self.on:
            return
        if self.job is not None:
            if not self.job.done:
                return
            job, self.job = self.job, None
            res = job.result or {}
            if job.error or 'mesures' not in res:
                self.say.setText(job.error or L('pas de réponse', 'no answer'))
                return
            t, m = res['pas'], res['mesures']
            happened = events(self.held, m)
            self.look.feed(t, rgba=res['rgba'], measures=m, events=happened)
            self.csv.write(f'{t},' + ','.join(str(m[k]) for k, _, _ in SERIES) + '\n')
            self.csv.flush()
            if happened:
                with open(self.folder_now / 'evenements.txt', 'a', encoding='utf-8') as f:
                    f.write(''.join(f'{t}\t{e}\n' for e in happened))
            self.last = (t, m)
            self.say.setText(L(f"pas {t} · {m['corps']} corps, dont {m['creux']} creux · le plus grand {m['plus_grand']} cases",
                               f"step {t} · {m['corps']} bodies, {m['creux']} hollow · the largest {m['plus_grand']} cells"))
            return
        if time.time() - self.t0 < self.every.value():
            return
        st = self.stepper()
        if st is None:
            self.say.setText(L('Le monde vivant s\'est arrêté.', 'The live world stopped.'))
            self.toggle()
            return
        self.t0 = time.time()
        self.job = st.ask(ask_bodies(self.only.isChecked(), self.look.view()), L('corps', 'bodies'))

    def running(self):
        if not self.on or self.last is None:
            return []
        t, m = self.last
        seen = self.look.spotted()
        return [(L('Corps : ', 'Bodies: ') + f"{m['corps']} ({m['creux']} " + L('creux', 'hollow') + ')' + (f' · {seen}' if seen else ''),
                 t, None, False, None, None, dict(state='interesting' if seen else None, slow_ok=True,
                                                   actions=[(L('Arrêter de regarder', 'Stop watching'), self.toggle)]))]

    def stop_all(self):
        self.on = False
        if self.csv:
            self.csv.close()
            self.csv = None
        self.look.stop()


def make(main):
    return Panel(main)
