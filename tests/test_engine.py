"""Headless tests of the lab: invented content only, no network, no model."""
import hashlib
import io
import json
import tempfile
import tracemalloc
import os
import unittest
import zipfile
from pathlib import Path

import numpy as np

from primordial import budget, chemistry, kernels as K, observe, storage, world
from primordial.baloo_parts import matrice4d
from primordial.geometry import disc, plane, sample
from primordial.runner import Run
from primordial.world import InvariantError, new_world, seed, step

try:
    import scipy  # noqa: F401
    from tests import reference_core as ref
except Exception:
    ref = None


def run(s, n):
    for _ in range(n):
        s = step(s)
    return s


class Engines(unittest.TestCase):
    def test_bays_glider(self):
        s = seed(new_world(24, 'bays', 'open'), center=(8, 8, 8))
        start = np.argwhere(s.fields['a'] > 0)
        self.assertEqual(len(start), 10)
        np.testing.assert_array_equal(np.argwhere(run(s, 4).fields['a'] > 0), start + [0, 1, 1])

    def test_conservation(self):
        for mode in world.CONSERVATIVE:
            with self.subTest(mode=mode):
                s = seed(new_world(24, mode, 'fault', {'storm': .25}), center=(7, 12, 10))
                e = run(s, 60)
                self.assertAlmostEqual(e.mass(), s.mass(), places=8)
                self.assertAlmostEqual(e.gas(), s.gas(), places=8)
                e.validate()

    def test_pacman_walls(self):
        s = seed(new_world(12, 'bays', 'open', {'wrap': 1}), center=(4, 4, 4))
        self.assertTrue((run(s, 48).fields['a'] == s.fields['a']).all())      # once round the world, back where it started
        dead = seed(new_world(12, 'bays', 'open'), center=(4, 4, 4))
        self.assertFalse((run(dead, 48).fields['a'] == dead.fields['a']).all())
        for mode in world.CONSERVATIVE:
            with self.subTest(mode=mode):
                s = seed(new_world(16, mode, 'fault', {'wrap': 1, 'storm': .25}), center=(1, 8, 8))   # seeded against a wall
                e = run(s, 40)
                self.assertAlmostEqual(e.mass(), s.mass(), places=8)
                self.assertAlmostEqual(e.gas(), s.gas(), places=8)
                e.validate()
        a = np.zeros((6, 6, 6))
        a[:, :, 0] = 1                                              # matter against one wall
        free = np.zeros_like(a)
        self.assertEqual(K.transfer(a, free, a, .2)[:, :, -1].sum(), 0)              # dead walls: nothing on the far side
        through = K.transfer(a, free, a, .2, wrap=True)
        self.assertGreater(through[:, :, -1].sum(), 0)                               # Pac-Man walls: it comes out there
        self.assertAlmostEqual(through.sum(), a.sum())

    def test_lenia_bounds(self):
        a = run(seed(new_world(16, 'lenia')), 10).fields['a']
        self.assertTrue(((a >= 0) & (a <= 1)).all())

    @unittest.skipIf(ref is None, 'SciPy absent : pas de comparaison au noyau de référence')
    def test_parity_with_reference_core(self):
        """Same fields as the transmitted core after 35 steps (storm at 30 included)."""
        for mode in world.MODES:
            for terrain in ('fault', 'marsh'):
                with self.subTest(mode=mode, terrain=terrain):
                    w = ref.new_world(24, mode, terrain)
                    w.params['storm'] = .25
                    ref.seed(w, center=(7, 12, 10))
                    s = seed(new_world(24, mode, terrain, {'storm': .25}), center=(7, 12, 10))
                    for _ in range(35):
                        ref.step(w)
                    s = run(s, 35)
                    for k in world.FIELDS:
                        np.testing.assert_allclose(s.fields[k], w.fields[k], atol=1e-10, rtol=0)

    def test_convolution_matches_direct_sum(self):
        rng = np.random.default_rng(1)
        a = rng.random((9, 10, 11))
        k = K.shell()
        p = np.pad(a, 3)
        direct = sum(k[i, j, l] * p[i:i + 9, j:j + 10, l:l + 11] for i in range(7) for j in range(7) for l in range(7))
        np.testing.assert_allclose(K.convolve_shell(a), direct, atol=1e-12)

    def test_transfer_budget_and_barrier(self):
        a = np.zeros((3, 3, 3))
        a[1, 1, 1] = 1
        out = K.transfer(a, np.zeros_like(a), a, 100)
        self.assertAlmostEqual(out.sum(), 1)
        self.assertGreaterEqual(out.min(), 0)
        a = np.zeros((3, 3, 3))
        a[:, :, :1] = 1
        wall = np.zeros_like(a)
        wall[:, :, 1] = 1
        for _ in range(10):
            a = K.transfer(a, wall, a, .2)
        self.assertEqual(a[:, :, 2].sum(), 0)
        wall[1, 1, 1] = 0                       # an opening: passage becomes possible
        for _ in range(10):
            a = K.transfer(a, wall, a, .2)
        self.assertGreater(a[:, :, 2].sum(), 0)

    def test_snapshots_are_immutable_and_shared(self):
        s = seed(new_world(12, 'flow', 'fault'))
        with self.assertRaises(ValueError):
            s.fields['a'][0, 0, 0] = 1
        with self.assertRaises(TypeError):
            s.fields['a'] = None
        before = s.digest
        t = step(s)
        self.assertEqual(s.digest, before)
        self.assertIs(t.fields['solid'], s.fields['solid'])
        self.assertNotEqual(t.digest, before)

    def test_same_start_same_result(self):
        a = run(seed(new_world(16, 'chem', 'marsh')), 12)
        b = run(seed(new_world(16, 'chem', 'marsh')), 12)
        self.assertEqual(a.digest, b.digest)

    def test_broken_invariant_is_not_committed(self):
        s = seed(new_world(12, 'flow', 'open'))
        r = Run(s)
        real = K.transfer
        K.transfer = lambda a, *x, **k: real(a, *x, **k) * 1.01
        try:
            with self.assertRaises(InvariantError):
                step(s)
            self.assertEqual(r.advance(5), 0)
        finally:
            K.transfer = real
        self.assertIs(r.current, s)
        self.assertTrue(r.error)
        self.assertEqual(r.events[-1]['type'], 'invariant')


