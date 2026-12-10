"""The welcome window, once, at the first launch: the language, and a name or nickname (optional).

It opens before any other window is built, so everything after it is in the chosen language. It does not open when
a language is already chosen (config.json, or ATELIER_VARIANT, as in the tests). The name stays on this computer: it
signs the game's scores and nothing else (Ctrl+C copies never hold it). Both can be changed later: the Language menu,
and the name in config.json.
"""
import os

from PySide6.QtCore import QLocale, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QComboBox, QDialog, QLabel, QLineEdit, QPushButton, QVBoxLayout

from . import i18n
from .langues import LANGUAGES, save_settings, settings

# the window's own texts: (ID, French source); their English and French are in langs/ like every other text
TEXTS = {
    'title': ('lab.bienvenue.titre', 'Bienvenue dans l’Atelier primordial'),
    'lead': ('lab.bienvenue.chapeau', 'Un monde Flow-Lenia en trois dimensions. Rien ici n’est déclaré vivant.'),
    'lang': ('lab.bienvenue.langue', 'Langue'),
    'name': ('lab.bienvenue.nom', 'Votre nom ou un pseudonyme (facultatif)'),
    'name_note': ('lab.bienvenue.nom_note', 'Il reste sur cet ordinateur : il signe vos scores, rien d’autre.'),
    'later': ('lab.bienvenue.plus_tard', 'Les deux se changent plus tard : menu Langue.'),
    'start': ('lab.bienvenue.commencer', 'Commencer'),
}


def needed():
    if os.environ.get('ATELIER_VARIANT'):
        return False
    s = settings()
    return not (s.get('bienvenue') or s.get('variante'))


def choices():
    """(tag, name) to offer: English and French (complete), then every variant that already has texts, with its share
    of the interface; an empty variant would only show English, so it waits in the Language menu."""
    import json
    try:
        total = len(json.loads((i18n.KIT_LANGS / 'catalogue.json').read_text(encoding='utf-8'))['ids'])
    except (OSError, ValueError, KeyError):
        total = 0
    out = []
    for tag, name in i18n.available():
        n = len(i18n.catalog(tag))
        if tag in ('en', 'fr'):
            out.append((tag, name))
        elif n and total:
            out.append((tag, f'{name} · {max(1, round(100 * n / total))} %'))
    return out


def first_guess():
    """The variant to offer first: the one already in config.json, else the system's language, else English."""
    s = settings()
    tag = s.get('variante') or s.get('langue') or QLocale.system().name()[:2]
    tag = i18n.ALIASES.get(tag, tag)
    return tag if tag in dict(choices()) else 'en'


class Welcome(QDialog):
    def __init__(self):
        super().__init__()
        self.setMinimumWidth(460)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 22)
        lay.setSpacing(10)
        self.w = {}
        self.w['title'] = QLabel()
        f = QFont(self.font())
        f.setPointSizeF(f.pointSizeF() * 1.45)
        f.setBold(True)
        self.w['title'].setFont(f)
        self.w['lead'] = QLabel(wordWrap=True)
        self.w['lang'] = QLabel()
        self.lang = QComboBox()
        for tag, name in choices():
            self.lang.addItem(name, tag)
        self.lang.setCurrentIndex(max(self.lang.findData(first_guess()), 0))
        self.w['name'] = QLabel()
        self.name = QLineEdit(settings().get('nom', ''))
        self.name.setMaxLength(60)
        self.w['name_note'] = QLabel(wordWrap=True)
        self.w['later'] = QLabel(wordWrap=True)
        for k in ('name_note', 'later'):
            from . import theme
            self.w[k].setStyleSheet('color: ' + theme.soft_text() + ';')
        self.go = QPushButton(default=True)
        self.go.clicked.connect(self.accept)
        for k in ('title', 'lead'):
            lay.addWidget(self.w[k])
        lay.addSpacing(8)
        lay.addWidget(self.w['lang'])
        lay.addWidget(self.lang)
        lay.addSpacing(6)
        lay.addWidget(self.w['name'])
        lay.addWidget(self.name)
        lay.addWidget(self.w['name_note'])
        lay.addSpacing(6)
        lay.addWidget(self.w['later'])
        lay.addWidget(self.go, alignment=Qt.AlignmentFlag.AlignRight)
        self.lang.currentIndexChanged.connect(lambda _=0: self.retranslate())
        self.retranslate()

    def tag(self):
        return self.lang.currentData()

    def retranslate(self):
        """Every text of this window in the language being chosen, as soon as it is chosen."""
        tag = self.tag()
        for k, (key, source) in TEXTS.items():
            text = i18n.tr_for(tag, key, source)
            if k == 'title':
                self.setWindowTitle('Atelier primordial')
            if k == 'start':
                self.go.setText(text)
            else:
                self.w[k].setText(text)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if i18n.meta(tag).get('direction') == 'rtl'
                                else Qt.LayoutDirection.LeftToRight)

    def save(self):
        tag = self.tag()
        short = i18n.base(tag).split('-')[0]
        save_settings(variante=tag, langue=short if short in dict(LANGUAGES) else 'en',
                      nom=self.name.text().strip(), bienvenue=1)
        i18n.reset()


def ask(app=None):
    """At the first launch only: show the window, keep the choice (closing it keeps the language offered)."""
    if not needed():
        return False
    w = Welcome()
    w.exec()
    w.save()
    return True
