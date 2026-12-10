"""CRISPR-Cas9 inside the live cells: genes, guides, cuts and repairs."""
import unittest

import numpy as np

from primordial import crispr, immunite as IM, pile as PL, univers3d as U


class World:
    """Two species face to face in a small cube: rule 0 on the left, rule 1 on the right."""
    def __init__(self, n=8, closed=(1, 1, 1), ex=None, seed=1):
        rng = np.random.default_rng(seed)
        self.n, self.closed, self.ex, self.tick = n, closed, ex, 0
        self.P, self.Q = rng.uniform(0, 1, (2, 9)), rng.uniform(0, 1, (2, 9))
        self.parent = np.array([-1, -1])
        self.A = np.zeros((3, n, n, n))
        self.A[:, 1:7, 2:6, 2:6] = .5
        self.G = np.zeros((n, n, n), np.int32)
        self.G[4:] = 1
        self.F, self.H = np.zeros((n, n, n)), np.zeros((n, n, n))

    def total(self):
        return float(self.A.sum() + self.F.sum() + self.H.sum())


def armed(w, **cfg):
    """An immunity where rule 0 already holds a guide against rule 1."""
    im = IM.Immunity(dict(dict(acquisition=0., coupe=1., chaque=1), **cfg), seed=3)
    im._sync(w)
    guide = sorted(im.sites(w, 1))[0]
    im.guides[0] = [guide]
    im.cas[1] = False                                        # only rule 0 cuts here
    return im, guide


class Genes(unittest.TestCase):
    def test_a_rule_written_in_letters_and_read_back(self):
        rng = np.random.default_rng(0)
        P, Q = rng.uniform(0, 1, 9), rng.uniform(0, 1, 9)
        g = IM.gene_of(P, Q)
        self.assertEqual(len(g), 72)
        self.assertLessEqual(set(g), set('ACGT'))
        P2, Q2 = IM.rule_of(g, P, Q)
        np.testing.assert_array_equal(P2, P)                 # untouched letters: the exact numbers
        np.testing.assert_array_equal(Q2, Q)
        changed = 'TTTT' + g[4:]
        P3, _ = IM.rule_of(changed, P, Q)
        self.assertAlmostEqual(P3[0], IM.HI)
        np.testing.assert_array_equal(P3[1:], P[1:])
        self.assertEqual(IM.gene_of([IM.LO], [IM.HI]), 'AAAATTTT')


