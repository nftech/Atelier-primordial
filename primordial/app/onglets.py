"""Nothing opens elsewhere (1.25.11): every window the Atelier's older tools used to open on their own (a model's
window, the dishes of the models, the printer, a comparison, the chambers, the map of paths, the 3D views, the
voxel workshop's views…) comes onto the desk instead: a tab of the main window, on the whole desk or beside.

show(widget, title, place) is what those tools call in place of widget.show(): with the main window open (HOST, set
by the window itself) the widget becomes a tab there; with no main window (a tool started alone, from the command
line) it opens as before. place: 'bureau' (the whole desk), 'moitie' (beside, half), 'petit' (beside, a third).
"""
HOST = None
PLACES = ('bureau', 'moitie', 'petit')


def host():
    """The main window when it is open, else None."""
    h = HOST
    if h is None:
        return None
    try:
        h.objectName()                                   # its Qt side may be gone
    except RuntimeError:
        return None
    return h


def show(widget, title=None, place=None):
    h = host()
    if h is None:
        widget.showNormal() if widget.isMinimized() else widget.show()
        widget.raise_()
        return widget
    return h.dock(widget, title or widget.windowTitle() or '…', place)
