"""python -m primordial [command]           Atelier primordial 1.25.7: the lab and the open kit in one

The 1.25 window (the default):
  poste              every tool as a tab, every running simulation at the top; gliders, Petri dish, live world first
  nuage [options]    a huge world started as a diffuse cloud of matter, for big computers (--estimer: memory and time)
  films [options]    gliders filmed as the check replays them, every view side by side (Discord, HD or 4K MP4)

  lots [lily toad hoper peter | tous]   the four batches: every world recorded once, for the players (1.29; --part 1/2: two computers)
  lecteur [files, folders]   one page that plays recorded runs on any computer or phone, no installation (1.29)

The lab (windows):
  atelier            the lab's window: worlds, views, bench, chambers, situations, searches
  vivant             the live world in a large window, with its parameters
  bibliotheque       the library of species alone
  modeles            the models of other researchers (Lenia, Flow-Lenia, MaCE...), to run, compare and correct
  situations         situations drawn and run in series
  espace             the gliders in open space: Petri dishes with no walls, all at the same zoom (1.23.0)
The kit (windows):
  accueil            the classic launcher: every command one click away, settings, language
  regarder           watch the worlds of the paper, the mouse only, and the game
In the console, no window:
  etude6             Study 6 again, exactly: same seeds, same key, from the plan to the verdict (several hours)
  relance6 GRAINE    Study 6 on new seeds drawn from your own master seed (exploratory, several hours)
  etude8             Study 8, fungal transit: a DRAFT protocol, not sealed (several hours)
  replication        one batch of the sealed replication
  banc [points]      the Petri bench in double blind
  machine            measure this computer: the fastest number of cores, the cube sizes it runs well (1.25.7; --vite, --appliquer)
  parcours           the walk: the kit checks its own window on your computer, tool by tool (1.25.2; --vite: shorter)
  essai              a few minutes: Study 6 in miniature, to check the kit computes as it should
  film               frames for a film: worlds that move and the views of the jar (about an hour)
  images             the pictures of the paper's capture run
  csv FOLDER         every number of a finished study as CSV files
  verifier_partie F  replay a game and check its score and its fingerprint
  tournoi verifier F   check a glider entry: open space, box 48, 3,000 steps (1.24.0 beta)
  tournoi fiche CODE   write the entry of a public glider or a Study 10 world, ready to send
  tournoi chercher [N] [GRAINE]  draw N new worlds as Study 10 did, from your own master seed, and keep the travellers
  web DOSSIER        a film capture as a web page to host yourself (any static host)
  servir DOSSIER     serve that page on this computer
Add --cpu to a window command to draw without the graphics card.
Everything goes to Documents/Atelier primordial (or the folder chosen in the launcher). Nothing is written over.
Nothing here is declared alive.
"""
import sys


def _journal():
    """Started without a console (pythonw): errors go to a file beside the app instead of nowhere."""
    if sys.stderr is None or sys.stdout is None:
        from pathlib import Path
        log = open(Path(__file__).resolve().parent.parent / 'atelier_erreurs.log', 'a', encoding='utf-8', buffering=1)
        sys.stdout = sys.stderr = log


