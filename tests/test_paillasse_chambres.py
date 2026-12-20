"""The big bench (1.20.0): many dishes, copies and twins, points de reprise, the 5-minute memory and the full save,
the 3D view, and the two chambers."""
import json
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np
from PySide6.QtWidgets import QApplication

from primordial import boite as B, chambres as CH, etats
from primordial.app import paillasse
from tests.test_boite import two_species, world_with_a_body

app = QApplication.instance() or QApplication([])
paillasse.CPU_VIEW = True


def pump(t):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(.01)


class Core(unittest.TestCase):
    def test_a_dish_state_goes_on_exactly_or_with_another_chance(self):
        d = B.cut_out(world_with_a_body())
        u = B.make_world(d, 'nu', 'pauvre', seed=3)
        for _ in range(3):
            u.step()
        r = paillasse.Runner(d, 'nu', 'pauvre', (), None, 3)
        r.names = list(d['noms'])
        arrays, meta = r.snapshot(u, 'essai')
        self.assertEqual(meta['boite']['milieu'], 'pauvre')
        runs = []
        for reseed in (False, False, True):
            v = paillasse.Runner(d, 'nu', 'pauvre', (), None, 99, start=(arrays, meta), reseed=reseed).make()
            self.assertEqual(v.tick, u.tick)
            self.assertAlmostEqual(v.heat0, u.heat0)
            for _ in range(4):
                v.step()
            runs.append(v.A.copy())
        np.testing.assert_array_equal(runs[0], runs[1])          # the same chance: the same future
        dish = CH.dish_of_state(arrays, meta)
        self.assertEqual(len(dish['noms']), len(dish['P']))
        self.assertEqual(B.partners(dish)[0][1], B.partners(d)[0][1])

    def test_an_empty_dish_has_no_partners(self):
        d = dict(two_species()[0])
        d['A'] = np.zeros_like(d['A'])
        self.assertEqual(B.partners(d), [])


