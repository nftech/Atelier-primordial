"""Species: names, lineage, portraits, and the library's reading of saved worlds."""
import json
import tempfile
import unittest
import zlib
from pathlib import Path

import numpy as np

from primordial import carnet, especes as E, univers3d as U


class Species(unittest.TestCase):
    def test_names_follow_the_lineage_and_stay_the_same(self):
        P = np.random.default_rng(1).random((5, 9))
        parent = np.array([-1, -1, 0, 2, 2])
        a, b = E.names(P, parent, range(5)), E.names(P.copy(), parent.copy(), range(5))
        self.assertEqual(a, b)                                       # a fixed recipe
        self.assertEqual({a[i][0] for i in (0, 2, 3, 4)}, {a[0][0]})  # descendants keep the founder's genus
        self.assertEqual(E.founder(parent, 4), (0, 2))
        self.assertEqual(E.species_parent(parent, 3, lambda j: j in (0, 3)), 0)   # 2 never spread: skipped
        same = E.names(np.stack([P[0], P[0]]), np.array([-1, 0]), [0, 1])
        self.assertEqual(same[1][2], same[0][2] + ' II')             # same name twice in a world: numbered
        self.assertEqual([E.roman(k) for k in (1, 2, 4, 9, 11, 14, 40)], ['', ' II', ' IV', ' IX', ' XI', ' XIV', ' XL'])

    def test_png_is_a_png(self):
        rgb = (np.arange(4 * 6 * 3) % 255).astype(np.uint8).reshape(4, 6, 3)
        data = E.png_bytes(rgb)
        self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
        idat = data[data.index(b'IDAT') + 4:data.index(b'IEND') - 8]
        raw = zlib.decompress(idat)
        self.assertEqual(raw[1:19], rgb[0].tobytes())

    def test_a_running_world_writes_its_species_and_the_library_reads_them(self):
        s = U.draw(np.random.default_rng(4))
        s['rate'], s['mut_side'] = .5, 6                              # many mutations, so species appear
        u = U.Universe(s, n=16)
        with tempfile.TemporaryDirectory() as d:
            c = carnet.Carnet(d, 'essai', 16, s)
            t = E.Tracker()
            for step in range(1, 81):
                u.step()
                if step % 10 == 0:
                    t.update(u, u.shares(), u.tick, c.folder)
            t.close(u, c.folder)
            c.close(u)
            rows = (c.folder / 'especes.csv').read_text(encoding='utf-8').strip().splitlines()
            self.assertEqual(len(rows) - 1, len(t.known))
            facts, sp = E.load_world(c.folder)
            self.assertEqual(facts['source'], 'especes.json')
            self.assertEqual({x['numero'] for x in sp}, set(t.known))
            for x in sp:
                self.assertTrue(Path(x['image_apparition']).exists())
                self.assertTrue(Path(x['corps_apogee']).exists())         # its body at its peak, for the pixel view
                self.assertGreaterEqual(x['apogee'], E.SHARE)
                if x['espece_parente'] >= 0:
                    self.assertIn(x['espece_parente'], t.known)
            self.assertTrue(any(len(x['courbe']) > 3 for x in sp))
            before = (c.folder / 'especes.json').read_bytes()
            t.close(u, c.folder)                                     # a second close writes over nothing
            self.assertEqual((c.folder / 'especes.json').read_bytes(), before)

    def test_older_worlds_are_read_from_their_rules(self):
        with tempfile.TemporaryDirectory() as d:
            w = Path(d) / '2026-12-01_ancien'
            w.mkdir()
            (w / 'reglages.json').write_text(json.dumps(dict(nom='Ancien', cote=8, version='0.9.1')), encoding='utf-8')
            P = np.random.default_rng(2).random((4, 9))
            rules = [dict(numero=i, parent=p, part=v, P=P[i].tolist(), Q=P[i].tolist())
                     for i, (p, v) in enumerate(((-1, .0), (-1, .3), (1, .0), (2, .7)))]
            (w / 'regles.json').write_text(json.dumps(dict(pas=50, regles=rules)), encoding='utf-8')
            A = np.zeros((3, 8, 8, 8))
            A[0, 1:3, 1:3, 1:3] = 1
            G = np.full((8, 8, 8), 3)
            np.savez(w / 'etat_final.npz', A=A, G=G, pas=50)
            self.assertEqual([p.name for p in E.worlds(d)], [w.name])
            facts, sp = E.load_world(w)
            self.assertEqual(facts['source'], 'regles.json')
            self.assertEqual(sorted(x['numero'] for x in sp), [0, 1, 3])  # founders, and what holds 1 % at the end
            three = next(x for x in sp if x['numero'] == 3)
            self.assertEqual((three['espece_parente'], three['mutations_depuis_la_fondatrice']), (1, 2))
            pics = E.final_portraits(w, [3])
            self.assertEqual(pics[3].shape, (8, 8 * 3 + 2, 3))


