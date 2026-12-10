"""Ctrl+C and Ctrl+V in every window (1.22.0).

Click on anything, then:
  Ctrl+C          copies one text: the ID of what you clicked (for the wiki), its text and source text, the window
                  and the function that show it, the version and language variant, and the world shown in that
                  window (name, size, step, settings, seed, fingerprints of its state).
  Ctrl+Shift+C    copies the ID alone.
  Ctrl+V          in the live world or the viewer: opens the copied world, same settings and seed, from step 0.
In a text field with selected text, Ctrl+C and Ctrl+V do what they always do.

The copied text is JSON. Paste it in a message, an issue or the wiki: the ID is in it, and the world can be rebuilt
from it. On another computer the state fingerprints can differ after step 0 (another processor or library).
"""
import hashlib
import json
from pathlib import Path

import numpy as np
from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import (QAbstractButton, QAbstractSpinBox, QApplication, QComboBox, QFormLayout, QGroupBox, QLabel,
                               QLineEdit, QMessageBox, QPlainTextEdit, QTextEdit, QWidget)

from . import VERSION, i18n

PROJECT = Path(__file__).resolve().parent.parent / 'langs' / 'projet.json'
_catalogue = None


def catalogue():
    global _catalogue
    if _catalogue is None:
        try:
            _catalogue = json.loads((PROJECT.parent / 'catalogue.json').read_text(encoding='utf-8'))['ids']
        except (OSError, ValueError, KeyError):
            _catalogue = {}
    return _catalogue


def project():
    try:
        return json.loads(PROJECT.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def shown_text(w):
    if isinstance(w, QComboBox):
        return w.currentText()
    if isinstance(w, (QAbstractButton, QLabel)):
        return w.text()
    if isinstance(w, QGroupBox):
        return w.title()
    return ''


def field_label(w):
    """The label of a form field (a number, a list), or ''."""
    p = w.parentWidget()
    while p is not None:
        for lay in [p.layout()] + p.findChildren(QFormLayout):
            if isinstance(lay, QFormLayout):
                lab = lay.labelForField(w)
                if isinstance(lab, QLabel):
                    return lab.text()
        if isinstance(p, QGroupBox):
            break
        p = p.parentWidget()
    return ''


def context(w):
    """The titles of the boxes around a widget, innermost first."""
    out, p = [], w.parentWidget()
    while p is not None:
        if isinstance(p, QGroupBox) and p.title():
            out.append(p.title())
        p = p.parentWidget()
    return out


def world_of(win):
    """The world a window shows, as plain data, or None."""
    for holder in (getattr(win, 'stepper', None), getattr(win, 'runner', None), win):
        if holder is None:
            continue
        for name in ('live', 'u', 'universe', 'world'):
            u = getattr(holder, name, None)
            if u is not None and hasattr(u, 'settings') and hasattr(u, 'tick'):
                out = dict(name=getattr(win, 'name', None) or getattr(win, 'label', None), n=getattr(u, 'n', None), tick=int(u.tick))
                try:
                    from . import univers3d as U
                    out['settings'] = U.to_json(u.settings)
                    out['seed'] = u.settings.get('seed')
                except Exception:
                    out['settings'] = None
                for arr in ('A', 'G'):
                    a = getattr(u, arr, None)
                    if isinstance(a, np.ndarray):
                        out[f'sha256_{arr}'] = hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
                return out
    return None


def owner(w):
    """The widget that a click really meant: a number field or a list, not the text box inside it; else the first
    widget, going up, that shows a text or has a form label."""
    p = w
    while p is not None and p is not p.window():
        if isinstance(p.parentWidget(), (QAbstractSpinBox, QComboBox)):
            p = p.parentWidget()
            continue
        if shown_text(p) or field_label(p):
            return p
        p = p.parentWidget()
    return w


def describe(w):
    """Everything Ctrl+C copies about a widget."""
    w = owner(w)
    win = w.window()
    text = shown_text(w) or field_label(w)
    ids = i18n.ids_of(text) or i18n.ids_of(field_label(w))
    key = ids[0] if ids else None
    entry = catalogue().get(key, {}) if key else {}
    out = {
        'atelier_copy': 1,
        'id': key,
        'ids': ids,
        'text': text,
        'source': entry.get('source') or (i18n._seen.get(key) if key else None),
        'context_ids': [i for t in context(w) for i in i18n.ids_of(t)[:1]],
        'file': entry.get('module'),
        'function': entry.get('function'),
        'widget': type(w).__name__,
        'window': f'{type(win).__name__} · {win.windowTitle()}',
        'variant': i18n.chosen(),
        'version': VERSION,
        'world': world_of(win),
    }
    wiki = project().get('wiki')
    if wiki and key:
        out['wiki'] = f'{wiki}#{key}'
    return out


def paste(win):
    try:
        data = json.loads(QApplication.clipboard().text())
    except (ValueError, TypeError):
        return False
    world = data.get('world') if isinstance(data, dict) else None
    if not world or not world.get('settings'):
        return False
    target = getattr(win, 'paste_world', None)
    if target is None:
        QMessageBox.information(win, 'Atelier primordial',
                                i18n.tr('lab.presse.coller_ici', "Ce monde se colle dans le monde vivant ou dans « Regarder »."))
        return True
    target(world)
    return True


class Presse(QObject):
    def __init__(self):
        super().__init__()
        self.last, self.ts = None, None

    def eventFilter(self, obj, ev):
        t = ev.type()
        if t == QEvent.Type.MouseButtonPress and isinstance(obj, QWidget):
            same_click = self.last is not None and ev.timestamp() == self.ts and obj.isAncestorOf(self.last)
            if not same_click:                              # a click goes up to the parents: keep the deepest widget
                self.last, self.ts = obj, ev.timestamp()
        elif t == QEvent.Type.KeyPress and ev.modifiers() & Qt.KeyboardModifier.ControlModifier:
            focus = QApplication.focusWidget()
            typing = isinstance(focus, (QLineEdit, QTextEdit, QPlainTextEdit)) and (
                focus.hasSelectedText() if isinstance(focus, QLineEdit) else focus.textCursor().hasSelection())
            if ev.key() == Qt.Key.Key_C and not typing:
                w = self.last if self.last is not None and self.last.window() is (focus or self.last).window() else focus
                if w is None:
                    return False
                d = describe(w)
                only_id = bool(ev.modifiers() & Qt.KeyboardModifier.ShiftModifier)
                QApplication.clipboard().setText((d['id'] or '') if only_id else json.dumps(d, ensure_ascii=False, indent=1))
                return True
            if ev.key() == Qt.Key.Key_V and not isinstance(focus, (QLineEdit, QTextEdit, QPlainTextEdit, QAbstractSpinBox)):
                win = (focus or self.last).window() if (focus or self.last) is not None else None
                return bool(win is not None and paste(win))
        return False


_presse = None


def install(app):
    """Once per application: Ctrl+C and Ctrl+V everywhere in it."""
    global _presse
    if _presse is None:
        _presse = Presse()
        app.installEventFilter(_presse)
    return _presse
