"""Blend to a ball (kit 'fondu', dev kit 1.2.3, for kit 1.25.8): how far can a travelling body be pushed towards a
plain ball before it stops travelling, and does it stop suddenly or little by little?

The question came from a reader (19 December 2026): Helus's travelling body holds under noise, while a ball of the
same matter does not find that form. Noise turned out to be the wrong tool: it multiplies the matter cell by cell, an
empty cell stays empty, so the outline never changes, and the body travelled at every level tried, up to 320 %.
This tool changes the SHAPE instead.

  the body    a glider grown alone for `warm` steps in the lab's reference setting (robustesse.Setting, a cube of 32);
  the ball    a round, even ball with the same matter in each channel, the same centre (on a cell, so it has no side
              to lean to) and the same spread (the same radius of gyration);
  the blend   (1 - λ) × body + λ × ball, cell by cell: λ = 0 is the body, λ = 1 the ball; the matter of every channel
              is the same at every λ.

Each λ is run on from that step, alone, and its settled speed measured (cells per 100 steps over the second half).
« Travels » here: at least HALF the speed of λ = 0 (a PROPOSAL). After the sweep, the gap between the last λ that
travels and the first that does not is cut in two `refine` times. Then the tool says where it tips, and whether it
is sudden: the speed going from 75 % to 25 % of the body's over less than SUDDEN of λ (a PROPOSAL), or gradual.

Saved in <data folder>/fondu/<code>_NNN/: reglages.json, resultats.csv, the moments of each λ. One glider, one
setting: exploratory. Nothing here is declared alive.
"""
import copy
import json
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QThread, QTimer
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout, QWidget

try:
    from primordial.i18n import chosen as _chosen
except ImportError:
    def _chosen():
        return 'fr'


def L(fr, en):
    return fr if _chosen() == 'fr' else en


TOOL = dict(key='fondu', prise='planeur', nom=L('Fondu vers la boule', 'Blend to a ball'),
            quoi=L('Pousser un corps voyageur vers une simple boule : où cesse-t-il de voyager, d’un coup ou peu à peu ?',
                   'Push a travelling body towards a plain ball: where does it stop travelling, suddenly or little by little?'))
HALF, SUDDEN = .5, .1                                   # PROPOSALS
SERIES = [('distance', L('distance depuis le fondu (cases)', 'distance since the blend (cells)'), False),
          ('vitesse', L('vitesse (cases par 100 pas)', 'speed (cells per 100 steps)'), False)]


def ball_like(A):
    """A round, even ball with the same matter in each channel as A (C, n, n, n), centred on the cell nearest A's
    centre of matter, with the same radius of gyration (a ball of radius R has Rg² = 3R²/5). Faces join."""
    from primordial.app.regard import centre_of
    T = A.sum(axis=0)
    n = T.shape[0]
    c = np.round(centre_of(T)) % n
    r2 = np.zeros(T.shape)
    for ax in range(3):
        shape = [1, 1, 1]
        shape[ax] = n
        d = (np.arange(n) - c[ax] + n / 2) % n - n / 2
        r2 = r2 + (d ** 2).reshape(shape)
    rg2 = float((T * r2).sum() / max(float(T.sum()), 1e-12))
    inside = r2 <= 5 / 3 * rg2
    if not inside.any():
        inside = r2 == 0
    B = np.zeros_like(A, dtype=float)
    for ch in range(A.shape[0]):
        B[ch][inside] = float(A[ch].sum()) / int(inside.sum())
    return B


def blend(F, B, lam):
    return (1 - lam) * F + lam * B


def settled_speed(rows):
    """Cells per 100 steps over the second half of the path rows [step, x, y, z]."""
    if len(rows) < 3:
        return 0.
    k = len(rows) // 2
    dt = rows[-1][0] - rows[k][0]
    return float(np.linalg.norm(np.array(rows[-1][1:4]) - np.array(rows[k][1:4]))) / dt * 100 if dt > 0 else 0.


