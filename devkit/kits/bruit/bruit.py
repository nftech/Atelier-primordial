"""Noise and speed (kit 'bruit', dev kit 1.2.2, for kit 1.25.7): does a shaken glider travel faster?

Noise is not part of the engine: no simulation uses it. It is a test, added once to a body. Seb saw bodies travel a
bit faster with random noise in all channels; an exploratory run on Helus violacula's body (19 December 2026, Study
9's code, 2 runs a level) went about half again as far with 20 to 40 % noise as with 2 %. This kit asks it cleanly:

  the same glider, in the same position, grown alone for `warm` steps in the lab's reference setting (a cube of 32),
  then run on: once untouched (the reference), then `draws` times with noise added at that step, each draw from its
  own seed. The noise is Study 9's: each cell's matter times (1 + noise × a normal draw), never below 0, the matter
  of each channel brought back to what it was. An empty cell stays empty: the outline does not change. « In » chooses
  the channels that get it: all, or one, to see which carries the effect.

Shown: the settled speed of each run (cells per 100 steps, over the second half of the run after the noise) beside
the reference's, and the run in 3D. Saved in <data folder>/bruit/: resultats.csv, reglages.json, the kept moments.
Exploratory: twenty draws say more than two; nothing here is a result until the lab checks it, and nothing is
declared alive.
"""
import json
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QThread, QTimer
from PySide6.QtWidgets import QComboBox, QDoubleSpinBox, QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout, QWidget

try:
    from primordial.i18n import chosen as _chosen
except ImportError:
    def _chosen():
        return 'fr'


def L(fr, en):
    return fr if _chosen() == 'fr' else en


TOOL = dict(key='bruit', prise='planeur', nom=L('Bruit et vitesse', 'Noise and speed'),
            quoi=L('Un planeur secoué va-t-il plus vite ? Le même corps, sans bruit puis avec, plusieurs tirages',
                   'Does a shaken glider travel faster? The same body, without noise then with it, several draws'))
SERIES = [('distance', L('distance depuis le bruit (cases)', 'distance since the noise (cells)'), False),
          ('vitesse', L('vitesse (cases par 100 pas)', 'speed (cells per 100 steps)'), False), ('matiere', L('matière', 'matter'), False)]


def shake(A, noise, rng, channels=None):
    """Study 9's noise on the matter A (C, n, n, n), in place of nothing: returns a new array. Each cell times
    (1 + noise × normal), clipped at 0, each channel's matter kept; only the `channels` given (None: all)."""
    B = np.array(A, float)
    for c in (range(B.shape[0]) if channels is None else channels):
        before = B[c].sum()
        b = np.clip(B[c] * (1 + noise * rng.standard_normal(B[c].shape)), 0, None)
        B[c] = b * (before / max(b.sum(), 1e-12))
    return B


def settled_speed(rows):
    """Cells per 100 steps over the second half of the path rows [step, x, y, z]."""
    if len(rows) < 3:
        return 0.
    k = len(rows) // 2
    p0, p1 = np.array(rows[k][1:4]), np.array(rows[-1][1:4])
    dt = rows[-1][0] - rows[k][0]
    return float(np.linalg.norm(p1 - p0)) / dt * 100 if dt > 0 else 0.


