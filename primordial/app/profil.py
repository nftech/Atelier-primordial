"""The profile (1.26): who you are in the Atelier, kept on this computer from one version to the next.

The settings (language, nickname, data folder, the desk, the quests' options) are in profil.json, outside the kit's
folder (primordial/langues.py says where); your quests' journal, your favourites and your notes on gliders are in
your data folder, which a new version finds again. This tab shows all of it in one place, and carries it to another
computer: « Export my profile » writes one zip, « Import a profile » reads it back, adding to what is here and never
removing anything.
"""
import datetime
import json
import zipfile
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QFileDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QPushButton,
                               QVBoxLayout, QWidget)

from .. import langues
from .banc_kit import L

# what goes into the zip: (name in the zip, path under the data folder); the settings go in as profil.json
DATA_FILES = (('quetes/journal.jsonl', 'quetes/journal.jsonl'), ('quetes/envois.jsonl', 'quetes/envois.jsonl'),
              ('planeurs_marques.json', 'planeurs_marques.json'))
NOT_CARRIED = ('dossier', 'repris_de')     # a data folder is a path of one computer


def data_folder(main):
    return Path(main.data_folder())


def summary(main):
    """dict: what the profile holds, for the tab and for the tests."""
    from . import quetes as Q
    d = data_folder(main)
    log = Q.read_log(d / 'quetes')
    try:
        sent = len((d / 'quetes' / 'envois.jsonl').read_text(encoding='utf-8').splitlines())
    except OSError:
        sent = 0
    quests = Q.all_quests()
    xp = Q.total_xp(quests, log, sent)
    got = Q.achievements(quests, log, sent)
    try:
        marks = json.loads((d / 'planeurs_marques.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        marks = {}
    st = langues.settings()
    return dict(pseudo=(st.get('poste') or {}).get('pseudo', ''), xp=xp, niveau=Q.level_of(xp)[0], quetes=len(log),
                kits=len({e.get('kit') for e in log}), jours=len({str(e.get('quand', ''))[:10] for e in log}),
                succes=sum(a['fait'] for a in got), succes_sur=len(got),
                favoris=sorted(m.get('nom', k) for k, m in marks.items() if m.get('favori')),
                notes=sorted((m.get('nom', k), m.get('note', '')) for k, m in marks.items() if m.get('note')),
                fichier=str(langues.CONFIG), repris_de=st.get('repris_de'), dossier=str(d), portable=langues.portable())


def export_profile(main, out):
    """One zip with the settings and the journal, favourites and notes. Returns the zip's path."""
    out = Path(out)
    d = data_folder(main)
    st = {k: v for k, v in langues.settings().items() if k not in NOT_CARRIED}
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('profil.json', json.dumps(st, ensure_ascii=False, indent=1))
        for name, rel in DATA_FILES:
            if (d / rel).exists():
                z.write(d / rel, name)
        from .. import VERSION
        z.writestr('LISEZ_MOI.txt', f'Atelier primordial {VERSION}, profile exported {datetime.datetime.now():%Y-%m-%d %H:%M}.\n'
                                    'Read back with the tab Profile, « Import a profile ».\n')
    return out


def import_profile(main, path):
    """Adds a profile zip to this one: settings it has that are not set here, quests not yet in the journal, favourites
    and notes on gliders not yet here (a note here is kept). Nothing is removed. Returns counts."""
    d = data_folder(main)
    got = dict(reglages=0, quetes=0, envois=0, marques=0)
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        if 'profil.json' in names:
            theirs = json.loads(z.read('profil.json').decode('utf-8'))
            mine = langues.settings()
            changes = {}
            for k, v in theirs.items():
                if k in NOT_CARRIED:
                    continue
                if k == 'poste' and isinstance(v, dict):
                    here = dict(mine.get('poste') or {})
                    new = {kk: vv for kk, vv in v.items() if kk not in here or here[kk] in ('', None)}
                    if new:
                        here.update(new)
                        changes['poste'] = here
                        got['reglages'] += len(new)
                elif k not in mine:
                    changes[k] = v
                    got['reglages'] += 1
            if changes:
                langues.save_settings(**changes)
                if 'poste' in changes and isinstance(getattr(main, 'settings', None), dict):
                    main.settings.update(changes['poste'])
        for name, key in (('quetes/journal.jsonl', 'quetes'), ('quetes/envois.jsonl', 'envois')):
            if name not in names:
                continue
            f = d / name
            f.parent.mkdir(parents=True, exist_ok=True)
            here = set(f.read_text(encoding='utf-8').splitlines()) if f.exists() else set()
            seen = set()
            for line in here:
                try:
                    e = json.loads(line)
                    seen.add((e.get('quete'), e.get('quand')))
                except ValueError:
                    pass
            add = []
            for line in z.read(name).decode('utf-8').splitlines():
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                k = (e.get('quete'), e.get('quand'))
                if line not in here and k not in seen:
                    add.append(line)
                    seen.add(k)
            if add:
                with open(f, 'a', encoding='utf-8') as out:
                    out.write(''.join(x + '\n' for x in add))
            got[key] = len(add)
        if 'planeurs_marques.json' in names:
            theirs = json.loads(z.read('planeurs_marques.json').decode('utf-8'))
            f = d / 'planeurs_marques.json'
            try:
                mine = json.loads(f.read_text(encoding='utf-8'))
            except (OSError, ValueError):
                mine = {}
            for k, m in theirs.items():
                here = mine.setdefault(k, {})
                before = dict(here)
                if m.get('favori'):
                    here['favori'] = True
                if m.get('note') and not here.get('note'):
                    here['note'] = m['note']
                for kk in ('nom', 'quoi'):
                    if kk in m and kk not in here:
                        here[kk] = m[kk]
                got['marques'] += here != before
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(mine, ensure_ascii=False, indent=1), encoding='utf-8')
    return got


class Profile(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        lay = QVBoxLayout(self)
        self.head = QLabel()
        self.head.setWordWrap(True)
        lay.addWidget(self.head)
        g = QGridLayout()
        g.addWidget(QLabel(L('Pseudo', 'Nickname')), 0, 0)
        self.nick = QLineEdit()
        self.nick.setPlaceholderText(L('pour les scores du tournoi et vos films', 'for the tournament scores and your films'))
        self.nick.editingFinished.connect(self.set_nick)
        g.addWidget(self.nick, 0, 1)
        lay.addLayout(g)
        self.numbers = QLabel()
        self.numbers.setWordWrap(True)
        lay.addWidget(self.numbers)
        lay.addWidget(QLabel(L('Vos favoris et vos notes sur les planeurs', 'Your favourites and your notes on gliders')))
        self.marks = QListWidget()
        lay.addWidget(self.marks, 1)
        self.where = QLabel()
        self.where.setWordWrap(True)
        self.where.setStyleSheet('color:#8a92a8')
        lay.addWidget(self.where)
        row = QHBoxLayout()
        for text, fn in ((L('Exporter mon profil…', 'Export my profile…'), self.export_),
                         (L('Importer un profil…', 'Import a profile…'), self.import_),
                         (L('Le dossier de données', 'The data folder'), self.open_data),
                         (L('Mes quêtes', 'My quests'), lambda: main.open_tool('quetes') if hasattr(main, 'open_tool') else None)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        lay.addLayout(row)
        self.said = QLabel()
        self.said.setWordWrap(True)
        lay.addWidget(self.said)
        self.fill()

    def set_nick(self):
        name = self.nick.text().strip()
        if hasattr(self.main, 'set_setting'):
            self.main.set_setting('pseudo', name)
        else:
            st = langues.settings().get('poste') or {}
            st['pseudo'] = name
            langues.save_settings(poste=st)

    def fill(self):
        s = summary(self.main)
        self.s = s
        self.head.setText(L(f'<h2>Votre profil · niveau {s["niveau"]}</h2>', f'<h2>Your profile · level {s["niveau"]}</h2>'))
        if not self.nick.hasFocus():
            self.nick.setText((getattr(self.main, 'settings', None) or {}).get('pseudo', s['pseudo']) or '')
        self.numbers.setText(L(f'{s["xp"]} XP · {s["quetes"]} quêtes notées, sur {s["kits"]} kits et {s["jours"]} jours · 🏆 {s["succes"]} / {s["succes_sur"]} succès · '
                               f'{len(s["favoris"])} favoris · {len(s["notes"])} notes',
                               f'{s["xp"]} XP · {s["quetes"]} quests logged, with {s["kits"]} kits on {s["jours"]} days · 🏆 {s["succes"]} / {s["succes_sur"]} achievements · '
                               f'{len(s["favoris"])} favourites · {len(s["notes"])} notes'))
        self.marks.clear()
        notes = dict(s['notes'])
        for name in sorted(set(s['favoris']) | set(notes)):
            self.marks.addItem(('★ ' if name in s['favoris'] else '   ') + name + (f'  ✎ {notes[name]}' if notes.get(name) else ''))
        kept = (L('Gardé dans le dossier du kit (fichier PORTABLE) : ', 'Kept in the kit\'s folder (file PORTABLE): ') if s['portable']
                else L('Gardé sur cet ordinateur, d’une version à l’autre : ', 'Kept on this computer, from one version to the next: '))
        self.where.setText(kept + s['fichier'] + L(f'<br>Données : {s["dossier"]}', f'<br>Data: {s["dossier"]}')
                           + (L(f'<br>Repris la première fois de : {s["repris_de"]}', f'<br>Taken the first time from: {s["repris_de"]}') if s['repris_de'] else ''))

    def showEvent(self, e):
        super().showEvent(e)
        self.fill()

    def export_(self, path=None):
        if not path:
            name = f'profil_atelier_{datetime.date.today():%Y%m%d}.zip'
            path, _ = QFileDialog.getSaveFileName(self, L('Exporter mon profil', 'Export my profile'), str(Path.home() / name), 'zip (*.zip)')
            if not path:
                return None
        out = export_profile(self.main, path)
        self.said.setText(L(f'Profil exporté : {out}', f'Profile exported: {out}'))
        return out

    def import_(self, path=None):
        if not path:
            path, _ = QFileDialog.getOpenFileName(self, L('Importer un profil', 'Import a profile'), str(Path.home()), 'zip (*.zip)')
            if not path:
                return None
        try:
            got = import_profile(self.main, path)
        except (OSError, ValueError, zipfile.BadZipFile, KeyError) as e:
            self.said.setText(L(f'Ce fichier ne se lit pas comme un profil : {e}', f'This file does not read as a profile: {e}'))
            return None
        self.fill()
        self.said.setText(L(f'Ajouté : {got["quetes"]} quêtes, {got["marques"]} favoris ou notes, {got["reglages"]} réglages. Rien n’a été retiré.',
                            f'Added: {got["quetes"]} quests, {got["marques"]} favourites or notes, {got["reglages"]} settings. Nothing was removed.'))
        return got

    def open_data(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(data_folder(self.main))))
