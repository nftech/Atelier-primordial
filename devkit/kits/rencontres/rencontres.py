"""Table of meetings (kit 'rencontres', dev kit 1.2.3, for kit 1.25.8): every pair of gliders, in the four meetings,
run one after the other, and each run given ONE word for what came out. The table is the object to study, as the
tables of collisions are for Conway's Game of Life: a first try at the rules of the game in this family of models.

It builds on the kit Mirrors and mixes (devkit/kits/miroirs/, its build_mix): each glider is grown alone in its own
world, then the two are placed in one world, the HOST's physics (A's), the guest keeping its own rule when the engine
allows it. The four meetings: head-on, B behind A, crossing at a right angle, born side by side.

The words, and the test a program applies for each (ALL PROPOSALS, the numbers below are the thresholds):

  two bodies at the end
    pass            both travel, each heading kept within TURN degrees, each one's matter kept within KEEP
    together        something changed (a heading or the matter) and the distance between them stopped changing
                    (less than STUCK cells over the tail): they go on as a pair
    deflected       both travel, and a heading turned by more than TURN degrees
    exchange        both travel, headings kept, but a body's matter changed by more than KEEP
    one stops       one travels, the other does not
    both still      neither travels
  one body at the end
    one left        it holds less than WHOLE of all the matter: the other went to haze
    merged, travels it holds the matter of both and travels
    new kind        merged, travels, and its size and its speed are both off by more than NEW from both parents
    merged, still   it holds the matter of both and does not travel
  split             more bodies than were placed
  dissolved         no body left: the matter is haze

« Travels »: over the last TAIL steps, at least TRAVEL cells per 100 steps, and straight (net over path at least
STRAIGHT). Every number the word was decided from is kept in table.csv, so the words can be changed and the table
read again without running anything. A « new kind » or a « merged, travels » keeps its final world (etat_final.npz).
An outcome seen once is a lead: before it is called anything, run it again at dt/2 and on a finer grid (Robustness
tab). Nothing here is declared alive.

Saved in <data folder>/rencontres/<run>/: reglages.json, table.csv, table.html, a folder per run with its moments.
"""
import json
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QThread, QTimer, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton,
                               QSpinBox, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

try:
    from primordial.i18n import chosen as _chosen
except ImportError:
    def _chosen():
        return 'fr'


def L(fr, en):
    return fr if _chosen() == 'fr' else en


TOOL = dict(key='rencontres', prise='planeur', nom=L('Table des rencontres', 'Table of meetings'),
            quoi=L('Chaque paire de planeurs, dans les quatre rencontres, et un mot pour ce qui en sort : la table du jeu',
                   'Every pair of gliders, in the four meetings, and a word for what comes out: the table of the game'))
TURN, KEEP, STUCK, WHOLE, NEW = 15., .05, 2., .75, .20        # PROPOSALS (degrees, shares, cells, share, share)
TRAVEL, STRAIGHT, TAIL, JUMP = .5, .5, 200, 5.                  # PROPOSALS (cells per 100 steps, share, steps, cells a look)
EVERY = 10                                                       # a look every 10 steps
WORDS = dict(passe=L('se croisent', 'pass'), echange=L('échange', 'exchange'), devie=L('déviés', 'deflected'), ensemble=L('ensemble', 'together'),
             un_arret=L('un s’arrête', 'one stops'), immobiles=L('immobiles', 'both still'), un_reste=L('un seul reste', 'one left'),
             fusion_voyage=L('fusion, voyage', 'merged, travels'), nouveau=L('nouvelle sorte', 'new kind'), fusion_immobile=L('fusion, immobile', 'merged, still'),
             division=L('division', 'split'), dissous=L('dissous', 'dissolved'))
COLOURS = dict(passe='#3a4a5c', echange='#3d6a8a', devie='#5a6fb0', ensemble='#2f8f7a', un_arret='#8a7a3d', immobiles='#5c5c5c', un_reste='#8a5a3d',
               fusion_voyage='#7a5fc0', nouveau='#b04fd0', fusion_immobile='#6a4a6a', division='#c06a8a', dissous='#3a3a3a')
INTERESTING = ('nouveau', 'fusion_voyage', 'ensemble', 'division')


