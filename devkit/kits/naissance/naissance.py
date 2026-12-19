"""Birth clock (kit 'naissance', dev kit 1.2.3, for kit 1.25.8): from the starting ball to the travelling body, how
many steps does it take, species by species?

Seb's eye says about 60 steps, with no noise, and that the body runs slowly while the shape takes its place. This
tool puts clocks on it. First run, 19 December 2026 (400 steps, the first five gliders of the list): the calm at about
step 55, take-off at 60 and 65 for the two fastest, 120 for a third; two of the five did not travel in 400 steps. Each glider ticked starts from its own ball, in the lab's reference setting
(robustesse.Setting, a cube of 32: the ball, the seed and the rules of the tournament), and every 5 steps two things
are measured:

  the shape   how much the shape changed in 5 steps, in %. It is measured on the body's spectrum (the size of each
              wave it is made of), which does not see WHERE the body is: travelling, even by a fraction of a cell,
              does not count as a change of shape;
  the speed   cells per 100 steps, over the last 10 steps.

From them, three times (PROPOSALS of tests):
  the calm       the ball has relaxed: the first step at which the shape stops changing less and less (the first
                 low point of that curve). A travelling body does not then keep a fixed shape: it goes on changing
                 as it travels (its level at the end of the run is given too), so there is no « shape taken for good »;
  take-off       the first step from which the body travels (TRAVEL, 0.5 cell per 100 steps, or more), for good;
  speed settled  the first step from which the speed stays at SHARE (80 %) or more of its settled value (the mean
                 over the last third), for good.
And the settled speed itself. A body that does not travel has no take-off and no speed clock.

Saved in <data folder>/naissance/<run>/: reglages.json, a csv per glider, naissances.csv, the moments.
One ball, one seed a species: the time of this birth, not of every birth. Nothing here is declared alive.
"""
import json
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QThread, QTimer, Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton, QSpinBox, QVBoxLayout, QWidget

try:
    from primordial.i18n import chosen as _chosen
except ImportError:
    def _chosen():
        return 'fr'


def L(fr, en):
    return fr if _chosen() == 'fr' else en


TOOL = dict(key='naissance', prise='planeur', nom=L('Horloge des naissances', 'Birth clock'),
            quoi=L('De la boule de départ au corps qui voyage : en combien de pas la forme se prend, puis la vitesse, espèce par espèce',
                   'From the starting ball to the travelling body: how many steps for the shape, then for the speed, species by species'))
SHARE, TRAVEL, LOOK = .8, .5, 5                # PROPOSALS (and a look every 5 steps)
SERIES = [('forme', L('la forme change (% de la matière en 5 pas)', 'the shape changes (% of the matter in 5 steps)'), False),
          ('vitesse', L('vitesse (cases par 100 pas)', 'speed (cells per 100 steps)'), False)]


def spectrum(A):
    """The size of each wave the body is made of, channel by channel. Moving the body round its cube (faces joining)
    changes only the phases, never these sizes: the spectrum sees the shape and not the place."""
    return np.abs(np.fft.rfftn(np.asarray(A, float), axes=(1, 2, 3)))


def shape_change(before, now):
    """How much the shape changed between two spectra, in % (the size of the difference over the size of the shape)."""
    return 100. * float(np.linalg.norm(now - before)) / max(float(np.linalg.norm(now)), 1e-12)


