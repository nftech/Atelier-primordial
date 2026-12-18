"""Films of gliders (films.py): the layout of the views, the plan of a film, a 3D picture, the day's best read from
the registry, and a tiny film written by ffmpeg (when there) and by Qt's recorder."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PySide6.QtWidgets import QApplication

from primordial import films as F

app = QApplication.instance() or QApplication([])


class Layout(unittest.TestCase):
    def test_boxes_fit_and_do_not_overlap(self):
        for big in (True, False):
            for k in range(1, 7):
                boxes = F.layout(k, 1280, 620, big)
                self.assertEqual(len(boxes), k)
                for x, y, s in boxes:
                    self.assertGreaterEqual(x, -1e-6)
                    self.assertGreaterEqual(y, -1e-6)
                    self.assertLessEqual(x + s, 1280 + 1e-6)
                    self.assertLessEqual(y + s, 620 + 1e-6)
                for i, a in enumerate(boxes):
                    for b in boxes[i + 1:]:
                        apart = a[0] + a[2] <= b[0] + 1e-6 or b[0] + b[2] <= a[0] + 1e-6 or a[1] + a[2] <= b[1] + 1e-6 or b[1] + b[2] <= a[1] + 1e-6
                        self.assertTrue(apart, (k, big, a, b))
                if big and k >= 3:
                    self.assertGreater(boxes[0][2], boxes[1][2])

    def test_plan(self):
        every, per, secs = F.plan([None, None], 3000, 15)
        self.assertEqual(every, 7)
        self.assertEqual(per, 3000 // 7 + 1)
        self.assertAlmostEqual(secs, 2 * (per + int(F.CARD_S * F.FPS)) / F.FPS)


class Pictures(unittest.TestCase):
    def test_volume_picture_shows_matter_on_the_background(self):
        v = np.zeros((16, 16, 16, 4), np.uint8)
        v[6:10, 6:10, 6:10] = (255, 0, 0, 255)
        img = F.volume_picture(v, 64, zoom=1.)
        self.assertEqual(img.shape, (64, 64, 3))
        self.assertEqual(tuple(img[0, 0]), F.BG)
        self.assertGreater(int(img[32, 32, 0]), 150)
        self.assertLess(int(img[32, 32, 1]), 60)

    def test_best_of_day_furthest_first(self):
        rows = [dict(jour='2026-12-18', nom=n, entree=dict(jour=dict(date='2026-12-18', numero=k)), verification=dict(voyage=v, distance=d))
                for n, k, v, d in (('a', 1, True, 20.), ('b', 2, True, 60.), ('c', 3, False, 90.))]
        rows.append(dict(jour='2026-12-17', nom='d', entree={}, verification=dict(voyage=True, distance=99.)))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'registre.json'
            p.write_text(json.dumps(dict(lignes=rows)), encoding='utf-8')
            best = F.best_of_day('2026-12-18', 5, p)
        self.assertEqual([b['nom'] for b in best], ['b', 'a'])
        self.assertEqual(best[0]['code'], 'J2026-12-18-2')


class Tiny(unittest.TestCase):
    def film(self, prefer_qt):
        with tempfile.TemporaryDirectory() as d:
            r = F.make([F.source_code('Y015')], d, 'discord', views=['canaux', 'chemin'], steps=12, seconds_each=.2,
                       prefer_qt=prefer_qt, size=(320, 180))
            p = Path(r['path'])
            self.assertTrue(p.exists(), r)
            self.assertEqual(r['pictures'], 12 // F.plan([None], 12, .2)[0] + 1 + int(F.CARD_S * F.FPS))
            return r, (p.stat().st_size if p.is_file() else None)

    @unittest.skipUnless(shutil.which('ffmpeg'), 'no ffmpeg on this computer')
    def test_ffmpeg(self):
        r, size = self.film(False)
        self.assertEqual(r['how'], 'ffmpeg')
        self.assertGreater(size, 1000)

    def test_qt_recorder_or_pictures(self):
        r, size = self.film(True)
        self.assertEqual(r['how'], 'qt')
        self.assertTrue(size is None or size > 1000)                # an MP4, or the pictures kept when no recorder


if __name__ == '__main__':
    unittest.main()
