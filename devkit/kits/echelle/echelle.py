"""Scale ladder (kit 'echelle', dev kit 1.2.3, for kit 1.25.8): the same recipe at several sizes, to see where
something new appears: organelles, membranes, a body that takes over, a curve that turns.

A recipe is a cloud of the Clouds tab (primordial/nuages.py): the rules (a glider's world, or a random draw of several
strains), the matter per cell, the grain, a seed. The ladder runs it in cubes of 32, 48, 64, 96... The matter per cell
and the grain are the same at every rung, so each cell starts in the same conditions: only the room changes.

Equal volume (on by default): one world of 96 has the volume of 27 worlds of 32. A small rung is run as several worlds
(up to MOST_DRAWS, each from its own seed) so that every rung looks at about as many cells as the largest. What the
large world has and the small ones together do not is then an effect of SIZE, not of having looked at more cells.

Every `every` steps each world is looked into (primordial/organites.py): bodies, hollow ones, membranes, organelles,
the largest body; the turns of each curve in time are marked (organites.Inflexions). At the end, rung by rung: what
there is per 100 000 cells, the first step there were more organelles than in the starting cloud, and the changes of
scale: where a number per cell moves by half or more from one rung to the next AND by more than twice what counting
so few things allows (PROPOSALS of thresholds: 6 against 8 is not a change).

The starting cloud is the control. The measure calls « organelle » an enclosed piece where another channel dominates,
and plain smoothed noise has some: the count at step 0 is kept beside the count at the end, and said.

The rungs are sized for this computer: before starting, the time each asks is said from the measure of this computer
(Clouds tab, « Measure this computer »), and a budget of minutes drops the rungs that pass it.

Saved in <data folder>/echelle/<run>/: reglages.json, cote_NNN_tirage_K.csv, echelle.csv, tournants.txt, the moments.
The words and the thresholds are proposals; nothing here is declared alive.
"""
import json
import time
from pathlib import Path

from PySide6.QtCore import QThread, QTimer
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSpinBox,
                               QVBoxLayout, QWidget)

try:
    from primordial.i18n import chosen as _chosen
except ImportError:
    def _chosen():
        return 'fr'


def L(fr, en):
    return fr if _chosen() == 'fr' else en


TOOL = dict(key='echelle', prise='recette', nom=L('Échelle des tailles', 'Scale ladder'),
            quoi=L('La même recette à plusieurs tailles : où apparaissent les organites, où les courbes tournent',
                   'The same recipe at several sizes: where organelles appear, where the curves turn'))
MOST_DRAWS = 27           # PROPOSAL: at most this many small worlds for one large (27 cubes of 32 make one of 96)
CHANGE = 1.5              # PROPOSAL: a number per cell that moves by this factor between two rungs is a change of scale...
SIGMAS = 2.               # ...when it is also more than this many deviations of counting noise (a count n wobbles by √n)
KEYS = ('corps', 'creux', 'membranes', 'organites')
SERIES = [('corps', L('corps', 'bodies'), False), ('organites', L('organites', 'organelles'), False),
          ('membranes', L('corps à membrane', 'bodies with a membrane'), False), ('plus_grand', L('le plus grand (cases)', 'the largest (cells)'), False)]
WORDS = dict(corps=L('corps', 'bodies'), creux=L('corps creux', 'hollow bodies'), membranes=L('corps à membrane', 'bodies with a membrane'),
             organites=L('organites', 'organelles'))


def parse_sides(text):
    """'32, 48 64' -> [32, 48, 64]: whole numbers of 16 or more, each once, smallest first."""
    out = set()
    for bit in str(text).replace(',', ' ').replace(';', ' ').split():
        if bit.isdigit() and int(bit) >= 16:
            out.add(int(bit))
    return sorted(out)


def draws_for(sides, equal_volume=True, most=MOST_DRAWS):
    """{side: number of worlds}: with equal volume, as many small worlds as fit in the largest, `most` at most."""
    top = max(sides)
    return {n: (min(most, max(1, round((top / n) ** 3))) if equal_volume else 1) for n in sides}


