"""The replication of the two candidates: same worlds as the search, small batches never written over, a verdict."""
import tempfile
import unittest
from pathlib import Path

import numpy as np

from primordial import cherche_planeurs as CP, replication as RP, univers3d as U


class Replication(unittest.TestCase):
    def test_a_scenario_is_the_search_world_and_batches_add_up(self):
        from primordial.app import vivant
        names = [n for n, _ in vivant.scenarios()]
        self.assertEqual(len(names), 2)
        name, s = RP.load('candidat_lagune')
        a = CP.world(s, 16, 7919 * 4 + 1)
        b = U.Universe(dict(dict(vivant.scenarios())[names[1]], seed=7919 * 4 + 1), n=16)
        np.testing.assert_array_equal(a.A, b.A)
        self.assertEqual(b.closed, (0, 0, 0))
        self.assertFalse(b.settings.get('gravite'))
        old = (RP.WARM, RP.WINDOW, RP.LOOK)
        RP.WARM, RP.WINDOW, RP.LOOK = 5, 10, 5
        try:
            with tempfile.TemporaryDirectory() as d:
                first = RP.run_batch(d, size=2)
                second = RP.run_batch(d, size=2)
                self.assertNotEqual(first, second)
                rows = RP.read(d)
                self.assertEqual([(r['candidat'], r['graine']) for r in rows],
                                 [('candidat_essaim', 3), ('candidat_essaim', 4), ('candidat_essaim', 5), ('candidat_essaim', 6)])
                v = RP.verdict(d)
                self.assertIn('en cours', v['candidat_essaim'][2])
                self.assertEqual(v['candidat_lagune'][0], 0)
        finally:
            RP.WARM, RP.WINDOW, RP.LOOK = old

    def test_the_drift_witness_reads_a_moved_world(self):
        n = 20
        total = np.zeros((n, n, n))
        total[2:5, 2:5, 18:20] = 1.
        total[2:5, 2:5, 0:1] = 1.                                  # across the open wall
        c = RP.centre(total)
        self.assertTrue(c[2] > 18.5 or c[2] < .5)
        moved = np.roll(total, 3, axis=1)
        self.assertAlmostEqual(float(RP.centre(moved)[1] - c[1]), 3., places=6)


if __name__ == '__main__':
    unittest.main()
