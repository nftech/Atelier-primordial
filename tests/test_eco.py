"""The unified engine: every model as a population in one world, and the amino-acid soup."""
import unittest

import numpy as np

from primordial import amino, eco, kernels as K, lenia
from primordial.world import new_world, step


def solo_bays(field, steps):
    s = new_world(field.shape[0], 'bays', 'open').with_fields(a=field)
    for _ in range(steps):
        s = step(s)
    return s.fields['a']


class OneRuleForAll(unittest.TestCase):
    def test_each_model_alone_is_the_model_itself(self):
        c = lenia.find(3, '4Gu2s')
        e = eco.Eco(48, rng_seed=3)
        e.add_chan(c, 1)
        w = lenia.World(c, (48,) * 3)
        w.A[:] = e.state['fields'][0]
        for _ in range(8):
            e.step()
            w.step()
        np.testing.assert_allclose(e.state['fields'][0], w.A, atol=1e-12)        # Chan's rule, far from the walls
        e = eco.Eco(24, rng_seed=1, wrap=False)
        e.add_bays(0, gliders=3, soups=1)
        start = e.state['fields'][0]
        e.advance(12)
        np.testing.assert_array_equal(e.state['fields'][0], solo_bays(start, 12))

    def mixed(self, coupling, with_soup=False):
        e = eco.Eco(48, coupling=coupling, rng_seed=4, wrap=False)
        e.add_bays(0, gliders=12, soups=3)
        e.add_chan(lenia.find(3, '1Sp1l'), 1)
        if with_soup:
            e.add_amino(3000)
        return e

    def test_coupling_zero_means_they_pass_through_each_other(self):
        e = self.mixed(0.)
        cells, body = e.state['fields']
        w = lenia.World(lenia.find(3, '1Sp1l'), (48,) * 3)
        w.A[:] = body
        e.advance(10)
        for _ in range(10):
            w.step()
        np.testing.assert_array_equal(e.state['fields'][0], solo_bays(cells, 10))
        np.testing.assert_allclose(e.state['fields'][1], w.A, atol=1e-12)

    def test_coupling_makes_them_meet_and_weight_zero_is_not_felt(self):
        apart, together = self.mixed(0.), self.mixed(1.)
        apart.advance(10)
        together.advance(10)
        self.assertNotEqual(apart.masses()[0], together.masses()[0])
        soup = self.mixed(1., with_soup=True)
        self.assertEqual(soup.weights, [1., 1., 0.])                              # the soup starts unfelt
        soup.advance(10)
        np.testing.assert_array_equal(soup.state['fields'][0], together.state['fields'][0])
        soup.weights[2] = 1.
        soup.advance(3)
        together.advance(3)
        self.assertFalse(np.array_equal(soup.state['fields'][0], together.state['fields'][0]))

    def test_conserved_models_stay_conserved_and_rock_stays_closed(self):
        e = eco.Eco(32, 'structures', coupling=.5, erode=0, rng_seed=2)
        solid = e.state['solid'].copy()
        solid[10:14, 10:14, 10:14] = 1.                                           # a block of full rock
        e.state = {**e.state, 'solid': solid}
        e.add_flow(3)
        e.add_chem(3)
        e.add_bays(0, gliders=6, soups=2)
        e.add_amino(1500)
        m0 = e.masses()
        self.assertEqual(e.advance(30), 30)
        m = e.masses()
        self.assertAlmostEqual(m[0], m0[0], places=7)
        self.assertAlmostEqual(m[1], m0[1], places=6)
        self.assertEqual(m[3], m0[3])
        rock = solid >= K.SOLID
        for d in e.densities():
            self.assertEqual(float(d[rock].max()), 0.)
        np.testing.assert_array_equal(e.state['solid'], solid)                    # no erosion asked: terrain untouched

    def test_eaten_terrain_becomes_gas_or_heat(self):
        for mode in (1, 2):
            e = eco.Eco(32, 'structures', coupling=.25, erode=mode, rng_seed=2)
            t0, h0 = e.state['solid'].sum(), e.state['heat'].sum()
            e.step()
            self.assertEqual(e.state['solid'].sum(), t0)                          # nothing lives here: nothing is eaten
            e.add_bays(0, gliders=10, soups=6)
            e.add_flow(4)
            e.advance(25)
            lost = t0 - e.state['solid'].sum()
            self.assertGreater(lost, 0)
            if mode == 2:
                self.assertAlmostEqual(float(e.state['gas'].sum()), float(lost), places=6)
                self.assertEqual(e.state['heat'].sum(), h0)
            else:
                self.assertAlmostEqual(float(e.state['heat'].sum() - h0), 40 * float(lost), places=4)
                self.assertEqual(e.state['gas'].sum(), 0)

    def test_terrain_alone_starts_nothing(self):
        e = eco.Eco(32, 'structures', coupling=1., terrain_weight=1., rng_seed=2)
        e.add_bays(0, gliders=0, soups=0)
        e.advance(3)
        self.assertEqual(e.masses()[0], 0)

    def test_a_broken_invariant_keeps_the_last_state(self):
        e = eco.Eco(24, rng_seed=1)
        e.add_flow(2)
        before, real = e.state, K.transfer
        K.transfer = lambda a, *x, **k: real(a, *x, **k) * 1.01
        try:
            self.assertEqual(e.advance(5), 0)
        finally:
            K.transfer = real
        self.assertIs(e.state, before)
        self.assertIn('masse', e.error)

    def test_pacman_walls(self):
        """Leave by one face, come back by the opposite one: every model, same world."""
        c = lenia.find(3, '4Gu2s')
        e = eco.Eco(48, rng_seed=3)                                  # Pac-Man walls are the default
        self.assertTrue(e.wrap)
        e.add_chan(c, 1)
        across = np.roll(e.state['fields'][0], (20, 20, 20), axis=(0, 1, 2))     # push the creature across the corner
        e.state = {**e.state, 'fields': [across]}
        w = lenia.World(c, (48,) * 3)
        w.A[:] = across
        for _ in range(8):
            e.step()
            w.step()
        np.testing.assert_allclose(e.state['fields'][0], w.A, atol=1e-12)        # exactly Chan's own world
        m = lenia.find(3, '4MePv')                                   # a membrane: it only holds when it can join itself
        for wrap, holds in ((True, True), (False, False)):
            world = eco.Eco(64, rng_seed=1, wrap=wrap)
            field = np.zeros(world.shape)
            z, y, x = m.cells.shape
            field[(64 - z) // 2:(64 - z) // 2 + z, (64 - y) // 2:(64 - y) // 2 + y, (64 - x) // 2:(64 - x) // 2 + x] = m.cells
            world._add(eco.Pop('membrane', 'lenia', (255, 255, 255), dict(creature=m)), field)
            world.advance(30)
            self.assertEqual(world.masses()[0] > .5 * m.cells.sum(), holds)
        e = eco.Eco(16, rng_seed=1)
        e.add_bays(0, gliders=1, soups=0)
        start = e.state['fields'][0]
        e.advance(64)                                                # 4 steps per voxel, 16 voxels: once round the world
        np.testing.assert_array_equal(e.state['fields'][0], start)
        e = eco.Eco(32, 'structures', coupling=.5, erode=2, rng_seed=2)
        e.add_flow(3)
        e.add_chem(2)
        e.add_amino(1500)
        m0, t0 = e.masses(), e.state['solid'].sum()
        self.assertEqual(e.advance(25), 25)
        self.assertAlmostEqual(e.masses()[0], m0[0], places=7)
        self.assertAlmostEqual(e.masses()[1], m0[1], places=6)
        self.assertAlmostEqual(float(e.state['solid'].sum() + e.state['gas'].sum()), float(t0), places=6)
        self.assertTrue(amino.check(e.state['fields'][2], wrap=True))
        with self.assertRaises(ValueError):
            eco.Eco(33)                                              # the side must be even

    def test_preset_and_memory(self):
        e = eco.preset(64)
        self.assertEqual([p.kind for p in e.pops], ['bays', 'lenia', 'lenia', 'lenia', 'flow', 'amino'])
        small = eco.preset(32)                                   # too small for Chan's creatures: it says what it holds
        self.assertNotIn('lenia', [p.kind for p in small.pops])
        self.assertEqual(e.advance(3), 3)
        self.assertIsNone(e.error)
        self.assertEqual(len(e.log), 4)
        kinds = [p.kind for p in e.pops]
        self.assertLess(eco.memory(64, kinds), eco.memory(128, kinds))
        self.assertGreater(eco.memory(64, kinds), eco.memory(64, kinds[:1]))
        with self.assertRaises(ValueError):
            eco.Eco(512)


class AminoAcids(unittest.TestCase):
    def test_every_peptide_bond_balances_its_atoms(self):
        self.assertEqual(len(amino.AMINO), 20)
        self.assertEqual(len({a[1] for a in amino.AMINO}), 20)
        for i in range(20):
            for j in range(20):
                self.assertTrue(amino.peptide_bond_is_balanced(i, j))
        self.assertEqual(tuple(amino.FORMULA[0]), (2, 5, 1, 2, 0))               # glycine C2H5NO2
        self.assertEqual(tuple(amino.FORMULA[8]), (11, 12, 2, 2, 0))             # tryptophan C11H12N2O2

    def run_soup(self, seed=5, steps=150):
        rng = np.random.default_rng(seed)
        solid = np.zeros((24,) * 3)
        solid[:, :, 12] = 1.                                                      # a wall of full rock
        heat = np.full((24,) * 3, 60.)
        s = amino.new_soup(solid.shape, 1500, solid, rng)
        start = s
        for _ in range(steps):
            s = amino.step(s, solid, heat, rng)
        return start, s, solid

    def test_invariants_hold_through_a_run(self):
        start, s, solid = self.run_soup()
        self.assertTrue(amino.check(s))
        np.testing.assert_array_equal(s.atoms(), start.atoms())                   # no atom made or lost
        np.testing.assert_array_equal(np.sort(s.typ), np.sort(start.typ))
        self.assertEqual(s.water, s.bonds())
        self.assertGreater(s.bonds(), 50)
        self.assertFalse((s.grid[:, :, 12] >= 0).any())                           # nothing in the rock
        rng = np.random.default_rng(2)                                            # Pac-Man walls: bonds may span a face
        w = amino.new_soup((16,) * 3, 900, None, rng)
        hot = np.full((16,) * 3, 60.)
        for _ in range(80):
            w = amino.step(w, np.zeros((16,) * 3), hot, rng, wrap=True)
        self.assertTrue(amino.check(w, wrap=True))
        far = np.abs(w.pos[w.c_to >= 0] - w.pos[w.c_to[w.c_to >= 0]]).max(axis=1)
        self.assertTrue((far == 15).any())                                        # some bond does cross a wall
        self.assertFalse(np.array_equal(s.pos, start.pos))
        lab, length = s.chains()
        self.assertGreaterEqual(int(length.max()), 3)
        self.assertEqual(int((length == 1).sum()), int(((s.c_to < 0) & (s.n_to < 0)).sum()))
        self.assertIs(start.pos, start.pos)
        self.assertEqual(start.bonds(), 0)                                        # the starting soup was not changed

    def test_same_seed_same_soup(self):
        a, b = self.run_soup(steps=40)[1], self.run_soup(steps=40)[1]
        np.testing.assert_array_equal(a.pos, b.pos)
        np.testing.assert_array_equal(a.c_to, b.c_to)

    def test_dry_and_hot_joins_wet_cuts(self):
        rng = np.random.default_rng(1)
        shape = (16,) * 3
        solid, hot, cold = np.zeros(shape), np.full(shape, 60.), np.full(shape, 25.)
        dry = amino.Params(wet_period=0, cut=0.)                                  # half wet, never cut
        s = amino.new_soup(shape, 800, solid, rng)
        a = b = s
        for _ in range(30):
            a = amino.step(a, solid, hot, rng, dry)
            b = amino.step(b, solid, cold, rng, dry)
        self.assertGreater(a.bonds(), 2 * b.bonds())                              # heat joins
        cutting = amino.Params(wet_period=0, form=0., cut=.5)
        c = a
        for _ in range(20):
            c = amino.step(c, solid, hot, rng, cutting)
        self.assertLess(c.bonds(), a.bonds() // 10)                               # water cuts
        self.assertEqual(c.water, c.bonds())


class NoRoom(unittest.TestCase):
    def test_no_empty_population_when_the_cube_is_full(self):
        from primordial import eco as E
        e = E.Eco(side=16, terrain='none', rng_seed=1)
        e.state['solid'][:] = 1.                       # nothing is free
        with self.assertRaises(ValueError):
            e.add_bays(0, gliders=5, soups=1)
        self.assertEqual(len(e.pops), 0)


if __name__ == '__main__':
    unittest.main()
