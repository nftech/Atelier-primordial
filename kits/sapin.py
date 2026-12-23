"""The tree (kit 'sapin', dev kit 1.4; runs in kit 1.29.1): a Christmas tree made of matter. How long does it stand?

A tree is painted as a starting world: three tiers and a trunk, baubles, a star, a little snow. Each colour is a
channel of matter (red, green, blue), so it looks like a tree in every view and in the .atelier file. Then the sealed
engine runs it under a random draw of rules, and nothing holds it in place. The question, small and honest: under
which rules does the most matter stay inside the shape that was painted, and for how long?

A first name gives the draw (the same name always gives the same tree): type one, plant, and the run file
(.atelier) can be given to that person: it plays in the Player tab, or in a browser. The control: the same matter, in a round ball, under the same rules. If the ball
stays in its own shape as well as the tree does in its own, the rules hold matter in general, not a tree.

It plugs into: a recipe. Saved in <data folder>/sapin/. HALF is a proposal; nothing here is declared alive.
To make it yours: change paint() (a snowman, a house, a letter), keep the rest. To let your own kit write .atelier
files, copy the three lines marked RUN FILE.
"""
import zlib

import numpy as np

from primordial.app import banc_kit as K

L = K.L
TOOL = dict(key='sapin', nom=L('Le sapin', 'The tree'), prise='recette',
            quoi=L('Planter un sapin fait de matière, tirer des règles, et voir combien de temps il tient debout',
                   'Plant a tree made of matter, draw some rules, and see how long it stands'))
K.TOOLS['sapin'] = TOOL['nom']
VERDICT = 'debout'
HALF = 50.                   # PROPOSAL: it stands while at least this % of its matter is inside the painted shape
MOST = 301                   # pictures in a run file at most: a phone still opens it well
MATTER = .6                  # matter per painted cell
QUETES = [
    dict(id='foret', niveau='facile', hasard='recette',
         titre=L('Le sapin qui tient', 'The tree that stands'),
         question=L('Plantez plusieurs sapins, chacun avec ses règles : lequel garde sa forme le plus longtemps ?',
                    'Plant several trees, each with its own rules: which one keeps its shape the longest?'),
         voir=[('fond', L('il s’étale comme de la neige fondue', 'it spreads like melting snow')), ('ramasse', L('il se ramasse en boules', 'it gathers into balls'))],
         compter=[('debout', L('… encore debout à la fin', '… still standing at the end'))]),
]


def paint(n):
    """(A, shape): the matter (3, n, n, n) of a tree in a cube of side n, and the cells of the tree (snow left out)."""
    k, c = n / 48, (n - 1) / 2
    z, x, y = np.indices((n, n, n)).astype(float)                 # the first axis is up in every 3D view
    r = np.hypot(x - c, y - c)
    A = np.zeros((3, n, n, n))
    leaves = np.zeros((n, n, n), bool)
    for low, high, wide in ((11, 24, 13), (19, 31, 10), (27, 38, 7)):
        leaves |= (z >= low * k) & (z < high * k) & (r < wide * (high * k - z) / (high - low))
    trunk = (z >= 5 * k) & (z < 12 * k) & (r < 2.6 * k)
    ball = lambda a, b, h, R: (x - a) ** 2 + (y - b) ** 2 + (z - h) ** 2 < R ** 2      # noqa: E731
    baubles = np.zeros_like(leaves)
    for h, wide, count in ((13, 11, 7), (20.5, 8.2, 5), (28.5, 5.2, 4)):
        for i in range(count):
            a = 2 * np.pi * (i / count + h / 17)
            baubles |= ball(c + wide * k * np.cos(a), c + wide * k * np.sin(a), h * k, 1.9 * k)
    star = ball(c, c, 39 * k, 2.6 * k)
    A[1][leaves] = MATTER
    A[0][trunk], A[1][trunk] = .6 * MATTER, .3 * MATTER
    A[:, baubles] = 0
    A[0][baubles] = MATTER
    A[:, star] = 0
    A[0][star], A[1][star] = MATTER, .85 * MATTER
    shape = leaves | trunk | baubles | star
    rng = np.random.default_rng(24)
    for a, b, h in rng.uniform(2, n - 3, (46, 3)):
        flake = ball(a, b, h, 1.2 * k) & ~shape
        A[:, flake] = np.array([.75, .85, 1.])[:, None] * .7 * MATTER
    return A, shape