def sweep(count):
    """The λ of the first pass: `count` values from 0 to 1."""
    return [round(float(x), 4) for x in np.linspace(0, 1, max(int(count), 2))]


def tip(results, half=HALF):
    """(last λ that travels, first λ above it that does not) from results [dict(lam, vitesse)], or None when there is
    no such pair (all travel, or the body itself does not). The reference is λ = 0."""
    rs = sorted(results, key=lambda r: r['lam'])
    if not rs or rs[0]['lam'] != 0 or rs[0]['vitesse'] <= 0:
        return None
    ref = rs[0]['vitesse']
    for a, b in zip(rs, rs[1:]):
        if a['vitesse'] >= half * ref and b['vitesse'] < half * ref:
            return a['lam'], b['lam']
    return None


def reading(results, half=HALF, sudden=SUDDEN):
    """What the runs say: dict(ref, tip (lo, hi) or None, width of the fall from 75 % to 25 %, sudden, again)."""
    rs = sorted(results, key=lambda r: r['lam'])
    if not rs or rs[0]['lam'] != 0:
        return None
    ref = rs[0]['vitesse']
    out = dict(ref=ref, tip=tip(rs, half), largeur=None, soudain=None, encore=False)
    if out['tip'] is None or ref <= 0:
        return out
    lo, hi = out['tip']
    high = max((r['lam'] for r in rs if r['lam'] <= lo and r['vitesse'] >= .75 * ref), default=None)
    low = min((r['lam'] for r in rs if r['lam'] >= hi and r['vitesse'] <= .25 * ref), default=None)
    if high is not None and low is not None:
        out['largeur'] = round(low - high, 4)
        out['soudain'] = bool(low - high <= sudden)
    out['encore'] = any(r['lam'] > hi and r['vitesse'] >= half * ref for r in rs)      # it travels again further on
    return out


class Run(QThread):
    def __init__(self, code, how, folder, look):
        super().__init__()
        self.code, self.how, self.folder, self.look = code, how, folder, look
        self.stop, self.paused, self.t, self.ms, self.error = False, False, 0, None, None
        self.results, self.done_runs, self.total, self.lam, self.finished = [], 0, how['count'] + how['refine'], 0., False

    def grown(self):
        from primordial import robustesse as R, tournoi as T
        s = R.Setting(T.entry_of(self.code), 'ref')
        s.end = self.how['warm'] + self.how['steps']
        s.advance(self.how['warm'])
        return s

    def one(self, lam, d):
        from primordial.app.regard import level_of
        h = self.how
        try:
            s = copy.deepcopy(self.base)                       # the same grown body every time, without growing it again
        except Exception:
            s = self.grown()
        s.u.A[:] = blend(self.F, self.B, lam)
        start, m0, t0 = len(s.rows), float(s.u.A.sum()), time.time()
        self.lam = lam
        self.look.start(f'{self.code} · λ = {lam:.3f}', d / f'lambda_{lam:.4f}', every=50)
        while not self.stop and not s.done():
            if self.paused:
                time.sleep(.1)
                continue
            s.advance(s.t / s.F + 5)
            self.t, self.ms = s.t, (time.time() - t0) * 1000 / max(s.t - h['warm'] * s.F, 1)
            rows = s.rows[start - 1:]
            if len(rows) > 1 and s.t % 10 == 0:
                gone = float(np.linalg.norm(np.array(rows[-1][1:4]) - np.array(rows[0][1:4])))
                self.look.feed(s.t, rgba=s.u.rgba(level_of(s.u.A.sum(0)), show=self.look.view()),
                               measures=dict(distance=round(gone, 3), vitesse=round(settled_speed(rows), 3)))
        if self.stop:
            return None
        rows = s.rows[start - 1:]
        return dict(lam=lam, vitesse=round(settled_speed(rows), 4), distance=round(float(np.linalg.norm(np.array(rows[-1][1:4]) - np.array(rows[0][1:4]))), 3),
                    derive=abs(float(s.u.A.sum()) / m0 - 1))

    def write(self, d):
        rs = sorted(self.results, key=lambda r: r['lam'])
        ref = rs[0]['vitesse'] if rs and rs[0]['lam'] == 0 else 0.
        (d / 'resultats.csv').write_text('lambda,vitesse_cases_par_100_pas,part_de_la_vitesse_du_corps,distance,derive_matiere\n' + ''.join(
            f"{r['lam']},{r['vitesse']},{(r['vitesse'] / ref if ref > 0 else 0):.4f},{r['distance']},{r['derive']:.2e}\n" for r in rs), encoding='utf-8')

    def run(self):
        try:
            h = self.how
            k = 1
            while (self.folder / f'{self.code}_{k:03d}').exists():
                k += 1
            d = self.folder / f'{self.code}_{k:03d}'
            d.mkdir(parents=True)
            self.where = d
            (d / 'reglages.json').write_text(json.dumps(dict(format='fondu/1', code=self.code, HALF=HALF, SUDDEN=SUDDEN, **h), ensure_ascii=False, indent=1), encoding='utf-8')
            self.base = self.grown()
            self.F = np.array(self.base.u.A, float)
            self.B = ball_like(self.F)
            todo = sweep(h['count'])
            left = h['refine']
            while todo and not self.stop:
                r = self.one(todo.pop(0), d)
                if r is None:
                    break
                self.results.append(r)
                self.done_runs += 1
                self.write(d)
                if not todo and left > 0:                       # the sweep is done: cut the tipping gap in two
                    gap = tip(self.results)
                    if gap is None:
                        break
                    todo.append(round((gap[0] + gap[1]) / 2, 5))
                    left -= 1
            self.total = self.done_runs if not self.stop else self.total
            self.finished = not self.stop
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'


