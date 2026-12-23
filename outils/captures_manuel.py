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

os.environ.setdefault('PRIMORDIAL_GL', '1')   # 1.29: the light, also when the virtual screen's OpenGL is the processor's
i18n.reset(os.environ['ATELIER_VARIANT'])   # en, or fr for the French manual (1.25.5)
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
        box = next(b for b in p.findChildren(QGroupBox) if any(w in b.title().lower() for w in ('species', 'espèce')))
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
    from primordial.app.bibliotheque import Bibliotheque          # 1.25.6: the example bank as a shelf, with its marks
    b = Bibliotheque(TMP / 'aucun_monde', ROOT / 'primordial' / 'data' / 'banque_exemple')
    b.which.setCurrentIndex(1)
    pump(1.5)
    shot(b, 'library_bank', (1300, 820))
    b.timer.stop()
    b.close()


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


# ---------------------------------------------------------------- the 1.25 window (1.25.6)
POSTE = {}


def wait(cond, most=60):
    end = time.time() + most
    while time.time() < end and not cond():
        pump(.2)


def poste():
    """The one window: its tabs, the strip at the top, a lead opened in open space beside the list, the 3D window of a
    dish, the strip crowded, a chip's menu, the settings."""
    from primordial import langues
    from PySide6.QtWidgets import QMessageBox
    langues.CONFIG = TMP / 'profil.json'   # 1.26: the profile
    langues.save_settings(dossier=str(TMP / 'donnees'), langue=os.environ['ATELIER_VARIANT'], poste=dict(depart=['planeurs', 'lanceur', 'paillasse', 'vivant'], dessin='gpu' if GL else 'cpu'))
    QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)
    from primordial.app.poste import Poste, Settings
    w = Poste(force_cpu=not GL)
    POSTE['w'] = w
    w.resize(1500, 900)
    w.show()
    pump(2)
    g = w.widgets['planeurs']
    g.tree.setCurrentItem(g.tree.topLevelItem(0).child(0))         # the first glider of the catalogue: its 3D preview
    wait(lambda: g.preview.worker is not None and g.preview.worker.image is not None, 60)
    pump(3)
    shot(w, 'poste_gliders')
    leads = g.tree.topLevelItem(1)
    g.tree.setCurrentItem(leads.child(0))
    g.open_selected()                                              # open space, beside the list
    b = w.bench()
    wait(lambda: b.panels and b.panels[0].runner.tick >= 20, 90)
    w.refresh()
    pump(1)
    shot(w, 'poste_open_space')
    v = b.view3d(b.panels[0])                                      # the dish's 3D window
    v.resize(980, 720)
    wait(lambda: v.look.drawn > 0, 60)
    pump(1.5)
    shot(v, 'window3d_dish')
    v.close()
    strip = w.strip
    shot(strip, 'poste_strip', (1500, strip.height()))
    real = w.running
    names = ['Thalia indigans var. cyanescens', 'Itheoma chlorula', 'Heloara aurantalis', 'Lumiix purpurula', 'Xanous cyanoides']
    fake = []
    for i in range(22):
        kind, nm = i % 5, names[i % 5]
        state = 'interesting' if kind == 3 else ('error' if i == 9 else None)
        fake.append(('paillasse', f'Petri: {nm} {i}', 1200 + 37 * i, 80. + i, i % 6 == 0, (lambda: None), (lambda: None),
                     dict(progress=None if kind < 2 else (i % 10) / 10, state=state)))
    w.running = lambda: fake
    for _ in range(3):
        w.refresh()
        pump(.3)
    shot(strip, 'poste_strip_crowded', (1500, strip.height()))
    w.running = real
    w.refresh()
    from PySide6.QtWidgets import QMenu
    r = real()[0]
    w.chip_menu(w._rows[0].chip, r[0], r[6], r[5], r[7].get('actions', ()) if len(r) > 7 and isinstance(r[7], dict) else (), r[4])
    m = getattr(w, '_menu', None) or w.findChild(QMenu)
    if m is not None:
        pump(.3)
        m.grab().save(str(OUT / 'poste_chip_menu.png'))
        SHOTS.append('poste_chip_menu')
        m.close()
    st = Settings(w)
    shot(st, 'poste_settings')
    st.close()


