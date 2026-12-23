"""Regard (a look): one panel to see a 3D world well, for the Atelier's tools and the kits (dev kit 1.2.2).

What it shows, side by side:
  - the 3D view. By default it follows the matter: the world is turned round its wrapped edges so that the matter's
    centre sits in the middle, then cut to the matter and a margin, so a small body fills the view instead of being a
    dot in a big dark cube. Drag to turn it, the wheel to come closer, a double click to frame it again. It turns by
    itself unless that is unticked. The box of the part shown is drawn, and the marks (a mirror plane) too;
  - three flat views of the whole cube, seen through from above, the front and the side, so nothing is hidden behind
    something else, with the marks and the part the 3D view shows as a frame;
  - the curves of the measures over the steps (one scale each), with the moments where something happened;
  - the moments kept: a small copy of the picture every `every` steps (for looking only, not to start again from),
    and a slider to go back to one; « Live » comes back to now. Kept in `folder`/moments when a folder is given,
    so a run can be looked at again later (open(folder));
  - a button saving what is shown as a picture (PNG).

A kit feeds it from its own thread:
    look = Regard()                                   # in the tab
    look.set_series([('corps', 'bodies', False), ('asymetrie', 'distance from its reflection', True)])
    look.set_marks([dict(axis=1, at=47.5, label='mirror')])     # planes across the cube, in cells
    look.start('A title', folder)                     # clears; moments and pictures go to folder (or None)
    look.feed(t, rgba=u.rgba(level, show=look.view()), measures={...}, events=['two bodies meet'])
    look.open(folder)                                 # look at a past run again
The colouring list (look.view()) is the engine's: channels, energy, rotation, movement (set_views to change it). A
kit that has only matter gives A= instead of rgba= (the channels as red, green and blue).
Since 1.29 the 3D view is drawn by the graphics card, lit, at the screen's pace (eclat.py); without OpenGL 3.3, or with
« Processor » in the settings, it is drawn on the processor as before. The flat views are always the processor's, in a
thread of low priority. Nothing is declared alive.
"""
import csv
import math
import threading
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QPointF, QRectF, QThread, QTimer, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QGridLayout, QHBoxLayout, QLabel, QPushButton, QSizePolicy,
                               QSlider, QVBoxLayout, QWidget)

from .. import films as F
from ..i18n import tr
from . import eclat
from .apercu import rgba_of

SIDE, DRAG_SIDE, FLAT = 320, 150, 156   # the 3D picture, while dragging, a flat view (pixels, then smoothed up)
TURN_S = 30.                            # a turn every 30 s when it turns by itself
VIEWS = ('canaux', 'energie', 'rotation', 'mouvement')
MARK = QColor(243, 227, 160)            # the marks (VIEW_COLOUR of the strip)
FRAME = QColor(169, 201, 240)           # the part the 3D view shows, on the flat views
EVENT = QColor(195, 166, 242)           # something happened (the strip's purple)
CURVE = QColor(79, 209, 165)
TEXT = QColor(154, 165, 173)


# ---------- drawing, without Qt widgets (tested alone)
def centre_of(T):
    """Centre of the matter in a wrapped cube, axis by axis (circular mean, as robustesse.circ_com)."""
    n = T.shape[0]
    ang = 2 * np.pi * np.arange(n) / n
    out = []
    for ax in range(3):
        p = T.sum(axis=tuple(i for i in range(3) if i != ax))
        out.append(np.angle((p * np.exp(1j * ang)).sum()) * n / (2 * np.pi) % n)
    return np.array(out)


def framed(vol, follow=True, margin=6, low=.25):
    """(volume, shift, start, m) the 3D view draws: with follow, `vol` (n, n, n, 4) rolled by `shift` so the matter's
    centre is in the middle, then cut to the cells start..start+m on each axis (the matter above `low` of its top,
    plus `margin`); without, the whole cube."""
    n = vol.shape[0]
    T = vol[..., 3].astype(np.float32)
    if not follow or T.max() <= 0:
        return vol, (0, 0, 0), 0, n
    c = centre_of(T)
    shift = tuple(int(round(n / 2 - x)) % n for x in c)
    Tr = np.roll(T, shift, axis=(0, 1, 2))
    idx = np.argwhere(Tr > low * Tr.max())
    ext = float(np.abs(idx + .5 - n / 2).max()) if len(idx) else n / 4
    m = int(min(n, max(16, math.ceil(2 * ext + 2 * margin))))
    m += m % 2
    a = n // 2 - m // 2
    v = np.roll(vol, shift, axis=(0, 1, 2))[a:a + m, a:a + m, a:a + m]
    return np.ascontiguousarray(v), shift, a, m


def level_of(T):
    """The matter that shows at full light: most cells of the dense parts, so a haze spread over the whole cube stays
    faint instead of setting the scale (the 90th percentile of the cells above a tenth of the densest)."""
    T = np.asarray(T)
    top = float(T.max()) if T.size else 0.
    if top <= 0:
        return 1.
    return max(float(np.percentile(T[T > .1 * top], 90)), 1e-6)


