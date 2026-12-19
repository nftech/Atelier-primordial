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


if __name__ == '__main__':
    unittest.main()
