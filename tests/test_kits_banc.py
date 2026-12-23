"""The kit bench and the nine kits built on it (1.25.9): their measures, their words, where they plug, and a short
real run confirmed at dt/2 and on the finer grid."""
import importlib.util
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np
from PySide6.QtWidgets import QApplication

app = QApplication.instance() or QApplication([])
KITS = Path(__file__).resolve().parent.parent / 'devkit' / 'kits'


def kit(name):
    spec = importlib.util.spec_from_file_location(name, KITS / name / f'{name}.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Main:
    def __init__(self):
        self.tmp = Path(tempfile.mkdtemp())

    def data_folder(self):
        return self.tmp

    def with_workers(self, t):
        pass


def finish(w, limit=300):
    t0 = time.time()
    while w.run_.isRunning() and time.time() - t0 < limit:
        app.processEvents()
        time.sleep(.05)
    w.tick()


@unittest.skipUnless(KITS.exists(), 'the dev kit is not in this download')
class Bench(unittest.TestCase):
    def test_the_measures_of_the_bench(self):
        from primordial.app import banc_kit as K
        rows = [[t, t / 10, 0, 0] for t in range(0, 205, 5)]
        self.assertAlmostEqual(K.speed(rows), 10.)
        self.assertTrue(K.travels(rows))
        self.assertTrue(np.allclose(K.heading(rows), [1, 0, 0]))
        self.assertFalse(K.travels([[t, 0, 0, 0] for t in range(0, 205, 5)]))
        self.assertAlmostEqual(K.angle(np.array([1., 0, 0]), np.array([0., 1, 0])), 90.)
        self.assertEqual(K.numbers('2, 0.5 x 2;1'), [.5, 1., 2.])
        A = np.zeros((2, 16, 16, 16))
        A[:, 14:16, 3:9, 5:8] = 1.
        A[:, 0:2, 3:9, 5:8] = 2.
        B = K.ball_like(A)
        self.assertTrue(np.allclose(B.sum(axis=(1, 2, 3)), A.sum(axis=(1, 2, 3))))
        moved = np.roll(A, (5, 3, -2), axis=(1, 2, 3))
        self.assertLess(K.shape_change(K.spectrum(A), K.spectrum(moved)), 1e-9)
        self.assertIn('<table', K.table([dict(a=True, b=None)], [('a', 'A'), ('b', 'B')]))

    def test_the_kits_say_where_they_plug_and_their_rules(self):
        from primordial.app import prises
        sockets = {}
        for d in sorted(p for p in KITS.iterdir() if p.is_dir() and not p.name.startswith('_')):
            m = kit(d.name)
            self.assertTrue({'key', 'nom', 'quoi', 'prise'} <= set(m.TOOL), d.name)
            self.assertIn(m.TOOL['prise'], ('planeur', 'monde', 'recette', 'essai'))
            sockets[d.name] = m.TOOL['prise']
            self.assertTrue((d / 'kit.json').exists() and list(d.glob('LISEZ_MOI_*.md')), d.name)
        self.assertEqual(len(sockets), 21)
        self.assertEqual((sockets['invite'], sockets['temoin'], sockets['dessin'], sockets['confirmer']), ('planeur', 'monde', 'recette', 'essai'))
        self.assertEqual(prises.rules_of(kit('blessure')), {'HEAL': .8})
        self.assertIn('TURN', prises.rules_of(kit('rencontres')))
        class Box:
            def __init__(self):
                self.at, self.filled = None, False

            def findData(self, key):
                return 2 if key == 'vivant' else -1

            def setCurrentIndex(self, i):
                self.at = i

        class Old:                                                      # a kit without take(): its box of worlds is used
            def __init__(self):
                self.source = Box()

            def fill_sources(self):
                self.source.filled = True

        class Window:
            widgets = dict(vieux=Old())

            def show_tool(self, key):
                return self.widgets[key]
        old = prises.plug(Window(), 'vieux', ('monde', 'vivant'))
        self.assertEqual((old.source.at, old.source.filled), (2, True))
        hub = prises.Hub(Main())                                        # no add-on in the plain kit: it says so, and opens
        self.assertEqual(hub.running(), [])

    def test_the_tree_stands_up_and_writes_its_run_file(self):
        S = kit('sapin')
        A, shape = S.paint(32)
        T = A.sum(axis=0)
        self.assertGreater(T[:, 16, 16].nonzero()[0].max(), 24)             # the star is at the top of the first axis
        self.assertGreater(shape[:10].sum(), shape[-12:].sum())             # and the wide tier at the bottom
        self.assertEqual(S.seed_of(' Noël '), S.seed_of('noël'))
        d = Path(tempfile.mkdtemp())
        how = dict(arbres=[['Noël\'s: tree/1', 'tirage:5']], cote=32, steps=6, every=2, temoin=True, atelier=True)
        rows = [fn(None, d) for _, fn in S.jobs(how)]
        self.assertEqual([r['temoin'] for r in rows], [False, True])
        u, _ = S.plant('tirage:5', 32)
        b, _ = S.plant('tirage:5', 32, ball=True)
        self.assertAlmostEqual(float(u.A.sum()), float(b.A.sum()), places=6)     # the control has the same matter
        from primordial import runs
        files = sorted(d.glob('*.atelier'))
        self.assertEqual(len(files), 2)
        self.assertEqual(runs.read_header(files[0])['steps'], [0, 2, 4, 6])

    def test_guest_alone_and_noise_baseline(self):
        I, N = kit('invite'), kit('temoin')
        rows = [dict(invite='a', hote='a', corps=1, voyage=True, vitesse=6., virage=0.), dict(invite='a', hote='b', corps=1, voyage=True, vitesse=1., virage=150.),
                dict(invite='b', hote='a', corps=0, voyage=False, vitesse=0., virage=None), dict(invite='b', hote='b', corps=1, voyage=False, vitesse=0., virage=0.)]
        g = I.grid(rows, ['a', 'b'])
        self.assertIn('150°', g)
        self.assertEqual(len(I.jobs(dict(codes=['Y015', 'Y140'], side=48, steps=10, warm=10))), 4)
        f = np.zeros((2, 32, 32, 32))
        f[:, 2:6, 2:6, 2:6] = 1.
        c = I.centred(f)
        self.assertEqual(float(c[0, 14:18, 14:18, 14:18].sum()), 64.)
        u, own = I.world_for('Y015', c, 'Y015', 48)
        self.assertTrue(own)
        self.assertAlmostEqual(float(u.A.sum()), 128.)
        rng = np.random.default_rng(1)
        A = rng.random((3, 16, 16, 16)) * (rng.random((16, 16, 16)) > .5)
        S = N.surrogate(A, np.random.default_rng(2))
        self.assertTrue(np.allclose(S.sum(axis=0), A.sum(axis=0)))       # the same matter in every cell
        self.assertFalse(np.allclose(S, A))
        v = N.reading(dict(membranes=5, organites=3), [dict(membranes=0, organites=2), dict(membranes=1, organites=4), dict(membranes=0, organites=3)])
        self.assertEqual((v['membranes']['ressort'], v['organites']['ressort']), (True, False))

    def test_a_kit_takes_a_lead_or_a_days_world_and_never_picks_another_glider(self):
        """1.25.11: what the Gliders tab plugs in reaches the kit as it is; a code a kit's own list lacks is added and
        chosen (it used to fall silently on the first glider)."""
        from primordial import tournoi as T
        from primordial.app import banc_kit as K, prises
        self.assertEqual(T.entry_of('P021')['depart']['graine'], T.entry_of('jour:2026-12-19:748')['depart']['graine'])
        self.assertEqual(K.code_of(('jour', '2026-12-19', 748, None, 'x')), 'jour:2026-12-19:748:1')
        self.assertEqual(K.code_of(('piste', 'P021')), 'P021')
        self.assertIsNone(K.code_of(None))
        main = Main()
        for name in ('masse', 'pouls', 'invite', 'naissance', 'fondu'):
            M = kit(name)
            w = M.make(main)

            class Window:
                widgets = {name: w}

                def show_tool(self, key):
                    return self.widgets[key]
            prises.plug(Window(), name, ('planeur', 'P021', 'Lumiix'))
            if getattr(w, 'glider', None) is not None:
                self.assertEqual(w.glider.currentData(), 'P021', name)
                self.assertIn('Lumiix', w.glider.currentText())
            else:
                self.assertEqual(K.ticked(w.list), ['P021'], name)
            w.stop_all()
        R = kit('miroirs').make(main)

        class Window2:
            widgets = dict(miroirs=R)

            def show_tool(self, key):
                return self.widgets[key]
        prises.plug(Window2(), 'miroirs', ('planeur', 'Y140'))
        self.assertEqual(R.glider.currentData(), ('code', 'Y140'))
        prises.plug(Window2(), 'miroirs', ('planeur', 'jour:2026-12-19:748:1', 'Lumiix'))
        self.assertEqual(R.glider.currentData()[:4], ('jour', '2026-12-19', 748, 1))
        R.stop_all()

    def test_heartbeat_nudge_wound_gas_tree_and_verdicts(self):
        P, C, B, G, F, T = kit('pouls'), kit('coup_de_pouce'), kit('blessure'), kit('gaz'), kit('confirmer'), kit('lignee')
        t = np.arange(400)
        period, strength = P.period_of(np.sin(2 * np.pi * t / 20) + 3, 2)
        self.assertEqual(period, 40)
        self.assertGreater(strength, .8)
        self.assertLess(P.period_of(np.random.default_rng(1).standard_normal(400))[1], .3)
        self.assertEqual(P.period_of([1.] * 50), (None, 0.))
        ball = np.zeros((2, 16, 16, 16))
        ball[:, 5:11, 5:11, 5:11] = 1.
        lean = C.nudged(ball, .5, (1, 0, 0))
        self.assertTrue(np.allclose(lean.sum(axis=(1, 2, 3)), ball.sum(axis=(1, 2, 3))))
        self.assertGreater(float(lean[0, 10].sum()), float(lean[0, 5].sum()))             # heavier where it was leaned
        self.assertEqual(C.reading([dict(poussee=.1, voyage=True, angle=178.), dict(poussee=.01, voyage=True, angle=180.), dict(poussee=.001, voyage=False, angle=None)]), (.01, 'contre'))
        self.assertTrue(np.allclose(B.direction([0, 2., 0], 'arriere'), [0, -1, 0]))
        self.assertAlmostEqual(float(np.dot(B.direction([0, 2., 0], 'cote'), [0, 1, 0])), 0.)
        cut = B.wounded(ball, .5, (1, 0, 0))
        self.assertAlmostEqual(float(cut.sum()) / float(ball.sum()), .5, places=1)
        self.assertEqual(float(cut[:, 8:11].sum()), 0.)                                 # the front half went
        rng = np.random.default_rng(3)
        self.assertAlmostEqual(float(G.turned(lean, rng).sum()), float(lean.sum()))
        pts = G.places(48, 6, 14, rng)
        self.assertEqual(len(pts), 6)
        self.assertGreaterEqual(min(np.linalg.norm((p - q + 24) % 48 - 24) for i, p in enumerate(pts) for q in pts[:i]), 14)
        A, placed = G.gas(ball, 48, 4, 14, 1)
        self.assertEqual(placed, 4)
        self.assertAlmostEqual(float(A.sum()), 4 * float(ball.sum()))
        self.assertEqual([F.verdict(True, a, b) for a, b in ((True, True), (False, True), (True, False), (False, False))], ['tient', 'temps', 'espace', 'artefact'])
        node = T.Node(None, 'mère')
        self.assertEqual([node.tell(n, 10 * i) for i, n in enumerate((1, 2, 2, 1, 2, 2, 2))], [False] * 6 + [True])
        child = T.Node(None, 'fille', node)
        node.children.append(child)
        node.split_at = 60
        self.assertIn('fille', T.tree_text([node, child]))
        self.assertEqual(child.gen, 1)

    def test_mass_limits_run_for_real_then_confirmed(self):
        """A short real run of Mass limits, then the same jobs at dt/2 and on the finer grid, each given its word."""
        M, F = kit('masse'), kit('confirmer')
        self.assertEqual(M.span([dict(matiere=.5, voyage=False), dict(matiere=1., voyage=True), dict(matiere=2., voyage=True)]), (1., 2.))
        main = Main()
        w = M.make(main)
        w.take(('planeur', 'Y140'))
        self.assertEqual(w.glider.currentData(), 'Y140')
        w.take(('planeur', 'Y015'))
        w.factors.setText('1')
        w.steps.setValue(100)
        w.toggle()
        finish(w)
        self.assertIsNone(w.run_.error)
        self.assertEqual(len(w.run_.rows), 1)
        self.assertEqual(len(w.running()), 0)
        w.stop_all()
        from primordial.app.prises import kits
        self.assertEqual(w.can_confirm(), 'confirmer' in kits())        # the button only where that kit is installed
        self.assertEqual(len(F.past_runs(main.tmp)), 1)
        c = F.make(main)
        self.assertEqual(c.past.count(), 1)
        c.toggle()
        finish(c)
        self.assertIsNone(c.run_.error)
        self.assertEqual([r['mode'] for r in c.run_.rows], ['half', 'fine'])
        v = F.verdicts(c.run_.rows, c.ref)
        self.assertEqual(len(v), 1)
        self.assertIn(list(v.values())[0][3], F.WORDS)
        self.assertIn('<table', c.say.text())
        c.stop_all()


if __name__ == '__main__':
    unittest.main()
