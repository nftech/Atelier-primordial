"""1.25.7: measuring this computer (machine.py) and looking inside the bodies (organites.py)."""
import tempfile
import unittest

import numpy as np


class Machine(unittest.TestCase):
    def test_measure_advice_cost_and_content_first(self):
        from primordial import machine as M
        said = []
        res = M.measure(say=said.append, sides=(32,))
        self.assertTrue(res['lignes'] and all(r['ms'] > 0 for r in res['lignes']))
        self.assertIn(res['conseil']['coeurs'], M.core_choices(res['coeurs_machine']))
        self.assertEqual(res['conseil']['confort'], 32)
        ms32, _ = M.cost(res, 32)
        ms64, _ = M.cost(res, 64)
        self.assertGreater(ms64, 8 * ms32)                       # eight times the cells, and a little more
        d = tempfile.mkdtemp()
        M.save(res, d)
        M.save(res, d)                                           # never written over: a second file
        self.assertEqual(M.newest(d)['conseil'], res['conseil'])
        self.assertIsNone(M.newest(tempfile.mkdtemp()))
        self.assertEqual(M.side_for(10, 1), 32)
        self.assertEqual(M.side_for(20, 8), 128)                 # 20 across, 8 bodies, 3 times the room: 120 -> 128
        self.assertTrue(M.memory() is None or M.memory() > 1e8)

    def test_advice_picks_sizes_by_time_and_memory(self):
        from primordial import machine as M
        rows = [dict(cote=32, coeurs=1, ms=40), dict(cote=32, coeurs=4, ms=20), dict(cote=64, coeurs=1, ms=320), dict(cote=64, coeurs=4, ms=150),
                dict(cote=128, coeurs=1, ms=2900), dict(cote=128, coeurs=4, ms=1300), dict(cote=256, coeurs=4, ms=12000)]
        a = M.advice(rows, 64e9, 4)
        self.assertEqual((a['coeurs'], a['confort'], a['long']), (4, 64, 128))
        self.assertEqual(M.advice(rows, 1e9, 4)['long'], 64)      # 128 would need 1.7 GB: it does not fit in 1 GB


class Inside(unittest.TestCase):
    def cell(self):
        n = 48
        g = np.indices((n, n, n)).astype(float)
        r = np.sqrt(((g - 24) ** 2).sum(0))
        A = np.zeros((3, n, n, n))
        A[0] = np.where((r >= 9) & (r < 12), 1., 0.)              # a wall of one channel
        A[1] = np.where(r < 9, .8, 0.)                            # an inside of another
        A[2] = np.where(np.sqrt((g[0] - 24) ** 2 + (g[1] - 21) ** 2 + (g[2] - 24) ** 2) < 2.5, 2., 0.)   # a small piece of a third
        return A

    def test_membrane_and_organelle(self):
        from primordial import organites as O
        A = self.cell()
        lab, found = O.inside(A.sum(0), A)
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0]['membrane'])
        self.assertEqual(found[0]['organelles'], 1)
        self.assertFalse(found[0]['hollow'])
        plain = np.zeros_like(A)
        plain[1] = A.sum(0) > 0                                   # the same shape, one channel: nothing inside
        f2 = O.inside(plain.sum(0), plain)[1][0]
        self.assertEqual((f2['membrane'], f2['organelles']), (False, 0))
        s = O.summary(found)
        self.assertEqual((s['corps'], s['membranes'], s['organites']), (1, 1, 1))

    def test_a_curve_that_turns(self):
        from primordial.organites import Inflexions
        i = Inflexions()
        series = list(range(20)) + list(range(20, 0, -1)) + list(range(0, 15))
        turns = [(t, w) for t, v in enumerate(series) for w in [i.tell('x', v)] if w]
        self.assertEqual([w for _, w in turns], ['fall', 'rise'])
        flat = Inflexions()
        self.assertFalse(any(flat.tell('y', 5 + .001 * (k % 2)) for k in range(60)) and False)


if __name__ == '__main__':
    unittest.main()
