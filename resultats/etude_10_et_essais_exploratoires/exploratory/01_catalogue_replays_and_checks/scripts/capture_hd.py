"""Film the Atelier primordial: drive the real windows (English) and grab every frame.

    xvfb-run -a -s "-screen 0 1920x1080x24" python capture.py OUT [--dry] [--only scene ...]

Each scene writes OUT/<scene>/00000.jpg ... and OUT/<scene>/meta.json: per frame, the caption, the cursor
(x, y on the 1920x1080 canvas, or None) and a click ('left', 'right' or None). Captions and cursor are drawn later.
"""
import json
import os
import sys
import time
import traceback
from pathlib import Path

KIT = Path('/home/claude/atelier_kit_122/Atelier_primordial_1.22.0')
sys.path.insert(0, str(KIT))
os.chdir(KIT)
os.environ['ATELIER_VARIANT'] = 'en'

from PySide6.QtCore import QPoint, Qt                                          # noqa: E402
from PySide6.QtGui import QColor, QImage, QPainter, QSurfaceFormat             # noqa: E402
from PySide6.QtTest import QTest                                               # noqa: E402
from PySide6.QtWidgets import QApplication, QGroupBox                          # noqa: E402

fmt = QSurfaceFormat()
fmt.setVersion(3, 3)
fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
fmt.setSamples(4)                       # HD: antialiased edges
QSurfaceFormat.setDefaultFormat(fmt)
APP = QApplication.instance() or QApplication(sys.argv)
from primordial import i18n, icone, theme                                      # noqa: E402

i18n.reset('en')
from primordial.app import volume as _V                                        # noqa: E402
_V.Volume.adaptive = property(lambda s: False, lambda s, v: None)            # HD: always the full picture
_V.Volume.scale = property(lambda s: 1.0, lambda s, v: None)
S = 2                                                                         # HD: the canvas is twice the logical size
theme.apply(APP, True)
icone.apply(APP)

OUT = Path(sys.argv[1])
DRY = '--dry' in sys.argv
ONLY = sys.argv[sys.argv.index('--only') + 1:] if '--only' in sys.argv else None
W, H = 1920, 1080
import tempfile                                                                # noqa: E402
TMP = Path(tempfile.mkdtemp(prefix='film_'))


def pump(t=.03):
    end = time.time() + t
    while True:
        APP.processEvents()
        if time.time() >= end:
            break
        time.sleep(.005)


