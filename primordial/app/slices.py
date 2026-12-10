"""A flat cut on screen: exact source voxels, nearest sampling, editable."""
import numpy as np
from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import QWidget

from ..geometry import plane, sample
from ..i18n import tr
from ..world import FIELDS
from .colors import slice_rgb

TITLES = {'xy': tr('lab.slices.coupe_xy_z_fixe', 'Coupe XY (z fixe)'), 'xz': tr('lab.slices.coupe_xz_y_fixe', 'Coupe XZ (y fixe)'), 'yz': tr('lab.slices.coupe_yz_x_fixe', 'Coupe YZ (x fixe)'), 'oblique': tr('lab.slices.coupe_oblique', 'Coupe oblique')}
TINT = {'xy': '#5aa9ff', 'xz': '#7ddc7d', 'yz': '#ff8f6b', 'oblique': '#e6d36a'}


class SliceView(QWidget):
    pressed = Signal(int, int, bool)        # row, col of the plane; True for the right button
    dragged = Signal(int, int)
    released = Signal()
    scrolled = Signal(int)

    def __init__(self, axis, parent=None):
        super().__init__(parent)
        self.axis = axis
        self.plane = None
        self._img = None
        self._cursor = None
        self._note = ''
        self.setMinimumSize(170, 150)
        self.setMouseTracking(False)

    def show_cut(self, snapshot, visible, cursor, oblique=None, fate=None):
        shape = snapshot.shape
        if self.axis == 'oblique':
            az, tilt, roll, off = oblique
            self.plane = plane(shape, 'oblique', off, az, tilt, roll)
            self._note = tr('lab.slices.azimut_inclinaison_rotation_decalage', 'azimut {az:.0f}° · inclinaison {tilt:.0f}° · rotation {roll:.0f}° · décalage {off:+.0f}').format(az=az, tilt=tilt, roll=roll, off=off)
        else:
            k = {'xy': 2, 'xz': 1, 'yz': 0}[self.axis]
            centre = (shape[::-1][k] - 1) / 2
            self.plane = plane(shape, self.axis, cursor[k] - centre)
            self._note = f"{'xyz'[k]} = {cursor[k]}"
        values = {f: sample(snapshot.fields[f], self.plane) for f in FIELDS}
        rgb = slice_rgb(values, visible)
        if fate is not None:                              # Bays: born green, stays amber, goes out red
            f = np.nan_to_num(sample(fate, self.plane)).astype(int)
            for code, colour in ((1, (80, 225, 120)), (2, (255, 190, 60)), (3, (235, 70, 60))):
                rgb[f == code] = colour
        rgb = np.ascontiguousarray(rgb[::-1])                              # v upwards
        self._keep = rgb
        self._img = QImage(rgb.data, rgb.shape[1], rgb.shape[0], rgb.shape[1] * 3, QImage.Format.Format_RGB888)
        hit = np.argwhere((self.plane['xyz'] == np.array(cursor)).all(axis=-1))
        self._cursor = tuple(hit[0]) if len(hit) else None
        self.update()

    def _rect(self):
        side = min(self.width(), self.height() - 20) - 3
        return QRectF((self.width() - side) / 2, 20, side, side)

    def _cell(self, e):
        if self.plane is None:
            return None
        r, n = self._rect(), self.plane['valid'].shape[0]
        col = int((e.position().x() - r.x()) / r.width() * n)
        row = n - 1 - int((e.position().y() - r.y()) / r.height() * n)
        return (row, col) if 0 <= row < n and 0 <= col < n else None

    def paintEvent(self, _):
        q = QPainter(self)
        q.fillRect(self.rect(), QColor('#14151c'))
        q.setPen(QColor(TINT[self.axis]))
        q.drawText(6, 14, f'{TITLES[self.axis]} · {self._note}')
        if self._img is None:
            return
        r = self._rect()
        q.drawImage(r, self._img)
        q.setPen(QPen(QColor(TINT[self.axis]), 1))
        q.drawRect(r)
        if self._cursor is not None:
            n = self.plane['valid'].shape[0]
            c = r.width() / n
            row, col = self._cursor
            q.setPen(QPen(QColor(255, 255, 255, 220), 1.5))
            q.drawRect(QRectF(r.x() + col * c, r.y() + (n - 1 - row) * c, c, c))

    def mousePressEvent(self, e):
        cell = self._cell(e)
        if cell:
            self.pressed.emit(cell[0], cell[1], e.button() == Qt.MouseButton.RightButton)

    def mouseMoveEvent(self, e):
        cell = self._cell(e)
        if cell and e.buttons():
            self.dragged.emit(*cell)

    def mouseReleaseEvent(self, _):
        self.released.emit()

    def wheelEvent(self, e):
        self.scrolled.emit(1 if e.angleDelta().y() > 0 else -1)
