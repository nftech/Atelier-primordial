"""The Atelier's icon (1.22.0): on every window, and on a desktop shortcut only when asked."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from primordial import icone  # noqa: E402


class Icon(unittest.TestCase):

    def test_the_files(self):
        from PIL import Image
        self.assertEqual(Image.open(icone.PNG).size, (512, 512))
        sizes = Image.open(icone.ICO).info['sizes']
        self.assertTrue({(16, 16), (32, 32), (48, 48), (256, 256)} <= set(sizes))

    def test_every_window_gets_it(self):
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        icone.apply(app)
        self.assertFalse(app.windowIcon().isNull())

    def test_the_launcher_offers_the_shortcut(self):
        from PySide6.QtWidgets import QApplication
        QApplication.instance() or QApplication([])
        from primordial import accueil
        w = accueil.Launcher()
        try:
            names = [a.text() for a in w.menuBar().actions()[0].menu().actions()]
            self.assertTrue(any(('bureau' in n.lower() or 'desktop' in n.lower()) for n in names), names)
        finally:
            w.close()

    def test_windows_shortcut_paths_go_apart_from_the_script(self):
        argv, env = icone.windows_command()
        self.assertEqual(argv[:3], ['powershell', '-NoProfile', '-NonInteractive'])
        script = argv[-1]
        self.assertIn('CreateShortcut', script)
        self.assertNotIn(str(icone.KIT), script)               # no path inside the script
        self.assertTrue(Path(env['AP_TARGET']).name == 'Atelier primordial.cmd' and Path(env['AP_TARGET']).exists())
        self.assertTrue(Path(env['AP_ICON']).exists())

    @unittest.skipUnless(sys.platform.startswith('linux'), 'Linux only')
    def test_linux_shortcut_only_in_the_menu_folder_and_the_desktop(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            (home / 'Desktop').mkdir()
            made, why = icone.shortcut(home)
            self.assertIsNone(why)
            self.assertEqual(sorted(p.relative_to(home).as_posix() for p in made),
                             ['.local/share/applications/atelier-primordial.desktop', 'Desktop/atelier-primordial.desktop'])
            every = sorted(p.relative_to(home).as_posix() for p in home.rglob('*') if p.is_file())
            self.assertEqual(every, sorted(p.relative_to(home).as_posix() for p in made))   # nothing else written
            text = made[0].read_text(encoding='utf-8')
            self.assertIn('atelier-primordial.sh"', text)
            self.assertIn(f'Icon={icone.PNG}', text)
            self.assertTrue(os.access(made[0], os.X_OK))


if __name__ == '__main__':
    unittest.main()
