"""Mass limits (kit 'masse', dev kit 1.2.4, for kit 1.25.9): the same glider with less matter, or more. Where does it
stop travelling, and where does it split?

The starting ball of a glider (the tournament's: same cells, same seed) is given × 0.5, × 0.75, × 1, × 1.5, × 2 … of
its matter, every cell alike, and run alone in the lab's setting. For each: does it travel, how fast, and how many
bodies there are at the end (more than one: it split). It says the range of matter over which the body travels.
It plugs into: a glider. Saved in <data folder>/masse/. Exploratory; nothing here is declared alive.
"""
from primordial.app import banc_kit as K

L = K.L
TOOL = dict(key='masse', nom=L('Limites de masse', 'Mass limits'), prise='planeur',
            quoi=L('Le même planeur avec moins ou plus de matière : où cesse-t-il de voyager, où se divise-t-il ?',
                   'The same glider with less or more matter: where does it stop travelling, where does it split?'))
K.TOOLS['masse'] = TOOL['nom']
VERDICT = 'voyage'
QUETES = [   # the quests this kit brings itself (the tab « Quests », dev kit 1.2.5): a model for yours
    dict(id='scission', niveau='etude', hasard='planeur',
         titre=L('Où se divise-t-il ?', 'Where does it split?'),
         question=L('Donnez-lui de plus en plus de matière (× 2, × 3, × 4…) : à partir de combien se divise-t-il, et en combien ?',
                    'Give it more and more matter (× 2, × 3, × 4…): from how much does it split, and into how many?'),
         voir=[('divise', L('il se divise', 'it splits')), ('grossit', L('il grossit sans se diviser', 'it grows without splitting'))],
         compter=[('facteur', L('à partir de × …', 'from × …')), ('morceaux', L('en … morceaux', 'into … pieces'))]),
]


def jobs(how, mode='ref'):
    def job(m):
        def fn(batch, d):
            s = K.setting(how['code'], mode, matter=m)
            rows = K.run_on(s, how['steps'], batch)
            n, share = K.bodies(s.u)
            return dict(matiere=m, voyage=K.travels(rows), vitesse=round(K.speed(rows), 3), corps=n, divise=bool(n > 1), part_plus_grand=round(share, 3))
        return fn
    return [(f'× {m:g}', job(m)) for m in how['facteurs']]


def span(rows):
    """(least, most) matter factor over which it travels, or None."""
    ok = [r['matiere'] for r in rows if r['voyage']]
    return (min(ok), max(ok)) if ok else None


class Panel(K.Panel):
    NAME = 'masse'
    NOTE = L('<b>Limites de masse</b><br>La boule de départ du planeur reçoit plus ou moins de matière (× 0,5 … × 2), puis court seule. '
             'Sur quelle plage voyage-t-il ? Au-delà, se divise-t-il ou s’arrête-t-il ?',
             '<b>Mass limits</b><br>The glider\'s starting ball is given less or more matter (× 0.5 … × 2), then runs alone. Over what range does it '
             'travel? Beyond it, does it split or stop?')

    def controls(self):
        from PySide6.QtWidgets import QLineEdit
        self.factors, self.steps = QLineEdit('0.5 0.75 1 1.5 2'), K.spin(100, 20000, 500, 100)
        return [(L('Le planeur', 'The glider'), self.glider_box()), (L('Matière (× celle du tournoi)', 'Matter (× the tournament\'s)'), self.factors), (L('Pas par essai', 'Steps per run'), self.steps)]

    def how(self):
        return dict(code=self.glider.currentData(), facteurs=[m for m in K.numbers(self.factors.text(), .01)], steps=self.steps.value())

    def jobs(self, how):
        return jobs(how)

    def report(self, rows, done):
        if not rows:
            return ''
        text = K.table(rows, [('matiere', L('matière ×', 'matter ×')), ('voyage', L('voyage', 'travels')), ('vitesse', L('vitesse', 'speed')), ('corps', L('corps', 'bodies')),
                              ('divise', L('divisé', 'split'))])
        if done:
            sp = span(rows)
            text += '<br>' + (L('Il ne voyage à aucune des masses essayées.', 'It travels at none of the masses tried.') if sp is None else
                              L(f'<b>Il voyage de × {sp[0]:g} à × {sp[1]:g}</b> (parmi les valeurs essayées).', f'<b>It travels from × {sp[0]:g} to × {sp[1]:g}</b> (among the values tried).'))
        return text


def make(main):
    return Panel(main)