def mirrors():
    """The kit Mirrors and mixes, as a module: installed beside this one (the all-in-one), or in the dev kit."""
    try:
        from primordial.ajouts import miroirs
        return miroirs
    except ImportError:
        import importlib.util
        path = Path(__file__).resolve().parent.parent / 'miroirs' / 'miroirs.py'
        spec = importlib.util.spec_from_file_location('miroirs', path)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m


# ---------- the bodies of a look
def bodies_of(A, G, rule, thr=None, min_cells=None):
    """[dict(c: centre (3,), m: matter, g: share carrying the guest's rule, cells)] of a world, faces joining."""
    from primordial import corps
    T = A.sum(axis=0)
    lab = corps.label(T > (corps.THR if thr is None else thr))
    k = int(lab.max())
    if not k:
        return []
    n = T.shape[0]
    flat = lab.ravel()
    cells = np.bincount(flat, minlength=k + 1)
    matter = np.bincount(flat, weights=T.ravel(), minlength=k + 1)
    guest = np.bincount(flat, weights=(T * (G == rule)).ravel(), minlength=k + 1)
    ang = 2 * np.pi * np.arange(n) / n
    centre = np.zeros((k + 1, 3))
    for ax in range(3):
        shape = [1, 1, 1]
        shape[ax] = n
        co = np.bincount(flat, weights=(T * np.cos(ang).reshape(shape)).ravel(), minlength=k + 1)
        si = np.bincount(flat, weights=(T * np.sin(ang).reshape(shape)).ravel(), minlength=k + 1)
        centre[:, ax] = (np.arctan2(si, co) * n / (2 * np.pi)) % n
    least = corps.MIN_CELLS if min_cells is None else min_cells
    return [dict(c=centre[i].copy(), m=float(matter[i]), g=float(guest[i] / max(matter[i], 1e-12)), cells=int(cells[i]))
            for i in range(1, k + 1) if cells[i] >= least]


def apart(a, b, n):
    """The vector from a to b, the short way round a cube of side n whose faces join."""
    d = np.asarray(b, float) - np.asarray(a, float)
    return (d + n / 2) % n - n / 2


def path_back(looks, i, n, tail=TAIL, jump=JUMP):
    """The centres of end body i followed back through the looks [(t, bodies)], nearest body each time (at most
    `jump` cells a look), over the last `tail` steps: [(t, centre)] oldest first."""
    t_end, last = looks[-1]
    out = [(t_end, last[i]['c'])]
    for t, bodies in reversed(looks[:-1]):
        if t_end - t > tail or not bodies:
            break
        d = [float(np.linalg.norm(apart(out[-1][1], b['c'], n))) for b in bodies]
        k = int(np.argmin(d))
        if d[k] > jump:
            break
        out.append((t, bodies[k]['c']))
    return out[::-1]


def motion(path, n):
    """(speed in cells per 100 steps, straightness, heading as a unit vector or None) of a path [(t, centre)]."""
    if len(path) < 2 or path[-1][0] == path[0][0]:
        return 0., 0., None
    steps = [apart(a[1], b[1], n) for a, b in zip(path, path[1:])]
    net = np.sum(steps, axis=0)
    length = float(sum(np.linalg.norm(s) for s in steps))
    gone = float(np.linalg.norm(net))
    return gone / (path[-1][0] - path[0][0]) * 100, (gone / length if length > 1e-9 else 0.), (net / gone if gone > 1e-9 else None)


def angle(a, b):
    """Degrees between two headings (None when either is missing)."""
    if a is None or b is None:
        return None
    c = float(np.dot(a, b) / max(np.linalg.norm(a) * np.linalg.norm(b), 1e-12))
    return float(np.degrees(np.arccos(np.clip(c, -1, 1))))


def travels(speed, straight):
    return speed >= TRAVEL and straight >= STRAIGHT


