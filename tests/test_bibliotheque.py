"""The library (1.25.3): a card tells whether the species is already in your bank and how much it did in its world
(a proposed « mixing potential »); filters and an order use both. Reading only."""
import json
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')


def world(base, name, species):
    d = Path(base) / name
    d.mkdir(parents=True)
    import numpy as np
    from primordial import univers3d as U
    physics = U.to_json(U.draw(np.random.default_rng(1)))
    (d / 'reglages.json').write_text(json.dumps(dict(nom=name, cote=32, version='1.25.3', date='2026-12-19', reglages=physics)), encoding='utf-8')
    (d / 'especes.json').write_text(json.dumps(dict(pas=1000, parts_au_fil_du_temps=[], especes=[
        dict(numero=i, nom=n, genre=n.split()[0], epithete=n.split()[1], couleur=[200, 120, 60], P=[.5] * 9, Q=[.5] * 9,
             apogee=peak, part_finale=final, apparition=0, mutations_depuis_la_fondatrice=0, espece_parente=None, fondatrice=i)
        for i, (n, peak, final) in enumerate(species)])), encoding='utf-8')
    return d


class Library(unittest.TestCase):
    def test_potential_is_what_it_says(self):
        from primordial.app.bibliotheque import potential
        strong = potential(dict(apogee=.64, part_finale=.5), 6)
        self.assertEqual(strong, 80)                                   # sqrt(.64) = .8, still there, 5+ rivals
        self.assertEqual(potential(dict(apogee=.64, part_finale=0.), 6), 32)     # gone by the end: 40 %
        self.assertEqual(potential(dict(apogee=.64, part_finale=.5), 1), 16)     # alone in its world: a fifth
        self.assertEqual(potential(dict(apogee=None, part_finale=None), 3), 0)

    def test_cards_filters_and_order(self):
        from PySide6.QtWidgets import QApplication
        QApplication.instance() or QApplication([])
        from primordial import especes as E
        from primordial.app.bibliotheque import Bibliotheque, ROLE
        tmp = Path(tempfile.mkdtemp())
        base, bank = tmp / 'mondes', tmp / 'banque'
        w = world(base, 'monde_a', [('Alba prima', .7, .6), ('Brevis secunda', .2, 0.), ('Cara tertia', .1, .05),
                                    ('Dura quarta', .05, .02), ('Erra quinta', .03, .0)])
        facts, sp = E.load_world(w)
        E.keep(sp[2], w, bank)                                         # Cara is already kept
        lib = Bibliotheque(base, bank)
        try:
            cards = lambda: [lib.cards.item(i).data(ROLE)['nom'] for i in range(lib.cards.count())]
            self.assertEqual(len(cards()), 5)
            text = {lib.cards.item(i).data(ROLE)['nom']: lib.cards.item(i).text() for i in range(lib.cards.count())}
            self.assertTrue(text['Cara tertia'].startswith('★'))
            self.assertFalse(text['Alba prima'].startswith('★'))
            lib.order.setCurrentIndex(3)                               # by potential
            self.assertEqual(cards()[0], 'Alba prima')
            pick = lambda key: lib.only.setCurrentIndex([lib.only.itemData(i) for i in range(lib.only.count())].index(key))
            pick('kept')
            self.assertEqual(cards(), ['Cara tertia'])
            pick('new')
            self.assertNotIn('Cara tertia', cards())
            pick('try')
            self.assertEqual(cards(), ['Alba prima'])
            pick('there')
            self.assertEqual(sorted(cards()), ['Alba prima', 'Cara tertia', 'Dura quarta'])
            pick(None)
            lib.which.setCurrentIndex(1)                               # the bank's shelf: the kept one, with its potential
            self.assertEqual(cards(), ['Cara tertia'])
            self.assertIsNotNone(lib.cards.item(0).data(ROLE)['potentiel'])
        finally:
            lib.timer.stop()
            lib.close()


if __name__ == '__main__':
    unittest.main()