class Run(QThread):
    def __init__(self, code, how, folder, look):
        super().__init__()
        self.code, self.how, self.folder, self.look = code, how, folder, look
        self.stop, self.paused, self.t, self.ms, self.error = False, False, 0, None, None
        self.results, self.draw, self.total = [], 0, how['draws'] + 1

    def one(self, draw, d):
        """Draw 0 is the reference (no noise). Returns the row of results."""
        from primordial import robustesse as R, tournoi as T
        from primordial.app.regard import level_of
        h = self.how
        s = R.Setting(T.entry_of(self.code), 'ref')
        s.end = h['warm'] + h['steps']
        s.advance(h['warm'])                                       # the same growth every time: the engine has no chance in it
        if draw:
            s.u.A[:] = shake(s.u.A, h['noise'], np.random.default_rng(1000 + draw), h['channels'])
        start, m0, t0 = len(s.rows), float(s.u.A.sum()), time.time()
        name = L('référence, sans bruit', 'reference, no noise') if not draw else L(f'tirage {draw}', f'draw {draw}')
        self.look.start(f'{self.code} · {name}', d / f'tirage_{draw:02d}', every=100)
        while not self.stop and not s.done():
            if self.paused:
                time.sleep(.1)
                continue
            s.advance(s.t / s.F + 5)
            self.t, self.ms = s.t, (time.time() - t0) * 1000 / max(s.t - h['warm'] * s.F, 1)
            rows = s.rows[start - 1:]
            if len(rows) > 1:
                gone = float(np.linalg.norm(np.array(rows[-1][1:4]) - np.array(rows[0][1:4])))
                self.look.feed(s.t, rgba=s.u.rgba(level_of(s.u.A.sum(0)), show=self.look.view()),
                               measures=dict(distance=round(gone, 3), vitesse=round(settled_speed(rows), 3), matiere=float(s.u.A.sum())))
        rows = s.rows[start - 1:]
        return dict(tirage=draw, vitesse=round(settled_speed(rows), 4), distance=round(float(np.linalg.norm(np.array(rows[-1][1:4]) - np.array(rows[0][1:4]))), 3) if len(rows) > 1 else 0.,
                    derive=abs(float(s.u.A.sum()) / m0 - 1), fini=bool(s.done()))

    def run(self):
        try:
            k = 1
            while (self.folder / f'{self.code}_{k:03d}').exists():
                k += 1
            d = self.folder / f'{self.code}_{k:03d}'
            d.mkdir(parents=True)
            (d / 'reglages.json').write_text(json.dumps(dict(format='bruit/1', code=self.code, **{k: v for k, v in self.how.items()}),
                                                        ensure_ascii=False, indent=1), encoding='utf-8')
            with open(d / 'resultats.csv', 'w', encoding='utf-8') as f:
                f.write('tirage,vitesse_cases_par_100_pas,distance,derive_matiere,fini\n')
                for draw in range(self.total):
                    if self.stop:
                        break
                    self.draw = draw
                    r = self.one(draw, d)
                    if r['fini']:
                        self.results.append(r)
                        f.write(f"{r['tirage']},{r['vitesse']},{r['distance']},{r['derive']:.2e},{r['fini']}\n")
                        f.flush()
            self.folder_done = d
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'


def verdict(results):
    """What the runs say, in numbers: the reference's speed, the draws' mean and spread, how many were faster."""
    ref = next((r['vitesse'] for r in results if r['tirage'] == 0), None)
    draws = [r['vitesse'] for r in results if r['tirage']]
    if ref is None or not draws:
        return None
    return dict(reference=ref, moyenne=float(np.mean(draws)), ecart=float(np.std(draws)), plus_vite=int(sum(v > ref for v in draws)), tirages=len(draws),
                rapport=float(np.mean(draws)) / ref if ref > 0 else None)