class Geometry(unittest.TestCase):
    def test_orthogonal_slices(self):
        z, y, x = np.indices((6, 6, 6))
        v = x + 10 * y + 100 * z
        for axis, expected in [('xy', v[3]), ('xz', v[:, 3, :]), ('yz', v[:, :, 3])]:
            np.testing.assert_array_equal(sample(v, plane(v.shape, axis, .5)), expected)

    def test_oblique_basis_and_outside(self):
        for a, b, r in [(0, 0, 0), (35, 55, 17), (90, 90, 90), (187, 132, 260)]:
            p = plane((24, 24, 24), 'oblique', 0, a, b, r)
            m = np.array([p['u'], p['v'], p['n']])
            np.testing.assert_allclose(m @ m.T, np.eye(3), atol=1e-12)
            self.assertTrue(p['valid'].any())
            self.assertTrue(np.isnan(sample(np.ones((24, 24, 24)), p)[~p['valid']]).all())

    def test_brush_has_no_duplicates(self):
        p = plane((16, 16, 16), 'oblique', 0, 20, 40, 10)
        v = disc(p, 14, 14, 4)
        self.assertEqual(len(v), len({tuple(r) for r in v}))
        self.assertTrue(((v >= 0) & (v < 16)).all())


class Observation(unittest.TestCase):
    def world(self):
        f = {k: np.zeros((8, 8, 8)) for k in world.FIELDS}
        f['a'][1, 1, 1], f['a'][1, 1, 2], f['a'][4, 4, 4] = .9, .8, .7
        return world.Snapshot(f, 'flowrt', 'open')

    def test_detect_does_not_change_the_world(self):
        s = self.world()
        d = s.digest
        labels, pts = observe.detect(s)
        self.assertEqual(len(pts), 2)
        self.assertEqual((pts[0].voxels, pts[0].exposed_faces), (2, 10))
        self.assertAlmostEqual(pts[0].mass, 1.7)
        self.assertEqual(pts[1].centroid_xyz, (4., 4., 4.))
        self.assertEqual(s.digest, d)
        self.assertEqual(len(observe.links(labels, labels)), 2)

    def test_poles_unknown_is_not_zero(self):
        p = observe.detect(self.world())[1][0]
        self.assertEqual(set(p.poles), set(matrice4d.POLES))
        self.assertTrue(all(m.intensity is None and m.provenance == () for m in p.poles.values()))
        with self.assertRaises(ValueError):
            observe.measure(p, 'sciences', .4)                     # no provenance
        q = observe.measure(p, 'sciences', .4, confidence=.5, provenance=('essai inventé',))
        self.assertIsNone(p.poles['sciences'].intensity)
        self.assertEqual(q.poles['sciences'].intensity, .4)
        self.assertIsNone(q.poles['arts'].intensity)

    def test_baloo_part_is_unchanged(self):
        here = Path(matrice4d.__file__)
        want = json.loads((here.parent / 'ORIGINE.json').read_text(encoding='utf-8'))['sha256']
        self.assertEqual(hashlib.sha256(here.read_bytes()).hexdigest(), want)

    def test_split_gives_two_candidates(self):
        self.assertEqual(len(observe.links(np.array([[[1, 1, 1]]]), np.array([[[1, 0, 2]]]))), 2)
        self.assertEqual(observe.links(np.array([[[1, 0, 0]]]), np.array([[[0, 0, 1]]])), [])

    def test_numpy_labelling_equals_scipy(self):
        rng = np.random.default_rng(3)
        mask = rng.random((14, 15, 16)) > .6
        a, na = observe.label6(mask, pure=True)
        b, nb = observe.label6(mask)
        self.assertEqual(na, nb)
        np.testing.assert_array_equal(a, b)

    def test_pointer_resolves_while_snapshot_is_held(self):
        s = self.world()
        r = Run(s)
        p = observe.detect(s)[1][0]
        self.assertEqual(int(observe.resolve(p, r).sum()), 2)
        self.assertIsNone(observe.resolve(p, Run(seed(new_world(8, 'flow', 'open')))))


