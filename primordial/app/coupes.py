"""The cut panels of the live world: each shows one surface through the cube, flat or curved,
chosen in its own list. Display and gestures only; the surfaces are in surfaces.py.

  wheel                 flat cut: move it along its axis; tilted rectangle: move it along its normal;
                        sphere or cylinder: change the radius
  Shift + wheel         turn (tilted rectangle and cylinder)
  Ctrl + wheel          tilt (tilted rectangle and cylinder)
  click                 every panel now goes through the clicked cell

Pixels are drawn at a whole number of screen pixels each, so every cell is the same size, with a soft
relief taken from how much matter there is (light from the top left). `smooth` blends them instead.
"""
import numpy as np
from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import QComboBox, QWidget

from .. import surfaces as S
from ..i18n import tr, label as label_tr

TINT = {'X': '#ff8f6b', 'Y': '#7ddc7d', 'Z': '#5aa9ff', 'incline': '#e6d36a', 'sphere': '#c58cff', 'cylindre': '#6be0d8'}
BG = np.array([20, 21, 28], float)


LIGHT = np.array([-.45, -.55, .70]) / np.linalg.norm([-.45, -.55, .70])


def shade(v):
    """(rows, cols, 4) sampled colours and opacity -> (rows, cols, 3) uint8 over the dark background,
    with a relief: how much matter there is, read as height, lit from the top left."""
    a = v[..., 3] / 255
    gy, gx = np.gradient(a)
    nrm = np.stack([-gx * 2.2, -gy * 2.2, np.ones_like(a)], axis=-1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    light = .62 + .5 * np.clip(nrm @ LIGHT, 0, 1)
    k = np.clip(a * 1.6, 0, 1)[..., None]
    rgb = v[..., :3] * light[..., None] * k + BG * (1 - k)
    return np.clip(rgb, 0, 255).astype(np.uint8)


# how a wall between stacked rooms is drawn: colour, line, word (PROPOSAL)
WALLS = {'fermee': ((236, 238, 245), Qt.PenStyle.SolidLine, tr('lab.coupes.ferme', 'fermé')),
         'permeable': ((90, 200, 255), Qt.PenStyle.DashLine, tr('lab.coupes.permeable', 'perméable')),
         'sensible': ((255, 206, 84), Qt.PenStyle.DotLine, 'sensible'),
         'ouverte': ((150, 160, 180), Qt.PenStyle.DashDotLine, 'ouvert')}


class CutPanel(QWidget):
    picked = Signal(object)          # the clicked point, cell coordinates
    moved = Signal(int, int)         # axis, step: a flat cut moved along its axis

    def __init__(self, kind='X', parent=None):
        super().__init__(parent)
        self.kind, self.az, self.el, self.offset, self.radius = kind, 30., 20., 0., None
        self.pts, self._img, self._lines, self._note = None, None, None, ''
        self._line_axes = None           # the axes of the cuts the two lines show: each line in that cut's colour (1.22.0)
        self.smooth = False              # False: crisp cells; True: blended
        self.arrows, self._flow = False, None   # the matter's move in this plane, as arrows (flat cuts)
        self.upright = False             # True (a stack of cubes): in the X and Y cuts the third axis runs up the picture
        self.walls = ()                  # walls between stacked rooms: (layer where the upper room starts, kind)
        self.setMinimumSize(200, 170)
        self.choice = QComboBox(self)
        self.choice.addItems([label_tr('surfaces', k, S.LABELS[k]) for k in S.KINDS])
        self.choice.setCurrentIndex(S.KINDS.index(kind))
        self.choice.activated.connect(lambda i: self.set_kind(S.KINDS[i]))
        self.choice.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def set_kind(self, kind):
        self.kind = kind
        self.choice.setCurrentIndex(S.KINDS.index(kind))
        self.update()

    def resizeEvent(self, e):
        self.choice.adjustSize()
        self.choice.move(self.width() - self.choice.width() - 4, 2)

    def show_frame(self, frame, point, flow=None):
        """Sample the coloured world (X, Y, Z, 4) on this panel's surface through `point`."""
        shape = frame.shape[:3]
        n = min(shape)
        if self.radius is None:
            self.radius = n / 4
        self.radius = float(np.clip(self.radius, 2, n / 2))
        self.pts = S.points(self.kind, shape, point, self.az, self.el, self.offset, self.radius)
        stand = self.upright and self.kind in ('X', 'Y')
        if stand:                                                # rows: the third axis, top room at the top
            self.pts = self.pts.transpose(1, 0, 2)[::-1]
        v = S.sample(frame, self.pts).astype(float)
        rgb = np.ascontiguousarray(shade(v))
        self._keep = rgb
        self._img = QImage(rgb.data, rgb.shape[1], rgb.shape[0], rgb.shape[1] * 3, QImage.Format.Format_RGB888)
        p = np.floor(np.asarray(point) + .5).astype(int) % np.array(shape)
        if self.kind in ('X', 'Y', 'Z'):
            ax = 'XYZ'.index(self.kind)
            rest = [a for a in range(3) if a != ax]
            self._lines = (p[rest[0]], p[rest[1]])               # row and column where the other two cuts pass
            self._line_axes = (rest[0], rest[1])
            if stand:
                self._lines = (shape[2] - 1 - p[2], p[rest[0]])
                self._line_axes = (2, rest[0])
            if flow is not None and self.arrows:                # the two in-plane parts of the move, and how much matter
                f = np.take(flow, int(p[ax]), axis=ax)
                if stand:
                    f = f.transpose(1, 0, 2)[::-1]
                    self._flow = (-f[..., 2], f[..., rest[0]], v[..., 3] / 255)
                else:
                    self._flow = (f[..., rest[0]], f[..., rest[1]], v[..., 3] / 255)
            else:
                self._flow = None
            self._note = tr('lab.coupes.lignes_et', '{kind} = {v} · lignes : {v2} et {v3}').format(kind=self.kind, v=p[ax], v2="XYZ"[rest[0]], v3="XYZ"[rest[1]])
        else:
            self._lines = None
            if self.kind == 'incline':
                self._note = tr('lab.coupes.orientation_decalage', 'orientation {az:.0f}° / {el:.0f}° · décalage {offset:+.0f}').format(az=self.az, el=self.el, offset=self.offset)
            elif self.kind == 'sphere':
                self._note = tr('lab.coupes.rayon_autour_du_point_haut_pole', 'rayon {radius:.0f} autour du point · haut = pôle').format(radius=self.radius)
            else:
                self._note = tr('lab.coupes.rayon_axe', 'rayon {radius:.0f} · axe {az:.0f}° / {el:.0f}°').format(radius=self.radius, az=self.az, el=self.el)
        self.update()

    def _rect(self):
        if self._img is None:
            return QRectF()
        top, w, h = 30, self.width() - 8, self.height() - 36
        iw, ih = self._img.width(), self._img.height()
        k = int(min(w / iw, h / ih))
        if k >= 1 and not self.smooth:                 # whole screen pixels per cell: every cell the same size
            cw, ch = iw * k, ih * k
        else:
            ratio = iw / ih
            cw, ch = (w, w / ratio) if w / ratio <= h else (h * ratio, h)
        return QRectF(int((self.width() - cw) / 2), int(top + (h - ch) / 2), int(cw), int(ch))

    def paintEvent(self, _):
        q = QPainter(self)
        q.fillRect(self.rect(), QColor('#14151c'))
        q.setPen(QColor(TINT[self.kind]))
        q.drawText(6, 16, self._note)
        if self._img is None:
            return
        r = self._rect()
        q.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, self.smooth)
        q.drawImage(r, self._img)
        cell = r.width() / self._img.width()
        if not self.smooth and cell >= 10:              # large cells: a fine dark seam between them
            q.setPen(QPen(QColor(11, 12, 18, 70), 1))
            for i in range(1, self._img.width()):
                x = int(r.x() + i * cell)
                q.drawLine(x, int(r.y()), x, int(r.bottom()))
            for j in range(1, self._img.height()):
                y = int(r.y() + j * cell)
                q.drawLine(int(r.x()), y, int(r.right()), y)
        if self._flow is not None and self.kind in ('X', 'Y', 'Z'):
            self._draw_arrows(q, r, cell)
        q.setPen(QPen(QColor(TINT[self.kind]), 1))
        q.drawRect(r)
        if self._lines is not None:
            n = self._img.width()
            cell = r.width() / n
            row, col = self._lines
            a_row, a_col = self._line_axes or (None, None)
            y = r.y() + (row + .5) * cell
            x = r.x() + (col + .5) * cell
            for axis, line in ((a_row, (r.x(), y, r.right(), y)), (a_col, (x, r.y(), x, r.bottom()))):
                c = QColor(TINT['XYZ'[axis]]) if axis is not None else QColor(255, 255, 255)
                c.setAlpha(200)                              # where that cut passes, in its own colour, as in the 3D view
                q.setPen(QPen(c, 1.5, Qt.PenStyle.DashLine))
                q.drawLine(*line)
        if self.upright and self.kind in ('X', 'Y'):
            for level, kind in self.walls:                     # the wall between two rooms, drawn as its kind
                rgb, style, word = WALLS[kind]
                y = r.y() + (self._img.height() - level) * cell
                q.setPen(QPen(QColor(*rgb), 2, style))
                q.drawLine(r.x(), y, r.right(), y)
                q.drawText(int(r.right() - q.fontMetrics().horizontalAdvance(word) - 4), int(y - 4), word)

    def _draw_arrows(self, q, r, cell):
        """One arrow per block of cells: the mean move of the matter there. All arrows share one scale: the
        longest is one block long, so a long arrow means fast, a dot means still."""
        fr, fc, a = self._flow
        k = max(1, int(np.ceil(14 / max(cell, 1e-6))))            # a block is at least 14 screen pixels
        mr, mc = fr.shape[0] // k, fr.shape[1] // k
        if min(mr, mc) < 2:
            return
        blocks = lambda x: x[:mr * k, :mc * k].reshape(mr, k, mc, k)
        w = blocks(a)
        ws = w.sum(axis=(1, 3))
        vr = (blocks(fr) * w).sum(axis=(1, 3)) / np.maximum(ws, 1e-9)
        vc = (blocks(fc) * w).sum(axis=(1, 3)) / np.maximum(ws, 1e-9)
        top = float(np.sqrt(vr ** 2 + vc ** 2)[ws > .3 * k * k * .1].max(initial=0))
        if top <= 0:
            return
        q.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        q.setPen(QPen(QColor(255, 255, 255, 235), 1.6))
        s = k * cell
        for i in range(mr):
            for j in range(mc):
                if ws[i, j] < .03 * k * k:
                    continue
                x0, y0 = r.x() + (j + .5) * s, r.y() + (i + .5) * s
                dx, dy = vc[i, j] / top * s * .95, vr[i, j] / top * s * .95
                x1, y1 = x0 + dx / 2, y0 + dy / 2
                q.drawLine(int(x0 - dx / 2), int(y0 - dy / 2), int(x1), int(y1))
                L = (dx * dx + dy * dy) ** .5
                if L > 4:                                          # the head
                    ux, uy = dx / L, dy / L
                    for sx, sy in ((-uy, ux), (uy, -ux)):
                        q.drawLine(int(x1), int(y1), int(x1 - 3.5 * ux + 2.5 * sx), int(y1 - 3.5 * uy + 2.5 * sy))
        q.setRenderHint(QPainter.RenderHint.Antialiasing, False)

    def mousePressEvent(self, e):
        r = self._rect()
        if self.pts is None or not r.contains(e.position()):
            return
        rows, cols = self.pts.shape[:2]
        i = min(rows - 1, int((e.position().y() - r.y()) / r.height() * rows))
        j = min(cols - 1, int((e.position().x() - r.x()) / r.width() * cols))
        self.picked.emit(self.pts[i, j].copy())

    def wheelEvent(self, e):
        step = 1 if e.angleDelta().y() > 0 else -1
        mods = e.modifiers()
        if mods & Qt.KeyboardModifier.ShiftModifier and self.kind in ('incline', 'cylindre'):
            self.az = (self.az + 5 * step) % 360
        elif mods & Qt.KeyboardModifier.ControlModifier and self.kind in ('incline', 'cylindre'):
            self.el = float(np.clip(self.el + 5 * step, -90, 90))
        elif self.kind in ('X', 'Y', 'Z'):
            self.moved.emit('XYZ'.index(self.kind), step)
        elif self.kind == 'incline':
            self.offset += step
        else:
            self.radius = (self.radius or 8) + step
        self.update()