def poste_tools():
    """The tools of the + menu that are new in 1.25: robustness, films (and a video's options), clouds, studies."""
    w = POSTE['w']
    from primordial import films as F
    rb = w.robustness(F.source_code('Y015'))
    wait(lambda: rb.runner is not None and rb.runner.test is not None and rb.runner.test.progress() > .02, 120)
    pump(1)
    shot(w, 'poste_robustness')
    rb.runner.stop = True
    v = w.see_live()                                               # the live world in 3D
    v.resize(980, 720)
    wait(lambda: v.look.drawn > 0, 60)
    pump(1.5)
    shot(v, 'window3d_live')
    v.close()
    w.show_tool('films')
    pump(1)
    shot(w, 'poste_films')
    w.show_tool('nuages')
    pump(1)
    shot(w, 'poste_clouds')
    w.show_tool('etudes')
    pump(1)
    shot(w, 'poste_studies')
    from PySide6.QtWidgets import QDialog
    from primordial.app import travaux
    old = QDialog.exec

    def grab_it(d):
        shot(d, 'video_options')
        return 0
    QDialog.exec = grab_it
    try:
        travaux.ask_options(w, 'Petri: P021', by='nftech')
    finally:
        QDialog.exec = old


def mirrors():
    """The kit Mirrors and mixes (devkit/kits/miroirs), as its tab: a glider meets its reflection, then another glider."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('miroirs', ROOT / 'devkit' / 'kits' / 'miroirs' / 'miroirs.py')
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)

    class Main:
        def data_folder(self):
            return TMP / 'donnees'

        def setting(self, k, d=None):
            return d

        def with_workers(self, t):
            pass

        def folder_of(self, f):
            pass
    t = M.make(Main())
    t.resize(1500, 950)
    t.show()
    t.side.setCurrentIndex(0)
    t.gap.setValue(24)
    t.steps.setValue(260)
    t.toggle()
    wait(lambda: t.run_ is None or (t.run_.t or 0) >= 250, 400)
    pump(3)
    shot(t, 'mirrors_reflection')
    t.second.setCurrentIndex([t.second.itemData(i) for i in range(t.second.count())].index(('code', 'Y140')))
    t.host.setCurrentIndex(1)
    t.gap.setValue(30)
    t.steps.setValue(160)
    t.toggle()
    wait(lambda: t.run_ is None or (t.run_.t or 0) >= 150, 400)
    pump(3)
    shot(t, 'mirrors_mix')
    t.stop_all()
    t.close()


def desk():
    """1.26.0: the + of the desk, a kit beside at half, the tab Kits, the tab Quests (a few quests logged) and its
    achievements, the tab Profile. The kits are there only in the all-in-one download: run this from an unpacked all-in-one."""
    import json as J
    w = POSTE['w']
    from primordial.app.poste import add_ons
    from primordial.app import quetes as Q
    d = Path(w.data_folder()) / 'quetes'
    d.mkdir(parents=True, exist_ok=True)
    log = [dict(quete='vitesse-1', kit='vitesse', niveau='facile', quand='2026-12-18T21:10:00', version='1.26.0', tire=dict(code='Y015'),
                vu=['droit'], compte=dict(pas=300), note='Thalia goes straight, a little faster after step 150.', xp=0),
           dict(quete='naissance-1', kit='naissance', niveau='facile', quand='2026-12-19T09:40:00', version='1.26.0', tire=dict(code='P021'),
                vu=['nait'], compte=dict(pas=120), note='', xp=0),
           dict(quete='miroirs-1', kit='miroirs', niveau='facile', quand='2026-12-20T08:05:00', version='1.26.0', tire=dict(code='Y140'),
                vu=['surprise'], compte=dict(morceaux=2), note='It splits in two when it meets its reflection at 24 cells.', xp=0)]
    for i, e in enumerate(log):
        e['xp'] = Q.xp_for(e, True)
    (d / 'journal.jsonl').write_text(''.join(J.dumps(e, ensure_ascii=False) + '\n' for e in log), encoding='utf-8')
    kits = add_ons()
    if 'masse' in kits:
        w.open_tool('planeurs')
        w.open_tool('masse', 'moitie')
        pump(1.5)
        shot(w, 'poste_desk_half')
        total = max(w.panes.width(), 800)
        w.panes.setSizes([total, 0])                               # the next pictures: the whole desk
    w.fill_menu()
    w.menu.popup(w.mapToGlobal(w.rect().topLeft()))
    pump(.6)
    w.menu.grab().save(str(OUT / 'poste_plus_menu.png'))
    SHOTS.append('poste_plus_menu')
    w.menu.close()
    if kits:
        w.open_tool('kits')
        pump(1)
        shot(w, 'poste_kits')
    b = w.open_tool('quetes')
    pump(1)
    b.select(next(i for i, q in enumerate(b.quests) if q['id'] == 'rencontres-1'))
    pump(.6)
    shot(w, 'poste_quests')
    b.show_achievements()
    pump(.6)
    shot(w, 'poste_achievements')
    marks = {'Y015': dict(nom='Thalia indigans var. cyanescens', favori=True, note='Straight, a little faster after step 150.', quoi=['code', 'Y015']),
             'Y140': dict(nom='Riliome thalassensis', favori=True, quoi=['code', 'Y140']),
             'P021': dict(nom='P021 · Lumiix purpurula', note='Comes apart at dt/2: to try again at 64.', quoi=['piste', 'P021'])}
    (Path(w.data_folder()) / 'planeurs_marques.json').write_text(J.dumps(marks, ensure_ascii=False), encoding='utf-8')
    w.set_setting('pseudo', 'seb')
    w.open_tool('profil')
    pump(1)
    shot(w, 'poste_profile')


def player():
    """1.29.1: the tab Player: a glider played again, a world being mined, what runs to be recorded as a .atelier."""
    from primordial import lots
    w = POSTE['w']
    root = Path(w.data_folder()) / 'runs'
    for a in ('planeur/Y015', 'planeur/Y140'):
        job = lots.read_address(a)
        lots.record(job, lots.file_of(job, root), steps=300)
    t = w.open_tool('lecteur')
    t = getattr(t, '_inner', t)
    t.go('planeur/Y015')
    wait(lambda: t.run_ is not None and t.pos > 45, 120)
    t.toggle_play()
    pump(2)
    shot(w, 'player_run')
    t.start_hunt(date='2026-12-22', univers=7, world=123)
    wait(lambda: t.miner.last is not None and t.miner.last[1] >= 300, 300)
    pump(1)
    shot(w, 'player_mine')
    t.miner.stop = True
    w.open_tool('vivant')
    wait(lambda: len(w.what_runs()) > 0, 60)
    w.open_tool('lecteur')
    name, runner, dish = w.what_runs()[0]
    t.record_now(runner, name, dish)
    wait(lambda: w.jobs and w.jobs[-1].done >= 2, 120)
    w.refresh()
    t.record_menu()
    pump(.8)
    from PySide6.QtGui import QPainter
    pic = w.grab()                                                 # the menu is a window of its own: drawn over the picture
    p = QPainter(pic)
    p.drawPixmap(w.mapFromGlobal(t._menu.pos()), t._menu.grab())
    p.end()
    t._menu.close()
    pic.save(str(OUT / 'player_record.png'))
    SHOTS.append('player_record')
    w.jobs[-1].stop = True


SCREENS = [launcher, welcome, live, live_views, live_worlds, bench, chambers, library, lab, look, situations, models, poste, poste_tools, desk, player, mirrors]


def main():
    only = sys.argv[sys.argv.index('--only') + 1:] if '--only' in sys.argv else None
    need_live = {'live_views', 'live_worlds', 'bench', 'chambers', 'library'}
    if only and need_live & set(only) and 'live' not in only:
        only = ['live'] + only
    for need in ('poste_tools', 'desk', 'player'):
        if only and need in only and 'poste' not in only:
            only.insert(only.index(need), 'poste')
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
    w = POSTE.get('w')
    if w is not None:
        w.close()
        pump(1)
    print(len(SHOTS), 'pictures in', OUT)


if __name__ == '__main__':
    main()
