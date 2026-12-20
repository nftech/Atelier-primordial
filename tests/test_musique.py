"""Music: the rules give sound that follows the world's numbers, and a run keeps its wav and its steps."""
import importlib.util
import os
import sys
import tempfile
import unittest
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
sys.path.insert(0, str(KIT))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import numpy as np                                                  # noqa: E402

spec = importlib.util.spec_from_file_location('musique', KIT / 'devkit' / 'kits' / 'musique' / 'musique.py')
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)


class Batch:
    stop, t, ms = False, 0, 0

    def wait(self):
        return self.stop

    def show(self, *a, **k):
        pass


class Music(unittest.TestCase):
    def test_a_still_shape_is_silent_and_a_changing_one_is_heard(self):
        s = M.Synth()
        quiet = s.grain([0, 0, 0], matter=False)
        self.assertEqual(quiet.shape, (s.n, 2))
        self.assertEqual(int(np.abs(quiet).max()), 0)
        loud = M.Synth().grain([M.FULL, 0, 0])
        soft = M.Synth().grain([M.FULL / 16, 0, 0])
        self.assertGreater(np.abs(loud).mean(), 2 * np.abs(soft).mean())
        left = M.Synth()
        left.grain([M.FULL] * 3, pan=-1)
        g = left.grain([M.FULL] * 3, pan=-1)
        self.assertGreater(np.abs(g[:, 0]).mean(), 20 * np.abs(g[:, 1]).mean())
        a = np.zeros((3, 8, 8, 8))
        a[0, 2:5, 2:5, 2:5] = 1
        moved = np.roll(a, 2, axis=3)
        self.assertLess(max(M.levels(M.K.spectrum(a), M.K.spectrum(moved))), 1e-6)     # gliding without changing: silence
        b = a.copy()
        b[0, 5, 3, 3] = 1
        self.assertGreater(M.levels(M.K.spectrum(a), M.K.spectrum(b))[0], 1.)

    def test_a_run_keeps_its_sound_and_its_steps(self):
        d = Path(tempfile.mkdtemp(prefix='musique_'))
        import collections
        q = collections.deque()
        b = Batch()
        label, fn = M.jobs(dict(code='Y015', steps=12))[0]
        r = fn(b, d)
        self.assertEqual(r['pas'], 12)
        with wave.open(str(d / 'musique.wav')) as w:
            self.assertEqual((w.getnchannels(), w.getframerate()), (2, M.RATE))
            self.assertEqual(w.getnframes(), 12 * M.Synth().n)
        self.assertEqual(len((d / 'pas.csv').read_text().splitlines()), 13)
        self.assertEqual(len(q), 0)

    def test_the_tab_runs_with_or_without_a_loudspeaker(self):
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        tmp = Path(tempfile.mkdtemp(prefix='musique_tab_'))

        class Main:
            _live = _bench = None

            def data_folder(self):
                return tmp

            def with_workers(self, t):
                pass
        p = M.make(Main())
        p.steps.setValue(50)
        p.source.setCurrentIndex(1)                                   # a world that runs: none here
        p.toggle()
        self.assertIsNone(p.run_)
        p.source.setCurrentIndex(0)
        p.toggle()
        import time
        end = time.time() + 120
        while time.time() < end and (p.run_.isRunning() or not p.run_.finished):
            app.processEvents()
            time.sleep(.02)
        p.tick()
        self.assertTrue(p.run_.finished, p.run_.error)
        self.assertTrue((p.run_.where / 'musique.wav').exists())
        self.assertIn('musique.wav', p.say.text())
        self.assertEqual(p.play_last and p.last, p.run_.where / 'musique.wav')
        p.stop_all()


if __name__ == '__main__':
    unittest.main()