class Panel(QWidget):
    def __init__(self, main):
        super().__init__()
        from primordial.app.regard import Regard
        from primordial.espace_ouvert import gliders
        self.main, self.run_ = main, None
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        note = QLabel(L('<b>Bruit et vitesse</b><br>Le bruit n’est pas dans le moteur : c’est un test. Le même planeur, grandi seul, '
                        'continue une fois tel quel (la référence), puis plusieurs fois avec du bruit ajouté une seule fois. Une case '
                        'vide reste vide : le contour ne change pas. Exploratoire.',
                        '<b>Noise and speed</b><br>Noise is not in the engine: it is a test. The same glider, grown alone, runs on '
                        'once as it is (the reference), then several times with noise added once. An empty cell stays empty: the '
                        'outline does not change. Exploratory.'))
        note.setWordWrap(True)
        left.addWidget(note)
        self.glider = QComboBox()
        for code, name in gliders():
            self.glider.addItem(f'{name} ({code})', code)
        self.noise = QDoubleSpinBox()
        self.noise.setRange(0., 1000.)
        self.noise.setValue(20.)
        self.noise.setSuffix(' %')
        self.where = QComboBox()
        self.where.addItem(L('tous les canaux', 'all the channels'), None)
        for c in range(3):
            self.where.addItem(L(f'le canal {c + 1} seulement', f'channel {c + 1} only'), [c])
        self.draws, self.steps, self.warm = QSpinBox(), QSpinBox(), QSpinBox()
        self.draws.setRange(1, 200)
        self.draws.setValue(6)
        self.steps.setRange(100, 20000)
        self.steps.setSingleStep(100)
        self.steps.setValue(600)
        self.warm.setRange(0, 5000)
        self.warm.setSingleStep(50)
        self.warm.setValue(300)
        for label, w in ((L('Le planeur', 'The glider'), self.glider), (L('Bruit', 'Noise'), self.noise), (L('Dans', 'In'), self.where),
                         (L('Tirages', 'Draws'), self.draws), (L('Il grandit seul pendant (pas)', 'It grows alone for (steps)'), self.warm),
                         (L('Puis il court (pas)', 'Then it runs for (steps)'), self.steps)):
            left.addWidget(QLabel(label))
            left.addWidget(w)
        self.go = QPushButton(L('Lancer', 'Start'))
        self.go.clicked.connect(self.toggle)
        left.addWidget(self.go)
        self.say = QLabel()
        self.say.setWordWrap(True)
        left.addWidget(self.say)
        left.addStretch(1)
        box = QWidget()
        box.setLayout(left)
        box.setMaximumWidth(380)
        lay.addWidget(box)
        self.look = Regard()
        self.look.set_series(SERIES)
        self.look.start(L('Choisissez un planeur, puis Lancer.', 'Choose a glider, then Start.'))
        lay.addWidget(self.look, 1)
        self.timer = QTimer(self, interval=500)
        self.timer.timeout.connect(self.tick)
        self.timer.start()

    def toggle(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            return
        folder = Path(self.main.data_folder()) / 'bruit'
        folder.mkdir(parents=True, exist_ok=True)
        how = dict(noise=self.noise.value() / 100, channels=self.where.currentData(), draws=self.draws.value(), steps=self.steps.value(), warm=self.warm.value())
        self.run_ = Run(self.glider.currentData(), how, folder, self.look)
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
            lines = [L(f"référence : {x['vitesse']:.3f}", f"reference: {x['vitesse']:.3f}") if not x['tirage'] else L(f"tirage {x['tirage']} : {x['vitesse']:.3f}", f"draw {x['tirage']}: {x['vitesse']:.3f}")
                     for x in r.results]
            v = verdict(r.results)
            if v:
                lines.append(L(f"<b>{v['plus_vite']} sur {v['tirages']} plus vite que la référence</b> ; moyenne {v['moyenne']:.3f} ± {v['ecart']:.3f}"
                               + (f", soit × {v['rapport']:.2f}" if v['rapport'] else ''),
                               f"<b>{v['plus_vite']} of {v['tirages']} faster than the reference</b>; mean {v['moyenne']:.3f} ± {v['ecart']:.3f}"
                               + (f", × {v['rapport']:.2f}" if v['rapport'] else '')))
            self.say.setText(L('Vitesse établie, en cases par 100 pas :<br>', 'Settled speed, in cells per 100 steps:<br>') + '<br>'.join(lines))
        if not r.isRunning():
            self.go.setText(L('Lancer', 'Start'))

    def running(self):
        r = self.run_
        if r is None or not r.isRunning():
            return []
        done = (r.draw + min(1., max(0., (r.t - r.how['warm']) / max(r.how['steps'], 1)))) / r.total
        return [(L('Bruit : ', 'Noise: ') + f'{r.code} · {r.draw} / {r.total - 1}', r.t, r.ms, r.paused, lambda: setattr(r, 'paused', not r.paused), None,
                 dict(grab=self.look.newest_picture, progress=min(done, 1.), actions=[(L('Arrêter', 'Stop'), lambda: setattr(r, 'stop', True))]))]

    def stop_all(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            self.run_.wait(30000)
        self.look.stop()


def make(main):
    return Panel(main)