def plan(sides, steps, draws, ms_of):
    """[(side, worlds, seconds)] for each rung; ms_of(side) gives the time of a step."""
    return [(n, draws[n], draws[n] * steps * ms_of(n) / 1000) for n in sides]


def within(rows, minutes):
    """The rungs that fit a budget of minutes, smallest first; the first is always kept."""
    out, used = [], 0.
    for n, k, s in rows:
        if out and minutes and used + s > minutes * 60:
            break
        out.append((n, k, s))
        used += s
    return out


def make_world(n, source, density, grain, seed):
    """A cloud world of side n (as nuages.Run makes it, without its folder): the universe."""
    from primordial import nuages as N, univers3d as U
    from primordial.bases import universe
    settings, channels, emptied, _name = N.rules_of(source)
    s = U.from_json(settings)
    s['murs'] = [0, 0, 0]
    u = universe(s, n=int(n), channels=channels)
    u.A[:] = N.cloud(int(n), channels, density, grain, seed, emptied)
    u.G[:] = N.patches(int(n), len(u.P), grain, seed)
    return u


def measures(u):
    from primordial import organites as O
    T = u.A.sum(axis=0)
    m = O.summary(O.inside(T, u.A)[1])
    m['matiere'] = float(T.sum())
    return m


def rung_row(n, looks):
    """One rung from the last look of each of its worlds: totals, what there is per 100 000 cells, the largest body
    and its share of its world, the first step organelles were seen (None: never)."""
    cells = len(looks) * n ** 3
    row = dict(cote=n, mondes=len(looks), cases=cells)
    for k in KEYS:
        row[k] = int(sum(w['fin'][k] for w in looks))
        row[k + '_par_100k'] = round(row[k] * 1e5 / cells, 3)
    row['plus_grand'] = int(max(w['fin']['plus_grand'] for w in looks))
    row['part_du_monde'] = round(row['plus_grand'] / n ** 3, 4)
    row['organites_depart'] = int(sum(w['depart']['organites'] for w in looks))
    firsts = [w['premier_organite'] for w in looks if w['premier_organite'] is not None]
    row['premier_organite'] = min(firsts) if firsts else None
    row['tournants'] = int(sum(w['tournants'] for w in looks))
    return row


def scale_changes(rows, factor=CHANGE, sigmas=SIGMAS):
    """[(key, side_a, side_b, a, b)]: where a number per 100 000 cells appears, disappears, or moves by `factor` or
    more from one rung to the next, and by more than `sigmas` deviations of counting noise (a count n wobbles by √n:
    6 against 8 says nothing, 0 against 1 neither)."""
    out = []
    for a, b in zip(rows, rows[1:]):
        for k in KEYS:
            x, y = a[k + '_par_100k'], b[k + '_par_100k']
            noise = 1e5 * (a[k] / a['cases'] ** 2 + b[k] / b['cases'] ** 2) ** .5
            if abs(x - y) <= sigmas * noise:
                continue
            if (x == 0) != (y == 0) or (x > 0 and y > 0 and max(x, y) / min(x, y) >= factor):
                out.append((k, a['cote'], b['cote'], x, y))
    return out


