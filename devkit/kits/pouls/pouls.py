"""Heartbeat (kit 'pouls', dev kit 1.2.4, for kit 1.25.9): does a travelling body pulse?

The birth clock showed that a body that travels does not keep a fixed shape: it goes on changing, by 7 to 17 % every
5 steps. Is that a regular beat? Each glider ticked runs from its own ball; every 2 steps the change of its shape is
measured (on its spectrum, which does not see where the body is). On the second half of the run (once it travels),
the series is compared with itself shifted in time: the first shift at which it looks like itself again is the
PERIOD, and how much it looks like itself there (from 0 to 1) is the strength of the beat. A beat is called regular
at REGULAR or more (a PROPOSAL). It plugs into: gliders.
Saved in <data folder>/pouls/. One ball a species; nothing here is declared alive.
"""
import numpy as np

from primordial.app import banc_kit as K

L = K.L
TOOL = dict(key='pouls', nom=L('Pouls', 'Heartbeat'), prise='planeur',
            quoi=L('Un corps qui voyage bat-il ? La période de ses changements de forme, espèce par espèce',
                   'Does a travelling body pulse? The period of its changes of shape, species by species'))
K.TOOLS['pouls'] = TOOL['nom']
REGULAR, EVERY = .5, 2
VERDICT = 'regulier'


def period_of(series, dt=1.):
    """(period, strength): the first shift, after the series has stopped looking like itself, at which it looks like
    itself again the most; strength is its likeness there (1: a perfect beat). (None, 0.) when there is none."""
    x = np.asarray(series, float)
    x = x - x.mean()
    if len(x) < 8 or float(np.abs(x).max()) < 1e-12:
        return None, 0.
    ac = np.correlate(x, x, 'full')[len(x) - 1:]
    ac = ac / ac[0]
    low = next((i for i in range(1, len(ac) - 1) if ac[i] <= ac[i + 1]), None)       # the first low: it has stopped looking like itself
    if low is None or low >= len(ac) // 2:
        return None, 0.
    peak = low + int(np.argmax(ac[low:len(ac) // 2 + 1]))
    return (peak * dt, float(ac[peak])) if ac[peak] > 0 else (None, 0.)


def jobs(how, mode='ref'):
    def job(code):
        def fn(batch, d):
            s = K.setting(code, mode)
            before, series = K.spectrum(s.u.A), []
            for t in range(EVERY, how['steps'] + 1, EVERY):
                if batch.wait():
                    return None
                s.advance(t)
                now = K.spectrum(s.u.A)
                series.append(K.shape_change(before, now))
                before = now
                batch.t = t
                if t % 10 == 0:
                    batch.show(t, s.u, dict(forme=round(series[-1], 3), vitesse=round(K.speed(s.rows), 3)))
            half = series[len(series) // 2:]
            period, strength = period_of(half, EVERY)
            (d / f'{code}.csv').write_text('pas,forme_pct\n' + ''.join(f'{(i + 1) * EVERY},{v:.4f}\n' for i, v in enumerate(series)), encoding='utf-8')
            return dict(code=code, voyage=K.travels(s.rows), vitesse=round(K.speed(s.rows), 3), periode=period, force=round(strength, 3),
                        regulier=bool(strength >= REGULAR), niveau=round(float(np.mean(half)), 2))
        return fn
    return [(c, job(c)) for c in how['codes']]


class Panel(K.Panel):
    NAME = 'pouls'
    SERIES = [('forme', L('la forme change (% en 2 pas)', 'the shape changes (% in 2 steps)'), False), K.SERIES[0]]
    NOTE = L('<b>Pouls</b><br>Un corps qui voyage continue de changer de forme. Est-ce un battement régulier ? La période est le premier décalage '
             'où la courbe se ressemble de nouveau ; la force dit à quel point (1 : un battement parfait).',
             '<b>Heartbeat</b><br>A body that travels goes on changing shape. Is it a regular beat? The period is the first shift at which the curve '
             'looks like itself again; the strength says how much (1: a perfect beat).')

    def controls(self):
        self.list, self.steps = K.ticks([(c, f'{n} ({c})') for c, n in K.names().items()], first=3), K.spin(200, 20000, 600, 100)
        return [(L('Les planeurs', 'The gliders'), self.list), (L('Pas', 'Steps'), self.steps)]

    def take(self, what):
        from PySide6.QtCore import Qt
        for i in range(self.list.count()):
            self.list.item(i).setCheckState(Qt.CheckState.Checked if self.list.item(i).data(Qt.ItemDataRole.UserRole) == what[1] else Qt.CheckState.Unchecked)

    def how(self):
        return dict(codes=K.ticked(self.list), steps=self.steps.value())

    def jobs(self, how):
        return jobs(how)

    def report(self, rows, done):
        return K.table(rows, [('code', ''), ('voyage', L('voyage', 'travels')), ('periode', L('période (pas)', 'period (steps)')), ('force', L('force', 'strength')),
                              ('regulier', L('battement régulier', 'regular beat')), ('niveau', L('la forme change (%)', 'the shape changes (%)'))]) if rows else ''


def make(main):
    return Panel(main)
