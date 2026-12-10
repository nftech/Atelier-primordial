"""The pictures of the manual (MANUAL_EN.pdf): every window of the Atelier, captured offscreen in English.

    python outils/captures_manuel.py OUT_FOLDER [--only NAME ...]
    (on a machine without a screen: xvfb-run -a -s "-screen 0 1920x1080x24" python outils/captures_manuel.py ...)

Each screen is one function below; a screen that fails is reported and the others go on. With a screen (or a virtual
one), the 3D views use OpenGL as on a PC; without one they fall back to the plainer drawing on the processor.
"""
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path

if not os.environ.get('DISPLAY') and not os.environ.get('WAYLAND_DISPLAY'):
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
GL = os.environ.get('QT_QPA_PLATFORM') != 'offscreen'
os.environ['ATELIER_VARIANT'] = os.environ.get('ATELIER_VARIANT', 'en')
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtGui import QSurfaceFormat                                       # noqa: E402
from PySide6.QtWidgets import QApplication, QGroupBox, QScrollArea, QWidget   # noqa: E402

_fmt = QSurfaceFormat()
_fmt.setVersion(3, 3)
_fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
QSurfaceFormat.setDefaultFormat(_fmt)
APP = QApplication.instance() or QApplication(sys.argv)
from primordial import i18n, theme                                            # noqa: E402

i18n.reset('en')
theme.apply(APP, True)
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'captures_manuel')
OUT.mkdir(parents=True, exist_ok=True)
TMP = Path(tempfile.mkdtemp(prefix='manuel_'))
SHOTS = []


def pump(t=.3):
    end = time.time() + t
    while time.time() < end:
        APP.processEvents()
        time.sleep(.01)


def shot(widget, name, size=None):
    if size:
        widget.resize(*size)
    widget.show()
    pump(.4)
    path = OUT / f'{name}.png'
    widget.grab().save(str(path))
    SHOTS.append(name)
    return path


def full(widget, name, width=760):
    """The whole of a scrolling window's content, however tall."""
    inner = widget
    scroll = widget.findChild(QScrollArea)
    if scroll is not None and scroll.widget() is not None:
        inner = scroll.widget()
    inner.resize(width, inner.sizeHint().height())
    pump(.2)
    path = OUT / f'{name}.png'
    inner.grab().save(str(path))
    SHOTS.append(name)
    return path


def groups(widget, prefix):
    """Each group of settings of a window, one picture each: (title, file)."""
    out = []
    for i, box in enumerate(widget.findChildren(QGroupBox)):
        if not box.isVisibleTo(widget) or box.parent() is None or isinstance(box.parent(), QGroupBox):
            continue
        name = f'{prefix}_{i:02d}'
        box.grab().save(str(OUT / f'{name}.png'))
        out.append((box.title(), name))
        SHOTS.append(name)
    return out


# ---------------------------------------------------------------- the screens
def launcher():
    from primordial import accueil
    w = accueil.Launcher()
    shot(w, 'launcher', (980, 900))
    d = accueil.SeedBox(w, 1234, 2)
    shot(d, 'launcher_seeds')
    s = accueil.Settings(w)
    shot(s, 'launcher_settings')
    for x in (d, s, w):
        x.close()


def welcome():
    from primordial import bienvenue
    w = bienvenue.Welcome()
    shot(w, 'welcome')
    w.close()


LIVE = {}


def live():
    from primordial.app import vivant
    w = vivant.Live(force_cpu=not GL, n=32, folder=TMP / 'mondes')
    LIVE['w'] = w
    w.resize(1500, 900)
    w.show()
    pump(12.)
    shot(w, 'live_main')
    p = w.params
    p.resize(800, 1000)
    p.show()
    pump(1.)
    p.refresh()
    shot(p, 'live_settings_top', (800, 1000))
    import json
    (OUT / 'live_settings_groups.json').write_text(json.dumps(groups(p, 'live_settings')), encoding='utf-8')
    # locate a species
    top = w.stepper.facts.get('top') or []
    if top:
        w.locate(top[0][0])
        pump(4.)
        p.refresh()
        p.find.setCurrentIndex(max(0, p.find.findData(top[0][0])))
        shot(w, 'live_locate')
        box = next(b for b in p.findChildren(QGroupBox) if 'Species' in b.title() or 'species' in b.title())
        box.grab().save(str(OUT / 'live_locate_box.png'))
        SHOTS.append('live_locate_box')
        w.locate(None)
        pump(1.)


def live_views():
    w = LIVE['w']
    from primordial.app import vivant
    for show in vivant.SHOWS:
        if show in ('lois', 'milieu', 'nourriture', 'chaleur'):     # food and heat: in the test base, which has them
            continue
        w.set_show(show)
        pump(2.5)
        shot(w, f'live_show_{show}')
    w.set_show('especes')
    w.set_layout('verticale') if hasattr(w, 'set_layout') else None
    pump(2.)
    shot(w, 'live_layout_vertical')
    w.set_layout('auto') if hasattr(w, 'set_layout') else None