def plain(name):
    """A name any computer accepts for a file."""
    return ''.join(c if c.isalnum() or c in ' -_' else ' ' for c in str(name)).strip()[:60]


def seed_of(name):
    """The draw a first name gives: the same everywhere, whatever the capitals and the spaces around."""
    return zlib.crc32(str(name).strip().casefold().encode('utf-8')) % 100000


def plant(source, n, ball=False):
    """(universe, shape): the tree under the rules `source` ('tirage:7', or a glider's code)."""
    from primordial import nuages as N, univers3d as U
    from primordial.bases import universe
    settings, channels, _emptied, _name = N.rules_of(source)
    s = U.from_json(settings)
    s['murs'] = [0, 0, 0]
    A, shape = paint(n)
    if ball:                                                       # the control: the same matter, evenly, in a round ball
        d2 = ((np.indices((n, n, n)) - (n - 1) / 2) ** 2).sum(axis=0)
        inside = d2 <= np.sort(d2.ravel())[int(shape.sum()) - 1]
        total, A, shape = A.sum(axis=(1, 2, 3)), np.zeros_like(A), inside
        A[:, inside] = (total / inside.sum())[:, None]
    u = universe(s, n=int(n), channels=channels)
    u.A[:] = 0
    for c in range(3):
        u.A[c % channels] += A[c]
    u.G[:] = np.indices((n, n, n))[0] * len(u.P) // n              # each strain of rules has its own height of the tree
    return u, shape


def inside(u, shape):
    T = u.A.sum(axis=0)
    return 100. * float(T[shape].sum()) / max(float(T.sum()), 1e-12)


def grow(source, how, batch=None, ball=False, name='', d=None):
    import time

    from primordial.runs import Recorder
    u, shape = plant(source, how['cote'], ball)
    first, fell, t0 = inside(u, shape), None, time.time()
    kept = first
    film = Recorder(dense=True, origine=dict(regles=source, cote=how['cote'], temoin=bool(ball))) if how.get('atelier') and d is not None else None   # RUN FILE, 1 of 3
    if film:
        film.keep(0, u)
    if batch is not None:
        batch.show(0, u, dict(forme=round(first, 1)))
    for t in range(1, how['steps'] + 1):
        if batch is not None and batch.wait():
            break
        u.step()
        if t % how['every'] == 0 or t == how['steps']:
            kept = inside(u, shape)
            if not np.isfinite(kept):
                raise ValueError(L('ces règles ne donnent plus de nombres', 'these rules give no numbers any more'))
            if fell is None and kept < HALF:
                fell = t
            if film and len(film.steps) < MOST:
                film.keep(t, u)                                    # RUN FILE, 2 of 3: between two steps, it only reads
            if batch is not None:
                batch.t, batch.ms = t, (time.time() - t0) * 1000 / t
                batch.show(t, u, dict(forme=round(kept, 1)))
    n, _ = K.bodies(u)
    if film and len(film.steps) > 1:
        film.fiche = dict(nom=name or 'sapin', genre='world', action='monde', pas=film.steps[-1], tous_les=how['every'])
        film.save(d / f'{plain(name) or "sapin"}.atelier')              # RUN FILE, 3 of 3
    return dict(regles=source, temoin=bool(ball), dedans=round(kept, 1), debout=bool(kept >= HALF), tombe_au_pas=fell, corps=n)


def jobs(how, mode='ref'):
    def job(name, source, ball):
        return lambda batch, d: grow(source, how, batch, ball, name, d)
    out = []
    for name, source in how['arbres']:
        out.append((name, job(name, source, False)))
        if how['temoin']:
            other = name + L(' (témoin, une boule)', ' (control, a ball)')
            out.append((other, job(other, source, True)))
    return out


