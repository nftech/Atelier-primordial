"""Study 6: the control arm (as many insertions as CRISPR, nothing made or lost), the plan, the seal, the blind order,
the pipeline on tiny worlds, and the verdict written in advance."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from primordial import crispr, etude_crispr as E, etude_crispr6 as G, immunite, temoin_ajouts as T, univers3d as U


def small_world(crispr_cfg=None, n=16, seed=5):
    from primordial.app import vivant
    s = dict(vivant.presets()[0][1], seed=seed, crispr=crispr_cfg)
    return U.Universe(s, n=n)


class ControlArm(unittest.TestCase):
    def test_schedule_keeps_only_insertions(self):
        ev = [dict(quoi='espaceur', pas=10), dict(quoi='coupe', reparation='modele', pas=20, cases=3),
              dict(quoi='coupe', reparation='ajout', pas=30, cases=2), dict(quoi='coupe', reparation='ajout', pas=30, cases=5)]
        self.assertEqual(T.schedule_of(ev), [(30, 2), (30, 5)])

    def test_one_insertion_changes_rules_only(self):
        u = small_world()
        for _ in range(30):
            u.step()
        look = immunite.Immunity()
        pairs = [(i, j) for (i, j), f in look.contacts(u).items() if f >= immunite.MIN_FACES and look.sites(u, j)]
        if not pairs:
            self.skipTest('no two rules touch in this tiny world')
        A0, rows0, G0, m0 = u.A.copy(), len(u.P), u.G.copy(), u.total()
        ins = T.Insertions([(u.tick, 3)], seed=1)
        ins.step(u)
        c = ins.counts
        self.assertEqual((c['ajouts_prevus'], c['ajouts_faits'], c['ajouts_manques']), (1, 1, 0))
        self.assertTrue(1 <= c['cases_faites'] <= 3)
        self.assertTrue(np.array_equal(u.A, A0))                               # matter does not move
        self.assertAlmostEqual(u.total(), m0, places=12)
        self.assertEqual(len(u.P), rows0 + c['regles_nees'])
        changed = np.argwhere(u.G != G0)
        self.assertEqual(len(changed), c['cases_faites'])
        new = int(u.G[tuple(changed[0])])
        j = int(G0[tuple(changed[0])])
        self.assertEqual(int(u.parent[new]), j)                               # the touched rule is the parent
        old, made = immunite.gene_of(u.P[j], u.Q[j]), immunite.gene_of(u.P[new], u.Q[new])
        cuts = set(look.sites(u, j).values())
        self.assertTrue(any(immunite.gene_of(*immunite.rule_of(crispr.insert(old, k, old[max(k - 1, 0)]), u.P[j], u.Q[j], old)) == made
                            for k in cuts))                                    # one letter added at a Cas9 site

    def test_nothing_due_nothing_done_and_misses_are_counted(self):
        u = small_world()
        ins = T.Insertions([(5, 2)], seed=1)
        G0 = u.G.copy()
        u.tick = 4
        ins.step(u)
        self.assertTrue(np.array_equal(u.G, G0))
        u.A[:] = 0                                                            # nothing touches anything: the insertion is missed
        u.tick = 5
        ins.step(u)
        self.assertEqual((ins.counts['ajouts_faits'], ins.counts['ajouts_manques']), (0, 1))
        self.assertEqual(ins.record()['format'], T.FORMAT)
        self.assertEqual(ins.take_events(), [])

    def test_the_world_runs_with_the_control_attached(self):
        u = small_world(seed=7)
        m0 = u.total()
        u.crispr = T.Insertions([(10, 2), (20, 4)], seed=7)
        for _ in range(25):
            u.step()
        self.assertAlmostEqual(u.total() / m0, 1, places=10)
        c = u.crispr.counts
        self.assertEqual(c['ajouts_faits'] + c['ajouts_manques'], 2)


class Study6(unittest.TestCase):
    def test_write_new_never_writes_over(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'a.txt'
            G.write_new(p, 'x')
            G.write_new(p, 'x')                                                # a resumed run: same content, fine
            with self.assertRaises(SystemExit):
                G.write_new(p, 'y')

    def test_plan_seeds_are_new_and_triplets_share_their_start(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / 'e6'
            G.plan(f)
            key = json.loads((f / 'sealed' / 'cle.json').read_text(encoding='utf-8'))['cle']
            self.assertEqual(len(key), 72)
            self.assertFalse({r['graine'] for r in key.values()} & G.earlier_seeds())
            starts = {}
            for r in key.values():
                starts.setdefault(r['depart'], []).append(r)
            self.assertEqual(len(starts), 18)
            for rs in starts.values():
                self.assertEqual(sorted(r['bras'] for r in rs), ['C', 'M', 'S', 'T'])
                self.assertEqual(len({(r['physique'], r['graine']) for r in rs}), 1)
            order = G.order(key)
            self.assertTrue(all(key[c]['bras'] != 'T' for c in order[:54]))
            self.assertTrue(all(key[c]['bras'] == 'T' for c in order[54:]))
            with self.assertRaises(FileExistsError):
                G.plan(f)

    def test_verdict_is_the_one_written_in_advance(self):
        t = lambda p, d: dict(p_holm=p, difference_moyenne=d)
        yes, no, down = t(.01, 2), t(.3, .5), t(.01, -1)
        self.assertIn('C3 à la hausse : CRISPR monte', G.verdict(yes, yes, yes))
        self.assertIn('C1 et C2 tenus, C3 pas à la hausse', G.verdict(yes, yes, no))
        self.assertIn('C1 et C2 tenus, C3 pas à la hausse', G.verdict(yes, yes, down))   # a fall is not a rise
        self.assertIn('deux chemins', G.verdict(yes, no, yes))
        self.assertIn('corrigé dans ce sens', G.verdict(yes, down, no))                  # the wrong way does not count
        self.assertIn('C1 non tenu', G.verdict(no, yes, yes))
        self.assertEqual(G.holm([.01, .04, .03]), [.03, .06, .06])

    def test_the_arm_without_insertions_never_makes_a_rule(self):
        u = small_world(crispr_cfg=dict(G.CRISPR_OF['M'], acquisition=1., coupe=1.), seed=3)
        for _ in range(60):
            u.step()
        c = u.crispr.counts
        self.assertEqual(c['ajout'], 0)
        self.assertEqual(c['perte'], 0)                                        # no food in these worlds: no death either
        self.assertGreater(c['coupes'], 0)                                     # it does cut
        self.assertEqual(c['coupes'], c['modele'])

    def test_the_whole_pipeline_on_tiny_worlds(self):
        keep = E.SIZE, E.STEPS, G.PHYSICS, G.SEEDS_PER_PHYSICS
        E.SIZE, E.STEPS, G.PHYSICS, G.SEEDS_PER_PHYSICS = 16, 40, [0], 1
        try:
            with tempfile.TemporaryDirectory() as tmp:
                f = Path(tmp) / 'e6'
                G.plan(f)
                with self.assertRaises(SystemExit):                            # no seal, no world
                    G.run(f)
                G.seal(f)
                self.assertIn('sealed/cle.json', (f / 'SCEAU.txt').read_text(encoding='utf-8'))
                self.assertEqual(G.run(f), 4)
                self.assertEqual(G.run(f), 4)                                  # resumes: nothing to do again
                for code in (f / 'codes.txt').read_text().split():
                    names = {p.name for p in (f / 'runs' / code).iterdir()}
                    self.assertEqual(names, {'serie.npz'})                     # nothing in runs/ names the condition
                G.tout(f)                                                      # measures, freezes, then opens the key
                r = json.loads((f / 'resultats.json').read_text(encoding='utf-8'))
                self.assertEqual(r['departs'], 1)
                self.assertEqual(set(r['confirmatoire']), {'C1', 'C2', 'C3'})
                self.assertIn('p_holm', r['confirmatoire']['C3'])
                self.assertTrue(r['verdict'])
                chk = r['controle_des_bras'][0]
                self.assertEqual(chk['ajouts_T'] + chk['ajouts_manques_T'], chk['ajouts_C'])
                self.assertEqual(chk['ajouts_M'], 0)
                self.assertTrue((f / 'RESULTATS_ETUDE_6.md').exists())
                self.assertTrue((f / 'SCEAU_MESURES.txt').exists())
                G.tout(f)                                                      # again: nothing is redone or written over
                with open(f / 'mesures.json', 'a', encoding='utf-8') as h:     # a changed measure is refused
                    h.write(' ')
                with self.assertRaises(SystemExit):
                    G.ouvrir(f)
        finally:
            E.SIZE, E.STEPS, G.PHYSICS, G.SEEDS_PER_PHYSICS = keep


if __name__ == '__main__':
    unittest.main()