def picture(rgba, side, yaw=.6, pitch=-.35, zoom=1., depth=None):
    """The same picture as films.volume_picture (front to back, trilinear samples, opacity corrected for the step), made
    for views that move (1.25.5): only rays that cross the part of the cube holding matter are followed, only samples
    near matter are computed, and a ray stops once it is opaque (less than 1/1000 of the light left). On a glider in
    a cube of 96 it is about ten times faster; on a cube full of matter, a little faster. Numpy only."""
    n = rgba.shape[0]
    D = int(depth or n)
    R = F._rot(yaw, pitch)
    half = n * .5 * math.sqrt(3) / zoom
    bg = np.array(F.BG, np.float32) / 255.
    out = np.zeros((side * side, 3), np.float32)
    trans = np.ones(side * side, np.float32)
    alpha = rgba[..., 3] > 0
    if not alpha.any():
        return np.broadcast_to((np.clip(bg * 255, 0, 255)).astype(np.uint8), (side, side, 3)).copy()
    occ = alpha.copy()                                           # a sample is not empty if one of its 8 corners is not
    for ax in range(3):
        sl_a, sl_b = [slice(None)] * 3, [slice(None)] * 3
        sl_a[ax], sl_b[ax] = slice(0, -1), slice(1, None)
        occ[tuple(sl_a)] |= occ[tuple(sl_b)]
    idx = np.argwhere(alpha)
    lo, hi = np.maximum(idx.min(0) - 1, 0).astype(np.float32), np.minimum(idx.max(0) + 1, n - 1).astype(np.float32)
    u = np.linspace(-half, half, side, dtype=np.float32)
    zs = np.linspace(-half, half, D, dtype=np.float32)
    X, Y = np.meshgrid(u, -u)
    base = np.stack([X.ravel(), Y.ravel(), np.zeros(side * side, np.float32)], -1) @ R.T.astype(np.float32)
    d = R.T[2].astype(np.float32)                                # a point of the ray at depth z: base + z * d
    perm = (1, 0, 2)                                             # volume axes (0, 1, 2) <- camera-frame columns
    zlo = np.full(side * side, -np.inf, np.float32)
    zhi = np.full(side * side, np.inf, np.float32)
    for k in range(3):                                           # where each ray is inside the box of the matter
        b, dk = base[:, perm[k]] + n / 2 - .5, float(d[perm[k]])
        if abs(dk) < 1e-9:
            bad = (b < lo[k]) | (b > hi[k])
            zlo[bad], zhi[bad] = np.inf, -np.inf
            continue
        z1, z2 = (lo[k] - b) / dk, (hi[k] - b) / dk
        zlo, zhi = np.maximum(zlo, np.minimum(z1, z2)), np.minimum(zhi, np.maximum(z1, z2))
    rays = np.flatnonzero(zlo <= zhi)
    if len(rays):
        vol = rgba.astype(np.float32) / 255.
        step = 2 * half / D
        rb, rlo, rhi = base[rays], zlo[rays], zhi[rays]
        for zz in zs[::-1]:                                      # front (near the eye) first
            on = (rlo <= zz) & (zz <= rhi)
            if not on.any():
                if zz < rlo.min():
                    break
                continue
            sel = np.flatnonzero(on)
            sel = sel[trans[rays[sel]] > 1e-3]
            if not len(sel):
                continue
            pc = rb[sel] + zz * d
            a0, a1, a2 = pc[:, 1] + n / 2 - .5, pc[:, 0] + n / 2 - .5, pc[:, 2] + n / 2 - .5
            ok = (a0 >= 0) & (a0 <= n - 1) & (a1 >= 0) & (a1 <= n - 1) & (a2 >= 0) & (a2 <= n - 1)
            f0, f1, f2 = np.floor(a0).astype(np.intp), np.floor(a1).astype(np.intp), np.floor(a2).astype(np.intp)
            ok &= occ[np.clip(f0, 0, n - 1), np.clip(f1, 0, n - 1), np.clip(f2, 0, n - 1)]
            if not ok.any():
                continue
            sel, a0, a1, a2, f0, f1, f2 = sel[ok], a0[ok], a1[ok], a2[ok], f0[ok], f1[ok], f2[ok]
            g0, g1, g2 = np.minimum(f0 + 1, n - 1), np.minimum(f1 + 1, n - 1), np.minimum(f2 + 1, n - 1)
            t0, t1, t2 = (a0 - f0)[:, None], (a1 - f1)[:, None], (a2 - f2)[:, None]
            s_ = (vol[f0, f1, f2] * (1 - t0) * (1 - t1) * (1 - t2) + vol[g0, f1, f2] * t0 * (1 - t1) * (1 - t2)
                  + vol[f0, g1, f2] * (1 - t0) * t1 * (1 - t2) + vol[f0, f1, g2] * (1 - t0) * (1 - t1) * t2
                  + vol[g0, g1, f2] * t0 * t1 * (1 - t2) + vol[g0, f1, g2] * t0 * (1 - t1) * t2
                  + vol[f0, g1, g2] * (1 - t0) * t1 * t2 + vol[g0, g1, g2] * t0 * t1 * t2)
            a = 1 - (1 - np.clip(s_[:, 3], 0, .999)) ** step
            px = rays[sel]
            tr_ = trans[px]
            out[px] += (tr_ * a)[:, None] * s_[:, :3]
            trans[px] = tr_ * (1 - a)
    out += trans[:, None] * bg
    return np.clip(out * 255, 0, 255).astype(np.uint8).reshape(side, side, 3)


MOST = 128                       # a bigger cube is shrunk before it is drawn: blocks of k³ cells become one


def shrink_matter(A, most=MOST):
    """Matter (C, n, n, n) of a big cube as (C, m, m, m) with m <= most: each block of k³ cells summed (nothing lost,
    a thin body stays visible). The cube is cut to a multiple of k first (at most k - 1 cells of an edge)."""
    n = A.shape[1]
    if n <= most:
        return A
    k = -(-n // most)
    m = n // k
    B = A[:, :m * k, :m * k, :m * k]
    return B.reshape(A.shape[0], m, k, m, k, m, k).sum(axis=(2, 4, 6), dtype=np.float32)


def shrink_rgba(vol, most=MOST):
    """A picture volume (n, n, n, 4) of a big cube as (m, m, m, 4): the opacity of a block its densest cell (a thin
    body stays visible), the colour the mean weighed by opacity."""
    n = vol.shape[0]
    if n <= most:
        return vol
    k = -(-n // most)
    m = n // k
    v = vol[:m * k, :m * k, :m * k].reshape(m, k, m, k, m, k, 4)
    a = v[..., 3].astype(np.float32)
    w = a.sum(axis=(1, 3, 5))
    out = np.empty((m, m, m, 4), np.uint8)
    for c in range(3):
        out[..., c] = ((v[..., c] * a).sum(axis=(1, 3, 5)) / np.maximum(w, 1e-6)).clip(0, 255).astype(np.uint8)
    out[..., 3] = v[..., 3].max(axis=(1, 3, 5))
    return out


def project(points, m, side, yaw, pitch, zoom):
    """Picture coordinates (x, y, nearness) of points given in a drawn volume's cells (axes 0 up, 1, 2), as
    volume_picture draws a volume of side m."""
    R = F._rot(yaw, pitch)
    half = m * .5 * math.sqrt(3) / zoom
    p = np.asarray(points, float) - m / 2
    cam = np.stack([p[:, 1], p[:, 0], p[:, 2]], axis=-1) @ R
    return np.stack([(cam[:, 0] + half) / (2 * half) * side, (half - cam[:, 1]) / (2 * half) * side, cam[:, 2]], axis=-1)


def flat(vol, axis):
    """The cube seen through along `axis` (0: from above, 1: the front, 2: the side): an RGB picture (n, n, 3) uint8,
    the light the densest cell the line crosses (so a thin haze spread everywhere does not add up into a fog), the
    colour the mean of the colours met, weighed by the square of their matter (the dense ones count most).
    Up (axis 0) is at the top of the front and side views."""
    v = vol.astype(np.float32) / 255.
    a = v[..., 3]
    w = a * a
    s = w.sum(axis=axis)
    col = (v[..., :3] * w[..., None]).sum(axis=axis) / np.maximum(s, 1e-9)[..., None]
    light = np.clip(a.max(axis=axis), 0, 1) ** .7
    bg = np.array(F.BG, np.float32) / 255.
    rgb = col * light[..., None] + bg * (1 - light[..., None])
    if axis != 0:
        rgb = rgb[::-1]
    return np.ascontiguousarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8))


