"""The checker Atelier primordial.cmd runs: Python version and library minimums."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('verifier', HERE / 'outils' / 'verifier.py')
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)


class Checker(unittest.TestCase):
    def test_versions_are_compared_as_numbers(self):
        self.assertLess(verifier._numbers('2.5.5'), verifier._numbers('2.10.0'))
        self.assertEqual(verifier._numbers('6.12.1rc1'), (6, 12))

    def test_too_old_and_absent(self):
        with tempfile.TemporaryDirectory() as d:
            req = Path(d) / 'requirements.txt'
            req.write_text('# comment\nnumpy>=2.5.5\nPySide6_Essentials>=6.12.1  # note\nscipy\n', encoding='utf-8')
            have = {'numpy': '2.4.9', 'PySide6_Essentials': '6.12.1'}
            self.assertEqual(verifier.too_old(req, have.get), ['numpy 2.4.9 (il faut 2.5.5 ou plus)'])
            have['numpy'] = '2.5.5'
            self.assertEqual(verifier.too_old(req, have.get), [])
            self.assertEqual(verifier.too_old(req, {}.get), [])     # absent: reported by the import check, not here

    def test_the_lab_requirements_are_met_here(self):
        self.assertEqual(verifier.too_old(HERE / 'requirements.txt', verifier._installed), [])

    def test_the_video_part_is_added_once_and_never_stops_the_lab(self):
        self.assertEqual(verifier.addons_spec({'PySide6_Essentials': '6.12.1'}.get), 'PySide6_Addons==6.12.1')
        self.assertEqual(verifier.addons_spec({}.get), 'PySide6_Addons')
        calls = []

        class Done:
            returncode = 1

        def run(cmd, **kw):
            calls.append(cmd)
            return Done()
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / 'installation.log'
            self.assertEqual(verifier.film(log, root=d, video=lambda: True, run=run), 'deja')
            self.assertEqual(calls, [])
            self.assertEqual(verifier.film(log, root=d, video=lambda: False, run=run), 'echec')
            self.assertIn('pip', calls[0])
            self.assertTrue(any(str(x).startswith('PySide6_Addons') for x in calls[0]))
            self.assertTrue((Path(d) / verifier.TRIED).exists())
            n = len(calls)
            self.assertEqual(verifier.film(log, root=d, video=lambda: False, run=run), 'essaye')   # not at every launch
            self.assertEqual(len(calls), n)
        cmd = (HERE / 'Atelier primordial.cmd').read_bytes().decode('ascii')
        self.assertIn('--film', cmd)
        self.assertLess(cmd.index(':video'), cmd.index(':lancer'))
        self.assertNotIn('--system-site-packages', cmd)          # 1.18.1: the lab's own PySide6, never a broken one elsewhere
        self.assertIn('--journal', cmd)                            # a failed install shows the end of its log
        self.assertLess(cmd.index('--place'), cmd.index('%TIME% : pip'))  # 1.18.2: free space checked before pip
        self.assertGreater(verifier.free_space(HERE), 0)
        self.assertNotIn('Addons>=', (HERE / 'requirements.txt').read_text(encoding='utf-8').replace('# PySide6_Addons', ''))


if __name__ == '__main__':
    unittest.main()
