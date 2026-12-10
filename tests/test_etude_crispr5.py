"""Study 5's plan and analysis: the groups, the shared closed pairs, Holm, and the pipeline on tiny worlds."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from primordial import etude_crispr as E, etude_crispr5 as F


class Study5(unittest.TestCase):
    def test_holm(self):
        self.assertEqual(F.holm([.01, .04]), [.02, .04])
        self.assertEqual(F.holm([.04, .01]), [.04, .02])
        self.assertEqual(F.holm([.3, .6]), [.6, .6])

    def test_the_plan_its_groups_and_the_whole_pipeline(self):
        keep = E.SIZE, E.STEPS, F.OPEN, F.CLOSED, F.A_SEEDS, F.B_SEEDS
        E.SIZE, E.STEPS, F.OPEN, F.CLOSED, F.A_SEEDS, F.B_SEEDS = 16, 40, [0], [7], 1, 2
        try:
            with tempfile.TemporaryDirectory() as tmp:
                f = Path(tmp) / 'etude5'
                F.plan(f)
                key = json.loads((f / 'sealed' / 'cle.json').read_text())['cle']
                self.assertEqual(len(key), 2 * (1 + 2))                        # 1 open pair + 2 closed pairs
                pairs = {}
                for r in key.values():
                    pairs.setdefault(r['paire'], r)
                self.assertEqual(sum(r['A'] for r in pairs.values()), 2)       # open + the first closed seed
                self.assertEqual(sum(r['B'] for r in pairs.values()), 2)       # both closed seeds
                sha = hashlib.sha256((f / 'sealed' / 'cle.json').read_bytes()).hexdigest()
                E.run(f)
                E.measure(f)
                r = F.unblind(f, sha)
                self.assertEqual((r['confirmatoire']['diversite']['paires'], r['confirmatoire']['durables']['paires']), (2, 2))
                self.assertIn('p_holm', r['confirmatoire']['durables'])
                with self.assertRaises(SystemExit):
                    F.unblind(f, '0' * 64)
        finally:
            E.SIZE, E.STEPS, F.OPEN, F.CLOSED, F.A_SEEDS, F.B_SEEDS = keep


if __name__ == '__main__':
    unittest.main()