class Panel(K.Panel):
    NAME, GO = 'sapin', L('Planter', 'Plant')
    NOTE = L('<b>Le sapin</b> 🎄<br>Un sapin peint avec de la matière : trois étages, des boules, une étoile, un peu de neige. Puis le moteur seul décide, '
             'et rien ne le tient. Un prénom donne ses règles (le même prénom, toujours le même sapin). Chaque sapin peut être gardé en fichier <b>.atelier</b> : '
             'un cadeau à envoyer, qui s’ouvre dans l’onglet Lecteur ou dans un navigateur.',
             '<b>The tree</b> 🎄<br>A tree painted with matter: three tiers, baubles, a star, a little snow. Then the engine alone decides, and nothing '
             'holds it. A first name gives its rules (the same name, always the same tree). Each tree can be kept as an <b>.atelier</b> file: a '
             'present to send, which opens in the Player tab or in a browser.')
    SERIES = [('forme', L('matière encore dans la forme (%)', 'matter still inside the shape (%)'), False)]

    def controls(self):
        from PySide6.QtWidgets import QCheckBox, QLineEdit
        self.name, self.count = QLineEdit(), K.spin(0, 200, 4)
        self.name.setPlaceholderText(L('un prénom, ou plusieurs avec des virgules', 'a first name, or several with commas'))
        self.first, self.steps, self.every = K.spin(1, 99999, 1), K.spin(20, 20000, 150, 10), K.spin(1, 100, 2)
        self.side = K.combo([(n, L(f'cube de {n}', f'cube of {n}')) for n in (32, 48, 64, 80)], 48)
        self.keep = QCheckBox(L('Garder chaque sapin en fichier .atelier', 'Keep each tree as an .atelier file'))
        self.keep.setChecked(True)
        self.control = QCheckBox(L('Le témoin aussi (la même matière en boule)', 'The control too (the same matter as a ball)'))
        return [(L('Pour qui ?', 'For whom?'), self.name), (L('Sapins au hasard en plus', 'Random trees besides'), self.count),
                (L('à partir du tirage', 'from draw'), self.first), (L('Le monde', 'The world'), self.side), (L('Pas', 'Steps'), self.steps),
                (L('Une image tous les … pas', 'A picture every … steps'), self.every), ('', self.keep), ('', self.control)]

    def take(self, what):
        """Plugged in: a recipe ('recette', 'tirage:7' or a glider's code) grows its own tree."""
        self.plugged = str(what[1])

    plugged = None

    def how(self):
        names = [x.strip() for x in self.name.text().split(',') if x.strip()]
        trees = [[L(f'Le sapin de {x}', f'{x}\'s tree'), f'tirage:{seed_of(x)}'] for x in names]
        if self.plugged:
            trees.append([L(f'Sapin {self.plugged}', f'Tree {self.plugged}'), self.plugged])
        trees += [[L(f'Sapin {k}', f'Tree {k}'), f'tirage:{k}'] for k in range(self.first.value(), self.first.value() + self.count.value())]
        return dict(arbres=trees, cote=self.side.currentData(), steps=self.steps.value(), every=self.every.value(), temoin=self.control.isChecked(), atelier=self.keep.isChecked())

    def jobs(self, how):
        return jobs(how)

    def report(self, rows, done):
        if not rows:
            return ''
        best = sorted(rows, key=lambda r: -r['dedans'])
        text = K.table(best[:12], [('essai', L('sapin', 'tree')), ('dedans', L('dans la forme (%)', 'in the shape (%)')), ('debout', L('debout', 'standing')),
                                   ('tombe_au_pas', L('tombé au pas', 'fell at step')), ('corps', L('corps', 'bodies'))])
        if self.run_ is not None and self.run_.where is not None and list(self.run_.where.glob('*.atelier')):
            text += '<br>' + L('Les fichiers .atelier : ', 'The .atelier files: ') + str(self.run_.where)
        best = [r for r in best if not r['temoin']]                # the control never wins: it answers another question
        if done and best:
            text += '<br>' + L(f"<b>{best[0]['essai']}</b> garde le mieux sa forme : {best[0]['dedans']} %. Une piste, pas un résultat.",
                               f"<b>{best[0]['essai']}</b> keeps its shape best: {best[0]['dedans']} %. A lead, not a result.")
        return text


def make(main):
    return Panel(main)
