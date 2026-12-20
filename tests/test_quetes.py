"""1.25.12: the Quests tab: every quest names a kit of the dev kit, XP and levels, the log written, the text sent."""
import json
import os
import tempfile
import time
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

app = QApplication.instance() or QApplication([])
KITS = Path(__file__).resolve().parent.parent / 'devkit' / 'kits'


def pump(t):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(.02)


class Quests(unittest.TestCase):
    def test_the_quests_xp_and_the_text(self):
        from primordial.app import quetes as Q
        self.assertGreaterEqual(len(Q.QUESTS), 20)
        self.assertEqual(len({q['id'] for q in Q.QUESTS}), len(Q.QUESTS))
        if KITS.exists():
            for q in Q.QUESTS:
                self.assertTrue((KITS / q['kit'] / f"{q['kit']}.py").exists(), q['id'])
        self.assertEqual([Q.level_of(x)[0] for x in (0, 9, 10, 24, 25, 48, 82)], [1, 1, 2, 2, 3, 4, 5])   # an easy log scale
        self.assertEqual(Q.level_of(0)[2], 10)
        self.assertGreater(Q.level_of(10 ** 6)[0], 20)                  # no last level
        e = dict(vu=['a', 'b'], compte=dict(x=3), note='x' * 40)
        self.assertEqual(Q.xp_for(e, True), 10 + 10 + 2 + 5 + 5)
        self.assertEqual(Q.xp_for(dict(e, niveau='decouverte'), False), 20 + 2 + 5 + 5)
        qs = Q.all_quests()
        kits_with = {q['kit'] for q in Q.QUESTS}
        self.assertEqual({q['kit'] for q in qs if q['niveau'] == 'decouverte'} >= kits_with, True)    # a third for every kit
        for k in kits_with:
            mine = [q['niveau'] for q in qs if q['kit'] == k]
            self.assertEqual(mine[-1], 'decouverte')
            self.assertEqual(mine, sorted(mine, key=list(Q.TIERS).index))
        self.assertEqual(Q.xp_for(dict(vu=list('abcdefg')), False), 15)
        many = [dict(quete='q', quand='2026-12-20T08:00:00', vu=['a'], compte={}, note='n' * 200) for _ in range(200)]
        text = Q.crowd_text(many)
        self.assertLessEqual(len(text), 6000)
        self.assertIn('```atelier-quetes', text)
        self.assertIn('not results', text)

    def test_the_board_logs_a_quest_and_launches_one(self):
        from primordial import langues
        from primordial.app.poste import Poste
        from primordial.app.prises import kits
        tmp = tempfile.mkdtemp()
        langues.CONFIG = Path(tmp) / 'config.json'
        langues.save_settings(dossier=tmp)
        QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)
        w = Poste(force_cpu=True)
        try:
            b = w.open_tool('quetes')
            self.assertIsNone(b.setting_room())                         # asked once, at the first launch
            bench = w.bench()
            from primordial import boite as B
            from primordial.app import quetes as Q
            asked = []
            QMessageBox.question = staticmethod(lambda *a, **k: (asked.append(1), QMessageBox.StandardButton.Yes)[1])
            self.assertTrue(b.ask_room_once())
            self.assertTrue(b.ask_room_once())
            self.assertEqual(len(asked), 1)                             # once
            self.assertTrue(b.room.isChecked())
            live = w.live()
            pump(1.)
            done = Q.make_room(w)
            self.assertTrue(live.stepper.paused or not live.stepper.isRunning())
            del bench, B, done
            self.assertEqual(b.list.count(), len(b.quests))
            b.list.setCurrentRow(0)
            b.ticks['passent'].setChecked(True)
            b.counts['corps'].setValue(2)
            b.note.setPlainText('two bodies left, both travelling, after about 400 steps')
            e = b.keep()
            self.assertEqual(e['xp'], 10 + 10 + 1 + 5 + 5)
            line = json.loads((Path(w.data_folder()) / 'quetes' / 'journal.jsonl').read_text(encoding='utf-8').splitlines()[-1])
            self.assertEqual((line['quete'], line['vu'], line['compte']['corps']), ('miroirs-1', ['passent'], 2))
            self.assertIn('Level 3', b.level.text().replace('Niveau', 'Level'))      # 31 XP: already level 3
            self.assertEqual(b.keep()['xp'], 10)                        # the same quest again: no first-time bonus
            if 'masse' in kits():                                       # the all-in-one: a quest opens its kit, drawn
                i = next(i for i, q in enumerate(b.quests) if q['kit'] == 'masse')
                b.list.setCurrentRow(i)
                k = b.launch()
                self.assertIs(k, w.widgets['masse'])
                self.assertEqual(k.glider.currentData(), b.drawn['code'])
                self.assertIsInstance(b.drawn['reglages'], dict)
                before = k.steps.value()
                b.list.setCurrentRow(next(i for i, q in enumerate(b.quests) if q['id'] == 'masse-decouverte'))
                b.launch()
                self.assertEqual(k.steps.value(), min(k.steps.maximum(), before * 4))      # discovery: larger
                self.assertIn('pas', b.drawn['plus_grand'])
        finally:
            w.close()
            pump(.2)


if __name__ == '__main__':
    unittest.main()
