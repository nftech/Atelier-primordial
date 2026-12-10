"""Situations: shapes, worlds that are not an even cube, events during a run, a series on disk. Nothing made or lost."""
import csv
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from primordial import serie, situations as S, univers3d as U


def base(seed=3):
    s = U.draw(np.random.default_rng(seed))
    s['R'], s['rate'] = 4., 0.
    return s


def recipe(n=20, steps=60, walls='bezier', matter='vagues', food='chaos', window=True, events=()):
    return dict(format='primordial-situation/1', graine=7, monde=0, cote=n, pas=steps,
                murs=dict(forme=walls, graine=11) if walls else None,
                matiere=dict(forme=matter, graine=12) if matter else None,
                champs=dict(nourriture=dict(forme=food, graine=13), chaleur=dict(forme='vagues', graine=14),
                            fenetre=dict(axe=0, cote=1, taille='grand') if window else None) if food else None,
                evenements=list(events))


class Shapes(unittest.TestCase):
    def test_same_seed_same_shape_and_within_bounds(self):
        for form in S.FORMS:
            a = S.soft_field(form, 20, np.random.default_rng(5))
            b = S.soft_field(form, 20, np.random.default_rng(5))
            np.testing.assert_array_equal(a, b)
            self.assertGreaterEqual(a.min(), 0.)
            self.assertLessEqual(a.max(), 1. + 1e-12)
            w = S.wall_mask(form, 20, np.random.default_rng(6))
            self.assertLessEqual(w.mean(), S.MAX_WALLS + 1e-9)
            self.assertTrue(w.any(), form)

    def test_waves_join_across_the_open_walls_and_sheets_have_holes(self):
        w = S.waves(24, np.random.default_rng(1))
        ext = np.concatenate([w, w[:1]], axis=0)                 # one more plane: the first again
        jump = np.abs(np.diff(ext, axis=0)).max()
        self.assertLess(jump, np.abs(np.diff(w, axis=0)).max() + 1e-9)
        full = S.bezier_sheet(24, np.random.default_rng(2), holes=0)
        holed = S.bezier_sheet(24, np.random.default_rng(2), holes=4)
        self.assertLess(holed.sum(), full.sum())
        L = S.lorenz(24, np.random.default_rng(3))
        self.assertGreater((L > .3).mean(), .005)                # a tube, not a point
        self.assertLess((L > .3).mean(), .3)


