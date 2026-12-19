"""Family tree (kit 'lignee', dev kit 1.2.4, for kit 1.25.9): follow a body in its dish; when it splits, give each
daughter a dish of her own, and keep who came from whom.

Choose a dish of the bench (a vesicle sent by « Vesicle to dish », a glider in open space…) and follow it. Every few
seconds it is asked how many bodies it holds. When there are two or more, and that has held for three looks, each
piece is sent to its own open box (the bench's own « each piece to its box »: copies, the mother dish goes on) and
followed in turn, down to a number of generations you set. The bench holds a limited number of dishes: when it is
full the tree says so and waits. It plugs into: a world that runs (a dish).
Saved in <data folder>/lignee/lignee.csv: who, from whom, which generation, at which step it split.
A split is not a reproduction until the daughters are shown to be like the mother: nothing here is declared alive.
"""
import time
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from primordial.app import banc_kit as K

L = K.L
TOOL = dict(key='lignee', nom=L('Lignée', 'Family tree'), prise='monde',
            quoi=L('Suivre un corps dans sa boîte ; quand il se divise, une boîte par fille, et l’arbre de qui vient de qui',
                   'Follow a body in its dish; when it splits, a dish a daughter, and the tree of who came from whom'))
K.TOOLS['lignee'] = TOOL['nom']
HOLD = 3


class Node:
    """One dish of the tree."""

    def __init__(self, panel, name, parent=None):
        self.panel, self.name, self.parent = panel, name, parent
        self.gen = 0 if parent is None else parent.gen + 1
        self.bodies, self.streak, self.step, self.split_at, self.job, self.children, self.gone = None, 0, 0, None, None, [], False

    def tell(self, n, step, hold=HOLD):
        """A new count. True when the dish has held two bodies or more for `hold` looks and has not been split yet."""
        self.bodies, self.step = n, step
        self.streak = self.streak + 1 if n >= 2 else 0
        return self.split_at is None and self.streak >= hold


def tree_text(nodes):
    """The tree as indented lines of html."""
    out = []

    def walk(node):
        state = L('retirée', 'removed') if node.gone else L(f'divisée au pas {node.split_at}', f'split at step {node.split_at}') if node.split_at is not None else \
            L(f'{node.bodies} corps, pas {node.step}', f'{node.bodies} body(ies), step {node.step}') if node.bodies is not None else L('en attente', 'waiting')
        out.append('&nbsp;' * 6 * node.gen + ('└ ' if node.gen else '') + f'<b>{node.name}</b> · {state}')
        for c in node.children:
            walk(c)
    for n in nodes:
        if n.parent is None:
            walk(n)
    return '<br>'.join(out)


class Panel(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main, self.nodes, self.t0, self.pending = main, [], 0., None
        lay = QHBoxLayout(self)
        left = QVBoxLayout()
        note = QLabel(L('<b>Lignée</b><br>Choisissez une boîte et suivez-la. Quand elle tient deux corps ou plus pendant trois regards, chaque morceau reçoit '
                        'sa boîte (des copies : la mère continue) et est suivi à son tour. Une division n’est pas une reproduction tant que les filles '
                        'ne sont pas montrées semblables à la mère.',
                        '<b>Family tree</b><br>Choose a dish and follow it. When it holds two bodies or more for three looks, each piece gets its own dish '
                        '(copies: the mother goes on) and is followed in turn. A split is not a reproduction until the daughters are shown to be like the mother.'))
        note.setWordWrap(True)
        left.addWidget(note)
        self.source, self.gens = K.combo([]), K.spin(1, 6, 3)
        for label, w in ((L('La boîte à suivre', 'The dish to follow'), self.source), (L('Générations au plus', 'Generations at most'), self.gens)):
            left.addWidget(QLabel(label))
            left.addWidget(w)
        self.go = QPushButton(L('Suivre cette boîte', 'Follow this dish'))
        self.go.clicked.connect(self.follow)
        left.addWidget(self.go)
        self.say = QLabel()
        self.say.setWordWrap(True)
        left.addWidget(self.say)
        left.addStretch(1)
        box = QWidget()
        box.setLayout(left)
        box.setMaximumWidth(390)
        lay.addWidget(box)
        self.tree = QLabel(L('Aucune boîte suivie.', 'No dish followed.'))
        self.tree.setWordWrap(True)
        lay.addWidget(self.tree, 1)
        self.timer = QTimer(self, interval=500)
        self.timer.timeout.connect(self.tick)
        self.timer.start()

    def dishes(self):
        return [e for e in K.ends(self.main) if e[3] is not None]

    def fill(self):
        ds = self.dishes()
        if [e[2] for e in ds] != [self.source.itemData(i) for i in range(self.source.count())]:
            keep = self.source.currentData()
            self.source.clear()
            for name, _, key, _ in ds:
                self.source.addItem(name, key)
            self.source.setCurrentIndex(max(0, self.source.findData(keep)))

    def take(self, what):
        self.fill()
        self.source.setCurrentIndex(max(0, self.source.findData(what[1])))

    def follow(self):
        end = next((e for e in self.dishes() if e[2] == self.source.currentData()), None)
        if end is None:
            self.say.setText(L('Lancez d’abord une boîte sur la paillasse.', 'Start a dish on the bench first.'))
            return None
        if any(n.panel is end[3] for n in self.nodes):
            return None
        node = Node(end[3], end[0])
        self.nodes.append(node)
        return node

    def record(self, node):
        d = Path(self.main.data_folder()) / 'lignee'
        d.mkdir(parents=True, exist_ok=True)
        f = d / 'lignee.csv'
        new = not f.exists()
        with open(f, 'a', encoding='utf-8') as out:
            if new:
                out.write('quand,nom,vient_de,generation,pas_de_la_division_de_la_mere\n')
            out.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')},{node.name},{node.parent.name if node.parent else ''},{node.gen},{node.parent.split_at if node.parent else ''}\n")

    def tick(self):
        self.fill()
        bench = getattr(self.main, '_bench', None)
        if bench is None or not self.nodes:
            return
        if self.pending is not None:                                  # a split asked: the daughters are the dishes that appeared
            node, before, job, since = self.pending
            new = [p for p in bench.panels if p not in before]
            if job.done and (new or time.time() - since > 20):
                for p in new:
                    child = Node(p, p.name(), node)
                    node.children.append(child)
                    self.nodes.append(child)
                    self.record(child)
                if not new:
                    node.split_at = None                               # nothing came (the bench is full?): try again later
                    node.streak = 0
                    self.say.setText(L('La division n’a pas pu être mise en boîtes (paillasse pleine ?).', 'The split could not be put in dishes (bench full?).'))
                self.pending = None
        now = time.time()
        for node in self.nodes:
            if node.gone or node.split_at is not None:
                continue
            if node.panel not in bench.panels:
                node.gone = True
                continue
            if node.job is not None and node.job.done:
                job, node.job = node.job, None
                r = job.result or {}
                if 'n' in r and node.tell(r['n'], r['pas']) and self.pending is None and node.gen < self.gens.value():
                    node.split_at = r['pas']
                    self.pending = (node, list(bench.panels), bench.open_from(node.panel, 'morceaux'), now)
            elif node.job is None and now - self.t0 >= 3.:
                node.job = node.panel.ask(lambda u: dict(n=K.bodies(u)[0], pas=int(u.tick), delta=0.), L('lignée', 'family tree'))
        if now - self.t0 >= 3.:
            self.t0 = now
        self.tree.setText(tree_text(self.nodes))

    def running(self):
        return []

    def stop_all(self):
        self.nodes = []


def make(main):
    return Panel(main)
