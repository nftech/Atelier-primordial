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
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(T, 'measure', measure), mock.patch.object(T, 'lab_worlds', dict):
            home, src = Path(tmp) / 'planeurs', Path(tmp) / 'in'
            src.mkdir()
            (src / 'a.json').write_text(json.dumps(T.entry_of('Y015', var='cyanescens')), encoding='utf-8')
            (src / 'b.json').write_text(json.dumps(T.entry_of('Y234')), encoding='utf-8')
            (src / 'c.json').write_text('{"format": "planeur/1"}', encoding='utf-8')
            out = T.day(T.from_folder(src), home, '2026-12-18', say=lambda *a: None)
            self.assertEqual(len(out), 3)
            reg = json.loads((home / 'registre.json').read_text(encoding='utf-8'))
            self.assertEqual([r['nom'] for r in reg['lignes']], ['Thalia indigans var. cyanescens'])
            import datetime                                          # a folder's entries are sent now: this week, whatever the day
            self.assertEqual(reg['lignes'][0]['semaine'], '%d-W%02d' % datetime.datetime.now(datetime.timezone.utc).isocalendar()[:2])
            self.assertEqual(len((home / 'verifications.jsonl').read_text(encoding='utf-8').splitlines()), 2)
            again = T.day(T.from_folder(src), home, '2026-12-19', say=lambda *a: None)
            self.assertTrue(again[0][1].startswith('Already checked'))
            self.assertEqual(len(json.loads((home / 'registre.json').read_text(encoding='utf-8'))['lignes']), 1)
            self.assertIn('Thalia indigans', (home / 'jour' / '2026-12-18.md').read_text(encoding='utf-8'))


    def test_a_published_world_is_not_a_new_find(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / 'in'
            src.mkdir()
            (src / 'a.json').write_text(json.dumps(T.entry_of('Y015')), encoding='utf-8')
            out = T.day(T.from_folder(src), Path(tmp) / 'planeurs', '2026-12-18', say=lambda *a: None)
            self.assertIn('Study 10, world Y015', out[0][1])
            self.assertFalse((Path(tmp) / 'planeurs' / 'registre.json').exists())
        self.assertIn('lead P006 (N002)', T.lab_worlds().values())


class ParametersOfTheDay(unittest.TestCase):
    def test_the_day_is_a_pure_function_of_the_date(self):
        a, b = T.day_params('2026-12-18'), T.day_params('2026-12-19')
        self.assertEqual(a, T.day_params('2026-12-18'))
        self.assertEqual(a['graine_maitresse'], 52850833)
        self.assertNotEqual(a['graine_maitresse'], b['graine_maitresse'])
        self.assertEqual(a['generation'], 1)
        self.assertEqual(a['univers3d_sha256'], T._engine()['univers3d_sha256'])

    def test_an_entry_of_the_day_is_its_date_and_number(self):
        e = T.check({'format': 'planeur/1', 'jour': {'date': '2026-12-18', 'numero': 17}})
        self.assertEqual(e, T.day_entry('2026-12-18', 17))
        self.assertEqual(e['jour'], {'date': '2026-12-18', 'numero': 17, 'generation': 1})
        self.assertEqual(T.check(json.dumps(e)), e)
        for bad in (dict(e, monde=dict(e['monde'], R=e['monde']['R'] + .01)), {'format': 'planeur/1', 'jour': {'date': '2026-12-01', 'numero': 1}},
                    {'format': 'planeur/1', 'jour': {'date': '2026-12-18', 'numero': 1000}}, {'format': 'planeur/1', 'jour': {'date': 'x', 'numero': 1}}):
            with self.assertRaises(T.EntryError):
                T.check(bad)

    def test_the_day_ranking_counts_only_that_day_s_space(self):
        v = dict(distance=50., cases=400, voyage=True)
        rows = [T.row(T.day_entry('2026-12-18', 3), v, 'a', '2026-12-18T10:00:00Z'), T.row(T.day_entry('2026-12-19', 3), v, 'b', '2026-12-19T10:00:00Z'),
                T.row(T.entry_of('Y015'), dict(v, distance=190.), 'c', '2026-12-18T11:00:00Z')]
        self.assertEqual([r['par'] for r in T.rankings(rows, day='2026-12-18')], ['a'])
        self.assertEqual(len(T.rankings(rows)), 3)
        self.assertEqual(len(T.rankings(rows, generation=1)), 3)


class Notes(unittest.TestCase):
    def test_a_note_is_kept_once_on_a_known_body(self):
        import tempfile
        from pathlib import Path
        fp = T.fingerprint(T.entry_of('Y015'))
        self.assertIn(fp, T.lab_bodies())
        note = json.dumps({'format': 'note/1', 'corps': fp, 'texte': ' it splits at step 900 ', 'essai': {'distance': 190.2, 'x': [1]}})
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            items = [dict(ticket=7, par='someone', envoye='2026-12-18T10:00:00Z', texte=f'```atelier-note\n{note}\n```'),
                     dict(ticket=8, par='someone', envoye='2026-12-18T10:00:00Z', texte='```atelier-note\n{"format": "note/1", "corps": "000000000000", "texte": "x"}\n```')]
            out = T.day(items, home, '2026-12-18', say=lambda *a: None)
            self.assertIn('Note kept', out[0][1])
            self.assertIn('Note not kept', out[1][1])
            T.day(items[:1], home, '2026-12-19', say=lambda *a: None)
            kept = [json.loads(x) for x in (home / 'notes.jsonl').read_text(encoding='utf-8').splitlines()]
            self.assertEqual(len(kept), 1)
            self.assertEqual((kept[0]['corps'], kept[0]['texte'], kept[0]['par'], kept[0]['essai']), (fp[:12], 'it splits at step 900', 'someone', {'distance': 190.2}))
        for bad in ({'format': 'note/1', 'corps': fp, 'texte': 'x' * 601}, {'format': 'note/1', 'corps': 'zz', 'texte': 'x'}, {'format': 'note/1', 'corps': fp, 'texte': ' '}):
            with self.assertRaises(T.EntryError):
                T.check_note(bad)


class EveryonesResults(unittest.TestCase):
    def test_results_are_kept_travellers_checked_and_scores_written(self):
        import tempfile
        from pathlib import Path
        from unittest import mock

        def measure(e, **k):
            far = e['jour']['numero'] == 5
            return dict(distance=60. if far else 2., rectitude=.9, chemin=1., cases=500, matiere=500., matiere_depart=700., sortie=1., sauts_suivi=0,
                        recentrages=0, pas=3000, cote=48, voyage=far, chemin_tous_50_pas=[], moteur=T._engine(), secondes=1)

        def sending(pseudo, rows):
            return '```atelier-essais\n' + json.dumps({'format': 'essais/1', 'jour': '2026-12-18', 'pseudo': pseudo, 'essais': rows}) + '\n```'
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(T, 'measure', measure):
            home = Path(tmp)
            items = [dict(ticket=1, par='alice', envoye='2026-12-18T10:00:00Z', texte=sending('Ali', [[5, 30., .8, 400, 1], [6, 1., .1, 300, 0], [7, 20., .9, 300, 1]])),
                     dict(ticket=2, par='bob', envoye='2026-12-18T11:00:00Z', texte=sending('Ali', [[5, 31., .8, 400, 1], [8, 0., 0., 900, 0]]))]
            out = T.day(items, home, '2026-12-18', say=lambda *a: None)
            self.assertIn('3 result(s) kept', out[0][1])
            self.assertIn('checked already', out[1][1])
            kept = [json.loads(x) for x in (home / 'essais' / '2026-12-18.jsonl').read_text(encoding='utf-8').splitlines()]
            self.assertEqual([(k['numero'], k['pseudo']) for k in kept], [(5, 'Ali'), (6, 'Ali'), (7, 'Ali'), (5, 'bob'), (8, 'bob')])   # the nickname stays alice's
            reg = json.loads((home / 'registre.json').read_text(encoding='utf-8'))['lignes']
            self.assertEqual([(r['par'], r['pseudo'], r['jour']) for r in reg], [('alice', 'Ali', '2026-12-18')])     # world 7 did not pass the lab's check
            sc = json.loads((home / 'scores.json').read_text(encoding='utf-8'))['joueurs']
            self.assertEqual([(q['pseudo'], q['mondes'], q['planeurs'], q['points']) for q in sc], [('Ali', 3, 1, 28), ('bob', 1, 0, 1)])
            T.day(items, home, '2026-12-19', say=lambda *a: None)
            self.assertEqual(len((home / 'essais' / '2026-12-18.jsonl').read_text(encoding='utf-8').splitlines()), 5)
        for bad in ({'format': 'essais/1', 'jour': '2026-12-18', 'essais': [[1000, 1, 1, 1, 0]]}, {'format': 'essais/1', 'jour': '2026-12-18', 'essais': []},
                    {'format': 'essais/1', 'jour': '2026-12-18', 'pseudo': '<b>', 'essais': [[1, 1, 1, 1, 0]]}, {'format': 'essais/1', 'jour': '2026-11-01', 'essais': [[1, 1, 1, 1, 0]]}):
            with self.assertRaises(T.EntryError):
                T.check_results(bad)


class Universes(unittest.TestCase):
    def test_universe_1_is_the_day_s_first_space_and_the_others_differ(self):
        self.assertEqual(T.universe_master('2026-12-18', 1), T.day_master('2026-12-18'))
        self.assertEqual(T.day_entry('2026-12-18', 202), T.check({'format': 'planeur/1', 'jour': {'date': '2026-12-18', 'numero': 202, 'univers': 1}}))
        masters = {T.universe_master('2026-12-18', u) for u in range(1, 101)}
        self.assertEqual(len(masters), 100)
        self.assertEqual(T.day_params('2026-12-18')['graines_maitresses'][37], T.universe_master('2026-12-18', 37))

    def test_two_channel_universes(self):
        self.assertEqual(T.TWO_CHANNEL, {11: 0, 22: 1, 33: 2, 44: 0, 55: 1, 66: 2, 77: 0, 88: 1, 99: 2})
        e = T.day_entry('2026-12-18', 5, univers=22)
        self.assertEqual((e['depart']['canal_vide'], e['jour']['univers']), (1, 22))
        self.assertEqual(T.day_entry('2026-12-18', 5, univers=23)['depart']['canal_vide'], -1)
        self.assertNotEqual(T.fingerprint(e), T.fingerprint(T.day_entry('2026-12-18', 5)))
        with self.assertRaises(T.EntryError):
            T.check({'format': 'planeur/1', 'jour': {'date': '2026-12-18', 'numero': 5, 'univers': 101}})

    def test_results_carry_their_universe(self):
        r = T.check_results({'format': 'essais/1', 'jour': '2026-12-18', 'essais': [[5, 1, .1, 10, 0], [5, 2, .2, 20, 0, 37]]})
        self.assertEqual(r['essais'], [[5, 1.0, 0.1, 10, 0, 1], [5, 2.0, 0.2, 20, 0, 37]])


if __name__ == '__main__':
    unittest.main()