def outcome(end, parents, total, drift=None):
    """(word key, facts): ONE word for a meeting. `end`: the bodies at the end, each dict(m, g, cells, speed,
    straight, heading); `parents`: dict(a=, b=) each dict(m, cells, speed, heading), b the guest; `total`: all the
    matter; `drift`: how much the distance between two end bodies changed over the tail (cells), when there are two."""
    facts = dict(corps_fin=len(end))
    if not end:
        return 'dissous', facts
    if len(end) > 2:
        return 'division', facts
    if len(end) == 1:
        b = end[0]
        moving = travels(b['speed'], b['straight'])
        facts.update(part_matiere=round(b['m'] / max(total, 1e-12), 4), vitesse=round(b['speed'], 3))
        if b['m'] < WHOLE * total:
            return 'un_reste', facts
        if not moving:
            return 'fusion_immobile', facts
        off = all(abs(b['cells'] / max(p['cells'], 1) - 1) > NEW and abs(b['speed'] / max(p['speed'], 1e-9) - 1) > NEW for p in parents.values())
        return ('nouveau' if off else 'fusion_voyage'), facts
    x, y = sorted(end, key=lambda b: b['g'])                    # the one that carries the guest's rule most is B
    moving = [travels(b['speed'], b['straight']) for b in (x, y)]
    turn = [angle(b['heading'], p['heading']) for b, p in ((x, parents['a']), (y, parents['b']))]
    kept = [b['m'] / max(p['m'], 1e-12) - 1 for b, p in ((x, parents['a']), (y, parents['b']))]
    facts.update(vitesse_a=round(x['speed'], 3), vitesse_b=round(y['speed'], 3), virage_a=None if turn[0] is None else round(turn[0], 1),
                 virage_b=None if turn[1] is None else round(turn[1], 1), matiere_a=round(kept[0], 4), matiere_b=round(kept[1], 4),
                 ecart_change=None if drift is None else round(drift, 2))
    if not any(moving):
        return 'immobiles', facts
    if not all(moving):
        return 'un_arret', facts
    turned = any(t is not None and t > TURN for t in turn)
    traded = any(abs(k) > KEEP for k in kept)
    if not turned and not traded:                               # untouched, even side by side at the same speed
        return 'passe', facts
    if drift is not None and abs(drift) < STUCK:
        return 'ensemble', facts
    return ('devie' if turned else 'echange'), facts


def judge(looks, n, parents, total):
    """The word of a run from its looks [(t, bodies)]."""
    end = [dict(b) for b in looks[-1][1]]
    paths = [path_back(looks, i, n) for i in range(len(end))]
    for b, p in zip(end, paths):
        b['speed'], b['straight'], b['heading'] = motion(p, n)
    drift = None
    if len(end) == 2 and min(len(p) for p in paths) >= 2:
        k = min(len(paths[0]), len(paths[1]))
        d0 = float(np.linalg.norm(apart(paths[0][-k][1], paths[1][-k][1], n)))
        d1 = float(np.linalg.norm(apart(paths[0][-1][1], paths[1][-1][1], n)))
        drift = d1 - d0
    return outcome(end, parents, total, drift)


def pairs_of(codes, with_self=True):
    """Every pair (A, B) of the codes, A before B in the list, and each with itself when asked."""
    return [(a, b) for i, a in enumerate(codes) for b in codes[i if with_self else i + 1:]]


def page(rows, names, meetings, title):
    """The table as a page of its own (table.html): a line a pair, a column a meeting, a word in each."""
    labels = dict(meetings)
    head = ''.join(f'<th>{labels[m]}</th>' for m, _ in meetings)
    lines = []
    seen = []
    for r in rows:
        key = (r['a'], r['b'], r['hote'])
        if key not in seen:
            seen.append(key)
    for a, b, host in seen:
        cells = ''
        for m, _ in meetings:
            r = next((x for x in rows if (x['a'], x['b'], x['hote'], x['rencontre']) == (a, b, host, m)), None)
            cells += f"<td style='background:{COLOURS[r['mot']]}'>{WORDS[r['mot']]}</td>" if r else '<td></td>'
        lines.append(f"<tr><th style='text-align:left'>{names.get(a, a)} × {names.get(b, b)}<br><small>" + L('monde de ', 'world of ') + f"{names.get(a if host == 'a' else b, '')}</small></th>{cells}</tr>")
    return ('<!doctype html><meta charset="utf-8"><title>' + title + '</title><style>body{background:#0f1218;color:#e6e9ef;font-family:sans-serif}'
            'table{border-collapse:collapse}td,th{border:1px solid #2a3140;padding:6px 10px}td{color:#fff;text-align:center}small{color:#9aa5ad}</style>'
            f'<h2>{title}</h2><table><tr><th></th>{head}</tr>' + ''.join(lines) + '</table><p><small>'
            + L('Les mots et les seuils sont des propositions : voir table.csv pour les nombres. Rien n’est déclaré vivant.',
                'Words and thresholds are proposals: see table.csv for the numbers. Nothing is declared alive.') + '</small></p>')


