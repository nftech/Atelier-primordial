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


class Faster(unittest.TestCase):
    """1.25.5: the views draw with regard.picture, the same picture as films.volume_picture, faster."""

    def test_same_picture_as_the_films(self):
        from primordial import films as F
        from primordial.app import regard as R
        for v in (ball(48, (20, 30, 24)), ball(40, (0, 0, 39))):              # one inside, one across the wrapped edges
            v = v.copy()
            v[..., 1] = 120
            for yaw, pitch, zoom in ((.6, -.35, 1.), (2.2, .9, 1.6), (0., 0., 1.)):
                a = F.volume_picture(v, 96, yaw=yaw, pitch=pitch, zoom=zoom)
                b = R.picture(v, 96, yaw=yaw, pitch=pitch, zoom=zoom)
                self.assertLessEqual(int(np.abs(a.astype(int) - b.astype(int)).max()), 1)
        empty = R.picture(np.zeros((16, 16, 16, 4), np.uint8), 32)
        self.assertEqual(tuple(empty[5, 5]), R.F.BG)

    def test_big_cubes_are_shrunk_without_losing_matter(self):
        from primordial.app import regard as R
        A = np.zeros((2, 300, 300, 300), np.float32)
        A[0, 150, 150, 150] = 1.                                           # one cell: it must stay
        B = R.shrink_matter(A)
        self.assertLessEqual(B.shape[1], R.MOST)
        self.assertEqual(float(B.sum()), 1.)
        v = np.zeros((260, 260, 260, 4), np.uint8)
        v[10, 10, 10] = (200, 100, 50, 255)
        w = R.shrink_rgba(v)
        self.assertLessEqual(w.shape[0], R.MOST)
        self.assertEqual(int(w[..., 3].max()), 255)
        self.assertEqual(tuple(int(x) for x in w[10 // 3, 10 // 3, 10 // 3, :3]), (200, 100, 50))   # blocks of 3
        small = v[:64, :64, :64]
        self.assertIs(R.shrink_rgba(small), small)                         # a small cube is drawn as it is


class Window(unittest.TestCase):
    """1.25.5: one 3D window for anything that runs, fed by a job (a dish, the live world) or by matter (robustness,
    clouds); it draws, says the step, and stops its thread when closed."""

    def run_window(self, grab):
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        from primordial.app.regard import Window3D
        w = Window3D(None, 'test', grab)
        w.bring()
        t0 = time.time()
        while w.look.drawn == 0 and time.time() - t0 < 30:
            app.processEvents()
            time.sleep(.05)
        app.processEvents()
        return w

    def test_fed_by_a_job(self):
        from primordial import chambres
        from primordial.app.regard import ask_picture

        class World:
            tick = 7
            A = np.zeros((1, 24, 24, 24), np.float32)
            A[0, 10:14, 10:14, 10:14] = 1.

            def rgba(self, level, gamma, show):
                return ball(24, (12, 12, 12))

        def ask(fn, label=''):
            j = chambres.Job(fn, label)
            j.run(World())                                    # served at once, as between two steps
            return j
        w = self.run_window(lambda: ask_picture(ask, 'canaux'))
        try:
            self.assertGreater(w.look.drawn, 0)
            self.assertIsNone(w.look.error)
            self.assertIn('7', w.said.text())
            self.assertEqual(w.look.pictures['t'], 7)
            self.assertIn(2, w.look.pictures)                  # the three flat views come with the 3D one
        finally:
            w.end()
        self.assertFalse(w.look.drawer.isRunning())

    def test_fed_by_matter_and_a_failure_is_said(self):
        A = np.zeros((2, 40, 40, 40), np.float32)
        A[:, 18:22, 18:22, 18:22] = 1.
        w = self.run_window(lambda: (12, A))
        try:
            self.assertGreater(w.look.drawn, 0)
        finally:
            w.end()

        def broken():
            raise RuntimeError('no world')
        w = self.run_window(broken)
        try:
            self.assertIn('no world', w.said.text())
        finally:
            w.end()


if __name__ == '__main__':
    unittest.main()


class PlayPauseSpeed(unittest.TestCase):
    """1.25.12: from its view, a run can be paused and resumed, slowed down, and its kept moments replayed."""

    def test_pause_resume_speed_and_replay(self):
        import time as _time
        import numpy as _np
        from PySide6.QtCore import QThread
        from PySide6.QtWidgets import QApplication
        from primordial.app.regard import Regard
        app = QApplication.instance() or QApplication([])

        def spin(sec, until=lambda: False):
            end = _time.time() + sec
            while _time.time() < end and not until():
                app.processEvents()
                _time.sleep(.02)

        vol = _np.zeros((16, 16, 16, 4), _np.uint8)
        vol[6:10, 6:10, 6:10] = 200

        class Run(QThread):
            def __init__(self, look, flag):
                super().__init__()
                self.look, self.stop, self.t = look, False, 0
                if flag:
                    self.paused = False

            def run(self):
                while not self.stop and self.t < 100000:
                    self.t += 1
                    self.look.feed(self.t, rgba=vol, measures=dict(x=self.t))
                    self.msleep(2)
        for flag in (True, False):                          # a run with its own pause flag, and one without
            look = Regard(every=1)
            look.start('t')
            r = Run(look, flag)
            r.start()
            spin(3, lambda: look.running_now() and r.t > 5)
            spin(.3)                                        # the buttons follow at the next refresh
            self.assertTrue(look.play.isEnabled())
            look.toggle_run()
            spin(.3)
            a = r.t
            spin(.5)
            self.assertLessEqual(r.t - a, 1, flag)          # paused
            self.assertTrue(look.is_paused())
            self.assertIn('▶', look.play.text())
            look.toggle_run()
            spin(.5)
            self.assertGreater(r.t - a, 3, flag)            # going again
            look.speed.setCurrentIndex(look.speed.findData(250))
            spin(.2)
            b = r.t
            spin(1.)
            self.assertLessEqual(r.t - b, 6, flag)          # slowed: about 4 pictures a second
            look.toggle_run()                               # paused, then the tool closes: the run still ends
            r.stop = True
            self.assertTrue(r.wait(3000), flag)
            look.stop()
        look = Regard(every=1)                              # the moments, replayed
        look.start('m')
        for t in range(1, 6):
            look.moments.add(t, vol)
        spin(.3)
        look.speed.setCurrentIndex(0)
        self.assertTrue(look.replay.isEnabled())
        look.replay.setChecked(True)
        self.assertEqual(look.cursor, 0)
        spin(3, lambda: not look.replay.isChecked())
        self.assertFalse(look.replay.isChecked())            # it stops at the last moment
        self.assertEqual(look.cursor, 4)
        look.go_live()
        self.assertIsNone(look.cursor)
        look.stop()
