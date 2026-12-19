"""Tools added to the kit (primordial/ajouts/, 1.25): the dev kit's template follows the window's contract and runs."""
import importlib.util
import time
import unittest
from pathlib import Path

from PySide6.QtWidgets import QApplication, QWidget

app = QApplication.instance() or QApplication([])
TEMPLATE = Path(__file__).resolve().parent.parent / 'devkit' / 'nouvel_outil' / 'exemple_outil.py'


class FakeWindow:
    def with_workers(self, thread):
        pass


class Template(unittest.TestCase):
    @unittest.skipUnless(TEMPLATE.exists(), 'the dev kit is not in this download')
    def test_contract_and_a_few_steps(self):
        spec = importlib.util.spec_from_file_location('exemple_outil', TEMPLATE)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        self.assertTrue({'key', 'nom', 'quoi'} <= set(m.TOOL))
        w = m.make(FakeWindow())
        self.assertIsInstance(w, QWidget)
        w.toggle()
        end = time.time() + 60
        while time.time() < end and not (w.runner.tick >= 3):
            app.processEvents()
            time.sleep(.05)
        self.assertGreaterEqual(w.runner.tick, 3)
        self.assertEqual(len(w.running()), 1)
        w.stop_all()
        self.assertFalse(w.runner.isRunning())

    def test_the_window_finds_only_the_add_ons_of_its_kit(self):
        import json
        from primordial.app.poste import add_ons, tools
        kit = Path(__file__).resolve().parent.parent / 'primordial' / 'ajouts' / '_kit.json'     # none in the plain kit
        named = [Path(f).stem for f in json.loads(kit.read_text(encoding='utf-8'))['ajouts']] if kit.exists() else []
        self.assertEqual(sorted(add_ons()), sorted(named))
        self.assertNotIn('exemple', tools())


MIRRORS = Path(__file__).resolve().parent.parent / 'devkit' / 'kits' / 'miroirs' / 'miroirs.py'


