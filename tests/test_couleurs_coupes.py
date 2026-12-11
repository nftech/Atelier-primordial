"""1.22.0: each cut shows where the other cuts pass in their own colour (X, Y, Z), as the 3D view outlines them;
and the dishes of their models fill with one creature in every model at once."""
import os
import sys
import unittest
from pathlib import Path

import numpy as np

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PySide6.QtWidgets import QApplication  # noqa: E402

APP = QApplication.instance() or QApplication([])


class CutColours(unittest.TestCase):

    def test_each_line_names_the_cut_it_marks(self):
        from primordial.app.coupes import CutPanel
        frame = np.zeros((8, 10, 12, 4), np.uint8)
        point = (2, 3, 4)
        for kind, axes in (('X', (1, 2)), ('Y', (0, 2)), ('Z', (0, 1))):
            panel = CutPanel(kind)
            panel.show_frame(frame, point)
            self.assertEqual(panel._line_axes, axes)
            self.assertEqual(panel._lines, tuple(point[a] for a in axes))     # each line where that cut passes
        panel = CutPanel('X')
        panel.upright = True
        panel.show_frame(frame, point)
        self.assertEqual(panel._line_axes, (2, 1))                            # standing: the rows are the third axis

    def test_the_3d_outlines_follow_the_point_in_the_same_colours(self):
        from primordial.app import vivant
        from primordial.app.coupes import TINT
        live = vivant.Live(force_cpu=True, n=16)
        try:
            live.show()
            APP.processEvents()
            live.point = [3.2, 7.6, 11.0]
            rims = live._rims()
            if rims is None:                    # cut views hidden in this layout: nothing to outline
                self.skipTest('cuts hidden')
            pts, cols = rims
            shape = live.world_shape()
            order = (1, 0, 2) if vivant.standing(live.settings) else (2, 1, 0)
            want = [float(np.floor(v + .5) % n) + .5 for v, n in zip(live.point, shape)]
            self.assertEqual(pts, tuple(want[a] for a in order))
            rgb = lambda k: tuple(int(TINT[k][i:i + 2], 16) / 255 for i in (1, 3, 5))
            self.assertEqual(cols, tuple(rgb('XYZ'[a]) for a in order))
        finally:
            live.close()


class Populate(unittest.TestCase):

    def test_one_creature_in_every_model_of_its_dimension(self):
        from primordial.app import modeles as M
        entries = [M.Entry(p) for p in M.found()]
        db = M.DishBench(entries, M.default_opts(entries))
        try:
            db.find.setText('Orbium')
            db.populate()
            want = 1 + sum(1 for e in db.entries if 2 in e.native())
            self.assertEqual(len(db.tiles), min(want, db.MOST))
            self.assertIn('Lenia', db.tiles[0].dish.title)                    # Chan's own Lenia first
            for _ in range(5):
                db.tick()
            db.populate()                                                     # again: replaced, not added
            self.assertEqual(len(db.tiles), min(want, db.MOST))
        finally:
            db.close()


if __name__ == '__main__':
    unittest.main()
