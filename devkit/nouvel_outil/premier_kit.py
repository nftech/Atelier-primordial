"""Your first kit: a question, whole, in one short file. Which of these gliders goes the fastest?

Copy it into primordial/ajouts/ of the Atelier (1.29.1), start again, open « My first kit » from the + menu.
To make it yours, change three things: what you change (in `one`), what you measure (its `dict`), and the question.
"""
from primordial.app import banc_kit as K

TOOL = dict(key='premier_kit', nom='My first kit', prise='planeur', quoi='Which of these gliders goes the fastest?')
K.TOOLS['premier_kit'] = TOOL['nom']


def one(code, matter, steps):
    def run(batch, folder):
        world = K.setting(code, matter=matter)            # the glider alone in its world; 1. is its usual matter
        path = K.run_on(world, steps, batch)              # it runs, and shows in 3D as it goes
        return dict(matter=matter, speed=round(K.speed(path), 2), travels=K.travels(path))       # one line of results
    return run


class Panel(K.Panel):
    NAME, NOTE = 'premier_kit', '<b>Which one goes the fastest?</b><br>Tick some gliders, then Start.'

    def controls(self):
        self.list, self.steps = K.ticks([(c, n) for c, n in K.names().items()]), K.spin(50, 5000, 300, 50)
        return [('Gliders', self.list), ('Steps', self.steps)]

    def how(self):
        return dict(codes=K.ticked(self.list), steps=self.steps.value())

    def jobs(self, how):
        return [(code, one(code, 1., how['steps'])) for code in how['codes']]       # the control goes here, as more jobs

    def report(self, rows, done):
        return K.table(sorted(rows, key=lambda r: -r['speed']), [('essai', 'glider'), ('speed', 'cells per 100 steps'), ('travels', 'travels')])


def make(main):
    return Panel(main)
