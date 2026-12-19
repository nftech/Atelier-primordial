"""Vesicle to dish (kit 'vesicule', dev kit 1.2.3, for kit 1.25.8): find a body with a membrane in a running world,
cut it out, and let it grow alone in a dish of its own.

Look: the live world, or a dish of the bench, is asked between two of its steps (also while paused) for its state and
its bodies (primordial/organites.py). Each body is listed with what it has: a hollow (a closed shell), a membrane (one
channel on the surface, another inside), organelles (enclosed pieces of another channel). Those with any of the three
are CANDIDATE vesicles, first in the list. The words and the thresholds are proposals, not findings.

Send: the chosen body, as it was at that look (the same step for the picture, the list and the cut), goes alone into a
new open box on the bench: only its matter and its rules, each cell keeping its own rule. A few cells around it come
along (the thin edge under the threshold), never another body. The box is fitted to the content, not the content to
the box: a cube that holds the body with room to move (machine.side_for), and what a step of it costs on this
computer when it has been measured. The source world goes on untouched: it is a copy that leaves.

Follow: every few seconds each vesicle sent is asked how it is: still one body, still a membrane, how many
organelles, how much of its matter is left. What changes and holds for three looks is written down.

Saved in <data folder>/vesicule/: envois.csv (what was sent, from where, at which step), suivi.csv (the follow-up),
evenements.txt. Nothing here is declared alive.
"""
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QHBoxLayout, QHeaderView, QLabel, QPushButton, QSpinBox,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

try:
    from primordial.i18n import chosen as _chosen
except ImportError:
    def _chosen():
        return 'fr'


def L(fr, en):
    return fr if _chosen() == 'fr' else en


TOOL = dict(key='vesicule', prise='monde', nom=L('Vésicule en boîte', 'Vesicle to dish'),
            quoi=L('Trouver un corps à membrane dans un monde qui tourne, le découper, le laisser grandir seul dans une boîte',
                   'Find a body with a membrane in a running world, cut it out, let it grow alone in a dish'))
MARGIN = 2                # PROPOSAL: cells taken around the body (its thin edge, under the threshold)
ROOM = 2.                 # PROPOSAL: the box is this many times the body across (an open box follows its body)
MOST_SIDE = 128           # a box larger than this is not made: said instead
SERIES = [('corps', L('corps', 'bodies'), False), ('candidats', L('vésicules candidates', 'candidate vesicles'), False)]


def extent(mask):
    """How many cells a mask spans along its widest axis, faces joining (a body across a face is not the whole cube)."""
    out = 0
    for ax in range(3):
        p = mask.any(axis=tuple(j for j in range(3) if j != ax))
        if not p.any():
            continue
        if p.all():
            out = max(out, len(p))
            continue
        gap, run = 0, 0
        for v in np.concatenate([p, p]):                   # the longest empty run, going round
            run = 0 if v else run + 1
            gap = max(gap, run)
        out = max(out, len(p) - min(gap, len(p)))
    return int(out)


def candidates(A):
    """(labels, bodies) of the channels A (C, n, n, n): organites.inside, each body with its matter, how far it spans
    (`etendue`) and whether it is a candidate vesicle (hollow, a membrane or organelles); candidates first, then by size."""
    from primordial import organites as O
    T = A.sum(axis=0)
    lab, found = O.inside(T, A)
    for b in found:
        m = lab == b['label']
        b['matiere'] = float(T[m].sum())
        b['etendue'] = extent(m)
        b['monde'] = b['etendue'] >= T.shape[0] - 1            # it goes right across the world: the sea, not a vesicle
        b['candidat'] = bool(b['hollow'] or b['membrane'] or b['organelles']) and not b['monde']
    found.sort(key=lambda b: (int(b['monde']), -int(b['candidat']), -int(b['membrane']), -int(b['organelles'] > 0), -int(b['hollow']), -b['cells']))
    return lab, found


