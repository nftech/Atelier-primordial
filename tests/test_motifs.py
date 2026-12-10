"""Motifs: small groups of another rule inside a body, found, followed and measured on made-up worlds."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from primordial import corps, motifs as M, univers3d as U


def world(n=32, host=(16, 16, 16), radius=10, guest=None, g=2, closed=(0, 0, 0)):
    """A ball of rule 0 (the host); a small cube of rule 1 around `guest`."""
    x = np.stack(np.meshgrid(*[np.arange(n)] * 3, indexing='ij'), axis=-1).astype(float)
    rel = x - np.array(host, float)
    for ax in range(3):
        if not closed[ax]:
            rel[..., ax] = (rel[..., ax] + n / 2) % n - n / 2
    total = ((rel ** 2).sum(axis=-1) <= radius ** 2).astype(float)
    G = np.zeros((n, n, n), np.int32)
    if guest is not None:
        idx = [np.arange(int(guest[a]) - g // 2, int(guest[a]) - g // 2 + g) % n for a in range(3)]
        G[np.ix_(*idx)] = 1
    return total, G


def fake(total, G, tick, flow=None, closed=(0, 0, 0)):
    return SimpleNamespace(G=G, tick=tick, last_flow=flow, closed=closed, parent=np.array([-1, -1]),
                           P=np.random.default_rng(0).random((2, 9)), Q=np.random.default_rng(1).random((2, 9)))


def look(m, total, G, tick, flow=None, closed=(0, 0, 0)):
    lab = corps.label(total > corps.THR, closed)
    names = {k: f'corps{k}' for k in np.unique(lab[lab > 0]).tolist()}
    centres = {f'corps{k}': corps.centre_walls(lab == k, closed) for k in names}
    m.look(fake(total, G, tick, flow, closed), lab, names, total, centres, closed)


class Finding(unittest.TestCase):
    def test_a_guest_inside_is_found_and_one_at_the_edge_or_too_big_is_not(self):
        total, G = world(guest=(16, 16, 16))
        lab = corps.label(total > corps.THR)
        found = M.find(total, G, lab)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]['rule'], 1)
        self.assertEqual(found[0]['host_rule'], 0)
        self.assertEqual(found[0]['size'], 8)
        self.assertAlmostEqual(found[0]['inside'], 1.)
        np.testing.assert_allclose(found[0]['centre'], [15.5] * 3, atol=1e-9)
        total, G = world(guest=(16, 16, 26), g=3)               # on the skin: a third of its faces touch the outside
        self.assertEqual(M.find(total, G, corps.label(total > corps.THR)), [])
        total, G = world(guest=(16, 16, 16), g=12)               # a third of the ball: not a motif, a part
        self.assertEqual(M.find(total, G, corps.label(total > corps.THR)), [])

    def test_a_guest_across_an_open_wall_is_one_motif(self):
        total, G = world(host=(16, 16, 0), guest=(16, 16, 0))
        found = M.find(total, G, corps.label(total > corps.THR))
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]['size'], 8)
        c = found[0]['centre'][2]
        self.assertTrue(c > 31 or c < 1, c)                     # its centre sits on the wall


class Following(unittest.TestCase):
    def test_a_motif_crossing_its_host_carried_by_its_matter(self):
        m = M.Motifs()
        for t in range(8):                                       # one cell every 10 steps, through the ball
            z = 10 + 2 * t
            total, G = world(guest=(16, 16, z))
            flow = np.zeros((32, 32, 32, 3))
            flow[..., 2] = .1                                    # its matter goes the same way, as fast
            look(m, total, G, 20 * t, flow)
        followed = m.followed((32,) * 3)
        self.assertEqual(len(followed), 1)
        f = followed[0]
        self.assertEqual(f['regards'], 8)
        self.assertAlmostEqual(f['parcours'], 12., places=6)          # 14 cells; each end averaged over two looks
        self.assertLess(f['a_travers'], 1e-9)                     # carried: it does not go through its matter
        self.assertFalse(f['traverse'])
        self.assertTrue(f['organite'])
        self.assertEqual(f['courant'], 'porté par le courant')
        self.assertAlmostEqual(f['vitesse'], 10., places=6)       # cells per 100 steps
        total, G = world()                                       # it is gone: it ends, as an organite
        look(m, total, G, 200)
        done = m.take()
        self.assertEqual(len(done), 1)
        self.assertEqual(m.summary()['organites'], 1)
        self.assertEqual(m.summary()['traversent'], 0)
        self.assertEqual(len(done[0]['P']), 9)
        img = M.picture(done[0])
        self.assertEqual(img.ndim, 3)
        self.assertGreater(img.shape[0], 100)

    def test_a_motif_whose_matter_stays_is_a_wave_and_a_still_one_is_not_an_organite(self):
        m = M.Motifs()
        for t in range(7):
            total, G = world(guest=(16, 16, 10 + 2 * t))
            look(m, total, G, 20 * t, np.zeros((32, 32, 32, 3)))  # the rule moves, its matter does not
        wave = m.followed((32,) * 3)[0]
        self.assertEqual(wave['courant'], 'onde')
        self.assertAlmostEqual(wave['a_travers'], 12., places=6)
        self.assertTrue(wave['traverse'])                         # through its matter, further than the host's radius
        still = M.Motifs()
        for t in range(6):
            total, G = world(guest=(16, 16, 16))
            look(still, total, G, 20 * t)
        f = still.followed((32,) * 3)[0]
        self.assertEqual(f['courant'], 'immobile')
        self.assertFalse(f['organite'])
        self.assertEqual(still.finish(None, (32,) * 3), [])

    def test_shaking_in_place_is_not_a_journey_and_a_doubtful_match_is_not_guessed(self):
        m = M.Motifs()
        rng = np.random.default_rng(5)
        for t in range(100):                                     # looked at every step, shaking by a cell
            total, G = world(guest=(16 + rng.integers(-1, 2), 16 + rng.integers(-1, 2), 16 + rng.integers(-1, 2)))
            look(m, total, G, t)
        f = m.followed((32,) * 3)
        self.assertEqual(len(f), 1)
        self.assertGreaterEqual(f[0]['duree'], 60)
        self.assertLess(f[0]['parcours'], 3)
        self.assertFalse(f[0]['organite'])
        m = M.Motifs()
        total, G = world(guest=(16, 16, 16))
        look(m, total, G, 0)
        _, Ga = world(guest=(16, 16, 13))                        # then two of its rule, as close on each side
        _, Gb = world(guest=(16, 16, 19))
        look(m, total, np.maximum(Ga, Gb), 20)
        self.assertEqual(m.summary()['vus'], 3)                  # the first one ended; two new ones began
        self.assertEqual(len(m.followed((32,) * 3, least=1)), 2)

    def test_a_host_renamed_is_not_a_passage(self):
        m = M.Motifs()
        for t in range(6):
            total, G = world(guest=(16, 16, 12 + 2 * t))
            lab = corps.label(total > corps.THR)
            name = 'A' if t < 3 else 'B'                         # the same body, renamed (as after a fusion)
            m.look(fake(total, G, 20 * t), lab, {1: name}, total, {name: corps.centre_walls(lab == 1)})
        f = m.followed((32,) * 3)[0]
        self.assertEqual(f['changements_hote'], 0)
        self.assertEqual(f['hote'], 'B')

    def test_two_motifs_of_the_same_rule_are_kept_apart(self):
        m = M.Motifs()
        for t in range(4):
            total, G = world(guest=(16, 12, 12 + t))
            _, G2 = world(guest=(16, 20, 20 - t))
            look(m, total, np.maximum(G, G2), 20 * t)
        f = m.followed((32,) * 3)
        self.assertEqual(len(f), 2)
        self.assertEqual(sorted(x['regards'] for x in f), [4, 4])
        self.assertEqual(m.summary()['vus'], 2)


class KeptAndShown(unittest.TestCase):
    def test_the_notebook_keeps_organites_never_over_and_the_bank_reads_them(self):
        from primordial import carnet
        from primordial.app import banque_motifs as B
        m = M.Motifs()
        for t in range(8):
            total, G = world(guest=(16, 16, 10 + 2 * t))
            look(m, total, G, 20 * t)
        done = m.finish(fake(*world(), 200), (32,) * 3)
        self.assertEqual(len(done), 1)
        s = U.draw(np.random.default_rng(2))
        with tempfile.TemporaryDirectory() as d:
            c = carnet.Carnet(d, 'essai', 32, s)
            written = c.motifs(done)
            self.assertEqual(sorted(x.suffix for x in written), ['.json', '.npz', '.png'])
            self.assertEqual(c.motifs(done), [])                    # never written over
            c.close(None)
            got = B.read(d)
            self.assertEqual(len(got), 1)
            facts = got[0][1]
            self.assertTrue(facts['mesures']['organite'])
            self.assertEqual(len(facts['chemin']), 8)
            self.assertIn('motif 1', B.title(facts))
            self.assertIn('ligne droite', B.details(facts))
            kept = np.load(written[[x.suffix for x in written].index('.npz')])
            self.assertEqual(kept['motif'].sum(), 8)
            self.assertEqual(B.read(Path(d) / 'rien'), [])

    def test_the_window_text_and_the_colour_mode(self):
        from primordial.app.vivant import motif_text
        m = M.Motifs()
        for t in range(4):
            total, G = world(guest=(16, 16, 12 + 2 * t))
            look(m, total, G, 20 * t)
        text = motif_text(dict(motifs_resume=m.summary(), motifs=m.followed((32,) * 3), motifs_recents=[]))
        self.assertIn('1 motifs suivis', text)
        self.assertIn('motif 1 : règle 1', text)
        self.assertIn('motifs', U.SHOWS)
        s = U.draw(np.random.default_rng(3))
        u = U.Universe(s, n=16)
        u.step()
        u.motif_marks = [(int(u.G[8, 8, 8]), np.array([8., 8., 8.]), 3.)]
        img = u.rgba(show='motifs')
        self.assertEqual(img.shape, (16, 16, 16, 4))
        mine = M.mask(u.G, u.A.sum(axis=0), u.motif_marks)
        if mine.any() and (~mine & (u.A.sum(axis=0) > .5)).any():
            self.assertGreater(img[mine, 3].mean(), img[~mine & (u.A.sum(axis=0) > .5), 3].mean())


class InTheWorld(unittest.TestCase):
    def test_bodies_follow_motifs_in_a_real_world(self):
        s = U.draw(np.random.default_rng(3))
        s['R'], s['rate'] = 4., 0.
        u = U.Universe(s, n=24)
        b = corps.Bodies(every=1)
        for _ in range(6):
            u.step()
            b.look(u)
        self.assertIsInstance(b.motifs.summary()['vus'], int)
        for f in b.motifs.followed(u.G.shape, u.closed):
            self.assertIn(f['courant'], ('porté par le courant', 'onde', 'entre les deux', 'immobile'))


if __name__ == '__main__':
    unittest.main()
