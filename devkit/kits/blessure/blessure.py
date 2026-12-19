"""Wound and heal (kit 'blessure', dev kit 1.2.4, for kit 1.25.9): cut a piece off a travelling body. Does it keep
travelling, and does it matter where the cut is?

A glider is grown alone, then a share of its matter is removed (really removed: the world holds less afterwards):
the cells furthest to the FRONT (the way it travels), to the BACK, or to one SIDE, until that share is gone. The
wounded body runs on alone. « Heals » here: it travels again at HEAL (80 %) or more of the uncut body's speed (a
PROPOSAL). Is the body more than its head? It plugs into: a glider.
Saved in <data folder>/blessure/. Exploratory; nothing here is declared alive.
"""
import numpy as np

from primordial.app import banc_kit as K

L = K.L
TOOL = dict(key='blessure', nom=L('Blessure', 'Wound and heal'), prise='planeur',
            quoi=L('Couper un morceau d’un corps qui voyage, devant, derrière ou sur le côté : voyage-t-il encore ?',
                   'Cut a piece off a travelling body, front, back or side: does it still travel?'))
K.TOOLS['blessure'] = TOOL['nom']
HEAL = .8
VERDICT = 'voyage'
WHERE = dict(avant=L('devant', 'front'), arriere=L('derrière', 'back'), cote=L('côté', 'side'))


def direction(heading, where):
    """The unit vector of the cut: the heading, its opposite, or a vector square to it."""
    h = np.asarray(heading, float) / max(float(np.linalg.norm(heading)), 1e-12)
    if where == 'avant':
        return h
    if where == 'arriere':
        return -h
    other = np.eye(3)[int(np.argmin(np.abs(h)))]
    side = np.cross(h, other)
    return side / np.linalg.norm(side)


def wounded(A, share, way):
    """A with `share` of its matter removed: the cells furthest along `way` from the body's centre go first."""
    from primordial.app.regard import centre_of
    T = A.sum(axis=0)
    along = np.tensordot(np.asarray(way, float), K.offsets(T.shape, centre_of(T)), axes=(0, 0)).ravel()
    order = np.argsort(-along)
    gone = np.cumsum(T.ravel()[order]) <= share * float(T.sum())
    out = np.array(A, float).reshape(A.shape[0], -1)
    out[:, order[gone]] = 0.
    return out.reshape(A.shape)


def jobs(how, mode='ref'):
    base = {}

    def job(share, where):
        def fn(batch, d):
            if 's' not in base:
                base['s'] = K.grown(how['code'], how['warm'], mode)
                base['h'] = K.heading(base['s'].rows)
                if base['h'] is None:
                    raise ValueError(L('ce planeur ne voyage pas encore après ce temps', 'this glider does not travel yet after that time'))
            s = K.clone(base['s'])
            m0 = float(s.u.A.sum())
            if share > 0:
                s.u.A[:] = wounded(np.array(s.u.A, float), share, direction(base['h'], where))
            rows = K.run_on(s, how['steps'], batch)
            v = K.speed(rows)
            if share == 0:
                base['v'] = v
            n, _ = K.bodies(s.u)
            ref = base.get('v')
            return dict(coupe=round(100 * share), ou=WHERE.get(where, '—') if share else '—', voyage=K.travels(rows), vitesse=round(v, 3),
                        part_vitesse=round(v / ref, 3) if ref else None, guerit=bool(K.travels(rows) and ref and v >= HEAL * ref),
                        matiere_restante=round(float(s.u.A.sum()) / m0, 4), corps=n)
        return fn
    return [(L('le corps entier', 'the whole body'), job(0., 'avant'))] + [
        (f"{round(100 * p)} % {WHERE[w]}", job(p, w)) for p in how['parts'] for w in ('avant', 'arriere', 'cote')]


class Panel(K.Panel):
    NAME = 'blessure'
    NOTE = L('<b>Blessure</b><br>Un morceau du corps est retiré pour de bon : devant (dans le sens du voyage), derrière ou sur un côté. Le corps blessé '
             'continue seul. Voyage-t-il encore, et retrouve-t-il sa vitesse ?',
             '<b>Wound and heal</b><br>A piece of the body is removed for good: at the front (the way it travels), the back or one side. The wounded body '
             'runs on alone. Does it still travel, and does it get its speed back?')

    def controls(self):
        from PySide6.QtWidgets import QLineEdit
        self.parts, self.steps = QLineEdit('10 30 50'), K.spin(100, 20000, 400, 100)
        return [(L('Le planeur', 'The glider'), self.glider_box()), (L('Parts retirées (%)', 'Shares removed (%)'), self.parts), (L('Pas par essai', 'Steps per run'), self.steps)]

    def how(self):
        return dict(code=self.glider.currentData(), parts=[p / 100 for p in K.numbers(self.parts.text(), 1) if p < 100], steps=self.steps.value(), warm=300)

    def jobs(self, how):
        return jobs(how)

    def report(self, rows, done):
        if not rows:
            return ''
        text = K.table(rows, [('coupe', L('coupé (%)', 'cut (%)')), ('ou', L('où', 'where')), ('voyage', L('voyage', 'travels')), ('part_vitesse', L('part de sa vitesse', 'share of its speed')),
                              ('guerit', L('guérit', 'heals')), ('corps', L('corps', 'bodies'))])
        cuts = [r for r in rows if r['coupe']]
        if done and cuts:
            by = {w: sum(r['guerit'] for r in cuts if r['ou'] == name) for w, name in WHERE.items()}
            text += '<br>' + L(f"Guérit : {by['avant']} fois coupé devant, {by['arriere']} derrière, {by['cote']} sur le côté (sur {len(cuts) // 3} chacun).",
                               f"Heals: {by['avant']} time(s) cut at the front, {by['arriere']} at the back, {by['cote']} on the side (of {len(cuts) // 3} each).")
        return text


def make(main):
    return Panel(main)
