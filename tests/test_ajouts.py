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
        self.assertEqual(w.running(), [])
        w.stop_all()                                                  # its viewer's drawing thread stops too
        self.assertFalse(w.look.drawer.isRunning())


if __name__ == '__main__':
    unittest.main()
