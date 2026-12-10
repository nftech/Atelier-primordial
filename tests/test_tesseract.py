"""The tesseract world: eight territories, walls that are doors."""
import unittest

import numpy as np

from primordial import bays, tesseract as T
from primordial.baloo_parts import matrice4d as M
from primordial.world import new_world, step


class Geometry(unittest.TestCase):
    def test_baloo_gives_the_numbers_of_a_tesseract(self):
        self.assertEqual(len(M.POLES), 4)                                  # four dimensions
        self.assertEqual(sum(len(v) for v in M.POLARITY_AXES.values()), 8)  # eight bounding cubes
        self.assertEqual(len(M.PRIMITIVES), 6)                             # six pairs of dimensions
        self.assertEqual(len(M.DERIVATIVES), 12)                           # twelve ordered pairs
        self.assertEqual([T.name(c) for c in (0, 7)], ['arts · tradition', 'techniques · automatise'])

    def test_six_doors_each_never_the_opposite_and_they_work_both_ways(self):
        n = 6
        for c in range(8):
            seen = set()
            for axis in range(3):
                for d in (-1, 1):
                    for a in range(n):
                        for b in range(n):
                            idx = [a, b]
                            idx.insert(axis, n - 1 if d > 0 else 0)
                            c2, i2 = T.step_out(c, tuple(idx), axis, d, n)
                            seen.add(c2)
                            back = {T.step_out(c2, i2, ax, dd, n) for ax in range(3) for dd in (-1, 1)}
                            self.assertIn((c, tuple(idx)), back)
            self.assertEqual(len(seen), 6)
            self.assertNotIn(T.opposite(c), seen)
            self.assertNotIn(c, seen)

    def test_straight_ahead_crosses_four_territories_and_comes_back(self):
        n = 6
        c, i, axis, d, seen = 0, (2, 3, 0), 2, 1, [0]
        for _ in range(4 * n):
            c2, i2 = T.step_out(c, i, axis, d, n)
            if c2 != c:
                axis, d = next((a, -dd) for a in range(3) for dd in (-1, 1) if T.step_out(c2, i2, a, dd, n) == (c, i))
                seen.append(c2)
            c, i = c2, i2
        self.assertEqual((c, i), (0, (2, 3, 0)))
        self.assertEqual(seen, [0, 7, 1, 6, 0])            # arts-tradition, techniques-automatise, arts-experimentation, techniques-manuel
        self.assertEqual(seen[2], T.opposite(0))

    def test_ghost_layers_are_exactly_what_lies_behind_each_door(self):
        n, g = 5, 2
        rng = np.random.default_rng(1)
        arrays = [rng.random((n, n, n)) for _ in range(8)]
        for c in range(8):
            p = T.pad(arrays, c, g)
            np.testing.assert_array_equal(p[g:-g, g:-g, g:-g], arrays[c])
            self.assertEqual(p[0, 0, 0], 0)                                    # corners and edges: nothing there
            self.assertEqual(float(np.abs(p[:g, :g, g:-g]).max()), 0)
            for axis in range(3):
                for d in (-1, 1):
                    for a in range(n):
                        for b in range(n):
                            idx = [a, b]
                            idx.insert(axis, n - 1 if d > 0 else 0)
                            c2, i2 = T.step_out(c, tuple(idx), axis, d, n)
                            ghost = [x + g for x in idx]
                            ghost[axis] += d
                            self.assertEqual(p[tuple(ghost)], arrays[c2][i2])
        net = T.unfold(arrays, 3)
        self.assertEqual(net.shape, (4 * n, 3 * n, 3 * n))
        self.assertAlmostEqual(float(net.sum()), float(sum(a.sum() for a in arrays)))     # every territory once
        self.assertEqual(sorted(T.where_in_net(3)), list(range(8)))

    def test_a_wall_carries_a_primitive_and_crossing_it_is_a_derivative(self):
        self.assertEqual(T.wall(0, 2), ('formaliser', 'diagramme_testable'))        # arts -> sciences
        self.assertEqual(T.wall(3, 1), ('formaliser', 'preuve_visuelle'))           # sciences -> arts
        self.assertEqual(T.wall(5, 6), ('operationaliser', 'procedure_explicite'))  # savoirs -> techniques
        with self.assertRaises(ValueError):
            T.wall(0, 1)                                                             # opposite ends: no shared wall
        used = {T.wall(c, d)[1] for c in range(8) for d in range(8) if d not in (c, T.opposite(c))}
        self.assertEqual(used, set(M.DERIVATIVES))                                   # all twelve, no other


class Life(unittest.TestCase):
    def bare(self, doors=True, coupling=0.):
        t = T.Tesseract(16, coupling=coupling, erode=0, doors=doors)
        t.state = {**t.state, 'solid': [np.zeros(t.shape) for _ in range(8)]}       # no terrain: only the geometry acts
        return t

    def with_glider(self, doors):
        t = self.bare(doors)
        f = [np.zeros(t.shape) for _ in range(8)]
        cells = bays._BASE + np.array([11, 8, 8])               # travels towards +x: through the wall of array axis 2
        f[0][cells[:, 2], cells[:, 1], cells[:, 0]] = 1
        t._add(T.Pop('planeur', 'bays', (255, 190, 60), dict(rule=0)), f)
        return t

    def test_inside_a_territory_it_is_plain_bays(self):
        t = self.with_glider(True)
        start = t.state['fields'][0][0]
        t.advance(8)
        s = new_world(16, 'bays', 'open').with_fields(a=start)
        for _ in range(8):
            s = step(s)
        np.testing.assert_array_equal(t.state['fields'][0][0], s.fields['a'])

    def test_a_glider_goes_through_a_door_whole(self):
        t = self.with_glider(True)
        self.assertEqual(t.advance(40), 40)
        per = [int(x) for x in t.masses()[0]]
        self.assertEqual(sum(per), 10)                           # still one glider
        self.assertEqual(per[0], 0)                              # it has left arts-tradition
        there = int(np.argmax(per))
        self.assertIn(there, {c for c in range(8) if c not in (0, T.opposite(0))})
        shut = self.with_glider(False)
        shut.advance(40)
        self.assertEqual(sum(shut.masses()[0][1:]), 0)           # doors shut: nothing ever leaves

    def test_territories_are_not_alike_and_erosion_keeps_its_books(self):
        t = T.preset(32)
        terrain = [round(float(s.sum()), 3) for s in t.state['solid']]
        self.assertEqual(len(set(terrain)), 8)
        self.assertEqual(len({nat['heat'] for nat in T.NATURES}), 6)
        self.assertEqual(terrain[2], 0)                          # the bare one
        before = sum(s.sum() for s in t.state['solid'])
        self.assertEqual(t.advance(6), 6)
        self.assertIsNone(t.error)
        after = sum(s.sum() for s in t.state['solid']) + sum(g.sum() for g in t.state['gas'])
        self.assertAlmostEqual(float(after), float(before), places=5)
        self.assertLess(sum(s.sum() for s in t.state['solid']), before)
        k = [p.kind for p in t.pops].index('amino')
        bonds = [x.bonds() for x in t.state['fields'][k]]
        self.assertTrue(all(x.water == x.bonds() for x in t.state['fields'][k]))
        self.assertGreater(sum(bonds), 0)


if __name__ == '__main__':
    unittest.main()