def _window(what):
    """The lab's windows (from the lab's own __main__, 1.22.0)."""
    from PySide6.QtGui import QSurfaceFormat
    from PySide6.QtWidgets import QApplication
    fmt = QSurfaceFormat()
    fmt.setVersion(3, 3)
    fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
    QSurfaceFormat.setDefaultFormat(fmt)
    app = QApplication(sys.argv)
    from . import icone
    icone.apply(app)                               # the Atelier's icon on every window, and in the taskbar (1.22.0)
    from .presse import install
    install(app)                                   # Ctrl+C and Ctrl+V everywhere (1.22.0)
    from . import theme
    theme.apply(app, True)                         # the lab's windows are dark; the welcome window too (1.22.0)
    from .bienvenue import ask
    ask(app)                                       # before any window is built: the first launch's language (1.22.0)
    from .app.window import Window, dark
    dark(app)
    if what == 'modeles':
        from .app.modeles import Models
        w = Models()
    elif what == 'espace':                              # the gliders in open space, on the Petri bench (1.23.0)
        from .app.paillasse import Paillasse
        from .app.vivant import default_folder
        root = default_folder()
        w = Paillasse(root.parent / 'boites', root.parent / 'banque', live=None, worlds=root)
        w.show()
        w.show_gliders()
        return app.exec()
    elif what == 'bibliotheque':
        from .app.bibliotheque import Bibliotheque
        from .app.vivant import default_folder
        w = Bibliotheque(default_folder())
    elif what == 'situations':
        from .app.situations import Situations
        w = Situations()
    elif what == 'vivant':
        from .app.vivant import Live
        w = Live(force_cpu='--cpu' in sys.argv)
        g = w.screen().availableGeometry()             # a window, not the full screen: the owner works on two screens
        w.resize(int(g.width() * .9), int(g.height() * .9))
        w.move(g.left() + int(g.width() * .05), g.top() + int(g.height() * .04))
        w.show()
        w.show_parameters()
        import os
        if '--essai' in sys.argv:                       # the shared test base (bases.py, 1.22.0)
            w.run_test_base()
        elif '--champignon' in sys.argv:                # the first mushroom (champignon.py, 1.22.0)
            w.run_mushroom()
        elif os.environ.get('ATELIER_MONDE'):            # a world sent from the models window (1.22.0)
            import json
            from pathlib import Path
            w.paste_world(json.loads(Path(os.environ['ATELIER_MONDE']).read_text(encoding='utf-8')))
        return app.exec()
    else:
        w = Window(force_cpu='--cpu' in sys.argv)
    w.show()
    return app.exec()


def main():
    _journal()
    args = [a for a in sys.argv[1:] if a != '--cpu']
    what = args[0] if args else 'poste'
    rest = args[1:]
    if what in ('atelier', 'vivant', 'bibliotheque', 'situations', 'modeles', 'espace'):
        return _window(what)
    if what in ('etude6', 'etude8', 'replication', 'banc'):
        from .app.vivant import default_folder
        root = default_folder().parent
        if what == 'etude6':
            from .etude_crispr6 import tout
            tout(root / 'etude6_refaite')
        elif what == 'etude8':
            from .etude_transit8 import tout
            tout(root / 'etude8')
        elif what == 'replication':
            from .replication import main as replicate
            replicate(root / 'replication')
        else:
            from .banc import main as bench
            bench(root / 'banc_aveugle', 'points' if 'points' in rest else 'lot')
        return 0
    if what == 'relance6':
        from .relance6 import main as m
        m(rest)
    elif what == 'essai':
        from .essai import main as m
        m(rest)
    elif what == 'film':
        from .capture_film import main as m
        m(rest)
    elif what == 'images':
        from .capture_papier import main as m
        m(rest)
    elif what == 'csv':
        from .exporter import main as m
        m(rest)
    elif what == 'tournoi':
        from .tournoi import main as m
        return m(rest)
    elif what == 'verifier_partie':
        from .jeu import check
        return 0 if check(rest[0]) else 1
    elif what == 'web':
        from .web import main as m
        m(rest)
    elif what == 'servir':
        from .web import serve
        serve(rest)
    elif what == 'robustesse':
        from .robustesse import main as m
        return m(args[1:])
    elif what == 'parcours':
        from .parcours import main as m
        return m(args[1:])
    elif what == 'machine':
        from .machine import main as m
        return m(args[1:])
    elif what == 'nuage':
        from .nuages import main as m
        return m(args[1:])
    elif what == 'films':
        from .films import main as m
        return m(args[1:])
    elif what == 'lots':
        from .lots import main as m
        return m(args[1:])
    elif what == 'lecteur':
        from .lecteur import main as m
        return m(args[1:])
    elif what == 'poste':
        from .app.poste import main as m
        return m(force_cpu='--cpu' in sys.argv)
    elif what == 'accueil':
        from .accueil import main as m
        return m()
    elif what == 'regarder':
        from .regarder import main as m
        return m()
    else:
        print(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main())