def spans(start, m, n):
    """The cells start..start+m of a wrapped axis of n, as one or two intervals (a, b) inside 0..n."""
    start %= n
    if m >= n:
        return [(0, n)]
    if start + m <= n:
        return [(start, start + m)]
    return [(start, n), (0, start + m - n)]


def image_of(rgb):
    h, w = rgb.shape[:2]
    rgb = np.ascontiguousarray(rgb)
    return QImage(rgb.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()


def flat_picture(vol, axis, marks, shown, side=FLAT):
    """A flat view as a QImage of `side`, with the marks (planes) and the part the 3D view shows (shift, start, m)."""
    n = vol.shape[0]
    img = image_of(flat(vol, axis)).scaled(side, side, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    img = img.convertToFormat(QImage.Format.Format_RGB888)
    k = side / n
    rows, cols = [a for a in range(3) if a != axis]               # the picture's rows and columns are these axes

    def row(x):                                                   # cell x of the rows' axis -> pixels
        return (n - x) * k if axis != 0 else x * k

    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    for mk in marks:
        a, at = mk['axis'], float(mk['at']) + .5
        pen = QPen(MARK, 1.5, Qt.PenStyle.DashLine)
        p.setPen(pen)
        if a == rows:
            y = row(at)
            p.drawLine(QPointF(0, y), QPointF(side, y))
        elif a == cols:
            p.drawLine(QPointF(at * k, 0), QPointF(at * k, side))
        w = float(mk.get('width', 0))
        if w > 0 and a in (rows, cols):
            c = QColor(MARK)
            c.setAlpha(40)
            if a == rows:
                y0, y1 = sorted((row(at - w / 2), row(at + w / 2)))
                p.fillRect(QRectF(0, y0, side, y1 - y0), c)
            else:
                p.fillRect(QRectF((at - w / 2) * k, 0, w * k, side), c)
    shift, start, m = shown
    if m < n:
        p.setPen(QPen(FRAME, 1.2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        for r0, r1 in spans(start - shift[rows], m, n):
            for c0, c1 in spans(start - shift[cols], m, n):
                y0, y1 = sorted((row(r0), row(r1)))
                p.drawRect(QRectF(c0 * k, y0, (c1 - c0) * k, y1 - y0))
    p.end()
    return img


def volume_image(vol, follow, yaw, pitch, zoom, side, marks):
    """The 3D view as a QImage, and what part it shows (shift, start, m)."""
    n = vol.shape[0]
    v, shift, start, m = framed(vol, follow)
    rgb = picture(v, side, yaw=yaw, pitch=pitch, zoom=zoom, depth=min(m, 128))
    img = image_of(rgb)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    for (x0, y0), (x1, y1), near in F.cube_lines(m, side, yaw, pitch, zoom=zoom):
        c = QColor(TEXT)
        c.setAlpha(110 if near else 45)
        p.setPen(QPen(c, 1))
        p.drawLine(QPointF(x0, y0), QPointF(x1, y1))
    for mk in marks:
        a = mk['axis']
        q = (float(mk['at']) + .5 + shift[a]) % n - start             # in the drawn part's cells
        if not 0 <= q <= m:
            continue
        o = [b for b in range(3) if b != a]
        corners = []
        for u, w in ((0, 0), (m, 0), (m, m), (0, m)):
            pt = [0., 0., 0.]
            pt[a], pt[o[0]], pt[o[1]] = q, u, w
            corners.append(pt)
        xy = project(corners, m, side, yaw, pitch, zoom)
        fill = QColor(MARK)
        fill.setAlpha(28)
        p.setPen(QPen(MARK, 1.2, Qt.PenStyle.DashLine))
        p.setBrush(fill)
        p.drawPolygon(QPolygonF([QPointF(x, y) for x, y, _ in xy]))
    p.end()
    return img, (shift, start, m)


class Camera:
    """Where a small 3D view looks from (for apercu.Preview): turned by hand, or turning by itself."""
    TURN_S = 24.

    def __init__(self):
        self.yaw, self.pitch, self.zoom, self.follow, self.turning, self.dragging = .6, -.35, 1., True, True, False
        self.t_turn, self.shown_yaw, self.version, self.shown = time.time(), .6, 0, True
        self.gpu, self._last = False, (None, None)                 # True: a View3D draws with the graphics card (1.29)

    def changed(self):
        self.version += 1

    def hold(self):
        if self.turning:
            self.yaw, self.turning = self.shown_yaw, False
        self.changed()

    def fit(self):
        self.zoom, self.pitch, self.turning, self.t_turn, self.yaw = 1., -.35, True, time.time(), self.shown_yaw
        self.changed()

    def draw(self, vol, side=SIDE, channels=False, travel=None):
        """The picture of vol from here, as a QImage (smaller while dragged, to follow the hand); with a graphics card,
        the volume made ready for it (eclat.Frame), the same object as long as vol is the same."""
        if self.gpu:
            if self._last[0] is not vol:
                self._last = (vol, eclat.Frame(vol, channels=channels, soft=True, travel=travel))
            return self._last[1]
        turning = self.turning and not self.dragging
        yaw = self.yaw + (2 * math.pi * (time.time() - self.t_turn) / self.TURN_S if turning else 0.)
        self.shown_yaw = yaw
        return volume_image(vol, self.follow, yaw, self.pitch, self.zoom, DRAG_SIDE if self.dragging else side, [])[0]


# ---------- the moments kept
class Moments:
    """A small copy of the picture every `every` steps: on disk in folder/moments (npz, colours and matter as
    0..255), or in memory (at most `cap`, every other one dropped when full)."""

    def __init__(self, folder=None, every=50, cap=48):
        self.folder = Path(folder) / 'moments' if folder else None
        self.every, self.cap, self.items, self.last = every, cap, [], None
        if self.folder:
            self.folder.mkdir(parents=True, exist_ok=True)

    def want(self, t):
        return self.last is None or t - self.last >= self.every

    def add(self, t, vol):
        v = vol.copy()
        v[v[..., 3] == 0, :3] = 0                                   # colour where there is no matter: nothing
        self.last = t
        if self.folder:
            f = self.folder / f'pas_{t:07d}.npz'
            np.savez_compressed(f, rgba=v, t=t)
            self.items.append((t, f))
        else:
            self.items.append((t, v))
            if len(self.items) > self.cap:                        # full: keep every other one, and space the next ones
                keep = self.items[::2]
                if keep[-1] is not self.items[-1]:
                    keep.append(self.items[-1])
                self.items, self.every = keep, self.every * 2

    def get(self, i):
        t, what = self.items[i]
        if isinstance(what, Path):
            with np.load(what) as z:
                return t, z['rgba']
        return t, what

    @classmethod
    def read(cls, folder):
        m = cls()
        d = Path(folder) / 'moments'
        for f in sorted(d.glob('pas_*.npz')):
            m.items.append((int(f.stem.split('_')[1]), f))
        return m


# ---------- the widgets
class View3D(QLabel):
    """The 3D picture: drag to turn, wheel to come closer, double click to frame again."""

    def __init__(self, look):
        super().__init__(tr('lab.regard.vide', 'Rien à regarder pour l’instant.'))
        self.look, self._from = look, None
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(260, 260)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet('background:#0b0e14;border-radius:8px;color:#9aa5ad')
        self.setToolTip(tr('lab.regard.aide_3d', 'Glisser : tourner · molette : s’approcher · double clic : recadrer'))
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.glass = None
        if eclat.available():
            self.glass = eclat.Eclat(look, self)
            self.glass.failed.connect(self._no_gl)
            self.glass.hide()
        look.gpu = self.glass is not None

    def _no_gl(self, why):
        """The card refused after all: the processor takes over, and it is said once."""
        self.look.gpu = False
        glass, self.glass = self.glass, None
        if glass is not None:
            glass.hide()
            glass.timer.stop()
            glass.deleteLater()
        self.look.changed()
        print(f'OpenGL: {why[:300]}')

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.glass is not None:
            self.glass.setGeometry(self.rect())

    def setText(self, text):
        if getattr(self, 'glass', None) is not None:
            self.glass.hide()
        super().setText(text)

    def put(self, what, side=None):
        """Show a picture (QImage) or a volume ready for the card (eclat.Frame), as Camera.draw gave it."""
        if isinstance(what, eclat.Frame):
            if self.glass is not None:
                self.glass.setGeometry(self.rect())
                self.glass.show_frame(what)
                self.glass.show()
            return
        s = side or max(min(self.width(), self.height()) - 6, 80)
        self.setPixmap(QPixmap.fromImage(what).scaled(s, s, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def mousePressEvent(self, e):
        self._from = e.position()
        self.look.hold()                                           # turned by hand: it stops turning by itself
        self.look.dragging = True
        self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, e):
        if self._from is None:
            return
        d = e.position() - self._from
        self._from = e.position()
        lk = self.look
        lk.yaw += d.x() * .012
        lk.pitch = max(-1.45, min(1.45, lk.pitch - d.y() * .012))
        lk.changed()

    def mouseReleaseEvent(self, e):
        self._from = None
        self.look.dragging = False
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.look.changed()

    def wheelEvent(self, e):
        lk = self.look
        lk.zoom = max(.6, min(6., lk.zoom * 1.15 ** (e.angleDelta().y() / 120)))
        lk.changed()

    def mouseDoubleClickEvent(self, e):
        self.look.fit()


class Curves(QWidget):
    """The measures over the steps, one row each with its own scale, the moment looked at, and the events."""

    def __init__(self, look):
        super().__init__()
        self.look = look
        self.setMinimumHeight(40)

    def sizeHint(self):
        from PySide6.QtCore import QSize
        return QSize(400, 18 + 34 * max(1, len(self.look.series)))

    def paintEvent(self, e):
        lk = self.look
        with lk.lock:
            rows = [(key, label, log, list(lk.values.get(key, []))) for key, label, log in lk.series]
            events = list(lk.events)
        if not rows:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()
        fm = p.fontMetrics()
        left = min(int(W * .45), 24 + max(fm.horizontalAdvance(f'{label}  -0.00e-00') for _, label, _, _ in rows))
        right = 10
        h = (H - 16) / len(rows)
        ts = [t for *_, vals in rows for t, _ in vals]
        t0, t1 = (min(ts), max(ts)) if ts else (0, 1)
        t1 = max(t1, t0 + 1)
        X = lambda t: left + (t - t0) / (t1 - t0) * (W - left - right)  # noqa: E731
        cursor = lk.cursor_t()
        for i, (key, label, log, vals) in enumerate(rows):
            y0 = 4 + i * h
            p.setPen(TEXT)
            now = vals[-1][1] if vals else None
            if cursor is not None and vals:
                now = min(vals, key=lambda tv: abs(tv[0] - cursor))[1]
            shown = '' if now is None else (f'{now:.2e}' if log else (f'{now:,.0f}' if abs(now) >= 100 else f'{now:.4g}'))
            p.drawText(QRectF(4, y0, left - 10, h), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, f'{label}  {shown}')
            grid = QColor(TEXT)
            grid.setAlpha(40)
            p.setPen(QPen(grid, 1))
            p.drawLine(QPointF(left, y0 + h - 4), QPointF(W - right, y0 + h - 4))
            if len(vals) < 2:
                continue
            ys = np.array([v for _, v in vals], float)
            if log:
                ys = np.log10(np.maximum(ys, 1e-16))
            lo, hi = float(ys.min()), float(ys.max())
            if hi - lo <= 1e-6 * max(abs(hi), abs(lo), 1e-12) or hi - lo < 1e-12:   # constant to rounding: a flat line
                lo, hi = lo - 1, hi + 1
            Y = lambda v: y0 + h - 6 - (v - lo) / (hi - lo) * (h - 12)  # noqa: E731
            p.setPen(QPen(CURVE, 2))
            pts = [QPointF(X(t), Y(v)) for (t, _), v in zip(vals, ys)]
            p.drawPolyline(QPolygonF(pts))
        p.setPen(QPen(EVENT, 1.5))
        for t, _ in events:
            p.drawLine(QPointF(X(t), 2), QPointF(X(t), H - 14))
        if cursor is not None:
            p.setPen(QPen(MARK, 1.5, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(X(cursor), 2), QPointF(X(cursor), H - 14))
        p.setPen(TEXT)
        p.drawText(QRectF(left, H - 14, W - left - right, 14), Qt.AlignmentFlag.AlignLeft, tr('lab.regard.pas', 'pas {t}').format(t=int(t0)))
        p.drawText(QRectF(left, H - 14, W - left - right, 14), Qt.AlignmentFlag.AlignRight, tr('lab.regard.pas', 'pas {t}').format(t=int(t1)))
        p.end()


class Drawer(QThread):
    """Draws the newest thing to see whenever it or the camera changed. While it turns by itself it rests three times
    as long as a picture took between two pictures (a quarter of a core at most), and it draws nothing while the view
    is hidden (another tab in front, the window closed or folded away) (1.25.5)."""

    def __init__(self, look):
        super().__init__()
        self.look, self.stop = look, False

    def run(self):
        lk = self.look
        last_key, last_turn, cost = None, 0., .1
        while not self.stop:
            if not lk.shown:
                time.sleep(.2)
                continue
            job = lk.job()
            if job is None:
                time.sleep(.04)
                continue
            key, vol, t, drag = job
            if lk.gpu:                                             # the card turns the view: here, only a new volume
                key = (id(vol), key[3], lk.version_marks)
                if key == last_key:
                    time.sleep(.03)
                    continue
                last_key = key
                try:
                    new = dict(lk.pictures)
                    new['3d'], new['t'] = eclat.Frame(vol, soft=lk.softly), t
                    shown = framed(vol, lk.follow)[1:]
                    for a in range(3):
                        new[a] = flat_picture(vol, a, lk.marks, shown)
                    lk.pictures = new
                    lk.drawn += 1
                except Exception as e:
                    lk.error = f'{type(e).__name__}: {e}'
                    time.sleep(.5)
                continue
            turning = lk.turning and not drag and not lk.dragging
            if key == last_key and not (turning and time.time() - last_turn > max(.25, 3 * cost)):
                time.sleep(.04)
                continue
            last_key, last_turn = key, time.time()
            t_draw = time.time()
            try:
                yaw = lk.yaw + (2 * math.pi * (time.time() - lk.t_turn) / TURN_S if turning else 0.)
                if turning:
                    lk.shown_yaw = yaw
                img, shown = volume_image(vol, lk.follow, yaw, lk.pitch, lk.zoom, DRAG_SIDE if drag else SIDE, lk.marks)
                new = dict(lk.pictures)                          # made whole, then swapped: never seen half done
                new['3d'], new['t'] = img, t
                if not drag:
                    for a in range(3):
                        new[a] = flat_picture(vol, a, lk.marks, shown)
                lk.pictures = new
                lk.drawn += 1
                if not drag:
                    cost = time.time() - t_draw
            except Exception as e:   # a picture that fails is said, never a crash
                lk.error = f'{type(e).__name__}: {e}'
                time.sleep(.5)


class Regard(QWidget):
    def __init__(self, views=VIEWS, every=50):
        super().__init__()
        self.lock = threading.Lock()
        self.series, self.values, self.events, self.marks = [], {}, [], []
        self.newest, self.moments, self.cursor, self.folder = None, Moments(every=every), None, None
        self.every = every
        self.yaw, self.pitch, self.zoom, self.follow, self.turning, self.dragging = .6, -.35, 1., True, True, False
        self.t_turn, self.shown_yaw, self.version, self.pictures, self.drawn, self.error = time.time(), .6, 0, {}, 0, None
        self.title_text, self.shown = '', True
        self.gpu, self.softly, self.version_marks = False, True, 0     # 1.29: set by View3D when there is a graphics card
        self.runner, self.held, self.delay, self._stopping = None, False, 0, False     # 1.25.12: play, pause, speed
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        top = QHBoxLayout()
        self.title = QLabel()
        top.addWidget(self.title, 1)
        self.view_box = QComboBox()
        self.set_views(views)
        self.view_box.currentIndexChanged.connect(lambda *_: setattr(self, 'view_now', self.view_box.currentData()))
        self.view_box.setToolTip(tr('lab.regard.couleurs_aide', 'Ce que disent les couleurs (pour les moments à venir)'))
        top.addWidget(self.view_box)
        self.follow_box = QCheckBox(tr('lab.regard.suivre', 'Suivre la matière'))
        self.follow_box.setChecked(True)
        self.follow_box.setToolTip(tr('lab.regard.suivre_aide', 'Centre la vue sur la matière et la cadre ; décoché : tout le cube'))
        self.follow_box.toggled.connect(self._follow)
        top.addWidget(self.follow_box)
        self.turn_box = QCheckBox(tr('lab.regard.tourner', 'Tourner'))
        self.turn_box.setChecked(True)
        self.turn_box.toggled.connect(self._turn)
        top.addWidget(self.turn_box)
        fit = QPushButton(tr('lab.regard.recadrer', 'Recadrer'))
        fit.clicked.connect(self.fit)
        top.addWidget(fit)
        shot = QPushButton(tr('lab.regard.photo', 'Image'))
        shot.setToolTip(tr('lab.regard.photo_aide', 'Enregistre ce qui est montré (PNG)'))
        shot.clicked.connect(self.save_picture)
        top.addWidget(shot)
        lay.addLayout(top)
        mid = QHBoxLayout()
        self.view3d = View3D(self)
        mid.addWidget(self.view3d, 3)
        flats = QGridLayout()
        flats.setSpacing(4)
        self.flats = []
        for i, name in enumerate((tr('lab.regard.dessus', 'de dessus'), tr('lab.regard.face', 'de face'), tr('lab.regard.cote', 'de côté'))):
            lab = QLabel()
            lab.setFixedSize(FLAT, FLAT)
            lab.setStyleSheet('background:#0b0e14;border-radius:4px')
            cap = QLabel(name)
            cap.setStyleSheet('color:#9aa5ad;font-size:11px')
            flats.addWidget(cap, 2 * i, 0)
            flats.addWidget(lab, 2 * i + 1, 0)
            self.flats.append(lab)
        flats.setRowStretch(6, 1)
        flat_box = QWidget()
        flat_box.setLayout(flats)
        flat_box.setToolTip(tr('lab.regard.plats_aide', 'Tout le cube vu à travers ; le cadre bleu : la partie que montre la vue 3D'))
        mid.addWidget(flat_box, 0)
        lay.addLayout(mid, 1)
        self.curves = Curves(self)
        lay.addWidget(self.curves)
        row = QHBoxLayout()
        self.play = QPushButton(tr('lab.regard.pause', '⏸ Pause'))     # 1.25.12: the run itself, from its view
        self.play.setToolTip(tr('lab.regard.pause_aide', 'Mettre en pause ce qui tourne, ou le relancer (barre d’espace quand la vue a le focus)'))
        self.play.clicked.connect(self.toggle_run)
        self.play.setEnabled(False)
        row.addWidget(self.play)
        self.speed = QComboBox()
        for ms, text in ((0, tr('lab.regard.v_max', 'Vitesse : pleine')), (60, tr('lab.regard.v_vite', 'Vitesse : rapide')),
                         (250, tr('lab.regard.v_moyen', 'Vitesse : moyenne')), (800, tr('lab.regard.v_lent', 'Vitesse : lente')),
                         (2000, tr('lab.regard.v_tres_lent', 'Vitesse : très lente'))):
            self.speed.addItem(text, ms)
        self.speed.setToolTip(tr('lab.regard.vitesse_aide', 'Ralentir ce qui tourne pour le regarder (une attente à chaque image), et la vitesse du replay des moments'))
        self.speed.currentIndexChanged.connect(lambda *_: setattr(self, 'delay', int(self.speed.currentData() or 0)))
        row.addWidget(self.speed)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setEnabled(False)
        self.slider.valueChanged.connect(self._slide)
        self.slider.setToolTip(tr('lab.regard.moments_aide', 'Revenir à un moment gardé'))
        row.addWidget(QLabel(tr('lab.regard.moments', 'Moments')))
        self.replay = QPushButton(tr('lab.regard.rejouer', '▶ Rejouer'))
        self.replay.setCheckable(True)
        self.replay.setToolTip(tr('lab.regard.rejouer_aide', 'Rejouer les moments gardés, du début (ou d’où vous êtes) jusqu’au dernier, à la vitesse choisie'))
        self.replay.toggled.connect(self._replay)
        self.replay.setEnabled(False)
        row.addWidget(self.replay)
        self.replayer = QTimer(self)
        self.replayer.timeout.connect(self._replay_step)
        row.addWidget(self.slider, 1)
        self.live = QPushButton(tr('lab.regard.direct', '● Direct'))
        self.live.clicked.connect(self.go_live)
        self.live.setEnabled(False)
        row.addWidget(self.live)
        lay.addLayout(row)
        self.caption = QLabel()
        self.caption.setWordWrap(True)
        lay.addWidget(self.caption)
        self._seen, self._moments = None, 0
        self.drawer = Drawer(self)
        self.drawer.start(QThread.Priority.LowPriority)
        self.timer = QTimer(self, interval=80)
        self.timer.timeout.connect(self._refresh)
        self.timer.start()

    # ----- what a kit calls
    def set_views(self, views):
        self.view_box.clear()
        for k in views:
            self.view_box.addItem(F.labels().get(k, k), k)
        self.view_now = self.view_box.currentData()                # read by feed(), which another thread may call

    def view(self):
        return self.view_box.currentData() or 'canaux'

    def set_series(self, series):
        with self.lock:
            self.series = [tuple(s) for s in series]
        self.curves.updateGeometry()

    def set_marks(self, marks):
        self.marks = [dict(m) for m in marks]
        self.version_marks += 1
        if self.view3d.glass is not None:
            self.view3d.glass.marks = self.marks
        self.changed()

    def start(self, title, folder=None, every=None):
        with self.lock:
            self.values, self.events, self.newest, self.cursor = {}, [], None, None
            self.every = every or self.every
            self.moments = Moments(folder, every=self.every)
            self.folder = Path(folder) if folder else None
            self.pictures = {}
        self.title_text = title
        self.changed()

    def feed(self, t, rgba=None, A=None, measures=None, events=None):
        """From any thread: what the world is at step t. rgba (n, n, n, 4) uint8 as the engine draws it, or A the
        matter (channels, n, n, n); measures {key: value}; events: texts of what happened at that step."""
        self.softly = rgba is None or self.view_now == 'canaux'
        vol = shrink_rgba(rgba) if rgba is not None else (eclat.picture_of if self.gpu else rgba_of)(shrink_matter(A))
        with self.lock:
            for k, v in (measures or {}).items():
                self.values.setdefault(k, []).append((t, float(v)))
            for e in events or []:
                self.events.append((t, e))
            self.newest = (t, vol)
        if self.moments.want(t):
            self.moments.add(t, vol)
        self._wait_here()

    # ----- play, pause, speed (1.25.12): the view holds the run that feeds it
    def _wait_here(self):
        """Called by feed. In the run's own thread: its pause and the chosen speed are kept here, between two pictures.
        A run that has a `paused` flag is paused through it (the strip at the top shows it too); one that has not is
        held here. Never in the window's own thread: nothing waits there."""
        app = QApplication.instance()
        me = QThread.currentThread()
        if app is None or me is app.thread():
            return
        self.runner = me
        end = time.time() + self.delay / 1000.
        while True:
            if self._stopping or me.isInterruptionRequested() or getattr(me, 'stop', False) is True:
                return
            if self.held and not hasattr(me, 'paused'):
                time.sleep(.05)
                continue
            if getattr(me, 'paused', False) is True:          # its own pause: wait with it, so a slowed run stays slow
                time.sleep(.05)
                end = time.time() + self.delay / 1000.
                continue
            left = end - time.time()
            if left <= 0:
                return
            time.sleep(min(left, .05))

    def running_now(self):
        r = self.runner
        try:
            return r is not None and r.isRunning()
        except RuntimeError:
            return False

    def is_paused(self):
        r = self.runner
        return bool(getattr(r, 'paused', self.held)) if self.running_now() else False

    def toggle_run(self):
        r = self.runner
        if not self.running_now():
            return
        if hasattr(r, 'paused'):
            r.paused = not r.paused
        else:
            self.held = not self.held
        self._show_play()

    def _show_play(self):
        on = self.running_now()
        self.play.setEnabled(on)
        self.play.setText(tr('lab.regard.reprendre', '▶ Reprendre') if on and self.is_paused() else tr('lab.regard.pause', '⏸ Pause'))

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Space and self.running_now():
            self.toggle_run()
            return
        super().keyPressEvent(e)

    def _replay(self, on):
        n = len(self.moments.items)
        if on and n > 1:
            if self.cursor is None or self.cursor >= n - 1:
                self.cursor = 0
                self.changed()
            self.replayer.start(max(80, int(self.speed.currentData() or 0) or 150))
            self.replay.setText(tr('lab.regard.arreter_replay', '⏹ Arrêter'))
        else:
            self.replayer.stop()
            self.replay.setText(tr('lab.regard.rejouer', '▶ Rejouer'))
            if on:
                self.replay.setChecked(False)

    def _replay_step(self):
        n = len(self.moments.items)
        i = 0 if self.cursor is None else self.cursor + 1
        if i >= n:
            self.replay.setChecked(False)
            return
        self.cursor = i
        self.replayer.setInterval(max(80, int(self.speed.currentData() or 0) or 150))
        self._moving = True
        self.slider.setValue(i)
        self._moving = False
        self.changed()

    def open(self, folder, title=None):
        """Look again at a past run: its moments, and its serie.csv for the curves (first column: the step)."""
        folder = Path(folder)
        with self.lock:
            self.moments = Moments.read(folder)
            self.folder, self.values, self.events, self.newest = folder, {}, [], None
            f = folder / 'serie.csv'
            if f.exists():
                with open(f, encoding='utf-8') as fh:
                    rd = csv.reader(fh)
                    head = next(rd, [])
                    for r in rd:
                        try:
                            t = int(float(r[0]))
                        except (ValueError, IndexError):
                            continue
                        for k, v in zip(head[1:], r[1:]):
                            try:
                                self.values.setdefault(k, []).append((t, float(v)))
                            except ValueError:
                                pass
            if self.moments.items:
                self.cursor = len(self.moments.items) - 1
        self.title_text = title or folder.name
        self.changed()
        return len(self.moments.items)

    def newest_picture(self):                             # not « grab »: that is Qt's own (a picture of the widget)
        """The newest picture fed, as (step, rgba): what a tool gives the wall of everything (`grab` in running())."""
        with self.lock:
            return self.newest

    def spotted(self, within=20.):
        """The newest event if it came less than `within` seconds ago (for the strip's purple), else None."""
        e = getattr(self, '_event_seen', None)
        return e[1] if e and time.time() - e[0] < within else None

    # ----- the camera
    def changed(self):
        self.version += 1

    def fit(self):
        self.zoom, self.pitch = 1., -.35
        self.follow_box.setChecked(True)
        self.turn_box.setChecked(True)
        self.changed()

    def hold(self):
        self.turn_box.setChecked(False)

    def _follow(self, on):
        self.follow = on
        self.changed()

    def _turn(self, on):
        if not on:
            self.yaw = self.shown_yaw                          # stop where it is
        else:
            self.t_turn = time.time()
        self.turning = on
        self.changed()

    def cursor_t(self):
        if self.cursor is None or not self.moments.items:
            return None
        return self.moments.items[min(self.cursor, len(self.moments.items) - 1)][0]

    def _slide(self, i):
        if not self.slider.isEnabled() or self._moving:
            return
        n = len(self.moments.items)
        self.cursor = None if (i >= n - 1 and self.newest is not None) else i
        self.changed()

    _moving = False

    def go_live(self):
        if self.replay.isChecked():
            self.replay.setChecked(False)
        self.cursor = None
        self.changed()

    def job(self):
        """(key, volume, step, dragging) of what to draw now, or None."""
        with self.lock:
            if self.cursor is not None and self.moments.items:
                i = min(self.cursor, len(self.moments.items) - 1)
                key = ('m', i)
                if getattr(self, '_cache', (None,))[0] != key:
                    self._cache = (key,) + self.moments.get(i)
                _, t, vol = self._cache
            elif self.newest is not None:
                t, vol = self.newest
            else:
                return None
            return ((self.version, self._cache[0] if self.cursor is not None else id(vol), self.dragging, self.follow), vol, t, self.dragging)

    # ----- the screen
    def _refresh(self):
        w = self.window()
        self.shown = self.isVisible() and not w.isMinimized()
        if self.error:
            self.caption.setText(tr('lab.regard.erreur', 'L’image n’a pas pu être dessinée : ') + self.error)
        n = len(self.moments.items)
        if n != self._moments:
            self._moments = n
            self._moving = True
            self.slider.setEnabled(n > 1)
            self.slider.setRange(0, max(n - 1, 0))
            if self.cursor is None:
                self.slider.setValue(max(n - 1, 0))
            self._moving = False
        self.live.setEnabled(self.cursor is not None and self.newest is not None)
        self.replay.setEnabled(len(self.moments.items) > 1)
        self._show_play()
        if self.events and getattr(self, '_events_n', 0) != len(self.events):
            self._events_n = len(self.events)
            self._event_seen = (time.time(), self.events[-1][1])
        live = self.cursor is None
        state = tr('lab.regard.en_direct', 'en direct') if live and self.newest is not None else (
            tr('lab.regard.moment', 'moment gardé {i} / {n}').format(i=(self.cursor or 0) + 1, n=n) if n else '')
        self.title.setText(f'<b>{self.title_text}</b>' + (f' · {state}' if state else ''))
        img = self.pictures.get('3d')
        if img is not None and img is not self._seen:
            self._seen = img
            self.view3d.put(img)
            for a, lab in enumerate(self.flats):
                if a in self.pictures:
                    lab.setPixmap(QPixmap.fromImage(self.pictures[a]))
            t = self.pictures.get('t')
            ev = [e for et, e in self.events if et == t]
            self.caption.setText(tr('lab.regard.legende', 'pas {t}').format(t=t) + (' · ' + ' · '.join(ev) if ev else '')
                                 + ('' if live else ' · ' + tr('lab.regard.couleurs_gardees', 'couleurs du moment gardé')))
            self.curves.update()
        elif self._moments != getattr(self, '_curves_n', None):
            self._curves_n = self._moments
            self.curves.update()

    def save_picture(self):
        """What is shown (the 3D view, the flat views, the curves) as one PNG in folder/images or the data folder."""
        pix = self.grab()
        base = self.folder or (Path.home() / 'Atelier primordial')
        d = base / 'images'
        d.mkdir(parents=True, exist_ok=True)
        k = 1
        while (d / f'regard_{k:03d}.png').exists():
            k += 1
        f = d / f'regard_{k:03d}.png'
        pix.save(str(f))
        self.caption.setText(tr('lab.regard.enregistre', 'Image enregistrée : {f}').format(f=f))
        return f

    def stop(self):
        self._stopping = True                                    # a run held here goes on to its end
        self.replayer.stop()
        self.drawer.stop = True
        self.drawer.wait(5000)

    def closeEvent(self, e):
        self.stop()
        super().closeEvent(e)


# ---------- one 3D window for anything that runs (1.25.5)
def ask_picture(ask, show='especes', focus=None):
    """Ask a running world (a dish's runner or the live world's stepper: their ask(fn) is served between two steps,
    also while paused) for its 3D picture, lit by its dense parts (level_of) so a haze stays faint. Returns the job."""
    def fn(u):
        rgba = u.rgba(level_of(u.A.sum(0)), 1.2, show)
        if focus:
            from .. import boite
            found = boite.locate(u, focus)
            if found:
                rgba = boite.focus_rgba(rgba, found['mask'])
        return dict(rgba=rgba, pas=int(u.tick))
    return ask(fn, '3D')


class Window3D(QWidget):
    """A simulation in 3D, in its own window kept above the Atelier's (it cannot hide behind it), drawn by the graphics
    card when there is one, else on the processor (1.29; 1.25.5: the processor only; before, a dish's 3D used the graphics card, and the live world, the
    robustness test and the clouds had none). It holds a Regard: follow and frame, drag to turn, the flat views, and
    the moments seen since it opened, with a slider.

    grab() is called about twice a second and returns None (nothing new), (t, rgba) or (t, A), or a job of
    chambres (done, result with 'rgba' and 'pas', error) that the window waits for. `views`: the colourings offered;
    grab can read the one chosen with self.look.view()."""

    def __init__(self, parent, title, grab, views=VIEWS, every_s=.5):
        super().__init__(parent, Qt.WindowType.Window)
        self.fetch, self.job, self.every_s, self.last, self.closed = grab, None, every_s, 0., False   # not « grab »: Qt's
        self.setWindowTitle(tr('lab.regard.fenetre', 'Vue 3D · {n}').format(n=title))
        self.resize(980, 760)
        lay = QVBoxLayout(self)
        self.look = Regard(views=views, every=1)
        self.look.curves.hide()
        self.look.start(title)
        lay.addWidget(self.look)
        self.said = QLabel(tr('lab.regard.attente', 'En attente de la première image…'))
        self.said.setStyleSheet('color:#9aa5ad;font-size:11px')
        lay.addWidget(self.said)
        self.timer = QTimer(self, interval=100)
        self.timer.timeout.connect(self.tick)
        self.timer.start()

    def tick(self):
        if self.closed or not self.look.shown:
            return
        if self.job is not None:
            if not self.job.done:
                return
            job, self.job = self.job, None
            res = job.result or {}
            if res.get('rgba') is not None:
                self.look.feed(int(res.get('pas', 0)), rgba=res['rgba'])
                self.said.setText(tr('lab.regard.pas_tourner', 'pas {t} · glisser pour tourner, molette pour s’approcher').format(t=res.get('pas', 0)))
            elif job.error:
                self.said.setText(tr('lab.regard.vue_impossible', 'Vue impossible : {e}').format(e=job.error))
            return
        if time.time() - self.last < self.every_s:
            return
        self.last = time.time()
        try:
            got = self.fetch()
        except Exception as e:                                  # said, never a crash
            self.said.setText(tr('lab.regard.vue_impossible', 'Vue impossible : {e}').format(e=f'{type(e).__name__}: {e}'))
            return
        if got is None:
            return
        if hasattr(got, 'done'):
            self.job = got
            return
        t, what = got
        if getattr(self, '_feeding', False):                     # the last one is still being turned into a picture
            return
        self._feeding = True

        def feed():                                              # off the window's thread: a big cube takes a moment
            try:
                if what.ndim == 4 and what.shape[-1] == 4 and what.dtype == np.uint8:
                    self.look.feed(int(t), rgba=what)
                else:
                    self.look.feed(int(t), A=np.asarray(what, np.float32))
            except Exception as e:
                self.look.error = f'{type(e).__name__}: {e}'
            finally:
                self._feeding = False
        threading.Thread(target=feed, daemon=True).start()
        self.said.setText(tr('lab.regard.pas_tourner', 'pas {t} · glisser pour tourner, molette pour s’approcher').format(t=int(t)))

    def bring(self):
        """Show it in front, unfolded."""
        self.last = 0.                                          # a fresh picture at once
        from .onglets import host, show
        if host() is not None:                                  # 1.25.11: on the desk, beside, in small
            return show(self, self.windowTitle(), getattr(self, '_dock_place', None) or 'petit')
        self.showNormal() if self.isMinimized() else self.show()
        self.raise_()
        self.activateWindow()
        return self

    def closeEvent(self, e):
        """Closing only hides it (1.25.7): the window, its view and its drawing thread are kept and shown again when
        asked, so nothing is torn down and built again each time (a close then an open made the Atelier die on a
        tester's computer). Hidden, it draws nothing and asks nothing. end() closes it for good."""
        if getattr(self, '_ending', False):
            self.closed = True
            self.timer.stop()
            self.look.stop()
            super().closeEvent(e)
        else:
            e.ignore()
            self.hide()

    def end(self):
        """Close for good: when the Atelier closes, or what it showed is gone."""
        self._ending = True
        self.close()