def say(results, name):
    """The reading in sentences."""
    v = reading(results)
    if v is None:
        return ''
    if v['ref'] <= 0:
        return L(f'{name} ne voyage pas ici : rien à faire basculer.', f'{name} does not travel here: nothing to tip.')
    if v['tip'] is None:
        return L(f'Toutes les valeurs essayées voyagent encore (au moins la moitié de la vitesse du corps, {v["ref"]:.2f}).',
                 f'Every value tried still travels (at least half the body\'s speed, {v["ref"]:.2f}).')
    lo, hi = v['tip']
    text = L(f'<b>Il cesse de voyager entre λ = {lo:.3f} et λ = {hi:.3f}</b> (vitesse du corps : {v["ref"]:.2f} cases par 100 pas).',
             f'<b>It stops travelling between λ = {lo:.3f} and λ = {hi:.3f}</b> (the body\'s speed: {v["ref"]:.2f} cells per 100 steps).')
    if v['largeur'] is not None:
        text += ' ' + (L(f'D’un coup : de 75 % à 25 % de sa vitesse en {v["largeur"]:.3f} de λ.', f'Suddenly: from 75 % to 25 % of its speed within {v["largeur"]:.3f} of λ.') if v['soudain'] else
                       L(f'Peu à peu : de 75 % à 25 % de sa vitesse sur {v["largeur"]:.3f} de λ.', f'Little by little: from 75 % to 25 % of its speed over {v["largeur"]:.3f} of λ.'))
    if hi >= 1.:
        text += ' ' + L('Seule la boule pure reste immobile : elle est exactement symétrique et le moteur n’a pas de hasard, elle n’a donc aucun '
                        'côté où pencher. La moindre trace du corps ramène le voyage : ce n’est pas un seuil, c’est une symétrie.',
                        'Only the pure ball stays still: it is exactly symmetric and the engine has no chance in it, so it has no side to '
                        'lean to. The least trace of the body brings the travel back: this is not a threshold, it is a symmetry.')
    if v['encore']:
        text += ' ' + L('Mais il voyage de nouveau plus loin : la bascule n’est pas simple.', 'But it travels again further on: the tipping is not simple.')
    return text


