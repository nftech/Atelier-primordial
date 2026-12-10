"""Night mode (1.22.0): the dark colours of the lab's windows, for the launcher, the welcome window and the viewer too.

On by default; the launcher's Settings menu turns it off or on again (config.json, key "nuit"). The lab's own windows
were always dark. This module imports nothing of the windows, so it can colour the welcome window before any of them
is built (the language is chosen there first).
"""
from PySide6.QtGui import QColor, QPalette

from .langues import save_settings, settings

COLOURS = ((QPalette.ColorRole.Window, '#1b1c24'), (QPalette.ColorRole.Base, '#14151c'),
           (QPalette.ColorRole.AlternateBase, '#1f2029'), (QPalette.ColorRole.Button, '#262833'),
           (QPalette.ColorRole.Text, '#e6e6ea'), (QPalette.ColorRole.WindowText, '#e6e6ea'),
           (QPalette.ColorRole.ButtonText, '#e6e6ea'), (QPalette.ColorRole.Highlight, '#3d6fd6'),
           (QPalette.ColorRole.HighlightedText, '#ffffff'), (QPalette.ColorRole.ToolTipBase, '#262833'),
           (QPalette.ColorRole.ToolTipText, '#e6e6ea'), (QPalette.ColorRole.PlaceholderText, '#8a8c99'),
           (QPalette.ColorRole.Link, '#8ab4ff'))


def night():
    return bool(settings().get('nuit', 1))


def apply(app, on=None):
    """The dark colours when night mode is on (the same as the lab's windows), the system's otherwise."""
    on = night() if on is None else on
    app.setStyle('Fusion')
    if on:
        p = QPalette()
        for role, colour in COLOURS:
            p.setColor(role, QColor(colour))
        p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor('#6d6f7c'))
        p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor('#6d6f7c'))
        app.setPalette(p)
    else:
        app.setPalette(app.style().standardPalette())
    return on


def set_night(app, on):
    save_settings(nuit=int(bool(on)))
    return apply(app, on)


def picture_background():
    """Behind a picture: deep night blue, or the light paper of the day."""
    return '#0d0820' if night() else '#f6f4ee'


def soft_text():
    return '#8a92a8' if night() else '#565d70'