def mask_of(lab, label, margin=MARGIN):
    """The body `label` with `margin` cells around it (faces joining), never a cell of another body."""
    m = lab == label
    g = m.copy()
    for _ in range(int(margin)):
        h = g.copy()
        for ax in range(3):
            h |= np.roll(g, 1, ax) | np.roll(g, -1, ax)
        g = h
    return g & ((lab == 0) | m)


def fit_side(cells_across):
    """The content first: the side of the box for a body that spans `cells_across` cells (machine.side_for, with
    ROOM times the body: an open box follows its body, so it needs less room than a closed world)."""
    from primordial import machine
    return machine.side_for(cells_across, 1, room=ROOM)


def cut(arrays, meta, lab, label, margin=MARGIN, side=None, name=None):
    """(arrays, meta, side, matter) of a new open box holding the body `label` alone. The side is fitted to the body
    unless one is given; a body that does not fit gets the next size up. ValueError when it would pass MOST_SIDE."""
    from primordial import espace_ouvert as EO
    keep = mask_of(lab, label, margin)
    s = int(side or fit_side(extent(keep)))
    while True:
        if s > MOST_SIDE:
            raise ValueError(L(f'ce corps demande une boîte de plus de {MOST_SIDE} de côté : trop pour cet outil',
                               f'this body asks for a box of more than {MOST_SIDE} a side: too much for this tool'))
        try:
            a2, m2 = EO.open_start(arrays, meta, keep, s, name=name)
            return a2, m2, s, float(np.asarray(a2['A']).sum())
        except ValueError as e:
            if 'trop grand' not in str(e):
                raise
            s += 16


def ask_look(name=''):
    """The job a running world does between two steps: its state, its bodies, its picture, all of the same step."""
    def fn(u):
        from primordial import etats
        from primordial.app.regard import level_of
        if hasattr(u, 'us'):
            raise ValueError(L('pas encore dans une pile de pièces', 'not yet in a stack of rooms'))
        arrays, meta = etats.state(u, 'vesicule', name)
        lab, found = candidates(np.asarray(arrays['A'], float))
        T = np.asarray(arrays['A'], float).sum(axis=0)
        return dict(etat=(arrays, meta), lab=lab, corps=found, rgba=u.rgba(level_of(T), 1.2, 'especes'), pas=int(u.tick), cote=int(T.shape[0]))
    return fn


def ask_follow():
    """How a vesicle sent is doing: the measures of organites.summary, its matter, its step."""
    def fn(u):
        from primordial import organites as O
        T = u.A.sum(axis=0)
        m = O.summary(O.inside(T, u.A)[1])
        m.update(matiere=float(T.sum()), pas=int(u.tick))
        return dict(suivi=m, delta=0.)
    return fn


def lit(rgba, lab, label):
    """The picture with the chosen body lit and the rest faded."""
    out = rgba.copy()
    off = lab != label
    out[off, 3] = (out[off, 3] * .12).astype(np.uint8)
    return out


def what(b):
    """A body's qualities in words."""
    bits = []
    if b['membrane']:
        bits.append(L('membrane', 'membrane'))
    if b['organelles']:
        bits.append(L(f"{b['organelles']} organite(s)", f"{b['organelles']} organelle(s)"))
    if b['hollow']:
        bits.append(L('creux', 'hollow'))
    if b.get('monde'):
        bits.append(L('traverse tout le monde', 'goes right across the world'))
    return ', '.join(bits) or L('plein', 'plain')


def changes(before, now):
    """What changed between two held states of a vesicle sent, in words (a list)."""
    out = []
    if before['corps'] != now['corps']:
        out.append(L(f"{before['corps']} → {now['corps']} corps", f"{before['corps']} → {now['corps']} bodies"))
    if bool(before['membranes']) != bool(now['membranes']):
        out.append(L('la membrane est revenue', 'the membrane is back') if now['membranes'] else L('plus de membrane', 'no membrane any more'))
    if before['organites'] != now['organites']:
        out.append(L(f"{before['organites']} → {now['organites']} organites", f"{before['organites']} → {now['organites']} organelles"))
    return out


