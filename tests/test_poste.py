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
        from primordial.app.poste import default_start
        self.assertEqual(default_start(), ['planeurs', 'lanceur', 'paillasse', 'vivant'])
        self.assertIn('films', tools())
        self.assertIn('etudes', tools())
        w = Poste(force_cpu=True)
        try:
            pump(1)
            self.assertEqual(self.keys(w), ['planeurs', 'lanceur', 'paillasse', 'vivant'])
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

    def test_a_lead_opens_in_open_space_beside_the_list(self):
        from primordial.app.poste import Poste
        langues.save_settings(poste=dict(depart=['planeurs'], dessin='cpu'))
        w = Poste(force_cpu=True)
        try:
            pump(.5)
            g = w.widgets['planeurs']
            leads = [g.tree.topLevelItem(i) for i in range(g.tree.topLevelItemCount())][1]
            g.tree.setCurrentItem(leads.child(0))                  # the newest lead (a lead, not a catalogue code)
            g.open_selected()
            pump(1)
            self.assertEqual(g.say.text(), '')
            self.assertEqual(len(w.bench().panels), 1)
            self.assertIs(w.pane_of(w.widgets['paillasse']), w.side_tabs)   # beside the list, not behind it
            self.assertIs(w.pane_of(g), w.tabs)
            self.assertIs(w.tabs.currentWidget(), g)                          # the list stays in view
            r = w.bench().panels[0].runner                                    # it runs past its first saved path point
            end = time.time() + 120
            while time.time() < end and r.isRunning() and r.tick < 25 and not r.error:
                app.processEvents()
                time.sleep(.05)
            self.assertIsNone(r.error)
            self.assertGreaterEqual(r.tick, 25)
            w.move_beside(w.widgets['paillasse'])
            self.assertIs(w.pane_of(w.widgets['paillasse']), w.tabs)
            self.assertFalse(w.side_tabs.isVisibleTo(w))
            g.preview.stop()
        finally:
            w.close()
            pump(.5)

    def test_my_mined_worlds_are_kept_to_try(self):
        import json as J
        from primordial.app.poste import Poste
        for n, name, dist in ((740, 'Ithaites flavensis', .05), (347, 'Ithoia flavifera', 7.24)):
            d = Path(self.tmp.name) / 'tournoi' / 'jour_2026-12-19' / f'u001_w{n:03d}'
            d.mkdir(parents=True)
            (d / 'resultat.json').write_text(J.dumps(dict(date='2026-12-19', univers=1, numero=n, nom=name, distance=dist, voyage=False)), encoding='utf-8')
        langues.save_settings(poste=dict(depart=['planeurs'], dessin='cpu'))
        w = Poste(force_cpu=True)
        try:
            pump(.5)
            g = w.widgets['planeurs']
            tops = {g.tree.topLevelItem(i).text(0): g.tree.topLevelItem(i) for i in range(g.tree.topLevelItemCount())}
            mine = [t for k, t in tops.items() if 'mined' in k or 'minés' in k][0]
            self.assertEqual(sorted(mine.child(i).text(0) for i in range(mine.childCount())), ['Ithaites flavensis', 'Ithoia flavifera'])
            g.tree.setCurrentItem(mine.child(0))
            pump(.3)
            self.assertIsNotNone(g.preview.worker)
            g.open_selected()
            pump(1)
            self.assertEqual(g.say.text(), '')
            self.assertEqual(len(w.bench().panels), 1)
            g.preview.stop()
        finally:
            w.close()
            pump(.5)

    def test_strip_colours(self):
        from primordial.app.poste import STATE_COLOURS, chip_state, Poste
        self.assertEqual(chip_state(False, 80), 'running')
        self.assertEqual(chip_state(True, 80), 'paused')
        self.assertEqual(chip_state(False, 9000), 'warning')
        self.assertEqual(chip_state(True, 80, 'error'), 'error')
        self.assertEqual(chip_state(False, None, 'interesting'), 'interesting')
        self.assertEqual(len(set(STATE_COLOURS.values())), 5)
        langues.save_settings(poste=dict(depart=['planeurs'], dessin='cpu'))
        w = Poste(force_cpu=True)
        try:
            g = w.widgets['planeurs']
            g.spotted = dict(nom='Heloara aurantalis', distance=63.9, date='2026-12-18', numero=202, univers=1)
            w.refresh()
            chips = [w.chips.itemAt(i).widget() for i in range(w.chips.count())]
            states = [c.property('state') for c in chips if c is not None and c.property('state')]
            self.assertIn('interesting', states)
            self.assertTrue(any(c is not None and '3D' in c.text() for c in chips))
            g.look_at_spotted()
            self.assertIsNone(g.spotted)
            g.preview.stop()
        finally:
            w.close()
            pump(.5)


if __name__ == '__main__':
    unittest.main()
