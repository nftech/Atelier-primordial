"""Regard (app/regard.py): the 3D view follows and frames the matter, the flat views see through without fogging,
the moments are kept and read again. Nothing here is declared alive."""
import os
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')


def ball(n, centre, r=3., colour=0):
    g = np.indices((n, n, n)).astype(np.float32)
    d2 = sum(((g[i] - centre[i] + n / 2) % n - n / 2) ** 2 for i in range(3))   # wrapped
    v = np.zeros((n, n, n, 4), np.uint8)
    a = np.exp(-d2 / (2 * r * r))
    v[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
    v[..., colour] = 255
    return v


class Drawing(unittest.TestCase):
    def test_a_body_across_a_face_is_framed_whole(self):
        from primordial.app import regard as R
        n = 64
        v = ball(n, (1, 30, 63))                    # sits across two faces of the wrapped cube
        out, shift, start, m = R.framed(v)
        self.assertLess(m, 32)                      # cut to the body, not the cube
        self.assertEqual(out.shape[:3], (m, m, m))
        self.assertGreater(out[..., 3].sum(), .95 * v[..., 3].astype(float).sum())   # nothing of it cut away

    def test_without_follow_the_whole_cube(self):
        from primordial.app import regard as R
        v = ball(32, (16, 16, 16))
        out, shift, start, m = R.framed(v, follow=False)
        self.assertEqual(m, 32)
        self.assertIs(out, v)

    def test_flat_views_are_upright_and_ignore_a_thin_haze(self):
        from primordial.app import regard as R
        n = 32
        v = ball(n, (26, 16, 16))                  # high up (axis 0 is up)
        v[..., 3] = np.maximum(v[..., 3], 6)       # a haze in every cell
        v[..., 2] = np.where(v[..., 0] == 0, 255, 0)
        front = R.flat(v, 1)
        rows = front.astype(float).sum(axis=(1, 2))
        self.assertLess(int(np.argmax(rows)), n // 2)    # up is at the top of the picture
        bg = np.array(R.F.BG)
        far = front[n - 2, 2].astype(float)
        self.assertLess(np.abs(far - bg).max(), 30)      # 32 cells of haze stay faint, not a fog

    def test_level_keeps_a_haze_faint(self):
        from primordial.app import regard as R
        T = np.full((32, 32, 32), .01)
        T[10:14, 10:14, 10:14] = 1.
        self.assertGreater(R.level_of(T), .5)

    def test_marks_and_frame_drawn(self):
        from PySide6.QtWidgets import QApplication
        QApplication.instance() or QApplication([])
        from primordial.app import regard as R
        v = ball(48, (24, 10, 24))
        img, shown = R.volume_image(v, True, .6, -.35, 1., 120, [dict(axis=1, at=23.5)])
        self.assertEqual((img.width(), img.height()), (120, 120))
        flat = R.flat_picture(v, 0, [dict(axis=1, at=23.5, width=4)], shown, side=96)
        self.assertEqual(flat.width(), 96)
        self.assertEqual(R.spans(40, 16, 48), [(40, 48), (0, 8)])


class Keeping(unittest.TestCase):
    def test_moments_in_memory_thin_out(self):
        from primordial.app.regard import Moments
        m = Moments(every=10, cap=8)
        v = ball(16, (8, 8, 8))
        for t in range(0, 400, 10):
            if m.want(t):
                m.add(t, v)
        self.assertLessEqual(len(m.items), 9)
        self.assertGreater(m.every, 10)
        self.assertEqual(m.items[0][0], 0)

    def test_moments_on_disk_and_read_again(self):
        from primordial.app.regard import Moments
        d = Path(tempfile.mkdtemp())
        m = Moments(d, every=50)
        v = ball(16, (8, 8, 8))
        for t in (0, 50, 100):
            m.add(t, v)
        again = Moments.read(d)
        self.assertEqual([t for t, _ in again.items], [0, 50, 100])
        t, w = again.get(2)
        self.assertEqual(t, 100)
        self.assertTrue(np.array_equal(w[..., 3], v[..., 3]))


class Panel(unittest.TestCase):
    def test_feed_open_and_picture(self):
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        from primordial.app.regard import Regard
        d = Path(tempfile.mkdtemp())
        r = Regard()
        r.resize(900, 700)
        r.set_series([('corps', 'bodies', False), ('asym', 'distance', True)])
        r.start('test', d, every=20)
        r.show()
        for t in range(0, 101, 10):
            r.feed(t, A=np.random.default_rng(t).random((3, 24, 24, 24)).astype(np.float32) ** 8,
                   measures=dict(corps=2 if t < 60 else 1, asym=1e-15), events=['2 → 1'] if t == 60 else None)
        t0 = time.time()
        while r.drawn == 0 and time.time() - t0 < 30:
            app.processEvents()
            time.sleep(.05)
        app.processEvents()
        self.assertGreater(r.drawn, 0)
        self.assertIsNone(r.error)
        self.assertEqual(len(r.moments.items), 6)
        self.assertEqual(r.spotted(), '2 → 1')
        (d / 'serie.csv').write_text('pas,corps,asym\n0,2,0\n10,2,0\n20,1,0\n', encoding='utf-8')
        r2 = Regard()
        self.assertEqual(r2.open(d), 6)
        self.assertEqual([t for t, _ in r2.values['corps']], [0, 10, 20])
        self.assertEqual(r2.cursor_t(), 100)
        f = r.save_picture()
        self.assertTrue(f.exists() and f.parent == d / 'images')
        r.stop()
        r2.stop()

    def test_camera_turned_by_hand_stays(self):
        from PySide6.QtWidgets import QApplication
        QApplication.instance() or QApplication([])
        from primordial.app.regard import Camera
        c = Camera()
        c.draw(ball(24, (12, 12, 12)), side=64)
        c.hold()
        self.assertFalse(c.turning)
        y = c.yaw
        c.draw(ball(24, (12, 12, 12)), side=64)
        self.assertEqual(c.yaw, y)
        c.fit()
        self.assertTrue(c.turning)


if __name__ == '__main__':
    unittest.main()
