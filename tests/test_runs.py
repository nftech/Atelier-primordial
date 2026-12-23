"""Recorded runs, the four batches and the universal player (1.29): a run says what the engine measured, a damaged file is
refused, an address means one world, a mined world is recorded without changing it, a page holds its runs whole."""
import base64
import json
import os
import re
import tempfile
import unittest
from pathlib import Path

import numpy as np

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from primordial import lots, runs  # noqa: E402


class Files(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.seen = {}

        def see(t, u, travel):
            cls.seen[t] = (np.array(u.A), np.array(u.last_energy) if t else None)
        cls.path = lots.record(lots.read_address('planeur/Y015'), Path(cls.tmp.name) / 'a.atelier', 20, 5, see=see)
        cls.run_ = runs.Run(cls.path)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_positions_come_back(self):
        for idx in ([], [0], [0, 1, 2], [5, 200, 20000, 2500000, 2500001]):
            i = np.array(idx, np.int64)
            self.assertEqual(list(runs.unpack_gaps(runs.pack_gaps(i))), idx)

    def test_the_matter_is_the_engines(self):
        r = self.run_
        self.assertEqual(r.steps, [0, 5, 10, 15, 20])
        A, e = self.seen[20]
        T = A.sum(0)
        a = r.volume(4)[..., 3] / 255.
        k = float(np.median(a[(a > .2) & (a < .9)] / T[(a > .2) & (a < .9)]))           # one scale for the whole cube
        self.assertLess(np.abs(a - np.clip(T * k, 0, 1)).max(), .02)
        idx, L = r.cells(4)
        flat = A.reshape(3, -1)[:, idx]
        dense = L['A'] > 60
        self.assertGreater((np.stack([L[c] for c in 'RGB'])[:, dense].argmax(0) == flat[:, dense].argmax(0)).mean(), .99)
        clear = dense & (np.abs(e.ravel()[idx]) > .2 * np.abs(e).max())
        self.assertGreater((np.sign(L['E'][clear].astype(int) - 128) == np.sign(e.ravel()[idx][clear])).mean(), .99)

    def test_every_view_keeps_the_matter(self):
        for v in runs.VIEWS:
            vol = self.run_.volume(3, v)
            self.assertEqual(vol.shape, (32, 32, 32, 4))
            self.assertTrue((vol[..., :3] <= vol[..., 3:4]).all(), v)                   # the colour multiplied by the opacity
            if v not in ('rouge', 'vert', 'bleu'):
                np.testing.assert_array_equal(vol[..., 3], self.run_.volume(3)[..., 3])
        alone = sum(self.run_.volume(3, v)[..., 3].astype(int) for v in ('rouge', 'vert', 'bleu'))
        self.assertLess(np.abs(alone - self.run_.volume(3)[..., 3]).max(), 4)            # the three channels make the whole

    def test_damaged_files_are_refused(self):
        raw = self.path.read_bytes()
        bad = Path(self.tmp.name) / 'bad.atelier'
        for data in (b'', b'nothing of the kind', raw[:-400], raw[:12] + b'x' + raw[13:], raw.replace(b'"run/1"', b'"run/9"', 1)):
            bad.write_bytes(data)
            with self.assertRaises(Exception):
                runs.Run(bad)
        bad.unlink()

    def test_for_the_website(self):
        import zlib
        e, data = self.run_.for_web()
        self.assertEqual(e['bytes'], len(data))
        self.assertEqual(len(zlib.decompress(data)), sum(e['gaps']) + 4 * sum(e['counts']))


class Addresses(unittest.TestCase):
    def test_one_address_one_world(self):
        for a in ('planeur/Y015', 'piste/P020', 'jour/2026-12-22/u7/w123', 'monde/Lagune', 'monde/Lagune/plante+champignon', 'rencontre/Y015/Y234/face',
                  'blessure/Y015/avant/30'):
            self.assertEqual(lots.read_address(a)['adresse'], a)
            self.assertEqual(lots.read_address(' atelier://' + a.lower() + '/ ')['adresse'], a)

    def test_the_websites_addresses(self):
        S = lots.SITE
        self.assertEqual(lots.read_address(S + 'joueur/?scene=riliome')['adresse'], 'planeur/Y140')
        self.assertEqual(lots.read_address(S + 'joueur/?lang=fr&scene=naissance')['adresse'], 'planeur/Y015')
        self.assertEqual(lots.read_address(S + 'gliders.html?lang=fr#itheoma-chlorula')['adresse'], 'planeur/Y234')
        self.assertEqual(lots.read_address(S + 'gliders.html#p020')['adresse'], 'piste/P020')
        self.assertEqual(lots.on_site('planeur/Y140'), S + 'joueur/?scene=riliome')
        self.assertIsNone(lots.on_site('jour/2026-12-22/u7/w123'))

    def test_what_is_not_one_is_refused(self):
        for a in ('', 'x', 'planeur/../../secret', 'jour/2026-13-22/u7/w1', 'jour/2026-12-22/u101/w1', 'jour/2026-12-22/u0/w1', 'monde/Lagune/chien',
                  'piste/P999', 'rencontre/Y015/Y234/bagarre', 'blessure/Y015/avant/100', 'https://example.com/#p020'):
            with self.assertRaises(lots.Address, msg=a):
                lots.read_address(a)


class Batches(unittest.TestCase):
    def test_the_four_and_their_halves(self):
        every = lots.jobs(lots.NAMES)
        self.assertEqual(len({j['adresse'] for j in every}), len(every))
        count = {n: sum(j['lot'] == n for j in every) for n in lots.NAMES}
        self.assertEqual((count['lily'], count['peter']), (72, 133))
        self.assertGreaterEqual(count['toad'], 29)
        a, b = every[0::2], every[1::2]
        self.assertEqual(len(a) + len(b), len(every))
        self.assertFalse({j['adresse'] for j in a} & {j['adresse'] for j in b})

    def test_a_kingdom_world_keeps_its_kingdom(self):
        with tempfile.TemporaryDirectory() as d:
            p = lots.record(lots.read_address('monde/Lagune/champignon'), Path(d) / 'm.atelier', 4, 2)
            f = runs.read_header(p)['fiche']
        self.assertEqual((f['regne'], f['regnes_permis'], f['lot']), ('champignon', ['champignon'], 'lily'))


class Meetings(unittest.TestCase):
    def test_a_meeting_keeps_the_true_channels_and_says_whose_rule(self):
        seen = {}
        with tempfile.TemporaryDirectory() as d:
            p = lots.record(lots.read_address('rencontre/Y015/Y015/face'), Path(d) / 'r.atelier', 1, 1, see=lambda t, u, _: seen.update(A=np.array(u.A), G=np.array(u.G)))
            r = runs.Run(p)
        idx, L = r.cells(1)
        dense = L['A'] > 60
        self.assertGreater((np.stack([L[c] for c in 'RGB'])[:, dense].argmax(0) == seen['A'].reshape(3, -1)[:, idx][:, dense].argmax(0)).mean(), .99)
        np.testing.assert_array_equal(L['S'], seen['G'].ravel()[idx])
        self.assertEqual(r.h['regles'], [[79, 209, 165], [242, 166, 90]])                # the kit Mirrors and mixes' own two colours


class Mining(unittest.TestCase):
    def test_a_mined_world_is_recorded_and_unchanged(self):
        from unittest import mock
        from PySide6.QtWidgets import QApplication
        QApplication.instance() or QApplication([])
        from primordial import tournoi as T
        from primordial.app.onglet_planeurs import Miner
        follow, out = T.follow_in_cube, []

        def short(*a, **k):
            out.append(follow(*a, **dict(k, steps=40)))
            return out[-1]
        with tempfile.TemporaryDirectory() as d, mock.patch.object(T, 'follow_in_cube', short):
            for how in ('tous', 'non'):
                m = Miner('2026-12-22', 7, (), Path(d) / how, 'leger', runs=how, runs_in=Path(d) / how / 'runs')
                (Path(d) / how).mkdir()
                m.one(123)
                self.assertIsNone(m.error)
                self.assertEqual(m.recorded is not None, how == 'tous')
            h = runs.read_header(Path(d) / 'tous' / 'runs' / 'hoper' / 'jour_2026-12-22_u7_w123.atelier')
        self.assertEqual(out[0], out[1])                                                # recorded or not: the same world
        self.assertEqual((h['fiche']['adresse'], h['steps']), ('jour/2026-12-22/u7/w123', [0, 10, 20, 30, 40]))
        self.assertEqual(len(h['voyage']), 5)


class Page(unittest.TestCase):
    def test_a_page_holds_its_runs_whole_and_no_name_breaks_it(self):
        from primordial import lecteur
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            job = dict(lots.read_address('planeur/Y015'), par='</script><script>alert(1)</script>')
            f = lots.record(job, d / 'a.atelier', 5, 5)
            out, = lecteur.pages([f, f], d / 'p.html', title="L'Atelier </title><b>")
            t = out.read_text(encoding='utf-8')
            data = re.findall(r'<script type="text/plain" id="run-\d">([^<]*)</script>', t)
            self.assertEqual([base64.b64decode(x) for x in data], [f.read_bytes()] * 2)
            self.assertNotIn('<script>alert', t)
            self.assertNotIn('%%', t)
            heads = json.loads(re.search(r'id="runs">(.*?)</script>', t, re.S)[1])
            self.assertEqual(heads[0]['fiche']['par'], job['par'])
            self.assertNotRegex(t, r'(src|href)="https?:')                                 # nothing fetched from elsewhere
            self.assertEqual(len(lecteur.pages([f, f, f], d / 'q.html', most=int(f.stat().st_size * 2.5))), 2)


class Light(unittest.TestCase):
    def test_software_or_no_opengl_means_the_processor(self):
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        from primordial.app import eclat
        from primordial.app.regard import Camera, View3D
        if app.platformName() == 'offscreen':
            self.assertFalse(eclat.available())
            v = View3D(Camera())
            self.assertIsNone(v.glass)
            self.assertFalse(v.look.gpu)

    def test_the_colour_given_to_the_card_keeps_its_hue(self):
        from primordial.app import eclat
        v = np.zeros((4, 4, 4, 4), np.uint8)
        v[..., 3], v[..., 0], v[..., 1] = 255, 200, 100
        for how in (dict(), dict(soft=True)):
            out = eclat.lively(v, **how)
            self.assertTrue((out[..., 0] > out[..., 1]).all() and (out[..., 1] > out[..., 2]).all() or not how and (out[..., 2] == 0).all())
        thin = np.zeros((1, 1, 4, 4), np.uint8)                                          # thin matter in a strong colour: brighter, same hue
        a = np.array([20, 60, 120, 250])
        thin[..., 3] = a
        thin[..., :3] = np.array([242, 166, 90])
        o = eclat.lively(thin)[0, 0].astype(float)
        np.testing.assert_allclose(o[1:, 1] / o[1:, 0], 166 / 242, atol=.03)
        c, lo, hi = eclat.span(np.pad(v, ((0, 12),) * 3 + ((0, 0),)))
        np.testing.assert_allclose(c, 1.5, atol=.01)


if __name__ == '__main__':
    unittest.main()
