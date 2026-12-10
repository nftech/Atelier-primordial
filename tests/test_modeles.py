"""The models of other researchers, preloaded (1.22.0): each one passes the checker, the window runs them all."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / 'modeles'
EXPECTED = {'rouxel_lenia', 'lenia', 'asymptotic_lenia', 'flow_lenia', 'mace', 'gray_scott', 'metaordial'}


def tools():
    if str(FOLDER) not in sys.path:
        sys.path.insert(0, str(FOLDER))
    import check_model as CM
    return CM


class EveryModel(unittest.TestCase):
    def test_the_five_are_here_and_each_passes_the_checker(self):
        CM = tools()
        files = {p.stem: p for p in FOLDER.glob('*.py') if p.name not in ('compare.py', 'check_model.py')}
        self.assertTrue(EXPECTED <= set(files), set(files))
        for name in sorted(EXPECTED):
            with self.subTest(model=name):
                rep = CM.Report(quiet=True)
                card, cls_name = CM.read(files[name], rep)
                self.assertEqual(rep.failed, 0, rep.lines)
                self.assertTrue(card.get('link', '').startswith('https://'), 'each card links to its paper')
                mod = CM.load(files[name])
                self.assertTrue(CM.run_checks(mod, card, getattr(mod, cls_name), rep, 24, 40), rep.lines)
                self.assertEqual(rep.failed, 0, [l for l in rep.lines if l[1] == 'FAIL'])

    def test_a_file_outside_the_scope_is_read_and_never_imported(self):
        tools()
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from primordial.app.modeles import Entry
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / 'bad.py'
            bad.write_text('import os\nos.system("echo should never run")\nCARD = dict()\n', encoding='utf-8')
            e = Entry(bad)
            self.assertIsNone(e.cls)
            self.assertIsNone(e.module)
            self.assertTrue(any(r.startswith('A2') for r in e.refused), e.refused)


class TheWindow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_views_on_auto_off_in_1d_2d_3d_the_atelier_as_a_shadow_and_separate_windows(self):
        from primordial.app import modeles as M
        w = M.Models()
        stems = {p.entry.path.stem for p in w.panels}
        self.assertTrue(EXPECTED <= stems and 'univers3d' in stems, stems)                 # univers3d.py: Rouxel Lenia+
        atelier = next(p for p in w.panels if p.entry.atelier)
        lenia = next(p for p in w.panels if p.entry.path.stem == 'lenia')
        gray = next(p for p in w.panels if p.entry.path.stem == 'gray_scott')

        def views(p):
            return [(v, n, kind) for v, n, kind, _, _ in p.views]

        w.toggles.states = {1: 'on', 2: 'on', 3: 'on'}
        w.views_changed()
        self.assertEqual(views(lenia), [(1, 1, 'native'), (2, 2, 'native'), (3, 3, 'native')])
        self.assertEqual(views(atelier), [(1, 3, 'shadow'), (2, 3, 'shadow'), (3, 3, 'native')])
        self.assertEqual(views(gray)[-1], (3, None, 'absent'))                  # Gray-Scott is not offered in 3D
        w.toggles.states = {1: 'auto', 2: 'auto', 3: 'auto'}
        w.views_changed()
        self.assertEqual(views(atelier), [(3, 3, 'native')])                      # auto: no shadows
        self.assertEqual([v for v, _, _ in views(gray)], [1, 2])                  # auto: no empty box
        w.toggles.states = {1: 'off', 2: 'off', 3: 'on'}
        w.views_changed()
        for p in w.panels:
            p.advance()
            p.draw()
        self.assertEqual(lenia.runs[3].field().ndim, 3)
        self.assertEqual(atelier.runs[3].step_n, 1)                               # the same Atelier world through every change of view
        w.multi.setChecked(True)
        self.assertEqual(len(w.separate), len(w.panels) or len([e for e in w.entries if e.cls is not None]))
        w.multi.setChecked(False)
        self.assertEqual(w.separate, [])
        w.close()

    def test_a_body_goes_into_a_dish_of_the_same_model(self):
        import numpy as np
        from primordial.app import modeles as M
        flow = next(e for e in (M.Entry(p) for p in M.found()) if e.path.stem == 'flow_lenia')
        r = M.Run(flow, 1, 2, 48)
        r.advance(60)
        f = r.field()
        y, x = np.unravel_index(np.argmax(f), f.shape)
        body = M.body_at(f, (y, x))
        self.assertIsNotNone(body)
        self.assertTrue(r.faithful())
        dish = M.Run(flow, 1, 2, 0, start=body)
        before = dish.total()
        dish.advance(20)
        self.assertAlmostEqual(dish.total() / before, 1, places=10)               # Flow-Lenia keeps its matter in the dish too
        gray = next(e for e in (M.Entry(p) for p in M.found()) if e.path.stem == 'gray_scott')
        self.assertFalse(M.Run(gray, 1, 2, 32).faithful())                       # U and V: a dish would not hold it as it is


class Metaordial(unittest.TestCase):
    """The metaordial model: each published model is one of its settings, number for number (1.22.0)."""
    def test_each_operator_alone_is_its_model_exactly_in_1d_2d_3d(self):
        import importlib
        import numpy as np
        tools()
        import compare as C
        MO = importlib.import_module('metaordial')
        pairs = [('lenia', 'Lenia', 'lenia', (1, 2, 3)), ('asymptotic_lenia', 'AsymptoticLenia', 'asymptotic', (1, 2, 3)),
                 ('flow_lenia', 'FlowLenia', 'flow', (1, 2, 3)), ('mace', 'MaCE', 'mace', (1, 2, 3)),
                 ('rouxel_lenia', 'RouxelLenia', 'rouxel', (1, 2, 3)),
                 ('gray_scott', 'GrayScott', 'gray_scott', (1, 2))]
        for module, cls, switch, dims in pairs:
            M = getattr(importlib.import_module(module), cls)
            for d in dims:
                with self.subTest(model=module, dim=d):
                    start = C.first_world((96,) if d == 1 else (32, 32) if d == 2 else (14, 14, 14), 5)
                    a, b = M(start), MO.Metaordial(start, **dict(MO.ONLY, **{switch: 1}))
                    for _ in range(25):
                        a.step()
                        b.step()
                    self.assertTrue(np.array_equal(a.field(), b.field()))

    def test_rouxel_lenia_plus_module_is_the_sealed_engine_at_one_rule_and_one_channel(self):
        import importlib
        import numpy as np
        tools()
        import compare as C
        from primordial import univers3d as U
        from primordial.app import vivant
        R = importlib.import_module('rouxel_lenia')
        s = dict(vivant.presets()[0][1])
        one = dict(s, r=s['r'][:1], m=s['m'][:1], s=s['s'][:1], a=np.asarray(s['a'])[:1], b=np.asarray(s['b'])[:1],
                   w=np.asarray(s['w'])[:1], c0=np.array([0]), c1=np.array([0]), P=[[1.]], Q=[[1.]], theta=2.0, rate=0.,
                   crispr=None, murs=(0, 0, 0), seed=5, dt=.2)
        for key in ('echanges', 'terrain', 'lumiere', 'champignons', 'regnes', 'gravite', 'ebullition', 'moteur'):
            one.pop(key, None)
        n = 16
        u = U.Universe(one, n=n, channels=1)                      # the sealed engine, one rule, one channel
        start = C.first_world((n, n, n), 4)
        u.A[0], u.G[:] = start, 0
        m = R.RouxelLenia(start, khat=u.fK[0], likes=dict(mu=float(one['m'][0]), sigma=float(one['s'][0])))
        for _ in range(20):
            u.step()
            m.step()
        self.assertLess(float(np.abs(u.A[0] - m.a).max()), 1e-10)   # two FFT libraries: equal to rounding

    def test_the_parameters_reach_every_model_and_the_density_is_the_same_in_every_dimension(self):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication
        QApplication.instance() or QApplication([])
        import numpy as np
        from primordial.app import modeles as M
        entries = [M.Entry(p) for p in M.found()]
        opts = M.default_opts(entries)
        opts['scale'], opts['density'], opts['likes']['mu'] = 1.5, 0.2, 0.17
        opts['settings']['mace']['beta'] = 3.0
        mace = next(e for e in entries if e.path.stem == 'mace')
        r = M.Run(mace, 1, 2, 64, opts=opts)
        self.assertEqual((r.model.ring['radius'], r.model.likes['mu'], r.model.beta), (12.0, 0.17, 3.0))
        dense = dict(opts, scale=1.0)                                     # at scale 1.5, one ball already fills half a cube of 24
        for d, n in ((1, 512), (2, 64), (3, 24)):
            full = (M.start_world((n,) * d, 1, dense) > 0).mean()
            self.assertGreaterEqual(full, 0.2)
            self.assertLess(full, 0.45)
        default = M.default_opts(entries)
        tools()
        import compare as C
        self.assertTrue(np.array_equal(M.start_world((32, 32), 1, default), C.first_world((32, 32), 1)))   # the checker's start, by default
        cube = np.arange(27.0).reshape(3, 3, 3)
        self.assertTrue(np.array_equal(M.lower(cube, 2, 'cut'), cube[1]))                                # a cut keeps densities
        self.assertTrue(np.array_equal(M.lower(cube, 2, 'shadow'), cube.sum(0)))


class Benches(unittest.TestCase):
    """Petri dishes: Rouxel Lenia+ on its own bench, their models in 2D and 3D dishes, Chan's creatures (1.22.0)."""
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_chan_creatures_grow_in_2d_and_3d_dishes_in_his_lenia_and_in_flow_lenia(self):
        from primordial import lenia as L
        from primordial.app import modeles as M
        entries = [M.Entry(p) for p in M.found()]
        flow = next(e for e in entries if e.path.stem == 'flow_lenia')
        orbium, cube = L.find(2, 'O2u'), L.catalogue(3)[0]
        for creature in (orbium, cube):
            chan, flowing = M.chan_dish(creature), M.chan_dish(creature, flow, M.default_opts(entries))
            for _ in range(40):
                chan.step()
                flowing.step()
            self.assertEqual(chan.dim, creature.cells.ndim)
            self.assertGreater(chan.total() / chan.total0, 0.8)                 # his creature holds in his Lenia
            self.assertAlmostEqual(flowing.total() / flowing.total0, 1, places=10)   # Flow-Lenia keeps every bit of it
            self.assertEqual(flowing.model.ring['radius'], float(creature.R))   # with the creature's own settings
            self.assertEqual(flowing.model.likes, dict(mu=creature.m, sigma=creature.s))
        bench = M.DishBench(entries, M.default_opts(entries))
        bench.add(M.chan_dish(orbium))
        bench.tick()
        self.assertEqual(len(bench.tiles), 1)
        bench.close()

    def test_chan_creatures_are_playable_feed_and_destroy(self):
        import numpy as np
        from primordial import lenia as L
        from primordial.app import modeles as M
        entries = [M.Entry(p) for p in M.found()]
        mace = next(e for e in entries if e.path.stem == 'mace')
        for dish in (M.chan_dish(L.find(2, 'O2u')), M.chan_dish(L.find(2, 'O2u'), mace, M.default_opts(entries)),
                     M.chan_dish(L.catalogue(3)[0])):
            f = dish.field()
            centre = tuple(n // 2 for n in f.shape)
            m0 = dish.total()
            added = dish.touch(centre, 3, feed=True)
            self.assertGreater(added, 0)
            self.assertAlmostEqual(dish.total(), m0 + added, places=8)
            taken = dish.touch(centre, 3, feed=False)
            self.assertLess(taken, 0)
            self.assertEqual(float(np.asarray(dish.field())[centre]), 0.)
            dish.step()                                                         # it goes on after being played with
            self.assertTrue(np.isfinite(dish.field()).all())
            self.assertEqual((dish.fed, dish.destroyed), (1, 1))
        opts = M.default_opts(entries)
        tile2, tile3 = M.DishTile(M.chan_dish(L.find(2, 'O2u')), opts), M.DishTile(M.chan_dish(L.catalogue(3)[0]), opts)
        n2, n3 = tile2.dish.field().shape[0], tile3.dish.field().shape[0]
        self.assertEqual(tile2.point_at(.5, .5), (n2 // 2, n2 // 2))
        self.assertEqual(tile3.point_at((2 * n3 + 2 + n3 / 2) / (3 * n3 + 2), .5)[2], n3 // 2)   # the third cut: z is the middle
        self.assertIsNone(tile3.point_at(n3 / (3 * n3 + 2) + 1e-6, .5))                     # the line between two cuts
        tile2.play_at(.5, .5, False)
        self.assertEqual(tile2.dish.fed, 1)

    def test_a_body_of_rouxel_lenia_plus_goes_to_the_real_bench(self):
        import numpy as np
        from primordial.app import modeles as M
        r = M.Run(M.AtelierEntry(), 1, 3, 24)
        for _ in range(3):
            r.advance(1)
        f = r.field()
        point = [int(i) for i in np.unravel_index(np.argmax(f), f.shape)]
        msg = M.bench_body(r, point)
        self.assertTrue(M._BENCH and len(M._BENCH[0].panels) >= 1, msg)
        M._BENCH[0].close()

    def test_settings_change_while_the_world_runs(self):
        from primordial.app import modeles as M
        entries = [M.Entry(p) for p in M.found()]
        meta = next(e for e in entries if e.path.stem == 'metaordial')
        opts = M.default_opts(entries)
        r = M.Run(meta, 1, 2, 32, opts=opts)
        r.advance(3)
        panel = M.LiveSettings(meta, opts, lambda: [r])
        panel.set('flow', 0)
        panel.set('beta', 2.5)
        panel.set_shared('mu', 'likes', 0.16)
        self.assertEqual((r.model.flow, r.model.beta, r.model.likes['mu'], r.step_n), (0, 2.5, 0.16, 3))
        self.assertEqual(opts['settings']['metaordial']['flow'], 0)            # a restart keeps the choice
        r.advance(2)
        self.assertEqual(r.step_n, 5)


class DishSize(unittest.TestCase):
    """The size of a dish can be chosen, never smaller than its body needs: the way to jars (1.22.0)."""
    def test_the_bench_and_the_dish_bench_take_a_chosen_size(self):
        import numpy as np
        from primordial import boite as B, lenia as L
        from primordial.app import modeles as M
        dish = dict(physique=dict(R=10, r=[1.0]), A=np.zeros((2, 12, 12, 12)))
        auto = B.side_for(dish)
        try:
            B.CHOSEN_SIDE = 80
            self.assertEqual(B.side_for(dish), 80)
            B.CHOSEN_SIDE = 24
            self.assertEqual(B.side_for(dish), auto)                     # never smaller than the body needs
        finally:
            B.CHOSEN_SIDE = None
        self.assertEqual(B.side_for(dish), auto)
        orbium = L.find(2, 'O2u')
        self.assertEqual(M.chan_dish(orbium).field().shape, (64, 64))
        self.assertEqual(M.chan_dish(orbium, side=128).field().shape, (128, 128))
        self.assertEqual(M.chan_dish(orbium, side=16).field().shape, (64, 64))
