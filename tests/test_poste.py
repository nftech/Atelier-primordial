"""The 1.25 window (poste.py): the tools as tabs in the order of the settings, the + menu, a tab pulled out and put
back, the running strip. The settings file and the data folder are temporary ones."""
import tempfile
import time
import unittest
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMessageBox, QWidget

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

    def test_many_processes_all_stay_in_sight(self):
        """1.25.3: the chips wrap over lines (three at most, then the strip scrolls); none is dropped or pushed out;
        what needs a look is counted; a dish's 3D button opens its 3D view (one button, and it works)."""
        from PySide6.QtWidgets import QApplication
        from primordial.app.poste import Poste, short
        self.assertEqual(len(short('Petri: Thalia indigans var. cyanescens in open space 12', 22)), 22)
        w = Poste(force_cpu=True)
        try:
            w.resize(1400, 800)
            w.show()
            fake = [('films', f'Film: a long name of a glider number {i}', 100 + i, 50., i % 5 == 0, (lambda: None), (lambda: None),
                     dict(progress=.5, state='interesting' if i % 7 == 0 else None)) for i in range(40)]
            w.running = lambda: fake
            for _ in range(3):
                w.refresh()
                QApplication.processEvents()
            rows = [r for r in w._rows if r.isVisibleTo(w.chip_box)]
            self.assertEqual(len(rows), 40)
            width = w.chip_box.width()
            self.assertTrue(all(r.geometry().right() <= width for r in rows))
            self.assertGreater(len({r.y() for r in rows}), 3)                       # wrapped over more than three lines
            line = rows[0].sizeHint().height()
            self.assertLessEqual(w.chip_scroll.height(), 3 * line + 2 * w.chips.gap)   # three in sight, the rest scrolls
            self.assertGreaterEqual(w.chip_box.minimumHeight(), w.chip_scroll.height())
            self.assertIn('40', w.strip_label.text())
            self.assertGreater(len(w.strip_label.text().splitlines()), 1)          # « n to look at », « n paused »
            self.assertIn('number 39', rows[39].chip.toolTip())                    # the whole text on hover

            class Bench:
                chosen, opened = None, None

                def choose(self, p):
                    self.chosen = p

                def view3d(self, p):
                    self.opened = p
                    return 'view'
            b = Bench()
            self.assertEqual(w.see_dish(b, 'dish'), 'view')
            self.assertEqual((b.chosen, b.opened), ('dish', 'dish'))
        finally:
            del w.running
            w.close()

    def test_keys_layout_and_the_wall_of_everything(self):
        """1.25.7: the keys 1 to 9 show the tabs (not while typing); ★ keeps the layout; the tool « See everything »
        gives each running thing a cell with its 3D picture and time-lapse, one in big when asked; a closed 3D window
        is only hidden."""
        import time
        import numpy as np
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication
        from primordial.app.poste import Poste
        w = Poste(force_cpu=True)
        try:
            w.resize(1300, 800)
            w.show()
            w.refresh()
            self.assertTrue(w.tabs.tabText(0).startswith('1 · ') and w.tabs.tabText(1).startswith('2 · '))
            from PySide6.QtCore import QEvent
            from PySide6.QtGui import QKeyEvent
            from PySide6.QtWidgets import QSpinBox
            w.isActiveWindow = lambda: True                                     # a test window is not always the active one
            key = lambda k: w.eventFilter(w, QKeyEvent(QEvent.Type.KeyPress, k, Qt.KeyboardModifier.NoModifier))
            self.assertTrue(key(Qt.Key.Key_2))
            self.assertEqual(w.tabs.currentIndex(), 1)
            self.assertTrue(key(Qt.Key.Key_1))
            self.assertEqual(w.tabs.currentIndex(), 0)
            box = QSpinBox(w)                                                   # typing a number is left alone
            box.show()
            box.setFocus()
            if QApplication.focusWidget() is box:
                self.assertFalse(key(Qt.Key.Key_2))
                self.assertEqual(w.tabs.currentIndex(), 0)
                ctrl = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_2, Qt.KeyboardModifier.ControlModifier)
                self.assertTrue(w.eventFilter(w, ctrl))                         # Ctrl+2 works from anywhere
                self.assertEqual(w.tabs.currentIndex(), 1)
                w.tabs.setCurrentIndex(0)
            box.deleteLater()
            w.setFocus()
            if w._live is not None:                                             # in the live world, 1 to 9 are its worlds
                w._live.setFocus()
                if QApplication.focusWidget() is w._live:
                    self.assertFalse(key(Qt.Key.Key_2))
            w.setFocus()
            del w.isActiveWindow
            wall = w.show_tool('mur')
            A = np.zeros((2, 24, 24, 24), np.float32)
            A[:, 8:14, 8:14, 8:14] = 1.
            ticks = [0]

            def grab():
                ticks[0] += 1
                return ticks[0], A
            real = w.running
            w.running = lambda: [('etudes', 'A made-up run', 5, 40., False, None, None, dict(grab=grab)),
                                 ('etudes', 'One without a picture', 5, 40., False, None, None, {})]
            wall.every = .05
            t0 = time.time()
            while time.time() - t0 < 30 and not (wall.cells and next(iter(wall.cells.values())).image is not None
                                                 and len(next(iter(wall.cells.values())).moments.items) >= 3):
                QApplication.processEvents()
                time.sleep(.05)
            self.assertEqual(list(wall.cells), ['etudes#1'])                    # only what offers a picture
            c = wall.cells['etudes#1']
            self.assertIsNotNone(c.image)
            self.assertGreaterEqual(len(c.moments.items), 3)                    # its time-lapse fills
            wall.focus('etudes#1')
            self.assertEqual((wall.focused, c.side > 300), ('etudes#1', True))
            wall.focus(None)
            self.assertEqual(c.side, 230)
            w.running = lambda: []
            wall._last_sync = 0
            wall.refresh()
            self.assertTrue(c.gone)                                             # stopped: kept, greyed, with its time-lapse
            del w.running
            self.assertEqual(real.__func__, type(w).running)
            w.move_beside(w.widgets['mur'])
            w.keep_layout()
            self.assertEqual(w.settings['a_cote'], ['mur'])
            self.assertIn('mur', w.settings['depart'])
            v = w.window3d('essai', 'a test', lambda: (1, A))
            v.close()
            self.assertFalse(v.closed)                                          # hidden, not torn down
            self.assertIs(w.window3d('essai', 'a test', lambda: (1, A)), v)
            self.assertTrue(v.isVisible())
        finally:
            w.close()
        self.assertFalse(wall.painter.isRunning())
        self.assertTrue(v.closed)

    def test_favourites_and_private_notes_on_gliders(self):
        """1.25.7: a glider can be starred and carry a private note (kept in the data folder); sending the note to the
        lab is a note or a plain issue, never a tournament entry."""
        import json
        import urllib.parse
        from PySide6.QtCore import Qt
        from primordial.app.poste import Poste
        w = Poste(force_cpu=True)
        try:
            g = w.widgets['planeurs']
            first = g.tree.topLevelItem(0).child(0)
            g.tree.setCurrentItem(first)
            what = first.data(0, Qt.ItemDataRole.UserRole)
            name = g.name_of_current()
            g.toggle_favourite()
            self.assertIn('★', g.tree.topLevelItem(0).text(0))                  # the favourites, first
            self.assertEqual(tuple(g.tree.topLevelItem(0).child(0).data(0, Qt.ItemDataRole.UserRole)), tuple(what))
            self.assertEqual(tuple(g.current_what()), tuple(what))                # the same one is still chosen
            g.set_note(what, name, 'it slows down after step 400')
            self.assertIn('slows down', g.note_shown.text())
            kept = json.loads((w.data_folder() / 'planeurs_marques.json').read_text(encoding='utf-8'))
            self.assertEqual(kept[g.key_of(what)]['note'], 'it slows down after step 400')
            self.assertTrue(kept[g.key_of(what)]['favori'])
            self.assertEqual(g.name_of_current(), name)                           # the marks are not part of its name
            url = urllib.parse.unquote(g.note_url(what, name, 'it slows down after step 400'))
            self.assertIn('not a tournament entry', url)
            self.assertNotIn('atelier-planeur', url)
            sent = ('jour', '2026-12-19', 748, 1, 'Lumiix purpurula')            # a body the lab registered: the note form
            url = urllib.parse.unquote(g.note_url(sent, 'Lumiix purpurula', 'a note'))
            self.assertIn('template=note.yml', url)
            self.assertIn('"corps": "0f5c4d9a5e09"', url)
            g.toggle_favourite()
            g.set_note(what, name, '')
            self.assertEqual(json.loads((w.data_folder() / 'planeurs_marques.json').read_text(encoding='utf-8')), {})
            self.assertNotIn('★', g.tree.topLevelItem(0).text(0))
        finally:
            w.close()

    def test_the_kits_tab_and_the_glider_socket(self):
        """1.25.9: the tab Kits opens (with or without kits in the download); « Ask a kit… » offers the kits that plug
        into a glider, for a glider of the catalogue."""
        from PySide6.QtCore import Qt
        from primordial.app import prises
        from primordial.app.poste import Poste, tools
        self.assertIn('kits', tools())
        w = Poste(force_cpu=True)
        try:
            hub = w.show_tool('kits') or w.widgets['kits']
            self.assertEqual(set(w.widgets['kits'].buttons), set(prises.kits()))
            g = w.widgets['planeurs']
            first = g.tree.topLevelItem(0).child(0)
            g.tree.setCurrentItem(first)
            menu = g.ask_kit()
            offered = prises.kits_for('planeur')
            if offered and first.data(0, Qt.ItemDataRole.UserRole)[0] == 'code':
                self.assertEqual(len(menu.actions()), len(offered))
                menu.close()
                key = offered[0][0]
                self.assertIs(prises.plug(w, key, ('planeur', first.data(0, Qt.ItemDataRole.UserRole)[1])), w.widgets[key])
            else:
                self.assertIsNone(menu)
            self.assertEqual(len(w.kit_actions('vivant')), len(prises.kits_for('monde')))    # the world socket, on a chip's menu
            del hub
        finally:
            w.close()

    def test_nothing_opens_elsewhere_everything_comes_onto_the_desk(self):
        """1.25.11: the windows older tools opened on their own come onto the desk as tabs, and leave it when closed;
        a 3D view lands beside, small, and is only hidden; the + menu puts a tool on the whole desk or beside; the
        strip shows what an older tool runs even when it does not say it itself."""
        import numpy as np
        from PySide6.QtCore import QThread
        from primordial.app import onglets
        from primordial.app.poste import Poste, threads_of
        w = Poste(force_cpu=True)
        try:
            w.resize(1400, 800)
            w.show()
            pump(.3)
            self.assertIs(onglets.host(), w)
            bench = w.bench()
            d = bench.show_map()
            self.assertIs(w.pane_of(d), w.side_tabs)                            # beside, at half
            self.assertFalse(d.isWindow())
            self.assertIn(d, w.docked)
            d.close()                                                           # its own close takes it off the desk
            pump(.3)
            self.assertIsNone(w.pane_of(d))
            self.assertNotIn(d, w.docked)
            p = bench.show_printer()
            w.close_tab(w.side_tabs.indexOf(p), w.side_tabs)                    # the tab's × as well
            self.assertIsNone(w.pane_of(p))
            A = np.zeros((2, 16, 16, 16), np.float32)
            A[:, 5:9, 5:9, 5:9] = 1.
            v = w.window3d('essai', 'a view', lambda: (1, A))
            self.assertIs(w.pane_of(v), w.side_tabs)                            # a 3D view: beside, small
            self.assertLess(w.panes.sizes()[1], w.panes.sizes()[0])
            w.close_tab(w.side_tabs.indexOf(v), w.side_tabs)
            self.assertFalse(v.closed)                                          # hidden, kept
            self.assertIs(w.window3d('essai', 'a view', lambda: (1, A)), v)
            self.assertIs(w.pane_of(v), w.side_tabs)
            w.set_place('moitie')
            w.fill_menu()
            names = [a.text() for a in w.menu.actions()]
            self.assertTrue(any('✓' in n or n for n in names))
            k = w.open_tool('mur', w.place())                                   # the + : beside, at half
            self.assertIs(w.pane_of(k), w.side_tabs)
            w.open_tool('mur', 'bureau')                                        # and back on the whole desk
            self.assertIs(w.pane_of(k), w.tabs)

            class Old(QWidget):
                pass

            class Busy(QThread):
                def __init__(self):
                    super().__init__()
                    self.stop = False

                def run(self):
                    while not self.stop:
                        self.msleep(20)
            old = Old()
            old.runner = Busy()
            old.runner.start()
            rows = threads_of(old, 'Old tool')
            self.assertEqual(len(rows), 1)
            rows[0][-1]['actions'][0][1]()                                      # its Stop
            self.assertTrue(old.runner.wait(3000))
        finally:
            w.close()
            pump(.3)
        self.assertIsNone(onglets.host())

    def test_a_bench_opened_before_the_live_world_reaches_it(self):
        """1.25.12: the Petri dish opened first (as at every start) gets the live world when it opens: its button for
        the pipette is there."""
        from primordial.app.poste import Poste
        w = Poste(force_cpu=True)
        try:
            b = w.bench()
            live = w.live()
            self.assertIs(b.live, live)
            self.assertFalse(b.live_button.isHidden())
        finally:
            w.close()

    def test_starts_with_gliders_dish_live_world_in_order(self):
        from primordial.app.poste import Poste, tools
        self.assertEqual(list(tools())[:3], ['planeurs', 'paillasse', 'vivant'])
        from primordial.app.poste import default_start
        import json
        kit = Path(__file__).resolve().parent.parent / 'primordial' / 'ajouts' / '_kit.json'     # a kit sets its own start
        start = json.loads(kit.read_text(encoding='utf-8'))['depart'] if kit.exists() else ['planeurs', 'lecteur', 'lanceur', 'paillasse', 'vivant']
        self.assertEqual(default_start(), start)
        self.assertIn('films', tools())
        self.assertIn('etudes', tools())
        w = Poste(force_cpu=True)
        try:
            pump(1)
            self.assertEqual(self.keys(w), start)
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
            chips = w.chip_widgets()
            states = [c.property('state') for c in chips if c is not None and c.property('state')]
            self.assertIn('interesting', states)
            self.assertTrue(any(c is not None and '3D' in c.text() for c in chips))
            g.look_at_spotted()
            self.assertIsNone(g.spotted)
            g.preview.stop()
        finally:
            w.close()
            pump(.5)

    def test_chip_menu_progress_and_video_from_the_strip(self):
        from primordial import films as F
        from primordial.app.poste import Poste
        langues.save_settings(poste=dict(depart=['planeurs'], dessin='cpu'))
        w = Poste(force_cpu=True)
        try:
            g = w.widgets['planeurs']
            g.preview.play(F.source_code('Y015'))
            end = time.time() + 60
            while time.time() < end and not g.preview.running():
                app.processEvents()
                time.sleep(.05)
            w.refresh()
            chips = w.chip_widgets()
            chip = [c for c in chips if c is not None and c.property('state') and 'Thalia' in c.text()][0]
            self.assertIsNotNone(chip.property('progress'))                    # the chip fills as the replay goes
            entry = [r for r in w.running() if 'Thalia' in r[1]][0]
            actions = dict(entry[7]['actions'])
            m = w.chip_menu(chip, entry[0], entry[6], entry[5], entry[7]['actions'], entry[4])
            self.assertGreaterEqual(len(m.actions()), 5)
            here = w.tabs.currentWidget()
            films = w.film([F.source_code('Y015')])                        # a video from the strip: it joins the strip
            self.assertIs(w.tabs.currentWidget(), here)                    # without leaving where one is
            films.queue_film([F.source_code('Y234')])                     # a second waits its turn
            self.assertEqual(len(films.queue), 1)
            labels = [r[1] for r in w.running()]
            self.assertTrue(any('Itheoma' in l for l in labels))
            films.queue.clear()
            films.stop_all()
            g.preview.stop()
            self.assertIn(tr_any('Faire une vidéo de ce planeur', 'Make a video of this glider'), actions)
        finally:
            w.close()
            pump(.5)

    def test_closing_the_live_world_keeps_the_dishes(self):
        from primordial.app.poste import Poste, chip_state
        self.assertEqual(chip_state(False, 9000, slow_ok=True), 'running')       # the viewer is slow on purpose
        langues.save_settings(poste=dict(depart=['planeurs', 'paillasse', 'vivant'], dessin='cpu'))
        w = Poste(force_cpu=True)
        try:
            pump(.5)
            w.bench().add_glider('Y015', 48)
            pump(1)
            w.close_tab(w.tabs.indexOf(w.widgets['vivant']))
            pump(1)
            r = w.bench().panels[0].runner
            t = r.tick
            pump(2)
            self.assertTrue(r.isRunning())
            self.assertGreater(r.tick, t)                                         # the dish goes on
            self.assertTrue(any('Petri' in x[1] for x in w.running()))
            w.show_tool('vivant')                                                 # and the live world comes back
            pump(1)
            self.assertIs(w.bench().panels[0].runner, r)
        finally:
            w.close()
            pump(.5)


def tr_any(*texts):
    from primordial.i18n import tr
    t = tr('lab.poste.menu_video', texts[0])
    return t


if __name__ == '__main__':
    unittest.main()
