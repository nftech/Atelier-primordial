"""Gliders and taxis: a body that goes straight is seen, one that trembles is not; why it moves."""
import unittest
from types import SimpleNamespace

import numpy as np

from primordial import corps, planeurs as PZ, univers3d as U


def ball(n, c, r):
    x = np.moveaxis(np.indices((n, n, n)).astype(float), 0, -1) - np.asarray(c, float)
    return ((x ** 2).sum(axis=-1) <= r * r).astype(float)


def walk(path, n=40, r=4, F=None, settings=None, every=20, window=200):
    pz = PZ.Planeurs(window=window)
    for t, c in enumerate(path):
        total = ball(n, c, r)
        lab = corps.label(total > corps.THR, (1, 1, 1))
        u = SimpleNamespace(tick=t * every, settings=settings or {}, F=F, H=None)
        pz.look(u, lab, {1: 'a'}, total, {'a': corps.centre_walls(lab == 1, (1, 1, 1))}, (1, 1, 1))
    return pz


class Gliders(unittest.TestCase):
    def test_a_straight_walker_is_found_and_a_trembler_is_not(self):
        straight = walk([(20, 10 + .5 * t, 20) for t in range(12)])          # 5.5 cells in 220 steps; radius about 4
        self.assertEqual(len(straight.found), 1)
        m = straight.found[0]
        self.assertTrue(m['avance'] and m['matiere_stable'])
        self.assertGreater(m['droit'], .95)
        self.assertEqual(m['pourquoi'], 'planeur')
        rng = np.random.default_rng(1)
        shaky = walk([(20 + rng.integers(-1, 2), 20 + rng.integers(-1, 2), 20 + rng.integers(-1, 2)) for _ in range(12)])
        self.assertEqual(shaky.found, [])
        slow = walk([(20, 18 + .1 * t, 20) for t in range(12)])            # 1.1 cells: under one radius
        self.assertEqual(slow.found, [])
        self.assertLess(slow.movers((40,) * 3)[0]['rayons_par_fenetre'], 1)

    def test_why_it_moves(self):
        n = 40
        F = np.broadcast_to(np.arange(n, dtype=float)[None, :, None], (n, n, n)).copy()   # food grows along axis 1
        toward = walk([(20, 10 + .5 * t, 20) for t in range(12)], F=F)
        self.assertEqual(toward.found[0]['pourquoi'], 'vers la nourriture')
        away = walk([(20, 30 - .5 * t, 20) for t in range(12)], F=F)
        self.assertEqual(away.found[0]['pourquoi'], 'fuit la nourriture')
        lit = walk([(20, 10 + .5 * t, 20) for t in range(12)],
                   settings=dict(lumiere=dict(fenetres=[dict(axe=1, cote=1, taille='grand')])))
        self.assertEqual(lit.found[0]['pourquoi'], 'vers la fenêtre')
        self.assertTrue(walk([(20, 10 + .5 * t, 20) for t in range(12)], settings=dict(gravite=dict(force=.1))).found[0]['forces'])

    def test_bodies_carry_the_detector(self):
        s = U.draw(np.random.default_rng(3))
        s.update(R=4., rate=0.)
        u = U.Universe(s, n=20)
        b = corps.Bodies(every=1)
        for _ in range(5):
            u.step()
            b.look(u)
        self.assertTrue(b.planeurs.paths)
        for m in b.planeurs.movers(u.G.shape, u.closed, least=2):
            self.assertIn('rayons_par_fenetre', m)


class Search(unittest.TestCase):
    def test_a_small_search_writes_its_trials_and_keeps_the_best(self):
        import json
        import tempfile
        from primordial import cherche_planeurs as CP
        old = dict(CP.TRIAL)
        CP.TRIAL.update(cote=16, pas=30, regard=5)
        try:
            starts = [('A', dict(U.draw(np.random.default_rng(3)), R=4.))]
            with tempfile.TemporaryDirectory() as d:
                seen = []
                folder = CP.search(d, 4, starts, seed=2, progress=lambda k, c, line, f: seen.append(line['score']))
                lines = (folder / 'essais.jsonl').read_text(encoding='utf-8').splitlines()
                self.assertEqual(len(lines), 4)
                self.assertEqual(json.loads(lines[0])['origine'], 'monde gardé')
                kept = sorted((folder / 'meilleurs').glob('*.json'))
                self.assertEqual(len(kept), 4)
                best = json.loads(kept[0].read_text(encoding='utf-8'))
                self.assertAlmostEqual(best['score'], max(seen), places=3)
                again = U.from_json(best['settings'])
                self.assertEqual(U.Universe(again, n=8).n, 8)
                self.assertNotEqual(CP.search(d, 1, starts), folder)          # a new folder: nothing written over
        finally:
            CP.TRIAL.clear()
            CP.TRIAL.update(old)

    def test_mutation_stays_in_range_and_a_trial_is_repeatable(self):
        from primordial import cherche_planeurs as CP
        s = dict(U.draw(np.random.default_rng(4)), R=4.)
        m = CP.mutate(s, np.random.default_rng(1), strength=3.)
        for key, (lo, hi) in U.RANGES.items():
            self.assertTrue(np.all(np.asarray(m[key]) >= lo - 1e-12) and np.all(np.asarray(m[key]) <= hi + 1e-12), key)
        self.assertFalse(np.array_equal(m['m'], s['m']))
        a = CP.trial(s, seed=5, n=16, steps=20, every=5)
        b = CP.trial(s, seed=5, n=16, steps=20, every=5)
        self.assertEqual(a[0], b[0])
        self.assertEqual(CP.score_of(None), 0.)


class SearchWindow(unittest.TestCase):
    def test_a_kept_world_joins_the_live_list_and_is_never_written_over(self):
        import json
        import tempfile
        from pathlib import Path
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        from primordial.app import vivant
        from primordial.app.planeurs import PlaneurSearch
        with tempfile.TemporaryDirectory() as d:
            w = PlaneurSearch(base=Path(d) / 'planeurs', found=Path(d) / 'trouves')
            self.assertFalse((Path(d) / 'planeurs').exists())               # nothing written before the search
            s = dict(U.draw(np.random.default_rng(3)), R=4.)
            w.best = [dict(name='Planeur ? 1 (x)', score=1.5, meilleur_corps=None, settings=U.to_json(s))]
            w.list.addItem('x')
            w.list.setCurrentRow(0)
            a, b = w.keep_world(), w.keep_world()
            self.assertNotEqual(a, b)
            self.assertEqual(len(vivant.found_worlds(Path(d) / 'trouves')), 2)
            name, again = vivant.found_worlds(Path(d) / 'trouves')[0]
            self.assertTrue(name.startswith('Trouvé'))
            self.assertEqual(U.Universe(again, n=8).n, 8)
            (Path(d) / 'trouves' / 'abime.json').write_text('{pas du json', encoding='utf-8')
            self.assertEqual(len(vivant.found_worlds(Path(d) / 'trouves')), 2)  # an unreadable file is skipped
            w.close()


if __name__ == '__main__':
    unittest.main()
