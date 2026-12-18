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

    def test_the_window_finds_no_add_on_by_default(self):
        from primordial.app.poste import add_ons, tools
        self.assertEqual(add_ons(), {})
        self.assertNotIn('exemple', tools())


if __name__ == '__main__':
    unittest.main()