def smooth(values, w=3):
    """Running median over w looks (a single odd look does not set a clock)."""
    v = np.asarray(values, float)
    if len(v) < w:
        return v
    pad = np.concatenate([[v[0]] * (w // 2), v, [v[-1]] * (w // 2)])
    return np.array([np.median(pad[i:i + w]) for i in range(len(v))])


def first_low(values, steps):
    """The step of the first low point of a series (it stops falling), or None when it falls to the end."""
    v = smooth(values)
    for i in range(1, len(v) - 1):
        if v[i] <= v[i - 1] and v[i] <= v[i + 1]:
            return steps[i]
    return None


def for_good(ok, steps):
    """The first step from which `ok` stays true to the end (None when it is not true at the end)."""
    ok = list(ok)
    if not ok or not ok[-1]:
        return None
    i = len(ok) - 1
    while i > 0 and ok[i - 1]:
        i -= 1
    return steps[i]


def clocks(steps, shape, speed):
    """dict(accalmie, decollage, vitesse_etablie, vitesse, niveau_forme, voyage) from the three series (same length)."""
    k = max(1, len(steps) // 3)
    floor = float(np.median(shape[-k:]))
    v_end = float(np.mean(speed[-k:]))
    travels = v_end >= TRAVEL
    return dict(accalmie=first_low(shape, steps),
                decollage=for_good(smooth(speed) >= TRAVEL, steps) if travels else None,
                vitesse_etablie=for_good(smooth(speed) >= SHARE * v_end, steps) if travels else None,
                vitesse=round(v_end, 3), niveau_forme=round(floor, 3), voyage=bool(travels))


class Run(QThread):
    def __init__(self, codes, how, folder, look):
        super().__init__()
        self.codes, self.how, self.folder, self.look = codes, how, folder, look
        self.stop, self.paused, self.t, self.ms, self.error = False, False, 0, None, None
        self.results, self.k, self.now, self.finished = [], 0, '', False

    def one(self, code, d):
        from primordial import robustesse as R, tournoi as T
        from primordial.app.regard import level_of
        s = R.Setting(T.entry_of(code), 'ref')
        s.end = self.how['steps']
        self.now = code
        self.look.start(L(f'{code}, depuis sa boule de départ', f'{code}, from its starting ball'), d / code, every=LOOK)
        steps, shape, speed = [], [], []
        before, t0 = spectrum(s.u.A), time.time()
        with open(d / f'{code}.csv', 'w', encoding='utf-8') as f:
            f.write('pas,forme_pct_en_5_pas,vitesse_cases_par_100_pas,x,y,z\n')
            while not self.stop and not s.done():
                if self.paused:
                    time.sleep(.1)
                    continue
                s.advance(s.t + LOOK)
                self.t, self.ms = s.t, (time.time() - t0) * 1000 / max(s.t, 1)
                now = spectrum(s.u.A)
                rows = s.rows
                back = rows[-3] if len(rows) >= 3 else rows[0]
                dt = rows[-1][0] - back[0]
                v = float(np.linalg.norm(np.array(rows[-1][1:4]) - np.array(back[1:4]))) / dt * 100 if dt > 0 else 0.
                steps.append(s.t)
                shape.append(shape_change(before, now))
                speed.append(v)
                before = now
                f.write(f'{s.t},{shape[-1]:.4f},{v:.4f},{rows[-1][1]},{rows[-1][2]},{rows[-1][3]}\n')
                self.look.feed(s.t, rgba=s.u.rgba(level_of(s.u.A.sum(0)), show=self.look.view()), measures=dict(forme=round(shape[-1], 3), vitesse=round(v, 3)))
        if self.stop or len(steps) < 6:
            return None
        return dict(code=code, **clocks(steps, np.array(shape), np.array(speed)))

    def run(self):
        try:
            k = 1
            while (self.folder / f'horloge_{k:03d}').exists():
                k += 1
            d = self.folder / f'horloge_{k:03d}'
            d.mkdir(parents=True)
            self.where = d
            (d / 'reglages.json').write_text(json.dumps(dict(format='naissance/1', codes=self.codes, SHARE=SHARE, TRAVEL=TRAVEL, **self.how),
                                                        ensure_ascii=False, indent=1), encoding='utf-8')
            cols = ['code', 'accalmie', 'decollage', 'vitesse_etablie', 'vitesse', 'niveau_forme', 'voyage']
            for i, code in enumerate(self.codes):
                if self.stop:
                    break
                self.k = i
                r = self.one(code, d)
                if r is None:
                    break
                self.results.append(r)
                (d / 'naissances.csv').write_text(','.join(cols) + '\n' + ''.join(','.join('' if x[c] is None else str(x[c]) for c in cols) + '\n' for x in self.results),
                                                  encoding='utf-8')
            self.finished = not self.stop
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'


def table(results, names):
    head = ''.join(f'<th align="right">&nbsp;{h}&nbsp;</th>' for h in ('', L('accalmie (pas)', 'the calm (step)'), L('décollage (pas)', 'take-off (step)'), L('vitesse établie (pas)', 'speed settled (step)'),
                                                                     L('vitesse (cases / 100 pas)', 'speed (cells / 100 steps)'), L('la forme change encore (% en 5 pas)', 'the shape still changes (% in 5 steps)')))
    dash = lambda v: '—' if v is None else v
    body = ''.join(f"<tr><td>{names.get(r['code'], r['code'])}</td><td align='right'>{dash(r['accalmie'])}</td><td align='right'>{dash(r['decollage'])}</td><td align='right'>{dash(r['vitesse_etablie'])}</td>"
                   f"<td align='right'>{r['vitesse']:.2f}{'' if r['voyage'] else ' ' + L('(ne voyage pas)', '(does not travel)')}</td><td align='right'>{r['niveau_forme']:.1f}</td></tr>"
                   for r in sorted(results, key=lambda r: (r['decollage'] is None, r['decollage'] or 0)))
    return f'<table cellspacing="0"><tr>{head}</tr>{body}</table>'


class Panel(QWidget):
    def __init__(self, main):
        super().__init__()
        from primordial.app.regard import Regard
        from primordial.espace_ouvert import gliders
        self.main, self.run_ = main, None
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        note = QLabel(L('<b>Horloge des naissances</b><br>Chaque planeur coché part de sa boule de départ. Trois horloges : l’accalmie '
                        '(la boule s’est posée : sa forme cesse de changer de moins en moins), le décollage (il voyage, pour de bon), la vitesse '
                        'établie (80 % de sa valeur finale). Une boule, une graine par espèce. Les tests sont des propositions.',
                        '<b>Birth clock</b><br>Each glider ticked starts from its starting ball. Three clocks: the calm (the ball has '
                        'relaxed: its shape stops changing less and less), take-off (it travels, for good), the speed has settled (80 % of '
                        'its final value). One ball, one seed a species. The tests are proposals.'))
        note.setWordWrap(True)
        left.addWidget(note)
        self.names = dict(gliders())
        self.list = QListWidget()
        for i, (code, name) in enumerate(self.names.items()):
            it = QListWidgetItem(f'{name} ({code})')
            it.setData(Qt.ItemDataRole.UserRole, code)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if i < 5 else Qt.CheckState.Unchecked)
            self.list.addItem(it)
        left.addWidget(self.list, 1)
        row = QHBoxLayout()
        for text, state in ((L('Tous', 'All'), Qt.CheckState.Checked), (L('Aucun', 'None'), Qt.CheckState.Unchecked)):
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, st=state: [self.list.item(i).setCheckState(st) for i in range(self.list.count())])
            row.addWidget(b)
        left.addLayout(row)
        self.steps = QSpinBox()
        self.steps.setRange(60, 20000)
        self.steps.setSingleStep(50)
        self.steps.setValue(400)
        left.addWidget(QLabel(L('Pas par planeur', 'Steps per glider')))
        left.addWidget(self.steps)
        self.go = QPushButton(L('Lancer les horloges', 'Start the clocks'))
        self.go.clicked.connect(self.toggle)
        left.addWidget(self.go)
        box = QWidget()
        box.setLayout(left)
        box.setMaximumWidth(380)
        lay.addWidget(box)
        right = QVBoxLayout()
        self.look = Regard()
        self.look.set_series(SERIES)
        self.look.start(L('Cochez des planeurs, puis Lancer les horloges.', 'Tick some gliders, then Start the clocks.'))
        right.addWidget(self.look, 1)
        self.say = QLabel()
        self.say.setWordWrap(True)
        right.addWidget(self.say)
        lay.addLayout(right, 1)
        self.timer = QTimer(self, interval=500)
        self.timer.timeout.connect(self.tick)
        self.timer.start()

    def toggle(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            return
        codes = [self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count()) if self.list.item(i).checkState() == Qt.CheckState.Checked]
        if not codes:
            self.say.setText(L('Cochez au moins un planeur.', 'Tick at least one glider.'))
            return
        folder = Path(self.main.data_folder()) / 'naissance'
        folder.mkdir(parents=True, exist_ok=True)
        self.run_ = Run(codes, dict(steps=self.steps.value()), folder, self.look)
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
            head = L(f'{r.now} : pas {r.t} ({r.k + 1} sur {len(r.codes)})', f'{r.now}: step {r.t} ({r.k + 1} of {len(r.codes)})') if r.isRunning() else \
                L('Fini.', 'Done.') if r.finished else L('Arrêté.', 'Stopped.')
            text = head + ('<br>' + table(r.results, self.names) if r.results else '')
            done = [x['decollage'] for x in r.results if x['decollage'] is not None]
            if done and not r.isRunning():
                text += '<br>' + L(f'Décollage : de {min(done)} à {max(done)} pas, médiane {int(np.median(done))} ({len(done)} sur {len(r.results)} voyagent).',
                                   f'Take-off: from {min(done)} to {max(done)} steps, median {int(np.median(done))} ({len(done)} of {len(r.results)} travel).')
            self.say.setText(text)
        if not r.isRunning():
            self.go.setText(L('Lancer les horloges', 'Start the clocks'))

    def running(self):
        r = self.run_
        if r is None or not r.isRunning():
            return []
        done = (r.k + min(1., r.t / max(r.how['steps'], 1))) / max(len(r.codes), 1)
        return [(L('Naissance : ', 'Birth: ') + f'{r.now} ({r.k + 1} / {len(r.codes)})', r.t, r.ms, r.paused, lambda: setattr(r, 'paused', not r.paused), None,
                 dict(grab=self.look.newest_picture, progress=min(done, 1.), actions=[(L('Arrêter', 'Stop'), lambda: setattr(r, 'stop', True))]))]

    def stop_all(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            self.run_.wait(30000)
        self.look.stop()


def make(main):
    return Panel(main)