class Cells(unittest.TestCase):
    def test_off_unless_asked_and_switched_while_running(self):
        s = U.draw(np.random.default_rng(1))
        s['R'] = 4.
        u = U.Universe(s, n=16)
        self.assertIsNone(u.crispr)
        u.retune(dict(s, crispr={}))
        self.assertIsNotNone(u.crispr)
        u.step()
        u.retune(dict(s, crispr=None))
        self.assertIsNone(u.crispr)

    def test_a_carrier_keeps_a_piece_of_the_species_it_touches(self):
        w = World()
        im = IM.Immunity(dict(acquisition=1., chaque=1), seed=2)
        im.step(w)
        self.assertEqual(len(im.guides[0]), 1)
        g = im.guides[0][0]
        self.assertEqual(len(g), 20)
        self.assertTrue(crispr.find(im.gene(w, 1), g))        # it matches the other species, next to its N-G-G
        self.assertFalse(crispr.find(im.gene(w, 0), g))       # and not itself
        self.assertEqual(im.take_events()[0]['quoi'], 'espaceur')
        none = IM.Immunity(dict(acquisition=1., chaque=1, porteurs=0.), seed=2)
        none.step(w)
        self.assertEqual(none.guides, [[], []])               # no Cas9, no guide

    def test_modele_the_cut_cells_take_the_rule_of_the_cutter(self):
        w = World()
        im, _ = armed(w, perte=0, ajout=0, modele=1)
        front = (w.G[4] == 1) & (w.A[:, 4].sum(axis=0) > 0)
        t0 = w.total()
        im.step(w)
        self.assertTrue((w.G[4][front] == 0).all())
        self.assertTrue((w.G[5] == 1).all())                  # only the cells that touch
        self.assertEqual(w.total(), t0)
        self.assertEqual(im.counts['modele'], 1)

    def test_ajout_a_new_species_the_guide_no_longer_sees(self):
        w = World()
        im, guide = armed(w, perte=0, ajout=1, modele=0)
        im.step(w)
        self.assertEqual(len(w.P), 3)
        self.assertEqual(int(w.parent[2]), 1)
        self.assertTrue((w.G[4, 2:6, 2:6] == 2).all())
        self.assertIsNone(im.hit(w, 0, 2))                    # escaped
        self.assertEqual(len(im.gene(w, 2)), 72)
        self.assertFalse(np.array_equal(w.P[2], w.P[1]) and np.array_equal(w.Q[2], w.Q[1]))
        w.tick += 1
        im.step(w)
        self.assertEqual(len(w.P), 3)                         # nothing left to cut: no new rule
        self.assertEqual(im.guides[2], im.guides[1])          # the new species carries what its parent carries

    def test_perte_matter_becomes_food_and_heat_only_where_food_is_eaten(self):
        w = World(ex=dict(part_chaleur=.25))
        im, _ = armed(w, perte=1, ajout=0, modele=0)
        t0, before = w.total(), float(w.A[:, 4].sum())
        im.step(w)
        self.assertEqual(float(w.A[:, 4].sum()), 0.)
        self.assertAlmostEqual(float(w.F.sum()), .75 * before)
        self.assertAlmostEqual(float(w.H.sum()), .25 * before)
        self.assertAlmostEqual(w.total(), t0, places=12)
        dry = World()
        im, _ = armed(dry, perte=1, ajout=0, modele=0)
        im.step(dry)
        self.assertEqual(float(dry.F.sum() + dry.H.sum()), 0.)   # no exchanges: this repair is left out
        self.assertEqual(im.counts['coupes'], 0)

    def test_no_cut_through_a_closed_wall(self):
        w = World()
        w.A[:] = 0
        w.G[:] = 0
        w.A[:, 0, 2:6, 2:6] = .5                              # rule 0 against one wall ...
        w.A[:, 7, 2:6, 2:6] = .5                              # ... rule 1 against the opposite one
        w.G[7] = 1
        im, _ = armed(w, perte=0, ajout=0, modele=1)
        im.step(w)
        self.assertEqual(im.counts['coupes'], 0)
        w.closed = (0, 1, 1)                                  # the wall opens: they touch through the wrap
        w.tick += 1
        im.step(w)
        self.assertEqual(im.counts['coupes'], 1)

    def test_in_a_world_and_in_a_stack_nothing_is_made_or_lost(self):
        a, b = U.draw(np.random.default_rng(3)), U.draw(np.random.default_rng(4))
        for r in (a, b):
            r['R'], r['rate'] = 4., .2
        cfg = dict(acquisition=.5, coupe=.5, chaque=2)
        u = U.Universe(dict(a, crispr=cfg, echanges={}), n=16)
        p = PL.Pile(dict(PL.new_settings([a, b], 'ouverte', seed=2), crispr=cfg), n=16)
        for w in (u, p):
            t0 = w.total()
            for _ in range(30):
                w.step()
            self.assertAlmostEqual(w.total() / t0, 1., places=11)
            self.assertGreaterEqual(float(w.A.min()), 0.)
            self.assertEqual(len(w.crispr.cas), len(w.P))
            self.assertGreater(w.crispr.counts['espaceurs'], 0)
            rec = w.crispr.record(w)
            self.assertEqual(len(rec['regles']), len(w.P))
            self.assertIn('CRISPR', w.crispr.summary())
        self.assertEqual(len(p.row_room), len(p.P))
        self.assertTrue(all(IM.text(e).startswith('CRISPR') for e in u.crispr.take_events()))
        self.assertEqual(U.from_json(U.to_json(u.settings))['crispr']['chaque'], 2)

    def test_a_closed_wall_between_rooms_stops_the_cutting(self):
        a, b = U.draw(np.random.default_rng(3)), U.draw(np.random.default_rng(4))
        for r in (a, b):
            r['R'] = 4.
        for barrier, some in (('fermee', False), ('ouverte', True)):
            p = PL.Pile(PL.new_settings([a, b], barrier, seed=2), n=12)
            p.A[:] = 0
            p.G[:] = 0
            p.A[:, 4:8, 4:8, 10:12] = .5                      # rule 0 under the wall
            p.A[:, 4:8, 4:8, 12:14] = .5                      # rule 1 above it
            p.G[..., 12:] = 1
            im = IM.Immunity(dict(chaque=1))
            self.assertEqual(bool(im.contacts(p)), some)


if __name__ == '__main__':
    unittest.main()
