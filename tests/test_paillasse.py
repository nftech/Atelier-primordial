"""The workshop: dishes at their temperature, the printer, the pipette, the comparison table."""
import os
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np
from PySide6.QtWidgets import QApplication

from primordial import boite as B
from primordial.app import paillasse
from tests.test_boite import two_species

app = QApplication.instance() or QApplication([])


def pump(t):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(.01)


class Bench(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.bench = paillasse.Paillasse(Path(self.tmp.name) / 'boites', Path(self.tmp.name) / 'banque')
        self.addCleanup(self.bench.close)
        self.bench.show()

    def wait(self, test, limit=60):
        end = time.time() + limit
        while not test():
            self.assertLess(time.time(), end, 'trop long')
            for p in self.bench.panels:
                self.assertIsNone(p.runner.error)
            pump(.05)

    def test_a_dish_at_its_temperature_changed_while_it_runs(self):
        a, b = two_species()
        p = self.bench.add(B.compose([a], ['centre']), 'nu', 'pauvre', (), 313.15)
        self.assertEqual(p.degrees.value(), 40.)
        self.assertEqual(p.kelvin_label.text(), '313.15 K')
        self.wait(lambda: p.runner.tick >= 3)
        p.degrees.setValue(-10.)
        self.assertAlmostEqual(p.runner.kelvin, 263.15)
        t = p.runner.tick
        self.wait(lambda: p.runner.tick >= t + 3)
        self.assertLess(p.runner.drift, 1e-10)                # the bath's heat is counted
        folder = p.runner.folder
        self.bench.remove(p)
        rows = (folder / 'etude.csv').read_text(encoding='utf-8').splitlines()
        self.assertIn('temperature_K', rows[0])
        self.assertIn('313.15', rows[1])
        self.assertIn('263.15', rows[-1])
        self.assertIn('température : -10.0 °C (263.15 K)', (folder / 'evenements.txt').read_text(encoding='utf-8'))
        self.assertIn('en comptant le bain', (folder / 'bilan.txt').read_text(encoding='utf-8'))

    def test_the_printer_makes_a_pair_and_the_pipette_moves_matter_by_hand_only(self):
        a, b = two_species()
        one = self.bench.add(B.compose([a], ['centre']))
        two = self.bench.add(B.compose([b], ['centre']))
        pr = self.bench.show_printer()
        labels = [pr.organisms[0][0].itemText(i) for i in range(pr.organisms[0][0].count())]
        self.assertEqual(labels[:3], ['—', 'Boîte : Alpha rubra', 'Boîte : Beta viridis'])   # the dishes on the bench first
        self.assertTrue(all(t.startswith('Exemple : ') for t in labels[3:]))                  # then only the example bank (own bank empty)
        self.assertIsNone(pr.print_dish())                    # nothing chosen: said, not printed
        self.assertIn('Rien à imprimer', pr.said.text())
        pr.organisms[0][0].setCurrentIndex(1)
        pr.organisms[1][0].setCurrentIndex(2)
        pr.organisms[1][1].setCurrentIndex(pr.organisms[1][1].findData('centre'))
        self.assertIsNone(pr.print_dish())                    # two at the same place
        pr.organisms[0][1].setCurrentIndex(pr.organisms[0][1].findData('gauche'))
        pr.organisms[1][1].setCurrentIndex(pr.organisms[1][1].findData('droite'))
        pr.items[0][0].setCurrentIndex(1)                     # a rock
        pr.degrees.setValue(30.)
        pair = pr.print_dish()
        self.assertEqual(pair.dish['nom'], 'Alpha rubra + Beta viridis')
        self.assertEqual(pair.substrat.currentData(), 'imprime')
        self.assertAlmostEqual(pair.runner.kelvin, 303.15)
        self.assertEqual(pair.copy.count(), 3)                # copy without one or the other
        pr.close()
        self.wait(lambda: min(p.runner.tick for p in self.bench.panels) >= 2)
        self.bench.clicked(one)                               # the pipette is not in hand: nothing
        self.assertIsNone(self.bench._from)
        self.bench.pipette.setChecked(True)
        self.bench.clicked(one)
        self.bench.clicked(two)
        self.wait(lambda: not self.bench.pipette.isChecked())
        self.assertIn('déposée dans « Beta viridis »', self.bench.status.text())
        self.wait(lambda: any('déposée' in n for n in two.runner.notes))
        t = two.runner.tick
        self.wait(lambda: two.runner.tick >= t + 2)
        pump(.4)
        self.assertIn('Alpha rubra', two.facts.text())
        self.assertLess(one.runner.drift, 1e-10)              # the pipette's matter is counted on both sides
        self.assertLess(two.runner.drift, 1e-10)
        f1, f2 = one.runner.folder, two.runner.folder
        self.bench.close()
        self.assertIn('prélevée', (f1 / 'evenements.txt').read_text(encoding='utf-8'))
        self.assertIn('venue de « Alpha rubra »', (f2 / 'evenements.txt').read_text(encoding='utf-8'))
        self.assertIn('arrivees_par_pipette', (f2 / 'etude.csv').read_text(encoding='utf-8').splitlines()[0])

    def test_the_same_dish_three_times_at_once_each_its_own_folder(self):
        a, b = two_species()
        d = B.compose([a], ['centre'])
        panels = [self.bench.add(d, 'nu', 'sans', (), K) for K in (253.15, 293.15, 333.15)]
        self.wait(lambda: min(p.runner.tick for p in panels) >= 2)
        self.assertEqual(len({p.runner.folder for p in panels}), 3)

    def test_the_printer_puts_a_light_window_and_fungi(self):
        a, b = two_species()
        self.bench.add(B.compose([a], ['centre']))
        pr = self.bench.show_printer()
        pr.organisms[0][0].setCurrentIndex(1)
        self.assertTrue(pr.fungi.isChecked())                   # fungi on by default
        k = pr.items[0][0].findData('fenetre')
        pr.items[0][0].setCurrentIndex(k)
        pr.items[0][1].setCurrentIndex(pr.items[0][1].findData('centre'))
        self.assertIsNone(pr.print_dish())                      # a window in the middle: refused, said
        self.assertIn('face', pr.said.text())
        pr.items[0][1].setCurrentIndex(pr.items[0][1].findData('haut'))
        p = pr.print_dish()
        pr.close()
        self.assertIsNotNone(p)
        self.wait(lambda: p.runner.tick >= 4)
        pump(.4)
        self.assertIn('lumière reçue', p.facts.text())
        self.assertLess(p.runner.drift, 1e-10)                  # light in and heat out are counted
        folder = p.runner.folder
        self.bench.remove(p)
        self.assertIn('la lumière entrée', (folder / 'bilan.txt').read_text(encoding='utf-8'))

    def test_comparing_alone_and_paired_at_each_temperature(self):
        a, b = two_species()
        p = self.bench.add(B.compose([a, b], ['gauche', 'droite'], 'collés'), 'nu', 'pauvre')
        t = paillasse.Comparison(self.bench, p, kelvins=(273.15, 313.15), steps=5)
        self.addCleanup(t.close)
        end = time.time() + 120
        while t.timer.isActive():
            self.assertLess(time.time(), end)
            pump(.05)
        self.assertIsNone(t.work.error)
        self.assertEqual((t.table.rowCount(), t.table.columnCount()), (3, 2))
        self.assertEqual(t.table.horizontalHeaderItem(0).text(), '0 °C · 273.15 K')
        self.assertTrue(t.table.verticalHeaderItem(2).text().startswith('à deux : '))
        self.assertIn('%', t.table.item(0, 0).text())
        rows = (t.folder / 'comparaison.csv').read_text(encoding='utf-8').splitlines()
        self.assertEqual(len(rows), 7)
        self.assertTrue((t.folder / 'boite.npz').exists())


if __name__ == '__main__':
    unittest.main()