class Run(QThread):
    def __init__(self, how, folder, look):
        super().__init__()
        self.how, self.folder, self.look = how, folder, look
        self.stop, self.paused, self.t, self.ms, self.error = False, False, 0, None, None
        self.rows, self.k, self.now, self.finished = [], 0, '', False
        self.plan = [(a, b, host, m) for a, b in how['pairs'] for host in how['hosts'] for m in how['meetings']]
        self.total = len(self.plan)

    def one(self, k, a, b, host, meeting, d, grown):
        from primordial.app.regard import level_of, shrink_rgba
        M, h = self.M, self.how
        u, _W, info = M.build_mix(self.entries[a], self.entries[b], host=host, meeting=meeting, n=h['side'], gap=h['gap'], warm=h['warm'],
                                  bodies=(grown[a], grown[b]))
        rule, n, total = info['regle'], h['side'], float(u.A.sum())
        folder = d / f'{k + 1:03d}_{a}_{b}_{host}_{meeting}'
        self.now = f'{a} × {b} · {dict(M.MEETINGS)[meeting]}'
        self.look.start(self.now, folder, every=50)
        looks, t = [], 0
        while not self.stop:
            if self.paused:
                time.sleep(.1)
                continue
            if t % EVERY == 0 or t == h['steps']:
                looks.append((t, bodies_of(u.A, u.G, rule)))
                if t % (2 * EVERY) == 0 or t == h['steps']:
                    T = u.A.sum(axis=0)
                    m = M.measure_mix(u, rule)
                    self.look.feed(t, rgba=shrink_rgba(M.colours_mix(u, rule, level_of(T))), measures={key: m[key] for key, _, _ in M.SERIES_MIX if key in m})
            if t >= h['steps']:
                break
            t0 = time.time()
            u.step()
            t += 1
            dt = (time.time() - t0) * 1000
            self.t, self.ms = t, dt if self.ms is None else .8 * self.ms + .2 * dt
        if self.stop:
            return None
        first = sorted(looks[0][1], key=lambda x: x['g'])
        speed = lambda code: grown[code][2] / max(h['warm'], 1) * 100
        cells = lambda code: int((grown[code][0].sum(axis=0) > .1).sum())
        pa = dict(m=first[0]['m'] if len(first) == 2 else total / 2, cells=cells(a), speed=speed(a), heading=np.array(info['cap_a']))
        pb = dict(m=first[-1]['m'] if len(first) == 2 else total / 2, cells=cells(b), speed=speed(b), heading=np.array(info['cap_b']))
        parents = dict(a=pa, b=pb) if host == 'a' else dict(a=pb, b=pa)        # 'a' here is the host's body, 'b' the guest's
        word, facts = judge(looks, n, parents, total)
        if word in ('nouveau', 'fusion_voyage'):
            np.savez_compressed(folder / 'etat_final.npz', A=u.A, G=u.G, pas=t)
        return dict(a=a, b=b, hote=host, rencontre=meeting, mot=word, regle_invitee=info['regle_invitee'], corps_depart=len(first), dossier=folder.name,
                    derive=abs(float(u.A.sum()) / total - 1), **facts)

    def run(self):
        try:
            from primordial import tournoi as T
            self.M = mirrors()
            h = self.how
            k = 1
            while (self.folder / f'table_{k:03d}').exists():
                k += 1
            d = self.folder / f'table_{k:03d}'
            d.mkdir(parents=True)
            self.where = d
            (d / 'reglages.json').write_text(json.dumps(dict(format='rencontres/1', seuils=dict(TURN=TURN, KEEP=KEEP, STUCK=STUCK, WHOLE=WHOLE, NEW=NEW, TRAVEL=TRAVEL,
                                                                                               STRAIGHT=STRAIGHT, TAIL=TAIL), **h), ensure_ascii=False, indent=1), encoding='utf-8')
            codes = sorted({c for p in h['pairs'] for c in p})
            self.entries, grown = {}, {}
            for c in codes:                                    # each glider grown once, alone, in its own world
                if self.stop:
                    return
                self.now = L(f'{c} grandit seul', f'{c} grows alone')
                self.entries[c] = T.entry_of(c)
                grown[c] = self.M.grown(self.entries[c], h['warm'])
            cols = ['a', 'b', 'hote', 'rencontre', 'mot', 'regle_invitee', 'corps_depart', 'corps_fin', 'part_matiere', 'vitesse', 'vitesse_a', 'vitesse_b',
                    'virage_a', 'virage_b', 'matiere_a', 'matiere_b', 'ecart_change', 'derive', 'dossier']
            for i, (a, b, host, m) in enumerate(self.plan):
                if self.stop:
                    break
                self.k = i
                r = self.one(i, a, b, host, m, d, grown)
                if r is None:
                    break
                self.rows.append(r)
                (d / 'table.csv').write_text(','.join(cols) + '\n' + ''.join(','.join('' if x.get(c) is None else str(x.get(c)) for c in cols) + '\n' for x in self.rows),
                                             encoding='utf-8')
                (d / 'table.html').write_text(page(self.rows, h['names'], self.M.MEETINGS, L('Table des rencontres', 'Table of meetings')), encoding='utf-8')
            self.finished = not self.stop
        except Exception as e:
            self.error = f'{type(e).__name__}: {e}'


