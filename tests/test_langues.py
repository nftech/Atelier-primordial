"""Language variants, IDs and Ctrl+C / Ctrl+V (1.22.0)."""
import ast
import json
import os
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANGS = ROOT / 'langs'


def code_ids():
    """Every literal ID given to tr() in the code."""
    out = {}
    for p in (ROOT / 'primordial').rglob('*.py'):
        for n in ast.walk(ast.parse(p.read_text(encoding='utf-8'))):
            if not isinstance(n, ast.Call):
                continue
            name = getattr(n.func, 'id', '') or getattr(n.func, 'attr', '')
            if name == 'tr' and len(n.args) == 2 and isinstance(n.args[0], ast.Constant):
                out[n.args[0].value] = (n.args[1].value if isinstance(n.args[1], ast.Constant) else None, p.name)
    return out


class Catalogue(unittest.TestCase):
    def test_every_id_in_the_code_is_in_the_catalogue_with_its_source(self):
        cat = json.loads((LANGS / 'catalogue.json').read_text(encoding='utf-8'))['ids']
        for key, (source, where) in code_ids().items():
            self.assertIn(key, cat, f'{key} ({where}) is not in langs/catalogue.json')
            self.assertEqual(cat[key]['source'], source, key)

    def test_english_and_french_cover_every_id(self):
        cat = json.loads((LANGS / 'catalogue.json').read_text(encoding='utf-8'))['ids']
        for tag in ('en', 'fr'):
            strings = json.loads((LANGS / tag / 'strings.json').read_text(encoding='utf-8'))
            self.assertEqual(sorted(set(cat) - set(strings)), [], tag)

    def test_every_translation_keeps_the_slots_of_its_source(self):
        from primordial.i18n import slots
        cat = json.loads((LANGS / 'catalogue.json').read_text(encoding='utf-8'))['ids']
        for d in LANGS.iterdir():
            if (d / 'strings.json').exists():
                for key, text in json.loads((d / 'strings.json').read_text(encoding='utf-8')).items():
                    self.assertEqual(slots(text), slots(cat[key]['source']), f'{d.name} {key}')

    def test_every_variant_is_well_formed(self):
        cat = json.loads((LANGS / 'catalogue.json').read_text(encoding='utf-8'))['ids']
        for d in LANGS.iterdir():
            if not (d / 'meta.json').exists():
                continue
            meta = json.loads((d / 'meta.json').read_text(encoding='utf-8'))
            self.assertEqual(meta['tag'], d.name)
            for k in ('name', 'language', 'method', 'parents', 'licence'):
                self.assertIn(k, meta, d.name)
            strings = json.loads((d / 'strings.json').read_text(encoding='utf-8'))
            self.assertEqual(sorted(set(strings) - set(cat)), [], f'{d.name}: IDs that do not exist')


class Fallback(unittest.TestCase):
    def setUp(self):
        from primordial import i18n
        self.i18n, self.old = i18n, os.environ.get('ATELIER_VARIANT')

    def tearDown(self):
        if self.old is None:
            os.environ.pop('ATELIER_VARIANT', None)
        else:
            os.environ['ATELIER_VARIANT'] = self.old
        self.i18n.reset()

    def use(self, tag):
        os.environ['ATELIER_VARIANT'] = tag
        self.i18n.reset()

    def test_a_variant_falls_back_along_its_parents_then_english_then_the_source(self):
        self.use('ja-x-chan-native')
        self.assertEqual(self.i18n.chain()[:3], ['ja-x-chan-native', 'ja-x-auto', 'en'])
        self.assertEqual(self.i18n.tr('lab.window.lancer_le_plan', '▶ Lancer le plan'), '▶ Run the plan')
        self.assertEqual(self.i18n.tr('lab.nothing.like_this', 'Rien de tel'), 'Rien de tel')

    def test_a_translation_with_wrong_slots_is_skipped(self):
        self.use('en')
        self.i18n.catalog('en')['lab.test.slots'] = 'Cube of {size} refused'
        self.assertEqual(self.i18n.tr('lab.test.slots', 'Cube de {n} refusé'), 'Cube de {n} refusé')

    def test_the_old_language_codes_still_work(self):
        self.use('de')
        self.assertEqual(self.i18n.chain()[0], 'de-x-auto')

    def test_the_text_shown_leads_back_to_its_id(self):
        self.use('en')
        self.i18n.tr('lab.window.lancer_le_plan', '▶ Lancer le plan')
        self.assertIn('lab.window.lancer_le_plan', self.i18n.ids_of('▶ Run the plan'))