class BigBench(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.bench = paillasse.Paillasse(self.root / 'boites', self.root / 'banque')
        self.addCleanup(self.bench.close)
        self.bench.show()

    def wait(self, test, limit=60):
        end = time.time() + limit
        while not test():
            self.assertLess(time.time(), end, 'trop long')
            for p in self.bench.panels:
                self.assertIsNone(p.runner.error)
            pump(.05)

    def dish(self):
        a, b = two_species()
        return B.compose([a, b], ['gauche', 'droite'], 'collés')

    def test_tiles_choose_and_the_limit_is_48(self):
        self.assertEqual(paillasse.MOST, 48)
        one = self.bench.add(self.dish())
        two = self.bench.add(self.dish(), 'nu', 'riche')
        self.assertIs(self.bench.inspector.currentWidget(), two.controls)
        self.bench.clicked(one)                                  # no pipette in hand: the click chooses
        self.assertIs(self.bench.chosen, one)
        self.assertIs(self.bench.inspector.currentWidget(), one.controls)
        self.wait(lambda: min(p.runner.tick for p in self.bench.panels) >= 3)
        pump(.4)
        self.assertTrue(one.brief.text().startswith('pas '))
        self.assertIsNotNone(one.big.pixmap())
        self.bench.pause_all.setChecked(True)
        self.assertTrue(all(p.runner.paused for p in self.bench.panels))
        self.bench.pause_all.setChecked(False)
        self.bench.remove(one)
        self.assertIs(self.bench.chosen, two)

    def test_the_pipette_into_a_new_dish(self):
        """1.25.12: the pipette no longer needs a dish to put its sample in: « New dish » makes one, under the
        physics the sample came from, holding the sample alone."""
        one = self.bench.add(self.dish())
        self.wait(lambda: one.runner.tick >= 2)
        self.assertFalse(self.bench.to_new.isVisible())
        self.bench.pipette.setChecked(True)
        self.bench.clicked(one)                                  # where to take from
        self.assertTrue(self.bench.to_new.isVisible())
        self.assertIsNotNone(self.bench.into_new_dish())
        self.wait(lambda: len(self.bench.panels) == 2)
        new = self.bench.panels[1]
        self.assertEqual(new.dish['physique'], one.dish['physique'])
        self.assertGreater(float(new.dish['A'].sum()), 0)
        self.assertLess(float(new.dish['A'].sum()), float(one.dish['A'].sum()))
        self.assertFalse(self.bench.pipette.isChecked())
        self.wait(lambda: new.runner.tick >= 2)

    def test_copy_twin_checkpoint_and_reopen(self):
        p = self.bench.add(self.dish(), 'nu', 'pauvre', (), 303.15)
        self.wait(lambda: p.runner.tick >= 4)
        self.bench.copy_now(p)
        self.bench.copy_now(p, same_chance=True)
        self.wait(lambda: len(self.bench.panels) == 3)
        copy, twin = self.bench.panels[1:]
        self.assertIn('(copie)', copy.name())
        self.assertIn('(jumelle)', twin.name())
        self.assertTrue(copy.runner.reseed)
        self.assertFalse(twin.runner.reseed)
        self.assertAlmostEqual(twin.runner.kelvin, 303.15)
        self.assertFalse(twin.substrat.isEnabled())
        self.wait(lambda: twin.runner.tick >= p.runner.start_state[1]['pas'] + 2 if p.runner.start_state else twin.runner.tick >= 6)
        self.assertLess(twin.runner.drift, 1e-10)
        self.assertTrue((twin.runner.folder / 'depart.npz').exists())
        self.bench.checkpoint(p)
        self.wait(lambda: any(p.runner.folder.glob('etat_pas*.npz')))
        path = next(p.runner.folder.glob('etat_pas*.npz'))
        again = self.bench.reopen(path)
        self.assertIsNotNone(again)
        self.wait(lambda: again.runner.tick > 0)
        self.assertEqual(again.runner.substrat, 'nu')

    def test_five_minutes_and_everything_kept_with_a_manifest(self):
        p = self.bench.add(self.dish())
        self.wait(lambda: p.runner.tick >= 3 and len(p.runner.memory.items) >= 1)
        s = self.bench.save('5min')
        self.wait(lambda: s.done)
        data = CH.read_manifest(s.folder)
        names = [f['fichier'] for f in data['pieces'][0]['fichiers']]
        self.assertTrue(any('il_y_a_5_min' in n for n in names))
        self.assertTrue(any('maintenant' in n for n in names))
        for f in data['pieces'][0]['fichiers']:
            self.assertEqual(f['sha256'], CH.sha256(s.folder / f['fichier']))
        t = self.bench.save('tout')
        self.wait(lambda: t.done)
        self.assertNotEqual(t.folder, s.folder)
        names = [f['fichier'] for f in CH.read_manifest(t.folder)['pieces'][0]['fichiers']]
        self.assertTrue(any('_memoire_1_' in n for n in names))
        self.assertTrue(any(n.endswith('_boite.npz') for n in names))
        self.assertTrue(any(n.endswith('_suivi.csv') for n in names))
        u, meta = etats.restore(t.folder / next(n for n in names if 'maintenant' in n))
        self.assertEqual(meta['boite']['nom'], p.dish['nom'])

    def test_the_3d_view_follows_the_dish(self):
        p = self.bench.add(self.dish())
        v = self.bench.view3d(p)                            # 1.25.5: regard.Window3D, on the processor
        self.wait(lambda: v.look.drawn > 0)
        self.assertIn('pas', v.said.text())
        self.assertIsNone(v.look.error)
        self.assertIs(self.bench.view3d(p), v)
        v.close()                                           # 1.25.7: closing hides it, nothing is torn down
        self.assertFalse(v.isVisible() or v.closed)
        self.assertTrue(v.look.drawer.isRunning())
        w = self.bench.view3d(p)                            # asked again: the same window, shown again
        self.assertIs(w, v)
        self.assertTrue(v.isVisible())
        drawn = v.look.drawn
        self.wait(lambda: v.look.pictures.get('t', 0) >= 0 and v.job is None)
        v.end()                                             # for good
        self.assertTrue(v.closed)
        self.assertFalse(v.look.drawer.isRunning())
        self.assertIsNot(self.bench.view3d(p), v)
        self.assertGreaterEqual(drawn, 1)

    def test_sterilize_keep_a_crystal_and_lay_it_in_a_printed_dish(self):
        p = self.bench.add(self.dish(), 'nu', 'riche')
        self.wait(lambda: p.runner.tick >= 3)
        d = self.bench.show_sterilization([p])
        jobs = d.go()
        self.wait(lambda: all(j.done for _, b, k in jobs for j in (b, k)) and 'cases de roche' in d.said.text())
        t = p.runner.tick
        self.wait(lambda: p.runner.tick >= t + 3)
        self.assertLess(p.runner.drift, 1e-10)                   # rock leaves the count, and is counted leaving
        crystals = CH.list_crystals(self.bench.crystals)
        self.assertEqual(len(crystals), 1)
        self.assertTrue(any(d.folder.glob('etat_pas*.npz')))
        self.assertIn('stérilisée', (p.runner.folder / 'evenements.txt').read_text(encoding='utf-8'))
        pr = self.bench.show_printer()
        pr.organisms[0][0].setCurrentIndex(1)
        pr.crystal.setCurrentIndex(1)
        q = pr.print_dish()
        pr.close()
        self.assertIsNotNone(q)
        self.wait(lambda: q.runner.tick >= 2)
        self.assertLess(q.runner.drift, 1e-10)

    def test_contaminate_with_a_body_a_crystal_and_a_whole_world(self):
        a = self.bench.add(self.dish())
        b = self.bench.add(B.compose([two_species()[0]], ['centre']))
        self.wait(lambda: min(p.runner.tick for p in self.bench.panels) >= 2)
        c = self.bench.show_contamination([b])
        c.kind.setCurrentIndex(c.kind.findData('corps'))
        c.fill()
        c.source.setCurrentIndex(0)                              # the first open dish's body
        jobs = c.go()
        self.wait(lambda: all(j.done for _, j in jobs) and '+' in c.said.text())
        self.assertIn('contaminée', '\n'.join(b.runner.notes))
        c.kind.setCurrentIndex(c.kind.findData('monde'))
        c.fill()
        c.source.setCurrentIndex(0)                              # dish a, as it is now, mixed into b
        c.go()
        self.wait(lambda: 'monde' in c.said.text() and 'demandée' not in c.said.text() and 'État' not in c.said.text())
        self.assertIn('règle', c.said.text())
        t = b.runner.tick
        self.wait(lambda: b.runner.tick >= t + 2)
        self.assertLess(b.runner.drift, 1e-10)
        u = B.make_world(B.cut_out(world_with_a_body()))
        CH.sterilize(u)
        path = CH.save_crystal(CH.crystal_of(u, 'essai'), self.bench.crystals)
        c.kind.setCurrentIndex(c.kind.findData('cristal'))
        c.fill()
        c.add_file(path)
        c.go()
        self.wait(lambda: 'cristal essai :' in c.said.text())
        self.assertLess(b.runner.drift, 1e-10)
        c.close()


if __name__ == '__main__':
    unittest.main()


class LiveWorld(unittest.TestCase):
    """The live world: kept, sterilized, contaminated, copied to the bench, and its crystal for the next world."""
    def test_the_live_world_in_the_chambers(self):
        import os
        from primordial.app import vivant
        cpu = os.environ.get('QT_QPA_PLATFORM') == 'offscreen'
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        w = vivant.Live(force_cpu=cpu, n=24, folder=Path(tmp.name) / 'mondes')
        self.addCleanup(w.close)
        w.show()

        def until(test, limit=90):
            end = time.time() + limit
            while not test():
                self.assertLess(time.time(), end, 'trop long')
                self.assertIsNone(w.stepper.error)
                pump(.05)
        until(lambda: w.stepper.facts.get('tick', 0) >= 5 and len(w.stepper.memory.items) >= 1)
        s = w.save_states('5min')
        until(lambda: s.done)
        names = [f['fichier'] for f in CH.read_manifest(s.folder)['pieces'][0]['fichiers']]
        self.assertTrue(any('le_monde_vivant_il_y_a_5_min' in n for n in names))
        self.assertTrue(any('le_monde_vivant_maintenant' in n for n in names))
        w.copy_region(16)                                        # a cube around the cuts, to the bench
        until(lambda: getattr(w, 'bench', None) is not None and w.bench.panels)
        dish = w.bench.panels[0]
        self.assertTrue(dish.dish['source']['copie'])
        until(lambda: dish.runner.tick >= 2)
        w.bench.pipette.setChecked(True)                         # the pipette from the live world into the dish
        w.bench.live_button.click()
        w.bench.clicked(dish)
        until(lambda: not w.bench.pipette.isChecked())
        self.assertIn('le monde vivant', w.bench.status.text())
        d = w.show_sterilization()
        jobs = d.go()
        until(lambda: all(j.done for _, b, k in jobs for j in (b, k)) and 'cases de roche' in d.said.text())
        t = w.stepper.facts['tick']
        until(lambda: w.stepper.facts['tick'] >= t + 2)
        self.assertLess(w.stepper.facts['drift'], 1e-9)          # rock leaves the count, and is counted leaving
        crystals = CH.list_crystals(w.crystals_folder())
        self.assertEqual(len(crystals), 1)
        c = w.show_contamination()
        c.kind.setCurrentIndex(c.kind.findData('corps'))
        c.fill()
        c.go()
        until(lambda: '+' in c.said.text() or 'impossible' in c.said.text())
        self.assertNotIn('impossible', c.said.text())
        c.close()
        w.next_crystal = str(crystals[0][0])                     # the next world starts on the crystal
        w.start()
        until(lambda: w.stepper.facts.get('tick', 0) >= 2)
        self.assertTrue(w.stepper.crystal)


class Kingdoms(unittest.TestCase):
    """1.20.1: a world with only some kingdoms: its dishes ran no step, its points de reprise did not restart."""
    def test_a_dish_from_a_world_with_some_kingdoms_runs(self):
        from primordial import univers3d as U
        d = B.cut_out(world_with_a_body())
        d['physique'] = dict(d['physique'], regnes=['plante', 'mangeur'])
        u = B.make_world(d, 'complet', 'pauvre', 7)
        self.assertEqual(u.settings['regnes'], ['plante', 'mangeur'])
        follow = B.Suivi(u, d)
        for _ in range(3):
            u.step()
            follow.add(u)
        with tempfile.TemporaryDirectory() as tmp:
            path, _ = etats.save(u, Path(tmp) / 'etat.npz')
            v, meta = etats.restore(path)
            v.step()
            self.assertEqual(v.settings['regnes'], ['plante', 'mangeur'])
        s = U.from_json(dict(U.to_json(u.settings)))
        self.assertIsInstance(s['P'], np.ndarray)
        self.assertIsInstance(s['regnes'], list)
