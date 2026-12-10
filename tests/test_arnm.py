"""The messenger RNA matching a chain."""
import unittest

import numpy as np

from primordial import amino, arnm


class Messenger(unittest.TestCase):
    def test_the_code_is_the_standard_one(self):
        self.assertEqual(len(arnm.CODE), 64)
        self.assertEqual((arnm.CODE['AUG'], arnm.CODE['UGG'], arnm.CODE['UAA'], arnm.CODE['GGC']), ('M', 'W', '*', 'G'))
        self.assertEqual(sorted(len(v) for k, v in arnm.CODONS.items() if k != '*'), sorted([1, 1] + [2] * 9 + [3] + [4] * 5 + [6] * 3))
        self.assertEqual(set(arnm.CODONS) - {'*'}, set(arnm.LETTER))          # the lab's 20 amino acids, all coded

    def test_every_chain_has_an_rna_that_reads_back_to_it(self):
        chain = ''.join(arnm.LETTER)
        self.assertEqual(arnm.translate(arnm.arnm(chain)), chain)
        full = arnm.arnm('GAV', frame=True)
        self.assertTrue(full.startswith('AUG') and full.endswith('UAA'))
        self.assertEqual(arnm.translate(full), 'MGAV')                          # the start codon reads as Met
        self.assertEqual(arnm.how_many('MW'), 1)
        self.assertEqual(arnm.how_many('LSR'), 216)

    def test_chains_of_a_soup_are_read_from_n_to_c(self):
        s = amino.new_soup((12, 12, 12), 40, rng=np.random.default_rng(1))
        s.c_to[:], s.n_to[:] = -1, -1
        for a, b in ((3, 7), (7, 5), (5, 9)):                                   # 3 -> 7 -> 5 -> 9
            s.c_to[a], s.n_to[b] = b, a
        (seq,) = arnm.sequences(s)
        self.assertEqual(seq, ''.join(arnm.LETTER[s.typ[i]] for i in (3, 7, 5, 9)))
        r = arnm.report(s)[0]
        self.assertEqual(arnm.translate(r['arnm']), seq)
        self.assertEqual(len(r['arnm']), 12)


if __name__ == '__main__':
    unittest.main()