class Copy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_ctrl_c_copies_the_id_the_world_and_the_details_and_ctrl_v_opens_the_world(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        from PySide6.QtWidgets import QApplication, QFormLayout, QPushButton, QSpinBox, QWidget
        from primordial import presse, univers3d as U
        from primordial.app.vivant import presets
        from primordial.i18n import tr
        presse.install(self.app)
        name, settings = presets()[0]

        class Win(QWidget):
            def __init__(self):
                super().__init__()
                self.name, self.u, self.got = name, U.Universe(settings, n=16), None
                self.u.step()
                form = QFormLayout(self)
                self.button = QPushButton(tr('lab.window.lancer_le_plan', '▶ Lancer le plan'))
                self.spin = QSpinBox()
                form.addRow(self.button)
                form.addRow(tr('lab.window.pas_a_calculer', 'Pas à calculer'), self.spin)

            def paste_world(self, world):
                self.got = world

        w = Win()
        w.show()
        QTest.mouseClick(w.button, Qt.MouseButton.LeftButton)
        w.activateWindow()                                               # another test's window may hold the focus
        w.button.setFocus()
        QApplication.processEvents()
        QTest.keyClick(w.button, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)
        d = json.loads(QApplication.clipboard().text())
        self.assertEqual(d['id'], 'lab.window.lancer_le_plan')
        self.assertEqual(d['file'], 'primordial/app/window.py')
        self.assertEqual(d['world']['tick'], 1)
        self.assertEqual(d['world']['seed'], settings['seed'])
        self.assertEqual(len(d['world']['sha256_A']), 64)
        QTest.mouseClick(w.spin, Qt.MouseButton.LeftButton)
        QTest.keyClick(w.spin, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
        self.assertEqual(QApplication.clipboard().text(), 'lab.window.pas_a_calculer')
        QApplication.clipboard().setText(json.dumps(d))
        QTest.mouseClick(w.button, Qt.MouseButton.LeftButton)
        QTest.keyClick(w.button, Qt.Key.Key_V, Qt.KeyboardModifier.ControlModifier)
        self.assertIsNotNone(w.got)
        again = U.Universe(U.from_json(w.got['settings']), n=16)
        again.step()
        self.assertTrue((again.A == w.u.A).all())
        w.close()


if __name__ == '__main__':
    unittest.main()


class Welcome(unittest.TestCase):
    """The first launch asks the language and a name, once (1.22.0)."""
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        import tempfile
        from primordial import i18n, langues
        self.i18n, self.langues = i18n, langues
        self.old_env, self.old_config = os.environ.pop('ATELIER_VARIANT', None), langues.CONFIG
        self.tmp = tempfile.TemporaryDirectory()
        langues.CONFIG = Path(self.tmp.name) / 'config.json'

    def tearDown(self):
        self.langues.CONFIG = self.old_config
        if self.old_env is not None:
            os.environ['ATELIER_VARIANT'] = self.old_env
        self.i18n.reset()
        self.tmp.cleanup()

    def test_the_first_launch_asks_once_shows_each_language_as_chosen_and_keeps_the_choice(self):
        from primordial import bienvenue
        self.assertTrue(bienvenue.needed())
        w = bienvenue.Welcome()
        w.lang.setCurrentIndex(w.lang.findData('en'))
        self.assertEqual(w.go.text(), 'Start')
        self.assertIn('Nothing here is declared alive', w.w['lead'].text())
        w.lang.setCurrentIndex(w.lang.findData('fr'))
        self.assertEqual(w.go.text(), 'Commencer')
        w.lang.setCurrentIndex(w.lang.findData('en'))
        w.name.setText('  Ana  ')
        w.save()
        s = self.langues.settings()
        self.assertEqual((s['variante'], s['langue'], s['nom'], s['bienvenue']), ('en', 'en', 'Ana', 1))
        self.assertFalse(bienvenue.needed())
        self.assertEqual(self.i18n.tr('lab.bienvenue.commencer', 'Commencer'), 'Start')

    def test_it_does_not_open_when_a_language_is_already_chosen(self):
        from primordial import bienvenue
        self.langues.save_settings(variante='fr')
        self.assertFalse(bienvenue.needed())
        os.environ['ATELIER_VARIANT'] = 'en'
        self.langues.CONFIG.unlink()
        self.assertFalse(bienvenue.needed())


class ScreenSentences(unittest.TestCase):
    """The engine's sentences, rebuilt for the screen: in French, word for word the engine's (1.22.0)."""
    def setUp(self):
        from primordial import i18n
        self.i18n, self.old = i18n, os.environ.get('ATELIER_VARIANT')
        os.environ['ATELIER_VARIANT'] = 'fr'
        i18n.reset()

    def tearDown(self):
        if self.old is None:
            os.environ.pop('ATELIER_VARIANT', None)
        else:
            os.environ['ATELIER_VARIANT'] = self.old
        self.i18n.reset()

    def test_divisions_crispr_and_events_read_as_the_engine_writes_them(self):
        from types import SimpleNamespace as NS
        from primordial import corps, immunite
        from primordial.app import vivant
        for d in (dict(divisions=0, rejoined=0, lasting_rejoined=0, lasting=0, lasting_lost=0, lost=0, apart=[]),
                  dict(divisions=9, rejoined=4, lasting_rejoined=1, lasting=3, lasting_lost=1, lost=2, apart=[5, 12, 400]),
                  dict(divisions=2, rejoined=0, lasting_rejoined=0, lasting=0, lasting_lost=0, lost=0, apart=[])):
            b = NS(durable=300, **d)
            self.assertEqual(vivant.divisions_screen(vivant.divisions_parts(b)), corps.Bodies.summary(b))
        for cas in ([True, False, True], []):
            im = NS(cas=cas, counts=dict(espaceurs=3, coupes=7, perte=2, ajout=4, modele=1, cases=55))
            c = dict(counts=im.counts, carriers=int(sum(cas)), total=len(cas))
            self.assertEqual(vivant.crispr_screen(c), immunite.Immunity.summary(im))
        for ev in (dict(quoi='espaceur', par=3, cible=8, guide='ACGU'),
                   dict(quoi='coupe', par=3, cible=8, guide='ACGU', reparation='ajout', cases=12, matiere=3.25, nouvelle=41),
                   dict(quoi='coupe', par=1, cible=2, guide='GG', reparation='perte', cases=4, matiere=.5)):
            self.assertEqual(vivant.crispr_event_screen(ev), immunite.text(ev))