class Bank(unittest.TestCase):
    def world(self, d):
        s = U.draw(np.random.default_rng(6))
        s['rate'] = 0.
        u = U.Universe(s, n=16)
        for _ in range(20):
            u.step()
        c = carnet.Carnet(d, 'source', 16, s)
        t = E.Tracker()
        t.update(u, u.shares(), u.tick, c.folder)
        t.close(u, c.folder)
        c.close(u)
        return c.folder, s

    def test_keep_plant_and_names_that_travel(self):
        with tempfile.TemporaryDirectory() as d:
            folder, s = self.world(Path(d) / 'mondes')
            facts, sp = E.load_world(folder)
            bank = Path(d) / 'banque'
            first = max(sp, key=lambda x: x['part_finale'])
            path, msg = E.keep(first, folder, bank)
            self.assertTrue(path.exists() and 'avec un corps' in msg)
            again, msg = E.keep(first, folder, bank)
            self.assertEqual(again, path)
            self.assertIn('déjà', msg)                               # kept once; the file is not written over
            (entry,) = E.load_bank(bank)
            self.assertEqual(entry['empreinte'], E.fingerprint(s))   # it carries its world's physics
            body = E.bank_body(entry)
            self.assertGreater(body.sum(), 0)
            self.assertEqual(body.shape, (3, 16, 16, 16))

            other = U.draw(np.random.default_rng(9))
            u = U.Universe(other, n=16)
            m = u.mass()
            rule, added = u.plant(entry['P'], entry['Q'], (8, 8, 8), body, dict(nom=entry['nom'], genre=entry['genre'], epithete=entry['epithete']))
            self.assertAlmostEqual(u.mass(), m + added)               # planting adds matter, and says how much
            self.assertEqual((rule, int(u.parent[rule])), (len(u.P) - 1, -1))
            self.assertGreater(int((u.G == rule).sum()), 0)
            u.mutation()                                             # a descendant, if the mutation touched it
            kids = [i for i in range(len(u.P)) if E.founder(u.parent, i)[0] == rule]
            named = E.names(u.P, u.parent, kids, u.origins)
            self.assertEqual(named[rule][2], entry['nom'])           # its name came with it
            self.assertTrue(all(named[k][0] == entry['genre'] for k in kids))
            with self.assertRaises(ValueError):
                u.plant(entry['P'][:5], entry['Q'], (0, 0, 0))

            fresh = U.Universe(U.from_json(dict(entry['physique'], P=[entry['P']], Q=[entry['Q']], seed=3,
                                                origines=[dict(nom=entry['nom'], genre=entry['genre'], epithete=entry['epithete'])])), n=16)
            self.assertEqual(E.fingerprint(fresh.settings), entry['empreinte'])
            self.assertEqual(E.names(fresh.P, fresh.parent, [0], fresh.origins)[0][2], entry['nom'])


if __name__ == '__main__':
    unittest.main()
