"""1.19.0: the Petri bench (banc.py), films and poles (plis.py), the drift-relative search (cherche_relatif.py),
the second replication criterion (replication_relative.py), and their launchers."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from primordial import banc, boite, cherche_planeurs as CP, cherche_relatif as CR, etats, plis, replication as RP
from primordial import replication_relative as RR

HERE = Path(__file__).resolve().parent.parent


def small_dish():
    name, s = RP.load('candidat_lagune')
    u = CP.world(s, 20, 11)
    for _ in range(20):
        u.step()
    return boite.cut_out(u)


class Bench(unittest.TestCase):
    def test_the_plan_codes_every_body_and_condition_once(self):
        key = banc.plan(['a', 'b', 'c'], 7)
        self.assertEqual(len(key), 12)
        seen = {(v['corps'], v['partenaires'], v['ressources']) for v in key.values()}
        self.assertEqual(len(seen), 12)
        self.assertEqual(key, banc.plan(['a', 'b', 'c'], 7))
        self.assertTrue(all(c.startswith('C') and len(c) == 4 for c in key))

    def test_a_dish_runs_in_every_condition_and_keeps_its_matter(self):
        dish = small_dish()
        self.assertIsNotNone(dish)
        for p, r in banc.CONDITIONS:
            out = banc.run(dish, p, r, steps=30, look=10)
            self.assertIsInstance(out['a1'], bool)
            if r == 'sans':
                self.assertAlmostEqual(out['matiere_fin'], out['matiere_debut'], delta=1e-9 * max(1., out['matiere_debut']))
            if p == 'sans':
                self.assertLessEqual(out['regles_gardees'], 1)

    def test_blind_batches_and_points_on_the_owners_pc(self):
        dish = small_dish()
        old = banc.STEPS, banc.LOOK
        banc.STEPS, banc.LOOK = 30, 10
        try:
            with tempfile.TemporaryDirectory() as d:
                data, out = Path(d) / 'data', Path(d) / 'out'
                data.mkdir()
                boite.save(dish, data / 'B01.npz')
                banc.write_plan({'C111': ('B01.npz', 'avec', 'sans'), 'C222': ('B01.npz', 'sans', 'riche')}, data)
                self.assertEqual(banc.read_plan(data)['C222'], ('B01.npz', 'sans', 'riche'))
                said = []
                self.assertEqual(banc.main(out, 'lot', data, size=1, say=said.append), 1)
                self.assertEqual(banc.main(out, 'lot', data, size=1, say=said.append), 1)
                self.assertEqual(banc.main(out, 'lot', data, size=1, say=said.append), 0)
                rows = [json.loads(p.read_text(encoding='utf-8')) for p in sorted((out / 'resultats').glob('*.json'))]
                self.assertEqual([r['code'] for r in rows], ['C111', 'C222'])
                self.assertNotIn('partenaires', rows[0])                 # a result carries its code, not its condition
                self.assertFalse(any('avec' in s or 'riche' in s for s in said))
                self.assertEqual(banc.main(out, 'points', data, say=said.append), 2)
                u, meta = etats.restore(out / 'points' / 'Aveugle_C111.npz')
                np.testing.assert_array_equal(u.A, boite.make_world(dish, 'nu', 'sans').A)
                self.assertEqual(meta['nom'], 'Aveugle C111')
        finally:
            banc.STEPS, banc.LOOK = old

    def test_the_launchers(self):
        cmd = (HERE / 'Atelier primordial.cmd').read_bytes().decode('ascii')
        windows = cmd[cmd.index('for %%W in ('):].split(')')[0]
        self.assertNotIn('banc', windows)                              # the bench writes its lines in the console
        self.assertLess(cmd.index('goto lancer_console'), cmd.index(':lancer_sans_console'))
        for name, arg in (('BANC_AVEUGLE.cmd', 'Atelier primordial.cmd" banc\r\n'), ('BANC_VUES.cmd', 'Atelier primordial.cmd" banc points\r\n')):
            text = (HERE / 'raccourcis' / name).read_bytes().decode('ascii')
            self.assertIn(arg, text)
            self.assertNotIn('powershell', text.lower())


class Beats(unittest.TestCase):
    # 1.19.2: the dish read one dip and one rise as a beat of half its window (« bat tous les 128 pas »).
    def test_a_real_beat_is_seen_a_single_dip_and_red_noise_are_not(self):
        t = np.arange(256)
        seen = dip = noise = 0
        for s in range(1, 41):
            g = np.random.default_rng(s)
            seen += boite.beat(1000 + 30 * np.sin(2 * np.pi * t / 40) + g.normal(0, 20, 256)) is not None
            dip += boite.beat(1000 - 300 * np.exp(-((t - 150) / 30.) ** 2) + g.normal(0, 5, 256)) is not None
            r = np.zeros(256)
            for i in range(1, 256):
                r[i] = .8 * r[i - 1] + g.normal()
            noise += boite.beat(r) is not None
        self.assertEqual(seen, 40)
        self.assertEqual(dip, 0)
        self.assertLessEqual(noise, 4)
        self.assertAlmostEqual(boite.beat(1000 + 80 * np.sin(2 * np.pi * t / 64)), 64.)

    def test_two_cycles_are_not_a_beat(self):
        t = np.arange(256)
        self.assertIsNone(boite.beat(1000 + 100 * np.sin(2 * np.pi * t / 128)))


class FilmsAndPoles(unittest.TestCase):
    def test_film_share_and_the_sign_test(self):
        d = np.zeros((24, 24, 24))
        d[10] = 1
        self.assertEqual(plis.film_share(d), 1.)
        g = np.indices((24, 24, 24)) - 12
        self.assertAlmostEqual(plis.film_share(((g ** 2).sum(0) <= 36).astype(float)), .383, places=2)
        self.assertAlmostEqual(plis.sign_flip([1, 2, 3, 1, 2])[1], 1 / 32)
        self.assertEqual(plis.holm([.01, .04, .03]), [True, False, False])

    def test_a_short_mover_is_followed_until_it_melts(self):
        m = plis.Movers()
        for i in range(12):
            occ = np.zeros((24, 24, 24), bool)
            if i < 10:
                occ[5:7, 5:7, 3 + i:5 + i] = True
            m.look(5 * i, occ)
        (row,) = m.summary((24,) * 3)
        self.assertEqual((row['fin_de_vie'], row['b1'], row['net']), ('fondu', True, 8.))


class Relative(unittest.TestCase):
    def test_a_path_is_taken_off_the_drift(self):
        path = [(t, np.array([1., 2., 3.]) + t / 10, 5, 1., 0, 0) for t in (10, 20, 30)]
        drift = {t: np.array([t / 10] * 3) for t in (10, 20, 30)}
        for (_, c, *_r) in CR.relative(path, drift):
            np.testing.assert_allclose(c, [1., 2., 3.])

    def test_side_by_side_worlds_give_the_same_trial(self):
        name, s = RP.load('candidat_lagune')
        a = CR.trial(s, seed=5, steps=40, every=10, n=16)
        b = CR.trial(s, seed=5, steps=40, every=10, n=16, workers=2)
        self.assertEqual(a[0], b[0])

    def test_the_first_criterion_is_unchanged_in_the_second_replication(self):
        name, s = RP.load('candidat_lagune')
        old = (RP.WARM, RP.WINDOW, RP.LOOK)
        RP.WARM, RP.WINDOW, RP.LOOK = 10, 40, 10
        try:
            first = RP.run_seed(s, 3, n=16)
            both, rel = RR.run_seed_both(s, 3, n=16, warm=10, window=40, look=10)
        finally:
            RP.WARM, RP.WINDOW, RP.LOOK = old
        self.assertEqual([round(m['net'], 9) for m in first], [round(m['net'], 9) for m in both])
        self.assertIsInstance(rel, list)


if __name__ == '__main__':
    unittest.main()
