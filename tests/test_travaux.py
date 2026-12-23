"""Background jobs (travaux.py): a run's folder exported as one zip, a dish's pictures made into a video."""
import shutil
import tempfile
import time
import unittest
import zipfile
from pathlib import Path

import numpy as np
from PySide6.QtWidgets import QApplication

from primordial.app import travaux

app = QApplication.instance() or QApplication([])


def finish(job, limit=60):
    job.start()
    end = time.time() + limit
    while job.isRunning() and time.time() < end:
        app.processEvents()
        time.sleep(.02)


class Jobs(unittest.TestCase):
    def test_export_zips_the_folder(self):
        with tempfile.TemporaryDirectory() as d:
            run = Path(d) / 'boite_1'
            (run / 'images').mkdir(parents=True)
            (run / 'resume.txt').write_text('ok', encoding='utf-8')
            (run / 'images' / 'pas_0000001.png').write_bytes(b'png')
            j = travaux.Export(run, Path(d) / 'exports', 'P020 · Heloara')
            finish(j)
            self.assertIsNone(j.error)
            self.assertEqual(j.progress(), 1.)
            with zipfile.ZipFile(j.result) as z:
                self.assertEqual(sorted(z.namelist()), ['boite_1/images/pas_0000001.png', 'boite_1/resume.txt'])
            self.assertEqual(j.result.name, 'P020_Heloara_001.zip')

    def test_dish_video_from_its_pictures(self):
        from primordial.especes import png_bytes
        with tempfile.TemporaryDirectory() as d:
            images = Path(d) / 'boite' / 'images'
            images.mkdir(parents=True)
            rng = np.random.default_rng(1)
            for t in range(12):
                (images / f'pas_{t * 5:07d}.png').write_bytes(png_bytes(rng.integers(0, 255, (60, 80, 3), dtype=np.uint8)))
            j = travaux.DishVideo(images, Path(d) / 'films', 'P020')
            finish(j)
            self.assertIsNone(j.error)
            self.assertEqual(j.done, 12)
            self.assertTrue(Path(j.result).exists())

    def test_dish_video_without_pictures_says_so(self):
        with tempfile.TemporaryDirectory() as d:
            j = travaux.DishVideo(Path(d) / 'images', Path(d) / 'films', 'vide')
            finish(j)
            self.assertIsNotNone(j.error)

    def test_dish_video_has_the_chosen_size_and_name(self):
        from primordial.especes import png_bytes
        with tempfile.TemporaryDirectory() as d:
            images = Path(d) / 'boite' / 'images'
            images.mkdir(parents=True)
            for t in range(6):
                (images / f'pas_{t * 5:07d}.png').write_bytes(png_bytes(np.full((40, 40, 3), 90 + t * 20, np.uint8)))
            j = travaux.DishVideo(images, Path(d) / 'films', 'Xanous cyanoides', size='hd', by='nftech')
            finish(j)
            self.assertIsNone(j.error)
            self.assertIn('Xanous_cyanoides', Path(j.result).name)

    def test_frame_carries_title_and_name(self):
        f = travaux.frame(np.zeros((30, 30, 3), np.uint8), 640, 360, 'Titre', 'nftech', 'pas 5')
        self.assertEqual(f.shape, (360, 640, 3))
        self.assertGreater(int(f[:30].max()), 150)                       # the title is drawn at the top

    def test_tour_of_a_running_dish(self):
        from primordial import films as F
        from primordial.app.paillasse import Paillasse
        with tempfile.TemporaryDirectory() as d:
            bench = Paillasse(Path(d) / 'boites', Path(d) / 'banque', worlds=Path(d) / 'mondes')
            panel = bench.add_glider('Y015', 48)
            j = travaux.DishTour(panel, Path(d) / 'films', 'Thalia', size='discord', colour='energie', seconds=1, by='nftech')
            finish(j, 120)
            self.assertIsNone(j.error)
            self.assertEqual(j.done, 30)
            self.assertTrue(Path(j.result).exists())
            bench.remove(panel)
            bench.close()

    def test_a_running_dish_is_recorded_as_a_run(self):
        from primordial import runs
        from primordial.app.paillasse import Paillasse
        with tempfile.TemporaryDirectory() as d:
            bench = Paillasse(Path(d) / 'boites', Path(d) / 'banque', worlds=Path(d) / 'mondes')
            panel = bench.add_glider('Y015', 48)
            j = travaux.Recording(panel.runner, Path(d) / 'runs', 'Thalia', dish=True, by='nftech')
            j.MOST = 5
            finish(j, 180)
            self.assertIsNone(j.error)
            r = runs.Run(j.result)
            self.assertEqual((j.result.suffix, len(r), r.n), ('.atelier', 5, 48))
            gaps = np.diff(r.steps)
            self.assertTrue((gaps >= 5).all() and (gaps <= 8).all(), r.steps)
            self.assertEqual((r.fiche['nom'], r.fiche['par'], r.fiche['genre'], r.fiche['action']), ('Thalia', 'nftech', 'glider', 'seul'))
            self.assertIsNotNone(r.travel(4))                                # open space: how far the body really went
            self.assertGreater(int(r.volume(4)[..., 3].sum()), 0)
            bench.remove(panel)
            bench.close()

    def world(self, folder, name='essai'):
        """A live world of 24 cells a side being recorded, once three pictures are kept."""
        from primordial import univers3d as U
        from primordial.app.vivant import Stepper
        self.settings = U.draw(np.random.default_rng(279))
        st = Stepper(self.settings, 24, name)
        st.paused = True
        st.start()
        j = travaux.Recording(st, folder, name)
        j.start()
        self.until(lambda: j.done >= 1)                                      # the first picture: step 0
        st.paused = False
        self.until(lambda: j.done >= 3)
        return st, j

    def until(self, what, limit=60):
        end = time.time() + limit
        while not what() and time.time() < end:
            app.processEvents()
            time.sleep(.01)
        self.assertTrue(what())

    def test_recording_a_world_changes_nothing_in_it(self):
        from primordial import runs
        from primordial.app.vivant import PL
        with tempfile.TemporaryDirectory() as d:
            st, j = self.world(d)
            j.finish = True
            self.until(lambda: not j.isRunning())
            st.paused = True
            job = st.ask(lambda u: dict(t=u.tick, A=u.A.copy(), G=u.G.copy()))
            self.until(lambda: job.done)
            st.stop = True
            st.wait()
            self.assertIsNone(j.error)
            u = PL.make(self.settings, n=24)                                 # the same world, by the engine alone
            for _ in range(job.result['t']):
                u.step()
            np.testing.assert_array_equal(u.A, job.result['A'])
            np.testing.assert_array_equal(u.G, job.result['G'])
            r = runs.Run(j.result)
            self.assertEqual((r.fiche['genre'], r.h['origine']['cote'], r.steps[0], r.n), ('world', 24, 0, 24))
            self.assertGreaterEqual(len(r), 3)

    def test_a_world_that_stops_leaves_its_recording(self):
        from primordial import runs
        with tempfile.TemporaryDirectory() as d:
            st, j = self.world(d)
            st.stop = True                                                   # closed while it is recorded
            st.wait()
            self.until(lambda: not j.isRunning())
            self.assertIsNone(j.error)
            self.assertGreaterEqual(len(runs.Run(j.result)), 3)

    def test_cancel_keeps_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            st, j = self.world(d)
            j.stop = True
            self.until(lambda: not j.isRunning())
            st.stop = True
            st.wait()
            self.assertIsNone(j.result)
            self.assertEqual(list(Path(d).iterdir()), [])


if __name__ == '__main__':
    unittest.main()
