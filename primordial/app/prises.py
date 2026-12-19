"""Where the kits plug in (1.25.9): the tool « Kits », and the sockets of the window.

There are many kits now, each with its own rules. A kit says what it plugs into, in its TOOL: prise =
  'planeur'   a glider of the catalogue        (asked from the Gliders tab: « Ask a kit… »)
  'monde'     a world that runs: the live world, a dish   (asked from its chip at the top: « Kit: … » in its menu)
  'recette'   a recipe: a cloud, a drawing
  'essai'     a past run of another kit       (asked from that kit: « Confirm this lead »)
The tool « Kits » lists every kit of this download under its socket, with what it asks, ITS RULES (the numbers it
decides with, read from the kit itself: every one is a proposal) and a button to open it. plug(main, key, what) opens
a kit with something already plugged in: the kit's own take(what) when it has one, else its glider box.
"""
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from .banc_kit import L

SOCKETS = [('planeur', L('Se branchent sur un planeur', 'Plug into a glider')), ('monde', L('Se branchent sur un monde qui tourne', 'Plug into a world that runs')),
           ('recette', L('Partent d’une recette', 'Start from a recipe')), ('essai', L('Se branchent sur l’essai d’un autre kit', 'Plug into another kit\'s run')),
           (None, L('Autres', 'Others'))]


def kits():
    """{key: module} of the kits of this download (the add-ons of the window)."""
    from .poste import add_ons
    return add_ons()


def socket_of(module):
    return module.TOOL.get('prise')


def rules_of(module):
    """The numbers a kit decides with: its module's names in capitals that hold a number. {name: value}."""
    return {k: v for k, v in vars(module).items() if k.isupper() and isinstance(v, (int, float)) and not isinstance(v, bool)}


def kits_for(socket):
    """[(key, name)] of the kits that plug into a socket."""
    return [(k, m.TOOL['nom']) for k, m in kits().items() if socket_of(m) == socket]


def plug(main, key, what=None):
    """Open a kit, with `what` plugged into it: ('planeur', code[, name]) where code is a glider ('Y015'), a lead
    ('P021') or a day's world ('jour:2026-12-19:748:1'); ('monde', key); or ('essai', folder)."""
    main.show_tool(key)
    w = getattr(main, 'widgets', {}).get(key)
    if w is None or what is None:
        return w
    from .banc_kit import choose, tick_only
    name = what[2] if len(what) > 2 else None
    if callable(getattr(w, 'take', None)):
        w.take(what)
    elif what[0] == 'planeur' and getattr(w, 'glider', None) is not None:
        choose(w.glider, what[1], name)                              # added when it is not in the kit's own list
    elif what[0] == 'planeur' and getattr(w, 'list', None) is not None:
        tick_only(w.list, what[1], name)
    elif what[0] == 'monde' and hasattr(w, 'source'):               # a kit with a box of the worlds that run
        for fill in ('fill_sources', 'fill'):
            if callable(getattr(w, fill, None)):
                getattr(w, fill)()
        w.source.setCurrentIndex(max(0, w.source.findData(what[1])))
    return w


def note_of(key):
    """The note of a kit (devkit/kits/<key>/LISEZ_MOI_*.md), when this download has the dev kit; else None."""
    from pathlib import Path
    d = Path(__file__).resolve().parent.parent.parent / 'devkit' / 'kits' / key
    found = sorted(d.glob('LISEZ_MOI_*.md')) if d.is_dir() else []
    return found[0] if found else None


def open_note(path):
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QDesktopServices
    return QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))


def first_words(module):
    """The first paragraph of a kit's own text, without its title in brackets."""
    doc = (module.__doc__ or '').strip().split('\n\n')[0]
    return ' '.join(doc.split())


class Hub(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        outer = QVBoxLayout(self)
        head = QLabel(L('<b>Les kits</b> : des outils ajoutés à l’Atelier, chacun avec sa question et ses règles. Chaque nombre d’une règle est une '
                        'proposition, écrite en tête du fichier du kit (<code>devkit/kits/&lt;nom&gt;/</code>, avec sa note). Pour en bâtir un : <code>devkit/BUILD_ON_TOP.md</code>.',
                        '<b>The kits</b>: tools added to the Atelier, each with its question and its rules. Every number of a rule is a proposal, written at the '
                        'top of the kit\'s file (<code>devkit/kits/&lt;name&gt;/</code>, with its note). To build one: <code>devkit/BUILD_ON_TOP.md</code>.'))
        head.setWordWrap(True)
        outer.addWidget(head)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        lay = QVBoxLayout(inner)
        found = kits()
        self.buttons = {}
        for socket, title in SOCKETS:
            mine = [(k, m) for k, m in found.items() if socket_of(m) == socket]
            if not mine:
                continue
            lay.addWidget(QLabel(f'<h3>{title}</h3>'))
            for key, m in mine:
                card = QFrame()
                card.setFrameShape(QFrame.Shape.StyledPanel)
                row = QHBoxLayout(card)
                rules = rules_of(m)
                text = f"<b>{m.TOOL['nom']}</b> · {m.TOOL.get('quoi', '')}"
                if rules:
                    text += '<br><span style="color:#9aa5ad">' + L('Ses règles (des propositions) : ', 'Its rules (proposals): ') + ' · '.join(f'{k} = {v:g}' for k, v in rules.items()) + '</span>'
                lab = QLabel(text)
                lab.setWordWrap(True)
                lab.setToolTip(first_words(m))
                row.addWidget(lab, 1)
                note = note_of(key)
                if note is not None:
                    n = QPushButton(L('Sa note', 'Its note'))
                    n.setToolTip(str(note))
                    n.clicked.connect(lambda _=False, note=note: open_note(note))
                    row.addWidget(n)
                b = QPushButton(L('Ouvrir', 'Open'))
                b.clicked.connect(lambda _=False, key=key: plug(self.main, key))
                row.addWidget(b)
                self.buttons[key] = b
                lay.addWidget(card)
        if not found:
            lay.addWidget(QLabel(L('Aucun kit dans ce téléchargement. Le téléchargement « tout en un » les contient ; sinon : devkit/make_kit.py.',
                                   'No kit in this download. The all-in-one download holds them; otherwise: devkit/make_kit.py.')))
        lay.addStretch(1)
        scroll.setWidget(inner)
        outer.addWidget(scroll, 1)

    def running(self):
        return []

    def stop_all(self):
        pass
