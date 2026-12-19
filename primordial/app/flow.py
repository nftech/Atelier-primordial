"""Flow: a layout that wraps (1.25.3, its own file since 1.25.6): its widgets fill a line, then go on to the next, so a
row of many buttons never forces a window wider than the screen. Used by the strip at the top of the window and the
bench's row of tools."""
from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtWidgets import QHBoxLayout, QLayout, QWidget


class Flow(QLayout):
    """A layout that wraps: the chips fill a line, then go on to the next, so every one stays in sight however many
    run (1.25.3; before, a single line pushed them out of the window)."""

    def __init__(self, parent=None, gap=6):
        super().__init__(parent)
        self.items, self.gap = [], gap
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item):
        self.items.append(item)

    def count(self):
        return len(self.items)

    def itemAt(self, i):
        return self.items[i] if 0 <= i < len(self.items) else None

    def takeAt(self, i):
        return self.items.pop(i) if 0 <= i < len(self.items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._place(QRect(0, 0, width, 0), False)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._place(rect, True)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize(0, 0)
        for it in self.items:
            if not it.isEmpty():
                size = size.expandedTo(it.sizeHint())
        return size

    def _place(self, rect, really):
        x, y, line = rect.x(), rect.y(), 0
        for it in self.items:
            if it.isEmpty():                                   # a hidden chip takes no room
                continue
            hint = it.sizeHint()
            if x > rect.x() and x + hint.width() > rect.right() + 1:
                x, y, line = rect.x(), y + line + self.gap, 0
            if really:
                it.setGeometry(QRect(QPoint(x, y), hint))
            x += hint.width() + self.gap
            line = max(line, hint.height())
        return y + line - rect.y()


def pair(*widgets):
    """Widgets kept together on one line of a Flow (a label and its control)."""
    w = QWidget()
    lay = QHBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    for x in widgets:
        lay.addWidget(x)
    return w