class Chemistry(unittest.TestCase):
    def test_atom_balance(self):
        c = chemistry.example()
        self.assertFalse((c.E @ c.S).any())
        with self.assertRaises(ValueError):
            chemistry.Chemistry(('X', 'Y'), c.substances, (chemistry.Reaction('faux', (('X', 1),), (('XY', 1),)),))

    def test_competing_reactions_share_the_budget(self):
        c = chemistry.example()
        rng = np.random.default_rng(5)
        counts = rng.integers(0, 6, (4, 5, 5, 5))
        atoms = c.atom_totals(counts)
        again = counts.copy()
        for _ in range(20):
            counts, adv = c.react(counts)
            self.assertGreaterEqual(counts.min(), 0)
            np.testing.assert_array_equal(c.atom_totals(counts), atoms)
        for _ in range(20):
            again, _ = c.react(again)
        np.testing.assert_array_equal(counts, again)
        one = np.array([[1], [5], [0], [0]])                      # one X wanted by two reactions
        out, adv = c.react(one)
        self.assertEqual(adv[:2, 0].tolist(), [1, 0])               # declared order wins


class Budget(unittest.TestCase):
    def test_plan_refused_over_ceiling(self):
        e = budget.estimate(budget.Plan((128,) * 3, 'flowrt', 100, 1, memory_ceiling=512 * 1024 ** 2))
        self.assertFalse(e.ok)
        self.assertIn('Mémoire', e.reasons[0])
        ok = budget.estimate(budget.Plan((128,) * 3, 'flowrt', 100, 0, memory_ceiling=2 * 1024 ** 3))
        self.assertTrue(ok.ok, ok.reasons)
        self.assertIsNone(ok.seconds)
        self.assertFalse(budget.estimate(budget.Plan((24,) * 3, 'flow', 10 ** 6)).ok)
        self.assertFalse(budget.estimate(budget.Plan((24,) * 3, 'flow', 100, ms_per_step=60000.)).ok)
        self.assertIn('non mesurée', budget.text(ok))

    def test_measured_step_peak_is_within_the_estimate(self):
        for mode in world.MODES:
            with self.subTest(mode=mode):
                s = seed(new_world(32, mode, 'marsh'))
                step(s)
                tracemalloc.start()
                step(s)
                peak = tracemalloc.get_traced_memory()[1]
                tracemalloc.stop()
                self.assertLessEqual(peak, budget.STEP_FIELDS[mode] * 32 ** 3 * 8)

    def test_history_cost_counts_only_changing_fields(self):
        s = seed(new_world(16, 'flow', 'fault'))
        r = Run(s)
        self.assertEqual(r.advance(20, keep_every=5), 20)
        self.assertEqual(len(r.history), 5)
        self.assertTrue(all(h.fields['heat'] is s.fields['heat'] for h in r.history))
        self.assertIsNotNone(r.ms_per_step)


