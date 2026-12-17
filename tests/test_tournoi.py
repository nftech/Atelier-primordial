"""Glider tournaments (tournoi.py, 1.24.0 beta): entries are data only, checked field by field; the same glider gives
the same fingerprint and the same name; the check replays it in open space."""
import json
import unittest

from primordial import tournoi as T


class Entries(unittest.TestCase):
    def test_a_public_glider_gives_a_small_entry_with_its_name(self):
        e = T.entry_of('Y015', var='cyanescens')
        self.assertLess(len(json.dumps(e)), T.MAX_BYTES)
        self.assertEqual(T.full_name(e), 'Thalia indigans var. cyanescens')
        self.assertEqual(T.check(json.dumps(e)), e)

    def test_names_and_notes_do_not_change_the_fingerprint(self):
        a, b = T.entry_of('Y015'), T.entry_of('Y015', var='autre', note='une ligne')
        self.assertEqual(T.fingerprint(a), T.fingerprint(b))
        self.assertNotEqual(T.fingerprint(a), T.fingerprint(T.entry_of('Y234')))

    def test_what_is_refused(self):
        e = T.entry_of('Y015')
        bad = [dict(e, monde=dict(e['monde'], R=40.)), dict(e, monde=dict(e['monde'], code='x')), dict(e, var='x' * 41),
               dict(e, var='<script>'), dict(e, depart=dict(e['depart'], canaux=2)), dict(e, format='autre'),
               dict(e, monde=dict(e['monde'], r=[1.] * 8)), '[1, 2]', 'x' * (T.MAX_BYTES + 1)]
        for b in bad:
            with self.assertRaises(T.EntryError):
                T.check(b)

    def test_the_check_replays_in_open_space(self):
        r = T.measure(T.entry_of('Y015'), steps=40)
        self.assertAlmostEqual(r['matiere_depart'], 700., places=6)
        self.assertEqual(r['moteur']['univers3d_sha256'][:8], '286c84e6')
        self.assertFalse(r['voyage'])

    def test_rankings_keep_travellers_only_and_by_week(self):
        e = T.entry_of('Y015')
        rows = [T.row(e, dict(distance=d, cases=c, voyage=v), 'x', day) for d, c, v, day in
                ((190., 600, True, '2026-12-17T10:00:00Z'), (250., 300, True, '2026-12-24T10:00:00Z'), (400., 900, False, '2026-12-17T11:00:00Z'))]
        self.assertEqual([r['verification']['distance'] for r in T.rankings(rows)], [250., 190.])
        self.assertEqual([r['verification']['cases'] for r in T.rankings(rows, by='cases')], [600, 300])
        self.assertEqual(len(T.rankings(rows, week='2026-W51')), 1)


class DailyRun(unittest.TestCase):
    def test_each_entry_is_checked_once_and_the_travellers_registered(self):
        import tempfile
        from pathlib import Path
        from unittest import mock
        fake = {T.fingerprint(T.entry_of('Y015')): 190., T.fingerprint(T.entry_of('Y234')): 3.}

        def measure(e, **k):
            d = fake[T.fingerprint(e)]
            return dict(distance=d, rectitude=.99, chemin=d, cases=600, matiere=500., matiere_depart=700., sortie=1., sauts_suivi=0,
                        recentrages=3, pas=3000, cote=48, voyage=d >= 15, chemin_tous_50_pas=[], moteur=T._engine(), secondes=1)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(T, 'measure', measure):
            home, src = Path(tmp) / 'planeurs', Path(tmp) / 'in'
            src.mkdir()
            (src / 'a.json').write_text(json.dumps(T.entry_of('Y015', var='cyanescens')), encoding='utf-8')
            (src / 'b.json').write_text(json.dumps(T.entry_of('Y234')), encoding='utf-8')
            (src / 'c.json').write_text('{"format": "planeur/1"}', encoding='utf-8')
            out = T.day(T.from_folder(src), home, '2026-12-18', say=lambda *a: None)
            self.assertEqual(len(out), 3)
            reg = json.loads((home / 'registre.json').read_text(encoding='utf-8'))
            self.assertEqual([r['nom'] for r in reg['lignes']], ['Thalia indigans var. cyanescens'])
            self.assertEqual(reg['lignes'][0]['semaine'], '2026-W51')
            self.assertEqual(len((home / 'verifications.jsonl').read_text(encoding='utf-8').splitlines()), 2)
            again = T.day(T.from_folder(src), home, '2026-12-19', say=lambda *a: None)
            self.assertTrue(again[0][1].startswith('Already checked'))
            self.assertEqual(len(json.loads((home / 'registre.json').read_text(encoding='utf-8'))['lignes']), 1)
            self.assertIn('Thalia indigans', (home / 'jour' / '2026-12-18.md').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
