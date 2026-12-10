"""Study 4's tools: lineages, measures, the exact paired test, and the whole pipeline on a tiny world."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from primordial import etude_crispr as E


class Tools(unittest.TestCase):
    def test_lineages_follow_parents_back(self):
        self.assertEqual(E.lineages([-1, -1, 0, 2, 1]).tolist(), [0, 1, 0, 0, 1])

    def test_exact_sign_flip(self):
        self.assertAlmostEqual(E.sign_flip([1, 2, 3, 4, 5]), 2 / 32)            # all one way: the two extreme flips
        self.assertEqual(E.sign_flip([1, -1, 1, -1]), 1.)
        self.assertGreater(E.sign_flip([.1, -2, .3, .2]), .5)

    def test_measures_of_a_made_up_series(self):
        ticks = np.arange(0, E.STEPS + 1, E.SAMPLE)
        S = np.zeros((len(ticks), 3))
        S[:, 0], S[:, 1], S[:, 2] = .6, .395, .005                             # rule 2 is below 1 %, a child of rule 0
        z = dict(ticks=ticks, shares=S, parent=np.array([-1, -1, 0]), btick=np.arange(0, E.STEPS + 1, E.LOOK),
                 bodies=np.full(len(np.arange(0, E.STEPS + 1, E.LOOK)), 3), lasting=np.array([0, 1]), rejoined=np.array([0, 2]),
                 divisions=np.array([0, 4]), drift=np.float64(1e-15))
        m = E.measures(z)
        self.assertEqual((m['lignees'], m['regles'], m['changements_de_tete'], m['corps']), (2., 2., 0, 3.))
        self.assertAlmostEqual(m['dominance'], .605)
        self.assertEqual((m['durables'], m['confirmees'], m['rejointes'], m['regles_apparues']), (1, 4, 2, 3))

    def test_the_whole_pipeline_on_tiny_worlds(self):
        keep = E.SIZE, E.STEPS, E.PHYSICS, E.SEEDS_PER_PHYSICS
        E.SIZE, E.STEPS, E.PHYSICS, E.SEEDS_PER_PHYSICS = 16, 40, [7, 0], 1
        try:
            with tempfile.TemporaryDirectory() as tmp:
                f = Path(tmp) / 'etude'
                E.plan(f)
                import hashlib
                sha = hashlib.sha256((f / 'sealed' / 'cle.json').read_bytes()).hexdigest()
                E.run(f)
                E.run(f)                                                         # done codes are skipped
                self.assertEqual(len(list((f / 'runs').iterdir())), 4)
                self.assertEqual(len(list((f / 'sealed').glob('*_crispr.json'))), 2)
                for code in (f / 'codes.txt').read_text().split():              # nothing in runs/ names the condition
                    self.assertEqual([p.name for p in (f / 'runs' / code).iterdir()], ['serie.npz'])
                E.measure(f)
                r = E.unblind(f, sha)
                self.assertEqual(r['paires'], 2)
                self.assertIn('lignees', r['mesures'])
                with self.assertRaises(SystemExit):
                    E.unblind(f, '0' * 64)
                for v in json.loads((f / 'mesures.json').read_text()).values():
                    self.assertLess(v['ecart'], 1e-11)
        finally:
            E.SIZE, E.STEPS, E.PHYSICS, E.SEEDS_PER_PHYSICS = keep


if __name__ == '__main__':
    unittest.main()