class Mirrors(unittest.TestCase):
    @unittest.skipUnless(MIRRORS.exists(), 'the dev kit is not in this download')
    def test_a_glider_and_its_reflection_stay_reflections(self):
        import numpy as np
        from primordial import films as F
        spec = importlib.util.spec_from_file_location('miroirs', MIRRORS)
        M = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(M)
        self.assertTrue({'key', 'nom', 'quoi'} <= set(M.TOOL))
        e = F.source_code('Y015')['entree']
        head = (np.array([0., 1., 0.]), 10.)
        u, W, info = M.build(e, n=48, gap=32, head=head)
        self.assertEqual(info['axe'], 1)
        self.assertEqual(M.measure(u, 1)['asymetrie'], 0.)
        m0 = float(u.A.sum())
        for _ in range(20):
            u.step()
        m = M.measure(u, 1)
        self.assertLess(m['asymetrie'], 1e-12)                       # a perfect mirror stays one
        self.assertLess(abs(m['matiere'] / m0 - 1), 1e-9)
        u2, _, _ = M.build(e, n=48, gap=32, offset=5, thickness=4, density=.05, head=head)
        self.assertGreater(M.measure(u2, 1)['asymetrie'], .1)        # a shift breaks it, on purpose

    def kit(self, name):
        import importlib.util
        path = Path(__file__).resolve().parent.parent / 'devkit' / 'kits' / name / f'{name}.py'
        if not path.exists():
            self.skipTest('the dev kit is not in this download')
        spec = importlib.util.spec_from_file_location(name, path)
        M = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(M)
        return M

    def test_example_speed_and_path(self):
        """Dev kit example 1 (1.25.6): the measures of a path, then a short real run through its thread."""
        import tempfile
        import time
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        M = self.kit('vitesse')
        rows = [[0, 0, 0, 0], [10, 3, 4, 0], [20, 6, 8, 0]]
        m = M.measures(rows, 700.)
        self.assertAlmostEqual(m['distance'], 10.)
        self.assertAlmostEqual(m['droiture'], 1.)
        self.assertAlmostEqual(m['vitesse'], 50.)                     # 5 cells in 10 steps

        class Main(FakeWindow):
            def data_folder(self):
                return Path(tempfile.mkdtemp())

            def with_workers(self, t):
                pass
        w = M.make(Main())
        w.steps.setValue(100)
        w.toggle()
        t0 = time.time()
        while w.run_.isRunning() and time.time() - t0 < 120:
            app.processEvents()
            time.sleep(.05)
        self.assertIsNone(w.run_.error)
        self.assertIsNotNone(w.run_.last)
        self.assertTrue((w.run_.folder_done / 'serie.csv').exists())
        self.assertAlmostEqual(w.run_.last['matiere'], 700., places=4)   # the engine conserves matter
        w.stop_all()

    def test_kit_noise_and_speed(self):
        """1.25.7: the noise keeps each channel's matter and the empty cells; no noise gives the reference exactly."""
        import tempfile
        import time
        import numpy as np
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        M = self.kit('bruit')
        rng = np.random.default_rng(1)
        A = np.zeros((3, 8, 8, 8))
        A[:, 2:5, 2:5, 2:5] = rng.random((3, 3, 3, 3))
        B = M.shake(A, .5, np.random.default_rng(2))
        self.assertTrue(np.allclose(B.sum(axis=(1, 2, 3)), A.sum(axis=(1, 2, 3))))
        self.assertTrue((B[A == 0] == 0).all() and (B >= 0).all())
        self.assertFalse(np.allclose(B, A))
        C = M.shake(A, .5, np.random.default_rng(2), channels=[1])
        self.assertTrue(np.array_equal(C[0], A[0]) and not np.allclose(C[1], A[1]))
        self.assertAlmostEqual(M.settled_speed([[0, 0, 0, 0], [50, 1, 0, 0], [100, 2, 0, 0], [150, 3, 0, 0]]), 2.)
        v = M.verdict([dict(tirage=0, vitesse=1.), dict(tirage=1, vitesse=1.2), dict(tirage=2, vitesse=.9)])
        self.assertEqual((v['plus_vite'], v['tirages']), (1, 2))

        class Main(FakeWindow):
            def data_folder(self):
                return Path(tempfile.mkdtemp())
        w = M.make(Main())
        w.noise.setValue(0.)                                           # no noise: the draw must equal the reference
        w.draws.setValue(1)
        w.warm.setValue(20)
        w.steps.setValue(100)
        w.toggle()
        t0 = time.time()
        while w.run_.isRunning() and time.time() - t0 < 120:
            app.processEvents()
            time.sleep(.05)
        self.assertIsNone(w.run_.error)
        self.assertEqual(len(w.run_.results), 2)
        self.assertEqual(w.run_.results[0]['vitesse'], w.run_.results[1]['vitesse'])
        self.assertLess(w.run_.results[1]['derive'], 1e-9)
        w.stop_all()

    def test_kit_vesicle_to_dish(self):
        """1.25.7: a body with a membrane is found first, cut out alone with its rules into a box fitted to it, and the
        box runs; a body across a face is measured across the face; a change is said once it has held three looks."""
        import numpy as np
        from primordial import etats, robustesse as R, tournoi as T
        M = self.kit('vesicule')
        wrap = np.zeros((32, 32, 32), bool)
        wrap[[30, 31, 0, 1], 5:9, 5:9] = True
        self.assertEqual(M.extent(wrap), 4)
        u = R.Setting(T.entry_of('Y015'), 'ref').u
        n = u.A.shape[1]
        g = np.indices((n, n, n)).astype(float)
        r1 = np.sqrt(((g - 10) ** 2).sum(0))
        r2 = np.sqrt(((g - 24) ** 2).sum(0))
        A = np.zeros_like(u.A)
        A[0][(r1 >= 5.5) & (r1 < 7.2)] = 1.                              # a shell of channel 1...
        A[1][r1 < 5.5] = 1.                                              # ...round a core of channel 2: a membrane
        A[2][r2 < 3.6] = 1.                                              # and a plain ball
        u.A[:] = A
        u.G[:] = 0
        u.G[r1 < 7.2] = 1 if len(u.P) > 1 else 0
        arrays, meta = etats.state(u, 'test', 'monde')
        lab, found = M.candidates(np.asarray(arrays['A'], float))
        self.assertEqual(len(found), 2)
        self.assertTrue(found[0]['membrane'] and found[0]['candidat'] and not found[1]['candidat'])
        keep = M.mask_of(lab, found[0]['label'], 3)
        self.assertFalse((keep & (lab == found[1]['label'])).any())      # never a cell of another body
        a2, m2, side, matter = M.cut(arrays, meta, lab, found[0]['label'], 2)
        self.assertEqual(side, M.fit_side(M.extent(M.mask_of(lab, found[0]['label'], 2))))
        self.assertAlmostEqual(matter, found[0]['matiere'], places=9)   # all of it, and nothing of the other
        self.assertEqual(np.asarray(a2['A']).shape[1:], (side,) * 3)
        self.assertEqual(float(np.asarray(a2['A'])[2].sum()), 0.)
        self.assertEqual(set(np.unique(np.asarray(a2['G'])[np.asarray(a2['A']).sum(0) > 0])), {int(u.G[10, 10, 10])})
        u2, _ = etats.restore_arrays(a2, m2)
        for _ in range(3):
            u2.step()
        self.assertTrue(np.isfinite(u2.A).all())
        with self.assertRaises(ValueError):
            M.cut(arrays, meta, lab, found[0]['label'], 2, side=M.MOST_SIDE + 16)
        s = M.Sent(None, 'v', {}, 1.)
        one, two = dict(corps=1, membranes=1, organites=0), dict(corps=2, membranes=0, organites=0)
        said = [s.tell(m) for m in (one, two, one, two, two, two)]
        self.assertEqual([bool(x) for x in said], [False, False, False, False, False, True])
        self.assertEqual(len(said[-1]), 2)                               # it split, and the membrane is gone

    def test_kit_scale_ladder(self):
        """1.25.7: the rungs, their worlds at equal volume and the budget of time; a change of scale is said only
        past counting noise; the starting cloud is the control; a short real ladder of two rungs runs and is saved."""
        import tempfile
        import time
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        M = self.kit('echelle')
        self.assertEqual(M.parse_sides('48, 32 ;96 abc 8 32'), [32, 48, 96])
        self.assertEqual(M.draws_for([32, 48, 96]), {32: 27, 48: 8, 96: 1})
        self.assertEqual(M.draws_for([32, 96], equal_volume=False), {32: 1, 96: 1})
        rows = M.plan([32, 48], 100, {32: 8, 48: 2}, lambda n: 10. * n)
        self.assertEqual(rows, [(32, 8, 256.), (48, 2, 96.)])
        self.assertEqual(len(M.within(rows, 5)), 1)                      # 5 minutes: the second rung does not fit
        self.assertEqual(len(M.within(rows, 0)), 2)
        look = lambda o, o0: dict(fin=dict(corps=10, creux=0, membranes=0, organites=o, plus_grand=500), depart=dict(organites=o0),
                                  premier_organite=None, tournants=0)
        few = [M.rung_row(32, [look(6, 6)] * 8), M.rung_row(64, [look(8 * 8, 6)])]
        self.assertEqual(few[0]['organites'], 48)
        self.assertEqual(M.scale_changes([M.rung_row(64, [look(6, 0)]), M.rung_row(64, [look(8, 0)])]), [])   # 6 against 8: noise
        self.assertEqual(M.scale_changes([M.rung_row(64, [look(0, 0)]), M.rung_row(64, [look(1, 0)])]), [])
        self.assertEqual([c[0] for c in M.scale_changes([M.rung_row(64, [look(10, 0)]), M.rung_row(64, [look(60, 0)])])], ['organites'])
        said = ' '.join(M.tell([M.rung_row(32, [look(6, 6)] * 8), M.rung_row(64, [look(40, 48)])]))
        self.assertTrue('No more than at the start' in said or 'Pas plus qu’au départ' in said)

        class Main(FakeWindow):
            def data_folder(self):
                return Path(tempfile.mkdtemp())
        w = M.make(Main())
        w.sides.setText('16 24')
        w.steps.setValue(50)
        w.every.setValue(25)
        w.budget.setValue(0)
        self.assertIn('16', w.guess.text())
        w.toggle()
        t0 = time.time()
        while w.run_.isRunning() and time.time() - t0 < 200:
            app.processEvents()
            time.sleep(.05)
        self.assertIsNone(w.run_.error)
        self.assertTrue(w.run_.finished)
        self.assertEqual([(r['cote'], r['mondes']) for r in w.run_.rows], [(16, 3), (24, 1)])
        self.assertTrue((w.run_.where / 'echelle.csv').exists())
        w.tick()
        self.assertIn('<table', w.say.text())
        w.stop_all()

    def test_kit_the_drawing(self):
        """1.25.7: the drawing painted (an outline, a lattice, a piece) has a membrane and an organelle by the kit's
        own measures; its matter is what was painted; the tries are ranked; a short real run conserves matter."""
        import tempfile
        import time
        import numpy as np
        from PySide6.QtWidgets import QApplication
        from primordial import organites as O
        app = QApplication.instance() or QApplication([])
        M = self.kit('dessin')
        for shape, length in (('boule', 0.), ('capsule', 12.)):
            n = M.fit_side(shape, 12., length)
            self.assertEqual(n, 48 if shape == 'boule' else 80)
            outline, lattice, bit, hull = masks = M.paint(n, shape, 12., 2., 6, 2., 2.5, length)
            self.assertFalse((outline & lattice).any() or (outline & bit).any() or (lattice & bit).any())
            self.assertTrue(((outline | lattice | bit) & ~hull).sum() == 0 and bit.any() and lattice.any())
            A = M.start(masks, 3, (.6, .5, .4))
            for c, m, v in zip(range(3), (outline, lattice, bit), (.6, .5, .4)):
                self.assertAlmostEqual(float(A[c].sum()), v * int(m.sum()), places=6)      # softened, the matter kept
            found = O.inside(A.sum(0), A)[1]
            self.assertEqual(len(found), 1)
            self.assertTrue(found[0]['membrane'])                          # the drawing itself is the test of the word
            self.assertGreaterEqual(found[0]['organelles'], 1)
        v = M.colours(A, 1., (0, 1, 2))
        self.assertEqual(v.shape, (n, n, n, 4))
        i = tuple(np.argwhere(outline)[0])
        self.assertGreater(int(v[i][0]), int(v[i][2]))                     # the outline is yellow: red above blue
        self.assertEqual(int(M.cut_open(v, A.sum(0))[..., 3][:, :, -1].max()), 0)
        self.assertEqual([r['essai'] for r in M.ranked([dict(essai=1, membranes=0, dedans=99.), dict(essai=2, membranes=1, dedans=50.),
                                                        dict(essai=3, membranes=1, dedans=70.)])], [3, 2, 1])
        self.assertEqual(M.rules_grid(masks, 1).max(), 0)
        self.assertEqual(sorted(np.unique(M.rules_grid(masks, 4))), [0, 1, 2])

        class Main(FakeWindow):
            def data_folder(self):
                return Path(tempfile.mkdtemp())
        w = M.make(Main())
        w.radius.setValue(7.)
        w.side.setCurrentIndex(w.side.findData(32))
        w.steps.setValue(20)
        w.tries.setValue(2)
        w.toggle()
        t0 = time.time()
        while w.run_.isRunning() and time.time() - t0 < 200:
            app.processEvents()
            time.sleep(.05)
        self.assertIsNone(w.run_.error)
        self.assertEqual([r['regles'] for r in w.run_.results], ['tirage:1', 'tirage:2'])
        self.assertLess(max(r['derive'] for r in w.run_.results), 1e-9)
        self.assertTrue((w.run_.where / 'resultats.csv').exists())
        w.stop_all()

    def test_kit_table_of_meetings(self):
        """1.25.7: bodies and their centres across a face; a path followed back; one word per meeting, each from its
        test; the pairs; Mirrors reports the starting headings and reuses bodies already grown."""
        import numpy as np
        M = self.kit('rencontres')
        n = 32
        A = np.zeros((1, n, n, n))
        A[0, 30:32, 4:8, 4:8] = 1.
        A[0, 0:2, 4:8, 4:8] = 1.                                        # one body across a face
        A[0, 14:18, 20:24, 20:24] = 2.
        G = np.zeros((n, n, n), np.int32)
        G[14:18, 20:24, 20:24] = 1
        found = sorted(M.bodies_of(A, G, 1), key=lambda b: b['g'])
        self.assertEqual(len(found), 2)
        self.assertLess(min(abs(found[0]['c'][0] - 31.5), abs(found[0]['c'][0] + .5)), 1e-6)
        self.assertEqual((found[0]['g'], found[1]['g']), (0., 1.))
        self.assertTrue(np.allclose(M.apart([31, 0, 0], [1, 0, 0], n), [2, 0, 0]))
        looks = [(t, [dict(c=np.array([(30 + t / 10) % n, 5., 5.]), m=1., g=0., cells=50)]) for t in range(0, 210, 10)]
        speed, straight, head = M.motion(M.path_back(looks, 0, n), n)
        self.assertAlmostEqual(speed, 10.)                               # a cell every 10 steps, across the face
        self.assertAlmostEqual(straight, 1.)
        self.assertTrue(np.allclose(head, [1, 0, 0]))
        x, y = np.array([1., 0, 0]), np.array([0., 1, 0])
        par = dict(a=dict(m=100., cells=500, speed=5., heading=x), b=dict(m=100., cells=500, speed=5., heading=y))
        body = lambda m, g, speed, h, cells=500: dict(m=m, g=g, cells=cells, speed=speed, straight=1., heading=h)
        word = lambda end, drift=None: M.outcome(end, par, 200., drift)[0]
        self.assertEqual(word([]), 'dissous')
        self.assertEqual(word([body(60, 0, 5, x)] * 3), 'division')
        self.assertEqual(word([body(100, 0, 5, x), body(100, 1, 5, y)], drift=0.), 'passe')       # side by side, untouched
        self.assertEqual(word([body(100, 0, 5, y), body(100, 1, 5, y)], drift=9.), 'devie')
        self.assertEqual(word([body(100, 0, 5, y), body(100, 1, 5, y)], drift=.5), 'ensemble')
        self.assertEqual(word([body(120, 0, 5, x), body(80, 1, 5, y)], drift=9.), 'echange')
        self.assertEqual(word([body(100, 0, 5, x), body(100, 1, 0, None)]), 'un_arret')
        self.assertEqual(word([body(100, 0, 0, None), body(100, 1, 0, None)]), 'immobiles')
        self.assertEqual(word([body(100, .5, 5, x)]), 'un_reste')
        self.assertEqual(word([body(190, .5, 0, None)]), 'fusion_immobile')
        self.assertEqual(word([body(190, .5, 5, x, cells=520)]), 'fusion_voyage')
        self.assertEqual(word([body(190, .5, 9, x, cells=900)]), 'nouveau')
        self.assertEqual(set(M.WORDS), set(M.COLOURS))
        self.assertEqual(M.pairs_of(['a', 'b', 'c']), [('a', 'a'), ('a', 'b'), ('a', 'c'), ('b', 'b'), ('b', 'c'), ('c', 'c')])
        self.assertEqual(len(M.pairs_of(['a', 'b', 'c'], False)), 3)
        html = M.page([dict(a='a', b='b', hote='a', rencontre='face', mot='passe')], dict(a='A', b='B'), M.mirrors().MEETINGS, 'T')
        self.assertIn(M.WORDS['passe'], html)
        K = M.mirrors()
        f = np.zeros((2, 32, 32, 32))
        f[:, 14:18, 14:18, 14:18] = 1.
        from primordial import tournoi as T
        e = T.entry_of('Y015')
        grown = (f, np.array([0., .9, .1]), 10.)
        u, _, info = K.build_mix(e, e, meeting='face', n=48, gap=20, bodies=(grown, grown))
        self.assertTrue(np.allclose(info['cap_a'], [0, .9, .1]) and np.allclose(info['cap_b'], [0, -.9, .1]))
        self.assertEqual(len(M.bodies_of(u.A, u.G, info['regle'])), 2)

    def test_kit_blend_to_a_ball(self):
        """1.25.7: the ball has the body's matter channel by channel, its spread, and no side to lean to; the blend
        keeps the matter; the tipping gap and its reading; a short real sweep where λ = 0 equals the plain body."""
        import tempfile
        import time
        import numpy as np
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        M = self.kit('fondu')
        rng = np.random.default_rng(3)
        A = np.zeros((2, 24, 24, 24))
        A[:, 20:24, 8:14, 8:12] = rng.random((2, 4, 6, 4))
        A[:, 0:3, 8:14, 8:12] = rng.random((2, 3, 6, 4))                 # a lopsided body across a face
        B = M.ball_like(A)
        self.assertTrue(np.allclose(B.sum(axis=(1, 2, 3)), A.sum(axis=(1, 2, 3))))
        T = B.sum(0)
        c = [int(round(x)) % 24 for x in __import__('primordial.app.regard', fromlist=['centre_of']).centre_of(A.sum(0))]
        R = np.roll(T, [12 - x for x in c], axis=(0, 1, 2))
        for ax in range(3):                                              # symmetric about its centre cell, every way
            self.assertTrue(np.allclose(np.roll(np.flip(R, axis=ax), 1, axis=ax), R))
        mix = M.blend(A, B, .3)
        self.assertTrue(np.allclose(mix.sum(axis=(1, 2, 3)), A.sum(axis=(1, 2, 3))))
        self.assertEqual(M.sweep(3), [0., .5, 1.])
        rs = [dict(lam=0., vitesse=6.), dict(lam=.5, vitesse=5.), dict(lam=.75, vitesse=4.6), dict(lam=1., vitesse=0.)]
        self.assertEqual(M.tip(rs), (.75, 1.))
        v = M.reading(rs)
        self.assertEqual((v['tip'], v['largeur'], v['soudain'], v['encore']), ((.75, 1.), .25, False, False))
        self.assertIsNone(M.tip([dict(lam=0., vitesse=6.), dict(lam=1., vitesse=5.)]))
        self.assertTrue(M.reading(rs + [dict(lam=.9, vitesse=1.), dict(lam=.95, vitesse=5.)])['encore'])
        self.assertIn('λ = 0.750', M.say(rs, 'x'))

        class Main(FakeWindow):
            def data_folder(self):
                return Path(tempfile.mkdtemp())
        w = M.make(Main())
        w.count.setValue(2)
        w.refine.setValue(0)
        w.warm.setValue(20)
        w.steps.setValue(100)
        w.toggle()
        t0 = time.time()
        while w.run_.isRunning() and time.time() - t0 < 200:
            app.processEvents()
            time.sleep(.05)
        self.assertIsNone(w.run_.error)
        self.assertEqual([r['lam'] for r in w.run_.results], [0., 1.])
        self.assertLess(max(r['derive'] for r in w.run_.results), 1e-9)
        self.assertTrue((w.run_.where / 'resultats.csv').exists())
        w.stop_all()

    def test_kit_birth_clock(self):
        """1.25.8: the spectrum does not see where the body is; the calm, take-off and settled speed of a made-up
        birth; a short real run from a glider's own ball."""
        import tempfile
        import time
        import numpy as np
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        M = self.kit('naissance')
        rng = np.random.default_rng(5)
        A = np.zeros((2, 16, 16, 16))
        A[:, 3:8, 4:9, 5:9] = rng.random((2, 5, 5, 4))
        moved = np.roll(A, (9, -3, 5), axis=(1, 2, 3))
        self.assertLess(M.shape_change(M.spectrum(A), M.spectrum(moved)), 1e-9)      # moved, not changed
        self.assertGreater(M.shape_change(M.spectrum(A), M.spectrum(A ** 2)), 1.)
        steps = list(range(5, 205, 5))
        shape = np.array([30., 12, 6, 4, 3, 2, 2.5, 3, 4, 6] + [8.] * 30)
        speed = np.array([.1] * 10 + [.3, .6, 1., 2., 3., 4., 5., 5.5] + [6.] * 22)
        c = M.clocks(steps, shape, speed)
        self.assertEqual((c['accalmie'], c['decollage'], c['vitesse_etablie'], c['voyage']), (30, 60, 85, True))
        still = M.clocks(steps, shape, speed * .01)
        self.assertEqual((still['decollage'], still['vitesse_etablie'], still['voyage']), (None, None, False))
        self.assertEqual(M.for_good([True, False, True, True], [1, 2, 3, 4]), 3)
        self.assertIsNone(M.for_good([True, True, False], [1, 2, 3]))

        class Main(FakeWindow):
            def data_folder(self):
                return Path(tempfile.mkdtemp())
        w = M.make(Main())
        for i in range(w.list.count()):
            w.list.item(i).setCheckState(Qt.CheckState.Checked if i == 0 else Qt.CheckState.Unchecked)
        w.steps.setValue(60)
        w.toggle()
        t0 = time.time()
        while w.run_.isRunning() and time.time() - t0 < 200:
            app.processEvents()
            time.sleep(.05)
        self.assertIsNone(w.run_.error)
        self.assertEqual(len(w.run_.results), 1)
        self.assertTrue((w.run_.where / 'naissances.csv').exists())
        w.tick()
        self.assertIn('<table', w.say.text())
        w.stop_all()

    def test_example_bodies_of_the_live_world(self):
        """Dev kit example 2 (1.25.6): a shell is hollow and a ball is not; a count is said once it holds; the job
        a live world would run gives its picture and its measures."""
        import numpy as np
        from primordial import chambres
        M = self.kit('corps_vivant')
        n = 48
        g = np.indices((n, n, n)).astype(float)
        r = np.sqrt(((g - 20) ** 2).sum(0))
        T = np.where((r > 5) & (r < 8), 1., 0.) + np.where(np.sqrt(((g - np.array([38, 38, 10])[:, None, None, None]) ** 2).sum(0)) < 5, 1., 0.)
        lab, found = M.bodies(T)
        self.assertEqual(sorted(b['hollow'] for b in found), [False, True])
        self.assertEqual(M.summary(found)['creux'], 1)
        h = M.Held(3)
        self.assertEqual([h.tell(x)[1] for x in (2, 3, 2, 3, 3, 3)], [2, 2, 2, 2, 2, 3])

        class World:
            tick = 12
            A = np.stack([T, T * 0, T * 0])

            def rgba(self, level, gamma, show):
                v = np.zeros((n, n, n, 4), np.uint8)
                v[..., 3] = (T * 200).astype(np.uint8)
                return v
        j = chambres.Job(M.ask_bodies(True))
        j.run(World())
        self.assertIsNone(j.error)
        self.assertEqual(j.result['mesures']['corps'], 2)
        self.assertLess(int(j.result['rgba'][38, 38, 10, 3]), 200)      # the solid ball faded: only the hollow one shows

    @unittest.skipUnless(MIRRORS.exists(), 'the dev kit is not in this download')
    def test_two_different_gliders_mixed(self):
        """1.25.3: A meets B in the host's world; the guest keeps its rule; matter is conserved; a body turned keeps
        its matter and points where asked; a count of bodies is said only once it holds."""
        import numpy as np
        from primordial import tournoi as T
        spec = importlib.util.spec_from_file_location('miroirs', MIRRORS)
        M = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(M)
        a, b = T.entry_of('Y015'), T.entry_of('Y140')
        f = np.zeros((2, 8, 8, 8))
        f[0, 1, 2, 3] = 1.
        g = M.turned(f, np.array([0., .9, .1]), 2, -1.)                  # heading +axis 1 -> -axis 2
        self.assertEqual(g.sum(), 1.)
        self.assertEqual(tuple(np.argwhere(g[0])[0]), (1, 3, 8 - 1 - 2))
        for host in ('a', 'b'):
            u, W, info = M.build_mix(a, b, host=host, meeting='croix', n=48, gap=20, warm=20)
            self.assertEqual(info['regle_invitee'], 'la sienne')
            m0 = M.measure_mix(u, info['regle'])
            self.assertAlmostEqual(m0['matiere'], 1400., places=6)
            self.assertAlmostEqual(m0['part_invite'] + m0['part_hote'], 1., places=5)
            self.assertGreater(m0['part_invite'], .3)
            for _ in range(5):
                u.step()
            self.assertAlmostEqual(M.measure_mix(u, info['regle'])['matiere'], 1400., places=6)
            v = M.colours_mix(u, info['regle'], 1.)
            self.assertEqual(v.shape, (48, 48, 48, 4))
        s = M.Steady(hold=3)
        said = [s.tell(n)[1] for n in (2, 2, 5, 2, 5, 5, 5, 5)]
        self.assertEqual(said, [2, 2, 2, 2, 2, 2, 5, 5])
        self.assertEqual(len(M.events_mix(dict(corps=2, part_invite=.4), dict(corps=1, part_invite=.6), 'B')), 2)

    @unittest.skipUnless(MIRRORS.exists(), 'the dev kit is not in this download')
    def test_the_mirrors_tab_opens(self):
        spec = importlib.util.spec_from_file_location('miroirs', MIRRORS)
        M = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(M)

        class Main(FakeWindow):
            def data_folder(self):
                from pathlib import Path as P
                import tempfile
                return P(tempfile.mkdtemp())

            def setting(self, k, d=None):
                return d
        w = M.make(Main())
        self.assertGreater(w.glider.count(), 10)                      # the catalogue and the leads in progress
        self.assertIsNone(w.second.itemData(0))                       # first choice: its exact reflection
        self.assertEqual(w.second.count(), w.glider.count() + 2)      # then the same gliders, after a separator
        self.assertFalse(w.meeting.isEnabled())
        w.second.setCurrentIndex(2)
        self.assertTrue(w.meeting.isEnabled() and w.host.isEnabled() and not w.thick.isEnabled())
        self.assertEqual(w.look.view(), 'especes')                    # whose rule, by default, in a mix
        self.assertEqual(w.running(), [])
        w.stop_all()                                                  # its viewer's drawing thread stops too
        self.assertFalse(w.look.drawer.isRunning())


if __name__ == '__main__':
    unittest.main()
