"""The 3D viewer of the 1.25 window (apercu.py): it replays a glider, shows a world computed elsewhere, and the Gliders
tab plays what is clicked; the running strip gives every chip an eye."""
import time
import unittest

import numpy as np
from PySide6.QtWidgets import QApplication

from primordial import films as F
from primordial.app import apercu

app = QApplication.instance() or QApplication([])


def pump(cond, limit=90):
    end = time.time() + limit
    while time.time() < end and not cond():
        app.processEvents()
        time.sleep(.05)


class Viewer(unittest.TestCase):
    def test_rgba_of_matter(self):
        A = np.zeros((3, 8, 8, 8))
        A[1, 3:5, 3:5, 3:5] = 1.
        v = apercu.rgba_of(A)
        self.assertEqual(v.shape, (8, 8, 8, 4))
        self.assertEqual(int(v[0, 0, 0, 3]), 0)
        self.assertGreater(int(v[4, 4, 4, 1]), 200)
        self.assertEqual(int(v[4, 4, 4, 0]), 0)

    def test_plays_a_glider_then_watches(self):
        p = apercu.Preview()
        p.resize(300, 300)
        p.show()                                            # a hidden view draws nothing (1.25.5)
        p.play(F.source_code('Y015'))
        pump(lambda: p.worker.image is not None and p.worker.t >= 3)
        self.assertIsNotNone(p.worker.image)
        p.show_newest()
        self.assertIn('Thalia', p.caption.text())
        self.assertEqual(len(p.running()), 1)
        A = np.random.default_rng(1).random((3, 16, 16, 16))
        p.watch(lambda: (A, 7, 'watched'), 'title')
        pump(lambda: p.worker.image is not None, 30)
        p.show_newest()
        self.assertEqual(p.caption.text(), 'watched')
        p.stop()
        self.assertIsNone(p.worker)

    def test_lead_shows_its_name(self):
        from pathlib import Path
        src = F.source_lead(Path(__file__).resolve().parent.parent / 'pistes' / 'P020')
        self.assertIn('Heloara', src['nom'])


if __name__ == '__main__':
    unittest.main()


class NoThreadDestroyedWhileRunning(unittest.TestCase):
    def test_a_running_thread_dropped_by_its_tool_is_kept_until_it_ends(self):
        """1.25.11: a tool that lets go of a thread still finishing its step no longer ends the program."""
        import gc
        import time
        from PySide6.QtCore import QThread
        from primordial.app import fils

        class Slow(QThread):
            def run(self):
                time.sleep(.6)
        t = Slow()
        t.start()
        del t
        gc.collect()                                                    # before 1.25.11: « Destroyed while running », abort
        self.assertTrue(any(isinstance(x, Slow) for x in fils.alive()))
        end = time.time() + 5
        while time.time() < end and any(isinstance(x, Slow) for x in fils.alive()):
            time.sleep(.05)
        self.assertFalse(any(isinstance(x, Slow) for x in fils.alive()))
