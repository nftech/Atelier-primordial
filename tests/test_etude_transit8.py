"""Study 8 on tiny worlds: the transit rule loses nothing, the control has the same capacity, the seals hold."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from primordial import etude_transit8 as T8, lumiere, regnes, univers3d as U


def preset():
    with open(Path(U.__file__).resolve().parent / 'data' / 'univers3d.json', encoding='utf-8') as f:
        return {p['name']: U.from_json(p['settings']) for p in json.load(f)}['Lagune']


def ledger(u):
    return u.total() - getattr(u, 'light_in', 0.) + getattr(u, 'heat_out', 0.)


class Transit(unittest.TestCase):
    def test_transit_moves_food_and_loses_nothing(self):
        u = U.Universe(T8.settings_for(preset(), 5, 'N', n=12), n=12)
        self.assertEqual(u.closed, (1, 0, 0))                            # the light axis is closed: a real dark half
        m0 = ledger(u)
        for _ in range(20):
            u.step()
        self.assertLess(abs(ledger(u) / m0 - 1), 1e-12)
        self.assertGreater(u.transit_moved, 0)
        self.assertEqual(len(u.transit_capacity), 20)

    def test_without_transit_the_world_is_the_one_of_before(self):
        a = U.Universe(T8.settings_for(preset(), 5, 'S', n=12), n=12)
        s = dict(regnes.ecosystem(preset(), regnes.KINGDOMS, 12, 5), murs=(1, 0, 0))
        b = U.Universe(s, n=12)
        for _ in range(10):
            a.step(), b.step()
        self.assertTrue(np.array_equal(a.A, b.A) and np.array_equal(a.F, b.F))
        self.assertFalse(hasattr(a, 'transit_moved'))

    def test_the_control_has_the_capacity_it_is_given_spread_evenly(self):
        n_world = U.Universe(T8.settings_for(preset(), 5, 'N', n=12), n=12)
        for _ in range(8):
            n_world.step()
        caps = list(n_world.transit_capacity)
        t = U.Universe(T8.settings_for(preset(), 5, 'T', caps, n=12), n=12)
        m0 = ledger(t)
        for _ in range(8):
            t.step()
        self.assertTrue(np.allclose(t.transit_capacity, caps))
        self.assertLess(abs(ledger(t) / m0 - 1), 1e-12)
        g = lumiere.transit(t)                                            # one more call: every open link carries the same
        vals = np.concatenate([x[t.link[ax] > 0] for ax, x in enumerate(g)])
        self.assertLess(vals.max() - vals.min(), 1e-12)

    def test_the_light_enters_by_the_high_side_so_the_low_half_is_the_dark_one(self):
        u = U.Universe(T8.settings_for(preset(), 5, 'S', n=12), n=12)
        F0, H0 = u.F.copy(), u.H.copy()
        lumiere.shine(u)
        d = (u.F - F0) + (u.H - H0)
        self.assertGreater(float(d[6:].sum()), float(d[:6].sum()))

    def test_the_whole_study_on_tiny_worlds_sealed_measured_then_opened(self):
        old = (T8.SIZE, T8.STEPS, T8.PHYSICS, T8.SEEDS_PER_PHYSICS)
        T8.SIZE, T8.STEPS, T8.PHYSICS, T8.SEEDS_PER_PHYSICS = 10, 20, [3, 4], 2
        self.addCleanup(lambda: [setattr(T8, k, v) for k, v in zip(('SIZE', 'STEPS', 'PHYSICS', 'SEEDS_PER_PHYSICS'), old)])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'root'
            (root / 'primordial').mkdir(parents=True)
            for s in T8.SCRIPTS:
                (root / s).write_text('x', encoding='utf-8')
            folder = Path(tmp) / 'etude8'
            T8.plan(folder)
            key = json.loads((folder / 'sealed' / 'cle.json').read_text(encoding='utf-8'))['cle']
            self.assertEqual(len(key), 12)
            self.assertFalse({r['graine'] for r in key.values()} & T8.earlier_seeds())
            with self.assertRaises(SystemExit):
                T8.run(folder)                                            # no seal, no world
            T8.seal(folder, root)
            T8.run(folder, size=10)
            self.assertEqual(sorted(p.name for p in (folder / 'runs').iterdir()), sorted(key))
            self.assertFalse(any('capac' in p.name or 'N' == p.name for p in (folder / 'runs').rglob('*')))
            T8.measure(folder)
            with self.assertRaises(FileExistsError):
                T8.measure(folder)                                        # nothing is written over
            report = T8.ouvrir(folder)
            self.assertEqual(report['departs'], 4)
            self.assertEqual(report['bras_S_avec_transit'], [])
            self.assertEqual(set(report['confirmatoire']), {'C1', 'C2', 'C3'})
            (folder / 'mesures.json').write_text('{}', encoding='utf-8')
            (folder / 'resultats.json').unlink()
            with self.assertRaises(SystemExit):
                T8.ouvrir(folder)                                         # measures changed after their fingerprint


if __name__ == '__main__':
    unittest.main()