class Panel(QWidget):
    def __init__(self, main):
        super().__init__()
        from primordial.app.regard import Regard
        from primordial.espace_ouvert import gliders
        self.main, self.run_, self.shown = main, None, 0
        self.M = mirrors()
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        note = QLabel(L('<b>Table des rencontres</b><br>Chaque paire des planeurs cochés, dans les rencontres cochées, l’une après l’autre ; '
                        'pour chacune, un mot : se croisent, déviés, fusion, nouvelle sorte… C’est la table du jeu, à lire comme les tables '
                        'de collisions du Jeu de la vie. Les mots et les seuils sont des propositions ; tous les nombres sont gardés.',
                        '<b>Table of meetings</b><br>Every pair of the gliders ticked, in the meetings ticked, one after the other; for each, '
                        'a word: pass, deflected, merged, new kind… It is the table of the game, to read as the collision tables of the '
                        'Game of Life. Words and thresholds are proposals; every number is kept.'))
        note.setWordWrap(True)
        left.addWidget(note)
        self.names = dict(gliders())
        self.list = QListWidget()
        for i, (code, name) in enumerate(self.names.items()):
            it = QListWidgetItem(f'{name} ({code})')
            it.setData(Qt.ItemDataRole.UserRole, code)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if i < 3 else Qt.CheckState.Unchecked)
            self.list.addItem(it)
        self.list.setMaximumHeight(170)
        self.list.itemChanged.connect(self.estimate)
        left.addWidget(QLabel(L('Les planeurs', 'The gliders')))
        left.addWidget(self.list)
        self.meet = []
        for key, label in self.M.MEETINGS:
            c = QCheckBox(label)
            c.setChecked(True)
            c.toggled.connect(self.estimate)
            c.key = key
            self.meet.append(c)
            left.addWidget(c)
        self.selfs = QCheckBox(L('Aussi chaque planeur avec lui-même', 'Also each glider with itself'))
        self.selfs.setChecked(True)
        self.both = QCheckBox(L('Dans le monde de chacun des deux (deux fois plus de courses)', 'In the world of each of the two (twice as many runs)'))
        for c in (self.selfs, self.both):
            c.toggled.connect(self.estimate)
            left.addWidget(c)
        self.side = QComboBox()
        for n in (48, 64, 80, 96, 128):
            self.side.addItem(L(f'cube de {n}', f'cube of {n}'), n)
        self.gap, self.steps, self.budget = QSpinBox(), QSpinBox(), QSpinBox()
        self.gap.setRange(8, 120)
        self.gap.setValue(20)
        self.steps.setRange(TAIL + 50, 100000)
        self.steps.setSingleStep(100)
        self.steps.setValue(600)
        self.budget.setRange(0, 100000)
        self.budget.setValue(60)
        self.budget.setSuffix(' min')
        self.budget.setSpecialValueText(L('sans limite', 'no limit'))
        for label, w in ((L('Le monde', 'The world'), self.side), (L('Écart au départ (cases)', 'Gap at the start (cells)'), self.gap),
                         (L('Pas par rencontre', 'Steps per meeting'), self.steps), (L('Temps à ne pas dépasser', 'Time not to pass'), self.budget)):
            row = QHBoxLayout()
            row.addWidget(QLabel(label))
            row.addWidget(w, 1)
            left.addLayout(row)
            (w.currentIndexChanged if isinstance(w, QComboBox) else w.valueChanged).connect(self.estimate)
        self.guess = QLabel()
        self.guess.setWordWrap(True)
        left.addWidget(self.guess)
        self.go = QPushButton(L('Remplir la table', 'Fill the table'))
        self.go.clicked.connect(self.toggle)
        left.addWidget(self.go)
        left.addStretch(1)
        box = QWidget()
        box.setLayout(left)
        box.setMaximumWidth(400)
        lay.addWidget(box)
        right = QVBoxLayout()
        self.table = QTableWidget(0, len(self.M.MEETINGS))
        self.table.setHorizontalHeaderLabels([label for _, label in self.M.MEETINGS])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.cellClicked.connect(self.replay)
        self.table.setToolTip(L('Cliquez un mot pour revoir cette rencontre', 'Click a word to see that meeting again'))
        self.table.setMaximumHeight(240)
        right.addWidget(self.table)
        self.look = Regard()
        self.look.view_box.clear()                             # one way to colour here: whose rule the matter carries
        self.look.view_box.addItem(L('vert : la règle de l’hôte · orange : celle de l’invité', 'green: the host\'s rule · orange: the guest\'s'), 'regles')
        self.look.set_series(self.M.SERIES_MIX)
        self.look.start(L('Cochez des planeurs, puis Remplir la table.', 'Tick some gliders, then Fill the table.'))
        right.addWidget(self.look, 1)
        self.say = QLabel()
        self.say.setWordWrap(True)
        right.addWidget(self.say)
        lay.addLayout(right, 1)
        self.timer = QTimer(self, interval=500)
        self.timer.timeout.connect(self.tick)
        self.timer.start()
        self.estimate()

    def how(self):
        codes = [self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count())
                 if self.list.item(i).checkState() == Qt.CheckState.Checked]
        return dict(pairs=pairs_of(codes, self.selfs.isChecked()), hosts=['a', 'b'] if self.both.isChecked() else ['a'],
                    meetings=[c.key for c in self.meet if c.isChecked()], side=self.side.currentData(), gap=self.gap.value(), steps=self.steps.value(),
                    warm=300, names={c: self.names[c] for c in codes})

    def runs(self, h):
        """The runs of a plan: a glider with itself is the same in both hosts."""
        return sum((1 if a == b else len(h['hosts'])) * len(h['meetings']) for a, b in h['pairs'])

    def estimate(self, *_):
        from primordial import machine, nuages
        h = self.how()
        n = self.runs(h)
        try:
            m = machine.newest(self.main.data_folder())
        except Exception:
            m = None
        ms = machine.cost(m, h['side'])[0] if m else nuages.estimate(h['side'])[1] * 1000
        minutes = n * h['steps'] * ms / 60000
        text = L(f"{len(h['pairs'])} paire(s), {n} rencontre(s) : environ {minutes:.0f} min", f"{len(h['pairs'])} pair(s), {n} meeting(s): about {minutes:.0f} min")
        text += L(' (mesuré sur cet ordinateur)', ' (measured on this computer)') if m else L(' (estimé : mesurez cet ordinateur, onglet Nuages)', ' (a guess: measure this computer, Clouds tab)')
        if self.budget.value() and minutes > self.budget.value():
            text += "<br><span style='color:#d9822b'>" + L('Plus que le temps donné : la table s’arrêtera à ce temps, ce qui est fait est gardé.',
                                                          'More than the time given: the table will stop at that time, what is done is kept.') + '</span>'
        self.guess.setText(text + '.')

    def toggle(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            return
        h = self.how()
        if not h['pairs'] or not h['meetings']:
            self.say.setText(L('Cochez au moins un planeur et une rencontre.', 'Tick at least one glider and one meeting.'))
            return
        h['pairs'] = [list(p) for p in h['pairs']]
        folder = Path(self.main.data_folder()) / 'rencontres'
        folder.mkdir(parents=True, exist_ok=True)
        self.run_ = Run(h, folder, self.look)
        self.run_.plan = [(a, b, host, m) for a, b in h['pairs'] for host in (h['hosts'] if a != b else ['a']) for m in h['meetings']]
        self.run_.total = len(self.run_.plan)
        self.t0, self.shown = time.time(), 0
        self.table.setRowCount(0)
        self.main.with_workers(self.run_)
        self.run_.start()
        self.go.setText(L('Arrêter', 'Stop'))

    def fill(self):
        r = self.run_
        keys = []
        for x in r.rows:
            if (x['a'], x['b'], x['hote']) not in keys:
                keys.append((x['a'], x['b'], x['hote']))
        self.table.setRowCount(len(keys))
        cols = [k for k, _ in self.M.MEETINGS]
        for i, (a, b, host) in enumerate(keys):
            self.table.setVerticalHeaderItem(i, QTableWidgetItem(f"{a} × {b}" + (L(' (monde de B)', " (B's world)") if host == 'b' else '')))
        for x in r.rows:
            it = QTableWidgetItem(WORDS[x['mot']])
            it.setBackground(QColor(COLOURS[x['mot']]))
            it.setForeground(QColor('#ffffff'))
            it.setData(Qt.ItemDataRole.UserRole, x['dossier'])
            it.setToolTip(', '.join(f'{k} = {v}' for k, v in x.items() if k not in ('dossier', 'mot') and v is not None))
            self.table.setItem(keys.index((x['a'], x['b'], x['hote'])), cols.index(x['rencontre']), it)
        self.shown = len(r.rows)

    def replay(self, row, col):
        it = self.table.item(row, col)
        r = self.run_
        if it is None or r is None or r.isRunning():
            return
        self.look.open(r.where / it.data(Qt.ItemDataRole.UserRole), f"{self.table.verticalHeaderItem(row).text()} · {self.table.horizontalHeaderItem(col).text()} : {it.text()}")

    def tick(self):
        r = self.run_
        if r is None:
            return
        if r.isRunning() and self.budget.value() and time.time() - self.t0 > self.budget.value() * 60:
            r.stop = True
        if len(r.rows) != self.shown:
            self.fill()
        if r.error:
            self.say.setText(r.error)
        else:
            counts = {}
            for x in r.rows:
                counts[x['mot']] = counts.get(x['mot'], 0) + 1
            tally = ' · '.join(f'{WORDS[k]} : {v}' for k, v in sorted(counts.items(), key=lambda kv: -kv[1]))
            head = L(f'{len(r.rows)} sur {r.total} · en cours : {r.now}, pas {r.t}', f'{len(r.rows)} of {r.total} · running: {r.now}, step {r.t}') if r.isRunning() else \
                L(f'Fini : {len(r.rows)} rencontres. Cliquez un mot pour la revoir.', f'Done: {len(r.rows)} meetings. Click a word to see it again.') if r.finished else \
                L(f'Arrêté à {len(r.rows)} sur {r.total} ; ce qui est fait est gardé.', f'Stopped at {len(r.rows)} of {r.total}; what is done is kept.')
            self.say.setText(head + ('<br>' + tally if tally else ''))
        if not r.isRunning():
            self.go.setText(L('Remplir la table', 'Fill the table'))

    def running(self):
        r = self.run_
        if r is None or not r.isRunning():
            return []
        done = (len(r.rows) + min(1., r.t / max(r.how['steps'], 1))) / max(r.total, 1)
        seen = sum(x['mot'] in INTERESTING for x in r.rows)
        return [(L('Rencontres : ', 'Meetings: ') + f'{len(r.rows)} / {r.total}' + (f' · {seen} ' + L('à voir', 'to see') if seen else ''), r.t, r.ms, r.paused,
                 lambda: setattr(r, 'paused', not r.paused), None,
                 dict(grab=self.look.newest_picture, progress=min(done, 1.), state='interesting' if seen else None, slow_ok=True,
                      actions=[(L('Arrêter', 'Stop'), lambda: setattr(r, 'stop', True))]))]

    def stop_all(self):
        if self.run_ and self.run_.isRunning():
            self.run_.stop = True
            self.run_.wait(60000)
        self.look.stop()


def make(main):
    return Panel(main)
