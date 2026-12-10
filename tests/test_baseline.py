"""Chan's Lenia as the baseline, and the Bays world with terrain. No network."""
import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np

from primordial import bays, lenia, storage
from primordial.world import new_world, seed, step, structures


class ChanBaseline(unittest.TestCase):
    def test_files_are_unchanged_and_licensed(self):
        origin = json.loads((lenia.DATA / 'ORIGINE.json').read_text(encoding='utf-8'))
        for name, want in origin['sha256'].items():
            self.assertEqual(hashlib.sha256((lenia.DATA / name).read_bytes()).hexdigest(), want)
        self.assertIn('MIT License', (lenia.DATA / 'LICENSE.md').read_text(encoding='utf-8'))
        self.assertEqual((len(lenia.catalogue(2)), len(lenia.catalogue(3))), (548, 36))

    def test_decoding(self):
        np.testing.assert_allclose(lenia.decode('2.A$pAyO$3o!', 2), np.array([[0, 0, 1, 0], [25, 255, 0, 0], [255, 255, 255, 0]])[:, :3] / 255)
        cube = lenia.decode('A$B%2$C!', 3)
        self.assertEqual(cube.shape, (2, 3, 1))
        self.assertEqual((cube[:, :, 0] * 255).round().tolist(), [[1, 2, 0], [0, 0, 3]])
        o = lenia.find(2, 'O2u')
        self.assertEqual((o.cells.shape, o.R, o.T, o.b, o.m, o.s), ((20, 20), 13, 10, (1.,), .15, .015))

    def test_step_equals_the_published_formula(self):
        """One independent path: kernel centred in the grid, full FFT, shift back."""
        for dim, code, side in ((2, 'O2u', 64), (2, '3GH2n', 96), (3, '4Gu2s', 40)):
            c = lenia.find(dim, code)
            w = lenia.World(c, (side,) * dim)
            grids = np.meshgrid(*[np.arange(side)] * dim, indexing='ij')
            D = np.sqrt(sum(((g - side // 2) / c.R) ** 2 for g in grids))
            B = len(c.b)
            r = np.minimum((B * D) % 1, 1)
            k = (D < 1) * (4 * r * (1 - r)) ** 4 * np.asarray(c.b)[np.minimum(np.floor(B * D).astype(int), B - 1)]
            khat = np.fft.fftn(k / k.sum())
            A = w.A.copy()
            for _ in range(5):
                U = np.fft.fftshift(np.real(np.fft.ifftn(khat * np.fft.fftn(A))))
                A = np.clip(A + np.maximum(0, 1 - (U - c.m) ** 2 / (9 * c.s ** 2)) ** 4 * 2 / c.T - 1 / c.T, 0, 1)
                w.step()
            np.testing.assert_allclose(w.A, A, atol=1e-12)

    def test_orbium_travels_and_keeps_its_mass_roughly(self):
        r = lenia.survey(lenia.find(2, 'O2u'), 200)
        self.assertEqual(r['end'], 'présent')
        self.assertGreater(r['travel_in_R'], 5)
        self.assertLess(r['mass_max'] / r['mass_min'], 1.15)
        self.assertNotEqual(r['mass_start'], r['mass_end'])          # Lenia does not conserve mass

    def test_focus_recentres_across_the_edge_without_changing_values(self):
        w = lenia.World(lenia.find(2, 'O2u'), (64, 64), at=(22, 22))
        w.A = np.roll(w.A, (32, 32), axis=(0, 1))                      # now it lies across the edge of the world
        f = lenia.focus(w.A, w.centre())
        self.assertLess(f.shape[0], 40)
        self.assertEqual(f.shape[0], f.shape[1])
        self.assertAlmostEqual(float(f.sum()), w.mass(), delta=.02 * w.mass())
        self.assertEqual(float(f.max()), float(w.A.max()))
        eco = lenia.World(lenia.find(2, 'O2u'), (160, 160), copies=5)
        self.assertEqual(eco.copies, 5)
        self.assertAlmostEqual(eco.mass(), 5 * lenia.find(2, 'O2u').cells.sum(), places=6)

    def test_a_3d_creature_holds_and_a_membrane_needs_its_own_world(self):
        r = lenia.survey(lenia.find(3, '4Gu2s'), 40)
        self.assertEqual(r['end'], 'présent')
        c = lenia.find(3, '4MePv')
        w = lenia.World(c, (64,) * 3)
        for _ in range(25):
            w.step()
        self.assertGreater(w.mass(), .5 * c.cells.sum())


class BaysWithTerrain(unittest.TestCase):
    def glider_at(self, cells, **params):
        s = new_world(24, 'bays', 'open', params)
        a = s.fields['a'].copy()
        c = cells + 8
        a[c[:, 2], c[:, 1], c[:, 0]] = 1
        return s.with_fields(a=a)

    def test_every_orientation_travels(self):
        kinds = bays.orientations()
        self.assertEqual(len(kinds), 24)
        for cells in kinds:
            s = self.glider_at(cells + 4)
            c0 = np.argwhere(s.fields['a'] > 0).mean(0)
            for _ in range(8):
                s = step(s)
            now = np.argwhere(s.fields['a'] > 0)
            self.assertEqual(len(now), 10)
            self.assertEqual(np.abs(now.mean(0) - c0).max(), 2)

    def wall(self, contact, density=1.):
        s = self.glider_at(bays._BASE, contact=contact)        # travels towards +x, +y
        solid = np.zeros(s.shape)
        solid[:, :, 13] = density
        return s.with_fields(solid=solid)

    def test_contact_decides_whether_life_meets_terrain(self):
        counts = {}
        for contact in (0, 1):
            s = self.wall(contact)
            for _ in range(40):
                s = step(s)
            counts[contact] = int((s.fields['a'][:, :, 14:] > 0).sum())
            if contact:
                self.assertEqual(int((s.fields['a'][:, :, 13] > 0).sum()), 0)
        self.assertEqual(counts[0], 10)                          # ignored: the glider is past the wall, whole
        self.assertEqual(counts[1], 0)                           # closed rock: nothing gets through

    def test_terrain_mass_in_the_count(self):
        empty = new_world(16, 'bays', 'open', {'contact': 2})
        solid = np.zeros(empty.shape)
        solid[8, 4:12, 4:12] = .7                                # a plate of density 0.7, no cell anywhere
        born = int(step(empty.with_fields(solid=solid)).fields['a'].sum())
        self.assertGreater(born, 0)                              # counted always: the plate alone gives birth
        quiet = new_world(16, 'bays', 'open', {'contact': 3}).with_fields(solid=solid)
        self.assertEqual(step(quiet).fields['a'].sum(), 0)       # counted at contact: alone it starts nothing
        a = np.zeros(empty.shape)
        a[9, 7, 7] = 1                                           # one cell on a lighter plate: 1 + 9 x 0.55 rounds to 6
        light = quiet.with_fields(a=a, solid=solid * (.55 / .7))
        after = step(light)
        self.assertGreater(after.fields['a'].sum(), 0)
        self.assertEqual(step(new_world(16, 'bays', 'open', {'contact': 1}).with_fields(a=a, solid=light.fields['solid'])).fields['a'].sum(), 0)
        self.assertIs(after.fields['solid'], light.fields['solid'])          # the terrain itself never changes

    def test_rule_4555(self):
        s = new_world(12, 'bays', 'open', {'rule': 1})
        a = np.zeros(s.shape)
        a[5, 5, 5:10] = 1                                        # five in a row: the cell beside the middle sees 3..5
        a[6, 5, 6:8] = 1
        out = step(s.with_fields(a=a)).fields['a']
        self.assertEqual(out[6, 6, 6], 1)                        # empty, 5 neighbours: born under 4555
        self.assertEqual(step(new_world(12, 'bays', 'open').with_fields(a=a)).fields['a'][6, 6, 6], 0)

    def test_structures_and_populate(self):
        a, heat = structures(32)
        b, _ = structures(32)
        np.testing.assert_array_equal(a, b)
        self.assertTrue(0 < (a > .05).mean() < .5 and a.max() <= 1 and heat.max() > 40)
        self.assertGreater(len(np.unique(np.round(a[a > 0], 2))), 10)        # differential density
        s = new_world(32, 'bays', 'structures')
        new, g, so = bays.populate(s, gliders=6, soups=2)
        self.assertEqual(g, 6)
        self.assertEqual(int((new.fields['a'] > 0)[new.fields['solid'] > .05].sum()), 0)
        c = bays.census(new)
        self.assertGreaterEqual(c['cells'], 60)
        self.assertAlmostEqual(c['terrain_mass'], float(a.sum()))
        new.validate()

    def test_eaten_terrain_becomes_heat_or_matter(self):
        base = new_world(16, 'bays', 'open', {'contact': 1})
        solid = np.zeros(base.shape)
        solid[8, 4:12, 4:12] = .6                                    # a plate
        a = np.zeros(base.shape)
        a[9, 6:9, 6:9] = 1                                           # live cells lying on it
        quiet = step(base.with_fields(solid=solid, a=a))
        np.testing.assert_array_equal(quiet.fields['solid'], solid)   # erode = 0: never eaten
        for erode in (1, 2):
            s = new_world(16, 'bays', 'open', {'contact': 1, 'erode': erode}).with_fields(solid=solid, a=a)
            t = step(s)
            lost = float(s.fields['solid'].sum() - t.fields['solid'].sum())
            self.assertGreater(lost, 0)
            self.assertGreaterEqual(t.fields['solid'].min(), 0)
            if erode == 1:                                           # heat: 40 degrees per unit of mass, gas untouched
                self.assertAlmostEqual(float(t.fields['heat'].sum() - s.fields['heat'].sum()), 40 * lost, places=9)
                self.assertAlmostEqual(t.gas(), s.gas(), places=9)
            else:                                                    # matter: terrain + gas is conserved
                self.assertAlmostEqual(t.gas() - s.gas(), lost, places=9)
                np.testing.assert_array_equal(t.fields['heat'], s.fields['heat'])
            empty = step(s.with_fields(a=np.zeros(s.shape)))          # no life next to it: nothing is eaten
            np.testing.assert_array_equal(empty.fields['solid'], solid)
            for _ in range(40):                                      # invariants hold over a run
                t = step(t)
            t.validate()

    def test_fate_says_what_the_next_step_does(self):
        s = self.glider_at(bays._BASE + 4)
        f, n = bays.fate(s)
        now, nxt = s.fields['a'] >= .5, step(s).fields['a'] >= .5
        np.testing.assert_array_equal(f == 1, nxt & ~now)
        np.testing.assert_array_equal(f == 3, now & ~nxt)
        self.assertTrue((n[f == 1] == 6).all())
        self.assertTrue(((n[f == 2] >= 5) & (n[f == 2] <= 7)).all())

    def test_projects_of_0_3_still_open(self):
        s = seed(new_world(8, 'flow', 'open'))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'a.zip'
            storage.save(path, [s])
            old = Path(d) / 'ancien.zip'
            with zipfile.ZipFile(path) as z, zipfile.ZipFile(old, 'w') as o:
                for n in z.namelist():
                    data = z.read(n)
                    if n == 'manifest.json':
                        m = json.loads(data)
                        for k in ('rule', 'contact'):
                            del m['snapshots'][0]['params'][k]
                        data = json.dumps(m).encode()
                    o.writestr(n, data)
            self.assertEqual(storage.load(old)[0][0].digest, s.digest)


if __name__ == '__main__':
    unittest.main()
