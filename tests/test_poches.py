"""1.19.2: closed pockets (poches.py), the « mousse » of the notebook."""
import unittest

import numpy as np

from primordial import poches as Q


def shapes(n=24):
    g = np.indices((n, n, n)) - n // 2
    r = np.sqrt((g ** 2).sum(0))
    rc = np.sqrt(g[0] ** 2 + g[1] ** 2)
    leaky = ((r >= 5) & (r < 7)).astype(float)
    leaky[n // 2, n // 2, n // 2 + 5:n // 2 + 7] = 0
    return dict(bulle=((r >= 5) & (r < 7)) * 1., boule=(r < 7) * 1., tube=((rc >= 3) & (rc < 5)) * 1., percee=leaky)


class Pockets(unittest.TestCase):
    def test_a_bubble_is_a_pocket_and_the_rest_are_not(self):
        s = shapes()
        got = {k: Q.survey(v, thresholds=(.5,))[0] for k, v in s.items()}
        self.assertEqual((got['bulle']['poches'], got['bulle']['tubes']), (1, 0))
        self.assertEqual(got['boule']['poches'], 0)
        self.assertEqual(got['percee']['poches'], 0)
        self.assertEqual((got['tube']['poches'], got['tube']['tubes']), (0, 1))

    def test_a_diagonal_leak_opens_the_pocket(self):
        n = 12
        x = np.zeros((n, n, n))
        x[3:9, 3:9, 3:9] = 1
        x[4:8, 4:8, 4:8] = 0                       # a hollow box, walls one cell thick
        self.assertEqual(len(Q.pockets(x, .5)), 1)
        x[3, 3, 3] = 0                              # a corner removed: the inside still meets faces only through walls
        x[4, 4, 4] = 0
        x[3, 4, 4] = x[4, 3, 4] = x[4, 4, 3] = 1
        x[3, 3, 4] = x[3, 4, 3] = x[4, 3, 3] = 0   # now the inside touches the outside through an edge and a corner
        self.assertEqual(len(Q.pockets(x, .5)), 0)

    def test_the_wall_rule_and_closed_walls(self):
        s = shapes()
        G = np.where(np.indices(s['bulle'].shape)[0] < 12, 3, 1)
        (p,) = Q.pockets(s['bulle'], .5, G=G)
        self.assertIn(p['regle_du_mur'], (1, 3))
        self.assertGreaterEqual(p['mur_epaisseur'], 1)
        n = 10
        box = np.zeros((n, n, n))
        box[:, :, 2] = 1                            # one sheet: with open walls the two sides meet round the world
        self.assertEqual(len(Q.pockets(box, .5, closed=(0, 0, 0))), 0)
        self.assertEqual(len(Q.pockets(box, .5, closed=(0, 0, 1))), 1)


if __name__ == '__main__':
    unittest.main()