def tell(rows):
    """What the ladder says, in sentences (a list)."""
    out = []
    first = next((r['cote'] for r in rows if r['organites']), None)
    if first is None:
        out.append(L('Aucun organite, à aucune taille.', 'No organelle, at any size.'))
    else:
        without = [str(r['cote']) for r in rows if r['cote'] < first]
        out.append(L(f"Des organites à partir de {first}" + (f" (aucun à {', '.join(without)})" if without else ' (dès le plus petit)') + '.',
                     f"Organelles from {first} up" + (f" (none at {', '.join(without)})" if without else ' (from the smallest)') + '.'))
    start, end = sum(r['organites_depart'] for r in rows), sum(r['organites'] for r in rows)
    if start:
        out.append(L(f"Le nuage de départ en comptait déjà {start} (la mesure en voit dans du simple bruit) ; à la fin : {end}."
                     + (' Pas plus qu’au départ : rien ne dit que la dynamique en fabrique.' if end <= start else ''),
                     f"The starting cloud already had {start} (the measure sees some in plain noise); at the end: {end}."
                     + (' No more than at the start: nothing says the dynamics make any.' if end <= start else '')))
    if not scale_changes(rows) and len(rows) > 1:
        out.append(L('Aucun changement d’échelle net : par case, les nombres se ressemblent d’une taille à l’autre, au bruit de comptage près.',
                     'No clear change of scale: per cell, the numbers look alike from one size to the next, within counting noise.'))
    for k, a, b, x, y in scale_changes(rows):
        w = WORDS[k]
        if x == 0:
            out.append(L(f'{w} : apparaissent entre {a} et {b} ({y} pour 100 000 cases).', f'{w}: appear between {a} and {b} ({y} per 100,000 cells).'))
        elif y == 0:
            out.append(L(f'{w} : disparaissent entre {a} et {b}.', f'{w}: gone between {a} and {b}.'))
        else:
            out.append(L(f'{w} : {x} → {y} pour 100 000 cases entre {a} et {b} (× {y / x:.2f}).', f'{w}: {x} → {y} per 100,000 cells between {a} and {b} (× {y / x:.2f}).'))
    big = max(rows, key=lambda r: r['part_du_monde'])
    if big['part_du_monde'] >= .25:
        out.append(L(f"À {big['cote']}, un seul corps tient {100 * big['part_du_monde']:.0f} % de son monde : une mer plus qu’un corps.",
                     f"At {big['cote']}, one body holds {100 * big['part_du_monde']:.0f} % of its world: a sea more than a body."))
    return out


