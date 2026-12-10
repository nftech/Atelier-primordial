"""The chambers (1.20.0): sterilize, crystals, contaminate, copy, the last five minutes, save everything."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from primordial import boite as B, chambres as CH, corps, etats, pile as PL, univers3d as U


def world(n=20, food=True):
    s = U.draw(np.random.default_rng(5))
    s['R'], s['rate'] = 3., 0.
    if food:
        s['echanges'] = {}
    u = U.Universe(s, n=n)
    u.A[:] = 0
    u.G[:] = 0
    u.A[:, 4:10, 4:10, 4:10] = .4                           # one body, a 6-cube: its core is the inner 4-cube
    u.G[4:10, 4:10, 4:10] = 1
    u.A[:, 14:16, 14:16, 14:16] = .3                        # a small one: no core
    if hasattr(u, 'F'):
        u.F[:] = .01
    return u


class Sterilize(unittest.TestCase):
    def test_interior_of_a_cube(self):
        occ = np.zeros((10, 10, 10), bool)
        occ[2:8, 2:8, 2:8] = True
        self.assertEqual(int(CH.interior(occ).sum()), 4 ** 3)
        edge = np.zeros((6, 6, 6), bool)
        edge[0:3] = True                                     # lying against the x wall
        self.assertEqual(int(CH.interior(edge, (0, 0, 0))[0].sum()), 0)     # open: the far side is empty
        self.assertEqual(int(CH.interior(edge, (1, 0, 0))[0].sum()), 0)     # closed: the outside is empty
        full = np.ones((5, 5, 5), bool)
        self.assertEqual(int(CH.interior(full).sum()), 125)                # wrapping: everything is inside
        self.assertEqual(int(CH.interior(full, (1, 1, 1)).sum()), 27)

    def test_cores_become_rock_and_the_rest_hard_food(self):
        u = world()
        before = u.total()
        matter = float(u.A.sum())
        r = CH.sterilize(u)
        self.assertEqual(float(u.A.sum()), 0.)
        self.assertEqual(r['roche_cases'], 4 ** 3)
        self.assertTrue(u.S[5:9, 5:9, 5:9].all())
        self.assertFalse(u.S[14:16, 14:16, 14:16].any())
        self.assertAlmostEqual(r['matiere_en_roche'] + r['nourriture_dure'], matter, places=6)
        self.assertAlmostEqual(r['matiere_en_roche'], 64 * 3 * .4, places=6)
        self.assertAlmostEqual(float(u.Tf[14, 14, 14]), .9, places=6)     # the small body: hard food in place
        self.assertEqual(float(u.Tf[u.S].sum()), 0.)
        self.assertEqual(float(u.F[u.S].sum()), 0.)
        self.assertAlmostEqual(before - u.total(), r['matiere_en_roche'] + r['sous_la_roche'], places=5)

    def test_a_sterilized_world_steps_on(self):
        u = world()
        CH.sterilize(u)
        for _ in range(3):
            u.step()
        self.assertTrue(np.isfinite(u.A).all())


class Crystals(unittest.TestCase):
    def test_kept_never_over_and_read_back(self):
        u = world()
        CH.sterilize(u)
        c = CH.crystal_of(u, 'essai', dict(monde='test'))
        with tempfile.TemporaryDirectory() as tmp:
            p1 = CH.save_crystal(c, tmp)
            p2 = CH.save_crystal(c, tmp)
            self.assertNotEqual(p1, p2)
            back = CH.load_crystal(p1)
            np.testing.assert_array_equal(back['S'], u.S)
            np.testing.assert_allclose(back['Tf'], u.Tf, atol=1e-6)
            self.assertEqual(len(CH.list_crystals(tmp)), 2)
            self.assertEqual(back['source']['monde'], 'test')

    def test_fit_centre_to_centre(self):
        a = np.arange(4 ** 3).reshape(4, 4, 4)
        big = CH.fit(a, (8, 8, 8))
        np.testing.assert_array_equal(big[2:6, 2:6, 2:6], a)
        self.assertEqual(int(big.sum()), int(a.sum()))
        small = CH.fit(a, (2, 2, 2))
        np.testing.assert_array_equal(small, a[1:3, 1:3, 1:3])

    def test_laid_into_a_new_world_never_onto_matter(self):
        u = world()
        CH.sterilize(u)
        c = CH.crystal_of(u, 'x')
        v = world(n=24)
        v.A[:] = 0
        v.A[:, 9:11, 9:11, 9:11] = 1.                        # matter where the crystal has rock
        before = v.total()
        r = CH.apply_crystal(v, c)
        self.assertFalse(v.S[9:11, 9:11, 9:11].any())
        self.assertEqual(int(v.S.sum()), 64 - 8)
        self.assertEqual(r['roche_cases'], 64 - 8)
        self.assertAlmostEqual(v.total() - before, r['nourriture_dure'] - r['sous_la_roche'], places=5)
        self.assertEqual(float(v.Tf[v.S].sum()), 0.)


class Contaminate(unittest.TestCase):
    def sample(self, u, side=4):
        return dict(A=np.full((u.A.shape[0], side, side, side), .2), G=np.zeros((side,) * 3, np.int32),
                    P=u.P[:1] * 1.1, Q=u.Q[:1].copy(), noms=['x'], matiere=.2 * u.A.shape[0] * side ** 3)

    def test_put_in_the_middle_or_anywhere_counts_what_it_adds(self):
        for where in ('centre', 'hasard'):
            u = world()
            rows, before = len(u.P), u.total()
            new, added = CH.put(u, self.sample(u), where, seed=3)
            self.assertEqual(new, [rows])
            self.assertEqual(len(u.parent), len(u.P))
            self.assertEqual(int(u.parent[-1]), -1)
            self.assertAlmostEqual(u.total() - before, added, places=5)
            self.assertGreater(added, 0)

    def test_nothing_goes_into_rock(self):
        u = world()
        u.S[8:12, 8:12, 8:12] = True
        u.A[:, u.S] = 0
        new, added = CH.put(u, self.sample(u), 'centre')
        self.assertEqual(float(u.A[:, u.S].sum()), 0.)
        self.assertEqual(added, 0.)

    def test_refused_when_kernels_or_channels_differ(self):
        u = world()
        s = self.sample(u)
        s['P'] = np.ones((1, u.P.shape[1] + 1))
        with self.assertRaises(ValueError):
            CH.put(u, s, 'centre')
        s = self.sample(u)
        s['A'] = s['A'][:1]
        with self.assertRaises(ValueError):
            CH.put(u, s, 'centre')

    def test_a_whole_world_mixed_in(self):
        u, other = world(), world(n=16)
        other.A[:] = .1
        other.G[:] = 0
        other.G[:8] = 1
        before, rows = u.total(), len(u.P)
        new, added = CH.mix_world(u, dict(A=other.A, G=other.G, P=other.P, Q=other.Q), dose=.5)
        self.assertEqual(len(new), 2)
        self.assertEqual(len(u.P), rows + 2)
        self.assertAlmostEqual(added, .5 * float(other.A.sum()), places=5)
        self.assertAlmostEqual(u.total() - before, added, places=5)

    def test_in_a_stack_the_new_rules_know_their_room(self):
        a, b = U.draw(np.random.default_rng(3)), U.draw(np.random.default_rng(4))
        for r in (a, b):
            r['R'], r['rate'] = 4., 0.
        u = PL.Pile(PL.new_settings((a, b), 'fermee', seed=2), n=16)
        s = dict(A=np.full((u.A.shape[0], 4, 4, 4), .2), G=np.zeros((4, 4, 4), np.int32), P=u.P[:1].copy(), Q=u.Q[:1].copy(), noms=['x'])
        CH.put(u, s, 'centre')
        self.assertEqual(len(u.row_room), len(u.P))
        CH.mix_world(u, dict(A=np.full((u.A.shape[0], 16, 16, 16), .1), G=np.zeros((16, 16, 16), np.int32), P=u.P[:1], Q=u.Q[:1]))
        self.assertEqual(len(u.row_room), len(u.P))
        u.step()
        self.assertTrue(np.isfinite(u.A).all())

    def test_a_species_or_a_kept_body_as_samples(self):
        u = world()
        entry = dict(nom='Essai', physique={}, P=u.P[0].tolist(), Q=u.Q[0].tolist(), corps_chemin=None)
        s = CH.sample_of_species(entry, dose=.5)
        self.assertEqual(s['A'].shape, (3, 8, 8, 8))
        self.assertLessEqual(float(s['A'].max()), .5)
        d = B.cut_out(u, (6, 6, 6))
        s = CH.sample_of_dish(d, dose=2.)
        self.assertAlmostEqual(s['matiere'], 2 * float(d['A'].sum()), places=6)

    def test_a_motif_needs_its_world_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp) / 'monde'
            (w / 'motifs').mkdir(parents=True)
            total = np.zeros((5, 5, 5))
            total[1:4, 1:4, 1:4] = .6
            np.savez_compressed(w / 'motifs' / 'motif_0001.npz', total=total, regle=np.zeros((5, 5, 5), np.int16),
                                regles=np.array([3]), hote=np.zeros((5, 5, 5), bool), motif=total > 0)
            with self.assertRaises(ValueError):
                CH.sample_of_motif(w / 'motifs' / 'motif_0001.npz')
            u = world()
            u.P = np.vstack([u.P] + [u.P[:1] * (1 + k / 10) for k in range(3)])
            u.Q = np.vstack([u.Q] + [u.Q[:1]] * 3)
            u.parent = np.append(u.parent, [0, 0, 0])
            etats.save(u, w / 'etat_pas0000000_test.npz')
            s = CH.sample_of_motif(w / 'motifs' / 'motif_0001.npz')
            np.testing.assert_allclose(s['P'][0], u.P[3])
            self.assertAlmostEqual(s['matiere'], float(total.sum()), places=6)


class Copy(unittest.TestCase):
    def test_a_region_as_a_dish_world_untouched(self):
        u = world()
        before = u.A.copy()
        d = CH.region_dish(u, (7, 7, 7), side=12, name='coin')
        np.testing.assert_array_equal(u.A, before)
        self.assertEqual(d['A'].shape, (3, 12, 12, 12))
        self.assertAlmostEqual(float(d['A'].sum()), float(u.A[:, 1:13, 1:13, 1:13].sum()), places=6)
        self.assertEqual(len(d['P']), 1)
        side = B.side_for(d)
        w = B.make_world(d)
        self.assertEqual(w.n, side)
        self.assertIsNone(CH.region_dish(world(), (0, 0, 0), side=2))


class Memory(unittest.TestCase):
    def test_the_last_six_states_and_the_oldest_written(self):
        u = world()
        m = CH.Memory(every=60, keep=6)
        self.assertTrue(m.due(0))
        for k in range(8):
            arrays, meta = etats.state(u, 'memoire', 'essai')
            m.push(arrays, meta, now=60. * k)
            self.assertFalse(m.due(60. * k + 30))
            u.tick += 10
        self.assertEqual(len(m.items), 6)
        self.assertEqual(m.oldest()[1], 20)
        with tempfile.TemporaryDirectory() as tmp:
            path, ago = m.write_oldest(tmp)
            self.assertTrue(path.name.startswith('etat_pas0000020'))
            v, meta = etats.restore(path)
            self.assertEqual(v.tick, 20)
            np.testing.assert_array_equal(v.A, u.A)
            path2, _ = m.write_oldest(tmp)
            self.assertNotEqual(path, path2)


class SaveAll(unittest.TestCase):
    def test_a_new_folder_and_a_manifest_with_hashes(self):
        u = world()
        with tempfile.TemporaryDirectory() as tmp:
            f1 = CH.new_save_folder(tmp)
            f2 = CH.new_save_folder(tmp)
            self.assertNotEqual(f1, f2)
            p, _ = etats.save(u, f1 / 'monde.npz')
            m = CH.write_manifest(f1, [dict(quoi='monde', nom='essai', fichiers=[p])])
            data = CH.read_manifest(f1)
            self.assertEqual(data['pieces'][0]['fichiers'][0]['sha256'], CH.sha256(p))
            with self.assertRaises(FileExistsError):
                CH.write_manifest(f1, [])
            self.assertTrue(m.exists())


if __name__ == '__main__':
    unittest.main()
