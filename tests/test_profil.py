"""1.26: the kept profile. The settings live outside the kit's folder and are taken over from an earlier kit the first
time; the tab Profile shows them, exports them and imports them back without removing anything."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')


class KeptSettings(unittest.TestCase):
    def setUp(self):
        from primordial import langues
        self.L = langues
        self.tmp = Path(tempfile.mkdtemp(prefix='profil_'))
        self.old = (langues.KIT, langues.BESIDE, langues.DEFAULT, langues.CONFIG, list(langues._LOOKED))
        os.environ['ATELIER_PROFIL'] = str(self.tmp / 'home')

    def tearDown(self):
        L = self.L
        L.KIT, L.BESIDE, L.DEFAULT, L.CONFIG = self.old[:4]
        L._LOOKED[:] = self.old[4]

    def kit(self, name, config=None):
        k = self.tmp / 'Downloads' / name / name
        (k / 'primordial').mkdir(parents=True)
        (k / 'primordial' / '__init__.py').write_text("VERSION = 'x'\n")
        if config is not None:
            (k / 'config.json').write_text(json.dumps(config))
        return k

    def use(self, kit):
        L = self.L
        L.KIT, L.BESIDE = kit, kit / 'config.json'
        L.DEFAULT = L.BESIDE if L.portable() else L.profile_home() / 'profil.json'
        L.CONFIG = L.DEFAULT
        L._LOOKED[:] = []

    def test_a_new_version_takes_the_settings_of_the_last_one(self):
        old = self.kit('Atelier_primordial_1.25.11', dict(langue='en', poste=dict(pseudo='old')))
        newer = self.kit('Atelier_primordial_1.25.12', dict(langue='fr', poste=dict(pseudo='seb', quetes_libre=True)))
        os.utime(old / 'config.json', (1, 1))
        new = self.kit('Atelier_primordial_1.26.0')
        self.use(new)
        self.assertEqual(self.L.CONFIG, self.tmp / 'home' / 'profil.json')            # outside the kit
        s = self.L.settings()
        self.assertEqual(s['poste']['pseudo'], 'seb')                                  # the newest earlier kit
        self.assertEqual(s['repris_de'], str(newer / 'config.json'))
        self.assertTrue((newer / 'config.json').exists())                              # copied, not moved
        self.L.save_settings(langue='en')
        self.assertFalse((new / 'config.json').exists())                               # nothing written in the kit
        self.use(self.kit('Atelier_primordial_1.26.1'))                                # the version after: same profile
        self.assertEqual(self.L.settings()['langue'], 'en')

    def test_portable_keeps_them_beside_the_kit(self):
        k = self.kit('Atelier_primordial_usb')
        (k / 'PORTABLE').write_text('')
        self.use(k)
        self.L.save_settings(langue='fr')
        self.assertTrue((k / 'config.json').exists())
        self.assertFalse((self.tmp / 'home' / 'profil.json').exists())


class ProfileTab(unittest.TestCase):
    def test_export_then_import_adds_and_removes_nothing(self):
        from PySide6.QtWidgets import QApplication
        QApplication.instance() or QApplication([])
        from primordial import langues
        from primordial.app import profil as P
        tmp = Path(tempfile.mkdtemp(prefix='profil_tab_'))
        old = langues.CONFIG
        try:
            class Main:
                def __init__(self, d, cfg):
                    self.d, self.cfg = d, cfg
                    self.settings = {}

                def data_folder(self):
                    return self.d

                def set_setting(self, k, v):
                    self.settings[k] = v
                    langues.save_settings(poste=self.settings)
            a = Main(tmp / 'a', tmp / 'a.json')
            langues.CONFIG = a.cfg
            (a.d / 'quetes').mkdir(parents=True)
            e = dict(quete='vitesse-1', kit='vitesse', niveau='facile', quand='2026-12-20T09:00:00', vu=['droit'], compte={}, note='', xp=21)
            (a.d / 'quetes' / 'journal.jsonl').write_text(json.dumps(e) + '\n')
            (a.d / 'planeurs_marques.json').write_text(json.dumps({'Y015': dict(nom='Thalia', favori=True, note='goes straight')}))
            tab = P.Profile(a)
            tab.nick.setText('seb')
            tab.set_nick()
            tab.fill()
            self.assertIn('Thalia', tab.marks.item(0).text())
            self.assertEqual(P.summary(a)['quetes'], 1)
            z = tab.export_(str(tmp / 'p.zip'))
            b = Main(tmp / 'b', tmp / 'b.json')
            langues.CONFIG = b.cfg
            (b.d / 'quetes').mkdir(parents=True)
            e2 = dict(e, quete='pouls-1', kit='pouls', quand='2026-12-19T09:00:00')
            (b.d / 'quetes' / 'journal.jsonl').write_text(json.dumps(e2) + '\n')
            (b.d / 'planeurs_marques.json').write_text(json.dumps({'Y015': dict(nom='Thalia', note='mine')}))
            langues.save_settings(dossier='/elsewhere', poste=dict(depart=['planeurs']))
            got = P.import_profile(b, z)
            self.assertEqual(got['quetes'], 1)
            self.assertEqual(len((b.d / 'quetes' / 'journal.jsonl').read_text().splitlines()), 2)
            m = json.loads((b.d / 'planeurs_marques.json').read_text())['Y015']
            self.assertEqual((m['note'], m['favori']), ('mine', True))                   # a note here is kept
            s = langues.settings()
            self.assertEqual(s['dossier'], '/elsewhere')                                 # a path of this computer
            self.assertEqual(s['poste']['pseudo'], 'seb')
            self.assertEqual(s['poste']['depart'], ['planeurs'])
            self.assertEqual(P.import_profile(b, z)['quetes'], 0)                         # twice: nothing more
        finally:
            langues.CONFIG = old


if __name__ == '__main__':
    unittest.main()