class Run(QThread):
    def __init__(self, how, rungs, folder, look):
        super().__init__()
        self.how, self.rungs, self.folder, self.look = how, rungs, folder, look
        self.stop, self.paused, self.t, self.ms, self.error = False, False, 0, None, None
        self.rows, self.now, self.done_worlds, self.total = [], '', 0, sum(k for _, k, _ in rungs)
        self.finished = False

    def world(self, n, k, d):
        """One world of the rung: stepped to the end, looked into every `every` steps. Returns its summary."""
        from primordial.app.regard import level_of, shrink_rgba
        from primordial.organites import Inflexions
        h = self.how
        u = make_world(n, h['source'], h['density'], h['grain'], h['seed'] + 1000 * n + k)
        turns, first, n_turns, last, start = Inflexions(), None, 0, None, None
        self.now = L(f'cube de {n}, monde {k + 1}', f'cube of {n}, world {k + 1}')
        self.look.start(self.now, d / f'cote_{n:03d}_tirage_{k + 1}', every=h['every'])
        with open(d / f'cote_{n:03d}_tirage_{k + 1}.csv', 'w', encoding='utf-8') as f:
            f.write('pas,corps,creux,membranes,organites,plus_grand,matiere\n')
            t = 0
            while t <= h['steps'] and not self.stop:
                if self.paused:
                    time.sleep(.1)
                    continue
                if t % h['every'] == 0 or t == h['steps']:
                    m = last = measures(u)
                    happened = []
                    for key in ('corps', 'organites', 'plus_grand'):
                        way = turns.tell(key, m[key])
                        if way:
                            n_turns += 1
                            happened.append(f"{dict(corps=WORDS['corps'], organites=WORDS['organites'], plus_grand=L('le plus grand corps', 'the largest body'))[key]} "
                                            + (L('se met à monter', 'starts to rise') if way == 'rise' else L('se met à baisser', 'starts to fall')))
                    if start is None:
                        start = m                                      # the cloud itself, before any step: the control
                    elif first is None and m['organites'] > start['organites']:
                        first = t
                        happened.append(L('plus d’organites qu’au départ', 'more organelles than at the start'))
                    if happened:
                        with open(d / 'tournants.txt', 'a', encoding='utf-8') as g:
                            g.write(''.join(f'{n}\t{k + 1}\t{t}\t{e}\n' for e in happened))
                    f.write(f"{t},{m['corps']},{m['creux']},{m['membranes']},{m['organites']},{m['plus_grand']},{m['matiere']:.9g}\n")
                    f.flush()
                    T = u.A.sum(axis=0)
                    self.look.feed(t, rgba=shrink_rgba(u.rgba(level_of(T), 1.2, self.look.view())), measures={key: m[key] for key, _, _ in SERIES},
                                   events=happened)
                if t == h['steps']:
                    break
                t0 = time.time()
                u.step()
                t += 1
                dt = (time.time() - t0) * 1000
                self.t, self.ms = t, dt if self.ms is None else .8 * self.ms + .2 * dt
        return None if self.stop or last is None else dict(fin=last, depart=start, premier_organite=first, tournants=n_turns)

    def run(self):
        try:
            k = 1
            while (self.folder / f'echelle_{k:03d}').exists():
                k += 1
            d = self.folder / f'echelle_{k:03d}'
            d.mkdir(parents=True)
            self.where = d
            (d / 'reglages.json').write_text(json.dumps(dict(format='echelle/1', **self.how, echelons=[[n, w] for n, w, _ in self.rungs]),
                                                        ensure_ascii=False, indent=1), encoding='utf-8')
            for n, worlds, _ in self.rungs:
                looks = []
                for w in range(worlds):
                    if self.stop:
                        break
                    r = self.world(n, w, d)
                    if r:
                        looks.append(r)
                        self.done_worlds += 1
                if self.stop or not looks:
                    break
                self.rows.append(rung_row(n, looks))
                cols = list(self.rows[0])
                (d / 'echelle.csv').write_text(','.join(cols) + '\n' + ''.join(','.join('' if r[c] is None else str(r[c]) for c in cols) + '\n' for r in self.rows),
                                               encoding='utf-8')
            self.finished = not self.stop
        except MemoryError:
            self.error = L('Pas assez de mémoire pour ce cube : retirez le plus grand côté.', 'Not enough memory for this cube: remove the largest side.')
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'


def table(rows):
    """The rungs as a small HTML table."""
    head = ''.join(f'<th align="right">&nbsp;{h}&nbsp;</th>' for h in (L('côté', 'side'), L('mondes', 'worlds'), L('corps', 'bodies'), L('à membrane', 'membrane'),
                                                                     L('organites au départ', 'organelles at the start'), L('à la fin', 'at the end'), L('/ 100 000 cases', '/ 100,000 cells'),
                                                                     L('le plus grand', 'the largest'), L('plus qu’au départ dès le pas', 'more than at the start from step')))
    body = ''.join('<tr>' + ''.join(f'<td align="right">&nbsp;{v}&nbsp;</td>' for v in (
        r['cote'], r['mondes'], r['corps'], r['membranes'], r['organites_depart'], r['organites'], r['organites_par_100k'], f"{r['plus_grand']:,}".replace(',', ' '),
        '—' if r['premier_organite'] is None else r['premier_organite'])) + '</tr>' for r in rows)
    return f'<table cellspacing="0"><tr>{head}</tr>{body}</table>'