class Panel(QWidget):
    def __init__(self, main):
        super().__init__()
        from primordial.app.regard import Regard
        from primordial.espace_ouvert import gliders
        self.main, self.run_ = main, None
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        note = QLabel(L('<b>Fondu vers la boule</b><br>Le corps voyageur est mélangé, case par case, à une boule ronde de la même matière : '
                        'λ = 0 est le corps, λ = 1 la boule. Chaque mélange continue seul et sa vitesse est mesurée. Où cesse-t-il de '
                        'voyager, d’un coup ou peu à peu ? Le bruit ne pouvait pas le dire (il ne change pas le contour). Exploratoire.',
                        '<b>Blend to a ball</b><br>The travelling body is mixed, cell by cell, with a round ball of the same matter: '
                        'λ = 0 is the body, λ = 1 the ball. Each mix runs on alone and its speed is measured. Where does it stop '
                        'travelling, suddenly or little by little? Noise could not tell (it does not change the outline). Exploratory.'))
        note.setWordWrap(True)
        left.addWidget(note)
        self.glider = QComboBox()
        for code, name in gliders():
            self.glider.addItem(f'{name} ({code})', code)
        self.count, self.refine, self.steps, self.warm = QSpinBox(), QSpinBox(), QSpinBox(), QSpinBox()
        self.count.setRange(2, 101)
        self.count.setValue(11)
        self.refine.setRange(0, 12)
        self.refine.setValue(3)
        self.steps.setRange(100, 20000)
        self.steps.setSingleStep(100)
        self.steps.setValue(600)
        self.warm.setRange(0, 5000)
        self.warm.setSingleStep(50)
        self.warm.setValue(300)
        for label, w in ((L('Le planeur', 'The glider'), self.glider), (L('Valeurs de λ, de 0 à 1', 'Values of λ, from 0 to 1'), self.count),
                         (L('Puis resserrer autour de la bascule (fois)', 'Then close in on the tipping (times)'), self.refine),
                         (L('Il grandit seul pendant (pas)', 'It grows alone for (steps)'), self.warm), (L('Chaque mélange court (pas)', 'Each mix runs for (steps)'), self.steps)):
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
        folder = Path(self.main.data_folder()) / 'fondu'
        folder.mkdir(parents=True, exist_ok=True)
        how = dict(count=self.count.value(), refine=self.refine.value(), steps=self.steps.value(), warm=self.warm.value())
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
        elif r.results:
            rs = sorted(r.results, key=lambda x: x['lam'])
            ref = rs[0]['vitesse'] if rs[0]['lam'] == 0 else 0.
            lines = [f"λ = {x['lam']:.3f} : {x['vitesse']:.2f}" + (f" ({100 * x['vitesse'] / ref:.0f} %)" if ref > 0 else '') for x in rs]
            self.say.setText(L('Vitesse établie, cases par 100 pas (et part de celle du corps) :<br>', 'Settled speed, cells per 100 steps (and share of the body\'s):<br>')
                             + '<br>'.join(lines) + ('<br>' + say(r.results, r.code) if not r.isRunning() else ''))
        if not r.isRunning():
            self.go.setText(L('Lancer', 'Start'))

    def running(self):
        r = self.run_
        if r is None or not r.isRunning():
            return []
        done = (r.done_runs + min(1., max(0., (r.t - r.how['warm']) / max(r.how['steps'], 1)))) / max(r.total, 1)
        return [(L('Fondu : ', 'Blend: ') + f'{r.code} · λ = {r.lam:.3f}', r.t, r.ms, r.paused, lambda: setattr(r, 'paused', not r.paused), None,
                 dict(grab=self.look.newest_picture, progress=min(done, 1.), actions=[(L('Arrêter', 'Stop'), lambda: setattr(r, 'stop', True))]))]

    def stop_all(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            self.run_.wait(30000)
        self.look.stop()


def make(main):
    return Panel(main)
