"""The window, driven as a person would: needs PySide6 and a screen (a virtual
one is enough: xvfb-run -a python -m unittest tests.test_window)."""
import json
import os
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np

try:
    if not os.environ.get('DISPLAY') and os.name != 'nt':
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        os.environ['PRIMORDIAL_CPU'] = '1'
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QSurfaceFormat
    from PySide6.QtWidgets import QApplication
    fmt = QSurfaceFormat()
    fmt.setVersion(3, 3)
    fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
    QSurfaceFormat.setDefaultFormat(fmt)
    APP = QApplication.instance() or QApplication([])
    from primordial.app.window import Window
except Exception as e:                                    # pragma: no cover
    APP, WHY = None, str(e)

from primordial import compare, storage
from primordial.world import new_world, seed


def pump(t=.2):
    end = time.time() + t
    while time.time() < end:
        APP.processEvents()
        time.sleep(.005)


@unittest.skipIf(APP is None, 'PySide6 ou écran indisponible')
class TheWindow(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.w = Window()
        self.w.show()
        pump(.4)

    def tearDown(self):
        self.w.saved = True
        self.w.close()
        pump(.1)
        self.dir.cleanup()

    def wait(self):
        while self.w.running():
            pump(.05)
        pump(.2)

    def cell(self, view, xyz):
        hit = np.argwhere((view.plane['xyz'] == np.array(xyz)).all(axis=-1))
        return int(hit[0][0]), int(hit[0][1])

    def test_first_useful_version(self):
        """Two territories, the same seed, two runs, an oblique cut, a point and its
        provenance, both trajectories exported and one measure compared. No model."""
        w, out = self.w, Path(self.dir.name)
        files = []
        for terrain in ('fault', 'open'):
            self.assertTrue(w.start(new_world(24, 'flow', terrain), ask=False))
            w.cursor = (6, 12, 14)
            w.inject()
            self.assertEqual(w.run.events[-1]['type'], 'intervention')
            w.steps.setValue(30)
            w.keep.setValue(10)
            self.assertTrue(w.launch())
            self.wait()
            self.assertEqual(w.run.current.tick, 30)
            self.assertIsNone(w.run.error)
            w.sliders[0].setValue(20)
            w.sliders[1].setValue(70)
            pts = w.observe()
            self.assertTrue(pts)
            w.point_list.setCurrentRow(0)
            pump(.1)
            text = w.point_text.toPlainText()
            self.assertIn(pts[0].id, text)
            self.assertIn('pointeur résolvable', text)
            self.assertEqual(text.count('inconnu'), 4)
            path = out / f'{terrain}.zip'
            self.assertTrue(w.save_project(path))
            self.assertFalse(w.save_project(path))            # never overwritten
            w.export_trajectory(out / f'{terrain}.csv')
            w.export_cut(out / f'{terrain}_coupe.csv')
            files.append(path)
        a, b = (compare.trajectory(storage.load(p)[0]) for p in files)
        rows = compare.side_by_side(a, b, 'masse')
        self.assertEqual([r[0] for r in rows], [0, 0, 10, 20, 30])    # before the seed, after it, then the run
        self.assertEqual(rows[0][1], 0)
        self.assertAlmostEqual(rows[-1][1], rows[1][1], places=8)   # mass kept after the seed
        self.assertTrue((out / 'open.csv').read_text(encoding='utf-8').startswith('# champ=a seuil=0.2'))
        self.assertTrue(w.open_project(files[0]))
        self.assertEqual(w.run.current.tick, 30)
        self.assertEqual(len(w.run.history), 5)

    def test_paint_undo_and_read_only_rules(self):
        w = self.w
        s0 = w.run.current
        w.tools.button(1).setChecked(True)
        w.layer.setCurrentIndex(0)
        view = w.cuts['xy']
        row, col = self.cell(view, w.cursor)
        w._press(view, row, col, False)
        w._drag(view, row, col + 2)
        w._release()
        s1 = w.run.current
        self.assertGreater(s1.mass(), s0.mass())
        self.assertNotEqual(s1.run_id, s0.run_id)
        self.assertEqual(s1.parent, s0.digest)
        self.assertIn(s0, w.run.history)
        self.assertFalse(w.saved)
        w.do_undo()
        np.testing.assert_array_equal(w.run.current.fields['a'], s0.fields['a'])
        w.do_redo()
        np.testing.assert_array_equal(w.run.current.fields['a'], s1.fields['a'])
        w.layer.setCurrentIndex(5)                      # full rock removes matter there
        w.value.setValue(1.)
        w._press(view, row, col, False)
        w._release()
        x, y, z = w.cursor
        self.assertEqual(w.run.current.fields['a'][z, y, x], 0)
        self.assertEqual(w.run.current.fields['solid'][z, y, x], 1)
        w.run.current.validate()
        w.steps.setValue(200)
        self.assertTrue(w.launch())
        before = w.run.current
        w._press(view, row, col, False)                 # no edit while it computes
        w._release()
        w.stop(wait=True)
        self.wait()
        self.assertLess(w.run.current.tick, 200 + 1)
        self.assertGreater(len(w.run.history), 1)
        w._look(0)                                      # a checkpoint is read-only
        self.assertEqual(w.shown().tick, 0)
        now = w.run.current
        w._press(view, row, col, False)
        w._release()
        self.assertIs(w.run.current, now)
        w.resume()
        self.assertEqual(w.run.current.tick, 0)
        self.assertNotEqual(w.run.current.run_id, before.run_id)

    def test_plan_is_refused_before_anything_runs(self):
        w = self.w
        w.steps.setValue(100000)
        pump(.1)
        self.assertFalse(w.go.isEnabled())
        self.assertIn('plafond', w.plan_text.toPlainText())
        self.assertFalse(w.launch())
        self.assertEqual(w.run.current.tick, 0)
        w.size.setValue(128)
        w.mode.setCurrentIndex(2)
        import primordial.budget as b
        real = b.memory_ceiling
        b.memory_ceiling = lambda: (64 * 1024 ** 2, True)
        try:
            self.assertFalse(w.create())
        finally:
            b.memory_ceiling = real
        self.assertEqual(w.run.current.shape, (24, 24, 24))

    def test_bays_world_with_structures_and_population(self):
        w = self.w
        w.size.setValue(32)
        w.mode.setCurrentIndex(0)
        w.terrain.setCurrentIndex(4)
        w.contact.setCurrentIndex(3)
        self.assertTrue(w.create())
        s = w.run.current
        self.assertEqual((s.mode, s.terrain, s.params['contact']), ('bays', 'structures', 3.))
        w.n_gliders.setValue(5)
        w.n_soups.setValue(1)
        w.populate()
        self.assertGreaterEqual(w.run.current.mass(), 50)
        self.assertEqual(w.run.events[-1]['tool'], 'peuplement')
        w.do_undo()
        self.assertEqual(w.run.current.mass(), 0)
        w.do_redo()
        w.steps.setValue(10)
        self.assertTrue(w.launch())
        self.wait()
        self.assertEqual(w.run.current.tick, 10)
        self.assertIn('terrain', w.head.text())

    def test_next_step_view_and_erosion_choice(self):
        w = self.w
        w.size.setValue(24)
        w.mode.setCurrentIndex(0)
        w.terrain.setCurrentIndex(3)
        w.erode.setCurrentIndex(2)
        w.wrap.setChecked(True)
        self.assertTrue(w.create())
        self.assertEqual((w.run.current.params['erode'], w.run.current.params['wrap']), (2., 1.))
        w.inject()
        w.fate.setChecked(True)
        pump(.1)
        text = w.inspector.toPlainText()
        self.assertIn('Voisins vivants', text)
        self.assertIn('naît de 6 à 6, reste de 5 à 7', text)
        self.assertIn('Au pas suivant', text)

    def test_chan_player(self):
        b = self.w.open_baseline()
        pump(.2)
        self.assertEqual(b.names.count(), 548)
        b.search.setText('O2u')
        self.assertEqual(b.world.c.name, 'Orbium unicaudatus')
        start = b.world.mass()
        b.advance(40)
        self.assertEqual(b.world.gen, 40)
        self.assertEqual(len(b.curve.values), 41)
        self.assertNotEqual(b.world.mass(), start)
        self.assertGreater(float(np.linalg.norm(b.path)), 10)
        self.assertIn('Lenia ne conserve pas la masse', b.info.toPlainText())
        b.search.setText('')
        b.dim.setCurrentIndex(1)
        self.assertEqual(b.names.count(), 36)
        b.search.setText('4MePv')
        self.assertEqual(b.world.shape, (64, 64, 64))
        b.search.setText('4Gu2s')
        b.advance(3)
        pump(.2)
        self.assertGreater(b.world.mass(), 0)
        b.toggle()
        pump(.3)
        b.toggle()
        self.assertGreater(b.world.gen, 3)
        b.close()

    def test_tour_saves_a_picture_of_each_and_a_catalogue(self):
        b = self.w.open_baseline()
        pump(.2)
        b.search.setText('Orbium')
        want = b.names.count()
        self.assertGreater(want, 5)
        b.tour_steps.setValue(20)
        out = b.start_tour(self.dir.name, b.items[:4])
        while b.tour:
            pump(.05)
        files = sorted(p.name for p in out.iterdir())
        self.assertEqual(len([f for f in files if f.endswith('.png')]), 4)
        self.assertIn('catalogue.csv', files)
        page = (out / 'catalogue.html').read_text(encoding='utf-8')
        self.assertEqual(page.count('<figure'), 4)
        self.assertIn('Orbium unicaudatus', page)
        self.assertNotIn('<script', page)
        rows = (out / 'catalogue.csv').read_text(encoding='utf-8-sig').splitlines()
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[1].split(';')[11], '20')
        b.search.setText('')
        b.dim.setCurrentIndex(1)                              # 3D: stopped by hand after the first one
        b.tour_steps.setValue(10)
        out3 = b.start_tour(self.dir.name, [c for c in b.items if c.code in ('4Gu2s', '1Sp1l')])
        while b.tour and not b.tour['rows']:
            pump(.05)
        b.tour_clicked()
        while b.tour:
            pump(.05)
        self.assertGreaterEqual(len(list(out3.glob('*.png'))), 1)
        self.assertTrue((out3 / 'catalogue.html').exists())
        b.close()

    def test_ecosystem_of_one_kind(self):
        b = self.w.open_baseline()
        pump(.1)
        b.search.setText('O2u')
        one = b.world.mass()
        b.copies.setValue(6)
        self.assertEqual(b.world.copies, 6)
        self.assertAlmostEqual(b.world.mass(), 6 * one, places=6)
        self.assertGreater(b.world.shape[0], 98)
        b.advance(30)
        self.assertGreater(b.world.mass(), 3 * one)
        self.assertIn('6 exemplaire(s)', b.info.toPlainText())
        b.close()

    def test_mixed_ecosystem_window(self):
        from primordial import lenia
        e = self.w.open_ecosystem()
        pump(.3)
        self.assertEqual(len(e.world.pops), 6)
        e.side.setValue(32)
        e.terrain.setCurrentIndex(1)                          # no terrain: room for a creature in a small world
        self.assertTrue(e.create())
        self.assertEqual((e.world.shape, len(e.world.pops)), ((32, 32, 32), 0))
        e.toggle()                                            # empty world: nothing starts
        self.assertFalse(e.running())
        e.what.setCurrentIndex(e.what.findText('Chan · Diguttome saliens', Qt.MatchFlag.MatchStartsWith))
        e.count.setValue(1)                                   # the large creature first, while there is room
        self.assertTrue(e.add())
        for index, count in ((0, 6), (2, 2), (3, 2)):
            e.what.setCurrentIndex(index)
            e.count.setValue(count)
            self.assertTrue(e.add())
        self.assertEqual([p.kind for p in e.world.pops], ['lenia', 'bays', 'amino', 'flow'])
        e.coupling.setValue(40)
        self.assertEqual(e.world.coupling, .4)
        self.assertTrue(e.world.wrap)                         # Pac-Man walls unless unticked
        e.wrap.setChecked(False)
        self.assertFalse(e.world.wrap)
        e.wrap.setChecked(True)
        e.pops.setCurrentRow(1)
        e.weight.setValue(50)
        e.set_weight()
        self.assertEqual(e.world.weights[1], .5)
        e.choose_folder(self.dir.name)
        e.every.setValue(1)
        e.toggle()
        self.assertFalse(e.add())                             # no adding while it computes
        while e.world.state['tick'] < 4:
            pump(.05)
        e.toggle()
        pump(.2)
        self.assertFalse(e.running())
        self.assertIsNone(e.world.error)
        self.assertGreaterEqual(len(list(e.shot_folder.glob('pas_*.png'))), 2)
        out = Path(self.dir.name) / 'eco.png'
        self.assertTrue(e.save_picture(str(out)))
        self.assertFalse(e.save_picture(str(out)))            # never overwritten
        import primordial.budget as b
        real = b.memory_ceiling
        b.memory_ceiling = lambda: (8 * 1024 ** 2, True)
        try:
            e.side.setValue(128)
            self.assertFalse(e.preset())                      # refused before anything is built
        finally:
            b.memory_ceiling = real
        self.assertEqual(e.world.shape, (32, 32, 32))
        e.close()

    def test_tesseract_window(self):
        h = self.w.open_tesseract(side=16)
        pump(.3)
        self.assertEqual(h.world.n, 16)
        self.assertEqual(h._rgba.shape, (64, 48, 48, 4))      # the cross: 4 by 3 by 3 territories
        text = h.info.toPlainText()
        self.assertIn('techniques · automatise', text)
        self.assertIn('formaliser → diagramme_testable', text)
        h.centre.setCurrentIndex(5)
        self.assertIn('Les six portes de « savoirs · explicite »', h.info.toPlainText())
        h.toggle()
        while h.world.state['tick'] < 3:
            pump(.05)
        h.toggle()
        pump(.2)
        self.assertIsNone(h.world.error)
        h.doors.setChecked(False)
        self.assertFalse(h.world.doors)
        out = Path(self.dir.name) / 'tesseract.png'
        self.assertTrue(h.save_picture(str(out)))
        self.assertFalse(h.save_picture(str(out)))
        h.close()

    def test_a_bad_project_changes_nothing(self):
        w = self.w
        bad = Path(self.dir.name) / 'mauvais.zip'
        bad.write_bytes(b'pas un projet')
        run = w.run
        self.assertFalse(w.open_project(bad))
        self.assertIs(w.run, run)


if __name__ == '__main__':
    unittest.main()
