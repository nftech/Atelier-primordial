"""Steer the birth (kit 'coup_de_pouce', dev kit 1.2.4, for kit 1.25.9): how small a nudge makes a still ball take
off, and does the side of the nudge set where it goes?

Blend to a ball showed that only the perfectly round ball stays still: it has no side to lean to. Here the round
ball of a glider's matter (same matter in each channel, same spread) is leaned a little: its matter is multiplied by
1 + ε × (how far the cell is along a chosen direction, from -1 at one edge to +1 at the other), each channel's total
kept. ε is the size of the nudge. Each nudge is run on alone: does it travel, how fast, and at what angle from the
direction of the nudge (0°: towards the heavier side; 180°: away from it).

It says the smallest nudge tried that takes off, and whether the heading follows the nudge. It plugs into: a glider.
Saved in <data folder>/coup_de_pouce/. Exploratory; nothing here is declared alive.
"""
import numpy as np

from primordial.app import banc_kit as K

L = K.L
TOOL = dict(key='coup_de_pouce', nom=L('Coup de pouce', 'Steer the birth'), prise='planeur',
            quoi=L('Quelle poussée suffit à faire partir une boule immobile, et son côté décide-t-il de la direction ?',
                   'How small a nudge makes a still ball take off, and does its side set the direction?'))
K.TOOLS['coup_de_pouce'] = TOOL['nom']
VERDICT = 'voyage'
WAYS = [((1, 0, 0), '+x'), ((-1, 0, 0), '-x'), ((0, 1, 0), '+y')]


def nudged(B, eps, way):
    """The ball B (C, n, n, n) leaned by eps along `way` (a vector): each channel's matter kept."""
    from primordial.app.regard import centre_of
    T = B.sum(axis=0)
    d = K.offsets(T.shape, np.round(centre_of(T)) % T.shape[0])
    w = np.asarray(way, float)
    along = np.tensordot(w / np.linalg.norm(w), d, axes=(0, 0))
    reach = float(np.abs(along[T > 0]).max()) if (T > 0).any() else 1.
    lean = np.clip(1 + eps * along / max(reach, 1e-12), 0, None)
    A = B * lean
    for c in range(B.shape[0]):
        if A[c].sum() > 0:
            A[c] *= B[c].sum() / A[c].sum()
    return A


def jobs(how, mode='ref'):
    base = {}

    def job(eps, way):
        def fn(batch, d):
            if 's' not in base:
                base['s'] = K.grown(how['code'], how['warm'], mode)
                base['B'] = K.ball_like(np.array(base['s'].u.A, float))
            s = K.clone(base['s'])
            s.u.A[:] = nudged(base['B'], eps, way)
            rows = K.run_on(s, how['steps'], batch)
            turn = K.angle(K.heading(rows), np.asarray(way, float))
            return dict(poussee=eps, cote=dict(WAYS)[tuple(way)], voyage=K.travels(rows), vitesse=round(K.speed(rows), 3),
                        angle=None if turn is None or not K.travels(rows) else round(turn, 1))
        return fn
    return [(f'ε = {e:g}, {name}', job(e, w)) for e in how['poussees'] for w, name in WAYS[:how['cotes']]]


def reading(rows):
    """(the smallest nudge that takes off or None, 'suit' / 'contre' / 'libre' / None for the heading)."""
    up = [r for r in rows if r['voyage']]
    least = min((r['poussee'] for r in up), default=None)
    angles = [r['angle'] for r in up if r['angle'] is not None]
    way = None if not angles else 'suit' if max(angles) < 45 else 'contre' if min(angles) > 135 else 'libre'
    return least, way


class Panel(K.Panel):
    NAME = 'coup_de_pouce'
    NOTE = L('<b>Coup de pouce</b><br>La boule ronde d’un planeur ne part pas : elle n’a aucun côté où pencher. On la penche un peu (ε), d’un côté, '
             'puis de l’autre. À partir de quelle poussée part-elle, et va-t-elle du côté de la poussée ?',
             '<b>Steer the birth</b><br>A glider\'s round ball does not take off: it has no side to lean to. It is leaned a little (ε), to one side, '
             'then the other. From what nudge does it take off, and does it go the way of the nudge?')

    def controls(self):
        from PySide6.QtWidgets import QLineEdit
        self.eps, self.sides, self.steps = QLineEdit('0.000001 0.0001 0.01 0.2'), K.spin(1, 3, 2), K.spin(100, 20000, 400, 100)
        return [(L('Le planeur', 'The glider'), self.glider_box()), (L('Les poussées ε', 'The nudges ε'), self.eps),
                (L('Côtés essayés (+x, −x, +y)', 'Sides tried (+x, −x, +y)'), self.sides), (L('Pas par essai', 'Steps per run'), self.steps)]

    def how(self):
        return dict(code=self.glider.currentData(), poussees=K.numbers(self.eps.text()), cotes=self.sides.value(), steps=self.steps.value(), warm=300)

    def jobs(self, how):
        return jobs(how)

    def report(self, rows, done):
        if not rows:
            return ''
        text = K.table(rows, [('poussee', 'ε'), ('cote', L('côté', 'side')), ('voyage', L('voyage', 'travels')), ('vitesse', L('vitesse', 'speed')),
                              ('angle', L('angle avec la poussée (°)', 'angle from the nudge (°)'))])
        if done:
            least, way = reading(rows)
            text += '<br>' + (L('Aucune poussée essayée ne le fait partir.', 'No nudge tried makes it take off.') if least is None else
                              L(f'<b>Il part dès ε = {least:g}</b> (la plus petite poussée essayée qui suffit). ', f'<b>It takes off from ε = {least:g}</b> (the smallest nudge tried that is enough). ')
                              + dict(suit=L('Il va du côté le plus lourd : la poussée décide de la direction.', 'It goes towards the heavier side: the nudge sets the direction.'),
                                     contre=L('Il part à l’opposé du côté le plus lourd : la poussée décide de la direction.', 'It goes away from the heavier side: the nudge sets the direction.'),
                                     libre=L('La direction ne suit pas simplement la poussée.', 'The direction does not simply follow the nudge.')).get(way, ''))
        return text


def make(main):
    return Panel(main)