class Runs(unittest.TestCase):
    def test_intervention_starts_a_branch_and_keeps_the_ancestor(self):
        s = seed(new_world(12, 'flow', 'open'))
        r = Run(s)
        r.advance(3, keep_every=0)
        before = r.current
        a = before.fields['a'].copy()
        a[1, 1, 1] += .5
        new = r.intervene(before.with_fields(a=a), tool='pinceau', field='a', voxels=1)
        self.assertNotEqual(new.run_id, before.run_id)
        self.assertEqual(new.parent, before.digest)
        self.assertIn(before, r.history)
        self.assertEqual(r.events[-1]['type'], 'intervention')
        self.assertAlmostEqual(r.events[-1]['mass_after'] - r.events[-1]['mass_before'], .5)
        self.assertEqual(r.advance(2, should_stop=lambda: True), 0)


class Storage(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / 'essai.zip'

    def tearDown(self):
        self.dir.cleanup()

    def test_round_trip_and_no_overwrite(self):
        s = seed(new_world(12, 'chem', 'marsh'))
        r = Run(s)
        r.advance(6, keep_every=3)
        pts = observe.detect(r.current)[1]
        storage.save(self.path, r.history, pts, r.events)
        with self.assertRaises(storage.ProjectError):
            storage.save(self.path, r.history)
        snaps, points, events = storage.load(self.path)
        self.assertEqual([x.digest for x in snaps], [x.digest for x in r.history])
        self.assertEqual(len(points), len(pts))
        self.assertEqual(events[0]['type'], 'creation')
        with zipfile.ZipFile(self.path) as z:                      # static fields stored once
            self.assertLess(len(z.namelist()), 3 * 7)
        self.assertEqual(run(snaps[-1], 3).digest, run(r.history[-1], 3).digest)

    def _tamper(self, change):
        s = new_world(8, 'flow', 'open')
        storage.save(self.path, [s])
        out = Path(self.dir.name) / 'mauvais.zip'
        with zipfile.ZipFile(self.path) as z, zipfile.ZipFile(out, 'w') as o:
            items = {n: z.read(n) for n in z.namelist()}
            change(items)
            for n, d in items.items():
                o.writestr(n, d)
        return out

    def test_refuses_what_it_does_not_expect(self):
        def nan(items):
            name = next(n for n in items if n.startswith('arrays/'))
            a = np.load(io.BytesIO(items[name]))
            a = a.copy()
            a[0, 0, 0] = np.nan
            b = io.BytesIO()
            np.save(b, a)
            items[name] = b.getvalue()

        def pickle_(items):
            name = next(n for n in items if n.startswith('arrays/'))
            b = io.BytesIO()
            np.save(b, np.array([{'x': 1}], dtype=object), allow_pickle=True)
            items[name] = b.getvalue()

        def huge(items):
            m = json.loads(items['manifest.json'])
            m['snapshots'][0]['shape'] = [10 ** 6] * 3
            items['manifest.json'] = json.dumps(m).encode()

        def extra(items):
            items['../dehors.txt'] = b'x'

        def schema(items):
            items['manifest.json'] = items['manifest.json'].replace(b'primordial-projet/1', b'autre/9')

        def edited(items):
            m = json.loads(items['manifest.json'])
            m['snapshots'][0]['tick'] = 7
            items['manifest.json'] = json.dumps(m).encode()

        for change in (nan, pickle_, huge, extra, schema, edited):
            with self.subTest(change=change.__name__):
                with self.assertRaises(storage.ProjectError):
                    storage.load(self._tamper(change))
        self.path.write_bytes(b'pas un zip')
        with self.assertRaises(storage.ProjectError):
            storage.load(self.path)

    def test_slice_export_carries_source_voxels(self):
        s = seed(new_world(8, 'flow', 'open'))
        out = storage.export_slice_csv(Path(self.dir.name) / 'coupe.csv', s, plane(s.shape, 'oblique', 0, 30, 60))
        lines = out.read_text(encoding='utf-8').splitlines()
        self.assertIn(s.digest, lines[0])
        self.assertEqual(lines[1].split(',')[:5], ['ligne', 'colonne', 'x', 'y', 'z'])
        x, y, z = (int(v) for v in lines[2].split(',')[2:5])
        self.assertEqual(float(lines[2].split(',')[5]), float(s.fields['a'][z, y, x]))


class Launcher(unittest.TestCase):
    """The one-click files cannot run here (no Windows): only their form is checked."""

    def test_form_of_the_one_click_file(self):
        import re
        import subprocess
        import sys
        root = Path(__file__).resolve().parent.parent
        raw = (root / 'Atelier primordial.cmd').read_bytes()
        text = raw.decode('ascii')                                  # ASCII only
        self.assertEqual(raw.count(b'\n'), raw.count(b'\r\n'))        # Windows line ends
        labels = set(re.findall(r'^:(\w+)', text, re.M))
        targets = set(re.findall(r'(?:goto|call) :?(\w+)', text)) - {'eof'}
        self.assertEqual(targets - labels, set())
        self.assertNotIn('powershell', text.lower())
        check = root / 'outils' / 'verifier.py'
        out = subprocess.run([sys.executable, str(check)], capture_output=True, text=True)
        self.assertEqual((out.returncode, out.stdout.strip()), (0, sys.executable))
        self.assertTrue((root / 'requirements.txt').read_text().count('\n') >= 3)

    def test_one_file_to_start_and_the_shortcuts_folder(self):
        """1.22.0: one starter per system at the top; every other Windows file in raccourcis/, calling it with a word
        the kit knows. Windows open without a console; studies and tasks write in theirs and wait for a key."""
        import re
        root = Path(__file__).resolve().parent.parent
        self.assertEqual(sorted(p.name for p in root.glob('*.cmd')), ['Atelier primordial.cmd'])
        self.assertEqual(sorted(p.name for p in root.glob('*.sh')), ['atelier-primordial.sh'])
        engine = (root / 'Atelier primordial.cmd').read_bytes().decode('ascii')
        windows = re.search(r'for %%W in \(([^)]*)\) do if /i "%~1"=="%%W" goto fenetre', engine).group(1).split()
        self.assertIn('if "%~1"=="" goto fenetre', engine)               # no word: the launcher, without a console
        main = (root / 'primordial' / '__main__.py').read_text(encoding='utf-8')
        known = set(re.findall(r"what (?:==|in) \(?'(\w+)'", main)) | set(re.findall(r"'(\w+)'", main[main.index('def main'):]))
        self.assertTrue(set(windows) <= known, set(windows) - known)
        shortcuts = sorted((root / 'raccourcis').glob('*.cmd'))
        self.assertEqual(len(shortcuts), 27)                            # 1.29.0: the batches and the player, seven; 1.23.0: ESPACE_OUVERT.cmd; 1.24.0: the tournament's two; 1.25.2: the walk
        for f in shortcuts:
            raw = f.read_bytes()
            text = raw.decode('ascii')
            self.assertEqual(raw.count(b'\n'), raw.count(b'\r\n'), f.name)
            self.assertNotIn('powershell', text.lower())
            call = re.search(r'^for %%I in \("%~dp0\.\."\) do call "%%~fI\\Atelier primordial\.cmd" (\w+)', text, re.M)
            self.assertIsNotNone(call, f.name)
            word = call.group(1)
            self.assertIn(word, known, f.name)
            self.assertEqual(word not in windows, text.rstrip().endswith('pause'), f.name)   # a console task waits
        sh = (root / 'atelier-primordial.sh').read_text(encoding='utf-8')
        self.assertTrue(sh.startswith('#!/bin/sh') and 'exec .venv/bin/python -m primordial "$@"' in sh)
        self.assertTrue(os.access(root / 'atelier-primordial.sh', os.X_OK))

if __name__ == '__main__':
    unittest.main()