def live_worlds():
    w = LIVE['w']
    w.run_test_base()
    w.set_show('lois')
    pump(14.)
    shot(w, 'live_test_base_laws')
    for show in ('nourriture', 'chaleur'):
        w.set_show(show)
        pump(3.)
        shot(w, f'live_show_{show}')
    w.run_mushroom()
    pump(30.)
    shot(w, 'live_mushroom')
    w.use_preset(0)
    pump(6.)


def bench():
    w = LIVE['w']
    from primordial.app import paillasse as PA
    PA.CPU_VIEW = not GL
    w.to_dish()
    pump(5.)
    b = w.show_bench()
    pump(4.)
    b.resize(1400, 900)
    if b.panels:
        b.clicked(b.panels[0])
    pump(2.)
    shot(b, 'bench')
    if b.panels:
        panel = b.panels[0]
        panel.refresh(True)
        if panel.find.count() > 1:
            panel.find.setCurrentIndex(1)
            panel._find()
            pump(3.)
            panel.refresh(True)
            shot(b, 'bench_locate')
        v = b.view3d(panel)
        pump(4.)
        if v is not None:
            shot(v, 'bench_dish_3d')
            v.close()
        b.pipette.setChecked(True)
        pump(.5)
        shot(b, 'bench_pipette')
        b.pipette.setChecked(False)
    LIVE['bench'] = b


def chambers():
    b = LIVE.get('bench')
    if b is None or not b.panels:
        raise RuntimeError('no bench')
    for kind, fn in (('contamination', b.show_contamination), ('sterilization', b.show_sterilization)):
        d = fn([b.panels[0]])
        pump(1.)
        if d is None:
            d = b.dialogs[-1] if b.dialogs else None
        if d is not None:
            shot(d, f'chamber_{kind}')
            d.close()


def library():
    w = LIVE['w']
    lib = w.show_library()
    pump(2.)
    shot(lib, 'library', (1200, 800))
    lib.close()


def lab():
    from primordial.app import window as W
    w = W.Window(force_cpu=not GL)
    w.resize(1600, 1000)
    w.show()
    pump(3.)
    shot(w, 'lab_start')
    try:
        w.populate()
    except Exception:
        pass
    pump(2.)
    try:
        w.launch(20)
    except Exception:
        pass
    pump(8.)
    shot(w, 'lab_running')
    w.stop(wait=True) if hasattr(w, 'stop') else None
    w.hide()                                   # closing would ask whether to keep the project (a dialog)


def look():
    from primordial import regarder
    cls = next((getattr(regarder, n) for n in dir(regarder) if n[0].isupper() and isinstance(getattr(regarder, n), type)
                and issubclass(getattr(regarder, n), QWidget) and n not in ('QWidget',)), None)
    w = regarder.Window()
    w.resize(1400, 900)
    w.show()
    pump(8.)
    shot(w, 'look_and_play')
    w.close()


def situations():
    from primordial.app.situations import Situations
    w = Situations()
    shot(w, 'situations', (1200, 800))
    w.close()


def models():
    from primordial.app import modeles as M
    w = M.Models()
    w.resize(1500, 950)
    w.show()
    pump(6.)
    shot(w, 'models_side_by_side')
    for k, name in ((1, 'models_one'), (2, 'models_shared'), (3, 'models_parameters'), (4, 'models_why')):
        w.right.setCurrentIndex(k)
        pump(4.)
        shot(w, name)
    w.right.setCurrentIndex(0)
    from primordial import lenia as L
    entries = [M.Entry(p) for p in M.found()]
    db = M.DishBench(entries, M.default_opts(entries))
    db.add(M.chan_dish(L.find(2, 'O2u')))
    flow = next(e for e in entries if e.path.stem == 'flow_lenia')
    db.add(M.chan_dish(L.find(2, 'O2u'), flow, M.default_opts(entries)))
    db.add(M.chan_dish(L.catalogue(3)[0]))
    for _ in range(30):
        db.tick()
        pump(.05)
    shot(db, 'models_dish_bench', (1380, 860))
    db.close()
    w.close()


SCREENS = [launcher, welcome, live, live_views, live_worlds, bench, chambers, library, lab, look, situations, models]


def main():
    only = sys.argv[sys.argv.index('--only') + 1:] if '--only' in sys.argv else None
    need_live = {'live_views', 'live_worlds', 'bench', 'chambers', 'library'}
    if only and need_live & set(only) and 'live' not in only:
        only = ['live'] + only
    if only and 'chambers' in only and 'bench' not in only:
        only.insert(only.index('chambers'), 'bench')
    for fn in SCREENS:
        if only and fn.__name__ not in only:
            continue
        t = time.time()
        try:
            fn()
            print(f'{fn.__name__}: ok ({time.time() - t:.0f} s)', flush=True)
        except Exception:
            print(f'{fn.__name__}: FAILED\n{traceback.format_exc()}', flush=True)
    w = LIVE.get('w')
    if w is not None:
        w.close()
        pump(.5)
    print(len(SHOTS), 'pictures in', OUT)


if __name__ == '__main__':
    main()
