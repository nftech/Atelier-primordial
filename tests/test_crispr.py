"""CRISPR-Cas9 on sequences."""
import unittest

from primordial import crispr


class Cas9(unittest.TestCase):
    CHAIN = 'GAVLKWGGDERWGSTGG'                      # glycines and tryptophans give G-G pairs: places to cut

    def test_gene_and_strands(self):
        g = crispr.gene('MW')
        self.assertEqual(g, 'ATGATGTGGTAA')
        self.assertEqual(crispr.reverse('ATGC'), 'GCAT')
        self.assertEqual(crispr.translate(g), 'MMW')

    def test_cas9_cuts_three_letters_before_a_pam(self):
        dna = crispr.gene(self.CHAIN)
        found = crispr.sites(dna, strand_too=False)
        self.assertTrue(found)
        for guide, cut, _ in found:
            i = dna.find(guide)
            self.assertEqual(len(guide), 20)
            self.assertEqual(dna[i + 21:i + 23], 'GG')            # the PAM right after the guide
            self.assertEqual(cut, i + 17)
            self.assertIn(cut, crispr.find(dna, guide))
        self.assertEqual(crispr.find(dna, 'A' * 20), [])           # no match: no cut

    def test_the_three_repairs_change_the_chain_as_expected(self):
        one = crispr.edit(self.CHAIN, how='knock_out', lost=1)
        self.assertEqual(one['chaine_avant'], self.CHAIN)
        self.assertNotEqual(one['chaine_modifiee'], self.CHAIN)   # one letter lost: the frame shifts
        self.assertEqual(one['chaine_modifiee'][:one['coupe'] // 3 - 1], self.CHAIN[:one['coupe'] // 3 - 1])   # unchanged before the cut
        three = crispr.edit(self.CHAIN, how='knock_out', lost=3)
        self.assertEqual(len(three['gene_modifie']), len(three['gene']) - 3)
        cut = one['coupe']
        codon = cut - cut % 3                                      # rewrite one whole codon as Trp (TGG)
        swapped = crispr.replace(one['gene'], cut, 'TGG', before=cut - codon)
        chain = crispr.translate(swapped)[1:]
        k = codon // 3 - 1
        self.assertEqual(chain, self.CHAIN[:k] + 'W' + self.CHAIN[k + 1:])
        self.assertIsNone(crispr.edit('AAAA'))                     # no PAM anywhere: Cas9 cannot cut


if __name__ == '__main__':
    unittest.main()