class Worlds(unittest.TestCase):
    def test_a_situation_is_not_an_even_cube_and_keeps_the_matter(self):
        s = base()
        plain = U.Universe(dict(s, seed=7), n=20)
        u = S.build(recipe(), s)
        self.assertTrue(u.S.any())
        self.assertEqual(float(u.A[:, u.S].sum()), 0.)                  # no matter inside a wall
        self.assertAlmostEqual(float(u.A.sum()), float(plain.A.sum()), places=6)
        self.assertGreater(float(u.Tf.sum()), 0)
        self.assertEqual(float(u.Tf[u.S].sum()), 0.)
        self.assertTrue(((u.G >= 0) & (u.G < len(u.P))).all())
        self.assertNotEqual(int((u.A.sum(0) > 0).sum()), int((plain.A.sum(0) > 0).sum()))
        self.assertIn('murs : bezier', S.describe(u.situation))

    def test_nothing_made_or_lost_with_every_event(self):
        events = [dict(pas=5, quoi='trou', graine=1), dict(pas=10, quoi='barriere', graine=2),
                  dict(pas=15, quoi='vague_nourriture', graine=3, duree=20), dict(pas=25, quoi='lumiere', graine=4),
                  dict(pas=40, quoi='lumiere', graine=5)]
        u = S.build(recipe(events=events), base())
        play = S.Events(u.situation)
        m0 = u.total()
        walls0 = int(u.S.sum())
        for _ in range(55):
            play.before(u)
            u.step()
            self.assertAlmostEqual((u.total() - u.light_in + u.heat_out) / m0, 1., places=11)
        self.assertEqual([e['quoi'] for e in play.done], [e['quoi'] for e in events])
        self.assertIn('lumière éteinte', play.done[3]['fait'])
        self.assertIn('lumière rallumée', play.done[4]['fait'])
        self.assertNotEqual(int(u.S.sum()), walls0)
        self.assertGreater(u.light_in, 0)

    def test_the_food_wave_releases_faster_where_it_passes(self):
        u = S.build(recipe(walls=None, matter=None, window=False), base())
        v = S.build(recipe(walls=None, matter=None, window=False), base())
        play = S.Events(dict(evenements=[dict(pas=0, quoi='vague_nourriture', graine=3, duree=40)]))
        for _ in range(10):
            play.before(u)
        self.assertLess(float(u.Tf.sum()), float(v.Tf.sum()))
        self.assertAlmostEqual(float(u.Tf.sum() + u.F.sum()), float(v.Tf.sum() + v.F.sum()), places=9)

    def test_overlapping_food_waves_end_one_after_another(self):
        # 1.19.0: the owner's series (graine 315360, situation 3) stopped with « The truth value of an array... is
        # ambiguous » when a second food wave ended while a first was still crossing.
        u = S.build(recipe(walls=None, matter=None, window=False), base())
        play = S.Events(dict(evenements=[dict(pas=0, quoi='vague_nourriture', graine=3, duree=12),
                                         dict(pas=2, quoi='vague_nourriture', graine=4, duree=4)]))
        for _ in range(16):
            play.before(u)
            u.tick += 1
        self.assertEqual(play.waves, [])
        self.assertEqual(len(play.done), 2)

    def test_draw_gives_what_was_asked(self):
        rng = np.random.default_rng(9)
        r = S.draw(rng, 24, 1000, 9, uses=('murs',), forms=('chaos',), events=True)
        self.assertEqual(r['murs']['forme'], 'chaos')
        self.assertIsNone(r['matiere'])
        self.assertIsNone(r['champs'])
        self.assertTrue(all(e['quoi'] in ('trou', 'barriere') for e in r['evenements']))
        self.assertTrue(all(200 <= e['pas'] <= 800 for e in r['evenements']))
        self.assertEqual(S.draw(np.random.default_rng(9), 24, 1000, 9), S.draw(np.random.default_rng(9), 24, 1000, 9))


class Series(unittest.TestCase):
    def test_a_series_on_disk_never_over_and_rebuildable(self):
        presets = [('A', base(3)), ('B', base(4))]
        with tempfile.TemporaryDirectory() as d:
            seen = []
            folder = serie.run(d, 2, 40, 16, 5, presets, look_every=10, progress=lambda k, c, line, f: seen.append((k, line is None)))
            with open(folder / 'serie.csv', encoding='utf-8') as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 2)
            self.assertTrue(all(float(r['ecart_conservation']) < 1e-10 for r in rows))
            worlds = sorted(p for p in folder.iterdir() if p.is_dir())
            self.assertEqual(len(worlds), 2)
            for w in worlds:
                for name in ('recette.json', 'debut.png', 'fin.png', 'reglages.json'):
                    self.assertTrue((w / name).exists(), (w, name))
            r = json.loads((worlds[0] / 'recette.json').read_text(encoding='utf-8'))
            again = S.build(r, dict(presets)[r['nom_du_monde']])
            self.assertEqual(again.n, 16)
            meta = json.loads((folder / 'serie.json').read_text(encoding='utf-8'))
            self.assertEqual(meta['faits'], 2)
            second = serie.run(d, 1, 20, 16, 5, presets, look_every=10)
            self.assertNotEqual(second, folder)                          # a new folder: nothing written over
            self.assertEqual(seen[0], (0, True))
            stopped = serie.run(d, 3, 20, 16, 6, presets, look_every=10, stop=lambda: True)
            self.assertEqual(json.loads((stopped / 'serie.json').read_text(encoding='utf-8'))['faits'], 0)

    def test_the_window_previews_without_writing(self):
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        from primordial.app.situations import Situations
        with tempfile.TemporaryDirectory() as d:
            w = Situations(base=Path(d) / 'series')
            w.side.setValue(16)
            u = w.preview()
            self.assertIsNotNone(w.picture.pixmap())
            self.assertGreater(u.A.sum(), 0)
            self.assertFalse((Path(d) / 'series').exists())               # nothing written before « Lancer la série »
            w.close()


if __name__ == '__main__':
    unittest.main()