class Panel(QWidget):
    def __init__(self, main):
        super().__init__()
        from primordial.app.regard import Regard
        from primordial.espace_ouvert import gliders
        self.main, self.run_ = main, None
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        note = QLabel(L('<b>Échelle des tailles</b><br>La même recette (un nuage de matière) dans des cubes de plus en plus grands. La '
                        'matière par case est la même partout : seule la place change. À volume égal, plusieurs petits mondes valent '
                        'un grand : ce que le grand a de plus est alors un effet de la taille. Les seuils sont des propositions.',
                        '<b>Scale ladder</b><br>The same recipe (a cloud of matter) in larger and larger cubes. The matter per cell is '
                        'the same everywhere: only the room changes. At equal volume, several small worlds stand for one large: what '
                        'the large one has more is then an effect of size. The thresholds are proposals.'))
        note.setWordWrap(True)
        left.addWidget(note)
        self.rules = QComboBox()
        for k in (1, 2, 3):
            self.rules.addItem(L(f'Un tirage au hasard (graine {k}), plusieurs souches', f'A random draw (seed {k}), several strains'), f'tirage:{k}')
        for code, name in gliders():
            self.rules.addItem(L(f'Le monde de {name} ({code})', f'The world of {name} ({code})'), code)
        self.sides = QLineEdit('32 48 64 96')
        self.sides.setToolTip(L('Les côtés des cubes, séparés par des espaces. Sur une grosse machine : 128, 192…',
                                'The sides of the cubes, separated by spaces. On a big machine: 128, 192…'))
        self.density, self.grain = QDoubleSpinBox(), QDoubleSpinBox()
        self.density.setDecimals(3)
        self.density.setRange(.001, 2.)
        self.density.setSingleStep(.01)
        self.density.setValue(.05)
        self.grain.setRange(1., 40.)
        self.grain.setValue(6.)
        self.seed, self.steps, self.every, self.budget = QSpinBox(), QSpinBox(), QSpinBox(), QSpinBox()
        self.seed.setRange(1, 999999)
        self.steps.setRange(50, 100000)
        self.steps.setSingleStep(50)
        self.steps.setValue(300)
        self.every.setRange(5, 1000)
        self.every.setValue(25)
        self.budget.setRange(0, 100000)
        self.budget.setValue(30)
        self.budget.setSuffix(' min')
        self.budget.setSpecialValueText(L('sans limite', 'no limit'))
        self.budget.setToolTip(L('Les échelons qui feraient dépasser ce temps ne sont pas lancés (0 : sans limite)',
                                 'The rungs that would pass this time are not run (0: no limit)'))
        self.equal = QCheckBox(L('À volume égal (plusieurs petits mondes pour un grand)', 'At equal volume (several small worlds for one large)'))
        self.equal.setChecked(True)
        for label, w in ((L('Les règles', 'The rules'), self.rules), (L('Les côtés des cubes', 'The sides of the cubes'), self.sides),
                         (L('Matière par case, en moyenne', 'Matter per cell, on average'), self.density), (L('Grain du nuage (cases)', 'Grain of the cloud (cells)'), self.grain),
                         (L('Graine', 'Seed'), self.seed), (L('Pas par monde', 'Steps per world'), self.steps),
                         (L('Un regard tous les … pas', 'A look every … steps'), self.every), (L('Temps à ne pas dépasser', 'Time not to pass'), self.budget)):
            left.addWidget(QLabel(label))
            left.addWidget(w)
        left.addWidget(self.equal)
        self.guess = QLabel()
        self.guess.setWordWrap(True)
        left.addWidget(self.guess)
        self.go = QPushButton(L('Monter l’échelle', 'Climb the ladder'))
        self.go.clicked.connect(self.toggle)
        left.addWidget(self.go)
        left.addStretch(1)
        box = QWidget()
        box.setLayout(left)
        box.setMaximumWidth(400)
        lay.addWidget(box)
        right = QVBoxLayout()
        self.look = Regard()
        self.look.set_series(SERIES)
        self.look.start(L('Choisissez la recette, puis Monter l’échelle.', 'Choose the recipe, then Climb the ladder.'))
        right.addWidget(self.look, 1)
        self.say = QLabel()
        self.say.setWordWrap(True)
        right.addWidget(self.say)
        lay.addLayout(right, 1)
        for w in (self.sides, ):
            w.textChanged.connect(self.estimate)
        for w in (self.steps, self.budget):
            w.valueChanged.connect(self.estimate)
        self.equal.toggled.connect(self.estimate)
        self.timer = QTimer(self, interval=500)
        self.timer.timeout.connect(self.tick)
        self.timer.start()
        self.estimate()

    def ms_of(self):
        """(a function side -> ms a step, measured here or not)."""
        from primordial import machine, nuages
        try:
            m = machine.newest(self.main.data_folder())
        except Exception:
            m = None
        if m:
            return (lambda n: machine.cost(m, n)[0]), True
        return (lambda n: nuages.estimate(n)[1] * 1000), False

    def rungs(self):
        sides = parse_sides(self.sides.text())
        if not sides:
            return [], [], False
        ms, measured = self.ms_of()
        rows = plan(sides, self.steps.value(), draws_for(sides, self.equal.isChecked()), ms)
        return within(rows, self.budget.value()), rows, measured

    def estimate(self, *_):
        kept, rows, measured = self.rungs()
        if not rows:
            self.guess.setText(L('Donnez au moins un côté (16 ou plus).', 'Give at least one side (16 or more).'))
            return
        bits = []
        for n, k, s in rows:
            on = (n, k, s) in kept
            text = L(f"{n} : {k} monde(s), environ {s / 60:.1f} min", f"{n}: {k} world(s), about {s / 60:.1f} min")
            bits.append(text if on else f"<span style='color:#d9822b'>{text} " + L('(hors du temps donné : pas lancé)', '(past the time given: not run)') + '</span>')
        self.guess.setText('<br>'.join(bits) + '<br>' + (L('Temps mesurés sur cet ordinateur.', 'Times measured on this computer.') if measured else
                                                         L('Temps estimés sur le petit ordinateur du labo : mesurez celui-ci (onglet Nuages) pour savoir.',
                                                           'Times guessed from the lab\'s small computer: measure this one (Clouds tab) to know.')))

    def toggle(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            return
        kept, _rows, _ = self.rungs()
        if not kept:
            return
        folder = Path(self.main.data_folder()) / 'echelle'
        folder.mkdir(parents=True, exist_ok=True)
        how = dict(source=self.rules.currentData(), density=self.density.value(), grain=self.grain.value(), seed=self.seed.value(),
                   steps=self.steps.value(), every=self.every.value(), volume_egal=self.equal.isChecked())
        self.run_ = Run(how, kept, folder, self.look)
        self.main.with_workers(self.run_)
        self.run_.start()
        self.go.setText(L('Arrêter', 'Stop'))

    def tick(self):
        r = self.run_
        if r is None:
            return
        if r.error:
            self.say.setText(r.error)
        elif r.rows:
            self.say.setText(table(r.rows) + ('<br>' + '<br>'.join(tell(r.rows)) if r.finished and len(r.rows) > 1 else
                                              '' if r.finished else '<br>' + L(f'en cours : {r.now}, pas {r.t}', f'running: {r.now}, step {r.t}')))
        else:
            self.say.setText(L(f'en cours : {r.now}, pas {r.t}', f'running: {r.now}, step {r.t}'))
        if not r.isRunning():
            self.go.setText(L('Monter l’échelle', 'Climb the ladder'))

    def running(self):
        r = self.run_
        if r is None or not r.isRunning():
            return []
        done = (r.done_worlds + min(1., r.t / max(r.how['steps'], 1))) / max(r.total, 1)
        return [(L('Échelle : ', 'Ladder: ') + r.now, r.t, r.ms, r.paused, lambda: setattr(r, 'paused', not r.paused), None,
                 dict(grab=self.look.newest_picture, progress=min(done, 1.), slow_ok=True, actions=[(L('Arrêter', 'Stop'), lambda: setattr(r, 'stop', True))]))]

    def stop_all(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            self.run_.wait(60000)
        self.look.stop()


def make(main):
    return Panel(main)
