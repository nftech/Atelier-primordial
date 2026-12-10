"""Paints the shaded voxel pixels of voxels.py into a QImage, crisp (no smoothing)."""
from PySide6.QtCore import QPointF
from PySide6.QtGui import QColor, QImage, QPainter, QPolygonF

from .. import voxels as V

BG = QColor(12, 14, 21)


def image(mass, colour, target=360, turn=0):
    w, h, polys = V.faces(mass, colour, target, turn)
    img = QImage(max(w, 8), max(h, 8), QImage.Format.Format_RGB32)
    img.fill(BG)
    q = QPainter(img)
    q.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    q.setPen(QColor(0, 0, 0, 0))
    for pts, rgb in polys:
        q.setBrush(QColor(*rgb))
        q.drawPolygon(QPolygonF([QPointF(x, y) for x, y in pts]))
    q.end()
    return img


def two_views(mass, colour, target=300):
    """The piece from the front and from the opposite side, side by side."""
    a, b = image(mass, colour, target, 0), image(mass, colour, target, 2)
    out = QImage(a.width() + b.width() + 12, max(a.height(), b.height()), QImage.Format.Format_RGB32)
    out.fill(BG)
    q = QPainter(out)
    q.drawImage(0, (out.height() - a.height()) // 2, a)
    q.drawImage(a.width() + 12, (out.height() - b.height()) // 2, b)
    q.end()
    return out
