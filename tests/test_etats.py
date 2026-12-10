"""Points de reprise: a world written to disk restarts exactly as it would have gone on."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from primordial import carnet, especes, etats, pile as PL, univers3d as U


def busy_cube(n=16):
    """A cube where everything that can change does: mutations, food and heat, terrain, CRISPR."""
    s = U.draw(np.random.default_rng(3))
    s.update(R=4., rate=.3, echanges={}, terrain=dict(U.TERRAIN), crispr=dict(acquisition=.5, coupe=.5, chaque=2))
    return U.Universe(s, n=n)


def busy_stack(n=12):
    a, b = U.draw(np.random.default_rng(3)), U.draw(np.random.default_rng(4))
    for r in (a, b):
        r['R'], r['rate'] = 4., .3
    a['echanges'] = {}
    return PL.Pile(dict(PL.new_settings([a, b], 'ouverte', seed=2), crispr=dict(acquisition=.5, coupe=.5, chaque=2)), n=n)


class Exact(unittest.TestCase):
    def check(self, u, before=10, after=12):
        for _ in range(before):
            u.step()
        with tempfile.TemporaryDirectory() as tmp:
            path, size = etats.save(u, etats.new_path(tmp, u.tick, 'essai'), 'essai', 'Essai')
            self.assertGreater(size, 0)
            v, meta = etats.restore(path)
        self.assertEqual((meta['pas'], meta['raison'], meta['nom']), (u.tick, 'essai', 'Essai'))
        for _ in range(after):
            u.step()
            v.step()
        self.assertEqual(u.tick, v.tick)
        for k in etats.ARRAYS:
            np.testing.assert_array_equal(getattr(u, k), getattr(v, k), err_msg=k)
        self.assertEqual(u.crispr.counts, v.crispr.counts)
        self.assertEqual(u.crispr.guides, v.crispr.guides)
        self.assertEqual(u.origins, v.origins)
        return u, v

    def test_a_cube_restarts_exactly(self):
        u, v = self.check(busy_cube())
        self.assertGreater(len(u.P), 3)                       # mutations happened after the point, the same ones
        self.assertGreater(u.crispr.counts['espaceurs'], 0)

    def test_a_stack_restarts_exactly(self):
        u, v = self.check(busy_stack())
        np.testing.assert_array_equal(u.row_room, v.row_room)
        self.assertEqual(v.barriers, ['ouverte'])

    def test_settings_changed_while_running_are_the_ones_kept(self):
        u = busy_cube()
        u.step()
        u.retune(dict(u.settings, theta=1.7, dt=.15))
        u.plant(u.P[0], u.Q[0], (8, 8, 8), origin=dict(nom='Venue de la banque', genre='Venue', epithete='bancaria'))
        self.check(u, before=3)
        v, _ = etats.restore(etats.save(u, Path(tempfile.mkdtemp()) / 'a.npz')[0])
        self.assertEqual((float(v.settings['theta']), float(v.settings['dt'])), (1.7, .15))
        self.assertIn('Venue de la banque', [o['nom'] for o in v.origins.values()])


class Files(unittest.TestCase):
    def test_never_written_over(self):
        u = busy_cube(n=12)
        with tempfile.TemporaryDirectory() as tmp:
            p1 = etats.save(u, etats.new_path(tmp, 0, 'x'))[0]
            p2 = etats.save(u, etats.new_path(tmp, 0, 'x'))[0]
            self.assertNotEqual(p1, p2)
            self.assertEqual(p2.name, 'etat_pas0000000_x_2.npz')
            with self.assertRaises(FileExistsError):
                etats.save(u, p1)

    def test_old_files_are_said_not_resumable(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp) / 'etat_final.npz'
            np.savez_compressed(old, A=np.zeros((3, 8, 8, 8)), G=np.zeros((8, 8, 8), int), pas=40)
            i = etats.info(old)
            self.assertFalse(i['resumable'])
            self.assertEqual((i['pas'], i['cote']), (40, 8))
            with self.assertRaises(ValueError) as e:
                etats.restore(old)
            self.assertIn('reprise exacte', str(e.exception))

    def test_the_notebook_keeps_points_and_its_end_state_is_one(self):
        u = busy_cube(n=12)
        with tempfile.TemporaryDirectory() as tmp:
            c = carnet.Carnet(tmp, 'Essai', 12, u.settings, origin='/ailleurs/etat_pas0000040.npz')
            path, size = c.checkpoint(u, 'debut', 'Essai')
            self.assertEqual(path.parent.name, 'etats')
            for _ in range(3):
                u.step()
            c.checkpoint(u, 'regulier')
            self.assertEqual((c.checkpoints, c.checkpoint_bytes > size), (2, True))
            c.close(u)
            folder = c.folder
            events = (folder / 'evenements.csv').read_text(encoding='utf-8')
            self.assertIn('point de reprise : etats/etat_pas0000000_debut.npz', events)
            self.assertIn('repris_de', json.loads((folder / 'reglages.json').read_text(encoding='utf-8')))
            end = folder / 'etat_final.npz'
            self.assertTrue(etats.info(end)['resumable'])
            with np.load(end, allow_pickle=False) as z:          # the keys the older readers use are still there
                np.testing.assert_array_equal(z['A'], u.A)
                np.testing.assert_array_equal(z['G'], u.G)
                self.assertEqual(int(z['pas']), 3)
            v, meta = etats.restore(end)
            self.assertEqual((v.tick, meta['raison']), (3, 'fin'))
            facts, species = especes.load_world(folder)       # the library still reads the world
            self.assertEqual(facts['cote'], 12)


if __name__ == '__main__':
    unittest.main()
