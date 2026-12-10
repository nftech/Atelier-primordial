"""Petri dishes: a body taken out of a world and grown in its own closed box."""
import tempfile
import unittest
from pathlib import Path

import numpy as np

from primordial import boite as B, corps, univers3d as U


def world_with_a_body(n=24, closed=(0, 0, 0)):
    s = U.draw(np.random.default_rng(5))
    s['R'], s['rate'], s['murs'] = 3., 0., list(closed)
    u = U.Universe(s, n=n)
    u.P, u.Q = np.vstack([u.P, u.P[0] * .9, u.P[0] * .8]), np.vstack([u.Q, u.Q[0], u.Q[0]])
    u.parent = np.append(u.parent, [0, 0])
    u.A[:] = 0
    u.G[:] = 0
    u.A[:, 20:24, 8:14, 8:14] = .5                           # one body lying across the open wall ...
    u.A[:, 0:3, 8:14, 8:14] = .5
    u.G[20:24] = 1                                           # ... of two species
    u.G[0:3] = 2
    u.A[:, 10:13, 2:5, 2:5] = .5                             # and a small one elsewhere
    return u


class Dish(unittest.TestCase):
    def test_a_body_cut_out_whole_and_kept_in_a_file(self):
        u = world_with_a_body()
        before = u.A.copy()
        d = B.cut_out(u, (22, 10, 10))
        np.testing.assert_array_equal(u.A, before)           # the world is left as it is
        self.assertAlmostEqual(float(d['A'].sum()), 7 * 36 * 3 * .5)      # both halves, brought together
        self.assertEqual(d['A'].shape[1], 7 + 4)             # the body and two cells of edge each side
        self.assertEqual(len(d['P']), 2)
        self.assertEqual(sorted(np.unique(d['G'][d['A'].sum(0) > 0]).tolist()), [0, 1])
        self.assertEqual(d['source']['regles'], [1, 2])
        self.assertEqual(len(B.partners(d)), 2)
        with tempfile.TemporaryDirectory() as tmp:
            p = B.save(d, Path(tmp) / 'boites' / 'a.npz')
            with self.assertRaises(FileExistsError):
                B.save(d, p)                                  # never written over
            back = B.load(p)
            np.testing.assert_array_equal(back['A'], d['A'])
            self.assertEqual(back['noms'], d['noms'])
        other = B.cut_out(u, (11, 3, 3))                      # the small body, by its point
        self.assertAlmostEqual(float(other['A'].sum()), 27 * 3 * .5)
        self.assertAlmostEqual(float(B.cut_out(u)['A'].sum()), float(d['A'].sum()))   # no point: the largest

    def test_thin_matter_joining_everything_the_dense_body_is_taken(self):
        s0 = U.draw(np.random.default_rng(5))
        s0['R'], s0['murs'] = 3., [1, 1, 1]
        u = U.Universe(s0, n=40)                             # wider than the longest body a dish takes
        u.G[:] = 0
        u.A[:] = .05                                         # a thin fog everywhere: one body the size of the world
        u.A[:, 6:12, 6:12, 6:12] = .5                        # and a dense body in it
        d = B.cut_out(u, (8, 8, 8))
        self.assertEqual(d['source']['seuil'], .2)
        self.assertEqual(d['source']['cases'], 216)
        self.assertLessEqual(max(d['A'].shape[1:]), 10)

    def test_each_dish_its_substrate_and_medium_and_nothing_made_or_lost(self):
        d = B.cut_out(world_with_a_body())
        n = B.side_for(d)
        self.assertIn(n, B.SIDES)
        for substrat in B.SUBSTRATS:
            for milieu in B.MILIEUX:
                u = B.make_world(d, substrat, milieu, seed=3)
                self.assertEqual(tuple(u.closed), (1, 1, 1))
                self.assertAlmostEqual(float(u.A.sum()), float(d['A'].sum()))
                self.assertFalse((u.S & (u.A.sum(0) > 0)).any())          # no body inside a rock
                self.assertEqual(bool(u.S.any()), substrat in ('roches', 'complet'))
                self.assertEqual(u.ex is not None, milieu != 'sans' or substrat not in ('nu', 'imprime'))
                self.assertEqual(float(u.F.max()) > 0, milieu == 'riche')
                self.assertEqual(float(u.H.max()) > 0, milieu == 'chaud')
                t0 = u.total()
                for _ in range(4):
                    u.step()
                self.assertAlmostEqual(u.total() / t0, 1., places=11)

    def test_a_dish_without_one_partner(self):
        d = B.cut_out(world_with_a_body())
        u = B.make_world(d, without=(1,))
        self.assertEqual(float(u.A[:, u.G == 1].sum()), 0.)
        self.assertGreater(float(u.A[:, u.G == 0].sum()), 0.)
        s = B.Suivi(u, d)
        self.assertEqual(s.partners, [0])

    def test_a_partner_counts_with_its_mutants(self):
        d = B.cut_out(world_with_a_body())
        u = B.make_world(d)
        before = B.measure(u)['parts']
        u.P, u.Q = np.vstack([u.P, u.P[1]]), np.vstack([u.Q, u.Q[1]])
        u.parent = np.append(u.parent, 1)                     # rule 2: a mutant of partner 1 ...
        u.G[u.G == 1] = 2                                     # ... holds all of partner 1's cells
        s = B.Suivi.__new__(B.Suivi)
        after = B.measure(u)['parts']
        self.assertAlmostEqual(after[1], before[1])           # partner 1 has not left: its lineage holds the same
        self.assertNotIn(2, after)
        self.assertEqual(B.founders([-1, -1, 1, 2]).tolist(), [0, 1, 1, 1])

    def test_following_a_body_its_state_its_partners_its_rhythm(self):
        d = B.cut_out(world_with_a_body())
        u = B.make_world(d)
        s = B.Suivi(u, d)
        self.assertEqual(s.state(), 'tient')
        self.assertEqual(len(s.partners), 2)
        self.assertEqual(s.first['corps'], 1)
        self.assertEqual(set(s.last['profondeur']), {0, 1})
        whole = u.A.copy()
        u.A[:, :, :, u.n // 2 - 1:u.n // 2 + 1] = 0          # cut in two
        s.add(u)
        self.assertEqual(s.state(), 'divise')
        u.A[:] = whole * (np.arange(u.n)[:, None, None] < u.n // 2 - 2)
        s.add(u)
        self.assertEqual(s.state(), 'defait')
        self.assertEqual(s.missing(), [1] if s.last['parts'].get(1, 0) < .01 else [])
        u.A[:] = whole
        s.rows = [(t, 1, 300 + int(40 * np.sin(2 * np.pi * t / 16)), 1.) for t in range(160)]
        self.assertAlmostEqual(s.period(), 16., delta=1.)
        s.rows = [(t, 1, 300 + t, 1.) for t in range(160)]
        self.assertIsNone(s.period())                         # a drift is not a rhythm
        s.add(u)
        self.assertIn('corps', s.text())
        self.assertEqual(B.picture(u).shape[2], 3)



def two_species():
    rng = np.random.default_rng(7)
    phys = {k: v for k, v in U.to_json(dict(U.draw(np.random.default_rng(5)), R=3., rate=0.)).items() if k not in ('P', 'Q', 'seed')}
    out = []
    for name in ('Alpha rubra', 'Beta viridis'):
        A = np.full((3, 4, 4, 4), .5)
        out.append(dict(nom=name, physique=phys, P=rng.uniform(0, 1, (1, 9)), Q=rng.uniform(0, 1, (1, 9)), A=A,
                        G=np.zeros((4, 4, 4), np.int32), noms=[name]))
    return out


class Workshop(unittest.TestCase):
    def test_temperature_is_agitation_and_a_bath_whose_heat_is_counted(self):
        d = B.cut_out(world_with_a_body())
        self.assertAlmostEqual(B.celsius(293.15), 20.)
        u = B.make_world(d, 'nu', 'pauvre', seed=1)
        b0 = u.beta
        B.set_temperature(u, 293.15)
        self.assertAlmostEqual(u.beta, b0)                   # 20 °C changes nothing
        B.set_temperature(u, 586.3)
        self.assertAlmostEqual(u.beta, b0 / 2)               # twice as hot: half as sure
        for K, warmer, medium in ((373.15, True, 'pauvre'), (3., False, 'chaud')):
            u = B.make_world(d, 'nu', medium, seed=1)
            B.set_temperature(u, K)
            t0, given, h0 = u.total(), 0., float(u.H.sum())
            for _ in range(10):
                u.step()
                given += B.bath(u, K)
            self.assertEqual(given > 0, warmer)
            self.assertAlmostEqual((u.total() - given) / t0, 1., places=11)   # the reservoir counted: nothing lost
            self.assertGreaterEqual(float(u.H.min()), 0.)
        dry = B.make_world(d, 'nu', 'sans', seed=1)
        self.assertEqual(B.bath(dry, 500.), 0.)              # no exchanges: no bath
        for medium in ('pauvre', 'chaud'):                    # at 20 °C the bath adds nothing to the medium's own heat
            u = B.make_world(d, 'nu', medium, seed=1)
            self.assertAlmostEqual(B.bath(u, 293.15), 0., places=12)
        u = B.make_world(d, 'nu', 'pauvre', seed=1)
        u.H += .05                                            # heat beyond the medium's (from light, from matter) ...
        self.assertLess(B.bath(u, 293.15), 0.)                # ... is taken back at 20 °C

    def test_the_printer_puts_organisms_and_substrate_where_asked(self):
        a, b = two_species()
        alone = B.compose([a], ['centre'])
        self.assertAlmostEqual(float(alone['A'].sum()), float(a['A'].sum()))
        pair = B.compose([a, b], ['gauche', 'droite'], 'proches')
        self.assertEqual(pair['nom'], 'Alpha rubra + Beta viridis')
        self.assertAlmostEqual(float(pair['A'].sum()), float(a['A'].sum() + b['A'].sum()))
        self.assertEqual(len(pair['P']), 2)
        cols = np.flatnonzero(pair['A'].sum(axis=(0, 1, 2)) > 0)
        self.assertEqual(int((np.diff(cols) > 1).sum()), 1)   # two lumps side by side along the picture's width
        self.assertIn(int(np.diff(cols).max()) - 1, (3, 4))   # about 3 empty cells between them
        touching = B.compose([a, b], ['gauche', 'droite'], 'collés')
        self.assertTrue((np.diff(np.flatnonzero(touching['A'].sum(axis=(0, 1, 2)) > 0)) == 1).all())
        trio = B.compose([a, b, a], ['centre', 'haut', 'bas'], 'collés')
        self.assertEqual(trio['noms'], ['Alpha rubra', 'Beta viridis', 'Alpha rubra (2)'])
        self.assertEqual(len(B.subsets(trio)), 7)             # 3 alone, 3 pairs, the three
        with self.assertRaises(ValueError):
            B.compose([], [])
        items = [dict(quoi='roche', place='gauche', taille='moyen'), dict(quoi='gisement', place='droite', taille='petit'),
                 dict(quoi='source', place='haut', taille='petit')]
        printed = B.compose([a], ['centre'], items=items)
        u = B.make_world(printed, 'imprime', 'sans')
        n = u.n
        self.assertTrue(u.S[n // 2, n // 2, n // 2 - n // 4 - 2])              # the rock, on the left
        self.assertGreater(float(u.Tf[:, :, n // 2:].sum()), 0.)               # the deposit, on the right
        self.assertEqual(float(u.Tf[:, :, :n // 2 - 3].sum()), 0.)
        self.assertGreater(float(u.Th[:, :n // 2].sum()), 0.)                  # the spring, at the top
        self.assertIsNotNone(u.ex)
        t0 = u.total()
        for _ in range(5):
            u.step()
        self.assertAlmostEqual(u.total() / t0, 1., places=11)
        self.assertFalse(B.make_world(printed, 'nu', 'sans').S.any())          # not asked: not printed

    def test_the_pipette_moves_a_little_matter_from_one_dish_to_another(self):
        a, b = two_species()
        src, dst = B.make_world(B.compose([a], ['centre'])), B.make_world(B.compose([b], ['centre']))
        s0, d0 = src.total(), dst.total()
        sample = B.take(src, ['Alpha rubra'])
        self.assertGreater(sample['matiere'], 0)
        self.assertEqual(sample['noms'], ['Alpha rubra'])
        self.assertAlmostEqual(src.total(), s0 - sample['matiere'])
        body = dst.A.sum(0) > 0
        rules, added = B.drop(dst, sample)
        self.assertEqual(rules, [1])
        self.assertAlmostEqual(added, sample['matiere'])
        self.assertAlmostEqual(dst.total(), d0 + added)
        self.assertAlmostEqual(src.total() + dst.total(), s0 + d0)             # between the two, nothing lost
        new = dst.G == 1
        self.assertFalse((new & body).any())                                   # put down beside the body, not on it
        self.assertEqual(len(dst.parent), 2)
        follow = B.Suivi(dst, B.compose([b], ['centre']))
        follow.arrived(rules, sample['noms'])
        follow.add(dst)
        self.assertIn('Alpha rubra', follow.text())
        empty = B.make_world(B.compose([a], ['centre']))
        empty.A[:] = 0
        self.assertIsNone(B.take(empty, []))

    def test_alone_paired_and_at_each_temperature(self):
        a, b = two_species()
        pair = B.compose([a, b], ['gauche', 'droite'], 'collés')
        seen = []
        rows = B.compare(pair, 'nu', 'pauvre', kelvins=(273.15, 313.15), steps=6, progress=lambda k, n: seen.append((k, n)))
        self.assertEqual(len(rows), 3 * 2)                    # a alone, b alone, the pair; two temperatures
        self.assertEqual(seen[-1], (6, 6))
        self.assertEqual(sorted({r['nombre'] for r in rows}), [1, 2])
        for r in rows:
            self.assertIn(r['etat'], B.STATES)
            self.assertLess(r['ecart'], 1e-11)
            self.assertEqual(set(r['parts']), set(r['qui']))
        self.assertEqual(B.compare(pair, steps=3, stop=lambda: True), [])


if __name__ == '__main__':
    unittest.main()
