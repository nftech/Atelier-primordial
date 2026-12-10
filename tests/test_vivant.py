"""The live world's window: needs PySide6 and a screen (a virtual one is enough)."""
import json
import os
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np
from PySide6.QtGui import QImage

try:
    if not os.environ.get('DISPLAY') and os.name != 'nt':
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QSurfaceFormat
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    fmt = QSurfaceFormat()
    fmt.setVersion(3, 3)
    fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
    QSurfaceFormat.setDefaultFormat(fmt)
    APP = QApplication.instance() or QApplication([])
    from primordial.app import vivant
    from primordial.app.volume import SCALES
    vivant.SCALES = SCALES
except Exception as e:                                    # pragma: no cover
    APP, WHY = None, str(e)


def pump(seconds):
    end = time.time() + seconds
    while time.time() < end:
        APP.processEvents()
        time.sleep(.01)


@unittest.skipIf(APP is None, 'PySide6 or a screen is missing')
class LiveWorld(unittest.TestCase):
    def test_size_is_chosen_from_measured_speed(self):
        self.assertEqual(vivant.choose_size(.05), 64)          # 50 ms at 32: 64 still gives 2 steps a second, 72 does not
        self.assertEqual(vivant.choose_size(10.), 32)          # a very slow PC still gets the smallest cube
        self.assertEqual(vivant.choose_size(1e-6), 128)
        self.assertGreater(vivant.measure(n=16, steps=1), 0)
        self.assertEqual(vivant.choose_size(1e-6, ceiling=vivant.memory_needed(64)), 64)   # speed allows 128, memory only 64
        self.assertFalse(vivant.fits(128, ceiling=10 ** 9))

    def test_walls_are_moved_into_the_gaps(self):
        n = 32
        total = np.zeros((n, n, n))
        idx = np.r_[n - 3:n, 0:3]                              # one body astride the corner: in eight pieces
        total[np.ix_(idx, idx, idx)] = 1.
        total[10:14, 10:14, 10:14] = 1.                        # and a second body inside
        shift = vivant.wall_shift(vivant.plane_mass(total))
        moved = np.roll(total, shift, axis=(0, 1, 2))
        for ax in range(3):                                    # nothing lies on any wall: both bodies are whole
            self.assertEqual(moved.take([0, n - 1], axis=ax).sum(), 0.)
        self.assertEqual(moved.sum(), total.sum())
        self.assertEqual(vivant.wall_shift(vivant.plane_mass(total), shift), shift)       # it stays put
        nearly = vivant.plane_mass(total)
        for p_ in nearly:
            p_[(-shift[0]) % n] += 1e-3                        # a little matter reaches the wall: not worth a jump
        self.assertEqual(vivant.wall_shift(nearly, shift), shift)

    def test_a_stack_of_two_cubes_runs_opens_and_stands_upright(self):
        cpu = os.environ.get('QT_QPA_PLATFORM') == 'offscreen'
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        w = vivant.Live(force_cpu=cpu, n=32, folder=Path(tmp.name) / 'mondes')
        self.addCleanup(w.close)
        w.show()
        p = w.params
        p.pile_size.setCurrentIndex(vivant.PILE_SIZES.index(32))                         # cubes of 32
        p.pile_rooms[0][0].setCurrentIndex(0)                  # bottom room: the first kept world
        p.pile_rooms[1][1].setChecked(True)                    # top room: food and heat
        p.barrier.setCurrentIndex(0)                           # closed
        from unittest import mock
        with mock.patch.object(vivant.budget, 'memory_ceiling', lambda: (1000, 'essai')):
            self.assertFalse(w.start_pile([{}, {}], 'fermee', 32))          # too big for this PC: refused, nothing started
        self.assertIn('refusée', w._note)
        self.assertFalse(vivant.PL.is_pile(w.settings))
        p._start_pile()
        while w.stepper.facts.get('tick', 0) < 3 or w._draws < 2:
            pump(.05)
        self.assertIsNone(w.stepper.error)
        self.assertEqual(w.stepper.frame.shape, (32, 32, 64, 4))
        self.assertIn('pile de 2 cubes de 32', w.status())
        self.assertEqual(len(w.stepper.facts['rooms']), 2)
        self.assertTrue(p.room_pick.isVisible() or not p.isVisible())
        self.assertEqual(p.room_pick.count(), 2)
        self.assertIsNotNone(w.stepper.settings['pieces'][1]['echanges'])
        self.assertTrue(w.cuts[0].upright)
        self.assertEqual(w.cuts[0]._img.height(), 64)          # the X cut: the stack runs up the picture
        w.set_barrier('ouverte')                               # open the wall, live
        self.assertEqual(w.cuts[0].walls, [(32, 'ouverte')])
        self.assertAlmostEqual(w.view.walls[0][0], .5)
        t0 = w.stepper.facts['tick']
        while w.stepper.pending or w.stepper.facts['tick'] < t0 + 2:
            pump(.05)
        self.assertEqual(list(w.stepper.settings['barrieres']), ['ouverte'])
        before = float(w.stepper.settings['pieces'][0]['theta'])
        p.room = 1                                             # edit the top room only
        p.fill()
        p.spins['theta'].setValue(1.75)
        t0 = w.stepper.facts['tick']
        while w.stepper.pending or w.stepper.facts['tick'] < t0 + 2:
            pump(.05)
        self.assertEqual(float(w.stepper.settings['pieces'][1]['theta']), 1.75)
        self.assertEqual(float(w.stepper.settings['pieces'][0]['theta']), before)
        w.resize(600, 1200)                                    # a tall window: the vertical layout
        pump(.2)
        self.assertEqual(w._arranged, 'verticale')
        w.set_layout('grille')
        self.assertEqual(w._arranged, 'grille')
        w.close()
        folder = next(f for f in (Path(tmp.name) / 'mondes').iterdir() if 'Pile' in f.name)
        text = (folder / 'evenements.csv').read_text(encoding='utf-8')
        self.assertIn('ouverte', text)
        self.assertIn('pièce 2 : theta', text)

    def test_crispr_in_the_live_world_switched_on_written_down_and_kept_for_the_next_world(self):
        import json
        cpu = os.environ.get('QT_QPA_PLATFORM') == 'offscreen'
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        w = vivant.Live(force_cpu=cpu, n=32, folder=Path(tmp.name) / 'mondes')
        self.addCleanup(w.close)
        w.show()
        p = w.params
        while w.stepper.facts.get('tick', 0) < 2:
            pump(.05)
        self.assertIsNone(w.stepper.facts.get('crispr'))
        p.crispr_spins['acquisition'].setValue(1.)
        p.crispr_spins['coupe'].setValue(.5)
        p.crispr_on.setChecked(True)                           # on, while the world runs
        while not (w.stepper.facts.get('crispr') and 'coupes' in w.stepper.facts['crispr'] and w.stepper.crispr_lines):
            pump(.05)
            self.assertIsNone(w.stepper.error)
        self.assertIn('CRISPR', w.status())
        pump(.3)
        self.assertIn('CRISPR', p.crispr_facts.text())
        first = w.stepper.carnet.folder
        w.use_preset(1)                                        # another world: the box still holds
        while w.stepper.facts.get('tick', 0) < 6:
            pump(.05)
        self.assertIsNotNone(w.stepper.settings.get('crispr'))
        self.assertTrue(p.crispr_on.isChecked())
        text = (first / 'evenements.csv').read_text(encoding='utf-8')
        self.assertIn('CRISPR-Cas9 actif', text)
        self.assertIn('garde un espaceur', text)
        rec = json.loads((first / 'crispr.json').read_text(encoding='utf-8'))
        self.assertEqual(len(rec['regles'][0]['gene']), 72)
        species = json.loads((first / 'especes.json').read_text(encoding='utf-8'))['especes']
        self.assertIn('guides', species[0])
        p.crispr_on.setChecked(False)
        t0 = w.stepper.facts['tick']
        while w.stepper.pending or w.stepper.facts['tick'] < t0 + 2:
            pump(.05)
        self.assertIsNone(w.stepper.facts.get('crispr'))

    def test_a_body_goes_to_its_petri_dish_and_grows_there_while_the_world_goes_on(self):
        cpu = os.environ.get('QT_QPA_PLATFORM') == 'offscreen'
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        w = vivant.Live(force_cpu=cpu, n=32, folder=Path(tmp.name) / 'mondes')
        self.addCleanup(w.close)
        w.show()
        w.use_preset(7)
        while w.stepper.facts.get('tick', 0) < 25:
            pump(.05)
        w.to_dish()
        while getattr(w, 'bench', None) is None or not w.bench.panels:
            pump(.05)
            self.assertNotIn('impossible', w._note)
        bench, panel = w.bench, w.bench.panels[0]
        t0 = w.stepper.facts['tick']
        while panel.runner.tick < 5 or w.stepper.facts['tick'] < t0 + 2:      # both run at the same time
            pump(.05)
            self.assertIsNone(panel.runner.error)
        pump(.4)
        self.assertIn('corps', panel.facts.text())
        self.assertIsNotNone(panel.image.pixmap())
        first = panel.runner.folder
        self.assertEqual(first.parent, Path(tmp.name) / 'boites')
        panel.milieu.setCurrentIndex(2)                        # another medium: the dish starts again, in a new folder
        panel.restart()
        panel.substrat.setCurrentIndex(4)
        panel.restart()
        while panel.runner.tick < 3:
            pump(.05)
            self.assertIsNone(panel.runner.error)
        self.assertNotEqual(panel.runner.folder, first)
        self.assertTrue((first / 'bilan.txt').exists())
        if panel.copy.count() > 1:
            panel._copy(1)                                     # the same dish without one partner
            self.assertEqual(len(bench.panels), 2)
            self.assertEqual(len(bench.panels[1].without), 1)
        from primordial.app import paillasse
        most, paillasse.MOST = paillasse.MOST, 6               # 48 on the bench (1.20.0); six are enough to see it fill up
        self.addCleanup(setattr, paillasse, 'MOST', most)
        for _ in range(8):
            bench.add(panel.dish)
        self.assertEqual(len(bench.panels), 6)
        self.assertIn('pleine', bench.status.text())
        bench.remove(bench.panels[-1])
        self.assertEqual(len(bench.panels), 5)
        w.close()
        rows = (first / 'etude.csv').read_text(encoding='utf-8').splitlines()
        self.assertGreater(len(rows), 5)
        self.assertTrue(rows[0].startswith('pas;etat;corps'))
        self.assertTrue((first / 'boite.npz').exists())
        self.assertTrue(any((first / 'images').iterdir()))
        world = next(f for f in (Path(tmp.name) / 'mondes').iterdir() if 'Bourgeons' in f.name)
        self.assertIn('mis en boîte de Petri', (world / 'evenements.csv').read_text(encoding='utf-8'))

    def test_arrows_fall_where_the_3d_view_draws_the_matter(self):
        from primordial.app import film
        from primordial.app.volume import Volume
        if os.environ.get('QT_QPA_PLATFORM') == 'offscreen':
            self.skipTest('no graphics card here')
        v = Volume()
        self.addCleanup(v.close)
        v.resize(400, 300)
        v.show()
        pump(.2)
        if not v.ok:
            self.skipTest('no graphics card here')
        v.rotate = False
        for cell in ((4, 20, 9), (25, 6, 18)):                  # one lit cell, off-centre, in a box with three different sides
            rgba = np.zeros((30, 24, 20, 4), np.uint8)
            rgba[cell[0] - 1:cell[0] + 2, cell[1] - 1:cell[1] + 2, cell[2] - 1:cell[2] + 2] = (255, 0, 0, 255)   # a small red block
            v.set_volume(rgba)
            pump(.2)
            img = v.clean_picture()
            img = img.convertToFormat(QImage.Format.Format_RGB888)
            a = np.frombuffer(img.constBits(), np.uint8)
            a = a.reshape(img.height(), img.bytesPerLine())[:, :img.width() * 3].reshape(img.height(), img.width(), 3).astype(int)
            lit = np.argwhere(a[..., 0] - a[..., 1:].max(axis=-1) > 50)
            self.assertGreater(len(lit), 0)
            y, x = lit.mean(axis=0)
            px, py, _ = film.project(np.array([cell], float) + .5, v.cam.vectors(), (20, 24, 30), img.width(), img.height())
            self.assertLess(abs(px[0] - x), 4)
            self.assertLess(abs(py[0] - y), 4)
        flow = np.zeros((12, 12, 12, 3))
        flow[..., 1] = .5
        total = np.zeros((12, 12, 12))
        total[3:9, 3:9, 3:9] = 1.
        a0, a1 = film.arrows(flow, total, spacing=3)
        self.assertEqual(len(a0), 8)                            # only where there is matter
        self.assertTrue(((a1 - a0)[:, 1] > 0).all() and np.allclose((a1 - a0)[:, [0, 2]], 0))

    def test_a_film_of_the_3d_view_one_picture_a_step_no_text(self):
        cpu = os.environ.get('QT_QPA_PLATFORM') == 'offscreen'
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        w = vivant.Live(force_cpu=cpu, n=32, folder=Path(tmp.name) / 'mondes')
        self.addCleanup(w.close)
        w.show()
        while w.stepper.facts.get('tick', 0) < 2:
            pump(.05)
        w.set_arrows3d(True)
        self.assertTrue(w.params.arrows3d.isChecked())
        w.params.film_every.setValue(2)
        w.toggle_film()
        self.assertEqual(w.params.film_button.text(), 'Arrêter le film (K)')
        t0 = w.stepper.facts['tick']
        while w.film.count < 6:
            pump(.02)
            self.assertIsNone(w.stepper.error)
        self.assertFalse(w.text.isVisible())                    # nothing over the view while filming
        steps = w.stepper.facts['tick'] - t0
        self.assertLessEqual(abs(steps - 2 * w.film.count), 3)  # one picture every two steps, none skipped
        img = w.film_picture()
        self.assertGreater(img.width(), 100)
        folder = w.stepper.carnet.folder
        out = w.stop_film()
        pump(1.)
        self.assertEqual(out.parent, folder / 'films')
        self.assertTrue(out.exists())
        if out.is_file():
            self.assertGreater(out.stat().st_size, 1000)        # an mp4
        else:
            self.assertGreaterEqual(len(list(out.iterdir())), 6)   # or the pictures, when no encoder
        pump(.3)
        self.assertTrue(w.text.isVisible())
        w.toggle_film()                                         # a second film: its own file
        while w.film.count < 2:
            pump(.02)
        w.use_preset(1)                                         # another world ends the film
        self.assertIsNone(w.film)
        self.assertNotEqual(w.last_film, out)

    def test_points_de_reprise_while_it_runs_and_a_world_resumed_from_one(self):
        from primordial import etats
        cpu = os.environ.get('QT_QPA_PLATFORM') == 'offscreen'
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        w = vivant.Live(force_cpu=cpu, n=32, folder=Path(tmp.name) / 'mondes')
        self.addCleanup(w.close)
        w.show()
        w.use_preset(7)
        while w.stepper.facts.get('tick', 0) < 3:
            pump(.05)
        first = w.stepper.carnet.folder
        points = lambda: sorted(p.name for p in (first / 'etats').glob('*.npz'))
        self.assertEqual(points()[0], 'etat_pas0000000_debut.npz')     # the start, kept in the folder
        self.assertEqual(vivant.checkpoint_interval(None, 4.7e6), 10.)          # automatic: 10 minutes for a cube of 48
        self.assertAlmostEqual(vivant.checkpoint_interval(None, 84e6), 84.)     # 84 for 128 with food and terrain
        self.assertEqual(vivant.checkpoint_interval(0, 84e6), 0)                 # never
        self.assertIsNone(w.params.checkpoint_minutes.currentData())             # automatic by default
        w.stepper.checkpoint_minutes = .0005                           # every few hundredths of a second
        while not any('regulier' in p for p in points()):
            pump(.05)
        w.stepper.checkpoint_minutes = 0
        self.assertTrue(w.checkpoint_now())
        while not any('demande' in p for p in points()):
            pump(.05)
        w.stepper.bodies.lasting += 1                                  # as if a division had just become lasting
        while not any('division_durable_' in p for p in points()):
            pump(.05)
        w.params.refresh()
        self.assertIn('point(s) de reprise', w.params.checkpoint_facts.text())
        asked = next(first / 'etats' / p for p in points() if 'demande' in p)
        tick = etats.info(asked)['pas']
        self.assertTrue(w.resume(asked))                               # a new world from that point
        while w.stepper.carnet is None or w.stepper.facts.get('tick', 0) < tick + 2:
            pump(.05)
            self.assertIsNone(w.stepper.error)
        second = w.stepper.carnet.folder
        self.assertNotEqual(second, first)
        self.assertIn(f'reprise du pas {tick}', w.name)
        meta = json.loads((second / 'reglages.json').read_text(encoding='utf-8'))
        self.assertEqual((meta['repris_de'], meta['commence_au_pas']), (str(asked), tick))
        self.assertEqual(sorted(p.name for p in (second / 'etats').glob('*.npz'))[0], f'etat_pas{tick:07d}_debut.npz')
        self.assertIn('monde repris du point de reprise', (second / 'evenements.csv').read_text(encoding='utf-8'))
        self.assertTrue((first / 'etat_final.npz').exists())          # the first world ended and wrote its end state
        self.assertTrue(etats.info(first / 'etat_final.npz')['resumable'])
        old = Path(tmp.name) / 'ancien.npz'
        np.savez_compressed(old, A=np.zeros((3, 8, 8, 8)), G=np.zeros((8, 8, 8), int), pas=1)
        self.assertFalse(w.resume(old))                                # an older file: said, nothing started
        self.assertIn('avant la 1.9.0', w._note)
        self.assertEqual(w.stepper.carnet.folder, second)

    def test_light_and_fungi_in_the_live_world_switched_on_kept_for_the_next_world_and_a_stack(self):
        cpu = os.environ.get('QT_QPA_PLATFORM') == 'offscreen'
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        w = vivant.Live(force_cpu=cpu, n=32, folder=Path(tmp.name) / 'mondes')
        self.addCleanup(w.close)
        w.show()
        p = w.params
        while w.stepper.facts.get('tick', 0) < 2:
            pump(.05)
        p.light_on.setChecked(True)                            # sunlight on the whole top face, live
        p.fungi_on.setChecked(True)
        while not (w.stepper.facts.get('light') and w.stepper.facts['light'][0] > 0):
            pump(.05)
            self.assertIsNone(w.stepper.error)
        win = w.stepper.settings['lumiere']['fenetres'][0]
        self.assertEqual((win['axe'], win['cote'], win['taille']), (0, 1, 'tout'))
        self.assertIn('lumière entrée', w.status())
        self.assertIn('champignons actifs', w.status())
        self.assertLess(w.stepper.facts['drift'], 1e-10)       # light in and heat out are counted
        w.set_show('roles')
        pump(.3)
        self.assertEqual(w.stepper.show, 'roles')
        first = w.stepper.carnet.folder
        w.use_preset(1)                                        # another world keeps the boxes
        while w.stepper.facts.get('tick', 0) < 2:
            pump(.05)
        self.assertIsNotNone(w.stepper.settings.get('lumiere'))
        self.assertIsNotNone(w.stepper.settings.get('champignons'))
        p.pile_size.setCurrentIndex(vivant.PILE_SIZES.index(32))
        p._start_pile()                                        # a stack: the sun comes from its top (third axis)
        while w.stepper.facts.get('tick', 0) < 3:
            pump(.05)
            self.assertIsNone(w.stepper.error)
        win = w.stepper.settings['lumiere']['fenetres'][0]
        self.assertEqual((win['axe'], win['cote']), (2, 1))
        p.light_on.setChecked(False)
        t0 = w.stepper.facts['tick']
        while w.stepper.pending or w.stepper.facts['tick'] < t0 + 2:
            pump(.05)
        self.assertIsNone(w.stepper.settings.get('lumiere'))
        w.close()
        self.assertIn('lumière : fenêtre haut', (first / 'evenements.csv').read_text(encoding='utf-8'))

    def test_it_runs_and_keeps_every_world_in_a_folder_of_its_own(self):
        cpu = os.environ.get('QT_QPA_PLATFORM') == 'offscreen'
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name) / 'mondes'
        w = vivant.Live(force_cpu=cpu, n=32, folder=base)
        self.addCleanup(w.close)
        w.picture_every, w.picture_gap = 10, 0.
        w.show()
        w.show_parameters()
        while w.stepper.facts.get('tick', 0) < 22 or w._draws < 2:
            pump(.05)
        self.assertIsNone(w.stepper.error)
        self.assertLess(w.stepper.facts['drift'], 1e-9)
        self.assertIn('cube de 32', w.status())
        self.assertIn('H : aide', w.status())
        QTest.keyClick(w, Qt.Key.Key_H)
        self.assertIn('Échap', w.status())
        self.assertIn('enregistré', w.status())
        first = w.stepper.carnet.folder
        self.assertEqual(first.parent, base)
        self.assertTrue((first / 'reglages.json').exists())
        self.assertGreaterEqual(len(list((first / 'images').glob('pas_*.png'))), 3)        # the first steps are pictured one by one
        self.assertTrue(any(f.name.startswith('pas_000000') for f in (first / 'images').iterdir()))   # one at the very start
        asked = w.save_picture()
        self.assertTrue(asked.name.startswith('demande_') and asked.exists())

        # a parameter changed in the other window reaches the running world, and is written down
        p = w.params
        p.refresh()
        texts = {b.text() for b in p.findChildren(vivant.QPushButton)}
        self.assertTrue({'Nouveau monde au hasard', 'Recommencer ce monde', 'Pause / reprise'} <= texts)   # every button is there
        self.assertIn('règle', p.rules.text())
        tick = w.stepper.facts['tick']
        exact_R, exact_rate = float(w.stepper.settings['R']), float(w.stepper.settings['rate'])
        p.spins['theta'].setValue(4.5)
        p.table.item(0, 3).setText('0,31')                     # m of the first kernel, typed the French way
        p.table.item(1, 0).setText('7')                        # a channel that does not exist: held to 2
        p.table.item(2, 4).setText('abc')                      # not a number: the old value stays
        old_s = float(w.presets[0][1]['s'][2])
        while w.stepper.pending or w.stepper.facts['tick'] < tick + 2:
            pump(.05)
        self.assertEqual(w.stepper.settings['theta'], 4.5)
        p.walls[2].setChecked(True)                            # close one direction, live
        t1 = w.stepper.facts['tick']
        while w.stepper.pending or w.stepper.facts['tick'] < t1 + 2:
            pump(.05)
        self.assertEqual(list(w.stepper.settings['murs']), [0, 0, 1])
        self.assertEqual((float(w.stepper.settings['R']), float(w.stepper.settings['rate'])), (exact_R, exact_rate))   # untouched: not rounded
        self.assertAlmostEqual(float(w.stepper.settings['m'][0]), .31)
        self.assertEqual(int(w.stepper.settings['c0'][1]), 2)
        self.assertAlmostEqual(float(w.stepper.settings['s'][2]), old_s, places=3)
        self.assertEqual(p.table.item(1, 0).text(), '2')
        self.assertIsNone(w.stepper.error)

        # the cuts beside the 3D view: shown by default, each its own surface, all through one point
        self.assertTrue(all(c.isVisible() for c in w.cuts))
        pump(.2)
        self.assertEqual([c.kind for c in w.cuts], ['X', 'Y', 'Z'])
        self.assertIsNotNone(w.cuts[0]._img)
        QTest.mouseClick(w.cuts[2], Qt.MouseButton.LeftButton, pos=w.cuts[2]._rect().center().toPoint())
        self.assertEqual(w.point[2], w.cuts[2].pts[0, 0, 2])      # a click on the Z cut keeps z, moves x and y
        before = w.point[0]
        w.move_point(0, 1)                                     # the wheel on the X cut: one cell along x, walls wrapping
        self.assertEqual(w.point[0], (before + 1) % w.n)
        for kind in ('incline', 'sphere', 'cylindre'):
            w.cuts[1].set_kind(kind)
            w._seen = -1
            pump(.15)
            self.assertIn(kind, w.cuts[1].kind)
        self.assertIn('rayon', w.cuts[1]._note)
        for show in vivant.SHOWS[1:] + vivant.SHOWS[:1]:               # M: what the colour shows (the engine's, then laws and medium)
            QTest.keyClick(w, Qt.Key.Key_M)
            self.assertEqual((w.stepper.show, vivant.SHOWS[p.colour_by.currentIndex()]), (show, show))
            t0 = w.stepper.facts['tick']
            while w.stepper.facts['tick'] < t0 + 2:
                pump(.05)
            self.assertIn(vivant.SHOW_LABELS[show], w.status())
        QTest.keyClick(w, Qt.Key.Key_A)                        # arrows of the movement on the flat cuts
        self.assertTrue(w.cuts[0].arrows and p.arrows.isChecked())
        t0 = w.stepper.facts['tick']
        while w.stepper.facts['tick'] < t0 + 2:
            pump(.05)
        self.assertIsNotNone(w.cuts[0]._flow)
        w.cuts[0].grab()
        p.refresh()
        self.assertIn('rouge', p.chase.text())
        self.assertTrue(p.pairs.text())
        QTest.keyClick(w, Qt.Key.Key_L)
        self.assertTrue(w.cuts[0].smooth and p.smooth.isChecked())
        QTest.keyClick(w, Qt.Key.Key_L)
        self.assertFalse(w.cuts[0].smooth)
        r, img_w = w.cuts[0]._rect(), w.cuts[0]._img.width()
        self.assertAlmostEqual(r.width() / img_w, round(r.width() / img_w))     # crisp: whole pixels per cell
        img = w.picture()
        view = w.view.grab().toImage() if cpu else w.view.sharp_picture()
        self.assertEqual((img.width(), img.height()), (2 * view.width(), 2 * view.height()))
        QTest.keyClick(w, Qt.Key.Key_G)
        self.assertFalse(any(c.isVisible() for c in w.cuts))
        self.assertFalse(p.cuts.isChecked())
        self.assertEqual(w.picture().width(), view.width())       # the 3D view alone
        QTest.keyClick(w, Qt.Key.Key_G)
        self.assertTrue(w.cuts[0].isVisible())
        self.assertTrue(w.stepper.centre)                      # centred view by default
        QTest.keyClick(w, Qt.Key.Key_C)
        self.assertEqual((w.stepper.centre, w.stepper.shift, p.centring.isChecked()), (False, (0, 0, 0), False))
        QTest.keyClick(w, Qt.Key.Key_C)
        self.assertTrue(w.stepper.centre)
        w.add_others('bays')                                   # another population shares the cube
        while w.stepper.eco is None or not w.stepper.facts.get('others'):
            pump(.05)
        self.assertIn('Bays', w.stepper.facts['others'][0][0])
        self.assertIsNone(w.stepper.error)
        QTest.keyClick(w, Qt.Key.Key_Space)
        self.assertTrue(w.stepper.paused)
        pump(.2)
        t = w.stepper.facts['tick']
        pump(.3)
        self.assertEqual(w.stepper.facts['tick'], t)

        lib = w.show_library()                                 # the library opens on the saved worlds, this one included
        self.addCleanup(lib.close)
        self.assertEqual(lib.which.count(), 3)                 # all worlds, the bank, this world
        self.assertIn(w.name, lib.which.itemText(2))
        QTest.keyClick(w, Qt.Key.Key_3)                        # another world: the first one is closed and complete
        self.assertEqual(w.name, w.presets[2][0])
        files = {f.name for f in first.iterdir()}
        self.assertTrue({'reglages.json', 'journal.csv', 'evenements.csv', 'images', 'regles.json', 'etat_final.npz',
                         'especes.json', 'especes', 'especes.csv', 'corps.csv', 'etats'} >= files >= {'reglages.json', 'journal.csv', 'evenements.csv',
                                                                                 'images', 'regles.json', 'etat_final.npz', 'especes.json', 'etats'})
        lib.reload()
        lib.which.setCurrentIndex(lib.which.findData(first.name))
        self.assertGreaterEqual(lib.cards.count(), 1)                  # its founders at least
        lib.cards.setCurrentRow(0)
        self.assertTrue(lib.title.text())
        self.assertFalse(lib.pixels.pixmap().isNull())            # its shape in shaded pixels
        self.assertGreaterEqual(lib.tree.topLevelItemCount(), 1)
        kept = lib.keep_current()                                  # into the bank
        self.assertTrue(kept.exists())
        self.assertEqual(kept.parent, Path(tmp.name) / 'banque')     # beside the worlds, never inside one
        lib.which.setCurrentIndex(lib.which.findData('__banque__'))
        self.assertEqual(lib.cards.count(), 1)
        p.fill_bank()
        p.bank.item(0).setSelected(True)
        entry = p._chosen()[0]
        self.assertIn('autre physique', p.bank.item(0).text())     # kept from the first world; another world runs now
        p._plant()                                                 # planted where the cuts cross
        while not w.stepper.planted:
            pump(.05)
        self.assertEqual(w.stepper.planted[0][1], entry['nom'])
        self.assertLess(w.stepper.facts['drift'], 1e-9)            # the added matter is counted
        p._new_world()                                             # a new world from the bank
        self.assertTrue(w.name.startswith('Banque'))
        while w.stepper.facts.get('tick', 0) < 12:
            pump(.05)
        self.assertIn(entry['nom'], [t[3] for t in w.stepper.facts['top']])
        p.fill_bank()
        self.assertIn('même physique', p.bank.item(0).text())      # the new world took the species' own physics
        events = (first / 'evenements.csv').read_text(encoding='utf-8')
        self.assertIn('theta: 1.', events.replace('theta: 2.', 'theta: 1.'))
        self.assertIn('-> 4.5', events)
        self.assertNotIn('a: [', events)                       # untouched numbers are not rewritten rounded
        self.assertEqual(len(list((first / 'images').glob('fin_*.png'))), 1)   # a last picture when the world ends
        self.assertIn('fin du monde', events)
        rows = (first / 'journal.csv').read_text(encoding='utf-8').strip().splitlines()
        self.assertGreaterEqual(len(rows), 3)
        z = np.load(first / 'etat_final.npz', allow_pickle=False)
        self.assertEqual(z['A'].shape, (3, 32, 32, 32))
        rules = json.loads((first / 'regles.json').read_text(encoding='utf-8'))
        self.assertAlmostEqual(sum(r['part'] for r in rules['regles']), 1., places=9)
        self.assertEqual(rules['reglages_a_la_fin']['theta'], 4.5)
        start = json.loads((first / 'reglages.json').read_text(encoding='utf-8'))
        self.assertNotEqual(start['reglages']['theta'], 4.5)   # the start is kept as it was
        self.assertEqual(start['bibliotheques']['numpy'], np.__version__)   # which libraries made this world
        self.assertIn('numpy ' + np.__version__, p.versions.text())
        while w.stepper.carnet is None:
            pump(.05)
        self.assertNotEqual(w.stepper.carnet.folder, first)    # a new folder, nothing written over

        p.record.setChecked(False)                             # the person stops the recording
        while w.stepper.carnet is not None:
            pump(.05)
        self.assertIn('non enregistré', w.status())
        real = vivant.budget.memory_ceiling
        vivant.budget.memory_ceiling = lambda: (10 ** 6, True)
        try:
            w.set_size(96)                                     # too large for the memory: refused, and said
        finally:
            vivant.budget.memory_ceiling = real
        self.assertEqual(w.n, 32)
        self.assertIn('refusé', w.status())
        if not cpu:
            self.assertIsNotNone(w.view.draw_ms)
            self.assertIn(w.view.scale, vivant.SCALES)
            self.assertEqual(w.view.mode, 1)                   # surfaces by default
            QTest.keyClick(w, Qt.Key.Key_V)
            self.assertEqual((w.view.mode, p.look.currentIndex()), (0, 0))
            QTest.keyClick(w, Qt.Key.Key_V)
            self.assertEqual(w.view.mode, 1)
            w.view.scale = .25
            img = w.view.sharp_picture()
            ratio = w.view.devicePixelRatioF()
            self.assertEqual((img.width(), img.height()), (int(w.view.width() * ratio), int(w.view.height() * ratio)))
            self.assertEqual((w.view.scale, w.view.max_steps), (.25, 220))   # the live view's settings come back
        QTest.keyClick(w, Qt.Key.Key_Down)
        self.assertEqual(w.n, 32)                              # already the smallest
        QTest.keyClick(w, Qt.Key.Key_Up)
        self.assertEqual(w.n, 40)
        before = set(os.listdir(base))
        QTest.keyClick(w, Qt.Key.Key_N)
        self.assertTrue(w.name.startswith('Hasard'))
        while w.stepper.facts.get('tick', 0) < 2:
            pump(.05)
        self.assertIsNone(w.stepper.error)
        self.assertEqual(set(os.listdir(base)), before)        # not recorded: no new folder
        with tempfile.TemporaryDirectory() as d:
            a, b = w.save_picture(d), w.save_picture(d)
            self.assertTrue(a.exists() and b.exists() and a != b)
        w.close()
        self.assertFalse(w.stepper.isRunning())


if __name__ == '__main__':
    unittest.main()