class Rec:
    """One scene: frames on a 1920x1080 canvas, made of a base window and, optionally, side pieces."""

    def __init__(self, name):
        self.dir = OUT / name
        self.dir.mkdir(parents=True, exist_ok=True)
        self.meta, self.n = [], 0
        self.caption, self.cursor, self.base, self.side = None, None, None, []   # side: [(widget, x, y, w, h)]
        self.hook = None             # called before each frame (camera moves and the like)

    def compose(self):
        img = QImage(W * S, H * S, QImage.Format.Format_RGB888)
        img.fill(QColor(14, 15, 21))
        q = QPainter(img)
        if self.base is not None:
            g = self.base.grab().toImage()
            g.setDevicePixelRatio(1.0)                                   # HD: paste its real pixels, 1:1
            q.drawImage(0, 0, g)
        for widget, x, y, w, h in self.side:
            g = widget.grab().toImage()
            g.setDevicePixelRatio(1.0)
            if w and h:
                g = g.scaled(w * S, h * S, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            q.fillRect((x - 6) * S, (y - 6) * S, g.width() + 12 * S, g.height() + 12 * S, QColor(10, 11, 16))
            q.drawImage(x * S, y * S, g)
        q.end()
        return img

    def frame(self, click=None, dt=.03):
        if self.hook:
            self.hook()
        pump(dt)
        img = self.compose()
        img.save(str(self.dir / f'{self.n:05d}.jpg'), 'JPG', 90)
        self.meta.append({'caption': self.caption, 'cursor': self.cursor, 'click': click, 't': round(time.time(), 3)})
        self.n += 1

    def hold(self, frames, dt=.03):
        if DRY:
            pump(min(4., frames * .02))
            self.frame(dt=dt)
            return
        for _ in range(frames):
            self.frame(dt=dt)

    def move(self, target, frames=18):
        """The cursor glides to target (canvas x, y)."""
        start = self.cursor or (W * .55, H * .55)
        if DRY:
            self.cursor = target
            return
        for k in range(1, frames + 1):
            f = k / frames
            f = f * f * (3 - 2 * f)
            self.cursor = (start[0] + (target[0] - start[0]) * f, start[1] + (target[1] - start[1]) * f)
            self.frame()

    def click(self, action=None, right=False, after=8):
        """A click where the cursor is: the action runs, the frames show its ring."""
        if action:
            action()
        self.frame(click='right' if right else 'left')
        self.hold(after)

    def save(self):
        (self.dir / 'meta.json').write_text(json.dumps(self.meta), encoding='utf-8')
        print(self.dir.name, self.n, 'frames', flush=True)


def at(widget, base, dx=.5, dy=.5, ox=0, oy=0):
    """The canvas point of a widget (its share dx, dy), when base sits at (ox, oy) on the canvas."""
    p = widget.mapTo(base, QPoint(int(widget.width() * dx), int(widget.height() * dy)))
    return (p.x() + ox, p.y() + oy)


def place(win, w=W, h=H):
    win.move(0, 0)
    win.resize(w, h)
    win.show()
    pump(.5)


# ------------------------------------------------------------------ 1. their models, side by side, switching
def scene_models():
    from primordial.app import modeles as M
    r = Rec('s1_models')
    w = M.Models()
    place(w)
    pump(3.)
    r.base = w
    r.caption = 'Five published models of artificial life and mine, from the same seed: 1D, 2D and 3D'
    r.hold(150)
    r.caption = 'Switch a view off or on: each model keeps running'
    btn = list(w.toggles.buttons.values())[0] if hasattr(w.toggles, 'buttons') and w.toggles.buttons else None
    if btn is not None:
        r.move(at(btn, w))
        r.click(btn.click, after=40)
        r.click(btn.click, after=20)
    r.caption = 'Pick one model to study it alone: Flow-Lenia, then MaCE'
    for name in ('flow_lenia', 'mace'):
        k = next(i for i, e in enumerate(w.entries) if getattr(getattr(e, 'path', None), 'stem', '') == name)
        it = w.list.item(k)
        rect = w.list.visualItemRect(it)
        pt = w.list.viewport().mapTo(w, rect.center())
        r.move((pt.x(), pt.y()))
        r.click(lambda: w.list.setCurrentRow(k), after=90)
    r.caption = 'Each model has its card: its paper, its settings, what it leaves out'
    r.hold(60)
    r.save()
    return w


# ------------------------------------------------------------------ 2. Chan's creatures in every model
def scene_dishes(models_window=None):
    from primordial.app import modeles as M
    r = Rec('s2_dishes')
    entries = [M.Entry(p) for p in M.found()]
    db = M.DishBench(entries, M.default_opts(entries))
    place(db)
    r.base = db
    r.caption = "Bert Chan's own creatures: 548 in 2D, 36 in 3D, from his files (MIT)"
    r.hold(45)
    r.move(at(db.find, db, .3))
    r.click(lambda: None, after=4)
    for k in range(1, len('Orbium') + 1):
        db.find.setText('Orbium'[:k])
        r.hold(3)
    r.hold(20)
    r.caption = 'Populate: the same Orbium in every model at once, from the same start'
    r.move(at(db.every_b, db))
    r.click(db.populate, after=150)
    r.caption = 'Different laws, same creature: compare what each model makes of it'
    r.hold(90)
    tiles = list(db.tiles)
    if tiles:
        r.caption = 'Click: feed it. Right-click: destroy a ball of matter around the point'
        t = tiles[2] if len(tiles) > 2 else tiles[0]
        target = t.view if hasattr(t, 'view') else t
        for (fx, fy, right) in ((.42, .45, False), (.6, .55, False), (.5, .5, True)):
            r.move(at(target, db, fx, fy))
            r.click(lambda fx=fx, fy=fy, right=right: t.play_at(fx, fy, right), right=right, after=40)
    r.caption = 'In 3D too: a 3D creature, one dish per model that runs in 3D'
    r.move(at(db.dim, db))
    r.click(lambda: (db.find.setText(''), db.dim.setCurrentIndex(1), db.fill(), db.list.setCurrentRow(0)), after=30)
    r.move(at(db.every_b, db))
    r.click(db.populate, after=170)
    r.save()
    db.close()


# ------------------------------------------------------------------ 3 and 4. the live world: look, spot, target, analyse
def scene_live():
    from primordial.app import vivant
    from primordial.app.volume import Volume
    live = vivant.Live(n=56, folder=TMP / 'mondes')
    place(live, 1300, H)
    pump(14.)
    live.rotate = False
    p = live.params
    p.resize(360, 900)
    p.show()
    pump(1.)
    p.refresh()
    box = next(b for b in p.findChildren(QGroupBox) if 'pecies' in b.title())
    box.setStyleSheet('QWidget { font-size: 19px; }')          # readable in the film
    p.found_note.setStyleSheet('color: #8a92a8; font-size: 16px;')
    p.resize(600, 1000)
    pump(.5)
    r = Rec('s3_live')
    r.base = live
    r.side = [(box, 1312, 160, 0, 0)]
    view = live.view

    def spin():
        if isinstance(view, Volume):
            view.cam.az += .006
            view.update()
    r.hook = spin
    r.caption = 'The live world of Rouxel Lenia+, in 3D: matter that moves, eats, divides; one colour per rule'
    r.hold(120)
    r.caption = 'Three cuts through one point. Orange is the X cut, green the Y cut, blue the Z cut'
    r.hold(110)
    r.caption = 'In each cut, the dashed lines show where the two other cuts pass, in their colours; the 3D box shows the same three outlines'
    r.hold(130)
    z = live.cuts[2]
    r.caption = 'Click a body in any cut: the three cuts move to it, and so do the outlines in 3D'
    for fx, fy in ((.35, .6), (.62, .38)):
        rect = z._rect()
        px = rect.x() + rect.width() * fx
        py = rect.y() + rect.height() * fy
        r.move(at(z, live, px / z.width(), py / z.height()))
        r.click(lambda px=px, py=py: QTest.mouseClick(z, Qt.MouseButton.LeftButton, pos=QPoint(int(px), int(py))), after=70)
    r.save()

    # 4. spot, target, analyse
    r = Rec('s4_locate')
    r.base = live
    r.hook = spin
    r.side = [(box, 1312, 160, 0, 0)]
    r.caption = 'Spot a species: every rule present is listed, with its colour'
    r.hold(70)
    top = live.stepper.facts.get('top') or []
    p.refresh()
    if top:
        rule = top[0][0]
        k = max(0, p.find.findData(rule))
        fx, fy = at(p.find, box)
        r.move((1312 + fx, 160 + fy))
        r.caption = 'Target it: Locate. The rest fades, the cuts jump to its densest cell and follow it'
        r.click(lambda: (p.find.setCurrentIndex(k), live.locate(rule, True), p.refresh()), after=160)
        r.caption = 'Its numbers: how much matter, how many bodies, where it is'
        r.hold(90)
    r.caption = 'Analyse it: E puts the body at the cuts’ point into a Petri dish, alone'
    r.click(live.to_dish, after=40)
    pump(6.)
    r.save()
    live.locate(None)

    r = Rec('s5_bench')
    b = live.show_bench()
    place(b)
    pump(4.)
    if b.panels:
        b.clicked(b.panels[-1])
    r.base, r.side, r.hook = b, [], None
    r.caption = 'On the Petri bench it is followed step by step: holds, divides, swells or comes apart'
    r.hold(150)
    if b.panels:
        panel = b.panels[-1]
        v = b.view3d(panel)
        pump(3.)
        if v is not None:
            v.resize(820, 620)
            r.side = [(v, 1060, 300, 820, 620)]
            r.caption = 'Its dish in 3D. A twin dish with the same chance is the control: it must do exactly the same'
            r.hold(150)
            v.close()
    r.save()
    b.close()
    live.close()


# ------------------------------------------------------------------ 5. different models in one world
def scene_shared():
    from primordial.app import modeles as M
    r = Rec('s6_shared')
    w = M.Models()
    place(w)
    pump(2.)
    w.right.setCurrentIndex(2)
    pump(3.)
    r.base = w
    r.caption = 'Different models in one shared world, under a meeting rule you choose; none is taken as the right one'
    r.hold(240)
    r.save()
    w.close()


SCENES = {'models': scene_models, 'dishes': scene_dishes, 'live': scene_live, 'shared': scene_shared}

for name, fn in SCENES.items():
    if ONLY and name not in ONLY:
        continue
    t0 = time.time()
    try:
        win = fn()
        if win is not None:
            win.close()
        print(name, 'ok', round(time.time() - t0), 's', flush=True)
    except Exception:
        print(name, 'FAILED', flush=True)
        traceback.print_exc()