class Sent:
    """One vesicle sent: its dish, what it was, and how it is now (said once it has held for three looks)."""

    def __init__(self, panel, name, start, matter):
        self.panel, self.name, self.start, self.matter0 = panel, name, start, matter
        self.now, self.held, self.maybe, self.streak, self.job, self.gone = None, None, None, 0, None, False

    def tell(self, m, hold=3):
        key = lambda x: (x['corps'], bool(x['membranes']), x['organites'])
        self.now = m
        if self.held is None:
            self.held = m
            return []
        if key(m) == key(self.held):
            self.maybe, self.streak = None, 0
            return []
        self.streak = self.streak + 1 if self.maybe is not None and key(m) == key(self.maybe) else 1
        self.maybe = m
        if self.streak < hold:
            return []
        out = changes(self.held, m)
        self.held, self.maybe, self.streak = m, None, 0
        return out


class Panel(QWidget):
    def __init__(self, main):
        super().__init__()
        from primordial.app.regard import Regard
        self.main, self.job, self.seen, self.sent, self.t_follow, self.t_look = main, None, None, [], 0., 0.
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        note = QLabel(L('<b>Vésicule en boîte</b><br>Regardez un monde qui tourne : ses corps sont listés, les vésicules candidates '
                        '(une membrane, des organites, un creux) en premier. Choisissez-en un et envoyez-le seul dans une boîte : '
                        'une copie, prise au pas du regard ; le monde continue. La boîte est taillée pour le corps. '
                        'Les mots et les seuils sont des propositions.',
                        '<b>Vesicle to dish</b><br>Look at a running world: its bodies are listed, the candidate vesicles '
                        '(a membrane, organelles, a hollow) first. Choose one and send it alone to a dish: a copy, taken at '
                        'the step of the look; the world goes on. The box is cut for the body. Words and thresholds are proposals.'))
        note.setWordWrap(True)
        left.addWidget(note)
        self.source = QComboBox()
        left.addWidget(QLabel(L('Le monde à regarder', 'The world to look at')))
        left.addWidget(self.source)
        row = QHBoxLayout()
        self.go = QPushButton(L('Regarder', 'Look'))
        self.go.clicked.connect(self.look_now)
        row.addWidget(self.go)
        self.again = QCheckBox(L('toutes les 5 s', 'every 5 s'))
        self.again.setToolTip(L('Regarder de nouveau toutes les 5 secondes (la liste change : choisissez puis envoyez sans attendre)',
                                'Look again every 5 seconds (the list changes: choose then send without waiting)'))
        row.addWidget(self.again)
        left.addLayout(row)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([L('corps', 'body'), L('cases', 'cells'), L('de travers', 'across'), L('ce qu’il a', 'what it has')])
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self.show_chosen)
        left.addWidget(self.table, 2)
        self.margin = QSpinBox()
        self.margin.setRange(0, 8)
        self.margin.setValue(MARGIN)
        self.margin.setSuffix(L(' cases autour', ' cells around'))
        self.margin.valueChanged.connect(self.show_chosen)
        left.addWidget(self.margin)
        self.side = QComboBox()
        self.side.addItem(L('boîte taillée pour le corps', 'box cut for the body'), 0)
        for n in (32, 48, 64, 80, 96, 128):
            self.side.addItem(L(f'boîte de {n}', f'box of {n}'), n)
        self.side.currentIndexChanged.connect(self.show_chosen)
        left.addWidget(self.side)
        self.fit = QLabel()
        self.fit.setWordWrap(True)
        left.addWidget(self.fit)
        self.send = QPushButton(L('Envoyer ce corps seul dans une boîte', 'Send this body alone to a dish'))
        self.send.clicked.connect(self.send_chosen)
        self.send.setEnabled(False)
        left.addWidget(self.send)
        self.say = QLabel(L('Ouvrez le monde vivant ou une boîte, puis Regarder.', 'Open the live world or a dish, then Look.'))
        self.say.setWordWrap(True)
        left.addWidget(self.say)
        left.addWidget(QLabel(L('<b>Les vésicules envoyées</b>', '<b>The vesicles sent</b>')))
        self.follow = QLabel(L('aucune encore', 'none yet'))
        self.follow.setWordWrap(True)
        left.addWidget(self.follow)
        left.addStretch(1)
        box = QWidget()
        box.setLayout(left)
        box.setMaximumWidth(440)
        lay.addWidget(box)
        self.look = Regard()
        self.look.set_series(SERIES)
        self.look.start(L('Le monde regardé, le corps choisi éclairé', 'The world looked at, the chosen body lit'))
        lay.addWidget(self.look, 1)
        self.timer = QTimer(self, interval=300)
        self.timer.timeout.connect(self.tick)
        self.timer.start()
        self.fill_sources()

    # ---------- the worlds that can be looked at
    def ends(self):
        """[(name, ask)] of what runs: the live world, then the dishes of the bench."""
        out = []
        live = getattr(self.main, '_live', None)
        st = getattr(live, 'stepper', None)
        if st is not None and st.isRunning():
            out.append((L('le monde vivant', 'the live world'), st.ask, 'vivant'))
        bench = getattr(self.main, '_bench', None)
        for p in (getattr(bench, 'panels', None) or []):
            r = getattr(p, 'runner', None)
            if r is not None and r.isRunning():
                out.append((p.name(), p.ask, id(p)))
        return out

    def fill_sources(self):
        ends = self.ends()
        keys = [e[2] for e in ends]
        if keys == [self.source.itemData(i) for i in range(self.source.count())]:
            return
        chosen = self.source.currentData()
        self.source.blockSignals(True)
        self.source.clear()
        for name, _, key in ends:
            self.source.addItem(name, key)
        if chosen in keys:
            self.source.setCurrentIndex(keys.index(chosen))
        self.source.blockSignals(False)

    def folder(self):
        d = Path(self.main.data_folder()) / 'vesicule'
        d.mkdir(parents=True, exist_ok=True)
        return d

    # ---------- look
    def look_now(self):
        if self.job is not None:
            return
        self.fill_sources()
        end = next((e for e in self.ends() if e[2] == self.source.currentData()), None)
        if end is None:
            self.say.setText(L('Rien à regarder : ouvrez le monde vivant ou lancez une boîte.', 'Nothing to look at: open the live world or start a dish.'))
            return
        self.job, self.t_look = (end[1](ask_look(end[0]), L('vésicules', 'vesicles')), end[0]), time.time()
        self.say.setText(L('regard demandé…', 'look asked…'))

    def looked(self, res, name):
        chosen = self.chosen()
        keep_cells = chosen['cells'] if chosen else None
        self.seen = dict(res, nom=name)
        found = res['corps']
        self.table.blockSignals(True)
        self.table.setRowCount(len(found))
        for i, b in enumerate(found):
            for j, text in enumerate((('★ ' if b['candidat'] else '') + str(i + 1), f"{b['cells']:,}".replace(',', ' '), str(b['etendue']), what(b))):
                self.table.setItem(i, j, QTableWidgetItem(text))
        self.table.blockSignals(False)
        if found:                                            # the same body stays chosen when it can be told (its size)
            row = 0
            if keep_cells:
                row = min(range(len(found)), key=lambda i: abs(found[i]['cells'] - keep_cells))
            self.table.selectRow(row)
        n = sum(b['candidat'] for b in found)
        self.look.feed(res['pas'], rgba=self.picture(), measures=dict(corps=len(found), candidats=n))
        self.say.setText(L(f"{name}, pas {res['pas']} : {len(found)} corps, dont {n} vésicule(s) candidate(s) (★).",
                           f"{name}, step {res['pas']}: {len(found)} bodies, {n} of them candidate vesicle(s) (★)."))
        self.show_chosen()

    def chosen(self):
        if not self.seen:
            return None
        rows = self.table.selectionModel().selectedRows() if self.table.selectionModel() else []
        return self.seen['corps'][rows[0].row()] if rows and rows[0].row() < len(self.seen['corps']) else None

    def picture(self):
        from primordial.app.regard import shrink_rgba
        b = self.chosen()
        return shrink_rgba(lit(self.seen['rgba'], self.seen['lab'], b['label']) if b else self.seen['rgba'])

    def show_chosen(self):
        b = self.chosen()
        self.send.setEnabled(b is not None)
        if b is None:
            self.fit.setText('')
            return
        from primordial import machine
        across = extent(mask_of(self.seen['lab'], b['label'], self.margin.value()))
        side = self.side.currentData() or fit_side(across)
        text = L(f"Ce corps s’étend sur {across} cases : une boîte de {side} de côté (le monde regardé : {self.seen['cote']})",
                 f"This body spans {across} cells: a box of {side} a side (the world looked at: {self.seen['cote']})")
        if side < across + 2:
            text += L(' ; trop petite, la suivante sera prise', '; too small, the next size up will be taken')
        if side > MOST_SIDE or b.get('monde'):
            text += L(' ; ce corps traverse le monde ou demande trop : choisissez-en un plus petit', '; this body goes across the world or asks too much: choose a smaller one')
        try:
            m = machine.newest(self.main.data_folder())
        except Exception:
            m = None
        if m:
            ms, cores = machine.cost(m, side)
            text += L(f" ; sur cet ordinateur, environ {ms:,.0f} ms par pas", f"; on this computer, about {ms:,.0f} ms a step")
        self.fit.setText(text + '.')
        self.look.feed(self.seen['pas'], rgba=self.picture())

    # ---------- send
    def send_chosen(self):
        from primordial import boite as B, chambres as CH
        b = self.chosen()
        if b is None:
            return None
        k = len(self.sent) + 1
        kind = L('vésicule', 'vesicle') if b['candidat'] else L('corps', 'body')      # a plain body is not called a vesicle
        name = L(f"{kind} {k} de {self.seen['nom']} (pas {self.seen['pas']})", f"{kind} {k} of {self.seen['nom']} (step {self.seen['pas']})")
        arrays, meta = self.seen['etat']
        try:
            a2, m2, side, matter = cut(arrays, meta, self.seen['lab'], b['label'], self.margin.value(), side=self.side.currentData() or None, name=name)
        except ValueError as e:
            self.say.setText(str(e))
            return None
        bench = self.main.bench()
        kelvin = float((meta.get('boite') or {}).get('kelvin', B.T_REF))
        panel = bench.add(CH.dish_of_state(a2, m2, name=name), 'espace ouvert', 'espace ouvert', (), kelvin, start=(a2, m2), reseed=False)
        if panel is None:
            self.say.setText(L('La paillasse est pleine : retirez une boîte d’abord.', 'The bench is full: remove a dish first.'))
            return None
        s = Sent(panel, name, dict(b), matter)
        self.sent.append(s)
        f = self.folder() / 'envois.csv'
        new = not f.exists()
        with open(f, 'a', encoding='utf-8') as out:
            if new:
                out.write('quand,nom,source,pas,cases,etendue,membrane,organites,creux,cote_boite,matiere\n')
            out.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')},{name},{self.seen['nom']},{self.seen['pas']},{b['cells']},{b['etendue']},"
                      f"{int(b['membrane'])},{b['organelles']},{int(b['hollow'])},{side},{matter:.6f}\n")
        self.say.setText(L(f"« {name} » est sur la paillasse, seule, dans une boîte de {side} ({what(b)}). Le monde d’origine continue.",
                           f"« {name} » is on the bench, alone, in a box of {side} ({what(b)}). The world it came from goes on."))
        return panel

    def show_bench(self):
        if hasattr(self.main, 'show_tool'):
            self.main.show_tool('paillasse')

    # ---------- follow
    def follow_up(self):
        bench = getattr(self.main, '_bench', None)
        lines = []
        for s in self.sent:
            if s.gone:
                continue
            if bench is not None and s.panel not in bench.panels:
                s.gone = True
                continue
            if s.job is not None and s.job.done:
                job, s.job = s.job, None
                m = (job.result or {}).get('suivi')
                if m and not job.error:
                    happened = s.tell(m)
                    with open(self.folder() / 'suivi.csv', 'a', encoding='utf-8') as out:
                        if out.tell() == 0:
                            out.write('nom,pas,corps,membranes,organites,creux,plus_grand,matiere,part_de_la_matiere\n')
                        out.write(f"{s.name},{m['pas']},{m['corps']},{m['membranes']},{m['organites']},{m['creux']},{m['plus_grand']},"
                                  f"{m['matiere']:.6f},{m['matiere'] / max(s.matter0, 1e-12):.4f}\n")
                    if happened:
                        with open(self.folder() / 'evenements.txt', 'a', encoding='utf-8') as out:
                            out.write(''.join(f"{s.name}\t{m['pas']}\t{e}\n" for e in happened))
                        s.last_event = (time.time(), '; '.join(happened))
            if s.job is None and time.time() - self.t_follow >= 3.:
                s.job = s.panel.ask(ask_follow(), L('suivi', 'follow-up'))
            if s.now:
                m = s.now
                ev = getattr(s, 'last_event', None)
                lines.append(f"<b>{s.name}</b> · " + L(f"pas {m['pas']} : {m['corps']} corps, {'membrane' if m['membranes'] else 'pas de membrane'}, "
                                                    f"{m['organites']} organite(s), {100 * m['matiere'] / max(s.matter0, 1e-12):.0f} % de sa matière",
                                                    f"step {m['pas']}: {m['corps']} body(ies), {'membrane' if m['membranes'] else 'no membrane'}, "
                                                    f"{m['organites']} organelle(s), {100 * m['matiere'] / max(s.matter0, 1e-12):.0f} % of its matter")
                             + (f" · <span style='color:#b78cff'>{ev[1]}</span>" if ev else ''))
            else:
                lines.append(f"<b>{s.name}</b> · " + L('en route…', 'on its way…'))
        if time.time() - self.t_follow >= 3.:
            self.t_follow = time.time()
        if self.sent:
            self.follow.setText('<br>'.join(lines) or L('les boîtes ont été retirées', 'the dishes were removed'))

    def tick(self):
        self.fill_sources()
        if self.job is not None and self.job[0].done:
            (job, name), self.job = self.job, None
            if job.error or not job.result or 'corps' not in job.result:
                self.say.setText(job.error or L('pas de réponse', 'no answer'))
            else:
                self.looked(job.result, name)
        elif self.job is None and self.again.isChecked() and time.time() - self.t_look >= 5.:
            self.look_now()
        self.follow_up()

    def running(self):
        out = []
        for s in self.sent:
            ev = getattr(s, 'last_event', None)
            if s.gone or not s.now or ev is None or time.time() - ev[0] > 60.:
                continue                                     # the dish has its own chip: one more only when something happened
            fresh = True
            out.append((L('Vésicule : ', 'Vesicle: ') + f"{s.now['corps']} " + L('corps', 'bodies') + (f' · {ev[1]}' if fresh else ''), s.now['pas'], None, False, None,
                        self.show_bench, dict(state='interesting' if fresh else None, slow_ok=True)))
        return out

    def stop_all(self):
        self.again.setChecked(False)
        self.look.stop()


def make(main):
    return Panel(main)
