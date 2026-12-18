"""The 1.25 window (poste.py): the tools as tabs in the order of the settings, the + menu, a tab pulled out and put
back, the running strip. The settings file and the data folder are temporary ones."""
import tempfile
import time
import unittest
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMessageBox

from primordial import langues

app = QApplication.instance() or QApplication([])


def pump(t):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(.02)


class Window(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = langues.CONFIG
        langues.CONFIG = Path(self.tmp.name) / 'config.json'
        langues.save_settings(dossier=self.tmp.name)
        self._question = QMessageBox.question
        QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)

    def tearDown(self):
        QMessageBox.question = self._question
        langues.CONFIG = self.old
        self.tmp.cleanup()

    def keys(self, w):
        return [getattr(w.tabs.widget(i), '_poste_key', None) for i in range(w.tabs.count())]

    def test_starts_with_gliders_dish_live_world_in_order(self):
        from primordial.app.poste import Poste, tools
        self.assertEqual(list(tools())[:3], ['planeurs', 'paillasse', 'vivant'])
        self.assertIn('films', tools())
        self.assertIn('etudes', tools())
        w = Poste(force_cpu=True)
        try:
            pump(1)
            self.assertEqual(self.keys(w), ['planeurs', 'paillasse', 'vivant'])
            self.assertIsInstance(w.running(), list)
        finally:
            w.close()
            pump(.5)

    def test_start_tools_follow_the_settings(self):
        from primordial.app.poste import Poste
        langues.save_settings(poste=dict(depart=['etudes', 'planeurs'], dessin='cpu'))
        w = Poste(force_cpu=True)
        try:
            pump(.5)
            self.assertEqual(self.keys(w), ['etudes', 'planeurs'])
        finally:
            w.close()
            pump(.5)

    def test_plus_menu_and_pull_out(self):
        from primordial.app.poste import Poste
        langues.save_settings(poste=dict(depart=['planeurs'], dessin='cpu'))
        w = Poste(force_cpu=True)
        try:
            pump(.5)
            w.open_tool('films')
            pump(.3)
            self.assertIn('films', self.keys(w))
            w.fill_menu()
            self.assertGreaterEqual(len(w.menu.actions()), 10)
            w.pull_out(w.tabs.indexOf(w.widgets['films']))
            pump(.3)
            self.assertNotIn('films', self.keys(w))
            self.assertIn('films', w.windows)
            w.windows['films'].close()
            pump(.3)
            self.assertIn('films', self.keys(w))
        finally:
            w.close()
            pump(.5)


if __name__ == '__main__':
    unittest.main()
